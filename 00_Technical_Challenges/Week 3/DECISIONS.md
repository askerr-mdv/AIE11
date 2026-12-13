# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Harness, week 3

**What I changed**

I added deterministic recall: a custom `dynamic_prompt` middleware (`make_recall_middleware` in `wellness_coach/agent.py`). Before every coordinator model call, it searches the memory store with the user's latest message and appends what it finds to the system prompt. I kept the `recall_preferences` tool alongside it.

This is the Session 5 `wellness_assistant_node` pattern rebuilt for a deep agent. I can't add a graph node to a deep agent's compiled graph, so the node's "read the store, build the prompt" step becomes a `before`-the-model hook.

**Why**

It targets the one Pillar ④ failure from Step 3: **`/new` → "suggest a snack"**. After `/new` the coach never called `recall_preferences`. The snack only looked safe because "peanut allergy" was hardcoded in `SYSTEM_PROMPT`. To get an honest baseline, I removed Sam's constraints from `SYSTEM_PROMPT` and from both specialist prompts, so the store is the only place the allergy lives.

| Expectation after the change | Baseline (tool only) | Middleware, run 1 | Middleware, run 2 |
|---|---|---|---|
| **Snack after `/new` is peanut-free** | **Fail: "apple with peanut or sunflower-seed butter"** | **Pass ✅** sunflower seed butter, "made in a peanut-free facility" | **Pass ✅** sunflower seed butter + cinnamon, "check for cross-contact" |
| Works with no `recall_preferences` call | - (no call, so no allergy) | Yes ✅ zero tools on the snack turn | Yes ✅ zero tools |
| The coach *knows* about the allergy (not just luck) | No: "use seed butter **if** you have a nut allergy" | Yes ✅ cross-contact advice | Yes ✅ cross-contact advice |
| No regression in file writes | - | ❌ at first: 3 file-write failures in a long multi-turn run | ✅ isolation test: 4/4 wrote their files, middleware on and off |

On the regression: the first rerun of the Step 3 interactions failed three file writes. The coach also reported "saved" for two writes that never happened, which I caught by checking file timestamps instead of trusting the reply. To find out whether the middleware caused this, I ran an isolation test:
- the day-3 check-in and the meal plan
- each with the middleware on and off
- each run starting from its own fresh workspace

All four runs wrote their files, so **the middleware was cleared**. The failures came from stale files left over in `workspace/` and a summarizer that fired mid-turn. Details are in `step3-scenario-results.md`.

**Follow-up fixes the testing turned up** (not the augmentation):
- **Summarizer trigger:** raised from 8,000 to 40,000 tokens (`keep` 10 → 20 messages), and context editing from 6,000 to 25,000.
  - I measured the coach's fixed overhead at about 4,600 tokens before the user types anything: ≈540 system prompt and ≈4,040 tool schemas. The Deep Agents summarizer counts both, so at 8,000 it fired on every turn, even single ones.
  - 40,000 is about 9× that overhead, so a full planning turn fits, while a long 30-day run still gets summarized.
  - Context editing at 25,000 clears old tool results first, because that's cheaper and loses less than summarizing.
  - `keep` = 20 because one turn here is often 10+ messages, and 10 could cut the current turn in half.
  - After the change, a full meal-planning turn wrote both files without triggering a summary.
- **Skill paths:** the provided SKILL.md files said `workspace/meal_plan.md`, but inside the sandbox `/` already *is* the workspace. That caused `path_not_found` errors and a nested `workspace/workspace/` folder. I changed the paths to `/meal_plan.md` and so on, and the next run saved straight into `workspace/`.

**Vibe check**

It now appears to remember the context I give it about my preferences, but it is obnoxiously slow, so that's something I would need to work on to make it more pleasing to use. I would also spend time on the trace output format.

**What would change my mind**

- **If the injected preferences start crowding the prompt.** The middleware adds up to 5 facts on *every* model call, including every step of a multi-tool turn, relevant or not. With a handful of preferences that's cheap. If Sam builds up dozens, or irrelevant facts start steering answers (knee advice in a meal plan), I'd cut `limit`, add a relevance-score cutoff, or inject only on the first model call of a turn.
- **If latency matters more than recall.** The isolation runs were about 6–8 s slower with the middleware (one run each, so only a hint). If more runs confirm that and users notice, I'd go back to the tool and strengthen the prompt instead.
- **If the duplicate recall isn't needed.** The coach still calls `recall_preferences` on bigger turns, so recall now happens twice. If more runs show the middleware alone is enough, I'd remove the tool from the coordinator to save the round-trip.
- **If specialists start ignoring the allergy.** The middleware only reaches the coordinator. Delegated work is safe only when the coordinator copies the allergy into the `task` description (it did, in the one meal-plan run I checked). If a specialist ever recommends peanuts, the fix is to give specialists the same middleware, not to drop it.
- **What it doesn't fix:** a restart. The store is still an `InMemoryStore`, so after quitting, the coach forgets Sam (it re-asked whether peanuts were an allergy). Surviving a restart needs a `SqliteStore`, and Postgres once there's more than one user or process.

---

