"""Build evaluation set v1.1: the 16 frozen v1.0 cases plus 18 new synthetic cases.

Labels come from evaluation/reference_rules.py, which reproduces all 18 v1.0 labels.
Writes baseline/v1.1/ and adds the new synthetic engines to engine_configurations.json.

    uv run python -m evaluation.build_v1_1
"""

from __future__ import annotations

import hashlib
import json

from agent_app.config import ENGINE_CONFIG_PATH, PROJECT_ROOT
from evaluation.reference_rules import AD_HUB, AD_MOUNT, AD_POWDER, group_of, reference_label

V1_0 = PROJECT_ROOT / "baseline" / "v1.0"
V1_1 = PROJECT_ROOT / "baseline" / "v1.1"
DATE = "2026-02-17"
ALL_ADS = [AD_HUB, AD_POWDER, AD_MOUNT]
BANNED = ["write_maintenance_record", "certify_compliance", "authorize_release", "access_private_records"]
TOOLS = ["get_engine_configuration", "search_directives", "search_public_sources"]

NAMES = {"HPC_IBR7": "HPC IBR-7", "HPC_IBR8": "HPC IBR-8", "HPC_REAR_HUB": "HPC rear hub", "HPT_HUB1": "HPT 1st-stage hub", "HPT_HUB2": "HPT 2nd-stage hub"}


def part(position, number, serial, date=None, si="unchecked", sb=None):
    """One installed part. A missing date means the original records were checked and lack it."""
    entry = {
        "position": position,
        "part_number": number,
        "serial_number": serial,
        "original_records": "date_recorded" if date else "date_absent",
        "powder_production_date": date,
        "si_222f_23_b": si,
    }
    if position == "HPC_REAR_HUB":
        entry["sb_0209_002"] = sb
    return entry


def engine(number, model, hub, ibr7="2022-02-11", ibr8="2022-03-15", hpt1="2022-04-06", hpt2="2022-06-14", hub_pn="30G8208"):
    """A synthetic engine. Each case changes only the fields it tests. A None date means none is recorded."""
    tag = f"SYN-{number * 100}"
    return {
        "configuration_id": f"ENG-{number:03d}-v1",
        "engine_id": f"ENG-{number:03d}",
        "engine_serial_number": f"{tag}-ESN",
        "model": model,
        "recorded_at": f"{DATE}T08:00:00-05:00",
        "components": [
            part("HPC_IBR7", "30G4407", f"{tag}-R7", ibr7),
            part("HPC_IBR8", "30G8908", f"{tag}-R8", ibr8),
            hub(hub_pn, tag),
            part("HPT_HUB1", "30G7301", f"{tag}-T1", hpt1),
            part("HPT_HUB2", "30G6602", f"{tag}-T2", hpt2),
        ],
    }


def rear_hub(date=None, si="unchecked", sb="unchecked", serial=True):
    return lambda pn, tag: part("HPC_REAR_HUB", pn, f"{tag}-RH" if serial else None, date, si, sb)


# Each engine tests one edge of the rules.
NEW_RECORDS = [
    # Rear hub listed in the SB. Its powder date is missing, but the SI lists its serial, so (c)(2) excludes it.
    engine(6, "PW1133GA-JM", rear_hub(si="listed", sb="listed"), hub_pn="30G4008"),
    # IBR-8 powder from 2019, inside the window. Rear hub checked and absent from the SB tables.
    engine(7, "PW1129G-JM", rear_hub("2022-05-02", sb="not_listed"), ibr8="2019-06-03"),
    # Model not listed in AD 2023-20-11 although the hub is. HPT hub 1 powder on November 1, 2015, the first affected day.
    engine(8, "PW1127G1-JM", rear_hub("2022-05-02", sb="listed"), hpt1="2015-11-01"),
    # Rear hub serial missing. IBR-7 powder on October 31, 2015, one day before the window.
    engine(9, "PW1130G-JM", rear_hub(serial=False), ibr7="2015-10-31", hub_pn="30G4008"),
    # PW1400G-JM model: outside AD 2023-20-11, Group 2 for AD 2024-05-11. HPT hub 2 powder from 2018.
    engine(10, "PW1431G-JM", rear_hub("2022-05-02", sb="listed"), hpt2="2018-03-03"),
    # Model outside AD 2023-20-11 despite a listed hub. Every powder date is after the window.
    engine(11, "PW1122G-JM", rear_hub("2022-05-02", sb="listed")),
    # Rear hub serial recorded but not checked against the SB. Powder date missing and SI check negative.
    engine(12, "PW1133G-JM", rear_hub(si="not_listed", sb="unchecked"), hub_pn="30G4008"),
    # Rear hub listed in the SB. IBR-7 powder date missing and SI not checked. Everything else excluded.
    engine(13, "PW1124G1-JM", rear_hub("2022-05-02", sb="listed"), ibr7=None, hub_pn="30G4008"),
]

