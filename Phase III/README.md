# Phase III | US Equity Strategy
Open output/phase3_equity_research_en.html or output/phase3_equity_research_zh.html in a modern browser. Both are offline applications containing the same observations, models and controls. Use output/phase3_equity_research.xlsx to inspect the stored results. The reports contain restricted data and research.

Start in Earnings and open Inputs & selection. Choose a forecast horizon, model and fit year. Compare each input, coefficient and contribution with the final prediction. In Factor lab choose a matching economic block and year. In Sectors click any heatmap cell, then inspect the distribution, constituent episodes and drift test.

## Commands
Use the Python 3.12 setup and requirements from the parent project. Keep this folder beside Phase II. Commands below run from Phase III.

~~~powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
& $python inventory.py
& $python pull_data.py
& $python run_research.py
& $python run_research.py --report-only
& $python -m pytest -q tests/test_research.py
& $python tests/browser_check.py
~~~

The inventory and the default pull command are local audits. The research and report commands have no data session. The full run takes roughly one minute on the original machine. Tests/offline.py runs the same build with networking and Bloomberg imports blocked. The browser check uses Playwright with Chrome in offline mode. The Excel file must be closed for replacement.

Only an explicit command such as python pull_data.py --incremental can open a Bloomberg session. Its default through date is config.yaml. All 30 configured bundles are covered at this snapshot, so no session is opened. A later --through YYYY-MM-DD plans missing tails only. The acquisition script stages market and earnings rows in data/increments, with metadata and overrides. It does not rewrite the frozen economic panel. Keep the parent processed SPX calendar, annual transformations and Phase II as-of inputs synchronized before changing the study cutoff. A staged tail alone is insufficient to extend forecasts.

Existing histories, interior missing prints, uncertain vintages and unavailable historical bases are never replaced automatically. Empty responses are reported. A missing history or a tail longer than 31 calendar days is marked for review and skipped. No full-refresh mode is provided. Obtain permission for any bulk download. Do not run old Phase I or II historical collectors to change a model or report.

## Data and options
* output/files.csv lists prior inputs, caches, Excel sheet names, reports, file sizes and SHA-256 hashes. output/inventory.csv records field coverage, origins, overrides, timestamps or source retrieval dates, limitations and paths. output/requests.csv is the tail plan. A covered request range can contain holidays, nonpositive EPS or unavailable field values. It does not guarantee a print each day.
* input/candidates.csv controls the target-aware pool. Separate feature names by spaces. Keep non-overlapping groups and verify feature IDs in output/universe.csv. The intended WALCL 13-week growth variant was absent, and was excluded. Fixed economic priors are in equity.py. config.yaml holds the dated study design. Preserve DESIGN.md. A change of specification needs a new dated record and a review of study-specific commentary.
* Phase I output provides 1,022 as-of native features, feature definitions, annual selection ledgers, weights and PCA diagnostics. Phase II output/signals.parquet and the event ledger provide macro states and dated news. The Phase II raw price, OAS, yield and blended EPS caches supply the equity inputs. Absent sector estimates are left blank. A cached Phase II level is allowed if its underlying snapshot is missing. Never replace historical observations with current values.
* output/equity_inputs.parquet and factor_maps.csv expose the features and frozen mappings. output/forecasts.parquet contains weekly forecasts and separate realization dates, including pending rows. weights.csv, screening.csv, ablated.parquet, metrics.csv, comparisons.csv, parts.csv, net_check.csv and carry.csv explain the forecast construction. Missing actuals are never scored.
* output/regimes.parquet stores one assignment per period and method. sector_windows.parquet stores the actual comparison dates, run identifiers, relative log returns R, beta-adjusted returns B, relative log EPS E and relative log multiples V. sector_stats.csv, transition_path.parquet, sector_coverage.csv and rotation.csv support the sector explorer. All records contain the period or model identifiers required to reconcile them.
* Filters act on stored research. Chart downloads are local. The factor-vintage control is descriptive when a fixed historical map is applied outside its own year. Forecast and market comparisons never use those retrospective fits.

Read DECISIONS.md for findings and remaining limitations. The machine-readable results are suitable for independent replication. Keep private code, data and outputs within approved storage. No publication or push step is included.
