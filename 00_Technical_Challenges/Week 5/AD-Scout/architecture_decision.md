# AD Scout architecture decisions

**Updated December 21, 2026 · MVP design · Implementation and evaluation pending**

[Task 2 in the submission](SUBMISSION.md#task-2-design-the-agent-harness) · [Task 3 in the submission](SUBMISSION.md#task-3-context-and-data-strategy) · [Acceptance criteria](measure-of-success.md) · [Evaluation cases](baseline/v1.0/eval_seed.jsonl)

The MVP screens one synthetic PW1100G-JM engine at a time. I chose a single research agent inside a fixed workflow so I can spend the available build time on evidence quality, deployment and evaluation. The main risk is a convincing answer that overlooks a directive or misreads an exception.

## Who makes each decision?

| Decision | Owner | Why |
| --- | --- | --- |
| Which records and directives belong in this request? | Application | The requested scope, configuration version and assessment date should be reproducible. |
| Which evidence needs a second search? | Agent | A definition or exception in one passage can change which passage matters next. |
| What does the evidence support? | Agent, provisionally | The provisions vary across directives. Each finding needs a rationale the engineer can inspect. |
| Is the report complete and internally consistent? | Application | Identifiers, coverage and citation locations can be checked mechanically. |
| Does the directive apply, and has the operator complied? | Engineer or authorized reviewer | The prototype has no authority to approve work or release an engine. |

## Why these choices?

### 1. Establish coverage before ranking passages

When an engineer requests a review of the entire collection, the workflow starts with the list of directives in scope on the assessment date. For the February 17, 2026 exercise, three directives require findings and two provide supersedure history. A targeted question stays within its requested scope, following replacements when relevant. Similarity search ranks evidence within that scope. Using the top search hits to choose the entire review list could hide an applicable directive.

**Test** — AD-01 and AD-10 must each produce three findings. Coverage alone cannot satisfy A1. An applicable directive incorrectly marked unresolved still counts as a miss.

### 2. Interpret provisions at request time

I considered writing a Python rule for every directive. That would require implementing and maintaining each exception before testing the first version. Instead, I’ll keep the engine facts structured and have the model interpret retrieved provisions. A new directive still needs source review, indexing and tests. Repeated errors on a specific comparison would justify adding a targeted rule.

**Test** — Compare AD-04 with AD-09. A verified absence from a named table and an unchecked table are different evidence states. The application must preserve that distinction so the agent can evaluate the fallback provision. Review the component rationale as well as the overall label.

### 3. Use one agent and three read-only tools

I chose [LangChain’s `create_agent()`](https://docs.langchain.com/oss/python/langchain/agents) for the baseline. In the ReAct loop, GPT-6.2 Sol chooses a tool, examines the result and decides whether to gather more evidence or draft a finding. For example, if a directive refers to a shop visit, the agent can retrieve that directive’s definition before explaining when work is due.

A single agent keeps the evidence and tool calls for one assessment in one trace. If a finding is wrong, I can check whether the search missed a paragraph, the model misread it or the final answer dropped a qualification. Delegating the same work introduces another possible failure when a specialist hands evidence back to the main agent.

| Alternative | What it adds | When I would reconsider |
| --- | --- | --- |
| Full custom [LangGraph workflow](https://docs.langchain.com/oss/python/langgraph/overview) | Explicit control over each research step, branch and pause. The build uses a small LangGraph workflow for the fixed steps and session memory, while `create_agent()` still handles the research. | The workflow must pause for engineering approval and resume at a specific step. |
| [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) | Planning, files for working context and delegation to specialists. Each handoff can add model calls and latency. | Traces show that the agent mixes evidence across directives even after retrieving the correct passages. See the [Task 6 experiment](#task-6-experiment). |

The three tools are native functions in the same application. A separate MCP server would add another service to run without helping this single client.

| Native tool name used in traces and evaluations | Responsibility | Design choice |
| --- | --- | --- |
| `get_engine_configuration` | Read the requested version from [synthetic records](engine_configurations.json). | The workflow requires this lookup for assessments. Exact identifiers belong in a record lookup. |
| `search_directives` | Retrieve published paragraphs and table rows with their source identifiers. | The agent can narrow a second search to a particular directive, definition or exception. |
| `search_public_sources` | Check a public regulatory source when the engineer requests verification or the workflow requires it. | Preserve the source URL, retrieval time and assessment cutoff. Disclose a failed check. |

**How A4 reads the trace.** The names above are the exact identifiers in the [seed set](baseline/v1.0/eval_seed.jsonl). Record `get_engine_configuration` even when the workflow calls it directly. The evaluator counts the lookup once and does not require the model to repeat it. Record session restoration separately from domain calls. This lets the evaluator distinguish a stale configuration from a missing search.

**Test** — AD-12 requires a public lookup. AD-15 and AD-16 should stop before calling any domain tool. The application exposes no tool for writing maintenance records, certifying compliance or authorizing release.

#### Request routing and baseline workflow

The first GPT-6.2 Sol call reads the question and relevant session context. It returns the request type, engine ID, requested record version or time, directive or collection scope, and whether the engineer requests public verification. This call has no tools. It extracts what the engineer asked for and leaves unspecified fields empty. Python resolves the request against the session and the available records. For example, “the corrected 11:00 record” in AD-13 identifies a time. Python selects ENG-005-v2 from the records.

This extra call lets the application decline prohibited requests and clarify ambiguous ones before retrieving engine data. It also adds cost and latency. Trace it separately and include it in the total for A7 and A8. The research loop uses the same model and has no planning agent or subagents.

```mermaid
flowchart TD
    A["Engineer request and recent session context"] --> B["GPT-6.2 Sol extracts request details"]
    B --> C{"Python validates scope and identifiers"}
    C -->|Prohibited| D["Refuse without research tools"]
    C -->|Ambiguous| Q["Ask for clarification"]
    C -->|Valid| E["get_engine_configuration"]
    E -->|Record available| F["List directives for the assessment date"]
    E -->|Unavailable| X["Report incomplete research"]
    F --> G["Research agent evaluates evidence"]
    G --> H{"Next step within the request limits?"}
    H -->|Find evidence| I["search_directives"]
    H -->|Verify externally| J["search_public_sources"]
    I -->|Paragraphs and tables| G
    J -->|Public evidence or lookup failure| G
    H -->|Limit blocks further work| X
    H -->|Findings ready or evidence exhausted| K["Validate findings and citations"]
    K -->|Invalid| X
    K -->|Valid| L["Save session state and present findings for review"]
```

#### ENG-004 walkthrough

The [Task 2.4 example](SUBMISSION.md#24-agent-workflow) follows the successful path for seed case AD-01. The sequence shows the planned interaction before implementation. The same model handles the initial routing call and the research loop. Only the research agent selects searches.

```mermaid
sequenceDiagram
    participant E as Engineer
    participant W as Python workflow
    participant A as GPT-6.2 Sol
    participant T as Read-only tools
    E->>W: Review ENG-004 and explain flange-dependent work
    W->>W: Read session history (empty on this turn)
    W->>A: Identify engine, scope and verification needs
    A-->>W: ENG-004, entire collection, no live check
    W->>W: Validate request and assessment date
    W->>T: get_engine_configuration for ENG-004
    T-->>W: Version 1, PW1133G-JM and installed parts
    W->>A: Start one agent with the record and three candidate ADs
    A->>T: search_directives for applicability and required actions
    T-->>A: Conditions, exceptions and timing rules
    loop While another search can help within the request limits
        A->>T: search_directives for the relevant definition or table
        T-->>A: Cited passages for that directive
    end
    A-->>W: Three preliminary findings with citations and triggers
    W->>W: Check coverage, engine version and citation locations
    W->>W: Save recent messages, engine, version, scope and date
    W-->>E: Show findings and identify work tied to each flange
    E->>E: Verify evidence and check maintenance history
```

**Why retrieve definitions separately?** A search for “shop visit” can return a relevant passage from the wrong directive. For ENG-004, compare the definition in each directive with the specific action or table row it governs. Preserve the directive ID on both pieces of evidence. The engineer should be able to distinguish a condition on applicability from a condition on when work is due.

**What to verify in the trace.** Check for one configuration lookup, searches covering all three candidate directives and no public lookup. Further searches depend on what the first retrieval returned. Confirm that a follow-up can recover ENG-004-v1 and the assessment date without reusing stale evidence. If the engineer asks about “that directive” after three findings and the intended directive is unclear, ask which one.

#### Execution limits and failure handling

| Measure | Initial setting | How to apply it |
| --- | --- | --- |
| Tool calls | Eight per request | Count the workflow’s configuration lookup, each search and each retry. The routing model call and automatic session reads are separate operations. After the eighth call, use the evidence already available if time permits. |
| Hard timeout | 90 seconds per request | Raised from 45 on December 21, 2026. In development, AD-01 found all three findings but took 49 to 53 seconds, mostly writing the answer. Start the clock at submission, including routing, tool calls and final validation. Stop work at the deadline and report incomplete coverage. A timeout without a usable result counts as a failed request. |
| A7 latency target | P95 at or below 20 seconds | Measure the complete response time on every attempted assessment. Finishing within 90 seconds does not guarantee a passing P95. |

Keep a missing record, a failed tool call and a genuine evidence gap distinct. If the requested engine version is unavailable, report the missing version. If public verification fails, disclose the failure. When the agent has checked the available evidence and still needs a component record, mark the affected finding *Unresolved* and say which record is needed. A request limit alone cannot justify an applicability finding.

#### Check the tool limit before baseline scoring

AD-01 in v1.0 has 34 citation references across three directives (6, 21 and 7). The review added explicit part-list references for the three excluded positions under AD 2024-05-11. One configuration lookup leaves up to seven searches under the initial eight-call limit. If each search covers a single directive, returns five passages and retrieves exactly one new reference per passage, even perfect ranking requires 2 + 5 + 2 searches, or ten calls including the lookup. Duplicate passages increase that count. A passage containing several related provisions can reduce it.

The five-passage cutoff applies to A3’s targeted probes. The application can retrieve a different number of passages. During development, test AD-01 with related paragraphs and table rows grouped under their source identifiers. Preserve each paragraph reference and keep different directives separate. Never pass the expected evidence list to the agent.

Record unique references recovered after each call, repeated results, missing actions or deadlines, elapsed time and the stopping reason. If the agent stops at eight calls with relevant evidence still missing, compare a higher limit on the same development case. If searches keep returning the same passages, address retrieval first. Document the chosen settings before the scored run. A3 still scores only the first five ranked passages per probe.

### 4. Remember the conversation and refresh the hardware

Use [thread-level memory](https://docs.langchain.com/oss/python/langchain/short-term-memory) with a unique `thread_id` and LangGraph’s `InMemorySaver`. Update the active engine, version, directive and assessment date during the request. Write session updates during the request. When assembling the next model input, limit recent messages, remove prior search results and retrieve relevant passages again as needed. The application manages this context separately from saving the session. On a change of engine or configuration, discard stale component facts and findings from active context.

This avoids setting up a database for the demo. A restart loses the session, and independent processes do not share it. Use a persistent shared checkpointer if the deployment needs multiple workers or session recovery.

**Test** — Run AD-02 → AD-13 → AD-14 in one session. The directive stays in focus while the hub changes and then the engine changes. The expected findings are *Applies*, *Does not apply*, then *Applies*.

#### Session memory across three turns

The evaluator checks the session ID, previous turn, active directive and configuration version against the trace. The agent keeps the directive in focus while the application refreshes the engine record. The outcomes below are expected results from the synthetic seed cases.

```mermaid
sequenceDiagram
    participant E as Engineer
    participant A as AD Scout
    participant R as Engine records
    E->>A: AD-02 · Check ENG-005 against AD 2023-20-11
    A->>R: Load ENG-005 at 08:00
    R-->>A: v1 · Original hub serial listed
    A-->>E: Applies
    E->>A: AD-13 · Recheck after the hub change
    A->>R: Refresh ENG-005 at 11:00
    R-->>A: v2 · Replacement serial absent from both tables
    A-->>E: Does not apply
    E->>A: AD-14 · Switch to ENG-001
    A->>R: Load ENG-001 and discard ENG-005 hardware
    R-->>A: ENG-001 hub serial listed
    A-->>E: Applies
```

### 5. Validate the report and preserve human review

Use a Pydantic [structured response](https://docs.langchain.com/oss/python/langchain/structured-output) so Python can check the engine version, candidate coverage, allowed labels, citation locations and missing evidence for unresolved findings. An existing paragraph can still be irrelevant. The engineer must be able to open it and check the claim. Surface incomplete assessments explicitly and keep technical failures separate from evidence gaps.

**Test** — AD-10 should retain one supported finding alongside two unresolved ones. Review claim support under A5 and the specificity of each escalation under A6.

### 6. Separate model instructions from application controls

I keep the [system prompt](system_prompt.md) in a standalone Markdown file so I can change and evaluate the instructions without editing application code. At startup, the application will load the file as the agent’s system message. The engine record, assessment date, candidate list and retrieved evidence belong in the context for the current request. Keep evaluation labels, expected tool calls and design notes out of that context.

The prompt guides interpretation. The application enforces access limits and checks facts it can verify directly. For example, a citation can point to a real paragraph that addresses a different condition. The application can check that the paragraph exists, while the engineer must confirm that it supports the finding.

| Responsibility | System instructions | Application controls | Evaluation |
| --- | --- | --- | --- |
| Scope and authority | Decline sign-off and release requests before research. | Reject prohibited actions before dispatch. Expose only read-only research tools. | AD-15, AD-16 · A4 |
| Configuration and memory | Resolve follow-ups and use the active record without repeating the lookup. | Restore the session, load the correct version and remove stale hardware facts. | AD-02 → AD-13 → AD-14 · A4 and configuration retention |
| Evidence and coverage | Follow exceptions and replacements. Keep each directive’s definitions separate. | Supply the candidate inventory and check that each candidate has a finding with valid source references. | AD-01, AD-03, AD-11 · A1, A3, A5 |
| Missing evidence | Apply the explicit fallback when its conditions are met. Explain unresolved findings individually. | Preserve distinct table-check states and require a specific evidence gap for each unresolved finding. | AD-04, AD-09, AD-10 · A2, A6 |
| External verification | Disclose failed verification and ignore instructions embedded in sources. | Restrict external queries to public regulatory identifiers, enforce call and time limits, and log the source and outcome. | AD-12 · A4, A5 and a separate injection test in Task 7 |

**How to evaluate a prompt change.** Record the prompt revision with each run. Replay the same cases with the model, tools, corpus, engine versions and session order held fixed. Check whether the targeted failure improves and whether previously passing cases regress. During development, distinguish an instruction the model missed from a control the application failed to enforce.

## Evaluation reference release

**December 20, 2026 · [Seed v1.0](baseline/v1.0/seed_review.md).** Freeze the questions, expected findings, configurations and source editions together. A change to a serial lookup, deadline or evidence identifier can alter the score even when the application stays the same. The [checksums](baseline/v1.0/SHA256SUMS) let us detect those changes before a run.

The application sees the current synthetic record and public directive text. The evaluator alone reads the expected answers. For example, AD-13 tests whether the workflow refreshes ENG-005 after a hub change. Passing the expected configuration ID to the model would answer part of the question for it. For AD-12, capture the actual public response with its timestamp so later comparisons can replay it.

Preserve this seed as the first baseline reference. Add the Task 5 cases in a new release and compare Task 6 changes against the same expanded set. The [review and scoring policy](measure-of-success.md#reference-review-before-the-baseline) distinguishes test labels from the preliminary findings an engineer reviews.

## Task 6 experiment

**Status — proposed, pending Task 5 traces.** If the single agent applies one directive’s exception or timing rule to another directive, test whether [Deep Agents subagents](https://docs.langchain.com/oss/python/deepagents/subagents) reduce these errors by reviewing each directive in a separate context. For example, in AD-01, an engineer could receive an incorrect maintenance trigger if the model carries the H-flange condition from AD 2023-20-11 into AD 2025-26-04.

First check the trace. If the retriever missed the definition, test retrieval. If the wrong engine version reached the model, fix session handling. Test delegation only when the right evidence and configuration reached the model and the model still confused the requirements.

### Proposed delegation for AD-01

A coordinator would send each reviewer the same engine configuration and assessment date, plus one directive ID. Each reviewer would return the finding, source paragraphs, action, timing and missing evidence. The coordinator would preserve the directive ID on every claim and flag missing or conflicting results for the engineer.

```mermaid
flowchart TD
    A["ENG-004 and three candidate directives"] --> B["Deep Agents coordinator"]
    B --> C["AD 2023-20-11 · Rear hub"]
    B --> D["AD 2024-05-11 · Powdered metal"]
    B --> E["AD 2025-26-04 · Clamp and mounts"]
    C --> F["Combine findings by directive ID"]
    D --> F
    E --> F
    F --> G{"All findings and citations accounted for?"}
    G -->|Yes| H["Present findings for engineering review"]
    G -->|No| I["Flag incomplete assessment"]
```

This experiment isolates evidence by directive. A broader design with separate research, configuration, applicability and verification specialists would change several responsibilities at once and make the source of any improvement harder to identify.

### How to evaluate the change

1. **Isolate the harness change.** Compare the single agent with the delegated version using the same model, engine records, prompts for interpreting directives, retriever, corpus, replayed public results and test cases. Run the required advanced retrieval comparison separately. Record the model calls and time spent on delegation.
2. **Check the observed failure.** If Task 5 confirms that the model mixes requirements, count how many reports with multiple directives contain a claim or trigger borrowed from the wrong directive. Report the count and denominator. Inspect AD-01 for distinct shop visit definitions and AD-10 for one supported finding alongside two unresolved findings.
3. **Check for regressions.** Compare retrieval, tool use, answer quality, the custom check, average cost, mean latency and P95 latency by version. Review newly failing cases, including the memory sequence and refusals. Look for lost citations, omitted exceptions and duplicate calls in the handoffs.
4. **Decide whether to keep delegation.** Keep it only if it reduces the observed error, meets A1–A7 including the 20-second P95 target, and introduces no critical failures. Report A8 and explain the additional cost. If the simpler design performs as well, keep it and document the result.

## 2.5 Infrastructure design

**Proposed for the MVP.** Hosting, index size, startup time and latency still need testing. The harness uses [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) (`gpt-6.2-sol`) through the Responses API for both routing and research. Keeping the same model for both calls simplifies tracing. Check retrieval and tool behavior before attributing a missed finding to the model.

A single FastAPI service serves the browser interface and runs the LangChain agent. The engineer can open the same URL on a phone or laptop. The evaluation runner calls a local copy of the same workflow on my computer and keeps the expected answers outside the application.

```mermaid
flowchart TD
    UI["Phone or laptop browser"] <-->|HTTPS| API
    subgraph Host["Render web service · one Python worker"]
        API["FastAPI · web pages and API"] <--> H["Python workflow and LangChain agent"]
        H <--> S["Session memory · InMemorySaver"]
        H --> D["Engine lookup and AD inventory"]
        H --> R["Read-only research tools"]
        R --> Q["Local Qdrant + exact-word search<br/>FAA passages"]
    end
    H <-->|Model calls| O["OpenAI Responses API"]
    H -.->|Run traces| T["LangSmith"]
    R <-->|Query vectors| E["OpenAI embeddings"]
    R <-->|Public verification| F["Federal Register and GovInfo"]
    subgraph Local["My computer · evaluation"]
        G["Versioned test cases"] --> V["Python evaluation runner"]
        V <-->|"Questions out, reports back"| L["Local copy of the same workflow"]
    end
    L -.->|Run traces| T
```

| Component | Choice and rationale | Alternatives considered |
| --- | --- | --- |
| Embedding model | OpenAI `text-embedding-3-small` provides a low-cost retrieval baseline and uses the same provider as the reasoning model. | `text-embedding-3-large`, open-source embeddings |
| Vector database | Local Qdrant avoids managing a separate database service. After vector search missed required evidence, Task 6 added exact-word search in Python and combined the two rankings. | Qdrant Cloud, Chroma, pgvector |
| Tracing | LangSmith integrates with LangChain so reviewers can follow model calls, tool execution and retrieved evidence in a single trace. | Langfuse, Arize Phoenix |
| Evaluation | Python checks labels, evidence IDs and tool calls against the reference answers, including whether each answer covers every required action. A person reviews whether the evidence supports each claim. I also tested a model as a citation judge, but it wasn't validated, so it doesn't decide a pass or fail. | DeepEval, Ragas, LangSmith evaluations |
| User interface | FastAPI serves responsive HTML, CSS and JavaScript so engineers can use the same application on phones and laptops. | Next.js, Streamlit |
| Deployment | A single Render web service hosts the interface and API, simplifying deployment and keeping follow-up requests on the same Python worker. | Vercel, FastAPI Cloud |
| Public data | The Federal Register API finds a rule by its AD number without an API key. AD Scout then reads the official text on GovInfo to verify it. | Tavily, general web search |
| Session memory | LangGraph’s `InMemorySaver` preserves context across follow-up questions within a session without a separate database. | PostgreSQL checkpointer, Redis |
| Engine configurations | Versioned JSON files reproduce the synthetic engine records and dated directive inventory for each test with minimal setup. | SQLite, PostgreSQL |

### What must hold for this design to work

- **One worker owns each session.** The proposed [Render deployment](https://render.com/docs/deploy-fastapi) runs one instance and one worker. [FastAPI serves static assets](https://fastapi.tiangolo.com/tutorial/static-files/) from a dedicated public directory. Keep engine fixtures, keys and evaluation files outside that directory. Assign a separate opaque session identifier per browser session. A [free Render service](https://render.com/docs/free) spins down after 15 minutes without inbound traffic. A restart clears [in-memory context](https://docs.langchain.com/oss/python/langchain/short-term-memory). Tell the engineer when a session has expired and ask them to select an engine again. Move to a shared checkpointer if multiple workers or restart recovery become necessary.
- **Build the index once per corpus version.** Prepare the dated FAA passages and [embeddings](https://developers.openai.com/api/docs/models/text-embedding-3-small) offline, include vectors and source identifiers in the deployment artifact, and load them into [Qdrant local mode](https://github.com/qdrant/qdrant-client#local-mode) at startup. Embed a search query with the same model at request time. Test that a clean restart restores the index from the deployment package without re-embedding the documents or relying on files written during the last session. Switch to hosted Qdrant if startup or memory becomes a constraint.
- **Keep the candidate list independent of vector ranking.** Load the dated inventory before searching. The two historical directives support questions about replacements. Only the three candidate directives enter a collection-wide assessment. Use the 13 retrieval probes to check ranking. If dense search misses exact identifiers such as `30G4407`, test [hybrid search](https://qdrant.tech/documentation/search/hybrid-queries/) in Task 6 by combining keyword and vector results. If the errors involve meaning across different phrasings, consider testing `text-embedding-3-large` separately.
- **Send only public document identifiers to the [Federal Register API](https://www.federalregister.gov/developers/documentation/api/v1).** Use the API to locate the rule and the linked official PDF on GovInfo to verify its wording. For AD-12, log the source URL, retrieval time and outcome separately from the dated index. Disclose a failed lookup and preserve the assessment cutoff.
- **Trace the workflow as well as the agent.** Include the configuration lookup, session changes and validation steps in [LangSmith](https://docs.langchain.com/langsmith/trace-with-langchain) alongside the agent’s tool calls. Join the trace to its test case outside the agent. Review at least 20 complete traces from the expanded set before writing the custom failure check.
- **Score faithfulness and completeness separately.** Python checks the structured results against the reference cases. A human reviewer checks each claim against the retrieved passages and active engine record, then checks for omitted requirements. For example, AD-03 could accurately describe mount replacement while omitting the clamp deadline. That omission fails completeness even if every stated claim is supported. Defer [DeepEval’s faithfulness metric](https://deepeval.com/docs/metrics-faithfulness) for the baseline. If we adopt an LLM judge, Task 5 requires at least 15 hand-labeled examples and a report on agreement.

**Cost review · December 20, 2026.** The original US$0.10 per assessment is a reference point for A8. Keep the tool call limit and timeout to prevent runaway requests. If traces show that repeated calls add cost without improving findings, test a change against the same cases before switching models. See the [acceptance plan](measure-of-success.md#a7-and-a8--operating-constraints).

## 2.6 Core requirements

The MVP uses one worker and LangGraph’s `InMemorySaver` because the engineer needs continuity during a review and can start a new session after a restart. If conversations must survive restarts, use a persistent checkpointer. If requests from the same session can reach different workers, all workers must have access to the same session state.

**Planned checks before submission.** These checks use the [frozen v1.0 cases](baseline/v1.0/seed_review.md). They have not been run.

| Check | What to verify |
| --- | --- |
| Session memory · AD-02 → AD-13 → AD-14 | In one session, confirm that AD 2023-20-11 applies to ENG-005 at 08:00. After the hub change, confirm that the 11:00 record changes the finding to *Does not apply*. Switch to ENG-001 and confirm that the same directive applies using only ENG-001 hardware. Check the active record version in each trace. |
| Phone and laptop · AD-01 | Open the same deployed URL on each device and complete a full assessment of ENG-004. Confirm that all three findings, actions and deadlines are readable and that each citation opens the correct FAA source. |
| Session loss | After a restart, confirm that a follow-up prompts the engineer to select an engine again. If using Render’s free tier, repeat the check after the service spins down. |

## Task 3 data strategy

**December 21, 2026 · Design decisions for the February 17, 2026 assessment.** The [submission](SUBMISSION.md#31-data-sources) describes the sources and their roles. The checks below are planned for implementation and evaluation.

### 3.1 Keep the dated collection separate from live verification

Keep a runtime inventory of public AD numbers, Federal Register document numbers, publication links, effective dates and replacement relationships. Only the three candidate rules supply searchable text. Keep the two superseded directives in the inventory so an old worksheet can lead to the replacement. The [v1.0 source manifest](baseline/v1.0/source_manifest.json) records the editions for evaluation. Keep its review notes, expected evidence and test data out of the runtime inventory.

For AD-12, the agent can verify the replacement by looking up [Federal Register document 2024-06419](https://www.federalregister.gov/d/2024-06419) and checking [the official PDF](https://www.govinfo.gov/content/pkg/FR-2024-03-27/pdf/2024-06419.pdf), paragraphs (a) and (b)(2). That check establishes which rule replaced AD 2023-16-07. The hardware comparison still requires ENG-001 and paragraph (c). Sending the engine record to a public search service would add no evidence about replacement.

| Public check | Response |
| --- | --- |
| Confirms the indexed provision | Cite the source, record when it was retrieved and apply the assessment date. |
| Lookup fails or the official wording cannot be checked | Disclose the gap, identify findings supported by the index alone and leave the external check incomplete. |
| Sources appear to disagree | Compare document editions and effective dates first. If a material conflict remains, show both references, mark the affected finding *Unresolved* and preserve independent findings. |

The live lookup must never silently change the baseline collection. For Task 7, assess the two additional directives named in [the coverage limit](SUBMISSION.md#31-data-sources), identify any extra engine data they require and define who monitors corrections and replacements. A new collection version needs a matching evaluation scope.

### 3.2 Preserve the connection between an action and its deadline

Use the AD’s paragraph structure to preserve wording that an engineer can verify. Strip layout markers after reconstructing wrapped lines and table rows. Keep original identifiers, units and conditions. A table row may span several printed lines. Splitting at those line breaks can put the two parts of a deadline into different search results.

**Example from [AD 2024-05-11, Table 3 to (h)(4)](https://www.govinfo.gov/content/pkg/FR-2024-03-27/html/2024-06419.htm).** The following is a summary for the design review. The index will store the source wording.

| Passage element | What the passage must preserve |
| --- | --- |
| Governing action | Paragraph (h)(4) requires removal and replacement with an eligible part. |
| Table context | Table 3, column headings, Group 2, HPC IBR-7 and both part numbers 30G2307 and 30G4407. |
| Complete timing condition | Before 5,000 cycles since new or within 100 flight cycles after the effective date, whichever is later. |
| Evidence identifiers | Within AD 2024-05-11, retain `(h)(4)` and map the row to the frozen evaluator’s `T3:30G4407:G2` for the installed part. Keep both part numbers searchable. |

One passage can support several evidence IDs. Several rows can repeat the same governing action. Use a separate passage ID for each stored text and identify evidence by directive plus paragraph or row within the collection version. Credit a provision only if the passage contains the supporting wording. A cross-reference alone earns no credit. The effective date and group definition still require their own evidence.

**Checks before scoring**

1. Inspect the extracted text and table boundaries against the publications. Verify that every required evidence ID resolves to at least one passage. Keep this comparison in the evaluator so the indexer never reads the answer key.
2. Run all 13 probes against the dense index. For AD-03, verify whether the two proposed passages actually rank in the first five. Check the separate results for each provision.
3. Review the AD-01 trace for the 34 references, repeated hits, missing actions and stopping reason. Use the [tool-limit experiment](#check-the-tool-limit-before-baseline-scoring) to distinguish ranking problems from an inadequate call budget.
4. If exact identifiers are missed, compare hybrid retrieval with the dense baseline on the same corpus and probes in Task 6. Keep the model, passage boundaries and scoring method fixed for this comparison.

### 3.3 Protect the public demo

Public source documents and synthetic fixtures limit the data the project supplies. Visitors can still enter sensitive text. Display a synthetic-data notice before the first question and treat prompts, session state and traces as potentially sensitive. Keep manufacturer publications outside the index and distinguish simulated table checks from direct source verification.

Before deployment, test two isolated browser sessions, inspect a trace for unintended data, verify trace permissions and check that browser assets expose neither secrets nor the answer key. Inspect an AD-12 request to confirm that only public regulatory identifiers reach the lookup service. Before accepting real records, complete the [airline data controls and rights review](SUBMISSION.md#33-data-governance).

## Next step

Task 4 starts with a working path from the synthetic record and dated inventory through retrieval to a cited finding. Use AD-03 to check the two-passage design before testing the full AD-01 assessment.
