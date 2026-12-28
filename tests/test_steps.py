"""Steps 0 to 6: cases 37 to 45 in HAND_WORKED.md, the calendar, fairness, no peeking, and every paisa accounted for.

Only test seeds. Until N is committed, nothing here may show wealth, returns or gaps by step.
"""
from collections import defaultdict
from dataclasses import replace

import numpy as np
import pytest

from reference import replay
from taxstudy.prices import DAY_1, MONTH, YEAR, Settings, simulate
from taxstudy.rules import best_harvest, harvest, make_book, new_lot
from taxstudy.core import CASH, OWED, note
from taxstudy.run import _pay_owed
from taxstudy.run import BUY, DIVIDEND, FAILED, MONEY, SELL, TAX, Case, check_row, play, prepare

SEED = 3_000_001
STEPS = range(8)
QUIET = Case(monthly=0, dividend=0)
JUNE = check_row(1, 2)
APRIL_2 = check_row(2, 0)


def flat(years=2, shares=20):
    return np.full((DAY_1 + years * YEAR, shares), 100.0)


def jump(to, day=MONTH + 19):
    price = flat()
    price[DAY_1 + day:, 0] = to
    return prepare(price)


def entries(run, kind, row=None):
    """[share, units, value, stt, other, tax held] of each entry, before the final sale."""
    last = DAY_1 + 2 * YEAR - 1
    return [e[2:] for e in run.log.tolist() if e[1] == kind and (e[0] == row if row else e[0] < last)]


def units(run, row):
    out = [0] * 20
    for share, n, *_ in entries(run, BUY, row):
        out[share] += n
    return out


def cash(run, row):
    """Investable cash, with any waiting for tomorrow."""
    return next(int(s[2] + s[4]) for s in run.snaps if s[0] == row)


@pytest.mark.parametrize("step", STEPS)
def test_37_day_1(step):
    run = play(prepare(flat()), step, QUIET)
    assert units(run, DAY_1) == [500] * 3 + [499] * 17
    assert entries(run, BUY, DAY_1)[0] == [0, 500, 5_000_000, 5_000, 3_437, 0]
    assert cash(run, DAY_1) == 1_549


def test_38_new_money_split_equally():
    run = play(prepare(flat()), 0, replace(QUIET, monthly=0.01))
    april = check_row(1, 0)
    assert entries(run, MONEY, april) == [[-1, 0, 1_000_000, 0, 0, 0]]
    assert units(run, april) == [5, 5, 4] + [5] * 17
    assert cash(run, april) == 9_886


def test_39_yearly():
    run = play(jump(200), 1, QUIET)
    assert entries(run, SELL) == [[0, 237, 4_740_000, 4_740, 6_001, 0]]
    assert entries(run, SELL, APRIL_2)
    assert units(run, APRIL_2) == [0, 24, 24] + [25] * 16 + [24]
    assert cash(run, APRIL_2) == 2_841
    assert not entries(play(jump(200), 0, QUIET), SELL)


@pytest.mark.parametrize("step", [2, 3])
def test_40_bands(step):
    run = play(jump(200), step, QUIET)
    assert entries(run, SELL) == entries(run, SELL, JUNE) == [[0, 237, 4_740_000, 4_740, 6_001, 491_373]]
    assert units(run, JUNE) == [0, 22, 22] + [23] * 5 + [22] * 12
    assert cash(run, JUNE) == 2_301


def test_40b_just_below_the_line():
    # 7% needs share 0 at 7/93 of the others' 9,48,300 plus cash: 71,379, or 142.8 a unit
    assert not entries(play(jump(142), 2, QUIET), SELL)
    assert entries(play(jump(143), 2, QUIET), SELL)


def test_41_new_money_to_the_lowest():
    april, price = check_row(1, 0), flat()
    price[DAY_1 + 4:, 0] = 90
    case = replace(QUIET, monthly=0.01)
    run = play(prepare(price), 3, case)
    assert units(run, april) == [57, 2, 2] + [3] * 10 + [2] * 7
    assert cash(run, april) == 6_862
    assert units(play(prepare(price), 2, case), april) == [26] + [4] * 19


@pytest.mark.parametrize("step", [4, 5, 6])
def test_42_waiting(step):
    run = play(jump(200), step, QUIET)
    until = [e for e in run.log.tolist() if e[1] == SELL and e[0] < APRIL_2 and e[0] < check_row(1, 11)]
    assert not until
    if step < 6:
        assert entries(run, SELL)[0] == [0, 237, 4_740_000, 4_740, 6_001, 0]
        assert entries(run, SELL, APRIL_2)


@pytest.mark.parametrize("step", [4, 5, 6])
def test_42b_cap(step):
    run = play(jump(400), step, QUIET)
    assert entries(run, SELL, JUNE) == [[0, 69, 2_760_000, 2_760, 5_421, 429_334]]


