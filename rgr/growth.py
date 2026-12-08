"""Same-store NOI growth measured inside the filings, and growing stale NOI to the snapshot date.

g = median annual growth of (recent NOI / securitization NOI) for loans that report both, at least 1 year apart,
by property type x CBSA (min 10 loans), else type x state, else type national, else all loans.
"""
import numpy as np
import pandas as pd

MIN_N = 10
STALE_MONTHS = 12


def cal_type(ptype):
    """Calibration bucket: industrial and warehouse merged; healthcare / other / missing use all-property values."""
    p = pd.Series(ptype).replace({"WH": "IN"})
    return p.where(p.isin(["MF", "RT", "OF", "LO", "MU", "IN", "SS", "MH"]), "ALL")


def loan_growth(d):
    years = (d.fin_end - d.fin_sec_date).dt.days / 365.25
    ok = (d.noi_sec > 0) & (d.noi_ann > 0) & (years >= 1)
    return (((d.noi_ann / d.noi_sec) ** (1 / years)) - 1).where(ok)


def growth_tables(d):
    g = loan_growth(d)
    x = pd.DataFrame({"ctype": cal_type(d.ptype).values, "cbsa": d.cbsa.values, "state": d.state.values, "g": g.values}).dropna(subset=["g"])
    out = {}
    for name, keys in [("type x CBSA", ["ctype", "cbsa"]), ("type x state", ["ctype", "state"]), ("type national", ["ctype"])]:
        t = x.groupby(keys).g.agg(["median", "size"])
        out[name] = t[t["size"] >= MIN_N]
    out["all loans"] = pd.DataFrame({"median": [x.g.median()], "size": [len(x)]})
    return out


def lookup_growth(d, tables):
    """Per-loan historical growth rate and the level it came from."""
    ct = cal_type(d.ptype).values
    g = pd.Series(np.nan, index=d.index); level = pd.Series("", index=d.index); n = pd.Series(np.nan, index=d.index)
    for name, keys in [("type x CBSA", ["cbsa"]), ("type x state", ["state"]), ("type national", [])]:
        t = tables[name]
        idx = pd.MultiIndex.from_arrays([ct] + [d[k].values for k in keys]) if keys else pd.Index(ct)
        med = pd.Series(t["median"].reindex(idx).values, index=d.index)
        size = pd.Series(t["size"].reindex(idx).values, index=d.index)
        fill = g.isna() & med.notna()
        g[fill] = med[fill]; n[fill] = size[fill]; level[fill] = name
    rest = g.isna()
    g[rest] = tables["all loans"]["median"].iloc[0]; n[rest] = tables["all loans"]["size"].iloc[0]; level[rest] = "all loans"
    return g, level, n


def grow_to_snapshot(d, asof, tables):
    """NOI / NCF used for the refi test. Recent financials within 12 months are used as reported (annualized);
    older or missing ones are grown from the last available figure to the snapshot date and labeled estimated."""
    asof = pd.Timestamp(asof)
    g, level, n = lookup_growth(d, tables)
    d["hist_growth"] = g; d["hist_growth_level"] = level; d["hist_growth_n"] = n
    has_recent = d.noi_ann.notna()
    last_noi = d.noi_ann.where(has_recent, d.noi_sec)
    last_date = d.fin_end.where(has_recent, d.fin_sec_date.fillna(d.val_sec_date).fillna(d.orig_date))
    stale = last_noi.notna() & (last_date.isna() | (last_date < asof - pd.DateOffset(months=STALE_MONTHS)))
    years = ((asof - last_date).dt.days / 365.25).clip(lower=0).fillna(0)
    grown = last_noi * (1 + g) ** years
    d["noi_test"] = np.where(stale, grown, last_noi)
    # NCF: loan's own NCF / NOI ratio (recent, else securitization), else the type median
    own = (d.ncf_ann / d.noi_ann).where((d.ncf_ann > 0) & (d.noi_ann > 0))
    own = own.fillna((d.ncf_sec / d.noi_sec).where((d.ncf_sec > 0) & (d.noi_sec > 0)))
    own = own.where(own.between(0.5, 1.05))
    type_med = own.groupby(cal_type(d.ptype).values).transform("median")
    ratio = own.fillna(type_med).fillna(own.median())
    d["ncf_ratio"] = ratio
    d["ncf_ratio_source"] = np.where(own.notna(), "loan's own NCF / NOI", "property-type median NCF / NOI (estimated)")
    reported_ncf = d.ncf_ann.where(has_recent & ~stale & (d.ncf_ann > 0))
    d["ncf_test"] = reported_ncf.fillna(d.noi_test * ratio)
    d["noi_stale"] = stale
    d["noi_last_date"] = last_date
    when = last_date.dt.strftime("%Y-%m-%d").fillna("unknown date")
    basis = pd.Series(np.where(has_recent, "", " (securitization figures)"), index=d.index)
    # fix 40d: no recent financials and not stale = the NOI at securitization, not a recent report; say which date it carries
    what = np.select([d.fin_sec_date.notna(), d.val_sec_date.notna()], ["financials as of ", "no financials date; appraisal dated "],
                     "no financials date; loan originated ")
    d["noi_source"] = np.where(last_noi.isna(), "not found",
                               np.where(stale, "estimated, grown from " + when + basis,
                                        np.where(has_recent, "reported, period ending " + when, "NOI at securitization (" + what + when + ")")))
    return d


WINSOR = (0.05, 0.95)


def winsor_bounds(ranked):
    """Projected-basis clip bounds: 5th / 95th percentile of the applied historical rate (hist_growth) across one
    snapshot's ranked loans, within calibration type. Clipping the applied rate, not the loan-level observations: the
    rate is a cell median, which winsorizing its inputs would barely move."""
    x = pd.DataFrame({"ctype": cal_type(ranked.ptype).values, "g": ranked.hist_growth.values})
    return x.groupby("ctype").g.quantile(list(WINSOR)).unstack().set_axis(["lo", "hi"], axis=1)


def projected_growth(d, bounds):
    """Annual NOI growth from the snapshot to the test date on the Projected basis: hist_growth clipped to its type's bounds."""
    ct = cal_type(d.ptype)
    return d.hist_growth.clip(bounds.lo.reindex(ct).to_numpy(), bounds.hi.reindex(ct).to_numpy())


def private_growth(d, growth_table, bounds):
    """One private loan: historical rate from the stored growth table (growth_<label>.parquet), clipped like the public
    loans. Returns (rate, level, n); (0.0, 'not found', 0) if no level has at least MIN_N loans."""
    tables = {lvl: t.set_index([c for c in ("ctype", "cbsa", "state") if c in keys])[["median", "size"]]
              for lvl, keys in [("type x CBSA", ("ctype", "cbsa")), ("type x state", ("ctype", "state")), ("type national", ("ctype",))]
              for t in [growth_table[growth_table.level == lvl]]}
    tables["all loans"] = pd.DataFrame({"median": [np.nan], "size": [0]})
    g, level, n = lookup_growth(d.reset_index(drop=True), tables)
    if pd.isna(g.iloc[0]):
        return 0.0, "not found", 0
    clipped = projected_growth(d.reset_index(drop=True).assign(hist_growth=g), bounds).iloc[0]
    return float(clipped), level.iloc[0], int(n.iloc[0])
