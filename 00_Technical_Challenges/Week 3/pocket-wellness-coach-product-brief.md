# Pocket Wellness Coach

Technical Challenge 3 — Product brief

**What we’re building**

A small AI coach that helps someone follow a 30-day wellness plan. The person types messages in a terminal, a text window on their computer. The coach helps them plan, track progress, and adjust when something is not working.

**Who it’s for and why**

Our example user is Sam, who has a bad knee and a peanut allergy. Sam needs a plan that fits those limits and can change based on daily feedback. The goal is to turn general wellness advice into manageable actions with follow-through.

**What the first version should do**

- **Make a plan:** Ask about goals, use exercise and nutrition helpers, and save a personalized 30-day plan.
- **Track progress:** Save daily updates, such as “I skipped today’s walk.”
- **Adjust and remember:** Update recommendations when Sam gives feedback and remember preferences across new conversations while the program stays open.
- **Review the week:** Read saved check-ins and write a weekly summary of progress and suggested changes.

**How it works**

One lead AI coach organizes the work. It gives focused tasks to specialist AI helpers, much like a team leader asking teammates to handle different parts of a project. It uses a supplied wellness guide and saves longer work in files so every detail does not have to stay in the chat.

**Simple system context diagram**

This shows the coach’s surroundings, rather than every step inside it.

```mermaid
flowchart TB
    user["Sam"]
    ai["OpenAI service"]

    subgraph computer["On Sam’s computer"]
        coach["Pocket Wellness Coach"]
        guide["Wellness guide"]
        files["Saved plans, check-ins and summaries"]
    end

    user -->|"Goals and daily updates in the terminal"| coach
    coach -->|"Advice and progress updates"| user
    coach -->|"AI requests"| ai
    ai -->|"AI results"| coach
    guide -->|"Reference information"| coach
    coach -->|"Save work"| files
    files -->|"Read past work"| coach
```

User preferences live in the coach’s temporary memory. They survive a new conversation, but disappear when the program closes. Saved files remain on the computer. OpenAI calls require internet access and incur usage costs. Web search is an optional addition.

**Scope and proof it works**

This is a learning prototype for one person, used through the terminal. It supports general wellness habits; medical diagnosis and treatment are outside its scope. A website, accounts, and memory that survives a restart are outside the first version.

We’ll demonstrate a saved plan built with at least two specialists, a logged check-in, an adjustment that carries into a new conversation, and a weekly summary based on saved check-ins. Then we’ll find one weakness, improve it, and repeat the same test to see what changed.

Source: Week 3 README, “Your scenario,” “Step 2,” and “Step 3”; supplied agent prompt and CLI.
