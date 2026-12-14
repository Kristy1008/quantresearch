"""Extend the archived native grids. A publication date can contain old-period edits."""
from base import *
from release_alignment import snapshots,transform,align
from data_manager import effective
def add_native(r,h):
    d={};meta=[]
    def add(kind,n,values,unit,formula,meaning,family):
        key=r.Series+'__'+kind
        d[key]=values
        meta.append(dict(Feature=key,Series=r.Series,Block=r.Block,Family=family,Kind=kind,Window=n,Frequency=r.Frequency,Unit=unit,Formula=formula,
             Intuition=meaning,Direction=r.Direction,Role='Candidate',Limitation='Sensitive to the last available native window'))
    s=r.Series;freq=r.Frequency;windows=C['windows'][freq];year=windows[-1];x=h[:,-1]
    if not int(r.Core):add('Raw',1,x,r.Unit,'x[t]','Reference series only','Level')
    for n in windows:
        if n>1:add('MA'+str(n),n,h[:,-n:].mean(1),r.Unit,f'mean of last {n} native values','Smooth high-frequency measurement noise','Average')
        add('Change'+str(n),n,x-h[:,-n-1],r.Unit,f'x[t] − x[t−{n}]','Change at native frequency','Change')
        if r.Transform in ['growth','payroll','claims']:
            ratio=np.divide(x,h[:,-n-1],out=np.full(len(x),np.nan),where=(x>0)&(h[:,-n-1]>0))
            add('Growth'+str(n),n,100*(ratio-1),'%',f'100 × (x[t] / x[t−{n}] − 1)','Proportional growth','Growth')
            if freq=='M' and n<12:
                add('Annual'+str(n),n,100*(ratio**(12/n)-1),'% annualized',f'100 × ((x[t] / x[t−{n}])^(12/{n}) − 1)','Annualized recent pace. One month amplifies noise','Annualized')
    if s in ['CPIAUCSL','CPILFESL','PCEPI','PCEPILFE']:
        add('PaceGap',3,d[s+'__Annual3']-d[s+'__Growth12'],'pp','annualized 3-month growth − YoY','Short inflation pace against annual inflation','Momentum')
        rate=100*((h[:,-9:]/h[:,-12:-3])**4-1)
        add('Persist',9,(rate>2.5).mean(1).astype(float)*np.where(np.isfinite(rate).all(1),100,np.nan),'% of months','share of last 9 trailing 3-month annualized rates > 2.5%','Persistence above a descriptive threshold','Persistence')
    if s in ['ICSA','CCSA']:
        add('ShortLong',13,h[:,-4:].mean(1)-h[:,-13:].mean(1),r.Unit,'MA4 − MA13','Recent claims relative to one quarter','MA spread')

    return pd.DataFrame(d),meta
