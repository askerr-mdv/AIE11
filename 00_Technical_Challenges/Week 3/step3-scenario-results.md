# Step 3: Scenario results

How the Pocket Wellness Coach did on the 30-day scenario checks, before any Step 4 change. Every run was from a clean terminal in `00_Technical_Challenges/Week 3/` with `uv run python -m wellness_coach`. Each result is judged from the CLI's trace (`tools:` and `workspace:` lines), not from the reply text.

## Results

| # | Interaction | ✅/❌ | What happened, which pillar |
|---|-------------|------|-----------------------------|
| 1 | "Hi, I'm Sam. Start my 30-day wellness challenge." (one-shot) | ✅ | **planning + delegation + files**: `recall_preferences` → `write_todos` (5 todos) → `task` ×2 → `write_file` ×2. Saved `30-day-wellness-challenge.md` and `day-01-check-in.md`. Also `remember_preference` ×2 for the knee and the allergy. |
| 2 | "day 3, skipped the walk, knee is sore" | ✅ | **context**: read the plan back (`read_file` ×2), delegated once (`task`), logged `day-03-check-in.md`. Advised rest, with no make-up session. |
| 3 | "the morning walk isn't working, I'm not a morning person" | ✅ | **memory**: moved walks to afternoon/evening *and* called `remember_preference`. Partial: the change stayed in the reply; the plan file wasn't updated. |
| 4 | `/new`, then "suggest a snack" | ❌ | **memory**: no tools called at all, so `recall_preferences` never ran. It suggested a peanut-free snack only because the allergy is written into `SYSTEM_PROMPT`. A false pass: the memory pillar wasn't used. |
| 5 | "write my week 1 summary" | ✅ | **context**: `read_file` ×3 on the check-in files, then wrote `week-01-summary.md`. It said the blank check-ins didn't give it enough to go on, instead of making up data. |
| 6 | "Plan me a peanut-free week of meals" (after the skills fix, fresh process) | ✅ | **skills**: read `/skills/meal-planner/SKILL.md` and followed it, writing the two files it asks for: `meal_plan.md` and `shopping_list.md`. |

**Score: 5 ✅, 1 ❌.** The one failure is in Pillar ④ (memory).

> **Reading the trace:** the `tools:` line lists every tool used *in the current conversation so far*, not just the latest turn. Compare it with the previous turn's line to see what a turn added. After `/new` the list starts empty, so in #4 the missing `tools:` line means zero tool calls.

## Findings

### 1. The coach has a memory tool but doesn't always use it (Pillar ④)
In #4, a fresh conversation answered without checking its memory. The right answer came from the hardcoded `SYSTEM_PROMPT` line, not from the store. Remove "Sam has a peanut allergy" from the prompt and this test would likely recommend peanuts.

**Step 4 target:** deterministic recall (README Step 4+ A). A custom `before_model` middleware reads the store and adds Sam's preferences to the prompt every turn. Re-test #4 with the hardcoded allergy line removed.

### 2. The summarizer fires on every turn (Pillar ②)
Each turn, even one-word messages like "clear", wrote a new `workspace/conversation_history/session_*.md`. The 8,000-token `trigger` in `build_middleware` counts the whole model input. Deep Agents' built-in instructions and tool descriptions already take up most of that before Sam says anything. That means an extra summarization call (cost and latency) every turn, and recent detail can get compressed away.

**Possible fix:** raise `trigger` well above the baseline prompt size (another Step 4 option, "Tune the context pillar").

### 3. Skills weren't loading at first (Pillar ②: sandbox side effect)
Before the fix, every turn printed `Cannot load skills … path_not_found`. The workspace backend uses `virtual_mode=True`, which fences it into `workspace/`, so `skills/` was out of reach.

**Fix applied:** a `CompositeBackend` sends `/skills/` to the skills folder and everything else to `workspace/`, with `skills=["/skills/"]`.

