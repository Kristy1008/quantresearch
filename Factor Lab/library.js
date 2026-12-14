let shortlist=[];
try{shortlist=JSON.parse(localStorage.getItem('econ-list')||'[]').filter(k=>F[k])}catch{}
function mark(k){shortlist=shortlist.includes(k)?shortlist.filter(v=>v!==k):[...shortlist,k];try{localStorage.setItem('econ-list',JSON.stringify(shortlist))}catch{}render()}
const numeric=(k,label,v,step=.05)=>'<label>'+label+'<input type="number" id="'+k+'" step="'+step+'" value="'+v+'" onchange="render()"></label>';
function saveList(){
 let a=shortlist.map(k=>libRow(k)),cols=Object.keys(a[0]||F[keys[0]]);download([cols,...a.map(r=>cols.map(c=>r[c]))],'shortlist')
}
function libRow(k){
 let id=k+'|'+val('target')+'|'+H(),q=rels[id],v=fits[id];return {...F[k],Sessions:F[k].N,...q,OOS_N:v?.N,Skill:v?.Skill,Holm:v?.Holm}
}
function library(){
 let measures=['Pearson','Spearman','Beta','Spread','Consistency','N','Disjoint','Skill','Holm','Stability','Redundancy','ReleaseDays','ChangeDays','GDP_r','CFNAI_r'];
 setup(L('Research library','因子库与研究清单'),L('A different equity question can favor a different factor. Choose a metric and direction or keep the original economic order. Star any row to save a local shortlist.','不同的股票问题可以对应不同的因子。选择指标与排序，或保留经济分类原顺序。点击星号保存在本地清单。'),
 filter('q',L('Search factors','搜索'))+targetPick()+horizon()+any('section',tr('Section'),ar(D.factors,'Section'))+any('family',tr('Family'),ar(D.factors,'Family'))+any('type',tr('Concept'),ar(D.factors,'Concept'))+any('met',tr('Method'),methods)+any('interpret',tr('Interpretation'),ar(D.factors,'Interpretation'))+
 choice('show',L('List','范围'),[['All',tr('All')],['Core',L('Prior candidates','预设候选')],['Saved',L('Shortlist','收藏')]],'All')+choice('sort',L('Sort','排序'),['ID','Factor','Family','Method','First','Interpretation','Sessions',...measures],'ID')+choice('dir',L('Order','方向'),[['down','↓'],['up','↑']],'down')+choice('by',L('Filter metric','筛选指标'),measures,'Pearson')+numeric('lower',L('Min','下限'),'')+numeric('upper',L('Max','上限'),'')+numeric('sessions',L('Min sessions','最少交易日'),0,100)+numeric('stable',L('Min stability','稳定性下限'),'')+numeric('red',L('Max redundancy','冗余上限'),'')+numeric('time',L('Min release share','发布比例下限'),'')+choice('pageSize',L('Heatmap rows','热图行数'),[12,24,48],12)+numeric('pageN',L('Heatmap page','热图页码'),1,1),()=>{
 let t=val('target'),h=H(),col=val('sort'),m=val('by'),low=(k,v)=>!val(k)||good(v)&&v>=+val(k),high=(k,v)=>!val(k)||good(v)&&v<=+val(k);
 let rows=keys.map(libRow).filter(r=>(r.Factor+' '+r.Label+' '+r.ZH+' '+B[r.ID].Inputs).toLowerCase().includes(val('q').toLowerCase())&&match('section',r.Section)&&match('family',r.Family)&&match('type',r.Concept)&&match('met',r.Method)&&match('interpret',r.Interpretation)&&(val('show')==='All'||(val('show')==='Core'?r.Core:shortlist.includes(r.Factor)))&&low('lower',r[m])&&high('upper',r[m])&&low('sessions',r.Sessions)&&low('stable',r.Stability)&&high('red',r.Redundancy)&&low('time',r.ReleaseDays));
 if(col!=='ID')rows.sort((a,b)=>a[col]==null?b[col]==null?0:1:b[col]==null?-1:(val('dir')==='up'?1:-1)*(typeof a[col]==='string'?a[col].localeCompare(b[col]):a[col]-b[col]));
 let count=+val('pageSize'),pages=Math.max(1,Math.ceil(rows.length/count)),page=Math.min(pages,Math.max(1,Math.floor(+val('pageN')))),part=rows.slice((page-1)*count,page*count),ks=ar(part,'Factor'),tt=uniq(['Price','EPS','PE','NetEPS','PEpoints','VIX',t]),cols=['Factor',zh?'ZH':'Label','Family','Concept','Method','First','Last','Sessions','N','Disjoint','Pearson','Spearman','Beta','Spread','Consistency','Eras','OOS_N','Skill','Holm','GDP_r','GDP_N','GDP_ex_crises','GDP_ex_N','CFNAI_r','Core','Section','Stability','RotationFlags','Interpretation','Nearest','Redundancy','ReleaseDays','ChangeDays','LastValue','Version'];
 let tb=table(rows,cols);let n=0;tb=tb.replace('<thead><tr>','<thead><tr><th>☆</th>').replace(/<tr><td>/g,()=>{let k=rows[n++].Factor;return '<tr><td>'+button(shortlist.includes(k)?'★':'☆',"mark('"+k+"')")+button('↗',"jump('"+k+"',5)")+button('Σ',"jump('"+k+"',3)")+'</td><td>'});
 note(months,L('Pairwise complete origins · full archive','逐对有效的月末起点 · 全历史'));
 write('<div class="launch"><b>'+rows.length+' / '+keys.length+' · ★ '+shortlist.length+'</b>'+button(L('Export shortlist','导出收藏'),'saveList()')+button(L('Factor values CSV','因子日值 CSV'),"saveDaily()")+button(L('Features CSV','特征字典 CSV'),"saveFeatures()")+'</div>'+
 card(targetName(t)+' · '+unit(t)+' · h='+h,tb,L('↗ outcomes · Σ construction · N counts valid month ends. Spread is mean top minus bottom quintile. Consistency is sign agreement across eras of 12+ observations. Skill is historical OOS MSE improvement in %. Stability is the median adjacent loading cosine. GDP uses the first estimate for the reference quarter. CFNAI can share underlying inputs.','↗ 股票研究 · Σ 构建明细。N 为有效月末数，Spread 为最高和最低五分组均值差。Consistency 为至少12个观测的各时期方向一致率。Skill 是样本外 MSE 改善百分比。稳定性为逐年权重余弦中位数。GDP 按对应季度首次估计做经济对照，CFNAI 可能共享成分。'))+
 (ks.length?'<div class="launch">'+button('←',"pageMove(-1)")+' '+page+' / '+pages+' '+button('→',"pageMove(1)")+'</div>'+grid(chart('targets',L('Targets','目标对照')+' · h='+h,L('Monthly Pearson r. Select a sector target to add it to the columns.','月末 Pearson r。选择行业目标可添加一列。'),125+ks.length*28),chart('horiz',targetName(t)+' · '+unit(t),L('Columns change h in trading sessions. Green indicates positive correlation, rust indicates negative.','列为不同期限交易日数。绿色为正相关，棕色为负。'),125+ks.length*28)):'')+
 detail(L('Saved IDs','已收藏'),table(shortlist.map(libRow),cols)));
 if(ks.length){heat('targets',tt,ks,ks.map(k=>tt.map(t=>rels[k+'|'+t+'|'+h]?.Pearson)),.6);heat('horiz',A.hs.map(String),ks,ks.map(k=>A.hs.map(h=>rels[k+'|'+t+'|'+h]?.Pearson)),.6)}
 $('pageN').value=page;dash=ar(rows,'Factor')
 })
}
function pageMove(n){$('pageN').value=+val('pageN')+n;render()}
function saveDaily(){if(!dash.length)return;download([['Date',...dash],...dates.map((d,i)=>[d,...dash.map(k=>series(k)[i])])],'daily')}
function saveFeatures(){let cols=Object.keys(D.features[0]);download([cols,...D.features.map(v=>cols.map(k=>v[k]))],'definitions')}
