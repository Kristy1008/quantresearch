D.regimes.push(...D.history_regimes);
for(let v of D.history_dates)D.sector_windows.push(Object.assign(Object.create(D.history_pairs[v.Pair]),v));
D.sector_stats.push(...D.history_stats);
for(let m of A.longmethods){
let a=D.history_regimes.filter(v=>v.Method===m),runs=uniq(ar(a,'Episode')).map(e=>a.filter(v=>v.Episode===e).length);
D.regime_stats.push({Method:m,First:a[0].Date,Through:a.at(-1).Date,N:a.length,Runs:runs.length,Switch:(runs.length-1)/(a.length-1),Median:quant(runs),Longest:Math.max(...runs),Latest:a.at(-1).Code,Growth:a.at(-1).Growth,Inflation:a.at(-1).Inflation})}
const histMethods=new Set(A.longmethods);
const longMethodDesc=m=>m==='Payroll'?L('Three-month payroll growth ≥ 0% and three-month CPI growth ≥ 0.6192% (2.5% annual equivalent). Both use as-of vintages.','非农三个月增长 ≥ 0%，CPI 三个月增长 ≥ 0.6192%（年化 2.5% 的等效阈值），取当时可见版本。'):m==='LongState'||m==='LongMomentum'?L('Long growth averages at least three YoY z-scores across production, real consumption, starts and payrolls. Inflation uses the CPI YoY z-score. Estimate each January on 36–120 earlier month-ends and clip to ±3.5. Both cutoffs are zero.','长历史增长为工业产出、实际消费、新屋开工、非农就业同比标准分的均值，至少三项有效。通胀用 CPI 同比标准分。每年初按此前 36–120 个可用月末估计，截尾 ±3.5，均以零为界。')+(m==='LongMomentum'?L(' Compare three months apart on the same annual scale.',' 动量为同版映射下三个月的变化。'):''):null;
function sectorHorizon(m,k,code,sample,except){
let a=H7.map(h=>sectorFilter(m,h,sample,except).filter(r=>r.Code===code&&good(r['Relative_'+k]))),z=sectorsList.map(s=>H7.map(h=>statsFor(sectorFilter(m,h,sample,except).filter(r=>r.Code===code),s)));
let eras=eraNames.slice(1),cyc=a.map(v=>eras.map((e,j)=>v.filter(p=>+p.Date.slice(0,4)>=XH.eras[j+1]&&+p.Date.slice(0,4)<XH.eras[j+2]))),cz=cyc.map(row=>row.map(q=>q.length?statsFor(q,k):null));
let b=a.map((r,i)=>{let vals=ar(r,'Relative_'+k),g=groupBy(r,'Episode'),v=g.map(x=>mean(ar(x,'Relative_'+k))),omit=v.length>1?v.map(y=>(sum(v)-y)/(v.length-1)):[null];
return {H:H7[i],N:r.length,Disjoint:spaced(r).length,Runs:g.length,Mean:mean(vals),Median:quant(vals),Win:mean(vals.map(p=>+(p>0))),RunMean:mean(v),LooMin:v.length>1?Math.min(...omit):null,LooMax:v.length>1?Math.max(...omit):null}});
stampText=regStamp(m)+tr(sample)+' · '+tr(except)+' · '+regNames(m)[code]+L(' · prices, descriptive',' · 价格，描述性');
write(call(methodDesc(m)+' '+statDef.Relative)+chart('sh',regNames(m)[code]+L(' · mean excess over SPX, pp',' · 平均超额，百分点'),L('For each horizon include only completed observations for each sector.','各期限仅纳入行业已兑现的记录。'),465)+
chart('shm',tr(k)+L(' · median and mean excess by horizon, pp',' · 各期限超额均值和中位数，百分点'),L('Horizon is measured from the classification close. Labels may change before exit.','以分类收盘为起点，期间环境可能已经变化。'))+
chart('shcy',tr(k)+L(' · calendar eras and horizons',' · 各历史阶段与期限'),L('Mean excess in pp by origin era. Parentheses show distinct episodes represented in each cell. Blank cells have no eligible observations.','按起点年份区分，均值为超额百分点。括号为该格涉及的阶段数，无合格记录时留空。'),362)+card(tr(k)+' · '+tr(sample),table(b),L('Runs count separate episodes. Disjoint counts are for spaced forward observations. Leave-one-out values drop one entire episode and weight remaining runs equally.','阶段数按连续环境计数，非重叠数按收益窗口计数。逐段剔除整段后对其余阶段等权。')));
heat('sh',H7.map(mo),sectorsList.map(tr),z,Math.max(1,...z.flat().map(Math.abs)));
heat('shcy',eras,H7.map(mo),cz,10,cyc.map((row,j)=>row.map((v,i)=>v.length?fmt(cz[j][i])+' ('+uniq(ar(v,'Episode')).length+')':'')));
plot('shm',['Mean','Median','RunMean'].map((key,j)=>line(H7.map(mo),ar(b,key),tr(key),[navy,jade,amber][j],2,{mode:'lines+markers'})))}
const methodsList=[...A.longmethods,'State','Momentum','Observable','Band','Confirm','BE','CoreCPI','SixMonth','CitiPair','Weekly'],codes=[0,1,2,3],rs=k=>D.regimes.filter(v=>v.Method===k),isSimple=k=>['Observable','CoreCPI','CoreHistory','ISMHistory'].includes(k),isNews=k=>['BE','CitiPair','BEHistory','CitiHistory'].includes(k),isMom=k=>['Momentum','SixMonth','LongMomentum'].includes(k),
regNames=(m)=>isMom(m)?L(['Slower · cooling','Slower · heating','Faster · cooling','Faster · heating'],['放缓 · 降温','放缓 · 升温','加速 · 降温','加速 · 升温']):isNews(m)?L(['G− I−','G− I+','G+ I−','G+ I+'],['增长负 · 物价负','增长负 · 物价正','增长正 · 物价负','增长正 · 物价正']):L(['Weak · low','Weak · high','Strong · low','Strong · high'],['增长弱 · 通胀低','增长弱 · 通胀高','增长强 · 通胀低','增长强 · 通胀高']),
freq=m=>m==='Weekly'?L('Week-end','周末'):L('Month-end','月末'),
methodDesc=m=>longMethodDesc(m)||(isSimple(m)?'ISM '+L('manufacturing ≥ 50 and ','制造业 ≥ 50 与 ')+(['CoreCPI','CoreHistory'].includes(m)?L('core CPI','核心 CPI'):'CPI')+L(' YoY ≥ 2.5%. A descriptive split in inflation, sensitive to the chosen cutoff.',' 同比 ≥ 2.5%。这是描述性分割点，对阈值选择敏感。'):isNews(m)?tr(m)+L(' · growth and inflation surprises relative to zero. These measure news against expectations.',' · 增长及通胀意外以零为界，衡量相对预期的消息。')+(['CitiPair','CitiHistory'].includes(m)?L(' Citi US overall proxy plus the extra 31-day lagged inflation series.',' 采用花旗美国总体意外代理增长，通胀意外额外滞后 31 天。'):''):isMom(m)?(m==='Momentum'?3:6)+L('-month changes in growth and inflation scores. Both endpoints use the same current-year map. A rise from a low level can count as acceleration.',' 个月增长与通胀分数变化，同一年度版本计算两端。低位回升也属于加速。'):L('Growth = average of activity, consumption, housing and labor scores. Inflation = price block. Both split at zero.','增长为活动、消费、住房、就业四组分数的平均，通胀为物价组分数。两者均以零为界。')+(m==='Band'?L(' Each axis keeps its last sign for |score| < 0.20.',' 各轴绝对值低于 0.20 时沿用上次符号。'):m==='Confirm'?L(' Require two consecutive identical raw pairs. Date the change on confirmation.',' 连续两期原始分类相同才切换，生效日为确认日。'):'')),
regMenu=()=>choice('method',L('Regime method','环境定义'),methodsList,'LongState'),regStamp=m=>tr(m)+' · '+freq(m)+' · '+rangeTxt()+' · ',
regKey=m=>regNames(m).map((t,i)=>'<b style="color:'+regColors[i]+'">● '+t+'</b>').join('　'),
groupBy=(r,k)=>Array.from(new Set(ar(r,k))).map(n=>r.filter(v=>v[k]===n)),
shade=(m,start,end)=>{let t=rs(m).filter(v=>v.Entry);return t.map((v,i)=>({type:'rect',xref:'x',yref:'paper',x0:v.Date<start?start:v.Date,x1:t[i+1]?.Date<end?t[i+1].Date:end,y0:0,y1:1,fillcolor:regColors[v.Code],opacity:.15,line:{width:0},layer:'below'})).filter(v=>v.x0<v.x1)},
rule=(v,vertical=false,c=navy)=>({type:'line',xref:vertical?'x':'paper',yref:vertical?'paper':'y',x0:vertical?v:0,x1:vertical?v:1,y0:vertical?0:v,y1:vertical?1:v,line:{dash:'dot',width:1,color:c}}),
lastBefore=(a,d)=>a.findLast(v=>v.Date<=d),regSub=L(['Read the cycle','Inputs','Persistence & switches','Agreement'],['历史环境','输入与构建','持续与切换','定义一致性']);
function regimes(){
setup(L('State, direction and surprise','宏观水平、动量与意外'),L('State locates the economy relative to its own history. Momentum describes the change. Surprise measures news against expectations. These labels can disagree on the same day.','状态衡量经济相对自身历史的位置，动量反映其变化，意外衡量实际数据与预期的差别。同一天三种口径可以不同。'),
section('rmethod',regMenu())+section('rdate',date('inspect',L('Inspect close','观察日期'),A.through))+range(),()=>{
visible('rmethod',sub!==3);visible('rdate',sub<2);
let m=val('method'),r=rs(m).filter(v=>inside(v.Date)),s=lastBefore(r,val('inspect'))||r[0],labels=regNames(m),simple=isSimple(m),x=ar(r,'Date'),ux=m==='Payroll'?'%':simple?'ISM':isNews(m)?L('index pts','指数点'):L('score','分数'),uy=simple?'%':ux;
stampText=regStamp(m)+L('descriptive · labels apply from the observed close','描述性 · 从识别收盘起生效');
if(sub===3){
let a=methodsList.map(k=>rs(k)),months=XH.months.map(i=>({Date:dates[i]})).filter(v=>inside(v.Date)),z=a.map(p=>a.map(q=>{let latest=(a,d)=>{let r=lastBefore(a,d);return r&&(r.Method==='Weekly'||r.Date===d)?r:null};let rows=months.map(v=>[latest(p,v.Date),latest(q,v.Date)]).filter(vals=>vals.every(Boolean));return mean(rows.map(([i,j])=>+(i.Code===j.Code)))}));
stampText=rangeTxt()+L(' · descriptive · last known label at common monthly closes',' · 描述性 · 共同月末已知分类');
write(chart('agree',L('How often do two methods agree?','两种方法判断一致的频率'),L('Read across methods. A pair matches only when both signs agree. Weekly uses the last completed week. Common coverage varies.','每对方法须两个符号都一致。周度取上个完整周，覆盖期随方法而异。'),650)+card(L('Full coverage · fixed method audit','固定全期 · 方法核对'),table(D.regime_stats,['Method','First','Through','N','Runs','Switch','Median','Longest','Growth','Inflation','Latest']),L('Median and longest in observations. Codes 0–3 follow the legend order. Unavailable inputs skip the evaluation.','中位与最长持续期按观测数计。编码 0 到 3 依图例顺序。缺失输入的日期不分类。')));
heat('agree',methodsList.map(tr),methodsList.map(tr),z,.5,z.map(row=>row.map(pct)),.5);return
}
if(!s)return empty();
let ribbon=call(methodDesc(m)+'<br>'+regKey(m)),box=metrics([[L('Evaluation','有效时点'),s.Date,freq(m)],[tr('Growth'),fmt(s.Growth,4),ux+' · ≥ '+s.Gcut],[tr('Inflation'),fmt(s.Inflation,4),uy+' · ≥ '+s.Icut],[L('Assigned','最终分类'),labels[s.Code],tr('Raw')+' · '+labels[s.Raw]]]);
let full=rs(m),runs=groupBy(r,'Episode'),turns=runs.map(w=>{let f=w[0],last=w.at(-1),next=full.find(v=>v.Episode===f.Episode+1);return {Episode:f.Episode,Regime:labels[f.Code],Start:f.Date,Through:last.Date,End:next?.Date,N:w.length,Censored:!f.Entry||f.Episode===1||!next||!inside(next.Date)}});
if(sub===0){
let t=dates.filter(inside);
let cross=D.calendar_labels.find(row=>row.Method===m&&row.Date===s.Date);
write(box+ribbon+(cross?call(L('Later-calendar sensitivity · growth ','较晚日期敏感度 · 增长 ')+fmt(cross.Growth,5)+' · '+tr('Inflation')+' '+fmt(cross.Inflation,5)+' → '+labels[cross.Delayed]+(cross.Delayed!==s.Code?L(' · classification changes. Advance releases support the original dates. See the appendix.',' · 分类翻转，已查证的初报支持原日期，详见附录。'):L(' · unchanged.',' · 分类不变。'))):'')+grid(chart('quad',L('Growth (x) and inflation (y)','增长（横轴）与通胀（纵轴）'),L('Diamond = inspected close on or before selected date, bounded by the visible range. Colors show assigned states.','菱形为筛选区间内最接近指定日且已知的时点，颜色表示最终分类。'),380),chart('timeline',L('Which environment was observable?','当时可识别的环境'),L('One point per valid close. Moves are dated without backfilling the preceding month.','每个有效收盘一个点，切换不会回填至上个月。'),380))+
chart('regprice',L('SPX price index · regime known at the close','标普价格指数 · 按收盘已知环境着色'),L('Daily points, no dividends. Shading carries forward until a new confirmed label. The price history starts in 1990.','日频点位，不含股息。底色沿用至下一次确认切换。价格样本始于 1990 年。'),375)+detail(L('Inspect every classification','核对每期分类'),table(r)));
function byCode(axis){return codes.map(i=>{let a=r.filter(v=>v.Code===i);return {...scatter(ar(a,axis?'Growth':'Date'),ar(a,axis?'Inflation':'Code'),a.map(v=>v.Date+' · '+fmt(v.Growth,4)+' / '+fmt(v.Inflation,4)),regColors[i]),name:labels[i]}})}
plot('quad',[...byCode(true),{...scatter([s.Growth],[s.Inflation],[s.Date]),name:s.Date,marker:{size:13,symbol:'diamond',color:navy}}],{shapes:[rule(s.Gcut,true),rule(s.Icut)],xaxis:title(ux),yaxis:title(uy)});
plot('timeline',byCode(false),{yaxis:{tickvals:codes,ticktext:labels},showlegend:false});
plot('regprice',[line(t,t.map(d=>at('Price',d)),tr('Price'),navy)],{shapes:shade(m,t[0],t.at(-1))});return
}
if(sub===1){
if(histMethods.has(m)){
let monthly=D.history_maps.filter(v=>v.Year===+s.Date.slice(0,4)).map(a=>{let q=at(a.Feature,s.Date);return {...a,Current:q,Z:good(q)?Math.max(-3.5,Math.min(3.5,(q-a.Center)/a.Scale)):null}});
write(box+ribbon+grid(...['Growth','Inflation'].map((k,i)=>chart('selected'+k,tr(m)+' · '+tr(k)+' · '+(i?uy:ux),L('Dashed line is the cutoff.','虚线为阈值。'))))+
grid(...['LongState','LongMomentum'].map(k=>chart('common'+k,tr(k),L('Historical z-score or three-month change. Zero is the split.','历史标准分或三个月变化。以零为界。'))))+
card(L('Long-state input audit · ','长历史状态输入 · ')+s.Date,table(monthly),L('Four-block average plus CPI. This table is a long-state reference even when a different definition is selected.','四组均值与 CPI。此表始终为长历史状态参照，其他分类定义见上。')));
for(let k of ['Growth','Inflation'])plot('selected'+k,[line(x,ar(r,k),tr(k),k==='Growth'?jade:terra)],{shapes:[rule(k==='Growth'?s.Gcut:s.Icut)]});
for(let k of ['LongState','LongMomentum']){let a=rs(k).filter(v=>inside(v.Date));plot('common'+k,['Growth','Inflation'].map((f,j)=>line(ar(a,'Date'),ar(a,f),tr(f),j?terra:jade)),{shapes:[rule(0)]})}return}
let blocks=['S_Activity','S_Consumption','S_Housing','S_Labor','S_Inflation'],sdata=blocks.map((k,j)=>({Feature:k,Value:at(k,s.Date),Weight:j===4?1:.25,Contribution:at(k,s.Date)*(j===4?1:.25)}));
write(box+ribbon+grid(...['Growth','Inflation'].map((k,i)=>chart('selected'+k,tr(m)+' · '+tr(k)+' · '+(i?uy:ux),L('Dashed boundaries give the decision rule.','虚线为分类边界。'))))+
grid(...['State','Momentum'].map(k=>chart('common'+k,tr(k)+L(' · growth and inflation',' · 增长与通胀'),L('Fixed monthly reference, zero threshold. Momentum uses the last three months.','固定月末参照，零阈值。动量为过去三个月变化。'))))+
card(L('Rebuild the underlying state · ','重建底层状态 · ')+s.Date,table(sdata),L('The first four contributions sum to growth. The last is inflation. Each annual Phase I map uses up to 120 previous monthly observations. Standardize inputs, clip at ±3.5, orient signs, subtract clipped means, equal weight and scale each block to unit training variance. Missing standardized values enter at zero before orientation.','前四项合计为增长，末项为通胀。每年采用一期之前最多 120 个月的估计，标准化后截尾至 ±3.5，调整方向，减去截尾后均值，等权合成后按训练方差缩放。缺失标准值在方向调整前填零。')+link(6)));
for(let k of ['Growth','Inflation']){let h=k==='Growth'?s.Gcut:s.Icut;plot('selected'+k,[line(x,ar(r,k),tr(k),k==='Growth'?jade:terra)],{shapes:m==='Band'?[rule(-.2),rule(.2)]:[rule(h)]})}
for(let k of ['State','Momentum']){let a=rs(k).filter(v=>inside(v.Date));plot('common'+k,['Growth','Inflation'].map((f,j)=>line(ar(a,'Date'),ar(a,f),tr(f),j?terra:jade)),{shapes:[rule(0)]})}return
}
let z=codes.map(i=>codes.map(j=>r.slice(1).filter((v,l)=>v.Code===j&&r[l].Code===i).length)),normZ=z.map(a=>a.map(v=>v/sum(a)));
write(ribbon+metrics([[L('Closes','期数'),r.length,freq(m)],[L('Runs','阶段数'),runs.length,L('Includes partial runs','含截断阶段')],[L('Median duration','持续期中位数'),fmt(quant(ar(turns,'N')),1),freq(m)],[tr('Switch'),pct((turns.length-1)/(r.length-1)),L('All adjacent pairs','全部相邻期')]])+
grid(chart('duration',L('Duration in observations · episode counts','按观测期数统计阶段分布'),L('Boundaries truncate the first and last visible runs.','显示范围会截断首尾阶段。'),365),chart('trans',L('From row to column · next observation','由行到列 · 下一期'),L('Frequency within each row, including unchanged periods.','行内频率，包含状态未变时期。'),365))+
card(L('Visible episode ledger','区间阶段记录'),table(turns),L('Start and Through are visible observations. End is the next switch in the full archive where known.','开始及截至为区间内观测，结束列为档案中已知的下一切换日。')));
plot('duration',codes.map(i=>({type:'histogram',name:labels[i],x:turns.filter(a=>a.Regime===labels[i]).map(a=>a.N),marker:{color:regColors[i]},xbins:{size:1}})),{barmode:'stack'});
heat('trans',labels,labels,normZ,.5,normZ.map((row,i)=>row.map((v,j)=>pct(v)+' · '+z[i][j])),.5)
},regSub)}

