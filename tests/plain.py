"""The eight steps again, slowly and in plain Python, to compare whole runs with the fast code trade by trade.

It follows a version that an independent reviewer wrote from PREREGISTRATION.md before seeing the fast code. It uses the
readable ledger, tax and cost modules, tries every harvest quantity one by one, and shares nothing with core, rules,
engine or run except the input prices.
"""
import numpy as np

from taxstudy import costs
from taxstudy.ledger import Ledger
from taxstudy.tax import settle

DAY_1, YEAR = 756, 252


def check_row(year, month):
    day = {0: 11 + (year - 1) % 10, 11: 1 + 2 * ((year - 1) % 10)}.get(month, 11)
    return DAY_1 + (year - 1) * YEAR + month * 21 + day - 1


def added(a, b):
    return [x + y for x, y in zip(a, b)]


def estimate(value, volatility, buying):
    """Charges as a decimal: estimates are not rounded."""
    rate = costs.STT + costs.BOTH_SIDES + (costs.STAMP_DUTY if buying else 0)
    return value * (rate + volatility * (value / costs.DAILY_TRADING) ** 0.5) + (0 if buying else costs.DEPOSITORY)


class Plain:
    """`trades` maps (row, share) to units sold and bought. `cash` maps a row to all cash and the part held for tax."""

    def __init__(self, price, step, case):
        self.step, self.case, self.shares = step, case, price.shape[1]
        self.money = round(case.amount * case.monthly)
        with np.errstate(divide="ignore", invalid="ignore"):
            self.returns = price[1:] / price[:-1] - 1  # row r - 1 holds the return of day r
        self.price = np.where(price > 0, np.maximum(1, np.rint(price * 100)), 0).astype(int).tolist()
        self.fails = [next((r for r in range(len(price)) if price[r, i] == 0), None) for i in range(self.shares)]
        self.book, self.units = Ledger(self.shares), [0] * self.shares
        self.lots = [[] for _ in range(self.shares)]  # a copy of the ledger's purchases, for estimates
        self.all_cash = case.amount
        self.held = self.dividends = 0
        self.gains, self.carried, self.dead = [0] * 4, (), set()
        self.trades, self.cash, self.year = {}, {}, 1

        self.new_day(DAY_1)
        self.purchase({i: case.amount / len(self.alive) for i in self.alive})
        years = (len(price) - DAY_1) // YEAR
        for self.year in range(1, years + 1):
            for month in range(12):
                self.check(month)
            self.close_year(self.year == years)

    # One day

    def new_day(self, row):
        self.row, self.today = row, self.price[row]
        self.sold, self.bought = {}, {}
        for i, fails in enumerate(self.fails):
            if fails is not None and fails <= row and i not in self.dead:
                self.dead.add(i)
                if self.units[i]:
                    lost = self.book.sell(i, fails, self.units[i], 0)
                    if self.case.failed_loss_counts:
                        self.gains = added(self.gains, lost)
                self.units[i], self.lots[i] = 0, []
        self.alive = [i for i in range(self.shares) if i not in self.dead]
        self.volatility = {i: float(np.std(self.returns[row - YEAR:row, i], ddof=1)) for i in self.alive}

    def end_day(self, waiting=0):
        for i, units in self.bought.items():
            value = units * self.today[i]
            self.book.buy(i, self.row, units, value + costs.buy(value, self.volatility[i]).other)
            self.lots[i] = self.book.lots(i)
            self.units[i] += units
        for i in {*self.sold, *self.bought}:
            self.trades[self.row, i] = (self.sold.get(i, 0), self.bought.get(i, 0))
        self.cash[self.row] = (self.all_cash, self.held)

    def settled(self, gains=None, dividends=None, carried=None, year=None):
        g = self.gains if gains is None else gains
        return settle(year or self.year, self.case.other, self.carried if carried is None else carried, st_gain=g[0],
                      st_loss=g[1], lt_gain=g[2], lt_loss=g[3], surcharge=self.case.surcharge,
                      dividends=self.dividends if dividends is None else dividends)

    def sell(self, i, units):
        """Returns what is left after charges and the tax held back."""
        if units <= 0:
            return 0
        before = self.sold.get(i, 0) * self.today[i]
        value = units * self.today[i]
        day = costs.sell(before + value, self.volatility[i])
        earlier = costs.sell(before, self.volatility[i]) if before else (0, 0)
        stt, other = day.stt - earlier[0], day.other - earlier[1]
        tax = self.settled().tax
        self.gains = added(self.gains, self.book.sell(i, self.row, units, value - other))
        net = value - stt - other
        hold = max(0, min(self.settled().tax - tax, net))
        self.sold[i] = self.sold.get(i, 0) + units
        self.units[i] -= units
        self.lots[i] = self.book.lots(i)
        self.all_cash += net
        self.held += hold
        return net - hold

    def cost(self, i, units):
        value = units * self.today[i]
        return value + sum(costs.buy(value, self.volatility[i])) if units else 0

    def purchase(self, plan):
        """What the planned money covers, then one unit at a time of the lowest share affordable."""
        reserved = sum(plan[i] for i in plan if i in self.sold)
        for i, amount in plan.items():
            if i not in self.sold and i in self.alive:
                units = int(amount // self.today[i])
                while self.cost(i, units) > amount:
                    units -= 1
                if units:
                    self.bought[i] = units
                    self.all_cash -= self.cost(i, units)
        while True:
            free = self.all_cash - self.held - reserved
            can = [i for i in self.alive if i not in self.sold
                   and self.cost(i, self.bought.get(i, 0) + 1) - self.cost(i, self.bought.get(i, 0)) <= free]
            if not can:
                break
            i = min(can, key=lambda i: ((self.units[i] + self.bought.get(i, 0)) * self.today[i], i))
            self.all_cash += self.cost(i, self.bought.get(i, 0))
            self.bought[i] = self.bought.get(i, 0) + 1
            self.all_cash -= self.cost(i, self.bought[i])
        self.end_day()

    # One check

    def worth(self, i):
        """A harvested share counts at its value before the harvest."""
        return (self.units[i] + self.harvested.get(i, 0)) * self.today[i] + self.plan.get(i, 0)

    def total(self):
        return sum(map(self.worth, self.alive)) + self.all_cash - self.held - sum(self.plan.values())

    def lowest_first(self, amount):
        values = sorted((self.worth(i), i) for i in self.alive)
        for count in range(1, len(values) + 1):
            level = (sum(v for v, _ in values[:count]) + amount) / count
            if count == len(values) or level <= values[count][0]:
                break
        for value, i in values[:count]:
            self.plan[i] = self.plan.get(i, 0) + level - value

    def check(self, month):
        self.new_day(check_row(self.year, month))
        self.plan, self.harvested, rebuy, case = {}, {}, {}, self.case
        if not self.alive:
            self.all_cash += self.money
            return self.end_day()
        if month == 4:
            paid = sum(round(self.units[i] * self.today[i] * case.dividend) for i in self.alive)
            tax = self.settled().tax
            self.dividends += paid
            self.all_cash += paid
            self.held += min(paid, self.settled().tax - tax)
        self.all_cash += self.money
        cash = self.all_cash - self.held
        if self.step <= 2:
            self.plan = {i: cash / len(self.alive) for i in self.alive}
        else:
            self.lowest_first(cash)

        if self.step >= 4:
            self.sell_down(case.cap, case.cap, False)
        if self.step == 1 and month == 0 and self.year > 1:
            self.sell_down(1, 1, False)
        if 2 <= self.step <= 6:
            self.sell_down(case.line, case.line if case.down_to_line else 1, self.step >= 4)
        if self.step == 7:
            self.engine(month)
        proceeds = self.all_cash - self.held - sum(self.plan.values())
        if month == 11 and self.step >= 5:
            while pick := max((self.best_harvest(i, rebuy.get(i, 0)) for i in self.alive if self.units[i]),
                              key=lambda x: (x[0], -x[1]), default=None):
                if pick[0] <= 2:  # paise
                    break
                _, i, units = pick
                rebuy[i] = rebuy.get(i, 0) + self.sell(i, units)
                self.harvested[i] = self.harvested.get(i, 0) + units
        self.lowest_first(max(0, proceeds))
        for i, money in rebuy.items():
            self.plan[i] = self.plan.get(i, 0) + money
        tomorrow = {i: self.plan[i] for i in self.sold if self.plan.get(i, 0) > 0}
        self.purchase(self.plan)
        if tomorrow:
            self.new_day(self.row + 1)
            self.purchase(tomorrow)

    def largest(self):
        return sorted(self.alive, key=lambda i: (-self.worth(i), i))

    def sell_down(self, line, to, wait):
        for i in self.largest():
            target = self.total() / len(self.alive)
            if self.worth(i) > line * target:
                units = min(self.units[i], int((self.worth(i) - to * target) / self.today[i] + 1e-9))
                if wait:
                    free = 0
                    for bought, held, cost in self.lots[i]:
                        if self.row <= bought + YEAR and held * self.today[i] > cost:
                            break
                        free += held
                    units = min(units, free)
                self.sell(i, units)

    def best_harvest(self, i, rebuy):
        """(net benefit, share, units), trying every number of units."""
        price, volatility, best = self.today[i], self.volatility[i], (0, i, 0)
        before, waiting = self.sold.get(i, 0) * price, rebuy + self.plan.get(i, 0)
        now, units, cost_long, cost_short, units_long, units_short = self.settled(), 0, 0, 0, 0, 0
        for bought, held, cost in self.lots[i]:
            for _ in range(held):
                units += 1
                if self.row > bought + YEAR:
                    units_long, cost_long = units_long + 1, cost_long + cost / held
                else:
                    units_short, cost_short = units_short + 1, cost_short + cost / held
                value = units * price
                stt = value * costs.STT
                other = estimate(before + value, volatility, False) - before * costs.STT - stt
                if before:
                    other -= estimate(before, volatility, False) - before * costs.STT
                short, long = (n * (price - other / units) - c for n, c in ((units_short, cost_short), (units_long, cost_long)))
                if self.step == 5 and short + long >= 0:
                    continue
                s, g = round(short), round(long)
                then = self.settled(added(self.gains, (max(s, 0), max(-s, 0), max(g, 0), max(-g, 0))))
                back = value - stt - other
                buying = estimate(waiting + back, volatility, True) - estimate(waiting, volatility, True) if back > 0 else 0
                benefit = (now.tax - then.tax + 0.13 * (short + long) - 0.13 * (then.used - now.used) - stt - other - buying
                           - 0.0078 * back)
                if benefit > best[0]:
                    best = (benefit, i, units)
        return best

    def engine(self, month):
        planned, count = [[0] * 4, [0] * 4], len(self.alive)
        for i in self.largest():
            total, worth, price, have = self.total(), self.worth(i), self.today[i], self.units[i]
            if worth <= total / count or not have:
                continue
            recent = self.returns[self.row - YEAR:self.row]
            others = [k for k in self.alive if k != i]
            apart = recent[:, i] - recent[:, others].mean(axis=1) if others else np.zeros(YEAR)
            risk = 0.5 * self.case.caution * float(np.var(apart, ddof=1)) * YEAR / 12
            this = added(self.gains, planned[0])
            this_year = self.settled(this)
            next_year = self.settled(planned[1], 0, this_year.carried, self.year + 1)

            def excess(sold, ahead):
                return max(0.0, worth - sold * price - (total + ahead * self.money) / count)

            def cost_of(units, ahead):
                out, gains = 0.0, None
                if units:
                    later = month + ahead > 11
                    row = check_row(self.year + later, (month + ahead) % 12)
                    gains = self.book.gains(i, row, units, units * price)
                    if later:
                        extra = self.settled(added(planned[1], gains), 0, this_year.carried, self.year + 1).tax - next_year.tax
                    else:
                        extra = self.settled(added(this, gains)).tax - this_year.tax
                    value = units * price
                    out += extra / 1.1 ** (ahead / 12)
                    out += estimate(value, self.volatility[i], False) + estimate(value, self.volatility[i], True)
                left = min(int(excess(units, 12) / price + 1e-9), have - units)
                if left:
                    a, b = (self.book.gains(i, self.row, n, n * price) if n else (0,) * 4 for n in (units, units + left))
                    out += 0.13 * max(0, sum(b[::2]) - sum(b[1::2]) - sum(a[::2]) + sum(a[1::2])) / 1.1
                    out += estimate(left * price, self.volatility[i], False)
                for k in range(12):
                    out += risk * excess(units if k >= ahead else 0, k) ** 2 / (total + k * self.money)
                return out, gains

            best = (*cost_of(0, 0), 0, 0)
            for quarter in range(1, 5):
                for ahead in range(12, -1, -1):
                    units = min(int(excess(0, ahead) * quarter / 4 / price + 1e-9), have)
                    if units and (found := cost_of(units, ahead))[0] < best[0]:
                        best = (*found, units, ahead)
            _, gains, units, ahead = best
            if units and ahead == 0:
                self.sell(i, units)
            elif units:
                planned[month + ahead > 11] = added(planned[month + ahead > 11], gains)

    def close_year(self, last):
        self.new_day(DAY_1 + self.year * YEAR - 1)
        if last:
            for i in self.alive:
                self.sell(i, self.units[i])
        result = self.settled()
        assert result.portfolio_tax <= self.all_cash, "tax owed into April is not covered here"
        self.all_cash -= result.portfolio_tax
        self.held, self.dividends, self.gains, self.carried = 0, 0, [0] * 4, result.carried
        self.end_day()
