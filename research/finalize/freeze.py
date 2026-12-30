"""Write immutable, split-local gzip CSV files from one read-only database snapshot."""
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import psycopg2
from .robust import ROOT

OUT=ROOT.parent/'outputs'
VERSION='6.2b.1'
SPLITS={'train':('2015-01-01','2022-12-31'),'validation':('2023-01-01','2024-12-31'),
        'test':('2025-01-01','2026-09-30')}
BANK='total_assets total_deposits total_equity net_loans noncurrent_loans credit_provisions_q income_q roa_pct roe_pct reported_nim_pct noncurrent_pct efficiency_pct net_loans_deposits_pct equity_to_assets_pct cet1_pct chargeoff_pct log_assets total_assets_qoq_pct total_deposits_qoq_pct net_loans_qoq_pct total_assets_yoy_pct total_deposits_yoy_pct net_loans_yoy_pct consecutive_n lag_roa_pct lag_noncurrent_pct lag_reported_nim_pct mean4_roa_pct mean4_reported_nim_pct sd4_roa change_roa change_noncurrent'.split()
MAC='funds unemployment inflation_pct gdp_qoq_pct spread funds_change_bp inverted lag_funds lag_unemployment lag_inflation_pct lag_gdp_qoq_pct lag_spread'.split()
FLAGS={'continuous':'consecutive_n>1','negative_equity':'total_equity<0',
       'excess_deposits':'total_deposits>total_assets','asset_break':'abs(total_assets_qoq_pct)>=50',
       'loan_break':'abs(net_loans_qoq_pct)>=100','efficiency_tail':'efficiency_pct<0 or efficiency_pct>200',
       'thin_lending':'net_loans<0.01*total_assets','balance_mix_break':'abs(net_loans_qoq_pct)>=100 and abs(total_assets_qoq_pct)<10'}
FIELDS=BANK+MAC+list(FLAGS)
KEY='cert,report_date,eligible,population,asset_band,run_id'
META=['cert','report_date','eligible','population','asset_band','run_id']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def query(split,labels=False):
    lo,hi=SPLITS[split]
    scope=f"split='{split}' and report_date between '{lo}' and '{hi}'"
    if labels:
        if split=='test':
            raise ValueError('Reserved labels are sealed')
        return f"""with base as (select cert,report_date,roa_pct,reported_nim_pct,noncurrent_pct
           from research_61.panel where {scope}), pairs as (
           select a.cert,a.report_date,b.report_date outcome_date,b.roa_pct next_roa,
           b.reported_nim_pct next_nim,b.noncurrent_pct next_noncurrent,
           b.roa_pct-a.roa_pct<=-0.25 profit_down,b.noncurrent_pct-a.noncurrent_pct>=0.25 quality_down
           from base a left join base b on a.cert=b.cert and
           b.report_date=(date_trunc('quarter',a.report_date)+interval '6 months - 1 day')::date)
           select *,case when profit_down is not null and quality_down is not null
           then profit_down and quality_down end both_down from pairs order by cert,report_date"""
    cols=','.join(BANK+MAC+[f'({expr}) as {name}' for name,expr in FLAGS.items()])
    missing=','.join(f'{name} is null as missing_{name}' for name in FIELDS)
    return f'select *,{missing} from (select {KEY},{cols} from research_61.features where {scope}) p order by cert,report_date'


def save(cur,sql,path):
    cur.execute('select * from ('+sql+') z limit 0')
    types={c.name:{16:'boolean',20:'int64',23:'int32',25:'text',1082:'date',1700:'numeric',701:'float64'}.get(c.type_code,str(c.type_code)) for c in cur.description}
    with path.open('wb') as stream,gzip.GzipFile(filename='',fileobj=stream,mode='wb',mtime=0,compresslevel=2) as f:
        cur.copy_expert(f'COPY ({sql}) TO STDOUT CSV HEADER',f)
    with gzip.open(path) as f:
        n=sum(1 for _ in f)-1
    return dict(rows=n,types=types,sha256=digest(path))


def freeze():
    OUT.mkdir(exist_ok=True)
    dest=OUT/VERSION
    catalogue={c:dict(availability='macro release' if c in MAC else 'bank filing',formula=FLAGS.get(c,'research_61.features.'+c),
                      timing='current or earlier only, release timestamps unverified') for c in FIELDS}
    catalogue.update({'missing_'+k:dict(availability=v['availability'],formula=k+' IS NULL',timing=v['timing']) for k,v in list(catalogue.items())})
    manifest=dict(version=VERSION,created=dt.datetime.now(dt.timezone.utc).isoformat(),splits=SPLITS,
                  methodology='Phase 3.1 preferred + 6.1 engineered, retrospective',
                  models={p.name:digest(p) for p in (ROOT.parent/'dbt/models').glob('*.sql')},
                  metadata_only=META,features=catalogue,missing='Empty CSV field = unknown. No fitted transformations.',
                  sample='All reporters. Filter eligible at origin, never require future membership.',
                  outcomes='Next same certificate within split only. ROA, NIM, noncurrent in percent. Profit falls >=25bp, quality share rises >=25bp, both requires both known. Test labels absent.',
                  reproduce='python -m research.finalize.freeze',files={})
    with tempfile.TemporaryDirectory(dir=OUT) as tmp,psycopg2.connect('') as db:
        db.set_session(readonly=True,isolation_level='REPEATABLE READ')
        folder=Path(tmp)/VERSION
        folder.mkdir()
        with db.cursor() as c:
            c.execute('select distinct report_date::text,ingestion_run_id::text,binding from p5_finance.int_bound_source order by 1,2')
            manifest['fdic']=c.fetchall()
            c.execute('select distinct f.run_id,r.source,r.finished::text from research_61.features f join p4_input.runs r on f.run_id=r.id')
            manifest['macro']=c.fetchall()
            for split in SPLITS:
                for kind in (['features'] if split=='test' else ['features','labels']):
                    name=split+'_'+kind+'.csv.gz'
                    manifest['files'][name]=save(c,query(split,kind=='labels'),folder/name)
        path=folder/'manifest.json'
        path.write_text(json.dumps(manifest,indent=2))
        if dest.exists():
            old=json.loads((dest/'manifest.json').read_text())
            manifest=json.loads(path.read_text())
            manifest['created']=old['created']
            if old!=manifest or any(digest(dest/k)!=v['sha256'] for k,v in old['files'].items()):
                raise ValueError('Version differs. Preserve existing snapshot and allocate a new version.')
        else:
            folder.rename(dest)
        (ROOT/'manifest.json').write_bytes((dest/'manifest.json').read_bytes())

if __name__=='__main__':
    freeze()
