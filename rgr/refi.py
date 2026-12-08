"""Run the refi test for one loan or the whole universe.

For each loan: balloon at the test date (from normalize), NOI / NCF for the test, a refi structure (like-for-like by
default), an all-in rate (forward Treasury or forward SOFR average for the new term starting at the test date, plus a
table-lookup spread), the three sizing tests, the gap, the binding test, the break-even rate and the rate scenarios.
"""
import numpy as np
import pandas as pd

from rgr import engine, normalize, rates, terms
from rgr.growth import cal_type

SOFR_CURVE_START = pd.Period("2026-12", "M")

# Public, cited defaults (rgr/defaults_sources.md). Keyed by calibration type; "other" covers the rest.
BRIDGE_SPREAD = {"MF": 0.0275, "IN": 0.0270, "OF": 0.0470, "LO": 0.0425, "other": 0.0303}
BRIDGE_LTV = {"MF": 0.75, "IN": 0.66, "OF": 0.70, "LO": 0.63, "other": 0.70}
BRIDGE_DY = {"MF": 0.075, "IN": 0.088, "OF": 0.125, "LO": 0.12}
AGENCY = {"spread": 0.0145, "dscr_min": 1.25, "ltv_max": 0.80, "term": 10, "amort_months": 360}

STRUCTURES = {
    "like-for-like": None,
    "3-year floating bridge (IO)": {"rate_type": "floating", "term": 3, "amort": "io", "kind": "bridge"},
    "5-year floating (IO)": {"rate_type": "floating", "term": 5, "amort": "io", "kind": "floating"},
    "5-year fixed": {"rate_type": "fixed", "term": 5, "kind": "fixed"},
    "7-year fixed": {"rate_type": "fixed", "term": 7, "kind": "fixed"},
    "10-year fixed": {"rate_type": "fixed", "term": 10, "kind": "fixed"},
    "Agency 10-year fixed (multifamily)": {"rate_type": "fixed", "term": 10, "amort": "amortizing", "kind": "agency"},
}
AMORT_CHOICES = ["same as current loan", "amortizing (30-year)", "amortizing (25-year)", "full interest-only", "partial IO (first half of term)"]


def _lookup(table, ctype):
    return pd.Series(ctype).map(lambda t: table.get(t, table.get("other", np.nan))).to_numpy(float)


def like_for_like(loans):
    """Same rate type, nearest standard term, same amortization (full IO, partial IO or amortizing)."""
    term_y = loans.orig_term / 12
    fixed_term = np.select([term_y < 6, term_y < 8.5], [5, 7], 10)
    float_term = np.where(term_y < 4, 3, 5)
    amort = np.where(loans.io_full, "io", np.where(loans.io_term > 0, "partial", "amortizing"))
    return pd.DataFrame({
        "rate_type": loans.rate_type.to_numpy(),
        "term": np.where(loans.rate_type == "floating", float_term, fixed_term),
        "amort": amort,
        "amort_months": loans.amort_term.where(loans.amort_term > 0, 360).to_numpy(),
        "io_months": np.where(amort == "partial", loans.io_term, np.where(amort == "io", 10_000, 0)),
        "kind": np.where(loans.rate_type == "floating", "floating", "fixed"),
    }, index=loans.index)


def structure_frame(loans, name="like-for-like", amort_choice="same as current loan"):
    s = like_for_like(loans)
    spec = STRUCTURES[name]
    if spec:
        for k, v in spec.items():
            s[k] = v
        if spec.get("kind") == "agency":
            s["amort_months"] = AGENCY["amort_months"]; s["io_months"] = 0
        if spec.get("amort") == "io":
            s["io_months"] = 10_000
    if amort_choice == "amortizing (30-year)":
        s["amort"] = "amortizing"; s["amort_months"] = 360; s["io_months"] = 0
    elif amort_choice == "amortizing (25-year)":
        s["amort"] = "amortizing"; s["amort_months"] = 300; s["io_months"] = 0
    elif amort_choice == "full interest-only":
        s["amort"] = "io"; s["io_months"] = 10_000
    elif amort_choice == "partial IO (first half of term)":
        s["amort"] = "partial"; s["amort_months"] = 360; s["io_months"] = s.term * 6
    return s


