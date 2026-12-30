from tempfile import TemporaryFile
import pandas as pd
import numpy as np
import psycopg2

KEY=['cert','date']
CONTROLS={1:['D','Z','K','L'],2:['L','Z','K','A'],4:['Z','K','A','R'],5:['K','Z','A','deposit']}
EX={1:'D',2:'L',5:'K'}


def read():
    with psycopg2.connect('') as db, TemporaryFile() as f:
        db.set_session(readonly=True)
        with db.cursor() as c:
            c.copy_expert("""COPY (SELECT cert,report_date,eligible,reported_nim_pct,noncurrent_pct,
            net_loans_deposits_pct,equity_to_assets_pct,log_assets,total_assets,
            100.0*net_loans/total_assets,efficiency_pct,roa_pct,calc_roa_pct,
            net_loans_qoq_pct,total_deposits_qoq_pct,total_assets_qoq_pct,
            funds_change_bp/100,unemployment,gdp_qoq_pct,spread,funds
            FROM research_61.panel WHERE report_date between '2015-01-01' and '2024-12-31'
            ORDER BY cert,report_date) TO STDOUT CSV""",f)
        f.seek(0)
        x=pd.read_csv(f,names='cert date eligible M A D K Z assets L E R local G deposit jump F unemp gdp spread funds'.split(),
                      parse_dates=['date'],true_values=['t'],false_values=['f'])
    assert not x.duplicated(KEY).any() and x.date.max()<pd.Timestamp('2025-01-01')
    u=x.groupby('date').unemp.first().diff()
    x['U']=x.date.map(u)
    x['B']=x.gdp.lt(0).astype(float).where(x.gdp.notna())
    return x


def shift(x,k):
    s=x.groupby('cert').shift(k)
    ok=x.date.dt.to_period('Q').astype(int)-s.date.dt.to_period('Q').astype(int)==k
    return s.where(ok)


def aggregate(x):
    z=x[x.eligible].groupby('date').agg(y=('M','median'),banks=('M','count'),
        spread=('spread','first'),funds=('funds','first'),gdp=('gdp','first'))
    assert z.index.to_period('Q').is_monotonic_increasing and np.all(np.diff(z.index.to_period('Q').asi8)==1)
    return z


def build(x,h,variant='primary'):
    counts={}
    keep=pd.Series(True,index=x.index)
    def require(name,ok):
        nonlocal keep
        counts[name]=int((keep&~ok).sum())
        keep &= ok
    require('ineligible',x.eligible)
    k=int(h!=4)+int(variant=='extra lag')
    p=shift(x,k) if k else x
    y=shift(x,-1) if h in (2,4) else x
    require('history',p.eligible.eq(True))
    require('future',y.eligible.eq(True))
    a=p[CONTROLS[h]].copy()
    a['y']=y[{1:'M',2:'A',4:'R',5:'G'}[h]]
    if h==4:
        a['focus']=p.E
        if variant=='local ROA':
            a['R'],a['y']=p.local,y.local
    else:
        c=EX[h]
        a['shock']=x[{1:'F',2:'U',5:'B'}[h]]
        if variant=='tightening':
            a['shock']=a.shock.clip(lower=0)
        if variant=='baseline':
            a[c]=x.cert.map(x[x.eligible & x.date.eq(x.date.min())].set_index('cert')[c])
            require('baseline history',x.date>x.date.min())
        a['focus']=a[c]*a.shock
    require('missing_y',a.y.notna())
    require('missing_x',a.notna().all(axis=1))
    if variant=='no pandemic':
        require('period',~(x.date.dt.year.between(2020,2021)|y.date.dt.year.between(2020,2021)))
    if variant=='no jumps':
        require('discontinuity',~(x.jump.abs().ge(50)|p.jump.abs().ge(50)|y.jump.abs().ge(50)))
    if variant in ('small','large'):
        require('size',p.assets.lt(1000000) if variant=='small' else p.assets.ge(1000000))
    n=keep.groupby(x.cert).transform('sum')
    counts['complete_banks']=int(x.cert[keep & n.eq(x.date[keep].nunique())].nunique())
    if variant=='balanced':
        require('balance',n.eq(x.date[keep].nunique()))
    require('singleton',n.gt(1))
    if variant=='winsor':
        for c in set(a)-{'shock','focus'}:
            a[c]=a[c].clip(*a.loc[keep,c].quantile([.01,.99]))
        if h==4:
            a.focus=a.focus.clip(*a.loc[keep,'focus'].quantile([.01,.99]))
        else:
            a.focus=a[EX[h]]*a.shock
    if variant=='baseline':
        a=a.drop(columns=EX[h])
    a['weight']=p.assets
    return pd.concat([x[KEY],a],axis=1)[keep].set_index(KEY),counts
