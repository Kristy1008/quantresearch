"""Exercise the actual offline report with desktop Chrome and no network."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
out=Path(__file__).resolve().parents[1]/'output'
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL','chrome'),headless=True)
    q=browser.new_page(viewport={'width':1512,'height':996},offline=True)
    errors=[];urls=[];counts=[]
    q.on('pageerror',lambda e:errors.append(e.stack or str(e)))
    q.on('request',lambda r:urls.append(r.url[:120]) if r.url.startswith('http') else None)
    q.goto((out/'econ_research.html').as_uri(),timeout=120000)
    def run(script='',name=''):
        if script:q.evaluate(script)
        assert not errors,(script,errors[:2])
        assert q.locator('#report').inner_text().strip()
        assert q.evaluate("Array.from(document.querySelectorAll('.chart')).every(el=>!!el.data)"),script
        counts.append(q.locator('.chart').count())
        if name and os.getenv('SNAP'):q.screenshot(path=out/(name+'.png'))
    run('','dashboard')
    for page in [13,8,9,10,11,14,15,16,7,17,1,2,3,4,5,6,12]:
        print('Page',page,flush=True)
        run(f'go({page})','view'+str(page) if page in [13,8,9,10,7] else '')
        for j in range(1,q.locator('#tabs button').count()):
            run(f'switchTab({j})')
        if page==13:
            assert q.evaluate("$('errorMap').data[0].z.length===3")
            run("$('errorMap').emit('plotly_click',{points:[{x:'63',y:'NTM P/E',z:1}]})")
            assert q.evaluate("val('btT')==='PE' && val('btH')==='63'")
            run('switchTab(0)')
            assert q.evaluate("Math.abs($('navs').data[0].y.at(-1)-D.simulations.find(v=>v.Factor==='GrowthPulse_Balanced'&&v.CostBps===5&&v.Benchmark==='Total').EndWealth)<1e-6")
    run('go(8);switchTab(0)')
    assert q.evaluate("$('lines').data.length") == 5,q.evaluate("ar($('lines').data,'name')")
    q.click('#pick_signals .pickTop')
    q.fill('#pick_signals input[type=search]','LaborPulse_Balanced')
    q.locator('#pick_signals input[value=LaborPulse_Balanced]').check()
    run("closePickers();toggleOne('horizons','63');toggleOne('targets','Total')")
    assert q.evaluate("$('lines').data.length") == 11
    run("$('from').value='2012-01-01';$('alignment').value='Realization';render()")
    assert q.evaluate("day(idx.get($('lines').data[0].x[0]))>='2012-01-01'")
    with q.expect_download() as f:q.evaluate('exportPairs()')
    data=f.value.path().read_text(encoding='utf-8-sig')
    assert 'LaborPulse_Balanced' in data and 'SPX total return' in data
    with q.expect_download() as js:q.evaluate('exportView()')
    q.get_by_text('Reset view',exact=True).click()
    assert q.evaluate("sel('signals').length")==2
    q.locator('#workspaceFile').set_input_files(str(js.value.path()))
    q.wait_for_function("sel('signals').length===3")
    assert q.evaluate("val('alignment')==='Realization' && sel('targets').length===4")
    run("go(7);toggleOne('signals','CPIAUCSL__Growth12');toggleOne('indicators','UNRATE')")
    assert q.evaluate("$('lines').data.length===7")
    run("go(17);toggleOne('versions','2025');toggleOne('alternatives','Diffusion')")
    assert q.evaluate("$('lines').data.length===10")
    run("go(9);toggleOne('sh','63');switchTab(1)")
    assert q.locator('#sheat1').count()
    run("$('sheat0').emit('plotly_click',{points:[{x:'3',y:'Energy'}]})")
    assert 'Energy' in q.locator('#episodes').inner_text()
    run("go(10);$('distance').value='Trajectory';render()")
    run("go(13);switchTab(1);$('cost').value='25';render()")
    run("go(16);$('asof').value='2025-01-03';render()")
    run("go(8);switchTab(0);pickers.signals.values=Object.keys(F).slice(0,30);render()")
    assert 'signals 1 of 3' in q.locator('#report').inner_text()
    q.get_by_text('Next signals',exact=True).click()
    assert 'signals 2 of 3' in q.locator('#report').inner_text()
    run("go(11);switchTab(1)")
    assert q.locator('#changeF').count()
    if q.evaluate("D.weekly.length"):
        run("$('eqSource').value='Phase IV archive';render()")
        assert q.locator('#changeF').count()
    assert not urls and not errors,(urls,errors[:2])
    print('Offline views',len(counts),'chart instances',sum(counts),flush=True)
    browser.close()
