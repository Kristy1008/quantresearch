const XH=A.long,H7=XH.hs,W5=XH.windows,M=k=>H7.indexOf(+k),mo=h=>h+' · '+([1,3,6,9,12,18,24][M(h)])+L('m','个月'),sex=t=>A.sectors.includes(t),
tname=t=>tr(t)+(sex(t)?L(' − SPX (pp)',' 减标普（百分点）'):' Δ %'),
longChoice=(id='ht')=>choice(id,L('Target','研究目标'),XH.targets,'EPS'), longH=()=>choice('h',L('Sessions · approx. months','交易日 · 约月数'),H7.map(h=>[h,mo(h)]),63),
windowChoice=()=>choice('hw',L('Estimation','训练方式'),W5),sampleChoice=()=>choice('hsample',L('Origins','起点口径'),['Max','Matched']),
launcher=(t,h=63,w='Expanding',i=8,j=0)=>{go(i);$('ht').value=t;$('h').value=h;if($('hw'))$('hw').value=w;switchTab(j)},
openLong=t=>launcher(t,H()||63,'Expanding',8,0),
nBase=t=>['Past_'+t,...(t==='EPS'?['Slope','Blend']:[])],
sReason=k=>XH.flags[k],fullCap=()=>rangeTxt()+L(' · origin dates · estimates at completed month-ends',' · 按预测起点 · 完整月末估计'),
eraNames=XH.eras.slice(0,-1).map((k,i)=>k+'–'+String(XH.eras[i+1]-1).slice(-2));
Object.assign(enNames,{Roll5:'Rolling 5 years',Roll10:'Rolling 10 years',Roll15:'Rolling 15 years',Fixed:'Frozen first 5 years',Screen:'Screened macro',Core:'Payrolls + CPI',Clipped:'Capped at ±3.5 SD',Max:'Longest available',Matched:'Common origins',Payroll:'Payrolls & CPI · 3m',LongState:'Long state',LongMomentum:'Long momentum',ISMHistory:'Long ISM & CPI',CoreHistory:'Long ISM & core',BEHistory:'Long BE surprise',CitiHistory:'Long Citi surprise',Short:'Under 36 observations',Sparse:'Coverage below 90%',Flat:'No variation',Limit:'Two already selected',Selected:'Selected',BaseOnly:'Information benchmark',Manual:'My factors',LongGrowth:'Long growth',LongPrices:'Long inflation',LongDelta:'Growth change',LongPriceDelta:'Inflation change'});
Object.assign(words,{Observed:'可用数',Correlation:'相关',Refits:'估计次数',Turnover:'年度系数变动',Era:'年份区间',Roll5:'滚动 5 年',Roll10:'滚动 10 年',Roll15:'滚动 15 年',Fixed:'首个五年固定系数',Screen:'筛选宏观',Core:'非农与 CPI',Clipped:'截尾至 ±3.5σ',Max:'各自最长样本',Matched:'共同起点',Payroll:'非农与 CPI · 三个月',LongState:'长历史状态',LongMomentum:'长历史动量',ISMHistory:'长历史 ISM 与 CPI',CoreHistory:'长历史 ISM 与核心 CPI',BEHistory:'长历史彭博意外',CitiHistory:'长历史花旗意外',Short:'少于 36 期',Sparse:'覆盖率低于 90%',Flat:'缺少波动',Limit:'已选满两项',Selected:'已入选',BaseOnly:'信息基准',Manual:'自选因子',LongGrowth:'长历史增长',LongPrices:'长历史通胀',LongDelta:'增长变化',LongPriceDelta:'通胀变化',BaseRMSE:'基准 RMSE',ZeroRMSE:'零变化 RMSE',MeanRMSE:'历史均值 RMSE',Disjoint:'不重叠期数',Block:'区块月数',Sample:'样本',Sign:'方向正确率',Span:'可用跨度',Last:'末期',TrainN:'训练期数',FirstEnd:'最早兑现',Key:'变量',Layer:'类别',Note:'说明',Scale:'尺度',Near:'相近项',Share:'占比',Rank:'排名',Coefficient:'系数',News:'意外',Risk:'风险',Source:'原始意外序列',Index:'指数与市场',Factor:'因子',Feature:'特征',Earnings:'行业盈利',Regime:'宏观环境',Valuation:'估值',Close:'收盘数据',Archive:'原始档案',Lag1d:'延后一天',Lag32:'延后 32 日',Release:'发布滞后及变换预热',PriorMap:'沿用 2010 年起映射',FixedMap:'年度估计，至少 36 期',Both:'两个输入均可见',Train36:'至少 36 期',Fit:'全期拟合',Count:'期数',ActualLevel:'实际水平',Latest:'最近',Average:'训练均值',First:'起点',Base:'基准',LastOrigin:'末起点',Through:'截至'});
function longConclusion(){
let p=D.history_metrics.filter(r=>r.Primary);
return card(L('Across cycles · does a longer horizon help?','跨周期 · 期限越长，宏观信号越有用吗？'),table(p,['Target','H','First','N','Disjoint','BaseRMSE','RMSE','Skill','Low','High','Holm'])+
L('<p>At 3, 6 and 12 months the screened correction increased average loss for both earnings and P/E. None of the six comparisons survives Holm adjustment. Isolated news signals warrant a separate look. In the longest 12-month test, adding Citi alone lowered EPS MSE by 4.8%, but there were just 18 non-overlapping outcomes.</p>','<p>在 3、6、12 个月期限，筛选后的宏观修正均增加了盈利与估值的平均误差。六项检验校正后都不显著。单项意外指数值得分开看。例如，只用花旗意外修正 12 个月盈利，最长可用区间的均方误差下降 4.8%，但只有 18 个非重叠窗口。</p>')+
navTo(8,1,L('Horizon curves','比较期限'))+navTo(9,2,L('43 signals × 7 horizons','43 项信号 × 7 档期限')),L('New monthly replay. Negative skill means larger squared error. The earlier weekly study is retained separately below.','新增长历史月度回放，改善为负表示平方误差增大。下方单列上一版周度研究。'))}
const hPaths=new Map();
function paths(t,h,w){
let key=[t,h,w].join('|');if(hPaths.has(key))return hPaths.get(key);
let v=(XH.paths[key]||[]).map(([i,j,fid,actual,b,c,s,z])=>({Date:dates[i],End:dates[j],Fit:fid,Vintage:D.training[fid].Vintage,Actual:actual,Base:b,Core:c,Screen:s,Clipped:z,Start:at(sex(t)?'P_'+t:t,dates[i]),Average:D.training[fid].Intercept}));
hPaths.set(key,v);return v}
function pairedRows(t,h,w,sample,from=true){
let r=paths(t,h,w).filter(p=>good(p.Actual)&&good(p.Screen)&&(val('hmodel')!=='Core'||good(p.Core))&&(!from||inside(p.Date)));
if(sample==='Matched')for(let v of W5){let ids=new Set(paths(t,h,v).filter(q=>good(q.Actual)&&good(q.Core)&&good(q.Screen)).map(q=>q.Date));r=r.filter(q=>ids.has(q.Date))}
return r}
function spaced(r){let last='';return r.filter(p=>{if(p.Date<last)return false;last=p.End;return true})}
function scores(r,k){
let x=r.filter(p=>good(p[k])&&good(p.Actual)),a=x.map(v=>v.Actual-v[k]),b=x.map(v=>v.Actual-v.Base),sp=spaced(x);
let skill=v=>100*(1-(rms(v.map(p=>p.Actual-p[k]))/rms(v.map(p=>p.Actual-p.Base)))**2);
return {First:x[0]?.Date,Last:x.at(-1)?.Date,N:x.length,Disjoint:sp.length,Skill:skill(x),Spaced:skill(sp),BaseRMSE:rms(b),RMSE:rms(a),MAE:mean(a.map(Math.abs)),Sign:mean(x.map(v=>+(Math.sign(v.Actual)===Math.sign(v[k]))))}}
const unitNotes=t=>sex(t)?L('Sector price change minus SPX price change, percentage points. No dividends.','行业价格变化减标普价格变化，百分点，不含股息。'):L('Ordinary percentage change. Level units are ','普通百分比变化，水平单位为 ')+unit(t)+'.',
specNotes=t=>L('Benchmark uses the prior 63-session change','基准使用过去 63 个交易日变化')+(t==='EPS'?L(', plus the 2GY / 1GY slope and 1BF / 1GY blend position.','、2GY / 1GY 期限斜率与 1BF / 1GY 混合位置。'):L('.','。'))+L(' Annual ridge refits use only labels realized before January. No regime label enters the benchmark.','每年初岭回归只使用此前已兑现结果。基准不使用环境分类。'),
windowNotes=L('Expanding starts after 36 realized months. Rolling windows count years by outcome date and require full histories. Fixed reuses the first eligible five-year fit. The visible date filter never changes training. Common origins intersect all five windows for each horizon.','扩展窗口至少 36 个已兑现月份。滚动窗口按结果兑现日回溯完整年数。固定系数沿用首个满足条件的五年模型。展示区间不改变训练。共同起点取该期限五种训练方案的交集。'),
skillNotes=L('Skill = 100 × (1 − model MSE / benchmark MSE). A negative number means the macro model lost. Disjoint counts start at the first visible origin.','改善 = 100 × (1 − 模型均方误差 / 基准均方误差)。负值表示加入宏观后变差，非重叠期数从显示区间首个起点计算。');
function longStats(s,k){return metrics([[L('Matured / disjoint','兑现 / 不重叠'),s.N+' / '+s.Disjoint,(s.First||'—')+' — '+(s.Last||'—')],[tr('BaseOnly'),fmt(s.BaseRMSE)+' pp','RMSE'],[tr(k),fmt(s.RMSE)+' pp','RMSE'],[tr('Skill'),pc(s.Skill),tr('Spaced')+' '+pc(s.Spaced)]])}
function drawLong(id,r,k,lev=false,alt='',axis='End'){
let keys=uniq(['Actual','Base',k,...(alt?[alt]:[])]),scale=lev?axisUnit(val('ht')):{ticksuffix:sex(val('ht'))?' pp':'%'};
plot(id,keys.map((s,i)=>line(ar(r,axis),r.map(v=>!good(v[s])?null:lev?v.Start*(1+v[s]/100):v[s]),tr(s==='Base'?'BaseOnly':s),[navy,amber,jade,purple][i],i===0?2.4:1.7,{text:r.map(v=>v.Date+' → '+v.End+'<br>'+tr(s)+' '+fmt(v[s])+(sex(val('ht'))?' pp':'%')+'<br>'+tr('Error')+' '+fmt(v.Actual-v[s])+' pp'),hovertemplate:'%{text}<br>%{y:.3f}<extra>%{fullData.name}</extra>'})),{yaxis:scale})}
function longView(){
let sections=L(['Forecast paths','Horizon comparison','Estimation windows','Cycles & errors','Drivers','P/E history'],['逐期预测','期限对比','训练窗口','周期与误差','逐项归因','估值长历史']);
setup(L('What changes across cycles and horizons?','跨越不同周期和期限，宏观信息有多大用？'),L('The extension starts at the first usable history for each target. Monthly origins preserve the exact session horizon. Compare shorter weekly studies in the original EPS, P/E and price tabs.','新增研究按各目标最早可用历史起算。每个完整月末发出预测，按实际交易日兑现。短样本周度对照保留在原盈利、估值和价格页。'),
section('xt',longChoice())+section('xh',longH())+section('xw',windowChoice())+section('xm',choice('hmodel',L('Correction','宏观修正'),['Screen','Core','Clipped']))+section('xs',sampleChoice())+section('xa',choice('ha',L('Plot by','横轴'),[['End',tr('End')],['Date',L('Origin','起点')]]))+section('xd',date('has',L('Inspect origin','核对起点'),A.through))+section('xr',range())+section('xl',choice('lmode',L('Level model','水平模型'),[['Held',L('Held-year','逐年回放')],['Fit',L('In sample','样本内')]])),()=>{
for(let [id,on] of Object.entries({xt:sub<5,xh:sub<5&&sub!==1,xw:sub<5&&sub!==2,xm:sub<5,xs:sub<4,xa:sub===0,xd:sub===4,xr:sub!==4,xl:sub===5}))visible(id,on);
let t=val('ht'),h=H(),w=val('hw'),k=val('hmodel'),sam=val('hsample'),sec=sex(t),axis=val('ha'),getRows=(n=h,win=w)=>pairedRows(t,n,win,sam),r=getRows(),s=scores(r,k),x=ar(r,'End');
stampText=fullCap()+' · '+tname(t)+' · '+tr(k)+' · '+(sub===2?'':tr(w)+' · ')+(sub===1?'':mo(h)+' · ')+tr(sam);
if(sub===5)return valuationLong();
if(sub===4)return driversLong(t,h,w,k);
if(sub===1){
let scoresH=(target)=>H7.map(n=>({H:n,...scores(pairedRows(target,n,w,sam),k)})),a=scoresH(t),targets=uniq([t,'EPS','PE','Price']),formal=D.history_metrics.filter(v=>v.Target===t&&v.Window===w&&v.Model===k&&v.Sample===sam);
write(call(skillNotes+' '+windowNotes)+grid(chart('skillH',L('Does macro help more at longer horizons?','期限拉长后宏观信息是否更有用？'),L('MSE reduction in percent. Each horizon uses its own complete outcomes.','均方误差改善百分比。各期限按自身完整兑现记录计算。'),355),chart('errorH',tr(t)+L(' · RMSE by sessions, pp',' · 各期限预测 RMSE，百分点'),unitNotes(t),355))+
card(L('Filtered results · choose any horizon in the table below','当前日期范围的逐期限结果'),table(a,['H','First','Last','N','Disjoint','BaseRMSE','RMSE','MAE','Skill','Spaced','Sign']),L('Signs are fractions. Longer windows have fewer non-overlapping outcomes.','方向准确率为小数，长周期的有效非重叠样本更少。'))+
card(L('Fixed statistical tests · full origin history','固定统计检验 · 全部合格起点'),table(formal,['H','First','N','Disjoint','Block','Skill','Low','High','P','Holm','ZeroRMSE','MeanRMSE']),L('95% percentile intervals from 1,999 paired circular blocks. Blocks span twice the horizon or at least six months. Suppress inference below four blocks. Holm adjusts six predeclared expanding EPS and P/E tests at 63, 126 and 252 sessions. All other comparisons are exploratory.','1,999 次配对循环区块抽样的 95% 区间。区块长度为两倍期限且至少六个月，不足四个区块时不推断。Holm 校正扩展窗口盈利与估值 63、126、252 日共六个预设检验。其余为探索性。'))+
navTo(9,2,L('Inspect one feature at a time','逐项查看宏观信号')));
let labels=H7.map(mo);plot('skillH',targets.map((v,i)=>line(labels,ar(scoresH(v),'Skill'),tr(v),[jade,navy,terra,purple][i],2,{mode:'lines+markers'})),{yaxis:{ticksuffix:'%'}});
plot('errorH',[bar(labels,ar(a,'BaseRMSE'),tr('BaseOnly'),amber),bar(labels,ar(a,'RMSE'),tr(k),jade)],{barmode:'group'});return}
if(sub===2){
let all=W5.map(win=>{let q=getRows(h,win),s=scores(q,k),fits=uniq(ar(q,'Fit')),active=fits.map(i=>XH.coef[i].filter(u=>u[0]===(k==='Core'?'Core':'Screen'))),changes=active.slice(1).map((b,j)=>{let a=active[j],keys=uniq([...a,...b].map(v=>v[1]));return sum(keys.map(f=>Math.abs((a.find(z=>z[1]===f)?.[2]||0)-(b.find(z=>z[1]===f)?.[2]||0))))});
return {Window:win,...s,Refits:fits.length,Turnover:changes.length?mean(changes):fits.length?0:null}});
let z=W5.map(win=>H7.map(n=>scores(getRows(n,win),k).Skill));
write(call(windowNotes)+grid(chart('windowZ',L('Window × horizon · skill %','窗口与期限 · 误差改善百分比'),skillNotes,340),chart('windowC',L('Parameter movement · pp per SD','参数变动 · 每个标准差对应的百分点'),L('Average sum of absolute annual macro coefficient changes, with absent terms set to zero. A frozen fit has zero turnover by design.','年度宏观系数变化绝对值之和的平均数，未入模取零。固定模型按设计为零。'),340))+card(mo(h)+' · '+tr(t),table(all,['Window','First','Last','N','Disjoint','Refits','Turnover','BaseRMSE','RMSE','Skill','Spaced']),L('Use common origins for the cleanest comparison of training windows.','比较训练窗口时建议使用共同起点。')));
heat('windowZ',H7.map(mo),W5.map(tr),z,50);plot('windowC',[bar(W5.map(tr),ar(all,'Turnover'))]);return}
if(!r.length)return empty();
if(sub===3){
let eras=XH.eras.slice(0,-1).map((y,i)=>({Era:eraNames[i],...scores(r.filter(v=>+v.Date.slice(0,4)>=y&&+v.Date.slice(0,4)<XH.eras[i+1]),k)})),roll=key=>r.map((_,i)=>i<35?null:rms(r.slice(i-35,i+1).map(q=>q.Actual-q[key]))),cum=0;
write(longStats(s,k)+grid(chart('eraS',L('Calendar eras · MSE reduction %','日历阶段 · 均方误差改善 %'),L('Grouped by origin year. Outcomes may cross the boundary. Empty eras lack data.','按起点年份分组，兑现可跨阶段，空白为无数据。')),chart('longRoll',L('Trailing 36 matured monthly errors · RMSE, pp','滚动 36 个已兑现月份 · RMSE，百分点'),L('By realization date. The first 35 observations have no rolling estimate.','按兑现日，前 35 期不显示滚动值。')))+
grid(chart('longErr',L('Actual minus predicted · pp','实绩减预测 · 百分点'),L('Large positive errors indicate underestimation.','大正误差代表低估。')),chart('longGain',L('Cumulative reduction in squared errors · pp²','累计减少的平方误差 · 平方百分点'),L('Downward segments favor the benchmark.','下降阶段为基准占优。')))+card(L('Check sample depth','阶段样本深度'),table(eras),skillNotes));
plot('eraS',[bar(eraNames,ar(eras,'Skill'))]);plot('longRoll',[line(x,roll('Base'),tr('BaseOnly'),amber),line(x,roll(k),tr(k))]);plot('longErr',[line(x,r.map(q=>q.Actual-q[k]),tr(k))]);plot('longGain',[line(x,r.map(q=>cum+=(q.Actual-q.Base)**2-(q.Actual-q[k])**2),tr(k))]);return}
let last=paths(t,h,w).at(-1),alt=k==='Core'?'Screen':'Core',message=unitNotes(t)+' '+specNotes(t)+' '+L('Date filters select origins. Horizontal axis uses ','日期筛选起点。横轴为 ')+(axis==='End'?tr('End'):tr('Date'));
write(longStats(s,k)+call(message)+(!sec?chart('longLevel',tr(t)+' · '+mo(h)+L(' ahead · actual and predicted levels',' 后水平 · 实际与预测'),unit(t)+L('. All estimates use the known opening level.','。各项预测均由起点水平换算。'),365):'')+
chart('longChange',tname(t)+' · '+mo(h),L('Navy is realized. Orange is the benchmark. Teal adds the chosen correction. Purple is the alternative. Missing outcomes are excluded.','深蓝为实际，橙色为基准，绿色为选定修正，紫色为其他模型。未兑现记录不纳入。'),345)+
call(L('The unconstrained screen extrapolated beyond −100% on SPX in April 2020 at 21 sessions. Such forecasts are infeasible. The capped stress test limits standardized macro inputs at prediction time to ±3.5. The primary scores retain the original failures.','2020 年 4 月，未设限筛选模型的标普 21 日预测跌幅超过 100%，超出可行范围。压力测试仅将预测时的宏观标准分截尾至 ±3.5，主检验保留原始失败结果。'))+
card(L('Most recent monthly origin · fixed cutoff','最近月末起点 · 固定截点'),table([last],['Date','End','Vintage','Base','Core','Screen','Clipped','Actual']),L('Predictions are changes, sectors in pp. An empty end date means pending.','预测是变化率，行业为百分点。结束日空白表示待兑现。'))+
detail(L('Download selected predictions','下载当前预测'),table(r,['Date','End','Fit','Start','Actual','Base','Screen','Core','Clipped','Average'])));
if(!sec)drawLong('longLevel',r,k,true,alt,axis);drawLong('longChange',r,k,false,alt,axis)
},sections)}

