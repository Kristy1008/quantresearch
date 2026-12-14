import pandas as pd
from src.settings import OUT,PROC

def test_explicit_dates():
    ev=pd.read_parquet(PROC/'events.parquet')
    first=ev[ev.Kind=='First']
    assert (first.Available==first.ArchiveDate.fillna(first.AnnouncementDate)).all()
    example=first[(first.Period==pd.Timestamp('2024-11-01'))&(first.Series=='CPIAUCSL')].iloc[0]
    assert example.TimeET=='08:30'
    assert example.AnnouncementDate==pd.Timestamp('2024-12-11')
    assert example.Effective==pd.Timestamp('2024-12-12')
    assert first.loc[first.DateBasis=='ALFRED vintage proxy','AnnouncementDate'].isna().all()
    assert first.loc[first.Series=='ISM_M','ArchiveDate'].isna().all()

def test_advance_release_is_separate_from_revision():
    ev=pd.read_parquet(PROC/'events.parquet')
    sample=ev[(ev.Series=='DGORDER')&(ev.Period==pd.Timestamp('2024-11-01'))].sort_values('Available')
    assert sample.iloc[0].Available==pd.Timestamp('2024-12-23')
    assert sample.iloc[0].Effective==pd.Timestamp('2024-12-24')
    assert sample.iloc[1].Available==pd.Timestamp('2025-01-06')
    assert sample.iloc[1].Kind=='Revision' and sample.iloc[0].Value!=sample.iloc[1].Value

def test_bloomberg_pairs_are_real_and_purged():
    from src.settings import RAW,cachekey
    e=pd.read_parquet(PROC/'bloomberg_only_events.parquet')
    assert e.Ticker.nunique()==23
    assert (e.Kind=='First').all() and not e.Available.isna().any()
    assert (e.loc[e.Effective.notna(),'Effective']>e.loc[e.Effective.notna(),'Available']).all()
    for ticker,d in e.groupby('Ticker'):
        raw=pd.read_parquet(RAW/(cachekey(ticker)+'.parquet'))
        raw['Period']=pd.to_datetime(raw.date)
        check=d.merge(raw,on='Period')
        assert len(check)==len(d)
        assert (check.Value==check.ACTUAL_RELEASE).all()
        assert (check.Available.dt.strftime('%Y%m%d').astype(int)==check.ECO_RELEASE_DT).all()
    f=pd.read_parquet(OUT/'bloomberg_only_predictions.parquet')
    assert f[f.Sample=='Validation'].index.max()<pd.Timestamp('2019-11-01')
