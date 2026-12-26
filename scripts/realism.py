"""Do the simulated prices behave like real ones? The ten checks of PREREGISTRATION.md, section 7.

Run as the module `scripts.realism` from the repository root:
    no option   the registered run: 200 histories, seeds from 2,000,001. Writes results/realism.md and .json
    --debug     two test histories, to see that the code runs. Prints no result
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

from taxstudy.freeze import REALISM, REALISM_HISTORIES, unlock
from taxstudy.prices import DAY_1, MONTH, YEAR, Settings, simulate

FIRST_SEED, HISTORIES = REALISM[0], REALISM_HISTORIES


def autocorrelation(x, lag):
    d = x - x.mean()
    return (d[lag:] * d[:-lag]).sum() / (d * d).sum()


def excess_kurtosis(x):
    d = x - x.mean(axis=0)
    return (d ** 4).mean(axis=0) / (d ** 2).mean(axis=0) ** 2 - 3


def tail_index(x, share=0.05):
    """Hill estimator on the largest `share` of absolute values. Lower means more extreme days."""
    size = np.sort(np.abs(x))[::-1]
    k = int(len(size) * share)
    return 1 / np.log(size[:k] / size[k]).mean()


def pair_correlation(r):
    c = np.corrcoef(r.T)
    return c[np.triu_indices(len(c), 1)].mean()


def monthly(r):
    return (1 + r).reshape(-1, MONTH, *r.shape[1:]).prod(axis=1) - 1


def measure(paths):
    """Everything one history contributes. Daily figures use every study day."""
    price, index = paths.price, paths.market
    m = index[DAY_1:] / index[DAY_1 - 1:-1] - 1
    survived = price[-1] > 0
    kept = price[:, survived]
    r = kept[DAY_1:] / kept[DAY_1 - 1:-1] - 1
    absolute = np.abs(m)

    by_month = m.reshape(-1, MONTH)
    wildest = np.argsort(by_month.std(axis=1))[-(len(by_month) // 5):]
    turbulent = r.reshape(-1, MONTH, r.shape[1])[wildest].reshape(-1, r.shape[1])

    # From day 2 on, every day a share began alive counts, and a failure is a return of -100%.
    before, after = price[DAY_1:-1], price[DAY_1 + 1:]
    at_risk = before > 0
    whole = price[-1] / price[DAY_1] - 1
    return dict(
        next_day=autocorrelation(m, 1),
        abs_1=autocorrelation(absolute, 1),
        abs_20=autocorrelation(absolute, 20),
        tails=[tail_index(x) for x in r.T],
        kurtosis_market=(excess_kurtosis(m), excess_kurtosis(monthly(m))),
        kurtosis_shares=(excess_kurtosis(r).mean(), excess_kurtosis(monthly(r)).mean()),
        leverage=np.corrcoef(m[:-1], m[1:] ** 2)[0, 1],
        market_volatility=m.std(ddof=1) * YEAR ** 0.5,
        together=pair_correlation(r),
        together_turbulent=pair_correlation(turbulent),
        whole_period=whole,
        beat_market=whole > index[-1] / index[DAY_1] - 1,
        daily_return=(after[at_risk] / before[at_risk] - 1).mean(),
        failures=int((~survived).sum()),
        days_at_risk=int(at_risk.sum()),
    )


def judge(histories, settings):
    """One row per registered check: name, limit, what was found, passed."""
    def column(name):
        return np.array([h[name] for h in histories])

    def pooled(name):
        return np.concatenate([h[name] for h in histories])

    next_day, abs_1, abs_20, leverage, volatility, together, turbulent = (
        float(column(name).mean()) for name in
        ("next_day", "abs_1", "abs_20", "leverage", "market_volatility", "together", "together_turbulent"))
    tail = float(np.median(pooled("tails")))
    market_daily, market_monthly = column("kurtosis_market").mean(axis=0)
    share_daily, share_monthly = column("kurtosis_shares").mean(axis=0)
    whole, beat = pooled("whole_period"), float(pooled("beat_market").mean())

    daily = column("daily_return")
    found_return = (1 + daily.mean()) ** YEAR * (1 + settings.dividend) - 1
    return_error = daily.std(ddof=1) / len(daily) ** 0.5 * YEAR * (1 + found_return)
    exposure = column("days_at_risk").sum()
    found_failure = 1 - (1 - column("failures").sum() / exposure) ** YEAR
    set_chance = 1 - (1 - settings.failure) ** (1 / YEAR)
    failure_error = (set_chance / exposure) ** 0.5 * YEAR
    off_return = (found_return - settings.market_return) / return_error
    off_failure = (found_failure - settings.failure) / failure_error

    rows = [
        ("Daily market returns don't predict the next day", "average autocorrelation between −0.05 and 0.05",
         f"{next_day:.3f}", -0.05 < next_day < 0.05),
        ("Big days cluster", "autocorrelation of absolute market returns above 0.05 at 1 day; lower but positive at 20",
         f"{abs_1:.3f} at 1 day, {abs_20:.3f} at 20", abs_1 > 0.05 and 0 < abs_20 < abs_1),
        ("Extreme days", "median tail index of single-share daily returns between 2 and 5", f"{tail:.2f}", 2 < tail < 5),
        ("Longer periods look calmer", "monthly excess kurtosis below daily, for the market and for single shares",
         f"market {market_monthly:.2f} against {market_daily:.2f}; shares {share_monthly:.2f} against {share_daily:.2f}",
         market_monthly < market_daily and share_monthly < share_daily),
        ("Falls raise volatility", "market return and next-day squared return negatively correlated",
         f"{leverage:.3f}", leverage < 0),
        ("Market volatility", "average between 18% and 26%", f"{volatility:.1%}", 0.18 < volatility < 0.26),
        ("Moving together", "average pairwise correlation between 0.20 and 0.35", f"{together:.3f}",
         0.20 < together < 0.35),
        ("Moving together more in turbulence", "correlation in the most volatile fifth of months above the overall average",
         f"{turbulent:.3f} against {together:.3f}", turbulent > together),
        ("A few big winners", "median 10-year share return below the average; fewer than half of shares beat the market",
         f"median {np.median(whole):.0%}, average {whole.mean():.0%}; {beat:.1%} beat the market",
         np.median(whole) < whole.mean() and beat < 0.5),
        ("Settings recovered", "average return and failure rate within 3 standard errors of their settings",
         f"return {found_return:.2%} against {settings.market_return:.2%} ({off_return:+.1f} standard errors); "
         f"failures {found_failure:.2%} against {settings.failure:.2%} a year ({off_failure:+.1f})",
         abs(off_return) < 3 and abs(off_failure) < 3),
    ]
    return [(name, limit, found, bool(passed)) for name, limit, found, passed in rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug", action="store_true")
    if parser.parse_args().debug:
        judge([measure(simulate(seed, Settings())) for seed in (3_000_001, 3_000_002)], Settings())
        print("ran")
        return
    sys.stdout.reconfigure(encoding="utf-8")
    seeds = unlock("realism")
    rows = judge([measure(simulate(seed, Settings())) for seed in seeds], Settings())
    text = "\n".join([
        "# Realism checks", "",
        f"{HISTORIES} histories of the main settings, seeds {seeds[0]:,} to {seeds[-1]:,}, made by `scripts/realism.py`. "
        "The limits were registered before any price was simulated.", "",
        "| Check | Pass if | Found | Result |", "|---|---|---|---|",
        *(f"| {name} | {limit} | {found} | {'pass' if ok else '**FAIL**'} |" for name, limit, found, ok in rows), "",
        f"**{sum(row[3] for row in rows)} of {len(rows)} passed.**", "",
    ])
    out = Path(__file__).parent.parent / "results"
    out.mkdir(exist_ok=True)
    (out / "realism.md").write_bytes(text.encode())
    keys = ("check", "limit", "found", "passed")
    (out / "realism.json").write_bytes(
        (json.dumps([dict(zip(keys, row)) for row in rows], indent=1, ensure_ascii=False) + "\n").encode())
    print(text)


if __name__ == "__main__":
    main()
