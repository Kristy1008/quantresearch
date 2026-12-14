"""Reproducible monthly state/transition observations and simple continuous exposure tests."""
from base import *
from evaluation import relationships
def ledger(l,reg):
    idx=l.index
    sectors=C['sectors']
    records=[]
    for method,q in reg.groupby('Method'):
        q=q.sort_values('Date')
        j=idx.get_indexer(q.Date)
        for h in H+[0]:
            a=q.copy()
            ix=j
            if not h:
                a=a[a.Entry].copy()
                ix=idx.get_indexer(a.Date)
                end=np.r_[ix[1:],len(idx)]
                valid=(end<len(idx))
                # Unclassified months break the regime. Never bridge a gap.
                valid&=np.r_[np.diff(a.Episode)==1,False]
                last=q.groupby('Episode').Date.max().reindex(a.Episode)
                valid&=end-idx.get_indexer(last)<=25
            else:end=ix+h;valid=end<len(idx)
            a=a.iloc[np.flatnonzero(valid)].copy()
            starts=ix[valid];ends=end[valid]
            a['End']=idx[ends];a['H']=h;a['Sessions']=ends-starts
            def ret(k):
                v=l[k].values
                return 100*(v[ends]/v[starts]-1)
            a['SPX']=ret('Price')
            for k in sectors:
                price=ret('P_'+k);eps=ret('E_'+k)
                a[k]=price-a.SPX
                a[k+'_E']=eps-ret('EPS')
                a[k+'_M']=100*((100+price)/(100+eps)-(100+a.SPX)/(100+ret('EPS')))
            records.append(a)
    return pd.concat(records,ignore_index=True)
def study(l,f,reg):
    m=dates(f.index);idx=f.index;j=idx.get_indexer(m)
    primary=list(frame('core_factors_daily'))+[k for k in f if k.endswith(('Gap','Residual'))]
    z=f.loc[m,primary].values
    rows=[]
    for sector in C['sectors']:
        for h in H:
            y=target('Relative_'+sector,h)
            for typ,obs in [('Forward',y),('Concurrent',y.shift(h))]:
                u=obs.loc[m].values[:,None]
                d=relationships(z,u,j,h,m.year)
                sd=np.nanstd(np.where(np.isfinite(u),z,np.nan),axis=0,ddof=1)
                rows.append(pd.DataFrame(dict(Sector=sector,Factor=primary,H=h,Timing=typ,PerSD=d['Beta']*sd,**d)))
    return pd.concat(rows,ignore_index=True)
def summaries(t):
    rows=[]
    for (method,h,code),b in t.groupby(['Method','H','Code']):
        for sector in C['sectors']:
            a=b[['Date','End','Episode',sector]].dropna()
            if a.empty:continue
            ret=a[sector];ep=ret.groupby(a.Episode).agg(['sum','count','mean'])
            omit=(ret.sum()-ep['sum'])/(len(a)-ep['count']).replace(0,np.nan)
            n=0;last=pd.Timestamp.min
            for v in a.itertuples():
                if v.Date>=last:last=v.End;n+=1
            rows.append(dict(Method=method,H=h,Code=code,Sector=sector,N=len(a),Episodes=len(ep),Disjoint=n,
                  Mean=ret.mean(),Median=ret.median(),WinRate=ret.gt(0).mean(),MinLeaveOut=omit.min(),MaxLeaveOut=omit.max(),
                  Pre2010=ret[a.Date.dt.year<2010].mean(),Since2010=ret[a.Date.dt.year>=2010].mean()))
    return pd.DataFrame(rows)
def main():
    f=frame('exploratory_factors_daily');l=frame('target_levels');r=frame('regimes')
    t=ledger(l,r)
    save(t,'sector_episodes');write(summaries(t),'sector_regime_summary')
    z=study(l,f,r);save(z,'sector_research_results')
    print('Sector observations',len(t),'continuous associations',len(z))
if __name__=='__main__':main()