def years_from(asof, dates):
    return ((dates - pd.Timestamp(asof)).dt.days / 365.25).clip(lower=0).to_numpy()


def base_rates(loans, s, asof, backtest=False):
    """Index rate for the new loan in monthly-pay basis: forward Treasury (fixed) or forward SOFR average (floating)."""
    t1 = years_from(asof, loans.test_date)
    tsy_fwd = rates.bey_to_monthly(rates.forward_treasury_bey(t1, s.term.to_numpy(float), asof))
    tsy_spot = rates.bey_to_monthly(rates.forward_treasury_bey(0, s.term.to_numpy(float), asof))
    if backtest:
        spot, _ = rates.sofr_spot(asof)
        sofr_fwd = np.full(len(loans), spot); sofr_spot = sofr_fwd
    else:
        start_m = ((loans.test_date.dt.year - SOFR_CURVE_START.year) * 12 + (loans.test_date.dt.month - SOFR_CURVE_START.month)).clip(lower=0).to_numpy()
        sofr_fwd = rates.sofr_forward_avg(start_m, s.term.to_numpy(float) * 12)
        sofr_spot = np.full(len(loans), rates.sofr_spot(asof)[0])
    floating = (s.rate_type == "floating").to_numpy()
    return np.where(floating, sofr_fwd, tsy_fwd), np.where(floating, sofr_spot, tsy_spot), t1


NOI_BASES = {"projected": "Projected (historical growth)", "flat": "Flat (stress)"}  # projected is the default (Nick 2026-12-06)
NOI_BASIS_NOTES = {"flat": "today's NOI held flat to the test date (stress case)",
                   "projected": "today's NOI grown to the test date at historical same-store growth by type and metro "
                                "(trimmed to the 5th-95th percentile within type; history, not a forecast)"}


def growth_label(growth, proj_growth=None, level=None, n=None):
    """One-line NOI basis label for a result: flat, projected (historical rate) or a manual growth rate."""
    if not growth:
        return f"{NOI_BASES['flat']}: {NOI_BASIS_NOTES['flat']}"
    if proj_growth is not None and abs(growth - proj_growth) < 5e-5:  # within the input display precision (0.01%)
        return f"{NOI_BASES['projected']}: {growth * 100:.2f}%/yr ({level}, {n:.0f} loans), estimated, history not forecast"
    return f"Manual NOI growth {growth * 100:.2f}%/yr to the test date"


def basis_overrides(loans, noi_basis):
    """Overrides that put refi.run on an NOI basis: projected = the loan's growth_proj to the test date."""
    return {"noi_growth": loans.growth_proj.to_numpy()} if noi_basis == "projected" else {}


HURDLE_BASES = {"limit": ("dscr_min", "dy_min", "ltv_max"), "median": ("dscr_median", "dy_median", "ltv_median")}


