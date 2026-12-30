"""Build the static site inputs from the published release. Python 3.11, stdlib."""
import csv, gzip, json
from pathlib import Path
from statistics import median
from collections import defaultdict
from bisect import bisect_left

root = Path(__file__).resolve().parents[1]
out = root / 'frontend/public/data'
out.mkdir(parents=True, exist_ok=True)

def write(name, data):
    (out / (str(name)+'.json')).write_text(json.dumps(data, separators=(',', ':'), allow_nan=False))

def middle(seq, exclude=None):
    if exclude is None:
        return median(seq) if seq else None
    if len(seq)<2:
        return None
    i = bisect_left(seq, exclude)
    def at(j):
        return seq[j+(j>=i)]
    return (at((len(seq)-2)//2)+at((len(seq)-1)//2))/2

quarters = defaultdict(list)
names = {}
with gzip.open(root/'hosted/fdic.csv.gz','rt') as f:
    rows = csv.reader(f)
    fields = next(rows)
    assert fields[6:] == 'total_assets total_deposits net_loans total_equity roa_pct roe_pct reported_nim_pct noncurrent_pct net_loans_deposits_pct cet1_pct'.split()
    for date,cert,pop,band,name,match,*values in rows:
        names[int(cert)] = name or 'Name unavailable'
        quarters[date].append([int(cert),pop,int(band[0]),*[float(x) if x else None for x in values]])

assert len(names)==6600 and len(quarters)==47 and sum(map(len,quarters.values()))==244615
write('names',names)
sector = []
shards = [defaultdict(dict) for _ in range(128)]
dates = sorted(quarters)
for t,date in enumerate(dates):
    rows = quarters[date]
    assert len({r[0] for r in rows})==len(rows)
    for p,pop in enumerate(['insured_candidate','all','uninsured','foreign_branch']):
        group = [r for r in rows if p==1 or r[1]==pop]
        ranked = sorted((r for r in group if r[3] is not None),key=lambda r:(-r[3],r[0]))
        total = sum(r[3] for r in ranked) if ranked else None
        ratios = [sorted(r[j] for r in group if r[j]!=None) for j in range(7,13)]
        bands = [[r for r in group if r[2]==b] for b in range(1,5)]
        sector.append(dict(t=t,p=p,count=len(group),assets=total,
            share=100*sum(r[3] for r in ranked[:10])/total if total else None,
            bands=list(map(len,bands)),ratios=list(map(middle,ratios)),known=list(map(len,ratios))))
        write(f'city-{p}-{t}',[[r[0],r[3]] for r in ranked[:225]])
        for band in bands:
            peers = [sorted(r[j] for r in band if r[j]!=None) for j in range(7,13)]
            for cert,_,b,*v in band:
                history=shards[cert%128][cert]
                entry=history.setdefault(t,dict(v=v,b=b))
                entry['all' if p==1 else 'own']=[middle(x,y) for x,y in zip(peers,v[4:])]
                if p!=1:
                    entry['p']=p
for i,banks in enumerate(shards):
    write('banks-'+str(i),banks)

def recorded(file):
    with open(root/f'docs/phase64/{file}.csv') as f:
        return list(csv.DictReader(f))

model=[r for r in recorded('metrics') if r['target']=='both_down' and r['group']=='all' and r['model']=='boost_compact']
assert len(model)==2
write('overview',dict(dates=dates,sector=sector,models=model,capacity=recorded('capacity')))
print('Export verified',len(names),len(dates),sector[-4])
