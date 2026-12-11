# AQI Data Dictionary: CPCB City AQI Bulletins (India)

Read this file **before** answering any question that depends on AQI categories,
pollutant codes, seasons, missing days or city names. Cite the rule ID you used
(for example `RULE-SEASON-01`) in your answer.

> **Source data:** "Air Quality Index for Indian Cities 2015–2023", Zenodo record
> 11146316 (curated from CPCB daily AQI bulletins). License: CC BY 4.0.
> **AQI ranges:** CPCB National Air Quality Index (2014).

---

## 1. Table: `city_daily_aqi` (and view `v_city_daily_aqi`)

One row per city per bulletin day. `data/prepare_aqi_data.py` maps the raw
Zenodo header to these fixed names, so SQL never depends on the raw spelling.

| Column | Type | Meaning |
|---|---|---|
| `date` | DATE | Bulletin date (IST). At most one bulletin per city per day. |
| `city` | STRING | City name as printed in the bulletin. See RULE-CITY-01. |
| `aqi` | INT64 | City-average AQI, 0–500. See section 2. |
| `aqi_category` | STRING | Category as printed in the bulletin (raw table). The view re-derives it from `aqi` (RULE-CAT-01) and keeps the printed one as `stored_category`. |
| `prominent_pollutant` | STRING | Comma-separated pollutant codes, for example `PM2.5,PM10`. See section 3. |
| `stations` | INT64 | Monitoring stations behind the city average, when the bulletin gives it. |

The view `v_city_daily_aqi` adds `city_key` (lower-case, trimmed),
`is_bad_air_day`, `is_severe_day`, `winter_start_year` and `season`.
The view `v_pollutant_days` has one row per city, day and pollutant.

> Check the column mapping the load script prints on first run. If a raw column
> wasn't recognised, add its name to `COLUMN_CANDIDATES` in the script.

---

## 2. AQI categories (CPCB National AQI)

| Category | AQI range | Plain meaning |
|---|---|---|
| Good | 0–50 | Minimal impact |
| Satisfactory | 51–100 | Minor breathing discomfort for sensitive people |
| Moderate | 101–200 | Discomfort for people with lung or heart disease, children, older adults |
| Poor | 201–300 | Breathing discomfort for most people on long exposure |
| Very Poor | 301–400 | Respiratory illness on long exposure |
| Severe | 401–500 | Affects healthy people; serious for people with existing disease |

- **RULE-CAT-01:** Derive the category from `aqi` using the ranges above. If the
  stored `aqi_category` disagrees with the range, trust `aqi` and report the mismatch.
- **RULE-CAT-02:** "Bad air day" means **Poor or worse** (AQI ≥ 201) unless the
  user defines it differently. "Severe day" means AQI ≥ 401.
- **RULE-CAT-03:** The city AQI is the **highest** pollutant sub-index of the day,
  not an average of pollutants. Never average AQI across pollutants.

---

## 3. Pollutant codes and breakpoints

Concentrations in µg/m³, except CO in mg/m³. PM, NO2, SO2 and NH3 use 24-hour
averages; O3 and CO use 8-hour averages.

| Code | Pollutant | Good | Satisfactory | Moderate | Poor | Very Poor | Severe |
|---|---|---|---|---|---|---|---|
| `PM2.5` | Fine particulate matter | 0–30 | 31–60 | 61–90 | 91–120 | 121–250 | 250+ |
| `PM10` | Coarse particulate matter | 0–50 | 51–100 | 101–250 | 251–350 | 351–430 | 430+ |
| `NO2` | Nitrogen dioxide | 0–40 | 41–80 | 81–180 | 181–280 | 281–400 | 400+ |
| `SO2` | Sulphur dioxide | 0–40 | 41–80 | 81–380 | 381–800 | 801–1600 | 1600+ |
| `NH3` | Ammonia | 0–200 | 201–400 | 401–800 | 801–1200 | 1200–1800 | 1800+ |
| `O3` | Ozone | 0–50 | 51–100 | 101–168 | 169–208 | 209–748 | 748+ |
| `CO` | Carbon monoxide | 0–1.0 | 1.1–2.0 | 2.1–10 | 10.1–17 | 17.1–34 | 34+ |

- **RULE-POL-01:** `prominent_pollutant` may hold more than one code separated by
  commas (for example `PM2.5,PM10`). Split it before counting; a day counts once
  for each pollutant listed.
- **RULE-POL-02:** "Particulate matter" or "PM" means `PM2.5` or `PM10`.
- **RULE-POL-03:** This table holds **no concentrations**, only the AQI and the
  pollutant name. Never claim a µg/m³ value from it.

---

## 4. Seasons (project convention, not a CPCB definition)

- **RULE-SEASON-01:** **Winter** = 1 November to the last day of February.
  A winter is named by its start year: "winter 2022" = 2022-11-01 to 2023-02-28.
- **RULE-SEASON-02:** "Last winter" = the most recent complete winter in the data.
  The data ends in 2023, so say which winter you used.
- **RULE-SEASON-03:** Post-monsoon = October–November; monsoon = June–September;
  summer = March–May. Say when a question's season overlaps two definitions.

---

## 5. Missing days and coverage

- **RULE-GAP-01:** A city has **no bulletin** on some days. Never fill or impute
  missing days for counts. Count only days that have a row.
- **RULE-GAP-02:** Always report coverage next to a count, for example
  "38 Severe days out of 112 bulletin days (of 120 calendar days)".
- **RULE-GAP-03:** Cities joined the bulletin in different years. When comparing
  cities, use only the date range all of them cover, and say so.
- **RULE-GAP-04:** For forecasting (`ARIMA_PLUS`), gaps are acceptable; let BigQuery
  ML handle them and do not insert zero rows.

---

## 6. Cities

- **RULE-CITY-01:** Match city names case-insensitively and trim spaces. Check
  `SELECT DISTINCT city` before filtering; spellings can differ
  (for example Bengaluru / Bangalore, Gurugram / Gurgaon). If more than one
  spelling exists, ask the user which to use or include both and say so.
- **RULE-CITY-02:** A city value is a city average, not one station. Don't describe
  it as a reading "at" a specific place.

---

## 7. Worked example (the demo question)

**Question:** "How many Severe days did Delhi have last winter, and which pollutant drove them?"

1. RULE-SEASON-02 → latest complete winter in the data (state it).
2. RULE-SEASON-01 → date range 1 Nov to end of Feb.
3. RULE-CITY-01 → confirm the spelling of Delhi.
4. RULE-CAT-02 → Severe = `aqi >= 401`.
5. RULE-POL-01 → split `prominent_pollutant` and count by code.
6. RULE-GAP-02 → report Severe days, bulletin days and calendar days.

Verified SQL for this answer lives in `sql/03_severe_day_queries.sql`.
