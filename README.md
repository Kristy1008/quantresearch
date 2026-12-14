# Econ Research 1.0

Use [econ_research](econ_research/README.md) for the maintained US economic factor library and equity strategy dashboard. Install CPython 3.12 and the approved Bloomberg Desktop API on an entitled workstation. Run these commands from the repository root.

```powershell
python -m pip install -r econ_research/requirements.txt
python pull_data.py
python main.py
```

Open **econ_research/output/econ_research.html** locally. The **Backtests** page includes net performance, drawdowns, positions, transaction costs and out-of-sample forecasts. Other views cover the economic database, feature selection, factor construction, equity comparisons, regimes, sectors, analogs, earnings and valuation.

The source checkout excludes all data and generated reports. An approved existing snapshot can be imported with ECON_DATA_HOME. On an empty workstation the initial collector asks for authorization before downloading the historical universe. For scope, entitlements, troubleshooting and offline use see the [setup guide](econ_research/README.md). Use `python pull_data.py --plan` to inspect the request plan without acquiring data.

## Earlier studies

The archived documentation below uses the original workflow. Use `python pull_data.py --legacy` for the previous root collector. The older studies remain separately reproducible.

## Previous research · Economic Factor Research Lab

Open the standalone [中文因子实验室](Factor%20Lab/output/econ_factor_research_lab_zh.html) or [English lab](Factor%20Lab/output/econ_factor_research_lab_en.html). Start with the [user guide](Factor%20Lab/README.md) and [selection and timing notes](Factor%20Lab/METHODS.md). The [inventory](Factor%20Lab/output/economic_data_inventory.xlsx) covers sources and timing. The [review workbook](Factor%20Lab/output/factor_research_summary.xlsx) covers feature screening, factor definitions, annual weights and equity evidence. All 1,765 features and 234 factor versions remain available. The offline lab reads the prior cached outputs without refreshing the terminal. Keep analytical files local and licensed.

## Downstream application · Phase IV equity strategy

The historical extension adds the longest available samples, seven forward horizons, five estimation windows, sector replays, a three-input mixer and a coverage audit. Earlier weekly results remain separate.

Open [中文交互研究](Phase%20IV/output/phase4_equity_strategy_zh.html), [English research](Phase%20IV/output/phase4_equity_strategy_en.html) or the [Excel review book](Phase%20IV/output/phase4_equity_strategy.xlsx) locally. This edition covers implied P/E, EPS, price decomposition, macro regimes, sector attribution and historical release dates through 11 December 2026. Figure 23 is the supplied benchmark. The reconstructed model is an independent analogue. See the [workflow](Phase%20IV/README.md) and [findings](Phase%20IV/DECISIONS.md). Keep all archives and reports in authorized storage.

## Original macro release monitor

Open output/research_report_en.html directly in Chrome or Edge. The page works offline, with all charts and data embedded. The briefing includes a Chinese summary. Read output/STRATEGY_NOTE.md for the initial management discussion. See METHODOLOGY.md for formulas and timing, LITERATURE.md for sources and KNOWLEDGE.md for the run log.

