"""The three read-only tools AD Scout can use.

The workflow calls get_engine_configuration. The agent chooses the other two.
"""

from __future__ import annotations

from functools import cache
from typing import Annotated

from langchain_core.tools import tool
from pydantic import Field

from agent_app.public_sources import look_up_directive
from agent_app.records import current_directives, find_engine_record
from agent_app.search import DirectiveIndex

# The collection is fixed as of this date. See data/directive_inventory.json.
ASSESSMENT_DATE = "2026-02-17"

# A strict pattern keeps serial numbers and free text out of public requests.
DirectiveId = Annotated[str, Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="An AD number, such as 2024-05-11")]


@cache
def get_index() -> DirectiveIndex:
    """Load the search index once per process."""
    return DirectiveIndex.load()


@tool
def get_engine_configuration(engine_id: str, as_of: str | None = None) -> dict:
    """Load one synthetic engine's model, installed parts and record version.

    Pass as_of as a full timestamp to get the newest record at or before that time.
    """
    return find_engine_record(engine_id, as_of)


@tool
def search_directives(query: str, ad_id: DirectiveId | None = None) -> dict:
    """Find the paragraphs and table rows in the FAA directives that best match a question.

    Give an AD number to search one directive. Leave it out to search every directive in the
    collection at once, with separate results for each. Search again for a definition, exception,
    deadline or table row that could change the finding. A low rank never proves that a rule is absent.
    """
    available = [d["ad_id"] for d in current_directives(ASSESSMENT_DATE)]
    if ad_id and ad_id not in available:
        return {"status": "not_indexed", "reason": f"AD {ad_id} has no searchable text here.", "searchable": available}
    # Search each directive separately so one long directive can't crowd out the others.
    targets = [ad_id] if ad_id else available
    passages = [hit for target in targets for hit in get_index().search(query, target)]
    return {"status": "ok", "searched": targets, "passages": passages}


@tool
def search_public_sources(ad_id: DirectiveId) -> dict:
    """Check the live Federal Register for one AD: its publication, effective date and what it replaced.

    Use this only when the engineer asks for outside verification or the workflow requires it.
    Look up an old AD number to find the rule that replaced it. Only status ok confirms
    something: then requested_ad_published and replaced_by say what. For any other status,
    tell the engineer what could not be verified.
    """
    return look_up_directive(ad_id)
