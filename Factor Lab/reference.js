function referenceView(k,i,guide){
 let ids=methods.map(m=>F[k].ID+'_'+m),obs=D.gdp.filter(r=>inside(r.Date)),j=obs.map(r=>idx.get(r.Date)),v=ar(obs,'GDP'),e=j.map(t=>![2008,2009,2020,2021].includes(year(t))),a=ids.map(k=>j.map(t=>factorsAt(k,t))),u=a[ids.indexOf(k)],m=ix(months),ref=pick(series('CFNAI__Raw'),m),y=m.map(t=>factorsAt(k,t));
 let metrics=ids.map((id,l)=>{let z=a[l],sub=z.filter((x,j)=>e[j]),r=v.filter((x,j)=>e[j]);return {Factor:id,N:valid(z).length,GDP_r:corr(z,v),GDP_ex_N:valid(sub).length,GDP_ex_crises:corr(sub,r),CFNAI_r:corr(ref,m.map(t=>factorsAt(id,t)))}});
 note(i,k+' · '+frozenNote());
 write(guide+call(L('GDP is an external economic reference for activity. The first annualized quarterly growth estimate is paired to the quarter it measures. It becomes known later. CFNAI is a broader monthly benchmark with possible input overlap. Low growth correlations are expected for some price and policy measures.','GDP 用于核对活动类经济含义。首次公布的环比年化增速按统计季度配对，实际公布晚于季度末。月度参照 CFNAI 的成分可能与本因子重叠。物价和政策因子与增长弱相关也有经济意义。'))+
 grid(chart('gdp',L('Does the factor track output?','能否跟踪产出'),L('Factor at quarter end against first GDP growth estimate. Hover for release dates.','季末因子与 GDP 首次估计对照。悬停查看发布日期。'),360),chart('gdpcheck',L('Dependence on crisis quarters','对危机季度的依赖'),L('Pearson r by method. The second series excludes 2008–09 and 2020–21. Pairwise samples.','各方法 Pearson r。第二组剔除2008–09与2020–21，使用各自可用样本。'),360))+
 chart('cf',L('Relative to the Chicago Fed activity index','与芝加哥联储活动指数对照'),L('At month ends compare movements in sample SD units. Both are standardized for display on the selected dates.','月末比较相对变化。按所选区间做展示用标准化。'))+card(L('Method comparison','不同方法对照'),table(metrics))+
 detail(L('Quarterly label dates','季度统计期及可获日'),table(obs.map((r,l)=>({...r,Score:u[l]})))));
 plot('gdp',[scatter(u,v,obs.map(r=>r.Date+' → '+r.Available))],axis(score,L('First GDP · % annualized','GDP 首发年化 %')));
 plot('gdpcheck',[bar(methods,ar(metrics,'GDP_r'),L('All','全部'),jade),bar(methods,ar(metrics,'GDP_ex_crises'),L('Ex crises','剔除危机'),navy)],axis('','Pearson r'));
 overlay('cf',m,[k,'CFNAI'],[norm(y),norm(ref)],std)
}
