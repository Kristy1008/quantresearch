"""Long samples share one market calendar but keep separate eligibility masks."""
from shared import *
HORIZONS=[21,63,126,189,252,378,504]
WINDOWS=['Expanding','Roll5','Roll10','Roll15','Fixed']
TARGETS=['EPS','PE','Price']+SECT
POOL={s:r.Group for r in pd.read_csv(IN/'history_pool.csv').itertuples() for s in r.Features.split()}
KEYS=list(POOL);CORE=['PAYEMS__Growth3','CPIAUCSL__Growth3']
NEWS=['Bloomberg','Citi','BEGrowth','BEInflation','CitiInflation','Housing','Industry','Surveys','Labor','Households','Retail']
LONG=['Payroll','LongState','LongMomentum','ISMHistory','CoreHistory','BEHistory','CitiHistory']
def audit():
    rows=[]
    for p in sorted(P1.parent.rglob('*')):
        if not p.is_file() or any(k in p.parts for k in ['.git','__pycache__','.pytest_cache']):continue
        if OUT in p.parents and p.name.startswith(('history_','phase4_history')):continue
        rows.append(dict(Path=p.relative_to(P1.parent).as_posix(),Bytes=p.stat().st_size,Kind=p.suffix))
    save(pd.DataFrame(rows),'history_repository')
def span(series,group,key,note):
    a=series.dropna()
    return dict(Layer=group,Key=key,First=a.index.min(),Last=a.index.max(),N=len(a),Note=note)
def make_panel():
    audit()
    p=stage.px();idx=p.index;f=read('panel').reindex(idx);months=at(idx)
    x=stage.p1('macro_features_daily').reindex(idx)
    cover=[]
    f['Price']=p
    for k,col in [('SPXForward','EPS'),('SPX1','Year1'),('SPX2','Year2')]:
        f[col]=native(k).BEST_EPS.reindex(idx)
        assert f[col].dropna().gt(0).all()
    f['Revenue']=native('SPXForward').BEST_SALES.reindex(idx)
    f['PE']=p/f.EPS
    f['Slope']=100*(f.Year2/f.Year1-1)
    f['Blend']=100*(f.EPS/f.Year1-1)
    for k in SECT:
        f['P_'+k]=native(k).PX_LAST.reindex(idx)
        e=native(k+'BF').BEST_EPS.reindex(idx)
        f['E_'+k]=e.where(e>0)
        cover.extend([span(f['P_'+k],'Price',k,'Close'),span(f['E_'+k],'Earnings',k+' 1BF','Positive')])
    for k in ['Y2','Y10','IG','HY','VIX']:
        f[k]=native(k).PX_LAST.reindex(idx)
    f['Cost']=f.Y10+f.IG
    f['Curve']=f.Y10-f.Y2
    for k in NEWS:
        a=native(k).PX_LAST.dropna();slow=k=='CitiInflation'
        v=a.reindex(idx-pd.Timedelta(days=32 if slow else 1),method='ffill',tolerance=pd.Timedelta(days=65 if slow else 40))
        f[k]=v.values
        cover.extend([span(a,'Source',k,'Archive'),span(f[k],'News',k,'Lag32' if slow else 'Lag1')])
    for k in x:
        cover.append(span(x[k],'Feature',k,'Release'))
    f=pd.concat([f.drop(columns=f.columns.intersection(x.columns)),x],axis=1).copy()
    factor_keys=['INDPRO__Growth12','PCEC96__Growth12','HOUST__Growth12','PAYEMS__Growth12','CPIAUCSL__Growth12']
    maps=[];xm=x.loc[months,factor_keys]
    for year in idx.year.unique():
        train=xm[xm.index.year<year].tail(120)
        if len(train)<36:continue
        mu=train.mean();sigma=train.std(ddof=0).where(train.count()>=36)
        sel=idx[idx.year==year]
        z=((x.loc[:,factor_keys]-mu)/sigma).clip(-3.5,3.5)
        g=z.iloc[:,:4];u=g.mean(axis=1).where(g.count(axis=1)>=3);v=z.iloc[:,4]
        f.loc[sel,'LongGrowth']=u.loc[sel];f.loc[sel,'LongPrices']=v.loc[sel]
        for k,a in [('LongDelta',u),('LongPriceDelta',v)]:
            delta=a.reindex(months).diff(3)
            # Only a complete month-end may update the three-month reading.
            f.loc[sel,k]=delta.reindex(sel,method='ffill')
        for k in factor_keys:
            maps.append(dict(Year=year,Feature=k,First=train.index.min(),Last=train.index.max(),Center=mu[k],Scale=sigma[k],N=train[k].count()))
    save(pd.DataFrame(maps),'history_maps')
    assert set(KEYS)<=set(f)
    for t in TARGETS:
        s=t if t not in SECT else 'P_'+t
        y=100*(f[s]/f[s].shift(63)-1)
        f['Past_'+t]=y if t not in SECT else y-f['Past_Price']
    for k in ['Price','EPS','PE','Year1','Year2','Revenue','Slope','Blend','Cost','Curve','IG','HY','VIX','Y10']:
        cover.append(span(f[k],'Index',k,'Close'))
    for k in KEYS+['LongPrices','LongPriceDelta','S_Activity','S_Consumption','I_Labor']:
        if k not in x and k not in NEWS:
            cover.append(span(f[k],'Factor',k,'FixedMap' if k.startswith('Long') else 'PriorMap' if k not in ['VIX','Y10','IG','HY','Curve'] else 'Close'))
    return f,cover

