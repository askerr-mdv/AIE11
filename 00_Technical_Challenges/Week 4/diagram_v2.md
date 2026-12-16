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

## How I test the search

I test the search with two commands, `compare` and `eval`. Both use the 30 test questions in `data/eval_cases_expanded.jsonl`, and each question lists the guide that should answer it. The commands send those questions straight to the search and skip the coach, so I can check the search by itself, apart from the coach's final answer.

- `compare` runs all four search methods and gives each one a recall score.
- `eval` runs one search method. It gives a recall score and, unless I add `--no-judge`, a relevancy score from a DeepEval judge.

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

The two scores measure different things:

- **Recall@k** checks whether the right guide shows up in the first `k` results.
- **Contextual relevancy** scores how much of the returned text actually relates to the question. A passage can come from the right guide and still not contain the answer, so I look at both scores.

To test the same setup the coach uses, I run:

```bash
uv run python -m coach_retrieval eval --retriever rerank --k 1
```

Without those two options, `eval` tests hybrid search with five passages instead. To check the coach's final answer, I use `ask`.
