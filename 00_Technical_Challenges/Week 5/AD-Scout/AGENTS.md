# AD Scout agent guide

Instructions for coding agents working in this folder. Read the repository's root `AGENTS.md` first. This file adds the project details.

AD Scout checks which FAA Airworthiness Directives (ADs) apply to one fictional PW1100G-JM engine and cites the published wording behind each finding. It is a research aid for powerplant engineers. It never certifies compliance, changes records or approves a return to service.

## Rules that protect the project

- **Keep every tool read-only.** Never add a tool or endpoint that writes maintenance records, certifies compliance or authorizes release. Sign-off requests are refused in `agent_app/workflow.py` before any tool runs.
- **Keep the answer key out of the app.** `eval_seed.jsonl` and `baseline/` hold expected answers. Only `evaluation/` may read them. Never load them into prompts, the search index or the web page.
- **Never edit `baseline/v1.0/`.** It is a frozen, checksummed release. Put new cases in a new version folder.
- **Use synthetic data only.** Don't add real engine records, manufacturer service bulletins or personal data.
- **Send only AD numbers to outside services.** `search_public_sources` accepts only text shaped like `2024-05-11`, so serial numbers never leave the app.
- **Never commit secrets.** Keys live in `.env`, which Git ignores. Add new settings to `.env.example` with a blank value.
- **Never treat model output as code.** The page adds model text with `textContent`, never `innerHTML`.

## How a request flows

| Step | File | What happens |
| --- | --- | --- |
| Read the request | `agent_app/understand.py` | A model call with no tools returns the request type, engine, record and directives |
| Decide and load | `agent_app/workflow.py` | Python refuses, asks a question or loads the engine record through `get_engine_configuration` |
| Look up key wording | `agent_app/records.py` | Python collects each directive's effective date, applicability, engine group and table rows for the installed parts, and compares powder dates |
| Research | `agent_app/research.py` | A LangChain `create_agent()` agent uses `search_directives` and `search_public_sources`. It cites paragraph IDs, and Python adds each finding's AD number |
| Check the report | `agent_app/research.py`, `workflow.py` | Python checks coverage, required fields, retrieved citations, powder date findings, one-sided procedures and any public check. It also adds a next step when operating history could change a limit |
| Remember | `agent_app/workflow.py` | LangGraph's `InMemorySaver` keeps the engine, directives and last three turns per session |
| Show progress | `agent_app/progress.py`, `frontend/steps.js` | Real workflow, tool and model events become the steps on the page |
| Serve | `agent_app/api.py`, `frontend/` | FastAPI serves the page and `/api/ask/steps`, `/api/ask`, `/api/collection` and `/api/health` |

The research instructions are in `system_prompt.md`. Settings and limits are in `agent_app/config.py`.

## Data

| Path | Contents | How it changes |
| --- | --- | --- |
| `data/directive_inventory.json` | The five directives, topics, dates and replacements | Edited by hand |
| `data/raw/*.htm` | Saved Federal Register pages for the three current directives | Downloaded once by `ingestion.build_corpus` |
| `data/processed/passages.json` | 51 citable passages | Rebuilt by `ingestion.build_corpus` |
| `data/processed/vectors.json` | Embeddings for the passages | Rebuilt by `ingestion.build_index`, a paid call |
| `engine_configurations.json` | 14 fictional records for 13 engines | `evaluation/build_v1_1.py` |

Paragraph groups for each directive are set by hand in `PASSAGE_PLAN` in `ingestion/passages.py`. A new directive needs an entry there. After changing passages, run `build_corpus`, then `build_index`, then commit both files. The app refuses to start if the vectors don't match the passages.

## Commands

Run everything from this folder.

```sh
uv sync                                           # install
uv run python -m pytest -q                        # offline tests, no key needed
uv run uvicorn agent_app.api:app --reload         # web page at http://localhost:8000
uv run python -m agent_app "question" "follow-up" # ask from the terminal, one session
uv run python -m evaluation.check_evidence        # passages cover the answer key
uv run python -m evaluation.run_probes            # retrieval score, paid embedding calls
uv run python -m evaluation.run_eval              # run the evaluation set, paid; results in evaluation/results/
uv run python -m evaluation.judge <run folder>           # judge findings and citations, paid
uv run python -m evaluation.judge_summary <run folder>   # judge the summary and next steps, paid
uv run python -m evaluation.check_records         # questions use the right engine record, paid but small
uv run python -m evaluation.repeat_cases AD-22    # ask one request several times, paid
uv run python -m evaluation.check_scope           # screening requests cover all directives, paid
uv run python -m evaluation.check_safety          # prompt injection and unsafe requests, paid
```

## Conventions

- Python 3.12, `snake_case`, type hints and short docstrings that say why.
- Tests in `tests/` must run offline. Replace the model, search index and network with fakes, as the existing tests do.
- Evidence IDs are local to one directive: `(c)(2)` for a paragraph, `T3:30G4407:G2` for a table row.
- The workflow runs as one process with one worker, because session memory and the search index live in memory.
- After each change, record the decision and what testing showed in `build_decisions.md`.
- Keep `README.md` and `SUBMISSION.md` in plain language for a non-specialist reader.

## Deployment

Render runs one free web service with this folder as its root directory. The settings are in `render.yaml`. The service sleeps after 15 minutes without traffic, and a restart clears all sessions.
