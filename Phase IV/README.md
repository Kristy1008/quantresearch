# US equity strategy | Phase IV

Open [中文交互研究](output/phase4_equity_strategy_zh.html) or [English research](output/phase4_equity_strategy_en.html) in Chrome or Edge. The files embed Plotly, controls and the same analytical payload. The [workbook](output/phase4_equity_strategy.xlsx) allows manual review. Use local storage with the appropriate data entitlement. These files contain licensed observations and private research.

## Long-history enhancement

History & horizons, Factor mixer and Coverage add an independent monthly study. The earlier common windows began in 2010 or 2016 to support broader models. The archive supports SPX from 2 January 1990 and forward EPS and P/E from 2 January 1997. Use the coverage page for each series and the first usable forecast origin. Longer macro-only histories and late survey or sector starts are retained. Horizon controls cover 21, 63, 126, 189, 252, 378 and 504 sessions. Compare five fitting windows on maximum or common samples. Earlier weekly applications remain available. See [the design](HISTORY_DESIGN.md). Run `python tests/offline.py --history-only` to rebuild the extension and both reports, or `python run_research.py --report-only` after an interface change. Run the research and history tests and tests/browser_check.py. The main factor construction research now lives in the [Economic Factor Research Lab](../Factor%20Lab/README.md).

## Suggested reading
1. Start on Overview. The first multiple is actual. The second is the same-date estimate from the six-variable analogue. The EPS forecast is conditional on the earnings benchmark. It is still awaiting realization.
2. In Implied P/E, use Figure 23 to audit the supplied benchmark. Switch between the full-sample fit and prior-year estimates. Inspect one date under Contributions. The Residuals tab tests whether a correction merely absorbed past bias.
3. EPS outlook and Price bridge plot the observed future level and ordinary percentage changes. Select any historical date in Drivers. The dashboard snaps to the last eligible close on or before it. The origin, realization and annual training cutoff serve different purposes. Read the % change and error views together.
4. Regimes identifies the effective observation, thresholds, raw pair, final label and the alternative calendar classification. Click a cell in Sectors to open the underlying episodes. Returns omit dividends. The transition study rebases relative wealth to zero change on the identified close.
5. Factor lab connects first-observation ledgers to transformations, annual weights and observed outcomes. Single-signal forecasts test a separate 63-session correction to historical errors. The Appendix lists first-date sources, provider disagreements and the delayed-calendar sensitivity.

Date filters generally apply to forecast origins. Pending forecasts remain unscored. The latest-origin boxes, formal loss tests, estimation diagnostics, printed historical conclusions and full-history confidence intervals are fixed. Descriptive correlations and fixed-vintage reconstructions do not measure forecasting accuracy. Sector chart cells are recomputed on the selected observations. Chart menus support pan, zoom and image export. CSV controls save local data.

## Rebuild from the project cache
Keep Phase IV beside Phase II and Phase III. The Python 3.12 environment used for the project includes pandas, pyarrow, NumPy, SciPy, statsmodels, PyYAML, requests, xlsxwriter, Plotly, pytest and Playwright. Browser checks use installed Chrome in headless mode. Run from Phase IV.

~~~powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$env:PYTHONUTF8 = "1"
& $python pull_data.py --plan
& $python run_research.py
& $python run_research.py --report-only
& $python tests/offline.py
& $python -m pytest -q tests/test_research.py
& $python tests/browser_check.py
~~~

The full run and tests/offline.py both rebuild all analytical outputs. The latter prohibits outbound sockets, DNS lookups and Bloomberg API imports. Report-only regenerates the HTML and workbook from stored results. Use report4.py --html-only for interface edits. The frozen historical archive ends on 11 December 2026. The calendar guard requires aligned prior archives before moving the study date. Reruns replace Phase IV research products. Save a dated copy before extending the vintage.

## Data management
The offline plan hashes prior data, inputs, output trees and legacy files, cross-checks the earlier manifest and inventories available fields with units and limitations. The earlier request plan covers all 30 requested bundles. No Phase IV code calls Bloomberg. Missing proprietary inputs are listed without automatic requests. Prior unsupported overrides are left alone. The existing Phase III collector remains separate for explicitly authorized market-data additions.

The only new series is the [Federal Reserve one-year Treasury rate](https://fred.stlouisfed.org/series/DGS1). The following optional command appends an uncovered public tail to a new Parquet segment and records its request parameters and timestamp. It does nothing when the previous close is covered. A failed range is recorded. Existing data are never overwritten. Do not treat this modern history as an original real-time vintage.

~~~powershell
& $python pull_data.py --incremental
~~~

## File guide

| File under output | Contents |
|---|---|
| inventory.csv, plan.csv, original_files.csv | Field metadata, missing data and earlier file hashes |
| release_ledger.parquet, release_conflicts.csv | Reference period, archive date, confirmed or matched date where available, Bloomberg date, first eligible close |
| calendar_tests.csv, calendar_paths.parquet, calendar_labels.csv | Later-calendar replay and changed labels |
| panel.parquet, level_estimates.parquet, level_weights.csv | Daily data, weekly level estimates and native-unit OLS coefficients |
| diagnostics.csv, level_omission.csv, controls.csv | Level diagnostics, refits and bias comparisons |
| forecasts.parquet, forecast_records.parquet | Wide weekly paths and one record per forecast with model, horizon, vintage, predicted and actual values |
| forecast_weights.csv, screening.csv, omission.csv, metrics.csv, comparisons.csv | Coefficients, transformations, selection decisions and loss tests |
| independent_paths.parquet, independent_weights.csv, independent.csv | Exploratory single-signal paths and estimates |
| regimes.parquet, regime_stats.csv, agreement.csv | As-of growth and inflation, thresholds, classifications and episodes |
| sector_records.parquet, sector_windows.parquet, sector_stats.csv | Long and wide outcomes plus aggregated episode results |
| sector_predictions.parquet, sector_prediction_scores.csv, rotation.csv | Shrunk monthly predictions and the joint entry test |

See [research conclusions](DECISIONS.md), the [initial specification](DESIGN.md) and [additional checks](SUPPLEMENT.md). Phase I through III remain independent archives. Nothing in this release is a live investment instruction.
