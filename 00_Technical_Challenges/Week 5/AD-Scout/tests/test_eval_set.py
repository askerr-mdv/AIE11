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
