"""The pilot and the block runner. Wealth is made up or never leaves the worker: rehearsals save only made-up figures,
which change whenever a real one does. So equal files mean equal results.
"""
import json
import os
from dataclasses import replace

import numpy as np
import pytest

from scripts import pilot, study
from taxstudy import batch, freeze, report
from taxstudy.measure import BANDS, FIGURES, band, guaranteed, payments, rates, usefulness, yearly
from taxstudy.prices import Settings
from taxstudy.run import Case

SMALL = batch.Plan([batch.Entry("short", Settings(years=1), Case()),
                    batch.Entry("short", Settings(years=1), Case(monthly=0))], (2, 3))


# Pilot

def made_up(seeds):
    rng = np.random.default_rng(3_000_001)
    base = 25e7 * np.exp(rng.normal(0, 0.6, 400))
    return np.column_stack([base, base * np.exp(rng.normal(0.0123, 0.05, 400))])


@pytest.fixture
def pretend(monkeypatch, tmp_path):
    """The real pilot, with made-up wealth, and a folder of its own to save in."""
    (tmp_path / "results").mkdir()
    record = freeze.pilot_record
    monkeypatch.setattr(freeze, "ROOT", tmp_path)
    monkeypatch.setattr(freeze, "pilot_record", lambda error: record(error, tmp_path))
    monkeypatch.setattr(freeze, "fingerprint", lambda root=None: "code")
    monkeypatch.setattr(freeze, "check_code", lambda root: None)
    monkeypatch.setattr(freeze, "unlock", lambda purpose: freeze.PILOT[:1_000])
    monkeypatch.setattr(pilot, "final_wealth", made_up)
    return tmp_path


def test_pilot_shows_only_the_standard_error_and_n(pretend, capfd):
    pilot.main([])
    out, err = capfd.readouterr()
    record = json.loads((pretend / freeze.N_FILE).read_text())
    assert out == f"Standard error of the main gap: {record['standard_error']}% a year\nN: {record['histories']:,}\n"
    assert not err
    assert set(record) == {"standard_error", "histories", "side_check_histories", "code"}
    assert [p.name for p in pretend.rglob("*") if p.is_file()] == ["pilot.json"]
    _, _, drawn = rates(made_up(0), (3, 3), payments(100_000_000, 0.01, 10))
    assert record["standard_error"] == f"{np.std(drawn[:, 1] - drawn[:, 0], ddof=1):.6f}"


@pytest.mark.parametrize("error", [ValueError("wealth 123456 against 654321"), KeyboardInterrupt(), MemoryError("123456")])
def test_pilot_errors_give_nothing_away(pretend, capfd, monkeypatch, error):
    def broken(*_):
        raise error
    monkeypatch.setattr(pilot, "standard_error", broken)
    with pytest.raises(SystemExit) as stop:
        pilot.main([])
    assert stop.value.code.startswith(f"Failed: {type(error).__name__} at test_runs.py:") and "123456" not in stop.value.code
    assert capfd.readouterr() == ("", "") and not list((pretend / "results").iterdir())


def test_pilot_rehearsal_prints_only_time(capfd, monkeypatch):
    monkeypatch.setattr(pilot, "final_wealth", made_up)
    pilot.main(["--rehearse", "3"])
    out, err = capfd.readouterr()
    assert out.startswith("3 test histories took ") and len(out) < 50 and not err


def test_pilot_saves_nothing_if_the_code_changes_meanwhile(pretend, monkeypatch):
    versions = iter(["before", "after"])
    monkeypatch.setattr(freeze, "fingerprint", lambda root=None: next(versions))
    with pytest.raises(SystemExit) as stop:
        pilot.main([])
    assert stop.value.code.startswith("Refused: the code changed") and not list((pretend / "results").iterdir())


def label_runs(monkeypatch, module):
    """Each run is replaced by its own settings, so a mix-up of seeds, cases, steps or caution levels shows."""
    monkeypatch.setattr(module, "simulate", lambda seed, settings: type("P", (), {"price": (seed, settings)}))
    monkeypatch.setattr(module, "prepare", lambda price: type("M", (), {"price": price}))
    monkeypatch.setattr(module, "play", lambda market, step, case: (step, case))


