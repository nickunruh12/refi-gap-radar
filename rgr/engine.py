"""Refi math: balloon, debt constants, sizing, gap, break-even rate.

Every function works on plain floats or on numpy arrays (one element per loan), so the same code serves the
loan-detail screen and the 15,000-loan screen.
Money is float64 here, not Decimal: the universe runs vectorized in pandas. Tests pin the results to $0.01 / $1.
Rounding happens only at presentation.
"""
import numpy as np

ACT360 = 365 / 360


def _out(x):
    return float(x) if np.ndim(x) == 0 else x


def io_constant(rate, act360=True):
    """Interest-only annual debt constant. Actual/360 loans pay 365/360 x the coupon per year."""
    return _out(np.asarray(rate, float) * (ACT360 if act360 else 1.0))


def amort_constant(rate, n_months):
    """12 x PMT(rate/12, n): annual payment per $1 of loan."""
    i = np.asarray(rate, float) / 12
    n = np.asarray(n_months, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        k = np.where(i > 0, 12 * i / (1 - (1 + np.where(i > 0, i, 1.0)) ** -n), 12 / n)
    return _out(k)


def balloon(bal, rate, n_months, p_months):
    """Balance after p level payments on a loan with N amortizing months left:
    B_p = B ((1+i)^N - (1+i)^p) / ((1+i)^N - 1), zero-rate guard B (1 - p/N)."""
    B = np.asarray(bal, float); i = np.asarray(rate, float) / 12
    N = np.asarray(n_months, float); p = np.clip(np.asarray(p_months, float), 0, None)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        ii = np.where(i > 0, i, 1.0)
        amort = B * ((1 + ii) ** N - (1 + ii) ** p) / ((1 + ii) ** N - 1)
        flat = B * (1 - p / N)
    out = np.where(i > 0, amort, flat)
    out = np.where(p <= 0, B, np.where((p >= N) | (N <= 0), 0.0, out))
    return _out(out)


def balloon_at_test(bal, rate, io_months_left, amort_months_left, months_to_test):
    """Interest-only months run first, then level amortization until the test date."""
    p = np.clip(np.asarray(months_to_test, float) - np.asarray(io_months_left, float), 0, None)
    return balloon(bal, rate, amort_months_left, p)


def debt_constant(rate, io, amort_months, act360=True):
    return _out(np.where(io, io_constant(rate, act360), amort_constant(rate, amort_months)))


TESTS = np.array(["DSCR", "Debt yield", "LTV"])
NO_DEBT = "None: cash flow can't support any debt"  # binding label when every test sizes $0 or less (Nick 2026-12-06)


def max_loan(ncf, noi, dscr_min, k, dy_min, ltv_max, cap):
    """Max loan = lowest of NCF / (DSCR x k), NOI / DY, LTV x NOI / cap. Returns each test and the binding one.
    Each test and the max loan are floored at $0 (negative cash flow supports no debt), so the gap never exceeds the balloon."""
    with np.errstate(divide="ignore", invalid="ignore"):
        dscr_loan = np.asarray(ncf, float) / (np.asarray(dscr_min, float) * np.asarray(k, float))
        dy_loan = np.asarray(noi, float) / np.asarray(dy_min, float)
        value = np.asarray(noi, float) / np.asarray(cap, float)
        ltv_loan = np.asarray(ltv_max, float) * value
    stack = np.stack(np.broadcast_arrays(dscr_loan, dy_loan, ltv_loan))
    filled = np.where(np.isnan(stack), np.inf, stack)
    idx = filled.argmin(axis=0)
    ml = np.take_along_axis(filled, idx[None], 0)[0]
    ml = np.where(np.isinf(ml), np.nan, ml)
    binding = np.where(ml <= 0, NO_DEBT, TESTS[idx])
    stack, ml = np.maximum(stack, 0), np.maximum(ml, 0)  # NaN stays NaN
    return {"dscr_loan": _out(stack[0]), "dy_loan": _out(stack[1]), "ltv_loan": _out(stack[2]),
            "value": _out(np.broadcast_to(value, ml.shape)), "max_loan": _out(ml), "binding": _out(binding) if np.ndim(ml) else str(binding)}


def refi_gap(balloon_amt, max_loan_amt, cost_pct):
    """Gap = balloon - max loan x (1 - closing costs). Positive = equity the borrower must bring."""
    g = np.asarray(balloon_amt, float) - np.asarray(max_loan_amt, float) * (1 - np.asarray(cost_pct, float))
    b = np.asarray(balloon_amt, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        pct = np.where(b > 0, g / np.where(b > 0, b, 1.0), np.nan)  # no balloon = nothing to refinance
    return {"gap": _out(g), "gap_pct": _out(pct)}


def break_even_rate(ncf, balloon_amt, dscr_min, cost_pct, io, amort_months=360, act360=True):
    """All-in rate at which the DSCR-sized loan net of closing costs equals the balloon.
    NaN when no rate >= 0 works (amortization alone already sinks the DSCR loan)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        k_target = np.asarray(ncf, float) * (1 - np.asarray(cost_pct, float)) / (np.asarray(dscr_min, float) * np.asarray(balloon_amt, float))
    r_io = k_target / (ACT360 if act360 else 1.0)
    # amortizing: bisection on a constant that rises with the rate
    lo = np.zeros_like(k_target); hi = np.full_like(k_target, 0.5)
    for _ in range(80):
        mid = (lo + hi) / 2
        too_high = amort_constant(mid, amort_months) > k_target
        hi = np.where(too_high, mid, hi); lo = np.where(too_high, lo, mid)
    r_am = (lo + hi) / 2
    r_am = np.where(amort_constant(0.0, amort_months) > k_target, np.nan, r_am)
    r_am = np.where(amort_constant(0.5, amort_months) < k_target, np.nan, r_am)
    r = np.where(io, r_io, r_am)
    return _out(np.where(np.isfinite(k_target) & (k_target > 0), r, np.nan))


def refi_test(*, balloon_amt, ncf, noi, rate, io, amort_months, dscr_min, dy_min, ltv_max, cap, cost_pct, act360=True):
    """One full refi test at a given all-in note rate (monthly-pay basis)."""
    k = debt_constant(rate, io, amort_months, act360)
    sized = max_loan(ncf, noi, dscr_min, k, dy_min, ltv_max, cap)
    gap = refi_gap(balloon_amt, sized["max_loan"], cost_pct)
    return {"k": k, **sized, **gap}


def break_even_note(balloon_amt, dy_loan, ltv_loan, cost_pct, be_rate):
    """Plain-English break-even line: if the DY or LTV loan is already short of the balloon, no rate fixes it."""
    short = []
    if dy_loan * (1 - cost_pct) < balloon_amt:
        short.append("Debt yield")
    if ltv_loan * (1 - cost_pct) < balloon_amt:
        short.append("LTV")
    if short:
        return f"Rate can't close the gap; binding test = {' and '.join(short)}"
    if be_rate is None or np.isnan(be_rate):
        return "No rate at or above 0% closes the DSCR gap"
    return f"Gap closes at an all-in rate of {be_rate * 100:.2f}% or lower"
