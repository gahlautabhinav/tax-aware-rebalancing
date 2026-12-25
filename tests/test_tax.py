"""Cases worked by hand in HAND_WORKED.md. Rupees in the tests, integer paise in the engine."""
import random

import pytest

from taxstudy.tax import Loss, settle

L = 100_000


def p(rupees):
    return round(rupees * 100)


def run(other=30 * L, year=1, carried=(), surcharge=True, **amounts):
    return settle(year, p(other), tuple(carried), surcharge=surcharge, **{k: p(v) for k, v in amounts.items()})


@pytest.mark.parametrize("case, kwargs, total, portfolio", [
    ("1", {}, 499_200, 0),
    ("2", dict(lt_gain=2_408_318), 875_634.47, 376_434.47),
    ("2b", dict(lt_gain=2_408_318, surcharge=False), 796_031.34, 296_831.34),
    ("3", dict(lt_gain=2_020_000), 763_750, 264_550),
    ("4a", dict(lt_gain=7_000_000), 1_532_245, 1_033_045),
    ("4b", dict(lt_gain=7_010_000), 1_542_645, 1_043_445),
    ("4c", dict(lt_gain=9_000_000), 1_900_892.50, 1_401_692.50),
    ("5a", dict(st_gain=1_500_000, lt_gain=550_000), 911_950, 412_750),
    ("5b", dict(st_gain=2_020_000, lt_gain=10_000), 946_400, 447_200),
    ("6", dict(dividends=50_000), 514_800, 15_600),
    ("7", dict(st_gain=23_750), 504_140, 4_940),
    ("16", dict(other=2 * L, dividends=50_000, st_gain=100_000, lt_gain=200_000), 3_250, 3_250),
    ("17", dict(other=2 * L, dividends=400_000, st_gain=100_000), 20_800, 20_800),
    ("18", dict(other=2 * L, dividends=400_000, lt_gain=800_000), 98_150, 98_150),
    ("19", dict(other=2 * L, dividends=400_000, lt_gain=605_000), 62_400, 62_400),
])
def test_tax(case, kwargs, total, portfolio):
    result = run(**kwargs)
    assert (result.tax, result.portfolio_tax) == (p(total), p(portfolio))


def test_8_long_term_gain_beyond_the_limit():
    extra = run(lt_gain=125_000 + 23_750).tax - run(lt_gain=125_000).tax
    assert extra == p(3_087.50)


@pytest.mark.parametrize("case, kwargs, portfolio, carried, used", [
    ("9", dict(st_gain=100_000, st_loss=150_000, lt_gain=300_000), 16_250, [], 0),
    ("10", dict(st_gain=100_000, lt_loss=40_000), 20_800, [Loss(1, True, p(40_000))], 0),
    ("11", dict(lt_gain=120_000, st_loss=50_000), 0, [], 0),
    ("12", dict(lt_gain=50_000, lt_loss=30_000, st_loss=40_000), 0, [Loss(1, False, p(20_000))], 0),
    ("13, year 9", dict(year=9, st_gain=50_000, carried=[Loss(1, False, p(50_000))]), 0, [], 50_000),
    ("13, year 10", dict(year=10, st_gain=50_000, carried=[Loss(1, False, p(50_000))]), 10_400, [], 0),
    ("14", dict(year=3, st_gain=25_000, carried=[Loss(2, False, p(30_000)), Loss(1, False, p(20_000))]),
     0, [Loss(2, False, p(25_000))], 25_000),
    ("15", dict(year=2, lt_gain=125_000, carried=[Loss(1, True, p(30_000))]), 0, [], 30_000),
])
def test_losses(case, kwargs, portfolio, carried, used):
    result = run(**kwargs)
    assert result.portfolio_tax == p(portfolio)
    assert list(result.carried) == carried
    assert result.used == p(used)


@pytest.mark.parametrize("other", [2 * L, 30 * L])
@pytest.mark.parametrize("kind", ["st_gain", "lt_gain", "dividends"])
def test_tax_never_falls_when_income_rises(other, kind):
    rng = random.Random(1)
    for _ in range(300):
        rest = {k: rng.choice([0, 50_000, 900_000, 1_990_000, 6_980_000]) for k in ("st_gain", "lt_gain", "dividends")}
        for top in (0, 390_000, 1_190_000, 4_990_000, 9_990_000):
            rest[kind] = max(0, top - other + rng.randrange(20_000))
            low = run(other=other, **rest).tax
            rest[kind] += rng.randrange(1, 5_000)
            assert run(other=other, **rest).tax >= low


def test_losses_are_conserved():
    """Every rupee of loss is used against a gain, carried forward or expired."""
    rng = random.Random(2)
    for _ in range(2_000):
        a = {k: rng.randrange(200_000) for k in ("st_gain", "st_loss", "lt_gain", "lt_loss")}
        old = [Loss(rng.randrange(1, 12), rng.random() < 0.5, p(rng.randrange(1, 80_000))) for _ in range(3)]
        result = run(year=12, carried=old, **a)
        live = sum(x.amount for x in old if x.year >= 4)
        kept_old = sum(x.amount for x in result.carried if x.year < 12)
        assert result.used == live - kept_old
        gains_left = p(a["st_gain"] + a["lt_gain"] - a["st_loss"] - a["lt_loss"]) - live
        assert sum(x.amount for x in result.carried) >= -gains_left


@pytest.mark.parametrize("bad", [
    dict(st_gain=-1), dict(lt_loss=-1), dict(other=200 * L + 1), dict(carried=[Loss(2, False, 100)]),
])
def test_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        run(**bad)
