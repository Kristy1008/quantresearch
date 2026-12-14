const feats=s=>D.features.filter(v=>v.Series===s),fopts=s=>feats(s).map(v=>[v.Feature,v.Kind+' · '+v.Window+' '+v.Frequency+' · '+v.Unit]);
function catChange(){
 let a=D.meta.filter(r=>match('cat',r.Block)&&match('src',r.Source));
 $('nameSlot').innerHTML=choice('sid',L('Indicator','指标'),a.map(v=>[v.Series,v.Series+' · '+v.Name]),a[0]?.Series,'indicatorChange()');indicatorChange()
}
function indicatorChange(){
 let s=val('sid'),a=feats(s),init=['MA4','MA8','MA13','MA17'],b=a.filter(r=>(s==='ICSA'||s==='CCSA'?init:['Growth12','Annual1','Annual3','Annual6']).includes(r.Kind)).map(v=>v.Feature);
 $('featureslot').innerHTML=multi('trans',L('Windows · Ctrl / ⌘ to overlay','窗口 · Ctrl / ⌘ 多选'),fopts(s),b.length?b:ar(a.slice(0,3),'Feature'));render()
}
function standard(a){
 if(val('z')==='Window')return norm(a);
 let p=[],v=0,u=0;
 return a.map(x=>{if(!good(x))return null;p.push(x);v+=x;u+=x*x;if(val('z')==='Rolling'&&p.length>60){let h=p.shift();v-=h;u-=h*h}
 let n=p.length,s=Math.sqrt(Math.max(0,u/n-(v/n)**2));return n>=12&&s>1e-9?(x-v/n)/s:null})
}
function features(){
 let s=X[jumpKey]?.Series||'ICSA',init=jumpKey?[jumpKey]:['ICSA__MA4','ICSA__MA8','ICSA__MA13','ICSA__MA17'];jumpKey='';
 setup(L('From release to signal','从原始发布到特征'),L('Choose window labels in the native frequency. Weekly claims and monthly prices keep their own clocks. Use the legend to isolate a trace.','在指标原始频率上选择变换和窗口。初请按周，物价按月。点击图例可单独查看某条线。'),
 choice('cat',L('Category','类别'),['All',...uniq(ar(D.meta,'Block'))],'All','catChange()')+choice('src',L('Data source','数据源'),['All',...uniq(ar(D.meta,'Source'))],'All','catChange()')+
 '<div id="nameSlot">'+choice('sid',L('Indicator','指标'),D.meta.map(v=>[v.Series,v.Series+' · '+v.Name]),s,'indicatorChange()')+'</div><div id="featureslot">'+multi('trans',L('Windows · Ctrl / ⌘ to overlay','变换与窗口 · Ctrl / ⌘ 多选'),fopts(s),init)+'</div>'+
 choice('z',L('Display scaling','展示标准化'),[['Window',L('Selected sample','选定样本')],['Rolling',L('Trailing 60 months','过去60个月')],['Expanding',L('Expanding','扩展窗口')]],'Window')+range(),()=>{
 let s=val('sid'),meta=S[s],a=feats(s),i=ix(),m=ix(months);
 if(!meta||!i.length)return write(call(insufficient));
 let bounds=ar(a,'First').sort();i=i.filter(j=>day(j)>=bounds[0]);m=m.filter(j=>day(j)>=bounds[0]);if(!i.length)return write(call(insufficient));
 let selected=chosen('trans');if(!selected.length)selected=[a[0].Feature];
 let k=a.find(v=>v.Kind==='Raw')?.Feature||a[0].Feature,y=series(k),changes=i.filter(j=>good(y[j])&&y[j]!==y[j-1]),raw=pick(y,i),lags=D.logs.filter(v=>v.Series===s&&inside(v.Effective)),first=D.first.filter(v=>v.Series===s&&inside(v.Effective)),evt=D.events.filter(v=>'Evt'+v.Series===s&&inside(v.Effective)),q=selected.map(k=>X[k]),tags=ar(q,'Kind'),norms=draw(selected,m).map(standard),freq=meta.Frequency;
 note(i,s+' · '+freq+' · '+L('As available','历史可用值'));dash=[];
 function time(id,l,keys,explain){
 if(!keys.length)return '';let groups=grouped(keys.map(k=>X[k]),'Unit'),u=Object.keys(groups);
 return u.map((v,n)=>{let kk=ar(groups[v],'Feature'),id2=id+n;dash.push(()=>overlay(id2,i,ar(groups[v],'Kind'),draw(kk,i),v));return chart(id2,l+' · '+kk.map(k=>X[k].Kind).join(' / '),explain+' · '+v,285)}).join('')
 }
 let defs=card(L('Formula ledger','变换公式与单位'),table(a,['Kind','Formula','Window','Unit','Direction','Intuition','Limitation','First','Last','Archived']),L('Windows count native observations. Direction is metadata. Each economic basket sets its own signs.','窗口采用原生观测期。方向列是原始元数据，各因子按具体经济含义另设方向。'));
 let quick=call('<b>'+em(meta.Name)+'</b> · '+tr(meta.Section)+' · '+meta.Source+' · '+freq+' · '+meta.Unit+' · '+em(meta.Meaning||X[k].Formula)+' '+button(L('Recent 5 years','最近5年'),"$('from').value=String(+A.through.slice(0,4)-5)+A.through.slice(4);render()")+button(L('All dates','全部日期'),"$('from').value=dates[0];$('to').value=A.through;render()")+button(L('Test first selection','检验首个选择'),"jump('"+selected[0]+"',5)")+' '+button(L('Screen this indicator','查看筛选'),"jump('"+selected[0]+"',2)"));
 if(sub===0){
 let avg=ar(a.filter(v=>/^MA\d/.test(v.Kind)),'Feature'),mom=ar(a.filter(v=>['Impulse','Accel','PaceGap','Change1','Change4','Change21'].includes(v.Kind)),'Feature'),trend=ar(a.filter(v=>['Slope','ShortLong','Spread','Persist'].includes(v.Kind)),'Feature');
 write(quick+grid(time('raw',L('Raw or reference series','原序列或参考输入'),[k],L('Flat stretches reflect the last available value.','平台段保留最近可用读数。')),time('choose',L('Chosen windows','所选变换'),selected,L('Compare response speed in like units.','同单位对比响应速度。')))+
 grid(time('avg',L('Smoothing','平滑比较'),avg,L('Longer windows can postpone turning signals.','较长均线可能延后拐点。'))||call(L('Single series with no native averages.','此输入没有原生均线。')),time('mom',L('Momentum and acceleration','动量与加速度'),mom,L('A positive change signals a faster pace or a rising level, depending on the formula.','正值对应增速抬升或水平上升，具体见公式。')))+time('trend',L('Underlying trend and persistence','趋势与持续性'),trend,L('Use the slope and gap to separate a persistent move from a single release.','斜率与短长差可辅助区分持续趋势和单次发布。'))+defs)
 dash.forEach(f=>f())
 }else if(sub===1){
 note(m,s+' · '+val('z')+' · '+L('Monthly display only, windows start at the selected date. Rolling and expanding require 12 valid observations.','月末展示，窗口从所选起点开始，滚动与扩展至少12个有效值。'));
 let step=freq==='W'?ix(A.weeks):freq==='M'?m:changes;
 write(quick+grid(chart('zs',L('Comparable deviations','可比标准分'),L('Large z means high relative to the chosen window.','对照所选窗口的相对位置。')),chart('dist',L('Distribution of deviations','偏离分布'),L('Look for long tails and outliers.','检查长尾及异常值。')))+grid(chart('red',L('Correlation of selected features','所选特征相关性'),L('Pearson r between unscaled month-end readings.','未缩放的月末读数，两两 Pearson r。'),Math.max(320,32*tags.length)),chart('turn',L('Turning signals','转折信号'),turnText+' · '+L('Weekly/monthly closes or changed input dates.','周末、月末或输入变动日。')))+card(L('Full-history smoothing diagnostics','全历史平滑诊断'),table(a.map(v=>Q[v.Feature]),['Feature','NoiseRatio','ResponseLag','Lag1','Within','WithinR','RevisionImpact','Refresh']),L('Noise is the SD of first differences relative to raw in matching units. Lag maximizes absolute correlation with past raw differences up to min(window,18) periods. This association does not establish turning dates.','噪声比为同单位一阶差分波动率除以原值差分波动率。滞后取与原序列差分绝对相关最高的期数，上限为窗口和18期的较小者。拐点请查看上图。'))+defs);
 overlay('zs',m,tags,norms,std);hist('dist',tags,norms,std);let z=draw(selected,m);heat('red',tags,tags,pair(z,z));turnplot('turn',step,tags,draw(selected,step))
 }else{
 let l=first.length?first:evt,g=l.map(r=>(Date.parse(r.Available||r.Release)-Date.parse(r.Period))/86400000),c=lags.length?lags:evt;
 let age=all.map(()=>null),stamp=null,log=by(D.logs.filter(r=>r.Series===s&&r.NewPeriods>0),'Effective'),poll=by(D.events.filter(r=>'Evt'+r.Series===s&&r.Eligible),'Effective');
 for(let j of all){let u=log[day(j)]||poll[day(j)];if(u)stamp=u.Available||u.Release;if(stamp)age[j]=(Date.parse(day(j))-Date.parse(stamp))/86400000}
 write(quick+call(dataRisk+' '+em(meta.Dating||X[k].Formula))+
 metrics([[L('First prints or event rows','首次值或事件'),l.length,L('Within selected range','选定区间')],[L('Median publication lag','发布滞后中位数'),fmt(quant(valid(g)),0),L('Calendar days after period label','距统计期标签的日历天')],[L('Max age','失效上限'),meta.MaxAgeDays,L('Calendar days · source rule','日历日 · 数据源规则')],[L('Value changes','数值变化'),changes.length,L('Includes the initial observation','包含初始值')]])+
 (l.length?grid(chart('lag',L('Period to availability','统计期至发布'),L('Long gaps may reflect archive coverage. Inspect the ledger.','长间隔可能源自档案覆盖，可查明细。')),chart('age',L('Age since new period','距最近新增统计期'),L('An old-period edit alone does not reset the clock.','仅修订旧值不会重置计时。'))):call(L('Vendor history only. The observed changes below can include backfills and do not establish a first-print calendar.','仅有供应商历史。以下为观测变化，可能包括回填，无法验证首次发布时间。')))+
 card(L('First releases or survey comparisons','首次发布或调查预期对比'),table(l.length?l.slice().reverse():changes.reverse().map(j=>({Date:day(j),Value:y[j]}))))+(lags.length?card(L('Archive changes including revisions','档案更新与修订'),table(c.slice().reverse())):'')+defs);
 if(l.length){plot('lag',[scatter(ar(l,'Effective'),g,ar(l,'Period'))],axis(calendar,L('Calendar days','日历日')));overlay('age',i,[s],[pick(age,i)],L('Days','天'))}
 }
 },L(['Levels & windows','Noise & turning points','Release ledger'],['水平与变换','噪声与拐点','发布日期与修订']))
}
function selectPage(){
 let s=X[jumpKey]?.Series||'All';jumpKey='';
 setup(L('Why retain a feature?','为什么选用一个特征'),L('Selection for a concept and evidence for an equity relationship are separate decisions. The diagnostic tables use the full archive.','按经济用途和按股票关系分别标注。以下是全历史研究诊断，每年实际入选的记录见构建页。'),
 any('ind',L('Indicator','指标'),Object.keys(S),s)+any('block',L('Category','类别'),ar(D.checks,'Block'))+choice('decision',L('Decision','分类'),[['All',tr('All')],['Concept',L('Used in a basket','进入篮子')],['Explore',L('Explore','探索')],['Redundant',L('Similar','冗余')],['Insufficient',L('Insufficient','质量不足')]],'All')+any('review',L('Equity review','股票复查'),['true','false'])+filter('query',L('Feature contains','特征搜索'))+choice('orderby',L('Descending','降序'),['WithinR','CrossR','Months','RevisionImpact','Outliers','Lag1','Refresh'],'Months'),()=>{
 let rows=D.checks.filter(v=>match('ind',v.Series)&&match('block',v.Block)&&match('decision',v.Decision)&&match('review',v.EquityReview)&&v.Feature.toLowerCase().includes(val('query').toLowerCase())).sort((a,b)=>(b[val('orderby')]??-Infinity)-(a[val('orderby')]??-Infinity)),set=new Set(ar(rows,'Feature')),d=rows.slice(0,16).map(v=>v.Feature),x=draw(d,months);
 note(months,L('Full archive · pairwise observations','全档案 · 成对样本'));
 let guide=card(L('Decision sequence','筛选顺序'),L('<b>A · Quality</b> Require 36 month ends, 80% daily coverage since first use and five distinct month-end readings for the descriptive flag. Investigate stale values, revisions, outliers and persistence below.<p><b>B–D · Redundancy and use</b> Signed baskets specify the economic role. A used feature keeps that label even if similar to another. Otherwise |r| ≥ 0.95 within its series flags a duplicate. Average linkage uses distance 1 − |r|, cut at 0.15 within and 0.30 across representative indicators. A low correlation alone earns no promotion.</p><b>E · Equity review</b> At least 20 disjoint outcomes, |r| ≥ 0.20, |ρ| ≥ 0.15, same sign and ≥75% agreement over at least three eras on any of nine exploratory comparisons. Trends and multiple testing can produce many false positives.','<b>A · 数据质量</b> 描述性标记要求36个月末、起始后日频覆盖率至少80%、月末至少5个不同值。另列陈旧、修订、异常值及持续性供检查。<p><b>B–D · 冗余和用途</b> 经济篮子预先规定变换及方向。已采用的变换即使相关性高也保留该用途。其余同指标 |r| ≥ 0.95 标记为冗余。层次聚类使用平均连接，距离为 1 − |r|，指标内和代表指标间分别以0.15和0.30截断。低相关本身不能证明有效。</p><b>E · 股票复查</b> 九种描述性比较中，任一组合满足至少20个不重叠结果、|r| ≥ 0.20、|ρ| ≥ 0.15、两者同向且至少三个时期中方向一致率≥75%。趋势与重复检验会带来假阳性。'));
 let pairs=D.pairs,lab=ar(pairs,'Left').map((k,j)=>k+' / '+pairs[j].Right);
 write(guide+metrics(['Concept','Redundant','Explore','Insufficient'].map((v,i)=>[L(['Used','Similar','Explore','Insufficient'][i],['进入篮子','相似变换','探索','质量不足'][i]),rows.filter(r=>r.Decision===v).length,L('Filtered features','当前筛选')]))+
 (d.length?grid(chart('selection',L('Selected features · first 16','筛选结果前16项'),L('Pearson r between month-end values. Check the full ledger for larger sets.','月末值 Pearson r，更多结果见明细。'),480),chart('trade',L('Stability or inertia?','稳定还是迟钝'),L('Each point is a feature. High persistence with few changes can reflect stale data.','每点一个特征。高自相关且很少变动可能来自数据陈旧。'),480)):'')+
 card(L('All decisions and nearest alternatives','筛选结果与同类替代'),table(rows,['Feature','Decision','UsedBy','AppliedTo','Fits','FirstFit','LastFit','EquityReview','Months','Coverage','Within','WithinR','Cluster','Cross','CrossR','Lag1','NoiseRatio','ResponseLag','Refresh','Outliers','MedianLag','MaxAge','RevisedShare','RevisionImpact','Confirmed','Conflicts']),L('WithinR and CrossR are absolute. RevisionImpact measures average absolute old-period edits in feature SD. Empty cells indicate missing evidence.','WithinR 和 CrossR 为绝对相关。修订冲击为旧期编辑平均绝对影响除以特征标准差。空白表示无证据。'))+
 detail(L('Equity evidence for filtered rows','筛选结果的股票关系明细'),table(D.eq.filter(v=>set.has(v.Feature)&&v.Review)))+
 chart('contrast',L('Fixed indicator contrasts · full archive','固定指标对照 · 全历史'),L('Each pair gives concurrent and one-month lead correlations. Different timing can make a close substitute useful.','每组为同期、左侧领先一月、右侧领先一月的相关系数。发布时差可能增加信息。'),390)+card(L('Incremental variance and median publication lags','增量方差与发布滞后中位数'),table(pairs),L('UniqueShare is 1 − r², the residual share against one linear comparator. Lags are calendar days.','UniqueShare 为 1 − r²，指相对另一个指标线性解释后的剩余方差占比。滞后按日历日计。'))+detail(L('Cross-series clusters','跨指标聚类'),table(D.clusters.slice().sort((a,b)=>a.Cluster-b.Cluster))));
 if(d.length){heat('selection',d,d,pair(x,x));plot('trade',[scatter(ar(rows,'Refresh'),ar(rows,'Lag1'),ar(rows,'Feature'))],axis(L('Changed sessions / available sessions','变动日占比'),L('Month-end lag 1 correlation','月末一阶相关')))}
 plot('contrast',['Correlation','LeftFirst','RightFirst'].map((k,j)=>({...bar(lab,ar(pairs,k),k,colors[j]),orientation:'h',x:ar(pairs,k),y:lab})),axis('Pearson r',''))
 })
}
