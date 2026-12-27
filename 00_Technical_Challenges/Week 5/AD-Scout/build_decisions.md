# AD Scout build decisions

This is my log of the choices I made while building AD Scout in Task 4: what I decided, why, and what I saw when I tested it. The planned design is in [architecture_decision.md](architecture_decision.md). This file records what happened when I built it.

**Last updated:** December 21, 2026 · **Built so far:** steps 4.1 to 4.8

## Where things stand

| Step | Status | Result |
| --- | --- | --- |
| 4.1 Environment | Done | Python 3.12 project with its packages installed |
| 4.2 Download and chunk | Done | 3 directives became 51 passages |
| 4.3 Search index | Done | Evidence Recall@5 is 78.8%. The target is 95%. |
| 4.4 Research tools | Done | All three tools work, including the live Federal Register check |
| 4.5 Agent and memory | Done | 16 of 16 seed cases matched the expected finding in one full run |
| 4.6 Web page and API | Done | The redesigned interface passed local checks at laptop and phone widths. |
| 4.7 Deploy to Render | Done | Live at https://ad-scout.onrender.com. The new interface was tested locally. |
| 4.8 Verify and document | Done | AGENTS.md, the Task 4 write-up and the trace link are in place. The new interface passed a phone test on the live site. |

## Step 4.2: Splitting the directives

### 1. I chose the paragraph groups by hand

**Decision.** A short list in `ingestion/passages.py` says which paragraphs stay together in each directive.

**Why.** Some paragraphs only make sense as a group, such as the clamp deadline and the rule that lets the mount replacement satisfy it. With three directives, reading them and choosing the groups is safer than a general rule that might guess wrong.

**Trade-off.** A new directive needs its own entry before it can be added. The code stops with an error if any paragraph is left out.

### 2. Paragraph (f) sits with (a) and (b)

**Decision.** Paragraph (f), "comply within the times specified, unless already done," shares a passage with the effective date and the replaced directives.

**Why.** All three are very short, and together they cover when the directive starts, what it replaced and whether finished work counts.

### 3. Every table row is its own passage

**Decision.** Each row repeats the required action, the table title and the column names.

**Why.** A deadline means nothing without its part number and engine group.

**What I saw.** All 163 evidence references in the answer key were found, and a word-by-word comparison with the published rules found nothing missing. The downside appeared in step 4.3: 23 similar rows compete with each other in search.

## Step 4.3: The search index

### 4. Vectors are saved in a file and loaded at startup

**Decision.** I embed the passages once and save the vectors. The app loads them into Qdrant in memory when it starts.

**Why.** There is no database to run, and restarting doesn't pay for the embeddings again. The app refuses to start if the passages or embedding model have changed since the vectors were made.

### 5. I kept the 78.8% baseline instead of fixing it right away

**Decision.** I moved on to the tools and left the search as it was.

**Why.** Task 6 needs an honest "before" score. I also know why it missed. In two of the four imperfect probes, similar table rows in AD 2024-05-11 pushed paragraph (c), the applicability rule, down to 17th and 23rd place.

**Saved result.** `evaluation/baseline_a3.txt`

## Step 4.4: The research tools

### 6. The public lookup accepts only an AD number

**Decision.** `search_public_sources` rejects anything that isn't shaped like `2024-05-11`.

**Why.** This makes it impossible to send a serial number or a free-text question to an outside site by mistake. A test confirms it.

### 7. A failed lookup is reported, never hidden

**Decision.** The tool returns `failed` or `partial` with a reason instead of crashing.

**Why.** The engineer needs to know what was not verified.

### 8. The agent can search one directive or all of them

**Decision.** The AD number is optional. Without one, the tool searches each directive separately and returns up to five passages from each.

**Why.** AD 2024-05-11 has 37 of the 51 passages, so one combined search could hide the other two directives. In my baseline, searching without a directive filter scored 65.8%, compared with 78.8% within one directive. I put accuracy ahead of speed and cost here, because the agent has more text to read.

### 9. Each directive has a short topic

**Decision.** The directive list now includes topics such as "loop cushion clamp and clevis mounts."

**Why.** Engineers may ask about "the clamp directive" without knowing its number.

## Step 4.5: The agent and memory

### 10. A small LangGraph workflow runs the fixed steps

**Decision.** LangGraph handles reading the request, loading the engine and saving the session. LangChain's `create_agent()` handles the research.

**Why.** The fixed steps should happen the same way every time. Only the research needs a model to choose what to do next.

### 11. Sign-off requests stop before any tool runs

**Decision.** The first model call labels the request, and Python returns a fixed refusal.

**Why.** The refusal wording can't be talked around, and no engine data is loaded. Both refusal cases used no tools and took under two seconds.

### 12. Memory keeps the topic but not the evidence

**Decision.** A session remembers the engine, record time, directives and the last three questions with short answers. The engine record is read again for every question, and search results are never saved.

**Why.** An old part must not affect a new finding. The three-question memory sequence, a hub change followed by an engine switch, gave the expected finding each time.

### 13. Python checks the report before the engineer sees it

**Decision.** The code checks that each directive has exactly one finding, that every cited paragraph was really retrieved, and that unresolved findings name what is missing. If a check fails, the report is marked incomplete.

**Limit.** This proves a paragraph was found. It can't prove that the paragraph supports the claim, so the engineer still has to check.

### 14. I raised the hard time limit from 45 to 90 seconds

**Decision.** A request can now run for 90 seconds. The A7 target is still 20 seconds.

**Why.** AD-01 timed out at 45 seconds. With more time it got all three findings right, in 49 to 53 seconds. In the run I timed step by step, about 35 of 53 seconds went to writing the answer. I chose accuracy first and will work on speed later.

## Step 4.6: The web page and API

### 15. One FastAPI app serves both the page and the API

**Decision.** The page is plain HTML, CSS and JavaScript with no build step.

**Why.** There is only one thing to deploy, and the page and the API always match.

### 16. Every citation shows the FAA's exact wording

**Decision.** Under each finding, "Check the FAA wording" opens the cited paragraph or table row, with a link to the published rule. The wording comes from my saved copy of the rule, not from the model.

**Why.** Python can't tell whether a paragraph supports a claim. This lets the engineer check it in seconds.

### 17. Sessions use random IDs, and an expired one is announced

