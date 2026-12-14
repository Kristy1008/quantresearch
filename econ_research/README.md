# Econ Research 1.0

An offline daily economic dataset and factor library for US equity research. Open [the dashboard](output/econ_research.html) locally in Chrome or Edge. The navigation starts with macroeconomic conditions. **Backtests** has three views covering wealth and risk, execution and cost sensitivity, and out-of-sample forecast errors.

## First installation and transfer

Use the repository root or this directory. The two entry points run the same project. The report, generated workbooks and all caches stay under econ_research. Windows with CPython 3.12 and Chrome or Edge is the reference environment.

```powershell
git clone https://github.com/Kristy1008/quantresearch.git
cd quantresearch
python -m pip install -r econ_research/requirements.txt
```

Install the Bloomberg Desktop Python API separately from an approved distribution and sign in on the entitled workstation for live data collection. The initial universe was reviewed against local historical responses. The source repository excludes the data. The first run writes universe.xlsx from the CSV template. A locally edited workbook then takes precedence.

**Daily workflow**

```powershell
python pull_data.py
python main.py
```

For a disconnected build use `python pull_data.py --cache-only` followed by `python main.py`. Review the plan without collecting anything using `python pull_data.py --plan`. Use `--through YYYY-MM-DD` for a request bound through a completed session. This option never truncates an existing cache. Use the dashboard date filter for a shorter sample.

## First run options

- With a provisioned v1 archive, set `$env:ECON_DATA_HOME` to the approved **data** directory before the first pull. Alternatively place that directory at **econ_cache** beside econ_research. The importer copies raw files, the seed manifest, approved inbox items and any historical comparison tables. Source files are left in place. Never commit the cache or the standalone HTML. Do not transfer observations outside your license.
- On a blank entitled workstation the first pull displays the scope and asks for **YES** before requesting history from 1990. The reviewed configuration has 66 public indicators, 6 release series, 10 survey families and 43 market or target streams. There are additional public GDP and recession series, 21 calendar checks and independent survey date checks. The default run has 90 distinct Desktop histories. The archived period request and the release-date request have different purposes. Optional `--approved-initial` is for an explicitly authorized unattended first run only. No blanket refresh option is provided.
- Public histories use dated ALFRED archives. The source site and the Desktop API must both be available for a fresh installation. The collector keeps completed responses and the original date range in data/raw/initial. Re-running after interruption resumes the initial plan. A refused or empty Desktop history is held. Inspect its JSON receipt and the entitlement before retrying. Move only the affected failed receipt to an approved audit folder after the problem is resolved. No generated data or synthetic fallback is substituted.
- The Phase IV comparison option is available when the separately authorized archive contains forecasts.parquet and level_estimates.parquet. Optional history_predictions.parquet, history_metrics.csv and history_regimes.parquet enable the original forecast comparisons and regime ledger. Current earnings, valuation and backtests run independently of those files. If older phase folders already exist, use the consolidated cache from the approved migration before collecting.

## Data operations

The calendar ends at the last completed New York session with a cached SPX close. The default acquisition cutoff is 19:00 New York time on an exchange session. Verify exceptional future closures in src/sessions.py. The source identity includes Series, public identifier or ticker, field vector, overrides and provider. A changed identity requires review. The planner subtracts recorded ranges and processes the earliest outstanding interval per stream per run. It skips market holidays, previously covered periods, legitimate empty intervals and recorded failures. A missed transient failure needs investigation before releasing its hold. Inspect data/metadata/plan.csv, requests.csv and manifest.csv. No success is recorded for an unavailable terminal. Successes, empty replies and failures have individual immutable receipts under data/raw/increments. A missing or conflicting key stops processing. Compare a resumed acquisition to the prior receipt before manually correcting a failed request.

Large histories are held for approval. The limits in factor_config.yaml apply to the requested interval. After initialization a new identity first gets a small probe. Inspect its field validity, coverage and units and explicitly set Approved after verification. A large gap still requires explicit approval before raising the limit or intentionally breaking up a historical request. The release-calendar override on dated Bloomberg releases is cross-checked against a reference-period response only after a nonempty new release. This narrow validation lookback can overlap prior reference periods. Unmatched dates and field exceptions require review. The historical vendor snapshot can contain backfills. Some historical fields have separate first and later estimates. Verification does not reconstruct a missing poll vintage.

Public series use dated ALFRED changes. The public increment client reads FRED_API_KEY from the process environment when available. Without a key it requests the new vintage dates and a preceding comparison vintage from ALFRED. Never put the key in the workbook, receipts or source. For a delivery from the approved public data process, place a new immutable Parquet file in data/inbox with Series, Period, Available, Value and DateBasis. Period and Available must be datetime columns. Preserve existing vintages and add a later availability row for a revision. The actual trading session must always be later than availability. The archive GDP reference and Phase IV studies are historical snapshots. Unlike new economic scores, they do not acquire new forecasts or labels automatically.

**Source files** include data/raw/events.parquet for dated economic records, survey.parquet for the matched release and poll ledger, and per-stream market histories. The seed manifest and request receipts retain provenance. data/processed contains the deduplicated ledger, actual session index, eligible market fields, economic panel and release log. data/metadata/versions snapshots the active definitions. The default run log is data/metadata/progress.log.

## Research and exports

