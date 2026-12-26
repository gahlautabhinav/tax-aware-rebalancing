"""One price history played through by one step: the calendar, money coming in, tax, and the final sale (sections 3 to 6).

Until N is committed, nothing may print or save wealth, returns or gaps by step (section 8).
"""
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
from numba import njit

from taxstudy.core import (BUY, CASH, DIVIDEND, DIVIDENDS, FAILED, HELD, LONG, MONEY, OWED, SELL, SHORT, TAX, TAX_SO_FAR,
                           YEAR, Book, carry_on, make_book, note, sell, year_tax)
from taxstudy.engine import check_row, engine
from taxstudy.prices import DAY_1
from taxstudy.rules import (harvest, largest_first, place_equally, place_lowest_first, portfolio, sell_down, spend)

__all__ = ["BUY", "DIVIDEND", "FAILED", "MONEY", "SELL", "TAX", "Case", "check_row", "play", "prepare"]

AUGUST, MARCH = 4, 11  # months, counted from April = 0


@dataclass(frozen=True)
class Case:
    """The investor and the lines, with the main case as defaults. Amounts in paise."""
    amount: int = 10 * 10_000_000
    monthly: float = 0.01  # new money at each check, as a share of the starting amount
    caution: float = 3
    other: int = 30 * 10_000_000  # other taxable income a year
    dividend: float = 0.013
    surcharge: bool = True
    failed_loss_counts: bool = False
    line: float = 1.4  # x target: steps 2 to 6 sell above it
    down_to_line: bool = False  # sell down to the line, not to target
    cap: float = 3  # x target: steps 4 to 7 sell down to it at once


class Market(NamedTuple):
    price: np.ndarray  # paise, a row per trading day; zero from the day a company fails
    failed: np.ndarray  # row on which each share fails, or the number of rows
    volatility: np.ndarray  # each share's own daily volatility over the last 252 days, on days with trades
    variance: np.ndarray  # yearly variance of its return minus the average return of the other shares


class Run(NamedTuple):
    log: np.ndarray  # row, kind, share, units, value, STT, other charges, tax held back
    # row, shares, investable cash, held for tax, waiting to be rebought, tax owed, largest share, this year's tax so far.
    # The last day has two: before the final sale and after the tax.
    snaps: np.ndarray