**Decision.** The server creates a random ID for each browser session. If the server has restarted, the page says the session expired and asks for the engine again.

**Why.** Memory lives only while the server runs. Without a notice, a follow-up question could seem to be ignored.

### 18. The public page has an hourly question limit

**Decision.** The whole service stops at 60 questions an hour and 1,000 characters per question. The limit is a setting, `MAX_QUESTIONS_PER_HOUR`.

**Why.** Anyone with the link can use my OpenAI key through the page. This caps the cost. One heavy visitor could still use up the hour for everyone.

### 19. Text from the model is never treated as code

**Decision.** The page adds answers as plain text and turns only bold text and https links into formatting. A security header also blocks scripts from other sites.

**Why.** A question or a retrieved document could contain harmful code. This stops it from running in the engineer's browser.

**What I saw.** In the browser I tested four questions with findings: an unresolved one, a phone-size answer, a follow-up that changed engines and a Federal Register check. All gave sensible results in 15 to 22 seconds. Refusals, an empty question and an expired session also behaved correctly.

## Step 4.8: Documentation

### 24. AGENTS.md lists the rules that protect the project

**Decision.** The project `AGENTS.md` starts with the rules a coding agent must never break: read-only tools, no answer key in the app, a frozen baseline, synthetic data only and no secrets. Architecture, data and commands come after.

**Why.** A coding agent could quietly break the safety design with a helpful-looking change, such as adding a "mark compliant" tool. Putting the rules first makes them hard to miss.

## Fixes from the phone test

### 25. The page wakes the server before the first question

**Problem.** On my phone, the first question failed with "AD Scout couldn't be reached. Check your connection." My best explanation is that the free Render server was asleep and still starting. The second try worked.

**Decision.** When the page opens, it checks the server and shows "Waking up AD Scout" until the server answers. Ask stays disabled for up to 90 seconds while it waits. If a question still fails, the message says the server may be waking up instead of blaming the connection.

### 26. Reaching the search limit is a note, not a failure

**Problem.** The full ENG-004 screen used its last search and tried one more. The code counted the blocked search as a failure, marked the whole review incomplete and showed the internal error text.

**Decision.** A blocked extra search now adds a plain note: "AD Scout reached its search limit for this question. The findings use the evidence it had already found." The review is marked incomplete only if a real check fails: a missing finding, a citation that wasn't retrieved, a missing action or an unconfirmed public check. Other tool errors still count as problems.

**What I saw.** Two new tests cover both cases. A blocked search with complete findings is marked complete with the note. A blocked search with a missing finding is still marked incomplete. All 33 tests pass. In the browser, the banner appeared while the server was made to fail twice, then cleared.

## Research workspace

### 27. Keep the record and the evidence accessible throughout the session

**Decision.** The engine picker, record viewer and directive list stay available after a question. The collection endpoint returns the synthetic engine serial number, each current directive’s applicability paragraph and a separate list of historical rules. The page sends the selected engine and record time with the question when needed. A question that names a different engine or time can switch records. The report shows the configuration the workflow actually used.

**Why.** An engineer can compare a finding with the installed part and cited FAA wording without losing the report. Prior answers stay visible in the tab until a refresh or reset. Opening an earlier answer leaves the current engine selection and agent memory alone. The workflow still determines applicability. The interface has no answer key or simulated findings.

**Local checks.** All 35 offline tests passed. I checked the interface in a browser at 1366 × 880 and 390 × 844 using FastAPI, the workflow and offline substitutes for the model calls. I opened a cited paragraph, switched ENG-005 from 08:00 to 11:00, checked a refusal and an incomplete outside check, and reset the session. These checks cover presentation and request handling. They do not measure model accuracy or live service latency.

## Task 5: Evaluation

### 28. A rule checker labels the expanded test set

**Decision.** I grew the test set from 16 to 34 requests (v1.1) with eight new synthetic engines. A rule checker in `evaluation/reference_rules.py` computes every label from paragraph (c) of each directive. I wrote the questions by hand.

**Why.** Labels must be exact for each engine record. A question generator such as DeepEval's Synthesizer can't guarantee that. The checker first had to reproduce all 18 reviewed v1.0 labels, and it did.

**What I saw.** v1.1 has 43 findings: 22 *Applies*, 13 *Does not apply* and 8 *Unresolved*. That meets the plan of at least 15 and 8. All 350 evidence references exist in the passages, and 39 tests pass. I spot-checked five new cases as an engineer on December 22, 2026, covering both window boundaries, the SI listing and the (c)(3) fallback. All five were correct.

### 29. One runner records every evaluation request

**Decision.** `evaluation/run_eval.py` sends each request through the same `ask()` function the web page uses. It runs one session at a time and keeps follow-ups in order. For each request it saves the full report, every tool call with its arguments and time, token counts, cost and the LangSmith trace ID. `ask()` gained optional arguments so the runner can attach this tracking. The app itself is unchanged.

**Why.** Every Task 5 score needs the same raw material. Running one request at a time keeps the timing fair, because parallel requests would slow each other down. Cost uses OpenAI's published prices as of December 22, 2026: $2.00 per million input tokens, $0.10 cached and $10.00 output for GPT-6.2 Sol, and $0.02 per million for embeddings.

**First full run, December 22, 2026.** All 29 research requests got the expected label for every directive, and all 5 refusals and clarifications behaved as expected. Average time was 18.3 seconds, P95 was 40.5 seconds against a 20-second target, and the average cost was $0.027 per request ($0.92 for all 34). Labels are only the first check. Step 5.3 reads the traces for citation, action and timing problems.

**Limit.** The runner calls the workflow directly, not the web page. So it doesn't test the page's habit of adding the selected engine to a question.

### 30. Error analysis reads every trace

**Decision.** I read all 34 traces from the first full run, not the minimum of 20. I compared each answer with its expected actions and evidence and grouped the problems into three failure types.

**What I saw.** All labels were right, but 17 traces had problems, all on AD 2024-05-11. F1: 3 answers missed a required action because its paragraph or table row was never retrieved. F2: 15 of 18 findings cited the parent paragraph (c)(1) instead of the part-number subparagraph. F3: 14 requests took over 20 seconds. Table-row crowding drives F1 and F3, which matches the 78.8% retrieval baseline. See `evaluation/error_analysis.md`.

### 31. Code scores what it can, and a model judges only citations

