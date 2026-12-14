"""Recover the prior live linear maps and prove they reproduce the published time series."""
from core import *
def make():
    f=p1('macro_features_daily')
    meta=pd.read_csv(P1/'output/feature_dictionary.csv').set_index('Feature')
    choices=pd.read_csv(P1/'output/decision_history.csv')
    l=pd.read_csv(P1/'output/loadings.csv')
    factors=p1('macro_factors_daily')
    allrows=[];largest=0
    dates=f.index[~f.index.to_period('M').duplicated(keep='last')]
    for (yr,role,group),p in choices[choices.Selected].groupby(['Origin','Role','Block']):
        cols=p.Feature.tolist()
        a=f.loc[dates[dates.year<yr][-120:],cols].values
        center=np.nanmean(a,axis=0);sd=np.nanstd(a,axis=0);sd[sd<1e-10]=1
        di=meta.loc[cols,'Direction'].values.astype(float)
        transform=lambda y:np.nan_to_num(np.clip((y-center)/sd,-3.5,3.5))*di
        v=transform(a);bias=v.mean(0);z=v-bias
        w=np.ones(len(cols))/max(z.sum(1).std(),1e-9)
        ix=factors.index[factors.index.year==yr]
        test=transform(f.loc[ix,cols].values)-bias
        lf=l[(l.Vintage==yr-1)&(l.Group==group)]
        for j in ([0,1] if role=='State' else [0]):
            if j:w=lf[lf.PC==j].set_index('Feature').WeightSD.reindex(cols).values*di
            key=('Impulse_' if role=='Impulse' else '')+('PC1_' if j else 'EW_')+group
            err=np.max(abs(test@w-factors.loc[ix,key].values));largest=max(largest,err)
            if not err<1e-5:raise AssertionError((key,yr,err))
            for k,c in enumerate(cols):
                allrows.append(dict(Year=yr,Block=group,Role=role,Method='PC1' if j else 'EW',Feature=c,Center=center[k],Scale=sd[k],
                      Direction=di[k],Offset=bias[k],Weight=w[k],Factor=key,
                      Loading=lf[(lf.Feature==c)&(lf.PC==j)].Loading.iloc[0] if j else np.nan))
    d=pd.DataFrame(allrows);save(d,'factor_maps');print('Component reconciliation',largest)
if __name__=='__main__':make()
