import json
import numpy as np
import pandas as pd
import pytest
from .freeze import ROOT,OUT,VERSION,SPLITS,query,digest,FIELDS
from .robust import T,growth
from research.econ.data import shift

m=json.loads((ROOT/'manifest.json').read_text())
dest=OUT/VERSION


def test_growth():
    g=growth(pd.Series([200.,1.,0.,12.]),pd.Series([100.,0.,1.,.1]),pd.Series([500.]*4))
    np.testing.assert_allclose([v[0] for v in g.values()],[100,100*np.log(2),200/3,20,100])
    assert np.isnan(g['log'][2]) and np.isnan(g['floor'][3])
    assert np.isnan(g['conventional'][1]) and g['symmetric'][2]==-200


def test_covariance():
    a=pd.read_csv(T/'covariance.csv').set_index('group')
    v=a.variance
    assert np.isclose(v.bank+v.quarter-v.intersection,-.47797628690586874)
    assert a.loc['two-way','eigen_0']<0 and v.uncorrected<0


def test_gap():
    d=pd.DataFrame(dict(cert=[2,2],date=pd.to_datetime(['2020-03-31','2020-09-30']),v=[1,2]))
    assert shift(d,-1).v.isna().all() and shift(d,1).v.isna().all()


def test_protection():
    with pytest.raises(ValueError):
        query('test',True)
    assert not (dest/'test_labels.csv.gz').exists()
    assert set(m['features'])==set(FIELDS+['missing_'+k for k in FIELDS])
    assert not any(w in k for k in m['features'] for w in ['exit','lead','next','directory','future','outcome'])
    assert all(v.get('availability') for v in m['features'].values())


@pytest.mark.parametrize('split',['train','validation'])
def test_alignment(split):
    f=pd.read_csv(dest/f'{split}_features.csv.gz',usecols=['cert','report_date','roa_pct','noncurrent_pct','reported_nim_pct','missing_roa_pct'])
    y=pd.read_csv(dest/f'{split}_labels.csv.gz')
    assert f[['cert','report_date']].equals(y[['cert','report_date']])
    assert f.missing_roa_pct.eq('t').equals(f.roa_pct.isna())
    ids=pd.MultiIndex.from_arrays([f.cert,(pd.to_datetime(f.report_date)+pd.offsets.QuarterEnd()).dt.strftime('%Y-%m-%d')])
    nxt=f.set_index(['cert','report_date']).reindex(ids)
    np.testing.assert_allclose(y[['next_roa','next_noncurrent','next_nim']],nxt[['roa_pct','noncurrent_pct','reported_nim_pct']],equal_nan=True)
    assert y.outcome_date.dropna().max()<=SPLITS[split][1]
    assert y.loc[y.report_date.eq(SPLITS[split][1]),'both_down'].isna().all()


def test_integrity():
    assert digest(ROOT.parent/'econ/tables/primary.csv')=='496dfadb3d8719bd24bfadb5a35727ffb85f748b226ec0c1371c988bbfa6e429'
    for k,v in m['files'].items():
        assert digest(dest/k)==v['sha256']
    a=pd.read_csv(T/'matrix.csv')
    b=a.pivot_table(index='H',columns='variant',values='beta')
    np.testing.assert_allclose(b.primary.drop(3),b.independent.drop(3),atol=1e-10)
    assert a[a.variant=='omit date'].groupby('H').size().tolist()==[39,38,39,39,38]
