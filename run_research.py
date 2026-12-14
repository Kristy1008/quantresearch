"""Offline entry point. Forecast models never contact providers."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
from src.features import build
from src.sensitivity import sensitivity,attribute
from src.diagnostics import *
import time,sys,hashlib

def run():
    start=time.time()
    x,defs,log,bridge,px,meta,check=build()
    from src.bloomberg_check import run as check_bloomberg_dates
    check_bloomberg_dates(px)
    gd=pd.read_parquet(PROC/'gdp.parquet')
    r=validate(x,defs,log,px,gd)
    print('Checking sensitivity and attribution',flush=True)
    sens,heat,pure=sensitivity(x,defs,r['fits'])
    from src.revisions import vintage_effect
    sens=pd.concat([sens,vintage_effect(r,x,defs)],ignore_index=True)
    attr,by,err=attribute(x,bridge,log,r)
    print('Maximum reconciliation error',err,flush=True)
    info,flow,new=information(r,meta,log,attr,by)
    master,corr,claims=diagnostics(x,defs,log,px,r,meta,gd)
    tables=dict(feature_selection_results=master.reset_index(),factor_comparison=r['comparison'],
       annual=r['annual'],economic=r['economic'],feature_oos=r['univariate'],factor_count=r['scree'],
       decision_history=r['decisions'],redundancy=r['pairs'],factor_sensitivity=sens,
       pure_weights=pure,loadings=r['weights'],flow=flow,claims=claims,paired=robustness(r),correlations=corr.rename_axis('Feature').reset_index())
    post=r['predictions'].loc[r['predictions'].index.year>=max(C['test'],2022)]
    if not post.empty: tables['post2021']=compare(post)
    for k,d in tables.items(): d.to_csv(OUT/(k+'.csv'),index=False)
    for k,d in dict(macro_factors_daily=r['factors'],predictions=r['predictions'],economic_predictions=r['economic_predictions'],
        factor_attribution_daily=attr,contributions=by,arrivals=info,revision_map=heat).items():
        d.to_parquet(OUT/(k+'.parquet'))
    inputs=[Path('config.yaml'),Path('input/macro_universe.xlsx')]+list(RAW.rglob('*'))
    hashes={p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs if p.is_file()}
    (OUT/'run_manifest.json').write_text(json.dumps(dict(config=C,hashes=hashes,reconciliation=err,
        python=sys.version,pandas=pd.__version__,numpy=np.__version__),indent=2))
    print('Saved research tables in',round(time.time()-start,1),'seconds',flush=True)

if __name__=='__main__':
    if '--report-only' not in sys.argv: run()
    if '--tables-only' not in sys.argv:
        from src.reporting import export
        export('--html-only' in sys.argv)
