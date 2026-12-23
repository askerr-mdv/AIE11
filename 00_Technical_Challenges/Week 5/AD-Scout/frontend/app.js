import { byId, button, drawer, formatDate, icon, make, symbol } from "./ui.js";
import { recordName, showDirectives, showEngines, showRecord } from "./collection.js";
import { standardEngineNames } from "./engine-names.js";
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

function selectRecord(record) {
  selected = record;
  sessionStorage.setItem(recordKey, record.configuration_id);
  const versions = collection.engine_records.filter((r) => r.engine_id === record.engine_id);
  const name = versions.length > 1 ? recordName(record) : record.engine_id;
  byId("pick").replaceChildren(icon("engine", 19), name, icon("down", 15));
  byId("pick").title = record.configuration_id + " · " + record.recorded_at.slice(11, 16) + " ET";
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
  article.querySelector(".stamp").textContent = "Earlier result";
  const name = article.querySelector(".title .link")?.textContent;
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

// Send the selected record through the existing question contract. Explicit engine and time references win.
function withSelection(typed) {
  const question = standardEngineNames(typed);
  const engines = question.match(/\bENG-\d+\b/g) ?? [];
  const namesSelected = engines.length === 1 && engines[0] === selected.engine_id;
  if (engines.length && !namesSelected) return question;
  const multiple = collection.engine_records.some(
    (r) => r.engine_id === selected.engine_id && r !== selected,
  );
  const specifiesTime =
    /\b(?:\d{1,2}:\d{2}|\d{1,2}\s*(?:am|pm)|latest|newest|(?:earlier|later|original) record|v\d+)\b/i.test(
      question,
    );
  const time = multiple && !specifiesTime ? " at " + selected.recorded_at.slice(11, 16) + " ET" : "";
  if (namesSelected && !time) return question;
  return "For " + selected.engine_id + time + ", " + question;
}

async function ask(question, fromExample = false) {
  if (busy || !collection) return;
  const error = byId("error");
  if (!question) {
    error.textContent = "Please type a question.";
    input.focus();
    return;
  }
  const request = fromExample ? question : withSelection(question);
  if (request.length > input.maxLength) {
    error.textContent =
      "Shorten the question by " +
      (request.length - input.maxLength) +
      " characters to include the engine selection.";
    return;
  }
  error.textContent = "";
  input.blur();
  archiveResult();
  hero("Research in progress");
  setBusy(true);
  const started = Date.now();
  const progress = byId("progress");
  const tick = () => {
    progress.textContent =
      "Checking the engine record and directives… " +
      Math.round((Date.now() - started) / 1000) +
      "s. A full review can take about a minute.";
  };
  tick();
  const timer = setInterval(tick, 1000);
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: request, session_id: sessionId }),
      signal: AbortSignal.timeout(110000),
    });
    const body = await response.json().catch(() => null);
    if (!response.ok || !body?.report)
      throw new Error(
        typeof body?.detail === "string"
          ? body.detail
          : "That question couldn’t be sent. The server may be waking up. Please try again shortly.",
      );
    sessionId = body.session_id;
    sessionStorage.setItem(sessionKey, sessionId);
    if (body.session_restarted) byId("recent").replaceChildren();
    const report = body.report;
    const record = collection.engine_records.find((r) => r.configuration_id === report.configuration_id);
    if (record) selectRecord(record);
    hero(record ? "Assessment · " + record.engine_id : "Research response");
    const article = showReport(
      { question, report, restarted: body.session_restarted },
      collection,
      (r) => showRecord(collection, r, selected, choose),
      home,
    );
    byId("result").replaceChildren(article);
    if (!fromExample && report.status !== "failed") input.value = "";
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
  } finally {
    clearInterval(timer);
    progress.textContent = "";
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
    if (collection) selectRecord(defaultRecord());
    input.focus({ preventScroll: true });
  };
  byId("engines").onclick = () => showEngines(collection, selected, choose);
  byId("pick").onclick = () => showEngines(collection, selected, choose, true);
  byId("ads").onclick = byId("scope").onclick = () => showDirectives(collection);
  byId("retry").onclick = connect;
}

function defaultRecord() {
  const stored = sessionStorage.getItem(recordKey) ?? "ENG-004-v1";
  return collection.engine_records.find((r) => r.configuration_id === stored) ?? collection.engine_records[0];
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
    selectRecord(defaultRecord());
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
