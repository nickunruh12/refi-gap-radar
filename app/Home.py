"""Refi Gap Radar: entry page."""
import streamlit as st
import ui

from rgr import refi, terms

ui.header("Refi Gap Radar", "Which CMBS loans cannot refinance at maturity, by how much, and why: every public CMBS conduit loan tested "
          "against forward rates and today's lending standards.", asof=False)
basis = ui.noi_basis(st.sidebar, caption=False)  # fix 33e: toggle in the sidebar, numbers first
r = ui.results(noi_basis=basis)
ranked = r[r.bucket == "ranked"]
gap = ranked[ranked.gap > 0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Loans ranked", f"{len(ranked):,}", help="Active loans with financials, outside defeasance, co-ops and the distressed bucket")
c2.metric("With a refi gap", f"{len(gap):,}", help=f"On the {refi.NOI_BASES[basis]} NOI basis (sidebar)")
c3.metric("Total refi gap", f"${gap.gap.sum() / 1e9:,.1f}bn", help=terms.GLOSSARY["Refi gap"])
c4.metric("Balloons of loans with a gap", f"${gap.balloon.sum() / 1e9:,.1f}bn")
st.caption(f"Data as of 2026-12-01. {refi.NOI_BASES[basis]} NOI basis. {terms.scope_line(ranked.balloon.sum() / 1e9)} Separate, not ranked: "
           f"{int((r.bucket == 'distressed').sum()):,} distressed today, {int((r.bucket == 'insufficient data').sum()):,} with insufficient data.")

st.subheader("Start here")  # fix 28: three cards, numbers pulled live
cards = [("pages/3_CMBS_market_view.py", "See the market", f"Where the ${gap.gap.sum() / 1e9:,.1f}bn gap sits and when it comes due."),
         ("pages/1_Screen.py", "Find the loans", "Rank, filter or ask in plain English."),
         ("pages/4_Private_loan.py", "Test your own deal", "Upload an OM or loan docs.")]
for i, (col, (page, label, text)) in enumerate(zip(st.columns(3), cards)):
    with col.container(border=True, key=f"start_{i}"):  # keyed: equal card heights (ui.CSS)
        st.page_link(page, label=f"**{label}**")
        st.caption(text)
with st.container(horizontal=True, vertical_alignment="center", gap="small"):
    st.markdown("How we know it works:", width="content")
    st.page_link("pages/5_Backtest.py", label="Backtest", width="content")
    st.page_link("pages/6_Methods_and_sources.py", label="Methods and sources", width="content")
ui.footer()
