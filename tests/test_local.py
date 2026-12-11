#!/usr/bin/env python3
"""Offline tests for AeroGuard Data Desk (no Google Cloud needed).

  python3 tests/test_local.py

1. The normaliser maps odd raw headers, cleans pollutant codes, drops bad rows.
2. The data dictionary rules are applied the same way by the SQL views and by an
   independent plain-Python calculation (SQL is run in DuckDB after transpiling
   BigQuery SQL with sqlglot; skipped if `pip install -r requirements-dev.txt`
   hasn't been run).
3. Static checks: shell syntax, notebook, Skill front matter and links, rule IDs,
   no secrets.
"""

from __future__ import annotations

import ast
import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
import prepare_aqi_data as prep  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "sample_raw_bulletins.csv"
SKILL_DIR = ROOT / ".agents" / "skills" / "aeroguard-aqi-lab"
DICTIONARY = SKILL_DIR / "references" / "aqi_data_dictionary.md"

try:
    import duckdb  # type: ignore
    import sqlglot  # type: ignore

    HAVE_SQL_TOOLS = True
except ImportError:  # pragma: no cover
    HAVE_SQL_TOOLS = False


def normalised_rows(tmp: Path) -> tuple[Path, list[dict]]:
    out = tmp / "clean.csv"
    prep.normalise(FIXTURE, out)
    with out.open() as f:
        return out, list(csv.DictReader(f))


def python_expected(rows: list[dict]) -> dict:
    """Independent plain-Python version of the Stage 6 answer (dictionary rules)."""
    max_date = max(date.fromisoformat(r["date"]) for r in rows)

    def winter_of(d: date):
        if d.month >= 11:
            return d.year
        if d.month <= 2:
            return d.year - 1
        return None

    def winter_end(w: int) -> date:
        march1 = date(w + 1, 3, 1)
        return date.fromordinal(march1.toordinal() - 1)

    winters = {winter_of(date.fromisoformat(r["date"])) for r in rows} - {None}
    w = max(x for x in winters if winter_end(x) <= max_date)
    delhi = [
        r for r in rows
        if r["city"].strip().lower() == "delhi" and winter_of(date.fromisoformat(r["date"])) == w
    ]
    severe = [r for r in delhi if int(r["aqi"]) >= 401]
    pollutants = Counter(p.strip() for r in severe for p in r["prominent_pollutant"].split(",") if p.strip())
    return {
        "winter_start_year": w,
        "severe_days": len(severe),
        "bulletin_days": len(delhi),
        "calendar_days": (winter_end(w) - date(w, 11, 1)).days + 1,
        "pollutants": dict(pollutants),
    }


