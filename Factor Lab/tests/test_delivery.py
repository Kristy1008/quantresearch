from pathlib import Path
import sys,zipfile,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from base import *
def test_calendar_scenario():
    z=frame('delayed_factors')
    initial=frame('economic_factors_daily')[z.columns]
    dateset=initial.index
    support=np.zeros(len(initial),bool)
    for a in read('calendar_conflicts').itertuples():
        if a.HeldSessions:
            support|=(dateset>=a.Effective)&(dateset<=a.BBGCalendarDate)
    np.testing.assert_allclose(initial.loc[~support],z.loc[~support],atol=1e-10,equal_nan=True)
    diff=((initial-z).abs()>1e-9)|(initial.isna()!=z.isna())
    total=read('calendar_sensitivity').set_index('Factor').Changed
    np.testing.assert_equal(total.loc[z.columns].values,diff.sum().values)
    assert total.loc['LaborPulse_Balanced']==0
def test_books_and_parity():
    for name in ('economic_data_inventory','factor_research_summary'):
        with zipfile.ZipFile(OUT/(name+'.xlsx')) as z:assert z.testzip() is None
    import hashlib
    value=hashlib.sha256((OUT/'payload.local').read_bytes()).hexdigest().encode()
    for lang in ['en','zh']:
        q=(OUT/f'econ_factor_research_lab_{lang}.html').read_bytes()
        assert b'data-sha="'+value+b'"' in q
        start=q.index(b'>',q.index(b'id="payload"'))+1
        end=q.index(b'</script>',start)
        assert hashlib.sha256(q[start:end]).hexdigest().encode()==value
