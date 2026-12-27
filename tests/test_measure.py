"""The measures of section 8: cases 47 to 53 in HAND_WORKED.md, and figures worked out a second way.

Wealth numbers are made up, or come from flat prices. Where test seeds are used, a failure never shows a value.
"""
import math
from decimal import Decimal, getcontext

import numpy as np
import pytest

from reference import replay
from taxstudy.core import BUY, SELL, TAX
from taxstudy.measure import (band, beside, gap, guaranteed, outcome, payments, rates, resampled, standard_error,
                              usefulness, verdict, yearly)
from taxstudy.prices import DAY_1, YEAR, Settings, simulate
from taxstudy.run import Case, play, prepare

LAKH = 10_000_000
MAIN = payments(10 * LAKH, 0.01, 10)
NO_NEW = payments(10 * LAKH, 0, 10)


@pytest.mark.parametrize("caution, expected", [(2, 1.333333), (3, 1.264911), (5, 1.171319)])
def test_47_to_49_guaranteed_amount(caution, expected):
    assert guaranteed(usefulness([1, 2], caution).mean(), caution) == pytest.approx(expected, abs=1e-6)
    whole, _, _ = rates(np.array([[1.0 * LAKH], [2.0 * LAKH]]), [caution], NO_NEW)
    assert whole[0] == pytest.approx(expected * LAKH, rel=1e-6)
    assert guaranteed(usefulness([7, 7], caution).mean(), caution) == pytest.approx(7)


def test_nothing_left_is_worth_nothing():
    whole, rate, drawn = rates(np.array([[0.0], [LAKH], [2.0 * LAKH]]), [3], MAIN)
    assert whole[0] == 0 and rate[0] == -100 and np.isfinite(drawn).all()
    assert 0 < (drawn == -100).mean() < 1  # some draws miss the ruined history
    whole, rate, drawn = rates(np.zeros((3, 1)), [5], NO_NEW)
    assert whole[0] == 0 and rate[0] == -100 and (drawn == -100).all()


def test_50_yearly_without_new_money():
    assert yearly(12.1 * LAKH, payments(10 * LAKH, 0, 2)) == pytest.approx(10.020845, abs=1e-6)


def test_51_yearly_with_new_money():
    paid = payments(10 * LAKH, 0.01, 1)
    assert [round(years * YEAR) for _, years in paid] == [251, 241, 220, 199, 178, 157, 136, 115, 94, 73, 52, 31, 20]
    assert [money for money, _ in paid] == [100_000_000] + [1_000_000] * 12
    assert yearly(122_550_264.4968, paid) == pytest.approx(10, abs=1e-9)
    assert yearly(112_000_000, paid) == pytest.approx(0, abs=1e-10)


def worth(rate, paid):
    """What the money paid in grows to at `rate` % a year, in exact decimals."""
    getcontext().prec = 40
    growth = (1 + Decimal(rate) / 100).ln()
    return sum(money * (growth * round(years * YEAR) / YEAR).exp() for money, years in paid)


@pytest.mark.parametrize("paid", [MAIN, NO_NEW, payments(10 * LAKH, 0.01, 20), payments(100 * LAKH, 0.01, 5)])
def test_yearly_undoes_growth(paid):
    wanted = ["-60", "-5", "0", "0.1", "9.87", "13.4", "80"]
    amounts = np.array([float(worth(rate, paid)) for rate in wanted])
    assert yearly(amounts, paid) == pytest.approx([float(rate) for rate in wanted], abs=1e-9)


# Verdicts

KNOWN = [("0.4", "win"), ("0.25", "win"), ("0.249", "small gain"), ("0.1", "small gain"), ("0.099", "tie"), ("0", "tie"),
         ("-0.099", "tie"), ("-0.1", "loss"), ("-0.3", "loss")]


