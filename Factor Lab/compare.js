function zvalue(r,x){return good(x)?r.Sign*Math.max(-A.cfg.clip,Math.min(A.cfg.clip,(x-r.Center)/r.Scale))-r.Offset:null}
function piece(r,i){let a=zvalue(r,series(r.Feature)[i]);return a===null?0:r.Weight*(r.Method==='Diffusion'?Math.sign(a):a)}
function scoreAt(w,i,drop=''){
 if(!w?.length)return null;
 let active=w.filter(r=>r.Series!==drop),u=uniq(ar(active,'Series')),seen=uniq(active.filter(r=>good(series(r.Feature)[i])).map(r=>r.Series));
 if(seen.length<Math.max(2,Math.ceil(u.length/2)))return null;
 let k=w[0].Method,c=drop?(k.startsWith('PC')?Math.sqrt(sum(active.map(v=>v.Weight**2))):sum(ar(active,'Weight'))):1;
 return c>0?sum(active.map(v=>piece(v,i)))/c:null
}
const versions=()=>choice('vintage',L('Estimation through','估计截至'),[['live',L('As of each year','逐年历史')],...uniq(ar(D.weights,'Vintage')).sort().reverse().map(v=>[v,(v-1)+'-12'])],'live');
function selectedFactor(){return val('basket')+'_'+val('method')}
function fcontrols(k){let f=F[k];return choice('basket',L('Economic basket','经济篮子'),D.baskets.map(v=>[v.ID,tr(v.Family)+' / '+(zh?v.ZH:v.Label)]),f.ID)+choice('method',L('Method','构建方法'),methods,f.Method)}
const byYear=(k,i)=>wmap[k]?.[val('vintage')==='live'?year(i):+val('vintage')],frozen=()=>val('vintage')!=='live',factorsAt=(k,i)=>k==='Custom'?custom()[i]:frozen()?scoreAt(byYear(k,i),i):series(k)[i],weightRows=(k,i)=>byYear(k,i)?.map(r=>({...r,Input:series(r.Feature)[i],Contribution:piece(r,i)}))||[];
const frozenNote=()=>frozen()?L('Retrospective fixed fit through December ','回溯套用固定参数，训练截至12月 ')+(+val('vintage')-1)+L('. Earlier values use later information.','。此前数值含事后信息。'):L('Historical annual fits. Holdings reflect the final selected date.','逐年拟合，明细显示区间末日权重。');
function construct(){
 let k=F[jumpKey]?jumpKey:'LaborStrength_Balanced';jumpKey='';
 setup(L('Inside a factor','拆解一个因子'),fitText,fcontrols(k)+versions()+range(),()=>{
 let k=selectedFactor(),f=F[k],i=ix(),j=i.at(-1);if(!i.length)return write(call(insufficient));
 let vv=frozen()?+val('vintage'):year(j),w=weightRows(k,j),g=groups[k],s=D.scree.filter(r=>r.ID===f.ID&&r.Vintage===vv),gate=D.gate.filter(r=>r.ID===f.ID&&r.Vintage===vv),names=ar(w,'Feature'),d=D.sens.find(r=>r.Factor===k),allnames=uniq(ar(g,'Feature')),v=Object.keys(wmap[k]),x=i.map(j=>factorsAt(k,j)),a=i.filter((j,n)=>good(x[n]));
 note(i,k+' · '+frozenNote());
 let guide=call('<b>'+fLabel(k)+'</b> · '+methodsText[f.Method]+' '+frozenNote()+' '+button(L('Compare','比较'),"jump('"+k+"',4)")+' '+button(L('Equity outcomes','股票相关性'),"jump('"+k+"',5)")+'<p>'+(zh?B[f.ID].ZHReason:B[f.ID].Mechanism)+'</p><p>'+B[f.ID].Inputs+'</p>');
 let eligibility=card(L('Entry gate','年度入选记录')+' · '+vv,table(gate),L('N is observed months. Span starts with the first observation in the training window. An eligible input can be omitted by the subset rule.','N 为可用月份，Span 从窗口内首次可用月起算。经济子集可进一步缩减合格输入。'));
 if(sub===3)return referenceView(k,i,guide);
 if((!w.length||!a.length)&&sub!==2)return write(guide+call(insufficient)+eligibility);
 let last=a.at(-1),z=last===undefined?[]:weightRows(k,last);
 if(sub===0){
 write(guide+metrics([[L('First eligible','最早可用'),day(a[0]),L('Selected range','所选区间')],[L('Observed sessions','可用交易日'),fmt(a.length,0),pct(a.length/i.length)],[L('Last score','最后分数'),fmt(factorsAt(k,last),3),day(last)],[L('Components','输入数量'),w.length,uniq(ar(w,'Series')).length+L(' indicators',' 个指标')]])+
 chart('fline',fLabel(k),L('The line is the sum of contributions when enough indicators are available. Gaps denote failed availability.','合格交易日各分项贡献之和，断线表示覆盖不足。'))+
 grid(chart('load',L('Signed exposure','带经济方向的权重')+' · '+vv,L('Weight × direction. For diffusion the sign acts before aggregation.','权重乘方向。扩散法在加总前取符号。')),chart('last',L('Contribution','分项贡献')+' · '+day(last),L('Sum across rows to recover the last observed score.','各项相加得到最后可用的因子分数。')))+
 chart('history',L('Contributions through time','历史贡献分解'),L('Daily component scores × weights. Is a move broad or concentrated?','各分项日分数乘权重，可识别变化来自单一指标还是共同推动。'),355)+card(L('Training parameters and current decomposition','训练参数和分解')+' · '+day(last),table(z,['Feature','Sign','Weight','Input','Contribution','Center','Scale','Offset','TrainN','First','TrainEnd','InputCorr']))+eligibility);
 overlay('fline',i,[k],[x],score);
 for(let [id,u,c,l] of [['load',w,w.map(r=>r.Weight*r.Sign),L('Signed weight','有向权重')],['last',z,ar(z,'Contribution'),score]])plot(id,[bar(ar(u,'Feature'),c)],axis('',l));
 let h=allnames.map(n=>i.map((j,l)=>{let r=byYear(k,j)?.find(t=>t.Feature===n);return good(x[l])?(r?piece(r,j):0):null}));overlay('history',i,allnames,h,score)
 }else if(sub===1){
 let map=v.map(y=>wmap[k][y]),s1=wmap[f.ID+'_PC1']?.[vv]||[],s2=wmap[f.ID+'_PC2']?.[vv]||[],t=ar(s1,'Feature'),sensitivity=D.sens.filter(r=>F[r.Factor].ID===f.ID);
 note([idx.get(w[0].First),idx.get(w[0].TrainEnd)],L('Full fit diagnostic · history charts span all available fits','训练窗口诊断 · 历史图使用所有可用版本'));
 write(guide+grid(chart('scree',L('Variance by component','各主成分解释度')+' · '+vv,L('The remaining share is squared reconstruction error as a fraction of total training variation.','剩余占比是相对于训练总波动的平方重构误差。')),chart('pccorr',L('Which inputs define the axes?','主成分代表什么')+' · '+vv,L('Pearson r with the signed standardized training inputs. PC2 can be a contrast between groups.','与训练期带方向标准化输入的 Pearson r。PC2 可能体现组间差异。')))+
 chart('map',L('Weight history','权重演变')+' · '+k,L('Columns are application years and rows are transformations. Empty cells are outside the fit.','列为使用年份，行为变换。空白代表未入选。'),Math.max(300,allnames.length*38))+
 chart('cos',L('Does the loading direction persist?','载荷方向是否稳定'),L('Cosine with prior weights projected on the new set. A higher alternative PC overlap can signal switching.','将上年权重投影到当年集合后算余弦。若与另一主成分更接近，可能换轴。'))+
 card(L('Replay at the same 2024-12-31 observation','固定 2024-12-31 观测的敏感性'),table(sensitivity),L('Weights through Dec 2024 versus Dec 2025. Weight holds common features and 2024 scaling fixed. Next change scaling, then add the two universe adjustments. Revision is zero by design. Coverage affects eligibility and scaling.','比较截至2024和2025年末的估计。Weight 固定交集输入及旧标准化，只变权重。Scaling 更换标准化，Universe 合并移出与加入的影响。同一快照修订为零，覆盖变化体现在资格和参数。'))+
 detail(L('Scree data and residuals','重构误差明细'),table(s)));
 plot('scree',[bar(ar(s,'PC'),ar(s,'Share'),L('Individual','单项'),jade),line(ar(s,'PC'),ar(s,'Cumulative'),L('Cumulative','累计'),navy)],{xaxis:{...title('PC'),dtick:1},yaxis:{tickformat:'.0%',range:[0,1.05]}});
 heat('pccorr',['PC1','PC2'],t,t.map(n=>[s1,s2].map(a=>a.find(v=>v.Feature===n)?.InputCorr)));
 heat('map',v,allnames,allnames.map(n=>map.map(a=>a.find(v=>v.Feature===n)?.Weight??null)),1,map.length>17?allnames.map(()=>v.map(()=>'')):null);
 plot('cos',['PriorCosine','OtherPC'].map((k,j)=>line(v,map.map(a=>a[0][k]),k,colors[j])),axis(L('Application year','使用年'),L('Cosine','余弦')))
 }else{
 let parts=['News','Revision','Refit','Expiry'],live=i.filter(j=>good(series(k)[j])),data=parts.map(p=>pick(series(k+'|'+p),live)),release=pick(series(k+'|Release'),live),tot=parts.map((p,n)=>sum(valid(data[n]).map(Math.abs))),marks=live.map((j,n)=>({Date:day(j),Release:release[n],Count:series(k+'|Count')[j],Value:series(k)[j],...Object.fromEntries(parts.map((p,l)=>[p,data[l][n]]))})).filter(v=>v.Release||parts.some(p=>Math.abs(v[p])>1e-10)).reverse();
 if(!live.length)return write(call(insufficient));let compareTime=D.timing.filter(r=>r.Factor===k),lagged=series('Late|'+k),wait=lagged.length?lagged:series(k);
 note(live,L('Historical fits only · release flags exclude archive seeds','仅逐年历史 · 发布计数不含初始档案'));
 write(call(fLabel(k)+' · '+L('Attribution always follows the original year-by-year fit. Published vendor series have no verified release flag. The change in a vendor mark or a rolling news window is included in News.','归因始终使用当年的原始参数。供应商指数没有已验证的发布标记。News 包括供应商报价以及滚动意外窗口的变化。'))+
 metrics([[L('Fresh release days','新增发布日'),pct(mean(release)),sum(release)+' / '+live.length],...parts.slice(0,3).map((p,j)=>[p,valid(data[j]).filter(x=>Math.abs(x)>1e-10).length,L('Days with impact','产生影响的天数')])])+
 chart('flow',L('What changed today?','哪些信息改变了因子'),L('Daily changes in score units. Reprice yesterday at new parameters, process old edits, then new values and availability loss.','按分数单位拆解日变化。先重估昨日读数，再处理旧期修订、新值和失效。'))+
 grid(chart('abs',L('Total absolute movements','累计绝对变动'),L('Sum of absolute daily contributions. Offsetting shocks can cancel in the net series.','各来源绝对日变动之和。方向相反的冲击可能抵消。')),chart('live',L('Observed inputs','可用输入'),L('Count distinct active series. A coverage break can interrupt the factor.','可用指标去重计数，覆盖不足会造成断档。')))+chart('late',L('What if publication timing is delayed?','如果等到两个日期都过去'),L('Fixed historical weights. For disputed dates, hold the prior input through the later publication date. Look for changes in timing and magnitude.','固定每年权重。日期有分歧时旧输入延用至较晚的发布日期，比较时点和幅度差异。'))+card(L('Full history · calendar sensitivity','全历史 · 日期敏感性'),table(compareTime),L('Changed counts affected sessions. The three pairs show matched month-end correlations with 126-session outcomes, original and delayed. This scenario can hold an old value past normal expiry.','Changed 为受影响交易日数。三组系数分别为原版、推迟版与随后126日结果的共同月末相关。此情景可能使旧值超过通常失效时间。'))+card(L('Daily attribution ledger','每日变动归因'),table(marks)));
 overlay('late',i,[L('Original','原日期'),L('Later','取较晚')],[pick(series(k),i),pick(wait,i)],score);
 overlay('flow',live,parts,data,L('Δ score','分数变动'));plot('abs',[bar(parts,tot)],axis('',L('Σ |Δ score|','累计绝对分数变化')));overlay('live',live,['N'],[pick(series(k+'|Count'),live)],'N')
 }
 },L(['Score & inputs','PCA & vintages','Daily updates','Economic checks'],['分数与分解','主成分与版本','每日更新归因','经济参照']))
}
let recipe={version:A.cfg.version,mode:'Weighted',items:[{Feature:'PAYEMS__Jobs3',weight:1,sign:1},{Feature:'UNRATE__Raw',weight:1,sign:-1},{Feature:'ICSA__MA4',weight:1,sign:-1}]},built=null;
function validated(r){return r?.version===A.cfg.version&&['Weighted','EW'].includes(r.mode)&&Array.isArray(r.items)&&r.items.length>0&&r.items.every(v=>inputs.includes(v.Feature)&&good(v.weight)&&v.weight>=0&&[1,-1].includes(v.sign))&&new Set(ar(r.items,'Feature')).size===r.items.length}
try{let r=JSON.parse(localStorage.getItem('econ-config'));if(validated(r))recipe=r}catch{}
function custom(){
 if(built)return built;
 built=all.map(()=>null);
 for(let group of Object.values(allByYear)){
 let m=months.filter(i=>i<group[0]).slice(-A.cfg.months),w=[];
 for(let item of recipe.items){
 let a=pick(series(item.Feature),m),x=valid(a),u=mean(x),s=Math.sqrt(mean(x.map(v=>(v-u)**2))),n=x.length;
 if(n<A.cfg.minimum||n/(a.length-a.findIndex(good))<A.cfg.coverage||!(s>1e-9))continue;
 let sign=item.sign,v=recipe.mode==='EW'?1:item.weight;if(!v)continue;
 let r={Feature:item.Feature,Series:X[item.Feature].Series,Weight:v,Sign:sign,Center:u,Scale:s,Offset:0};r.Offset=sum(x.map(t=>zvalue(r,t)))/m.length;w.push(r)
 }
 let total=sum(ar(w,'Weight'));if(total)for(let r of w)r.Weight/=total;
 for(let j of group)built[j]=scoreAt(w,j)
 }
 return built
}
const allByYear=all.reduce((a,i)=>{(a[year(i)]??=[]).push(i);return a},{});
function edit(n,k,v){if(n===-1)recipe.mode=v;else if(k==='remove')recipe.items.splice(n,1);else if(k==='add'){if(X[v]&&!recipe.items.some(t=>t.Feature===v))recipe.items.push({Feature:v,weight:1,sign:1})}else recipe.items[n][k]=Math.max(k==='weight'?0:-1,+v||0);built=null;render()}
function exportConfig(){
 try{localStorage.setItem('econ-config',JSON.stringify(recipe))}catch{}
 let a=document.createElement('a');a.download='custom.json';a.href=URL.createObjectURL(new Blob([JSON.stringify(recipe,null,2)],{type:'application/json'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
async function importConfig(e){try{let r=JSON.parse(await e.files[0].text());if(!validated(r))throw 1;recipe=r;built=null;render()}catch{alert(L('Invalid configuration. Check the version, signs and feature IDs.','请检查配置版本、方向和特征编号。'))}}
function builder(){
 return card(L('Custom economic basket','自建经济篮子'),'<div class="band">'+search('plus',L('Find series or feature ID','搜索指标或特征编号'),inputs,'','')+button(L('+ Add','＋ 加入'),"edit(0,'add',val('plus'))")+choice('agg',L('Aggregation','加总'),[['Weighted',L('Relative weights','自定相对权重')],['EW',tr('EW')]],recipe.mode,"edit(-1,'mode',this.value)")+'</div>'+recipe.items.map((r,j)=>'<div class="band"><b>'+r.Feature+'</b><span>'+tr(X[r.Feature].Section)+' · '+em(X[r.Feature].Formula)+'</span>'+choice('sg'+j,tr('Sign'),[[1,'+'],[-1,'−']],r.sign,"edit("+j+",'sign',this.value)")+'<label>'+tr('Weight')+'<input type="number" min="0" step=".1" value="'+r.weight+'" '+(recipe.mode==='EW'?'disabled':'')+' onchange="edit('+j+',\'weight\',this.value)"></label>'+button('×',"edit("+j+",'remove')")+'</div>').join('')+'<hr><div class="band">'+button(L('Save JSON','保存 JSON'),'exportConfig()')+'<label>'+L('Load JSON','导入 JSON')+'<input type="file" onchange="importConfig(this)" accept=".json"></label>'+button(L('Full CSV','全样本 CSV'),"download([['Date','Custom'],...custom().map((v,i)=>[day(i),v])],'custom')")+button(L('Test custom','检验自建因子'),"jump('Custom',5)")+'</div><p>'+L('For a new PCA fit, place the JSON in Factor Lab and run ','如需重新估计 PCA，请将 JSON 放在 Factor Lab 后执行 ')+'<code>python custom.py custom.json</code></p>',fitText+' '+L('Relative weights are normalized over eligible inputs each year. PCA uses signs and eligible inputs only.','相对权重按每年合格输入归一。PCA 只使用方向与合格输入。'))
}
function rolling(x,y,n,ranked=false){
 let out=x.map(()=>null);
 for(let j=n-1;j<x.length;j++){let a=x.slice(j-n+1,j+1),b=y.slice(j-n+1,j+1);if(valid(a).length===n&&valid(b).length===n)out[j]=ranked?corr(ranks(a),ranks(b)):corr(a,b)}
 return out
}
function compare(){
 let k=F[jumpKey]?jumpKey:'LaborStrength_Balanced';jumpKey='';
 let init=uniq([k,F[k].ID+'_PC1',F[k].ID+'_EW','LaborPulse_Balanced','Layoffs_Balanced']);
 setup(L('Compare construction choices','因子对照与自建'),L('Choose across baskets and methods. Hold Ctrl or ⌘ for multiple selections. The first listed factor anchors comparisons.','可跨类别、跨方法选择。按 Ctrl 或 ⌘ 多选，按列表顺序以第一项为对照基准。'),multi('compareSet',L('Factor variants','因子版本'),keys.map(k=>[k,fLabel(k)]),init)+versions()+choice('units',L('Display','单位'),['Score','Z'],'Z')+choice('shared',L('Coverage','样本'),[['matched',L('Matched','共同')],['max',L('All available','最长')]],'matched')+choice('cycles',L('Shock shading','事件底色'),['On','Off'],'On')+choice('roll',L('Rolling months','滚动月数'),[24,36,60,120],60)+range(),()=>{
 let ks=chosen('compareSet');if(sub===2)ks=['Custom',...ks];if(!ks.length)return write(call(insufficient));
 let i=ix(months),a=ks.map(k=>i.map(j=>factorsAt(k,j))),show=i.map((j,n)=>a.every(v=>good(v[n]))),common=i.filter((v,j)=>show[j]),z=val('units')==='Z',u=z?std:score;
 if(val('shared')==='matched'){i=common;a=a.map(v=>v.filter((t,j)=>show[j]))}
 let x=z?a.map(norm):a,names=ks.map(fLabel),anchor=ks.find(k=>F[k]),j=ix().at(-1),w=ks.map(k=>k==='Custom'||j===undefined?[]:weightRows(k,j)),shapes=val('cycles')==='On'?[['2008-01','2010-01'],['2020-01','2022-01'],['2022-01','2024-01']].map(([x0,x1],j)=>({type:'rect',x0,x1,yref:'paper',y0:0,y1:1,fillcolor:colors[j+1],opacity:.075,line:{width:0},layer:'below'})):[];
 note(i,L('Month ends · ','月末 · ')+frozenNote());
 let top=(sub===2?builder():'')+call(L('Common month ends ','共同月末 ')+common.length+' · '+L('Display z uses the selected dates only. Shading marks 2008–09, 2020–21 and 2022–23.','展示用 z 仅用选定日期。阴影标注2008–09、2020–21、2022–23。')+(sub===2?L(' Custom always uses annual fits.',' 自建值始终逐年拟合。'):''));
 if(!i.length||!a.some(v=>valid(v).length))return write(top+call(insufficient));
 let docs=ks.map((k,n)=>k==='Custom'?'':detail(fLabel(k)+' · '+k,methodsText[F[k].Method]+'<p>'+(zh?B[F[k].ID].ZHReason:B[F[k].ID].Mechanism)+'</p><p>'+B[F[k].ID].Inputs+'</p>'+table(w[n],['Feature','Sign','Weight','Input','Center','Scale','Contribution','TrainEnd'])+button(L('History','历史分解'),"jump('"+k+"',3)"))).join('');
 if(sub===1){
 let names=uniq(w.flatMap(w=>ar(w,'Feature'))),fund=w[ks.indexOf(anchor)]||[],ids=uniq(ar(fund,'Series')),peers=methods.map(v=>F[anchor].ID+'_'+v),p=peers.map(k=>i.map(j=>factorsAt(k,j))),impact=ids.map(d=>i.map(j=>{let y=scoreAt(byYear(anchor,j),j,d),x=factorsAt(anchor,j);return good(x)&&good(y)?y-x:null}));
 write(top+chart('method',L('One basket, six methods','同一篮子的六种方法')+' · '+F[anchor].ID,L('Coincident curves indicate that weighting makes little difference here.','曲线重合表示这种权重差异影响较小。'))+chart('exclude',L('Remove one indicator','逐一去掉指标')+' · '+anchor,L('Reduced score minus full score. Rescale remaining weights by their sum or L2 norm for PCA. Hold fitted directions fixed. Gaps mean too few indicators.','删减分数减完整分数。余下权重按和或 PCA 的二范数重标，方向固定，不重新估计。指标不足时留空。'))+
 chart('loadings',L('Signed weights at the selected end date','区间末日有向权重')+' · '+day(j),L('Compare indicator concentration across columns. Units differ between PCA and unit-sum weights.','比较各列权重集中度，PCA 与加总为一的权重尺度不同。'),Math.max(330,names.length*27))+docs);
 overlay('method',i,methods,z?p.map(norm):p,u,{shapes});overlay('exclude',i,ids,impact,L('Δ score','分数差'));heat('loadings',ks,names,names.map(n=>w.map(a=>{let t=a.find(v=>v.Feature===n);return t?t.Weight*t.Sign:null})));return
 }
 write(top+chart('vs',L('Where do the series diverge?','哪些时候因子分化'),L('Compare the timing and sign of large moves.','对照大幅变动的时点与方向。'),380)+grid(chart('vsCorr',L('Pairwise Pearson r','两两 Pearson r'),L('Near-unit correlations signal overlapping information.','接近正负1表示信息重叠。'),Math.max(340,ks.length*34)),chart('stability',L('Correlation to first','与首项的滚动相关')+' · '+val('roll')+' obs',L('Rolling complete observations. A sign change can indicate a different transmission channel.','滚动完整观测，符号转变可能意味着传导关系改变。')))+grid(chart('freq',L('Historical distribution','历史分布'),L('Compare skew and dispersion.','比较偏态和离散度。')),chart('turns',L('Reversals','转折时点'),turnText))+docs+ks.map((k,j)=>chart('panel'+j,names[j],L('Individual reading on the common calendar.','按相同日历展示单项。'),230)).join(''));
 overlay('vs',i,names,x,u,{shapes});heat('vsCorr',ks,ks,pair(a,a));overlay('stability',i,names.slice(1),a.slice(1).map(v=>rolling(v,a[0],+val('roll'))),'Pearson r',{yaxis:{range:[-1,1]}});
 hist('freq',names,x,u);turnplot('turns',i,ks,a);x.forEach((v,n)=>overlay('panel'+n,i,[names[n]],[v],u,{shapes,xaxis:{range:[day(i[0]),day(i.at(-1))]}}))
 },L(['Overlay & panels','Weights & sensitivity','Custom builder'],['叠加与分图','权重和敏感性','自建因子']))
}
