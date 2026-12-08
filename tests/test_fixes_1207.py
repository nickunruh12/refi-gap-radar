"""Fix round 2026-12-07 (FIXES_2026-12-07.md): break-even n/a, all-in override, sizing tiers, no-debt wording."""
import numpy as np
import pandas as pd
import pytest

from rgr import engine, private, refi, terms

ASOF = "2026-12-01"
PARK = "BENCHMARK-2019-B9-MORTGAGE-TRUST-1"


@pytest.fixture(scope="module")
def data():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    cal = pd.read_parquet("data/processed/calibration_latest.parquet")
    return r, cal


def test_break_even_na_when_debt_yield_or_ltv_caps(data):
    """Fix 9: 3 Park's debt yield and LTV loans sit far below the balloon, so no rate closes the gap."""
    r, cal = data
    o = refi.run(r[r.loan_id == PARK].reset_index(drop=True), cal, ASOF).iloc[0]
    assert np.isnan(o.be_rate) and o.be_cap == "debt yield and LTV"
    assert refi.break_even_text(o).startswith("n/a")
    assert o.be_note.startswith("No rate closes the gap. Below about 4.9%, debt yield and LTV cap the loan at $45.2M")
    # at the stop rate the DSCR loan equals the cap
    k = engine.io_constant(o.dscr_stop_rate)
    assert abs(o.ncf_at_test / (o.dscr_min * k) - o.be_cap_loan) < 1
    ranked = r[r.bucket == "ranked"]
    assert ranked.be_rate[ranked.be_cap.fillna("") != ""].isna().all()  # stored results: never a break-even when capped


def test_all_in_override_replaces_index_and_spread(data):
    r, cal = data
    x = r[r.loan_id == PARK].reset_index(drop=True)
    o = refi.run(x, cal, ASOF, overrides={"all_in": 0.065, "rate_shift": 0.01}).iloc[0]
    assert abs(o.all_in - 0.075) < 1e-12 and o.all_in_user
    assert "all-in rate set by user" in refi.structure_line(o)
    base = refi.run(x, cal, ASOF, overrides={"all_in": 0.065}).iloc[0]
    assert abs(base.all_in - 0.065) < 1e-12 and base.gap_up100 != base.gap_pct


def test_no_debt_wording():
    assert engine.NO_DEBT == terms.NO_DEBT == "Cash flow can't support any debt"
    m = engine.max_loan(-1.0, -1.0, 1.25, 0.07, 0.08, 0.7, 0.06)
    assert m["binding"] == "Cash flow can't support any debt"


def test_sizing_tiers_kenilworth():
    """Fix 6: Kenilworth, in-place NOI $64,180, reserves $1,800, 6.5%, 30-year: ~$658K, DSCR binds, community bank."""
    loans = pd.read_parquet("data/processed/loans_latest.parquet")
    cal = pd.read_parquet("data/processed/calibration_latest.parquet")
    rec = private.recent_originations(loans, ASOF)
    s = private.size_property("MF", "OH", 64_180, 64_180 - 1_800, None, 0.065, rec, cal)
    assert abs(s["max_loan"] - 658_000) < 1_000 and s["binding"] == "DSCR" and s["tier"] == "bank"
    mid = private.size_property("MF", "OH", 640_000, 620_000, None, 0.065, rec, cal)  # ~ $6.5M: agency small
    assert mid["tier"] == "agency" and mid["hurdles"]["ltv"] == 0.80
    big = private.size_property("MF", "OH", 6_400_000, 6_200_000, None, 0.065, rec, cal)
    assert big["tier"] == "cmbs"
    office = private.size_property("OF", "NY", 1_000_000, 900_000, 12_000_000, 0.07, rec, cal)
    assert office["tier"] == "cmbs" and office["value"] == 12_000_000 and abs(office["ltv_loan"] - office["hurdles"]["ltv"] * 12e6) < 1


def test_reserve_falls_back_to_type_ratio(data):
    """Fix 7: no units / NRA -> type median NCF / NOI, labeled estimated (not $0)."""
    r, _ = data
    amt, label = private.ncf_ratio_reserve("OF", 5_000_000, r)
    assert 0 < amt < 5_000_000 and label.startswith("estimated")


