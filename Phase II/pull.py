"""Cache one security at a time. Existing published indices come first."""
from common import *
from discovery import Desktop,references,now
import argparse
META=['LONG_COMP_NAME','NAME','INDX_SOURCE','INDX_DES','DES_NOTES','INDX_FREQ','HISTORY_START_DT','LAST_UPDATE_DT','INDX_BASE_DATE','INDX_LAUNCH_DATE','ECO_RELEASE_DT']
def history(a,ticker,fields,override=None,start=None,end=None):
    results=a.get([ticker],fields,start or C['start'],end or C['through'],override)
    rows=[]; faults=[]
    for r in results:
        data=r.get('securityData',{})
        rows.extend(data.get('fieldData',[]))
        faults.extend(data.get('fieldExceptions',[]))
        for item in [r.get('responseError'),data.get('securityError')]:
            if item:faults.append(item)
    d=pd.DataFrame(rows)
    if len(d):
        d['date']=pd.to_datetime(d.date)
        d=d.sort_values('date')
        if d.date.duplicated().any():raise ValueError('Repeated dates '+ticker)
    return d,faults

def pull(group,refresh=False):
    t=series()
    t=t[t.Type==group]
    needed=[]
    for k,row in t.iterrows():
        p=DATA/(k+'.json')
        if not refresh and p.exists():
            m=json.loads(p.read_text())
            if m['ticker']==row.Ticker and m['through']==C['through'] and m.get('start')==C['start'] and ((DATA/(k+'.parquet')).exists() or not m['rows']): continue
        needed.append(k)
    if not needed:return
    with Desktop() as a:
        meta=references(a,t.loc[needed,'Ticker'].tolist(),META)
        for k in needed:
            ticker=t.at[k,'Ticker']
            fields=['PX_LAST']
            if group=='event':fields=['ACTUAL_RELEASE','ECO_RELEASE_DT','BN_SURVEY_MEDIAN','BN_SURVEY_AVERAGE','BN_SURVEY_NUMBER_OBSERVATIONS','BN_SURVEY_HIGH','BN_SURVEY_LOW','FIRST_REVISION']
            if group=='fundamental':fields=['PX_LAST','BEST_EPS','BEST_PE_RATIO','BEST_SALES','BEST_EBITDA']
            override={'RELEASE_STAGE_OVERRIDE':'A'} if k=='GDP' else ({'BEST_FPERIOD_OVERRIDE':'1BF'} if group=='fundamental' else {})
            d,faults=history(a,ticker,fields,override)
            md=meta.get(ticker,{})
            info=dict(ticker=ticker,through=C['through'],start=C['start'],time=now(),fields=fields,overrides=override,rows=len(d),
                      errors=faults,reference=md.get('fieldData',{}),securityError=md.get('securityError'))
            if len(d):
                path=DATA/(k+'.parquet')
                d.to_parquet(path.with_suffix('.tmp'),index=False)
                path.with_suffix('.tmp').replace(path)
            elif (DATA/(k+'.parquet')).exists():
                raise RuntimeError('Existing history retained. Investigate '+str(faults)[:150])
            (DATA/(k+'.json')).write_text(json.dumps(info,default=str,indent=2))
            print(k,info['reference'].get('LONG_COMP_NAME',''),len(d),str(d.date.min())[:10] if len(d) else str(faults)[:100],flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--group',default='all')
    args=parser.parse_args()
    for g in ['index','market','sector','style','event','fundamental']:
        if args.group in ['all',g]:pull(g,args.refresh)
