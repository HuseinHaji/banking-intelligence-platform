"""Exploratory post-estimation checks on the frozen development design."""
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from research.econ.data import read,build,aggregate,shift
from research.econ.diagnose import partial
from research.econ.fit import record

ROOT=Path(__file__).parent
T=ROOT/'tables'
T.mkdir(exist_ok=True)


def fit(a,detail=False):
    v=partial(a)
    y=v.pop('y').values
    X=v.values
    n,k=X.shape
    inv=np.linalg.inv(X.T@X)
    b=inv@X.T@y
    j=v.columns.get_loc('focus')
    score=(X@inv)*(y-X@b)[:,None]
    groups=[pd.factorize(a.index.get_level_values(i))[0] for i in [0,1]]
    g,q=[max(i)+1 for i in groups]
    matrices=[]
    raw=[]
    rows=[]
    for name,ids in zip(['bank','quarter','intersection'],groups+[np.arange(n)]):
        size=np.bincount(ids)
        sums=np.column_stack([np.bincount(ids,weights=s) for s in score.T])
        raw.append(sums.T@sums)
        matrices.append(raw[-1]*(n-1)/(n-k-g-q+1)*len(size)/(len(size)-1))
        rows.append(dict(group=name,count=len(size),minimum=size.min(),median=np.median(size),maximum=size.max()))
    cov=matrices[0]+matrices[1]-matrices[2]
    if detail:
        for i,m in enumerate(matrices+[cov,raw[0]+raw[1]-raw[2]]):
            if i>=3:
                rows.append(dict(group='two-way' if i==3 else 'uncorrected'))
            rows[i].update(variance=m[j,j],**{f'eigen_{k}':z for k,z in enumerate(np.linalg.eigvalsh(m))})
        pd.DataFrame(rows).to_csv(T/'covariance.csv',index=False)
    s=pd.Series(score[:,j],index=v.index)
    return record(b[j],np.sqrt(cov[j,j]) if cov[j,j]>0 else np.nan,min(g,q)-1)|dict(N=n,banks=g,quarters=q),s


def growth(current,prior,assets):
    pos=prior.where(prior>0)
    return {'conventional':100*(current-prior)/pos,
            'log':100*np.log(current.where(current>0)/pos),
            'symmetric':200*(current-prior)/(current+prior).where((current>=0)&(prior>0)),
            'scaled':100*(current-prior)/assets.where(assets>0),
            'floor':(100*(current-prior)/pos).where(prior>=.01*assets)}


def run():
    x=read()
    rows=[]
    for h in [5,1,2,4,3]:
        print(h,flush=True)
        if h==3:
            z=aggregate(x)
            v=z[['spread','funds','gdp']].shift().assign(y=z.y).dropna()
            for date in v.index:
                u=v.drop(date)
                f=sm.OLS(u.y,sm.add_constant(u.drop(columns='y'))).fit(cov_type='HAC',cov_kwds=dict(maxlags=4,use_correction=True))
                rows.append(dict(H=h,variant='omit date',omit=date.date(),N=len(u),quarters=len(u),**record(f.params.spread,f.bse.spread,f.df_resid)))
            continue
        a,_=build(x,h)
        main,s=fit(a,h==5)
        rows.append(dict(H=h,variant='independent',**main))
        top=s.groupby(level=0).sum().abs().idxmax()
        def add(tag,u,omit=''):
            u=u[u.groupby(level=0).y.transform('size')>1]
            rows.append(dict(H=h,variant=tag,omit=omit,**fit(u)[0]))
        add('omit top bank',a.drop(top,level=0),top)
        if h==5:
            for i,key in enumerate(['banks','quarters']):
                q=s.groupby(level=i).agg(['sum','size'])
                q['score_sq']=q['sum']**2
                if i:
                    q['contraction']=a.shock.groupby(level=i).first()
                q.sort_values('score_sq',ascending=False).to_csv(T/(key+'.csv'))
            for yr in (2020,2022):
                add('omit contraction episode',a[~((a.index.get_level_values(1).year==yr)&a.shock.eq(1))],yr)
            loans=x.L*x.assets/100
            prior=shift(x,1)
            for tag,y in growth(loans,prior.L*prior.assets/100,prior.assets).items():
                w=x.copy()
                w['G']=y
                add(tag,build(w,h)[0])
            for tag in ['U','gdp']:
                u=a.copy()
                u['shock']=x.set_index(['cert','date'])[tag].reindex(a.index)
                u['focus']=u.shock*u.K
                add(tag,u.dropna())
        for d in a.index.get_level_values(1).unique():
            add('omit date',a.drop(d,level=1),d.date())
        pd.DataFrame(rows).to_csv(T/'progress.csv',index=False)
    old=pd.read_csv(ROOT.parent/'econ/tables/models.csv')
    old=old[old.variant.isin(['primary','asset weighted','baseline','winsor','balanced','no jumps','local ROA','trend','difference','SE bank','SE quarter','SE DK4'])]
    new=pd.DataFrame(rows)
    new['cov']=np.where(new.H==3,'HAC','two-way')
    components=pd.read_csv(T/'components.csv').assign(cov='two-way')
    out=pd.concat([old,new,components],ignore_index=True)
    out['sign']=np.sign(out.beta)
    out[['H','variant','omit','N','banks','quarters','cov','sign','beta','se','lo','hi','p']].to_csv(T/'matrix.csv',index=False)
    (T/'progress.csv').unlink(missing_ok=True)

if __name__=='__main__':
    run()
