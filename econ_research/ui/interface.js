const sections=[['Macro dashboard',0,14,15,16],['Features',7,1,2],['Factors',17,3,4,6],['Equity relationships',8,5],['Regimes & sectors',9],['Macro analogs',10],['Earnings & valuation',11],['Backtests',13],['Data & methods',12]];
const topId=n=>sections.findIndex(s=>s.slice(1).includes(n)),registry=by(D.register,'Factor'),coreIds=ar(D.core,'Factor'),catalogIds=Object.keys(registry),sectorsList=A.cfg.sectors;
const views={},pickers={},labels=['Weak / low','Weak / high','Strong / low','Strong / high'],statesOpt=labels.map((v,j)=>[String(j),v,'Growth / inflation']),hOpt=A.hs.map(h=>[String(h),h+' sessions · '+(h/21)+'M','Outcome window']),targetOpt=targets.map(t=>[t,targetName(t),t.includes('_')?'Sector · '+t.split('_')[1]:'Index measures']);
const factorOpt=catalogIds.map(k=>[k,k+' · '+registry[k].Label,(coreIds.includes(k)?'01 Core':registry[k].Family)+' / '+registry[k].Concept]),featureOpt=inputs.map(k=>[k,k+' · '+S[X[k].Series].Name,X[k].Block+' / '+X[k].Series]);
const fUnit=k=>X[k]?.Unit||registry[k]?.Unit||'score',numOpt=a=>a.map(x=>[String(x),String(x),'Options']),sel=id=>pickers[id]?.values||[];
let initializing=false;
function ms(id,label,opts,init){
 let opt=opts.map(t=>Array.isArray(t)?t:[t,t,'Options']),values=init.map(String).filter(k=>opt.some(a=>a[0]===k));
 pickers[id]={opt,values,initial:values.slice()};
 return '<div class="picker" id="pick_'+id+'"><span class="msHead">'+label+'</span><button class="pickTop" onclick="togglePick(\''+id+'\')"></button><div class="tags"></div><div class="pickPop"><input type="search" placeholder="Find by name, category or ID" oninput="showOptions(\''+id+'\')"><div class="tools">'+['Select all matches','Clear','Reset'].map((v,j)=>button(v,"batchPick('"+id+"',"+j+")")).join('')+'</div><div class="items"></div></div></div>'
}
function togglePick(id){
 let box=$('pick_'+id),open=box.classList.contains('open');closePickers();
 if(open)return;box.classList.add('open');let pop=box.querySelector('.pickPop');pop.style.left=Math.min(0,innerWidth-12-box.getBoundingClientRect().left-pop.offsetWidth)+'px';
 showOptions(id);box.querySelector('input').focus()
}
function closePickers(){document.querySelectorAll('.picker.open').forEach(v=>v.classList.remove('open'))}
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.picker'))closePickers()});
document.addEventListener('keydown',e=>{if(e.key==='Escape')closePickers()});
function refreshPick(id){
 let box=$('pick_'+id),p=pickers[id],a=p.values,caption=a.length===1?p.opt.find(t=>t[0]===a[0])?.[1]:null;
 box.querySelector('.pickTop').innerHTML='<b>⌄</b>'+em(caption||a.length+' selected');
 box.querySelector('.tags').innerHTML=a.slice(0,5).map(k=>button(em(k)+' ×',"toggleOne('"+id+"','"+k+"')")).join('')+(a.length>5?' +'+(a.length-5):'');
 if(box.classList.contains('open'))showOptions(id)
}
function filtered(id){let term=$('pick_'+id).querySelector('input').value.toLowerCase().trim();return pickers[id].opt.filter(r=>term.split(/\s+/).every(t=>r.join(' ').toLowerCase().includes(t)))}
function showOptions(id){
 let a=filtered(id),set=new Set(sel(id)),box=$('pick_'+id).querySelector('.items'),scroll=box.scrollTop;
 box.innerHTML=Object.entries(grouped(a,2)).map(([tag,v])=>'<h4>'+em(tag)+'</h4>'+v.map(([k,l])=>'<label><input type="checkbox" value="'+em(k)+'" '+(set.has(k)?'checked':'')+' onchange="toggleOne(\''+id+'\',this.value)">'+em(l)+'</label>').join('')).join('')||'No matches';
 box.scrollTop=scroll
}
function toggleOne(id,k){let a=sel(id);pickers[id].values=a.includes(k)?a.filter(v=>v!==k):[...a,k];refreshPick(id);render()}
function batchPick(id,n){let p=pickers[id];p.values=n===0?uniq([...p.values,...ar(filtered(id),0)]):n===1?[]:p.initial.slice();refreshPick(id);render()}
function persistView(){
 if(initializing)return;
 let m={},opts={};
 for(let [id,p] of Object.entries(pickers))if($('pick_'+id))m[id]=p.values.slice();
 document.querySelectorAll('#selectors select[id],#selectors input[id]').forEach(el=>opts[el.id]=el.multiple?chosen(el.id):el.value);
 views[route]={m,opts,sub}
}
function restoreView(){
 let v=views[route]||{};initializing=true;
 if(route===1&&v.opts?.sid&&S[v.opts.sid])$('featureslot').innerHTML=multi('trans','Windows · Ctrl / ⌘ to overlay',fopts(v.opts.sid),v.opts.trans||[]);
 for(let [id,p] of Object.entries(pickers))if($('pick_'+id)){
 let validKeys=new Set(ar(p.opt,0));if(Array.isArray(v.m?.[id]))p.values=uniq(v.m[id].filter(k=>validKeys.has(k)));refreshPick(id)}
 for(let [k,value] of Object.entries(v.opts||{})){
 let el=$(k);if(!el||!el.closest('#selectors'))continue;
 if(el.multiple&&Array.isArray(value)){for(let o of el.options)o.selected=value.includes(o.value)}
 else if(el.type==='select-one'){if(Array.from(el.options).some(o=>o.value===value))el.value=value}
 else if(['date','number','search'].includes(el.type))el.value=String(value)
 }
 initializing=false
}
function exportView(){
 persistView();let data={version:1,route,views,recipe,shortlist,analogWeights};
 let a=document.createElement('a');a.download='econ_workspace.json';a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
async function importView(file){
 try{let o=JSON.parse(await file.text());if(o.version!==1||!Number.isInteger(o.route)||topId(o.route)<0)throw Error();
 for(let [k,v] of Object.entries(o.views)){if(!/^\d+$/.test(k)||topId(+k)<0||!v.opts||!v.m)continue;views[k]=v}
 analogWeights=Object.fromEntries(Object.entries(o.analogWeights||{}).filter(([k,v])=>catalogIds.includes(k)&&Number.isFinite(v)&&v>=0));
 if(validated(o.recipe)){recipe=o.recipe;built=null}shortlist=(o.shortlist||[]).filter(k=>catalogIds.includes(k));go(o.route)
 }catch{alert('Cannot read this workspace. Check the JSON format.')}
}
function go(i){
 closePickers();for(let key in pickers)delete pickers[key];route=i;let group=topId(i);
 if(jumpKey)delete views[i];
 sub=Number.isInteger(views[i]?.sub)?views[i].sub:0;stampText='';
 $('nav').innerHTML=sections.map(([l,r],j)=>'<button class="'+(j===group?'active':'')+'" onclick="go('+r+')">'+l+'</button>').join('');
 $('subnav').innerHTML=sections[group].slice(1).map(j=>'<button onclick="go('+j+')" class="'+(j===i?'active':'')+'">'+tabs[j]+'</button>').join('')+
 '<div class="right">'+button('Reset view','delete views[route];if(route===10)analogWeights={};go(route)')+button('Save workspace','exportView()')+button('Open JSON',"$('workspaceFile').click()")+'<input type="file" hidden style="display:none" accept=".json" id="workspaceFile" onchange="importView(this.files[0])"></div>';
 window.scrollTo(0,0);
 [home,features,selectPage,construct,compare,outcomes,library,workspace,workspace,sectorPage,analogPage,archivePage,methodsPage,backtests,breadthPage,divergencePage,attributionPage,workspace][i]()
}
function gotoSelection(i,id,values){
 let v=views[i]||{opts:{},m:{},sub:0};v.sub=0;v.m[id]=values;views[i]=v;go(i)
}
function tint(k){let n=0;for(let c of k)n=(n*31+c.charCodeAt(0))>>>0;return ({Price:navy,EPS:jade,PE:terra,GrowthPulse_EW:jade,GrowthPulse_PC1:navy,LaborStrength_Balanced:navy,LaborPulse_Balanced:jade})[k]||colors[n%colors.length]}
function alertLarge(n){return call('This selection would create '+n+' chart series. Narrow the filters to 48 or fewer for a readable comparison. Every ID remains available.')}
function stacked(id,panels,shade=false){
 let n=panels.length,tracks=[],layout={hovermode:'x unified',hoversubplots:'axis',legend:{orientation:'h',y:1.02,yanchor:'bottom'},margin:{l:72,r:26,b:45,t:15},shapes:[]};
 panels.forEach(([unit,lines],j)=>{
 let suffix=j?j+1:'',top=1-j/n,base=1-(j+1)/n;
 layout['yaxis'+suffix]={domain:[base+.12/n,top],title:{text:unit,font:{size:11}},gridcolor:'#e3eaee',automargin:true,zerolinecolor:'#b2c5cb'};
 for(let a of lines)tracks.push({...a,yaxis:'y'+suffix});
 });
 layout.xaxis={type:'date',anchor:'free',position:0,showspikes:true,spikemode:'across',spikesnap:'cursor'};
 if(shade){let dt=panels[0][1][0]?.x||[];layout.shapes=D.cycles.filter(r=>r.Date>=dt[0]&&r.Date<=dt.at(-1)).map(r=>{let d=new Date(r.Date);d.setUTCMonth(d.getUTCMonth()+1);return {type:'rect',xref:'x',yref:'paper',x0:r.Date,x1:d.toISOString().slice(0,10),y0:0,y1:1,line:{width:0},fillcolor:'#b99263',opacity:.13,layer:'below'}})}
 plot(id,tracks,layout)
}
const stateAt=(method='State')=>{
 let table=by(D.states.filter(r=>r.Method===method),'Date'),last=-50,code=null;
 return dates.map((v,j)=>{if(table[v]){last=j;code=table[v].Code}return j-last<=24?code:null})
};
const state=stateAt(),crisis=(i,h=0)=>[[2008,2009],[2020,2021]].some(([a,b])=>year(i)<=b&&year(Math.min(i+h,all.length-1))>=a);
const csvBlock=(name,rows)=>detail(name,table(rows)),trace=(i,x,k)=>line(i.map(day),x,k,tint(k),1.7);
function home(){
 setup('The US economy, release by release','Select a card to follow the inputs, weights and releases behind a score. Each sparkline shows the last three years. Changes span 21 trading sessions.','',()=>{
 let z=D.states.filter(r=>r.Method==='State').at(-1),i=all.slice(-756),j=all.at(-1);
 note(i,'Daily as-of scores · sparkline scales differ');
 let tiles=coreIds.map(k=>{
 let v=series(k),x=pick(v,i),a=valid(x),hi=Math.max(...a),lo=Math.min(...a),latest=x.at(-1),d=good(latest)&&good(v[j-21])?latest-v[j-21]:null,br=k.includes('Breadth'),color=br?amber:tint(k);
 let coords=x.map((v,l)=>good(v)?(l&&good(x[l-1])?'L':'M')+(l*260/(i.length-1)).toFixed(2)+' '+(60-56*(v-lo)/(hi-lo||1)).toFixed(2):'').join(' ');
 return '<div class="tile" tabindex="0" role="button" onclick="'+(br?'go(14)':"jump('"+k+"',3)")+'" onkeydown="if(event.key===\'Enter\')this.click()"><header>'+em(br?'Overall economic breadth':registry[k].Label)+' <span>↗</span></header><div class="diff '+(d>=0?'up':'down')+'">'+(d>0?'+':'')+fmt(d,2)+(br?' pp':'')+'</div><strong>'+fmt(latest,br?1:2)+(br?'%':'')+'</strong><svg viewBox="0 0 260 64" preserveAspectRatio="none"><path d="'+coords+'" fill="none" stroke="'+color+'" stroke-width="1.8"/></svg><small>'+String(registry[k].First).slice(0,10)+' onward · '+(br?'63-session change':'indicator-balanced score')+'</small></div>'
 }).join('');
 let news=D.logs.filter(r=>r.Effective&&r.Effective<=A.through&&(r.NewPeriods||r.OldEdits)).sort((a,b)=>b.Effective.localeCompare(a.Effective)).slice(0,35);
 write('<div class="launch"><b>Latest completed month · '+z.Date+' &nbsp; '+labels[z.Code]+'</b> &nbsp; Growth '+fmt(z.Growth)+' &nbsp; Inflation '+fmt(z.Inflation)+link(9,'Regime history')+link(16,'Explain recent changes')+link(13,'See backtests')+'</div><div class="tiles">'+tiles+'</div>'+
 grid(card('What has just changed?',table(news,['Effective','Series','LatestPeriod','Available','NewPeriods','OldEdits','DateBasis']),'Effective trading day follows availability. New period counts exclude initial archive seeds.'),card('What does a score mean?',fitText+'<p>Higher inflation means hotter prices. Positive surprises mean stronger releases relative to expectations. The policy score compares overnight rates with core inflation. Overall breadth is the share of activity indicators improving, not a z-score.</p>'+link(17,'Compare methods')+link(14,'Explore participation')+link(15,'Measure disagreement'),dataRisk))+
 card('Core library · economic role, coverage and closest neighbor',table(D.core),'AbsR is the largest pairwise absolute month-end correlation within the core set. ReleaseDays counts new periods. Vendor changes have no verified release indicator.'))
 })
}
function methodsPage(){
 setup('Data, decisions and reproduction','Open a table to inspect the eligibility rules, source definitions and saved histories. Exports stay on this device.','',()=>{
 write(grid(card('Information clock',dataRisk+'<p>Actual announcements are available for only part of the archive. Daily vendor indexes lag one calendar day, monthly Citi inflation lags 32 days. Spot market data enter at the close. Published series can be backfilled. Release surprise events need matched data and five responses, ±4 winsorization and 16 prior errors.</p>'+link(1,'Inspect releases')+link(16,'Daily change bridge')),card('Universe and selection',fitText+'<p>Core candidates use economic rationale and complementarity. Credit and policy, expectations and market funding are separate. Earnings, stock prices, P/E and VIX never enter the pure economic baskets. No filter on future returns determines the inputs.</p>'+link(2,'Screening evidence')+link(6,'Research variants')))+
 grid(card('Time series and inference',equityNotes+'<p>Charts are descriptive unless explicitly labeled as walk-forward. Scattered and overlapping observations reduce effective sample sizes. Historical tests use realized outcomes before the January fit. Holm covers all eligible univariate tests. Cross-sector observations share shocks. No historical sample is pristine.</p>'),card('Reproduce locally','Run <code>python pull_data.py --plan</code> to review. The normal commands are <code>python pull_data.py</code> and <code>python main.py</code>. Local data, embedded history and exports are for authorized use only. Inspect README.md and KNOWLEDGE.md for the transfer procedure.'))+
 [['Inventory',D.inventory],['First-release evidence',D.basis],['Input dictionary',D.meta],['Feature formulas',D.features],['Complete factor registry',D.register],['Delayed-calendar sensitivity',D.timing],['Proposed data gaps',D.gaps]].map(([k,v])=>csvBlock(k,v)).join(''))
 })
}
