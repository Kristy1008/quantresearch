"""Retrospective only. Compare readings on identical frozen historical observations."""
from .models import *

def aligned(fa,fb,g,n=3):
    va=fa.vectors[g].iloc[:,:n]
    vb=fb.vectors[g].iloc[:,:n]
    features=va.index.union(vb.index)
    a=va.reindex(features,fill_value=0).values
    b=vb.reindex(features,fill_value=0).values
    i,j,s=match(a,b)
    angles=np.degrees(subspace_angles(a,b))
    return {int(ii+1):(int(jj+1),sign,abs(a[:,ii]@b[:,jj]),max(angles)) for ii,jj,sign in zip(i,j,s)}

def readings(a,b,keys):
    delta=b-a
    pct=(a.rank(pct=True)-b.rank(pct=True)).abs()
    return {**keys,'N':len(a),'MAD':abs(delta).mean(),'RMS':np.sqrt((delta**2).mean()),
        'Maximum':abs(delta).max(),'SignFlip':(a*b<0).mean(),
        'RegimeFlip':(np.digitize(a,[-.5,.5])!=np.digitize(b,[-.5,.5])).mean(),
        'MeanPctPoint':100*pct.mean(),'LastA':a.iloc[-1],'LastB':b.iloc[-1],'LastDelta':delta.iloc[-1]}

def sensitivity(x,defs,fits):
    month=x.loc[endrows(x.index)]
    rows=[]; heat=[]; alignment=[]
    years=sorted(fits)
    akey=2025 if 2025 in years and 2026 in years else years[-2]
    fa=fits[akey]
    ref=month[month.index.year<akey].tail(C['window'])
    def compare(aa,bb,data,case,year,after,g='Global',show=False):
        a=aa.score(data); b=bb.score(data)
        matched=aligned(aa,bb,g)
        for rank in [0]+list(matched):
            i,sign,sim,angle=matched.get(rank,(0,1,1.,np.nan))
            left=('PC'+str(rank) if rank else 'EW')+'_'+g
            right=('PC'+str(i) if i else 'EW')+'_'+g
            sa=a[left]; sb=sign*b[right]
            v=aa.W[left]; w=bb.W[right]*sign
            eff=v.dot(w.reindex(v.index,fill_value=0))/max(np.linalg.norm(v)*np.linalg.norm(w),1e-12)
            d=dict(Experiment=case,Group=g,From=year,To=after,PC=rank,Matched=i,
                   LoadingCos=sim if rank else np.nan,WeightCos=eff,MaxAngle=angle,
                   HHI_A=((v/v.abs().sum())**2).sum(),HHI_B=((w/w.abs().sum())**2).sum())
            rows.append(readings(sa,sb,d))
            if show and rank<=1:
                for date,val in (sb-sa).items():
                    heat.append([case,g,rank,year,after,date,val,sa.at[date],sb.at[date],i])
    for yr in years[1:]:
        first=fits[yr-1]; second=fits[yr]
        held=month[month.index.year<yr-1].tail(C['window'])
        for g in first.vectors.keys() & second.vectors.keys():
            compare(first,second,held,'Annual refit',yr-2,yr-1,g,True)
    # Sensitivity of identical states to several successive model vintages vs a fixed fit.
    anchor=years[max(0,len(years)-7)]
    dates=month[month.index.year<anchor].tail(60)
    for yr in years:
        if yr<anchor:continue
        compare(fits[anchor],fits[yr],dates,'Fixed history',anchor-1,yr-1,show=True)
    t=month[month.index.year<=akey].tail(C['window'])
    for case,train,params in [
        ('Frozen selection',t,{}),('Five years',ref.tail(60),{}),
        ('Expanding',month.loc[month.index.year<akey],{}),
        ('Exclude 2020–21',ref[~ref.index.year.isin([2020,2021])],{}),
        ('Clip 2.5',ref,{'clip':2.5}),('Median fill',ref,{'fill':'median'})]:
        compare(fa,Fit(train,defs,fa.cols,**params),ref,case,akey-1,akey if case=='Frozen selection' else akey-1)
    for f in fa.cols:
        if len(fa.cols)>1:
            compare(fa,Fit(ref,defs,[k for k in fa.cols if k!=f]),ref,'Remove '+f,akey-1,akey-1)
    # Pure loading experiment uses A scaling, imputation, bounds, direction, group balance and score divisors.
    z=fa.norm(t[fa.cols].values)*fa.balance
    u,_=pca(z-z.mean(0))
    original=fa.vectors['Global'].to_numpy()
    n=min(3,len(fa.cols))
    ii,jj,ss=match(original[:,:n],u[:,:n])
    a=fa.score(ref)
    for i,j,s in zip(ii,jj,ss):
        key='PC'+str(i+1)+'_Global'
        w=fa.W[key]
        new=u[:,j]*s*fa.balance/np.std((fa.z*fa.balance)@original[:,i])
        sb=pd.Series(fa.z@new,index=ref.index)
        rows.append(readings(a[key],sb,dict(Experiment='Weights only',Group='Global',From=akey-1,To=akey,
                   PC=i+1,Matched=j+1,LoadingCos=original[:,i]@(u[:,j]*s))))
        alignment.extend([[key,f,w[f],new[jj]] for jj,f in enumerate(fa.cols)])
    rows.append(readings(a.EW_Global,a.EW_Global,dict(Experiment='Weights only',Group='Global',From=akey-1,To=akey,PC=0,Matched=0)))
    # Hold the old map fixed, change only the scaler. It is a counterfactual, not an additive ANOVA.
    scale=Fit(t,defs,fa.cols)
    for k,key in enumerate(['EW_Global','PC1_Global']):
        sb=pd.Series(scale.norm(ref[fa.cols].values)@fa.W[key],index=ref.index)
        rows.append(readings(a[key],sb,dict(Experiment='Scaler only',Group='Global',From=akey-1,To=akey,PC=k,Matched=k)))
    return pd.DataFrame(rows),pd.DataFrame(heat,columns=['Experiment','Group','PC','From','To','Date','Delta','Original','Revised','Matched']),pd.DataFrame(alignment,columns=['Component','Feature','Original','Refit'])

