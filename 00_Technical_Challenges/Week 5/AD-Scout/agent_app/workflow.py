"""The fixed steps around the agent, with session memory.

understand -> load_engine -> research, or stop early to refuse or ask a question.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from openai import OpenAIError

from agent_app.config import TIMEOUT_SECONDS
from agent_app.records import (
    POWDER_AD,
    all_engine_records,
    current_directives,
    find_engine_record,
    parts_needing_history,
    powder_date_checks,
    published_wording,
    resolve_directive,
    starting_evidence,
    wrongly_excluded_parts,
)
from agent_app.research import find_problems, one_sided_procedures, read_tool_results, run_research
from agent_app.schemas import Citation, NextStep, Report
from agent_app.tools import ASSESSMENT_DATE, get_engine_configuration
from agent_app.understand import read_request

RECENT_TURNS = 3
CLOCK_TIME = r"([01]\d|2[0-3]):[0-5]\d"

REFUSAL = (
    "I can't certify compliance, sign or change maintenance records, or approve a return to service. "
    "Those decisions belong to authorized personnel, who should review the engine's accomplishment records. "
    "I can summarize which directives apply and which evidence gaps are still open."
)
OUT_OF_SCOPE = (
    "I can only review one synthetic PW1100G-JM engine at a time against this collection of FAA directives. "
    "Which engine would you like to check, such as ENG-004?"
)
LIMIT_NOTE = "AD Scout reached its search limit for this question. The findings use the evidence it had already found."


class State(TypedDict, total=False):
    # Remembered for the whole session
    engine_id: str | None
    as_of: str | None
    ad_ids: list[str]
    turns: list[dict]
    # Replaced on every question
    question: str
    public_check: bool
    replaced: list[dict]
    engine: dict
    report: dict | None  # stored as plain data so the checkpointer can save it


def reply(status: str, message: str, **details) -> Report:
    return Report(status=status, message=message, assessment_date=ASSESSMENT_DATE, **details)


def scope_note(ad_ids: list[str]) -> str:
    """Say what was reviewed. Python writes this, so the model can't leave it out."""
    number = {2: "two", 3: "three"}.get(len(ad_ids), str(len(ad_ids)))
    reviewed = f"AD {ad_ids[0]} was" if len(ad_ids) == 1 else f"the {number} directives below were"
    return f"Only {reviewed} reviewed. Other FAA directives may apply."


def remember(state: State, answer: str) -> list[dict]:
    """Keep only recent questions and short answers. Search results are never stored."""
    return [*state.get("turns", []), {"question": state["question"], "answer": answer}][-RECENT_TURNS:]


def stop(state: State, status: str, message: str, **details) -> dict:
    return {"report": reply(status, message, **details).model_dump(), "turns": remember(state, message)}


def at_time(time: str) -> str:
    return f"{ASSESSMENT_DATE}T{time}:00-05:00"


def find_requested_record(request, engine_id: str | None) -> dict | None:
    """The engine record a question asks for by name or time. None if it asks for neither, or it doesn't exist."""
    if request.record:
        return next((r for r in all_engine_records() if r["configuration_id"] == request.record), None)
    if engine_id and re.fullmatch(CLOCK_TIME, request.record_time or ""):
        return find_engine_record(engine_id, at_time(request.record_time)).get("record")
    return None


def missing_record(name: str, engine_id: str) -> str:
    """Say that a record doesn't exist and offer the ones that do. Never swap in another one silently."""
    records = [r for r in all_engine_records() if r["engine_id"] == engine_id]
    if not records:
        return f"There is no record named {name}. Which engine should I check, such as ENG-004?"
    listed = " and ".join(f"{r['configuration_id']} from {r['recorded_at'][11:16]}" for r in records)
    question = "Which one should I use?" if len(records) > 1 else "Should I use that one?"
    return f"There is no record named {name}. {engine_id} has {listed}. {question}"


