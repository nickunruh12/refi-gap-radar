"""Cohort benchmark: how does one loan's refi gap compare with similar public loans?

Start narrow (same type, CBSA, zip, origination year, coupon +/-50 bp) and widen until at least MIN_N loans:
drop zip -> state instead of CBSA -> year +/-2 and coupon +/-100 bp -> national. The level used is reported.
"""
import pandas as pd

MIN_N = 10


def _levels(x):
    t, yr, c = x["ptype"], x["year"], x["rate"]
    base = lambda d: (d.ptype == t)  # noqa: E731
    yr0 = lambda d: d.orig_date.dt.year == yr  # noqa: E731
    yr2 = lambda d: (d.orig_date.dt.year - yr).abs() <= 2  # noqa: E731
    c50 = lambda d: (d.rate - c).abs() <= 0.005  # noqa: E731
    c100 = lambda d: (d.rate - c).abs() <= 0.010  # noqa: E731
    cbsa = lambda d: d.cbsa == x["cbsa"]  # noqa: E731
    return [
        ("type + CBSA + zip + origination year + coupon +/-50 bp", lambda d: base(d) & cbsa(d) & (d.zip == x["zip"]) & yr0(d) & c50(d)),
        ("type + CBSA + origination year + coupon +/-50 bp", lambda d: base(d) & cbsa(d) & yr0(d) & c50(d)),
        ("type + state + origination year + coupon +/-50 bp", lambda d: base(d) & (d.state == x["state"]) & yr0(d) & c50(d)),
        ("type + state + origination year +/-2 + coupon +/-100 bp", lambda d: base(d) & (d.state == x["state"]) & yr2(d) & c100(d)),
        ("type, national, origination year +/-2 + coupon +/-100 bp", lambda d: base(d) & yr2(d) & c100(d)),
        ("type, national", base),
    ]


def benchmark(universe, loan, exclude_id=None):
    """`universe`: ranked results; `loan`: dict-like with ptype, cbsa, zip, state, orig_date, rate, gap_pct.
    Returns dict(level, n, median_gap_pct, share_with_gap, loan_percentile, peers)."""
    x = {"ptype": loan["ptype"], "cbsa": loan.get("cbsa"), "zip": loan.get("zip"), "state": loan.get("state"),
         "year": pd.Timestamp(loan["orig_date"]).year, "rate": loan["rate"]}
    u = universe[universe.loan_id != exclude_id] if exclude_id is not None else universe
    u = u[u.gap_pct.notna()]
    for label, rule in _levels(x):
        peers = u[rule(u).fillna(False)]
        if len(peers) >= MIN_N:
            break
    g = peers.gap_pct
    pct = (g < loan["gap_pct"]).mean() if len(g) and pd.notna(loan.get("gap_pct")) else float("nan")
    return {"level": label, "n": len(peers), "median_gap_pct": g.median(), "share_with_gap": (g > 0).mean(),
            "loan_percentile": pct, "median_dscr_now": peers.dscr_now.median() if "dscr_now" in peers else float("nan"),
            "peers": peers}