def attribute(x,bridge,log,results):
    """At refits first reprice yesterday with the new model, then update the inputs."""
    factors=results['factors']
    parts=[]; by=[]; idx=x.index
    for yr,fit in results['fits'].items():
        days=factors.index[factors.index.year==yr]
        prior=idx[idx.get_indexer(days)-1]
        prev=x.loc[prior,fit.cols].values
        curr=x.loc[days,fit.cols].values
        temp=bridge.loc[days,fit.cols].values
        old=fit.norm(prev); updated=fit.norm(curr)
        diff=updated-old
        gap=np.isnan(prev)^np.isnan(curr)
        event=log[log.Effective.isin(days)]
        def flags(sub):
            m=pd.crosstab(sub.Effective,sub.Series)
            m=m.reindex(index=days,columns=fit.d.Series.values,fill_value=0)
            return m.values
        fresh=flags(event[event.NewPeriods>0])
        rev=flags(event[event.OldEdits>0])
        multi=flags(event)>1
        mixed=(fresh>0)&(rev>0)
        mid=np.where(mixed,fit.norm(temp)-old,0)
        ambiguous=multi | (mixed & ~np.isfinite(temp))
        missing=np.where(gap,diff,0)
        revisions=np.where(~gap & ~ambiguous,np.where(fresh>0,mid,np.where(rev>0,diff,0)),0)
        releases=np.where(~gap & ~ambiguous & (fresh>0),diff-revisions,0)
        other=diff-missing-revisions-releases
        for prefix,store in [('State',fit)]:
            columns=list(store.W.columns)
            start=old@store.W.values
            prior_reading=factors[columns].shift().loc[days].to_numpy()
            reset=start-prior_reading
            scale_move=np.zeros_like(reset)
            if yr-1 in results['fits']:
                # Replace the old normalization only where a feature survives the refit.
                prior_fit=results['fits'][yr-1]
                common=prior_fit.d.index.intersection(store.d.index)
                oldix=prior_fit.d.index.get_indexer(common)
                newix=store.d.index.get_indexer(common)
                oldz=prior_fit.norm(x.loc[prior[:1],prior_fit.cols].values)[0]
                delta=old[0,newix]-oldz[oldix]
                scale_move[0]=delta@prior_fit.W.reindex(columns=columns,fill_value=0).values[oldix]
            # A new factor has no prior-day level. Its attribution begins on the next day.
            totals=factors.loc[days,columns].values-prior_reading
            d=pd.DataFrame(dict(Date=days.repeat(len(columns)),Factor=np.tile(columns,len(days)),
                  Change=totals.ravel(),Rescale=scale_move.ravel(),Refit=(reset-scale_move).ravel(),Release=(releases@store.W.values).ravel(),
                  Revision=(revisions@store.W.values).ravel(),Availability=(missing@store.W.values).ravel(),
                  Mixed=(other@store.W.values).ravel()))
            parts.append(d.dropna(subset=['Change']))
        for j,f in enumerate(fit.cols):
            active=np.flatnonzero(np.abs(diff[:,j])>1e-12)
            if not len(active): continue
            sub=pd.DataFrame(dict(Date=days[active],Feature=f,Group=fit.d.at[f,'Block'],Frequency=fit.d.at[f,'Frequency'],
                DeltaZ=diff[active,j],ReleaseZ=releases[active,j],RevisionZ=revisions[active,j],AvailabilityZ=missing[active,j],MixedZ=other[active,j]))
            for k in ['EW_Global','PC1_Global','EW_'+fit.d.at[f,'Block'],'PC1_'+fit.d.at[f,'Block']]:
                sub[k if k.endswith('_Global') else k.split('_')[0]+'_Group']=diff[active,j]*fit.W.at[f,k]
            by.append(sub)
    attr=pd.concat(parts,ignore_index=True)
    err=abs(attr.Change-attr[['Refit','Rescale','Release','Revision','Availability','Mixed']].sum(axis=1)).max()
    if err>1e-8: raise ValueError('Unreconciled attribution '+str(err))
    return attr,pd.concat(by,ignore_index=True),err
