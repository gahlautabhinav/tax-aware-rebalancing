"""Compiled arithmetic for the study runs: a year's tax, charges, and one portfolio's books.

`tax.py`, `ledger.py` and `costs.py` are the readable versions, and the rates and limits come from them. The tests replay
whole runs through them and compare every sale, tax and charge. Amounts are integer paise unless a name says otherwise.
"""
from typing import NamedTuple

import numpy as np
from numba import njit

from taxstudy import costs, tax

YEAR = 252  # trading days
LAKH, CRORE = tax.LAKH, tax.CRORE
EXEMPTION, LONG_LIMIT = tax.EXEMPTION, tax.LONG_LIMIT
SHORT_RATE, LONG_RATE = tax.SHORT_RATE, tax.LONG_RATE
REBATE_INCOME, REBATE_MAX = tax.REBATE_INCOME, tax.REBATE_MAX

STT, STAMP_DUTY, BOTH_SIDES = costs.STT, costs.STAMP_DUTY, costs.BOTH_SIDES
DEPOSITORY, DAILY_TRADING = costs.DEPOSITORY, float(costs.DAILY_TRADING)

# Places in Book.year and Book.money
SHORT, LONG, DIVIDENDS, TAX_SO_FAR = 0, 1, 2, 3
CASH, HELD, OWED = 0, 1, 2

# Kinds of log entry
MONEY, BUY, SELL, DIVIDEND, TAX, FAILED = range(6)


class Book(NamedTuple):
    lot_row: np.ndarray  # purchases: a row per share, oldest first from `head`
    lot_units: np.ndarray
    lot_cost: np.ndarray
    head: np.ndarray
    tail: np.ndarray
    units: np.ndarray  # held, per share
    year: np.ndarray  # this tax year: net short-term gain, net long-term gain, dividends, tax so far
    carry: np.ndarray  # old losses: a row per year, eight years ago first; long-term, then short-term
    money: np.ndarray  # investable cash, cash held back for tax, tax still owed
    worth: np.ndarray  # today's value per share for weights: holdings plus money already placed
    plan: np.ndarray  # money placed in each share today
    later: np.ndarray  # money to buy each share with tomorrow
    sold: np.ndarray  # units sold today
    fixed: np.ndarray  # other income, surcharge on or off, tax on the other income alone
    log: np.ndarray  # row, kind, share, units, value, STT, other charges, tax held back
    entries: np.ndarray  # number of log entries


# Tax

@njit(cache=True)
def _before_surcharge(other, dividends, short, long):
    """Slab tax after rebate, plus tax on gains, in units of 1/1,000 paisa."""
    income = other + dividends + short + long
    slab_income = other + dividends
    slab = 0
    for n in range(1, 7):
        start = 4 * LAKH * n
        if slab_income <= start:
            break
        top = slab_income if n == 6 else min(slab_income, start + 4 * LAKH)
        slab += (top - start) * 50 * n
    spare = max(0, EXEMPTION - slab_income)
    cut = min(spare, short)
    short -= cut
    long -= min(spare - cut, long)
    gains = short * SHORT_RATE + max(0, long - LONG_LIMIT) * LONG_RATE
    if income <= REBATE_INCOME:
        rebate = min(slab, REBATE_MAX * 1000)
    else:
        rebate = min(slab, max(0, slab + gains - (income - REBATE_INCOME) * 1000))
    return slab + gains - rebate


@njit(cache=True)
def _cut_to(threshold, other, dividends, short, long):
    """Remove income above the threshold: long-term gains first, then short-term, dividends, other."""
    excess = other + dividends + short + long - threshold
    cut = min(long, excess)
    long, excess = long - cut, excess - cut
    cut = min(short, excess)
    short, excess = short - cut, excess - cut
    cut = min(dividends, excess)
    return other - (excess - cut), dividends - cut, short, long


@njit(cache=True)
def _up_to_a_crore(other, dividends, short, long):
    """Tax plus 10% surcharge after marginal relief, in units of 1/100,000 paisa."""
    income = other + dividends + short + long
    before = _before_surcharge(other, dividends, short, long)
    if income <= 50 * LAKH:
        return before * 100
    o, d, s, g = _cut_to(50 * LAKH, other, dividends, short, long)
    return min(before * 110, _before_surcharge(o, d, s, g) * 100 + (income - 50 * LAKH) * 100_000)


@njit(cache=True)
def total_tax(other, dividends, short, long, surcharge):
    """The same as tax._total. Safe in 64 bits up to incomes of about Rs 2,000 crore."""
    income = other + dividends + short + long
    if not surcharge:
        units = _before_surcharge(other, dividends, short, long) * 100
    elif income <= CRORE:
        units = _up_to_a_crore(other, dividends, short, long)
    else:
        o, d, s, g = _cut_to(CRORE, other, dividends, short, long)
        units = min(_before_surcharge(other, dividends, short, long) * 115,
                    _up_to_a_crore(o, d, s, g) + (income - CRORE) * 100_000)
    return (units * 104 + 5_000_000) // 10_000_000


@njit(cache=True)
def set_off(short, long, carry):
    """Taxable gains after this year's losses, then old ones. Also this year's losses left over, and old ones used."""
    left_long = left_short = 0
    if long < 0:
        left_long, long = -long, 0
    if short < 0:
        cut = min(-short, long)
        long -= cut
        left_short, short = -short - cut, 0
    used = 0
    for k in range(8):
        if short + long == 0:
            break
        cut = min(carry[k, 0], long)
        long -= cut
        used += cut
        cut = min(carry[k, 1], short)
        rest = min(carry[k, 1] - cut, long)
        short -= cut
        long -= rest
        used += cut + rest
    return short, long, left_short, left_long, used


