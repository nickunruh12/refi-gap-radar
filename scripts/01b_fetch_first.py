"""Step 1b: for deals whose latest filing leaves property types blank, download the deal's first ABS-EE asset file
(property type is reported at securitization). Writes data/raw/ex102_first/ and data/raw/manifest_first.json.

Usage: python scripts/01b_fetch_first.py   (after 03_normalize.py has produced data/processed/loans_latest.parquet)
"""
import importlib.util
import json
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fetch", ROOT / "scripts" / "01_fetch_latest.py")
fetch = importlib.util.module_from_spec(spec); spec.loader.exec_module(fetch)


def main():
    L = pd.read_parquet(ROOT / "data/processed/loans_latest.parquet", columns=["cik", "deal", "ptype", "bucket"])
    deals = L[(L.ptype == "ZZ") & (L.bucket != "excluded")].drop_duplicates("cik")[["cik", "deal"]]
    out_dir = ROOT / "data/raw/ex102_first"; out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for cik, name in deals.itertuples(index=False):
        sub = fetch.get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json"); time.sleep(0.15)
        if not sub:
            print("nosub", name); continue
        r = json.loads(sub)["filings"]["recent"]
        abs_ee = sorted((d, a) for f, d, a in zip(r["form"], r["filingDate"], r["accessionNumber"]) if f == "ABS-EE")
        if not abs_ee:
            print("noabs", name); continue
        date, acc = abs_ee[0][0], abs_ee[0][1].replace("-", "")
        out = out_dir / f"{cik}_{date}.xml"
        rec = {"cik": cik, "name": name, "date": date, "acc": acc, "file": str(out.relative_to(ROOT))}
        if not (out.exists() and out.stat().st_size > 1000):
            idx = fetch.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json"); time.sleep(0.15)
            items = [x["name"] for x in json.loads(idx)["directory"]["item"]] if idx else []
            x102 = [n for n in items if "102" in n and n.endswith(".xml")]
            if not x102:
                print("no102", name); continue
            data = fetch.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{x102[0]}"); time.sleep(0.15)
            if not data or b"absee/cmbs" not in data[:600]:
                print("notcmbs", name); continue
            out.write_bytes(data)
        manifest.append(rec)
    (ROOT / "data/raw/manifest_first.json").write_text(json.dumps(manifest, indent=1))
    print("done", len(manifest), "of", len(deals))


if __name__ == "__main__":
    main()
