"""The README's numbers: a changed one is noticed, and no marked place is left out."""
import json

import pytest

from scripts import readme_numbers as numbers


def test_the_readme_matches_the_results():
    numbers.main(["--check"])


def test_a_changed_number_is_noticed(tmp_path, monkeypatch):
    text = (numbers.ROOT / "README.md").read_text(encoding="utf-8")
    found = numbers.values()
    (tmp_path / "results").mkdir()
    for file in (numbers.ROOT / "results").glob("*.json"):
        (tmp_path / "results" / file.name).write_bytes(file.read_bytes())
    monkeypatch.setattr(numbers, "ROOT", tmp_path)
    marked = f"<!-- m:gap -->{found['gap']}<!-- /m -->"
    assert text.count(marked) == 1

    (tmp_path / "README.md").write_text(text.replace(marked, "<!-- m:gap -->+0.500<!-- /m -->"), encoding="utf-8")
    with pytest.raises(SystemExit, match="drifted"):
        numbers.main(["--check"])
    numbers.main([])
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == text

    results = tmp_path / "results/main.json"
    changed = json.loads(results.read_text(encoding="utf-8"))
    entry = next(e for e in changed if (e["case"], e["new money"], e["caution"]) == ("Rs 10 lakh", True, 3))
    entry["steps"][7]["gap"] += 0.01
    results.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(SystemExit, match="drifted"):
        numbers.main(["--check"])


@pytest.mark.parametrize("text", ["<!-- m:a -->1<!-- /m -->", "<!-- m:a -->1<!-- /m --> <!-- m:c -->3<!-- /m -->",
                                  "<!-- m:a -->1<!-- /m --> <!-- m:b -->2"])
def test_missing_unknown_and_broken_places_are_errors(text):
    with pytest.raises(SystemExit, match="disagree"):
        numbers.fill(text, {"a": "1", "b": "2"})


def test_the_registered_predictions():
    """Numbers and bands typed into the script are those of section 10."""
    text = (numbers.ROOT / "PREREGISTRATION.md").read_text(encoding="utf-8")
    rows = [line.split(" | ") for line in text.splitlines()
            if line.lstrip("|* ")[:6] in {f"{k} over" for k in range(1, 8)}]
    registered = [(float(row[1].strip("* ")), row[2].strip("* ")) for row in rows]
    assert registered == [(number, name) for number, name in numbers.PREDICTED]
    assert "about {:+.2f} at Rs 50 lakh and {:+.2f} at Rs 1 crore".format(*numbers.PREDICTED_SIZES) in text
