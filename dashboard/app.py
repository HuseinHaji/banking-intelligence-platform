"""Local Streamlit dashboard. Run from repository root with python -m streamlit."""
import pandas as pd
from base64 import b64encode
import os
import plotly.graph_objects as go
import streamlit as st
from dashboard import data as db

from math import sin, exp
from pathlib import Path

st.set_page_config(page_title="Banking Intelligence", page_icon="◩", layout="wide")
st.html(f"<style>{Path(__file__).with_name('design.css').read_text()}</style>")
colors=['#56e2c2','#80aaff','#ffbe79','#bc99ff']


def artwork(svg):
    svg=svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ',1)
    return '<img alt="" src="data:image/svg+xml;base64,'+b64encode(svg.encode()).decode()+'">'


def heading(page, description):
    # Abstract contour illustration, independent of all financial series.
    lines=[]
    for j in range(38):
        def y(x):
            return 110 + j*2 - 88*exp(-((x-440-j*4)/126)**2) + 32*sin(x/67+j/14)
        path=' '.join(f'{x},{y(x):.1f}' for x in range(0,711,10))
        lines.append(f'<polyline points="{path}" stroke="url(#ink)" opacity="{.92-j*.016}"/>')
    wave=artwork(f"""<svg aria-hidden="true" viewBox="0 0 700 180" preserveAspectRatio="none" fill="none">
    <defs><linearGradient id="ink"><stop stop-color="#637cff"/><stop offset=".7" stop-color="#4ef4ca"/><stop offset="1" stop-color="#4ca7ff"/></linearGradient></defs>
    {''.join(lines)}</svg>""")
    st.html(f"""<div class="hero">{wave}
    <span>United States &nbsp; / &nbsp; Banking research</span>
    <h1>{page}</h1><p>{description}</p></div>""")


load=st.cache_data(ttl=600,max_entries=1,show_spinner='Reading reporting history…')(db.source)
status=st.cache_data(ttl=60,show_spinner=False)(db.status)


def quarter(t):
    return str(t.to_period('Q')).replace('Q',' Q')


def fmt(x,pattern='.2f',suffix='%',prefix=''):
    return '—' if pd.isna(x) else prefix+format(x,pattern)+suffix


def cards(items, history=None):
    with st.container(key="kpis"):
        for i,(col,(label,value)) in enumerate(zip(st.columns(len(items)),items)):
            series = history.iloc[:,i] if history is not None else None
            spark = series.tolist() if series is not None and len(series)>1 and series.notna().all() else None
            with col.container(border=True):
                st.metric(label,value)
                if spark:
                    low=min(spark)
                    span=max(spark)-low or 1
                    points=' '.join(f'{200*j/(len(spark)-1):.1f},{34-30*(v-low)/span:.1f}' for j,v in enumerate(spark))
                    st.html('<div class="spark">'+artwork(f'<svg viewBox="0 0 200 38" preserveAspectRatio="none"><polyline points="{points}" stroke="{colors[i]}" stroke-width="2" fill="none"/></svg>')+'</div>')


def chart(title,frame,unit,kind='line',height=305):
    with st.container(border=True):
        st.subheader(title)
        plot(frame,unit,kind,height)


def plot(frame,unit,kind,height):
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
                line=dict(color=colors[i%4],width=2.4,dash='dot' if i==1 else 'solid'),marker_size=5)
    if kind=='line' and len(frame.columns)==1 and frame.notna().all().all() and len(frame)>1:
        fig.update_traces(fill='tozeroy' if frame.min().min()>=0 else None,
                          fillcolor='rgba(86,226,194,.08)',marker_size=4)
    fig.update_layout(height=height,margin=dict(l=56,t=12,r=20,b=40),barmode='stack',
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#c7d7e9',size=13),hoverlabel=dict(bgcolor='#142940',font_color='#ffffff'),
        legend=dict(orientation='h',y=-.22),hovermode='x unified',showlegend=len(frame.columns)>1,
        yaxis=dict(automargin=True,tickformat=',.3~f',title=unit,gridcolor='#25354a',zerolinecolor='#425169',nticks=6),
        xaxis=dict(automargin=True,tickmode='array' if len(frame)==1 else 'auto',tickvals=list(frame.index) if len(frame)==1 else None,showgrid=False,tickformat='%b %y',nticks=5,range=[frame.index.min(),frame.index.max()] if len(frame)>1 and kind=='line' else None))
    st.plotly_chart(fig,theme=None,use_container_width=True,config={'displayModeBar':False,'responsive':True})


