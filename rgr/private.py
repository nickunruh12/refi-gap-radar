"""Private path: turn one user-confirmed loan into the same one-row frame the public engine uses.

Reuses rgr.normalize (payment terms, test date, balloon) so the private and public math are identical.
"""
import re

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

SUFFIX = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mm": 1e6, "mn": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9}


def parse_amount(text):
    """A typed dollar amount (fix 40f): commas and $ allowed, and a K / M / MM / bn suffix ('182M' = $182,000,000).
    Returns None when blank and raises ValueError on anything else it can't read, so '182 million' is never $182."""
    if text is None or not str(text).strip():
        return None
    m = re.fullmatch(r"(-?[\d,]*\.?\d+)\s*([a-z]*)", str(text).strip().lower().lstrip("$").strip())
    if not m or (m[2] and m[2] not in SUFFIX):
        raise ValueError(f"can't read '{text}' as a dollar amount (type 182000000, 182M or 1.2bn)")
    return float(m[1].replace(",", "")) * SUFFIX.get(m[2], 1)


def input_problems(v, asof):
    """Checks on the entered loan (fix 40f); an empty list means the inputs can run. v holds the Private loan form values:
    coupon in percent, dates as dates."""
    out = []
    if v.get("coupon") is not None and not 0.5 <= v["coupon"] <= 20:
        out.append(f"coupon {v['coupon']:g}% is outside 0.5%-20% (type the percent, e.g. 6.25)")
    mat, orig = v.get("mat"), v.get("orig")
    if mat and pd.Timestamp(mat) < pd.Timestamp(asof):
        out.append(f"maturity {pd.Timestamp(mat):%Y-%m-%d} is before the data date {asof}: the loan has already matured")
    if mat and orig and pd.Timestamp(orig) >= pd.Timestamp(mat):
        out.append("origination date is on or after the maturity date")
    return out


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


def ncf_ratio_reserve(ptype, noi, results):
    """Fix 7: when the reserve can't be computed (no units / NRA / revenue), reserves = NOI x (1 - median NCF / NOI of
    ranked public loans of this property type, else all types). Returns (reserve, label)."""
    k = results[(results.bucket == "ranked") & (results.noi_test > 0)]
    ratio = (k.ncf_test / k.noi_test).groupby(k.ptype).median()
    r, who = (ratio[ptype], f"{ptype} loans") if ptype in ratio else ((k.ncf_test / k.noi_test).median(), "all public loans")
    return noi * (1 - r), f"estimated: NOI x (1 - {r:.3f}), the median NCF / NOI of ranked {who} in the filings"


# ---------- sizing mode (fix 6, Nick 2026-12-07): documents with no existing loan ----------
TIERS = {
    "bank": {"name": "Community bank", "dscr": 1.25, "ltv": 0.75, "dy": None, "max": 1e6,
             "source": "Bank practice, 'lower of 75% LTV and 1.25 DSCR' (BiggerPockets lender reply); CLS CRE case study, "
                       "5-unit Los Angeles refi with a community bank at 1.25x / 75% "
                       "(clscre.com/blog/small-multifamily-refinance-hybrid-rate-los-angeles-case-study.html). Agencies "
                       "generally start around $1M (walkerdunlop.com/small-balance)."},
    "agency": {"name": "Agency small loan (Fannie Mae Small Mortgage Loan)", "dscr": 1.25, "ltv": 0.80, "dy": None, "max": 9e6,
               "source": "Fannie Mae Small Mortgage Loan term sheet (multifamily.fanniemae.com): 1.25x min DSCR, 80% max LTV "
                         "(75% for a cash-out refi), up to $9M; Greystone Fannie small term sheet. Freddie Mac retired its SBL "
                         "program 2026-04-15 (multifamily.loans); Conventional Small baseline 1.25x (Freddie Conventional Small FAQ)."},
    "cmbs": {"name": "CMBS conduit", "source": "CMBS conduit hurdles from the filings: 10th-percentile DSCR and debt yield, "
                                               "90th-percentile LTV of loans originated in the 12 months before 2026-12-01"},
}
SIZE_BANDS = [(0, 10e6, "under $10M"), (10e6, 25e6, "$10M-$25M"), (25e6, 75e6, "$25M-$75M"), (75e6, np.inf, "$75M and up")]  # Claude's choice
AMORT_MONTHS = 360  # sizing mode sizes every tier on a 30-year amortizing payment (conservative for IO conduit loans)
TERM_YEARS = 10
MIN_COHORT = 10


