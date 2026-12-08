# Refi Gap Radar

Which CMBS loans cannot refinance at maturity, by how much, and why.

Refi Gap Radar tests every active public conduit CMBS loan (SEC EDGAR Schedule AL asset-level filings) against forward interest rates and today's lending standards. For each loan it computes the balloon at maturity (or anticipated repayment date), the largest new loan a lender would size today (lowest of DSCR, debt yield and LTV tests, with hurdles calibrated from the last 12 months of originations in the same filings), the gap between them, the binding test and the break-even rate. Separate flags mark rollover, hidden stress, stale value and NOI at risk if the top tenant leaves. A private-loan screen runs one loan you hold through the same engine, from uploaded documents (AI extraction, each value with page and quote) or manual entry.

NYU CRE AI final project (Nick Unruh), December 2026.

## Run it locally
```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app/Home.py
```
AI features (the Screen query box and document extraction) need an Anthropic API key: Streamlit secret `ANTHROPIC_API_KEY`, or locally the environment variable `RGR_ANTHROPIC_KEY`. Without a key the app works and says "AI key not configured".

Tests: `.venv/bin/python -m pytest -q tests/`

Lint: `.venv/bin/pip install ruff==0.17.6` (development only; not in requirements.txt, which is what Streamlit Cloud installs), then `.venv/bin/ruff check rgr app scripts tests`.

## Data sources (all public)
- SEC EDGAR ABS-EE filings, exhibit EX-102 (Schedule AL asset data); code meanings from the EDGAR ABS XML Technical Specification v1.4.
- FRED Treasury constant-maturity yields (1-30 years) and SOFR, 2026-12-01; backtest uses 2023-12-29.
- A.CRE SOFR forward curve, 2026-12-02.
- Census 2020 ZCTA-to-county relationship file and Census CBSA delineation files (zip to metro).
- Bridge, agency and reserve defaults: public web sources listed with URL and date in `rgr/defaults_sources.md` and the app's Methods screen.

No licensed data (Green Street, Moody's, CoStar, Trepp subscriptions) is used.

## Data as of
Universe: latest filing per CMBS trust in the EDGAR 2026 Q3-Q4 index (364 trusts, 12,379 unique loans; 7,861 ranked). Rates fixed as of 2026-12-01 (FRED) and 2026-12-02 (SOFR forward curve).

## Limits
- An estimate from public filings and forward curves, not a quote or investment advice. Forward rates are market-implied, not forecasts.
- Financials in Schedule AL are often stale or partial-year; stale NOI is grown at historical same-store rates and labeled "estimated".
- Floating spreads and bridge / agency terms come from public market surveys, not from the filings (no floating originations in the conduit data).
- The backtest covers loans flagged as of Dec 2023, with outcomes tracked through Nov 2026; only 276 loans reached their test date in that window, and 7 of them could not be resolved from the filings (see `outputs/qa/backtest.md` and `outputs/qa/maturity_resolution.csv`).
- Private-path NCF is before TI/LC reserves.
- Money math uses floating-point numbers (pandas float64), not decimal types, so the engine can run all 12,000+ loans at once. Rounding happens only for display. The three hand-checked loans (office IO, multifamily amortizing, retail partial IO) match the engine to the cent (`outputs/qa/hand_checks.md`), and a test pins the balloon to an independent amortization loop within $0.01.

## Layout
- `scripts/` numbered pipeline (fetch, parse, normalize, zip-to-CBSA, results, backtest) and QA report scripts.
- `rgr/` engine package: rates, calibration, engine, refi, flags, growth, cohort, private path, filters, AI calls, export.
- `app/` Streamlit app: `Home.py` and six pages.
- `data/processed/`, `data/backtest/`, `data/rates/` the files the app reads. `data/raw/` and `data/interim/` are rebuilt by the pipeline (see PROGRESS.md) and not committed.
- `outputs/qa/` stage gate reports. `tests/` pytest suite.
