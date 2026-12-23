"""Search the indexed directives by meaning and by exact words, then limit look-alike table rows."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from collections.abc import Callable

from langchain_openai import OpenAIEmbeddings
from qdrant_client import QdrantClient, models

from agent_app.config import EMBEDDING_MODEL, PASSAGES_PATH, VECTORS_PATH, require_openai_key

COLLECTION = "directives"
ROWS_PER_TABLE = 1  # at most this many rows from one table in the results. See evaluation/compare_search.py
RANK_OFFSET = 60  # the usual constant for reciprocal rank fusion


def words(text: str) -> list[str]:
    """Split text into words, keeping part numbers, models and paragraph numbers like (h)(4) whole."""
    return re.findall(r"(?:\([a-z0-9]+\))+|[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())


class WordIndex:
    """BM25: score passages by the query words they contain. Rare words count more."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self._counts = [Counter(words(text)) for text in texts]
        lengths = [sum(c.values()) for c in self._counts]
        average = sum(lengths) / len(lengths)
        self._norms = [k1 * (1 - b + b * n / average) for n in lengths]
        self._k1 = k1
        self._found_in = Counter(word for c in self._counts for word in c)

    def score(self, query: str, i: int) -> float:
        total, counts = 0.0, self._counts[i]
        for word in set(words(query)) & counts.keys():
            rarity = math.log(1 + (len(self._counts) - self._found_in[word] + 0.5) / (self._found_in[word] + 0.5))
            total += rarity * counts[word] * (self._k1 + 1) / (counts[word] + self._norms[i])
        return total


def table_of(passage: dict) -> str | None:
    """The table a row belongs to, such as 2024-05-11:T3. None for a paragraph."""
    match = re.match(r"(.+:T\d+):", passage["passage_id"])
    return match.group(1) if match else None


def limit_rows(ranked: list[dict], rows_per_table: int) -> list[dict]:
    """Keep the best rows of each table so the rest can't crowd out other paragraphs."""
    kept, rows = [], Counter()
    for passage in ranked:
        table = table_of(passage)
        if table:
            rows[table] += 1
            if rows[table] > rows_per_table:
                continue
        kept.append(passage)
    return kept


class DirectiveIndex:
    """Hold the passages in Qdrant's in-process mode, so no database server is needed."""

    def __init__(self, passages: list[dict], vectors: list[list[float]], embed_query: Callable[[str], list[float]]):
        self._embed_query = embed_query
        self._passages = passages
        self._words = WordIndex([" ".join([p["text"], *p["evidence_ids"]]) for p in passages])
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

    def search(
        self, query: str, ad_id: str | None = None, limit: int = 5, *, by_words: bool = True, rows_per_table: int | None = ROWS_PER_TABLE
    ) -> list[dict]:
        """Return the best passages, best first. Pass ad_id to stay within one directive.

        by_words=False with rows_per_table=None gives the Task 5 baseline: meaning only, no row limit.
        """
        ranking = self._by_meaning(query, ad_id)
        if by_words:
            ranking = self._combine(ranking, self._by_words(query, ad_id))
        hits = [{**self._passages[i], "score": score} for i, score in ranking]
        return (hits if rows_per_table is None else limit_rows(hits, rows_per_table))[:limit]

    def _by_meaning(self, query: str, ad_id: str | None) -> list[tuple[int, float]]:
        only_this_ad = None
        if ad_id:
            only_this_ad = models.Filter(must=[models.FieldCondition(key="ad_id", match=models.MatchValue(value=ad_id))])
        hits = self._client.query_points(
            COLLECTION, query=self._embed_query(query), query_filter=only_this_ad, limit=len(self._passages)
        ).points
        return [(hit.id, hit.score) for hit in hits]

    def _by_words(self, query: str, ad_id: str | None) -> list[tuple[int, float]]:
        scores = [(i, self._words.score(query, i)) for i, p in enumerate(self._passages) if ad_id in (None, p["ad_id"])]
        return sorted((pair for pair in scores if pair[1] > 0), key=lambda pair: -pair[1])

    @staticmethod
    def _combine(*rankings: list[tuple[int, float]]) -> list[tuple[int, float]]:
        """Reciprocal rank fusion: a passage near the top of either list rises. Scores never need to match in scale."""
        totals: Counter = Counter()
        for ranking in rankings:
            for rank, (i, _) in enumerate(ranking, 1):
                totals[i] += 1 / (RANK_OFFSET + rank)
        return totals.most_common()
