from core import *
def make():
    f=macro();m=f.loc[at(f.index)]
    x=p1('macro_features_daily').reindex(m.index)
    p=px().reindex(m.index)
    records=[];stats=[]
    for name in ['State','Momentum','Band','Confirmed','Activity','Delta3']:
        g,i=m.RealState,m.S_Inflation
        if name=='Momentum':g,i=m.RealImpulse,m.I_Inflation
        if name=='Activity':g=m.S_Activity
        if name=='Delta3':g,i=g.diff(3),i.diff(3)
        last=prior=None;run=0
        for dt in m.index:
            a,b=g.loc[dt],i.loc[dt]
            if not np.isfinite(a+b):continue
            raw=(int(a>=0),int(b>=0));reg=raw
            if last is not None and name=='Band':
                reg=tuple(last[j] if abs(c)<C['regime_band'] else raw[j] for j,c in enumerate([a,b]))
            if name=='Confirmed' and raw!=prior and last is not None:reg=last
            new=reg!=last
            if new:run+=1
            records.append(dict(Method=name,Date=dt,Growth=a,Inflation=b,Code=2*reg[0]+reg[1],Entry=new,Episode=run,
                Previous=2*last[0]+last[1] if new and last is not None else None,SPX=p.loc[dt],ISM=x.loc[dt,'ISM_M__Raw'],
                CPI=x.loc[dt,'CPIAUCSL__Growth12'],Payroll=x.loc[dt,'PAYEMS__Growth12']))
            last=reg;prior=raw
    a=pd.DataFrame(records)
    state=a[a.Method=='State'].set_index('Date').Code
    for (method,code),b in a.groupby(['Method','Code']):
        r=b.groupby('Episode').size()
        stats.append(dict(Method=method,Code=code,Months=len(b),Runs=len(r),MedianDuration=r.median(),MaxDuration=r.max(),
               ISM=b.ISM.median(),CPI=b.CPI.median(),Payroll=b.Payroll.median(),Agreement=(b.Date.map(state)==b.Code).mean()))
    out=pd.DataFrame(stats);save(out,'regime_check');cache(a,'regimes')
    print(out.head(4).round(2).to_string(index=False))
    print(out.groupby('Method').Runs.sum())
    return a
if __name__=='__main__':make()
