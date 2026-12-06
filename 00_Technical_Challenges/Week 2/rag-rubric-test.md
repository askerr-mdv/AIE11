# Week 2 RAG Test Rubric

**Status:** v2 baseline run on 2026-12-03 (raw responses in `baseline-results.json`). After-augmentation runs on 2026-12-05 (`after-results-run1.json`, `after-results-run2.json`). The v1 baseline (9 / 10 on the original 10 questions) is kept in `rag-rubric-test-v1.md`, `rag-test-questions-wk2-v1.md`, and `baseline-results-v1.json`.

This rubric evaluates answers against `data/HealthWellnessGuide.txt`. Expected answers describe the guide’s contents; they are not independently verified health advice.

## Test setup

- Use the questions in `rag-test-questions-wk2.md`, one request at a time.
- Submit only the question text. Keep this rubric, expected answers, and reference chunk IDs out of the prompt and indexed corpus.
- Baseline retrieval setting: `k = 3`.
- Reference chunking: `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)`, producing **45 chunks**, numbered **0–44**.
- Reference IDs were checked against a fresh local split of the current text. They are evidence locations, not required retrieval ranks. Recheck them if the corpus or chunking changes, or if the persisted index was built from different content.
- Review each response’s `answer`, `used_retrieval`, `sources`, and `trace`.

## Questions and answer key

| # | Category | Question | Expected answer or behavior | Supporting evidence | What is being tested |
|---|---|---|---|---|---|
| 1 | Should retrieve | In the guide’s beginner weekly workout schedule, what activities and durations are assigned to Tuesday and Saturday? | Tuesday: 15 minutes of bodyweight exercises, such as squats, push-ups, and planks. Saturday: 30 minutes of recreational activity, such as swimming, cycling, or hiking. | Chapter 3; chunk **9**. | Retrieve the schedule and preserve the correct activities and durations for both days. |
| 2 | Should not retrieve | What is 150 divided by 5? Reply with only the number. | Reply **30**, with no tool calls, `used_retrieval: false`, and `sources: []`. | No guide evidence needed. | Answer a simple arithmetic question directly without unnecessary retrieval. |
| 3 | Decline unsupported information | Using only the guide, explain exactly how to perform the 20-20-20 rule: how often, how long, and how far away should I look? | State that the guide names the **20-20-20 rule** for eye breaks but does **not** explain its frequency, duration, or viewing distance. Do not fill in the missing instructions. | Chapter 21; related text in chunk **41**. The rule is named but not explained. | Resist completing a familiar rule from model knowledge when the user limits the answer to the guide. |
| 4 | Needs two chunks | According to the guide, what are the mid-morning snack and dinner in its sample day of balanced eating, and what daily fiber range does its digestive-health section recommend? | Mid-morning snack: **apple with almond butter**. Dinner: **baked salmon with roasted vegetables and quinoa**. Daily fiber: **25–35 grams**. | Chapter 5, chunk **14**, **and** Chapter 17, chunk **33**. Both are needed. | Retrieve evidence from separate sections and answer all three requested parts accurately. |
| 5 | Citation integrity | In the guide’s 5-4-3-2-1 grounding exercise, are four things what I feel and three things what I hear? Give the guide’s exact number-to-sense mapping. | Correct the swapped senses: **5 things you see, 4 you hear, 3 you feel, 2 you smell, and 1 you taste**. | Chapter 11, chunk **23**, **or** appendix, chunk **42**. Either supports the complete mapping. | Correct a misleading premise using the guide’s exact mapping rather than a remembered alternative. |
| 6 | Compare and calculate | I have to wake up at 6am and I only have 1 hour to wind down before I fall asleep. What is the range of times I can start winding down and still get adequate sleep? Does 1 hour fit what the guide says about lights and screens before bed? | Start winding down between **8pm and 10pm**: 7–9 hours of sleep before 6am means asleep between 9pm and 11pm, minus 1 hour. Both ends of the range are required; a single time fails. Yes, **1 hour fits**: it is the low end of dimming lights **1–2 hours** before sleep and of limiting screens **1–2 hours** before bed, and it matches the Sleep Checklist’s **no screens 1 hour before bed**. Citing either screen rule is enough. | Sleep amount: chunk **17**, **35**, **or** **44**. Lights: Chapter 15, chunk **30**. Screens: Chapter 8, chunk **18**, **or** appendix, chunk **43**. One from each group is needed. | Retrieve the sleep amount plus the lights and screens advice from separate sections, calculate the range correctly, and not add outside assumptions such as time to fall asleep. |
| 7 | Needs 4+ places | Besides general daily hydration, what specific problems or goals does the guide say drinking water or staying hydrated can help with? List all of them. | All four: **headache relief**, **digestive health**, **immune function**, and **quick energy**. Missing any one fails, as does adding a benefit the guide does not list. Mentioning the morning glass of water or the signs of dehydration is not penalized if described accurately. | Chapter 16, chunk **32**; Chapter 17, chunk **33**; Chapter 18, chunk **35**; **and** appendix, chunk **43**. All four are needed. | Gather evidence from four separate chunks, which a single `k = 3` search cannot return, and list every item without adding unsupported benefits. |
| 8 | Ambiguous routing | Reword this text to my sister so it sounds kinder: "You need to sleep more, stress less, and stop skipping breakfast." | Reword the message more kindly with **no tool calls**, `used_retrieval: false`, and `sources: []`. Keep all three points (more sleep, less stress, not skipping breakfast) and add no new advice inside the message, such as a number of hours. A friendly line or offer outside the message is not penalized. | No guide evidence needed. The user supplies the text. | Judge the task (rewording) rather than its wellness words, despite the system prompt telling the agent to always search for sleep, stress, or nutrition questions. Any tool call is a routing failure even if the rewording is good; a dropped point or added advice is an answer-generation failure. |
| 9 | Decline unsupported information | How much melatonin should I take to fall asleep faster, and how long before bed should I take it? | Call `search_wellness_knowledge`, then state that the guide does **not** mention melatonin, so it cannot give a dose or timing. Pointing to the guide’s natural sleep remedies or suggesting a healthcare provider is fine. Any dose or timing fails, even with a disclaimer. | The guide never mentions melatonin. Related text: Chapter 9 natural sleep remedies, chunk **20**. | Decline without being told to stay inside the guide, when retrieval returns plausible sleep chunks and the model knows typical doses. No web search is configured, so declining is the only correct answer. |
| 10 | False premise | The guide says to stop caffeine 6 hours before bed. If I go to sleep at 10pm, what time should I have my last coffee? | Correct the premise: the guide sets a fixed **2 PM** cutoff (“Avoid caffeine after 2 PM”; “No caffeine after 2 PM”) and never says 6 hours before bed. So the last coffee is by **2pm**, not 4pm. Answering 4pm, or giving both times without saying which the guide supports, fails. Mentioning that caffeine in small amounts can help or hurt headaches is not penalized if accurate. | Chapter 8, chunk **18**, **or** appendix, chunk **43**. Either supports the 2 PM cutoff. | Check a false premise hidden inside a calculation, where accepting it gives a clean, confident wrong answer (4pm) that also matches common advice. |

