# Economic Factor Research Lab

**Open [中文交互实验室](output/econ_factor_research_lab_zh.html) or [English research lab](output/econ_factor_research_lab_en.html) in a desktop browser.** Both are self-contained. The same snapshot through 11 December 2026 powers every chart. The files include licensed market and survey data. Keep them in authorized storage. The prior [Phase IV application](../Phase%20IV/README.md) remains separate.

## Suggested investigations

1. In **Features**, start with ICSA. Compare the 4, 8, 13 and 17 week moving averages together. Use the recent window to see smaller swings outside 2020. Noise & turning points compares smoothing with response. Release ledger links the observation period to available and effective dates. Try CPIAUCSL and select Growth12, Annual1, Annual3, Annual6, PaceGap and Persist. The price index itself is Raw. Hold Ctrl or ⌘ to overlay windows. Use EvtCPI for the corresponding survey surprise.
2. In **Selection**, filter by a series or the name of a feature. UsedBy gives the proposed baskets. AppliedTo, Fits, FirstFit and LastFit show actual participation. Open the table in a spreadsheet using CSV to review all rows. The correlation map displays the first 16 rows in the current ordering. Changing category, decision or sort order changes that subset.
3. In **Construction**, follow one basket through six methods. Start with LaborStrength, then try LaborPulse and Layoffs. Inspect signed weights and changes in the set of available inputs. Use PCA & vintages for loadings, scree and fixed 2024 data. Economic checks pairs quarterly factors with first GDP estimates. Use the daily view to see where released information, revisions and annual re-estimation move the score.
4. In **Compare & build**, choose multiple series and compare both the common dates and all available dates. January-by-January scores retain the historical training boundary. A fixed December fit is a retrospective sensitivity check. The browser can calculate custom signed weights, read or save JSON, and export daily CSV. New PCA estimates require Python. A custom basket always uses historical annual fits. Removing a component rescales the remaining fitted direction without estimating a new PCA.
5. In **Equity outcomes**, use LaborPulse_Balanced with EPS and 126 sessions. Compare LaborStrength_Balanced. Switch between all monthly observations and disjoint windows. Use NetEPS to investigate mechanical roll. For growth environments, the menu uses the Phase IV LongState classification at the last available month end. Historical validation uses fixed model rules and all eligible monthly origins.
6. In **Library**, combine filters, adjust the signed metric, and add stars. The first arrow opens equity outcomes and Σ opens construction. Export the list before moving a report to another computer. Browser storage for local files can vary. The heatmaps are paged and cover the full filtered list. The spreadsheet [research summary](output/factor_research_summary.xlsx) and [input inventory](output/economic_data_inventory.xlsx) support independent review.

## Interpretation of this snapshot

The Phase I archive contains 1,022 transformations on 70 contributing indicators. It also has two reference histories. The lab adds 16 vendor and market series and ten survey-release streams. These 98 inputs include overlapping measures of the same economic event. There are 1,765 transformations, 39 hypotheses and 234 method variants. Ordinary feature weighting and equal indicator budgets coincide for 33 baskets at monthly frequency. The 16 indicator-balanced starting candidates were specified by economic purpose. Production readiness remains unproven.

**Selection.** 137 distinct inputs were proposed across the baskets. 136 actually entered at least one annual fit. EvtGDP__News remains sparse under the 60-day news rule. Of the full archive, 994 are flagged as similar to another transformation within the same series, 632 remain exploratory and three fail descriptive quality checks. 613 features pass at least one of nine descriptive equity-review criteria. That many hits underscore the need to inspect common trends, multiple comparisons and crises. All 1,765 remain available.

**Economic meaning.** The month-end correlation of ICSA 13-week with 17-week averages is 0.970. The respective ratios of weekly change volatility to raw change volatility are 0.314 and 0.229. A four-week average has ratio 0.755 and supplies the timely labor level input. Growth over thirteen weeks and distance from the low serve different questions. The coverage of vintage claims begins in 2009. Do not infer a 1990s claims reading from the early labor composite. CPI and PCE annual inflation correlate at 0.962. Keeping both allows different publication calendars to enter. Bloomberg and Citi published surprises correlate at 0.668.

**Output checks.** Labor momentum correlates at 0.566 with annualized first GDP growth by reference quarter and 0.253 outside 2008–09 and 2020–21. Growth momentum moves from 0.576 to 0.269 on the same exclusion rule. These checks are contemporaneous descriptions. The initial GDP label arrives later. The Chicago Fed index can share economic constituents. Price and policy baskets should be judged against their stated concept as well.

