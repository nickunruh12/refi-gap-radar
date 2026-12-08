"""Fix list round 2 (2026-12-07 late): money format, heatmap weights, default loan, stale value with negative NOI."""
import pandas as pd

from rgr import terms


def test_money_format():
    m = terms.money
    assert [m(661_000), m(64_180), m(-100_000), m(-1_260_000), m(155_194_721), m(0), m(999_700), m(float("nan"))] == \
        ["$661K", "$64K", "-$100K", "-$1.3M", "$155.2M", "$0", "$1.0M", "not found"]


def test_stale_value_negative_noi_reads_na():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    neg = r[(r.noi_test <= 0) & r.f_stale_value]
    assert len(neg) and neg.why_stale_value.str.startswith("Implied value n/a (NOI is negative)").all()
    assert not r.why_noi_at_risk.str.contains("SF share", regex=False).any()


def test_no_debt_yield_test_does_not_zero_the_loan():
    """Agency structure (no debt-yield test) and a 0% debt-yield override must size on DSCR / LTV, not $0."""
    from rgr import refi
    r = pd.read_parquet("data/processed/results_latest.parquet"); cal = pd.read_parquet("data/processed/calibration_latest.parquet")
    mf = r[(r.bucket == "ranked") & (r.ptype == "MF") & (r.noi_test > 0)].head(20).reset_index(drop=True)
    a = refi.run(mf, cal, "2026-12-01", "Agency 10-year fixed (multifamily)")
    assert (a.max_loan > 0).all() and not (a.binding == "Debt yield").any() and a.dy_loan.isna().all()
    b = refi.run(mf, cal, "2026-12-01", overrides={"dy_min": float("nan")})
    assert (b.max_loan >= refi.run(mf, cal, "2026-12-01").max_loan - 1e-6).all()


def _field(v, page="3"):
    return {"value": v, "document": "Kenilworth OM.pdf", "page": page, "quote": str(v)}


KENILWORTH = {"property_type": _field("MF"), "zip": _field("44108"), "state": _field("OH"), "units": _field("6"), "nra_sf": _field("4770"),
              "noi_candidates": [
                  {"kind": "Year 1 pro forma", "amount": "81217", "months_covered": "12", "period_end": "", "document": "Kenilworth OM.pdf",
                   "page": "22", "quote": "Net Operating Income 81,217"},
                  {"kind": "In-place (rent roll annualized)", "amount": "64180", "months_covered": "12", "period_end": "",
                   "document": "Kenilworth OM.pdf", "page": "22", "quote": "Net Operating Income 64,180"}],
              "tenants": [], "alternatives": []}


def _kenilworth():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.session_state["ex"] = KENILWORTH
    at.switch_page("pages/4_Private_loan.py").run()
    next(c for c in at.checkbox if c.label == "I've reviewed the extracted values").check()
    next(b for b in at.button if b.label == "Run refi test").click().run()
    assert not at.exception, at.exception
    return at


def _metric(at, label):
    return next(mt.value for mt in at.metric if mt.label == label)


def test_noi_selector_lists_every_noi_and_reruns():
    """Fix 30: both NOIs offered with document and page; default in-place over pro forma; switching re-runs."""
    at = _kenilworth()
    radio = next(r for r in at.radio if r.label.startswith("NOI basis"))
    assert radio.value == 0 and list(radio.options) == ["In-place (rent roll annualized): $64,180, Kenilworth OM.pdf p.22", "Year 1 pro forma: $81,217, Kenilworth OM.pdf p.22"]
    today = _metric(at, "Max loan today")
    radio.set_value(1).run()
    assert any("accept the Year 1 pro forma" in str(e.value) for e in at.error)  # pro forma needs explicit acceptance
    next(c for c in at.checkbox if c.label.startswith("I accept a Year 1 pro forma")).check().run()
    assert not at.exception and _metric(at, "Max loan today") != today
    assert any("Year 1 pro forma" in c for c in at.table[0].value.Value)