def hurdles(loans, s, cal, basis="limit"):
    """Spread and sizing hurdles: a deterministic table lookup by property type x structure.
    basis "limit" = lender's limit (P10 DSCR / DY, P90 LTV); "median" = typical lender (median of recent originations)."""
    ct = cal_type(loans.ptype).to_numpy()
    c = cal.set_index("ctype")
    get = lambda col: c[col].reindex(ct).to_numpy(float)
    d, y, v = HURDLE_BASES[basis]
    h = pd.DataFrame({"dscr_min": get(d), "dy_min": get(y), "ltv_max": get(v),
                      "spread": get("spread"), "cap": get("cap")}, index=loans.index)
    h["hurdle_source"] = c["source"].reindex(ct).to_numpy() + ("; median hurdles (typical lender)" if basis == "median" else "")
    h["spread_source"] = "calibrated conduit fixed spread over matched Treasury (" + h.hurdle_source + ")"
    for k in ("dscr_source", "dy_source", "ltv_source"):
        h[k] = h.hurdle_source
    kind = s.kind.to_numpy()
    flo = np.isin(kind, ["floating", "bridge"])
    h.loc[flo, "spread"] = _lookup(BRIDGE_SPREAD, ct)[flo]
    h.loc[flo, "spread_source"] = "public bridge / CRE CLO spread over SOFR (Piccard 2026-08, CRED iQ 2026-07); no floating originations in the filings"
    br = kind == "bridge"
    h.loc[br, "ltv_max"] = _lookup(BRIDGE_LTV, ct)[br]
    bdy = _lookup(BRIDGE_DY, ct)
    use = br & ~np.isnan(bdy)
    h.loc[use, "dy_min"] = bdy[use]
    h.loc[br, "dscr_source"] = "conduit calibration, 10th-percentile DSCR (" + h.loc[br, "hurdle_source"] + ")"
    h.loc[br, "ltv_source"] = "bridge LTV by property type (Piccard 2026-08)"
    h.loc[use, "dy_source"] = "bridge debt yield by property type (Piccard 2026-08)"
    h.loc[br, "hurdle_source"] = "bridge LTV / debt yield from Piccard 2026-08 where published; DSCR from conduit calibration"
    ag = kind == "agency"
    h.loc[ag, ["spread", "dscr_min", "ltv_max"]] = [AGENCY["spread"], AGENCY["dscr_min"], AGENCY["ltv_max"]]
    h.loc[ag, "dy_min"] = np.nan  # agency has no debt-yield test
    h.loc[ag, "spread_source"] = "Fannie Mae 10-year, 80% / 1.25x tier midpoint (Northmarq 2026-11-29)"
    h.loc[ag, "hurdle_source"] = "Fannie Mae conventional term sheet: 1.25x / 80%, no debt-yield test"
    h.loc[ag, ["dscr_source", "dy_source", "ltv_source"]] = h.loc[ag, "hurdle_source"]
    return h


def set_io_months(s, io_months):
    """Interest-only months of the new loan (fix 32b). At or above the term = full IO; 0 = amortizing from day one.
    Partial IO is sized on the amortizing payment, as lenders do; only full IO uses the interest-only constant."""
    io_m = float(io_months)
    full = io_m >= s.term * 12
    s = s.copy()
    s["amort"] = np.where(full, "io", np.where(io_m > 0, "partial", "amortizing"))
    s["io_months"] = np.where(full, 10_000, io_m)
    s["amort_months"] = s.amort_months.where(s.amort_months > 0, 360)
    return s


