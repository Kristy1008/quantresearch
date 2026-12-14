from long_history import *
from history_forecast import REASONS,ERAS
from publish import tab
def array(frame,precision=7):
    return json.loads(frame.to_json(orient='values',double_precision=precision,date_format='iso'))
def include(d,data,dates):
    for k in ['history_metrics','history_single','history_coverage','history_maps','history_level_weights']:
        data[k]=tab(get(k))
    data['history_valuation']=tab(read('history_valuation'))
    data['history_regimes']=tab(read('history_regimes'))
    data['history_pairs']=tab(read('history_sector_values'))
    data['history_dates']=tab(read('history_sector_dates'))
    data['history_stats']=tab(get('history_sector_stats')[['Method','H','Sample','Code','Sector','N','Runs','Low','High','Mean','RunMean','RunWin']])
    d['longmethods']=LONG
    h=dict(hs=HORIZONS,windows=WINDOWS,targets=TARGETS,names=KEYS,groups=POOL,flags=REASONS,eras=ERAS,months=dates.get_indexer(at(dates)).tolist())
    training=read('history_training').sort_values('Fit')
    assert np.array_equal(training.Fit,np.arange(len(training)))
    data['training']=tab(training)
    weights=read('history_weights')
    h['coef']=[[] for _ in range(len(training))]
    for i,m,k,b,u,v in weights[['Fit','Model','Feature','Beta','Center','Scale']].itertuples(index=False,name=None):
        h['coef'][i].append([m,k,b,u,v])
    s=read('history_screen')
    assert np.array_equal(s.Fit,np.repeat(training.Fit,len(KEYS))) and np.array_equal(s.Term,np.tile(np.arange(len(KEYS)),len(training)))
    h['screen']=array(s[['N','Span','Score','Correlation','Near','ReasonID']],5)
    p=read('history_predictions')
    p['i']=dates.get_indexer(p.Date);p['j']=dates.get_indexer(p.End)
    h['paths']={'|'.join([t,str(steps),w]):array(v[['i','j','Fit','Actual','Base','Core','Screen','Clipped']],9)
                 for (t,steps,w),v in p.groupby(['Target','H','Window'],sort=False)}
    d['long']=h
def excel(t):
    scores=get('history_metrics')
    t['Long primary']=scores[scores.Primary]
    for k in ['history_metrics','history_cycles','history_single','history_coverage','history_level_weights','history_maps','history_sector_stats']:
        t[k]=get(k)
    for k in ['history_valuation','history_training','history_weights','history_regimes']:
        t[k]=read(k)
    log=read('history_training')
    sel=log.query("Window=='Expanding' and Target in ['PE','EPS','Price']")
    t['History screen sample']=sel.merge(read('history_screen'),on='Fit')
    paths=read('history_predictions')
    t['History index paths']=paths[paths.Target.isin(['PE','EPS','Price'])]
    t['History sector paths']=paths[paths.Window.eq('Expanding')&paths.Target.isin(SECT)]
