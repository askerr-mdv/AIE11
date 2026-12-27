"""Ask a model to judge the summary and next steps, the parts an engineer reads first.

`evaluation/judge.py` covers each finding's rationale, actions and citations. The summary and next steps carry no
citations, so this check compares them with the full text of every directive under review and the engine record.

    uv run python -m evaluation.judge_summary evaluation/results/<run>
"""

import asyncio
import json
import re
import sys
from pathlib import Path

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from agent_app.config import PROJECT_ROOT, require_openai_key
from agent_app.records import all_engine_records
from evaluation.check_evidence import CURRENT_SET
from evaluation.judge import EFFECTIVE_DATES, JUDGE_MODEL, RULES, StatementVerdict

INSTRUCTIONS = f"""You check the summary and next steps written by an FAA Airworthiness Directive research assistant.
You get the engineer's question, both parts split into numbered statements, the FAA text of each directive reviewed, the
synthetic engine record, the findings, any Federal Register check and supplied dates. Give one verdict for every
numbered statement.

Rules:
{RULES}
- Read “Yes” or “No” as the answer to the question, not as an applicability finding.
- Tables 1–3 of PW SI 222F-23 Revision B list only parts made from powder outside the affected dates, so a listed part is excluded.
- A next step may send the engineer to a finding “below” for a rule. Say no if that finding doesn't give the rule in full. The findings aren't evidence for anything else.
- A next step may ask for a fact that isn't in the engine record. Say no only if it misstates a requirement, a limit or the record.
- The page also shows the steps in `also_shown`, so a statement needn't repeat what they say.
- A summary may leave out detail. Say no if what it leaves out makes the statement wrong or misleading."""


class Verdict(BaseModel):
    statements: list[StatementVerdict]


def statements_in(assessment: dict) -> list[dict]:
    """Every sentence of the summary, then every next step in full."""
    sentences = re.split(r"(?<=[A-Za-z0-9)]\.)\s+(?=[A-Z(])", assessment["direct_answer"])
    texts = [("summary", s) for s in sentences] + [("next step", s) for s in assessment["engineer_review"]]
    return [{"number": n, "part": part, "text": text} for n, (part, text) in enumerate(texts, 1)]


async def judge_one(model, question: str, result: dict, passages: list[dict], records: dict, limit: asyncio.Semaphore) -> dict:
    report = result["report"]
    statements = statements_in(report["assessment"])
    material = {
        "question": question,
        "supplied_facts": {"assessment_date": report["assessment_date"], "directive_effective_dates": EFFECTIVE_DATES},
        "engine_record": records[report["configuration_id"]],
        "findings": [{k: f[k] for k in ("ad_id", "label", "rationale", "actions_and_timing", "missing_evidence")} for f in report["assessment"]["findings"]],
        "also_shown": [s["text"] for s in report.get("next_steps", []) if s["citations"]],
        "federal_register_checks": report["public_checks"],
        "faa_text": [p["text"] for p in passages if p["ad_id"] in report["directives_checked"]],
        "statements": statements,
    }
    for _ in range(3):
        async with limit:
            verdict = await model.ainvoke([("system", INSTRUCTIONS), ("human", json.dumps(material, indent=1))])
        if [s.number for s in verdict.statements] == [s["number"] for s in statements]:  # Ask again if it skipped one.
            judged = [{**v.model_dump(), **s} for v, s in zip(verdict.statements, statements)]
            return {"case_id": result["case_id"], "statements": judged}
    raise RuntimeError(f"The judge didn't cover every statement in {result['case_id']}")


async def main() -> None:
    require_openai_key()
    folder = Path(sys.argv[1])
    results = [json.loads(line) for line in (folder / "results.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    passages = json.loads((PROJECT_ROOT / "data/processed/passages.json").read_text(encoding="utf-8"))["passages"]
    questions = {c["case_id"]: c["user_query"] for c in map(json.loads, CURRENT_SET.read_text(encoding="utf-8").splitlines())}
    records = {r["configuration_id"]: r for r in all_engine_records()}
    model = ChatOpenAI(model=JUDGE_MODEL, use_responses_api=True, reasoning_effort="low", max_retries=2)
    model = model.with_structured_output(Verdict, method="json_schema", strict=True)
    limit = asyncio.Semaphore(6)
    verdicts = await asyncio.gather(*(judge_one(model, questions[r["case_id"]], r, passages, records, limit) for r in results if r["report"]["assessment"]))
    statements = [s for v in verdicts for s in v["statements"]]
    summary = {"judge_model": JUDGE_MODEL, "statements_supported": sum(s["supported"] for s in statements), "statements": len(statements)}
    (folder / "judge_summary.json").write_text(json.dumps({"summary": summary, "verdicts": verdicts}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
