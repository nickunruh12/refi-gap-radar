"""Stage 4 logic tests: filters, private path == public path, cohort ladder, PDF export, AI calls (fake client)."""
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from rgr import ai, cohort, export, filters, flags, private, refi

ASOF = "2026-12-01"


@pytest.fixture(scope="module")
def res():
    return pd.read_parquet("data/processed/results_latest.parquet")


@pytest.fixture(scope="module")
def cal():
    return pd.read_parquet("data/processed/calibration_latest.parquet")


def test_filters_narrow_and_empty_is_noop(res):
    assert len(filters.apply_filters(res, {})) == len(res)
    f = {"ptypes": ["OF"], "states": ["ny"], "test_from": "2027-01", "test_to": "2028-12", "flags": ["Refi gap"], "min_gap_pct": 10}
    out = filters.apply_filters(res, f)
    assert len(out) > 0
    assert set(out.ptype) == {"OF"} and set(out.state) == {"NY"}
    assert out.test_date.min() >= pd.Timestamp("2027-01-01") and out.test_date.max() <= pd.Timestamp("2028-12-31")
    assert out.f_refi_gap.all() and (out.gap_pct >= 0.10).all()


def _public_case(res, amortizing):
    loans = pd.read_parquet("data/processed/loans_latest.parquet")[["loan_id", "first_pay", "report_end"]]
    c = res[(res.bucket == "ranked") & (res.structure == "WL") & (res.n_rows == 1) & res.ard.isna() & (res.rate_type == "fixed")
            & res.noi_source.str.startswith("reported") & (res.balloon > 0)]
    c = c[(c.amort_term > 0) & (c.io_term < c.orig_term)] if amortizing else c[c.io_full]
    return c.iloc[0].to_dict() | loans.set_index("loan_id").loc[c.iloc[0].loan_id].to_dict()


@pytest.mark.parametrize("amortizing", [False, True])
def test_private_path_matches_public(res, cal, amortizing):
    r = _public_case(res, amortizing)
    f = {"ptype": r["ptype"], "zip": r["zip"], "state": r["state"], "orig_date": r["orig_date"], "mat": r["mat"],
         "orig_term": r["orig_term"], "io_term": r["io_term"], "amort_term": r["amort_term"], "rate": r["rate"],
         "rate_type": "fixed", "cur_bal": r["whole_bal"], "bal_date": r["report_end"], "first_pay": r["first_pay"],
         "noi": r["noi_test"], "reserves": r["noi_test"] - r["ncf_test"]}
    d = private.build_loan(f, ASOF)
    assert d.balloon.iloc[0] == pytest.approx(r["balloon"], abs=1.0)
    out = refi.run(d, cal, ASOF).iloc[0]
    assert out.gap == pytest.approx(r["gap"], abs=1.0)
    assert out.binding == r["binding"]


def test_private_other_debt_and_reserves():
    f = {"ptype": "OF", "zip": "10001", "orig_date": "2019-06-01", "mat": "2029-06-01", "io_term": 120, "amort_term": 0,
         "rate": 0.045, "rate_type": "fixed", "cur_bal": 50e6, "noi": 5e6, "other_debt": 5e6}
    f["reserves"], label = private.default_reserve("OF", nra=200_000)
    assert f["reserves"] == pytest.approx(70_000) and "0.35" in label
    d = private.build_loan(f, ASOF)
    assert d.balloon.iloc[0] == pytest.approx(55e6)
    assert d.ncf_test.iloc[0] == pytest.approx(5e6 - 70_000)
    assert private.annualize_t12(900_000, 9) == (1_200_000, 12 / 9)


def test_private_zero_amortization_is_full_io():
    f = {"ptype": "MF", "zip": "10001", "orig_date": "2021-01-01", "mat": "2031-01-01", "io_term": 0, "amort_term": 0,
         "rate": 0.04, "rate_type": "fixed", "cur_bal": 20e6, "noi": 1.5e6}
    assert private.build_loan(f, ASOF).balloon.iloc[0] == pytest.approx(20e6)


def test_schemas_within_api_limits():
    """API caps: 16 union-typed and 24 optional parameters per request (structured-outputs docs)."""
    def walk(s):
        n_union = n_opt = 0
        if isinstance(s, dict):
            props = s.get("properties", {})
            n_opt += len(set(props) - set(s.get("required", [])))
            for v in props.values():
                n_union += isinstance(v.get("type"), list) or "anyOf" in v
            for v in list(props.values()) + ([s["items"]] if "items" in s else []):
                u, o = walk(v); n_union += u; n_opt += o
        return n_union, n_opt
    for schema in (ai.extraction_schema(), ai.filter_tool()["input_schema"]):
        u, o = walk(schema)
        assert u <= 16 and o <= 24, (u, o)


