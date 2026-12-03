"""Screen 6: every default with its source and as-of date."""
import streamlit as st

import ui

ui.header("Methods and sources")
st.markdown("""
**Universe.** Latest Schedule AL (EX-102) asset-level filing for each CMBS trust in the SEC EDGAR full index, 2026 Q3-Q4. Pari passu pieces are combined into one row per loan; whole-loan balance = piece balance x (whole debt service / piece debt service). Excluded: full defeasance (code X), defeased collateral (SE), co-ops (CH). Already distressed loans (payment status 1-6, open special servicing, modified, matured or past ARD unpaid) are a separate bucket.

**Test date.** Maturity; ARD loans test at the ARD only; a later post-modification maturity replaces maturity.

**Balloon.** Current balance run forward through remaining IO, then level amortization, to the test date: B_p = B((1+i)^N - (1+i)^p)/((1+i)^N - 1).

**NOI and NCF.** Most recent reported figures, annualized by period months. If the latest financials end more than 12 months before the snapshot, NOI is grown at the median same-store growth measured in the filings (type x CBSA, else type x state, else type), labeled "estimated".

**Rates.** Fixed: forward Treasury for the new term starting at the test date, from the FRED curve of 2026-12-01 (yields converted from semiannual bond-equivalent to monthly-pay). Floating: average of the A.CRE SOFR forward curve (2026-12-02, smoothed with a 6-month moving average) over the new term. Plus a spread from a fixed table (property type x structure). Forward rates are market-implied, not forecasts.

**Sizing.** Max loan = min(NCF / (DSCR_min x k), NOI / DY_min, LTV_max x NOI / cap). Gap = balloon - max loan x (1 - 1.5% closing costs). Break-even rate solves DSCR loan net of costs = balloon.

**Hurdles.** Calibrated on loans originated in the 12 months before the snapshot: DSCR and debt yield at the 10th percentile and LTV at the 90th percentile (the lender's limit, not the average loan); spreads and cap rates at the median. Types with fewer than 20 loans use all-property values (labeled).
""")
st.subheader("Calibrated hurdles (loans originated 2025-12-01 to 2026-12-01)")
cal = ui.calibration().copy()
show = cal[["ctype", "n", "dscr_min", "dy_min", "ltv_max", "dscr_median", "dy_median", "ltv_median", "spread", "cap", "source"]].copy()
for c in ["dy_min", "ltv_max", "dy_median", "ltv_median", "spread", "cap"]:
    show[c] = (show[c] * 100).round(2)
st.dataframe(show.rename(columns={"ctype": "Type", "n": "Loans", "dscr_min": "DSCR min (x)", "dy_min": "DY min (%)", "ltv_max": "LTV max (%)",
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
