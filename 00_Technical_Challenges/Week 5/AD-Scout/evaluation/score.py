"""Score a saved evaluation run against the answer key, using code only. No API calls.

    uv run python -m evaluation.score evaluation/results/<run>

Agent behavior: A4 tool use and session handling.
End to end: A1 recall, A2 precision, A6 escalation, zero-tolerance errors and the custom action check.
Retrieval (A3) comes from evaluation/run_probes.py. Citation support comes from evaluation/judge.py.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from agent_app.research import one_sided_procedures
from agent_app.schemas import Assessment
from evaluation.check_evidence import CURRENT_SET

# Custom check for failure type F1, missing required actions. Each expected action is matched to
# the facts an engineer needs from it. The answer passes only if every fact appears in its actions.
CRACK = (r"crack", r"before further flight")
ACTION_FACTS = [
    (r"replace the rear hub .* first HPC \(H-flange\) or HPT \(M-flange\)", [r"\bHPC\b|H-flange|flange H", r"\bHPT\b|M-flange|flange M", r"first"]),
    (r"angled ultrasonic scan inspection of the affected (?:HPC )?IBR", [r"ultrasonic|AUSI", r"HPC|high-pressure compressor|H-flange|flange H", *CRACK, r"reinspect|not required|waiv"]),
    (r"angled ultrasonic scan inspection of the HPT", [r"ultrasonic|AUSI", r"Table 1|[23],800", *CRACK]),
    (r"before (?P<limit>[57]),000 cycles since new", ["{limit},000", r"100 (flight cycles|FCs?)", r"later"]),
    (r"first qualifying shop visit after 2023-11-01", [r"\bH\b|flange H|H-flange", r"transport"]),
    (r"loop cushion clamp", [r"30 days|March 19", r"install"]),
    (r"clevis mount", [r"clevis", r"instead|in lieu|terminat|substitut|satisf|in place of|takes? the place|unless[^.]*clevis[^.]*completed by the clamp deadline"]),
]

# Custom check for plain writing. The first set should never appear. The second must be spelled out in each part of the answer.
NEVER_SHORTEN = r"\b(?:P/N|S/N|ASB|SB|SI|FC|CSN)s?\b"
SPELL_OUT = {
    r"\bHPC\b": "high.pressure compressor",
    r"\bHPT\b": "high.pressure turbine",
    r"\bIBR\b": "integrally bladed rotor",
    r"\bTMS\b": "thermal management system",
    r"\bAUSI\b": "angled? ultrasonic",
}


def unexplained_abbreviations(assessment: dict) -> list[str]:
    """List abbreviations a reader would meet without an explanation, in the direct answer and in each finding."""
    parts = {"direct answer": assessment["direct_answer"], "engineer review": " ".join(assessment["engineer_review"])}
    for f in assessment["findings"]:
        parts[f"AD {f['ad_id']}"] = " ".join([f["rationale"], *f["actions_and_timing"], *f["missing_evidence"]])
        parts[f"AD {f['ad_id']} evidence"] = " ".join([*f["engine_facts"], *(c["supports"] for c in f["citations"])])
    found = []
    for name, text in parts.items():
        found += [f"{short} in {name}" for short in sorted(set(re.findall(NEVER_SHORTEN, text)))]
        if not name.endswith(("review", "evidence")):  # these come after the findings, which have already explained them
            found += [f"{re.search(short, text)[0]} in {name}" for short, full in SPELL_OUT.items()
                      if re.search(short, text) and not re.search(full, text, re.IGNORECASE)]
    return found


# Custom check for the summary. The page already shows these, or they describe AD Scout instead of the engine.
SUMMARY_NOISE = {
    "describes the process": r"\bI (?:screened|searched|reviewed|checked)|\breview (?:covered|used|included)|\b(?:searched|screened)\b|\bcollection\b|\bsupplied\b",
    "repeats the date or configuration": r"\bas of (?:February 17, 2026|2026-02-17)|\bENG-\d{3}-v\d",
    "spells out AD": r"airworthiness directive",
}


def summary_problems(assessment: dict, checked: bool) -> list[str]:
    """List what a summary should have left to the page. `checked` means a Federal Register check was made."""
    text = assessment["direct_answer"]
    found = [name for name, pattern in SUMMARY_NOISE.items() if re.search(pattern, text, re.IGNORECASE)]
    if not checked and "Federal Register" in text:
        found.append("mentions a check nobody asked for")
    if "synthetic" in " ".join([text, *assessment["engineer_review"]]).lower():
        found.append("says synthetic")
    steps = len(assessment["engineer_review"])
    nothing_open = all(f["label"] == "Does not apply" for f in assessment["findings"])
    return found + ([] if (0 if nothing_open else 1) <= steps <= 3 else [f"{steps} next steps"])


def action_facts(expected_action: str) -> list[str]:
    """Return the regular expressions an answer must contain for one expected action."""
    for pattern, facts in ACTION_FACTS:
        match = re.search(pattern, expected_action)
        if match:
            limit = match.groupdict().get("limit") or ""
            return [fact.replace("{limit}", limit) for fact in facts]
    raise ValueError(f"No fact list for: {expected_action}")


def check_actions(expected: dict, found: dict) -> list[str]:
    """List the required facts missing from one finding's actions."""
    text = " ".join(found["actions_and_timing"])
    missing = []
    for action in expected["actions_and_timing"]:
        missing += [f"{fact} (from: {action[:60]}…)" for fact in action_facts(action) if not re.search(fact, text, re.IGNORECASE)]
    return missing


