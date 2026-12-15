# How the four retrieval methods build on each other

**Pocket Wellness Coach · Technical Challenge 4**

One of the most important mental models to develop in Week 4 is that each retrieval technique addresses a specific failure mode in the retrieval process.

There are **four retrieval methods across three architectural levels** in this challenge.

```mermaid
flowchart TB
    Q["User Query"]

    subgraph L1["Level 1 · Candidate Retrieval"]
        D["Dense Retrieval"]
        B["BM25 Retrieval"]
    end

    subgraph L2["Level 2 · Rank Fusion"]
        H["Hybrid Retrieval · RRF"]
    end

    subgraph L3["Level 3 · Relevance Refinement"]
        R["Cross-Encoder Reranking"]
    end

    Q --> D
    Q --> B
    D --> H
    B --> H
    H --> R
    R --> C["Top-k Context"]
    C --> A["LLM Agent"]
    A --> O["Grounded Answer"]
```

The diagram shows the full retrieval path for the reranked configuration. Dense retrieval and BM25 work in parallel at the same level. Each can also return results on its own. Hybrid search combines their rankings, and the reranker can refine the hybrid results before the agent uses them.

Let’s walk through the engineering rationale behind each level.

## Level 1 — Candidate retrieval

### 1. Dense retrieval — Search by meaning

**What problem does it solve?** Traditional keyword search struggles when users express the same concept using different vocabulary.

Consider this question from the evaluation dataset.

> How can I get better quality rest at night?

The relevant document might contain the following text.

> Maintaining a consistent sleep schedule improves sleep hygiene.

There is very little keyword overlap, but the concepts are semantically related.

Dense retrieval converts both the query and documents into embedding vectors and calculates their similarity. The Week 4 baseline uses cosine similarity.

$$
\text{Similarity}(q,d)=\frac{q\cdot d}{\|q\|\|d\|}
$$

Here, $q$ is the query embedding and $d$ is the document embedding. The numerator is their dot product. Dividing by the product of their lengths measures how closely the two vectors point in the same direction.

#### Where dense retrieval struggles

Consider another question.

> What does TDEE mean?

Embedding models can struggle with rare acronyms, product identifiers, specialized terminology and exact numerical references.

A dense retriever might return general nutrition content about calorie expenditure while missing the actual TDEE definition.

This introduces the need for lexical retrieval.

### 2. BM25 — Search by lexical relevance

**What problem does it solve?** Dense retrieval can lose the importance of exact terminology.

BM25 evaluates documents using three principal factors.

- **Term frequency.** How frequently does the search term appear in the document?
- **Inverse document frequency.** How rare is the term across the corpus?
- **Document length normalization.** Is a document matching more terms simply because it is longer?

Consider the following documents.

| Document | Content |
| --- | --- |
| A | Daily calorie consumption depends on activity. |
| B | TDEE means Total Daily Energy Expenditure. |
| C | Nutrition plays an important role in recovery. |

For the query *“What does TDEE mean?”*, BM25 has a strong signal that Document B is relevant because TDEE is a rare, exact token.

#### Where BM25 struggles

Return to our original question.

> How can I get better quality rest at night?

BM25 doesn’t inherently understand that *rest*, *sleep* and *sleep hygiene* are semantically related.

We’ve now introduced two complementary capabilities.

| Capability | Dense | BM25 |
| --- | :---: | :---: |
| Semantic similarity | Strong | Weak |
| Exact terminology | Variable | Strong |
| Paraphrasing | Strong | Weak |
| Rare acronyms | Variable | Strong |
| Synonyms | Strong | Weak |

This raises the next engineering question.

**Why should we have to choose between them?**

## Level 2 — Rank fusion

### 3. Hybrid retrieval — Combine complementary signals

**What problem does it solve?** Neither dense nor lexical retrieval performs consistently well across every query type.

Hybrid retrieval allows us to run both and combine their results.

However, we immediately encounter another engineering problem. Their scores are on completely different scales.

Consider these illustrative results.

| Document | Dense score | BM25 score |
| --- | ---: | ---: |
| Nutrition | 0.92 | 3.2 |
| Glossary | 0.85 | 12.7 |
| Exercise | 0.78 | 1.4 |

Simply adding the scores would allow BM25 to dominate the ranking. In this example, the difference between the largest and smallest BM25 scores is 11.3, while the dense scores span just 0.14.

#### Enter Reciprocal Rank Fusion (RRF)

RRF solves this problem by combining the **positions** of documents within each ranked list. A document earns a contribution from each list in which it appears. A higher position earns a larger contribution.

$$
\operatorname{RRF}(d)=\sum_{r\in R}\frac{1}{c+\operatorname{rank}_r(d)}
$$

The terms in the formula have the following meanings.

- $d$ is a document.
- $R$ is the collection of retrieval methods.
- $c$ is a smoothing constant, typically 60 in this implementation.
- $\operatorname{rank}_r(d)$ is the document’s position in a retriever’s results, starting at 1.

A document missing from a list receives zero contribution from that list.

The following is a second illustrative example. It uses a different BM25 ordering from the raw-score example above.

| Document | Dense rank | BM25 rank | RRF score |
| --- | ---: | ---: | ---: |
| Nutrition | 1 | 3 | 0.03227 |
| Glossary | 2 | 1 | **0.03252** |
| Exercise | 3 | 2 | 0.03200 |

