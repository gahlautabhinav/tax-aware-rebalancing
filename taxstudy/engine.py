"""Step 7: for each share above target, compare selling part of the excess now, later or never (section 6)."""
import numpy as np
from numba import njit

from taxstudy.core import (BOTH_SIDES, DAILY_TRADING, DEPOSITORY, DIVIDENDS, LONG, SHORT, STAMP_DUTY, STT, YEAR, carry_on,
                           year_tax)
from taxstudy.prices import DAY_1, MONTH
from taxstudy.rules import LATER_TAX, largest_first, portfolio, sell_now

AHEAD = 12  # checks
DISCOUNT = 1.10  # a year
DISCOUNTS = np.array([DISCOUNT ** (m / 12) for m in range(AHEAD + 1)])


@njit(cache=True)
def check_row(year, month):
    """Row of a check's trading day. Month 0 is April. Section 3 fixes the days."""
    turn = (year - 1) % 10
    day = 11 + turn if month == 0 else 1 + 2 * turn if month == 11 else 11
    return DAY_1 + (year - 1) * YEAR + month * MONTH + day - 1


@njit(cache=True)
def engine(book, year, month, alive, price, volatility, variance, new_money, caution):
    """Largest excess first, once each. Planned later sales use up the limits seen by the shares after them."""
    planned, found = np.zeros((2, 2), np.int64), np.empty((5, AHEAD + 1))
    count, row = alive.sum(), check_row(year, month)
    for i in largest_first(book, alive):
        total = float(portfolio(book))
        if book.worth[i] > total / count and book.units[i]:
            units = decide(book, i, year, month, price[i], volatility[i], variance[i], float(book.worth[i]), total, count,
                           new_money, caution, planned, found)
            sell_now(book, row, i, units, price, volatility)


@njit(cache=True)
def decide(book, i, year, month, price, volatility, variance, worth, total, alive, new_money, caution, planned, found):
    """Units of share `i` to sell now, or 0. A sale planned for later is added to `planned` (this year, next year).

    `found` receives the cost of each choice in paise: a row per quarter of the excess sold, a column per check ahead.
    Gains are measured before sale charges, as in the registered example.
    """
    this_short, this_long = book.year[SHORT] + planned[0, 0], book.year[LONG] + planned[0, 1]
    tax_this, _ = year_tax(book, this_short, this_long, book.year[DIVIDENDS], book.carry)
    carried = np.empty((8, 2), np.int64)
    carry_on(this_short, this_long, book.carry, carried)
    tax_next, _ = year_tax(book, planned[1, 0], planned[1, 1], 0, carried)

    totals = _totals(book, i, price)
    long_units = np.empty(AHEAD + 1)  # by the day of each check ahead
    for m in range(AHEAD + 1):
        row = check_row(year, month + m) if month + m < 12 else check_row(year + 1, month + m - 12)
        long_units[m] = _long_units(book, i, row, totals)

    # The excess at each check if nothing is sold, and the risk added up before it.
    shrink, scale = new_money / alive, 0.5 * caution * variance / 12
    excess, risk = np.empty(AHEAD + 1), np.empty(AHEAD + 1)
    excess[0], risk[0] = max(0.0, worth - total / alive), 0.0
    for m in range(1, AHEAD + 1):
        risk[m] = risk[m - 1] + scale * excess[m - 1] ** 2 / (total + (m - 1) * new_money)
        excess[m] = max(0.0, excess[m - 1] - shrink)

    found[:] = np.inf
    found[0, 0] = risk[AHEAD] + _left_over(totals, 0, excess[AHEAD], price, volatility)
    best, best_units, best_ahead, best_short, best_long = found[0, 0], 0, 0, 0.0, 0.0
    for quarter in range(1, 5):
        for ahead in range(AHEAD, -1, -1):  # ties: sell less, then later
            units = min(book.units[i], int(excess[ahead] * quarter / 4 / price))
            if units == 0:
                continue
            left, cost = excess[ahead] - units * price, risk[ahead]
            for m in range(ahead, AHEAD):
                cost += scale * left ** 2 / (total + m * new_money)
                left = max(0.0, left - shrink)
            in_next = month + ahead > 11
            long = _gain(totals, min(float(units), long_units[ahead]))
            short = _gain(totals, units) - long
            s, g = np.int64(np.rint(short)), np.int64(np.rint(long))
            if in_next:
                extra = year_tax(book, planned[1, 0] + s, planned[1, 1] + g, 0, carried)[0] - tax_next
            else:
                extra = year_tax(book, this_short + s, this_long + g, book.year[DIVIDENDS], book.carry)[0] - tax_this
            value = units * float(price)
            impact = volatility * np.sqrt(value / DAILY_TRADING)
            cost += extra / DISCOUNTS[ahead] + DEPOSITORY
            cost += value * (2 * (STT + BOTH_SIDES + impact) + STAMP_DUTY)  # the sale, then buying other shares
            cost += _left_over(totals, units, left, price, volatility)
            found[quarter, ahead] = cost
            if cost < best:
                best, best_units, best_ahead, best_short, best_long = cost, units, ahead, short, long
    if best_units and best_ahead:
        k = 1 if month + best_ahead > 11 else 0
        planned[k, 0] += np.int64(np.rint(best_short))
        planned[k, 1] += np.int64(np.rint(best_long))
        return 0
    return best_units


@njit(cache=True)
def _totals(book, i, price):
    """Units and gain up to the end of each purchase, oldest first, starting from zero."""
    first, last = book.head[i], book.tail[i]
    units, gains = np.zeros(last - first + 1), np.zeros(last - first + 1)
    for k in range(first, last):
        held = book.lot_units[i, k]
        units[k - first + 1] = units[k - first] + held
        gains[k - first + 1] = gains[k - first] + (price * held - book.lot_cost[i, k])
    return units, gains


@njit(cache=True)
def _gain(totals, count):
    """Gain on the oldest `count` units."""
    units, gains = totals
    k = np.searchsorted(units, count)
    if k == 0:
        return 0.0
    return gains[k - 1] + (gains[k] - gains[k - 1]) * (count - units[k - 1]) / (units[k] - units[k - 1])


@njit(cache=True)
def _long_units(book, i, row, totals):
    """How many units are long-term on `row`. Purchases are in date order."""
    first = book.head[i]
    return totals[0][np.searchsorted(book.lot_row[i, first:book.tail[i]], row - YEAR)]


@njit(cache=True)
def _left_over(totals, sold, excess, price, volatility):
    """Tax and sale charges on the excess, in whole units, still left at the 12th check ahead."""
    units = min(totals[0][-1] - sold, float(int(excess / price)))
    if units <= 0:
        return 0.0
    gain = _gain(totals, sold + units) - _gain(totals, sold)
    value = units * price
    charges = value * (STT + BOTH_SIDES + volatility * np.sqrt(value / DAILY_TRADING)) + DEPOSITORY
    return LATER_TAX * max(0.0, gain) / DISCOUNT + charges
