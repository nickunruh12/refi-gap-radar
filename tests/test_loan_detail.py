"""Loan detail improvements (Nick, 2026-12-06): existing-loan panel, structure line, NOI growth in the main row,
Today's NOI and Test date overrides, break-even shown as n/a when debt yield or LTV caps proceeds."""
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import engine, export, refi

ASOF = "2026-12-01"


@pytest.fixture(scope="module")
def ranked():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    return r[r.bucket == "ranked"].reset_index(drop=True)


@pytest.fixture(scope="module")
def cal():
    return pd.read_parquet("data/processed/calibration_latest.parquet")


def one(ranked, cond):
    return ranked[cond].head(1).reset_index(drop=True)


def test_adjust_loan_defaults_change_nothing(ranked):
    row = one(ranked, ranked.loan_id.notna())
    same = refi.adjust_loan(row, noi=float(row.noi_test[0]), test_date=row.test_date[0])
    assert np.isclose(same.balloon[0], row.balloon[0]) and np.isclose(same.ncf_test[0], row.ncf_test[0])


def test_noi_override_scales_ncf(ranked, cal):
    row = one(ranked, ranked.ncf_test < ranked.noi_test)
    d = refi.adjust_loan(row, noi=2 * float(row.noi_test[0]))
    assert np.isclose(d.ncf_test[0] / d.noi_test[0], row.ncf_test[0] / row.noi_test[0])
    assert refi.run(d, cal, ASOF).max_loan[0] > refi.run(row, cal, ASOF).max_loan[0]


def test_test_date_override_reruns_balloon(ranked, cal):
    row = one(ranked, ~ranked.io_full & (ranked.amort_left < 400) & (ranked.months_to_test > 24))
    later = row.test_date[0] + pd.DateOffset(years=2)
    d = refi.adjust_loan(row, test_date=later)
    months = int(row.months_to_test[0]) + 24
    expect = row.whole_bal[0] * engine.balloon_at_test(1.0, row.rate.to_numpy(), row.io_left.to_numpy(), row.amort_left.to_numpy(), np.array([months]))[0]
    assert d.test_date[0] == later and d.months_to_test[0] == months
    assert np.isclose(d.balloon[0], expect) and d.balloon[0] < row.balloon[0]
    assert refi.run(d, cal, ASOF).years_to_test[0] > refi.run(row, cal, ASOF).years_to_test[0]


def test_break_even_text(ranked):
    capped = {"be_cap": "debt yield and LTV", "be_cap_loan": 80e6, "be_rate": float("nan"), "max_loan": 30e6}
    assert refi.break_even_text(capped) == "n/a: debt yield and LTV cap the loan at $80.0M"
    ltv = {"be_cap": "LTV", "be_cap_loan": 70e6, "be_rate": float("nan"), "max_loan": 30e6}
    assert refi.break_even_text(ltv) == "n/a: LTV caps the loan at $70.0M"
    ok = {"be_cap": "", "be_rate": 0.0612, "max_loan": 30e6}
    assert refi.break_even_text(ok) == "6.12%"
    rows = {k: v for k, v, _ in export.loan_rows({**ranked.iloc[0].to_dict(), **capped})}
    assert rows["Break-even rate"] == "n/a: debt yield and LTV cap the loan at $80.0M"


def test_structure_line(ranked, cal):
    row = one(ranked, ranked.s_rate_type == "fixed")
    r = refi.run(row, cal, ASOF, "10-year fixed", "full interest-only").iloc[0]
    line = refi.structure_line(r)
    assert line.startswith("New loan: 10-year fixed, full IO, 10-year forward Treasury ")
    assert f"= {r.all_in * 100:.2f}% all-in" in line and f"min DSCR {r.dscr_min:.2f}x" in line and f"LTV {r.ltv_max * 100:.0f}%" in line


def _detail():
    """Loan detail on an ordinary amortizing loan that sizes some debt (the top-ranked loans now size $0)."""
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    r = pd.read_parquet("data/processed/results_latest.parquet")
    at.session_state["loan_id"] = r[(r.bucket == "ranked") & (r.binding == "DSCR") & (r.gap > 0) & ~r.io_full.astype(bool)].loan_id.iloc[0]
    return at.switch_page("pages/2_Loan_detail.py").run()


def _line(at):
    return next(str(m.value) for m in at.markdown if "New loan:" in str(m.value))


def test_page_panel_line_and_growth_row():
    at = _detail()
    assert not at.exception
    assert any("Existing loan" in str(s.value) for s in at.subheader)
    panel = next(d.value for d in at.dataframe if "Field" in d.value.columns)
    for f in ["Coupon", "Rate type", "Accrual basis", "Origination date", "Maturity date", "Original term", "IO period",
              "IO months remaining", "Amortization term", "Current whole-loan balance", "Payment status",
              "DSCR when the loan was made", "NOI when the loan was made", "DSCR most recent", "NOI used", "NCF used"]:
        assert f in panel.Field.tolist(), f
    assert {"Original whole-loan balance", "Original balance, public pieces"} & set(panel.Field)  # second name when a companion note exists (fix 37)
    pieces = next(d.value for d in at.dataframe if "Piece (deal #asset)" in d.value.columns)
    assert len(pieces) >= 1 and pieces["Piece current ($M)"].notna().all()
    before = _line(at)
    next(s for s in at.selectbox if s.label == "Amortization").set_value("full interest-only").run()
    assert "full IO" in _line(at) and _line(at) != before
    g = next(n for n in at.number_input if n.label == "NOI growth to test date (%/yr)")
    assert g.key and not g.key.startswith("ovr_")  # main row, not inside Overrides


