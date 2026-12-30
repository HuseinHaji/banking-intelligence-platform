"""One-time reconstruction and replay of the locked evaluation."""
import sys
from decimal import Decimal
from .verify import *
from research.ml.evaluate import business

LABEL=CACHE/'observed.csv.gz'
RECEIPT=D/'receipt.json'


def reconstruct(raw):
    # Compare exact source decimals at the 25 bp boundary.
    base=raw[KEY+list(REG.values())].copy()
    assert not base.duplicated(KEY).any() and base.report_date.dt.is_quarter_end.all()
    future=base.rename(columns={v:k for k,v in REG.items()}|{'report_date':'outcome_date'})
    future['report_date']=future.outcome_date-pd.offsets.QuarterEnd()
    z=base.merge(future,on=KEY,how='left',validate='1:1')
    def compare(x,y):
        return float(Decimal(str(x))-Decimal(str(y))>=Decimal('.25')) if pd.notna(x) and pd.notna(y) else np.nan
    z['profit_down']=[compare(x,y) for x,y in zip(z.roa_pct,z.next_roa)]
    z['quality_down']=[compare(x,y) for x,y in zip(z.next_noncurrent,z.noncurrent_pct)]
    z['both_down']=z.profit_down*z.quality_down
    return z[KEY+['outcome_date']+CLS+list(REG)]


def archive(records):
    CACHE.mkdir(exist_ok=False)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    dest=D/stamp
    dest.mkdir()
    for path in [F,DATA/'manifest.json',T/'thresholds.csv']:
        shutil.copyfile(path,dest/path.name)
    (dest/'before.json').write_text(json.dumps(dict(timestamp=stamp,code='6.4.0',sources=provenance(),artifacts=records),indent=2))
    return stamp


def evaluate(a,period,ledger):
    metrics,coverage,queue=[],[],[]
    a=a[a.eligible.eq('t') & a.report_date.lt(a.report_date.max())].sort_values(['report_date','cert']).copy()
    a['tie']=pd.util.hash_pandas_object(a.cert,index=False)
    for k in ALL:
        if M['files']['test_features.csv.gz']['types'][k]=='boolean':
            assert set(a[k].dropna())<={'t','f'}
            a[k]=a[k].map({'t':1.,'f':0.})
        else:
            a[k]=pd.to_numeric(a[k])
    for target,m in MODELS.items():
        names=[m['model']]+EXTRA.get(target,[])
        for name in names:
            rec,=[r for r in ledger if r['target']==target and r['model']==name]
            a[name]=predict(rec,a)
            if target in CLS:
                assert a[name].between(0,1).all()
        if target=='both_down':
            for name in names:
                for date,g in a.groupby('report_date'):
                    for k in [.01,.05,.1,.2]:
                        queue.append(dict(period=period,model=name,date=str(date.date()),k=k,
                                          **capacity(g.assign(score=g[name]),target,k)))
        def cohorts():
            yield 'all','all',a
            for key,series in [('quarter',a.report_date.dt.to_period('Q')),('size',a.asset_band),
                               ('CET1 missing',a.missing_cet1_pct),('CPI missing',a.missing_inflation_pct)]:
                for label,g in a.groupby(series):
                    yield key,str(label),g
        for group,key,g in cohorts():
            header=dict(period=period,target=target,group=group,key=key)
            obs=g[target].notna()
            usable=obs if target in CLS else obs & g[REG[target]].notna()
            coverage.append(dict(**header,eligible=len(g),banks=g.cert.nunique(),no_report=g.outcome_date.isna().sum(),
                unknown=(~obs).sum(),known=obs.sum(),usable=usable.sum(),coverage=obs.mean(),
                positive=g[target].eq(1).sum() if target in CLS else None,
                negative=g[target].eq(0).sum() if target in CLS else None))
            u=g[usable]
            if len(u)<2:
                continue
            y=u[target].values
            for name in names:
                pred=u[name].values
                if target in CLS:
                    stats=classification(y,pred,TH[target,name])
                    stats['mean_probability']=pred.mean()
                    if min(y.sum(),len(y)-y.sum())<10:
                        stats['intercept']=stats['slope']=np.nan
                else:
                    stats=regression(y,pred,u[REG[target]].values,u.mean_compact.values)
                metrics.append(dict(**header,model=name,**stats))
    return metrics,coverage,queue


def run(create=False):
    records=verify()
    if create:
        if RECEIPT.exists() or CACHE.exists():
            raise FileExistsError('Use replay. Never reconstruct twice.')
        stamp=archive(records)
    else:
        receipt=json.loads(RECEIPT.read_text())
        stamp=receipt['stamp']
        before=json.loads((D/stamp/'before.json').read_text())
        assert before['sources']==provenance() and before['artifacts']==records
        assert sha(LABEL)==receipt['label_sha256']
    raw=pd.read_csv(DATA/'test_features.csv.gz',dtype={c:str for c in REG.values()},parse_dates=['report_date'],low_memory=False)
    assert len(raw)==30844 and raw.report_date.between('2025-01-01','2026-09-30').all()
    assert raw.report_date.nunique()==7 and not set(CLS+list(REG))&set(raw)
    if create:
        labels=reconstruct(raw)
        labels.to_csv(LABEL,index=False,compression='gzip',mode='x')
        RECEIPT.write_text(json.dumps(dict(stamp=stamp,label_sha256=sha(LABEL),rows=len(labels),
            last_outcome=str(labels.outcome_date.max().date()),generated=datetime.now(timezone.utc).isoformat()),indent=2))
    labels=pd.read_csv(LABEL,parse_dates=['report_date','outcome_date'])
    a=raw.merge(labels,on=KEY,validate='1:1')
    assert len(a)==len(raw) and (a.outcome_date.isna()|a.outcome_date.eq(a.report_date+pd.offsets.QuarterEnd())).all()
    assert a.loc[a.outcome_date.isna(),CLS+list(REG)].isna().all().all()
    assert a.outcome_date.max()==pd.Timestamp('2026-09-30')
    # Validation must include ineligible next-quarter reporters in label construction.
    v=pd.read_csv(DATA/'validation_features.csv.gz',parse_dates=['report_date'],low_memory=False).merge(
        pd.read_csv(DATA/'validation_labels.csv.gz',parse_dates=['report_date','outcome_date']),on=KEY,validate='1:1')
    for k in CLS:
        v[k]=v[k].map({'t':1.,'f':0.})
    ledger=json.loads((T/'experiments.json').read_text())
    vv=evaluate(v,'validation',ledger)
    tt=evaluate(a,'reserved',ledger)
    metrics,cov,queue=[pd.DataFrame(x+y) for x,y in zip(vv,tt)]
    pooled=queue.groupby(['period','model','k'],as_index=False).sum(numeric_only=True)
    for file,z in [('metrics',metrics),('coverage',cov),('queue',business(queue)),('capacity',business(pooled))]:
        if file in ('queue','capacity'):
            z['confirmed_yield']=z.hits/z.reviews
        csv=z.to_csv(index=False)
        path=D/(file+'.csv')
        if path.exists():
            assert csv==path.read_text(),file
        else:
            path.write_text(csv)
    print('Verified evaluation',stamp)

if __name__=='__main__':
    run(sys.argv[1:]==['--create-once'])
