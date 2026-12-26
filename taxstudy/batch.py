"""The main run and the side checks: many histories, in blocks, by two workers, safe to stop and start again.

A block is one file, written in full or not at all. Every history is worked out on its own, so neither the number of
workers nor a stop can change a result. A folder belongs to one version of the code.
"""
import hashlib
import os
import time
from dataclasses import replace
from itertools import groupby
from multiprocessing import get_context
from typing import NamedTuple

import numpy as np

from taxstudy.freeze import Refused, TEST, unlock
from taxstudy.measure import FIGURES, outcome
from taxstudy.prices import Settings, simulate
from taxstudy.run import Case, play, prepare

LAKH = 10_000_000
BLOCK = 50  # histories


class Entry(NamedTuple):
    name: str
    settings: Settings
    case: Case


class Plan(NamedTuple):
    entries: list
    cautions: tuple  # the engine is rerun at each

    @property
    def runs(self):
        return [(step, self.cautions[0]) for step in range(7)] + [(7, c) for c in self.cautions]


def _main():
    return Plan([Entry(f"Rs {name}", Settings(), Case(amount=amount * LAKH, monthly=monthly))
                 for name, amount in (("10 lakh", 10), ("50 lakh", 50), ("1 crore", 100)) for monthly in (0.01, 0)],
                (2, 3, 5))


def _side():
    changes = [
        ("5 years", dict(years=5), {}),
        ("20 years", dict(years=20), {}),
        ("10 shares", dict(shares=10), {}),
        ("30 shares", dict(shares=30), {}),
        ("Single-share volatility 35%", dict(share_volatility=0.35), {}),
        ("Winners keep rising, 0.5% a month", dict(tilt=0.005, tilt_months=6), {}),
        ("Winners keep rising, 1.0% a month", dict(tilt=0.01, tilt_months=6), {}),
        ("Past losers catch up, 0.5% a month", dict(tilt=-0.005, tilt_months=36), {}),
        ("No failures", dict(failure=0.0), {}),
        ("Failures 1.2% a year", dict(failure=0.012), {}),
        ("Loss on a failed company reduces tax", {}, dict(failed_loss_counts=True)),
        ("Sell line 1.2 x target", {}, dict(line=1.2)),
        ("Sell line 1.8 x target", {}, dict(line=1.8)),
        ("Sell down to the 7% line", {}, dict(down_to_line=True)),
        ("Waiting cap 2 x target", {}, dict(cap=2)),
        ("Waiting cap 4 x target", {}, dict(cap=4)),
        ("Other income Rs 2 lakh", {}, dict(other=2 * LAKH)),
        ("Surcharge off", {}, dict(surcharge=False)),
        ("Surcharge off, Rs 50 lakh", {}, dict(surcharge=False, amount=50 * LAKH)),
        ("Surcharge off, Rs 1 crore", {}, dict(surcharge=False, amount=100 * LAKH)),
    ]
    return Plan([Entry(name, Settings(**s), Case(monthly=monthly, **c)) for name, s, c in changes for monthly in (0.01, 0)],
                (3,))


PLANS = {"main": _main(), "side": _side()}


def figures(seed, plan):
    """One history: a row per entry, then per run, then per figure."""
    out = []
    for settings, entries in groupby(plan.entries, key=lambda e: e.settings):
        market = prepare(simulate(seed, settings).price)
        for entry in entries:
            runs = (play(market, step, replace(entry.case, caution=caution)) for step, caution in plan.runs)
            out.append([outcome(market.price, *run) for run in runs])
    return np.array(out)


def disguised(block):
    """Made-up figures of the same shape. Any change in the real ones changes them, but nothing can be read from them."""
    draws = np.random.default_rng(list(hashlib.sha256(block.tobytes()).digest()))
    return np.exp(draws.normal(20, 0.5, block.shape))


def _start(purpose):
    if purpose:
        unlock(purpose)


def _block(work):
    plan, seeds, path, rehearsal = work
    block = np.array([figures(seed, plan) for seed in seeds])
    if rehearsal:
        block = disguised(block)
    part = f"{path}.{os.getpid()}.part"
    with open(part, "wb") as f:
        np.save(f, block)
    os.replace(part, path)


def _files(seeds, folder):
    parts = [seeds[k:k + BLOCK] for k in range(0, len(seeds), BLOCK)]
    return [(part, folder / f"{part[0]:07}-{part[-1]:07}.npy") for part in parts]


def run(name, seeds, folder, workers=2, say=print):
    """Work out every block that isn't there yet. Test seeds make it a rehearsal, which saves only made-up figures."""
    plan, rehearsal = PLANS[name], seeds[0] in TEST
    folder.mkdir(parents=True, exist_ok=True)
    files = _files(seeds, folder)
    todo = [(plan, part, str(path), rehearsal) for part, path in files if not path.exists()]
    say(f"{name}: {len(seeds):,} histories in {len(files)} blocks, {len(files) - len(todo)} already done")
    if not todo:
        return
    figures(TEST[0], Plan(plan.entries[:1], plan.cautions))  # compiles once, before the workers start
    began = time.perf_counter()
    with get_context("spawn").Pool(workers, _start, (None if rehearsal else name,)) as pool:
        for k, _ in enumerate(pool.imap_unordered(_block, todo), 1):
            left = (time.perf_counter() - began) / k * (len(todo) - k)
            say(f"{name}: {k} of {len(todo)} blocks, about {left / 3600:.1f} hours left")


def load(name, seeds, folder):
    """All figures: a row per history, then as in `figures`. Refuses while any block is missing."""
    plan, blocks = PLANS[name], []
    for part, path in _files(seeds, folder):
        if not path.exists():
            raise Refused(f"not finished: {path.name} is missing")
        block = np.load(path, allow_pickle=False)
        if block.shape != (len(part), len(plan.entries), len(plan.runs), len(FIGURES)) or not np.isfinite(block).all():
            raise Refused(f"damaged: delete {path.name} and start again")
        blocks.append(block)
    return np.concatenate(blocks)
