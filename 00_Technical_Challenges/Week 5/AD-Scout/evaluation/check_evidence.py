"""Check that the passages contain every paragraph and table row the answer key needs.

This script reads the answer key. The application never does.

    uv run python -m evaluation.check_evidence
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from agent_app.config import PASSAGES_PATH, PROJECT_ROOT

ANSWER_KEY = PROJECT_ROOT / "baseline" / "v1.0" / "eval_seed.jsonl"
CURRENT_SET = PROJECT_ROOT / "baseline" / "v1.1" / "eval_set.jsonl"


def main(answer_key: Path = CURRENT_SET) -> int:
    passages = json.loads(PASSAGES_PATH.read_text(encoding="utf-8"))["passages"]
    available = {(p["ad_id"], evidence_id) for p in passages for evidence_id in p["evidence_ids"]}

    checked = 0
    missing: list[str] = []
    for line in answer_key.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        for item in case["expected_findings"] + case["expected_history"] + (case["retrieval_probes"] or []):
            # History is proven by the replacement directive, not the old one.
            ad_id = item.get("evidence_ad_id", item["ad_id"])
            for evidence_id in item["required_evidence"]:
                checked += 1
                if (ad_id, evidence_id) not in available:
                    missing.append(f"{case['case_id']}: AD {ad_id} {evidence_id}")

    print(f"{answer_key.parent.name}: {checked - len(missing)} of {checked} evidence references found in the passages")
    for entry in missing:
        print("  missing", entry)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
