"""Screen 4: one private loan. Upload documents (AI extraction) or type the terms; confirm each field; same engine."""
import re

import pandas as pd
import streamlit as st
import ui

from rgr import ai, cohort, export, flags, growth, private, refi
from rgr.filters import PTYPES

ui.header("Private loan", "Test one loan you hold with the same engine and defaults used for the public universe.")
st.caption("Files you upload are sent to the Anthropic API for extraction and are not stored by this tool. One property per run; up to about 100 pages per file.")

# ----- upload and extract -----
files = st.file_uploader("Documents (OM, T-12, rent roll, term sheet, loan agreement or note, servicer statement)",
                         type=["pdf", "xlsx", "xls", "csv"], accept_multiple_files=True)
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
    else:
        st.session_state.ex = out
ex = st.session_state.get("ex", {})


def val(k):
    v = ex.get(k, {}) if isinstance(ex.get(k), dict) else {}
    return v.get("value")


def num(s):
    if s is None:
        return None
    s = re.sub(r"[^0-9.\-]", "", str(s))
    try:
        return float(s)
    except ValueError:
        return None


def date(s):
    d = pd.to_datetime(s, errors="coerce") if s else pd.NaT
    return None if pd.isna(d) else d.date()


def source(k):
    v = ex.get(k)
    if not isinstance(v, dict) or v.get("value") is None:
        return "not found in documents" if ex else "manual entry"
    alts = [a for a in ex.get("alternatives", []) if a.get("field") == k]
    alt = "; also " + "; ".join(f"{a['value']} ({a['document']} p.{a.get('page')})" for a in alts) if alts else ""
    return f"{v.get('document')}, p.{v.get('page')}: \"{v.get('quote')}\"{alt}"


confirmed = {}


def field(label, widget, k, required=True):
    c1, c2 = st.columns([3, 1])
    with c1:
        v = widget()
        st.caption(source(k))
    if required:
        confirmed[k] = c2.checkbox("Confirm", key=f"ok_{k}")
    return v


st.subheader("Loan and property")
types = list(PTYPES)
pt_guess = val("property_type")
ptype = field("Property type", lambda: st.selectbox("Property type", types, index=types.index(pt_guess) if pt_guess in types else None,
                                                    format_func=lambda c: f"{c} {PTYPES[c]}"), "property_type")
zip_ = field("Zip", lambda: st.text_input("Zip code", value=val("zip") or ""), "zip")
state = field("State", lambda: st.text_input("State (two letters)", value=val("state") or ""), "state", required=False)
name = field("Name", lambda: st.text_input("Property name", value=val("name") or ""), "name", required=False)
orig = field("Origination", lambda: st.date_input("Origination date", value=date(val("orig_date"))), "orig_date")
mat = field("Maturity", lambda: st.date_input("Maturity date", value=date(val("maturity_date"))), "maturity_date")
ard = field("ARD", lambda: st.date_input("ARD date (if any; the test uses the ARD)", value=date(val("ard_date"))), "ard_date", required=False)
cur_bal = field("Current balance", lambda: st.number_input("Current balance ($)", value=num(val("current_balance")), step=100000.0), "current_balance")
orig_bal = field("Original balance", lambda: st.number_input("Original balance ($), used if current balance is blank", value=num(val("orig_balance")), step=100000.0), "orig_balance", required=False)
coupon = field("Coupon", lambda: st.number_input("Coupon (%)", value=num(val("coupon_pct")), step=0.05, format="%.3f"), "coupon_pct")
rtype = field("Rate type", lambda: st.radio("Rate type", ["fixed", "floating"], horizontal=True,
                                            index=1 if (val("rate_type") or "").lower().startswith("float") else 0), "rate_type")
io = field("IO", lambda: st.number_input("Interest-only months (original)", value=num(val("io_months")) or 0.0, step=12.0), "io_months")
amort = field("Amortization", lambda: st.number_input("Amortization months (0 = full interest-only)", value=num(val("amort_months")) or 0.0, step=12.0), "amort_months")

st.subheader("NOI")
cands = ex.get("noi_candidates", []) if ex else []
rank = {k: i for i, k in enumerate(ai.NOI_KINDS)}
cands = [dict(c, amount=num(c.get("amount")), months_covered=num(c.get("months_covered"))) for c in cands]
cands = sorted([c for c in cands if c["amount"]], key=lambda c: rank.get(c["kind"], 9))
noi_default, noi_note, needs_accept = None, "manual entry", False
if cands:
    ui.dataframe(pd.DataFrame(cands), hide_index=True, width="stretch")
    pick = st.selectbox("NOI source (precedence: T-12 actual > OM trailing actual > OM pro forma > manual)", range(len(cands)),
                        format_func=lambda i: f"{cands[i]['kind']}: ${cands[i]['amount']:,.0f} ({cands[i].get('months_covered') or '?'} months)")
    c = cands[pick]
    months = c.get("months_covered") or 12
    noi_default, factor = private.annualize_t12(c["amount"], months) if months != 12 else (c["amount"], 1.0)
    noi_note = f"{c['kind']}, {c.get('document')} p.{c.get('page')}; annualization factor {factor:.3f} ({months:g} months)"
    needs_accept = c["kind"] == "OM pro forma"
noi = st.number_input("Annual NOI ($)", value=noi_default, step=10000.0)
st.caption(noi_note)
accept_pf = st.checkbox("I accept a pro forma NOI (projected, not actual)") if needs_accept else True
confirmed["noi"] = st.checkbox("Confirm NOI", key="ok_noi") and accept_pf

