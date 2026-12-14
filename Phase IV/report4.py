from shared import *
from plotly.offline import get_plotlyjs
from publish import tab
import history_report
TAB=['agency_checks','calendar_tests','calendar_labels','release_conflicts','independent','independent_weights','inventory','plan','level_weights','diagnostics','level_omission','forecast_weights','comparisons','omission','controls','metrics','screening','price_bridge','regime_stats','agreement','rotation','sector_prediction_scores']
PAR=['independent_paths','regimes','forecasts','tech_checks','residual_controls','residual_forecasts','sector_windows','sector_predictions']
def pack():
    f=read('history_panel');dates=f.index
    for k,v in read('panel')[['IG','HY','Cost']].items():f['Prior_'+k]=v.reindex(dates)
    x=stage.p1('macro_features_daily').reindex(dates)
    signals=f.join(x[x.columns.difference(f.columns)]).select_dtypes(include='number')
    d={'dates':dates.strftime('%Y-%m-%d').tolist(),'f':{},'hs':H,'through':str(END.date()),'sectors':SECT}
    for k,c in signals.items():
        a=c.to_numpy(float)
        ix=np.flatnonzero(np.r_[True,(a[:-1]!=a[1:])&~(np.isnan(a[:-1])&np.isnan(a[1:]))])
        d['f'][k]=[ix.tolist(),json.loads(pd.Series(a[ix]).to_json(orient='values',double_precision=11))]
    data={k:tab(get(k)) for k in TAB}
    data.update({k:tab(read(k)) for k in PAR})
    data['figure']=tab(pd.read_csv(IN/'figure23.csv'))
    data['sector_stats']=tab(get('sector_stats')[['Method','H','Sample','Code','Sector','N','Runs','Low','High','Mean','RunMean','RunWin']])
    data['factor_maps']=tab(stage.get('factor_maps'))
    for k in ['feature_dictionary','macro_data_dictionary','factor_count','factor_sensitivity']:
        data[k]=tab(pd.read_csv(P1/'output'/(k+'.csv')))
    ledger=stage.p2('event_ledger')
    data['events']=tab(ledger[(ledger.Release<=END)&(ledger.Release>=dates[0])&ledger.Z.notna()][['Period','Release','Effective','Series','Z','Actual','Median']])
    raw=read('release_ledger').assign(Kind='First')
    data['release_basis']=tab(raw[(raw.Kind=='First')&raw.Available.between(dates[0],dates[-1])].groupby('DateBasis').size().reset_index(name='N'))
    data['raw']=tab(raw[(raw.Kind=='First')&raw.Available.between(dates[0],dates[-1])][['Series','Period','Value','Available','Effective','DateBasis','AnnouncementDate','BBGCalendarDate','TimeET','VerifiedAdvance','CheckedTimeET']])
    early=pd.read_parquet(P1/'data/processed/events.parquet')
    cols=['Series','Period','Value','Available','Effective','DateBasis','AnnouncementDate','BBGCalendarDate','TimeET','VerifiedAdvance','CheckedTimeET']
    old=early[early.Kind.eq('First')&early.Available.between(dates[0],pd.Timestamp(C['begin'])-pd.Timedelta(days=1))]
    data['raw']=tab(pd.concat([old.reindex(columns=cols),raw[cols]],ignore_index=True))
    history_report.include(d,data,dates)
    d['tables']=data
    return json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')
