"""Offline checks for the steps shown while a review runs."""

import asyncio
import json
from types import SimpleNamespace

import pytest

from agent_app.progress import Progress
from agent_app.schemas import Assessment, Citation, Finding, PublicCheck, Report
from agent_app.workflow import LIMIT_NOTE

RECORD = {"engine": {"record": {"engine_id": "ENG-005", "configuration_id": "ENG-005-v2"}}}
REPORT = json.dumps({
    "direct_answer": "Both apply.",
    "findings": [{"ad_id": "2023-20-11", "label": "Applies"}, {"ad_id": "2024-05-11", "label": "Applies"}],
    "replacements": [{"old_ad_id": "2022-19-15", "current_ad_id": "2024-05-11"}],
    "engineer_review": ["Check the record."],
})


async def write(progress, text):
    """Send text in small pieces that split the AD numbers, as the model does."""
    for i in range(0, len(text), 7):
        await progress.on_llm_new_token("", chunk=SimpleNamespace(message=SimpleNamespace(text=text[i : i + 7])))


async def search(progress, name="search_directives"):
    await progress.on_tool_start({"name": name}, "", inputs={"ad_id": "2024-05-11"})


def shown(seen):
    return [(s["stage"], s["detail"], s["state"]) for s in seen]


def test_a_review_reports_each_step_as_it_happens():
    seen = []
    progress = Progress(seen.append)

    async def review():
        await progress.on_chain_start({}, {}, name="understand")
        await progress.on_chain_start({}, {"engine_id": "ENG-005", "ad_ids": ["2023-20-11", "2024-05-11"]}, name="load_engine")
        await progress.on_chain_start({}, RECORD, name="research")
        await progress.on_chain_start({}, {}, run_id=1, name="ad_scout_research")
        await progress.on_tool_start({"name": "get_engine_configuration"}, "")  # not a search
        await search(progress)
        await search(progress, "search_public_sources")
        await write(progress, "")  # a search request carries no text
        await write(progress, REPORT)
        await progress.on_chain_end({}, run_id=2)  # some other step ended
        await progress.on_chain_end({}, run_id=1)

    asyncio.run(review())
    assert shown(seen) == [
        ("scope", "", "active"),
        ("scope", "2 directives", "active"),
        ("engine", "ENG-005", "active"),
        ("engine", "ENG-005 · v2", "active"),
        ("search", "", "active"),
        ("search", "1 search", "active"),
        ("search", "1 search · 1 Federal Register check", "active"),
        ("assess", "Summary", "active"),
        ("assess", "AD 2023-20-11 · 1 of 2", "active"),
        ("assess", "AD 2024-05-11 · 2 of 2", "active"),
        ("assess", "What to review", "active"),
        ("check", "", "active"),
    ]


def test_going_back_to_search_restarts_the_assessing_step():
    seen = []
    progress = Progress(seen.append)

    async def review():
        await search(progress)
        await write(progress, REPORT[:20])
        await search(progress)
        await write(progress, REPORT[:20])

    asyncio.run(review())
    assert shown(seen) == [
        ("search", "1 search", "active"), ("assess", "Summary", "active"),
        ("search", "2 searches", "active"), ("assess", "Summary", "active"),
    ]


def ending(report, searches=2):
    seen = []
    progress = Progress(seen.append)

    async def review():
        for _ in range(searches):
            await search(progress)

    asyncio.run(review())
    seen.clear()
    progress.finish(report)
    return shown(seen)


def report(status, **details):
    cite = Citation(ad_id="2024-05-11", evidence_id="(c)", supports="s")
    finding = Finding(ad_id="2024-05-11", label="Applies", rationale="r", engine_facts=[], actions_and_timing=["a"], missing_evidence=[], citations=[cite, cite])
    answer = Assessment(direct_answer="a", findings=[finding], replacements=[], engineer_review=[])
    return Report(status=status, message="m", assessment_date="2026-02-17", **{"assessment": answer, **details})


CHECK_FAILED = PublicCheck(ad_id="2024-05-11", status="failed", retrieved_at="2026-12-24T05:43:37+00:00", source_urls=[])
ASSESSED = ("assess", "1 finding", "done")
ROUTINE = ("search", "2 searches · Federal Register not checked", "done")
VERIFIED = PublicCheck(ad_id="2024-05-11", status="ok", retrieved_at="2026-12-24T05:43:37+00:00", source_urls=[])


@pytest.mark.parametrize(("finished", "expected"), [
    (report("complete"), [ROUTINE, ASSESSED, ("check", "2 citations", "done")]),
    (report("complete", public_checks=[VERIFIED]), [("search", "2 searches", "done"), ASSESSED, ("check", "2 citations", "done")]),
    (report("complete", notes=[LIMIT_NOTE]), [("search", "Search limit reached", "warning"), ASSESSED, ("check", "2 citations", "done")]),
    (report("complete", notes=["Confirm the right procedure."]),
     [ROUTINE, ASSESSED, ("check", "Procedure to confirm", "warning")]),
    (report("incomplete", problems=["The outside check you asked for didn't confirm it."], public_checks=[CHECK_FAILED]),
     [("search", "Outside check not verified", "warning"), ASSESSED, ("check", "2 citations", "done")]),
    (report("incomplete", problems=["The outside check you asked for didn't confirm it."]),  # the agent never looked
     [("search", "Outside check not verified", "warning"), ASSESSED, ("check", "2 citations", "done")]),
    (report("incomplete", problems=["A search_directives call failed: x"]),
     [("search", "A search failed", "warning"), ASSESSED, ("check", "2 citations", "done")]),
    (report("incomplete", problems=["The cited paragraph wasn't retrieved."]),
     [ROUTINE, ASSESSED, ("check", "1 issue", "warning")]),
    (report("failed", assessment=None), [("search", "Stopped here", "failed")]),
    (report("refused", assessment=None), []),
])
def test_the_finished_report_marks_where_it_fell_short(finished, expected):
    assert ending(finished) == expected


def test_the_real_problem_messages_land_on_the_search_step():
    """finish() recognizes these messages by how they start, so a rewording must fail here."""
    from agent_app.research import read_tool_results
    from agent_app.workflow import check_public_verification
    from langchain_core.messages import ToolMessage

    broken = ToolMessage("timed out", name="search_directives", tool_call_id="1", status="error")
    messages = [
        *read_tool_results([broken])[2],
        *check_public_verification([], ["2024-05-11"], []),
        *check_public_verification([], ["2024-05-11"], [{"old_ad_id": "2022-19-15", "current_ad_id": "2024-05-11"}]),
    ]
    assert len(messages) == 3
    for message in messages:
        assert ending(report("incomplete", problems=[message]))[0][2] == "warning"
