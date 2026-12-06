"""Screen 2: one loan, step by step: existing loan, math, binding test, flags, scenarios, structure toggles, overrides, PDF."""
import re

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

# ----- existing loan (as filed) -----
st.subheader("Existing loan")
STATUS = {"0": "current", "A": "in grace period", "B": "in grace period"}


def d8(t):
    return "none" if pd.isna(t) else f"{pd.Timestamp(t):%Y-%m-%d}"


io_now = ("interest-only to maturity" if x.io_full
          else f"{max(x.io_left, 0):.0f} months" if pd.notna(x.io_left) else "not found")
panel = [
    ("Coupon", ui.p(x.rate, 3), "currentInterestRatePercentage"),
    ("Rate type", x.rate_type, "rate-reset fields / ARM margin (every filer reports rate type code 1)"),
    ("Accrual basis", "Actual/360" if x.act360 else "not Actual/360", "interestAccrualMethodCode (3 = Actual/360)"),
    ("Origination date", d8(x.orig_date), "originationDate"),
    ("Maturity date", d8(x.mat), "maturityDate"),
    ("ARD", d8(x.ard), "hyperAmortizingDate"),
    ("Test date", f"{d8(x.test_date)} ({x.test_basis})", "ARD if any, else maturity (later post-modification maturity if moved)"),
    ("Original term", f"{x.orig_term:.0f} months", "originalTermLoanNumber"),
    ("IO period", "full term" if x.io_full else f"{x.io_term:.0f} months" if x.io_term > 0 else "none", "originalInterestOnlyTermNumber"),
    ("IO months remaining", io_now, f"as of the {d8(x.report_end)} report"),
    ("Amortization term", "none (interest-only)" if pd.isna(x.amort_term) or x.amort_term == 0
     else f"{x.amort_term:.0f} months ({x.amort_left:.0f} remaining)", "originalAmortizationTermNumber"),
    ("Original balance", ui.m(x.orig_amt), "originalLoanAmount (this piece)"),
    ("Current whole-loan balance", ui.m(x.whole_bal), x.whole_bal_method or ""),
    ("Payment status", f"{x.status} ({STATUS.get(x.status, 'delinquent or matured')})", "paymentStatusLoanCode"),
    ("DSCR at securitization", "not found" if pd.isna(x.dscr_sec_ncf) else f"{x.dscr_sec_ncf:.2f}x (NCF)", "debtServiceCoverageNetCashFlowSecuritizationPercentage"),
    ("DSCR most recent", "not found" if pd.isna(x.dscr_recent_ncf) else f"{x.dscr_recent_ncf:.2f}x (NCF), {x.dscr_recent_noi:.2f}x (NOI)",
     "mostRecentDebtServiceCoverageNetCashFlowPercentage / NetOperatingIncome"),
    ("NOI used", ui.m(x.noi_test), x.noi_source),
    ("NCF used", ui.m(x.ncf_test), x.ncf_ratio_source),
]
ui.dataframe(pd.DataFrame(panel, columns=["Field", "Value", "Source"]), hide_index=True, width="stretch")
pieces = [re.match(r"^(.*) \((\w+), \$([\d.]+)M\)$", t.strip()) for t in str(x.pieces).split(";")]
ui.dataframe(pd.DataFrame([(m[1], m[2], float(m[3])) for m in pieces if m], columns=["Piece (deal #asset)", "Note", "Balance ($M)"]),
             hide_index=True, width="stretch")

