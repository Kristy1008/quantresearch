"""Offline reader. Sparse step changes keep 1,000+ feature histories browser-sized."""
import numpy as np
import html,re
from plotly.offline import get_plotlyjs
from .settings import *

def table(name):
    return pd.read_csv(OUT/(name+'.csv'))
def panel(name):
    return pd.read_parquet(OUT/(name+'.parquet'))
def raw(name):
    return pd.read_parquet(PROC/(name+'.parquet'))
def book(path,sheets):
    with pd.ExcelWriter(path.with_suffix('.writing.xlsx'),engine='xlsxwriter',datetime_format='yyyy-mm-dd',
          engine_kwargs={'options':{'strings_to_urls':False,'strings_to_formulas':False}}) as writer:
        head=writer.book.add_format(dict(bg_color='#153750',font_color='white',bold=True,valign='vcenter'))
        for name,d in sheets.items():
            if len(d.columns)==0:continue
            name=re.sub(r'[\\/?*\[\]:]','_',name)[:31]
            d.to_excel(writer,sheet_name=name,index=False)
            sh=writer.sheets[name]
            sh.freeze_panes(1,1); sh.set_row(0,24)
            sh.autofilter(0,0,len(d),len(d.columns)-1)
            for j,col in enumerate(d.columns):
                sh.write(0,j,col,head)
                sh.set_column(j,j,min(53,max(14,len(str(col))+4,d.iloc[:100,j].astype(str).str.len().max() if len(d) else 14)))
    path.with_suffix('.writing.xlsx').replace(path)

def excel():
    meta=table('macro_data_dictionary'); ev=raw('events')
    intro=pd.DataFrame({'Reading the data':['Internal research only | '+C['as_of'],
      'Group tabs contain first observed prints after archive initialization. Originals and revisions in data/processed/events.parquet.',
      'Period is the reference period. Weekly dates are labels from providers. Available is the source vintage or announcement date.',
      'Effective is the first NYSE session strictly after Available. Blank if outside the sample. Only verified times are populated.',
      'AnnouncementDate is corroborated or provider-reported. ArchiveDate is ALFRED. BBGCalendarDate may be a different release stage.',
      'The Release log includes old-period edits. Archive seeds are not announcements. Latest raw is a daily as-known snapshot.',
      'Fields and units are in Metadata. Earlier benchmark bases may differ. WRESBAL and TOTALSL are converted to catalog units.',
      'Bloomberg corrections to two initial claims events are flagged. Original uncorrected pairs are in the date check CSVs.']})
    d={'Read first':intro,'Metadata':meta,'Market closes':raw('prices').rename_axis('Session').reset_index(),
       'Release log':raw('release_log'),'GDP first':raw('gdp').reset_index(),'Date checks':table('crosscheck')}
    first=ev[ev.Kind=='First']
    for group,part in meta.groupby('Block'):
        d[group]=first[first.Series.isin(part.Series)].sort_values(['Available','Series'])[['Series','Period','Value','AnnouncementDate','TimeET','ArchiveDate','BBGCalendarDate','Available','Effective','DateBasis','Correction']]
    d['Latest raw']=panel('macro_features_daily').filter(regex='__Raw$').rename_axis('Session').reset_index()
    d['Revision sample']=ev[(ev.Kind=='Revision')&(ev.Available>=pd.Timestamp(C['as_of'])-pd.Timedelta(days=90))]
    for t in ['NFP TCH Index','CPI YOY Index','INJCJC Index','USURTOT Index']:
        d[t]=pd.read_parquet(RAW/(cachekey(t)+'.parquet'))
    if (OUT/'bloomberg_only_events.csv').exists():
        d['BBG release pairs']=table('bloomberg_only_events')
    book(OUT/'macro_data.xlsx',d)
    results={k:table(k) for k in ['factor_comparison','paired','economic','annual','flow','claims','feature_selection_results',
          'feature_dictionary','feature_oos','redundancy','factor_count','factor_sensitivity','pure_weights','loadings','crosscheck']}
    if (OUT/'post2021.csv').exists():results['Post 2021']=table('post2021')
    if (OUT/'bloomberg_only.csv').exists(): results['BBG only']=table('bloomberg_only')
    results['Daily readings']=panel('macro_factors_daily').filter(regex='^(EW_|Impulse_EW_|PC1_)').reset_index()
    results['Daily arrivals']=panel('arrivals').rename_axis('Session').reset_index()
    book(OUT/'research_results.xlsx',results)
    print('Both inspection workbooks saved',flush=True)

