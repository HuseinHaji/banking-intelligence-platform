"""Local Streamlit dashboard. Run from repository root with python -m streamlit."""
import pandas as pd
import os
import plotly.graph_objects as go
import streamlit as st
from dashboard import data as db

st.set_page_config(page_title='Banking Intelligence',page_icon='🏦',layout='wide')
st.markdown("""<style>
.block-container{padding-top:2.9rem;max-width:1450px}
[data-testid="stMetric"]{border:1px solid #879da65c;border-radius:12px;padding:14px}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;font-size:1.75rem}
.eyebrow{font:700 .76rem system-ui;letter-spacing:.14em;color:#078477;margin:14px 0 2px}
@media(max-width:650px){.block-container{padding:3.3rem 1rem 2rem}h1{font-size:1.8rem}}
</style>""",unsafe_allow_html=True)
colors=['#087e74','#3573b4','#b76119','#7655a4']
load=st.cache_data(ttl=600,max_entries=1,show_spinner='Reading reporting history…')(db.source)
status=st.cache_data(ttl=60,show_spinner=False)(db.status)


def quarter(t):
    return str(t.to_period('Q')).replace('Q',' Q')


def fmt(x,pattern='.2f',suffix='%',prefix=''):
    return '—' if pd.isna(x) else prefix+format(x,pattern)+suffix


def cards(items):
    for col,(label,value) in zip(st.columns(len(items)),items):
        col.metric(label,value)


def chart(title,frame,unit,kind='line',height=330):
    st.subheader(title)
    if frame.empty or frame.isna().all().all():
        st.info('No reported values for this selection.')
        return
    fig=go.Figure()
    for i,k in enumerate(frame):
        kw=dict(x=frame.index,y=frame[k],name=k,
            hovertemplate='%{x|%Y-%m-%d} · %{y:,.3f} '+unit+'<extra>'+k+'</extra>')
        if kind=='bar':
            fig.add_bar(**kw,marker_color=colors[i%4])
        else:
            fig.add_scatter(**kw,mode='lines+markers',connectgaps=False,
                line=dict(color=colors[i%4],width=2.6,dash='dot' if i==1 else 'solid'),marker_size=5)
    fig.update_layout(height=height,margin=dict(l=0,t=12,r=8,b=0),barmode='stack',
        legend=dict(orientation='h',y=-.25),hovermode='x unified',showlegend=len(frame.columns)>1,
        yaxis_title=unit,xaxis_title='Quarter end',xaxis_tickformat='%b %y')
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False,'responsive':True})


def table(frame):
    st.dataframe(frame,width='stretch',hide_index=True)


def overview(a,s):
    last=s.iloc[-1]
    st.markdown('**Quarter-end snapshot · '+quarter(s.index[-1])+'**')
    cards([('Reporting institutions',fmt(last.institutions,',.0f','')),('Assets · USD',fmt(last.trillions, suffix='T',prefix='$')),
           ('Median ROA',fmt(last.roa_pct)),('Median noncurrent',fmt(last.noncurrent_pct))])
    c,d=st.columns([3,2])
    with c:
        chart('Sector assets',s[['trillions']].rename(columns={'trillions':'Assets'}),'USD trillions')
    with d:
        chart('Top ten asset share',s[['top10']].rename(columns={'top10':'Share'}),'% of assets')
    c,d=st.columns(2)
    with c:
        band=a.groupby(['report_date','asset_band']).size().unstack()
        chart('Institutions by size',band,'Certificates','bar')
        st.caption('Nominal asset bands in USD billions. A certificate counts once per quarter.')
    with d:
        k=st.selectbox('Median financial indicator',db.RATIOS,format_func=db.RATIOS.get,index=2)
        chart(db.RATIOS[k],s[[k]].rename(columns=db.RATIOS),'%')
        st.caption('Equal-weight median of reporting institutions with a known value.')
    st.caption('Assets sum quarter-end balances. Concentration uses the ten largest certificates in the selected population each quarter. No holding-company consolidation.')


