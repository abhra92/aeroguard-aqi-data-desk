# Data Science Agent Prompt Playbook: AeroGuard Data Desk

Copy one prompt at a time into the Gemini Data Science Agent panel in BigQuery
Studio. Attach the tables with `@` (for example `@v_city_daily_aqi`).

## Prompt 1: Visual discovery (Data Canvas)
```text
Using @v_city_daily_aqi, show the monthly average AQI for the five cities with the most bulletin days, as a line chart with one line per city.
```

## Prompt 2: EDA and data quality (Python, default engine)
```text
Profile @v_city_daily_aqi with pandas: bulletin days per city per year, missing calendar days per city, distinct raw city spellings, the share of days with more than one prominent pollutant, and any rows where stored_category differs from aqi_category. Plot coverage as a heatmap of city by year.
```

## Prompt 3: Winter smog forecast (BigQuery ML)
```text
Using SQL and BigQuery ML, train an ARIMA_PLUS model on @v_city_daily_aqi for the five cities with the most bulletin days, holding out the last 60 days. Forecast those 60 days with a 90% interval and plot forecast against actual AQI per city.
```

## Prompt 4: Pollutant drivers
```text
Using @v_pollutant_days, which pollutant is most often prominent on Poor-or-worse days in winter versus monsoon, per city? Show a grouped bar chart.
```

## Prompt 5: The semantic test, BEFORE (no dictionary in context)
Open a fresh Gemini chat with no Markdown dictionary cell, then ask:
```text
How many Severe days did Delhi have last winter, and which pollutant drove them? Use @city_daily_aqi.
```
Write down what it assumed: winter dates, the Severe threshold, how it handled
multi-pollutant days, and whether it reported missing days.

## Prompt 6: The semantic test, AFTER (dictionary in context)
Paste `.agents/skills/aeroguard-aqi-lab/references/aqi_data_dictionary.md` into
the top Markdown cell (or attach it), then ask:
```text
Read the AQI data dictionary first. How many Severe days did Delhi have last winter, and which pollutant drove them? Cite the rule IDs you used.
```
Compare both answers with `sql/03_severe_day_queries.sql`.
