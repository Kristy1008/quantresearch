"""Rebuild with outbound sockets, name resolution and Bloomberg imports prohibited."""
import sys,runpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
def offline(event,args):
    if event in ('socket.connect','socket.getaddrinfo') or (event=='import' and args[0]=='blpapi'):
        raise RuntimeError(event)
sys.addaudithook(offline)
runpy.run_path(str(root/'run_research.py'),run_name='__main__')