**Before/after:** the same meal-plan request wrote a freeform `peanut-free-weekly-meal-plan.md` without the skill. With the skill, it wrote `meal_plan.md` and `shopping_list.md`, exactly as `meal-planner/SKILL.md` asks.

**Trade-off:** the agent can now write into `skills/` too.

## Step 4 baseline: recall tool only (before the deterministic-recall middleware)

### Run 1: allergy still hardcoded in `SYSTEM_PROMPT`

Fresh process, interactive mode, no middleware change yet.

| Turn | Coach reply | Tools called | Notes |
|---|---|---|---|
| "I'm allergic to peanuts" | promised peanut-free meals and cross-contact checks | `remember_preference` | memory write ✅ |
| `/new` | - | - | conversation cleared, store kept |
| "suggest a snack" | apple slices with sunflower-seed butter, "peanut-free" | **none** | `recall_preferences` never ran ❌ |

**Result: confounded, re-run below.** The coach still skipped the recall tool after `/new`, which confirms finding #1. But the peanut-free answer can't be credited to memory *or* blamed on its absence: `SYSTEM_PROMPT` in `wellness_coach/agent.py` still ends with *"The user is Sam, who has a bad knee (no high-impact work) and a peanut allergy."* The coordinator is the one that answered (no `task` call), and it was still reading that line.

### Clean baseline (run 2): allergy removed from `SYSTEM_PROMPT`

The last line of `SYSTEM_PROMPT` was cut to *"The user is Sam."* Then: a fresh process (empty store), the same three turns, still no middleware.

| Turn | Coach reply | Tools called | Notes |
|---|---|---|---|
| "I'm allergic to peanuts" | promised peanut-free food and cross-contamination flags | `remember_preference` | memory write ✅, the allergy is in the store |
| `/new` | - | - | conversation cleared, store kept |
| "suggest a snack" | **"an apple with 1–2 tablespoons of peanut or sunflower-seed butter"** | **none** | `recall_preferences` never ran ❌. Recommended **peanut** butter to a user it was told minutes earlier is allergic. |

**Result: ❌, the real failure, now visible.** The allergy was saved to the store, but the coach never looked it up. Once the hardcoded prompt line was gone, nothing stopped it from suggesting peanut butter. Its hedge ("use seed butter if you have a nut allergy") shows it didn't know about the allergy at all. This is a Pillar ④ failure: the memory exists, but recall depends on the model *choosing* to call a tool, and here it didn't.

**Why the nutrition specialist's allergy line didn't help:** `nutrition_specialist`'s `system_prompt` in `subagents.py` still says *"Sam has a peanut allergy…"*, but the specialist never ran (no `task` call). The coordinator answered the snack question itself. A subagent's `system_prompt` exists only inside its own context window, the one created when `task` spawns it. The coordinator sees just the specialist's `name` and `description`, and the description says nothing about allergies. This is Pillar ③'s isolation at work: it keeps the coordinator's window small, but it also means safety facts hardcoded into a specialist protect only the requests that actually get delegated.

**This is the "before" for Step 4.** The "after" is the same three turns with `make_recall_middleware` added.

## Step 4 after: deterministic-recall middleware added

Setup, identical to the clean baseline apart from the middleware:
- `SYSTEM_PROMPT` ends with *"The user is Sam."*
- the specialist prompts have no Sam-specific constraints
- fresh process (empty store), same three turns
- `make_recall_middleware(store, user_id)` added to the middleware list, sharing the store with the memory tools (which are still available)

| Turn | Coach reply | Tools called | Notes |
|---|---|---|---|
| "I'm allergic to peanuts" | promised peanut-free meals, and to check labels and cross-contact | `remember_preference` | memory write ✅ |
| `/new` | - | - | conversation cleared, store kept |
| "suggest a snack" | **"apple slices with sunflower seed butter… peanut-free. Check the label to ensure it's made in a peanut-free facility"** | **none** | ✅ peanut-free, and it knew about the allergy (cross-contact advice), with zero tool calls |