def explorer(a,calendar):
    directory=a.sort_values('report_date').drop_duplicates('cert',keep='last').sort_values(['report_date','bank_name','cert'],ascending=[False,True,True])
    names={r.cert:f"{r.cert} · {r.bank_name if pd.notna(r.bank_name) else 'Name unavailable'}" for r in directory.itertuples()}
    cert=st.selectbox('Search current directory name or FDIC certificate',names.keys(),format_func=names.get)
    bank,peer=db.peers(a,cert)
    last=bank.iloc[-1]
    st.caption(f"{quarter(bank.index.min())} – {quarter(bank.index.max())} · {len(bank)} of {len(calendar)} selected quarters · "+
        ('Directory matched' if last.directory_match else 'No directory match')+
        '. Names come from the latest loaded directory. Historical names and ownership may differ.')
    b=bank.reindex(calendar)
    cards([(v+' · $M',fmt(last[k]/1000,',.1f','')) for k,v in db.MONEY.items()])
    st.caption('Balances at last available report in selection. A blank date may indicate nonreporting or exclusion by the population filter.')
    chart('Balance sheet',b[list(db.MONEY)].rename(columns=db.MONEY)/1000,'USD millions')
    k=st.selectbox('Peer comparison',db.RATIOS,format_func=db.RATIOS.get)
    chart(db.RATIOS[k],pd.DataFrame({'Institution':b[k],'Peer median':peer[k].reindex(calendar)}),'%')
    st.caption('Peers are other reporting certificates in the same quarter, selected population and contemporary asset band. The peer median excludes unknown values.')
    st.subheader('Reporting history')
    st.caption('Money in USD thousands · ratios in % · blank cells are unknown.')
    table(b[['asset_band',*db.MONEY,*db.RATIOS]].rename(columns={'asset_band':'Size',**db.MONEY,**db.RATIOS})
          .rename_axis('Quarter end').reset_index().iloc[::-1])


def macro(a,s):
    if not db.MACRO:
        st.write("The public snapshot contains FDIC observations only. Explore the original economic series on FRED, Federal Reserve Bank of St. Louis.")
        for code, label in [
            ("FEDFUNDS", "Federal funds rate · Federal Reserve Board"),
            ("UNRATE", "Unemployment rate · BLS"),
            ("CPIAUCSL", "Consumer price index · BLS"),
            ("GDPC1", "Real GDP · BEA"),
            ("T10Y2Y", "10Y minus 2Y Treasury spread · Federal Reserve Bank of St. Louis"),
        ]:
            st.markdown(f"- [{label}](https://fred.stlouisfed.org/series/{code})")
        st.caption("External series have their own date ranges and revisions. Dashboard filters apply only to bank data.")
        return
    z=a.drop_duplicates('report_date').set_index('report_date')[list(db.MACRO)].reindex(s.index)
    cards([(v,fmt(z[k].iloc[-1],suffix=' pp' if k=='spread' else '%')) for k,v in db.MACRO.items()])
    c,d=st.columns(2)
    with c:
        k=st.selectbox('National series',db.MACRO,format_func=db.MACRO.get)
        chart(db.MACRO[k],z[[k]].rename(columns=db.MACRO),'pp' if k=='spread' else '%')
    with d:
        v=st.selectbox('Banking series · median',db.RATIOS,format_func=db.RATIOS.get,index=2)
        chart(db.RATIOS[v],s[[v]].rename(columns=db.RATIOS),'%')
    st.info('Descriptive comparisons only. National series contribute one value per quarter. The October 2025 gap leaves Q4 CPI inflation and unemployment unavailable.')
    st.caption('FRED · FEDFUNDS and UNRATE monthly means averaged by quarter. CPIAUCSL quarterly mean growth vs a year earlier. GDPC1 real growth from the prior quarter, unannualized. T10Y2Y mean daily 10-year less 2-year spread in percentage points.')
    table(z.rename(columns=db.MACRO).rename_axis('Quarter end').reset_index().iloc[::-1])


