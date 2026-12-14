"""Native feature library. Output values retain their original economic sign."""
import numpy as np
from .data import *

def transform(r,h):
    s,m,y=C['windows'][r.Frequency]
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

def panel(cat,ev,sessions):
    parts=[]; bridges=[]; logs=[]; defs={}
    groups={s:d for s,d in ev.groupby('Series')}
    for r in cat.itertuples():
        info,h,rev=snapshots(groups[r.Series],r.Frequency,4*C['windows'][r.Frequency][-1]+1)
        with np.errstate(invalid='ignore',divide='ignore'):
            x,spec=transform(r,h)
            mid,_=transform(r,rev)
        info['Series']=r.Series
        info['Effective']=sessions.append(pd.DatetimeIndex([pd.NaT]))[sessions.searchsorted(info.Available,side='right')]
        logs.append(info)
        if not r.Core: continue
        defs.update(spec)
        daily=align(info,x,sessions,r.MaxAgeDays)
        # Split old-period edits from the introduction of a new period, before nonlinear scaling.
        # Multiple publication dates can share an effective close. Mark those cases in the log.
        tmp=mid.where(info.OldEdits>0,x.shift(),axis=0)
        mid_daily=align(info,tmp,sessions,r.MaxAgeDays)
        mid_daily.loc[~sessions.isin(info.Effective)]=np.nan
        parts.append(daily)
        bridges.append(mid_daily)
    df=pd.concat(parts,axis=1)
    if 'ICSA__Raw' in df and 'COVEMP' in groups:
        r=cat.loc['COVEMP']
        info,h,_=snapshots(groups['COVEMP'],'W',2)
        den=align(info,pd.DataFrame({'covered':h[:,-1]}),sessions,r.MaxAgeDays)
        df['ICSA__Rate']=100*df.ICSA__Raw/den.covered
        defs['ICSA__Rate']=dict(defs['ICSA__Raw'],Kind='Rate',Unit='%',Family='Normalized claims',
              Formula='100 × latest available ICSA / latest available covered employment',Role='Diagnostic',
              Intuition='Scale layoffs by insured employment',Limitation='Denominator is released later and can update separately')
    return df,pd.DataFrame(defs).T.rename_axis('Feature'),pd.concat(logs,ignore_index=True),pd.concat(bridges,axis=1)

def claims_corrections(ev,sessions):
    if 'ICSA' not in set(ev.Series): return ev
    b,_=bb('INJCJC Index')
    b.Period+=pd.Timedelta(days=1)
    b=b[b.Period.isin(pd.to_datetime(['2017-03-18','2018-03-17'])) & (b.Available<=C['as_of'])].copy()
    if b.empty: return ev
    b.Value*=1000
    e=ev[ev.Series=='ICSA'][['Period','Value','Available']]
    e=pd.concat([e,b]).drop_duplicates(['Period','Available'],keep='last')
    fixed=tag(e,'W','ALFRED',sessions).assign(Series='ICSA')
    fixed['Correction']=fixed.set_index(['Period','Available']).index.isin(b.set_index(['Period','Available']).index)
    return pd.concat([ev[ev.Series!='ICSA'].assign(Correction=False),fixed],ignore_index=True)

def build():
    cat=catalog()
    px=prices()
    ev,meta=events(cat,px.index)
    check=crosscheck(ev,cat)
    ev=claims_corrections(ev,px.index)
    x,defs,log,bridge=panel(cat,ev,px.index)
    from .dating import date_ledger
    ev,log,meta=date_ledger(ev,cat,log,meta)
    for name,t in [('events',ev),('release_log',log),('bridge',bridge),('prices',px),('gdp',gdp())]:
        t.to_parquet(PROC/(name+'.parquet'))
    x.to_parquet(OUT/'macro_features_daily.parquet')
    defs.to_csv(OUT/'feature_dictionary.csv')
    meta.to_csv(OUT/'macro_data_dictionary.csv',index=False)
    check.to_csv(OUT/'crosscheck.csv',index=False)
    print('Rebuilt',ev.shape,len(log),'release rows',x.shape,'features',flush=True)
    return x,defs,log,bridge,px,meta,check

if __name__=='__main__': build()
