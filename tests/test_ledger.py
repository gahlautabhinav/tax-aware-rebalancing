"""Cases worked by hand in HAND_WORKED.md. Amounts are integer paise."""
import random

import pytest

from taxstudy.ledger import Gains, Ledger


def test_a_long_term_starts_the_day_after_the_anniversary():
    book = Ledger(1)
    book.buy(0, 100, 2, 20_000)
    assert book.sell(0, 352, 1, 15_000) == Gains(st_gain=5_000)
    assert book.sell(0, 353, 1, 15_000) == Gains(lt_gain=5_000)


def test_b_oldest_first_across_purchases():
    book = Ledger(1)
    book.buy(0, 0, 10, 100_000)
    book.buy(0, 50, 10, 150_000)
    book.buy(0, 100, 5, 100_000)
    expected = Gains(lt_gain=100_000, st_gain=20_000)
    assert book.gains(0, 300, 14, 280_000) == expected
    assert book.quantity(0) == 25  # looking changes nothing
    assert book.sell(0, 300, 14, 280_000) == expected
    assert book.lots(0) == [(50, 6, 90_000), (100, 5, 100_000)]


def test_c_cost_is_not_lost_to_rounding():
    book = Ledger(1)
    book.buy(0, 0, 3, 10_000)
    losses = [book.sell(0, 10, 1, 0).st_loss for _ in range(3)]
    assert losses == [3_333, 3_333, 3_334]
    assert book.quantity(0) == 0


def test_d_proceeds_are_not_lost_to_rounding():
    book = Ledger(1)
    for day in range(3):
        book.buy(0, day, 1, 3_333)
    assert book.sell(0, 10, 3, 10_000) == Gains(st_gain=1)


def test_e_a_tiny_sale_can_cost_more_than_it_earns():
    book = Ledger(1)
    book.buy(0, 0, 2, 3_020)
    assert book.gains(0, 10, 1, -500) == Gains(st_loss=2_010)
    assert book.sell(0, 10, 2, -501) == Gains(st_loss=3_521)


def test_gains_and_losses_are_kept_apart():
    book = Ledger(2)
    book.buy(0, 0, 1, 10_000)
    book.buy(0, 5, 1, 30_000)
    book.buy(1, 0, 1, 777)
    assert book.sell(0, 10, 2, 40_000) == Gains(st_gain=10_000, st_loss=10_000)
    assert book.lots(1) == [(0, 1, 777)]


def test_paise_are_conserved():
    rng = random.Random(3)
    for _ in range(300):
        book, paid, received, net, day = Ledger(1), 0, 0, 0, 0
        for _ in range(30):
            day += rng.randrange(1, 60)
            if book.quantity(0) and rng.random() < 0.5:
                money = rng.randrange(-2_000, 1_000_000)
                g = book.sell(0, day, rng.randrange(1, book.quantity(0) + 1), money)
                received += money
                net += g.st_gain - g.st_loss + g.lt_gain - g.lt_loss
            else:
                money = rng.randrange(1_000_000)
                book.buy(0, day, rng.randrange(1, 50), money)
                paid += money
        assert net == received - (paid - sum(cost for _, _, cost in book.lots(0)))


def test_never_bought_and_sold_on_the_same_day():
    book = Ledger(1)
    book.buy(0, 0, 5, 500)
    book.buy(0, 10, 5, 500)
    with pytest.raises(ValueError):
        book.sell(0, 10, 1, 100)
    book.sell(0, 11, 1, 100)
    with pytest.raises(ValueError):
        book.buy(0, 11, 1, 100)
    book.buy(0, 12, 1, 100)


@pytest.mark.parametrize("quantity, money", [(0, 1), (-1, 1), (6, 1), (1.0, 1), (1, 1.5)])
def test_rejects_impossible_sales(quantity, money):
    book = Ledger(1)
    book.buy(0, 0, 5, 500)
    with pytest.raises(ValueError):
        book.sell(0, 1, quantity, money)
    assert book.lots(0) == [(0, 5, 500)]


def test_rejects_going_back_in_time():
    book = Ledger(1)
    book.buy(0, 10, 1, 100)
    with pytest.raises(ValueError):
        book.buy(0, 9, 1, 100)
    with pytest.raises(ValueError):
        book.sell(0, 9, 1, 100)
    book.buy(0, 11, 1, 100)
    book.sell(0, 20, 1, 100)
    with pytest.raises(ValueError):
        book.sell(0, 19, 1, 100)


@pytest.mark.parametrize("quantity, cost", [(0, 1), (1.5, 1), (1, 1.5), (1, -1)])
def test_rejects_impossible_purchases(quantity, cost):
    with pytest.raises(ValueError):
        Ledger(1).buy(0, 0, quantity, cost)
