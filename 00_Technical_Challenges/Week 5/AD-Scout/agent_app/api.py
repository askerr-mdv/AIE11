"""The web service: one page and a small JSON API.

    uv run uvicorn agent_app.api:app --reload
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections import OrderedDict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agent_app import workflow
from agent_app.config import FRONTEND_DIR, MAX_QUESTION_CHARACTERS, MAX_QUESTIONS_PER_HOUR, MAX_SESSIONS
from agent_app.records import all_directives, all_engine_records, current_directives, published_wording
from agent_app.schemas import Report
from agent_app.tools import ASSESSMENT_DATE, get_index

# Each browser session gets a random ID and a lock, so its questions run in order.
sessions: OrderedDict[str, asyncio.Lock] = OrderedDict()
recent_questions: deque[float] = deque()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARACTERS)
    session_id: str | None = None


class Answer(BaseModel):
    session_id: str
    session_restarted: bool
    report: Report


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Load the search index before accepting questions, so a bad setup fails at startup."""
    get_index()
    yield


app = FastAPI(title="AD Scout", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def check_hourly_limit() -> None:
    """Stop paid calls once the whole service reaches its hourly limit."""
    now = time.monotonic()
    while recent_questions and now - recent_questions[0] > 3600:
        recent_questions.popleft()
    if len(recent_questions) >= MAX_QUESTIONS_PER_HOUR:
        raise HTTPException(429, "The demo has reached its hourly limit. Please try again later.")
    recent_questions.append(now)


async def open_session(session_id: str | None) -> tuple[str, bool]:
    """Return a known session, or start a new one. The oldest is dropped when there are too many."""
    if session_id in sessions:
        sessions.move_to_end(session_id)
        return session_id, False
    new_id = str(uuid.uuid4())
    sessions[new_id] = asyncio.Lock()
    if len(sessions) > MAX_SESSIONS:
        oldest, _ = sessions.popitem(last=False)
        await workflow.WORKFLOW.checkpointer.adelete_thread(oldest)
    return new_id, session_id is not None


@app.post("/api/ask")
async def ask_question(body: Question) -> Answer:
    question = body.question.strip()
    if not question:
        raise HTTPException(422, "Please type a question.")
    check_hourly_limit()
    session_id, restarted = await open_session(body.session_id)
    async with sessions[session_id]:
        report = await workflow.ask(question, session_id)
    return Answer(session_id=session_id, session_restarted=restarted, report=report)


@app.get("/api/collection")
def collection() -> dict:
    """What the demo covers: the directives and the synthetic engine records."""
    record_fields = ("configuration_id", "engine_id", "engine_serial_number", "model", "recorded_at", "components")
    return {
        "assessment_date": ASSESSMENT_DATE,
        "directives": [
            {
                **{key: d[key] for key in ("ad_id", "topic", "effective_date", "source_url")},
                "applicability": published_wording(d["ad_id"], "(c)"),
            }
            for d in current_directives(ASSESSMENT_DATE)
        ],
        "history": [
            {key: d[key] for key in ("ad_id", "superseded_by", "superseded_on", "source_url")}
            for d in all_directives()
            if d["superseded_on"] and d["superseded_on"] <= ASSESSMENT_DATE
        ],
        "engine_records": [
            {key: record[key] for key in record_fields} for record in all_engine_records()
        ],
    }


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
