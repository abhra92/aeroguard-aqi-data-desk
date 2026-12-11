#!/usr/bin/env python3
"""Download and normalise CPCB city AQI bulletins for BigQuery (zero dependencies).

Source: "Air Quality Index for Indian Cities 2015-2023", Zenodo record 11146316,
curated from the Central Pollution Control Board's daily AQI bulletins.
License: CC BY 4.0 (see data/DATA_LICENSE.md).

The raw file's column names are matched flexibly and mapped to one fixed schema,
so the SQL in sql/ never depends on the raw header spelling:

    date, city, aqi, aqi_category, prominent_pollutant, stations

Usage:
    python3 data/prepare_aqi_data.py --download --output data/generated/city_daily_aqi.csv
    python3 data/prepare_aqi_data.py --input my_raw.csv --output data/generated/city_daily_aqi.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path

ZENODO_RECORD_API = "https://zenodo.org/api/records/11146316"
OUTPUT_COLUMNS = ["date", "city", "aqi", "aqi_category", "prominent_pollutant", "stations"]

# Candidate raw header names (compared after lower-casing and removing non-alphanumerics).
COLUMN_CANDIDATES = {
    "date": ["date", "bulletindate", "day"],
    "city": ["city", "cityname", "area", "location"],
    "aqi": ["aqi", "indexvalue", "aqivalue", "index", "airqualityindex", "cityaqi"],
    "aqi_category": ["airquality", "aqicategory", "category", "aqibucket", "airqualitycategory"],
    "prominent_pollutant": [
        "prominentpollutant",
        "prominentpollutants",
        "prominentparameter",
        "responsiblepollutant",
        "pollutant",
    ],
    "stations": [
        "noofstations",
        "nostations",
        "numberofstations",
        "numberofmonitoringstations",
        "stations",
        "stationcount",
        "basedonnumberofmonitoringstations",
    ],
}
REQUIRED = ["date", "city", "aqi"]

CATEGORIES = [
    (0, 50, "Good"),
    (51, 100, "Satisfactory"),
    (101, 200, "Moderate"),
    (201, 300, "Poor"),
    (301, 400, "Very Poor"),
    (401, 500, "Severe"),
]

POLLUTANT_CODES = {
    "pm25": "PM2.5",
    "pm2.5": "PM2.5",
    "pm10": "PM10",
    "no2": "NO2",
    "so2": "SO2",
    "nh3": "NH3",
    "o3": "O3",
    "co": "CO",
    "pb": "Pb",
}

DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%d-%b-%Y", "%d %b %Y", "%d.%m.%Y"]


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def map_columns(header: list[str]) -> dict[str, str]:
    """Return {standard_name: raw_header} for every column we can recognise."""
    keyed = {_key(h): h for h in header}
    mapping: dict[str, str] = {}
    for std, candidates in COLUMN_CANDIDATES.items():
        for cand in candidates:
            if cand in keyed and keyed[cand] not in mapping.values():
                mapping[std] = keyed[cand]
                break
    missing = [c for c in REQUIRED if c not in mapping]
    if missing:
        raise SystemExit(
            f"Could not find required column(s) {missing} in the raw header {header}. "
            "Add the raw name to COLUMN_CANDIDATES in data/prepare_aqi_data.py."
        )
    return mapping


def category_for(aqi: int) -> str:
    for low, high, name in CATEGORIES:
        if low <= aqi <= high:
            return name
    return "Severe" if aqi > 500 else ""


def parse_date(raw: str) -> date | None:
    raw = raw.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def normalise_city(raw: str) -> str:
    return re.sub(r"\s+", " ", raw).strip()


def normalise_category(raw: str) -> str:
    cleaned = re.sub(r"[^a-z]", "", raw.lower())
    for _, _, name in CATEGORIES:
        if cleaned == re.sub(r"[^a-z]", "", name.lower()):
            return name
    return raw.strip()


def normalise_pollutants(raw: str) -> str:
    """'PM 2.5 & pm10' -> 'PM2.5,PM10' (RULE-POL-01 in the data dictionary)."""
    if not raw or not raw.strip():
        return ""
    parts = re.split(r"[,;&/+]|\band\b", raw, flags=re.IGNORECASE)
    codes: list[str] = []
    for part in parts:
        key = re.sub(r"[\s_\-]", "", part.lower())
        if not key:
            continue
        code = POLLUTANT_CODES.get(key, part.strip().upper())
        if code not in codes:
            codes.append(code)
    return ",".join(codes)


def normalise(input_path: Path, output_path: Path) -> dict[str, int]:
    stats = {"rows_in": 0, "rows_out": 0, "bad_date": 0, "bad_aqi": 0, "duplicates": 0, "category_mismatch": 0}
    seen: set[tuple[str, str]] = set()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open(newline="", encoding="utf-8-sig") as fin, output_path.open(
        "w", newline="", encoding="utf-8"
    ) as fout:
        reader = csv.DictReader(fin)
        mapping = map_columns(reader.fieldnames or [])
        print("==> Column mapping (standard <- raw):")
        for std in OUTPUT_COLUMNS:
            print(f"    {std:<20} <- {mapping.get(std, '(not in raw file)')}")
        writer = csv.DictWriter(fout, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()

        for row in reader:
            stats["rows_in"] += 1
            day = parse_date(row[mapping["date"]] or "")
            if day is None:
                stats["bad_date"] += 1
                continue
            try:
                aqi = int(round(float((row[mapping["aqi"]] or "").strip())))
            except ValueError:
                stats["bad_aqi"] += 1
                continue
            if aqi < 0 or aqi > 500:
                stats["bad_aqi"] += 1
                continue
            city = normalise_city(row[mapping["city"]] or "")
            dedupe_key = (day.isoformat(), city.lower())
            if dedupe_key in seen:
                stats["duplicates"] += 1
                continue
            seen.add(dedupe_key)

            stored_category = normalise_category(row.get(mapping.get("aqi_category", ""), "") or "")
            if stored_category and stored_category != category_for(aqi):
                stats["category_mismatch"] += 1
            stations_raw = (row.get(mapping.get("stations", ""), "") or "").strip()
            stations = re.sub(r"[^0-9]", "", stations_raw.split("#")[0])

            writer.writerow(
                {
                    "date": day.isoformat(),
                    "city": city,
                    "aqi": aqi,
                    "aqi_category": stored_category or category_for(aqi),
                    "prominent_pollutant": normalise_pollutants(
                        row.get(mapping.get("prominent_pollutant", ""), "") or ""
                    ),
                    "stations": stations,
                }
            )
            stats["rows_out"] += 1
    return stats


def download(dest_dir: Path) -> Path:
    """Fetch the master CSV listed in the Zenodo record's own file list."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(ZENODO_RECORD_API, timeout=60) as resp:
        record = json.load(resp)
    files = [f for f in record.get("files", []) if f.get("key", "").lower().endswith(".csv")]
    if not files:
        raise SystemExit("No CSV file found in the Zenodo record.")
    master = next((f for f in files if "master" in f["key"].lower()), files[0])
    target = dest_dir / master["key"]
    print(f"==> Downloading {master['key']} ({master.get('size', '?')} bytes) from Zenodo...")
    urllib.request.urlretrieve(master["links"]["self"], target)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--download", action="store_true", help="Download the master CSV from Zenodo first")
    parser.add_argument("--input", type=Path, help="Raw CSV path (skip if --download)")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/generated/city_daily_aqi.csv"))
    args = parser.parse_args()

    if args.download:
        raw = download(args.raw_dir)
    elif args.input:
        raw = args.input
    else:
        parser.error("Pass --download or --input")

    stats = normalise(raw, args.output)
    print("==> Summary:", json.dumps(stats))
    print(f"==> Wrote {args.output}")
    return 0 if stats["rows_out"] > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
