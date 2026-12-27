import { formatDate, formatTime, plainDates } from "./dates.js";
import { button, icon, link, make, openPanel, symbol } from "./ui.js";

const LABEL_STYLE = { Applies: "", "Does not apply": "no", Unresolved: "missing" };
const STATES = {
  complete: "Assessment",
  incomplete: "Incomplete review",
  refused: "Request declined",
  clarification: "More information needed",
  failed: "Review failed",
};

// Replies that come before any review. They have no findings, so they say what happens next.
const NOT_REVIEWED = {
  refused: ["shield", "No review was run and no record was changed."],
  clarification: ["search", "Reply in the box above. You don’t need to repeat your question."],
};

/** Show the bold text and https links a model may write, without using HTML. Dates get their month spelled out. */
function richText(tag, text) {
  const node = make(tag);
  const pattern = /\*\*(.+?)\*\*|\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    node.append(plainDates(text.slice(last, match.index)));
    node.append(match[1] ? make("strong", { text: plainDates(match[1]) }) : link(match[2], match[3]));
    last = match.index + match[0].length;
  }
  node.append(plainDates(text.slice(last)));
  return node;
}

function addList(parent, title, items) {
  if (!items.length) return;
  parent.append(
    make("h4", { text: title }),
    make("ul", { children: items.map((item) => richText("li", item)) }),
  );
}

/** Turn a table row ID such as T3:30G4407:G2 into words. */
function readableId(id) {
  const [table, part, group] = id.split(":");
  if (!group) return `paragraph ${id}`;
  const subject = part === "all" ? "all listed hubs" : `part ${part}`;
  return `Table ${table.slice(1)}, ${subject}, Group ${group.slice(1).replace("+", " and ")}`;
}

function showPublicCheck(check) {
  const section = make("section", { className: "panel verification" });
  const checked = `Checked ${formatTime(check.retrieved_at)}.`;
  let outcome =
    {
      partial: `Not verified: the published text for AD ${check.ad_id} couldn’t be read.`,
      failed: "Not verified: the Federal Register couldn’t be reached.",
      not_found: `Not verified: no published FAA rule names AD ${check.ad_id}.`,
      not_confirmed: `Not verified: the rules found mention AD ${check.ad_id} but don’t confirm it.`,
    }[check.status] ?? `Not verified: AD ${check.ad_id}.`;
  if (check.status === "ok" && (check.replaced_by || check.requested_ad_published)) {
    outcome = check.replaced_by
      ? `Verified: AD ${check.replaced_by} replaced AD ${check.ad_id}, effective ${formatDate(check.replaced_on)}.`
      : `Verified: AD ${check.ad_id} is published.`;
  }
  section.append(make("h3", { text: "Federal Register check" }));
  section.append(make("p", { text: `${outcome} ${checked}` }));
  section.append(
    make("ul", {
      children: check.source_urls.map((url, index) =>
        make("li", { children: [link("Published rule " + (index + 1), url)] }),
      ),
    }),
  );
  return section;
}
function evidenceButton(citations, sources) {
  return button("evidence", [icon("book"), "Check FAA wording (" + citations.length + ")"], () => {
    const rows = citations.map((citation) => {
      const source = sources.find(
        (s) => s.ad_id === citation.ad_id && s.evidence_id === citation.evidence_id,
      );
      const row = make("section", {
        className: "quote",
        children: [
          make("h3", { text: "AD " + citation.ad_id + " · " + readableId(citation.evidence_id) }),
          richText("p", citation.supports),
        ],
      });
      if (source?.wording) {
        row.append(
          make("blockquote", { text: source.wording }),
          link("Open published rule", source.source_url),
        );
      } else {
        row.append(
          make("p", {
            className: "warning",
            text: "The cited wording was not returned. Check the published directive.",
          }),
        );
      }
      return row;
    });
    openPanel("FAA evidence", ...rows);
  });
}

function showFinding(finding, report, collection) {
  const index = collection.directives.findIndex((d) => d.ad_id === finding.ad_id);
  const topic = collection.directives[index]?.topic.split(":")[0] ?? "Directive finding";
  const summary = make("summary", {
    children: [
      symbol(["engine", "scan", "time"][index] ?? "book", index),
      make("div", {
        children: [
          make("span", { className: "tag", text: "AD " + finding.ad_id }),
          make("h3", { text: topic }),
        ],
      }),
      make("span", { className: "pill push " + LABEL_STYLE[finding.label], text: finding.label }),
      icon("down"),
    ],
  });
  const detail = make("div", { className: "detail", children: [richText("p", finding.rationale)] });
  addList(detail, "Required work and deadlines", finding.actions_and_timing);
  addList(detail, "Missing evidence", finding.missing_evidence);
  addList(detail, "Engine facts used", finding.engine_facts);
  if (finding.citations.length) detail.append(evidenceButton(finding.citations, report.sources));
  const panel = make("details", { className: "finding", children: [summary, detail] });
  panel.open = report.assessment.findings.length === 1;
  return panel;
}

