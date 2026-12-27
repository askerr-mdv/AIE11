"""Tell the web page what AD Scout is doing while a review runs.

Every step comes from something that really happened: a workflow step or tool starting, the model
writing part of its answer, or the finished report. Nothing is guessed from a timer.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from langchain_core.callbacks import AsyncCallbackHandler

from agent_app.schemas import Report
from agent_app.workflow import LIMIT_NOTE


def count(number: int, one: str, many: str | None = None) -> str:
    return f"{number} {one if number == 1 else many or one + 's'}"


class Progress(AsyncCallbackHandler):
    """Turn LangChain events into five steps: scope, engine, search, assess and check."""

    def __init__(self, send: Callable[[dict], None]) -> None:
        self._send = send
        self._stage = ""
        self._detail = ""
        self._directives = 0
        self._searches = 0
        self._public_checks = 0
        self._written = ""
        self._agent_run = None

    def _step(self, stage: str, detail: str = "", state: str = "active") -> None:
        if (stage, detail, state) != (self._stage, self._detail, "active"):
            self._stage, self._detail = stage, detail
            self._send({"stage": stage, "detail": detail, "state": state})

    async def on_chain_start(self, serialized, inputs, *, run_id=None, name=None, **kwargs) -> None:
        if name == "understand":
            self._step("scope")
        elif name == "load_engine":
            self._directives = len(inputs["ad_ids"])
            self._step("scope", count(self._directives, "directive"))
            self._step("engine", inputs["engine_id"])
        elif name == "research":
            record = inputs["engine"]["record"]
            version = record["configuration_id"].removeprefix(record["engine_id"] + "-")
            self._step("engine", f"{record['engine_id']} · {version}")
        elif name == "ad_scout_research":
            self._agent_run = run_id
            self._step("search")

    async def on_chain_end(self, outputs, *, run_id=None, **kwargs) -> None:
        if self._agent_run is not None and run_id == self._agent_run:
            self._step("check")

    async def on_tool_start(self, serialized, input_str, **kwargs) -> None:
        name = serialized.get("name")
        if name not in ("search_directives", "search_public_sources"):
            return
        if name == "search_directives":
            self._searches += 1
        else:
            self._public_checks += 1
        self._written = ""  # If the model had started writing, it has gone back to searching.
        self._step("search", self._search_total())

    async def on_llm_new_token(self, token, *, chunk=None, **kwargs) -> None:
        """Only the research model streams, and its only text is the report."""
        text = str(chunk.message.text) if chunk else ""
        if text:
            self._written += text
            self._step("assess", self._now_writing())

    def _now_writing(self) -> str:
        """The report is written in a fixed order: summary, one finding per directive, then the review list."""
        if '"engineer_review"' in self._written:
            return "What to review"
        findings = re.findall(r'"ad_id"\s*:\s*"(\d{4}-\d{2}-\d{2})"', self._written)
        return f"AD {findings[-1]} · {len(findings)} of {self._directives}" if findings else "Summary"

    def _search_total(self) -> str:
        parts = [count(self._searches, "search", "searches")] if self._searches else []
        if self._public_checks:
            parts.append(count(self._public_checks, "Federal Register check"))
        return " · ".join(parts)

    def finish(self, report: Report) -> None:
        """Mark where a review stopped or fell short, so the page can show the engineer."""
        if report.status == "failed":
            self._step(self._stage or "scope", "Stopped here", "failed")
        if not report.assessment:
            return
        # A failed lookup belongs to the search step. Everything else was caught by the final check.
        lookups = [p for p in report.problems if p.startswith(("The outside check", "A search_"))]
        unverified = any(p.startswith("The outside check") for p in lookups) or any(c.status != "ok" for c in report.public_checks)
        if unverified:
            self._step("search", "Outside check not verified", "warning")
        elif lookups:
            self._step("search", "A search failed", "warning")
        elif LIMIT_NOTE in report.notes:
            self._step("search", "Search limit reached", "warning")
        else:
            # A routine review makes no outside check. That belongs here, not in the engineer's summary.
            unchecked = "" if report.public_checks else "Federal Register not checked"
            self._step("search", " · ".join(filter(None, (self._search_total(), unchecked))), "done")
        self._step("assess", count(len(report.assessment.findings), "finding"), "done")
        issues = len(report.problems) - len(lookups)
        cited = sum(len(f.citations) for f in report.assessment.findings)
        if issues:
            self._step("check", count(issues, "issue"), "warning")
        elif any(note != LIMIT_NOTE for note in report.notes):
            self._step("check", "Procedure to confirm", "warning")
        else:
            self._step("check", count(cited, "citation"), "done")
