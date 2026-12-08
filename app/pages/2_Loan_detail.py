"""Screen 2: one loan. Result first (answer, result card, flags), then the existing loan, the refinance assumptions and
the details (step by step, scenarios, PDF). Every input is keyed by loan, so nothing carries from one loan to the next."""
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
asked = st.session_state.get("loan_id")  # set by Screen's "Open loan detail"
if asked in ids and st.session_state.get("_loan_opened") != asked:
    st.session_state["loan_pick"] = asked
    st.session_state["_loan_opened"] = asked
DEMO = "BENCHMARK-2019-B9-MORTGAGE-TRUST-1"  # fix 27b: open on 3 Park Avenue (the demo loan), else the top-ranked loan
if st.session_state.get("loan_pick") not in ids:
    st.session_state["loan_pick"] = DEMO if DEMO in ids else pool[pool.bucket == "ranked"].loan_id.iloc[0]
loan_id = st.selectbox("Loan", ids, key="loan_pick", format_func=lambda i: f"{names.get(i)} ({i})")
row = pool[pool.loan_id == loan_id].reset_index(drop=True)
x = row.iloc[0]
orig = x  # as filed, before the Today's NOI / Test date overrides
K = lambda name: f"{name}_{loan_id}"  # every input keyed by loan: values never carry to another loan

if x.bucket == "distressed":
    st.warning(f"Already distressed: {x.bucket_reason}. Shown for reference; not ranked.")
place = ", ".join(t for t in [x.city, f"{x.state if pd.notna(x.state) else ''} {x.zip if pd.notna(x.zip) else ''}".strip()] if pd.notna(t) and t)
st.markdown(f"**{x['name']}**" + (f", {place}" if place else "") + f" | type {x.ptype} | {x.deals}")

result_box = st.container()  # filled once the inputs below are read; shown first

# ----- existing loan (as filed) -----
STATUS = {"0": "current", "A": "in grace period", "B": "in grace period"}


def d8(t):
    return "none" if pd.isna(t) else f"{pd.Timestamp(t):%Y-%m-%d}"


companion = x.whole_bal - x.balance_public if x.whole_bal - x.balance_public > 0.5 else 0.0
io_now = ("interest-only to maturity" if x.io_full
          else f"{max(x.io_left, 0):.0f} months" if pd.notna(x.io_left) else "not found")
panel = [
    ("Coupon", ui.p(x.rate, 3), "currentInterestRatePercentage"),
    ("Rate type", x.rate_type, "rate-reset fields / ARM margin (every filer reports rate type code 1)"),
    ("Accrual basis", "Actual/360" if x.act360 else "not Actual/360", "interestAccrualMethodCode (3 = Actual/360)"),
    ("Origination date", d8(x.orig_date), "originationDate"),
    ("Maturity date", d8(x.mat), "maturityDate"),
    ("Anticipated repayment date", d8(x.ard), "hyperAmortizingDate"),
    ("Test date", f"{d8(x.test_date)} ({export.basis_text(x.test_basis)})", "Anticipated repayment date if any, else maturity (later post-modification maturity if moved)"),
    ("Original term", f"{x.orig_term:.0f} months", "originalTermLoanNumber"),
    ("IO period", "full term" if x.io_full else f"{x.io_term:.0f} months" if x.io_term > 0 else "none", "originalInterestOnlyTermNumber"),
    ("IO months remaining", io_now, f"as of the {d8(x.report_end)} report"),
    ("Amortization term", "none (interest-only)" if pd.isna(x.amort_term) or x.amort_term == 0
     else f"{x.amort_term:.0f} months ({x.amort_left:.0f} remaining)", "originalAmortizationTermNumber"),
    ("Original whole-loan balance", ui.m(x.whole_orig_amt) + (" (public pieces only)" if companion > 0 else ""),
     f"originalLoanAmount summed over the {x.n_rows:.0f} public pieces" if x.n_rows > 1 else "originalLoanAmount"),
    ("Current whole-loan balance", ui.m(x.whole_bal), x.whole_bal_method or ""),
    *([("Companion note not in a public deal", ui.m(companion), "whole loan above the sum of the public pieces' current balances")]
      if companion > 0 else []),
    ("Payment status", f"{x.status} ({STATUS.get(x.status, 'delinquent or matured')})", "paymentStatusLoanCode"),
    ("NOI when the loan was made", "not found" if pd.isna(x.noi_sec) else f"{ui.m(x.noi_sec)} (underwritten, financials as of {d8(x.fin_sec_date)})",
     "netOperatingIncomeSecuritizationAmount, summed over properties (Schedule AL)"),
    ("NCF when the loan was made", "not found" if pd.isna(x.ncf_sec) else ui.m(x.ncf_sec), "netCashFlowFlowSecuritizationAmount, summed over properties"),
    ("DSCR when the loan was made", "not found" if pd.isna(x.dscr_sec_ncf) else f"{flags.fmt_x(x.dscr_sec_ncf)} (NCF)"
     + ("" if pd.isna(x.dscr_sec_noi) else f", {flags.fmt_x(x.dscr_sec_noi)} (NOI)"),
     "debtServiceCoverageNetCashFlow / NetOperatingIncomeSecuritizationPercentage (whole loan)"),
    ("DSCR most recent", "not found" if pd.isna(x.dscr_recent_ncf) else f"{flags.fmt_x(x.dscr_recent_ncf)} (NCF), {flags.fmt_x(x.dscr_recent_noi)} (NOI)",
     "mostRecentDebtServiceCoverageNetCashFlowPercentage / NetOperatingIncome"),
    ("NOI used", ui.m(x.noi_test), x.noi_source),
    ("NCF used", ui.m(x.ncf_test), x.ncf_ratio_source),
]
st.subheader("Existing loan")
e1, e2 = st.columns(2)
term_txt = ("interest-only to maturity" if x.io_full else
            f"IO {x.io_term:.0f} months, then {x.amort_term:.0f}-month amortization" if x.io_term > 0 else f"{x.amort_term:.0f}-month amortization")
