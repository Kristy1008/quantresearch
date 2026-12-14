"""Historical replay of prespecified cash switches with explicit close-to-close execution."""
from base import *
def positions(signal):
    idx=signal.index
    decisions=signal.reindex(dates(idx))
    decisions=decisions.loc[decisions.first_valid_index():]
    events=(decisions>0).astype(float)
    return events.reindex(idx,method='ffill').shift(1)

def simulate(r,w,cost):
    previous=w.shift().fillna(0)
    turnover=(w-previous).abs()
    gross=previous*r
    net=(1+gross)*(1-turnover*cost/10000)-1
    return pd.DataFrame(dict(Market=r,Exposure=w,Turnover=turnover,Gross=gross,Net=net,
                           Wealth=100*(1+net).cumprod(),Benchmark=100*(1+r).cumprod()))

def metrics(a):
    years=len(a)/252
    def growth(k):return 100*((a[k].iloc[-1]/100)**(1/years)-1)
    def drawdown(k):return 100*(a[k]/a[k].cummax().clip(lower=100)-1).min()
    ann=a.Net.std()*np.sqrt(252)
    return dict(First=a.index.min(),Last=a.index.max(),Sessions=len(a),CAGR=growth('Wealth'),MarketCAGR=growth('Benchmark'),
       Volatility=100*ann,Sharpe=a.Net.mean()*252/ann if ann else np.nan,MaxDD=drawdown('Wealth'),MarketDD=drawdown('Benchmark'),
       Exposure=100*a.Exposure.mean(),Turnover=a.Turnover.sum()/years,Trades=int(a.Turnover.sum()),EndWealth=a.Wealth.iloc[-1])
def main():
    f=frame('exploratory_factors_daily');levels=frame('target_levels')
    signals=[k for k in C['signals'] if k in f]
    exposures=pd.DataFrame({k:positions((f[k]-50 if 'Breadth' in k else -f[k] if k.startswith('Inflation') else f[k])) for k in signals})
    save(exposures,'backtest_exposures')
    rows=[];paths=[]
    for bench in ['Total','Price']:
        r=levels[bench].pct_change(fill_method=None)
        for k in signals:
            w=exposures[k].dropna()
            if w.empty:continue
            y=r.reindex(w.index)
            if y.isna().any():continue
            y.iloc[0]=0.  # Both portfolios start at the execution close.
            for cost in C['costs_bps']:
                a=simulate(y,w,cost)
                rows.append(dict(Factor=k,Benchmark=bench,CostBps=cost,**metrics(a)))
                if cost==5:
                    a['Factor']=k;a['Index']=bench;a.index.name='Date';paths.append(a.reset_index())
    write(pd.DataFrame(rows),'backtest_summary')
    save(pd.concat(paths,ignore_index=True),'backtest_daily')
    print('Replay',len(rows),'cost and benchmark combinations')
if __name__=='__main__':main()
