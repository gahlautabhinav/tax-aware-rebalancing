"""Draws the README's three charts into docs/img/, from the files in results/ and the predictions
registered in PREREGISTRATION.md. The same input gives the same bytes.

Run as the module `scripts.charts` from the repository root. All charts share one axis, so they can be compared.
"""
import json
import textwrap
from html import escape

from scripts.readme_numbers import PREDICTED, ROOT, SHORT, SIZES, signed
from taxstudy.measure import band

WIDTH, LEFT, RIGHT, LOW, HIGH = 480, 198, 458, -0.2, 0.5  # pixels, then % a year
INK, QUIET, GRID, ZONE, VERDICT, MISS = "#191919", "#595959", "#e7e7e7", "#dfe5ec", "#257de0", "#c2500a"
LARGER = ("Surcharge off, Rs 50 lakh", "Surcharge off, Rs 1 crore")


def x(value):
    assert LOW <= value <= HIGH, f"{value} would fall off the axis"
    return round(LEFT + (value - LOW) / (HIGH - LOW) * (RIGHT - LEFT), 2)


def text(left, y, words, size=15, colour=INK, anchor="start", bold=False):
    weight = ' font-weight="bold"' if bold else ""
    return f'<text x="{left}" y="{y}" font-size="{size}" fill="{colour}" text-anchor="{anchor}"{weight}>{escape(words)}</text>'


