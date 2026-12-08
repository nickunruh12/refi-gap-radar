"""Screen 1: filter and rank loans by refi gap."""
import pandas as pd
import streamlit as st
import ui

from rgr import ai, export, flags, refi, terms
from rgr.filters import BANDS, apply_filters, bucket_filters, describe

NO_MATCH = "No loans match these filters. Clear the question filters or widen the sidebar filters."
ui.header("Screen", "Ranked by refi gap as a share of the balloon (forward base case, like-for-like refinance).")
basis = ui.hurdle_basis()
noi_basis = ui.noi_basis()
r = ui.results(hurdle_basis=basis, noi_basis=noi_basis)
ranked_all = r[r.bucket == "ranked"]
st.caption(terms.scope_line(ranked_all.balloon.sum() / 1e9))

# ----- plain-English query box (AI) -----
# fix 34c: no form, so Enter runs the question (on_change) exactly like Apply
ask = lambda: st.session_state.__setitem__("query_asked", True)


def clear_question():
    """Fix 40v: clear the question box too. A callback runs before the box is drawn, so its key can be reset here."""
    st.session_state.ai_filters = {}
    st.session_state.query_text = ""
q1, q2 = st.columns([6, 1], vertical_alignment="bottom")
q = q1.text_input("Ask in plain English", key="query_text", on_change=ask,
                  placeholder="e.g. office loans in New York maturing in 2027-2028 with a gap over 10%")
q2.button("Apply", on_click=ask)
if st.session_state.pop("query_asked", False) and q.strip():
    f, msg = ai.query_to_filters(q, ui.ASOF)
    if f is None:
        st.warning(msg)
    else:
        st.session_state.ai_filters = f
ai_f = st.session_state.get("ai_filters", {})
if ai_f:
    st.info("Filters from your question: " + "; ".join(describe(ai_f)))
    st.button("Clear question filters", on_click=clear_question)

# ----- sidebar filters -----
sb = st.sidebar
sb.header("Filters")
tmin, tmax = ranked_all.test_date.min().to_period("M"), ranked_all.test_date.max().to_period("M")
months = pd.period_range(tmin, tmax, freq="M").astype(str).tolist()
t_from, t_to = sb.select_slider("Test date (maturity or anticipated repayment date)", months, value=(months[0], months[-1]))
types = sb.multiselect("Property type", sorted(ranked_all.ptype.dropna().unique()), format_func=terms.type_name)
states = sb.multiselect("State", sorted(ranked_all.state.dropna().unique()))
market = sb.selectbox("Market (metro)", ui.markets(), help=ui.MARKET_HELP)
cbsa = sb.text_input("Metro (CBSA) contains")
yrs = ranked_all.orig_date.dt.year
v_from, v_to = sb.slider("Vintage (origination year)", int(yrs.min()), int(yrs.max()), (int(yrs.min()), int(yrs.max())))
c_lo, c_hi = sb.slider("Coupon (%)", 0.0, 12.0, (0.0, 12.0), 0.25)
s_lo, s_hi = sb.slider("Whole-loan balance ($M)", 0, 3000, (0, 3000), 5)
deal = sb.text_input("Issuer / deal contains")
fl = sb.multiselect("Must carry flags", list(flags.FILTER_FLAGS.values()))
bands = sb.multiselect("Gap band", BANDS[:4])
widget_f = {"test_from": t_from if t_from != months[0] else None, "test_to": t_to if t_to != months[-1] else None,
            "ptypes": types, "states": states, "market": market if market != ui.ALL_MARKETS else None, "cbsa": cbsa,
            "vintage_from": v_from if v_from != int(yrs.min()) else None, "vintage_to": v_to if v_to != int(yrs.max()) else None, "coupon_min": c_lo if c_lo > 0 else None,
            "coupon_max": c_hi if c_hi < 12 else None, "size_min_m": s_lo or None, "size_max_m": s_hi if s_hi < 3000 else None,
            "deal": deal, "flags": fl, "bands": bands}
f = {**widget_f, **ai_f}

tab_r, tab_d, tab_i = st.tabs(["Ranked", "Already distressed", "Insufficient data"])
with tab_r:
    view = apply_filters(ranked_all, f).sort_values("gap_pct", ascending=False)
    gap = view[view.gap > 0]
    a, b, c = st.columns(3)
    a.metric("Loans", f"{len(view):,}")
    b.metric("With a gap", f"{len(gap):,}")
    c.metric("Total gap", terms.total_money(gap.gap.sum()))
    chips = " | ".join(f"{n}: {int(view[k].sum()):,}" for k, n in ui.FLAG_NAMES.items())
    st.caption("Flag counts in view: " + chips + ". Flags are separate signals, not a combined score."
               + (" Sized with median hurdles (typical lender)." if basis == "median" else " Sized at the lender's limit (P10 DSCR / debt yield, P90 LTV)."))
    if view.empty:
        st.info(NO_MATCH)
    else:
        ui.dataframe(ui.table(view), hide_index=True, width="stretch", height=460)
    meta = (f"Refi Gap Radar export. Data as of {ui.ASOF}. NOI basis: {refi.NOI_BASES[noi_basis]}. Hurdle basis: "
            f"{'typical lender (median hurdles)' if basis == 'median' else 'lender limit (10th pct DSCR / debt yield, 90th pct LTV)'}. "
            f"Filters: {'; '.join(describe(f)) or 'none'}.")
    out = view.assign(noi_basis=refi.NOI_BASES[noi_basis])
    d1, d2, d3 = st.columns(3)
    d1.download_button("Download CSV", export.summary_csv(out, meta), f"refi_gap_screen_{noi_basis}_noi.csv", "text/csv")
    d2.download_button("Download full data (all fields)", export.full_csv(out), f"refi_gap_full_{noi_basis}_noi.csv", "text/csv")
    d3.download_button("Field dictionary", export.field_dictionary(out), "refi_gap_field_dictionary.csv", "text/csv")
    pick = st.selectbox("Open loan detail", view.loan_id.head(500), format_func=lambda i: f"{terms.display_name(view.set_index('loan_id').name.get(i), view.set_index('loan_id').nprops.get(i))} ({i})",
                        index=None, placeholder="Choose a loan from the current view (top 500)")
    if pick and st.button("Open"):
        st.session_state.loan_id = pick
        st.switch_page("pages/2_Loan_detail.py")
BUCKET_NOTE = ("Filters applied here: test date, property type, state, metro, vintage, coupon, balance and issuer / deal "
               "(sidebar and question box). Flag and gap-band filters do not apply: these loans are not sized.")
fb = bucket_filters(f)
with tab_d:
    d = apply_filters(r[r.bucket == "distressed"], fb)
    st.caption("Already in trouble (payment status 1-6, open special servicing, modified, or matured or past the anticipated repayment date unpaid), "
               "or past the test date before the data date with the payoff not yet reported. Shown separately, not ranked.")
    st.caption(BUCKET_NOTE)
    ui.dataframe(ui.bucket_table(d), hide_index=True, width="stretch")
with tab_i:
    i = apply_filters(r[r.bucket == "insufficient data"], fb)
    st.caption("No NOI reported at securitization or recently (a figure reported as 0 counts as not reported), or a pari passu loan whose "
               "whole size is not in public data: the refi test cannot run.")
    st.caption(BUCKET_NOTE)
    ui.dataframe(ui.bucket_table(i), hide_index=True, width="stretch")
ui.footer()
