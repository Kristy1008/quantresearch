const regimeGuide={
 State:'Balanced Growth and Prices against zero. Above means higher than the prior economic reference.',
 Momentum:'GrowthPulse and InflationPulse against zero. The second axis compares three-month annualized inflation with year-over-year inflation.',
 Confirmed:'State with a ±0.20 score band around each threshold. Inside the band retain the prior axis. Two consecutive identical candidate quadrants confirm a switch.',
 Payroll:'Three-month payroll growth against zero and three-month CPI growth against 100 × (1.025^0.25 − 1). Units are ordinary percentages.',
 News:'Published Bloomberg growth and inflation surprise scores against zero, lagged one calendar day. Positive means above expectations.'
};
const stateLabels=m=>m==='News'?['Below / cooler','Below / hotter','Above / cooler','Above / hotter']:m==='Momentum'?['Slowing / easing','Slowing / heating','Improving / easing','Improving / heating']:labels;
function sectorReturn(k,i,h,type){
 let a=change('P_'+k,i,h),b=change('Price',i,h);if(!good(a)||!good(b))return null;
 if(type==='Absolute')return a;
 if(type==='Wealth')return 100*((1+a/100)/(1+b/100)-1);
 if(type==='Detrended'){
 let old=change('Relative_'+k,i-756,756);return good(old)?a-b-old*h/756:null
 }
 if(type==='Beta'){
 let u=[],v=[];
 for(let j=Math.max(1,i-251);j<=i;j++){let p=change('P_'+k,j-1,1),q=change('Price',j-1,1);if(good(p)&&good(q)){u.push(p);v.push(q)}}
 if(v.length<180)return null;return a-b*corr(u,v)*sd(u)/sd(v)
 }
 return a-b
}
function sectorPage(){
 setup('Macro regimes and sector returns','Monthly classifications use information available at the origin. Click a performance cell to inspect the episodes behind it. All sector and SPX comparisons use price indexes without dividends.',
 choice('regMethod','Regime definition',Object.keys(regimeGuide),'State')+ms('quadrants','Quadrants',numOpt([0,1,2,3]),['0','1','2','3'])+ms('ss','Sectors',sectorsList,sectorsList)+ms('sh','Sessions',hOpt,['126'])+
 choice('outType','Sector outcome',[['Excess','Sector minus SPX · pp'],['Absolute','Sector price %'],['Wealth','Relative wealth %'],['Beta','Trailing beta adjusted · pp'],['Detrended','Prior drift adjusted · pp']],'Excess')+
 choice('basis','Sample rule',[['All','All identified months'],['Entry','Entry to t+h'],['During','Entry to next switch']],'All')+
 ms('sx','Continuous signals',factorOpt,['Growth_Balanced','GrowthPulse_Balanced','LaborPulse_Balanced','Prices_Balanced','OverallBreadth63','GrowthLaborGap'])+
 choice('timeDir','Timing',['Forward','Concurrent'],'Forward')+choice('focusSec','Detail sector',sectorsList,'Tech')+choice('cr','Crisis windows',['Include','Exclude'],'Include')+range(),()=>{
 let m=val('regMethod'),selq=sel('quadrants').map(Number),sc=sel('ss'),hs=sel('sh').map(Number),names=stateLabels(m),type=val('outType'),u=['Wealth','Absolute'].includes(type)?'%':'pp',rule=val('basis'),allR=D.states.filter(r=>r.Method===m),selected=allR.filter(r=>inside(r.Date)&&selq.includes(r.Code)),focus=sc.includes(val('focusSec'))?val('focusSec'):sc[0];
 if(!selected.length||!sc.length||!hs.length)return write(call(insufficient));
 let codes=selq.map(q=>q+' · '+names[q]),last=selected.at(-1),i=selected.map(v=>idx.get(v.Date));
 let intro=call(regimeGuide[m]+' Month-end readings at or above a cut count as high, unless confirmation is required. '+names.map((v,j)=>j+' = '+v).join(' · ')+'<p><b>'+last.Date+'</b> · '+last.GInput+' '+fmt(last.Growth,3)+' vs '+fmt(last.Gcut,3)+' / '+last.IInput+' '+fmt(last.Inflation,3)+' vs '+fmt(last.Icut,3)+' → candidate '+last.Raw+' → identified '+last.Code+' · episode '+last.Episode+'</p>');
 note(i,m+' · completed month ends · '+type+' '+u);
 if(sub===0){
 let shapes=selected.map(v=>{let n=allR.indexOf(v);return {type:'rect',x0:v.Date,x1:allR[n+1]?.Date||A.through,y0:0,y1:1,yref:'paper',layer:'below',line:{width:0},fillcolor:regColors[v.Code],opacity:.23}});
 write(intro+grid(chart('quad','Which economic environment?','Color shows identified status. Coordinates are the two observed inputs. Dotted lines mark the raw thresholds.'),chart('timeline','When did the state switch?','Dots are the identified month-end state, not retrospectively backdated.'))+chart('shaded','SPX price · shading starts when identified','Each colored band spans from an observed month end to the next. The underlying price index is in points.')+csvBlock('Historical states and episode identifiers',selected)+csvBlock('Prior Phase IV definitions · separate dated archive',D.legacy.filter(v=>inside(v.Date))));
 plot('quad',selq.map(q=>{let a=selected.filter(r=>r.Code===q);return {...scatter(ar(a,'Growth'),ar(a,'Inflation'),ar(a,'Date'),regColors[q]),name:names[q]}}),{...axis(last.GInput,last.IInput),shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:last.Icut,y1:last.Icut,line:{dash:'dot',width:1}},{type:'line',yref:'paper',y0:0,y1:1,x0:last.Gcut,x1:last.Gcut,line:{dash:'dot',width:1}}]});
 plot('timeline',selq.map(q=>{let a=selected.filter(r=>r.Code===q);return {...scatter(ar(a,'Date'),ar(a,'Code'),ar(a,'Episode'),regColors[q]),name:names[q]}}),{yaxis:{tickvals:[0,1,2,3],ticktext:names}});
 let ix0=ix();overlay('shaded',ix0,['SPX'],[pick(series('Price'),ix0)],'Index points',{shapes});return
 }
 let ongoing=rule==='During'&&sub===1,concurrent=val('timeDir')==='Concurrent'&&sub===2;
 let windows=(ongoing?[0]:hs).map(h=>{
 let obs=[];
 for(let r of selected){
 if((rule==='Entry'||ongoing)&&!r.Entry)continue;
 let j=idx.get(r.Date),l=concurrent?j-h:j,end=concurrent?j:j+h;
 if(ongoing){let next=allR.find(v=>v.Episode===r.Episode+1),last=allR.filter(v=>v.Episode===r.Episode).at(-1);if(!next||idx.get(next.Date)-idx.get(last.Date)>25)continue;end=idx.get(next.Date)}
 if(end>=dates.length||l<0||val('cr')==='Exclude'&&crisis(l,end-l))continue;
 let record={i:l,j,Date:r.Date,Start:day(l),End:day(end),H:end-l,Code:r.Code,Episode:r.Episode,Entry:r.Entry,Previous:r.Previous};
 for(let k of sc)record[k]=sectorReturn(k,l,end-l,type);obs.push(record)
 }
 return {h,obs}
 });
 if(!windows.some(b=>b.obs.length))return write(intro+call(insufficient));
 if(sub===1){
 let rows=[];
 for(let {h,obs} of windows)for(let k of sc)for(let q of selq){
 let v=obs.filter(r=>r.Code===q&&good(r[k])),a=ar(v,k),g=Object.values(grouped(v,'Episode')),omit=g.map(b=>(sum(a)-sum(ar(b,k)))/(a.length-b.length)).filter(good),end=-1,n0=0;
 for(let b of v)if(b.i>=end){end=b.i+b.H;n0++}
 let meanR=mean(a),cluster=g.map(b=>sum(ar(b,k))-meanR*b.length),se=g.length>=5?Math.sqrt(sum(cluster.map(u=>u*u))*g.length/(g.length-1))/a.length:NaN;
 rows.push({Sector:k,H:h,Code:q,N:a.length,Episodes:g.length,Disjoint:n0,Mean:meanR,Median:quant(a),WinRate:mean(a.map(t=>Number(t>0))),Low:meanR-1.96*se,High:meanR+1.96*se,Pre2010:mean(ar(v.filter(r=>r.Date<'2010'),k)),Since2010:mean(ar(v.filter(r=>r.Date>='2010'),k)),OmitMin:omit.length?Math.min(...omit):null,OmitMax:omit.length?Math.max(...omit):null,ExCrises:mean(ar(v.filter(r=>!crisis(r.i,r.H)),k))})
 }
 write(intro+call((ongoing?'Completed spell measured from entry to next identified switch. The last open spell is omitted.':'From each selected '+(rule==='Entry'?'entry':'month end')+' through h sessions. Outcomes can cross into another regime.')+' Excess subtracts SPX in pp. Relative wealth uses the ratio of gross price changes. Drift subtracts the prior 756-session price excess scaled by h/756. Beta uses trailing 252 daily closes, minimum 180.')+
 windows.map(({h},n)=>chart('sheat'+n,type+' · '+(h?h+' sessions':'completed spells')+' · '+u,'Mean by identified quadrant. Select a cell to inspect its underlying observations.',Math.max(290,sc.length*30+86))).join('')+
 '<div id="episodes"></div>'+card('Robustness across episodes and eras',table(rows),'Win rate is the share above zero. 95% intervals cluster by starting episode and require five episodes. Overlap across boundaries and common market shocks can still overstate precision. OmitMin and OmitMax exclude one episode at a time.')+
 chart('rankSec','Does the ranking survive across eras?','First window. Sector ranks within each quadrant before and since 2010, 1 is highest.',Math.max(300,sc.length*32+95)));
 windows.forEach(({h},n)=>{let z=sc.map(k=>selq.map(q=>rows.find(r=>r.Sector===k&&r.H===h&&r.Code===q)?.Mean));heat('sheat'+n,codes,sc,z,Math.max(1,...valid(z.flat()).map(Math.abs)));$('sheat'+n).on('plotly_click',ev=>{let p=ev.points[0];drill(n,p.y,+String(p.x)[0])})});
 let ranking=sc.map(k=>selq.flatMap(q=>['Pre2010','Since2010'].map(e=>{let a=rows.filter(r=>r.H===windows[0].h&&r.Code===q&&good(r[e])).sort((x,y)=>y[e]-x[e]);return a.findIndex(r=>r.Sector===k)+1||null})));
 heat('rankSec',selq.flatMap(q=>[q+' pre',q+' post']),sc,ranking,sc.length/2,null,sc.length/2);
 function drill(n,k,q){
 let v=windows[n].obs.filter(r=>r.Code===q&&good(r[k])).map(r=>{
 let a=change('E_'+k,r.i,r.H),b=change('EPS',r.i,r.H),x=change('M_'+k,r.i,r.H),y=change('PE',r.i,r.H);
 return {...r,Value:r[k],EPSpp:good(a)&&good(b)?a-b:null,PEpp:good(x)&&good(y)?x-y:null}
 });
 $('episodes').innerHTML=card(k+' · '+names[q]+' · '+v.length+' observations',table(v,['Episode','Date','Start','End','H','Entry','Previous','Value','EPSpp','PEpp']),'EPSpp and PEpp are separate sector minus index percentage changes. Their simple sum omits the interaction.')+
 grid(chart('epis','Mean by independent regime spell','Each bar averages valid origins within a single identified episode.'),chart('sbox','Outcome distributions by sector','All valid origin dates in this quadrant. Box center shows the median.'));
 let a=grouped(v,'Episode');plot('epis',[bar(Object.keys(a),Object.values(a).map(g=>mean(ar(g,'Value'))))],{...axis('Episode ID',u),xaxis:{type:'category',...title('Episode ID')}});
 plot('sbox',sc.map(k=>({type:'box',name:k,y:valid(ar(v,k))})),{showlegend:false,yaxis:title(u)})
 }
 drill(0,focus,selq[0]);return
 }
 if(sub===3){
 let events=selected.filter(v=>v.Entry&&v.Previous!=null),h=hs[0],x=all.slice(0,h+1),v=events.filter(v=>idx.get(v.Date)+h<dates.length&&(val('cr')!=='Exclude'||!crisis(idx.get(v.Date),h)));
 if(!v.length)return write(intro+call(insufficient));
 write(intro+chart('trans','After confirmed regime entry · '+type,'Pointwise median across selected transitions. Horizontal axis counts sessions since the entry close. Uses the first selected horizon.')+card('Transition records',table(v)));
 let step=type==='Beta'?21:5,days=x.filter(j=>j%step===0||j===h);
 plot('trans',sc.map(k=>line(days,days.map(l=>quant(valid(v.map(r=>sectorReturn(k,idx.get(r.Date),l,type))))),k,tint(k))),axis('Sessions after entry',u));return
 }
 let ks=sel('sx'),rows=[];if(!ks.length)return write(call(insufficient));
 if(ks.length*sc.length*windows.length>1000)return write(call('Choose up to 1,000 signal, sector and horizon cells per view.'));
 for(let {h,obs} of windows)for(let k of sc)for(let key of ks){
 let a=obs.filter(r=>good(r[k])&&good(series(key)[r.j])).map(r=>({...r,x:series(key)[r.j],y:r[k],Origin:r.Date}));
 let st=stats(a,h),byEra=['1990','2008','2010','2020','2022','2024','9999'].map((yr,j,arr)=>{let b=a.filter(r=>r.Date>=yr&&r.Date<arr[j+1]);return b.length>=12?corr(ar(b,'x'),ar(b,'y')):null});
 rows.push({Sector:k,Signal:key,H:h,...st,PerSD:st.Beta*sd(ar(a,'x')),SignStability:mean(valid(byEra).map(r=>Number(Math.sign(r)===Math.sign(st.Beta))))})
 }
 let signal=ks[0],h=hs[0],data=windows[0].obs.filter(r=>good(r[focus])&&good(series(signal)[r.j])),x=data.map(r=>series(signal)[r.j]),y=ar(data,focus);
 write(intro+call((concurrent?'Prior h sessions ending at the signal date.':'Subsequent h sessions starting at the signal date.')+' Each coefficient is the association per one sample SD, not a causal effect. The completed-spell option applies only to the regime table.')+
 windows.map((v,j)=>grid(chart('beta'+j,'Per SD · '+v.h+' sessions','Change in '+u+' per SD within the selected sample.',440),chart('sr'+j,'Pearson r · '+v.h+' sessions','Use the same price convention and origins across cells.',440))).join('')+grid(chart('shm','Horizon comparison · '+signal,'Columns change the outcome window. Cells show Pearson r.',430),chart('rolSec','Rolling sensitivity · '+focus,'Slope × local signal SD over the last 60 valid origins. First signal and horizon.',430))+
 card('Full results',table(rows),'Slope intervals use HAC in original units. SignStability reports agreement with eligible calendar eras. Small episode counts and cross-sector dependence limit inference.'));
 for(let [j,v] of windows.entries())for(let [col,id] of [['PerSD','beta'],['Pearson','sr']]){let z=sc.map(k=>ks.map(key=>rows.find(r=>r.H===v.h&&r.Signal===key&&r.Sector===k)?.[col]));heat(id+j,ks,sc,z,col==='PerSD'?Math.max(1,...valid(z.flat()).map(Math.abs)):1)}
 heat('shm',hs.map(String),sc,sc.map(k=>hs.map(h=>rows.find(r=>r.Sector===k&&r.H===h&&r.Signal===signal).Pearson)));
 plot('rolSec',[line(ar(data,'Date'),rolling(x,y,60).map((r,j)=>good(r)?r*sd(y.slice(j-59,j+1)):null),signal)],axis('Signal date',u+' / SD'))
 },['Quadrants & history','Performance & episodes','Continuous sensitivity','Transitions'])
}
