import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
import zipfile,re
def test_sources_and_locked_design():
    assert digest(ROOT/'DESIGN.md')=='573adbac8a907c4b395f6799570b85eab64ad62322440a0a964d472f4408c5fa'
    assert digest(P2/'HYPOTHESES.md')=='cb979810f7a2092a5c1c5be4d04356cadebf5dc6bf0d837cfd943730220b4c1b'
    assert digest(P1/'output/research_report_en.html')=='dcd5c81629b3c94bef95517c2444f581fa802ca9e892eb55db37090e7217aa6c'
    for r in get('files').itertuples():assert digest(P1/r.Path)==r.SHA256,r.Path
    assert get('requests').Status.eq('Covered').all()
def test_clocks_and_targets():
    d=read('forecasts')
    m=read('equity_inputs')
    assert not d.duplicated(['Date','H','Target']).any()
    for (k,h),a in d.groupby(['Target','H']):
        r=a.dropna(subset=['End']);actual=np.log(m.loc[r.End,k].values/m.loc[r.Date,k].values)*100
        assert np.allclose(actual,r.Actual)
        assert (m.index.get_indexer(r.End)-m.index.get_indexer(r.Date)==h).all()
        assert pd.isna(a.iloc[-1].Actual) and a.iloc[-1].Date==END
    w=get('weights')
    assert (pd.to_datetime(w.Last).dt.year<w.Year).all()
    assert (get('screening').query('Reason=="Retained"').groupby(['Year','H','Target']).size()<=4).all()
    ev=p2('event_ledger').dropna(subset=['Z'])
    assert ev.Matched.all() and not ev.CalendarConflict.any()
    assert (ev.Effective.isna()|(ev.Effective>ev.Release)).all()
def test_forecast_reconstruction():
    d=read('forecasts');m=read('equity_inputs')
    weights=get('weights')
    for (t,h,year),a in weights.groupby(['Target','H','Year']):
        r=d[(d.Target==t)&(d.H==h)&(d.Date.dt.year==year)]
        for name,g in a.groupby('Model'):
            offset=g[g.Feature=='Intercept'].Beta.item()
            b=g[g.Feature!='Intercept']
            z=(m.loc[r.Date,b.Feature].values-b.Center.values)/b.Scale.values
            pred=np.nan_to_num(z)@b.Beta.values+offset
            assert np.allclose(r[name].values,pred,atol=1e-6),(t,h,year,name)
    for h,a in d.groupby('H'):
        r=a[a.Target=='Price']
        assert np.allclose(r.Twin,r.Shared)
        assert np.allclose(r.Components,a[a.Target=='EPS'].Extended.values+a[a.Target=='PE'].Extended.values)
def test_scores():
    d=read('forecasts').dropna(subset=['Actual'])
    for a in get('metrics').itertuples():
        r=d[(d.Target==a.Target)&(d.H==a.H)]
        assert np.isclose(a.RMSE,((r.Actual-r[a.Model])**2).mean()**.5)
        assert np.isclose(a.Direction,(np.sign(r.Actual)==np.sign(r[a.Model])).mean())
    assert get('comparisons').Primary.sum()==3
def test_sector_reconciliation():
    from sectors import choose
    d=read('sector_windows');s=get('sector_stats')
    for k in sectors():
        a=d[['R_'+k,'E_'+k,'V_'+k]].dropna()
        assert np.allclose(a.iloc[:,0],a.iloc[:,1]+a.iloc[:,2])
    for (m,h,w,tag),g in s.groupby(['Method','H','Window','Return']):
        r=choose(d[(d.Method==m)&(d.H==h)&(d.Window==('Next' if w in ['Stay','Entry'] else w))],w)
        cols=[tag+'_'+k for k in sectors()]
        for c,b in g.groupby('Code'):
            z=r[r.Code==c].dropna(subset=cols)
            x=z[cols].values;u=z.groupby('Episode')[cols].mean().values
            assert (b.N==len(x)).all() and (b.Episodes==len(u)).all()
            assert np.allclose(x.mean(0),b.Mean)
            assert np.allclose(np.median(x,0),b.Median)
            assert np.allclose((x>0).mean(0),b.Win)
            assert np.allclose((u>0).mean(0),b.RunWin)
            assert np.allclose(u.mean(0),b.RunMean)
    reg=read('regimes')
    for _,g in reg.groupby('Method'):
        assert (g.Code.ne(g.Code.shift())==g.Entry).all()
def test_publications():
    payloads=[]
    for lang in ['en','zh']:
        page=(OUT/f'phase3_equity_research_{lang}.html').read_text(encoding='utf8')
        key,body=re.search(r'data-sha="([0-9a-f]+)">(.*?)</script>',page,re.S).groups()
        assert hashlib.sha256(body.encode()).hexdigest()==key
        payloads.append(key)
    assert payloads[0]==payloads[1]
    with zipfile.ZipFile(OUT/'phase3_equity_research.xlsx') as z:assert z.testzip() is None