e1.markdown(f"**Coupon:** {ui.p(x.rate, 3)}, {x.rate_type}  \n"
            f"**{'Anticipated repayment date' if pd.notna(x.ard) else 'Maturity'}:** {d8(x.test_date)}" + (f" (maturity {d8(x.mat)})" if pd.notna(x.ard) else "") + "  \n"
            f"**Payments:** {term_txt}  \n"
            f"**Whole-loan balance:** {ui.m(x.whole_bal)}")
dscr_then = flags.fmt_x(x.dscr_sec_ncf)
dscr_now = flags.fmt_x(x.dscr_recent_ncf)
e2.markdown(f"**Payment status:** {STATUS.get(x.status, 'delinquent or matured')} (code {x.status})  \n"
            f"**DSCR (NCF):** {dscr_then} at securitization, {dscr_now} most recent  \n"
            f"**NOI used:** {ui.m(x.noi_test)}, {x.noi_source}")
ten = [(x[f"ten{i}"], x[f"ten{i}_sf"], x[f"ten{i}_exp"]) for i in (1, 2, 3) if pd.notna(x[f"ten{i}"])]
if ten:
    st.markdown("**Top tenants**")
    ui.dataframe(pd.DataFrame([(n, sf, d8(e) if pd.notna(e) else "") for n, sf, e in ten], columns=["Tenant", "Square feet", "Lease expiration"]),
                 hide_index=True)
    st.caption("Scheduled expirations from the filings; some may have renewed.")
with st.expander("Full loan details and sources"):
    ui.dataframe(pd.DataFrame(panel, columns=["Field", "Value", "Source"]), hide_index=True, width="stretch")
    pieces = [re.match(r"^(.*) \((\w+), \$([\d.]+)M\)$", t.strip()) for t in str(x.pieces).split(";")]
    origs = [float(v) if v.strip() not in ("", "nan") else None for v in str(x.pieces_orig).split(";")]
    ui.dataframe(pd.DataFrame([(m[1], m[2], o, float(m[3])) for m, o in zip(pieces, origs) if m],
                              columns=["Piece (deal #asset)", "Note", "Piece original ($M)", "Piece current ($M)"]), hide_index=True, width="stretch")
    if companion > 0:
        st.caption(f"The whole loan is {ui.m(companion)} larger than the public pieces: that companion note is not in a public deal "
                   "(held outside the CMBS trusts filed on EDGAR).")

# ----- refinance assumptions: structure, NOI growth, the new-loan line, hurdles, overrides -----
st.subheader("Refinance assumptions")
noi_basis = "projected"  # fix 24d: Default is always Projected here and the Flat column always flat, whatever the sidebar says
gkey = K(f"growth_{noi_basis}")


def reset():
    for key in [k for k in st.session_state if str(k).endswith(f"_{loan_id}")]:
        del st.session_state[key]


