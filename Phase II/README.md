# Phase II • US macro transmission
Open output/phase_ii_en.html locally. The final tab contains a Chinese briefing. output/phase_ii.xlsx is the review workbook. The parent folder holds the Phase I panel and Python setup.

Run python run_research.py offline. Use python run_research.py --report-only for presentation changes. Run python tests/browser_check.py with Playwright and Chrome. All paths derive from file locations. Keep config.yaml aligned with the parent completed close and input/series.csv IDs stable. The publication text is specific to the 2026-12-11 snapshot.

The historical acquisition order was discovery.py, pull.py --group index, the remaining pull.py groups, special.py and verify_dates.py. These are legacy full-history collectors. Do not rerun for model changes. Use the separate Phase III inventory and incremental workflow for further research. Keep local caches, code containing private analysis and output within the approved environment.

Consult HYPOTHESES.md, LITERATURE.md, METHODS.md and DECISIONS.md. All formula inputs and raw Desktop responses stay local. CSV files, Parquet ledgers and forecast rows under output are the machine-readable counterpart to the HTML.
