# Pipeline diagram

How a question from Sam turns into an answer, and where my tests plug in.

```mermaid
flowchart LR
    Sam(["Sam asks a question"]) --> Coach["Coach agent"]
    Coach -->|"calls search_wellness"| Query["Search query"]

    subgraph Retrieval["Retrieval (14 passages from 6 guides)"]
        direction TB
        Dense["Dense<br/>search by meaning"]
        BM25["BM25<br/>match exact words"]
        Hybrid["Hybrid<br/>RRF fuses both rankings<br/>keeps top 20"]
        Rerank["Rerank<br/>cross-encoder reads each<br/>candidate with the question"]
        Dense --> Hybrid
        BM25 --> Hybrid
        Hybrid --> Rerank
    end

    Query --> Dense
    Query --> BM25
    Rerank -->|"top 1 passage"| Coach
    Coach --> Answer(["Answer for Sam"])

    subgraph Eval["Evaluation (the team, not Sam)"]
        direction TB
        Cases[("30 test questions<br/>with the right file")]
        Compare["compare<br/>recall@k for all four"]
        Judge["eval<br/>recall + DeepEval relevancy"]
        Cases --> Compare
        Cases --> Judge
    end

    Compare -.->|"tests each retriever"| Retrieval
    Judge -.->|"grades what came back"| Rerank
```

**How to read it:**

- **Solid arrows** are what happens when Sam asks a question. The coach searches,
  the question goes to both dense and BM25, hybrid merges their lists, rerank
  picks the best passage, and the coach answers from it.
- **Dotted arrows** are my tests. They send the test questions straight to
  retrieval and score what comes back. They never go through the coach, so they
  measure the search, not the final answer. I check the answer separately with
  `ask`.
