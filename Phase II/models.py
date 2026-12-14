"""Historical replay. No test-period tuning or adaptive choice of horizons."""
from outcomes import *
from scipy.stats import rankdata
from functools import lru_cache
MARKET=['RV5','RV21','RV63','VIX','Return21','Y2','Curve','HY','YieldMove','SpreadMove']
CATS=['Housing','Industry','Surveys','Labor','Households','Retail']
PUB=['Citi','Bloomberg','CitiInflation','BEGrowth','BEInflation']+CATS
GROUPS=['Activity','Consumption','Labor','Credit','Inflation','PolicyLiquidity','Housing']
STATE=['S_'+s for s in GROUPS];IMP=['I_'+s for s in GROUPS]
CORE=STATE+IMP
OWN=['OwnActivity30','OwnPrice30']
GAPS=['SoftGap','CreditGap','LaborGap','HousingGap','ImpulseGap','SurpriseGap']
EXTRA=['Breadth','Dispersion','EPUmonth','CitiExcess','Citi_d21','Bloomberg_d21','Citi_reverse','BEGrowth_accel','ShockPrice','ShockActivity','ActivityPC','RealState','RealImpulse']+GAPS
INTER=['ActivityHot','StateNews','ImpulseNews','LaborCredit','PriceNews']
RAW=['ICSA__Growth13','TEMPHELPS__Growth3','AWHMAN__Raw','PERMIT__Growth12','NEWORDER__Growth3','ISM_M__Raw','PPIACO__Growth12','AHETPI__Growth3']
def designs():
    return {'B':MARKET,'C':PUB,'D':CORE,'E':CORE+PUB,'F':CORE+OWN,'G':MARKET+CORE+PUB,
      'B+C':MARKET+PUB,'B+D':MARKET+CORE,'E+own':CORE+PUB+OWN,'G+own':MARKET+CORE+PUB+OWN,
      'Citi':['Citi'],'Bloomberg':['Bloomberg'],'Categories':CATS,'BECO':['BEGrowth','BEInflation'],
      'Changes':['Citi_d5','Citi_d21','Bloomberg_d5','Bloomberg_d21','BEInflation_d21','BEGrowth_d21'],
      'Extremes':['Citi_rank','CitiExcess','Citi_reverse','Bloomberg_rank','BEGrowth_accel','BEInflation_accel'],
      'State':STATE,'Impulse':IMP,'Own':OWN,'Own90':['OwnActivity90','OwnPrice90'],
      'G+cross':MARKET+PUB+CORE+INTER,'G+gaps':MARKET+PUB+CORE+['Breadth','Dispersion','SoftGap'],
      'G+noise':MARKET+PUB+CORE+['ShockActivity','ShockPrice','EPUmonth'],'RV history':MARKET[:3],'VIX only':['VIX'],
      'B+news':MARKET+OWN,'B+two':MARKET+['Citi','Bloomberg'],'B+BECO':MARKET+['BEGrowth','BEInflation']}
def base(f,m,p):
    t=m[['Y2','Curve','HY','VIX']].ffill(limit=3)
    for h in C['horizons']:t['RV'+str(h)]=p[h].RV
    t['Return21']=p[21].SPX;t['YieldMove']=t.Y2.diff(21)*100;t['SpreadMove']=t.HY.diff(21)*100
    t=t.join(f).join(pd.read_parquet(P1/'output/macro_features_daily.parquet',columns=RAW))
    return t
@lru_cache(maxsize=35)
def bootstrap(n,L,reps=1999):
    rng=np.random.default_rng(C['seed']+n+L)
    w=np.zeros((reps,n))
    k=(n+L-1)//L
    s=rng.integers(0,n,size=(reps,k))
    np.add.at(w,(np.arange(reps)[:,None],s),1)
    a=sum(np.roll(w,j,axis=1) for j in range(L))
    for j in range(n-(k-1)*L,L):a[np.arange(reps),(s[:,-1]+j)%n]-=1
    return a/n
