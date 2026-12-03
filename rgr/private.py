"""Private path: turn one user-confirmed loan into the same one-row frame the public engine uses.

Reuses rgr.normalize (payment terms, test date, balloon) so the private and public math are identical.
"""
import numpy as np
import pandas as pd

from rgr import engine, normalize
from rgr.growth import cal_type

# S&P CMBS criteria, 2025-08-21 (rgr/defaults_sources.md). unit: per_unit, per_sf or pct_revenue.
RESERVES = {"MF": (300, "per_unit"), "MH": (300, "per_unit"), "OF": (0.35, "per_sf"), "RT": (0.20, "per_sf"),
            "MU": (0.20, "per_sf"), "IN": (0.15, "per_sf"), "WH": (0.15, "per_sf"), "LO": (0.04, "pct_revenue"),
            "SS": (0.15, "per_sf")}
RESERVE_OTHER = (0.25, "per_sf")  # estimated: midpoint of the S&P commercial range
RESERVE_SOURCE = "S&P Global Ratings CMBS criteria (2025-08-21), low end of range; TI/LC not included"

REQUIRED = ["ptype", "zip", "orig_date", "rate", "rate_type", "amort_term", "io_term", "mat", "noi"]


def default_reserve(ptype, nra=None, units=None, revenue=None):
    """Annual replacement reserve and a label saying how it was computed. NaN when the needed size is missing."""
    amt, unit = RESERVES.get(ptype, RESERVE_OTHER)
    size = {"per_unit": units, "per_sf": nra, "pct_revenue": revenue}[unit]
    if size is None or pd.isna(size) or size <= 0:
        return float("nan"), f"needs {'units' if unit == 'per_unit' else 'NRA (SF)' if unit == 'per_sf' else 'total revenue'}"
    label = {"per_unit": f"${amt:,.0f} / unit", "per_sf": f"${amt:.2f} / SF", "pct_revenue": f"{amt:.0%} of revenue"}[unit]
    estimated = " (estimated)" if ptype not in RESERVES else ""
    return amt * size, f"{label} x {size:,.0f}{estimated}; {RESERVE_SOURCE}"


def annualize_t12(amount, months):
    """Partial T-12: scale to 12 months. Returns (annual amount, factor)."""
    factor = 12 / months
    return amount * factor, factor


def build_loan(f, asof, zip_map=None):
    """`f`: confirmed fields (optional bal_date = date of the balance, default the snapshot; optional first_pay). Money in dollars, rate as a decimal, terms in months, dates as Timestamps.
    Needs cur_bal, or orig_bal plus terms. Returns a one-row frame ready for refi.run / flags.compute."""
    asof = pd.Timestamp(asof)
    orig_date = pd.Timestamp(f["orig_date"])
    mat = pd.Timestamp(f["mat"])
    ard = pd.Timestamp(f["ard"]) if f.get("ard") else pd.NaT
    orig_term = f.get("orig_term") or normalize.months_between(pd.Series([orig_date]), pd.Series([ard if pd.notna(ard) else mat]))[0]
    amort = f.get("amort_term") or 0
    io_term = float(f.get("io_term") or 0)
    if not amort:  # amortization 0 = full interest-only, whatever IO months were entered
        io_term = float(orig_term)
    d = pd.DataFrame([{
        "loan_id": "private", "name": f.get("name") or "Private loan", "ptype": f["ptype"], "zip": str(f["zip"]).zfill(5)[:5],
        "state": (f.get("state") or "").upper() or None, "orig_date": orig_date, "first_pay": pd.Timestamp(f["first_pay"]) if f.get("first_pay") else pd.NaT,
        "report_end": pd.Timestamp(f.get("bal_date") or asof),
        "mat": mat, "mat_mod": pd.NaT, "ard": ard, "orig_term": float(orig_term), "io_term": io_term,
        "amort_term": float(amort) if amort else np.nan, "rate": float(f["rate"]), "orig_rate": float(f["rate"]),
        "rate_type": f["rate_type"], "act360": f.get("act360", True), "pi_monthly": np.nan,
    }])
    d["bal"] = float(f.get("cur_bal") or f["orig_bal"])
    d = normalize.payment_terms(d)  # first pass: payments made, remaining IO and amortization
    if f.get("cur_bal"):
        d["bal"] = float(f["cur_bal"]); d["bal_source"] = "entered (current balance)"
    else:
        paid = d.payments_made.iloc[0]
        b = engine.balloon_at_test(float(f["orig_bal"]), d.rate.to_numpy(), io_term if not d.io_full.iloc[0] else 10_000,
                                   float(amort or 360), paid)
        d["bal"] = float(np.asarray(b).ravel()[0]); d["bal_source"] = f"computed from original balance after {paid} payments"
    d = normalize.payment_terms(d)  # again, now with the balance, for debt service
    d = normalize.test_dates(d)
    d["whole_bal"] = d.bal; d["balance_public"] = d.bal
    d = normalize.balloon(d)
    other = float(f.get("other_debt") or 0)
    d["other_debt"] = other
    d["balloon"] = d.balloon + other  # payoff includes other debt due at maturity (labeled)
    noi = float(f["noi"])
    reserves = f.get("reserves")
    reserves = float(reserves) if reserves is not None and not pd.isna(reserves) else 0.0
    d["noi_test"] = noi; d["ncf_test"] = noi - reserves; d["reserves"] = reserves
    d["noi_ann"] = noi; d["ncf_ann"] = noi - reserves
    d["rev_ann"] = f.get("revenue") or np.nan
    d["val_sec"] = f.get("value") or np.nan
    d["nra"] = f.get("nra") or np.nan; d["units"] = f.get("units") or np.nan
    d["implied_whole_ds"] = d.piece_ds
    d["status"] = "0"
    for i in (1, 2, 3):
        t = (f.get("tenants") or [])[i - 1] if len(f.get("tenants") or []) >= i else {}
        d[f"ten{i}"] = t.get("name"); d[f"ten{i}_sf"] = t.get("sf") or np.nan
        d[f"ten{i}_exp"] = pd.Timestamp(t["exp"]) if t.get("exp") else pd.NaT
    cb = None
    if zip_map is not None:
        hit = zip_map[zip_map.zip == d.zip.iloc[0]]
        cb = hit.iloc[0] if len(hit) else None
    d["cbsa"] = cb.cbsa if cb is not None else None
    d["cbsa_title"] = cb.cbsa_title if cb is not None else None
    d["ctype"] = cal_type(d.ptype)
    return d
