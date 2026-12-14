import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from long_history import *
from history_forecast import basekeys,spaces
from numpy.testing import assert_allclose as close

def test_coverage_dates_and_annual_maps():
    f=read('history_panel')
    assert f.index.equals(stage.px().index)
    assert f.EPS.first_valid_index()==pd.Timestamp('1997-01-02')
    assert f.P_RealEstate.first_valid_index()==pd.Timestamp('2001-10-09')
    assert f.E_RealEstate.first_valid_index()==pd.Timestamp('2016-09-19')
    close(f.PE*f.EPS,f.Price.where(f.EPS.notna()))
    for k in NEWS:
        a=native(k).PX_LAST.dropna()
        slow=k=='CitiInflation'
        start=a.index[0]+pd.Timedelta(days=32 if slow else 1)
        assert f[k].first_valid_index()>=start
        y=read('panel')[k]
        close(f.loc[y.index,k],y)
    maps=get('history_maps')
    assert (pd.to_datetime(maps.Last).dt.year<maps.Year).all()
    assert (maps.Scale.isna() | (maps.N>=36)).all()
    r=read('history_regimes')
    assert r.Date.min()==pd.Timestamp('1990-05-31')
    close(r.Code,(r.Growth>=r.Gcut).astype(int)*2+(r.Inflation>=r.Icut).astype(int))
    m=at(f.index)
    for y,a in maps.groupby('Year'):
        part=r[(r.Method.isin(['LongState','LongMomentum']))&(r.Date.dt.year==y)]
        x=f.loc[m,a.Feature].values
        z=np.clip((x-a.Center.values)/a.Scale.values,-3.5,3.5)
        for v in part.itertuples():
            i=m.get_loc(v.Date)
            before=i-3 if v.Method=='LongMomentum' else None
            val=lambda j:np.array([np.nanmean(z[j,:4]),z[j,4]])
            close(val(i)-(val(before) if before is not None else 0),[v.Growth,v.Inflation],atol=1e-8)
    d=get('history_level_weights').query("Mode=='Held'")
    assert (pd.to_datetime(d.TrainEnd).dt.year<d.Vintage).all()

def test_realizations():
    p=read('history_predictions')
    f=read('history_panel')
    assert not p.duplicated(['Target','Date','H','Window']).any()
    assert len(p.groupby(['Target','H','Window']))==14*7*5
    log=read('history_training').set_index('Fit')
    assert (log.TrainEnd.dt.year<log.Vintage).all() and log.TrainN.min()>=36
    assert (log.loc[p.Fit].TrainEnd.values<p.Date.values).all()
    assert (p.query("Window!='Fixed'").Vintage==p.query("Window!='Fixed'").Date.dt.year).all()
    assert p.query("Window=='Fixed'").groupby(['Target','H']).Fit.nunique().eq(1).all()
    assert (p.End.isna()==p.Actual.isna()).all()
    for t,a in p.dropna(subset=['Actual']).groupby('Target'):
        i=f.index.get_indexer(a.Date);j=f.index.get_indexer(a.End)
        close(j-i,a.H)
        y=f['P_'+t if t in SECT else t].values
        u=100*(y[j]/y[i]-1)
        if t in SECT:u-=100*(f.Price.values[j]/f.Price.values[i]-1)
        close(u,a.Actual,atol=1e-8)

