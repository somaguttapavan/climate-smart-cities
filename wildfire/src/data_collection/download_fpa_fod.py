"""Download a year of FPA FOD records from the USDA Forest Service ArcGIS service.

This collector pages through the public feature service and writes source fields
without imputing values. ArcGIS dates remain Unix epoch milliseconds in the raw CSV.
"""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from http.client import IncompleteRead
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SERVICE_URL = (
    "https://apps.fs.usda.gov/arcx/rest/services/EDW/"
    "EDW_FireOccurrenceCurrentEdition_01/MapServer/0/query"
)
SOURCE_EDITION = "FPA_FOD_20260615 (7th Edition)"
PAGE_SIZE = 2000
FIELDS = [
    "fod_id",
    "fpa_id",
    "fire_year",
    "discovery_date",
    "discovery_doy",
    "discovery_time",
    "cont_date",
    "cont_doy",
    "cont_time",
    "fire_size",
    "fire_size_class",
    "nwcg_cause_classification",
    "nwcg_general_cause",
    "source_system",
    "nwcg_reporting_agency",
    "state",
    "county",
    "latitude",
    "longitude",
    "mtbs_id",
]


def request_json(params: dict[str, str], *, retries: int = 6) -> dict:
    url = f"{SERVICE_URL}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "WildfireRiskMapping/0.1 (research data collection)"})
    for attempt in range(retries):
        try:
            with urlopen(request, timeout=90) as response:
                payload = json.load(response)
            if "error" in payload:
                raise RuntimeError(f"Forest Service API error: {payload['error']}")
            return payload
        except (
            HTTPError,
            URLError,
            TimeoutError,
            ConnectionError,
            IncompleteRead,
            json.JSONDecodeError,
        ) as exc:
            if attempt + 1 == retries:
                raise RuntimeError(f"Request failed after {retries} attempts: {exc}") from exc
            time.sleep(2 ** attempt)
    raise RuntimeError("Request retries exhausted")


def count_year(year: int) -> int:
    payload = request_json(
        {
            "where": f"fire_year={year}",
            "returnCountOnly": "true",
            "f": "json",
        }
    )
    return int(payload["count"])


def fetch_year(year: int, output_path: Path) -> tuple[int, Path]:
    expected_count = count_year(year)
    if expected_count <= 0:
        raise RuntimeError(f"The source reports no FPA FOD records for {year}.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = output_path.with_suffix(output_path.suffix + ".part")
    metadata_path = output_path.with_suffix(output_path.suffix + ".metadata.json")
    seen_ids: set[str] = set()
    received = 0

    def fetch_page(offset: int) -> tuple[int, list[dict]]:
        payload = request_json(
            {
                "where": f"fire_year={year}",
                "outFields": ",".join(FIELDS),
                "returnGeometry": "false",
                "orderByFields": "fod_id",
                "resultRecordCount": str(PAGE_SIZE),
                "resultOffset": str(offset),
                "f": "json",
            }
        )
        features = payload.get("features", [])
        expected_page = min(PAGE_SIZE, expected_count - offset)
        if len(features) != expected_page:
            raise RuntimeError(
                f"Expected {expected_page} features at offset {offset}; received {len(features)}."
            )
        return offset, [feature.get("attributes", {}) for feature in features]

    try:
        offsets = range(0, expected_count, PAGE_SIZE)
        with temp_path.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore")
            writer.writeheader()
            # Keep a small concurrency window so a multi-page extract is practical
            # without issuing a large burst against the public map service.
            with ThreadPoolExecutor(max_workers=4) as executor:
                for offset, attributes_page in executor.map(fetch_page, offsets):
                    for attributes in attributes_page:
                        fod_id = str(attributes.get("fod_id", ""))
                        if not fod_id or fod_id in seen_ids:
                            raise RuntimeError(
                                f"Missing or duplicate FOD_ID at offset {offset}: {fod_id!r}"
                            )
                        seen_ids.add(fod_id)
                        writer.writerow(attributes)
                    received += len(attributes_page)
                    print(f"Fetched {received:,}/{expected_count:,} records for {year}", flush=True)

        if received != expected_count or len(seen_ids) != expected_count:
            raise RuntimeError(
                f"Record validation failed: expected {expected_count}, received {received}, "
                f"unique IDs {len(seen_ids)}."
            )
        temp_path.replace(output_path)
        metadata = {
            "dataset": "USDA Forest Service FPA FOD",
            "edition": SOURCE_EDITION,
            "year": year,
            "record_count": received,
            "unique_fod_id_count": len(seen_ids),
            "format": "CSV (ArcGIS REST attributes; no geometry column)",
            "source_service": SERVICE_URL.rsplit("/query", 1)[0],
            "source_query": f"fire_year={year}",
            "source_fields": FIELDS,
            "discovery_date_representation": "Unix epoch milliseconds (UTC)",
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return received, metadata_path
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, required=True, help="Discovery year to download")
    parser.add_argument(
        "--output",
        type=Path,
        help="Output CSV path; relative paths are rooted at the project directory",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    output_path = args.output or Path("data/raw") / f"fpa_fod_{args.year}.csv"
    if not output_path.is_absolute():
        output_path = project_root / output_path

    try:
        count, metadata_path = fetch_year(args.year, output_path)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Saved {count:,} source records to {output_path}")
    print(f"Saved acquisition metadata to {metadata_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
