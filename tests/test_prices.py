"""Cases 32 to 36 in HAND_WORKED.md. Only test seeds (3,000,001 up) are used here."""
import hashlib
from dataclasses import replace

import numpy as np
import pytest

from taxstudy.prices import DAY_1, MONTH, YEAR, Settings, clustered, simulate

SEED = 3_000_001
MAIN = Settings()
CALM = replace(MAIN, market_volatility=0, share_volatility=0, failure=0)


def returns(paths):
    return paths.price[1:] / paths.price[:-1] - 1


def test_shape_and_starting_price():
    paths = simulate(SEED, MAIN)
    assert DAY_1 == 3 * YEAR
    assert paths.price.shape == (13 * YEAR, 20) and paths.market.shape == (13 * YEAR,)
    assert np.allclose(paths.price[DAY_1], 100, rtol=1e-14) and paths.market[DAY_1] == 100


def test_32_growth_without_noise():
    paths = simulate(SEED, CALM)
    assert np.allclose(paths.price[DAY_1 + YEAR], 111.9447, atol=1e-4)
    assert paths.market[DAY_1 + YEAR] == pytest.approx(111.9447, abs=1e-4)


def test_33_survivors_make_up_for_failures():
    price = simulate(SEED, replace(CALM, failure=0.005)).price
    alive = price[DAY_1 + YEAR] > 0
    assert alive.sum() >= 15
    assert np.allclose(price[DAY_1 + YEAR][alive], 112.5073, atol=1e-4)
    assert np.allclose(price[0] * (1.134 / 1.013) ** 3, 100)  # no failures, so no make-up, before day 1


def test_clustering_matches_a_plain_loop():
    shocks = np.random.default_rng(SEED).standard_normal((50, 2))
    out = clustered(shocks, variance=4.0, alpha=0.05, gamma=0.1, beta=0.8)
    for column in range(2):
        variance = 4.0
        for day in range(50):
            move = variance ** 0.5 * shocks[day, column]
            assert out[day, column] == pytest.approx(move, rel=1e-12)
            # long-run variance 4 needs a constant of 4 x (1 - 0.05 - 0.1/2 - 0.8) = 0.4
            variance = 0.4 + (0.05 + (0.1 if move < 0 else 0)) * move ** 2 + 0.8 * variance


def test_same_seed_same_prices():
    price = simulate(SEED, MAIN).price
    assert np.array_equal(price, simulate(SEED, MAIN).price)
    assert not np.array_equal(price, simulate(SEED + 1, MAIN).price)
    paise = np.rint(price * 100).astype("<i8")
    assert hashlib.sha256(paise.tobytes()).hexdigest() == GOLDEN


def test_more_shares_or_years_extend_the_same_paths():
    base = simulate(SEED, MAIN)
    bigger = simulate(SEED, replace(MAIN, years=20, shares=30))
    assert np.array_equal(bigger.price[:len(base.price), :20], base.price)
    assert np.array_equal(bigger.market[:len(base.market)], base.market)


def test_side_checks_reuse_the_same_draws():
    base, calmer = simulate(SEED, replace(MAIN, failure=0)), simulate(SEED, replace(MAIN, failure=0, share_volatility=0.35))
    assert np.array_equal(base.market, calmer.market)
    # With the market part removed, own moves are the same draws scaled by a constant.
    for share in range(20):
        a, b = returns(base)[:, share], returns(calmer)[:, share]
        assert np.corrcoef(a, b)[0, 1] > 0.98


def test_failures():
    first_days = []
    for seed in range(SEED, SEED + 100):
        low, high = (simulate(seed, replace(MAIN, years=20, failure=f)).price for f in (0.005, 0.012))
        for price in (low, high):
            assert (price[:DAY_1 + 1] > 0).all()  # nobody fails up to and including day 1
            assert (np.diff((price == 0).astype(int), axis=0) >= 0).all()  # and nobody comes back
        assert ((low == 0) <= (high == 0)).all()  # a higher rate only adds failures or brings them forward
        first_days += [int(np.argmax(column == 0)) for column in high.T if column[-1] == 0]
    # 2,000 shares over 20 years at 1.2%: 1 - 0.988^20 = 21.4% fail, about 429, standard error 18
    assert 429 - 4 * 18 < len(first_days) < 429 + 4 * 18


@pytest.mark.parametrize("gap, months", [(0.005, 6), (0.01, 6), (-0.005, 36)])
def test_36_tilts(gap, months):
    settings = replace(MAIN, shares=5, failure=0)
    plain, tilted = simulate(SEED, settings), simulate(SEED, replace(settings, tilt=gap, tilt_months=months))
    extra = returns(tilted) - returns(plain)
    assert np.allclose(extra[:DAY_1 - 1], 0, atol=1e-12)
    steps = np.array([-0.5, -0.25, 0, 0.25, 0.5]) * gap / MONTH
    for start in range(DAY_1, len(plain.price), MONTH):
        # Ranked on what was known the evening before. The return of day d is row d - 1 of `returns`.
        first = start - months * MONTH
        past = (1 + returns(tilted)[max(first - 1, 0):start - 1]).prod(axis=0)
        if first == 0:
            continue  # the very first day's return can't be read back from prices
        expected = np.empty(5)
        expected[np.argsort(past)] = steps
        assert np.allclose(extra[start - 1:start - 1 + MONTH], expected, atol=1e-12)


def test_tilt_skips_failed_shares():
    settings = replace(MAIN, failure=0.2)
    price = simulate(SEED, settings).price
    tilted = simulate(SEED, replace(settings, tilt=0.01, tilt_months=6)).price
    assert np.array_equal(price == 0, tilted == 0)
    start = next(s for s in range(DAY_1, len(price), MONTH) if 3 <= (price[s + MONTH - 1] > 0).sum() <= 15)
    alive = price[start + MONTH - 1] > 0
    known = price[start - 1] > 0
    extra = (tilted[start + 1] / tilted[start] - price[start + 1] / price[start])[alive]
    if (alive == known).all():
        assert extra.sum() == pytest.approx(0, abs=1e-12)
    assert np.abs(extra).max() <= 0.005 / MONTH + 1e-12


def test_settings_come_back_out():
    """Average volatility, correlation and beta over 60 test histories. Wide limits: this catches wiring mistakes."""
    market, share, together, slope = [], [], [], []
    for seed in range(SEED, SEED + 60):
        paths = simulate(seed, replace(MAIN, failure=0))
        r, m = returns(paths), paths.market[1:] / paths.market[:-1] - 1
        market.append(m.var())
        share.append(r.var(axis=0).mean())
        c = np.corrcoef(r.T)
        together.append(c[np.triu_indices(20, 1)].mean())
        slope += [np.cov(column, m)[0, 1] / m.var() for column in r.T]
    assert 0.20 < (np.mean(market) * YEAR) ** 0.5 < 0.24
    assert 0.40 < (np.mean(share) * YEAR) ** 0.5 < 0.49
    assert 0.20 < np.mean(together) < 0.30
    assert np.mean(slope) == pytest.approx(1, abs=0.05) and np.std(slope) == pytest.approx(0.25, abs=0.05)


@pytest.mark.parametrize("bad", [dict(share_volatility=0.2), dict(shares=0), dict(years=0), dict(failure=1),
                                 dict(tilt=0.01), dict(tilt=0.01, tilt_months=37)])
def test_rejects_bad_settings(bad):
    with pytest.raises(ValueError):
        simulate(SEED, replace(MAIN, **bad))


GOLDEN = "to be recorded from the first correct run"
