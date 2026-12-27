"""The pilot (PREREGISTRATION.md, section 8): 1,000 histories, only to choose N.

Run as the module `scripts.pilot` from the repository root:
    no option    the registered pilot. Prints the standard error of the main gap and N, and saves both, with the
                 fingerprint of the code, in results/pilot.json. Commit that file before the study
    --rehearse K the same work on K test histories. Prints only the time it took

The gap, its sign and every step's wealth stay in memory. An error says where it happened, never with which values.
"""
import argparse
import json
import os
import sys
import time
import traceback
import warnings

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

from taxstudy import freeze  # noqa: E402
from taxstudy.measure import outcome, payments, standard_error  # noqa: E402
from taxstudy.prices import Settings, simulate  # noqa: E402
from taxstudy.run import Case, play, prepare  # noqa: E402


def final_wealth(seeds):
    """Steps 6 and 7 in the main case, a row per history."""
    out = np.empty((len(seeds), 2))
    for k, seed in enumerate(seeds):
        market = prepare(simulate(seed, Settings()).price)
        out[k] = [outcome(market.price, *play(market, step, Case()))[0] for step in (6, 7)]
    return out


def error_of(seeds):
    return standard_error(final_wealth(seeds), Case().caution, payments(Case().amount, Case().monthly, Settings().years))


def pilot(rehearse=None):
    if rehearse is not None:
        began = time.perf_counter()
        error_of(freeze.TEST[:rehearse])
        print(f"{rehearse} test histories took {time.perf_counter() - began:.1f} seconds")
        return
    seeds, code = freeze.unlock("pilot"), freeze.fingerprint()
    record = freeze.pilot_record(error_of(seeds))
    freeze.check_code(freeze.ROOT)
    if record["code"] != code:
        raise freeze.Refused("the code changed while the pilot was running, so nothing was saved")
    (freeze.ROOT / freeze.N_FILE).write_bytes((json.dumps(record, indent=1) + "\n").encode())
    print(f"Standard error of the main gap: {record['standard_error']}% a year")
    print(f"N: {record['histories']:,}")


def main(words=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--rehearse", type=freeze.count)
    options = parser.parse_args(words)
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    try:
        pilot(options.rehearse)
    except freeze.Refused as reason:
        problem = f"Refused: {reason}"
    except BaseException as error:  # the message could hold a value, so only its kind and place are shown
        place = traceback.extract_tb(error.__traceback__)[-1]
        problem = f"Failed: {type(error).__name__} at {os.path.basename(place.filename)}:{place.lineno}"
    else:
        return
    sys.exit(problem)


if __name__ == "__main__":
    main()
