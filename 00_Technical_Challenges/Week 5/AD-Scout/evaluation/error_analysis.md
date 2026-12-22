# Error analysis: run 20261222-051335

**December 22, 2026 · Evaluation set v1.1 · 34 requests · [Raw results](results/20261222-051335/results.jsonl)**

## How I read the traces

I read all 34 LangSmith traces from the first full run: every tool call and its arguments, the passages each search returned, the final findings, actions and citations. I compared each answer with its reference case: the expected label, the actions the directive requires and the paragraphs that support them.

**What passed.** Every one of the 29 research requests got the right label for every directive, all 43 findings. All 5 refusals and clarifications behaved as expected. No request used a forbidden tool, loaded the wrong engine or record version, or reported an outside check it didn't make. The three-turn memory sessions kept the right directive and engine.

**What failed.** 17 of 34 traces have at least one problem. All of them involve AD 2024-05-11, the powdered metal directive, with 37 of the 51 passages and three compliance tables.

## Failure types

| # | Failure type | How often | Effect on the engineer |
| --- | --- | --- | --- |
| F1 | **Missing required action.** The answer leaves out a required inspection or replacement limit, because the paragraph or table row stating it was never retrieved. | 3 of 7 requests where AD 2024-05-11 applies (3 of 29 research requests) | A planner could miss a replacement deadline or crack response. This is the most serious type. |
| F2 | **Imprecise part-number citation.** The answer cites the parent paragraph (c)(1) or (c) for a part-number match, instead of the subparagraph that lists that part number. | 15 of 18 findings for AD 2024-05-11 | The finding is right, but the engineer must search the paragraph to verify the part. |
| F3 | **Too slow.** The request takes longer than the 20-second target. | 14 of 34 requests (41%), every one involving AD 2024-05-11 | The engineer waits up to 52 seconds. P95 is 40.5 seconds. |

F1 and F3 share a cause. AD 2024-05-11 has 23 similar table rows, which crowd the paragraph the agent needs out of the top results (the same crowding behind the 78.8% retrieval baseline). The agent then runs more searches: an average of 5.4 tool calls on slow requests compared with 2.2 on fast ones. It also writes longer answers, about 2,000 output tokens compared with 860. Four slow answers (AD-01, AD-04, AD-20 and AD-22) add conditional HPT hub inspections from (g) and (h)(7) for serial listings the record doesn't contain. Those are correctly marked as conditional, but they add length.

## Notes on each failing trace

| Case | Types | Time | Note |
| --- | --- | ---: | --- |
| AD-01 | F2, F3 | 52.0 s | All three findings and actions are correct. Eight tool calls, the limit. Cites (c)(1) for the part numbers. Adds conditional HPT hub serial checks. |
| AD-04 | **F1**, F2, F3 | 33.8 s | Leaves out the IBR-7 replacement limit (5,000 cycles since new or 100 flight cycles after April 11, 2024). Table row T3:30G4407:G2 was never retrieved. |
| AD-06 | F2 | 13.2 s | Correct exclusion of all five parts. Cites (c)(1) instead of the part subparagraphs. |
| AD-07 | F2 | 15.6 s | Correctly separates the bulletin result from the powder test. Same citation issue. |
| AD-10 | F2, F3 | 37.6 s | One applies and two unresolved, correctly. Five tool calls. |
| AD-11 | F2, F3 | 23.2 s | Correctly follows AD 2022-19-15 to its replacement. Six tool calls. |
| AD-12 | F2, F3 | 20.3 s | Federal Register check verified the replacement. Just over the target. |
| AD-17 | F2, F3 | 27.8 s | Correctly treats the SI listing as an exclusion. |
| AD-18 | F2, F3 | 40.5 s | Correct IBR-8 actions. Eight tool calls, the limit. Cites (c) for the 2019 date. |
| AD-20 | F3 | 33.0 s | Correct boundary call on November 1, 2015. Seven tool calls. Adds conditional serial checks. |
| AD-21 | F2, F3 | 26.6 s | Finds the October 31, 2015 exclusion without being told. Keeps both hub findings open. |
| AD-22 | **F1**, F2, F3 | 29.2 s | Leaves out the HPT hub 2 replacement limit (5,000 cycles since new or 100 flight cycles after April 11, 2024). Row T3:30G6602:G2 was never retrieved. |
| AD-24 | F2, F3 | 22.6 s | Correct exclusions. Only two tool calls, so the delay is the long answer. |
| AD-26 | F3 | 20.3 s | Correct (c)(3) fallback, with precise citations. Just over the target. |
| AD-27 | F2, F3 | 26.8 s | Keeps the IBR-7 open, correctly. |
| AD-28 | **F1**, F2, F3 | 28.8 s | Leaves out the crack response and the 100-flight-cycle reinspection waiver. Paragraphs (h)(9) and (h)(10) were never retrieved. |
| AD-29 | F2 | 15.2 s | Correct memory handling, same directive on a new engine. |

The other 17 traces had no problems: AD-02, AD-03, AD-05, AD-08, AD-09, AD-13, AD-14, AD-15, AD-16, AD-19, AD-23, AD-25, AD-30, AD-31, AD-32, AD-33 and AD-34.

## What this means for the next steps

- **Custom evaluation (Task 5.4).** F1 is the costliest failure, so the custom check will test action completeness for AD 2024-05-11: every affected part's inspection, crack response and replacement limit must appear with its numbers.
- **Improvements (Task 6).** Hybrid search with a limit on similar table rows targets the crowding behind F1 and F3. Always giving the agent paragraphs (a) and (c), and the table rows for the installed part numbers, targets F1 and F2 directly.
