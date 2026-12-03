"""Step 1: download the latest Schedule AL EX-102 asset file for every CMBS filer in the given EDGAR quarters.

Usage: python scripts/01_fetch_latest.py LABEL YEAR:QTR [YEAR:QTR ...]
  e.g. python scripts/01_fetch_latest.py latest 2026:4 2026:3
       python scripts/01_fetch_latest.py 2023 2023:4 2023:3
Writes data/raw/ex102_<LABEL>/<cik>_<date>.xml and data/raw/manifest_<LABEL>.json.
"""
import http.client
import json
import re
import ssl
import sys
import time
import urllib.request
from pathlib import Path

import certifi

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SSL = ssl.create_default_context(cafile=certifi.where())  # python.org builds on macOS ship without CA certs
UA = {"User-Agent": "RefiGapRadar academic-project admin@example.com"}
CMBS_NAME = re.compile(r"mortgage|BANK5?\b|BENCHMARK|BMARK|BBCMS|CSAIL|COMM 20|WFCM|GSMS|MSBAM|JPMBB|CGCMT|\bCD 20|UBS 20|Wells Fargo Commercial|DBJPM|CFCRE|SG Commercial|Citigroup Commercial|FIVE 20|BMO 20|3650R", re.IGNORECASE)
NOT_CMBS = re.compile(r"auto|vehicle|lease trust|receivables|card|equipment|student|leasing", re.IGNORECASE)


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60, context=SSL) as r:
                return r.read()
        except (OSError, http.client.HTTPException):  # network errors: wait and retry
            time.sleep(2 * (attempt + 1))
    return None


def index_rows(year, qtr):
    path = RAW / "idx" / f"form_{year}_QTR{qtr}.idx"
    if not path.exists():
        data = get(f"https://www.sec.gov/Archives/edgar/full-index/{year}/QTR{qtr}/form.idx")
        time.sleep(0.15)
        if data is None:
            raise SystemExit(f"could not download the {year} QTR{qtr} EDGAR index")
        path.write_bytes(data)
    rows = []
    for line in path.read_text(encoding="latin-1").splitlines():
        if line.startswith("ABS-EE "):
            m = re.match(r"ABS-EE\s+(.*?)\s{2,}(\d+)\s+(\d{4}-\d\d-\d\d)\s+(\S+)", line)
            if m:
                rows.append(m.groups())
    return rows


def latest_per_filer(rows):
    """Latest filing per filer CIK, then one entry per accession number.
    Depositors (no deal year in the name) are co-registrants on their trusts' filings and are skipped;
    as a second guard, one entry per accession number."""
    latest = {}
    for name, cik, date, path in rows:
        if not CMBS_NAME.search(name) or NOT_CMBS.search(name):
            continue
        if not re.search(r"20\d\d", name):
            # depositor co-registrant (e.g. "BMO Commercial Mortgage Securities LLC"): its latest filing is an older
            # month of one of its trusts, which is already in the index under the trust's own CIK.
            continue
        if cik not in latest or date > latest[cik][1]:
            latest[cik] = (name, date, path)
    by_acc = {}
    for cik, (name, date, path) in latest.items():
        acc = path.split("/")[-1].replace(".txt", "").replace("-", "")
        prev = by_acc.get(acc)
        is_trust = bool(re.search(r"20\d\d", name))
        if prev is None or (is_trust and not prev["is_trust"]):
            by_acc[acc] = {"cik": cik, "name": name, "date": date, "acc": acc, "is_trust": is_trust}
    return sorted(by_acc.values(), key=lambda d: d["cik"])


def main(label, quarters):
    rows = [r for q in quarters for r in index_rows(*q)]
    filers = latest_per_filer(rows)
    out_dir = RAW / f"ex102_{label}"
    out_dir.mkdir(parents=True, exist_ok=True)
    print("filings", len(filers), flush=True)
    manifest = []
    for i, f in enumerate(filers):
        out = out_dir / f"{f['cik']}_{f['date']}.xml"
        rec = {"cik": f["cik"], "name": f["name"], "date": f["date"], "acc": f["acc"], "file": str(out.relative_to(ROOT))}
        if out.exists() and out.stat().st_size > 1000:
            manifest.append(rec)
            continue
        idx = get(f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{f['acc']}/index.json")
        time.sleep(0.15)
        if not idx:
            print("noidx", f["name"]); continue
        items = [x["name"] for x in json.loads(idx)["directory"]["item"]]
        x102 = [n for n in items if "102" in n and n.endswith(".xml")]
        if not x102:
            print("no102", f["name"]); continue
        data = get(f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{f['acc']}/{x102[0]}")
        time.sleep(0.15)
        if not data or b"absee/cmbs" not in data[:600]:
            print("notcmbs", f["name"]); continue
        out.write_bytes(data)
        manifest.append(rec)
        if i % 25 == 0:
            print(i, f["name"], len(data), flush=True)
    (RAW / f"manifest_{label}.json").write_text(json.dumps(manifest, indent=1))
    print("done", len(manifest))


if __name__ == "__main__":
    main(sys.argv[1], [tuple(int(x) for x in a.split(":")) for a in sys.argv[2:]])
