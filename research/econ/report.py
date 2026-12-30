"""Generate exhibits from full-precision coefficient exports."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from .run import T

F=T.parent/'figures'
LABEL=['Funding × rates','Lending × unemployment','Lagged spread','Expense ratio','Capital × downturn']
BLUE='#104569'
TEAL='#007969'


def export(name,a):
    a.to_csv(T/(name+'.csv'),index=False)
    pretty=a.fillna('—').map(lambda v:f'{v:.5g}' if isinstance(v,float) else str(v))
    lines=[list(a.columns),['---']*len(a),*pretty.values.tolist()]
    note='Intervals are pointwise 95%. TW includes bank and quarter effects. HAC and DK use four lags. See report for units and selection.'
    (T/(name+'.md')).write_text('\n'.join('| '+' | '.join(row)+' |' for row in lines)+'\n\n'+note+'\n')
    (T/(name+'.tex')).write_text(pretty.to_latex(index=False,escape=True,longtable=len(a)>25)+'\n% '+note+'\n')


def finish(name,title):
    fig=plt.gcf()
    fig.suptitle(title,fontsize=15,weight='bold',color=BLUE)
    fig.text(.04,.015,'FDIC BankFind and FRED   /   Historical insured candidates   /   2015–24   /   Retrospective associations',fontsize=8)
    fig.tight_layout(rect=(0,.05,1,.95))
    for ext in ['png','pdf']:
        fig.savefig(F/(name+'.'+ext),dpi=300)
    plt.close(fig)


def render():
    m=pd.read_csv(T/'primary.csv').set_index('H')
    d=pd.read_csv(T/'diagnostics.csv').set_index('H')
    assert np.allclose(m.beta,d.independent,atol=1e-10,rtol=0)
    allfits=pd.concat([pd.read_csv(T/f'{k}.csv') for k in ('models','followup')],ignore_index=True)
    export('specifications',allfits[['H','variant','model','cov','N','beta','se','lo','hi','p','r2']])
    export('main',m.reset_index()[['H','model','cov','beta','se','lo','hi','p','holm','N','quarters','r2']])
    export('controls',pd.read_csv(T/'parameters.csv'))
    rows=[]
    for h,v in m.iterrows():
        for label,k in [('unit',1),('SD',d.sd[h]),('IQR',d.q75[h]-d.q25[h])]:
            rows.append(dict(H=h,contrast=label,scale=k,**{c:v[c]*k*100 for c in ['beta','se','lo','hi']}))
    effects=pd.DataFrame(rows)
    export('effects_bp',effects)
    fig,axes=plt.subplots(1,5,figsize=(14,4))
    for ax,(h,v) in zip(axes,m.iterrows()):
        if pd.isna(v.se):
            ax.text(.5,.8,'CI unavailable',ha='center',transform=ax.transAxes)
        ax.errorbar(0,v.beta,yerr=v.hi-v.beta,fmt='o',color=BLUE,capsize=6)
        ax.axhline(0,color='grey',lw=.8)
        ax.set(xticks=[],title=f'H{h}\n'+LABEL[h-1],ylabel='Slope (pp)')
        ax.ticklabel_format(axis='y',style='sci',scilimits=(-2,2))
    finish('coefficients','Planned slopes and 95% intervals  /  separate scales')
    _,axes=plt.subplots(1,3,figsize=(12,4))
    for ax,h in zip(axes,[1,2,5]):
        gap=np.linspace(0,d.q75[h]-d.q25[h],80)
        if pd.isna(m.se[h]):
            ax.text(.5,.8,'CI unavailable',ha='center',transform=ax.transAxes)
        ax.plot(gap,100*gap*m.beta[h],color=TEAL)
        ax.fill_between(gap,100*gap*m.lo[h],100*gap*m.hi[h],alpha=.15,color=TEAL)
        ax.axhline(0,color='grey',lw=.8)
        ax.set(title=LABEL[h-1],xlabel='Exposure above Q1 (pp)',ylabel='Differential response (bp)')
    finish('marginal','Relative to lower quartile  /  +1 pp shock or downturn  /  95% intervals')
    for name,subset,title in [
        ('size',allfits[allfits.variant.isin(['small','large'])],'Exposure slopes by asset group  /  95% intervals'),
        ('sensitivity',allfits[~allfits.variant.str.startswith('SE ')],'Specification sensitivity  /  95% intervals')]:
        fig,axes=plt.subplots(2,3,figsize=(15,10 if name=='sensitivity' else 6))
        for ax,h in zip(axes.flat,range(1,7)):
            g=subset[subset.H==h]
            if g.empty:
                ax.axis('off')
                continue
            ax.errorbar(g.beta,g.variant,xerr=g.hi-g.beta,fmt='o',color=BLUE,capsize=3)
            ax.axvline(0,color='grey',lw=.8)
            ax.set(title=LABEL[h-1],xlabel='Slope (pp)')
        finish(name,title)
    fig,axes=plt.subplots(2,3,figsize=(13,7))
    for h,ax in enumerate(axes.flat,1):
        if h==6:
            ax.axis('off')
            continue
        a=pd.read_csv(T/f'resid{h}.csv')
        ax.scatter(a.fit,a.residual,s=6,alpha=.4,color=BLUE)
        ax.set(title=LABEL[h-1],xlabel='Centered / absorbed fit',ylabel='Residual',yscale='symlog',xscale='symlog')
        ax.axhline(0,color='grey',lw=.8)
    finish('residuals','Residuals on symmetric log scales  /  up to 2,500 sampled rows per model')

if __name__=='__main__':
    render()
