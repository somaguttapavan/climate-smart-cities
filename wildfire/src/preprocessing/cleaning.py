"""Cleaning and exploratory feature preparation for FPA FOD event records."""

from __future__ import annotations

import json
import logging
import argparse
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]

NUMERIC_FEATURES = ["latitude", "longitude", "day_of_year_sin", "day_of_year_cos"]
CATEGORICAL_FEATURES = ["state"]


def _format_hhmm(values: pd.Series) -> tuple[pd.Series, int]:
    """Normalize numeric HHMM values without assigning an unknown timezone."""
    numeric = pd.to_numeric(values, errors="coerce")
    finite = numeric.notna() & np.isfinite(numeric)
    integral = finite & np.isclose(numeric.fillna(0) % 1, 0)
    integer_values = numeric.fillna(-1).astype("int64")
    hours = integer_values // 100
    minutes = integer_values % 100
    valid = integral & integer_values.ge(0) & hours.lt(24) & minutes.lt(60)

    formatted = pd.Series(pd.NA, index=values.index, dtype="string")
    if valid.any():
        formatted.loc[valid] = [
            f"{int(value) // 100:02d}:{int(value) % 100:02d}"
            for value in integer_values.loc[valid]
        ]
    invalid_count = int((values.notna() & ~valid).sum())
    return formatted, invalid_count


