# Economic Factor Research Lab
13 December 2026. Primary task is factor construction. Previous research remains a separate downstream application. Local audit found 1,022 archived features for 70 contributors and two auxiliary series, 72 total. Earlier archives include native histories, release logs, revision bridges and first-print surprise comparisons. The lab uses these archives without vendor calls.

## Design before evaluation
Separate economic quantities, surveys and news, credit and policy, and traded financial conditions. Specify hypotheses in input/factors.csv. Selection into the candidate library follows economic meaning, limits on duplicate transformations and release availability. Annual fits use only earlier observations and do not use equity outcomes to choose factors. Use prior 120 monthly snapshots with at least 36 usable values, coverage of at least 80% since entry and nonzero variance. At least two distinct live indicators are required for composites. Compare standardized equal weights, equal total weight per indicator, predeclared economic subsets, signed diffusion and the first two principal components. Keep rejection evidence for every candidate.

Evaluate all variants descriptively. Use annual expanding single-factor tests against the historical mean on matched completed monthly labels. Use paired circular blocks for uncertainty. All equity comparisons are exploratory given prior work. Preserve chronological purging and the distinction between reference period and effective close. First-pass production candidates are chosen by economic role and transparency. No equity-optimized selection.

## Checkpoints
- Audited source inventory, Phase I native feature construction and temporal alignment, releases, Phase II survey data and Phase IV applications.
- Each pipeline step saves its own output before moving on. The run log is written to output/progress.txt.

## Completed snapshot · 13 December 2026

- The offline rebuild retained all original features, added 743 transformations or feeds, and wrote the complete native feature and daily factor archives. Configuration version 1.0 has snapshot f369813f3218. The lab made no vendor requests.
- The 39 economic hypotheses have bilingual rationale, signs, release gates, six method variants, fitted parameters, historical contributions, daily update attribution and a matched calendar sensitivity. First-print GDP and monthly CFNAI provide economic comparisons. Monthly validation covers seven horizons. Evidence from features and the full archive does not determine the annual fits.
- Both offline reports, two workbooks and the CSV and Parquet deliverables are complete. The final shared analytical hash is f1ee60385347305eb58c84db2cf2af13a3e51ddd2f0b8efabbab72cdb7dc1750.
- Thirteen Python tests passed. Both languages passed the offline browser sweep of 68 views and 270 chart instances per language. Independent browser calculations matched the Python sample sizes and correlations for all 350 target and horizon cells of LaborPulse_Balanced. The custom weighted daily score, downloaded JSON and shortlist were checked.
- Earlier applications remain separate. See the parent handoff, Factor Lab/README.md and METHODS.md. The data gap list is a proposal only. Pending future work includes timestamped survey snapshots, granular inflation breadth, services volumes and fixed fiscal year histories, subject to approval and availability.
