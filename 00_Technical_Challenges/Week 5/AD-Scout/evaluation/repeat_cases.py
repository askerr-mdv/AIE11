"""Ask the same requests several times to see how often the labels change between runs (Task 6).

One full run can pass or fail a request by luck. --old-search uses the Task 5 search, to tell whether a
failure comes from the search. Repeats run side by side, so don't use this for timing. Each repeat of a
research request costs about $0.03. Start each case in a fresh session: don't use follow-up cases.

    uv run python -m evaluation.repeat_cases AD-17 AD-27 --times 4 [--old-search]
"""

import argparse
import asyncio
import uuid
from functools import partialmethod

from agent_app.config import require_openai_key
from agent_app.search import DirectiveIndex
from agent_app.workflow import ask
from evaluation.check_evidence import CURRENT_SET
from evaluation.compare_runs import lines


AT_ONCE = 6  # more than this and OpenAI's rate limit can fail requests


async def repeat(case: dict, times: int, limit: asyncio.Semaphore) -> list[dict | str]:
    """Return the labels from each try, or the status when there were none."""

    async def once() -> dict | str:
        async with limit:
            report = await ask(case["user_query"], f"repeat-{uuid.uuid4()}")
        labels = {f.ad_id: f.label for f in report.assessment.findings} if report.assessment else report.status
        return labels if report.status != "incomplete" else f"{labels}, stopped by the report check"

    return await asyncio.gather(*(once() for _ in range(times)))


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="+")
    parser.add_argument("--times", type=int, default=4)
    parser.add_argument("--old-search", action="store_true")
    args = parser.parse_args()
    require_openai_key()
    if args.old_search:
        DirectiveIndex.search = partialmethod(DirectiveIndex.search, by_words=False, rows_per_table=None)
    cases = lines(CURRENT_SET)
    limit = asyncio.Semaphore(AT_ONCE)
    answers = await asyncio.gather(*(repeat(cases[c], args.times, limit) for c in args.cases))
    for case_id, labels in zip(args.cases, answers):
        expected = {f["ad_id"]: f["label"] for f in cases[case_id]["expected_findings"]}
        print(f"{case_id}: {sum(found == expected for found in labels)} of {args.times} correct")
        for found in labels:
            if found != expected:
                print(f"  got {found}")


if __name__ == "__main__":
    asyncio.run(main())
