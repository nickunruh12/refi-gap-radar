"""Step 7: settle the backtest loans whose test date passed but which left the filings with no payoff code.

For each loan, list its deal's ABS-EE filings after Dec 2023 (EDGAR submissions API for the deal CIK), find the last
filing whose EX-102 still lists the asset (binary search; a loan that leaves the pool does not come back) and read the
following filing. From the last appearance read liquidationPrepaymentCode / Date, the ending balance, realized loss,
workout strategy and modification fields, then classify:
  paid off              payoff code 2/5/8/9, or zero ending balance with no loss, no workout and no modification
  loss or liquidation   code 3/6/7, or a realized loss
  extended or modified  modification code / date after 2023-12-29, or post-modification maturity after the test date
  matured unpaid, then left   last seen past the test date (31-day grace) with a balance, or non-performing / in
                        workout after the test date, then gone with no code (final disposition unknown; backtest: bad)
  still unknown         anything else (e.g. last seen with a balance before the test date, then gone with no code)
Codes: SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).
Writes outputs/qa/maturity_resolution.csv. Downloads cached in data/raw/ex102_resolve/.
"""
import json
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from importlib import import_module

fetch = import_module("01_fetch_latest")  # same User-Agent, SSL and retry logic
CACHE = ROOT / "data/raw/ex102_resolve"
ASOF = pd.Timestamp("2023-12-29")
CLEAN = {"2", "5", "8", "9"}
BAD = {"3", "6", "7"}
FIELDS = ["reportingPeriodEndDate", "reportPeriodEndActualBalanceAmount", "liquidationPrepaymentCode", "liquidationPrepaymentDate",
          "realizedLossToTrustAmount", "workoutStrategyCode", "modificationCode", "lastModificationDate",
          "postModificationMaturityDate", "paymentStatusLoanCode", "maturityDate"]


def get(url):
    data = fetch.get(url)
    time.sleep(0.15)
    return data


def filings(cik):
    """ABS-EE filings of one CIK after the backtest date, oldest first: list of (date, accession)."""
    path = CACHE / f"sub_{cik}.json"
    if not path.exists():
        data = get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
        path.write_bytes(data or b"{}")
    rec = json.loads(path.read_text()).get("filings", {}).get("recent", {})
    out = [(d, a.replace("-", "")) for f, d, a in zip(rec.get("form", []), rec.get("filingDate", []), rec.get("accessionNumber", []))
           if f == "ABS-EE" and d > "2023-12-29"]
    return sorted(out)


def assets_in(cik, acc):
    """{assetNumber: {field: value}} for one filing's EX-102 (cached as a small JSON of the fields we need)."""
    path = CACHE / f"{cik}_{acc}.json"
    if path.exists():
        return json.loads(path.read_text())
    idx = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/index.json")
    names = [x["name"] for x in json.loads(idx)["directory"]["item"]] if idx else []
    x102 = [n for n in names if "102" in n and n.endswith(".xml")]
    out = {}
    if x102:
        data = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/{x102[0]}")
        for a in ET.fromstring(data) if data else []:
            row = {c.tag.split("}")[-1]: (c.text or "").strip() for c in a if c.tag.split("}")[-1] in FIELDS + ["assetNumber"]}
            out[row.get("assetNumber", "")] = row
    path.write_text(json.dumps(out))
    return out


def last_appearance(cik, asset, fl):
    """Binary search for the last filing listing the asset. Returns (index or None)."""
    if asset in assets_in(cik, fl[-1][1]):
        return len(fl) - 1
    lo, hi, best = 0, len(fl) - 2, None
    while lo <= hi:
        mid = (lo + hi) // 2
        if asset in assets_in(cik, fl[mid][1]):
            best, lo = mid, mid + 1
        else:
            hi = mid - 1
    return best


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def classify(row, test_date):
    code = row.get("liquidationPrepaymentCode") or ""
    bal = num(row.get("reportPeriodEndActualBalanceAmount"))
    loss = num(row.get("realizedLossToTrustAmount")) or 0
    mod_date = pd.to_datetime(row.get("lastModificationDate") or None, format="%m-%d-%Y", errors="coerce")
    post_mat = pd.to_datetime(row.get("postModificationMaturityDate") or None, format="%m-%d-%Y", errors="coerce")
    modified = (pd.notna(mod_date) and mod_date > ASOF) or (pd.notna(post_mat) and post_mat > test_date)
    if code in BAD or loss > 0:
        return "loss or liquidation", f"code {code or 'none'}, realized loss ${loss:,.0f}"
    if code in CLEAN:
        return "paid off", f"payoff code {code}"
    if modified:
        return "extended or modified", f"modification {row.get('modificationCode') or ''} {row.get('lastModificationDate') or ''}, post-mod maturity {row.get('postModificationMaturityDate') or 'none'}".strip()
    if bal == 0 and not row.get("workoutStrategyCode"):
        return "paid off", "ending balance 0, no loss, no workout, no modification (no payoff code)"
    period_end = pd.to_datetime(row.get("reportingPeriodEndDate") or None, format="%m-%d-%Y", errors="coerce")
    if bal and pd.notna(period_end) and period_end > test_date + pd.Timedelta(days=31):
        return "matured unpaid, then left", (f"last seen {period_end:%Y-%m-%d} with balance {bal:,.0f}, {(period_end - test_date).days} days past the test date; "
                                             f"payment status {row.get('paymentStatusLoanCode') or 'blank'}, workout {row.get('workoutStrategyCode') or 'none'}; no payoff code")
    return "still unknown", f"last seen with balance {bal}, code {code or 'none'}"


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    b = pd.read_parquet(ROOT / "data/backtest/backtest_loans.parquet")
    u = b[b.tested & b.outcome.eq("unobserved")]
    print("loans to resolve", len(u), "deals", u.cik.nunique(), flush=True)
    out = []
    for i, r in enumerate(u.itertuples()):
        fl = filings(r.cik)
        k = last_appearance(r.cik, r.asset, fl) if fl else None
        rec = {"loan_id": r.loan_id, "name": r.name, "deal": r.deal, "cik": r.cik, "asset": r.asset, "test_date": r.test_date.date(),
                   "n_filings_checked": len(fl)}
        if k is None:
            rec.update(resolution="still unknown", basis="asset not found in any ABS-EE filing after 2023-12-29")
        else:
            row = assets_in(r.cik, fl[k][1])[r.asset]
            res, basis = classify(row, r.test_date)
            nxt = fl[k + 1] if k + 1 < len(fl) else None
            if nxt is None and res == "still unknown":
                basis += "; deal has no later filing"
            rec.update(resolution=res, basis=basis, last_filing_date=fl[k][0], last_accession=fl[k][1],
                       last_period_end=row.get("reportingPeriodEndDate"), next_filing_date=nxt[0] if nxt else None,
                       next_accession=nxt[1] if nxt else None, next_lists_asset=(r.asset in assets_in(r.cik, nxt[1])) if nxt else None,
                       **{f: row.get(f) for f in FIELDS if f != "reportingPeriodEndDate"})
        out.append(rec)
        if i % 10 == 0:
            print(i, rec["resolution"], flush=True)
    df = pd.DataFrame(out)
    df.to_csv(ROOT / "outputs/qa/maturity_resolution.csv", index=False)
    print(df.resolution.value_counts())


if __name__ == "__main__":
    main()
