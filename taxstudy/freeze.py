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
CODE = ("taxstudy", "scripts", "pyproject.toml")
N_FILE = "results/pilot.json"

_open = range(0)


class Refused(Exception):
    """A run that may not start."""


def check_seed(seed):
    if seed not in TEST and seed not in _open:
        raise Refused(f"seed {seed} is not open: use test seeds, from {TEST[0]:,}")


def unlock(purpose):
    """Open the seeds of a run and return them, or refuse. Never from a test."""
    global _open
    if "pytest" in sys.modules or "PYTEST_CURRENT_TEST" in os.environ:
        raise Refused("tests may only use test seeds")
    if purpose == "realism":
        seeds = REALISM[:REALISM_HISTORIES]
    elif purpose == "pilot":
        check_code(ROOT)
        if (ROOT / N_FILE).exists():
            raise Refused(f"the pilot has already been run: see {N_FILE}")
        seeds = PILOT[:PILOT_HISTORIES]
    elif purpose in ("main", "side"):
        n, side = committed_n(ROOT)
        seeds = STUDY[:n if purpose == "main" else side]
    else:
        raise ValueError(purpose)
    _open = seeds
    return seeds


def fingerprint(root=ROOT):
    """Changes when any code or setting of the study changes. Line endings don't count."""
    files = [root / "pyproject.toml", *(f for folder in ("taxstudy", "scripts") for f in (root / folder).rglob("*.py"))]
    parts = sorted((f.relative_to(root).as_posix(), f.read_bytes().replace(b"\r\n", b"\n")) for f in files)
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


def check_code(root):
    """The code must be exactly what is committed, with the pinned packages."""
    if changed := _git(root, "status", "--porcelain", "--untracked-files=all", "--", *CODE).strip():
        raise Refused("the code is changed or not committed:\n" + changed)
    pins = re.findall(r'"(\w+)==([\w.]+)"', (root / "pyproject.toml").read_text(encoding="utf-8"))
    for name, wanted in pins:
        if version(name) != wanted:
            raise Refused(f"{name} is {version(name)}, not {wanted}")


def committed_n(root):
    """N and the number of side-check histories, if N is committed and the code is still the code of the pilot."""
    check_code(root)
    try:
        committed = json.loads(_git(root, "show", f"HEAD:{N_FILE}"))
    except subprocess.CalledProcessError:
        raise Refused(f"N is not committed: there is no {N_FILE} in the last commit") from None
    if not (root / N_FILE).exists() or json.loads((root / N_FILE).read_text(encoding="utf-8")) != committed:
        raise Refused(f"{N_FILE} differs from the committed one")
    if committed != pilot_record(committed["standard_error"], root):
        raise Refused("the code or N has changed since the pilot")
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
    return subprocess.run(["git", "-C", str(root), *words], check=True, capture_output=True, encoding="utf-8").stdout
