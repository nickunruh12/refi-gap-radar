"""CSV of screen results and a one-page PDF per loan (inputs, sources, gap, binding test)."""
import unicodedata

import pandas as pd
from fpdf import FPDF

from rgr import refi

DISCLAIMER = ("Estimate from public filings and forward curves, not a quote or investment advice. "
              "Forward rates are market-implied, not forecasts.")


def to_csv(df):
    return df.to_csv(index=False).encode("utf-8")


def _latin1(text):
    """fpdf core fonts are latin-1 only: fold accents, drop anything else."""
    t = unicodedata.normalize("NFKD", str(text)).replace("–", "-").replace("—", "-").replace("’", "'")
    return t.encode("latin-1", "ignore").decode("latin-1")


def _money(x):
    return "not found" if pd.isna(x) else f"${x / 1e6:,.2f}M"


def _pct(x, d=2):
    return "not found" if pd.isna(x) else f"{x * 100:.{d}f}%"


def loan_rows(r):
    """(label, value, source) lines for one result row (Series or dict). Shared by the PDF and the detail page."""
    g = r.get
    return [
        ("Property", f"{g('name')} | {g('city') or ''}, {g('state') or ''} {g('zip') or ''} | type {g('ptype')}", f"Schedule AL, {g('deals') or g('deal') or 'private'}"),
        ("Test date", f"{pd.Timestamp(g('test_date')):%Y-%m-%d} ({g('test_basis')})", "maturityDate / ARD (hyperAmortizingDate)"),
        ("Whole-loan balance now", _money(g("whole_bal")), g("whole_bal_method") or ""),
        ("Coupon", _pct(g("rate"), 3), "currentInterestRatePercentage"),
        ("Balloon at test date", _money(g("balloon")), "balance amortized to the test date from remaining IO and amortization"),
        ("NOI for the test", _money(g("noi_at_test")), g("noi_source") or ""),
        ("NCF for the test", _money(g("ncf_at_test")), g("ncf_ratio_source") or "NOI less reserves"),
        ("NOI basis", g("noi_basis") or "Flat (stress): today's NOI held to the test date", "growth from the snapshot to the test date; history, not a forecast"),
        ("New-loan structure", f"{g('s_rate_type')}, {g('s_term'):.0f}-year, {g('s_amort')}", "like-for-like unless changed"),
        ("Index rate (forward)", _pct(g("index_rate"), 3), "Treasury forward from FRED 2026-12-01 curve, or smoothed SOFR forward 2026-12-02"),
        ("Spread", _pct(g("spread"), 3), g("spread_source") or ""),
        ("All-in rate", _pct(g("all_in"), 3), "index + spread, monthly-pay basis"),
        ("Hurdles", f"DSCR {g('dscr_min'):.2f}x / DY {_pct(g('dy_min'))} / LTV {_pct(g('ltv_max'), 1)} / cap {_pct(g('cap'))}", g("hurdle_source") or ""),
        ("Max loan by DSCR / DY / LTV", f"{_money(g('dscr_loan'))} / {_money(g('dy_loan'))} / {_money(g('ltv_loan'))}", "NCF/(DSCR x k), NOI/DY, LTV x NOI/cap"),
        ("Max new loan", _money(g("max_loan")), f"binding test: {g('binding')}"),
        ("Refi gap", f"{_money(g('gap'))} ({_pct(g('gap_pct'), 1)} of balloon)", "balloon - max loan x (1 - 1.5% closing costs)"),
        ("Break-even rate", refi.break_even_text(r), g("be_note") or ""),
        ("Gap at +100 / -100 bp", f"{_pct(g('gap_up100'), 1)} / {_pct(g('gap_down100'), 1)}", "rate scenarios"),
    ]


def loan_pdf(r, asof):
    pdf = FPDF(orientation="P", unit="mm", format="Letter")
    pdf.set_auto_page_break(True, margin=12)
    pdf.add_page()
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 8, _latin1(f"Refi Gap Radar: {r.get('name')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 8)
    pdf.cell(0, 5, _latin1(f"Data as of {asof}. Loan {r.get('loan_id')}. Flags: {r.get('flags') or 'none'}"), new_x="LMARGIN", new_y="NEXT")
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