structs = [s for s in refi.STRUCTURES if x.ptype in ("MF", "MH") or "Agency" not in s]
c1, c2, c3 = st.columns(3)
structure = c1.selectbox("New-loan structure", structs, key=K("structure"), help="Like-for-like = same rate type, nearest standard term, same amortization")
amort = c2.selectbox("Amortization", refi.AMORT_CHOICES, key=K("amort"))
default_growth = float(x.growth_proj) if noi_basis == "projected" and pd.notna(x.growth_proj) else 0.0
st.session_state.setdefault(gkey, default_growth * 100)
if c3.button("Fill historical NOI growth", key=K("fill_growth"), help="Median same-store NOI growth for this type and metro, measured in the filings, winsorized within type (history, not a forecast). Same rate as the Projected NOI basis."):
    st.session_state[gkey] = float(x.growth_proj) * 100 if pd.notna(x.growth_proj) else 0.0
growth = c3.number_input("NOI growth to test date (%/yr)", step=0.5, key=gkey,
                         help=f"Default: {refi.NOI_BASES[noi_basis]} ({'historical rate' if noi_basis == 'projected' else '0%'}).")
if pd.notna(x.hist_growth):
    c3.caption(f"History: {x.hist_growth * 100:.2f}%/yr ({x.hist_growth_level}, {x.hist_growth_n:.0f} loans); "
               f"{x.growth_proj * 100:.2f}%/yr, trimmed to the 5th-95th percentile (Projected basis). Not a forecast.")
line_slot = st.empty()  # "New loan: ..." line, filled once the overrides are read
t1, t2 = st.columns([3, 1])
basis = ui.hurdle_basis(t1, key=K("median"))
t2.button("Reset to defaults", key=K("reset"), on_click=reset, help="Clear every change on this loan")
base = refi.run(row, cal, ui.ASOF, structure, amort, hurdle_basis=basis).iloc[0]  # hurdles and rates only: NOI basis does not move them
default_res = refi.run(row, cal, ui.ASOF, overrides={"noi_growth": default_growth}).iloc[0]

def ovr(where, kind, label, default, name, **kw):
    """Override box. Until the user edits it, it shows (and returns) the current default, so a default that moves with
    the typical-lender toggle or the structure is never fed back in as an override."""
    key, touched = K(name), K(f"{name}_touched")
    if not st.session_state.get(touched):
        st.session_state[key] = default
    return getattr(where, kind)(label, key=key, on_change=st.session_state.__setitem__, args=(touched, True), **kw)


LABELS = {"dscr_min": "Min DSCR", "dy_min": "Min debt yield", "ltv_max": "Max LTV", "cap": "Cap rate", "spread": "Spread",
          "cost_pct": "Closing costs", "rate_shift": "Rate shock", "noi_growth": "NOI growth to test date", "today_noi": "Today's NOI",
          "test_date": "Test date", "all_in": "All-in rate", "hidden_stress_dscr": "Hidden stress cutoff", "stale_ltv": "Stale value LTV cutoff",
          "stale_value_drop": "Stale value drop cutoff", "noi_risk_dscr": "NOI at risk cutoff"}
