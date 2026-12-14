"""Pack identical analytical data into each standalone, localized report."""
from core import *
from plotly.offline import get_plotlyjs
import re
def tab(df):
    t=df.copy()
    for col in t.select_dtypes(include=['datetime']).columns:t[col]=t[col].dt.strftime('%Y-%m-%d')
    return [t.columns.tolist()]+json.loads(t.to_json(orient='values',double_precision=10,date_format='iso'))
def pack():
    v=read('equity_inputs');dt=v.index
    x=p1('macro_features_daily').reindex(dt)
    signals=v.join(x[x.columns.difference(v.columns)])
    d={'dates':dt.strftime('%Y-%m-%d').tolist(),'f':{},'hs':H,'through':dt[-1].strftime('%Y-%m-%d'),'sectors':get('sector_coverage').Sector.to_list()}
    # Sparse changes retain the complete daily as-of path, including explicit missing marks.
    for name,col in signals.items():
        a=col.to_numpy(float)
        p=np.flatnonzero(np.r_[True,(a[:-1]!=a[1:])&~(np.isnan(a[:-1])&np.isnan(a[1:]))])
        d['f'][name]=[p.tolist(),json.loads(pd.Series(a[p]).to_json(orient='values',double_precision=11))]
    t={}
    for key in ['weights','screening','metrics','comparisons','ablation','universe','parts','carry','net_check','regime_check','sector_coverage','rotation','factor_maps','inventory']:
        t[key]=tab(get(key))
    for key in ['forecasts','sector_windows','transition_path','regimes']:t[key]=tab(read(key))
    t['sector_ci']=tab(get('sector_stats')[['Method','Window','H','Code','Return','Sector','Low','High','N','Episodes','Mean','RunMean','RunWin']])
    for key,fields in [('feature_dictionary','Feature Series Block Family Kind Window Frequency Unit Formula Intuition Role Direction'),
                       ('macro_data_dictionary','Series Name Block Source Frequency Unit Bloomberg MaxAgeDays Transform'),
                       ('factor_count','Vintage Group K Share Cumulative ParallelK'),('factor_sensitivity','Experiment Group From To PC WeightCos SignFlip RegimeFlip RMS')]:
        t[key]=tab(pd.read_csv(P1/'output'/(key+'.csv'))[fields.split()])
    ledger=p2('event_ledger')
    t['events']=tab(ledger[(ledger.Release<=END)&(ledger.Release>=dt[0])&ledger.Z.notna()][['Period','Release','Effective','Series','Z','Actual','Median']])
    raw=pd.read_parquet(P1/'data/processed/events.parquet')
    raw=raw[(raw.Kind=='First')&raw.Available.between(dt[0],dt[-1])]
    t['raw']=tab(raw[['Series','Period','Value','Available','Effective','DateBasis']])
    d['tables']=t
    return json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')
def html():
    data=pack();key=hashlib.sha256(data.encode()).hexdigest()
    template=(ROOT/'template.html').read_text(encoding='utf8').replace('@@LIB@@',get_plotlyjs()).replace('@@APP@@',(ROOT/'ui.js').read_text(encoding='utf8')).replace('@@KEY@@',key).replace('@@PAYLOAD@@',data)
    for lng,title in [('en','US Equity Strategy | Earnings, multiples and sectors'),('zh','美股策略研究 | 盈利、估值与行业表现')]:
        path=OUT/f'phase3_equity_research_{lng}.html'
        path.write_text(template.replace('@@LANG@@',lng).replace('@@TITLE@@',title),encoding='utf8',newline='\n')
        print(path.name,path.stat().st_size//1000000,'MB',key[:12])
def excel():
    import xlsxwriter
    tables={'Primary':get('comparisons').query('Primary'),'Forecasts':read('forecasts')}
    for k in ['metrics','comparisons','parts','carry','net_check','universe','ablation','screening','weights','regime_check','sector_stats',
              'sector_coverage','rotation','factor_maps','inventory','files','requests']:
        if (OUT/(k+'.csv')).exists():tables[k]=get(k)
    for k in ['regimes','sector_windows','transition_path']:tables[k]=read(k)
    tables['Definitions']=pd.read_csv(P1/'output/feature_dictionary.csv')
    tables['Equity levels']=read('equity_inputs')[['Price','EPS','PE','Carry','RealState','RealImpulse','S_Inflation','I_Inflation']].rename_axis('Date').reset_index()
    path=OUT/'phase3_equity_research.xlsx'
    with xlsxwriter.Workbook(path.with_suffix('.tmp'),{'constant_memory':True,'strings_to_urls':False,'strings_to_formulas':False,'default_date_format':'yyyy-mm-dd'}) as book:
        title=book.add_format(dict(bold=True,font_color='white',bg_color='#193C45',valign='vcenter'))
        value=book.add_format(dict(num_format='0.0000;[Red](0.0000);0'))
        for k,t in tables.items():
            s=book.add_worksheet(k);s.freeze_panes(1,1);s.hide_gridlines(2);s.set_row(0,27);s.set_zoom(85)
            s.write_row(0,0,t.columns.to_list(),title)
            for j,col in enumerate(t):
                s.set_column(j,j,min(52,max(15,len(col)+4,int(t[col].iloc[:100].astype(str).str.len().fillna(0).max())+2 if len(t) else 15)))
            s.autofilter(0,0,len(t),len(t.columns)-1)
            for i,row in enumerate(t.itertuples(index=False,name=None),1):
                for j,v in enumerate(row):
                    if not pd.isna(v):s.write(i,j,v,value if isinstance(v,float) else None)
    path.with_suffix('.tmp').replace(path)
    print('Workbook',len(tables),'sheets')
if __name__=='__main__':
    html()
    if '--html-only' not in sys.argv:excel()
