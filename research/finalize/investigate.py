"""Public-source verification and separate expense and income measurements."""
import json
from urllib.request import urlopen
from urllib.parse import urlencode
import pandas as pd
import psycopg2
from .robust import T,read,build,fit


def official():
    for endpoint,fields,extra in [
        ('financials','CERT,NAME,REPDTE,ASSET,LNLSNET,FREPO',' AND REPDTE:[20170331 TO 20171231]'),
        ('history','CERT,INSTNAME,EFFYEAR,CHANGECODE','')]:
        url='https://api.fdic.gov/banks/'+endpoint+'?'+urlencode(dict(filters='CERT:27389'+extra,fields=fields,limit=100))
        with urlopen(url,timeout=40) as r:
            data=json.load(r)
        rows=[{k:d['data'].get(k) for k in fields.split(',')} for d in data['data']]
        assert len(rows)==data['meta']['total']
        pd.DataFrame(rows).assign(source=url).to_csv(T/(endpoint+'.csv'),index=False)


def register():
    with psycopg2.connect('') as db:
        db.set_session(readonly=True)
        with db.cursor() as c:
            c.execute("""select cert,report_date,net_loans,efficiency_expense,efficiency_income,
            total_assets,ingestion_run_id from p5_finance.mart_bank_kpis
            where report_date between '2015-01-01' and '2024-12-31'
            order by cert,report_date""")
            z=pd.DataFrame(c.fetchall(),columns='cert date loans expense income assets revision'.split())
    z.date=pd.to_datetime(z.date)
    z=z.set_index(['cert','date'])
    x=read()
    assert z.index.equals(x.set_index(['cert','date']).index)
    z=z.astype({k:float for k in ['loans','expense','income','assets']})
    prev=z.groupby(level=0).shift()
    d=pd.Series(z.index.get_level_values(1).to_period('Q').asi8,index=z.index)
    prev=prev.where(d.groupby(level=0).diff().eq(1))
    records=[]
    for h,key in [(4,'expense'),(5,'loans')]:
        a,_=build(x,h)
        _,score=fit(a)
        ratio=(a.focus if h==4 else a.y)
        ids=ratio.abs().nlargest(5).index.union(score.abs().nlargest(5).index)
        for i in ids:
            row=z.loc[i]
            records.append(dict(cert=i[0],date=i[1],variable=key,amount=row[key],prior=prev.loc[i,key],
                denominator=row.income if h==4 else prev.loc[i,key],ratio=ratio[i],score=score[i],
                source='FDIC EEFFQ / IEFFQ' if h==4 else 'FDIC LNLSNET',
                revision=row.revision,status='FDIC offset verified, cause unknown' if i[0]==27389 and i[1]==pd.Timestamp('2017-09-30') else 'warehouse verified, cause open',
                interpretation=('small income base' if abs(row.income)<.001*row.assets else 'review expense mix') if h==4 else
                ('thin prior loans' if prev.loc[i,key]<.01*prev.loc[i,'assets'] else 'check portfolio shifts'),
                treatment='retain, compare separate asset-scaled flows' if h==4 else 'retain, compare symmetric and asset-scaled change'))
        if h==4:
            u=a.drop(columns='focus')
            for k in ['expense','income']:
                u[k]=100*z[k]/z.assets
            out=[]
            for k in ['expense','income']:
                out.append(dict(H=4,variant=k+' over assets jointly',**fit(u.rename(columns={k:'focus'}))[0]))
            pd.DataFrame(out).to_csv(T/'components.csv',index=False)
    pd.DataFrame(records).to_csv(T/'register.csv',index=False)

if __name__=='__main__':
    register()
    official()
