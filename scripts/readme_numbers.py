"""Writes every result in README.md from the files in results/, or checks that none has drifted.

Run as the module `scripts.readme_numbers` from the repository root:
    no option   fill in the text between `<!-- m:name -->` and `<!-- /m -->`
    --check     change nothing; exit with an error if README.md is not what would be written
"""
import argparse
import json
import re
import sys
from pathlib import Path

from taxstudy.measure import band

ROOT = Path(__file__).parent.parent
MARK = re.compile(r"(<!-- m:(\w+) -->)(.*?)(<!-- /m -->)", re.S)
SIZES, LAKH = ("Rs 10 lakh", "Rs 50 lakh", "Rs 1 crore"), 10_000_000
SHORT = ("never sell", "yearly", "bands", "new money first", "wait", "harvest losses", "use the yearly limit", "full engine")
# Section 10 of PREREGISTRATION.md, step 1 over 0 up to step 7 over 6: the predicted gap and band.
PREDICTED = ((0.20, "small gain"), (0.00, "tie"), (0.05, "tie"), (0.05, "tie"), (0.00, "tie"), (0.35, "win"), (0.03, "tie"))
PREDICTED_SIZES = (0.10, 0.05)  # step 6 over 5 at Rs 50 lakh and Rs 1 crore


def signed(x, digits=3):
    return f"{x:+.{digits}f}"


def interval(low, high):
    return f"{signed(low)} to {signed(high)}"


def table(head, rows):
    lines = [head, ["---"] * len(head), *rows]
    return "\n" + "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines) + "\n"


def predictions(steps):
    """[(comparison, predicted, measured, right)] for the 14 predictions, judged as item 17 of 2026-12-27 says."""
    def gap(k, case="Rs 10 lakh", money=True):
        return steps(case, money)[k]["gap"]

    rows = [(f"Step {k} over step {k - 1}: {SHORT[k]}", f"{signed(number, 2)}, {name}",
             f"{signed(gap(k))}, {band(gap(k))}", band(gap(k)) == name) for k, (number, name) in enumerate(PREDICTED, 1)]
    for case, number in zip(SIZES[1:], PREDICTED_SIZES):  # no band was registered, only a gain of about this size
        rows.append((f"Step 6 over step 5 at {case}", f"about {signed(number, 2)}", signed(gap(6, case)), gap(6, case) > 0))
    for case in SIZES[1:]:
        rows.append((f"Step 7 over step 6 at {case}", "tie", f"{signed(gap(7, case))}, {band(gap(7, case))}",
                     band(gap(7, case)) == "tie"))
    rows.append(("Step 3 over step 2, no new money", "almost nothing", f"{signed(gap(3, money=False))}, but see "
                 "[below](#without-new-money-the-tables-cant-be-read)", band(gap(3, money=False)) == "tie"))

    def leads(case):
        rates = [s["% a year"] for s in steps(case, True)]
        return [rate - rates[0] for rate in rates[1:]]

    usual = leads("Rs 10 lakh")
    for case, text, sign in (("Winners keep rising, 1.0% a month", "gains on", -1), ("Past losers catch up, 0.5% a month", "loses to", 1)):
        moved = [sign * (new - old) > 0 for new, old in zip(leads(case), usual)]
        rows.append((case, f"step 0 {text} every other step", f"it {text} {sum(moved)} of {len(moved)}", all(moved)))
    return rows


