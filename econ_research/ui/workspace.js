const originControls=()=>choice('frequency','Origins',[['M','Month ends'],['W','Week ends'],['D','Daily']],'M')+ms('states','Regime at origin',statesOpt,['0','1','2','3'])+choice('shocks','Crisis years',['Include','Exclude'],'Include')+choice('support','History',['Available','Matched'],'Available')+range();
const originSet=(h=0)=>ix(val('frequency')==='D'?all:val('frequency')==='W'?A.weeks:months).filter(i=>(sel('states').length===4||sel('states').includes(String(state[i])))&&(val('shocks')!=='Exclude'||!crisis(i,h)));
const signedMetrics=['Pearson','Spearman','Beta','Spread','Consistency','Skill'];
function specList(){
 let ids=sel('signals').slice();
 for(let k of sel('indicators'))if(S[k])ids.push(X[k+'__Raw']?k+'__Raw':k+'__News');
 let expanded=uniq(ids.flatMap(k=>F[k]?[k,...sel('alternatives').map(m=>F[k].ID+'_'+m).filter(v=>F[v])]:[k]));
 return expanded.flatMap(k=>F[k]?sel('versions').map(v=>({k,v,name:k+(v==='live'?'':' @'+(+v-1)),u:fUnit(k)})):[{k,name:k,u:fUnit(k)}])
}
function signalValues(spec){
 if(spec.v&&spec.v!=='live'){
 let w=wmap[spec.k]?.[spec.v];return all.map(i=>scoreAt(w,i))
 }
 return series(spec.k)
}
function eqRows(a,ys,i,h){
 let rows=[];for(let j of i)if(good(a[j])&&good(ys[j]))rows.push({i:j,x:a[j],y:ys[j],Origin:day(j),End:day(j+h)});
 return rows
}
function relDetail(rows,h){
 let s=stats(rows,h),q=qdata(rows,5,h),eras=[1990,2008,2010,2020,2022,2024,9999],signs=[];
 for(let j=1;j<eras.length;j++){let b=rows.filter(r=>year(r.i)>=eras[j-1]&&year(r.i)<eras[j]);if(b.length>=12)signs.push(corr(ar(b,'x'),ar(b,'y')))}
 signs=valid(signs);return {...s,Spread:q.at(-1).Mean-q[0].Mean,Consistency:signs.length>=2?mean(signs.map(v=>Number(Math.sign(v)===Math.sign(s.Pearson)))):null}
}
function workspace(){
 let equity=route===8,raw=route===7,opts=raw?featureOpt:equity?[...factorOpt,...featureOpt]:factorOpt,initial=raw?['ICSA__MA4','ICSA__MA8','ICSA__MA13','ICSA__MA17']:equity?['GrowthPulse_EW','GrowthPulse_PC1']:['LaborStrength_EW','LaborStrength_Balanced','LaborStrength_PC1','LaborStrength_PC2'];
 let signalPage=0,targetPage=0;
 window.turnResearchPage=(s,t)=>{signalPage=s;targetPage=t;render()};
 let ctrl=(raw?ms('indicators','Raw indicators',D.meta.map(r=>[r.Series,r.Series+' · '+r.Name,r.Block]),['ICSA']):'')+
 ms('signals',raw?'Transformations':equity?'Factors or features':'Economic factors',opts,initial)+
 (raw?'':ms('alternatives','Add methods',methods,[])+ms('versions','Fits through December',[['live','Annual as-of','Historical'],...uniq(ar(D.weights,'Vintage')).reverse().map(v=>[String(v),String(v-1),'Fixed retrospective fit'])],['live']))+
 (equity?ms('targets','Subsequent outcomes',targetOpt,['Price','EPS','PE'])+ms('horizons','Forward horizons',hOpt,['126'])+choice('alignment','Date alignment',['Origin','Realization'],'Origin'):'')+
 originControls()+choice('display','Time series units',['Original','Z scores'],raw?'Original':equity?'Original':'Z scores')+choice('layout','Panels',['By unit','Separate','Direct overlay'],'By unit')+choice('shade','Recessions',['Show','Hide'],'Show')+
 choice('rw','Rolling observations',[24,36,60,120,252],60)+(equity?choice('metric','Matrix metric',signedMetrics,'Pearson')+choice('colorsBy','Point color',['Regime','Era'],'Regime')+choice('curvature','Local means',['On','Off'],'On')+choice('quants','Groups',[3,5],5):'');
 setup(raw?'Compare economic releases':equity?'Signals and subsequent equity outcomes':'Compare factor methods and vintages',raw?'Select any raw indicators and transformations across categories. Use the detail tab for formulas, release dates and native windows.':equity?'The upper panel measures the signal at t. Each lower panel shows the realized outcome from t to t+h. Future outcomes are unknown at t. Blank tails have no endpoint.':'Every economic basket and its alternative methods are available. Fixed fits apply later estimates to earlier observations. Use annual as-of for historical comparisons.',ctrl,()=>{
 let specs=specList(),ts=sel('targets'),hs=sel('horizons').map(Number),outputs=equity?ts.flatMap(t=>hs.map(h=>({t,h,name:targetName(t)+' · '+h+'d',u:unit(t)}))):[];
 if(!specs.length||equity&&!outputs.length)return write(call('Choose signals and, for equity analysis, outcomes and horizons.'));
 const compact=equity&&sub!==0&&sub!==3;
 let nx=compact?Math.max(1,Math.floor(16/Math.min(ts.length*hs.length,12))):equity?12:24;
 let ny=equity?Math.max(1,Math.floor((compact?12:21)/hs.length)):1;
 let sx=Math.ceil(specs.length/nx),sy=Math.max(1,Math.ceil(ts.length/ny)),pager='';
 signalPage=Math.min(signalPage,sx-1);targetPage=Math.min(targetPage,sy-1);
 function nav(title,n,max,a,b){
 return max<2?'':(n?button('Previous '+title,'turnResearchPage('+(signalPage-a)+','+(targetPage-b)+')'):'')+
 ' '+title+' '+(n+1)+' of '+max+' '+(n<max-1?button('Next '+title,'turnResearchPage('+(signalPage+a)+','+(targetPage+b)+')'):'')
 }
 if(sx>1||sy>1){
 pager=card('Browse the selection',nav('signals',signalPage,sx,1,0)+' '+nav('outcomes',targetPage,sy,0,1),'All selections are retained. Charts, matched samples and exports use the visible page.');
 specs=specs.slice(signalPage*nx,(signalPage+1)*nx);
 ts=ts.slice(targetPage*ny,(targetPage+1)*ny);
 outputs=outputs.filter(o=>ts.includes(o.t))
 }
 let i=originSet(Math.max(0,...hs)),z=val('display')==='Z scores'||val('layout')==='Direct overlay',real=equity&&val('alignment')==='Realization',roll=+val('rw');
 specs.forEach(s=>s.a=signalValues(s));outputs.forEach(o=>o.a=all.map(j=>change(o.t,j,o.h)));
 if(val('support')==='Matched')i=i.filter(j=>[...specs,...outputs].every(s=>good(s.a[j])));
 if(!i.length)return write(pager+call(insufficient));
 let names=ar(specs,'name'),x=specs.map(s=>pick(s.a,i)),unitGroups={},panels=[],allPairs=[];
 note(i,val('frequency')+' · '+val('support')+' origins · '+(z?'display z over selected readings':'native units')+' · '+(real?'plotted on realization dates':'origin dates')+(specs.some(s=>s.v&&s.v!=='live')?' · retrospective fixed fit':''));
 let explain='Shared horizontal axis. '+(real?'Signals are repeated for each horizon at t+h.':'Realized outcomes are assigned to their origin.')+' '+(z?'Display standardization uses the selected history only. ':'')+'Shading uses the historical recession calendar. Click a legend entry to hide a trace.';
 function add(s,out=false,h=0){
 let u=z?'SD':s.u,key=val('layout')==='Direct overlay'?'SD':out||val('layout')==='Separate'?s.name+(real&&!out?' '+h:''):u;
 let q=pick(s.a,i),a=real?i.map(j=>j+h):i,b=a.filter(j=>j<dates.length);
 (unitGroups[key]??=[u,[]])[1].push(trace(b,(z?norm(q):q).slice(0,b.length),s.name+(real&&!out?' → '+h+'d':'')))
 }
 specs.forEach(s=>(real?hs:[0]).forEach(h=>add(s,false,h)));outputs.forEach(o=>add(o,true,o.h));
 panels=Object.values(unitGroups);
 let top=pager+(specs.some(s=>s.v&&s.v!=='live')?call('Fixed vintage replay contains later parameter information. For descriptive sensitivity only.'):'');
 if(!equity){
 let ranks=specs.map((s,j)=>({Signal:s.name,Unit:s.u,First:day(i[x[j].findIndex(good)]),Last:day(i[x[j].findLastIndex(good)]),N:valid(x[j]).length,SD:sd(valid(x[j])),Formula:X[s.k]?.Formula||registry[s.k]?.Mechanism}));
 let zz=x.map(norm);
 write(top+chart('lines',raw?'Economic inputs on a common calendar':'Where do the methods differ?',explain,Math.max(415,panels.length*220))+grid(chart('cross','Pairwise correlation','Pearson r over shared observations. Correlation can reflect trends.',Math.max(340,names.length*28)),chart('corrRoll','Relationship to '+names[0],'Pearson r over '+roll+' consecutive selected observations. Compare changes through cycles.'))+
 grid(chart('distribution','Dispersion and tails','Shares of selected dates by display z-score.'),chart('reversal','Confirmed reversals',turnText))+card('Coverage and definition',table(ranks))+
 (raw?card('Input quality and overlap',table(specs.map(s=>Q[s.k]))) :card('Inspect component histories',specs.filter(s=>F[s.k]).map(s=>button(s.name,"jump('"+s.k+"',3)")).join('')+link(4,'Remove indicators or build a basket'))));
 stacked('lines',panels,val('shade')==='Show');heat('cross',names,names,pair(x,x));overlay('corrRoll',i,names.slice(1),x.slice(1).map(v=>rolling(v,x[0],roll)),'Pearson r');hist('distribution',names,zz,std);turnplot('reversal',i,names,x);return
 }
 for(let s of specs)for(let o of outputs){
 let a=eqRows(s.a,o.a,i,o.h),skill=s.v==='live'?fits[s.k+'|'+o.t+'|'+o.h]?.Skill:null;
 allPairs.push({s,o,a,summary:{Signal:s.name,Outcome:o.name,...relDetail(a,o.h),Skill:skill}})
 }
 let summary=ar(allPairs,'summary'),cols=['Signal','Outcome','First','Last','N','Disjoint','Pearson','Spearman','Beta','Low','High','Spread','Consistency','Skill'];
 let ledger=card('Relationship estimates',table(summary,cols),'Beta is outcome units per original signal unit. Low and High are approximate 95% slope limits using a Bartlett kernel reaching zero at twice the horizon. Disjoint windows are counted greedily. Skill is a separate fixed monthly walk-forward test, all dates and no regime condition.');
 if(!sub){
 write(top+chart('lines','Macro observations and forward outcomes',explain+' '+equityNotes,Math.max(465,panels.length*192))+ledger+button('Download aligned pairs','exportPairs()'));
 stacked('lines',panels,val('shade')==='Show');
 window.exportPairs=()=>download([['Signal','Outcome','Origin','Realization','Input','Forward'],...allPairs.flatMap(p=>p.a.map(r=>[p.s.name,p.o.name,r.Origin,r.End,r.x,r.y]))],'pairs');return
 }
 if(sub===3){
 let m=val('metric'),z=specs.map((s,j)=>outputs.map((_,l)=>summary[j*outputs.length+l][m])),lim=Math.max(.01,...valid(z.flat()).map(Math.abs)),extra=m==='Skill'?' Fixed historical forecast skill in %, all eligible month ends. Data filters apply to the separate descriptive estimates. Missing tests are blank.':' Signed values on the selected origins. Spread is the top minus bottom quintile mean.';
 write(top+chart('mat',m+' by outcome',extra,Math.max(310,32*specs.length+105))+ts.map((t,j)=>chart('g'+j,m+' by horizon · '+targetName(t),'Columns are holding periods in sessions.'+extra,Math.max(270,32*specs.length+72))).join('')+ledger);
 heat('mat',ar(outputs,'name'),names,z,lim);ts.forEach((t,j)=>heat('g'+j,hs.map(String),names,z.map(row=>row.slice(j*hs.length,(j+1)*hs.length)),lim));return
 }
 let work=[],html=top;
 for(let [j,{a,s,o,summary:r}] of allPairs.entries()){
 let id='b'+j,title=s.name+' → '+o.name,xx=ar(a,'x'),yy=ar(a,'y');
 if(a.length<3){html+=call(title+' · '+insufficient);continue}
 if(sub===1){
 html+=chart(id,title,'Horizontal signal in '+s.u+'. Vertical outcome in '+o.u+'. OLS and optional equal-count bin means. Color by '+val('colorsBy')+'. Pearson '+fmt(r.Pearson)+' · Spearman '+fmt(r.Spearman)+' · n '+r.N,355);
 work.push(()=>{let points=Object.entries(grouped(a.map(v=>({...v,tag:val('colorsBy')==='Regime'?labels[state[v.i]]||'Unclassified':Math.floor(year(v.i)/10)*10+'s'})),'tag')).map(([name,b],j)=>({...scatter(ar(b,'x'),ar(b,'y'),ar(b,'Origin'),colors[j]),name}));
 let ends=[Math.min(...xx),Math.max(...xx)];if(good(r.Beta))points.push(line(ends,ends.map(x=>r.Alpha+r.Beta*x),'OLS',navy));
 if(val('curvature')==='On'){let b=a.slice().sort((u,v)=>u.x-v.x),m=Math.max(4,Math.ceil(a.length/12)),g=[];for(let l=0;l<a.length;l+=m){let v=b.slice(l,l+m);g.push([mean(ar(v,'x')),mean(ar(v,'y'))])}points.push(line(ar(g,0),ar(g,1),'Local means',terra))}
 plot(id,points,axis(s.u,o.u))})
 }else if(sub===2){
 let q=qdata(a,+val('quants'),o.h);
 html+=grid(chart(id,title,'Full-sample midrank groups. Boxes show distributions. Dots are means with approximate 95% HAC intervals.'),card('Within-group sample',table(q,['Group','Mean','Median','Low','High','N','Disjoint'])));
 work.push(()=>plot(id,[...q.map((v,n)=>({type:'box',name:v.Group,y:v.y,x:v.y.map(()=>v.Group),marker:{color:colors[n]}})),{type:'scatter',mode:'markers',name:'Mean',x:ar(q,'Group'),y:ar(q,'Mean'),marker:{color:navy},error_y:{type:'data',array:q.map(v=>v.High-v.Mean)}}],{...axis('Low to high',o.u),showlegend:false}))
 }else if(sub===4){
 html+=chart(id,title,'Rolling '+roll+' valid observations. A sign reversal indicates unstable association.');
 work.push(()=>plot(id,[false,true].map((b,j)=>line(ar(a,real?'End':'Origin'),rolling(xx,yy,roll,b),b?'Spearman':'Pearson',colors[j])),axis(real?'Realization':'Origin','r / ρ')))
 }else{
 let ev=[],last=-1;
 for(let l=2;l<a.length;l++){
 let x=a[l].x,p=a[l-1].x,older=a[l-2].x;
 let kind=x>0&&p<=0?'Cross up':x<0&&p>=0?'Cross down':older<p&&x<p?'Peak confirmed':older>p&&x>p?'Trough confirmed':'';
 if(kind&&a[l].i>=last){ev.push({...a[l],kind,Prior:a[l-1].Origin});last=a[l].i+o.h}
 }
 html+=chart(id,title,'First eligible crossing or strict reversal, then wait h sessions. Peak and trough dates are the previous selected observation. Outcomes start on confirmation. Gaps between eligible origins can span several months.')+csvBlock('Confirmed events',ev);
 work.push(()=>plot(id,Object.entries(grouped(ev,'kind')).map(([k,v],j)=>({...scatter(ar(v,'Origin'),ar(v,'y'),ar(v,'Prior'),colors[j]),name:k})),axis('Confirmation date',o.u)))
 }
 }
 write(html+ledger);work.forEach(f=>f())
 },equity?['Shared timeline','Scatter','Quantiles','Matrices','Rolling','Turning points']:[])
}