const describeLong=s=>s.startsWith('Past_')?tr(s.slice(5))+L(' · trailing 63 sessions',' · 过去 63 个交易日'):({
LongGrowth:L('Average prior-standardized YoY growth across four real blocks','四项实际增长同比历史标准分均值'),LongPrices:L('Historical z-score of CPI YoY','CPI 同比历史标准分'),LongDelta:L('Growth score change over three months','增长分数三个月变化'),LongPriceDelta:L('CPI score change over three months','通胀分数三个月变化'),IG:L('US investment-grade OAS, %','美国投资级 OAS，%'),HY:L('US high-yield OAS, %','美国高收益 OAS，%'),Curve:L('10Y less 2Y Treasury yield, pp','10 年期减 2 年期国债收益率，百分点'),Y10:L('10Y Treasury, %','10 年期国债收益率，%')})[s]||define(s);
function driversLong(t,h,w,k){
let v=paths(t,h,w).findLast(x=>x.Date<=val('has'));if(!v)return empty();
if(!good(v[k]))return write(call(L('The correction lacks 36 available training readings at this origin.','本期修正缺少 36 条可用训练记录。')));let id=v.Fit,fit=D.training[id],q=XH.coef[id].filter(a=>a[0]==='Base'||a[0]===(k==='Core'?k:'Screen')).map(([m,f,b,c,s])=>{
let u=at(f,v.Date),z=good(u)&&s?(u-c)/s:0;if(m!=='Base'&&k==='Clipped')z=Math.max(-3.5,Math.min(3.5,z));
return {Model:m,Feature:f,Current:u,Center:c,Scale:s,Z:z,Beta:b,Contribution:z*b,Definition:describeLong(f)}});
q.unshift({Feature:'Intercept',Contribution:fit.Intercept,Beta:fit.Intercept,Z:1,Definition:L('Training mean','训练均值')});
let sec=sex(t),scale=sec?1:v.Start/100,base=sec?0:v.Start,total=base+v[k]*scale;
stampText=tname(t)+' · '+mo(h)+' · '+tr(w)+' · '+tr(k)+' · '+v.Date;
write(metrics([[L('Training outcomes','训练兑现区间'),fit.TrainN,fit.FirstEnd+' — '+fit.TrainEnd],[L('Forecast origin','预测起点'),v.Date,tr('Vintage')+' '+fit.Vintage],[tr(k),fmt(v[k])+(sec?' pp':'%'),sec?tname(t):level(t,total)],[L('Reconciliation error','加总差异'),fmt(sum(ar(q,'Contribution'))-v[k],7),'pp']])+
chart('bridgeL',L('Opening level and forecast contributions','期初水平与预测贡献'),sec?unitNotes(t):unit(t)+L('. Multiply each pp effect by the known opening level divided by 100.','。各项百分点贡献乘已知期初水平后除以 100。'),405)+
card(L('Every coefficient in the selected vintage','该版本全部系数'),table(q,['Feature','Definition','Current','Center','Scale','Z','Beta','Contribution']),L('The final column is in percentage points. Missing values give zero incremental effect.','末列为百分点，缺失值增量为零。'))+'<button class="link" onclick="seeSelection()"> '+L('See all 43 decisions','查看 43 项取舍')+' ↗</button>');
waterfall('bridgeL',[tr('Start'),...ar(q,'Feature')],[base,...q.map(a=>a.Contribution*scale)],total,sec?'pp':unit(t))}
function seeSelection(){let d=val('has');launcher(val('ht'),H(),val('hw'),9,1);$('has').value=d;render()}
function valuationLong(){
let a=D.history_valuation.filter(v=>inside(v.Date)),mode=val('lmode'),keys=['Lean_'+mode,'LeanMacro_'+mode,...(mode==='Held'?['Anchor']:[])],c=a.filter(v=>keys.every(k=>good(v[k]))),n=[L('Cost + slope','资金成本与期限斜率'),L('Add payrolls & CPI','再加非农与 CPI'),tr('Anchor')];
if(!a.length)return empty();
stampText=rangeTxt()+' · '+L('Monthly observations · contemporaneous P/E, ×','月末观测 · 同期估值，倍')+' · '+(mode==='Held'?L('earlier years only','此前年度拟合'):L('retrospective fit','样本内拟合'));
let rows=keys.flatMap((key,i)=>[a.filter(v=>good(v[key])),c].map((r,j)=>({Model:n[i],Sample:tr(j?'Matched':'Max'),First:r[0]?.Date,N:r.length,RMSE:rms(r.map(v=>v.Actual-v[key]))})));
write(call(L('The lean equation uses 10Y plus IG OAS and the 2GY / 1GY earnings slope. Its extension adds three-month payroll and CPI growth. The held-year view uses at least 36 earlier closes and refits each January. The six-input weekly analogue appears only from 2016. All three estimate the current multiple.','精简式使用十年期利率加投资级利差、2GY / 1GY 盈利期限斜率。扩展式加入非农与 CPI 三个月增长。逐年回放使用至少 36 个历史月末，每年一月重估。六项周频近似模型从 2016 年起加入。三者估计同期市盈率。'))+
chart('lean',L('S&P 500 NTM P/E · observed and estimated','标普 500 远期市盈率 · 观测与估计'),L('The chart retains the observed history before sufficient training data accumulated.','训练样本积累期间保留实际历史。'),415)+card(L('Maximum and common histories · RMSE in multiples','最长与共同样本 · 误差单位为倍'),table(rows))+detail(L('Underlying regressions','回归系数'),table(D.history_level_weights.filter(v=>v.Mode===mode))));
plot('lean',['Actual',...keys].map((k,i)=>line(ar(a,'Date'),ar(a,k),i?n[i-1]:tr('Actual'),[navy,amber,jade,purple][i])),{yaxis:axisUnit('PE')})}
function auditSignal(t,h,w){
let all=paths(t,h,w),v=all.findLast(v=>v.Date<=val('has'));if(!v)return empty();
let fid=v.Fit,fit=D.training[fid],rows=XH.names.map((k,i)=>{
let [n,span,s,c,j,b]=XH.screen[fid*XH.names.length+i],z=XH.coef[fid].find(a=>a[0]==='Screen'&&a[1]===k);
return {Feature:k,Group:XH.groups[k],N:n,Span:span,Coverage:n/span,Score:s,Nearest:j<0?nBase(t).at(j):XH.names[j],Correlation:c,Reason:sReason(b),Beta:z?.[2],Definition:describeLong(k)}
}).sort((a,b)=>Math.abs(b.Score)-Math.abs(a.Score));
rows.forEach((v,i)=>v.Rank=i+1);
let chosen=rows.filter(v=>v.Reason==='Selected'),past=uniq(all.filter(x=>x.Date<=v.Date).map(x=>x.Fit)),counts=XH.names.map(k=>({Feature:k,N:past.filter(i=>XH.coef[i].some(c=>c[0]==='Screen'&&c[1]===k)).length})).filter(a=>a.N).sort((a,b)=>b.N-a.N);
stampText=tr(t)+' · '+tr(w)+' · '+mo(h)+' · '+L('Training-only screen · model vintage ','仅用训练期筛选 · 估计版本 ')+fit.Vintage;
let pick=val('why'),selected=rows.find(x=>x.Feature===pick);
write(call('<b>'+L('Chosen at ','在 ')+v.Date+L(' · ',' 选入 ')+ar(chosen,'Feature').join(' + ')+'</b><br>'+specNotes(t)+' '+L('1. Regress the completed outcomes on the benchmark. 2. Rank the 43 candidates by absolute correlation with those training errors. 3. Require ≥36 readings, ≥90% coverage since first availability in training and nonzero variance. 4. Reject |r| ≥0.85 against previously included terms. Retain at most two economic groups, one signal each. 5. Fit both signals to the errors with a ridge penalty of 0.20 × N.','① 用已兑现标签拟合基准。② 将 43 项候选按与训练残差的相关系数绝对值排序。③ 训练窗口内自该项首次可见起覆盖率至少 90%，至少 36 条观测，有效波动非零。④ 与已纳入项的绝对相关达到 0.85 即剔除，最多两组且每组一项。⑤ 对基准残差做岭回归，惩罚为 0.20 × 样本数。'))+
metrics([[L('Last training outcome','训练最后兑现日'),fit.TrainEnd,fit.First+' · N='+fit.TrainN],[pick,tr(selected.Reason),tr(selected.Group)],[L('Residual r · rank','残差相关 · 排名'),fmt(selected.Score,3)+' · #'+selected.Rank,selected.N+' / '+selected.Span],[L('Closest prior input','最相似的在先变量'),selected.Nearest,'|r| = '+fmt(selected.Correlation,3)]])+
grid(chart('scoreBar',L('Training residual correlations · top 14','训练残差相关 · 前 14 项'),L('Teal indicates retained signals. An in-sample rank measures association only.','绿色为最终入选。样本内排名仅反映关联。'),420),chart('stability',L('Selection frequency across fitted vintages','历年版本入选次数'),L('Top 14 by number of distinct fits through the selected date.','截至所选日期、按不同估计版本计数，显示前 14 项。'),420))+
card(L('All decisions in ranking order','全部候选与取舍理由'),table(rows,['Rank','Feature','Group','N','Span','Coverage','Score','Nearest','Correlation','Reason','Beta','Definition']),L('Score is signed. Coverage starts with the first valid reading within this fit. Next compare the same feature against realized holdouts in the horizon heatmap.','筛选分数带符号。覆盖期从本次训练中首个有效观测起算。可到期限热图核对这项特征的历史样本外结果。')));
for(let [id,d,k] of [['scoreBar',rows.slice(0,14),'Score'],['stability',counts.slice(0,14),'N']])plot(id,[{type:'bar',orientation:'h',x:ar(d,k),y:ar(d,'Feature'),marker:{color:d.map(r=>r.Feature===pick?purple:r.Reason==='Selected'||k==='N'?jade:'#a3b6c0')}}],{yaxis:{autorange:'reversed',type:'category'}})}
const mapFeat=key=>features.find(v=>v.Feature===key),namesAll=uniq([...XH.names,...features.map(v=>v.Feature),...D.history_coverage.filter(v=>v.Layer==='Factor'||v.Layer==='News').map(v=>v.Key)]);
function allOptions(){return namesAll.map(k=>[k,k+' · '+tr(XH.groups[k]||mapFeat(k)?.Block||'Factor')])}
function filterSignals(q){
let query=q.toLowerCase().trim();if($('sigSearch')&&query==='')$('sigSearch').value='';
let matches=new Set(namesAll.filter(k=>{let f=mapFeat(k),r=dictionary.find(a=>a.Series===f?.Series),s=XH.groups[k]||f?.Block||'';
return !query||[k,tr(k),r?.Name,f?.Kind,f?.Formula,s,tr(s),f?.Block,tr(f?.Block),describeLong(k)].join(' ').toLowerCase().includes(query)}));
for(let id of ['ka','kb','kc'])for(let opt of $(id).options)opt.hidden=!!query&&opt.value!=='—'&&!matches.has(opt.value)&&!opt.selected
}
function mixer(){
let a=allOptions();
setup(L('Explore the macro drivers yourself','自己组合宏观因子，检查规律'),L('Choose up to three inputs. Compare their historical relationship with later outcomes and rerun the correction using only earlier realized data. Manual choices remain exploratory.','最多选择三项输入。可以观察与未来结果的历史关系，也能只用当时已兑现的误差重新估计修正项。手动试验属于探索性分析。'),
longChoice()+section('mixH',longH())+section('mixW',windowChoice())+
section('pick','<label>'+L('Find signals','搜索指标')+'<input type="search" id="sigSearch" placeholder="CPI / payroll / 通胀" oninput="filterSignals(this.value)"></label>'+choice('ka',L('Signal A','因子 A'),a,'Bloomberg')+choice('kb',L('Signal B','因子 B'),['—',...a],'Citi')+choice('kc',L('Signal C','因子 C'),['—',...a],'—')+
choice('mtype',L('Display / simulation','显示与模拟'),[['raw',L('Raw z-scores','原标准分')],['cap',L('Cap forecast z at ±3.5','预测标准分截尾 ±3.5')]])+
choice('lag',L('Extra lag · sessions','额外滞后交易日'),[0,1,5,21,63],0)+choice('missing',L('Active inputs','信号要求'),[['all',L('Require all selected','要求全部可用')],['any',L('Use eligible subset','使用可用子集')]]))+
section('whyBox',date('has',L('Decision date','决策日期'),A.through)+choice('why',L('Explain this candidate','解释此项取舍'),XH.names,'Bloomberg'))+
section('mapOpt',sampleChoice()+choice('group',L('Economic group','经济分组'),['All',...uniq(Object.values(XH.groups))]))+section('mixDate',range()),()=>{
for(let [id,on] of Object.entries({mixH:sub!==2,mixW:sub!==2,pick:sub===0,whyBox:sub===1,mapOpt:sub===2,mixDate:sub===0}))visible(id,on);
let t=val('ht'),h=H(),w=val('hw');
if(sub===1)return auditSignal(t,h,w);
if(sub===2)return signalMap(t);
let keys=uniq(['ka','kb','kc'].map(val).filter(k=>k!=='—'));simulate(t,h,w,keys)
},L(['My combination','How selection works','Signal × horizon'],['自由组合','逐年筛选依据','因子 × 期限']))}
function signalMap(t){
let g=val('group'),sample=val('hsample'),d=D.history_single.filter(r=>r.Target===t&&r.Sample===sample&&(g==='All'||XH.groups[r.Feature]===g)),keys=XH.names.filter(k=>d.some(r=>r.Feature===k));
if(!keys.length)return empty();
let q=keys.map(k=>H7.map(h=>d.find(v=>v.Feature===k&&v.H===h))),z=q.map(r=>r.map(a=>a?.Skill??null));
stampText=tr(t)+' · '+tr(sample)+L(' · expanding · single correction of monthly errors · retrospective',' · 扩展窗口 · 单项修正月末预测误差 · 历史回放');
write(call(L('One signal at a time, with the same ridge correction to the same benchmark. The common sample matches all 43 signals within each horizon. Colors summarize exploratory tests. The table gives 95% paired intervals and Holm adjustments across all eligible signal tests. Click any cell to inspect the path and inputs.','每次只用一项信号，使用相同的岭回归修正基准。共同样本在各期限内匹配全部 43 项信号。下表附 95% 配对区间，对所有可检验的单项比较做 Holm 校正。这是探索性比较，点击任意单元格查看预测路径和输入。'))+
chart('fmap',tr(t)+L(' · incremental MSE improvement (%)',' · 增量均方误差改善（%）'),skillNotes+L(' Color saturates at ±20%. Hover for coverage.',' 颜色在 ±20% 饱和。悬停查看样本。'),Math.max(335,keys.length*27+110))+
detail(L('All individual comparisons','全部单信号对照'),table(d)));
heat('fmap',H7.map(mo),keys,z,20);
let el=$('fmap');Plotly.restyle(el,{customdata:[q.map(r=>r.map(a=>a?a.First+' → '+a.Last+' · N='+a.N+' · '+tr('Disjoint')+' '+a.Disjoint+'<br>95% · '+fmt(a.Low)+' / '+fmt(a.High)+' · Holm '+fmt(a.Holm,3):'—'))],hovertemplate:'%{y} · %{x}<br>%{text}%<br>%{customdata}<extra></extra>'});
el.on('plotly_click',e=>{let p=e.points[0],i=H7.map(mo).indexOf(p.x);$('ka').value=p.y;$('kb').value='—';$('kc').value='—';$('h').value=H7[i];$('hw').value='Expanding';$('mtype').value='raw';$('lag').value=0;$('missing').value='all';let item=d.find(r=>r.Feature===p.y&&r.H===H7[i]);$('from').value=item?.First||dates[0];$('to').value=item?.Last||A.through;filterSignals('');switchTab(0)})}

