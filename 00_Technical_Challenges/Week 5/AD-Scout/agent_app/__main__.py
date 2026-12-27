"""Ask AD Scout from the terminal. Several questions run in order as one session.

    uv run python -m agent_app "Screen ENG-004 against the whole collection."
"""

import asyncio
import sys
import uuid

from agent_app.config import require_openai_key
from agent_app.schemas import Report
from agent_app.workflow import ask


def show(report: Report) -> None:
    print(f"\n[{report.status.upper()}] {report.configuration_id or ''} {report.seconds}s, tools: {len(report.tool_calls)}")
    print(report.message)
    for step in report.next_steps:
        cites = f" (Cites: AD {step.citations[0].ad_id} {step.citations[0].evidence_id})" if step.citations else ""
        print(f"  Next: {step.text}{cites}")
    if report.scope:
        print(report.scope)
    for finding in report.assessment.findings if report.assessment else []:
        print(f"\nAD {finding.ad_id}: {finding.label}\n  {finding.rationale}")
        for title, lines in (("Do", finding.actions_and_timing), ("Need", finding.missing_evidence)):
            for line in lines:
                print(f"  {title}: {line}")
        print("  Cites:", ", ".join(c.evidence_id for c in finding.citations))
    for check in report.public_checks:
        print(f"\nOutside check of AD {check.ad_id}: {check.status} at {check.retrieved_at}\n  " + "\n  ".join(check.source_urls))
    for problem in report.problems:
        print("  PROBLEM:", problem)


async def main() -> None:
    require_openai_key()
    session_id = str(uuid.uuid4())
    for question in sys.argv[1:]:
        print(f"\n> {question}")
        show(await ask(question, session_id))


if __name__ == "__main__":
    asyncio.run(main())
