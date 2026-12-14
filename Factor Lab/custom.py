"""Reproduce the browser combination and estimate custom PCA under the same annual gates."""
from base import *
from construction import construct,transform
import argparse,hashlib
def estimate(cfg):
    rows=pd.DataFrame(cfg['items'])
    if cfg['version']!=C['version'] or cfg['mode'] not in ('EW','Weighted'):raise ValueError('Unrecognized recipe')
    keys=rows.Feature.tolist()
    if len(keys)!=len(set(keys)) or not set(keys)<=set(read('feature_dictionary').Feature):raise ValueError('Unknown or duplicate features')
    if not rows.sign.isin([-1,1]).all() or not (np.isfinite(rows.weight)&(rows.weight>=0)).all():raise ValueError('Invalid weights or signs')
    if cfg['mode']=='EW':rows['weight']=1.
    if rows.loc[rows.weight>0].Feature.str.split('__').str[0].nunique()<2:raise ValueError('Select at least two different indicators with positive weight')
    spec=pd.DataFrame([dict(ID='Custom',Family='User',Concept='User',Label='Custom',ZH='自建',Core=0,
       Inputs=' '.join(('-' if r.sign<0 else '')+r.Feature for r in rows.itertuples()))])
    x=pd.read_parquet(OUT/'economic_features_daily.parquet',columns=keys)
    z,w,c,changes,meta,gates,scree=construct(spec,x,pd.DataFrame(index=x.index),{},custom=True)
    if w.empty:raise ValueError('No qualified training sample')
    # Reuse the PC1 fit's per-column normalization. Weights are supplied by the user.
    request=rows.set_index('Feature').weight
    out=[];z['Custom']=np.nan
    for yr,g in w[w.Method=='PC1'].groupby('Vintage'):
        p=g.copy();p['Weight']=p.Feature.map(request);p=p[p.Weight>0]
        if p.Series.nunique()<2:continue
        p['Weight']/=p.Weight.sum()
        p['Factor']='Custom';p['Method']=cfg['mode'];p[['PriorCosine','OtherPC','InputCorr']]=np.nan
        a=x.loc[x.index.year==yr,p.Feature.tolist()]
        values=transform(a.values,p.Center.values,p.Scale.values,p.Sign.values,p.Offset.values,'Weighted')
        coverage=pd.concat([a[b.Feature.tolist()].notna().any(axis=1) for _,b in p.groupby('Series')],axis=1).sum(axis=1)
        ok=coverage>=max(2,int(np.ceil(p.Series.nunique()/2)))
        z.loc[a.index,'Custom']=np.where(ok,values@p.Weight.values,np.nan)
        out.append(p)
    return z,pd.concat([w,*out],ignore_index=True),gates,scree
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('config',type=Path)
    cfg=json.loads(parser.parse_args().config.read_text(encoding='utf-8-sig'))
    v=json.dumps(cfg,sort_keys=True)
    dest=OUT/'custom'/hashlib.sha256(v.encode()).hexdigest()[:12]
    z,w,g,s=estimate(cfg);dest.mkdir(parents=True,exist_ok=True)
    (dest/'recipe.json').write_text(v,encoding='utf8')
    z.to_csv(dest/'values.csv');z.to_parquet(dest/'values.parquet')
    for data,name in [(w,'weights'),(g,'eligibility'),(s,'scree')]:data.to_csv(dest/(name+'.csv'),index=False)
    print(dest)
if __name__=='__main__':main()
