"""The statistics behind the realism checks, on made-up numbers with known answers. No simulated prices here."""
import numpy as np
import pytest

from scripts import realism
from scripts.realism import autocorrelation, excess_kurtosis, judge, measure, monthly, pair_correlation, tail_index
from taxstudy.prices import DAY_1, YEAR, Paths, Settings

RNG = np.random.default_rng(3_000_001)


def test_autocorrelation():
    # mean 0: products of neighbours are -1 each, five of them, over six squares
    assert autocorrelation(np.array([1.0, -1, 1, -1, 1, -1]), 1) == pytest.approx(-5 / 6)
    noise = RNG.standard_normal(100_000)
    chain = np.empty(100_000)
    chain[0] = 0
    for i in range(1, len(chain)):
        chain[i] = 0.5 * chain[i - 1] + noise[i]
    assert autocorrelation(chain, 1) == pytest.approx(0.5, abs=0.02)
    assert autocorrelation(chain, 2) == pytest.approx(0.25, abs=0.02)


def test_excess_kurtosis():
    assert excess_kurtosis(np.array([1.0, -1, 1, -1])) == pytest.approx(-2)  # 1 / 1 - 3
    assert excess_kurtosis(RNG.standard_normal(400_000)) == pytest.approx(0, abs=0.05)


def test_tail_index_of_a_known_power_law():
    assert tail_index(RNG.uniform(size=400_000) ** (-1 / 3)) == pytest.approx(3, abs=0.1)


def test_pair_correlation():
    common, own = RNG.standard_normal((200_000, 1)), RNG.standard_normal((200_000, 3))
    assert pair_correlation(common + 3 ** 0.5 * own) == pytest.approx(0.25, abs=0.01)


def test_monthly_compounds_21_days():
    r = np.full((42, 2), 0.01)
    assert monthly(r) == pytest.approx(np.full((2, 2), 1.01 ** 21 - 1))


def test_measure_and_judge_on_hand_made_prices():
    """Three shares over one year: one doubles, one falls by half, one fails on the 101st study day."""
    rows = DAY_1 + YEAR
    wobble = 1 + 0.001 * np.sin(np.arange(rows) ** 2)
    wobble[[DAY_1, -1]] = 1
    since = np.clip(np.arange(rows) - DAY_1, 0, None) / (YEAR - 1)
    price = 100 * np.stack([2 ** since, 0.5 ** since, np.ones(rows)], axis=1) * wobble[:, None]
    price[DAY_1 + 100:, 2] = 0
    found = measure(Paths(price, 100 * 1.2 ** since * wobble))
    assert list(found["whole_period"]) == pytest.approx([1.0, -0.5, -1.0])
    assert list(found["beat_market"]) == [True, False, False]
    assert found["failures"] == 1
    assert found["days_at_risk"] == 251 + 251 + 100
    assert len(found["tails"]) == 2  # the failed share is left out
    failed_part = price[DAY_1 + 1:DAY_1 + 100, 2] / price[DAY_1:DAY_1 + 99, 2] - 1
    others = price[DAY_1 + 1:, :2] / price[DAY_1:-1, :2] - 1
    assert found["daily_return"] == pytest.approx((others.sum() + failed_part.sum() - 1) / 602)


def test_registered_run():
    assert (realism.FIRST_SEED, realism.HISTORIES) == (2_000_001, 200)


