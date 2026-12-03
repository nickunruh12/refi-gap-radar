# Refi Gap Radar build progress

Snapshot date: 2026-12-01 (latest Schedule AL EX-102 per CMBS trust, EDGAR 2026 Q3-Q4 index; FRED curve 2026-12-01; A.CRE SOFR curve 2026-12-02). Backtest snapshot: 2023-12-29 (EDGAR 2023 Q3-Q4 index).

| Stage | Status | Gate result | Date |
|---|---|---|---|
| 1 Data | PASS with one explained deviation | 13/14 checks pass; Grand Canal $766.8M vs gate $752.4M (gate figure used one 31-day month x 12; see outputs/qa/stage1_data.md) | 2026-12-02 |
| 2 Engine | PASS | 13 pytest pass (balloon vs loop $0.01, NOMINAL(EFFECT(5%,2),12)=4.9487%, IO 6% = 6.0833%, DSCR/DY/LTV binding cases, break-even within $1, forward hand example, gap sign); hand checks: 3 real loans (office IO, MF amortizing, retail partial IO) match to $0.00; calibration.md written, 1 range flag (LO DY 13.4%) | 2026-12-02 |
| 3 Backtest | PASS (reported honestly; one flag fails on the tested subset) | outputs/qa/backtest.md | 2026-12-02 |
| 4 App | PASS (AI not run live: no key) | outputs/qa/stage4_app.md: 38 pytest pass (also in a fresh clone); 7 pages + Home open in AppTest, each < 3 s cached (slowest Screen 1.3 s incl. first run); overrides change results; private path = public engine to $1; no key in repo | 2026-12-02 |
| 5 Deploy prep | DONE, stopped before publishing | requirements.txt pinned, README.md, .streamlit/config.toml, .gitignore (data/raw, data/interim, .venv, secrets); local git commits; deploy steps under Needs Nick | 2026-12-02 |
| 6 Deliverable drafts | DONE (drafts) | deliverables/: website_copy.md, ai_edge_memo.md, buyer_proposal.md, pitch_outline.md, demo_script.md; numbers only from outputs/qa (base_case.md added for the headline figures) | 2026-12-02 |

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
- 2026-12-02 | Floating spreads: no floating originations and no ARM margins in the filings; floating structures use public bridge / CRE CLO spreads by type (labeled).
- 2026-12-02 | Sizing constant: full-IO structures size on the IO constant; amortizing and partial-IO structures size on the amortizing payment (Fannie guide convention, cited). Like-for-like term = nearest of 5/7/10 years (fixed) or 3/5 (floating).
- 2026-12-02 | Loans that fully amortize before the test date get band "fully amortizes" (gap % undefined).
- 2026-12-02 | Backtest code meanings from the SEC EDGAR ABS XML Technical Specification v1.4 schema (eis_ABS_CMBSAssetData.xsd): payoff codes 2/5/8/9 clean, 3/6/7 bad; status 2/3/5 = 60+ / non-performing; modification code 1 = maturity extension. Pari passu loans: worst outcome across pieces.
- 2026-12-02 | AI calls use server-side refusal fallback (`fallbacks="default"`, beta server-side-fallback-2026-07-01) and `tool_choice` auto with a strict tool: Sonnet 5.5 rejects forced tool choice. Spreadsheets are converted to text locally; only PDFs go as document blocks. | per the Claude API skill reference.
- 2026-12-02 | Maturity wall "stacked by flag": each loan is counted once under its first flag (refi gap, hidden stress, stale value, NOI at risk, rollover), so bars add up to the real balloon total. | flags overlap; stacking every flag would double count.
- 2026-12-02 | Private-path NOI at risk uses the rent roll's annual rent share when rent and revenue are given; the public path uses SF share (labeled). | spec asks for actual rent share on the private path.
- 2026-12-02 | Zip -> CBSA: 2020 ZCTA-county file (largest land overlap) + 2023 CBSA delineation, 2020 delineation fallback for Connecticut.

