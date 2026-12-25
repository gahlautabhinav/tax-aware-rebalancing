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
    ("4d", dict(lt_gain=6_990_000), 1_530_815, 1_031_615),
    ("5a", dict(st_gain=1_500_000, lt_gain=550_000), 911_950, 412_750),
    ("5b", dict(st_gain=2_020_000, lt_gain=10_000), 946_400, 447_200),
    ("6", dict(dividends=50_000), 514_800, 15_600),
    ("7", dict(st_gain=23_750), 504_140, 4_940),
    ("20", dict(year=5, st_gain=1_200_000, st_loss=200_000, lt_gain=1_800_000, lt_loss=100_000, dividends=60_000,
                carried=[Loss(2, False, p(150_000)), Loss(4, True, p(80_000))]), 977_977, 478_777),
    ("20, no surcharge", dict(year=5, st_gain=1_200_000, st_loss=200_000, lt_gain=1_800_000, lt_loss=100_000,
                              dividends=60_000, carried=[Loss(2, False, p(150_000)), Loss(4, True, p(80_000))],
                              surcharge=False), 889_070, 389_870),
    ("21", dict(st_gain=500_000, lt_gain=6_540_000, dividends=40_000), 1_666_353, 1_167_153),
    ("22", dict(other=2 * L, dividends=90_000, st_gain=70_000, lt_gain=310_000, lt_loss=15_000), 16_900, 16_900),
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
    ("23", dict(year=2, st_gain=50_000, st_loss=30_000, carried=[Loss(1, False, p(40_000))]),
     0, [Loss(1, False, p(20_000))], 20_000),
    ("24", dict(year=3, lt_gain=40_000, carried=[Loss(1, False, p(30_000)), Loss(2, True, p(30_000))]),
     0, [Loss(2, True, p(20_000))], 40_000),
    ("25", dict(year=2, lt_gain=40_000, carried=[Loss(1, False, p(30_000)), Loss(1, True, p(30_000))]),
     0, [Loss(1, False, p(20_000))], 40_000),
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
        rest |= {k: rng.choice([0, 0, rng.randrange(300_000)]) for k in ("st_loss", "lt_loss")}
        carried = [Loss(rng.randrange(1, 12), rng.random() < 0.5, p(rng.randrange(200_000))) for _ in range(rng.randrange(3))]
        for top in (0, 390_000, 1_190_000, 4_990_000, 9_990_000):
            rest[kind] = max(0, top - other + rng.randrange(20_000))
            low = run(other=other, year=12, carried=carried, **rest).tax
            rest[kind] += rng.randrange(1, 5_000)
            assert run(other=other, year=12, carried=carried, **rest).tax >= low


def test_losses_are_conserved():
    """Every rupee of loss is used against a gain, carried forward or expired."""
    rng = random.Random(2)
    for _ in range(2_000):
        a = {k: rng.randrange(200_000) for k in ("st_gain", "st_loss", "lt_gain", "lt_loss")}
        old = [Loss(rng.randrange(1, 12), rng.random() < 0.5, p(rng.randrange(1, 80_000))) for _ in range(3)]
        result = run(year=12, carried=old, **a)
        live = [x for x in old if x.year >= 4]
        short = p(a["st_loss"]) + sum(x.amount for x in live if not x.long)
        long = p(a["lt_loss"]) + sum(x.amount for x in live if x.long)
        # The most that can be absorbed: long-term losses reach only long-term gains.
        absorbed = min(short + long, p(a["st_gain"] + a["lt_gain"]), short + p(a["lt_gain"]))
        assert sum(x.amount for x in result.carried) == short + long - absorbed
        assert result.used == sum(x.amount for x in live) - sum(x.amount for x in result.carried if x.year < 12)


def test_26_rounds_to_the_nearest_paisa():
    assert settle(1, p(30 * L), st_gain=3).portfolio_tax == 1
    assert settle(1, p(30 * L), st_gain=2).portfolio_tax == 0


@pytest.mark.parametrize("bad", [
    dict(st_gain=-1), dict(lt_loss=-1), dict(other=200 * L + 1), dict(carried=[Loss(2, False, 100)]),
    dict(year=2, carried=[Loss(1, False, -100)]), dict(year=2, carried=[Loss(1, False, 1.5)]),
])
def test_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        run(**bad)
