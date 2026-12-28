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


@pytest.fixture
def after_pilot(repo, monkeypatch):
    """N is committed by the pilot's code. Then the code changes, as it did on 2026-12-28. There is no tag yet."""
    monkeypatch.setattr(freeze, "PILOT_CODE", freeze.fingerprint(repo))
    save_n(repo)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    (repo / "taxstudy/a.py").write_bytes(b"x = 2\n")
    git(repo, "commit", "-qam", "the harvest rule")
    return repo


def save_n(repo, record=None):
    (repo / freeze.N_FILE).write_text(json.dumps(record or freeze.pilot_record("0.050000", repo)))


def test_study_starts_only_with_a_committed_n(repo, monkeypatch):
    monkeypatch.setattr(freeze, "PILOT_CODE", freeze.fingerprint(repo))
    git(repo, "tag", freeze.TAG)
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


def test_the_study_needs_the_new_tag(after_pilot):
    """The pilot's old code is accepted by name, but the study runs only on the code at the tag."""
    assert freeze.fingerprint(after_pilot) != freeze.PILOT_CODE
    with pytest.raises(freeze.Refused, match=f"not frozen yet: there is no tag {freeze.TAG}"):
        freeze.seeds_for("main", after_pilot)
    git(after_pilot, "branch", freeze.TAG)  # a branch of that name is not a tag
    with pytest.raises(freeze.Refused, match="not frozen yet"):
        freeze.seeds_for("main", after_pilot)
    git(after_pilot, "tag", "-a", freeze.TAG, "-m", "frozen again")
    assert freeze.seeds_for("main", after_pilot) == range(1, 7_001)
    assert freeze.seeds_for("side", after_pilot) == range(1, 5_001)


@pytest.mark.parametrize("name", ["taxstudy/a.py", "taxstudy/new.py", "scripts/pilot.py", "scripts/study.py", "pyproject.toml"])
def test_code_other_than_the_tag_is_refused(after_pilot, name):
    git(after_pilot, "tag", freeze.TAG)
    with open(after_pilot / name, "ab") as f:
        f.write(b"# changed\n")
    git(after_pilot, "add", ".")
    git(after_pilot, "commit", "-qm", "changed after the tag")
    with pytest.raises(freeze.Refused, match=f"not the code at the tag {freeze.TAG}"):
        freeze.committed_n(after_pilot)


def test_even_the_code_of_the_pilot_is_refused(after_pilot):
    git(after_pilot, "tag", freeze.TAG)
    (after_pilot / "taxstudy/a.py").write_bytes(b"x = 1\n")
    git(after_pilot, "commit", "-qam", "back to the old rule")
    assert freeze.fingerprint(after_pilot) == freeze.PILOT_CODE
    with pytest.raises(freeze.Refused, match="not the code at the tag"):
        freeze.committed_n(after_pilot)


def test_only_the_registered_pilot_is_accepted(repo):
    """Not a new pilot, even one run by the code at the tag."""
    save_n(repo)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    git(repo, "tag", freeze.TAG)
    with pytest.raises(freeze.Refused, match="not what the registered pilot left behind"):
        freeze.committed_n(repo)


def test_the_registered_pilot():
    record = json.loads((freeze.ROOT / freeze.N_FILE).read_text())
    assert record == {**freeze.pilot_record("0.032614"), "code": freeze.PILOT_CODE}
    assert (record["histories"], record["side_check_histories"], record["code"]) == (5_000, 5_000, "12f7058ef5801ecc")


def test_changed_code_is_refused(repo):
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
    freeze.check_code(repo)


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
    (repo / "bisect.py").unlink()
    (repo / "taxstudy/a.cp310-win_amd64.pyd").write_bytes(b"")
    with pytest.raises(freeze.Refused, match="remove from taxstudy: a.cp310-win_amd64.pyd"):
        freeze.check_code(repo)


def test_the_registered_order(repo, monkeypatch):
    """Pilot, commit N, main, side. Other scripts and results may come in between."""
    with pytest.raises(freeze.Refused, match="N is not committed"):
        freeze.seeds_for("main", repo)
    assert freeze.seeds_for("pilot", repo) == range(1_000_001, 1_001_001)
    monkeypatch.setattr(freeze, "PILOT_CODE", freeze.fingerprint(repo))
    save_n(repo)
    with pytest.raises(freeze.Refused, match="already been run"):
        freeze.seeds_for("pilot", repo)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    git(repo, "tag", freeze.TAG)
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


def test_an_n_that_does_not_follow_is_refused(repo, monkeypatch):
    monkeypatch.setattr(freeze, "PILOT_CODE", freeze.fingerprint(repo))
    git(repo, "tag", freeze.TAG)
    save_n(repo, {**freeze.pilot_record("0.050000", repo), "histories": 6_000})
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "N")
    with pytest.raises(freeze.Refused, match="not what the registered pilot left behind"):
        freeze.committed_n(repo)


def test_wrong_package_version_is_refused(repo, monkeypatch):
    monkeypatch.setattr(freeze, "version", lambda name: "0")
    with pytest.raises(freeze.Refused, match="numpy is 0"):
        freeze.check_code(repo)


def test_line_endings_do_not_count(repo):
    before = freeze.fingerprint(repo)
    (repo / "taxstudy/a.py").write_bytes(b"x = 1\r\n")
    assert freeze.fingerprint(repo) == before
