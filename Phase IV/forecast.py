"""Annual forecast fits, target screening, uncertainty and stored raw-unit contributions."""
from valuation import *
from functools import lru_cache
PUB=['Citi','Bloomberg','BEGrowth','BEInflation']
OWN=['OwnActivity30','OwnPrice30']
TYPES=['EPS','PE','Price']
def build(f,t,h,pool):
    w=at(f.index,'W-FRI');hist=[t+'Ret'+str(q) for q in H]
    base=hist+({'PE':BASE+['Gap'],'EPS':['Slope','Blend'],'Price':['Cost','VIX']}[t])
    dates=f.index.to_series().shift(-h)
    target=f[t];y=100*(target.shift(-h)/target-1)
    frame=pd.DataFrame(dict(Date=w,Start=target.loc[w],End=dates.loc[w],Actual=y.loc[w],ActualLevel=target.shift(-h).loc[w]),index=w)
    frame=frame[f.loc[w,base].notna().all(axis=1)]
    terms=list(dict.fromkeys(base+hist+PUB+OWN+MACRO+['ActivityPC']+list(pool)))
    results=[];weights=[];choices=[];omits=[]
    for year in range(C['first_test'],END.year+1):
        tr=frame.index[frame.End<pd.Timestamp(year,1,1)];te=frame.index[frame.index.year==year]
        if len(te)==0 or len(tr)<95:continue
        assert frame.loc[tr,'End'].max()<te.min()
        z=f.loc[tr,terms];mu=z.mean();sigma=z.std(ddof=0);quality=z.notna().mean()
        X=((z-mu)/sigma.where(sigma>1e-9)).fillna(0)
        U=((f.loc[te,terms]-mu)/sigma.where(sigma>1e-9)).fillna(0)
        Y=y.loc[tr].values;bias=Y.mean()
        def fit(cols):
            a=X[cols].values;b=U[cols].values
            gram=a.T@a
            coef=np.linalg.solve(gram+C['ridge']*len(tr)*np.eye(len(cols)),a.T@(Y-bias))
            return bias+b@coef,coef,Y-bias-a@coef
        err=fit(base)[2];score=X.T@err/(len(err)*err.std())
        sel=[];used=set()
        meta=dict(Target=t,H=h,Vintage=year)
        for k in sorted(pool,key=lambda k:-abs(score[k])):
            group=pool[k]
            compare=base+sel
            links=(X[compare].values.T@X[k].values/len(X)).__abs__()
            near=compare[int(np.argmax(links))]
            if k in base:reason='In baseline'
            elif quality[k]<.9:reason='Coverage'
            elif not sigma[k]>1e-9:reason='Flat'
            elif max(links)>=.85:reason='Redundant'
            elif group in used:reason='Group filled'
            elif len(sel)>=C['max_additions']:reason='Limit'
            else:reason='Retained';used.add(group);sel.append(k)
            choices.append(dict(**meta,Feature=k,Group=group,Score=score[k],Coverage=quality[k],Nearest=near,Correlation=max(links),Reason=reason))
        specs={'History':hist,'Macro':MACRO,'Baseline':base,'Enhanced':base+sel,'Published':PUB,'Custom':OWN,
               'HistoryMacro':hist+MACRO,'AddState':base+MACRO,'AddNews':base+PUB,'AddOwn':base+OWN,
               'AddPC':base+['ActivityPC'],'ScreenOnly':sel}
        if t=='PE':specs.update(AnchorSignals=hist+BASE,GapOnly=['Gap'],HistoryGap=hist+['Gap'])
        if t=='EPS':specs.update(SlopeOnly=['Slope'],HistorySlope=hist+['Slope'])
        p=frame.loc[te].copy()
        def record(name,cols,b,alpha,scale=True):
            for k,coef in zip(cols+['Intercept'],[*b,alpha]):
                adjust=scale and k!='Intercept'
                weights.append(dict(**meta,Model=name,Feature=k,Beta=coef,Center=mu[k] if adjust else 0,Scale=sigma[k] if adjust else 1,
                   First=tr.min(),TrainEnd=frame.loc[tr,'End'].max(),TrainN=len(tr)))
        for name,cols in specs.items():
            cols=list(dict.fromkeys(cols))
            p[name],beta,_=fit(cols);record(name,cols,beta,bias)
        p['Zero']=0.;p['Mean']=bias;p['Momentum']=f.loc[te,t+'Ret'+str(h)]
        record('Mean',[],[],bias);record('Zero',[],[],0);record('Momentum',[t+'Ret'+str(h)],[1],0,False)
        if t=='EPS':
            p['Carry']=f.loc[te,'Carry'+str(h)]
            record('Carry',['Carry'+str(h)],[1],0,False)
        for g in sorted(set(pool.values())):
            without=fit(base+[s for s in sel if pool[s]!=g])[0]
            omits.append(pd.DataFrame(dict(Date=te,Target=t,H=h,Group=g,Selected=g in used,Actual=p.Actual.values,
                 Full=p.Enhanced.values,Omitted=without)))
        p['Target']=t;p['H']=h;p['Vintage']=year
        results.append(p)
    return pd.concat(results),weights,choices,omits
