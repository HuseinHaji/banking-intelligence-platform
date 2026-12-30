"""Read-only adapters and cross-sectional statistics. No pipeline imports."""
import io
import os
from pathlib import Path
from contextlib import closing
import pandas as pd
import psycopg2

ROOT = Path(__file__).resolve().parents[1]
SQL = """
select b.report_date,b.cert,b.population,b.asset_band,d.bank_name,d.directory_match,
 b.total_assets,b.total_deposits,k.net_loans,k.total_equity,b.roa_pct,b.roe_pct,
 b.reported_nim_pct,b.noncurrent_pct,k.net_loans_deposits_pct,k.cet1_pct,
 b.funds,b.unemployment,b.inflation_pct,b.gdp_qoq_pct,b.spread
from p5_macro.mart_bank_macro b
left join p5_finance.mart_bank_kpis k using(cert,report_date)
left join p5_finance.dim_bank d using(cert)
order by b.report_date,b.cert
"""
RATIOS = dict(roa_pct='ROA',roe_pct='ROE',reported_nim_pct='Net interest margin',
              noncurrent_pct='Noncurrent loan share',net_loans_deposits_pct='Loans / deposits',cet1_pct='CET1 ratio')
MACRO = dict(funds='Federal funds rate',unemployment='Unemployment',inflation_pct='CPI inflation · YoY',
             gdp_qoq_pct='Real GDP growth · QoQ',spread='10Y − 2Y Treasury spread')
if os.getenv("FDIC_PUBLIC_DEMO") == "1":
    MACRO = {}
MONEY = dict(total_assets='Assets',total_deposits='Deposits',net_loans='Net loans',total_equity='Equity')
POP = {'Insured candidates':'insured_candidate','All reporters':None,
       'Uninsured':'uninsured','Foreign branches':'foreign_branch'}


def connection():
    return psycopg2.connect(host=os.environ['DB_HOST'],port=os.environ['DB_PORT'],
        dbname=os.environ['POSTGRES_DB'],user=os.environ['POSTGRES_USER'],
        password=os.environ['POSTGRES_PASSWORD'],connect_timeout=4,
        options='-c default_transaction_read_only=on -c statement_timeout=30000')


def check(a):
    if a.empty or a[['report_date','cert']].isna().any().any() or a.duplicated(['report_date','cert']).any():
        raise ValueError('Invalid grain')
    if MACRO and a.groupby('report_date')[list(MACRO)].nunique(dropna=False).gt(1).any().any():
        raise ValueError('Mixed economic releases')
    return a


def load():
    with closing(connection()) as db,db.cursor() as c:
        db.set_session(readonly=True,isolation_level='REPEATABLE READ')
        c.execute('select count(*) from p5_finance.mart_bank_kpis')
        expected=c.fetchone()[0]
        buf=io.BytesIO()
        c.copy_expert('COPY ('+SQL+') TO STDOUT CSV HEADER',buf)
        buf.seek(0)
        a=pd.read_csv(buf,parse_dates=['report_date'],true_values=['t'],false_values=['f'])
        if len(a)!=expected or a.directory_match.isna().any():
            raise ValueError('Incomplete join')
        return check(a)


def status():
    with closing(connection()) as db,db.cursor() as c:
        c.execute("""select status,started,finished,completed,retries from ops.pipeline_history
                     where dag='banking_platform' order by started desc limit 1""")
        return c.fetchone()


def subset(a,pop,start,end):
    mask=a.report_date.between(start,end)
    if POP[pop] is not None:
        mask &= a.population.eq(POP[pop])
    return a.loc[mask]


def sector(a):
    g=a.groupby('report_date')
    s=g[list(RATIOS)].median()
    s['institutions']=g.cert.nunique()
    s['trillions']=g.total_assets.sum(min_count=1)/1e9
    s['top10']=100*g.total_assets.apply(lambda x:x.nlargest(10).sum(min_count=1))/(s.trillions.where(s.trillions>0)*1e9)
    return s


def peers(a,cert):
    bank=a[a.cert==cert].set_index('report_date').sort_index()
    cohort=a[a.cert!=cert].merge(bank[['asset_band']].reset_index(),on=['report_date','asset_band'],validate='many_to_one')
    return bank,cohort.groupby('report_date')[list(RATIOS)].median()


def results(path=ROOT/'docs/phase64'):
    metrics=pd.read_csv(path/'metrics.csv')
    coverage=pd.read_csv(path/'coverage.csv')
    main=metrics.query("target=='both_down' and group=='all' and model=='boost_compact'").merge(
        coverage.query("target=='both_down' and group=='all'")[['period','eligible','unknown','negative','positive']],
        on='period',validate='one_to_one')
    cap=pd.read_csv(path/'capacity.csv')
    queue=pd.read_csv(path/'queue.csv')
    if set(main.period)!={'validation','reserved'} or cap.duplicated(['period','model','k']).any():
        raise ValueError('Missing or duplicated results')
    return main,cap,queue


def snapshot():
    return os.environ.get('BANK_DASHBOARD_SNAPSHOT')


def source():
    if snapshot():
        return check(pd.read_csv(snapshot(),parse_dates=['report_date']))
    return load()


if __name__=='__main__':
    # Create an optional public-data reviewer extract without replacing an earlier copy.
    import sys
    load().to_csv(sys.argv[1],mode='x',index=False,compression='gzip')
