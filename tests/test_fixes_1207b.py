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
