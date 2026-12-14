"""Provider catalog search and security metadata, without a Terminal UI dependency."""
from pathlib import Path
import json,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.terminal import Desktop,now

def results(a,service,name,fields):
    if not a.session.openService(service):return []
    req=a.session.getService(service).createRequest(name)
    for k,v in fields.items():req.set(k,v)
    a.session.sendRequest(req)
    out=[]
    for _ in range(50):
        event=a.session.nextEvent(500)
        if event.eventType() in (a.b.Event.RESPONSE,a.b.Event.PARTIAL_RESPONSE):
            out.extend(m.toPy() for m in event)
            if event.eventType()==a.b.Event.RESPONSE:return out
    raise TimeoutError(name)

def search(a,s):
    return [x for m in results(a,'//blp/instruments','instrumentListRequest',dict(query=s,maxResults=100))
            for x in m.get('results',[]) if '<index>' in x['security']]

def references(a,tickers,fields):
    return {d['security']:d for m in a.get(tickers,fields) for d in m.get('securityData',[])}

if __name__=='__main__':
    queries=['ECSU','US inflation surprise','Citi US economic surprise','US economic uncertainty','US economic surprise','US financial conditions','US macro surprise']
    with Desktop() as a:
        d={k:search(a,k) for k in queries}
        Path('data/discovery.json').write_text(json.dumps(d,indent=2))
        for k,lst in d.items():
            print(k,[r['security'].split('<')[0]+' '+r['description'] for r in lst if k!='ECSU' or ' US ' in r['description']][:10])
