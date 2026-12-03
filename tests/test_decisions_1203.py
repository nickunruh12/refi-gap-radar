"""Nick's 2026-12-03 decisions: median-hurdle toggle, flag cutoffs, rollover as context, backtest payoff reading,
maturity resolution classifier."""
import sys
from importlib import import_module
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import flags, refi

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
bt = import_module("06_backtest")
mr = import_module("07_maturity_resolution")
ASOF = "2026-12-01"


@pytest.fixture(scope="module")
def scope():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    return r[r.bucket == "ranked"].reset_index(drop=True)


@pytest.fixture(scope="module")
def cal():
    return pd.read_parquet("data/processed/calibration_latest.parquet")


def test_median_basis_uses_median_hurdles(scope, cal):
    of = scope[scope.ptype == "OF"].head(50)
    lim = refi.run(of, cal, ASOF)
    med = refi.run(of, cal, ASOF, hurdle_basis="median")
    c = cal.set_index("ctype").loc["OF"]
    assert (lim.dscr_min == c.dscr_min).all() and (med.dscr_min == c.dscr_median).all()
    assert (med.ltv_max == c.ltv_median).all() and (med.dy_min == c.dy_median).all()
    assert (med.gap >= lim.gap - 1e-6).all()  # tighter hurdles never shrink the gap


def test_stale_value_rule_and_cutoff_override(scope, cal):
    x = scope.head(400).reset_index(drop=True)
    res = refi.run(x, cal, ASOF)
    f = flags.compute(x, res)
    expect = (f.ltv_now > 0.75) | (f.value_gap > 0.25)
    assert (f.f_stale_value == expect.fillna(False)).all()
    loose = flags.compute(x, res, {"stale_ltv": float("inf"), "stale_value_drop": float("inf"), "hidden_stress_dscr": float("-inf")})
    assert not loose.f_stale_value.any() and not loose.f_hidden_stress.any()


def test_rollover_is_context_not_a_chip():
    assert "f_rollover" not in flags.FLAG_NAMES and "f_rollover" in flags.CONTEXT_NAMES


def _r(**kw):
    base = {"ss_now": pd.NaT, "mod_now": pd.NaT, "bal_now": float("nan"), "status_now": "0", "paid_through_now": pd.NaT,
                "report_end_now": pd.Timestamp("2026-11-10"), "test_date": pd.Timestamp("2024-06-05"), "liq_code_now": None, "liq_date_now": pd.NaT}
    return pd.Series({**base, **kw})


def test_blank_balance_with_payoff_code_is_clean_not_unobserved():
    out = bt.judge(_r(liq_code_now="5", liq_date_now=pd.Timestamp("2024-06-05")))
    assert out[0] == "clean"
    assert bt.judge(_r())[0] == "unobserved"


def test_late_payoff_is_bad():
    out = bt.judge(_r(liq_code_now="5", liq_date_now=pd.Timestamp("2024-09-05")))
    assert out[0] == "bad" and "92 days" in out[2]


def test_resolution_classifier():
    t = pd.Timestamp("2024-06-05")
    assert mr.classify({"liquidationPrepaymentCode": "5"}, t)[0] == "paid off"
    assert mr.classify({"liquidationPrepaymentCode": "1", "realizedLossToTrustAmount": "100"}, t)[0] == "loss or liquidation"
    assert mr.classify({"reportPeriodEndActualBalanceAmount": "0"}, t)[0] == "paid off"
    assert mr.classify({"reportPeriodEndActualBalanceAmount": "5", "reportingPeriodEndDate": "01-12-2026"}, t)[0] == "matured unpaid, then left"
    assert mr.classify({"reportPeriodEndActualBalanceAmount": "5", "reportingPeriodEndDate": "05-12-2024"}, t)[0] == "still unknown"
    assert mr.classify({"lastModificationDate": "03-01-2024"}, t)[0] == "extended or modified"


def test_screen_median_toggle_changes_counts():
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.switch_page("pages/1_Screen.py").run()
    before = at.metric[1].value
    at.toggle(key="median_hurdles").set_value(True).run()
    assert not at.exception
    assert at.metric[1].value != before
