"""Fixed-weight diagnostic for first observations with differing vendor calendars."""
from base import *
from construction import transform
def main():
    ev=p1('events')
    a=ev[(ev.Kind=='First')&(ev.DateBasis=='Different provider dates')].sort_values('Effective').copy()
    f=frame('economic_factors_daily');idx=f.index
    w=frame('factor_weights_history')
    x=pd.read_parquet(OUT/'economic_features_daily.parquet',columns=w.Feature.unique().tolist())
    held=x.copy();a['HeldSessions']=0;changed=set()
    for j,r in a.iterrows():
        if pd.isna(r.Effective) or pd.isna(r.BBGCalendarDate) or r.Effective>r.BBGCalendarDate:continue
        start=idx.searchsorted(r.Effective);end=idx.searchsorted(r.BBGCalendarDate,side='right')
        keys=x.columns[x.columns.str.startswith(r.Series+'__')]
        if not len(keys):continue
        a.loc[j,'HeldSessions']=end-start
        held.loc[idx[start:end],keys]=held.iloc[start-1].reindex(keys).values if start else np.nan
        changed.add(r.Series)
    write(a,'calendar_conflicts')
    ids=w.loc[w.Series.isin(changed),'Factor'].unique()
    late=f.copy()
    for (k,year),g in w[w.Factor.isin(ids)].groupby(['Factor','Vintage']):
        q=held.loc[idx.year==year,g.Feature]
        z=transform(q.values,g.Center.values,g.Scale.values,g.Sign.values,g.Offset.values,g.Method.iloc[0])
        coverage=q.notna().T.groupby(g.set_index('Feature').Series).any().T.sum(axis=1)
        late.loc[q.index,k]=np.where(coverage>=max(2,np.ceil(g.Series.nunique()/2)),z@g.Weight.values,np.nan)
    delta=late-f
    affected=(delta.abs()>1e-9)|(late.isna()!=f.isna())
    summary=pd.DataFrame({'Changed':affected.sum(),'MaxAbs':delta.abs().max(),'MeanAbs':delta.abs().mean(),'CoverageChanges':(late.isna()!=f.isna()).sum()})
    summary.index.name='Factor'
    m=dates(idx)
    for t in ['Price','EPS','PE']:
        y=target(t,126).loc[m]
        p=f.loc[m].where(late.loc[m].notna())
        q=late.loc[m].where(f.loc[m].notna())
        summary[t+'_base']=p.corrwith(y)
        summary[t+'_late']=q.corrwith(y)
    write(summary.reset_index(),'calendar_sensitivity')
    save(late[ids],'delayed_factors')
    print('Delayed calendar',len(a),'date differences',int(a.HeldSessions.gt(0).sum()),'held releases',int((affected.sum()>0).sum()),'variants affected')
if __name__=='__main__':main()
