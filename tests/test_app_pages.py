"""Stage 4 gate: every page opens without exceptions, shows the as-of date and disclaimer, and renders in < 3 s cached."""
import time

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["pages/1_Screen.py", "pages/2_Loan_detail.py", "pages/3_Market_view.py", "pages/4_Private_loan.py",
         "pages/5_Backtest.py", "pages/6_Methods_and_sources.py", "pages/7_Tenant_rollover.py"]


def _app():
    return AppTest.from_file("../app/Home.py", default_timeout=60)


def _text(at):
    return " ".join(str(c.value) for c in at.caption) + " ".join(str(c.value) for c in at.markdown)


def test_home():
    at = _app().run()
    assert not at.exception
    assert "2026-12-01" in _text(at) and "not a quote or investment advice" in _text(at)


@pytest.mark.parametrize("page", PAGES)
def test_page_opens_fast(page):
    at = _app().run()
    at.switch_page(page).run()
    assert not at.exception, at.exception
    txt = _text(at)
    assert "Data as of 2026-12-01" in txt and "not a quote or investment advice" in txt
    t0 = time.perf_counter()
    at.run()  # cached data: this is the timing that matters
    elapsed = time.perf_counter() - t0
    assert not at.exception
    assert elapsed < 3.0, f"{page} took {elapsed:.2f}s"


def test_screen_defaults_show_everything():
    at = _app().run()
    at.switch_page("pages/1_Screen.py").run()
    loans = [mt.value for mt in at.metric if mt.label == "Loans"]
    r = pd.read_parquet("data/processed/results_latest.parquet")
    assert loans == [f"{(r.bucket == 'ranked').sum():,}"]
    assert len(at.dataframe[1].value) == (r.bucket == "distressed").sum()  # distressed tab


def _metric(at, label):
    return next(mt.value for mt in at.metric if mt.label == label)


def test_loan_detail_override_changes_result():
    at = _app().run()
    r = pd.read_parquet("data/processed/results_latest.parquet")
    at.session_state["loan_id"] = r[(r.bucket == "ranked") & (r.binding == "DSCR") & (r.max_loan > 0) & (r.gap > 0)].loan_id.iloc[0]
    at.switch_page("pages/2_Loan_detail.py").run()
    before = card(at, "Max new loan")
    assert at.header[0].value == "Results - Default Scenario Shown"  # untouched widgets = no overrides
    dscr = next(n for n in at.number_input if n.label == "Min DSCR (x)")
    dscr.set_value(1.0).run()
    assert not at.exception
    assert card(at, "Max new loan") != before
    assert at.header[0].value == "Results - User Override Scenario Shown" and "Min DSCR" in str(at.markdown[1].value)


def test_private_loan_manual_entry_runs():
    at = _app().run()
    at.switch_page("pages/4_Private_loan.py").run()
    at.selectbox[0].set_value("OF")
    ti = {t.label: t for t in at.text_input}
    ti["Zip code"].set_value("10001")
    di = {d.label: d for d in at.date_input}
    di["Origination date"].set_value("2019-06-01")
    di["Maturity date"].set_value("2029-06-01")
    ni = {n.label: n for n in at.number_input}
    ni["Current balance ($)"].set_value(50_000_000.0)
    ni["Coupon (%)"].set_value(4.5)
    ni["Interest-only months (original)"].set_value(120.0)
    ni["Annual NOI ($)"].set_value(4_000_000.0)
    ni["NRA (SF)"].set_value(200_000.0)
    at.run()
    for cb in at.checkbox:
        cb.check()
    at.run()
    run_btn = next(b for b in at.button if b.label == "Run refi test")
    run_btn.click().run()
    assert not at.exception, at.exception
    assert _metric(at, "Payoff at test date") == "$50.0M"
    assert any("Peers:" in str(md.value) for md in at.markdown)


def test_bucket_tabs_readable_headers_and_money_in_millions():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    import ui
    r = pd.read_parquet("data/processed/results_latest.parquet")
    for bucket in ["distressed", "insufficient data"]:
        rows = r[r.bucket == bucket]
        t = ui.bucket_table(rows)
        assert list(t.columns) == ["Property", "City", "State", "Type", "Test date", "Balance ($M)", "Deal(s)", "Reason"]
        assert t["Balance ($M)"].max() == round(rows.whole_bal.max() / 1e6, 2)
        assert "None" not in ui.blank(t).to_html()


def test_bucket_tabs_follow_filters_except_flags_and_bands():
    from rgr.filters import BUCKET_SKIP, apply_filters, bucket_filters
    f = {"ptypes": ["OF"], "states": ["NY"], "flags": ["Hidden stress"], "bands": ["over 25%"]}
    assert bucket_filters(f) == {"ptypes": ["OF"], "states": ["NY"]} and set(BUCKET_SKIP) == {"flags", "bands"}
    r = pd.read_parquet("data/processed/results_latest.parquet")
    d = r[r.bucket == "distressed"]
    kept = apply_filters(d, bucket_filters(f))
    assert len(kept) == ((d.ptype == "OF") & (d.state == "NY")).sum() > 0
    at = _app().run()
    at.switch_page("pages/1_Screen.py").run()
    at.sidebar.multiselect[0].select("OF").run()
    assert len(at.dataframe[1].value) == (d.ptype == "OF").sum()
    assert len(at.dataframe[2].value) == ((r.bucket == "insufficient data") & (r.ptype == "OF")).sum()


def card(at, label):
    """Value shown in the Loan detail result card for `label`."""
    import re
    for m in at.markdown:
        hit = re.search(rf">{re.escape(label)}</div><div[^>]*>([^<]*)<", str(m.value))
        if hit:
            return hit.group(1)
    raise AssertionError(label)
