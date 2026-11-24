"""Normalize an official FSI or NASA FIRMS point export for the India map.

Input must be a CSV downloaded from an official fire-data portal. This does not
deduplicate detections or infer incident perimeters.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/processed/india_fire_detections_clean.csv"
META = ROOT / "data/raw/india_fire_detections.metadata.json"

ALIASES = {
    "latitude": ["latitude", "lat", "y"],
    "longitude": ["longitude", "lon", "long", "x"],
    "acq_date": ["acq_date", "date", "fire_date", "detection_date", "date_time", "datetime"],
    "acq_time": ["acq_time", "time", "detection_time"],
    "sensor": ["satellite", "sensor", "instrument"],
    "confidence": ["confidence", "conf", "confidence_level"],
    "frp": ["frp", "fire_radiative_power"],
    "state": ["state", "state_name", "admin1", "province"],
}


def normalize(source: Path, source_name: str) -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(source, low_memory=False)
    raw.columns = [re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_") for c in raw.columns]
    rename = {}
    for target, candidates in ALIASES.items():
        found = next((candidate for candidate in candidates if candidate in raw.columns), None)
        if found:
            rename[found] = target
    raw = raw.rename(columns=rename)
    required = {"latitude", "longitude", "acq_date"}
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns after alias mapping: {', '.join(sorted(missing))}")
    df = raw[[column for column in ALIASES if column in raw.columns]].copy()
    df["latitude"] = pd.to_numeric(df.latitude, errors="coerce")
    df["longitude"] = pd.to_numeric(df.longitude, errors="coerce")
    df["acq_date"] = pd.to_datetime(df.acq_date, errors="coerce", utc=True).dt.tz_convert(None)
    df = df.dropna(subset=["latitude", "longitude", "acq_date"])
    df = df[df.latitude.between(6.0, 38.0) & df.longitude.between(67.0, 98.0)].copy()
    if df.empty:
        raise ValueError("No valid India detection rows remain; check date format and coordinate columns.")
    for col in ("confidence", "frp"):
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["country"] = "India"
    df.to_csv(OUT, index=False)
    metadata = {
        "dataset": "India satellite fire detection observations",
        "source_name": source_name,
        "source_file_name": source.name,
        "source_file_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "imported_at_utc": datetime.now(timezone.utc).isoformat(),
        "record_count": int(len(df)),
        "dropped_invalid_or_out_of_country_rows": int(len(raw) - len(df)),
        "coverage_start": df.acq_date.min().date().isoformat(),
        "coverage_end": df.acq_date.max().date().isoformat(),
        "columns": list(df.columns),
        "interpretation": "Satellite fire detections; not deduplicated incidents, confirmed perimeters, or forecasts.",
        "source_url": "https://fsiforestfire.gov.in/ArchivalData/Search",
        "alternate_source_url": "https://firms.modaps.eosdis.nasa.gov/download/",
    }
    META.parent.mkdir(parents=True, exist_ok=True)
    META.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return df, metadata


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Official FSI or FIRMS point CSV export")
    parser.add_argument("--source", default="FSI archive", help="Source label saved to the metadata sidecar")
    args = parser.parse_args()
    source = args.csv if args.csv.is_absolute() else Path.cwd() / args.csv
    try:
        df, meta = normalize(source, args.source)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Imported {len(df):,} India detections ({meta['coverage_start']} to {meta['coverage_end']}) to {OUT}")
    print(f"Source metadata: {META}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
