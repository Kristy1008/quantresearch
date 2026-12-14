"""Default historical scenario tables, using the same timing and distance rules as the interactive explorer."""
from base import *
def search(f,keys,anchor,h,method='Balanced',n=5,weights=None,start=None):
    idx=f.index;end=idx.searchsorted(pd.Timestamp(anchor),side='right')-1
    if end<0:return []
    lag=63 if method=='Trajectory' else 0
    m=dates(idx);j=idx.get_indexer(m)
    eligible=(j>=lag)&(j+h<=end)
    if start:eligible&=m>=pd.Timestamp(start)
    j=j[eligible]
    x=f[keys].values
    j=j[np.isfinite(x[j]+x[j-lag]).all(axis=1)]
    if len(j)<36 or not np.isfinite(x[end]+x[end-lag]).all():return []
    sd=x[j].std(0,ddof=1)
    groups=read('factor_dictionary').set_index('Factor').Family.reindex(keys)
    w=np.array([float((weights or {}).get(k,1.)) for k in keys])
    if method=='Balanced':w/=groups.map(groups.value_counts()).values
    if not w.sum() or min(w)<0 or not sd.min():return []
    d=(((x[j]-x[end])/sd)**2+((x[j-lag]-x[end-lag])/sd)**2)/2*w/w.sum()
    keep=[]
    for i in np.argsort(d.sum(1),kind='stable'):
        if all(abs(j[i]-j[t])>=max(h,126) for t in keep):keep.append(i)
        if len(keep)>=n:break
    return [dict(Date=idx[j[i]],End=idx[j[i]+h],Method=method,H=h,Evaluation=idx[end],Distance=np.sqrt(d[i].sum()),**dict(zip(keys,d[i]))) for i in keep]
def main():
    f=frame('core_factors_daily')
    keys=[k for k in ['Growth_Balanced','LaborPulse_Balanced','Prices_Balanced','CreditSupply_Balanced','OverallBreadth63'] if k in f]
    rows=[]
    for h in H:
        for method in ['Euclidean','Balanced','Trajectory']:
            a=search(f,keys,f.index[-1],h,method)
            for t in ['Price','EPS','PE']+['Relative_'+k for k in C['sectors']]:
                z=target(t,h)
                for row in a:row[t]=z.loc[row['Date']]
            rows.extend(a)
    write(pd.DataFrame(rows),'historical_analogs')
    print('Analog observations',len(rows))
if __name__=='__main__':main()
