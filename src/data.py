"""Reconstruct archive states, including explicit missing entries and unchanged releases."""
import hashlib,zipfile
import numpy as np
from .settings import *
from .sessions import trading_sessions

def prices():
    sessions=trading_sessions(C['start'],C['as_of'])
    out={}
    for t in markets():
        p=RAW/(cachekey(t)+'.parquet')
        v=pd.read_parquet(p)
        x=pd.Series(v.PX_LAST.to_numpy(),index=pd.to_datetime(v.date))
        if t=='SPX Index' and len(x.loc[C['start']:C['as_of']].index.symmetric_difference(sessions)):
            raise ValueError("SPX calendar mismatch. Check closures or refresh prices.")
        out[t]=x.reindex(sessions)
        if out[t].isna().any() or (out[t]<=0).any(): raise ValueError(t+" incomplete closes")
    return pd.DataFrame(out)

def archive(s):
    path=RAW/'alfred'/s
    meta=json.loads((path/'manifest.json').read_text(encoding='utf8'))
    frames=[]
    import re
    attributes=''
    for entry in meta['Files']:
        file=path/(entry['file'] if isinstance(entry,dict) else entry)
        if isinstance(entry,dict) and hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('Corrupt archive '+s)
        with zipfile.ZipFile(file) as z:
            if "README.txt" in z.namelist():
                attributes=z.read("README.txt").decode("utf-8-sig")
            f=next(n for n in z.namelist() if n.endswith('.csv'))
            frames.append(pd.read_csv(z.open(f),na_values=['.'])[['period_start_date',s,'realtime_start_date']])
    ts=re.search(r'File Created: *([^\r\n]+)',attributes)
    if ts: meta['ArchiveCreated']=ts.group(1)
    units=re.search(r'\nUnits\s*\n(.*?)\nFrequency',attributes,re.S)
    if units:
        current=[q.strip().split('  ')[0] for q in units.group(1).splitlines() if 'Current' in q]
        if current:meta['Units']=current[-1]
    d=pd.concat(frames).drop_duplicates()
    d.columns=['Period','Value','Available']
    for k in ['Period','Available']: d[k]=pd.to_datetime(d[k])
    # Units in the respective vintage README histories. Normalize each event before replay.
    if s=="TOTALSL": d.loc[d.Available<'2025-02-07','Value']*=1000
    if s=="WRESBAL": d.loc[d.Available>='2025-11-13','Value']/=1000
    return d,meta

def bb(t):
    p=RAW/(cachekey(t)+'.parquet')
    m=json.loads(p.with_suffix('.json').read_text())
    d=pd.read_parquet(p).dropna(subset=['ACTUAL_RELEASE','ECO_RELEASE_DT'])
    return pd.DataFrame(dict(Period=pd.to_datetime(d.date),Value=d.ACTUAL_RELEASE,
            Available=pd.to_datetime(d.ECO_RELEASE_DT.astype(int).astype(str)))),m

def tag(d,freq,source,sessions):
    d=d.loc[(d.Available<=C['as_of']) & (d.Period>=C['start'])].sort_values(['Available','Period']).reset_index(drop=True)
    if d.empty or d.duplicated(['Period','Available']).any(): raise ValueError('Empty or conflicting period-vintage')
    if d.loc[d.Value.notna(),'Available'].lt(d.loc[d.Value.notna(),'Period'].dt.to_period(freq).dt.start_time).any():
        raise ValueError("Availability before reference period starts")
    valid=d.Value.notna()
    first=d.loc[valid].groupby('Period').Available.min()
    seed=source=='ALFRED' and (d.Available==d.Available.min()).sum()>1
    d['Kind']=np.select([~valid,(d.Available==d.Available.min()) & seed,d.Available==d.Period.map(first)],
                        ['Missing','Archive','First'],default='Revision')
    d['Vintage']=d.Available
    d['TimeET']=pd.NA
    pos=sessions.searchsorted(d.Available,side="right")
    d['Effective']=sessions.append(pd.DatetimeIndex([pd.NaT]))[pos]
    return d

