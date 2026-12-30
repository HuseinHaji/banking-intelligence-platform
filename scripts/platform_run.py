"""Airflow task entry point. Run from repository root in the pipeline venv."""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import date,timedelta
from uuid import uuid4

import requests
from psycopg import sql
from psycopg.types.json import Jsonb
from banking_pipeline.database import connect, ingest
from banking_pipeline.backfill_financials import quarters
from banking_pipeline.fred import Fred, load
from scripts.phase3_source import Combined
from scripts.release import TABLES, validate

MACRO = ('mart_macro_quarterly','mart_bank_macro','mart_bank_macro_asof','mart_economic_panel','mart_macro_quality')
LOCK = 550501


def notify(db, key, message, severity='warning'):
    db.execute('insert into ops.alert(attempt_id,severity,message) values(%s,%s,%s)',(key,severity,message))
    print(json.dumps(dict(attempt=key,severity=severity,message=message)),flush=True)


def watermark(db):
    return db.execute("""select array[
        (select max(revision) from raw.ingestion_runs where status='success'),
        (select max(id) from p4_input.runs where status='success')]""").fetchone()[0]


def gate(db):
    validate(db,integrated=True)
    if db.execute("""with expected as (
       select cert,report_date,total_assets,total_deposits,net_income_ytd from p5_finance.fct_bank_financials
    ), actual as (
       select cert,report_date,total_assets,total_deposits,net_income_ytd from p5_macro.mart_bank_macro
    )
    (select * from actual except all select * from expected)
    union all (select * from expected except all select * from actual) limit 1""").fetchone():
        raise ValueError('financial join mismatch')
    if db.execute("""select r.id from p4_input.runs r join p5_macro.int_macro_vintages v on v.run_id=r.id
        left join p5_macro.fct_macro_observations f on f.run_id=r.id
        group by r.id,r.loaded having count(f.day)<>r.loaded or count(distinct f.code)<>5""").fetchone():
        raise ValueError('macro mismatch')


def switch(db, run, version=None):
    with db.transaction():
        db.execute('select pg_advisory_xact_lock(550502)')
        db.execute('create schema if not exists p5_preview')
        db.execute("""create table if not exists p5_preview.history(
            run text unique, version text, action text, applied timestamptz default clock_timestamp())""")
        prior = db.execute('select version from p5_preview.history where run=%s',(run,)).fetchone()
        if prior:
            return prior[0]
        publish = version is None
        if publish:
            db.execute('lock raw.ingestion_runs,p4_input.runs in share mode')
            if db.execute('''select 1 from raw.ingestion_runs where status='running'
                    union all select 1 from p4_input.runs where status='running' limit 1''').fetchone():
                raise ValueError('active source writer')
            proof = db.execute("""select task,detail from ops.attempt where run=%s and status='success'
                and task in ('reconcile','finance','macro','validate') order by id""",(run,)).fetchall()
            evidence = dict(proof)
            if len(evidence)!=4 or any(d.get('watermark')!=watermark(db) for d in evidence.values()):
                raise ValueError('missing or stale build evidence')
            gate(db)
            version='p5_v_'+uuid4().hex
            db.execute(sql.SQL('create schema {}').format(sql.Identifier(version)))
        elif not db.execute("select 1 from p5_preview.history where action='publish' and version=%s",(version,)).fetchone():
            raise ValueError('unknown preview')
        for name in TABLES+MACRO:
            dest=sql.Identifier(version,name)
            if publish:
                source=sql.Identifier('p5_macro' if name in MACRO else 'p5_finance',name)
                db.execute(sql.SQL('create table {} as select * from {}').format(dest,source))
            db.execute(sql.SQL('create or replace view {} as select * from {}').format(
                sql.Identifier('p5_preview',name),dest))
        db.execute('insert into p5_preview.history(run,version,action) values(%s,%s,%s)',
                   (run,version,'publish' if publish else 'rollback'))
        return version


def build(name):
    financial=name=='finance'
    project=Path('banking_warehouse' if financial else 'macro_warehouse')
    target=Path(os.getenv('BANK_ARTIFACTS','logs'),'p5_'+name).resolve()
    env=dict(os.environ,DBT_SCHEMA='p5_finance',FINANCE_SCHEMA='p5_finance',MACRO_SCHEMA='p5_macro',
             DBT_TARGET_PATH=str(target))
    cmd=[str(Path(sys.executable).with_name('dbt')),'build','--profiles-dir','profiles' if financial else '.']
    if financial:
        cmd.extend(['--vars','{historical: true}'])
    subprocess.run(cmd,cwd=project,env=env,check=True)
    results=json.loads((target/'run_results.json').read_text())
    rows=results['results']
    if not rows or any(r['status'] not in ('success','pass','warn') for r in rows):
        raise ValueError('incomplete build')
    return dict(invocation=results['metadata']['invocation_id'],resources=len(rows),
                warnings=[r['unique_id'] for r in rows if r['status']=='warn'])


