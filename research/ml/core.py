"""Static development folds on release 6.2b.1. No reserved loader."""
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator,TransformerMixin
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression,LinearRegression,Ridge,ElasticNet
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier,RandomForestRegressor,HistGradientBoostingClassifier,HistGradientBoostingRegressor

ROOT=Path(__file__).parent
T=ROOT/'tables'
OUT=ROOT.parent/'outputs'
DATA=OUT/'6.2b.1'
ART=OUT/'ml63'
ART.mkdir(exist_ok=True)
M=json.loads((ROOT.parent/'finalize/manifest.json').read_text())
SEED=630
CLS=['both_down','profit_down','quality_down']
REG={'next_roa':'roa_pct','next_nim':'reported_nim_pct','next_noncurrent':'noncurrent_pct'}
ALL=list(M['features'])
MAC=[k for k in ALL if M['features'][k]['availability']=='macro release']
FIN=[k for k in ALL if k not in MAC]
SMALL='roa_pct reported_nim_pct noncurrent_pct equity_to_assets_pct net_loans_deposits_pct log_assets net_loans_qoq_pct change_roa change_noncurrent sd4_roa mean4_roa_pct'.split()
SETS={'compact':SMALL,'financial':FIN,'full':ALL,'lagged':[k for k in FIN if k.startswith('lag_')],'no_flags':[k for k in FIN if not k.startswith('missing_')]}
KEY=['cert','report_date']


def load(split):
    if split not in ('train','validation'):
        raise ValueError('Development only')
    def part(kind):
        name=f'{split}_{kind}.csv.gz'
        p=DATA/name
        assert hashlib.sha256(p.read_bytes()).hexdigest()==M['files'][name]['sha256']
        return pd.read_csv(p,low_memory=False)
    a=part('features').merge(part('labels'),on=KEY,validate='1:1')
    assert len(a)==M['files'][split+'_features.csv.gz']['rows']
    for k in ('report_date','outcome_date'):
        a[k]=pd.to_datetime(a[k])
    lo,hi=pd.to_datetime(M['splits'][split])
    assert a.report_date.between(lo,hi).all() and a.outcome_date.dropna().max()<=hi
    assert (a.outcome_date.isna()|a.outcome_date.eq(a.report_date+pd.offsets.QuarterEnd())).all()
    for k in ALL+CLS:
        if a[k].dtype=='object':
            assert set(a[k].dropna().unique())<={'t','f'}
            a[k]=a[k].map({'t':1.,'f':0.})
    assert a.loc[a.outcome_date.isna(),CLS+list(REG)].isna().all().all()
    return a[a.eligible=='t'].sort_values(['report_date','cert']).reset_index(drop=True)


def fold(a,target,year,rolling=False):
    first=pd.Timestamp(year,3,31)
    ok=a[target].notna()
    train=ok & (a.outcome_date<first)
    if rolling:
        train &= a.report_date>=first-pd.offsets.QuarterEnd(13)
    val=ok & a.report_date.dt.year.eq(year)
    assert a.loc[train,'outcome_date'].max()<a.loc[val,'report_date'].min()
    return a[train],a[val]


class Clip(BaseEstimator,TransformerMixin):
    def fit(self,X,y=None):
        self.bounds_=np.quantile(X,[.01,.99],axis=0)
        return self
    def transform(self,X):
        return np.clip(X,*self.bounds_)


def pipeline(kind,binary,depth=7):
    hist=HistGradientBoostingClassifier if binary else HistGradientBoostingRegressor
    forest=RandomForestClassifier if binary else RandomForestRegressor
    if kind=='boost':
        return make_pipeline(hist(max_iter=65,max_leaf_nodes=depth,min_samples_leaf=100,learning_rate=.09,
                                  l2_regularization=2,early_stopping=False,random_state=SEED))
    base=[SimpleImputer(strategy='median',keep_empty_features=True)]
    if kind=='forest':
        return make_pipeline(*base,forest(n_estimators=32,max_depth=8,min_samples_leaf=55,max_features=.65,
                                         max_samples=.45,n_jobs=2,random_state=SEED))
    if kind=='tree':
        return make_pipeline(*base,DecisionTreeClassifier(max_depth=5,min_samples_leaf=150,random_state=SEED))
    if kind!='unclipped':
        base.append(Clip())
    model={'ols':LinearRegression(),'ridge':Ridge(alpha=100),
           'elastic':ElasticNet(alpha=.01,l1_ratio=.3,max_iter=1500)}.get(kind,
           LogisticRegression(C=.1,max_iter=500,class_weight='balanced' if kind=='weighted' else None,random_state=SEED))
    return make_pipeline(*base,StandardScaler(),model)


def features(x,cols):
    if not set(cols)<=set(ALL):
        raise ValueError('Outside release allowlist')
    return x[cols]


def rule(a):
    return ((a.change_roa<0).astype(int)+(a.change_noncurrent>0).astype(int)+(a.equity_to_assets_pct<9).astype(int))
