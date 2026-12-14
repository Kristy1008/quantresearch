from base import *
def prepare(a):
    keys=[s.lstrip('-') for s in a.Inputs.split()]
    sign=np.array([-1 if s.startswith('-') else 1 for s in a.Inputs.split()])
    return keys,sign
def basis(x,sign,center=None,scale=None):
    if center is None:center=np.nanmean(x,axis=0)
    if scale is None:scale=np.nanstd(x,axis=0)
    z=np.clip(np.nan_to_num((x-center)/scale),-C['clip'],C['clip'])*sign
    offset=z.mean(axis=0)
    return center,scale,offset,z-offset
def pcas(z):
    _,s,u=np.linalg.svd(z,full_matrices=False)
    for j,v in enumerate(u):
        if (v.sum() if j==0 else v[np.abs(v).argmax()])<0:u[j]*=-1
    return u,s*s/max(1e-14,s@s)
def aligned(vec,previous,keys):
    if previous:
        prior=np.array([previous.get(k,0) for k in keys])
        if vec@prior<0:return -vec
    return vec
def transform(a,mu,sd,sign,off,method):
    good=np.isfinite(a)
    z=sign*np.clip(np.nan_to_num((a-mu)/sd),-C['clip'],C['clip'])-off
    if method=='Diffusion':z=np.sign(z)
    return np.where(good,z,0.)
def construct(spec,x,bridge,release,custom=False):
    idx=x.index;months=dates(idx);years=idx.year.unique();cols={};weights=[];screens=[];scree=[];meta=[];contrib={};daily={};checks=[]
    prior={}
    for a in spec.itertuples():
        key,sign=prepare(a);sids=np.array([s.split('__')[0] for s in key])
        d=x[key].values;first=[x[k].first_valid_index() for k in key]
        mid=bridge.reindex(columns=key).values
        rel=np.column_stack([release.get(k,np.zeros(len(idx),bool)) for k in sids])
        methods=C['methods'] if not custom else ['PC1','PC2']
        for mode in methods:
            fid=a.ID+'_'+mode
            cols[fid]=np.full(len(idx),np.nan)
            daily[fid]=np.full((len(idx),6),np.nan)
            for k in key:contrib[fid+'|'+k]=np.full(len(idx),np.nan)
        for yr in years:
            past=months[months.year<yr][-C['months']:]
            if len(past)<C['minimum']:continue
            ix=idx.get_indexer(past);now=np.where(idx.year==yr)[0]
            v=d[ix];mask=np.isfinite(v);obs=mask.sum(axis=0);span=len(v)-np.argmax(mask,axis=0)
            with np.errstate(all='ignore'):
                sd0=np.sqrt(np.nansum((v-np.nansum(v,axis=0)/obs.clip(1))**2,axis=0)/obs.clip(1))
            why=np.where(obs<C['minimum'],'Short',np.where(obs/span<C['coverage'],'Sparse',np.where(sd0<=1e-9,'Flat','Eligible')))
            for j,k in enumerate(key):screens.append((a.ID,yr,k,obs[j],span[j],sd0[j],why[j]))
            sel=np.flatnonzero(why=='Eligible')
            if len(np.unique(sids[sel]))<2: continue
            mu,sd,off,z=basis(v[:,sel],sign[sel]);pcs,shares=pcas(z)
            names=[key[j] for j in sel]
            for j,share in enumerate(shares):scree.append((a.ID,yr,j+1,share,shares[:j+1].sum(),1-shares[:j+1].sum()))
            for mode in methods:
                fid=a.ID+'_'+mode
                ids=np.arange(len(sel));k=mode
                if k=='Subset':
                    seen=set();use=[]
                    for i,j in enumerate(sel):
                        if sids[j] not in seen:seen.add(sids[j]);use.append(i)
                        if len(use)==3:break
                    ids=np.array(use)
                use=sel[ids];series=sids[use]
                old=prior.get(fid,{})
                if k.startswith('PC'):
                    n=int(k[-1])-1
                    if shares[n]<1e-9:continue
                    w=aligned(pcs[n],old,names)
                elif k=='Balanced' and a.ID in C.get('budgets',{}):
                    budgets=C['budgets'][a.ID]
                    w=np.array([budgets.get(s,1.)/np.count_nonzero(series==s) for s in series],dtype=float)
                    if w.min()<0 or w.sum()==0:raise ValueError('Indicator budgets must be nonnegative with a positive sum')
                    w/=w.sum()
                elif k in ['Balanced','Diffusion']:
                    w=np.array([1/np.count_nonzero(series==s) for s in series]);w/=w.sum()
                else:w=np.full(len(ids),1/len(ids))
                current=[key[j] for j in use]
                overlap=set(old)&set(current)
                prev=np.array([old.get(j,0) for j in current])
                cosine=(prev@w)/(np.linalg.norm(w)*np.linalg.norm(prev)) if np.linalg.norm(prev)>0 else np.nan
                cross=np.nan
                if k.startswith('PC') and old:
                    cross=abs(prev@pcs[1-n])/max(1e-10,np.linalg.norm(prev))
                prior[fid]=dict(zip(current,w))
                params=(mu[ids],sd[ids],sign[use],off[ids],mode)
                tr=transform(v[:,use],*params)
                scores=tr@w
                for l,j in enumerate(use):
                    cr=np.corrcoef(tr[:,l],scores)[0,1] if tr[:,l].std()>0 and scores.std()>0 else np.nan
                    weights.append((fid,a.ID,k,yr,key[j],sids[j],sign[j],w[l],mu[ids[l]],sd[ids[l]],off[ids[l]],obs[j],past[0],past[-1],cr,cosine,cross))
                today=d[now][:,use];yesterday=d[now-1][:,use]
                before=mid[now][:,use]
                live=transform(today,*params);lag=transform(yesterday,*params)
                revision=transform(np.where(np.isfinite(before),before,yesterday),*params)
                u=live*w
                live_indicator=np.column_stack([np.isfinite(today[:,series==s]).any(axis=1) for s in np.unique(series)])
                count=live_indicator.sum(axis=1)
                acceptable=count>=max(2,int(np.ceil(len(set(series))/2)))
                total=np.where(acceptable,u.sum(axis=1),np.nan)
                cols[fid][now]=total
                for l,j in enumerate(use):
                    contrib[fid+'|'+key[j]][now]=np.where(acceptable,u[:,l],np.nan)
                delta=total-cols[fid][now-1]
                refit=lag@w-cols[fid][now-1]
                rev=(revision-lag)@w
                flow=((live-revision)*np.isfinite(today))@w
                residual=delta-refit-rev-flow
                fresh=rel[now][:,use].any(axis=1)
                daily[fid][now]=np.c_[refit,rev,flow,residual,count,fresh]
        for mode in methods:
            fid=a.ID+'_'+mode;values=pd.Series(cols[fid],index=idx).dropna()
            if not len(values):continue
            u=daily[fid][idx.get_indexer(values.index)]
            meta.append(dict(Factor=fid,ID=a.ID,Family=a.Family,Concept=a.Concept,Method=mode,Section=sections(a.Family),Label=a.Label,
                LegacyCore=bool(a.Core and mode=='Balanced'),Core=bool(a.ID in C['core'] and mode=='Balanced'),First=values.index.min(),Last=values.index.max(),N=len(values),
                ReleaseDays=u[:,5].mean(),ChangeDays=(values.diff().abs()>1e-9).mean(),RefitDays=int((np.abs(u[:,0])>1e-9).sum()),
                RevisionDays=int((np.abs(u[:,1])>1e-9).sum()),LastValue=values.iloc[-1],Version=C['version']))
    result=pd.DataFrame(cols,index=idx).dropna(how='all',axis=1)
    changes=pd.DataFrame({k+'|'+suffix:daily[k][:,j] for k in result for j,suffix in enumerate(['Refit','Revision','News','Expiry','Count','Release'])},index=idx)
    return result,pd.DataFrame(weights,columns='Factor ID Method Vintage Feature Series Sign Weight Center Scale Offset TrainN First TrainEnd InputCorr PriorCosine OtherPC'.split()),pd.DataFrame(contrib,index=idx).dropna(how='all',axis=1),changes,pd.DataFrame(meta),pd.DataFrame(screens,columns='ID Vintage Feature N Span SD Reason'.split()),pd.DataFrame(scree,columns='ID Vintage PC Share Cumulative ResidualShare'.split())
