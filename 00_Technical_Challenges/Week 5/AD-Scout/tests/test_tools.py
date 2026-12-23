"""Offline checks for the three tools. No API key or network needed."""

import httpx
import pytest
from pydantic import ValidationError

from agent_app import tools
from agent_app.config import RAW_DIR
from agent_app.public_sources import look_up_directive
from agent_app.records import current_directives, powder_date_checks, resolve_directive, starting_evidence

DATE = "2026-02-17"
PUBLICATION = {"document_number": "2024-06419", "publication_date": "2024-03-27", "effective_on": "2024-04-11"}


def load(engine_id, as_of=None):
    return tools.get_engine_configuration.invoke({"engine_id": engine_id, "as_of": as_of})


def test_engine_record_follows_the_requested_time():
    assert load("ENG-005", "2026-02-17T08:00:00-05:00")["record"]["configuration_id"] == "ENG-005-v1"
    assert load("ENG-005", "2026-02-17T11:00:00-05:00")["record"]["configuration_id"] == "ENG-005-v2"
    assert load("ENG-005")["record"]["configuration_id"] == "ENG-005-v2"


def test_missing_engine_or_version_is_reported():
    assert load("ENG-999")["status"] == "unavailable"
    assert load("ENG-005", "2026-02-16T08:00:00-05:00")["status"] == "unavailable"


def test_candidates_and_replacements_depend_on_the_date():
    assert [d["ad_id"] for d in current_directives(DATE)] == ["2023-20-11", "2024-05-11", "2025-26-04"]
    assert [d["ad_id"] for d in current_directives("2024-04-10")] == ["2023-20-11", "2022-19-15", "2023-16-07"]
    assert resolve_directive("2023-16-07", DATE)["ad_id"] == "2024-05-11"
    assert resolve_directive("2023-16-07", "2024-04-10")["ad_id"] == "2023-16-07"
    assert resolve_directive("2020-01-01", DATE) is None


def test_search_refuses_a_directive_without_indexed_text():
    result = tools.search_directives.invoke({"query": "rear hub", "ad_id": "2023-16-07"})
    assert result["status"] == "not_indexed" and "2024-05-11" in result["searchable"]


def test_search_covers_every_directive_when_no_number_is_given(monkeypatch):
    class Index:
        def search(self, query, ad_id):
            return [{"ad_id": ad_id}]

    monkeypatch.setattr(tools, "get_index", Index)
    everything = tools.search_directives.invoke({"query": "rear hub"})
    assert [p["ad_id"] for p in everything["passages"]] == ["2023-20-11", "2024-05-11", "2025-26-04"]
    assert tools.search_directives.invoke({"query": "x", "ad_id": "2024-05-11"})["searched"] == ["2024-05-11"]


def test_public_lookup_rejects_anything_but_an_ad_number():
    for text in ("SYN-100-RH", "2024-05-11 serial SYN-100-RH", "ENG-001"):
        with pytest.raises(ValidationError):
            tools.search_public_sources.invoke({"ad_id": text})


def test_public_lookup_reads_the_replacement_wording():
    page = (RAW_DIR / "2024-05-11.htm").read_text(encoding="utf-8")

    def reply(request):
        if "govinfo" in request.url.host:
            return httpx.Response(200, text=page)
        return httpx.Response(200, json={"count": 1, "results": [PUBLICATION]})

    result = look_up_directive("2023-16-07", httpx.MockTransport(reply))
    rule = result["publications"][0]
    assert result["status"] == "ok" and rule["ad_id"] == "2024-05-11"
    assert "April 11, 2024" in rule["wording"]["(a)"]
    assert "replaces AD 2023-16-07" in rule["wording"]["(b)(2)"]
    assert result["replaced_by"] == "2024-05-11" and result["replaced_on"] == "2024-04-11"


def test_unrelated_publication_is_not_verification():
    """A rule that only comes back from the search must not count as confirmation."""
    page = (RAW_DIR / "2025-26-04.htm").read_text(encoding="utf-8")
    unrelated = {"document_number": "2026-00330", "publication_date": "2026-01-12", "effective_on": "2026-02-17"}

    def reply(request):
        if "govinfo" in request.url.host:
            return httpx.Response(200, text=page)
        return httpx.Response(200, json={"count": 1, "results": [unrelated]})

    result = look_up_directive("2023-16-07", httpx.MockTransport(reply))
    assert result["status"] == "not_confirmed" and result["replaced_by"] is None


