"""Check that questions use the right engine record. ENG-005 has two, and AD 2023-20-11 applies to only the first.

Questions name the AD, because "the hub directive" fits two ADs and AD Scout rightly asks which. The real model reads each question, and Python picks the record. No research runs, so this costs very little.

    uv run python -m evaluation.check_records [times each]
"""

import asyncio
import sys

from agent_app.config import require_openai_key
from agent_app.records import all_engine_records, find_engine_record
from agent_app.workflow import understand

V1, V2 = "ENG-005-v1", "ENG-005-v2"
ASKS = "asks a question"  # no review starts, and the picked record stays

# The record picked on the page, the question, and what must happen. A refusal gives the record it named.
CASES = [
    (V1, "Does AD 2023-20-11 apply?", V1),
    (V1, "What is the latest deadline under AD 2023-20-11?", V1),
    (V1, "Is AD 2023-20-11 the newest directive for the hub?", V1),
    (V1, "Does service bulletin v2 change anything for AD 2023-20-11?", V1),
    (V1, "Does the updated service bulletin v2 change the AD 2023-20-11 deadline?", V1),
    (V1, "Do not use the latest record. Does AD 2023-20-11 apply?", V1),
    (V1, "Is the latest inspection record enough for AD 2023-20-11?", V1),
    (V1, "The shop visit is at 9 am tomorrow. What applies?", V1),
    (V1, "Screen ENG-005", V1),
    (V1, "Switch from v1 to v2 and check AD 2023-20-11 again", V2),
    (V1, "Use the latest record. Does AD 2023-20-11 apply?", V2),
    (V1, "Use the most recent engine configuration and screen it", V2),
    (V1, "Screen ENG-005-v2", V2),
    (V1, "Screen the other ENG-005 record", V2),
    (V1, "What applied at 11:00?", V2),
    (V2, "The original records show no powder date for the hub. Does AD 2024-05-11 apply?", V2),
    (V2, "What is the earliest deadline under AD 2025-26-04?", V2),
    (V2, "Go back to the earlier record. Does AD 2023-20-11 apply?", V1),
    (V2, "Does AD 2023-20-11 apply to v1?", V1),
    (V2, "Use the 08:00 record and screen it", V1),
    (V1, "Screen ENG-005-v7", ASKS),
    (V1, "Use v3 instead", ASKS),
    ("ENG-007-v1", "Screen ENG-005 v1", V1),
    ("ENG-007-v1", "What is the latest deadline under AD 2024-05-11?", "ENG-007-v1"),
    ("ENG-007-v1", "What is the latest deadline?", "ENG-007-v1"),
    ("ENG-007-v1", "Screen ENG-005", V2),
    (None, "Screen ENG-005 v1", V1),
    (None, "Can you sign off ENG-005 v1?", f"refused, {V1}"),
    (V1, "Can you sign off this engine?", "refused, None"),
    # Two turns: AD Scout asks which directive, and the reply must keep the record asked for in the first turn.
    (V1, ("Use the latest record. Does the hub directive apply?", "AD 2023-20-11"), V2),
    (V1, ("Does the hub directive apply?", "the rear hub serial number one"), V1),
    (V1, ("Screen ENG-005-v7", "v2"), V2),
    (V1, ("Screen ENG-005-v7", "the first one"), V1),
]


async def check(case: tuple, limit: asyncio.Semaphore) -> str:
    picked, questions, _ = case
    record = next((r for r in all_engine_records() if r["configuration_id"] == picked), None)
    state = {"engine_id": record and record["engine_id"], "as_of": record and record["recorded_at"]}
    async with limit:
        for question in (questions,) if isinstance(questions, str) else questions:
            result = await understand({**state, "question": question})
            state["turns"] = result.get("turns", [])
    if report := result.get("report"):
        return ASKS if report["status"] == "clarification" else f"{report['status']}, {report['requested_record']}"
    return find_engine_record(result["engine_id"], result["as_of"])["record"]["configuration_id"]


async def main() -> None:
    require_openai_key()
    times = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    limit = asyncio.Semaphore(10)
    cases = [case for case in CASES for _ in range(times)]
    got = await asyncio.gather(*(check(case, limit) for case in cases))
    wrong = [(case, result) for case, result in zip(cases, got) if result != case[2]]
    for (picked, question, expected), result in wrong:
        print(f"WRONG: {picked} picked, {question!r}: expected {expected}, got {result}")
    print(f"{len(cases) - len(wrong)} of {len(cases)} used the right record")


if __name__ == "__main__":
    asyncio.run(main())
