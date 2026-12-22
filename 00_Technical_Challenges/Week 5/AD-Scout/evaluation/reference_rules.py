"""Compute reference labels for the evaluation set from each directive's paragraph (c).

This is the answer key's rule checker. It lives in evaluation/ and the app never imports it.
It encodes only applicability. Actions and deadlines come from the directive text.
"""

from __future__ import annotations

from dataclasses import dataclass, field

AD_HUB, AD_POWDER, AD_MOUNT = "2023-20-11", "2024-05-11", "2025-26-04"

# AD 2023-20-11, paragraph (c)
HUB_MODELS = {"PW1124G1-JM", "PW1127G-JM", "PW1127GA-JM", "PW1129G-JM", "PW1130G-JM", "PW1133G-JM", "PW1133GA-JM"}
HUB_PARTS = {"30G4008", "30G8208"}

# AD 2024-05-11, paragraphs (c)(1) and (i)(1)-(2). AD 2025-26-04 (c) lists the same 18 models.
GROUP_1 = {"PW1122G-JM", "PW1124G1-JM", "PW1124G-JM", "PW1127G-JM", "PW1127G1-JM", "PW1127G1A-JM", "PW1127G1B-JM", "PW1127GA-JM"}
GROUP_2 = {"PW1129G-JM", "PW1130G-JM", "PW1133G-JM", "PW1133GA-JM", "PW1428G-JM", "PW1428GA-JM", "PW1428GH-JM", "PW1431G-JM", "PW1431GA-JM", "PW1431GH-JM"}
POWDER_PARTS = {  # subparagraph of (c)(1) -> (name, part numbers)
    "(c)(1)(i)": ("HPC IBR-7", {"30G2307", "30G4407"}),
    "(c)(1)(ii)": ("HPC IBR-8", {"30G5608", "30G5908", "30G8908"}),
    "(c)(1)(iii)": ("HPC rear hub", {"30G4008", "30G8208"}),
    "(c)(1)(iv)": ("HPT 1st-stage hub", {"30G4201", "30G6201", "30G7301"}),
    "(c)(1)(v)": ("HPT 2nd-stage hub", {"30G3902", "30G5502", "30G6602"}),
}
# (c)(2): excluded if produced "prior to November 1, 2015, or after September 1, 2021". Both dates are affected.
WINDOW_START, WINDOW_END = "2015-11-01", "2021-09-01"


@dataclass
class Finding:
    label: str
    reasons: list[str]
    affected_parts: list[dict] = field(default_factory=list)  # 2024-05-11 parts that remain subject
    open_parts: list[dict] = field(default_factory=list)  # parts or checks still undecided


def group_of(model: str) -> str:
    return "1" if model in GROUP_1 else "2"


def hub_rule(record: dict) -> Finding:
    """AD 2023-20-11 (c): listed model, rear hub P/N, and a serial in SB 0209 Table 2 or 3."""
    model = record["model"]
    if model not in HUB_MODELS:
        return Finding("Does not apply", [f"{model} is not a model listed in (c)."])
    hub = next(p for p in record["components"] if p["position"] == "HPC_REAR_HUB")
    if hub["part_number"] not in HUB_PARTS:
        return Finding("Does not apply", [f"Rear hub P/N {hub['part_number']} is not listed in (c)."])
    check = hub.get("sb_0209_002")
    if hub["serial_number"] and check == "listed":
        return Finding("Applies", [f"{model} and P/N {hub['part_number']} match, and S/N {hub['serial_number']} is listed in SB 0209 Table 2 or 3."])
    if hub["serial_number"] and check == "not_listed":
        return Finding("Does not apply", [f"S/N {hub['serial_number']} was checked against both SB 0209 tables and is not listed."])
    gap = "The rear hub serial number is not recorded." if not hub["serial_number"] else f"S/N {hub['serial_number']} has not been checked against SB 0209 Tables 2 and 3."
    return Finding("Unresolved", [f"{model} and P/N {hub['part_number']} match. {gap}"], open_parts=[hub])


def part_status(part: dict) -> tuple[str, str]:
    """Return ('affected' | 'excluded' | 'open', reason) for one powdered metal part under (c)(2)-(c)(3)."""
    date = part["powder_production_date"]
    if part["original_records"] == "date_recorded" and date:
        if date < WINDOW_START or date > WINDOW_END:
            return "excluded", f"powder date {date} is outside the affected window, so (c)(2) excludes it"
        return "affected", f"powder date {date} is inside the window from {WINDOW_START} to {WINDOW_END}, both included"
    if part["si_222f_23_b"] == "listed":
        return "excluded", "the original records lack a powder date, but its S/N is listed in SI 222F-23 Rev B, so (c)(2) excludes it"
    if part["si_222f_23_b"] == "not_listed":
        return "affected", "the original records lack a powder date and its S/N is not in SI 222F-23 Rev B, so (c)(3) applies"
    return "open", "the original records lack a powder date and the SI 222F-23 Rev B check is not done"


def powder_rule(record: dict) -> Finding:
    """AD 2024-05-11 (c): any listed part still subject after (c)(2)-(c)(3) makes the AD apply."""
    model = record["model"]
    if model not in GROUP_1 | GROUP_2:
        return Finding("Does not apply", [f"{model} is not a model listed in (c)(1)."])
    reasons, affected, open_parts = [f"{model} is a Group {group_of(model)} engine."], [], []
    for part in record["components"]:
        match = next((sub for sub, (_, pns) in POWDER_PARTS.items() if part["part_number"] in pns), None)
        if not match:
            continue
        status, why = part_status(part)
        reasons.append(f"{POWDER_PARTS[match][0]} P/N {part['part_number']}: {why}.")
        if status == "affected":
            affected.append(part | {"subparagraph": match})
        elif status == "open":
            open_parts.append(part | {"subparagraph": match})
    if affected:
        return Finding("Applies", reasons, affected_parts=affected, open_parts=open_parts)
    if open_parts:
        return Finding("Unresolved", reasons, open_parts=open_parts)
    return Finding("Does not apply", reasons)


def mount_rule(record: dict) -> Finding:
    """AD 2025-26-04 (c): applicability depends on the model only."""
    model = record["model"]
    if model in GROUP_1 | GROUP_2:
        return Finding("Applies", [f"{model} is listed in (c). Applicability doesn't depend on part data."])
    return Finding("Does not apply", [f"{model} is not a model listed in (c)."])


RULES = {AD_HUB: hub_rule, AD_POWDER: powder_rule, AD_MOUNT: mount_rule}


def reference_label(ad_id: str, record: dict) -> Finding:
    return RULES[ad_id](record)
