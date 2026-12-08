"""Dollar totals (Nick 2026-12-08): under $1bn in $M to 1 decimal, $1bn and up in $bn to 2 decimals."""
from rgr import terms


def test_total_money():
    assert terms.total_money(454.7e6) == "$454.7M"
    assert terms.total_money(19.95e9) == "$19.95bn"
    assert terms.total_money(90.37e9) == "$90.37bn"
    assert terms.total_money(1_048.5e6) == "$1.05bn"
    assert terms.total_money(999.96e6) == "$1.00bn"  # would print $1,000.0M: switch to bn
    assert terms.total_money(0) == "$0.0M"