def test_wait_stops_at_the_first_short_term_gain():
    """In April of year 2 the day-1 and April purchases are long-term. The May one is short-term and in gain."""
    price = flat()
    price[DAY_1 + 4:DAY_1 + 40, 0] = 50  # new money goes to share 0 in April and May
    price[DAY_1 + 40:DAY_1 + 200, 0] = 102  # a small gain, so it must wait; at 100 it would be a loss and could go
    price[DAY_1 + 200:, 0] = 1_000
    run = play(prepare(price), 4, replace(QUIET, monthly=0.01, cap=100))
    at_a_loss = price.copy()
    at_a_loss[DAY_1 + 40:DAY_1 + 200, 0] = 100
    assert entries(play(prepare(at_a_loss), 4, replace(QUIET, monthly=0.01, cap=100)), SELL, JUNE)
    assert not entries(run, SELL, JUNE)
    sold = entries(run, SELL)
    april = units(run, check_row(1, 0))[0]
    assert april > 100 and units(run, check_row(1, 1))[0] > 100
    assert entries(run, SELL, APRIL_2) == [sold[0]] and sold[0][:2] == [0, 500 + april]


def book_with(units, cost, *, long, st=0, lt=0, other=30 * 10_000_000):
    book = make_book(1, 10, other, True)
    new_lot(book, 0, 0, units, cost)
    book.year[0], book.year[1] = st, lt
    return book, (YEAR + 1 if long else YEAR)


def test_43_harvest_losses():
    book, row = book_with(1_000, 10_007_000, long=False, st=2_000_000)
    for only_losses in (True, False):
        benefit, units_ = best_harvest(book, 0, row, 5_000, 0.0, only_losses)
        assert units_ == 399 and benefit == pytest.approx(131_941, abs=2)


def test_44_harvest_gains():
    book, row = book_with(2_000, 20_000_000, long=True)
    benefit, units_ = best_harvest(book, 0, row, 18_000, 0.0, False)
    assert units_ == 1_565 and benefit == pytest.approx(1_312_860, abs=2)
    assert best_harvest(book, 0, row, 18_000, 0.0, True)[1] == 0


def test_45_unusable_loss_is_left_alone():
    book, row = book_with(1_000, 10_007_000, long=False)
    assert best_harvest(book, 0, row, 5_000, 0.0, False)[1] == 0


@pytest.mark.parametrize("cost, benefit, sold", [(137_484, 2.0462, 1), (137_485, 1.9162, 0)])
def test_54_55_smallest_harvest(cost, benefit, sold):
    for only_losses in (True, False):
        book, row = book_with(1, cost, long=False, st=2_000_000)
        price = np.array([100_000])
        assert best_harvest(book, 0, row, 100_000, 0.0, only_losses) == (pytest.approx(benefit, abs=1e-4), 1)
        book.worth[0] = 100_000
        harvest(book, row, np.array([True]), price, np.zeros(1), only_losses)
        assert book.sold[0] == sold and book.units[0] == 1 - sold


def test_harvesting_a_worthless_share_ends():
    """In this history a share falls to 1 paisa. Before the limit of 2 paise it was harvested thousands of times a day."""
    market = prepare(simulate(3_220_473, Settings()).price)
    for step in (5, 6, 7):
        log = play(market, step, Case(amount=5_000_000 * 100)).log
        harvests = [market.price[row, share] for row, kind, share, *_ in log.tolist()
                    if kind == SELL and day_of(row)[1] == 11 and day_of(row)[2] < 21]
        assert min(harvests) == 1  # still harvested at 1 paisa when that is worth something
        assert len(log) < 2_000


def test_a_full_log_stops_the_run():
    book = make_book(1, 1, 0, True, 1)
    note(book, 0, SELL, 0, 1, 1, 0, 0, 0)
    with pytest.raises(ValueError, match="the log is full"):
        note(book, 0, SELL, 0, 1, 1, 0, 0, 0)


def test_tax_still_owed_in_april():
    """Cash first, then the largest holding, and only as many units as it takes."""
    price, calm = np.array([10_000, 10_000]), np.zeros(2)
    for cash_in, sold in ((60_000, 0), (20_000, 3)):  # owed 500.00; 200.00 leaves 300.00: 3 units don't cover charges
        book = make_book(2, 5, 30 * 10_000_000, True)
        new_lot(book, 0, 0, 50, 600_000)
        new_lot(book, 1, 0, 80, 960_000)
        book.worth[:] = 500_000, 800_000
        book.money[CASH], book.money[OWED] = cash_in, 50_000
        _pay_owed(book, YEAR, np.array([True, True]), price, calm)
        assert book.money[OWED] == 0 and book.money[CASH] >= 0
        assert book.units[0] == 50 and 80 - book.units[1] == (sold and sold + 1)
        assert book.worth[1] == book.units[1] * 10_000


# Calendar

def day_of(row):
    since = row - DAY_1
    return since // YEAR + 1, since % YEAR // MONTH, since % MONTH + 1  # year, month from April = 0, day


def test_check_days():
    assert [day_of(check_row(y, 0))[2] for y in range(1, 13)] == [11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 11, 12]
    assert [day_of(check_row(y, 11))[2] for y in range(1, 13)] == [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 1, 3]
    assert all(day_of(check_row(y, m)) == (y, m, 11) for y in range(1, 21) for m in range(1, 11))


