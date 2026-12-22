"""Offline checks for the web service. The workflow is replaced with a fixed reply."""

import pytest
from fastapi.testclient import TestClient

from agent_app import api, workflow
from agent_app.records import published_wording


@pytest.fixture
def client(monkeypatch):
    seen = []

    async def fake_ask(question, session_id):
        seen.append((question, session_id))
        return workflow.reply("refused", "No")

    monkeypatch.setattr(api, "get_index", lambda: None)
    monkeypatch.setattr(workflow, "ask", fake_ask)
    api.sessions.clear()
    api.recent_questions.clear()
    with TestClient(api.app) as test_client:
        test_client.seen = seen
        yield test_client


def test_follow_up_stays_in_the_same_session(client):
    first = client.post("/api/ask", json={"question": "one"}).json()
    second = client.post("/api/ask", json={"question": "two", "session_id": first["session_id"]}).json()
    assert second["session_id"] == first["session_id"] and not second["session_restarted"]


def test_browsers_get_separate_sessions(client):
    ids = {client.post("/api/ask", json={"question": "hi"}).json()["session_id"] for _ in range(2)}
    assert len(ids) == 2


def test_unknown_session_is_replaced_and_disclosed(client):
    answer = client.post("/api/ask", json={"question": "hi", "session_id": "made-up"}).json()
    assert answer["session_restarted"] and answer["session_id"] != "made-up"


def test_bad_questions_never_reach_the_model(client):
    for question in ("", "   ", "x" * 1001):
        assert client.post("/api/ask", json={"question": question}).status_code == 422
    assert client.seen == []


def test_hourly_limit_stops_paid_calls(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_QUESTIONS_PER_HOUR", 1)
    assert client.post("/api/ask", json={"question": "one"}).status_code == 200
    assert client.post("/api/ask", json={"question": "two"}).status_code == 429
    assert len(client.seen) == 1


def test_private_files_are_not_served(client):
    assert client.get("/").status_code == 200
    for path in ("/static/../.env", "/static/%2e%2e/.env", "/static/%2e%2e/eval_seed.jsonl", "/.env", "/eval_seed.jsonl"):
        assert client.get(path).status_code == 404
    assert "expected_findings" not in client.get("/api/collection").text


def test_citation_wording_is_exact():
    assert published_wording("2025-26-04", "(i)")["wording"].startswith("(i) For the purpose of this AD, an ``engine shop visit''")
    row = published_wording("2024-05-11", "T3:30G4407:G2")["wording"]
    assert "Group 2" not in row and "Engine group: 2; Part name: HPC IBR-7" in row
    assert len(published_wording("2024-05-11", "(c)(1)")["wording"].split("\n")) == 6
    assert published_wording("2024-05-11", "(z)") is None


def test_collection_keeps_history_separate_from_research_targets(client):
    collection = client.get("/api/collection").json()
    current = {rule["ad_id"]: rule for rule in collection["directives"]}
    history = {rule["ad_id"]: rule for rule in collection["history"]}
    assert len(current) == 3 and len(history) == 2
    assert not current.keys() & history.keys()
    assert history["2023-16-07"]["superseded_by"] == "2024-05-11"
    for ad_id, rule in current.items():
        assert rule["applicability"] == published_wording(ad_id, "(c)")
        assert rule["applicability"]["wording"]


def test_engine_picker_gets_both_record_times(client):
    records = client.get("/api/collection").json()["engine_records"]
    times = {r["configuration_id"]: r["recorded_at"][11:16] for r in records if r["engine_id"] == "ENG-005"}
    assert times == {"ENG-005-v1": "08:00", "ENG-005-v2": "11:00"}
    assert all(r["engine_serial_number"].startswith("SYN-") for r in records)
