"""Spot-check fixes of 2026-12-03: zero financials are missing, and the annualization snap needs both debt service and income."""
import numpy as np
import pandas as pd

from rgr import ai
from rgr import normalize as nz


def row(**kw):
    """One parsed row with the fields annualize() reads; six-month period Jan-Jun 2026 by default."""
    base = {"fin_start": pd.Timestamp("2026-01-01"), "fin_end": pd.Timestamp("2026-06-30"), "structure": "WL",
            "noi_raw": 100.0, "ncf_raw": 95.0, "rev_raw": 200.0, "ds_raw": 50.0, "piece_ds": 50.0,
            "noi_sec": 100.0, "rev_sec": 200.0}
    base.update(kw)
    return pd.DataFrame([base])


def test_orange_city_shape_income_by_period_debt_service_annual():
    # BMO 2024-C9 Orange City: debt service = P&I x 12 (annual), revenue is half of underwriting (six months of income)
    d = nz.annualize(row(noi_raw=237298.72, ncf_raw=219347.72, rev_raw=0.5679 * 1e6, rev_sec=1e6, noi_sec=652465.55,
                         ds_raw=423687.84, piece_ds=423687.84))
    assert d.ds_ann.iloc[0] == 423687.84
    assert np.isclose(d.ncf_ann.iloc[0], 219347.72 * d.ann_factor.iloc[0])
    assert 1.0 < d.ncf_ann.iloc[0] / d.ds_ann.iloc[0] < 1.1       # about 1.04x, not 0.52x
    assert d.ann_method.iloc[0].startswith("income annualized by financials period")


def test_snap_kept_when_income_also_looks_annual():
    d = nz.annualize(row(rev_raw=210.0, noi_raw=105.0))           # income near underwriting as reported, DS annual
    assert d.ann_factor.iloc[0] == 1.0 and d.ds_ann.iloc[0] == 50.0
    assert d.ann_method.iloc[0].startswith("reported period already annual")


def test_no_snap_without_income_to_check():
    d = nz.annualize(row(rev_sec=np.nan, noi_sec=np.nan))
    assert d.ann_factor.iloc[0] > 2 and d.ds_ann.iloc[0] == 50.0


def test_zero_financials_read_as_missing():
    raw = {"sum_mostRecentNetOperatingIncomeAmount": 0.0, "sum_netOperatingIncomeSecuritizationAmount": "0",
           "sum_mostRecentNetCashFlowAmount": -5.0, "p_mostRecentPhysicalOccupancyPercentage": "0.00000000"}
    s = nz.zero_is_missing(pd.DataFrame([raw]), list(raw))
    assert s.iloc[0, :2].isna().all()
    assert s.sum_mostRecentNetCashFlowAmount.iloc[0] == -5.0     # negative NOI / NCF is real, kept
    assert pd.isna(s.p_mostRecentPhysicalOccupancyPercentage.iloc[0])


def test_unmapped_message_not_repeated():
    msg = ai.unmapped_message("Could not map that to the screen's filters; nothing changed.")
    assert msg.count("nothing changed") == 1
    assert ai.unmapped_message("") == ai.UNMAPPED


def test_tables_show_blank_not_none():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    import ui
    html = ui.blank(pd.DataFrame({"name": ["A", None], "gap": [1.5, np.nan], "sf": [100.0, np.nan],
                                  "exp": [pd.Timestamp("2030-01-31"), pd.NaT]})).to_html()
    assert "None" not in html and "nan" not in html.lower() and "NaT" not in html
    assert "2030-01-31" in html and "1.50" in html and ">100<" in html


def _pp_group(implied, io_full=True):
    """3 Park Avenue shape: three public pari passu pieces ($34M + $88M + $60M), one implied whole loan."""
    cols = ["noi_ann", "ncf_ann", "rev_ann", "ds_ann", "fin_end", "fin_months", "ann_method", "ann_factor", "ds_factor", "dscr_recent_noi", "dscr_recent_ncf"]
    rows = [{"group": 1, "deal": dl, "structure": "PP", "bal": b, "implied_whole_bal": implied, "implied_whole_ds": 1.0, "io_full": io, "sec_whole_bal": np.nan, "val_sec": np.nan, **dict.fromkeys(cols, 1.0)}
            for (dl, b), io in zip([("GC38", 34e6), ("B9", 88e6), ("B10", 60e6)], io_full if isinstance(io_full, list) else [io_full] * 3)]
    return nz.reconcile_groups(pd.DataFrame(rows))


def test_full_io_pieces_sum_beats_annualization_noise():
    """Nick 2026-12-06: 3 Park's ratio method gave $183.13M (+0.62%, partial-year debt service annualized); pieces sum to $182.0M."""
    d = _pp_group(183_130_867.85)
    assert (d.whole_bal == 182e6).all() and d.whole_bal_method.str.contains("public pieces").all()  # fix 40a: no securitization data here


def test_real_companion_or_amortizing_kept():
    """Fix 40a: with no securitization NCF / DSCR the recent view never scales the pieces up. 10% above the pieces = a
    possible non-public note: public pieces, size marked unknown (kept out of the ranking). Under 2% above: just the pieces."""
    big = _pp_group(200e6)
    assert (big.whole_bal == 182e6).all() and big.whole_size_unknown.all()
    near = _pp_group(183_130_867.85, io_full=False)
    assert (near.whole_bal == 182e6).all() and not near.whole_size_unknown.any()
    assert _pp_group(183_130_867.85, io_full=[True, False, True]).whole_bal.nunique() == 1  # pieces disagree: one view


def test_exclusions_1207():
    """Fix 26: defeased-named collateral and $0 balloons are excluded, never ranked; no piece sits in two loans."""
    from rgr import normalize as nz
    for label in ("latest", "2023"):
        loans = pd.read_parquet(f"data/processed/loans_{label}.parquet")
        ranked = loans[loans.bucket.isin(["ranked", "distressed"])]
        assert not nz.is_defeased_name(ranked).any()
        assert not (ranked.balloon.fillna(1) < 0.5).any()
        assert loans.bucket_reason.eq("defeased (collateral renamed 'Defeased' by servicer)").sum() > 0
    r = pd.read_parquet("data/processed/results_latest.parquet")
    pieces = r[r.bucket != "excluded"].pieces.str.split("; ").explode().str.replace(r" \(.*\)$", "", regex=True)
    assert not pieces.duplicated().any()
    moffett = r[r.loan_id == "DBGS-2018-C1-Mortgage-Trust-1A"].iloc[0]
    assert moffett["name"].startswith("Moffett Towers")  # fix 40s: title case and moffett.state == "CA"
