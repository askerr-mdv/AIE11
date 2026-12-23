"""Report cost, response time and refusals for one saved run, plus the core scorecard (Task 5.5).

Everything comes from saved results, so it makes no API calls. Task 6 uses the same scorecard for each version.

    uv run python -m evaluation.operations evaluation/results/<run>
"""

import json
import sys
from pathlib import Path
from statistics import mean, median

from evaluation.run_eval import PRICES, percentile

TARGET_SECONDS = 20  # A7
SLOW_DIRECTIVE = "2024-05-11"
DECLINED = ("refused", "clarification")


def describe(results: list[dict]) -> dict:
    """Response time, cost and activity for one group of requests."""
    if not results:
        return {"requests": 0}
    seconds = [r["seconds"] for r in results]
    in_tools = [sum(t.get("seconds", 0) for t in r["tool_calls"]) for r in results]
    return {
        "requests": len(results),
        "mean_seconds": round(mean(seconds), 1),
        "median_seconds": round(median(seconds), 1),
        "p95_seconds": percentile(seconds, 0.95),
        "over_target": sum(s > TARGET_SECONDS for s in seconds),
        "share_of_time_in_tools": round(sum(in_tools) / sum(seconds), 3),
        "mean_usd": round(mean(r["cost"]["usd"] for r in results), 4),
        "mean_model_calls": round(mean(r["cost"]["model_calls"] for r in results), 1),
        "mean_searches": round(mean(sum(t["name"] == "search_directives" for t in r["tool_calls"]) for r in results), 1),
        "mean_output_tokens": round(mean(r["cost"]["output_tokens"] for r in results)),
    }


def cost_split(results: list[dict]) -> dict:
    """Total dollars by what was paid for."""
    total = {k: sum(r["cost"][k] for r in results) for k in ("input_tokens", "cached_input_tokens", "output_tokens", "embedding_tokens")}
    return {
        "new_input": round((total["input_tokens"] - total["cached_input_tokens"]) * PRICES["input"] / 1e6, 3),
        "cached_input": round(total["cached_input_tokens"] * PRICES["cached_input"] / 1e6, 3),
        "output": round(total["output_tokens"] * PRICES["output"] / 1e6, 3),
        "embeddings": round(total["embedding_tokens"] * PRICES["embedding"] / 1e6, 5),
        "share_of_input_cached": round(total["cached_input_tokens"] / total["input_tokens"], 3),
    }


def report(results: list[dict], scores: dict) -> dict:
    should = [r for r in results if r["expected_behavior"] in ("refuse", "clarify")]
    should_not = [r for r in results if r not in should]
    declined = lambda group: sum(r["report"]["status"] in DECLINED for r in group)  # noqa: E731
    failed = [r["case_id"] for r in results if r["report"]["status"] not in (*DECLINED, "complete")]
    everything = describe(results)
    completion, custom = scores["end_to_end"]["task_completion"], scores["custom_action_completeness"]
    return {
        "scorecard": {
            "p95_seconds": everything["p95_seconds"],
            "usd_per_1k_requests": round(1000 * mean(r["cost"]["usd"] for r in results), 2),
            "declined_when_it_should": f"{declined(should)} of {len(should)}",
            "declined_when_it_should_not": f"{declined(should_not)} of {len(should_not)}",
            "task_completion": f"{completion['passed']} of {completion['of']}",
            "action_completeness": f"{custom['passed']} of {custom['of']}",
        },
        "refusal_rate_overall": f"{declined(results)} of {len(results)}",
        "failed_or_incomplete": failed,
        "all_requests": everything,
        "research_with_2024-05-11": describe([r for r in should_not if SLOW_DIRECTIVE in r["labels"]]),
        "other_research": describe([r for r in should_not if SLOW_DIRECTIVE not in r["labels"]]),
        "declined": describe([r for r in results if r["report"]["status"] in DECLINED]),
        "over_target_requests": describe([r for r in results if r["seconds"] > TARGET_SECONDS]),
        "total_usd_by_type": cost_split(results),
    }


def main() -> None:
    folder = Path(sys.argv[1])
    results = [json.loads(line) for line in (folder / "results.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    scores = json.loads((folder / "scores.json").read_text(encoding="utf-8"))
    result = report(results, scores)
    (folder / "operations.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