## First setup
Use 64-bit Python 3.12 and an authorized Bloomberg Desktop session on the same Windows desktop. From this folder in PowerShell, use your usual working Python. See the [official Bloomberg library](https://professional.bloomberg.com/support/api-library/) for the Desktop package. The verified local interpreter can be invoked without relying on the WindowsApps alias.

```powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
& $python -m pip install -r requirements.txt
& $python -m pip install --index-url https://blpapi.bloomberg.com/repository/releases/python/simple blpapi
& $python pull_data.py
& $python run_research.py
```

On this PC all required packages and caches are already present. A complete offline rebuild needs only the final command. On another environment where python is on PATH, the equivalent commands are

```
python pull_data.py
python run_research.py
python -m pytest -q
```

The first command resolves missing cache files only. With the current data, it skips the Desktop connection. The second command reads the workbook, reconstructs the point-in-time panel, repeats all forecasts, and writes the outputs. Close the inspection workbooks before overwriting them.

## Updating
1. Set as_of in config.yaml to the latest completed trading session. Leave the historical start fixed unless you also refresh all sources. The shipped cutoff makes the original study reproducible.
2. Run python pull_data.py --refresh all for a full refresh, or use --refresh bloomberg or --refresh alfred. Use --probe for the small Desktop validation alone when caches are complete. The ALFRED refresh can take time. It downloads all selected vintages in chunks and swaps a manifest after the series completes. Rerunning without refresh resumes missing series. Review any errors and the Through column for stale caches.
3. Run python run_research.py. A newly scheduled exchange holiday requires updating src/sessions.py if the SPX calendar guard fails. Keep source history and results together for each locked vintage. Refreshing can change past data as providers update their archives.
4. To rebuild the HTML from the last calculated tables without estimating anything, use python run_research.py --report-only --html-only. The full reporting stage alone uses --report-only. Rebuild the model after changing any data, dates or configuration.

## Universe
Edit the Universe sheet in input/macro_universe.xlsx and save it. Duplicate a similar row, give it a unique alphanumeric Series, choose Enabled = 1, Core = 1, Block, Direction = 1 or −1, Frequency D/W/M/Q and MaxAgeDays. Select Transform from growth, growth_yoy (seasonal), payroll, claims or level. Use level for already reported growth, rates and surveys. Type, Unit, Seasonal, Name, Meaning and Interpretation document the economics. Allowed defaults to auto, or takes comma-separated native Kind names from the feature dictionary. Raw remains available for inspection. Use Enabled = 0 to remove a series. A new Block is discovered automatically. Use a simple short sheet-safe name. Keep the ID COVEMP if using the covered-employment claims diagnostic.

DateCheckTicker is an optional paired calendar check with possible differences in release stage. BBTestTransform and BBTestUnit opt a reviewed row into the independent Bloomberg first-print experiment. Clear these fields when cloning a row for an unrelated indicator.

For an ALFRED row set Source to ALFRED, PublicID to the FRED series ID and Field to lin. A suggested Bloomberg ticker on these rows is unverified and never drives ingestion. For a Bloomberg row set Source to Bloomberg, enter the verified ticker including yellow key, set Field to ACTUAL_RELEASE and leave Overrides blank. The engine requires paired ECO_RELEASE_DT and native reference labels. Check the units, frequency and date behavior first. A new field layout or a different release convention needs an adapter. Do not guess metadata from price changes. Four optional series without archives in the original public snapshot remain disabled.

Edit target, total_return, relative_to, primary and horizons in config.yaml to test other same-calendar index levels. Set total_return to an empty string to disable the supplemental series or choose its appropriate equivalent. The Price label denotes the configured target or ratio. Keep at least two evaluation years and enough history for the training policy. Model choices are precomputed. Browser selections do not re-estimate factors.

## Output map
* release_date_audit.csv separates AnnouncementDate, ArchiveDate, BBGCalendarDate, Available and Effective. The distinct Bloomberg-only panel is in bloomberg_only_events.csv with the corresponding performance in bloomberg_only.csv.
* macro_data.xlsx contains metadata, reference periods, first prints, release events, recent edits, daily raw readings and the Bloomberg validation series. research_results.xlsx contains forecasts and model diagnostics. The full all-period vintage ledger is data/processed/events.parquet.
* macro_features_daily.parquet, macro_factors_daily.parquet, predictions.parquet, contributions.parquet, factor_attribution_daily.parquet and arrivals.parquet are indexed or dated by session. A forecast made at t has a distinct End date. The latest scores may have no matured equity return.
* factor_comparison.csv, paired.csv, annual.csv, post2021.csv and economic.csv store separate validation exercises. feature_selection_results.csv and feature_oos.csv include rejected candidates. decision_history.csv gives yearly choices. factor_sensitivity.csv, revision_map.parquet and subsequent_revision_deltas.csv are retrospective only. PC = 0 denotes equal weights in diagnostic tables.
* run_manifest.json contains configuration, versions and SHA256 hashes. Raw Bloomberg sidecars include fields, timestamp and request boundaries. Original ALFRED ZIP README files contain real-time attribute changes. market inspection tabs contain raw fields, including revised values. They are not predictor inputs.

## Checks and handling
The tests in this snapshot include real-data regression checks for the default catalog and cutoff. The optional offline browser smoke test uses Chrome and the playwright Python package. Run python tests/browser_check.py after a full build. A live connection check is python pull_data.py --probe.

Data, workbooks, the standalone report and derived results are local restricted material. The project folder is under OneDrive on this computer. Confirm your organization's sync permissions before sharing. Source control excludes data and output. No external publishing step is included. Preserve the sibling Legacy Research snapshot separately.

## Phase III equity strategy platform
Open [English research](Phase%20III/output/phase3_equity_research_en.html) or [中文研究](Phase%20III/output/phase3_equity_research_zh.html) locally. See [equity workflow](Phase%20III/README.md) for offline builds and verification. The twin reports use the same data and contain individual forecasts, coefficient ledgers, regime and transition analysis, factor construction and a forecast error audit. Review [the research decisions](Phase%20III/DECISIONS.md).

The [Phase II report](Phase%20II/output/phase_ii_en.html) and [workflow](Phase%20II/README.md) contain dated release studies, surprise indices, transmission, historical analogs and the market-versus-macro tests. The original Phase I report and historical results remain in output.

The initial setup and data-refresh instructions earlier in this document describe the historical Phase I workflow. They are unnecessary for the current studies. Research and report generation in Phase III use local files exclusively. Do not run the early full-history collectors as part of equity research.
