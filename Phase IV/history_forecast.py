"""Monthly walk-forward evaluation and training-only residual screens."""
from long_history import *
from functools import lru_cache
GROUPS=[POOL[k] for k in KEYS]
CI=[KEYS.index(k) for k in CORE]
ERAS=[1990,1995,2000,2003,2007,2010,2020,2022,2027]
REASONS=['Selected','Short','Sparse','Flat','Redundant','Group filled','Limit']
def basekeys(t):return ['Past_'+t]+(['Slope','Blend'] if t=='EPS' else [])
def ridge(x,y):
    return np.linalg.solve(x.T@x+.2*len(x)*np.eye(x.shape[1]),x.T@y)
def cohort(m,a,sel,t,h,w,y,fit_id,logs,params,decisions):
    # Valid observations are already restricted to mature historical labels.
    x,u,target=m[sel],a[sel],t[sel]
    n=len(x);center=x.mean(0);scale=x.std(0);scale[scale<1e-10]=1
    b=(x-center)/scale
    intercept=target.mean();beta=ridge(b,target-intercept);err=target-intercept-b@beta
    mask=np.isfinite(u);obs=mask.sum(0);den=obs.clip(1)
    avg=np.nansum(u,axis=0)/den
    raw=np.where(mask,u-avg,0);sd=np.sqrt((raw**2).sum(0)/den)
    z=raw/np.where(sd>1e-9,sd,1)
    total=n-np.argmax(mask,axis=0);coverage=obs/total
    def correlate(v):
        msk=np.isfinite(v)
        vals=np.nan_to_num(v)
        count=msk.sum(0).clip(1)
        dz=np.where(msk,u-np.nansum(np.where(msk,u,np.nan),axis=0)/count,0)
        a=vals-vals.sum(0)/count
        a=np.where(msk,a,0)
        return (a*dz).sum(0)/np.maximum(1e-12,np.sqrt((a*a).sum(0)*(dz*dz).sum(0)))
    def corrwith(v):return correlate(np.where(mask,v[:,None],np.nan))
    score=corrwith(err)
    links=np.stack([abs(corrwith(col)) for col in b.T])
    near=links.argmax(axis=0)-len(beta);mc=links.max(axis=0)
    reason=np.where(obs<36,1,np.where(coverage<.9,2,np.where(sd<1e-9,3,0)))
    ok=reason==0;selected=[];groups=set()
    order=np.argsort(-abs(score),kind='stable')
    seen=set()
    for j in order:
        seen.add(j)
        if reason[j]: continue
        if mc[j]>=.85:reason[j]=4
        elif GROUPS[j] in groups:reason[j]=5
        elif len(selected)>=2:reason[j]=6
        else:
            selected.append(j);groups.add(GROUPS[j])
            link=abs(corrwith(u[:,j]))
            change=link>mc;change[list(seen)]=False
            mc[change]=link[change];near[change]=j
    c=ridge(z[:,CI],err) if ok[CI].all() else np.empty(0)
    d=ridge(z[:,selected],err) if selected else np.empty(0)
    single=(z.T@err)/(1.2*den);single[~ok]=np.nan
    for j in range(len(KEYS)):
        decisions.append((fit_id,j,obs[j],total[j],score[j],mc[j],near[j],reason[j],avg[j],sd[j],single[j]))
    for i,beta_i in enumerate(beta):
        params.append((fit_id,'Base',i,beta_i,center[i],scale[i]))
    for kind,array,coeff in [('Core',CI,c),('Screen',selected,d)]:
        for i,v in zip(array,coeff):
            params.append((fit_id,kind,i,v,avg[i],sd[i]))
    return intercept,beta,center,scale,c,d,selected,avg,sd,single,ok
