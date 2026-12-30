from .core import *


def family(k):
    k=k.removeprefix('missing_')
    if k in MAC:
        return 'national cycle'
    for name,words in [('size',['log_assets','total_assets','consecutive','continuous','asset_break']),
                       ('capital',['cet1','equity','negative']),('funding',['deposit','fund']),
                       ('asset quality',['noncurrent','chargeoff','loan','credit','lending','mix'])]:
        if any(w in k for w in words):
            return name
    return 'profitability'


def run():
    a,b=load('train'),load('validation')
    register=[]
    for k in ALL:
        register.append(dict(feature=k,**M['features'][k],family=family(k),**{s:k in cols for s,cols in SETS.items()},
            caution='release and vintage unverified' if k in MAC else 'requires released filing, revisions possible',
            purpose='coverage' if k.startswith('missing_') else 'financial condition or exposure'))
    pd.DataFrame(register).to_csv(T/'register.csv',index=False)
    a[SMALL].corr().to_csv(T/'correlation.csv')
    stats,drift=[],[]
    for name,x in [('train',a),('validation',b)]:
        for target in CLS+list(REG):
            y=x[target]
            stats.append(dict(split=name,target=target,eligible=len(x),banks=x.cert.nunique(),observed=y.count(),
                       observed_banks=x.loc[y.notna(),'cert'].nunique(),missing=y.isna().sum(),
                       events=y.sum() if target in CLS else None,mean=y.mean(),median=y.median(),
                       common=int((y.notna()&x[REG[target]].notna()).sum()) if target in REG else y.count()))
    for d,g in b.groupby('report_date'):
        for k in ALL:
            v=a[k]
            drift.append(dict(quarter=d,field=k,missing_change=g[k].isna().mean()-v.isna().mean(),
                shift_sd=(g[k].mean()-v.mean())/v.std() if v.std()>0 else np.nan))
    pd.DataFrame(stats).to_csv(T/'samples.csv',index=False)
    pd.DataFrame(drift).to_csv(T/'drift.csv',index=False)

if __name__=='__main__':
    run()
