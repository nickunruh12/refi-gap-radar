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
