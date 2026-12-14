from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from base import *
from custom import estimate
from playwright.sync_api import sync_playwright
path=OUT/'econ_factor_research_lab_zh.html'
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.getenv('BROWSER_CHANNEL','chrome'),headless=True)
    q=browser.new_page(offline=True)
    errors=[];q.on('pageerror',lambda e:errors.append(str(e)))
    q.goto(path.as_uri(),timeout=120000)
    q.evaluate('go(5)')
    checks=q.evaluate("""()=>targets.flatMap(t=>A.hs.map(h=>{
        let a=sample('LaborPulse_Balanced',t,h,0),z=rels['LaborPulse_Balanced|'+t+'|'+h],r=corr(ar(a,'x'),ar(a,'y'));
        return [t,h,a.length===z.N,Math.abs(r-z.Pearson)<1e-8]
    }))""")
    assert len(checks)==350 and all(n and r for t,h,n,r in checks),[v for v in checks if not all(v[2:])][:5]
    q.evaluate("go(4);switchTab(2);edit(0,'weight',2)")
    with q.expect_download() as down:q.evaluate('exportConfig()')
    cfg=json.loads(down.value.path().read_text())
    z,_,_,_=estimate(cfg)
    browser_series=np.array(q.evaluate('custom()'),dtype=float)
    np.testing.assert_allclose(z.Custom,browser_series,atol=1e-8,equal_nan=True)
    q.evaluate("go(6);mark('LaborPulse_PC2')")
    with q.expect_download() as download:q.evaluate('saveList()')
    assert 'LaborPulse_PC2' in download.value.path().read_text(encoding='utf-8-sig')
    assert not errors,errors
    print('350 target/horizon cells, weighted series, JSON and shortlist agree.')
    browser.close()
