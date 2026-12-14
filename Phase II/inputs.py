"""As-of information set and explicitly dated release surprises."""
from common import *

def align(x,idx,age=35,delay=0):
    # No same-close credit. Deduct an extra buffer for month-labelled Citi inflation.
    source=x.dropna().sort_index()
    at=idx-pd.Timedelta(days=1+delay)
    return pd.Series(source.reindex(at,method='ffill',tolerance=pd.Timedelta(days=age)).values,index=idx)

def audit():
    rows=[]
    for k,r in series().iterrows():
        m=json.loads((DATA/(k+'.json')).read_text())
        if m['ticker']!=r.Ticker or m['through']<C['through']:raise ValueError('Refresh '+k)
        md=m['reference']
        data=load(k) if m['rows'] else pd.DataFrame()
        v=data.get('ACTUAL_RELEASE' if r.Type=='event' else 'PX_LAST',pd.Series(dtype=float)).dropna()
        rows.append(dict(ID=k,Ticker=r.Ticker,Group=r.Group,Type=r.Type,Unit=r.Unit,Description=md.get('LONG_COMP_NAME'),
            Source=md.get('INDX_SOURCE'),Status='History returned' if len(v) else str((m.get('securityError') or {}).get('category','No data')),
            First=v.index.min(),Last=v.index.max(),Rows=len(v),MedianGapDays=v.index.to_series().diff().dt.days.median() if len(v) else np.nan,
            Fields=', '.join(m['fields']),Overrides=str(m.get('overrides',{})),Retrieved=m['time']))
    return pd.DataFrame(rows)

def releases(idx):
    source=pd.read_parquet(P1/'data/processed/events.parquet')
    frames=[]
    for k,r in series().query("Type=='event'").iterrows():
        v=load(k).reset_index().rename(columns={'date':'Period','ACTUAL_RELEASE':'Actual','BN_SURVEY_MEDIAN':'Median',
          'BN_SURVEY_NUMBER_OBSERVATIONS':'PollN','BN_SURVEY_HIGH':'High','BN_SURVEY_LOW':'Low'})
        v['Release']=pd.to_datetime(v.ECO_RELEASE_DT.astype('Int64').astype('str'),errors='coerce')
        v=v.sort_values(['Release','Period']).reset_index(drop=True)
        check=load(k+'_bydate').reindex(v.Release)
        v['Matched']=np.isclose(v.Actual,check.ACTUAL_RELEASE)&np.isclose(v.Median,check.BN_SURVEY_MEDIAN)
        public=dict(Payroll='PAYEMS',JoblessRate='UNRATE',CPI='CPIAUCSL',CoreCPI='CPILFESL',Claims='ICSA',Sales='RSAFS',CorePCE='PCEPILFE')
        key=v.Period.dt.to_period('M').dt.start_time
        if k=='GDP':
            key=v.Period.dt.to_period('Q').dt.start_time
            v['Archive']=key.map(pd.read_parquet(P1/'data/processed/gdp.parquet').Available)
        elif k in public:
            a=source[(source.Series==public[k])&(source.Kind=='First')].set_index('Period').Available
            v['Archive']=(v.Period+pd.Timedelta(days=1) if k=='Claims' else key).map(a)
        else:v['Archive']=pd.NaT
        v['CalendarConflict']=v.Archive.notna()&v.Release.ne(v.Archive)
        v['Eligible']=v.Matched&~v.CalendarConflict&(v.PollN>=5)&(v.Release<=END)
        v['Ticker']=r.Ticker;v['Series']=k;v['Group']=r.Group
        v['Direction']=-1 if k in ['Claims','JoblessRate'] else 1
        v['Error']=v.Actual-v.Median
        # At most one event vote per series/date, using the latest matching period.
        v.loc[v.Eligible&v.loc[v.Eligible,'Release'].duplicated(keep='last').reindex(v.index,fill_value=False),'Eligible']=False
        u=v.loc[v.Eligible]
        past=u.Error.shift().rolling(60,min_periods=16).std()
        v['PriorSD']=past
        v['Z']=(v.Direction*v.Error/v.PriorSD.where(v.PriorSD>0)).clip(-4,4)
        v['Width']=(v.High-v.Low)/v.PriorSD.where(v.PriorSD>0)
        v['Effective']=idx.append(pd.DatetimeIndex([pd.NaT]))[idx.searchsorted(v.Release,side='right')]
        frames.append(v[['Series','Ticker','Group','Period','Release','Effective','Actual','Median','Error','Direction','PriorSD','Z','PollN','Width','Archive','CalendarConflict','Matched','Eligible']])
    return pd.concat(frames,ignore_index=True).sort_values(['Release','Series'])

