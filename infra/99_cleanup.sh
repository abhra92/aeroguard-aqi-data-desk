#!/usr/bin/env bash
# Deletes the lab's BigQuery dataset (table, views and the ARIMA_PLUS model).
# Stop any Colab Enterprise runtime you started separately.
set -euo pipefail

if [[ -f ".env" ]]; then
  # shellcheck disable=SC1091
  source ".env"
fi

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
BQ_DATASET="${BQ_DATASET:-aqi_ds}"

read -r -p "Delete BigQuery dataset ${PROJECT_ID}:${BQ_DATASET} and everything in it? [y/N] " CONFIRM
if [[ "${CONFIRM}" =~ ^[Yy]$ ]]; then
  bq --project_id="${PROJECT_ID}" rm -r -f -d "${PROJECT_ID}:${BQ_DATASET}"
  echo "==> Deleted ${PROJECT_ID}:${BQ_DATASET}."
else
  echo "==> Cleanup cancelled."
fi
