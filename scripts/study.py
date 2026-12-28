"""The main run and the side checks (PREREGISTRATION.md, sections 8 and 9). Both refuse to start until N is
committed and the code is exactly the code at the tag named in taxstudy/freeze.py.

Run as the module `scripts.study` from the repository root:
    main | side          the registered run. Stop it at any time and run it again: finished blocks are kept in runs/.
                         Tables are written to results/ only when every history is done
    --workers W          2 unless given
    --rehearse K         the same work on K test histories, in a temporary folder. Saves only made-up figures there,
                         deletes them at the end, and prints only times
"""
import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from taxstudy import batch, freeze, report  # noqa: E402


def rehearse(name, histories, workers):
    with tempfile.TemporaryDirectory() as folder:
        folder, seeds, began = Path(folder), freeze.TEST[:histories], time.perf_counter()
        batch.run(name, seeds, folder / "blocks", workers)
        ran = time.perf_counter()
        report.write(name, batch.PLANS[name], batch.load(name, seeds, folder / "blocks"), folder)
        print(f"histories {ran - began:.1f} seconds, tables {time.perf_counter() - ran:.1f} seconds")


def main(words=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=("main", "side"))
    parser.add_argument("--workers", type=freeze.count, default=2)
    parser.add_argument("--rehearse", type=freeze.count)
    options = parser.parse_args(words)
    try:
        if options.rehearse is not None:
            rehearse(options.name, options.rehearse, options.workers)
            return
        seeds = freeze.unlock(options.name)
        blocks = freeze.ROOT / "runs" / freeze.fingerprint() / options.name
        batch.run(options.name, seeds, blocks, options.workers)
        report.write(options.name, batch.PLANS[options.name], batch.load(options.name, seeds, blocks),
                     freeze.ROOT / "results")
        print(f"written: results/{options.name}.md")
    except freeze.Refused as reason:
        sys.exit(f"Refused: {reason}")


if __name__ == "__main__":
    main()
