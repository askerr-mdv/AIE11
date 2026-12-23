"""Read the synthetic engine records and the dated list of directives.

Both are exact lookups in local files. No model or search is involved.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from functools import cache

from agent_app.config import ENGINE_CONFIG_PATH, INVENTORY_PATH, PASSAGES_PATH


@cache
def _engine_file() -> dict:
    return json.loads(ENGINE_CONFIG_PATH.read_text(encoding="utf-8"))


@cache
def _directives() -> dict[str, dict]:
    inventory = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    return {d["ad_id"]: d for d in inventory["directives"]}


def find_engine_record(engine_id: str, as_of: str | None = None) -> dict:
    """Return the newest record for an engine at or before a time such as 2026-02-17T08:00:00-05:00."""
    records = [r for r in _engine_file()["configurations"] if r["engine_id"] == engine_id]
    if not records:
        return {"status": "unavailable", "reason": f"There is no synthetic record for engine {engine_id}."}
    if as_of:
        cutoff = datetime.fromisoformat(as_of)
        eligible = [r for r in records if datetime.fromisoformat(r["recorded_at"]) <= cutoff]
        if not eligible:
            return {"status": "unavailable", "reason": f"{engine_id} has no record at or before {as_of}."}
        records = eligible
    newest = max(records, key=lambda r: datetime.fromisoformat(r["recorded_at"]))
    return {"status": "ok", "record": newest, "table_references": _engine_file()["table_references"]}


def all_engine_records() -> list[dict]:
    """List every synthetic record, for the page's engine list."""
    return _engine_file()["configurations"]


@cache
def _passages() -> list[dict]:
    return json.loads(PASSAGES_PATH.read_text(encoding="utf-8"))["passages"]


def published_wording(ad_id: str, evidence_id: str) -> dict | None:
    """Return the exact text of one cited paragraph or table row, or None if it isn't indexed."""
    for passage in _passages():
        if passage["ad_id"] != ad_id or evidence_id not in passage["evidence_ids"]:
            continue
        lines = passage["text"].split("\n")[1:]
        if evidence_id.startswith("T"):
            chosen = lines[-2:]  # the table title and this row
        else:
            chosen = [line for line in lines if line.startswith((f"{evidence_id} ", f"{evidence_id}("))]
        return {
            "ad_id": ad_id,
            "evidence_id": evidence_id,
            "wording": "\n".join(chosen),
            "source_url": passage["source_url"],
        }
    return None


# AD 2024-05-11 (c)(2) excludes powder produced before the first date or after the second.
POWDER_AD = "2024-05-11"
FIRST_AFFECTED_DATE, LAST_AFFECTED_DATE = "2015-11-01", "2021-09-01"


def powder_date_checks(record: dict) -> list[dict]:
    """Compare each part's recorded powder date with AD 2024-05-11 (c)(2). Dates are compared here, not by the model."""
    checks = []
    for part in record["components"]:
        date = part["powder_production_date"]
        if date is None:
            result = "no_date"
        elif FIRST_AFFECTED_DATE <= date <= LAST_AFFECTED_DATE:
            result = "inside_affected_dates"
        else:
            result = "outside_affected_dates"
        checks.append({"position": part["position"], "part_number": part["part_number"], "powder_production_date": date, "result": result})
    return checks


def wrongly_excluded_parts(record: dict) -> list[str]:
    """Parts that make a "Does not apply" finding wrong for AD 2024-05-11.

    The directive covers the engine model and part number, the recorded date is inside the affected dates
    and no SI table listing excludes the part.
    """
    if not engine_group(POWDER_AD, record["model"]):
        return []
    covered = published_wording(POWDER_AD, "(c)(1)")["wording"]
    listed = {p["position"] for p in record["components"] if p["si_222f_23_b"] == "listed"}
    return [
        c["position"] for c in powder_date_checks(record)
        if c["result"] == "inside_affected_dates" and c["part_number"] in covered and c["position"] not in listed
    ]


def engine_group(ad_id: str, model: str) -> str | None:
    """Find the engine group a directive's own definitions put this model in, such as "2"."""
    for passage in _passages():
        if passage["ad_id"] == ad_id:
            for line in passage["text"].split("\n"):
                group = re.search(r"``Group (\d) engines'' are", line)
                if group and model in re.findall(r"PW\w+-JM", line):
                    return group.group(1)
    return None


def starting_evidence(ad_id: str, record: dict) -> dict:
    """Collect the wording every review of this directive needs, chosen by exact lookup instead of search.

    That is the effective date, applicability, the engine's group and the table rows for its group and
    installed parts. Required actions, definitions and exceptions are left for the agent to search.
    """
    group = engine_group(ad_id, record["model"])
    parts = {part["part_number"] for part in record["components"]}

    def needed(evidence_id: str) -> bool:
        row = re.fullmatch(r"T\d+:(\w+):G([\d+]+)(?::\w+)?", evidence_id)
        if row:
            return row.group(1) in {"all", *parts} and group in row.group(2).split("+")
        return evidence_id in ("(a)", "(c)") or evidence_id == f"(i)({group})"

    chosen = [p for p in _passages() if p["ad_id"] == ad_id and any(map(needed, p["evidence_ids"]))]
    # Rows of one table repeat their paragraph and title, so keep each line once.
    lines = dict.fromkeys(line for p in chosen for line in p["text"].split("\n")[1:])
    return {"ad_id": ad_id, "evidence_ids": list(dict.fromkeys(e for p in chosen for e in p["evidence_ids"])), "text": "\n".join(lines)}


def all_directives() -> list[dict]:
    """List every directive in the collection, including the replaced ones."""
    return list(_directives().values())


def current_directives(assessment_date: str) -> list[dict]:
    """List the directives in effect on a date, whether or not a search would rank them highly."""
    return [
        d
        for d in _directives().values()
        if d["effective_date"] <= assessment_date
        and not (d["superseded_on"] and d["superseded_on"] <= assessment_date)
    ]


def resolve_directive(ad_id: str, assessment_date: str) -> dict | None:
    """Follow replacements to the directive in effect on a date. Return None if it isn't in the collection."""
    directive = _directives().get(ad_id)
    while directive and directive["superseded_on"] and directive["superseded_on"] <= assessment_date:
        directive = _directives().get(directive["superseded_by"])
    if directive is None or directive["effective_date"] > assessment_date:
        return None
    return directive
