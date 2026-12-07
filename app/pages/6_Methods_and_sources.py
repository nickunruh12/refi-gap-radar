"""Screen 6: every default with its source and as-of date."""
import pandas as pd
import streamlit as st
import ui

from rgr.flags import CUTOFF_LABELS, CUTOFFS

ui.header("Methods and sources")
st.markdown("""
**Universe.** Latest Schedule AL (EX-102) asset-level filing for each CMBS trust in the SEC EDGAR full index, 2026 Q3-Q4. Pari passu pieces are combined into one row per loan; whole-loan balance = piece balance x (whole debt service / piece debt service). Excluded: full defeasance (code X), defeased collateral (SE), co-ops (CH). Already distressed loans (payment status 1-6, open special servicing, modified, matured or past ARD unpaid) are a separate bucket.

**Test date.** Maturity; ARD loans test at the ARD only; a later post-modification maturity replaces maturity.

**Balloon.** Current balance run forward through remaining IO, then level amortization, to the test date: B_p = B((1+i)^N - (1+i)^p)/((1+i)^N - 1).

**NOI and NCF.** Most recent reported figures, annualized by period months. A figure reported as exactly 0 is read as not reported (filers write 0 for blanks); a loan with no nonzero NOI goes to the insufficient-data tab. Some filers report annual figures with partial-period dates: debt service is read as annual when it matches the payment x 12, and income only when, in addition, income read as annual is closer to the securitization figure than income annualized by the period (outputs/qa/annualization_audit.md). Each loan page names the reading used. If the latest financials end more than 12 months before the snapshot, NOI is grown at the median same-store growth measured in the filings (type x CBSA, else type x state, else type), labeled "estimated".

**NOI basis (toggle on Home, Screen and Market view; Loan detail shows both).** Projected (historical growth), the default: today's NOI grown from the snapshot to the test date at the historical same-store NOI growth for the loan's type and metro (median of recent NOI over securitization NOI, type x CBSA with at least 10 loans, else type x state, else type national), winsorized at the 5th / 95th percentile within property type; NCF moves with NOI (the loan's own NCF / NOI ratio). Negative growth is kept. History, not a forecast, labeled estimated. Flat (stress): today's NOI and NCF held flat to the test date, the stress case. The growth tables use only loans in the screen's scope: co-ops (CH), defeased Treasury collateral (SE) and fully defeased loans are left out. Growth is measured against the NOI underwritten at securitization, which tends to be optimistic, so measured growth is biased down (conservative). Hidden stress, stale value and NOI at risk use today's numbers on both bases; only refi-gap results change. Backtest of both bases: outputs/qa/backtest.md; growth rates by type: outputs/qa/projected_noi.md.

**Rates.** Fixed: forward Treasury for the new term starting at the test date, from the FRED curve of 2026-12-01 (yields converted from semiannual bond-equivalent to monthly-pay). Floating: average of the A.CRE SOFR forward curve (2026-12-02, smoothed with a 6-month moving average) over the new term. Plus a spread from a fixed table (property type x structure). Forward rates are market-implied, not forecasts.

**Sizing.** Max loan = min(NCF / (DSCR_min x k), NOI / DY_min, LTV_max x NOI / cap). Gap = balloon - max loan x (1 - 1.5% closing costs). Max loan is floored at zero: when cash flow is negative the loan is labeled "cash flow can't support any debt" and the gap equals the balloon (100%). Break-even rate solves DSCR loan net of costs = balloon.

**Hurdles.** Calibrated on loans originated in the 12 months before the snapshot: DSCR and debt yield at the 10th percentile and LTV at the 90th percentile (the lender's limit, not the average loan); spreads and cap rates at the median. Types with fewer than 20 loans use all-property values (labeled). The toggle "Typical lender (median hurdles)" on Screen and Loan detail swaps in the medians.

**Lodging debt yield.** The calibrated lodging minimum debt yield (13.4%) is kept, and the review range for lodging is 9-16% instead of the 6-12% used for other types, because hotel lenders size to higher debt yields: CRED iQ puts the balance-weighted debt yield of hotel CMBS loans at about 14.3% (globest.com, 2026-04-29) and Trepp reports a 2026 lodging debt yield of 12.69% (scotsmanguide.com, Jul 2026).

**LTV cross-check.** The calibrated maximum LTV is used. CBRE's Q3 2026 commercial LTV of 64.3% (CBRE press release, 2026-11-09) is shown as a cross-check only: CBRE reports an average LTV of loans it closed, while the calibrated figure is a maximum (90th percentile), so ours should sit above it.
""")
st.subheader("Flag cutoffs (overridable in Loan detail, under Overrides)")
ui.dataframe(pd.DataFrame({"Cutoff": [CUTOFF_LABELS[k] for k in CUTOFFS],
                           "Default": [f"{v:.2f}x" if "dscr" in k else f"{v:.0%}" for k, v in CUTOFFS.items()]}), hide_index=True)
st.caption("Set by Nick Unruh, 2026-12-03. Hidden stress uses NCF over current whole-loan debt service; for loans still interest-only whose amortization starts before the test date, it uses the lower of that and NCF over the scheduled P&I (whole balance x 12 x PMT(rate/12, amortization term)), Nick 2026-12-06. Payment step-up (context, not in the backtest headline) marks those loans. NOI at risk applies the largest tenant's SF share of NRA to gross revenue, before downtime, TI and LC. "
           "Rollover (top-3 tenant expiring in the 24 months before the test date) is shown as context on the Tenant rollover screen, not as a flag: it did not predict outcomes in the backtest.")
st.subheader("Calibrated hurdles (loans originated 2025-12-01 to 2026-12-01)")
cal = ui.calibration().copy()
show = cal[["ctype", "n", "dscr_min", "dy_min", "ltv_max", "dscr_median", "dy_median", "ltv_median", "spread", "cap", "source"]].copy()
for c in ["dy_min", "ltv_max", "dy_median", "ltv_median", "spread", "cap"]:
    show[c] = (show[c] * 100).round(2)
ui.dataframe(show.rename(columns={"ctype": "Type", "n": "Loans", "dscr_min": "DSCR min (x)", "dy_min": "DY min (%)", "ltv_max": "LTV max (%)",
                                  "dscr_median": "DSCR median", "dy_median": "DY median (%)", "ltv_median": "LTV median (%)",
                                  "spread": "Spread (%)", "cap": "Cap rate (%)", "source": "Source"}), hide_index=True, width="stretch")
st.caption("Full calibration report with N per metric and the CBRE / Trepp cross-checks: outputs/qa/calibration.md.")
st.subheader("Public defaults not calibrated from the filings")
st.markdown((ui.ROOT / "rgr/defaults_sources.md").read_text().split("\n", 1)[1])
st.subheader("Other sources")
st.markdown("""
- SEC EDGAR ABS-EE filings, EX-102 asset data, and the EDGAR ABS XML Technical Specification v1.4 (code meanings).
- FRED: DGS1, DGS2, DGS3, DGS5, DGS7, DGS10, DGS20, DGS30 and SOFR, observation 2026-12-01 (and 2023-12-29 for the backtest).
- A.CRE SOFR forward curve snapshot 2026-12-02 (121 monthly points).
- Zip to CBSA: Census 2020 ZCTA-to-county relationship file (largest land-area overlap) and Census CBSA delineation file (2023; 2020 file for Connecticut's former counties).
""")
ui.footer()
