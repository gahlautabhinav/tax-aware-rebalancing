"""Seeds, N, and the checks that keep a run from starting on the wrong code. Uses small repositories made for the test."""
import json
import subprocess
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


def git(repo, *words):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t", "-c", "core.autocrlf=false", *words],
                   check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    for name in ("taxstudy", "scripts", "results"):
        (tmp_path / name).mkdir()
    (tmp_path / "taxstudy/a.py").write_bytes(b"x = 1\n")
    (tmp_path / "scripts/b.py").write_bytes(b"y = 1\n")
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
    for name in ("taxstudy/a.py", "scripts/b.py", "pyproject.toml", "taxstudy/new.py"):
        path = repo / name
        before = path.read_bytes() if path.exists() else None
        path.write_bytes((before or b"") + b"# changed\n")
        with pytest.raises(freeze.Refused, match="changed or not committed"):
            freeze.check_code(repo)
        path.unlink() if before is None else path.write_bytes(before)
    freeze.committed_n(repo)
    (repo / "taxstudy/a.py").write_bytes(b"x = 2\n")
    git(repo, "commit", "-qam", "committed, but not the code of the pilot")
    with pytest.raises(freeze.Refused, match="changed since the pilot"):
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
