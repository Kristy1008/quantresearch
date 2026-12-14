const dictionary=D.macro_data_dictionary,features=D.feature_dictionary;
function labMenus(k=''){
let cat=val('category'),provider=val('provider'),id=val('id'),feat=val('feat'),overlay=val('overlay'),role=val('role'),year=+val('yr'),method=val('agg');
let options=dictionary.filter(r=>r.Block===cat&&features.some(f=>f.Series===r.Series));
let providers=uniq(ar(options,'Source'));if(!providers.includes(provider))provider=providers[0];
options=options.filter(r=>r.Source===provider);
if(!options.some(v=>v.Series===id))id=options[0]?.Series;
let raw=features.filter(r=>r.Series===id),allowed=raw.map(f=>[f.Feature,tr(f.Kind)+'  ·  '+f.Window+f.Frequency]);
if(!raw.some(v=>v.Feature===feat))feat=(raw.find(v=>v.Kind==='Growth12')||raw.find(v=>v.Kind==='Impulse')||raw[0])?.Feature;
let call='labMenus();render()';
$('featureMenu').innerHTML=choice('provider',L('Source','来源'),providers,provider,call)+choice('id',L('Indicator','经济指标'),ar(options,'Series'),id,call)+choice('feat',L('Feature · window','特征 · 窗口'),allowed,feat)+choice('overlay',L('Overlay · window','叠加 · 窗口'),['—',...allowed],overlay||id+'__MA3')+choice('agg',L('Factor map','因子方法'),[['EW',L('Equal weight','等权')],['PC1',L('State PC1','状态第一主成分')],['Impulse',L('Impulse EW','动量等权')]],method||'EW')
}
function maps(block,year,method){return D.factor_maps.filter(r=>r.Block===block&&r.Year===year&&r.Method===(method==='PC1'?'PC1':'EW')&&r.Role===(method==='Impulse'?'Impulse':'State'))}
function component(row,dt){let q=at(row.Feature,dt);return (good(q)?Math.max(-3.5,Math.min(3.5,(q-row.Center)/row.Scale)):0)*row.Direction-row.Offset}
function factor(rows,d){return rows.length?sum(rows.map(r=>component(r,d)*r.Weight)):null}
function intuition(f){let k=f.Kind;
if(k.startsWith('MA'))return L('The trailing mean smooths noisy prints.','移动平均平滑短期噪声。');
if(k.startsWith('Growth')||k.startsWith('Annual'))return L('Growth compares levels in the same then-known vintage. Annualization magnifies short-term noise.','增长按当时同一版本的两端比较。年化会放大短期噪声。');
if(k.startsWith('Change'))return L('Absolute change keeps the indicator’s own units.','绝对变化保留指标自身单位。');
return ({Z:L('Distance from a trailing local mean.','衡量相对近期均值的偏离。'),Rank:L('Local rank measures how unusual the current reading is.','历史分位表示当前读数在近期的罕见程度。'),Slope:L('A fitted time trend measures sustained movement.','时间趋势衡量持续变化。'),Impulse:L('The difference in the state gauges momentum.','状态的一阶差分衡量动量。'),Accel:L('A second difference measures the change in momentum.','二阶差分衡量动量变化。')})[k]||L('Higher readings enter the economic block with the displayed direction.','经济因子按所列方向处理该指标。')}
function lab(){
let btn=L(['Source to feature','Factor reconstruction','Signal and outcome','Surprise indices','Single-signal forecasts'],['原值到特征','因子重建','信号与结果','意外指数','单信号预测']);
setup(L('Trace a signal back to its observations','从研究信号追溯到原始数据'),L('Inspect a release, a native transformation, an annual factor map and its equity relationship. The 1,022 archived features cover 70 indicator histories. Use the forecast pages to audit which features actually entered a model.','从公布值、原频率变换，到年度因子及其与股票目标的关系。特征库包含 70 个指标的 1,022 项变换。各预测页列出实际入模特征。'),
section('macroControl',choice('category',L('Category','经济类别'),uniq(ar(features,'Block')),'Activity','labMenus();render()')+'<div style="display:contents" id="featureMenu"></div>')+section('oneVar',choice('single',L('Correction signal','单项修正信号'),uniq(ar(D.independent,'Feature')),'AWHMAN__Z'))+section('fy',choice('yr',L('Factor vintage','因子估计年度'),uniq(ar(D.factor_maps,'Year')),2026))+section('tg',choice('target',L('Equity target','股票目标'),['EPS','PE','Price',...A.sectors],'EPS'))+section('hz',horizon())+section('sx',choice('scale',L('Overlay units','叠加单位'),[['z',L('Standardized','显示期标准化')],['raw',L('Same units','原单位')]]))+range('1990-01-02'),()=>{
stampText=rangeTxt()+' · '+L('Descriptive · daily as-of snapshots · native release windows','描述性 · 每日可见快照 · 原生发布频率窗口');if(!$('id'))labMenus();let cat=val('category'),id=val('id'),t=val('target'),year=+val('yr'),m=val('agg'),f=features.find(r=>r.Feature===val('feat')),g=features.find(r=>r.Feature===val('overlay')),meta=dictionary.find(v=>v.Series===id),w=dates.filter(inside),rows=maps(cat,year,m),hist=Object.fromEntries(uniq(ar(D.factor_maps,'Year')).map(yr=>[yr,maps(cat,yr,m)])),known=d=>factor(hist[+d.slice(0,4)]||[],d);
visible('macroControl',sub<3);visible('fy',sub===1);visible('oneVar',sub===4);visible('tg',sub===2||sub===4);visible('hz',sub===2);visible('sx',sub===0);
for(let id of ['agg','overlay','feat','id','provider'])if($(id))$(id).parentElement.style.display=(id==='agg'?sub===1||sub===2:id==='overlay'?sub===0:id==='feat'?sub!==1:true)?'':'none';
if(sub===4)return independentView(t);
if(!w.length)return write(call(L('Choose a trading interval.','请选择有交易日的区间。')));
if(sub===0){
let r=D.raw.filter(r=>r.Series===id&&inside(r.Available)),base=id+'__Raw',sel=[f,...(g&&g.Feature!==f.Feature&&(val('scale')==='z'||g.Unit===f.Unit)?[g]:[])],map={CPIAUCSL:'CPI',CPILFESL:'CoreCPI',PAYEMS:'Payroll',UNRATE:'JoblessRate',ICSA:'Claims',RSAFS:'Sales',ISM_M:'Manufacturing',ISM_S:'Services',PCEPILFE:'CorePCE'},events=D.events.filter(r=>r.Series===map[id]&&inside(r.Release));
write(card(id+' · '+meta.Name,sel.map(v=>'<div class="formula">'+em(v.Feature)+' = '+em(v.Formula)+' · '+em(v.Unit)+'</div><p>'+intuition(v)+'</p>').join(''),meta.Source+' · '+meta.Frequency+' · '+L('Sign','方向')+' '+f.Direction+' · '+L('Expires after ','有效期 ')+meta.MaxAgeDays+L(' calendar days. The as-of feature first enters at the next trading close, with revisions dated by availability. Display scaling uses the visible interval only. Different units cannot share the raw axis.',' 个自然日。特征最早在可见日期后的下一个交易收盘使用，修订按可用时点更新。图示标准化只使用显示区间。不同单位不共用原值轴。'))+
chart('raw',L('Raw level as known vs first-observed releases','实时可见原值与档案首值')+' · '+meta.Unit,L('The continuous line is the latest eligible vintage on a trading day. Dots are first-observed values dated by publication or archive availability.','实线表示当时可用的最新版本，点为按公告日或档案可用日标记的首次观测。'))+
chart('transform',L('Transformation overlay','变换叠加')+' · '+(val('scale')==='z'?'z':f.Unit))+
(events.length?chart('shocks',L('Dated surprise · prior-error SD units','按发布日期的意外 · 过去误差标准差单位'),L('A surprise is in release units and may use a different transformation from the indicator level.','意外按公告单位计算，可能与指标水平采用不同变换。')):'')+
detail(L('Release ledger · most recent first','发布台账 · 最新在前'),table(r.slice().reverse(),['Period','Available','Effective','Value','DateBasis','AnnouncementDate','BBGCalendarDate','TimeET','VerifiedAdvance','CheckedTimeET']))+
(events.length?detail(L('Matched surveys and prints','匹配的调查与公布值'),table(events.slice().reverse())):''));
plot('raw',[line(w,w.map(d=>at(base,d)),id),{...scatter(ar(r,'Available'),ar(r,'Value'),ar(r,'Period'),terra),name:L('First observed','首次观测')}]);
plot('transform',sel.map((item,i)=>{let a=w.map(d=>at(item.Feature,d));return line(w,val('scale')==='z'?norm(a):a,item.Feature,colors[i])}));
if(events.length)plot('shocks',[bar(ar(events,'Release'),ar(events,'Z'))]);return}
if(sub===1){
if(!rows.length)return write(call(L('This group did not have a live fit in the selected year. Select another year.','该年度没有此组有效模型，请选择其他年份。')));
let a=w.map(known),b=w.map(d=>factor(rows,d)),dt=w.at(-1),freq=Object.keys(hist),pc=D.factor_count.filter(r=>r.Group===cat&&r.Vintage===year-1),sensitivity=D.factor_sensitivity.filter(r=>r.Group===cat&&r.PC===1&&r.To===year-1);
let focus=rows.find(r=>r.Feature.startsWith(id+'__'))||rows[0];
let cs=rows.map(r=>({...r,Raw:at(r.Feature,dt),Oriented:component(r,dt),Contribution:component(r,dt)*r.Weight}));
write(card(cat+' · '+rows[0].Factor+' · '+year,L('Each component uses 120 preceding monthly snapshots. Clip its z-score to ±3.5, multiply by direction and subtract the training offset. The weight rescales the block to unit training variance. Missing inputs use the training mean. A frozen map applied before its fit is a diagnostic.','各分量使用此前 120 个月末快照。标准分截尾至 ±3.5，乘以方向并扣除训练偏移。权重将组合缩放至训练期单位方差。缺失值用训练均值。将固定版本应用于估计日之前只作诊断。')+'<div class="formula">F = Σ wᵢ × [ signᵢ × clip((xᵢ − μᵢ)/σᵢ, ±3.5) − offsetᵢ ]</div>'+table(cs,['Feature','Center','Scale','Direction','Offset','Weight','Raw','Oriented','Contribution']),L('Contributions at ','贡献日期 ')+dt)+
grid(chart('live',L('Live refits versus frozen vintage','逐年重估与固定版本')),chart('diff',L('Live factor · 63-session change','实时因子 · 63 交易日变化')))+
chart('orient',L('Direction-adjusted standardized inputs','方向调整后的标准化输入'),L('Use the legend to toggle features.','点击图例可切换特征。'),345)+
grid(chart('contrib',L('Contributions to the fixed map','固定版本各分量贡献')),chart('omit',L('Removal effect · ','剔除影响 · ')+focus.Feature,L('Hold the other weights fixed. If the selected indicator is absent, show the first retained component.','其余权重不变。若当前指标未入选，则展示第一个入选分量。')))+
chart('load',L('Historical effective weights · aligned features','历年有效权重 · 特征对齐'),L('Weight times economic direction. Empty cells indicate an unselected component.','权重乘以经济方向。空格为未入选。'),Math.max(285,uniq(Object.values(hist).flatMap(v=>ar(v,'Feature'))).length*23))+
(m==='PC1'?chart('pcmap',L('PC1 eigenvector loadings before variance scaling','第一主成分缩放前的特征向量载荷'),L('Compare to the signed effective weights above.','与上方含方向的有效权重对照。'),Math.max(285,uniq(Object.values(hist).flatMap(v=>ar(v,'Feature'))).length*23))+grid(chart('scree',L('PCA scree · variance explained (%)','PCA 碎石图 · 解释方差 %')),card(L('PC1 refit sensitivity','PC1 重估敏感性'),table(sensitivity,['Experiment','WeightCos','SignFlip','RegimeFlip','RMS']),L('Available experiments depend on the Phase I vintage.','可用实验取决于第一阶段版本。'))):''));
plot('live',[line(w,a,L('As known','当时版本')),line(w,b,L('Frozen map','固定版本'),terra,1.3)]);
plot('diff',[line(w,w.map((d,i)=>{let x=dates[idx.get(d)-63];return x&&good(known(x))&&good(a[i])?a[i]-known(x):null}),'Δ63')]);
plot('orient',rows.map((r,i)=>line(w,w.map(d=>component(r,d)),r.Feature,colors[i%colors.length],1.3,{visible:i<5?true:'legendonly'})));
plot('contrib',rows.map((r,i)=>line(w,w.map(d=>component(r,d)*r.Weight),r.Feature,colors[i%colors.length],1.2)));
plot('omit',[line(w,b,L('All','完整')),line(w,w.map((d,i)=>b[i]-component(focus,d)*focus.Weight),L('Omit','剔除'),terra,1.4)]);
let keys=uniq(Object.values(hist).flatMap(v=>ar(v,'Feature')));heat('load',freq,keys,keys.map(k=>freq.map(v=>{let r=hist[v].find(q=>q.Feature===k);return r?r.Weight*r.Direction:null})),.8);
if(m==='PC1')heat('pcmap',freq,keys,keys.map(k=>freq.map(v=>hist[v].find(r=>r.Feature===k)?.Loading??null)),.8);if(m==='PC1')plot('scree',[bar(ar(pc,'K'),pc.map(r=>100*r.Share),L('Individual','单项'),jade),line(ar(pc,'K'),pc.map(r=>100*r.Cumulative),L('Cumulative','累计'),navy)]);return}
if(sub===2)return relationships(t,f,known,w);
let news=['Citi','Bloomberg','BEGrowth','BEInflation','CitiInflation','Households','Labor','Surveys','Housing','Industry','Retail','OwnActivity30','OwnPrice30'];
write(call(L('The same published series used in forecasts are shown with the availability lag. Citi inflation receives an extra 31 days. Home-built news uses actual minus survey median scaled by earlier errors, reversed for unemployment and claims, averaged by date and group over 30 days.','展示与预测一致的延后序列。花旗通胀额外延后 31 天。自建新闻用公布值减调查中位数，按此前误差标准化，失业率及初请反向，按日期及类别在 30 日内平均。'))+chart('news',L('Surprise series · display-standardized','意外序列 · 显示期标准化'),L('Toggle providers or categories in the legend. Display scaling is never used in model fitting.','用图例切换供应商或类别。显示期标准化不参与模型估计。'),415)+card(L('Published series audit','现成指数核对'),table(D.inventory.filter(v=>news.some(k=>v.Path.endsWith('/'+k+'.parquet'))),['Ticker','Field','First','Last','Rows','Path'])));
plot('news',news.map((k,i)=>line(w,norm(w.map(d=>at(k,d))),k,colors[i%colors.length],1.6,{visible:i<2?true:'legendonly'})))
},btn)}