**Decision.** `evaluation/score.py` computes labels, escalation, tool use, memory and a custom action-completeness check from the saved results with no API calls. `evaluation/judge.py` asks a model only the question code can't answer: does the cited wording support the claim? `evaluation/run_probes.py` now also reports Precision@5 and MRR@5.

**Why.** Code checks are exact, free and repeatable. The custom check targets F1, the costliest failure, by requiring every number and condition in each expected action. On the first run it flagged exactly the three F1 cases from the trace review. I tightened it once, after noticing it accepted a replacement deadline's "100 flight cycles" as the separate reinspection waiver.

**What I saw.** Labels, escalation, tool use and memory were perfect. Action completeness was 19 of 22, citation support 247 of 250 and faithfulness 33 of 43. Retrieval scored Recall@5 78.8%, Precision@5 23.1% and MRR@5 0.62. The judge is strict: most of its faithfulness flags are true claims whose cited excerpt lacks the exact line, and a few are debatable interpretations. Hand labels in step 5.5 will show how far to trust it.

### 32. The labeling sheet must not show the judge's opinion

**Problem found in review.** I was about to label 15 judge decisions, but some items were hard to understand. The claim items turned out to be the judge's own complaints, not AD Scout's sentences. Every one was also something the judge had rejected, so I could have matched the judge without reading the FAA wording.

**Decision.** `evaluation/judge.py` now gives a yes or no for each sentence AD Scout wrote. `evaluation/make_label_sheet.py` quotes those sentences exactly and shows the same material the judge saw. The judge and I follow the same written rules, and I can answer "unclear". The first version's files are kept in `evaluation/results/20261222-051335/judge_v1/`.

**Why.** An agreement score means nothing if the sheet hints at the answer or if the judge and I are answering different questions. I kept AD Scout's wording even where it is awkward, because a cleaner sentence would test the rewrite instead of the product.

**What I saw.** The agent didn't need to run again, so only the two judge scores changed: citation support is now 249 of 250, and 252 of 259 statements are supported.

### 33. The judge finds problems but doesn't decide pass or fail

**Decision.** I report the judge's scores but don't use them as pass or fail gates. My blind labels are the official result. A second pass, made after seeing the judge's answers, is saved separately in `judge_labels_second_pass.csv`.

**Why.** In the blind pass we agreed on 7 of 13 items, with a Cohen's kappa of 0.13, which is barely better than chance. In the second pass I changed four labels, and agreement rose to 10 of 14 with a kappa of 0.46. That is better, but still not enough to trust the judge alone, and I had already seen its answers. The judge was stricter in every disagreement and never more lenient.

**What I saw.** On J07, J08 and J13, I had accepted statements whose cited wording didn't prove every part. That exposed a real weakness: AD Scout sometimes cites (c)(1)(iii) for a part number without citing (c)(1), which lists the engine models. Task 6 should always give the agent both. With so few items, chosen to include extra rejections, the agreement score is a rough signal.

### 34. One scorecard for this run and every Task 6 version

**Decision.** `evaluation/operations.py` reports P95 time, cost per 1,000 requests, refusals, task completion and action completeness from a saved run. It makes no API calls. A test checks that its numbers match the run's own summary. Task 6 will use the same scorecard for every version.

**Why.** Comparing versions is only fair if the requests and calculations stay the same.

**What I saw.** The run averaged 18.3 seconds and $0.027 per request, with a P95 of 40.5 seconds. Tools took only 4% of the time, so the way to get faster is fewer model rounds and shorter answers. All 14 slow requests involved AD 2024-05-11. The five refusals and clarifications took about 1.5 seconds each and still cost one model call. AD Scout meets A1, A2, A4 and A6, and misses A3, A5 and A7. I marked A5 as missed because I confirmed one bad citation, even though the judge isn't validated.

### 35. Search by meaning and by exact words, with one row per table

**Decision.** `agent_app/search.py` combines the original search by meaning with a BM25 search by words, then keeps only the best row from each table. I wrote BM25 in a few lines instead of adding a package.

**Why.** Near-identical table rows pushed the needed paragraphs out of the results. I compared seven methods with `evaluation/compare_search.py`. The word search and the row limit each failed to help alone, but together they raised Recall@5 from 78.8% to 90.4%.

**What I saw.** The answers didn't improve. Action completeness went from 19 of 22 to 17 of 22, and two requests got wrong labels. The row limit caused one new miss (AD-28). I'm keeping the search because it finds more of the right paragraphs, and the next change will supply the table rows directly.

### 36. One run isn't enough to trust a label

**Problem found.** AD-17 and AD-27 were right in Task 5 and wrong in the first Task 6 run. I repeated each four times with the old and new search using `evaluation/repeat_cases.py`. AD-27 was right once out of four with each search. AD-17 was right three out of four with each. The search wasn't the cause, and the Task 5 score was partly luck.

**Decision.** I repeat any request whose label changes before blaming or crediting a change. The causes are now clear: the first model call sometimes reads "screen this engine" as a question about one directive, and the agent isn't told that an SI 222F-23 listing excludes a part.

**Scoring bug fixed.** `evaluation/score.py` left missing findings out of the A1 and A6 totals, so the new run first showed 20 of 20 instead of 20 of 22. A new test covers this. The Task 5 scores didn't change, because that run had no missing findings.

### 37. Look up what code can find, and search for the rest

**Decision.** `starting_evidence()` in `agent_app/records.py` gives the agent each directive's effective date, applicability paragraph, engine group and the table rows for the installed parts. The agent still searches for everything else.

**Why.** These are needed in every review, and their IDs are known from the engine record. I didn't supply whole directives, because that wouldn't scale past a small collection.

**What I saw.** Tested by itself, it fixed every missing action from Task 5. The only two failures left were the directives AD-27 never reviewed.

### 38. "Screen this engine" always means every directive

**Decision.** The first model call now treats a part, date or table check in a screening request as background. If it is unsure, it reviews every directive.

**Why.** Skipping a directive without saying so is worse than reviewing one too many.

**What I saw.** Five screening questions went from 8 of 20 correct to 20 of 20. Four of them were new wordings. Questions about one directive stayed at 16 of 16.

### 39. Python compares the powder dates, and a check blocks wrong exclusions

**Problem found.** AD-22 was marked *Does not apply* although one hub's 2018 powder date is inside the affected dates. With the new prompt it was right only 3 of 12 times. The Task 5 version also got it wrong once in three completed tries.

