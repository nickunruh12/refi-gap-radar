"""One filter dict drives the Screen: the sidebar widgets and the AI query box both produce it.

Every key is optional (None = no filter). The AI tool schema (rgr/ai.py) is built from FILTER_KEYS.
"""
import pandas as pd

from rgr.flags import FILTER_FLAGS

PTYPES = {"MF": "Multifamily", "RT": "Retail", "OF": "Office", "LO": "Lodging", "MU": "Mixed use", "IN": "Industrial",
          "WH": "Warehouse", "SS": "Self storage", "MH": "Manufactured housing", "HC": "Healthcare", "OT": "Other",
          "ZZ": "Missing"}
BANDS = ["no gap", "0-10%", "10-25%", "over 25%", "n/a"]  # fix 40u: "fully amortizes" loans are excluded, never ranked

FILTER_KEYS = {
    "test_from": ("string", "Earliest test date (maturity or anticipated repayment date), YYYY-MM"),
    "test_to": ("string", "Latest test date, YYYY-MM"),
    "states": ("array", "Two-letter US state codes"),
    "cbsa": ("string", "Text that must appear in the metro (CBSA) name, e.g. 'Houston'"),
    "ptypes": ("array", "Property type codes: " + ", ".join(f"{k} {v}" for k, v in PTYPES.items())),
    "vintage_from": ("integer", "Earliest origination year"),
    "vintage_to": ("integer", "Latest origination year"),
    "coupon_min": ("number", "Minimum current coupon, percent (e.g. 4.0)"),
    "coupon_max": ("number", "Maximum current coupon, percent"),
    "size_min_m": ("number", "Minimum whole-loan balance, $ millions"),
    "size_max_m": ("number", "Maximum whole-loan balance, $ millions"),
    "deal": ("string", "Text that must appear in the deal / issuer name, e.g. 'BANK5' or 'JPMCC'"),
    "flags": ("array", "Loans must carry every listed flag: " + ", ".join(FILTER_FLAGS.values())),
    "bands": ("array", "Refi-gap bands to keep: " + ", ".join(BANDS)),
    "min_gap_pct": ("number", "Minimum refi gap as percent of the balloon (e.g. 10)"),
}


def _month(s, end=False):
    p = pd.Period(s, "M")
    return (p.end_time if end else p.start_time).normalize()


BUCKET_SKIP = ("flags", "bands")  # distressed / insufficient-data loans are not sized, so flags and gap bands do not apply


def bucket_filters(f):
    """The Screen filters that apply to the distressed and insufficient-data tabs."""
    return {k: v for k, v in f.items() if k not in BUCKET_SKIP}


def apply_filters(df, f):
    """Return the rows of `df` (a results frame) that pass every non-empty filter in `f`."""
    f = {k: v for k, v in (f or {}).items() if v not in (None, "", [])}
    m = pd.Series(True, index=df.index)
    if "test_from" in f:
        m &= df.test_date >= _month(f["test_from"])
    if "test_to" in f:
        m &= df.test_date <= _month(f["test_to"], end=True)
    if "states" in f:
        m &= df.state.isin([s.upper() for s in f["states"]])
    if "cbsa" in f:
        m &= df.cbsa_title.fillna("").str.contains(f["cbsa"], case=False, regex=False)
    if f.get("market") and f["market"] != "All markets":
        m &= df.cbsa_title == f["market"]
    if "ptypes" in f:
        m &= df.ptype.isin(f["ptypes"])
    year = df.orig_date.dt.year
    if "vintage_from" in f:
        m &= year >= int(f["vintage_from"])
    if "vintage_to" in f:
        m &= year <= int(f["vintage_to"])
    if "coupon_min" in f:
        m &= df.rate * 100 >= float(f["coupon_min"])
    if "coupon_max" in f:
        m &= df.rate * 100 <= float(f["coupon_max"])
    if "size_min_m" in f:
        m &= df.whole_bal >= float(f["size_min_m"]) * 1e6
    if "size_max_m" in f:
        m &= df.whole_bal <= float(f["size_max_m"]) * 1e6
    if "deal" in f:
        m &= df.deals.fillna("").str.contains(f["deal"], case=False, regex=False)
    if "flags" in f:
        names = {v: k for k, v in FILTER_FLAGS.items()}
        for fl in f["flags"]:
            if fl in names:
                m &= df[names[fl]].fillna(False).astype(bool)
    if "bands" in f:
        m &= df.band.isin(f["bands"])
    if "min_gap_pct" in f:
        m &= df.gap_pct * 100 >= float(f["min_gap_pct"])
    return df[m]


PLAIN = {"test_from": "Test date from {}", "test_to": "Test date through {}", "states": "State: {}", "cbsa": "Metro contains: {}",
         "ptypes": "Property type: {}", "vintage_from": "Originated in {} or later", "vintage_to": "Originated in {} or earlier",
         "coupon_min": "Coupon at least {}%", "coupon_max": "Coupon at most {}%", "size_min_m": "Balance at least ${}M",
         "size_max_m": "Balance at most ${}M", "deal": "Deal name contains: {}", "flags": "Must carry: {}", "bands": "Gap band: {}",
         "min_gap_pct": "Refi gap at least {}% of the balloon", "market": "Market: {}"}


def _plain(k, v):
    if k == "ptypes":
        v = [PTYPES.get(c, c) for c in v]
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return PLAIN[k].format(", ".join(map(str, v)) if isinstance(v, list) else v)


def describe(f):
    """Plain-English list of the filters applied (fix 24a): 'Refi gap at least 90% of the balloon', 'Metro contains: Detroit'."""
    f = {k: v for k, v in (f or {}).items() if v not in (None, "", [])}
    return [_plain(k, v) for k, v in f.items() if k in PLAIN]
