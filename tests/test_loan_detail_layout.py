"""Loan detail bug fix and cleanup (Nick, 2026-12-06): overrides keyed per loan, reset button, result card first,
plain-English answer, $0 instead of a negative max loan, one comparison table."""
import re

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import engine, export

RAW = ["today_noi", "test_date", "dscr_min", "dy_min", "ltv_max", "cost_pct", "rate_shift", "noi_growth", "hidden_stress_dscr", "stale_ltv"]


@pytest.fixture(scope="module")
def ranked():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    return r[r.bucket == "ranked"].reset_index(drop=True)


def test_answer_sentence_cases(ranked):
    dscr = ranked[(ranked.gap > 0) & (ranked.binding == "DSCR") & (ranked.max_loan > 0)].iloc[0].to_dict()
    s = export.answer_sentence(dscr)
    assert s.startswith(f"Can't refinance: short ${dscr['gap'] / 1e6:,.1f}M ({dscr['gap_pct']:.0%} of the balloon)")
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
    assert cells["Max new loan"][1] == "$0.0M" and cells["Max new loan"][2] == "cash flow can't support any debt"
    rows = {k: v for k, v, _ in export.loan_rows(neg)}
    assert rows["Max new loan"] == "$0.00M (cash flow can't support any debt)"
    assert cells["Refi gap"][3] == "red"
    ok = {c[0]: c for c in export.card_cells(ranked[ranked.gap < 0].iloc[0].to_dict())}
    assert ok["Refi gap"][1] == "Refinances" and ok["Refi gap"][3] == "green"


def _detail(loan_id=None):
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    if loan_id:
        at.session_state["loan_id"] = loan_id
    return at.switch_page("pages/2_Loan_detail.py").run()


def card(at, label):
    for m in at.markdown:
        hit = re.search(rf">{re.escape(label)}</div><div[^>]*>([^<]*)<", str(m.value))
        if hit:
            return hit.group(1)
    raise AssertionError(label)


def _ni(at, label):
    return next(n for n in at.number_input if n.label == label)


def _ui_text(at):
    return " ".join(str(e.value) for e in [*at.markdown, *at.caption, *at.info])


def test_switching_loans_never_carries_overrides(ranked):
    a, b = ranked.loan_id.iloc[0], ranked[ranked.name.str.contains("3 Park Avenue", case=False, na=False)].loan_id.iloc[0]
    at = _detail(a)
    _ni(at, "Today's NOI ($)").set_value(-1_200_000.0).run()
    _ni(at, "Min DSCR (x)").set_value(2.0).run()
    _ni(at, "Rate shift (bp)").set_value(100).run()
    assert at.info and "Today's NOI" in at.info[0].value
    at.selectbox(key="loan_pick").set_value(b).run()
    assert not at.exception
    assert not at.info, at.info[0].value  # no "Overrides applied" on the new loan
    noi_b = ranked.set_index("loan_id").noi_test[b]
    assert abs(_ni(at, "Today's NOI ($)").value - noi_b) < 1
    assert not any("Your changes" in d.value.columns for d in at.dataframe)
    assert not card(at, "Max new loan").startswith("-")


def test_reset_to_defaults(ranked):
    at = _detail(ranked.loan_id.iloc[0])
    default_gap = card(at, "Refi gap")
    _ni(at, "Rate shift (bp)").set_value(200).run()
    assert card(at, "Refi gap") != default_gap
    next(b for b in at.button if b.label == "Reset to defaults").click().run()
    assert not at.exception and card(at, "Refi gap") == default_gap and not at.info


def test_section_order_and_plain_labels(ranked):
    at = _detail()
    assert [h.value for h in at.header] == ["Result"]
    assert [s.value for s in at.subheader] == ["Existing loan", "Refinance assumptions", "Details"]
    assert any(str(m.value).startswith(("Can't refinance", "Refinances", "Nothing to refinance")) for m in at.markdown)
    assert any("Flat NOI stress" in str(c.value) for c in at.caption)
    labels = [e.label for e in at.expander]
    for want in ["Full loan details and sources", "Overrides (blank = default shown)", "Step by step", "Scenarios", "Download"]:
        assert want in labels, want
    _ni(at, "Today's NOI ($)").set_value(_ni(at, "Today's NOI ($)").value * 2).run()
    _ni(at, "Min DSCR (x)").set_value(1.6).run()
    comp = next(d.value for d in at.dataframe if "Your changes" in d.value.columns)
    assert list(comp.columns) == ["", "Default", "Your changes", "Flat NOI stress"]
    assert comp[""].tolist() == ["All-in rate", "NOI at test date", "Max new loan", "Refi gap", "Gap % of balloon", "Binding test", "Break-even all-in rate"]
    txt = _ui_text(at)
    assert not [w for w in RAW if w in txt], [w for w in RAW if w in txt]