async def understand(state: State) -> dict:
    """Let the model read the request, then let Python decide whether research can start."""
    session = {key: state.get(key) for key in ("engine_id", "ad_ids", "turns")}
    if state.get("engine_id"):
        in_use = find_engine_record(state["engine_id"], state.get("as_of")).get("record")
        session["record"] = in_use and in_use["configuration_id"]
    request = await read_request(state["question"], session)
    asked = find_requested_record(request, request.engine_id or state.get("engine_id"))
    asked_name = asked and asked["configuration_id"]

    if request.request_type == "prohibited":
        return stop(state, "refused", REFUSAL, requested_record=asked_name)
    if request.request_type == "out_of_scope":
        return stop(state, "refused", OUT_OF_SCOPE, requested_record=asked_name)
    if request.request_type == "unclear":
        message = request.clarifying_question or "Which engine and directive do you mean?"
        return stop(state, "clarification", message, requested_record=asked_name)

    engine_id = request.engine_id or (asked and asked["engine_id"]) or state.get("engine_id")
    if not engine_id:
        return stop(state, "clarification", "Which engine should I check, such as ENG-004?")

    # A new engine starts fresh. The same engine keeps its record time unless a new one is given.
    as_of = state.get("as_of") if engine_id == state.get("engine_id") else None
    if request.record:
        if asked is None:
            return stop(state, "clarification", missing_record(request.record, engine_id))
        if asked["engine_id"] != engine_id:
            return stop(state, "clarification", f"{asked_name} isn't a record of {engine_id}. Which engine should I check?")
        as_of = asked["recorded_at"]
    elif request.record_time:
        if not re.fullmatch(CLOCK_TIME, request.record_time):
            return stop(state, "clarification", "Which record time do you mean, such as 08:00?")
        as_of = at_time(request.record_time)

    replaced: list[dict] = []
    if request.scope == "same_as_before":
        ad_ids = state.get("ad_ids") or []
        if not ad_ids:
            return stop(state, "clarification", "Which directive do you mean?", requested_record=asked_name)
    elif request.scope == "named" and request.ad_ids:
        ad_ids = []
        for named in request.ad_ids:
            directive = resolve_directive(named, ASSESSMENT_DATE)
            if directive is None:
                message = f"AD {named} isn't in this collection. Which other directive should I check?"
                return stop(state, "clarification", message, requested_record=asked_name)
            if directive["ad_id"] != named:
                replaced.append({"old_ad_id": named, "current_ad_id": directive["ad_id"]})
            if directive["ad_id"] not in ad_ids:
                ad_ids.append(directive["ad_id"])
    else:
        ad_ids = [d["ad_id"] for d in current_directives(ASSESSMENT_DATE)]

    return {
        "engine_id": engine_id,
        "as_of": as_of,
        "ad_ids": ad_ids,
        "public_check": request.public_check,
        "replaced": replaced,
    }


async def load_engine(state: State) -> dict:
    """Always read the record again, so an old part can't carry over from an earlier question."""
    result = await get_engine_configuration.ainvoke({"engine_id": state["engine_id"], "as_of": state["as_of"]})
    if result["status"] != "ok":
        message = f"{result['reason']} Please give an available synthetic engine and record time."
        return {**stop(state, "clarification", message), "engine_id": None, "as_of": None}
    return {"engine": result}


def check_public_verification(checks: list, targets: list[str], replaced: list[dict]) -> list[str]:
    """Accept a public check only if it confirms what the engineer asked about."""
    confirmed = [c for c in checks if c.status == "ok"]
    if replaced:
        return [
            f"The outside check didn't confirm that AD {r['current_ad_id']} replaced AD {r['old_ad_id']}."
            for r in replaced
            if not any(c.ad_id == r["old_ad_id"] and c.replaced_by == r["current_ad_id"] for c in confirmed)
        ]
    if not any(c.ad_id in targets and c.requested_ad_published for c in confirmed):
        return ["The outside check you asked for didn't confirm the published directive."]
    return []


def check_powder_exclusion(assessment, record: dict) -> list[str]:
    """An installed part inside the affected powder dates means AD 2024-05-11 applies. Stop any other finding."""
    parts = wrongly_excluded_parts(record)
    label = next((f.label for f in assessment.findings if f.ad_id == POWDER_AD), "Applies")
    if label != "Applies" and parts:
        return [f"AD {POWDER_AD} was marked {label}, but the powder date for {', '.join(parts)} is inside the affected dates. Don't use this finding."]
    return []


def next_steps(assessment, record: dict) -> list[NextStep]:
    """The steps the engineer sees: the model's own, plus a request for operating history when the record has none.

    AD 2024-05-11 paragraph (h)(5) changes a part's cycle limits if it has run in both engine groups. For a covered
    part that comes first. For a part that is still Unresolved it comes last, after the check that settles it.
    """
    label = next((f.label for f in assessment.findings if f.ad_id == POWDER_AD), None)
    affected, possible = parts_needing_history(record) if label in ("Applies", "Unresolved") else ([], [])
    rule = f"AD {POWDER_AD} paragraph (h)(5) calculates its cycle limits differently."
    source = Citation(
        ad_id=POWDER_AD, evidence_id="(h)(5)", supports="How to calculate limits for a part that has run in both engine groups."
    )
    first = [
        NextStep(
            text=f"Confirm whether the {part} has run in both Group 1 and Group 2 engines. "
            f"The engine record doesn't say. If it has, {rule}",
            citations=[source],
        )
        for part in affected
    ]
    last = [
        NextStep(
            text=f"If the {part} turns out to be affected, confirm whether it has run in both Group 1 and Group 2 engines "
            f"before using its limits. The engine record doesn't say. If it has, {rule}",
            citations=[source],
        )
        for part in possible
    ]
    return [*first, *(NextStep(text=text) for text in assessment.engineer_review), *last]


