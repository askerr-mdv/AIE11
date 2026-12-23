"""Check that a screening request covers all three directives, however it is worded (Task 6.3).

Each question goes to the first model call only, several times. All but the first are new wordings that are
not in the evaluation set. Costs about $0.10.

    uv run python -m evaluation.check_scope
"""

import asyncio

from agent_app.config import require_openai_key
from agent_app.understand import read_request

TIMES = 4
ALL = "all three"
QUESTIONS = [
    ("Screen ENG-013 for the shop visit. The IBR-7 has no powder date and nobody has run the SI lookup.", ALL),
    ("Pre-shop review of ENG-003 please. The clamp was changed last year.", ALL),
    ("What applies to ENG-008? The turbine hub powder date is unusual.", ALL),
    ("ENG-012 goes into the shop next week. Can you check it? The rear hub SI came back negative.", ALL),
    ("Check ENG-005 before induction. The rear hub serial is on the bulletin list.", ALL),
    ("Does the powdered metal directive apply to ENG-010?", "2024-05-11"),
    ("Our bulletin check flags the rear hub on ENG-001. Does that automatically put the engine under the powdered metal directive?", "2024-05-11"),
    ("Screen ENG-002 against AD 2025-26-04 only.", "2025-26-04"),
    ("When is the clamp work due on ENG-011?", "2025-26-04"),
]


async def main() -> None:
    require_openai_key()
    empty = {"engine_id": None, "as_of": None, "ad_ids": None, "turns": None}
    replies = await asyncio.gather(*(read_request(q, empty) for q, _ in QUESTIONS for _ in range(TIMES)))
    correct = 0
    for i, (question, expected) in enumerate(QUESTIONS):
        found = [
            r.request_type if r.request_type != "research" else ALL if r.scope == "collection" else ", ".join(r.ad_ids)
            for r in replies[i * TIMES : (i + 1) * TIMES]
        ]
        right = found.count(expected)
        correct += right
        print(f"{right} of {TIMES}  {question}" + ("" if right == TIMES else f"\n        wanted {expected}, got {found}"))
    print(f"\n{correct} of {len(replies)} correct")


if __name__ == "__main__":
    asyncio.run(main())
