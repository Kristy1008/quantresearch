"""Return windows are shared by date and exit. Separate runs from forward labels."""
from long_history import *
def ledger(f):
    clock=f.index;months=at(clock)
    old=read('regimes');long=read('history_regimes')
    rows=[]
    for method,a in pd.concat([long,old]).groupby('Method',sort=False):
        new=method in LONG
        a=a.reset_index(drop=True)
        ends=a[a.Entry].set_index('Episode')
        for r in a.itertuples():
            if r.Date<pd.Timestamp('1997-01-02'):continue
            i=clock.get_loc(r.Date)
            for h in ([0]+HORIZONS if new else HORIZONS[3:]):
                if h==0:
                    if not r.Entry or pd.isna(r.Previous) or r.Episode+1 not in ends.index:continue
                    leave=ends.loc[r.Episode+1]
                    if pd.isna(leave.Previous):continue
                    j=clock.get_loc(leave.Date)
                else:j=i+h
                if j>=len(clock):continue
                rows.append((method,r.Date,clock[j],r.Episode,r.Entry,r.Previous,r.Code,h,j-i,r.Growth,r.Inflation,r.Gcut,r.Icut))
    q=pd.DataFrame(rows,columns='Method Date End Episode Entry Previous Code H Sessions Growth Inflation Gcut Icut'.split())
    pairs=q[['Date','End','Sessions']].drop_duplicates().reset_index(drop=True).rename_axis('Pair').reset_index()
    q=q.merge(pairs,how='left',validate='many_to_one')
    idx=clock.get_indexer(months)
    p=f[['P_'+k for k in SECT]].to_numpy()
    e=f[['E_'+k for k in SECT]].div(f.EPS,axis=0).to_numpy()
    px=f.Price.to_numpy()
    ret=pd.DataFrame(p,index=f.index).pct_change(fill_method=None)
    bench=f.Price.pct_change(fill_method=None)
    beta=ret.rolling(252,min_periods=220).cov(bench).div(bench.rolling(252).var(),axis=0).shift(1).to_numpy()
    res=[]
    for n,b in pairs.groupby('Sessions'):
        i=clock.get_indexer(b.Date);j=i+n
        absolute=100*(p[j]/p[i]-1);sp=100*(px[j]/px[i]-1)
        relative=absolute-sp[:,None];wealth=100*((100+absolute)/(100+sp[:,None])-1)
        eps=100*(e[j]/e[i]-1);pe=100*((100+wealth)/(100+eps)-1)
        cross=eps*pe/100
        train=idx[idx+n<len(clock)]
        past=100*(p[train+n]/p[train]-(px[train+n]/px[train])[:,None])
        num=np.cumsum(np.isfinite(past),axis=0);summ=np.nancumsum(past,axis=0)
        last=np.searchsorted(train+n,i)-1
        count=np.where(last[:,None]>=0,num[last],0)
        dr=np.where(count>=12,summ[last]/np.maximum(count,1),np.nan)
        columns={tag+'_'+s:mat[:,j] for tag,mat in [('Absolute',absolute),('Relative',relative),('Beta',absolute-beta[i]*sp[:,None]),
            ('Wealth',wealth),('RelativeEPS',eps),('RelativePE',pe),('Interaction',cross),('PriorMean',dr),('Drift',relative-dr),('HistoryN',count)] for j,s in enumerate(SECT)}
        res.append(pd.DataFrame(dict(Pair=b.Pair.values,SPX=sp,**columns)))
    perf=pd.concat(res).sort_values('Pair').reset_index(drop=True)
    cache(perf,'history_sector_values');cache(q,'history_sector_dates')
    return q.join(perf.drop(columns='Pair'),on='Pair')
def stats(d):
    rng=np.random.default_rng(41191)
    rows=[]
    for (m,h),a in d.groupby(['Method','H']):
        samples={'During':a} if not h else {'All':a,'Stay':a[~a.Entry],'Entry':a[a.Entry&a.Previous.notna()]}
        for kind,b in samples.items():
            for code,z in b.groupby('Code'):
                z=z.sort_values('Date')
                v=z[['Relative_'+k for k in SECT]].values
                ep=z.Episode.to_numpy();start=z.Date.to_numpy();end=z.End.to_numpy()
                dx={k:z[[k+'_'+s for s in SECT]].values for k in ('RelativeEPS','RelativePE','Interaction','Wealth','Drift','Beta','Absolute')}
                seeds={}
                for j,s in enumerate(SECT):
                    present=np.isfinite(v[:,j])
                    if not present.any():continue
                    x=v[present,j];cats,inv=np.unique(ep[present],return_inverse=True)
                    bmeans=np.bincount(inv,weights=x)/np.bincount(inv)
                    n=len(bmeans);low=high=lo=hi=np.nan
                    if n>1:
                        leave=(bmeans.sum()-bmeans)/(n-1);lo=leave.min();hi=leave.max()
                    if n>=5:
                        if n not in seeds:
                            a0=rng.integers(0,n,(1999,(n+1)//2))
                            ids=np.stack([a0,(a0+1)%n],axis=2).reshape(len(a0),-1)[:,:n]
                            wt=np.zeros((1999,n));np.add.at(wt,(np.arange(len(ids))[:,None],ids),1/n);seeds[n]=wt
                        low,high=np.quantile(seeds[n]@bmeans,[.025,.975])
                    seq=[];last=np.datetime64('1900-01-01')
                    for l in np.flatnonzero(present):
                        if start[l]>=last:seq.append(l);last=end[l]
                    ok=present&np.isfinite(dx['RelativePE'][:,j])
                    effects={}
                    for k,col in dx.items():
                        use=ok if k in ['RelativeEPS','RelativePE','Interaction','Wealth'] else present
                        vals=col[use,j];vals=vals[np.isfinite(vals)]
                        effects[k]=vals.mean() if len(vals) else np.nan
                    rows.append(dict(Method=m,H=h,Sample=kind,Code=code,Sector=s,First=start[present][0],Last=start[present][-1],N=len(x),Runs=n,
                        Disjoint=len(seq),SpacedMean=v[seq,j].mean(),Mean=x.mean(),Median=np.median(x),Win=(x>0).mean(),RunMean=bmeans.mean(),RunWin=(bmeans>0).mean(),
                        Low=low,High=high,LooMin=lo,LooMax=hi,Best=bmeans.max(),Worst=bmeans.min(),Paired=ok.sum(),**effects))
    return pd.DataFrame(rows)
def main():
    d=ledger(read('history_panel'))
    s=stats(d);save(s,'history_sector_stats')
    print('Additional sector windows',len(d),'conditional cells',len(s))
if __name__=='__main__':main()
