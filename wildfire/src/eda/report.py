"""Generate honest EDA outputs from the cleaned historical fire-event records."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _save_count_plot(
    values: pd.Series,
    *,
    title: str,
    xlabel: str,
    ylabel: str,
    path: Path,
    horizontal: bool = False,
    color: str = "#2e6f5e",
) -> None:
    fig, ax = plt.subplots(figsize=(11, 6), constrained_layout=True)
    if horizontal:
        values.sort_values().plot.barh(ax=ax, color=color)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
    else:
        values.plot.bar(ax=ax, color=color)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", rotation=35)
    ax.set_title(title)
    ax.grid(axis="x" if horizontal else "y", alpha=0.2)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def generate_eda(
    input_path: Path | str | None = None,
    output_dir: Path | str | None = None,
) -> dict:
    input_path = Path(input_path or PROJECT_ROOT / "data/processed/fpa_fod_2020_2024_clean.csv")
    output_dir = Path(output_dir or PROJECT_ROOT / "data/reports/phase_3_eda_2020_2024")
    output_dir.mkdir(parents=True, exist_ok=True)
    if not input_path.is_file():
        raise FileNotFoundError(f"Cleaned dataset not found: {input_path}")

    frame = pd.read_csv(input_path, parse_dates=["discovery_date"])
    if frame.empty:
        raise ValueError("Cleaned dataset is empty; EDA cannot be generated.")
    frame["fire_year"] = pd.to_numeric(frame["fire_year"], errors="coerce")
    frame["month"] = pd.to_numeric(frame["month"], errors="coerce").astype("Int64")
    frame["fire_size"] = pd.to_numeric(frame["fire_size"], errors="coerce")

    monthly = frame.groupby("month", dropna=True).size().reindex(range(1, 13), fill_value=0)
    monthly.index = MONTH_NAMES
    yearly = frame.groupby("fire_year", dropna=True).size().astype("int64")
    by_state = frame["state"].value_counts(dropna=False).rename_axis("state").rename("fire_records")
    cause_column = "nwcg_general_cause"
    by_cause = frame[cause_column].value_counts(dropna=False).rename_axis("cause").rename("fire_records")
    by_county = frame["county"].value_counts(dropna=False).head(25).rename_axis("county").rename("fire_records")

    pd.DataFrame({"month": range(1, 13), "month_name": MONTH_NAMES, "fire_records": monthly.values}).to_csv(
        output_dir / "fire_by_month.csv", index=False
    )
    yearly.rename_axis("fire_year").rename("fire_records").to_csv(output_dir / "fire_by_year.csv")
    by_state.to_csv(output_dir / "fire_by_state.csv")
    by_cause.to_csv(output_dir / "fire_by_cause.csv")
    by_county.to_csv(output_dir / "top_counties.csv")

    _save_count_plot(
        monthly,
        title="Reported U.S. wildfire records by discovery month (2020–2024)",
        xlabel="Discovery month",
        ylabel="Reported fire records",
        path=output_dir / "fire_by_month.png",
    )
    _save_count_plot(
        yearly,
        title="Reported U.S. wildfire records by year (single-year extract)",
        xlabel="Discovery year",
        ylabel="Reported fire records",
        path=output_dir / "fire_by_year.png",
    )
    _save_count_plot(
        by_state.head(20),
        title="Top 20 states/territories by reported fire records (2020–2024)",
        xlabel="Reported fire records",
        ylabel="State/territory code",
        path=output_dir / "fire_by_state_top20.png",
        horizontal=True,
    )
    _save_count_plot(
        by_cause,
        title="Reported records by general cause (2020–2024)",
        xlabel="Reported fire records",
        ylabel="Reported general cause",
        path=output_dir / "fire_by_cause.png",
        horizontal=True,
        color="#a65f35",
    )

    year_label=f"{int(frame.fire_year.min())}–{int(frame.fire_year.max())}"
    locations_path = output_dir / "fire_locations_2020_2024.png"
    fig, ax = plt.subplots(figsize=(12, 7), constrained_layout=True)
    points = ax.scatter(
        frame["longitude"].sample(min(100000,len(frame)),random_state=42),
        frame["latitude"].sample(min(100000,len(frame)),random_state=42),
        c=frame["month"].sample(min(100000,len(frame)),random_state=42),
        cmap="viridis",
        s=3,
        alpha=0.45,
        linewidths=0,
        rasterized=True,
    )
    cbar = fig.colorbar(points, ax=ax, ticks=range(1, 13))
    cbar.set_label("Discovery month")
    cbar.ax.set_yticklabels(MONTH_NAMES)
    ax.set_title(f"Historical fire-origin points by discovery month ({year_label}; no basemap; sampled to 100,000 max)")
    ax.set_xlabel("Longitude (degrees)")
    ax.set_ylabel("Latitude (degrees)")
    ax.grid(alpha=0.2)
    fig.savefig(locations_path, dpi=160, bbox_inches="tight")
    plt.close(fig)

    sizes = frame.loc[frame["fire_size"].gt(0), "fire_size"].dropna()
    size_summary = {
        "unit": "acres",
        "count": int(sizes.count()),
        "minimum": float(sizes.min()),
        "median": float(sizes.median()),
        "p90": float(sizes.quantile(0.90)),
        "p95": float(sizes.quantile(0.95)),
        "p99": float(sizes.quantile(0.99)),
        "maximum": float(sizes.max()),
        "iqr_outlier_count_flagged_not_removed": int(frame["fire_size_iqr_outlier"].sum()),
    }
    (output_dir / "fire_size_summary.json").write_text(json.dumps(size_summary, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(11, 6), constrained_layout=True)
    ax.hist(np.log10(sizes), bins=60, color="#c18d2d", edgecolor="white", linewidth=0.25)
    ax.set_title(f"Reported final fire-size distribution ({year_label} extract)")
    ax.set_xlabel("log10(final fire size in acres)")
    ax.set_ylabel("Reported fire records")
    ax.grid(axis="y", alpha=0.2)
    fig.savefig(output_dir / "fire_size_distribution.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    availability_rows = [
        ("latitude", "available", "FPA FOD fire-origin coordinate"),
        ("longitude", "available", "FPA FOD fire-origin coordinate"),
        ("discovery_date", "available", f"FPA FOD discovery date; {year_label} extracts"),
        ("discovery_time", "partially available", "Source time is missing for some records; timezone not assigned"),
        ("fire_size", "available", "FPA FOD final size in acres; strongly right-skewed"),
        ("fire_cause", "available", "Reported event cause; post-event field, not a pre-fire predictor"),
        ("temperature", "unavailable", "Not present in FPA FOD; ERA5 not downloaded"),
        ("relative_humidity", "unavailable", "Not present in FPA FOD; ERA5 not downloaded"),
        ("wind_speed_direction", "unavailable", "Not present in FPA FOD; ERA5 not downloaded"),
        ("rainfall", "unavailable", "Not present in FPA FOD; ERA5 not downloaded"),
        ("fire_radiative_power", "unavailable", "Not present in FPA FOD; FIRMS not downloaded"),
        ("elevation_slope", "unavailable", "Not present in FPA FOD; USGS 3DEP not downloaded"),
        ("vegetation_land_cover", "unavailable", "Not present in FPA FOD; Annual NLCD not downloaded"),
        ("risk_category", "not assigned", "No risk-label method is established in Phase 3"),
        ("confirmed_no_fire_labels", "unavailable", "Incident records contain positive reports, not confirmed negatives"),
    ]
    availability = pd.DataFrame(availability_rows, columns=["feature", "availability", "notes"])
    availability.to_csv(output_dir / "feature_availability.csv", index=False)

    first_date = frame["discovery_date"].min().date().isoformat()
    last_date = frame["discovery_date"].max().date().isoformat()
    peak_month = str(monthly.idxmax())
    peak_month_count = int(monthly.max())
    top_state = str(by_state.index[0])
    top_state_count = int(by_state.iloc[0])
    top_cause = str(by_cause.index[0])
    top_cause_count = int(by_cause.iloc[0])
    missing_counts = {str(k): int(v) for k, v in frame.isna().sum().items() if v}

    summary = {
        "source": "USDA Forest Service FPA FOD 7th Edition",
        "source_file": "data/raw/fpa_fod_2020.csv through data/raw/fpa_fod_2024.csv",
        "record_scope": f"Fire reports from {year_label}; these are not confirmed no-fire samples",
        "records": int(len(frame)),
        "unique_fod_ids": int(frame["fod_id"].nunique()),
        "discovery_date_range": [first_date, last_date],
        "month_with_most_reports": {"month": peak_month, "count": peak_month_count},
        "top_state_or_territory": {"code": top_state, "count": top_state_count},
        "most_reported_cause_category": {"cause": top_cause, "count": top_cause_count},
        "fire_size_acres": size_summary,
        "missing_values_in_cleaned_file": missing_counts,
        "yearly_trend_limit": "Descriptive counts across five years; reporting practices and the 2026-edition source may affect comparisons.",
        "environmental_analyses": "Temperature, humidity, wind, rainfall, and FRP are unavailable in the local source extract.",
        "risk_labels": "No risk categories or no-fire samples were fabricated or assigned.",
        "figures": [
            "fire_by_month.png",
            "fire_by_year.png",
            "fire_by_state_top20.png",
            "fire_by_cause.png",
            "fire_locations_2020_2024.png",
            "fire_size_distribution.png",
        ],
    }
    (output_dir / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    markdown = f'''# Phase 3 EDA summary\n\nSource: USDA Forest Service FPA FOD 7th Edition, local {year_label} extracts.\n\n- Cleaned event records: {len(frame):,}\n- Discovery dates: {first_date} through {last_date}\n- Month with most reports: {peak_month} ({peak_month_count:,})\n- Most frequent state/territory code: {top_state} ({top_state_count:,})\n- Most frequent reported cause category: {top_cause} ({top_cause_count:,})\n- Fire-size median: {size_summary['median']:,.2f} acres; 99th percentile: {size_summary['p99']:,.2f} acres; maximum: {size_summary['maximum']:,.2f} acres. Fire-size IQR outliers are flagged, not removed.\n\n## Figures\n\n- `fire_by_month.png`\n- `fire_by_year.png` — descriptive counts across five years; reporting changes can affect comparisons.\n- `fire_by_state_top20.png`\n- `fire_by_cause.png`\n- `fire_locations_2020_2024.png` — sampled actual FPA FOD origin coordinates, without basemap boundaries.\n- `fire_size_distribution.png` — log10 of reported acres because the size distribution is heavily right-skewed.\n\n## Analyses not supported by this local dataset\n\nThe FPA FOD extract has no temperature, relative humidity, wind, rainfall, FRP, elevation, slope, or vegetation fields. ERA5, USGS terrain, Annual NLCD, and NASA FIRMS have not been downloaded. Their rows in `feature_availability.csv` identify the reason. No ignition risk categories, confirmed no-fire labels, or fire boundaries were created.\n'''
    (output_dir / "phase_3_eda_summary.md").write_text(markdown, encoding="utf-8")
    return summary


def main() -> None:
    result = generate_eda()
    print(json.dumps({
        "records": result["records"],
        "discovery_date_range": result["discovery_date_range"],
        "month_with_most_reports": result["month_with_most_reports"],
        "outputs": str(PROJECT_ROOT / "data/reports/phase_3_eda_2020_2024"),
    }, indent=2))


if __name__ == "__main__":
    main()
