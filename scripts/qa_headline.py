"""Headline numbers from a results file, both NOI bases. Used for the before/after in outputs/qa/rerun_2026-12-07.md.

Usage: python scripts/qa_headline.py [RESULTS_PARQUET]   (default data/processed/results_latest.parquet)
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SPOT = {"3 Park Avenue": "BENCHMARK-2019-B9-MORTGAGE-TRUST-1", "438 Summit Avenue": "Wells-Fargo-Commercial-Mortgage-Trust-2018-C47-20"}


def headline(path):
    r = pd.read_parquet(path)
    k = r[r.bucket == "ranked"]
    out = {"Ranked loans": f"{len(k):,}", "Excluded loans": f"{int((r.bucket == 'excluded').sum()):,}" if "excluded" in set(r.bucket) else "not in results file",
           "Already distressed": f"{int((r.bucket == 'distressed').sum()):,}", "Insufficient data": f"{int((r.bucket == 'insufficient data').sum()):,}"}
    for name, sfx in (("Projected", "_proj"), ("Flat", "")):
        g = k[k["gap" + sfx] > 0]
        soon = g[g.test_date <= pd.Timestamp("2028-12-31")]
        out[f"{name}: loans with a gap"] = f"{len(g):,} ({len(g) / len(k):.0%})"
        out[f"{name}: total gap"] = f"${g['gap' + sfx].sum() / 1e9:,.2f}bn on ${g.balloon.sum() / 1e9:,.1f}bn of balloons"
        out[f"{name}: gap loans testing by 2028-12-31"] = f"{len(soon):,}, ${soon['gap' + sfx].sum() / 1e9:,.2f}bn"
    out["Hidden stress today (ranked)"] = f"{int(k.f_hidden_stress.sum()):,}"
    for label, lid in SPOT.items():
        x = r[r.loan_id == lid]
        if len(x):
            x = x.iloc[0]
            out[f"{label} gap"] = f"Projected ${x.gap_proj / 1e6:,.1f}M / Flat ${x.gap / 1e6:,.1f}M"
    return out


if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/processed/results_latest.parquet"
    for k_, v in headline(p).items():
        print(f"{k_}: {v}")