def evaluate(f,t,h,logs,params,choices):
    sec=t in SECT
    target=f['P_'+t if sec else t]
    y=100*(target.shift(-h)/target-1)
    if sec:y-=100*(f.Price.shift(-h)/f.Price-1)
    dates=at(f.index)
    dates=dates[f.loc[dates,basekeys(t)].notna().all(axis=1)]
    ii=f.index.get_indexer(dates)
    end=f.index.to_series().shift(-h).reindex(dates)
    m=f.loc[dates,basekeys(t)].to_numpy(float);a=f.loc[dates,KEYS].to_numpy(float)
    values=y.loc[dates].to_numpy();start=target.loc[dates].to_numpy()
    results=[];individual=[];fixed=None
    for yr in dates.year.unique():
        cutoff=pd.Timestamp(yr,1,1)
        allow=(end<cutoff).to_numpy()&np.isfinite(values)
        test=np.flatnonzero(dates.year==yr)
        if allow.sum()<36:continue
        for win in WINDOWS:
            width=int(win[4:]) if win.startswith('Roll') else 5 if win=='Fixed' else None
            sel=allow
            if width:
                since=cutoff-pd.DateOffset(years=width)
                sel=allow&(end>=since).to_numpy()
                if sel.sum()<36 or end[sel].iloc[0]>since+pd.DateOffset(months=2):continue
            if win=='Fixed':
                if fixed is None:continue
                fid,co,fityear=fixed
            else:
                fid=len(logs);fityear=yr
                co=cohort(m,a,sel,values,h,win,yr,fid,logs,params,choices)
                logs.append((fid,t,h,win,yr,dates[sel][0],dates[sel][-1],end[sel].iloc[0],end[sel].iloc[-1],sel.sum(),co[0]))
                if win=='Roll5' and fixed is None:fixed=fid,co,yr
            bias,beta,center,scale,c,d,pick,avg,sd,single,ok=co
            pred=bias+((m[test]-center)/scale)@beta
            z=np.nan_to_num((a[test]-avg)/np.where(sd>1e-9,sd,1))
            core=pred+z[:,CI]@c if ok[CI].all() else np.full(len(test),np.nan)
            screen=pred+z[:,pick]@d if pick else np.full(len(test),np.nan)
            clipped=pred+np.clip(z[:,pick],-3.5,3.5)@d if pick else screen
            out=pd.DataFrame(dict(Target=t,H=h,Window=win,Fit=fid,Vintage=fityear,Date=dates[test],End=end.values[test],
                Start=start[test],Actual=values[test],Base=pred,Core=core,Screen=screen,Clipped=clipped,Average=bias))
            results.append(out)
            if win=='Expanding':
                individual.append((dates[test],end.values[test],values[test],pred,pred[:,None]+z*single))
    d=pd.concat(results,ignore_index=True)
    return d,individual
def spaces(d):
    ix=[];last=pd.Timestamp.min
    for i,(a,b) in enumerate(zip(d.Date,d.End)):
        if a>=last:ix.append(i);last=b
    return ix
