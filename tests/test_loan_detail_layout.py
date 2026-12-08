"""Loan detail bug fix and cleanup (Nick, 2026-12-06): overrides keyed per loan, reset button, result card first,
plain-English answer, $0 instead of a negative max loan, one comparison table."""
import re

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import engine, export, refi

RAW = ["today_noi", "test_date", "dscr_min", "dy_min", "ltv_max", "cost_pct", "rate_shift", "noi_growth", "hidden_stress_dscr", "stale_ltv"]


@pytest.fixture(scope="module")
def ranked():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    return r[r.bucket == "ranked"].reset_index(drop=True)


def test_answer_sentence_cases(ranked):
    dscr = ranked[(ranked.gap > 0) & (ranked.binding == "DSCR") & (ranked.max_loan > 0)].iloc[0].to_dict()
    s = export.answer_sentence(dscr)
    assert s.startswith(f"Can't refinance: short ${dscr['gap'] / 1e6:,.1f}M ({dscr['gap_pct'] * 100:.1f}% of the balloon)")  # fix 40t: one decimal
    assert "Debt service coverage limits the new loan" in s
    assert f"today's cash flow covers {dscr['dscr_now']:.2f}x of debt service" in s
    ok = ranked[ranked.gap < 0].iloc[0].to_dict()
    assert export.answer_sentence(ok).startswith("Refinances:")
    neg = ranked[ranked.binding == engine.NO_DEBT].iloc[0].to_dict()
    assert "cash flow can't support any debt" in export.answer_sentence(neg)
    for b in ["Debt yield", "LTV"]:
        x = ranked[(ranked.gap > 0) & (ranked.binding == b)].iloc[0].to_dict()
        assert ("Debt yield limits" if b == "Debt yield" else "Loan-to-value limits") in export.answer_sentence(x)


def test_negative_max_loan_never_shown(ranked):
    neg = ranked[ranked.binding == engine.NO_DEBT].iloc[0].to_dict()
    cells = {c[0]: c for c in export.card_cells(neg)}
    assert cells["Max new loan"][1] == "$0" and cells["Max new loan"][2] == "cash flow can't support any debt"
    rows = {k: v for k, v, _ in export.loan_rows(neg)}
    assert rows["Max new loan"] == "$0 (cash flow can't support any debt)"  # fix 40o
    assert cells["Refi gap"][3] == "red"
    ok = {c[0]: c for c in export.card_cells(ranked[ranked.gap < 0].iloc[0].to_dict())}
    assert ok["Refi gap"][1] == "Refinances" and ok["Refi gap"][3] == "green"


def _detail(loan_id=None):
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    if loan_id:
        at.session_state["loan_id"] = loan_id
    return at.switch_page("pages/2_Loan_detail.py").run()


def card(at, label):
    for body in [*(str(m.value) for m in at.markdown), *(e.proto.body for e in at.get("html"))]:  # cards are one st.html grid
        hit = re.search(rf">{re.escape(label)}</div><div[^>]*>([^<]*)<", body)
        if hit:
            return hit.group(1)
    raise AssertionError(label)


def _ni(at, label):
    return next(n for n in at.number_input if n.label == label)


ROWS = ["New-loan structure", "Hurdle basis", "Min DSCR", "Min debt yield", "Max LTV", "Cap rate", "Spread", "All-in rate",
        "Closing costs", "Rate shock", "NOI growth to test date", "Today's NOI", "Test date",
        "NOI at test date", "Max new loan", "Refi gap", "Refi gap % of balloon", "Binding test", "Break-even all-in rate"]


def _comp(at):
    """The 'Default vs User Override Scenario' table, or None when it is not shown."""
    return next((t.value for t in at.table if "User Override Scenario" in t.value.columns), None)


def _ui_text(at):
    return " ".join(str(e.value) for e in [*at.markdown, *at.caption, *at.info])


def test_switching_loans_never_carries_overrides(ranked):
    a, b = ranked.loan_id.iloc[0], ranked[ranked.name.str.contains("3 Park Avenue", case=False, na=False)].loan_id.iloc[0]
    at = _detail(a)
    _ni(at, "Today's NOI ($)").set_value(-1_200_000.0).run()
    _ni(at, "Min DSCR (x)").set_value(2.0).run()
    _ni(at, "Rate shock (bp)").set_value(100).run()
    assert at.header[0].value == "Results - User Override Scenario" and "Today's NOI" in _scenario(at)
    at.selectbox(key="loan_pick").set_value(b).run()
    assert not at.exception
    assert at.header[0].value == "Results - Default Scenario"  # nothing carried to the new loan
    noi_b = ranked.set_index("loan_id").noi_test[b]
    assert abs(_ni(at, "Today's NOI ($)").value - noi_b) < 1
    assert not _comp(at)
    assert not card(at, "Max new loan").startswith("-")


