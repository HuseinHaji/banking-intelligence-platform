import os
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from dashboard import data as d


def test_results():
    m,c,q=d.results()
    x=c.query("model=='boost_compact' and period=='reserved' and k==.10").iloc[0]
    assert (x.hits,x.reviews,x.unknown,x.false_alerts,x.missed)==(268,2614,151,2195,591)
    assert x.precision==pytest.approx(268/2463)
    assert x.lift==pytest.approx((268/2463)/(859/25636))
    assert m.set_index('period').loc['reserved','eligible']==26118
    assert q.query("model=='boost_compact' and period=='reserved' and k==.10").hits.sum()==268


def test_warehouse():
    a=d.load()
    assert len(a)==244615 and a.cert.nunique()==6600
    assert a.report_date.nunique()==47
    b=d.subset(a,'Insured candidates',a.report_date.min(),a.report_date.max())
    s=d.sector(b)
    assert s.institutions.iloc[-1]==4205
    assert s.trillions.iloc[-1]==pytest.approx(26.64971788)
    assert s.roa_pct.iloc[-1]==pytest.approx(1.29)
    assert s.noncurrent_pct.iloc[-1]==pytest.approx(.47634892389894345)
    assert len(d.subset(a,'All reporters',a.report_date.min(),a.report_date.min()))==6496
    assert a.loc[a.report_date=='2025-12-31','inflation_pct'].isna().all()
    with pytest.raises(ValueError):
        d.check(pd.concat([a,a.head(1)]))
    with d.connection() as conn,conn.cursor() as c:
        c.execute('show transaction_read_only')
        assert c.fetchone()[0]=='on'


def test_medians():
    a=pd.DataFrame({'cert':list(range(12)),'asset_band':['A']*11+['B'],
        'report_date':pd.Timestamp('2020-03-31'),'total_assets':range(1,13),
        **{k:[float("nan")]*12 for k in d.RATIOS}})
    a['roa_pct']=[80,1,3]+[None]*8+[999]
    s=d.sector(a).iloc[0]
    assert s.roa_pct==41.5 and pd.isna(s.cet1_pct)
    assert s.top10==pytest.approx(100*75/78)
    assert d.peers(a,0)[1].roa_pct.iloc[0]==2


def test_offline(monkeypatch):
    monkeypatch.setenv('DB_PORT','1')
    app=AppTest.from_file('dashboard/app.py',default_timeout=30).run()
    assert app.error and not app.exception
    app.radio[0].set_value('Model evaluation').run()
    assert not app.exception and not app.error
    assert app.metric[0].value=='2,614'


def test_missing(monkeypatch,tmp_path):
    monkeypatch.setattr(d,'results',lambda: (_ for _ in ()).throw(FileNotFoundError()))
    monkeypatch.setenv('DB_PORT','1')
    app=AppTest.from_file('dashboard/app.py',default_timeout=30).run()
    app.radio[0].set_value('Model evaluation').run()
    assert app.warning and not app.exception


def test_snapshot(monkeypatch,tmp_path):
    path=tmp_path/'review.csv.gz'
    a=d.load()
    a.tail(100).to_csv(path,index=False)
    monkeypatch.setenv('BANK_DASHBOARD_SNAPSHOT',str(path))
    monkeypatch.setenv('DB_PORT','1')
    s=d.source()
    assert len(s)==100 and s.report_date.max()==a.report_date.max()


def test_pipeline_unavailable(monkeypatch):
    app=AppTest.from_file('dashboard/app.py',default_timeout=30).run()
    assert not app.exception and app.metric[0].value=='4,205'
    monkeypatch.setenv('DB_PORT','1')
    app.radio[0].set_value('Data quality').run()
    assert not app.exception and 'unavailable' in app.info[0].value
