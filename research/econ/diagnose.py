import pyhdfe
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller
from .data import read,aggregate,build,EX
from .run import T


def partial(a):
    keys=a.index.to_frame(index=False)
    m=pyhdfe.create(keys.to_numpy(),drop_singletons=False,compute_degrees=False)
    v=a.drop(columns=['weight','shock'],errors='ignore')
    return pd.DataFrame(m.residualize(v.to_numpy(float)),index=a.index,columns=v.columns)


def check():
    x=read()
    rows=[]
    for h in range(1,6):
        if h==3:
            z=aggregate(x)
            v=z[['spread','funds','gdp']].shift().rename(columns={'spread':'focus'}).assign(y=z.y).dropna()
            raw=v.copy()
            v=v-v.mean()
            pd.DataFrame({k:adfuller(z[k],maxlag=2,autolag='AIC')[:3] for k in ['spread','funds','gdp','y']},
                index=['stat','p','lag']).T.to_csv(T/'adf.csv')
        else:
            raw,_=build(x,h)
            v=partial(raw)
        y=v.pop('y')
        X=v.to_numpy()
        b=np.linalg.lstsq(X,y,rcond=None)[0]
        j=v.columns.get_loc('focus')
        r=y-X@b
        inv=np.linalg.inv(X.T@X)
        influence=r*(X@inv[:,j])
        score=influence if h==3 else influence.groupby(level=0).sum()
        if h==3:
            serial=r.autocorr()
            cross=np.nan
        else:
            d=pd.Series(r.index.get_level_values(1).to_period('Q').asi8,index=r.index)
            serial=r.corr(r.groupby(level=0).shift().where(d.groupby(level=0).diff().eq(1)))
            p=r.unstack().dropna()
            p=p.loc[p.std(axis=1)>0]
            u=p.sub(p.mean(axis=1),axis=0).div(p.std(axis=1),axis=0)
            n=len(u)
            cross=((u.sum()**2).sum()/(u.shape[1]-1)-n)/(n*(n-1))
        fitted=pd.Series(X@b,index=r.index)
        groups=pd.qcut(fitted,10,duplicates='drop')
        means=r.groupby(groups,observed=True).mean()
        residuals=pd.DataFrame({'residual':r,'fit':fitted})
        residuals.sample(min(len(r),2500),random_state=62).to_csv(T/f'resid{h}.csv',index=False)
        exposure=raw[EX.get(h,'focus')]
        rows.append(dict(H=h,independent=b[j],vif_max=np.diag(np.linalg.inv(v.corr())).max(),
            serial=serial,cross=cross,skew=r.skew(),excess=r.kurt(),max_score=score.abs().max(),
            abs_fit_corr=r.abs().corr(fitted.abs()),max_bin_bias=means.abs().max(),sd=exposure.std(),
            q25=exposure.quantile(.25),q75=exposure.quantile(.75)))
        print(h,rows[-1],flush=True)
    pd.DataFrame(rows).to_csv(T/'diagnostics.csv',index=False)

if __name__=='__main__':
    check()
