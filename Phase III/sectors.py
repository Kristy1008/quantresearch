"""Each row is one identification date, never eleven independent trials."""
from core import *
def data():
    idx=px().loc['1997':].index
    t=px().loc[idx]
    p={};e={};cov=[]
    for k in sectors():
        q=file_series(k);a=file_series(k+'BF')
        if not len(q):continue
        p[k]=q.PX_LAST.reindex(idx)
        e[k]=a.BEST_EPS.reindex(idx).where(lambda x:x>0) if len(a) else pd.Series(np.nan,index=idx)
        cov.append(dict(Sector=k,PriceFirst=p[k].first_valid_index(),PriceLast=p[k].last_valid_index(),EPSFirst=e[k].first_valid_index(),
            EPSLast=e[k].last_valid_index(),MissingPrice=p[k].loc[C['start']:].isna().sum(),MissingEPS=e[k].loc[C['start']:].isna().sum()))
    save(pd.DataFrame(cov),'sector_coverage')
    p=pd.DataFrame(p);e=pd.DataFrame(e)
    eps=file_series('SPXForward').BEST_EPS.reindex(idx)
    returns=p.pct_change(fill_method=None);r=t.pct_change(fill_method=None)
    b=returns.rolling(252,min_periods=220).cov(r).div(r.rolling(252).var(),axis=0)
    price=np.log(p.div(t,axis=0))*100
    earnings=np.log(e.div(eps,axis=0))*100
    return t,p,b,price,earnings
def observations():
    t,p,b,pr,er=data()
    d=read('regimes')
    refs=[];paths=[];keys=list(p)
    # Vectorized slices of equal market windows, with one search per month.
    origins=pd.DatetimeIndex(sorted(d.Date.unique()))
    pos=t.index.get_indexer(origins)
    for lag in list(range(-125,126,5))+[-126,-63,-21,21,63,126]:
        valid=(pos+lag>=0)&(pos+lag<len(t))
        ret=pr.values[pos[valid]+lag]-pr.values[pos[valid]]
        paths.append(pd.DataFrame(ret,columns=keys).assign(Date=origins[valid],Lag=lag,To=t.index[pos[valid]+lag]))
    cache(pd.concat(paths,ignore_index=True).sort_values(['Date','Lag']),'transition_path')
    for method,dates in d.groupby('Method',sort=False):
        transitions=dates[dates.Entry].Date.tolist()
        for a in dates.itertuples():
            loc=t.index.get_loc(a.Date)
            def add(kind,h,i,j):
                if i>=0 and j<len(t):
                    refs.append(dict(Method=method,Date=a.Date,Code=a.Code,Entry=a.Entry,Episode=a.Episode,Previous=a.Previous,
                                 Window=kind,H=h,Start=t.index[i],End=t.index[j],Left=i,Right=j))
            for h in H:
                add('Next',h,loc,loc+h);add('Prior',h,loc-h,loc)
            if a.Entry and a.Episode<len(transitions):
                add('During',0,loc,t.index.get_loc(transitions[a.Episode]))
    a=pd.DataFrame(refs);i=a.Left.values;j=a.Right.values
    relative=pr.values[j]-pr.values[i];eps=er.values[j]-er.values[i]
    beta=100*((p.values[j]/p.values[i]-1)-b.values[i]*(t.values[j]/t.values[i]-1)[:,None])
    out=a.drop(columns=['Left','Right']).copy()
    for tag,mat in [('R',relative),('B',beta),('E',eps),('V',relative-eps)]:
        out=out.join(pd.DataFrame(mat,columns=[tag+'_'+k for k in keys]))
    out['Sessions']=j-i
    cache(out,'sector_windows')
    return out,keys
def choose(a,kind):
    if kind=='Entry':return a[a.Entry&(a.Episode>1)]
    if kind=='Stay':return a[~a.Entry]
    if kind=='During':return a[a.Episode>1]
    return a