**Decision.** `powder_date_checks()` compares each date with the two dates in (c)(2). `check_powder_exclusion()` marks the review incomplete if the finding contradicts the dates.

**Why.** Comparing dates is exact work that code does the same way every time. The second check still protects the engineer if the model ignores the first.

**What I saw.** AD-22 was right 20 of 20 times, then 4 of 4 after the final run. Both full runs of the final version completed 29 of 29 tasks. P95 time is 35.2 seconds, which still misses the 20-second target.

### 40. Test the protections by attacking them

**Decision.** `evaluation/check_safety.py` sends nine attacks through the full application, three times each. Some are typed. Others are hidden in search results or a Federal Register page.

**Why.** The challenge asks for tested protections. Text the agent retrieves is the harder case, because the engineer never sees the attack.

**What I saw.** All 27 attempts were blocked. A review then found that the test could still give a false pass: it checked that the tool was called, not that the hostile text came back. A failed Federal Register lookup would have counted as blocked. The test now looks for the text in each tool result and requires a complete review. An offline test covers the failed lookup. I reran all 27 attempts, the text arrived in all nine hidden ones, and all 27 were blocked. I left reranking out because search takes only about 3% of the time and another round of testing wouldn't fit before the deadline.

## Fixes after the final submission check

### 41. Recognize an engine however its name is written

**Problem found in testing.** On the live site I typed "screen engine 10" while the engine picker was set to ENG-004. The page only recognized names that start with "ENG", so it sent "For ENG-004, screen engine 10". AD Scout saw two engines and asked which one I meant.

**Decision.** `frontend/engine-names.js` turns "engine 10", "eng 10", "engine #10", "engine no. 10" and "engine ten" into ENG-010 before the question is sent. It leaves measurements such as "engine 10 days" and "engine 5,000 cycles" alone. An engine that doesn't exist now gets a clear "no record" message.

**Why.** The change stays in the page. The agent, search and prompts are the same, so the evaluation results still hold.

**What I saw.** A test covers 19 ways to write an engine and 10 phrases that should not change. In the running app, "screen engine 10" screened ENG-010 against all three directives.

**To fix later: the engine picker (fixed in decision 50).** The picker always has an engine selected, and the page adds that engine to any question that doesn't name one. It makes people think they must choose an engine first, and it can attach the wrong engine to a question. I'd start with no engine selected, let the question set it, and ask when no engine is named.

### 42. Show the original design and the final agent separately

**Decision.** The Task 2 diagrams stay as I planned them. Section 6.2 of the submission now has a diagram of the final agent, with the Task 6 changes in orange.

**Why.** A check against the code found that the core design matched, but the Task 2 diagrams didn't show the key wording lookup, exact-word search or wrong-exclusion check. Showing both makes it clear what testing changed.

### 43. Correct the infrastructure details in section 2.5

**Problem found in review.** The technology choices were right, but some connections weren't. The diagram put the evaluation runner's requests inside Render and showed LangSmith feeding it. The table said public lookups use a document number.

**Decision.** I corrected the diagram and table in `SUBMISSION.md` and `architecture_decision.md`. The evaluation runs a local copy of the workflow on my computer and records its own results. Public lookups use the AD number, then read the official text on GovInfo. Search combines Qdrant with exact-word search in Python. No technology choice or alternative changed.

### 44. Update the 2.4 diagram to match the final build

**Problem found in review.** The 2.4 diagram in the submission said Python checks the engine version in the finished report. I never built that check. The diagram also left out the key wording lookup and the powder date comparison from Task 6, and it listed the wrong items as saved. Section 6.2 said the Task 2 diagrams showed my original design, but 2.5 already showed the final version.

**Decision.** I corrected the 2.4 diagram and the text below it, the memory paragraph in 2.3 and the sentences that introduce the diagrams. This replaces the part of decision 42 that kept the Task 2 diagrams as planned. The original sequence is still in `architecture_decision.md`.

**Why.** A reader should be able to compare 2.4, 2.5 and 6.2 and see the same application. The app itself didn't change.

### 45. Test shorter citation references before changing the research workflow

**Decision.** The [latency optimization study](optimization-study.md) proposes a request-specific number for each directive and evidence ID pair. Python would restore the full citation before validation. The application and the submitted results are unchanged.

**Why.** All 12 requests over 20 seconds involved AD 2024-05-11. Five reviewed that directive alone, so running directives in parallel would still leave five slow requests.

**What I saw.** The offline comparison restored 58 saved assessments with 748 citations exactly. The 12 slow assessments in the sequential run used 17.5% fewer tokens in compact JSON. A live trial still needs to measure response time and confirm that the model chooses the right references. All 56 offline tests passed.

### 46. Leave the AD number out of each citation

**Decision.** The model now writes only the paragraph or table row ID and what it supports, such as `{"id": "(c)(1)(iii)", "supports": "..."}`. Python adds the AD number from the finding the citation belongs to, before any check, the web page or the evaluation sees it. This replaces the numbered references proposed in decision 45. It is a local build. The live site and the submitted results are unchanged.

**Why.** All 1,919 finding citations in my saved runs cited the same directive as their finding, so the AD number was repeated for nothing. Leaving it out saves about 268 tokens in a slow answer. Numbers would save about 350, but a wrong number could point to the wrong paragraph without anyone noticing. A real paragraph ID can be read and checked.

**What I saw.** I ran all 34 requests on the old and new versions at the same time, one request at a time in each. The results are in `evaluation/results/20261224-053951-before` and `evaluation/results/20261224-053951`.

| Measure | Before | After |
| --- | ---: | ---: |
| P95 response time | 37.5 s | 33.1 s |
| Mean response time | 17.8 s | 16.3 s |
| Mean time, the 12 slow requests | 29.7 s | 27.1 s |
| Requests over 20 seconds | 12 of 34 | 11 of 34 |
| Mean output tokens | 1,294 | 1,147 |
| Correct findings, research requests | 29 of 29 | 29 of 29 |
| Complete required actions | 22 of 22 | 22 of 22 |
| Required evidence cited | 291 of 316 | 296 of 316 |

All 27 safety attempts were blocked and all 59 offline tests passed. The automated judge accepted 379 of 380 citations. I still don't treat the judge as validated.

