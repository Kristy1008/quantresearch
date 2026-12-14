# Evidence that shaped the design
Sources reviewed 12 December 2026. Links are optional for offline use.

## Why reduce the panel?
[Stock and Watson, Diffusion Indexes](https://www.nber.org/papers/w6702) motivate checking whether common variation compresses a large panel into a few summaries. Their forecasting application gives no presumption of equity alpha. Compare PCs against interpretable group averages using the same predictors and ridge penalty.

[Boivin and Ng, Are More Data Always Better for Factor Analysis?](https://www.nber.org/papers/w9829) show why correlated idiosyncratic variation can spoil a larger panel. Give each indicator one state vote, scale global groups, compare screening with the unscreened default and require overlapping timing before dropping a close economic substitute.

[Bai and Ng, Determining the Number of Factors in Approximate Factor Models](https://doi.org/10.1111/1468-0262.00273) distinguish a factor-number problem from merely ranking variance. Their asymptotic setting is challenging here with only 120 monthly snapshots and occasionally very small groups. The implementation uses shifted-series nulls, next-year reconstruction and rolling stability instead of treating any information criterion as definitive.

[Bai and Ng, Forecasting Economic Time Series Using Targeted Predictors](https://www.columbia.edu/~jb3064/papers/2008_Forecasting_economic_time_series_using_targeted_predictors.pdf) motivate separating predictors useful for an outcome from those that load on common covariance. The core is outcome-blind. Add-one regressions test relevance separately and avoid selecting winners on the held-out period.

## Why distinguish state, impulse and arrival?
[McCracken and Ng, FRED-MD](https://doi.org/10.1080/07350015.2015.1086655) provide a precedent for encoding transformation choices in metadata. Use growth for positive trending stocks and price indexes, differences for rates and survey balances, and smoothing for noisy flows. Native changes in already reported inflation avoid a second growth transformation.

[Chicago Fed, CFNAI methodology](https://www.chicagofed.org/research/data/cfnai/about) motivates broad activity summaries and smoothing. Shared inputs would make CFNAI a partly circular target. Use a separately archived first GDP outcome, while acknowledging that GDP's ingredients still overlap the economy measured by the panel.

[New York Fed, Weekly Economic Index](https://www.newyorkfed.org/research/policy/weekly-economic-index) illustrates the role of higher-frequency labor and production data and directs users to the current Dallas Fed publisher. Separate native frequency from release-day density. One daily policy rate is a poor proxy for the breadth of daily real activity.

[Giannone, Reichlin and Small, Nowcasting GDP and Inflation](https://www.federalreserve.gov/econres/feds/nowcasting-gdp-and-inflation-the-real-time-informational-content-of-macroeconomic-data-releases.htm) motivate measuring contributions when news actually arrives. Compare daily and frozen month-end inputs. Our bridge measures changes in the signal, not innovations relative to a forecaster's information set.

## What would count as evidence?
[Goyal and Welch, A Comprehensive Look at the Empirical Performance of Equity Premium Prediction](https://users.nber.org/~confer/2005/apf05/goyal.pdf) motivate a recursively estimated historical mean. Their subject is the premium. Here the primary outcome is a price return. Adding a total-return index tests dividend sensitivity but does not subtract a risk-free rate.

[Warsh, FOMC press conference, 28 October 2026, pp. 1–2](https://www.federalreserve.gov/mediacenter/files/FOMCpresconf20261028.pdf) explicitly referred to the “four-week moving average of unemployment insurance claims”. This documents a measure he used, without establishing an optimal horizon or a preference for four months. His [14 July testimony](https://www.federalreserve.gov/newsevents/testimony/warsh20260714a.htm) also considered layoffs, vacancies and nominal wages. We compare claims smoothing, worker normalization and deterioration while keeping wages and vacancies separate.

## Vintage evidence
[ALFRED's download guide](https://alfred.stlouisfed.org/help/downloaddata) describes real-time intervals. Use their starts as observed archive availability, which can differ from an agency announcement. Archive histories include gaps and bulk initial loads. [BLS payrolls](https://www.bls.gov/news.release/archives/empsit_12062024.htm) and [BLS CPI](https://www.bls.gov/news.release/archives/cpi_12112024.htm) anchor the Bloomberg probe for November 2024. The CPI ticker is NSA annual inflation, and the catalog CPI level is seasonally adjusted. Compare release dates only.

The Department of Labor archives for [23 March 2017](https://www.dol.gov/newsroom/releases/eta?page=58) and [22 March 2018](https://www.dol.gov/newsroom/releases/eta?hl=en-US&lang=fil&page=54) corroborate the Bloomberg first estimates for the weeks ending 18 March 2017 and 17 March 2018. Ordered archive pages may change as new releases are added. Raw comparison rows are retained locally.

[US Census Bureau, advance durable goods report](https://www.census.gov/manufacturing/m3/historical_data/pressreleases/adv/2024/nov24adv.pdf) confirms the 23 December 2024 advance print. [Census and HUD construction release](https://www.census.gov/construction/nrc/pdf/newresconst_202411.pdf) confirms permits were already published on 18 December 2024. The respective Bloomberg comparison tickers can instead report the subsequent release stage. [The Federal Reserve G.17 release](https://www.federalreserve.gov/releases/g17/19980814/g17.pdf) confirms publication on 14 August 1998 for July output. Accordingly the archive dates are preserved and stage differences remain visible.
