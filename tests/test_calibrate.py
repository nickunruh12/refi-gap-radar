import numpy as np
import pandas as pd
import pytest

from rgr import calibrate, rates


def fake_loans(n, ptype, dscr, dy, ltv, rate=0.065):
    orig = 10_000_000.0
    return pd.DataFrame({
        "ptype": ptype, "orig_date": pd.Timestamp("2026-06-01"), "orig_amt": orig, "bal": orig, "whole_bal": orig,
        "noi_sec": orig * np.array(dy), "val_sec": orig / np.array(ltv), "dscr_sec_ncf": dscr,
        "orig_rate": rate, "orig_term": 120, "rate_type": "fixed",
    }, index=range(n))


def test_percentiles_and_fallback():
    big = fake_loans(30, "MF", np.linspace(1.2, 2.0, 30), np.linspace(0.07, 0.12, 30), np.linspace(0.5, 0.7, 30))
    small = fake_loans(5, "OF", [1.3] * 5, [0.1] * 5, [0.6] * 5)
    cal = calibrate.calibrate(pd.concat([big, small], ignore_index=True), "2026-12-01").set_index("ctype")
    assert cal.loc["MF", "n"] == 30
    assert cal.loc["MF", "dscr_min"] == pytest.approx(np.percentile(np.linspace(1.2, 2.0, 30), 10))
    assert cal.loc["MF", "ltv_max"] == pytest.approx(np.percentile(np.linspace(0.5, 0.7, 30), 90))
    assert cal.loc["MF", "dscr_median"] == pytest.approx(1.6)
    # OF has 5 loans -> all-property values, labeled
    assert cal.loc["OF", "source"].startswith("all-property")
    assert cal.loc["OF", "dscr_min"] == pytest.approx(cal.loc["ALL", "dscr_min"])


def test_spread_is_coupon_minus_matched_treasury_in_monthly_basis():
    x = fake_loans(1, "MF", [1.5], [0.1], [0.6], rate=0.065)
    s = calibrate.loan_spreads(x).iloc[0]
    t = rates.forward_treasury_bey(0, 10, "2026-06-01")
    assert s == pytest.approx(0.065 - rates.bey_to_monthly(float(t)))
