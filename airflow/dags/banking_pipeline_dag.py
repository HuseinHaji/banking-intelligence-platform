import os
import subprocess
from pathlib import Path

import pendulum

from airflow.sdk import dag, task


# DAGs may be mounted elsewhere; set PROJECT_DIR when they are not in the repository.
PROJECT_DIR = Path(os.environ.get("PROJECT_DIR", Path(__file__).resolve().parents[2]))
PYTHON = os.environ.get("PIPELINE_PYTHON", "python")
DBT = os.environ.get("DBT_COMMAND", "dbt")

DBT_DIR = PROJECT_DIR / "banking_warehouse"


@dag(
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    tags=["banking", "production-style"]
)
def banking_intelligence_pipeline():

    @task(retries=0)
    def ingest_institutions():

        subprocess.run(
            [str(PYTHON), "main.py"],
            cwd=PROJECT_DIR,
            check=True
        )

    @task
    def build_warehouse():

        subprocess.run(
            [
                str(DBT),
                "build",
                "--select",
                "+dim_bank",
                "+dim_reporting_date",
                "+mart_bank_kpis"
            ],
            cwd=DBT_DIR,
            env={**os.environ, "DBT_PROFILES_DIR": str(DBT_DIR / "profiles")},
            check=True
        )

    @task
    def snapshot_dimensions():

        subprocess.run(
            [
                str(DBT),
                "snapshot",
                "--select",
                "snap_bank_attributes"
            ],
            cwd=DBT_DIR,
            env={**os.environ, "DBT_PROFILES_DIR": str(DBT_DIR / "profiles")},
            check=True
        )

    @task
    def test_snapshots():

        subprocess.run(
            [
                str(DBT),
                "test",
                "--select",
                "snap_bank_attributes"
            ],
            cwd=DBT_DIR,
            env={**os.environ, "DBT_PROFILES_DIR": str(DBT_DIR / "profiles")},
            check=True
        )

    (
        ingest_institutions()
        >> build_warehouse()
        >> snapshot_dimensions()
        >> test_snapshots()
    )


banking_intelligence_pipeline()