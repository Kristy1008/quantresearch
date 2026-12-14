from pathlib import Path
import sys,os,json,hashlib
ROOT=Path(__file__).resolve().parent;P1=ROOT.parent;P2=P1/'Phase II';P3=P1/'Phase III'
sys.path.insert(0,str(P3));sys.path.insert(0,str(ROOT))
import core as stage
from core import np,pd,yaml,at,holm,digest
C=yaml.safe_load((ROOT/'config.yaml').read_text())
END=pd.Timestamp(C['through']);H=C['horizons']
DATA=ROOT/'data';OUT=ROOT/'output';IN=ROOT/'input'
for d in (DATA,OUT,IN):d.mkdir(exist_ok=True)
def save(d,k):d.to_csv(OUT/(k+'.csv'),index=False,encoding='utf-8-sig')
def get(k):return pd.read_csv(OUT/(k+'.csv'))
def read(k):return pd.read_parquet(OUT/(k+'.parquet'))
def cache(d,k):d.to_parquet(OUT/(k+'.parquet'))
def native(k):return stage.file_series(k).loc[:END]
def calendar():
    close=stage.px().loc[:END]
    idx=close.loc[C['begin']:].index
    if idx[-1]!=END or stage.p2('signals').index[-1]<END:raise ValueError('Align the dated prior macro archive and exchange calendar before extending this study.')
    return idx
SECT=stage.sectors()
def freeze():
    return pd.DataFrame([dict(Path=p.relative_to(P1.parent).as_posix(),Bytes=p.stat().st_size,SHA256=digest(p))
         for r in [P1/'data',P1/'output',P1/'input',P2/'data',P2/'output',P2/'input',P3/'data',P3/'input',P3/'output',P1.parent/'Legacy Research']
         for p in sorted(r.rglob('*')) if p.is_file() and '__pycache__' not in str(p)])
