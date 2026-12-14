"""Monthly macro replay on first-observed labels. No revised endpoint in the outcome."""
from models import *
def firstprints():
    led=pd.read_parquet(OUT/'event_ledger.parquet')
    rows=[]
    for name in ['Payroll','CPI','JoblessRate']:
        d=led.loc[(led.Series==name)&led.Eligible,['Period','Release','Actual']].copy()
        d.columns=['Period','Known','Value'];d['Series']=name;d['Basis']='Bloomberg date match'
        rows.append(d)
    src=pd.read_parquet(P1/'data/processed/events.parquet')
    for name in ['HOUST','INDPRO']:
        data=src[src.Series==name].sort_values(['Available','Period'])
        history={};hist=[]
        for date,block in data.groupby('Available'):
            history.update(dict(zip(block.Period,block.Value)))
            for row in block[block.Kind=='First'].itertuples():
                value=row.Value
                if name=='INDPRO':value=100*(value/history.get(row.Period-pd.DateOffset(months=1),np.nan)-1)
                hist.append(dict(Period=row.Period,Known=date,Value=value,Series=name,Basis=row.DateBasis))
        rows.append(pd.DataFrame(hist))
    labels=pd.concat(rows).dropna(subset=['Value']).sort_values(['Series','Period'])
    labels['Month']=labels.Period.dt.to_period('M')
    assert not labels.duplicated(['Series','Month']).any()
    store(labels,'economic_labels')
    return {k:a.set_index('Month') for k,a in labels.groupby('Series')}
def replay(d,cols):
    results=[]
    for year in range(C['first_forecast'],END.year+1):
        train=d[d.Known<pd.Timestamp(year,1,1)];test=d[d.index.year==year]
        if len(train)<40 or test.empty:continue
        assert train.Known.max()<test.index.min()
        a=train[cols].to_numpy(float);b=test[cols].to_numpy(float)
        mean=a.mean(0);sd=a.std(0);sd[sd<1e-10]=1
        a=(a-mean)/sd;b=(b-mean)/sd
        v=train.Y.to_numpy();y=v-v.mean()
        out=test[['Known','Y']].copy()
        for k,n in [('AR',len(cols)-1),('Augmented',len(cols))]:
            out[k]=v.mean()+b[:,:n]@ridge(a,y,list(range(n)))
        out['Slope']=ridge(a,y,list(range(len(cols))))[-1]
        out['Persistence']=test[cols[0]]
        results.append(out)
    return pd.concat(results)
def leads(f,labels,buffer=0):
    x=pd.read_parquet(P1/'output/macro_features_daily.parquet')
    x=x[RAW+['ICSA__MA4','PERMIT__Raw','NEWORDER__Growth12']].join(f[['Breadth','RealImpulse','RealState','S_Credit','BEGrowth','BEInflation']])
    tests={'Payroll':['ICSA__Growth13','ICSA__MA4','TEMPHELPS__Growth3','AWHMAN__Raw','Breadth','RealImpulse','BEGrowth'],
           'HOUST':['PERMIT__Raw','PERMIT__Growth12'],'INDPRO':['NEWORDER__Growth3','NEWORDER__Growth12','ISM_M__Raw','RealState','S_Credit','BEGrowth'],
           'CPI':['PPIACO__Growth12','AHETPI__Growth3','BEInflation']}
    if buffer:
        x=x.reindex(x.index-pd.Timedelta(days=buffer),method='ffill').set_axis(x.index)
        tests={'HOUST':['PERMIT__Raw'],'Payroll':['ICSA__Growth13','AWHMAN__Raw'],'CPI':['AHETPI__Growth3'],'INDPRO':['BEGrowth']}
    pairs=[];forecasts=[]
    for k,features in tests.items():
        l=labels[k]
        for h in [0,1]:
            records=[]
            for dt in sample(f.index,'M'):
                period=dt.to_period('M')+h
                if period not in l.index or l.loc[period,'Known']<=dt:continue
                history=l[l.Known<dt].sort_index()
                if len(history)<3 or history.index[-1]<dt.to_period('M')-3:continue
                records.append(dict(Date=dt,Known=l.loc[period,'Known'],Y=l.loc[period,'Value'],Lag=history.Value.iloc[-1],
                    Average=history.Value.iloc[-3:].mean(),Last=history.Known.iloc[-1]))
            design=pd.DataFrame(records).set_index('Date').join(x[features])
            for v in features:
                d=design[['Known','Y','Lag','Average',v]].dropna()
                a=replay(d,['Lag','Average',v])
                forecasts.append(a.assign(Target=k,Lead=h,Feature=v))
                effect,lo,hi,prob=inference(a.Y,a.AR,a.Augmented,6)[0]
                pairs.append(dict(Target=k,Feature=v,Lead=h,N=len(a),Skill=effect,Low=lo,High=hi,P=prob,
                   RMSE_AR=np.mean((a.AR-a.Y)**2)**.5,RMSE=np.mean((a.Augmented-a.Y)**2)**.5,
                   Early=skill(a[a.Known.dt.year<2020],'AR','Augmented'),Recent=skill(a[a.index.year>=2022],'AR','Augmented'),
                   ExShock=skill(a[(a.Known.dt.year<2020)|(a.index.year>=2022)],'AR','Augmented'),
                   MedianSlope=a.Slope.median(),PositiveShare=(a.Slope>0).mean()))
    t=pd.DataFrame(pairs);t['Holm']=holm(t.P)
    if buffer:
        store(t,'leading_delayed');return
    store(t,'leading')
    pd.concat(forecasts).rename_axis('Date').reset_index().to_parquet(OUT/'economic_predictions.parquet')
    print(t.nlargest(6,'Skill')[['Target','Feature','Lead','Skill','Low','High','Recent','Holm']].round(2).to_string(index=False))
