import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shared import *
from pull_data import dgs
from numpy.testing import assert_allclose as close
def test_input_boundaries():
    pd.testing.assert_frame_equal(get('original_files'),freeze())
    assert not dgs().index.duplicated().any()
    f=read('panel')
    assert f.index[-1]==END and f.index.is_unique
    close(f.PE*f.EPS,f.Price)
    close(f.PolicyGap,f.OneYear-f.DFF)
    close(f.OneYear,dgs().dropna().reindex(f.index-pd.Timedelta(days=1),method='ffill'))
    events=pd.read_parquet(P1/'data/processed/events.parquet')
    first=events[events.Kind.eq('First')].dropna(subset=['Available','Effective'])
    assert (first.Effective>=first.Available).all()
    assert get('plan').query("Series=='DGS1'").Status.iloc[0].startswith('Covered')
    ref=pd.read_csv(IN/'figure23.csv')
    close(ref.Contribution.iloc[:-1].sum(),ref.Contribution.iloc[-1])
    assert pd.isna(ref.LocalKey).sum()==4

def test_level_accounting():
    f=read('panel');b=get('level_weights')
    for (t,w,m,s,y),v in b.groupby(['Target','Window','Mode','Model','Vintage']):
        if m=='Replay': assert max(v.Last)<str(y)
        x=f[f.index.year==y] if y else f.loc[v.First.iloc[0]:]
        u=x.assign(Intercept=1)[v.Feature].values@v.Beta.values
        if s=='Overlay':u+=x['~'.join([t,w,m,'Anchor'])].values
        close(x['~'.join([t,w,m,s])],u,atol=1e-7)
    d=read('level_estimates')
    close(d.Gap,d.Actual-d.Implied)
    assert len(get('comparisons').query("Primary"))==3

def test_all_forecasts():
    f=read('panel')
    d=read('forecast_records')
    assert not d.duplicated(['Target','Model','Date','H']).any()
    w=get('forecast_weights')
    assert (pd.to_datetime(w.TrainEnd).dt.year<w.Vintage).all()
    close(d.PredictedLevel,d.Start*(1+d.PredictedPct/100))
    close(d.ErrorPP,d.Actual-d.PredictedPct)
    close(d.ErrorLevel,d.ActualLevel-d.PredictedLevel)
    assert d.Actual.isna().equals(d.End.isna())
    for t,r in d.groupby('Target'):
        seen=r.dropna(subset=['End'])
        close(f.loc[r.Date,t],r.Start)
        close(f.loc[seen.End,t],seen.ActualLevel)
        close(f.index.get_indexer(seen.End)-f.index.get_indexer(seen.Date),seen.H)
        close((seen.ActualLevel/seen.Start-1)*100,seen.Actual)
    z=d.set_index(['Target','H','Vintage','Model']).sort_index()
    for k,v in w.groupby(['Target','H','Vintage','Model']):
        u=z.loc[k]
        a=f.loc[u.Date].assign(Intercept=1)[v.Feature].values
        pred=np.nan_to_num((a-v.Center.values)/v.Scale.values)@v.Beta.values
        close(pred,u.PredictedPct,atol=1e-7)
    for key,m in [('Combined','Enhanced'),('CombinedBase','Baseline')]:
        r=d[d.Model==m].pivot(index=['Date','H'],columns='Target',values='PredictedLevel')
        a=d[d.Model==key].set_index(['Date','H'])
        close(a.PredictedLevel,(r.PE*r.EPS).loc[a.index])
    s=get('screening').query("Reason=='Retained'")
    assert (s.Correlation<.85).all() and (s.Coverage>=.9).all()
    assert s.groupby(['Target','H','Vintage']).size().max()<=3
    assert not s.duplicated(['Target','H','Vintage','Group']).any()
    for r in get('metrics').itertuples():
        group=d[(d.Model==r.Model)&(d.Target==r.Target)&(d.H==r.H)].dropna(subset=['Actual'])
        assert len(group)==r.N
        close(np.sqrt((group.ErrorPP**2).mean()),r.RMSE)
        assert r.Misses+r.Hits==r.Declines

def test_regime_rules():
    a=read('regimes');f=read('panel')
    for k,r in a.groupby('Method'):
        last=prior=None;num=0
        for v in r.itertuples():
            raw=int(v.Growth>=v.Gcut)*2+int(v.Inflation>=v.Icut)
            code=raw
            if last is not None:
                if k=='Band':
                    if abs(v.Growth)<.2:code=last//2*2+code%2
                    if abs(v.Inflation)<.2:code=code//2*2+last%2
                if k=='Confirm' and prior!=raw:code=last
            num+=int(code!=last)
            assert (v.Raw,v.Code,v.Episode,v.Entry)==(raw,code,num,code!=last)
            last=code;prior=raw
        if k in ['State','Weekly','Band','Confirm']:
            close(r.Growth,f.loc[r.Date,['S_Activity','S_Consumption','S_Housing','S_Labor']].mean(axis=1))
            close(r.Inflation,f.loc[r.Date,'S_Inflation'])
    months=a.query("Method=='State'").Date.tolist()
    maps=stage.get('factor_maps');raw=stage.p1("macro_features_daily")
    for method,h in [('Momentum',3),('SixMonth',6)]:
        for v in a[a.Method==method].itertuples():
            if v.Date.month not in (1,11):continue
            old=months[months.index(v.Date)-h];delta=[]
            for key in ['Activity','Consumption','Housing','Labor','Inflation']:
                m=maps[(maps.Year==v.Date.year)&(maps.Block==key)&(maps.Role=='State')&(maps.Method=='EW')]
                x=raw.loc[[old,v.Date],m.Feature].values
                z=np.nan_to_num(np.clip((x-m.Center.values)/m.Scale.values,-3.5,3.5))
                delta.append((z[1]-z[0])@(m.Weight*m.Direction))
            close([np.mean(delta[:4]),delta[-1]],[v.Growth,v.Inflation],atol=1e-8)