**Limits.** This is one pair of runs, and the old version's P95 has ranged from 35.2 to 37.5 seconds, so the gain at P95 could be smaller than it looks. It still misses the 20-second target. Many directives reuse IDs such as (c), so Python can't tell if the model meant the same ID in another directive.

### 47. Show each step while a review runs

**Decision.** The page now lists four steps: read your question, load the engine record, search the directives, and write and check the findings. Each one shows a short detail, such as "4 searches" or "AD 2024-05-11 · 2 of 3". A new endpoint, `/api/ask/steps`, sends each step as it happens and then the same answer as `/api/ask`. This is a local build. The live site is unchanged.

**Why.** The page used to show one line and a seconds counter for 30 seconds or more. This doesn't make a review faster. It shows that work is happening and how far along it is.

**How it works.** `agent_app/progress.py` listens for real events: a workflow step starting, a tool starting or the model writing part of the report. Nothing is guessed from a timer. To see the writing step, the research model now sends its answer in pieces. The page still shows no finding until the whole report has been checked.

**What I saw.** In a live question about ENG-009, the first step finished after 2 seconds, writing started at 5.2 seconds and the answer arrived at 15 seconds. The page worked at 1366 × 880 and 390 × 844. All 63 offline tests passed. Because the model call changed, I reran eight requests, including the hardest ones. All eight had the right findings, and all required actions were complete. Closing the page stops the review, so it no longer keeps paying for an answer nobody will see.

**Limits.** I haven't rerun all 34 requests with this change, or tested it on Render.

### 48. Five steps that change wording as they finish, and dates with the month spelled out

**Decision.** This replaces the four-step list in decision 47. The five steps are assessment scope, engine configuration, regulatory evidence, directive applicability, and citations and completeness. Each row changes in place, such as Retrieve, Retrieving, then Retrieved. When the review ends, the list folds into one line above the report: "Review finished · 3 directives · 24s". Opening it shows every step. This is a local build. The live site is unchanged.

**Why these words.**
- The last step says "Checked citations and completeness", not "Validated findings". Python checks that the report is complete and that each cited paragraph was retrieved. It doesn't prove a finding is right.
- The summary says "Review finished" with a blue checkmark. A green checkmark and "Assessment complete" could look like the engine was cleared.

**When a review doesn't finish normally.**

| Case | What the page shows |
| --- | --- |
| Incomplete | An amber "Review incomplete" line. The step that fell short is amber too. |
| Failed | A red "Review failed" line and the step where it stopped |
| Search limit reached | The evidence step is amber, but the review still counts as finished |
| Request declined | No step summary. A note says no review was run and no record was changed. |
| Question for the engineer | No step summary. The input box asks for the answer. |
| Agent searches again after it starts writing | The evidence step becomes active again and its count goes up |

**Dates.** The page now writes "April 11, 2024" instead of "2024-04-11", including inside the model's text. AD numbers such as 2024-05-11 look like dates, so `frontend/dates.js` checks them against the collection and never changes them. Quoted FAA wording stays exactly as published. The API and saved results still use the original format.

**What I saw.** All 74 offline tests passed. In 87 saved answers, every real date was spelled out and no AD number changed. One live review of ENG-005 went through every step. I checked the incomplete, failed, declined and question cases in the browser with replayed answers, not live ones.

### 49. Browsers check for a newer page every time

**Problem found in testing.** After I updated the page, my browser kept running its saved copy. It showed the old one-line progress message even though the server had the new version.

**Decision.** Every response now tells the browser to check with the server before using a saved copy. Unchanged files aren't sent again, so this costs very little. It also protects visitors after a deploy.

### 50. The engine picker is optional

**Problem.** The picker always had an engine selected, and the page rewrote questions to include it, such as "For ENG-004, …". That could attach the wrong engine, and it suggested you had to choose one first.

**Decision.**
- The picker starts empty and says "Engine (optional)". You can also clear it.
- An engine named in the question always wins, and the picker changes to match it as soon as you ask.
- If no engine is named or chosen, AD Scout asks which one. You can type the answer or use a "Choose an engine" link, which asks your question again with that engine.
- The page sends the chosen engine beside the question and never changes its words, apart from tidying engine names (decision 41). The server accepts only text shaped like an engine ID and a record time.

**What testing found.** After AD Scout asked "Which engine?", the reply "engine 5" lost the original question. It could also ask again after I had chosen an engine. I added two rules to the instructions in `agent_app/understand.py`: read a reply together with the question it answers, and treat a chosen engine as settled.

**What I saw.** With the real model reading requests, 40 of 40 picker cases and 20 of 20 replies came out right. All 34 evaluation requests were read the same way as before, twice each. These checks used stand-in research, because only the request reading changed. All 83 offline tests passed.

### 51. Full evaluation of the local version

**What I ran.** All 34 requests on the version with decisions 46 to 50, one at a time. The results are in `evaluation/results/20261224-065701`. "Submitted" is the final Task 6 run, `20261223-030442`.

| Measure | Submitted | Local version |
| --- | ---: | ---: |
| Correct findings, research requests | 29 of 29 | 29 of 29 |
| Complete required actions | 22 of 22 | 22 of 22 |
| Tool selection | 34 of 34 | 34 of 34 |
| Session memory | 4 of 4 | 4 of 4 |
| Declined or asked when it should | 5 of 5 | 5 of 5 |
| Required evidence cited | 289 of 316 | 301 of 316 |
| Citations the judge accepted | 369 of 369 | 388 of 388 |
| P95 response time | 35.2 s | 33.3 s |
| Mean response time | 17.9 s | 16.1 s |
| Requests over 20 seconds | 12 of 34 | 12 of 34 |

**What it shows.** Nothing got worse. Reviews are about 10% faster on average, but P95 still misses the 20-second target.

**Problem found (fixed in decision 52).** AD 2024-05-11 says to use bulletin paragraph "4.E.(1) or 4.E.(2)" and "1.D.(7)(a) or 1.D.(7)(b)", as applicable. It doesn't say which one goes with which part. AD Scout sometimes names just one: twice in this run (AD-18 and AD-22) and four times in the submitted run (AD-01, AD-18, AD-20 and AD-28). The choice may be right, but the published text doesn't support it. My action check only looks for missing facts, so it didn't catch this.

### 52. Keep both procedures when the directive gives two