def test_sizing_structure_overrides_kenilworth():
    """Fix 32 / 32b: bank default 5-year fixed / 30-year; 10-year fixed ~ $661K; 3-year floating bridge differs; Reset restores."""
    at = _kenilworth()
    assert _metric(at, "Max loan today") == "$673K" and _metric(at, "Lender tier (today)") == "Community bank"
    a = at.table[0].value.set_index("Assumption")
    assert a.loc["Structure", "Value"] == "5-year fixed" and a.loc["Amortization", "Value"] == "30-year amortization"
    assert a.loc["Min DSCR", "Value"] == "1.25x" and a.loc["Min debt yield", "Value"] == "not tested"
    s = lambda: next(x for x in at.selectbox if x.label == "New-loan structure")
    s().set_value("10-year fixed").run()
    assert _metric(at, "Max loan today") == "$661K" and at.header[0].value == "Sizing mode - User Override Scenario"
    assert any(t.value.columns.tolist() == ["", "Default", "User Override Scenario"] for t in at.table)
    s().set_value("3-year floating bridge (IO)").run()  # fix 33a / 33b: IO structure sizes IO, on bridge terms
    assert not at.exception and _metric(at, "Max loan today") == "$693K"
    assert next(x for x in at.selectbox if x.label == "Amortization").value == "full interest-only"
    assert _metric(at, "Lender tier (today)") == "Bridge lender"
    a = next(t.value for t in at.table if "Assumption" in t.value.columns).set_index("Assumption")
    assert a.loc["Lender tier", "Value"] == "Bridge lender" and "Piccard" in a.loc["Max LTV", "Source"]
    assert "SOFR" in a.loc["Rate build", "Source"] and "conduit calibration" in a.loc["Min DSCR", "Source"]
    s().set_value("10-year fixed").run()  # leaving the IO structure puts amortization back to 30-year
    assert next(x for x in at.selectbox if x.label == "Amortization").value == "amortizing (30-year)"
    assert _metric(at, "Max loan today") == "$661K" and _metric(at, "Lender tier (today)") == "Community bank"
    next(b for b in at.button if b.label == "Reset to defaults").click().run()
    assert _metric(at, "Max loan today") == "$673K" and at.header[0].value == "Sizing mode - Default Scenario"


def test_private_refi_mode_overrides():
    """Fix 32b in refi-test mode: structure and DSCR overrides change the result and show Default vs User Override."""
    import sys
    sys.path.insert(0, "tests")
    from test_app_pages import _app, _private
    at = _private(_app().run(), ptype="OF", **{"Zip code": "10001", "Origination date": "2019-06-01", "Maturity date": "2029-06-01",
                  "Current balance ($)": "50,000,000", "Coupon (%)": "4.5", "Interest-only months (original)": "120",
                  "Amortization months (0 = full interest-only)": "0", "Annual NOI ($)": "4,000,000", "NRA (SF)": "200,000"})
    before = _metric(at, "Max new loan")
    assert at.header[0].value == "Result - Default Scenario"
    assert "Rate build" in at.table[0].value.Assumption.tolist()
    next(x for x in at.selectbox if x.label == "New-loan structure").set_value("5-year fixed").run()
    next(n for n in at.number_input if n.label == "Min DSCR (x)").set_value(1.5).run()
    assert not at.exception, at.exception
    assert at.header[0].value == "Result - User Override Scenario" and _metric(at, "Max new loan") != before
    comp = next(t.value for t in at.table if "User Override Scenario" in t.value.columns)
    assert comp.set_index("").loc["Min DSCR", "User Override Scenario"] == "1.50x"


def test_sizing_sources_cite_value_used():
    """Fix 33c: bank sizing cites the 1.45% assumption and bank practice, not the conduit calibration; one index label."""
    at = _kenilworth()
    a = at.table[0].value.set_index("Assumption")
    assert "Northmarq" in a.loc["Rate build", "Source"] and "calibrated" not in a.loc["Rate build", "Source"]
    assert "5-year forward Treasury" in a.loc["Rate build", "Value"]
    assert "bank practice" in a.loc["Min DSCR", "Source"] and "bank practice" in a.loc["Max LTV", "Source"]
    assert a.loc["Min debt yield", "Value"] == "not tested" and "calibrated" not in a.loc["Min debt yield", "Source"]
    assert any("5-year forward Treasury" in str(mk.value) for mk in at.markdown if str(mk.value).startswith("**New loan"))


