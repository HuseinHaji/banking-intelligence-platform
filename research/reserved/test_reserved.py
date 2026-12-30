from .run import *


def test_calendar():
    x=pd.DataFrame({'cert':[1,1,1,2],'report_date':pd.to_datetime(['2025-03-31','2025-06-30','2025-12-31','2025-06-30']),
        'roa_pct':['1.15','0.90','0','0'],'reported_nim_pct':[1,2,3,4],'noncurrent_pct':['0.10','0.35','1','1']})
    z=reconstruct(x)
    assert z.both_down.iloc[0]==1 and z.next_nim.iloc[0]==2
    assert z.both_down.iloc[1:].isna().all()
    x.loc[1,'roa_pct']=None
    assert pd.isna(reconstruct(x).both_down.iloc[0])


def test_historical_reconstruction():
    x=pd.read_csv(DATA/'validation_features.csv.gz',dtype={c:str for c in REG.values()},parse_dates=['report_date'])
    z=reconstruct(x)
    ref=pd.read_csv(DATA/'validation_labels.csv.gz',parse_dates=['report_date','outcome_date'])
    for k in CLS:
        np.testing.assert_allclose(z[k],ref[k].map({'t':1.,'f':0.}),equal_nan=True)
    for k in REG:
        np.testing.assert_allclose(pd.to_numeric(z[k]),ref[k],equal_nan=True)
    assert z.outcome_date.equals(ref.outcome_date)


def test_results():
    q=pd.read_csv(D/'queue.csv')
    assert (q.hits+q.false_alerts+q.unknown==q.reviews).all()
    assert (q.missed+q.hits==q.events).all()
    assert q.query("period=='reserved'").date.nunique()==6
    m=pd.read_csv(D/'coverage.csv')
    assert (m.eligible==m.known+m.unknown).all()
    assert (m.usable<=m.known).all()
    old=pd.read_csv(T/'business.csv').query("target=='both_down'")
    v=pd.read_csv(D/'capacity.csv').query("period=='validation'").merge(old,on=['model','k'])
    assert len(v)==16
    for k in ['hits','unknown','reviews','lift']:
        np.testing.assert_allclose(v[k+'_x'],v[k+'_y'])
