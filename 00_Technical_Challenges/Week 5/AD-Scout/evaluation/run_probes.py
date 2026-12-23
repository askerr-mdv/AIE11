"""Measure retrieval on the 13 retrieval probes: A3 Evidence Recall@5, Precision@5 and MRR@5.

Run from the Week 5 folder after build_index:
    uv run python -m evaluation.run_probes
    uv run python -m evaluation.run_probes --out evaluation/results/retrieval.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_app.search import DirectiveIndex
from evaluation.check_evidence import ANSWER_KEY

TOP_K = 5
TARGET = 0.95


def recall(required: list[str], ad_id: str, hits: list[dict]) -> tuple[float, list[str]]:
    """Return the share of required evidence found, and what was missed."""
    found = {evidence_id for hit in hits if hit["ad_id"] == ad_id for evidence_id in hit["evidence_ids"]}
    missed = [evidence_id for evidence_id in required if evidence_id not in found]
    return 1 - len(missed) / len(required), missed


def useful(hit: dict, required: list[str], ad_id: str) -> bool:
    """A passage is useful if it holds at least one required evidence unit for the probe's directive."""
    return hit["ad_id"] == ad_id and bool(set(hit["evidence_ids"]) & set(required))


def score_probe(probe: dict, hits: list[dict]) -> dict:
    ad_id, required = probe["ad_id"], probe["required_evidence"]
    score, missed = recall(required, ad_id, hits)
    marks = [useful(hit, required, ad_id) for hit in hits]
    first = next((rank for rank, ok in enumerate(marks, 1) if ok), None)
    return {
        "recall": score,
        "precision": sum(marks) / len(hits) if hits else 0.0,  # share of the top five that is useful
        "reciprocal_rank": 1 / first if first else 0.0,
        "missed": missed,
    }


def score_probes(index: DirectiveIndex, within_directive: bool) -> list[dict]:
    """Score every probe. Each probe has equal weight."""
    rows = []
    for line in ANSWER_KEY.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        for probe in case["retrieval_probes"] or []:
            hits = index.search(probe["query"], probe["ad_id"] if within_directive else None, TOP_K)
            row = {"case_id": case["case_id"], **score_probe(probe, hits)}
            rows.append(row)
            missed = row["missed"]
            print(f"  {case['case_id']}  {row['recall']:4.0%}  {'missed ' + ', '.join(missed) if missed else 'all found'}")
    return rows


def mean(rows: list[dict], key: str) -> float:
    return sum(row[key] for row in rows) / len(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", help="save the scores as JSON")
    args = parser.parse_args()
    index = DirectiveIndex.load()
    print("Searching within the directive the workflow selected (A3):")
    selected = score_probes(index, within_directive=True)
    print("Searching all three directives (diagnostic only):")
    everything = score_probes(index, within_directive=False)
    summary = {
        "evidence_recall_at_5": round(mean(selected, "recall"), 3),
        "precision_at_5": round(mean(selected, "precision"), 3),
        "mrr_at_5": round(mean(selected, "reciprocal_rank"), 3),
        "evidence_recall_at_5_without_filter": round(mean(everything, "recall"), 3),
    }
    a3 = summary["evidence_recall_at_5"]
    print(f"\nA3 Evidence Recall@5: {a3:.1%} (target {TARGET:.0%}) {'PASS' if a3 >= TARGET else 'BELOW TARGET'}")
    print(f"Precision@5: {summary['precision_at_5']:.1%} · MRR@5: {summary['mrr_at_5']:.2f} (target 0.85)")
    print(f"Without a directive filter: {summary['evidence_recall_at_5_without_filter']:.1%}")
    if args.out:
        Path(args.out).write_text(json.dumps({**summary, "probes": selected}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
