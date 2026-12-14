"""Run after the offline study. No new terminal connection required."""
import json
import numpy as np
import pandas as pd
import pytest
from src.features import snapshots,transform,align,panel
from src.data import tag,prices
from src.models import Fit,endrows,select,match
from src.settings import RAW,PROC,OUT,C,catalog
from src.validation import returns,training

@pytest.fixture(scope='module')
def x():return pd.read_parquet(OUT/'macro_features_daily.parquet')
@pytest.fixture(scope='module')
def events():return pd.read_parquet(PROC/'events.parquet')

def test_probe_and_session_calendar():
    log=json.loads((RAW/'bloomberg_probe.json').read_text())
    assert log['market'][0]['securityData']['fieldData']
    def release(k):return [x for r in log[k] if r['securityData']['security']=='CPI YOY Index' for x in r['securityData']['fieldData']]
    assert any(v['date']=='2024-11-30' and v['ECO_RELEASE_DT']==20241211 for v in release('override_None'))
    assert any(v['date']=='2024-12-11' and v.get('ACTUAL_RELEASE')==2.7 for v in release('override_1'))
    idx=prices().index
    for d in ['2001-09-12','2012-10-29','2025-01-09','2024-12-25']:assert pd.Timestamp(d) not in idx

def test_actual_release_and_revision(events,x):
    e=events[(events.Series=='CPIAUCSL')&(events.Period==pd.Timestamp('2024-11-01'))]
    assert e.iloc[0].Effective==pd.Timestamp('2024-12-12')
    assert x.at['2024-12-12','CPIAUCSL__Raw']==e.iloc[0].Value
    assert x.at['2024-12-11','CPIAUCSL__Raw']!=e.iloc[0].Value
    assert e.iloc[1].Value!=e.iloc[0].Value and e.iloc[1].Kind=='Revision'
    assert (events.Effective.dropna()>events.Available[events.Effective.notna()]).all()

def test_unchanged_gap_and_stale():
    a=pd.to_datetime(['2020-01-03','2020-01-10','2020-01-17','2020-01-24','2020-01-31'])
    d=pd.DataFrame(dict(Available=a,Period=a-pd.Timedelta(days=6),Value=[10.,10.,np.nan,14.,18.]))
    info,h,mid=snapshots(d,'W',4)
    assert info.Unchanged.iloc[1] and info.NewPeriods.iloc[2]==0
    assert np.isnan(h[-1,-3]) and np.isnan(h[-1].mean())
    idx=pd.to_datetime(['2020-01-03','2020-01-06','2020-03-04'])
    out=align(info,pd.DataFrame(h),idx,21)
    assert out.iloc[0].isna().all() and out.iloc[1,-1]==10 and out.iloc[-1].isna().all()

def test_same_day_edits():
    d=pd.DataFrame(dict(Period=pd.to_datetime(['2020-01-01','2020-01-01','2020-02-01']),
        Available=pd.to_datetime(['2020-02-02','2020-03-02','2020-03-02']),Value=[2.,3.,4.]))
    a,b,c=snapshots(d,'M',3)
    assert b[0,-1]==2 and c[1,-1]==3 and list(b[1,-2:])==[3,4]

def test_native_claims(events,x):
    d=events[events.Series=='ICSA']
    for day in x.loc['2021-04':'2021-06'].index[::5]:
        raw=d[d.Available<day].sort_values('Available').drop_duplicates('Period',keep='last').sort_values('Period')
        assert raw.Value.iloc[-4:].mean()==x.at[day,'ICSA__MA4']

def test_truncation(events,x):
    c=catalog().loc[['ICSA','COVEMP','CPIAUCSL','DFF','ISM_M']]
    cutoff=pd.Timestamp('2018-07-17')
    short=x.index[x.index<=cutoff]
    d=events[events.Series.isin(c.index)&(events.Available<=cutoff)]
    y,*_=panel(c,d,short)
    pd.testing.assert_frame_equal(y,x.loc[short,y.columns],check_exact=False,atol=1e-9)

