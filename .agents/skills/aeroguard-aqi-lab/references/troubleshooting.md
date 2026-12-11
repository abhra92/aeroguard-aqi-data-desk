# Troubleshooting (draft)

Read only when a learner hits an error.

1. **Verify query fails with a syntax error near `rows`:** `rows` is a reserved
   word in BigQuery. Use another alias, for example `row_count`. (Found in
   Project 1's load script.)
2. **Column not found:** The dictionary's column names were placeholders. Run
   `bq show --schema` and update section 1 of `aqi_data_dictionary.md`.
3. **First Data Science Agent prompt takes several minutes:** one-time setup per
   project; later prompts are faster.
4. **Notebook won't open from the Files pane:** upload it via BigQuery Explorer →
   Notebooks → `⋮` → Upload notebook instead.
5. **`ARIMA_PLUS` complains about too few points:** drop cities with fewer than
   about two years of bulletins (see RULE-GAP-03).
