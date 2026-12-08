"""CSV of screen results and a one-page PDF per loan (inputs, sources, gap, binding test)."""
import unicodedata

import pandas as pd
from fpdf import FPDF

from rgr import engine, refi, terms
from rgr.flags import fmt_x

DISCLAIMER = ("Estimate from public filings and forward curves, not a quote or investment advice. "
              "Forward rates are market-implied, not forecasts.")


def to_csv(df):
    return df.to_csv(index=False).encode("utf-8")


SUMMARY = {"name": "Property", "city": "City", "state": "State", "type": "Property type", "cbsa_title": "Metro", "test_date": "Test date",
           "test_basis": "Test date is", "whole_bal": "Balance now ($)", "balloon": "Balloon ($)", "max_loan": "Max new loan ($)",
           "gap_show": "Refi gap ($)", "surplus": "Surplus ($)", "gap_pct_show": "Refi gap % of balloon", "binding": "Binding test",
           "break_even": "Break-even rate", "noi_basis": "NOI basis", "flags": "Flags", "reason": "Reason", "deals": "Deal(s)", "loan_id": "Loan ID"}
DROP_FULL = ["group", "f_rollover", "why_rollover"]


def summary_csv(df, meta):
    """Fix 25: the on-screen columns plus test date, NOI basis, binding test, max new loan, flags and one reason line;
    glossary headers; $ to whole dollars, % to one decimal. First line states data as-of, NOI basis, hurdle basis, filters."""
    from rgr.filters import PTYPES
    d = df.copy()
    d["type"] = d.ptype.map(PTYPES).fillna(d.ptype)
    d["reason"] = [answer_sentence(r) for r in d.to_dict("records")]
    d["test_basis"] = d.test_basis.map(basis_text)
    d["test_date"] = d.test_date.dt.strftime("%Y-%m-%d")
    d["gap_show"] = d.gap.clip(lower=0)
    d["surplus"] = (-d.gap).clip(lower=0)
    d["gap_pct_show"] = (d.gap_pct.clip(lower=0) * 100).round(1)
    d["break_even"] = [refi.break_even_text(r) for r in d.to_dict("records")]
    for c in ["whole_bal", "balloon", "max_loan", "gap_show", "surplus"]:
        d[c] = d[c].round(0).astype("Int64")
    out = d[list(SUMMARY)].rename(columns=SUMMARY)
    return (pd.DataFrame([[meta]]).to_csv(index=False, header=False) + out.to_csv(index=False)).encode("utf-8")


def full_csv(df):
    """Every field (rollover columns dropped, fix 22) for the 'Download full data' button."""
    return to_csv(df.drop(columns=DROP_FULL, errors="ignore"))


FIELD_DOC = {
    "loan_id": "Tool's loan id: deal name + asset number of the representative piece", "deal": "Deal of the representative piece",
    "deals": "All public deals holding a piece of the loan", "pieces": "Each public piece: deal #asset (note type, current balance)",
    "name": "Property name (Schedule AL propertyName)", "ptype": "Property type code (Schedule AL propertyTypeCode)",
    "cbsa_title": "Metro (CBSA) from the zip: Census ZCTA-county and CBSA delineation files", "orig_date": "Origination date",
    "test_date": f"Test date: maturity, or the {terms.ARD} (later post-modification maturity if moved)",
    "test_basis": "What the test date is: maturity, anticipated repayment date or post-modification maturity", "rate": "Current coupon (decimal)",
    "whole_bal": "Current whole-loan balance ($), senior pari passu notes (B-notes and mezzanine not in public data)", "balloon": "Balloon: amount owed at the test date ($)",
    "noi_test": "Today's NOI used ($), annualized", "ncf_test": "Today's NCF used ($)", "noi_at_test": "NOI at the test date on the flat basis",
    "max_loan": "Max new loan, flat NOI basis ($)", "max_loan_proj": "Max new loan, projected NOI basis ($)",
    "gap": "Refi gap, flat NOI basis ($; negative = surplus)", "gap_proj": "Refi gap, projected NOI basis ($; negative = surplus)",
    "gap_pct": "Refi gap / balloon, flat (decimal)", "gap_pct_proj": "Refi gap / balloon, projected (decimal)",
    "binding": "Binding test, flat basis", "binding_proj": "Binding test, projected basis", "growth_proj": "Projected NOI growth rate (decimal per year)",
    "dscr_min": "Min DSCR hurdle", "dy_min": "Min debt yield hurdle", "ltv_max": "Max LTV hurdle", "cap": "Cap rate for the LTV test",
    "spread": "Spread over the index", "all_in": "All-in rate of the new loan", "be_rate": "Break-even all-in rate (blank = n/a)",
    "be_note": "Break-even explanation", "bucket": "ranked / distressed / insufficient data", "bucket_reason": "Why the loan is in its bucket",
    "f_hidden_stress": "Hidden stress flag", "f_refi_gap": "Refi gap flag (flat)", "f_refi_gap_proj": "Refi gap flag (projected)",
    "f_stale_value": "Stale value flag", "f_noi_at_risk": "NOI at risk flag", "f_step_up": "Payment step-up (context)",
    "dscr_now": "Today's NCF / current whole-loan debt service", "noi_basis": "NOI basis used for the gap columns on screen",
    "noi_source": "Where the NOI used comes from: reported recent period, NOI at securitization, or estimated (grown from a stale figure)",
    "noi_ann": "Most recent NOI reported, annualized ($)", "noi_sec": "NOI at securitization ($)", "ncf_sec": "NCF at securitization ($)",
    "noi_at_test_proj": "NOI at the test date on the projected basis ($)", "whole_bal_method": "How the whole-loan balance was built",
    "orig_date_source": "Origination date: reported or how it was estimated", "orig_amt_source": "Original amount: reported or estimated",
}


