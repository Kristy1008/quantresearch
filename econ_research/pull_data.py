from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from data_manager import *
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--through')
    p.add_argument('--plan',action='store_true')
    p.add_argument('--incremental',action='store_true')
    p.add_argument('--cache-only',action='store_true')
    p.add_argument('--approved-initial',action='store_true',help='Authorize the first historical download on an entitled machine')
    a=p.parse_args()
    end=pd.Timestamp(a.through) if a.through else complete_day()
    if end>complete_day():raise ValueError('Use completed sessions')
    u=universe()
    from bootstrap import import_snapshot,initialize
    if not a.plan:import_snapshot()
    q=plan(u,end)
    q.to_csv(META/'plan.csv',index=False)
    print('Through',end.date(),q.Status.value_counts().to_dict())
    if a.plan:return
    if not (RAW/'events.parquet').exists():
        if a.cache_only:raise SystemExit('No authorized cache found. Set ECON_DATA_HOME or use an entitled terminal.')
        initialize(u,end,a.approved_initial)
        q=plan(u,end);q.to_csv(META/'plan.csv',index=False)
    if not a.cache_only:acquire(u,q)
    prepare(u)
    check=plan(u,end)
    print('After processing',check.Status.value_counts().to_dict())
    check.to_csv(META/'remaining.csv',index=False)
if __name__=='__main__':main()