def test_edit_catalog(tmp_path):
    c=catalog().iloc[:2].reset_index(drop=True)
    c.loc[0,'Enabled']=0
    c.loc[1,['Series','Block']]=['NEW_ID','New group']
    path=tmp_path/'test.xlsx'
    c.to_excel(path,index=False)
    assert catalog(path).index.tolist()==['NEW_ID']
    c.loc[1,'Direction']=0
    c.to_excel(path,index=False)
    with pytest.raises(ValueError):catalog(path)

def test_forward_boundary():
    p=prices()[C['target']]
    for h in C['horizons']:
        y=returns(p,h)
        assert y.iloc[-h:].isna().all()
        assert y.iloc[12]==p.iloc[12+h]/p.iloc[12]-1
        start=p.index.searchsorted(pd.Timestamp(C['test'],1,1))
        ids=training(p.index,start,h)
        assert ids[-1]+h==start-1
    pred=pd.read_parquet(OUT/'predictions.parquet')
    assert pred.loc[pred.Sample=='Validation','End'].max().year<C['test']
    assert (pred.End>pred.index).all()

def test_training_only(x):
    defs=pd.read_csv(OUT/'feature_dictionary.csv',index_col=0)
    log=pd.read_parquet(PROC/'release_log.parquet')
    train=x.loc[endrows(x.index[x.index.year<2020])[-C['window']:]]
    s,_,_=select(train,defs,log,2020)
    z,_,_=select(train,defs,log[log.Available<'2020-01-01'],2020)
    assert z==s
    model=Fit(train,defs,s['State'])
    a=model.score(x.loc['2020-01'])
    saved=pd.read_parquet(OUT/'macro_factors_daily.parquet').loc['2020-01',a.columns]
    np.testing.assert_allclose(a,saved,atol=1e-9)
    assert len(set(i.split('__')[0] for i in model.cols))==len(model.cols)

def test_component_assignment():
    a=np.eye(3); b=a[:,[2,0,1]]*[-1,1,-1]
    i,j,sign=match(a,b)
    np.testing.assert_allclose(a[:,i],b[:,j]*sign)

def test_vintage_experiment():
    d=pd.read_csv(OUT/'factor_sensitivity.csv')
    v=d[(d.From==2024)&(d.To==2025)&(d.Group=='Global')&(d.PC==1)]
    assert {'Annual refit','Weights only','Scaler only','Later data only'}.issubset(v.Experiment)
    assert np.allclose(v.LastB-v.LastA,v.LastDelta)
    w=d[(d.Experiment=='Weights only')&(d.PC==0)]
    assert np.allclose(w.MAD,0)

def test_change_bridge():
    a=pd.read_parquet(OUT/'factor_attribution_daily.parquet')
    np.testing.assert_allclose(a.Change,a[['Refit','Rescale','Release','Revision','Availability','Mixed']].sum(axis=1),atol=1e-10)
    b=pd.read_parquet(OUT/'contributions.parquet')
    for k in ['EW_Global','PC1_Global']:
        d=a[a.Factor==k].set_index('Date')
        vals=b.groupby('Date')[k].sum().reindex(d.index,fill_value=0)
        np.testing.assert_allclose(vals,d.Change-d.Refit-d.Rescale,atol=1e-9)

def test_loss_reproduction():
    pred=pd.read_parquet(OUT/'predictions.parquet')
    ref=pd.read_csv(OUT/'factor_comparison.csv')
    for (target,sample,h),v in pred.groupby(['Target','Sample','Horizon']):
        m=ref[(ref.Target==target)&(ref.Sample==sample)&(ref.Horizon==h)]
        for r in m.itertuples():
            loss=(v.Actual-v[r.Method])**2
            assert np.isclose(1-loss.sum()/((v.Mean-v.Actual)**2).sum(),r.R2)
            assert np.isclose(loss.mean()**.5,r.RMSE)

def test_offline_output():
    import openpyxl
    h=(OUT/'research_report_en.html').read_text(encoding='utf8')
    assert '/*DATA*/' not in h and '/*PLOTLY*/' not in h and 'function attribution' in h
    for name,tab in [('research_results','factor_comparison'),('macro_data','Release log')]:
        w=openpyxl.load_workbook(OUT/(name+'.xlsx'),read_only=True)
        assert w[tab].max_row>100
        w.close()
