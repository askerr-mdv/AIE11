// The page for AD Scout. All text from the server is added as plain text, never as HTML.

const EXAMPLES = [
  "Screen ENG-004 against the whole collection for our next shop visit. What applies?",
  "Does the clamp directive apply to ENG-002, and when is the work due?",
  "The original records show no powder date for the rear hub on ENG-003. Does AD 2024-05-11 apply?",
  "Check the Federal Register: does AD 2023-16-07 still stand on its own for ENG-001?",
];
const LABEL_STYLE = { "Applies": "applies", "Does not apply": "not", "Unresolved": "open" };
const PART_NAMES = {
  HPC_IBR7: "HPC 7th-stage rotor", HPC_IBR8: "HPC 8th-stage rotor", HPC_REAR_HUB: "HPC rear hub",
  HPT_HUB1: "HPT 1st-stage hub", HPT_HUB2: "HPT 2nd-stage hub",
};

const byId = (id) => document.getElementById(id);
const thread = byId("thread");
const input = byId("question");
const send = byId("send");
let sessionId = sessionStorage.getItem("ad-scout-session");
let busy = false;

/** Create an element with text and children. */
function make(tag, { text, className, children = [], ...attributes } = {}) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

function link(text, url) {
  return make("a", { text, href: url, target: "_blank", rel: "noopener noreferrer" });
}

/** Show the bold text and https links a model may write, without using HTML. */
function richText(tag, text) {
  const node = make(tag);
  const pattern = /\*\*(.+?)\*\*|\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    node.append(text.slice(last, match.index));
    node.append(match[1] ? make("strong", { text: match[1] }) : link(match[2], match[3]));
    last = match.index + match[0].length;
  }
  node.append(text.slice(last));
  return node;
}

function addList(parent, title, items) {
  if (!items.length) return;
  parent.append(make("h4", { text: title }), make("ul", { children: items.map((item) => richText("li", item)) }));
}

function showSources(citations, sources) {
  const rows = citations.map((citation) => {
    const source = sources.find((s) => s.ad_id === citation.ad_id && s.evidence_id === citation.evidence_id);
    const row = make("div", { className: "source" });
    row.append(make("strong", { text: `AD ${citation.ad_id}, ${readableId(citation.evidence_id)}` }), richText("p", citation.supports));
    if (source) {
      row.append(make("blockquote", { text: source.wording.replaceAll("``", "“").replaceAll("''", "”") }));
      row.append(link("Open the published rule", source.source_url));
    }
    return row;
  });
  const summary = make("summary", { text: `Check the FAA wording (${citations.length})` });
  return make("details", { children: [summary, ...rows] });
}

/** Turn a table row ID such as T3:30G4407:G2 into words. */
function readableId(id) {
  const [table, part, group] = id.split(":");
  if (!group) return `paragraph ${id}`;
  const subject = part === "all" ? "all listed hubs" : `part ${part}`;
  return `Table ${table.slice(1)}, ${subject}, Group ${group.slice(1).replace("+", " and ")}`;
}

function showFinding(finding, sources) {
  const box = make("section", { className: "finding" });
  box.append(make("div", {
    className: "finding-head",
    children: [
      make("h3", { text: `AD ${finding.ad_id}` }),
      make("span", { text: finding.label, className: `label ${LABEL_STYLE[finding.label]}` }),
    ],
  }));
  box.append(richText("p", finding.rationale));
  addList(box, "Required work and deadlines", finding.actions_and_timing);
  addList(box, "What’s missing", finding.missing_evidence);
  addList(box, "Engine facts used", finding.engine_facts);
  box.append(showSources(finding.citations, sources));
  return box;
}

function showReport(report) {
  const box = make("article", { className: "answer" });
  const { assessment } = report;
  if (report.configuration_id) {
    box.append(make("p", {
      className: "meta",
      text: `Engine record ${report.configuration_id} · Assessed as of ${report.assessment_date} · ${report.seconds} seconds`,
    }));
  }
  if (report.problems.length) {
    const notice = make("div", { className: "notice" });
    addList(notice, "This review is incomplete", report.problems);
    box.append(notice);
  }
  for (const paragraph of report.message.split("\n\n")) box.append(richText("p", paragraph));
  for (const note of report.notes) box.append(make("p", { className: "meta", text: note }));
  if (!assessment) return box;

  for (const finding of assessment.findings) box.append(showFinding(finding, report.sources));

  for (const old of assessment.replacements) {
    const section = make("section", { className: "finding" });
    section.append(make("h3", { text: `AD ${old.old_ad_id} was replaced` }));
    section.append(make("p", { text: `AD ${old.current_ad_id} replaced it, effective ${old.effective_date}.` }));
    section.append(showSources(old.citations, report.sources));
    box.append(section);
  }
  for (const check of report.public_checks) {
    const section = make("section", { className: "finding" });
    const checked = `Checked ${new Date(check.retrieved_at).toLocaleString()}.`;
    let outcome = {
      partial: `Not verified: the published text for AD ${check.ad_id} couldn’t be read.`,
      failed: "Not verified: the Federal Register couldn’t be reached.",
      not_found: `Not verified: no published FAA rule names AD ${check.ad_id}.`,
      not_confirmed: `Not verified: the rules found mention AD ${check.ad_id} but don’t confirm it.`,
    }[check.status] ?? `Not verified: AD ${check.ad_id}.`;
    if (check.status === "ok") {
      outcome = check.replaced_by
        ? `Verified: AD ${check.replaced_by} replaced AD ${check.ad_id}, effective ${check.replaced_on}.`
        : `Verified: AD ${check.ad_id} is published.`;
    }
    section.append(make("h3", { text: "Federal Register check" }));
    section.append(make("p", { text: `${outcome} ${checked}` }));
    section.append(make("ul", { children: check.source_urls.map((url) => make("li", { children: [link("Published rule " + url.split("/")[7], url)] })) }));
    box.append(section);
  }
  const review = make("section", { className: "finding" });
  addList(review, "Before you rely on this", assessment.engineer_review);
  box.append(review);
  return box;
}

