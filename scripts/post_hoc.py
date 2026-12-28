"""How far single histories move the results. NOT registered: decided and run after the results were known.

Run as the module `scripts.post_hoc` from the repository root, after `scripts.study main` and `scripts.study side`. It
reads their finished blocks in runs/, runs no study history, and writes results/post_hoc.json. A history's number is its
seed. Everything is step 7 against step 6 at caution level 3, except the count of price floors, which uses test histories.
"""
import json

import numpy as np

from taxstudy import batch, freeze
from taxstudy.measure import gap, guaranteed, payments, rates, usefulness, yearly
from taxstudy.prices import DAY_1, FLOOR, Settings, simulate

CAUTION = 3


def compared(wealth, paid):
    """[gap, low, high] of the second column over the first, worked out as in the registered tables."""
    _, rate, drawn = rates(wealth, (CAUTION, CAUTION), paid)
    return gap((rate[0], drawn[:, 0]), (rate[1], drawn[:, 1]))


def one_left_out(wealth, paid):
    """The gap without each history in turn."""
    useful = usefulness(wealth / np.median(wealth), CAUTION)
    left = guaranteed((useful.sum(axis=0) - useful) / (len(useful) - 1), CAUTION) * np.median(wealth)
    rate = yearly(left, paid)
    return rate[:, 1] - rate[:, 0]


def floors(histories=300):
    """How many shares meet the lowest daily return the simulation allows, on test histories of the main settings."""
    met = shares = 0
    for seed in freeze.TEST[:histories]:
        price = simulate(seed, Settings()).price[DAY_1:]
        before, after = price[:-1], price[1:]
        fell = np.divide(after, before, out=np.ones_like(after), where=before > 0) - 1
        met += int(((after > 0) & (fell < FLOOR + 1e-9)).any(axis=0).sum())
        shares += price.shape[1]
    return {"shares": shares, "met the floor": met}


def lowest(entry, wealth, every_step):
    """The history that ends lowest in step 6 or 7, and the gap with and without it."""
    paid = payments(entry.case.amount, entry.case.monthly, entry.settings.years)
    share = wealth / sum(money for money, _ in paid)
    order = np.argsort(share.min(axis=1), kind="stable")
    worst = int(order[0])
    useful = usefulness(wealth, CAUTION)
    return {"case": entry.name, "new money": bool(entry.case.monthly), "history": worst + 1,
            "share of money paid in": share[worst].tolist(),
            "highest share in any step": float(every_step[worst].max() / sum(money for money, _ in paid)),
            "share of the average": float((useful[worst] / useful.sum(axis=0))[0]),
            "gap": compared(wealth, paid), "gap without it": compared(np.delete(wealth, worst, axis=0), paid),
            "gap without the lowest three": compared(np.delete(wealth, order[:3], axis=0), paid)}


def main():
    folder, out, ruined = freeze.ROOT / "runs" / freeze.fingerprint(), {}, set()
    for name, histories in zip(("main", "side"), freeze.committed_n(freeze.ROOT)):
        plan = batch.PLANS[name]
        registered = json.loads((freeze.ROOT / f"results/{name}.json").read_text(encoding="utf-8"))
        data = batch.load(name, freeze.STUDY[:histories], folder / name)
        columns = [plan.runs.index((6, plan.cautions[0])), plan.runs.index((7, CAUTION))]
        out[name] = []
        for k, entry in enumerate(plan.entries):
            found = lowest(entry, data[:, k][:, columns, 0], data[:, k, :, 0])
            row = next(e["steps"][7] for e in registered if (e["case"], e["new money"], e["caution"]) ==
                       (entry.name, bool(entry.case.monthly), CAUTION))
            assert np.allclose(found["gap"], [row["gap"], row["low"], row["high"]], rtol=0, atol=1e-9)
            out[name].append(found)
            ruined |= {int(h) + 1 for h in np.flatnonzero((data[:, k, :, 0] == 0).any(axis=1))}
        if name == "main":
            entry = plan.entries[0]
            left = one_left_out(data[:, 0][:, columns, 0], payments(entry.case.amount, entry.case.monthly, entry.settings.years))
            out["main gap without any one history"] = [float(left.min()), float(left.max())]
    out["histories that end with nothing in any step or case"] = sorted(ruined)
    out["price floor"] = floors()
    (freeze.ROOT / "results/post_hoc.json").write_bytes((json.dumps(out, indent=1) + "\n").encode())
    print("written: results/post_hoc.json")


if __name__ == "__main__":
    main()
