"""Step 5: calibrate, run the base refi test and flags for every in-scope loan.

Usage: python scripts/05_results.py LABEL ASOF [--backtest]
Writes data/processed/calibration_<LABEL>.parquet and data/processed/results_<LABEL>.parquet
(one row per non-excluded loan: loan fields + refi result + flags).
Refi results are stored on both NOI bases: flat (today's NOI held to the test date) and, with suffix _proj, projected
(today's NOI grown to the test date at growth_proj = hist_growth winsorized within type; Nick 2026-12-06).
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rgr import calibrate, flags, growth, refi, terms

KEEP = ["loan_id", "deal", "deals", "pieces", "pieces_orig", "whole_orig_amt", "asset", "structure", "name", "address", "city", "state", "zip", "county", "cbsa", "cbsa_title",
        "ptype", "ptype_source", "nprops", "orig_date", "orig_date_source", "orig_amt", "orig_amt_source", "orig_amt_est", "orig_rate_source", "orig_term", "io_term", "amort_term", "io_full", "amort_assumed",
        "orig_rate", "rate", "rate_type", "act360", "bal", "balance_public", "whole_bal", "whole_bal_method", "n_rows", "n_deals",
        "test_date", "test_basis", "mat", "ard", "months_to_test", "report_end", "balloon", "balloon_public", "balloon_ratio",
        "noi_ann", "ncf_ann", "rev_ann", "noi_sec", "ncf_sec", "rev_sec", "val_sec", "val_sec_date", "fin_end", "fin_months",
        "ann_factor", "ann_method", "noi_test", "ncf_test", "noi_source", "ncf_ratio", "ncf_ratio_source", "hist_growth",
        "hist_growth_level", "hist_growth_n", "piece_ds", "piece_ds_method", "implied_whole_ds", "dscr_sec_ncf", "dscr_sec_noi", "fin_sec_date", "dscr_recent_noi",
        "dscr_recent_ncf", "occ", "nra", "units", "year_built", "status", "ss_transfer", "ss_return", "modified", "defeased",
        "partial_defeasance", "liq_code", "liq_date", "bucket", "bucket_reason", "filing_date", "accession", "cik", "asof",
        "growth_proj", "io_left", "amort_left", "payments_made", "ten1", "ten1_exp", "ten1_sf", "ten2", "ten2_exp", "ten2_sf", "ten3", "ten3_exp", "ten3_sf", "group"]

PROJ = ["noi_at_test", "ncf_at_test", "max_loan", "binding", "gap", "gap_pct", "band", "be_rate", "be_note", "be_cap", "be_cap_loan", "dscr_stop_rate", "gap_up100",
        "gap_down100", "gap_today", "f_refi_gap", "why_refi_gap"]


def main(label, asof, backtest=False):
    loans = pd.read_parquet(ROOT / f"data/processed/loans_{label}.parquet")
    cal = calibrate.calibrate(loans, asof)
    cal.to_parquet(ROOT / f"data/processed/calibration_{label}.parquet", index=False)
    # display labels only, before the flags quote them (fixes 40s, 40x): ALL-CAPS names to title case, tenant names cleaned
    loans["name"] = loans.name.map(terms.tidy_name)
    for i in (1, 2, 3):
        loans[f"ten{i}"] = loans[f"ten{i}"].map(terms.tidy_tenant)
    scope = loans[loans.bucket.isin(["ranked", "distressed"])].reset_index(drop=True)
    scope["growth_proj"] = growth.projected_growth(scope, growth.winsor_bounds(scope[scope.bucket == "ranked"]))
    res = refi.run(scope, cal, asof, backtest=backtest)
    fl = flags.compute(scope, res)
    proj = refi.run(scope, cal, asof, backtest=backtest, overrides={"noi_growth": scope.growth_proj.to_numpy()})
    proj = pd.concat([proj, flags.compute(scope, proj)[["f_refi_gap", "why_refi_gap"]]], axis=1)[PROJ].add_suffix("_proj")
    out = pd.concat([scope[KEEP], res.drop(columns="loan_id"), fl.drop(columns="loan_id"), proj], axis=1)
    rest = loans[loans.bucket == "insufficient data"].reindex(columns=KEEP)
    out = pd.concat([out, rest], ignore_index=True)
    multi = (out.nprops > 1) & out.state.isna()  # portfolio across states: display label only, after all math (fix 26)
    out.loc[multi, "state"] = "Multiple"
    out.loc[multi & out.city.isna(), "city"] = "Multiple"
    out.to_parquet(ROOT / f"data/processed/results_{label}.parquet", index=False)
    r = out[out.bucket == "ranked"]
    for sfx in ("", "_proj"):
        g = r[r["gap" + sfx] > 0]
        print(label, sfx or "_flat", "ranked", len(r), "gap>0", len(g), f"total gap ${g['gap' + sfx].sum() / 1e9:.1f}bn", r["band" + sfx].value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--backtest" in sys.argv)
