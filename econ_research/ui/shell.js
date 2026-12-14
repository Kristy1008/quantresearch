'use strict';
const $=k=>document.getElementById(k),A=JSON.parse($('payload').textContent),D={};
for(let k in A.tables){let [header,...rows]=A.tables[k];D[k]=rows.map(r=>Object.fromEntries(header.map((v,i)=>[v,r[i]])))}
delete A.tables;
const dates=A.dates,idx=new Map(dates.map((v,i)=>[v,i])),cache={},good=Number.isFinite,ar=(a,k)=>a.map(t=>t[k]),uniq=a=>Array.from(new Set(a)),valid=a=>a.filter(good),sum=a=>a.reduce((s,v)=>s+v,0),mean=a=>a.length?sum(a)/a.length:NaN;
function series(k){if(cache[k])return cache[k];if(!A.f[k])return [];let [x,y]=A.f[k],i=0;return cache[k]=dates.map((_,j)=>{if(x[i+1]===j)i++;return y[i]})}
const at=(k,d)=>series(k)[idx.get(d)],fmt=(v,n=2)=>good(v)?v.toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n}):'—',pc=v=>good(v)?fmt(v,1)+'%':'—',pct=v=>pc(100*v),val=k=>$(k)?.value,em=v=>String(v??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
function quant(a,p=.5){if(!a.length)return NaN;let b=a.slice().sort((m,n)=>m-n),x=(b.length-1)*p,j=Math.floor(x);return b[j]+(x-j)*((b[j+1]??b[j])-b[j])}
function sd(a){let u=mean(a);return Math.sqrt(sum(a.map(x=>(x-u)**2))/(a.length-1))}
function norm(a){let x=valid(a),m=mean(x),s=sd(x);return a.map(v=>good(v)&&s?(v-m)/s:null)}
function corr(a,b){let ix=a.map((x,i)=>i).filter(i=>good(a[i])&&good(b[i])),x=norm(ix.map(i=>a[i])),y=norm(ix.map(i=>b[i]));return ix.length>2&&good(x[0])&&good(y[0])?sum(x.map((v,i)=>v*y[i]))/(x.length-1):NaN}
const navy='#153e54',jade='#007c70',terra='#bc5233',amber='#b98a24',purple='#805782',colors=[jade,navy,terra,amber,purple,'#6795ab','#7b8a65','#724e3b','#418489','#544f7d','#c08779'],regColors=['#5d8eab','#ba633f','#167e71','#c09939'];
const tr=k=>enNames[k]||String(k);
const tabs=['Macro dashboard','Indicator detail','Selection','Construction','Methods & custom builder','Single pair & events','Library','Feature workspace','Equity relationships','Regimes & sectors','Macro analogs','Earnings & valuation','Data & methods','Backtests','Breadth','Divergence','Attribution','Factor comparison'];
$('brand').innerHTML='<b>1.0</b>Econ Research <span> / US Equity Strategy</span>';
$('asof').textContent='Daily archive through '+A.through+'   ·   Internal research';
$('foot').textContent='Internal research only · Licensed market data · Offline snapshot · Analytical data SHA-256 '+$('payload').dataset.sha.slice(0,16);
let route=0,sub=0,render=()=>{},tableCache=[];
const choice=(id,title,a,v,fn='render()')=>'<label>'+title+'<select id="'+id+'" onchange="'+fn+'">'+a.map(item=>{let [k,name]=Array.isArray(item)?item:[item,tr(item)];return '<option value="'+em(k)+'" '+(String(v)===String(k)?'selected':'')+'>'+em(name)+'</option>'}).join('')+'</select></label>';
const date=(id,txt,v)=>'<label>'+txt+'<input type="date" min="'+dates[0]+'" max="'+A.through+'" id="'+id+'" value="'+v+'" onchange="render()"></label>',range=(s=dates[0])=>date('from','From',s)+date('to','Through',A.through),inside=s=>s>=(val('from')||'')&&s<=(val('to')||A.through),horizon=()=>choice('h','Sessions',A.hs,63),H=()=>+val('h'),link=(i,text=tabs[i])=>'<button class="link" onclick="go('+i+')">'+text+' ↗</button>';
function write(s){$('report').innerHTML=s}
const card=(t,body,note='',id='')=>'<div class="card"><div><h3>'+t+'</h3>'+(id?'<button class="csv" onclick="saveChart(\''+id+'\')">↓ CSV</button>':'')+'</div>'+body+(note?'<div class="note">'+note+'</div>':'')+'</div>',chart=(id,t,note='',ht=300)=>card(t,'<div class="chart" id="'+id+'" style="height:'+ht+'px"></div>',note+'<div class=stamp>'+stamp(id)+'</div>',id),grid=(a,b,split=false)=>'<div class="'+(split?'split':'grid')+'">'+a+b+'</div>',call=s=>'<div class="callout">'+s+'</div>',detail=(title,s)=>'<details><summary>'+title+'</summary>'+s+'</details>',metrics=a=>'<div class="metrics">'+a.map(([k,v,z])=>'<div class="metric"><label>'+k+'</label><span>'+v+'</span><small>'+z+'</small></div>').join('')+'</div>';
function table(rows,cols,heads=[]){if(!rows.length)return 'No eligible rows.';cols=cols||Object.keys(rows[0]);let n=tableCache.push([cols,...rows.map(r=>cols.map(k=>r[k]))])-1;
return '<button class="csv" onclick="download(tableCache['+n+'],\'data\')">↓ CSV</button><div class="scroll"><table><thead><tr>'+cols.map((k,i)=>'<th>'+em(heads[i]||tr(k))+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+cols.map(k=>{let v=r[k];return '<td>'+em(good(v)&&!Number.isInteger(v)?fmt(v,['Holm','P','Beta','Weight'].includes(k)?4:3):typeof v==='string'&&['Reason','Model','Target','Group','Method','Sector','Base'].includes(k)?tr(v):v)+'</td>'}).join('')+'</tr>').join('')+'</tbody></table></div>'}
function download(records,name){let data=records.map(r=>r.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n'),a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff',data],{type:'text/csv;charset=utf-8;'}));a.download='factor_'+name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
function saveChart(id){let out=[['series','x','y','value','context']];for(let t of $(id).data){if(t.z)t.z.forEach((z,j)=>z.forEach((v,i)=>out.push([t.name,t.x[i],t.y[j],v])));else for(let j=0;j<Math.max(t.x?.length||0,t.y?.length||0);j++)out.push([t.name,t.x?.[j],t.y?.[j],null,t.text?.[j]])}download(out,id)}
function setup(title,lead,controls,fn,sections=[]){
 $('heading').innerHTML='<div class="eyebrow">'+'Economic research'+'   /   '+String(topId(route)+1).padStart(2,'0')+'   /   '+tabs[route]+'</div><h1>'+title+'</h1><p class="lede">'+lead+'</p>';
 $('tabs').innerHTML=sections.map((s,i)=>'<button class="'+(i===sub?'active':'')+'" onclick="switchTab('+i+')">'+s+'</button>').join('');
 $('selectors').innerHTML=controls?'<div class="controls">'+controls+'</div>':'';
 render=()=>{document.querySelectorAll('#report .js-plotly-plot').forEach(e=>setTimeout(()=>Plotly.purge(e),700));tableCache=[];persistView();fn()};restoreView();render()
}
function switchTab(i){sub=i;document.querySelectorAll('#tabs button').forEach((el,j)=>el.classList.toggle('active',i===j));render()}
function plot(id,data,layout={}){let axis={automargin:true,gridcolor:'#e5edef',zerolinecolor:'#9cb0b4'};
Plotly.newPlot(id,data,{font:{family:'Segoe UI, Microsoft Yahei, Arial',size:11,color:navy},colorway:colors,margin:{t:12,l:48,r:15,b:38},showlegend:data.length>1,legend:{orientation:'h',y:1.035,yanchor:'bottom'},...layout,xaxis:{...axis,...layout.xaxis},yaxis:{...axis,...layout.yaxis}},{responsive:true,displaylogo:false,modeBarButtonsToRemove:['lasso2d','select2d']})}
const line=(x,y,name,c=jade,width=2,more={})=>({type:'scatter',mode:'lines',x,y,name,line:{color:c,width},...more}),bar=(x,y,name='',c=null)=>({type:'bar',x,y,name,marker:{color:c||y.map(v=>v>=0?jade:terra)}}),scatter=(x,y,txt,c=jade)=>({type:'scatter',mode:'markers',x,y,text:txt,marker:{size:6,color:c,opacity:.65}}),title=text=>({title:{text}});
function heat(id,x,y,z,limit=1,txt=null,offset=0){plot(id,[{type:'heatmap',x,y,z,zmin:offset-limit,zmax:offset+limit,colorscale:[[0,'#98412b'],[.35,'#f3d1bf'],[.5,'#f6f7f5'],[.65,'#bddfd6'],[1,'#07685f']],text:txt||z.map(r=>r.map(v=>fmt(v,2))),texttemplate:'%{text}',textfont:{size:11},hovertemplate:'%{y} · %{x}<br>%{text}<extra></extra>',showscale:false}],{xaxis:{type:'category',side:'top'},yaxis:{type:'category',autorange:'reversed'}})}