def recent_originations(loans, asof):
    """Per-loan DSCR / debt yield / LTV / cap at securitization for loans originated in the 12 months before `asof`."""
    from rgr import calibrate
    w = calibrate.window(loans, asof)
    m = calibrate.metrics(w)
    return m.assign(state=w.state.values, whole_orig=(w.orig_amt * w.whole_bal / w.bal).values)


def _band(amount):
    return next(lbl for lo, hi, lbl in SIZE_BANDS if lo <= amount < hi)


def cmbs_hurdles(ctype, state, amount, recent, cal):
    """Type + state + size band when 10+ recent loans, else the type's national calibration."""
    band = _band(max(amount, 0))
    m = recent[(recent.ctype == ctype) & (recent.state == state)]
    m = m[m.whole_orig.map(lambda a: _band(a) == band)]
    if m[["dscr", "dy", "ltv"]].notna().all(axis=1).sum() >= MIN_COHORT:
        return {"dscr": m.dscr.quantile(0.10), "dy": m.dy.quantile(0.10), "ltv": m.ltv.quantile(0.90),
                "cohort": f"{ctype} + {state} + loans {band}: {len(m)} recent loans"}
    c = cal.set_index("ctype").loc[ctype if ctype in set(cal.ctype) else "ALL"]
    return {"dscr": c.dscr_min, "dy": c.dy_min, "ltv": c.ltv_max,
            "cohort": f"{ctype} national ({int(c.n)} recent loans; under {MIN_COHORT} for {state or 'this state'} + {band})"}


def cap_rate(ctype, state, recent, cal):
    m = recent[(recent.ctype == ctype) & (recent.state == state)].cap.dropna()
    if len(m) >= MIN_COHORT:
        return m.median(), f"median appraisal cap, {ctype} + {state} ({len(m)} recent loans)"
    c = cal.set_index("ctype").loc[ctype if ctype in set(cal.ctype) else "ALL"]
    return c.cap, f"median appraisal cap, {ctype} national ({int(c.n)} recent loans)"


def size_tests(noi, ncf, rate, dscr, dy, ltv, value):
    k = engine.amort_constant(rate, AMORT_MONTHS)
    s = engine.max_loan(ncf, noi, dscr, k, dy if dy else np.inf, ltv, noi / value if value else np.nan)
    if value:  # value given directly (asking price): LTV loan = LTV x value
        s["ltv_loan"] = max(ltv * value, 0.0)
        s["value"] = value
        tests = {"DSCR": s["dscr_loan"], "Debt yield": s["dy_loan"] if dy else np.inf, "LTV": s["ltv_loan"]}
        b = min(tests, key=tests.get)
        s["max_loan"], s["binding"] = max(tests[b], 0.0), b if tests[b] > 0 else engine.NO_DEBT
    s["k"] = k
    return s


def size_property(ptype, state, noi, ncf, asking_price, rate, recent, cal):
    """Max loan, binding test and lender tier for a property with no existing loan. Size under bank terms first,
    then assign the tier: multifamily under $1M community bank, $1M-$9M agency small, else CMBS conduit.
    `rate`: all-in rate for the new loan (monthly-pay basis). Returns a dict."""
    ctype = cal_type(pd.Series([ptype]))[0]
    cap, cap_src = cap_rate(ctype, state, recent, cal)
    value = asking_price if asking_price else noi / cap
    value_src = "asking price in the documents" if asking_price else f"NOI / {cap * 100:.2f}% cap ({cap_src})"
    bank = TIERS["bank"]
    first = size_tests(noi, ncf, rate, bank["dscr"], None, bank["ltv"], value)
    tier = None
    if ptype == "MF":
        tier = "bank" if first["max_loan"] < 1e6 else "agency" if first["max_loan"] <= 9e6 else None
    if tier:
        t = TIERS[tier]
        s = size_tests(noi, ncf, rate, t["dscr"], None, t["ltv"], value)
        if tier == "agency" and s["max_loan"] > t["max"]:
            s["max_loan"], s["binding"] = t["max"], "program maximum ($9M)"
        h = {"dscr": t["dscr"], "dy": None, "ltv": t["ltv"], "cohort": "program terms (do not vary by market)"}
    else:
        tier = "cmbs"
        h = cmbs_hurdles(ctype, state, first["max_loan"], recent, cal)
        s = size_tests(noi, ncf, rate, h["dscr"], h["dy"], h["ltv"], value)
    return {**s, "tier": tier, "tier_name": TIERS[tier]["name"], "tier_source": TIERS[tier]["source"], "hurdles": h,
            "value": value, "value_src": value_src, "cap": cap, "rate": rate}