def field_dictionary(df):
    cols = [c for c in df.columns if c not in DROP_FULL]
    return to_csv(pd.DataFrame({"Field": cols, "Meaning": [FIELD_DOC.get(c, "engine working field; see Methods and sources") for c in cols]}))


def _latin1(text):
    """fpdf core fonts are latin-1 only: fold accents, drop anything else."""
    t = unicodedata.normalize("NFKD", str(text)).replace("–", "-").replace("—", "-").replace("’", "'").replace("\u2212", "-").replace("\u2192", "->")
    return t.encode("latin-1", "ignore").decode("latin-1")


def _money(x):
    return terms.money(x)  # fix 40o: one rule, $M to 1 decimal


def _pct(x, d=2):
    return terms.pct(x, d)


NO_DEBT = terms.NO_DEBT.lower()
WHEN = {"maturity": "at maturity", "ARD": f"at the {terms.ARD}", "post-modification maturity": "at the modified maturity"}


def max_loan_text(v):
    """Max new loan for display: never negative (negative NCF sizes a negative loan in the engine)."""
    return "not found" if pd.isna(v) else f"$0 ({NO_DEBT})" if v <= 0 else _money(v)


def answer_sentence(r):
    """One plain-English answer for a result row (loan fields + refi.run output)."""
    g = r.get
    date = f"{pd.Timestamp(g('test_date')):%Y-%m-%d}"
    when = f"{WHEN.get(g('test_basis'), 'at the test date')} on {date}"
    bal, gap, mx = g("balloon"), g("gap"), g("max_loan")
    if not bal or bal <= 0:
        return f"Nothing to refinance: the loan fully amortizes before {date}."
    if pd.isna(mx) or pd.isna(gap):  # fix 40k: distressed loans with no NOI
        return f"The refi test can't run: no NOI reported (recent or at securitization). Balloon {terms.money(bal)} {when}."
    if mx <= 0:
        return (f"Can't refinance: {NO_DEBT} {when}. Cash flow at the test date is {terms.money(g('ncf_at_test'))} "
                f"against a {terms.money(bal)} balloon.")
    if gap <= 0:
        return (f"Refinances: a lender could size {terms.money(mx)} {when}, {terms.money(-gap)} more than the "
                f"{terms.money(bal)} balloon after closing costs.")
    limit = {
        "DSCR": "Debt service coverage limits the new loan" + (
            f"; today's cash flow covers {fmt_x(g('dscr_now'))} of debt service (a new lender needs {g('dscr_min'):.2f}x)."
            if pd.notna(g("dscr_now")) else f" (a new lender needs {g('dscr_min'):.2f}x)."),
        "Debt yield": f"Debt yield limits the new loan; NOI at the test date is {g('noi_at_test') / bal:.1%} of the balloon "
                      f"(lender needs {g('dy_min'):.1%}).",
        "LTV": f"Loan-to-value limits the new loan; the balloon is {bal / g('value'):.0%} of the implied value of "
               f"{terms.money(g('value'))} (lender maximum {g('ltv_max'):.0%}).",
    }.get(g("binding"), "")
    return f"Can't refinance: short {terms.money(gap)} ({terms.pct(g('gap_pct'))} of the balloon) {when}. {limit}".strip()