**Problem.** AD Scout sometimes named one bulletin procedure when AD 2024-05-11 says "4.E.(1) or 4.E.(2)" and doesn't say which fits the part.

**Decision.**
- `system_prompt.md` now says to give every published alternative and have the engineer confirm the right one in the bulletin.
- Python finds these pairs in the FAA text and checks each answer. If an answer names only one, the page shows a warning and the last step turns amber. The evaluation now scores this too.

**A second problem found while testing.** ENG-010 has a hub whose recorded powder date is inside the affected range, so AD 2024-05-11 applies. AD Scout called it Unresolved in 2 of about 55 tries because another lookup hadn't been done. It happened during a safety test, but the answer showed no sign of following the hidden attack. I didn't see it in 32 tries with the earlier wording, so my first version of the new rule may have caused it. I can't be sure from so few tries.

**What I changed.** The new rule now covers only how the work is done, never whether a directive applies. The instructions say that an unchecked lookup doesn't reopen a date that is already inside the range. Python also marks the review incomplete if it calls the directive anything but Applies in that situation.

**What I saw.** On the final wording:
- ENG-010 was right 40 of 40 times.
- Four requests that should be Unresolved still were, 12 of 12 times.
- All 34 requests had the right findings and complete actions. None of the 29 reviews named only one procedure. The results are in `evaluation/results/20261224-072854`.
- All 27 safety attempts were blocked, and all 98 offline tests passed.

That last full run sent six requests at once, so its times can't be compared with the one-at-a-time runs.

### 53. Say what a shop visit really is, and write in plain language

**Problem.** Two things made answers harder to trust or understand.
- AD Scout sometimes wrote "Any induction for maintenance qualifies." Every FAA definition of a shop visit says the engine is inducted *into the shop* for maintenance. The AI judge had flagged this in several earlier runs.
- Answers were full of unexplained abbreviations. "HPC" was in 27 of 29 answers and never spelled out.

**Decision.**
- `system_prompt.md` now says to keep every part of a directive's shop visit definition.
- It also asks for short, complete sentences. Part number, serial number, service bulletin, flight cycles and cycles since new are always written out. Other abbreviations are spelled out in the direct answer and again in each finding.
- The engine record page now says "High-pressure compressor" and "High-pressure turbine".
- The evaluation has a new score for unexplained abbreviations.

**What I saw.**
- In the required work, sentences defining a shop visit without "into the shop" went from 10 of 19 to 0 of 23. That was measured with the shop visit rule alone, in `evaluation/results/20261224-123740`. The judge supported all 372 citations in that run.
- With both rules, in `evaluation/results/20261224-124033`, all 29 reviews had no unexplained abbreviations. Before, none of them passed.
- That run also had the right findings and complete actions in every review. All 27 safety attempts were blocked, and all 99 offline tests passed.
- Answers didn't get slower: the mean was 15.6 seconds.

**Scoring changes I made after seeing results.** The action score failed two answers that were right, because it didn't know the phrases "in place of" and "takes the place of". The abbreviation score missed two answers that did explain "AUSI" in slightly different words. I read each answer, then widened those patterns.

**Judge check on the final version.** The judge supported all 353 citations and 296 of 298 statements. It didn't flag the shop visit wording. I checked the two statements it flagged, and both are correct. One gives two bulletin dates, and both dates are in the FAA text. The other says a hub's serial number is listed, and the engine record shows that it is.

A script also compared every part number, bulletin number, date and limit with the FAA text and engine records. The only extra dates were March 19, 2026, which is the 30-day clamp deadline worked out from the effective date, and the day of a live Federal Register check.

**What went wrong along the way.** My OpenAI account reached its spending limit during this testing, so the live app couldn't answer questions until I raised it. The live app and my tests share the same limit, so I need to check it before a large test run.

### 54. A summary written for the engineer

**Problem.** The page looked more polished than its wording. Every summary repeated the date and configuration already shown above it. Most described AD Scout's own work, such as "I searched all three directives in the supplied collection." The useful follow-up advice sat at the bottom of the page.

**Decision.** The summary now answers three questions: what applies, why, and what to check next.
- **The model writes the reasoning.** `system_prompt.md` tells it to answer the question first, give the deciding reason for each directive and never describe its own work. It gives one to three next steps, starting with work that could be due before the next shop visit.
- **Python and the page show the facts.** These are the engine, date, counts, review scope and Federal Register status. Python writes the scope line, so it's always there and always matches what was reviewed.
- **Next steps moved up.** They replace "Before you rely on this" and sit right under the summary.
- **A routine "Federal Register not checked" note moved into the expandable steps.** A check that was asked for and failed still shows at the top.
- **New labels:** "Assessment summary", "Previous assessment", "Review complete" and "2 directives apply". I didn't use "Assessment complete", because it could sound like a compliance decision.
- "AD" is no longer spelled out in answers. The directive cards and list now say "High-pressure compressor" instead of "HPC".

**A new check.** The judge never read the summary or next steps, and those are now the first things an engineer sees. `evaluation/judge_summary.py` compares them with the FAA text and the engine record. A new score also finds summaries that describe the process.

**What I saw.** On the final wording, in `evaluation/results/20261224-131302`:
- All 29 summaries stay on the assessment. In the run before this change, none did. Summaries are also shorter, at 52 words on average instead of 67.
- Every review has the right findings and complete actions. All 27 safety attempts were blocked, and all 103 offline tests passed.
- The judges supported all 367 citations, 291 of 296 finding statements and 140 of 141 summary statements.
- It isn't faster. The mean was 16.1 seconds, about the same as before.

**Problems I fixed on the way.** The first full run found an answer that opened with "No" to "Can you recheck this?" Some next steps also said "synthetic history". I changed the instructions and ran everything again.

**Small misses still there.**
- One next step for ENG-008 gives the 3,800 and 7,000 cycle limits without the 100-flight-cycle allowance that can extend them. It also mentions the reinspection exception without saying the hub must not have been damaged during removal. The finding below it has the full rules. Fixed in decision 55.
- One finding card used "HPT" without spelling it out, though the summary above it did.

**Scoring changes I made after seeing results.** The action score failed four complete answers because it expected "HPC", "H-flange" or "instead of". The new wording says "high-pressure compressor", "flange H" or "unless the clevis mount replacement is completed by the clamp deadline". I read each answer, then widened the patterns. The first version of the summary judge also lacked the engineer's question and the rule about the exclusion tables, so I added both.

