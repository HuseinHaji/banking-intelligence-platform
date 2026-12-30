import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t
from linearmodels.panel import PanelOLS,RandomEffects

CL=dict(cov_type='clustered',cluster_entity=True,cluster_time=True,group_debias=True)
COV={'two-way':CL,'ordinary':dict(cov_type='unadjusted'),'HC':dict(cov_type='robust'),
     'bank':dict(CL,cluster_time=False),'quarter':dict(CL,cluster_entity=False),
     'DK4':dict(cov_type='kernel',kernel='bartlett',bandwidth=4)}


def record(b,se,df):
    stat=b/se
    k=t.ppf(.975,df)*se
    return dict(beta=b,se=se,df=df,t=stat,p=2*t.sf(abs(stat),df),lo=b-k,hi=b+k)


def panel(a,model='TW',cov='two-way',weighted=False):
    bank=model in ('TW','bank')
    time=model in ('TW','quarter','FD','CRE','RE')
    v=a.drop(columns=['weight','shock'],errors='ignore').copy()
    if not time and 'shock' in a:
        v['shock']=a.shock
    if model=='FD':
        d=v.index.get_level_values(1).to_period('Q').asi8
        v=v.groupby(level=0).diff().loc[pd.Series(d,index=v.index).groupby(level=0).diff().eq(1)].dropna()
    y=v.pop('y')
    extra={}
    if model in ('RE','CRE'):
        if model=='CRE':
            v=v.join(v.groupby(level=0).transform('mean').add_prefix('avg_'))
        dt=pd.get_dummies(v.index.get_level_values(1),drop_first=True,dtype=float)
        dt.index=v.index
        fit=RandomEffects(y,sm.add_constant(v.join(dt))).fit(**COV[cov])
        if model=='CRE':
            test=fit.wald_test(np.eye(len(fit.params))[np.array([str(k).startswith('avg_') for k in fit.params.index])])
            extra['mundlak_p']=test.pval
    else:
        if not (bank or time):
            v=sm.add_constant(v)
        fit=PanelOLS(y,v,entity_effects=bank,time_effects=time,
            weights=a.weight if weighted else None).fit(low_memory=True,**COV[cov])
    n,q=map(lambda i:v.index.get_level_values(i).nunique(),[0,1])
    df={'two-way':min(n,q)-1,'bank':n-1,'quarter':q-1,'DK4':q-1}.get(cov,fit.df_resid)
    out=dict(model=model,cov=cov,N=len(y),banks=n,quarters=q,bank_FE=bank,time_FE=time,
        r2=fit.rsquared,within=fit.rsquared_within,between=fit.rsquared_between,overall=fit.rsquared_overall,
        **record(fit.params.focus,fit.std_errors.focus,df),**extra)
    return out,fit


def series(z,variant='primary'):
    a=z[['spread','funds','gdp']].shift(2 if variant=='extra lag' else 1).rename(columns={'spread':'focus'})
    a['y']=z.y
    if variant=='trend':
        a['trend']=np.arange(len(a))
    if variant=='difference':
        a=a.diff()
    if variant=='no pandemic':
        a=a[~a.index.year.isin([2020,2021,2022]) | (a.index>='2022-06-30')]
    a=a.dropna()
    y=a.pop('y')
    kw={'cov_type':'HAC','cov_kwds':dict(maxlags=4,use_correction=True)}
    if variant=='HC3':
        kw={'cov_type':'HC3'}
    if variant=='ordinary':
        kw={}
    fit=sm.OLS(y,sm.add_constant(a)).fit(**kw)
    return dict(model='OLS',cov=kw.get('cov_type','ordinary'),N=len(y),quarters=len(y),
        bank_FE=False,time_FE=False,r2=fit.rsquared,**record(fit.params.focus,fit.bse.focus,fit.df_resid)),fit
