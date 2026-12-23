"""Build a blind sheet of 15 judge decisions for an engineer to label (Task 5.4, judge validation).

Every item quotes AD Scout's own words and shows the material the judge saw, under the judge's rules. The
judge's verdicts and reasons go only to judge_label_key.json, for evaluation/judge_agreement.py to compare later.

    uv run python -m evaluation.make_label_sheet evaluation/results/<run>
"""

import csv
import json
import random
import sys
from pathlib import Path

from agent_app.records import all_engine_records
from evaluation.judge import RULES, materials

SEED = 11  # fixed, so the same run always gives the same sheet
ITEMS = 15
MOST_REJECTED = 8  # rejections are rare, so a purely random draw would hardly test them
PARTS = {"HPC_IBR7": "HPC 7th-stage rotor (IBR-7)", "HPC_IBR8": "HPC 8th-stage rotor (IBR-8)", "HPC_REAR_HUB": "HPC rear hub",
         "HPT_HUB1": "HPT 1st-stage hub", "HPT_HUB2": "HPT 2nd-stage hub"}


def pick(verdicts: list[dict], rng: random.Random) -> list[tuple]:
    """(kind, verdict, item) for up to MOST_REJECTED rejections, then accepted items of both kinds."""
    pool = [("citation", v, c) for v in verdicts for c in v["citations"]] + [("statement", v, s) for v in verdicts for s in v["statements"]]
    rejected = [p for p in pool if not p[2]["supported"]]
    picked = rng.sample(rejected, min(MOST_REJECTED, len(rejected)))
    accepted = {kind: [p for p in pool if p[2]["supported"] and p[0] == kind] for kind in ("citation", "statement")}
    spaces = ITEMS - len(picked)
    picked += rng.sample(accepted["statement"], spaces // 2) + rng.sample(accepted["citation"], spaces - spaces // 2)
    rng.shuffle(picked)
    return picked


def engine_table(record: dict | None) -> list[str]:
    if not record:
        return ["No engine record."]
    lines = [f"**Evidence: engine record {record['configuration_id']}, model {record['model']}**", "",
             "| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |", "| --- | --- | --- | --- | --- | --- |"]
    for p in record["components"]:
        lines.append(f"| {PARTS[p['position']]} | {p['part_number']} | {p['serial_number'] or 'not recorded'} | {p['powder_production_date'] or p['original_records']} "
                     f"| {p['si_222f_23_b']} | {p.get('sb_0209_002') or '-'} |")
    known = {"configuration_id", "model", "components"}
    return [*lines, "", "Other fields: " + "; ".join(f"{k} = {json.dumps(v)}" for k, v in record.items() if k not in known) + "."]


def show(item_id: str, kind: str, item: dict, finding: dict, given: dict) -> list[str]:
    cited = given["citations"]
    if kind == "citation":
        citation = next(c for c in cited if c["evidence_id"] == item["evidence_id"])
        cited = [citation]
        lines = [f"## {item_id} · Citation · AD {finding['ad_id']}", "",
                 f"**Question:** does paragraph `{item['evidence_id']}` support this?", "", f"> {citation['says_it_supports']}", ""]
    else:
        passages = [finding["rationale"], *finding["actions_and_timing"]]
        lines = [f"## {item_id} · Statement · AD {finding['ad_id']}", "", "**Question:** is this statement supported by the material below?", "",
                 f"> {item['text']}", "", "**Where it appears (AD Scout's full paragraph, for context only; not evidence):**", "", next(p for p in passages if item["text"] in p), ""]
    lines += ["**Evidence: FAA wording cited**", ""]
    for c in cited:
        lines += [f"`{c['evidence_id']}`", "", "```", c["faa_wording"], "```", ""]
    dates = given["supplied_facts"]
    return [*lines, *engine_table(given["engine_record"]), "",
            f"**Evidence: dates.** Assessment {dates['assessment_date']}; AD {finding['ad_id']} effective {dates['directive_effective_dates'][finding['ad_id']]}.", "", "---", ""]


def main() -> None:
    folder = Path(sys.argv[1])
    labels = folder / "judge_labels.csv"
    if labels.exists() and any(r["your_label"].strip() for r in csv.DictReader(labels.open(encoding="utf-8"))):
        raise SystemExit(f"{labels} already has labels. Move it before making a new sheet.")
    results = {r["case_id"]: r for r in map(json.loads, (folder / "results.jsonl").read_text(encoding="utf-8").splitlines())}
    verdicts = json.loads((folder / "judge.json").read_text(encoding="utf-8"))["verdicts"]
    records = {r["configuration_id"]: r for r in all_engine_records()}

    sheet = ["# Judge validation sheet", "",
             "Write **yes**, **no** or **unclear** for each item in `judge_labels.csv`. Don't open `judge.json` or `judge_label_key.json` until you finish.", "",
             "**How to label each item:**", "",
             "1. Grade only the quoted sentence under **Question**.",
             "2. If a statement is unclear by itself, read **Where it appears**. It is the full paragraph of AD Scout's answer that the sentence came from. "
             "Use it only to see what words like \"that combination\" refer to. Don't grade it or use it as evidence, because AD Scout wrote it. Citation items don't have this section.",
             "3. Decide whether the evidence shows that the quoted sentence is true. The evidence is the FAA wording, the engine record and the dates shown in that item.",
             "   - **yes**: the evidence supports the whole sentence.",
             "   - **no**: the evidence contradicts any part of it, or doesn't show that part.",
             "   - **unclear**: you can't tell what the sentence is saying.", "",
             "If another sentence in that paragraph is wrong, ignore it unless it changes what the quoted sentence means.", "",
             "**Rules (the judge follows the same ones):**", "", RULES, "",
             "Use **unclear** only when you can't tell what the item is asking or saying. If the material doesn't settle it, the answer is no.", "",
             "In the engine tables, *unchecked* means nobody has looked the serial number up yet. *Listed* and *not_listed* are results of that lookup.", ""]
    key = {}
    for number, (kind, verdict, item) in enumerate(pick(verdicts, random.Random(SEED)), 1):
        item_id = f"J{number:02d}"
        result = results[verdict["case_id"]]
        finding = next(f for f in result["report"]["assessment"]["findings"] if f["ad_id"] == verdict["ad_id"])
        sheet += show(item_id, kind, item, finding, materials(result, finding, records))
        key[item_id] = {"kind": kind, "case_id": verdict["case_id"], "ad_id": verdict["ad_id"], "item": item.get("evidence_id") or item["text"],
                        "judge_says_supported": item["supported"], "judge_reason": item["reason"]}

    (folder / "judge_labels.md").write_text("\n".join(sheet), encoding="utf-8")
    (folder / "judge_label_key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    with labels.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["item", "your_label", "note"])
        writer.writerows([[item_id, "", ""] for item_id in key])
    print(f"{len(key)} items. Sheet: {folder}/judge_labels.md")


if __name__ == "__main__":
    main()