def slow_measure(price, index):
    """Every figure again, in plain loops written from the pre-registration."""
    days, shares = range(DAY_1, len(price)), price.shape[1]
    mean = lambda x: sum(x) / len(x)  # noqa: E731

    def correlation(x, y):
        a, b = mean(x), mean(y)
        top = sum((i - a) * (j - b) for i, j in zip(x, y))
        return top / (sum((i - a) ** 2 for i in x) * sum((j - b) ** 2 for j in y)) ** 0.5

    def auto(x, lag):
        a = mean(x)
        return sum((x[i] - a) * (x[i - lag] - a) for i in range(lag, len(x))) / sum((i - a) ** 2 for i in x)

    def kurtosis(x):
        a = mean(x)
        return mean([(i - a) ** 4 for i in x]) / mean([(i - a) ** 2 for i in x]) ** 2 - 3

    def by_month(x):
        out = []
        for first in range(0, len(x), 21):
            growth = 1
            for i in x[first:first + 21]:
                growth *= 1 + i
            out.append(growth - 1)
        return out

    def hill(x):
        size = sorted((abs(i) for i in x), reverse=True)
        k = len(x) * 5 // 100
        return 1 / mean([np.log(i / size[k]) for i in size[:k]])

    def average_pair(series):
        return mean([correlation(series[i], series[j]) for i in range(len(series)) for j in range(i)])

    m = [index[d] / index[d - 1] - 1 for d in days]
    kept = [[price[d, k] / price[d - 1, k] - 1 for d in days] for k in range(shares) if price[-1, k] > 0]
    months = [range(first, first + 21) for first in range(0, len(m), 21)]
    calm_to_wild = sorted(months, key=lambda month: np.std([m[d] for d in month]))
    wild = [d for month in calm_to_wild[-(len(months) // 5):] for d in month]
    whole = [price[-1, k] / price[DAY_1, k] - 1 for k in range(shares)]
    at_risk = [price[d, k] / price[d - 1, k] - 1 for d in days[1:] for k in range(shares) if price[d - 1, k] > 0]
    return dict(
        next_day=auto(m, 1), abs_1=auto([abs(i) for i in m], 1), abs_20=auto([abs(i) for i in m], 20),
        tails=[hill(x) for x in kept],
        kurtosis_market=(kurtosis(m), kurtosis(by_month(m))),
        kurtosis_shares=(mean([kurtosis(x) for x in kept]), mean([kurtosis(by_month(x)) for x in kept])),
        leverage=correlation(m[:-1], [i ** 2 for i in m[1:]]),
        market_volatility=(sum((i - mean(m)) ** 2 for i in m) / (len(m) - 1) * 252) ** 0.5,
        together=average_pair(kept), together_turbulent=average_pair([[x[d] for d in wild] for x in kept]),
        whole_period=whole, beat_market=[i > index[-1] / index[DAY_1] - 1 for i in whole],
        daily_return=mean(at_risk), failures=shares - len(kept), days_at_risk=len(at_risk),
    )


def test_measure_matches_plain_loops():
    """Random numbers with uneven volatility and correlation. They are not simulated prices."""
    rows = DAY_1 + 2 * YEAR
    rough = np.repeat(RNG.uniform(0.3, 3, rows // 21), 21)
    market = 0.01 * rough * RNG.standard_t(5, rows)
    own = 0.015 * RNG.standard_t(5, (rows, 4))
    price = np.cumprod(1 + np.clip(0.0004 + market[:, None] + own, -0.5, 0.5), axis=0)
    price[DAY_1 + 300:, 1] = 0
    index = np.cumprod(1 + market)
    found, expected = measure(Paths(price, index)), slow_measure(price, index)
    assert found.keys() == expected.keys()
    for name in expected:
        assert np.allclose(found[name], expected[name], rtol=1e-9), name


def test_standard_errors():
    """Return: 200 histories, daily means spread by 0.0004, are known to 0.0004 / sqrt(200) a day. Failures: Poisson."""
    settings = Settings()
    target = (1.134 / 1.013) ** (1 / 252) - 1
    spread = 0.0004 * np.tile([-1, 1], 100) * (199 / 200) ** 0.5  # sample deviation of exactly 0.0004
    a_day = 0.0004 / 200 ** 0.5
    base = dict(failures=1, days_at_risk=50_000)  # 10 million days in all, 199 failures expected at 0.5% a year
    expected = 1e7 * (1 - 0.995 ** (1 / 252))
    for errors in (2.9, 3.1):
        shifted = [GOOD | base | dict(daily_return=target + d + errors * a_day) for d in spread]
        assert judge(shifted, settings)[9][3] == (errors < 3)
        failures = [GOOD | base | dict(daily_return=target + d, failures=0) for d in spread]
        failures[0] = failures[0] | dict(failures=round(expected + errors * expected ** 0.5))
        assert judge(failures, settings)[9][3] == (errors < 3)


GOOD = dict(next_day=0.0, abs_1=0.2, abs_20=0.1, tails=[3.0], kurtosis_market=(5, 1), kurtosis_shares=(9, 2),
            leverage=-0.1, market_volatility=0.22, together=0.25, together_turbulent=0.4,
            whole_period=np.array([-0.5, 0.0, 0.1, 9.0]), beat_market=np.array([False, False, False, True]),
            daily_return=None, failures=5, days_at_risk=252_000)


def verdicts(**changes):
    settings = Settings()
    daily = ((1 + settings.market_return) / (1 + settings.dividend)) ** (1 / YEAR) - 1
    history = GOOD | dict(daily_return=daily) | changes
    shift = 1e-5
    pair = [history | dict(daily_return=history["daily_return"] + d) for d in (-shift, shift)]
    return [row[3] for row in judge(pair, settings)]


@pytest.mark.parametrize("check, changes", [
    (0, dict(next_day=0.06)), (0, dict(next_day=-0.06)),
    (1, dict(abs_1=0.04, abs_20=0.01)), (1, dict(abs_20=0.3)), (1, dict(abs_20=-0.01)),
    (2, dict(tails=[1.9])), (2, dict(tails=[5.1])),
    (3, dict(kurtosis_market=(1, 2))), (3, dict(kurtosis_shares=(1, 2))),
    (4, dict(leverage=0.01)),
    (5, dict(market_volatility=0.17)), (5, dict(market_volatility=0.27)),
    (6, dict(together=0.19)), (6, dict(together=0.36)),
    (7, dict(together_turbulent=0.24)),
    (8, dict(whole_period=np.array([0.0, 1, 1, 1]))), (8, dict(beat_market=np.array([True, True, False, True]))),
    (9, dict(daily_return=0.0006)), (9, dict(failures=15)),
])
def test_each_check_can_fail(check, changes):
    assert all(verdicts())
    result = verdicts(**changes)
    assert not result[check]
    assert all(ok for i, ok in enumerate(result) if i != check)