def news(events,idx):
    d=events[events.Z.notna()].copy()
    d['Basket']=np.where(d.Group=='Price','Price','Activity')
    # First average simultaneous same-category releases. Then average sectors on a date.
    z=d.groupby(['Release','Basket','Group']).Z.mean().groupby(level=[0,1]).mean().unstack()
    dategrid=pd.date_range(z.index.min(),idx[-1])
    f=pd.DataFrame(index=idx)
    for name in ['Activity','Price']:
        a=z[name].reindex(dategrid)
        for n in [30,90]:
            avg=a.rolling(n,min_periods=1).mean()
            f['Own'+name+str(n)]=avg.shift(1).reindex(idx)
        f['Shock'+name]=a.abs().rolling(30,min_periods=1).mean().shift(1).reindex(idx)
    return z,f

def phase(idx):
    f=pd.read_parquet(P1/'output/macro_factors_daily.parquet').reindex(idx)
    out=f.filter(regex='^(EW_|Impulse_EW_)').rename(columns=lambda s:s.replace('Impulse_EW_','I_').replace('EW_','S_'))
    out['ActivityPC']=f.PC1_Activity
    x=pd.read_parquet(P1/'output/macro_features_daily.parquet')
    dec=pd.read_csv(P1/'output/decision_history.csv')
    meta=pd.read_csv(P1/'output/macro_data_dictionary.csv').set_index('Series')
    soft=set(meta[meta.Type=='survey'].index)-{'DRTSCILM','DRSDCILM'}
    blocks=[]
    for yr,part in dec[dec.Selected&(dec.Role=='State')].groupby('Origin'):
        p=part[part.Block.isin(['Activity','Consumption','Labor','Housing','TransportEnergy'])]
        cols=p.Feature.tolist()
        a=x[cols].mul(meta.Direction.reindex(p.Series).to_numpy(),axis=1)
        sel=idx[idx.year==yr]
        delta=a.diff(63).reindex(sel)
        breadth=(delta.gt(0).astype(float)+.5*delta.eq(0)).where(delta.notna())
        dates=a.index[a.index.year<yr]
        dates=dates[~dates.to_period('M').duplicated(keep='last')][-120:]
        base=a.loc[dates]
        zz=((a.loc[sel]-base.mean())/base.std().replace(0,np.nan)).clip(-3.5,3.5)
        mask=p.Series.isin(soft).values
        blocks.append(pd.DataFrame(dict(Breadth=breadth.mean(axis=1),BreadthN=breadth.count(axis=1),
             ExUnemployment=breadth.iloc[:,p.Series.ne('UNRATE').values].mean(axis=1),
             ExLabor=breadth.iloc[:,p.Block.ne('Labor').values].mean(axis=1),Dispersion=zz.std(axis=1),
             Soft=zz.iloc[:,mask].mean(axis=1),Hard=zz.iloc[:,~mask].mean(axis=1))))
    out=out.join(pd.concat(blocks))
    out['SoftGap']=out.Soft-out.Hard
    out['LaborGap']=out.S_Labor-out.S_Consumption
    out['CreditGap']=out.S_Activity-out.S_Credit
    out['HousingGap']=out.S_Housing-out.S_Activity
    out['ImpulseGap']=out.S_Activity-out.I_Activity
    out['Acceleration']=out.I_Activity.diff(63)
    out['RealState']=out[['S_Activity','S_Consumption','S_Housing','S_Labor']].mean(axis=1)
    out['RealImpulse']=out[['I_Activity','I_Consumption','I_Housing','I_Labor']].mean(axis=1)
    return out