def events(cat,sessions):
    allrows,meta=[],[]
    for r in cat.itertuples():
        d,m=archive(r.PublicID) if r.Source=='ALFRED' else bb(r.Bloomberg)
        if m.get('Frequency') and not m['Frequency'].startswith(dict(D='Daily',W='Weekly',M='Monthly',Q='Quarterly')[r.Frequency]):
            raise ValueError('Frequency mismatch '+r.Series)
        d=tag(d,r.Frequency,r.Source,sessions)
        d['Series']=r.Series
        allrows.append(d)
        first=d[d.Kind=='First']
        lag=first.Available-first.Period.dt.to_period(r.Frequency).dt.end_time.dt.normalize()
        if r.Frequency=='W': lag=first.Available-first.Period
        meta.append(dict(Series=r.Series,DateRetrieved=m.get('Downloaded',m.get('RequestedAsOf',m.get('downloaded'))),
            ArchiveCreated=m.get('ArchiveCreated'),SourceRef=m.get('SourceURL',m.get('ticker')),SourceUnit=m.get('Units',r.Unit),
            FromDate=d.Available.min(),Through=d.Available.max(),FirstPrints=len(first),
            MedianLagDays=lag.dt.days.median(),RevisedShare=first.Period.isin(d[d.Kind=='Revision'].Period).mean() if r.Source=='ALFRED' else np.nan,
            MissingMarks=(d.Kind=='Missing').sum(),DistinctVintages=d.Available.nunique()))
    ev=pd.concat(allrows,ignore_index=True)
    meta=cat.reset_index(drop=True).merge(pd.DataFrame(meta),on='Series')
    return ev,meta

def snapshots(d,freq,depth):
    """Return complete known trailing grids, old-period updates first for the change bridge."""
    d=d.sort_values(['Available','Period']).reset_index(drop=True)
    p=d.Period.dt.to_period(freq).array.asi8
    ords=p-p.min()+depth
    x=d.Value.to_numpy(dtype=float)
    hist=np.full(ords.max()+1,np.nan)
    last=-1
    state=[]; log=[]; intermediate=[]
    for date,idx in d.groupby('Available',sort=True).indices.items():
        valid=idx[np.isfinite(x[idx])]
        if not len(valid) and last<0: continue
        old=idx[ords[idx]<=last]
        prev=hist[last]
        hist[ords[old]]=x[old]
        rev=hist[last-depth+1:last+1].copy() if last>=0 else np.full(depth,np.nan)
        hist[ords[idx]]=x[idx]
        fresh=valid[ords[valid]>last]
        initial=last<0 and len(valid)>1
        if len(fresh):
            last=ords[fresh[-1]]
            period=d.Period.iat[fresh[-1]]
            updated=date
        log.append((date,period,updated,len(fresh) if not initial else 0,len(old),
                    bool(len(fresh) and prev==hist[last]),initial))
        state.append(hist[last-depth+1:last+1].copy())
        intermediate.append(rev)
    info=pd.DataFrame(log,columns=['Available','LatestPeriod','LastNew','NewPeriods','OldEdits','Unchanged','Seed'])
    return info,np.array(state),np.array(intermediate)

def gdp():
    d=tag(archive("GDPC1")[0],"Q","ALFRED",trading_sessions(C['start'],C['as_of']))
    a,h,_=snapshots(d,'Q',2)
    a['GDP']=100*((h[:,1]/h[:,0])**4-1)
    return a.loc[a.NewPeriods>0,['LatestPeriod','Available','GDP']].set_index('LatestPeriod').dropna()

def crosscheck(ev,cat):
    checks=[]
    for r in cat.itertuples():
        s,t=r.Series,getattr(r,'DateCheckTicker','')
        if not t: continue
        if s not in set(ev.Series): continue
        a=ev[(ev.Series==s)&(ev.Kind=='First')].set_index('Period')
        b,_=bb(t)
        if s in ['ICSA','CCSA']: b.Period+=pd.Timedelta(days=1)
        elif r.Frequency=='M': b.Period=b.Period.dt.to_period('M').dt.start_time
        j=a.join(b.set_index('Period'),how='inner',rsuffix='_BB')
        equal=(j.Value/(1000 if s=='ICSA' else 1)).round(5).eq(j.Value_BB.round(5)).mean() if s in ['ICSA','UNRATE'] else np.nan
        checks.append(dict(Series=s,Ticker=t,Pairs=len(j),DateMatch=(j.Available==j.Available_BB).mean(),
            EarlierArchive=(j.Available<j.Available_BB).sum(),LaterArchive=(j.Available>j.Available_BB).sum(),MaxAbsLag=(j.Available-j.Available_BB).dt.days.abs().max(),ComparableValueMatch=equal))
        j.to_csv(OUT/(s+'_date_check.csv'))
    return pd.DataFrame(checks)
