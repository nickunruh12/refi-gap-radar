"""Shared app helpers: data loading (cached), page header with the data as-of date, footer disclaimer, formatting."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rgr import flags, refi
from rgr.export import DISCLAIMER
from rgr.flags import FLAG_NAMES

ASOF = "2026-12-01"
ASOF_NOTE = ("Data as of 2026-12-01: latest Schedule AL (EX-102) filing per CMBS trust on SEC EDGAR (2026 Q3-Q4 index); "
             "Treasury curve FRED 2026-12-01; SOFR forward curve A.CRE 2026-12-02.")


MEDIAN_TOGGLE = "Typical lender (median hurdles)"
MEDIAN_HELP = ("Default sizes each loan at the lender's limit: 10th-percentile DSCR and debt yield, 90th-percentile LTV of "
               "loans originated in the last 12 months. On: medians of the same loans (what a typical recent loan got).")


@st.cache_data(show_spinner=False)
def results(label="latest", hurdle_basis="limit"):
    r = pd.read_parquet(ROOT / f"data/processed/results_{label}.parquet")
    if hurdle_basis != "limit":  # re-run the refi test and flags with median hurdles (vectorized, well under a second)
        scope = r.bucket.isin(["ranked", "distressed"])
        loans = r[scope].reset_index(drop=True)
        res = refi.run(loans, calibration(label), ASOF, hurdle_basis=hurdle_basis)
        fl = flags.compute(loans, res)
        new = pd.concat([res.drop(columns="loan_id"), fl.drop(columns="loan_id")], axis=1)
        new.index = r.index[scope]
        r.loc[scope, new.columns] = new
    for k in [*FLAG_NAMES, *flags.CONTEXT_NAMES]:  # insufficient-data rows have no flags: store False, not missing
        r[k] = r[k].fillna(False).astype(bool)
    return r


def hurdle_basis(where=st.sidebar):
    """The 'Typical lender (median hurdles)' toggle, shared by Screen and Loan detail."""
    on = where.toggle(MEDIAN_TOGGLE, key="median_hurdles", help=MEDIAN_HELP)
    return "median" if on else "limit"


@st.cache_data(show_spinner=False)
def calibration(label="latest"):
    return pd.read_parquet(ROOT / f"data/processed/calibration_{label}.parquet")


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


TABLE_COLS = {"name": "Property", "city": "City", "state": "State", "ptype": "Type", "test_date": "Test date",
              "whole_bal": "Balance ($M)", "balloon": "Balloon ($M)", "max_loan": "Max new loan ($M)", "gap": "Gap ($M)",
              "gap_pct": "Gap % of balloon", "binding": "Binding test", "band": "Band", "flags": "Flags", "deals": "Deal(s)",
              "loan_id": "Loan ID"}


def table(df):
    """Screen table: money in $M, gap % in percent, readable headers."""
    t = df[[c for c in TABLE_COLS if c in df]].copy()
    for c in ["whole_bal", "balloon", "max_loan", "gap"]:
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
        elif col.dtype == object:
            df[c] = col.where(col.notna(), "")
    return df.style.format(fmt, na_rep="")


def dataframe(df, **kw):
    return st.dataframe(blank(df), **kw)


__all__ = ["ASOF", "FLAG_NAMES", "ROOT", "backtest", "blank", "bucket_table", "calibration", "dataframe", "footer", "header", "hurdle_basis", "m", "p", "results", "table", "zip_map"]
