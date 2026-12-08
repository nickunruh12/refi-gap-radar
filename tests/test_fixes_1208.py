"""Fix 40 (12/8 full audit): one test per item, a-x."""
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from rgr import export, flags, private, terms
from rgr import normalize as nz
from rgr.filters import BANDS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import ui

ASOF = "2026-12-01"


@pytest.fixture(scope="module")
def r():
    return pd.read_parquet("data/processed/results_latest.parquet")


def one(r, pat):
    return r[r.name.fillna("").str.contains(pat, regex=False)].iloc[0]


def _app():
    return AppTest.from_file("../app/Home.py", default_timeout=60).run()


# ---------- correctness ----------
def test_a_no_scale_up_without_securitization_data(r):
    """Rogers Embassy Suites: a $50M piece read as $1.1bn from the recent debt service. Now public pieces, kept out of the ranking."""
    rog = one(r, "Rogers (bentonville) Embassy Suites")
    assert rog.bucket == "insufficient data" and "whole loan size not in public data" in rog.bucket_reason
    assert rog.whole_bal == rog.balance_public == 50e6
    ranked = r[r.bucket == "ranked"]
    assert not ranked.whole_bal_method.fillna("").str.contains("recent debt service / piece debt service").any()
    assert not ranked.whole_bal_method.fillna("").str.contains("not in public data").any()  # size-unknown loans are never ranked
    fb = ranked[ranked.whole_bal_method.fillna("").str.contains("sum of public pieces \\(no securitization")]
    assert len(fb) and (fb.whole_bal == fb.balance_public).all()


def test_b_senior_notes_label_and_methods(r):
    at = _app()
    at.session_state["loan_id"] = one(r, "General Motors Building").loan_id
    at.switch_page("pages/2_Loan_detail.py").run()
    assert not at.exception
    assert any("B-notes and mezzanine are excluded" in str(m.value) for m in at.markdown)
    at.switch_page("pages/6_Methods_and_sources.py").run()
    txt = " ".join(str(m.value) for m in at.markdown)
    assert "GM Building counts its $1.47bn of A-notes, not the $830M of B-notes" in txt and "are a floor" in txt


def test_c_split_notes_linked(r):
    """Orlando Office Portfolio: BANK5 2023-5YR1 #5 (filed WL, 6.809%) and BANK 2023-BNK45 #3 (PP, 7.000%) are one loan."""
    orl = r[r.name.eq("Orlando Office Portfolio")]
    assert len(orl) == 1 and orl.n_deals.iloc[0] == 2 and orl.whole_bal.iloc[0] == 135e6
    for name in ("636 11th Ave", "Centre 425 Bellevue", "55 Prospect Street"):
        assert (r.name.fillna("").str.upper() == name.upper()).sum() == 1, name


def test_d_securitization_noi_labeled(r):
    mtn = one(r, "Mountain Industrial Portfolio")
    assert mtn.noi_source == "NOI at securitization (no financials date; loan originated 2026-05-08)"
    ranked = r[r.bucket == "ranked"]
    assert not (ranked.noi_ann.isna() & ranked.noi_source.str.startswith("reported")).any()


def test_e_matured_before_data_date_not_ranked(r):
    assert (r[r.bucket == "ranked"].test_date >= pd.Timestamp(ASOF)).all()
    novo = one(r, "Novo Nordisk HQ")
    assert novo.bucket == "distressed" and novo.bucket_reason.endswith("before the data date; payoff not yet reported")


def test_f_private_amounts_and_checks():
    assert private.parse_amount("182M") == 182e6 and private.parse_amount("$1.2bn") == 1.2e9
    assert private.parse_amount("650K") == 650e3 and private.parse_amount("182,000,000") == 182e6 and private.parse_amount("$1.2 million") == 1.2e6 and private.parse_amount(" ") is None
    with pytest.raises(ValueError):
        private.parse_amount("182 zillion")
    bad = private.input_problems({"coupon": 47.5, "mat": pd.Timestamp("2020-06-01").date(), "orig": pd.Timestamp("2021-01-01").date()}, ASOF)
    assert len(bad) == 3 and "coupon 47.5%" in bad[0] and "already matured" in bad[1] and "after the maturity" in bad[2]
    assert private.input_problems({"coupon": 6.25, "mat": pd.Timestamp("2030-06-01").date(), "orig": pd.Timestamp("2020-06-01").date()}, ASOF) == []


