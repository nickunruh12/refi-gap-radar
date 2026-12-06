"""Second NOI basis (Nick, 2026-12-06): Flat (stress) vs Projected (historical same-store growth to the test date)."""
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import flags, growth, refi

ASOF = "2026-12-01"


@pytest.fixture(scope="module")
def scope():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    return r[r.bucket == "ranked"].reset_index(drop=True)


@pytest.fixture(scope="module")
def cal():
    return pd.read_parquet("data/processed/calibration_latest.parquet")


def test_zero_growth_equals_flat(scope, cal):
    flat = refi.run(scope, cal, ASOF)
    zero = refi.run(scope, cal, ASOF, overrides={"noi_growth": np.zeros(len(scope))})
    pd.testing.assert_series_equal(flat.gap, zero.gap)


def test_growth_direction(scope, cal):
    x = scope[(scope.years_to_test > 1) & (scope.binding != "n/a")].head(200).reset_index(drop=True)
    flat = refi.run(x, cal, ASOF).max_loan
    up = refi.run(x, cal, ASOF, overrides={"noi_growth": np.full(len(x), 0.03)}).max_loan
    down = refi.run(x, cal, ASOF, overrides={"noi_growth": np.full(len(x), -0.03)}).max_loan
    assert (up > flat).all() and (down < flat).all()


def test_only_refi_gap_changes(scope, cal):
    flat = flags.compute(scope, refi.run(scope, cal, ASOF))
    proj = flags.compute(scope, refi.run(scope, cal, ASOF, overrides={"noi_growth": scope.growth_proj.to_numpy()}))
    for k in ["f_hidden_stress", "f_stale_value", "f_noi_at_risk", "f_rollover"]:
        assert (flat[k] == proj[k]).all(), k
    assert (flat.f_refi_gap != proj.f_refi_gap).any()


def test_winsorized_within_type(scope):
    b = growth.winsor_bounds(scope)
    ct = growth.cal_type(scope.ptype)
    lo, hi = b.lo.reindex(ct).to_numpy(), b.hi.reindex(ct).to_numpy()
    assert ((scope.growth_proj >= lo - 1e-12) & (scope.growth_proj <= hi + 1e-12)).all()
    assert np.allclose(scope.growth_proj, growth.projected_growth(scope, b))


def test_stored_projected_matches_engine(scope, cal):
    proj = refi.run(scope, cal, ASOF, overrides={"noi_growth": scope.growth_proj.to_numpy()})
    assert np.allclose(proj.gap, scope.gap_proj, equal_nan=True)
    assert (proj.gap > 0).sum() == scope.f_refi_gap_proj.sum()


def test_backtest_growth_has_no_look_ahead():
    d = pd.read_parquet("data/processed/loans_2023.parquet")
    cutoff = pd.Timestamp("2023-12-29")
    assert d.fin_end.max() <= cutoff and d.fin_sec_date.max() <= cutoff
    assert pd.to_datetime(d.filing_date).max() <= cutoff
    r = pd.read_parquet("data/processed/results_2023.parquet")
    r = r[r.bucket == "ranked"]
    b = growth.winsor_bounds(r)  # bounds from the 2023 snapshot alone
    assert np.allclose(r.growth_proj, growth.projected_growth(r, b))


def test_private_growth_lookup():
    d = pd.DataFrame({"ptype": ["MF"], "cbsa": ["35620"], "state": ["NY"]})
    r = pd.read_parquet("data/processed/results_latest.parquet")
    g, level, n = growth.private_growth(d, pd.read_parquet("data/processed/growth_latest.parquet"), growth.winsor_bounds(r[r.bucket == "ranked"]))
    assert level in ("type x CBSA", "type x state", "type national") and n >= 10 and -0.5 < g < 0.5


def test_toggle_on_screen_switches_basis():
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.switch_page("pages/1_Screen.py").run()
    assert not at.exception
    txt = " ".join(str(c.value) for c in at.caption)
    assert "NOI basis: Projected" in txt  # default (Nick 2026-12-06)
    proj = at.metric[1].value
    at.radio(key="noi_basis_w").set_value(refi.NOI_BASES["flat"]).run()
    assert not at.exception
    assert "NOI basis: Flat (stress)" in " ".join(str(c.value) for c in at.caption)
    assert at.metric[1].value != proj


