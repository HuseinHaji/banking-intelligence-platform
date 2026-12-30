"""Rebuild descriptive exhibits without opening future outcomes."""
import os
from pathlib import Path
from tempfile import TemporaryFile
import numpy as np
import pandas as pd
import psycopg2

ROOT = Path(__file__).parent
T = ROOT / 'tables'
F = ROOT / 'figures'
MAC = 'funds unemployment inflation_pct gdp_qoq_pct spread'.split()
R = 'roa_pct roe_pct reported_nim_pct noncurrent_pct efficiency_pct net_loans_deposits_pct equity_to_assets_pct cet1_pct chargeoff_pct'.split()
D = 'report_date'


def extract(relation='panel'):
    if relation not in ('panel', 'features'):
        raise ValueError(relation)
    with TemporaryFile() as tmp, psycopg2.connect(
        host=os.environ['DB_HOST'], port=os.environ['DB_PORT'],
        user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD'],
        dbname=os.environ['POSTGRES_DB']
    ) as conn:
        conn.set_session(readonly=True)
        with conn.cursor() as c:
            c.copy_expert(f'COPY (select * from research_61.{relation} order by cert,report_date) TO STDOUT CSV HEADER', tmp)
        tmp.seek(0)
        x = pd.read_csv(tmp, parse_dates=[D], true_values=['t'], false_values=['f'], low_memory=False)
    return x


def save(x, name):
    x.to_csv(T / (name+'.csv'), float_format='%.9g')


def samples(x):
    g = x.groupby('cert')
    n = x[D].nunique()
    spell = g.quarter_id.diff().ne(1).cumsum()
    length = x.groupby(spell).cert.transform('size')
    return pd.DataFrame(dict(A=True, B=x.eligible,
        C=g.eligible.transform('sum').eq(n), D=length.ge(8)), index=x.index)


def summary(x):
    a = x.describe(percentiles=[.01,.05,.25,.5,.75,.95,.99]).T
    return a.assign(missing=x.isna().sum(), missing_pct=x.isna().mean()*100,
                    iqr=a['75%']-a['25%'], skew=x.skew(), excess=x.kurt())


def profile(x):
    s = samples(x)
    save(pd.DataFrame({k:[v.sum(),x.loc[v,'cert'].nunique()] for k,v in s.items()},
                      index=['rows','banks']).T,'samples')
    g = x.groupby('cert')
    b = g.quarter_id.agg(['min','max','size'])
    b['gaps'] = b['max']-b['min']+1-b['size']
    b['longest'] = x.groupby(['cert',g.quarter_id.diff().ne(1).cumsum()]).size().groupby(level=0).max()
    save(b,'spells')
    save(b.groupby('size').size(),'lengths')
    a = x.assign(first=g.cumcount()==0,last=g.cumcount(ascending=False)==0,
        switches=g.quarter_id.diff().eq(1)&x.bank_class.ne(g.bank_class.shift()),
        pop_change=g.quarter_id.diff().eq(1)&x.population.ne(g.population.shift()),
        jumps=x.total_assets_qoq_pct.abs().ge(50), unmatched=~x.directory_match,
        negative=x.total_equity.lt(0), excess=x.total_deposits.gt(x.total_assets))
    save(a.groupby(D).agg(banks=('cert','size'),**{k:(k,'sum') for k in
         'first last switches pop_change jumps unmatched negative excess'.split()}),'population')
    save(a.loc[a.negative|a.excess,['cert',D,'population','total_equity','total_deposits','total_assets']],'exceptions')
    save(x.isna().groupby(x[D]).mean()*100,'missing')
    save(x.isna().groupby(x[D].dt.year).mean()*100,'annual_missing')
    save(x.groupby(['split','population']).size(),'splits')