def table(frame):
    st.dataframe(frame,width='stretch',hide_index=True)


def overview(a,s):
    last=s.iloc[-1]
    st.html(f'<div class="section">Quarter end &nbsp; / &nbsp; {quarter(s.index[-1])}</div>')
    cards([('Reporting institutions',fmt(last.institutions,',.0f','')),('Assets · USD',fmt(last.trillions, suffix='T',prefix='$')),
           ('Median ROA',fmt(last.roa_pct)),('Median noncurrent',fmt(last.noncurrent_pct))], s[['institutions','trillions','roa_pct','noncurrent_pct']])
    c,d=st.columns([3,2])
    with c:
        chart('Sector assets',s[['trillions']].rename(columns={'trillions':'Assets'}),'USD trillions')
    with d:
        chart('Top ten asset share',s[['top10']].rename(columns={'top10':'Share'}),'% of assets')
    c,d=st.columns(2)
    with c:
        band=a.groupby(['report_date','asset_band']).size().unstack(fill_value=0).reindex(s.index)
        chart('Institutions by size',band,'Certificates','bar')
        st.caption('Nominal asset bands in USD billions. A certificate counts once per quarter.')
    with d:
        k=st.selectbox('Median financial indicator',db.RATIOS,format_func=db.RATIOS.get,index=2)
        chart(db.RATIOS[k],s[[k]].rename(columns=db.RATIOS),'%')
        st.caption('Equal-weight median of reporting institutions with a known value.')
    with st.expander("Explore the size distribution in 3D"):
        st.caption("Rotate the view to compare bank counts by asset band. The 2D chart above shows the same counts. Missing quarters are blank.")
        import streamlit.components.v1 as components
        values = band.reindex(s.index).copy()
        values.index = [quarter(t) for t in values.index]
        components.html(Path(__file__).with_name("depth.html").read_text().replace(
            "__COUNTS__", values.to_json(orient="split")),height=385)
    st.caption('Sparklines show each metric across the selected quarters on independent scales. Assets sum quarter-end balances. Concentration uses the ten largest certificates in the selected population each quarter. No holding-company consolidation.')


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
            st.link_button(f"{code}   ·   {label}   ↗", f"https://fred.stlouisfed.org/series/{code}",width="stretch")
        st.caption("External series have their own date ranges and revisions. No macroeconomic observations are included here.")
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
    st.info('Frozen release 6.3.1 · Retrospective research only. No live bank failure or default predictions.')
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
    st.write(f"Snapshot reporting range · {quarter(full.report_date.min())} – {quarter(full.report_date.max())}")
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
    logo=artwork("""<svg aria-hidden="true" viewBox="0 0 36 36">
    <path fill="#53e5c4" d="M1 17L9 12V34H1ZM13 10L21 5V34H13ZM25 5L33 0V34H25Z"/>
    </svg>""")
    st.html(f"""<div class="brand">{logo}Banking Intelligence<small>FDIC &nbsp; / &nbsp; QUARTERLY EDITION</small></div>""")
    with st.container(key="nav"):
        page=st.radio("Workspace",pages,horizontal=True,label_visibility="collapsed")
    descriptions=[
        "Explore the balance sheets and performance of US banks.",
        "Track a bank over time and compare it with peers.",
        "Explore original economic series from FRED." if not db.MACRO else "Compare economic and banking indicators.",
        "Retrospective research on joint financial deterioration.",
        "Inspect reporting coverage and indicator definitions."]
    heading(page, descriptions[pages.index(page)])
    if not db.MACRO and page==pages[2]:
        macro(None,None)
        return
    if page==pages[3]:
        evaluation()
        return
    try:
        full=load()
    except Exception:
        st.error('Snapshot unavailable or invalid. Check BANK_DASHBOARD_SNAPSHOT.' if db.snapshot() else 'Warehouse unavailable or integrity checks failed. Check the local PostgreSQL service, environment and Phase 5 marts, then refresh. Model evaluation is available independently.')
        return
    dates=sorted(full.report_date.unique())
    with st.container(key="filters"):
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
    st.divider()
    st.caption(f"FDIC BankFind · {len(a):,} bank-quarters · — indicates unavailable. Insured candidates are historically active and insured with class N, NM, SM, SB, SI or SL. Header artwork is decorative.")


main()
