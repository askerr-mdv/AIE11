# The harness

```mermaid
---
config:
  theme: neutral
---
flowchart TB
    A[Sam's message] -->|every model call| B["④ Recall preferences<br/>(Step 4 middleware)"]
    B --> C["② Trim + summarize<br/>at 25k / 40k tokens"]
    C --> D["Coordinator<br/>gpt-5.6-sol"]
    D --> E{Next step?}

    E -->|① plan| F[write_todos]
    E -->|③ delegate| G[task]
    E -->|② offload| H[write_file]
    E -->|④ remember| I[remember_preference]
    E -->|done| R([Reply])

    F --> F2[(Todo list)]
    G --> G2["Specialist<br/>gpt-5.4-mini"]
    H --> H2[(workspace/)]
    I --> I2[(Memory store)]

    classDef step4 stroke-dasharray: 5 3,stroke-width:2px
    class B step4
```

**How to read it**

- **Top: the harness runs before every model call.** My recall middleware (dashed) puts Sam's stored preferences into the prompt. Then old tool results get trimmed at 25k tokens and old turns get summarized at 40k.
- **Middle: the coordinator decides.** It's the expensive model, and each loop it picks one of the four pillar tools, or answers.
- **Bottom: where each pillar keeps its state,** outside the context window:
  - the plan lives in the **todo list**
  - specialist work happens in a **separate context window** on the cheap model
  - long outputs go to **`workspace/`**
  - preferences go to the **memory store**
- **Not drawn, to keep it clean:** after each tool runs, its result goes back up through the harness to the coordinator. The loop repeats until it answers. That means recall runs on every step of a turn, not once per message.

**Cost:** about 4,600 tokens of tool schemas and instructions ride along on every coordinator call. That's why the trim and summarize thresholds sit well above it.
