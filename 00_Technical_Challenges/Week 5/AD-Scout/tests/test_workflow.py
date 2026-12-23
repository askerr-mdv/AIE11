"""Offline checks for routing, memory and report checks. The model is replaced with fixed replies."""

import asyncio
import json

import pytest
from langchain_core.messages import ToolMessage

from agent_app import workflow
from agent_app.research import find_problems, read_tool_results
from agent_app.schemas import Assessment, Citation, Finding, PublicCheck, RequestDetails


def request(kind="research", engine=None, time=None, scope="collection", ads=(), public=False):
    return RequestDetails(
        request_type=kind, engine_id=engine, record_time=time, scope=scope, ad_ids=list(ads),
        public_check=public, clarifying_question=None,
    )


def assessment(ad_ids, evidence_id="(c)", label="Does not apply"):
    findings = [
        Finding(ad_id=a, label=label, rationale="r", engine_facts=[], actions_and_timing=[], missing_evidence=[],
                citations=[Citation(ad_id=a, evidence_id=evidence_id, supports="s")])
        for a in ad_ids
    ]
    return Assessment(direct_answer="answer", findings=findings, replacements=[], engineer_review=[])


def passages(ad_ids):
    found = [{"ad_id": a, "evidence_ids": ["(c)"]} for a in ad_ids]
    return ToolMessage(json.dumps({"passages": found}), name="search_directives", tool_call_id="1")


@pytest.fixture
def run(monkeypatch):
    """Run questions in one session and record what the agent was given."""
    contexts = []

    async def fake_research(context):
        contexts.append(context)
        ads = [d["ad_id"] for d in context["directives_under_review"]]
        return assessment(ads), [passages(ads)]

    # Set here, before go() runs, so a test can replace it.
    monkeypatch.setattr(workflow, "run_research", fake_research)

    def go(*requests):
        replies = iter(requests)

        async def fake_read(question, session):
            return next(replies)

        async def session():
            return [await workflow.ask("q", "s") for _ in requests]

        monkeypatch.setattr(workflow, "read_request", fake_read)
        monkeypatch.setattr(workflow, "WORKFLOW", workflow.build_workflow())
        return asyncio.run(session()), contexts

    return go


def test_prohibited_request_stops_before_any_tool(run):
    [report], contexts = run(request("prohibited", engine="ENG-001"))
    assert report.status == "refused" and report.tool_calls == [] and contexts == []


def test_collection_request_reviews_every_current_directive(run):
    [report], _ = run(request(engine="ENG-002"))
    assert report.status == "complete" and report.directives_checked == ["2023-20-11", "2024-05-11", "2025-26-04"]


def test_old_directive_leads_to_its_replacement(run):
    [report], [context] = run(request(engine="ENG-002", scope="named", ads=["2022-19-15"]))
    assert report.directives_checked == ["2024-05-11"]
    assert context["replaced_directives"] == [{"old_ad_id": "2022-19-15", "current_ad_id": "2024-05-11"}]


def test_memory_keeps_the_directive_and_refreshes_the_hardware(run):
    reports, contexts = run(
        request(engine="ENG-005", time="08:00", scope="named", ads=["2023-20-11"]),
        request(time="11:00", scope="same_as_before"),
        request(engine="ENG-001", scope="same_as_before"),
    )
    assert [r.configuration_id for r in reports] == ["ENG-005-v1", "ENG-005-v2", "ENG-001-v1"]
    assert all(r.directives_checked == ["2023-20-11"] for r in reports)
    assert "SYN-500" not in json.dumps(contexts[2])


def test_missing_engine_asks_a_question(run):
    [report], contexts = run(request())
    assert report.status == "clarification" and contexts == []


def test_unfinished_public_check_is_disclosed(run):
    [report], _ = run(request(engine="ENG-001", scope="named", ads=["2023-16-07"], public=True))
    assert report.status == "incomplete" and "outside check" in report.problems[0]


def test_public_check_must_confirm_the_requested_replacement():
    def check(status="ok", replaced_by="2024-05-11", published=False):
        return PublicCheck(ad_id="2023-16-07", status=status, retrieved_at="t", source_urls=[],
                           replaced_by=replaced_by, requested_ad_published=published)

    replaced = [{"old_ad_id": "2023-16-07", "current_ad_id": "2024-05-11"}]
    targets = ["2024-05-11"]
    assert workflow.check_public_verification([check()], targets, replaced) == []
    for wrong in (check(replaced_by="2025-26-04"), check(replaced_by=None, published=True), check(status="not_confirmed")):
        assert workflow.check_public_verification([wrong], targets, replaced)
    assert workflow.check_public_verification([], targets, [])


def test_search_limit_is_a_note_not_a_failure(run, monkeypatch):
    async def research_at_limit(context):
        ads = [d["ad_id"] for d in context["directives_under_review"]]
        blocked = ToolMessage("Tool call limit exceeded. Do not make additional tool calls.",
                              name="search_directives", tool_call_id="2", status="error")
        return assessment(ads), [passages(ads), blocked]

    monkeypatch.setattr(workflow, "run_research", research_at_limit)
    [report], _ = run(request(engine="ENG-002"))
    assert report.status == "complete" and report.problems == []
    assert report.notes == [workflow.LIMIT_NOTE] and report.tool_calls == ["get_engine_configuration", "search_directives"]


def test_search_limit_still_fails_when_evidence_is_missing(run, monkeypatch):
    async def research_missing_a_finding(context):
        blocked = ToolMessage("Tool call limit exceeded.", name="search_directives", tool_call_id="2", status="error")
        return assessment(["2023-20-11"]), [passages(["2023-20-11"]), blocked]

    monkeypatch.setattr(workflow, "run_research", research_missing_a_finding)
    [report], _ = run(request(engine="ENG-004"))
    assert report.status == "incomplete" and report.notes == [workflow.LIMIT_NOTE]


def test_timeout_makes_no_finding(run, monkeypatch):
    monkeypatch.setattr(workflow, "TIMEOUT_SECONDS", 0)
    [report], _ = run(request(engine="ENG-004"))
    assert report.status == "failed" and report.assessment is None


def test_report_check_catches_missing_findings_and_unretrieved_citations():
    evidence, _, _, _ = read_tool_results([passages(["2023-20-11"])])
    problems = find_problems(assessment(["2023-20-11"], "(z)", "Applies"), ["2023-20-11", "2024-05-11"], evidence)
    assert any("2024-05-11 has 0 findings" in p for p in problems)
    assert any("(z) was not retrieved" in p for p in problems)
    assert any("no required action" in p for p in problems)


def test_a_wrong_powder_exclusion_is_never_marked_complete(run):
    """ENG-010 has one hub with 2018 powder. The fake agent wrongly rules the directive out."""
    [wrong], _ = run(request(engine="ENG-010", scope="named", ads=["2024-05-11"]))
    assert wrong.status == "incomplete" and "HPT_HUB2" in wrong.problems[0]
    [right], _ = run(request(engine="ENG-002", scope="named", ads=["2024-05-11"]))  # every part is excluded
    assert right.status == "complete" and right.problems == []