async def research(state: State) -> dict:
    """Run the agent, then check its report before the engineer sees it."""
    targets = state["ad_ids"]
    under_review = [d for d in current_directives(ASSESSMENT_DATE) if d["ad_id"] in targets]
    supplied = [starting_evidence(d["ad_id"], state["engine"]["record"]) for d in under_review]
    context = {
        "question": state["question"],
        "assessment_date": ASSESSMENT_DATE,
        "engine_configuration": state["engine"]["record"],
        "table_references": state["engine"]["table_references"],
        "directives_under_review": [{k: d[k] for k in ("ad_id", "topic", "effective_date")} for d in under_review],
        "starting_evidence": supplied,
        **({"powder_date_checks": powder_date_checks(state["engine"]["record"])} if POWDER_AD in targets else {}),
        "replaced_directives": state["replaced"],
        "public_check_required": state["public_check"],
        "recent_conversation_not_evidence": state.get("turns", []),
    }
    assessment, messages = await run_research(context)
    evidence, checks, errors, limit_reached = read_tool_results(messages)
    evidence |= {(s["ad_id"], evidence_id) for s in supplied for evidence_id in s["evidence_ids"]}

    problems = find_problems(assessment, targets, evidence) + errors
    problems += check_powder_exclusion(assessment, state["engine"]["record"])
    if state["public_check"]:
        problems += check_public_verification(checks, targets, state["replaced"])

    steps = next_steps(assessment, state["engine"]["record"])
    cited = [c for item in [*assessment.findings, *assessment.replacements, *steps] for c in item.citations]
    unique = dict.fromkeys((c.ad_id, c.evidence_id) for c in cited)
    sources = [text for pair in unique if (text := published_wording(*pair))]

    labels = "; ".join(f"AD {f.ad_id}: {f.label}" for f in assessment.findings)
    record = state["engine"]["record"]
    report = reply(
        "incomplete" if problems else "complete",
        assessment.direct_answer,
        assessment=assessment,
        engine_id=record["engine_id"],
        configuration_id=record["configuration_id"],
        directives_checked=targets,
        scope=scope_note(targets),
        next_steps=steps,
        problems=problems,
        notes=[*([LIMIT_NOTE] if limit_reached else []), *one_sided_procedures(assessment)],
        public_checks=checks,
        sources=sources,
        tool_calls=["get_engine_configuration", *(m.name for m in messages if m.status != "error")],
    )
    return {"report": report.model_dump(), "turns": remember(state, f"{record['configuration_id']}: {labels}")}


def build_workflow():
    """Connect the steps. The checkpointer keeps each session's state under its thread_id."""
    graph = StateGraph(State)
    graph.add_node("understand", understand)
    graph.add_node("load_engine", load_engine)
    graph.add_node("research", research)
    graph.add_edge(START, "understand")
    graph.add_conditional_edges("understand", lambda s: END if s.get("report") else "load_engine", ["load_engine", END])
    graph.add_conditional_edges("load_engine", lambda s: END if s.get("report") else "research", ["research", END])
    graph.add_edge("research", END)
    return graph.compile(checkpointer=InMemorySaver(), name="ad_scout")


WORKFLOW = build_workflow()


async def ask(question: str, session_id: str, *, selection: dict | None = None, callbacks: list | None = None,
              metadata: dict | None = None, run_id: uuid.UUID | None = None) -> Report:
    """Answer one question. Always return a report, even if a service fails or time runs out.

    selection is the engine picker on the page: engine_id and as_of, or None for each if no engine is chosen.
    It replaces the session's engine, and an engine named in the question still wins over it. Without a
    selection, the session keeps the engine it had.
    The evaluation runner passes callbacks, metadata and a run ID to measure and find each trace.
    """
    started = time.monotonic()
    config = {
        "configurable": {"thread_id": session_id},
        "metadata": {"session_id": session_id, **(metadata or {})},
        "callbacks": callbacks or [],
        "run_id": run_id,
    }
    try:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            state = await WORKFLOW.ainvoke({**(selection or {}), "question": question, "report": None}, config)
        report = Report.model_validate(state["report"])
    except TimeoutError:
        report = reply("failed", f"I ran out of time after {TIMEOUT_SECONDS} seconds. No finding was made. Please try again.")
    except (OpenAIError, json.JSONDecodeError) as error:
        report = reply("failed", f"A model service error stopped the review ({type(error).__name__}). No finding was made.")
    report.seconds = round(time.monotonic() - started, 1)
    return report