def turning(f,labels):
    m=f.loc[sample(f.index,'M')]
    u=labels['JoblessRate'];u=u.reindex(pd.period_range(u.index.min(),u.index.max(),freq='M'))
    delta=u.Value.diff(3).round(3)
    events=u.Known[delta.ge(.3)&(u.Known>=m.index.min())].dropna().sort_values()
    def space(d):
        keep=[]
        for dt in d:
            if len(keep)==0 or dt>keep[-1]+pd.DateOffset(months=6):keep.append(dt)
        return pd.DatetimeIndex(keep)
    # Collapse chains of repeated rises within six months into one onset.
    onset=pd.DatetimeIndex([d for i,d in enumerate(events) if i==0 or d>events.iloc[i-1]+pd.DateOffset(months=6)])
    flags={'Breadth':m.Breadth<.40,'State':m.S_Activity<0,'PC1':m.ActivityPC<0,'Impulse':m.I_Activity<0,'Acceleration':m.Acceleration<0,
        'Credit':m.I_Credit<0,'Labor':m.I_Labor<0,'Reversal':(m.Citi<0)&(m.Citi.shift(1)>=0),'Labor + credit':(m.I_Credit<0)&(m.I_Labor<0)}
    flags.update({'Ex unemployment':m.ExUnemployment<.40,'Ex labor':m.ExLabor<.40})
    state=m.index[flags['State']&~flags['State'].shift(1,fill_value=True)]
    ledger=[];scores=[]
    for k,flag in flags.items():
        alarms=space(m.index[flag&~flag.shift(1,fill_value=True)])
        valid=alarms[alarms+pd.DateOffset(months=6)<=END]
        def soon(t,ep):return ep[(ep>t)&(ep<=t+pd.DateOffset(months=6))]
        match={d:soon(d,onset) for d in valid}
        hit=[d for d in valid if len(match[d])]
        covered={ep for d in hit for ep in match[d]}
        leads=[(match[t][0]-t).days for t in hit]
        scores.append(dict(Signal=k,Alarms=len(valid),Hits=len(hit),FalseAlarms=len(valid)-len(hit),FalseShare=1-len(hit)/max(1,len(valid)),
            Episodes=len(onset),Misses=len(onset)-len(covered),MedianLeadDays=np.median(leads) if leads else None,
            PrecedesState=sum(len(soon(d,state))>0 for d in valid),Censored=len(alarms)-len(valid)))
        ledger.extend(dict(Signal=k,Alarm=d,NextEvent=match[d][0] if d in hit else None,Censored=d not in valid) for d in alarms)
    store(pd.DataFrame(ledger),'alarms');store(pd.DataFrame(scores),'turns')
    store(pd.DataFrame({'Event':onset}),'unemployment_episodes')
    store(pd.DataFrame({'Known':u.Known,'Change':delta}).dropna(),'unemployment')
    print(onset)
def divergence(f):
    m=f.loc[sample(f.index,'M')]
    rows=[]
    for v in GAPS:
        for h in [1,3,6]:
            s=m[v]
            d=pd.DataFrame(dict(Spot=s,Past=s.shift(1),Y=s.shift(-h),Known=m.index.to_series().shift(-h))).dropna()
            a=replay(d,['Spot','Past'])
            gain,lo,hi,prob=inference(a.Y,a.Persistence,a.AR,6)[0]
            rows.append(dict(Gap=v,Months=h,N=len(a),Skill=gain,Low=lo,High=hi,P=prob,AR2vsAR1=skill(a,'AR','Augmented'),
                 Recent=skill(a[a.index.year>=2022],'Persistence','AR'),Correlation=a.Persistence.corr(a.Y),
                 Closer=(a.Y.abs()<a.Persistence.abs()).mean()))
    r=pd.DataFrame(rows);r['Holm']=holm(r.P);store(r,'divergence')
def main():
    f=pd.read_parquet(OUT/'signals.parquet')
    l=firstprints();leads(f,l);leads(f,l,7);turning(f,l);divergence(f)
if __name__=='__main__':main()
