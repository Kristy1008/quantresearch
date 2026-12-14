const feats=s=>D.features.filter(v=>v.Series===s),fopts=s=>feats(s).map(v=>[v.Feature,v.Kind+' · '+v.Window+' '+v.Frequency+' · '+v.Unit]);
function catChange(){
 let a=D.meta.filter(r=>match('cat',r.Block)&&match('src',r.Source));
 $('nameSlot').innerHTML=choice('sid','Indicator',a.map(v=>[v.Series,v.Series+' · '+v.Name]),a[0]?.Series,'indicatorChange()');indicatorChange()
}
function indicatorChange(){
 let s=val('sid'),a=feats(s),init=['MA4','MA8','MA13','MA17'],b=a.filter(r=>(s==='ICSA'||s==='CCSA'?init:['Growth12','Annual1','Annual3','Annual6']).includes(r.Kind)).map(v=>v.Feature);
 $('featureslot').innerHTML=multi('trans','Windows · Ctrl / ⌘ to overlay',fopts(s),b.length?b:ar(a.slice(0,3),'Feature'));render()
}
function standard(a){
 if(val('z')==='Window')return norm(a);
 let p=[],v=0,u=0;
 return a.map(x=>{if(!good(x))return null;p.push(x);v+=x;u+=x*x;if(val('z')==='Rolling'&&p.length>60){let h=p.shift();v-=h;u-=h*h}
 let n=p.length,s=Math.sqrt(Math.max(0,u/n-(v/n)**2));return n>=12&&s>1e-9?(x-v/n)/s:null})
}
function features(){
 let s=X[jumpKey]?.Series||'ICSA',init=jumpKey?[jumpKey]:['ICSA__MA4','ICSA__MA8','ICSA__MA13','ICSA__MA17'];jumpKey='';
 setup('From release to signal','Choose window labels in the native frequency. Weekly claims and monthly prices keep their own clocks. Use the legend to isolate a trace.',
 choice('cat','Category',['All',...uniq(ar(D.meta,'Block'))],'All','catChange()')+choice('src','Data source',['All',...uniq(ar(D.meta,'Source'))],'All','catChange()')+
 '<div id="nameSlot">'+choice('sid','Indicator',D.meta.map(v=>[v.Series,v.Series+' · '+v.Name]),s,'indicatorChange()')+'</div><div id="featureslot">'+multi('trans','Windows · Ctrl / ⌘ to overlay',fopts(s),init)+'</div>'+
 choice('z','Display scaling',[['Window','Selected sample'],['Rolling','Trailing 60 months'],['Expanding','Expanding']],'Window')+range(),()=>{
 let s=val('sid'),meta=S[s],a=feats(s),i=ix(),m=ix(months);
 if(!meta||!i.length)return write(call(insufficient));
 let bounds=ar(a,'First').sort();i=i.filter(j=>day(j)>=bounds[0]);m=m.filter(j=>day(j)>=bounds[0]);if(!i.length)return write(call(insufficient));
 let selected=chosen('trans');if(!selected.length)selected=[a[0].Feature];
 let k=a.find(v=>v.Kind==='Raw')?.Feature||a[0].Feature,y=series(k),changes=i.filter(j=>good(y[j])&&y[j]!==y[j-1]),raw=pick(y,i),lags=D.logs.filter(v=>v.Series===s&&inside(v.Effective)),first=D.first.filter(v=>v.Series===s&&inside(v.Effective)),evt=D.events.filter(v=>'Evt'+v.Series===s&&inside(v.Effective)),q=selected.map(k=>X[k]),tags=ar(q,'Kind'),norms=draw(selected,m).map(standard),freq=meta.Frequency;
 note(i,s+' · '+freq+' · '+'As available');dash=[];
 function time(id,l,keys,explain){
 if(!keys.length)return '';let groups=grouped(keys.map(k=>X[k]),'Unit'),u=Object.keys(groups);
 return u.map((v,n)=>{let kk=ar(groups[v],'Feature'),id2=id+n;dash.push(()=>overlay(id2,i,ar(groups[v],'Kind'),draw(kk,i),v));return chart(id2,l+' · '+kk.map(k=>X[k].Kind).join(' / '),explain+' · '+v,285)}).join('')
 }
 let defs=card('Formula ledger',table(a,['Kind','Formula','Window','Unit','Direction','Intuition','Limitation','First','Last','Archived']),'Windows count native observations. Direction is metadata. Each economic basket sets its own signs.');
 let quick=call('<b>'+em(meta.Name)+'</b> · '+tr(meta.Section)+' · '+meta.Source+' · '+freq+' · '+meta.Unit+' · '+em(meta.Meaning||X[k].Formula)+' '+button('Recent 5 years',"$('from').value=String(+A.through.slice(0,4)-5)+A.through.slice(4);render()")+button('All dates',"$('from').value=dates[0];$('to').value=A.through;render()")+button('Test first selection',"jump('"+selected[0]+"',5)")+' '+button('Screen this indicator',"jump('"+selected[0]+"',2)"));
 if(sub===0){
 let avg=ar(a.filter(v=>/^MA\d/.test(v.Kind)),'Feature'),mom=ar(a.filter(v=>['Impulse','Accel','PaceGap','Change1','Change4','Change21'].includes(v.Kind)),'Feature'),trend=ar(a.filter(v=>['Slope','ShortLong','Spread','Persist'].includes(v.Kind)),'Feature');
 write(quick+grid(time('raw','Raw or reference series',[k],'Flat stretches reflect the last available value.'),time('choose','Chosen windows',selected,'Compare response speed in like units.'))+
 grid(time('avg','Smoothing',avg,'Longer windows can postpone turning signals.')||call('Single series with no native averages.'),time('mom','Momentum and acceleration',mom,'A positive change signals a faster pace or a rising level, depending on the formula.'))+time('trend','Underlying trend and persistence',trend,'Use the slope and gap to separate a persistent move from a single release.')+defs)
 dash.forEach(f=>f())
 }else if(sub===1){
 note(m,s+' · '+val('z')+' · '+'Monthly display only, windows start at the selected date. Rolling and expanding require 12 valid observations.');
 let step=freq==='W'?ix(A.weeks):freq==='M'?m:changes;
 write(quick+grid(chart('zs','Comparable deviations','Large z means high relative to the chosen window.'),chart('dist','Distribution of deviations','Look for long tails and outliers.'))+grid(chart('red','Correlation of selected features','Pearson r between unscaled month-end readings.',Math.max(320,32*tags.length)),chart('turn','Turning signals',turnText+' · '+'Weekly/monthly closes or changed input dates.'))+card('Full-history smoothing diagnostics',table(a.map(v=>Q[v.Feature]),['Feature','NoiseRatio','ResponseLag','Lag1','Within','WithinR','RevisionImpact','Refresh']),'Noise is the SD of first differences relative to raw in matching units. Lag maximizes absolute correlation with past raw differences up to min(window,18) periods. This association does not establish turning dates.')+defs);
 overlay('zs',m,tags,norms,std);hist('dist',tags,norms,std);let z=draw(selected,m);heat('red',tags,tags,pair(z,z));turnplot('turn',step,tags,draw(selected,step))
 }else{
 let l=first.length?first:evt,g=l.map(r=>(Date.parse(r.Available||r.Release)-Date.parse(r.Period))/86400000),c=lags.length?lags:evt;
 let age=all.map(()=>null),stamp=null,log=by(D.logs.filter(r=>r.Series===s&&r.NewPeriods>0),'Effective'),poll=by(D.events.filter(r=>'Evt'+r.Series===s&&r.Eligible),'Effective');
 for(let j of all){let u=log[day(j)]||poll[day(j)];if(u)stamp=u.Available||u.Release;if(stamp)age[j]=(Date.parse(day(j))-Date.parse(stamp))/86400000}
 write(quick+call(dataRisk+' '+em(meta.Dating||X[k].Formula))+
 metrics([['First prints or event rows',l.length,'Within selected range'],['Median publication lag',fmt(quant(valid(g)),0),'Calendar days after period label'],['Max age',meta.MaxAgeDays,'Calendar days · source rule'],['Value changes',changes.length,'Includes the initial observation']])+
 (l.length?grid(chart('lag','Period to availability','Long gaps may reflect archive coverage. Inspect the ledger.'),chart('age','Age since new period','An old-period edit alone does not reset the clock.')):call('Vendor history only. The observed changes below can include backfills and do not establish a first-print calendar.'))+
 card('First releases or survey comparisons',table(l.length?l.slice().reverse():changes.reverse().map(j=>({Date:day(j),Value:y[j]}))))+(lags.length?card('Archive changes including revisions',table(c.slice().reverse())):'')+defs);
 if(l.length){plot('lag',[scatter(ar(l,'Effective'),g,ar(l,'Period'))],axis(calendar,'Calendar days'));overlay('age',i,[s],[pick(age,i)],'Days')}
 }
 },['Levels & windows','Noise & turning points','Release ledger'])
}
function selectPage(){
 let s=X[jumpKey]?.Series||'All';jumpKey='';
 setup('Why retain a feature?','Selection for a concept and evidence for an equity relationship are separate decisions. The diagnostic tables use the full archive.',
 any('ind','Indicator',Object.keys(S),s)+any('block','Category',ar(D.checks,'Block'))+choice('decision','Decision',[['All',tr('All')],['Concept','Used in a basket'],['Explore','Explore'],['Redundant','Similar'],['Insufficient','Insufficient']],'All')+any('review','Equity review',['true','false'])+filter('query','Feature contains')+choice('orderby','Descending',['WithinR','CrossR','Months','RevisionImpact','Outliers','Lag1','Refresh'],'Months'),()=>{
 let rows=D.checks.filter(v=>match('ind',v.Series)&&match('block',v.Block)&&match('decision',v.Decision)&&match('review',v.EquityReview)&&v.Feature.toLowerCase().includes(val('query').toLowerCase())).sort((a,b)=>(b[val('orderby')]??-Infinity)-(a[val('orderby')]??-Infinity)),set=new Set(ar(rows,'Feature')),d=rows.slice(0,16).map(v=>v.Feature),x=draw(d,months);
 note(months,'Full archive · pairwise observations');
 let guide=card('Decision sequence','<b>A · Quality</b> Require 36 month ends, 80% daily coverage since first use and five distinct month-end readings for the descriptive flag. Investigate stale values, revisions, outliers and persistence below.<p><b>B–D · Redundancy and use</b> Signed baskets specify the economic role. A used feature keeps that label even if similar to another. Otherwise |r| ≥ 0.95 within its series flags a duplicate. Average linkage uses distance 1 − |r|, cut at 0.15 within and 0.30 across representative indicators. A low correlation alone earns no promotion.</p><b>E · Equity review</b> At least 20 disjoint outcomes, |r| ≥ 0.20, |ρ| ≥ 0.15, same sign and ≥75% agreement over at least three eras on any of nine exploratory comparisons. Trends and multiple testing can produce many false positives.');
 let pairs=D.pairs,lab=ar(pairs,'Left').map((k,j)=>k+' / '+pairs[j].Right);
 write(guide+chart('funnel','From candidates to applied inputs','Counts for the current filter. Quality gates precede economic designation. The last count requires at least one annual fit.',220)+metrics(['Concept','Redundant','Explore','Insufficient'].map((v,i)=>[['Used','Similar','Explore','Insufficient'][i],rows.filter(r=>r.Decision===v).length,'Filtered features']))+
 (d.length?grid(chart('selection','Selected features · first 16','Pearson r between month-end values. Check the full ledger for larger sets.',480),chart('trade','Stability or inertia?','Each point is a feature. High persistence with few changes can reflect stale data.',480)):'')+
 card('All decisions and nearest alternatives',table(rows,['Feature','Decision','Exclusion','UsedBy','AppliedTo','Fits','FirstFit','LastFit','EquityReview','Months','Coverage','Within','WithinR','Cluster','Cross','CrossR','Lag1','NoiseRatio','ResponseLag','Refresh','Outliers','MedianLag','MaxAge','RevisedShare','RevisionImpact','Confirmed','Conflicts']),'WithinR and CrossR are absolute. RevisionImpact measures average absolute old-period edits in feature SD. Empty cells indicate missing evidence.')+
 detail('Equity evidence for filtered rows',table(D.eq.filter(v=>set.has(v.Feature)&&v.Review)))+
 chart('contrast','Fixed indicator contrasts · full archive','Each pair gives concurrent and one-month lead correlations. Different timing can make a close substitute useful.',390)+card('Incremental variance and median publication lags',table(pairs),'UniqueShare is 1 − r², the residual share against one linear comparator. Lags are calendar days.')+detail('Cross-series clusters',table(D.clusters.slice().sort((a,b)=>a.Cluster-b.Cluster))));
 let steps=[rows.length,rows.filter(v=>v.Decision!=='Insufficient').length,rows.filter(v=>v.Decision==='Concept').length,rows.filter(v=>v.Fits>0).length];plot('funnel',[{...bar(['Candidates','Quality pass','Signed basket','Applied'],steps),text:steps,textposition:'auto'}],axis('Selection stage','Features'));
 if(d.length){heat('selection',d,d,pair(x,x));plot('trade',[scatter(ar(rows,'Refresh'),ar(rows,'Lag1'),ar(rows,'Feature'))],axis('Changed sessions / available sessions','Month-end lag 1 correlation'))}
 plot('contrast',['Correlation','LeftFirst','RightFirst'].map((k,j)=>({...bar(lab,ar(pairs,k),k,colors[j]),orientation:'h',x:ar(pairs,k),y:lab})),axis('Pearson r',''))
 })
}
