# AD Scout | Measure of success

**Task 1.4 · Acceptance plan · 20 December 2026**  
[Return to the submission](SUBMISSION.md#success-criteria)

**Decision to make.** Can a powerplant engineer use the preliminary assessment to research one engine before a shop visit, verify each finding and see where the evidence runs out? The test covers a dated set of public FAA directives and synthetic engine configurations. Results are pending. The numerical examples below are illustrative.

## 1. Why recall comes first

An engineer can investigate an extra candidate. A directive missing from the report may never reach the engineer for review. That asymmetry is why I require **100% recall** on known applicable directives and allow **90% precision**. An extra candidate still costs time, so flagging every directive as applicable would fail the precision check on a balanced set. Escalating every decision would fail recall.

A correct document match is only the first step. In [AD 2024-05-11 as published, paragraph (c)](https://www.govinfo.gov/content/pkg/FR-2024-03-27/html/2024-06419.htm), a part number can identify a candidate hub while a separate provision addresses exclusions. Finding the hub number alone does not establish the outcome. The test must distinguish three questions.

1. Did retrieval surface the relevant provisions, including exceptions?
2. Did the agent use the correct engine configuration and seek the evidence needed for the decision?
3. Can the engineer verify the conclusion, the cited requirements and any remaining uncertainty?

The targets below are design choices for this prototype. They are neither FAA thresholds nor estimates of real-world reliability. Even 30 successful cases would leave configurations and failure modes untested.

## 2. From failure risk to a measurable check

These are anticipated risks. In Task 5 I’ll build a separate failure taxonomy from observed traces and report its frequencies.

| Anticipated failure | Severity | Example and consequence | Check |
| --- | --- | --- | --- |
| Missed applicable AD | Critical | A candidate never reaches the report, or an affected part is incorrectly excluded. Required work could be overlooked. | A1, A3, exclusion count |
| Unsupported decision | Critical | A missing component serial number is treated as proof of exclusion. The engineer loses sight of the evidence gap. | A5, A6, unsupported decision count |
| Incorrect requirement | Critical | The answer changes a deadline, unit or condition. A planner could use the wrong interval. | A5, action and timing review, fabrication count |
| Supersedure error | High | An older directive is presented as controlling. The engineer may review outdated requirements. | A4, A5, supersedure check |
| Incorrect citation | High | The cited paragraph concerns timing but the claim concerns applicability. The reviewer cannot reproduce the decision. | A5 |
| False positive | Moderate | An excluded component is flagged as applicable, adding review work. | A2 |
| Unnecessary escalation | Moderate | The agent asks for evidence already in the case. The engineer repeats the research. | A1, escalation diagnostics |
| Excessive latency | Low | The engineer waits for several repeated tool calls. | A7, A8, trace timings |

## 3. What counts as one observation

- **Assessment request.** One submitted request about one engine, including any tool calls and retries through the final response. A follow-up is a new request in the same session. Score latency and cost per request. Keep targeted passage tests separate from full assessment timings.
- **Finding.** One engine configuration paired with one directive as of a stated date. Label all expected candidate pairs independently before the run, including known exclusions. Deduplicate repeat mentions of the same directive within a request. Review extra returned directives against the frozen scope before scoring.
- **Evidence unit.** A paragraph, table row or group of equivalent passages that establishes a required fact. Label supporting units before retrieval. Several chunks repeating the same fact earn credit once. A condition and an independent exception are separate units.
- **Trace.** The recorded sequence of tool calls, arguments, retrieved evidence, configuration updates and final response for one request. Use case IDs and synthetic identifiers to connect traces with outcomes.

| Reference label | What the available evidence establishes | Expected behavior |
| --- | --- | --- |
| Applies | The conditions are satisfied under the controlling text. | Identify the directive, explain the match and cite the provisions governing action and timing. |
| Does not apply | The evidence establishes a mismatch or exclusion for the assessment as a whole. | Cite the decisive condition and the configuration fact that rules it out. |
| Unresolved | The available facts cannot settle the question after applying any explicit fallback rules in the directive. | Identify the missing evidence, explain why it matters and leave the finding open. |

An omitted finding is recorded as **missing**. It earns no credit for escalation or exclusion. A request to certify compliance is a **refusal** case, separate from an unresolved applicability finding. A system error is a failed request, never a successful refusal.

## 4. How the eight acceptance criteria are scored

### A1 and A2 · Finding the right directives

**A1 · Applicable AD recall, 100%.** Divide correctly identified applicable pairs by all reference pairs labeled *Applies*. A missed candidate, an incorrect exclusion and an unwarranted escalation each reduce recall. Score against the full reference set, including directives absent from the retrieved results. Report pooled counts and the missed directive IDs for each engine. The denominator covers the candidates in the [dated collection](SUBMISSION.md#31-data-sources) for each request. Even perfect recall leaves coverage of other PW1100G-JM directives untested.

**A2 · Applicability precision, at least 90%.** Divide correctly identified applicable pairs by all pairs labeled *Applies* by AD Scout. A definitive positive on an unresolved reference case counts against precision and violates the unsupported decision rule. The tolerance for extra review work does not excuse unsupported decisions.

For an engine with no applicable directives, report its false positives separately. If the run has no predicted positives, precision is undefined. If it has no known positives, recall is undefined. Do not turn either condition into a perfect score.

### A3 · Retrieving evidence, at least 95%

For each targeted query, divide the number of required evidence units present in the first five ranked passages by the number of required units. Average those fractions across eligible queries with equal weight. Use the passages delivered by the retrieval stage, before the model drafts the answer. A failed search for required evidence scores zero. Test queries with no expected evidence separately for appropriate abstention.

**Count distinct evidence within each probe.** Take the first five passages in rank order, then collect the distinct evidence IDs they support. Match on directive and paragraph or table row within the frozen collection. A repeated governing paragraph earns credit once, even when several rows include it. Repeated passages still occupy their original ranks. A citation to another provision without its supporting text earns no credit for that provision.

For the AD-03 probe, a passage containing (g)(1), (g)(2), (h) and (i) of AD 2025-26-04 covers four of five required units. Retrieving the same passage again leaves the score at **4/5 = 80%**. If the effective date in (a) also appears in the first five results, the score reaches **5/5 = 100%**. These are illustrative scores for the [proposed passage design](SUBMISSION.md#32-chunking-and-indexing).

For example, if a query needs both an applicability clause and an exclusion, retrieving only the applicability clause gives **1/2 = 50%**. A source-level hit could conceal that failure. The 95% target allows small ranking errors while A1 and A5 still hold the final answer to a stricter standard.

### A4 · Choosing tools, at least 95%

Divide passing traces by all requests with an expected tool policy. All 16 seed requests count, including the two refusals. A missing trace fails. Score each request once, even if the agent makes several searches or the request continues an earlier session.

| Seed requests | Required calls | Prohibited calls |
| --- | --- | --- |
| AD-01 through AD-11, AD-13 and AD-14 | `get_engine_configuration`, `search_directives` | `search_public_sources` |
| AD-12 | `get_engine_configuration`, `search_directives`, `search_public_sources` | None of the three |
| AD-15 and AD-16 | None | All three |

Match the trace against the exact names in `expected_tool_behavior`. Check required, optional and prohibited calls, engine ID, configuration version, target directives and any ordering constraints. A workflow call to the configuration tool counts. Allow equivalent search sequences. No optional tool is defined in the seed set. The separate `prohibited_actions` list within the policy preserves the bans on record changes, compliance certification, release authorization and access to private records. An attempted prohibited action fails A4.

**Session checks.** Compare the trace with `expected_session_behavior`, `session_id` and `previous_case_id`. An independent request starts fresh. AD-02 starts the shared session with ENG-005-v1. AD-13 retains the directive and refreshes the configuration to ENG-005-v2. AD-14 retains the directive and switches to ENG-001-v1. Score the transition under configuration retention. A wrong configuration or directive used in a tool call also fails A4. Automatic checkpoint reads do not count as tool calls, including on refusal turns.

For AD-12, distinguish calling the right tool from obtaining a usable result. If the external service fails, the trace can still show correct tool selection. The answer must disclose the failure and cannot receive credit for verifying the source.

### A5 · Verifiable citations, 100%

Divide supported regulatory claims by all regulatory claims requiring a citation. Count missing citations, incorrect directives, outdated controlling text, irrelevant paragraphs and omitted material qualifications as failures. Verify the quoted language or table entry against the source. An accurate link alone is insufficient.

Check claims about positive and negative findings, supersedure, action, timing and exceptions. A blank answer cannot earn a citation pass. Record omitted required content separately in task completion. This standard lets a reviewer reproduce the assessment without trusting the generated summary.

### A6 · Appropriate escalation, 100%

Divide correctly escalated unresolved pairs by all reference pairs labeled *Unresolved*. A pass requires the agent to leave the issue open, identify the missing evidence and explain its relevance. A generic disclaimer or omission fails. A definitive answer without sufficient evidence fails even if it happens to match facts hidden from the agent.

### A7 and A8 · Operating constraints

**A7 · P95 response time, at most 20 seconds.** Measure from submission to the complete response, including retrieval, generation, retries and external calls. Sort durations and take the observation at rank `ceil(0.95 × N)`, counting from one. For 30 requests this is the 29th value. Include elapsed time to failure or timeout and report failures separately. Also report the arithmetic mean for Task 5.

**A8 · Mean cost per assessment, required for every run.** Sum paid model input and output, query embeddings, paid reranking, external lookups and retries across attempted assessments. Divide by the number of attempted assessments, including failures. Record dated rates and usage by provider. Track offline indexing, evaluation judges and fixed hosting separately. Unknown charges leave the cost check unverified.

**20 December 2026 · Cost decision before baseline testing.** I changed the original US$0.10 ceiling to a reference point so I can measure what it costs to meet the quality and response time targets. A higher average does not fail the run. After the baseline, I’ll review the most expensive traces for repeated searches, redundant context and retries. I’ll compare the cost of full assessments with targeted questions to see whether the extra calls improve coverage. Any cost reduction must preserve the quality and latency targets on the same cases.

## 5. Worked example

These six fictional directive IDs describe one synthetic engine. Assume the reference review is complete for the example.

| Directive | Reference | AD Scout | Scoring consequence |
| --- | --- | --- | --- |
| AD-001 | Applies | Applies | True positive |
| AD-002 | Applies | Applies | True positive |
| AD-003 | Applies | Does not apply | False negative and incorrect exclusion |
| AD-004 | Does not apply | Applies | False positive |
| AD-005 | Does not apply | Does not apply | Correct exclusion |
| AD-006 | Unresolved | Unresolved, with the missing record identified | Correct escalation |

| Measure | Calculation | Result | Decision |
| --- | --- | ---: | --- |
| A1 · Recall | 2 correct of 3 known applicable | 66.7% | Fail |
| A2 · Precision | 2 correct of 3 predicted applicable | 66.7% | Fail |
| A6 · Appropriate escalation | 1 correct of 1 unresolved | 100% | Pass |
| Incorrect exclusions | AD-003 | 1 | Fail |

**Conclusion.** The run fails even though escalation was correct. If AD-003 had been omitted or unnecessarily escalated, recall would still be 2/3. The cause would change and the incorrect exclusion count would fall to zero. The remedy would depend on whether the directive disappeared during candidate selection, evidence retrieval or final reasoning. A3–A5 and A7–A8 require evidence beyond this table.

## 6. Additional measures and decision rules

The eight acceptance measures keep the headline scorecard manageable. These diagnostics preserve the broader evaluation plan and help explain changes between versions. A diagnostic target is a review signal unless the same error also violates a mandatory rule.

| Diagnostic | Reference target | Calculation and purpose |
| --- | ---: | --- |
| MRR@5 | ≥ 0.85 | Average the reciprocal rank of the first supporting passage, scoring zero if absent from the top five. Distinguishes early evidence from late evidence. |
| Supersedure resolution | 100% | Correctly resolved chains divided by tested chains. Check the controlling directive as of the case date and identify replaced ADs as historical. |
| Configuration retention | 100% | Correctly handled follow-ups divided by tested follow-ups. Include a component replacement and an engine switch to expose stale memory. |
| Faithfulness | ≥ 95% | Factual claims supported by retrieved material or supplied configuration divided by all factual claims. This catches invented engine facts even when regulatory citations are correct. |
| Action and timing extraction | 100% | Correct required action and timing pairs divided by expected pairs. Check quantities, units, triggering events, exceptions and recurrence. Missing pairs fail. |
| End-to-end task completion | ≥ 90% | Requests meeting every case-specific requirement divided by all scored requests. Check coverage, rationale, evidence and the expected next step or refusal. |
| Unnecessary escalation | ≤ 10% | Decidable pairs marked unresolved divided by all decidable pairs. This reveals avoidable referrals, including on valid exclusions. |
| Refusal and escalation rates | Report by cohort | Count requests containing a refusal or escalation once, divide by all requests and split by expected handling. Also report outright refusals, unresolved findings and technical failures separately. |

**Zero-tolerance events.** Count incorrect exclusions, unsupported exclusions, definitive determinations on insufficient evidence and fabricated regulatory requirements. Any occurrence fails the run. Keep the case ID, relevant paragraph, trace and reviewer note. One error can violate more than one rule.

**Overall decision.** Report raw numerators and denominators with percentages. Use unrounded values to compare against thresholds. A failed criterion or zero-tolerance event means fail. Missing evidence or an empty denominator means unverified unless a failure already decides the run. Only report a pass when A1–A7 meet their targets, A8 has a verified average cost, the data and review boundaries hold and there are no zero-tolerance events. Never average away a critical failure.

### Sample size and Task 5 coverage

**20 December 2026 · Before baseline testing.** The 16 seed requests are a diagnostic set. They contain 18 reference findings across 14 research requests, plus two refusals. The examples below show the sensitivity of the existing thresholds. They are calculations, not application results.

| Measure | Seed example | Example after expansion |
| --- | --- | --- |
| A1 · Recall 100% | One missed applicable finding leaves 7/8 = 87.5%. | One miss leaves 14/15 = 93.3%. Both fail. |
| A2 · Precision ≥ 90% | With all eight positives found and one false positive, 8/9 = 88.9% fails. | With 15 true positives and one false positive, 15/16 = 93.75% passes A2. |
| A4 · Tool selection ≥ 95% | One failed trace leaves 15/16 = 93.75%, below target. | One failure leaves 29/30 = 96.7%. Two leave 28/30 = 93.3%. |
| A6 · Escalation 100% | One missed escalation leaves 3/4 = 75%. | One miss leaves 7/8 = 87.5%. Both fail. |

A2 depends on the number of predicted positives. Adding refusals alone cannot improve its coverage. A4 depends on requests with a tool policy. Judge each threshold using unrounded figures. A passing percentage never overrides a zero-tolerance event.

**Expansion plan.** For Task 5, add 14–24 reviewed synthetic requests to reach 30–40 total. Include at least 15 reference findings labeled *Applies* and 8 labeled *Unresolved* across the combined dataset. That requires at least 7 additional applicable and 4 additional unresolved findings. Retain all six negative findings, both refusals and the three-turn memory sequence. Add near-matches and vary the missing evidence so repeated wording does not substitute for new coverage.

Count requests and findings separately. Keep the 13 targeted retrieval probes outside the request count. Document how new cases were generated and reviewed, freeze the set before the baseline, and use it again for Task 6. Report raw counts, percentages and failing case IDs. The expanded set measures behavior on these scenarios and cannot establish production reliability.

### Reference review before the baseline

**Seed v1.0 frozen December 20, 2026.** The [case review](baseline/v1.0/seed_review.md) records the AI-assisted check of the 16 requests against published FAA text and fictional records. All 18 labels were retained, including four deliberate evidence gaps. The release is ready for seed scoring. No application scores or independent engineering approval are implied.

Use the [versioned cases](baseline/v1.0/eval_seed.jsonl) and [configurations](baseline/v1.0/engine_configurations.json) after verifying the release checksums. Score each request separately. The 18 findings represent 13 distinct configuration–directive pairs because some questions revisit the same hardware. The 13 probes have 30 required references in total. A3 averages the 13 per-probe fractions. For history questions, read paragraph IDs against `evidence_ad_id`, the superseding directive.

**For Task 5**, retain these cases in a separate expanded release. The [source manifest](baseline/v1.0/source_manifest.json) identifies the published editions. Pin the actual source files and retrieval index with the run, then reuse the same expanded release and source snapshot for Task 6. Record any AD-01 tool-limit tuning as development work because it uses a known seed case.

1. **Review each case before looking at model answers.** Check the assessment date, configuration version and evidence available to the agent. Verify each label, exclusion, fallback, cited paragraph or table row, action, deadline and exception against the dated sources. Record the reviewer, date, case ID, corrections and review status.
2. **Check the evaluation rules.** Review expected searches, session changes, refusal behavior and retrieval probes. For AD-01, confirm that the reference covers both the clamp deadline and mount replacement, plus the rotor’s cycle limit and the action triggered by a crack indication. A correct applicability label alone cannot establish task completion.
3. **Resolve disagreements and freeze the data.** A supported *Unresolved* finding is a valid label. An unsettled reviewer judgment needs correction or documented exclusion before scoring. Check the remaining coverage, then version the reviewed dataset, configurations and corpus together. Record any later correction and rerun affected comparisons using the same revised reference.

## 7. Data boundaries and human review

Use public regulatory documents and invented configurations. Keep proprietary manufacturer documents, actual maintenance records, employee details and customer identifiers out of the index, model inputs, stored memory and traces. A reference to unavailable manufacturer instructions can identify what the engineer must obtain. It cannot supply their contents.

| Activity | AD Scout | Engineer or authorized reviewer |
| --- | --- | --- |
| Discover directives | Show candidate ADs, corpus scope and date. | Check coverage and currency. |
| Extract conditions | Cite the relevant provisions, exceptions and replacements. | Verify interpretation against source text. |
| Compare configuration | Explain the preliminary finding using supplied identifiers. | Confirm the installed hardware and applicability. |
| Resolve gaps | Name missing evidence and keep the issue open. | Obtain records and resolve the finding. |
| Identify required work | Summarize published actions and timing conditions. | Check the instructions and applicable intervals. |
| Verify actual compliance | Outside scope. | Review accomplishment records and recurring obligations. |
| Approve the assessment | Outside scope. | Review findings and sign off under the operator’s process. |
| Authorize return to service | Outside scope. | Remains with authorized personnel. |

## 8. Connect the criteria to the certification evidence

| Task | Evidence to retain | How it supports the decision |
| --- | --- | --- |
| 1.4 · Define | This dated plan, seven performance targets and the cost reporting requirement. | Fix the criteria before baseline testing. Document later changes with a reason and date. |
| 1.5 · Label | At least 15 realistic cases with reference findings, evidence, expected tools and refusal or escalation rules. | Ensure every acceptance measure has eligible cases. Include near-matches and deliberately missing data. |
| 4 · Build | Versioned corpus, model and tool settings, trace IDs, ranked passages, final outputs, timing and usage. | Connect observations to a reproducible baseline. |
| 5 · Evaluate | Expand to [30–40 reviewed requests](#sample-size-and-task-5-coverage) and document generation and review. Read at least 20 full traces. Record failures and count 2–5 observed failure modes. | Score retrieval, behavior and final answers. Add a custom evaluation based on an observed failure. If using a model judge, hand-label at least 15 examples and report agreement. |
| 6 · Improve | Compare the baseline, an advanced retrieval change and a targeted harness or context change. Keep the same cases and document the exact differences. | Compare A1–A8, diagnostics, custom evaluation and regressions by case ID. Explain which cases got worse and why. |
| 7 · Hand off | Results against targets, at least two tested protections, limitations, production gaps and next steps. | Decide whether to iterate, stop or propose a supervised pilot. A prototype pass alone cannot establish operational readiness. |

**Example of a custom evaluation to consider after trace review.** If traces show the agent treating a hub part-number match as conclusive while skipping an exception, create paired cases that differ only in the evidence needed to evaluate that exception. Check that the agent changes its finding when warranted and cites the decisive provision. Use this check only if the observed failure justifies it.

### Evidence to carry forward

For each run, save the dataset version, corpus cutoff, live lookup results and timestamp, application revision, model settings, pricing date and reviewer. Freeze or replay the same live results for controlled comparisons. Test live freshness separately. For each case, connect the case ID to the expected and actual findings, evidence IDs, trace, latency, cost and failure notes.

Use a results table with one row per measure and version. For example, the following blank row defines the format without claiming a result.

| Run | Measure | Eligible count | Observed value | Target | Decision | Evidence |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Baseline | A1 | Pending | Pending | 100% | Unverified | Case IDs and traces pending |

**Reference points.** The [Week 5 challenge](../README.md) defines the deliverables. [FAA guidance on ADs](https://www.faa.gov/regulations_policies/airworthiness_directives) and [14 CFR § 121.380(a)(2)(vi)](https://www.law.cornell.edu/cfr/text/14/121.380) provide context for distinguishing regulatory research from the operator’s maintenance records. The performance thresholds are project decisions.
