"""Cases 27 to 31 in HAND_WORKED.md. Amounts are integer paise."""
import pytest

from taxstudy.costs import buy, sell

LAKH = 10_000_000


@pytest.mark.parametrize("side, value, volatility, stt, other", [
    (buy, LAKH, 0, 10_000, 6_874),
    (sell, LAKH, 0, 10_000, 7_374),
    (buy, LAKH, 0.02, 10_000, 8_288),
    (sell, 200 * LAKH, 0.02, 2_000_000, 5_076_810),
])
def test_charges(side, value, volatility, stt, other):
    assert side(value, volatility) == (stt, other)


def test_29_round_trip_matches_the_registered_figure():
    assert sum(buy(LAKH, 0)) + sum(sell(LAKH, 0)) - 2_000 == 32_248


@pytest.mark.parametrize("value, volatility", [(0, 0.02), (-1, 0.02), (1.5, 0.02), (100, -0.01), (100, float("nan"))])
def test_rejects_bad_orders(value, volatility):
    for side in (buy, sell):
        with pytest.raises(ValueError):
            side(value, volatility)
