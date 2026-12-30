import pandas as pd
import numpy as np
import pytest
from .data import read,build,shift
from .fit import panel,CL,COV
from .run import T


@pytest.fixture(scope='module')
def x():
    return read()


def test_boundary(x):
    assert x.date.max()==pd.Timestamp('2024-12-31')
    assert x.date.min()==pd.Timestamp('2015-03-31')
    assert not x.duplicated(['cert','date']).any()


def test_gap():
    v=pd.DataFrame(dict(cert=[1,1,1],date=pd.to_datetime(['2020-03-31','2020-09-30','2020-12-31']),y=[1,2,3]))
    assert np.isnan(shift(v,1).y.iloc[1])
    assert np.isnan(shift(v,-1).y.iloc[0])
    assert shift(v,-1).y.iloc[1]==3


@pytest.mark.parametrize('h',[1,2,4,5])
def test_sample(h,x):
    a,c=build(x,h)
    assert a.index.is_unique and a.index.is_monotonic_increasing
    assert a.groupby(level=0).size().min()>1
    assert len(a)+sum(v for k,v in c.items() if k!='complete_banks')==len(x)
    u=x.set_index(['cert','date'])
    assert u.loc[a.index,'eligible'].all()
    if h in (2,4):
        idx=pd.MultiIndex.from_arrays([a.index.get_level_values(0),a.index.get_level_values(1)+pd.offsets.QuarterEnd()])
        assert idx.get_level_values(1).max()<=pd.Timestamp('2024-12-31')
        np.testing.assert_allclose(a.y,u.loc[idx,'A' if h==2 else 'R'])
    if h!=4:
        np.testing.assert_allclose(a.focus,a.shock*a[{1:'D',2:'L',5:'K'}[h]])


def synthetic():
    r=np.random.default_rng(42)
    idx=pd.MultiIndex.from_product([range(90),pd.date_range('2016-03-31',periods=24,freq='QE')])
    a=pd.DataFrame(index=idx)
    a['focus']=r.normal(size=len(a))
    a['y']=2*a.focus+r.normal(size=90).repeat(24)+np.tile(r.normal(size=24),90)+r.normal(scale=.02,size=len(a))
    a['weight']=1
    return a


def test_known():
    a=synthetic()
    b=panel(a)[0]
    assert abs(b['beta']-2)<.003
    assert b['beta']==panel(a)[0]['beta']
    assert CL['cluster_entity'] and CL['cluster_time'] and CL['group_debias']
    assert COV['DK4']['bandwidth']==4 and b['df']==23


def test_rank():
    a=synthetic()
    with pytest.raises(ValueError,match='rank'):
        panel(a.assign(duplicate=a.focus))


def test_absorbed():
    from linearmodels.panel.utility import AbsorbingEffectError
    with pytest.raises(AbsorbingEffectError):
        panel(synthetic().assign(common=np.tile(np.arange(24),90)))


def test_exports():
    a=pd.read_csv(T/'main.csv')
    b=pd.read_csv(T/'diagnostics.csv')
    np.testing.assert_allclose(a.beta,b.independent,atol=1e-10)
    np.testing.assert_allclose(a.beta,pd.read_csv(T/'controls.csv').query("term=='focus'").beta)
    assert a.loc[a.H==5,['p','se','holm']].isna().all().all()
    assert a.holm.dropna().ge(a.p.dropna()).all()