@lru_cache(maxsize=36)
def draws(n,block):
    rng=np.random.default_rng(C['seed']+block+n)
    idx=(rng.integers(0,n,(1999,(n+block-1)//block,1))+np.arange(block)).reshape(1999,-1)[:,:n]%n
    wt=np.zeros((len(idx),n));np.add.at(wt,(np.arange(len(idx))[:,None],idx),1/n)
    return wt
def score(a,h,k):
    n=len(a);sp=spaces(a)
    block=max(6,2*int(np.ceil(h/21)))
    err=a.Actual.values-a[k].values;ref=a.Actual.values-a.Base.values
    loss=err**2;bl=ref**2
    skill=lambda l,r:100*(1-l.mean()/r.mean()) if r.mean()>0 else np.nan
    low=high=p=np.nan
    if n>=block*4:
        wt=draws(n,block)
        low,high=np.quantile(100*(1-(wt@loss)/(wt@bl)),[.025,.975])
        delta=bl-loss
        p=(1+np.sum(np.abs(wt@(delta-delta.mean()))>=abs(delta.mean())))/2000
    return dict(First=a.Date.iloc[0],Last=a.Date.iloc[-1],Through=a.End.iloc[-1],N=n,Disjoint=len(sp),Block=block,
      Skill=skill(loss,bl),Spaced=skill(loss[sp],bl[sp]),Low=low,High=high,P=p,RMSE=np.sqrt(loss.mean()),BaseRMSE=np.sqrt(bl.mean()),
      MAE=np.abs(err).mean(),Sign=(np.sign(a.Actual.values)==np.sign(a[k].values)).mean(),MeanRMSE=np.sqrt(np.mean((a.Actual.values-a.Average.values)**2)),
      ZeroRMSE=np.sqrt(np.mean(a.Actual.values**2)))
def main():
    f=read('history_panel');logs=[];params=[];choices=[];pred=[];scores=[];singles=[];cycle=[]
    for t in TARGETS:
        for h in HORIZONS:
            d,rows=evaluate(f,t,h,logs,params,choices)
            pred.append(d)
            dates,end,actual,base,forecast=[np.concatenate(a) for a in zip(*rows)]
            groups={}
            for j,k in enumerate(KEYS):
                mask=np.isfinite(forecast[:,j]+actual)
                if not mask.any():continue
                for sample,sm in [('Max',mask),('Matched',mask&np.isfinite(forecast).all(axis=1))]:
                    if not sm.any():continue
                    s=pd.DataFrame(dict(Date=dates[sm],End=end[sm]))
                    skill=100*(1-np.mean((actual[sm]-forecast[sm,j])**2)/np.mean((actual[sm]-base[sm])**2))
                    row=dict(Target=t,H=h,Feature=k,Sample=sample,First=s.Date.min(),Last=s.Date.max(),N=len(s),Disjoint=len(spaces(s)),Skill=skill)
                    groups.setdefault(sm.tobytes(),[]).append((row,j))
                    singles.append(row)
            for raw,tests in groups.items():
                use=np.frombuffer(raw,dtype=bool);n=use.sum();block=max(6,2*int(np.ceil(h/21)))
                if n<4*block:continue
                w=draws(n,block)
                bl=(actual[use]-base[use])**2
                err=(actual[use,None]-forecast[use][:,[j for _,j in tests]])**2
                dist=100*(1-(w@err)/(w@bl)[:,None])
                low,high=np.quantile(dist,[.025,.975],axis=0)
                diff=bl[:,None]-err
                prob=(1+(abs(w@(diff-diff.mean(0)))>=abs(diff.mean(0))).sum(0))/2000
                for i,(row,j) in enumerate(tests):row.update(Low=low[i],High=high[i],P=prob[i])
            r=d.dropna(subset=['Actual','Base','Screen'])
            common=r.dropna(subset=['Core']).groupby('Date').size();common=common[common==len(WINDOWS)].index
            for win,a in r.groupby('Window',sort=False):
                for sample,b in [('Max',a),('Matched',a[a.Date.isin(common)])]:
                    if not len(b):continue
                    for k in ['Core','Screen','Clipped']:
                        primary=t in ['EPS','PE'] and h in [63,126,252] and win=='Expanding' and sample=='Max' and k=='Screen'
                        scores.append(dict(Target=t,H=h,Window=win,Sample=sample,Model=k,Primary=primary,**score(b.dropna(subset=[k]),h,k)))
                for left,right in zip(ERAS,ERAS[1:]):
                    b=a[(a.Date.dt.year>=left)&(a.Date.dt.year<right)]
                    if not len(b):continue
                    for k in ['Core','Screen','Clipped']:
                        part=b.dropna(subset=[k])
                        if part.empty:continue
                        e=(part.Actual-part[k])**2;v=(part.Actual-part.Base)**2
                        cycle.append((t,h,win,k,left,len(part),len(spaces(part)),100*(1-e.mean()/v.mean())))
        print('Long forecast',t,flush=True)
    results=pd.concat(pred,ignore_index=True)
    cache(results,'history_predictions')
    log=pd.DataFrame(logs,columns='Fit Target H Window Vintage First Last FirstEnd TrainEnd TrainN Intercept'.split())
    cache(log,'history_training')
    par=pd.DataFrame(params,columns='Fit Model Term Beta Center Scale'.split())
    par['Feature']=[basekeys(log.at[fid,'Target'])[j] if k=='Base' else KEYS[j] for fid,k,j in par[['Fit','Model','Term']].itertuples(index=False,name=None)]
    cache(par,'history_weights')
    screen=pd.DataFrame(choices,columns='Fit Term N Span Score Correlation Near ReasonID Center Scale SingleBeta'.split())
    screen['Feature']=np.take(KEYS,screen.Term);screen['Group']=screen.Feature.map(POOL);screen['Reason']=np.take(REASONS,screen.ReasonID)
    screen['Nearest']=[KEYS[j] if j>=0 else basekeys(log.at[i,'Target'])[j] for i,j in zip(screen.Fit,screen.Near)]
    cache(screen,'history_screen')
    signals=pd.DataFrame(singles)
    valid=signals.P.notna()
    signals.loc[valid,'Holm']=holm(signals.loc[valid,'P'])
    save(signals,'history_single')
    save(pd.DataFrame(cycle,columns='Target H Window Model Era N Disjoint Skill'.split()),'history_cycles')
    out=pd.DataFrame(scores);o=out.Primary
    assert o.sum()==6 and out.loc[o,'P'].notna().all()
    out.loc[o,'Holm']=holm(out.loc[o,'P'])
    save(out,'history_metrics')
    print(out.loc[o,['Target','H','N','Skill','Holm']].round(3).to_string(index=False))
if __name__=='__main__':main()