with st.expander("Overrides (blank = default shown)"):
    o1, o2, o3, o4 = st.columns(4)
    dscr = ovr(o1, "number_input", "Min DSCR (x)", float(base.dscr_min), "ovr_dscr", step=0.05, format="%.2f")
    dy = ovr(o2, "number_input", "Min debt yield (%)", float(base.dy_min * 100) if pd.notna(base.dy_min) else 0.0, "ovr_dy",
             step=0.25, help="0 = no debt-yield test")
    ltv = ovr(o3, "number_input", "Max LTV (%)", float(base.ltv_max * 100), "ovr_ltv", step=1.0)
    cap = ovr(o4, "number_input", "Cap rate (%)", float(base.cap * 100), "ovr_cap", step=0.25)
    o5, o6, o7, o8 = st.columns(4)
    spread = ovr(o5, "number_input", "Spread (%)", float(base.spread * 100), "ovr_spread", step=0.05, format="%.2f")
    cost = ovr(o6, "number_input", "Closing costs (% of new loan)", 1.5, "ovr_cost", step=0.25)
    shift = ovr(o7, "number_input", "Rate shock (bp)", 0, "ovr_shift", step=25,
                help="Adds basis points to the new loan's all-in rate (forward index + spread). Example: 100 = rates 1% above the forward curve at the refi date.")
    today_noi = ovr(o8, "number_input", "Today's NOI ($)", float(x.noi_test), "ovr_noi", step=10_000.0, format="%.0f",
                    help="Default: the NOI the engine uses (source above). NCF moves with it at the loan's NCF / NOI ratio.")
    o9, o10, _ = st.columns([1, 1, 2])
    all_in_box = o10.number_input("All-in rate (%)", value=None, min_value=0.0, step=0.25, format="%.2f", key=K("ovr_all_in"),
                                  help="Blank = forward index + spread. When filled it replaces both for the new loan; Rate shock still moves the +/-100 bp scenarios.")
    lo_date = min(pd.Timestamp(ui.ASOF), x.test_date).date()
    test_date = ovr(o9, "date_input", "Test date", x.test_date.date(), "ovr_test_date", min_value=lo_date,
                    max_value=pd.Timestamp("2060-12-31").date(), help="Default: maturity, or the anticipated repayment date. The balloon is re-run to this date.")
    ov = {"dscr_min": dscr, "dy_min": dy / 100 if dy > 0 else float("nan"), "ltv_max": ltv / 100, "cap": cap / 100,
          "spread": spread / 100, "cost_pct": cost / 100, "rate_shift": shift / 10_000, "noi_growth": growth / 100}
    defaults = {"dscr_min": base.dscr_min, "dy_min": base.dy_min, "ltv_max": base.ltv_max, "cap": base.cap,
                "spread": base.spread, "cost_pct": 0.015, "rate_shift": 0.0, "noi_growth": default_growth}

    def same(a, b):
        return (pd.isna(a) and pd.isna(b)) or (pd.notna(a) and pd.notna(b) and abs(a - b) < 1e-6)
    changed = {k: v for k, v in ov.items() if not same(v, defaults[k])}
    if all_in_box is not None:  # fix 24e
        changed["all_in"] = all_in_box / 100
        defaults["all_in"] = float(base.all_in)
    loan_ov = {k: v for k, v, d in [("today_noi", today_noi, float(x.noi_test)), ("test_date", pd.Timestamp(test_date), x.test_date)]
               if (abs(v - d) > 0.5 if k == "today_noi" else v != d)}
    st.markdown("**Flag cutoffs**")
    k1, k2, k3, k4 = st.columns(4)
    cut = {"hidden_stress_dscr": k1.number_input(flags.CUTOFF_LABELS["hidden_stress_dscr"] + " (x)", value=flags.CUTOFFS["hidden_stress_dscr"], step=0.05, key=K("cut_hs")),
           "stale_ltv": k2.number_input(flags.CUTOFF_LABELS["stale_ltv"] + " (%)", value=flags.CUTOFFS["stale_ltv"] * 100, step=5.0, key=K("cut_ltv")) / 100,
           "stale_value_drop": k3.number_input(flags.CUTOFF_LABELS["stale_value_drop"] + " (%)", value=flags.CUTOFFS["stale_value_drop"] * 100, step=5.0, key=K("cut_drop")) / 100,
           "noi_risk_dscr": k4.number_input(flags.CUTOFF_LABELS["noi_risk_dscr"] + " (x)", value=flags.CUTOFFS["noi_risk_dscr"], step=0.05, key=K("cut_noi"))}
    cut_changed = {k: v for k, v in cut.items() if not same(v, flags.CUTOFFS[k])}

row0 = row  # as filed: the Default and Flat NOI stress columns use it
row = refi.adjust_loan(row, noi=loan_ov.get("today_noi"), test_date=loan_ov.get("test_date"))  # Today's NOI / Test date overrides
x = row.iloc[0]
run_ov = {**changed, "noi_growth": growth / 100}  # always pass growth: the default may be the projected rate, not 0
res = refi.run(row, cal, ui.ASOF, structure, amort, overrides=run_ov, hurdle_basis=basis)
fl = flags.compute(row, res, cut_changed).iloc[0]
cur = res.iloc[0]
line_slot.markdown(refi.structure_line(cur))
full = {**x.to_dict(), **cur.to_dict(), "flags": fl["flags"],
        "noi_basis": refi.growth_label(growth / 100, x.growth_proj, x.hist_growth_level, x.hist_growth_n)}
stress = refi.run(row0, cal, ui.ASOF, overrides={"noi_growth": 0.0}).iloc[0]  # Default scenario, NOI held flat