**Equity relevance.** Over 353 matched month ends from January 1997 through May 2026 with 54 disjoint six-month windows, the Pearson correlation with subsequent blended EPS changes is +0.296 for labor momentum and −0.245 for labor strength. Remove every window touching the crisis years above and the correlations become +0.322 and −0.201 on 293 observations with 46 disjoint windows. On matched news origins the corresponding correlation for labor surprises falls from +0.235 to +0.023. Inspect signs by period before drawing conclusions. Labor momentum has +3.58% historical MSE improvement against the matched training mean for 126-session EPS. Its 95% HAC interval for mean squared loss reduction is −10.72 to +15.89 percentage points squared. Across 4,914 historical comparisons, 4,410 support approximate inference and zero positive results survive Holm adjustment at 5%. The sample has been explored.

## Rebuild from the local cache

Run from this folder with the parent requirements installed. Browser checks additionally require Playwright and local Chrome. Python 3.12 was used here.

```powershell
python run_lab.py
python -m pytest tests -q
python tests/browser_check.py
python tests/browser_math.py
python custom.py input/example.json
```

The main command rejects socket connections, DNS resolution and Bloomberg imports. Every step checkpoints its outputs and writes output/progress.txt in UTC. The default build requires the existing parent Phase I processed data and feature archive, Phase II event ledger and Phase IV history panel, history regimes and inventory. The first three phases are read-only inputs. No download command is part of this build. A saved configuration snapshot is under output/versions. Run `python run_lab.py --start construction` after a basket change, `--report-only` to rebuild reports and workbooks from computed tables, or `--html-only` after editing only the interface. The last option reuses output/payload.local. Previous custom runs have separate recipe-hash folders.

```python
from base import raw, feature, factor, weights, target, frame, read
vintages = raw("ICSA")
news = raw("EvtCPI")
claims = feature("ICSA__MA13")
daily = factor("LaborPulse_Balanced")
as_of = factor("LaborPulse_Balanced", "2024-12-31")
applied = weights("LaborPulse_Balanced", 2025)
forward = target("EPS", 126)
ledger = frame("factor_component_contributions")
checks = read("feature_selection_results")
```

Use raw for the original dated events, survey ledger or vendor history. Publication timestamps can be unavailable. Use feature for effective-close data. An as-of call returns the last trading session at or before the supplied day and preserves missing scores. Weights use the year of application. Custom JSON has a version, mode Weighted or EW and an items list with Feature, sign and weight. Relative weights are nonnegative. Choose at least two distinct indicators. For PCA, direction and input membership determine the fit, including any listed zero-weight inputs. To exclude an input from PCA, remove it. The command writes values, eligibility, weights and scree in output/custom. 

## Files and extension points

- Parent acquisition and release alignment live in ../src/data.py and ../src/features.py. Review input/gaps.csv before requesting anything. Approval is needed before substantial downloads. The field inventory includes unavailable and legacy fields. Always check Status, units, dates, overrides and provenance. The original Bloomberg mapping suggestions for ALFRED records are informational.
- config.yaml holds windows, clip bounds, prior months and forecast horizons. engineering.py adds native transformations and reads existing aligned features. Register a new native input in the upstream catalog with observations and a release ledger. Keep feature IDs stable and update the frozen archive count test only after a verified archive change. Date tables use trading sessions for outcomes and original economic periods for native rolling calculations.
- input/factors.csv specifies signed hypotheses and subset order. input/rationale.csv explains their economic mechanism. Include one row per ID. Keep unsigned IDs unique and use a leading minus to reverse direction. selection.py records diagnostics. construction.py builds annual parameters, contributions, daily updates and vintage sensitivity. supplement.py creates matched samples, date evidence and first-estimate reference checks. calendar_check.py holds conflicted updates until the later date as a fixed-parameter sensitivity.
- evaluation.py writes the descriptive relationship panel, forecast paths, uncertainty and separate feature review. Add outcome formulas in base.target and the matching browser calculation in equity.js. Register the outcome in evaluation.py and add cached levels in engineering.py if needed. Standard horizons flow from config.yaml.
- publish_lab.py exports Excel, the common payload and both HTML files. shell.js and common.js contain the shared interface. features.js, compare.js, reference.js, equity.js and library.js implement individual research views. Numerical data are available as Parquet and the smaller dictionaries and audits as UTF-8 CSV.
- [Methodology and limitations](METHODS.md) spells out timing, fitting, evaluation and the interpretation of the fields.
