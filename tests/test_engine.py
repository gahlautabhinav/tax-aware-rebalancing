"""Step 7 and the harvest search against slow, plain versions written from section 6 of the pre-registration."""
import numpy as np
import pytest

from taxstudy import costs
from taxstudy.engine import decide
from taxstudy.prices import DAY_1, YEAR
from taxstudy.rules import best_harvest, make_book, new_lot
from taxstudy.run import check_row
from taxstudy.tax import Loss, settle

LAKH = 10_000_000
RATE = costs.BOTH_SIDES


def test_46_registered_example():
    """Rs 80,000 in one purchase costing Rs 50,000, in a Rs 10.5 lakh portfolio of 20 shares, limits already used."""
    for new_money, expected in ((10_000, (1_127, 1_135, 1_449)), (0, (1_437, 1_424, 1_449))):
        book = make_book(1, 4, 30 * LAKH, True)
        new_lot(book, 0, 0, 80_000, 5_000_000)
        book.year[1] = 125_000 * 100
        planned = np.array([[0, 0], [0, 125_000 * 100]])
        found = np.empty((5, 13))
        sell = decide(book, 0, 1, 0, 100, 0.0, 0.38 ** 2, 8_000_000.0, 105_000_000.0, 20, new_money * 100, 3.0,
                      planned, found)
        # rows: no sale, 25%, 50%, 75%, 100%; columns: checks ahead
        assert [round(found[k, 0] / 100) for k in (0, 2, 4)] == list(expected)
        assert (sell == 0) == (new_money > 0)


