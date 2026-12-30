"""Airflow task-boundary fault injection, no network sources or warehouse."""
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def main():
    root=Path(__file__).resolve().parents[1]
    airflow=root/'.venv-orchestrator/bin/airflow'
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)
        shim=path/'simulated'
        shim.write_text(f'#!{sys.executable}\n'+'''import json,os,sys
a=json.loads(sys.argv[-1])
if a['task']==os.environ['FAIL_STAGE'] and (not int(os.environ['BANK_RETRIES']) or a['attempt']==1):
    sys.exit(1)
''')
        shim.chmod(0o700)
        env=dict(os.environ,AIRFLOW_HOME=temp,AIRFLOW__CORE__LOAD_EXAMPLES='False',
                 AIRFLOW__CORE__DAGS_FOLDER=str(root/'orchestration/dags'),
                 PROJECT_DIR=str(root),PIPELINE_PYTHON=str(shim),BANK_DELAY='1')
        with (path/'test.log').open('w') as log:
            def cli(*args):
                return subprocess.run([airflow,*args],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
            cli('db','migrate').check_returncode()
            with sqlite3.connect(path/'airflow.db') as db:
                for day,(stage,retries) in enumerate([('health',0),('financials',0),('economics',0),
                        ('finance',0),('preview',0),('financials',1)],1):
                    env.update(FAIL_STAGE=stage,BANK_RETRIES=str(retries))
                    result=cli('dags','test','banking_platform',f'2025-01-{day:02d}')
                    states={task:(state,attempt) for task,state,attempt in db.execute(
                        'select task_id,state,try_number from task_instance where run_id=(select run_id from dag_run order by id desc limit 1)')}
                    print(stage,retries,states.get(stage),states.get('report'),flush=True)
                    if retries:
                        assert result.returncode==0 and states[stage]==('success',2)
                    else:
                        assert result.returncode and states[stage][0]=='failed' and states['report'][0]=='upstream_failed'


if __name__=='__main__':
    main()