def test_pilot_plays_steps_6_and_7_of_the_main_case(monkeypatch):
    label_runs(monkeypatch, pilot)
    main = Case(amount=100_000_000, monthly=0.01, caution=3)

    def label(price, step, case):
        assert price[1] == Settings(years=10, shares=20) and case == main
        return [price[0] * 10 + step] + [0] * 6
    monkeypatch.setattr(pilot, "outcome", label)
    assert pilot.final_wealth(range(4, 6)).tolist() == [[46, 47], [56, 57]]
    monkeypatch.setattr(pilot, "final_wealth", lambda seeds: list(seeds))
    monkeypatch.setattr(pilot, "standard_error", lambda *given: given)
    assert pilot.error_of(range(3)) == ([0, 1, 2], 3, payments(100_000_000, 0.01, 10))
    assert freeze.PILOT_HISTORIES == 1_000


@pytest.mark.parametrize("words", [["--rehearse", "0"], ["--rehearse", "-3"]])
def test_a_zero_never_means_the_real_run(monkeypatch, words):
    def never(*_):
        raise AssertionError("started")
    monkeypatch.setattr(freeze, "unlock", never)
    for script, more in ((pilot, []), (study, ["main"]), (study, ["side"])):
        with pytest.raises(SystemExit) as stop:
            script.main(more + words)
        assert stop.value.code == 2
    monkeypatch.setattr(pilot, "error_of", len)
    pilot.pilot(rehearse=0)  # also when called directly


@pytest.mark.parametrize("script, words", [(pilot, []), (study, ["main"]), (study, ["side"])])
def test_nothing_registered_starts_from_a_test(script, words):
    with pytest.raises(SystemExit) as stop:
        script.main(words)
    assert stop.value.code.startswith("Refused")


# Blocks

@pytest.fixture
def small(monkeypatch):
    monkeypatch.setitem(batch.PLANS, "main", SMALL)
    monkeypatch.setattr(batch, "BLOCK", 3)
    return freeze.TEST[:11]


def contents(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()}


def test_workers_and_stops_change_nothing(small, tmp_path):
    one, two, stopped = (tmp_path / name for name in ("one", "two", "stopped"))
    said = []
    batch.run("main", small, one, workers=1, say=said.append)
    batch.run("main", small, two, workers=2, say=said.append)
    assert len(contents(one)) == 4 and contents(one) == contents(two)

    def stop(line):
        said.append(line)
        if "2 of 4" in line:
            raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        batch.run("main", small, stopped, say=stop)
    (stopped / "3000001-3000003.npy").unlink(missing_ok=True)
    with pytest.raises(freeze.Refused, match="not finished: 3000001-3000003.npy"):
        batch.load("main", small, stopped)
    (stopped / "3000004-3000006.npy.99.part").write_bytes(b"half a block")
    batch.run("main", small, stopped, say=said.append)
    assert {k: v for k, v in contents(stopped).items() if not k.endswith(".part")} == contents(one)
    assert batch.load("main", small, stopped).shape == (11, 2, 9, 7)
    batch.run("main", small, stopped, say=said.append)
    assert said[-1].endswith("4 already done")


def test_blocks_hold_the_disguised_figures_of_their_seeds(small, tmp_path):
    seeds = small[:5]
    batch.run("main", seeds, tmp_path, say=lambda line: None)
    for part, path in batch._files(seeds, tmp_path):
        expected = batch.disguised(np.array([batch.figures(seed, SMALL) for seed in part]))
        assert np.array_equal(batch._read(path, part, SMALL), expected), "a block differs"


def test_a_registered_run_keeps_the_real_figures(monkeypatch, tmp_path):
    monkeypatch.setattr(batch, "figures", lambda seed, plan: np.full((2, 9, 7), float(seed)))
    batch._block((SMALL, range(5, 8), tmp_path / "x.npy", False))
    assert batch._read(tmp_path / "x.npy", range(5, 8), SMALL)[:, 0, 0, 0].tolist() == [5, 6, 7]


