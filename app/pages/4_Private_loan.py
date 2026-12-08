"""Screen 4: one private loan. Upload a PDF (AI extraction) or type the terms; one Run click commits every value.
With no existing loan in the documents (a sale OM), the page runs sizing mode instead of the refi test (fix 6).
Every input key carries a generation number, bumped by Reset all and by each extraction, so no value carries over."""

import pandas as pd
import streamlit as st
import ui

from rgr import ai, cohort, export, flags, growth, private, refi, terms
from rgr.filters import PTYPES
from rgr.normalize import LONG_LEASE_TYPES

ui.header("Private loan", "Upload an OM, rent roll, T-12 or loan documents, or type the numbers in. If there's a loan, see whether it "
          "can refinance at maturity. If there isn't, see how much debt the property supports.")
st.caption("Files you upload are sent to the Anthropic API for extraction and are not stored by this tool. One property per run; up to about 100 pages per file.")
ss = st.session_state
ss.setdefault("gen", 0)
ss.setdefault("upl", 0)
CLEAR = ("ex", "private_inputs", "private_growth", "private_missing")


def reset_all():
    for k in CLEAR:
        ss.pop(k, None)
    ss.gen += 1
    ss.upl += 1


st.button("Reset all", on_click=reset_all, help="Clear every field, the uploaded files and the result")
G = lambda name: f"{name}_{ss.gen}"
TENANT_COLS = {"name": "Tenant", "sf": "Square feet", "lease_expiration": "Lease expiration", "annual_rent": "Annual rent"}

# ----- upload and extract -----
files = st.file_uploader("Documents, PDF only (OM, T-12, rent roll, term sheet, loan agreement or note, servicer statement)",
                         type=["pdf"], accept_multiple_files=True, key=f"files_{ss.upl}")
key_ok = ai.get_key() is not None
if not key_ok:
    st.info(ai.NOT_CONFIGURED)
if st.button("Extract fields with AI", disabled=not (files and key_ok)):
    with st.spinner("Reading documents..."):
        try:
            out, msg = ai.extract([(f.name, f.getvalue()) for f in files])
        except Exception as e:  # noqa: BLE001 - any API or file error is shown; manual entry keeps working
            out, msg = None, f"Extraction failed: {e}"
    if out is None:
        st.error(msg)
    else:  # clear every field before filling (fix 3): new generation, no stale result
        for k in CLEAR:
            ss.pop(k, None)
        ss.ex = out
        ss.gen += 1
        st.rerun()
ex = ss.get("ex", {})
NO_DATA = "No property or loan data found in this document. Upload an OM, rent roll, T-12, term sheet or loan agreement."
if ex and not any((ex.get(k) or {}).get("value") for k in ai.FIELDS) and not ex.get("noi_candidates") and not ex.get("tenants"):
    st.warning(NO_DATA)


def val(k):
    v = ex.get(k) if isinstance(ex.get(k), dict) else {}
    return v.get("value")


def num(s):
    """Parse a typed or extracted number: commas, $, % and K / M / bn / million allowed (fixes 4, 40f).
    Anything else is None (left blank for the user), never a number read without its scale."""
    try:
        return private.parse_amount(None if s is None else str(s).replace("%", ""))
    except ValueError:
        return None


def fmt(v, d=0):
    return "" if v is None or pd.isna(v) else f"{v:,.{d}f}"


def date(s):
    d = pd.to_datetime(s, errors="coerce") if s else pd.NaT
    return None if pd.isna(d) else d.date()


def where(k):
    """Where an extracted value came from, or why it is blank."""
    v = ex.get(k)
    if not isinstance(v, dict) or v.get("value") is None:
        return "not found in documents" if ex else ""
    alts = [a for a in ex.get("alternatives", []) if a.get("field") == k]
    alt = "; also " + "; ".join(f"{a['value']} ({a['document']} p.{a.get('page')})" for a in alts) if alts else ""
    label = "Inferred from rent roll (estimated; confirm): " if str(v.get("quote") or "").lower().startswith(ai.INFERRED) else ""
    return f"{label}{v.get('document')}, p.{v.get('page')}: \"{v.get('quote')}\"{alt}"