def test_screening_and_every_equation():
    f=read('history_panel')
    p=read('history_predictions').reset_index(drop=True)
    log=read('history_training').set_index('Fit')
    coef=read('history_weights')
    audit=read('history_screen')
    selected=audit[audit.Reason.eq('Selected')]
    assert (selected.N>=36).all() and (selected.N>=.9*selected.Span).all()
    assert (selected.Correlation<.85).all() and (selected.Scale>0).all()
    assert not selected.duplicated(['Fit','Group']).any()
    assert selected.groupby('Fit').size().max()<=2
    assert len(audit)==len(log)*len(KEYS)
    comp=p[['Fit','Date']].reset_index().merge(coef,on='Fit')
    i=f.index.get_indexer(comp.Date)
    features=comp.Feature.unique().tolist()
    j=pd.Index(features).get_indexer(comp.Feature)
    z=np.nan_to_num((f[features].values[i,j]-comp.Center.values)/comp.Scale.values)
    comp['effect']=z*comp.Beta.values
    comp['cap']=np.clip(z,-3.5,3.5)*comp.Beta.values
    terms=comp.pivot_table(index='index',columns='Model',values='effect',aggfunc='sum')
    base=log.loc[p.Fit].Intercept.values+terms.Base.values
    close(p.Base,base,atol=1e-8)
    for k in ['Screen','Core']:close(p[k],base+terms[k].values,atol=1e-8)
    close(p.Clipped,base+comp[comp.Model=='Screen'].groupby('index').cap.sum().values,atol=1e-8)
    for i,v in log.iloc[::177].iterrows():
        a=f.loc[at(f.index),basekeys(v.Target)]
        m=a.loc[v.First:v.Last].dropna()
        end=f.index[f.index.get_indexer(m.index)+v.H]
        assert len(m)==v.TrainN and end[-1]==v.TrainEnd
        k=coef[(coef.Fit==i)&(coef.Model=='Base')]
        close(m.mean().values,k.Center.values,atol=1e-8)
        close(m.std(ddof=0).values,k.Scale.values,atol=1e-8)

def test_comparisons_and_overlap():
    p=read('history_predictions').dropna(subset=['Screen','Actual'])
    formal=get('history_metrics')
    assert formal.Primary.sum()==6 and formal.loc[formal.Primary,'Holm'].notna().all()
    for (t,h),a in p.groupby(['Target','H']):
        dates=a.dropna(subset=['Core']).groupby('Date').size()
        ids=dates[dates==5].index
        s=formal[(formal.Target==t)&(formal.H==h)&(formal.Model=='Screen')]
        for r in s.itertuples():
            b=a[a.Window==r.Window]
            if r.Sample=='Matched':b=b[b.Date.isin(ids)]
            assert r.N==len(b) and r.Disjoint==len(spaces(b))
            close(100*(1-((b.Actual-b.Screen)**2).mean()/((b.Actual-b.Base)**2).mean()),r.Skill)
            assert (r.N<4*r.Block)==pd.isna(r.Low)

def test_sector_outcomes_and_attribution():
    f=read('history_panel');d=read('history_sector_dates')
    val=read('history_sector_values')
    p=d.join(val.drop(columns='Pair'),on='Pair')
    assert not p.duplicated(['Method','H','Date']).any()
    i=f.index.get_indexer(p.Date);j=f.index.get_indexer(p.End)
    assert (j>i).all()
    assert np.array_equal(j-i,p.Sessions)
    close(p.SPX,100*(f.Price.values[j]/f.Price.values[i]-1))
    for k in SECT:
        series=f['P_'+k].values
        close(p['Relative_'+k],100*(series[j]/series[i]-1)-p.SPX,atol=1e-8)
        change=p['RelativeEPS_'+k]+p['RelativePE_'+k]+p['Interaction_'+k]
        close(change.dropna(),p.loc[change.notna(),'Wealth_'+k],atol=1e-7)
    stats=get('history_sector_stats')
    for r in stats.iloc[::71].itertuples():
        a=p[(p.H==r.H)&(p.Method==r.Method)&(p.Code==r.Code)].dropna(subset=['Relative_'+r.Sector])
        if r.Sample=='Entry':a=a[a.Entry&a.Previous.notna()]
        if r.Sample=='Stay':a=a[~a.Entry]
        b=a['Relative_'+r.Sector]
        assert len(a)==r.N and a.Episode.nunique()==r.Runs and r.Disjoint==len(spaces(a))
        close([r.Mean,r.Median,r.Win,r.RunMean],[b.mean(),b.median(),(b>0).mean(),b.groupby(a.Episode).mean().mean()],atol=1e-8)
    assert not stats.query("H==504 and Method=='LongState' and Sample=='Entry'").empty