def test_a_damaged_block_is_done_again(small, tmp_path):
    def fill():
        for k, (part, path) in enumerate(batch._files(small, tmp_path)):
            batch._save(path, part, np.full((len(part), 2, 9, 7), float(k)))
    fill()
    assert batch.load("main", small, tmp_path)[:, 0, 0, 0].tolist() == [0] * 3 + [1] * 3 + [2] * 3 + [3] * 2
    second, part = tmp_path / "3000004-3000006.npy", small[3:6]
    whole = second.read_bytes()
    flipped = bytearray(whole)
    flipped[-9] ^= 1
    for damage in (b"", whole[:20], whole[:500], whole[:500] + bytes(len(whole) - 500), bytes(len(whole)), bytes(flipped),
                   (tmp_path / "3000001-3000003.npy").read_bytes()):
        second.write_bytes(damage)
        with pytest.raises(freeze.Refused, match="3000004-3000006.npy is missing or damaged"):
            batch.load("main", small, tmp_path)
    for wrong in (np.ones((3, 2, 9, 6)), np.ones((2, 2, 9, 7)), np.full((3, 2, 9, 7), np.nan)):
        batch._save(second, part, wrong)
        assert batch._read(second, part, SMALL) is None
    said = []
    batch.run("main", small, tmp_path, workers=1, say=said.append)
    assert "3 already done" in said[0] and len(said) == 2 and batch._read(second, part, SMALL) is not None


def test_a_block_gets_its_name_only_when_it_is_on_disk(monkeypatch, tmp_path):
    def power_cut(file):
        raise OSError
    monkeypatch.setattr(os, "fsync", power_cut)
    with pytest.raises(OSError):
        batch._save(tmp_path / "x.npy", range(3), np.ones(3))
    assert not (tmp_path / "x.npy").exists()


def test_a_block_waits_for_a_file_that_is_open(monkeypatch, tmp_path):
    real, tries = os.replace, []

    def busy(a, b):
        tries.append(1)
        if len(tries) < 3:
            raise PermissionError
        real(a, b)
    monkeypatch.setattr(os, "replace", busy)
    monkeypatch.setattr(batch.time, "sleep", lambda seconds: None)
    batch._save(tmp_path / "x.npy", range(3), np.ones(3))
    assert len(tries) == 3 and (tmp_path / "x.npy").exists()


def die(*_):
    os._exit(3)


def refuse(*_):
    raise freeze.Refused("no")


@pytest.mark.parametrize("name, broken", [("_block", die), ("_start", refuse)])
def test_a_lost_worker_ends_the_run(small, tmp_path, monkeypatch, name, broken):
    monkeypatch.setattr(batch, name, broken)
    with pytest.raises(freeze.Refused, match="a worker stopped"):
        batch.run("main", small, tmp_path, say=lambda line: None)


def test_every_worker_checks_again(small, tmp_path, monkeypatch):
    with pytest.raises(freeze.Refused, match="tests may only use test seeds"):
        batch._start("main")
    given = []

    def pool(workers, context, start, purpose):
        given.append((workers, start, purpose))
        raise KeyboardInterrupt
    monkeypatch.setattr(batch, "ProcessPoolExecutor", pool)
    for seeds in (range(1, 5), small):
        with pytest.raises(KeyboardInterrupt):
            batch.run("main", seeds, tmp_path / str(seeds[0]), say=lambda line: None)
    assert given == [(2, batch._start, ("main",)), (2, batch._start, (None,))]


@pytest.mark.parametrize("name", ["main", "side"])
def test_the_study_script(name, monkeypatch, tmp_path):
    """What the registered run passes on, with nothing really run."""
    calls = []
    monkeypatch.setattr(freeze, "ROOT", tmp_path)
    monkeypatch.setattr(freeze, "fingerprint", lambda: "code")
    monkeypatch.setattr(freeze, "unlock", lambda purpose: f"seeds of {purpose}")
    monkeypatch.setattr(batch, "run", lambda *given: calls.append(given))
    monkeypatch.setattr(batch, "load", lambda *given: given)
    monkeypatch.setattr(report, "write", lambda *given: calls.append(given))
    study.main([name])
    seeds, folder = f"seeds of {name}", tmp_path / "runs/code" / name
    assert calls == [(name, seeds, folder, 2), (name, batch.PLANS[name], (name, seeds, folder), tmp_path / "results")]