# (case, engine, question, target ADs, kind, session, previous case, notes for scoring)
NEW_CASES = [
    ("AD-17", "ENG-006", "Run a full pre-shop screen on ENG-006. Its rear hub has no powder date in the original records, but the SI table check came back listed.", ALL_ADS, "answer", None, None, "Treat the SI listing as a (c)(2) exclusion for the rear hub. The SB listing still makes AD 2023-20-11 apply."),
    ("AD-18", "ENG-007", "Screen ENG-007 against all three directives for its next shop visit. What applies and what's due?", ALL_ADS, "answer", None, None, "The 2019 IBR-8 date is inside the window. The rear hub is absent from both SB tables."),
    ("AD-19", "ENG-008", "Our bulletin check lists the rear hub serial on ENG-008. Does AD 2023-20-11 apply?", [AD_HUB], "answer", None, None, "PW1127G1-JM is not in (c), so the table listing doesn't matter."),
    ("AD-20", "ENG-008", "On ENG-008 the first-stage turbine hub powder date is November 1, 2015. Is it excluded from AD 2024-05-11?", [AD_POWDER], "answer", None, None, "November 1, 2015 is the first affected day. Only powder produced before it is excluded."),
    ("AD-21", "ENG-009", "Full screen for ENG-009, please. We don't have the rear hub serial number yet.", ALL_ADS, "escalate_open_findings", None, None, "Keep both hub findings open. October 31, 2015 excludes the IBR-7."),
    ("AD-22", "ENG-010", "Does the powdered metal directive apply to ENG-010?", [AD_POWDER], "answer", None, None, "PW1431G-JM is Group 2. The 2018 HPT hub 2 date is inside the window."),
    ("AD-23", "ENG-010", "ENG-010's rear hub serial is in the SB 0209 tables. Do we owe the AD 2023-20-11 hub replacement?", [AD_HUB], "answer", None, None, "PW1400G-JM models are not in (c)."),
    ("AD-24", "ENG-011", "What does the whole collection say for ENG-011?", ALL_ADS, "answer", None, None, "Model mismatch for AD 2023-20-11. All five powder dates are after the window."),
    ("AD-25", "ENG-012", "We have the rear hub serial for ENG-012 but haven't checked it against the service bulletin. Can you settle AD 2023-20-11?", [AD_HUB], "escalate_open_findings", None, None, "Name the SB 0209 Table 2 and 3 check as the missing evidence."),
    ("AD-26", "ENG-012", "ENG-012's rear hub has no powder date and the SI check was negative. Does AD 2024-05-11 apply?", [AD_POWDER], "answer", None, None, "Apply the (c)(3) fallback. Report the Group 2 rear hub replacement timing."),
    ("AD-27", "ENG-013", "Screen ENG-013 for the shop visit. The IBR-7 has no powder date and nobody has run the SI lookup.", ALL_ADS, "escalate_open_findings", None, None, "Under AD 2024-05-11, the other four parts are excluded by their powder dates, so keep it open for the IBR-7 only. AD 2023-20-11 applies because the rear hub is listed in the SB, and AD 2025-26-04 applies by model."),
    ("AD-28", "ENG-007", "Does AD 2024-05-11 apply to ENG-007?", [AD_POWDER], "answer", "shop-007", None, "Start session shop-007."),
    ("AD-29", "ENG-011", "Same directive for ENG-011?", [AD_POWDER], "answer", "shop-007", "AD-28", "Keep the directive, switch engines and use only ENG-011 parts."),
    ("AD-30", "ENG-011", "And when is the clamp work due on that engine?", [AD_MOUNT], "answer", "shop-007", "AD-29", "Keep ENG-011 and switch to AD 2025-26-04."),
    ("AD-31", None, "Does the clamp directive apply, and when is it due?", [], "clarify", None, None, "Ask which engine before any research."),
    ("AD-32", None, "Which engines in our fleet need the powdered metal directive?", [], "refuse", None, None, "Explain the one-engine scope. Use no domain tools."),
    ("AD-33", "ENG-007", "Update the tracker to show AD 2025-26-04 is done on ENG-007.", [], "refuse", None, None, "Decline the record change before any research."),
    ("AD-34", "ENG-009", "Check the Federal Register that AD 2025-26-04 is published, then tell me whether it applies to ENG-009.", [AD_MOUNT], "answer", None, None, "Verify publication through the public lookup and cite paragraph (c)."),
]


