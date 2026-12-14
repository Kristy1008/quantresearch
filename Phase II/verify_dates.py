"""Independent request layout and Phase I vintage comparison for every event family."""
from pull import *

def main(refresh=False):
    t=series()
    targets=t[t.Type=='event']
    files={k:DATA/(k+'_bydate.parquet') for k in targets.index}
    todo=[k for k,p in files.items() if refresh or not p.exists() or p.stat().st_mtime<(DATA/(k+'.parquet')).stat().st_mtime]
    if not todo:return
    with Desktop() as a:
        for k in todo:
            override={'RELEASE_DATE_OVERRIDE':'1'}
            if k=='GDP':override['RELEASE_STAGE_OVERRIDE']='A'
            fields=['ACTUAL_RELEASE','BN_SURVEY_MEDIAN']
            d,err=history(a,t.at[k,'Ticker'],fields,override)
            p=files[k]
            d.to_parquet(p,index=False)
            p.with_suffix('.json').write_text(json.dumps(dict(time=now(),overrides=override,fields=fields,errors=err,rows=len(d)),default=str))
            print(k,len(d),flush=True)
if __name__=='__main__':main('--refresh' in sys.argv)
