"""Sizing hurdles, spreads and cap rates calibrated from loans originated in the 12 months before the snapshot.

Per loan, at securitization (whole-loan basis):
  DSCR (NCF)  = reported debtServiceCoverageNetCashFlowSecuritizationPercentage
  Debt yield  = NOI at securitization / whole-loan original amount
  LTV         = whole-loan original amount / value at securitization
  Cap rate    = NOI at securitization / value at securitization
  Spread      = coupon (monthly-pay basis) - matched-term Treasury on the origination date, converted to monthly basis
Hurdles are the lender's limit: DSCR_min and DY_min = 10th percentile, LTV_max = 90th percentile (pending decision;
medians printed beside them). Spreads and cap rates use medians. Types with fewer than 20 loans use all-property values.
"""
import numpy as np
import pandas as pd

from rgr import rates
from rgr.growth import cal_type

MIN_N = 20
TYPES = ["MF", "RT", "OF", "LO", "MU", "IN", "SS", "MH"]


def window(loans, asof):
    asof = pd.Timestamp(asof)
    w = loans[(loans.orig_date > asof - pd.DateOffset(months=12)) & (loans.orig_date <= asof) & ~loans.ptype.isin(["SE", "CH"])]
    return w.copy()


def loan_spreads(w):
    """Fixed loans only: coupon minus matched-term Treasury (monthly basis) on the origination date."""
    out = pd.Series(np.nan, index=w.index)
    fixed = w[w.rate_type == "fixed"]
    for date, g in fixed.groupby(fixed.orig_date.dt.normalize()):
        t = rates.forward_treasury_bey(0, (g.orig_term / 12).to_numpy(), date)
        out[g.index] = g.orig_rate.to_numpy() - rates.bey_to_monthly(np.asarray(t))
    return out


def metrics(w):
    whole_orig = w.orig_amt * (w.whole_bal / w.bal)
    m = pd.DataFrame({"ctype": cal_type(w.ptype).values}, index=w.index)
    m["dscr"] = w.dscr_sec_ncf.where(w.dscr_sec_ncf.between(0.5, 10))
    m["dy"] = (w.noi_sec / whole_orig).where(lambda x: x.between(0.01, 0.5))
    m["ltv"] = (whole_orig / w.val_sec).where(lambda x: x.between(0.05, 1.5))
    m["cap"] = (w.noi_sec / w.val_sec).where(lambda x: x.between(0.01, 0.3))
    m["spread"] = loan_spreads(w).where(lambda x: x.between(-0.01, 0.1))
    return m


def summarize(m):
    return pd.Series({
        "n": len(m),
        "dscr_min": m.dscr.quantile(0.10), "dy_min": m.dy.quantile(0.10), "ltv_max": m.ltv.quantile(0.90),
        "dscr_median": m.dscr.median(), "dy_median": m.dy.median(), "ltv_median": m.ltv.median(),
        "spread": m.spread.median(), "cap": m.cap.median(),
        "n_dscr": m.dscr.notna().sum(), "n_dy": m.dy.notna().sum(), "n_ltv": m.ltv.notna().sum(), "n_spread": m.spread.notna().sum(),
    })


def calibrate(loans, asof):
    m = metrics(window(loans, asof))
    allp = summarize(m)
    rows = {"ALL": allp.copy()}
    rows["ALL"]["source"] = f"all-property, {int(allp.n)} loans originated in the 12 months before {pd.Timestamp(asof):%Y-%m-%d}"
    for t in TYPES:
        g = m[m.ctype == t]
        s = summarize(g)
        if len(g) >= MIN_N:
            s["source"] = f"calibrated: {len(g)} loans originated in the 12 months before {pd.Timestamp(asof):%Y-%m-%d}"
        else:
            n = len(g)
            s = allp.copy(); s["n"] = n
            s["source"] = f"all-property values (only {n} {t} loans in the window, under {MIN_N})"
        rows[t] = s
    out = pd.DataFrame(rows).T
    out.index.name = "ctype"
    return out.reset_index()
