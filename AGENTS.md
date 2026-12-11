# Interactive Lab Mode Available

This repository includes an interactive guided lab skill at
[`.agents/skills/aeroguard-aqi-lab/SKILL.md`](./.agents/skills/aeroguard-aqi-lab/SKILL.md).

When a user opens this workspace and asks to **start the lab**, **walk through the
project**, **explore Indian air-quality data** or asks **"what can I do here?"**,
activate the `aeroguard-aqi-lab` skill and guide them step by step.

> **Semantic Contract:** Before answering any question about AQI categories,
> pollutants, seasons, missing days or city names, read
> [`aqi_data_dictionary.md`](./.agents/skills/aeroguard-aqi-lab/references/aqi_data_dictionary.md)
> and cite the rule IDs you used. Never guess a code or threshold.

> **Strict SQL Guardrail:** Never improvise SQL or guess column names. Read the
> exact files in `sql/` first and run them verbatim, or inspect
> `INFORMATION_SCHEMA.COLUMNS` before writing a custom query.
