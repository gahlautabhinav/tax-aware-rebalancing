"""The charts: positions read back from the committed SVG files, by their own axis labels, equal results/."""
import json
import re
import xml.etree.ElementTree as ET

import pytest

from scripts.readme_numbers import PREDICTED, ROOT, SHORT

SVG = "{http://www.w3.org/2000/svg}"


def read(name):
    """(function from a pixel to % a year, function giving a class's elements in drawing order, [(x, y, words)])"""
    root = ET.parse(ROOT / f"docs/img/{name}.svg").getroot()
    ticks = {t.text: float(t.get("x")) for t in root.iter(f"{SVG}text") if re.fullmatch(r"0|[+-]0\.\d", t.text)}
    zero, unit = ticks["0"], (ticks["+0.5"] - ticks["0"]) / 0.5
    assert all(at == pytest.approx(zero + float(label) * unit, abs=0.02) for label, at in ticks.items())
    words = [(float(t.get("x")), float(t.get("y")), t.text) for t in root.iter(f"{SVG}text")]
    return ((lambda pixel: (float(pixel) - zero) / unit), (lambda kind: [e for e in root.iter() if e.get("class") == kind]),
            words)


def test_plotted_values_equal_the_results():
    def close(values):
        return pytest.approx(values, abs=0.0001)  # % a year; a pixel is about 0.003

    main, side = (json.loads((ROOT / f"results/{name}.json").read_text(encoding="utf-8")) for name in ("main", "side"))
    steps = next(e["steps"] for e in main if (e["case"], e["new money"], e["caution"]) == ("Rs 10 lakh", True, 3))[1:]
    checks = [e["steps"][7] for e in side if e["new money"]]
    names = [f"{k} {SHORT[k]}" for k in range(1, 8)]
    cases = [e["case"] for e in side if e["new money"]]
    assert (len(steps), len(checks)) == (7, 20)

    for name, rows, labels in (("steps", steps, names), ("side", checks, cases), ("predictions", steps, names)):
        value, find, words = read(name)
        heights = [float(e.get("cy")) for e in find("measured")]
        assert [" ".join(t for left, y, t in words if left == 12 and abs(y - at) < 18) for at in heights] == labels
        for kind in ("predicted", "interval"):
            assert [float(e.get("cy") or e.get("y1")) for e in find(kind)] in (heights, [])
        missed = [labels[heights.index(y - 5)] for _, y, t in words if t == "miss"]
        assert missed == (["2 bands", "6 use the yearly limit"] if name == "predictions" else [])
        noted = [max((at, label) for at, label in zip(heights, labels) if at < y)[1] for _, y, t in words if t == "One history"]
        assert noted == (["20 years"] if name == "side" else [])
        assert [value(e.get("cx")) for e in find("measured")] == close([row["gap"] for row in rows])
        assert find("tie") and find("win") and find("zero")
        for zone in find("tie"):
            left = float(zone.get("x"))
            assert [value(left), value(left + float(zone.get("width")))] == close([-0.10, 0.10])
        assert [value(e.get("x1")) for e in find("win")] == close([0.25] * len(find("win")))
        assert [value(e.get("x1")) for e in find("zero")] == close([0] * len(find("zero")))
        if name == "predictions":
            assert [value(e.get("cx")) for e in find("predicted")] == close([number for number, _ in PREDICTED])
        else:
            assert [value(e.get("x1")) for e in find("interval")] == close([row["low"] for row in rows])
            assert [value(e.get("x2")) for e in find("interval")] == close([row["high"] for row in rows])
