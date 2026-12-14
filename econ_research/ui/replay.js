const btSignals=uniq(ar(D.simulations,'Factor')),btTargets=[['EPS','NTM EPS'],['PE','NTM P/E'],['Price','SPX price']];
function replayPath(k,bench,i,cost){
 let pos=series('Pos|'+k),lvl=series(bench),base=100,wealth=100,hi=100,peak=100,prev=0,changes=0,log=[];
 for(let [n,j] of i.entries()){
 let r=n?lvl[j]/lvl[j-1]-1:0,p=k?pos[j]:1,d=Math.abs(p-prev),net=(1+r*prev)*(1-d*cost/10000)-1;
 changes+=d;wealth*=1+net;base*=1+r;peak=Math.max(peak,wealth);hi=Math.max(hi,base);
 log.push({Date:day(j),Factor:k||'Buy & hold',Exposure:p,Previous:prev,Turnover:d,CostBp:d*cost,NetPct:100*net,MarketPct:100*r,Wealth:wealth,Market:base,Drawdown:100*(wealth/peak-1),MarketDD:100*(base/hi-1)});prev=p
 }
 let ret=ar(log,'NetPct'),vol=sd(ret)*Math.sqrt(252),cagr=100*((wealth/100)**(252/log.length)-1);
 return {log,result:{Signal:k||'Buy & hold',CAGR:cagr,Volatility:vol,Sharpe:vol?mean(ret)*252/vol:null,MaxDD:Math.min(...ar(log,'Drawdown')),Exposure:100*mean(ar(log,'Exposure')),Turnover:changes*252/log.length,Trades:changes,Final:wealth}}
}
function backtests(){
 setup('Backtest results','Inspect the signal, execution date, costs and benchmark. Trading simulations and walk-forward forecast errors answer different questions.',ms('bts','Monthly decision rules',btSignals,['GrowthPulse_Balanced','Growth_Balanced'])+choice('bench','Index',[['Total','SPX total return'],['Price','SPX price only']],'Total')+choice('cost','One-way cost · bp',A.cfg.costs_bps,5)+range()+choice('btT','Forecast target',btTargets,'EPS')+choice('btH','Forecast sessions',A.hs,126)+choice('btWindow','Forecast fitting window',uniq(ar([...D.monthly,...D.history],'Window')),'Expanding')+choice('btModel','Forecast model',['Macro',...(D.history.length?['Core','Screen','Clipped']:[])],'Macro'),()=>{
 let pred=sub===2;
 for(let k of ['btT','btH','btWindow','btModel'])$(k).parentElement.hidden=!pred;
 for(let k of ['cost','bench'])$(k).parentElement.hidden=pred;
 $('pick_bts').hidden=pred;
 if(pred)return predictionReplay();
 let ks=sel('bts'),b=val('bench'),cost=+val('cost'),i=ix().filter(j=>ks.every(k=>good(series('Pos|'+k)[j])));
 if(!ks.length||i.length<3)return write(call(insufficient));
 if(i.some(j=>!good(series(b)[j])))return write(call('The benchmark has a missing close. Tighten the date range.'));
 let test=ks.map(k=>replayPath(k,b,i,cost)),base=replayPath('',b,i,0),data=[...test,base],s=test[0].result,m=base.result,tableData=ar(data,'result');
 stampText='Historical trading simulation · '+span(i)+' · '+i.length+' closes · '+(b==='Total'?'SPTR including dividends':'SPX excluding dividends')+' · '+cost+' bp per switch';
 let top=metrics([['First rule · CAGR',pc(s.CAGR),s.Signal],['Buy & hold · CAGR',pc(m.CAGR),'Same start and end'],['Max drawdown',pc(s.MaxDD),'Benchmark '+pc(m.MaxDD)],['Switches',s.Trades,pc(s.Exposure)+' time invested']])+call('At completed month ends invest when the signal is above zero. Inflation momentum uses below zero and breadth uses above 50%. Missing signals after inception go to cash. Rebalance at the next close. The old position earns that day’s return, then the trade pays the stated cost. Cash earns zero. All rules start together with an entry charge if invested. Buy and hold has zero cost. No leverage, tax, borrowing or fund tracking error.');
 let panel=card('Net performance · matched execution dates',table(tableData),'CAGR, annual volatility, maximum drawdown and exposure in %. Sharpe uses zero cash yield and 252 sessions. Turnover is one-way units per year. No parameter search or untouched test period.');
 if(!sub){
 write(top+chart('navs','How did 100 invested at the initial close grow?','Wealth includes transaction costs. The benchmark is always invested in the selected index.',385)+panel+
 grid(chart('draw','Decline from each running high','Drawdown in percent. More negative is worse.'),chart('exp','When was risk switched on?','Position just after each close. 1 holds the index and 0 holds cash.'))+
 chart('annual','Calendar-year performance','Compounded net returns by year in %. First and last years may be partial.')+
 detail('All daily positions, costs and net returns',button('Download CSV','tradeCSV()'))+link(8,'Examine forward outcomes'));
 let labels=ar(tableData,'Signal'),names=labels.map(k=>k==='Buy & hold'?'Buy & hold · '+b:k);
 for(let [id,col,u] of [['navs','Wealth','Wealth · start 100'],['draw','Drawdown','Drawdown %'],['exp','Exposure','Index allocation']])
 plot(id,data.map(({log},j)=>line(i.map(day),ar(log,col),names[j],j===test.length?'#9c7130':colors[j],j===test.length?2.5:1.6)),{...axis('Trading close',u),hovermode:'x unified'});
 plot('annual',data.map(({log},j)=>{let byY=grouped(log.map(v=>({...v,Y:v.Date.slice(0,4)})),'Y');return bar(Object.keys(byY),Object.values(byY).map(q=>100*(q.reduce((v,r)=>v*(1+r.NetPct/100),1)-1)),names[j],j===test.length?amber:colors[j])}),axis('Calendar year','Net %'));
 window.tradeCSV=()=>download([Object.keys(data[0].log[0]),...data.flatMap(a=>a.log.map(Object.values))],'daily_replay')
 }else{
 let costs=ks.flatMap(k=>A.cfg.costs_bps.map(c=>({BasisPoints:c,...replayPath(k,b,i,c).result})));
 let trades=test.flatMap(q=>q.log.filter(v=>v.Turnover).map(v=>{let j=idx.get(v.Date),d=months.filter(l=>l<j).at(-1);return {SignalDate:day(d),Value:series(v.Factor)[d],Execution:v.Date,Opening:v.Date===day(i[0]),...v}}));
 write(top+panel+chart('costs','How much does turnover cost?','CAGR at each fixed one-way cost. Each run uses the same decisions and market series.')+card('Execution ledger',table(trades),'Opening flags initialization at a user-selected start date. After that, only changes in the monthly position create trades.')+csvBlock('Fixed cost scenarios',costs));
 plot('costs',ks.map((k,j)=>line(A.cfg.costs_bps,ar(costs.filter(v=>v.Signal===k),'CAGR'),k,colors[j],2,{mode:'lines+markers'})),axis('One-way bp','Net CAGR %'))
 }
 },['Wealth & risk','Trades & cost sensitivity','Out-of-sample forecasts'])
}
function predictionReplay(){
 let t=val('btT'),h=+val('btH'),w=val('btWindow'),k=val('btModel'),fresh=k==='Macro',r=(fresh?D.monthly:D.history).filter(v=>v.Target===t&&v.H===h&&v.Window===w&&inside(v.Date)&&[v.Actual,v.Base,v[k]].every(good)).sort((a,b)=>a.Date.localeCompare(b.Date));
 if(!r.length)return write(call(insufficient));
 let mse=k=>mean(r.map(v=>(v[k]-v.Actual)**2)),dates=ar(r,'Date'),sumGain=0,spaced=disjoint(r.map(v=>({i:idx.get(v.Date)})),h),b=D.benchmarks.filter(v=>v.Target===t&&v.H===h&&v.Window===w&&v.Model===k);
 stampText='Historical monthly forecasts · '+dates[0]+' – '+dates.at(-1)+' · '+w+' · '+targetName(t)+' · '+h+' sessions';
 write(metrics([['MSE skill',pc(100*(1-mse(k)/mse('Base'))),'Relative to Base'],['Model RMSE',fmt(Math.sqrt(mse(k)))+' pp',k],['Baseline RMSE',fmt(Math.sqrt(mse('Base')))+' pp','Comparator'],['Origins / disjoint',r.length+' / '+spaced.length,'Settled outcomes']])+
 call(fresh?'Annual expanding or trailing five-year OLS. Baseline uses P/E and the last 63 sessions of EPS and price growth. Macro adds growth, inflation and labor momentum. The same fully observed month ends train both models. Only outcomes settled before January enter the fit. Positive skill means lower squared error.': 'Frozen prior study, original factor definitions. Annual fits use outcomes settled before January. Core adds payroll and CPI growth. Screen uses training-only residual selection. Positive skill means lower squared error. The sample was already explored.')+
 chart('errorMap','Where did the model reduce forecast error?','Click a cell for its forecast path. Values are percentage reductions in mean squared error against the matched baseline. Red means higher error. Columns are sessions. Counts can differ across horizons.',256)+
 chart('outcomes','Realized forward changes versus historical forecasts','Horizontal axis is the forecast origin. The realized value was unavailable then. Points are ordinary percentage changes.',380)+chart('sumLoss','When did the macro model add value?','Running sum of baseline squared error less model squared error in pp². Overlapping labels are dependent.')+
 (fresh?'':card('Original inference · unfiltered history',table(b),'Max uses its entire available history. Common uses identical dates across all fitting windows. Block intervals and family adjustments belong to the original study.'))+csvBlock('Forecast and realization records',r)+link(5,'Test an individual economic factor'));
 let matrix=btTargets.map(([id])=>A.hs.map(horizon=>{
 let sample=(fresh?D.monthly:D.history).filter(v=>v.Target===id&&v.H===horizon&&v.Window===w&&inside(v.Date)&&[v.Actual,v.Base,v[k]].every(good));
 let loss=name=>sum(sample.map(v=>(v[name]-v.Actual)**2)),baseLoss=loss('Base');
 return baseLoss>0?100*(1-loss(k)/baseLoss):null
 }));
 heat('errorMap',A.hs.map(String),btTargets.map(a=>a[1]),matrix,Math.max(1,...valid(matrix.flat()).map(Math.abs)),matrix.map(row=>row.map(v=>good(v)?pc(v):'—')));
 $('errorMap').on('plotly_click',ev=>{let point=ev.points[0],item=btTargets.find(a=>a[1]===point.y);if(!item||!good(point.z))return;$('btT').value=item[0];$('btH').value=String(point.x);render()});
 plot('outcomes',['Actual','Base',k].map((s,j)=>line(dates,ar(r,s),s,[navy,amber,jade][j])),axis('Forecast origin',targetName(t)+' %'));
 plot('sumLoss',[line(dates,r.map(v=>sumGain+=(v.Base-v.Actual)**2-(v[k]-v.Actual)**2),'Cumulative loss reduction')],axis('Forecast origin','pp²'))
}
function archivePage(){
 setup('Earnings and valuation','The independent models use prior observations. Figure 23 is an external benchmark. Its coefficients are never used in estimation.',choice('eqSource','Research series',['Current',...(D.weekly.length&&D.valuations.length?['Phase IV archive']:[])],'Current')+choice('legacyTarget','Application',btTargets,'PE')+choice('lw','Valuation window',['Expanding','FiveYear'],'Expanding')+choice('lh','Forecast sessions',[21,63,126],63)+range(),()=>{
 let fresh=val('eqSource')==='Current',t=val('legacyTarget'),h=+val('lh'),u=t==='EPS'?'$':t==='PE'?'×':'index points';
 $('eqSource').parentElement.hidden=sub===2;$('lw').parentElement.hidden=sub!==0;$('lh').parentElement.hidden=sub===0;$('legacyTarget').parentElement.hidden=sub===2;
 if(sub===0){
 let target=t==='Price'?'PE':t,units=target==='PE'?'×':'USD',a=(fresh?D.implied:D.valuations).filter(r=>r.Target===target&&r.Window===val('lw')&&inside(r.Date)),group=grouped(a.map(r=>({...r,key:r.Mode+' · '+r.Model})),'key');
 if(!a.length)return write(call(insufficient));
 let x=Object.values(group)[0];
 stampText=val('eqSource')+' weekly estimates · '+ar(a,'Date').sort()[0]+' – '+ar(a,'Date').sort().at(-1)+' · '+val('lw');
 write(call(fresh?'Annual replay with prior month ends only. Both levels use Treasury yields, investment-grade spreads and VIX. P/E adds EPS momentum. EPS adds a linear time trend. Macro adds growth, inflation and labor momentum. SPX displays its P/E component. The gap is actual less implied. Trending levels can make fits look stronger.': 'Select P/E or EPS for the level experiments. SPX uses its P/E component in this view. Fitted uses retrospective estimates. Replay applies earlier fits. The residual is actual minus model.')+
 chart('valuation','Observed and implied '+tr(target),'Inspect the difference between a baseline and the macro specification. Click legend entries to isolate models.',435)+chart('resid','Residual by model','Positive values put the actual level above the fitted value.',345)+csvBlock('Historical valuation ledger',a));
 for(let [id,col] of [['valuation','Implied'],['resid','Gap']])plot(id,[...(col==='Implied'?[line(ar(x,'Date'),ar(x,'Actual'),'Actual',navy,3)]:[]),...Object.entries(group).map(([k,q],j)=>line(ar(q,'Date'),ar(q,col),k,colors[j%colors.length],1.45))],axis('Origin',units))
 }else if(sub===1){
 let a=(fresh?D.outlook:D.weekly).filter(v=>v.Target===t&&v.H===h&&inside(v.Date));if(!a.length)return write(call(insufficient));
 let names=['Actual','Baseline','Enhanced',...(t==='Price'?['CombinedBase','Combined']:[])];
 stampText=val('eqSource')+' forecast origins · '+a[0].Date+' – '+a.at(-1).Date+' · '+h+' sessions';
 write((fresh?call('Expanding annual fits use only settled month-end changes. Baseline includes P/E, price momentum and EPS momentum. Enhanced adds growth, inflation and labor momentum. The two component forecasts compound EPS and P/E changes.'): '')+chart('levelF','Subsequent '+tr(t)+' in original units','Start × (1 + forecast / 100). Combined forecasts join the EPS and multiple outlooks. Unresolved outcomes stay blank.',365)+chart('changeF','Forward changes from the same origins','Baseline and Enhanced are direct models. CombinedBase and Combined are component models where available.')+csvBlock('Forecast records',a)+link(13,'Longer horizons and historical errors'));
 for(let id of ['levelF','changeF'])plot(id,names.map((k,j)=>line(ar(a,'Date'),a.map(v=>good(v[k])?id==='levelF'?v.Start*(1+v[k]/100):v[k]:null),k,colors[j])),axis('Forecast origin',id==='levelF'?u:'%'))
 }else{
 let i=ix(months).filter(j=>good(series('EPS')[j]));note(i,'Month-end origins · '+h+' sessions');
 write(chart('term','Earnings term structure','First and second generic fiscal-year estimates against blended next-year earnings.')+chart('carry','How much can mechanical roll explain?',equityNotes));
 overlay('term',i,['1GY','2GY','1BF'],draw(['Year1','Year2','EPS'],i),'USD');
 overlay('carry',i,['EPS change','Carry proxy','Net change'],[i.map(j=>change('EPS',j,h)),i.map(j=>{let a=series('Year1')[j],b=series('Year2')[j];return a&&b?100*((b/a)**(h/252)-1):null}),i.map(j=>change('NetEPS',j,h))],'% / pp')
 }
 },['Implied levels','Weekly forecasts','Term structure & carry'])
}
