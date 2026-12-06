"""Stage 2 gate tests: refi math. Every expected number here is computed by hand or by an independent loop."""
import numpy as np
import pytest

from rgr import engine, rates


def amortization_loop(balance, annual_rate, amort_months, payments_made):
    """Independent month-by-month schedule: level payment, interest on 30/360 monthly basis."""
    i = annual_rate / 12
    pmt = balance * i / (1 - (1 + i) ** -amort_months)
    b = balance
    for _ in range(payments_made):
        b = b + b * i - pmt
    return b


@pytest.mark.parametrize("bal,rate,n,p", [(10_000_000, 0.0525, 360, 120), (52_340_000.55, 0.0389, 300, 84), (1_000_000, 0.07, 360, 1)])
def test_balloon_matches_loop(bal, rate, n, p):
    assert engine.balloon(bal, rate, n, p) == pytest.approx(amortization_loop(bal, rate, n, p), abs=0.01)


def test_balloon_zero_rate_and_io():
    assert engine.balloon(1_200_000, 0.0, 120, 60) == pytest.approx(600_000, abs=0.01)
    # 24 months of IO left, test in 60 months: 36 amortizing payments
    got = engine.balloon_at_test(10_000_000, 0.06, io_months_left=24, amort_months_left=360, months_to_test=60)
    assert got == pytest.approx(amortization_loop(10_000_000, 0.06, 360, 36), abs=0.01)
    assert engine.balloon_at_test(10_000_000, 0.06, io_months_left=120, amort_months_left=360, months_to_test=60) == 10_000_000


def test_rate_basis_conversion():
    assert rates.bey_to_monthly(0.05) == pytest.approx(0.049487, abs=1e-6)
    assert rates.monthly_to_bey(rates.bey_to_monthly(0.0437)) == pytest.approx(0.0437, abs=1e-12)


def test_debt_constants():
    assert engine.io_constant(0.06) == pytest.approx(0.0608333, abs=1e-7)
    # 12 x PMT(0.5%, 360) = 12 x 0.0059955 = 0.0719461
    assert engine.amort_constant(0.06, 360) == pytest.approx(0.0719461, abs=1e-7)


def test_forward_rate_hand_example():
    # Effective annual curve: 2y = 4.00%, 7y = 5.00%. Forward 5y starting in 2y:
    # ((1.05^7) / (1.04^2))^(1/5) - 1 = (1.4071004 / 1.0816)^(0.2) - 1 = 1.3009434^0.2 - 1 = 5.4027% effective
    f = rates.forward_effective(0.04, 2, 0.05, 7)
    assert f == pytest.approx(0.054027, abs=1e-6)


def test_max_loan_binding_cases():
    # DSCR binding: NCF 1.0m / (1.25 x 0.08) = 10.0m; DY 1.05m / 0.09 = 11.67m; LTV 0.70 x 1.05m / 0.06 = 12.25m
    r = engine.max_loan(ncf=1_000_000, noi=1_050_000, dscr_min=1.25, k=0.08, dy_min=0.09, ltv_max=0.70, cap=0.06)
    assert r["binding"] == "DSCR" and r["max_loan"] == pytest.approx(10_000_000)
    # DY binding: DY 1.05m / 0.12 = 8.75m
    r = engine.max_loan(ncf=1_000_000, noi=1_050_000, dscr_min=1.25, k=0.08, dy_min=0.12, ltv_max=0.70, cap=0.06)
    assert r["binding"] == "Debt yield" and r["max_loan"] == pytest.approx(8_750_000)
    # LTV binding: 0.55 x 1.05m / 0.08 = 7.21875m
    r = engine.max_loan(ncf=1_000_000, noi=1_050_000, dscr_min=1.25, k=0.08, dy_min=0.09, ltv_max=0.55, cap=0.08)
    assert r["binding"] == "LTV" and r["max_loan"] == pytest.approx(7_218_750)


def test_gap_sign_convention():
    # Balloon 10m, max loan 8m, 1.5% costs: proceeds 7.88m, gap +2.12m (equity needed)
    g = engine.refi_gap(10_000_000, 8_000_000, 0.015)
    assert g["gap"] == pytest.approx(2_120_000) and g["gap_pct"] == pytest.approx(0.212)
    # Max loan above the balloon: negative gap = cash-out room
    assert engine.refi_gap(10_000_000, 12_000_000, 0.015)["gap"] < 0


def test_break_even_rate_closes_gap():
    ncf, bal, dscr, cost = 1_000_000, 11_000_000, 1.25, 0.015
    for io, amort in [(True, 360), (False, 360)]:
        r = engine.break_even_rate(ncf, bal, dscr, cost, io=io, amort_months=amort)
        k = engine.io_constant(r) if io else engine.amort_constant(r, amort)
        loan = ncf / (dscr * k)
        assert engine.refi_gap(bal, loan, cost)["gap"] == pytest.approx(0, abs=1.0)


def test_vectorized_matches_scalar():
    b = np.array([1e7, 2e7]); r = np.array([0.05, 0.04])
    v = engine.balloon(b, r, np.array([360, 300]), np.array([60, 0]))
    assert v[0] == pytest.approx(engine.balloon(1e7, 0.05, 360, 60)) and v[1] == pytest.approx(2e7)


def test_negative_cash_flow_sizes_no_debt():
    """Nick 2026-12-06: max loan floored at $0, gap capped at 100% of the balloon, labeled."""
    r = engine.refi_test(balloon_amt=np.array([100e6, 100e6]), ncf=np.array([-2e6, 8e6]), noi=np.array([-1e6, 9e6]),
                         rate=0.07, io=True, amort_months=360, dscr_min=1.25, dy_min=0.09, ltv_max=0.65, cap=0.07, cost_pct=0.015)
    assert r["max_loan"][0] == 0 and r["gap"][0] == 100e6 and r["gap_pct"][0] == 1.0
    assert r["binding"][0] == engine.NO_DEBT and r["binding"][1] in engine.TESTS
    assert min(r["dscr_loan"][0], r["dy_loan"][0], r["ltv_loan"][0]) == 0
    assert r["max_loan"][1] > 0