def evaluation():
    st.info('Retrospective research only · frozen release 6.3.1 · reserved period consumed. No live scoring or operational decisions.')
    st.write('Joint deterioration requires an ROA decline of at least 25 basis points **and** a rise of at least 25 basis points in noncurrent loan share at the exact next quarter.')
    try:
        main,cap,q=db.results()
        k=st.radio('Quarterly review capacity',[.01,.05,.1,.2],index=2,horizontal=True,format_func=lambda x:f'{x:.0%}')
        view=cap[cap.k==k]
        compare=main.merge(view[view.model=='boost_compact'],on='period',suffixes=('_metrics',''),validate='one_to_one')
        r=compare[compare.period=='reserved'].iloc[0]
        v=compare[compare.period=='validation'].iloc[0]
        st.subheader('Reserved review queue')
        cards([('Reviews',f'{r.reviews:,}'),('Confirmed events',f'{r.hits:,.0f}'),('Precision',f'{r.precision:.2%}'),('Lift',f'{r.lift:.2f}×')])
        st.markdown(f"**{r.recall:.2%} recall** among {r.positive:,.0f} events · {r.prevalence:.2%} event prevalence · {r.negative:,.0f} known negatives")
        st.write(f'{r.false_alerts:,.0f} known negative reviews · {r.unknown:,.0f} unknown · {r.missed:,.0f} missed known events. Confirmed yield across all allocated reviews was {r.confirmed_yield:.2%}.')
        st.subheader('Validation and reserved results')
        st.caption(f"Validation → reserved · precision {v.precision:.2%} → {r.precision:.2%} · recall {v.recall:.2%} → {r.recall:.2%} · lift {v.lift:.2f}× → {r.lift:.2f}×")
        table(pd.DataFrame([{'Period':p,'Eligible':f'{row.eligible:,}','Known':f'{row.observable:,}',
              'Unknown':f'{row.unknown_metrics:,}','Prevalence':f'{row.prevalence:.2%}','Precision':f'{row.precision:.2%}',
              'Recall':f'{row.recall:.2%}','Lift':f'{row.lift:.2f}×','AUC':round(row.auc,3),'AP':round(row.ap,3),'Brier':round(row.brier,5)}
              for row,p in [(v,'Validation'),(r,'Reserved')]]))
        st.caption('Prediction origins · validation 2023 Q1–2024 Q3 · reserved 2025 Q1–2026 Q2. Historical insured candidates. Each review is one certificate-quarter.')
        labels={'boost_compact':'Boosting','logit_compact':'Logistic','rule_compact':'Rule','prevalence_compact':'Prevalence'}
        z=q[(q.period=='reserved') & (q.k==k)].pivot(index='date',columns='model',values='precision')
        z.index=pd.to_datetime(z.index)
        chart('Quarterly precision by benchmark',z.rename(columns=labels)*100,'%')
        t=view[view.period=='reserved'].sort_values('hits',ascending=False)
        table(t[['model','reviews','hits','unknown','precision','recall','lift']].assign(model=t.model.map(labels))
              .rename(columns={'precision':'Precision (fraction)','recall':'Recall (fraction)'}))
        st.caption('Rank separately each quarter. Precision = hits / reviews with known outcomes. Recall = hits / all known events. Lift = precision / prevalence among known outcomes. AP is average precision. Prevalence ranking uses deterministic tie breaking.')
        st.write(f'Calibration · reserved mean score {r.mean_probability:.2%} versus {r.prevalence:.2%} observed. Calibration slope {r.slope:.2f}, intercept {r.intercept:.2f}.')
        st.caption('Six reserved origins, repeated institutions and selective missing outcomes limit generalization. No observed joint events among the largest banks. The separate asset-quality classifier underpredicted deterioration in every reserved quarter.')
    except (OSError,ValueError,KeyError,IndexError,TypeError):
        st.warning('Recorded evaluation unavailable. Restore the four Phase 6.4 CSV files listed in the README.')


