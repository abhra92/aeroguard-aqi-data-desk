-- AeroGuard Data Desk: analytics views over the normalised CPCB bulletins.
-- Placeholders {{PROJECT_ID}} and {{BQ_DATASET}} are filled in by infra/02_load_bigquery_dataset.sh.
-- Rule IDs refer to .agents/skills/aeroguard-aqi-lab/references/aqi_data_dictionary.md.

-- One row per city per bulletin day, with derived category and season labels.
CREATE OR REPLACE VIEW `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi` AS
SELECT
  date,
  city,
  LOWER(TRIM(city)) AS city_key,                                   -- RULE-CITY-01
  aqi,
  aqi_category AS stored_category,
  CASE                                                             -- RULE-CAT-01
    WHEN aqi <= 50 THEN 'Good'
    WHEN aqi <= 100 THEN 'Satisfactory'
    WHEN aqi <= 200 THEN 'Moderate'
    WHEN aqi <= 300 THEN 'Poor'
    WHEN aqi <= 400 THEN 'Very Poor'
    ELSE 'Severe'
  END AS aqi_category,
  aqi >= 201 AS is_bad_air_day,                                    -- RULE-CAT-02
  aqi >= 401 AS is_severe_day,                                     -- RULE-CAT-02
  prominent_pollutant,
  stations,
  CASE                                                             -- RULE-SEASON-01
    WHEN EXTRACT(MONTH FROM date) >= 11 THEN EXTRACT(YEAR FROM date)
    WHEN EXTRACT(MONTH FROM date) <= 2 THEN EXTRACT(YEAR FROM date) - 1
  END AS winter_start_year,
  CASE                                                             -- RULE-SEASON-03
    WHEN EXTRACT(MONTH FROM date) IN (11, 12, 1, 2) THEN 'Winter'
    WHEN EXTRACT(MONTH FROM date) IN (3, 4, 5) THEN 'Summer'
    WHEN EXTRACT(MONTH FROM date) IN (6, 7, 8, 9) THEN 'Monsoon'
    ELSE 'Post-monsoon'
  END AS season
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.city_daily_aqi`;

-- One row per city, day and prominent pollutant (RULE-POL-01: multi-pollutant days split).
CREATE OR REPLACE VIEW `{{PROJECT_ID}}.{{BQ_DATASET}}.v_pollutant_days` AS
SELECT
  v.date,
  v.city,
  v.city_key,
  v.aqi,
  v.aqi_category,
  v.winter_start_year,
  TRIM(pollutant) AS pollutant
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi` AS v,
  UNNEST(SPLIT(v.prominent_pollutant, ',')) AS pollutant
WHERE v.prominent_pollutant IS NOT NULL AND TRIM(v.prominent_pollutant) != '';
