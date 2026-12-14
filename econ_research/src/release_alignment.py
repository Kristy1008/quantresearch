from base import *
def snapshots(d,freq,depth):
    """Return complete known trailing grids, old-period updates first for the change bridge."""
    d=d.sort_values(['Available','Period']).reset_index(drop=True)
    p=d.Period.dt.to_period(freq).array.asi8
    ords=p-p.min()+depth
    x=d.Value.to_numpy(dtype=float)
    hist=np.full(ords.max()+1,np.nan)
    last=-1
    state=[]; log=[]; intermediate=[]
    for date,idx in d.groupby('Available',sort=True).indices.items():
        valid=idx[np.isfinite(x[idx])]
        if not len(valid) and last<0: continue
        old=idx[ords[idx]<=last]
        prev=hist[last]
        hist[ords[old]]=x[old]
        rev=hist[last-depth+1:last+1].copy() if last>=0 else np.full(depth,np.nan)
        hist[ords[idx]]=x[idx]
        fresh=valid[ords[valid]>last]
        initial=last<0 and len(valid)>1
        if len(fresh):
            last=ords[fresh[-1]]
            period=d.Period.iat[fresh[-1]]
            updated=date
        log.append((date,period,updated,len(fresh) if not initial else 0,len(old),
                    bool(len(fresh) and prev==hist[last]),initial))
        state.append(hist[last-depth+1:last+1].copy())
        intermediate.append(rev)
    info=pd.DataFrame(log,columns=['Available','LatestPeriod','LastNew','NewPeriods','OldEdits','Unchanged','Seed'])
    return info,np.array(state),np.array(intermediate)

def transform(r,h):
    s,m,y=C['native'][r.Frequency]
    raw=h[:,-1]
    spec={}; values={}
    u=r.Unit
    tr=r.Transform in ['growth','growth_yoy','payroll']
    def add(k,family,w,v,unit,formula,why,limit,role='Diagnostic'):
        name=r.Series+'__'+k
        values[name]=v
        spec[name]=dict(Series=r.Series,Block=r.Block,Family=family,Kind=k,Window=w,Frequency=r.Frequency,
                        Unit=unit,Formula=formula,Intuition=why,Limitation=limit,Role=role,Direction=r.Direction)
    def avg(n): return h[:,-n:].mean(axis=1)
    add('Raw','Level',1,raw,u,'x[t]','Latest observed level','Trend or release noise','Diagnostic' if tr else 'State')
    for n in sorted(set(([4,8,13,17] if r.Transform=='claims' else [s,m])+([4] if r.Frequency=='M' else []))):
        add('MA'+str(n),'Average',n,avg(n),u,f'mean(x[t-{n-1}:t])','Suppress transitory noise',f'Mean age {(n-1)/2:g} periods','Diagnostic' if tr else 'State')
    for n in ([1,s,m] if tr else [1,m]):
        add('Change'+str(n),'Change',n,raw-h[:,-n-1],u,f'x[t] − x[t−{n}]','Recent absolute movement','Scale dependent','Impulse' if not tr else 'Diagnostic')
    if tr or r.Transform=='claims':
        for n in ([y] if r.Transform=='growth_yoy' else [s,m,y]):
            den=h[:,-n-1]
            g=np.where((den>0)&(raw>0),100*(raw/den-1),np.nan)
            add('Growth'+str(n),'Growth',n,g,'%',f'100 × (x[t]/x[t−{n}] − 1)','Compare proportional growth','Base effects','State' if tr else 'Impulse')
            if n==y: yoy=g
            if n==s:
                ann=100*((raw/den)**(y/n)-1)
                add('Annual'+str(n),'Annualized',n,np.where(den>0,ann,np.nan),'% annualized',f'100 × ((x[t]/x[t−{n}])^({y}/{n}) − 1)','Recent pace at annual rate','Amplifies outliers','Impulse')
    if r.Transform=='payroll':
        for n in [3,4,6]:
            add('Jobs'+str(n),'Payroll pace',n,(raw-h[:,-n-1])/n,u+'/month',f'(x[t] − x[t−{n}]) / {n}','Net monthly hiring','Benchmark revisions','State')
    if tr:
        v=100*(h[:,y:]/h[:,:-y]-1)
        v[h[:,:-y]<=0]=np.nan
        symbol='g[t] = '+str(y)+'-period % growth'
        unit='pp'
    else: v=h; symbol='x'; unit=u
    a=v[:,-1]
    add('Impulse','Momentum',s,a-v[:,-s-1],unit,f'{symbol} | current − lag {s}','Direction of state change','Sensitive to base date','Impulse')
    add('Accel','Acceleration',2*s,a-2*v[:,-s-1]+v[:,-2*s-1],unit,f'{symbol} | current − 2 × lag {s} + lag {2*s}','Change in speed','Noisy second difference','Impulse')
    add('Spread','MA spread',y,v[:,-s:].mean(1)-v[:,-y:].mean(1),unit,f'{symbol} | MA{s} − MA{y}','Near term versus baseline','Delayed reversals','Impulse')
    xx=np.arange(m)-(m-1)/2
    add('Slope','Trend',m,v[:,-m:]@xx/(xx@xx),unit+'/period',f'{symbol} | OLS slope on last {m} period numbers','Persistent drift','Sensitive to extremes','Impulse')
    w=v[:,-3*y:]
    full=np.isfinite(w).all(1)
    sd=w.std(1)
    add('Z','Normalization',3*y,np.where(sd>0,(a-w.mean(1))/sd,np.nan),'SD',f'{symbol} | (current − mean) / population SD over {3*y}','Deviation in local units','Adapts to long slumps')
    add('Rank','Percentile',3*y,np.where(full,(100*(w<a[:,None])+50*(w==a[:,None])).mean(1),np.nan),'percentile',f'{symbol} | midrank share × 100 over {3*y}','Robust location','Saturates at extremes')
    if r.Transform=='claims':
        low=h[:,-y:].min(1)
        add('FromLow','Stress',y,100*(raw/low-1),'%',f'100 × (x[t] / min(last {y}) − 1)','Layoff pressure from trough','Low outliers inflate signal','Impulse')
    if r.Allowed!='auto':
        keep={r.Series+'__'+s.strip() for s in r.Allowed.split(',')}|{r.Series+'__Raw'}
        if keep-set(spec): raise ValueError('Unknown transformation '+str(keep-set(spec)))
        spec={k:v for k,v in spec.items() if k in keep}
    return pd.DataFrame({k:values[k] for k in spec}).replace([np.inf,-np.inf],np.nan),spec

def align(info,values,sessions,age):
    dates=pd.DatetimeIndex(info.Available)
    ix=dates.searchsorted(sessions,side='left')-1
    out=values.iloc[np.maximum(ix,0)].set_axis(sessions)
    expired=(sessions-pd.DatetimeIndex(info.LastNew.iloc[np.maximum(ix,0)])).days>age
    return out.where(pd.Series((ix>=0)&~expired,index=sessions),axis='index')