def sizing_rate(date, tier, ptype, cal, asof):
    """All-in rate at `date`: forward 10-year Treasury (monthly basis) + spread. Conduit: calibrated spread by type;
    bank and agency: the cited Fannie Mae spread, an assumption for small loans. Returns (rate, label)."""
    from rgr import rates, refi
    t1 = max((pd.Timestamp(date) - pd.Timestamp(asof)).days / 365.25, 0)
    index = float(rates.bey_to_monthly(rates.forward_treasury_bey(t1, TERM_YEARS, asof)))
    if tier == "cmbs":
        ctype = cal_type(pd.Series([ptype]))[0]
        spread = float(cal.set_index("ctype").loc[ctype if ctype in set(cal.ctype) else "ALL"].spread)
        lbl = "calibrated conduit spread"
    else:
        spread = refi.AGENCY["spread"]
        lbl = "assumption: Fannie Mae 10-year spread (Northmarq 2026-11-29) used for small bank and agency loans"
    return index + spread, f"10-year Treasury {'forward' if t1 > 0 else 'spot'} {index * 100:.2f}% + {spread * 100:.2f}% spread ({lbl})"


# ---------- sizing mode on the refi engine (fixes 32 / 32b, Nick 2026-12-07) ----------
# Default new loan by tier. Community bank: 5-year fixed, 30-year amortization (CLS CRE case study: 6-year term, 30-year
# amortization; 5 years is the nearest standard term, an assumption). Agency small: 10-year fixed, 30-year (Fannie Mae
# Small Mortgage Loan term sheet: terms 5-30 years, up to 30-year amortization). CMBS conduit: 10-year fixed, 30-year.
TIER_STRUCTURE = {"bank": ("5-year fixed", "amortizing (30-year)", "assumption: nearest standard term to the CLS CRE community-bank case study (6-year term, 30-year amortization)"),
                  "agency": ("10-year fixed", "amortizing (30-year)", "Fannie Mae Small Mortgage Loan term sheet: terms 5-30 years, up to 30-year amortization"),
                  "cmbs": ("10-year fixed", "amortizing (30-year)", "standard 10-year conduit loan, sized on a 30-year amortizing payment")}
BRIDGE_TIER = {"name": "Bridge lender",
               "source": "Bridge / floating lender terms: spread over SOFR from Piccard 2026-08 and CRED iQ 2026-07; LTV and debt "
                         "yield from Piccard 2026-08 where published, else conduit calibration; DSCR from conduit calibration. "
                         "Before hedging cost."}
SPREAD_145 = "assumption: 1.45%, Fannie Mae 10-year 80% / 1.25x tier midpoint (Northmarq 2026-11-29), used for bank and agency loans"
TIER_SOURCES = {"bank": {"spread_source": SPREAD_145,
                         "dscr_source": "bank practice 1.25x (BiggerPockets lender reply; CLS CRE case study)",
                         "ltv_source": "bank practice 75% (BiggerPockets lender reply; CLS CRE case study)",
                         "dy_source": "not tested: bank practice sizes on DSCR and LTV"},
                "agency": {"spread_source": SPREAD_145,
                           "dscr_source": "Fannie Mae Small Mortgage Loan term sheet: 1.25x",
                           "ltv_source": "Fannie Mae Small Mortgage Loan term sheet: 80% (75% cash-out)",
                           "dy_source": "not tested: Fannie Mae has no debt-yield test"}}