TESTED_AT = {"maturity": "maturity", "ARD": terms.ARD, "post-modification maturity": "modified maturity", "test date override": "chosen date"}


def pct_yr(g):
    return f"{g * 100:.2f}%/yr".replace("-", "\u2212")


def scenario_line(r, structure, growth, proj_growth):
    """Default scenario in one short line: structure, test date, rate, NOI path (r = loan fields + refi.run row)."""
    refi_txt = "Like-for-like refi" if structure == "like-for-like" else f"{structure} refi"
    when = f"tested at {TESTED_AT.get(r['test_basis'], 'test date')} ({pd.Timestamp(r['test_date']):%b %Y})"
    rate = f"{r['spread'] * 1e4:.0f} bp over {'matching Treasury' if r['s_rate_type'] == 'fixed' else 'SOFR'} ({r['all_in'] * 100:.2f}% all-in)"
    noi = ("NOI held flat" if abs(growth) < 1e-12 else
           f"NOI grown at property's historical rate ({pct_yr(growth)})" if pd.notna(proj_growth) and abs(growth - proj_growth) < 5e-5
           else f"NOI grown {pct_yr(growth)}")
    return f"{refi_txt} · {when} · {rate} · {noi}"


def sizing_line(r, type_name, basis, overridden=()):
    """Hurdles in use and where they come from; '(override)' after any the user changed."""
    o = lambda k: " (override)" if k in overridden else ""
    dy = "no DY test" if pd.isna(r["dy_min"]) else f"DY {r['dy_min'] * 100:.1f}%{o('dy_min')}"
    src = str(r.get("hurdle_source") or "")
    if r.get("s_kind") in ("bridge", "agency"):
        why = src
    else:
        peers = "all-property" if src.startswith("all-property") else type_name.lower()
        why = (f"typical lender: median of recent {peers} loans" if basis == "median"
               else f"lender limits: 10th/90th pct of recent {peers} loans")
    return f"Sized on DSCR {r['dscr_min']:.2f}x{o('dscr_min')} / {dy} / LTV {r['ltv_max'] * 100:.0f}%{o('ltv_max')} ({why})"


def ss_history(r):
    """Special-servicer transfer and return dates (context line), or None when the loan was never transferred."""
    t, back = r.get("ss_transfer"), r.get("ss_return")
    if t is None or pd.isna(t):
        return None
    ret = (f"returned {pd.Timestamp(back):%Y-%m-%d}" if back is not None and pd.notna(back) and back >= t
           else "still with the special servicer")
    return f"Special servicing history: transferred {pd.Timestamp(t):%Y-%m-%d}, {ret}"


def card_cells(r):
    """Result card: (label, value, note, color) for balloon, max new loan, refi gap, binding test, break-even."""
    gap = r.get("gap")
    be = refi.break_even_text(r)
    gap_cell = (("Refi gap", "n/a", "test can't run: no NOI", None) if pd.isna(gap) else
                ("Refi gap", terms.money(gap), f"{terms.pct(r.get('gap_pct'))} of the balloon", "red") if gap > 0
                else ("Refi gap", "Refinances", f"{terms.money(-gap)} to spare", "green"))
    mx = r.get("max_loan")
    return [("Balloon at test date", terms.money(r.get('balloon')), f"{pd.Timestamp(r.get('test_date')):%Y-%m-%d}", None),
            ("Max new loan", "$0" if mx <= 0 else terms.money(mx), NO_DEBT if mx <= 0 else "", None),
            gap_cell,
            ("Binding test", "n/a", NO_DEBT, None) if r.get("binding") == engine.NO_DEBT else ("Binding test", r.get("binding"), "", None),
            ("Break-even all-in rate", "n/a" if be.startswith("n/a") else be, be.removeprefix("n/a: ") if be.startswith("n/a") else "", None)]


def basis_text(test_basis):
    """Test-basis label for display: the internal 'ARD' value is spelled out (fix 12)."""
    return {"ARD": terms.ARD}.get(test_basis, test_basis)


def place_text(r):
    """'City, ST 12345' with blanks dropped."""
    g = lambda k: r.get(k) if r.get(k) is not None and not (isinstance(r.get(k), float) and pd.isna(r.get(k))) else ""
    tail = f"{g('state')} {g('zip')}".strip()
    return ", ".join(t for t in (g("city"), tail) if t)