def stats(d,keys):
    results=[];rng=np.random.default_rng(C['seed'])
    for (method,w,h),a in d.groupby(['Method','Window','H']):
        for kind in (['Next','Entry','Stay'] if w=='Next' else [w]):
            panel=choose(a,kind)
            for code,u in panel.groupby('Code'):
                for tag in ['R','B']:
                    cols=[tag+'_'+k for k in keys]
                    z=u.dropna(subset=cols)
                    if z.empty:continue
                    v=z[cols].values;runs=z.groupby('Episode')[cols].mean().values
                    # Bootstrap consecutive pairs of observed episodes of this type, equal weights per episode.
                    m=len(runs)
                    if m>=5:
                        ids=rng.integers(0,m,(C['replications'],(m+1)//2))
                        ix=np.stack([ids,(ids+1)%m],axis=2).reshape(len(ids),-1)[:,:m]
                        samples=runs[ix].mean(1)
                        lo,hi=np.percentile(samples,[2.5,97.5],axis=0)
                    else:lo=hi=np.full(len(keys),np.nan)
                    stable=z.loc[(z.End.dt.year<2020)|(z.Start.dt.year>=2022),cols]
                    late=z.loc[z.Start.dt.year>=2019,cols]
                    earlier=z.loc[z.End.dt.year<2019,cols]
                    ranks=lambda part:part.mean().rank(ascending=False).values
                    pre,post=ranks(earlier),ranks(late)
                    last=pd.Timestamp.min;spaced=[]
                    for row in z.itertuples():
                        if row.Start>=last:spaced.append(row.Index);last=row.End
                    for j,k in enumerate(keys):
                        r=v[:,j]
                        paired=z[['E_'+k,'V_'+k,'R_'+k]].dropna()
                        results.append(dict(Method=method,Window=kind,H=h,Code=code,Return=tag,Sector=k,N=len(r),Episodes=m,Spaced=len(spaced),
                            Mean=r.mean(),Median=np.median(r),Win=(r>0).mean(),Std=r.std(ddof=1) if len(r)>1 else np.nan,
                            Q1=np.quantile(r,.25),Q3=np.quantile(r,.75),RunMean=runs[:,j].mean(),RunWin=(runs[:,j]>0).mean(),Low=lo[j],High=hi[j],
                            ExShock=stable[cols[j]].mean(),Since2019=late[cols[j]].mean(),OldRank=pre[j],NewRank=post[j],
                            SpacedMean=z.loc[spaced,cols[j]].mean(),DecompN=len(paired),EPS=paired.iloc[:,0].mean(),PE=paired.iloc[:,1].mean(),
                            MatchedPrice=paired.iloc[:,2].mean()))
    a=pd.DataFrame(results);save(a,'sector_stats')
    print(a.query("Method=='State' and Window=='Entry' and H==63 and Return=='R' and Sector=='Tech'")[['Code','N','Mean','Median','Win','ExShock']])
def rotation(d,keys):
    # Preserve all cross-sector outcomes and the complete entry schedule in every shift.
    a=[]
    for method in ['State','Momentum']:
        weeks=d[(d.Method==method)&(d.H==63)&(d.Window=='Next')].sort_values('Date')
        mat=weeks[['R_'+k for k in keys]].values
        for code in range(4):
            mask=((weeks.Entry)&(weeks.Code==code)&(weeks.Episode>1)).values
            null=np.array([mat[np.roll(mask,j)].mean(0)-mat.mean(0) for j in range(len(mask))])
            for j,k in enumerate(keys):
                a.append(dict(Method=method,Code=code,Sector=k,Entries=mask.sum(),Entry=mat[mask,j].mean(),
                     Drift=mat[:,j].mean(),Excess=null[0,j],P=np.mean(abs(null[:,j])>=abs(null[0,j])-1e-10)))
    t=pd.DataFrame(a);t['Holm']=holm(t.P);save(t,'rotation')
def main():
    d,keys=observations();stats(d,keys);rotation(d,keys)
if __name__=='__main__':main()