# ----- structure, NOI growth and overrides -----
st.subheader("Refinance assumptions")
structs = [s for s in refi.STRUCTURES if x.ptype in ("MF", "MH") or "Agency" not in s]
c1, c2, c3 = st.columns(3)
structure = c1.selectbox("New-loan structure", structs, help="Like-for-like = same rate type, nearest standard term, same amortization")
amort = c2.selectbox("Amortization", refi.AMORT_CHOICES, key="amort_choice")
noi_basis = ui.current_basis()
default_growth = float(x.growth_proj) if noi_basis == "projected" and pd.notna(x.growth_proj) else 0.0
gkey = f"growth_{loan_id}_{noi_basis}"
st.session_state.setdefault(gkey, default_growth * 100)
if c3.button("Fill historical NOI growth", help="Median same-store NOI growth for this type and metro, measured in the filings, winsorized within type (history, not a forecast). Same rate as the Projected NOI basis."):
    st.session_state[gkey] = float(x.growth_proj) * 100 if pd.notna(x.growth_proj) else 0.0
growth = c3.number_input("NOI growth to test date (%/yr)", step=0.5, key=gkey,
                         help=f"Default: {refi.NOI_BASES[noi_basis]} ({'historical rate' if noi_basis == 'projected' else '0%'}).")
if pd.notna(x.hist_growth):
    c3.caption(f"History: {x.hist_growth * 100:.2f}%/yr ({x.hist_growth_level}, {x.hist_growth_n:.0f} loans); "
               f"{x.growth_proj * 100:.2f}%/yr winsorized (Projected basis). Not a forecast.")
line_slot = st.empty()  # plain-English line for the chosen structure, filled once overrides are read
basis = ui.hurdle_basis(st)
base = refi.run(row, cal, ui.ASOF, structure, amort, hurdle_basis=basis).iloc[0]  # hurdles and rates only: NOI basis does not move them
default_res = refi.run(row, cal, ui.ASOF, overrides={"noi_growth": default_growth}).iloc[0]

with st.expander("Overrides (blank = default shown)"):
    o1, o2, o3, o4 = st.columns(4)
    dscr = o1.number_input("Min DSCR (x)", value=float(base.dscr_min), step=0.05, format="%.2f", key="ovr_dscr")
    dy = o2.number_input("Min debt yield (%)", value=float(base.dy_min * 100) if pd.notna(base.dy_min) else 0.0, step=0.25,
                         help="0 = no debt-yield test", key="ovr_dy")
    ltv = o3.number_input("Max LTV (%)", value=float(base.ltv_max * 100), step=1.0, key="ovr_ltv")
    cap = o4.number_input("Cap rate (%)", value=float(base.cap * 100), step=0.25, key="ovr_cap")
    o5, o6, o7, o8 = st.columns(4)
    spread = o5.number_input("Spread (%)", value=float(base.spread * 100), step=0.05, format="%.2f", key="ovr_spread")
    cost = o6.number_input("Closing costs (% of new loan)", value=1.5, step=0.25, key="ovr_cost")
    shift = o7.number_input("Rate shift (bp)", value=0, step=25, key="ovr_shift")
    o9, o10 = st.columns(2)
    today_noi = o9.number_input("Today's NOI ($)", value=float(x.noi_test), step=10_000.0, format="%.0f", key="ovr_noi",
                                help="Default: the NOI the engine uses (source above). NCF moves with it at the loan's NCF / NOI ratio.")
    lo_date = min(pd.Timestamp(ui.ASOF), x.test_date).date()
    test_date = o10.date_input("Test date", value=x.test_date.date(), min_value=lo_date, max_value=pd.Timestamp("2060-12-31").date(),
                               key="ovr_test_date", help="Default: maturity, or the ARD. The balloon is re-run to this date.")
    ov = {"dscr_min": dscr, "dy_min": dy / 100 if dy > 0 else float("nan"), "ltv_max": ltv / 100, "cap": cap / 100,
          "spread": spread / 100, "cost_pct": cost / 100, "rate_shift": shift / 10_000, "noi_growth": growth / 100}
    defaults = {"dscr_min": base.dscr_min, "dy_min": base.dy_min, "ltv_max": base.ltv_max, "cap": base.cap,
                "spread": base.spread, "cost_pct": 0.015, "rate_shift": 0.0, "noi_growth": default_growth}

    def same(a, b):
        return (pd.isna(a) and pd.isna(b)) or (pd.notna(a) and pd.notna(b) and abs(a - b) < 1e-6)
    changed = {k: v for k, v in ov.items() if not same(v, defaults[k])}
    loan_ov = {k: v for k, v, d in [("today_noi", today_noi, float(x.noi_test)), ("test_date", pd.Timestamp(test_date), x.test_date)]
               if (abs(v - d) > 0.5 if k == "today_noi" else v != d)}
    st.markdown("**Flag cutoffs**")
    k1, k2, k3, k4 = st.columns(4)
    cut = {"hidden_stress_dscr": k1.number_input(flags.CUTOFF_LABELS["hidden_stress_dscr"] + " (x)", value=flags.CUTOFFS["hidden_stress_dscr"], step=0.05),
           "stale_ltv": k2.number_input(flags.CUTOFF_LABELS["stale_ltv"] + " (%)", value=flags.CUTOFFS["stale_ltv"] * 100, step=5.0) / 100,
           "stale_value_drop": k3.number_input(flags.CUTOFF_LABELS["stale_value_drop"] + " (%)", value=flags.CUTOFFS["stale_value_drop"] * 100, step=5.0) / 100,
           "noi_risk_dscr": k4.number_input(flags.CUTOFF_LABELS["noi_risk_dscr"] + " (x)", value=flags.CUTOFFS["noi_risk_dscr"], step=0.05)}
    cut_changed = {k: v for k, v in cut.items() if not same(v, flags.CUTOFFS[k])}

