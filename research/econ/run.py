from pathlib import Path
import pandas as pd
from statsmodels.stats.multitest import multipletests
from .data import read,aggregate,build
from .fit import panel,series,COV,record

T=Path(__file__).parent/'tables'


def run():
    x=read()
    rows,flow,params=[],[],[]
    for h in [1,2,3,4,5]:
        def add(tag,pair):
            row,f=pair
            rows.append(dict(H=h,variant=tag,**row))
            print(h,tag,row['beta'],row['se'],flush=True)
            if tag=='primary':
                for term,b in f.params.items():
                    se=(f.bse if h==3 else f.std_errors)[term]
                    params.append(dict(H=h,term=term,**record(b,se,row['df'])))
        if h==3:
            z=aggregate(x)
            z.to_csv(T/'aggregate.csv')
            for tag in ['primary','extra lag','trend','difference','no pandemic','ordinary','HC3']:
                add(tag,series(z,tag))
        else:
            a,c=build(x,h)
            flow.append(dict(H=h,**c))
            for cov in COV:
                add('primary' if cov=='two-way' else 'SE '+cov,panel(a,cov=cov))
            for m in ['pooled','bank','quarter','FD']+(['RE','CRE'] if h==4 else []):
                add(m,panel(a,m,cov='bank' if m=='CRE' else 'two-way'))
            add('asset weighted',panel(a,weighted=True))
            for tag in ['balanced','winsor','extra lag','small','large','no jumps','no pandemic']+(
                    ['local ROA'] if h==4 else ['baseline'])+(['tightening'] if h==1 else []):
                add(tag,panel(build(x,h,tag)[0]))
        pd.DataFrame(rows).to_csv(T/'models.csv',index=False)
        pd.DataFrame(flow).to_csv(T/'flow.csv',index=False)
    pd.DataFrame(params).to_csv(T/'parameters.csv',index=False)
    main=pd.DataFrame(rows).query("variant=='primary'").copy()
    main['holm']=multipletests(main.p.fillna(1),method='holm')[1]
    main.loc[main.p.isna(),'holm']=float('nan')
    main.to_csv(T/'primary.csv',index=False)

if __name__=='__main__':
    run()
