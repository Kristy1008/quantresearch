function ranks(x){
 let ix=x.map((_,j)=>j).sort((a,b)=>x[a]-x[b]),out=[];
 for(let j=0;j<x.length;){let l=j;while(j<x.length&&x[ix[j]]===x[ix[l]])j++;for(let n=l;n<j;n++)out[ix[n]]=(l+1+j)/2}
 return out
}
function targetName(t){return ({NetEPS:L('EPS minus carry proxy','EPS 扣除滚动估计'),PEpoints:L('P/E points','市盈率倍数变化'),Price:L('SPX price return','标普价格收益'),PE:L('NTM P/E change','预期市盈率变化'),EPS:L('NTM EPS change','预期盈利变化'),VIX:L('VIX points','VIX 点数')})[t]||t.replace('Relative_',L('Excess · ','超额 · ')).replace('P_',L('Price · ','价格 · ')).replace('E_',L('EPS · ','预期盈利 · ')).replace('M_',L('P/E · ','市盈率 · '))}
const targetPick=()=>choice('target',L('Outcome','股票目标'),targets.map(t=>[t,targetName(t)]),'EPS'),unit=t=>t==='PEpoints'?'×':t==='VIX'?L('points','点'):t==='NetEPS'||t.startsWith('Relative_')?'pp':'%';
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
const equityNotes=L('Forward price returns exclude dividends. NTM EPS is the blended 1BF estimate and includes roll. NetEPS subtracts 100 × [(2GY/1GY)^(h/252) − 1] as a carry proxy. Relative returns subtract SPX in percentage points. Sector P/E uses price divided by EPS.','价格收益不含股息。NTM EPS 使用滚动 1BF，包含自然滚动。NetEPS 扣减 100 × [(2GY/1GY)^(h/252) − 1] 作为近似滚动，并非固定财年修订。行业相对收益减去标普价格收益，以百分点计。行业市盈率为价格除以 EPS。');
function outcomes(){
 let k=jumpKey||'LaborPulse_Balanced';jumpKey='';
 setup(L('How does the signal relate to equity outcomes?','因子与股票结果有什么关系'),L('Search by ID. An outcome runs from origin t to t+h. The selected signal is read at t minus the displacement in trading sessions. The date filter applies to origins.','输入编号搜索。目标为 t 至 t+h 的实际变化，信号取自 t 减位移的交易日。日期范围限定起点，终点允许超出区间。'),
 search('signal',L('Feature or factor ID','特征或因子编号'),['Custom',...keys,...inputs],k,'eqPick()')+choice('mth',L('Factor method only','仅因子可换方法'),methods,F[k]?.Method||'Balanced','eqMethod()')+targetPick()+horizon()+choice('delay',L('Signal displacement','信号位移'),[-63,-21,0,5,21,63,126,252],0)+choice('grid',L('Origins','观测频率'),[['M',L('Month-end','月末')],['W',L('Week-end','周末')],['D',L('Daily','日频')]],'M')+
 choice('regime',L('Growth / inflation','增长 / 通胀'),[['All',tr('All')],[0,L('Weak / low','弱 / 低')],[1,L('Weak / high','弱 / 高')],[2,L('Strong / low','强 / 低')],[3,L('Strong / high','强 / 高')]],'All')+
 choice('spacing',L('Sample','样本'),[['every',L('All pairs','全部')],['skip',L('Non-overlap','不重叠')]],'every')+range()+
 choice('align',L('Plot against','横轴'),[['Origin',L('Origin','预测起点')],['End',L('Realization','实现日')]],'Origin')+choice('bins',L('Groups','分组'),[3,5],5)+choice('length',L('Rolling obs.','滚动观测数'),[24,36,60,120,252],60)+choice('smooth',L('Local means','分段均值'),['On','Off'],'On')+
 choice('event',L('Event rule','事件定义'),[['up',L('Cross above zero','上穿零')],['down',L('Cross below zero','下穿零')],['turn',L('Rise to decline','由升转降')],['tail',L('Enter top decile','进入最高十分位')]],'up'),()=>{
 let k=val('signal'),t=val('target'),h=H(),d=+val('delay'),xf=F[k],u=unit(t),xu=X[k]?.Unit||score,yn=targetName(t)+' · '+u,xx=fLabel(k)+' · '+xu;
 $('mth').disabled=!xf;
 if(!xf&&!X[k]&&k!=='Custom')return write(call(L('Choose a listed series ID.','请选择现有编号。')));
 let rows=sample(k,t,h,d),i=ar(rows,'i'),x=ar(rows,'x'),y=ar(rows,'y'),s=stats(rows,h),tx=ar(rows,val('align')),axisDate=val('align')==='Origin'?L('Origin t','起点 t'):L('Realization t+h','实现日 t+h'),roll=+val('length');
 note(i,k+' · '+yn+' · h='+h+' · d='+d+' · '+val('grid')+' · '+L('Origin sample','起点样本'));
 let lead=call('<b>'+xx+' → '+yn+'</b> · '+L('Realized forward outcomes are known only later. ','前瞻结果是事后实现值。')+(d<0?'<b>'+L('Negative displacement uses a future signal.','负位移含未来信息。')+'</b>':'')+(s.Disjoint<20?L(' Fewer than 20 non-overlapping windows. Treat as exploratory.',' 不重叠窗口少于20个，仅作探索。'):'')+' '+(xf?button(L('Construction','查看构建'),"jump('"+k+"',3)"):X[k]?button(L('Definition','查看定义'),"jump('"+k+"',1)"):''));
 let info=detail(L('Definitions, regimes and inference','口径、环境与推断'),equityNotes+'<p>'+L('LongState uses prior-window normalized real activity and inflation from Phase IV. Hold the last known month-end regime for at most 24 sessions. HAC intervals are approximate 95% normal bands with a Bartlett kernel reaching zero at 2h trading sessions. Repeated daily marks, structural breaks and research selection limit inference. Non-overlap counts greedily space origins by h.','采用 Phase IV 的 LongState 实体活动与物价分组，最近月末环境最多延用24个交易日。95%区间为近似正态 HAC，Bartlett 核在2h交易日衰减至零。日频重复值、结构变化和探索选择都会影响推断。不重叠数从首个起点开始至少间隔 h。')+'</p>');
 if(rows.length<3&&sub!==2)return write(lead+call(insufficient)+info);
 let top=lead+metrics([[L('Pairs / spaced','样本 / 不重叠'),s.N+' / '+s.Disjoint,s.First?s.First+' – '+s.Last:'—'],['Pearson r',fmt(s.Pearson,3),xx],['Spearman ρ',fmt(s.Spearman,3),yn],[L('Slope','斜率'),fmt(s.Beta,4),'95% HAC ['+fmt(s.Low,4)+', '+fmt(s.High,4)+']']])+info;
 if(sub===0){
 let b=qdata(rows,+val('bins'),h),ls=ar(b,'Group'),gx=quant(x,0),hx=quant(x,1),marks=[{...scatter(x,y,ar(rows,'Origin')),name:L('Pairs','样本')}];
 if(good(s.Beta))marks.push(line([gx,hx],[s.Alpha+s.Beta*gx,s.Alpha+s.Beta*hx],'OLS',terra));
 if(val('smooth')==='On'){let ordered=rows.slice().sort((a,b)=>a.x-b.x),p=Math.max(4,Math.ceil(x.length/14)),means=[];for(let j=0;j<ordered.length;j+=p){let v=ordered.slice(j,j+p);means.push([mean(ar(v,'x')),mean(ar(v,'y'))])}marks.push(line(ar(means,0),ar(means,1),L('Local means','分段均值'),purple,2,{mode:'lines+markers'}))}
 write(top+chart('aligned',xx+' / '+yn,L('Signal above, subsequent realized change below. Both use the selected alignment. Zoom along the shared date axis.','上为信号，下为随后实际变化，两者共享所选日期口径，可联动缩放。'),490)+
 grid(chart('scatter',L('Linear fit and local means','线性关系与分段均值'),L('Each dot is an origin. Equal-count local bins reveal curvature. Lines are descriptive.','每个点为一个起点。按排序等量切段显示局部均值，拟合仅作描述。'),375),chart('qmean',L('From low to high readings','从低值到高值'),L('Full selected sample midranks, ties kept together. Mean with 95% HAC interval and median. Empty bins are possible.','所选全样本中位秩分组，相同值同组。均值配95% HAC 区间，并列中位数。可能有空组。'),375))+
 grid(chart('boxes',L('Outcome distributions','各组分布'),L('Boxes show the middle half of each group. Check whether outliers drive the spread.','箱体为组内中间50%的观测，检查极值影响。')),card(L('Group evidence','分组证据'),table(b,['Group','N','Disjoint','Mean','Median','Low','High']),L('Group spacing is calculated separately. Missing intervals have too little evidence.','组内单独计算不重叠样本，观测不足时不显示区间。')))+detail(L('Export paired observations','导出成对样本'),table(rows,['Signal','Origin','End','x','y'])));
 plot('aligned',[line(tx,x,k,jade),line(tx,y,targetName(t),navy,1.6,{yaxis:'y2'})],{hovermode:'x unified',xaxis:{...title(axisDate),anchor:'y2'},yaxis:{...title(xu),domain:[.57,1]},yaxis2:{...title(u),domain:[0,.44],gridcolor:'#e5edef'}});plot('scatter',marks,axis(xx,yn));
 plot('qmean',[{...bar(ls,ar(b,'Mean'),tr('Mean'),jade),error_y:{type:'data',array:b.map(v=>v.High-v.Mean)}},line(ls,ar(b,'Median'),tr('Median'),terra,2,{mode:'markers+lines'})],axis(k,yn));plot('boxes',b.map((v,j)=>({type:'box',y:v.y,name:v.Group,marker:{color:colors[j]}})),{showlegend:false,...axis(k,yn)})
 }else if(sub===1){
 let cuts=[1990,2008,2010,2020,2022,2024,2027],e=cuts.slice(1).map((v,j)=>({Era:cuts[j]+'–'+(v-1),...stats(rows.filter(r=>year(r.i)>=cuts[j]&&year(r.i)<v),h)})),hs=A.hs.map(v=>({H:v,...stats(sample(k,t,v,d),v)})),ds=[-63,-21,0,5,21,63,126,252].map(v=>({D:v,...stats(sample(k,t,h,v),h)}));
 write(top+chart('rolling',L('Rolling relationship','滚动相关')+' · '+roll,L('Window ends on the last displayed date and counts selected observations. Empty when too short.','按所选样本的观测数滚动，日期为窗口末端，样本不足时为空。'))+
 grid(chart('horizons',L('Change outcome length','改变持有期')+' · d='+d,L('Fix the signal displacement. Columns change the outcome window in sessions.','信号位移固定，横轴改变目标长度，单位为交易日。')),chart('lags',L('Change signal timing','改变信号时点')+' · h='+h,L('Positive uses an older signal. Negative uses later information and is retrospective only.','正数用较早的信号，负数会用未来数据，仅作回顾。')))+
 chart('eras',L('Does the sign survive across episodes?','分时期方向是否一致'),L('Origins grouped by calendar year. Small samples are especially fragile.','按起点年份分组，小样本尤其不稳定。'))+grid(card(L('Horizon support','期限样本'),table(hs)),card(L('Displacement support','位移样本'),table(ds)))+card(L('Period detail','时期明细'),table(e)));
 plot('rolling',[line(tx,rolling(x,y,roll),'Pearson',jade),line(tx,rolling(x,y,roll,true),'Spearman',terra)],{xaxis:title(axisDate),yaxis:{range:[-1,1],...title('r / ρ')}});
 for(let [id,r,col] of [['horizons',hs,'H'],['lags',ds,'D'],['eras',e,'Era']])plot(id,['Pearson','Spearman'].map((k,j)=>bar(ar(r,col).map(String),ar(r,k),k,colors[j])),{xaxis:{type:'category',...title(col)},yaxis:{range:[-1,1],...title('r / ρ')}})
 }else if(sub===2){
 let q=xf?A.hs.map(n=>fits[k+'|'+t+'|'+n]).filter(Boolean):[];
 if(!q.length)return write(lead+call(L('Historical tests cover the 234 stored factors against Price, EPS and P/E. Other combinations are descriptive.','历史回测仅覆盖234个预存因子与价格、EPS、P/E。其他组合仅作描述。')));
 stampText=L('Historical OOS · all valid completed monthly origins through ','历史样本外 · 全部有效月末起点，截至 ')+A.through+' · '+k+' · '+targetName(t);
 write(lead+call(L('This fixed annual walk-forward replay is independent of display filters. No displacement or regime filter. Require 36 training outcomes settled before January. Compare single-factor OLS with the same training mean. The archive has been explored. This is historical evidence.','独立固定回测不随展示筛选变化。全部月末、无位移、不分环境。每年一月前至少36个已实现的训练结果，单因子 OLS 对照同样本训练均值。历史样本已经多次研究。'))+
 chart('oos',L('Does adding the factor reduce forecast error?','单因子是否降低预测误差'),L('MSE skill = 100 × (1 − model MSE / mean benchmark MSE). Higher is better.','MSE 改善 = 100 × (1 − 模型均方误差 / 训练均值基准均方误差)，越高越好。'))+card(L('Dependence-aware uncertainty','考虑重叠的区间'),table(q),L('Low and High bound benchmark minus model squared loss in squared percentage points. Holm spans all eligible comparisons. Insufficient history leaves the interval blank.','Low、High 为基准减模型平方损失差的95%区间，单位为百分点平方。Holm 覆盖所有合格检验，证据不足留空。')));
 plot('oos',[bar(ar(q,'H').map(String),ar(q,'Skill'))],{xaxis:{type:'category',...title('h')},yaxis:title(tr('Skill'))})
 }else eventView(k,t,h,d,lead+info,yn)
 },L(['Paired outcomes','Cycles & horizons','Historical validation','Events'],['历史配对','周期与期限','样本外验证','事件研究']))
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
 let defn=L('Compare consecutive eligible origins before spacing. Crosses start at ≤0 or ≥0. A turn requires a strict rise then a strict decline. Tail entry exceeds the prior 90th percentile over up to 120 eligible readings, minimum 60. Keep the first event and wait h sessions.','按相邻合格起点识别事件，再强制间隔 h 个交易日。穿越从≤0或≥0出发。转折要求先严格上升再严格下降。尾部事件首次超过此前最多120个、至少60个读数的90分位。');
 if(!hits.length)return write(top+call(defn+' '+insufficient));
 let x=Array.from({length:h+1},(_,j)=>j),ys=hits.map(r=>x.map(v=>change(t,r.i,v)));
 write(top+call(defn)+chart('paths',L('Event paths','逐次事件路径')+' · '+hits.length,L('One path per event from day zero. The thick line is the pointwise median. Use the legend to inspect episodes.','从事件日起逐笔计算累计变动，粗线为逐日中位数。点击图例可对照单次事件。'),495)+card(L('Episode ledger','事件明细'),table(hits,['Signal','Origin','End','x','y'])));
 plot('paths',[...ys.map((y,j)=>line(x,y,hits[j].Origin,colors[j%colors.length],1,{opacity:.48})),line(x,x.map((_,j)=>quant(valid(ys.map(y=>y[j])))),tr('Median'),navy,3)],axis(L('Sessions from event','距事件交易日'),yn))
}
