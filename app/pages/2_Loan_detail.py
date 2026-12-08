"""Screen 2: one loan. Result first (answer, result card, flags), then the existing loan, the refinance assumptions and
the details (step by step, scenarios, PDF). Every input is keyed by loan, so nothing carries from one loan to the next."""
import re

import pandas as pd
import streamlit as st
import ui

from rgr import export, flags, normalize, refi, terms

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
nprops = pool.set_index("loan_id").nprops
loan_id = st.selectbox("Loan", ids, key="loan_pick", format_func=lambda i: f"{terms.display_name(names.get(i), nprops.get(i))} ({i})")
row = pool[pool.loan_id == loan_id].reset_index(drop=True)
x = row.iloc[0]
orig = x  # as filed, before the Today's NOI / Test date overrides
K = lambda name: f"{name}_{loan_id}"  # every input keyed by loan: values never carry to another loan

if x.bucket == "distressed":
    st.warning(f"Already distressed: {x.bucket_reason}. Shown for reference; not ranked.")
place = ", ".join(t for t in [x.city, f"{x.state if pd.notna(x.state) else ''} {x.zip if pd.notna(x.zip) else ''}".strip()] if pd.notna(t) and t)
st.markdown(f"**{terms.display_name(x['name'], x.nprops)}**" + (f", {place}" if place else "") + f" | {terms.type_name(x.ptype)} | {x.deals}")

result_box = st.container()  # filled once the inputs below are read; shown first

# ----- existing loan (as filed) -----
STATUS = {"0": "current", "A": "in grace period", "B": "in grace period"}


def d8(t):
    return "none" if pd.isna(t) else f"{pd.Timestamp(t):%Y-%m-%d}"


companion = x.whole_bal - x.balance_public if x.whole_bal - x.balance_public > 0.5 else 0.0
split = companion > 0 or x.n_rows > 1 or x.structure in normalize.PIECE_CODES
SENIOR_NOTE = ("senior pari passu notes only; B-notes and mezzanine are excluded (not in public data), so for an A/B loan the "
               "balloon and gap are a floor")
# fix 41a: a blank amortization term on an amortizing loan is sized on 360 months (normalize.payment_terms); say so
amort_txt = "360 months (assumed; not in the filing)" if x.amort_assumed and not x.io_full else terms.months(x.amort_term)
amort_phrase = ("360-month amortization (assumed; not in the filing)" if x.amort_assumed and not x.io_full
                else f"{x.amort_term:.0f}-month amortization")
io_now = ("interest-only to maturity" if x.io_full
          else terms.months(max(x.io_left, 0)) if pd.notna(x.io_left) else "not found")
panel = [
    ("Coupon", ui.p(x.rate, 3), "currentInterestRatePercentage"),
    ("Rate type", x.rate_type, "rate-reset fields / ARM margin (every filer reports rate type code 1)"),
    ("Accrual basis", "Actual/360" if x.act360 else "not Actual/360", "interestAccrualMethodCode (3 = Actual/360)"),
    ("Origination date", d8(x.orig_date) + (" (estimated)" if str(x.get("orig_date_source", "reported")).startswith("estimated") else ""),
     "originationDate" if x.get("orig_date_source", "reported") == "reported" else f"originationDate blank in the filing; {x.orig_date_source}"),
    ("Maturity date", d8(x.mat), "maturityDate"),
    ("Anticipated repayment date", d8(x.ard), "hyperAmortizingDate"),
    ("Test date", f"{d8(x.test_date)} ({export.basis_text(x.test_basis)})", "Anticipated repayment date if any, else maturity (later post-modification maturity if moved)"),
    ("Original term", terms.months(x.orig_term), "originalTermLoanNumber"),
    ("IO period", "full term" if x.io_full else terms.months(x.io_term) if x.io_term > 0 else "none", "originalInterestOnlyTermNumber"),
    ("IO months remaining", io_now, f"as of the {d8(x.report_end)} report"),
    ("Amortization term", "none (interest-only)" if x.io_full and (pd.isna(x.amort_term) or x.amort_term == 0)
     else f"{amort_txt} ({x.amort_left:.0f} remaining)", "originalAmortizationTermNumber"),
    ("Original balance, public pieces" if companion > 0 else "Original whole-loan balance",
     ui.m(x.whole_orig_amt) + (" (estimated)" if x.get("orig_amt_est") else ""),
     (f"originalLoanAmount summed over the {x.n_rows:.0f} public pieces" if x.n_rows > 1 else "originalLoanAmount")
     + ("; where a piece files one property's allocated amount below today's balance, its balance at securitization is used" if x.get("orig_amt_est") else "")),
    *([("Original whole loan (estimated)", ui.m(x.whole_orig_amt * x.whole_bal / x.balance_public),
        "estimated: public original x (current whole loan / current public pieces)")]
      if companion > 0 and pd.notna(x.whole_orig_amt) else []),
    ("Current whole-loan balance", ui.m(x.whole_bal) + (f" ({SENIOR_NOTE})" if split else ""), x.whole_bal_method or ""),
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
            f"IO {terms.months(x.io_term)}, then {amort_phrase}" if x.io_term > 0 else amort_phrase)
