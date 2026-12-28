"""The simple habits, steps 0 to 6 (see PREREGISTRATION.md, section 6): placing money, selling down, harvesting."""
import numpy as np
from numba import njit

from taxstudy.core import (BOTH_SIDES, CASH, DAILY_TRADING, DEPOSITORY, DIVIDENDS, LONG, SHORT, STAMP_DUTY, STT, YEAR,
                           buy, buy_cost, buy_other, make_book, new_lot, sell, sell_other, year_tax)

__all__ = ["best_harvest", "make_book", "new_lot"]

LATER_TAX = 0.13  # 12.5% and cess
RESTART = 0.0078  # restarting the 12 months: 7.8 points of extra tax on an assumed 10% rise
SMALLEST = 2.0  # paise. A smaller net benefit can come from rounding tax alone, and would repeat almost without end


# Placing money. Money is planned first and spent at the end of the check, when the day's sales are known.

@njit(cache=True)
def place_equally(book, alive):
    share_of = book.money[CASH] // max(1, alive.sum())
    if share_of > 0:
        for i in range(len(alive)):
            if alive[i]:
                _place(book, i, share_of)


@njit(cache=True)
def place_lowest_first(book, alive):
    """Raise the lowest-value shares together until the cash is used."""
    cash = book.money[CASH]
    who = np.flatnonzero(alive)
    if cash <= 0 or len(who) == 0:
        return
    who = who[np.argsort(book.worth[who], kind="mergesort")]
    count, below = 1, book.worth[who[0]]  # shares being raised, and their total value
    while count < len(who) and book.worth[who[count]] * count - below < cash:
        below += book.worth[who[count]]
        count += 1
    for k in range(count):
        i = who[k]
        amount = (cash + below - book.worth[i] * count) // count
        if amount > 0:
            _place(book, i, amount)


@njit(cache=True)
def _place(book, i, amount):
    book.money[CASH] -= amount
    book.plan[i] += amount
    book.worth[i] += amount


@njit(cache=True)
def spend(book, row, amounts, alive, price, volatility):
    """Buy whole units with the money set aside, then one unit at a time of the lowest-value share affordable.

    Shares sold today can't be bought today. Their money waits for tomorrow in `later`.
    """
    n = len(alive)
    bought, paid = np.zeros(n, np.int64), np.zeros(n, np.int64)
    cash = book.money[CASH]
    for i in range(n):
        money = amounts[i]
        amounts[i] = 0
        if money == 0:
            continue
        if not alive[i]:
            cash += money
            continue
        if book.sold[i]:
            book.later[i] += money
            continue
        value = float(money)
        rate = 1 + STT + BOTH_SIDES + STAMP_DUTY + volatility[i] * (value / DAILY_TRADING) ** 0.5
        units = int(value / (price[i] * rate)) + 2  # a little too many, then down to what the money covers
        while units and buy_cost(units, price[i], volatility[i]) > money:
            units -= 1
        bought[i], paid[i] = units, buy_cost(units, price[i], volatility[i])
        cash += money - paid[i]
    while True:
        pick, lowest = -1, 0
        for i in range(n):
            if not alive[i] or book.sold[i] or price[i] > cash:
                continue
            value = (book.units[i] + bought[i]) * price[i]
            if pick >= 0 and value >= lowest:
                continue
            if buy_cost(bought[i] + 1, price[i], volatility[i]) - paid[i] <= cash:
                pick, lowest = i, value
        if pick < 0:
            break
        bought[pick] += 1
        cost = buy_cost(bought[pick], price[pick], volatility[pick])
        cash -= cost - paid[pick]
        paid[pick] = cost
    book.money[CASH] = cash
    for i in range(n):
        if bought[i]:
            buy(book, row, i, bought[i], price[i], volatility[i])


# Selling down

@njit(cache=True)
def portfolio(book):
    return book.worth.sum() + book.money[CASH]


@njit(cache=True)
def largest_first(book, alive):
    """Living shares in order of value. Every target is equal, so this is also the order of excess."""
    who = np.flatnonzero(alive)
    return who[np.argsort(-book.worth[who], kind="mergesort")]


@njit(cache=True)
def sell_now(book, row, i, units, price, volatility):
    if units > 0:
        book.money[CASH] += sell(book, row, i, units, price[i], volatility[i])
        book.worth[i] -= units * price[i]


@njit(cache=True)
def sell_down(book, row, alive, price, volatility, line, to, wait):
    """Each share above `line` x target is sold down to `to` x target. `wait` stops at a short-term gain."""
    count = alive.sum()
    for i in largest_first(book, alive):
        target = portfolio(book) / count
        if book.worth[i] > line * target:
            units = min(book.units[i], int((book.worth[i] - to * target) / price[i]))
            if wait:
                units = min(units, _before_short_term_gain(book, row, i, price[i]))
            sell_now(book, row, i, units, price, volatility)


@njit(cache=True)
def _before_short_term_gain(book, row, i, price):
    """Units ahead of the first purchase that is both short-term and in gain."""
    units = 0
    for k in range(book.head[i], book.tail[i]):
        if row <= book.lot_row[i, k] + YEAR and price * book.lot_units[i, k] > book.lot_cost[i, k]:
            break
        units += book.lot_units[i, k]
    return units


# Harvesting