def source_of(k, entered):
    """Step-by-step source label (fix 8): the document and page when the value is the extracted one, else 'entered'."""
    v = ex.get(k)
    if isinstance(v, dict) and v.get("value") is not None:
        same = (num(v["value"]) == entered) if isinstance(entered, float) else str(v["value"]).strip().lower() == str(entered).strip().lower()
        if same:
            return f"{v.get('document')}, p.{v.get('page')}"
    return "entered"


# ----- NOI basis (outside the form so the pro forma box can appear only when pro forma is chosen) -----
st.subheader("NOI basis")
rank = {k: i for i, k in enumerate(ai.NOI_KINDS)}
cands = [dict(c, amount=num(c.get("amount")), months_covered=num(c.get("months_covered"))) for c in (ex.get("noi_candidates") or [])]
cands = sorted([c for c in cands if c["amount"]], key=lambda c: rank.get(c["kind"], 9))
cands = [c for i, c in enumerate(cands) if (c["kind"], c["amount"]) not in {(e["kind"], e["amount"]) for e in cands[:i]}]  # drop repeats
noi_default, noi_note, kind = None, "entered", "entered"
if cands:
    pick = st.radio("NOI basis: every NOI found in the documents (default: T-12 actual, then in-place, then Year 1 pro forma)",
                    range(len(cands)), key=G("noi_pick"),
                    format_func=lambda i: f"{cands[i]['kind']}: ${cands[i]['amount']:,.0f}, {cands[i].get('document')} p.{cands[i].get('page')}",
                    help="Switching re-runs the result.")
    c = cands[pick]
    months = c.get("months_covered") or 12
    noi_default, factor = private.annualize_t12(c["amount"], months) if months != 12 else (c["amount"], 1.0)
    kind = c["kind"]
    noi_note = (f"{ai.NOI_KIND_TEXT.get(kind, kind).split(' (')[0]}, {c.get('document')} p.{c.get('page')}"
                + (f"; annualized x {factor:.3f} ({months:g} months)" if factor != 1 else ""))
    pro_forma = kind == "Year 1 pro forma"
    accept_pf = st.checkbox("I accept a Year 1 pro forma NOI (projected, not actual)", key=G("accept_pf")) if pro_forma else True
else:
    pick, pro_forma, accept_pf = None, False, True
    st.caption("No NOI found in documents: enter the annual NOI below." if ex else "Enter the annual NOI below, or upload a T-12, rent roll or OM.")

# ----- NOI growth button (outside the form: it fills the growth box) -----
ptype_now = ss.get(G("ptype")) or val("property_type")
zip_now = ss.get(G("zip")) or val("zip") or ""
zm = ui.zip_map()
hit = zm[zm.zip == str(zip_now).zfill(5)[:5]]
loc = pd.DataFrame({"ptype": [ptype_now], "cbsa": [hit.cbsa.iloc[0] if len(hit) else None], "state": [(ss.get(G("state")) or val("state") or "").upper() or None]})
hist_g, hist_level, hist_n = growth.private_growth(loc, *ui.growth_inputs()) if ptype_now in PTYPES else (0.0, "not found", 0)
if st.button("Fill historical NOI growth", help="Median same-store NOI growth for this type and metro, measured in the filings, trimmed to the "
             "5th-95th percentile within type (history, not a forecast). Same rate as the Projected NOI basis on public loans. "
             "Uses the property type and zip as last run."):
    ss.private_growth = hist_g * 100
ss.setdefault("private_growth", 0.0)