def quality(a,full):
    st.write(f"Warehouse reporting range · {quarter(full.report_date.min())} – {quarter(full.report_date.max())}")
    try:
        row=None if db.snapshot() else status()
    except Exception:
        row=None
    if row:
        st.info(f'Latest recorded banking_platform run · {row[0]} · started {row[1]:%Y-%m-%d %H:%M %Z} · finished {row[2].strftime("%Y-%m-%d %H:%M %Z") if row[2] else "pending"} · {row[3]} completed tasks · {row[4]} retries. This does not indicate scheduler health.')
    else:
        st.info('Offline extract · no live pipeline connection.' if db.snapshot() else 'Pipeline status unavailable.')
    g=a.groupby('report_date').cet1_pct
    chart('CET1 reporting coverage',(100*g.count()/g.size()).to_frame('Reported'),'% of reporters')
    st.caption('Missing capital ratios remain unknown. Changes in reporting coverage can affect comparisons across years.')
    rows=[]
    for k,label in {**db.RATIOS,**db.MACRO}.items():
        z=a.drop_duplicates('report_date') if k in db.MACRO else a
        dates=z.loc[z[k].notna(),'report_date']
        rows.append({'Indicator':label,'Unit of coverage':'Quarter' if k in db.MACRO else 'Bank-quarter',
          'Latest available':quarter(dates.max()) if len(dates) else '—','Reported':len(dates),
          'Missing':len(z)-len(dates),'Coverage':f'{len(dates)/len(z):.1%}'})
    table(pd.DataFrame(rows))
    st.write('ROA, ROE and NIM use FDIC reported annualized quarterly percentages. Noncurrent share uses adjusted gross loans. Funding uses net loans divided by deposits. CET1 is the reported regulatory percentage.')
    st.caption('Later revisions may differ from original filings. Publication timing is incomplete. Quarter-end data do not establish information availability on that date.')


def main():
    pages=['Sector overview','Bank explorer','Macro context','Model evaluation','Data quality']
    with st.sidebar:
        st.markdown('### Banking Intelligence')
        page=st.radio('Workspace',pages)
        if st.button('Refresh data',width='stretch'):
            load.clear()
            status.clear()
        if db.snapshot():
            st.info('Offline FDIC snapshot' if not db.MACRO else 'Offline snapshot · '+pd.Timestamp(os.path.getmtime(db.snapshot()),unit='s').strftime('%Y-%m-%d') if os.path.isfile(db.snapshot()) else 'Missing snapshot')
        st.caption('Retrospective research only. No operational failure or default prediction. Model results are fixed.' if not db.MACRO else 'Local research workspace · PostgreSQL reads cached for 10 minutes. Recorded model results are independent of warehouse filters.')
    st.markdown('<div class="eyebrow">US BANKING  /  QUARTERLY RESEARCH</div>',unsafe_allow_html=True)
    st.title(page)
    if page==pages[3]:
        evaluation()
        return
    try:
        full=load()
    except Exception:
        st.error('Snapshot unavailable or invalid. Check BANK_DASHBOARD_SNAPSHOT.' if db.snapshot() else 'Warehouse unavailable or integrity checks failed. Check the local PostgreSQL service, environment and Phase 5 marts, then refresh. Model evaluation is available independently.')
        return
    dates=sorted(full.report_date.unique())
    p,l,r=st.columns([2,1,1])
    pop=p.selectbox('Reporting population',list(db.POP))
    start=l.selectbox('From quarter',dates,format_func=quarter)
    end=r.selectbox('Through quarter',dates,index=len(dates)-1,format_func=quarter)
    if start>end:
        st.warning('Choose a start quarter no later than the end quarter.')
        return
    a=db.subset(full,pop,start,end)
    if a.empty:
        st.info('No matching reports. Expand the date range or population.')
        return
    calendar=pd.date_range(start,end,freq='QE')
    st.caption(f"{pop}  /  {quarter(start)} – {quarter(end)}  /  {len(a):,} bank-quarters  ·  FDIC BankFind{'' if not db.MACRO else ' + FRED'}  ·  — indicates unavailable")
    if page==pages[1]:
        explorer(a,calendar)
    elif page==pages[4]:
        quality(a,full)
    else:
        s=db.sector(a).reindex(calendar)
        if page==pages[0]:
            overview(a,s)
        else:
            macro(a,s)
    st.caption('Insured candidates meet historical active, insured and bank-class criteria. See the README for definitions and coverage rules.')


main()
