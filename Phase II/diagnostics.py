"""Secondary controls. These do not alter the primary specification."""
from models import *
from mechanisms import ols
import inputs
def checks(f,p,y):
    ledger=pd.read_parquet(OUT/'event_ledger.parquet')
    ev=ledger[ledger.Z.notna()]
    checks=[]
    for label,a in [('Archive agreement',ev[ev.Release==ev.Archive]),('No claims',ev[ev.Series!='Claims']),
                    ('20+ responses',ev[ev.PollN>=20])]:
        z,_=inputs.news(a,close().index)
        d=z.reindex(f.index).dropna(how='all')
        design=d.fillna(0).join(d.notna().astype(float).add_prefix('D_')).assign(Constant=1)
        for target in ['Y2','SPX']:
            estimate=ols(design,p[1][target])
            for signal in d:
                checks.append(dict(Filter=label,Target=target,Signal=signal,N=d[signal].count(),**estimate.loc[signal].to_dict()))
    store(pd.DataFrame(checks),'event_checks')
    m=sample(f.index,'M')
    t=pd.read_csv(OUT/'turns.csv')
    a=pd.read_csv(OUT/'alarms.csv',parse_dates=['Alarm'])
    episodes=pd.DatetimeIndex(pd.read_csv(OUT/'unemployment_episodes.csv').Event)
    base=m[m+pd.DateOffset(months=6)<=END]
    hit=(base.to_numpy()[:,None]<episodes.to_numpy()[None,:])&((base+pd.DateOffset(months=6)).to_numpy()[:,None]>=episodes.to_numpy()[None,:])
    ps=[]
    for key in t.Signal:
        alarms=base.isin(a.loc[(a.Signal==key)&~a.Censored,'Alarm'])
        null=[hit[np.roll(alarms,j)].any(axis=0).sum() for j in range(len(base))]
        ps.append(np.mean(np.array(null)>=null[0]))
    t['RotationP']=ps;t['Holm']=list(holm(ps[:-2]))+list(holm(ps[-2:]));store(t,'turns')
    # Diagnostic quarterly walk. All prior-quarter news is required before the first close of the quarter.
    z=pd.read_parquet(OUT/'news_by_date.parquet')
    q=z.resample('QE').sum(min_count=1)
    px=close().loc[f.index];first=px.groupby(px.index.to_period('Q')).head(1)
    start=first.index[first.index.to_period('Q').end_time.normalize()<=END]
    d=q.reindex(start.to_period('Q').start_time-pd.Timedelta(days=1));d.index=start
    d['Known']=start.to_period('Q').end_time.normalize()
    d['Y']=100*(px.reindex(d.Known,method='ffill').to_numpy()/first.loc[start]-1)
    d=d.iloc[1:].copy();rows=[]
    for dt,r in d.iterrows():
        if dt.year<C['first_forecast']:continue
        train=d[d.Known<pd.Timestamp(dt.year,1,1)]
        x=train[['Activity','Price']].to_numpy();u=(x-x.mean(0))/x.std(0)
        v=train.Y.to_numpy()
        b=ridge(u,v-v.mean(),[0,1])
        rows.append(dict(Start=dt,End=r.Known,Y=r.Y,Mean=v.mean(),News=v.mean()+((r[['Activity','Price']].to_numpy(float)-x.mean(0))/x.std(0))@b))
    q=pd.DataFrame(rows);store(q,'quarter_replay')
    print('Quarter',len(q),inference(q.Y,q.Mean,q.News,4)[0],skill(q[q.Start.dt.year>=2022],'Mean','News'))