# ----- every input in one form: one Run click commits them all (fix 1) -----
types = list(PTYPES)
with st.form(G("private_form")):
    st.subheader("Loan and property")

    def row(widget, k):
        widget()
        if where(k):
            st.caption(where(k))

    a1, a2 = st.columns(2)
    with a1:
        pt_guess = val("property_type")
        row(lambda: st.selectbox("Property type", types, index=types.index(pt_guess) if pt_guess in types else None, key=G("ptype"),
                                 format_func=terms.type_name), "property_type")
        row(lambda: st.text_input("Property name", value=val("name") or "", key=G("name")), "name")
        row(lambda: st.text_input("Zip code", value=val("zip") or "", key=G("zip")), "zip")
        row(lambda: st.text_input("State (two letters)", value=val("state") or "", key=G("state")), "state")
        row(lambda: st.date_input("Origination date", value=date(val("orig_date")), key=G("orig")), "orig_date")
        row(lambda: st.date_input("Maturity date", value=date(val("maturity_date")), key=G("mat")), "maturity_date")
        row(lambda: st.date_input(f"{terms.ARD.capitalize()} (if any; the test uses it)", value=date(val("ard_date")), key=G("ard")), "ard_date")
    with a2:
        row(lambda: st.text_input("Current balance ($)", value=fmt(num(val("current_balance"))), key=G("cur_bal")), "current_balance")
        row(lambda: st.text_input("Original balance ($), used if current balance is blank", value=fmt(num(val("orig_balance"))), key=G("orig_bal")), "orig_balance")
        row(lambda: st.text_input("Coupon (%)", value=fmt(num(val("coupon_pct")), 3), key=G("coupon")), "coupon_pct")
        row(lambda: st.radio("Rate type", ["fixed", "floating"], horizontal=True, key=G("rtype"),
                             index=1 if (val("rate_type") or "").lower().startswith("float") else 0), "rate_type")
        row(lambda: st.text_input("Interest-only months (original)", value=fmt(num(val("io_months"))) or "0", key=G("io")), "io_months")
        row(lambda: st.text_input("Amortization months (0 = full interest-only)", value=fmt(num(val("amort_months"))), key=G("amort")), "amort_months")

    st.subheader("NOI")
    st.text_input("Annual NOI ($)", value=fmt(noi_default), key=G(f"noi_{pick}"), help="Filled from the NOI basis above; edit to override.")
    st.caption(f"Source: {noi_note}" if cands else "Source: entered")

    st.subheader("Optional")
    o1, o2, o3, o4 = st.columns(4)
    o1.text_input("NRA (SF)", value=fmt(num(val("nra_sf"))), key=G("nra"))
    o2.text_input("Units / rooms", value=fmt(num(val("units"))), key=G("units"))
    o3.text_input("Total revenue ($/yr)", value=fmt(num(val("total_revenue"))), key=G("revenue"))
    o4.text_input("Reserves ($/yr), NOI to NCF", key=G("reserves"),
                  help="Blank = default: S&P per-unit / per-SF / % of revenue by type, else the type's median NCF / NOI from the filings (estimated).")
    o5, o6, o7, _ = st.columns(4)
    o5.text_input("Appraised value ($)", value=fmt(num(val("appraised_value"))), key=G("value"))
    o6.text_input("Asking price ($)", value=fmt(num(val("asking_price"))), key=G("asking"), help="Sizing mode uses it as the value for the LTV test.")
    o7.text_input("Other debt due at maturity ($), added to the balloon", value=fmt(num(val("other_debt_at_maturity"))), key=G("other"))

    st.markdown("**Rent roll**")
    tenants = pd.DataFrame(ex.get("tenants") or [], columns=["name", "sf", "lease_expiration", "annual_rent"])[["name", "sf", "lease_expiration", "annual_rent"]]
    tenants["sf"] = tenants.sf.map(lambda s: fmt(num(s)))  # text cells: blanks stay blank (never "None"), commas shown
    tenants["annual_rent"] = tenants.annual_rent.map(lambda s: fmt(num(s)))
    tenants = tenants.fillna("").astype(str).rename(columns=TENANT_COLS)
    st.data_editor(tenants, num_rows="dynamic", width="stretch", key=G("tenants"),
                   column_config={c: st.column_config.TextColumn(c) for c in TENANT_COLS.values()})
    st.caption("Feeds the NOI at risk flag (largest tenant's share of revenue) for office, retail, industrial, warehouse, mixed use "
               "and healthcare. It does not change the refi gap.")

    st.subheader("NOI growth and sizing date")
    g1, g2, g3 = st.columns([1, 1, 2])
    g1.number_input("NOI growth to test date (%/yr)", step=0.5, key="private_growth")
    g2.date_input("Sizing mode: also size at", value=pd.Timestamp("2028-12-01").date(), key=G("size_date"),
                  help="Used only when there is no existing loan (sizing mode).")
    g3.caption(f"Historical same-store NOI growth for this type and location: {hist_g * 100:.2f}%/yr ({hist_level}, {hist_n} loans). "
               "0 = Flat NOI (today's NOI held to the test date). History, not a forecast." if ptype_now in PTYPES
               else "Choose a property type and run once to see the historical rate.")
    reviewed = st.checkbox("I've reviewed the extracted values", key=G("reviewed")) if ex else True
    st.caption("Required for the refi test: property type, zip, origination date, balance (current, or original plus terms), coupon, "
               f"rate type, interest-only and amortization months, maturity or {terms.ARD}, NOI. With no balance, coupon or maturity, "
               "the page runs sizing mode (needs property type, zip and NOI).")
    run = st.form_submit_button("Run refi test", type="primary")