def prepare(price):
    """Prices in rupees to everything the steps need. Shared by all steps, which only read it."""
    paise = np.rint(price * 100).astype(np.int64)
    paise[(price > 0) & (paise == 0)] = 1  # a live share is never priced at zero
    alive = paise > 0
    failed = np.where(alive.all(axis=0), len(paise), np.argmin(alive, axis=0))
    volatility, variance = _spreads(price, failed, (len(paise) - DAY_1) // YEAR)
    return Market(paise, failed, volatility, variance)


@njit(cache=True)
def _spreads(price, failed, years):
    volatility, variance = np.zeros(price.shape), np.zeros(price.shape)
    for year in range(1, years + 1):
        for month in range(12):
            row = check_row(year, month)
            _spread(price, failed, row, volatility, variance)
            _spread(price, failed, row + 1, volatility, variance)
        _spread(price, failed, DAY_1 + year * YEAR - 1, volatility, variance)
    _spread(price, failed, DAY_1, volatility, variance)
    return volatility, variance


@njit(cache=True)
def _spread(price, failed, row, volatility, variance):
    """Sample volatility over the 252 returns ending on `row`. Companies that have failed are left out throughout."""
    who = np.flatnonzero(failed > row)
    n = len(who)
    sums, squares, apart, apart_squares = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    returns = np.empty(n)
    for day in range(row - YEAR + 1, row + 1):
        total = 0.0
        for k in range(n):
            returns[k] = price[day, who[k]] / price[day - 1, who[k]] - 1
            total += returns[k]
        for k in range(n):
            r = returns[k]
            sums[k] += r
            squares[k] += r * r
            if n > 1:
                x = r - (total - r) / (n - 1)
                apart[k] += x
                apart_squares[k] += x * x
    for k in range(n):
        volatility[row, who[k]] = (max(0.0, squares[k] - sums[k] ** 2 / YEAR) / (YEAR - 1)) ** 0.5
        variance[row, who[k]] = max(0.0, apart_squares[k] - apart[k] ** 2 / YEAR) / (YEAR - 1) * YEAR


def play(market, step, case, log=True):
    """Run one step over one history."""
    rows, shares = market.price.shape
    years = (rows - DAY_1) // YEAR
    events = 1 + 25 * years
    book = make_book(shares, 24 * years + 2, case.other, case.surcharge, events * (3 * shares + 4) if log else 0)
    snaps = np.zeros((events + 1, 8), np.int64)
    used = _play(book, market, step, years, case.amount, round(case.amount * case.monthly), float(case.caution),
                 case.dividend, case.failed_loss_counts, float(case.line), float(case.line if case.down_to_line else 1),
                 float(case.cap), snaps)
    return Run(book.log[:book.entries[0]], snaps[:used])


@njit(cache=True)
def _play(book, market, step, years, amount, new_money, caution, dividend, failed_loss_counts, line, down_to, cap, snaps):
    price, volatility = market.price, market.volatility
    money, used = book.money, 0

    money[CASH] += amount
    note(book, DAY_1, MONEY, -1, 0, amount, 0, 0, 0)
    alive = price[DAY_1] > 0
    place_equally(book, alive)
    spend(book, DAY_1, book.plan, alive, price[DAY_1], volatility[DAY_1])
    used = _snap(book, DAY_1, price[DAY_1], snaps, used)

    for year in range(1, years + 1):
        for month in range(12):
            row = check_row(year, month)
            alive = _start_day(book, market, row, failed_loss_counts)
            today, spread = price[row], volatility[row]

            # Money in
            money[CASH] += new_money
            if new_money:
                note(book, row, MONEY, -1, 0, new_money, 0, 0, 0)
            if month == AUGUST:
                _dividends(book, row, today, dividend)
            if money[OWED]:
                _pay_owed(book, row, alive, today, spread)
            if step <= 2:
                place_equally(book, alive)
            else:
                place_lowest_first(book, alive)

            # Sales
            if step >= 4:
                sell_down(book, row, alive, today, spread, cap, cap, False)
            if step == 1:
                if month == 0 and year > 1:
                    sell_down(book, row, alive, today, spread, 1.0, 1.0, False)
            elif 2 <= step <= 6:
                sell_down(book, row, alive, today, spread, line, down_to, step >= 4)
            elif step == 7:
                engine(book, year, month, alive, today, spread, market.variance[row], new_money, caution)
            if step >= 5 and month == MARCH:
                harvest(book, row, alive, today, spread, step == 5)

            # Purchases
            place_lowest_first(book, alive)
            spend(book, row, book.plan, alive, today, spread)
            used = _snap(book, row, today, snaps, used)
            if book.later.any():
                row += 1
                alive = _start_day(book, market, row, failed_loss_counts)
                spend(book, row, book.later, alive, price[row], volatility[row])
                used = _snap(book, row, price[row], snaps, used)

        row = DAY_1 + year * YEAR - 1  # the last day of March
        alive = _start_day(book, market, row, failed_loss_counts)
        if year == years:
            used = _snap(book, row, price[row], snaps, used)
            for i in np.flatnonzero(alive):
                if book.units[i]:
                    money[CASH] += sell(book, row, i, book.units[i], price[row, i], volatility[row, i])
        _close_year(book, row)
        used = _snap(book, row, price[row], snaps, used)
    return used


@njit(cache=True)
def _start_day(book, market, row, failed_loss_counts):
    """Values each share, writes off companies that have failed, and returns who is alive."""
    book.sold[:] = 0
    alive = market.failed > row
    for i in range(len(alive)):
        book.worth[i] = book.units[i] * market.price[row, i]
        if alive[i] or not book.units[i]:
            continue
        note(book, row, FAILED, i, book.units[i], 0, 0, 0, 0)
        for k in range(book.head[i], book.tail[i]):
            if failed_loss_counts:
                kind = LONG if market.failed[i] > book.lot_row[i, k] + YEAR else SHORT
                book.year[kind] -= book.lot_cost[i, k]
        book.head[i], book.units[i] = book.tail[i], 0
        if failed_loss_counts:
            y = book.year
            y[TAX_SO_FAR] = year_tax(book, y[SHORT], y[LONG], y[DIVIDENDS], book.carry)[0]
    return alive


@njit(cache=True)
def _dividends(book, row, price, rate):
    value = 0
    for i in range(len(price)):
        value += np.int64(np.rint(book.units[i] * price[i] * rate))
    if value:
        y = book.year
        y[DIVIDENDS] += value
        tax_now, _ = year_tax(book, y[SHORT], y[LONG], y[DIVIDENDS], book.carry)
        hold = min(value, tax_now - y[TAX_SO_FAR])
        y[TAX_SO_FAR] = tax_now
        book.money[HELD] += hold
        book.money[CASH] += value - hold
        note(book, row, DIVIDEND, -1, 0, value, 0, 0, hold)


@njit(cache=True)
def _pay(book, row, amount):
    if amount > 0:
        note(book, row, TAX, -1, 0, amount, 0, 0, 0)


@njit(cache=True)
def _close_year(book, row):
    """Pay the year's tax from the cash held back, then from other cash. The rest is owed until April."""
    money, y = book.money, book.year
    bill = y[TAX_SO_FAR]
    money[CASH] += money[HELD]
    money[HELD] = 0
    paid = min(bill, max(0, money[CASH]))
    money[CASH] -= paid
    money[OWED] += bill - paid
    _pay(book, row, paid)
    carried = np.empty((8, 2), np.int64)
    carry_on(y[SHORT], y[LONG], book.carry, carried)
    book.carry[:] = carried
    y[:] = 0


@njit(cache=True)
def _pay_owed(book, row, alive, price, volatility):
    """In April: from the money that came in, then by selling the share furthest above target."""
    money, paid = book.money, 0
    while money[OWED]:
        part = min(money[OWED], max(0, money[CASH]))
        money[CASH] -= part
        money[OWED] -= part
        paid += part
        if money[OWED] == 0:
            break
        pick = -1
        for i in largest_first(book, alive):
            if book.units[i]:
                pick = i
                break
        if pick < 0:
            break
        # A few units at a time until it is covered: charges and tax make the exact number awkward to solve for.
        units = min(book.units[pick], money[OWED] // price[pick] + 1)
        money[CASH] += sell(book, row, pick, units, price[pick], volatility[pick])
        book.worth[pick] -= units * price[pick]
    _pay(book, row, paid)


@njit(cache=True)
def _snap(book, row, price, snaps, used):
    values = book.units * price
    s = snaps[used]
    s[0], s[1], s[2], s[3] = row, values.sum(), book.money[CASH], book.money[HELD]
    s[4], s[5], s[6], s[7] = book.later.sum(), book.money[OWED], values.max(), book.year[TAX_SO_FAR]
    return used + 1
