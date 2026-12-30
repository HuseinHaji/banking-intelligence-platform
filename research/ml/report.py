"""Apply the development protocol to saved outputs and check serialized scores."""
import joblib
from sklearn.metrics import average_precision_score
from .core import *
from .audit import family
from .train import calibrate


def table(name):
    return pd.read_csv(T/f'{name}.csv')


def select():
    c=table('classification').query("group=='overall'").merge(table('business').query("k==0.1"),
        on=['target','model'],suffixes=('','_10'))
    r=table('regression').query("group=='overall'").copy()
    choices={}
    for target,g in c.groupby('target'):
        base=g.loc[g.model=='prevalence_compact','brier'].iat[0]
        ok=g[(g.ap>g.prevalence)&(g.brier<=base)]
        near=ok[(ok.precision_10>=ok.precision_10.max()-.005)&(ok.ap>=.9*ok.ap.max())].copy()
        if near.empty:
            near=ok.nlargest(1,'precision_10').copy()
        near['rank_cost']=near.model.map(lambda s: (0 if s.startswith('rule') else 1 if s.startswith('logit')
            else 2 if s.startswith('tree') else 3 if '_compact' in s else 4 if 'financial' in s else 5))
        choices[target]=near.sort_values(['rank_cost','brier']).model.iat[0]
    for target,g in r.groupby('target'):
        choices[target]=g[g.mae<=1.02*g.mae.min()].model.iat[0]
    c.to_csv(T/'leaderboard.csv',index=False)
    return choices


def check_scores(b):
    meta=json.loads((T/'experiments.json').read_text())
    for target in CLS+list(REG):
        a=pd.read_pickle(ART/f'{target}.pkl')
        assert b[KEY].reset_index(drop=True).equals(a[KEY].reset_index(drop=True))
        for item in [i for i in meta if i['target']==target]:
            file=OUT/item['path']
            item['sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
            obj=joblib.load(file)
            model,cols=obj['base'],obj['columns']
            name=item['model']
            if name.startswith('rule'):
                v=rule(b).map(model)
            elif name.startswith('persist'):
                v=b[model]
            elif name.startswith(('mean','prevalence')):
                v=model
            else:
                v=model.predict_proba(b[cols])[:,1] if target in CLS else model.predict(b[cols])
            np.testing.assert_allclose(a[name],v,equal_nan=True)
            for method,cal in obj['calibrators'].items():
                if method=='sigmoid':
                    from scipy.special import logit
                    score=cal.predict_proba(logit(np.clip(v,1e-8,1-1e-8))[:,None])[:,1]
                else:
                    score=cal.predict(v)
                np.testing.assert_allclose(a[name+'_'+method],score)
    return meta


def explain(b):
    rng=np.random.default_rng(SEED)
    a=b[b.both_down.notna()]
    pack=joblib.load(ART/'both_down_boost_compact.joblib')
    booster=pack['base']
    X=a[SMALL]
    y=a.both_down
    p=booster.predict_proba(X)[:,1]
    imp=[]
    for date,idx in X.groupby(a.report_date).indices.items():
        g=X.iloc[idx]
        baseline=average_precision_score(y.iloc[idx],p[idx])
        for k in SMALL:
            diffs=[]
            for _ in range(3):
                z=g.copy()
                z[k]=rng.permutation(z[k])
                diffs.append(baseline-average_precision_score(y.iloc[idx],booster.predict_proba(z)[:,1]))
            imp.append(dict(date=date,feature=k,family=family(k),drop=np.mean(diffs)))
    frame=pd.DataFrame(imp)
    frame.to_csv(T/'quarter_importance.csv',index=False)
    frame.groupby('feature')['drop'].agg(['mean','std','min','max']).sort_values('mean',ascending=False).to_csv(T/'feature_importance.csv')
    log=joblib.load(ART/'both_down_logit_compact.joblib')['base']
    pd.DataFrame(dict(feature=SMALL,standardized=log[-1].coef_[0])).to_csv(T/'coefficients.csv',index=False)
    # Fixed local reference from the training-only imputer.
    j=np.argmax(p)
    local=[]
    for i,k in enumerate(SMALL):
        row=X.iloc[[j]].copy()
        row[k]=log[0].statistics_[i]
        local.append(dict(feature=k,value=X.iloc[j,i],reference=row[k].iat[0],original=p[j],
            replaced=booster.predict_proba(row)[0,1]))
    pd.DataFrame(local).to_csv(T/'individual.csv',index=False)


def run():
    b=load('validation')
    b=b[b.report_date<'2024-12-31']
    choices=select()
    print(choices,flush=True)
    meta=check_scores(b)
    frozen={}
    for target,name in choices.items():
        m=next(x.copy() for x in meta if x['target']==target and x['model']==name.removesuffix('_sigmoid').removesuffix('_isotonic'))
        m['selected']=name
        if target in CLS:
            m['threshold']=float(table('thresholds').query('target==@target and model==@name').threshold.iat[0])
        frozen[target]=m
    (T/'model_selection.json').write_text(json.dumps(dict(models=frozen,holdout='sealed',policy='docs/phase63/plan.md',
        dataset_manifest_sha256=hashlib.sha256((DATA/'manifest.json').read_bytes()).hexdigest()),indent=2))
    explain(b)

if __name__=='__main__':
    run()
