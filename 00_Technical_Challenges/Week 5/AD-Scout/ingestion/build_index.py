"""Embed every passage once and save the vectors for the application.

Run from the Week 5 folder after build_corpus. This makes one small paid call:
    uv run python -m ingestion.build_index
"""

from __future__ import annotations

import hashlib
import json

from langchain_openai import OpenAIEmbeddings

from agent_app.config import EMBEDDING_MODEL, PASSAGES_PATH, VECTORS_PATH, require_openai_key


def main() -> None:
    require_openai_key()
    raw = PASSAGES_PATH.read_bytes()
    passages = json.loads(raw)["passages"]
    vectors = OpenAIEmbeddings(model=EMBEDDING_MODEL).embed_documents([p["text"] for p in passages])
    output = {
        "embedding_model": EMBEDDING_MODEL,
        # The application compares this with passages.json to catch an outdated index.
        "passages_sha256": hashlib.sha256(raw).hexdigest(),
        "vectors": {p["passage_id"]: vector for p, vector in zip(passages, vectors, strict=True)},
    }
    VECTORS_PATH.write_text(json.dumps(output), encoding="utf-8")
    print(f"Saved {len(vectors)} vectors of length {len(vectors[0])} to data/processed/vectors.json")


if __name__ == "__main__":
    main()