def show(k, v):
    """One override value in plain units."""
    if k in ("dscr_min", "hidden_stress_dscr", "noi_risk_dscr"):
        return f"{v:.2f}x"
    if k == "dy_min":
        return "none" if pd.isna(v) else f"{v * 100:.1f}%"
    if k in ("ltv_max", "stale_ltv", "stale_value_drop"):
        return f"{v * 100:.0f}%"
    if k in ("cap", "spread", "cost_pct", "all_in"):
        return f"{v * 100:.2f}%"
    if k == "noi_growth":
        return export.pct_yr(v)
    if k == "today_noi":
        return ui.m(v)
    return f"{pd.Timestamp(v):%Y-%m-%d}"


DEFAULT_OF = {**defaults, "today_noi": float(orig.noi_test), "test_date": orig.test_date, **flags.CUTOFFS}
choices = ([f"New-loan structure like-for-like \u2192 {structure}"] if structure != "like-for-like" else []) + \
          ([f"Amortization {refi.AMORT_CHOICES[0]} \u2192 {amort}"] if amort != refi.AMORT_CHOICES[0] else []) + \
          (["Hurdles lender limit \u2192 typical lender"] if basis != "limit" else []) + \
          [f"Rate shock {v * 1e4:+.0f} bp" if k == "rate_shift" else f"{LABELS[k]} {show(k, DEFAULT_OF[k])} \u2192 {show(k, v)}"
           for k, v in {**changed, **loan_ov, **cut_changed}.items()]
type_name = {"MF": "multifamily", "MH": "manufactured housing", "SS": "self storage"}.get(x.ptype) or \
    {"RT": "retail", "OF": "office", "LO": "lodging", "MU": "mixed use", "IN": "industrial"}.get(x.ptype, "all-property")

# ----- result (shown first) -----
with result_box:
    full["scenario_header"] = "Results - User Override Scenario" if choices else "Results - Default Scenario"
    full["scenario_line"] = (" \u00b7 ".join([*choices, "everything else default"]) if choices
                             else export.scenario_line(full, structure, growth / 100, x.growth_proj))
    st.header(full["scenario_header"])
    st.markdown(full["scenario_line"])
    st.caption(export.sizing_line(cur, type_name, basis, [k for k in changed if k in ("dscr_min", "dy_min", "ltv_max")]))
    st.markdown(export.answer_sentence({**full, "dscr_now": fl["dscr_now"]}))
    with st.container(border=True):
        COLORS = {"red": "#B23A3A", "green": "#2E7D4F", None: "#1F3A5F"}
        for col, (label, value, note, color) in zip(st.columns(5), export.card_cells(full)):
            col.markdown(f'<div style="font-size:0.85rem;color:#5A6B80">{label}</div><div style="font-size:2.1rem;font-weight:700;'
                         f'line-height:1.15;color:{COLORS[color]}">{value}</div><div style="font-size:0.8rem;color:#5A6B80">{note}</div>',
                         unsafe_allow_html=True)
    st.caption(cur.be_note + (" Floating results are before hedging cost (no caps or floors)." if cur.s_rate_type == "floating" else ""))
    chips = " ".join(f":red-badge[{n}]" for k, n in ui.FLAG_NAMES.items() if fl[k]) or ":green-badge[No flags]"
    st.markdown(chips + (" :gray-badge[Payment step-up]" if fl["f_step_up"] else ""))
    if export.ss_history(full):
        st.caption(export.ss_history(full))
    reasons = [f"{n}: {fl[k.replace('f_', 'why_')]}" for k, n in ui.FLAG_NAMES.items() if fl[k]]
    if fl["f_step_up"]:
        reasons.append(f"Payment step-up (context): {fl['why_step_up']}")
    for t in reasons:
        st.caption(t)

