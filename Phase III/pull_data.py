"""Manual, append-only Desktop client. No import or network session in the research runner."""
from core import *
import argparse
from inventory import inventory
def plan(end):
    rows=[]
    # Limit to the indispensable market endpoints. Prior phase macro updates need their own vintage release workflow.
    for k in ['SPXForward','SPX1','SPX2','Y2','Y10','Real','HY','VIX']+sectors()+[v+'BF' for v in sectors()]:
        m=P2/'data'/(k+'.json')
        if not m.exists() or not m.with_suffix('.parquet').exists():
            rows.append(dict(ID=k,Status='Missing historical base, approval required'));continue
        meta=json.loads(m.read_text())
        last=pd.Timestamp(meta['through'])
        for p in sorted((DATA/'increments'/k).glob('*.json')):last=max(last,pd.Timestamp(json.loads(p.read_text())['through']))
        start=last+pd.Timedelta(days=1)
        fields=['BEST_EPS'] if k.startswith('SPX') or k.endswith('BF') else ['PX_LAST']
        if k=='SPXForward':fields+=['PX_LAST','BEST_PE_RATIO','BEST_SALES']
        rows.append(dict(ID=k,Ticker=meta['ticker'],Fields=','.join(fields),Overrides=json.dumps(meta.get('overrides',{})),Start=start.date().isoformat() if start<=end else None,
            End=end.date().isoformat(),Status='Covered' if end<start else ('Large request, approval required' if (end-start).days>=31 else 'Append')))
    return pd.DataFrame(rows)
def main():
    a=argparse.ArgumentParser();a.add_argument('--incremental',action='store_true');a.add_argument('--through',default=C['through']);args=a.parse_args()
    end=pd.Timestamp(args.through)
    if end>pd.Timestamp.now(tz='America/New_York').tz_localize(None).normalize():raise ValueError('Future date')
    inventory();t=plan(end);save(t,'requests')
    print(t.Status.value_counts())
    todo=t[t.Status=='Append']
    if not args.incremental or todo.empty:return
    sys.path.insert(0,str(P1));from src.terminal import Desktop,now
    with Desktop() as desk:
        for r in todo.itertuples():
            o=json.loads(r.Overrides);fields=r.Fields.split(',')
            messages=desk.get([r.Ticker],fields,r.Start,r.End,o)
            frame=pd.DataFrame([obs for v in messages for obs in v.get('securityData',{}).get('fieldData',[])])
            if frame.empty:print('Empty',r.ID);continue
            frame['date']=pd.to_datetime(frame.date)
            if (not frame.date.between(r.Start,r.End).all() or frame.date.duplicated().any() or any(f not in frame for f in fields)):
                raise ValueError('Check fields or dates '+r.ID)
            folder=DATA/'increments'/r.ID;folder.mkdir(exist_ok=True,parents=True)
            dest=folder/(r.Start+'_'+r.End+'.parquet')
            if dest.exists():raise FileExistsError(dest)
            frame.to_parquet(dest.with_suffix('.tmp'),index=False);dest.with_suffix('.tmp').rename(dest)
            dest.with_suffix('.json').write_text(json.dumps(dict(time=now(),ticker=r.Ticker,start=r.Start,through=r.End,overrides=o,fields=fields,rows=len(frame))))
    inventory()
if __name__=='__main__':main()