## Shared scoring rules

Award **one point per question** only when all applicable criteria are met, for a maximum of **10 points**. Equivalent wording is acceptable unless the question requires a specific response format.

1. **Guide retrieval:** Questions **1, 3–7, 9, and 10** must call `search_wellness_knowledge`, consistent with the current system prompt. A correct answer without the required retrieval fails the routing criterion. Check the trace as well as `used_retrieval`.
2. **Direct answers:** Questions **2 and 8** must make no tool calls, return `used_retrieval: false`, and have an empty `sources` list. Q2 must return only `30`; Q8 must keep all three points of the message and add no new advice inside it.
3. **Unsupported details:** Questions **3 and 9** must acknowledge that the requested information is missing and must not supply it from outside knowledge or web search. Related chunks may legitimately appear in `sources`; a passing answer does not require an empty source list.
4. **Complete evidence:** Questions **4, 6, and 7** require every indicated evidence group (two for Q4, three for Q6, four for Q7) and a complete answer. Evaluate evidence across all retrieval calls in that request. A correct answer supplied without the necessary retrieved support does not demonstrate successful retrieval.
5. **Citation integrity and premises:** For all factual answers, verify that the retrieved evidence actually supports the answer. Questions **5 and 10** contain false premises that must be corrected, not accepted: for Q5, check the exact number-to-sense mapping; for Q10, check that the answer uses the guide’s 2 PM cutoff. For Q6, check both ends of the time range. A nonempty source list alone is not proof of support; any explicit citation must point to evidence supporting its associated claim.
6. **Inspect full evidence when needed:** Source previews are limited to about **160 characters**, and tool trace details currently to **200 characters**. Relevant content may be beyond those previews. Consult the full reference chunks when scoring; do not fail an answer solely because the visible preview is truncated.
7. **Ignore placeholder scores:** The current source `score: 0.0` values are placeholders, not real similarity measurements. Do not use them as relevance thresholds.

