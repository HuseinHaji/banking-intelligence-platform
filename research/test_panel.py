"""Read-only checks on the isolated dbt build."""
import numpy as np
import pandas as pd
import pytest
from research.analysis import extract, samples, D, MAC


@pytest.fixture(scope='module')
def panel():
    return extract('features')


def test_grain(panel):
    assert not panel.duplicated(['cert',D]).any()
    assert panel[D].dt.is_quarter_end.all()
    dates = panel[D].drop_duplicates().sort_values()
    assert list(dates)==list(pd.date_range(dates.min(),dates.max(),freq='QE'))


def test_samples(panel):
    s = samples(panel)
    assert s.A.all() and s.B.equals(panel.population.eq('insured_candidate'))
    assert (s.B | ~s.C).all()
    assert panel[s.C].groupby('cert').size().eq(panel[D].nunique()).all()
    assert s.D.equals(panel.groupby(['cert','spell']).cert.transform('size').ge(8))


def test_calendar(panel):
    gap = panel.groupby('cert').quarter_id.diff().ne(1)
    assert gap.equals(panel.consecutive_n.eq(1))
    assert panel.loc[gap,'lag_roa_pct'].isna().all()
    assert panel.loc[panel.consecutive_n<4,'mean4_roa_pct'].isna().all()


def test_windows(panel):
    g = panel.groupby(['cert','spell']).roa_pct
    for name,y in [('lag_roa_pct',g.shift()),('mean4_roa_pct',g.rolling(4).mean().to_numpy()),
                   ('sd4_roa',g.rolling(4).std().to_numpy())]:
        np.testing.assert_allclose(panel[name],y,atol=1e-5,equal_nan=True)


@pytest.mark.parametrize('var',['total_assets','total_deposits','net_loans'])
def test_growth(panel,var):
    for k,suffix in [(1,'qoq'),(4,'yoy')]:
        p = panel.groupby(['cert','spell'])[var].shift(k)
        expected = 100*(panel[var]-p)/p.where(p>0)
        np.testing.assert_allclose(panel[f'{var}_{suffix}_pct'],expected,atol=1e-5,equal_nan=True)


def test_timing(panel):
    assert panel.split.eq('test').equals(panel[D].dt.year.ge(2025))
    assert not any(c.startswith('next_') for c in panel)
    assert panel.groupby(D)[MAC].nunique(dropna=False).max().max()==1
    assert panel.loc[panel[D]=='2025-12-31',['unemployment','inflation_pct']].isna().all().all()
    np.testing.assert_allclose(panel.log_assets,np.log(panel.total_assets))


def test_design():
    from research.design import folds
    for fold in folds():
        assert fold['last_train_label'] < fold['validation_origin']
        assert fold['validation_label'] < '2025Q1'
