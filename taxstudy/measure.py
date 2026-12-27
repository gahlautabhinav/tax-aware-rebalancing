"""What each history contributes, and what all of them say together (PREREGISTRATION.md, section 8).

Until N is committed, nothing here may be printed or saved for more than one step of a history.
"""
import math

import numpy as np
from numba import njit

from taxstudy.core import BUY, FAILED, MONEY, SELL, TAX, YEAR
from taxstudy.engine import check_row
from taxstudy.prices import DAY_1

FIGURES = ("final wealth", "before the final sale", "yearly volatility", "largest weight", "tax", "charges", "trades")
RESAMPLES, RESAMPLE_SEED = 2_000, 4_000_001
BANDS = ("loss", "tie", "small gain", "win")
RUIN = 1e200


@njit(cache=True)
def outcome(price, log, snaps):
    """The FIGURES of one run, from its trade log, its cash and the prices. Amounts in paise."""
    shares, last = price.shape[1], len(price) - 1
    units, traded = np.zeros(shares, np.int64), np.full((shares, 2), -1)
    tax = charges = trades = 0
    largest = before = wealth = 0.0
    count, mean, squares = 0, 0.0, 0.0  # of daily returns, updated one at a time
    e = s = 0
    for row in range(DAY_1, last + 1):
        money, today = 0, 0
        while e < len(log) and log[e, 0] == row:
            _, kind, i, n, value, stt, other, _ = log[e]
            e += 1
            if kind == MONEY:
                money += value
            elif kind == TAX:
                tax += value
            elif kind == BUY or kind == SELL:
                charges += stt + other
                if traded[i, int(kind == BUY)] != row:
                    traded[i, int(kind == BUY)] = row
                    trades += 1
                if row < last:  # the final sale comes after the last day is measured
                    units[i] += n if kind == BUY else -n
            elif kind == FAILED:
                units[i] = 0
        while s < len(snaps) and snaps[s, 0] <= row and not (row == last and s == len(snaps) - 1):
            s += 1
        now = snaps[s - 1]
        cash = now[2] + now[3] + now[4] - now[5] - now[7]
        top = 0
        for i in range(shares):
            value = units[i] * price[row, i]
            today += value
            top = max(top, value)
        previous, wealth = wealth, float(today + cash)
        if top:
            largest = max(largest, top / (today + now[2] + now[4]))
        if row > DAY_1 and previous > 0:
            count += 1
            step = (wealth - money) / previous - 1 - mean
            mean += step / count
            squares += step * ((wealth - money) / previous - 1 - mean)
        before = wealth
    end = snaps[-1]
    final = max(0, end[2] + end[3] + end[4] - end[5])
    volatility = (squares / (count - 1) * YEAR) ** 0.5 if count > 1 else 0.0
    return np.array([float(final), before, volatility, largest, float(tax), float(charges), float(trades)])


def payments(amount, monthly, years):
    """[(amount, years until the last day)] of all money paid in."""
    last = DAY_1 + years * YEAR - 1
    new = round(amount * monthly)
    checks = [(new, (last - check_row(y, m)) / YEAR) for y in range(1, years + 1) for m in range(12)]
    return [(amount, (last - DAY_1) / YEAR), *(checks if new else [])]


def usefulness(wealth, caution):
    """Wealth^(1 - caution). Ending with nothing is infinitely bad: RUIN stands for that, and survives averaging."""
    wealth = np.asarray(wealth, dtype=float)
    return np.where(wealth > 0, np.maximum(wealth, 1e-9) ** (1 - caution), RUIN)


def guaranteed(average, caution):
    """The certain amount as good as an average usefulness. Constant relative risk aversion, caution above 1."""
    return np.where(np.asarray(average) > 1e100, 0.0, np.asarray(average) ** (1 / (1 - caution)))


def yearly(amount, paid):
    """The constant yearly return, in %, at which the money paid in grows to `amount`."""
    paid_in, years = np.array(paid, dtype=float).T
    target = np.log(np.maximum(amount, 1e-300))
    growth = np.zeros(np.shape(amount))  # log of 1 + return
    for _ in range(40):
        total = slope = 0.0
        for money, time in zip(paid_in, years):
            part = money * np.exp(np.clip(growth * time, -700, 700))
            total, slope = total + part, slope + time * part
        change = (np.log(total) - target) * total / slope
        growth = np.maximum(growth - change, -600)
        if np.all(np.abs(change) < 1e-13) or np.all(growth == -600):
            break
    return np.where(np.asarray(amount) > 0, np.expm1(growth) * 100, -100.0)


def resampled(columns):
    """The average of each column over 2,000 draws of whole histories. Rows are histories, so a row stays together."""
    n = len(columns)
    draws, averages = np.random.Generator(np.random.PCG64(RESAMPLE_SEED)), np.empty((RESAMPLES, columns.shape[1]))
    for first in range(0, RESAMPLES, 50):
        times = np.array([np.bincount(draws.integers(0, n, n), minlength=n) for _ in range(50)], dtype=float)
        averages[first:first + 50] = times @ columns / n
    return averages


def rates(wealth, cautions, paid):
    """% a year of the guaranteed amounts: for all histories together, and in each of the 2,000 draws.

    `wealth` has a row per history. Column k is scored at caution level `cautions[k]`.
    """
    cautions, scale = np.asarray(cautions, dtype=float), max(1.0, float(np.median(wealth)))
    useful = usefulness(np.asarray(wealth) / scale, cautions)
    whole = guaranteed(useful.mean(axis=0), cautions) * scale
    drawn = guaranteed(resampled(useful), cautions) * scale
    return whole, yearly(whole, paid), yearly(drawn, paid)


def gap(before, after):
    """[gap, low, high] in % a year, from two (rate, rates in each draw)."""
    low, high = np.percentile(after[1] - before[1], [2.5, 97.5])
    return [float(after[0] - before[0]), float(low), float(high)]


def standard_error(wealth, caution, paid):
    """Of the gap between two steps, as text with 6 decimals. `wealth` has a row per history and a column per step."""
    _, _, drawn = rates(wealth, (caution, caution), paid)
    return f"{(drawn[:, 1] - drawn[:, 0]).std(ddof=1):.6f}"


def band(value):
    value = round(value, 6)
    return BANDS[3 if value >= 0.25 else 2 if value >= 0.10 else 1 if value > -0.10 else 0]


def verdict(low, high):
    first, last = BANDS.index(band(low)), BANDS.index(band(high))
    return BANDS[first] if first == last else "unclear: " + ", ".join(BANDS[first:last + 1])


def beside(figures):
    """What is shown beside the main measure, for one step. `figures` has a row per history and FIGURES as columns."""
    final, averages = np.sort(figures[:, 0]), figures.mean(axis=0)
    return {"average final wealth": averages[0], "median final wealth": np.median(final),
            "worst 5%": final[:math.ceil(len(final) / 20)].mean(), **dict(zip(FIGURES[1:], averages[1:]))}
