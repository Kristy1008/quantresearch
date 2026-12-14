"""Incremental, range-aware collection. Research reads immutable data and dated chunks."""
from base import *
from sessions import trading_sessions
from terminal import Desktop,now
import hashlib
def identity(r):
    return (r.Series,r.Bloomberg or getattr(r,'PublicID','') or r.Series,r.Field,json.dumps(json.loads(r.Overrides or '{}'),sort_keys=True),r.Source)

def complete_day():
    dt=pd.Timestamp.now(tz='America/New_York')
    d=dt.tz_localize(None).normalize()
    if dt.hour<19:d-=pd.Timedelta(days=1)
    return trading_sessions(d-pd.Timedelta(days=14),d)[-1]

def history():
    p=META/'seed.csv'
    a=pd.read_csv(p,keep_default_na=False).to_dict('records') if p.exists() else []
    for path in sorted((RAW/'increments').glob('*/*.json')):
        a.append(json.loads(path.read_text(encoding='utf8')))
    return a

def plan(u,end,entries=None):
    entries=history() if entries is None else entries
    rows=[]
    for r in u.itertuples():
        k,t,f,o,s=identity(r)
        same=[v for v in entries if (v['Series'],v['Ticker'],v['Field'],json.dumps(json.loads(v['Overrides'] or '{}'),sort_keys=True),v['Source'])==(k,t,f,o,s)]
        done=[v for v in same if v['Status'] in ('Imported','Saved','Empty')]
        start=pd.Timestamp(r.Start)
        stop=end
        for v in sorted(done,key=lambda item:item['Start']):
            left,right=pd.Timestamp(v['Start']),pd.Timestamp(v['Through'])
            if left>start:
                if len(trading_sessions(start,left-pd.Timedelta(days=1))):
                    stop=min(stop,left-pd.Timedelta(days=1));break
                start=left
            if start<=right:start=right+pd.Timedelta(days=1)
        last=start-pd.Timedelta(days=1)
        status='Append'
        if start>stop:status='Covered'
        elif not len(trading_sessions(start,stop)):status='Closed'
        elif any(v['Status'] in ('Unsupported','Failed') and pd.Timestamp(v['Through'])>=last for v in same):status='Review failure'
        elif any(v['Status']=='Probe' for v in same) and (not r.Approved or not r.Unit):status='Verify sample and units'
        elif not done and not any(v['Status']=='Probe' for v in same):status='Probe'
        elif not r.Approved or not r.Unit or (stop-start).days>=C['limits']['batch_days']:status='Approval required'
        if status=='Append' and s=='Bloomberg' and 'ACTUAL_RELEASE' not in f:
            sessions=trading_sessions(start,stop)
            start,stop=sessions[0],sessions[-1]
        rows.append(dict(Series=k,Ticker=t,Field=f,Overrides=o,Source=s,Start=start.date().isoformat(),Through=stop.date().isoformat(),Status=status))
    return pd.DataFrame(rows)

def extract(messages,fields,start,end):
    data=[]
    for msg in messages:
        q=msg.get('securityData',{})
        if msg.get('responseError') or q.get('securityError') or q.get('fieldExceptions'):raise KeyError('Vendor exception')
        if 'fieldData' not in q:raise ValueError('Unknown response')
        data.extend(q['fieldData'])
    a=pd.DataFrame(data)
    if a.empty:return a
    a.date=pd.to_datetime(a.date)
    if a.date.duplicated().any() or not a.date.between(start,end).all():raise ValueError('Duplicate or out-of-window vendor dates')
    if set(fields)-set(a):raise KeyError('Requested fields absent')
    for k in fields:a[k]=pd.to_numeric(a[k],errors='raise')
    if not a[fields].notna().any().any():return a.iloc[:0]
    return a

