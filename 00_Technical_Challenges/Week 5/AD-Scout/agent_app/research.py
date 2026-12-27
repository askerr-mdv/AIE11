"""The research agent: one model in a loop with two search tools."""

from __future__ import annotations

import json
import re
from functools import cache

from langchain.agents import create_agent
from langchain.agents.middleware import ToolCallLimitMiddleware
from langchain.agents.structured_output import ProviderStrategy
from langchain_core.messages import ToolMessage
from langchain_openai import ChatOpenAI

from agent_app.config import CHAT_MODEL, MAX_TOOL_CALLS, SYSTEM_PROMPT_PATH
from agent_app.records import procedure_choices
from agent_app.schemas import Assessment, DraftAssessment, PublicCheck
from agent_app.tools import search_directives, search_public_sources


@cache
def get_agent():
    """Build the agent once. The engine lookup has already used one tool call."""
    return create_agent(
        model=ChatOpenAI(model=CHAT_MODEL, use_responses_api=True, reasoning_effort="low", max_retries=1, streaming=True),  # agent_app/progress.py follows the text
        tools=[search_directives, search_public_sources],
        system_prompt=SYSTEM_PROMPT_PATH.read_text(encoding="utf-8"),
        middleware=[ToolCallLimitMiddleware(run_limit=MAX_TOOL_CALLS - 1, exit_behavior="continue")],
        response_format=ProviderStrategy(DraftAssessment, strict=True),
        name="ad_scout_research",
    )


def add_ad_numbers(draft: DraftAssessment) -> Assessment:
    """Turn the model's short citations into full ones, using the directive each finding is about."""
    answer = draft.model_dump()
    owners = [(f, f["ad_id"]) for f in answer["findings"]] + [(r, r["current_ad_id"]) for r in answer["replacements"]]
    for item, ad_id in owners:
        item["citations"] = [{"ad_id": ad_id, "evidence_id": c["id"], "supports": c["supports"]} for c in item["citations"]]
    return Assessment.model_validate(answer)


async def run_research(context: dict) -> tuple[Assessment, list[ToolMessage]]:
    """Give the agent this request's facts and return its assessment with the tool results."""
    result = await get_agent().ainvoke({"messages": [("human", json.dumps(context, indent=1))]})
    return add_ad_numbers(result["structured_response"]), [m for m in result["messages"] if isinstance(m, ToolMessage)]


# The message ToolCallLimitMiddleware returns when it blocks a call.
LIMIT_MESSAGE = "Tool call limit exceeded"


def read_tool_results(messages: list[ToolMessage]) -> tuple[set[tuple[str, str]], list[PublicCheck], list[str], bool]:
    """Collect the evidence really retrieved, the public checks, any tool errors and whether the limit was hit."""
    evidence: set[tuple[str, str]] = set()
    checks: list[PublicCheck] = []
    errors: list[str] = []
    limit_reached = False
    for message in messages:
        if message.status == "error":
            # A blocked extra search is expected at the limit. The report checks decide if evidence is missing.
            if LIMIT_MESSAGE in str(message.content):
                limit_reached = True
            else:
                errors.append(f"A {message.name} call failed: {message.content}")
            continue
        result = json.loads(message.content)
        for passage in result.get("passages", []):
            evidence |= {(passage["ad_id"], evidence_id) for evidence_id in passage["evidence_ids"]}
        if message.name == "search_public_sources":
            publications = result.get("publications", [])
            for p in publications:
                evidence |= {(p["ad_id"], evidence_id) for evidence_id in p.get("wording", {})}
            checks.append(
                PublicCheck(
                    ad_id=result["ad_id"],
                    status=result["status"],
                    requested_ad_published=result.get("requested_ad_published", False),
                    replaced_by=result.get("replaced_by"),
                    replaced_on=result.get("replaced_on"),
                    retrieved_at=result["retrieved_at"],
                    source_urls=[p["html_url"] for p in publications],
                )
            )
    return evidence, checks, errors, limit_reached


def names_only_one(text: str, start: str, one: str, two: str) -> bool:
    """True if the text names one procedure option without giving both together, such as "4.E.(2)" alone."""
    def written(option: str) -> str:
        return re.escape(option) + (r"(?![a-z])" if option.isalpha() else "")

    lead = r"(?<![\d.])" + re.escape(start).replace(r"\.", r"\.?")
    joined = rf"\.?,?\s*(?:or|and|and/or|/)\s*(?:paragraphs?\s+)?(?:{lead})?"
    either = "|".join(lead + written(a) + joined + written(b) for a, b in ((one, two), (two, one)))
    rest = re.sub(either, "", text)
    return bool(re.search(lead + f"(?:{written(one)}|{written(two)})", rest))


def one_sided_procedures(assessment: Assessment) -> list[str]:
    """Catch an answer that picks a bulletin procedure when the directive gives two and doesn't say which applies."""
    notes = []
    for finding in assessment.findings:
        texts = [finding.rationale, *finding.actions_and_timing, *finding.missing_evidence, *(c.supports for c in finding.citations),
                 assessment.direct_answer, *assessment.engineer_review]
        for start, one, two in procedure_choices(finding.ad_id):
            if any(names_only_one(text, start, one, two) for text in texts):
                notes.append(
                    f"AD {finding.ad_id} gives procedure {start}{one} or {start}{two} and doesn't say which applies to this part. "
                    "This review names only one. Confirm the right procedure in the bulletin."
                )
    return notes


def find_problems(assessment: Assessment, targets: list[str], evidence: set[tuple[str, str]]) -> list[str]:
    """Check what code can check: coverage, required fields and whether each citation was retrieved."""
    problems: list[str] = []
    reported = [f.ad_id for f in assessment.findings]
    for ad_id in targets:
        if reported.count(ad_id) != 1:
            problems.append(f"AD {ad_id} has {reported.count(ad_id)} findings instead of one.")
    problems += [f"AD {ad_id} was not part of this review." for ad_id in set(reported) - set(targets)]
    for finding in assessment.findings:
        if not finding.citations:
            problems.append(f"The finding for AD {finding.ad_id} has no citation.")
        if finding.label == "Applies" and not finding.actions_and_timing:
            problems.append(f"AD {finding.ad_id} applies, but no required action is listed.")
        if finding.label == "Unresolved" and not finding.missing_evidence:
            problems.append(f"AD {finding.ad_id} is unresolved, but the missing evidence isn't named.")
    cited = [c for item in [*assessment.findings, *assessment.replacements] for c in item.citations]
    for ad_id, evidence_id in sorted({(c.ad_id, c.evidence_id) for c in cited} - evidence):
        problems.append(f"The cited paragraph AD {ad_id} {evidence_id} was not retrieved in this review.")
    return problems