def test_noi_and_test_date_overrides_flow_through():
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    r = pd.read_parquet("data/processed/results_latest.parquet")
    at.session_state["loan_id"] = r[(r.bucket == "ranked") & (r.binding == "DSCR") & (r.max_loan > 0) & (r.gap > 0)].loan_id.iloc[0]
    at.switch_page("pages/2_Loan_detail.py").run()
    mx = card(at, "Max new loan")
    noi = next(n for n in at.number_input if n.label == "Today's NOI ($)")
    noi.set_value(noi.value * 2).run()
    assert not at.exception and card(at, "Max new loan") != mx
    td = next(d for d in at.date_input if d.label == "Test date")
    td.set_value(td.value + pd.DateOffset(years=3)).run()
    assert not at.exception
    assert any("test date override" in str(v) for d in at.dataframe for v in d.value.astype(str).to_numpy().ravel())


def card(at, label):
    """Value shown in the Loan detail result card for `label`."""
    import re
    for m in at.markdown:
        hit = re.search(rf">{re.escape(label)}</div><div[^>]*>([^<]*)<", str(m.value))
        if hit:
            return hit.group(1)
    raise AssertionError(label)


def _orig_row(**kw):
    base = {"deal": "D1", "cik": 1, "asset": "10", "name": "111 River Street", "orig_rate": 0.0465, "orig_term": 60.0,
            "mat": pd.Timestamp("2027-02-06"), "orig_date": pd.NaT, "first_pay": pd.NaT}
    return {**base, **kw}


def test_orig_date_backfill_order():
    """Fix 38: sibling piece first, then another filing, then maturity minus term; each labeled estimated."""
    from rgr import normalize as nz
    d = pd.DataFrame([_orig_row(), _orig_row(deal="D2", cik=2, asset="3", orig_date=pd.Timestamp("2022-01-20")),
                      _orig_row(name="Other Plaza", asset="11", cik=1), _orig_row(name="Third Tower", asset="12")])
    prior = pd.Series([pd.Timestamp("2021-05-01")], index=pd.MultiIndex.from_tuples([(1, "11")]))
    out = nz.backfill_orig_date(d, prior)
    assert out.orig_date.tolist() == [pd.Timestamp("2022-01-20"), pd.Timestamp("2022-01-20"), pd.Timestamp("2021-05-01"), pd.Timestamp("2022-02-06")]
    assert out.orig_date_source.tolist() == ["estimated: from another piece of the same loan", "reported",
                                             "estimated: from another filing for the same loan (same filer, asset number)",
                                             "estimated: maturity minus original term"]


def test_orig_estimate_never_after_first_payment():
    """SSA Austin shape: maturity minus term lands after the first payment, so first payment minus a month is used."""
    from rgr import normalize as nz
    d = pd.DataFrame([_orig_row(name="SSA Austin", mat=pd.Timestamp("2034-06-06"), orig_term=120.0, first_pay=pd.Timestamp("2021-08-01"))])
    out = nz.backfill_orig_date(d)
    assert out.orig_date[0] == pd.Timestamp("2021-07-01") and out.orig_date_source[0].startswith("estimated: first payment")


def test_payments_made_not_nan_without_first_pay_or_orig_date():
    """Fix 38: line 155 used first_pay, else orig_date + 1 month; with both blank an amortizing loan got NaN payments."""
    from rgr import normalize as nz
    d = pd.DataFrame([_orig_row(name="Amortizer", amort_term=360.0, io_term=0.0, bal=10e6, rate=0.05, act360=True,
                                pi_monthly=np.nan, report_end=pd.Timestamp("2026-11-30"))])
    out = nz.payment_terms(nz.backfill_orig_date(d))
    assert out.payments_made.notna().all() and out.amort_left.notna().all() and out.payments_made[0] == 57


def test_111_river_street_detail_rows():
    """Fix 37 and 38 on 111 River Street: public original vs estimated whole original; origination date estimated."""
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    r = pd.read_parquet("data/processed/results_latest.parquet")
    x = r[r.name.fillna("").str.contains("111 River Street")].iloc[0]
    at.session_state["loan_id"] = x.loan_id
    at = at.switch_page("pages/2_Loan_detail.py").run()
    assert not at.exception
    panel = next(d.value for d in at.dataframe if "Field" in d.value.columns).set_index("Field")
    assert panel.loc["Original balance, public pieces"].iloc[0] == "$77.5M"
    assert panel.loc["Original whole loan (estimated)"].iloc[0] == "$153.8M"
    assert panel.loc["Origination date"].iloc[0] == "2022-01-21 (estimated)"  # its 3 sibling pieces report 2022-01-21
    assert abs(x.gap_pct_proj - 0.319) < 0.0005
    assert "Original whole-loan balance" not in panel.index