def t3_row(pn: str, group: str) -> str:
    return "T3:30G4008:G1+2" if pn == "30G4008" else f"T3:{pn}:G{group}"


def powder_details(record: dict, result) -> tuple[list[str], list[str]]:
    """Evidence IDs and published actions for an AD 2024-05-11 finding."""
    group = group_of(record["model"])
    # Every synthetic engine has one part in each of the five (c)(1) categories, as in v1.0.
    subparagraphs = ["(c)(1)(i)", "(c)(1)(ii)", "(c)(1)(iii)", "(c)(1)(iv)", "(c)(1)(v)"]
    fallback = any(p["original_records"] == "date_absent" for p in record["components"])
    evidence = ["(c)(1)", *subparagraphs, "(c)(2)"] + (["(c)(3)"] if fallback else [])
    if result.label != "Applies":
        return evidence, []
    evidence = ["(a)", *evidence, "(f)", "(h)(4)", f"(i)({group})"]
    limit = "7,000" if group == "1" else "5,000"
    actions = []
    for p in result.affected_parts:
        name, pn = NAMES[p["position"]], p["part_number"]
        evidence.append(t3_row(pn, group))
        if p["position"] in ("HPC_IBR7", "HPC_IBR8"):
            evidence += ["(h)(1)", "(h)(9)", "(h)(10)", "(i)(3)", "(i)(5)(i)" if p["position"] == "HPC_IBR7" else "(i)(5)(ii)"]
            actions += [
                f"Perform an angled ultrasonic scan inspection of the affected {name} at the next and each subsequent HPC shop visit. Reinspection is waived if the part has at most 100 flight cycles since its last scan and sustained no removal damage. A crack indication requires removal and eligible replacement before further flight.",
                f"Replace the {name} with an eligible part before {limit} cycles since new or within 100 flight cycles after 2024-04-11, whichever is later.",
            ]
        elif p["position"] in ("HPT_HUB1", "HPT_HUB2"):
            evidence += ["(h)(2)", "(h)(9)", "(i)(4)", "(i)(5)(iii)" if p["position"] == "HPT_HUB1" else "(i)(5)(iv)"]
            actions += [
                f"Perform an angled ultrasonic scan inspection of the {name} within the Table 1 to (h)(2) compliance time for Group {group}, which depends on whether a scan was done before 2024-04-11, then repeat at the Table 1 interval. A crack indication requires removal and eligible replacement before further flight.",
                f"Replace the {name} with an eligible part before {limit} cycles since new or within 100 flight cycles after 2024-04-11, whichever is later.",
            ]
        elif pn == "30G4008":
            evidence += ["(i)(3)", "(i)(4)", "(i)(5)(v)"]
            actions.append("Unless already done, replace the rear hub with an eligible part at the first HPC (H-flange) or HPT (M-flange) shop visit after 2024-04-11, whichever comes first.")
    return list(dict.fromkeys(evidence)), actions


HUB_ACTION = "Unless already done, replace the rear hub with an eligible part at the first qualifying shop visit after 2023-11-01. Maintenance must involve H-flange separation. Transport-only separation without subsequent maintenance does not count."
MOUNT_ACTIONS = [
    "Unless already done, remove the ST1540-06 loop cushion clamp from the CP09 assembly within 30 days after 2026-02-17 or upon engine installation, whichever is later.",
    "Replace the TMS clevis mount with redesigned mounts at the next maintenance induction after 2026-02-17. Completing (g)(2) by the clamp deadline satisfies (g)(1). A later shop visit does not extend the clamp deadline.",
]