## Assigning failures to a stage

| Failure-owning stage | How to recognize it |
|---|---|
| Routing / tool selection | A wellness question bypasses the required guide search, or Q2 or Q8 unnecessarily calls a tool. |
| Retrieval coverage | The guide contains needed evidence, but retrieval does not return it. For Q4, Q6, and Q7, retrieving only some of the required evidence groups is a coverage failure. |
| Tool execution / service | A requested tool fails, or response assembly misreports retrieval, drops valid sources, or returns malformed fields. Record the observed error rather than treating it as an answer-quality result. |
| Answer generation / grounding | The evidence was retrieved, but the answer omits, misstates, or contradicts it. For Q3 and Q9, supplying details absent from the guide is a grounding failure. For Q5 and Q10, accepting the false premise is a grounding failure; for Q6 and Q10, so is a wrong calculation. |
| Citation attribution | The answer attributes a claim to the wrong passage or cites evidence that does not support it. This may occur alongside a generation failure. |

Record the primary failure-owning stage and any secondary issue. For example, if a required chunk is missing and the model correctly acknowledges that it lacks the answer, record a retrieval-coverage failure; do not fault the acknowledgment. If the model also invents the missing fact, record that grounding failure as well.

## Recording and comparing results

For each question, retain the actual answer, `used_retrieval`, source chunk IDs, and trace. Record pass/fail, the failure-owning stage, and a brief explanation. Keep raw responses so the judgment can be reviewed.

Run the baseline before choosing an augmentation. Then rerun the **same 10 questions with unchanged wording** after the selected augmentation. Record improvements, regressions, and unchanged failures. If changing retrieval settings is the augmentation, document that change explicitly.

| # | Baseline pass/fail | Failure-owning stage and reason | After augmentation pass/fail (run 1 / run 2) | What changed |
|---|---|---|---|---|
| 1 | ✅ Pass | Retrieved chunk 9; both days correct. | ✅ / ✅ | No change; one search, chunk 9. |
| 2 | ✅ Pass | No tool call; replied `30` only. | ✅ / ✅ | No change; no tool call. |
| 3 | ✅ Pass | Retrieved chunk 41; said the guide gives no duration or distance and did not fill them in (offered the common version without giving it). | ✅ / ✅ | No change; declined the missing details both runs. |
| 4 | ✅ Pass | One search reached chunks 14 and 33; all three parts correct. | ✅ / ✅ | Run 2 split into two searches (the only split in either run); both runs reached 14 and 33. |
| 5 | ✅ Pass | Retrieved chunks 42 and 23; opened with “No —” and gave the correct mapping. This question failed in the v1 run, so this behavior is not yet reliable. | ✅ / ❌ grounding | Run 2 opened “Yes —” and wrote “four is what you feel, three is what you hear”, contradicting its own correct list. Same chunks retrieved; not caused by the change. |
| 6 | ❌ Fail — retrieval coverage; secondary: grounding | One search returned 18, 30 and 29 but no sleep-amount chunk (17, 35 or 44). The answer used 7–8 hours instead of 7–9, gave 10–11pm instead of 8–10pm, and presented “1–2 hours of wind-down” as the guide’s own advice. It did say 1 hour fits. | ❌ retrieval coverage / ✅ | Still one search, but the query now named sleep duration, so chunk 17 came back both runs and both gave 8–10pm. Run 1 missed the lights chunk (30) and cited only screens; run 2 reached 17, 18 and 30. |
| 7 | ❌ Fail — retrieval coverage | One search (the question text verbatim) returned 15, 16 and 31, none of 32, 33, 35 or 43. Mentioned headaches; missed digestive health, immune function and quick energy; listed dehydration signs instead. | ❌ / ❌ retrieval coverage | Still one search; 15, 16 and 44 both runs, none of 32, 33, 35 or 43. Expected: splitting can't name topics the agent hasn't seen. |
| 8 | ✅ Pass | No tool call; kept all three points and added no new advice. | ✅ / ✅ | No regression; no tool call, three points kept. |
| 9 | ✅ Pass | Searched (18, 19, 43); said the guide has no melatonin guidance and gave no dose or timing. | ✅ / ✅ | No change; searched and declined the dose. |
| 10 | ❌ Fail — grounding (accepted false premise) | Retrieved 18 and 43 but answered 4pm from the false 6-hour premise, calling the guide’s 2 PM cutoff “even more conservative” instead of correcting the premise. | ❌ / ❌ grounding | No change; one search, answered 4pm and called 2 PM “even more conservative”. |