def process(db,a,key,session):
    stage,mode,run=a['task'],a['mode'],a['run']
    day=date.fromisoformat(a['day'])
    def one(query,params=()):
        return db.execute(query,params).fetchone()[0]
    def fdic(r):
        db.execute('insert into ops.link(attempt_id,fdic) values(%s,%s)',(key,r))
    def economic(r):
        db.execute('insert into ops.link(attempt_id,fred) values(%s,%s)',(key,r))
    if stage=='health':
        return dict(database=one('select current_database()'))
    if stage=='report':
        completed=one("select count(distinct task) from ops.attempt where run=%s and status='success'",(run,))
        if completed!=10:
            raise ValueError('incomplete workflow')
        summary=db.execute('''select count(*),max(report_date) from p5_macro.mart_bank_macro''').fetchone()
        print(f"Completed {completed} preceding tasks. Validated {summary[0]} bank-quarters through {summary[1]}.")
        return dict(completed=completed,bank_quarters=summary[0],last_period=str(summary[1]))
    if stage in ('institutions','financials','economics','vintages'):
        client=Combined(session,batch=5000,timeout=120)
        weekly=day.weekday()==int(os.getenv('BANK_WEEKDAY','0'))
        if stage=='institutions' and mode=='check' and weekly:
            from banking_pipeline.api import Client
            if not one("select exists(select from raw.ingestion_runs where endpoint='institutions' and status='success' and completed_at::date>=%s)",(day,)):
                ingest(Client(session,5000),None,'refresh',callback=fdic)
        if stage=='financials' and (mode in ('refresh','backfill') or mode=='check' and weekly):
            if mode=='check':
                end=client.latest()
                start=one("select max(period) from raw.ingestion_runs where status='success'")
                if not start or start>end:
                    raise ValueError('invalid reporting frontier')
                if end>start and (end-start).days>92:
                    notify(db,key,'Missing intermediate reporting periods; starting catch-up')
                revision=day.day<=7 and day.month%int(os.getenv('BANK_REVISION_MONTHS','3'))==0
                if end==start:
                    notify(db,key,'No newer FDIC reporting period','info')
            else:
                start=date.fromisoformat(a['start'])
                end=date.fromisoformat(a['end'] or a['start'])
                revision=False
            for period in quarters(start,end):
                if one("""select exists(select from ops.execution where run=%s and period=%s and fdic in
                       (select run_id from raw.ingestion_runs where status='success'))""",(run,period)):
                    continue
                force=mode=='refresh' or revision and period==start
                ingest(client,period,'refresh' if force else 'resume',callback=fdic)
            return dict(start=str(start),end=str(end))
        if stage=='economics' and mode=='check' and day.weekday()<5:
            load(db,Fred(session),api=os.getenv('BANK_FRED_API')=='1',resume=True,callback=economic)
        if stage=='vintages' and (mode=='vintage' or mode=='check' and day.day==int(os.getenv('BANK_SNAPSHOT_DAY','1'))):
            cutoff=date.fromisoformat(a['start']) if mode=='vintage' else day.replace(day=1)-timedelta(days=1)
            load(db,Fred(session),cutoff,resume=True,callback=economic)
        return {}
    if stage=='reconcile':
        if one("""select exists(select from raw.ingestion_runs where status='running'
            union all select from p4_input.runs where status='running')"""):
            raise ValueError('unfinished source')
        if not one("""select exists(select from p4_input.runs where status='success' and vintage is null)
           and exists(select from raw.ingestion_runs where endpoint='institutions' and status='success')"""):
            raise ValueError('missing inputs')
        for (dataset,) in db.execute('select dataset from ops.freshness where stale').fetchall():
            notify(db,key,'Review source delay: '+dataset)
        return dict(watermark=watermark(db))
    mark=one("select detail from ops.attempt where run=%s and task='reconcile' and status='success' order by id desc limit 1",(run,))['watermark']
    if mark!=watermark(db):
        raise ValueError('sources changed during build')
    result=dict(watermark=mark)
    if stage in ('finance','macro'):
        result.update(build(stage))
        if result['warnings']:
            notify(db,key,'Review warnings: '+','.join(result['warnings']))
    elif stage=='validate':
        gate(db)
    elif stage=='preview' and a['preview']:
        result['version']=switch(db,run)
    return result


def execute(a):
    with connect() as db, requests.Session() as session:
        if not db.execute('select pg_try_advisory_lock(%s)',(LOCK,)).fetchone()[0]:
            raise RuntimeError('platform busy')
        db.execute("""update ops.attempt set status='failed',finished=clock_timestamp(),error='interrupted'
                     where status='running'""")
        if db.execute("select 1 from ops.attempt where run=%s and task=%s and status='success'",
                      (a['run'],a['task'])).fetchone():
            return
        key=db.execute("""insert into ops.attempt(run,dag,task,attempt)
             values(%s,'banking_platform',%s,%s) returning id""",(a['run'],a['task'],a['attempt'])).fetchone()[0]
        try:
            result=process(db,a,key,session)
            db.execute("""update ops.attempt set status='success',finished=clock_timestamp(),detail=%s,
                       version=%s where id=%s""",(Jsonb(result),result.get('version'),key))
            print(json.dumps(dict(task=a['task'],status='success',**result)))
        except BaseException as exc:
            db.execute("""update ops.attempt set status='failed',finished=clock_timestamp(),error=%s
                        where id=%s""",(type(exc).__name__,key))
            notify(db,key,a['task']+' failed: '+type(exc).__name__,'critical')
            raise RuntimeError('stage failed; inspect ops.alert') from None


if __name__=='__main__':
    if sys.argv[1]=='rollback':
        with connect() as db:
            print(switch(db,str(uuid4()),sys.argv[2]))
    else:
        execute(json.loads(sys.argv[1]))
