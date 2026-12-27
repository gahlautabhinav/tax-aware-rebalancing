"""Seeds, N, and the checks that keep a run from starting on the wrong code. Uses small repositories made for the test."""
import json
import subprocess
import sys
from fractions import Fraction

import pytest

from taxstudy import freeze
from taxstudy.prices import Settings, simulate


@pytest.mark.parametrize("error, n", [
    ("0.05", 7_000), ("0.04", 5_000), ("0", 5_000), ("0.14", 48_000), ("0.15", 50_000), ("9", 50_000),
    (Fraction(3, 49), 9_000), (Fraction(3, 49) + Fraction(1, 10 ** 9), 10_000), (Fraction(8, 49), 50_000),
])
def test_52_histories_needed(error, n):
    assert freeze.histories_needed(Fraction(error)) == n


@pytest.mark.parametrize("seed", [0, 1, 50_000, 1_000_000, 1_000_001, 1_001_000, 2_000_000, 2_000_001, 3_000_000, 4_000_001])
def test_other_seeds_are_closed(seed):
    with pytest.raises(freeze.Refused):
        simulate(seed, Settings(years=1))


@pytest.mark.parametrize("purpose", ["pilot", "main", "side", "realism"])
def test_a_test_can_never_open_them(purpose):
    with pytest.raises(freeze.Refused, match="tests may only use test seeds"):
        freeze.unlock(purpose)


@pytest.mark.parametrize("left", ["PYTEST_CURRENT_TEST", "TAXSTUDY_TESTS"])
def test_nor_can_what_a_test_starts(left, monkeypatch):
    """A program started by a test has no pytest of its own, only what it inherits."""
    monkeypatch.delitem(sys.modules, "pytest")
    for name in freeze.TESTING:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(freeze, "seeds_for", lambda purpose, root: 1 / 0)
    with pytest.raises(ZeroDivisionError):  # without any sign of a test it would go on
        freeze.unlock("main")
    monkeypatch.setenv(left, "1")
    with pytest.raises(freeze.Refused, match="tests may only use test seeds"):
        freeze.unlock("main")


@pytest.mark.parametrize("text", ["0", "-5", "x"])
def test_counts(text):
    assert freeze.count("3") == 3
    with pytest.raises(ValueError):
        freeze.count(text)


def git(repo, *words):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t", "-c", "core.autocrlf=false", *words],
                   check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    for name in ("taxstudy", "scripts", "results"):
        (tmp_path / name).mkdir()
    (tmp_path / "taxstudy/a.py").write_bytes(b"x = 1\n")
    for name in ("pilot", "study", "realism"):
        (tmp_path / f"scripts/{name}.py").write_bytes(b"y = 1\n")
    (tmp_path / "pyproject.toml").write_bytes((freeze.ROOT / "pyproject.toml").read_bytes())
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "code")
    return tmp_path


def save_n(repo, record=None):
    (repo / freeze.N_FILE).write_text(json.dumps(record or freeze.pilot_record("0.050000", repo)))


def test_study_starts_only_with_a_committed_n(repo):
    freeze.check_code(repo)
    with pytest.raises(freeze.Refused, match="N is not committed"):
        freeze.committed_n(repo)
    save_n(repo)
    with pytest.raises(freeze.Refused, match="N is not committed"):
        freeze.committed_n(repo)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    assert freeze.committed_n(repo) == (7_000, 5_000)
    (repo / "README.md").write_text("other files may change")
    assert freeze.committed_n(repo) == (7_000, 5_000)
    save_n(repo, freeze.pilot_record("0.060000", repo))
    with pytest.raises(freeze.Refused, match="differs"):
        freeze.committed_n(repo)


def test_changed_code_is_refused(repo):
    save_n(repo)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    first = freeze.fingerprint(repo)
    for name in ("taxstudy/a.py", "scripts/pilot.py", "scripts/study.py", "pyproject.toml", "taxstudy/new.py"):
        path = repo / name
        before = path.read_bytes() if path.exists() else None
        path.write_bytes((before or b"") + b"# changed\n")
        with pytest.raises(freeze.Refused, match="changed or not committed"):
            freeze.check_code(repo)
        with pytest.raises(freeze.Refused, match="changed or not committed"):
            freeze.seeds_for("pilot", repo)
        assert freeze.fingerprint(repo) != first
        path.unlink() if before is None else path.write_bytes(before)
    freeze.committed_n(repo)
    (repo / "taxstudy/a.py").write_bytes(b"x = 2\n")
    git(repo, "commit", "-qam", "committed, but not the code of the pilot")
    with pytest.raises(freeze.Refused, match="changed since the pilot"):
        freeze.committed_n(repo)


def test_hidden_and_stray_files_are_refused(repo):
    git(repo, "update-index", "--skip-worktree", "taxstudy/a.py")  # `git status` no longer shows it
    (repo / "taxstudy/a.py").write_bytes(b"x = 2\n")
    with pytest.raises(freeze.Refused, match="changed or not committed: taxstudy/a.py"):
        freeze.check_code(repo)
    (repo / "taxstudy/a.py").write_bytes(b"x = 1\r\n")
    freeze.check_code(repo)
    (repo / "bisect.py").write_bytes(b"")
    with pytest.raises(freeze.Refused, match="remove from the main folder: bisect.py"):
        freeze.check_code(repo)


def test_the_registered_order(repo):
    """Pilot, commit N, main, side. Other scripts and results may come in between."""
    with pytest.raises(freeze.Refused, match="N is not committed"):
        freeze.seeds_for("main", repo)
    assert freeze.seeds_for("pilot", repo) == range(1_000_001, 1_001_001)
    save_n(repo)
    with pytest.raises(freeze.Refused, match="already been run"):
        freeze.seeds_for("pilot", repo)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    assert freeze.seeds_for("main", repo) == range(1, 7_001)
    (repo / "scripts/readme_numbers.py").write_text("z = 1")
    (repo / "results/main.md").write_text("made up")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "results")
    assert freeze.seeds_for("side", repo) == range(1, 5_001)
    assert freeze.seeds_for("realism", repo) == range(2_000_001, 2_000_201)


def test_n_is_committed_once(repo):
    for error in ("0.050000", "0.060000"):
        save_n(repo, freeze.pilot_record(error, repo))
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "N")
    with pytest.raises(freeze.Refused, match="more than once"):
        freeze.committed_n(repo)


def test_an_n_that_does_not_follow_is_refused(repo):
    save_n(repo, {**freeze.pilot_record("0.050000", repo), "histories": 6_000})
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    with pytest.raises(freeze.Refused, match="changed since the pilot"):
        freeze.committed_n(repo)


def test_wrong_package_version_is_refused(repo, monkeypatch):
    monkeypatch.setattr(freeze, "version", lambda name: "0")
    with pytest.raises(freeze.Refused, match="numpy is 0"):
        freeze.check_code(repo)


def test_line_endings_do_not_count(repo):
    before = freeze.fingerprint(repo)
    (repo / "taxstudy/a.py").write_bytes(b"x = 1\r\n")
    assert freeze.fingerprint(repo) == before
