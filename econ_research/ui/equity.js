function ranks(x){
 let ix=x.map((_,j)=>j).sort((a,b)=>x[a]-x[b]),out=[];
 for(let j=0;j<x.length;){let l=j;while(j<x.length&&x[ix[j]]===x[ix[l]])j++;for(let n=l;n<j;n++)out[ix[n]]=(l+1+j)/2}
 return out
}
function targetName(t){return ({Total:'SPX total return',NetEPS:'EPS minus carry proxy',PEpoints:'P/E points',Price:'SPX price return',PE:'NTM P/E change',EPS:'NTM EPS change',VIX:'VIX points'})[t]||t.replace('Relative_','Excess · ').replace('P_','Price · ').replace('E_','EPS · ').replace('M_','P/E · ')}
const targetPick=()=>choice('target','Outcome',targets.map(t=>[t,targetName(t)]),'EPS'),unit=t=>t==='PEpoints'?'×':t==='VIX'?'points':t==='NetEPS'||t.startsWith('Relative_')?'pp':'%';
function level(t,i){
 if(t==='NetEPS')t='EPS';if(t==='PEpoints')t='PE';
 if(t.startsWith('Relative_'))t='P_'+t.slice(9);
 if(t.startsWith('M_')){let a=series('P_'+t.slice(2))[i],b=series('E_'+t.slice(2))[i];return good(a)&&b?a/b:null}
 return series(t)[i]
}
function change(t,i,h){
 let a=level(t,i),b=level(t,i+h);if(!good(a)||!good(b))return null;
 if(t==='PEpoints'||t==='VIX')return b-a;if(!a)return null;
 let u=100*(b/a-1);
 if(t==='NetEPS'){let x=series('Year1')[i],y=series('Year2')[i];if(!(x>0&&y>0))return null;return u-100*((y/x)**(h/252)-1)}
 if(t.startsWith('Relative_')){let v=change('Price',i,h);return good(v)?u-v:null}
 return u
}
const regmap=by(D.reg,'Date');let regcode=null,reglast=-50;
const regimes=dates.map((d,i)=>{if(regmap[d]){regcode=regmap[d].Code;reglast=i}return i-reglast>24?null:regcode});
function disjoint(rows,h){let end=-1;return rows.filter(r=>{if(r.i<end)return false;end=r.i+h;return true})}
function sample(k,t,h,d,spaced=true){
 let x=k==='Custom'?custom():series(k),f=val('grid'),a=f==='M'?months:f==='W'?A.weeks:all,rows=[];
 for(let i of a){
 if(!inside(day(i))||!match('regime',regimes[i]))continue;
 let y=change(t,i,h),v=x[i-d];if(good(y)&&good(v))rows.push({i,Signal:day(i-d),Origin:day(i),End:day(i+h),x:v,y})
 }
 return spaced&&val('spacing')==='skip'?disjoint(rows,h):rows
}
function hac(rows,z,h,den){
 if(rows.length<8||!(den>0))return NaN;
 let w=2*h,s=0;
 for(let j=0;j<z.length;j++){s+=z[j]*z[j];for(let l=j-1;l>=0&&rows[j].i-rows[l].i<w;l--)s+=2*(1-(rows[j].i-rows[l].i)/w)*z[j]*z[l]}
 return Math.sqrt(Math.max(0,s))/den
}
function stats(rows,h){
 let x=ar(rows,'x'),y=ar(rows,'y'),u=mean(x),v=mean(y),sdx=sd(x),r=corr(x,y),b=r*sd(y)/sdx,a=v-u*b,n=x.length,n0=disjoint(rows,h).length;
 let se=hac(rows,rows.map(q=>(q.x-u)*(q.y-a-b*q.x)),h,(n-1)*sdx**2);
 return {N:n,Disjoint:n0,Pearson:r,Spearman:corr(ranks(x),ranks(y)),Beta:b,Alpha:a,SE:se,Low:b-1.96*se,High:b+1.96*se,First:rows[0]?.Origin,Last:rows.at(-1)?.Origin}
}
function qdata(rows,n,h){
 let pos=ranks(ar(rows,'x')),groups=Array.from({length:n},()=>[]);
 rows.forEach((r,j)=>groups[Math.max(0,Math.ceil((pos[j]-.5)*n/rows.length)-1)].push(r));
 return groups.map((g,j)=>{let y=ar(g,'y'),u=mean(y),s=hac(g,y.map(t=>t-u),h,y.length);return {Group:'Q'+(j+1),N:y.length,Disjoint:disjoint(g,h).length,Mean:u,Median:quant(y),Low:u-1.96*s,High:u+1.96*s,y}})
}
function eqPick(){
 let k=val('signal');if(F[k])$('mth').value=F[k].Method;render()
}
function eqMethod(){
 let k=val('signal');if(F[k])$('signal').value=F[k].ID+'_'+val('mth');render()
}
const equityNotes='Price returns exclude dividends. Total uses SPTR including distributions. NTM EPS is the blended 1BF estimate and includes roll. NetEPS subtracts 100 × [(2GY/1GY)^(h/252) − 1] as a carry proxy. Relative returns subtract SPX in percentage points. Sector P/E uses price divided by EPS.';
function outcomes(){
 let k=jumpKey||'LaborPulse_Balanced';jumpKey='';
 setup('How does the signal relate to equity outcomes?','Search by ID. An outcome runs from origin t to t+h. The selected signal is read at t minus the displacement in trading sessions. The date filter applies to origins.',
 search('signal','Feature or factor ID',['Custom',...keys,...inputs],k,'eqPick()')+choice('mth','Factor method only',methods,F[k]?.Method||'Balanced','eqMethod()')+targetPick()+horizon()+choice('delay','Signal displacement',[-63,-21,0,5,21,63,126,252],0)+choice('grid','Origins',[['M','Month-end'],['W','Week-end'],['D','Daily']],'M')+
 choice('regime','Growth / inflation',[['All',tr('All')],[0,'Weak / low'],[1,'Weak / high'],[2,'Strong / low'],[3,'Strong / high']],'All')+
 choice('spacing','Sample',[['every','All pairs'],['skip','Non-overlap']],'every')+range()+
 choice('align','Plot against',[['Origin','Origin'],['End','Realization']],'Origin')+choice('bins','Groups',[3,5],5)+choice('length','Rolling obs.',[24,36,60,120,252],60)+choice('smooth','Local means',['On','Off'],'On')+
 choice('event','Event rule',[['up','Cross above zero'],['down','Cross below zero'],['turn','Rise to decline'],['tail','Enter top decile']],'up'),()=>{
 let k=val('signal'),t=val('target'),h=H(),d=+val('delay'),xf=F[k],u=unit(t),xu=X[k]?.Unit||score,yn=targetName(t)+' · '+u,xx=fLabel(k)+' · '+xu;
 $('mth').disabled=!xf;
 if(!xf&&!X[k]&&k!=='Custom')return write(call('Choose a listed series ID.'));
 let rows=sample(k,t,h,d),i=ar(rows,'i'),x=ar(rows,'x'),y=ar(rows,'y'),s=stats(rows,h),tx=ar(rows,val('align')),axisDate=val('align')==='Origin'?'Origin t':'Realization t+h',roll=+val('length');
 note(i,k+' · '+yn+' · h='+h+' · d='+d+' · '+val('grid')+' · '+'Origin sample');
 let lead=call('<b>'+xx+' → '+yn+'</b> · '+'Realized forward outcomes are known only later. '+(d<0?'<b>'+'Negative displacement uses a future signal.'+'</b>':'')+(s.Disjoint<20?' Fewer than 20 non-overlapping windows. Treat as exploratory.':'')+' '+(xf?button('Construction',"jump('"+k+"',3)"):X[k]?button('Definition',"jump('"+k+"',1)"):''));
 let info=detail('Definitions, regimes and inference',equityNotes+'<p>'+'State uses balanced real activity and inflation relative to zero. Hold the last known month-end regime for at most 24 sessions. HAC intervals are approximate 95% normal bands with a Bartlett kernel reaching zero at 2h trading sessions. Repeated daily marks, structural breaks and research selection limit inference. Non-overlap counts greedily space origins by h.'+'</p>');
 if(rows.length<3&&sub!==2)return write(lead+call(insufficient)+info);
 let top=lead+metrics([['Pairs / spaced',s.N+' / '+s.Disjoint,s.First?s.First+' – '+s.Last:'—'],['Pearson r',fmt(s.Pearson,3),xx],['Spearman ρ',fmt(s.Spearman,3),yn],['Slope',fmt(s.Beta,4),'95% HAC ['+fmt(s.Low,4)+', '+fmt(s.High,4)+']']])+info;
 if(sub===0){
 let b=qdata(rows,+val('bins'),h),ls=ar(b,'Group'),gx=quant(x,0),hx=quant(x,1),marks=[{...scatter(x,y,ar(rows,'Origin')),name:'Pairs'}];
 if(good(s.Beta))marks.push(line([gx,hx],[s.Alpha+s.Beta*gx,s.Alpha+s.Beta*hx],'OLS',terra));
 if(val('smooth')==='On'){let ordered=rows.slice().sort((a,b)=>a.x-b.x),p=Math.max(4,Math.ceil(x.length/14)),means=[];for(let j=0;j<ordered.length;j+=p){let v=ordered.slice(j,j+p);means.push([mean(ar(v,'x')),mean(ar(v,'y'))])}marks.push(line(ar(means,0),ar(means,1),'Local means',purple,2,{mode:'lines+markers'}))}
 write(top+chart('aligned',xx+' / '+yn,'Signal above, subsequent realized change below. Both use the selected alignment. Zoom along the shared date axis.',490)+
 grid(chart('scatter','Linear fit and local means','Each dot is an origin. Equal-count local bins reveal curvature. Lines are descriptive.',375),chart('qmean','From low to high readings','Full selected sample midranks, ties kept together. Mean with 95% HAC interval and median. Empty bins are possible.',375))+
 grid(chart('boxes','Outcome distributions','Boxes show the middle half of each group. Check whether outliers drive the spread.'),card('Group evidence',table(b,['Group','N','Disjoint','Mean','Median','Low','High']),'Group spacing is calculated separately. Missing intervals have too little evidence.'))+detail('Export paired observations',table(rows,['Signal','Origin','End','x','y'])));
 plot('aligned',[line(tx,x,k,jade),line(tx,y,targetName(t),navy,1.6,{yaxis:'y2'})],{hovermode:'x unified',xaxis:{...title(axisDate),anchor:'y2'},yaxis:{...title(xu),domain:[.57,1]},yaxis2:{...title(u),domain:[0,.44],gridcolor:'#e5edef'}});plot('scatter',marks,axis(xx,yn));
 plot('qmean',[{...bar(ls,ar(b,'Mean'),tr('Mean'),jade),error_y:{type:'data',array:b.map(v=>v.High-v.Mean)}},line(ls,ar(b,'Median'),tr('Median'),terra,2,{mode:'markers+lines'})],axis(k,yn));plot('boxes',b.map((v,j)=>({type:'box',y:v.y,name:v.Group,marker:{color:colors[j]}})),{showlegend:false,...axis(k,yn)})
 }else if(sub===1){
 let cuts=[1990,2008,2010,2020,2022,2024,Math.max(2027,Number(A.through.slice(0,4))+1)],e=cuts.slice(1).map((v,j)=>({Era:cuts[j]+'–'+(v-1),...stats(rows.filter(r=>year(r.i)>=cuts[j]&&year(r.i)<v),h)})),hs=A.hs.map(v=>({H:v,...stats(sample(k,t,v,d),v)})),ds=[-63,-21,0,5,21,63,126,252].map(v=>({D:v,...stats(sample(k,t,h,v),h)}));
 write(top+chart('rolling','Rolling relationship'+' · '+roll,'Window ends on the last displayed date and counts selected observations. Empty when too short.')+
 grid(chart('horizons','Change outcome length'+' · d='+d,'Fix the signal displacement. Columns change the outcome window in sessions.'),chart('lags','Change signal timing'+' · h='+h,'Positive uses an older signal. Negative uses later information and is retrospective only.'))+
 chart('eras','Does the sign survive across episodes?','Origins grouped by calendar year. Small samples are especially fragile.')+grid(card('Horizon support',table(hs)),card('Displacement support',table(ds)))+card('Period detail',table(e)));
 plot('rolling',[line(tx,rolling(x,y,roll),'Pearson',jade),line(tx,rolling(x,y,roll,true),'Spearman',terra)],{xaxis:title(axisDate),yaxis:{range:[-1,1],...title('r / ρ')}});
 for(let [id,r,col] of [['horizons',hs,'H'],['lags',ds,'D'],['eras',e,'Era']])plot(id,['Pearson','Spearman'].map((k,j)=>bar(ar(r,col).map(String),ar(r,k),k,colors[j])),{xaxis:{type:'category',...title(col)},yaxis:{range:[-1,1],...title('r / ρ')}})
 }else if(sub===2){
 let q=xf?A.hs.map(n=>fits[k+'|'+t+'|'+n]).filter(Boolean):[];
 if(!q.length)return write(lead+call('Historical tests cover the 234 stored factors against Price, EPS and P/E. Other combinations are descriptive.'));
 stampText='Historical OOS · all valid completed monthly origins through '+A.through+' · '+k+' · '+targetName(t);
 write(lead+call('This fixed annual walk-forward replay is independent of display filters. No displacement or regime filter. Require 36 training outcomes settled before January. Compare single-factor OLS with the same training mean. The archive has been explored. This is historical evidence.')+
 chart('oos','Does adding the factor reduce forecast error?','MSE skill = 100 × (1 − model MSE / mean benchmark MSE). Higher is better.')+card('Dependence-aware uncertainty',table(q),'Low and High bound benchmark minus model squared loss in squared percentage points. Holm spans all eligible comparisons. Insufficient history leaves the interval blank.'));
 plot('oos',[bar(ar(q,'H').map(String),ar(q,'Skill'))],{xaxis:{type:'category',...title('h')},yaxis:title(tr('Skill'))})
 }else eventView(k,t,h,d,lead+info,yn)
 },['Paired outcomes','Cycles & horizons','Historical validation','Events'])
}
function eventView(k,t,h,d,top,yn){
 let a=sample(k,t,h,d,false),rule=val('event'),hits=[],prev=false;
 for(let n=1;n<a.length;n++){let r=a[n],x=r.x,b=a[n-1].x,ok=false;
 if(rule==='tail'){let test=n>=60&&x>quant(ar(a.slice(Math.max(0,n-120),n),'x'),.9);ok=test&&!prev;prev=test}
 else ok=rule==='up'?x>0&&b<=0:rule==='down'?x<0&&b>=0:n>1&&x<b&&b>a[n-2].x;
 if(ok)hits.push(r)
 }
 hits=disjoint(hits,h);
 note(ar(hits,'i'),k+' · '+yn+' · h='+h+' · d='+d+' · '+val('grid'));
 let defn='Compare consecutive eligible origins before spacing. Crosses start at ≤0 or ≥0. A turn requires a strict rise then a strict decline. Tail entry exceeds the prior 90th percentile over up to 120 eligible readings, minimum 60. Keep the first event and wait h sessions.';
 if(!hits.length)return write(top+call(defn+' '+insufficient));
 let x=Array.from({length:h+1},(_,j)=>j),ys=hits.map(r=>x.map(v=>change(t,r.i,v)));
 write(top+call(defn)+chart('paths','Event paths'+' · '+hits.length,'One path per event from day zero. The thick line is the pointwise median. Use the legend to inspect episodes.',495)+card('Episode ledger',table(hits,['Signal','Origin','End','x','y'])));
 plot('paths',[...ys.map((y,j)=>line(x,y,hits[j].Origin,colors[j%colors.length],1,{opacity:.48})),line(x,x.map((_,j)=>quant(valid(ys.map(y=>y[j])))),tr('Median'),navy,3)],axis('Sessions from event',yn))
}
