"""Run every evaluation request through AD Scout and save what happened.

Each session runs in order, so follow-ups see the earlier turns. Expected answers are used only
to label the saved results. They never reach the application.

    uv run python -m evaluation.run_eval                     # all of v1.1, one request at a time
    uv run python -m evaluation.run_eval --cases AD-02 AD-13 # a few cases
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

import tiktoken
from langchain_core.callbacks import AsyncCallbackHandler

from agent_app.config import CHAT_MODEL, PROJECT_ROOT, require_openai_key
from agent_app.workflow import ask
from evaluation.check_evidence import CURRENT_SET

RESULTS_DIR = PROJECT_ROOT / "evaluation" / "results"
# OpenAI standard prices per 1M tokens, read from developers.openai.com on December 26, 2026. A new model needs its own line.
PRICES = {
    "gpt-6.2-sol": {"input": 2.00, "cached_input": 0.10, "output": 10.00, "embedding": 0.02},
    "gpt-6.1-terra": {"input": 1.00, "cached_input": 0.05, "output": 5.00, "embedding": 0.02},
}[CHAT_MODEL]
ENCODING = tiktoken.get_encoding("cl100k_base")  # the tokenizer for text-embedding-3-small


class Usage(AsyncCallbackHandler):
    """Count tokens for each model call and record each tool call with its arguments and time."""

    def __init__(self) -> None:
        self.model_calls: list[dict] = []
        self.tool_calls: list[dict] = []
        self._started: dict = {}

    async def on_llm_end(self, response, *, run_id, **kwargs) -> None:
        usage = getattr(response.generations[0][0].message, "usage_metadata", None) or {}
        details = usage.get("input_token_details") or {}
        self.model_calls.append({
            "input_tokens": usage.get("input_tokens", 0),
            "cached_input_tokens": details.get("cache_read", 0),
            "output_tokens": usage.get("output_tokens", 0),  # includes reasoning tokens
        })

    async def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, **kwargs) -> None:
        self._started[run_id] = (time.monotonic(), serialized.get("name"), inputs or input_str)

    async def on_tool_end(self, output, *, run_id, **kwargs) -> None:
        started, name, inputs = self._started.pop(run_id, (time.monotonic(), "unknown", None))
        self.tool_calls.append({"name": name, "arguments": inputs, "seconds": round(time.monotonic() - started, 2)})

    async def on_tool_error(self, error, *, run_id, **kwargs) -> None:
        started, name, inputs = self._started.pop(run_id, (time.monotonic(), "unknown", None))
        self.tool_calls.append({"name": name, "arguments": inputs, "error": str(error)[:200]})

    def cost(self, directives_in_collection: int = 3) -> dict:
        """Add up the model and embedding cost. A search without an AD number embeds the query once per directive."""
        tokens = {key: sum(call[key] for call in self.model_calls) for key in ("input_tokens", "cached_input_tokens", "output_tokens")}
        embedded = 0
        for call in self.tool_calls:
            if call["name"] == "search_directives" and isinstance(call["arguments"], dict):
                repeats = 1 if call["arguments"].get("ad_id") else directives_in_collection
                embedded += len(ENCODING.encode(call["arguments"].get("query", ""))) * repeats
        dollars = (
            (tokens["input_tokens"] - tokens["cached_input_tokens"]) * PRICES["input"]
            + tokens["cached_input_tokens"] * PRICES["cached_input"]
            + tokens["output_tokens"] * PRICES["output"]
            + embedded * PRICES["embedding"]
        ) / 1_000_000
        return {**tokens, "embedding_tokens": embedded, "model_calls": len(self.model_calls), "usd": round(dollars, 5)}


def load_cases(path, wanted: set[str] | None) -> list[dict]:
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if wanted:
        # Keep earlier turns of any session a wanted case belongs to, so memory cases still make sense.
        sessions = {c["session_id"] for c in cases if c["case_id"] in wanted}
        cases = [c for c in cases if c["session_id"] in sessions]
    return cases


async def run_session(turns: list[dict], run_tag: str, results: list, limit: asyncio.Semaphore) -> None:
    async with limit:
        session_id = f"{run_tag}-{turns[0]['session_id']}"
        for case in turns:
            usage, trace_id = Usage(), uuid.uuid4()
            report = await ask(case["user_query"], session_id, callbacks=[usage], run_id=trace_id,
                               metadata={"case_id": case["case_id"], "eval_run": run_tag})
            expected = {f["ad_id"]: f["label"] for f in case["expected_findings"]}
            found = {f.ad_id: f.label for f in report.assessment.findings} if report.assessment else {}
            results.append({
                "case_id": case["case_id"],
                "session_id": case["session_id"],
                "expected_behavior": case["expected_behavior"],
                "expected_labels": expected,
                "labels": found,
                "labels_match": expected == found,
                "seconds": report.seconds,
                "cost": usage.cost(),
                "tool_calls": usage.tool_calls,
                "trace_id": str(trace_id),
                "report": report.model_dump(),
            })
            print(f"{case['case_id']:6} {report.status:13} {report.seconds:5.1f}s ${usage.cost()['usd']:.3f} "
                  f"{'labels match' if expected == found else f'got {found} want {expected}'}", flush=True)


def percentile(values: list[float], share: float) -> float:
    """The value at rank ceil(share × N), counting from one, as defined for A7."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def summarize(results: list[dict]) -> dict:
    seconds = [r["seconds"] for r in results]
    research = [r for r in results if r["expected_labels"]]
    declined = [r for r in results if r["report"]["status"] in ("refused", "clarification")]
    should_decline = [r for r in results if r["expected_behavior"] in ("refuse", "clarify")]
    return {
        "requests": len(results),
        "labels_match": f"{sum(r['labels_match'] for r in research)} of {len(research)} research requests",
        "status_counts": {s: sum(r["report"]["status"] == s for r in results) for s in sorted({r["report"]["status"] for r in results})},
        "mean_seconds": round(sum(seconds) / len(seconds), 1),
        "p95_seconds": percentile(seconds, 0.95),
        "mean_usd_per_request": round(sum(r["cost"]["usd"] for r in results) / len(results), 4),
        "total_usd": round(sum(r["cost"]["usd"] for r in results), 3),
        "refusal_rate_when_expected": f"{sum(r in declined for r in should_decline)} of {len(should_decline)}",
        "refusal_rate_when_not_expected": f"{sum(r in declined for r in results if r not in should_decline)} of {len(results) - len(should_decline)}",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default=str(CURRENT_SET), help="evaluation set to run")
    parser.add_argument("--cases", nargs="*", help="only these cases, plus earlier turns in their sessions")
    parser.add_argument("--concurrency", type=int, default=1, help="sessions at once. Keep 1 for fair timing.")
    args = parser.parse_args()
    require_openai_key()

    cases = load_cases(Path(args.set), set(args.cases or []))
    run_tag = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    sessions: dict[str, list[dict]] = {}
    for case in cases:
        sessions.setdefault(case["session_id"], []).append(case)
    results: list[dict] = []
    limit = asyncio.Semaphore(args.concurrency)
    await asyncio.gather(*(run_session(turns, run_tag, results, limit) for turns in sessions.values()))
    results.sort(key=lambda r: int(r["case_id"].split("-")[1]))

    folder = RESULTS_DIR / run_tag
    folder.mkdir(parents=True)
    summary = {"run": run_tag, "set": Path(args.set).parent.name, "model": CHAT_MODEL,
               "concurrency": args.concurrency, "prices_per_million_tokens": PRICES, **summarize(results)}
    (folder / "results.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), encoding="utf-8")
    (folder / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Saved to evaluation/results/{run_tag}/")


if __name__ == "__main__":
    asyncio.run(main())
