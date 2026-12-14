from shared import *
def aligned_change(idx,x,lags):
    maps=stage.get('factor_maps')
    a=maps[(maps.Role=='State')&(maps.Method=='EW')]
    values=[]
    for year in sorted(set(idx.year)):
        current=idx[idx.year==year]
        v=a[a.Year==year]
        z={}
        for k in ['Activity','Consumption','Housing','Labor','Inflation']:
            r=v[v.Block==k]
            d=x[r.Feature].values
            m=np.nan_to_num(np.clip((d-r.Center.values)/r.Scale.values,-3.5,3.5))*r.Direction.values-r.Offset.values
            z[k]=m@r.Weight.values
        t=pd.DataFrame(z,index=idx)
        t['Growth']=t[['Activity','Consumption','Housing','Labor']].mean(axis=1)
        g=t[['Growth','Inflation']]
        values.append(g.diff(lags).loc[current])
    return pd.concat(values)
def main():
    f=stage.p2('signals').loc[calendar()]
    x=stage.p1('macro_features_daily')
    months=at(f.index);weekly=at(f.index,'W-FRI')
    monthly=f.loc[months];raw=x.loc[months]
    methods={};sequence=[];summary=[]
    for name,ids in [('State',months),('Band',months),('Confirm',months),('Weekly',weekly)]:
        methods[name]=(f.loc[ids,'RealState'],f.loc[ids,'S_Inflation'],0,0)
    for h,key in [(3,'Momentum'),(6,'SixMonth')]:
        ch=aligned_change(months,raw,h)
        methods[key]=(ch.Growth,ch.Inflation,0,0)
    for name,k in [('Observable','CPIAUCSL__Growth12'),('CoreCPI','CPILFESL__Growth12')]:
        methods[name]=(raw.ISM_M__Raw,raw[k],C['ismpivot'],C['cpipivot'])
    methods['BE']=(monthly.BEGrowth,monthly.BEInflation,0,0)
    methods['CitiPair']=(monthly.Citi,monthly.CitiInflation,0,0)
    for name,(growth,infl,gt,it) in methods.items():
        last=prior=None;num=0
        for dt in growth.index:
            g=growth.loc[dt];p=infl.loc[dt]
            if not np.isfinite(g+p):continue
            rawcode=2*int(g>=gt)+int(p>=it);code=rawcode
            if name=='Band' and last is not None:
                code=(last//2 if abs(g)<C['neutral'] else rawcode//2)*2+(last%2 if abs(p)<C['neutral'] else rawcode%2)
            if name=='Confirm' and last is not None and prior!=rawcode:code=last
            if code!=last:num+=1
            sequence.append(dict(Method=name,Date=dt,Growth=g,Inflation=p,Gcut=gt,Icut=it,Raw=rawcode,Code=code,
             Episode=num,Entry=code!=last,Previous=last,StateG=f.at[dt,'RealState'],StateI=f.at[dt,'S_Inflation']))
            prior=rawcode;last=code
    panel=pd.DataFrame(sequence)
    assert panel[['Method','Date']].duplicated().sum()==0
    for method,d in panel.groupby('Method'):
        runs=d.groupby('Episode').size()
        summary.append(dict(Method=method,N=len(d),First=d.Date.min(),Through=d.Date.max(),Runs=len(runs),Switch=(len(runs)-1)/(len(d)-1),
             Median=runs.median(),Longest=runs.max(),Latest=d.Code.iloc[-1],Growth=d.Growth.iloc[-1],Inflation=d.Inflation.iloc[-1],
             Near=((d.Growth.sub(d.Gcut).abs()<.2)|(d.Inflation.sub(d.Icut).abs()<.2)).mean()))
    cache(panel,'regimes')
    for k in ['Growth','Inflation','Code']:
        assert panel[k].notna().all()
    a=panel.pivot(index='Date',columns='Method',values='Code').ffill().loc[months]
    agree=pd.DataFrame({k:{j:(a[k].dropna().reindex(a[[j,k]].dropna().index)==a[j].reindex(a[[j,k]].dropna().index)).mean() for j in a} for k in a})
    save(agree.rename_axis('Method').reset_index(),'agreement')
    save(pd.DataFrame(summary),'regime_stats')
    print(pd.DataFrame(summary)[['Method','N','Runs','Latest','Growth','Inflation']].round(2).to_string(index=False))
    print('Momentum raw-vintage difference',sum((monthly.RealState.diff(3)>=0).loc[months[3:]]!=(methods['Momentum'][0].dropna()>=0)))
if __name__=='__main__':main()
