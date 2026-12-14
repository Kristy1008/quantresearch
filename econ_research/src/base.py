from pathlib import Path
import sys,os,json,yaml
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1]
IN=ROOT/'input';OUT=ROOT/'output';DATA=ROOT/'data';RAW=DATA/'raw';PROC=DATA/'processed';META=DATA/'metadata';ARCH=DATA/'archive'
for d in (OUT,RAW,PROC,META,ARCH,DATA/'inbox'):d.mkdir(exist_ok=True,parents=True)
C=yaml.safe_load((ROOT/'factor_config.yaml').read_text(encoding='utf8'))
H=C['horizons']
def upstream(key):return pd.read_parquet(ARCH/(key+'.parquet'))
def p1(k):return pd.read_parquet(PROC/(k+'.parquet'))
def frame(k):return pd.read_parquet(OUT/(k+'.parquet'))
def save(x,k):x.to_parquet(OUT/(k+'.parquet'))
def read(k):return pd.read_csv(OUT/(k+'.csv'))
def write(x,k):x.to_csv(OUT/(k+'.csv'),index=False,encoding='utf-8-sig')
def dates(k,freq='M'):
    p=k.to_period(freq)
    return k[(~p.duplicated(keep='last'))&(p.end_time.normalize()<=k[-1])]
def roles():
    spec=pd.read_csv(IN/'factors.csv',keep_default_na=False)
    available=set(read('feature_dictionary').Feature) if (OUT/'feature_dictionary.csv').exists() else None
    if available is not None:
        universe_ids=set(pd.read_excel(ROOT/'universe.xlsx').Series)
        known=set(pd.read_csv(IN/'universe.csv').Series)|universe_ids
        enabled=set(universe().Series)
        def active(s):
            tokens=s.split()
            for k in tokens:
                if k.lstrip('-') not in available and (k.lstrip('-').split('__')[0] not in known or k.lstrip('-').split('__')[0] in enabled and k.lstrip('-').split('__')[0] in {v.split('__')[0] for v in available} and k.lstrip('-')!='ICSA__Rate'):raise ValueError('Unknown input '+k)
            return ' '.join(k for k in tokens if k.lstrip('-') in available)
        spec['Inputs']=spec.Inputs.map(active)
        spec=spec[spec.Inputs.str.split().map(lambda a:len(set(k.lstrip('-').split('__')[0] for k in a))>=2)]
    return spec.merge(pd.read_csv(IN/'rationale.csv'),on='ID',how='left',validate='one_to_one').fillna('')
def sections(b):
    return {'Labor':'Economy','Inflation':'Economy','Housing':'Economy','Growth':'Economy','Consumption':'Economy','TransportEnergy':'Economy','Activity':'Economy','Credit':'Policy','PolicyLiquidity':'Policy','Surprise':'Expectations','Surveys':'Expectations','Markets':'Markets'}.get(b,'Economy')
def finite(x):return x[np.isfinite(x)]
def raw(k):
    """Dated native history, including revisions or the original survey ledger."""
    if k.startswith('Evt'):
        q=frame('event_news')
        return q[q.Series==k[3:]].copy()
    if (RAW/(k+'.parquet')).exists():
        from data_manager import vendor
        return vendor(k)
    q=p1('events')
    if k not in set(q.Series):raise KeyError(k)
    return q[q.Series.eq(k)].copy()
def feature(k):return pd.read_parquet(OUT/'economic_features_daily.parquet',columns=[k])[k]
def factor(k,asof=None):
    a=pd.read_parquet(OUT/'exploratory_factors_daily.parquet',columns=[k])[k]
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

def contributions(k):
    z=frame('factor_component_contributions')
    a=z.loc[:,z.columns.str.startswith(k+'|')].copy()
    a.columns=a.columns.str.split('|',regex=False).str[-1]
    return a

def indicator(k):
    return pd.read_parquet(OUT/'econ_data_daily.parquet',columns=[k])[k]

def universe():
    file=ROOT/'universe.xlsx'
    if not file.exists():
        pd.read_csv(IN/'universe.csv',keep_default_na=False).to_excel(file,index=False)
    q=pd.read_excel(file,keep_default_na=False)
    if q.Series.duplicated().any() or not q.Series.str.fullmatch('[A-Za-z][A-Za-z0-9_]*').all():raise ValueError('Series IDs must be unique')
    if not q.Enabled.isin([1,0]).all():raise ValueError('Enabled must be 1 or 0')
    return q[q.Enabled==1].copy()