st.subheader("Optional")
o1, o2, o3 = st.columns(3)
nra = o1.number_input("NRA (SF)", value=num(val("nra_sf")))
units = o2.number_input("Units / rooms", value=num(val("units")))
revenue = o3.number_input("Total revenue ($/yr)", value=num(val("total_revenue")))
o4, o5, o6 = st.columns(3)
value = o4.number_input("Appraised value ($)", value=num(val("appraised_value")))
other = o5.number_input("Other debt due at maturity ($), added to the payoff", value=num(val("other_debt_at_maturity")) or 0.0)
res_default, res_label = private.default_reserve(ptype, nra, units, revenue) if ptype else (float("nan"), "choose a property type")
reserves = o6.number_input("Reserves ($/yr), NOI to NCF", value=None if pd.isna(res_default) else float(round(res_default)))
st.caption(f"Default reserve: {res_label}")
tenants = pd.DataFrame(ex.get("tenants", []) if ex else [], columns=["name", "sf", "lease_expiration", "annual_rent"])
tenants["sf"] = tenants.sf.map(num).astype(float)
tenants["annual_rent"] = tenants.annual_rent.map(num).astype(float)
tenants = st.data_editor(tenants[["name", "sf", "lease_expiration", "annual_rent"]], num_rows="dynamic", width="stretch")

st.subheader("NOI growth to test date")
zm = ui.zip_map()
hit = zm[zm.zip == str(zip_ or "").zfill(5)[:5]]
loc = pd.DataFrame({"ptype": [ptype], "cbsa": [hit.cbsa.iloc[0] if len(hit) else None], "state": [(state or "").upper() or None]})
hist_g, hist_level, hist_n = growth.private_growth(loc, *ui.growth_inputs()) if ptype else (0.0, "not found", 0)
g1, g2 = st.columns([1, 3])
if g1.button("Fill historical NOI growth", help="Median same-store NOI growth for this type and metro, measured in the filings, winsorized within type (history, not a forecast). Same rate as the Projected NOI basis on public loans."):
    st.session_state.private_growth = hist_g * 100
st.session_state.setdefault("private_growth", 0.0)
p_growth = g1.number_input("NOI growth to test date (%/yr)", step=0.5, key="private_growth")
g2.caption(f"Historical same-store NOI growth for this type and location: {hist_g * 100:.2f}%/yr ({hist_level}, {hist_n} loans). "
           "0 = Flat (stress), today's NOI held to the test date. Labeled history, not forecast." if ptype else "Choose a property type to see the historical rate.")

missing = [k for k, ok in confirmed.items() if not ok]
balance_ok = bool(cur_bal) or bool(orig_bal)
ready = not missing and balance_ok and ptype and zip_ and orig and mat and coupon and noi
if missing:
    st.caption("Confirm before running: " + ", ".join(missing))
if st.button("Run refi test", type="primary", disabled=not ready):
    top = tenants.dropna(subset=["name"]).sort_values("sf", ascending=False).head(3)
    f = {"name": name, "ptype": ptype, "zip": zip_, "state": state, "orig_date": orig, "mat": mat, "ard": ard,
         "cur_bal": cur_bal, "orig_bal": orig_bal, "rate": coupon / 100, "rate_type": rtype, "io_term": io, "amort_term": amort,
         "noi": noi, "reserves": reserves, "other_debt": other, "value": value, "nra": nra, "units": units, "revenue": revenue,
         "tenants": [{"name": t["name"], "sf": t["sf"], "exp": t["lease_expiration"]} for _, t in top.iterrows()]}
    d = private.build_loan(f, ui.ASOF, ui.zip_map())
    res = refi.run(d, ui.calibration(), ui.ASOF, overrides={"noi_growth": (p_growth or 0.0) / 100})
    fl = flags.compute(d.assign(rev_sec=float("nan")), res).iloc[0]
    x = {**d.iloc[0].to_dict(), **res.iloc[0].to_dict(), "flags": fl["flags"], "noi_source": noi_note,
         "ncf_ratio_source": f"NOI less reserves ${reserves or 0:,.0f}; before TI/LC", "whole_bal_method": d.bal_source.iloc[0],
         "deals": "private", "city": "", "noi_growth_used": (p_growth or 0.0) / 100, "noi_basis": refi.growth_label((p_growth or 0.0) / 100, hist_g, hist_level, hist_n)}
    st.session_state.private_result = x

x = st.session_state.get("private_result")
if x:
    st.subheader("Result")
    a, b, c, e = st.columns(4)
    a.metric("Payoff at test date", ui.m(x["balloon"]), f"includes other debt {ui.m(x['other_debt'])}" if x["other_debt"] else None, delta_color="off")
    b.metric("Max new loan", ui.m(x["max_loan"]))
    c.metric("Refi gap", ui.m(x["gap"]), ui.p(x["gap_pct"]) + " of payoff", delta_color="off")
    e.metric("Binding test", x["binding"])
    st.caption(x["be_note"] + f"; break-even all-in rate {ui.p(x['be_rate'], 2)}.")
    ui.dataframe(pd.DataFrame(export.loan_rows(x), columns=["Step", "Value", "Source"]), hide_index=True, width="stretch")
    t = tenants.dropna(subset=["name"])
    if len(t) and t.annual_rent.notna().any() and x.get("rev_ann"):
        big = t.sort_values("annual_rent", ascending=False).iloc[0]
        ncf_after = x["ncf_test"] - float(big.annual_rent)
        st.markdown(f"**NOI at risk (rent roll):** if {big['name']} left (rent ${float(big.annual_rent):,.0f}, "
                    f"{float(big.annual_rent) / x['rev_ann']:.0%} of revenue), DSCR on current debt service would be "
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
