from pathlib import Path
import os,sys,json,hashlib,yaml
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parent
P1=ROOT.parent;P2=P1/'Phase II'
OUT=ROOT/'output';DATA=ROOT/'data';IN=ROOT/'input'
for d in (OUT,DATA,IN):d.mkdir(exist_ok=True)
C=yaml.safe_load((ROOT/'config.yaml').read_text())
END=pd.Timestamp(C['through'])
H=C['horizons']
def digest(p):
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def save(d,k):
    d.to_csv(OUT/(k+'.csv'),encoding='utf-8-sig',index=False)
def get(k):return pd.read_csv(OUT/(k+'.csv'))
def read(k):return pd.read_parquet(OUT/(k+'.parquet'))
def cache(d,k):d.to_parquet(OUT/(k+'.parquet'))
def p1(k):return pd.read_parquet(P1/'output'/(k+'.parquet'))
def p2(k):return pd.read_parquet(P2/'output'/(k+'.parquet'))
def px():
    return pd.read_parquet(P1/'data/processed/prices.parquet')['SPX Index'].dropna().loc[:END]
def at(idx,freq='M'):
    p=idx.to_period(freq)
    return idx[~p.duplicated(keep='last')&(p.end_time.normalize()<=idx[-1])]
def holm(p):
    a=np.array(p);i=a.argsort();b=np.empty(len(a));b[i]=np.minimum(1,np.maximum.accumulate(a[i]*np.arange(len(i),0,-1)))
    return b
def file_series(k):
    p=P2/'data'/f'{k}.parquet'
    x=pd.read_parquet(p) if p.exists() else pd.DataFrame()
    parts=[x]+[pd.read_parquet(q) for q in sorted((DATA/'increments'/k).glob('*.parquet'))]
    z=pd.concat(parts,ignore_index=True)
    if z.empty:
        print('Missing cache',k)
        if k in ['SPXForward','Y2','Real','VIX','HY'] and (P2/'output/levels.parquet').exists():
            source=p2('levels')
            print('Using archived Phase II levels for',k)
            return source[['EPS' if k=='SPXForward' else k]].set_axis(['BEST_EPS' if k=='SPXForward' else 'PX_LAST'],axis=1)
        return pd.DataFrame()
    z=z.set_index('date').sort_index(kind='stable')
    assert not z.index.has_duplicates,k
    return z.loc[:END]
def macro():return p2('signals').loc[C['start']:END]
def sectors():return pd.read_csv(P2/'input/series.csv').query("Type=='sector'").ID.tolist()