row = refi.adjust_loan(row, noi=loan_ov.get("today_noi"), test_date=loan_ov.get("test_date"))  # Today's NOI / Test date overrides
x = row.iloc[0]
run_ov = {**changed, "noi_growth": growth / 100}  # always pass growth: the default may be the projected rate, not 0
res = refi.run(row, cal, ui.ASOF, structure, amort, overrides=run_ov, hurdle_basis=basis)
fl = flags.compute(row, res, cut_changed).iloc[0]
cur = res.iloc[0]
line_slot.markdown(refi.structure_line(cur))
full = {**x.to_dict(), **cur.to_dict(), "flags": fl["flags"],
        "noi_basis": refi.growth_label(growth / 100, x.growth_proj, x.hist_growth_level, x.hist_growth_n)}
if changed or cut_changed or loan_ov:
    st.info("Overrides applied: " + ", ".join([*changed, *cut_changed, *loan_ov]))

a, b, c, d, e = st.columns(5)
a.metric("Balloon at test date", ui.m(x.balloon))
b.metric("Max new loan", ui.m(cur.max_loan))
c.metric("Refi gap", ui.m(cur.gap), ui.p(cur.gap_pct) + " of balloon", delta_color="off")
d.metric("Binding test", cur.binding)
be = refi.break_even_text(cur)
if be.startswith("n/a"):
    e.metric("Break-even all-in rate", "n/a", be.removeprefix("n/a: "), delta_color="off", delta_arrow="off")
else:
    e.metric("Break-even all-in rate", be)
st.caption(cur.be_note + (". Floating results are before hedging cost (no caps or floors)." if cur.s_rate_type == "floating" else "."))

if structure != "like-for-like" or amort != refi.AMORT_CHOICES[0] or changed or loan_ov or basis != "limit":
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
    **{refi.NOI_BASES[k]: [ui.p(g, 2), ui.m(v.noi_at_test), ui.m(v.max_loan), ui.m(v.gap), ui.p(v.gap_pct), v.binding, refi.break_even_text(v)]
       for (k, v), g in zip(both.items(), [0.0, x.growth_proj])}}), hide_index=True)
st.caption(f"Projected: {x.growth_proj * 100:.2f}%/yr for {cur.years_to_test:.1f} years ({x.hist_growth_level}, {x.hist_growth_n:.0f} loans), "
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
