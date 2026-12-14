"""Descriptive event windows and macro associations. No EOD indices in release regressions."""
from models import *
from scipy.stats import t as student
def ols(x,y,lag=3):
    u=x.join(y.rename('_Y')).dropna()
    a=u.drop(columns='_Y').values.astype(float);b=u._Y.values
    # Month-level score aggregation allows arbitrary within-month dependence.
    n,k=a.shape
    inv=np.linalg.pinv(a.T@a);coef=inv@(a.T@b);e=b-a@coef
    z=pd.DataFrame(a*e[:,None],index=u.index).resample('MS').sum().values
    meat=z.T@z
    for j in range(1,lag+1):
        cov=z[j:].T@z[:-j];meat+=(1-j/(lag+1))*(cov+cov.T)
    g=len(z);se=np.sqrt(np.maximum(0,np.diag(inv@meat@inv)*g/(g-1)*(n-1)/(n-k)))
    cut=student.ppf(.975,g-1)
    return pd.DataFrame(dict(Beta=coef,Low=coef-cut*se,High=coef+cut*se,P=2*student.sf(abs(coef)/np.maximum(se,1e-12),g-1),
        Days=n,R2=1-(e@e)/((b-b.mean())**2).sum()),index=x.columns)
def events(f,p,y):
    z=pd.read_parquet(OUT/'news_by_date.parquet')
    ledger=pd.read_parquet(OUT/'event_ledger.parquet').dropna(subset=['Z'])
    single=ledger.pivot(index='Release',columns='Series',values='Z')
    samples=[]
    for name,shocks in [('Basket',z),('Joint',single),('Size',z.abs())]:
        data=shocks.reindex(f.index).dropna(how='all')
        pos=data.notna().astype(float);basis=data.fillna(0)
        # Co-release intercepts for identical date flags are redundant.
        flags=pos.T.drop_duplicates().T.add_prefix('Day_')
        X=pd.concat([basis,flags],axis=1).assign(Intercept=1.)
        hot=f.S_Inflation.loc[X.index].gt(0).astype(float)
        for period,mask in {'All':X.index.year>=2010,'Ex20-21':~np.isin(X.index.year,[2020,2021]),
           '2010-19':X.index.year<2020,'2022+':X.index.year>=2022,'Hot interaction':X.index.year>=2010}.items():
            if name=='Size' and period!='All':continue
            W=X.loc[mask]
            if period=='Hot interaction':W=W.join(W.mul(hot,axis=0).add_suffix('_hot'))
            for h,outcome in [(0,p[1]),(5,y[5]),(21,y[21])]:
                if period!='All' and h!=0:continue
                for k in ['Y2','Y10','SPX','HY','Real','BE','IG']+(SECTORS if period=='All' and name!='Size' else []):
                    dep=outcome[k].abs() if name=='Size' else outcome[k]
                    fit=ols(W,dep)
                    for shock in data:
                        sel=pos.loc[W.index,shock].eq(1)&dep.loc[W.index].notna()
                        v=fit.loc[shock].to_dict()
                        if period=='Hot interaction':
                            delta=fit.loc[shock+'_hot']
                            v.update(Cool=v['Beta'],Hot=v['Beta']+delta.Beta,**delta.to_dict())
                        samples.append(dict(Panel=name,Period=period,H=h,Target=k,News=shock,N=sel.sum(),**v))
    table=pd.DataFrame(samples)
    main=(table.Panel=='Basket')&(table.H==0)&(table.Target=='Y2')&(table.Period=='All')
    for m in [main,~main]:table.loc[m,'Holm']=holm(table.loc[m,'P'])
    store(table,'events')
    ev=ledger[ledger.Release.isin(f.index)]
    agg=ev.groupby('Series').apply(lambda a:pd.Series(dict(N=len(a),WidthAbsZ=a.Width.corr(a.Z.abs(),method='spearman'),
       MedianPoll=a.PollN.median(),Clipped=(a.Z.abs()==4).sum())))
    store(agg.reset_index(),'disagreement')
    # Calendar quarters. News dated on all days, and wholly completed quarters only.
    closes=close().resample('QE').last().pct_change(fill_method=None).mul(100).loc[f.index[0]:END]
    q=z.resample('QE').sum(min_count=1).reindex(closes.index).assign(Intercept=1.)
    rows=[]
    for lag in [0,1]:
        dep=closes.shift(-lag)
        for name,keep in [('All',np.ones(len(q),bool)),('Ex20-21',~np.isin(q.index.year,[2020,2021])&~np.isin(q.index.shift(lag,freq='QE').year,[2020,2021]))]:
            fit=ols(q.loc[keep],dep,6)
            rows.append(dict(Period=name,Lead=lag,N=fit.Days.iloc[0],R2=fit.R2.iloc[0],Activity=fit.Beta.Activity,Price=fit.Beta.Price))
    store(pd.DataFrame(rows),'quarters')
    print(table[main].round(4).to_string(index=False))
    print(pd.DataFrame(rows).round(4))
def matrix(f,p,y):
    idx=sample(f.index)
    m=pd.read_parquet(OUT/'levels.parquet')
    cols=PUB+OWN+CORE+GAPS+['RealState','RealImpulse','Breadth','Dispersion','ActivityPC','Acceleration','Citi_d21','Bloomberg_d21','BEGrowth_d21','BEInflation_d21','EPUmonth']
    t=f[cols].join(m[['Real','Y10','HY']].add_suffix('_level'))
    labels=TARGETS+['LogPrice','Margin','ActivityMove','InflationMove']+SECTORS+['EPS_'+k for k in SECTORS]
    rec=[]
    for h in C['horizons']:
        for desc,a in [('Same window',p[h]),('Forward',y[h])]:
            A=t.loc[idx].join(p[h][['Y2','Real','Y10','BE','HY']].add_suffix('_move'))
            B=a.loc[idx,labels+(['EqBond'] if h>=21 else [])]
            for era,sel in [('All',idx.year>=2010),('2010-19',idx.year<2020),('2022+',idx.year>=2022)]:
                c=A.loc[sel].join(B.loc[sel]);mat=c.corr().loc[A.columns,B.columns]
                n=A.loc[sel].notna().astype(int).T@B.loc[sel].notna().astype(int)
                for k in A:
                    rec.extend((desc,era,h,k,j,r,n.at[k,j]) for j,r in mat.loc[k].items())
    store(pd.DataFrame(rec,columns=['Window','Period','H','Signal','Target','R','N']),'transmission')
def main():
    f=pd.read_parquet(OUT/'signals.parquet')
    p,y=frames()
    events(f,p,y);matrix(f,p,y)
if __name__=='__main__':main()
