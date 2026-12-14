function referenceView(k,i,guide){
 let ids=methods.map(m=>F[k].ID+'_'+m),obs=D.gdp.filter(r=>inside(r.Date)),j=obs.map(r=>idx.get(r.Date)),v=ar(obs,'GDP'),e=j.map(t=>![2008,2009,2020,2021].includes(year(t))),a=ids.map(k=>j.map(t=>factorsAt(k,t))),u=a[ids.indexOf(k)],m=ix(months),ref=pick(series('CFNAI__Raw'),m),y=m.map(t=>factorsAt(k,t));
 let metrics=ids.map((id,l)=>{let z=a[l],sub=z.filter((x,j)=>e[j]),r=v.filter((x,j)=>e[j]);return {Factor:id,N:valid(z).length,GDP_r:corr(z,v),GDP_ex_N:valid(sub).length,GDP_ex_crises:corr(sub,r),CFNAI_r:corr(ref,m.map(t=>factorsAt(id,t)))}});
 note(i,k+' · '+frozenNote());
 write(guide+call('GDP is an external economic reference for activity. The first annualized quarterly growth estimate is paired to the quarter it measures. It becomes known later. CFNAI is a broader monthly benchmark with possible input overlap. Low growth correlations are expected for some price and policy measures.')+
 grid(chart('gdp','Does the factor track output?','Factor at quarter end against first GDP growth estimate. Hover for release dates.',360),chart('gdpcheck','Dependence on crisis quarters','Pearson r by method. The second series excludes 2008–09 and 2020–21. Pairwise samples.',360))+
 chart('cf','Relative to the Chicago Fed activity index','At month ends compare movements in sample SD units. Both are standardized for display on the selected dates.')+card('Method comparison',table(metrics))+
 detail('Quarterly label dates',table(obs.map((r,l)=>({...r,Score:u[l]})))));
 plot('gdp',[scatter(u,v,obs.map(r=>r.Date+' → '+r.Available))],axis(score,'First GDP · % annualized'));
 plot('gdpcheck',[bar(methods,ar(metrics,'GDP_r'),'All',jade),bar(methods,ar(metrics,'GDP_ex_crises'),'Ex crises',navy)],axis('','Pearson r'));
 overlay('cf',m,[k,'CFNAI'],[norm(y),norm(ref)],std)
}