def statistics(x):
    cols = x.select_dtypes('number').columns.difference(['quarter_id','cert','run_id',*MAC,'cpi','funds_change_bp','inverted'])
    v = x[cols]
    m = x.drop_duplicates(D).set_index(D).sort_index()[MAC+['cpi','funds_change_bp','inverted']]
    save(pd.concat([summary(v),summary(m)]),'summary')
    periods = pd.cut(x[D].dt.year,[2014,2019,2021,2024],labels=['pre2020','2020-21','2022-24'])
    for name,key in dict(year=x[D].dt.year,size=x.asset_band,by_population=x.population,era=periods).items():
        save(pd.concat({k:summary(z) for k,z in v.groupby(key,observed=True)}),name)
        if name in ['year','era']:
            save(pd.concat({k:summary(m.loc[x.loc[z.index,D].unique()]) for k,z in v.groupby(key,observed=True)}),'macro_'+name)
    low,high = v.quantile(.01),v.quantile(.99)
    w = v.clip(low,high,axis=1)
    mad = (v-v.median()).abs().median()
    iqr = v.quantile(.75)-v.quantile(.25)
    save(pd.DataFrame(dict(low=low,high=high,mad=mad,
        iqr_flags=((v<v.quantile(.25)-1.5*iqr)|(v>v.quantile(.75)+1.5*iqr)).sum(),
        tail_flags=(v.ne(w)&v.notna()).sum(),
        mad_flags=(((v-v.median()).abs()*.67449/mad.replace(0,np.nan))>3.5).sum().where(mad.gt(0)))),'tails')
    save(summary(w),'winsor')
    w[R].add_suffix('_win').join(x[['cert',D]]).to_csv(ROOT/'outputs/sensitivity.csv.gz',index=False)
    return m


def sector(x,m):
    g = x.groupby(D)
    a = g.total_assets.sum()
    z = g[R].median().join(m)
    z['trillions'] = a/1e9
    z['top10'] = 100*g.total_assets.apply(lambda t:t.nlargest(10).sum())/a
    z['nominal'] = 100*a.pct_change(4,fill_method=None)
    z['real'] = 100*(a/z.cpi).pct_change(4,fill_method=None)
    z['mean_roa'] = g.roa_pct.mean()
    z['weighted_roa'] = (x.roa_pct*x.total_assets).groupby(x[D]).sum()/x.total_assets.where(x.roa_pct.notna()).groupby(x[D]).sum()
    valid = x.noncurrent_pct.notna()
    z['aggregate_npl'] = 100*g_sum(x,valid,'noncurrent_loans')/g_sum(x,valid,'gross_adjusted')
    save(z,'sector')
    save(x.groupby('asset_band')[R].median(),'bands')
    return z


def g_sum(x,valid,c):
    return x[c].where(valid).groupby(x[D]).sum(min_count=1)


def diagnostics(x,z):
    v = x[R]
    for name,y in [('financial',v),('quarter',z[R+MAC])]:
        for method in ['pearson','spearman']:
            save(y.corr(method=method),name+'_'+method)
        save(y.notna().astype(int).T.dot(y.notna().astype(int)),name+'_counts')
    a = z[MAC].dropna()
    save(pd.Series(np.diag(np.linalg.inv(a.corr())),index=MAC,name='VIF'),'vif')
    g = v.groupby(x.cert)
    prev = g.shift().where(x.groupby('cert').quarter_id.diff().eq(1),axis=0)
    save(pd.DataFrame(dict(within=(v-g.transform('mean')).std(),between=g.mean().std(),
        time=z[R].std(),serial=v.corrwith(prev))),'variation')
    # Average pair correlation via sums of standardized complete histories.
    res = {}
    for c in R:
        p = x.pivot(index=D,columns='cert',values=c).dropna(axis=1)
        p = p.loc[:,p.std()>0]
        n = len(p.columns)
        u = (p-p.mean())/p.std()
        res[c] = [n,((u.sum(axis=1)**2).sum()/(len(p)-1)-n)/(n*(n-1))]
    save(pd.DataFrame(res,index=['banks','mean_pair_corr']).T,'dependence')


if __name__ == '__main__':
    from research.plots import draw
    for folder in [T,F,ROOT/'outputs']:
        folder.mkdir(exist_ok=True)
    from research.design import folds
    save(pd.DataFrame(folds()),"folds")
    full = extract()
    profile(full)
    dev = full.loc[full.split!='test'].copy()
    sector_data = sector(dev,statistics(dev))
    diagnostics(dev,sector_data)
    draw(dev,sector_data)
