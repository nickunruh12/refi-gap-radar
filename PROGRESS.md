# Refi Gap Radar build progress

Snapshot date: 2026-12-01 (latest Schedule AL EX-102 per CMBS trust, EDGAR 2026 Q3-Q4 index; FRED curve 2026-12-01; A.CRE SOFR curve 2026-12-02). Backtest snapshot: 2023-12-29 (EDGAR 2023 Q3-Q4 index).

| Stage | Status | Gate result | Date |
|---|---|---|---|
| 1 Data | PASS | 14/14 checks pass; Grand Canal gate set to $766.8M (full year on 365/360), accepted by Nick 2026-12-03 | 2026-12-03 |
| 2 Engine | PASS | 13 pytest pass (balloon vs loop $0.01, NOMINAL(EFFECT(5%,2),12)=4.9487%, IO 6% = 6.0833%, DSCR/DY/LTV binding cases, break-even within $1, forward hand example, gap sign); hand checks: 3 real loans (office IO, MF amortizing, retail partial IO) match to $0.00; calibration.md written, 1 range flag (LO DY 13.4%) | 2026-12-02 |
| 3 Backtest | PASS (re-run 2026-12-03 after Nick's decisions) | outputs/qa/backtest.md, outputs/qa/maturity_resolution.csv; every headline flag beats its unflagged rate; rollover moved to context | 2026-12-03 |
| 4 App | PASS (AI tested live 2026-12-03: outputs/qa/ai_extraction.md) | outputs/qa/stage4_app.md: 38 pytest pass (also in a fresh clone); 7 pages + Home open in AppTest, each < 3 s cached (slowest Screen 1.3 s incl. first run); overrides change results; private path = public engine to $1; no key in repo | 2026-12-02 |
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
- 12,379 unique loans after pari passu collapse: 8,351 ranked ($260.1bn whole-loan), 831 distressed, 58 insufficient data (zero or blank NOI everywhere), 3,139 excluded. (Before the 2026-12-03 spot-check fixes: 8,394 ranked, 16 insufficient.)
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
- Base case (forward curve, like-for-like): 3,955 of 8,351 ranked loans have a gap > 0; $33.5bn total gap on $143.0bn of balloons; 968 gap loans test by 2028-12-31 ($9.6bn). Bands: no gap 4,390; 0-10% 1,397; 10-25% 1,467; over 25% 1,091. Median hurdles: 5,615 gap loans, $53.4bn.
- Flags on ranked loans (after spot-check fixes): refi gap 3,955; NOI at risk 2,541; stale value 1,992; hidden stress 390 (was 455); rollover 1,774 (context only).

## Nick's decisions applied 2026-12-03
1. Hurdles stay at P10 DSCR / DY and P90 LTV. Toggle "Typical lender (median hurdles)" added on Screen (sidebar) and Loan detail (rgr/refi.py `hurdle_basis`, app/ui.py `hurdle_basis()`). With medians: 5,701 ranked loans with a gap (68%), $55.8bn (outputs/qa/base_case.md).
2. Lodging DY_min 13.4% kept. Calibration review ranges are per type; lodging DY 9-16% (my choice of band around the two cited figures), others 6-12%. Methods page cites CRED iQ (hotel CMBS DY about 14.3%, globest.com 2026-04-29) and Trepp (2026 lodging DY 12.69%, scotsmanguide.com). calibration.md: no out-of-range flags.
3. Calibrated max LTV used; CBRE 64.3% (Q3 2026, press release) shown on Methods and in calibration.md as a cross-check, noted as an average vs our maximum.
4. Flag cutoffs in rgr/flags.py `CUTOFFS`: hidden stress DSCR (NCF) < 1.0x and payment current; stale value implied LTV > 75% or value down > 25%; NOI at risk DSCR after largest tenant < 1.0x. Overridable under Loan detail > Overrides; listed on Methods. Stale value count 1,915 -> 2,094 ranked loans.
5. Rollover removed from FLAG_NAMES (chips, filters, query box, maturity wall, backtest headline). Still computed (`f_rollover`), shown on Loan detail and Tenant rollover as "context, not predictive in backtest" with its backtest rates.
6. Maturity resolution: scripts/07_maturity_resolution.py checked all 185 loans in their deal's ABS-EE filings (EDGAR submissions API, same User-Agent, 0.15 s sleep): 173 paid off, 1 loss (code 1 with $5.25M realized loss), 2 matured unpaid then left, 9 still unknown (2 of those resolved through another pari passu piece). Finding: most of the 185 were a bug, not missing data. The latest filing listed them with a payoff code but a blank balance, and 06_backtest.judge() treated a blank balance as "not in filing" before reading the code. Fixed at the source. Unobserved loans overall went from 315 to 45 (178 matured loans and 92 not yet matured now resolved).
7. Median lead time dropped everywhere (backtest.md, app, drafts). Wording "flagged as of Dec 2023, outcomes tracked through Nov 2026".
8. Grand Canal gate = $766.8M.
9. AI tested live (outputs/qa/ai_extraction.md): two bugs found and fixed (extraction schema rejected as too large; query returned deal=" nu ll"). Extraction 22/22 fields correct on the Kenilworth OM, $0.13 per 30-page document; queries 5/5 correct after the fix, $0.0066 average.
10. ruff 0.17.6 installed in .venv (dev only, not in requirements.txt); 67 findings fixed or marked with a reason (3 deliberate catch-alls); README notes float money math and cent-level hand checks. No typechecker is configured in this project (none was set up in earlier stages); ruff + pytest are the checks.
11-12. Proposal retargeted to "CRE debt brokerage capital markets teams and lender origination teams", Northmarq removed, measured AI cost added. Memo and website copy lead with the re-run backtest.

Decision I made (for Nick to confirm): a loan paid off more than 31 days after its test date counts as bad (matured unpaid until then), consistent with "matured and still outstanding". 18 loans affected; counted clean instead, the refi-gap lift on matured loans would be 2.11x instead of 1.78x.

## Spot-check fixes applied 2026-12-03 (Nick's live-app check)
1. Zero vs missing. Filers write 0.00 for figures they did not report (Energy Centre, Benchmark 2026-V21: NOI, NCF, DSCR, debt service and occupancy all 0.00 in the filing). rgr/normalize.py `zero_is_missing` now reads exactly 0 as missing for NOI, NCF, revenue (recent and securitization), values, DSCRs, occupancy, NRA and units; negative NOI is kept. Debt service and scheduled P&I already treated 0 as not reported. Effect: 42 ranked loans moved to insufficient data (16 -> 58); 7 hidden-stress loans now use a real nonzero NOI (5 from another pari passu piece, whose row is now the representative; 2 from the securitization figure, e.g. Baker Taylor Industrial, whose latest filing has a dated period but blank revenue, NOI and occupancy). 20 ranked loans have that shape (dated period, blank recent NOI, tested on grown securitization NOI, labeled estimated); none is in hidden stress. Checked and not a problem: 333 multi-property loans report NOI on only some property rows, but their NOI / securitization NOI median is 0.99 (vs 1.03 for complete ones), so the total sits on a summary row, not a partial sum. No ranked loan has a blank rate. Ranked -> excluded 3,138 -> 3,139: one co-op whose pari passu representative row changed (BMO 2026-C15 #9, now listed under Benchmark 2026-B44 #17, property type CH). Of the 455 hidden-stress loans, 51 had "grown from unknown date": 42 are now insufficient data, the rest use real figures. Calibration lost one loan (Energy Centre, 903 -> 902); hurdles moved by less than 0.1 point.
2. Annualization. The audit (outputs/qa/annualization_audit.md, scripts/qa_annualization.py) showed the debt-service snap is right for most rows (income read as annual sits at 1.09x underwriting, annualized it would be 2.07x) but wrong for 232 short-period rows where filers put annual debt service next to six months of income (income 0.61x underwriting read as annual, 1.02x annualized). Rule now: debt service and income get separate factors; income snaps to annual only if debt service snaps AND income (revenue, else NOI) read as annual is closer to the securitization figure. 109 ranked loans changed basis; 14 left hidden stress (Orange City now 1.04x). Shoppes at Dadeland stays annual on the evidence (revenue 0.81x underwriting read as annual vs 1.64x annualized) and stays in hidden stress at 0.94x. Stage 1 debt-service gate unchanged (5th-95th pct 0.997-1.009). 601 Lexington Avenue left hidden stress: its chosen whole-loan row (BMO 2022-C1) has no securitization income to compare, so income is now annualized by period: NOI $99.8M, matching the $101.6M other deals report for the same period and the $95.3M underwriting (DSCR 1.70x). The old reading halved it.
3. Galleria 57 and University Square: kept. Revenue falls across the Dec 2023 and latest filings in line with occupancy. Galleria's single-quarter opex is about $0.9M above its 2023 run rate, but at that run rate DSCR is still about 0.57x. Detail in the audit file.
4. Tables show blank cells instead of "None" (app/ui.py `blank`, used by every table); the query box shows the model's explanation once, or one fixed sentence (rgr/ai.py `unmapped_message`).
Hidden stress on ranked loans: 455 -> 390. Matched loan by loan (old ID found in the new pieces list): 42 to insufficient data, 15 by the annualization rule, 7 now on a real nonzero NOI, 1 whose pari passu row was renamed and is not flagged; none entered.

## Screen tab fixes 2026-12-03
- Already distressed and Insufficient data tabs now use the ranked table's headers and $M balances, plus a Reason column (app/ui.py `bucket_table`), with blank cells.
- Both tabs apply the same sidebar and question-box filters as Ranked, except flags and gap bands, which do not apply to unsized loans (rgr/filters.py `bucket_filters`); a note under each tab says so. Tests: tests/test_app_pages.py (54 pass, ruff clean).

## Stage 3 numbers (re-run 2026-12-03 after spot-check fixes; flagged as of Dec 2023, outcomes tracked through Nov 2026; 6,811 observed loans, 6.3% bad)
- Hidden stress: 244 flagged, 22.5% vs 5.6% (4.0x), recall 12.9%.
- Refi gap: 2,767 flagged, 9.0% vs 4.4% (2.08x), recall 58.7%.
- Stale value: 10.3% vs 4.8% (2.16x), recall 43.4%. NOI at risk: 8.2% vs 5.3% (1.55x), recall 43.4%.
- Rollover (context): 6.8% vs 6.1% (1.11x) all observed; 31.3% vs 35.4% (0.88x) on matured loans.
- Matured by Nov 2026: 314 loans, 307 resolved (34.5% bad). Refi gap 48.1% vs 27.6% (1.74x), recall 47.2%; hidden stress 70.0% vs 33.3% (2.1x, 10 loans); stale value 1.6x; NOI at risk 1.52x. Over-25% band 66.7% bad vs 27.6% no gap. Bounds for the 7 unknown: refi gap lift 1.70x-1.75x. Late-payoff sensitivity: counted clean, refi-gap lift 2.04x.

## Second NOI basis: Flat vs Projected (Nick's decision 2026-12-06)
What changed: every ranked loan is now tested on two NOI bases. Flat (stress, app default) = today's NOI held to the test date, as before. Projected = today's NOI and NCF grown from the snapshot to the test date at the historical same-store growth already in the data (hist_growth: type x CBSA min 10 loans, else type x state, else type national), winsorized at the 5th / 95th percentile. Only refi-gap results change; hidden stress, stale value and NOI at risk stay on today's numbers (tested).
- Code: rgr/growth.py `winsor_bounds`, `projected_growth`, `private_growth`; rgr/refi.py `NOI_BASES`, `basis_overrides`, `growth_label`; scripts/05_results.py stores `growth_proj` and the projected results with suffix `_proj`; scripts/06_backtest.py `noi_basis_section`; scripts/qa_projected_noi.py writes outputs/qa/projected_noi.md. App: "NOI basis" toggle on Home, Screen (sidebar) and Market view (app/ui.py `noi_basis`, kept in session so it survives page changes), caption names the active basis, CSV carries a noi_basis column and the basis in its file name; Loan detail shows both gaps side by side and its history button now fills the winsorized rate; Private loan has the NOI growth input with the history button; the PDF has an "NOI basis" line; Methods page explains it. Tests: tests/test_noi_basis.py (13, incl. the history button end to end); 67 pass in total, ruff clean. Recomputed results (median hurdles or projected) drop the stored _proj columns so the CSV never mixes bases; the Private loan cohort compares against peers on the same basis.
- Flat numbers unchanged (rerun before the change reproduced the committed files byte for byte).
- Headline (8,351 ranked): Flat 3,955 loans with a gap, $33.49bn total gap. Projected 3,568 loans, $33.73bn. 3,451 flagged on both; 504 flat only; 117 projected only. Projected has fewer gap loans but a bigger total: negative-growth loans (1,930) add $2.50bn of gap, zero/positive-growth loans (6,421) remove $2.26bn.
- Backtest (Dec 2023 growth measured only from Dec 2023 filings, latest financials end 2023-10-31; bounds from Dec 2023 loans only). All observed (6,811): flat 2,767 flagged, 9.0% vs 4.4%, 2.08x, caught 58.7% of bad loans; projected 2,281 flagged, 10.3% vs 4.2%, 2.42x, caught 54.9%. Matured (307): flat 1.74x, caught 47.2%; projected 1.82x, caught 45.3% (8 flagged and 2 bad loans apart: no winner on matured loans). Verdict: projected predicted better. The 595 loans only the flat basis flags went bad at 4.2%, the same as loans neither basis flags (4.2%); the 109 only projected flags went bad at 8.3%. Flat's extra recall comes from loans no riskier than unflagged ones.
- Growth rates by type (applied, median, latest): MH 5.66%, SS 2.50%, IN 2.20%, RT 1.00%, MF 0.85%, MU 0.54%, ALL 0.00%, OF -0.65%, LO -1.72%. No type median outside -10% to +10%.
- Decision I made: winsorizing clips the applied per-loan rate (a cell median; clipping its inputs would barely move it), within property type, bounds from that snapshot's ranked loans. Reported in projected_noi.md with the clipped counts.

## Nick's decisions on the projected basis applied 2026-12-06
1. Growth tables now leave out every loan excluded from the screen (co-ops CH, defeased collateral SE, full defeasance X): scripts/03_normalize.py assigns buckets before building the tables. 1,040 such loans with both NOI figures dropped out of the latest tables (24 of them co-ops; most are fully defeased loans on real property). Per-type 5th/95th clipping kept. Re-ran 03_normalize (both snapshots), 05_results, 06_backtest and the QA reports; Dec 2023 growth still measured only from Dec 2023 filings. Only growth columns changed in the loan files (hist_growth, its level and N, and the stale-NOI noi_test / ncf_test); bucket counts, calibration and the Stage 1 gate are unchanged.
   - How many moved (ranked, latest): 7,462 loans got a different growth rate; 1,026 got a different flat test NOI (stale financials grown to today at the new rate). Flags: flat refi gap 11 off, 8 on (3,955 -> 3,952); projected refi gap 62 off, 45 on (3,568 -> 3,551); hidden stress 1 off (390 -> 389); stale value 7 off, 3 on (1,992 -> 1,988); NOI at risk 1 off (2,541 -> 2,540). Band changed for 46 loans flat, 259 projected.
   - New York "other" (type x CBSA 35620): -29.2%/yr -> +1.73%/yr (10 loans). 60 Hudson: no gap on either basis (max loan exceeds the balloon by $468.7M flat, $562.0M projected).
   - Headline: Projected 3,551 loans with a gap (43%), $33.0bn total gap on $132.9bn of balloons; 939 by end-2028, $9.7bn. Flat (stress) 3,952 loans (47%), $33.5bn on $142.9bn.
   - Backtest, all observed (6,811): projected 2,282 flagged, 10.1% vs 4.3%, 2.33x, caught 54.0%; flat 2,765 flagged, 9.0% vs 4.4%, 2.06x, caught 58.5%. Matured (307): projected 50.0% vs 27.7%, 1.81x, caught 44.3% (bounds 1.74-1.81x); flat 48.5% vs 27.5%, 1.77x, caught 47.2% (bounds 1.73-1.77x). Loans only flat flags went bad at 4.4% vs 4.3% for loans neither flags: projected predicted better. Hidden stress unchanged at 22.5% vs 5.6% (3.99x).
2. Projected is the default NOI basis on Home, Screen and Market view; Flat (stress) is the other choice (rgr/refi.py NOI_BASES order, app/ui.py `current_basis`). Tenant rollover and Loan detail follow the chosen basis; Loan detail's growth input starts at the projected rate. outputs/qa/base_case.md now leads with Projected and states Flat as the stress case. Drafts in deliverables/ (gitignored, not committed) updated to the Projected headline with Flat as the stress case; Refi_Gap_Radar_Pitch_Script.docx not touched (yours).
   - Bug found by the test and fixed: on Loan detail, a growth input equal to the default was dropped as "unchanged", so the headline ran on flat NOI while the side-by-side showed projected. The page now always passes the growth input to the engine.
3. Methods page: growth is measured against NOI underwritten at securitization, which tends to be optimistic, so measured growth is biased down (conservative); growth tables leave out screen exclusions.
Tests: 70 pass, ruff clean.

## Loan detail improvements (Nick, 2026-12-06)
1. "Existing loan" panel at the top: coupon, rate type, accrual basis, origination, maturity, ARD, test date, original term, IO period and months remaining, amortization term (and remaining), original balance (piece), current whole-loan balance, payment status, DSCR at securitization and most recent, NOI and NCF used with source and date, each with its filing field; a pieces table (deal #asset, note, balance). results files now also carry io_left, amort_left, payments_made (re-ran 05_results; every existing column identical).
2. Plain-English structure line under the selectors (rgr/refi.py `structure_line`), e.g. "New loan: 10-year fixed, IO for 60 months, then 30-year amortization, forward Treasury 5.63% + 2.51% spread = 8.14% all-in, sized on min DSCR 1.30x / DY 9.4% / LTV 70%". Filled after the overrides are read, so it follows structure, amortization and overrides (a rate shift shows as "+ N bp shift").
3. NOI growth input and history button moved to the main assumptions row; default = projected rate on Projected, 0% on Flat (separate input per basis).
4. New overrides "Today's NOI ($)" (NCF moves at the loan's NCF / NOI ratio) and "Test date" (balloon re-run to the new date from remaining IO and amortization; forward rates and growth follow the date): rgr/refi.py `adjust_loan`. They feed the gap, binding test, break-even, scenarios, both-basis table, flags and the PDF (test basis reads "test date override").
5. Break-even shows "n/a: debt yield / LTV cap proceeds at $X" (or "LTV caps ...") when those tests keep the loan below the balloon at any rate (rgr/refi.py `break_even_text`); used on the metric, the both-basis table and the PDF; the explanation line is unchanged.
Checked by hand in AppTest on a matured distressed loan, a floating loan, a partial-IO loan (balloon $169.0M -> $160.4M with the test date 3 years later) and a DY-capped loan: no errors. Tests: tests/test_loan_detail.py (7); 77 pass, ruff clean. Not checked in a browser.

## Loan detail bug fix and cleanup (Nick, 2026-12-06)
- Bug: override widgets had fixed keys (ovr_noi, ovr_test_date, ...), so values carried from one loan to the next (3 Park Avenue opened with -$1.2M NOI and a -$11.0M max loan from the previous loan). Every input on the page (structure, amortization, NOI growth, typical-lender toggle, all overrides and flag cutoffs) is now keyed by loan_id; the loan picker has its own key and still honors "Open loan detail" from Screen. "Reset to defaults" clears every change on the open loan. Reproduced Nick's case in AppTest: after a -$1.2M NOI override on another loan, 3 Park Avenue opens on $5.3M NOI, max loan $27.2M, gap $156.3M, no changes box.
- Negative max loan (22 ranked loans, negative cash flow) shows "$0.0M, cash flow can't support any debt" on the result card, in the comparison table and in the PDF (rgr/export.py `max_loan_text`, `card_cells`). Engine values unchanged.
- New order: Result (answer sentence, bordered card with the largest numbers on the page, gap red or green "Refinances", break-even explanation line, flag chips with reasons, list of your changes); Existing loan (two-column summary; full field/source table and pieces in "Full loan details and sources"); Refinance assumptions (structure, amortization, NOI growth and history, "New loan: ..." line, typical-lender toggle, Reset to defaults, Overrides collapsed); one "Default vs your changes" table (columns Default, Your changes, Flat NOI stress) only when something changed, else one Flat NOI stress caption; Details (Step by step, Scenarios, Download expanders). Plain-English labels for every change (no raw field names).
- Answer sentence (rgr/export.py `answer_sentence`): for DSCR-bound loans it quotes today's coverage (current NCF / current debt service, same figure as hidden stress), e.g. 3 Park Avenue "today's cash flow covers 0.36x of debt service (a new lender needs 1.42x)"; debt-yield and LTV versions quote NOI / balloon and balloon / implied value.
- No engine or screen numbers changed (no data or results file touched). Tests: tests/test_loan_detail_layout.py (5) plus updated Loan detail tests; 82 pass, ruff clean.

## Max loan floor and gap cap (Nick approved, 2026-12-06)
- rgr/engine.py `max_loan`: each sizing test and the max loan are floored at $0; when all are $0 or less the binding test reads "None: cash flow can't support any debt" (engine.NO_DEBT), gap = balloon, gap % = 100%. Break-even note: "Cash flow can't support any debt; no rate closes the gap". Flows through the engine to results files, Screen, Home, Market view, CSV, PDF, Private loan, both NOI bases and the median-hurdle toggle (checked all four basis/hurdle combinations: min max loan $0, max gap % 100%, 22 no-debt loans). Methods sizing line updated.
- Re-ran results. Latest: Projected 3,551 loans with a gap, total $32.92bn (was $33.03bn, -$106.9M); Flat 3,952 loans, $33.37bn (was $33.48bn, -$111.7M). Loan counts unchanged; only the 22 negative-cash-flow ranked loans moved. 2023 snapshot: -$46.3M flat, -$48.2M projected (14 loans).
- Backtest unchanged: outputs/qa/backtest.md byte-identical; flags, outcomes and bands identical (flag is gap > 0; those loans stay above 0).
- base_case.md, projected_noi.md and all five deliverables drafts updated ($32.9bn, $33.4bn, $9.6bn by 2028; binding DSCR 3,328 / LTV 197 / debt yield 4 / no debt 22). 83 tests pass, ruff clean.

## Loan detail: typical-lender toggle fix, User Override Scenario table (Nick, 2026-12-06)
- Bug: override boxes kept their first value in session state, so after the Typical lender toggle (or a structure change that moves the spread) flipped, the old lender-limit hurdles were fed back as overrides and cancelled it. Fix (app/pages/2_Loan_detail.py `ovr`): each override box shows the current default until the user edits it (on_change marks it touched); only touched boxes can override. Toggle on with no overrides now gives the median-hurdle result and the boxes and "New loan" line show the median hurdles; toggling back restores the default; a user-edited box survives the toggle. Example: first DSCR-bound loan with a gap, Refinances at the limit (DSCR 1.25x / DY 7.9% / LTV 72%) -> $68.7M gap with the typical lender (1.37x / 10.3% / 63%).
- "Your changes" renamed "User Override Scenario" (info box, table, captions; Private loan and PDF had no such label). "Rate shift (bp)" renamed "Rate shock (bp)" with help text.
- Comparison table now lists assumptions (structure, hurdle basis, DSCR, DY, LTV, cap, spread, all-in, closing costs, rate shock, NOI growth, today's NOI, test date) above the results; overridden assumption cells in User Override Scenario are bold on a light background, caption "Highlighted = overridden". Rendered with st.table (st.dataframe ignores bold from a pandas Styler).
- No screen numbers changed (no engine or data file touched). 85 tests pass, ruff clean.

## Loan detail round: scenario header, whole-loan fields, full-IO pari passu balance (Nick, 2026-12-06)
- Item 4 (real error, numbers changed): 3 Park Avenue's whole loan came out $183.13M vs $182.0M of public pieces. Cause: the whole-loan debt service is a 5.9-month (Jan-Jun 2026) figure annualized by 12 / months, while the period's interest runs on actual days, so it reads about 0.62% high; the ratio method carries that into the balance. Not a companion note (pieces at original amounts, $34M + $88M + $60M). Of 281 full-IO ratio-method loans 0-2% above their pieces, 275 had partial-year annualization (median +0.62%); the 6 full-year ones were about 0%. Fix (rgr/normalize.py `reconcile_groups`): when every piece is full IO and the ratio view is under 2% above the public pieces, whole loan = sum of the pieces (labeled). Applied group-wide (first pass applied it per piece and the Stage 1 gate caught 'whole balance identical across group' failing; fixed, gate passes again).
  - Latest: 270 loans (241 ranked), whole balance -$154.1M. Projected 3,551 -> 3,549 loans with a gap, $32.92bn -> $32.85bn (-$74.2M); Flat 3,952 -> 3,952, $33.37bn -> $33.29bn (-$79.3M). By end-2028: 938 loans, $9.6bn. Dec 2023: 161 loans; -$39.9M projected, -$40.5M flat.
  - Calibration: latest unchanged; Dec 2023 mixed-use DY floor 9.258% -> 9.263%.
  - Backtest: projected basis unchanged. Flat basis: one Dec 2023 loan with a bad outcome lost its gap, so flat lift 2.06x -> 2.04x (all observed), 1.77x -> 1.73x (matured), recall 58.5% -> 58.2%. Reported as is, not tuned.
  - base_case.md, projected_noi.md, stage1_data.md, backtest.md and all five drafts updated (3,549 (42%), $32.8bn, $132.7bn, 938, $33.3bn, DSCR 3,326, flat matured 48.0% vs 27.8%).
- Item 3: "Original balance" was one piece's originalLoanAmount ($88.0M for 3 Park). Now "Original whole-loan balance" = sum of public pieces' original amounts ($182.0M), pieces table shows each piece's original and current amount, and a "Companion note not in a public deal" row and caption appear when the whole loan exceeds the public pieces. Added NOI / NCF / DSCR when the loan was made (Schedule AL securitization fields with financials date). Other panel fields checked: coupon, dates, terms, status and DSCRs are loan-level; NOI/NCF are the harmonized whole-loan view. New result columns: pieces_orig, whole_orig_amt, dscr_sec_noi, fin_sec_date (no numbers changed by adding them).
- Items 1-2: header "Results - Default Scenario Shown" / "Results - User Override Scenario Shown"; scenario line and muted sizing line under it (3 Park text matches Nick's spec exactly); blue banner removed. Comparison columns Default / Flat NOI stress / User Override Scenario; Flat NOI stress = Default scenario with NOI held flat.
- 90 tests pass, ruff clean.

## Small round: header text, special servicing line (Nick, 2026-12-06)
- Result header now "Results - Default Scenario" / "Results - User Override Scenario" (no "Shown"); the PDF carries the same header and scenario line under the title.
- Loan detail: under the flag chips, "Special servicing history: transferred YYYY-MM-DD, returned YYYY-MM-DD" (or "still with the special servicer") when the loan has a transfer date (734 loans in the latest results); also on the PDF. 3 Park Avenue: transferred 2024-09-12, returned 2026-07-08. rgr/export.py `ss_history`.
- Found and fixed: the PDF font (latin-1) silently dropped the minus sign and arrow, so a -0.98%/yr growth would have printed as 0.98%/yr; now written as "-" and "->". Test added.
- No numbers changed. 92 tests pass, ruff clean.

## Partial-IO fix and payment step-up flag (Nick, 2026-12-06)
- Scope: loans still interest-only whose amortization starts before the test date (143 ranked, $3.49bn; 445 ranked in Dec 2023). Post-IO DSCR = NCF / (whole balance x 12 x PMT(rate/12, remaining amortization)). rgr/flags.py.
- Hidden stress now fires when the loan is current and the lower of today's DSCR and the post-IO DSCR is below the cutoff; reason line "DSCR X.XXx on today's interest-only payment, Y.YYx once amortization starts on YYYY-MM" for those loans. Ranked hidden stress 389 -> 394 (latest), 246 -> 262 (Dec 2023).
- Backtest hidden-stress line (all observed): flagged 244 -> 260; went bad 22.5% -> 22.7% flagged vs 5.6% unflagged; lift 3.99x -> 4.05x; share of bad loans caught 12.9% -> 13.8%. Matured-loan line unchanged (70.0% vs 33.3%, 2.1x, 6.6%).
- Payment step-up (context): gray chip and reason line on Loan detail, in the Screen's "Must carry flags" list (and the AI query filter schema); not in the backtest headline. 143 ranked loans (plus 4 distressed); 8 fall below 1.0x after the step-up (3 of them already below today). Median payment rise 15%.
- Refi-gap numbers unchanged: every gap, max loan, balloon, band and break-even column identical; base_case.md unchanged. Drafts updated (hidden stress 22.7%, 4.1x, 14% caught) and Methods note. 95 tests pass, ruff clean.

## Display fixes: blank cells, <1.00x (Nick, 2026-12-06)
- Blank cells showed "None" (e.g. AMF Portfolio City/State on Screen): pandas 3 stores text as 'str', not object, so app/ui.py `blank` skipped it. Now every table blanks missing text; CSV already wrote blanks (tested). Loan detail name line no longer prints "nan" for a missing city, state or zip.
- DSCRs below 1.00 that round to 1.00 show "<1.00x" (rgr/flags.py `fmt_x`): flag reasons (hidden stress, step-up, NOI at risk), answer sentence, Existing loan panel, Private loan. 2481 Crotona Avenue: "DSCR 1.14x on today's interest-only payment, <1.00x once amortization starts on 2028-02". Reason texts also now always show two decimals (0.60x, not 0.6x).
- No numbers changed: re-ran results and backtest; only the why_ text columns differ; QA reports unchanged. 99 tests pass, ruff clean.

## Fix round 2026-12-07 (FIXES_2026-12-07.md, all 26 approved by Nick)
### Group A: data correctness (commit 11ec10b)
- Excluded: property name/address "Defeased" (509 loans; 485 were ranked, $5.6bn of balloons; 10 spot-checked in the raw XML), $0 balloon at the test date (5 more). Companion A/E pieces: not double counted (0 duplicate pieces); property identity now taken from a sibling piece. Multi-state portfolios show "Multiple" (261). Full before/after: outputs/qa/rerun_2026-12-07.md.
- Headline: ranked 8,351 -> 7,861; Projected 3,549 -> 3,419 loans with a gap, $32.84bn -> $32.50bn; Flat 3,952 -> 3,811, $33.29bn -> $32.93bn; by end-2028 (Projected) 938 / $9.60bn -> 852 / $9.39bn; hidden stress today 394 -> 382. 3 Park unchanged ($155.2M / $154.7M). Calibration still 902 loans.
- Backtest all observed: hidden stress 3.98x (was 4.05x), refi gap projected 2.27x (2.33x), flat 1.98x (2.04x). Passed test date: 307 -> 269 loans; projected refi gap 1.56x (1.81x), flat 1.48x (1.73x): 38 matured defeased loans had all paid off cleanly and were padding the unflagged group.
- Also fixed scripts/qa_stage2.py (crashed since 12/6 on a duplicated payments_made column).

### Group B: demo-critical bugs (commit 92d7fd8)
- Loan detail Default is always Projected, whatever the sidebar says (3 Park Default $155.2M; Flat stress caption $154.7M).
- Private loan rebuilt as one form: one Run click commits every value; "Still needed: ..." list on Run (the Run button stays clickable and validates, because a form's submit button can't be disabled from the values inside it); Reset all; a new extraction clears every field; NOI basis labels T-12 actual / In-place / Year 1 pro forma; PDF only; "No property or loan data found" message; comma money inputs; sources say "entered" or document and page; plain tenant table; NOI at risk off for multifamily, hotel and storage.
- Break-even: n/a when debt yield or LTV caps the loan below the balloon at any rate (2,632 loans on the flat basis), with the rate below which DSCR stops binding ("No rate closes the gap. Below about 4.9%, debt yield and LTV cap the loan at $45.2M" for 3 Park).
- Also on the Private page: sizing mode when there is no loan (Community bank up to $1M at 1.25x / 75%; Fannie small loan for multifamily $1M-$9M at 1.25x / 80%; CMBS calibrated by type, state and size band above that); reserve fallback to the type's median NCF / NOI; all-in rate override; surplus display. Kenilworth: $657,946 at 6.5%, DSCR binds, community bank.
### Group C: new features (commit b56caae)
- CMBS market view: maturity wall in two colors (refi gap / covered by a new loan) with flag chips that narrow it and one-line definitions; heatmap with origination year across and coupon down, boxes under 5 loans blank, 5-9 marked n<10, loans above the 99th-percentile balloon ($340M, 78 loans, $61.9bn) left out of the heatmap only; Market (metro) filter (26 metros with 50+ ranked loans) on Market view, Screen and the CSV.
- Tenant rollover page moved to _to_delete/7_Tenant_rollover.py (not committed: _to_delete is gitignored); top 3 tenants stay on Loan detail with "some may have renewed".
- All-in rate override on Loan detail. CSV: summary by default (glossary headers, whole dollars, one decimal, first line with as-of, NOI basis, hurdle basis and filters), plus "Download full data" and a field dictionary; rollover columns dropped.
- Found and fixed: the NOI basis picked on Home reset to Projected on the Screen (pre-existing).
### Group D: wording (commit 5144591)
- rgr/terms.py glossary used across pages, PDF and CSV and listed on Methods; "anticipated repayment date" spelled out; no "snapshot", "Vault", "outputs/qa", "bad rate" or "hits" in user-facing text (test `test_no_banned_words_in_user_facing_text` scans every page, 20 PDFs, the CSV header and the stored reason lines); reason lines in plain words; Backtest page rebuilt from the data with the new headers, a how-to-read line and a plain sentence; page renamed CMBS market view (file 3_CMBS_market_view.py); scope line on Home, Screen and Market view; negative gap shown as $0 plus surplus on Screen, Loan detail and CSV; Methods rewritten per fix 23 a-j. rgr/defaults_sources.md: Vault references removed (the Scotsman row keeps its original URL; the Chatham quote was dropped because its original URL wasn't verified).
- Re-ran 03_normalize (both dates), 05_results, 06_backtest, qa_stage1: counts, headline and backtest unchanged. 112 tests pass, ruff clean (incl. AppTest runs of the Loan detail all-in box, the market filter and every flag chip, and a banned-word scan after Loan detail overrides and both Private runs). README and the deliverable drafts carry the new numbers.

## Fix round 2 2026-12-07 (build brief 'fix list, round 2': 27a-f, 28-31, 32, 32b)
- Group 1 (738c466, e929b11): heatmap keeps every loan, balloon weight capped at the 99th percentile ($340M), hover shows true dollars and count; Loan detail opens on 3 Park; money under $1M in thousands, sign before $; stale value n/a when NOI is negative; backtest bars in band order; 'share of square feet'.
- Group 2 (a34dc2d): Home 'Start here' cards; new Private loan intro.
- Groups 3-4 (85bb9c7): Private loan recomputes from saved inputs, so the NOI selector and every override re-run without another click. NOI selector lists every NOI found with document and page (default T-12 > in-place > pro forma; pro forma still needs acceptance); prompt asks for one NOI per statement column. 'Loan assumptions used' table and Overrides expander with Reset on both sizing and refi modes, Default vs User Override table. Overrides code moved from Loan detail into app/ui.py and shared. Sizing mode now runs on the refi engine: bank default 5-year fixed / 30-year (assumption, labeled), agency and CMBS 10-year fixed / 30-year; floating structures use the bridge spreads and hurdles. New amortization choice: 25-year; new override: interest-only months.
- Engine bug found and fixed: 'no debt-yield test' (Agency structure, or 0% typed) sized every loan at $0. Stored results identical after re-running 05_results for both dates (the 58 / 61 rows with no DY test are insufficient-data loans, never sized).
- Kenilworth (in-place NOI $64,180, NCF $62,380): default bank 5-year fixed $673K; 10-year fixed / 30-year $661K; 3-year floating bridge $693K; 10-year fixed IO $744K (LTV binds). 118 tests pass, ruff clean.

## Fix round 3 2026-12-07 (build brief fix 33 a-f)
- a97fafd (33a-c): picking an (IO) structure sets Amortization to interest-only; leaving it restores the default. Bridge / floating structures show tier 'Bridge lender' with bridge sources. Loan assumptions table cites the source of each value actually used (bank: 1.45% Northmarq assumption, bank-practice 1.25x / 75%, DY not tested; agency: Fannie; CMBS: conduit cohort; bridge: Piccard LTV / DY, conduit DSCR, SOFR forward curve). One index label, 'N-year forward Treasury'.
- 33d-f: heatmap boxes with 5-9 loans gray (2021 / 5-6% at 37% is one); Home numbers first, NOI toggle in the sidebar, one line for as-of / basis / scope; extraction quotes the sentence naming the property type.
- Kenilworth (in-place NOI $64,180): 5-year fixed $673K (bank default); 10-year fixed $661K; 3-year floating bridge (IO) $693K (Bridge lender, 7.28%); 10-year fixed IO $744K (LTV binds). 120 tests pass, ruff clean.

## Fix round 4 2026-12-08 (build brief fix 34 a-d)
- 34a: co-ops excluded by name (co-op, coop, cooperative, owners corp, tenants corp), reason "co-op (excluded like code CH)": River House Coop, 360 East 72nd Street Co-op, Southgate Owners Corp, Oakwood North and South Owners Corp., Tudor Arms Coop (3 of them in the Dec 2023 set). Re-ran 03 (both), 05 (both), 06, qa_stage1: all gates PASS. New headline: ranked 7,856; projected 3,416 loans with a gap, $32.45bn (shows $32.5bn), $130.8bn of balloons, 852 / $9.4bn by end-2028; flat 3,808 / $32.88bn; hidden stress 380; DSCR binds on 3,196. Backtest hidden stress 252 flagged, 23.4%, 4.02x. Before/after in outputs/qa/rerun_2026-12-07.md. README and deliverable drafts updated (drafts are gitignored, on disk only).
- 34b: if no sentence names the property type, the prompt asks the model to infer it from the rent roll / unit mix; if it still comes back blank, units with no commercial tenants read as MF. Either way labeled "Inferred from rent roll (estimated; confirm)".
- 34c: Screen question box is no longer a form; Enter runs it like Apply.
- 34d: heatmap labels 15 pt, chart taller.
- 123 tests pass, ruff clean.

## Fix round 5 2026-12-08 (build brief fix 35, display only, no numbers changed)
- Heatmap: labels on dark boxes are white (box past 55% of the color scale; e.g. 2019-2022 at <3% and 3-4% coupons). Boxes with 5-9 loans read "37%*" with "* 5-9 loans" in the caption below.
- Market view: NOI toggle moved to the sidebar; as-of date, NOI basis and scope in one line under the title, like Home.
- 123 tests pass, ruff clean. Committed locally, not pushed.

## Fix round 6 2026-12-08 (fixes 37, 38)
- 37: Loan detail shows "Original balance, public pieces" and, when a companion note exists, "Original whole loan (estimated)" (111 River Street $77.5M / $153.8M). Engine unchanged.
- 38: blank origination dates backfilled (sibling piece, another filing, maturity minus term; never after the first payment), `orig_date_source` column, "(estimated)" on Loan detail. 92 -> 0 missing; headline numbers and every gap unchanged; 6 heatmap cells gain loans; Dec 2023 refi gap (flat) lift 1.98x -> 2.0x. Details in outputs/qa/rerun_2026-12-07.md. 127 tests pass, ruff clean.

## Fix round 7 2026-12-08 (fix 39, headline-material)
- Pari passu whole loan = piece original x (NCF / DSCR at securitization) / piece payment at origination x paydown; old recent-debt-service method only as fallback; floor at public pieces; cap 80% of securitization value; method in whole_bal_method. Loan detail and Methods say "senior pari passu notes; subordinate B-notes and mezzanine are not in public data and may add to the balloon".
- Projected gap $32.45bn / 3,416 loans -> $20.66bn / 3,341; flat $32.88bn / 3,808 -> $21.14bn / 3,726; by end-2028 $9.39bn -> $4.91bn; hidden stress 380 -> 379. Backtest refi gap lift 2.27x -> 2.13x (projected), 2.0x -> 1.82x (flat). Full table in outputs/qa/rerun_2026-12-07.md. 129 tests pass, ruff clean.

## Fix round 8 2026-12-08 (fix 40 a-x, 12/8 full audit; FIXES_2026-12-08.md)
- Correctness (rgr/normalize.py unless noted):
  - a: no whole-loan scale-up without securitization NCF / DSCR. Those loans use the public pieces. Where the servicer's debt service implies notes outside the public deals, the loan goes to insufficient data (79 loans, incl. Rogers Embassy Suites and MGM Grand).
  - c: new link keys in group_keys (name + origination + same maturity or same coupon) join Orlando Office Portfolio, 636 11th Ave, Centre 425 Bellevue, 55 Prospect Street and THE MC.
  - d: noi_source names the NOI at securitization (rgr/growth.py).
  - e: test date before the data date = distressed tab, "payoff not yet reported" (8 ranked loans).
  - g: original_amount uses the balance at securitization where the filing has an allocated amount.
  - h: original_rate reads 100x-small coupons as percent.
  - i: implied_whole_ds now comes from the same filing as the NCF. Park West Village is back on hidden stress; 48 false flags are off, and each new DSCR equals the servicer's reported DSCR.
  - Also: ties in the view choice now go to the largest piece (they had depended on row order).
- Display:
  - b: senior-notes label and Methods.
  - f: Private loan K/M/bn amounts and input checks (rgr/private.py parse_amount, input_problems).
  - j: stale-value text without an appraisal.
  - k: "test can't run" for no-NOI loans.
  - l, q, r: "Name not reported", spelled-out types, "(portfolio, N properties)" (rgr/terms.py display_name, type_name; app/ui.py labels).
  - m: "1 month".
  - n: no "-0.0%" / "-0.00x".
  - o: $M to 1 decimal everywhere; Screen $bn to 1 decimal; "$0".
  - p: commas in counts.
  - s: title case for ALL-CAPS names (applied in 05_results).
  - t: gap % to one decimal in the answer sentence.
  - u: "fully amortizes" band removed.
  - v: Clear question filters empties the box.
  - w: not reproduced (noi_basis was documented); added 8 field entries.
  - x: tenant junk cleaned.
- Headline (projected): 3,341 / $20.66bn -> 3,314 / $19.95bn. Flat: 3,726 / $21.14bn -> 3,691 / $20.45bn. Hidden stress 379 -> 331. By end-2028: 834 / $4.91bn -> 822 / $4.81bn.
- Backtest: refi gap projected 2.13x -> 2.20x, flat 1.82x -> 1.87x, hidden stress 4.02x -> 3.88x. The refi-gap rise is the population (80 loans left the observed set; old flags on the surviving loans already give 2.19x), not a better flag; say so if the pitch quotes the change.
- Details and top 10: outputs/qa/rerun_2026-12-08.md. 153 tests pass (24 new in tests/test_fixes_1208.py), ruff clean, all Stage 1 gates PASS.

## Fix 41 2026-12-08
- (a) terms.months returns 'not found' for a blank; Loan detail labels an assumed 360-month amortization instead of crashing (640 5th Avenue) or calling it interest-only. (b) 48 loans whose test date passed before the report read 'matured on D, before the R report'. (c) Result card numbers scale with the window (clamp 1.1-2.1rem) and never wrap. 158 tests pass (5 new in tests/test_fixes_1208b.py).

## Needs Nick
- 39 amortizing loans have a blank or zero amortization term in the filing and are sized on an assumed 360 months (labeled on Loan detail). 640 5th Avenue's filed payment ($454,323/month on $69.6M at 6.129%) implies 300 months, so its balloon is $298.8M where 25-year amortization gives $292.9M; it refinances with a $159.2M surplus either way. Inferring the term from the filed payment for all 39 is a possible fix 42; not done.
- Presentation script docx: update 7,861 -> 7,856, 3,419 -> 3,416, 3,811 -> 3,808, hidden stress 382 -> 380 if quoted ($32.5bn / $32.9bn unchanged).
- SSA Austin (BBCMS 2021-C10 #51): filed maturity 2034-06-06 contradicts first payment 2021-08-01 on a 120-month term; test date uses the filed maturity. Check the servicer report if it matters.
- HEADLINE CHANGED (fixes 39, 40): pitch, deck and the drafts in deliverables/ still say $32.5bn / 3,416 / $9.4bn by 2028 / 2.27x. Now: $19.9bn (Home shows $19.9bn) / 3,314 / $4.8bn by 2028 / 2.20x refi-gap lift; hidden stress 331, 3.88x. 111 River Street no longer has a gap, and Rogers Embassy Suites (the old #1) is now insufficient data; don't demo either as a gap.
- Pitch wording for 40b (not added to the drafts): "The headline counts the senior notes that trade in public CMBS. B-notes and mezzanine aren't in public data, so for A/B loans like the GM Building ($1.47bn of A-notes in a $2.3bn mortgage) the gap is a floor."
- MGM Grand is now in the insufficient-data tab (fix 40a): public pieces $932.0M, but the servicer's debt service implies about $2,842M and no piece reports a usable securitization DSCR. If you want it ranked, the prospectus whole-loan size would settle it.
- 245 Park Avenue: the CSAIL 2017-CX9 row ("DEFEASED 245 Park Avenue", $54M) is a separate excluded loan, not grouped with the DBJPM piece. Probably correct (defeased note), not checked.
- Push round 8 (rounds 5-7 pushed 12/8): `cd "/Users/nickunruh/Desktop/CRE AI F2026/Refi Gap Radar" && git push origin main`, then reboot the app on Streamlit Cloud (rgr/ changed).
- Kenilworth's sizing headline changed: $658K -> $673K by default, because the bank tier now defaults to a 5-year fixed per the brief. 10-year fixed gives $661K. Update the pitch script if it quotes $658K.
- The live extraction on Kenilworth returned only the in-place NOI; the prompt now asks for every column, but re-run it with a key to confirm $81,217 appears.
- Your pitch script docx (deliverables/Refi_Gap_Radar_Pitch_Script.docx) still has the old flat headline if it quotes numbers; the markdown drafts are updated.
- Test the AI features with a key (RGR_ANTHROPIC_KEY was not set this session): extraction now asks for asking price and the NOI kind (T-12 / in-place / Year 1 pro forma), so run one OM and one T-12 before the demo.
- Scope check: every trust holds at least 4 loans, but Benchmark 2020-IG1 (4 large investment-grade loans) and the two multifamily-only trusts (D2-Natixis Multifamily, JPMF1 Multifamily) are not classic conduits; Methods says 'conduit shelves such as ...'. Say if you want them labeled or dropped.
- My choices in the fix round, change any: sizing-mode size bands (under $10M, $10-25M, $25-75M, $75M+); bank and agency rate = spot 10-year + 1.45% (agency spread midpoint), an assumption; agency LTV 80% (75% for cash-out, noted only); agency tier capped at $9M; IO months prefilled 0 on the Private form; 5 ranked loans still hold $54.7M of defeased sub-notes inside a live loan (left in).
- Your pitch script docx: re-check any numbers against outputs/qa/rerun_2026-12-07.md (ranked 7,861; 3,419 with a gap; $32.5bn; 852 / $9.4bn by end-2028; hidden stress 382).
- Two rule choices are mine. (a) The annualization test compares revenue first and falls back to NOI; NOI alone would decide 140 ranked loans differently (45 of them now in hidden stress). (b) With no securitization income to compare, income is annualized by period; 41 ranked loans fall here (601 Lexington is one, and its sibling deals confirm the reading). Say if you want either changed.
- The blank-cell fix is tested on the table formatter and the pages open in AppTest, but I did not look at it in a browser.
- Confirm the late-payoff rule above (payoff > 31 days after the test date = bad); after the spot-check fixes the sensitivity is 1.74x vs 2.04x.
- Shoppes at Dadeland: the evidence says its six-month dates hold annual figures, so it stays in hidden stress (0.94x). Check the servicer report if you show it in the demo.
- Lodging DY review band 9-16% is my choice around the two cited figures; change it in scripts/qa_stage2.py TYPE_RANGES if you want a different band.
- Read the deliverable drafts in your own voice (your voice files sit outside this folder, so I did not read them). The proposal's cost example (200 documents and 2,000 queries a month, about $40) is my illustration; adjust the volumes.
- Year built conflict in the test OM (1900 on p6, 1885 on p27) has no field in the extraction schema; add one if you want it.
- Publish (I did not push or deploy). From the project folder:
  1. Create the empty repo on GitHub: https://github.com/new, owner nickunruh12, name `refi-gap-radar`, Public, no README / .gitignore / license (the folder already has them). Or with the GitHub CLI: `gh repo create nickunruh12/refi-gap-radar --public --source . --remote origin`.
  2. If you used the website: `git remote add origin https://github.com/nickunruh12/refi-gap-radar.git`
  3. `git branch -M main && git push -u origin main` (about 25 MB of parquet files; each is under 50 MB).
  4. Go to https://share.streamlit.io, "Create app", pick the repo, branch `main`, main file `app/Home.py`. Under Advanced settings choose the newest Python offered (3.12 or later; the pins need 3.11+) and paste the secret: `ANTHROPIC_API_KEY = "your-key"`. Deploy.
  5. Open the app link, check Home and the Screen load, then try one query in the query box.
- CBRE Q3 2026 commercial LTV: Methods now shows both (press release 64.3%, report 59.3%) with a conflict note (fix 23f).