def tenant_rows():
    t = ss.get(G("tenants"))
    base = tenants.copy()
    if isinstance(t, dict):  # data_editor state: apply edits / additions / deletions
        base = base.drop(index=t.get("deleted_rows", []), errors="ignore")
        for i, ch in (t.get("edited_rows") or {}).items():
            for c, v in ch.items():
                base.loc[int(i), c] = v
        base = pd.concat([base, pd.DataFrame(t.get("added_rows") or [])], ignore_index=True)
    base["Square feet"] = base["Square feet"].map(num)
    base["Annual rent"] = base["Annual rent"].map(num)
    return base[base.Tenant.fillna("").astype(str).str.strip() != ""]


MONEY_FIELDS = {"cur_bal": "Current balance", "orig_bal": "Original balance", "noi": "Annual NOI", "revenue": "Total revenue",
                "reserves": "Reserves", "value": "Appraised value", "asking": "Asking price", "other": "Other debt due at maturity"}


def amount(k, label, bad):
    """Dollar box: K / M / bn suffixes read (fix 40f); anything unreadable is reported, never read as a smaller number."""
    try:
        return private.parse_amount(ss.get(G(k)))
    except ValueError as e:
        bad.append(f"{label}: {e}")
        return None


if run:  # validate and save the inputs; the result below is recomputed from them on every change (fixes 30, 32b)
    g = lambda k: ss.get(G(k))
    unread = []
    v = {"ptype": g("ptype"), "name": (g("name") or "").strip(), "zip": (g("zip") or "").strip(), "state": (g("state") or "").strip().upper(),
         "orig": g("orig"), "mat": g("mat"), "ard": g("ard"), "coupon": num(g("coupon")), "rtype": g("rtype"), "io": num(g("io")),
         "amort": num(g("amort")), "nra": num(g("nra")), "units": num(g("units")), "size_date": g("size_date"), "pick": pick,
         **{k: amount(f"noi_{pick}" if k == "noi" else k, lab, unread) for k, lab in MONEY_FIELDS.items()}}
    loan_given = any(v[k] for k in ("cur_bal", "orig_bal", "coupon", "mat"))
    need = {"property type": v["ptype"], "zip": v["zip"], "NOI": v["noi"]}
    if loan_given:
        need.update({"origination date": v["orig"], "balance (current or original)": v["cur_bal"] or v["orig_bal"], "coupon": v["coupon"],
                     "maturity date": v["mat"], "amortization months": v["amort"] is not None, "interest-only months": v["io"] is not None})
    missing = [k for k, ok in need.items() if not ok]
    if not reviewed:
        missing.append("tick 'I've reviewed the extracted values'")
    missing += unread + (private.input_problems(v, ui.ASOF) if loan_given else [])
    ss.private_missing = missing
    ss.private_inputs = None if missing else {**v, "mode": "refi" if loan_given else "sizing"}

if ss.get("private_missing"):
    st.error("Still needed: " + "; ".join(ss.private_missing))

v = dict(ss.get("private_inputs") or {})
if v and cands and pick != v["pick"]:  # fix 30: a new NOI choice re-runs with that NOI
    v["noi"], v["pick"] = noi_default, pick
