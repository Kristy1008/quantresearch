"""Separate release-date robustness panel with explicit Bloomberg period, date and actual pairs only."""
from .features import panel
from .data import bb,tag,prices
from .validation import *

def run(px):
    cat=catalog()
    if 'BBTestTransform' not in cat or ((cat.Core==1)&(cat.BBTestTransform!='')).sum()<2:
        for file in ['bloomberg_only.csv','bloomberg_only_events.csv','bloomberg_only_factors.parquet','bloomberg_only_predictions.parquet']:
            (OUT/file).unlink(missing_ok=True)
        (PROC/'bloomberg_only_events.parquet').unlink(missing_ok=True)
        return
    t=cat[(cat.Core==1)&(cat.BBTestTransform!='')].copy()
    if len(t)<2:return
    t['Transform']=t.BBTestTransform
    t['Unit']=t.BBTestUnit
    t['Allowed']='auto'
    events=[]
    for r in t.itertuples():
        ticker=r.Bloomberg if r.Source=='Bloomberg' else r.DateCheckTicker
        if not ticker or not r.BBTestUnit:raise ValueError(r.Series+' lacks a date-tested ticker or unit')
        rows,_=bb(ticker)
        d=tag(rows,r.Frequency,'Bloomberg',px.index)
        if d.Period.duplicated().any() or d.Available.isna().any():raise ValueError(ticker+' invalid release pairs')
        events.append(d.assign(Series=r.Series,Ticker=ticker,Unit=r.Unit))
    ev=pd.concat(events,ignore_index=True)
    ev.to_parquet(PROC/'bloomberg_only_events.parquet')
    ev[['Ticker','Period','Available','Effective','Value','Unit']].rename(columns={'Available':'ECO_RELEASE_DT','Value':'ACTUAL_RELEASE'}).to_csv(OUT/'bloomberg_only_events.csv',index=False)
    x,defs,log,bridge=panel(t,ev,px.index)
    idx=x.index; months=endrows(idx); results=[]; forecasts=[]; reads=[]
    p=px[C['target']]
    if C['relative_to']: p=p/px[C['relative_to']]
    labels=returns(p,C['primary'])
    for yr in range(C['validation'],idx[-1].year+1):
        ix=np.where(idx.year==yr)[0]
        tr=x.loc[months[months.year<yr][-C['window']:]]
        sets,_,_=select(tr,defs,log,yr)
        fit=Fit(tr,defs,sets['State'])
        a=fit.score(x.iloc[:ix[-1]+1])
        ew=a[['EW_'+g for g in fit.groups]]
        frozen=ew.reindex(months[months<=a.index[-1]]).reindex(a.index,method='ffill').fillna(0)
        reads.append(ew.iloc[ix])
        h=C['primary']
        train=training(idx,ix[0],h)
        b=ix[ix+h<len(idx)]
        if yr<C['test']: b=b[idx[b+h].year<C['test']]
        if not len(b):continue
        y=labels.iloc[train].values
        record=dict(Actual=labels.iloc[b],Mean=y.mean(),Sample='Test' if yr>=C['test'] else 'Validation')
        for name,arr in [('Daily EW',ew),('Month end EW',frozen),('Group PCA',a[['PC1_'+g for g in fit.groups]])]:
            record[name]=ridge(arr.values[train],arr.values[b],y)
        forecasts.append(pd.DataFrame(record))
    sc=pd.concat(reads); pred=pd.concat(forecasts)
    sc.to_parquet(OUT/'bloomberg_only_factors.parquet')
    pred.to_parquet(OUT/'bloomberg_only_predictions.parquet')
    for sample,g in pred.groupby('Sample'):
        for key in ['Daily EW','Month end EW','Group PCA']:
            stats=metrics(g.Actual.values,g[key].values,g.Mean.values,C['primary'])
            results.append(dict(Sample=sample,Method=key,Horizon=C['primary'],Tickers=len(t),ReleasePairs=len(ev),
                NewShare=g.index.isin(ev.Effective).mean(),**stats))
    out=pd.DataFrame(results)
    out['Q']=out.groupby('Sample').P.transform(lambda p:false_discovery_control(p.values))
    out.to_csv(OUT/'bloomberg_only.csv',index=False)
    print('Bloomberg actual-release check',len(t),len(ev),flush=True)

if __name__=='__main__':run(prices())
