"""Descriptive comparisons and a deliberately small purged forecast experiment."""
from base import *
from scipy.stats import rankdata,norm
def paired(x,y):
    m=np.isfinite(x+y)
    a=np.where(m,x,0);b=np.where(m,y,0)
    n=m.sum(0);da=(a-a.sum(0)/n.clip(1))*m;db=(b-b.sum(0)/n.clip(1))*m
    v=(da**2).sum(0);u=(db**2).sum(0);c=(da*db).sum(0)
    with np.errstate(all='ignore'):
        return np.where(n>=12,c/np.sqrt(v*u),np.nan),np.where(n>=12,c/v,np.nan)
def nonoverlap(m,ix,h):
    end=np.full(m.shape[1],-1);counts=np.zeros(len(end),int)
    for i,row in zip(ix,m):
        ok=row&(i>=end);counts+=ok;end[ok]=i+h
    return counts
def relationships(x,y,ix,h,years):
    mask=np.isfinite(x+y);a=np.where(mask,x,np.nan);b=np.where(mask,y,np.nan)
    n=mask.sum(0);q=rankdata(a,axis=0,nan_policy='omit');u=rankdata(b,axis=0,nan_policy='omit')
    r,beta=paired(x,y)
    ranks=paired(q,u)[0]
    hi=q>n*.8+.5;lo=q<=n*.2+.5
    spread=np.where((hi.sum(0)>0)&(lo.sum(0)>0)&(n>=12),np.where(hi,b,0).sum(0)/hi.sum(0).clip(1)-np.where(lo,b,0).sum(0)/lo.sum(0).clip(1),np.nan)
    cuts=[1990,2008,2010,2020,2022,2024,2027]
    groups=[paired(x[(years>=i)&(years<j)],y[(years>=i)&(years<j)])[0] for i,j in zip(cuts,cuts[1:])]
    valid=np.isfinite(groups)
    consistency=np.sum((np.sign(groups)==np.sign(r))&valid,axis=0)/valid.sum(0).clip(1)
    return dict(N=n,Disjoint=nonoverlap(mask,ix,h),Pearson=r,Spearman=ranks,Beta=beta,Spread=spread,
         Consistency=np.where((valid.sum(0)>=2)&np.isfinite(r),consistency,np.nan),Eras=valid.sum(0))
def walk(x,y,m,ix,h,labels,t):
    valid=np.isfinite(x+y);pred=np.full_like(x,np.nan);ref=pred.copy()
    for yr in np.unique(m.year):
        train=(ix+h)<np.searchsorted(all_dates,np.datetime64(str(yr)+'-01-01'))
        ok=valid&train[:,None];n=ok.sum(0)
        ma=np.where(ok,x,0).sum(0)/n.clip(1);mb=np.where(ok,y,0).sum(0)/n.clip(1)
        c=np.where(ok,x-ma,0);d=np.where(ok,y-mb,0)
        var=(c*c).sum(0);beta=(c*d).sum(0)/np.maximum(var,1e-10)
        b=m.year==yr;allow=(n>=36)&(var>1e-9)
        pred[b]=np.where(allow,mb+beta*(x[b]-ma),np.nan)
        ref[b]=np.where(allow&np.isfinite(x[b]),mb,np.nan)
    mask=np.isfinite(pred+y);n=mask.sum(0)
    loss=np.where(mask,(y-pred)**2,0);base=np.where(mask,(y-ref)**2,0)
    delta=base-loss;diff=delta.sum(0)/n.clip(1)
    resid=(delta-diff)*mask
    lag=max(3,int(np.ceil(h/21))*2)
    v=(resid*resid).sum(0)
    for j in range(1,lag+1):v+=2*(1-j/(lag+1))*(resid[j:]*resid[:-j]).sum(0)
    se=np.sqrt(np.maximum(0,v))/n.clip(1)
    sig=(n>=4*lag)&(se>0)
    stats=pd.DataFrame(dict(Factor=labels,Target=t,H=h,N=n,Disjoint=nonoverlap(mask,ix,h),
            Skill=np.where(n>=12,100*(1-loss.sum(0)/base.sum(0).clip(1e-10)),np.nan),
            LossDiff=diff,Low=np.where(sig,diff-1.96*se,np.nan),High=np.where(sig,diff+1.96*se,np.nan),
            P=np.where(sig,2*norm.sf(abs(diff)/se.clip(1e-15)),np.nan),Lag=lag))
    times,fac=np.where(np.isfinite(pred))
    paths=pd.DataFrame(dict(Date=m[times],End=pd.to_datetime([all_dates[i+h] if i+h<len(all_dates) else pd.NaT for i in ix[times]]),
        Factor=labels[fac],Target=t,H=h,Prediction=pred[times,fac],Mean=ref[times,fac],Actual=y[times,0]))
    return stats,paths
