function breadthPage(){
 let families=uniq(ar(D.votes,'Group'));
 setup('Participation in the economic cycle','One vote per indicator. Improvement is a strictly positive change in the signed economic feature over the chosen sessions. Unchanged readings remain in the denominator. Inflation means rising price pressure.',ms('blocks','Categories',families,['Overall','Growth','Labor'])+ms('lags','Lookback sessions',numOpt([21,63,126]),['63'])+targetPick()+horizon()+range(),()=>{
 let ks=sel('blocks').flatMap(k=>sel('lags').map(n=>k+'Breadth'+n)).filter(k=>A.f[k]),i=ix(months),t=val('target'),h=H();
 if(!ks.length||!i.length)return write(call(insufficient));
 note(i,'Completed month ends · votes use session changes · outcomes at origin');
 let first=ks[0],group=first.split('Breadth')[0],agg=({Overall:'Growth',Labor:'LaborStrength',Inflation:'Prices',Credit:'CreditSupply'})[group]||group;
 let peers=[agg+'_EW',agg+'_Balanced',agg+'_PC1'],names=[first,...peers],y=i.map(j=>change(t,j,h)),observations=ks.map(k=>pick(series(k),i));
 let support=names.map(k=>{let x=pick(series(k),i);return {Signal:k,Observations:valid(x).length,CorrelationToBreadth:corr(x,observations[0]),OutcomeR:corr(x,y),MonthlyReversals:turns(x).filter(v=>v).length}});
 let latest=i.slice(-18);
 write(call('The overall measure covers activity, labor, spending and housing. Stale endpoints do not vote. Each basket needs half its configured inputs and at least two. The first selection anchors the counts and method comparison.')+
 chart('breadth','How widespread is the movement?','Share of eligible indicators rising in the designated direction. A reading above 50% implies a majority.')+
 grid(chart('votes','What changed the share? · '+first,'Counts sum to eligible indicators. A smaller denominator can move breadth even without a fresh positive signal.'),chart('bturn','Turning dates',turnText))+
 chart('bheat','Participation over the latest 18 selected months','Percent of eligible indicators. Inflation counts rising pressure rather than improving activity.',Math.max(260,40*ks.length+100))+
 chart('bcomp',first+' and the aggregate · '+targetName(t)+' at '+h+' sessions','Top panel uses display-only z-scores. The lower panel is the subsequent realized change at each origin. Last outcomes are missing.',485)+card('Breadth versus aggregate measures',table(support),'Raw Pearson correlations and reversal counts over available pairs. Counts are sensitive to changes in coverage.')+csvBlock('Voting rules',D.votes.filter(v=>ks.includes(v.Factor)))+button('Compare outcomes',"gotoSelection(8,'signals',"+em(JSON.stringify(ks))+")"));
 overlay('breadth',i,ks,observations,'Rising share %');turnplot('bturn',i,ks,observations);
 plot('votes',['Up','Flat','Down'].map((p,j)=>bar(i.map(day),pick(series(first+'|'+p),i),p,[jade,'#a6b7be',terra][j])),{barmode:'stack',...axis('Month end','Indicators')});
 heat('bheat',latest.map(j=>day(j).slice(0,7)),ks,draw(ks,latest),50,null,50);
 stacked('bcomp',[['Display SD',names.map(k=>trace(i,norm(pick(series(k),i)),k))],[unit(t),[trace(i,y,targetName(t))]]])
 })
}
function divergencePage(){
 let opts=uniq(ar(D.pairsD,'Pair'));
 setup('Where do economic signals disagree?','Each January, standardize both balanced scores on up to 120 earlier complete months with at least 36 shared observations. Gap subtracts the second z-score. Residual subtracts the fitted exposure to the second z-score.',ms('div','Comparisons',opts,['GrowthLabor','GrowthInflation'])+ms('forms','Definition',['Gap','Residual'],['Gap'])+targetPick()+horizon()+choice('rollD','Rolling months',[24,36,60,120],60)+range(),()=>{
 let ps=sel('div'),ks=ps.flatMap(p=>sel('forms').map(k=>p+k)),i=ix(months),h=H(),t=val('target');
 if(!ks.length||!i.length)return write(call(insufficient));
 let a=ks[0],f=ps[0],b=D.pairsD.filter(v=>v.Pair===f),desc=b.at(-1),x=draw(ks,i),y=i.map(j=>change(t,j,h)),q=quant(valid(x[0]),.9),p=quant(valid(x[0]),.1),parts=[f+'Left',f+'Right'],vals=draw(parts,i);
 let tails=i.map((j,n)=>({Date:day(j),Gap:x[0][n],Outcome:y[n],Bucket:x[0][n]<=p?'Low':x[0][n]>=q?'High':'Middle'})).filter(v=>good(v.Gap));
 note(i,'Month ends · first pair anchors bands and tails · '+targetName(t)+' · '+h+' sessions');
 write(chart('gap','Standardized disagreement','Dotted lines are the selected-sample 10th and 90th percentiles for '+a+'. A positive value means the first measure is relatively higher.')+
 grid(chart('sides',desc.Left+' versus '+desc.Right,'Both scores use the shared training scale. Positive inflation represents price pressure.'),chart('disp','Joint distribution','Each point represents one selected month end. Both axes use prior standard deviations.'))+
 grid(chart('divdist','Distribution of gaps','Sample shares by prior SD. Compare tails across definitions.'),chart('tails','Subsequent outcomes by divergence','Full-sample percentile groups for '+a+'. Outcome distributions are descriptive and can overlap.'))+
 chart('droll','Does the relationship persist?','Pearson r over '+val('rollD')+' complete month-end observations versus subsequent outcomes.')+card('Persistence and regime changes · full archive',table(D.diag.filter(v=>ks.includes(v.Factor))),'Lag1 measures persistence. Next3ChangeR compares each reading with its next three-month change. Transition columns show next-month State quadrant changes inside and outside the top absolute decile.')+csvBlock('Extreme observations · first series',tails.filter(v=>v.Bucket!=='Middle'))+csvBlock('Annual parameters',D.pairsD.filter(v=>ps.includes(v.Pair))));
 plot('gap',[...ks.map((k,j)=>trace(i,x[j],k)),...[p,q].map((v,j)=>line(i.map(day),i.map(()=>v),j?'90%':'10%',amber,1,{line:{color:amber,dash:'dot',width:1}}))],axis('Month end','Prior SD'));
 overlay('sides',i,[desc.Left,desc.Right],vals,'Prior SD');plot('disp',[scatter(...vals,i.map(day))],axis(desc.Left,desc.Right));hist('divdist',ks,x,'Prior SD');
 plot('tails',['Low','Middle','High'].map((b,j)=>({type:'box',name:b,y:valid(ar(tails.filter(v=>v.Bucket===b),'Outcome')),marker:{color:colors[j]}})),axis('Decile band',unit(t)));
 overlay('droll',i,ks,x.map(v=>rolling(v,y,+val('rollD'))),'Pearson r')
 })
}
function attributionPage(){
 setup('What moved the factor?','Select a historical close and look back one or five sessions. Every change uses the original applicable weights.',choice('move','Factor',keys.map(k=>[k,k]),'LaborStrength_Balanced')+date('asof','Through',A.through)+choice('span','Trading sessions',[1,5],5),()=>{
 let k=val('move'),n=+val('span'),j=dates.findLastIndex(v=>v<=val('asof')),prev=j-n,x=series(k),i=all.slice(prev+1,j+1);
 if(prev<0||!good(x[prev])||i.some(l=>!good(x[l])))return write(call(insufficient));
 let w=l=>wmap[k]?.[year(l)]||[],old=w(prev),now=w(j),names=uniq(ar([...old,...now],'Feature')),d=names.map(s=>{
 let a=old.find(r=>r.Feature===s),b=now.find(r=>r.Feature===s),initial=a?piece(a,prev):0,final=b?piece(b,j):0;
 return {Feature:s,Start:initial,End:final,Change:final-initial,OldWeight:a?.Weight,NewWeight:b?.Weight}
 }).sort((a,b)=>Math.abs(b.Change)-Math.abs(a.Change));
 let causes=['Refit','Revision','News','Expiry'],sums=causes.map(v=>sum(pick(series(k+'|'+v),i))),t=all.slice(Math.max(0,j-251),j+1);
 let sids=uniq(names.map(s=>X[s].Series)),rows=D.logs.filter(v=>sids.includes(v.Series)&&v.Effective>day(prev)&&v.Effective<=day(j));
 let reprice=0;
 for(let l of i)if(year(l)!==year(l-1)){
 let before=w(l-1),after=w(l);reprice+=sum(after.map(r=>{let prior=before.find(v=>v.Feature===r.Feature);return piece(prior?{...prior,Weight:r.Weight}:r,l-1)}))-x[l-1]
 }
 let news=D.events.filter(v=>sids.includes('Evt'+v.Series)&&v.Eligible&&v.Effective>day(prev)&&v.Effective<=day(j));
 note([prev,j],k+' · score units');
 write(metrics([['Before',fmt(x[prev],4),day(prev)],['After',fmt(x[j],4),day(j)],['Net change',fmt(x[j]-x[prev],4),n+' sessions'],['Bridge residual',fmt(x[j]-x[prev]-sum(sums),8),'After all four sources']])+
 grid(chart('bridge','From prior score to current score','Refit reprices yesterday, then old-period edits, observed updates and expiry. News includes rolling windows and vendor changes.'),chart('drivers','Which components moved most?','Change in each contribution including parameter effects. Components sum to the total change.'))+
 call('Refit on prior scales including membership '+fmt(reprice,5)+' · remaining scale and center effect '+fmt(sums[0]-reprice,5)+'. New members use their first fitted scale. Nonlinear changes depend on bridge order. The archive cannot separate proprietary index decay from incoming news.')+
 chart('changeLine','Information days over the last 252 closes','Factor change in score units by source, ending on the selected date.')+card('Contribution ledger',table(d))+card('Releases and old-period changes',table(rows))+csvBlock('Survey releases',news));
 plot('bridge',[{type:'waterfall',x:['Before',...causes,'After'],measure:['absolute',...causes.map(()=>'relative'),'total'],y:[x[prev],...sums,0],decreasing:{marker:{color:terra}},increasing:{marker:{color:jade}},totals:{marker:{color:navy}}}],axis('Change source','Score'));
 plot('drivers',[bar(ar(d,'Feature'),ar(d,'Change'))],axis('Input','Δ contribution'));overlay('changeLine',t,causes,causes.map(c=>pick(series(k+'|'+c),t)),'Δ score')
 })
}
