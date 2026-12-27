// Show what AD Scout is doing. Each step arrives from the server when it really starts.
import { icon, make } from "./ui.js";

// Each row changes its wording in place: what will happen, what is happening, what was done.
const STAGES = [
  ["scope", "Identify", "Identifying", "Identified", "assessment scope"],
  ["engine", "Load", "Loading", "Loaded", "engine configuration"],
  ["search", "Retrieve", "Retrieving", "Retrieved", "regulatory evidence"],
  ["assess", "Assess", "Assessing", "Assessed", "directive applicability"],
  ["check", "Check", "Checking", "Checked", "citations and completeness"],
];
const VERB = { pending: 1, active: 2, failed: 2, done: 3, warning: 3 };
const MARK = { done: "check", warning: "alert", failed: "x" };
const SPOKEN = { warning: "Needs attention: ", failed: "Failed: " };

/** Read a response that sends one JSON object per line. */
export async function* readLines(response) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let waiting = "";
  while (true) {
    const { value, done } = await reader.read();
    waiting += done ? decoder.decode() : decoder.decode(value, { stream: true });
    const lines = waiting.split("\n");
    waiting = lines.pop(); // The last piece may be half a line.
    for (const line of lines) if (line) yield JSON.parse(line);
    if (done) return;
  }
}

function mark(state) {
  return make("span", { className: "mark", children: MARK[state] ? [icon(MARK[state], 14)] : [] });
}

function drawRow({ stage, state, detail }) {
  const label = make("span", { text: stage[VERB[state]] + " " + stage[4] });
  if (SPOKEN[state]) label.prepend(make("span", { className: "unseen", text: SPOKEN[state] }));
  return make("li", {
    className: "is-" + state,
    children: [mark(state), label, make("span", { className: "fact", text: detail })],
  });
}

/** Draw the step list. Screen readers hear each new step once, not every second. */
export function showSteps(box, announce) {
  const started = Date.now();
  const rows = STAGES.map((stage) => ({ stage, state: "pending", detail: "" }));
  const list = make("ol", { className: "steps" });
  const clock = make("p", { className: "clock" });
  box.replaceChildren(list, clock);

  const draw = () => list.replaceChildren(...rows.map(drawRow));
  const update = ({ stage, detail, state }) => {
    const at = rows.findIndex((row) => row.stage[0] === stage);
    if (at < 0) return;
    const row = rows[at];
    const isNew = state === "active" && row.state !== "active";
    if (state === "active") {
      // The agent can go back to searching, so later steps return to pending.
      rows.forEach((other, i) => {
        if (i < at) other.state = "done";
        if (i > at) Object.assign(other, { state: "pending", detail: "" });
      });
    }
    Object.assign(row, { state, detail });
    draw();
    if (isNew) announce.textContent = row.stage[2] + " " + row.stage[4];
  };
  const tick = () => {
    clock.textContent = Math.round((Date.now() - started) / 1000) + "s · A full review can take about a minute.";
  };
  update({ stage: "scope", detail: "", state: "active" });
  tick();
  const timer = setInterval(tick, 1000);

  return {
    update,
    /** Fold the finished list into one line for the top of the report. Refusals and questions had no review. */
    summary(report) {
      const [state, title] =
        { complete: ["done", "Review complete"], incomplete: ["warning", "Review incomplete"], failed: ["failed", "Review failed"] }[
          report.status
        ] ?? [];
      if (!state) return null;
      const total = report.directives_checked.length;
      const facts = [title, total && total + (total === 1 ? " directive" : " directives"), Math.round(report.seconds) + "s"];
      return make("details", {
        className: "runlog",
        children: [
          make("summary", {
            className: "is-" + state,
            children: [mark(state), make("span", { text: facts.filter(Boolean).join(" · ") }), icon("down", 16)],
          }),
          make("ol", { className: "steps", children: rows.map(drawRow) }),
        ],
      });
    },
    stop() {
      clearInterval(timer);
      box.replaceChildren();
      announce.textContent = "";
    },
  };
}
