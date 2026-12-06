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

## Needs Nick
- Your pitch script docx (deliverables/Refi_Gap_Radar_Pitch_Script.docx) still has the old flat headline if it quotes numbers; the markdown drafts are updated.
- Push the 2026-12-06 Loan detail commit: `git push origin main` from the project folder (the NOI-basis commits were pushed 2026-12-06).
- Two rule choices are mine. (a) The annualization test compares revenue first and falls back to NOI; NOI alone would decide 140 ranked loans differently (45 of them now in hidden stress). (b) With no securitization income to compare, income is annualized by period; 41 ranked loans fall here (601 Lexington is one, and its sibling deals confirm the reading). Say if you want either changed.
- The blank-cell fix is tested on the table formatter and the pages open in AppTest, but I did not look at it in a browser.
- Push the 2026-12-03 spot-check commits (my push was blocked by the permission prompt): `git push origin main` from the project folder. Streamlit Cloud redeploys from main.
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
- CBRE Q3 2026 commercial LTV: the report page says 59.3%, the press release 64.3%. Per your decision the app shows 64.3%; rgr/defaults_sources.md still records both.
