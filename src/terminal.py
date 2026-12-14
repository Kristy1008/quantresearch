"""Desktop API. Keep response metadata, field exceptions and nulls visible."""
import json, time
from pathlib import Path
from datetime import datetime,timezone
import pandas as pd

def now():
    return datetime.now(timezone.utc).isoformat()

class Desktop:
    def __enter__(self):
        import blpapi as b
        self.b=b
        self.session=b.Session()
        if not self.session.start() or not self.session.openService("//blp/refdata"):
            raise ConnectionError("Bloomberg Desktop API unavailable")
        self.service=self.session.getService("//blp/refdata")
        return self
    def __exit__(self,*args):
        self.session.stop()
    def get(self,tickers,fields,start=None,end=None,overrides=None):
        req=self.service.createRequest("HistoricalDataRequest" if start else "ReferenceDataRequest")
        for t in tickers: req.append("securities",t)
        for f in fields: req.append("fields",f)
        if start:
            req.set("startDate",pd.Timestamp(start).strftime("%Y%m%d"))
            req.set("endDate",pd.Timestamp(end).strftime("%Y%m%d"))
            req.set("nonTradingDayFillOption","ACTIVE_DAYS_ONLY")
        for key,val in (overrides or {}).items():
            item=req.getElement("overrides").appendElement()
            item.setElement("fieldId",key)
            item.setElement("value",str(val))
        self.session.sendRequest(req)
        result=[]
        deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            event=self.session.nextEvent(2000)
            if event.eventType() in (self.b.Event.RESPONSE,self.b.Event.PARTIAL_RESPONSE):
                result.extend(msg.toPy() for msg in event)
                if event.eventType()==self.b.Event.RESPONSE: return result
        raise TimeoutError("No final Bloomberg response")

def probe(api):
    fields=["PX_LAST","ACTUAL_RELEASE","ECO_RELEASE_DT","ECO_RELEASE_TIME","BN_SURVEY_MEDIAN","FIRST_REVISION","RELEASE_DATE_OVERRIDE"]
    names=["CPI YOY Index","INJCJC Index","NFP TCH Index","USURTOT Index"]
    dates=("2024-10-01","2024-12-31")
    log={"retrieved_utc":now(),"fields":fields,"window":dates}
    log["reference"]=api.get(["SPX Index",*names],["NAME",*fields])
    log["market"]=api.get(["SPX Index"],["PX_LAST"],"2024-12-23","2024-12-31")
    for value in [None,1,0]:
        log["override_"+str(value)]=api.get(names,fields[:-1],*dates,{"RELEASE_DATE_OVERRIDE":value} if value is not None else None)
    Path("data/raw/bloomberg_probe.json").write_text(json.dumps(log,default=str,indent=2))
    return log
if __name__=="__main__":
    with Desktop() as api:
        for k,v in probe(api).items():
            print(k,str(v)[:1100])