if v and pro_forma and v["noi"] == noi_default and not accept_pf:
    st.error("Still needed: accept the Year 1 pro forma NOI (or pick another NOI basis)")
    v = {}
K = lambda name: f"{name}_pov{ss.gen}"  # override keys: cleared by Reset to defaults, Reset all and each extraction


def assumptions_table(r, tier_name, tier_src, struct_src, amort_src, value_src, res_amt, res_label, basis_txt, growth_rate, changed):
    """'Loan assumptions used' (fix 32b): every input of the new loan with the source of the value actually used (fix 33c)."""
    user = lambda k, src: "user override" if k in changed else src
    shock = r.all_in - r.index_rate - r.spread
    rate = (f"user all-in rate {r.all_in * 100:.2f}%" if r.all_in_user else
            f"{refi.index_label(r)} {r.index_rate * 100:.2f}% + {r.spread * 100:.2f}% spread"
            + (f" {shock * 1e4:+.0f} bp shock" if abs(shock) > 1e-9 else "") + f" = {r.all_in * 100:.2f}% all-in")
    rate_src = ("user override" if r.all_in_user else
                f"index: {refi.index_source(r)}; spread: {user('spread', r.spread_source)}" + ("; shock: user override" if "rate_shift" in changed else ""))
    io = "full term" if r.s_amort == "io" else f"{r.s_io_months:.0f}"
    rows = [("Lender tier", tier_name, tier_src),
            ("Structure", f"{r.s_term:.0f}-year {r.s_rate_type}", struct_src),
            ("Amortization", refi.amort_text(r), amort_src),
            ("Interest-only months", io, user("io_months", "follows the amortization choice") + ("; DSCR sized on the amortizing payment" if r.s_amort == "partial" else "")),
            ("Rate build", rate, rate_src),
            ("Min DSCR", f"{r.dscr_min:.2f}x", user("dscr_min", r.dscr_source)),
            ("Min debt yield", "not tested" if pd.isna(r.dy_min) else ui.p(r.dy_min, 1), user("dy_min", r.dy_source)),
            ("Max LTV", ui.p(r.ltv_max, 0), user("ltv_max", r.ltv_source)),
            ("Cap rate and value", f"{ui.p(r.cap, 2)}; value {ui.m(r.value)}", user("cap", value_src)),
            ("Closing costs", ui.p(changed.get("cost_pct", 0.015), 2), user("cost_pct", "assumption (Nick Unruh, 2026-12-02)")),
            ("Reserves", f"${res_amt:,.0f}/yr", user("reserves", res_label)),
            ("NOI basis and growth", f"{basis_txt}; growth {growth_rate * 100:.2f}%/yr", "NOI basis above; growth box in the form")]
    st.markdown("**Loan assumptions used**")
    st.table(pd.DataFrame(rows, columns=["Assumption", "Value", "Source"]), hide_index=True)