def test_overrides_change_result(res, cal):
    row = res[(res.bucket == "ranked") & (res.gap > 0)].head(1)
    base = refi.run(row, cal, ASOF).iloc[0]
    looser = refi.run(row, cal, ASOF, overrides={"dscr_min": 1.0, "dy_min": 0.05, "ltv_max": 0.9}).iloc[0]
    assert looser.max_loan > base.max_loan and looser.gap < base.gap
    assert refi.run(row, cal, ASOF, overrides={"rate_shift": 0.01}).iloc[0].all_in == pytest.approx(base.all_in + 0.01)
    fl = flags.compute(row, refi.run(row, cal, ASOF, overrides={"dscr_min": 0.5, "dy_min": 0.01, "ltv_max": 2.0}))
    assert not fl.f_refi_gap.iloc[0]


def test_cohort_ladder(res):
    ranked = res[res.bucket == "ranked"]
    loan = ranked.iloc[0].to_dict()
    b = cohort.benchmark(ranked, loan, exclude_id=loan["loan_id"])
    assert b["n"] >= cohort.MIN_N and b["level"]
    assert loan["loan_id"] not in set(b["peers"].loan_id)
    odd = dict(loan, zip="00000", cbsa="none", state="ZZ", orig_date="1990-01-01", rate=0.15)
    assert cohort.benchmark(ranked, odd)["level"] == "type, national"


def test_pdf_is_one_page_for_long_pari_passu_loan(res):
    import io

    from pypdf import PdfReader
    r = res[res.name.str.contains("MGM Grand", case=False, na=False)].iloc[0].to_dict()
    assert len(PdfReader(io.BytesIO(export.loan_pdf(r, ASOF))).pages) == 1


def test_pdf_handles_non_ascii(res):
    r = res[res.bucket == "ranked"].iloc[0].to_dict() | {"name": "Café Résidence – Tower"}
    pdf = export.loan_pdf(r, ASOF)
    assert pdf[:4] == b"%PDF" and len(pdf) > 1000


class FakeClient:
    def __init__(self, content, stop="end_turn"):
        self.kw = None
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self._resp = SimpleNamespace(content=content, stop_reason=stop)

    def _create(self, **kw):
        self.kw = kw
        return self._resp


def test_query_to_filters_tool_call():
    use = SimpleNamespace(type="tool_use", name="set_filters", input={"ptypes": ["OF"], "states": None, "test_from": "2027-01"})
    c = FakeClient([use], "tool_use")
    f, msg = ai.query_to_filters("office loans maturing from Jan 2027", ASOF, client=c)
    assert f == {"ptypes": ["OF"], "test_from": "2027-01"} and msg == "ok"
    assert c.kw["model"] == "claude-sonnet-5-5" and c.kw["tool_choice"] == {"type": "auto"}
    assert c.kw["tools"][0]["strict"] is True and "temperature" not in c.kw


def test_query_drops_null_like_text():
    # seen live 2026-12-03: the model returned deal=" nu ll" instead of null, which would empty the screen
    use = SimpleNamespace(type="tool_use", name="set_filters", input={"ptypes": ["RT"], "deal": " nu ll", "cbsa": "None", "states": ["  "]})
    f, _ = ai.query_to_filters("retail loans", ASOF, client=FakeClient([use], "tool_use"))
    assert f == {"ptypes": ["RT"]}


def test_query_unmappable_changes_nothing():
    c = FakeClient([SimpleNamespace(type="text", text="The screen has no sponsor field.")])
    f, msg = ai.query_to_filters("loans by Blackstone", ASOF, client=c)
    assert f is None and "nothing changed" in msg.lower()


def test_extract_parses_json_and_handles_refusal():
    payload = {"fields": [{"field": "city", "value": "Cleveland", "document": "om.pdf", "page": "1", "quote": "Cleveland, Ohio"},
                          {"field": "zip", "value": "", "document": "", "page": "", "quote": ""}],
               "noi_candidates": [], "tenants": [], "alternatives": []}
    c = FakeClient([SimpleNamespace(type="text", text=json.dumps(payload))])
    out, msg = ai.extract([("t12.csv", b"NOI,100")], client=c)
    assert msg == "ok" and out["name"]["value"] is None and out["zip"]["value"] is None  # missing and blank = not found
    assert out["city"] == {"value": "Cleveland", "document": "om.pdf", "page": "1", "quote": "Cleveland, Ohio"}
    assert set(ai.FIELDS) <= set(out)
    assert c.kw["output_config"]["format"]["type"] == "json_schema"
    out, msg = ai.extract([("t12.csv", b"x")], client=FakeClient([], "refusal"))
    assert out is None and "declined" in msg


def test_no_key_message(monkeypatch):
    monkeypatch.delenv("RGR_ANTHROPIC_KEY", raising=False)
    assert ai.make_client() is None
    assert ai.query_to_filters("x", ASOF) == (None, ai.NOT_CONFIGURED)
