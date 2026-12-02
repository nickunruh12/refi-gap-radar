"""Step 2: parse EX-102 XML files into a loan table and a property table.

Usage: python scripts/02_parse_ex102.py LABEL   (reads data/raw/manifest_<LABEL>.json)
Writes data/interim/<LABEL>_loans.parquet and data/interim/<LABEL>_props.parquet.
Every field is kept as text (zip codes and asset numbers keep their leading zeros); dates become ISO text.
Numbers are converted in step 3. Loan rows also carry the first property's descriptive fields (p_*) and
sums of the money fields across all of the loan's properties (sum_*).
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATE = re.compile(r"^(\d\d)-(\d\d)-(\d{4})$")
FIRST_PROPERTY_FIELDS = [
    "propertyName", "propertyAddress", "propertyCity", "propertyState", "propertyZip", "propertyCounty", "propertyTypeCode",
    "yearBuiltNumber", "largestTenant", "leaseExpirationLargestTenantDate", "squareFeetLargestTenantNumber",
    "secondLargestTenant", "leaseExpirationSecondLargestTenantDate", "squareFeetSecondLargestTenantNumber",
    "thirdLargestTenant", "leaseExpirationThirdLargestTenantDate", "squareFeetThirdLargestTenantNumber",
    "mostRecentFinancialsStartDate", "mostRecentFinancialsEndDate", "mostRecentValuationDate", "valuationSecuritizationDate",
    "DefeasedStatusCode", "propertyStatusCode", "netOperatingIncomeNetCashFlowSecuritizationCode",
    "mostRecentDebtServiceCoverageNetOperatingIncomePercentage", "mostRecentDebtServiceCoverageNetCashFlowpercentage",
    "debtServiceCoverageNetOperatingIncomeSecuritizationPercentage", "debtServiceCoverageNetCashFlowSecuritizationPercentage",
    "mostRecentDebtServiceAmount", "mostRecentPhysicalOccupancyPercentage", "physicalOccupancySecuritizationPercentage",
    "netOperatingIncomeNetCashFlowCode", "financialsSecuritizationDate",
]
SUM_FIELDS = [
    "mostRecentNetOperatingIncomeAmount", "mostRecentNetCashFlowAmount", "mostRecentRevenueAmount", "operatingExpensesAmount",
    "valuationSecuritizationAmount", "mostRecentValuationAmount", "netOperatingIncomeSecuritizationAmount",
    "netCashFlowFlowSecuritizationAmount", "netRentableSquareFeetNumber", "unitsBedsRoomsNumber", "mostRecentDebtServiceAmount",
    "revenueSecuritizationAmount", "operatingExpensesSecuritizationAmount",
]


def local(tag):
    return tag.split("}")[-1]


def text(node):
    s = (node.text or "").strip()
    m = DATE.match(s)
    return f"{m[3]}-{m[1]}-{m[2]}" if m else (s or None)


def to_float(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def parse_file(path, deal):
    loans, props = [], []
    for asset in ET.parse(path).getroot():
        row = {"deal": deal["name"], "cik": deal["cik"], "filing_date": deal["date"], "accession": deal["acc"]}
        plist = []
        for c in asset:
            if local(c.tag) == "property":
                plist.append({local(x.tag): text(x) for x in c})
            else:
                row[local(c.tag)] = text(c)
        row["n_props_listed"] = len(plist)
        for i, p in enumerate(plist):
            props.append({**p, "deal": deal["name"], "cik": deal["cik"], "assetNumber": row.get("assetNumber"), "prop_idx": i})
        if plist:
            for k in FIRST_PROPERTY_FIELDS:
                row["p_" + k] = plist[0].get(k)
            for k in SUM_FIELDS:
                vals = [v for v in (to_float(p.get(k)) for p in plist) if v is not None]
                row["sum_" + k] = sum(vals) if vals else None
                row["n_" + k] = len(vals)
        loans.append(row)
    return loans, props


def main(label):
    manifest = json.loads((ROOT / "data" / "raw" / f"manifest_{label}.json").read_text())
    loans, props = [], []
    for d in manifest:
        l, p = parse_file(ROOT / d["file"], d)
        loans += l; props += p
    L = pd.DataFrame(loans)
    P = pd.DataFrame(props)
    out = ROOT / "data" / "interim"
    for c in P.columns:
        if c != "prop_idx":
            P[c] = P[c].astype("string")
    L.to_parquet(out / f"{label}_loans.parquet")
    P.to_parquet(out / f"{label}_props.parquet")
    print("deals", len(manifest), "loan rows", len(L), "property rows", len(P))


if __name__ == "__main__":
    main(sys.argv[1])
