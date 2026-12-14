"""Single-feature correction of previously held-out forecasts. See SUPPLEMENT.md."""
from shared import *
def main():
    f=read('panel')
    signals=list(dict.fromkeys([k for s in pd.read_csv(IN/'screen.csv').Features for k in s.split()]+
        [k for k in f if k.startswith(('S_','I_'))]+['ActivityPC']))
    prior=read('forecasts').query('H==63')
    sector=read('sector_predictions').query("Method=='State'")
    stats=[];weights=[];details=[]
    for t in ['PE','EPS','Price']+SECT:
        sec=t in SECT
        base=sector[sector.Sector==t] if sec else prior[prior.Target==t]
        base=base[['Date','End','Actual','Drift' if sec else 'Baseline']].copy()
        base.columns=['Date','End','Actual','Reference']
        base=base.sort_values('Date').set_index('Date')
        x=f.loc[base.index,signals]
        result=[]
        for yr in range(2019,END.year+1):
            train=base.End<pd.Timestamp(yr,1,1);test=base.index.year==yr
            xx=x[train];mu=xx.mean();sigma=xx.std(ddof=0)
            scale=sigma.where((sigma>1e-9)&(xx.count()>=.9*len(xx)))
            z=((x-mu)/scale).fillna(0)
            y=base.Actual-base.Reference
            beta=(z[train].T@y[train])/(z[train].pow(2).sum()+len(xx)*C['ridge'])
            pred=z[test].mul(beta,axis=1).add(base.Reference[test],axis=0)
            for k in beta.index:
                weights.append(dict(Target=t,Vintage=yr,Feature=k,TrainN=len(xx),TrainEnd=base.End[train].max(),
                        Center=mu[k],Scale=scale[k],Beta=beta[k],Active=np.isfinite(scale[k])))
            result.append(base[test].join(pred).assign(Target=t,Vintage=yr))
        d=pd.concat(result);details.append(d.reset_index())
        q=d.dropna(subset=['Actual'])
        errs=q[signals].sub(q.Actual,axis=0).values**2
        bench=(q.Reference-q.Actual).values**2
        n=len(q);block=6 if sec else 26
        rng=np.random.default_rng(C['seed']+n)
        ids=(rng.integers(0,n,(C['bootstraps'],(n+block-1)//block,1))+np.arange(block)).reshape(C['bootstraps'],-1)[:,:n]%n
        wt=np.zeros((len(ids),n));np.add.at(wt,(np.arange(len(ids))[:,None],ids),1/n)
        dist=100*(1-(wt@errs)/(wt@bench)[:,None])
        low,high=np.percentile(dist,[2.5,97.5],axis=0)
        delta=bench[:,None]-errs
        p=(1+(abs(wt@delta-delta.mean(0))>=abs(delta.mean(0))).sum(0))/(len(ids)+1)
        for i,k in enumerate(signals):
            stats.append(dict(Target=t,Feature=k,First=q.index.min(),Last=q.End.max(),N=n,Skill=100*(1-errs[:,i].mean()/bench.mean()),
                RMSE=np.sqrt(errs[:,i].mean()),ReferenceRMSE=np.sqrt(bench.mean()),Low=low[i],High=high[i],P=p[i]))
    s=pd.DataFrame(stats);s['Holm']=holm(s.P)
    save(s,'independent');save(pd.DataFrame(weights),'independent_weights')
    cache(pd.concat(details,ignore_index=True),'independent_paths')
    print('Exploratory single corrections',len(s),'positive with adjusted p<.05',len(s[(s.Skill>0)&(s.Holm<.05)]))
if __name__=='__main__':main()
