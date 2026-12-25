"""Cases 32 to 36 in HAND_WORKED.md. Only test seeds (3,000,001 up) are used here."""
import hashlib
from dataclasses import replace

import numpy as np
import pytest

from taxstudy import prices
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
    assert np.allclose(paths.price[DAY_1], 100, rtol=1e-14) and paths.market[DAY_1] == pytest.approx(100, rel=1e-14)


def test_registered_settings():
    """Section 7 of the pre-registration. The price fingerprint below would also move, but it can be re-recorded."""
    assert MAIN == Settings(years=10, shares=20, market_return=0.134, dividend=0.013, market_volatility=0.22,
                            share_volatility=0.44, beta_spread=0.25, failure=0.005, tilt=0, tilt_months=0)
    assert prices.MARKET_GARCH == dict(alpha=0, gamma=0.19, beta=0.874)
    assert prices.OWN_GARCH == dict(alpha=0.09, gamma=0, beta=0.87)
    assert (prices.MARKET_T, prices.OWN_T, prices.FLOOR, prices.DISCARDED) == (7, 4, -0.95, 1_000)


def test_first_possible_failure_is_day_2():
    price = simulate(SEED, replace(MAIN, shares=200, failure=1 - 1e-15)).price  # a 13% chance each day
    first = (price == 0).argmax(axis=0)
    assert first.min() == DAY_1 + 1


def test_a_failure_is_not_known_before_it_happens():
    """A share failing during a month was still ranked at its start, and one failing the evening before wasn't."""
    settings = replace(MAIN, shares=40, failure=0.9, years=2)
    tried = {"first day": 0, "day before": 0}
    for seed in range(SEED, SEED + 60):
        plain = simulate(seed, settings).price
        for start in range(DAY_1 + MONTH, len(plain) - 1, MONTH):
            for name, day in (("first day", start), ("day before", start - 1)):
                failing = (plain[day - 1] > 0) & (plain[day] == 0)
                left = plain[start + 1] > 0
                if not failing.any() or left.sum() < 2:
                    continue
                tilted = simulate(seed, replace(settings, tilt=0.01, tilt_months=6)).price
                extra = tilted[start + 1, left] / tilted[start, left] - plain[start + 1, left] / plain[start, left]
                ranked = (plain[start - 1] > 0).sum()
                spots = (extra * MONTH / 0.01 + 0.5) * (ranked - 1)  # 0 for the worst, ranked - 1 for the best
                assert np.allclose(spots, np.rint(spots), atol=1e-6)
                assert len(set(np.rint(spots))) == left.sum()
                tried[name] += 1
        if min(tried.values()) >= 3:
            return
    pytest.fail(f"too few cases: {tried}")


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
    # A month that starts with some shares failed and loses none that day: the survivors' tilts still add to zero.
    alive = price > 0
    start = next(s for s in range(DAY_1 + MONTH, len(price), MONTH)
                 if alive[s - 1].sum() <= 15 and (alive[s - 1] == alive[s + 1]).all())
    left = alive[start]
    extra = tilted[start + 1, left] / tilted[start, left] - price[start + 1, left] / price[start, left]
    assert extra.sum() == pytest.approx(0, abs=1e-12)
    assert np.ptp(extra) == pytest.approx(0.01 / MONTH)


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


# Recorded on Windows from the first run that passed the tests above. Other systems must give the same prices.
GOLDEN = "c483b981d3b8873966adac262a96fe8b0bafccd59dd91d98f68d9ac4426f4b2e"
