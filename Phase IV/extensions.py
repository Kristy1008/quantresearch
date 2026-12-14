"""Secondary diagnostic on persistent errors and sector earnings. Never choose a winner in-sample."""
from forecast import *
def main():
    f=read('panel');wk=at(f.index,'W-FRI')
    tests=[];fix=[]
    for w in ['Expanding','FiveYear']:
        a=f.loc[wk]
        k='PE~'+w+'~Replay~'
        base=a[k+'Anchor'];gap=a.PE-base
        for yr in range(C['first_test'],END.year+1):
            tr=gap[gap.index.year<yr].dropna()
            if w=='FiveYear':tr=tr[tr.index>=pd.Timestamp(yr-5,1,1)]
            te=a[a.index.year==yr]
            out=pd.DataFrame(dict(Date=te.index,End=te.index,Actual=te.PE,Anchor=base.loc[te.index],Overlay=te[k+'Overlay']))
            out['AnnualBias']=out.Anchor+tr.mean();out['LastYear']=out.Anchor+tr.iloc[-52:].mean()
            out['RecentGap']=out.Anchor+gap.shift(1).reindex(te.index)
            out['LastPE']=a.PE.shift(1).reindex(te.index)
            fix.append(out.assign(Window=w))
    r=pd.concat(fix,ignore_index=True);cache(r,'residual_controls')
    for w,t in r.groupby('Window'):
        for b in ['Anchor','AnnualBias','LastYear','RecentGap','LastPE']:
            tests.append(dict(Window=w,Target='PE',H=0,**compare(t,0,'Overlay',b)))
    a=f.loc[wk]
    h=63
    levels=f[['E_'+k for k in SECT]]
    ret=100*(levels/levels.shift(h)-1)
    sector=pd.DataFrame({'Tech':ret.E_Tech,'Others':ret.drop(columns='E_Tech').median(axis=1).where(ret.drop(columns='E_Tech').count(1)>=8)})
    components=[]
    for t in sector:
        ds=pd.DataFrame(dict(Date=wk,End=f.index.to_series().shift(-h).loc[wk],Actual=sector[t].shift(-h).loc[wk]),index=wk)
        predictors=pd.concat([sector[t].rename('Past'),f[['RealImpulse','S_Credit','S_Inflation','BEGrowth']]],axis=1)
        for yr in range(C['first_test'],END.year+1):
            tr=ds[ds.End<pd.Timestamp(yr,1,1)].dropna().index;te=ds.index[ds.index.year==yr]
            u=ds.loc[tr,'Actual'].values;x=predictors.loc[tr];z=((predictors-x.mean())/x.std(ddof=0)).fillna(0)
            out=ds.loc[te].copy()
            for name,n in [('History',1),('WithMacro',5)]:
                X=z.loc[tr].values[:,:n]
                co=np.linalg.solve(X.T@X+len(X)*C['ridge']*np.eye(n),X.T@(u-u.mean()))
                out[name]=u.mean()+z.loc[te].values[:,:n]@co
            components.append(out.assign(Target=t))
    v=pd.concat(components,ignore_index=True)
    cache(v,'tech_checks')
    for t,b in v.groupby('Target'):tests.append(dict(Target=t,H=h,Window='Expanding',**compare(b,h,'WithMacro','History')))
    results=pd.DataFrame(tests)
    results['Holm']=holm(results.P)
    save(results,'controls')
    print(results[['Window','Target','Base','Skill','Low','High','Recent']].round(2).to_string(index=False))
if __name__=='__main__':main()
