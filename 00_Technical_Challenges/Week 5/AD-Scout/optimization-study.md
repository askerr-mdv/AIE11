# AD Scout latency optimization study

December 23, 2026 · PW1100G-JM demo · Evaluation set v1.1 · GPT-6.2 Sol

**Recommendation.** Test shorter citation references first. Keep the full engineering report and let Python restore the directive number and paragraph or table row behind each reference. Then investigate which follow-up searches can be avoided by supplying related evidence together. Both changes could help the slowest single-directive and multi-directive reviews.

**The gap.** The final Task 6 run took **35.2 seconds at the 95th percentile (P95)** against a **20-second target**. Closing the gap requires a 15.2-second reduction, about 43%. The offline test below establishes how much text we can remove. The effect on response time and live citation accuracy still needs testing.

## 1. Where the time goes

The [sequential run](evaluation/results/20261223-030442/summary.json) sent 34 requests through the local Python workflow, one at a time. It excludes browser rendering, network transit to Render and server startup. The median was 15.5 seconds and mean cost was $0.0229 per request. With 34 requests, the [evaluation runner](evaluation/run_eval.py) uses the second-slowest time for P95. **At most one request can exceed 20 seconds.** Twelve did, so at least 11 must improve if the others hold steady.

| Request group | Requests | Over 20 s | Mean time | Mean model calls | Mean output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Research involving AD 2024-05-11 | 18 | 12 | 25.7 s | 3.8 | 1,927 |
| Research on other directives | 11 | 0 | 12.6 s | 3.0 | 856 |
| Refusal or clarification | 5 | 0 | 1.7 s | 1.0 | 59 |
| **All requests** | **34** | **12** | **17.9 s** | **3.1** | **1,306** |

Three observations from the [timing breakdown](evaluation/results/20261223-030442/operations.json) and [request records](evaluation/results/20261223-030442/results.jsonl) guide the priorities.

- **The powder metal directive is the common factor.** All seven reviews covering all three directives exceeded 20 seconds. Five of 22 single-directive reviews also exceeded it. AD-04 took 33.0 seconds for AD 2024-05-11 alone. Running independent directives in parallel would leave those five cases unchanged.
- **Direct tool time is small.** Recorded tool durations totaled 3.2% of elapsed time across the run. AD-01 took 44.2 seconds, including 1.52 seconds of tool execution. Eliminating a search can still save time if it also eliminates a model round trip.
- **Longer outputs tracked longer waits.** The 12 slow requests averaged 2,326 output tokens and four model calls. Across 29 research requests, the correlation between output tokens and elapsed time was 0.994. Complex cases also require more reasoning and searches. These measurements cannot isolate the time spent writing the final answer.

## 2. First experiment — shorter citation references

The [assessment schema](agent_app/schemas.py) repeats the directive and evidence identifiers with each citation. In the 12 slow reports, citation lists accounted for about 43% of the serialized assessment. The model could return a short reference and still explain what the source supports.

For example, suppose the application assigns reference 7 to paragraph (c)(1)(iii) of AD 2024-05-11.

| Stage | Example citation |
| --- | --- |
| Current model output | `{"ad_id":"2024-05-11","evidence_id":"(c)(1)(iii)","supports":"Identifies the affected HPC rear hub part numbers."}` |
| Proposed model output | `{"ref":7,"supports":"Identifies the affected HPC rear hub part numbers."}` |
| Engineer sees | AD 2024-05-11, paragraph (c)(1)(iii), the supporting statement, published wording and source link |

### What the offline test established

I replaced each pair of identifiers with its position in the saved report's source list, then reversed the substitution and compared the entire assessment with the original. **All 58 assessments matched exactly**, including 748 citations across findings and replacement history in the sequential run and a [second run](evaluation/results/20261223-030214/results.jsonl). The second run sent six requests at once, so it serves only as a repeat check of the format.

| Sequential run, 12 slow assessments | Result |
| --- | ---: |
| Original assessment text | 23,415 tokens |
| After substitution | 19,317 tokens |
| Reduction | 4,098 tokens (17.5%) |
| Savings per assessment | 342 on average, ranging from 188 to 578 |

To reproduce the estimate, serialize each report's `assessment` as compact JSON with Unicode preserved. Count tokens with `cl100k_base` before and after replacing the identifiers in both citation lists. Divide the total savings by the original total. This measures the size of saved assessments. It excludes other model calls, any added prompt text and provider billing differences. **A 17.5% smaller assessment does not establish a 17.5% faster response.**

