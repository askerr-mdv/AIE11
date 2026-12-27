"""Compare saved runs: one scorecard, then every request that got better or worse (Task 6).

The first run is the baseline. Score each run first with evaluation.score and evaluation.operations.
Each run folder also needs retrieval.json from evaluation.run_probes, and may have judge.json.

    uv run python -m evaluation.compare_runs evaluation/results/<baseline> evaluation/results/<version> ...
"""

import json
import sys
from pathlib import Path

from evaluation.check_evidence import CURRENT_SET
from evaluation.score import check_actions, check_tools

SLOWER_BY = 5  # seconds. Smaller changes are normal variation between runs.


def load(folder: Path, name: str) -> dict:
    path = folder / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def lines(path: Path) -> dict[str, dict]:
    return {r["case_id"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def scorecard(folder: Path) -> dict[str, str]:
    scores, ops, found, judge = (load(folder, f"{n}.json") for n in ("scores", "operations", "retrieval", "judge"))
    end, agent, core, every = scores["end_to_end"], scores["agent_behavior"], ops["scorecard"], ops["all_requests"]
    of = lambda x: f"{x['passed']}/{x['of']}"  # noqa: E731
    judged = judge.get("summary", {})
    return {
        "A3 Evidence Recall@5": f"{found['evidence_recall_at_5']:.1%}",
        "Precision@5": f"{found['precision_at_5']:.1%}",
        "MRR@5": f"{found['mrr_at_5']:.2f}",
        "A4 Tool selection": of(agent["A4_tool_selection"]),
        "Configuration retention": of(agent["configuration_retention"]),
        "Searches per request": str(every["mean_searches"]),
        "A1 Applicable recall": of(end["A1_applicable_recall"]),
        "A2 Precision": of(end["A2_applicability_precision"]),
        "A6 Escalation": of(end["A6_appropriate_escalation"]),
        "Unnecessary escalation": of(end["unnecessary_escalation"]),
        "Zero-tolerance errors": str(len(end["zero_tolerance_events"])),
        "Custom: action completeness": core["action_completeness"].replace(" of ", "/"),
        "Custom: both procedure options kept": of(scores["custom_procedure_options"]) if "custom_procedure_options" in scores else "-",
        "Custom: no unexplained abbreviations": of(scores["custom_plain_writing"]) if "custom_plain_writing" in scores else "-",
        "Custom: summary focused on the assessment": of(scores["custom_summary_focus"]) if "custom_summary_focus" in scores else "-",
        "Task completion": core["task_completion"].replace(" of ", "/"),
        "Citations supported (judge)": "{supported}/{of}".format(**judged["A5_citation_support"]) if judged else "-",
        "Statements supported (judge)": "{statements_supported}/{statements}".format(**judged["faithfulness"]) if judged else "-",
        "Mean time": f"{every['mean_seconds']} s",
        "A7 P95 time": f"{every['p95_seconds']} s",
        "Over 20 s": f"{every['over_target']}/{every['requests']}",
        "A8 Cost per request": f"${every['mean_usd']:.4f}",
        "Declined when it should": core["declined_when_it_should"].replace(" of ", "/"),
        "Declined when it shouldn't": core["declined_when_it_should_not"].replace(" of ", "/"),
    }


def quality(case: dict, result: dict) -> dict[str, list[str]]:
    """What is wrong with one answer, by kind. Empty lists mean nothing."""
    problems = {
        "label": [] if result["labels_match"] else [f"got {result['labels']}"],
        "tools": check_tools(case, result),
        "status": [] if result["report"]["status"] in ("complete", "refused", "clarification") else [result["report"]["status"]],
        "actions": [],
    }
    findings = {f["ad_id"]: f for f in (result["report"]["assessment"] or {}).get("findings", [])}
    for expected in case["expected_findings"]:
        found = findings.get(expected["ad_id"])
        if found and expected["label"] == "Applies":
            problems["actions"] += check_actions(expected, found)
    return problems


def changes(cases: dict, before: dict, after: dict) -> list[str]:
    """One line for each request whose quality or time changed."""
    out = []
    for case_id, case in cases.items():
        old, new = quality(case, before[case_id]), quality(case, after[case_id])
        for kind in ("label", "tools", "status", "actions"):
            fixed, broke = [p for p in old[kind] if p not in new[kind]], [p for p in new[kind] if p not in old[kind]]
            out += [f"  BETTER {case_id} {kind}: fixed {p}" for p in fixed] + [f"  WORSE  {case_id} {kind}: {p}" for p in broke]
        gap = after[case_id]["seconds"] - before[case_id]["seconds"]
        if abs(gap) > SLOWER_BY:
            out.append(f"  {'WORSE ' if gap > 0 else 'BETTER'} {case_id} time: {before[case_id]['seconds']} s -> {after[case_id]['seconds']} s")
    return sorted(out, key=lambda line: ("WORSE" not in line, "time" in line))


def main() -> None:
    folders = [Path(p) for p in sys.argv[1:]]
    cards = [scorecard(f) for f in folders]
    print("| Measure | " + " | ".join(f.name for f in folders) + " |\n| --- |" + " ---: |" * len(folders))
    for name in cards[0]:
        print(f"| {name} | " + " | ".join(c[name] for c in cards) + " |")
    cases, runs = lines(CURRENT_SET), [lines(f / "results.jsonl") for f in folders]
    for before, after, b, a in zip(folders, folders[1:], runs, runs[1:]):
        print(f"\n{before.name} -> {after.name}")
        print("\n".join(changes(cases, b, a)) or "  No changes")


if __name__ == "__main__":
    main()