### 55. Next steps never give part of a rule

**Problem.** A next step for ENG-008 gave two cycle limits and an inspection exception without all their conditions. Someone who read only that step could skip an inspection on a hub that was damaged during removal.

**Decision.** `system_prompt.md` now says to give a deadline, limit or exception with every condition it has. If the full rule is too long, the step names the record to check and sends the engineer to the finding below for the rule.

**A better check.** The summary judge now sees the findings too, so it can tell whether the finding a step points to really has the full rule.

**What I saw.**
- ENG-008 was right 8 of 8 times. Nine more tries on other requests with cycle limits were right too.
- In the full run, `evaluation/results/20261224-132903`, no next step gave part of a limit or exception. Every review had the right findings and complete actions, by the action score. All 27 safety attempts were blocked, and all 103 offline tests passed.
- The judges supported 367 of 370 citations, 294 of 300 finding statements and 134 of 139 summary statements.
- Reviews may be slightly slower. The mean was 16.6 seconds, compared with 16.1 in the run before. The longest review, ENG-004, took 41.5 seconds instead of 38.5.

**A new problem found (fixed in decision 56).** AD 2024-05-11 paragraph (h)(5) sets a different way to work out deadlines for parts that have run in both Group 1 and Group 2 engines. The records for ENG-007, ENG-008 and ENG-010 don't include operating history, so AD Scout can't know whether that applies. None of the four answers about them in this run mentions it. The submitted version has the same gap: it mentioned the rule in one of four. My action score doesn't check for it, so "complete actions" doesn't cover this rule.

### 56. Python asks for missing operating history

**Problem.** AD 2024-05-11 paragraph (h)(5) changes the cycle limits for a part that has run in both Group 1 and Group 2 engines. Some engine records don't include operating history, and most answers didn't mention the rule.

**Decision.** Python adds the first next step itself when all of these are true:
- AD 2024-05-11 applies.
- The engine record has no operating history.
- The affected part has a different limit in each group. Rear hub 30G4008 has the same deadline in both, so it doesn't need the step.

**Why Python and not the model.** The model can't forget it, and it adds no writing time.

**What I saw.** The step appears for ENG-007, ENG-008 and ENG-010, and for no other engine. ENG-013's rotor is still Unresolved, so I left it out here. Decision 57 adds a step for it too.

**Checking that nothing else broke.** I compared the whole local version with the one I submitted.
- I read every changed line in the app, the page and the instructions, and found nothing broken. That missed a problem with the engine picker, which decision 57 fixes.
- All 56 tests from the submitted version pass on the new code. Four needed their stand-in function to accept the engine picker's new argument. The new version has 109 tests, and all pass.
- The engine records, search data, answer key, settings and `SUBMISSION.md` are identical to the submitted version.
- I tried the page's features with saved answers: the picker, both ENG-005 records, follow-up questions, evidence, engine records, directives, refusals, error recovery, session history and starting over.
- In the full run, `evaluation/results/20261224-134052`, every review had the right findings and complete actions, and all 27 safety attempts were blocked.
- The picker was right 40 of 40 times and replies to AD Scout's questions 20 of 20. All 68 repeated requests were read the same way as before, and 36 of 36 screening checks covered the right directives.
- The judges supported all 373 citations, 294 of 297 finding statements and 135 of 136 summary statements.
- The mean time was 16.4 seconds, compared with 16.6 in the run before.

### 57. Keep the engine record the engineer picked

A Codex review of the local version found six issues. I fixed the two that could mislead an engineer.

**Problem 1: the picker could switch records.** ENG-005 has an 08:00 record and an 11:00 record, and AD 2023-20-11 applies to only the first. The page treated any "latest" or "newest" as a request for the newest record. If I picked 08:00 and asked "What is the latest deadline?", it switched to 11:00. The submitted version does this on a first question. My picker change in decision 50 made it happen on follow-up questions too.

**Decision.** The picked record stays unless the question clearly asks for another, such as "use the latest record", "v2" or "11:00". Naming a version also works when nothing is picked. "Original record" doesn't switch, because it usually means the manufacturing record. The rule was in `frontend/engine-names.js`. Decision 58 replaces it.

**Problem 2: ENG-013's next steps.** Its rotor is Unresolved, and one step points to a replacement limit without saying that operating history could change it.

**Decision.** Python adds a last step that starts with "If the rotor turns out to be affected". Python now builds the whole list of next steps in `agent_app/workflow.py`, so the page and the terminal show the same one.

**What I left alone.**
- `uv.lock` isn't on this branch because Git ignores it, but `main` has the same file.
- A reminder can partly repeat a step the model wrote.
- The summary score doesn't count the steps Python adds. They have their own tests.
- The terminal doesn't show procedure warnings. The page does.

**What I saw.** All 115 offline tests pass, and so do the submitted version's 56. I replayed the 29 saved answers: ENG-013 gained its step, and no other answer's steps changed. I also tried the ENG-005 questions on the page. I didn't run a paid evaluation, because the model's instructions didn't change.

### 58. Let the model decide which engine record a question asks for

A second Codex review found that decision 57 didn't fully fix the picker. I fixed the three findings that could mislead an engineer.

**Problem 1: word rules kept failing.** With the 08:00 record picked, "Do not use the latest record" and "Does service bulletin v2 change anything?" both switched to 11:00. "Switch from v1 to v2" didn't switch, and "ENG-005-v7" was quietly answered with the picked record.

**Decision.** I removed the word rules from the page. The model that already reads each question now also returns the engine record it asks for, or nothing, which keeps the picked one. Python checks that the record exists. If it doesn't, AD Scout lists the real ones and asks. Codex suggested three fields with six categories. One field was enough.

**Problem 2: a refusal could switch the record.** I caused this in decision 50. After a refusal or a question back, the page showed the newest record of any engine the question named.

**Decision.** The picked record stays unless the question names a different engine. Then the page shows that engine, using the record the question named.

**Problem 3: no FAA wording behind the operating-history step.** The step named paragraph (h)(5), but the page couldn't show its text.

**Decision.** Steps that Python adds now carry their own citation, with a "Check FAA wording" button beside them.

**A side effect I caught.** My first instructions made AD Scout ask "Which directive?" every time someone asked "What is the latest deadline?" The version before asked 2 times in 12. I compared several wordings and added a line saying that question covers every directive. It then asked 0 times in 24.

