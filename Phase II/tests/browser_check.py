"""Offline browser verification including parity with the Python neighbor search."""
import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL','chrome'),headless=True)
    page=browser.new_page(viewport={'width':1440,'height':960},offline=True)
    page.on('pageerror',lambda exc:errors.append(str(exc)[:300]))
    page.goto((ROOT/'output/phase_ii_en.html').as_uri(),timeout=90000)
    assert not errors,errors
    page.screenshot(path=str(ROOT/'output/summary.png'))
    options={1:[('op','3y percentile'),('one','CitiInflation')],2:[('cat','Labor'),('news','Inflation state')],
        3:[('lens','Release day'),('lens','Forecast skill'),('lens','Forward'),('h','5'),('target','EqBond')],
        4:[('event','Payroll'),('sample','Hot interaction'),('target','Energy'),('ew','Next 21')],
        5:[('alarm','State')],6:[('gap','ImpulseGap')],7:[('econ','Payroll')],8:[('metric','Balanced'),('metric','Covariance')],
        9:[('era','2010-18'),('sec','Tech')],10:[('target','Downside')],11:[('target','EPS_Tech')],
        12:[('target','RV'),('base','VIX only'),('split','Weak / cool')],13:[('target','HY')],14:[('target','RV')]}
    for i in range(17):
        page.evaluate('i=>go(i)',i)
        print(i,page.locator('h1').text_content()[:50],flush=True)
        assert len(page.locator('#body').inner_text())>80,(i,errors)
        if i in [3,8,12]:page.screenshot(path=str(ROOT/f'output/screen{i}.png'))
        def compare():
            expected=page.evaluate("D.current_analogs.filter(r=>r.H===21&&r.Target==='SPX'&&r.Metric===val('metric')).slice(0,5).map(r=>r.Date)")
            actual=page.locator('#body table').first.locator('tbody tr td:first-child').all_text_contents()
            assert actual==expected,(actual,expected)
        if i==8:compare()
        for sel,value in options.get(i,[]):
            page.select_option('#'+sel,value)
            if i==8:compare()
            assert not errors,errors
        if i==8:
            page.fill('#eval','2019-07-07');page.dispatch_event('#eval','change')
            page.locator('.dim').first.uncheck()
            page.select_option('#h','63')
            page.select_option('#target','ActivityMove')
            maturity=page.locator('#body table').first.locator('tbody tr td:nth-child(2)').all_text_contents()
            assert maturity and max(maturity)<='2019-07-05'
    assert not errors,errors
    page.set_viewport_size({'width':390,'height':840})
    page.evaluate('go(0)')
    assert page.evaluate('document.documentElement.scrollWidth<=400')
    browser.close()
    print('Offline browser checks passed')
