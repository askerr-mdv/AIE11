import { formatDate, rememberDirectives } from "./dates.js";
import { byId, button, drawer, icon, make, symbol } from "./ui.js";
import { recordName, showDirectives, showEngines, showRecord } from "./collection.js";
import { standardEngineNames } from "./engine-names.js";
import { readLines, showSteps } from "./steps.js";
import { showReport } from "./report.js";

const EXAMPLES = [
  [
    "scan",
    "Full assessment",
    "Which directives apply to ENG-004 at its next shop visit?",
    "Screen ENG-004 against the whole collection for our next shop visit. What applies?",
  ],
  [
    "time",
    "Compliance timing",
    "When is the clamp work due for ENG-002?",
    "Does the clamp directive apply to ENG-002, and when is the work due?",
  ],
  [
    "missing",
    "Missing records",
    "Does AD 2024-05-11 apply to ENG-003 without a powder date?",
    "The original records show no powder date for the rear hub on ENG-003. Does AD 2024-05-11 apply?",
  ],
  [
    "history",
    "Directive history",
    "Does AD 2023-16-07 still stand on its own for ENG-001?",
    "Check the Federal Register: does AD 2023-16-07 still stand on its own for ENG-001?",
  ],
];
const input = byId("q");
const initialPlaceholder = input.placeholder;
const sessionKey = "ad-scout-session";
const recordKey = "ad-scout-record";
let sessionId = sessionStorage.getItem(sessionKey);
let collection = null;
let selected = null;
let busy = false;

// The picker is optional. It shows the engine AD Scout will use if the question doesn't name one.
function showPick(name) {
  byId("pick").replaceChildren(icon("engine", 19), name ?? "Engine (optional)", icon("down", 15));
}

function selectRecord(record) {
  selected = record;
  if (record) sessionStorage.setItem(recordKey, record.configuration_id);
  else sessionStorage.removeItem(recordKey);
  const versions = collection.engine_records.filter((r) => r.engine_id === record?.engine_id);
  showPick(versions.length > 1 ? recordName(record) : record?.engine_id);
  byId("pick").title = record
    ? record.configuration_id + " · " + record.recorded_at.slice(11, 16) + " ET"
    : "Name an engine in your question, or choose one here";
}

/**
 * The record to show after an answer. A finished review sets it. After a refusal, a question back or a failure, the
 * chosen record stays unless the question named a different engine.
 */
function recordAfter(report, named) {
  const find = (id) => collection.engine_records.find((r) => r.configuration_id === id);
  if (report.configuration_id) return find(report.configuration_id);
  if (named.length !== 1 || named[0] === selected?.engine_id) return selected;
  const asked = find(report.requested_record);
  if (asked?.engine_id === named[0]) return asked;
  const records = collection.engine_records.filter((r) => r.engine_id === named[0]);
  return records.sort((a, b) => a.recorded_at.localeCompare(b.recorded_at)).at(-1) ?? selected;
}

function choose(record) {
  if (busy) return;
  drawer.close();
  if (record !== selected) home();
  selectRecord(record);
  input.focus({ preventScroll: true });
}

// Keep previous answers available for inspection. Opening an old answer never rewinds the agent session.
function archiveResult() {
  const article = byId("result").firstElementChild;
  if (!article) return;
  const recent = byId("recent");
  if (!recent.childElementCount) recent.append(make("h2", { text: "Session history" }));
  article.querySelector(".stamp").textContent = article.dataset.assessed ? "Previous assessment" : "Earlier response";
  const name = article.dataset.record;
  const caption = make("span", { className: "archive-title" });
  if (name) caption.append(make("span", { className: "tag", text: name }));
  caption.append(article.querySelector(".sub").textContent);
  const summary = make("summary", {
    className: "history",
    children: [caption, icon("down")],
  });
  const entry = make("details", { children: [summary, article] });
  recent.firstElementChild.after(entry);
}

function hero(title) {
  byId("sky").classList.toggle("tight", !!title);
  byId("heading").textContent = title || "Which directives apply?";
  byId("examples").hidden = !!title;
  input.placeholder = title ? "Ask a follow-up or select another engine…" : initialPlaceholder;
  window.scrollTo(0, 0);
}

function home() {
  if (busy) return;
  archiveResult();
  hero();
  if (collection) byId("error").textContent = "";
}

function setBusy(value) {
  busy = value;
  for (const id of ["send", "pick", "ads", "engines", "scope"]) byId(id).disabled = value || !collection;
  for (const id of ["reset", "research", "home"]) byId(id).disabled = value;
  for (const card of byId("cards").children) card.disabled = value || !collection;
  byId("ask").setAttribute("aria-busy", String(value));
  input.readOnly = value;
}

