# Refi Gap Radar build progress

Snapshot date: 2026-12-01 (latest Schedule AL EX-102 per CMBS trust, EDGAR 2026 Q3-Q4 index; FRED curve 2026-12-01; A.CRE SOFR curve 2026-12-02). Backtest snapshot: 2023-12-29 (EDGAR 2023 Q3-Q4 index).

| Stage | Status | Gate result | Date |
|---|---|---|---|
| 1 Data | PASS with one explained deviation | 13/14 checks pass; Grand Canal $766.8M vs gate $752.4M (gate figure used one 31-day month x 12; see outputs/qa/stage1_data.md) | 2026-12-02 |
| 2 Engine | engine + rates written, 11 unit tests pass; calibration next | | |
| 3 Backtest | not started | | |
| 4 App | not started | | |
| 5 Deploy prep | not started | | |
| 6 Deliverable drafts | not started | | |

## How to rebuild the data (from the project folder)
```
.venv/bin/python scripts/01_fetch_latest.py latest 2026:4 2026:3
.venv/bin/python scripts/01_fetch_latest.py 2023 2023:4 2023:3
.venv/bin/python scripts/02_parse_ex102.py latest && .venv/bin/python scripts/02_parse_ex102.py 2023
.venv/bin/python scripts/04_zip_cbsa.py
.venv/bin/python scripts/03_normalize.py latest 2026-12-01 2023      # first pass, finds deals with blank types
.venv/bin/python scripts/01b_fetch_first.py && .venv/bin/python scripts/02_parse_ex102.py first
.venv/bin/python scripts/03_normalize.py latest 2026-12-01 first 2023
.venv/bin/python scripts/03_normalize.py 2023 2023-12-29 latest first
.venv/bin/python scripts/qa_stage1.py
```

## Stage 1 numbers
- 364 trust filings, 27,538 loan rows, 15,461 active rows, $284.7bn trust balance (equal to the 12/2 pull once its 8 duplicate depositor filings are removed).
- 12,379 unique loans after pari passu collapse: 8,394 ranked ($261.0bn whole-loan), 831 distressed ($34.8bn), 16 insufficient data, 3,138 excluded (1,941 full defeasance, 793 co-op, 404 SE).
- 1,268 pari passu / companion-note groups; whole balance identical across rows and >= public pieces in all.
- Blank property type 0.12% of in-scope balance (backfilled from the deal's first filing, the Dec 2023 filing, the loan's other properties, or another piece).
- Dec 2023 snapshot: 247 filings, 9,583 loans (6,896 ranked, 537 distressed).

## Decisions made during the build (with reason)
- 2026-12-02 | The 12/2 seed manifest had 8 duplicate filings: 4 depositor CIKs sharing an accession with a trust, and 4 depositor CIKs (Banc of America ML, Barclays, Natixis, BMO) whose latest filing is an older month of one of their trusts. Fetch skips filers with no deal year in the name and keeps one entry per accession. | the same loans would otherwise count twice.
- 2026-12-02 | Python SSL certs missing on this Mac (python.org build): fetch uses the certifi bundle in the venv. | no system change.
- 2026-12-02 | Parser keeps every field as text. | the seed turned zips like 02110 into 2110.0.
- 2026-12-02 | Debt service of 0 treated as not reported. | 0 is not a real payment; it was dragging the WL reconciliation 5th percentile to 0.
- 2026-12-02 | Multi-property loans: money fields (NOI, NCF, debt service, value, NRA) summed across all listed properties. | debt service is reported on one property only.
- 2026-12-02 | Portfolio sub-rows (asset 1-001, 3.01, no balance) fold into the parent loan where the parent is blank; companion notes in one deal (8B with 8) join the parent loan's group. | parent rows had no type or NOI; companion notes were counted as separate "insufficient data" loans.
- 2026-12-02 | Pari passu grouping: union of normalized name|maturity|rate, name prefix|origination date (note-style rows), city|dates|rate across deals with a note-style row, and deal|asset number. | one spelling difference ("The Showboat Hotel", "Aventura Mall(2)(33)(36)", "9 and 10" vs "9 & 10") was splitting loans.
- 2026-12-02 | IO debt service = balance x rate x 365/360 (Actual/360), not one month's payment x 12. | monthly IO payments vary 28-31 days; this is why Grand Canal is $766.8M, not $752.4M.
- 2026-12-02 | Floating loans identified by rate-reset fields or ARM margin > 0 (every loan reports rate type code 1). | 95 floating loans in scope.
- 2026-12-02 | Blank payment status treated as current (861 active rows). | the field is optional for some filers; other distress signals (special servicing, modification, maturity) still apply.
- 2026-12-02 | Past-ARD and past-maturity loans still outstanding go to the distressed bucket. | they already failed to refinance at the test date.
- 2026-12-02 | Money is float64 in pandas, not Decimal (global rule says Decimal). | vectorized math over 12k loans; tests pin balloon to $0.01 and break-even gap to $1.
- 2026-12-02 | Hurdles: SPEC's 12/2 line says "medians"; CLAUDE.md pending decision says DSCR/DY at 10th pct and LTV at 90th pct. Implemented the percentiles (CLAUDE.md is the later instruction); calibration.md prints medians beside them.
- 2026-12-02 | Added xlrd (reads Census 2020 CBSA .xls for Connecticut's pre-2022 counties; stdlib cannot read old Excel) and tabulate (markdown tables in QA reports).
- 2026-12-02 | Bridge / agency / reserve defaults researched and cited in rgr/defaults_sources.md. No public bridge DSCR found: bridge uses the conduit calibrated DSCR (labeled). Agency has no debt-yield hurdle: test switched off for agency.
- 2026-12-02 | Zip -> CBSA: 2020 ZCTA-county file (largest land overlap) + 2023 CBSA delineation, 2020 delineation fallback for Connecticut.

## Needs Nick
- Grand Canal gate figure: the $752.4M in CLAUDE.md came from one 31-day month's payment x 12. The build uses the annual 365/360 basis ($766.8M). Confirm you accept the explanation.
- CBRE Q3 2026 commercial LTV: the report page says 59.3%, the press release 64.3%. The app cites the report and shows the conflict.
- Hurdle percentiles vs medians: pending decision implemented as 10th/90th percentiles.
