"""Compare search methods on two tests, without running the agent (Task 6.1).

1. The 13 retrieval probes (A3), the same test as the Task 5 baseline.
2. The searches the agent really made in a saved run: with each method, how much of the evidence each
   finding needs would those searches have returned? No probe was used to pick these queries.

    uv run python -m evaluation.compare_search evaluation/results/<run> --out evaluation/results/search_comparison.json
"""

import argparse
import json
from pathlib import Path

from langchain_openai import OpenAIEmbeddings

from agent_app.config import EMBEDDING_MODEL
from agent_app.records import current_directives
from agent_app.search import DirectiveIndex
from agent_app.tools import ASSESSMENT_DATE
from evaluation.check_evidence import ANSWER_KEY, CURRENT_SET
from evaluation.run_probes import TOP_K, mean, recall, score_probe

METHODS = {
    "meaning only (baseline)": {"by_words": False, "rows_per_table": None},
    "meaning + row limit 1": {"by_words": False, "rows_per_table": 1},
    "meaning + row limit 2": {"by_words": False, "rows_per_table": 2},
    "hybrid": {"rows_per_table": None},
    "hybrid + row limit 1": {"rows_per_table": 1},
    "hybrid + row limit 2": {"rows_per_table": 2},
    "hybrid + row limit 3": {"rows_per_table": 3},
}


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def replay(index: DirectiveIndex, results: list[dict], cases: dict, options: dict) -> list[dict]:
    """Repeat each request's searches and check the evidence its findings need."""
    rows, every_ad = [], [d["ad_id"] for d in current_directives(ASSESSMENT_DATE)]
    for result in results:
        searches = [t["arguments"] for t in result["tool_calls"] if t["name"] == "search_directives"]
        hits = [h for s in searches for ad in ([s["ad_id"]] if s.get("ad_id") else every_ad) for h in index.search(s["query"], ad, TOP_K, **options)]
        for finding in cases[result["case_id"]]["expected_findings"]:
            share, missed = recall(finding["required_evidence"], finding["ad_id"], hits)
            rows.append({"case_id": result["case_id"], "ad_id": finding["ad_id"], "recall": share, "missed": missed})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--out")
    args = parser.parse_args()
    index = DirectiveIndex.load()
    probes = [p for case in read_lines(ANSWER_KEY) for p in case["retrieval_probes"] or []]
    results = read_lines(Path(args.run) / "results.jsonl")
    # Embed every query once, in one batch, so all methods use the same vectors.
    queries = sorted({p["query"] for p in probes} | {t["arguments"]["query"] for r in results for t in r["tool_calls"] if t["name"] == "search_directives"})
    index._embed_query = dict(zip(queries, OpenAIEmbeddings(model=EMBEDDING_MODEL).embed_documents(queries))).__getitem__
    cases = {c["case_id"]: c for c in read_lines(CURRENT_SET)}

    table = {}
    print(f"{'Method':28}{'Recall@5':>9}{'Prec@5':>8}{'MRR@5':>7}{'Replay':>8}{'Powder':>8}{'Complete':>10}")
    for name, options in METHODS.items():
        scored = [score_probe(p, index.search(p["query"], p["ad_id"], TOP_K, **options)) for p in probes]
        replayed = replay(index, results, cases, options)
        powder = [r for r in replayed if r["ad_id"] == "2024-05-11"]
        row = {
            "recall_at_5": mean(scored, "recall"), "precision_at_5": mean(scored, "precision"), "mrr_at_5": mean(scored, "reciprocal_rank"),
            "replay_recall": mean(replayed, "recall"), "replay_recall_2024-05-11": mean(powder, "recall"),
            "replay_findings_with_all_evidence": sum(not r["missed"] for r in replayed), "replay_findings": len(replayed),
        }
        table[name] = {**{k: round(v, 3) for k, v in row.items()}, "probes_missed": [{"query": p["query"], "missed": s["missed"]} for p, s in zip(probes, scored) if s["missed"]]}
        print(f"{name:28}{row['recall_at_5']:9.1%}{row['precision_at_5']:8.1%}{row['mrr_at_5']:7.2f}{row['replay_recall']:8.1%}"
              f"{row['replay_recall_2024-05-11']:8.1%}{row['replay_findings_with_all_evidence']:>6}/{len(replayed)}")
    if args.out:
        Path(args.out).write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
