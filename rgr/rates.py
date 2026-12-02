"""Rate curve, basis conversion and forward rates.

Conventions:
- Treasury CMT yields (FRED DGSx) are semiannual bond-equivalent (BEY), in decimals here (5.06% -> 0.0506).
- Loan payment basis is monthly nominal: NOMINAL(EFFECT(y, 2), 12).
- Forwards are computed on effective annual rates, then converted back to BEY.
- CMT par yields are used as if they were zero-coupon rates.
  # ponytail: par-as-zero approximation, error is a few bp at 2026 curve slopes; bootstrap zeros if precision matters.
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RATES = ROOT / "data" / "rates"
TENORS = {"DGS1": 1, "DGS2": 2, "DGS3": 3, "DGS5": 5, "DGS7": 7, "DGS10": 10, "DGS20": 20, "DGS30": 30}
SOFR_FILE = RATES / "sofr_forward_2026-12-02.json"


def bey_to_eff(y):
    return (1 + np.asarray(y, dtype=float) / 2) ** 2 - 1


def eff_to_bey(e):
    return 2 * ((1 + np.asarray(e, dtype=float)) ** 0.5 - 1)


def bey_to_monthly(y):
    """NOMINAL(EFFECT(y, 2), 12)."""
    return 12 * ((1 + np.asarray(y, dtype=float) / 2) ** (2 / 12) - 1) if np.ndim(y) else float(12 * ((1 + y / 2) ** (2 / 12) - 1))


def monthly_to_bey(m):
    return 2 * ((1 + np.asarray(m, dtype=float) / 12) ** 6 - 1) if np.ndim(m) else float(2 * ((1 + m / 12) ** 6 - 1))


@lru_cache(maxsize=None)
def treasury_curve(asof):
    """Last FRED observation on or before `asof` for each tenor. Returns (tenors_years, bey_yields, dates)."""
    ts, ys, ds = [], [], []
    for code, t in TENORS.items():
        s = pd.read_csv(RATES / f"{code}.csv", na_values=".")
        s = s[pd.to_datetime(s.observation_date) <= pd.Timestamp(asof)].dropna()
        ts.append(t); ys.append(float(s.iloc[-1, 1]) / 100); ds.append(s.iloc[-1, 0])
    return np.array(ts, float), np.array(ys), ds


def spot_effective(t_years, asof):
    """Effective annual spot rate at maturity t (years), linear in effective rate, flat outside 1-30 years."""
    ts, ys, _ = treasury_curve(asof)
    return np.interp(t_years, ts, bey_to_eff(ys))


def forward_effective(r1, t1, r2, t2):
    """f = ((1+r2)^t2 / (1+r1)^t1)^(1/(t2-t1)) - 1 on effective annual rates."""
    return ((1 + r2) ** t2 / (1 + r1) ** t1) ** (1 / (t2 - t1)) - 1


def forward_treasury_bey(start_years, term_years, asof):
    """Forward Treasury (BEY) for a `term_years` loan starting `start_years` from `asof`. Start <= 0 uses spot."""
    t1 = np.maximum(np.asarray(start_years, float), 0.0)
    t2 = t1 + np.asarray(term_years, float)
    r1, r2 = spot_effective(t1, asof), spot_effective(t2, asof)
    with np.errstate(divide="ignore", invalid="ignore"):
        f = np.where(t1 > 1e-9, forward_effective(r1, np.where(t1 > 1e-9, t1, 1.0), r2, t2), r2)
    return eff_to_bey(f)


@lru_cache(maxsize=None)
def sofr_smoothed():
    """A.CRE SOFR forward curve (monthly 1M SOFR, %), 6-month trailing moving average to calm the noisy far end."""
    d = json.loads(SOFR_FILE.read_text())
    raw = pd.Series(d["monthly_1m_sofr_pct"], dtype=float) / 100
    start = pd.Period(d["start_month"], "M")
    return start, raw.rolling(6, min_periods=1).mean().to_numpy(), d


def sofr_forward_avg(start_months, term_months):
    """Average smoothed forward SOFR over [start, start + term) months from the curve start.
    Months past the end of the curve (121 points) hold the last smoothed value flat."""
    _, s, _ = sofr_smoothed()
    cum = np.concatenate([[0.0], np.cumsum(s)])
    n = len(s)

    def total(m):
        m = np.maximum(np.asarray(m, float), 0.0)
        whole = np.minimum(np.floor(m), n).astype(int)
        inside = cum[whole]
        extra = np.maximum(m - n, 0.0) * s[-1]
        frac = np.where(m < n, (m - np.floor(m)) * s[np.minimum(whole, n - 1)], 0.0)
        return inside + frac + extra

    a = np.asarray(start_months, float)
    b = a + np.asarray(term_months, float)
    return (total(b) - total(a)) / np.maximum(b - a, 1e-9)


def sofr_spot(asof):
    s = pd.read_csv(RATES / "SOFR.csv", na_values=".").dropna()
    s = s[pd.to_datetime(s.observation_date) <= pd.Timestamp(asof)]
    return float(s.iloc[-1, 1]) / 100, s.iloc[-1, 0]
