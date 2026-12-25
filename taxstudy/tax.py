"""One tax year's income tax for a resident individual, new regime, on today's law (see PREREGISTRATION.md, section 4).

Amounts are integer paise. Inside, tax is an exact integer in smaller units and is rounded once, at the end.
"""
from functools import lru_cache
from typing import NamedTuple

LAKH = 100_000 * 100
CRORE = 100 * LAKH

EXEMPTION = 4 * LAKH
SLABS = tuple((4 * LAKH * n, rate) for n, rate in enumerate((0, 50, 100, 150, 200, 250, 300)))  # rates per 1,000
SHORT_RATE, LONG_RATE = 200, 125  # per 1,000
LONG_LIMIT = 125_000 * 100
REBATE_INCOME, REBATE_MAX = 12 * LAKH, 60_000 * 100
CARRY_YEARS = 8


class Loss(NamedTuple):
    year: int  # the tax year it was made in
    long: bool
    amount: int


class Settled(NamedTuple):
    tax: int  # total tax for the year
    portfolio_tax: int  # total tax minus the tax on the other income alone
    carried: tuple  # losses left for later years
    used: int  # carried-forward losses used up this year


def settle(year, other, carried=(), *, st_gain=0, st_loss=0, lt_gain=0, lt_loss=0, dividends=0, surcharge=True):
    amounts = (other, st_gain, st_loss, lt_gain, lt_loss, dividends, *(loss.amount for loss in carried))
    if min(amounts) < 0 or any(type(x) is not int for x in amounts):
        raise ValueError("amounts must be whole paise and not negative")
    if other > 2 * CRORE:
        raise ValueError("other income above Rs 2 crore has a surcharge rate not modelled here")
    if any(loss.year >= year for loss in carried):
        raise ValueError("carried losses must come from earlier years")

    # This year's losses, then old ones by year. Within a year the long-term loss goes first: it has fewer uses.
    old = sorted((loss for loss in carried if loss.year >= year - CARRY_YEARS), key=lambda x: (x.year, not x.long))
    short, long, left, used = st_gain, lt_gain, [], 0
    for loss in (Loss(year, True, lt_loss), Loss(year, False, st_loss), *old):
        rest = loss.amount
        if not loss.long:
            cut = min(rest, short)
            short, rest = short - cut, rest - cut
        cut = min(rest, long)
        long, rest = long - cut, rest - cut
        if loss.year < year:
            used += loss.amount - rest
        if rest:
            left.append(loss._replace(amount=rest))

    tax = _total(other, dividends, short, long, surcharge)
    return Settled(tax, tax - _total(other, 0, 0, 0, surcharge), tuple(sorted(left)), used)


@lru_cache(maxsize=4096)
def _total(other, dividends, short, long, surcharge):
    with_cess = _with_surcharge(other, dividends, short, long, surcharge) * 104  # units of 1/10,000,000 paisa
    return (with_cess + 5_000_000) // 10_000_000


def _with_surcharge(other, dividends, short, long, surcharge):
    """Tax plus surcharge after marginal relief, in units of 1/100,000 paisa."""
    income = other + dividends + short + long
    tax = _before_surcharge(other, dividends, short, long)
    if not surcharge or income <= 50 * LAKH:
        return tax * 100
    threshold, rate = (50 * LAKH, 110) if income <= CRORE else (CRORE, 115)
    excess, parts = income - threshold, []
    for part in (long, short, dividends, other):  # the order income is removed in to reach the threshold
        cut = min(part, excess)
        excess -= cut
        parts.append(part - cut)
    at_threshold = _with_surcharge(*reversed(parts), surcharge)
    return min(tax * rate, at_threshold + (income - threshold) * 100_000)


def _before_surcharge(other, dividends, short, long):
    """Slab tax after rebate, plus tax on gains, in units of 1/1,000 paisa."""
    income = other + dividends + short + long
    slab_income = other + dividends
    slab = sum((min(slab_income, start + 4 * LAKH) - start if rate < 300 else slab_income - start) * rate
               for start, rate in SLABS if slab_income > start)
    spare = max(0, EXEMPTION - slab_income)
    cut = min(spare, short)
    short, long = short - cut, long - min(spare - cut, long)
    gains = short * SHORT_RATE + max(0, long - LONG_LIMIT) * LONG_RATE
    if income <= REBATE_INCOME:
        rebate = min(slab, REBATE_MAX * 1000)
    else:
        rebate = min(slab, max(0, slab + gains - (income - REBATE_INCOME) * 1000))
    return slab + gains - rebate
