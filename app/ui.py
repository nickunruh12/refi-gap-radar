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


def noi_basis(where=st.sidebar):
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


def header(title, subtitle=None):
    st.set_page_config(page_title=f"Refi Gap Radar | {title}", layout="wide")
    st.title(title)
    if subtitle:
        st.markdown(subtitle)
    st.caption(ASOF_NOTE)


def footer():
    st.divider()
    st.caption(f"{DISCLAIMER} {ASOF_NOTE}")


def m(x, d=1):
    return "not found" if pd.isna(x) else f"${x / 1e6:,.{d}f}M"


def p(x, d=1):
    return "not found" if pd.isna(x) else f"{x * 100:.{d}f}%"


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
    t = t[[c for c in TABLE_COLS if c in t]].copy()
    for c in ["whole_bal", "balloon", "max_loan", "gap", "surplus"]:
        if c in t:
            t[c] = (t[c] / 1e6).round(2)
    if "gap_pct" in t:
        t["gap_pct"] = (t.gap_pct * 100).round(1)
    if "test_date" in t:
        t["test_date"] = t.test_date.dt.strftime("%Y-%m-%d")
    return t.rename(columns=TABLE_COLS)


BUCKET_COLS = {"name": "Property", "city": "City", "state": "State", "ptype": "Type", "test_date": "Test date",
               "whole_bal": "Balance ($M)", "deals": "Deal(s)", "bucket_reason": "Reason"}


def bucket_table(df):
    """Distressed / insufficient-data tabs: same headers and $M money as the ranked table, plus the reason."""
    t = df[list(BUCKET_COLS)].copy()
    t["whole_bal"] = (t.whole_bal / 1e6).round(2)
    return t.rename(columns=BUCKET_COLS)


pd.set_option("styler.render.max_elements", 5_000_000)


def blank(df):
    """Missing values show as blank cells instead of 'None'. Dates as YYYY-MM-DD; whole-number columns without decimals."""
    df = df.copy()
    fmt = {}
    for c in df.columns:
        col = df[c]
        if pd.api.types.is_datetime64_any_dtype(col):
            df[c] = col.dt.strftime("%Y-%m-%d").fillna("")
        elif pd.api.types.is_float_dtype(col):
            whole = (col.dropna() % 1 == 0).all()
            fmt[c] = "{:,.0f}" if whole else "{:,.2f}"
        elif pd.api.types.is_object_dtype(col) or pd.api.types.is_string_dtype(col):  # pandas 3 text columns are 'str', not object
            df[c] = col.astype(object).where(col.notna(), "")
    return df.style.format(fmt, na_rep="")


def dataframe(df, **kw):
    return st.dataframe(blank(df), **kw)


__all__ = ["ASOF", "FLAG_NAMES", "ROOT", "backtest", "blank", "bucket_table", "calibration", "current_basis", "dataframe", "footer", "header", "hurdle_basis", "m", "noi_basis", "p", "results", "table", "zip_map"]
