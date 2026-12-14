from pathlib import Path
import numpy as np,pandas as pd,os
from playwright.sync_api import sync_playwright
out=Path(__file__).resolve().parents[1]/"output"
f=pd.read_parquet(out/"forecasts.parquet")
s=pd.read_csv(out/"sector_stats.csv")
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL','chrome'),headless=True)
    hashes=[]; counts=[]
    for lang in ['zh','en']:
        page=browser.new_page(viewport={'width':1512,'height':978},offline=True)
        errors=[];charts=[];urls=[]
        page.on('pageerror',lambda e:errors.append(e.stack or str(e)))
        page.on('request',lambda req:urls.append(req.url[:130]) if req.url.startswith('http') else None)
        page.goto((out/f'phase4_equity_strategy_{lang}.html').as_uri(),timeout=120000)
        assert not errors,errors
        hashes.append(page.get_attribute('#payload','data-sha'))
        def check():
            assert not errors,errors
            assert page.locator('#report').inner_text().strip()
            assert page.evaluate("Array.from(document.querySelectorAll('.chart')).every(el=>!!el.data)")
            charts.append(page.locator('.chart').count())
            assert not page.evaluate("document.body.scrollWidth>innerWidth+2"),(lang,i,j)
        def select(id,v):
            page.select_option('#'+id,str(v));check()
        def shot(name):
            if 'IV_SHOTS' in os.environ and lang=='zh':
                page.screenshot(path=out/f'{name}.png')
        for i in [8,9,10,4,5,6,7,0,1,2,3]:
            page.evaluate("go("+str(i)+")")
            for j in range(max(1,page.locator('#tabs button').count())):
                print(lang,i,j,flush=True)
                page.evaluate(f'switchTab({j})')
                check()
                if i==0:shot('overview')
                if (i,j) in [(1,4),(2,0),(3,0)]:
                    k=['','PE','EPS','Price'][i]
                    for h in [21,126,63]:
                        select('h',h)
                        q=f[(f.H==h)&(f.Target==k)].dropna(subset=['Actual'])
                        names=page.evaluate("['Actual',val('base'),val('model'),val('alt')]")
                        q=q.dropna(subset=names[:3])
                        for g,lev in [('changes',False),('actuals',True)]:
                            data=page.evaluate(f"$('{g}').data.map(t=>t.y)")
                            for a,n in zip(data,names,strict=True):
                                expected=q[n] if not lev else q.Start*(1+q[n]/100)
                                np.testing.assert_allclose(np.array(a,dtype=float),expected,atol=1e-6)
                    select('clock','Date')
                    if i==2:shot('eps')
                if (i,j) in [(1,5),(2,1),(3,1)]:
                    for key in page.evaluate("Array.from($('model').options).map(e=>e.value)"):
                        select('model',key)
                        a,b=page.evaluate("[sum($('bridge').data[0].y), +$('bridge').data[0].text.at(-1).replaceAll(',','')]")
                        assert abs(a-b)<.006,(key,a,b)
                    select('model','Enhanced')
                    page.eval_on_selector('#as',"(el)=>{el.value='2019-05-14';render()}")
                    check()
                if (i,j)==(1,1):
                    select('auditModel','Overlay')
                    select('window','FiveYear')
                    select('mode','Fitted')
                    select('mode','Replay')
                    select('window','Expanding')
                if (i,j)==(4,0):
                    for v in ['Band','Observable','Confirm','Weekly','CitiPair','Momentum','State']:select('method',v)
                if (i,j)==(5,0):
                    shot('sectors')
                    assert page.evaluate("$('method').value")=='LongState'
                    select('h',504)
                    select('field','Runs')
                    select('method','State')
                    select('h',63);select('field','Relative')
                    row=s.query("Method=='State' and H==63 and Code==1 and Sample=='Entry' and Sector=='Energy'").iloc[0]
                    assert abs(page.evaluate("$('sectorHeat').data[0].z[0][1]")-row.Mean)<1e-7
                    for v in ['Absolute','Wealth','Median','Win','Runs','Beta','Drift','Relative']:select('field',v)
                    for v in ['During','Stay','All','Entry']:select('sample',v)
                    page.evaluate("$('sectorHeat').emit('plotly_click',{points:[{x:regNames('State')[1],y:tr('Energy')}]})")
                    check()
                    assert page.evaluate("$('epis').data[0].y.length")==6
                if (i,j)==(5,2):
                    select('comp','All')
                    assert page.evaluate("$('wealth').data.every(t=>Math.abs(t.y[0]-100)<1e-8)")
                if (i,j)==(5,3):
                    assert page.evaluate("$('study').data.every(t=>Math.abs(t.y[20])<1e-9)")
                if (i,j)==(5,8):
                    select('method','Payroll')
                    select('sector','RealEstate')
                    assert page.evaluate("$('sh').data[0].z[0].length")==7
                if (i,j)==(8,0):
                    for h in (21,63,126,189,252,378,504):
                        select('h',h)
                        assert page.evaluate("$('longChange').data.length")==4
                    select('ht','RealEstate')
                    select('hw','Roll15')
                    select('ht','EPS');select('hw','Expanding')
                    select('h',252);shot('long')
                if (i,j)==(8,2):
                    select('hsample','Matched')
                    assert len(page.evaluate("$('windowZ').data[0].z"))==5
                if (i,j)==(8,4):
                    for win in ['Roll5','Roll15','Fixed','Expanding']:
                        select('hw',win)
                        a,b=page.evaluate("[sum($('bridgeL').data[0].y),+$('bridgeL').data[0].text.at(-1).replaceAll(',','')]")
                        assert abs(a-b)<.006
                if (i,j)==(9,0):
                    shot('mixer')
                    page.fill('#sigSearch','CPI');assert page.evaluate("Array.from($('ka').options).filter(q=>!q.hidden).length")<250
                    page.fill('#sigSearch','')
                    select('kb','—')
                    result=page.evaluate("scores($('manual').data[0].y.map((v,i)=>({Actual:v,Base:$('manual').data[1].y[i],Manual:$('manual').data[2].y[i]})),'Manual').Skill")
                    single=pd.read_csv(out/'history_single.csv').query("Target=='EPS' and Feature=='Bloomberg' and H==63 and Sample=='Max'").iloc[0]
                    assert abs(result-single.Skill)<1e-5,(result,single.Skill)
                    select('kc','HOUST__Growth3');select('lag',21);select('h',378)
                    select('ht','Energy');select('hw','Fixed')
                if (i,j)==(9,1):
                    select('ht','EPS');select('hw','Expanding');select('h',63)
                    shot('audit')
                if (i,j)==(9,2):
                    select('group','News')
                    page.evaluate("$('fmap').emit('plotly_click',{points:[{x:mo(252),y:'Citi'}]})")
                    check()
                    assert page.evaluate("val('ka')==='Citi'&&H()===252&&$('manual').data[0].y.length>200")
                if (i,j)==(10,0):
                    shot('coverage')
                    select('layerKey','Feature')
                    select('blockKey','Labor')
                if (i,j)==(6,1):
                    for k in ['PC1','Impulse','EW']:select('agg',k)
                if (i,j)==(6,2):
                    select('target','Tech')
                    select('h',126)
                    select('category','Labor')
                if (i,j)==(6,4):
                    select('target','Energy');select('single','S_Credit')
                    assert len(page.evaluate("$('oneF').data[0].y"))>75
                    select('target','PE')
                    select('single','I_Housing')
            assert not errors,errors
        counts.append(charts)
        assert not urls,urls
        page.close()
    assert hashes[0]==hashes[1] and counts[0]==counts[1]
    print(len(charts),'views,',sum(charts),'charts per language, payload',hashes[0])
    browser.close()
