from pathlib import Path
from playwright.sync_api import sync_playwright
import pandas as pd,numpy as np,os
out=Path(__file__).resolve().parents[1]/'output'
d=pd.read_parquet(out/'forecasts.parquet')
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL','chrome'),headless=True)
    keys=[];counts=[]
    for lang in ['en','zh']:
        err=[];charts=[]
        page=browser.new_page(viewport=dict(width=1470,height=970),offline=True)
        page.on('pageerror',lambda e:err.append(str(e)[:320]))
        page.set_default_timeout(8000)
        page.goto((out/f'phase3_equity_research_{lang}.html').as_uri(),timeout=120000)
        assert not err,err
        keys.append(page.get_attribute('#payload','data-sha'))
        def check():
            assert not err,err
            assert page.locator('#report').inner_text().strip()
            assert page.evaluate("Array.from(document.querySelectorAll('.chart')).every(el=>!!el.data)"),err
            charts.append(page.locator('.chart').count())
        def select(k,v):
            page.select_option('#'+k,str(v));check()
        def shot(name):
            page.screenshot(path=str(out/f'{name}_{lang}.png'))
        check();shot('summary')
        for i,n in enumerate([1,4,4,4,1,5,4,1]):
            page.evaluate('i=>go(i)',i);check()
            print(lang,i,page.locator('h1').inner_text()[:35],flush=True)
            if i in [1,4,5]:shot('page'+str(i))
            if 1<=i<=3:
                t=['EPS','PE','Price'][i-1];r=d[(d.Target==t)&(d.H==63)&d.End.notna()]
                for j,name in enumerate(['Actual','Components' if i==3 else 'Extended','Extended' if i==3 else 'Base']):
                    a=page.evaluate("i=>$('forecast').data[i].y",2+j)
                    assert np.allclose(a,r[name],atol=1e-7),name
                select('clock','end')
                assert page.evaluate("$('forecast').data[2].x[0]")==str(r.End.min().date())
                select('h',126);select('h',21);select('h',63)
                with page.expect_download() as download:page.locator('button.csv').first.click()
                assert download.value.suggested_filename.endswith('.csv')
            for j in range(1,n):
                page.evaluate('j=>switchTab(j)',j);check()
                if i==1 and j==1:
                    shot('input');select('model','HistoryCarry');select('yr',2019);select('model','Extended')
                if i==5 and j==2:select('method','Momentum');select('sec','Tech');select('code',0)
                if i==6 and j==1:select('agg','PC1');select('yr',2023);shot('factors')
            if i==4:select('method','Delta3')
            if i==5:
                page.evaluate('switchTab(0)')
                select('win','During');select('ret','B');select('stat','RunWin');select('exclude','no')
                page.evaluate("$('sectHeat').emit('plotly_click',{points:[{pointNumber:[3,1]}]})")
                assert page.input_value('#sec')=='Discretionary'
            if i==6:
                page.evaluate('switchTab(0)')
                select('category','Labor');select('id','PAYEMS');select('feat','PAYEMS__Jobs3')
                assert page.locator('#shocks').count()==1
                select('category','Inflation');select('agg','Impulse')
            check()
        page.set_viewport_size({'width':390,'height':840});page.evaluate('go(0)')
        assert page.evaluate('document.documentElement.scrollWidth<=400')
        counts.append(charts)
        page.close()
    assert keys[0]==keys[1] and counts[0]==counts[1]
    print('Passed',len(counts[0]),'visual checks/language, hash',keys[0][:12])
    browser.close()