@njit(cache=True)
def harvest(book, row, alive, price, volatility, only_losses):
    """Sell the share and quantity with the highest net benefit while it is above SMALLEST, recalculate, repeat.

    Rebuys happen tomorrow."""
    n = len(alive)
    while True:
        best, share, units = SMALLEST, -1, 0
        for i in range(n):
            if alive[i] and book.units[i]:
                benefit, count = best_harvest(book, i, row, price[i], volatility[i], only_losses)
                if benefit > best:
                    best, share, units = benefit, i, count
        if share < 0:
            return
        book.later[share] += max(0, _harvest_sale(book, row, share, units, price, volatility))


@njit(cache=True)
def _harvest_sale(book, row, i, units, price, volatility):
    money = sell(book, row, i, units, price[i], volatility[i])
    if money < 0:  # charges above the proceeds of a tiny sale come out of cash
        book.money[CASH] += money
    return money


@njit(cache=True)
def best_harvest(book, i, row, price, volatility, only_losses):
    """The number of units, counted from the oldest, with the highest net benefit (in paise), or 0.0 and 0.

    Every quantity is a candidate. Whole ranges are skipped when even an optimistic estimate can't beat the best so far:
    within one purchase, gains and charges move one way with quantity, and tax never falls when a gain rises.
    """
    year, carry = book.year, book.carry
    s0, g0, d0 = year[SHORT], year[LONG], year[DIVIDENDS]
    tax0, used0 = year_tax(book, s0, g0, d0, carry)
    before, prior = float(book.sold[i] * price), float(book.later[i] + book.plan[i])  # all bought as one order tomorrow
    fixed = 0.0 if book.sold[i] else float(DEPOSITORY)
    sold_before, bought_before = sell_other(before, volatility), buy_other(prior, volatility)

    best, best_units = 0.0, 0
    stack = np.empty((64, 2), np.int64)
    long_units = long_cost = short_units = short_cost = 0.0  # purchases already passed
    passed = 0
    for k in range(book.head[i], book.tail[i]):
        units, cost = book.lot_units[i, k], float(book.lot_cost[i, k])
        each = cost / units
        is_long = row > book.lot_row[i, k] + YEAR
        stack[0, 0], stack[0, 1], depth = passed + 1, passed + units, 1
        while depth:
            depth -= 1
            low, high = stack[depth, 0], stack[depth, 1]
            v_low, v_high = low * float(price), high * float(price)
            fee_low = sell_other(before + v_low, volatility) - sold_before + fixed
            fee_high = sell_other(before + v_high, volatility) - sold_before + fixed
            if low == high:
                per_unit = price - fee_low / low
                inside = low - passed
                short = short_units * per_unit - short_cost
                long = long_units * per_unit - long_cost
                if is_long:
                    long += inside * (per_unit - each)
                else:
                    short += inside * (per_unit - each)
                if only_losses and short + long >= 0:
                    continue
                tax, used = year_tax(book, s0 + np.int64(np.rint(short)), g0 + np.int64(np.rint(long)), d0, carry)
                out = v_low * STT + fee_low
                back = v_low - out
                worth = (tax0 - tax + LATER_TAX * (short + long) - LATER_TAX * (used - used0) - out
                         - _rebuy(back, prior, bought_before, volatility) - RESTART * back)
                if worth > best or (worth == best and 0 < low < best_units):
                    best, best_units = worth, low
                continue
            # Charges per unit: the fixed part falls with quantity, the impact part rises.
            cheap = (fee_low - fixed) / low + fixed / high
            dear = (fee_high - fixed) / high + fixed / low
            a, b = low - passed, high - passed
            u_high, u_low = price - cheap, price - dear
            in_high = max(a * (u_high - each), b * (u_high - each))
            in_low = min(a * (u_low - each), b * (u_low - each))
            short_low, short_high = short_units * u_low - short_cost, short_units * u_high - short_cost
            long_low, long_high = long_units * u_low - long_cost, long_units * u_high - long_cost
            if is_long:
                long_low, long_high = long_low + in_low, long_high + in_high
            else:
                short_low, short_high = short_low + in_low, short_high + in_high
            gain = short_high + long_high
            if only_losses:
                if short_low + long_low >= 0:
                    continue
                gain = min(gain, 0.0)
            tax, used = year_tax(book, s0 + np.int64(np.floor(short_low)), g0 + np.int64(np.floor(long_low)), d0, carry)
            out = v_low * STT + fee_low
            back = v_low - out
            hope = (tax0 - tax + LATER_TAX * gain - LATER_TAX * (used - used0) - out
                    - _rebuy(back, prior, bought_before, volatility) - RESTART * back) + 4  # paise, for rounding
            if hope < best:
                continue
            middle = (low + high) // 2
            stack[depth, 0], stack[depth, 1] = low, middle
            stack[depth + 1, 0], stack[depth + 1, 1] = middle + 1, high  # looked at first: gains favour the far end
            depth += 2
        passed += units
        if is_long:
            long_units, long_cost = long_units + units, long_cost + cost
        else:
            short_units, short_cost = short_units + units, short_cost + cost
    return best, best_units


@njit(cache=True)
def _rebuy(value, prior, prior_other, volatility):
    """Charges for buying `value` tomorrow, on top of what is already planned for that share."""
    if value <= 0:
        return 0.0
    return value * STT + buy_other(prior + value, volatility) - prior_other
