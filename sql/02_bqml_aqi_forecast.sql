-- AeroGuard Data Desk: 60-day AQI back-test forecast with BigQuery ML ARIMA_PLUS.
-- The data ends in 2023, so this trains on everything except the last 60 days
-- and forecasts those 60 days, then compares with what actually happened.

-- Step 1: one ARIMA_PLUS model per city for the 5 cities with the most bulletin days.
CREATE OR REPLACE MODEL `{{PROJECT_ID}}.{{BQ_DATASET}}.aqi_arima_top_cities`
OPTIONS (
  MODEL_TYPE = 'ARIMA_PLUS',
  TIME_SERIES_TIMESTAMP_COL = 'date',
  TIME_SERIES_DATA_COL = 'aqi',
  TIME_SERIES_ID_COL = 'city_key',
  DATA_FREQUENCY = 'DAILY'
) AS
SELECT date, city_key, aqi
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi`
WHERE city_key IN (
    SELECT city_key
    FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi`
    GROUP BY city_key
    ORDER BY COUNT(*) DESC
    LIMIT 5
  )
  AND date <= DATE_SUB(
    (SELECT MAX(date) FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi`),
    INTERVAL 60 DAY
  );

-- Step 2: forecast the held-out 60 days and compare with the real bulletins.
SELECT
  f.city_key,
  DATE(f.forecast_timestamp) AS date,
  ROUND(f.forecast_value) AS forecast_aqi,
  ROUND(f.prediction_interval_lower_bound) AS forecast_low,
  ROUND(f.prediction_interval_upper_bound) AS forecast_high,
  a.aqi AS actual_aqi,
  a.aqi_category AS actual_category
FROM ML.FORECAST(
    MODEL `{{PROJECT_ID}}.{{BQ_DATASET}}.aqi_arima_top_cities`,
    STRUCT(60 AS horizon, 0.9 AS confidence_level)
  ) AS f
LEFT JOIN `{{PROJECT_ID}}.{{BQ_DATASET}}.v_city_daily_aqi` AS a
  ON a.city_key = f.city_key AND a.date = DATE(f.forecast_timestamp)
ORDER BY f.city_key, date;
