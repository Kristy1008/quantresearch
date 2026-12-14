"""Exercise offline local pages and reconcile displayed calculations against Python."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,numpy as np,pandas as pd
out=Path(__file__).resolve().parents[1]/'output'
c=pd.read_parquet(out/'economic_factors_daily.parquet')
hashes=[]
with sync_playwright() as p:
 browser=p.chromium.launch(channel=os.getenv('BROWSER_CHANNEL','chrome'),headless=True)
 for lang in ['zh','en']:
    q=browser.new_page(viewport={'width':1460,'height':965},offline=True)
    errors=[];urls=[];count=[]
    q.on('pageerror',lambda e:errors.append(e.stack or str(e)))
    q.on('request',lambda r:urls.append(r.url[:90]) if r.url.startswith('http') else None)
    q.goto((out/f'econ_factor_research_lab_{lang}.html').as_uri(),timeout=120000)
    hashes.append(q.get_attribute('#payload','data-sha'))
    def run(cmd='',pic=''):
        if cmd:q.evaluate(cmd)
        assert not errors,(cmd,errors)
        assert q.locator('#report').inner_text().strip()
        assert q.evaluate("Array.from(document.querySelectorAll('.chart')).every(el=>!!el.data)"),cmd
        count.append(q.locator('.chart').count())
        if pic and lang=='zh' and os.environ.get('LAB_CAPTURE'):q.screenshot(path=out/(pic+'.png'))
    run('','home')
    run('go(1)','inputs')
    assert len(q.evaluate("chosen('trans')"))==4
    for s in ['ICSA','CPIAUCSL','EvtCPI','CitiInflation','ISM_M','DFF']:
        run("$('sid').value='"+s+"';indicatorChange();switchTab(0)")
        run("switchTab(1)")
        run("switchTab(2)")
    run("go(2)",'screen')
    run("$('ind').value='ICSA';render()")
    run('go(3)','build')
    for f in ['LaborStrength','Prices','LaborNews','BroadNews']:
        for method in ['Balanced','PC1','PC2','Diffusion']:
            run("$('basket').value='"+f+"';$('method').value='"+method+"';switchTab(0)")
            v=q.evaluate("scoreAt(byYear(selectedFactor(),all.at(-1)),all.at(-1))")
            assert np.isclose(v,c[f+'_'+method].iloc[-1],atol=1e-8),(v,f,method)
        run('switchTab(1)','scree')
        run('switchTab(2)')
        run('switchTab(3)')
    run('go(4)','compare')
    run('switchTab(1)')
    run("$('vintage').value='2025';render()")
    run('switchTab(2)','builder')
    run("edit(0,'add','CPIAUCSL__Annual3')")
    run("edit(0,'weight',2)")
    assert q.evaluate('valid(custom()).length')>1000
    run("jump('Custom',5)")
    run('go(5)','equity')
    assert q.evaluate("Math.abs(stats(sample(val('signal'),'EPS',63,0),63).Pearson-rels['LaborPulse_Balanced|EPS|63'].Pearson)<1e-9")
    run('switchTab(1)')
    run('switchTab(2)')
    run('switchTab(3)')
    run("$('signal').value='ICSA__MA4';$('grid').value='W';$('event').value='tail';eqPick()")
    run("$('target').value='Relative_Tech';$('align').value='End';switchTab(0)")
    run("$('regime').value='3';$('grid').value='D';$('delay').value='21';switchTab(1)")
    run('go(6)','library')
    run("mark('Prices_PC1');$('show').value='Saved';render()")
    run("$('show').value='All';$('target').value='M_Tech';$('h').value='504';pageMove(1)")
    assert not urls and not errors,(urls,errors)
    print(lang,len(count),'views',sum(count),'plots',flush=True)
    q.close()
 browser.close()
assert hashes[0]==hashes[1]