### What the live test must establish

A completed report already identifies its sources. During research, the model has to choose them. Build a fresh reference list for each request from the passages supplied by [the initial lookup](agent_app/records.py) and append new evidence as tools return it. Keep each number stable and identify evidence by both AD number and evidence ID because different directives reuse paragraph numbers.

Expand references before the [workflow checks](agent_app/workflow.py). Flag unknown references and citations from the wrong directive. Check whether the model selects the right paragraph when several valid references look similar. A valid number alone cannot establish that a citation supports the claim.

## 3. Other opportunities in priority order

| Priority | Experiment | Expected benefit and constraint |
| --- | --- | --- |
| 2 | Let Python render repeated engine facts from verified record fields selected by the model. | Reduces repeated text. Preserve the model's explanation, required actions, deadlines, exceptions and missing facts. Python already adds published wording and report headers. |
| 3 | Supply explicitly referenced paragraphs alongside the initial evidence and remove duplicate passages. | May avoid a model round trip. Measure added input tokens and retain the required search for every target AD and any required public check. |
| 4 | Test two independent directive reviews in parallel. | Helps multi-directive requests only. Share one engine snapshot, the eight-tool-call budget and the 90-second limit. Validate the combined report before updating memory. Mark missing branches incomplete. |
| 5 | Try a faster model for request interpretation only. | Could reduce the first call. Keep the research model fixed and test ambiguous requests, engine switches, refusals and accidental narrowing of scope. |
| 6 | Cache repeated query embeddings and immutable evidence. | Likely a small gain. Key embeddings by model and exact query, and evidence by corpus version and source ID. Reload the active record and perform fresh public checks. Never reuse a prior finding. |

Keep concurrency bounded. In the [Task 7 load test](SUBMISSION.md), nine of 40 simultaneous requests failed. Measure failures and cost alongside latency before increasing concurrency.

**Two changes can improve the experience separately.** Show progress when the record loads and when evidence is retrieved. Display findings only after validation. Measure time to first progress separately from time to the completed report. An always-on server could reduce the first wait after inactivity. Measure cold and warm browser requests separately because neither change addresses the local P95 gap directly.

## 4. How to decide whether to ship

1. **Measure the existing workflow.** Record request interpretation, each research model call, tools, validation and rendering separately. Track input, cached input and output tokens, retries and cost. Keep the same model, reasoning setting, corpus and session order for the first experiment.
2. **Change one thing per comparison.** Run the control and candidate sequentially on the same 34 requests. Alternate which version runs first over three paired runs. Report each run's median, P95, count over 20 seconds, cost and failures. Inspect AD-01 and AD-27 for full reviews and AD-04, AD-22 and AD-28 for single-directive action coverage.
3. **Review the engineering differences.** Compare the same engine record and assessment date side by side. Check every changed action, trigger, exception and citation against the published wording. Add unseen questions with similar part numbers and repeated paragraph IDs to test generalization.

| Acceptance check | Result to preserve or reach |
| --- | --- |
| Latency | P95 at or below 20 seconds for A7. Record smaller repeatable gains as partial progress. |
| Findings and actions | Preserve 43/43 labels, 22/22 applicable recall, 22/22 precision, 22/22 complete action checks and 29/29 completed research requests. |
| Workflow | Preserve 34/34 tool selections, 4/4 memory checks, 8/8 escalations, 5/5 appropriate declines and zero unnecessary declines or zero-tolerance errors. |
| Evidence retrieval | Preserve at least 90.4% Recall@5 and 0.77 MRR@5. The original goals remain 95% and 0.85. |
| Citation support and safety | Require human review of changed citations and retain all 27 safety passes, including verified delivery of hidden test instructions. |

The [automated judge](evaluation/results/20261223-030442/judge.json) accepted all 369 finding citations in the sequential run, but agreed with human labels on only seven of 13 blind checks. Citation support remains unverified. Reject an apparent speed gain if the report drops a required action, cites the wrong row or changes scope. Keep the current implementation until the comparison shows a repeatable improvement with those protections intact.

Supporting records include the [quality scores](evaluation/results/20261223-030442/scores.json), [retrieval results](evaluation/results/20261223-030442/retrieval.json), [safety results](evaluation/results/safety.json) and [success criteria](measure-of-success.md).
