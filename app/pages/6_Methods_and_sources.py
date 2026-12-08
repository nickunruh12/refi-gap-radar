"""Screen 6: every default with its source and as-of date, and the glossary (fixes 16, 22, 23)."""
import pandas as pd
import streamlit as st
import ui

from rgr import private, terms
from rgr.flags import CUTOFF_LABELS, CUTOFFS, backtest_metrics

ui.header("Methods and sources")
r = ui.results()
ranked = r[r.bucket == "ranked"]
deals = pd.read_parquet(ui.ROOT / "data/processed/loans_latest.parquet", columns=["deal"]).deal.value_counts()
st.caption(terms.scope_line(ranked.balloon.sum() / 1e9) + f" Every one of the {len(deals):,} trusts in the filings used holds several "
           f"loans (at least {deals.min()}, median {deals.median():.0f}), on conduit shelves such as BANK, Benchmark, BBCMS, Wells Fargo, "
           "Morgan Stanley, JPMorgan and Citigroup; no single-asset single-borrower deal appears.")

st.subheader("Glossary")
for k, v in terms.GLOSSARY.items():
    st.markdown(f"**{k}.** {v}")

b = ui.backtest()
obs, tested = b[b.outcome != "unobserved"], b[(b.outcome != "unobserved") & b.tested]
ro, rt = backtest_metrics(obs, "f_rollover", ""), backtest_metrics(tested, "f_rollover", "")
cut = ranked.balloon.quantile(0.99)
st.subheader("Method")
st.markdown(f"""
**Universe.** Latest Schedule AL (EX-102) asset-level filing for each CMBS trust in the SEC EDGAR full index, 2026 Q3-Q4. Pari passu pieces are combined into one row per loan; whole-loan balance = piece original balance x (NCF / DSCR at securitization) / the piece's payment at origination, scaled by the pieces' paydown since; when securitization NCF or DSCR is missing, the public pieces only, and if the servicer's debt service points to notes outside the public deals the loan goes to the insufficient-data tab (its size is not in public data). Never below the public pieces, capped at 80% of the appraised value at securitization. This counts the senior pari passu notes only: B-notes and mezzanine are excluded because they are not in public data, so for A/B loans the balloon and the headline gap are a floor. Example: the GM Building counts its $1.47bn of A-notes, not the $830M of B-notes in the $2.3bn mortgage (CGCMT 2017 free writing prospectus, sec.gov). Original amounts and coupons are taken as filed, except where a filer reports one property's allocated amount below today's balance (the balance at securitization is used, labeled estimated on Loan detail) or a coupon 100x too small (read as a percent; it feeds only the linking of pieces and the spread calibration). Left out: full defeasance (code X), defeased collateral (property type SE, or a property the servicer renamed "Defeased"), co-ops (CH), and loans that fully amortize by the test date (nothing left to refinance). Distressed today (see Glossary) is a separate tab, not ranked; so are loans whose test date fell after their last report but before the data date (payoff not yet reported).

**Test date.** Maturity; loans with an {terms.ARD} test at that date only; a later post-modification maturity replaces maturity.

**Balloon.** The current balance carried forward through any remaining interest-only months and then level amortization to the test date.

**NOI and NCF.** Most recent reported figures, annualized by period months; a loan with no recent figures uses the NOI at securitization, labeled "NOI at securitization" with the date it carries. A figure reported as exactly 0 is read as not reported (filers write 0 for blanks); a loan with no nonzero NOI goes to the insufficient-data tab. Some filers report annual figures with partial-period dates: debt service is read as annual when it matches the payment x 12, and income only when, in addition, income read as annual is closer to the securitization figure. Each loan page names the reading used. If the latest financials end more than 12 months before today (data as of {ui.ASOF}), NOI is grown at the median same-store growth measured in the filings (type x metro, else type x state, else type), labeled "estimated".

**NOI basis (toggle on Home, Screen and CMBS market view; Loan detail shows both).** Projected NOI, the default: today's NOI grown to the test date at the historical same-store NOI growth for the loan's type and metro (median of recent NOI over securitization NOI, type x metro with at least 10 loans, else type x state, else type national), trimmed to the 5th-95th percentile within property type; NCF moves with NOI. Negative growth is kept. History, not a forecast, labeled estimated. Flat NOI: today's NOI and NCF held flat to the test date, the stress case. Growth is measured against the NOI underwritten at securitization, which tends to be optimistic, so measured growth is biased down (conservative). Hidden stress, stale value and NOI at risk use today's numbers on both bases; only refi-gap results change.

**Rates.** Fixed: forward Treasury for the new term starting at the test date, from the FRED curve of 2026-12-01 (yields converted from semiannual bond-equivalent to monthly-pay). Floating: average of the A.CRE SOFR forward curve (2026-12-02, smoothed with a 6-month moving average) over the new term. Plus a spread: the calibrated conduit spread by property type (table below); bridge and agency spreads from the public sources listed. Forward rates are market-implied, not forecasts. An all-in rate typed on Loan detail or Private loan replaces index + spread.

**Structures.** Conduit fixed is the default (like-for-like: same rate type, original term, same amortization or interest-only). Floating bridge applies to loans that are floating today, and to any loan when chosen on Loan detail; results are before hedging cost. Agency fixed is a multifamily-only override.

**Sizing.** Max new loan = lowest of NCF / (DSCR_min x loan constant), NOI / debt yield_min and LTV_max x value. Value for the LTV test = NOI / median cap rate, where the cap rate is the median of NOI / appraised value at securitization for loans originated in the last 12 months, by property type; +/-50 bp scenario. Refi gap = balloon - max new loan x (1 - closing costs). Closing costs 1.5% of the new loan: assumption (Nick Unruh, 2026-12-02), overridable. Max new loan is floored at zero: when cash flow is negative the result reads "{terms.NO_DEBT.lower()}" and the gap equals the balloon.

**Break-even rate.** {terms.GLOSSARY['Break-even rate']} When n/a, the tool shows the rate below which DSCR stops binding and the debt yield / LTV cap takes over.

**Hurdles.** Calibrated on loans originated in the 12 months before today: 10th percentile DSCR and debt yield (90% of recent loans had a higher one) and 90th percentile LTV (90% had a lower one). That is the edge of what lenders accepted. Spreads and cap rates use the median. Types with fewer than 20 loans use all-property values (labeled). The toggle "Typical lender (median hurdles)" on Screen and Loan detail swaps in the medians.

**Lodging debt yield.** The calibrated lodging minimum debt yield (13.4%) is kept, and the review range for lodging is 9-16% instead of the 6-12% used for other types, because hotel lenders size to higher debt yields: CRED iQ puts the balance-weighted debt yield of hotel CMBS loans at about 14.3% (globest.com, 2026-04-29) and Trepp reports a 2026 lodging debt yield of 12.69% (scotsmanguide.com, Jul 2026).

**LTV cross-check.** The calibrated maximum LTV is used. CBRE's Q3 2026 commercial LTV is shown as a cross-check only, and CBRE's two publications disagree: the press release (2026-11-09) says 64.3%, the Q3 capital markets report (2026-11-05) says 59.3%. Either way it is an average LTV of loans CBRE closed, while the calibrated figure is a maximum (90th percentile), so ours should sit above both.

**CMBS market view.** Market list = metros with {ui.MARKET_MIN}+ ranked loans; loans with no metro (no zip, or a multi-property portfolio) appear only under All markets. Heatmap: boxes with fewer than 5 loans are blank, 5-9 loans are marked n<10, and every loan is included, but a loan with a balloon above {ui.m(cut, 0)} (the 99th percentile of ranked loans) counts as {ui.m(cut, 0)} inside the box math, its gap scaled by the same factor, so one loan can't set a box's color.

**Tenant rollover (tested, then removed).** A top-3 tenant lease expiring in the 24 months before the test date was tested as a flag. It did not predict distress: {ro['hit_rate']:.1%} of flagged loans became distressed vs {ro['base_rate_unflagged']:.1%} of the rest (all loans with a known outcome), and {rt['hit_rate']:.1%} vs {rt['base_rate_unflagged']:.1%} where the test date has passed. The filings also can't show renewals, so it was removed. Loan detail still lists the top 3 tenants.
""")

