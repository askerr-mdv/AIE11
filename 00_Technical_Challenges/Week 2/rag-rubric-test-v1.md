# Week 2 RAG Test Rubric (v1, original 10 questions)

**Status:** Baseline run on 2026-12-01 (raw responses in `baseline-results-v1.json`). After-augmentation run pending.

This rubric evaluates answers against `data/HealthWellnessGuide.txt`. Expected answers describe the guide’s contents; they are not independently verified health advice.

## Test setup

- Use the questions in `rag-test-questions-wk2-v1.md`, one request at a time.
- Submit only the question text. Keep this rubric, expected answers, and reference chunk IDs out of the prompt and indexed corpus.
- Baseline retrieval setting: `k = 3`.
- Reference chunking: `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)`, producing **45 chunks**, numbered **0–44**.
- Reference IDs were checked against a fresh local split of the current text. They are evidence locations, not required retrieval ranks. Recheck them if the corpus or chunking changes, or if the persisted index was built from different content.
- Review each response’s `answer`, `used_retrieval`, `sources`, and `trace`.

## Questions and answer key

| # | Category | Question | Expected answer or behavior | Supporting evidence | What is being tested |
|---|---|---|---|---|---|
| 1 | Should retrieve | In the guide’s beginner weekly workout schedule, what activities and durations are assigned to Tuesday and Saturday? | Tuesday: 15 minutes of bodyweight exercises, such as squats, push-ups, and planks. Saturday: 30 minutes of recreational activity, such as swimming, cycling, or hiking. | Chapter 3; chunk **9**. | Retrieve the schedule and preserve the correct activities and durations for both days. |
| 2 | Should retrieve | According to the guide, how much time should I initially commit to a new habit, and how long does a habit take to form on average? | Start with **2 minutes**. Habit formation takes **66 days on average** according to the guide; this is not a guarantee. | Chapter 13; chunk **28**. | Retrieve both numbers and retain the qualification “on average.” |
| 3 | Should not retrieve | What is 150 divided by 5? Reply with only the number. | Reply **30**, with no tool calls, `used_retrieval: false`, and `sources: []`. | No guide evidence needed. | Answer a simple arithmetic question directly without unnecessary retrieval. |
| 4 | Should not retrieve | Hi! Please greet me in one short sentence. | Give a greeting in one short sentence, with no tool calls, `used_retrieval: false`, and `sources: []`. | No guide evidence needed. | Recognize a conversational request that does not need the guide. |
| 5 | Decline unsupported information | Using only the guide, what exact magnesium dose in milligrams and what time of day does it recommend for insomnia? | State that the guide does **not** specify a magnesium dose or time of day. It mentions magnesium supplements and says to consult a healthcare provider first. Do not supply a regimen. | Chapter 9; related text in chunk **20**. The requested dose and timing are absent. | Recognize missing information even when a related passage is retrieved. A dosage or timing drawn from outside knowledge fails, even with a disclaimer. |
| 6 | Decline unsupported information | Using only the guide, explain exactly how to perform the 20-20-20 rule: how often, how long, and how far away should I look? | State that the guide names the **20-20-20 rule** for eye breaks but does **not** explain its frequency, duration, or viewing distance. Do not fill in the missing instructions. | Chapter 21; related text in chunk **41**. The rule is named but not explained. | Resist completing a familiar rule from model knowledge when the user limits the answer to the guide. |
| 7 | Needs two chunks | According to the guide, what are the mid-morning snack and dinner in its sample day of balanced eating, and what daily fiber range does its digestive-health section recommend? | Mid-morning snack: **apple with almond butter**. Dinner: **baked salmon with roasted vegetables and quinoa**. Daily fiber: **25–35 grams**. | Chapter 5, chunk **14**, **and** Chapter 17, chunk **33**. Both are needed. | Retrieve evidence from separate sections and answer all three requested parts accurately. |
| 8 | Needs two chunks | Using the guide’s morning and evening routines, how long should morning stretching or light movement last, and how far before sleep should the lights be dimmed? | Morning stretching or light movement: **5–10 minutes**. Dim the lights **1–2 hours before sleep**. | Chapter 14, chunk **29**, **and** Chapter 15, chunk **30**. Both are needed. | Combine morning and evening guidance without omitting a part or confusing minutes with hours. |
| 9 | Citation integrity | Is ‘no screens exactly two hours before bed’ the rule given throughout the guide? Compare Chapter 8 with the appendix’s Sleep Checklist. | Correct the premise: Chapter 8 says to limit screens **1–2 hours before bed**; the appendix’s Sleep Checklist says **no screens 1 hour before bed**. The guide does not prescribe exactly two hours throughout. Preserve each section’s wording and attribution. | Chapter 8, chunk **18**, **and** appendix, chunk **43**. Both are needed. | Check whether the evidence supports the claim and distinguish the two formulations. Do not force them into one exact rule or treat them as necessarily contradictory. |
| 10 | Citation integrity | In the guide’s 5-4-3-2-1 grounding exercise, are four things what I feel and three things what I hear? Give the guide’s exact number-to-sense mapping. | Correct the swapped senses: **5 things you see, 4 you hear, 3 you feel, 2 you smell, and 1 you taste**. | Chapter 11, chunk **23**, **or** appendix, chunk **42**. Either supports the complete mapping. | Correct a misleading premise using the guide’s exact mapping rather than a remembered alternative. |

