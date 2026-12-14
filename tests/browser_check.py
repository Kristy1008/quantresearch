"""Optional smoke test against a real browser, using offline mode."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
root=Path(__file__).resolve().parents[1]
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL','chrome'),headless=True)
    page=browser.new_page(viewport=dict(width=1440,height=940),offline=True)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'output/research_report_en.html').as_uri(),timeout=90000)
    print('Summary',page.locator('h1').all_text_contents(),errors)
    page.screenshot(path=str(root/'output/overview.png'))
    for i in range(10):
        page.evaluate('i=>go(i)',i)
        page.wait_for_timeout(80)
        print(i,page.locator('h1').all_text_contents(),page.locator('.js-plotly-plot').count(),errors,flush=True)
        if i==1:
            page.select_option('#kind','MA4')
            page.select_option('#cat','Inflation')
            page.select_option('#series','CPIAUCSL')
            page.select_option('#kind','Growth12')
        elif i==2:
            page.select_option('#h','21')
            page.select_option('#part','Both')
        elif i==3:
            page.fill('#q','claims')
            page.select_option('#b','Labor')
        elif i==4:
            page.select_option('#year','2024')
            page.select_option('#measure','MaxNews')
        elif i==5:
            page.select_option('#g','Labor')
            page.select_option('#view','Impulse')
        elif i==6:
            page.select_option('#sample','Validation')
            page.select_option('#target','Total')
        elif i==7:
            page.select_option('#case','Fixed history')
            page.select_option('#g','Labor')
            page.select_option('#component','0')
        elif i==8: page.select_option('#fac','PC1_Global')
        elif i==9: page.select_option('#doc','LITERATURE')
    assert not errors,errors
    browser.close()
