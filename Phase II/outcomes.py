"""One exchange clock. Target endpoints are observed, never forward-filled."""
from common import *
SECTORS=series().query("Type=='sector'").index.tolist()
STYLES=['GrowthValue','SmallLarge','EqualCap']
RISK=['RV','Downside','Drawdown','SectorDisp']
TARGETS=['Y2','HY','RV','SPX','Y10','Curve','Real','BE','IG','FCI','Downside','Drawdown','SectorDisp','EPS','PE','RollNet','Revenue']+STYLES
PRIMARY={('Y2',21),('HY',21),('RV',21),('SPX',63)}
RATES=['Y2','Y10','Curve','Real','BE','IG','HY']
def unit(k):
    if k in RATES:return 'bp'
    if k in ['FCI','EqBond','ActivityMove','InflationMove']:return 'points'
    if k in ['Downside','RV'] or k.startswith('Vol_'):return '% annualized'
    if k in ['EPS','PE','RollNet','Revenue','LogPrice','Margin'] or k.startswith('EPS_'):return 'log %'
    return '%'
def dd(x,h):
    a=np.lib.stride_tricks.sliding_window_view(x.to_numpy(),h+1)
    return pd.Series((a/np.maximum.accumulate(a,axis=1)-1).min(axis=1)*100,index=x.index[h:])
def build():
    f=pd.read_parquet(OUT/'signals.parquet')
    p=close().loc['1997':]
    ids=series().query("Type in ['sector','market','style']").index
    m=pd.DataFrame({k:load(k).PX_LAST.reindex(p.index) for k in ids})
    m['SPX']=p
    m['Curve']=m.Y10-m.Y2
    m['GrowthValue']=m.Growth/m.Value
    m['SmallLarge']=m.Small/p;m['EqualCap']=m.Equal/p
    eps=load('SPXForward').reindex(p.index)
    m['EPS']=eps.BEST_EPS;m['PE']=p/m.EPS
    m['Revenue']=eps.BEST_SALES;m['Margin']=m.EPS/m.Revenue
    m['VendorPE']=eps.BEST_PE_RATIO
    roll=np.log(load('SPX2').BEST_EPS/load('SPX1').BEST_EPS).reindex(p.index)
    m['Carry']=roll
    r=p.pct_change(fill_method=None)
    l=np.log(p).diff()
    sr=m[SECTORS].pct_change(fill_method=None)
    beta=sr.rolling(252,min_periods=220).cov(r).div(r.rolling(252).var(),axis=0)
    sector_eps=pd.DataFrame({k:load(k+'BF').BEST_EPS for k in SECTORS},index=m.index)
    m.loc[f.index].to_parquet(OUT/'levels.parquet')
    prev={};fwd={}
    for h in [1]+C['horizons']:
        y={k:m[k].diff(h)*100 for k in RATES}
        y['FCI']=m.FCI.diff(h)
        y['SPX']=p.pct_change(h,fill_method=None)*100
        y['RV']=l.pow(2).rolling(h).mean().mul(252).pow(.5)*100
        y['Downside']=l.clip(upper=0).pow(2).rolling(h).mean().mul(252).pow(.5)*100
        y['Drawdown']=dd(p,h)
        if h>=21:y['EqBond']=l.rolling(h).corr(-m.Y10.diff())
        for k in SECTORS+STYLES:
            x=m[k];v=x/p if k in SECTORS else x
            y[k]=v.pct_change(h,fill_method=None)*100
            y['Vol_'+k]=np.log(x).diff().pow(2).rolling(h).mean().mul(252).pow(.5)*100
            y['DD_'+k]=dd(x,h)
            if k in SECTORS:
                y['Beta_'+k]=100*x.pct_change(h,fill_method=None)-beta[k].shift(h)*y['SPX']
                y['EPS_'+k]=np.log(sector_eps[k].where(sector_eps[k]>0)).diff(h)*100
        y['SectorDisp']=pd.DataFrame({k:y[k] for k in SECTORS}).std(axis=1,skipna=False)
        for k in ['EPS','Revenue','PE','Margin']:y[k]=np.log(m[k].where(m[k]>0)).diff(h)*100
        y['LogPrice']=np.log(p).diff(h)*100
        y['RollNet']=y['EPS']-100*h/252*roll.shift(h)
        y['ActivityMove']=f.RealState.diff(h);y['InflationMove']=f.S_Inflation.diff(h)
        a=pd.DataFrame(y,index=p.index)
        assert (a.LogPrice-a.PE-a.EPS).abs().max()<1e-9
        prev[h]=a.loc[f.index];fwd[h]=a.shift(-h).loc[f.index]
        for prefix,d in [('past',prev),('future',fwd)]:
            d[h].to_parquet(OUT/f'{prefix}{h}.parquet')
    return m.loc[f.index],prev,fwd
def frames():
    return [{h:pd.read_parquet(OUT/f'{side}{h}.parquet') for h in [1]+C['horizons']} for side in ['past','future']]
def sample(idx,period='W-FRI'):
    tag=idx.to_period(period)
    return idx[~tag.duplicated(keep='last')&(tag.end_time.normalize()<=idx[-1])]
if __name__=='__main__':
    m,p,a=build()
    print(a[21][TARGETS].count())
    print((m.PE/m.VendorPE-1).abs().quantile([.5,.99]))
