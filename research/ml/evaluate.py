"""Metrics on development validation data. No model fitting on validation."""
from .core import *
from scipy.special import expit,logit
from sklearn import metrics as sk


def calibration(y,p):
    z=logit(np.clip(p,1e-7,1-1e-7))
    if z.std()<1e-7 or len(np.unique(y))<2:
        return np.nan,np.nan
    X=np.column_stack([np.ones(len(z)),z])
    b=np.zeros(2)
    for _ in range(40):
        m=expit(X@b)
        try:
            step=np.linalg.solve((X.T*(m*(1-m)))@X,X.T@(y-m))
        except np.linalg.LinAlgError:
            break
        b+=step
        if abs(step).max()<1e-7:
            return tuple(b)
    return np.nan,np.nan


def classification(y,p,t):
    assert np.isfinite(p).all() and p.min()>=0 and p.max()<=1
    pred=p>=t
    tn,fp,fn,tp=sk.confusion_matrix(y,pred,labels=[0,1]).ravel()
    intercept,slope=calibration(y,p)
    return dict(n=len(y),prevalence=y.mean(),events=y.sum(),auc=sk.roc_auc_score(y,p) if y.min()!=y.max() else np.nan,
        ap=sk.average_precision_score(y,p),brier=np.mean((p-y)**2),log_loss=sk.log_loss(y,p,labels=[0,1]),
        intercept=intercept,slope=slope,precision=tp/max(tp+fp,1),recall=tp/max(tp+fn,1),
        f1=2*tp/max(2*tp+fp+fn,1),balanced=.5*(tp/max(1,tp+fn)+tn/max(1,tn+fp)),
        tn=tn,fp=fp,fn=fn,tp=tp,threshold=t)


def capacity(a,target,k):
    # Sort ties by a stable hash independent of outcomes and quarter order.
    z=a.sort_values(['score','tie'],ascending=[False,True])
    top=z.iloc[:int(np.ceil(len(z)*k))]
    y=top[target]
    return dict(reviews=len(top),known=y.count(),unknown=y.isna().sum(),hits=y.sum(),
                false_alerts=y.eq(0).sum(),missed=a[target].sum()-y.sum(),
                eligible=len(z),observable=z[target].count(),events=z[target].sum())


def business(v):
    v['precision']=v.hits/v.known
    v['recall']=v.hits/v.events
    v['prevalence']=v.events/v.observable
    v['lift']=v.precision/v.prevalence
    return v


def regression(y,p,current,mean):
    e=abs(p-y)
    mse=(e**2).mean()
    return dict(n=len(y),mae=e.mean(),rmse=np.sqrt(mse),median=np.median(e),
        r2_persist=1-mse/np.mean((y-current)**2),r2_mean=1-mse/np.mean((y-mean)**2),
        direction=np.mean(np.sign(p-current)==np.sign(y-current)),
        tail_sse=np.sort(e**2)[-int(np.ceil(len(e)*.01)):].sum()/max(1e-20,(e**2).sum()))


def groups(a):
    yield 'overall','all',a
    for name,key in [('quarter',a.report_date.dt.to_period('Q')),('size',a.asset_band),
                     ('rate',np.select([a.funds_change_bp>10,a.funds_change_bp< -10],['rising','falling'],'flat')),
                     ('capital_missing',a.missing_cet1_pct),('flagged',a[['asset_break','loan_break','efficiency_tail']].eq(1).any(axis=1))]:
        for label,g in a.groupby(key):
            if len(g)>=20:
                yield name,str(label),g


def run():
    cl,reg,cap,curves,pr=[],[],[],[],[]
    thresholds=pd.read_csv(T/'thresholds.csv').set_index(['target','model']).threshold
    for target in CLS+list(REG):
        a=pd.read_pickle(ART/f'{target}.pkl')
        binary=target in CLS
        models=list(a.columns)[9 if binary else 10:]
        a['tie']=pd.util.hash_pandas_object(a.cert,index=False)
        valid=a[target].notna()
        if not binary:
            valid &= a.current.notna()
        for model in models:
            header=dict(target=target,model=model)
            if binary:
                a['score']=a[model]
                for date,g in a.groupby('report_date'):
                    for k in [.01,.05,.1,.2]:
                        cap.append(dict(**header,date=date,k=k,**capacity(g,target,k)))
                v=a[valid]
                pp,rr,tt=sk.precision_recall_curve(v[target],v[model])
                for i in np.unique(np.linspace(0,len(rr)-1,150).astype(int)):
                    pr.append(dict(**header,precision=pp[i],recall=rr[i]))
                for _,g in v.groupby(pd.qcut(v[model],10,duplicates='drop'),observed=True):
                    curves.append(dict(**header,observed=g[target].mean(),forecast=g[model].mean(),n=len(g)))
            for group,key,g in groups(a[valid]):
                y,p=g[target].to_numpy(),g[model].to_numpy()
                row=dict(**header,group=group,key=key)
                if binary:
                    cl.append(dict(**row,**classification(y,p,thresholds[target,model])))
                else:
                    reg.append(dict(**row,**regression(y,p,g.current.to_numpy(),g.mean_compact.to_numpy())))
    v=pd.DataFrame(cap)
    pooled=business(v.groupby(['target','model','k'],as_index=False).sum(numeric_only=True))
    for name,frame in dict(classification=cl,regression=reg,capacity=business(v),business=pooled,
                           calibration=curves,pr=pr).items():
        pd.DataFrame(frame).to_csv(T/(name+'.csv'),index=False)

if __name__=='__main__':
    run()
