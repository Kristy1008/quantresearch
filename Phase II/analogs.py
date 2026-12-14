"""Nearest episodes, standardised using only eligible prior month-end observations."""
from models import *
DIMS={'State':['RealState','S_Inflation','S_Labor','S_Housing'],
      'Momentum':['RealImpulse','I_Inflation'],
      'Path':['Real21','Real63','Real126','Price63'],
      'Surprises':['Citi','BEInflation','BEGrowth'],
      'Credit':['S_Credit','S_PolicyLiquidity'],
      'Divergences':['SoftGap','LaborGap','HousingGap']}
OPTIONS=['Equal','Balanced','Covariance']
def distance(A,t,weights,mode):
    x=(A-t)/np.maximum(A.std(0,ddof=1),1e-9)
    if mode=='Equal':return np.sqrt((x*x).mean(1))
    if mode=='Balanced':return np.sqrt((x*x)@weights)
    V=.5*np.atleast_2d(np.cov(x.T))+.5*np.eye(x.shape[1])
    return np.sqrt((np.linalg.solve(V,x.T).T*x).mean(1))
def gaps(idx):
    return (idx+pd.DateOffset(months=6)).to_numpy()[:,None]<=idx.to_numpy()[None,:]
def nearest(dist,far,k):
    selected=[]
    for i in dist.argsort():
        if all(far[i,j] or far[j,i] for j in selected):selected.append(i)
        if len(selected)==k:break
    return selected
def main():
    f=pd.read_parquet(OUT/'signals.parquet')
    for h in [21,63,126]:f['Real'+str(h)]=f.RealState.diff(h)
    f['Price63']=f.S_Inflation.diff(63)
    names=sum(DIMS.values(),[])
    weights=np.array([1/len(DIMS)/len(g) for g in DIMS.values() for _ in g])
    history=f[names]
    history.to_parquet(OUT/'analog_inputs.parquet')
    idx=sample(f.index,'M')
    u=history.loc[idx].dropna()
    far=gaps(u.index)
    test=idx[idx.year>=2018].append(pd.DatetimeIndex([END])).unique()
    rows=[];current=[]
    _,y=frames()
    for h in C['horizons']:
        keys=['SPX','Y2','HY','RV','ActivityMove','InflationMove','EPS']
        expiry=f.index.to_series().shift(-h)
        results=y[h][keys].reindex(u.index).to_numpy()
        for dt in test:
            eligible=(u.index+pd.DateOffset(months=6)<=dt)&(expiry.loc[u.index]<=dt).values
            A=u[eligible];t=history.loc[dt].to_numpy();space=far[eligible,:][:,eligible]
            if len(A)<36:continue
            for mode in OPTIONS:
                dist=distance(A.to_numpy(),t,weights,mode)
                for j,key in enumerate(keys):
                    v=results[eligible,j]
                    ok=np.isfinite(v)
                    m=nearest(dist[ok],space[ok,:][:,ok],8)
                    use=np.flatnonzero(ok)[m]
                    if dt==END:
                        for n,i in enumerate(use):
                            current.append(dict(H=h,Target=key,Metric=mode,Rank=n+1,Date=A.index[i],End=expiry.loc[A.index[i]],Distance=dist[i],Outcome=v[i]))
                    actual=y[h].at[dt,key]
                    if not np.isfinite(actual):continue
                    for k in [3,5,8]:
                        if len(use)<k:continue
                        rows.append(dict(Date=dt,End=expiry.loc[dt],LastTrainingEnd=expiry.loc[A.index[use[:k]]].max(),H=h,Target=key,
                             Metric=mode,K=k,Y=actual,Mean=v[ok].mean(),Analog=v[use[:k]].mean()))
    store(pd.DataFrame(current),'current_analogs')
    records=pd.DataFrame(rows)
    assert (records.LastTrainingEnd<=records.Date).all()
    records.to_parquet(OUT/'analog_replay.parquet')
    stat=[]
    for (k,h,mode,n),a in records.groupby(['Target','H','Metric','K']):
        gain,lo,hi,prob=inference(a.Y,a.Mean,a.Analog,6)[0]
        stat.append(dict(Target=k,H=h,Metric=mode,K=n,N=len(a),Skill=gain,Low=lo,High=hi,P=prob,
             Spaced=skill(independent(a.set_index('Date')),'Mean','Analog'),Recent=skill(a[a.Date.dt.year>=2022],'Mean','Analog')))
    stats=pd.DataFrame(stat);stats['Holm']=holm(stats.P)
    store(stats,'analog_performance')
    print(pd.DataFrame(current).query("H==21 and Target=='SPX' and Metric=='Equal'").to_string(index=False))
    print(stats.query("H==21 and Metric=='Equal' and K==5").round(2).to_string(index=False))
if __name__=='__main__':main()
