function zvalue(r,x){return good(x)?r.Sign*Math.max(-A.cfg.clip,Math.min(A.cfg.clip,(x-r.Center)/r.Scale))-r.Offset:null}
function piece(r,i){let a=zvalue(r,series(r.Feature)[i]);return a===null?0:r.Weight*(r.Method==='Diffusion'?Math.sign(a):a)}
function scoreAt(w,i,drop=''){
 if(!w?.length)return null;
 let active=w.filter(r=>r.Series!==drop),u=uniq(ar(active,'Series')),seen=uniq(active.filter(r=>good(series(r.Feature)[i])).map(r=>r.Series));
 if(seen.length<Math.max(2,Math.ceil(u.length/2)))return null;
 let k=w[0].Method,c=drop?(k.startsWith('PC')?Math.sqrt(sum(active.map(v=>v.Weight**2))):sum(ar(active,'Weight'))):1;
 return c>0?sum(active.map(v=>piece(v,i)))/c:null
}
const versions=()=>choice('vintage','Estimation through',[['live','As of each year'],...uniq(ar(D.weights,'Vintage')).sort().reverse().map(v=>[v,(v-1)+'-12'])],'live');
function selectedFactor(){return val('basket')+'_'+val('method')}
function fcontrols(k){let f=F[k];return choice('basket','Economic basket',D.baskets.map(v=>[v.ID,tr(v.Family)+' / '+v.Label]),f.ID)+choice('method','Method',methods,f.Method)}
const byYear=(k,i)=>wmap[k]?.[val('vintage')==='live'?year(i):+val('vintage')],frozen=()=>val('vintage')!=='live',factorsAt=(k,i)=>k==='Custom'?custom()[i]:frozen()?scoreAt(byYear(k,i),i):series(k)[i],weightRows=(k,i)=>byYear(k,i)?.map(r=>({...r,Input:series(r.Feature)[i],Contribution:piece(r,i)}))||[];
const frozenNote=()=>frozen()?'Retrospective fixed fit through December '+(+val('vintage')-1)+'. Earlier values use later information.':'Historical annual fits. Holdings reflect the final selected date.';
function construct(){
 let k=F[jumpKey]?jumpKey:'LaborStrength_Balanced';jumpKey='';
 setup('Inside a factor',fitText,fcontrols(k)+versions()+range(),()=>{
 let k=selectedFactor(),f=F[k],i=ix(),j=i.at(-1);if(!i.length)return write(call(insufficient));
 let vv=frozen()?+val('vintage'):year(j),w=weightRows(k,j),g=groups[k],s=D.scree.filter(r=>r.ID===f.ID&&r.Vintage===vv),gate=D.gate.filter(r=>r.ID===f.ID&&r.Vintage===vv),names=ar(w,'Feature'),d=D.sens.find(r=>r.Factor===k),allnames=uniq(ar(g,'Feature')),v=Object.keys(wmap[k]),x=i.map(j=>factorsAt(k,j)),a=i.filter((j,n)=>good(x[n]));
 note(i,k+' · '+frozenNote());
 let guide=call('<b>'+fLabel(k)+'</b> · '+methodsText[f.Method]+' '+frozenNote()+' '+button('Compare',"jump('"+k+"',4)")+' '+button('Equity outcomes',"jump('"+k+"',5)")+'<p>'+B[f.ID].Mechanism+'</p><p>'+B[f.ID].Inputs+'</p>');
 let eligibility=card('Entry gate'+' · '+vv,table(gate),'N is observed months. Span starts with the first observation in the training window. An eligible input can be omitted by the subset rule.');
 if(sub===3)return referenceView(k,i,guide);
 if((!w.length||!a.length)&&sub!==2)return write(guide+call(insufficient)+eligibility);
 let last=a.at(-1),z=last===undefined?[]:weightRows(k,last);
 if(sub===0){
 write(guide+metrics([['First eligible',day(a[0]),'Selected range'],['Observed sessions',fmt(a.length,0),pct(a.length/i.length)],['Last score',fmt(factorsAt(k,last),3),day(last)],['Components',w.length,uniq(ar(w,'Series')).length+' indicators']])+
 chart('fline',fLabel(k),'The line is the sum of contributions when enough indicators are available. Gaps denote failed availability.')+
 grid(chart('load','Signed exposure'+' · '+vv,'Weight × direction. For diffusion the sign acts before aggregation.'),chart('last','Contribution'+' · '+day(last),'Sum across rows to recover the last observed score.'))+
 chart('history','Contributions through time','Daily component scores × weights. Is a move broad or concentrated?',355)+card('Training parameters and current decomposition'+' · '+day(last),table(z,['Feature','Sign','Weight','Input','Contribution','Center','Scale','Offset','TrainN','First','TrainEnd','InputCorr']))+eligibility);
 overlay('fline',i,[k],[x],score);
 for(let [id,u,c,l] of [['load',w,w.map(r=>r.Weight*r.Sign),'Signed weight'],['last',z,ar(z,'Contribution'),score]])plot(id,[bar(ar(u,'Feature'),c)],axis('',l));
 let h=allnames.map(n=>i.map((j,l)=>{let r=byYear(k,j)?.find(t=>t.Feature===n);return good(x[l])?(r?piece(r,j):0):null}));overlay('history',i,allnames,h,score)
 }else if(sub===1){
 let map=v.map(y=>wmap[k][y]),s1=wmap[f.ID+'_PC1']?.[vv]||[],s2=wmap[f.ID+'_PC2']?.[vv]||[],t=ar(s1,'Feature'),sensitivity=D.sens.filter(r=>F[r.Factor].ID===f.ID);
 note([idx.get(w[0].First),idx.get(w[0].TrainEnd)],'Full fit diagnostic · history charts span all available fits');
 write(guide+grid(chart('scree','Variance by component'+' · '+vv,'The remaining share is squared reconstruction error as a fraction of total training variation.'),chart('pccorr','Which inputs define the axes?'+' · '+vv,'Pearson r with the signed standardized training inputs. PC2 can be a contrast between groups.'))+
 chart('map','Weight history'+' · '+k,'Columns are application years and rows are transformations. Empty cells are outside the fit.',Math.max(300,allnames.length*38))+
 chart('cos','Does the loading direction persist?','Cosine with prior weights projected on the new set. A higher alternative PC overlap can signal switching.')+
 card('Replay at the same 2024-12-31 observation',table(sensitivity),'Weights through Dec 2024 versus Dec 2025. Weight holds common features and 2024 scaling fixed. Next change scaling, then add the two universe adjustments. Revision is zero by design. Coverage affects eligibility and scaling.')+
 detail('Scree data and residuals',table(s)));
 plot('scree',[bar(ar(s,'PC'),ar(s,'Share'),'Individual',jade),line(ar(s,'PC'),ar(s,'Cumulative'),'Cumulative',navy)],{xaxis:{...title('PC'),dtick:1},yaxis:{tickformat:'.0%',range:[0,1.05]}});
 heat('pccorr',['PC1','PC2'],t,t.map(n=>[s1,s2].map(a=>a.find(v=>v.Feature===n)?.InputCorr)));
 heat('map',v,allnames,allnames.map(n=>map.map(a=>a.find(v=>v.Feature===n)?.Weight??null)),1,map.length>17?allnames.map(()=>v.map(()=>'')):null);
 plot('cos',['PriorCosine','OtherPC'].map((k,j)=>line(v,map.map(a=>a[0][k]),k,colors[j])),axis('Application year','Cosine'))
 }else{
 let parts=['News','Revision','Refit','Expiry'],live=i.filter(j=>good(series(k)[j])),data=parts.map(p=>pick(series(k+'|'+p),live)),release=pick(series(k+'|Release'),live),tot=parts.map((p,n)=>sum(valid(data[n]).map(Math.abs))),marks=live.map((j,n)=>({Date:day(j),Release:release[n],Count:series(k+'|Count')[j],Value:series(k)[j],...Object.fromEntries(parts.map((p,l)=>[p,data[l][n]]))})).filter(v=>v.Release||parts.some(p=>Math.abs(v[p])>1e-10)).reverse();
 if(!live.length)return write(call(insufficient));let compareTime=D.timing.filter(r=>r.Factor===k),lagged=series('Late|'+k),wait=lagged.length?lagged:series(k);
 note(live,'Historical fits only · release flags exclude archive seeds');
 write(call(fLabel(k)+' · '+'Attribution always follows the original year-by-year fit. Published vendor series have no verified release flag. The change in a vendor mark or a rolling news window is included in News.')+
 metrics([['Fresh release days',pct(mean(release)),sum(release)+' / '+live.length],...parts.slice(0,3).map((p,j)=>[p,valid(data[j]).filter(x=>Math.abs(x)>1e-10).length,'Days with impact'])])+
 chart('flow','What changed today?','Daily changes in score units. Reprice yesterday at new parameters, process old edits, then new values and availability loss.')+
 grid(chart('abs','Total absolute movements','Sum of absolute daily contributions. Offsetting shocks can cancel in the net series.'),chart('live','Observed inputs','Count distinct active series. A coverage break can interrupt the factor.'))+chart('late','What if publication timing is delayed?','Fixed historical weights. For disputed dates, hold the prior input through the later publication date. Look for changes in timing and magnitude.')+card('Full history · calendar sensitivity',table(compareTime),'Changed counts affected sessions. The three pairs show matched month-end correlations with 126-session outcomes, original and delayed. This scenario can hold an old value past normal expiry.')+card('Daily attribution ledger',table(marks)));
 overlay('late',i,['Original','Later'],[pick(series(k),i),pick(wait,i)],score);
 overlay('flow',live,parts,data,'Δ score');plot('abs',[bar(parts,tot)],axis('','Σ |Δ score|'));overlay('live',live,['N'],[pick(series(k+'|Count'),live)],'N')
 }
 },['Score & inputs','PCA & vintages','Daily updates','Economic checks'])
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
async function importConfig(e){try{let r=JSON.parse(await e.files[0].text());if(!validated(r))throw 1;recipe=r;built=null;render()}catch{alert('Invalid configuration. Check the version, signs and feature IDs.')}}
function builder(){
 return card('Custom economic basket','<div class="band">'+search('plus','Find series or feature ID',inputs,'','')+button('+ Add',"edit(0,'add',val('plus'))")+choice('agg','Aggregation',[['Weighted','Relative weights'],['EW',tr('EW')]],recipe.mode,"edit(-1,'mode',this.value)")+'</div>'+recipe.items.map((r,j)=>'<div class="band"><b>'+r.Feature+'</b><span>'+tr(X[r.Feature].Section)+' · '+em(X[r.Feature].Formula)+'</span>'+choice('sg'+j,tr('Sign'),[[1,'+'],[-1,'−']],r.sign,"edit("+j+",'sign',this.value)")+'<label>'+tr('Weight')+'<input type="number" min="0" step=".1" value="'+r.weight+'" '+(recipe.mode==='EW'?'disabled':'')+' onchange="edit('+j+',\'weight\',this.value)"></label>'+button('×',"edit("+j+",'remove')")+'</div>').join('')+'<hr><div class="band">'+button('Save JSON','exportConfig()')+'<label>'+'Load JSON'+'<input type="file" onchange="importConfig(this)" accept=".json"></label>'+button('Full CSV',"download([['Date','Custom'],...custom().map((v,i)=>[day(i),v])],'custom')")+button('Test custom',"jump('Custom',5)")+'</div><p>'+'For a new PCA fit, place the JSON in econ_research and run '+'<code>python src/custom.py custom.json</code></p>',fitText+' '+'Relative weights are normalized over eligible inputs each year. PCA uses signs and eligible inputs only.')
}
function rolling(x,y,n,ranked=false){
 let out=x.map(()=>null);
 for(let j=n-1;j<x.length;j++){let a=x.slice(j-n+1,j+1),b=y.slice(j-n+1,j+1);if(valid(a).length===n&&valid(b).length===n)out[j]=ranked?corr(ranks(a),ranks(b)):corr(a,b)}
 return out
}
function compare(){
 let k=F[jumpKey]?jumpKey:'LaborStrength_Balanced';jumpKey='';
 let init=uniq([k,F[k].ID+'_PC1',F[k].ID+'_EW','LaborPulse_Balanced','Layoffs_Balanced']);
 setup('Compare construction choices','Choose across baskets and methods. Hold Ctrl or ⌘ for multiple selections. The first listed factor anchors comparisons.',multi('compareSet','Factor variants',keys.map(k=>[k,fLabel(k)]),init)+versions()+choice('units','Display',['Score','Z'],'Z')+choice('shared','Coverage',[['matched','Matched'],['max','All available']],'matched')+choice('cycles','Shock shading',['On','Off'],'On')+choice('roll','Rolling months',[24,36,60,120],60)+range(),()=>{
 let ks=chosen('compareSet');if(sub===2)ks=['Custom',...ks];if(!ks.length)return write(call(insufficient));
 let i=ix(months),a=ks.map(k=>i.map(j=>factorsAt(k,j))),show=i.map((j,n)=>a.every(v=>good(v[n]))),common=i.filter((v,j)=>show[j]),z=val('units')==='Z',u=z?std:score;
 if(val('shared')==='matched'){i=common;a=a.map(v=>v.filter((t,j)=>show[j]))}
 let x=z?a.map(norm):a,names=ks.map(fLabel),anchor=ks.find(k=>F[k]),j=ix().at(-1),w=ks.map(k=>k==='Custom'||j===undefined?[]:weightRows(k,j)),shapes=val('cycles')==='On'?[['2008-01','2010-01'],['2020-01','2022-01'],['2022-01','2024-01']].map(([x0,x1],j)=>({type:'rect',x0,x1,yref:'paper',y0:0,y1:1,fillcolor:colors[j+1],opacity:.075,line:{width:0},layer:'below'})):[];
 note(i,'Month ends · '+frozenNote());
 let top=(sub===2?builder():'')+call('Common month ends '+common.length+' · '+'Display z uses the selected dates only. Shading marks 2008–09, 2020–21 and 2022–23.'+(sub===2?' Custom always uses annual fits.':''));
 if(!i.length||!a.some(v=>valid(v).length))return write(top+call(insufficient));
 let docs=ks.map((k,n)=>k==='Custom'?'':detail(fLabel(k)+' · '+k,methodsText[F[k].Method]+'<p>'+B[F[k].ID].Mechanism+'</p><p>'+B[F[k].ID].Inputs+'</p>'+table(w[n],['Feature','Sign','Weight','Input','Center','Scale','Contribution','TrainEnd'])+button('History',"jump('"+k+"',3)"))).join('');
 if(sub===1){
 let names=uniq(w.flatMap(w=>ar(w,'Feature'))),fund=w[ks.indexOf(anchor)]||[],ids=uniq(ar(fund,'Series')),peers=methods.map(v=>F[anchor].ID+'_'+v),p=peers.map(k=>i.map(j=>factorsAt(k,j))),impact=ids.map(d=>i.map(j=>{let y=scoreAt(byYear(anchor,j),j,d),x=factorsAt(anchor,j);return good(x)&&good(y)?y-x:null}));
 write(top+chart('method','One basket, six methods'+' · '+F[anchor].ID,'Coincident curves indicate that weighting makes little difference here.')+chart('exclude','Remove one indicator'+' · '+anchor,'Reduced score minus full score. Rescale remaining weights by their sum or L2 norm for PCA. Hold fitted directions fixed. Gaps mean too few indicators.')+
 chart('loadings','Signed weights at the selected end date'+' · '+day(j),'Compare indicator concentration across columns. Units differ between PCA and unit-sum weights.',Math.max(330,names.length*27))+docs);
 overlay('method',i,methods,z?p.map(norm):p,u,{shapes});overlay('exclude',i,ids,impact,'Δ score');heat('loadings',ks,names,names.map(n=>w.map(a=>{let t=a.find(v=>v.Feature===n);return t?t.Weight*t.Sign:null})));return
 }
 write(top+chart('vs','Where do the series diverge?','Compare the timing and sign of large moves.',380)+grid(chart('vsCorr','Pairwise Pearson r','Near-unit correlations signal overlapping information.',Math.max(340,ks.length*34)),chart('stability','Correlation to first'+' · '+val('roll')+' obs','Rolling complete observations. A sign change can indicate a different transmission channel.'))+grid(chart('freq','Historical distribution','Compare skew and dispersion.'),chart('turns','Reversals',turnText))+docs+ks.map((k,j)=>chart('panel'+j,names[j],'Individual reading on the common calendar.',230)).join(''));
 overlay('vs',i,names,x,u,{shapes});heat('vsCorr',ks,ks,pair(a,a));overlay('stability',i,names.slice(1),a.slice(1).map(v=>rolling(v,a[0],+val('roll'))),'Pearson r',{yaxis:{range:[-1,1]}});
 hist('freq',names,x,u);turnplot('turns',i,ks,a);x.forEach((v,n)=>overlay('panel'+n,i,[names[n]],[v],u,{shapes,xaxis:{range:[day(i[0]),day(i.at(-1))]}}))
 },['Overlay & panels','Weights & sensitivity','Custom builder'])
}