async function ask(question, fromExample = false) {
  if (busy || !collection) return;
  const error = byId("error");
  if (!question) {
    error.textContent = "Please type a question.";
    input.focus();
    return;
  }
  const request = standardEngineNames(question);
  if (request.length > input.maxLength) {
    error.textContent = "Shorten the question by " + (request.length - input.maxLength) + " characters.";
    return;
  }
  error.textContent = "";
  input.blur();
  archiveResult();
  hero("Research in progress");
  setBusy(true);
  const steps = showSteps(byId("progress"), byId("announce"));
  // Show the engine named in the question right away, so the picker never contradicts it.
  const named = [...new Set(request.match(/\bENG-\d{3}\b/g))];
  if (named.length === 1 && named[0] !== selected?.engine_id) showPick(named[0]);
  try {
    const response = await fetch("/api/ask/steps", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      // The picker's record travels beside the question. The server decides if the question asks for another one.
      body: JSON.stringify({
        question: request,
        session_id: sessionId,
        selection: { engine_id: selected?.engine_id ?? null, as_of: selected?.recorded_at ?? null },
      }),
      signal: AbortSignal.timeout(110000),
    });
    if (!response.ok) {
      const refused = await response.json().catch(() => null);
      throw new Error(
        typeof refused?.detail === "string"
          ? refused.detail
          : "That question couldn’t be sent. The server may be waking up. Please try again shortly.",
      );
    }
    let body = null;
    for await (const line of readLines(response)) {
      if (line.error) throw new Error(line.error);
      if (line.answer) body = line.answer;
      else steps.update(line);
    }
    if (!body) throw new Error("The connection closed before the review finished. Please try again.");
    sessionId = body.session_id;
    sessionStorage.setItem(sessionKey, sessionId);
    if (body.session_restarted) byId("recent").replaceChildren();
    const report = body.report;
    const record = collection.engine_records.find((r) => r.configuration_id === report.configuration_id);
    selectRecord(recordAfter(report, named));
    hero(record ? "Assessment · " + record.engine_id : "Research response");
    const article = showReport(
      { question, report, restarted: body.session_restarted },
      collection,
      (r) => showRecord(collection, r, selected, choose),
      home,
    );
    const summary = steps.summary(report);
    if (summary) article.prepend(summary);
    if (report.status === "clarification" && !selected && !named.length)
      article.querySelector(".reply div").append(
        button("link", [icon("engine"), "Choose an engine"], () =>
          showEngines(collection, null, (picked) => {
            choose(picked);
            ask(question, fromExample);
          }, true),
        ),
      );
    byId("result").replaceChildren(article);
    if (!fromExample && report.status !== "failed") input.value = "";
    if (report.status === "clarification") input.placeholder = "Type your answer to AD Scout’s question…";
    if (!drawer.open) article.focus({ preventScroll: true });
  } catch (e) {
    hero();
    error.textContent =
      e.name === "TimeoutError"
        ? "The request timed out. Please try again."
        : e instanceof TypeError
          ? "AD Scout couldn’t be reached. The server may be waking up, which takes about a minute. Please try again shortly."
          : e.message;
    if (!input.value) input.value = question;
    selectRecord(selected);
  } finally {
    steps.stop();
    setBusy(false);
  }
}

function setup() {
  EXAMPLES.forEach(([name, title, text, question], i) => {
    const card = button(
      "card",
      [
        symbol(name, i),
        icon("out", 19),
        make("b", { text: title }),
        make("span", { text: text.replaceAll("-", "‑") }),
      ],
      () => ask(question, true),
    );
    byId("cards").append(card);
  });
  byId("ask").onsubmit = (event) => {
    event.preventDefault();
    ask(input.value.trim());
  };
  input.oninput = () => {
    if (collection) byId("error").textContent = "";
  };
  input.onkeydown = (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      byId("ask").requestSubmit();
    }
  };
  byId("home").onclick = byId("research").onclick = home;
  byId("reset").onclick = () => {
    sessionStorage.removeItem(sessionKey);
    sessionStorage.removeItem(recordKey);
    sessionId = null;
    input.value = "";
    home();
    byId("recent").replaceChildren();
    if (collection) selectRecord(null);
    input.focus({ preventScroll: true });
  };
  byId("engines").onclick = () => showEngines(collection, selected, choose);
  byId("pick").onclick = () => showEngines(collection, selected, choose, true);
  byId("ads").onclick = byId("scope").onclick = () => showDirectives(collection);
  byId("retry").onclick = connect;
}

function rememberedRecord() {
  const stored = sessionStorage.getItem(recordKey);
  return collection.engine_records.find((r) => r.configuration_id === stored) ?? null;
}

// Render may be sleeping. Avoid sending any paid requests while the service starts.
async function connect() {
  setBusy(true);
  byId("retry").hidden = true;
  byId("error").textContent = "";
  const slow = setTimeout(() => {
    byId("waking").hidden = false;
  }, 1500);
  const deadline = Date.now() + 90000;
  try {
    while (Date.now() < deadline) {
      try {
        const response = await fetch("/api/health", {
          cache: "no-store",
          signal: AbortSignal.timeout(15000),
        });
        if (response.ok) break;
      } catch {
        /* Try again while Render starts. */
      }
      await new Promise((resolve) => setTimeout(resolve, 3000));
    }
    const response = await fetch("/api/collection", { signal: AbortSignal.timeout(15000) });
    if (!response.ok) throw new Error();
    collection = await response.json();
    rememberDirectives([...collection.directives, ...collection.history].map((d) => d.ad_id));
    selectRecord(rememberedRecord());
    byId("date").dateTime = collection.assessment_date;
    byId("date").textContent = formatDate(collection.assessment_date);
    byId("count").textContent = collection.directives.length + " directives";
  } catch {
    collection = null;
    byId("error").textContent = "The demo records couldn’t be loaded. The server may still be waking up.";
    byId("retry").hidden = false;
  } finally {
    clearTimeout(slow);
    byId("waking").hidden = true;
    setBusy(false);
  }
}
setup();
connect();