def test_reset_to_defaults(ranked):
    at = _detail(ranked.loan_id.iloc[0])
    default_gap = card(at, "Refi gap")
    _ni(at, "Rate shock (bp)").set_value(200).run()
    assert card(at, "Refi gap") != default_gap
    next(b for b in at.button if b.label == "Reset to defaults").click().run()
    assert not at.exception and card(at, "Refi gap") == default_gap and at.header[0].value.endswith("Default Scenario")


def test_section_order_and_plain_labels(ranked):
    at = _detail()
    assert [h.value for h in at.header] == ["Results - Default Scenario"]
    assert [s.value for s in at.subheader] == ["Existing loan", "Refinance assumptions", "Details"]
    assert any(str(m.value).startswith(("Can't refinance", "Refinances", "Nothing to refinance")) for m in at.markdown)
    assert any("Flat NOI stress" in str(c.value) for c in at.caption)
    labels = [e.label for e in at.expander]
    for want in ["Full loan details and sources", "Overrides (blank = default shown)", "Step by step", "Scenarios", "Download"]:
        assert want in labels, want
    _ni(at, "Today's NOI ($)").set_value(_ni(at, "Today's NOI ($)").value * 2).run()
    _ni(at, "Min DSCR (x)").set_value(1.6).run()
    comp = _comp(at)
    assert list(comp.columns) == ["", "Default", "Flat NOI stress", "User Override Scenario"]
    assert comp[""].tolist() == ROWS
    assert any("Highlighted = overridden" in str(c.value) for c in at.caption)
    txt = _ui_text(at)
    assert not [w for w in RAW if w in txt], [w for w in RAW if w in txt]


def test_typical_lender_toggle_not_cancelled_by_override_boxes(ranked):
    """Bug 2026-12-06: the override boxes kept the lender-limit hurdles and fed them back as overrides."""
    loan = ranked[(ranked.binding == "DSCR") & (ranked.gap > 0) & (ranked.max_loan > 0)].iloc[0]
    at = _detail(loan.loan_id)
    default_gap, default_line = card(at, "Refi gap"), _line(at)
    at.toggle(key=f"median_{loan.loan_id}").set_value(True).run()
    assert not at.exception
    pool = pd.read_parquet("data/processed/results_latest.parquet")
    row = pool[pool.loan_id == loan.loan_id].reset_index(drop=True)
    med = refi.run(row, _cal(), "2026-12-01", hurdle_basis="median", overrides={"noi_growth": float(loan.growth_proj)}).iloc[0]
    assert abs(_ni(at, "Min DSCR (x)").value - med.dscr_min) < 1e-9
    assert abs(_ni(at, "Max LTV (%)").value - med.ltv_max * 100) < 1e-9
    assert f"min DSCR {med.dscr_min:.2f}x" in _line(at) and f"LTV {med.ltv_max * 100:.0f}%" in _line(at)
    assert card(at, "Refi gap") == (f"${med.gap / 1e6:,.1f}M" if med.gap > 0 else "Refinances")
    comp = _comp(at).set_index("")
    assert comp.loc["Hurdle basis", "User Override Scenario"] == "Typical lender (median)"
    assert comp.loc["Min DSCR", "User Override Scenario"] == f"{med.dscr_min:.2f}x" != comp.loc["Min DSCR", "Default"]
    info = _scenario(at)
    assert "Hurdles lender limit \u2192 typical lender" in info and "Min DSCR" not in info and "Max LTV" not in info
    at.toggle(key=f"median_{loan.loan_id}").set_value(False).run()
    assert card(at, "Refi gap") == default_gap and _line(at) == default_line and _comp(at) is None and at.header[0].value.endswith("Default Scenario")


def test_user_override_survives_toggle(ranked):
    loan = ranked[(ranked.binding == "DSCR") & (ranked.gap > 0) & (ranked.max_loan > 0)].iloc[0]
    at = _detail(loan.loan_id)
    _ni(at, "Min DSCR (x)").set_value(1.75).run()
    at.toggle(key=f"median_{loan.loan_id}").set_value(True).run()
    assert _ni(at, "Min DSCR (x)").value == 1.75 and "min DSCR 1.75x" in _line(at)
    assert "Min DSCR" in _scenario(at) and "DSCR 1.75x (override)" in _sizing(at)


def _line(at):
    return next(str(m.value) for m in at.markdown if "New loan:" in str(m.value))


def _scenario(at):
    """The scenario line directly under the result header."""
    return str(at.markdown[1].value)


def _sizing(at):
    return next(str(c.value) for c in at.caption if str(c.value).startswith("Sized on"))


PARK = "BENCHMARK-2019-B9-MORTGAGE-TRUST-1"


