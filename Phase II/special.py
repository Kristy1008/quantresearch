"""Desk probes for historical announcement timing and EPS calendar rolls."""
from pull import *
from datetime import datetime,timedelta
from discovery import results
def probes(a):
    out={}
    for year in [2017,2024,2026]:
        start=datetime(year,1,6 if year!=2024 else 5,13,20)
        if year==2026:start=datetime(2026,12,4,13,20)
        req=a.service.createRequest('IntradayBarRequest')
        for key,val in dict(security='SPX Index',eventType='TRADE',interval=5,startDateTime=start,endDateTime=start+timedelta(hours=3)).items():req.set(key,val)
        a.session.sendRequest(req)
        for _ in range(25):
            e=a.session.nextEvent(1000)
            if e.eventType()==a.b.Event.RESPONSE:
                out[str(year)]=[v.toPy() for v in e];break
    for v in ('1GY','2GY','1BF','24Y','25Y'):
        out[v]=a.get(['SPX Index'],['BEST_EPS','BEST_PERIOD_END_DATE'],'2023-02-01','2023-02-03',{'BEST_FPERIOD_OVERRIDE':v})
    for v in ('A','1','ADVANCE'):
        out['GDP'+v]=a.get(['GDP CQOQ Index'],['ACTUAL_RELEASE','ECO_RELEASE_DT','BN_SURVEY_MEDIAN'],'2024-10-01','2024-12-31',{'RELEASE_STAGE_OVERRIDE':v})
    for key in ['RELEASE_STAGE_OVERRIDE','BEST_FPERIOD_OVERRIDE','BN_SURVEY_MEDIAN','ACTUAL_RELEASE','ECO_RELEASE_DT']:
        d=results(a,'//blp/apiflds','FieldSearchRequest',dict(searchSpec=key,returnFieldDocumentation=True))
        out[key]=[r for m in d for r in m['fieldData'] if r.get('fieldInfo',{}).get('mnemonic')==key]
    out['retrieved']=now()
    (DATA/'probe.json').write_text(json.dumps(out,default=str,indent=2))
def main(refresh=False):
    t=series()
    tasks=[('SPX1','SPX Index','1GY'),('SPX2','SPX Index','2GY')]+[(s+'BF',r.Ticker,'1BF') for s,r in t[t.Type=='sector'].iterrows()]
    needed=[(s,k,f) for s,k,f in tasks if refresh or not (DATA/(s+'.json')).exists() or json.loads((DATA/(s+'.json')).read_text())['through']!=C['through']]
    if not needed and (DATA/'probe.json').exists() and not refresh:return
    with Desktop() as a:
        if refresh or not (DATA/'probe.json').exists():probes(a)
        for s,k,f in needed:
            fields=['BEST_EPS','BEST_PE_RATIO','BEST_SALES']
            override={'BEST_FPERIOD_OVERRIDE':f}
            d,faults=history(a,k,fields,override)
            if len(d):d.to_parquet(DATA/(s+'.parquet'),index=False)
            (DATA/(s+'.json')).write_text(json.dumps(dict(ticker=k,time=now(),start=C['start'],through=C['through'],overrides=override,fields=fields,rows=len(d),errors=faults),default=str))
            print(s,len(d),flush=True)
if __name__=='__main__':main('--refresh' in sys.argv)
