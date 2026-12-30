import joblib,time,platform,sklearn
from sklearn.metrics import average_precision_score,mean_absolute_error,precision_recall_curve
from sklearn.isotonic import IsotonicRegression
from scipy.special import logit
from .core import *


def threshold(y,p):
    pre,rec,t=precision_recall_curve(y,p)
    return float(t[np.argmax((2*pre*rec/(pre+rec+1e-14))[:-1])])


def calibrate(method,p,y,v):
    if method=='sigmoid':
        c=LogisticRegression(C=100).fit(logit(np.clip(p,1e-8,1-1e-8))[:,None],y)
        return c,lambda z:c.predict_proba(logit(np.clip(z,1e-8,1-1e-8))[:,None])[:,1]
    c=IsotonicRegression(out_of_bounds='clip').fit(p,y)
    return c,c.predict


def run():
    start=time.time()
    a,b=load('train'),load('validation')
    tune,tracks,thresholds=[],[],[]
    for target in CLS+list(REG):
        binary=target in CLS
        train=a[a[target].notna()]
        val=b[b.report_date<'2024-12-31'].copy()
        print(target,len(train),flush=True)
        for year in [2019,2020]:
            for rolling in [False,True]:
                tr,va=fold(a,target,year,rolling)
                for depth in [7,15]:
                    model=pipeline('boost',binary,depth).fit(tr[SMALL],tr[target])
                    score=average_precision_score(va[target],model.predict_proba(va[SMALL])[:,1]) if binary else mean_absolute_error(va[target],model.predict(va[SMALL]))
                    tune.append(dict(target=target,year=year,rolling=rolling,leaves=depth,score=score,
                        first=tr.report_date.min(),last_label=tr.outcome_date.max(),origin=va.report_date.min(),n=len(tr)))
        scores=pd.DataFrame(tune).query('target==@target and not rolling').groupby('leaves').score.mean()
        depth=int(scores.idxmax() if binary else scores.idxmin())
        kinds=['prevalence','rule','logit','weighted','tree','forest','boost'] if binary else ['persist','mean','ols','ridge','elastic','forest','boost']
        configs=[(k,'compact') for k in kinds]+[('boost','financial'),('boost','full')]
        if target=='both_down':
            configs += [('boost','no_flags'),('boost','lagged'),('unclipped','compact')]
        preds=val[KEY+[target,'asset_band','funds_change_bp','asset_break','loan_break','efficiency_tail','missing_cet1_pct']].copy()
        if not binary:
            preds['current']=val[REG[target]]
        for kind,group in configs:
            tick=time.time()
            cols=SETS[group]
            name=kind+'_'+group
            def fit(tr,va):
                y=tr[target]
                if kind in ('prevalence','mean'):
                    return y.mean(),np.full(len(va),y.mean())
                if kind=='persist':
                    return REG[target],va[REG[target]].to_numpy()
                if kind=='rule':
                    rates=y.groupby(rule(tr)).mean()
                    return rates,rule(va).map(rates).fillna(y.mean()).to_numpy()
                model=pipeline(kind,binary,depth).fit(features(tr,cols),y)
                X=features(va,cols)
                return model,model.predict_proba(X)[:,1] if binary else model.predict(X)
            if binary:
                prob,truth=[],[]
                for year in [2021,2022]:
                    tr,va=fold(a,target,year)
                    prob.append(fit(tr,va)[1])
                    truth.append(va[target].to_numpy())
                p,y=np.concatenate(prob),np.concatenate(truth)
            model,v=fit(train,val)
            calibrators={}
            methods=['raw','sigmoid','isotonic'] if binary and kind in ['logit','boost','weighted','forest'] else ['raw']
            for method in methods:
                key=name if method=='raw' else name+'_'+method
                if binary:
                    if method=='raw':
                        cp,cv=p,v
                    else:
                        calibrators[method],fn=calibrate(method,p,y,v)
                        cp,cv=fn(p),fn(v)
                    thresholds.append(dict(target=target,model=key,threshold=threshold(y,cp),
                        t21=threshold(truth[0],cp[:len(truth[0])]),t22=threshold(truth[1],cp[len(truth[0]):])))
                    preds[key]=cv
                else:
                    preds[key]=v
            path=ART/f'{target}_{name}.joblib'
            actual={'prevalence':[],'mean':[],'persist':[REG.get(target)],'rule':['change_roa','change_noncurrent','equity_to_assets_pct']}.get(kind,cols)
            joblib.dump(dict(base=model,columns=actual,calibrators=calibrators),path,compress=2)
            tracks.append(dict(target=target,model=name,version='6.3.1',dataset='6.2b.1',seed=SEED,
                train_start=str(train.report_date.min().date()),train_end=str(train.report_date.max().date()),
                last_label=str(train.outcome_date.max().date()),evaluation='2023Q1–2024Q3',n=len(train),
                features=actual,config=str(model) if not hasattr(model,'get_params') else model.get_params(),
                seconds=time.time()-tick,path=str(path.relative_to(OUT)),python=platform.python_version(),
                sklearn=sklearn.__version__,numpy=np.__version__,pandas=pd.__version__))
            print(name,round(time.time()-tick,2),flush=True)
        preds.to_pickle(ART/f'{target}.pkl')
        pd.DataFrame(tune).to_csv(T/'tuning.csv',index=False)
        pd.DataFrame(thresholds).to_csv(T/'thresholds.csv',index=False)
        (T/'experiments.json').write_text(json.dumps(tracks,default=str,indent=2))
    print('Training seconds',time.time()-start)

if __name__=='__main__':
    run()