@pytest.mark.parametrize("paid", [MAIN, NO_NEW])
@pytest.mark.parametrize("size, expected", KNOWN)
def test_known_gap(size, expected, paid):
    """Every history ends the same way, so the gap is known exactly, also when it lies on a line."""
    wealth = np.array([[float(worth("9", paid)), float(worth(Decimal(9) + Decimal(size), paid))]] * 40)
    _, rate, drawn = rates(wealth, (3, 3), paid)
    middle, low, high = gap((rate[0], drawn[:, 0]), (rate[1], drawn[:, 1]))
    assert [middle, low, high] == pytest.approx([float(size)] * 3, abs=1e-9)
    assert verdict(low, high) == expected


def test_unclear():
    """Half the histories gain nothing and half gain 0.2: about 0.10, on the line."""
    wealth = np.array([[float(worth("9", MAIN)), float(worth(r, MAIN))] for r in ("9", "9.2")] * 50)
    _, rate, drawn = rates(wealth, (3, 3), MAIN)
    _, low, high = gap((rate[0], drawn[:, 0]), (rate[1], drawn[:, 1]))
    assert low < 0.1 < high and verdict(low, high) == "unclear: tie, small gain"


def test_bands():
    assert verdict(0.25, 0.9) == "win"
    assert verdict(0.2499994, 0.9) == "unclear: small gain, win"
    assert verdict(0.1, 0.2499994) == "small gain"
    assert verdict(-0.0999994, 0.0999994) == "tie"
    assert verdict(-0.1, 0) == "unclear: loss, tie"
    assert verdict(-9, -0.1) == "loss"
    assert verdict(-0.2, 0.3) == "unclear: loss, tie, small gain, win"
    assert band(0.25 - 1e-9) == "win" and band(0.1 - 1e-9) == "small gain" and band(-0.1 + 1e-9) == "loss"


# Resampling

def made_up(histories=300):
    rng = np.random.default_rng(3_000_001)
    base = 25 * LAKH * np.exp(rng.normal(0, 0.6, histories))
    return np.column_stack([base, base * np.exp(rng.normal(0.002, 0.01, histories))])


def test_resampling_against_a_plain_version():
    wealth, draws = made_up(), np.random.Generator(np.random.PCG64(4_000_001))
    plain = []
    for _ in range(2_000):
        chosen = [wealth[k] for k in draws.integers(0, 300, 300)]  # a whole history at a time
        plain.append([yearly((sum(w[s] ** -2.0 for w in chosen) / 300) ** -0.5, MAIN) for s in (0, 1)])
    _, rate, drawn = rates(wealth, (3, 3), MAIN)
    assert drawn == pytest.approx(np.array(plain), abs=1e-9)
    gaps = np.sort([b - a for a, b in plain])
    # 2.5% of the way through 2,000 sorted values, counted from 0: position 49.975, and 1949.025
    ends = [gaps[49] + 0.975 * (gaps[50] - gaps[49]), gaps[1949] + 0.025 * (gaps[1950] - gaps[1949])]
    assert gap((rate[0], drawn[:, 0]), (rate[1], drawn[:, 1]))[1:] == pytest.approx(ends, abs=1e-9)
    mean = gaps.sum() / 2_000
    assert standard_error(wealth, 3, MAIN) == f"{math.sqrt(((gaps - mean) ** 2).sum() / 1_999):.6f}"


def test_steps_of_a_history_stay_together():
    """Step 7 always ends 1% higher. Any draw that split a history would lose that, because histories differ widely."""
    wealth = made_up()
    wealth[:, 1] = wealth[:, 0] * 1.01
    _, _, drawn = rates(wealth, (3, 3), NO_NEW)
    growth = np.log1p(drawn / 100)
    assert growth[:, 1] - growth[:, 0] == pytest.approx(math.log(1.01) * YEAR / 2519, abs=1e-12)
    assert growth[:, 0].std() > 0.002
    columns = np.arange(600.0).reshape(300, 2)
    averages = resampled(columns)
    assert averages[:, 1] - averages[:, 0] == pytest.approx(1) and len(averages) == 2_000


