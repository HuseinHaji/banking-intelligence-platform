"""Fail closed before access to reserved observations."""
from datetime import datetime,timezone
import shutil
import sklearn,joblib
from research.ml.core import *
from research.ml.evaluate import classification,regression,capacity

D=ROOT.parent.parent/'docs/phase64'
F=T/'model_selection.json'
MODELS=json.loads(F.read_text())['models']
EXTRA={'both_down':['prevalence_compact','rule_compact','logit_compact'],**{k:['mean_compact'] for k in REG}}
TH=pd.read_csv(T/'thresholds.csv').set_index(['target','model']).threshold
CACHE=OUT/'phase64'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def predict(model,x):
    obj=joblib.load(OUT/model['path'])
    m=obj['base']
    name=model['model']
    assert obj['columns']==model['features']
    if name.startswith('persist'):
        assert m==REG[model['target']]==model['config']
        return x[m].to_numpy()
    if name.startswith('rule'):
        return rule(x).map(m).to_numpy()
    if name.startswith(('mean','prevalence')):
        return np.full(len(x),m)
    assert list(m.feature_names_in_)==model['features']
    assert json.loads(json.dumps(m.get_params(),default=str))==model['config']
    return m.predict_proba(features(x,model['features']))[:,1]


def verify():
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert sha(DATA/'manifest.json')==json.loads(F.read_text())['dataset_manifest_sha256']
    assert json.loads((DATA/'manifest.json').read_text())==M and M['version']=='6.2b.1'
    assert M['splits']['test']==['2025-01-01','2026-09-30']
    assert set(MODELS)==set(CLS+list(REG))
    for k,item in M['files'].items():
        assert sha(DATA/k)==item['sha256']
    for k,v in M['models'].items():
        assert sha(ROOT.parent/'dbt/models'/k)==v
    register=pd.read_csv(T/'register.csv')
    assert register.feature.tolist()==ALL and len(set(ALL))==104
    ledger=json.loads((T/'experiments.json').read_text())
    b=load('validation')
    b=b[b.report_date<'2024-12-31'].reset_index(drop=True)
    records=[]
    for target,m in MODELS.items():
        assert sha(OUT/m['path'])==m['sha256']
        assert m['selected']==m['model']==('boost_full' if target=='profit_down' else 'boost_compact' if target in CLS else 'persist_compact')
        assert m['features']==(ALL if target=='profit_down' else SMALL if target in CLS else [REG[target]])
        cached=pd.read_pickle(ART/f'{target}.pkl').reset_index(drop=True)
        pd.testing.assert_frame_equal(cached[KEY+[target]],b[KEY+[target]])
        for name in [m['model']]+EXTRA.get(target,[]):
            rec,=[r for r in ledger if r['target']==target and r['model']==name]
            if name==m['model']:
                assert all(m[key]==val for key,val in rec.items())
            assert (rec['train_start'],rec['train_end'],rec['last_label'])==('2015-03-31','2022-09-30','2022-12-31')
            assert (rec['dataset'],rec['version'])==('6.2b.1','6.3.1')
            assert (rec['numpy'],rec['pandas'],rec['sklearn'])==(np.__version__,pd.__version__,sklearn.__version__)
            pred=predict(rec,b)
            np.testing.assert_allclose(pred,cached[name],rtol=1e-12,atol=1e-12)
            if target in CLS:
                cutoff=TH[target,name]
                if name==m['model']:
                    assert cutoff==m['threshold']
                row=pd.read_csv(T/'classification.csv').query("target==@target and model==@name and group=='overall'").iloc[0]
                mask=b[target].notna()
                result=classification(b.loc[mask,target].values,pred[mask],cutoff)
                np.testing.assert_allclose([result[k] for k in ['auc','ap','brier','tp','fp']],[row[k] for k in ['auc','ap','brier','tp','fp']])
            records.append(dict(target=target,name=name,sha256=sha(OUT/rec['path']),path=rec['path']))
    return records


def provenance():
    files=[*Path(__file__).parent.glob('*.py'),ROOT/'core.py',ROOT/'evaluate.py',F,T/'register.csv',T/'experiments.json',
           T/'thresholds.csv',T/'classification.csv',T/'regression.csv',T/'business.csv',T/'capacity.csv',
           D.parent/'phase63/README.md',D.parent/'phase63/plan.md',DATA/'manifest.json']
    return {str(p.relative_to(ROOT.parents[1])):sha(p) for p in files}


if __name__=='__main__':
    print('Verified',len(verify()),'artifacts')