def prepare():
    px=close()
    idx=px.loc[C['factor_start']:].index
    metadata=audit()
    ev=releases(px.index)
    z,custom=news(ev,px.index)
    state=phase(idx)
    data={};day=[]; rows=[]
    announcement=ev.loc[ev.Eligible,'Release'].unique()
    for r in metadata[metadata.Rows>0].itertuples():
        k=r.ID
        if r.Type!='index':continue
        v=load(k).PX_LAST.dropna()
        monthly=k=='CitiInflation'
        delayed=align(v,px.index,65 if monthly else 40,31 if monthly else 0)
        data[k]=delayed
        native=v[v.index>=idx[0]]
        ch=native.diff().dropna()
        outside=~ch.index.isin(announcement)
        rows.append(dict(ID=k,NativeRows=len(native),ChangeShare=(ch!=0).mean(),AwayFromPanel=((ch!=0)&outside).sum()/max(1,(ch!=0).sum()),
          Lag1=delayed.loc[idx].autocorr(),Lag21=delayed.loc[idx].autocorr(21),MedianAgeDays=native.index.to_series().diff().dt.days.median(),
          LatestKnown=delayed.iloc[-1],LagDays=32 if monthly else 1))
        day.append(v.rename(k))
    published=pd.DataFrame(data)
    f=state.join(published).join(custom)
    for k in ['Citi','Bloomberg','BEInflation','BEGrowth']:
        x=published[k]
        f[k+'_d5']=x.diff(5);f[k+'_d21']=x.diff(21)
        f[k+'_accel']=x.diff(21).diff(21)
        f[k+'_rank']=x.rolling(756,min_periods=504).rank(pct=True)
        f[k+'_reverse']=np.sign(x.shift(21))*x.diff(21)*(-1)
    f['SurpriseGap']=f.BEGrowth-f.BEInflation
    f['ActivityHot']=f.S_Activity*f.S_Inflation
    f['StateNews']=f.RealState*f.BEGrowth
    f['ImpulseNews']=f.RealImpulse*f.BEGrowth
    f['LaborCredit']=-f.S_Labor*f.S_Credit
    f['PriceNews']=f.S_Inflation*f.BEInflation
    f['CitiExcess']=f.Citi_rank.sub(.5).abs().sub(.4).clip(lower=0)
    f['EPUmonth']=published.PolicyUncertainty.rolling(21).mean()
    f['HighInflation']=f.S_Inflation.gt(0).astype(int)
    f['Regime']=np.where(f.RealState>=0,'Strong','Weak')+np.where(f.S_Inflation>=0,' / hot',' / cool')
    f['InflationSurprise']=np.where(f.BEInflation>0,'Hotter','Cooler')
    f.to_parquet(OUT/'signals.parquet')
    pd.concat(day,axis=1).to_parquet(OUT/'native_indices.parquet')
    ev.to_parquet(OUT/'event_ledger.parquet')
    z.to_parquet(OUT/'news_by_date.parquet')
    store(metadata,'catalog_audit');store(pd.DataFrame(rows),'index_audit')
    return f,z,ev

if __name__=='__main__':
    f,z,e=prepare()
    print(e.groupby('Series')[['Matched','CalendarConflict','Eligible','Z']].agg({'Matched':'sum','CalendarConflict':'sum','Eligible':'sum','Z':'count'}))
    print(f.isna().sum().loc[lambda d:d>0])