def values():
    main, side, later, realism, pilot = (json.loads((ROOT / f"results/{name}.json").read_text(encoding="utf-8"))
                                         for name in ("main", "side", "post_hoc", "realism", "pilot"))

    def steps(case, money, caution=3):
        return next(e["steps"] for e in main + side if (e["case"], e["new money"], e["caution"]) == (case, money, caution))

    def looked(case, money):
        return next(e for e in later["main"] + later["side"] if (e["case"], e["new money"]) == (case, money))

    def described(row):
        return f"{signed(row['gap'])} ({interval(row['low'], row['high'])}), {row['band']}"

    top, six, five = steps("Rs 10 lakh", True)[7], steps("Rs 10 lakh", True)[6], steps("Rs 10 lakh", True)[5]
    judged = predictions(steps)
    right = sum(row[3] for row in judged)
    checks = [(e["case"], e["steps"][7]) for e in side if e["new money"]]
    small = [row for case, row in checks if case not in ("Surcharge off, Rs 50 lakh", "Surcharge off, Rs 1 crore")]
    dry = [e for e in later["main"] + later["side"] if not e["new money"]]
    assert len({e["history"] for e in dry}) == 1  # the README names it
    zero = sum(steps(e["case"], False)[6]["guaranteed amount"] == 0 or steps(e["case"], False)[7]["guaranteed amount"] == 0
               for e in dry)
    # Sentences written by hand in the README rest on these.
    assert steps(SIZES[1], True)[7]["band"] == "unclear: tie, small gain" and steps(SIZES[2], True)[7]["band"] == "small gain"
    assert all(steps(case, True)[7]["band"] == "unclear: loss, tie" for case in ("Sell line 1.8 x target", "Sell down to the 7% line"))
    long, bare = looked("20 years", True), looked("Rs 10 lakh", False)
    out = {
        "verdict": top["band"], "gap": signed(top["gap"]), "range": interval(top["low"], top["high"]),
        "histories": f"{pilot['histories']:,}",
        "right": right, "wrong": len(judged) - right, "predictions": len(judged),
        "limit_predicted": signed(PREDICTED[5][0], 2), "limit_found": signed(six["gap"], 2),
        "limit_tax": f"{five['tax'] / LAKH:.2f}", "limit_tax_after": f"{six['tax'] / LAKH:.2f}",
        "weight_six": f"{six['largest weight']:.1%}", "weight_seven": f"{top['largest weight']:.1%}",
        "average_six": f"{six['average final wealth'] / LAKH:.2f}", "average_seven": f"{top['average final wealth'] / LAKH:.2f}",
        "size_50": signed(steps(SIZES[1], True)[7]["gap"], 2), "size_100": signed(steps(SIZES[2], True)[7]["gap"], 2),
        "side_ties": sum(row["band"] == "tie" for row in small), "side_count": len(small),
        "line_low": signed(steps("Sell line 1.2 x target", True)[7]["gap"], 2),
        "line_high": signed(steps("Sell line 1.8 x target", True)[7]["gap"], 2),
        "line_down": signed(steps("Sell down to the 7% line", True)[7]["gap"], 2),
        "long_history": long["history"], "long_share": f"{long['share of money paid in'][0]:.1%}",
        "long_weight": f"{long['share of the average']:.0%}", "long_gap": signed(long["gap"][0], 2),
        "long_without": signed(long["gap without it"][0], 2), "long_without_range": interval(*long["gap without it"][1:]),
        "main_without": "{} and {}".format(*map(signed, later["main gap without any one history"])),
        "dry_history": bare["history"], "dry_count": len(dry), "dry_zero": zero,
        "dry_weight": f"{int(min(e['share of the average'] for e in dry) * 100)}%",
        "dry_share": f"{max(e['highest share in any step'] for e in dry):.1%}",
        "realism": f"{sum(row['passed'] for row in realism)} of {len(realism)}",
        "floor": f"{later['price floor']['met the floor']} of {later['price floor']['shares']:,}",
    }
    def picture(name, words):
        return f"\n![{words}](docs/img/{name}.svg)\n"

    # The alt texts say these in words.
    assert top["band"] == "tie" and all(row["gap"] < 0.25 for row in steps("Rs 10 lakh", True)[1:])
    assert [row[3] for row in judged[:7]] == [True, False, True, True, True, False, True]
    assert [k for k, row in enumerate(steps("Rs 10 lakh", True)[1:], 1) if row["high"] >= 0.25] == [1]
    assert steps("Sell line 1.2 x target", True)[7]["band"].startswith("unclear")
    assert len(checks) == 20 and all(row["band"] == "small gain" for case, row in checks if case.startswith("Surcharge off, "))
    out["steps_chart"] = picture("steps", (
        f"Chart of each step's gap to the step before. The full engine measures {out['gap']}% a year against the simple habits "
        f"(95% interval {out['range']}), inside the tie zone of -0.10 to +0.10. This is the only verdict. No other step's "
        "measured gap reaches the win line at +0.25, though the interval for yearly crosses it."))
    out["predictions_chart"] = picture("predictions", (
        f"Chart of predicted against measured gaps for the seven steps. Five fell in the predicted band. Two missed: bands "
        f"(predicted {signed(PREDICTED[1][0], 2)}, measured {signed(steps('Rs 10 lakh', True)[2]['gap'], 2)}) and using the "
        f"yearly limit (predicted {out['limit_predicted']}, measured {out['limit_found']})."))
    out["side_chart"] = picture("side", (
        f"Chart of the full engine's gap to the simple habits in 20 side checks. At Rs 10 lakh, {out['side_ties']} of "
        f"{out['side_count']} are ties. The 20-year gap of {out['long_gap']} stands out, but one history makes most of it. "
        f"Against habits that sell at 1.2 times the target the gap is {out['line_low']}; against habits that sell less, the engine "
        f"measures behind, at {out['line_high']} and {out['line_down']}. All three are unclear. "
        "The two checks at larger sizes, with the surcharge off, are small gains below the win line."))
    out["steps_table"] = table(
        ["Step", "Guaranteed amount, % a year", "Gap to the step before (95% interval)", "Average final wealth",
         "Worst 5%", "Largest weight", "Tax", "Charges"],
        [[f"{k} {SHORT[k]}", f"{s['% a year']:.3f}", f"{signed(s['gap'])} ({interval(s['low'], s['high'])})" if k else "",
          *(f"{s[name] / LAKH:.2f}" for name in ("average final wealth", "worst 5%")), f"{s['largest weight']:.1%}",
          *(f"{s[name] / LAKH:.2f}" for name in ("tax", "charges"))] for k, s in enumerate(steps("Rs 10 lakh", True))])
    out["predictions_table"] = table(["Comparison", "Predicted", "Measured", "Result"],
                                     [[*row[:3], "right" if row[3] else "**wrong**"] for row in judged])
    out["sizes_table"] = table(["Starting amount", *(f"Caution level {c}" for c in (2, 3, 5))],
                               [[case, *(described(steps(case, True, c)[7]) for c in (2, 3, 5))] for case in SIZES])
    out["side_table"] = table(["One setting changed", "Step 7 over step 6, % a year (95% interval)", "Band"],
                              [[case, f"{signed(row['gap'])} ({interval(row['low'], row['high'])})", row["band"]]
                               for case, row in checks])
    out["dry_table"] = table(
        ["No new money", "Registered gap (95% interval)", f"Without history {bare['history']}", "Without the lowest three"],
        [[e["case"], *(f"{signed(gap[0], 2)} ({signed(gap[1], 2)} to {signed(gap[2], 2)})" for gap in
                       (e["gap"], e["gap without it"], e["gap without the lowest three"]))] for e in later["main"] if not e["new money"]])
    return {name: str(text) for name, text in out.items()}


def fill(text, found):
    """The README with every marked place filled in. A name missing on either side is an error."""
    used = {match[2] for match in MARK.finditer(text)}
    if used != set(found) or text.count("<!-- m:") != len(MARK.findall(text)):
        raise SystemExit(f"README.md and scripts/readme_numbers.py disagree on: {sorted(used ^ set(found)) or 'a broken marker'}")
    return MARK.sub(lambda match: match[1] + found[match[2]] + match[4], text)


def main(words=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    check, path = parser.parse_args(words).check, ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    new = fill(text, values())
    if check and new != text:
        sys.exit("README.md has drifted from results/. Run: python -m scripts.readme_numbers")
    if not check:
        path.write_bytes(new.encode())
    print("README.md matches results/")


if __name__ == "__main__":
    main()