def gaps(f):
    w=at(f.index,'W-FRI')
    rows=[]
    for h in H:
        y=f.Gap.shift(-h);maturity=f.index.to_series().shift(-h)
        x=f[['Gap']+AUG].dropna().reindex(w).dropna()
        for year in range(C['first_test'],END.year+1):
            a=x.index[(maturity.loc[x.index]<pd.Timestamp(year,1,1))&y.loc[x.index].notna()]
            b=x.index[x.index.year==year]
            d=pd.DataFrame(dict(Date=b,H=h,End=maturity.loc[b],ActualGap=y.loc[b],Persist=f.loc[b,'Gap']))
            for name,cols in [('AR',['Gap']),('ARplus',['Gap']+AUG)]:
                z=x.loc[a,cols];q=(x[cols]-z.mean())/z.std(ddof=0);reg=q.loc[a].values
                Y=y.loc[a].values
                beta=np.linalg.solve(reg.T@reg+len(reg)*C['ridge']*np.eye(len(cols)),reg.T@(Y-Y.mean()))
                d[name]=Y.mean()+q.loc[b].values@beta
            rows.append(d)
    cache(pd.concat(rows,ignore_index=True),'residual_forecasts')
@lru_cache(maxsize=25)
def bootstrap(n,h):
    length=max(8,2*int(np.ceil(h/5)));rng=np.random.default_rng(C['seed']+h+n);r=C['bootstraps']
    seeds=rng.integers(0,n,size=(r,(n+length-1)//length))
    indices=((seeds[:,:,None]+np.arange(length))%n).reshape(r,-1)[:,:n]
    a=np.zeros((r,n));np.add.at(a,(np.arange(r)[:,None],indices),1/n)
    return a
def skill(y,u,v):
    if not len(y):return np.nan
    return 100*(1-((y-u)**2).mean()/((y-v)**2).mean())
def compare(r,h,model,base):
    r=r.dropna(subset=['Actual',model,base]).sort_values('Date')
    y=r.Actual.values;u=r[model].values;v=r[base].values
    diff=(y-v)**2-(y-u)**2
    wt=bootstrap(len(y),max(42,h))
    dist=100*(1-wt@((y-u)**2)/(wt@((y-v)**2)))
    lo,hi=np.percentile(dist,[2.5,97.5])
    p=(1+(abs(wt@diff-diff.mean())>=abs(diff.mean())).sum())/(1+len(wt))
    ids=[];last=pd.Timestamp.min
    for i,(dt,end) in enumerate(zip(r.Date,r.End)):
        if dt>=last:ids.append(i);last=end
    part=dict(Early=r.End.dt.year<2020,Recent=r.Date.dt.year>=2022,ExShock=(r.End.dt.year<2020)|(r.Date.dt.year>=2022),Spaced=ids)
    return dict(Model=model,Base=base,N=len(y),Skill=skill(y,u,v),Low=lo,High=hi,P=p,SpacedN=len(ids),
                **{k:skill(y[s],u[s],v[s]) for k,s in part.items()})
def levels():
    d=read('level_estimates');rows=[]
    for (t,window,mode),a in d.groupby(['Target','Window','Mode']):
        r=a.pivot(index='Date',columns='Model',values='Implied')
        r['Actual']=a.groupby('Date').Actual.first();r=r.reset_index();r['End']=r.Date
        base='Anchor' if t=='PE' else 'Fundamental'
        for m in a.Model.unique():
            if m==base:continue
            primary=(t,window,mode,m)==('PE','Expanding','Replay','Joint')
            rows.append(dict(Target=t,Window=window,Mode=mode,H=0,Primary=primary,**compare(r,0,m,base)))
    for h,a in read('residual_forecasts').groupby('H'):
        r=a.rename(columns={'ActualGap':'Actual'})
        for base in ['AR','Persist']:
            rows.append(dict(Target='Residual',H=h,Primary=False,Mode='Forecast',**compare(r,h,'ARplus',base)))
    return rows
def main():
    f=read('panel')
    for h in H:f['Carry'+str(h)]=100*((f.Year2/f.Year1)**(h/252)-1)
    cache(f,'panel')
    pool={k:r.Group for r in pd.read_csv(IN/'screen.csv').itertuples() for k in r.Features.split()}
    assert set(pool)<=set(f),set(pool)-set(f)
    frames=[];weights=[];choices=[];omits=[];long=[];performance=[];parts=[]
    gaps(f);tests=levels()
    for h in H:
        records={}
        for t in TYPES:
            d,w,s,o=build(f,t,h,pool)
            records[t]=d;weights+=w;choices+=s;omits+=o
            if t=='Price':
                for model,n in [('Combined','Enhanced'),('CombinedBase','Baseline')]:
                    d[model]=100*((1+records['EPS'][n]/100)*(1+records['PE'][n]/100)-1)
                z=d.dropna(subset=['Combined','Actual'])
                u,v=[records[k].loc[z.index] for k in ['EPS','PE']]
                parts.append(dict(H=h,N=len(z),Opposed=(u.Enhanced*v.Enhanced<0).mean(),ErrorCorr=(u.Actual-u.Enhanced).corr(v.Actual-v.Enhanced),
                 ActualCorr=u.Actual.corr(v.Actual),CombinedVsDirect=skill(z.Actual,z.Combined,z.Enhanced),CombinedVsMean=skill(z.Actual,z.Combined,z.Mean)))
            cols=['Date','Target','Vintage','H','Start','End','Actual','ActualLevel']
            names=[k for k in d if k not in cols]
            r=d.reset_index(drop=True);frames.append(r)
            for model in names:
                p=r[cols].copy();p['Model']=model;p['PredictedPct']=r[model];p['PredictedLevel']=p.Start*(1+p.PredictedPct/100)
                p['ErrorLevel']=p.ActualLevel-p.PredictedLevel;p['ErrorPP']=p.Actual-p.PredictedPct
                long.append(p.dropna(subset=['PredictedPct']))
                y=p.dropna(subset=['Actual','PredictedPct'])
                performance.append(dict(Target=t,H=h,Model=model,N=len(y),RMSE=(y.ErrorPP.pow(2).mean())**.5,
                   MAE=y.ErrorPP.abs().mean(),LevelRMSE=(y.ErrorLevel.pow(2).mean())**.5,
                   Direction=(np.sign(y.Actual)==np.sign(y.PredictedPct)).mean(),Up=(y.Actual>0).mean(),
                   Declines=(y.Actual<0).sum(),Hits=((y.Actual<0)&(y.PredictedPct<0)).sum(),Misses=((y.Actual<0)&(y.PredictedPct>=0)).sum(),
                   FalseAlerts=((y.Actual>=0)&(y.PredictedPct<0)).sum(),Recall=y.loc[y.Actual<0,'PredictedPct'].lt(0).mean(),
                   Precision=y.loc[y.PredictedPct<0,'Actual'].lt(0).mean(),VsMean=skill(y.Actual,y.PredictedPct,r.loc[y.index,"Mean"])))
                base='Enhanced' if model=='Combined' else 'Baseline'
                if model!=base:tests.append(dict(Target=t,H=h,Mode='Forecast',Primary=t in ['PE','EPS'] and h==63 and model=='Enhanced',**compare(r,h,model,base)))
            if h==63:
                pairs={'EPS':[('Baseline','History'),('Baseline','HistorySlope'),('Baseline','Carry')],
                       'PE':[('HistoryGap','History'),('Baseline','AnchorSignals'),('Baseline','Zero'),('GapOnly','Zero')],
                       'Price':[('Combined','Mean'),('CombinedBase','Baseline')]}
                for challenger,reference in pairs[t]:
                    tests.append(dict(Target=t,H=h,Mode='Forecast',Primary=False,**compare(r,h,challenger,reference)))
    a=pd.concat(omits,ignore_index=True).dropna()
    cache(a,'omissions')
    save(pd.DataFrame([dict(Target=t,H=h,Group=g,Used=d.Selected.mean(),Skill=skill(d.Actual,d.Full,d.Omitted))
          for (t,h,g),d in a.groupby(['Target','H','Group'])]),'omission')
    cv=pd.DataFrame(tests)
    for sel in [cv.Primary,~cv.Primary]:cv.loc[sel,'Holm']=holm(cv.loc[sel,'P'])
    save(cv,'comparisons');save(pd.DataFrame(parts),'price_bridge');save(pd.DataFrame(performance),'metrics')
    cache(pd.concat(frames,ignore_index=True),'forecasts');cache(pd.concat(long,ignore_index=True),'forecast_records')
    save(pd.DataFrame(weights),'forecast_weights');save(pd.DataFrame(choices),'screening')
    print(cv[cv.Primary].round(3).to_string(index=False))
if __name__=='__main__':main()