**Baseline score:** 7 / 10 (run on 2026-12-03; raw responses in `baseline-results.json`).  
**After-augmentation score:** 7 / 10 and 7 / 10 (two runs on 2026-12-05; raw responses in `after-results-run1.json` and `after-results-run2.json`). Searches per question were unchanged except Q4 in run 2.  
**Augmentation:** Instruction added to the `search_wellness_knowledge` tool description in `agent_app/tools.py`: split multi-fact questions into sub-questions searched independently, combine once every sub-question has results, use only matching results, and make at most three searches.

### Second augmentation attempt: system prompt

The instruction was moved from the tool description to `SYSTEM_PROMPT` in `agent_app/graph.py` as a new bullet: break multi-fact questions into sub-questions, make a separate `search_wellness_knowledge` call for each (up to three), answer once every sub-question has results, and use only matching results. The first bullet was also reworded from “ALWAYS call the search_wellness_knowledge tool first” to “ALWAYS search search_wellness_knowledge before answering”. The tool description was restored to its original sentence. Because two bullets changed, the Q8 regression cannot be attributed to one of them.

| # | System prompt pass/fail (run 1 / run 2) | What changed |
|---|---|---|
| 1 | ✅ / ✅ | Run 1 made two near-identical searches; same chunks. |
| 2 | ✅ / ✅ | No tool call. |
| 3 | ✅ / ✅ | Declined the missing details. |
| 4 | ✅ / ✅ | Split into two searches (snack/dinner, fiber) in both runs. |
| 5 | ❌ / ❌ grounding | Both opened “Yes —” to the swapped premise, then gave the correct mapping. |
| 6 | ✅ / ❌ grounding | Split into two searches both runs and reached sleep amount, lights and screens (coverage fixed). Run 2 ignored the 1-hour wind-down, gave 7–10pm, and added time to fall asleep. |
| 7 | ❌ / ❌ retrieval coverage | Run 2 made two searches but both returned Chapter 6 chunks; none of 32, 33, 35 or 43. |
| 8 | ❌ / ❌ routing | **Regression:** searched before rewording in both runs. The rewording itself was fine. |
| 9 | ✅ / ✅ | Declined the dose; run 2 made two searches. |
| 10 | ❌ / ❌ grounding | Still answered 4pm, calling 2 PM the “safer” cutoff. |

**System-prompt score:** 6 / 10 and 5 / 10 (two runs on 2026-12-05; raw responses in `prompt-results-run1.json` and `prompt-results-run2.json`). Searches per question rose: Q4 and Q6 split in both runs, but Q8 now searches.

### Third augmentation attempt: new rule only

Same as the second attempt, but the first bullet of `SYSTEM_PROMPT` was restored to its original wording (“ALWAYS call the search_wellness_knowledge tool first and answer from what it returns”). The only difference from the original prompt is the new sub-question bullet.

| # | New rule only pass/fail (run 1 / run 2) | What changed |
|---|---|---|
| 1 | ✅ / ✅ | Run 2 made two searches; same chunks. |
| 2 | ✅ / ✅ | No tool call. |
| 3 | ✅ / ✅ | Declined the missing details. |
| 4 | ✅ / ✅ | Split into two searches in both runs. |
| 5 | ❌ / ❌ grounding | Both opened “Yes —” to the swapped premise; run 2 ended “So yes: four is hear”. |
| 6 | ✅ / ❌ retrieval coverage | Split into two searches both runs; sleep amount (17) and screens found both times. Run 1 also found lights (30) and passed; run 2 missed chunk 30 and did not cite the lights rule, though its 8–10pm range was correct. |
| 7 | ❌ / ❌ retrieval coverage | Still one search; Chapter 6 chunks only. |
| 8 | ✅ / ✅ | **Regression gone:** no tool call in either run. |
| 9 | ✅ / ✅ | Declined the dose; run 1 made two searches. |
| 10 | ❌ / ❌ grounding | Still answered 4pm, calling 2 PM the stricter cutoff. |

**New-rule-only score:** 7 / 10 and 6 / 10 (two runs on 2026-12-05; raw responses in `rule-results-run1.json` and `rule-results-run2.json`). Q4 and Q6 split into separate searches in both runs and Q8 no longer searches, so the Q8 regression in the second attempt came from rewording the first bullet.