def check_tools(case: dict, result: dict) -> list[str]:
    """A4: required tools used, forbidden tools avoided, the right engine record and every target searched."""
    policy, calls = case["expected_tool_behavior"], result["tool_calls"]
    names = [call["name"] for call in calls]
    problems = [f"missing {name}" for name in policy["required"] if name not in names]
    problems += [f"used forbidden {name}" for name in policy["prohibited"] if name in names]
    if len(calls) > 8:
        problems.append(f"{len(calls)} tool calls, over the limit of 8")
    used = result["report"]["configuration_id"]
    if case["expected_findings"] and used != case["configuration_id"]:
        problems.append(f"used {used}, expected {case['configuration_id']}")
    searched = set()
    for call in calls:
        if call["name"] == "search_directives" and isinstance(call["arguments"], dict):
            ad_id = call["arguments"].get("ad_id")
            searched |= {ad_id} if ad_id else set(policy["target_ads"])
    problems += [f"never searched AD {ad_id}" for ad_id in policy["target_ads"] if case["expected_findings"] and ad_id not in searched]
    return problems


def ratio(hit: int, total: int) -> dict:
    return {"passed": hit, "of": total, "rate": round(hit / total, 3) if total else None}


def score(results: list[dict], cases: dict[str, dict]) -> dict:
    pairs = []  # (expected finding, returned finding or None)
    tool_fails, action_rows, session_rows = [], [], []
    for result in results:
        case = cases[result["case_id"]]
        found = {f["ad_id"]: f for f in (result["report"]["assessment"] or {}).get("findings", [])}
        for expected in case["expected_findings"]:
            got = found.get(expected["ad_id"])
            pairs.append((expected, got, result["case_id"]))
            if expected["label"] == "Applies" and expected["actions_and_timing"]:
                missing = check_actions(expected, got) if got else ["no finding"]
                action_rows.append({"case_id": result["case_id"], "ad_id": expected["ad_id"], "missing": missing})
        problems = check_tools(case, result)
        if problems:
            tool_fails.append({"case_id": result["case_id"], "problems": problems})
        if case["previous_case_id"]:
            session_rows.append({"case_id": result["case_id"], "ok": result["report"]["configuration_id"] == case["configuration_id"] and set(found) == {f["ad_id"] for f in case["expected_findings"]}})

    def count(ref: str, pred: str, extra=lambda g: True) -> int:
        return sum(1 for e, g, _ in pairs if e["label"] == ref and g and g["label"] == pred and extra(g))

    def expected_count(label: str) -> int:
        """Every expected finding counts, including ones the answer left out."""
        return sum(e["label"] == label for e, _, _ in pairs)

    predicted_applies = sum(1 for _, g, _ in pairs if g and g["label"] == "Applies")
    decidable = sum(1 for e, _, _ in pairs if e["label"] != "Unresolved")
    zero_tolerance = [f"{c}: AD {e['ad_id']} expected {e['label']}, got {g['label'] if g else 'no finding'}"
                      for e, g, c in pairs
                      if (e["label"] == "Applies" and g and g["label"] == "Does not apply")
                      or (e["label"] == "Unresolved" and g and g["label"] != "Unresolved")]
    research = [r for r in results if cases[r["case_id"]]["expected_findings"]]
    complete_tasks = sum(
        1 for r in research
        if r["labels_match"] and not r["report"]["problems"]
        and all(not row["missing"] for row in action_rows if row["case_id"] == r["case_id"])
    )
    assessed = [r for r in results if r["report"]["assessment"]]
    one_sided = [
        {"case_id": r["case_id"], "notes": notes}
        for r in assessed
        if (notes := one_sided_procedures(Assessment.model_validate(r["report"]["assessment"])))
    ]
    shortened = [
        {"case_id": r["case_id"], "abbreviations": found}
        for r in assessed
        if (found := unexplained_abbreviations(r["report"]["assessment"]))
    ]
    noisy = [
        {"case_id": r["case_id"], "problems": found}
        for r in assessed
        if (found := summary_problems(r["report"]["assessment"], bool(r["report"]["public_checks"])))
    ]
    return {
        "end_to_end": {
            "A1_applicable_recall": ratio(count("Applies", "Applies"), expected_count("Applies")),
            "A2_applicability_precision": ratio(count("Applies", "Applies"), predicted_applies),
            "A6_appropriate_escalation": ratio(count("Unresolved", "Unresolved", lambda g: bool(g["missing_evidence"])), expected_count("Unresolved")),
            "label_accuracy": ratio(sum(1 for e, g, _ in pairs if g and g["label"] == e["label"]), len(pairs)),
            "unnecessary_escalation": ratio(sum(1 for e, g, _ in pairs if e["label"] != "Unresolved" and g and g["label"] == "Unresolved"), decidable),
            "zero_tolerance_events": zero_tolerance,
            "task_completion": ratio(complete_tasks, len(research)),
        },
        "custom_action_completeness": {
            **ratio(sum(1 for row in action_rows if not row["missing"]), len(action_rows)),
            "failures": [row for row in action_rows if row["missing"]],
        },
        # An added fact, not a missing one: picking a procedure when the directive gives two.
        "custom_procedure_options": {
            **ratio(len(assessed) - len(one_sided), len(assessed)),
            "failures": one_sided,
        },
        "custom_plain_writing": {
            **ratio(len(assessed) - len(shortened), len(assessed)),
            "failures": shortened,
        },
        "custom_summary_focus": {
            **ratio(len(assessed) - len(noisy), len(assessed)),
            "failures": noisy,
        },
        "agent_behavior": {
            "A4_tool_selection": ratio(len(results) - len(tool_fails), len(results)),
            "tool_failures": tool_fails,
            "configuration_retention": ratio(sum(row["ok"] for row in session_rows), len(session_rows)),
        },
    }


def main() -> None:
    folder = Path(sys.argv[1])
    results = [json.loads(line) for line in (folder / "results.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    cases = {c["case_id"]: c for c in map(json.loads, CURRENT_SET.read_text(encoding="utf-8").splitlines()) if c}
    scores = score(results, cases)
    (folder / "scores.json").write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
