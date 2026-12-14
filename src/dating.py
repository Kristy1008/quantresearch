"""Identify exactly which timestamps are confirmed vs availability proxies."""
from .settings import *
from .data import bb

# Only individual dated agency releases that have been checked, with times in Eastern.
agency=[
 ('PAYEMS','2024-11-01','2024-12-06','08:30'),('UNRATE','2024-11-01','2024-12-06','08:30'),
 ('CPIAUCSL','2024-11-01','2024-12-11','08:30'),('CPILFESL','2024-11-01','2024-12-11','08:30'),
 ('DGORDER','2024-11-01','2024-12-23',''),('NEWORDER','2024-11-01','2024-12-23',''),
 ('PERMIT','2024-11-01','2024-12-18','08:30'),('HOUST','2024-11-01','2024-12-18','08:30'),
 ('INDPRO','1998-07-01','1998-08-14','09:15'),
 ('ICSA','2017-03-18','2017-03-23',''),('ICSA','2018-03-17','2018-03-22','')]

def date_ledger(ev,cat,log,meta):
    direct=ev.Series.isin(cat[cat.Source=='Bloomberg'].index)|ev.Correction
    ev['ArchiveDate']=ev.Available.where(~direct)
    ev['AnnouncementDate']=ev.Available.where(direct)
    ev['DateBasis']='ALFRED vintage proxy'
    ev.loc[direct,'DateBasis']='Bloomberg release'
    ev.loc[ev.Kind=='Archive','DateBasis']='Archive seed'
    ev['BBGCalendarDate']=ev.Available.where(direct)
    for r in cat.itertuples():
        t=getattr(r,'DateCheckTicker','')
        if not t: continue
        other,_=bb(t)
        p=other.Period
        if r.Frequency=='M':p=p.dt.to_period('M').dt.start_time
        if r.Frequency=='W' and r.Series in ['ICSA','CCSA']:p=p+pd.Timedelta(days=1)
        dates=other.set_index(p).Available
        ix=(ev.Series==r.Series)&(ev.Kind=='First')
        ev.loc[ix,'BBGCalendarDate']=ev.loc[ix,'Period'].map(dates)
    equal=ev.BBGCalendarDate.eq(ev.Available)&~direct
    diff=ev.BBGCalendarDate.notna()&~ev.BBGCalendarDate.eq(ev.Available)
    ev.loc[equal,'DateBasis']='ALFRED + Bloomberg agree'
    ev.loc[equal,'AnnouncementDate']=ev.loc[equal,'Available']
    ev.loc[diff,'DateBasis']='Different provider dates'
    for s,p,d,t in agency:
        sel=(ev.Series==s)&(ev.Period==pd.Timestamp(p))&(ev.Available==pd.Timestamp(d))
        ev.loc[sel,'DateBasis']='Agency checked'
        ev.loc[sel,'AnnouncementDate']=pd.Timestamp(d)
        if t: ev.loc[sel,'TimeET']=t
    if not ev.AnnouncementDate.dropna().eq(ev.Available[ev.AnnouncementDate.notna()]).all():
        raise ValueError('Availability mismatch')
    first=ev[ev.Kind=='First']
    evidence=first.groupby(['Series','Available'],as_index=False).agg(DateBasis=('DateBasis',lambda v:' / '.join(sorted(v.unique()))))
    log=log.merge(evidence,on=['Series','Available'],how='left')
    log['DateBasis']=log.DateBasis.fillna('Archive or historical edit')
    for k,series in [('FirstPrints',first),('ConfirmedDates',first[first.AnnouncementDate.notna()]),
                     ('ProviderDifferences',first[first.DateBasis=='Different provider dates'])]:
        meta[k]=meta.Series.map(series.groupby('Series').size()).fillna(0).astype(int)
    first[['Series','Period','Value','AnnouncementDate','TimeET','ArchiveDate','BBGCalendarDate','Available','Effective','DateBasis']].to_csv(OUT/'release_date_audit.csv',index=False)
    return ev,log,meta