# One history

def test_53_flat_prices():
    market = prepare(np.full((DAY_1 + 2 * YEAR, 20), 100.0))
    final, before, volatility, largest, tax, charges, trades = outcome(
        market.price, *play(market, 0, Case(monthly=0, dividend=0)))
    assert (final, before, tax, charges, trades) == (99_638_064, 99_831_549, 0, 361_936, 40)
    assert volatility == 0 and largest == pytest.approx(0.0500844, abs=1e-7)


@pytest.mark.parametrize("step", range(8))
def test_figures_worked_out_a_second_way(step):
    cases = [(Settings(years=4), Case()), (Settings(years=3, failure=0.2), Case(monthly=0, failed_loss_counts=True)),
             (Settings(years=3, share_volatility=0.7), Case(amount=100 * LAKH))]
    for k, (settings, case) in enumerate(cases):
        market = prepare(simulate(3_000_401 + k, settings).price)
        run, daily = play(market, step, case), []
        replay(run, market, case, daily)
        log = run.log.tolist()
        returns = [(w - new) / old - 1 for (old, _, _), (w, new, _) in zip(daily, daily[1:])]
        mean = sum(returns) / len(returns)
        cash = 0
        for _, kind, _, _, value, stt, other, _ in log:
            cash += -value - stt - other if kind in (BUY, TAX) else value - stt - other
        expected = [cash, daily[-1][0], math.sqrt(sum((r - mean) ** 2 for r in returns) / (len(returns) - 1) * 252),
                    max(weight for _, _, weight in daily), sum(e[4] for e in log if e[1] == TAX),
                    sum(e[5] + e[6] for e in log), len({(e[0], e[1], e[2]) for e in log if e[1] in (BUY, SELL)})]
        assert len(daily) == settings.years * YEAR
        found = outcome(market.price, *run)
        wrong = [i for i, (a, b) in enumerate(zip(found, expected)) if abs(a - b) > 1e-9 * max(1, abs(b))]
        assert not wrong, "figures that differ, by position"


def test_tax_still_unpaid():
    """A made-up log: 100 in cash on day 1, 10 owed from day 11, 20 due before the final sale."""
    price, first, last = np.zeros((DAY_1 + YEAR, 1), np.int64), DAY_1, DAY_1 + YEAR - 1
    log = np.array([[first, 5, -1, 0, 0, 0, 0, 0]])[:0]
    for cash, final in ((3, 0), (12, 4)):
        snaps = np.array([[first, 0, 100, 0, 0, 0, 0, 0], [first + 10, 0, 100, 0, 0, 10, 0, 0],
                          [last, 0, 60, 30, 10, 10, 0, 20], [last, 0, cash, 0, 0, 8, 0, 0]])
        found = outcome(price, log, snaps)
        returns = [0] * 9 + [-0.1] + [0] * 240 + [70 / 90 - 1]
        assert found[:2].tolist() == [final, 70]
        assert found[2] == pytest.approx(np.std(returns, ddof=1) * YEAR ** 0.5) and found[3:].tolist() == [0, 0, 0, 0]


def test_shown_beside():
    figures = np.column_stack([np.arange(1.0, 42), *[np.arange(41.0) * k for k in range(1, 7)]])[::-1]
    figures[0, 0] = 451
    shown = beside(figures)
    assert (shown["average final wealth"], shown["median final wealth"]) == (31, 21)
    assert shown["worst 5%"] == 2  # 41 / 20 rounds up to 3 histories: 1, 2 and 3
    assert [shown[k] for k in list(shown)[3:]] == [20, 40, 60, 80, 100, 120]
    assert list(shown)[3:] == ["before the final sale", "yearly volatility", "largest weight", "tax", "charges", "trades"]
