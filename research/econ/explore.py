"""Exploratory follow-up on sensitivity to denominator and shock support."""
import pandas as pd
from .run import T
from .fit import panel
from .data import read,build,shift


def extras():
    x=read()
    a,_=build(x,5)
    prior=shift(x,1)
    loans=x.assets*x.L/100
    prev=prior.assets*prior.L/100
    print(pd.DataFrame(dict(cert=x.cert,date=x.date,prior=prev,current=loans,growth=x.G))[x.eligible].nlargest(3,'growth'))
    z=a.copy()
    alt=200*(loans-prev)/(loans+prev)
    z['y']=alt.where((loans>=0)&(prev>0)).set_axis(pd.MultiIndex.from_frame(x[['cert','date']])).reindex(z.index)
    results=[]
    for tag,v in [('symmetric growth',z.dropna()),('omit largest jump',a.drop(a.y.idxmax()))]:
        results.append(dict(H=5,variant=tag,**panel(v)[0]))
    for d in a.loc[a.shock==1].index.get_level_values(1).unique():
        results.append(dict(H=5,variant='omit '+str(d.date()),**panel(a.drop(d,level=1))[0]))
    pd.DataFrame(results).to_csv(T/'followup.csv',index=False)
    m=x[x.eligible]
    print('H3 eligible, missing, available banks, first quarter rows and used banks',
          len(m),m.M.isna().sum(),m[m.M.notna()].cert.nunique(),m[m.date==m.date.min()].M.count(),
          m[m.date.gt(m.date.min()) & m.M.notna()].cert.nunique())

if __name__=='__main__':
    extras()