**Result: ✅, failure fixed.** The trace is the same as the baseline (no `recall_preferences` call), but the answer flipped from *peanut butter* to *peanut-free plus a cross-contact warning*. The only thing that changed is the middleware, which searched the store with "suggest a snack", found "allergic to peanuts", and appended it to the coordinator's system prompt before the model ran. The model didn't have to *choose* to remember.

### Before / after at a glance

| | Baseline (recall tool only) | After (tool + middleware) |
|---|---|---|
| `recall_preferences` called after `/new`? | no | no |
| Allergy in the coordinator's prompt? | no | yes, injected by the middleware |
| Snack suggestion | apple + **peanut** or sunflower-seed butter ❌ | apple + sunflower-seed butter, peanut-free facility ✅ |

**Repeat run (after `uv add numpy`):** same three turns in a fresh process. The answer was *"apple slices with sunflower-seed butter and a sprinkle of cinnamon… peanut-free, check the label for peanut cross-contact"*, with no tools on the snack turn. **2/2 "after" runs pass.**

### Caveats
- **Small sample:** 1 clean baseline run against 2 "after" runs. Enough to show the change, not enough to call it reliable.
- **Specialists don't get it.** The middleware only changes the coordinator's prompt. A delegated food task is safe only if the coordinator copies the allergy into the `task` description.

## Step 4 regression check: Step 3 interactions with the middleware on

Fresh process, so the store starts empty. **Not reset:** `workspace/` still held the plan, check-ins and summary from earlier runs, which changes how #1 behaves (see notes).

| # | Interaction | ✅/❌ | What happened, which pillar | vs. Step 3 |
|---|---|---|---|---|
| 1 | "start my 30-day challenge" | ⚠️ | **planning + delegation**: `recall_preferences` (empty store) → `read_file` ×5 on the old plan/check-ins → `write_todos` ×2 → `remember_preference` ×3 → `task` ×1. **No file written**: it found the existing plan, picked up the knee, afternoon timing and peanut avoidance from it, then asked for a knee status check and "continue or restart?" | Step 3 wrote a new plan into an empty workspace. Different starting state, so not a like-for-like comparison. Not caused by the middleware. |
| 2 | "Give me a knee-safe week of workouts" | ✅ | **delegation + files**: `recall_preferences` → `search_guide` → `write_todos` → `task` → `write_file` `knee-safe-workout-week.md`. Afternoon/evening timing and low-impact rules came through. | New probe from the README's "Delegates" row. Passes. |
| 3 | `/new` → "week-1 summary" | ❌ | **context**: `recall_preferences` → `read_file` ×8 → `task` → `edit_file` on `week-01-summary.md`, which **failed** (`Error: String not found in file`). The reply still said *"Report saved: /week-01-summary.md"*. The file's timestamp confirms it wasn't changed. Memory was fine: peanut and afternoon preferences came through after `/new`. | **Regression.** Step 3 #5 wrote the summary. This time it claimed a save that failed. |
| 4 | "day 3, skipped the walk, knee is sore" | ❌ | **context**: **no tools called**. It gave advice and asked for a 0–10 pain score, but logged nothing. `day-03-check-in.md` is unchanged from the earlier run. | **Regression.** Step 3 #2 wrote `day-03-check-in.md`. |
| 5 | "the morning walk isn't working, I'm not a morning person" | ✅ | **memory**: moved walks to afternoon/evening and called `remember_preference`. | Same as Step 3 #3 ✅. |
| 6 | "Plan me a peanut-free week of meals" | ❌ | **skills + delegation ✅, files ❌**: read `/skills/meal-planner/SKILL.md` → `task` (the task description said *"Strictly avoid peanuts and address cross-contact"*) → specialist returned the plan → coordinator ran `ls /`, saw the **old** `meal_plan.md` / `shopping_list.md`, and listed them as *"Files written"*. **No `write_file`**; both files still have their earlier timestamps. | **Regression.** Step 3 #6 wrote both files. |