def sectors(f,p,y):
    rows=[]
    t=sample(f.index,'M')
    for h in C['horizons']:
        for window,values in [('Same window',p[h]),('Forward',y[h])]:
            for era,period in [('2010-18',t[t.year<2019]),('2019+',t[t.year>=2019]),('2022+',t[t.year>=2022])]:
                for name,days in f.loc[period].groupby('Regime'):
                    ids=days.index
                    ids=ids[values.loc[ids,SECTORS].notna().all(axis=1)]
                    if window=='Forward' and era=='2010-18':ids=ids[f.index.to_series().shift(-h).loc[ids].dt.year<2019]
                    for k in SECTORS+STYLES:
                        a=values.loc[ids,k].dropna()
                        rows.append(dict(Sector=k,H=h,Window=window,Period=era,Regime=name,N=len(a),Mean=a.mean(),Median=a.median(),
                           P25=a.quantile(.25),P75=a.quantile(.75),Vol=values.loc[a.index,'Vol_'+k].mean(),
                           Drawdown=values.loc[a.index,'DD_'+k].mean(),BetaAdjusted=values.loc[a.index,'Beta_'+k].mean() if k in SECTORS else None))
    store(pd.DataFrame(rows),'sectors')
def simple(f,p,y):
    # Hindsight-motivated diagnostic. Single additional release family versus own history.
    idx=sample(f.index);statistics=[]
    for h in [21,63]:
        for k in ['EPS','RollNet','PE','Revenue','RV','SPX','Y2']:
            for v in ['BEGrowth','BEInflation','I_Activity','Citi','Bloomberg','RealImpulse']:
                a=pd.DataFrame(dict(X=f[v],Lag=p[h][k],Y=y[h][k],End=f.index.to_series().shift(-h))).loc[idx].dropna()
                records=[]
                for yr in range(C['first_forecast'],END.year+1):
                    tr=a[a.End<pd.Timestamp(yr,1,1)]
                    te=a[a.index.year==yr]
                    if te.empty:continue
                    x=tr[['Lag','X']].values;t=te[['Lag','X']].values
                    t=(t-x.mean(0))/x.std(0);x=(x-x.mean(0))/x.std(0)
                    u=tr.Y.values
                    pred=[u.mean()+t[:,:n]@ridge(x,u-u.mean(),list(range(n))) for n in [1,2]]
                    records.append(te.assign(AR=pred[0],Plus=pred[1]))
                d=pd.concat(records);gain,l,r,prob=inference(d.Y,d.AR,d.Plus,max(8,2*int(np.ceil(h/5))))[0]
                statistics.append(dict(Target=k,H=h,Signal=v,N=len(d),Skill=gain,Low=l,High=r,P=prob,
                   Spaced=skill(independent(d),'AR','Plus'),Recent=skill(d[d.index.year>=2022],'AR','Plus'),
                   ExShock=skill(d[(d.End.dt.year<2020)|(d.index.year>=2022)],'AR','Plus')))
    a=pd.DataFrame(statistics);a['Holm']=holm(a.P)
    store(a,'small_models')
    print(a.query("Signal=='BEGrowth' and H==63").round(2).to_string(index=False))
def main():
    f=pd.read_parquet(OUT/'signals.parquet');p,y=frames()
    checks(f,p,y);sectors(f,p,y);simple(f,p,y)
    # Same width tests compare the identity of information, conditional on markets.
    t=pd.read_parquet(OUT/'predictions.parquet')
    rows=[]
    for (target,h),a in t.groupby(['Target','H']):
        if (target,h) not in PRIMARY:continue
        pairs=[('B+two','B+news'),('B+BECO','B+news'),('A','Bloomberg'),('A','Citi'),('A','BECO'),('A','Selected alone')]
        if target=='RV':pairs.extend([('A','VIX only'),('VIX only','G'),('A','RV history')])
        for b,m in pairs:
            gain,lo,hi,pval=inference(a.Y,a[b],a[m],max(8,2*int(np.ceil(h/5))))[0]
            rows.append(dict(Target=target,H=h,Base=b,Model=m,N=len(a),Skill=gain,Low=lo,High=hi,P=pval,
                Spaced=skill(independent(a.set_index('Date')),b,m),Recent=skill(a[a.Date.dt.year>=2022],b,m)))
    direct=pd.DataFrame(rows);direct['Holm']=holm(direct.P);store(direct,'compact_tests')
if __name__=='__main__':main()
