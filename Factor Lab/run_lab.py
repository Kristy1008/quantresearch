"""Rebuild from local archives with outbound sockets and vendor imports disabled."""
import sys,argparse,datetime,hashlib
def deny(event,args):
    if event in ('socket.connect','socket.getaddrinfo') or (event=='import' and args[0]=='blpapi'):
        raise RuntimeError('Offline pipeline blocked '+event)
if __name__=='__main__':sys.addaudithook(deny)
from base import *
def main():
    names=['engineering','selection','construction','evaluation','supplement','calendar_check','publish_lab']
    p=argparse.ArgumentParser()
    opts=p.add_mutually_exclusive_group()
    opts.add_argument('--report-only',action='store_true')
    opts.add_argument('--html-only',action='store_true')
    opts.add_argument('--start',choices=names)
    args=p.parse_args()
    def log(s):
        with (OUT/'progress.txt').open('a',encoding='utf8') as f:
            print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,file=f)
        print(s,flush=True)
    if args.html_only:
        import publish_lab
        publish_lab.html();return
    if args.report_only:args.start='publish_lab'
    files=[ROOT/'config.yaml',IN/'factors.csv',IN/'gaps.csv',IN/'rationale.csv']
    key=hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()[:12]
    dest=OUT/'versions'/(C['version']+'-'+key);dest.mkdir(parents=True,exist_ok=True)
    for f in files:(dest/f.name).write_bytes(f.read_bytes())
    log('Configuration '+key)
    for n in names[names.index(args.start or names[0]):]:
        log('Starting '+n)
        __import__(n).main()
        log('Completed '+n)
if __name__=='__main__':main()