if v:
    res_amt, res_label = private.default_reserve(v["ptype"], v["nra"], v["units"], v["revenue"])
    if v["reserves"] is not None:
        res_amt, res_label = v["reserves"], "entered"
    elif pd.isna(res_amt):  # fix 7: no units / NRA / revenue -> type median NCF / NOI, labeled estimated
        res_amt, res_label = private.ncf_ratio_reserve(v["ptype"], v["noi"], ui.results())
    basis_txt = noi_note if cands and v["noi"] == noi_default else "entered"
    p_growth = (ss.private_growth or 0.0) / 100
    cal = ui.calibration()
    sizing = v["mode"] == "sizing"
    if sizing:
        dates = [pd.Timestamp(ui.ASOF), pd.Timestamp(v["size_date"])]
        size = lambda st_=None, am=None, ov=None, res=res_amt: private.size_with_engine(
            v["ptype"], v["state"], v["noi"], v["noi"] - res, v["asking"], dates, ui.recent_originations(), cal, ui.ASOF, st_, am,
            {"noi_growth": p_growth, **(ov or {})})
        default_res, info, d_struct, d_amort = size()
        structs, amorts = private.SIZING_STRUCTURES, private.SIZING_AMORTS
    else:
        f = {"name": v["name"], "ptype": v["ptype"], "zip": v["zip"], "state": v["state"], "orig_date": v["orig"], "mat": v["mat"],
             "ard": v["ard"], "cur_bal": v["cur_bal"], "orig_bal": v["orig_bal"], "rate": v["coupon"] / 100, "rate_type": v["rtype"],
             "io_term": v["io"] or 0, "amort_term": v["amort"] or 0, "noi": v["noi"], "reserves": res_amt, "other_debt": v["other"],
             "value": v["value"], "nra": v["nra"], "units": v["units"], "revenue": v["revenue"], "tenants": []}
        d = private.build_loan(f, ui.ASOF, ui.zip_map())
        default_res = refi.run(d, cal, ui.ASOF, overrides={"noi_growth": p_growth})
        d_struct, d_amort = "like-for-like", refi.AMORT_CHOICES[0]
        structs = [s for s in refi.STRUCTURES if v["ptype"] in ("MF", "MH") or "Agency" not in s]
        amorts = refi.AMORT_CHOICES
    for k, dflt in ((K("structure"), d_struct), (K("amort"), d_amort)):
        ss.setdefault(k, dflt)

    with st.expander("Overrides (blank = default shown)"):
        c1, c2, c3 = st.columns(3)
        structure, amort = ui.structure_controls(K, (c1, c2), structs, amorts, d_amort, help_text="Default: " + (
            f"{info['tier_name']} terms, {d_struct}, {d_amort}" if sizing else "like-for-like (same rate type, nearest standard term, same amortization)"))
        c3.button("Reset to defaults", key=K("reset"), on_click=ui.reset_keys, args=(f"_pov{ss.gen}",), help="Clear every override")
        if sizing:
            base = size(structure, amort)[0].iloc[0]
        else:
            base = refi.run(d, cal, ui.ASOF, structure, amort, overrides={"noi_growth": p_growth}).iloc[0]
        changed, defaults = ui.rate_hurdle_controls(K, base, reserves=res_amt)
    ov = {k: val for k, val in changed.items() if k != "reserves"}
    res_used = changed.get("reserves", res_amt)
    if sizing:
        cur_all, info, _, _ = size(structure, amort, ov, res_used)
        cur = cur_all.iloc[0]
    else:
        if "reserves" in changed:
            d = private.build_loan({**f, "reserves": res_used}, ui.ASOF, ui.zip_map())
        cur_all = refi.run(d, cal, ui.ASOF, structure, amort, overrides={**ov, "noi_growth": p_growth})
        cur = cur_all.iloc[0]
    overridden = bool(changed) or structure != d_struct or amort != d_amort
    choices = ([f"New-loan structure {d_struct} → {structure}"] if structure != d_struct else []) + \
              ([f"Amortization {d_amort} → {amort}"] if amort != d_amort else []) + \
              [f"Rate shock {val * 1e4:+.0f} bp" if k == "rate_shift" else f"{ui.OVR_LABELS[k]} {ui.show(k, defaults[k])} → {ui.show(k, val)}"
               for k, val in changed.items()]
    st.header(("Sizing mode" if sizing else "Result") + (" - User Override Scenario" if overridden else " - Default Scenario"))
    if overridden:
        st.markdown(" · ".join([*choices, "everything else default"]))
    st.markdown(f"**{refi.structure_line(cur)}**")

    if sizing:
        st.markdown("No existing loan entered or found, so there is no refi gap to test. Sizing mode: how much debt this property "
                    "supports. Upload a term sheet, loan agreement or note to run the refi test.")
        cols = st.columns(4)
        for col, (_, r) in zip(cols, cur_all.iterrows()):
            label = "Max loan today" if r.test_date == pd.Timestamp(ui.ASOF) else f"Max loan at {r.test_date:%Y-%m-%d}"
            col.metric(label, ui.m(r.max_loan))
        cols[2].metric("Binding test (today)", cur.binding)
        cols[3].metric("Lender tier (today)", info["tier_name"])
        cost = changed.get("cost_pct", 0.015)
        rows = [{"Date": f"{r.test_date:%Y-%m-%d}", "Lender tier": info["tier_name"], "Term": f"{r.s_term:.0f}-year {r.s_rate_type}",
                 "Amortization": refi.amort_text(r), "NOI": ui.m(r.noi_at_test), "NCF": ui.m(r.ncf_at_test), "All-in rate": ui.p(r.all_in, 2),
                 "Min DSCR": f"{r.dscr_min:.2f}x", "Min debt yield": "not tested" if pd.isna(r.dy_min) else ui.p(r.dy_min, 1),
                 "Max LTV": ui.p(r.ltv_max, 0), "Value for LTV": ui.m(r.value), "DSCR loan": ui.m(r.dscr_loan),
                 "Debt yield loan": "not tested" if pd.isna(r.dy_min) else ui.m(r.dy_loan), "LTV loan": ui.m(r.ltv_loan),
                 "Max loan": ui.m(r.max_loan), "Net of closing costs": ui.m(r.max_loan * (1 - cost)), "Binding test": r.binding}
                for _, r in cur_all.iterrows()]
        ui.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption(f"Tier: {info['tier_name']}. Source: {info['tier_source']} Hurdle cohort: {info['cohort']}. "
                   "No refi gap or hidden stress flags in sizing mode.")
        amort_src = ("interest-only: the structure is IO" if "(IO)" in structure and amort == ui.IO_CHOICE else
                     "user override" if amort != d_amort or "io_months" in changed else info["structure_src"])
        assumptions_table(cur, info["tier_name"], info["tier_source"], "user override" if structure != d_struct else info["structure_src"],
                          amort_src, info["value_src"] if "cap" not in changed else "user override", res_used,
                          res_label if "reserves" not in changed else "user override", basis_txt, p_growth, changed)
        if overridden:
            keep = [r for r in ui.SCENARIO_ROWS if r not in ("Refi gap", "Refi gap % of balloon", "Break-even all-in rate", "Today's NOI")]
            col = lambda r, c, sh: dict(zip(ui.SCENARIO_ROWS, ui.scenario_col(r, info["tier_name"], c, sh, p_growth, v["noi"], r.test_date)))
            dcol, ucol = col(default_res.iloc[0], 0.015, 0), col(cur, cost, changed.get("rate_shift", 0) * 1e4)
            U = "User Override Scenario"
            st.markdown(f"**Default vs {U} (today)**")
            ui.compare_table(pd.DataFrame({"": keep, "Default": [dcol[r] for r in keep], U: [ucol[r] for r in keep]}), U)
    else:
        top = tenant_rows().sort_values("Square feet", ascending=False).head(3)
        top = top.assign(**{"Lease expiration": top["Lease expiration"].replace("", None)})
        d = private.build_loan({**f, "reserves": res_used, "tenants": [{"name": t["Tenant"], "sf": t["Square feet"], "exp": t["Lease expiration"]}
                                                                        for _, t in top.iterrows()]}, ui.ASOF, ui.zip_map())
        fl = flags.compute(d.assign(rev_sec=float("nan")), cur_all).iloc[0]
        src = {"Property": source_of("name", v["name"]) if v["name"] else "entered",
               "Test date": source_of("ard_date" if v["ard"] else "maturity_date", str(v["ard"] or v["mat"])),
               "Whole-loan balance now": source_of("current_balance", v["cur_bal"]) if v["cur_bal"] else
               f"{source_of('orig_balance', v['orig_bal'])}; {d.bal_source.iloc[0]}",
               "Coupon": source_of("coupon_pct", v["coupon"])}
        x = {**d.iloc[0].to_dict(), **cur.to_dict(), "flags": fl["flags"], "noi_source": basis_txt,
             "ncf_ratio_source": f"NOI less reserves ${res_used:,.0f} ({res_label if 'reserves' not in changed else 'user override'})",
             "whole_bal_method": d.bal_source.iloc[0], "deals": "private", "city": "", "noi_growth_used": p_growth, "sources": src,
             "noi_kind": basis_txt, "noi_basis": refi.growth_label(p_growth, hist_g, hist_level, hist_n)}
        st.caption(f"NOI basis: {x['noi_kind']}")
        a, b, c, e = st.columns(4)
        a.metric("Balloon at test date", ui.m(x["balloon"]), f"includes other debt {ui.m(x['other_debt'])}" if x["other_debt"] else None, delta_color="off")
        b.metric("Max new loan", export.max_loan_text(x["max_loan"]))
        c.metric("Refi gap", ui.m(max(x["gap"], 0)), (ui.p(x["gap_pct"]) + " of the balloon") if x["gap"] > 0 else f"surplus {ui.m(-x['gap'])}", delta_color="off")
        e.metric("Binding test", x["binding"])
        st.caption(x["be_note"] + f" Break-even all-in rate: {refi.break_even_text(x)}."
                   + (" Floating results are before hedging cost (no caps or floors)." if cur.s_rate_type == "floating" else ""))
        assumptions_table(cur, "existing loan refinanced on " + ("bridge / floating" if cur.s_rate_type == "floating" else "agency" if cur.s_kind == "agency" else "CMBS conduit") + " terms",
                          cur.hurdle_source, "user override" if structure != d_struct else "like-for-like with the existing loan",
                          "user override" if amort != d_amort or "io_months" in changed else "like-for-like with the existing loan",
                          "NOI / cap rate (calibrated median by type)", res_used, res_label if "reserves" not in changed else "user override",
                          basis_txt, p_growth, changed)
        if overridden:
            U = "User Override Scenario"
            col = ui.scenario_col
            comp = pd.DataFrame({"": ui.SCENARIO_ROWS,
                                 "Default": col(default_res.iloc[0], "Lender limit", 0.015, 0, p_growth, v["noi"], d.test_date.iloc[0]),
                                 U: col(cur, "Lender limit", changed.get("cost_pct", 0.015), changed.get("rate_shift", 0) * 1e4, p_growth, v["noi"], d.test_date.iloc[0])})
            st.markdown(f"**Default vs {U}**")
            ui.compare_table(comp, U)
        ui.dataframe(pd.DataFrame(export.loan_rows(x), columns=["Step", "Value", "Source"]), hide_index=True, width="stretch")
        t = tenant_rows()
        if x["ptype"] in LONG_LEASE_TYPES and len(t) and t["Annual rent"].notna().any() and x.get("rev_ann"):  # fix 11: not MF / hotel / storage
            big = t.sort_values("Annual rent", ascending=False).iloc[0]
            ncf_after = x["ncf_test"] - float(big["Annual rent"])
            st.markdown(f"**NOI at risk (rent roll):** if {big['Tenant']} left (rent ${float(big['Annual rent']):,.0f}, "
                        f"{float(big['Annual rent']) / x['rev_ann']:.0%} of revenue), DSCR on current debt service would be "
                        f"{flags.fmt_x(ncf_after / x['implied_whole_ds'])} before downtime, TI and LC.")
        st.markdown("**Flags:** " + (x["flags"] or "none"))
        st.subheader("Cohort benchmark (public loans)")
        peer_basis = "projected" if x.get("noi_growth_used") else "flat"
        r = ui.results(noi_basis=peer_basis)
        bm = cohort.benchmark(r[r.bucket == "ranked"], x)
        st.caption(f"Peers on the {refi.NOI_BASES[peer_basis]} NOI basis (this loan uses NOI growth {ui.p(x.get('noi_growth_used') or 0, 2)}/yr).")
        st.markdown(f"Peers: **{bm['n']} loans** ({bm['level']}). Median peer gap {ui.p(bm['median_gap_pct'])}; "
                    f"{ui.p(bm['share_with_gap'], 0)} of peers have a gap; this loan's gap is above {ui.p(bm['loan_percentile'], 0)} of peers.")
        ui.dataframe(ui.table(bm["peers"].sort_values("gap_pct", ascending=False)), hide_index=True, width="stretch", height=300)
        st.download_button("Download one-page PDF", export.loan_pdf(x, ui.ASOF), "refi_gap_private.pdf", "application/pdf")
ui.footer()
