"""All contemporaneous estimates are kept separate from forecasts."""
from shared import *
from pull_data import dgs
from statsmodels.tsa.stattools import adfuller

BASE=['Cost','Bloomberg','PolicyGap','Sales3','VolRatio','SalesTurn']
AUG=['RealImpulse','S_Inflation','S_Credit']
MACRO=['RealState','RealImpulse','S_Labor','S_Inflation','S_Credit','S_PolicyLiquidity','Breadth']
EBASE=['Revenue','Slope','Sales3']
EADD=['I_Activity','I_Labor','S_Inflation','S_Credit']
def construct():
    idx=calendar()
    raw=stage.p1('macro_features_daily')
    f=stage.read('equity_inputs').loc[idx].copy()
    p=native('SPXForward').reindex(stage.px().index)
    f['Revenue']=p.BEST_SALES
    f['Sales3']=100*((p.BEST_SALES/p.BEST_SALES.shift(756))**(1/3)-1)
    f['SalesTurn']=p.BEST_SALES.pct_change(252,fill_method=None).diff(252)*100
    m=stage.p2('levels')
    f['Y10']=m.Y10;f['IG']=m.IG.ffill(limit=3)
    f['Cost']=f.Y10+f.IG
    f['DFF']=raw.DFF__Raw
    one=dgs()
    if one.empty:raise ValueError('Missing cached daily DGS1. Run the public-only collector first.')
    f['OneYear']=one.dropna().reindex(idx-pd.Timedelta(days=1),method='ffill',tolerance=pd.Timedelta(days=7)).values
    f['PolicyGap']=f.OneYear-f.DFF
    y=native('Y10').PX_LAST.reindex(stage.px().index).ffill(limit=3)
    f['RateVol']=100*np.sqrt(252)*y.diff().rolling(63).std()
    f['VolRatio']=f.VIX/f.RateVol
    f['Year1']=native('SPX1').BEST_EPS;f['Year2']=native('SPX2').BEST_EPS
    f['Slope']=100*(f.Year2/f.Year1-1)
    f['Blend']=100*(f.EPS/f.Year1-1)
    f['Trend']=np.arange(len(f))/252
    for t in ['EPS','PE','Price']:
        v=stage.px() if t=='Price' else (p.BEST_EPS if t=='EPS' else stage.px()/p.BEST_EPS)
        for h in H:f[t+'Ret'+str(h)]=v.pct_change(h,fill_method=None)*100
    for r in pd.read_csv(IN/'screen.csv').itertuples():
        for k in r.Features.split():
            if k not in f and k in raw:f[k]=raw[k]
    for k in SECT:
        f['P_'+k]=native(k).PX_LAST
        a=native(k+'BF').BEST_EPS;f['E_'+k]=a.where(a>0)
    return f
def solve(x,y,lag=12):
    # Native scale OLS with Bartlett HAC, no whitening.
    X=np.c_[np.ones(len(y)),x]
    b=np.linalg.lstsq(X,y,rcond=None)[0];r=y-X@b
    u=X*r[:,None];s=u.T@u;inv=np.linalg.pinv(X.T@X)
    for j in range(1,lag+1):
        a=u[j:].T@u[:-j];s+=(1-j/(lag+1))*(a+a.T)
    cov=inv@s@inv*(len(X)/(len(X)-len(b)))
    se=np.sqrt(np.maximum(0,np.diag(cov)))
    return b,se,r