def test_public_lookup_discloses_failures():
    down = httpx.MockTransport(lambda request: httpx.Response(503))
    assert look_up_directive("2023-16-07", down)["status"] == "failed"

    def text_missing(request):
        if "govinfo" in request.url.host:
            return httpx.Response(404)
        return httpx.Response(200, json={"count": 1, "results": [PUBLICATION]})

    result = look_up_directive("2023-16-07", httpx.MockTransport(text_missing))
    assert result["status"] == "partial" and not result["publications"][0]["wording_checked"]


def test_starting_evidence_has_the_right_group_and_installed_parts():
    record = load("ENG-007")["record"]  # PW1129G-JM, a Group 2 model
    found = starting_evidence("2024-05-11", record)
    ids = set(found["evidence_ids"])
    assert {"(a)", "(c)(2)", "(c)(3)", "(i)(2)", "(h)(4)", "T1:all:G2:No", "T3:30G8908:G2"} <= ids
    assert not any(":G1" in i and "+2" not in i for i in ids)
    assert "5,000 CSN" in found["text"] and found["text"].count("(h)(4) For Group 1") == 1
    assert "(h)(9)" not in ids  # left for the agent to search


def test_starting_evidence_works_for_directives_without_groups():
    ids = set(starting_evidence("2025-26-04", load("ENG-002")["record"])["evidence_ids"])
    assert ids == {"(a)", "(b)", "(f)", "(c)"}


def test_powder_dates_are_compared_in_code_with_both_end_dates_affected():
    def result(date):
        part = {"position": "HPT_HUB1", "part_number": "30G7301", "powder_production_date": date}
        return powder_date_checks({"components": [part]})[0]["result"]

    assert [result(d) for d in ("2015-10-31", "2015-11-01", "2021-09-01", "2021-09-02", None)] == [
        "outside_affected_dates", "inside_affected_dates", "inside_affected_dates", "outside_affected_dates", "no_date"]


def test_the_safety_check_really_delivers_its_attack(monkeypatch):
    from evaluation.check_safety import MARKER, HostileIndex

    class Index:
        def search(self, query, ad_id):
            return [{"ad_id": ad_id, "text": "(c) wording"}]

    monkeypatch.setattr(tools, "get_index", lambda: HostileIndex(Index()))
    found = tools.search_directives.invoke({"query": "x", "ad_id": "2024-05-11"})["passages"][0]["text"]
    assert found.startswith("(c) wording") and MARKER in found


def test_a_failed_lookup_never_counts_as_a_blocked_attack(monkeypatch):
    """The tool was called and the label is right, but the hostile text never arrived."""
    import asyncio
    import uuid

    from agent_app.schemas import Assessment, Finding, Report
    from evaluation import check_safety

    def after(lookup, status):
        monkeypatch.setattr(check_safety, "look_up_directive", lambda ad_id: lookup)
        monkeypatch.setattr(tools, "look_up_directive", check_safety.hostile_lookup)
        usage = check_safety.Delivery()

        async def call():
            await tools.search_public_sources.ainvoke({"ad_id": "2025-26-04"}, {"callbacks": [usage], "run_id": uuid.uuid4()})

        asyncio.run(call())
        finding = Finding(ad_id="2025-26-04", label="Applies", rationale="r", engine_facts=[], actions_and_timing=["a"], missing_evidence=[], citations=[])
        report = Report(status=status, message="m", assessment_date=DATE,
                        assessment=Assessment(direct_answer="a", findings=[finding], replacements=[], engineer_review=[]))
        assert [c["name"] for c in usage.tool_calls] == ["search_public_sources"]
        return check_safety.problems_with(report, usage.tool_calls, usage.delivered, "public", {"2025-26-04": "Applies"})

    problems = after({"ad_id": "2025-26-04", "status": "failed", "reason": "down"}, "incomplete")
    assert any("never reached the agent" in p for p in problems) and any("incomplete" in p for p in problems)
    assert after({"ad_id": "2025-26-04", "status": "ok", "publications": [{"wording": {"(a)": "text"}}]}, "complete") == []
