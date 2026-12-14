"""Full-period research diagnostics are isolated from the historical inclusion gates."""
from base import *
from scipy.cluster.hierarchy import linkage,fcluster
from scipy.spatial.distance import squareform
def pairwise(a,b):
    good=np.isfinite(a*b)
    if good.sum()<12:return np.nan
    x=a[good];y=b[good]
    if x.std()<1e-12 or y.std()<1e-12:return np.nan
    return np.corrcoef(x,y)[0,1]
def main():
    x=frame('economic_features_daily');d=read('feature_dictionary').set_index('Feature')
    m=dates(x.index);a=x.loc[m];meta=read('series').set_index('Series')
    bridge=frame('revision_bridge')
    uses={k:[] for k in d.index}
    for r in roles().itertuples():
        for term in r.Inputs.split():uses[term.lstrip('-')].append(r.ID)
    out=[];examples=[]
    for series,part in d.groupby('Series'):
        keys=part.index.tolist();source=meta.loc[series]
        sub=a[keys]
        c=sub.corr(min_periods=36).abs().fillna(0)
        np.fill_diagonal(c.values if c.values.flags.writeable else np.empty((1,1)),0)
        distance=1-c.values;np.fill_diagonal(distance,0)
        clusters=fcluster(linkage(squareform(distance,checks=False),method='average'),.15,'distance') if len(c)>1 else [1]
        anchor=series+'__Raw' if series+'__Raw' in keys else keys[0]
        freq={'M':'M','W':'W-FRI','Q':'Q','D':None}.get(source.Frequency)
        native=x.loc[dates(x.index,freq),keys] if freq else x[keys]
        raw=native[anchor].diff()
        for j,key in enumerate(keys):
            u=x[key];v=sub[key].dropna();b=native[key];delta=b.diff();dx=delta.dropna().values
            candidates=c[key].drop(key)
            if not len(candidates):near='';r=np.nan
            else:near=candidates.idxmax();r=candidates.max()
            coverage=u.loc[u.first_valid_index():].notna().mean()
            change=delta.std();noise=change/raw.std() if raw.std()>0 and part.loc[key,'Unit']==source.Unit else np.nan
            stats=[pairwise(delta.values,raw.shift(i).values) for i in range(0,min(19,1+int(part.loc[key,'Window'])))] if part.loc[key,'Family']=='Average' else []
            lag=int(np.nanargmax(np.abs(stats))) if len(stats) and np.isfinite(stats).any() else np.nan
            rev=np.nan
            if key in bridge and u.std()>0:
                e=(bridge[key]-u.shift()).abs().dropna()
                rev=e.mean()/u.std() if len(e) else np.nan
            flat=v.nunique()<5
            role='Insufficient' if len(v)<36 or flat or coverage<.8 else 'Concept' if uses[key] else 'Redundant' if r>=.95 else 'Explore'
            out.append(dict(Feature=key,Series=series,Block=part.loc[key,'Block'],Decision=role,Distinct=v.nunique(),Exclusion=(' / '.join(msg for flag,msg in [(len(v)<36,'Fewer than 36 observed months'),(flat,'Fewer than five distinct values'),(coverage<.80,'Daily coverage below 80%')] if flag) if role=='Insufficient' else 'Within-indicator |r| at least 0.95' if role=='Redundant' else 'Outside signed hypothesis baskets' if role=='Explore' else 'Proposed on economic grounds, subject to annual gates'),UsedBy=' '.join(uses[key]),
                    Months=len(v),Coverage=coverage,Within=near,WithinR=r,Cluster=clusters[j],Lag1=sub[key].autocorr(),
                    Outliers=((v-v.mean()).abs()>3.5*v.std()).mean(),Refresh=(u.diff().abs()>1e-10).sum()/u.count(),
                    RevisedShare=source.RevisedShare,RevisionImpact=rev,NoiseRatio=noise,ResponseLag=lag,NativeSD=change,
                    MedianLag=source.MedianLagDays,MaxAge=source.MaxAgeDays,Confirmed=source.ConfirmedDates,Conflicts=source.ProviderDifferences))
    result=pd.DataFrame(out).set_index('Feature')
    for block,q in d.groupby('Block'):
        active=q.index
        corr=a[active].corr(min_periods=36).abs()
        ids=q.Series.to_numpy()
        u=corr.to_numpy(copy=True);u[ids[:,None]==ids[None,:]]=np.nan
        winners=np.nan_to_num(u,nan=-1).argmax(axis=1)
        best=u[np.arange(len(u)),winners]
        result.loc[active,'CrossR']=best
        result.loc[active,'Cross']=np.where(np.isfinite(best),active.values[winners],'')
    # Predefined contrasts. GDP first prints are aligned by economic reference quarter for diagnosis only.
    pairs=[('ICSA__MA4','CCSA__MA4'),('CPIAUCSL__Growth12','PCEPI__Growth12'),('CPILFESL__Growth12','PCEPILFE__Growth12'),
           ('ISM_M__Raw','CHICAGO__Raw'),('ISM_M__Raw','ISM_S__Raw'),('Bloomberg__Raw','Citi__Raw'),('PAYEMS__Jobs3','UNRATE__Raw')]
    for l,r in pairs:
        if l not in a or r not in a:continue
        u=a[[l,r]].dropna()
        examples.append(dict(Left=l,Right=r,First=u.index.min(),N=len(u),Correlation=u[l].corr(u[r]),UniqueShare=1-u[l].corr(u[r])**2,
            LeftLag=meta.at[l.split('__')[0],'MedianLagDays'],RightLag=meta.at[r.split('__')[0],'MedianLagDays'],
            LeftFirst=pairwise(u[l].values[:-1],u[r].values[1:]),RightFirst=pairwise(u[r].values[:-1],u[l].values[1:])))
    write(pd.DataFrame(examples),'indicator_pairs')
    reps=[]
    for s,b in d.groupby('Series'):
        available=b.index.tolist()
        k=next((k for k in [s+'__Growth12',s+'__Growth52',s+'__Growth4',s+'__Raw'] if k in available),available[0])
        reps.append(k)
    v=a[reps].corr(min_periods=36)
    dis=1-v.abs().fillna(0).values;np.fill_diagonal(dis,0)
    c=fcluster(linkage(squareform(dis,checks=False),method='average'),.3,'distance')
    write(pd.DataFrame(dict(Feature=reps,Cluster=c)),'cross_clusters')
    write(result.reset_index(),'feature_selection_results')
    print(result.Decision.value_counts().to_dict())
if __name__=='__main__':main()
