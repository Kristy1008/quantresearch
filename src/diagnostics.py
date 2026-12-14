"""Daily arrivals and post-estimation diagnostics. No outputs here feed fitting."""
from .validation import *
def information(r,meta,log,attr,by):
    idx=r['factors'].index
    selected=meta[meta.Core==1].set_index('Series')
    events=log[log.Series.isin(selected.index)&log.Effective.isin(idx)]
    new=events[events.NewPeriods>0].copy()
    new['Frequency']=new.Series.map(selected.Frequency)
    d=pd.crosstab(new.Effective,new.Frequency).reindex(index=idx,columns=list('DWMQ'),fill_value=0)
    d['Events']=d.sum(axis=1)
    current=r['decisions'].query("Selected and Role=='State'")[['Origin','Series']]
    act=new.assign(Origin=new.Effective.dt.year).merge(current,on=['Origin','Series'])
    d['Active']=act.groupby('Effective').size().reindex(idx,fill_value=0)
    d['ActiveMonthly']=act[act.Frequency=='M'].groupby('Effective').size().reindex(idx,fill_value=0)
    d['DistinctSeries']=new.groupby('Effective').Series.nunique().reindex(idx,fill_value=0)
    d['Unchanged']=new.groupby('Effective').Unchanged.sum().reindex(idx,fill_value=0)
    d['OldEdits']=events.loc[events.OldEdits>0].groupby('Effective').size().reindex(idx,fill_value=0)
    fac=r['factors']
    entries=attr[attr.Factor.str.startswith('EW_')]
    news=entries.pivot(index='Date',columns='Factor',values='Release').reindex(idx).fillna(0)
    edits=entries.pivot(index='Date',columns='Factor',values='Revision').reindex(idx).fillna(0)
    d['MaxFresh']=news.drop(columns='EW_Global').abs().max(1)
    d['MaxNews']=(news+edits).drop(columns='EW_Global').abs().max(1)
    d['Meaningful']=d.MaxNews>=C['meaningful']
    d['EW_Global']=fac.EW_Global
    d['Frozen']=fac.EW_Global.reindex(endrows(idx)).reindex(idx,method='ffill')
    if idx[-1].day<22: d.loc[idx[-1],'Frozen']=d.Frozen.iloc[-2]
    by=by.copy()
    by['ReleaseWeight']=(by.ReleaseZ*by.EW_Group/by.DeltaZ).abs()
    summary=[]
    for sample,part in [('All',d),('Validation',d[d.index.year<C['test']]),('Test',d[d.index.year>=C['test']])]:
        sel=np.flatnonzero(part.Meaningful)
        movement=by[by.Date.isin(part.index)].groupby('Frequency').ReleaseWeight.sum()
        movement=movement/movement.sum()
        summary.append(dict(Sample=sample,Sessions=len(part),NewShare=(part.Events>0).mean(),ActiveShare=(part.Active>0).mean(),ActiveMonthly=(part.ActiveMonthly>0).mean(),
           NoDaily=(part[['M','Q','W']].sum(1)>0).mean(),MonthlyOnly=(part.M>0).mean(),
           RevisionOnly=((part.Events==0)&(part.OldEdits>0)).mean(),PerDay=part.Events.mean(),
           PerWeek=part.Events.resample('W-FRI').sum().mean(),PerMonth=part.Events.resample('ME').sum().mean(),
           FreshMove=(part.MaxFresh>=C['meaningful']).mean(),Meaningful=part.Meaningful.mean(),
           AvgGap=np.diff(sel).mean(),MedianGap=np.median(np.diff(sel)),P90Gap=np.percentile(np.diff(sel),90),
           Persistence=part.EW_Global.autocorr(),FrozenMAD=(part.EW_Global-part.Frozen).abs().mean(),
           **{'Contribution_'+k:movement.get(k,0) for k in 'DWMQ'}))
    return d,pd.DataFrame(summary),new

