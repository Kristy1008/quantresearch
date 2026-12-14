"""Tests use synthetic acquisition replies and the user's separately provisioned local cache."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from base import *
import data_manager as dm
from backtest import simulate,positions
from construction import transform
from historical_analogs import search
from macro import breadth,regimes
from release_alignment import align,snapshots
from custom import estimate
import pytest
def source():
    return pd.DataFrame([dict(Series='Test',Name='Example',Source='Bloomberg',Field='PX_LAST',Bloomberg='TEST Index',Overrides='',Start='2024-01-01',Unit='points',Approved=1)])
def record(start='2024-01-01',end='2024-01-04',kind='Imported'):
    return dict(Series='Test',Ticker='TEST Index',Field='PX_LAST',Source='Bloomberg',Overrides='{}',Start=start,Through=end,Status=kind)
def test_increment_plan():
    q=source();end=pd.Timestamp('2024-01-09')
    a=dm.plan(q,end,[record(),record('2024-01-08','2024-01-09')]).iloc[0]
    assert a.Status=='Append' and a.Start==a.Through=='2024-01-05'
    assert dm.plan(q,end,[]).iloc[0].Status=='Probe'
    assert dm.plan(q,end,[record(),record('2024-01-05','2024-01-09','Empty')]).iloc[0].Status=='Covered'
    assert dm.plan(q,end,[record(),record('2024-01-05','2024-01-09','Unsupported')]).iloc[0].Status=='Review failure'
    assert dm.plan(q,pd.Timestamp('2024-01-07'),[record(end='2024-01-05')]).iloc[0].Status=='Closed'
    assert dm.plan(q,pd.Timestamp('2025-02-01'),[record()]).iloc[0].Status=='Approval required'
    q['Overrides']='{"EXAMPLE":"1"}'
    assert dm.plan(q,end,[record()]).iloc[0].Status=='Probe'
def test_mock_storage_and_no_repeat(tmp_path,monkeypatch):
    monkeypatch.setattr(dm,'RAW',tmp_path)
    monkeypatch.setattr(dm,'META',tmp_path)
    pd.DataFrame([record()]).to_csv(tmp_path/'seed.csv',index=False)
    rows=pd.DataFrame(dict(date=pd.to_datetime(['2024-01-04']),PX_LAST=[99.]))
    p=tmp_path/'Test.parquet';rows.to_parquet(p)
    original=p.read_bytes();calls=[]
    class Fake:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def get(self,t,f,start,end,o):
            calls.append((start,end))
            return [{'securityData':{'fieldData':[dict(date=start,PX_LAST=103.)]}}]
    for _ in range(2):
        q=source();dm.acquire(q,dm.plan(q,pd.Timestamp('2024-01-05')),Fake)
    assert calls==[('2024-01-05','2024-01-05')]
    assert list(dm.vendor('Test').PX_LAST)==[99.,103.] and p.read_bytes()==original
    with pytest.raises(ValueError):dm.extract([{'securityData':{'fieldData':[{'date':'2023-01-01','PX_LAST':1}]}}],['PX_LAST'],'2024-01-04','2024-01-05')
    with pytest.raises(KeyError):dm.extract([{'securityData':{'fieldExceptions':['x']}}],['PX_LAST'],'2024-01-04','2024-01-05')
def test_fixture_added_and_disabled(tmp_path,monkeypatch):
    import base
    monkeypatch.setattr(base,'ROOT',tmp_path)
    u=source();u['Enabled']=1
    u=pd.concat([u,u.assign(Series='Disabled',Enabled=0)])
    u.to_excel(tmp_path/'universe.xlsx',index=False)
    assert list(base.universe().Series)==['Test']
    obs=pd.DataFrame({'Period':pd.to_datetime(['2024-01-01','2024-01-01','2024-02-01']),'Available':pd.to_datetime(['2024-02-01','2024-02-05','2024-03-01']),'Value':[1.,2.,3.]})
    info,grid,rev=snapshots(obs,'M',4)
    idx=pd.bdate_range('2024-02-01','2024-03-04')
    a=align(info,pd.DataFrame({'test':grid[:,-1]}),idx,20).test
    assert np.isnan(a.iloc[0]) and a.loc['2024-02-05']==1 and a.loc['2024-02-06']==2
    assert np.isnan(a.loc['2024-02-28']) and a.iloc[-1]==3
cache=pytest.mark.skipif(not (OUT/'core_factors_daily.parquet').exists(),reason='Provision the licensed cache and run main.py')
@cache
def test_reference_session_and_native_claims():
    x=frame('economic_features_daily');e=p1('events')
    assert x.index.is_unique and len(x)==len(frame('econ_data_daily'))
    assert x.index[0]==pd.Timestamp('1990-01-02')
    assert x.shape[1]==len(read('feature_dictionary'))
    assert (e.loc[e.Effective.notna(),'Effective']>e.loc[e.Effective.notna(),'Available']).all()
    assert not e.duplicated(['Series','Period','Available']).any()
    a=e[e.Series=='ICSA'];r=a[(a.Kind=='First')&a.Effective.notna()].iloc[-1]
    known=a[a.Available<=r.Available].drop_duplicates('Period',keep='last').sort_values('Period')
    for n in [4,8,13,17]:assert np.isclose(known.Value.tail(n).mean(),x.at[r.Effective,'ICSA__MA'+str(n)])
    assert x.index[0]<frame('target_levels').EPS.first_valid_index()
@cache
def test_direction_weights_membership():
    w=frame('factor_weights_history');f=frame('economic_factors_daily')
    assert (w.TrainEnd.dt.year<w.Vintage).all() and w.TrainN.min()>=C['minimum']
    assert (w.query("ID=='LaborStrength' and Feature=='UNRATE__Raw'").Sign==-1).all()
    assert set(frame('core_factors_daily'))<set(frame('exploratory_factors_daily'))
    assert set(frame('exploratory_factors_daily'))==set(read('factor_dictionary').Factor)
    assert not set(w.Series)&{'SPX','SPTR','EPS','PE','VIX'}
    for method,g in w.groupby('Method'):
        a=g.groupby(['Factor','Vintage'])
        if method.startswith('PC'):
            np.testing.assert_allclose(g.Weight.pow(2).groupby([g.Factor,g.Vintage]).sum(),1.,atol=1e-10)
            assert (g.PriorCosine.dropna()>=-1e-12).all()
        else:np.testing.assert_allclose(a.Weight.sum(),1.)
    for k in ['LaborPulse_Balanced','Growth_PC1','Prices_PC2','LaborStrength_Diffusion']:
        v=weights(k);v=v[v.Vintage==v.Vintage.max()]
        x=frame('economic_features_daily').loc[f.index.year==v.Vintage.iloc[0],v.Feature]
        y=transform(x.values,v.Center.values,v.Scale.values,v.Sign.values,v.Offset.values,v.Method.iloc[0])@v.Weight.values
        b=f.loc[x.index,k].dropna()
        np.testing.assert_allclose(pd.Series(y,index=x.index).loc[b.index],b,atol=1e-9)
    d=read('vintage_sensitivity')
    np.testing.assert_allclose(d.Weight+d.Scaling+d.Universe+d.Revision,d.New-d.Old,atol=1e-8)
@cache
def test_contributions():
    c=frame('factor_component_contributions');f=frame('economic_factors_daily');delta=frame('daily_updates')
    for k in f:
        y=c.loc[:,c.columns.str.startswith(k+'|')].sum(axis=1,min_count=1)
        np.testing.assert_allclose(y,f[k],equal_nan=True,atol=1e-9)
        d=f[k].diff().dropna();cols=[k+'|'+i for i in ['Refit','Revision','News','Expiry']]
        np.testing.assert_allclose(delta.loc[d.index,cols].sum(axis=1,min_count=4),d,atol=1e-9)
@cache
def test_breadth_state_episodes():
    q=frame('breadth');v=frame('breadth_votes');k='OverallBreadth63'
    t=v.filter(like=k+'|');assert t.columns.str.split('|',regex=False).str[-1].str.split('__').str[0].is_unique
    a=q[k].dropna();np.testing.assert_allclose(a,(100*t.gt(0).sum(axis=1)/t.count(axis=1)).loc[a.index])
    r=frame('regimes');s=r[r.Method=='State']
    assert (s.Code==2*(s.Growth>=0).astype(int)+(s.Inflation>=0).astype(int)).all()
    assert s.Entry.equals(s.Episode.ne(s.Episode.shift())) and s[s.Entry].Episode.is_unique
    c=r[r.Method=='Confirmed'];switch=c.Entry&c.Previous.notna()
    assert (c.Raw[switch]==c.Raw.shift()[switch]).all()
@cache
def test_forward_and_purge():
    l=frame('target_levels');f=frame('economic_factors_daily')
    for h in H:
        assert target('EPS',h).tail(h).isna().all()
        np.testing.assert_allclose(target('Relative_Tech',h),target('P_Tech',h)-target('Price',h),equal_nan=True)
        np.testing.assert_allclose(target('Total',h),100*(l.Total.shift(-h)/l.Total-1),equal_nan=True)
    v=frame('validation_paths');k='LaborPulse_Balanced';h=126
    y=target('EPS',h);m=dates(f.index);q=v[(v.Factor==k)&(v.Target=='EPS')&(v.H==h)&(v.Date.dt.year==2025)]
    ix=m[f.index.get_indexer(m)+h<f.index.searchsorted('2025-01-01')]
    train=pd.concat([f[k],y.rename('y')],axis=1).loc[ix].dropna()
    b,c=np.polyfit(train[k],train.y,1)
    np.testing.assert_allclose(q.Prediction,b*f.loc[q.Date,k]+c,atol=1e-7)
    a=frame('sector_episodes').query('H==126').dropna(subset=['Tech'])
    np.testing.assert_allclose(a.Tech,target('Relative_Tech',126).loc[a.Date])
@cache
def test_scenario_eligibility():
    f=frame('core_factors_daily');x=search(f,list(f.columns[:4]),'2019-06-15',252)
    assert x and all(v['End']<=v['Evaluation'] for v in x)
    assert np.diff(sorted(f.index.get_indexer([v['Date'] for v in x]))).min()>=252
    for r in x:assert np.isclose(r['Distance']**2,sum(r[k] for k in f.columns[:4]))
@cache
def test_execution_and_cost():
    b=frame('backtest_daily');a=b[(b.Factor=='GrowthPulse_Balanced')&(b.Index=='Total')].set_index('Date')
    s=factor('GrowthPulse_Balanced');idx=s.index
    assert np.allclose(positions(s).loc[a.index],a.Exposure)
    for date in a.index[a.Turnover>0]:
        j=idx.get_loc(date)
        assert idx[j-1] in dates(idx) and float(s.iloc[j-1]>0)==a.at[date,'Exposure']
    np.testing.assert_allclose(a.Gross,a.Exposure.shift().fillna(0)*a.Market)
    np.testing.assert_allclose(a.Net,(1+a.Gross)*(1-.0005*a.Turnover)-1)
    assert (simulate(a.Market,a.Exposure,25).Wealth<=a.Wealth+1e-8).all()
@cache
def test_saved_recipe():
    z,_,_,_=estimate(json.loads((IN/'example.json').read_text()))
    assert 'Custom' in z and z.Custom.notna().sum()>1000
