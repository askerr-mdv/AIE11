"""Offline checks for routing, memory and report checks. The model is replaced with fixed replies."""

import asyncio
import json
from functools import partial

import pytest
from langchain_core.messages import ToolMessage

from agent_app import workflow
from agent_app.research import add_ad_numbers, find_problems, one_sided_procedures, read_tool_results
from agent_app.schemas import Assessment, Citation, DraftAssessment, Finding, PublicCheck, RequestDetails


def request(kind="research", engine=None, time=None, scope="collection", ads=(), public=False, record=None):
    return RequestDetails(
        request_type=kind, engine_id=engine, record_time=time, scope=scope, ad_ids=list(ads),
        public_check=public, clarifying_question=None, record=record,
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


@pytest.mark.parametrize(("selection", "named", "expected"), [
    ({"engine_id": "ENG-005", "as_of": "2026-02-17T08:00:00-05:00"}, None, "ENG-005-v1"),  # the picker's record
    ({"engine_id": "ENG-005", "as_of": None}, None, "ENG-005-v2"),  # the newest record
    ({"engine_id": "ENG-013", "as_of": None}, "ENG-002", "ENG-002-v1"),  # the question wins
    ({"engine_id": None, "as_of": None}, "ENG-002", "ENG-002-v1"),  # nothing chosen, engine named
    ({"engine_id": None, "as_of": None}, None, None),  # nothing chosen, nothing named: ask
])
def test_the_picker_fills_in_only_when_no_engine_is_named(run, monkeypatch, selection, named, expected):
    monkeypatch.setattr(workflow, "ask", partial(workflow.ask, selection=selection))
    [report], _ = run(request(engine=named))
    assert report.configuration_id == expected
    if expected is None:
        assert report.status == "clarification" and "Which engine" in report.message


def test_clearing_the_picker_drops_the_session_engine(run, monkeypatch):
    """An empty picker must not hide an engine remembered from earlier."""
    real, choices = workflow.ask, iter([None, {"engine_id": None, "as_of": None}])
    monkeypatch.setattr(workflow, "ask", lambda *args: real(*args, selection=next(choices)))
    [first, second], _ = run(request(engine="ENG-004"), request())
    assert first.engine_id == "ENG-004" and second.status == "clarification"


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


def draft(findings, replacements=()):
    """What the model returns: citations with a paragraph ID but no AD number."""
    def cite(*ids):
        return [{"id": i, "supports": f"supports {i}"} for i in ids]

    return DraftAssessment.model_validate({
        "direct_answer": "answer", "engineer_review": [],
        "findings": [{"ad_id": ad, "label": "Applies", "rationale": "r", "engine_facts": [], "actions_and_timing": ["a"],
                      "missing_evidence": [], "citations": cite(*ids)} for ad, *ids in findings],
        "replacements": [{"old_ad_id": old, "current_ad_id": new, "effective_date": "2024-04-23", "citations": cite(*ids)}
                         for old, new, *ids in replacements],
    })


def test_each_short_citation_gets_the_ad_number_of_its_own_finding():
    """Two directives both have a paragraph (c), so the finding must decide which one is meant."""
    full = add_ad_numbers(draft([("2023-20-11", "(c)"), ("2024-05-11", "(c)", "T3:30G4407:G2")], [("2022-19-15", "2024-05-11", "(b)(1)")]))
    cited = [[(c.ad_id, c.evidence_id, c.supports) for c in f.citations] for f in full.findings]
    assert cited == [
        [("2023-20-11", "(c)", "supports (c)")],
        [("2024-05-11", "(c)", "supports (c)"), ("2024-05-11", "T3:30G4407:G2", "supports T3:30G4407:G2")],
    ]
    # A replacement is proven by the current directive, not the old one.
    assert [(c.ad_id, c.evidence_id) for c in full.replacements[0].citations] == [("2024-05-11", "(b)(1)")]


def test_a_paragraph_from_another_directive_is_still_caught():
    """(h)(5) was retrieved for AD 2024-05-11 only, so AD 2023-20-11 can't cite it."""
    full = add_ad_numbers(draft([("2023-20-11", "(h)(5)")]))
    problems = find_problems(full, ["2023-20-11"], {("2024-05-11", "(h)(5)")})
    assert problems == ["The cited paragraph AD 2023-20-11 (h)(5) was not retrieved in this review."]


def test_the_model_is_not_asked_for_an_ad_number_in_each_citation():
    assert set(DraftAssessment.model_json_schema()["$defs"]["ShortCitation"]["properties"]) == {"id", "supports"}


@pytest.mark.parametrize(("action", "flagged"), [
    ("Inspect per paragraph 4.E.(1) or 4.E.(2), as applicable.", False),
    ("Inspect per 4.E.(1) or (2).", False),
    ("Inspect per 1.D.(7)(a)/(b).", False),
    ("Use paragraph 9.A. or 9.B., as applicable.", False),
    ("Use paragraphs 9.C and 9.D.", False),
    ("Inspect at every HPC engine shop visit.", False),
    ("Inspect per paragraph 4.E.(2) for the IBR-8.", True),
    ("Use 4.E.(1) for the IBR-7 and 4.E.(2) for the IBR-8.", True),  # the directive doesn't match them up
    ("Inspect per 1.D.(7)(b).", True),
    ("Use paragraph 9.A.", True),
    ("Inspect per 4.E.(1) or 4.E.(2). For this part, use 4.E.(2).", True),
])
def test_naming_one_of_two_procedures_is_caught(action, flagged):
    answer = assessment(["2024-05-11"], label="Applies")
    answer.findings[0].actions_and_timing = [action]
    assert bool(one_sided_procedures(answer)) == flagged


def test_a_one_sided_procedure_warns_the_engineer(run, monkeypatch):
    async def picks_one(context):
        answer = assessment(["2024-05-11"], label="Applies")
        answer.findings[0].actions_and_timing = ["Inspect per paragraph 4.E.(2)."]
        return answer, [passages(["2024-05-11"])]

    monkeypatch.setattr(workflow, "run_research", picks_one)
    [report], _ = run(request(engine="ENG-004", scope="named", ads=["2024-05-11"]))
    assert report.status == "complete" and "4.E.(1) or 4.E.(2)" in report.notes[0]


def test_a_wrong_powder_exclusion_is_never_marked_complete(run):
    """ENG-010 has one hub with 2018 powder. The fake agent wrongly rules the directive out."""
    [wrong], _ = run(request(engine="ENG-010", scope="named", ads=["2024-05-11"]))
    assert wrong.status == "incomplete" and "HPT_HUB2" in wrong.problems[0]
    [right], _ = run(request(engine="ENG-002", scope="named", ads=["2024-05-11"]))  # every part is excluded
    assert right.status == "complete" and right.problems == []


@pytest.mark.parametrize(("engine", "status"), [
    ("ENG-010", "incomplete"),  # one hub has a recorded date inside the affected range, so the AD applies
    ("ENG-013", "complete"),  # the rotor has no recorded date, so Unresolved is a fair answer
])
def test_unresolved_is_stopped_only_when_a_recorded_date_settles_it(run, monkeypatch, engine, status):
    async def unsure(context):
        answer = assessment(["2024-05-11"], label="Unresolved")
        answer.findings[0].missing_evidence = ["serial number check"]
        return answer, [passages(["2024-05-11"])]

    monkeypatch.setattr(workflow, "run_research", unsure)
    [report], _ = run(request(engine=engine, scope="named", ads=["2024-05-11"]))
    assert report.status == status


def test_scope_names_only_what_was_reviewed():
    assert workflow.scope_note(["2024-05-11"]) == "Only AD 2024-05-11 was reviewed. Other FAA directives may apply."
    everything = workflow.scope_note(["2023-20-11", "2024-05-11", "2025-26-04"])
    assert everything == "Only the three directives below were reviewed. Other FAA directives may apply."


def test_every_review_carries_its_scope(run):
    [report], _ = run(request(engine="ENG-002", scope="named", ads=["2024-05-11"]))
    assert report.message == "answer" and "2024-05-11" in report.scope


MODEL_STEP = "Check the serial number."


@pytest.fixture
def run_powder(run, monkeypatch):
    """Review AD 2024-05-11 for one engine, with the finding a real review gives."""
    def go(engine, label):
        async def reviewed(context):
            answer = assessment(["2024-05-11"], label=label)
            answer.findings[0].actions_and_timing = ["Inspect it."] if label == "Applies" else []
            answer.findings[0].missing_evidence = ["Table check."] if label == "Unresolved" else []
            answer.engineer_review = [MODEL_STEP]
            return answer, [passages(["2024-05-11"])]

        monkeypatch.setattr(workflow, "run_research", reviewed)
        [report], _ = run(request(engine=engine, scope="named", ads=["2024-05-11"]))
        assert report.status == "complete" and not report.notes
        for step in report.next_steps:  # a step Python adds must bring its FAA wording
            assert (step.text == MODEL_STEP) == (not step.citations)
            for cited in step.citations:
                assert any(s.evidence_id == cited.evidence_id == "(h)(5)" and "Group 1 and Group 2" in s.wording for s in report.sources)
        return [step.text for step in report.next_steps]

    return go


@pytest.mark.parametrize(("engine", "part"), [
    ("ENG-007", "high-pressure compressor 8th-stage rotor"),
    ("ENG-008", "high-pressure turbine 1st-stage hub"),
    ("ENG-010", "high-pressure turbine 2nd-stage hub"),
])
def test_missing_operating_history_comes_first_for_a_covered_part(run_powder, engine, part):
    added, last = run_powder(engine, "Applies")
    assert added.startswith(f"Confirm whether the {part} has run in both") and last == MODEL_STEP


def test_missing_operating_history_comes_last_for_an_unresolved_part(run_powder):
    first, added = run_powder("ENG-013", "Unresolved")
    assert first == MODEL_STEP and added.startswith("If the high-pressure compressor 7th-stage rotor turns out to be affected")


@pytest.mark.parametrize(("engine", "label"), [
    ("ENG-004", "Applies"),  # its record gives the operating history
    ("ENG-012", "Applies"),  # rear hub 30G4008 has the same deadline in both groups
    ("ENG-003", "Unresolved"),  # the same hub, not settled yet
    ("ENG-009", "Unresolved"),
    ("ENG-002", "Does not apply"),
])
def test_operating_history_is_asked_for_only_when_it_matters(run_powder, engine, label):
    assert run_powder(engine, label) == [MODEL_STEP]


def test_another_directive_never_asks_for_operating_history(run):
    [report], _ = run(request(engine="ENG-008", scope="named", ads=["2025-26-04"]))
    assert report.next_steps == []


V1 = {"engine_id": "ENG-005", "as_of": "2026-02-17T08:00:00-05:00"}


@pytest.mark.parametrize(("asked", "expected"), [
    ({}, "ENG-005-v1"),  # no record asked for: the picked one stays
    ({"engine": "ENG-005"}, "ENG-005-v1"),
    ({"record": "ENG-005-v2"}, "ENG-005-v2"),
    ({"engine": "ENG-005", "record": "ENG-005-v2"}, "ENG-005-v2"),
    ({"time": "11:00"}, "ENG-005-v2"),
    ({"engine": "ENG-007"}, "ENG-007-v1"),
])
def test_the_picked_record_stays_unless_the_question_asks_for_another(run, monkeypatch, asked, expected):
    monkeypatch.setattr(workflow, "ask", partial(workflow.ask, selection=V1))
    [report], _ = run(request(**asked))
    assert report.configuration_id == expected


@pytest.mark.parametrize(("asked", "message"), [
    ({"record": "ENG-005-v7"}, "There is no record named ENG-005-v7."),
    ({"engine": "ENG-007", "record": "ENG-007-v2"}, "ENG-007 has ENG-007-v1 from 08:00. Should I use that one?"),
    ({"engine": "ENG-007", "record": "ENG-005-v1"}, "ENG-005-v1 isn't a record of ENG-007."),
])
def test_a_missing_record_gets_a_question_and_never_a_swap(run, monkeypatch, asked, message):
    monkeypatch.setattr(workflow, "ask", partial(workflow.ask, selection=V1))
    [report], _ = run(request(**asked))
    assert report.status == "clarification" and report.configuration_id is None and message in report.message


def test_a_missing_record_question_lists_the_real_ones(run):
    [report], _ = run(request(record="ENG-005-v7", engine="ENG-005"))
    assert report.message == ("There is no record named ENG-005-v7. ENG-005 has ENG-005-v1 from 08:00 and ENG-005-v2 "
                              "from 11:00. Which one should I use?")


def test_a_refusal_reports_the_record_it_named_and_changes_nothing(run):
    """The page keeps the picked record. It uses requested_record only when the question names another engine."""
    refusal = request("prohibited", engine="ENG-005", record="ENG-005-v1")
    [first, refused, after], _ = run(request(engine="ENG-005", time="11:00"), refusal, request())
    assert refused.status == "refused" and refused.configuration_id is None and refused.requested_record == "ENG-005-v1"
    assert first.configuration_id == after.configuration_id == "ENG-005-v2"