def records(d):
    return json.loads(d.to_json(orient='records',date_format='iso',date_unit='s',double_precision=8))
def sparse(x):
    result={}
    for k in x:
        z=x[k].to_numpy(float)
        idx=np.flatnonzero(np.r_[True,~((z[1:]==z[:-1])|(np.isnan(z[1:])&np.isnan(z[:-1])))])
        result[k]=[idx.tolist(),[round(v,9) if np.isfinite(v) else None for v in z[idx]]]
    return result
def dates(df):
    return df.index.strftime('%Y-%m-%d').tolist()

def content():
    data={k:records(table(k)) for k in ['macro_data_dictionary','feature_selection_results','factor_comparison','flow',
        'paired','annual','economic','factor_count','factor_sensitivity','claims','crosscheck','correlations']}
    if (OUT/'post2021.csv').exists():data['later']=records(table('post2021'))
    for row in data['correlations']:
        if 'index' in row: row['Feature']=row.pop('index')
    f=panel('macro_features_daily')
    fs=panel('macro_factors_daily')
    data.update(cfg=C,dates=dates(f),features=sparse(f),fd=dates(fs),factors=sparse(fs))
    y=panel('predictions').query("Target=='Price'")
    data['returns']={h:[dates(g),g.Actual.round(8).tolist()] for h,g in y.groupby('Horizon')}
    data['feature_oos']=records(table('feature_oos')[['Sample','Horizon','Feature','R2','Increment','N']])
    data['log']=records(raw('release_log')[['Series','Available','Effective','LatestPeriod','NewPeriods','OldEdits','Unchanged','DateBasis']])
    data['arrivals']=records(panel('arrivals'))
    ev=raw('events')
    icsa=ev[(ev.Series=='ICSA') & ev.Effective.notna()].sort_values('Available').drop_duplicates('Period',keep='last').sort_values('Period').tail(4)
    data['claims_example']=icsa.Value.tolist() if len(icsa)==4 and icsa.Value.notna().all() else []
    data['weights']=records(table('loadings').query('PC<=3 or Group=="Global"'))
    data['pairs']=records(table('redundancy').query('Origin==Origin.max()'))
    data['revisions']=records(panel('revision_map'))
    attr=panel('factor_attribution_daily')
    attr=attr[attr.Factor.str.startswith(('EW_','PC1_'))]
    data['attr']={k:records(v.drop(columns='Factor').loc[lambda d:d.Change.abs()>1e-11]) for k,v in attr.groupby('Factor')}
    data['drivers']=records(panel('contributions')[['Date','Feature','Group','EW_Global','PC1_Global','EW_Group','PC1_Group']])
    data['gdp']=records(panel('economic_predictions').reset_index())
    data['doc']={s:Path(s+'.md').read_text(encoding='utf8') for s in ['METHODOLOGY','LITERATURE','RESEARCH_DESIGN','LEGACY_AUDIT','README'] if Path(s+'.md').exists()}
    data['bbcheck']=records(table('bloomberg_only')) if (OUT/'bloomberg_only.csv').exists() else []
    data['err']=json.loads((OUT/'run_manifest.json').read_text())['reconciliation']
    return data

def export(html_only=False):
    if not html_only: excel()
    packed=json.dumps(content(),separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('</','<\\/')
    template=Path('src/report.html').read_text(encoding='utf8')
    report=template.replace('/*DATA*/',packed).replace('/*PLOTLY*/',get_plotlyjs())
    (OUT/'research_report_en.html').write_text(report,encoding='utf8')
    print('Offline report written',len(report),'characters')