def test_park_default_header_and_lines():
    at = _detail(PARK)
    assert at.header[0].value == "Results - Default Scenario"
    assert _scenario(at) == ("Like-for-like refi \u00b7 tested at maturity (Dec 2028) \u00b7 277 bp over matching Treasury (7.92% all-in) "
                             "\u00b7 NOI grown at property's historical rate (\u22120.90%/yr)")
    # fix 40: office spread 2.75% -> 2.77% (fix 40h added BBCMS 2025-5C37 / 2026-5C40 loans to calibration); NYC office growth
    # median -0.98% -> -0.90% (fix 40c merged 55 Prospect Street into one loan: 101 -> 100 loans in the cell)
    assert _sizing(at) == "Sized on DSCR 1.42x / DY 11.1% / LTV 66% (lender limits: 10th/90th pct of recent office loans)"
    assert not at.info


def test_park_override_header_and_lines():
    at = _detail(PARK)
    _ni(at, "Min DSCR (x)").set_value(1.47).run()
    _ni(at, "Rate shock (bp)").set_value(50).run()
    assert at.header[0].value == "Results - User Override Scenario"
    assert _scenario(at) == "Min DSCR 1.42x \u2192 1.47x \u00b7 Rate shock +50 bp \u00b7 everything else default"
    assert _sizing(at) == "Sized on DSCR 1.47x (override) / DY 11.1% / LTV 66% (lender limits: 10th/90th pct of recent office loans)"
    at.toggle(key=f"median_{PARK}").set_value(True).run()
    assert _sizing(at).endswith("(typical lender: median of recent office loans)")
    comp = _comp(at).set_index("")
    flat = refi.run(pd.read_parquet("data/processed/results_latest.parquet").query("loan_id == @PARK").reset_index(drop=True),
                    _cal(), "2026-12-01", overrides={"noi_growth": 0.0}).iloc[0]
    assert comp.loc["Refi gap", "Flat NOI stress"] == f"${flat.gap / 1e6:,.1f}M"           # Default scenario, NOI flat
    assert comp.loc["Hurdle basis", "Flat NOI stress"] == "Lender limit" and comp.loc["Rate shock", "Flat NOI stress"] == "+0 bp"
    assert comp.loc["NOI growth to test date", "Flat NOI stress"] == "0.00%/yr"
    assert any("Flat NOI stress: the Default scenario" in str(c.value) for c in at.caption)


def test_park_whole_loan_fields():
    at = _detail(PARK)
    panel = next(d.value for d in at.dataframe if "Field" in d.value.columns).set_index("Field")
    assert "Original balance" not in panel.index
    assert panel.loc["Original whole-loan balance", "Value"] == "$182.0M"
    assert panel.loc["Current whole-loan balance", "Value"].startswith("$182.0M (senior pari passu notes only; B-notes and mezzanine are excluded")
    assert "Companion note not in a public deal" not in panel.index
    assert panel.loc["NOI when the loan was made", "Value"].startswith("$18.3M (underwritten, financials as of 2018-09-30)")
    assert panel.loc["NCF when the loan was made", "Value"] == "$16.1M"
    assert panel.loc["DSCR when the loan was made", "Value"] == "1.84x (NCF), 2.08x (NOI)"
    pieces = next(d.value for d in at.dataframe if "Piece (deal #asset)" in d.value.columns)
    assert pieces["Piece original ($M)"].tolist() == [34.0, 88.0, 60.0] and pieces["Piece current ($M)"].sum() == 182.0


def _cal():
    return pd.read_parquet("data/processed/calibration_latest.parquet")


def test_special_servicing_history_line():
    at = _detail(PARK)
    assert "Special servicing history: transferred 2024-09-12, returned 2026-07-08" in [str(c.value) for c in at.caption]
    assert export.ss_history({"ss_transfer": pd.Timestamp("2025-01-02"), "ss_return": pd.NaT}) == \
        "Special servicing history: transferred 2025-01-02, still with the special servicer"
    assert export.ss_history({"ss_transfer": pd.NaT, "ss_return": pd.NaT}) is None


def test_pdf_carries_scenario_header(ranked):
    import io

    from pypdf import PdfReader
    r = {**ranked[ranked.loan_id == PARK].iloc[0].to_dict(), "flags": "", "scenario_header": "Results - Default Scenario",
         "scenario_line": "Like-for-like refi \u00b7 tested at maturity (Dec 2028)"}
    text = PdfReader(io.BytesIO(export.loan_pdf(r, "2026-12-01"))).pages[0].extract_text()
    assert "Results - Default Scenario" in text and "Shown" not in text and "Like-for-like refi" in text
    assert "Special servicing history: transferred 2024-09-12, returned 2026-07-08" in text
    r = {**r, "scenario_header": "Results - User Override Scenario", "scenario_line": "NOI growth to test date \u22120.98%/yr \u2192 2.00%/yr"}
    text = PdfReader(io.BytesIO(export.loan_pdf(r, "2026-12-01"))).pages[0].extract_text()
    assert "NOI growth to test date -0.98%/yr -> 2.00%/yr" in text  # minus sign and arrow survive the latin-1 font
