# Decisions

One row, one decision. Week 1 was retrieval; this week is the agent and its boundary. By
Week 5 this file explains the decisions you made across the whole bootcamp.

## Agentic search, week 2

**What I changed**

I added one rule to `SYSTEM_PROMPT` in `agent_app/graph.py`: when a question asks for several facts, break it into sub-questions and make a separate `search_wellness_knowledge` call for each, up to three, and answer only once every sub-question has results.

**Why**

It targets the two retrieval-coverage failures in my baseline (`rag-rubric-test.md`), Q6 and Q7. Both made one search with `k = 3` for facts spread across chapters. Re-running the agent's own queries with `k = 20` showed the evidence was in the index, but ranked too low: 7th for Q6's sleep amount, and up to 12th for Q7.

| Expectation after the change | Baseline | New rule, run 1 | New rule, run 2 |
|---|---|---|---|
| **Score rises above 7 / 10** | **7 / 10** | **7 / 10** ❌ | **6 / 10** ❌ |
| More searches across the 10 questions | 8 | 11 ✅ | 11 ✅ |
| Q4 and Q6 split into separate searches | No | Yes ✅ | Yes ✅ |
| Q6 finds the sleep-amount chunk | No | Yes ✅ | Yes ✅ |
| Q6 passes | Fail | Pass ✅ | Fail ❌ (missed the lights chunk) |
| Q7 still fails (splitting can't name topics it hasn't seen) | Fail | Fail ✅ | Fail ✅ |
| Q8 still makes no search | No search | No search ✅ | No search ✅ |

Each row is what I expected the rule to do. The Baseline column shows the starting point; in the two runs, ✅ means the expectation held and ❌ means it didn't.

The rule changed search behavior as intended and fixed part of Q6's coverage, but the score did not rise. Q7 stayed a failure, as I expected: splitting only helps when the parts are named in the question, and Q7's parts (digestion, immunity, energy) only show up after searching. Q5 is unrelated noise: it passed in the v2 baseline but failed in 5 of the 6 runs after it, with no change aimed at it.

Two other placements were worse, and I kept the record:

- **Rule in the tool description** (`agent_app/tools.py`): 7 / 10 twice, but the agent split a search only once in 20 questions. The tool description didn't change how it searched.
- **Rule plus rewording the first bullet** ("ALWAYS search … before answering"): 6 / 10 and 5 / 10. Q8 started searching before rewording a text in both runs, a routing regression. Restoring the original first bullet removed it.

**Vibe check**

My change raised searches from 8 to 11 per set of 10 questions, but I couldn't feel the extra searches in the frontend; they're still worth optimizing, since each one adds an embedding call before the answer can be written. Multi-part answers got better: Q6 now brings sleep amount, lights and screens together, which makes answers longer but more complete. Two habits matter more than speed. Almost every answer ends with "If you want, I can…", but the coach has no conversation memory, so when I replied "ok let's do it" it treated that as a new question and asked what I wanted; keeping conversation history would fix that. And Q5 flips between "Yes —" and "No —" on the same question, so a user can get opposite answers, which costs more trust than a slower reply. The trace panel helped: seeing which searches the coach ran and where its context came from made answers easier to trust, though it only shows the top chunk of each search because tool steps are cut to 200 characters. Overall it feels about as fast, gives fuller answers to multi-part questions, and I'd keep it.

**What would change my mind**

I'd undo it if, over more runs, Q6 doesn't pass more often than in the baseline, or if a question that shouldn't search (Q2, Q8) starts searching. I'd also undo it if the extra searches (8 → 11 per set) cost more latency than the coverage is worth. The three-search cap is only a request in the prompt; if the agent ever exceeds it, I'd move the limit into the graph with `recursion_limit`.

---

## Structured I/O: dataclass vs. Pydantic (answer this one too)

**The call:** the API contract in `schemas.py` is Pydantic, not a `@dataclass` like Week 1's `Hit`.

Think of a dataclass as a labeled box: it says what should go inside, but it never checks. Pydantic is a box with a bouncer at the door. When someone sends my app a question, Pydantic checks it first, so a blank question or `k=999` gets turned away with an error (a 422) before my agent spends money calling OpenAI. Pydantic also translates my answer into JSON, the text format web pages read, and FastAPI uses the same models to build the `/docs` page that lists every field automatically. A plain dataclass would still be fine for data that never leaves my code, like the pieces `answer_question` pulls out of the tool's text before turning them into `Source` objects: nobody outside sends or reads that data, so it doesn't need a bouncer.