def public_delta(r,start,end):
    """Ask for only new and revised ALFRED observations by vintage. No key is logged."""
    import requests
    if not os.getenv('FRED_API_KEY'):
        from archives import download,archive
        dest=RAW/'alfred_delta'/r.Series/(start+'_'+end)
        if not (dest/'manifest.json').exists():
            if not download(r.PublicID,start,end,dest,delta=str(r.Start)[:10]):return pd.DataFrame()
        d=archive(r.PublicID,dest)[0]
        return d[d.Available.between(start,end)].assign(Series=r.Series)
    key=os.environ['FRED_API_KEY']
    prefix='https://api.stlouisfed.org/fred/series/'
    def get(path,**kwargs):
        v=requests.get(prefix+path,params=dict(series_id=r.PublicID,api_key=key,file_type='json',**kwargs),timeout=35)
        if v.status_code!=200:raise RuntimeError('Vintage service error')
        return v.json()
    ds=get('vintagedates',realtime_start=start,realtime_end=end)['vintage_dates']
    if not ds:return pd.DataFrame()
    prior=(pd.Timestamp(start)-pd.Timedelta(days=1)).date().isoformat()
    z=get('observations',output_type=3,vintage_dates=','.join([prior]+ds),observation_start=str(r.Start)[:10])
    if int(z['count'])>len(z['observations']):raise ValueError('Incomplete vintage response')
    events=[]
    for row in z['observations']:
        for name,value in row.items():
            if name=='date':continue
            d=pd.to_datetime(name[-8:],format='%Y%m%d',errors='raise')
            if d>=pd.Timestamp(start) and d<=pd.Timestamp(end):
                events.append((r.Series,pd.Timestamp(row['date']),d,np.nan if value=='.' else float(value)))
    d=pd.DataFrame(events,columns=['Series','Period','Available','Value'])
    if len(d) and r.PublicID=='WRESBAL':d.loc[d.Available>='2025-11-13','Value']/=1000
    if len(d) and r.PublicID=='TOTALSL':d.loc[d.Available<'2025-02-07','Value']*=1000
    return d

def persist(v,a,status):
    dest=RAW/'increments'/v['Series'];dest.mkdir(parents=True,exist_ok=True)
    rec={**v,'Status':status,'Time':now(),'Rows':len(a)}
    name=v['Start']+'_'+v['Through']+'_'+status+'_'+hashlib.sha256(rec['Time'].encode()).hexdigest()[:12]
    path=dest/name
    if not a.empty:a.to_parquet(path.with_suffix('.parquet'),index=False)
    path.with_suffix('.tmp').write_text(json.dumps(rec),encoding='utf8')
    path.with_suffix('.tmp').rename(path.with_suffix('.json'))

def acquire(u,p,client=Desktop):
    from contextlib import ExitStack
    desk=None;unavailable=False;calls=0
    index=u.set_index('Series',drop=False)
    with ExitStack() as stack:
        for v in p[p.Status.isin(['Append','Probe'])].to_dict('records'):
            r=index.loc[v['Series']]
            probe=v['Status']=='Probe'
            if probe:v['Start']=max(pd.Timestamp(v['Start']),pd.Timestamp(v['Through'])-pd.Timedelta(days=6)).date().isoformat()
            start,end=v['Start'],v['Through']
            if calls>=C['limits']['max_requests']:break
            try:
                if r.Source=='ALFRED':
                    data=public_delta(r,start,end)
                else:
                    if unavailable:continue
                    if desk is None:
                        try:desk=stack.enter_context(client())
                        except Exception:
                            unavailable=True
                            print('Bloomberg unavailable. Cache retained.');continue
                    fields=v['Field'].split(',')
                    calls+=1
                    opts=json.loads(v['Overrides'])
                    ref_opts={'RELEASE_STAGE_OVERRIDE':'A'} if r.Series=='EvtGDP' else {}
                    data=extract(desk.get([v['Ticker']],fields,start,end,{**opts,**ref_opts}),fields,start,end)
                    if not data.empty and 'ACTUAL_RELEASE' in fields:
                        # Match against reference-period records only after a release arrives.
                        lo=(pd.Timestamp(start)-pd.Timedelta(days={'W':30,'M':95,'Q':160}.get(r.Frequency,160))).date().isoformat()
                        additional=['ACTUAL_RELEASE','ECO_RELEASE_DT']+(['BN_SURVEY_MEDIAN'] if r.Source=='Survey' else [])
                        calls+=1
                        b=extract(desk.get([v['Ticker']],additional,lo,end,ref_opts),additional,lo,end)
                        if b.empty:raise ValueError('Missing reference period')
                        b['Release']=pd.to_datetime(b.ECO_RELEASE_DT.astype('Int64').astype(str),errors='coerce')
                        b=b.dropna(subset=['Release']).drop_duplicates('Release',keep='last').set_index('Release')
                        check=b.reindex(data.date)
                        if not np.isclose(data.ACTUAL_RELEASE,check.ACTUAL_RELEASE).all():raise ValueError('Conflicting release records')
                        if r.Source=='Survey' and not np.isclose(data.BN_SURVEY_MEDIAN,check.BN_SURVEY_MEDIAN,equal_nan=True).all():raise ValueError('Poll mismatch')
                        data['Period']=check.date.values
                status='Probe' if probe and len(data) else 'Saved' if len(data) else 'Empty' if not probe else 'Unsupported'
                persist(v,data,status)
            except Exception as exc:
                print(v['Series'],type(exc).__name__,'review request ledger before retry')
                persist(v,pd.DataFrame(),'Unsupported' if isinstance(exc,KeyError) else 'Failed')
    print('Bloomberg calls',calls)

