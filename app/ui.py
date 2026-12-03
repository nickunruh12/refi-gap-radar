"""Shared app helpers: data loading (cached), page header with the data as-of date, footer disclaimer, formatting."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rgr.export import DISCLAIMER  # noqa: E402
from rgr.flags import FLAG_NAMES  # noqa: E402

ASOF = "2026-12-01"
ASOF_NOTE = ("Data as of 2026-12-01: latest Schedule AL (EX-102) filing per CMBS trust on SEC EDGAR (2026 Q3-Q4 index); "
             "Treasury curve FRED 2026-12-01; SOFR forward curve A.CRE 2026-12-02.")


@st.cache_data(show_spinner=False)
def results(label="latest"):
    r = pd.read_parquet(ROOT / f"data/processed/results_{label}.parquet")
    for k in FLAG_NAMES:  # insufficient-data rows have no flags: store False, not missing
        r[k] = r[k].fillna(False).astype(bool)
    return r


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


__all__ = ["ROOT", "ASOF", "FLAG_NAMES", "results", "calibration", "zip_map", "backtest", "header", "footer", "m", "p", "table"]
