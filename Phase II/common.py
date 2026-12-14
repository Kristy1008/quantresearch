import os,sys,json,hashlib
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import numpy as np,pandas as pd,yaml
ROOT=Path(__file__).resolve().parent
P1=ROOT.parent
sys.path.insert(0,str(P1))
DATA=ROOT/'data';OUT=ROOT/'output';INPUT=ROOT/'input'
for d in [DATA,OUT]:d.mkdir(exist_ok=True)
C=yaml.safe_load((ROOT/'config.yaml').read_text())
END=pd.Timestamp(C['through'])
def series():
    t=pd.read_csv(INPUT/'series.csv')
    if t.ID.duplicated().any() or t.Ticker.duplicated().any() or not t.ID.str.fullmatch('[a-zA-Z0-9_]+').all():raise ValueError('Duplicate or invalid identifiers')
    return t[t.Enabled==1].set_index('ID')
def load(k):
    p=DATA/(k+'.parquet')
    d=pd.read_parquet(p)
    if 'date' in d:d=d.set_index('date')
    d.index=pd.to_datetime(d.index)
    return d.loc[:END]
def store(d,name):
    d.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig')
def close():
    px=pd.read_parquet(P1/'data/processed/prices.parquet').loc[:END,'SPX Index']
    if px.index[-1]!=END:raise ValueError('Align through with last completed Phase I close')
    return px
def fingerprint(p):return hashlib.sha256(p.read_bytes()).hexdigest()