def r2(a,b):return 1-np.sum((a-b)**2)/np.sum((a-np.mean(a))**2)
def level_models(f):
    weeks=at(f.index,'W-FRI')
    logs=[];diagnostics=[];records=[];ab=[]
    specs={'PE':{'CostOnly':BASE[:3],'Anchor':BASE,'Macro':MACRO,'Joint':BASE+AUG,'Overlay':AUG},
           'EPS':{'TrendOnly':['Trend'],'Fundamental':EBASE,'Macro':MACRO,'Joint':EBASE+EADD}}
    models={}
    for target,group in specs.items():
        for window in ['Expanding','FiveYear']:
            for mode in ['Replay','Fitted']:
                origins=list(range(C['early_fit'],END.year+1)) if mode=='Replay' else [0]
                for name,features in group.items():
                    root=target,window,mode,name
                    out=pd.Series(index=f.index,dtype=float)
                    dep=f[target].copy()
                    if name=='Overlay':dep=dep-models[target,window,mode,'Anchor']
                    for yr in origins:
                        stop=pd.Timestamp(yr,1,1) if yr else END+pd.Timedelta(days=1)
                        train=weeks[weeks<stop]
                        if window=='FiveYear':train=train[train>=stop-pd.DateOffset(years=5)]
                        t=f.loc[train,features].assign(Dependent=dep.loc[train]).dropna()
                        if len(t)<70:continue
                        a=f.index[f.index.year==yr] if yr else f.index[f.index>=t.index[0]]
                        X=t[features].to_numpy(float);y=t.Dependent.to_numpy()
                        b,se,res=solve(X,y)
                        val=f.loc[a,features].to_numpy(float)
                        out.loc[a]=b[0]+val@b[1:]
                        row=dict(Target=target,Window=window,Mode=mode,Model=name,Vintage=yr,N=len(t),First=t.index[0],Last=t.index[-1])
                        vif=np.diag(np.linalg.pinv(np.atleast_2d(np.corrcoef(X.T)))) if X.shape[1]>1 else [1.]
                        for j,k in enumerate(['Intercept']+features):
                            logs.append(dict(**row,Feature=k,Beta=b[j],SE=se[j],HAC=b[j]/se[j] if se[j]>0 else np.nan,VIF=vif[j-1] if j else None))
                        if not yr:
                            diff=np.diff(y);xx=np.diff(X,axis=0)
                            dr=solve(xx,diff)[2];R=r2(y,y-res)
                            diagnostics.append(dict(**row,R2=R,AdjR2=1-(1-R)*(len(t)-1)/(len(t)-len(b)),RMSE=np.sqrt(np.mean(res**2)),
                             DW=np.sum(np.diff(res)**2)/np.sum(res**2),Lag1=np.corrcoef(res[1:],res[:-1])[0,1],DiffR2=r2(diff,diff-dr),
                             MaxVIF=max(vif),ADF_Y=adfuller(y,maxlag=12,autolag=None,result_object=False)[1],ADF_res=adfuller(res,maxlag=12,autolag=None,result_object=False)[1]))
                        if mode=='Replay' and window=='Expanding' and name=='Joint':
                            for term in (AUG if target=='PE' else EADD):
                                j=features.index(term)
                                par=solve(np.delete(X,j,axis=1),y)[0]
                                pred=par[0]+np.delete(val,j,axis=1)@par[1:]
                                tmp=pd.DataFrame(dict(Date=a,Target=target,Feature=term,Removed=pred,Full=out.loc[a].values,Truth=f.loc[a,target].values))
                                ab.append(tmp[tmp.Date.isin(weeks)&(tmp.Date.dt.year>=C['first_test'])])
                    if name=='Overlay':out+=models[target,window,mode,'Anchor']
                    models[root]=out
                    f['~'.join(root)]=out
                    d=pd.DataFrame(dict(Date=weeks,Target=target,Window=window,Mode=mode,Model=name,Actual=f.loc[weeks,target].values,Implied=out.loc[weeks].values))
                    if mode=='Replay':d=d[d.Date.dt.year>=C['first_test']]
                    records.append(d.dropna())
    rec=pd.concat(records,ignore_index=True);rec['Gap']=rec.Actual-rec.Implied
    f['Gap']=f.PE-models['PE','Expanding','Replay','Anchor']
    f['EPSGap']=f.EPS-models['EPS','Expanding','Replay','Fundamental']
    cache(rec,'level_estimates');save(pd.DataFrame(logs),'level_weights');save(pd.DataFrame(diagnostics),'diagnostics')
    effects=[]
    for (k,v),r in pd.concat(ab).dropna().groupby(['Target','Feature']):
        effects.append(dict(Target=k,Feature=v,N=len(r),Skill=100*(1-((r.Truth-r.Full)**2).mean()/((r.Truth-r.Removed)**2).mean())))
    save(pd.DataFrame(effects),'level_omission')
    cache(f,'panel')
    print(rec.query("Mode=='Replay' and Window=='Expanding'").groupby(['Target','Model']).Gap.agg(lambda x:np.sqrt(np.mean(x*x))).round(3))
    print(f.iloc[-1][['Cost','PolicyGap','Sales3','VolRatio','SalesTurn','PE','Gap','EPS','EPSGap']].round(3).to_dict())
def main():
    f=construct()
    print('Missing inputs',f[BASE+MACRO+EBASE].isna().sum().loc[lambda x:x>0].to_dict())
    level_models(f)
if __name__=='__main__':main()