def inference(y,a,b,L):
    # Paired circular blocks, common draws across specifications. Test mean loss differential at zero.
    y=np.asarray(y)[:,None]
    u=(y-np.asarray(a).reshape(len(y),-1))**2;v=(y-np.asarray(b).reshape(len(y),-1))**2
    w=bootstrap(len(y),L)
    U=w@u;V=w@v
    lo,hi=np.quantile(100*(1-V/U),[.025,.975],axis=0)
    prob=(1+(np.abs(U-V-(u-v).mean(0))>=np.abs((u-v).mean(0))).sum(0))/(len(w)+1)
    return np.column_stack([100*(1-v.mean(0)/u.mean(0)),lo,hi,prob])
def holm(p):
    p=np.asarray(p);i=p.argsort();a=np.empty(len(p))
    a[i]=np.minimum(1,np.maximum.accumulate(p[i]*np.arange(len(p),0,-1)))
    return a
def independent(d):
    last=pd.Timestamp.min;ids=[]
    for i,(s,e) in enumerate(zip(d.index,d.End)):
        if s>=last:ids.append(i);last=e
    return d.iloc[ids]
def skill(d,a,b):
    if len(d)<3:return np.nan
    return 100*(1-(d.Y-d[b]).pow(2).mean()/(d.Y-d[a]).pow(2).mean())
def ridge(x,y,i,penalty=None):
    return np.linalg.solve((x.T@x)[np.ix_(i,i)]+np.eye(len(i))*(C['penalty'] if penalty is None else penalty),(x.T@y)[i])
def run_one(t,p,fut,target,h):
    groups=designs()
    pool=list(dict.fromkeys(PUB+CORE+OWN+EXTRA+INTER+RAW))
    cols=list(dict.fromkeys([j for v in groups.values() for j in v]+pool))
    weeks=sample(t.index)
    z=t[cols].copy();z['Y']=fut[h][target];z['End']=z.index.to_series().shift(-h);z['Prev']=p[h][target]
    z=z.loc[weeks].dropna(subset=MARKET+CORE+PUB+OWN+['Y','End','Prev'])
    num={k:[cols.index(x) for x in v] for k,v in groups.items()}
    pi=[cols.index(x) for x in pool]
    forecasts=[];selections=[]
    for yr in range(C['first_forecast'],END.year+1):
        train=z.loc[z.End<pd.Timestamp(yr,1,1)]
        val=z[z.index.year==yr]
        if len(train)<100 or val.empty:continue
        assert train.End.max()<val.index.min()
        X=train[cols].to_numpy(float);test=val[cols].to_numpy(float)
        mu=np.nanmean(X,0);sd=np.nanstd(X,0);sd[sd<1e-8]=1
        X=np.nan_to_num((X-mu)/sd);test=np.nan_to_num((test-mu)/sd)
        Y=train.Y.values;y=Y-Y.mean()
        pred={'Mean':np.repeat(Y.mean(),len(val)),'Persistence':val.Prev.values}
        pred['A']=pred['Persistence' if target in RISK else 'Mean']
        if target=='RV':pred['VIX raw']=val.VIX.values
        gram=X.T@X;rhs=X.T@y
        def fit(i,pen=C['penalty']):
            return np.linalg.solve(gram[np.ix_(i,i)]+np.eye(len(i))*pen,rhs[i])
        residual=y-X[:,num['B']]@fit(num['B'])
        scores=X[:,pi].T@residual/(len(y)*(residual.std()+1e-12))
        chosen=np.argsort(-abs(scores))[:5]
        selected=[pi[j] for j in chosen]
        selections.append(dict(Target=target,H=h,Year=yr,LastLabel=train.End.max(),FirstTest=val.index.min(),N=len(train),
          Picked=', '.join(cols[j] for j in selected),Scores=', '.join(f'{scores[j]:.3f}' for j in chosen)))
        for k,i in {**num,'Selected':num['B']+selected,'Selected alone':selected}.items():
            pred[k]=Y.mean()+test[:,i]@fit(i)
        for k in ['G','B']:
            i=num[k];pred[k+' shrink']=Y.mean()+test[:,i]@fit(i,len(y)*.25)
        # Equal column count and autocorrelation. Rotate the training macro rows only.
        ii=num['G'][len(MARKET):];b=num['B']
        for j in range(12):
            A=np.column_stack([X[:,b],np.roll(X[:,ii],int(len(X)*(j+1)/13),axis=0)])
            pred['Null'+str(j)]=Y.mean()+test[:,num['G']]@ridge(A,y,list(range(A.shape[1])))
        forecasts.append(val[['Y','End']].assign(**pred))
    d=pd.concat(forecasts)
    d['Regime']=t.loc[d.index,'Regime']
    return d,selections
