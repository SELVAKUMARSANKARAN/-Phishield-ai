from __future__ import annotations
import json
from collections import Counter
import pandas as pd
import streamlit as st
from phishield.engine import scan
from phishield.io import csv_bytes, parse
from phishield.synthetic import SCENARIOS, generate

st.set_page_config(page_title='PHIShield AI',page_icon='🛡️',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
.block-container{padding-top:2.2rem;padding-bottom:3rem;max-width:1420px}
[data-testid="stMetric"]{background:#f1f6f6;border:1px solid #d9e7e7;border-radius:12px;padding:15px 17px;min-height:106px}
[data-testid="stMetricValue"]{font-weight:700;color:#075e57}
.hero{padding:28px 30px;border-radius:17px;background:linear-gradient(110deg,#0d343e 0%,#075e59 100%);color:white;margin-bottom:19px}
.hero h1{font-size:2.28rem;color:white;line-height:1.15;margin:0 0 9px;padding:0;letter-spacing:-.045em}
.hero p{font-size:1.03rem;margin:0;color:#dceeee;max-width:760px}
.hero .eyebrow{font-size:.75rem;font-weight:700;letter-spacing:.16em;color:#a5e4da;margin:0 0 10px}
[data-testid="stSidebar"]{border-right:1px solid #e2e8e8}
[data-testid="stSidebar"] h2{font-size:1.15rem;letter-spacing:-.02em}
</style>''',unsafe_allow_html=True)

MODES={'Full masking':'mask','Redaction':'redact','Keyed pseudonymization':'token'}

def enrich(catalog, rows, trusted):
    # Source / consuming metadata is illustrative only, never trusted from arbitrary uploaded data.
    if trusted:
        modules=list(dict.fromkeys(r['business_module'] for r in rows))
        sources=list(dict.fromkeys(r['source_system'] for r in rows))
        consumers=list(dict.fromkeys(r['consuming_system'] for r in rows))
        return [dict(c,business_context='; '.join(modules),source_system='; '.join(sources),consuming_system='; '.join(consumers),dependency='Illustrative logical flow; validate against actual integration') for c in catalog]
    return [dict(c,business_context='Not supplied — review',source_system='Not supplied — review',consuming_system='Not supplied — review',dependency='Not assessed') for c in catalog]

def run_scan(rows,mode,ai,trusted,label):
    result=scan(rows,mode,ai)
    result['catalog']=enrich(result['catalog'],rows,trusted)
    result['summary']['source']=label
    st.session_state['report']=result
    st.session_state['original_demo']=rows if trusted else None
    st.session_state['show_original']=False

with st.sidebar:
    st.title('🛡️ PHIShield AI')
    st.caption('Healthcare privacy lab  ·  v1.0')
    st.divider()
    st.subheader('1. Select data source')
    source=st.radio('Input',['Synthetic healthcare data','Upload CSV / JSON','Paste sample text'],label_visibility='collapsed')
    if source=='Synthetic healthcare data':
        scenario=st.selectbox('Business scenario',['All scenarios',*SCENARIOS])
        n=st.select_slider('Synthetic records',options=[10,25,50,100,250,500,1000],value=100)
        st.caption('Fictional, repeatable records; not a FACETS extract.')
    elif source=='Upload CSV / JSON':
        upload=st.file_uploader('Synthetic file only',type=['csv','json'])
        st.caption('Flat JSON or UTF-8 CSV · 1 MB · up to 1,000 records.')
    else:
        pasted=st.text_area('Synthetic note',value='Patient Elena Rivera reports fatigue. Contact elena@example.com or 202-555-0142. Claim CLM00001234.',height=135,max_chars=4000)
    confirmed=True if source=='Synthetic healthcare data' else st.checkbox('I confirm this input is entirely synthetic or already appropriately de-identified.')
    st.divider()
    st.subheader('2. Protection settings')
    mode_label=st.radio('Protection method',list(MODES),help='Full masking uses asterisks; redaction uses typed placeholders; pseudonymization uses temporary keyed hashes.')
    ai=st.toggle('Enable AI-based name discovery',value=True,help='Local supervised NLP trained on synthetic labeled notes. Header and pattern rules run in both modes.')
    run=st.button('Run discovery & protection',type='primary',width='stretch',disabled=not confirmed)
    clear=st.button('Clear results',width='stretch')
    st.divider()
    st.warning('Demonstration only. Do not enter real PHI/PII. No production security certification.')

if clear:
    st.session_state.pop('report',None); st.session_state.pop('original_demo',None);st.session_state['cleared']=True
if run:
    try:
        if source=='Synthetic healthcare data': rows=generate(n,scenario=scenario);label=f'Synthetic • {scenario}'
        elif source=='Upload CSV / JSON':
            if upload is None:raise ValueError('Select a synthetic CSV or JSON file first.')
            rows=parse(upload.getvalue(),upload.name.rsplit('.',1)[-1].lower());label='Uploaded synthetic / de-identified sample'
        else: rows=parse(pasted.encode(),'text');label='Pasted synthetic / de-identified sample'
        with st.spinner('Discovering sensitive data and applying protection…'):
            run_scan(rows,MODES[mode_label],ai,source=='Synthetic healthcare data',label)
        st.session_state['cleared']=False
    except ValueError as exc:st.error(str(exc))
if 'report' not in st.session_state and not st.session_state.get('cleared'):
    run_scan(generate(100),'mask',True,True,'Synthetic • All scenarios')

st.markdown('<div class="hero"><div class="eyebrow">PAYER + PROVIDER  /  PRIVACY ENGINE</div><h1>Discover, classify and protect healthcare data.</h1><p>Inspect exposure across illustrative FACETS, EHR, UM, PBM and RCM workflows with local AI and rule-based detection.</p></div>',unsafe_allow_html=True)
if 'report' not in st.session_state:
    st.info('Choose a data source and select Run discovery & protection.');st.stop()
report=st.session_state['report']; summary=report['summary']; original=st.session_state.get('original_demo')
st.caption(f"Last completed scan: {summary['source']}  ·  {next(k for k,v in MODES.items() if v==summary['mode'])}  ·  AI {'enabled' if summary['ai_enabled'] else 'disabled'}")
cols=st.columns(4)
cols[0].metric('Records scanned',f"{summary['records']:,}")
cols[1].metric('Sensitive findings',f"{summary['findings']:,}")
cols[2].metric('Records with findings',f"{summary['affected_records']:,}")
cols[3].metric('Detected spans transformed',f"{summary['transformed']:,}/{summary['findings']:,}")
if summary['unchanged']:st.warning('Some detected spans were unchanged. Review the audit report.')
else:st.caption('Transformation counts cover detected spans only; undetected sensitive data may remain.')

overview,preview,findings,catalog,audit=st.tabs(['Overview','Protected data','Discovery findings','Data catalog','Audit & exports'])
with overview:
    l,r=st.columns([1.25,1])
    with l:
        st.subheader('Detected entity types')
        if summary['by_entity']:
            types=pd.DataFrame({'Entity':list(summary['by_entity']), 'Findings':list(summary['by_entity'].values())}).sort_values('Findings',ascending=False)
            st.bar_chart(types,x='Entity',y='Findings',horizontal=True,color='#087F75',height=390)
        else:st.info('No sensitive spans detected. This does not establish that the input is safe.')
    with r:
        st.subheader('Detection methods')
        for method,count in sorted(summary['by_method'].items(),key=lambda x:-x[1]):
            st.write(f'**{method}** — {count:,}')
            st.progress(count/max(1,summary['findings']))
        st.divider()
        st.subheader('Illustrative exposure indicator')
        total=summary['records']*summary['fields']
        st.write(f"{summary['affected_cells']:,} of {total:,} cells contain detected spans.")
        st.progress(summary['affected_cells']/max(1,total))
        st.caption('A detection-based indicator, not a formal privacy risk rating or a HIPAA compliance assessment.')
    if original:
        st.subheader('Business workflows represented')
        st.dataframe(pd.DataFrame([{'Business module':k,'Source':SCENARIOS[k][0],'Consuming system':SCENARIOS[k][1],'Records':v} for k,v in Counter(row['business_module'] for row in original).items()]),hide_index=True,width='stretch')
with preview:
    st.subheader('Protected output')
    st.caption('Masked values retain length. Typed redaction and keyed pseudonyms also retain information; none guarantees de-identification.')
    if original is not None:
        show=st.checkbox('Compare one original fictional record against protected output',key='show_original')
        if show:
            position=st.number_input('Record',min_value=1,max_value=len(original),value=1,step=1)
            before=original[position-1]; after=report['protected'][position-1]
            st.dataframe(pd.DataFrame([{'Field':k,'Original (synthetic)':v,'Protected':after[k]} for k,v in before.items()]),hide_index=True,width='stretch',height=500)
    st.dataframe(pd.DataFrame(report['protected']),hide_index=True,width='stretch',height=420)
    st.download_button('Download protected CSV',csv_bytes(report['protected']),'protected_data.csv','text/csv',key='protected_csv')
    st.download_button('Download protected JSON',json.dumps(report['protected'],indent=2),'protected_data.json','application/json',key='protected_json')
with findings:
    st.subheader('Sensitive-data discovery')
    st.caption('Audit findings omit raw values. AI model scores are not calibrated clinical probabilities.')
    if report['findings']:
        methods=['All methods',*sorted(summary['by_method'])]; chosen=st.selectbox('Detection method',methods)
        types=['All entities',*sorted(summary['by_entity'])]; chosen_type=st.selectbox('Entity type',types)
        subset=[f for f in report['findings'] if (chosen=='All methods' or f['method']==chosen) and (chosen_type=='All entities' or f['entity']==chosen_type)]
        st.write(f'{len(subset):,} matching findings')
        st.dataframe(pd.DataFrame(subset),hide_index=True,width='stretch',height=450)
        st.download_button('Download findings CSV',csv_bytes(report['findings']),'discovery_findings.csv','text/csv')
    else:st.info('No findings to display. Manual review is still required.')
with catalog:
    st.subheader('Data classification catalog')
    st.caption('Identifying data may be PHI when linked to health information in a regulated context. Business system mappings are illustrative and must be validated.')
    st.dataframe(pd.DataFrame(report['catalog']),hide_index=True,width='stretch',height=500)
    st.download_button('Download data catalog CSV',csv_bytes(report['catalog']),'data_catalog.csv','text/csv')
with audit:
    st.subheader('Scan audit summary')
    a,b=st.columns([1,1])
    with a:
        st.json(summary,expanded=True)
        st.download_button('Download audit summary',json.dumps(summary,indent=2),'audit_summary.json','application/json')
    with b:
        st.subheader('How protection works')
        st.markdown('''- **Field context:** known healthcare data element aliases.
- **Patterns:** emails, phone numbers, dates, common healthcare IDs and selected clinical terms.
- **AI:** supervised token classification of name-like text using a synthetic training corpus.
- **Full masking:** replaces each detected span with asterisks.
- **Redaction:** replaces each detected span with a type label.
- **Keyed pseudonymization:** HMAC-derived pseudonyms, consistent within a scan; key is ephemeral. This is not a production token vault.''')
        st.info('No external AI API, persistent input store or raw-value audit log is used by the application. Uploaded input and results can reside in browser/server session memory. No authentication, production encryption or enterprise audit integration is included.')
        st.warning('Not a validated de-identification system. Review residual exposure; do not process real PHI. Context, alternate identifiers, uncommon names, images and other PHI may be missed.')
        if original is not None:
            st.download_button('Download original synthetic dataset',csv_bytes(original),'synthetic_healthcare_data.csv','text/csv')
