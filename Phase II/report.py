"""Export a network-free report and a review workbook from the same outputs."""
from analogs import *
from plotly.offline import get_plotlyjs
import re,html
def md(name):
    out=[]
    for s in (ROOT/name).read_text(encoding='utf8').splitlines():
        if not s.strip():continue
        tag='h3' if s.startswith('#') else 'p'
        val=html.escape(s.lstrip('#* '))
        val=re.sub(r'\[([^]]+)\]\((https?://[^)]+)\)',r'<a href="\2" target="_blank" rel="noreferrer">\1 ↗</a>',val)
        out.append(f'<{tag}>{val}</{tag}>')
    return ''.join(out)
def csv(k):
    return pd.read_csv(OUT/(k+'.csv'))
def records(a):
    return json.loads(a.to_json(orient='records',date_format='iso',double_precision=7))
def daily(a):
    return records(a.assign(date=a.index.strftime('%Y-%m-%d')))
def package():
    f=pd.read_parquet(OUT/'signals.parquet')
    a=pd.read_parquet(OUT/'analog_inputs.parquet')
    levels=pd.read_parquet(OUT/'levels.parquet')
    p,y=frames()
    d=f.join(a[a.columns.difference(f.columns)]).join(levels[['SPX','EPS','PE','VendorPE','Revenue','VIX']])
    raw=pd.read_parquet(P1/'output/macro_features_daily.parquet',columns=RAW)
    d=d.join(raw)
    w=sample(d.index);m=sample(d.index,'M')
    tables=['catalog_audit','index_audit','increments','models','events','event_checks','quarters','turns','alarms','unemployment_episodes','disagreement',
        'selection','leading','leading_delayed','compact_tests','divergence','analog_performance','sectors','small_models','quarter_replay','current_analogs']
    context={k:records(csv(k)) for k in tables}
    pred=pd.read_parquet(OUT/'predictions.parquet')
    context['pred']={}
    for (k,h),b in pred.groupby(['Target','H']):
        z=b.set_index('Date').drop(columns=['Target','H','End','Regime']).dropna(axis=1,how='all')
        context['pred'][k+str(h)]=json.loads(z.assign(date=z.index.strftime('%Y-%m-%d')).to_json(orient='values',date_format='iso',double_precision=7))
        context['pred'][k+str(h)].insert(0,z.columns.tolist()+['date'])
    context.update(days=daily(d),weeks=w.strftime('%Y-%m-%d').tolist(),months=m.strftime('%Y-%m-%d').tolist(),
        dims=DIMS,sectorsList=SECTORS,styles=STYLES,targets=TARGETS,units={k:unit(k) for k in y[21].columns},
        pub=PUB,groups=GROUPS,core=CORE,own=OWN,gaps=GAPS,raw=RAW,end=str(END.date()),year=C['first_forecast'],hs=C['horizons'],
        design=designs(),past={},future={})
    for h in C['horizons']:
        for dest,v in [('past',p),('future',y)]:
            part=v[h].loc[w.union(m)]
            context[dest][h]=daily(part)
    ev=pd.read_parquet(OUT/'event_ledger.parquet')
    ev=ev[(ev.Release>=f.index.min())&(ev.Release<=END)].copy()
    for k in ['Release','Period','Effective','Archive']:ev[k]=ev[k].dt.strftime('%Y-%m-%d')
    context['ledger']=records(ev)
    payload=json.dumps(context,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    src=(ROOT/'layout.html').read_text(encoding='utf8')
    src=src.replace('@@PLOT@@',get_plotlyjs()).replace('@@DATA@@',payload).replace('@@APP@@',(ROOT/'app.js').read_text(encoding='utf8'))
    for key,path in [('LIT','LITERATURE.md'),('PLAN','HYPOTHESES.md'),('METHOD','METHODS.md')]:src=src.replace('@@'+key+'@@',md(path))
    (OUT/'phase_ii_en.html').write_text(src,encoding='utf8')
    print('Offline report',len(src)//1000000,'MB')
def excel():
    tables=['increments','models','events','event_checks','disagreement','quarters','quarter_replay','leading','leading_delayed','compact_tests','turns','alarms','unemployment_episodes',
        'divergence','current_analogs','analog_performance','sectors','small_models','selection','index_audit','catalog_audit','economic_labels']
    t=csv('increments')
    frames={'Primary':t[t.Primary],'Guide':pd.DataFrame({'Conventions':(ROOT/'METHODS.md').read_text(encoding='utf8').splitlines()})}
    frames.update({name:csv(name) for name in tables})
    for k in ['signals','event_ledger','native_indices','levels']:
        a=pd.read_parquet(OUT/(k+'.parquet'))
        if k=='event_ledger':
            a=a[(a.Release<=END)|a.Release.isna()]
        else:a=a.rename_axis('Date').reset_index()
        frames[k]=a
    frames['Matrix']=csv('transmission').query("Period=='All'")
    for h in C['horizons']:
        a=pd.read_parquet(OUT/f'future{h}.parquet')
        frames['Targets'+str(h)]=a.loc[sample(a.index)].rename_axis('Date').reset_index()
    import xlsxwriter
    path=OUT/'phase_ii.xlsx'
    with xlsxwriter.Workbook(path.with_suffix('.tmp'),{'constant_memory':True,'strings_to_urls':False,'strings_to_formulas':False,'default_date_format':'yyyy-mm-dd'}) as book:
        title=book.add_format(dict(bold=True,font_color='white',bg_color='#10344A',valign='vcenter'))
        val=book.add_format(dict(num_format='0.0000;[Red](0.0000);0'))
        text=book.add_format({'text_wrap':True,'valign':'vcenter'})
        for k,a in frames.items():
            sh=book.add_worksheet(k);sh.freeze_panes(1,1);sh.hide_gridlines(2);sh.set_row(0,28);sh.set_zoom(85)
            sh.write_row(0,0,a.columns.tolist(),title)
            for j,v in enumerate(a.columns):
                sh.set_column(j,j,120 if k=='Guide' else min(58,max(14,len(v)+5,int(a[v].iloc[:50].astype(str).str.len().fillna(0).max())+2)))
            sh.autofilter(0,0,len(a),len(a.columns)-1)
            for i,row in enumerate(a.itertuples(index=False,name=None),1):
                if k=='Guide':sh.set_row(i,100)
                for j,v in enumerate(row):
                    if pd.isna(v):continue
                    sh.write(i,j,v,text if k=='Guide' else val if isinstance(v,float) else None)
    path.with_suffix('.tmp').replace(path)
    print('Workbook',len(frames),'sheets')
if __name__=='__main__':
    package()
    if '--html-only' not in sys.argv:excel()
