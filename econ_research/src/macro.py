"""Economic diagnostics and primary library. No equity variables in the construction."""
from base import *
from evaluation import relationships
PAIRS={'GrowthLabor':('Growth','LaborStrength'),'DemandHousing':('Consumption','Housing'),
       'GrowthCredit':('Growth','CreditSupply'),'StateMomentum':('Growth','GrowthPulse'),
       'GrowthSurprise':('Growth','BroadNews'),'GrowthInflation':('Growth','Prices'),
       'HardSurvey':('Growth','BusinessMood')}
def breadth(x):
    rules=yaml.safe_load((IN/'breadth.yaml').read_text())
    rules['Overall']=' '.join(rules[k] for k in ['Growth','Labor','Consumption','Housing'])
    vals={};components={};config=[]
    for block,inputs in rules.items():
        terms={t.lstrip('-'):(-1 if t.startswith('-') else 1) for t in inputs.split() if t.lstrip('-') in x}
        assert len({k.split('__')[0] for k in terms})==len(terms)
        if len(terms)<2:continue
        levels=x[list(terms)]*pd.Series(terms)
        for n in [21,63,126]:
            k=block+'Breadth'+str(n)
            d=levels.diff(n)
            count=d.count(axis=1)
            up=d.gt(0).sum(axis=1);down=d.lt(0).sum(axis=1)
            vals[k]=(100*up/count).where(count>=max(2,int(np.ceil(len(terms)/2))))
            for name,v in [('Up',up),('Down',down),('Flat',count-up-down),('Eligible',count)]:vals[k+'|'+name]=v
            for f,sgn in terms.items():
                components[k+'|'+f]=np.sign(d[f])
                config.append(dict(Factor=k,Feature=f,Sign=sgn,Sessions=n,Group=block))
    return pd.DataFrame(vals),pd.DataFrame(components),pd.DataFrame(config)
def divergence(f):
    idx=f.index;m=dates(idx);maps=[];out={}
    for tag,(a,b) in PAIRS.items():
        names=[a+'_Balanced',b+'_Balanced']
        if not set(names)<=set(f):continue
        pair=f[names];z=pd.DataFrame(index=idx,columns=['Left','Right','Gap','Residual'],dtype=float)
        for y in idx.year.unique():
            past=pair.loc[m[m.year<y]].tail(120).dropna()
            if len(past)<36 or (past.std()<1e-8).any():continue
            mu=past.mean();sd=past.std(ddof=0);beta=past.corr().iloc[0,1]
            live=(pair[pair.index.year==y]-mu)/sd
            z.loc[live.index]=np.c_[live,live.iloc[:,0]-live.iloc[:,1],live.iloc[:,0]-beta*live.iloc[:,1]]
            maps.append(dict(Pair=tag,Year=y,Left=names[0],Right=names[1],Beta=beta,CenterLeft=mu.iloc[0],CenterRight=mu.iloc[1],ScaleLeft=sd.iloc[0],ScaleRight=sd.iloc[1],N=len(past)))
        for col in z:out[tag+col]=z[col]
    return pd.DataFrame(out),pd.DataFrame(maps)
