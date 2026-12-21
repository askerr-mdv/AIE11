"""Search the indexed directives by meaning."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable

from langchain_openai import OpenAIEmbeddings
from qdrant_client import QdrantClient, models

from agent_app.config import EMBEDDING_MODEL, PASSAGES_PATH, VECTORS_PATH, require_openai_key

COLLECTION = "directives"


class DirectiveIndex:
    """Hold the passages in Qdrant's in-process mode, so no database server is needed."""

    def __init__(self, passages: list[dict], vectors: list[list[float]], embed_query: Callable[[str], list[float]]):
        self._embed_query = embed_query
        self._client = QdrantClient(":memory:")
        self._client.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE),
        )
        self._client.upsert(
            COLLECTION,
            points=[
                models.PointStruct(id=i, vector=vector, payload=passage)
                for i, (passage, vector) in enumerate(zip(passages, vectors, strict=True))
            ],
        )

    @classmethod
    def load(cls) -> DirectiveIndex:
        """Load the saved passages and vectors. Refuse to start if they don't match."""
        require_openai_key()
        if not VECTORS_PATH.exists():
            raise SystemExit("No index found. Run: uv run python -m ingestion.build_index")
        raw = PASSAGES_PATH.read_bytes()
        saved = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
        if saved["passages_sha256"] != hashlib.sha256(raw).hexdigest() or saved["embedding_model"] != EMBEDDING_MODEL:
            raise SystemExit("The index is out of date. Run: uv run python -m ingestion.build_index")
        passages = json.loads(raw)["passages"]
        vectors = [saved["vectors"][p["passage_id"]] for p in passages]
        return cls(passages, vectors, OpenAIEmbeddings(model=EMBEDDING_MODEL).embed_query)

    def search(self, query: str, ad_id: str | None = None, limit: int = 5) -> list[dict]:
        """Return the closest passages, best first. Pass ad_id to stay within one directive."""
        only_this_ad = None
        if ad_id:
            only_this_ad = models.Filter(
                must=[models.FieldCondition(key="ad_id", match=models.MatchValue(value=ad_id))]
            )
        hits = self._client.query_points(
            COLLECTION, query=self._embed_query(query), query_filter=only_this_ad, limit=limit
        ).points
        return [{**hit.payload, "score": hit.score} for hit in hits]
