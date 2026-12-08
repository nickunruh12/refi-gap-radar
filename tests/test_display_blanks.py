"""Display fixes (Nick, 2026-12-06): blank cells never show 'None' or 'nan'; a DSCR below 1.00 that rounds to 1.00 shows '<1.00x'."""
import io

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from rgr import export, flags


def test_dscr_format():
    assert flags.fmt_x(0.997) == "<1.00x" and flags.fmt_x(0.9949) == "0.99x" and flags.fmt_x(1.0) == "1.00x"
    assert flags.fmt_x(1.004) == "1.00x" and flags.fmt_x(np.nan) == "not found"
    assert list(flags.fmt_x(pd.Series([0.997, 1.234]))) == ["<1.00x", "1.23x"]


def test_crotona_post_io_reads_below_one():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    x = r[r.name.str.contains("2481 Crotona", na=False)].iloc[0]
    assert 0.995 <= x.dscr_post_io < 1.0
    assert x.why_hidden_stress == "DSCR 1.14x on today's interest-only payment, <1.00x once amortization starts on 2028-02"
    assert "DSCR falls from 1.14x to <1.00x" in x.why_step_up


def test_amf_portfolio_blank_city_state():
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.switch_page("pages/1_Screen.py").run()
    df = at.dataframe[0].value
    row = df[df.Property.str.contains("AMF Portfolio", na=False)]
    assert len(row) == 1 and row.City.iloc[0] == "Multiple" and row.State.iloc[0] == "Multiple"  # multi-state portfolio (fix 26)
    import sys
    sys.path.insert(0, "../app")
    import ui
    styled = ui.blank(pd.DataFrame({"City": pd.Series([None, "Austin"], dtype="str")})).to_html()
    assert "None" not in styled and "nan" not in styled


def test_csv_and_detail_line_blank():
    r = pd.read_parquet("data/processed/results_latest.parquet")
    amf = r[r.name.str.contains("AMF Portfolio", na=False)]
    csv = pd.read_csv(io.BytesIO(export.to_csv(amf)), dtype=str, keep_default_na=False)
    assert csv.city.iloc[0] == "Multiple" and csv.state.iloc[0] == "Multiple"
    at = AppTest.from_file("../app/Home.py", default_timeout=60).run()
    at.session_state["loan_id"] = amf.loan_id.iloc[0]
    at.switch_page("pages/2_Loan_detail.py").run()
    line = next(str(m.value) for m in at.markdown if str(m.value).startswith("**AMF Portfolio (portfolio, "))
    assert "nan" not in line and "None" not in line
