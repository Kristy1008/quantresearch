let shortlist=[];
try{shortlist=JSON.parse(localStorage.getItem('econ-list')||'[]').filter(k=>D.register.some(r=>r.Factor===k))}catch{}
function mark(k){shortlist=shortlist.includes(k)?shortlist.filter(v=>v!==k):[...shortlist,k];try{localStorage.setItem('econ-list',JSON.stringify(shortlist))}catch{}render()}
const numeric=(k,label,v,step=.05)=>'<label>'+label+'<input type="number" id="'+k+'" step="'+step+'" value="'+v+'" onchange="render()"></label>';
function saveList(){
 let a=shortlist.map(k=>libRow(k)),cols=Object.keys(a[0]||F[keys[0]]);download([cols,...a.map(r=>cols.map(c=>r[c]))],'shortlist')
}
function libRow(k){
 let id=k+'|'+val('target')+'|'+H(),q=rels[id],v=fits[id];return {...registry[k],Sessions:registry[k].N,...q,OOS_N:v?.N,Skill:v?.Skill,Holm:v?.Holm}
}
function library(){
 let measures=['Pearson','Spearman','Beta','Spread','Consistency','N','Disjoint','Skill','Holm','Stability','Redundancy','ReleaseDays','ChangeDays','GDP_r','CFNAI_r'];
 setup('Research library','A different equity question can favor a different factor. Choose a metric and direction or keep the original economic order. Star any row to save a local shortlist.',
 filter('q','Search factors')+targetPick()+horizon()+any('section',tr('Section'),ar(D.register,'Section'))+any('family',tr('Family'),ar(D.register,'Family'))+any('type',tr('Concept'),ar(D.register,'Concept'))+any('met',tr('Method'),ar(D.register,'Method'))+any('interpret',tr('Interpretation'),ar(D.register,'Interpretation'))+
 choice('show','List',[['All',tr('All')],['Core','Prior candidates'],['Saved','Shortlist']],'All')+choice('sort','Sort',['ID','Factor','Family','Method','First','Interpretation','Sessions',...measures],'ID')+choice('dir','Order',[['down','↓'],['up','↑']],'down')+choice('by','Filter metric',measures,'Pearson')+numeric('lower','Min','')+numeric('upper','Max','')+numeric('sessions','Min sessions',0,100)+numeric('stable','Min stability','')+numeric('red','Max redundancy','')+numeric('time','Min release share','')+choice('pageSize','Heatmap rows',[12,24,48],12)+numeric('pageN','Heatmap page',1,1),()=>{
 let t=val('target'),h=H(),col=val('sort'),m=val('by'),low=(k,v)=>!val(k)||good(v)&&v>=+val(k),high=(k,v)=>!val(k)||good(v)&&v<=+val(k);
 let rows=catalogIds.map(libRow).filter(r=>(r.Factor+' '+r.Label+' '+r.ZH+' '+r.Inputs).toLowerCase().includes(val('q').toLowerCase())&&match('section',r.Section)&&match('family',r.Family)&&match('type',r.Concept)&&match('met',r.Method)&&match('interpret',r.Interpretation)&&(val('show')==='All'||(val('show')==='Core'?r.Core:shortlist.includes(r.Factor)))&&low('lower',r[m])&&high('upper',r[m])&&low('sessions',r.Sessions)&&low('stable',r.Stability)&&high('red',r.Redundancy)&&low('time',r.ReleaseDays));
 if(col!=='ID')rows.sort((a,b)=>a[col]==null?b[col]==null?0:1:b[col]==null?-1:(val('dir')==='up'?1:-1)*(typeof a[col]==='string'?a[col].localeCompare(b[col]):a[col]-b[col]));
 let count=+val('pageSize'),pages=Math.max(1,Math.ceil(rows.length/count)),page=Math.min(pages,Math.max(1,Math.floor(+val('pageN')))),part=rows.slice((page-1)*count,page*count),ks=ar(part,'Factor'),tt=uniq(['Price','EPS','PE','NetEPS','PEpoints','VIX',t]),cols=['Factor','Label','Family','Concept','Method','First','Last','Sessions','N','Disjoint','Pearson','Spearman','Beta','Spread','Consistency','Eras','OOS_N','Skill','Holm','GDP_r','GDP_N','GDP_ex_crises','GDP_ex_N','CFNAI_r','Core','Section','Stability','RotationFlags','Interpretation','Nearest','Redundancy','ReleaseDays','ChangeDays','LastValue','Version'];
 let tb=table(rows,cols);let n=0;tb=tb.replace('<thead><tr>','<thead><tr><th>☆</th>').replace(/<tr><td>/g,()=>{let k=rows[n++].Factor;return '<tr><td>'+button(shortlist.includes(k)?'★':'☆',"mark('"+k+"')")+button('↗',"jump('"+k+"',5)")+button('Σ',"jump('"+k+"',3)")+'</td><td>'});
 note(months,'Pairwise complete origins · full archive');
 write('<div class="launch"><b>'+rows.length+' / '+catalogIds.length+' · ★ '+shortlist.length+'</b>'+button('Export shortlist','saveList()')+button('Factor values CSV',"saveDaily()")+button('Features CSV',"saveFeatures()")+'</div>'+
 card(targetName(t)+' · '+unit(t)+' · h='+h,tb,'↗ outcomes · Σ construction · N counts valid month ends. Spread is mean top minus bottom quintile. Consistency is sign agreement across eras of 12+ observations. Skill is historical OOS MSE improvement in %. Stability is the median adjacent loading cosine. GDP uses the first estimate for the reference quarter. CFNAI can share underlying inputs.')+
 (ks.length?'<div class="launch">'+button('←',"pageMove(-1)")+' '+page+' / '+pages+' '+button('→',"pageMove(1)")+'</div>'+grid(chart('targets','Targets'+' · h='+h,'Monthly Pearson r. Select a sector target to add it to the columns.',125+ks.length*28),chart('horiz',targetName(t)+' · '+unit(t),'Columns change h in trading sessions. Green indicates positive correlation, rust indicates negative.',125+ks.length*28)):'')+
 detail('Saved IDs',table(shortlist.map(libRow),cols)));
 if(ks.length){heat('targets',tt,ks,ks.map(k=>tt.map(t=>rels[k+'|'+t+'|'+h]?.Pearson)),.6);heat('horiz',A.hs.map(String),ks,ks.map(k=>A.hs.map(h=>rels[k+'|'+t+'|'+h]?.Pearson)),.6)}
 $('pageN').value=page;dash=ar(rows,'Factor')
 })
}
function pageMove(n){$('pageN').value=+val('pageN')+n;render()}
function saveDaily(){if(!dash.length)return;download([['Date',...dash],...dates.map((d,i)=>[d,...dash.map(k=>series(k)[i])])],'daily')}
function saveFeatures(){let cols=Object.keys(D.features[0]);download([cols,...D.features.map(v=>cols.map(k=>v[k]))],'definitions')}
