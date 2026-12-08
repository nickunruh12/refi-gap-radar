"""Shared app helpers: data loading (cached), page header with the data as-of date, footer disclaimer, formatting."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rgr import flags, growth, refi, terms
from rgr.export import DISCLAIMER
from rgr.flags import FLAG_NAMES

ASOF = "2026-12-01"
ASOF_NOTE = ("Data as of 2026-12-01: latest Schedule AL (EX-102) filing per CMBS trust on SEC EDGAR (2026 Q3-Q4 index); "
             "Treasury curve FRED 2026-12-01; SOFR forward curve A.CRE 2026-12-02.")


MEDIAN_TOGGLE = "Typical lender (median hurdles)"
MEDIAN_HELP = ("Default sizes each loan at the lender's limit: 10th-percentile DSCR and debt yield, 90th-percentile LTV of "
               "loans originated in the last 12 months. On: medians of the same loans (what a typical recent loan got).")


@st.cache_data(show_spinner=False)
def results(label="latest", hurdle_basis="limit", noi_basis="flat"):
    r = pd.read_parquet(ROOT / f"data/processed/results_{label}.parquet")
    if hurdle_basis != "limit" or noi_basis != "flat":  # re-run the refi test and flags (vectorized, well under a second)
        r = r.drop(columns=[c for c in r if c.endswith("_proj") and c != "growth_proj"])  # stored projected columns are limit-hurdle only
        scope = r.bucket.isin(["ranked", "distressed"])
        loans = r[scope].reset_index(drop=True)
        res = refi.run(loans, calibration(label), ASOF, hurdle_basis=hurdle_basis, overrides=refi.basis_overrides(loans, noi_basis))
        fl = flags.compute(loans, res)
        new = pd.concat([res.drop(columns="loan_id"), fl.drop(columns="loan_id")], axis=1)
        new.index = r.index[scope]
        r.loc[scope, new.columns] = new
    for k in [*FLAG_NAMES, *flags.CONTEXT_NAMES]:  # insufficient-data rows have no flags: store False, not missing
        r[k] = r[k].fillna(False).astype(bool)
    return r


def hurdle_basis(where=st.sidebar, key="median_hurdles"):
    """The 'Typical lender (median hurdles)' toggle, shared by Screen and Loan detail (keyed per loan there)."""
    on = where.toggle(MEDIAN_TOGGLE, key=key, help=MEDIAN_HELP)
    return "median" if on else "limit"


def noi_basis(where=st.sidebar, caption=True):
    """'NOI basis' toggle shared by Home, Screen and Market view. Kept in a plain session key so it survives visiting a
    page without the widget (Streamlit drops widget state there). Shows the active basis as a caption."""
    keys = list(refi.NOI_BASES)
    st.session_state["noi_basis_w"] = refi.NOI_BASES[current_basis()]  # the plain key is the truth; widget state can be dropped on a page change

    def changed():
        st.session_state["noi_basis"] = keys[list(refi.NOI_BASES.values()).index(st.session_state["noi_basis_w"])]
    pick = where.radio("NOI basis", list(refi.NOI_BASES.values()), key="noi_basis_w", on_change=changed,
                       help="Projected (default): today's NOI grown to the test date at the historical same-store NOI growth "
                            "for the loan's type and metro (history, not a forecast). Flat (stress): today's NOI held to the test date.")
    basis = keys[list(refi.NOI_BASES.values()).index(pick)]
    st.session_state["noi_basis"] = basis
    if caption:
        st.caption(basis_caption(basis))
    return basis


def current_basis():
    """NOI basis chosen on Home, Screen or Market view; Projected until the user picks Flat."""
    return st.session_state.get("noi_basis", "projected")


def basis_caption(basis):
    return f"NOI basis: {refi.NOI_BASES[basis]}, {refi.NOI_BASIS_NOTES[basis]}."


@st.cache_data(show_spinner=False)
def calibration(label="latest"):
    return pd.read_parquet(ROOT / f"data/processed/calibration_{label}.parquet")


@st.cache_data(show_spinner=False)
def growth_inputs(label="latest"):
    """Stored growth table and the winsorizing bounds of the Projected basis, for loans not in the data (private path)."""
    r = results(label)
    return pd.read_parquet(ROOT / f"data/processed/growth_{label}.parquet"), growth.winsor_bounds(r[r.bucket == "ranked"])


ALL_MARKETS = "All markets"
MARKET_MIN = 50
MARKET_HELP = (f"Metros (CBSAs) with {MARKET_MIN}+ ranked loans. Loans without a metro (no zip, or a multi-property portfolio) "
               "are only in All markets; the Screen's 'Metro contains' box reaches smaller metros.")


@st.cache_data(show_spinner=False)
def markets():
    """'All markets' plus metros with 50+ ranked loans, largest first (fix 19)."""
    k = results()
    c = k[k.bucket == "ranked"].cbsa_title.value_counts()
    return [ALL_MARKETS, *c[c >= MARKET_MIN].index]


@st.cache_data(show_spinner=False)
def recent_originations(label="latest"):
    """Loans originated in the 12 months before the data date, with DSCR / DY / LTV / cap at securitization (sizing mode)."""
    from rgr import private
    return private.recent_originations(pd.read_parquet(ROOT / f"data/processed/loans_{label}.parquet"), ASOF)


@st.cache_data(show_spinner=False)
def zip_map():
    return pd.read_parquet(ROOT / "data/processed/zip_cbsa.parquet")


@st.cache_data(show_spinner=False)
def backtest():
    return pd.read_parquet(ROOT / "data/backtest/backtest_loans.parquet")


RED, GREEN, INK, MUTED, RULE = "#B23A3A", "#2E7D4F", "#0F1F33", "#5A6B80", "#D9DEE5"

CSS = f"""<style>
.rgr-cards {{display:grid; grid-template-columns:repeat(auto-fit, minmax(148px, 1fr)); border:1px solid {RULE}; border-radius:8px; padding:4px 0; row-gap:4px}}
.rgr-card {{background:#FFFFFF; padding:16px; display:flex; flex-direction:column; gap:4px; min-width:0}}
.rgr-card-label {{font-size:0.875rem; color:{MUTED}; line-height:1.3}}
.rgr-card-value {{font-size:clamp(1.375rem, 1.9vw, 1.875rem); font-weight:600; line-height:1.15; color:{INK}; white-space:nowrap; font-variant-numeric:tabular-nums}}
.rgr-card-value.rgr-red {{color:{RED}}}
.rgr-card-value.rgr-green {{color:{GREEN}}}
.rgr-card-note {{font-size:0.8125rem; color:{MUTED}; line-height:1.35; font-variant-numeric:tabular-nums}}
.stApp {{font-variant-numeric:tabular-nums}}
[data-testid="stMainBlockContainer"] {{padding-top:3rem}}
[data-testid="stSidebar"][data-collapsed="false"] {{width:240px !important; min-width:240px !important}}
[data-testid="stSidebarHeader"]::before {{content:"Refi Gap Radar"; font-size:1rem; font-weight:600; color:{INK}; margin-right:auto; padding-left:8px}}
[data-testid="stElementContainer"]:has([data-testid="stCaptionContainer"]) + [data-testid="stElementContainer"]:has([data-testid="stCaptionContainer"]) {{margin-top:-0.5rem}}
.st-key-rgr_asof [data-testid="stCaptionContainer"] {{font-family:"Source Code Pro", monospace; font-size:0.75rem; line-height:1.5}}
[class*="st-key-start_"] {{min-height:112px}}
</style>"""

CHART_FONT = {"family": "Source Sans, sans-serif", "size": 13, "color": INK}


def plot(fig, **layout):
    """One chart style on every page: app font, muted grid, tight margins, legend above the plot."""
    fig.update_layout(font=CHART_FONT, margin={"t": 40, "r": 8, "b": 8, "l": 8}, plot_bgcolor="#FFFFFF",
                      legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0})
    fig.update_layout(**layout)
    fig.update_xaxes(gridcolor="#EEF1F4", linecolor=RULE)
    fig.update_yaxes(gridcolor="#EEF1F4", zerolinecolor=RULE)
    st.plotly_chart(fig, width="stretch")


def header(title, subtitle=None, asof=True):
    """asof=False: the page shows the as-of date itself (Home, fix 33e); the footer always carries the full note."""
    st.set_page_config(page_title=f"Refi Gap Radar | {title}", layout="wide")
    st.html(CSS)
    st.title(title)
    if subtitle:
        st.markdown(subtitle)
    if asof:
        with st.container(key="rgr_asof"):  # same text, set small and fixed-width
            st.caption(ASOF_NOTE)


def footer():
    st.divider()
    st.caption(f"{DISCLAIMER} {ASOF_NOTE}")


def m(x, d=1):
    return terms.money(x, d)


def p(x, d=1):
    return "not found" if pd.isna(x) else terms.pct(x, d)


def gm(gap):
    """Refi gap in $M: $0 plus the surplus when negative (fix 13)."""
    return "not found" if pd.isna(gap) else terms.gap_text(gap, m)


def gp(gap_pct):
    """Refi gap % of balloon: 0% plus the surplus share when negative."""
    return "not found" if pd.isna(gap_pct) else p(gap_pct) if gap_pct > 0 else f"0% (surplus {p(-gap_pct)})"


TABLE_COLS = {"name": "Property", "city": "City", "state": "State", "ptype": "Type", "test_date": "Test date",
              "whole_bal": "Balance ($M)", "balloon": "Balloon ($M)", "max_loan": "Max new loan ($M)", "gap": "Refi gap ($M)",
              "surplus": "Surplus ($M)", "gap_pct": "Refi gap % of balloon", "binding": "Binding test", "band": "Band", "flags": "Flags", "deals": "Deal(s)",
              "loan_id": "Loan ID"}


def table(df):
    """Screen table: money in $M, gap % in percent, readable headers."""
    t = df.assign(surplus=(-df.gap).clip(lower=0), gap=df.gap.clip(lower=0), gap_pct=df.gap_pct.clip(lower=0))
    t = labels(t[[c for c in TABLE_COLS if c in t] + (["nprops"] if "nprops" in t else [])])
    for c in ["whole_bal", "balloon", "max_loan", "gap", "surplus"]:
        if c in t:
            t[c] = (t[c] / 1e6).round(1)
    if "gap_pct" in t:
        t["gap_pct"] = (t.gap_pct * 100).round(1)
    if "test_date" in t:
        t["test_date"] = t.test_date.dt.strftime("%Y-%m-%d")
    return t.rename(columns=TABLE_COLS)


BUCKET_COLS = {"name": "Property", "city": "City", "state": "State", "ptype": "Type", "test_date": "Test date",
               "whole_bal": "Balance ($M)", "deals": "Deal(s)", "bucket_reason": "Reason"}


def bucket_table(df):
    """Distressed / insufficient-data tabs: same headers and $M money as the ranked table, plus the reason."""
    t = labels(df[list(BUCKET_COLS) + ["nprops"]])
    t["whole_bal"] = (t.whole_bal / 1e6).round(1)
    return t.rename(columns=BUCKET_COLS)


def labels(t):
    """Display labels for a loan table (fixes 40l, 40q, 40r): property type spelled out, 'Name not reported' for a blank
    name, '(portfolio, N properties)' after a multi-property loan's name. Drops the helper nprops column."""
    t = t.copy()
    t["ptype"] = t.ptype.map(terms.type_name)
    t["name"] = [terms.display_name(n, k) for n, k in zip(t.name, t.get("nprops", pd.Series(1, index=t.index)))]
    return t.drop(columns="nprops", errors="ignore")


pd.set_option("styler.render.max_elements", 5_000_000)


def blank(df):
    """Missing values show as blank cells instead of 'None'. Dates as YYYY-MM-DD; whole-number columns without decimals."""
    df = df.copy()
    fmt = {}
    for c in df.columns:
        col = df[c]
        if pd.api.types.is_datetime64_any_dtype(col):
            df[c] = col.dt.strftime("%Y-%m-%d").fillna("")
        elif "($M)" in str(c):  # fix 40o: money in $M always to 1 decimal
            fmt[c] = "{:,.1f}"
        elif pd.api.types.is_integer_dtype(col):  # fix 40p: counts with thousands separators
            fmt[c] = "{:,}"
        elif pd.api.types.is_float_dtype(col):
            whole = (col.dropna() % 1 == 0).all()
            fmt[c] = "{:,.0f}" if whole else "{:,.2f}"
        elif pd.api.types.is_object_dtype(col) or pd.api.types.is_string_dtype(col):  # pandas 3 text columns are 'str', not object
            df[c] = col.astype(object).where(col.notna(), "")
    return df.style.format(fmt, na_rep="")


def dataframe(df, **kw):
    return st.dataframe(blank(df), **kw)


__all__ = ["ASOF", "FLAG_NAMES", "ROOT", "backtest", "blank", "bucket_table", "calibration", "current_basis", "dataframe", "footer", "header", "hurdle_basis", "m", "noi_basis", "p", "results", "table", "zip_map"]


# ---------- overrides shared by Loan detail and Private loan (fix 32b: one copy of the controls) ----------
OVR_LABELS = {"dscr_min": "Min DSCR", "dy_min": "Min debt yield", "ltv_max": "Max LTV", "cap": "Cap rate", "spread": "Spread",
              "cost_pct": "Closing costs", "rate_shift": "Rate shock", "all_in": "All-in rate", "io_months": "Interest-only months",
              "reserves": "Reserves"}


def ovr(K, where, kind, label, default, name, **kw):
    """Override box. Until the user edits it, it shows (and returns) the current default, so a default that moves with
    the typical-lender toggle or the structure is never fed back in as an override."""
    key, touched = K(name), K(f"{name}_touched")
    if not st.session_state.get(touched):
        st.session_state[key] = default
    return getattr(where, kind)(label, key=key, on_change=st.session_state.__setitem__, args=(touched, True), **kw)


IO_CHOICE = "full interest-only"


def _sync_amort(K, amort_default):
    """Fix 33a: an "(IO)" structure is interest-only, so picking one sets Amortization to interest-only; leaving it for
    an amortizing structure puts Amortization back to the default."""
    ss = st.session_state
    if "(IO)" in ss[K("structure")]:
        ss[K("amort")] = IO_CHOICE
    elif ss.get(K("amort")) == IO_CHOICE:
        ss[K("amort")] = amort_default


def structure_controls(K, cols, structs, amorts, amort_default, help_text="Like-for-like = same rate type, nearest standard term, same amortization"):
    """New-loan structure and amortization selectors, kept consistent with each other."""
    structure = cols[0].selectbox("New-loan structure", structs, key=K("structure"), help=help_text,
                                  on_change=_sync_amort, args=(K, amort_default))
    amort = cols[1].selectbox("Amortization", amorts, key=K("amort"))
    return structure, amort


def io_default(base):
    return float(min(base.s_io_months, base.s_term * 12))


def rate_hurdle_controls(K, base, reserves=None):
    """Min DSCR / debt yield / LTV, cap rate, spread, closing costs, rate shock, all-in rate, interest-only months and
    (Private loan) reserves. `base`: refi.run row on the selected structure with default hurdles. Returns
    (changed, defaults): only the values the user moved, in engine units (decimals; io_months in months; reserves $/yr)."""
    o1, o2, o3, o4 = st.columns(4)
    dscr = ovr(K, o1, "number_input", "Min DSCR (x)", float(base.dscr_min), "ovr_dscr", step=0.05, format="%.2f")
    dy = ovr(K, o2, "number_input", "Min debt yield (%)", float(base.dy_min * 100) if pd.notna(base.dy_min) else 0.0, "ovr_dy",
             step=0.25, help="0 = no debt-yield test")
    ltv = ovr(K, o3, "number_input", "Max LTV (%)", float(base.ltv_max * 100), "ovr_ltv", step=1.0)
    cap = ovr(K, o4, "number_input", "Cap rate (%)", float(base.cap * 100), "ovr_cap", step=0.25)
    o5, o6, o7, o8 = st.columns(4)
    spread = ovr(K, o5, "number_input", "Spread (%)", float(base.spread * 100), "ovr_spread", step=0.05, format="%.2f")
    cost = ovr(K, o6, "number_input", "Closing costs (% of new loan)", 1.5, "ovr_cost", step=0.25)
    shift = ovr(K, o7, "number_input", "Rate shock (bp)", 0, "ovr_shift", step=25,
                help="Adds basis points to the new loan's all-in rate (forward index + spread). Example: 100 = rates 1% above the forward curve at the refi date.")
    all_in = o8.number_input("All-in rate (%)", value=None, min_value=0.0, step=0.25, format="%.2f", key=K("ovr_all_in"),
                             help="Blank = forward index + spread. When filled it replaces both for the new loan; Rate shock still moves the +/-100 bp scenarios.")
    o9, o10, _, _ = st.columns(4)
    io = ovr(K, o9, "number_input", "Interest-only months (new loan)", io_default(base), "ovr_io", step=12.0, min_value=0.0, format="%.0f",
             help="0 = amortizing from day one; at or above the term = full interest-only. Partial IO is sized on the amortizing payment, as lenders do.")
    res = (ovr(K, o10, "number_input", "Reserves ($/yr)", float(reserves), "ovr_reserves", step=500.0, min_value=0.0, format="%.0f",
               help="NOI less reserves = NCF, the DSCR test's cash flow.") if reserves is not None else None)
    vals = {"dscr_min": dscr, "dy_min": dy / 100 if dy > 0 else float("nan"), "ltv_max": ltv / 100, "cap": cap / 100,
            "spread": spread / 100, "cost_pct": cost / 100, "rate_shift": shift / 10_000, "io_months": io}
    defaults = {"dscr_min": base.dscr_min, "dy_min": base.dy_min, "ltv_max": base.ltv_max, "cap": base.cap,
                "spread": base.spread, "cost_pct": 0.015, "rate_shift": 0.0, "io_months": io_default(base)}
    if reserves is not None:
        vals["reserves"], defaults["reserves"] = res, float(reserves)
    changed = {k: v for k, v in vals.items() if not same(v, defaults[k])}
    if all_in is not None:
        changed["all_in"], defaults["all_in"] = all_in / 100, float(base.all_in)
    return changed, defaults


def same(a, b):
    return (pd.isna(a) and pd.isna(b)) or (pd.notna(a) and pd.notna(b) and abs(a - b) < 1e-6)


def reset_keys(suffix):
    """Reset to defaults: drop every widget value whose key ends with `suffix`."""
    for key in [k for k in st.session_state if str(k).endswith(suffix)]:
        del st.session_state[key]


def show(k, v):
    """One override value in plain units."""
    if k in ("dscr_min", "hidden_stress_dscr", "noi_risk_dscr"):
        return f"{v:.2f}x"
    if k == "dy_min":
        return "none" if pd.isna(v) else f"{v * 100:.1f}%"
    if k in ("ltv_max", "stale_ltv", "stale_value_drop"):
        return f"{v * 100:.0f}%"
    if k in ("cap", "spread", "cost_pct", "all_in"):
        return f"{v * 100:.2f}%"
    if k == "io_months":
        return terms.months(v)
    if k in ("today_noi", "reserves"):
        return m(v)
    if k == "noi_growth":
        return f"{v * 100:.2f}%/yr"
    return f"{pd.Timestamp(v):%Y-%m-%d}"


SCENARIO_ROWS = ["New-loan structure", "Hurdle basis", "Min DSCR", "Min debt yield", "Max LTV", "Cap rate", "Spread", "All-in rate",
                 "Closing costs", "Rate shock", "NOI growth to test date", "Today's NOI", "Test date",
                 "NOI at test date", "Max new loan", "Refi gap", "Refi gap % of balloon", "Binding test", "Break-even all-in rate"]


def scenario_col(v, hb, cost_pct, shock_bp, g, noi, date):
    """One column of the Default vs User Override table, in SCENARIO_ROWS order, from a refi.run result row."""
    from rgr import export
    return [f"{v.s_term:.0f}-year {v.s_rate_type}, {refi.amort_text(v)}", hb, f"{v.dscr_min:.2f}x",
            "none" if pd.isna(v.dy_min) else p(v.dy_min, 2), p(v.ltv_max, 1), p(v.cap, 2), p(v.spread, 2),
            p(v.all_in, 2), p(cost_pct, 2), f"{shock_bp:+.0f} bp", f"{g * 100:.2f}%/yr", m(noi), f"{pd.Timestamp(date):%Y-%m-%d}",
            m(v.noi_at_test), export.max_loan_text(v.max_loan), gm(v.gap), gp(v.gap_pct), v.binding, refi.break_even_text(v)]


def compare_table(comp, user_col, last_assumption_row="NOI at test date"):
    """Default vs User Override table: overridden assumption rows highlighted in the user column."""
    rows = comp[""].tolist()
    stop = rows.index(last_assumption_row) if last_assumption_row in rows else len(rows)
    hl = (comp.iloc[:, 1] != comp[user_col]) & (pd.Series(range(len(comp)), index=comp.index) < stop)
    st.table(comp.style.apply(lambda c: ["font-weight:700;background-color:#FFF1C2" if c.name == user_col and h else "" for h in hl], axis=0),
             hide_index=True)