# ----- comparison, then details -----
if choices:
    U = "User Override Scenario"
    ROWS = ["New-loan structure", "Hurdle basis", "Min DSCR", "Min debt yield", "Max LTV", "Cap rate", "Spread", "All-in rate",
            "Closing costs", "Rate shock", "NOI growth to test date", "Today's NOI", "Test date",
            "NOI at test date", "Max new loan", "Refi gap", "Refi gap % of balloon", "Binding test", "Break-even all-in rate"]

    def col(v, hb, cost_pct, shock_bp, g, noi, date):
        return [f"{v.s_term:.0f}-year {v.s_rate_type}, {refi.amort_text(v)}", hb, f"{v.dscr_min:.2f}x",
                "none" if pd.isna(v.dy_min) else ui.p(v.dy_min, 2), ui.p(v.ltv_max, 1), ui.p(v.cap, 2), ui.p(v.spread, 2),
                ui.p(v.all_in, 2), ui.p(cost_pct, 2), f"{shock_bp:+.0f} bp", f"{g * 100:.2f}%/yr", ui.m(noi), f"{date:%Y-%m-%d}",
                ui.m(v.noi_at_test), export.max_loan_text(v.max_loan), ui.gm(v.gap), ui.gp(v.gap_pct), v.binding, refi.break_even_text(v)]
    hb = "Typical lender (median)" if basis == "median" else "Lender limit"
    comp = pd.DataFrame({"": ROWS,
                         "Default": col(default_res, "Lender limit", 0.015, 0, default_growth, orig.noi_test, orig.test_date),
                         "Flat NOI stress": col(stress, "Lender limit", 0.015, 0, 0.0, orig.noi_test, orig.test_date),
                         U: col(cur, hb, cost / 100, shift, growth / 100, x.noi_test, x.test_date)})
    hl = (comp.Default != comp[U]) & (comp.index < ROWS.index("NOI at test date"))  # assumption rows only
    st.markdown(f"**Default vs {U}**")
    st.table(comp.style.apply(lambda c: ["font-weight:700;background-color:#FFF1C2" if c.name == U and h else "" for h in hl], axis=0),
             hide_index=True)
    st.caption(f"Highlighted = overridden. Default: like-for-like, hurdles at the lender's limit, {refi.NOI_BASES[noi_basis]} NOI. "
               f"Flat NOI stress: the Default scenario with today's NOI held flat to the test date.")
else:
    st.caption("Flat NOI stress (the Default scenario with today's NOI held flat to the test date): " + (
        f"gap {ui.m(stress.gap)} ({ui.p(stress.gap_pct)} of the balloon), binding test {stress.binding}." if stress.gap > 0
        else f"refi gap $0, surplus {ui.m(-stress.gap)}."))

st.subheader("Details")
with st.expander("Step by step"):
    ui.dataframe(pd.DataFrame(export.loan_rows(full), columns=["Step", "Value", "Source"]), hide_index=True, width="stretch")
    st.caption(f"Balloon: whole-loan balance {ui.m(x.whole_bal)} at coupon {ui.p(x.rate, 3)}, "
               f"{'interest-only to the test date' if x.io_full else f'IO {x.io_term:.0f} months, amortization {x.amort_term:.0f} months'}; "
               f"{x.months_to_test:.0f} months from the {x.report_end:%Y-%m-%d} report to the {export.basis_text(x.test_basis)} on {x.test_date:%Y-%m-%d}. "
               f"Constant k = {cur.k * 100:.3f}%. Source filing: accession {x.accession}, filed {x.filing_date}.")
with st.expander("Scenarios"):
    cap_up = refi.run(row, cal, ui.ASOF, structure, amort, overrides={**run_ov, "cap_shift": 0.005}, hurdle_basis=basis).iloc[0]
    cap_dn = refi.run(row, cal, ui.ASOF, structure, amort, overrides={**run_ov, "cap_shift": -0.005}, hurdle_basis=basis).iloc[0]
    ui.dataframe(pd.DataFrame({
        "Scenario": ["Forward base", "Rate +100 bp", "Rate -100 bp", "Today's rates (reference)", "Cap rate +50 bp", "Cap rate -50 bp"],
        "All-in rate": [ui.p(cur.all_in, 2), ui.p(cur.all_in + 0.01, 2), ui.p(cur.all_in - 0.01, 2), ui.p(cur.today_rate, 2), ui.p(cur.all_in, 2), ui.p(cur.all_in, 2)],
        "Cap rate": [ui.p(cur.cap, 2)] * 4 + [ui.p(cap_up.cap, 2), ui.p(cap_dn.cap, 2)],
        "Refi gap % of balloon": [ui.gp(v) for v in (cur.gap_pct, cur.gap_up100, cur.gap_down100, cur.gap_today, cap_up.gap_pct, cap_dn.gap_pct)],
    }), hide_index=True)
with st.expander("Download"):
    st.download_button("Download one-page PDF", export.loan_pdf(full, ui.ASOF), f"refi_gap_{loan_id}.pdf", "application/pdf")
    if x.ptype not in ("OF", "RT", "IN", "WH", "MU", "HC"):
        st.caption("NOI at risk applies only to office, retail, industrial, warehouse, mixed use and healthcare.")
    st.caption(f"Flag source: filing accession {orig.accession} (CIK {orig.cik}), filed {orig.filing_date}.")
ui.footer()
