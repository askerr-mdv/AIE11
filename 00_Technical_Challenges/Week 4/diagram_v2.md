# Pocket Wellness Coach · Retrieval pipeline (rerank configuration)

## How Sam gets an answer

The coach uses `rerank` by default. For a factual question, it calls `search_wellness` and uses the highest-ranked passage to answer Sam.

```mermaid
flowchart TB
    Sam(["Sam asks the coach"]) -->|"search_wellness(query)"| Search["Search both indexes"]
    Guides[("6 Markdown guides")] -.->|"14 passages indexed at startup"| Search
    Search --> Dense["Dense · search by meaning"]
    Search --> BM25["BM25 · match words"]
    Dense --> Hybrid["Hybrid · fuse rankings with RRF"]
    BM25 --> Hybrid
    Hybrid -->|"14 candidates · limit 20"| Rerank["Rerank · cross-encoder"]
    Rerank -->|"Top 1 passage and source"| Coach["Coach writes a grounded reply"]
    Coach --> Answer(["Answer for Sam"])
```

The dotted arrow shows how the app prepares the guides. Both indexes cover the same 14 passages. At search time, reciprocal rank fusion (RRF) combines the two rankings and counts each passage once. The reranker requests up to 20 candidates, so **all 14 passages reach the cross-encoder** with this collection.

The cross-encoder reads the query alongside each passage and scores how well they match. For example, both exercise guides mention joint pain. One describes a low-impact routine, while the other warns against a strenuous workout. When Sam asks for a gentle starting routine, the coach needs the first kind of passage.

## How the team evaluates search

Both commands send the 30 questions in `data/eval_cases_expanded.jsonl` directly to the retrievers. They bypass the coach so the team can inspect search quality separately from the final answer.

```mermaid
flowchart TB
    Cases[("30 questions with expected sources")] --> Compare["compare"]
    Cases --> Eval["eval"]
    Compare --> All["Dense, BM25, hybrid and rerank"]
    Eval --> One["One selected retriever"]
    All --> Recall["Recall@k by source"]
    One --> Recall
    One -->|"Unless --no-judge"| Judge["DeepEval contextual relevancy"]
```

**Recall@k** checks whether the expected guide appears in the first `k` results. **Contextual relevancy** scores how closely the retrieved text relates to the question. A passage from the right guide can still omit the answer.

To evaluate the same configuration Sam uses, run `uv run python -m coach_retrieval eval --retriever rerank --k 1`. The plain `eval` command defaults to hybrid search with five passages. Use `ask` to check the coach’s final response.