def random_state(rng):
    row = check_row(int(rng.integers(3, 9)), int(rng.integers(12)))
    price = int(rng.integers(300, 60_000))
    lots, day = [], int(rng.integers(DAY_1, DAY_1 + 300))
    for _ in range(int(rng.integers(1, 7))):
        n = int(rng.integers(1, 90))
        lots.append((day, n, int(n * price * rng.uniform(0.3, 1.6))))
        day += int(rng.integers(1, 200))
        if day >= row:
            break
    big = rng.choice([LAKH // 100, LAKH, 30 * LAKH])
    now = [int(rng.integers(-big, big + 1)) for _ in range(2)]
    carry = [(int(rng.integers(1, 9)), bool(rng.integers(2)), int(rng.integers(1, big))) for _ in range(rng.integers(3))]
    other = int(rng.choice([2, 30])) * LAKH
    return row, price, lots, now, carry, other, int(rng.integers(0, LAKH))


def fast_book(lots, now, carry, other, dividends):
    book = make_book(1, 20, other, True)
    for lot in lots:
        new_lot(book, 0, *lot)
    book.year[0], book.year[1], book.year[2] = *now, dividends
    for age, long, amount in carry:
        book.carry[8 - age, 0 if long else 1] += amount
    return book


def slow_year(year, other, now, carried, dividends):
    st, lt = now
    return settle(year, other, carried, st_gain=max(st, 0), st_loss=max(-st, 0), lt_gain=max(lt, 0), lt_loss=max(-lt, 0),
                  dividends=dividends)


def merged(carry, year=20):
    sums = {}
    for age, long, amount in carry:
        sums[year - age, long] = sums.get((year - age, long), 0) + amount
    return tuple(Loss(y, long, amount) for (y, long), amount in sums.items())


def slow_benefit(q, row, price, volatility, lots, now, carried, other, dividends, waiting):
    value, left, st, lt = q * price, q, 0.0, 0.0
    sale_stt = value * costs.STT
    sale = value * (RATE + volatility * (value / costs.DAILY_TRADING) ** 0.5) + costs.DEPOSITORY
    for day, n, cost in lots:
        take = min(n, left)
        left -= take
        gain = take * (price - sale / q) - cost * take / n
        if row > day + YEAR:
            lt += gain
        else:
            st += gain
    before = slow_year(20, other, now, carried, dividends)
    after = slow_year(20, other, (round(now[0] + st), round(now[1] + lt)), carried, dividends)
    again = value - sale_stt - sale
    # Bought back tomorrow in one order with the money already meant for this share.
    whole, part = (v * (costs.STT + RATE + costs.STAMP_DUTY + volatility * (max(v, 0) / costs.DAILY_TRADING) ** 0.5)
                   for v in (waiting + again, waiting))
    buy = whole - part
    return (before.tax - after.tax + 0.13 * (st + lt) - 0.13 * (after.used - before.used) - sale_stt - sale - buy
            - 0.0078 * again), st + lt


@pytest.mark.parametrize("block", range(4))
def test_harvest_search_finds_the_best_quantity(block):
    rng = np.random.default_rng(3_000_001 + block)
    picked = 0
    for _ in range(60):
        row, price, lots, now, carry, other, dividends = random_state(rng)
        volatility = rng.uniform(0, 0.06)
        carried = merged(carry)
        book = fast_book(lots, now, carry, other, dividends)
        book.plan[0], book.later[0] = (int(x) for x in rng.integers(0, 50 * LAKH, 2) * (rng.random(2) < 0.5))
        waiting = int(book.plan[0] + book.later[0])
        table = [slow_benefit(q, row, price, volatility, lots, now, carried, other, dividends, waiting)
                 for q in range(1, sum(n for _, n, _ in lots) + 1)]
        for only_losses in (False, True):
            best = max((b for b, gain in table if not only_losses or gain < 0), default=0)
            benefit, q = best_harvest(book, 0, row, price, volatility, only_losses)
            if best < 5:
                assert q == 0 or benefit < 10
                continue
            picked += 1
            assert benefit == pytest.approx(best, abs=3)
            assert table[q - 1][0] == pytest.approx(best, abs=3)
    assert picked > 10


def slow_engine(year, month, price, volatility, variance, worth, total, alive, new_money, caution, lots, now, carried,
                other, dividends, planned):
    """Section 6, item by item. Returns {(fraction, checks ahead): cost} and the gains of each choice."""
    held = sum(n for _, n, _ in lots)
    this = (now[0] + planned[0][0], now[1] + planned[0][1])
    this_year = slow_year(20, other, this, carried, dividends)
    next_year = slow_year(21, other, planned[1], this_year.carried, 0)

    def gains(first, count, day):
        st = lt = 0.0
        for bought, n, cost in lots:
            skip = min(n, first)
            first -= skip
            take = min(n - skip, count)
            count -= take
            if day > bought + YEAR:
                lt += take * (price - cost / n)
            else:
                st += take * (price - cost / n)
        return st, lt

    out, kinds = {}, {}
    for quarter in range(5):
        for ahead in range(13):
            if quarter == 0 and ahead:
                continue
            excess, sold, risk = worth - total / alive, 0, 0.0
            for m in range(13):
                portfolio = total + m * new_money
                if m:
                    excess = max(0.0, excess - new_money / alive)
                if quarter and m == ahead:
                    sold = min(held, int(excess * quarter / 4 / price))
                    excess -= sold * price
                if m < 12:
                    risk += 0.5 * caution * variance * portfolio * (excess / portfolio) ** 2 / 12
            if quarter and not sold:
                continue
            tax = 0.0
            if sold:
                y, mo = (year, month + ahead) if month + ahead < 12 else (year + 1, month + ahead - 12)
                st, lt = gains(0, sold, check_row(y, mo))
                kinds[quarter, ahead] = (y > year, st, lt)
                if y == year:
                    after = slow_year(20, other, (round(this[0] + st), round(this[1] + lt)), carried, dividends)
                    tax = after.tax - this_year.tax
                else:
                    after = slow_year(21, other, (round(planned[1][0] + st), round(planned[1][1] + lt)),
                                      this_year.carried, 0)
                    tax = after.tax - next_year.tax
                tax /= 1.1 ** (ahead / 12)
            left = min(held - sold, int(excess / price))
            tax += 0.13 * max(0.0, sum(gains(sold, left, 0))) / 1.1
            fees = 0.0
            for n in (sold, left):
                if n:
                    v = n * price
                    fees += v * (costs.STT + RATE + volatility * (v / costs.DAILY_TRADING) ** 0.5) + costs.DEPOSITORY
            if sold:
                v = sold * price
                fees += v * (costs.STT + RATE + costs.STAMP_DUTY + volatility * (v / costs.DAILY_TRADING) ** 0.5)
            out[quarter, ahead] = tax + fees + risk
    return out, kinds


@pytest.mark.parametrize("block", range(4))
def test_engine_matches_a_plain_version(block):
    rng = np.random.default_rng(3_000_101 + block)
    now_count = later_count = 0
    for _ in range(500):
        row, price, lots, now, carry, other, dividends = random_state(rng)
        year, month = (row - DAY_1) // YEAR + 1, (row - DAY_1) % YEAR // 21
        worth = sum(n for _, n, _ in lots) * price
        alive = int(rng.integers(5, 25))
        total = worth * alive / rng.uniform(1.02, 1.6)
        volatility, variance = rng.uniform(0, 0.05), rng.uniform(0.005, 0.2)
        new_money, caution = int(rng.choice([0, total * 0.01])), float(rng.choice([2, 3, 5]))
        plans = [[int(x) for x in rng.integers(-LAKH, LAKH, 2)] for _ in range(2)] if rng.random() < 0.5 else [[0, 0], [0, 0]]
        carried = merged(carry)
        table, kinds = slow_engine(year, month, price, volatility, variance, worth, total, alive, new_money, caution, lots,
                                   now, carried, other, dividends, plans)
        planned, found = np.array(plans), np.empty((5, 13))
        sell = decide(fast_book(lots, now, carry, other, dividends), 0, year, month, price, volatility, variance,
                      float(worth), float(total), alive, new_money, caution, planned, found)
        for (quarter, ahead), cost in table.items():
            assert found[quarter, ahead] == pytest.approx(cost, abs=5, rel=1e-9)
        order = [(0, 0)] + [(k, m) for k in range(1, 5) for m in range(12, -1, -1)]
        ranked = sorted(table, key=lambda c: (table[c], order.index(c)))
        if len(ranked) > 1 and table[ranked[1]] - table[ranked[0]] < 10:
            continue  # too close to call within a few paise of rounding
        quarter, ahead = ranked[0]
        if quarter and ahead == 0:
            now_count += 1
            assert sell == min(sum(n for _, n, _ in lots), int((worth - total / alive) * quarter / 4 / price))
            assert planned.tolist() == plans
        else:
            assert sell == 0
            if quarter:
                later_count += 1
                into_next, st, lt = kinds[quarter, ahead]
                plans[into_next][0] += st
                plans[into_next][1] += lt
            assert np.allclose(planned, plans, atol=2)
    assert now_count > 5 and later_count > 5
