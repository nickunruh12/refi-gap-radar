"""Screen 2: one loan, step by step: math, binding test, flags, scenarios, structure toggles, overrides, PDF."""
import pandas as pd
import streamlit as st
import ui

from rgr import export, flags, refi

ui.header("Loan detail")
r = ui.results()
cal = ui.calibration()
pool = r[r.bucket.isin(["ranked", "distressed"])].sort_values("gap_pct", ascending=False)
ids = pool.loan_id.tolist()
names = pool.set_index("loan_id").name
default = st.session_state.get("loan_id", ids[0])
loan_id = st.selectbox("Loan", ids, index=ids.index(default) if default in ids else 0,
                       format_func=lambda i: f"{names.get(i)} ({i})")
row = pool[pool.loan_id == loan_id].reset_index(drop=True)
x = row.iloc[0]
if x.bucket == "distressed":
    st.warning(f"Already distressed: {x.bucket_reason}. Shown for reference; not ranked.")
st.markdown(f"**{x['name']}**, {x.city or ''}, {x.state or ''} {x.zip or ''} | type {x.ptype} | {x.deals} | "
            f"pieces: {x.pieces}")

# ----- structure and overrides -----
st.subheader("Refinance assumptions")
structs = [s for s in refi.STRUCTURES if x.ptype in ("MF", "MH") or "Agency" not in s]
c1, c2 = st.columns(2)
structure = c1.selectbox("New-loan structure", structs, help="Like-for-like = same rate type, nearest standard term, same amortization")
amort = c2.selectbox("Amortization", refi.AMORT_CHOICES)
basis = ui.hurdle_basis(st)
base = refi.run(row, cal, ui.ASOF, structure, amort, hurdle_basis=basis).iloc[0]  # hurdles and rates only: NOI basis does not move them
noi_basis = ui.current_basis()
default_growth = float(x.growth_proj) if noi_basis == "projected" and pd.notna(x.growth_proj) else 0.0
default_res = refi.run(row, cal, ui.ASOF, overrides={"noi_growth": default_growth}).iloc[0]

with st.expander("Overrides (blank = default shown)"):
    o1, o2, o3, o4 = st.columns(4)
    dscr = o1.number_input("Min DSCR (x)", value=float(base.dscr_min), step=0.05, format="%.2f")
    dy = o2.number_input("Min debt yield (%)", value=float(base.dy_min * 100) if pd.notna(base.dy_min) else 0.0, step=0.25,
                         help="0 = no debt-yield test")
    ltv = o3.number_input("Max LTV (%)", value=float(base.ltv_max * 100), step=1.0)
    cap = o4.number_input("Cap rate (%)", value=float(base.cap * 100), step=0.25)
    o5, o6, o7, o8 = st.columns(4)
    spread = o5.number_input("Spread (%)", value=float(base.spread * 100), step=0.05, format="%.2f")
    cost = o6.number_input("Closing costs (% of new loan)", value=1.5, step=0.25)
    shift = o7.number_input("Rate shift (bp)", value=0, step=25)
    gkey = f"growth_{loan_id}"
    st.session_state.setdefault(gkey, default_growth * 100)
    if o8.button("Fill historical NOI growth", help="Median same-store NOI growth for this type and metro, measured in the filings, winsorized within type (history, not a forecast). Same rate as the Projected NOI basis."):
        st.session_state[gkey] = float(x.growth_proj) * 100 if pd.notna(x.growth_proj) else 0.0
    growth = o8.number_input("NOI growth to test date (%/yr)", step=0.5, key=gkey)
    if pd.notna(x.hist_growth):
        st.caption(f"Historical same-store NOI growth: {x.hist_growth * 100:.2f}%/yr ({x.hist_growth_level}, {x.hist_growth_n:.0f} loans); "
                   f"{x.growth_proj * 100:.2f}%/yr after winsorizing within type (the Projected basis rate). Labeled history, not forecast.")
    ov = {"dscr_min": dscr, "dy_min": dy / 100 if dy > 0 else float("nan"), "ltv_max": ltv / 100, "cap": cap / 100,
          "spread": spread / 100, "cost_pct": cost / 100, "rate_shift": shift / 10_000, "noi_growth": growth / 100}
    defaults = {"dscr_min": base.dscr_min, "dy_min": base.dy_min, "ltv_max": base.ltv_max, "cap": base.cap,
                "spread": base.spread, "cost_pct": 0.015, "rate_shift": 0.0, "noi_growth": default_growth}

    def same(a, b):
        return (pd.isna(a) and pd.isna(b)) or (pd.notna(a) and pd.notna(b) and abs(a - b) < 1e-6)
    changed = {k: v for k, v in ov.items() if not same(v, defaults[k])}
    st.markdown("**Flag cutoffs**")
    k1, k2, k3, k4 = st.columns(4)
    cut = {"hidden_stress_dscr": k1.number_input(flags.CUTOFF_LABELS["hidden_stress_dscr"] + " (x)", value=flags.CUTOFFS["hidden_stress_dscr"], step=0.05),
           "stale_ltv": k2.number_input(flags.CUTOFF_LABELS["stale_ltv"] + " (%)", value=flags.CUTOFFS["stale_ltv"] * 100, step=5.0) / 100,
           "stale_value_drop": k3.number_input(flags.CUTOFF_LABELS["stale_value_drop"] + " (%)", value=flags.CUTOFFS["stale_value_drop"] * 100, step=5.0) / 100,
           "noi_risk_dscr": k4.number_input(flags.CUTOFF_LABELS["noi_risk_dscr"] + " (x)", value=flags.CUTOFFS["noi_risk_dscr"], step=0.05)}
    cut_changed = {k: v for k, v in cut.items() if not same(v, flags.CUTOFFS[k])}

