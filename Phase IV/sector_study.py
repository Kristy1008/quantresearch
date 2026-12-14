"""Observed episodes and prospective windows use separate clocks and units."""
from shared import *
from forecast import bootstrap,skill
def base():
    f=read('panel');dates=f.index
    index=stage.px().loc['1997':]
    levels=pd.DataFrame({k:native(k).PX_LAST for k in SECT},index=index.index)
    pct=levels.pct_change(fill_method=None);market=index.pct_change(fill_method=None)
    beta=pct.rolling(252,min_periods=220).cov(market).div(market.rolling(252).var(),axis=0).shift(1)
    e=f[['E_'+k for k in SECT]].div(f.EPS,axis=0)
    m=at(index.index)
    ids=index.index.get_indexer(m)
    reg=read('regimes');rows=[];windows=[]
    for method,r in reg.groupby('Method'):
        turns=r[r.Entry].Date.tolist()
        for x in r.itertuples():
            i=dates.get_loc(x.Date)
            for h in H+[0]:
                if not h and (not x.Entry or x.Episode==1 or x.Episode==len(turns)):continue
                j=i+h if h else dates.get_loc(turns[x.Episode])
                if j>=len(dates):continue
                rows.append(dict(Method=method,Date=x.Date,Code=x.Code,Episode=x.Episode,Entry=x.Entry,Previous=x.Previous,
                    H=h,End=dates[j],Sessions=j-i,Kind='Forward' if h else 'During',Growth=x.Growth,Inflation=x.Inflation,Gcut=x.Gcut,Icut=x.Icut))
    a=pd.DataFrame(rows)
    for n,u in a.groupby('Sessions'):
        b=u.copy()
        i=index.index.get_indexer(b.Date);j=i+n
        sp=100*(index.values[j]/index.values[i]-1)
        sector=100*(levels.values[j]/levels.values[i]-1)
        rel=sector-sp[:,None]
        betaadj=sector-beta.values[i]*sp[:,None]
        wealth=100*((100+sector)/(100+sp[:,None])-1)
        eps=100*(e.loc[b.End].values/e.loc[b.Date].values-1)
        pe=100*((100+wealth)/(100+eps)-1)
        cross=eps*pe/100
        assert np.nanmax(abs((eps+pe+cross)-wealth))<1e-7
        # Average outcomes from past month-end origins fully observed before the current session.
        dr=np.full_like(rel,np.nan);num=[]
        for k,loc in enumerate(i):
            prior=ids[ids+n<loc];num.append(len(prior))
            if len(prior)<12:continue
            past=levels.values[prior+n]/levels.values[prior]-index.values[prior+n,None]/index.values[prior,None]
            dr[k]=100*np.nanmean(past,axis=0)
        b['SPX']=sp;b['DriftN']=num
        block=pd.concat([pd.DataFrame(mat,index=b.index,columns=[tag+'_'+k for k in SECT]) for tag,mat in [
            ('Absolute',sector),('Relative',rel),('Beta',betaadj),('Wealth',wealth),('PriorMean',dr),('Drift',rel-dr),
            ('RelativeEPS',eps),('RelativePE',pe),('Interaction',cross)]],axis=1)
        windows.append(b.join(block))
    d=pd.concat(windows).sort_values(['Method','Date','H']).reset_index(drop=True)
    cache(d,'sector_windows')
    ids=d.columns[:d.columns.get_loc('DriftN')+1].tolist()
    records=[]
    for k in SECT:
        cols=[c for c in d if c.endswith('_'+k)]
        records.append(d[ids+cols].rename(columns={c:c.split('_')[0] for c in cols}).assign(Sector=k,Benchmark='SPX price',
               Definition='Relative = sector minus SPX, pp. Wealth = ratio return, %. No dividends.'))
    cache(pd.concat(records,ignore_index=True),'sector_records')
    return d
