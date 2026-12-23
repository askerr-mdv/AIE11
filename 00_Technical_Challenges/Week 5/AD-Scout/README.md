# AD Scout

AD Scout helps an airline powerplant engineer check which FAA Airworthiness Directives (ADs) apply to one engine before a shop visit. It compares the engine's installed parts with the published rules, cites the exact paragraph behind each finding and flags what still needs checking.

This is my certification project for The AI Engineering Bootcamp. The [challenge instructions](../README.md) are one folder up. It uses public FAA directives and **fictional engine records only**. It is a research aid. It never certifies compliance, changes records or approves a return to service.

| Document | What it covers |
| --- | --- |
| [SUBMISSION.md](SUBMISSION.md) | The certification write-up, task by task |
| [architecture_decision.md](architecture_decision.md) | The planned design and why |
| [build_decisions.md](build_decisions.md) | What I decided while building it, and what testing showed |
| [measure-of-success.md](measure-of-success.md) | The acceptance criteria and how each is scored |

## How it works

1. A short model call reads the question and finds the engine and directives. Requests to sign off work are refused here.
2. Python loads the engine record and lists the directives in effect on the assessment date, February 17, 2026. It looks up the wording every review needs and compares the powder dates.
3. A research agent searches the directives and writes one finding per directive: *Applies*, *Does not apply* or *Unresolved*.
4. Python checks that every directive has a finding, every cited paragraph was really retrieved and no powdered metal exclusion contradicts the recorded dates.
5. The page shows each finding with the FAA's exact wording.

The stack is GPT-6.2 Sol, LangChain and LangGraph, hybrid search with OpenAI embeddings, BM25 and Qdrant in memory, FastAPI and LangSmith tracing.

## Run it locally

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and an OpenAI API key. The search index is already built, so this takes a few minutes.

```sh
git clone https://github.com/askerr-mdv/AIE11.git
cd "AIE11/00_Technical_Challenges/Week 5/AD-Scout"
uv sync
cp .env.example .env
```

Open `.env` and set `OPENAI_API_KEY`. To record traces, also set `LANGSMITH_API_KEY` and `LANGSMITH_TRACING=true`. Never commit `.env`.

```sh
uv run uvicorn agent_app.api:app --reload
```

Open http://localhost:8000 and click an example question. Press Ctrl+C to stop.

## Other commands

```sh
uv run python -m pytest -q                  # offline tests, no key needed
uv run python -m agent_app "Does AD 2023-20-11 cover the rear hub on ENG-005 at 08:00?" "What about the 11:00 record?"
uv run python -m evaluation.run_probes      # retrieval score, Evidence Recall@5
uv run python -m evaluation.run_eval        # all 34 evaluation requests, about 15 minutes and $1
```

To rebuild the search index after changing the passages, run `uv run python -m ingestion.build_corpus`, then `uv run python -m ingestion.build_index`. The second command makes a small paid call to OpenAI.

## Project layout

| Folder | Contents |
| --- | --- |
| `agent_app/` | Request reading, research agent, tools, session memory and the web API |
| `ingestion/` | Splits the published directives into passages and builds the search index |
| `evaluation/` | Retrieval and answer-key checks. The app never reads the answer key. |
| `frontend/` | The web page |
| `tests/` | Offline tests |
| `data/` | The directive list, saved FAA pages, passages and vectors |
| `baseline/v1.0/` | The frozen evaluation cases |

## Deployment

AD Scout runs as one free Render web service whose root directory is `00_Technical_Challenges/Week 5/AD-Scout`. `render.yaml` lists the same build command, start command and settings for reference. The API keys are entered in Render, never in the repository. Memory lasts only while the server runs. A free service sleeps after 15 minutes without traffic and takes about a minute to wake.
