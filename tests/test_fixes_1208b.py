"""Fix 41: Loan detail on blank amortization (640 5th Avenue), matured-before-report wording, card font on narrow screens."""
import re

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import terms


@pytest.fixture(scope="module")
def r():
    return pd.read_parquet("data/processed/results_latest.parquet")


def _detail(loan_id):
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.session_state["loan_id"] = loan_id
    at.switch_page("pages/2_Loan_detail.py").run()
    assert not at.exception, at.exception
    txt = " ".join(str(e.value) for e in [*at.markdown, *at.caption]) + " ".join(d.value.astype(str).to_string() for d in at.dataframe)
    return at, txt


def test_a_months_blank():
    assert terms.months(float("nan")) == "not found" and terms.months(None) == "not found" and terms.months(1) == "1 month"


def test_a_640_fifth_avenue_opens_and_names_assumed_amortization():
    _, txt = _detail("Benchmark-2024-V8-Mortgage-Trust-1")
    assert "360 months (assumed; not in the filing)" in txt and "360-month amortization (assumed; not in the filing)" in txt
    assert not re.search(r"\bnan\b", txt) and "none (interest-only)" not in txt


def test_a_every_assumed_amortization_loan_opens(r):
    ids = r[r.amort_assumed.astype(bool) & ~r.io_full.astype(bool) & r.bucket.isin(["ranked", "distressed"])].loan_id
    for i in ids:
        _, txt = _detail(i)
        assert not re.search(r"\bnan\b", txt), i


def test_b_matured_before_report(r):
    x = r[(r.months_to_test < 0) & r.test_basis.ne("ARD")].iloc[0]
    _, txt = _detail(x.loan_id)
    assert f"matured on {x.test_date:%Y-%m-%d}, before the {x.report_end:%Y-%m-%d} report" in txt
    assert not re.search(r"-\d+ months? from the", txt)


def test_c_card_font_shrinks_and_never_wraps(r):
    at, _ = _detail(r[r.bucket == "ranked"].loan_id.iloc[0])
    # 2026-12-08 restyle: the five cards are one wrapping grid; size and no-wrap live in the page's style block (ui.CSS)
    bodies = [e.proto.body for e in at.get("html")]
    grid = next(b for b in bodies if 'class="rgr-cards"' in b)
    rule = next(l for b in bodies for l in b.splitlines() if l.startswith(".rgr-card-value {"))
    assert grid.count('class="rgr-card"') == 5 and "clamp(" in rule and "white-space:nowrap" in rule