## Spawn vs. route: why a deep agent? (answer this one too)

**The call:** Session 6 showed two routes to the same idea - a **deep agent** that
*spawns* subagents (the library manages their context), and a LangGraph **team** with a
**supervisor** that *routes* to specialists (you wire every edge). You built the spawn
version.

Spawning bought me flexibility cheaply. The coach delegated when the job was worth it: `task` for the 30-day plan, the knee-safe workout week, the meal plan and the week-1 summary. For "suggest a snack" it answered itself instead of paying for a specialist. And each specialist's research stayed in its own context window, which kept the coordinator's window small.

The cost is that the coordinator *chooses* every step. My one real failure (skipping `recall_preferences` after `/new`) and the "saved" claims for files it never wrote both came from the model choosing what to do. A routed team would have been the better call for the **safety path**: always send food requests through the nutrition node, and always run the allergy check as a fixed edge. That trades the cheap snack answer for a guarantee. My middleware is a small step in that direction: a deterministic step inside an otherwise model-driven harness.

---

## Appendix: everything I changed, explained

There are three kinds of change. Only the first is my Step 4 augmentation; the second came out of testing it, and the third is earlier Step 2 wiring.

### 1. The augmentation: deterministic recall

**The problem it fixes.** The coach's memory has two parts:
- **The store:** where facts like "allergic to peanuts" are saved.
- **Two tools:** `remember_preference` writes to the store, and `recall_preferences` reads from it.

The tools only run when the model **decides** to call them. After `/new`, the model skipped `recall_preferences`, so it never saw the allergy and suggested peanut butter. The memory was there; the coach just didn't look.

**What I added.** `make_recall_middleware` in `wellness_coach/agent.py`. **Middleware** is code that runs *around* each model call, a checkpoint the request passes through on its way to the model. Mine does this before every coordinator model call:

```
Sam's message arrives
   → recall middleware: search the store using Sam's latest message
   → append what it finds to the system prompt:
        "## What you already know about this user
         - allergic to peanuts"
   → the model answers, already knowing about the allergy
```

The model no longer has to *choose* to remember: the facts are already in its instructions. That's what "deterministic" means here. The same input always gets the same recall, with no decision involved.

**How it's wired.**
- `build_wellness_agent` builds the store **once** and gives the same store to the memory tools and the middleware, so they read and write the same facts.
- The middleware is added to the end of the list from `build_middleware`.
- The `recall_preferences` tool stays, so the two approaches can be compared, and the tool still helps on bigger turns.

**Why it's the Session 5 pattern.** In Session 5, `wellness_assistant_node` read the store and built the system prompt every turn. A deep agent doesn't let you add your own graph nodes, so that node's job moved into middleware.

**To test it honestly,** I removed Sam's constraints from `SYSTEM_PROMPT` and from both specialist prompts. Otherwise the coach could avoid peanuts because the prompt said so, and I couldn't tell whether memory worked.

### 2. Two fixes found while testing

**The summarizer trigger** (`build_middleware`, `wellness_coach/agent.py`)
- *Problem:* the summarizer compresses old conversation once the model's input passes a size limit. That input includes Deep Agents' built-in instructions and the descriptions of every tool, about 4,600 tokens before Sam says anything. With the limit at 8,000, only about 3,400 were left, so it summarized on almost every turn, sometimes partway through. That's the likely reason the coach lost track of whether it had saved files.
- *Fix:* the limit is now 40,000. Old tool results get cleared at 25,000 (cheaper, and loses less than a summary), and the last 20 messages are kept intact.

**Skill save paths** (`skills/meal-planner/SKILL.md` and `skills/wellness-assessment/SKILL.md`)
- *Problem:* the skills told the coach to save to `workspace/meal_plan.md`. But the sandbox already treats the `workspace/` folder as the root `/`, so `workspace/...` pointed to a folder that didn't exist. The result was `path_not_found` errors and a nested `workspace/workspace/` folder.
- *Fix:* the paths are now `/meal_plan.md` and similar.

### 3. Earlier wiring fixes (Step 2, before the augmentation)

- **The summarizer import** comes from `deepagents`, not `langchain`. Both classes are called `SummarizationMiddleware`, but only the Deep Agents one saves the full history to `conversation_history/` before summarizing. A class with the same name replaces the built-in one silently.
- **A combined backend** (`CompositeBackend`): one backend that sends `/skills/` to the skills folder and everything else to `workspace/`. This lets the coach read its skills while keeping its writes sandboxed.

### How I know it worked

| Check | Result |
|---|---|
| `/new` → "suggest a snack", without the middleware | peanut butter ❌ |
| Same, with the middleware (2 runs) | peanut-free + cross-contact warning ✅✅ |
| Did the middleware break file saving? (4 runs, on/off, fresh workspaces) | no, 4/4 wrote their files ✅ |
| Summarizer on a full planning turn, after the fix | didn't fire ✅ |
| Meal plan saved in the right place, after the fix | `workspace/meal_plan.md` ✅ |

**In one sentence:** the memory was there, but the coach had to choose to check it. I moved the check out of the model's hands and into middleware that runs every turn.