@njit(cache=True)
def year_tax(book, short, long, dividends, carry):
    """Tax caused by the portfolio in one year, and old losses used, from this year's net gains."""
    s, g, _, _, used = set_off(short, long, carry)
    return total_tax(book.fixed[0], dividends, s, g, book.fixed[1]) - book.fixed[2], used


@njit(cache=True)
def carry_on(short, long, carry, out):
    """Close a year: `out` becomes the losses that the next year starts with."""
    _, _, left_short, left_long, _ = set_off(short, long, carry)
    short, long = max(0, short), max(0, long + min(0, short)) if long > 0 else 0
    for k in range(8):
        cut = min(carry[k, 0], long)
        long -= cut
        by_short = min(carry[k, 1], short)
        short -= by_short
        rest = min(carry[k, 1] - by_short, long)
        long -= rest
        if k:  # the oldest row has now expired
            out[k - 1, 0] = carry[k, 0] - cut
            out[k - 1, 1] = carry[k, 1] - by_short - rest
    out[7, 0], out[7, 1] = left_long, left_short


# Charges, as decimals of a paisa. Whole charges round them once, as costs.py does.

@njit(cache=True)
def buy_other(value, volatility):
    return value * (BOTH_SIDES + STAMP_DUTY + volatility * (value / DAILY_TRADING) ** 0.5)


@njit(cache=True)
def sell_other(value, volatility):
    """Without the depository charge."""
    return value * (BOTH_SIDES + volatility * (value / DAILY_TRADING) ** 0.5)


@njit(cache=True)
def nearest(x):
    return np.int64(np.rint(x))


@njit(cache=True)
def buy_cost(units, price, volatility):
    value = units * price
    return value + nearest(value * STT) + nearest(buy_other(value, volatility)) if units else 0


# Books

@njit(cache=True)
def note(book, row, kind, share, units, value, stt, other, hold):
    if len(book.log) == 0:
        return  # not wanted
    n = book.entries[0]
    if n == len(book.log):
        raise ValueError("the log is full")
    entry = book.log[n]
    entry[0], entry[1], entry[2], entry[3] = row, kind, share, units
    entry[4], entry[5], entry[6], entry[7] = value, stt, other, hold
    book.entries[0] = n + 1


@njit(cache=True)
def new_lot(book, share, row, units, cost):
    k = book.tail[share]
    if k == book.lot_row.shape[1]:
        raise ValueError("no room for another purchase")
    book.lot_row[share, k], book.lot_units[share, k], book.lot_cost[share, k] = row, units, cost
    book.tail[share] = k + 1
    book.units[share] += units


@njit(cache=True)
def buy(book, row, share, units, price, volatility):
    """Returns what was paid."""
    value = units * price
    stt, other = nearest(value * STT), nearest(buy_other(value, volatility))
    new_lot(book, share, row, units, value + other)
    note(book, row, BUY, share, units, value, stt, other, 0)
    return value + stt + other


@njit(cache=True)
def sell(book, row, share, units, price, volatility):
    """Sell the oldest units. Returns the money left after charges and the tax held back.

    Several sales of a share on one day are charged as one order: each pays what it adds to the day's charges.
    """
    value, before = units * price, book.sold[share] * price
    stt = nearest((before + value) * STT) - nearest(before * STT)
    other = nearest(sell_other(before + value, volatility)) - nearest(sell_other(before, volatility))
    if before == 0:
        other += DEPOSITORY
    proceeds, left, shared, k = value - other, units, 0, book.head[share]
    year = book.year
    while left:
        held, cost = book.lot_units[share, k], book.lot_cost[share, k]
        take = min(held, left)
        left -= take
        used = cost * take // held
        upto = proceeds * (units - left) // units
        gain, shared = upto - shared - used, upto
        year[LONG if row > book.lot_row[share, k] + YEAR else SHORT] += gain
        if take == held:
            k += 1
        else:
            book.lot_units[share, k], book.lot_cost[share, k] = held - take, cost - used
    book.head[share] = k
    book.units[share] -= units
    book.sold[share] += units
    tax_now, _ = year_tax(book, year[SHORT], year[LONG], year[DIVIDENDS], book.carry)
    net = value - stt - other
    hold = min(max(0, tax_now - year[TAX_SO_FAR]), max(0, net))
    year[TAX_SO_FAR] = tax_now
    book.money[HELD] += hold
    note(book, row, SELL, share, units, value, stt, other, hold)
    return net - hold


def make_book(shares, room, other, surcharge, log_rows=0):
    """Empty books. `room` is the most purchases any share can have."""
    def zeros(*shape):
        return np.zeros(shape, dtype=np.int64)

    book = Book(zeros(shares, room), zeros(shares, room), zeros(shares, room), zeros(shares), zeros(shares),
                zeros(shares), zeros(4), zeros(8, 2), zeros(3), zeros(shares), zeros(shares), zeros(shares),
                zeros(shares), zeros(3), zeros(log_rows, 8), zeros(1))
    book.fixed[:] = other, surcharge, total_tax(other, 0, 0, 0, surcharge)
    return book
