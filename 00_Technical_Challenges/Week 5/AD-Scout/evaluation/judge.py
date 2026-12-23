"""Ask a model to judge each finding's citations and statements (A5 citation support and faithfulness).

The judge gives one verdict for every citation and every sentence AD Scout wrote in the rationale and actions.
It sees only the finding, the FAA wording it cited, the engine record and the supplied dates. The engineer's
labeling sheet shows the same material and uses the same rules (Task 5.4, judge validation).

    uv run python -m evaluation.judge evaluation/results/<run>
"""

import asyncio
import json
import os
import re
import sys
from pathlib import Path

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from agent_app.config import CHAT_MODEL, require_openai_key
from agent_app.records import all_engine_records

JUDGE_MODEL = os.getenv("JUDGE_MODEL") or CHAT_MODEL
RULES = """- Citation: say yes if the cited paragraph supports the regulatory part of what the citation says. Facts about this engine may come from the engine record.
- Statement: say yes if the cited FAA wording, the engine record and the supplied dates together support all of it.
- Say no if any part is contradicted, or needs something that isn't in the material.
- A clear consequence of the wording counts as supported. It doesn't need to match word for word.
- Be strict about numbers, part numbers, dates, conditions and exceptions.
- A statement that a check is still needed, or that something wasn't verified, counts as supported unless the material contradicts it.
- Use only the material shown, not general knowledge."""

INSTRUCTIONS = f"""You check one preliminary finding from an FAA Airworthiness Directive research assistant.
You get the finding split into numbered statements, the exact FAA wording of each paragraph it cites, the
synthetic engine record and supplied dates. Give one verdict for every citation and one for every numbered statement.
Read each statement in the context of the ones around it, but judge only what that statement says.

Rules:
{RULES}"""

EFFECTIVE_DATES = {"2023-20-11": "2023-11-01", "2024-05-11": "2024-04-11", "2025-26-04": "2026-02-17"}


class CitationVerdict(BaseModel):
    evidence_id: str
    reason: str = Field(description="One short sentence")
    supported: bool


class StatementVerdict(BaseModel):
    number: int
    reason: str = Field(description="One short sentence")
    supported: bool


class Verdict(BaseModel):
    citations: list[CitationVerdict]
    statements: list[StatementVerdict]


def split_statements(finding: dict) -> list[dict]:
    """AD Scout's own sentences, unchanged, each with the passage it came from."""
    passages = [finding["rationale"], *finding["actions_and_timing"]]
    pairs = [(s.strip(), p) for p in passages for s in re.split(r"(?<=[a-z0-9)]\.)\s+(?=[A-Z(])", p) if s.strip()]
    return [{"number": n, "text": text, "passage": passage} for n, (text, passage) in enumerate(pairs, 1)]


def materials(result: dict, finding: dict, records: dict) -> dict:
    report = result["report"]
    wording = {(s["ad_id"], s["evidence_id"]): s["wording"] for s in report["sources"]}
    return {
        "supplied_facts": {"assessment_date": report["assessment_date"], "directive_effective_dates": EFFECTIVE_DATES},
        "engine_record": records.get(report["configuration_id"]),
        "finding": {key: finding[key] for key in ("ad_id", "label", "missing_evidence")},
        "statements": [{"number": s["number"], "text": s["text"]} for s in split_statements(finding)],
        "citations": [
            {"evidence_id": c["evidence_id"], "says_it_supports": c["supports"], "faa_wording": wording.get((c["ad_id"], c["evidence_id"]), "NOT RETURNED")}
            for c in finding["citations"]
        ],
    }


async def judge_one(model, result: dict, finding: dict, records: dict, limit: asyncio.Semaphore) -> dict:
    statements = split_statements(finding)
    cited = sorted(c["evidence_id"] for c in finding["citations"])
    prompt = [("system", INSTRUCTIONS), ("human", json.dumps(materials(result, finding, records), indent=1))]
    for _ in range(3):
        async with limit:
            verdict = await model.ainvoke(prompt)
        # Ask again if the judge skipped or repeated an item.
        if sorted(c.evidence_id for c in verdict.citations) == cited and [s.number for s in verdict.statements] == [s["number"] for s in statements]:
            judged = [{**v.model_dump(), "text": s["text"]} for v, s in zip(verdict.statements, statements)]
            return {"case_id": result["case_id"], "ad_id": finding["ad_id"], "citations": [c.model_dump() for c in verdict.citations], "statements": judged}
    raise RuntimeError(f"The judge didn't cover every item in {result['case_id']} {finding['ad_id']}")


async def main() -> None:
    require_openai_key()
    folder = Path(sys.argv[1])
    results = [json.loads(line) for line in (folder / "results.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    records = {r["configuration_id"]: r for r in all_engine_records()}
    model = ChatOpenAI(model=JUDGE_MODEL, use_responses_api=True, reasoning_effort="low", max_retries=2)
    model = model.with_structured_output(Verdict, method="json_schema", strict=True)
    limit = asyncio.Semaphore(6)
    jobs = [judge_one(model, r, f, records, limit) for r in results for f in (r["report"]["assessment"] or {}).get("findings", [])]
    verdicts = await asyncio.gather(*jobs)

    citations = [c for v in verdicts for c in v["citations"]]
    statements = [s for v in verdicts for s in v["statements"]]
    summary = {
        "judge_model": JUDGE_MODEL,
        "findings_judged": len(verdicts),
        "A5_citation_support": {"supported": sum(c["supported"] for c in citations), "of": len(citations)},
        "findings_with_every_citation_supported": sum(all(c["supported"] for c in v["citations"]) for v in verdicts),
        "faithfulness": {
            "statements_supported": sum(s["supported"] for s in statements),
            "statements": len(statements),
            "findings_with_every_statement_supported": sum(all(s["supported"] for s in v["statements"]) for v in verdicts),
            "findings": len(verdicts),
        },
    }
    (folder / "judge.json").write_text(json.dumps({"summary": summary, "verdicts": verdicts}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
