"""Purchases of each share, sold oldest first. Integer paise and whole shares only.

Days are trading-day numbers with 252 to a year, so the 12-month anniversary of day d is d + 252.
Costs include purchase charges and proceeds are after sale charges, except STT, which tax law ignores:
the caller must leave STT out of both. Proceeds can be negative: a tiny sale may not cover the depository charge.
"""
from typing import NamedTuple

YEAR = 252  # trading days


class Gains(NamedTuple):
    st_gain: int = 0
    st_loss: int = 0
    lt_gain: int = 0
    lt_loss: int = 0


class Ledger:
    def __init__(self, shares):
        self._lots = [[] for _ in range(shares)]  # each lot: (day bought, quantity, cost), oldest first
        self._last_sale = [-1] * shares

    def lots(self, share):
        return list(self._lots[share])

    def quantity(self, share):
        return sum(quantity for _, quantity, _ in self._lots[share])

    def buy(self, share, day, quantity, cost):
        if type(quantity) is not int or type(cost) is not int or quantity <= 0 or cost < 0:
            raise ValueError("quantity and cost must be whole numbers, quantity positive and cost not negative")
        lots = self._lots[share]
        if day == self._last_sale[share]:
            raise ValueError("share was sold today: buying it back would be intraday")
        if day < self._last_sale[share] or (lots and day < lots[-1][0]):
            raise ValueError("days must not go backwards")
        lots.append((day, quantity, cost))

    def gains(self, share, day, quantity, proceeds):
        """What selling would realise. Changes nothing."""
        return self._match(share, day, quantity, proceeds)[0]

    def sell(self, share, day, quantity, proceeds):
        result, self._lots[share] = self._match(share, day, quantity, proceeds)
        self._last_sale[share] = day
        return result

    def _match(self, share, day, quantity, proceeds):
        lots = self._lots[share]
        if type(quantity) is not int or type(proceeds) is not int or not 0 < quantity <= self.quantity(share):
            raise ValueError("quantity and proceeds must be whole numbers, and quantity between 1 and the number held")
        if day <= lots[-1][0] or day < self._last_sale[share]:
            raise ValueError("share was bought today, or days go backwards")
        totals, left, shared = [0, 0, 0, 0], quantity, 0
        for index, (bought, held, cost) in enumerate(lots):
            take = min(held, left)
            left -= take
            used = cost * take // held  # the rounding stays with the shares kept
            upto = proceeds * (quantity - left) // quantity  # proceeds shared by quantity, none lost
            gain, shared = upto - shared - used, upto
            totals[2 * (day > bought + YEAR) + (gain < 0)] += abs(gain)
            if not left:
                rest = [(bought, held - take, cost - used)] if held > take else []
                return Gains(*totals), rest + lots[index + 1:]