def diagnostics(x,defs,log,px,r,meta,gd):
    dec=r['decisions']
    last=dec[dec.Origin==dec.Origin.max()].set_index('Feature')
    master=last.join(defs.drop(columns=['Block','Role','Series','Family']))
    master['PickRate']=dec.groupby('Feature').Selected.mean()
    master['SinceEligible']=dec[dec.Eligible].groupby('Feature').Selected.mean()
    primary=C['primary']
    y=r['predictions']
    y=y[(y.Horizon==primary)&(y.Target=='Price')].Actual
    cols=x.columns
    months=endrows(x.index)
    xmonth=x.loc[months]
    dev=xmonth.loc[(months.year>=C['training_start'])&(months.year<C['test'])]
    master['Roughness']=dev.diff().std()/dev.std()
    master['Missing']=x.loc[y.index].isna().mean()
    master['AvailableFrom']=x.apply(lambda s:s.first_valid_index())
    for part,group in y.groupby(np.where(y.index.year>=C['test'],'Test','Validation')):
        sample=x.loc[group.index]
        master[part+'Pearson']=sample.corrwith(group)
        master[part+'Rank']=sample.rank().corrwith(group.rank())
        data=r['univariate']
        u=data[(data.Sample==part)&(data.Horizon==primary)].set_index('Feature')
        for k in ['R2','N','Increment']: master[part+k]=u[k]
    master['StableSign']=master.TestPearson*master.ValidationPearson>0
    # A descriptive, dependence-adjusted correlation screen on the primary test split.
    test=y[y.index.year>=C['test']]
    testx=x.loc[test.index]
    standardized=(testx-testx.mean())/testx.std()
    cov=standardized.mul((test-test.mean())/test.std(),axis=0)
    v=cov.fillna(0).values
    ok=cov.notna().values
    center=v-ok*cov.mean().fillna(0).values
    var=(center*center).sum(0)
    for k in range(1,max(21,primary)):
        var+=2*(1-k/max(21,primary))*np.einsum('ij,ij->j',center[k:],center[:-k])
    stat=v.sum(0)/np.maximum(np.sqrt(np.maximum(var,0)),1e-10)
    master['ScreenP']=np.where(ok.sum(0)>=252,2*norm.sf(abs(stat)),1.)
    master['ScreenQ']=false_discovery_control(master.ScreenP)
    a=gd.copy()
    a.index=a.index.to_period('Q')
    q=x.loc[endrows(x.index,'Q')]
    q=q[(q.index.year>=C['validation'])&(q.index.to_period('Q')<x.index[-1].to_period('Q'))]
    q=q.set_axis(q.index.to_period('Q'))
    master['GDPnow']=q.rank().corrwith(a.GDP.reindex(q.index).rank())
    master['GDPnext']=q.rank().corrwith(a.GDP.shift(-1).reindex(q.index).rank())
    quality=meta.set_index('Series')
    for field in ['MedianLagDays','RevisedShare','Source','MaxAgeDays','FirstPrints','Vintage']:
        master[field]=master.Series.map(quality[field])
    # Descriptive redundancy diagnostics use latest 120 completed training months.
    recent=xmonth[xmonth.index.year<dec.Origin.max()].tail(C['window'])
    picked=master.index[master.Selected & (master.Role=='State')]
    state=recent[picked].corr(min_periods=36)
    for s,d in defs.groupby('Series'):
        within=recent[d.index].corr(min_periods=36).abs()
        np.fill_diagonal((mat:=within.to_numpy(copy=True)),np.nan)
        z=pd.DataFrame(mat,index=d.index,columns=d.index).fillna(-1)
        master.loc[d.index,'WithinR']=z.max(1).replace(-1,np.nan)
        master.loc[d.index,'WithinPeer']=z.idxmax(1).where(z.max(1)>=0)
    allcorr=recent.corr(min_periods=36).abs().loc[:,picked]
    for s,d in defs.groupby('Series'):
        a=allcorr.loc[d.index,picked[defs.loc[picked,'Series']!=s]].fillna(-1)
        if a.shape[1]:
            master.loc[d.index,'CrossR']=a.max(1).replace(-1,np.nan)
            master.loc[d.index,'CrossPeer']=a.idxmax(1).where(a.max(1)>=0)
    master['ArrivalCount']=master.Series.map(log.loc[log.NewPeriods>0].groupby('Series').size())
    claims=[]
    if 'ICSA__Raw' in cols:
        dates=log.loc[(log.Series=='ICSA')&(log.NewPeriods>0)&log.Effective.isin(x.index),'Effective'].drop_duplicates()
        for name,cond in [('All',dates.notna()),('Ex 2020–21',~dates.dt.year.isin([2020,2021]))]:
            for f in defs.index[defs.Series=='ICSA']:
                v=x.loc[dates,f].where(cond.values)
                if name=='Ex 2020?21':
                    testR2=np.nan; valR2=np.nan
                else:
                    testR2=master.at[f,'TestR2']; valR2=master.at[f,'ValidationR2']
                claims.append(dict(Period=name,Feature=f,SD=v.std(),ChangeSD=v.diff().std(),Roughness=v.diff().std()/v.std(),
                LagWeeks=(defs.at[f,'Window']-1)/2 if defs.at[f,'Family'] in ['Level','Average'] else np.nan,
                GDPnow=master.at[f,'GDPnow'] if name=='All' else np.nan,ValidationR2=valR2,TestR2=testR2))
    return master,state,pd.DataFrame(claims)

def robustness(r):
    # Paired loss tests with the same dates for each method. Positive = improvement over control.
    out=[]
    for (s,h),d in r['predictions'].query("Target=='Price'").groupby(['Sample','Horizon']):
        for base,method in [('EW month end','EW groups'),('EW broad','EW groups'),('EW groups','Group PCA'),
                            ('EW groups','EW both'),('EW global','Global PC1:1'),('EW groups','Global PCA matched')]:
            if method not in d:continue
            out.append(dict(Sample=s,Horizon=h,Control=base,Model=method,**metrics(d.Actual.values,d[method].values,d[base].values,h)))
    out=pd.DataFrame(out)
    out['Q']=out.groupby('Sample').P.transform(lambda v:false_discovery_control(v.values))
    return out
