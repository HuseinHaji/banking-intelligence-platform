import joblib
import pytest
from .core import *
from .evaluate import capacity,classification,regression
from .train import threshold


@pytest.fixture(scope='module')
def dev():
    return load('train')


def test_protected():
    with pytest.raises(ValueError):
        load('test')
    assert len(ALL)==104 and set(ALL).isdisjoint(KEY+CLS+list(REG))
    for k in KEY+CLS+list(REG)+['outcome_date','eligible']:
        with pytest.raises(ValueError):
            features(pd.DataFrame(),[k])


@pytest.mark.parametrize('rolling',[True,False])
def test_time(dev,rolling):
    for year in range(2019,2023):
        a,b=fold(dev,'both_down',year,rolling)
        assert a.outcome_date.max()+pd.Timedelta(days=60)<b.report_date.min()
        assert a.both_down.notna().all() and b.both_down.notna().all()
        assert not set(a.report_date)&set(b.report_date)
        if rolling:
            assert a.report_date.nunique()==12


def test_alignment(dev):
    x=dev[dev.both_down.notna()]
    assert (x.report_date+pd.offsets.QuarterEnd()==x.outcome_date).all()
    assert x.both_down.eq(x.profit_down*x.quality_down).all()
    assert dev.loc[dev.report_date.eq('2022-12-31'),CLS+list(REG)].isna().all().all()


def test_transform():
    X=pd.DataFrame({'a':[1.,2.,3.,np.nan,5.]})
    model=pipeline('logit',True).fit(X,[0,1,1,0,0])
    model.predict(pd.DataFrame({'a':[100000.]}))
    assert model[0].statistics_[0]==2.5
    assert model[1].bounds_.max()<5


def test_rank():
    g=pd.DataFrame(dict(score=[.1,.9,.8,.2,.3],tie=range(5),event=[1,1,np.nan,0,0]))
    r=capacity(g,'event',.4)
    assert (r['hits'],r['missed'],r['unknown'],r['false_alerts'],r['reviews'])==(1,1,1,0,2)


def test_cls():
    y=np.array([0,1,0,1])
    p=np.array([.1,.8,.2,.9])
    m=classification(y,p,threshold(y,p))
    assert m['auc']==m['ap']==m['f1']==1 and np.isclose(m['brier'],.025)
    with pytest.raises(AssertionError):
        classification(y,p+1,.5)


def test_reg():
    y=np.array([2.,4.])
    m=regression(y,y+1,y-2,np.zeros(2))
    assert m['mae']==m['rmse']==1 and m['r2_persist']==.75 and m['direction']==1


def test_repeat(dev,tmp_path):
    a=dev[dev.both_down.notna()].iloc[:5000]
    def fresh():
        return pipeline('boost',True).fit(a[SMALL],a.both_down)
    m=fresh()
    joblib.dump(m,tmp_path/'sample')
    p=m.predict_proba(a[SMALL])
    for model in [fresh(),joblib.load(tmp_path/'sample')]:
        np.testing.assert_allclose(p,model.predict_proba(a[SMALL]))


def test_frozen():
    models=json.loads((T/'model_selection.json').read_text())['models']
    assert set(models)==set(CLS+list(REG))
    for k,m in models.items():
        assert hashlib.sha256((OUT/m['path']).read_bytes()).hexdigest()==m['sha256']
        assert m['last_label']<'2023-01-01'
        if k in CLS:
            a=pd.read_pickle(ART/f'{k}.pkl')
            assert a[m['selected']].between(0,1).all()
