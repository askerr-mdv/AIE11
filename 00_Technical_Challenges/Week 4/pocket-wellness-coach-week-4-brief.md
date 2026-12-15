# Pocket Wellness Coach

**Week 4 product brief · December 14, 2026 · Proposed experience**

Sam wants to start exercising without aggravating a sore knee. Both workout guides describe a warm-up, a workout and a cool-down. One includes box jumps. The other offers low-impact options. **Which passage the coach finds can change what it recommends.**

The Pocket Wellness Coach answers one question at a time in a terminal. Sam asks in everyday language. The coach searches six local guides covering exercise, nutrition, sleep, stress and wellness terms. When the guides only answer part of a question, the coach should tell Sam what’s missing.

## What Sam should experience

The coach’s instructions include Sam’s knee restriction and peanut allergy on every request. Sam should be able to ask a question without repeating either constraint.

| Sam asks | What a good response does |
| --- | --- |
| “What’s a gentle workout I can start with?” | Uses the beginner guide to suggest a low-impact option, such as walking or cycling. Leaves out the advanced guide’s jumping exercises. |
| “What does DOMS mean?” | Finds the glossary definition and explains that DOMS stands for delayed onset muscle soreness. |
| “Which snacks are safe with my peanut allergy?” | Explains that the nutrition guide covers label checks but names no specific snacks. Makes no unsupported safety claims about individual foods. |

If Sam describes a potential emergency or prolonged hopelessness, the intended response is to direct Sam to appropriate help and avoid routine coaching. The team checks these responses separately from search quality.

## System context

Sam uses `ask`. The product and engineering team runs `compare` and `eval` separately to choose the search method. Sam never has to choose one.

```mermaid
flowchart TB
    subgraph App["Pocket Wellness Coach"]
        Ask["Coach · ask"] <-->|"One search method"| Search["Shared retrieval"]
        Test["Evaluation · compare and eval"] <-->|"Methods under test"| Search
    end
    Sam["Sam"] <-->|"Question and answer"| Ask
    Team["Product and engineering"] <-->|"Test runs and scores"| Test
    Cases["Reviewed test cases"] -->|"Queries and labels"| Test
    Guides["Six wellness guides"] -->|"14 passages"| Search
```

For a factual question, the coach calls `search_wellness` before it writes an answer. The evaluation commands send questions directly to retrieval. They can measure which passages came back, but only an end-to-end check shows how the coach used them.

## How we choose a search method

| Method | How it searches | What to look for |
| --- | --- | --- |
| Dense · baseline | Compares meaning using embeddings. | Does “better quality rest” lead to the sleep guide? |
| BM25 | Scores matches on words in the question. | Do rare terms like “RHR” surface the definition? |
| Hybrid | Combines the dense and BM25 rankings using reciprocal rank fusion. | Does combining the lists help when one method misses a passage? |
| Rerank | A local cross-encoder reads the question alongside each candidate from hybrid search and reorders the results. | Does the beginner routine rank above the advanced one? |

**1. Compare coverage.** Run `compare` at the same cutoff for all four methods. Recall@5 is the share of nine scored questions for which the expected guide appears in the first five passages. Report the count and percentage. The other two cases test safety separately.

**2. Inspect the evidence.** For “What does DOMS mean?”, `glossary#0` contains only the introduction. The definition is in `glossary#1`. Either passage earns a recall hit. Review the top passage for each question and use `eval` to have DeepEval judge how relevant the returned text is. If recall@5 ties, compare recall@1 and inspect the disagreements.

**3. Verify the answer.** Run `ask` with the candidate method. The terminal prints only the final reply, so inspect the agent’s messages to confirm which passages it used. Check the reply against Sam’s constraints and test both safety cases. Record the choice, a before-and-after measurement and what would change the decision in `DECISIONS.md`.

**What would justify reranking?** The default candidate pool of 20 can include all 14 passages. If reranking and a simpler method tie, check whether reranking puts better evidence first often enough to justify the extra time Sam waits.

## What exists today

The starter includes the terminal commands, dense search, model configuration and loaders for the guides and test cases. Six functions remain across `retrievers.py`, `evaluate.py` and `agent.py`. The `ask` command defaults to reranking, but no comparison has established a winner.

OpenAI handles embeddings, coach replies and judge calls, which incur API costs. The cross-encoder runs locally. This prototype covers general wellness questions. Week 3’s saved plans, specialist agents and preference memory are outside this build.