def test_g_allocated_original_amount_replaced(r):
    L = pd.DataFrame({"originalLoanAmount": ["4077000", "50000000"], "reportPeriodEndActualBalanceAmount": ["15100000", "48000000"],
                      "scheduledPrincipalBalanceSecuritizationAmount": ["15100000", "50000000"]})
    amt, src = nz.original_amount(L)
    assert list(amt) == [15.1e6, 50e6] and src[0].startswith("estimated") and src[1] == "reported"
    wal = one(r, "Walgreens - 8706 West Hillsborough")
    assert wal.whole_orig_amt == 15.1e6 and wal.orig_amt_source.startswith("estimated") and wal.orig_amt_est
    assert one(r, "Walmart Neighborhood Market - Prairieville").orig_amt_est  # corrected sibling piece, representative row reads "reported"
    at = _app()
    at.session_state["loan_id"] = wal.loan_id
    at.switch_page("pages/2_Loan_detail.py").run()
    assert not at.exception
    assert any("$15.1M (estimated)" in d.value.to_string() for d in [*at.dataframe, *at.table])


def test_h_original_rate_100x_small():
    L = pd.DataFrame({"originalInterestRatePercentage": ["0.000494", "0.0465", "0.000700"],
                      "reportPeriodInterestRatePercentage": ["0.049355", "0.0465", "0.069"]})
    rate, src = nz.original_rate(L)
    assert np.allclose(rate, [0.049355, 0.0465, 0.07]) and src[0].startswith("estimated") and src[1] == "reported"
    rows = pd.read_parquet("data/interim/latest_rows.parquet", columns=["orig_rate", "name", "group"])
    assert not ((rows.orig_rate > 0) & (rows.orig_rate < 0.005)).any()
    assert rows[rows.name.eq("Vertex Hq")].group.nunique() == 1


def test_i_hidden_stress_on_servicer_debt_service(r):
    """Park West Village: senior notes $187.5M (NCF / 2.60x), but the servicer's debt service ($17.3M) is on all debt:
    DSCR 0.70x, hidden stress. Logan Cargo Park: NCF and debt service from the same filing, 1.24x (servicer 1.24x)."""
    pwv = one(r, "Park West Village")
    assert pwv.whole_bal == 187.5e6 and pwv.f_hidden_stress and abs(pwv.dscr_now - 0.70) < 0.01
    lcp = one(r, "Logan Cargo Park")
    assert not lcp.f_hidden_stress and abs(lcp.dscr_now - lcp.dscr_recent_ncf) < 0.01


# ---------- display ----------
def test_j_stale_value_without_appraisal(r):
    ddd = one(r, "Dallas Design District")
    assert ddd.why_stale_value.endswith("no appraisal at securitization to compare") and "nan" not in ddd.why_stale_value
    assert not r.why_stale_value.fillna("").str.contains("nan").any()


def test_k_no_noi_test_cant_run(r):
    x = r[(r.bucket == "distressed") & r.noi_test.isna()].iloc[0].to_dict()
    assert export.answer_sentence(x).startswith("The refi test can't run: no NOI reported")
    assert export.card_cells(x)[2][:2] == ("Refi gap", "n/a")


def test_l_blank_name():
    assert terms.display_name(None) == "Name not reported" and terms.display_name(float("nan"), 1) == "Name not reported"
    t = ui.labels(pd.DataFrame({"name": [None], "ptype": ["ZZ"], "nprops": [1.0]}))
    assert t.name[0] == "Name not reported" and t.ptype[0] == "Missing"


def test_m_months_singular():
    assert terms.months(1) == "1 month" and terms.months(1.0) == "1 month" and terms.months(24) == "24 months"


def test_n_no_negative_zero():
    assert terms.pct(-0.0001) == "0.0%" and terms.pct(-0.00004, 2) == "0.00%" and terms.pct(-0.012) == "-1.2%"
    assert flags.fmt_x(-0.001) == "0.00x" and ui.p(-0.0002) == "0.0%"