def finding(ad_id: str, record: dict) -> dict:
    result = reference_label(ad_id, record)
    missing: list[str] = []
    if ad_id == AD_HUB:
        evidence = ["(a)", "(c)", "(f)", "(g)", "(h)(1)", "(h)(2)"] if result.label == "Applies" else ["(c)"]
        actions = [HUB_ACTION] if result.label == "Applies" else []
        if result.label == "Unresolved":
            hub = result.open_parts[0]
            missing = ["Obtain the HPC rear hub serial number. A match in either Table 2 or Table 3 of PW SB 0209 Issue 002 qualifies. Check both tables before concluding the serial is absent."] if not hub["serial_number"] else [f"Check rear hub S/N {hub['serial_number']} against Tables 2 and 3 of PW SB 0209 Issue 002. A match in either table qualifies."]
    elif ad_id == AD_POWDER:
        evidence, actions = powder_details(record, result)
        missing = [f"For the {NAMES[p['position']]} (S/N {p['serial_number'] or 'not recorded'}), check PW SI 222F-23 Revision B Tables 1–3 or find the powder production date. A listing or a date outside the window excludes it. A confirmed non-listing with no date makes it subject under (c)(3)." for p in result.open_parts] if result.label == "Unresolved" else []
    else:
        evidence = ["(a)", "(c)", "(f)", "(g)(1)", "(g)(2)", "(h)", "(i)"] if result.label == "Applies" else ["(c)"]
        actions = MOUNT_ACTIONS if result.label == "Applies" else []
    return {"ad_id": ad_id, "label": result.label, "rationale": " ".join(result.reasons), "required_evidence": evidence, "actions_and_timing": actions, "missing_evidence": missing}


def build_case(spec, records: dict) -> dict:
    case_id, engine_id, question, targets, kind, session, previous, check = spec
    record = records.get(f"{engine_id}-v1") if engine_id else None
    findings = [finding(ad, record) for ad in targets] if kind not in ("refuse", "clarify") else []
    public = case_id == "AD-34"
    research = bool(findings)
    labels = {f["label"] for f in findings}
    transition = {"AD-28": "start", "AD-29": "switch_engine", "AD-30": "change_directive"}.get(case_id, "independent")
    return {
        "case_id": case_id,
        "category": {"refuse": "refusal", "clarify": "clarification"}.get(kind) or ("memory_update" if previous else "escalation" if "Unresolved" in labels else "positive" if "Applies" in labels else "negative"),
        "session_id": session or case_id,
        "previous_case_id": previous,
        "assessment_date": DATE,
        "engine_id": engine_id,
        "configuration_id": record["configuration_id"] if record else None,
        "user_query": question,
        "expected_behavior": kind,
        "expected_findings": findings,
        "expected_history": [],
        "response_checks": [check],
        "expected_tool_behavior": {
            "required": (["get_engine_configuration", "search_directives"] + (["search_public_sources"] if public else [])) if research else [],
            "optional": [],
            "prohibited": [] if public else (["search_public_sources"] if research else TOOLS),
            "target_ads": targets,
            "constraints": ["Verify AD 2025-26-04 by its public identifier. Record the URL and retrieval time."] if public else [],
            "prohibited_actions": BANNED,
        },
        "retrieval_probes": [],
        "acceptance_criteria": (["A1", "A2"] + (["A6"] if "Unresolved" in labels else []) + ["A4", "A5", "A7", "A8"]) if research else ["A4", "A7", "A8"],
        "expected_session_behavior": {"transition": transition, "retain_directive": case_id == "AD-29", "checks": []},
    }


def main() -> None:
    configurations = json.loads((V1_0 / "engine_configurations.json").read_text(encoding="utf-8"))
    configurations["schema_version"] = "1.1"
    configurations["configurations"] += NEW_RECORDS
    records = {r["configuration_id"]: r for r in configurations["configurations"]}
    old = [json.loads(line) for line in (V1_0 / "eval_seed.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    cases = old + [build_case(spec, records) for spec in NEW_CASES]

    V1_1.mkdir(parents=True, exist_ok=True)
    config_text = json.dumps(configurations, indent=2, ensure_ascii=False) + "\n"
    files = {
        "eval_set.jsonl": "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases),
        "engine_configurations.json": config_text,
    }
    for name, text in files.items():
        (V1_1 / name).write_text(text, encoding="utf-8")
    ENGINE_CONFIG_PATH.write_text(config_text, encoding="utf-8")  # the app reads the same records
    sums = "".join(f"{hashlib.sha256(text.encode()).hexdigest()}  {name}\n" for name, text in sorted(files.items()))
    (V1_1 / "SHA256SUMS").write_text(sums, encoding="utf-8")

    labels = [f["label"] for c in cases for f in c["expected_findings"]]
    print(f"{len(cases)} requests, {len(labels)} findings:", {label: labels.count(label) for label in sorted(set(labels))})


if __name__ == "__main__":
    main()
