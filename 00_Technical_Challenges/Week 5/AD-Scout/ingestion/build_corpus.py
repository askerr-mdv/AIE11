"""Download the current directives and write data/processed/passages.json.

Run from the Week 5 folder:
    uv run python -m ingestion.build_corpus
"""

from __future__ import annotations

import hashlib
import json

import httpx

from agent_app.config import INVENTORY_PATH, PASSAGES_PATH, RAW_DIR
from ingestion.passages import build_passages


def load_source(directive: dict) -> str:
    """Use the saved copy if there is one, so every build reads the same text."""
    path = RAW_DIR / f"{directive['ad_id']}.htm"
    if not path.exists():
        response = httpx.get(directive["source_url"], timeout=30, follow_redirects=True)
        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(response.text, encoding="utf-8")
    return path.read_text(encoding="utf-8")


def main() -> None:
    inventory = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    passages: list[dict] = []
    sources: dict[str, str] = {}
    for directive in inventory["directives"]:
        if directive["status"] != "current":
            continue  # Replaced directives stay in the inventory as history only.
        page = load_source(directive)
        sources[directive["ad_id"]] = hashlib.sha256(page.encode("utf-8")).hexdigest()
        found = build_passages(directive, page)
        passages += found
        print(f"AD {directive['ad_id']}: {len(found)} passages, longest {max(len(p['text']) for p in found):,} characters")

    output = {"corpus_version": inventory["corpus_version"], "source_sha256": sources, "passages": passages}
    PASSAGES_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(passages)} passages to data/processed/passages.json")


if __name__ == "__main__":
    main()
