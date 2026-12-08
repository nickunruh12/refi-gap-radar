"""Refi Gap Radar: entry page."""
import streamlit as st
import ui

from rgr import refi, terms

ui.header("Refi Gap Radar", "Which CMBS loans cannot refinance at maturity, by how much, and why: every public CMBS conduit loan tested "
          "against forward rates and today's lending standards.")
basis = ui.noi_basis(st)
r = ui.results(noi_basis=basis)
ranked = r[r.bucket == "ranked"]
gap = ranked[ranked.gap > 0]
st.caption(terms.scope_line(ranked.balloon.sum() / 1e9))
c1, c2, c3, c4 = st.columns(4)
c1.metric("Loans ranked", f"{len(ranked):,}", help="Active loans with financials, outside defeasance, co-ops and the distressed bucket")
c2.metric(f"With a refi gap ({refi.NOI_BASES[basis]} NOI)", f"{len(gap):,}")
c3.metric("Total refi gap", f"${gap.gap.sum() / 1e9:,.1f}bn", help=terms.GLOSSARY["Refi gap"])
c4.metric("Balloons of loans with a gap", f"${gap.balloon.sum() / 1e9:,.1f}bn")
st.caption(f"Separate, not ranked: {int((r.bucket == 'distressed').sum()):,} distressed today, "
           f"{int((r.bucket == 'insufficient data').sum()):,} with insufficient data.")

st.subheader("Screens")
for page, label, text in [
    ("pages/1_Screen.py", "Screen", "Filter and rank loans by refi gap; flags; CSV export; plain-English query box."),
    ("pages/2_Loan_detail.py", "Loan detail", "Step-by-step math, scenarios, structure toggles, overrides, PDF."),
    ("pages/3_CMBS_market_view.py", "CMBS market view", "Maturity wall by quarter; refi gap by origination year and coupon; market filter."),
    ("pages/4_Private_loan.py", "Private loan", "Upload a PDF or type in one loan you hold; same engine; sizing mode when there is no loan."),
    ("pages/5_Backtest.py", "Backtest", "December 2023 flags against what happened through November 2026."),
    ("pages/6_Methods_and_sources.py", "Methods and sources", "Every default with its source and as-of date; glossary."),
]:
    st.page_link(page, label=label)
    st.caption(text)
ui.footer()
