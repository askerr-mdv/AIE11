"""Pillars ①②  + the capstone assembly.  ✏️ YOURS TO WRITE.

This is Deep Agents Task 12 - the one ``create_deep_agent`` call that wires all
four pillars together into the Pocket Wellness Coach:

    ① Planning            -> TodoListMiddleware (the write_todos tool)
    ② Context management  -> the filesystem backend (given, in models.py)
                             + SummarizationMiddleware + ContextEditingMiddleware
    ③ Delegation          -> subagents (subagents.py)
    ④ Memory              -> the store's two tools (memory.py)

    ...plus skills (the shipped skills/ library) and a local guide tool + web
    search as the two grounding sources.

Two functions:

    build_middleware(worker)              -> Pillars ① and ②
    build_wellness_agent(user_id=...)     -> the whole coach

Reference: Deep Agents notebook, Task 2 (TodoListMiddleware), Task 6
(Summarization + ContextEditing), and Task 12 (the complete agent).
"""

from __future__ import annotations

from pathlib import Path

from langchain.agents.middleware import ClearToolUsesEdit, ContextEditingMiddleware, ModelRequest, TodoListMiddleware, dynamic_prompt

from deepagents.middleware.summarization import SummarizationMiddleware

from deepagents import create_deep_agent

from deepagents.backends import CompositeBackend, FilesystemBackend

from .knowledge import make_guide_tool
from .memory import build_store, make_memory_tools
from .models import coordinator_model, make_backend, worker_model
from .subagents import build_specialists

SKILLS_DIR = str((Path(__file__).parent.parent / "skills").absolute())

SYSTEM_PROMPT = """You are the Pocket Wellness Coach - a deep agent running a \
30-Day Wellness Challenge for the user.

WORKFLOW for any non-trivial request:
1. recall_preferences to load what you already know about the user.
2. write_todos to lay out the steps, and keep it updated as you work.
3. Delegate domain work to your specialists via the task tool instead of doing
   it all yourself.
4. Follow a skill's SKILL.md when the request matches one.
5. Offload long outputs - the 30-day plan, each daily check-in, the weekly
   report - to their own files in the workspace so the chat stays focused.
6. remember_preference whenever the user shares a durable goal, constraint,
   injury, allergy, or preference.
7. Finish with a short summary and the list of files you wrote.

The user is Sam."""


def build_middleware(worker, backend) -> list:
    """Return the middleware stack - Pillars ① (planning) and ② (context).

    Args:
        worker: the cheap model, used to run summarization so recaps are cheap.
        backend: the backend for the agent.

    Returns:
        A list containing, at minimum:

        - a ``TodoListMiddleware()`` - Pillar ①, adds the ``write_todos`` tool so
          the coach plans the 30 days instead of improvising;
        - a ``SummarizationMiddleware(model=worker, trigger=..., keep=...)`` -
          Pillar ②, recaps old turns once history gets long;
        - (recommended) a ``ContextEditingMiddleware(edits=[ClearToolUsesEdit(
          ...)])`` - clears the heavy bodies of old tool results.

    Hint:
        A 30-day, multi-step, many-tool run is exactly what overflows a plain
        loop. Copy the stack from Deep Agents Task 6 and pick your own
        ``trigger`` / ``keep`` numbers - then justify them in DECISIONS.md.
    """
    planning = TodoListMiddleware()
    context = ContextEditingMiddleware(edits=[ClearToolUsesEdit(trigger=25000, keep=3)])
    summary = SummarizationMiddleware(model=worker, backend=backend, trigger=("tokens", 40000), keep=("messages", 20))
    return [planning, context, summary]


def make_recall_middleware(store, user_id: str):
    """Deterministic recall: inject the user's stored preferences into the
    system prompt before EVERY model call (the Session 5 node, as middleware)."""
    namespace = (user_id, "preferences")  # same namespace the memory tools use

    @dynamic_prompt
    def inject_preferences(request: ModelRequest) -> str:
        base = request.system_prompt or ""
        # search the store using the user's latest message, like Session 5 did
        last_user = next((m for m in reversed(request.messages) if m.type == "human"), None)
        query = last_user.text if last_user else ""
        hits = store.search(namespace, query=query, limit=5)
        if not hits:
            return base
        facts = "\n".join(f"- {h.value['text']}" for h in hits)
        # append, never replace: the returned string BECOMES the system prompt
        return f"{base}\n\n## What you already know about this user\n{facts}"

    return inject_preferences


def build_wellness_agent(user_id: str = "sam"):
    """Assemble the complete Wellness Deep Agent - all four pillars in one call.

    Wire together the pieces the other modules give you and hand them to
    ``create_deep_agent``:

        - ``model``       = ``coordinator_model()``
        - ``backend``     = ``make_backend()``          (Pillar ②, given)
        - ``tools``       = the guide tool (``make_guide_tool()``), optional web
                            search, and the two memory tools
                            (``make_memory_tools(build_store(), user_id)``) - Pillar ④
        - ``subagents``   = ``build_specialists(worker_model(), tools=...)`` - Pillar ③
        - ``skills``      = ``[SKILLS_DIR]``
        - ``middleware``  = ``build_middleware(worker_model(), backend)`` - Pillars ①②,
            same as above
        - ``system_prompt`` = ``SYSTEM_PROMPT``

    Args:
        user_id: whose long-term memory this coach reads and writes.

    Returns:
        The compiled deep agent (call ``.invoke({"messages": [...]})`` on it).

    Hint:
        This is Deep Agents Task 12. ``from deepagents import create_deep_agent``.
        The store is NOT a ``create_deep_agent`` argument - it reaches the agent
        only through the two memory tools that close over it, so build the store
        once here and pass its tools in ``tools=``.
    """
    backend = CompositeBackend(
      default=make_backend(),
      routes={"/skills/": FilesystemBackend(root_dir=SKILLS_DIR, virtual_mode=True)},
)
    
    worker = worker_model()
    store = build_store()
    middleware = build_middleware(worker, backend) + [make_recall_middleware(store, user_id)]
    memory_tools = make_memory_tools(store, user_id)
    shared_tools = [make_guide_tool()]
    tools = memory_tools + shared_tools
    specialists = build_specialists(worker, tools=shared_tools)
    return create_deep_agent(
        model=coordinator_model(),
        backend=backend,
        tools=tools,
        subagents=specialists,
        skills=["/skills/"],
        middleware=middleware,
        system_prompt=SYSTEM_PROMPT
    )
