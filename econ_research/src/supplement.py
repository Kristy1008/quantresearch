"""Matched crisis sensitivity and transparent input coverage. Never used for model selection."""
from base import *
from evaluation import relationships
def main():
    f=frame('economic_factors_daily')
    m=dates(f.index);w=frame('factor_weights_history')
    q=read('feature_selection_results')
    q['Fits']=q.Feature.map(w.groupby('Feature').Vintage.nunique()).fillna(0).astype(int)
    q['FirstFit']=q.Feature.map(w.groupby('Feature').Vintage.min())
    q['LastFit']=q.Feature.map(w.groupby('Feature').Vintage.max())
    q['AppliedTo']=q.Feature.map(w.groupby('Feature').ID.agg(lambda s:' '.join(s.unique())))
    write(q,'feature_selection_results')
    # GDP dates serve only as reference-period evaluations. The label is published later.
    ix=dates(f.index,'Q');g=p1('gdp');g.index=g.index.to_period('Q')
    reference=g.reindex(ix.to_period('Q')).set_axis(ix)
    reference.index.name='Date'
    write(reference.dropna().reset_index(),'gdp_reference')
    mask=~ix.year.isin([2008,2009,2020,2021])
    z=frame('factor_comparison_results')
    z['GDP_ex_crises']=z.Factor.map(f.loc[ix[mask]].corrwith(reference.loc[ix[mask],'GDP']))
    z['GDP_ex_N']=z.Factor.map(f.loc[ix[mask]].where(reference.loc[ix[mask],'GDP'].notna(),axis=0).count())
    save(z,'factor_comparison_results')
    comparison=[]
    for tag,ids in {'Labor':['LaborStrength','LaborPulse'],'Inflation':['Prices','InflationPulse'],'News':['BroadNews','LaborNews','PriceNews']}.items():
        for concept in ids:
            # Compare each construction to its peers on exactly the same origins.
            group=[s+'_'+k for s in ids for k in C['methods']]
            cols=[concept+'_'+k for k in C['methods']]
            if not set(group)<=set(f):continue
            x=f.loc[m,group].dropna()[cols]
            for t in ['Price','EPS','PE']:
                y=target(t,126)
                for sample in ['Matched','ExcludeCrises','Since2010']:
                    ix=x.index
                    if sample=='ExcludeCrises':
                        shock=f.index.year.isin([2008,2009,2020,2021])
                        # Remove any outcome window touching a shock year, including its origin.
                        bad=pd.Series(shock,index=f.index)[::-1].rolling(127,min_periods=1).max()[::-1]
                        ix=ix[bad.loc[ix]==0]
                    if sample=='Since2010':ix=ix[ix.year>=2010]
                    ix=ix[y.loc[ix].notna()]
                    d=relationships(x.loc[ix].values,y.loc[ix].values[:,None],f.index.get_indexer(ix),126,ix.year)
                    comparison.append(pd.DataFrame(dict(Topic=tag,Sample=sample,Factor=cols,Target=t,H=126,First=ix.min(),Last=ix.max(),**d)))
    write(pd.concat(comparison),'matched_checks')
    totals=p1('events');d=totals[totals.Kind=='First'].groupby(['Series','DateBasis'],as_index=False).size()
    write(d,'date_basis')
if __name__=='__main__':main()
