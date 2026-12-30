"""Reconcile export against existing Streamlit calculations from frontend/."""
import sys
import json
from pathlib import Path
import math
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dashboard import data as db

def load(key):
    return json.loads(Path(f'public/data/{key}.json').read_text())

a=pd.read_csv('../hosted/fdic.csv.gz',parse_dates=['report_date'])
data=load('overview')
for p,group in enumerate(db.POP.values()):
    sample=a if group is None else a[a.population==group]
    summary=db.sector(sample)
    for row in data['sector']:
        if row['p']!=p:
            continue
        t=row['t']
        ref=summary.loc[data['dates'][t]]
        assert row['count']==ref.institutions
        assert math.isclose(row['assets']/1e9,ref.trillions)
        assert math.isclose(row['share'],ref.top10)
        for k,value in zip(db.RATIOS,row['ratios']):
            assert (pd.isna(ref[k]) and value is None) or math.isclose(value,ref[k])
    print(p,len(summary),'sector quarters matched')
    if p<2:
        for cert in [628,27389]:
            bank,peers=db.peers(sample,cert)
            exported=load(f'banks-{cert%128}')[str(cert)]
            for date,values in peers.iterrows():
                entry=exported[str(data['dates'].index(str(date.date())))]
                for v,w in zip(entry['all' if p else 'own'],values):
                    assert (pd.isna(w) and v is None) or math.isclose(v,w)
            print(cert,len(peers),'peer quarters matched')
row=next(r for r in data['capacity'] if r['period']=='reserved' and r['model']=='boost_compact' and float(r['k'])==.1)
assert (int(row['reviews']),float(row['hits']),int(row['unknown']),round(float(row['lift']),2))==(2614,268,151,3.25)
print('Reserved queue matched')
