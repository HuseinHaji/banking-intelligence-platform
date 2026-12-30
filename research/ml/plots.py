import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .report import table
from .core import ROOT

F=ROOT/'figures'


def run():
    F.mkdir(exist_ok=True)
    colors=['#00685d','#ac5023','#275786']
    def finish(name,title):
        fig=plt.gcf()
        fig.suptitle(title,weight='bold',color='#123958',fontsize=15)
        fig.text(.07,.025,'FDIC / FRED • Historical insured candidates • 2023 Q1 to 2024 Q3 origins',fontsize=9)
        fig.tight_layout(rect=(0,.06,1,.95))
        for ext in ['png','pdf']:
            fig.savefig(F/(name+'.'+ext),dpi=250)
        plt.close(fig)
    fig,ax=plt.subplots(1,2,figsize=(11,4.7))
    for k,color in zip(['boost_compact','logit_compact','rule_compact'],colors):
        a=table('pr').query("model==@k and target=='both_down'")
        ax[0].plot(a.recall,a.precision,label=k.split('_')[0],color=color)
    ax[0].axhline(.032043,color='gray',ls='--')
    ax[0].set(xlabel='Recall',ylabel='Precision',ylim=(0,.35))
    for label,color in zip(['raw','sigmoid','isotonic'],colors):
        k='boost_compact'+('' if label=='raw' else '_'+label)
        a=table('calibration').query("model==@k and target=='both_down'")
        ax[1].plot(a.forecast,a.observed,'o-',label=label,color=color)
    ax[1].axline((0,0),slope=1,ls='--',color='gray')
    ax[1].set(xlabel='Mean predicted probability',ylabel='Observed event share')
    for axis in ax:
        axis.legend(frameon=False)
    finish('calibration','Joint deterioration  /  precision–recall and calibration')
    fig,ax=plt.subplots(1,2,figsize=(11,4.7))
    for k,color in zip(['boost_compact','logit_compact','rule_compact'],colors):
        a=table('business').query("model==@k and target=='both_down'")
        ax[0].plot(100*a.k,100*a.recall,'o-',label=k.split('_')[0],color=color)
        z=table('capacity').query("model==@k and target=='both_down' and k==.1")
        ax[1].plot(z.date.str[:7],100*z.precision,'o-',color=color)
    ax[0].plot([0,20],[0,20],ls='--',color='gray')
    ax[0].set(xlabel='Quarterly review capacity (%)',ylabel='Observed events captured (%)')
    ax[0].legend(frameon=False)
    ax[1].set(ylabel='Precision among known outcomes (%)',xlabel='Forecast quarter end')
    ax[1].tick_params(axis='x',rotation=40)
    finish('monitoring','Cumulative gains and quarterly precision at 10% capacity')
    fig,ax=plt.subplots(figsize=(9,5))
    a=table('feature_importance').sort_values('mean')
    ax.barh(a.feature,a['mean'],xerr=a['std'],color=colors[0])
    ax.set_xlabel('Mean quarterly AP decrease ± one quarter-to-quarter SD')
    finish('importance','Compact booster  /  within-quarter permutation')
    fig,ax=plt.subplots(figsize=(10,5))
    g=table('regression').query("group=='overall'").pivot(index='model',columns='target',values='mae')
    g.div(g.loc['persist_compact']).plot.barh(ax=ax,color=colors)
    ax.axvline(1,ls='--',color='black')
    ax.set_xlabel('MAE divided by persistence MAE  /  lower is better')
    finish('regression','Forecast errors relative to carrying the current value forward')

if __name__=='__main__':
    run()