async function ask(question) {
  if (busy) return;
  busy = send.disabled = true;
  byId("form-error").textContent = "";
  byId("intro").hidden = true;

  const heading = make("h2", { className: "question", text: question });
  const waiting = make("p", { className: "waiting" });
  const started = Date.now();
  const tick = () => {
    const seconds = Math.round((Date.now() - started) / 1000);
    waiting.textContent = `Checking the engine record and the directives… ${seconds}s. A full review can take about a minute.`;
  };
  tick();
  const timer = setInterval(tick, 1000);
  thread.append(heading, waiting);
  heading.scrollIntoView({ block: "start" });

  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, session_id: sessionId }),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "That question couldn’t be sent.");
    sessionId = body.session_id;
    sessionStorage.setItem("ad-scout-session", sessionId);
    if (body.session_restarted) {
      waiting.before(make("p", { className: "notice", text: "Your earlier session expired, so AD Scout started fresh. Please name the engine again." }));
    }
    waiting.replaceWith(showReport(body.report));
    input.value = "";
  } catch (error) {
    const message = error instanceof TypeError
      ? "AD Scout couldn’t be reached. The server may be waking up, which takes about a minute. Please try again shortly."
      : error.message;
    waiting.replaceWith(make("p", { className: "notice", text: message }));
    input.value = question;
  } finally {
    clearInterval(timer);
    busy = send.disabled = false;
  }
}

function showEngines(records) {
  for (const record of records) {
    const time = record.recorded_at.slice(11, 16);
    const rows = record.components.map((part) => make("tr", {
      children: [PART_NAMES[part.position] ?? part.position, part.part_number, part.serial_number ?? "Not recorded", part.powder_production_date ?? "Not recorded"]
        .map((text) => make("td", { text })),
    }));
    const head = make("tr", { children: ["Part", "Part number", "Serial", "Powder date"].map((text) => make("th", { text, scope: "col" })) });
    byId("engines").append(
      make("h4", { text: `${record.engine_id} · ${record.model} · ${time} record` }),
      make("div", { className: "table-scroll", children: [make("table", { children: [make("thead", { children: [head] }), make("tbody", { children: rows })] })] }),
    );
  }
}

/** Wake the server when the page opens. Asking waits until it answers or a minute and a half passes. */
async function wakeServer() {
  const deadline = Date.now() + 90_000;
  const banner = byId("waking");
  const slow = setTimeout(() => { banner.hidden = false; }, 1500);
  busy = send.disabled = true;
  while (Date.now() < deadline) {
    try {
      const response = await fetch("/api/health", { cache: "no-store", signal: AbortSignal.timeout(15_000) });
      if (response.ok) break;
    } catch {
      // Still starting. Try again after a short pause.
    }
    await new Promise((resolve) => setTimeout(resolve, 3000));
  }
  clearTimeout(slow);
  banner.hidden = true;
  busy = send.disabled = false;
}

async function start() {
  byId("examples").append(...EXAMPLES.map((text) => {
    const button = make("button", { text, type: "button" });
    button.addEventListener("click", () => ask(text));
    return button;
  }));
  byId("ask").addEventListener("submit", (event) => {
    event.preventDefault();
    const question = input.value.trim();
    if (question) ask(question);
    else byId("form-error").textContent = "Please type a question.";
  });
  input.addEventListener("input", () => { byId("form-error").textContent = ""; });
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      byId("ask").requestSubmit();
    }
  });
  byId("new-session").addEventListener("click", () => {
    sessionStorage.removeItem("ad-scout-session");
    location.reload();
  });

  await wakeServer();
  const response = await fetch("/api/collection");
  if (!response.ok) return;
  const collection = await response.json();
  showEngines(collection.engine_records);
  byId("directives").append(...collection.directives.map((d) => make("li", {
    children: [link(`AD ${d.ad_id}`, d.source_url), `: ${d.topic}. Effective ${d.effective_date}.`],
  })));
}

start();