- [Economic inputs](output/econ_data_daily.xlsx) and [core factors](output/core_factors_daily.xlsx) have equivalent Parquet exports. Event inputs are explicitly rolling surprise readings. Levels and published indexes retain their own units.
- [Registry and evaluation workbook](output/research_summary.xlsx) includes the hypotheses, candidate inputs, selection, timing sensitivities, weights, monthly scores, analogs, sector results, trading simulations and historical forecast evidence. [Inventory workbook](output/economic_data_inventory.xlsx) covers fields, calendars, survey records and data proposals.
- economic_features_daily.parquet includes every engineered input. exploratory_factors_daily.parquet includes the full set, including core references. economic_factors_daily.parquet is the six-method submatrix. factor_dictionary.csv and factor_comparison_results.parquet describe the full registry. feature_dictionary.csv, feature_selection_results.csv and factor_eligibility.csv separate economic use from yearly coverage. factor_weights_history.parquet and factor_component_contributions.parquet describe fitted composites. Breadth uses breadth_inputs.csv and breadth_votes.parquet. Divergences use divergence_parameters.csv.
- backtest_daily.parquet holds the default cost replay. backtest_summary.csv varies costs and benchmarks. validation_paths.parquet contains January-refitted historical single-factor predictions. Current monthly and weekly estimates are in monthly_outlook.parquet, weekly_outlook.parquet and implied_levels.parquet. The optional prior forecast records remain in data/archive. Forecasts without outcomes have blank realizations.
- sector_episodes.parquet uses one row per identified month or completed spell and includes sector returns in percentage points relative to SPX. H = 0 marks completed spells. sector_research_results.parquet reports contemporaneous and forward associations. Historical analog tables use point-in-time score histories and matured outcome windows.

### Notebook examples

```python
from research import raw, indicator, feature, factor, weights, contributions, target, read, frame
import pandas as pd
events = raw("ICSA")
claims = indicator("ICSA")
smooth = feature("ICSA__MA4")
labor = factor("LaborPulse_Balanced")
snapshot = factor("LaborPulse_Balanced", "2024-12-31")
params = weights("LaborPulse_Balanced", 2025)
parts = contributions("LaborPulse_Balanced")
eps = target("EPS", 126)
paired = pd.concat([labor.rename("Labor"), eps.rename("NextEPS")], axis=1)
paired.to_csv("output/labor_eps_daily.csv")
evidence = frame("factor_target_relationships")
print(evidence.query("Factor == 'LaborPulse_Balanced' and Target == 'EPS' and H == 126"))
```

Use monthly evidence for inference. Daily observations repeatedly reuse releases.

### Add or change definitions

1. Add one row to universe.xlsx. Use a unique Series ID, indicator name, Source, native frequency D/W/M/Q, unit, data type, release convention, max age, economic sign, transform, block and approved ticker or public ID. For a Bloomberg first-release series use Source Bloomberg, Field ACTUAL_RELEASE, release-date override 1, Enabled 1, Core 1 for the native feature menu, Allowed auto and Approved 0. Use a recent Start for the probe. Review the incremental plan, sample and metadata before continuing. A new market stream uses Type Market and PX_LAST. Change Enabled to 0 to remove a stream from the next build while retaining the data. SPX supplies the calendar.
2. Set Transform to level for signed measures and rates. Use growth for positive levels, payroll for employment stocks or claims for noisy weekly flows. The native feature code is in src/release_alignment.py and the extended grid in src/engineering.py. Add a named transform with formula and unit in add_native. Avoid future observations. The two sets of window settings distinguish the inherited state/impulse definitions from additional windows.
3. For a custom Labor composite open Factors → Methods & custom builder → Custom builder. Enter feature IDs, signs and relative weights. Save the JSON and run `python src/custom.py input/example.json` or substitute the custom path. This calculates a weighted series and fits two PCA directions in output/custom. A listed zero-weight input still participates in PCA. Remove it to exclude it. Browser scores for weighted baskets use historical annual fits.
4. For a permanent basket append a unique ID to input/factors.csv and a rationale with the same ID in input/rationale.csv. Prefix a feature with a minus sign to reverse its direction. Order determines the three-indicator subset. To allocate unequal indicator budgets, add a budgets mapping to factor_config.yaml keyed by basket ID, then by indicator ID, with positive numeric values. The Balanced method splits each budget among eligible transforms. Add the basket ID to core only after economic review. Rerun main.py. In Factors select multiple versions and in Equity relationships choose EPS and, for example, 126 sessions. Export paired observations or the workspace JSON. Disable custom budget overrides when reproducing the equal-budget benchmark.
5. To add a forecast horizon append a positive session count to horizons in factor_config.yaml. The preserved prior study retains its own horizon list. To add a new target, add its level in engineering.py, the calculation in base.target and matching level/change handlers in ui/equity.js. Register it with the relationship loops in evaluation.py and macro.py. Add a numerical parity test. Existing sectors and horizon choices share formulas.

## Rebuild controls and tests

```powershell
python main.py --rebuild
python main.py --module features
python main.py --module factors
python main.py --module sectors
python main.py --module analogs
python main.py --module backtests
python main.py --report-only
python main.py --html-only
python -m pytest tests -q
python tests/browser.py
```

The default run validates cached inputs and skips unchanged calculations after a successful full run. A partial module rebuild assumes its upstream outputs exist and invalidates the full build stamp. Use the full command after editing the universe. The report-only option regenerates workbooks and the embedded payload. HTML-only uses the last payload after UI-only edits. The dashboard can be opened without a web server. A saved workspace includes selected IDs and settings. Data exports, custom definitions, HTML and browser storage may contain sensitive information.

Read [research conventions](KNOWLEDGE.md) for formula details, vintage risks and how the older and newer models differ.
