"""Build the current English dashboard with the local cache."""
from pathlib import Path
import runpy

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).resolve().parent / 'econ_research' / 'main.py'), run_name='__main__')