def main():
    g=p1("market");idx=g.index
    meta=pd.read_csv(META/'manifest.csv',keep_default_na=False)
    meta=meta[meta.Type!='Target'].copy()
    native=meta[~meta.Type.isin(['Market','Surprise'])]
    events=p1('events');logs=[];blocks=[];mids=[];extra=[];catalog={}
    for r in native.itertuples():
        ev=events[events.Series==r.Series]
        if ev.empty:continue
        info,h,mid=snapshots(ev,r.Frequency,4*C['windows'][r.Frequency][-1]+1)
        info['Effective']=effective(info.Available,idx)
        info['Series']=r.Series
        info['DateBasis']=info.Available.map(ev.drop_duplicates('Available').set_index('Available').DateBasis)
        logs.append(info)
        with np.errstate(all='ignore'):
            rows,defs=transform(r,h);edited,_=transform(r,mid)
            new,form=add_native(r,h);rev,_=add_native(r,mid)
        if int(r.Core)==0:
            rows=rows.iloc[:,:0];edited=edited.iloc[:,:0];defs={}
        keep=new.columns.difference(rows.columns)
        rows=pd.concat([rows,new[keep]],axis=1);edited=pd.concat([edited,rev[keep]],axis=1)
        catalog.update(defs);extra.extend(v for v in form if v['Feature'] in keep)
        blocks.append(align(info,rows,idx,int(r.MaxAgeDays)))
        before=edited.where(info.OldEdits>0,rows.shift(),axis=0)
        z=align(info,before,idx,int(r.MaxAgeDays))
        z.loc[~idx.isin(info.Effective)]=np.nan
        mids.append(z)
    pd.concat(logs,ignore_index=True).to_parquet(PROC/'release_log.parquet')
    x=pd.concat(blocks,axis=1).copy()
    if 'ICSA__Raw' in x and 'COVEMP__Raw' in x:
        x['ICSA__Rate']=100*x.ICSA__Raw/x.COVEMP__Raw
        catalog['ICSA__Rate']=dict(catalog['ICSA__Raw'],Kind='Rate',Unit='%',Family='Normalized claims',
              Formula='100 × latest available ICSA / latest available covered employment',Role='Diagnostic',
              Intuition='Scale layoffs by insured employment',Limitation='Denominator can update separately')
    data={}
    def market(k,block,source,values,unit,kind='Raw',formula='Last eligible value',window=1,freq='D',name=None):
        key=k+'__'+kind;data[key]=values
        extra.append(dict(Feature=key,Series=k,Block=block,Family=kind,Kind=kind,Window=window,Frequency=freq,Unit=unit,Formula=formula,
             Intuition='Expectations relative to releases' if block=='Surprise' else 'Traded price of financing',Role='Candidate',Direction=1,
             Limitation='Current vendor history may contain backfills'))
    for row in meta[meta.Series.isin(g.columns)].itertuples():
        k=row.Series;group=row.Block;monthly=row.Frequency=='M';unit=row.Unit
        market(k,group,'Bloomberg',g[k],unit,freq='M' if monthly else 'D',formula='32 calendar days after index date' if monthly else 'Previous available index reading' if group=='Surprise' else 'Market close')
        if not monthly:
            for n in [21,63]:
                market(k,group,'Bloomberg',g[k].diff(n),'pp' if unit=='%' else unit,'Change'+str(n),f'x[t] − x[t−{n} observed exchange sessions]',n)
                market(k,group,'Bloomberg',g[k].rolling(n).mean(),unit,'MA'+str(n),f'mean of last {n} eligible sessions',n)
    ledger=p1('survey')
    for k,q in ledger[ledger.Eligible&ledger.Z.notna()].groupby('Series'):
        a=q.groupby('Release').Z.mean()
        grid=pd.date_range(min(a.index.min(),idx[0]),idx[-1])
        v=a.reindex(grid).rolling(60,min_periods=1).mean().shift(1).reindex(idx)
        market('Evt'+k,'Surprise','Survey',v,'prior surprise SD','News','mean over prior 60 calendar days of clip(sign × (actual − survey median) / SD of prior 60 eligible errors, ±4), at least 16 prior errors and 5 responses',60,'Event',k+' release surprise')
    z=pd.concat([x,pd.DataFrame(data,index=idx)],axis=1).replace([np.inf,-np.inf],np.nan)
    defs=pd.concat([pd.DataFrame(catalog).T.rename_axis('Feature').reset_index(),pd.DataFrame(extra)],ignore_index=True)
    assert defs.Feature.is_unique and set(defs.Feature)==set(z)
    meta=meta[meta.Series.isin(defs.Series)].copy()
    meta['Section']=meta.Block.map(sections)
    for k,part in events.groupby('Series'):
        first=part[part.Kind=='First']
        metrics=dict(ConfirmedDates=first.AnnouncementDate.notna().sum(),ProviderDifferences=(first.DateBasis=='Different provider dates').sum(),
              MedianLagDays=(first.Available-first.Period).dt.days.median(),FirstPrints=len(first),
              RevisedShare=first.Period.isin(part.loc[part.Kind=='Revision','Period']).mean())
        for col,val in metrics.items():meta.loc[meta.Series==k,col]=val
    defs['Section']=defs.Block.map(sections)
    defs['First']=defs.Feature.map(z.apply(lambda x:x.first_valid_index()))
    defs['Last']=defs.Feature.map(z.apply(lambda x:x.last_valid_index()))
    defs['N']=defs.Feature.map(z.count())
    defs['Archived']=defs.Feature.isin(catalog)
    write(defs,'feature_dictionary');write(meta,'series')
    save(z,'economic_features_daily');save(pd.concat(mids,axis=1),'revision_bridge')
    daily=z[[k for k in z if k.endswith(('__Raw','__News'))]].copy()
    daily.columns=daily.columns.str.split('__').str[0]
    pd.testing.assert_frame_equal(daily.sort_index(axis=1),p1('econ_data_daily').sort_index(axis=1),check_freq=False,check_dtype=False)
    save(daily,'econ_data_daily')
    levels=pd.DataFrame(index=idx)
    def field(k):return g.get(k,pd.Series(np.nan,index=idx))
    for name,k in dict(Price='SPX',Total='SPTR',EPS='SPXForward',Year1='SPX1',Year2='SPX2',VIX='VIX').items():levels[name]=field(k)
    levels['PE']=levels.Price/levels.EPS
    for k in C['sectors']:
        levels['P_'+k]=field(k);levels['E_'+k]=field(k+'BF').where(field(k+'BF')>0)
    save(levels,'target_levels');save(ledger,'event_news')
    print('Economic inputs',daily.shape,'features',z.shape,'legacy',defs.Archived.sum())
if __name__=='__main__':main()