def test_home_numbers_first_and_heatmap_gray():
    """Fix 33e: Home metric label plain, NOI toggle in the sidebar, as-of / basis / scope in one line. 33d: n<10 boxes gray."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    assert not at.exception
    assert [mt.label for mt in at.metric][:2] == ["Loans ranked", "With a refi gap"]
    assert any(r.label == "NOI basis" for r in at.sidebar.radio)
    line = [c.value for c in at.main.caption if c.value.startswith("Data as of 2026-12-01.")]
    assert len(line) == 1 and "NOI basis" in line[0] and "Public CMBS conduit loans" in line[0]
    at.switch_page("pages/3_CMBS_market_view.py").run()
    assert not at.exception
    import base64
    import json

    import numpy as np

    def arr(z):  # plotly ships numpy arrays as {"dtype", "bdata", "shape"}
        if isinstance(z, dict):
            a = np.frombuffer(base64.b64decode(z["bdata"]), dtype=z["dtype"])
            return a.reshape([int(x) for x in str(z["shape"]).split(",")]) if "shape" in z else a
        return np.asarray(z, float)
    light, dark, gray = json.loads(at.get("plotly_chart")[1].proto.spec)["data"]
    zl, zd, zg = arr(light["z"]), arr(dark["z"]), arr(gray["z"])
    has = [~np.isnan(z) for z in (zl, zd, zg)]
    assert (sum(h.astype(int) for h in has) <= 1).all()  # a box is light, dark or gray, never two
    assert all(h.any() for h in has)
    # fix 35: white labels on dark boxes only; thin boxes read "37%*" (no "n<10"), and their footnote is on the page
    assert dark["textfont"]["color"] == "#FFFFFF" and light["textfont"]["color"] != "#FFFFFF"
    assert zd[has[1]].min() > zl[has[0]].max() - 1e-9  # every dark box sits above every light box on the scale
    tg = np.asarray(gray["text"]).astype(str)
    assert (np.char.endswith(tg, "%*") == has[2]).all() and not any("n<10" in x for x in tg.ravel())
    assert any("* 5-9 loans" in c.value for c in at.caption)
    # fix 35: NOI toggle in the sidebar, one caption line under the title
    assert any(r.label == "NOI basis" for r in at.sidebar.radio) and not any(r.label == "NOI basis" for r in at.main.radio)
    line = [c.value for c in at.main.caption if c.value.startswith("Data as of 2026-12-01.")]
    assert len(line) == 1 and "NOI basis" in line[0] and "Public CMBS conduit loans" in line[0]


def test_coops_excluded_by_name():
    """Fix 34a: co-ops filed as MF are excluded like code CH."""
    from rgr import normalize as nz
    for label in ("latest", "2023"):
        r = pd.read_parquet(f"data/processed/results_{label}.parquet")
        assert not nz.is_coop_name(r[r.bucket == "ranked"]).any()
    names = pd.DataFrame({"name": ["RIVER HOUSE COOP", "360 East 72nd Street Co-op", "Southgate Owners Corp", "Cooper Square"]})
    assert nz.is_coop_name(names).tolist() == [True, True, True, False]


def test_property_type_inferred_from_rent_roll():
    """Fix 34b: no sentence names the type -> MF inferred from the unit count, labeled; a named type is kept."""
    from rgr import ai
    blank = {"value": None, "document": None, "page": None, "quote": None}
    units = [{"field": "units", "value": "6", "document": "OM.pdf", "page": "3", "quote": "Total 6 units"}]
    ex = ai._by_field({"fields": list(units), "tenants": []})
    assert ex["property_type"]["value"] == "MF" and ex["property_type"]["quote"].startswith(ai.INFERRED) and ex["property_type"]["page"] == "3"
    named = ai._by_field({"fields": [*units, {"field": "property_type", "value": "RT", "document": "OM.pdf", "page": "4",
                                                     "quote": "a retail center"}]})
    assert named["property_type"]["value"] == "RT"
    shop = ai._by_field({"fields": list(units), "tenants": [{"name": "Shop", "sf": "2000"}]})
    assert shop["property_type"] == blank  # commercial tenants: no guess
    import copy
    at_ex = copy.deepcopy(KENILWORTH)
    at_ex["property_type"] = ex["property_type"]
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.session_state["ex"] = at_ex
    at.switch_page("pages/4_Private_loan.py").run()
    assert not at.exception
    assert any(c.value.startswith("Inferred from rent roll") for c in at.caption)


def test_screen_query_runs_on_enter(monkeypatch):
    """Fix 34c: a second question typed and submitted with Enter re-runs, like Apply."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.switch_page("pages/1_Screen.py").run()
    box = lambda: next(t for t in at.text_input if t.label == "Ask in plain English")
    box().input("office loans in New York").run()  # Enter = value change
    first = [w.value for w in at.warning] + [i.value for i in at.info]
    assert first, "the question ran"  # no key here: a clear 'not configured' message, or filters if a key is set
    box().input("multifamily loans with hidden stress").run()
    assert not at.exception and ([w.value for w in at.warning] + [i.value for i in at.info])
    next(b for b in at.button if b.label == "Apply").click().run()
    assert not at.exception and ([w.value for w in at.warning] + [i.value for i in at.info])
