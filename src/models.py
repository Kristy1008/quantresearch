"""At each origin choose representatives without consulting returns. Keep economic signs."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.linalg import subspace_angles
from .settings import *

def endrows(index,f='M'):
    return index[~index.to_period(f).duplicated(keep='last')]

def directions(defs):
    return defs.Direction.astype(float)

def select(x,defs,log,year):
    """x contains training snapshots only. Gate on the last 60 snapshots."""
    k=C['min_months']
    live=x.iloc[-k:]
    ok=(live.notna().mean()>=C['coverage']) & (x.count()>=k) & (live.std()>1e-10)
    screen=defs.loc[ok]
    groups={s:part for s,part in screen.groupby('Series',sort=False)}
    base={}; impulse={}
    for s,part in groups.items():
        states=list(part.index[part.Role=='State'])
        if not states: continue
        pref=['Jobs3','MA4' if 'FromLow' in set(part.Kind) else '', 'Growth'+str(C['windows'][part.Frequency.iloc[0]][2]),'Raw']
        base[s]=next((s+'__'+p for p in pref if s+'__'+p in states),states[0])
        dyn=list(part.index[part.Role=='Impulse'])
        impulse[s]=next((s+'__'+p for p in ['Impulse','Slope','Spread'] if s+'__'+p in dyn),dyn[0] if dyn else None)
    if not base: raise ValueError(f'No eligible state features at {year}. Check minimum history or catalog.')
    rank=x.rank(pct=True)*directions(defs)
    chosen={}; peers={}; default={}
    for g,b in defs.loc[list(base.values())].groupby('Block'):
        anchor=rank[b.index].copy()
        for f,s in zip(b.index,b.Series):
            others=anchor.drop(columns=f)
            cols=groups[s].index[groups[s].Role=='State']
            if others.shape[1]:
                peer=others.mean(axis=1)
                corr=rank[cols].corrwith(peer)
                peers.update(corr.to_dict())
                best=corr.idxmax() if corr.notna().any() else f
                chosen[s]=best if corr[best]>corr[f]+.05 else f
            else: chosen[s]=f
            default[s]=f
    before=chosen.copy()
    corr=x[list(chosen.values())].corr(min_periods=48)
    eligible=log[(log.Available<x.index[-1])&(log.Available>=x.index[0])&(log.NewPeriods>0)]
    dates={s:set(v.Available) for s,v in eligible.groupby('Series')}
    dup={}; pairs=[]
    order=sorted(chosen,key=lambda s:-x[chosen[s]].count())
    for i,s in enumerate(order):
        for q in order[:i]:
            if q in dup: continue
            r=corr.at[before[s],before[q]]
            if not abs(r)>.70: continue
            a=dates.get(s,set()); b=dates.get(q,set())
            extra=len(a-b)/max(1,len(a))
            same=defs.at[before[s],'Block']==defs.at[before[q],'Block']
            cut=abs(r)>.92 and extra<.2 and len(a)>=20 and same
            pairs.append(dict(Origin=year,Series=s,Peer=q,R=r,Exclusive=extra,Remove=cut))
            if cut:
                dup[s]=q
                chosen.pop(s)
                break
    states=list(chosen.values())
    impulses=[impulse[s] for s in chosen if impulse[s]]
    decision=defs[['Series','Block','Family','Role']].copy()
    decision['Origin']=year
    decision['RecentCoverage']=live.notna().mean()
    decision['HistoryMonths']=x.count()
    decision['PeerR']=pd.Series(peers)
    decision['Eligible']=ok
    decision['Selected']=decision.index.isin(states+impulses)
    decision['Broad']=decision.index.isin(base.values())
    def why(f,s):
        if not ok[f]: return 'Insufficient coverage, history or variation'
        if s in dup: return 'High correlation and shared release dates with '+dup[s]
        if f in states: return 'Peer correlation gain >0.05' if f!=default[s] else 'Type default retained'
        if f in impulses: return 'Separate change in state'
        if defs.at[f,'Role']=='Diagnostic': return 'Diagnostic only or nonstationary level'
        if f==base.get(s): return 'Replaced by stronger peer association'
        return 'No qualifying improvement or extra vote for same series'
    decision['Reason']=[why(f,s) for f,s in decision.Series.items()]
    return dict(State=states,Broad=list(base.values()),Impulse=impulses,Unpruned=list(before.values())),decision,pairs

def pca(z):
    cov=z.T@z/len(z)
    v,w=np.linalg.eigh(cov)
    w=w[:,::-1]; v=v[::-1]
    w*=np.where(w.sum(axis=0)<0,-1.,1.)
    return w,v

def match(a,b):
    sim=a.T@b
    i,j=linear_sum_assignment(-np.abs(sim))
    return i,j,np.where(sim[i,j]<0,-1.,1.)

class Fit:
    """Linear map from standardized indicator states to group and global readings."""
    def __init__(self,train,defs,cols,clip=None,fill='mean'):
        self.cols=list(cols)
        a=train[self.cols].to_numpy(float)
        self.d=defs.loc[self.cols]
        self.direction=directions(self.d).to_numpy()
        self.cap=C['clip'] if clip is None else clip
        self.center=np.nanmean(a,axis=0)
        self.scale=np.nanstd(a,axis=0)
        self.scale=np.where(self.scale>1e-10,self.scale,1)
        self.fill=self.center if fill=='mean' else np.nanmedian(a,axis=0)
        self.offset=0
        z=self.norm(a)
        self.offset=z.mean(0)
        self.z=z-self.offset
        self.groups=sorted(self.d.Block.unique())
        self.b=np.array(self.d.Block)
        counts=pd.Series(self.b).value_counts()
        self.balance=np.array([1/np.sqrt(counts[g]) for g in self.b])
        self.maps={}; self.eigen={}; self.vectors={}
        self.add('Global',np.arange(len(self.cols)),self.balance)
        for g in self.groups:
            ix=np.where(self.b==g)[0]
            self.add(g,ix,np.ones(len(ix)))
        self.W=pd.DataFrame(self.maps,index=self.cols)
    def norm(self,a):
        raw=np.where(np.isfinite(a),a,self.fill)
        return np.clip((raw-self.center)/self.scale,-self.cap,self.cap)*self.direction-self.offset
    def add(self,g,ix,balance):
        z=self.z[:,ix]
        u,v=pca(z*balance)
        self.eigen[g]=v
        self.vectors[g]=pd.DataFrame(u,index=self.d.index[ix])
        w=np.column_stack([balance**2,u*balance[:,None]])
        w=w/np.maximum((z@w).std(0),1e-9)
        for i in range(min(w.shape[1],9)):
            k=('EW' if i==0 else 'PC'+str(i))+'_'+g
            self.maps[k]=np.zeros(len(self.cols))
            self.maps[k][ix]=w[:,i]
    def score(self,x):
        return pd.DataFrame(self.norm(x[self.cols].to_numpy(float))@self.W.to_numpy(),index=x.index,columns=self.W.columns)
    def loadings(self,year):
        out=[]
        for group,v in self.vectors.items():
            for j in range(min(8,v.shape[1])+1):
                key=('PC'+str(j) if j else 'EW')+'_'+group
                w=self.W.loc[v.index,key]
                weights=w*self.d.Direction.loc[v.index].astype(float)
                units=weights/pd.Series(self.scale,index=self.cols).loc[v.index]
                for f in v.index:
                    out.append([year,group,j,f,v.at[f,j-1] if j else np.nan,weights[f],units[f],abs(w[f])/abs(w).sum()])
        return pd.DataFrame(out,columns=['Vintage','Group','PC','Feature','Loading','WeightSD','PerRawUnit','AbsShare'])

def parallel(fit,year,next_x):
    rng=np.random.default_rng(4321)
    output=[]
    for g,v in fit.eigen.items():
        idx=fit.vectors[g].index
        loc=fit.d.index.get_indexer(idx)
        b=fit.balance[loc] if g=='Global' else 1
        z=fit.z[:,loc]*b
        future=fit.norm(next_x[fit.cols].to_numpy(float))[:,loc]*b
        null=[]
        for _ in range(C['parallel_draws']):
            shifted=z[(np.arange(len(z))[:,None]+rng.integers(len(z),size=z.shape[1]))%len(z),np.arange(z.shape[1])]
            null.append(np.linalg.eigvalsh(shifted.T@shifted/len(z))[::-1])
        cutoff=np.quantile(null,.95,axis=0)
        keep=int(np.cumprod(v>cutoff).sum())
        vv=v/max(v.sum(),1e-12)
        elbow=int(np.argmax(np.diff(vv,n=2))+2) if len(v)>2 else 1
        proj=fit.vectors[g].to_numpy()
        errors=np.cumsum((future@proj)**2,axis=1).sum(0)/max(1e-12,(future**2).sum())
        for j in range(len(v)):
            output.append([year,g,j+1,vv[j],vv[:j+1].sum(),v[j],cutoff[j],keep,elbow,1-errors[j]])
    return pd.DataFrame(output,columns=['Vintage','Group','K','Share','Cumulative','Eigen','Null95','ParallelK','Elbow','FutureUnexplained'])