const sectorsList=A.sectors,statDef={
Relative:L('Mean of sector price return minus SPX price return, percentage points.','行业价格回报减标普价格回报，取均值，单位百分点。'),
Median:L('Median sector minus SPX price return in percentage points.','行业价格回报减标普价格回报，取中位数，单位百分点。'),
Absolute:L('Mean sector price return, %.','行业价格收益率均值，%。'),
Wealth:L('Mean of 100 × [(1 + sector return) / (1 + SPX return) − 1], %.','相对财富平均变化 = 100 × [(1 + 行业收益)/(1 + 标普收益) − 1]，%。'),
Beta:L('Sector minus lagged beta × SPX, pp. Beta uses 252 prior daily changes with at least 220 observations.','行业减滞后贝塔乘标普，百分点。贝塔用之前 252 日中至少 220 次日变化。'),
Drift:L('Sector excess less past average excess in pp. Use month-end windows of matching duration completed before each origin since 1997.','行业超额减此前历史平均超额，百分点。自 1997 年起使用起点前已兑现的相同期限月末窗口。'),
Win:L('Share with positive arithmetic price excess, %.','算术价格超额为正的比例，%。'),
Runs:L('Distinct regime episodes represented in the visible sample. Outcomes can still overlap.','可见样本中的不重复阶段数，收益窗口仍可能重叠。')};
function statsFor(r,k,field='Relative'){r=r.filter(v=>good(v['Relative_'+k]));let a=valid(ar(r,(field==='Median'||field==='Win'?'Relative':field)+'_'+k));return !r.length?null:field==='Runs'?uniq(ar(r,'Episode')).length:!a.length?null:field==='Median'?quant(a):field==='Win'?100*a.filter(v=>v>0).length/a.length:mean(a)}
function sectorFilter(m,h,sample,exclude){
let r=D.sector_windows.filter(v=>v.Method===m&&v.H===h&&inside(v.Date)&&(sample==='Entry'?v.Entry&&good(v.Previous):sample==='Stay'?!v.Entry:true));
if(exclude==='ExShock')r=r.filter(v=>v.End<'2020'||v.Date>='2022');if(exclude==='Ex2022')r=r.filter(v=>v.End<'2022'||v.Date>='2023');
if(exclude==='Spaced'){let prev={};r=r.filter(v=>{if(v.Date<(prev[v.Code]||''))return false;prev[v.Code]=v.End;return true})}return r}
const secSub=L(['Heatmap','Distribution & episodes','Wealth','Transition study','Rank stability','Definition sensitivity','EPS and P/E','Prediction test','Sector horizons'],['回报热力图','分布与各阶段','相对财富','切换事件','排名稳定性','定义敏感性','盈利与估值','预测检验','行业期限']);
function sector(){
setup(L('Sector behavior across the cycle','不同宏观环境下的行业表现'),L('All eleven GICS sector price indices against SPX. Dividends are excluded throughout. Use the episode count to judge replication. Thin groups can look compelling by chance.','11 个 GICS 行业价格指数与标普比较，全程不含股息。阶段数用于判断可重复性，样本稀少时极端表现可能来自偶然。'),
section('meth',regMenu())+section('ss',choice('sector',tr('Sector'),sectorsList,'Energy'))+section('cs',choice('comp',L('Compare','比较'),['—',...sectorsList,'All'],'Tech'))+
section('hm',choice('field',L('Heatmap statistic','热力指标'),Object.keys(statDef)))+section('sam',choice('sample',L('Clock','计时方式'),['Entry','Stay','All','During']))+
section('hbox',horizon())+section('previous',choice('prev',L('From','从'),['All',...codes.map(i=>[i,regNames('State')[i]])]))+section('cg',choice('code',L('Regime','宏观环境'),codes.map(i=>[i,regNames('State')[i]]),1))+
section('ex',choice('exclude',L('Robustness','稳健性'),['All','ExShock','Ex2022','Spaced']))+range(),()=>{
let m=val('method'),k=val('sector'),code=+val('code'),sample=sub===3||(sub===8&&val('sample')==='During')?'Entry':val('sample'),h=sample==='During'?0:H(),label=regNames(m),field=val('field'),except=val('exclude'),rel='Relative_'+k;
for(let [id,on] of Object.entries({meth:sub!==5,ss:![0,4].includes(sub),cs:sub===2,hm:sub===0,sam:[0,1,4,5,6,8].includes(sub),hbox:h&&![2,7,8].includes(sub),previous:sub===3,cg:[1,3,4,6,8].includes(sub),ex:![2,7].includes(sub)}))visible(id,on);
for(let id of ['prev','code'])Array.from($(id).options).forEach(el=>{if(el.value!=='All')el.textContent=label[+el.value]});
$('sample').querySelector('option[value=During]').disabled=sub===8;if(sub===8){$('sample').value=sample;return sectorHorizon(m,k,code,sample,except)}
let data=key=>sectorFilter(key,h,sample,except).filter(v=>[0,4].includes(sub)||good(v[rel])),r=data(m),byCode=i=>r.filter(v=>v.Code===i),a=byCode(code),g=groupBy(a,'Episode'),v=ar(a,rel),means=g.map(b=>mean(ar(b,rel))),clock=h?h+L(' sessions after ',' 个交易日 · ')+tr(sample):L('Entry to next switch, excluding first and last runs','进入至切换，不含首末截断阶段'),
modeNote=sample==='Entry'?L('First close of each new run after the initial label.','初始状态之后每个新阶段的首次收盘。'):sample==='Stay'?L('Subsequent observations within an existing run.','阶段内延续观测。'):sample==='During'?L('Duration varies and becomes known only after exit.','期限不固定，离开后方可知。'):L('Every eligible close, including the first label.','全部有效收盘，含首次分类。');
stampText=regStamp(m)+clock+' · '+tr(except)+L(' · descriptive · filter by origin · price only',' · 描述性 · 按起点筛选 · 仅价格');
let intro=call(methodDesc(m)+' '+modeNote+' '+L('Dates filter origins. Spaced removes overlaps within each label.','日期筛选起点，非重叠选项按每个类别分别剔除重叠。')+' '+regKey(m));
if(sub===2){
 let t=dates.filter(inside),keys=val('comp')==='All'?sectorsList:uniq([k,val('comp')]).filter(v=>v!=='—');if(!t.length)return empty();
 stampText=regStamp(m)+L('Daily relative wealth · price only · descriptive','日频相对财富 · 不含股息 · 描述性');
 write(call(methodDesc(m)+'<br>'+regKey(m))+chart('wealth',L('Relative wealth · 100 at the first visible close','相对财富 · 首个可见收盘归一为 100'),L('Sector price divided by SPX, rebased to 100 on its first available visible close. A rising line means outperformance. Choose All and toggle legend entries to compare any set.','行业价格除以标普，在各自首个可见收盘归一至 100。上升表示跑赢。选择全部后点击图例可比较任意组合。'),535));
 plot('wealth',keys.map((s,i)=>{let u=t.filter(d=>good(at('P_'+s,d))),f=d=>at('P_'+s,d)/at('Price',d);return line(u,u.map(d=>100*f(d)/f(u[0])),tr(s),colors[i%colors.length])}),{shapes:[rule(100),...shade(m,t[0],t.at(-1))]});return
}
if(sub===7&&histMethods.has(m)){
let z=D.history_metrics.filter(v=>v.Target===k&&v.Window==='Expanding'&&v.Model==='Screen'&&v.Sample==='Max');
write(call(L('Expanded forecasts use training-only signals for each sector. The original regime-conditioned 63-session study is available by selecting State or Momentum.','扩展研究为各行业分别筛选信号。切换到原状态或动量方法可查看既有 63 日按环境预测研究。'))+
card(tr(k)+' · '+L('all periods · fixed expanding comparison','全期固定扩展窗口'),table(z,['H','First','N','Disjoint','BaseRMSE','RMSE','Skill','Spaced','Low','High']))+
'<button class="link" onclick="launcher(val(\'sector\'),63)"> '+L('See all horizons and windows','查看各期限和窗口')+' ↗</button>');return}
if(sub===7){
stampText=regStamp(m)+L('63-session forecasts · monthly origins · chart by realization date','63 个交易日预测 · 月末起点 · 按兑现日展示');
let pred=D.sector_predictions.filter(v=>v.Method===m&&v.Sector===k&&inside(v.Date));
write(call(L('At each month-end, average only earlier matured returns under the same label. Shrink toward prior sector drift with 12 pseudo-observations. A regime that describes past winners may still lose against that simple benchmark.','每个月末仅平均此前已兑现的同类回报，加入 12 个历史行业趋势伪观测做收缩。能描述过往赢家的分类也可能无法改善基准。'))+
(pred.length?chart('predict',tr(k)+L(' minus SPX · 63-session excess, pp',' 减标普 · 63 日超额，百分点'),methodDesc(m),370)+detail(L('Prediction history','预测历史'),table(pred)):call(L('Choose a monthly method and origins after 2015.','请选月度方法及 2016 年起的日期。')))+
card(L('All 11 sectors · fixed common history','11 个行业 · 固定共同历史'),table(D.sector_prediction_scores),L('Average squared errors within each date first. Positive = % MSE reduction vs prior drift or ISM and CPI. Low and High give a 95% six-month block interval vs drift. No interval excludes zero.','先在同日对行业取平均平方误差，正值为相对历史趋势或 ISM 与 CPI 的均方误差改善百分比。上下界来自相对趋势的六个月区块抽样 95% 区间。区间均含零。'))+
detail(L('Separate rotation null · full 63-session entries','独立轮移检验 · 全期 63 日入场'),L('Circularly rotate the entry dates over the available monthly windows. Compare drift-adjusted entry returns to their unconditional mean. No cell survives Holm correction across 176 tests. The null assumes exchangeability over time.','在可用月度窗口循环轮移入场日期，比较扣除趋势后入场表现与无条件均值。176 项经 Holm 校正后无一显著，轮移假定时间可交换。')+table(D.rotation)));
if(pred.length)plot('predict',['Actual','Drift','Forecast'].map((s,i)=>line(ar(pred,'End'),ar(pred,s),tr(s),[navy,amber,jade][i])));return
}
if(sub===5){
let sets=methodsList.map(data),z=sets.map(data=>codes.map(i=>statsFor(data.filter(j=>j.Code===i),k)));
stampText=rangeTxt()+' · '+clock+' · '+tr(except)+L(' · descriptive · price only · monthly except Weekly',' · 描述性 · 价格 · 周频方法之外为月末');
write(call(L('Columns identify the four sign pairs. The economic meaning changes with the row. Compare magnitude and direction with care.','列表示增长与通胀的符号组合，行对应不同经济含义，需谨慎比较大小和方向。')+' '+statDef.Relative)+chart('sensitivity',tr(k)+L(' · sensitivity of mean excess, pp',' · 平均超额对定义的敏感性，百分点'),L('Parentheses count distinct episodes.','括号为不同阶段数。'),475)+card(L('How to interpret each row','每行定义'),table(methodsList.map(s=>({Method:s,Definition:methodDesc(s)})))));
heat('sensitivity',['G− I−','G− I+','G+ I−','G+ I+'],methodsList.map(tr),z,Math.max(1,...z.flat().map(Math.abs)),z.map((row,j)=>row.map((v,i)=>fmt(v)+' ('+uniq(ar(sets[j].filter(x=>x.Code===i),'Episode')).length+')')));return
}
if(!r.length)return empty();
if(sub===0){
let z=sectorsList.map(s=>codes.map(i=>statsFor(byCode(i),s,field))),txt=z.map((row,j)=>row.map((p,i)=>fmt(p,field==='Runs'?0:2)+' · '+byCode(i).filter(v=>good(v[(['Median','Win','Runs'].includes(field)?'Relative':field)+'_'+sectorsList[j]])).length)),mid=field==='Win'?50:0;
write(call('<b>'+statDef[field]+'</b> '+modeNote+' '+methodDesc(m))+
chart('sectorHeat',tr(field)+' · '+clock,L('Each cell shows the statistic and eligible window count. Click a cell to inspect the underlying episodes. Dates filter origins. Entry and continuation use fixed horizons even if the label changes.','每格显示统计值及窗口数，单击查看各期记录。按起点筛选，进入和延续均按固定期限，途中切换也不截断。'),480)+
card(L('Exposure and sample depth','各类样本覆盖'),table(codes.map(i=>({Regime:label[i],N:byCode(i).length,Runs:uniq(ar(byCode(i),'Episode')).length,First:byCode(i)[0]?.Date,Through:byCode(i).at(-1)?.End}))),L('Return windows can overlap across episodes. Weekly labels contribute more origins. Relative pp and wealth % are different calculations.','不同阶段的回报窗口可能重叠，周频有更多起点。相对百分点与相对财富百分比的算法不同。')));
heat('sectorHeat',label,sectorsList.map(tr),z,field==='Win'?50:Math.max(.01,...z.flat().map(Math.abs)),txt,mid);
let el=$('sectorHeat');Plotly.restyle(el,{hovertemplate:'%{y} · %{x}<br>%{text}<br>'+tr(m)+' · '+clock+'<br>'+methodDesc(m)+'<extra></extra>'});
el.on('plotly_click',e=>{let p=e.points[0];$('sector').value=sectorsList.find(s=>tr(s)===p.y);$('code').value=label.indexOf(p.x);switchTab(1)});return
}
if(!a.length)return empty();
let focus=tr(k)+' · '+label[code],summ=metrics([[L('Origins / episodes','起点 / 阶段'),a.length+' / '+g.length,label[code]],[L('Mean / median · pp','均值 / 中位数 · 百分点'),fmt(mean(v))+' / '+fmt(quant(v)),tr(k)+' − SPX'],[L('Positive windows','跑赢占比'),pct(v.filter(x=>x>0).length/v.length),'σ = '+fmt(sd(v))+' pp'],[L('Positive episodes','正超额阶段占比'),pct(means.filter(x=>x>0).length/g.length),L('Mean per run ','各段等权 ')+fmt(mean(means))+' pp']]);
if(sub===1){
let omit=means.length>1?means.map(q=>(sum(means)-q)/(means.length-1)):[],full=D.sector_stats.find(q=>q.Method===m&&q.H===h&&q.Sample===sample&&q.Code===code&&q.Sector===k),er=g.map((b,j)=>({Episode:b[0].Episode,Start:b[0].Date,Through:b.at(-1).Date,End:b.at(-1).End,N:b.length,Mean:means[j],Median:quant(ar(b,rel)),Drift:statsFor(b,k,'Drift'),Omit:omit[j]})),
range=(a)=>a.length?fmt(Math.min(...a))+' / '+fmt(Math.max(...a)):'—';
write(summ+intro+grid(chart('boxes',tr(k)+L(' minus SPX by regime · pp',' 相对标普按环境分布，百分点'),L('Dots show individual origins. Box = middle half with median.','散点为各起点，箱体为中间一半及中位数。'),370),chart('epis',focus+L(' · episode averages, pp',' · 各阶段均值，百分点'),L('One bar per run, dated by first included origin.','每段一柱，日期为首个纳入起点。'),370))+
metrics([[L('Interquartile range','四分位区间'),fmt(quant(v,.25))+' / '+fmt(quant(v,.75)),'pp'],[L('Worst / best episode','最弱 / 最强阶段'),range(means),'pp'],[L('Omit one episode','逐次剔除一段'),range(omit),'pp'],[L('Full-history 95% interval','固定全期 95% 区间'),fmt(full?.Low)+' / '+fmt(full?.High),L('Equal episode means · pp','各段等权 · 百分点')]])+
card(L('Episodes within the selected dates','所选时段内各阶段'),table(er),L('Omit recalculates the equal-run average without that row. The fixed interval uses paired consecutive same-label runs, 1,999 draws and at least five runs. Descriptive, before multiple testing.','逐行剔除并重算各段等权均值。固定区间用相邻两个同类阶段为一组，抽样 1,999 次，要求至少五段。属于多重校正前的描述统计。'))+
detail(L('Every observation · returns except wealth in pp or % as labeled','各期记录 · 回报与调整项'),table(a,['Date','End','Sessions','Episode','Growth','Inflation','SPX',...['Absolute','Relative','Wealth','PriorMean','Drift','Beta'].map(n=>n+'_'+k)])));
plot('boxes',codes.map(i=>({type:'box',name:label[i],y:ar(byCode(i),rel),text:ar(byCode(i),'Date'),boxpoints:'all',jitter:.45,marker:{size:4,color:regColors[i]}})),{showlegend:false,shapes:[rule(0)]});
plot('epis',[{...bar(ar(er,'Start'),means,tr(k)),text:er.map(e=>e.Start+' → '+e.End)}],{xaxis:{type:'category'}});return
}
if(sub===3){
let prev=val('prev'),sel=a.filter(v=>prev==='All'||v.Previous===+prev),steps=Array.from({length:h+21},(_,i)=>i-20),ratio=i=>good(series('P_'+k)[i])?series('P_'+k)[i]/series('Price')[i]:NaN,paths=sel.map(p=>steps.map(j=>100*(ratio(idx.get(p.Date)+j)/ratio(idx.get(p.Date))-1))),n=paths.length;
if(!n)return empty();
let y=steps.map((_,i)=>valid(paths.map(p=>p[i]))),moments=[mean,a=>quant(a),a=>quant(a,.25),a=>quant(a,.75)],pathTitle=(prev==='All'?tr('All'):label[+prev])+' → '+label[code];
write(intro+chart('study',tr(k)+' · '+pathTitle+' · N='+n,L('Relative wealth change (%) against the identification close at session zero. Negative sessions describe the lead-in. The day-zero label is only known at the close. Event windows can overlap.','相对财富变化百分比，识别收盘日为第零日。负交易日为进入前行情。确认时点到收盘才可知，历史窗口可能重叠。'),480)+card(L('Selected turns','纳入的切换'),table(sel,['Date','Previous','Code','Growth','Inflation','End',rel,'Wealth_'+k])));
plot('study',[...paths.map((v,i)=>line(steps,v,sel[i].Date,'#9bafbd',1,{opacity:.5,showlegend:false})),...moments.map((f,i)=>line(steps,y.map(f),[tr('Mean'),tr('Median'),'P25','P75'][i],[navy,jade,amber,purple][i],i<2?3:1.5))],{shapes:[rule(0,true)],yaxis:{ticksuffix:'%'},xaxis:title(L('Sessions from identification','距离确认日的交易日'))});return
}
if(sub===4){
let ranking=b=>{let scores=sectorsList.map(k=>statsFor(b,k));return scores.map(s=>!good(s)?null:1+scores.filter(v=>v>s).length)},other=methodsList.map(s=>data(s).filter(x=>x.Code===code)),sets=[a.filter(p=>p.End<'2019'),a.filter(p=>p.Date>='2019'),...other],rows=g.map(ranking),rank=sets.map(ranking),draw=(id,names,values)=>heat(id,names,sectorsList.map(tr),sectorsList.map((_,j)=>values.map(row=>row[j]===null?null:12-row[j])),5,sectorsList.map((_,j)=>values.map(row=>row[j]??'—')),6);
write(intro+chart('ranks',label[code]+L(' · rank by episode, 1 = strongest',' · 逐段排名，1 为最强'),L('Group by first visible origin. Rank arithmetic mean excess across the eleven sectors.','列为各段首个可见起点，按行业算术平均超额排序。'),450)+chart('rankm',L('Subperiod and method ranks for the selected sign pair','同一符号组合在不同时期与定义下的排名'),L('First two columns use the selected method before 2019 and from 2019. Later columns compare all definitions, including weekly.','前两列为当前方法 2019 年前兑现及以后开始的窗口，其余列比较不同定义，含周频。'),480));
draw('ranks',g.map(b=>b[0].Date),rows);draw('rankm',['<2019','2019+',...methodsList.map(tr)],rank);return
}
let keys=['RelativeEPS','RelativePE','Interaction','Wealth'].map(n=>n+'_'+k),matched=a.filter(q=>keys.every(s=>good(q[s])));if(!matched.length)return empty();
let rows=groupBy(matched,'Episode').map(b=>Object.fromEntries([['Date',b[0].Date],['N',b.length],...keys.map(s=>[s,mean(ar(b,s))])]));
write(intro+metrics(keys.map((q,j)=>[[L('Relative EPS','相对盈利'),L('Relative P/E','相对估值'),L('Interaction','交互项'),tr('Wealth')][j],fmt(mean(ar(matched,q)))+(j===3?'%':' pp'),L('Matched origins ','配对起点 ')+matched.length+' / '+a.length]))+
chart('attrib',focus+L(' · relative wealth by run',' · 各阶段相对财富'),L('Each bar averages matched origins. Changes in sector/SPX EPS and P/E ratios, in %, contribute points to relative wealth. Their product divided by 100 completes the identity. The line sums all terms.','每柱为阶段内配对起点平均值。行业对标普盈利、估值比的百分比变化作为相对财富贡献，交互项为二者乘积除以 100。折线为合计。'),410)+
card(L('Paired results · positive earnings endpoints','配对样本 · 两端均要求正盈利'),table(matched,['Date','End','Episode',...keys,rel]),L('A multiple derived from the same price and 1BF earnings makes this accounting exact. Movements cannot establish causation. Relative wealth differs from arithmetic excess.','使用相同价格与 1BF 盈利计算市盈率，确保恒等式成立。分解无法证明因果。相对财富与算术超额回报口径不同。')));
plot('attrib',[...keys.slice(0,3).map((s,i)=>bar(ar(rows,'Date'),ar(rows,s),['EPS','P/E',L('Interaction','交互项')][i],[jade,amber,purple][i])),line(ar(rows,'Date'),ar(rows,keys[3]),tr('Wealth'),navy,2,{mode:'lines+markers'})],{barmode:'relative',xaxis:{type:'category'}})
},secSub)}
go(0);