def run(loans, cal, asof, structure="like-for-like", amort_choice="same as current loan", overrides=None, backtest=False, hurdle_basis="limit"):
    """Vectorized refi test. `overrides` (all optional, scalars): dscr_min, dy_min, ltv_max, cap, spread, cost_pct,
    noi_growth (annual, to the test date), rate_shift (added to the all-in rate), cap_shift, all_in (replaces index +
    spread for the new loan; rate_shift still applies, so the +/-100 bp scenarios move around it), io_months (new loan)."""
    o = {"cost_pct": 0.015, "noi_growth": 0.0, "rate_shift": 0.0, "cap_shift": 0.0}
    o.update({k: v for k, v in (overrides or {}).items() if v is not None})
    loans = loans.reset_index(drop=True)
    s = structure_frame(loans, structure, amort_choice)
    if "io_months" in o:
        s = set_io_months(s, o["io_months"])
    h = hurdles(loans, s, cal, hurdle_basis)
    for k in ["dscr_min", "dy_min", "ltv_max", "cap", "spread"]:
        if k in o:
            h[k] = o[k]
    h["cap"] = h.cap + o["cap_shift"]
    base, spot, t1 = base_rates(loans, s, asof, backtest)
    io = (s.amort == "io").to_numpy()
    amort_m = s.amort_months.to_numpy(float)
    grow = (1 + o["noi_growth"]) ** t1
    noi = loans.noi_test.to_numpy() * grow
    ncf = loans.ncf_test.to_numpy() * grow
    bal = loans.balloon.to_numpy()
    cost = o["cost_pct"]
    dy = h.dy_min.to_numpy(float)
    # no DY test: leave NaN; engine.max_loan skips a NaN test. (Turning it into an infinite minimum, as before, made the
    # debt-yield loan NOI / inf = $0, so the Agency structure and a typed 0% debt yield sized every loan at $0.)

    def at(rate):
        r = engine.refi_test(balloon_amt=bal, ncf=ncf, noi=noi, rate=rate, io=io, amort_months=amort_m,
                             dscr_min=h.dscr_min.to_numpy(float), dy_min=dy, ltv_max=h.ltv_max.to_numpy(float),
                             cap=h.cap.to_numpy(float), cost_pct=cost, act360=True)
        return r

    all_in = (np.full(len(loans), float(o["all_in"])) if "all_in" in o else base + h.spread.to_numpy(float)) + o["rate_shift"]
    r = at(all_in)
    out = pd.DataFrame({
        "loan_id": loans.loan_id, "index_rate": base, "spread": h.spread, "all_in": all_in, "k": r["k"],
        "noi_at_test": noi, "ncf_at_test": ncf, "years_to_test": t1,
        "dscr_min": h.dscr_min, "dy_min": h.dy_min, "ltv_max": h.ltv_max, "cap": h.cap,
        "dscr_loan": r["dscr_loan"], "dy_loan": np.where(np.isinf(r["dy_loan"]), np.nan, r["dy_loan"]), "ltv_loan": r["ltv_loan"],
        "value": r["value"], "max_loan": r["max_loan"], "binding": r["binding"], "gap": r["gap"], "gap_pct": r["gap_pct"],
        "hurdle_source": h.hurdle_source, "spread_source": h.spread_source, "dscr_source": h.dscr_source, "dy_source": h.dy_source,
        "ltv_source": h.ltv_source, "all_in_user": "all_in" in o,
        "s_rate_type": s.rate_type, "s_term": s.term, "s_amort": s.amort, "s_amort_months": s.amort_months, "s_io_months": s.io_months, "s_kind": s.kind,
    })
    out["gap_up100"] = at(all_in + 0.01)["gap_pct"]
    out["gap_down100"] = at(all_in - 0.01)["gap_pct"]
    today = at(spot + h.spread.to_numpy(float) + o["rate_shift"])
    out["today_rate"] = spot + h.spread.to_numpy(float) + o["rate_shift"]
    out["gap_today"] = today["gap_pct"]
    dy_short = r["dy_loan"] * (1 - cost) < bal
    ltv_short = r["ltv_loan"] * (1 - cost) < bal
    no_debt = r["max_loan"] <= 0
    capped = (dy_short | ltv_short) & ~no_debt
    out["be_cap"] = np.select([dy_short & ltv_short, dy_short, ltv_short], ["debt yield and LTV", "debt yield", "LTV"], "")
    out["be_cap"] = out.be_cap.where(capped, "")
    # fix 9 (Nick 2026-12-07): no break-even when debt yield or LTV keeps the loan below the balloon at any rate
    be = engine.break_even_rate(ncf, bal, h.dscr_min.to_numpy(float), cost, io, amort_m)
    out["be_rate"] = np.where(capped | no_debt, np.nan, be)
    cap_loan = np.fmin(np.where(dy_short, r["dy_loan"], np.nan), np.where(ltv_short, r["ltv_loan"], np.nan))
    out["be_cap_loan"] = np.where(capped, cap_loan, np.nan)
    out["dscr_stop_rate"] = np.where(capped, engine.break_even_rate(ncf, cap_loan, h.dscr_min.to_numpy(float), 0.0, io, amort_m), np.nan)
    out["be_note"] = [be_caption(*a) for a in zip(no_debt, out.be_cap, out.be_cap_loan, out.dscr_stop_rate, out.be_rate)]
    out["band"] = np.where(bal > 0, band(out.gap_pct), "fully amortizes")
    return out