e1.markdown(f"**Coupon:** {ui.p(x.rate, 3)}, {x.rate_type}  \n"
            f"**{'Anticipated repayment date' if pd.notna(x.ard) else 'Maturity'}:** {d8(x.test_date)}" + (f" (maturity {d8(x.mat)})" if pd.notna(x.ard) else "") + "  \n"
            f"**Payments:** {term_txt}  \n"
            f"**Whole-loan balance:** {ui.m(x.whole_bal)}" + (f" ({SENIOR_NOTE})" if split else ""))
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


structs = [s for s in refi.STRUCTURES if x.ptype in ("MF", "MH") or "Agency" not in s]
c1, c2, c3 = st.columns(3)
structure, amort = ui.structure_controls(K, (c1, c2), structs, refi.AMORT_CHOICES, refi.AMORT_CHOICES[0])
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
t2.button("Reset to defaults", key=K("reset"), on_click=ui.reset_keys, args=(f"_{loan_id}",), help="Clear every change on this loan")
base = refi.run(row, cal, ui.ASOF, structure, amort, hurdle_basis=basis).iloc[0]  # hurdles and rates only: NOI basis does not move them
default_res = refi.run(row, cal, ui.ASOF, overrides={"noi_growth": default_growth}).iloc[0]

LABELS = {**ui.OVR_LABELS, "noi_growth": "NOI growth to test date", "today_noi": "Today's NOI", "test_date": "Test date",
          "hidden_stress_dscr": "Hidden stress cutoff", "stale_ltv": "Stale value LTV cutoff", "stale_value_drop": "Stale value drop cutoff",
          "noi_risk_dscr": "NOI at risk cutoff"}
with st.expander("Overrides (blank = default shown)"):
    changed, defaults = ui.rate_hurdle_controls(K, base)
    if not ui.same(growth / 100, default_growth):
        changed["noi_growth"] = growth / 100
    defaults["noi_growth"] = default_growth
    o8, o9, _, _ = st.columns(4)
    today_noi = ui.ovr(K, o8, "number_input", "Today's NOI ($)", float(x.noi_test), "ovr_noi", step=10_000.0, format="%.0f",
                       help="Default: the NOI the engine uses (source above). NCF moves with it at the loan's NCF / NOI ratio.")
    lo_date = min(pd.Timestamp(ui.ASOF), x.test_date).date()
    test_date = ui.ovr(K, o9, "date_input", "Test date", x.test_date.date(), "ovr_test_date", min_value=lo_date,
                    max_value=pd.Timestamp("2060-12-31").date(), help="Default: maturity, or the anticipated repayment date. The balloon is re-run to this date.")
    loan_ov = {k: v for k, v, d in [("today_noi", today_noi, float(x.noi_test)), ("test_date", pd.Timestamp(test_date), x.test_date)]
               if (abs(v - d) > 0.5 if k == "today_noi" else v != d)}
    st.markdown("**Flag cutoffs**")
    k1, k2, k3, k4 = st.columns(4)
    cut = {"hidden_stress_dscr": k1.number_input(flags.CUTOFF_LABELS["hidden_stress_dscr"] + " (x)", value=flags.CUTOFFS["hidden_stress_dscr"], step=0.05, key=K("cut_hs")),
           "stale_ltv": k2.number_input(flags.CUTOFF_LABELS["stale_ltv"] + " (%)", value=flags.CUTOFFS["stale_ltv"] * 100, step=5.0, key=K("cut_ltv")) / 100,
           "stale_value_drop": k3.number_input(flags.CUTOFF_LABELS["stale_value_drop"] + " (%)", value=flags.CUTOFFS["stale_value_drop"] * 100, step=5.0, key=K("cut_drop")) / 100,
           "noi_risk_dscr": k4.number_input(flags.CUTOFF_LABELS["noi_risk_dscr"] + " (x)", value=flags.CUTOFFS["noi_risk_dscr"], step=0.05, key=K("cut_noi"))}
    cut_changed = {k: v for k, v in cut.items() if not ui.same(v, flags.CUTOFFS[k])}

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


