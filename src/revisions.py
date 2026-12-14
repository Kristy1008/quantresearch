"""Counterfactual substitution of subsequent revisions. Never used in forecast code."""
from .features import transform,snapshots
from .sensitivity import readings
from .settings import *
import numpy as np

def revised_history(ev,cat,x,fit,dates,through):
    out=x.loc[dates,fit.cols].copy()
    groups={s:d for s,d in ev[ev.Available<=through].groupby('Series')}
    for f in fit.cols:
        s=fit.d.at[f,'Series']; r=cat.loc[s]
        if r.Source!='ALFRED':continue
        d=groups[s].sort_values(['Available','Period'])
        depth=C['windows'][r.Frequency][-1]*4+1
        info,h,_=snapshots(d,r.Frequency,depth)
        pos=pd.DatetimeIndex(info.Available).searchsorted(dates,side='left')-1
        latest=d.drop_duplicates('Period',keep='last').set_index('Period').Value
        latest.index=latest.index.to_period(r.Frequency).asi8
        p=info.LatestPeriod.iloc[np.maximum(pos,0)].dt.to_period(r.Frequency).array.asi8
        grid=p[:,None]-np.arange(depth-1,-1,-1)
        raw=latest.reindex(grid.ravel()).to_numpy(copy=True).reshape(grid.shape)
        # Keep gaps and original staleness. Never introduce a later native period or fill old holes.
        raw[~np.isfinite(h[np.maximum(pos,0)])]=np.nan
        with np.errstate(invalid='ignore',divide='ignore'):
            vals,_=transform(r,raw)
        vals.index=dates
        out[f]=np.where(out[f].notna()&np.isfinite(vals[f]),vals[f],out[f])
    return out

def vintage_effect(r,x,defs):
    if not {2025,2026}.issubset(r['fits']):return pd.DataFrame()
    a=r['fits'][2025]; dates=x.loc[:'2024-12-31'].groupby(lambda t:t.to_period('M')).tail(1).tail(C['window']).index
    new=revised_history(pd.read_parquet(PROC/'events.parquet'),catalog(),x,a,dates,'2025-12-31')
    base=a.score(x.loc[dates])
    alt=a.score(new)
    rows=[]
    for g in a.vectors:
        for pc in [0,1]:
            k=('EW' if pc==0 else 'PC1')+'_'+g
            rows.append(readings(base[k],alt[k],dict(Experiment='Later data only',Group=g,From=2024,To=2025,PC=pc,Matched=pc)))
    (new-x.loc[dates,a.cols]).to_csv(OUT/'subsequent_revision_deltas.csv')
    return pd.DataFrame(rows)