st.subheader("Private loan: sizing mode (no existing loan)")
st.markdown("When no balance, coupon or maturity is entered, the tool sizes a new loan on the property today and at the chosen date, "
            "on a 30-year amortizing payment, using the lender that fits the size:")
tiers = pd.DataFrame([
    {"Lender": private.TIERS["bank"]["name"], "Applies to": "loans up to $1M", "Min DSCR": "1.25x", "Max LTV": "75%", "Min debt yield": "none",
     "Source": private.TIERS["bank"]["source"]},
    {"Lender": private.TIERS["agency"]["name"], "Applies to": "multifamily, $1M-$9M", "Min DSCR": "1.25x", "Max LTV": "80% (75% cash-out)",
     "Min debt yield": "none", "Source": private.TIERS["agency"]["source"]},
    {"Lender": private.TIERS["cmbs"]["name"], "Applies to": "everything else", "Min DSCR": "calibrated", "Max LTV": "calibrated",
     "Min debt yield": "calibrated", "Source": private.TIERS["cmbs"]["source"] + "; by property type, state and size band where 10+ loans, else national"},
])
ui.dataframe(tiers, hide_index=True, width="stretch")
st.caption("Size bands (under $10M, $10-25M, $25-75M, $75M and up) are the tool's choice. Bank and agency rates use spot 10-year "
           "Treasury + 1.45% (agency spread midpoint, northmarq.com 2026-11-29) unless an all-in rate is typed.")

