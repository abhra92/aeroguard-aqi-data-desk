-- AeroGuard Data Desk: verified answer to the Stage 6 demo question.
-- "How many Severe days did Delhi have last winter, and which pollutant drove them?"
-- Rules applied: RULE-SEASON-01/02, RULE-CITY-01, RULE-CAT-02, RULE-POL-01, RULE-GAP-02.

-- Query A: Severe days with coverage.
WITH data_end AS (
  SELECT MAX(date) AS max_date FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi`
),
last_complete_winter AS (                                            -- RULE-SEASON-02
  SELECT MAX(winter_start_year) AS w
  FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi`, data_end
  WHERE winter_start_year IS NOT NULL
    AND LAST_DAY(DATE(winter_start_year + 1, 2, 1)) <= data_end.max_date
),
delhi_winter AS (
  SELECT v.*
  FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi` AS v, last_complete_winter
  WHERE v.city_key = 'delhi'                                         -- RULE-CITY-01
    AND v.winter_start_year = last_complete_winter.w
)
SELECT
  (SELECT w FROM last_complete_winter) AS winter_start_year,
  DATE((SELECT w FROM last_complete_winter), 11, 1) AS winter_start,
  LAST_DAY(DATE((SELECT w FROM last_complete_winter) + 1, 2, 1)) AS winter_end,
  COUNTIF(is_severe_day) AS severe_days,                             -- RULE-CAT-02
  COUNT(*) AS bulletin_days,                                         -- RULE-GAP-02
  DATE_DIFF(
    LAST_DAY(DATE((SELECT w FROM last_complete_winter) + 1, 2, 1)),
    DATE((SELECT w FROM last_complete_winter), 11, 1),
    DAY
  ) + 1 AS calendar_days
FROM delhi_winter;

-- Query B: which pollutant drove those Severe days (a day counts once per pollutant listed).
WITH data_end AS (
  SELECT MAX(date) AS max_date FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi`
),
last_complete_winter AS (
  SELECT MAX(winter_start_year) AS w
  FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi`, data_end
  WHERE winter_start_year IS NOT NULL
    AND LAST_DAY(DATE(winter_start_year + 1, 2, 1)) <= data_end.max_date
)
SELECT
  p.pollutant,
  COUNT(*) AS severe_days_listed
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_pollutant_days` AS p, last_complete_winter
WHERE p.city_key = 'delhi'
  AND p.winter_start_year = last_complete_winter.w
  AND p.aqi >= 401
GROUP BY p.pollutant
ORDER BY severe_days_listed DESC;