def test_toggle_survives_page_change():
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.radio(key="noi_basis_w").set_value(refi.NOI_BASES["flat"]).run()
    at.switch_page("pages/7_Tenant_rollover.py").run()
    at.switch_page("pages/3_Market_view.py").run()
    assert not at.exception
    assert "NOI basis: Flat (stress)" in " ".join(str(c.value) for c in at.caption)


def test_loan_detail_and_private_show_basis():
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.switch_page("pages/2_Loan_detail.py").run()
    assert not at.exception
    assert any("Flat NOI stress" in str(c.value) for c in at.caption)
    at.switch_page("pages/4_Private_loan.py").run()
    assert not at.exception
    assert any(n.label == "NOI growth to test date (%/yr)" for n in at.number_input)


def test_pdf_names_basis():
    from rgr import export
    r = pd.read_parquet("data/processed/results_latest.parquet").query("bucket == 'ranked'").iloc[0].to_dict()
    rows = {k: v for k, v, _ in export.loan_rows({**r, "noi_basis": refi.growth_label(0.02, 0.02, "type x CBSA", 12)})}
    assert rows["NOI basis"].startswith("Projected (historical growth): 2.00%/yr")
    assert export.loan_pdf(r, ASOF)[:4] == b"%PDF"


def test_history_button_matches_projected_column():
    """On Flat, the history button fills the projected rate; the result card then matches 'User Override Scenario'."""
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.radio(key="noi_basis_w").set_value(refi.NOI_BASES["flat"]).run()
    at.switch_page("pages/2_Loan_detail.py").run()
    g = next(n for n in at.number_input if n.label == "NOI growth to test date (%/yr)")
    assert g.value == 0.0
    next(b for b in at.button if b.label == "Fill historical NOI growth").click().run()
    assert not at.exception
    r = pd.read_parquet("data/processed/results_latest.parquet").set_index("loan_id")
    loan = at.selectbox(key="loan_pick").value
    g = next(n for n in at.number_input if n.label == "NOI growth to test date (%/yr)")
    assert abs(g.value / 100 - r.growth_proj[loan]) < 1e-12
    comp = next(t.value for t in at.table if "User Override Scenario" in t.value.columns)
    mine = comp[comp[""] == "Refi gap"].iloc[0]["User Override Scenario"]
    shown = card(at, "Refi gap")
    assert shown == mine or (shown == "Refinances" and mine.startswith("$-"))


def test_recomputed_results_drop_stale_projected_columns():
    import sys
    sys.path.insert(0, "app")
    import ui
    r = ui.results(noi_basis="projected")
    assert "growth_proj" in r and not [c for c in r if c.endswith("_proj") and c != "growth_proj"]
    assert "gap_proj" in ui.results()  # flat, limit hurdles: stored columns kept


@pytest.mark.parametrize("label", ["latest", "2023"])
def test_growth_tables_leave_out_screen_exclusions(label):
    """Nick 2026-12-06: co-ops, defeased collateral and fully defeased loans do not feed the growth tables."""
    d = pd.read_parquet(f"data/processed/loans_{label}.parquet")
    g, _, _ = growth.lookup_growth(d, growth.growth_tables(d[d.bucket != "excluded"]))
    assert np.allclose(g, d.hist_growth)


def test_home_defaults_to_projected():
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    assert at.radio(key="noi_basis_w").value == refi.NOI_BASES["projected"]
    r = pd.read_parquet("data/processed/results_latest.parquet").query("bucket == 'ranked'")
    assert at.metric[1].value == f"{int((r.gap_proj > 0).sum()):,}"


def card(at, label):
    """Value shown in the Loan detail result card for `label`."""
    import re
    for m in at.markdown:
        hit = re.search(rf">{re.escape(label)}</div><div[^>]*>([^<]*)<", str(m.value))
        if hit:
            return hit.group(1)
    raise AssertionError(label)
