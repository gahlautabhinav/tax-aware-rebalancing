"""The pilot and the block runner. Wealth is made up or never leaves the worker: rehearsals save only made-up figures,
which change whenever a real one does. So equal files mean equal results.
"""
import json
from dataclasses import replace

import numpy as np
import pytest

from scripts import pilot, study
from taxstudy import batch, freeze, report
from taxstudy.measure import FIGURES, payments, rates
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
    monkeypatch.setattr(freeze, "fingerprint", lambda root: "code")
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
    with pytest.raises(freeze.Refused, match="not finished"):
        (stopped / "3000001-3000003.npy").unlink(missing_ok=True)
        batch.load("main", small, stopped)
    (stopped / "3000004-3000006.npy.99.part").write_bytes(b"half a block")
    batch.run("main", small, stopped, say=said.append)
    assert {k: v for k, v in contents(stopped).items() if not k.endswith(".part")} == contents(one)
    assert batch.load("main", small, stopped).shape == (11, 2, 9, 7)
    batch.run("main", small, stopped, say=said.append)
    assert said[-1].endswith("4 already done")


def test_a_damaged_block_is_refused(small, tmp_path):
    for part, path in batch._files(small, tmp_path):
        np.save(path, np.ones((len(part), 2, 9, 7)))
    batch.load("main", small, tmp_path)
    np.save(tmp_path / "3000004-3000006.npy", np.full((3, 2, 9, 7), np.nan))
    with pytest.raises(freeze.Refused, match="damaged"):
        batch.load("main", small, tmp_path)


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
    for with_new, without in zip(plan.entries[::2], plan.entries[1::2]):
        assert without == with_new._replace(case=replace(with_new.case, monthly=0)) and with_new.case.monthly == 0.01


def test_figures_go_where_they_belong(monkeypatch):
    """Each run is replaced by its own label, so a mix-up of cases, steps or caution levels shows."""
    monkeypatch.setattr(batch, "simulate", lambda seed, settings: type("P", (), {"price": settings}))
    monkeypatch.setattr(batch, "prepare", lambda price: type("M", (), {"price": price}))
    monkeypatch.setattr(batch, "play", lambda market, step, case: (step, case))
    monkeypatch.setattr(batch, "outcome", lambda price, step, case: [
        step, case.caution, case.amount, case.monthly, price.years, price.tilt, case.line])
    for plan in batch.PLANS.values():
        found = batch.figures(1, plan)
        for k, e in enumerate(plan.entries):
            for r, (step, caution) in enumerate(plan.runs):
                assert found[k, r].tolist() == [step, caution, e.case.amount, e.case.monthly, e.settings.years,
                                                e.settings.tilt, e.case.line]


# Tables

def test_tables(tmp_path):
    """Made-up wealth in which step k ends k% a year above step 0, plus 10 x its caution level for the engine."""
    plan, rng = batch.PLANS["main"], np.random.default_rng(3_000_001)
    data = np.empty((60, 6, 10, len(FIGURES)))
    data[:] = rng.random((60, 6, 10, len(FIGURES)))
    for k, entry in enumerate(plan.entries):
        paid = payments(entry.case.amount, entry.case.monthly, 10)
        for r, (step, caution) in enumerate(plan.runs):
            rate = 1 + (step if step < 7 else 10 * caution) / 100
            data[:, k, r, 0] = sum(money * rate ** years for money, years in paid)
    report.write("main", plan, data, tmp_path)
    found = json.loads((tmp_path / "main.json").read_text())
    assert [(e["case"], e["new money"], e["caution"]) for e in found] == [
        (name, new, c) for name in ("Rs 10 lakh", "Rs 50 lakh", "Rs 1 crore") for new in (True, False) for c in (2, 3, 5)]
    for number, entry in enumerate(found):
        steps, c = entry["steps"], entry["caution"]
        assert [s["% a year"] for s in steps] == pytest.approx([0, 1, 2, 3, 4, 5, 6, 10 * c], abs=1e-8)
        assert [s["gap"] for s in steps[1:]] == pytest.approx([1] * 6 + [10 * c - 6], abs=1e-8)
        assert "gap" not in steps[0] and all(s["band"] == "win" for s in steps[1:])
        engine = 7 + (2, 3, 5).index(c)
        assert steps[7]["tax"] == pytest.approx(data[:, number // 3, engine, 4].mean())
        assert steps[4]["trades"] == pytest.approx(data[:, number // 3, 4, 6].mean())
        assert steps[4]["guaranteed amount"] == pytest.approx(steps[4]["median final wealth"])
    text = (tmp_path / "main.md").read_text(encoding="utf-8")
    assert "**Main comparison, step 7 against step 6: win.** Gap +24.000% a year" in text
    assert text.count("\n## ") == 18
    report.write("side", batch.PLANS["side"], np.ones((3, 40, 8, 7)) * 1e8, tmp_path)
    assert "Main comparison" not in (tmp_path / "side.md").read_text(encoding="utf-8")