st.subheader("Flag cutoffs (overridable in Loan detail, under Overrides)")
ui.dataframe(pd.DataFrame({"Cutoff": [CUTOFF_LABELS[k] for k in CUTOFFS],
                           "Default": [f"{v:.2f}x" if "dscr" in k else f"{v:.0%}" for k, v in CUTOFFS.items()]}), hide_index=True)
st.caption("Set by Nick Unruh, 2026-12-03. Hidden stress uses NCF over current whole-loan debt service; for loans still interest-only "
           "whose amortization starts before the test date, it uses the lower of that and NCF over the scheduled principal and interest "
           "(Nick Unruh, 2026-12-06). Payment step-up (context, not in the backtest headline) marks those loans. NOI at risk applies the "
           "largest tenant's share of NRA to gross revenue, before downtime, TI and leasing commissions.")
st.subheader(f"Calibrated hurdles (loans originated 2025-12-01 to {ui.ASOF})")
cal = ui.calibration().copy()
show = cal[["ctype", "n", "dscr_min", "dy_min", "ltv_max", "dscr_median", "dy_median", "ltv_median", "spread", "cap", "source"]].copy()
for c in ["dy_min", "ltv_max", "dy_median", "ltv_median", "spread", "cap"]:
    show[c] = (show[c] * 100).round(2)
ui.dataframe(show.rename(columns={"ctype": "Type", "n": "Loans", "dscr_min": "DSCR min (x)", "dy_min": "Debt yield min (%)", "ltv_max": "LTV max (%)",
                                  "dscr_median": "DSCR median", "dy_median": "Debt yield median (%)", "ltv_median": "LTV median (%)",
                                  "spread": "Spread (%)", "cap": "Cap rate (%)", "source": "Source"}), hide_index=True, width="stretch")
st.subheader("Public defaults not calibrated from the filings")
st.markdown((ui.ROOT / "rgr/defaults_sources.md").read_text().split("\n", 1)[1])
st.subheader("Other sources")
st.markdown("""
- SEC EDGAR ABS-EE filings, EX-102 asset data, and the EDGAR ABS XML Technical Specification v1.4 (code meanings).
- FRED: DGS1, DGS2, DGS3, DGS5, DGS7, DGS10, DGS20, DGS30 and SOFR, observation 2026-12-01 (and 2023-12-29 for the backtest).
- A.CRE SOFR forward curve, 2026-12-02 (121 monthly points).
- Zip to metro: Census 2020 ZCTA-to-county relationship file (largest land-area overlap) and Census CBSA delineation file (2023; 2020 file for Connecticut's former counties).
""")
ui.footer()