def loan_rows(r):
    """(label, value, source) lines for one result row (Series or dict). Shared by the PDF and the detail page.
    r['sources'] (private path) replaces the public source labels: 'entered' or the document and page (fix 8)."""
    g = r.get
    rows = [
        ("Property", f"{terms.display_name(g('name'), g('nprops'))} | {place_text(r)} | {terms.type_name(g('ptype'))}", f"Schedule AL, {g('deals') or g('deal')}"),
        ("Test date", f"{pd.Timestamp(g('test_date')):%Y-%m-%d} ({basis_text(g('test_basis'))})", f"maturityDate, or hyperAmortizingDate ({terms.ARD})"),
        ("Whole-loan balance now", _money(g("whole_bal")), g("whole_bal_method") or ""),
        ("Coupon", _pct(g("rate"), 3), "currentInterestRatePercentage"),
        ("Balloon at test date", _money(g("balloon")), "balance amortized to the test date from remaining IO and amortization"),
        ("NOI for the test", _money(g("noi_at_test")), g("noi_source") or ""),
        ("NCF for the test", _money(g("ncf_at_test")), g("ncf_ratio_source") or "NOI less reserves"),
        ("NOI basis", g("noi_basis") or f"{refi.NOI_BASES['flat']}: today's NOI held to the test date", "growth from today to the test date; history, not a forecast"),
        ("New-loan structure", f"{g('s_rate_type')}, {g('s_term'):.0f}-year, {g('s_amort')}", "like-for-like unless changed"),
        ("Index rate (forward)", _pct(g("index_rate"), 3), "Treasury forward from FRED 2026-12-01 curve, or smoothed SOFR forward 2026-12-02"),
        ("Spread", _pct(g("spread"), 3), g("spread_source") or ""),
        ("All-in rate", _pct(g("all_in"), 3), "set by user" if g("all_in_user") else "index + spread, monthly-pay basis"),
        ("Hurdles", f"DSCR {g('dscr_min'):.2f}x / DY {_pct(g('dy_min'))} / LTV {_pct(g('ltv_max'), 1)} / cap {_pct(g('cap'))}", g("hurdle_source") or ""),
        ("Max loan by DSCR / DY / LTV", f"{_money(g('dscr_loan'))} / {_money(g('dy_loan'))} / {_money(g('ltv_loan'))}", "NCF/(DSCR x k), NOI/DY, LTV x NOI/cap"),
        ("Max new loan", max_loan_text(g("max_loan")), f"binding test: {g('binding')}"),
        ("Refi gap", gap_line(g("gap"), g("gap_pct")), "balloon - max new loan x (1 - 1.5% closing costs)"),
        ("Break-even rate", refi.break_even_text(r), g("be_note") or ""),
        ("Gap at +100 / -100 bp", f"{_pct(g('gap_up100'), 1)} / {_pct(g('gap_down100'), 1)}", "rate scenarios (negative = surplus)"),
    ]
    src = g("sources") or {}
    return [(lab, val, src.get(lab, s)) for lab, val, s in rows]


def gap_line(gap, gap_pct):
    """Refi gap for display (fix 13): $0 plus the surplus when negative."""
    if pd.isna(gap):
        return "not found"
    return f"{_money(gap)} ({_pct(gap_pct, 1)} of balloon)" if gap > 0 else f"{_money(0)} (surplus {_money(-gap)})"


def loan_pdf(r, asof):
    pdf = FPDF(orientation="P", unit="mm", format="Letter")
    pdf.set_auto_page_break(True, margin=12)
    pdf.add_page()
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 8, _latin1(f"Refi Gap Radar: {terms.display_name(r.get('name'), r.get('nprops'))}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 8)
    pdf.cell(0, 5, _latin1(f"Data as of {asof}. Loan {r.get('loan_id')}. Flags: {r.get('flags') or 'none'}"), new_x="LMARGIN", new_y="NEXT")
    if r.get("scenario_header"):
        pdf.set_font("helvetica", "B", 10)
        pdf.cell(0, 6, _latin1(r["scenario_header"]), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(0, 4, _latin1(r.get("scenario_line") or ""), new_x="LMARGIN", new_y="NEXT")
    if ss_history(r):
        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(0, 4, _latin1(ss_history(r)), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    for label, value, source in loan_rows(r):
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(48, 4.5, _latin1(label))
        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(0, 4.5, _latin1(value), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "I", 6.5)
        pdf.set_x(pdf.l_margin + 48)
        pdf.multi_cell(0, 3.2, _latin1(source), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("helvetica", "I", 7)
    pdf.multi_cell(0, 4, _latin1(DISCLAIMER), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