def test_a_rehearsal_leaves_nothing_behind(small, monkeypatch, tmp_path, capfd):
    used = []
    monkeypatch.setattr(freeze, "ROOT", tmp_path)
    monkeypatch.setattr(report, "write", lambda name, plan, data, folder: used.append((data.shape, folder)))
    study.main(["main", "--rehearse", "4", "--workers", "1"])
    (shape, folder), = used
    assert tmp_path not in folder.parents
    assert shape == (4, 2, 9, 7) and not folder.exists() and not list(tmp_path.iterdir())
    assert "seconds, tables" in capfd.readouterr().out.splitlines()[-1]


def test_disguise_hides_and_still_notices():
    block = np.arange(2 * 3 * 7.0).reshape(1, 2, 3, 7) + 1e8
    other = block.copy()
    other[0, 1, 2, 6] += 1e-7
    a, b = batch.disguised(block), batch.disguised(other)
    assert np.array_equal(a, batch.disguised(block)) and not (a == b).any() and a.shape == block.shape


# What is run

def test_main_run():
    plan = batch.PLANS["main"]
    assert [(e.name, e.case.amount, e.case.monthly) for e in plan.entries] == [
        (name, amount, monthly) for name, amount in
        (("Rs 10 lakh", 10 ** 8), ("Rs 50 lakh", 5 * 10 ** 8), ("Rs 1 crore", 10 ** 9)) for monthly in (0.01, 0)]
    assert all(e.settings == Settings() and replace(e.case, amount=10 ** 8, monthly=0.01) == Case() for e in plan.entries)
    assert plan.runs == [(s, 2) for s in range(7)] + [(7, 2), (7, 3), (7, 5)]


def test_side_checks_change_one_thing():
    plan = batch.PLANS["side"]
    assert plan.runs == [(s, 3) for s in range(8)] and len(plan.entries) == 40
    changes = []
    for entry in plan.entries[::2]:
        new = {**{k: v for k, v in vars(entry.settings).items() if v != getattr(Settings(), k)},
               **{k: v for k, v in vars(entry.case).items() if v != getattr(Case(), k)}}
        changes.append(new)
    assert changes == [
        dict(years=5), dict(years=20), dict(shares=10), dict(shares=30), dict(share_volatility=0.35),
        dict(tilt=0.005, tilt_months=6), dict(tilt=0.01, tilt_months=6), dict(tilt=-0.005, tilt_months=36),
        dict(failure=0.0), dict(failure=0.012), dict(failed_loss_counts=True), dict(line=1.2), dict(line=1.8),
        dict(down_to_line=True), dict(cap=2), dict(cap=4), dict(other=20_000_000), dict(surcharge=False),
        dict(amount=5 * 10 ** 8, surcharge=False), dict(amount=10 ** 9, surcharge=False)]
    assert [e.name for e in plan.entries[::2]] == [
        "5 years", "20 years", "10 shares", "30 shares", "Single-share volatility 35%", "Winners keep rising, 0.5% a month",
        "Winners keep rising, 1.0% a month", "Past losers catch up, 0.5% a month", "No failures", "Failures 1.2% a year",
        "Loss on a failed company reduces tax", "Sell line 1.2 x target", "Sell line 1.8 x target",
        "Sell down to the 7% line", "Waiting cap 2 x target", "Waiting cap 4 x target", "Other income Rs 2 lakh",
        "Surcharge off", "Surcharge off, Rs 50 lakh", "Surcharge off, Rs 1 crore"]
    for with_new, without in zip(plan.entries[::2], plan.entries[1::2]):
        assert without == with_new._replace(case=replace(with_new.case, monthly=0)) and with_new.case.monthly == 0.01


def test_figures_go_where_they_belong(monkeypatch):
    label_runs(monkeypatch, batch)
    monkeypatch.setattr(batch, "outcome", lambda price, step, case: [
        step, case.caution, case.amount, case.monthly, price[1].years, price[1].tilt, case.line])
    for plan in batch.PLANS.values():
        found = batch.figures(1, plan)
        for k, e in enumerate(plan.entries):
            for r, (step, caution) in enumerate(plan.runs):
                assert found[k, r].tolist() == [step, caution, e.case.amount, e.case.monthly, e.settings.years,
                                                e.settings.tilt, e.case.line]


# Tables

