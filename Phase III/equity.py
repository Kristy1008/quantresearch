"""Target-specific chronological forecasts on a common observed panel."""
from core import *
from functools import lru_cache
TARGETS=['EPS','PE','Price']
MARKET=['Y2','Real','HY','VIX','RealMove','SpreadMove']
COMMON=['RealState','RealImpulse','S_Inflation','I_Inflation','S_Credit','S_PolicyLiquidity','S_Labor']
NEWS=['Citi','Bloomberg','BEGrowth','BEInflation']
OWN=['OwnActivity30','OwnPrice30']
PRIORS={'EPS':['I_Activity','S_Consumption','I_Labor','BEGrowth','Breadth'],
        'PE':['S_Inflation','I_Inflation','BEInflation','S_Credit','S_PolicyLiquidity','RealState'],
        'Price':['RealImpulse','S_Inflation','I_Credit','Citi','BEGrowth']}
def panel():
    f=macro();z=px().loc['1997':]
    eps=file_series('SPXForward').BEST_EPS.reindex(z.index)
    prices=pd.DataFrame(dict(Price=z,EPS=eps,PE=z/eps))
    v=prices.where(prices>0)
    for k in ['Y2','Real','HY','VIX']:
        q=file_series(k)
        if len(q):v[k]=q.PX_LAST.reindex(v.index).ffill(limit=3)
    if 'Real' in v:v['RealMove']=v.Real.diff(21)*100
    if 'HY' in v:v['SpreadMove']=v.HY.diff(21)*100
    for k in TARGETS:
        for n in H:v[k+str(n)]=np.log(v[k]).diff(n)*100
    g1,g2=file_series('SPX1'),file_series('SPX2')
    v['Carry']=np.log(g2.BEST_EPS/g1.BEST_EPS)*100 if len(g1) and len(g2) else np.nan
    v=v.reindex(f.index).join(f.select_dtypes('number'))
    v['HotGrowth']=v.RealState.clip(lower=0)*v.S_Inflation.clip(lower=0)
    v['WeakTail']=v.RealState.clip(upper=0)**2
    candidates={k:r.Group for r in pd.read_csv(IN/'candidates.csv').itertuples() for k in r.Features.split()}
    x=p1('macro_features_daily')
    v=v.join(x[[k for k in candidates if k in x]])
    missing=[k for k in candidates if k not in v]
    if missing:print('Missing candidates',missing)
    store=pd.DataFrame({'Feature':list(candidates),'Group':list(candidates.values()),'Present':[k in v for k in candidates]})
    save(store,'universe')
    cache(v,'equity_inputs')
    return v,{k:g for k,g in candidates.items() if k in v}
def label(v,h):
    a=np.log(v[TARGETS]);y=(a.shift(-h)-a)*100
    y['Roll']=v.Carry*h/252;y['Net']=y.EPS-y.Roll
    y['End']=v.index.to_series().shift(-h)
    assert (y.Price-y.EPS-y.PE).abs().max()<1e-9
    return y