run_ov = {**changed, "noi_growth": growth / 100}  # always pass growth: the default may be the projected rate, not 0
res = refi.run(row, cal, ui.ASOF, structure, amort, overrides=run_ov, hurdle_basis=basis)
fl = flags.compute(row, res, cut_changed).iloc[0]
cur = res.iloc[0]
full = {**x.to_dict(), **cur.to_dict(), "flags": fl["flags"],
        "noi_basis": refi.growth_label(growth / 100, x.growth_proj, x.hist_growth_level, x.hist_growth_n)}
if changed or cut_changed:
    st.info("Overrides applied: " + ", ".join([*changed, *cut_changed]))

a, b, c, d, e = st.columns(5)
a.metric("Balloon at test date", ui.m(x.balloon))
b.metric("Max new loan", ui.m(cur.max_loan))
c.metric("Refi gap", ui.m(cur.gap), ui.p(cur.gap_pct) + " of balloon", delta_color="off")
d.metric("Binding test", cur.binding)
e.metric("Break-even all-in rate", ui.p(cur.be_rate, 2))
st.caption(cur.be_note + (". Floating results are before hedging cost (no caps or floors)." if cur.s_rate_type == "floating" else "."))

if structure != "like-for-like" or amort != refi.AMORT_CHOICES[0] or changed or basis != "limit":
    st.markdown(f"**Compared with the default (like-for-like, calibrated hurdles at the lender's limit, {refi.NOI_BASES[noi_basis]} NOI)**")
    comp = pd.DataFrame({"": ["All-in rate", "Max new loan", "Refi gap", "Gap %", "Binding test"],
                         "Default": [ui.p(default_res.all_in, 2), ui.m(default_res.max_loan), ui.m(default_res.gap), ui.p(default_res.gap_pct), default_res.binding],
                         "Your choice": [ui.p(cur.all_in, 2), ui.m(cur.max_loan), ui.m(cur.gap), ui.p(cur.gap_pct), cur.binding]})
    ui.dataframe(comp, hide_index=True)

st.markdown("**Refi gap on each NOI basis** (your structure, hurdles and overrides; only NOI growth to the test date differs)")
both = {k: refi.run(row, cal, ui.ASOF, structure, amort, overrides={**changed, "noi_growth": g}, hurdle_basis=basis).iloc[0]
        for k, g in [("flat", 0.0), ("projected", float(x.growth_proj))]}