@pytest.fixture(scope="module")
def long_runs():
    case = Case()
    markets = [prepare(simulate(seed, Settings(years=20)).price) for seed in range(SEED, SEED + 3)]
    return [(market, [play(market, step, case) for step in STEPS]) for market in markets]


def test_trading_days(long_runs):
    checks = {check_row(y, m) for y in range(1, 21) for m in range(12)}
    for _, runs in long_runs:
        for run in runs:
            for row, kind, *_ in run.log.tolist():
                year, month, day = day_of(row)
                if kind == TAX:
                    assert (month, day) == (11, 21) or row in checks and month == 0
                elif kind == BUY:
                    assert row == DAY_1 or row in checks or row - 1 in checks
                elif kind == SELL:
                    assert row in checks or (year, month, day) == (20, 11, 21)
                elif kind == DIVIDEND:
                    assert (month, day) == (4, 11)
            buys = [row for row, kind, *_ in run.log.tolist() if kind == BUY]
            assert max(day_of(row)[2] for row in buys if day_of(row)[1] == 11) <= 20  # before tax is paid on day 21


def test_harvested_shares_can_be_harvested_again():
    """A share rebought one March is long-term by the next, except in year 11, and it rejoins in year 12."""
    price = flat(years=12)
    grow = 1.3 ** (np.clip(np.arange(len(price)) - DAY_1, 0, None) / YEAR)
    run = play(prepare(price * grow[:, None]), 6, Case(monthly=0, dividend=0))
    marches = defaultdict(int)
    for row, kind, *_ in run.log.tolist():
        if kind == SELL and day_of(row)[1:] != (11, 21):
            assert day_of(row)[1] == 11
            marches[day_of(row)[0]] += 1
        assert kind != BUY or row == DAY_1 or day_of(row)[1] == 11 or day_of(row)[1] == 0 or row in map(
            lambda k: check_row(*k), ((y, m) for y in range(1, 13) for m in range(12)))
    assert set(marches) == set(range(2, 13)) or set(marches) == set(range(1, 13)) - {1}
    rebought = {day_of(row)[0]: row for row, kind, *_ in run.log.tolist() if kind == BUY and day_of(row)[1] == 11}
    for year in range(2, 12):
        assert (check_row(year + 1, 11) > rebought[year] + YEAR) == (year != 10)


# Fairness, no peeking, conservation

def test_same_money_on_the_same_days(long_runs):
    for market, runs in long_runs:
        before = market.price.copy()
        play(market, 7, Case())
        assert np.array_equal(before, market.price)
        money = [[e for e in run.log.tolist() if e[1] == MONEY] for run in runs]
        assert all(m == money[0] for m in money)
        assert len(money[0]) == 1 + 240 and sum(e[4] for e in money[0]) == 100_000_000 + 240 * 1_000_000


@pytest.mark.parametrize("step", STEPS)
def test_no_peeking(step):
    rng = np.random.default_rng(SEED)
    for seed in range(SEED, SEED + 4):
        price = simulate(seed, Settings(years=4)).price
        for year, month in ((1, 0), (2, 0), (2, 11), (3, 6), (4, 11)):
            row = check_row(year, month)
            other = price.copy()
            other[row + 1:] *= np.cumprod(rng.uniform(0.9, 1.12, other[row + 1:].shape), axis=0)
            other[row + 5:, rng.integers(20)] = 0
            a, b = (play(prepare(p), step, Case()).log for p in (price, other))
            assert np.array_equal(a[a[:, 0] <= row], b[b[:, 0] <= row])


CASES = [
    Case(), Case(monthly=0), Case(amount=1_000_000_000), Case(amount=500_000_000, monthly=0),
    Case(surcharge=False, amount=1_000_000_000), Case(other=2 * 10_000_000), Case(failed_loss_counts=True),
    Case(line=1.2), Case(line=1.8, cap=4), Case(down_to_line=True), Case(cap=2), Case(caution=5),
]


@pytest.mark.parametrize("step", STEPS)
def test_every_paisa_is_accounted_for(step):
    """All eight steps in twelve settings, with many failures and a wild market so that rare paths are used."""
    settings = Settings(years=10, failure=0.03, share_volatility=0.6, beta_spread=0.25)
    seen = defaultdict(int)
    for k, case in enumerate(CASES):
        market = prepare(simulate(SEED + k, settings).price)
        run = play(market, step, case)
        assert replay(run, market, case) == 10
        for kind in run.log[:, 1].tolist():
            seen[kind] += 1
    assert seen[FAILED] and seen[DIVIDEND] and seen[TAX]


@pytest.mark.parametrize("settings", [Settings(years=5), Settings(years=20), Settings(shares=10), Settings(shares=30)])
def test_other_shapes(settings):
    market = prepare(simulate(SEED, settings).price)
    for step in STEPS:
        assert replay(play(market, step, Case()), market, Case()) == settings.years


def test_everything_can_fail():
    """Every company gone: the money waits in cash and nothing breaks."""
    price = simulate(SEED, Settings(years=3)).price
    price[DAY_1 + 300:] = 0
    market = prepare(price)
    for step in STEPS:
        replay(play(market, step, Case()), market, Case())
