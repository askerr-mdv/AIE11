"""Check a directive against the live Federal Register and the official GovInfo text."""

from __future__ import annotations

import re
from datetime import UTC, datetime

import httpx

from ingestion.passages import parse_rule, rule_text

SEARCH_URL = "https://www.federalregister.gov/api/v1/documents.json"
FIELDS = ["document_number", "title", "publication_date", "effective_on", "html_url", "pdf_url"]
MAX_PUBLICATIONS = 3
TIMEOUT_SECONDS = 8


def read_status_paragraphs(client: httpx.Client, publication: dict) -> dict:
    """Read which AD was published, when it takes effect and what it replaces."""
    url = "https://www.govinfo.gov/content/pkg/FR-{publication_date}/html/{document_number}.htm".format(**publication)
    try:
        page = client.get(url).raise_for_status().text
        _, paragraphs, _ = parse_rule(rule_text(page))
        number = re.findall(r"^(\d{4}-\d{2}-\d{2}) +\S", page[: page.rindex("(a) Effective Date")], re.MULTILINE)
        wording = {k: v for k, v in paragraphs.items() if k.startswith(("(a)", "(b)")) and v}
        return {"wording_checked": True, "ad_id": number[-1], "official_text_url": url, "wording": wording}
    except (httpx.HTTPError, ValueError, LookupError) as error:
        return {"wording_checked": False, "official_text_url": url, "reason": f"Could not read it: {type(error).__name__}"}


def what_it_establishes(ad_id: str, publications: list[dict]) -> dict:
    """Decide from the published wording what the lookup proves about the requested AD.

    Reading a publication isn't enough. It must be the requested AD, or say in paragraph (b)
    that it replaces the requested AD.
    """
    published = next((p for p in publications if p.get("ad_id") == ad_id), None)
    replaces = re.compile(rf"\breplaces AD {re.escape(ad_id)}\b")
    replacement = next(
        (p for p in publications if p.get("ad_id") != ad_id and any(
            key.startswith("(b)") and replaces.search(text) for key, text in p.get("wording", {}).items()
        )),
        None,
    )
    return {
        "requested_ad_published": published is not None,
        "replaced_by": replacement["ad_id"] if replacement else None,
        "replaced_on": replacement["effective_on"] if replacement else None,
    }


def look_up_directive(ad_id: str, transport: httpx.BaseTransport | None = None) -> dict:
    """Find published rules that name an AD. Only the AD number is sent."""
    result = {"ad_id": ad_id, "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds")}
    params = {
        "conditions[term]": f'"{ad_id}"',
        "conditions[type][]": "RULE",
        "conditions[agencies][]": "federal-aviation-administration",
        "fields[]": FIELDS,
        "order": "newest",
        "per_page": MAX_PUBLICATIONS,
    }
    with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=True, transport=transport) as client:
        try:
            found = client.get(SEARCH_URL, params=params).raise_for_status().json()
            publications = found.get("results", [])
        except (httpx.HTTPError, ValueError) as error:
            return result | {
                "status": "failed",
                "reason": f"The Federal Register lookup failed ({type(error).__name__}). Nothing was verified.",
            }
        if not publications:
            return result | {"status": "not_found", "reason": "No published FAA rule names this AD number."}
        checked = [p | read_status_paragraphs(client, p) for p in publications]
    established = what_it_establishes(ad_id, checked)
    if established["requested_ad_published"] or established["replaced_by"]:
        status = "ok"
    elif all(p["wording_checked"] for p in checked):
        status = "not_confirmed"  # The rules found only mention this AD.
    else:
        status = "partial"
    return result | {"status": status, **established, "total_matches": found["count"], "publications": checked}
