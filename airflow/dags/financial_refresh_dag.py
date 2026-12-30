import os
import subprocess
from pathlib import Path
from datetime import timedelta

import pendulum

from airflow.sdk import dag, task, Param, get_current_context


# DAGs may be mounted elsewhere; set PROJECT_DIR when they are not in the repository.
PROJECT_DIR = Path(os.environ.get("PROJECT_DIR", Path(__file__).resolve().parents[2]))
PYTHON = os.environ.get("PIPELINE_PYTHON", "python")
DBT = os.environ.get("DBT_COMMAND", "dbt")


@dag(
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Berlin"),
    catchup=False,
    max_active_runs=1,
    params={
        "report_date": Param(
            "20260331",
            type="string",
            pattern="^[0-9]{8}$"
        )
    },
    tags=["banking", "financials"]
)
def financial_refresh_pipeline():

    @task(retries=0)
    def refresh_financials():

        context = get_current_context()

        report_date = context["params"]["report_date"]

        subprocess.run(
            [
                PYTHON,
                "refresh_financials.py",
                "--report-date",
                report_date
            ],
            cwd=PROJECT_DIR,
            check=True
        )

    @task(
        retries=2,
        retry_delay=timedelta(minutes=1)
    )
    def transform_financials():

        subprocess.run(
            [
                DBT,
                "build",
                "--select",
                "+dim_bank",
                "+dim_reporting_date",
                "+mart_bank_kpis"
            ],
            cwd=PROJECT_DIR / "banking_warehouse",
            env={**os.environ, "DBT_PROFILES_DIR": str(PROJECT_DIR / "banking_warehouse" / "profiles")},
            check=True
        )

    refresh_financials() >> transform_financials()


financial_refresh_pipeline()