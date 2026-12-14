"""Create offline table payloads, workbooks and the English report from the same snapshot."""
from base import *
from plotly.offline import get_plotlyjs
from hashlib import sha256
from pandas.api.types import is_datetime64_any_dtype

def tab(t):
    t=t.copy()
    for k in t:
        if is_datetime64_any_dtype(t[k]):t[k]=t[k].dt.strftime('%Y-%m-%d')
    return [list(t),*json.loads(t.to_json(orient='values',double_precision=12))]
def pack():
    x=frame('economic_features_daily');idx=x.index
    f={}
    for z in [x,frame('exploratory_factors_daily'),frame('breadth'),frame('divergences'),frame('backtest_exposures').add_prefix('Pos|'),frame('target_levels'),frame('daily_updates')]:
        for k in z:
            v=z[k].to_numpy(dtype='float64',copy=True)
            if '|' in k:v[abs(v)<1e-11]=0.
            j=np.r_[0,np.flatnonzero(~((v[:-1]==v[1:])|(np.isnan(v[:-1])&np.isnan(v[1:]))))+1]
            f[k]=[j.tolist(),json.loads(pd.Series(v[j]).to_json(orient='values',double_precision=13))]
    alt=frame('delayed_factors')
    for k in alt:
        v=alt[k].values
        j=np.r_[0,np.flatnonzero(~((v[:-1]==v[1:])|(np.isnan(v[:-1])&np.isnan(v[1:]))))+1]
        f['Late|'+k]=[j.tolist(),json.loads(pd.Series(v[j]).to_json(orient='values',double_precision=13))]
    reg=frame('regimes')
    e=p1('events')
    t={n:read(k) for n,k in dict(timing='calendar_sensitivity',gdp='gdp_reference',matched='matched_checks',basis='date_basis',meta='series',features='feature_dictionary',checks='feature_selection_results',clusters='cross_clusters',pairs='indicator_pairs',scree='scree',sens='vintage_sensitivity',gate='factor_eligibility').items()}
    t.update({n:frame(k) for n,k in dict(fit='factor_validation',rel='factor_target_relationships',weights='factor_weights_history',events='event_news',eq='feature_equity_checks').items()})
    t['factors']=frame('factor_comparison_results').loc[lambda q:q.Method.isin(C['methods'])]
    t.update(first=e.loc[e.Kind.eq('First'),['Series','Period','Value','Available','Effective','AnnouncementDate','BBGCalendarDate','DateBasis']],logs=p1('release_log'),
             reg=reg[reg.Method=='State'][['Date','Code']],baskets=roles(),gaps=pd.read_csv(IN/'gaps.csv'))
    t.update(states=reg,core=read('core_review'),register=read('factor_dictionary'),votes=read('breadth_inputs'),pairsD=read('divergence_parameters'),diag=read('macro_diagnostics'),
           simulations=read('backtest_summary'),inventory=pd.read_csv(META/'manifest.csv'),
           sectorStats=read('sector_regime_summary'),sensitivities=frame('sector_research_results'),
           monthly=frame('monthly_outlook'),outlook=frame('weekly_outlook'),implied=frame('implied_levels'))
    for name,source in dict(legacy='history_regimes',valuations='level_estimates',history='history_predictions',weekly='forecasts').items():
        t[name]=upstream(source) if (ARCH/(source+'.parquet')).exists() else pd.DataFrame()
    if not t['history'].empty:t['history']=t['history'].query("Target in ['EPS','PE','Price']")
    if not t['weekly'].empty:t['weekly']=t['weekly'][['Date','End','Target','H','Start','Actual','Baseline','Enhanced','Combined','CombinedBase','Carry']]
    metrics=ARCH/'history_metrics.csv'
    t['benchmarks']=pd.read_csv(metrics).query("Target in ['EPS','PE','Price']") if metrics.exists() else pd.DataFrame()
    rec=pd.read_csv(RAW/'usrec.csv')
    t['cycles']=rec[(rec.Date>='1990')&(rec.USREC==1)]
    data=dict(f=f,tables={n:tab(v) for n,v in t.items()},dates=idx.strftime('%Y-%m-%d').tolist(),through=str(idx[-1].date()),hs=H,
          months=idx.get_indexer(dates(idx)).tolist(),weeks=idx.get_indexer(dates(idx,'W-FRI')).tolist(),cfg=C)
    s=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')
    (OUT/'payload.local').write_text(s,encoding='utf8')
    print('Payload MB',len(s)//10**6,flush=True)
def html():
    s=(OUT/'payload.local').read_text(encoding='utf8');key=sha256(s.encode()).hexdigest()
    page=(ROOT/'ui/template.html').read_text(encoding='utf8').replace('@@LIB@@',get_plotlyjs()).replace('@@KEY@@',key)
    app='\n'.join((ROOT/'ui'/(k+'.js')).read_text(encoding='utf8') for k in ['shell','common','features','compare','reference','equity','library','interface','workspace','economy','sectors','analogs','replay'])+'\ngo(0);'
    p=page.replace('@@LANG@@','en').replace('@@TITLE@@','Econ Research 1.0 | US Equity Strategy').replace('@@APP@@',app).replace('@@PAYLOAD@@',s)
    (OUT/'econ_research.html').write_text(p,encoding='utf8',newline='\n')
    print('Shared analytical payload SHA-256',key)
def book(k,t):
    with pd.ExcelWriter(OUT/(k+'.xlsx'),engine='xlsxwriter',engine_kwargs={'options':{'strings_to_formulas':False,'strings_to_urls':False}}) as out:
        header=out.book.add_format({'bg_color':'#11384B','font_color':'white','bold':True,'valign':'vcenter'})
        for n,v in t.items():
            v.to_excel(out,sheet_name=n,index=False)
            sheet=out.sheets[n];sheet.freeze_panes(1,1);sheet.autofilter(0,0,len(v),len(v.columns)-1);sheet.set_row(0,24)
            for i,c in enumerate(v):
                sheet.write(0,i,c,header);sheet.set_column(i,i,max(14,min(50,max(len(c),v[c].astype(str).str.len().max())+3)))
def books():
    t={'First print date basis':read('date_basis'),'Calendar differences':read('calendar_conflicts'),'Fields':pd.read_csv(META/'manifest.csv'),'Series':read('series'),'Candidates for approval':pd.read_csv(IN/'gaps.csv'),'Features':read('feature_dictionary'),'Releases':p1('release_log'),'Surprises':frame('event_news')}
    book('economic_data_inventory',t)
    for name in ['econ_data_daily','core_factors_daily']:
        book(name,{'Daily':frame(name).rename_axis('Date').reset_index(),'Definitions':read('series' if name=='econ_data_daily' else 'core_review')})
    f=frame('economic_factors_daily');c=frame('factor_component_contributions')
    a=read('factor_dictionary');a=a.set_index('Factor').Last
    last=pd.DataFrame([(*k.split('|'),a[k.split('|')[0]],c.at[pd.Timestamp(a[k.split('|')[0]]),k]) for k in c],columns=['Factor','Feature','Date','Contribution'])
    write(last,'latest_contributions')
    book('research_summary',{'Core review':read('core_review'),'Research library':read('factor_dictionary'),'Backtests':read('backtest_summary'),'Monthly predictions':frame('monthly_outlook'),'Weekly outlook':frame('weekly_outlook'),'Implied levels':frame('implied_levels'),'States':frame('regimes'),'Analog scenarios':read('historical_analogs'),'Sector regimes':read('sector_regime_summary'),'Continuous sensitivities':frame('sector_research_results'),'Breadth':read('breadth_inputs'),'Divergence':read('divergence_parameters'),'Calendar sensitivity':read('calendar_sensitivity'),'Hypotheses':roles(),'GDP first estimates':read('gdp_reference'),'Matched crisis checks':read('matched_checks'),'Selection':read('feature_selection_results'),'Indicator pairs':read('indicator_pairs'),'Cross clusters':read('cross_clusters'),'Eligibility':read('factor_eligibility'),'Weights':frame('factor_weights_history'),'Last contributions':last,'Scree':read('scree'),'Vintages':read('vintage_sensitivity'),'Monthly factors':f.loc[dates(f.index)].reset_index(),'Equity descriptions':frame('factor_target_relationships'),'Feature review':frame('feature_equity_checks'),'Historical OOS':frame('factor_validation')})
def main():
    pack();html();books()
if __name__=='__main__':main()