ui.dataframe(pd.DataFrame({
    "": ["NOI growth to test date", "NOI at test date", "Max new loan", "Refi gap", "Gap % of balloon", "Binding test", "Break-even all-in rate"],
    **{refi.NOI_BASES[k]: [ui.p(g, 2), ui.m(v.noi_at_test), ui.m(v.max_loan), ui.m(v.gap), ui.p(v.gap_pct), v.binding, ui.p(v.be_rate, 2)]
       for (k, v), g in zip(both.items(), [0.0, x.growth_proj])}}), hide_index=True)
st.caption(f"Projected: {x.growth_proj * 100:.2f}%/yr for {x.years_to_test:.1f} years ({x.hist_growth_level}, {x.hist_growth_n:.0f} loans), "
           "estimated, history not forecast. Hidden stress, stale value and NOI at risk use today's NOI on both bases.")

st.subheader("Step by step")
ui.dataframe(pd.DataFrame(export.loan_rows(full), columns=["Step", "Value", "Source"]), hide_index=True, width="stretch")
st.caption(f"Balloon: whole-loan balance {ui.m(x.whole_bal)} at coupon {ui.p(x.rate, 3)}, "
           f"{'interest-only to the test date' if x.io_full else f'IO {x.io_term:.0f} months, amortization {x.amort_term:.0f} months'}; "
           f"{x.months_to_test:.0f} months from the {x.report_end:%Y-%m-%d} report to the {x.test_basis} on {x.test_date:%Y-%m-%d}. "
           f"Constant k = {cur.k * 100:.3f}%. Source filing: accession {x.accession}, filed {x.filing_date}.")

st.subheader("Scenarios")
cap_up = refi.run(row, cal, ui.ASOF, structure, amort, overrides={**run_ov, "cap_shift": 0.005}, hurdle_basis=basis).iloc[0]
cap_dn = refi.run(row, cal, ui.ASOF, structure, amort, overrides={**run_ov, "cap_shift": -0.005}, hurdle_basis=basis).iloc[0]
ui.dataframe(pd.DataFrame({
    "Scenario": ["Forward base", "Rate +100 bp", "Rate -100 bp", "Today's rates (reference)", "Cap rate +50 bp", "Cap rate -50 bp"],
    "All-in rate": [ui.p(cur.all_in, 2), ui.p(cur.all_in + 0.01, 2), ui.p(cur.all_in - 0.01, 2), ui.p(cur.today_rate, 2), ui.p(cur.all_in, 2), ui.p(cur.all_in, 2)],
    "Cap rate": [ui.p(cur.cap, 2)] * 4 + [ui.p(cap_up.cap, 2), ui.p(cap_dn.cap, 2)],
    "Gap % of balloon": [ui.p(cur.gap_pct), ui.p(cur.gap_up100), ui.p(cur.gap_down100), ui.p(cur.gap_today), ui.p(cap_up.gap_pct), ui.p(cap_dn.gap_pct)],
}), hide_index=True)

st.subheader("Flags")
any_flag = False
for k, n in ui.FLAG_NAMES.items():
    if fl[k]:
        any_flag = True
        st.markdown(f"- **{n}**: {fl[k.replace('f_', 'why_')]}")
if not any_flag:
    st.markdown("No flags.")
if fl["f_rollover"]:
    st.caption(f"Context, not predictive in backtest: rollover. {fl['why_rollover']}.")
if x.ptype not in ("OF", "RT", "IN", "WH", "MU", "HC"):
    st.caption("Rollover and NOI-at-risk apply only to office, retail, industrial, warehouse, mixed use and healthcare.")
st.caption(f"Flag source: filing accession {x.accession} (CIK {x.cik}), filed {x.filing_date}.")

st.download_button("Download one-page PDF", export.loan_pdf(full, ui.ASOF), f"refi_gap_{loan_id}.pdf", "application/pdf")
ui.footer()
