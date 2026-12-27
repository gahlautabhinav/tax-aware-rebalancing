"""The main run and the side checks: many histories, in blocks, by two workers, safe to stop and start again.

A block is one file, written in full or not at all. Every history is worked out on its own, so neither the number of
workers nor a stop can change a result. A folder belongs to one version of the code.
"""
import hashlib
import io
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from dataclasses import replace
from functools import partial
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
    _save(path, seeds, disguised(block) if rehearsal else block)


def _seal(seeds, data):
    return hashlib.sha256(f"{seeds[0]} to {seeds[-1]}".encode() + data).digest()


def _save(path, seeds, block):
    """A checksum that also covers the seeds, then the figures. The file gets its name only once it is safely on disk."""
    data = io.BytesIO()
    np.save(data, block)
    part = path.with_name(f"{path.name}.{os.getpid()}.part")
    with open(part, "wb") as f:
        f.write(_seal(seeds, data.getvalue()) + data.getvalue())
        f.flush()
        os.fsync(f.fileno())
    for tries in range(20, -1, -1):
        try:
            return os.replace(part, path)
        except PermissionError:  # on Windows, while another program has the file open
            if not tries:
                raise
            time.sleep(0.5)


def _read(path, seeds, plan):
    """The figures of a block, or None if it is missing or not exactly what was saved for these seeds."""
    if not path.exists():
        return None
    whole = path.read_bytes()
    if whole[:32] != _seal(seeds, whole[32:]):
        return None
    block = np.load(io.BytesIO(whole[32:]), allow_pickle=False)
    good = block.shape == (len(seeds), len(plan.entries), len(plan.runs), len(FIGURES)) and np.isfinite(block).all()
    return block if good else None


def _files(seeds, folder):
    parts = [seeds[k:k + BLOCK] for k in range(0, len(seeds), BLOCK)]
    return [(part, folder / f"{part[0]:07}-{part[-1]:07}.npy") for part in parts]


def run(name, seeds, folder, workers=2, say=partial(print, flush=True)):
    """Work out every block that isn't there yet. Test seeds make it a rehearsal, which saves only made-up figures."""
    plan, rehearsal = PLANS[name], seeds[0] in TEST
    folder.mkdir(parents=True, exist_ok=True)
    files = _files(seeds, folder)
    todo = [(plan, part, path, rehearsal) for part, path in files if _read(path, part, plan) is None]
    say(f"{name}: {len(seeds):,} histories in {len(files)} blocks, {len(files) - len(todo)} already done")
    if not todo:
        return
    figures(TEST[0], Plan(plan.entries[:1], plan.cautions))  # compiles once, before the workers start
    began = time.perf_counter()
    pool = ProcessPoolExecutor(workers, get_context("spawn"), _start, (None if rehearsal else name,))
    try:
        for k, block in enumerate(as_completed([pool.submit(_block, work) for work in todo]), 1):
            block.result()
            left = (time.perf_counter() - began) / k * (len(todo) - k)
            say(f"{name}: {k} of {len(todo)} blocks, about {left / 3600:.1f} hours left")
    except BrokenProcessPool:
        raise Refused("a worker stopped (out of memory, or the code changed). Finished blocks are kept: run it again") from None
    finally:
        pool.shutdown(cancel_futures=True)


def load(name, seeds, folder):
    """All figures: a row per history, then as in `figures`. Refuses while any block is missing."""
    plan, blocks = PLANS[name], []
    for part, path in _files(seeds, folder):
        block = _read(path, part, plan)
        if block is None:
            raise Refused(f"not finished: {path.name} is missing or damaged. Run it again")
        blocks.append(block)
    return np.concatenate(blocks)
