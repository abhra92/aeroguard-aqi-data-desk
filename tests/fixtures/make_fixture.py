#!/usr/bin/env python3
"""Builds tests/fixtures/sample_raw_bulletins.csv: a SMALL SYNTHETIC file for offline tests.

It imitates the shape of a raw bulletin export (odd header names, dd-mm-yyyy dates,
multi-pollutant cells, a duplicate, a bad AQI, a missing day and a city spelling
variant). The numbers are made up and are NOT real CPCB data.
"""
import csv
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).with_name("sample_raw_bulletins.csv")
START, END = date(2021, 10, 1), date(2023, 3, 15)
CITIES = {"Delhi": 0, "Kolkata": -90, "Bengaluru": -220}


def aqi_for(city_offset: int, d: date) -> int:
    winter_boost = {11: 260, 12: 300, 1: 280, 2: 150}.get(d.month, 0)
    wobble = (d.toordinal() * 37) % 140
    return max(20, min(500, 80 + winter_boost + wobble + city_offset))


def pollutant_for(aqi: int, d: date) -> str:
    if aqi >= 401:
        return ["PM2.5", "PM2.5, PM10", "PM 2.5 & NO2"][d.toordinal() % 3]
    return ["PM10", "O3", "PM2.5", "CO"][d.toordinal() % 4]


rows = []
d = START
while d <= END:
    for city, off in CITIES.items():
        if city == "Delhi" and d in (date(2022, 12, 25), date(2023, 1, 10)):
            continue  # missing bulletin days
        aqi = aqi_for(off, d)
        rows.append([city, d.strftime("%d-%m-%Y"), aqi, "", pollutant_for(aqi, d), "12"])
    d += timedelta(days=1)

# City spelling variant fills one of the missing Delhi days.
rows.append(["delhi ", "10-01-2023", 455, "Severe", "PM2.5", "11"])
# Exact duplicate of an existing row.
rows.append(rows[5])
# Unusable AQI.
rows.append(["Kolkata", "16-03-2023", "NA", "", "", ""])

with OUT.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["City", "date", "Index Value", "Air Quality", "Prominent Pollutant", "No. Stations"])
    w.writerows(rows)
print(f"Wrote {OUT} ({len(rows)} rows)")