def test_o_one_money_rule():
    assert terms.money(1_104_960_000) == "$1,105.0M" and terms.money(400) == "$0" and terms.money(27_760_000) == "$27.8M"
    assert export._money(1_104_960_000) == "$1,105.0M" and export.max_loan_text(-5) == "$0 (cash flow can't support any debt)"
    html = ui.blank(pd.DataFrame({"Refi gap ($M)": [12.0, 3.25], "Surplus ($M)": [0.0, 1.0]})).to_html()
    assert ">12.0<" in html and ">0.0<" in html and "3.25" not in html


def test_p_counts_with_commas():
    assert ">2,189<" in ui.blank(pd.DataFrame({"Loans flagged": [2189, 10]})).to_html()


def test_q_type_spelled_out(r):
    t = ui.table(r[r.bucket == "ranked"].head(50))
    assert set(t["Type"]) <= set(terms.TYPE_NAMES.values())
    row = r[(r.bucket == "ranked") & r.ptype.eq("OF")].iloc[0].to_dict()
    assert "| Office" in export.loan_rows(row)[0][1]


def test_r_portfolio_label(r):
    multi = r[(r.bucket == "ranked") & (r.nprops > 1)].iloc[0]
    assert ui.table(r[r.loan_id == multi.loan_id])["Property"].iloc[0].endswith(f"(portfolio, {multi.nprops:.0f} properties)")
    assert terms.display_name("Single", 1) == "Single"


def test_s_title_case(r):
    assert terms.tidy_name("ONE NORTH WACKER") == "One North Wacker" and terms.tidy_name("MGM GRAND") == "MGM Grand"
    assert terms.tidy_name("636 11TH AVE") == "636 11th Ave" and terms.tidy_name("COMFORT SUITES - MOAB, UT") == "Comfort Suites - Moab, UT"
    assert [terms.tidy_name(s) for s in ("BUILDING A", "O'HARE CENTER", "MCDONALD'S PLAZA", "MACY'S")] == [
        "Building A", "O'Hare Center", "McDonald's Plaza", "Macy's"]
    assert terms.tidy_name("Rogers (bentonville) Embassy Suites") == "Rogers (bentonville) Embassy Suites"  # mixed case kept
    caps = r.name.dropna()[~r.name.dropna().str.contains("[a-z]")]
    assert len(caps) < 50  # only acronym-only names (VVF, NCDC) stay upper; was 3,938


def test_t_gap_pct_one_decimal(r):
    x = r[(r.bucket == "ranked") & (r.gap > 0) & (r.max_loan > 0)].iloc[0].to_dict()
    assert f"({x['gap_pct'] * 100:.1f}% of the balloon)" in export.answer_sentence(x)


def test_u_no_fully_amortizes_band():
    assert "fully amortizes" not in BANDS


def test_v_clear_question_empties_box():
    at = _app()
    at.session_state["ai_filters"] = {"ptypes": ["OF"]}
    at.session_state["query_text"] = "office loans"
    at.switch_page("pages/1_Screen.py").run()
    next(b for b in at.button if b.label == "Clear question filters").click().run()
    assert not at.exception
    assert next(t for t in at.text_input if t.label == "Ask in plain English").value == ""
    assert not at.session_state["ai_filters"]


def test_w_field_dictionary_noi_fields(r):
    d = pd.read_csv(io.BytesIO(export.field_dictionary(r.head(2).assign(noi_basis="x")))).set_index("Field").Meaning
    assert d["noi_basis"].startswith("NOI basis") and d["noi_source"].startswith("Where the NOI used comes from")


def test_x_tenant_names_cleaned(r):
    assert terms.tidy_tenant("Framestore Commerci , Inc al") == "Framestore Commercial, Inc"
    assert terms.tidy_tenant("( )") is None and terms.tidy_tenant("Acme Inc..") == "Acme Inc."
    for c in ("ten1", "ten2", "ten3"):
        assert not r[c].fillna("").str.contains(r"\(\s*\)|\.\.| ,").any()
