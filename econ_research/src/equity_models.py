"""Annual vintage fits using only completed monthly labels. No terminal dependencies."""
from base import *

def predict(x,y,origins,end,window,min_n=36):
    """OLS with a training intercept. Fix the sample supplied by the larger model."""
    out=np.full(len(origins),np.nan)
    rows=x.reindex(origins)
    for year in origins.year.unique():
        cutoff=pd.Timestamp(year,1,1)
        train=(end<cutoff)&y.notna()&x.notna().all(axis=1)
        if window=='FiveYear':
            train&=x.index>=cutoff-pd.DateOffset(years=5)
        fit=x[train]
        if len(fit)<min_n:continue
        center=fit.mean();scale=fit.std(ddof=0).replace(0,1)
        def matrix(a):return np.column_stack([np.ones(len(a)),(a-center)/scale])
        b=np.linalg.lstsq(matrix(fit),y[train],rcond=1e-9)[0]
        where=origins.year==year
        out[where]=matrix(rows.loc[where])@b
    return out

def main():
    levels=frame('target_levels')
    market=p1('market')
    f=frame('core_factors_daily')
    idx=f.index; m=dates(idx);w=dates(idx,'W-FRI')
    origins=m.union(w); days=pd.Series(idx,index=idx)
    base=pd.DataFrame(dict(PE=levels.PE,EPS3=levels.EPS.pct_change(63,fill_method=None)*100,
                           Price3=levels.Price.pct_change(63,fill_method=None)*100),index=idx)
    macro=f[['Growth_Balanced','Prices_Balanced','LaborPulse_Balanced']]
    def fit(x,y,end,window):
        # Forecast in one pass for month ends and week ends, fit only on month ends.
        incoming=x.reindex(origins).copy()
        return predict(incoming,y.reindex(m).reindex(origins),origins,end.reindex(m).reindex(origins),window)
    levels_out=[];errors=[];paths=[]
    for window in ['Expanding','FiveYear']:
        for k in ['PE','EPS']:
            x=market[['Y10','IG','VIX']].copy()
            if k=='EPS':
                x['Trend']=(idx-idx[0]).days/365.25
            else:x['EPS3']=base.EPS3
            extended=x.join(macro)
            y=levels[k].where(extended.notna().all(axis=1))
            for label,rhs in [('Baseline',x),('Macro',extended)]:
                fitted=fit(rhs,y,days,window)
                a=pd.DataFrame(dict(Date=origins,Window=window,Target=k,Actual=y.reindex(origins).values,
                                    Model=label,Mode='Replay',Implied=fitted))
                a['Gap']=a.Actual-a.Implied
                levels_out.append(a[a.Date.isin(w)].dropna())
        for h in H:
            for k in ['EPS','PE','Price']:
                extended=base.join(macro)
                y=target(k,h).where(extended.notna().all(axis=1))
                end=days.shift(-h)
                a=pd.DataFrame(dict(Date=origins,End=end.reindex(origins).values,Target=k,H=h,
                    Window=window,Start=levels[k].reindex(origins).values,Actual=y.reindex(origins).values,
                    Base=fit(base,y,end,window),Macro=fit(extended,y,end,window)))
                a=a.dropna(subset=['Base','Macro','Start'])
                b=a[a.Date.isin(m)].dropna()
                paths.append(b)
                if h in [21,63,126] and window=='Expanding':
                    errors.append(a[a.Date.isin(w)].rename(columns={'Base':'Baseline','Macro':'Enhanced'}))
    week=pd.concat(errors,ignore_index=True)
    columns=['Date','H']
    pieces=week.pivot(index=columns,columns='Target',values=['Enhanced','Baseline'])
    for col,model in [('Combined','Enhanced'),('CombinedBase','Baseline')]:
        v=pieces[model].reindex(columns=['EPS','PE'])
        p=100*((1+v.EPS/100)*(1+v.PE/100)-1)
        week[col]=p.reindex(pd.MultiIndex.from_frame(week[columns])).values
        week.loc[week.Target!='Price',col]=np.nan
    save(week,'weekly_outlook')
    save(pd.concat(paths,ignore_index=True),'monthly_outlook')
    save(pd.concat(levels_out,ignore_index=True),'implied_levels')
    print('Independent valuation replay and settled monthly forecasts',sum(map(len,paths)))
if __name__=='__main__':main()
