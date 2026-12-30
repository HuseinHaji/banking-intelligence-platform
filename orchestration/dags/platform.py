"""The scheduler imports no database drivers or pipeline dependencies."""
import json
import os
import subprocess
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.sdk import Param, dag, task, get_current_context


@dag(dag_id="banking_platform", start_date=pendulum.datetime(2025,1,1,tz="UTC"),
     schedule=os.getenv("BANK_CRON") or None, catchup=False, max_active_runs=1,
     max_active_tasks=1, params={
         "mode": Param("check",enum=["check","rebuild","backfill","vintage","refresh"]),
         "start": Param("",type="string"),"end": Param("",type="string"),
         "preview": Param(False,type="boolean")})
def platform():
    @task(retries=int(os.getenv("BANK_RETRIES","2")),retry_exponential_backoff=True,
          retry_delay=timedelta(seconds=int(os.getenv("BANK_DELAY","60"))),
          execution_timeout=timedelta(minutes=int(os.getenv("BANK_TIMEOUT","60"))))
    def execute(stage):
        ctx = get_current_context()
        args = {k:ctx["params"][k] for k in ("mode","start","end","preview")}
        args.update(run=ctx["run_id"],task=stage,attempt=ctx["ti"].try_number,
                    day=(ctx.get("logical_date") or pendulum.now("UTC")).date().isoformat())
        subprocess.run([os.environ["PIPELINE_PYTHON"],"-m","scripts.platform_run",json.dumps(args)],
                       cwd=Path(os.environ["PROJECT_DIR"]),check=True)

    previous = None
    for stage in ("health","institutions","financials","economics","vintages",
                  "reconcile","finance","macro","validate","preview","report"):
        current = execute.override(task_id=stage)(stage)
        if previous is not None:
            previous >> current
        previous = current


platform()