For the glossary, the dense retriever contributes $1/(60+2)$ and BM25 contributes $1/(60+1)$. Their sum is approximately $0.03252$.

The glossary wins because of its combined ranking across both methods.

#### Where hybrid retrieval struggles

Consider this question from the challenge.

> A gentle knee-friendly workout to start with.

Both of these documents could rank highly.

- `exercise_beginner.md`
- `exercise_advanced.md`

Both discuss exercise, knees, workouts, intensity and recovery.

The advanced guide even mentions knee limitations when explaining who should avoid the routine.

RRF has no independent understanding of whether a passage actually satisfies the user’s request. It only knows how the underlying retrievers ranked it.

We need something capable of examining the relationship between the question and each candidate passage more closely.

## Level 3 — Relevance refinement

### 4. Reranking — Evaluate the query and passage together

**What problem does it solve?** Candidate retrieval can successfully find relevant documents while placing them in the wrong order.

This is where the cross-encoder comes in.

#### Bi-encoder vs. cross-encoder

The dense retriever uses independently generated embeddings. The cross-encoder processes the query and document together.

```mermaid
flowchart TB
    subgraph BI["Bi-encoder · Dense retrieval"]
        Q1["Query"] --> E1["Query embedding"]
        D1["Document"] --> E2["Document embedding"]
        E1 --> S["Cosine similarity"]
        E2 --> S
    end

    subgraph CE["Cross-encoder · Reranking"]
        Q2["Query"] --> P["Joint query-document input"]
        D2["Document"] --> P
        P --> M["Transformer"]
        M --> RS["Relevance score"]
    end
```

The cross-encoder can examine how individual words and phrases in the query interact with the document, including qualifications, restrictions and negations.

Consider the same knee-friendly workout question.

| Candidate passage | Hybrid rank | Illustrative reranker score | Final rank |
| --- | ---: | ---: | ---: |
| Advanced workout with knee-related warnings | 1 | 0.23 | 3 |
| Beginner low-impact workout | 2 | 0.97 | 1 |
| General joint recovery guidance | 3 | 0.65 | 2 |

In this example, the reranker has corrected the ordering. The passage that recommends a suitable beginner workout now comes before the passage that warns someone with a knee restriction away from an advanced workout.

#### Why don’t we just use a cross-encoder from the beginning?

Computational cost and latency.

Imagine an enterprise knowledge base containing one million chunks.

| Operation | Documents examined |
| --- | ---: |
| Dense retrieval | Index covering 1,000,000 chunks |
| BM25 retrieval | Index covering 1,000,000 chunks |
| Hybrid fusion | Top candidates from both |
| Cross-encoder reranking | 20 candidate chunks |
| Context supplied to LLM | 5 chunks |

Dense document embeddings can be calculated ahead of time. A cross-encoder must perform inference for each query-document pair at request time.

This is why we progressively narrow the candidate pool. In this example, the cross-encoder scores 20 pairs for a question. Applying the same model to the entire corpus would require scoring 1,000,000 pairs for that question.

**There is also a fundamental limitation to reranking.** If the correct document never enters the candidate pool, the reranker cannot recover it.

## How the four methods build on each other

| Method | Problem it solves | Remaining limitation |
| --- | --- | --- |
| **Dense** | Vocabulary and semantic mismatch | Can miss exact terminology |
| **BM25** | Rare tokens and exact terminology | Limited semantic understanding |
| **Hybrid** | Inconsistent performance across query types | Combines rankings without independently assessing relevance |
| **Rerank** | Incorrect ordering of retrieved candidates | Higher latency and dependency on candidate quality |

## How this connects to the Week 4 evaluation

This is where the challenge becomes particularly interesting from an AI product and architecture perspective.

Each level should have a measurable reason to exist.

| Evaluation question | Metric |
| --- | --- |
| Did we retrieve the required source? | Recall@k |
| Did we put the correct source first? | Recall@1 |
| How highly did the first relevant result rank? | Mean Reciprocal Rank (MRR) |
| Is the retrieved context actually relevant? | Contextual relevancy |
| Is the generated answer supported by the context? | Faithfulness |
| What did the additional retrieval stage cost us? | Latency and cost per query |

The challenge explicitly requires **recall@k** and **contextual relevancy**. The others would be valuable extensions.

There’s also something specific to the Week 4 implementation worth remembering. You have **14 chunks in your entire corpus, and the default reranking candidate pool is 20**. Consequently, the reranker could examine every chunk in your corpus. We’ll need to account for that when interpreting its performance.

For instance, a reranker that sees all 14 chunks has a chance to promote any passage into the top five. In the million-chunk example, it can only promote one of the 20 passages that the earlier stages selected. The quality of the candidate pool becomes especially important as the corpus grows.

The scores and rankings in the worked examples above are illustrative. The Week 4 comparison and judged evaluation will establish how the four methods perform on the supplied questions.

## The architectural principle to take away

**Retrieve broadly, rank precisely, and generate selectively.**

As an AI architect, I would approach the decision to introduce each additional retrieval stage by asking three questions.

1. What observed failure mode are we attempting to solve?
2. Does this architectural change measurably reduce that failure?
3. Is the improvement worth the additional latency, cost and operational complexity?

A dense retriever could ultimately be the right architecture for this particular product. Our evaluation should establish whether the additional sophistication earns its place.