def history(t):return [t+str(h) for h in H]
def predict(v,candidates,h):
    weeks=at(v.index,'W-FRI');a=label(v,h).loc[weeks]
    market=[k for k in MARKET if k in v]
    x=v.loc[weeks]
    ok=x[market+sum([history(t) for t in TARGETS],[])].notna().all(axis=1)
    ok&=a[TARGETS].notna().all(axis=1)|a.End.isna()
    x=x[ok];a=a.loc[x.index]
    results=[];weights=[];screen=[];ablate=[]
    for year in range(C['validation'],END.year+1):
        cutoff=pd.Timestamp(year,1,1)
        tr=a.index[a.End<cutoff];te=x.index[x.index.year==year]
        if len(tr)<110 or not len(te):continue
        assert a.loc[tr,'End'].max()<te.min()
        raw=x.loc[tr];center=raw.mean();sd=raw.std(ddof=0);coverage=raw.count()/len(raw)
        z=((x-center)/sd.where(sd>1e-9)).fillna(0)
        cols=list(x);loc={k:i for i,k in enumerate(cols)}
        X=z.loc[tr].values.astype(float);T=z.loc[te].values.astype(float)
        gram=X.T@X;pen=C['penalty_fraction']*len(tr)
        for target in TARGETS:
            Y=a.loc[tr,target].values;intercept=Y.mean();y=Y-intercept;rhs=X.T@y
            prev=history(target);base=prev+([] if target=='EPS' else market)
            def fit(names):
                j=[loc[k] for k in names]
                coef=np.linalg.solve(gram[np.ix_(j,j)]+np.eye(len(j))*pen,rhs[j])
                return coef,T[:,j]@coef+intercept,X[:,j]@coef
            resid=y-fit(base)[2]
            score=X.T@resid/len(tr)/max(1e-12,resid.std())
            selected=[];used=[];log=[]
            for k in sorted(candidates,key=lambda name:-abs(score[loc[name]])):
                g=candidates[k];j=loc[k]
                competing=base+selected
                corrs=[abs(gram[loc[n],j]/np.sqrt(max(1e-12,gram[j,j]*gram[loc[n],loc[n]]))) for n in competing]
                best=max(corrs)
                if coverage[k]<C['min_coverage']:reason='Coverage'
                elif not sd[k]>1e-9:reason='Flat'
                elif best>=C['correlation_limit']:reason='Redundant'
                elif g in used:reason='Group filled'
                elif len(used)>=C['max_features']:reason='Limit'
                else:
                    reason='Retained';selected.append(k);used.append(g)
                log.append(dict(Year=year,Target=target,H=h,Feature=k,Group=g,Coverage=coverage[k],Score=score[j],MaxCorr=best,
                        Nearest=competing[int(np.argmax(corrs))],Reason=reason))
            screen.extend(log)
            prior=PRIORS[target]
            specs={'History':prev,'Market':market,'HistoryMarket':prev+market,'Base':base,'Represent':COMMON,'Published':NEWS,
                'Custom':OWN,'Prior':prior,'TargetOnly':selected,'Shared':COMMON+NEWS,'Extended':base+selected,
                'BaseNews':base+NEWS,'BaseCustom':base+OWN,'BaseState':base+COMMON,'BasePrior':base+prior,
                'Curved':base+prior+['WeakTail','HotGrowth'],'NewsPlus':base+NEWS+COMMON}
            if target=='EPS' and x.Carry.notna().any():
                specs['HistoryCarry']=prev+['Carry']
                specs['CarryPlus']=prev+['Carry']+selected
            predictions={'Zero':np.zeros(len(te)),'Mean':np.repeat(intercept,len(te)),
                         'Momentum':x.loc[te,target+str(h)].values}
            def write(name,terms,co,bias):
                for key,w in zip(terms+['Intercept'],list(co)+[bias]):
                    nz=key!='Intercept' and name!='Momentum'
                    weights.append(dict(Year=year,Target=target,H=h,Model=name,Feature=key,Beta=w,Center=center[key] if nz else 0,
                        Scale=sd[key] if nz else 1,First=tr.min(),Last=a.loc[tr,'End'].max(),TrainN=len(tr)))
            for name,terms in specs.items():
                terms=list(dict.fromkeys(k for k in terms if k in x and sd[k]>1e-9))
                b,p,_=fit(terms)
                predictions[name]=p;write(name,terms,b,intercept)
            write('Mean',[],[],intercept);write('Zero',[],[],0);write('Momentum',[target+str(h)],[1],0)
            for group in sorted(set(candidates.values())):
                kept=[k for k in selected if candidates[k]!=group]
                without=fit(base+kept)[1]
                for dt,b,c in zip(te,without,predictions['Extended']):
                    ablate.append(dict(Date=dt,Target=target,H=h,Group=group,Active=group in used,Without=b,Full=c,Y=a.at[dt,target]))
            rec=pd.DataFrame(predictions,index=te)
            rec['Target']=target;rec['H']=h;rec['Actual']=a.loc[te,target];rec['End']=a.loc[te,'End'];rec['Roll']=a.loc[te,'Roll']
            rec['Net']=a.loc[te,'Net'];results.append(rec)
    d=pd.concat(results).rename_axis('Date').reset_index()
    b={t:d.loc[d.Target==t].set_index('Date') for t in TARGETS}
    delta=b['Price'].Shared-b['EPS'].Shared-b['PE'].Shared
    assert delta.abs().max()<1e-8
    out=d[d.Target=='Price'].Date
    for k,vv in [('Components','Extended'),('PartsPrior','BasePrior'),('PartsBase','Base'),('Twin','Shared')]:
        d.loc[out.index,k]=out.map(b['EPS'][vv]+b['PE'][vv])
    return d,weights,screen,ablate