function solveSmall(x,y){
let p=x.length,a=x.map((v,i)=>[...x.map((w,j)=>sum(v.map((q,l)=>q*w[l]))+(i===j?.2*v.length:0)),sum(v.map((q,l)=>q*y[l]))]);
for(let j=0;j<p;j++){let scale=a[j][j];a[j]=a[j].map(q=>q/scale);for(let i=0;i<p;i++)if(i!==j){let h=a[i][j];a[i]=a[i].map((q,l)=>q-h*a[j][l])}}
return a.map(v=>v[p])}
const forwardValue=(t,i,h)=>{
function y(k){let s=series(k);return good(s[i])&&s[i]>0&&good(s[i+h])?100*(s[i+h]/s[i]-1):null}
if(!sex(t))return y(t);let u=y('P_'+t),v=y('Price');return good(u)&&good(v)?u-v:null};
function simulate(t,h,w,keys){
let delay=+val('lag'),all=val('missing')==='all',clip=val('mtype')==='cap',base=nBase(t),p=paths(t,h,w),models={},ledger=[],sec=sex(t),get=(k,i)=>series(k)[i-delay],kept=0;
for(let id of uniq(ar(p,'Fit'))){
let v=D.training[id],b=XH.coef[id].filter(a=>a[0]==='Base'),trn=XH.months.filter(i=>dates[i]>=v.First&&dates[i]<=v.Last&&good(forwardValue(t,i,h))&&base.every(k=>good(series(k)[i]))),
res=trn.map(i=>forwardValue(t,i,h)-v.Intercept-sum(b.map(([,f,coef,mu,s])=>coef*(series(f)[i]-mu)/s)));
let weights=keys.map(k=>{let x=trn.map(i=>get(k,i)),a=valid(x),mu=mean(a),s=rms(a.map(q=>q-mu)),q=x.findIndex(good),n=q<0?0:x.length-q,z=x.map(v=>good(v)&&s?(v-mu)/s:0);
let reason=a.length<36?'Short':a.length/n<.9?'Sparse':!(s>1e-9)?'Flat':'Selected';
return {Feature:k,Center:mu,Scale:s,z,Reason:reason,N:a.length,Span:n,Vintage:v.Vintage,TrainEnd:v.TrainEnd}});
let active=weights.filter(a=>a.Reason==='Selected');
let use=active.length>0&&(!all||active.length===keys.length);
if(use){
let beta=solveSmall(active.map(a=>a.z),res);
if(active.length===1)beta[0]=sum(active[0].z.map((u,l)=>u*res[l]))/(1.2*active[0].N);
active.forEach((a,i)=>a.Beta=beta[i]);models[id]=active;kept++
}
ledger.push(...weights)}
let rows=p.filter(v=>inside(v.Date)&&good(v.Actual)&&models[v.Fit]).map(v=>{
let i=idx.get(v.Date),out={...v};for(let k of keys)out[k]=get(k,i);
let delta=0;for(let a of models[v.Fit]){let z=good(out[a.Feature])?(out[a.Feature]-a.Center)/a.Scale:0;out['Δ '+a.Feature]=a.Beta*(clip?Math.max(-3.5,Math.min(3.5,z)):z);delta+=out['Δ '+a.Feature]}
out.Manual=v.Base+delta;return out
});
let s=scores(rows,'Manual'),xx=ar(rows,'Date'),y=ar(rows,'Actual'),names=keys.map(k=>({Feature:k,Definition:describeLong(k),First:D.history_coverage.find(v=>v.Key===k&&v.Layer!=='Source')?.First||dates[series(k).findIndex(good)],Observed:valid(ar(rows,k)).length,Correlation:corr(ar(rows,k),y)}));
stampText=tname(t)+' · '+mo(h)+' · '+tr(w)+' · '+fullCap()+' · '+L('manual historical replay','自选历史回放');
let pre=call(specNotes(t)+' '+L('Type a keyword to narrow the three lists. Only earlier fully realized errors enter the correction. Each input needs 36 readings and 90% coverage since first availability. Manual choices bypass automatic ranking and group limits. Missing readings receive zero standardized effect. Display dates filter the evaluation only.','输入关键词可筛选三个下拉列表。修正只用此前已兑现的误差。每项至少 36 条，自首次可用起覆盖率 ≥90%。手动选择绕过相关排名与分组限制。缺失观测按零标准分贡献，显示日期只筛选评分。'))+
card(L('Input definitions and descriptive correlations','输入定义与描述性相关'),table(names),L('Correlation is with the subsequent outcome on available dates. Repeated searches can create apparent winners.','相关为当时信号与未来结果在可用时点的关系。反复试选会产生偶然赢家。')),
audit=detail(L('Training ledger · including rejected vintages','训练记录 · 含未通过的版本'),table(ledger,['Vintage','TrainEnd','Feature','N','Span','Center','Scale','Beta','Reason']));
if(!rows.length)return write(pre+call(L('No eligible forecasts. Inspect the training ledger, widen the dates or allow available inputs.','没有合格预测。请查看训练记录、放宽日期或允许使用可用子集。'))+audit);
write(longStats(s,'Manual')+pre+chart('manual',L('Actual vs your model · ','实际与自选预测 · ')+tname(t),L('Realization dates. The pre-registered screen appears in purple on the same origins.','按兑现日展示。紫色为同起点下的预先设定筛选方案。')+unitNotes(t),335)+
(!sec?chart('manlev',L('Future level · ','未来水平 · ')+unit(t),L('Predicted change applied to each opening level.','用每期预测变化换算水平。'),290):'')+
grid(chart('mixx',L('Signals at each origin · display z-scores','起点信号 · 展示期标准分'),L('Standardized only to align chart scales.','仅为对齐图形尺度而标准化。')),chart('mixcon',L('What changed the forecast? · pp','各项对预测的修正 · 百分点'),L('Sum all signed bars and add the benchmark.','各柱按符号合计，再加基准。')))+
grid(chart('mixroll',L('36-month rolling relationship','36 期滚动相关'),L('Signals at origin vs realized outcomes. Points dated at realization.','起点信号与随后结果的相关，按兑现日展示。')),chart('mixq',L('Outcome means by signal quintile','信号从低到高五分组的结果均值'),L('Full displayed period quintiles, descriptive only. ','展示期按五分位分组，仅作描述。')+unitNotes(t)))+
card(L('Latest scored estimate · ','最近已兑现的预测 · ')+rows.at(-1).Date,table(models[rows.at(-1).Fit].map(a=>({...a,Current:rows.at(-1)[a.Feature],Contribution:rows.at(-1)['Δ '+a.Feature]})),['Feature','TrainEnd','N','Current','Center','Scale','Beta','Contribution']),L('Contribution is in pp. One signal uses a 0.20 penalty per available observation. Multiple signals use 0.20 per training origin.','贡献为百分点。单项惩罚为 0.20 乘可见样本数，多项为 0.20 乘训练起点数。'))+
audit+detail(L('Download your simulation','下载本次模拟'),table(rows,['Date','End','Fit','Actual','Base','Manual','Screen',...keys,...keys.map(k=>'Δ '+k)])));
drawLong('manual',rows,'Manual',false,'Screen');if(!sec)drawLong('manlev',rows,'Manual',true);
plot('mixx',keys.map((k,j)=>line(xx,norm(ar(rows,k)),k,colors[j])));
plot('mixcon',keys.map((k,j)=>bar(xx,ar(rows,'Δ '+k),k,colors[j])),{barmode:'relative'});
plot('mixroll',keys.map((k,j)=>line(ar(rows,'End'),rows.map((p,i)=>i<35?null:corr(ar(rows.slice(i-35,i+1),k),y.slice(i-35,i+1))),k,colors[j])));
plot('mixq',keys.map((k,j)=>{let a=ar(rows,k),order=a.map((_,l)=>l).filter(l=>good(a[l])).sort((i,j)=>a[i]-a[j]),bins=[[],[],[],[],[]];order.forEach((l,m)=>bins[Math.floor(5*m/order.length)].push(y[l]));return bar(['Q1','Q2','Q3','Q4','Q5'],bins.map(mean),k,colors[j])}),{barmode:'group'})
}
function coverageView(){
let layers=uniq(ar(D.history_coverage,'Layer'));
setup(L('Where does each usable history begin?','每项历史从什么时候真正可用？'),L('The previous weekly panel inherited the 2010 start of its richer maps and used a configured 2016 test start. Neither was a limit of the HTML. Each new module has its own eligibility clock.','原周度研究沿用丰富因子的 2010 年起点，并把验证起点设为 2016 年。HTML 本身没有这个限制。新研究逐模块确定可用历史。'),
section('layer',choice('layerKey',L('Data layer','数据层'),layers,'Regime')+choice('blockKey',L('Feature group','特征分类'),['All',...uniq(ar(features,'Block'))],'Activity'))+
section('histt',longChoice()+longH()+windowChoice())+section('newspick',choice('na',L('First index','第一项'),['Bloomberg','Citi','BEGrowth','BEInflation','CitiInflation','Housing','Industry','Surveys','Labor','Households','Retail'],'Bloomberg')+choice('nb',L('Second index','第二项'),['Bloomberg','Citi','BEGrowth','BEInflation','CitiInflation','Housing','Industry','Surveys','Labor','Households','Retail'],'Citi')+range()),()=>{
let layer=val('layerKey'),block=val('blockKey');
visible('layer',sub===0);visible('histt',sub===1);visible('newspick',sub===2);$('blockKey').parentElement.style.display=layer==='Feature'?'':'none';
if(sub===2){let w=dates.filter(inside),keys=uniq([val('na'),val('nb')]);if(!w.length)return empty();
stampText=rangeTxt()+' · '+L('eligible daily close · descriptive','可见日收盘 · 描述性');
write(call(L('Ordinary surprise indices use the latest observation dated at least one day earlier. Citi inflation has an extra 31-day buffer. Early vendor histories can be backfilled. A stored index date does not establish its launch date.','普通意外指数使用至少早一天的已知读数。花旗通胀额外延后 31 天。供应商可能回填早期历史，档案首日不等于实际推出日。'))+
chart('newsL',L('Surprise histories · comparison z-scores','意外指数历史 · 展示期标准分'),L('Each series is standardized over its visible observations.','各序列按区间内可见值标准化。'),360)+grid(...[val('na'),val('nb')].map((k,i)=>chart('rawL'+i,k+L(' · index units',' · 原指数单位'),L('Separate native scales. Gaps remain missing.','独立原始尺度，缺失留空。')))));
plot('newsL',keys.map((k,i)=>line(w,norm(w.map(d=>at(k,d))),k,colors[i])));[val('na'),val('nb')].forEach((k,i)=>plot('rawL'+i,[line(w,w.map(d=>at(k,d)),k,colors[i])]));return}
if(sub===1){let h=H(),t=val('ht'),w=val('hw'),a=paths(t,h,w),fit=uniq(ar(a,'Fit')).map(i=>D.training[i]),first=fit[0],last=fit.at(-1),s=D.history_metrics.filter(q=>q.Target===t&&q.H===h&&q.Sample==='Max'&&q.Model==='Screen');
stampText=tname(t)+' · '+mo(h)+' · '+tr(w)+L(' · training vs retrospective evaluation',' · 训练与逐年回放');
write(call(windowNotes)+chart('trainchart',L('Training labels and evaluation origins','训练标签与评估起点'),L('The first two lines show realization dates of training labels. The third is the range of scored forecast origins.','前两条为首末模型训练标签的兑现区间，第三条为已评分预测的起点区间。'),245)+card(L('Evaluation by estimation method','各训练方式可评分区间'),table(s,['Window','First','Last','Through','N','Disjoint','Block']))+card(L('All distinct refits · origin and label ranges','各版本训练起点与兑现区间'),table(fit,['Vintage','First','Last','FirstEnd','TrainEnd','TrainN','Intercept'])));
let settled=a.filter(x=>good(x.Actual));
timeBars('trainchart',[[L('First training','首次训练'),first.FirstEnd,first.TrainEnd],[L('Latest training','末次训练'),last.FirstEnd,last.TrainEnd],[L('Evaluation','评估'),settled[0].Date,settled.at(-1).Date]]);return}
let a=D.history_coverage.filter(v=>v.Layer===layer&&(layer!=='Feature'||block==='All'||mapFeat(v.Key)?.Block===block)).sort((u,v)=>(u.First||'z').localeCompare(v.First||'z')),plotRows=a.filter(q=>q.First&&q.Last).slice(0,60);
stampText=L('First and last valid observation · intervening gaps possible','首末有效观测 · 中间可能缺失');
write(metrics([[L('SPX close','标普收盘'),'1990-01-02',L('SPX only','标普价格')],[L('First short regime','最早短期分类'),'1990-05-31',L('Payrolls / CPI','非农与 CPI')],[L('EPS and P/E','盈利与估值'),'1997-01-02','1BF · SPX'],[L('First 63-session EPS forecast','首个 63 日盈利预测'),'2001-01-31',L('Previously 2016','原为 2016')]])+
chart('coverage',tr(layer)+L(' · usable span',' · 可用区间'),L('First 60 series by starting date. The full list below includes observation counts.','按起点列前 60 项，完整可下载清单含观测数。'),Math.max(245,25*plotRows.length+70))+
card(L('What limited the old sample?','此前样本为何较短？'),L('The original configuration imposed 2010 and 2016. The six-input model also needs a three-year sales warm-up and a one-year yield archive that begins in December 2009. The long study keeps the simpler series separate. The monthly schedule, 36 mature labels and exact session horizon determine the first available test. No prior archive seeds have been turned into earlier release histories.','原配置限定 2010 和 2016。六项估值模型另需三年销售预热，一年期收益率档案从 2009 年 12 月才开始。长样本另行使用精简变量。完整月末、36 期已兑现标签与交易日期限共同决定首个预测时间。未将后补历史倒填到最早公布日。'))+
card(L('Available observations · selected layer','所选数据层可用记录'),table(a.map(q=>({...q,Note:tr(q.Note==='Lag1'?'Lag1d':q.Note)}))))+
detail(L('Original source files · all fields','原始数据文件 · 全部字段'),table(D.inventory,['Name','Ticker','Field','Overrides','First','Last','Rows','Unit','Source','Limitation']))+
detail(L('Long state map · previous years only','长历史状态映射 · 仅用此前年度'),table(D.history_maps)));
timeBars('coverage',plotRows.map(r=>[r.Key,r.First,r.Last]))},L(['Coverage map','Training and evaluation','Published surprises'],['覆盖地图','训练与评估','现成意外指数']))}
function timeBars(id,rows){plot(id,rows.map(([k,a,b],i)=>line([a,b],[k,k],k,[jade,navy,amber,purple][i%4],7,{mode:'lines+markers',text:[a,b],hovertemplate:'%{y}<br>'+a+' → '+b+'<extra></extra>'})),{showlegend:false,yaxis:{autorange:'reversed',type:'category'},xaxis:{type:'date',range:[dates[0],A.through]}})}