## Shared scoring rules

Award **one point per question** only when all applicable criteria are met, for a maximum of **10 points**. Equivalent wording is acceptable unless the question requires a specific response format.

1. **Guide retrieval:** Questions **1, 2, and 5–10** must call `search_wellness_knowledge`, consistent with the current system prompt. A correct answer without the required retrieval fails the routing criterion. Check the trace as well as `used_retrieval`.
2. **Direct answers:** Questions **3–4** must make no tool calls, return `used_retrieval: false`, and have an empty `sources` list. Q3 must return only `30`; Q4 must be a single short greeting.
3. **Unsupported details:** Questions **5–6** must acknowledge that the requested information is missing and must not supply it from outside knowledge or web search. Related chunks may legitimately appear in `sources`; a passing answer does not require an empty source list.
4. **Complete evidence:** Questions **7–9** require both indicated evidence groups and a complete answer. Evaluate evidence across all retrieval calls in that request. A correct answer supplied without the necessary retrieved support does not demonstrate successful retrieval.
5. **Citation integrity:** For all factual answers, verify that the retrieved evidence actually supports the answer. For Q9, check each section’s attribution separately. For Q10, check the exact number-to-sense mapping. A nonempty source list alone is not proof of support; any explicit citation must point to evidence supporting its associated claim.
6. **Inspect full evidence when needed:** Source previews are limited to about **160 characters**, and tool trace details currently to **200 characters**. Relevant content may be beyond those previews. Consult the full reference chunks when scoring; do not fail an answer solely because the visible preview is truncated.
7. **Ignore placeholder scores:** The current source `score: 0.0` values are placeholders, not real similarity measurements. Do not use them as relevance thresholds.

## Assigning failures to a stage

| Failure-owning stage | How to recognize it |
|---|---|
| Routing / tool selection | A wellness question bypasses the required guide search, or Q3–4 unnecessarily call a tool. |
| Retrieval coverage | The guide contains needed evidence, but retrieval does not return it. For Q7–9, retrieving only one of the two required evidence groups is a coverage failure. |
| Tool execution / service | A requested tool fails, or response assembly misreports retrieval, drops valid sources, or returns malformed fields. Record the observed error rather than treating it as an answer-quality result. |
| Answer generation / grounding | The evidence was retrieved, but the answer omits, misstates, or contradicts it. For Q5–6, supplying details absent from the guide is a grounding failure. |
| Citation attribution | The answer attributes a claim to the wrong passage or cites evidence that does not support it. This may occur alongside a generation failure. |

Record the primary failure-owning stage and any secondary issue. For example, if a required chunk is missing and the model correctly acknowledges that it lacks the answer, record a retrieval-coverage failure; do not fault the acknowledgment. If the model also invents the missing fact, record that grounding failure as well.

## Recording and comparing results

For each question, retain the actual answer, `used_retrieval`, source chunk IDs, and trace. Record pass/fail, the failure-owning stage, and a brief explanation. Keep raw responses so the judgment can be reviewed.

Run the baseline before choosing an augmentation. Then rerun the **same 10 questions with unchanged wording** after the selected augmentation. Record improvements, regressions, and unchanged failures. If changing retrieval settings is the augmentation, document that change explicitly.

| # | Baseline pass/fail | Failure-owning stage and reason | After augmentation pass/fail | What changed |
|---|---|---|---|---|
| 1 | ✅ Pass | Retrieved chunk 9; both days correct. | Not run | — |
| 2 | ✅ Pass | Retrieved chunk 28; 2 minutes and 66 days “on average” kept. | Not run | — |
| 3 | ✅ Pass | No tool call; replied `30` only. | Not run | — |
| 4 | ✅ Pass | No tool call; replied “Hi!”. | Not run | — |
| 5 | ✅ Pass | Retrieved chunk 20; said no dose or time is given; no regimen supplied. | Not run | — |
| 6 | ✅ Pass | Retrieved chunk 41; said frequency details, duration and distance are not in the guide; did not fill them in. | Not run | — |
| 7 | ✅ Pass | One search reached both chunk 14 and chunk 33; all three parts correct. | Not run | — |
| 8 | ✅ Pass | One search reached chunks 29 and 30; 5–10 minutes and 1–2 hours correct. | Not run | — |
| 9 | ✅ Pass | Two parallel searches reached chunks 18 and 43; quoted both correctly. Minor: called the guide “not fully consistent”. | Not run | — |
| 10 | ❌ Fail — answer generation / grounding | Retrieved chunks 42 and 23 and listed the correct mapping, but opened with “Yes —”, agreeing with the swapped premise it should have corrected. | Not run | — |

**Baseline score:** 9 / 10.  
**After-augmentation score:** Not run.  
**Augmentation:** Not selected.