def regimes(f,cover):
    m=at(f.index);r=f.loc[m]
    defs=[(*CORE,0,100*(1.025**.25-1)),('LongGrowth','LongPrices',0,0),('LongDelta','LongPriceDelta',0,0),
          ('ISM_M__Raw','CPIAUCSL__Growth12',50,2.5),('ISM_M__Raw','CPILFESL__Growth12',50,2.5),
          ('BEGrowth','BEInflation',0,0),('Citi','CitiInflation',0,0)]
    data=[]
    for method,(g,i,gc,ic) in zip(LONG,defs):
        prior=None;ep=0
        for date,v,w in zip(m,r[g],r[i]):
            if not np.isfinite(v+w):
                prior=None;continue
            code=2*int(v>=gc)+int(w>=ic)
            if code!=prior: ep+=1
            data.append(dict(Date=date,Method=method,Growth=v,Inflation=w,Gcut=gc,Icut=ic,Raw=code,Code=code,Episode=ep,
               Entry=code!=prior,Previous=prior,StateG=r.at[date,'LongGrowth'],StateI=r.at[date,'LongPrices']))
            prior=code
    panel=pd.DataFrame(data)
    for k,v in panel.groupby('Method'):
        cover.append(span(v.set_index('Date').Code,'Regime',k,'Both'))
    cache(panel,'history_regimes')
    return panel

def valuation(f,cover):
    m=at(f.index);r=f.loc[m]
    results=[];weights=[]
    for name,terms in [('Lean',['Cost','Slope']),('LeanMacro',['Cost','Slope']+CORE)]:
        a=r[terms+['PE']].dropna()
        for mode in ['Held','Fit']:
            for y in (a.index.year.unique() if mode=='Held' else [0]):
                train=a[a.index.year<y] if y else a
                if len(train)<36:continue
                test=a[a.index.year==y] if y else a
                b=np.linalg.lstsq(np.c_[np.ones(len(train)),train[terms]],train.PE,rcond=None)[0]
                for term,val in zip(['Intercept']+terms,b):
                    weights.append(dict(Model=name,Mode=mode,Vintage=y,Feature=term,Beta=val,First=train.index.min(),TrainEnd=train.index.max(),N=len(train)))
                v=test[terms].values@b[1:]+b[0]
                results.append(pd.DataFrame(dict(Date=test.index,Actual=test.PE.values,Model=name,Mode=mode,Level=v)))
    out=pd.concat(results,ignore_index=True)
    save(pd.DataFrame(weights),'history_level_weights')
    wide=out.pivot(index='Date',columns=['Model','Mode'],values='Level')
    wide.columns=['_'.join(col) for col in wide]
    wide['Actual']=r.PE;wide['Anchor']=r['PE~Expanding~Replay~Anchor'].where(r.index.year>=2016)
    cache(wide.reset_index(),'history_valuation')
    for k in wide.columns:
        if k!='Actual':cover.append(span(wide[k],'Valuation',k,'Train36' if k.endswith('Held') else 'Fit' if k.endswith('Fit') else 'PriorMap'))

def main():
    f,cover=make_panel()
    regimes(f,cover);valuation(f,cover)
    cache(f,'history_panel');save(pd.DataFrame(cover),'history_coverage')
    print(get('history_coverage').query("Layer in ['Regime','Valuation']").to_string(index=False))
if __name__=='__main__':main()
