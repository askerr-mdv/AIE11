"""Compare an engineer's labels with the judge's verdicts on the validation sheet.

    uv run python -m evaluation.judge_agreement evaluation/results/<run>
    uv run python -m evaluation.judge_agreement evaluation/results/<run> judge_labels_second_pass.csv

The first pass is blind and is the official result. A second pass is made after seeing the judge's answers.
"""

import csv
import json
import sys
from pathlib import Path


def agreement(labels: dict[str, bool], key: dict) -> dict:
    """Raw agreement, Cohen's kappa and the items where the judge and engineer disagree."""
    items = [i for i in key if i in labels]
    both = [(labels[i], key[i]["judge_says_supported"]) for i in items]
    n = len(both)
    observed = sum(a == b for a, b in both) / n
    human_yes, judge_yes = sum(a for a, _ in both) / n, sum(b for _, b in both) / n
    expected = human_yes * judge_yes + (1 - human_yes) * (1 - judge_yes)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else 1.0
    return {
        "items": n,
        "agree": sum(a == b for a, b in both),
        "agreement": round(observed, 3),
        "cohens_kappa": round(kappa, 3),
        "judge_stricter": [i for i in items if labels[i] and not key[i]["judge_says_supported"]],
        "judge_more_lenient": [i for i in items if not labels[i] and key[i]["judge_says_supported"]],
    }


def main() -> None:
    folder = Path(sys.argv[1])
    labels_file = sys.argv[2] if len(sys.argv) > 2 else "judge_labels.csv"
    key = json.loads((folder / "judge_label_key.json").read_text(encoding="utf-8"))
    with (folder / labels_file).open(encoding="utf-8") as sheet:
        rows = [r for r in csv.DictReader(sheet) if r["your_label"].strip()]
    labels = {r["item"]: r["your_label"].strip().lower() for r in rows}
    bad = [i for i in key if labels.get(i) not in ("yes", "no", "unclear")]
    if bad:
        raise SystemExit(f"Label every item yes, no or unclear. Still to fix: {bad}")
    unclear = [i for i in key if labels[i] == "unclear"]
    if len(unclear) == len(key):
        raise SystemExit("Every item is unclear, so there is nothing to compare.")
    # Unclear items are a problem with the sheet, not a disagreement, so they stay out of the math.
    result = {**agreement({i: labels[i] == "yes" for i in key if i not in unclear}, key), "unclear": unclear}
    (folder / labels_file.replace("judge_labels", "judge_agreement").replace(".csv", ".json")).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