def test_filter_echo_plain_words():
    from rgr.filters import describe
    assert describe({"min_gap_pct": 90.0, "cbsa": "Detroit", "ptypes": ["MF"]}) == [
        "Refi gap at least 90% of the balloon", "Metro contains: Detroit", "Property type: Multifamily"]


def test_csv_summary_headers_and_rounding(data):
    """Fix 25: summary CSV = first line with as-of / basis / filters, glossary headers, whole dollars, % to one decimal."""
    import io

    from rgr import export
    r, _ = data
    k = r[r.bucket == "ranked"].head(200).assign(noi_basis="Flat (stress)")
    raw = export.summary_csv(k, "Refi Gap Radar export. Data as of 2026-12-01. Filters: none.").decode()
    assert raw.splitlines()[0].lstrip('"').startswith("Refi Gap Radar export. Data as of 2026-12-01")
    csv = pd.read_csv(io.StringIO(raw), skiprows=1)
    assert list(csv.columns) == list(export.SUMMARY.values())
    assert (csv["Balloon ($)"] % 1 == 0).all() and (csv["Refi gap ($)"] >= 0).all() and (csv["Surplus ($)"] >= 0).all()
    assert ((csv["Refi gap % of balloon"] * 10).round(6) % 1 == 0).all()
    assert not any("ARD" in c or "rollover" in c.lower() for c in csv.columns)
    full = pd.read_csv(io.BytesIO(export.full_csv(k)))
    assert "f_rollover" not in full and "why_rollover" not in full


BANNED = [r"snapshot", r" ARD\b", r"\bbad rate\b", r"\bhits\b", r"None:", r"Vault", r"outputs/qa", r"\bwent bad\b"]


def _banned(text):
    import re
    return [b for b in BANNED if re.search(b, text, re.IGNORECASE if b in ("snapshot", "Vault") else 0)]


def test_no_banned_words_in_user_facing_text(data):
    """Done means: user-facing text (every page, PDF, CSV headers, stored reason lines) has none of the banned words."""
    import io

    from pypdf import PdfReader
    from streamlit.testing.v1 import AppTest

    from rgr import export
    pages = ["Home.py", "pages/1_Screen.py", "pages/2_Loan_detail.py", "pages/3_CMBS_market_view.py", "pages/4_Private_loan.py",
             "pages/5_Backtest.py", "pages/6_Methods_and_sources.py"]
    for page in pages:
        at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
        if page != "Home.py":
            at.switch_page(page).run()
        parts = [str(e.value) for kind in ("title", "header", "subheader", "markdown", "caption", "info", "warning", "error")
                 for e in getattr(at, kind)]
        parts += [str(w.label) for kind in ("button", "selectbox", "multiselect", "text_input", "number_input", "slider",
                                             "checkbox", "radio", "date_input") for w in getattr(at, kind)]
        parts += [" ".join(map(str, d.value.columns)) for d in at.dataframe]
        assert not _banned(" ".join(parts)), (page, _banned(" ".join(parts)))
    r, _ = data
    rows = r[(r.bucket == "ranked") & (r.test_basis == "ARD")].head(20)
    for x in rows.to_dict("records"):
        text = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(export.loan_pdf(x, "2026-12-01"))).pages)
        assert not _banned(text), _banned(text)
    assert not _banned(export.summary_csv(rows.assign(noi_basis="Flat"), "meta").decode().splitlines()[1])
    for c in ["bucket_reason", "why_hidden_stress", "why_stale_value", "why_refi_gap", "why_noi_at_risk", "why_step_up", "be_note"]:
        assert not _banned(" ".join(r[c].dropna().astype(str).unique())), c


def _at():
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file("../app/Home.py", default_timeout=60).run()


def test_loan_detail_all_in_box_changes_result():
    """Fix 24e on Loan detail: typing an all-in rate replaces index + spread and moves the result."""
    from test_app_pages import card
    at = _at()
    at.session_state["loan_id"] = PARK
    at.switch_page("pages/2_Loan_detail.py").run()
    before = card(at, "Max new loan")
    next(n for n in at.number_input if n.label == "All-in rate (%)").set_value(6.5).run()
    assert not at.exception, at.exception
    assert at.header[0].value == "Results - User Override Scenario"
    assert card(at, "Max new loan") != before
    comp = next(t for t in at.table).value
    row = comp[comp[""] == "All-in rate"].iloc[0]
    assert row["User Override Scenario"] == "6.50%" and row["Default"] != "6.50%"