def line(x1, y1, x2, y2, colour, width=1, more=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" stroke-width="{width}"{more}/>'


def interval_mark(row, y, colour):
    low, gap, high = (x(row[name]) for name in ("low", "gap", "high"))
    ends = [line(end, y - 8, end, y + 8, colour, 2) for end in (low, high)]
    return [line(low, y, high, y, colour, 2.5, ' class="interval"'), *ends,
            f'<circle class="measured" cx="{gap}" cy="{y}" r="4" fill="{colour}"/>']


def predicted_mark(predicted, gap, right, y):
    colour = QUIET if right else MISS
    out = [line(x(predicted), y, x(gap), y, colour, 2.5),
           f'<circle class="predicted" cx="{x(predicted)}" cy="{y}" r="8" fill="#ffffff" stroke="{colour}" stroke-width="2"/>',
           f'<circle class="measured" cx="{x(gap)}" cy="{y}" r="4.5" fill="{colour}"/>']
    return out if right else [*out, text(max(x(predicted), x(gap)) + 14, y + 5, "miss", bold=True)]


def chart(title, about, groups, axis, key=()):
    """A whole SVG. `groups` is [(heading, [(label, function of y giving the marks, note)])]."""
    out, y = [text(12, 28, title, 18, bold=True)], 28
    for words in textwrap.wrap(about, 60):
        y += 21
        out.append(text(12, y, words, colour=QUIET))
    if key:
        y += 30
        out += [part for left, mark, words in key for part in (mark.format(x=left, y=y - 5), text(left + 14, y, words))]
    for number, (heading, rows) in enumerate(groups):
        if heading:
            y += 34
            out.append(text(12, y, heading, 16, bold=True))
        if number == 0:
            y += 26
            out += [text(x(0), y, "tie zone", 14, QUIET, "middle"), text(x(0.25), y, "win from +0.25", 14, QUIET, "middle")]
        y += 8
        heights = [86 if note else 38 for *_, note in rows]
        bottom = y + sum(heights)
        out.append(f'<rect class="tie" x="{x(-0.1)}" y="{y}" width="{round(x(0.1) - x(-0.1), 2)}" height="{bottom - y}" fill="{ZONE}"/>')
        out += [line(x(t / 10), y, x(t / 10), bottom, GRID) for t in range(-2, 6) if t]
        out += [line(x(0), y, x(0), bottom, INK, 1.5, ' class="zero"'),
                line(x(0.25), y, x(0.25), bottom, QUIET, 1.5, ' class="win" stroke-dasharray="6 4"')]
        for (label, marks, note), height in zip(rows, heights):
            middle, words = y + 19, textwrap.wrap(label, 24)
            if len(words) > 1 and ", " in label:
                words = label.replace(", ", ",\n").split("\n")
            out += [text(12, middle + 5 - 9 * (len(words) - 1) + 18 * k, part) for k, part in enumerate(words)]
            out += marks(middle)
            if note:
                out += [text(x(0.25) + 8, middle + 24 + 17 * k, part, 14) for k, part in enumerate(textwrap.wrap(note, 14))]
            y += height
    out += [text(x(t / 10), y + 20, signed(t / 10, 1) if t else "0", 14, QUIET, "middle") for t in range(-2, 6)]
    out.append(text(RIGHT, y + 44, axis, anchor="end"))
    height = y + 58
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" '
            f'font-family="Segoe UI, Helvetica, Arial, sans-serif" role="img">')
    return "\n".join([head, f"<title>{escape(title)}</title>",
                      f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>', *out, "</svg>", ""])


def charts():
    """{file name: SVG}"""
    main, side = (json.loads((ROOT / f"results/{name}.json").read_text(encoding="utf-8")) for name in ("main", "side"))
    steps = next(e["steps"] for e in main if (e["case"], e["new money"], e["caution"]) == (SIZES[0], True, 3))
    checks = [(e["case"], e["steps"][7]) for e in side if e["new money"] and e["caution"] == 3]

    def ranges(rows, colour):
        return [(label, lambda y, row=row: interval_mark(row, y, colour),
                 "One history makes most of this gap" if label == "20 years" else "") for label, row in rows]

    named = [(f"{k} {SHORT[k]}", steps[k]) for k in range(1, 8)]
    assert steps[7]["band"] == "tie"  # the title says so
    judged = [(label, number, row["gap"], band(row["gap"]) == name) for (label, row), (number, name) in zip(named, PREDICTED)]
    usual = [(case, row) for case, row in checks if case not in LARGER]
    ring = '<circle cx="{x}" cy="{y}" r="8" fill="#ffffff" stroke="' + QUIET + '" stroke-width="2"/>'
    dot = '<circle cx="{x}" cy="{y}" r="4.5" fill="%s"/>'
    return {
        "steps.svg": chart(
            "The full engine ties with the simple habits",
            "Gap of each step to the step before it, with 95% intervals. Rs 10 lakh, with new money, caution level 3.",
            [("Descriptions, not verdicts", ranges(named[:6], QUIET)), ("The only verdict: a tie", ranges(named[6:], VERDICT))],
            "Gap to the step before, % a year"),
        "predictions.svg": chart(
            f"Predicted and measured: {sum(row[3] for row in judged)} of these {len(judged)} right",
            "Gap of each step to the step before it. Rs 10 lakh, with new money, caution level 3. A miss is a gap in "
            "another band than predicted.",
            [("", [(label, lambda y, row=row: predicted_mark(*row, y), "") for label, *row in judged])],
            "Gap to the step before, % a year",
            [(24, ring, "predicted"), (134, dot % QUIET, "measured"), (240, dot % MISS, "measured, a miss")]),
        "side.svg": chart(
            f"Side checks: {sum(row['band'] == 'tie' for _, row in usual)} of {len(usual)} are ties at Rs 10 lakh",
            "Full engine over the simple habits (step 7 over step 6), with 95% intervals. With new money, caution level 3. "
            "Descriptions, not verdicts.",
            [("Rs 10 lakh, one setting changed", ranges(usual, QUIET)),
             ("Larger sizes, surcharge off", ranges([row for row in checks if row[0] in LARGER], QUIET))],
            "Gap of step 7 to step 6, % a year"),
    }


def main():
    folder = ROOT / "docs/img"
    folder.mkdir(parents=True, exist_ok=True)
    for name, svg in charts().items():
        (folder / name).write_bytes(svg.encode())


if __name__ == "__main__":
    main()
