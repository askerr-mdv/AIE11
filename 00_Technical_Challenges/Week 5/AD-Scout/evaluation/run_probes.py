"""Measure A3, Evidence Recall@5, on the 13 retrieval probes.

Run from the Week 5 folder after build_index:
    uv run python -m evaluation.run_probes
"""

from __future__ import annotations

import json

from agent_app.search import DirectiveIndex
from evaluation.check_evidence import ANSWER_KEY

TOP_K = 5
TARGET = 0.95


def recall(required: list[str], ad_id: str, hits: list[dict]) -> tuple[float, list[str]]:
    """Return the share of required evidence found, and what was missed."""
    found = {evidence_id for hit in hits if hit["ad_id"] == ad_id for evidence_id in hit["evidence_ids"]}
    missed = [evidence_id for evidence_id in required if evidence_id not in found]
    return 1 - len(missed) / len(required), missed


def score_probes(index: DirectiveIndex, within_directive: bool) -> float:
    """Score every probe and return the average. Each probe has equal weight."""
    scores = []
    for line in ANSWER_KEY.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        for probe in case["retrieval_probes"] or []:
            ad_id = probe["ad_id"]
            hits = index.search(probe["query"], ad_id if within_directive else None, TOP_K)
            score, missed = recall(probe["required_evidence"], ad_id, hits)
            scores.append(score)
            print(f"  {case['case_id']}  {score:4.0%}  {'missed ' + ', '.join(missed) if missed else 'all found'}")
    return sum(scores) / len(scores)


def main() -> None:
    index = DirectiveIndex.load()
    print("Searching within the directive the workflow selected (A3):")
    selected = score_probes(index, within_directive=True)
    print("Searching all three directives (diagnostic only):")
    everything = score_probes(index, within_directive=False)
    print(f"\nA3 Evidence Recall@5: {selected:.1%} (target {TARGET:.0%}) {'PASS' if selected >= TARGET else 'BELOW TARGET'}")
    print(f"Without a directive filter: {everything:.1%}")


if __name__ == "__main__":
    main()