def adjust_loan(row, noi=None, test_date=None):
    """Loan detail overrides. noi: today's NOI, NCF scaled at the loan's own NCF / NOI ratio. test_date: new test date,
    balloon re-run to it from the remaining IO and amortization (forward rates and growth follow the new date in run)."""
    d = row.copy()
    if noi is not None:
        ratio = d.ncf_test / d.noi_test
        d["noi_test"] = float(noi)
        d["ncf_test"] = float(noi) * ratio
        d["noi_source"] = "override: today's NOI entered by the user"
        d["ncf_ratio_source"] = "override: NCF = entered NOI x the loan's NCF / NOI ratio " + ratio.round(3).astype(str)
    if test_date is not None:
        d["test_date"] = pd.Timestamp(test_date)
        d["test_basis"] = "test date override"
        d["months_to_test"] = normalize.months_between(d.report_end, d.test_date)
        d = normalize.balloon(d)
    return d


def amort_text(r):
    io_m, am = r["s_io_months"], r["s_amort_months"]
    return {"io": "full IO", "amortizing": f"{am / 12:.0f}-year amortization",
            "partial": f"IO for {terms.months(io_m)}, then {am / 12:.0f}-year amortization"}[r["s_amort"]]


def index_label(r):
    """One label for the new loan's index, used by the New loan line and the assumptions tables (fix 33c)."""
    return f"{r['s_term']:.0f}-year forward Treasury" if r["s_rate_type"] == "fixed" else "forward SOFR (average over the term)"


def index_source(r):
    return ("FRED Treasury curve 2026-12-01, forward to the test date" if r["s_rate_type"] == "fixed"
            else "A.CRE SOFR forward curve 2026-12-02, 6-month smoothed")


def structure_line(r):
    """One plain-English line for the selected new loan, from one refi.run result row."""
    amort = amort_text(r)
    index = index_label(r)
    shift = r["all_in"] - r["index_rate"] - r["spread"]
    shift_txt = f" {'+' if shift > 0 else '-'} {abs(shift) * 1e4:.0f} bp shift" if abs(shift) > 1e-9 else ""
    dy = "no DY test" if pd.isna(r["dy_min"]) else f"DY {r['dy_min'] * 100:.1f}%"
    rate = (f"all-in rate set by user {r['all_in'] * 100:.2f}%" if r.get("all_in_user") else
            f"{index} {r['index_rate'] * 100:.2f}% + {r['spread'] * 100:.2f}% spread{shift_txt} = {r['all_in'] * 100:.2f}% all-in")
    return (f"New loan: {r['s_term']:.0f}-year {r['s_rate_type']}, {amort}, {rate}, sized on min DSCR "
            f"{r['dscr_min']:.2f}x / {dy} / LTV {r['ltv_max'] * 100:.0f}%")


def be_caption(no_debt, cap, cap_loan, stop_rate, be_rate):
    """Plain-English break-even line (fix 9)."""
    if no_debt:
        return f"{terms.NO_DEBT}; no rate closes the gap."
    if cap:
        verb = "caps" if cap in ("LTV", "debt yield") else "cap"
        if pd.isna(stop_rate):
            return f"No rate closes the gap: {cap} {verb} the loan at {terms.money(cap_loan)} at any rate."
        return f"No rate closes the gap. Below about {stop_rate * 100:.1f}%, {cap} {verb} the loan at {terms.money(cap_loan)}."
    if pd.isna(be_rate):
        return "No rate at or above 0% closes the gap: amortization alone keeps the DSCR loan below the balloon."
    return f"The gap closes at an all-in rate of {be_rate * 100:.2f}% or lower."


def break_even_text(r):
    """Break-even all-in rate for a table cell, or 'n/a' (with why) when no rate closes the gap."""
    if r.get("max_loan") is not None and r.get("max_loan") <= 0:
        return f"n/a: {terms.NO_DEBT.lower()}"
    cap = r.get("be_cap") or ""
    if cap:
        return f"n/a: {cap} {'caps' if cap in ('LTV', 'debt yield') else 'cap'} the loan at {terms.money(r['be_cap_loan'])}"
    return "n/a" if pd.isna(r.get("be_rate")) else f"{r['be_rate'] * 100:.2f}%"


def band(gap_pct):
    g = pd.Series(gap_pct)
    return np.select([g.isna(), g <= 0, g <= 0.10, g <= 0.25], ["n/a", "no gap", "0-10%", "10-25%"], "over 25%")
