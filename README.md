# AeroGuard Data Desk: Teaching a Data Science Agent to Read India's AQI Bulletins

> Built for Google Code Vipassana Season 17, **Skill-Ville** ("Agentic Data Science on Google Cloud").
> Extends [Project 1: Gemini Data Science Agent](https://github.com/AbiramiSukumaran/project-01-data-science-agent)
> with **a new dataset** (real CPCB air-quality bulletins) and **a new capability** (a Skill with a built-in data dictionary).

## What it is

A guided, agent-driven lab that takes the Gemini Data Science Agent in BigQuery Studio
through a winter smog investigation for Indian cities: load the data, explore it,
forecast it with BigQuery ML `ARIMA_PLUS`, and answer a parent's question correctly.

## Why

Every winter, cities across North and East India wake up to "Very Poor" and "Severe" air.
The public CPCB bulletins hold years of daily AQI per city, but the data doesn't say
what the categories mean, which months count as winter, how to treat days with no
bulletin, or how to count days where two pollutants are listed. An agent asked
*"How many Severe days did Delhi have last winter?"* has to guess all of that.

This repo closes that **semantic gap** inside the Skill itself: the agent must read
[`aqi_data_dictionary.md`](.agents/skills/aeroguard-aqi-lab/references/aqi_data_dictionary.md)
and cite its rule IDs before answering.

## What's new compared with Project 1

| | Project 1 (AuraRetail) | AeroGuard Data Desk |
|---|---|---|
| Data | Synthetic retail | Real CPCB city AQI bulletins, 2015–2023 (CC BY 4.0) |
| Semantic gap | Exposed at 5 PM, solved later with Knowledge Catalog | Solved in the Skill with a versioned data dictionary and rule IDs |
| Models | Churn classifier, revenue forecast, Spark segmentation | Per-city `ARIMA_PLUS` back-test forecast |
| Tests | Static checks | Static checks **plus** SQL logic tests that check the SQL answer against an independent Python calculation |

## Quick start

**Option A: let the agent guide you.** Open this repo in an AI coding workspace and type
**"Start the lab"**. The [`aeroguard-aqi-lab`](.agents/skills/aeroguard-aqi-lab/SKILL.md)
Skill walks you through each stage and waits for your Yes before running anything.

**Option B: run it yourself in Cloud Shell.**

```bash
git clone https://github.com/abhra92/aeroguard-aqi-data-desk.git
cd aeroguard-aqi-data-desk
cp .env.example .env && nano .env          # set PROJECT_ID and PRINCIPAL_EMAIL
./infra/01_enable_apis_and_iam.sh
./infra/02_load_bigquery_dataset.sh        # downloads, cleans and loads the bulletins
./tests/cloud_smoke_test.sh                # schema + verified Severe-days answer
./tests/cloud_smoke_test.sh --with-forecast  # also trains the ARIMA_PLUS back-test
```

Then open BigQuery Studio, upload `notebooks/01_winter_smog_dsa_walkthrough.ipynb`
and follow [`notebooks/dsa_prompt_playbook.md`](notebooks/dsa_prompt_playbook.md).

## Repository structure

```text
aeroguard-aqi-data-desk/
├── .agents/skills/aeroguard-aqi-lab/
│   ├── SKILL.md                       # guided lab + Semantic Contract rule
│   └── references/
│       ├── aqi_data_dictionary.md     # CPCB categories, pollutant ranges, season/gap/city rules
│       └── troubleshooting.md
├── AGENTS.md                          # points AI workspaces to the Skill
├── config/custom_instructions.md      # notebook guardrails for Gemini
├── data/
│   ├── prepare_aqi_data.py            # download + normalise (zero dependencies)
│   └── DATA_LICENSE.md
├── infra/
│   ├── 01_enable_apis_and_iam.sh
│   ├── 02_load_bigquery_dataset.sh
│   └── 99_cleanup.sh
├── notebooks/
│   ├── 01_winter_smog_dsa_walkthrough.ipynb
│   └── dsa_prompt_playbook.md         # prompts 1–6, incl. the before/after semantic test
├── sql/
│   ├── 01_views.sql                   # v_city_daily_aqi, v_pollutant_days
│   ├── 02_bqml_aqi_forecast.sql       # ARIMA_PLUS 60-day back-test
│   └── 03_severe_day_queries.sql      # verified answer to the demo question
└── tests/
    ├── test_local.py                  # offline tests (normaliser, SQL logic, static checks)
    ├── cloud_smoke_test.sh            # real-data test in Cloud Shell
    └── fixtures/                      # small SYNTHETIC sample + its generator
```

## Testing

```bash
pip install -r requirements-dev.txt   # sqlglot + duckdb, for the SQL logic tests
python3 tests/test_local.py
```

The SQL logic tests transpile the BigQuery SQL in `sql/` to DuckDB, run it on a small
synthetic sample, and check that the Severe-days answer matches a separate plain-Python
implementation of the dictionary rules. The real-data check is `tests/cloud_smoke_test.sh`.

## Real-data results

From `tests/cloud_smoke_test.sh --with-forecast`, run in Cloud Shell on 12 Dec 2026 against the full Zenodo file:

| Check | Result |
|---|---|
| Rows loaded | 299,940 city-days (from 299,974 raw rows; 34 duplicates dropped, 0 bad dates or AQI values) |
| Coverage | 277 cities, 1 May 2015 to 31 Dec 2023 |
| Raw header mapping | All six columns recognised (`City`, `date`, `Index Value`, `Air Quality`, `Prominent Pollutant`, `No. Stations`) |
| Printed category vs CPCB range | 268 days differ; the view re-derives the category from `aqi` (RULE-CAT-01) |
| ARIMA_PLUS training | 5 city models in about 11 seconds |

**The demo question, answered with the dictionary rules** (`sql/03_severe_day_queries.sql`):

> Delhi had **8 Severe days** (AQI ≥ 401) in winter 2022 (1 Nov 2022 – 28 Feb 2023),
> out of 120 bulletin days in 120 calendar days. PM2.5 was a prominent pollutant on all 8;
> PM10 was also listed on 3 of them.

**What the forecast missed:** the 60-day back-test for Bengaluru stayed near 55–70 AQI for
13–15 Nov 2023, while the bulletins show 148–172 (Moderate), outside the 90% interval.
Diwali was on 12 Nov 2023. A one-off festival spike is exactly what a plain seasonal
model can't see; adding a holiday calendar to the model is the next experiment.

## The before and after

| | Without the dictionary | With the dictionary |
|---|---|---|
| Winter dates | *(add your screenshot)* | 1 Nov – end of Feb (RULE-SEASON-01) |
| Severe threshold | *(add your screenshot)* | AQI ≥ 401 (RULE-CAT-02) |
| Multi-pollutant days | *(add your screenshot)* | Split and counted per pollutant (RULE-POL-01) |
| Missing days | *(add your screenshot)* | Reported as coverage: 120 of 120 days (RULE-GAP-02) |
| Answer | *(add your screenshot)* | 8 Severe days; PM2.5 on all 8, PM10 on 3 |

## Cost and cleanup

The data is small (about 12 MB raw), so BigQuery storage and queries cost very little.
The `ARIMA_PLUS` training and the Colab Enterprise runtime cost the most. When you're done:

```bash
./infra/99_cleanup.sh
```

and stop any notebook runtime.

## Credits and license

- Code: Apache-2.0 (see `LICENSE` and `NOTICE`). Builds on Project 1 by AbiramiSukumaran (Apache-2.0).
- Data: "Air Quality Index for Indian Cities 2015–2023", Zenodo record 11146316, CC BY 4.0. See [`data/DATA_LICENSE.md`](data/DATA_LICENSE.md).
- AQI ranges: CPCB National Air Quality Index (2014).