def calculate(d):
    # Paired run draws, common dates across sectors. Intervals are for the equal-episode mean.
    out=[];rot=[];rng=np.random.default_rng(C['seed'])
    for (method,h),a in d.groupby(['Method','H']):
        cases={'During':a} if h==0 else {'All':a,'Entry':a[a.Entry&(a.Episode>1)],'Stay':a[~a.Entry]}
        for label,r in cases.items():
            for code,u in r.groupby('Code'):
                cols=['Relative_'+k for k in SECT];z=u[cols].values
                group=u.groupby('Episode',sort=True)
                runs=group[cols].mean();b=runs.values;m=len(b)
                first=group.Date.min();lastend=group.End.max()
                lo=hi=np.full(len(cols),np.nan)
                if m>=5:
                    seed=rng.integers(0,m,(C['bootstraps'],(m+1)//2));indices=np.stack([seed,(seed+1)%m],axis=2).reshape(len(seed),-1)[:,:m]
                    lo,hi=np.quantile(b[indices].mean(1),[.025,.975],axis=0)
                spaced=[];prev=pd.Timestamp.min
                for j,row in enumerate(u.itertuples()):
                    if row.Date>=prev:spaced.append(j);prev=row.End
                rank=runs.rank(axis=1,ascending=False)
                for j,k in enumerate(SECT):
                    v=z[:,j];w=b[:,j];omit=(w.sum()-w)/(m-1) if m>1 else np.array([np.nan])
                    out.append(dict(Method=method,H=h,Sample=label,Code=code,Sector=k,N=len(u),Runs=m,Spaced=len(spaced),Absolute=u['Absolute_'+k].mean(),
                       Mean=v.mean(),Median=np.median(v),Win=(v>0).mean(),Std=v.std(ddof=1) if len(v)>1 else np.nan,
                       Q1=np.quantile(v,.25),Q3=np.quantile(v,.75),RunWin=(w>0).mean(),RunMean=w.mean(),Low=lo[j],High=hi[j],
                       Best=w.max(),Worst=w.min(),BestDate=first.iloc[w.argmax()],WorstDate=first.iloc[w.argmin()],
                       LooMin=omit.min(),LooMax=omit.max(),MeanRank=rank.iloc[:,j].mean(),RankSD=rank.iloc[:,j].std(),
                       Drift=u['Drift_'+k].mean(),Beta=u['Beta_'+k].mean(),Wealth=u['Wealth_'+k].mean(),
                       ExShock=u.loc[(u.End.dt.year<2020)|(u.Date.dt.year>=2022),cols[j]].mean(),
                       Ex2022=u.loc[(u.End.dt.year<2022)|(u.Date.dt.year>2022),cols[j]].mean(),Modern=u.loc[u.Date.dt.year>=2019,cols[j]].mean()))
                if h==63 and label=='Entry' and method in ['State','Momentum','Observable','BE']:
                    dr=a[['Drift_'+k for k in SECT]].values
                    mask=(a.Entry&(a.Episode>1)&a.Code.eq(code)).values
                    null=np.array([dr[np.roll(mask,num)].mean(0)-dr.mean(0) for num in range(len(a))])
                    for j,k in enumerate(SECT):
                        rot.append(dict(Method=method,Code=code,Sector=k,N=len(u),EntryNet=dr[mask,j].mean(),Excess=null[0,j],
                             P=(abs(null[:,j])>=abs(null[0,j])-1e-10).mean()))
    s=pd.DataFrame(out)
    save(s,'sector_stats')
    q=pd.DataFrame(rot);q['Holm']=holm(q.P);save(q,'rotation')
    print('Sector tests',len(q),'min adjusted',q.Holm.min())
def forecast(d):
    # One 11-vector per date. Only realized prior outcomes condition each forecast.
    details=[];arrays={};models=['State','Observable','Momentum','BE','CoreCPI','Band','Confirm','SixMonth','CitiPair']
    for method in models:
        a=d[(d.Method==method)&(d.H==63)]
        R=a[['Relative_'+k for k in SECT]].values;bench=a[['PriorMean_'+k for k in SECT]].values
        records=[]
        for j,r in enumerate(a.itertuples()):
            if r.Date.year<C['first_test']:continue
            train=(a.End<r.Date)&(a.Code==r.Code);n=int(train.sum())
            pred=(R[train].sum(0)+12*bench[j])/(n+12)
            details.append(pd.DataFrame(dict(Method=method,Date=r.Date,End=r.End,Code=r.Code,N=n,Sector=SECT,Drift=bench[j],Forecast=pred,Actual=R[j])))
            records.append(dict(Date=r.Date,ActualLoss=np.mean((pred-R[j])**2),ReferenceLoss=np.mean((bench[j]-R[j])**2)))
        arrays[method]=pd.DataFrame(records).set_index('Date')
    cache(pd.concat(details,ignore_index=True),'sector_predictions')
    common=arrays['State'].index
    for b in arrays.values():common=common.intersection(b.index)
    output=[]
    for k,r in arrays.items():
        r=r.loc[common];u=r.ActualLoss.values;base=r.ReferenceLoss.values;v=arrays['Observable'].loc[common].ActualLoss.values
        # Six-month circular moving blocks.
        rng=np.random.default_rng(C['seed']);n=len(u)
        draw=(rng.integers(0,n,(C['bootstraps'],(n+5)//6,1))+np.arange(6)).reshape(C['bootstraps'],-1)[:,:n]%n
        Q=100*(1-u[draw].mean(1)/base[draw].mean(1))
        output.append(dict(Method=k,N=n,VsDrift=100*(1-u.mean()/base.mean()),VsSimple=100*(1-u.mean()/v.mean()),Low=np.quantile(Q,.025),High=np.quantile(Q,.975)))
    t=pd.DataFrame(output);save(t,'sector_prediction_scores');print(t.round(2).to_string(index=False))
def main():
    a=base();calculate(a);forecast(a)
if __name__=='__main__':main()
