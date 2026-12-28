"""Nine blocks of the side plan on test histories, saved in rehearsal/ as made-up figures that depend on every real one.

The last block holds a history in which a share falls to 1 paisa and one search covers over a billion units.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from taxstudy import batch  # noqa: E402

if __name__ == "__main__":
    for seeds in (range(3_000_001, 3_000_401), range(3_504_951, 3_505_001)):
        batch.run("side", seeds, ROOT / "rehearsal")
