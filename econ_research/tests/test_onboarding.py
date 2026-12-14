"""Offline first-install and training-boundary tests. No vendor data in fixtures."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pandas as pd
import numpy as np
import pytest
from bootstrap import collector,dated,survey,reference
from types import SimpleNamespace
from equity_models import predict

def test_resume_by_request_identity(tmp_path):
    class Fake:
        calls=0
        def get(self,t,f,s,e,o):
            self.calls+=1
            return [{'securityData':{'fieldData':[] if o else [{'date':s,'PX_LAST':100.}]}}]
    desk=Fake()
    for _ in range(2):
        fetch=collector(desk,tmp_path,'2001-01-02','2001-01-05')
        assert fetch('X',['PX_LAST']).PX_LAST.tolist()==[100.]
        with pytest.raises(RuntimeError):fetch('X',['PX_LAST'],{'period':'1'})
    assert desk.calls==2

def test_cross_check_and_release_dates():
    idx=pd.bdate_range('2000-01-01','2001-01-01')
    r=SimpleNamespace(Series='X',Frequency='M',Start='2000-01-01',Source='ALFRED')
    d=pd.DataFrame(dict(Period=pd.to_datetime(['2000-01-01','2000-02-01']),Available=pd.to_datetime(['2000-02-10','2000-03-10']),Value=[1.,2.]))
    ref=pd.DataFrame(dict(Period=d.Period,Release=pd.to_datetime(['2000-02-10','2000-03-13'])))
    a=dated(d,r,ref,idx,'2000-12-31')
    assert list(a.DateBasis)==['ALFRED + Bloomberg agree','Different provider dates']
    assert pd.isna(a.AnnouncementDate.iloc[1]) and (a.Effective>a.Available).all()

def test_unmatched_survey_rejected():
    idx=pd.bdate_range('2000-01-01','2001-01-01')
    r=SimpleNamespace(Series='EvtSales',Bloomberg='S',Direction=1)
    d=pd.DataFrame(dict(date=pd.to_datetime(['2000-01-31']),ECO_RELEASE_DT=[20000210],ACTUAL_RELEASE=[3.],
                        BN_SURVEY_MEDIAN=[2.],BN_SURVEY_NUMBER_OBSERVATIONS=[15]))
    c=pd.DataFrame(dict(date=pd.to_datetime(['2000-02-10']),ACTUAL_RELEASE=[3.],BN_SURVEY_MEDIAN=[2.]))
    ev=pd.DataFrame(dict(Series=['RSAFS'],Kind=['First'],Period=pd.to_datetime(['2000-01-01']),Available=c.date))
    def ok():return survey(r,d,c,ev,None,idx,'2000-12-31').Eligible.iloc[0]
    assert ok()
    c.loc[0,'BN_SURVEY_MEDIAN']=1.
    assert not ok()
    c.loc[0,'BN_SURVEY_MEDIAN']=2.
    ev['Available']=pd.Timestamp('2000-02-11')
    assert not ok()

def test_forward_model_excludes_unsettled_labels():
    dates=pd.date_range('1999-01-01',periods=120,freq='MS')
    x=pd.DataFrame({'x':np.arange(120,dtype=float)},index=dates)
    y=x.x*2+1
    end=pd.Series(dates+pd.DateOffset(months=6),index=dates)
    out=dates[72:84]
    def fit():return predict(x,y,out,end,'Expanding')
    before=fit()
    y.loc[end>=out[0]]=1000000
    np.testing.assert_allclose(before,fit())
    np.testing.assert_allclose(before,2*x.loc[out].x+1)
