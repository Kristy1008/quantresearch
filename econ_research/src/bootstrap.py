"""First installation. Prioritize approved files and resume exact requests only."""
from base import *
from data_manager import identity,extract,effective
from terminal import Desktop,now
from sessions import trading_sessions
from release_alignment import snapshots
from archives import archive,download,tag,agency
import shutil,hashlib

GROUP={'CPI':'Price','Claims':'Labor','CoreCPI':'Price','CorePCE':'Price','GDP':'Output',
       'JoblessRate':'Labor','Manufacturing':'Survey','Payroll':'Labor','Sales':'Demand','Services':'Survey'}
MATCH=dict(Payroll='PAYEMS',JoblessRate='UNRATE',CPI='CPIAUCSL',CoreCPI='CPILFESL',Claims='ICSA',Sales='RSAFS',CorePCE='PCEPILFE')
FIELDS=['ACTUAL_RELEASE','ECO_RELEASE_DT']
POLL=['BN_SURVEY_MEDIAN','BN_SURVEY_NUMBER_OBSERVATIONS']
def store(q,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.partial')
    q.to_parquet(temp)
    temp.replace(path)

def import_snapshot():
    if (RAW/'events.parquet').exists():return
    home=os.getenv('ECON_DATA_HOME')
    candidate=Path(home).expanduser().resolve() if home else ROOT.parent/'econ_cache'
    if not home and not candidate.exists():return
    if not all((candidate/n).is_file() for n in ['raw/events.parquet','raw/gdp.parquet','raw/survey.parquet','raw/SPX.parquet','metadata/seed.csv']):
        raise SystemExit('The specified cache is incomplete. ECON_DATA_HOME must point to a v1 data directory.')
    for name in ['metadata','archive','inbox','raw']:
        files=sorted((candidate/name).rglob('*'),key=lambda p:p.name=='events.parquet')
        for p in files:
            if not p.is_file() or p.is_symlink() or p.suffix not in ['.csv','.json','.parquet']:continue
            if name=='metadata' and p.name!='seed.csv':continue
            dst=DATA/p.relative_to(candidate)
            if dst.exists():
                if dst.read_bytes()!=p.read_bytes():raise ValueError('Conflicting cache file '+p.name)
                continue
            dst.parent.mkdir(exist_ok=True,parents=True)
            temp=dst.with_suffix('.partial')
            shutil.copyfile(p,temp);temp.replace(dst)
    print('Restored the local cache. Original files are unchanged.')

def reference(data):
    q=data.dropna(subset=FIELDS).copy()
    q['Release']=pd.to_datetime(q.ECO_RELEASE_DT.astype('Int64').astype(str),format='%Y%m%d',errors='raise')
    return q.rename(columns={'date':'Period','ACTUAL_RELEASE':'Actual'})

def dated(d,r,ref,idx,end):
    k=r.Series
    d=d[['Period','Value','Available']].copy()
    correction=None
    if k=='ICSA' and ref is not None:
        b=ref[['Period','Release','Actual']].copy()
        b.Period+=pd.Timedelta(days=1)
        b=b[b.Period.isin(pd.to_datetime(['2017-03-18','2018-03-17']))].copy()
        b.Actual*=1000
        correction=b.set_index(['Period','Release']).index
        d=pd.concat([d,b.rename(columns={'Release':'Available','Actual':'Value'})]).drop_duplicates(['Period','Available'],keep='last')
    a=tag(d,r.Frequency,r.Source,idx,str(r.Start)[:10],end)
    a['Series']=k
    a['Correction']=False if correction is None else a.set_index(['Period','Available']).index.isin(correction)
    direct=(r.Source=='Bloomberg')|a.Correction
    a['ArchiveDate']=a.Available.where(~direct)
    a['AnnouncementDate']=a.Available.where(direct)
    a['BBGCalendarDate']=a.AnnouncementDate
    a['DateBasis']=np.select([direct,a.Kind.eq('Archive')],['Bloomberg release','Archive seed'],default='ALFRED vintage proxy')
    if ref is not None:
        p=ref.Period
        if r.Frequency=='M':p=p.dt.to_period('M').dt.start_time
        if k in ['ICSA','CCSA']:p=p+pd.Timedelta(days=1)
        calendar=ref.set_index(p).Release
        if calendar.index.duplicated().any():raise ValueError('Check the reference dates for '+k)
        mask=a.Kind=='First'
        a.loc[mask,'BBGCalendarDate']=a.loc[mask,'Period'].map(calendar)
        agree=~direct&a.Available.eq(a.BBGCalendarDate)
        a.loc[agree,'DateBasis']='ALFRED + Bloomberg agree'
        a.loc[agree,'AnnouncementDate']=a.loc[agree,'Available']
        a.loc[a.BBGCalendarDate.notna()&a.BBGCalendarDate.ne(a.Available),'DateBasis']='Different provider dates'
    for key,period,date,t in agency:
        if key!=k:continue
        m=(a.Period==period)&(a.Available==date)
        a.loc[m,'AnnouncementDate']=pd.Timestamp(date)
        a.loc[m,'DateBasis']='Agency checked'
        if t:a.loc[m,'TimeET']=t
    return a

def survey(r,base,bydate,ev,gdp,idx,end):
    k=r.Series[3:]
    v=reference(base).sort_values(['Release','Period']).reset_index(drop=True)
    v=v.rename(columns={POLL[0]:'Median',POLL[1]:'PollN'})
    z=bydate.set_index('date').reindex(v.Release)
    v['Matched']=np.isclose(v.Actual,z.ACTUAL_RELEASE)&np.isclose(v.Median,z.BN_SURVEY_MEDIAN)
    v['Archive']=pd.NaT
    if k=='GDP':v['Archive']=v.Period.dt.to_period('Q').dt.start_time.map(gdp.Available)
    if k in MATCH:
        first=ev[(ev.Series==MATCH[k])&(ev.Kind=='First')].set_index('Period').Available
        p=v.Period+pd.Timedelta(days=1) if k=='Claims' else v.Period.dt.to_period('M').dt.start_time
        v['Archive']=p.map(first)
    v['CalendarConflict']=v.Archive.notna()&v.Release.ne(v.Archive)
    v['Eligible']=v.Matched&~v.CalendarConflict&(v.PollN>=5)&(v.Release<=end)
    v.loc[v[v.Eligible].index[v[v.Eligible].Release.duplicated(keep='last')],'Eligible']=False
    v['Error']=v.Actual-v.Median
    v['Effective']=effective(v.Release,idx)
    return v[['Period','Release','Effective','Actual','Median','Error','PollN','Archive','CalendarConflict','Matched','Eligible']].assign(
        Series=k,Group=GROUP.get(k,'Other'),Ticker=r.Bloomberg,Direction=r.Direction,Z=np.nan,PriorSD=np.nan,Width=np.nan)

def collector(desk,folder,start,end):
    """Cache every exact response. A failed or empty initial request is held for review."""
    def request(ticker,fields,overrides=None):
        spec=dict(Ticker=ticker,Fields=fields,Overrides=overrides or {},Start=start,Through=end)
        path=folder/hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
        receipt=path.with_suffix('.json');file=path.with_suffix('.parquet')
        if receipt.exists():
            if json.loads(receipt.read_text())['Status']=='Saved':return pd.read_parquet(file)
            raise RuntimeError('Review held request '+receipt.name)
        print('Initial',ticker,fields,overrides or {},flush=True)
        rec=dict(**spec,Time=now(),Status='Failed')
        try:
            d=extract(desk.get([ticker],fields,start,end,overrides or {}),fields,start,end)
            if d.empty:
                rec['Status']='Empty'
                raise RuntimeError('Empty historical response for '+ticker)
            store(d,file);rec.update(Status='Saved',Rows=len(d))
            return d
        except KeyError:
            rec['Status']='Unsupported'
            raise
        finally:
            temp=receipt.with_suffix('.tmp');temp.write_text(json.dumps(rec));temp.replace(receipt)
    return request

def build(u,end,request,public):
    idx=trading_sessions(str(u.Start.min())[:10],end)
    calendar=pd.read_csv(IN/'calendars.csv').set_index('Series').DateCheckTicker.to_dict()
    polls={r.Bloomberg:r for r in u[u.Source.eq('Survey')].itertuples()}
    def rawref(t,surveys=False):
        # Reference-only history can predate availability of the poll fields.
        extra=POLL if surveys else []
        opt={'RELEASE_STAGE_OVERRIDE':'A'} if surveys and polls[t].Series=='EvtGDP' else {}
        return request(t,FIELDS+extra,opt)
    frames=[];events=[];receipts=[]
    for r in u.itertuples():
        k,t,f,o,s=identity(r)
        if s=='Survey':
            events.append(r)
        elif s=='ALFRED':
            frames.append(dated(public(r.PublicID),r,reference(rawref(calendar[k])) if k in calendar else None,idx,end))
        elif r.Field=='ACTUAL_RELEASE':
            rows=reference(rawref(t)).rename(columns={'Actual':'Value','Release':'Available'})
            frames.append(dated(rows,r,None,idx,end))
        else:
            rows=request(t,[f],json.loads(o))
            store(rows,RAW/(k+'.parquet'))
        receipts.append(dict(Series=k,Ticker=t,Field=f,Overrides=o,Source=s,Start=str(r.Start)[:10],Through=end,Time=now(),Status='Imported'))
    ev=pd.concat(frames,ignore_index=True)
    gd=public('GDPC1')
    gd=gd[gd.Available<=end]
    a,h,_=snapshots(gd,'Q',2)
    a['GDP']=100*((h[:,1]/h[:,0])**4-1)
    gdp=a.loc[a.NewPeriods>0,['LatestPeriod','Available','GDP']].set_index('LatestPeriod').dropna()
    ledgers=[]
    for r in events:
        opts=json.loads(r.Overrides)
        if r.Series=='EvtGDP':opts['RELEASE_STAGE_OVERRIDE']='A'
        check=request(r.Bloomberg,['ACTUAL_RELEASE','BN_SURVEY_MEDIAN'],opts)
        ledgers.append(survey(r,rawref(r.Bloomberg,True),check,ev,gdp,idx,end))
    store(gdp,RAW/'gdp.parquet')
    store(pd.concat(ledgers,ignore_index=True),RAW/'survey.parquet')
    pd.DataFrame(receipts).to_csv(META/'seed.csv',index=False)
    # The final file is also the completion marker.
    store(ev,RAW/'events.parquet')

def initialize(u,through,approved=False):
    folder=RAW/'initial'
    folder.mkdir(exist_ok=True)
    marker=folder/'scope.json'
    fingerprint=hashlib.sha256(u.to_csv(index=False).encode()).hexdigest()
    scope=dict(Universe=fingerprint,Start=str(u.Start.min())[:10],Through=through.date().isoformat())
    if marker.exists():
        previous=json.loads(marker.read_text())
        if previous['Universe']!=fingerprint:raise SystemExit('The initial universe changed. Review data/raw/initial/scope.json before resuming.')
        scope=previous
    start,end=scope['Start'],scope['Through']
    print(f'First installation or resume from {start} through {end}. See data/metadata/plan.csv.')
    print('ALFRED vintage histories, GDP and recession dates, plus Bloomberg market, earnings, release and survey histories.')
    print(f'{len(u)} streams plus date cross-checks. The default configuration uses fewer than 100 distinct Desktop requests.')
    if not approved:
        if not sys.stdin.isatty() or input('Type YES to approve the initial historical pull under your entitlements > ').strip()!='YES':
            raise SystemExit('No requests made. Restore an approved cache or authorize with --approved-initial.')
    original=pd.read_csv(IN/'universe.csv',keep_default_na=False)
    if set(map(identity,u.itertuples()))!=set(map(identity,original.itertuples())):
        raise SystemExit('Initialize the reviewed universe first. Add new series through incremental probes.')
    if not u.Approved.eq(1).all() or (u.Unit=='').any():raise SystemExit('Verify the approved universe and units first.')
    if not marker.exists():marker.write_text(json.dumps(scope))
    def public(s):
        path=folder/'alfred'/s
        if not (path/'manifest.json').exists():
            print('ALFRED',s,flush=True)
            download(s,start,end,path)
        return archive(s,path)[0]
    try:
        with Desktop() as desk:
            request=collector(desk,folder,start,end)
            request('SPX Index',['PX_LAST'],{})
            if not (RAW/'usrec.csv').exists():
                rec=pd.read_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id=USREC')
                rec.columns=['Date','USREC']
                rec[rec.Date<=end].to_csv(RAW/'usrec.csv',index=False)
            build(u,end,request,public)
    except (ModuleNotFoundError,ConnectionError) as e:
        raise SystemExit('Install the Desktop API, sign in to Bloomberg and check access to ALFRED. Completed requests are retained.') from e