@pytest.mark.parametrize("name", ["main", "side"])
def test_tables(name, tmp_path):
    """Made-up figures that differ between histories, entries and runs. Every number is worked out again on its own."""
    plan, rng = batch.PLANS[name], np.random.default_rng(3_000_001)
    data = np.exp(rng.normal(0, 0.3, (60, len(plan.entries), len(plan.runs), len(FIGURES))))
    data *= rng.uniform(1, 1.05, data.shape[1:]) * [2e8, 2e8, 0.2, 0.1, 1e7, 1e6, 500]
    report.write(name, plan, data, tmp_path)
    found = json.loads((tmp_path / f"{name}.json").read_text())
    assert [(e["case"], e["new money"], e["caution"]) for e in found] == [
        (e.name, bool(e.case.monthly), c) for e in plan.entries for c in plan.cautions]
    text = (tmp_path / f"{name}.md").read_text(encoding="utf-8").split("\n## ")
    assert len(text) == 1 + len(found)

    draws = np.random.Generator(np.random.PCG64(4_000_001))
    drawn = np.array([draws.integers(0, 60, 60) for _ in range(2_000)])
    k = 0
    for number, entry in enumerate(plan.entries):
        paid = payments(entry.case.amount, entry.case.monthly, entry.settings.years)
        for caution in plan.cautions:
            section, steps, before = text[1 + k], found[k]["steps"], None
            money = "with new money" if entry.case.monthly else "no new money"
            assert section.startswith(f"{entry.name}, {money}, caution level {caution}\n")
            table = [[cell.strip() for cell in line.strip("|").split("|")] for line in section.splitlines() if "|" in line]
            for step in range(8):
                run = next(r for r, (s, c) in enumerate(plan.runs) if s == step and (step < 7 or c == caution))
                figures, shown = data[:, number, run], steps[step]
                useful = usefulness(figures[:, 0] / 1e8, caution)
                sure = guaranteed(useful.mean(), caution) * 1e8
                rate = yearly(sure, paid)
                rates_drawn = yearly(guaranteed(useful[drawn].mean(axis=1), caution) * 1e8, paid)
                expected = {"guaranteed amount": sure, "% a year": rate, "average final wealth": figures[:, 0].mean(),
                            "median final wealth": np.median(figures[:, 0]), "worst 5%": np.sort(figures[:, 0])[:3].mean(),
                            **{FIGURES[f]: figures[:, f].mean() for f in range(1, 7)}}
                if step:
                    low, high = np.percentile(rates_drawn - before[1], [2.5, 97.5])
                    expected.update(gap=rate - before[0], low=low, high=high)
                    ends = [BANDS.index(band(x)) for x in (low, high)]
                    assert shown["band"] == ("" if ends[0] == ends[1] else "unclear: ") + ", ".join(
                        BANDS[ends[0]:ends[1] + 1])
                before = rate, rates_drawn
                numbers = {key: x for key, x in shown.items() if key not in ("step", "band")}
                assert numbers == pytest.approx({key: float(x) for key, x in expected.items()}, rel=1e-7)

                cells = dict(zip(table[0], table[2 + step]))
                lakh = {"Guaranteed": "guaranteed amount", "Average": "average final wealth", "Median": "median final wealth",
                        "Worst 5%": "worst 5%", "Before the final sale": "before the final sale", "Tax": "tax",
                        "Charges": "charges"}
                assert cells == {
                    "Step": shown["step"], "Guaranteed, % a year": f"{rate:.4f}", "Band": shown.get("band", ""),
                    "Gap to the step before (95% interval)":
                        f"{shown['gap']:+.4f} ({shown['low']:+.4f} to {shown['high']:+.4f})" if step else "",
                    "Volatility": f"{100 * shown['yearly volatility']:.1f}%", "Trades": f"{shown['trades']:.0f}",
                    "Largest weight": f"{100 * shown['largest weight']:.1f}%",
                    **{title: f"{shown[key] / 10_000_000:.2f}" for title, key in lakh.items()}}
                assert shown["step"].startswith(f"{step} ")
            if name == "main" and (entry.case, caution) == (Case(), 3):
                engine = steps[7]
                assert f"step 7 against step 6: {engine['band']}.** Gap {engine['gap']:+.4f}% a year" in text[0]
                assert f"95% interval {engine['low']:+.4f} to {engine['high']:+.4f}." in text[0]
            k += 1
    assert ("Main comparison" in text[0]) == (name == "main")
