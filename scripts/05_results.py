"""Step 5: calibrate, run the base refi test and flags for every in-scope loan.

Usage: python scripts/05_results.py LABEL ASOF [--backtest]
Writes data/processed/calibration_<LABEL>.parquet and data/processed/results_<LABEL>.parquet
(one row per non-excluded loan: loan fields + refi result + flags).
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rgr import calibrate, flags, refi  # noqa: E402

KEEP = ["loan_id", "deal", "deals", "pieces", "asset", "structure", "name", "address", "city", "state", "zip", "county", "cbsa", "cbsa_title",
        "ptype", "ptype_source", "nprops", "orig_date", "orig_amt", "orig_term", "io_term", "amort_term", "io_full", "amort_assumed",
        "orig_rate", "rate", "rate_type", "act360", "bal", "balance_public", "whole_bal", "whole_bal_method", "n_rows", "n_deals",
        "test_date", "test_basis", "mat", "ard", "months_to_test", "report_end", "balloon", "balloon_public", "balloon_ratio",
        "noi_ann", "ncf_ann", "rev_ann", "noi_sec", "ncf_sec", "rev_sec", "val_sec", "val_sec_date", "fin_end", "fin_months",
        "ann_factor", "ann_method", "noi_test", "ncf_test", "noi_source", "ncf_ratio", "ncf_ratio_source", "hist_growth",
        "hist_growth_level", "hist_growth_n", "piece_ds", "piece_ds_method", "implied_whole_ds", "dscr_sec_ncf", "dscr_recent_noi",
        "dscr_recent_ncf", "occ", "nra", "units", "year_built", "status", "ss_transfer", "ss_return", "modified", "defeased",
        "partial_defeasance", "liq_code", "liq_date", "bucket", "bucket_reason", "filing_date", "accession", "cik", "asof",
        "ten1", "ten1_exp", "ten1_sf", "ten2", "ten2_exp", "ten2_sf", "ten3", "ten3_exp", "ten3_sf", "group"]


def main(label, asof, backtest=False):
    loans = pd.read_parquet(ROOT / f"data/processed/loans_{label}.parquet")
    cal = calibrate.calibrate(loans, asof)
    cal.to_parquet(ROOT / f"data/processed/calibration_{label}.parquet", index=False)
    scope = loans[loans.bucket.isin(["ranked", "distressed"])].reset_index(drop=True)
    res = refi.run(scope, cal, asof, backtest=backtest)
    fl = flags.compute(scope, res)
    out = pd.concat([scope[KEEP], res.drop(columns="loan_id"), fl.drop(columns="loan_id")], axis=1)
    rest = loans[loans.bucket == "insufficient data"][KEEP]
    out = pd.concat([out, rest], ignore_index=True)
    out.to_parquet(ROOT / f"data/processed/results_{label}.parquet", index=False)
    r = out[out.bucket == "ranked"]
    print(label, "loans", len(out), "ranked", len(r), "gap>0", int((r.gap > 0).sum()), r.band.value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--backtest" in sys.argv)
