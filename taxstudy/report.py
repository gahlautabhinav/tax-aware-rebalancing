"""Turns the figures of all histories into the published tables. Only for made-up figures until N is committed."""
import json

import numpy as np

from taxstudy.measure import beside, gap, payments, rates, verdict

LAKH = 10_000_000
STEPS = ("0 never", "1 yearly", "2 bands", "3 new money first", "4 wait", "5 harvest losses", "6 use the yearly limit",
         "7 full engine")


def results(plan, data):
    """A dict per entry and caution level."""
    out = []
    for k, entry in enumerate(plan.entries):
        case, paid = entry.case, payments(entry.case.amount, entry.case.monthly, entry.settings.years)
        steps = data[:, k]
        whole, rate, drawn = rates(steps[:, :7, 0].repeat(len(plan.cautions), axis=1), np.tile(plan.cautions, 7), paid)
        engine = rates(steps[:, 7:, 0], plan.cautions, paid)
        for c, caution in enumerate(plan.cautions):
            pick = np.arange(7) * len(plan.cautions) + c
            sure = [*whole[pick], engine[0][c]]
            yearly = [(rate[p], drawn[:, p]) for p in pick] + [(engine[1][c], engine[2][:, c])]
            rows = []
            for step, column in enumerate([*range(7), 7 + c]):
                row = {"step": STEPS[step], "guaranteed amount": sure[step], "% a year": yearly[step][0],
                       **beside(steps[:, column])}
                if step:
                    row["gap"], row["low"], row["high"] = gap(yearly[step - 1], yearly[step])
                    row["band"] = verdict(row["low"], row["high"])
                rows.append({key: x if isinstance(x, str) else float(x) for key, x in row.items()})
            out.append({"case": entry.name, "new money": bool(case.monthly), "caution": caution, "steps": rows})
    return out


def _table(entry):
    lines = ["| Step | Guaranteed, % a year | Gap to the step before (95% interval) | Band | Guaranteed | Average | Median "
             "| Worst 5% | Before the final sale | Volatility | Largest weight | Tax | Charges | Trades |",
             "|---" * 14 + "|"]
    for r in entry["steps"]:
        money = [f"{r[k] / LAKH:.2f}" for k in ("guaranteed amount", "average final wealth", "median final wealth",
                                                "worst 5%", "before the final sale")]
        change = f"{r['gap']:+.4f} ({r['low']:+.4f} to {r['high']:+.4f})" if "gap" in r else ""
        lines.append(" | ".join(["| " + r["step"], f"{r['% a year']:.4f}", change, r.get("band", ""), *money,
                                 f"{r['yearly volatility']:.1%}", f"{r['largest weight']:.1%}", f"{r['tax'] / LAKH:.2f}",
                                 f"{r['charges'] / LAKH:.2f}", f"{r['trades']:.0f} |"]))
    return lines


def write(name, plan, data, folder):
    found = results(plan, data)
    lines = [f"# {'Main run' if name == 'main' else 'Side checks'}", "",
             f"{len(data):,} simulated histories, made by `scripts/study.py {name}`. Amounts in Rs lakh. Not tax or "
             "investment advice. Bands are judged on 6 decimals, not on the 4 shown.", ""]
    if name == "main":
        entry = next(e for e in found if e["case"] == "Rs 10 lakh" and e["new money"] and e["caution"] == 3)
        r = entry["steps"][7]
        lines += [f"**Main comparison, step 7 against step 6: {verdict(r['low'], r['high'])}.** Gap {r['gap']:+.4f}% a "
                  f"year, 95% interval {r['low']:+.4f} to {r['high']:+.4f}.", "",
                  "Every other band is a description, not a verdict.", ""]
    else:
        lines += ["None of these can replace the main result. Bands are descriptions, not verdicts.", ""]
    for e in found:
        money = "with new money" if e["new money"] else "no new money"
        lines += [f"## {e['case']}, {money}, caution level {e['caution']}", "", *_table(e), ""]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.md").write_bytes("\n".join(lines).encode())
    (folder / f"{name}.json").write_bytes((json.dumps(found, indent=1) + "\n").encode())
