"""Simulated daily prices (see PREREGISTRATION.md, section 7). The same seed always gives the same paths."""
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from taxstudy.freeze import check_seed

MONTH, YEAR = 21, 252  # trading days
DAY_1 = 3 * YEAR  # row of the first study day: three years of prices come before it
DISCARDED = 1_000

MARKET_GARCH = dict(alpha=0.0, gamma=0.19, beta=0.874)
OWN_GARCH = dict(alpha=0.09, gamma=0.0, beta=0.87)
MARKET_T, OWN_T = 7, 4  # degrees of freedom
FLOOR = -0.95  # worst daily return, apart from a failure


@dataclass(frozen=True)
class Settings:
    years: int = 10
    shares: int = 20
    market_return: float = 0.134  # a year, arithmetic, dividends included
    dividend: float = 0.013
    market_volatility: float = 0.22
    share_volatility: float = 0.44  # at beta 1
    beta_spread: float = 0.25
    failure: float = 0.005  # chance a year
    tilt: float = 0.0  # best minus worst expected return, a month; negative favours past losers
    tilt_months: int = 0  # how far back shares are ranked


class Paths(NamedTuple):
    price: np.ndarray  # rupees, a row per trading day and a column per share; zero from the day a company fails
    market: np.ndarray  # the market itself, no dividends


def simulate(seed, settings):
    check_seed(seed)
    s = settings
    own_variance = s.share_volatility ** 2 - s.market_volatility ** 2
    if s.years < 1 or s.shares < 1 or own_variance < 0 or not 0 <= s.failure < 1:
        raise ValueError("impossible settings")
    if s.tilt and not 0 < s.tilt_months * MONTH <= DAY_1:
        raise ValueError("shares must be ranked on 1 to 36 months")

    rows = DAY_1 + s.years * YEAR
    # A stream each: 0 for the market, then one per share. Days come last, so more years only add to the end.
    streams = [np.random.Generator(np.random.PCG64([seed, k])) for k in range(s.shares + 1)]
    market_shocks = _shocks(streams[0], MARKET_T, rows)
    beta, luck, own_shocks = np.empty(s.shares), np.empty(s.shares), np.empty((DISCARDED + rows, s.shares))
    for k, stream in enumerate(streams[1:]):
        beta[k] = 1 + s.beta_spread * stream.standard_normal()
        luck[k] = stream.random()
        own_shocks[:, k] = _shocks(stream, OWN_T, rows)
    market = clustered(market_shocks[:, None], s.market_volatility ** 2 / YEAR, **MARKET_GARCH)[DISCARDED:]
    own = clustered(own_shocks, own_variance / YEAR, **OWN_GARCH)[DISCARDED:]

    drift = ((1 + s.market_return) / (1 + s.dividend)) ** (1 / YEAR) - 1
    survives = (1 - s.failure) ** (1 / YEAR)  # chance of getting through one day
    returns = drift + beta * market + own
    returns[DAY_1 + 1:] += (1 + drift) / survives - (1 + drift)  # survivors make up for the failures
    # Row of the failure: day 2 at the earliest, so a share is never bought and lost on the same day.
    fails = np.full(s.shares, rows)
    if s.failure:
        fails = DAY_1 + 1 + np.floor(np.log1p(-luck) / np.log(survives))

    if s.tilt:
        for start in range(DAY_1, rows, MONTH):
            alive = np.flatnonzero(fails >= start)  # known the evening before
            if len(alive) > 1:
                past = np.maximum(returns[start - s.tilt_months * MONTH:start, alive], FLOOR)
                order = alive[np.argsort((1 + past).prod(axis=0))]  # worst first
                returns[start:start + MONTH, order] += np.linspace(-0.5, 0.5, len(order)) * s.tilt / MONTH

    price = np.cumprod(1 + np.maximum(returns, FLOOR), axis=0)
    price *= 100 / price[DAY_1]
    price[np.arange(rows)[:, None] >= fails] = 0
    index = np.cumprod(1 + np.maximum(drift + market[:, 0], FLOOR))
    return Paths(price, index * (100 / index[DAY_1]))


def _shocks(stream, freedom, rows):
    """Student-t draws scaled to a variance of 1."""
    return stream.standard_t(freedom, DISCARDED + rows) * ((freedom - 2) / freedom) ** 0.5


def clustered(shocks, variance, alpha, gamma, beta):
    """GJR-GARCH moves, a row per day, whose long-run daily variance is `variance`. Falls weigh `gamma` more."""
    constant = variance * (1 - alpha - gamma / 2 - beta)
    carry = beta + (alpha + gamma * (shocks < 0)) * shocks ** 2
    variances = np.empty_like(shocks)
    variances[0] = variance
    for day in range(1, len(shocks)):
        variances[day] = constant + carry[day - 1] * variances[day - 1]
    return np.sqrt(variances) * shocks