## Stage 2 numbers
- Calibration window 2025-12-01 to 2026-12-01: 903 loans. Hurdles (P10 DSCR / P10 DY / P90 LTV): ALL 1.25x / 8.1% / 70.6%; MF 1.22x / 7.7% / 73.0%; RT 1.30x / 9.4% / 69.5%; OF 1.42x / 11.1% / 66.0%; LO 1.49x / 13.4% / 67.6%; MU 1.25x / 7.9% / 71.9%; IN 1.30x / 9.4% / 67.6%; SS 1.28x / 8.5% / 69.6%; MH 1.30x / 8.3% / 68.0%. Spreads 211-318 bp; caps 5.7%-9.1%.
- Base case (forward curve, like-for-like): 4,043 of 8,394 ranked loans have a gap > 0; $35.7bn total gap on $145.6bn of balloons. Bands: no gap 4,345; 0-10% 1,396; 10-25% 1,464; over 25% 1,183; 6 fully amortize.
- Flags on ranked loans: refi gap 4,043; NOI at risk 2,559; stale value 1,915; rollover 1,773; hidden stress 455.

## Stage 3 numbers (Dec 2023 flags, outcomes through Nov 2026; 6,581 observed loans, 6.2% bad)
- Refi gap: 2,778 flagged, hit rate 9.0% vs 4.2% unflagged (2.1x), recall 61%, median lead 20.6 months.
- Hidden stress: 297 flagged, 20.9% vs 5.5% (3.8x), recall 15%, lead 20.5 months.
- Stale value: 9.5% vs 5.2% (1.8x), recall 37%. NOI at risk: 8.4% vs 5.2% (1.6x), recall 45%. Rollover: 7.1% vs 6.0% (1.2x), recall 27%.
- Loans whose test date has passed: 314, of which 129 observed (185 left the files with no payoff code). Observed only: refi gap 76% bad vs 59% unflagged (1.3x); over-25% band 95% bad vs 59% for no-gap. Other bound (unobserved counted clean): refi gap 41% vs 20% (2.1x). Unobserved loans carried fewer flags (refi gap 27% vs 46%), consistent with payoffs.

## Needs Nick
- Deliverable drafts: pick the named buyer and contact for buyer_proposal.md (it uses Northmarq's debt and equity group as the example); add the per-document AI cost after the first live extraction; read the drafts in your own voice (your voice files sit outside this folder, so I did not read them).
- Publish (I did not push or deploy). From the project folder:
  1. Create the empty repo on GitHub: https://github.com/new, owner nickunruh12, name `refi-gap-radar`, Public, no README / .gitignore / license (the folder already has them). Or with the GitHub CLI: `gh repo create nickunruh12/refi-gap-radar --public --source . --remote origin`.
  2. If you used the website: `git remote add origin https://github.com/nickunruh12/refi-gap-radar.git`
  3. `git branch -M main && git push -u origin main` (about 25 MB of parquet files; each is under 50 MB).
  4. Go to https://share.streamlit.io, "Create app", pick the repo, branch `main`, main file `app/Home.py`. Under Advanced settings choose the newest Python offered (3.12 or later; the pins need 3.11+) and paste the secret: `ANTHROPIC_API_KEY = "your-key"`. Deploy.
  5. Open the app link, check Home and the Screen load, then try one query in the query box.
- Test AI features (schemas checked against the API's documented limits, but never sent live): set the key, then try the Screen query box and Private loan extraction. Locally: `export RGR_ANTHROPIC_KEY=...` (not ANTHROPIC_API_KEY), then `.venv/bin/streamlit run app/Home.py`. The stage gate also asks for one extraction run on a public OM from ../OMs.zip logged to outputs/qa/ai_extraction.md and 5 sample queries: not done (no key).
- Grand Canal gate figure: the $752.4M in CLAUDE.md came from one 31-day month's payment x 12. The build uses the annual 365/360 basis ($766.8M). Confirm you accept the explanation.
- CBRE Q3 2026 commercial LTV: the report page says 59.3%, the press release 64.3%. The app cites the report and shows the conflict.
- Hurdle percentiles vs medians: pending decision implemented as 10th/90th percentiles.
- Rollover flag did not beat the unflagged base rate on observed loans already past their test date (60% vs 69%, only 35 flagged); it does beat it in the other bound (31% vs 26%). Reported as is, not tuned.
- Backtest limit: only 314 Dec 2023 loans reached their test date by Nov 2026 (public data starts with late-2016 deals); 185 of those left the files with no payoff code. Both bounds reported. Fetching each loan's last-appearance filing would settle their outcome (not done; optional).
- Lodging calibrated DY_min 13.4% is above the 6-12% review band (left as calibrated; Trepp lodging DY 12.69%, CRED iQ hotel 22.4%).
- Flag thresholds the spec left open (my defaults): stale value = implied value 20%+ below securitization appraisal; NOI at risk = DSCR after the largest tenant leaves < 1.0x; hidden stress uses NCF / current whole-loan debt service.