class TestNormaliser(unittest.TestCase):
    def test_header_mapping(self):
        mapping = prep.map_columns(["City", "date", "Index Value", "Air Quality", "Prominent Pollutant", "No. Stations"])
        self.assertEqual(mapping["aqi"], "Index Value")
        self.assertEqual(mapping["aqi_category"], "Air Quality")
        self.assertEqual(mapping["stations"], "No. Stations")

    def test_missing_required_column_fails_loudly(self):
        with self.assertRaises(SystemExit):
            prep.map_columns(["City", "Air Quality"])

    def test_pollutant_codes(self):
        self.assertEqual(prep.normalise_pollutants("PM 2.5 & NO2"), "PM2.5,NO2")
        self.assertEqual(prep.normalise_pollutants("pm2.5, PM10"), "PM2.5,PM10")
        self.assertEqual(prep.normalise_pollutants("PM10 and O3"), "PM10,O3")
        self.assertEqual(prep.normalise_pollutants(""), "")

    def test_categories_match_cpcb_ranges(self):
        self.assertEqual(prep.category_for(50), "Good")
        self.assertEqual(prep.category_for(51), "Satisfactory")
        self.assertEqual(prep.category_for(200), "Moderate")
        self.assertEqual(prep.category_for(300), "Poor")
        self.assertEqual(prep.category_for(400), "Very Poor")
        self.assertEqual(prep.category_for(401), "Severe")

    def test_dates(self):
        self.assertEqual(prep.parse_date("10-01-2023"), date(2023, 1, 10))
        self.assertEqual(prep.parse_date("2023-01-10"), date(2023, 1, 10))
        self.assertIsNone(prep.parse_date("not a date"))

    def test_fixture_cleaning(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "clean.csv"
            stats = prep.normalise(FIXTURE, out)
            self.assertEqual(stats["duplicates"], 1)
            self.assertEqual(stats["bad_aqi"], 1)
            with out.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(list(rows[0].keys()), prep.OUTPUT_COLUMNS)
            self.assertTrue(any(r["city"] == "delhi" for r in rows), "spelling variant kept for RULE-CITY-01")


@unittest.skipUnless(HAVE_SQL_TOOLS, "pip install -r requirements-dev.txt to run SQL logic tests")
class TestSqlLogic(unittest.TestCase):
    """Runs sql/01_views.sql and sql/03_severe_day_queries.sql on the fixture in DuckDB."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        clean, cls.rows = normalised_rows(Path(cls.tmp.name))
        cls.con = duckdb.connect()
        cls.con.execute("ATTACH ':memory:' AS proj")
        cls.con.execute("CREATE SCHEMA proj.ds")
        cls.con.execute(
            "CREATE TABLE proj.ds.city_daily_aqi AS SELECT * FROM read_csv(?, header=true, "
            "columns={'date':'DATE','city':'VARCHAR','aqi':'BIGINT','aqi_category':'VARCHAR',"
            "'prominent_pollutant':'VARCHAR','stations':'BIGINT'})",
            [str(clean)],
        )
        cls.run_sql_file("sql/01_views.sql")

    @classmethod
    def tearDownClass(cls):
        cls.con.close()
        cls.tmp.cleanup()

    @classmethod
    def render(cls, rel: str) -> str:
        text = (ROOT / rel).read_text()
        return text.replace("{{PROJECT_ID}}", "proj").replace("{{BQ_DATASET}}", "ds")

    @classmethod
    def run_sql_file(cls, rel: str) -> list:
        results = []
        for stmt in sqlglot.transpile(cls.render(rel), read="bigquery", write="duckdb"):
            results.append(cls.con.execute(stmt).fetchall())
        return results

    def test_severe_day_answer_matches_python(self):
        expected = python_expected(self.rows)
        query_a, query_b = self.run_sql_file("sql/03_severe_day_queries.sql")
        w, start, end, severe, bulletin, calendar = query_a[0]
        self.assertEqual(w, expected["winter_start_year"])
        self.assertEqual(severe, expected["severe_days"])
        self.assertEqual(bulletin, expected["bulletin_days"])
        self.assertEqual(calendar, expected["calendar_days"])
        self.assertEqual(dict(query_b), expected["pollutants"])
        self.assertLess(bulletin, calendar, "fixture has a missing day; coverage must show it (RULE-GAP-02)")

    def test_view_category_matches_ranges(self):
        bad = self.con.execute(
            "SELECT COUNT(*) FROM proj.ds.v_city_daily_aqi WHERE "
            "(aqi >= 401) != (aqi_category = 'Severe') OR (aqi >= 201) != is_bad_air_day"
        ).fetchone()[0]
        self.assertEqual(bad, 0)

    def test_forecast_sql_parses(self):
        for stmt in sqlglot.parse(self.render("sql/02_bqml_aqi_forecast.sql"), read="bigquery"):
            self.assertIsNotNone(stmt)


class TestStatic(unittest.TestCase):
    FORBIDDEN = [
        (r"AIza[0-9A-Za-z\-_]{35}", "Google API key"),
        (r"-----BEGIN (RSA |EC )?PRIVATE KEY-----", "private key"),
        (r"ghp_[A-Za-z0-9]{36}", "GitHub token"),
        (r"ya29\.[0-9A-Za-z\-_]+", "OAuth token"),
        (r"gdp-event-[a-z0-9]+", "real event project ID"),
    ]

    def test_shell_syntax(self):
        for script in list((ROOT / "infra").glob("*.sh")) + [ROOT / "tests" / "cloud_smoke_test.sh"]:
            subprocess.run(["bash", "-n", str(script)], check=True)

    def test_notebook_cells_compile(self):
        nb = json.loads((ROOT / "notebooks" / "01_winter_smog_dsa_walkthrough.ipynb").read_text())
        self.assertEqual(nb["nbformat"], 4)
        for cell in nb["cells"]:
            if cell["cell_type"] == "code":
                src = "".join(cell["source"])
                ast.parse("\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("%", "!"))))

    def test_skill_front_matter(self):
        text = (SKILL_DIR / "SKILL.md").read_text()
        match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(match, "SKILL.md needs YAML front matter")
        self.assertIn("name: aeroguard-aqi-lab", match.group(1))
        self.assertIn("description:", match.group(1))

    def test_skill_links_exist(self):
        text = (SKILL_DIR / "SKILL.md").read_text()
        for link in re.findall(r"\]\((\.[^)]+)\)", text):
            self.assertTrue((SKILL_DIR / link).resolve().exists(), f"broken link in SKILL.md: {link}")

    def test_rule_ids_in_sql_exist_in_dictionary(self):
        defined = set(re.findall(r"RULE-[A-Z]+-\d+", DICTIONARY.read_text()))
        for sql in (ROOT / "sql").glob("*.sql"):
            for rid in re.findall(r"RULE-[A-Z]+-\d+", sql.read_text()):
                self.assertIn(rid, defined, f"{sql.name} cites undefined {rid}")

    def test_no_secrets(self):
        for path in ROOT.rglob("*"):
            if path.is_dir() or ".git" in path.parts or path.suffix in {".jpg", ".png"}:
                continue
            text = path.read_text(errors="ignore")
            for pattern, label in self.FORBIDDEN:
                self.assertIsNone(re.search(pattern, text), f"{label} found in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
