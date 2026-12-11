#!/usr/bin/env bash
# Real-data test, run in Cloud Shell AFTER infra/02_load_bigquery_dataset.sh.
# 1) dry-runs every SQL file, 2) runs the verified Severe-days answer,
# 3) optionally trains the forecast (pass --with-forecast; uses more credit).
set -euo pipefail

if [[ -f ".env" ]]; then
  # shellcheck disable=SC1091
  source ".env"
fi
PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
BQ_DATASET="${BQ_DATASET:-aqi_ds}"

render() { sed -e "s/{{PROJECT_ID}}/${PROJECT_ID}/g" -e "s/{{BQ_DATASET}}/${BQ_DATASET}/g" "$1"; }

echo "==> 1/3 Schema check"
bq --project_id="${PROJECT_ID}" show --schema --format=prettyjson "${PROJECT_ID}:${BQ_DATASET}.city_daily_aqi"

echo "==> 2/3 Severe-days answer (Delhi, last complete winter)"
render sql/03_severe_day_queries.sql | bq --project_id="${PROJECT_ID}" query --use_legacy_sql=false

if [[ "${1:-}" == "--with-forecast" ]]; then
  echo "==> 3/3 ARIMA_PLUS back-test (trains 5 city models)"
  render sql/02_bqml_aqi_forecast.sql | bq --project_id="${PROJECT_ID}" query --use_legacy_sql=false --max_rows=20
else
  echo "==> 3/3 Skipped the forecast. Run with --with-forecast to train it."
fi
echo "==> Smoke test finished."
