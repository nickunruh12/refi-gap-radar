"""Refi Gap Radar: entry page."""
import streamlit as st
import ui

ui.header("Refi Gap Radar", "Which CMBS loans cannot refinance at maturity, by how much, and why: every public conduit loan tested against forward rates and today's lending standards.")

basis = ui.noi_basis(st)
r = ui.results(noi_basis=basis)
ranked = r[r.bucket == "ranked"]
gap = ranked[ranked.gap > 0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Loans ranked", f"{len(ranked):,}", help="Active loans with financials, outside defeasance, co-op and the distressed bucket")
c2.metric(f"With a refi gap (forward base case, {basis} NOI)", f"{len(gap):,}")
c3.metric("Total gap", f"${gap.gap.sum() / 1e9:,.1f}bn", help="Balloon minus max new loan net of 1.5% closing costs, summed over loans with a gap")
c4.metric("Balloons of gap loans", f"${gap.balloon.sum() / 1e9:,.1f}bn")
st.caption(f"Separate buckets, not ranked: {int((r.bucket == 'distressed').sum()):,} already distressed, "
           f"{int((r.bucket == 'insufficient data').sum()):,} with insufficient data.")

st.subheader("Screens")
for page, label, text in [
    ("pages/1_Screen.py", "Screen", "Filter and rank loans by refi gap; flags; CSV export; plain-English query box."),
    ("pages/2_Loan_detail.py", "Loan detail", "Step-by-step math, scenarios, structure toggles, overrides, PDF."),
    ("pages/3_Market_view.py", "Market view", "Gap heatmap by vintage and coupon; maturity wall by quarter."),
    ("pages/4_Private_loan.py", "Private loan", "Upload documents or type in one loan you hold; same engine; cohort benchmark."),
    ("pages/5_Backtest.py", "Backtest", "Dec 2023 flags against outcomes through Nov 2026."),
    ("pages/6_Methods_and_sources.py", "Methods and sources", "Every default with its source and as-of date."),
    ("pages/7_Tenant_rollover.py", "Tenant rollover", "Top tenants expiring in 12-36 months, with their loan's gap."),
]:
    st.page_link(page, label=label)
    st.caption(text)
ui.footer()