function headline(report) {
  if (report.status !== "complete" || !report.assessment) return STATES[report.status];
  const findings = report.assessment.findings;
  if (findings.length === 1) return "AD " + findings[0].ad_id + " · " + findings[0].label;
  const counts = Object.keys(LABEL_STYLE)
    .map((label) => [findings.filter((f) => f.label === label).length, label])
    .filter(([n]) => n);
  return (
    counts
      .map(([n, label], i) => {
        const noun = i ? "" : n === 1 ? " directive" : " directives"; // Only the first count needs it.
        if (label === "Unresolved") return n + noun + " unresolved";
        if (label === "Applies") return n + noun + (n === 1 ? " applies" : " apply");
        return n + noun + (n === 1 ? " does not apply" : " do not apply");
      })
      .join(" · ") || "Assessment"
  );
}

export function showReport(item, collection, onRecord, onHome) {
  const { question, report, restarted } = item;
  const record = collection.engine_records.find((r) => r.configuration_id === report.configuration_id);
  const title = make("div", { className: "title", children: [make("h2", { text: headline(report) })] });
  if (record) title.append(button("link", [icon("engine"), "View engine record"], () => onRecord(record)));
  const box = make("article", {
    className: "report",
    tabindex: "-1",
    children: [
      make("div", {
        className: "row",
        children: [
          make("span", { className: "stamp", text: report.assessment ? "Assessment summary" : "Response" }),
          button("link push", ["All examples", icon("right", 15)], onHome),
        ],
      }),
      title,
      make("p", { className: "sub", text: question }),
      make("div", {
        className: "meta",
        text: [record?.model, record?.configuration_id, report.assessment && formatDate(report.assessment_date)]
          .filter(Boolean)
          .join(" · "),
      }),
    ],
  });
  if (record) box.dataset.record = record.configuration_id;
  if (report.assessment) box.dataset.assessed = "true";
  if (restarted)
    box.append(
      make("p", {
        className: "warning",
        text: "The server started a fresh session. Earlier conversation context was lost. Confirm the engine and directive before continuing.",
      }),
    );
  if (report.problems.length) {
    const notice = make("div", { className: "warning" });
    addList(notice, "This review is incomplete", report.problems);
    box.append(notice);
  }
  for (const note of report.notes) box.append(make("p", { className: "warning", text: note }));
  if (NOT_REVIEWED[report.status]) {
    const [name, hint] = NOT_REVIEWED[report.status];
    box.append(
      make("section", {
        className: "panel reply",
        children: [
          symbol(name),
          make("div", {
            children: [richText("p", report.message), make("p", { className: "muted", text: hint })],
          }),
        ],
      }),
    );
    return box;
  }
  for (const paragraph of report.message.split("\n\n")) box.append(richText("p", paragraph));
  const assessment = report.assessment;
  if (report.next_steps.length) {
    const next = make("section", { className: "review" });
    addList(next, "Next steps", report.next_steps.map((step) => step.text));
    // A step that Python adds has no finding behind it, so its FAA wording opens from the step.
    const items = next.querySelectorAll("li");
    report.next_steps.forEach((step, i) => {
      if (step.citations.length) items[i].append(evidenceButton(step.citations, report.sources));
    });
    box.append(next);
  }
  if (report.scope) box.append(make("p", { className: "muted", text: report.scope }));
  if (assessment) {
    for (const old of assessment.replacements) {
      const section = make("section", {
        className: "panel verification",
        children: [
          make("h3", { text: "AD " + old.old_ad_id + " was replaced" }),
          make("p", {
            text: "AD " + old.current_ad_id + " replaced it, effective " + plainDates(old.effective_date) + ".",
          }),
        ],
      });
      if (old.citations.length) section.append(evidenceButton(old.citations, report.sources));
      box.append(section);
    }
    if (assessment.findings.length)
      box.append(
        make("section", {
          className: "panel findings",
          children: assessment.findings.map((f) => showFinding(f, report, collection)),
        }),
      );
  }
  for (const check of report.public_checks) box.append(showPublicCheck(check));
  return box;
}
