"""Resolve only missing caches unless explicitly refreshed. No writes to legacy."""
if __name__ == '__main__':
    import sys
    if '--legacy' in sys.argv:
        sys.argv.remove('--legacy')
    else:
        from pathlib import Path
        import runpy
        runpy.run_path(str(Path(__file__).resolve().parent / 'econ_research' / 'pull_data.py'), run_name='__main__')
        raise SystemExit

from src.settings import *
from src.terminal import Desktop,probe,now
import argparse,zipfile,io,time,hashlib,requests
from bs4 import BeautifulSoup

def alfred(s):
    url='https://alfred.stlouisfed.org/series/downloaddata?seid='+s
    page=requests.get(url,timeout=60)
    page.raise_for_status()
    soup=BeautifulSoup(page.content,'html.parser')
    dates=[v['value'] for v in soup.select('#form_selected_vintage_dates option') if C['start']<=v['value']<=C['as_of']]
    if not dates: raise ValueError('No vintage options for '+s)
    path=RAW/'alfred'/s
    path.mkdir(parents=True,exist_ok=True)
    files=[]
    def fetch(chunk):
        form={'form[units]':'lin','form[obs_start_date]':max(C['start'],soup.select_one('#form_obs_start_date')['value']),
              'form[obs_end_date]':min(C['as_of'],soup.select_one('#form_obs_end_date')['value']),
              'form[file_type]':'1','form[file_format]':'csv','form[download_data]':'','form[selected_vintage_dates][]':chunk}
        r=requests.post(url,data=form,timeout=160)
        r.raise_for_status()
        time.sleep(1)
        if not zipfile.is_zipfile(io.BytesIO(r.content)):
            if len(chunk)<50: raise ValueError('Missing vintage archive '+s)
            h=len(chunk)//2
            fetch(chunk[:h])
            fetch(chunk[h:])
            return
        z=zipfile.ZipFile(io.BytesIO(r.content))
        header=z.read(next(n for n in z.namelist() if n.endswith('.csv'))).decode('utf-8-sig').splitlines()[0]
        if 'realtime_start_date' not in header or s not in header: raise ValueError(header)
        sha=hashlib.sha256(r.content).hexdigest()
        name='archive_'+sha[:16]+'.zip'
        (path/name).write_bytes(r.content)
        files.append(dict(file=name,sha256=sha))
    for i in range(0,len(dates),800): fetch(dates[i:i+800])
    m=dict(Series=s,Downloaded=now(),Files=files,SourceURL=url,VintageDateCount=len(dates))
    (path/'manifest.tmp').write_text(json.dumps(m))
    (path/'manifest.tmp').replace(path/'manifest.json')

def history(api,t,market):
    fields=['PX_LAST'] if market else ['PX_LAST','ACTUAL_RELEASE','ECO_RELEASE_DT','FIRST_REVISION']
    responses=api.get([t],fields,C['start'],C['as_of'])
    rows=[]
    for part in responses:
        s=part.get('securityData',{})
        if not s.get('fieldData'): raise ValueError(str(part)[:450])
        rows+=s['fieldData']
    d=pd.DataFrame(rows).sort_values('date')
    if market and (d.PX_LAST.isna().any() or d.date.duplicated().any()): raise ValueError(t+' bad closes')
    if not market and d.dropna(subset=fields[1:3]).empty: raise ValueError(t+' no release pairs')
    p=RAW/(cachekey(t)+'.parquet')
    d.to_parquet(p.with_suffix('.tmp'))
    p.with_suffix('.tmp').replace(p)
    meta=dict(source='Bloomberg Desktop',ticker=t,fields=fields,overrides={},downloaded=now(),start=C['start'],end=C['as_of'],rows=len(d))
    p.with_suffix('.json').write_text(json.dumps(meta))
    print(t,len(d),str(d.date.min()),str(d.date.max()),flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',choices=['all','bloomberg','alfred'])
    parser.add_argument('--probe',action='store_true')
    args=parser.parse_args()
    t=catalog()
    more=['INJCJC Index','USURTOT Index','NFP TCH Index','CPI YOY Index','GDP CQOQ Index']
    if 'DateCheckTicker' in t:more+=list(t.loc[t.DateCheckTicker!='','DateCheckTicker'])
    tickers=list(dict.fromkeys(markets()+t.loc[t.Source=='Bloomberg','Bloomberg'].tolist()+more))
    needed=[b for b in tickers if args.refresh in ['all','bloomberg'] or not (RAW/(cachekey(b)+'.parquet')).exists()]
    errors=[]
    if needed or args.probe:
        with Desktop() as api:
            if args.probe or not (RAW/'bloomberg_probe.json').exists(): probe(api)
            for ticker in needed:
                try: history(api,ticker,ticker in markets())
                except Exception as e: errors.append((ticker,str(e)))
    for s in list(t.loc[t.Source=='ALFRED','PublicID'].unique())+['GDPC1']:
        if args.refresh in ['all','alfred'] or not (RAW/'alfred'/s/'manifest.json').exists():
            print('ALFRED',s,flush=True)
            try: alfred(s)
            except Exception as e: errors.append((s,str(e)))
    for s in ['GDPC1','USREC']:
        p=RAW/(('usrec' if s=='USREC' else s)+'.csv')
        if args.refresh in ['all','alfred'] or not p.exists():
            try:
                d=pd.read_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id='+s)
                d.columns=['Date',s]
                d.to_csv(p,index=False)
                p.with_suffix('.json').write_text(json.dumps(dict(downloaded=now(),series=s,source='FRED graph')))
            except Exception as e: errors.append((s,str(e)))
    if errors: raise RuntimeError(f"Review incomplete pulls. Prior successful files retained. {errors}")
    print('Cache ready. Run python run_research.py')
if __name__=='__main__': main()