function independentView(t){
let k=val('single'),sector=A.sectors.includes(t),units=tr(t)+(sector?L(' − SPX price, pp',' 减标普价格，百分点'):' Δ %'),r=D.independent_paths.filter(x=>x.Target===t&&inside(x.Date)&&good(x.Actual)),scores=D.independent.filter(x=>x.Target===t).sort((a,b)=>b.Skill-a.Skill),score=scores.find(x=>x.Feature===k),weights=D.independent_weights.filter(x=>x.Target===t&&x.Feature===k);
if(!r.length)return empty();
let x=ar(r,'End'),u=rms(r.map(v=>v.Actual-v.Reference)),v=rms(r.map(v=>v.Actual-v[k])),base=sector?L('Historical excess','历史超额均值'):tr('Baseline');
stampText=rangeTxt()+' · '+units+' · '+L('63-session held-year forecasts · ','63 个交易日逐年预测 · ')+(sector?L('monthly','月度'):L('weekly','周度'))+L(' origins from 2019','起点，始于 2019 年');
write(call(L('Can this one signal improve the existing forecast? Fit the previous forecast errors on one standardized input without an intercept. Use only outcomes known before each January, starting with errors from 2016. The ridge penalty is 0.20 × N. The model adds this correction to the original estimate.','单个信号能否改善已有预测？用一个标准化输入拟合原预测误差，无截距。每年初只使用已兑现的历史误差，训练从 2016 年起。岭惩罚为 0.20 × 样本数。预测为原估计加修正项。')+'<br><b>'+k+'</b> · '+define(k))+
metrics([[base,fmt(u)+' pp','RMSE · N='+r.length],[k,fmt(v)+' pp','RMSE'],[tr('Skill'),pc(100*(1-(v/u)**2)),L('Selected period','所选时段')],[L('Full-period Holm p','全期 Holm p'),fmt(score.Holm,4),L('All signals and targets','全部信号与目标')]])+
chart('oneF',units+' · '+k,L('Horizontal axis is realization date. The orange reference and teal corrected forecast are often close.','按兑现日展示。橙色基准与绿色修正预测通常接近。'),355)+
grid(chart('oneB',L('How much did the correction move each forecast?','每期修正了多少？'),L('Origin date and signed change in predicted percentage points.','按起点展示预测变动，单位百分点。')),card(L('Fixed annual estimates','固定年度估计'),table(weights,['Vintage','TrainEnd','TrainN','Center','Scale','Beta','Active']),L('Inactive or missing inputs imply zero correction.','未启用或缺失输入时修正为零。')))+
card(L('Full 2019–2026 comparison · exploratory','完整 2019–2026 对比 · 探索性'),table(scores,['Feature','N','RMSE','ReferenceRMSE','Skill','Low','High','P','Holm']),L('Sorted by percent MSE reduction. The 95% paired intervals use 26-week or six-month blocks. No positive gain survives family-wide adjustment. Do not select a trading rule from the top row.','按均方误差改善百分比排序，95% 配对区间使用 26 周或六个月区块。校正后没有显著正改善，首行不能作为择时依据。')));
plot('oneF',['Actual','Reference',k].map((s,i)=>line(x,ar(r,s),[tr('Actual'),base,base+' + '+k][i],[navy,amber,jade][i])));
plot('oneB',[bar(ar(r,'Date'),r.map(q=>q[k]-q.Reference),k)])
}


