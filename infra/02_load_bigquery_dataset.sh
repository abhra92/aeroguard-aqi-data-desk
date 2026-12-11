#!/usr/bin/env bash
# Downloads the CPCB city AQI bulletins (Zenodo, CC BY 4.0), normalises them,
# loads them into BigQuery and builds the analytics views. Safe to re-run.
set -euo pipefail

if [[ -f ".env" ]]; then
  # shellcheck disable=SC1091
  source ".env"
fi

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
BQ_DATASET="${BQ_DATASET:-aqi_ds}"
BQ_LOCATION="${BQ_LOCATION:-US}"
CLEAN_CSV="data/generated/city_daily_aqi.csv"

echo "==> Step 1: Downloading and normalising the CPCB bulletins..."
if [[ -n "${RAW_CSV:-}" ]]; then
  python3 data/prepare_aqi_data.py --input "${RAW_CSV}" --output "${CLEAN_CSV}"
else
  python3 data/prepare_aqi_data.py --download --output "${CLEAN_CSV}"
fi

echo "==> Step 2: Creating dataset ${PROJECT_ID}:${BQ_DATASET} (${BQ_LOCATION})..."
bq --project_id="${PROJECT_ID}" mk \
  --dataset \
  --location="${BQ_LOCATION}" \
  --description="CPCB city AQI bulletins 2015-2023 (Zenodo 11146316, CC BY 4.0) for AeroGuard Data Desk" \
  "${PROJECT_ID}:${BQ_DATASET}" || true

echo "==> Step 3: Loading city_daily_aqi..."
bq --project_id="${PROJECT_ID}" load \
  --source_format=CSV \
  --skip_leading_rows=1 \
  --replace \
  "${PROJECT_ID}:${BQ_DATASET}.city_daily_aqi" \
  "${CLEAN_CSV}" \
  date:DATE,city:STRING,aqi:INT64,aqi_category:STRING,prominent_pollutant:STRING,stations:INT64

echo "==> Step 4: Building views..."
sed -e "s/{{PROJECT_ID}}/${PROJECT_ID}/g" -e "s/{{BQ_DATASET}}/${BQ_DATASET}/g" \
  sql/01_views.sql | bq --project_id="${PROJECT_ID}" query --use_legacy_sql=false

echo "==> Dataset ready. Coverage check:"
# Note: `rows` is a reserved word in BigQuery, so the alias is row_count.
bq --project_id="${PROJECT_ID}" query --use_legacy_sql=false "
SELECT COUNT(*) AS row_count, COUNT(DISTINCT city_key) AS cities,
       MIN(date) AS first_day, MAX(date) AS last_day
FROM \`${PROJECT_ID}.${BQ_DATASET}.v_city_daily_aqi\`;
"