def regimes(x,f):
    m=dates(f.index);out=[]
    modes=[('State','Growth_Balanced','Prices_Balanced',0,0,0,1),
       ('Momentum','GrowthPulse_Balanced','InflationPulse_Balanced',0,0,0,1),
       ('Confirmed','Growth_Balanced','Prices_Balanced',0,0,.2,2),
       ('Payroll','PAYEMS__Growth3','CPIAUCSL__Growth3',0,100*(1.025**.25-1),0,1),
       ('News','BEGrowth__Raw','BEInflation__Raw',0,0,0,1)]
    for kind,g,p,gc,ic,band,n in modes:
        values=f if g in f else x
        if not {g,p}<=set(values):continue
        previous=None;candidate=None;count=ep=0
        for dt,(a,b) in values.loc[m,[g,p]].iterrows():
            if not np.isfinite(a+b):
                previous=candidate=None;count=0;continue
            def side(v,c,prior):
                if band and abs(v-c)<band:return prior
                return int(v>=c)
            i=side(a,gc,previous//2 if previous is not None else None)
            j=side(b,ic,previous%2 if previous is not None else None)
            if i is None or j is None:continue
            raw=2*i+j;count=count+1 if candidate==raw else 1;candidate=raw
            code=raw if count>=n else previous
            if code is None:continue
            if code!=previous:ep+=1
            out.append(dict(Date=dt,Method=kind,Code=code,Raw=raw,Growth=a,Inflation=b,Gcut=gc,Icut=ic,GInput=g,IInput=p,Band=band,Confirmation=n,Episode=ep,Entry=previous!=code,Previous=previous))
            previous=code
    return pd.DataFrame(out)
def main():
    x=frame('economic_features_daily');f=frame('economic_factors_daily')
    m=dates(f.index);q=frame('factor_comparison_results').loc[lambda t:t.Factor.isin(f.columns)].copy()
    br,votes,config=breadth(x);dv,maps=divergence(f)
    save(br,'breadth');save(votes,'breadth_votes');write(config,'breadth_inputs')
    save(dv,'divergences');write(maps,'divergence_parameters')
    rg=regimes(x,f);save(rg,'regimes')
    derived=pd.concat([br.filter(regex=r'Breadth\d+$'),dv.filter(regex='(Gap|Residual)$')],axis=1)
    allf=pd.concat([f,derived],axis=1)
    core=q.loc[q.Core,'Factor'].tolist()+['OverallBreadth63']
    save(allf[core],'core_factors_daily')
    save(allf,'exploratory_factors_daily')
    extra=[]
    for k,v in derived.items():
        isbr='Breadth' in k
        tag=k.split('Breadth')[0] if isbr else k.replace('Gap','').replace('Residual','')
        extra.append(dict(Factor=k,ID=k,Family=tag,Method='Share' if isbr else 'Residual' if k.endswith('Residual') else 'Gap',Concept='Breadth' if isbr else 'Divergence',
            Label=k,Section='Breadth' if isbr else 'Divergence',N=v.count(),First=v.first_valid_index(),Last=v.last_valid_index(),LastValue=v.dropna().iloc[-1] if v.count() else np.nan,Core=k in core,
            ChangeDays=(v.diff().abs()>1e-9).sum()/max(v.count(),1),Unit='%' if isbr else 'prior SD',Version=C['version']))
    register=pd.concat([q.assign(Unit='score'),pd.DataFrame(extra)],ignore_index=True)
    for name in ['First','Last']:
        register[name]=pd.to_datetime(register[name],format='mixed').dt.strftime('%Y-%m-%d')
    register['Version']=C['version']
    register['Interpretation']=register.Interpretation.fillna('Derived')
    register['Inputs']=register.ID.map(roles().set_index('ID').Inputs)
    register['Mechanism']=register.ID.map(roles().set_index('ID').Mechanism)
    for i,r in register[register.Factor.isin(derived)].iterrows():
        if r.Concept=='Breadth':
            register.at[i,'Inputs']=' '.join(('' if v.Sign>0 else '-')+v.Feature for v in config[config.Factor==r.Factor].itertuples())
            register.at[i,'Mechanism']='Share rising over '+r.Factor.split('Breadth')[-1]+' sessions, one vote per indicator. Inflation counts rising pressure.'
        else:
            register.at[i,'Inputs']=' / '.join(PAIRS[r.Family])
            register.at[i,'Mechanism']='Prior-window standardized left less '+('fitted right exposure' if r.Method=='Residual' else 'standardized right')
    corr=allf.loc[m,core].corr(min_periods=36)
    rows=[]
    for k in core:
        v=allf[k];rel=corr[k].drop(k).abs().dropna()
        info=register[register.Factor==k].iloc[0]
        rows.append(dict(Factor=k,First=info.First,Last=info.Last,ChangeDays=info.ChangeDays,ReleaseDays=info.ReleaseDays,Stability=info.Stability,
                     Closest=rel.idxmax() if len(rel) else '',AbsR=rel.max(),Mechanism=info.Mechanism,Inputs=info.Inputs,
                     Choice='One vote per series captures participation.' if k=='OverallBreadth63' else 'Equal indicator budgets limit repeated transforms. Fixed economic signs remain readable across refits.'))
    write(pd.DataFrame(rows),'core_review')
    write(register,'factor_dictionary')
    save(register,'factor_comparison_results')
    y=derived.loc[m].values;results=[]
    for t in ['EPS','PE','Price','Total','NetEPS','PEpoints','VIX']+[a+k for k in C['sectors'] for a in ['Relative_','P_','E_','M_']]:
        for h in H:
            d=relationships(y,target(t,h).loc[m].values[:,None],f.index.get_indexer(m),h,m.year)
            results.append(pd.DataFrame(dict(Factor=derived.columns,Target=t,H=h,**d)))
    save(pd.concat([frame('factor_target_relationships').loc[lambda t:t.Factor.isin(f.columns)],*results],ignore_index=True),'factor_target_relationships')
    checks=[]
    for k in derived:
        a=derived.loc[m,k].dropna()
        if len(a)<12:continue
        state=rg[rg.Method=='State'].set_index('Date').Code.reindex(m)
        transitions=state.ne(state.shift(-1)).where(state.notna()&state.shift(-1).notna()).reindex(a.index)
        tail=a.abs()>=a.abs().quantile(.9) if 'Breadth' not in k else (a-50).abs()>=(a-50).abs().quantile(.9)
        checks.append(dict(Factor=k,Lag1=a.autocorr(),Next3ChangeR=a.corr(a.shift(-3)-a),ExtremeTransition=transitions[tail].mean(),OrdinaryTransition=transitions[~tail].mean(),N=len(a)))
    write(pd.DataFrame(checks),'macro_diagnostics')
    print('Core',len(core),'registry',len(register),'regime observations',len(rg))
if __name__=='__main__':main()
