"""Partial-IO loans (Nick, 2026-12-06): post-IO DSCR on the scheduled P&I, hidden stress on the lower DSCR, payment step-up flag."""
import re

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import engine, filters, flags, refi


@pytest.fixture(scope="module")
def results():
    return pd.read_parquet("data/processed/results_latest.parquet")


def _scope(r):
    return r[(r.bucket == "ranked") & ~r.io_full.astype(bool) & (r.io_left > 0) & (r.io_left < r.months_to_test)]


def test_synthetic_step_up(results):
    """A full-IO loan turned into IO-for-12-months, then 30-year amortization."""
    x = results[(results.bucket == "ranked") & results.io_full.astype(bool) & (results.status == "0")].iloc[[0]].reset_index(drop=True)
    x = x.assign(io_full=False, io_left=12.0, amort_left=360.0, months_to_test=60, report_end=pd.Timestamp("2026-10-31"))
    cal = pd.read_parquet("data/processed/calibration_latest.parquet")
    f = flags.compute(x, refi.run(x, cal, "2026-12-01")).iloc[0]
    post = x.ncf_test[0] / (x.whole_bal[0] * engine.amort_constant(x.rate[0], 360))
    assert np.isclose(f.dscr_post_io, post) and f.f_step_up and f.io_end == "2027-10"
    assert f.f_hidden_stress == (min(f.dscr_now, post) < 1.0)
    rise = x.whole_bal[0] * engine.amort_constant(x.rate[0], 360) / flags.whole_ds_now(x)[0] - 1
    assert f.why_step_up == (f"interest-only ends 2027-10; payment rises {rise:.0%} to P&I and DSCR falls from {flags.fmt_x(f.dscr_now)} "
                             f"to {flags.fmt_x(post)} before the {x.test_date[0]:%Y-%m} {'anticipated repayment date' if x.test_basis[0] == 'ARD' else 'maturity'}.")


def test_results_scope_and_rule(results):
    s = _scope(results)
    assert len(s) == 142 and s.f_step_up.all()  # fix 40a: Cambridge Commons (size not in public data) left the ranking
    assert not results.drop(s.index).query("bucket == 'ranked'").f_step_up.any()
    post = s.ncf_test / (s.whole_bal * engine.amort_constant(s.rate, s.amort_left))
    assert np.allclose(s.dscr_post_io, post)
    current = s.status.isin(["0", "A", "B"])
    assert (s.f_hidden_stress == (current & (np.minimum(s.dscr_now, s.dscr_post_io) < 1.0))).all()
    hs = s[s.f_hidden_stress]
    assert hs.why_hidden_stress.str.match(r"^DSCR (<1\.00|-?\d+\.\d{2})x on today's interest-only payment, (<1\.00|-?\d+\.\d{2})x once amortization starts on \d{4}-\d{2}$").all()
    others = results[(results.bucket == "ranked") & ~results.index.isin(s.index)]
    assert (others.f_hidden_stress == (others.status.isin(["0", "A", "B"]) & (others.dscr_now < 1.0))).all()


def test_screen_filter_and_detail_chip(results):
    s = _scope(results)
    got = filters.apply_filters(results[results.bucket == "ranked"], {"flags": ["Payment step-up"]})
    assert set(got.loan_id) == set(s.loan_id)
    loan = s.iloc[0]
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.session_state["loan_id"] = loan.loan_id
    at.switch_page("pages/2_Loan_detail.py").run()
    assert not at.exception
    assert any(":gray-badge[Payment step-up]" in str(m.value) for m in at.markdown)
    line = next(str(c.value) for c in at.caption if str(c.value).startswith("Payment step-up (context): "))
    assert re.search(r"interest-only ends \d{4}-\d{2}; payment rises \d+% to P&I", line)
