"""Read the synthetic engine records and the dated list of directives.

Both are exact lookups in local files. No model or search is involved.
"""

from __future__ import annotations

import json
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
