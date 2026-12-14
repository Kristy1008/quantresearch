"""Ensure generated release logs never cause another full build."""
from pathlib import Path
from types import SimpleNamespace
from importlib.util import module_from_spec,spec_from_file_location
import sys

def test_skip_second_build(tmp_path,monkeypatch):
    spec=spec_from_file_location('runner',Path(__file__).resolve().parents[1]/'main.py')
    runner=module_from_spec(spec)
    spec.loader.exec_module(runner)
    for key in ['IN','DATA','PROC','META','RAW','OUT','ARCH']:
        folder=tmp_path/key
        folder.mkdir()
        monkeypatch.setattr(runner,key,folder)
    monkeypatch.setattr(runner,'ROOT',tmp_path)
    for p in [tmp_path/'src',tmp_path/'ui']:p.mkdir()
    for p in [runner.RAW/'events.parquet',runner.PROC/'events.parquet',tmp_path/'universe.xlsx',
              tmp_path/'factor_config.yaml',tmp_path/'src/data_manager.py',tmp_path/'src/sessions.py']:
        p.write_bytes(b'synthetic')
    monkeypatch.setattr(runner,'universe',lambda:None)
    monkeypatch.setattr(runner,'validate',lambda:None)
    monkeypatch.setattr(runner,'prepare',lambda u:None)
    monkeypatch.setattr(sys,'argv',['main.py'])
    calls=[]
    def execute(k):
        calls.append(k)
        if k=='engineering':(runner.PROC/'release_log.parquet').write_bytes(b'generated')
    monkeypatch.setattr(runner,'importlib',SimpleNamespace(import_module=lambda k:SimpleNamespace(main=lambda:execute(k))))
    runner.main()
    runner.main()
    assert calls.count('engineering')==calls.count('report')==1
    (runner.PROC/'events.parquet').write_bytes(b'changed')
    runner.main()
    assert calls.count('engineering')==2