@lru_cache(maxsize=12)
def blocks(n,h):
    L=max(8,2*int(np.ceil(h/5)));R=C['replications'];rng=np.random.default_rng(C['seed']+n+h)
    start=rng.integers(0,n,(R,(n+L-1)//L))
    sample=((start[:,:,None]+np.arange(L))%n).reshape(R,-1)[:,:n]
    w=np.zeros((R,n));np.add.at(w,(np.arange(R)[:,None],sample),1/n)
    return w
def skill(y,p,b):return 100*(1-np.mean((y-p)**2)/np.mean((y-b)**2))
def evaluate(d):
    rows=[];comparison=[];split=[]
    for (t,h),r in d.dropna(subset=['Actual']).groupby(['Target','H']):
        methods=[c for c in r if c not in ['Date','Target','H','Actual','End','Roll','Net'] and r[c].notna().all()]
        y=r.Actual.values;P=r[methods].values
        sq=(y[:,None]-P)**2
        n=len(y);wt=blocks(n,h);b=wt@sq;mask=np.zeros(n,dtype=bool);last=pd.Timestamp.min
        for j,(dt,end) in enumerate(zip(r.Date,r.End)):
            if dt>=last:mask[j]=True;last=end
        subs={'Early':r.End.dt.year<2020,'Recent':r.Date.dt.year>=2022,'ExShock':(r.End.dt.year<2020)|(r.Date.dt.year>=2022),'Spaced':mask}
        for j,m in enumerate(methods):
            f=P[:,j]
            rows.append(dict(Target=t,H=h,Model=m,N=n,RMSE=sq[:,j].mean()**.5,MAE=abs(y-f).mean(),R2=skill(y,f,r.Mean.values),
                Direction=(np.sign(f)==np.sign(y)).mean(),Up=(y>0).mean(),PredUp=(f>0).mean(),Bias=(f-y).mean(),
                Declines=int((y<0).sum()),Alerts=int((f<0).sum()),DownHits=int(((f<0)&(y<0)).sum()),
                FalseAlerts=int(((f<0)&(y>=0)).sum()),DownRecall=(f[y<0]<0).mean(),UpRecall=(f[y>0]>0).mean(),
                Precision=(y[f<0]<0).mean() if (f<0).any() else np.nan,
                Balanced=((f[y>0]>0).mean()+(f[y<0]<0).mean())/2,
                IC=np.corrcoef(f,y)[0,1] if f.std()>1e-10 else np.nan))
        for base in (['Base','Mean','Extended'] if t=='Price' else ['Base','Mean']+(['HistoryCarry'] if 'HistoryCarry' in methods else [])):
            i=methods.index(base)
            for j,m in enumerate(methods):
                if base==m:continue
                vals=100*(1-b[:,j]/b[:,i]);lo,hi=np.percentile(vals,[2.5,97.5])
                dif=(sq[:,i]-sq[:,j]).mean()
                p=(1+sum(np.abs(b[:,i]-b[:,j]-dif)>=abs(dif)))/(len(wt)+1)
                primary=h==C['primary'] and (base,m)==(('Extended','Components') if t=='Price' else ('Base','Extended'))
                comparison.append(dict(Target=t,H=h,Model=m,Base=base,N=n,Skill=skill(y,P[:,j],P[:,i]),Low=lo,High=hi,P=p,Primary=primary,
                    SpacedN=int(mask.sum()),**{k:skill(y[s],P[s,j],P[s,i]) for k,s in subs.items()}))
        if t=='EPS':
            split.append(dict(H=h,MeanChange=y.mean(),MeanRoll=r.Roll.mean(),MeanNet=r.Net.mean(),MedianNet=r.Net.median(),
                 Positive=(y>0).mean(),PositiveNet=(r.Net>0).mean(),SignSwitch=(np.sign(y)!=np.sign(r.Net)).mean(),
                 CarryVsZero=skill(y,r.Roll.values,r.Zero.values)))
    cv=pd.DataFrame(comparison)
    for keep in [cv.Primary,~cv.Primary]:cv.loc[keep,'Holm']=holm(cv.loc[keep,'P'])
    save(pd.DataFrame(rows),'metrics');save(cv,'comparisons');save(pd.DataFrame(split),'carry')
    print(cv[cv.Primary].round(3).to_string(index=False))
def main():
    v,c=panel();pred=[];weights=[];decisions=[];drops=[];parts=[]
    for h in H:
        r,b,s,a=predict(v,c,h);pred.append(r);weights+=b;decisions+=s;drops+=a
        u={k:r[(r.Target==k)&r.Actual.notna()].set_index('Date') for k in TARGETS}
        x,y=u['EPS'],u['PE']
        parts.append(dict(H=h,N=len(x),ActualCorr=x.Actual.corr(y.Actual),ForecastCorr=x.Extended.corr(y.Extended),
            ErrorCorr=(x.Actual-x.Extended).corr(y.Actual-y.Extended),Offset=(x.Extended*y.Extended<0).mean(),
            IdentityError=(u['Price'].Shared-u['Price'].Twin).abs().max()))
    d=pd.concat(pred,ignore_index=True)
    net=[]
    for h,u in d[(d.Target=='EPS')&d.Net.notna()].groupby('H'):
        for name in ['Base','Extended','HistoryCarry','CarryPlus']:
            if name not in u:continue
            a=u[name]-u.Roll
            net.append(dict(H=h,Model=name,NetDirectional=(np.sign(a)==np.sign(u.Net)).mean(),
                NetVsZero=skill(u.Net,a,0),NetMAE=(a-u.Net).abs().mean(),NetPredUp=(a>0).mean()))
    save(pd.DataFrame(net),'net_check')
    save(pd.DataFrame(parts),'parts');cache(d,'forecasts');save(pd.DataFrame(weights),'weights')
    save(pd.DataFrame(decisions),'screening');drop=pd.DataFrame(drops).dropna(subset=['Y'])
    cache(drop,'ablated')
    result=[]
    for (t,h,g),a in drop.groupby(['Target','H','Group']):
        result.append(dict(Target=t,H=h,Group=g,Used=a.Active.mean(),Skill=skill(a.Y.values,a.Full.values,a.Without.values)))
    save(pd.DataFrame(result),'ablation');evaluate(d)
if __name__=='__main__':main()