def _epoch_ms_to_datetime(values: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce")
    return pd.to_datetime(numeric, unit="ms", utc=True, errors="coerce")


def _json_safe_missing_counts(frame: pd.DataFrame) -> dict[str, int]:
    return {str(column): int(count) for column, count in frame.isna().sum().items() if count}


def clean_fpa_fod(
    input_path: Path | str | None = None,
    output_path: Path | str | None = None,
    report_path: Path | str | None = None,
    model_path: Path | str | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean a source CSV, create derived date features, and save a fitted transformer.

    The saved transformer only prepares pre-fire inputs. It deliberately excludes
    final fire size, ignition cause, and containment fields to avoid post-event leakage.
    """
    input_path = Path(input_path or PROJECT_ROOT / "data/raw/fpa_fod_2024.csv")
    output_path = Path(output_path or PROJECT_ROOT / "data/processed/fpa_fod_2024_clean.csv")
    report_path = Path(report_path or PROJECT_ROOT / "data/reports/phase_3_preprocessing_quality.json")
    model_path = Path(model_path or PROJECT_ROOT / "models/fpa_fod_2024_preprocessor.joblib")

    inputs = sorted(input_path.glob("fpa_fod_*.csv")) if input_path.is_dir() else [input_path]
    if not inputs or any(not p.is_file() for p in inputs):
        raise FileNotFoundError(f"Input data file(s) not found: {input_path}")
    raw = pd.concat([pd.read_csv(p, dtype={"fod_id":"string","fpa_id":"string","mtbs_id":"string"}) for p in inputs], ignore_index=True)
    required = {
        "fod_id", "fire_year", "discovery_date", "fire_size", "latitude", "longitude", "state"
    }
    missing_required = sorted(required.difference(raw.columns))
    if missing_required:
        raise ValueError(f"Required source columns are missing: {missing_required}")

    input_rows = int(len(raw))
    exact_duplicate_rows = int(raw.duplicated().sum())
    frame = raw.drop_duplicates().copy()
    duplicate_id_rows = int(frame["fod_id"].duplicated(keep="first").sum())
    frame = frame.drop_duplicates(subset=["fod_id"], keep="first").copy()

    frame["latitude"] = pd.to_numeric(frame["latitude"], errors="coerce")
    frame["longitude"] = pd.to_numeric(frame["longitude"], errors="coerce")
    coordinate_valid = (
        frame["latitude"].between(-90, 90)
        & frame["longitude"].between(-180, 180)
    )
    invalid_coordinate_rows = int((~coordinate_valid).sum())
    frame = frame.loc[coordinate_valid].copy()

    discovery_epoch = pd.to_numeric(frame["discovery_date"], errors="coerce")
    discovery_dt = pd.to_datetime(discovery_epoch, unit="ms", utc=True, errors="coerce")
    invalid_discovery_date_rows = int(discovery_dt.isna().sum())
    keep_date = discovery_dt.notna()
    frame = frame.loc[keep_date].copy()
    discovery_epoch = discovery_epoch.loc[keep_date]
    discovery_dt = discovery_dt.loc[keep_date]

    frame["fire_year"] = pd.to_numeric(frame["fire_year"], errors="coerce").astype("Int64")
    frame["discovery_date_epoch_ms"] = discovery_epoch.astype("Int64")
    frame["discovery_date"] = discovery_dt.dt.strftime("%Y-%m-%d")
    frame["fire_year_date_mismatch"] = (
        discovery_dt.dt.year.to_numpy() != frame["fire_year"].astype("int64").to_numpy()
    )

    discovery_doy = pd.to_numeric(frame.get("discovery_doy"), errors="coerce")
    frame["discovery_doy_source"] = discovery_doy
    frame["day_of_year"] = discovery_dt.dt.dayofyear.astype("int16")
    frame["discovery_doy_mismatch"] = (
        discovery_doy.notna().to_numpy()
        & (discovery_doy.fillna(-1).astype("int64").to_numpy() != frame["day_of_year"].to_numpy())
    )
    frame["month"] = discovery_dt.dt.month.astype("int8")
    frame["day_of_week"] = discovery_dt.dt.dayofweek.astype("int8")
    frame["day_of_year_sin"] = np.sin(2 * np.pi * (frame["day_of_year"] - 1) / 365.25)
    frame["day_of_year_cos"] = np.cos(2 * np.pi * (frame["day_of_year"] - 1) / 365.25)

    for source_column, output_column in (("discovery_time", "discovery_time_hhmm"), ("cont_time", "containment_time_hhmm")):
        if source_column in frame.columns:
            frame[f"{source_column}_raw"] = frame[source_column]
            formatted, invalid_count = _format_hhmm(frame[source_column])
            frame[output_column] = formatted
            if source_column == "discovery_time":
                invalid_discovery_time_values = invalid_count
            else:
                invalid_containment_time_values = invalid_count
        else:
            frame[output_column] = pd.Series(pd.NA, index=frame.index, dtype="string")
    invalid_discovery_time_values = locals().get("invalid_discovery_time_values", 0)
    invalid_containment_time_values = locals().get("invalid_containment_time_values", 0)

    if "cont_date" in frame.columns:
        containment_epoch = pd.to_numeric(frame["cont_date"], errors="coerce")
        containment_dt = pd.to_datetime(containment_epoch, unit="ms", utc=True, errors="coerce")
        frame["cont_date_epoch_ms"] = containment_epoch.astype("Int64")
        frame["containment_date"] = containment_dt.dt.strftime("%Y-%m-%d")
        invalid_containment_date_values = int((containment_epoch.notna() & containment_dt.isna()).sum())
    else:
        invalid_containment_date_values = 0

    frame["fire_size"] = pd.to_numeric(frame["fire_size"], errors="coerce")
    negative_fire_size_values = int((frame["fire_size"] < 0).sum())
    frame.loc[frame["fire_size"] < 0, "fire_size"] = np.nan
    q1 = float(frame["fire_size"].quantile(0.25))
    q3 = float(frame["fire_size"].quantile(0.75))
    iqr = q3 - q1
    outlier_lower = q1 - 1.5 * iqr
    outlier_upper = q3 + 1.5 * iqr
    frame["fire_size_iqr_outlier"] = (
        frame["fire_size"].lt(outlier_lower) | frame["fire_size"].gt(outlier_upper)
    ).fillna(False)

    for categorical in ("state", "county", "nwcg_general_cause", "nwcg_cause_classification", "source_system", "nwcg_reporting_agency"):
        if categorical in frame.columns:
            frame[categorical] = frame[categorical].astype("string").str.strip()
            frame[categorical] = frame[categorical].replace("", pd.NA)
    if "state" in frame.columns:
        frame["state"] = frame["state"].str.upper()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_path, index=False, encoding="utf-8")

    # Fit only a reusable feature transformer, not an outcome model. These positive
    # event records are not valid negatives and this artifact must be refit in training.
    numeric_pipeline = Pipeline(
        steps=[("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, NUMERIC_FEATURES),
            ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )
    model_inputs = frame[NUMERIC_FEATURES + CATEGORICAL_FEATURES].copy()
    matrix = preprocessor.fit_transform(model_inputs)
    joblib.dump(preprocessor, model_path)
    transformed_feature_names = [str(name) for name in preprocessor.get_feature_names_out()]

    quality = {
        "source_file": [str(p.resolve()) for p in inputs],
        "cleaned_file": str(output_path.resolve()),
        "preprocessor_file": str(model_path.resolve()),
        "input_rows": input_rows,
        "output_rows": int(len(frame)),
        "exact_duplicate_rows_removed": exact_duplicate_rows,
        "duplicate_fod_id_rows_removed": duplicate_id_rows,
        "invalid_coordinate_rows_removed": invalid_coordinate_rows,
        "invalid_discovery_date_rows_removed": invalid_discovery_date_rows,
        "invalid_discovery_time_values": invalid_discovery_time_values,
        "invalid_containment_time_values": invalid_containment_time_values,
        "invalid_containment_date_values": invalid_containment_date_values,
        "negative_fire_size_values_set_missing": negative_fire_size_values,
        "fire_year_date_mismatches": int(frame["fire_year_date_mismatch"].sum()),
        "discovery_doy_mismatches": int(frame["discovery_doy_mismatch"].sum()),
        "missing_values_after_cleaning": _json_safe_missing_counts(frame),
        "fire_size_iqr_outlier_bounds_acres": {"lower": outlier_lower, "upper": outlier_upper},
        "fire_size_iqr_outlier_rows_flagged_not_removed": int(frame["fire_size_iqr_outlier"].sum()),
        "feature_transformer": {
            "fit_scope": "exploratory cleaned records only; positive event records",
            "target_created": False,
            "transformed_shape": [int(matrix.shape[0]), int(matrix.shape[1])],
            "feature_names": transformed_feature_names,
            "numeric_features": NUMERIC_FEATURES,
            "categorical_features": CATEGORICAL_FEATURES,
            "excluded_post_event_fields": [
                "fire_size", "fire_size_class", "cause fields", "containment fields", "MTBS_ID"
            ],
            "refit_required_for_training": True,
        },
        "outlier_policy": "Flag fire-size IQR outliers; retain them because extreme fires are valid observations.",
        "missing_value_policy": "Preserve missing values in the cleaned record; the saved transformer imputes only its model inputs.",
    }
    report_path.write_text(json.dumps(quality, indent=2), encoding="utf-8")
    LOGGER.info("Saved %s cleaned records to %s", len(frame), output_path)
    LOGGER.info("Saved preprocessor to %s", model_path)
    return frame, quality


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser=argparse.ArgumentParser(description="Clean one CSV or all FPA FOD CSVs in a directory")
    parser.add_argument("--input",type=Path,default=PROJECT_ROOT/"data/raw/fpa_fod_2024.csv")
    parser.add_argument("--output",type=Path,default=PROJECT_ROOT/"data/processed/fpa_fod_2024_clean.csv")
    parser.add_argument("--report",type=Path,default=PROJECT_ROOT/"data/reports/phase_3_preprocessing_quality.json")
    parser.add_argument("--model",type=Path,default=PROJECT_ROOT/"models/fpa_fod_2024_preprocessor.joblib")
    args=parser.parse_args()
    _, quality = clean_fpa_fod(args.input,args.output,args.report,args.model)
    print(json.dumps({key: quality[key] for key in ("input_rows", "output_rows", "exact_duplicate_rows_removed", "duplicate_fod_id_rows_removed", "invalid_coordinate_rows_removed", "invalid_discovery_date_rows_removed", "fire_size_iqr_outlier_rows_flagged_not_removed")}, indent=2))


if __name__ == "__main__":
    main()