def main():
    global all_dates
    f=frame('economic_factors_daily');all_dates=f.index.values
    m=dates(f.index);ix=f.index.get_indexer(m);xf=f.loc[m].values;cols=f.columns
    stocks=frame('target_levels');sect=[k.split('_',1)[1] for k in stocks if k.startswith('E_')]
    targets=['EPS','PE','Price','Total','NetEPS','PEpoints','VIX']+[a+k for k in sect for a in ['Relative_','P_','E_','M_']]
    metrics=[];tests=[];paths=[]
    for t in targets:
        for h in H:
            y=target(t,h).loc[m].values[:,None]
            d=relationships(xf,y,ix,h,m.year)
            metrics.append(pd.DataFrame(dict(Factor=cols,Target=t,H=h,**d)))
            if t in ['EPS','PE','Price']:
                b,p=walk(xf,y,m,ix,h,cols,t)
                tests.append(b);paths.append(p)
    rs=pd.concat(metrics,ignore_index=True);save(rs,'factor_target_relationships')
    a=pd.concat(tests,ignore_index=True)
    j=a.P.dropna().sort_values().index
    a.loc[j,'Holm']=np.minimum(1,np.maximum.accumulate(a.loc[j,'P'].values*np.arange(len(j),0,-1)))
    save(a,'factor_validation');save(pd.concat(paths,ignore_index=True),'validation_paths')
    q=read('factor_dictionary');weights=frame('factor_weights_history')
    q=q.set_index('Factor')
    q['Stability']=weights.groupby(['Factor','Vintage']).PriorCosine.first().groupby('Factor').median()
    q['RotationFlags']=weights.assign(Switch=weights.OtherPC>weights.PriorCosine).groupby(['Factor','Vintage']).Switch.first().groupby('Factor').sum()
    c=f.loc[m].corr(min_periods=36)
    corr=c.abs().to_numpy(copy=True);np.fill_diagonal(corr,0)
    q['Nearest']=c.columns[np.nanargmax(corr,axis=1)]
    q['Redundancy']=np.nanmax(corr,axis=1)
    q['Interpretation']=np.where(q.Method.str.startswith('PC'),'Loadings',np.where(q.Method=='Diffusion','Breadth','Directional'))
    # Align GDP to the period it describes for an independent economic diagnostic.
    g=p1('gdp');g.index=g.index.to_period('Q');qm=dates(f.index,'Q')
    gdp=g.GDP.reindex(qm.to_period('Q')).values
    q['GDP_r']=paired(f.loc[qm].values,gdp[:,None])[0]
    q['GDP_N']=np.isfinite(f.loc[qm].values+gdp[:,None]).sum(0)
    q['CFNAI_r']=paired(xf,feature('CFNAI__Raw').reindex(m).values[:,None])[0] if 'CFNAI__Raw' in read('feature_dictionary').Feature.values else np.nan
    save(q.reset_index(),'factor_comparison_results')
    print('Relationships',len(rs),'tests',len(a),'eligible',len(j),'adjusted positive improvements',len(a[(a.Skill>0)&(a.Holm<.05)]))
    # Supporting equity screen is a descriptive flag. It is never fed back to the factor fit.
    z=frame('economic_features_daily').loc[m]
    evidence=[]
    for t in ['EPS','PE','Price']:
        for h in [63,126,252]:
            d=relationships(z.values,target(t,h).loc[m].values[:,None],ix,h,m.year)
            evidence.append(pd.DataFrame(dict(Feature=z.columns,Target=t,H=h,**d)))
    u=pd.concat(evidence,ignore_index=True)
    u['Review']=(u.Disjoint>=20)&(u.Pearson.abs()>=.20)&(u.Spearman.abs()>=.15)&(u.Spearman*u.Pearson>0)&(u.Eras>=3)&(u.Consistency>=.75)
    save(u,'feature_equity_checks')
    v=read('feature_selection_results')
    v['EquityReview']=v.Feature.isin(u.loc[u.Review,'Feature']);write(v,'feature_selection_results')
if __name__=='__main__':main()
