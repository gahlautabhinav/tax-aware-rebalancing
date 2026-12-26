"""Replays a run's log with the plain ledger, tax and cost modules, and accounts for every paisa on every day.

This checks the accounting of each trade, not whether it was the right trade (test_whole_runs.py does that). The fast code
has its own arithmetic but takes its rates and limits from those modules, and volatility comes from `prepare`, so a wrong
constant would not show up here.
"""
from taxstudy import costs
from taxstudy.ledger import Ledger
from taxstudy.prices import DAY_1, YEAR
from taxstudy.run import BUY, DIVIDEND, FAILED, MONEY, SELL, TAX
from taxstudy.tax import settle


def replay(run, market, case, daily=None):
    price, shares = market.price, market.price.shape[1]
    book, carried = Ledger(shares), ()
    quantity, cash = [0] * shares, 0
    money = moves = dividends = charges = taxes = 0
    held = owed = 0
    year, sums = 1, dict(st_gain=0, st_loss=0, lt_gain=0, lt_loss=0, dividends=0)
    today = {}  # share: units and charges sold so far today
    log, at, snaps = run.log.tolist(), 0, {int(row): snap for row, *snap, _ in run.snaps.tolist()}

    def settled():
        return settle(year, case.other, carried, surcharge=case.surcharge, **sums)

    def add(gains):
        for name, value in gains._asdict().items():
            sums[name] += value

    for row in range(DAY_1, len(price)):
        if row > DAY_1:
            moves += sum(q * int(price[row, i] - price[row - 1, i]) for i, q in enumerate(quantity) if q)
        today.clear()
        bought = set()
        came_in, measured = money, False

        def measure():
            values = [q * int(price[row, i]) for i, q in enumerate(quantity)]
            wealth = cash + sum(values) - owed - settled().portfolio_tax
            daily.append((wealth, money - came_in, max(values) / (sum(values) + cash - held) if any(values) else 0))

        while at < len(log) and log[at][0] == row:
            if daily is not None and row == len(price) - 1 and not measured and log[at][1] in (SELL, TAX):
                measure()
                measured = True
            _, kind, share, units, value, stt, other, hold = log[at]
            at += 1
            if kind == MONEY:
                money += value
                cash += value
            elif kind == BUY:
                assert share not in bought and share not in today
                bought.add(share)
                assert value == units * price[row, share] and price[row, share] > 0
                assert (stt, other) == costs.buy(value, market.volatility[row, share])
                book.buy(share, row, units, value + other)
                quantity[share] += units
                cash -= value + stt + other
                charges += stt + other
            elif kind == SELL:
                before_units, before_stt, before_other = today.get(share, (0, 0, 0))
                assert value == units * price[row, share]
                whole = costs.sell(int((before_units + units) * price[row, share]), market.volatility[row, share])
                assert (stt, other) == (whole.stt - before_stt, whole.other - before_other)
                today[share] = (before_units + units, whole.stt, whole.other)
                before = settled().portfolio_tax
                add(book.sell(share, row, units, value - other))
                extra = max(0, settled().portfolio_tax - before)
                assert hold == min(extra, max(0, value - stt - other))
                quantity[share] -= units
                cash += value - stt - other
                charges += stt + other
                held += hold
            elif kind == DIVIDEND:
                assert value == sum(round(q * int(price[row, i]) * case.dividend) for i, q in enumerate(quantity) if q)
                before = settled().portfolio_tax
                sums["dividends"] += value
                assert hold == min(value, settled().portfolio_tax - before)
                dividends += value
                cash += value
                held += hold
            elif kind == FAILED:
                assert price[row, share] == 0 and quantity[share] == units
                day = next(d for d in range(row, 0, -1) if price[d - 1, share] > 0)
                gains = book.sell(share, day, units, 0)
                if case.failed_loss_counts:
                    add(gains)
                quantity[share] = 0
            else:
                assert kind == TAX
                taxes += value
                cash -= value
                owed -= value
            assert quantity[share] == book.quantity(share) or share < 0
        if (row - DAY_1 + 1) % YEAR == 0:  # the last day of March
            result = settled()
            owed += result.portfolio_tax  # what the payments above have not covered
            if row < len(price) - 1:
                assert owed == 0 or held < result.portfolio_tax
            held = 0
            carried, year = result.carried, year + 1
            sums = dict.fromkeys(sums, 0)
        if row in snaps:
            stock, free, reserve, later, short, largest = snaps[row]
            assert stock == sum(q * int(price[row, i]) for i, q in enumerate(quantity))
            assert free + reserve + later == cash
            assert short == owed and reserve == held
            assert largest == max(q * int(price[row, i]) for i, q in enumerate(quantity))
        if daily is not None and not measured:
            measure()
        assets = cash + sum(q * int(price[row, i]) for i, q in enumerate(quantity) if q)
        assert assets == money + moves + dividends - charges - taxes, f"money lost or found on row {row}"
    assert at == len(log) and not any(quantity) and owed == 0
    return year - 1
