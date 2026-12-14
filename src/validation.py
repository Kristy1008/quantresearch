"""All model losses use completed labels and the matching expanding intercept."""
import numpy as np
from scipy.stats import norm,false_discovery_control
from .models import *

def returns(px,h):
    return px.shift(-h)/px-1

def ridge(a,b,y):
    """Center each predictor and divide by training SD. Mean squared loss + lambda ||beta||²."""
    mu=a.mean(0)
    sd=a.std(0)
    scale=np.where(sd>1e-9,sd,1)
    z=(a-mu)/scale
    coef=np.linalg.solve(z.T@z/len(y)+C['ridge']*np.eye(z.shape[1]),z.T@(y-y.mean())/len(y))
    return y.mean()+(b-mu)@ (coef/scale)

def training(idx,start,h):
    return np.arange(idx.searchsorted(pd.Timestamp(C['training_start'],1,1)),start-h)

def feature_predictions(x,defs,a,b,target,base):
    """Each candidate alone and as one addition to the group benchmark, on available cases."""
    u=x[a]
    v=x[b]
    n=np.isfinite(u).sum(0)
    keep=(n>=3*252)&(np.isfinite(u[-252:]).sum(0)>125)
    u=u[:,keep]; v=v[:,keep]
    cols=defs.index[keep]
    mu=np.nanmean(u,0); sd=np.nanstd(u,0); sd[sd<1e-9]=1
    z=np.clip((u-mu)/sd,-C['clip'],C['clip'])
    zz=np.clip((v-mu)/sd,-C['clip'],C['clip'])
    # Neutral fill for missing training states. Holdout diagnostics only where observed.
    z=np.nan_to_num(z)
    cen=z.mean(0)
    z-=cen; zz-=cen
    y=target[a]
    lam=C['ridge']
    p=z.T@(y-y.mean())/len(a)/((z*z).mean(0)+lam)
    uni=y.mean()+zz*p
    # Partitioned ridge, same group controls and penalty with one candidate added at a time.
    controls=base[a]; m=controls.mean(0); st=controls.std(0); st[st<1e-9]=1
    t=(controls-m)/st; test=(base[b]-m)/st
    gram=t.T@t/len(a)+np.eye(t.shape[1])*lam
    beta=np.linalg.solve(gram,t.T@(y-y.mean())/len(a))
    cross=t.T@z/len(a)
    partial=np.linalg.solve(gram,cross)
    coef=((y-y.mean()-t@beta)@z/len(a))/((z*z).mean(0)+lam-(cross*partial).sum(0))
    ctrl=y.mean()+test@beta
    add=ctrl[:,None]+(zz-test@partial)*coef
    valid=np.isfinite(uni)
    sq=lambda yhat: np.where(valid,(target[b,None]-yhat)**2,0).sum(axis=0)
    return pd.DataFrame(dict(N=valid.sum(0),Solo=sq(uni),Null=sq(y.mean()),Plus=sq(add),Base=sq(ctrl[:,None])),index=cols)

def metrics(y,p,mean,h):
    error=y-p
    base=y-mean
    loss=base**2-error**2
    n=len(y); x=loss-loss.mean()
    l=min(n-1,max(20,h-1))
    variance=x@x
    for i in range(1,l+1): variance+=2*(1-i/(l+1))*(x[i:]@x[:-i])
    se=np.sqrt(max(0,variance))/n
    r2=lambda e,b: 1-(e@e)/(b@b) if b@b>0 else np.nan
    return dict(N=n,NonOverlap=len(y[::h]),R2=r2(error,base),RMSE=np.mean(error**2)**.5,
        MAE=np.abs(error).mean(),StrideR2=r2(error[::h],base[::h]),LossGain=loss.mean(),HAC_SE=se,
        P=2*norm.sf(abs(loss.mean()/se)) if se>0 else 1.)

def compare(pred,byyear=False):
    rows=[]
    for (target,phase,h),p in pred.groupby(['Target','Sample','Horizon']):
        for year,t in (p.groupby(p.index.year) if byyear else [('All',p)]):
            methods=[s for s in t.columns if s not in ['Target','Sample','Horizon','Actual','End','Origin'] and t[s].notna().all()]
            for name in methods:
                d=metrics(t.Actual.values,t[name].values,t.Mean.values,int(h))
                rows.append(dict(Target=target,Sample=phase,Horizon=h,Method=name,Period=year,**d))
    out=pd.DataFrame(rows)
    out['Q']=out.groupby(['Target','Sample']).P.transform(lambda p:false_discovery_control(p.values))
    return out

def econ(idx,year,models,gd):
    records=[]
    ids=endrows(idx,'Q')
    # Never call a partial quarter a quarter end.
    ids=ids[ids.to_period('Q')<idx.max().to_period('Q')]
    for lead in [0,1]:
        periods=(ids.to_period('Q')+lead).start_time
        truth=gd.reindex(periods).set_axis(ids)
        tr=(ids.year>=C['training_start'])&(ids.year<year)&(truth.Available<pd.Timestamp(year,1,1))&truth.GDP.notna()
        te=(ids.year==year)&truth.GDP.notna()
        if year<C['test']: te&=periods.year<C['test']
        if not te.any() or tr.sum()<24: continue
        y=truth.GDP[tr].values
        d=pd.DataFrame(dict(GDP=truth.GDP[te],Mean=y.mean(),Lead=lead,Sample='Test' if year>=C['test'] else 'Validation'))
        for name,val in models.items():
            a=val.reindex(ids)
            d[name]=ridge(a[tr].values,a[te].values,y)
        records.append(d)
    return records

