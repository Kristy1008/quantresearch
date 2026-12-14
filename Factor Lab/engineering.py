"""Extend the archived native grids. A publication date can contain old-period edits."""
from base import *
here=Path.cwd()
from src.data import snapshots
from src.features import align
os.chdir(here)
def add_native(r,h):
    d={};meta=[]
    def add(kind,n,values,unit,formula,meaning,family):
        key=r.Series+'__'+kind
        d[key]=values
        meta.append(dict(Feature=key,Series=r.Series,Block=r.Block,Family=family,Kind=kind,Window=n,Frequency=r.Frequency,Unit=unit,Formula=formula,
             Intuition=meaning,Direction=r.Direction,Role='Candidate',Limitation='Sensitive to the last available native window'))
    s=r.Series;freq=r.Frequency;windows=C['windows'][freq];year=windows[-1];x=h[:,-1]
    if not r.Core:add('Raw',1,x,r.Unit,'x[t]','Reference series only','Level')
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
    x=pd.read_parquet(HOME/'output/macro_features_daily.parquet')
    assert x.shape[1]==1022 and old('feature_dictionary').Series.nunique()==70
    idx=x.index;meta=old('macro_data_dictionary');events=p1('events')
    bridge=p1('bridge')
    blocks=[];mids=[];extra=[];cat=meta.to_dict('records')
    for r in meta.itertuples():
        info,h,mid=snapshots(events[events.Series==r.Series],r.Frequency,4*C['windows'][r.Frequency][-1]+1)
        with np.errstate(all='ignore'):
            rows,m=add_native(r,h);edited,_=add_native(r,mid)
        keep=rows.columns.difference(x.columns);extra.extend(a for a in m if a['Feature'] in keep)
        rows=rows[keep]
        blocks.append(align(info,rows,idx,r.MaxAgeDays))
        before=edited[keep].where(info.OldEdits>0,rows.shift(),axis=0)
        z=align(info,before,idx,r.MaxAgeDays)
        dateset=idx.append(pd.DatetimeIndex([pd.NaT]))[idx.searchsorted(info.Available,side='right')]
        z.loc[~idx.isin(dateset)]=np.nan
        mids.append(z)
    g=upstream('history_panel');data={}
    def market(k,block,source,values,unit,kind='Raw',formula='Last eligible value',window=1,freq='D',name=None):
        if not any(a['Series']==k for a in cat):
            cat.append(dict(Series=k,Name=name or k,Block=block,Source=source,Type='Surprise' if block=='Surprise' else 'Market',Frequency=freq,Unit=unit,
                 Transform='level',Direction=1,Core=0,MaxAgeDays=60 if source=='Survey' else 97 if freq=='M' else 40 if block=='Surprise' else 0))
        key=k+'__'+kind;data[key]=values
        extra.append(dict(Feature=key,Series=k,Block=block,Family=kind,Kind=kind,Window=window,Frequency=freq,Unit=unit,Formula=formula,
             Intuition='Expectations relative to releases' if block=='Surprise' else 'Traded price of financing',Role='Candidate',Direction=1,
             Limitation='Current vendor history may contain backfills'))
    for k in ['Citi','CitiInflation','Bloomberg','BEGrowth','BEInflation','Industry','Housing','Households','Surveys','Retail','Labor','Y2','Y10','IG','HY','VIX']:
        group='Markets' if k in ['Y2','Y10','IG','HY','VIX'] else 'Surprise';monthly=k=='CitiInflation'
        unit='%' if group=='Markets' and k!='VIX' else 'points' if k in ['Citi','CitiInflation','VIX'] else 'score'
        market(k,group,'Bloomberg',g[k],unit,freq='M' if monthly else 'D',formula='32 calendar days after index date' if monthly else 'Previous available index reading' if group=='Surprise' else 'Market close')
        if not monthly:
            for n in [21,63]:
                market(k,group,'Bloomberg',g[k].diff(n),'pp' if unit=='%' else unit,'Change'+str(n),f'x[t] − x[t−{n} observed exchange sessions]',n)
                market(k,group,'Bloomberg',g[k].rolling(n).mean(),unit,'MA'+str(n),f'mean of last {n} eligible sessions',n)
    ledger=pd.read_parquet(II/'output/event_ledger.parquet')
    for k,q in ledger[ledger.Eligible&ledger.Z.notna()].groupby('Series'):
        a=q.groupby('Release').Z.mean()
        grid=pd.date_range(min(a.index.min(),idx[0]),idx[-1])
        v=a.reindex(grid).rolling(60,min_periods=1).mean().shift(1).reindex(idx)
        market('Evt'+k,'Surprise','Survey',v,'prior surprise SD','News','mean over prior 60 calendar days of clip(sign × (actual − survey median) / SD of prior 60 eligible errors, ±4), at least 16 prior errors and 5 responses',60,'Event',k+' release surprise')
    z=pd.concat([x,*blocks,pd.DataFrame(data,index=idx)],axis=1).replace([np.inf,-np.inf],np.nan)
    assert z.columns.is_unique
    c=pd.DataFrame(cat);c.loc[c.Type.eq('survey') & ~c.Block.eq('Credit'),'Block']='Surveys'
    c['Section']=c.Block.map(sections)
    inv=pd.read_csv(IV/'output/inventory.csv')
    c['Path']='data/processed/events.parquet'
    for j,row in c[c.Type.isin(['Surprise','Market'])].iterrows():
        key=row.Series
        if row.Source=='Survey':
            part=ledger[ledger.Series==key[3:]]
            ticker=part.Ticker.iloc[0]
            path='Phase II/output/event_ledger.parquet'
            field='Actual, Median, PriorSD, Direction'
            convention='Release+1 calendar day, last 60 calendar days'
        else:
            path='Phase II/data/'+key+'.parquet'
            ticker=inv.loc[inv.Path==path,'Ticker'].iloc[0]
            field='PX_LAST'
            convention='Close' if row.Block=='Markets' else '32 calendar day lag' if key=='CitiInflation' else '1 calendar day lag'
        c.loc[j,['Bloomberg','Field','Path','Dating','Vintage']]=[ticker,field,path,convention,'Historical vendor archive, possible backfill']
    c.loc[c.Block.eq('Surprise') & c.Frequency.eq('D'),'MaxAgeDays']=41
    defs=pd.concat([old('feature_dictionary'),pd.DataFrame(extra)],ignore_index=True)
    assert defs.Feature.is_unique and set(defs.Feature)==set(z)
    defs['Block']=defs.Series.map(c.set_index('Series').Block)
    defs['Section']=defs.Block.map(sections)
    defs['First']=defs.Feature.map(z.apply(lambda x:x.first_valid_index()))
    defs['Last']=defs.Feature.map(z.apply(lambda x:x.last_valid_index()))
    defs['N']=defs.Feature.map(z.count())
    defs['Archived']=defs.Feature.isin(x.columns)
    write(defs,'feature_dictionary');write(c,'series');save(z,'economic_features_daily')
    save(pd.concat([bridge,*mids],axis=1),'revision_bridge')
    levels=['Price','EPS','PE','VIX','Year1','Year2']+[k for k in g if k.startswith(('P_','E_'))]
    save(g[levels],'target_levels')
    write(inv,'economic_data_inventory')
    save(ledger,'event_news')
    print(len(c),len(defs),defs.First.notna().sum(),'available')
    for r in roles().itertuples():
        for k in r.Inputs.split():
            if k.lstrip('-') not in z:print('Unresolved',r.ID,k)
if __name__=='__main__':main()
