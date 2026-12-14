from pathlib import Path
import sys,os,json,yaml
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parent;HOME=ROOT.parent;IV=HOME/'Phase IV';II=HOME/'Phase II'
sys.path.insert(0,str(HOME))
IN=ROOT/'input';OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
C=yaml.safe_load((ROOT/'config.yaml').read_text())
H=C['horizons']
def upstream(key):return pd.read_parquet(IV/'output'/(key+'.parquet'))
def p1(k):return pd.read_parquet(HOME/'data'/'processed'/(k+'.parquet'))
def old(k):return pd.read_csv(HOME/'output'/(k+'.csv'))
def frame(k):return pd.read_parquet(OUT/(k+'.parquet'))
def save(x,k):x.to_parquet(OUT/(k+'.parquet'))
def read(k):return pd.read_csv(OUT/(k+'.csv'))
def write(x,k):x.to_csv(OUT/(k+'.csv'),index=False,encoding='utf-8-sig')
def dates(k,freq='M'):
    p=k.to_period(freq)
    return k[(~p.duplicated(keep='last'))&(p.end_time.normalize()<=k[-1])]
def roles():
    spec=pd.read_csv(IN/'factors.csv',keep_default_na=False)
    return spec.merge(pd.read_csv(IN/'rationale.csv'),on='ID',how='left',validate='one_to_one').fillna('')
def sections(b):
    return {'Labor':'Economy','Inflation':'Economy','Housing':'Economy','Growth':'Economy','Consumption':'Economy','TransportEnergy':'Economy','Activity':'Economy','Credit':'Policy','PolicyLiquidity':'Policy','Surprise':'Expectations','Surveys':'Expectations','Markets':'Markets'}.get(b,'Economy')
def finite(x):return x[np.isfinite(x)]
def raw(k):
    """Dated native history, including revisions or the original survey ledger."""
    if k.startswith('Evt'):
        q=frame('event_news')
        return q[q.Series==k[3:]].copy()
    if k in set(read('series').query("Type in ['Surprise','Market']").Series):
        paths=[II/'data'/(k+'.parquet'),*sorted((HOME/'Phase III/data/increments'/k).glob('*.parquet'))]
        rows=[pd.read_parquet(p) for p in paths if p.exists()]
        if rows:return pd.concat(rows,ignore_index=True).sort_values('date')
        return pd.read_parquet(II/'output/levels.parquet',columns=[k])
    q=p1('events')
    if k not in set(q.Series):raise KeyError(k)
    return q[q.Series.eq(k)].copy()
def feature(k):return pd.read_parquet(OUT/'economic_features_daily.parquet',columns=[k])[k]
def factor(k,asof=None):
    a=pd.read_parquet(OUT/'economic_factors_daily.parquet',columns=[k])[k]
    if asof is None:return a
    before=a.loc[:pd.Timestamp(asof)]
    return before.iloc[-1] if len(before) else np.nan
def weights(k,vintage=None):
    b=frame('factor_weights_history')
    return b[(b.Factor==k)&((b.Vintage==vintage) if vintage is not None else True)]
def target(k,h):
    if not isinstance(h,(int,np.integer)) or h<=0:raise ValueError('Expected a positive session count')
    f=frame('target_levels')
    def ret(s):return 100*(f[s].shift(-h)/f[s]-1)
    if k in ['VIX','PEpoints']:
        s='PE' if k=='PEpoints' else k
        return f[s].shift(-h)-f[s]
    if k=='NetEPS':return ret('EPS')-100*((f.Year2/f.Year1)**(h/252)-1)
    if k.startswith('Relative_'):return ret('P_'+k[9:])-ret('Price')
    if k.startswith('M_'):
        z=f['P_'+k[2:]]/f['E_'+k[2:]]
        return 100*(z.shift(-h)/z-1)
    return ret(k)