def chunks(k):
    for p in sorted((RAW/'increments'/k).glob('*.json')):
        if json.loads(p.read_text())['Status']=='Saved':yield pd.read_parquet(p.with_suffix('.parquet'))

def vendor(k):
    path=RAW/(k+'.parquet')
    parts=([pd.read_parquet(path)] if path.exists() else [])+list(chunks(k))
    if not parts:return pd.DataFrame()
    q=pd.concat(parts,ignore_index=True)
    q.date=pd.to_datetime(q.date)
    if q.date.duplicated().any():raise ValueError('Duplicate market keys '+k)
    return q.sort_values('date')

def effective(d,idx):
    return idx.append(pd.DatetimeIndex([pd.NaT]))[idx.searchsorted(pd.to_datetime(d),side='right')]

def prepare(u):
    if not (RAW/'events.parquet').exists():raise FileNotFoundError('Restore the approved data snapshot. See README.md.')
    price=vendor('SPX').dropna(subset=['PX_LAST'])
    idx=trading_sessions(price.date.min(),price.date.max())
    if not idx.isin(price.date).all():raise ValueError('Missing SPX session. Inspect the cache before running research.')
    ev=pd.read_parquet(RAW/'events.parquet');ledger=pd.read_parquet(RAW/'survey.parquet')
    market=pd.DataFrame(index=idx);catalog=[];h=history()
    for r in u.itertuples():
        k=r.Series
        loc='data/raw/'+k+'.parquet'
        if r.Source=='Survey':
            loc='data/raw/survey.parquet'
            for a in chunks(k):
                b=pd.DataFrame(dict(Series=k[3:],Ticker=r.Bloomberg,Period=a.Period,Release=a.date,Actual=a.ACTUAL_RELEASE,Median=a.BN_SURVEY_MEDIAN,PollN=a.BN_SURVEY_NUMBER_OBSERVATIONS,Direction=r.Direction,Matched=True,CalendarConflict=False))
                b['Error']=b.Actual-b.Median;b['Eligible']=(b.PollN>=5)&b.Error.notna()
                ledger=pd.concat([ledger,b],ignore_index=True)
            obs=ledger.loc[ledger.Series==k[3:],'Release']
        elif r.Type in ('Market','Surprise','Target'):
            a=vendor(k)
            if a.empty:continue
            y=a.set_index('date')[r.Field].dropna()
            if r.Type=='Surprise':
                lag=32 if r.Frequency=='M' else 1
                market[k]=y.reindex(idx-pd.Timedelta(days=lag),method='ffill',tolerance=pd.Timedelta(days=65 if lag==32 else 40)).values
            else:market[k]=y.reindex(idx)
            obs=y.index
        else:
            loc='data/raw/events.parquet'
            for a in chunks(k):
                if r.Source=='ALFRED':
                    a['DateBasis']='ALFRED vintage proxy';a['ArchiveDate']=a.Available
                else:
                    a=pd.DataFrame(dict(Series=k,Available=a.date,Period=a.Period,Value=a.ACTUAL_RELEASE,AnnouncementDate=a.date,BBGCalendarDate=a.date,DateBasis='Bloomberg release'))
                a['Vintage']=a.Available;a['Kind']='First'
                ev=pd.concat([ev,a],ignore_index=True)
            obs=ev.loc[ev.Series==k,'Available']
        if len(obs)==0:continue
        hs=[i for i in h if i['Series']==k]
        catalog.append(dict(**r._asdict(),Path=loc,First=min(pd.Series(obs).dropna(),default=pd.NaT),Latest=max(pd.Series(obs).dropna(),default=pd.NaT),
               Timestamp=hs[-1]['Time'] if hs else '',Status=hs[-1]['Status'] if hs else 'Local',Through=hs[-1]['Through'] if hs else ''))
    if 'SPX' not in market:raise ValueError('Enable the SPX trading calendar')
    # Optional approved dated deliveries for revised public histories or backfills.
    for path in sorted((DATA/'inbox').glob('*.parquet')):
        a=pd.read_parquet(path)
        if not {'Series','Period','Available','Value','DateBasis'}<=set(a):raise ValueError('Incomplete dated delivery')
        a['Kind']='First';a['Vintage']=a.Available
        ev=pd.concat([ev,a],ignore_index=True)
    ev=ev[ev.Series.isin(u.Series)].sort_values(['Series','Available','Period'])
    keys=['Series','Period','Available']
    dup=ev[ev.duplicated(keys,keep=False)]
    if not dup.empty and (dup.groupby(keys).Value.nunique(dropna=False)>1).any():raise ValueError('Conflicting vintage records')
    ev=ev.drop_duplicates(keys)
    ev.loc[ev.duplicated(['Series','Period']) & ev.Kind.eq('First'),'Kind']='Revision'
    ev.loc[ev.Value.isna(),'Kind']='Missing'
    ev['Effective']=effective(ev.Available,idx)
    ledger=ledger[('Evt'+ledger.Series).isin(u.Series)].sort_values('Release')
    # Repeat the archive cross-check when public changes arrive after a survey.
    from bootstrap import MATCH,GROUP
    for key,series in MATCH.items():
        mask=ledger.Series.eq(key)
        if not mask.any():continue
        first=ev[(ev.Series==series)&ev.Kind.eq('First')].set_index('Period').Available
        p=ledger.loc[mask,'Period']
        periods=p+pd.Timedelta(days=1) if key=='Claims' else p.dt.to_period('M').dt.start_time
        archive=periods.map(first)
        ledger.loc[mask,'Archive']=archive.combine_first(ledger.loc[mask,'Archive'])
    ledger['Group']=ledger.Group.fillna(ledger.Series.map(GROUP))
    ledger['CalendarConflict']=ledger.Archive.notna()&ledger.Archive.ne(ledger.Release)
    ledger['Eligible']&=~ledger.CalendarConflict
    ledger.loc[~ledger.Eligible,['PriorSD','Z']]=np.nan
    if ledger.loc[ledger.Eligible].duplicated(['Series','Release']).any():raise ValueError('Duplicate release')
    ledger['Effective']=effective(ledger.Release,idx)
    for k,b in ledger[ledger.Eligible].groupby('Series'):
        prior=b.Error.shift().rolling(60,min_periods=16).std()
        ledger.loc[b.index,'PriorSD']=prior
        ledger.loc[b.index,'Z']=(b.Direction*b.Error/prior.where(prior>0)).clip(-4,4)
    for k,z in [('market',market),('events',ev),('survey',ledger),('gdp',pd.read_parquet(RAW/'gdp.parquet'))]:
        p=PROC/(k+'.parquet');z.to_parquet(p.with_suffix('.tmp'));p.with_suffix('.tmp').replace(p)
    cat=pd.DataFrame(catalog).drop(columns='Index')
    # Refresh as-of coverage after adding separately delivered public vintages.
    extent=ev.groupby('Series').Available.agg(['min','max'])
    for j,s in cat.Series.items():
        if s in extent.index:
            cat.loc[j,'First']=extent.at[s,'min'];cat.loc[j,'Latest']=extent.at[s,'max']
    from release_alignment import snapshots,align
    inputs={}
    for r in cat[cat.Type!='Target'].itertuples():
        if r.Source=='Survey':
            a=ledger[(ledger.Series==r.Series[3:])&ledger.Eligible&ledger.Z.notna()].groupby('Release').Z.mean()
            if not len(a):continue
            days=pd.date_range(min(a.index.min(),idx[0]),idx[-1])
            inputs[r.Series]=a.reindex(days).rolling(60,min_periods=1).mean().shift().reindex(idx)
        elif r.Series in market:inputs[r.Series]=market[r.Series]
        else:
            part=ev[ev.Series==r.Series]
            if part.empty:continue
            info,grid,_=snapshots(part,r.Frequency,2)
            inputs[r.Series]=align(info,pd.DataFrame({'x':grid[:,-1]}),idx,int(float(r.MaxAgeDays))).x
    panel=pd.DataFrame(inputs,index=idx)
    panel.to_parquet(PROC/'econ_data_daily.parquet')
    panel.to_parquet(OUT/'econ_data_daily.parquet')
    cat['FirstUsable']=cat.Series.map(panel.apply(lambda a:a.first_valid_index()))
    cat['LastUsable']=cat.Series.map(panel.apply(lambda a:a.last_valid_index()))
    cat.to_csv(META/'manifest.csv',index=False)
    pd.DataFrame(h).to_csv(META/'requests.csv',index=False)
    print('Processed',len(idx),'sessions through',idx[-1].date(),len(cat),'active streams')