def score(d,k,h):
    non=independent(d)
    a=[v for v in d if v not in ['Y','End','Regime'] and not v.startswith('Null')]
    sq=d[a].sub(d.Y,axis=0)
    rec=pd.DataFrame(dict(Model=a,MSE=sq.pow(2).mean().to_numpy(),MAE=sq.abs().mean().to_numpy(),Bias=sq.mean().to_numpy(),
                           IC=d[a].corrwith(d.Y).values))
    for b in ['A','B']:rec['vs'+b]=100*(1-rec.MSE/rec.loc[rec.Model==b,'MSE'].iloc[0])
    rec['Target']=k;rec['H']=h;rec['N']=len(d)
    pairs=[('B','G'),('A','B'),('A','G'),('C','E'),('D','E'),('E','F'),('E','E+own'),('G','G+own'),('B','B+C'),('B','B+D'),
        ('B+C','G'),('B+D','G'),('B','Selected'),('B','B+two'),('B','B+news'),('B','B+BECO'),('G','G+cross'),('G','G+gaps'),('G','G+noise'),('B shrink','G shrink')]
    L=max(8,2*int(np.ceil(h/5)))
    results=inference(d.Y,d[[v[0] for v in pairs]],d[[v[1] for v in pairs]],L)
    cases={'Early':d[d.End.dt.year<C['split']],'Late':d[d.index.year>=C['split']],'Recent':d[d.index.year>=2022],
           'ExShock':d[(d.End.dt.year<2020)|(d.index.year>=2022)],'Spaced':non}
    cases.update(dict(list(d.groupby('Regime'))))
    inc=[]
    for (a,b),(s,lo,hi,prob) in zip(pairs,results):
        inc.append(dict(Target=k,H=h,Base=a,Model=b,N=len(d),Blocks=L,SpacedN=len(non),Skill=s,Low=lo,High=hi,P=prob,
            Primary=(k,h) in PRIMARY and (a,b)==('B','G'),**{name:skill(r,a,b) for name,r in cases.items()}))
    nulls=[skill(d,'B','Null'+str(j)) for j in range(12)]
    inc[0].update(NullMedian=np.median(nulls),NullBest=max(nulls))
    return rec,inc
def main():
    p,fut=frames()
    t=base(pd.read_parquet(OUT/'signals.parquet'),pd.read_parquet(OUT/'levels.parquet'),p)
    pred=[];pick=[];details=[];tests=[]
    for h in C['horizons']:
        for k in TARGETS:
            d,s=run_one(t,p,fut,k,h);pick+=s
            rec,inc=score(d,k,h);details.append(rec);tests+=inc
            pred.append(d.loc[:,~d.columns.str.startswith('Null')].assign(Target=k,H=h))
        print('Validated',h,flush=True)
    table=pd.DataFrame(tests);sel=table.Primary
    table.loc[sel,'Holm']=holm(table.loc[sel,'P'])
    table.loc[~sel,'Holm']=holm(table.loc[~sel,'P'])
    store(table,'increments');store(pd.concat(details),'models');store(pd.DataFrame(pick),'selection')
    pd.concat(pred).rename_axis('Date').reset_index().to_parquet(OUT/'predictions.parquet',index=False)
    print(table[sel].iloc[:,:21].round(3).to_string(index=False))
if __name__=='__main__':main()