SIZING_STRUCTURES = ["3-year floating bridge (IO)", "5-year floating (IO)", "5-year fixed", "7-year fixed", "10-year fixed"]
SIZING_AMORTS = ["amortizing (30-year)", "amortizing (25-year)", "full interest-only"]


def sizing_frame(ptype, noi, ncf, dates):
    """One synthetic row per sizing date for refi.run: no existing loan, so the balloon is a $1 placeholder (gap unused)."""
    return pd.DataFrame({"loan_id": [f"sizing-{i}" for i in range(len(dates))], "ptype": ptype, "test_date": pd.to_datetime(dates),
                         "noi_test": float(noi), "ncf_test": float(ncf), "balloon": 1.0, "orig_term": 120.0, "rate_type": "fixed",
                         "io_full": False, "io_term": 0.0, "amort_term": 360.0})


def tier_overrides(tier, sized, structure, value_given):
    """Engine overrides that put refi.run on the tier's terms. Floating structures keep the engine's bridge / floating
    spreads and hurdles (Methods). `sized`: size_property() result (CMBS state + size-band hurdles, cap rate)."""
    o = {}
    if "floating" not in structure:
        if tier in ("bank", "agency"):
            t = TIERS[tier]
            from rgr import refi
            o.update(dscr_min=t["dscr"], dy_min=float("nan"), ltv_max=t["ltv"], spread=refi.AGENCY["spread"])
        else:
            h = sized["hurdles"]
            o.update(dscr_min=float(h["dscr"]), dy_min=float(h["dy"]), ltv_max=float(h["ltv"]))
    o["cap"] = float(sized["cap"]) if not value_given else None
    return {k: v for k, v in o.items() if v is not None}


def size_with_engine(ptype, state, noi, ncf, asking_price, dates, recent, cal, asof, structure=None, amort=None, overrides=None):
    """Sizing mode: tier from size_property (today), then refi.run at each date on the tier's default structure (or the
    user's) with tier hurdles, user overrides on top. With an asking price, the cap rate is NOI / price (value = price
    today, grown with NOI after). Returns (results frame, tier info dict, structure, amort)."""
    from rgr import refi
    guess = sizing_rate(asof, "bank", ptype, cal, asof)[0]
    sized = size_property(ptype, state, noi, ncf, asking_price, guess, recent, cal)
    tier = sized["tier"]
    d_struct, d_amort, d_src = TIER_STRUCTURE[tier]
    structure, amort = structure or d_struct, amort or d_amort
    ov = tier_overrides(tier, sized, structure, bool(asking_price))
    if asking_price:
        ov["cap"] = noi / asking_price
    ov.update(overrides or {})
    frame = sizing_frame(ptype, noi, ncf, dates)
    res = refi.run(frame, cal, asof, structure, amort, overrides=ov).assign(test_date=frame.test_date)
    if tier == "agency" and "floating" not in structure:
        big = res.max_loan > TIERS["agency"]["max"]
        res.loc[big, "max_loan"] = TIERS["agency"]["max"]
        res.loc[big, "binding"] = "program maximum ($9M)"
    res["value"] = np.where(asking_price, asking_price * res.noi_at_test / noi, res.value) if asking_price else res.value
    info = {"tier": tier, "tier_name": TIERS[tier]["name"], "tier_source": TIERS[tier]["source"], "cohort": sized["hurdles"]["cohort"],
            "value_src": sized["value_src"], "structure_src": d_src, "default_structure": d_struct, "default_amort": d_amort}
    if "floating" in structure:  # fix 33b: a bridge / floating structure is a bridge lender's loan, on bridge terms
        info.update(tier="bridge", tier_name=BRIDGE_TIER["name"], tier_source=BRIDGE_TIER["source"], cohort="bridge terms by property type")
    else:  # fix 33c: cite the source of the hurdle and spread actually used
        res = res.assign(**TIER_SOURCES.get(tier, {}))
        if tier == "cmbs":
            res = res.assign(**{k: f"CMBS conduit filings, {sized['hurdles']['cohort']}" for k in ("dscr_source", "dy_source", "ltv_source")})
    return res, info, structure, amort