def html():
    payload=pack();key=hashlib.sha256(payload.encode()).hexdigest()
    app='\n'.join((ROOT/n).read_text(encoding='utf8') for n in ['ui_base.js','lab.js','ui.js','history_ui.js','sectors.js'])
    text=(ROOT/'template.html').read_text(encoding='utf8').replace('@@KEY@@',key).replace('@@LIB@@',get_plotlyjs()).replace('@@APP@@',app).replace('@@PAYLOAD@@',payload)
    for language,name in [('en','Equity strategy IV | Implied valuation and earnings'),('zh','美股策略研究 IV | 隐含估值与盈利展望')]:
        dest=OUT/f'phase4_equity_strategy_{language}.html'
        dest.write_text(text.replace('@@LANG@@',language).replace('@@TITLE@@',name),encoding='utf8',newline='\n')
        print(dest.name,dest.stat().st_size//1000000,'MB',key[:12])
def workbook():
    import xlsxwriter
    t={'Primary':get('comparisons').query('Primary'),'Figure23':pd.read_csv(IN/'figure23.csv')}
    f=read('panel')
    t['Current levels']=f[['PE','EPS','Price']+[k for k in f if '~' in k]].tail(1).T.reset_index()
    t['Current levels'].columns=['Variable','Value']
    a=get('level_weights').query("Window=='Expanding' and Mode=='Replay' and Vintage==@END.year").copy()
    spot=f.loc[END].to_dict();spot['Intercept']=1
    a['Value']=a.Feature.map(spot)
    a['Contribution']=a.Beta*a.Value
    a['BaseLevel']=np.where(a.Model.eq('Overlay'),spot['PE~Expanding~Replay~Anchor'],0)
    a['Estimate']=a.groupby(['Target','Model']).Contribution.transform('sum')+a.BaseLevel
    a['Actual']=a.Target.map(spot);a['Gap']=a.Actual-a.Estimate
    t['Implied breakdown']=a
    b=get('forecast_weights').query("Vintage==@END.year").copy()
    b['Value']=b.Feature.map(spot)
    b['Z']=((b.Value-b.Center)/b.Scale).fillna(0)
    b['EffectPP']=b.Z*b.Beta;b['Start']=b.Target.map(spot)
    b['EffectLevel']=b.EffectPP*b.Start/100
    b['ForecastLevel']=b.Start+b.groupby(['Target','Model','H']).EffectLevel.transform('sum')
    t['Forecast breakdown']=b
    t['Forward latest']=read('forecast_records').query('Date==@END')
    for k in TAB+['sector_stats','original_files']:t[k]=get(k)
    for k in ['release_ledger','calendar_paths','independent_paths','forecasts','level_estimates','regimes','residual_controls','residual_forecasts','sector_predictions','tech_checks']:t[k]=read(k)
    t['Factor maps']=stage.get('factor_maps')
    t['Sector origin sample']=read('sector_records').query("Method=='State' and H==63")
    t['Weekly drivers']=f.loc[at(f.index,'W-FRI'),['PE','EPS','Price','Cost','Bloomberg','PolicyGap','Sales3','VolRatio','SalesTurn','RealImpulse','S_Credit','S_Inflation','Year1','Year2','Slope','Blend','Gap','Revenue']].rename_axis('Date').reset_index()
    history_report.excel(t)
    p=OUT/'phase4_equity_strategy.xlsx'
    with xlsxwriter.Workbook(p.with_suffix('.tmp'),{'constant_memory':True,'strings_to_urls':False,'strings_to_formulas':False,'default_date_format':'yyyy-mm-dd'}) as book:
        header=book.add_format(dict(bold=True,font_color='white',bg_color='#124551',valign='vcenter'))
        val=book.add_format(dict(num_format='0.0000;[Red](0.0000);0'))
        for k,a in t.items():
            s=book.add_worksheet(k);s.freeze_panes(1,1);s.set_zoom(85);s.set_row(0,27);s.hide_gridlines(2)
            s.write_row(0,0,a.columns.tolist(),header);s.autofilter(0,0,len(a),len(a.columns)-1)
            for j,c in enumerate(a.columns):s.set_column(j,j,min(57,max(len(str(c))+4,15,int(a[c].iloc[:80].astype(str).str.len().fillna(0).max())+1)))
            for i,row in enumerate(a.itertuples(index=False,name=None),1):
                for j,v in enumerate(row):
                    if pd.notna(v):s.write(i,j,v,val if isinstance(v,float) else None)
    p.with_suffix('.tmp').replace(p);print(len(t),'review sheets')
if __name__=='__main__':
    html()
    if '--html-only' not in sys.argv:workbook()
