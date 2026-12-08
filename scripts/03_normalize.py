"""Step 3: one clean row per loan, with test date, balloon, NOI for the test and scope bucket.

Usage: python scripts/03_normalize.py LABEL ASOF [BACKFILL_LABEL ...]
  e.g. python scripts/03_normalize.py latest 2026-12-01 2023
       python scripts/03_normalize.py 2023 2023-12-29
Reads data/interim/<LABEL>_loans.parquet; property types left blank are backfilled from the other labels' parses
(same filer CIK and asset number, else same property name and city).
Writes data/interim/<LABEL>_rows.parquet (every active row, before the pari passu collapse) and
data/processed/loans_<LABEL>.parquet (one row per loan).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rgr import growth
from rgr import normalize as nz

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"


SUM_COLS = ["sum_mostRecentNetOperatingIncomeAmount", "sum_mostRecentNetCashFlowAmount", "sum_mostRecentRevenueAmount",
            "sum_operatingExpensesAmount", "sum_valuationSecuritizationAmount", "sum_mostRecentValuationAmount",
            "sum_netOperatingIncomeSecuritizationAmount", "sum_netCashFlowFlowSecuritizationAmount", "sum_netRentableSquareFeetNumber",
            "sum_unitsBedsRoomsNumber", "sum_revenueSecuritizationAmount"]


def fold_subrows(L):
    """Some filers report each property of a portfolio loan as its own asset row (1-001, 3.01) with no balance, and leave
    the parent row's property fields blank. Fill the parent's blank fields from its sub-rows: property type of the
    highest-value sub-row, money fields summed. Sub-rows have no balance, so they drop out of the universe later."""
    L = L.copy()
    is_sub = L.assetNumber.str.match(r"^\d+[A-Z]?[-.]\d+$") & pd.to_numeric(L.reportPeriodEndActualBalanceAmount, errors="coerce").isna()
    sub = L[is_sub].assign(parent=L.assetNumber.str.replace(r"[-.]\d+$", "", regex=True))
    if sub.empty:
        return L
    sub["v"] = pd.to_numeric(sub.sum_valuationSecuritizationAmount, errors="coerce").fillna(0)
    typ = sub.dropna(subset=["p_propertyTypeCode"]).sort_values("v", ascending=False).drop_duplicates(["cik", "parent"]).set_index(["cik", "parent"]).p_propertyTypeCode
    sums = sub.groupby(["cik", "parent"])[SUM_COLS].sum(min_count=1)
    key = pd.MultiIndex.from_arrays([L.cik, L.assetNumber])
    t = pd.Series(key.map(typ), index=L.index)
    L["p_propertyTypeCode"] = L.p_propertyTypeCode.fillna(t)
    for c in SUM_COLS:
        s = pd.Series(key.map(sums[c]), index=L.index)
        x = pd.to_numeric(L[c], errors="coerce")
        L[c] = x.where((x.notna() & (x != 0)) | s.isna(), s)
    dates = sub.dropna(subset=["p_mostRecentFinancialsEndDate"]).drop_duplicates(["cik", "parent"]).set_index(["cik", "parent"])
    blank = L.p_mostRecentFinancialsEndDate.isna()
    for c in ["p_mostRecentFinancialsStartDate", "p_mostRecentFinancialsEndDate", "p_financialsSecuritizationDate", "p_valuationSecuritizationDate"]:
        L.loc[blank, c] = pd.Series(key.map(dates[c]), index=L.index)[blank]
    return L


def backfill_types(d, label, labels):
    d["ptype"] = d.ptype_raw
    d["ptype_source"] = d.ptype_raw.notna().map({True: "reported", False: ""})
    # 1. other properties of the same loan: type of the highest-value property that reports one
    P = pd.read_parquet(INTERIM / f"{label}_props.parquet", columns=["deal", "assetNumber", "propertyTypeCode", "valuationSecuritizationAmount"])
    P = P.dropna(subset=["propertyTypeCode"]).assign(v=lambda x: pd.to_numeric(x.valuationSecuritizationAmount, errors="coerce").fillna(0))
    P["propertyTypeCode"] = P.propertyTypeCode.replace({"98": "OT"})
    top = P.sort_values("v", ascending=False).drop_duplicates(["deal", "assetNumber"]).set_index(["deal", "assetNumber"]).propertyTypeCode
    hit = pd.Series(pd.MultiIndex.from_arrays([d.deal, d.asset]).map(top), index=d.index)
    fill = d.ptype.isna() & hit.notna()
    d.loc[fill, "ptype"] = hit[fill]; d.loc[fill, "ptype_source"] = "from the loan's other properties (highest securitization value)"
    # 2. another piece of the same pari passu loan
    grp = d.dropna(subset=["ptype"]).drop_duplicates("group").set_index("group").ptype
    hit = d.group.map(grp)
    fill = d.ptype.isna() & hit.notna()
    d.loc[fill, "ptype"] = hit[fill]; d.loc[fill, "ptype_source"] = "from another piece of the same pari passu loan"
    for other in labels:
        o = fold_subrows(pd.read_parquet(INTERIM / f"{other}_loans.parquet"))[["cik", "assetNumber", "p_propertyTypeCode", "p_propertyName", "p_propertyCity"]]
        o = o.dropna(subset=["p_propertyTypeCode"])
        o["p_propertyTypeCode"] = o.p_propertyTypeCode.replace({"98": "OT"})
        by_asset = o.drop_duplicates(["cik", "assetNumber"]).set_index(["cik", "assetNumber"]).p_propertyTypeCode
        by_name = (o.assign(k=o.p_propertyName.str.upper().str.strip() + "|" + o.p_propertyCity.str.upper().str.strip())
                   .dropna(subset=["k"]).drop_duplicates("k").set_index("k").p_propertyTypeCode)
        miss = d.ptype.isna()
        hit = pd.Series(pd.MultiIndex.from_arrays([d.cik, d.asset]).map(by_asset), index=d.index)
        fill = miss & hit.notna()
        d.loc[fill, "ptype"] = hit[fill]; d.loc[fill, "ptype_source"] = f"backfilled from {other} filing (same deal, asset)"
        miss = d.ptype.isna()
        key = d.name.str.upper().str.strip() + "|" + d.city.str.upper().str.strip()
        hit = key.map(by_name)
        fill = miss & hit.notna()
        d.loc[fill, "ptype"] = hit[fill]; d.loc[fill, "ptype_source"] = f"backfilled from {other} filing (same property name, city)"
    d["ptype_source"] = d.ptype_source.where(d.ptype.notna(), "missing")
    d["ptype"] = d.ptype.fillna("ZZ")
    return d


def prior_orig_dates(labels):
    """(cik, asset number) -> origination date reported in the other filings we hold (fix 38, step 2)."""
    frames = [pd.read_parquet(INTERIM / f"{o}_loans.parquet", columns=["cik", "assetNumber", "originationDate"])
              for o in labels if (INTERIM / f"{o}_loans.parquet").exists()]
    o = pd.concat(frames).assign(originationDate=lambda x: pd.to_datetime(x.originationDate, errors="coerce")).dropna()
    return o.drop_duplicates(["cik", "assetNumber"]).set_index(["cik", "assetNumber"]).originationDate


def main(label, asof, backfill_labels):
    L = fold_subrows(pd.read_parquet(INTERIM / f"{label}_loans.parquet"))
    d = nz.map_fields(L)
    d = d[(d.bal > 0) & d.mat.notna()].copy()
    d = nz.backfill_orig_date(d, prior_orig_dates([*backfill_labels, "first"]))
    d = nz.payment_terms(d)
    d = nz.annualize(d)
    d = nz.test_dates(d)
    d = nz.whole_loan_piece_view(d)
    d = nz.group_keys(d)
    d = nz.reconcile_groups(d)
    d = backfill_types(d, label, backfill_labels)
    d.to_parquet(INTERIM / f"{label}_rows.parquet")
    loans = nz.collapse(d)
    zc = pd.read_parquet(PROCESSED / "zip_cbsa.parquet")
    loans = loans.merge(zc[["zip", "cbsa", "cbsa_title"]], on="zip", how="left")
    loans = nz.balloon(loans)
    loans = nz.scope(loans, asof)
    tables = growth.growth_tables(loans[loans.bucket != "excluded"])  # co-ops, defeased collateral, full defeasance left out (Nick 2026-12-06)
    loans = growth.grow_to_snapshot(loans, asof, tables)
    loans["asof"] = pd.Timestamp(asof)
    loans["loan_id"] = loans.deal.str.replace(r"[^A-Za-z0-9]+", "-", regex=True).str.strip("-") + "-" + loans.asset
    loans.to_parquet(PROCESSED / f"loans_{label}.parquet", index=False)
    gt = pd.concat({k: v.reset_index() for k, v in tables.items() if k != "all loans"}, names=["level"]).reset_index(level=0)
    gt.to_parquet(PROCESSED / f"growth_{label}.parquet", index=False)
    print("active rows", len(d), "loans", len(loans), loans.bucket.value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
