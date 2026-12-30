"""Generate read-only warehouse checks and publication-ready CSVs."""
import argparse
import csv
from datetime import date
from pathlib import Path

from psycopg import sql

from banking_pipeline.api import FIELDS
from banking_pipeline.config import dbt_schema
from banking_pipeline.database import connect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/history"


def export(db, name, query, params=None):
    cursor = db.execute(query, params)
    columns = [field.name for field in cursor.description]
    rows = cursor.fetchall()
    with (OUT / (name + ".csv")).open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)
    return [dict(zip(columns, row)) for row in rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    end = parser.parse_args().end
    with connect() as db, db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        db.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(dbt_schema())))
        periods = export(db, "quarters", (ROOT / "scripts/profile.sql").read_text())
        export(db, "missing", (ROOT / "scripts/missing.sql").read_text(), (FIELDS,))
        export(db, "population", """
            WITH ordered AS (
              SELECT cert, report_date,
                     lag(report_date) OVER w AS prior, lead(report_date) OVER w AS following
              FROM fct_bank_financials WINDOW w AS (PARTITION BY cert ORDER BY report_date)
            )
            SELECT report_date,
              count(*) FILTER(WHERE prior IS NULL) AS first_seen,
              count(*) FILTER(WHERE following IS NULL) AS last_seen,
              count(*) FILTER(WHERE report_date-prior>92) AS returned_after_gap,
              count(*) FILTER(WHERE following-report_date>92) AS before_gap
            FROM ordered GROUP BY report_date ORDER BY report_date
        """)
        coverage = export(db, "coverage", (ROOT / "scripts/coverage.sql").read_text(), (end,))
        if any(row["expected"] != row["observed"] for row in coverage):
            raise RuntimeError("Inspect coverage.csv for unexpected or missing periods")
        if not periods or any(
            len({p[k] for k in ("expected", "retrieved", "loaded", "stored", "facts")}) != 1
            or any(p[k] for k in ("duplicates", "mismatches", "invalid", "failures", "rejected"))
            for p in periods
        ):
            raise RuntimeError("Inspect quarters.csv for discrepancies")


if __name__ == "__main__":
    main()
