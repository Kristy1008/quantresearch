"""Dated vintage ZIPs, archive-unit conventions and individually reviewed agency dates."""
from base import *
from terminal import now
import zipfile,io,time,hashlib,requests
from bs4 import BeautifulSoup

def download(s,start,end,path,delta=False):
    url='https://alfred.stlouisfed.org/series/downloaddata?seid='+s
    page=requests.get(url,timeout=60)
    page.raise_for_status()
    soup=BeautifulSoup(page.content,'html.parser')
    options=sorted(v['value'] for v in soup.select('#form_selected_vintage_dates option') if v.get('value'))
    if not options:raise ValueError('No vintage options for '+s)
    dates=[v for v in options if start<=v<=end]
    if not dates:
        if delta:return False
        raise ValueError('No history for '+s)
    if delta:
        # One preceding vintage distinguishes the initial snapshot from changes.
        dates=[v for v in options if v<start][-1:]+dates
    path.mkdir(parents=True,exist_ok=True)
    files=[]
    def fetch(chunk):
        form={'form[units]':'lin','form[obs_start_date]':max(delta or start,soup.select_one('#form_obs_start_date')['value']),
              'form[obs_end_date]':min(end,soup.select_one('#form_obs_end_date')['value']),
              'form[file_type]':'1','form[file_format]':'csv','form[download_data]':'','form[selected_vintage_dates][]':chunk}
        chunkpath=path/('part_'+hashlib.sha256(json.dumps(form,sort_keys=True).encode()).hexdigest()[:18]+'.zip')
        if chunkpath.exists():
            files.append(dict(file=chunkpath.name,sha256=hashlib.sha256(chunkpath.read_bytes()).hexdigest()))
            return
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
        name=chunkpath.name
        chunkpath.with_suffix('.tmp').write_bytes(r.content)
        chunkpath.with_suffix('.tmp').replace(chunkpath)
        files.append(dict(file=name,sha256=sha))
    for i in range(0,len(dates),800): fetch(dates[i:i+800])
    m=dict(Series=s,Downloaded=now(),Files=files,SourceURL=url,VintageDateCount=len(dates))
    (path/'manifest.tmp').write_text(json.dumps(m))
    (path/'manifest.tmp').replace(path/'manifest.json')
    return True

def archive(s,path):
    meta=json.loads((path/'manifest.json').read_text(encoding='utf8'))
    frames=[]
    import re
    attributes=''
    for entry in meta['Files']:
        file=path/(entry['file'] if isinstance(entry,dict) else entry)
        if isinstance(entry,dict) and hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('Corrupt archive '+s)
        with zipfile.ZipFile(file) as z:
            if "README.txt" in z.namelist():
                attributes=z.read("README.txt").decode("utf-8-sig")
            f=next(n for n in z.namelist() if n.endswith('.csv'))
            frames.append(pd.read_csv(z.open(f),na_values=['.'])[['period_start_date',s,'realtime_start_date']])
    ts=re.search(r'File Created: *([^\r\n]+)',attributes)
    if ts: meta['ArchiveCreated']=ts.group(1)
    units=re.search(r'\nUnits\s*\n(.*?)\nFrequency',attributes,re.S)
    if units:
        current=[q.strip().split('  ')[0] for q in units.group(1).splitlines() if 'Current' in q]
        if current:meta['Units']=current[-1]
    d=pd.concat(frames).drop_duplicates()
    d.columns=['Period','Value','Available']
    for k in ['Period','Available']: d[k]=pd.to_datetime(d[k])
    # Units in the respective vintage README histories. Normalize each event before replay.
    if s=="TOTALSL": d.loc[d.Available<'2025-02-07','Value']*=1000
    if s=="WRESBAL": d.loc[d.Available>='2025-11-13','Value']/=1000
    return d,meta

def tag(d,freq,source,sessions,start,end):
    d=d.loc[(d.Available<=end) & (d.Period>=start)].sort_values(['Available','Period']).reset_index(drop=True)
    if d.empty or d.duplicated(['Period','Available']).any(): raise ValueError('Empty or conflicting period-vintage')
    if d.loc[d.Value.notna(),'Available'].lt(d.loc[d.Value.notna(),'Period'].dt.to_period(freq).dt.start_time).any():
        raise ValueError("Availability before reference period starts")
    valid=d.Value.notna()
    first=d.loc[valid].groupby('Period').Available.min()
    seed=source=='ALFRED' and (d.Available==d.Available.min()).sum()>1
    d['Kind']=np.select([~valid,(d.Available==d.Available.min()) & seed,d.Available==d.Period.map(first)],
                        ['Missing','Archive','First'],default='Revision')
    d['Vintage']=d.Available
    d['TimeET']=pd.NA
    pos=sessions.searchsorted(d.Available,side="right")
    d['Effective']=sessions.append(pd.DatetimeIndex([pd.NaT]))[pos]
    return d

# Only individual dated agency releases that have been checked, with times in Eastern.
agency=[
 ('PAYEMS','2024-11-01','2024-12-06','08:30'),('UNRATE','2024-11-01','2024-12-06','08:30'),
 ('CPIAUCSL','2024-11-01','2024-12-11','08:30'),('CPILFESL','2024-11-01','2024-12-11','08:30'),
 ('DGORDER','2024-11-01','2024-12-23',''),('NEWORDER','2024-11-01','2024-12-23',''),
 ('PERMIT','2024-11-01','2024-12-18','08:30'),('HOUST','2024-11-01','2024-12-18','08:30'),
 ('INDPRO','1998-07-01','1998-08-14','09:15'),
 ('ICSA','2017-03-18','2017-03-23',''),('ICSA','2018-03-17','2018-03-22','')]