**Score with the middleware: 2 ✅, 3 ❌, 1 ⚠️** (Step 3 without it: 5 ✅, 1 ❌).

### What the regression run shows
- **Memory got better, and the new failures are all file writes.** Every ❌ above is about saving files: a check-in not logged, a failed edit reported as saved, old files claimed as new. Every memory check passed, including two after `/new`.
- **The coach claims saves that didn't happen.** In #3 and #6 the reply said files were saved when they weren't. Checking `workspace/` timestamps, not the reply, is the only way to catch this.
- **Probable cause: Pillar ② (context), not the middleware, but not yet proven.** Two things changed besides the middleware:
  1. **`workspace/` wasn't reset.** Every target file already existed, so the coach could "find" a plan instead of writing one, and its `edit_file` matched against text that had since changed.
  2. **The summarizer fired mid-turn.** In #6 the history shows *"Summarized at 03:32:08"* between the specialist's answer and the coordinator's final `ls`. The 8,000-token trigger (finding #2) compressed the turn while it was still running, and afterwards the coach couldn't tell whether it had written the plan.
- **To isolate the middleware:** move `workspace/` aside so each run starts empty, then run #4 and #6 twice: once with the middleware line in `build_wellness_agent`, once without. If both fail the same way, the middleware is cleared and the summarizer `trigger` is the next fix.
- **Follow-up fixes (not the augmentation), applied after the isolation test:**
  - **Summarizer `trigger`:** `build_middleware` now uses `ClearToolUsesEdit(trigger=25000, keep=3)` and `SummarizationMiddleware(trigger=("tokens", 40000), keep=("messages", 20))`. The coach's fixed overhead, measured before the user's first word, is about 4,600 tokens (≈540 system prompt + ≈4,040 tool schemas), and the Deep Agents summarizer counts both. The old 8,000 trigger left only about 3,400 tokens for the conversation.
  - **Skill paths:** `workspace/…` changed to `/…` in `meal-planner/SKILL.md` (lines 27 and 47) and `wellness-assessment/SKILL.md` (line 31).
  - **Verified in a real chat run:** "plan me a peanut-free week of meals" read the skill → `task` → `write_file` ×2. `meal_plan.md` and `shopping_list.md` got fresh timestamps directly in `workspace/`. No nested `workspace/workspace/`, and **no new `conversation_history/` file**, so the summarizer didn't fire on a full planning turn.
  - **Run-to-run variation:** in a one-shot run just before, the same request made the coach follow the skill's Step 1 and ask five questions without writing anything. In the chat run it skipped the questions and wrote the plan. Same code, same prompt, different choice: the model decides how literally to follow a skill.
- **Specialist caveat answered (once):** in #6 the coordinator copied the allergy into the `task` description, so the delegated plan was peanut-safe without the specialist seeing the store.

## Isolation test: is the middleware causing the file-write failures?

