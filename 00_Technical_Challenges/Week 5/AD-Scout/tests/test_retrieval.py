"""Offline checks for the passages and search index. No API key needed."""

import json

import pytest

from agent_app.config import INVENTORY_PATH, PASSAGES_PATH, RAW_DIR
from agent_app.search import DirectiveIndex, words
from evaluation import check_evidence
from evaluation.run_probes import recall
from ingestion.passages import build_passages

PASSAGES = json.loads(PASSAGES_PATH.read_text(encoding="utf-8"))["passages"]
BY_ID = {p["passage_id"]: p for p in PASSAGES}


def test_saved_passages_match_the_source_text():
    current = [d for d in json.loads(INVENTORY_PATH.read_text())["directives"] if d["status"] == "current"]
    rebuilt = [p for d in current for p in build_passages(d, (RAW_DIR / f"{d['ad_id']}.htm").read_text(encoding="utf-8"))]
    assert rebuilt == PASSAGES


def test_passages_cover_the_answer_key():
    assert check_evidence.main() == 0


def test_table_row_keeps_its_complete_deadline():
    row = next(p for p in PASSAGES if "T3:30G4407:G2" in p["evidence_ids"])
    assert "Engine group: 2; Part name: HPC IBR-7; Part No.: 30G2307 or 30G4407" in row["text"]
    assert "5,000 CSN or within 100 FCs after the effective date of this AD, whichever occurs later." in row["text"]
    assert "(h)(4) For Group 1 and Group 2 engines" in row["text"]


def test_page_markers_are_removed():
    assert not any("[[Page" in p["text"] for p in PASSAGES)


def test_search_ranks_and_filters_by_directive():
    passages = [BY_ID["2024-05-11:(c)"], BY_ID["2025-26-04:(c)"], BY_ID["2023-20-11:(c)"]]
    index = DirectiveIndex(passages, [[1.0, 0.0], [0.8, 0.6], [0.0, 1.0]], lambda _: [1.0, 0.0])
    assert [hit["ad_id"] for hit in index.search("any")] == ["2024-05-11", "2025-26-04", "2023-20-11"]
    assert [hit["ad_id"] for hit in index.search("any", ad_id="2023-20-11")] == ["2023-20-11"]


def test_exact_part_number_beats_similar_meaning():
    passages = [BY_ID["2024-05-11:T3:30G5608:G2"], BY_ID["2024-05-11:T2:30G4201:G1:No"], BY_ID["2024-05-11:(h)(5)"]]
    index = DirectiveIndex(passages, [[1.0, 0.0], [0.9, 0.1], [0.8, 0.2]], lambda _: [0.8, 0.2])
    assert index.search("30G5908", by_words=False)[0]["passage_id"] == "2024-05-11:(h)(5)"
    assert index.search("30G5908")[0]["passage_id"] == "2024-05-11:T3:30G5608:G2"


def test_one_table_cannot_fill_the_results():
    rows = [p for p in PASSAGES if p["passage_id"].startswith("2024-05-11:T3:")]
    index = DirectiveIndex([*rows, BY_ID["2024-05-11:(c)"]], [[1.0, 0.0]] * len(rows) + [[0.0, 1.0]], lambda _: [1.0, 0.0])
    assert [h["passage_id"] for h in index.search("replacement")][1:] == ["2024-05-11:(c)"]
    assert len(index.search("replacement", rows_per_table=None)) == 5


def test_words_keep_part_and_paragraph_numbers_whole():
    assert words("P/N 30G4407 under (h)(4), PW1133G-JM") == ["p", "n", "30g4407", "under", "(h)(4)", "pw1133g-jm"]


def test_recall_ignores_the_same_paragraph_in_another_directive():
    hits = [{"ad_id": "2025-26-04", "evidence_ids": ["(c)"]}, {"ad_id": "2024-05-11", "evidence_ids": ["(a)"]}]
    score, missed = recall(["(a)", "(c)"], "2024-05-11", hits)
    assert score == pytest.approx(0.5) and missed == ["(c)"]
