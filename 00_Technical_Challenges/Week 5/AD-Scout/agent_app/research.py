"""The research agent: one model in a loop with two search tools."""

from __future__ import annotations

import json
from functools import cache

from langchain.agents import create_agent
from langchain.agents.middleware import ToolCallLimitMiddleware
from langchain.agents.structured_output import ProviderStrategy
from langchain_core.messages import ToolMessage
from langchain_openai import ChatOpenAI

from agent_app.config import CHAT_MODEL, MAX_TOOL_CALLS, SYSTEM_PROMPT_PATH
from agent_app.schemas import Assessment, PublicCheck
from agent_app.tools import search_directives, search_public_sources


@cache
def get_agent():
    """Build the agent once. The engine lookup has already used one tool call."""
    return create_agent(
        model=ChatOpenAI(model=CHAT_MODEL, use_responses_api=True, reasoning_effort="low", max_retries=1),
        tools=[search_directives, search_public_sources],
        system_prompt=SYSTEM_PROMPT_PATH.read_text(encoding="utf-8"),
        middleware=[ToolCallLimitMiddleware(run_limit=MAX_TOOL_CALLS - 1, exit_behavior="continue")],
        response_format=ProviderStrategy(Assessment, strict=True),
        name="ad_scout_research",
    )


async def run_research(context: dict) -> tuple[Assessment, list[ToolMessage]]:
    """Give the agent this request's facts and return its assessment with the tool results."""
    result = await get_agent().ainvoke({"messages": [("human", json.dumps(context, indent=1))]})
    return result["structured_response"], [m for m in result["messages"] if isinstance(m, ToolMessage)]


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
