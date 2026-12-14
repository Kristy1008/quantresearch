"""Plan is entirely offline. Only DGS1 tails can be fetched, as public observations."""
from shared import *
import argparse
def dgs():
    chunks=[pd.read_parquet(p) for p in sorted(DATA.glob('DGS1_*.parquet'))]
    if not chunks:return pd.Series(dtype=float,name='DGS1')
    a=pd.concat(chunks).sort_index()
    if a.index.has_duplicates:raise ValueError('Duplicate treasury date')
    return a.DGS1
def plan():
    t=stage.get('inventory')
    old=stage.get('files')
    files=freeze();save(files,'original_files')
    for row in old.itertuples():
        if row.Path.startswith('Phase III/'):continue
        p=P1/row.Path
        if not p.exists() or digest(p)!=row.SHA256:raise ValueError('Prior snapshot changed. Check '+row.Path)
    info=pd.read_csv(P2/'input/series.csv').set_index('Ticker')
    m=pd.read_csv(P1/'output/macro_data_dictionary.csv')
    units=dict(zip(m.Series,m.Unit));units.update(dict(zip(m.Bloomberg,m.Unit)))
    freq=dict(zip(m.Series,m.Frequency));freq.update(dict(zip(m.Bloomberg,m.Frequency)))
    def unit(r):
        if r.Field=='BEST_EPS':return 'USD per index share'
        if r.Field in ['BEST_PE_RATIO']:return 'x'
        if r.Field in ['BEST_EBITDA','BEST_SALES']:return 'index aggregate, provider scale'
        if r.Field=='ECO_RELEASE_DT':return 'YYYYMMDD'
        if 'OBSERVATIONS' in r.Field:return 'count'
        if r.Ticker in info.index:return info.at[r.Ticker,'Unit']
        return units.get(r.Ticker,'index points' if r.Ticker=='SPTR Index' else 'provider native')
    t['Unit']=[unit(r) for r in t.itertuples()]
    t['Frequency']=[('M' if r.Ticker=='CSIIUSD Index' else 'W' if r.Ticker=='INJCJC Index' else 'Q' if r.Ticker=='GDP CQOQ Index' else 'M' if r.Ticker in info.index and info.at[r.Ticker,'Type']=='event' else 'D / native updates') if r.Ticker in info.index else freq.get(r.Ticker,'Q' if r.Ticker=='GDPC1' else 'D') for r in t.itertuples()]
    t['Name']=[info.at[r.Ticker,'ID'] if r.Ticker in info.index else dict(zip(m.Series,m.Name)).get(r.Ticker,r.Ticker) for r in t.itertuples()]
    s=dgs()
    for p in DATA.glob('DGS1_*.parquet'):
        v=pd.read_parquet(p).DGS1.dropna();meta=json.loads(p.with_suffix('.json').read_text())
        t.loc[len(t)]=dict(Name='One-year constant maturity Treasury',Ticker='DGS1',Overrides='{}',Field='DGS1',Unit='%',Frequency='D',
             First=str(v.index.min().date()),Last=str(v.index.max().date()),Rows=len(v),Timestamp=meta['time'],Through=meta['end'],Source='Federal Reserve H.15 via FRED',Path=p.relative_to(P1).as_posix(),Status='Observed',Limitation='Current historical snapshot. Lag one session.')
    save(t,'inventory')
    start=pd.Timestamp('2009-12-01') if s.empty else s.index[-1]+pd.Timedelta(days=1)
    status='Missing' if start<END else 'Covered through required prior close'
    z=[dict(Series='DGS1',Source='FRED public CSV',From=start.date() if status=='Missing' else None,To=END.date(),Status=status)]
    for r in stage.get('requests').itertuples():
        z.append(dict(Series=r.ID,Source='Bloomberg cached',From=None,To=r.End,Status=r.Status))
    for name in ['Original workbook','3–5y sales consensus','CFROI','Dividend payout','Original rates volatility','Sector total return indices','Tech index earnings weights']:
        z.append(dict(Series=name,Source='Not present in inventory',Status='No automatic request'))
    save(pd.DataFrame(z),'plan')
    print(len(files),'audited files,',len(t),'field histories. Bloomberg requests = 0. DGS1',status)
    return start
def public_tail(start):
    import requests
    from io import BytesIO
    key=DATA/f'DGS1_{start.date()}_{END.date()}'
    fail=key.with_suffix('.failed')
    if fail.exists():print('Prior failure recorded. Using documented fallback.');return
    try:
        url='https://fred.stlouisfed.org/graph/fredgraph.csv'
        resp=requests.get(url,params={'id':'DGS1','cosd':str(start.date()),'coed':str(END.date())},timeout=20)
        resp.raise_for_status()
        q=pd.read_csv(BytesIO(resp.content),parse_dates=[0],index_col=0,na_values='.')
        q=q.loc[start:END,['DGS1']].sort_index()
        assert len(q.dropna()) and not q.index.has_duplicates and q.DGS1.dropna().between(-2,30).all()
        info=dict(time=pd.Timestamp.now(tz='UTC').isoformat(),url=resp.url,end=str(END.date()),units='percent')
        key.with_suffix('.json').write_text(json.dumps(info))
        q.to_parquet(key.with_suffix('.tmp'));key.with_suffix('.tmp').rename(key.with_suffix('.parquet'))
        print(q.dropna().index[[0,-1]])
    except Exception as e:
        fail.write_text(str(e)[:350]);print('FRED unavailable',str(e)[:160])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group()
    g.add_argument('--plan',action='store_true');g.add_argument('--incremental',action='store_true')
    args=p.parse_args()
    start=plan()
    if args.incremental and start<END:public_tail(start);plan()
