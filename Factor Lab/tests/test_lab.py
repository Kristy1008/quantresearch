from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from base import *
from custom import estimate
from construction import transform
from evaluation import nonoverlap
import pytest
@pytest.fixture(scope='module')
def f():return frame('economic_factors_daily')
def test_original_inputs():
    orig=pd.read_parquet(HOME/'output/macro_features_daily.parquet')
    x=frame('economic_features_daily')
    assert orig.shape[1]==1022 and x.shape==(9305,1765)
    pd.testing.assert_frame_equal(x[list(orig)],orig,check_freq=False)
    assert set(read('feature_dictionary').Feature)==set(x)
    assert set(read('feature_selection_results').Feature)==set(x)
    assert read('series').Series.nunique()==98
def test_release_clock():
    a=p1('events')
    assert (a.loc[a.Effective.notna(),'Effective']>a.loc[a.Effective.notna(),'Available']).all()
    q=raw('ICSA');r=q[q.Kind=='First'].iloc[-1]
    y=feature('ICSA__Raw');assert y.at[r.Effective]==r.Value
    h=q[q.Available<=r.Available].sort_values('Available').groupby('Period').tail(1).sort_values('Period')
    for n in [4,8,13,17]:
        assert np.isclose(h.tail(n).Value.mean(),feature('ICSA__MA'+str(n)).at[r.Effective])
    assert 'PX_LAST' in raw('Bloomberg')
    v=raw('EvtClaims').query('Eligible')
    assert (v.Effective>v.Release).all()
    np.testing.assert_allclose(v.Z,(v.Direction*v.Error/v.PriorSD).clip(-4,4),atol=1e-8)
def test_nonleaking_inputs(f):
    w=frame('factor_weights_history');d=read('feature_dictionary').set_index('Feature')
    assert (w.TrainEnd.dt.year<w.Vintage).all()
    assert (w.TrainN>=C['minimum']).all()
    p=read('factor_dictionary')
    assert set(f)==set(p.Factor)
    assert len(p)==234 and p.ID.nunique()==39 and p.Core.sum()==16
    assert not roles().Mechanism.eq('').any()
    pure=w[w.Factor.isin(p[p.Section=='Economy'].Factor)]
    assert set(d.loc[pure.Feature].Section)=={'Economy'}
    assert not w.Series.isin(['VIX','EPS','PE','Price']).any()
    assert (read('feature_selection_results').Fits>0).sum()==w.Feature.nunique()
    assert 'EvtGDP__News' not in w.Feature.tolist()
def test_weight_normalization():
    w=frame('factor_weights_history')
    for method,g in w.groupby('Method'):
        a=g.groupby(['Factor','Vintage'])
        if method.startswith('PC'):
            np.testing.assert_allclose(g.Weight.pow(2).groupby([g.Factor,g.Vintage]).sum(),1.,atol=1e-9)
        else:np.testing.assert_allclose(a.Weight.sum(),1.,atol=1e-9)
        if method in ('Balanced','Diffusion'):
            v=g.groupby(['Factor','Vintage','Series']).Weight.sum().groupby(level=[0,1])
            assert (v.max()-v.min()).max()<1e-10
def test_rebuild_parameters(f):
    for key in ['LaborStrength_Balanced','Prices_PC1','Growth_Diffusion','LaborNews_PC2','Rates_EW']:
        w=weights(key,2026)
        x=pd.read_parquet(OUT/'economic_features_daily.parquet',columns=w.Feature.tolist())
        x=x.loc[x.index.year==2026]
        v=transform(x.values,w.Center.values,w.Scale.values,w.Sign.values,w.Offset.values,w.Method.iloc[0])
        g=f.loc[x.index,key].dropna()
        np.testing.assert_allclose(pd.Series(v@w.Weight.values,index=x.index).loc[g.index],g,atol=1e-10)
        assert pd.isna(factor(key,'1988-06-15'))
def test_contributions_and_daily_updates(f):
    c=frame('factor_component_contributions');delta=frame('daily_updates')
    for k in f:
        linked=c[[r for r in c if r.startswith(k+'|')]].sum(axis=1,min_count=1)
        np.testing.assert_allclose(linked,f[k],atol=1e-9,equal_nan=True)
        d=f[k].diff().dropna()
        z=delta.loc[d.index,[k+'|'+t for t in ['Refit','Revision','News','Expiry']]]
        np.testing.assert_allclose(z.sum(axis=1,min_count=4),d,atol=1e-9)
def test_sensitivity():
    a=read('vintage_sensitivity')
    np.testing.assert_allclose(a.Weight+a.Scaling+a.Universe+a.Revision,a.New-a.Old,atol=1e-9)
    assert (a.Revision==0).all()
    assert np.allclose(read('scree').groupby(['ID','Vintage']).Share.sum(),1)
def test_outcomes(f):
    a=frame('target_levels')
    for h in H:
        np.testing.assert_allclose(target('Price',h),100*(a.Price.shift(-h)/a.Price-1),equal_nan=True)
        np.testing.assert_allclose(target('Relative_Tech',h),target('P_Tech',h)-target('Price',h),equal_nan=True)
        np.testing.assert_allclose(target('PEpoints',h),a.PE.shift(-h)-a.PE,equal_nan=True)
        assert target('EPS',h).iloc[-h:].isna().all()
    assert len(frame('factor_target_relationships'))==len(f.columns)*50*len(H)
def test_forecast_purge(f):
    h=126;k='LaborPulse_Balanced';m=dates(f.index);y=target('EPS',h);t=frame('validation_paths')
    t=t[(t.Factor==k)&(t.Target=='EPS')&(t.H==h)]
    for year in [2005,2010,2020,2025]:
        q=t[t.Date.dt.year==year]
        train=m[f.index.get_indexer(m)+h<f.index.searchsorted(pd.Timestamp(year,1,1))]
        a=pd.concat([f[k],y.rename('y')],axis=1).loc[train].dropna()
        b,c=np.polyfit(a[k],a.y,1)
        np.testing.assert_allclose(q.Prediction,c+b*f.loc[q.Date,k],atol=1e-8)
        np.testing.assert_allclose(q.Mean,a.y.mean())
    v=frame('factor_validation')
    assert len(v)==4914 and (v.Disjoint<=v.N).all()
    assert (v.Holm.dropna()>=v.P.dropna()-1e-12).all()
def test_custom():
    cfg=json.loads((IN/'example.json').read_text())
    x,w,g,s=estimate(cfg)
    assert set(x)=={'Custom','Custom_PC1','Custom_PC2'}
    assert x.Custom.notna().sum()>1000
    cfg['items'][0]['Feature']=cfg['items'][1]['Feature']
    with pytest.raises(ValueError):estimate(cfg)
def test_matched_dates():
    u=read('matched_checks')
    assert (u.groupby(['Topic','Sample','Target']).N.nunique()==1).all()
    p=u.pivot_table(index=['Factor','Target'],columns='Sample',values='N')
    assert (p.Matched>=p.ExcludeCrises).all()