def validate(x,defs,log,px,gd):
    idx=x.index
    primary=C['primary']
    matrix=np.ascontiguousarray(x.values)
    p=px[C['target']]
    if C['relative_to']: p=p/px[C['relative_to']]
    targets={'Price':p}
    if C['total_return']: targets['Total']=px[C['total_return']]
    outcomes={(n,h):returns(a,h).values for n,a in targets.items() for h in C['horizons'] if n=='Price' or h==primary}
    scores=[]; chosen=[]; pairs=[]; fits={}; forecasts=[]; univ=[]; economic=[]; scree=[]; weights=[]
    months=endrows(idx)
    years=range(C['validation'],idx[-1].year+1)
    for year in years:
        origin=pd.Timestamp(year,1,1)
        test=np.where(idx.year==year)[0]
        if len(test)==0: continue
        last=test[-1]+1
        xx=x.iloc[:last]
        tr=months[months<origin]
        train=x.loc[tr[-C['window']:]]
        sets,decision,pp=select(train,defs,log,year)
        chosen.append(decision.reset_index());pairs+=pp
        fit=Fit(train,defs,sets['State'])
        fits[year]=fit
        # For identical predictors only the downstream coefficient estimator uses past returns.
        state=fit.score(xx)
        g=fit.groups
        def blocks(d,kind='EW'):
            return d[[kind+'_'+s for s in g if kind+'_'+s in d]]
        def alt(t,cols): return Fit(t,defs,cols).score(xx)
        moment=alt(train,sets['Impulse']) if sets['Impulse'] else state.iloc[:,:0]
        selection=alt(train,sets['Broad'])
        unpruned=alt(train,sets['Unpruned'])
        ew=blocks(state)
        signals=pd.concat([state,moment.add_prefix('Impulse_')],axis=1)
        scores.append(signals.iloc[test])
        if year==C['validation']: fixed=fit
        frozen=ew.reindex(months[months<=idx[last-1]]).reindex(xx.index,method='ffill').fillna(0)
        models={'EW groups':ew,'EW month end':frozen,'EW broad':blocks(selection),'EW before pruning':blocks(unpruned),
          'EW global':state[['EW_Global']],'Group PCA':blocks(state,'PC1'),
          'Global PCA matched':state.filter(regex='^PC[0-9]+_Global$').iloc[:,:len(g)],
          'Ridge states':pd.DataFrame(fit.norm(xx[fit.cols].values),index=xx.index),
          'Fixed PCA':fixed.score(xx)[['PC1_Global']],
          'Expanding PCA':alt(x.loc[tr],sets['State'])[['PC1_Global']],
          'Weekly PCA':alt(x.loc[endrows(idx[idx<origin],'W')[-520:]],sets['State'])[['PC1_Global']]}
        if not moment.empty:
            models.update({'EW impulse':blocks(moment),'EW both':pd.concat([ew,blocks(moment)],axis=1),
              'Group PCA both':pd.concat([blocks(state,'PC1'),blocks(moment,'PC1')],axis=1)})
        for k in range(1,9): models['Global PC1:'+str(k)]=state.filter(regex='^PC[0-9]+_Global$').iloc[:,:k]
        future=x.loc[months[months.year==year]]
        scree.append(parallel(fit,year-1,future))
        weights.append(fit.loadings(year-1))
        phase='Test' if year>=C['test'] else 'Validation'
        economic.extend(econ(idx,year,models,gd))
        for (name,h),target in outcomes.items():
            a=training(idx,test[0],h)
            b=test[test+h<len(idx)]
            if phase=='Validation': b=b[idx[b+h].year<C['test']]
            if len(b)==0: continue
            assert a[-1]+h<test[0]
            y=target[a]
            rec=dict(Target=name,Sample=phase,Horizon=h,Origin=year,End=idx[b+h],Actual=target[b],Mean=y.mean())
            for key,d in models.items():
                data=d.values
                rec[key]=ridge(data[a],data[b],y)
            forecasts.append(pd.DataFrame(rec,index=idx[b]))
            if name=='Price':
                ft=feature_predictions(matrix,defs,a,b,target,ew.values)
                univ.append(ft.rename_axis('Feature').reset_index().assign(Sample=phase,Horizon=h,Origin=year))
        print(year,'states',len(fit.cols),'groups',len(g),flush=True)
    pred=pd.concat(forecasts).rename_axis('Date')
    ft=pd.concat(univ)
    ft.to_parquet(PROC/'candidate_losses.parquet',index=False)
    u=ft.groupby(['Sample','Horizon','Feature'])[['N','Solo','Null','Base','Plus']].sum().reset_index()
    u['R2']=1-u.Solo/u.Null
    u['Increment']=1-u.Plus/u.Base
    econp=pd.concat(economic)
    er=[]
    for (phase,lead),v in econp.groupby(['Sample','Lead']):
        for method in v.columns[1:]:
            if method in ['Lead','Sample'] or v[method].isna().any():continue
            er.append(dict(Sample=phase,Lead=lead,Method=method,Quarters=len(v),
                R2=1-((v.GDP-v[method])**2).sum()/((v.GDP-v.Mean)**2).sum(),
                Correlation=v.GDP.corr(v[method]),MAE=(v.GDP-v[method]).abs().mean()))
    factors=pd.concat(scores).rename_axis('Date')
    return dict(factors=factors,fits=fits,decisions=pd.concat(chosen,ignore_index=True),pairs=pd.DataFrame(pairs),
        predictions=pred,comparison=compare(pred),annual=compare(pred,True),economic=pd.DataFrame(er),economic_predictions=econp,
        univariate=u,scree=pd.concat(scree),weights=pd.concat(weights))