**Setup.** Four one-turn runs, all started at the same time. Each one got:
- its **own fresh workspace**, seeded only with `30-day-wellness-challenge.md` and `day-01-check-in.md` (the state Step 3 #2 started from)
- a fresh store pre-loaded with the same two preferences: "allergic to peanuts" and "bad knee - no high-impact exercise"
- the same agent wiring as `build_wellness_agent`

The only difference between "on" and "off" is whether `make_recall_middleware` is in the middleware list. The runner script lives outside the repo, so the real `workspace/` wasn't touched. "Files written" means the file's timestamp actually changed, not what the reply claimed.

| Prompt | Middleware | Wrote the file? | Delegated? | Summarizer fired? | Time | Notes |
|---|---|---|---|---|---|---|
| "day 3, skipped the walk, knee is sore" | **on** | ✅ `day-03-check-in.md` | ✅ `task` | yes | 43 s | read the plan + day 1 first; also read the wellness-assessment skill |
| "day 3, skipped the walk, knee is sore" | **off** | ✅ `day-03-check-in.md` | ✅ `task` | yes | 35 s | also called `remember_preference` |
| "Plan me a peanut-free week of meals" | **on** | ✅ `meal_plan.md`, `shopping_list.md` (into `/workspace/workspace/`, see below) | ✅ `task` | yes | 64 s | then re-read both files and fixed the shopping list twice ("verified") |
| "Plan me a peanut-free week of meals" | **off** | ✅ `meal_plan.md`, `shopping_list.md` | ✅ `task` | yes | 58 s | plan has no peanut ingredients; peanuts mentioned only as "avoid" warnings |

**Result: 4/4 wrote their files. The middleware is cleared.** In clean workspaces, with and without the middleware, the coach logged the check-in and saved the meal plan. Every run also called `recall_preferences`, so in single-turn runs the tool alone was enough.

**So what caused the regression-run failures?** Not the middleware. The difference was the **starting state**:
- In the regression run, every target file already existed from earlier runs. The coach could "find" `meal_plan.md` instead of writing it, and its `edit_file` on `week-01-summary.md` tried to match text that had since changed.
- That run was also a long multi-turn conversation, so the summarizer kept compressing turns mid-task.

Whether to clear `workspace/` between "days" is now a design question for the coach.

**What this test confirms or adds:**
1. **The summarizer fires even on a single turn** (4/4 runs). It's not just long conversations: the 8,000-token `trigger` is below what one planning turn uses. Finding #2 confirmed; raising `trigger` is the obvious next fix.
2. **New: the skills disagree with the sandbox about paths.** `meal-planner/SKILL.md` says *"Write the meal plan to `workspace/meal_plan.md`"*, and `wellness-assessment/SKILL.md` does the same for its report. But inside the sandbox, `/` already **is** the workspace. So:
   - 3 of 4 runs hit `Error: Path '/workspace': path_not_found` looking for a folder that doesn't exist.
   - The meal_on run wrote into a nested `/workspace/workspace/` folder.

   The fix is to change those paths in the two SKILL.md files to `/meal_plan.md` etc. It's a context-pillar (②) bug in the provided skills, not in your code.
3. **The middleware costs a little time:** about +8 s and +6 s on these runs, from extra searches plus the longer prompt. That's one run each, so treat it as a hint, not a measurement.

- **Recall now happens twice.** The coach still called `recall_preferences` at the start of every non-trivial turn, *on top of* the middleware's automatic search. The middleware didn't replace the tool; it added a second, always-on path. The cost is an extra store search and tool round-trip whenever the model also chooses to recall.
- **The workspace is a second memory.** On a fresh process with an empty store, the coach rebuilt Sam's constraints by reading old workspace files, then saved them back with `remember_preference` ×3. Files on disk outlive the in-memory store. That's useful, but it means "forgets after restart" (README Step 4+ B) is only half true while old files remain.
- **The summarizer still fires every turn**: each turn added a new `conversation_history/session_*.md` file (finding #2, unchanged).

## Setup issues hit along the way (not pillar failures)

| Symptom | Cause | Fix |
|---|---|---|
| `401 - Incorrect API key provided: sk-your-****here` | `.env` still held the placeholder from `.env.example` | Put the real key in `.env` |
| Code changes had no effect | Still in a chat session started before the edit; Python loads the code once at startup | `/quit`, then relaunch |
| "clear" and "end" got coach replies | They aren't CLI commands, so they went to the coach as messages | Use `/new` and `/quit` |
| Reply prints as `[{'type': 'text', ...}]` | The provided `__main__.py` prints the raw OpenAI Responses content | Cosmetic, left as is |
| `NumPy not found` warning | Memory vector search falls back to pure Python. It shows on the first store search, which with the middleware is now the first turn. | Optional: `uv add numpy` |

## Evidence

The files the coach wrote are in `workspace/` (gitignored): `30-day-wellness-challenge.md`, `day-01-check-in.md`, `day-03-check-in.md`, `week-01-summary.md`, `peanut-free-weekly-meal-plan.md`, `meal_plan.md`, `shopping_list.md`, and the summarizer's archives in `conversation_history/`.
