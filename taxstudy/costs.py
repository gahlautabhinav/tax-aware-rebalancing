"""What one order costs, in integer paise (see PREREGISTRATION.md, section 5).

STT is returned separately because tax law ignores it: the other charges go into the cost or come off the proceeds.
Pass a share's combined value for the day, because price impact and the depository charge are per share per day.
"""
from typing import NamedTuple

STT = 0.001
STAMP_DUTY = 0.00015  # purchases only
EXCHANGE = 3.0699 / 100_000
SEBI = 10 / 10_000_000
GST = 0.18  # on the exchange and SEBI fees
HALF_SPREAD = 0.0005
DEPOSITORY = 20 * 100  # each share sold, each day
DAILY_TRADING = 200 * 10_000_000 * 100  # Rs 200 crore

BOTH_SIDES = (EXCHANGE + SEBI) * (1 + GST) + HALF_SPREAD


class Charges(NamedTuple):
    stt: int
    other: int


def buy(value, volatility):
    return _charges(value, volatility, BOTH_SIDES + STAMP_DUTY, 0)


def sell(value, volatility):
    return _charges(value, volatility, BOTH_SIDES, DEPOSITORY)


def _charges(value, volatility, rate, fixed):
    """`volatility` is the share's own daily volatility, for example 0.02."""
    if type(value) is not int or value <= 0 or not volatility >= 0:
        raise ValueError("value must be positive whole paise and volatility not negative")
    impact = volatility * (value / DAILY_TRADING) ** 0.5
    return Charges(round(value * STT), round(value * (rate + impact)) + fixed)