def test_episodes_and_relative_identity():
    f=read('panel');d=read('sector_records')
    assert (d.End>d.Date).all()
    close(d.Relative,d.Absolute-d.SPX)
    close(d.Wealth,100*((100+d.Absolute)/(100+d.SPX)-1))
    close(d.Wealth[d.Interaction.notna()],(d.RelativeEPS+d.RelativePE+d.Interaction).dropna(),atol=1e-8)
    close(d.Drift,d.Relative-d.PriorMean)
    for k,v in d.groupby('Sector'):
        p=f['P_'+k]
        close(v.Absolute,100*(p.loc[v.End].values/p.loc[v.Date].values-1))
    data=get("sector_stats")
    keys=['Method','H','Code','Sector']
    for sample,group in data.groupby('Sample'):
        z=d[d.H.eq(0) if sample=='During' else d.H.gt(0)]
        if sample=='Stay':z=z[~z.Entry]
        if sample=='Entry':z=z[z.Entry & (z.Episode>1)]
        a=z.groupby(keys).Relative.agg(['size','median','mean'])
        runs=z.groupby(keys+['Episode']).Relative.mean().groupby(keys).agg(['size','mean'])
        v=group.set_index(keys).loc[a.index]
        close(v.N,a['size']);close(v.Mean,a['mean'],atol=1e-9);close(v.Median,a['median'])
        close(v.Runs,runs['size']);close(v.RunMean,runs['mean'],atol=1e-9)
    assert len(get('rotation'))==176
    p=read('sector_predictions')
    for v in p.iloc[::127].itertuples():
        z=d[(d.Method==v.Method)&(d.Sector==v.Sector)&(d.H==63)&(d.End<v.Date)&(d.Code==v.Code)]
        assert len(z)==v.N
        close((z.Relative.sum()+12*v.Drift)/(12+v.N),v.Forecast)

def test_single_signal_and_joint_inference():
    f=read('panel')
    paths=read('independent_paths')
    weights=get('independent_weights')
    assert len(get('independent'))==560
    assert (pd.to_datetime(weights.TrainEnd).dt.year<weights.Vintage).all()
    for (t,y),v in weights.groupby(['Target','Vintage']):
        p=paths[(paths.Target==t)&(paths.Vintage==y)]
        x=f.loc[p.Date,v.Feature].values
        z=np.nan_to_num((x-v.Center.values)/v.Scale.values)
        close(p[v.Feature].values,p.Reference.values[:,None]+z*v.Beta.values,atol=1e-7)
    for r in get('comparisons').query("Primary and H==63").itertuples():
        a=read('forecasts').query('H==63 and Target==@r.Target').dropna(subset=['Actual'])
        close(100*(1-(a.Actual-a.Enhanced).pow(2).mean()/(a.Actual-a.Baseline).pow(2).mean()),r.Skill)
        assert len(a)==r.N

def test_later_calendar_replay():
    ledger=read('release_ledger')
    assert ledger.VerifiedAdvance.notna().sum()==8
    assert (ledger.dropna(subset=['VerifiedAdvance']).apply(lambda v:v.VerifiedAdvance==v.Available,axis=1)).all()
    c=get('release_conflicts')
    assert len(c)==ledger.DateBasis.eq('Different provider dates').sum()
    assert (c.PausedSessions>0).sum()==(c.Effective<c.BBGCalendarDate).sum()
    for r in get('calendar_tests').itertuples():
        p=read('calendar_paths').query('Target==@r.Target and H==@r.H')
        close(100*(1-((p.Actual-p.Forecast)**2).mean()/((p.Actual-p.Reference)**2).mean()),r.Delayed)
    m=get('calendar_labels')
    close(m.Delayed,2*m.Growth.ge(0).astype(int)+m.Inflation.ge(0).astype(int))

def test_outputs():
    from zipfile import ZipFile
    with ZipFile(OUT/'phase4_equity_strategy.xlsx') as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n.startswith('xl/worksheets/sheet')])>=43
    keys=set()
    for lang in ('en','zh'):
        text=(OUT/f'phase4_equity_strategy_{lang}.html').read_text(encoding='utf8')
        body=text.split('id="payload" data-sha="',1)[1]
        k,payload=body.split('">',1);keys.add(k)
        assert hashlib.sha256(payload.split('</script>',1)[0].encode()).hexdigest()==k
    assert len(keys)==1