def test_market_filter_and_flag_chips():
    """Fix 18 / 19: market and type filters and every flag chip, including a combination with no loans left."""
    r, _ = pd.read_parquet("data/processed/results_latest.parquet"), None
    k = r[r.bucket == "ranked"]
    mkt = k.cbsa_title.value_counts().index[1]
    at = _at()
    at.switch_page("pages/3_CMBS_market_view.py").run()
    next(s for s in at.selectbox if s.label == "Market (metro)").set_value(mkt).run()
    assert not at.exception, at.exception
    n = int(((k.cbsa_title == mkt) & (k.test_date <= pd.Timestamp("2036-12-01"))).sum())
    assert any(str(c.value).startswith(f"{n:,} loans") for c in at.caption)
    at.multiselect[0].select("LO").run()
    at.pills[0].set_value(["Hidden stress", "Stale value", "NOI at risk", "Refi gap"]).run()
    assert not at.exception, at.exception
    at.multiselect[0].select("SS").run()
    at.pills[0].set_value(["Hidden stress"]).run()
    assert not at.exception, at.exception
    # Screen: market narrows the table and is echoed in the filters line
    at = _at()
    at.switch_page("pages/1_Screen.py").run()
    next(s for s in at.sidebar.selectbox if s.label == "Market (metro)").set_value(mkt).run()
    assert not at.exception, at.exception
    assert [mt.value for mt in at.metric if mt.label == "Loans"] == [f"{(k.cbsa_title == mkt).sum():,}"]
    assert len(at.dataframe) >= 3


def test_no_banned_words_after_interaction(data):
    """Banned words also absent after opening an anticipated-repayment-date loan with an override, and after Private runs."""
    import re
    r, _ = data
    ard = r[(r.bucket == "ranked") & (r.test_basis == "ARD")].loan_id.iloc[0]

    def everything(at):
        parts = [str(e.value) for kind in ("title", "header", "subheader", "markdown", "caption", "info", "warning", "error")
                 for e in getattr(at, kind)]
        parts += [f"{m.label} {m.value}" for m in at.metric] + [t.value.to_string() for t in at.table]
        parts += [e.label for e in at.expander]
        parts += [f"{w.label} {getattr(w, 'help', '') or ''}" for kind in ("button", "selectbox", "multiselect", "text_input",
                  "number_input", "slider", "checkbox", "radio", "date_input") for w in getattr(at, kind)]
        for d in at.dataframe:
            v = d.value
            parts.append(" ".join(map(str, v.columns)))
            parts += [v[c].astype(str).str.cat(sep=" ") for c in v.columns if c not in ("Property", "Tenant", "Deal(s)", "City")]
        return " ".join(parts)

    at = _at()
    at.session_state["loan_id"] = ard
    at.switch_page("pages/2_Loan_detail.py").run()
    next(n for n in at.number_input if n.label == "Min DSCR (x)").set_value(1.4).run()
    assert not at.exception and not _banned(everything(at)), _banned(everything(at))
    from test_app_pages import _private
    a1 = _private(_at(), ptype="OF", **{"Zip code": "10001", "Origination date": "2019-06-01", "Maturity date": "2029-06-01",
                  "Current balance ($)": "50,000,000", "Coupon (%)": "4.5", "Interest-only months (original)": "120",
                  "Amortization months (0 = full interest-only)": "0", "Annual NOI ($)": "4,000,000", "NRA (SF)": "200,000"})
    a2 = _private(_at(), ptype="MF", **{"Zip code": "44108", "State (two letters)": "OH", "Annual NOI ($)": "64,180", "Units / rooms": "6"})
    for a in (a1, a2):
        txt = everything(a)
        assert not _banned(txt), _banned(txt)
        assert not re.search(r"rollover", txt, re.IGNORECASE)
