# Pocket Wellness Coach

Technical Challenge 3 — Product brief  
Updated to reflect the current build: December 13, 2026

**What we’re building**

A small AI coach that helps someone follow a 30-day wellness plan. The person types messages in a terminal, a text window on their computer. The coach turns goals into practical steps, records progress, and adjusts its advice as the person’s needs change.

**Who it’s for and why**

Our example user is Sam, who has a bad knee and a peanut allergy. Sam needs exercise and meal suggestions that fit those constraints, plus help following through when daily life interrupts the plan. The product connects planning, daily feedback, and follow-up in one conversation.

Sam supplies these facts during use. The current code no longer hardcodes the knee injury or allergy into the AI’s instructions; the coach must learn and remember them.

**What the user can do**

| Capability | Example request | Intended result |
| --- | --- | --- |
| Make a plan | “Start my 30-day wellness challenge.” | A personalized plan, with input from exercise and nutrition helpers, saved to a file. |
| Track progress | “Day 3: I skipped the walk and my knee is sore.” | A saved check-in and advice that accounts for the feedback. |
| Adjust and remember | “Morning walks aren’t working for me.” | Updated recommendations and a saved preference that can carry into a new conversation. |
| Review the week | “Write my week 1 summary.” | A report based on saved check-ins, with progress, gaps, and suggested changes. |

The supplied playbooks also guide wellness assessments and meal planning. The meal-planning playbook asks for both a meal plan and a shopping list.

**How the experience works**

Sam shares goals and constraints, then asks for a plan. One lead coach organizes the work and can delegate exercise or nutrition questions to specialist helpers. It uses a local wellness guide for reference and written playbooks for structured tasks.

Longer outputs live in files so Sam can return to the plan, check-ins, and reports. Before each lead-coach model call, the app looks up stored preferences and adds relevant facts to the prompt. This lookup now runs automatically, even if the model does not choose the recall tool. Saving a new preference still depends on the coach calling its memory tool.

**System context diagram**

This shows the current product and the services and information it uses. The arrows describe relationships, not a fixed sequence of steps.

```mermaid
flowchart TB
    user["Sam: terminal conversation"]
    coach["Lead wellness coach"]
    helpers["Exercise and nutrition helpers"]
    memory["Preferences: current app session"]
    reference["Local guide and skill playbooks"]
    files["Saved plans, check-ins and reports"]
    ai["OpenAI service"]

    user <-->|"Requests and replies"| coach
    coach <-->|"Delegated tasks and results"| helpers
    coach -->|"Save preferences"| memory
    memory -->|"Automatic recall before each lead-model call"| coach
    coach -->|"Search guide and read playbooks"| reference
    helpers -->|"Search guide"| reference
    coach <-->|"Read and save work"| files
    coach <-->|"Lead-model calls"| ai
    helpers <-->|"Worker-model calls"| ai
    memory <-->|"Embedding calls for memory search"| ai
```

The specialists have separate conversation contexts and access to the guide. They do not receive the coordinator’s memory tools or automatic recall middleware, so the lead coach must include relevant user constraints when delegating.

**What remembers what**

- **Conversation history:** The terminal keeps the messages in the current chat. `/new` clears those messages.
- **User preferences:** A shared in-memory store keeps facts under `(user_id, "preferences")`. It survives `/new` while the same program stays open, but is cleared when the program exits.
- **Saved files:** Plans, check-ins, reports, and conversation archives remain on disk after the program closes. They can provide context if the coach reads them later; they do not automatically restore the preference store.

**How the code supports the product**

All five original implementation stubs have been filled in. The app now assembles the models, tools, specialists, middleware, and playbooks into a coach that the terminal can invoke.

| File | Responsibility in the current build |
| --- | --- |
| `wellness_coach/__main__.py` | Starts the terminal app, builds the coach once, carries chat history between turns, and prints replies and tool/file information. |
| `wellness_coach/agent.py` | Assembles the coach. Adds planning, conversation cleanup, summarization, and automatic preference recall. Routes file access to the workspace or the skills folder. |
| `wellness_coach/memory.py` | Creates one preference store and the `remember_preference` and `recall_preferences` tools. Uses embeddings to search saved facts by meaning. |
| `wellness_coach/subagents.py` | Defines the exercise and nutrition specialists. Both receive the worker model and the guide-search tool. |
| `wellness_coach/models.py` | Configures the lead and worker models, plus the default filesystem backend rooted in `workspace/`. The worker also handles summaries. |
| `wellness_coach/knowledge.py` | Creates `search_guide`, which searches `data/HealthWellnessGuide.txt` using keywords. |

Three implementation details explain the current behavior:

- **Shared memory:** The memory tools and automatic recall middleware use the same store. Recall searches with the latest user message and adds up to five facts to the coordinator’s prompt. The manual recall tool remains available.
- **Separate file routes:** A `CompositeBackend` maps `/skills/` to the supplied playbooks and other paths to `workspace/`. For example, the agent’s `/meal_plan.md` becomes `workspace/meal_plan.md` on disk. The skills route is not configured as read-only.
- **Conversation management:** Planning uses `write_todos`. Context editing is configured at 25,000 tokens, keeping three recent tool results; summarization is configured at 40,000 tokens, keeping 20 recent messages. These are thresholds for different mechanisms, not a guaranteed execution order.

**How we judge success**

A successful demonstration should show a saved plan using both specialists, a saved daily check-in, a preference used after `/new`, and a weekly summary grounded in saved check-ins. Changes should be checked in the actual files and tool activity, not just in the coach’s reply.

The existing scenario notes record these workflows and the reason for automatic recall: the earlier coach sometimes skipped its recall tool after `/new`. Follow-up snack tests used the stored allergy after the middleware was added. The notes also record missed or incorrectly claimed file writes in longer conversations. Later clean-workspace tests and path/context fixes improved file writing, but do not establish that every long conversation now works reliably.

**Scope and current limits**

This is a terminal-based learning prototype for general wellness habits. A website, accounts, medical diagnosis or treatment, and a preference database that survives a restart are outside this build. Web search is not currently connected.

Model and embedding calls use OpenAI and incur API costs. Guide search and local file operations do not themselves make model calls. Automatic recall can add latency, and it guarantees that a lookup runs, not that every relevant fact is retrieved or followed.

Source: current Week 3 Python files, supplied skill playbooks, `DECISIONS.md`, and `step3-scenario-results.md`. This update reflects a source and recorded-results review, not a new end-to-end test run.
