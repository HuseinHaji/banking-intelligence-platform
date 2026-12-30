import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from research.analysis import F,T,R,D

NAMES = ['ROA','ROE','NIM','Noncurrent','Efficiency','Loans / deposits','Equity / assets','CET1','Charge-offs']
COLORS = ['#124973','#c25725','#008573','#774581']


def draw(x,z):
    sns.set_theme(style='whitegrid',palette=COLORS)
    def finish(name,title,full=False):
        fig = plt.gcf()
        fig.suptitle(title,fontsize=16,x=.05,ha='left',weight='bold',color='#103656')
        label = '2015 Q1 – 2026 Q3' if full else '2015 Q1 – 2024 Q4'
        fig.text(.05,.022,'FDIC BankFind  /  FRED  •  '+label+'  •  All reporting certificates',fontsize=9)
        fig.tight_layout(rect=(.02,.06,.99,.95))
        for ext in ['png','pdf']:
            fig.savefig(F/(name+'.'+ext),dpi=300)
        plt.close(fig)

    def lines(name,title,columns,ylabel):
        _,ax = plt.subplots(figsize=(9,4.6))
        z[list(columns)].rename(columns=columns).plot(ax=ax,linewidth=2.3)
        ax.set(xlabel='Quarter end',ylabel=ylabel)
        finish(name,title)

    for name,title,fields in [
        ('assets','Bank size on two scales',[('total_assets','Assets ($ billions)',1e6),('log_assets','ln(assets in $ thousands)',1)]),
        ('returns','Profitability and operating costs',[(R[i],NAMES[i]+' (%)',1) for i in [0,1,4]])]:
        _,axes = plt.subplots(1,len(fields),figsize=(11,4.8))
        for ax,(c,label,factor) in zip(axes,fields):
            y = x[c].dropna()/factor
            if name=='returns':
                y = y[y.between(*y.quantile([.01,.99]))]
                label+=' · central 98%'
            ax.hist(y,bins=55,color=COLORS[0])
            if c=='total_assets':
                ax.set_yscale('log')
            ax.set(xlabel=label,ylabel='Bank-quarters')
        finish(name,title)
    lines('margins','Median margin and loan quality',{'reported_nim_pct':'Net interest margin','noncurrent_pct':'Noncurrent loan share'},'Percent')
    lines('funding','Median funding intensity',{'net_loans_deposits_pct':'Net loans / deposits'},'Percent')
    lines('growth','Sector asset growth in current and constant dollars',{'nominal':'Nominal','real':'CPI adjusted'},'Year-over-year change (%)')
    lines('concentration','Asset share of the ten largest reporting certificates',{'top10':'Top ten'},'Share of total assets (%)')
    lines('weights','How weighting changes reported profitability',{'mean_roa':'Equal weight','weighted_roa':'Asset weight','roa_pct':'Median'},'Annualized ROA (%)')
    _,axes = plt.subplots(1,3,figsize=(12,4.8))
    for ax,(a,b,label,ylabel) in zip(axes,[
        ('funds','roa_pct','Federal funds (%)','Median ROA (%)'),
        ('unemployment','noncurrent_pct','Unemployment (%)','Median noncurrent (%)'),
        ('spread','roa_pct','10Y minus 2Y (pp)','Median ROA (%)')]):
        ax.scatter(z[a],z[b],color=COLORS[2])
        ax.set(xlabel=label,ylabel=ylabel)
    finish('macro','National conditions and bank medians  /  one point per quarter')
    _,ax = plt.subplots(figsize=(10,5))
    x.groupby('asset_band')[R[:4]].median().set_axis(NAMES[:4],axis=1).plot.bar(ax=ax,rot=0)
    ax.set(xlabel='Nominal assets ($ billions)',ylabel='Median (%)')
    finish('size','Financial performance by contemporaneous size')
    _,ax = plt.subplots(figsize=(10,9))
    miss = pd.read_csv(T/'annual_missing.csv',index_col=0)
    sns.heatmap(miss.loc[:,miss.max()>0].T,yticklabels=True,cmap='YlGnBu',cbar_kws={'label':'Missing (%)'},ax=ax)
    finish('missing','Annual reporting gaps by field',True)
    _,axes = plt.subplots(1,2,figsize=(14,6))
    for ax,m in zip(axes,['pearson','spearman']):
        mat = pd.read_csv(T/f'financial_{m}.csv',index_col=0)
        sns.heatmap(mat.set_axis(NAMES).set_axis(NAMES,axis=1),ax=ax,cmap='vlag',vmin=-1,vmax=1)
        ax.set_title(m.title())
    finish('correlation','Financial ratios  /  pairwise complete observations')
    _,ax = plt.subplots(figsize=(9,4.8))
    tails = pd.read_csv(T/'tails.csv',index_col=0).loc[R]
    tails[['iqr_flags','tail_flags','mad_flags']].set_axis(NAMES).plot.barh(ax=ax)
    ax.set_xlabel('Flagged bank-quarters')
    finish('tails','Alternative screens for extreme observations')
