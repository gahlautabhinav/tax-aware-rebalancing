"""Which seeds may be used when, and whether the code is the code that was frozen (PREREGISTRATION.md, section 8).

Test seeds always work. Every other seed is refused until `unlock` has checked that its run may start.
"""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from fractions import Fraction
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).parent.parent
STUDY, PILOT = range(1, 1_000_001), range(1_000_001, 2_000_001)
REALISM, TEST = range(2_000_001, 3_000_001), range(3_000_001, 4_000_001)
PILOT_HISTORIES, REALISM_HISTORIES = 1_000, 200
SIDE_HISTORIES = 5_000  # 2,000 if the side checks had been expected to take over 10 hours; timed on test seeds
CODE = ("taxstudy", "scripts/pilot.py", "scripts/study.py", "pyproject.toml")  # everything that can change a result
TESTING = ("PYTEST_CURRENT_TEST", "TAXSTUDY_TESTS")  # the second is set by tests/conftest.py, also for subprocesses
N_FILE = "results/pilot.json"
# The harvest rule changed after the pilot (amendment of 2026-12-28). So the pilot's code is accepted by its fingerprint,
# and the study's code must be the code at this tag.
PILOT_CODE, TAG = "12f7058ef5801ecc", "p3-frozen-2"

_open = range(0)


class Refused(Exception):
    """A run that may not start."""


def count(text):
    """A command-line number. Zero must not look like a missing option, which would start the registered run."""
    if (number := int(text)) < 1:
        raise ValueError
    return number


def check_seed(seed):
    if seed not in TEST and seed not in _open:
        raise Refused(f"seed {seed} is not open: use test seeds, from {TEST[0]:,}")


def unlock(purpose):
    """Open the seeds of a run and return them, or refuse. Never from a test."""
    global _open
    if "pytest" in sys.modules or any(name in os.environ for name in TESTING):
        raise Refused("tests may only use test seeds")
    _open = seeds_for(purpose, ROOT)
    return _open


def seeds_for(purpose, root):
    """The seeds of a run, if it may start now."""
    if purpose == "realism":
        return REALISM[:REALISM_HISTORIES]
    if purpose == "pilot":
        check_code(root)
        if (root / N_FILE).exists():
            raise Refused(f"the pilot has already been run: see {N_FILE}")
        return PILOT[:PILOT_HISTORIES]
    main, side = committed_n(root)
    return STUDY[:{"main": main, "side": side}[purpose]]


def fingerprint(root=ROOT):
    """Changes when any code or setting of the study changes. Line endings don't count."""
    return hashlib.sha256(repr(sorted(_on_disk(root).items())).encode()).hexdigest()[:16]


def _on_disk(root):
    files = [*(root / "taxstudy").rglob("*.py"), *(root / name for name in CODE[1:])]
    return {f.relative_to(root).as_posix(): f.read_bytes().replace(b"\r\n", b"\n") for f in files}


def check_code(root):
    """The code must be exactly what is committed, with the pinned packages."""
    names = [name for name in _git(root, "ls-tree", "-r", "--name-only", "HEAD", "--", *CODE).decode().split("\n")
             if name.endswith((".py", ".toml"))]
    committed = {name: _git(root, "show", f"HEAD:{name}").replace(b"\r\n", b"\n") for name in names}
    here = _on_disk(root)  # compared file by file, so nothing hidden from `git status` gets past
    if changed := sorted(name for name in {*here, *committed} if here.get(name) != committed.get(name)):
        raise Refused("the code is changed or not committed: " + ", ".join(changed))
    # The root comes first when Python looks for a module, so a stray file there could replace a real one.
    if stray := sorted(f.name for f in root.iterdir() if f.suffix in (".py", ".pyd") or f.name in ("numpy", "numba", "llvmlite")):
        raise Refused("remove from the main folder: " + ", ".join(stray))
    if stray := sorted(f.name for f in (root / "taxstudy").rglob("*.pyd")):  # Python prefers them to a .py of the same name
        raise Refused("remove from taxstudy: " + ", ".join(stray))
    pins = re.findall(r'"(\w+)==([\w.]+)"', (root / "pyproject.toml").read_text(encoding="utf-8"))
    for name, wanted in pins:
        if version(name) != wanted:
            raise Refused(f"{name} is {version(name)}, not {wanted}")


def committed_n(root):
    """N and the number of side-check histories, if N is the registered pilot's and the code is the code at the tag."""
    check_code(root)
    try:
        committed = json.loads(_git(root, "show", f"HEAD:{N_FILE}"))
    except subprocess.CalledProcessError:
        raise Refused(f"N is not committed: there is no {N_FILE} in the last commit") from None
    if not (root / N_FILE).exists() or json.loads((root / N_FILE).read_text(encoding="utf-8")) != committed:
        raise Refused(f"{N_FILE} differs from the committed one")
    if len(_git(root, "log", "--format=%h", "--", N_FILE).split()) != 1:
        raise Refused(f"{N_FILE} was committed more than once: N is fixed by one pilot")
    if committed != {**pilot_record(committed["standard_error"], root), "code": PILOT_CODE}:
        raise Refused(f"{N_FILE} is not what the registered pilot left behind")
    try:
        tagged = _git(root, "ls-tree", "-r", f"refs/tags/{TAG}", "--", *CODE)
    except subprocess.CalledProcessError:
        raise Refused(f"the code is not frozen yet: there is no tag {TAG}") from None
    if tagged != _git(root, "ls-tree", "-r", "HEAD", "--", *CODE):
        raise Refused(f"the code is not the code at the tag {TAG}")
    return committed["histories"], committed["side_check_histories"]


def pilot_record(standard_error, root=ROOT):
    """What the pilot leaves behind. `standard_error` is text, so that N can be worked out again exactly."""
    return dict(standard_error=standard_error, histories=histories_needed(Fraction(standard_error)),
                side_check_histories=SIDE_HISTORIES, code=fingerprint(root))


def histories_needed(standard_error):
    """N = 1,000 x (1.96 x standard error / 0.04)^2, up to the next 1,000, from 5,000 to 50,000. Exact arithmetic."""
    thousands = math.ceil((Fraction(standard_error) * 49) ** 2)
    return min(max(thousands, 5), 50) * 1_000


def _git(root, *words):
    return subprocess.run(["git", "-C", str(root), *words], check=True, capture_output=True).stdout
