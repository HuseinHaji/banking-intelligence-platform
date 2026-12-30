"""Publish only to the local release rehearsal schema, never to analytics."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from uuid import uuid4

from psycopg import sql
from banking_pipeline.database import connect

ROOT = Path(__file__).resolve().parents[1] / 'banking_warehouse'
TABLES = ('dim_bank','dim_reporting_date','fct_bank_financials','mart_bank_kpis',
          'mart_profitability','mart_asset_quality','mart_funding_capital','mart_peers',
          'mart_population','mart_quality','mart_monitor','mart_validation','mart_sensitivity')


def validate(db, integrated=False):
    def contract(query):
        if integrated:
            return query.replace('p31_candidate','p5_finance').replace('p31_preview','p5_preview')
        return query

    incompatible = db.execute(contract("""
        select table_name,column_name,udt_name from information_schema.columns
        where table_schema in ('analytics','p31_preview') and table_name=any(%s)
        except select table_name,column_name,udt_name from information_schema.columns
        where table_schema='p31_candidate'"""), (list(TABLES),)).fetchall()
    if incompatible:
        raise ValueError(f'incompatible columns {incompatible}')
    if db.execute(contract("""with latest as (
       select distinct on(period) period,run_id,loaded from raw.ingestion_runs
       where endpoint='financials' and status='success' order by period,revision desc
    ), totals as (
       select period,loaded,count(*) n,sum((payload->'data'->>'ASSET')::numeric) assets,
              sum((payload->'data'->>'NETINC')::numeric) income
       from latest join raw.bank_financials on ingestion_run_id=run_id group by 1,2
    ), candidate as (
       select report_date,count(*) n,sum(total_assets) assets,sum(net_income_ytd) income
       from p31_candidate.fct_bank_financials group by 1
    )
    select 1 from totals full join candidate on period=report_date
    where period is null or report_date is null or loaded<>totals.n or
    (totals.n,totals.assets,totals.income) is distinct from (candidate.n,candidate.assets,candidate.income)
    union all select 1 where not exists(select from candidate)
    union all select 1 from p31_candidate.mart_monitor where severity='critical'
    and affected is distinct from 0 limit 1""")).fetchone():
        raise ValueError('release reconciliation failed')


def switch(db, version=None, invocation=None):
    with db.transaction():
        db.execute('set transaction isolation level repeatable read')
        db.execute('select pg_advisory_xact_lock(310003)')
        db.execute('create schema if not exists p31_preview')
        db.execute("""create table if not exists p31_preview.history(
            id bigint generated always as identity primary key, version text not null,
            action text not null, invocation text, applied_at timestamptz default clock_timestamp())""")
        publish = version is None
        if publish:
            validate(db)
            version = 'p31_v_' + uuid4().hex
            db.execute(sql.SQL('create schema {}').format(sql.Identifier(version)))
        elif not db.execute("select 1 from p31_preview.history where version=%s and action='publish'",
                            (version,)).fetchone():
            raise ValueError('unknown version')
        for name in TABLES:
            target = sql.Identifier(version, name)
            if publish:
                db.execute(sql.SQL('create table {} as select * from {}').format(
                    target,sql.Identifier('p31_candidate', name)))
            db.execute(sql.SQL('create or replace view {} as select * from {}').format(
                sql.Identifier('p31_preview',name),target))
        db.execute('insert into p31_preview.history(version,action,invocation) values(%s,%s,%s)',
                   (version,'publish' if publish else 'rollback',invocation))
    return version


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rollback')
    args = parser.parse_args()
    with connect() as db:
        if args.rollback:
            print(switch(db,args.rollback))
            return
        subprocess.run(['dbt','build','--profiles-dir','profiles','--vars','{historical: true}'],
                       cwd=ROOT,env=dict(os.environ, DBT_SCHEMA='p31_candidate'),check=True)
        results = json.loads((ROOT/'target/run_results.json').read_text())
        if not results['results'] or any(r['status'] not in ('pass','success','warn') for r in results['results']):
            raise ValueError('incomplete dbt build')
        print(switch(db,invocation=results['metadata']['invocation_id']))


if __name__ == '__main__':
    main()
