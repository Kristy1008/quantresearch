function analogCalc(ks,j,method,weights,count,h,period){
 let lag=method==='Trajectory'?63:0,rows=period.filter(t=>t+h<=j&&t>=lag&&ks.every(k=>good(series(k)[t])&&good(series(k)[t-lag]))),out=[];
 if(rows.length<36||!ks.every(k=>good(series(k)[j])&&good(series(k)[j-lag])))return [];
 let dim=ks.map((k,n)=>{
 let x=series(k),a=pick(x,rows),s=sd(a),b=registry[k].Family,den=method==='Balanced'?ks.filter(v=>registry[v].Family===b).length:1;
 return {k,x,s,weight:weights[n]/den}
 }),total=sum(ar(dim,'weight'));
 if(!total||dim.some(v=>!v.s))return [];
 let ordered=rows.map(i=>{
 let parts=dim.map(({x,s,weight})=>{let delta=(x[j]-x[i])/s,prior=(x[j-lag]-x[i-lag])/s;return weight/total*(delta**2+prior**2)/2});
 return {i,Date:day(i),End:day(i+h),Distance:Math.sqrt(sum(parts)),parts}
 }).sort((a,b)=>a.Distance-b.Distance);
 for(let r of ordered){
 if(out.some(v=>Math.abs(r.i-v.i)<Math.max(h,126)))continue;
 out.push(r);if(out.length>=count)break
 }
 return out
}
let analogWeights={};
function analogPage(){
 setup('Historical macro analogs','Search earlier month ends using a common economic vector. Similarity suggests scenarios, not calibrated probabilities. Outcomes and chart paths stop at the evaluation close.',
 date('evalDate','Evaluation date',A.through)+ms('ak','Core factors',factorOpt.filter(r=>coreIds.includes(r[0])),['Growth_Balanced','LaborPulse_Balanced','Prices_Balanced','CreditSupply_Balanced','OverallBreadth63'])+
 choice('distance','Distance',['Balanced','Euclidean','Trajectory'],'Balanced')+choice('count','Episodes',[3,5,8,10,15],5)+ms('atg','Subsequent outcomes',targetOpt,['Price','EPS','PE','Relative_Tech'])+horizon()+range(),()=>{
 let ks=sel('ak'),j=dates.findLastIndex(d=>d<=val('evalDate')),h=H(),ts=sel('atg'),a=val('distance'),n=+val('count'),period=ix(months),weights=ks.map(k=>analogWeights[k]??1);
 let controls=card('Factor weights', '<div class="band">'+ks.map((k,l)=>'<label>'+k+'<input type="number" min="0" step=".25" value="'+weights[l]+'" onchange="analogWeights[\''+k+'\']=Math.max(0,+this.value||0);render()"></label>').join('')+'</div>','Balanced divides each weight by the number of selected measures in its family. Euclidean uses relative input weights. Trajectory averages squared distances today and 63 sessions earlier. Remove a factor from the selection to relax its coverage requirement.');
 if(!ks.length||!ts.length||j<0)return write(controls+call(insufficient));
 let run=met=>analogCalc(ks,j,met,weights,n,h,period),best=run(a);
 if(!best.length)return write(controls+call('Need at least 36 complete eligible observations and a valid evaluation reading for every selected input. Widen the search or remove short histories.'));
 let names=ar(best,'Date'),points=ar(best,'i'),ref=period.filter(t=>t+h<=j&&ks.every(k=>good(series(k)[t])&&(a!=='Trajectory'||t>=63&&good(series(k)[t-63])))),scales=ks.map(k=>sd(pick(series(k),ref))),center=ks.map(k=>mean(pick(series(k),ref))),dif=ks.map((k,l)=>[j,...points].map(i=>(series(k)[i]-center[l])/scales[l])),sensitivity=['Balanced','Euclidean','Trajectory'].map(method=>({Method:method,Dates:ar(run(method),'Date').join(', ')}));
 let rows=best.map(r=>({Date:r.Date,End:r.End,Distance:r.Distance,LargestDifference:ks[r.parts.indexOf(Math.max(...r.parts))],ClosestDimension:ks[r.parts.indexOf(Math.min(...r.parts))],...Object.fromEntries(ts.map(t=>[t,change(t,r.i,h)]))}));
 stampText='Historical scenarios · '+span(ref)+' · evaluated '+day(j)+' · '+a+' · '+h+' sessions';
 let xx=Array.from({length:h+1},(_,j)=>j),first=ks[0],time=Array.from({length:h+127},(_,j)=>j-126);
 write(controls+call('Eligible candidates end their '+h+'-session windows by '+day(j)+'. Candidate dates are separated by at least '+Math.max(h,126)+' sessions. Distance uses standard deviations of complete eligible prior observations. The date range limits the historical search, not the evaluation date.')+
 grid(chart('profiles','Which dimensions match?','Each cell shows deviation from the historical mean in SD. The first column is the evaluation date.',Math.max(325,ks.length*34)),chart('distanceParts','Contribution to squared distance','Larger contributions explain a weaker match. Each column sums to the squared distance.',Math.max(325,ks.length*34)))+
 chart('matches','Historical dates on the economic timeline · '+first,'The markers identify the chosen prior month ends. The search uses all selected factors.')+
 card('Historical records and realized outcomes',table(rows),'Price, EPS and P/E in percent, sector excess and carry-adjusted EPS in pp, VIX in points and PEpoints in multiples.')+
 card('Sensitivity to metric choice',table(sensitivity))+
 ks.map((k,l)=>chart('trajectory'+l,'Before and after · '+k,'Trading sessions from comparison close. The evaluation path ends at zero. Other histories stop at the evaluation date.',275)).join('')+
 ts.map((t,l)=>grid(chart('paths'+l,targetName(t)+' · event paths','Cumulative changes from the matched close. Every episode is shown.'),chart('outHist'+l,'Endpoint distribution · '+targetName(t),'Historical outcomes at '+h+' sessions, one per matched date. Missing endpoints stay unavailable.'))).join(''));
 heat('profiles',['Evaluation',...names],ks,dif,3);heat('distanceParts',names,ks,ks.map((_,l)=>best.map(v=>v.parts[l])),Math.max(.01,...best.flatMap(r=>r.parts)));
 let histI=months.filter(i=>i<=j);plot('matches',[trace(histI,pick(series(first),histI),first),{...scatter(names,pick(series(first),points),names,terra),name:'Analogs',marker:{color:terra,size:11}}],axis('Month end',fUnit(first)));
 ks.forEach((k,l)=>plot('trajectory'+l,[j,...points].map((p,n)=>line(time,time.map(v=>p+v<=j?series(k)[p+v]:null),n?names[n-1]:'Evaluation',n?colors[n%colors.length]:navy,n?1.5:3)),axis('Sessions from comparison',fUnit(k))));
 ts.forEach((t,l)=>{plot('paths'+l,points.map((p,n)=>line(xx,xx.map(h=>change(t,p,h)),names[n],colors[(n+1)%colors.length])),axis('Sessions since analog',unit(t)));plot('outHist'+l,[{type:'box',name:targetName(t),boxpoints:'all',text:names,y:ar(rows,t)}],axis('Episodes',unit(t)))})
 })
}
