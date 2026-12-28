"""Whole runs of the fast code against the plain version: the same units, on the same days, and the same cash.

Prices are multiplied by 20 so that shares have few units and every harvest quantity can be tried. Only test seeds.
A failure names a day and a share, never a result of a step.
"""
from collections import defaultdict

import numpy as np
import pytest

import taxstudy
from plain import Plain
from taxstudy.core import LONG, SHORT, carry_on, make_book, new_lot, year_tax
from taxstudy.ledger import Ledger
from taxstudy.prices import DAY_1, YEAR, Settings, simulate
from taxstudy.run import BUY, SELL, Case, Market, _start_day, check_row, play, prepare
from taxstudy.tax import Loss, settle

LAKH = 10_000_000
RUNS = [
    # price settings, case, steps
    (dict(years=3), dict(), range(8)),
    (dict(years=3), dict(monthly=0, amount=100 * LAKH), (1, 2, 4, 5, 6, 7)),
    (dict(years=3, failure=0.1), dict(amount=50 * LAKH, failed_loss_counts=True), (2, 5, 6, 7)),
    (dict(years=3, failure=0.1), dict(amount=50 * LAKH), (6, 7)),
    (dict(years=2, shares=30), dict(caution=5), (3, 7)),
    (dict(years=3, shares=10), dict(caution=2, cap=2, monthly=0), (4, 7)),
    (dict(years=3), dict(line=1.2, down_to_line=True, other=2 * LAKH), (2, 4, 6)),
    (dict(years=3), dict(line=1.8, cap=4, surcharge=False, amount=100 * LAKH), (4, 6, 7)),
    (dict(years=2, shares=5, share_volatility=0.7), dict(amount=100 * LAKH, cap=1.5), (4, 5, 6, 7)),
]


@pytest.mark.parametrize("settings, case, step", [(s, c, step) for s, c, steps in RUNS for step in steps])
def test_same_trades_as_the_plain_version(settings, case, step):
    price = simulate(3_000_201 + step, Settings(**settings)).price * 20
    case = Case(**case)
    slow, fast = Plain(price, step, case), play(prepare(price), step, case)
    trades = defaultdict(lambda: [0, 0])
    for row, kind, share, units, *_ in fast.log.tolist():
        if kind in (SELL, BUY):
            trades[row, share][kind == BUY] += units
    different = sorted(k for k in {*trades, *slow.trades} if tuple(trades.get(k, (0, 0))) != slow.trades.get(k, (0, 0)))
    assert not different, f"first different trade (row, share): {different[0]}"
    cash = {row: (free + held + later, held) for row, _, free, held, later, *_ in fast.snaps.tolist()}
    different = [row for row in cash if row in slow.cash and cash[row] != slow.cash[row]]
    assert not different, f"cash first differs on row {different[0]}"
    assert len(slow.cash) >= 13 * settings["years"]


@pytest.mark.parametrize("cost, sold", [(137_484, 1), (137_485, 0)])
def test_54_55_smallest_harvest_in_the_plain_version(cost, sold):
    """The whole runs above never come this close to the limit of 2 paise."""
    slow = Plain(np.full((DAY_1 + YEAR, 1), 1_000.0), 6, Case(amount=1, monthly=0, dividend=0))  # one paisa buys nothing
    slow.book, slow.year, slow.gains, slow.carried = Ledger(1), 1, [2_000_000, 0, 0, 0], ()
    row = check_row(1, 11)
    slow.book.buy(0, row - 1, 1, cost)
    slow.units, slow.lots = [1], [slow.book.lots(0)]
    slow.check(11)
    assert slow.trades.get((row, 0), (0, 0)) == (sold, 0)


def test_losses_over_many_years():
    """Chains of 20 tax years against the readable tax module, so losses expire after eight."""
    rng = np.random.default_rng(3_000_001)
    expired = 0
    for _ in range(200):
        book, carried = make_book(1, 1, 30 * LAKH, True), ()
        for year in range(1, 21):
            short, long = (int(x) for x in rng.integers(-3 * LAKH, 2 * LAKH, 2) * (rng.random(2) < 0.4))
            slow = settle(year, 30 * LAKH, carried, st_gain=max(short, 0), st_loss=max(-short, 0), lt_gain=max(long, 0),
                          lt_loss=max(-long, 0))
            assert year_tax(book, short, long, 0, book.carry) == (slow.portfolio_tax, slow.used)
            after = np.empty((8, 2), np.int64)
            carry_on(short, long, book.carry, after)
            book.carry[:], carried = after, slow.carried
            alive = [loss for loss in carried if loss.year >= year + 1 - 8]
            expired += len(carried) - len(alive)
            expected = np.zeros((8, 2), np.int64)
            for loss in alive:
                expected[7 - (year - loss.year), 0 if loss.long else 1] += loss.amount
            assert np.array_equal(book.carry, expected)
            assert all(isinstance(loss, Loss) for loss in carried)
    assert expired > 50


def test_volatility_and_variance():
    """Against numpy: 252 returns up to today, and each share against the average of the *others* still alive."""
    price = simulate(3_000_001, Settings(years=2, failure=0.2)).price
    market = prepare(price)
    returns = np.divide(price[1:], price[:-1], out=np.zeros_like(price[1:]), where=price[:-1] > 0) - 1
    for row in (DAY_1, DAY_1 + 10, DAY_1 + 283, DAY_1 + 2 * YEAR - 1):
        alive = np.flatnonzero(price[row] > 0)
        window = returns[row - YEAR:row][:, alive]
        assert np.allclose(market.volatility[row, alive], window.std(axis=0, ddof=1), rtol=1e-9)
        for k, share in enumerate(alive):
            apart = window[:, k] - np.delete(window, k, axis=1).mean(axis=1)
            assert market.variance[row, share] == pytest.approx(apart.var(ddof=1) * 252, rel=1e-9)
    assert len(alive) < 20


def test_a_failed_purchase_is_dated_by_the_failure():
    """Bought on row 10, failed on row 262, exactly 12 months later, and booked on row 263: still short-term."""
    for failed, kind in ((262, SHORT), (263, LONG)):
        book = make_book(1, 2, 30 * LAKH, True)
        new_lot(book, 0, 10, 5, 1_000)
        market = Market(np.zeros((300, 1), np.int64), np.array([failed]), np.zeros((300, 1)), np.zeros((300, 1)))
        assert not _start_day(book, market, 263, True)[0]
        assert book.year[kind] == -1_000 and book.year[SHORT] + book.year[LONG] == -1_000 and book.units[0] == 0


def test_compiled_code_belongs_to_this_source():
    from numba import config
    assert config.CACHE_DIR.endswith(taxstudy.SOURCE)
