"""Cache-only workflow. All paths are relative to the project, regardless of working directory."""
import argparse,hashlib,importlib,sys,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
def offline(event,args):
    if event in ('socket.connect','socket.getaddrinfo') or (event=='import' and args[0]=='blpapi'):
        raise RuntimeError('Research runs without network access')
if __name__=='__main__':sys.addaudithook(offline)
from base import *
from data_manager import prepare

def log(s):
    print(s,flush=True)
    with (META/'progress.log').open('a',encoding='utf8') as f:
        print(datetime.now(timezone.utc).isoformat(),s,file=f)
def stamp(paths):
    h=hashlib.sha256()
    for p in sorted(paths):
        if not p.is_file():continue
        h.update(p.relative_to(ROOT).as_posix().encode())
        with p.open('rb') as stream:h.update(hashlib.file_digest(stream,'sha256').digest())
    return h.hexdigest()
def validate():
    ev=p1('events')
    if ev.duplicated(['Series','Period','Available']).any():raise ValueError('Duplicate dated records')
    q=ev.dropna(subset=['Effective'])
    if not (q.Effective>q.Available).all():raise ValueError('Premature macro use')
    idx=p1('market').index
    if not idx.is_monotonic_increasing or not idx.is_unique:raise ValueError('Invalid exchange calendar')
    log(f'Validated {len(ev):,} dated records and {len(idx):,} sessions')
def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--module',choices=['features','factors','sectors','backtests','report','analogs'])
    mode.add_argument('--report-only',action='store_true')
    mode.add_argument('--html-only',action='store_true')
    mode.add_argument('--rebuild',action='store_true')
    args=parser.parse_args()
    import report
    if args.html_only:
        report.html();return
    if args.report_only or args.module=='report':
        report.main();return
    u=universe()
    if not (RAW/'events.parquet').exists():raise SystemExit('Run python pull_data.py first or provision an authorized archive.')
    state=META/'build.json';history=json.loads(state.read_text()) if state.exists() else {}
    cfg=[ROOT/'factor_config.yaml',ROOT/'universe.xlsx',*IN.glob('*.csv'),*IN.glob('*.yaml')]
    seed=stamp([*RAW.rglob('*'),*(DATA/'inbox').glob('*.parquet'),ROOT/'universe.xlsx',ROOT/'src/data_manager.py',ROOT/'src/sessions.py'])
    if seed!=history.get('seed') or args.rebuild or not (PROC/'events.parquet').exists():
        prepare(u)
    validate()
    # Engineering writes release_log during a build. Include it in the final fingerprint.
    def build_key():
        return stamp([*cfg,*PROC.glob('*.parquet'),*ARCH.glob('*'),*(ROOT/'src').glob('*.py')])
    key=build_key()
    ui=stamp((ROOT/'ui').glob('*'))
    if key==history.get('key') and not args.rebuild and not args.module and all((OUT/n).exists() for n in history.get('outputs',[])):
        log('Validated prior computation. No changes to data, source or configuration.')
        if ui!=history.get('ui'):
            report.html();history['ui']=ui;state.write_text(json.dumps(history))
        return
    dest=META/'versions'/stamp(cfg)[:16];dest.mkdir(parents=True,exist_ok=True)
    for p in cfg:(dest/p.name).write_bytes(p.read_bytes())
    stages=['engineering','selection','construction','evaluation','supplement','calendar_check','macro','backtest','sector_research','historical_analogs','equity_models','report']
    if args.module:
        if args.module in ['features','factors']:
            stages=stages[:2] if args.module=='features' else stages[1:7]
        else:stages=[{'sectors':'sector_research','backtests':'backtest','analogs':'historical_analogs'}[args.module]]
    if state.exists():state.unlink()
    for name in stages:
        log('Running '+name)
        importlib.import_module(name).main()
        log('Completed '+name)
    if not args.module:
        history=dict(seed=seed,key=build_key(),ui=ui,outputs=[n.name for n in OUT.iterdir() if n.is_file() and n.suffix in ['.csv','.xlsx','.parquet','.html','.local']])
        state.write_text(json.dumps(history,indent=2))
    log('Done')
if __name__=='__main__':main()
