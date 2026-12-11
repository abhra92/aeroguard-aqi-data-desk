#!/usr/bin/env bash
# Enables the Google Cloud APIs this lab needs and grants least-privilege IAM roles
# for BigQuery Studio, BigQuery ML and the Gemini Data Science Agent in Colab Enterprise.
# Adapted from AbiramiSukumaran/project-01-data-science-agent (Apache-2.0); Spark/Dataproc removed.
set -euo pipefail

if [[ -f ".env" ]]; then
  # shellcheck disable=SC1091
  source ".env"
fi

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
PRINCIPAL_EMAIL="${PRINCIPAL_EMAIL:?Set PRINCIPAL_EMAIL (e.g., user:you@example.com)}"

echo "==> Setting active project: ${PROJECT_ID}"
gcloud config set project "${PROJECT_ID}"

echo "==> Enabling required APIs..."
gcloud services enable \
  bigquery.googleapis.com \
  cloudaicompanion.googleapis.com \
  dataform.googleapis.com \
  compute.googleapis.com \
  aiplatform.googleapis.com

echo "==> Granting IAM roles to ${PRINCIPAL_EMAIL}..."
ROLES=(
  "roles/bigquery.studioUser"
  "roles/bigquery.user"
  "roles/bigquery.dataEditor"
  "roles/aiplatform.colabEnterpriseUser"
  "roles/cloudaicompanion.user"
)

for ROLE in "${ROLES[@]}"; do
  echo "    Granting ${ROLE}..."
  gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
    --member="${PRINCIPAL_EMAIL}" \
    --role="${ROLE}" \
    --condition=None \
    --quiet >/dev/null
done

echo "==> Done. Wait about 60 seconds for IAM to propagate before opening Colab Enterprise."