def releases(idx):
    a=p1('release_log');news=frame('event_news')
    rel={k:idx.isin(v.Effective) for k,v in a[(a.NewPeriods>0)&~a.Seed].groupby('Series')}
    rel.update({'Evt'+k:idx.isin(v.Effective) for k,v in news[news.Eligible & news.Z.notna()].groupby('Series')})
    return rel
def sensitivity(x,w):
    # December 2024 held constant. Refits on a common universe, then a separate universe change.
    idx=x.index;months=dates(idx);anchor=months[months.year==2024][-1]
    rows=[]
    for fid,g in w.groupby('Factor'):
        a=g[g.Vintage==2025].set_index('Feature');b=g[g.Vintage==2026].set_index('Feature')
        common=a.index.intersection(b.index)
        if len(common)<2:continue
        mode=a.Method.iloc[0];raw=x.loc[anchor]
        def val(t):
            return transform(raw[t.index].values,t.Center.values,t.Scale.values,t.Sign.values,t.Offset.values,mode)@t.Weight.values
        def sub(t):
            s=t.loc[common];v=s.Weight.values
            if mode.startswith('PC'):return v/np.linalg.norm(v)
            return v/v.sum()
        l=a.loc[common];r=b.loc[common];va=sub(a);vb=sub(b)
        if mode.startswith('PC') and va@vb<0:vb=-vb
        old=transform(raw[common].values,l.Center.values,l.Scale.values,l.Sign.values,l.Offset.values,mode)
        new=transform(raw[common].values,r.Center.values,r.Scale.values,r.Sign.values,r.Offset.values,mode)
        early=val(a);late=val(b)
        steps=[early,old@va,old@vb,new@vb,late]
        rows.append(dict(Factor=fid,Date=anchor,Old=early,New=late,Common=len(common),Removed=len(a)-len(common),Added=len(b)-len(common),
                 Weight=steps[2]-steps[1],Scaling=steps[3]-steps[2],Universe=steps[1]-early+late-steps[3],Revision=0,Delta=late-early))
    return pd.DataFrame(rows)
def main():
    x=frame('economic_features_daily')
    result,w,c,d,meta,screen,scree=construct(roles(),x,frame('revision_bridge'),releases(x.index))
    save(result,'economic_factors_daily');save(w,'factor_weights_history');save(c,'factor_component_contributions');save(d,'daily_updates')
    write(meta,'factor_dictionary');write(screen,'factor_eligibility');write(scree,'scree');write(sensitivity(x,w),'vintage_sensitivity')
    print('Factors and contributions',result.shape,c.shape)
if __name__=='__main__':main()