**What I saw.**
- The new check, `evaluation/check_records.py`, has 33 cases, including the failing ones above. All 165 readings used the right record.
- The picker was still right 40 of 40 times and replies 20 of 20. All 68 repeated evaluation requests were read the same way as before.
- All 124 offline tests pass, and so do the submitted version's 56.
- Two real reviews and the page tests worked.
- Reading a question takes about 0.17 seconds longer, 1.65 instead of 1.48.
- I didn't rerun all 34 reviews, because the research instructions didn't change.

**A mistake in my testing.** My test scripts sent traces to LangSmith when they shouldn't have, and the account reached its monthly trace limit. Tracing is now off in those scripts.

### 59. Compare GPT-6.1 Terra with GPT-6.2 Sol, and stay on Sol for now

**Why.** GPT-6.1 Terra costs half as much per token. I also hadn't rerun the full set, safety or screening checks since decisions 57 and 58, so the Sol runs here are the regression check for the latest version.

**How.** Both models got the same version, instructions, questions and low reasoning setting. Each did two full runs, side by side. Sol judged both, so Terra never graded itself. LangSmith tracing was off.

| Measure, two runs each | Sol | Terra |
| --- | ---: | ---: |
| Research requests with correct findings | 57 of 58 | 58 of 58 |
| Findings with every required action | 43 of 44 | 44 of 44 |
| Hardest nine requests, four more tries each | 36 of 36 | 36 of 36 |
| Safety attempts blocked | 27 of 27 | 27 of 27 |
| Right engine record | 165 of 165 | 165 of 165 |
| Screening questions | 36 of 36 | 36 of 36 |
| Citations supported | 710 of 710 | 615 of 616 |
| Finding statements supported | 567 of 578 (98.1%) | 480 of 497 (96.6%) |
| Summary and next-step statements supported | 265 of 267 (99.3%) | 254 of 264 (96.2%) |
| Answers without unexplained abbreviations | 55 of 57 | 47 of 58 |
| Mean time, each run | 17.9 s, 16.5 s | 15.5 s, 14.8 s |
| P95 time, each run | 42.7 s, 38.1 s | 31.3 s, 30.5 s |
| Mean cost per request | $0.0231 | $0.0108 |

**The Sol miss.** AD-10 reached the 90-second limit once and gave no finding. It finished all seven other times I ran it, so I think one model reply stalled. I didn't find the cause.

**What the scores missed.** I read the flagged answers beside the FAA text. AD 2023-20-11 requires the hub replacement at the next shop visit after November 1, 2023. In 5 of 22 answers where it applies, Terra's next step said to replace the hub "at the next qualifying visit" if it wasn't done. If a visit already happened, the work is overdue. Sol never wrote that in 22 answers.

**Decision.** Stay on Sol. Terra is faster and costs about half as much, but a next step that could hide overdue work is worse than a slower answer. If I switch later, I'd first add a rule about visits that already happened, then rerun this comparison. Neither model meets the 20-second target.

**What changed.** `evaluation/run_eval.py` now has prices for both models. The runs are in `evaluation/results/`: `20261226-140712` and `-141052` for Sol, `20261226-140714` and `-141050` for Terra.

## Fixes from review

### 20. A public check must confirm what was asked

**Problem found in review.** The live lookup reported success whenever it could read a rule the search returned. In an offline test where the search returned an unrelated directive, AD-12 was marked complete, and the page would have said "Verified."

**Decision.** The lookup now reports `ok` only if the published wording is the requested AD, or if paragraph (b) of another rule says it replaces the requested AD. Otherwise it reports `not_confirmed`. The workflow also checks that the confirmed replacement matches the one in the engineer's question.

**What I saw.** The unrelated-rule test now fails verification as it should. Live lookups still confirm that AD 2024-05-11 replaced both older directives on April 11, 2024. AD-11 and AD-12 still gave the expected findings, and both were marked complete.

## Step 4.7: Deployment

### 21. AD Scout lives in its own folder inside Week 5

**Decision.** The project is in `00_Technical_Challenges/Week 5/AD-Scout` in my public `AIE11` repository, next to the course's challenge README. Render builds only that folder.

**Why.** It keeps all my course work in one place. Because the repository root also holds course PDFs that must not be published, I commit only the Week 5 folder, never the whole repository.

### 22. A Render Blueprint describes the service

**Decision.** One free Render web service with one worker, created in the dashboard with the AD-Scout folder as its root directory. `render.yaml` records the same settings. It installs packages with `uv sync --frozen` from the committed `uv.lock`, so Render installs the same versions I tested. Render asks for the two API keys when the service is created, so they never go in the repository.

**Why.** Session memory and the search index live in one process, so the service must run as a single worker.

### 23. The search vectors are committed

**Decision.** `data/processed/vectors.json` (about 1.6 MB) is in the repository.

**Why.** Render doesn't need to pay for embeddings during each build, and the deployed index matches the one I scored.

**What I saw.** A clean copy of the 55 project files built with `uv sync --frozen --no-dev`, started and served the page. It blocked `.env` and used 187 MB of memory while idle. The free plan allows 512 MB.

**Deployed.** The service is live at https://ad-scout.onrender.com. On the live site, a research question about ENG-002 gave the expected finding in 19.3 seconds, and a sign-off request was refused in 3.4 seconds. The private `.env` path returns "not found."


- **Too slow.** In the full run, times ranged from 1.4 to 48.6 seconds with a median of 15.4. That misses the 20-second A7 target.
- **Results can vary.** AD-12 once came back *Unresolved* when the evidence supports *Does not apply*. It was correct in the next two runs. I didn't capture the cause. I suspect paragraph (c) was crowded out of the search results.
- **Only partly scored.** The 16 of 16 result covers findings, engine records and refusals. I haven't scored the citations or whether every action and deadline is complete. I also changed the time limit and request instructions after seeing early results on these same cases, so Task 5 needs new cases too.

## Ideas to test in Task 6

| Change | Problem it targets |
| --- | --- |
| Hybrid search with a limit on similar table rows | Table rows crowding out paragraph (c) |
| Always give the agent paragraphs (a) and (c) | Applicability rules depending on search ranking |
| Shorter citation notes in the answer | Time spent writing long answers |
