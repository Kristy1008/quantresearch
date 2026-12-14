from pathlib import Path
import os,json,yaml
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
C=yaml.safe_load(Path("config.yaml").read_text())
RAW=Path("data/raw")
OUT=Path("output")
PROC=Path("data/processed")
for d in [RAW,OUT,PROC]: d.mkdir(exist_ok=True,parents=True)
def catalog(path="input/macro_universe.xlsx"):
    t=pd.read_excel(path,keep_default_na=False)
    if not t.Series.is_unique or not t.Series.str.fullmatch('[a-zA-Z0-9_]+').all(): raise ValueError("Supply unique alphanumeric series IDs")
    for k in ["Enabled","Core"]:
        if not t[k].isin([0,1]).all(): raise ValueError(k+" must be 0/1")
    t=t[t.Enabled==1].copy()
    for r in t.itertuples():
        if (r.Direction not in [1,-1] or r.Frequency not in C["windows"] or r.MaxAgeDays<=0
            or r.Transform not in ["level","growth","growth_yoy","payroll","claims"]
            or not all(str(s).strip() for s in [r.Block,r.Unit,r.Name,r.Meaning,r.Type])
            or r.Source not in ["ALFRED","Bloomberg"]):
            raise ValueError(f"{r.Series}: invalid metadata")
        if r.Source=="Bloomberg" and (not r.Bloomberg or r.Field!="ACTUAL_RELEASE" or r.Overrides not in ["","{}"]):
            raise ValueError(r.Series+" requires a verified first-print ticker with unshifted reference dates")
        if r.Source=="ALFRED" and not str(r.PublicID).isalnum(): raise ValueError(r.Series+" requires a public ID")
    if C["primary"] not in C["horizons"]: raise ValueError("Include primary horizon")
    return t.set_index("Series",drop=False)
def markets():
    return list(dict.fromkeys(x for x in ["SPX Index",C["target"],C["relative_to"],C["total_return"]] if x))
def cachekey(t):
    return t.replace(" ","_").replace("/","-")
