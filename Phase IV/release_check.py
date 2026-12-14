"""Delay the affected indicator snapshots until both calendars have passed."""
from forecast import *
from classify import aligned_change
def mapped(x,idx):
    maps=stage.get('factor_maps')
    meta=pd.read_csv(P1/'output/macro_data_dictionary.csv').set_index('Series')
    decisions=pd.read_csv(P1/'output/decision_history.csv')
    out=pd.DataFrame(index=idx)
    for (y,role,method,block),rows in maps.groupby(['Year','Role','Method','Block']):
        if method=='PC1' and block!='Activity':continue
        key='ActivityPC' if method=='PC1' else role[0]+'_'+block
        dates=idx[idx.year==y]
        values=x.loc[dates,rows.Feature].values
        z=np.nan_to_num(np.clip((values-rows.Center.values)/rows.Scale.values,-3.5,3.5))
        out.loc[dates,key]=(z*rows.Direction.values-rows.Offset.values)@rows.Weight.values
    for y,p in decisions[decisions.Selected&(decisions.Role=='State')].groupby('Origin'):
        p=p[p.Block.isin(['Activity','Consumption','Labor','Housing','TransportEnergy'])]
        q=x[p.Feature].mul(meta.Direction.reindex(p.Series).to_numpy(),axis=1)
        dates=idx[idx.year==y];delta=q.diff(63).loc[dates]
        out.loc[dates,'Breadth']=(delta.gt(0).astype(float)+.5*delta.eq(0)).where(delta.notna()).mean(axis=1).values
    for role in ['State','Impulse']:
        out['Real'+role]=out[[role[0]+'_'+k for k in ['Activity','Consumption','Housing','Labor']]].mean(axis=1)
    return out

def main():
    events=pd.read_parquet(P1/'data/processed/events.parquet')
    f=read('panel');idx=f.index
    ledger=events[events.Kind.eq('First')&events.Available.between(idx[0],END)][['Series','Period','Available','ArchiveDate','AnnouncementDate','BBGCalendarDate','Effective','TimeET','DateBasis','Value']].copy()
    # Check the three changes in monthly classifications against Census advance tables.
    # Preserve the inherited dates and mark the verification in separate columns.
    official=pd.read_csv(IN/'census_checks.csv',parse_dates=['Period','Publication'])
    ledger['VerifiedAdvance']=pd.NaT
    ledger['CheckedTimeET']=''
    for a in official.itertuples():
        for k in ['DGORDER','NEWORDER']:
            ix=(ledger.Period==a.Period)&(ledger.Series==k)
            assert ix.sum()==1 and ledger.loc[ix,'Value'].item()==getattr(a,k)
            assert ledger.loc[ix,'Available'].item()==a.Publication
            assert ledger.loc[ix,'Effective'].item()>a.Publication
            ledger.loc[ix,'VerifiedAdvance']=a.Publication
            ledger.loc[ix,'CheckedTimeET']=a.TimeET
    save(official,'agency_checks')
    conflicts=ledger[ledger.DateBasis.eq('Different provider dates')].copy()
    cache(ledger,'release_ledger')
    x=stage.p1('macro_features_daily').copy()
    base=mapped(x,idx)
    for k in base:
        np.testing.assert_allclose(base[k],f[k],atol=1e-7,err_msg=k)
    conflicts['PausedSessions']=0
    for j,r in conflicts.sort_values('Effective').iterrows():
        if pd.isna(r.Effective) or r.Effective>r.BBGCalendarDate:continue
        cols=[k for k in x if k.startswith(r.Series+'__')]
        wait=x.index[(x.index>=r.Effective)&(x.index<=r.BBGCalendarDate)]
        conflicts.at[j,'PausedSessions']=len(wait)
        x.loc[wait,cols]=np.tile(x.loc[x.index[x.index<r.Effective][-1],cols].values,(len(wait),1))
    save(conflicts,'release_conflicts')
    late=mapped(x,idx);f[late.columns]=late
    cache(late,'delayed_inputs')
    pool={k:r.Group for r in pd.read_csv(IN/'screen.csv').itertuples() for k in r.Features.split()}
    paths=[];scores=[];months=at(idx);reg=read('regimes');audit=[]
    for m in ['State','Momentum']:
        a=reg[reg.Method==m].set_index('Date')
        v=f.loc[months,['RealState','S_Inflation']].rename(columns={'RealState':'Growth','S_Inflation':'Inflation'}) if m=='State' else aligned_change(months,x.loc[months],3).dropna()
        v['Delayed']=2*v.Growth.ge(0).astype(int)+v.Inflation.ge(0).astype(int)
        v['Original']=a.Code;v['Method']=m;audit.append(v)
    z=pd.concat(audit).rename_axis('Date').reset_index()
    save(z,'calendar_labels')
    print(z.assign(Difference=z.Delayed!=z.Original).groupby('Method').Difference.agg(['sum','count']))
    def record(d,t,h,model,reference):
        d=d.dropna(subset=['Actual',model,reference])
        paths.append(d[['Date','End','Actual',model,reference]].rename(columns={model:'Forecast',reference:'Reference'}).assign(Target=t,H=h))
        std=get('comparisons').query("Primary and Target==@t and H==@h").iloc[0]
        scores.append(dict(Target=t,H=h,N=len(d),Original=std.Skill,Delayed=skill(d.Actual,d[model],d[reference])))
    weeks=at(idx,'W-FRI');series=[]
    for y in range(C['first_test'],END.year+1):
        a=f.loc[weeks[weeks.year<y],BASE+AUG+['PE']].dropna()
        b=f.loc[weeks[weeks.year==y]]
        beta=solve(a[BASE+AUG].values,a.PE.values)[0]
        series.append(pd.DataFrame(dict(Date=b.index,End=b.index,Actual=b.PE,Joint=beta[0]+b[BASE+AUG].values@beta[1:],Anchor=b['PE~Expanding~Replay~Anchor'])))
    record(pd.concat(series),'PE',0,'Joint','Anchor')
    for t in ['EPS','PE']:
        b=build(f,t,63,pool)[0]
        record(b,t,63,'Enhanced','Baseline')
    cache(pd.concat(paths,ignore_index=True),'calendar_paths')
    save(pd.DataFrame(scores),'calendar_tests');print(pd.DataFrame(scores).round(3).to_string(index=False))
if __name__=='__main__':main()
