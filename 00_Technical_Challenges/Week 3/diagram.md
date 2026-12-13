# One request through the four pillars

The README's flow, for **"Plan me a peanut-free week of meals"**.

Pillars: ① planning · ② context · ③ delegation · ④ memory. The dashed box is my Step 4 change.

```mermaid
---
config:
  theme: neutral
---
flowchart TB
    A([Sam's message]) -->|before the model runs| B["④ Recall preferences<br/>(Step 4 middleware)"]
    B -->|① plan| C["write_todos<br/>coordinator"]
    C -->|③ delegate| D["task<br/>nutrition specialist, gpt-5.4-mini"]
    D -->|② offload| E["write_file<br/>meal_plan.md"]
    E -->|④ remember| F["remember_preference<br/>new facts only"]
    F -->|done| G([Reply])

    classDef step4 stroke-dasharray: 5 3,stroke-width:2px
    class B step4
```

**Step by step:**

| Step | Pillar | What happens | Model |
|---|---|---|---|
| Recall | ④ | My middleware searches the store and adds "allergic to peanuts" to the prompt before the model runs. No tool call is needed. | none (an embedding search) |
| `write_todos` | ① | The coordinator writes a plan it can tick off. | coordinator |
| `task` | ③ | The nutrition specialist builds the plan in its own context window; only the finished plan comes back. | worker |
| `write_file` | ② | The plan goes to `workspace/meal_plan.md`, not into the chat. | coordinator |
| `remember_preference` | ④ | If Sam mentioned a new preference, it's saved for next time. | coordinator |

**Where my Step 4 change sits:** the first box. Before, recall was a tool the model could skip, and after `/new` it did, suggesting peanut butter. Now it runs on every call.

For the full layer-by-layer view, see `harness_diagram.md`.
