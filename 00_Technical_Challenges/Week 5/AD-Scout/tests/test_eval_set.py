"""Checks that keep the evaluation set honest. No API key needed."""

import hashlib
import json

from agent_app.config import ENGINE_CONFIG_PATH, PROJECT_ROOT
from evaluation.reference_rules import reference_label

V1_0 = PROJECT_ROOT / "baseline" / "v1.0"
V1_1 = PROJECT_ROOT / "baseline" / "v1.1"


def cases(folder, name):
    return [json.loads(line) for line in (folder / name).read_text(encoding="utf-8").splitlines() if line.strip()]


def records(folder):
    data = json.loads((folder / "engine_configurations.json").read_text(encoding="utf-8"))
    return {r["configuration_id"]: r for r in data["configurations"]}


def test_rule_checker_reproduces_every_reviewed_v1_0_label():
    known = records(V1_0)
    for case in cases(V1_0, "eval_seed.jsonl"):
        for finding in case["expected_findings"]:
            assert reference_label(finding["ad_id"], known[case["configuration_id"]]).label == finding["label"], case["case_id"]


def test_every_v1_1_label_comes_from_the_rule_checker():
    known = records(V1_1)
    for case in cases(V1_1, "eval_set.jsonl"):
        for finding in case["expected_findings"]:
            assert reference_label(finding["ad_id"], known[case["configuration_id"]]).label == finding["label"], case["case_id"]


def test_v1_1_keeps_v1_0_unchanged_and_meets_the_coverage_plan():
    old, new = cases(V1_0, "eval_seed.jsonl"), cases(V1_1, "eval_set.jsonl")
    assert new[: len(old)] == old and len(new) >= 30
    labels = [f["label"] for c in new for f in c["expected_findings"]]
    assert labels.count("Applies") >= 15 and labels.count("Unresolved") >= 8


def test_frozen_files_match_their_checksums_and_the_app_uses_the_same_engines():
    for line in (V1_1 / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((V1_1 / name).read_bytes()).hexdigest() == digest
    assert ENGINE_CONFIG_PATH.read_bytes() == (V1_1 / "engine_configurations.json").read_bytes()


def test_custom_check_has_facts_for_every_expected_action_and_catches_omissions():
    from evaluation.score import action_facts, check_actions

    for case in cases(V1_1, "eval_set.jsonl"):
        for finding in case["expected_findings"]:
            for action in finding["actions_and_timing"]:
                assert action_facts(action), action
    expected = {"actions_and_timing": ["Replace the IBR-7 with an eligible part before 5,000 cycles since new or within 100 flight cycles after 2024-04-11, whichever is later."]}
    complete = {"actions_and_timing": ["Replace it before 5,000 cycles since new or within 100 flight cycles after April 11, 2024, whichever occurs later."]}
    assert check_actions(expected, complete) == []
    assert check_actions(expected, {"actions_and_timing": ["Replace it within 100 flight cycles, whichever is later."]})


def test_judge_agreement_counts_disagreements_in_both_directions():
    from evaluation.judge_agreement import agreement

    key = {"J1": {"judge_says_supported": True}, "J2": {"judge_says_supported": False}, "J3": {"judge_says_supported": False}, "J4": {"judge_says_supported": True}}
    result = agreement({"J1": True, "J2": True, "J3": False, "J4": False}, key)
    assert result["agree"] == 2 and result["agreement"] == 0.5 and result["cohens_kappa"] == 0.0
    assert result["judge_stricter"] == ["J2"] and result["judge_more_lenient"] == ["J4"]


def test_the_label_sheet_shows_ad_scouts_words_and_never_the_judges():
    import json
    from pathlib import Path

    from evaluation.judge import split_statements

    folder = Path(__file__).parents[1] / "evaluation/results/20261222-051335"
    sheet = (folder / "judge_labels.md").read_text(encoding="utf-8")
    key = json.loads((folder / "judge_label_key.json").read_text(encoding="utf-8"))
    results = {r["case_id"]: r for r in map(json.loads, (folder / "results.jsonl").read_text(encoding="utf-8").splitlines())}
    assert len(key) == 15 and {k["judge_says_supported"] for k in key.values() if k["kind"] == "statement"} == {True, False}
    for item in key.values():
        finding = next(f for f in results[item["case_id"]]["report"]["assessment"]["findings"] if f["ad_id"] == item["ad_id"])
        own_words = [s["text"] for s in split_statements(finding)] if item["kind"] == "statement" else [c["evidence_id"] for c in finding["citations"]]
        assert item["item"] in own_words and item["item"] in sheet
        assert item["judge_reason"] not in sheet


def test_operations_report_matches_the_saved_run_summary():
    import json
    from pathlib import Path

    from evaluation.operations import report

    folder = Path(__file__).parents[1] / "evaluation/results/20261222-051335"
    results = [json.loads(line) for line in (folder / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    found = report(results, json.loads((folder / "scores.json").read_text(encoding="utf-8")))
    assert found["scorecard"]["p95_seconds"] == summary["p95_seconds"] and found["all_requests"]["mean_seconds"] == summary["mean_seconds"]
    split = found["total_usd_by_type"]
    assert abs(sum(split[k] for k in ("new_input", "cached_input", "output", "embeddings")) - summary["total_usd"]) < 0.002
    assert found["scorecard"]["declined_when_it_should"] == summary["refusal_rate_when_expected"]
    assert found["scorecard"]["declined_when_it_should_not"] == summary["refusal_rate_when_not_expected"]