show = ui.show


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
            col.markdown(f'<div style="font-size:0.85rem;color:#5A6B80">{label}</div><div style="font-size:clamp(1.1rem,2.3vw,2.1rem);'
                         f'white-space:nowrap;font-weight:700;line-height:1.15;color:{COLORS[color]}">{value}</div><div style="font-size:0.8rem;color:#5A6B80">{note}</div>',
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
    hb = "Typical lender (median)" if basis == "median" else "Lender limit"
    col = ui.scenario_col
    comp = pd.DataFrame({"": ui.SCENARIO_ROWS,
                         "Default": col(default_res, "Lender limit", 0.015, 0, default_growth, orig.noi_test, orig.test_date),
                         "Flat NOI stress": col(stress, "Lender limit", 0.015, 0, 0.0, orig.noi_test, orig.test_date),
                         U: col(cur, hb, changed.get("cost_pct", 0.015), changed.get("rate_shift", 0.0) * 1e4, growth / 100, x.noi_test, x.test_date)})
    st.markdown(f"**Default vs {U}**")
    ui.compare_table(comp, U)
    st.caption(f"Highlighted = overridden. Default: like-for-like, hurdles at the lender's limit, {refi.NOI_BASES[noi_basis]} NOI. "
               f"Flat NOI stress: the Default scenario with today's NOI held flat to the test date.")
else:
    st.caption("Flat NOI stress (the Default scenario with today's NOI held flat to the test date): " + (
        "the refi test can't run (no NOI reported)." if pd.isna(stress.gap) else
        f"gap {ui.m(stress.gap)} ({ui.p(stress.gap_pct)} of the balloon), binding test {stress.binding}." if stress.gap > 0
        else f"refi gap $0, surplus {ui.m(-stress.gap)}."))

st.subheader("Details")
with st.expander("Step by step"):
    ui.dataframe(pd.DataFrame(export.loan_rows(full), columns=["Step", "Value", "Source"]), hide_index=True, width="stretch")
    st.caption(f"Balloon: whole-loan balance {ui.m(x.whole_bal)} at coupon {ui.p(x.rate, 3)}, "
               f"{'interest-only to the test date' if x.io_full else f'IO {terms.months(x.io_term)}, amortization {amort_txt}'}; "
               + (f"{'matured' if x.test_basis != 'ARD' else 'reached the anticipated repayment date'} on {x.test_date:%Y-%m-%d}, "
                  f"before the {x.report_end:%Y-%m-%d} report. " if x.months_to_test < 0 else
                  f"{terms.months(x.months_to_test)} from the {x.report_end:%Y-%m-%d} report to the {export.basis_text(x.test_basis)} on {x.test_date:%Y-%m-%d}. ")
               + f"Constant k = {cur.k * 100:.3f}%. Source filing: accession {x.accession}, filed {x.filing_date}.")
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
