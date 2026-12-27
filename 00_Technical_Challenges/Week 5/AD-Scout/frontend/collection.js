import { formatDate } from "./dates.js";
import { button, icon, link, make, openPanel, symbol } from "./ui.js";

const PART_NAMES = {
  HPC_IBR7: "High-pressure compressor 7th-stage rotor",
  HPC_IBR8: "High-pressure compressor 8th-stage rotor",
  HPC_REAR_HUB: "High-pressure compressor rear hub",
  HPT_HUB1: "High-pressure turbine 1st-stage hub",
  HPT_HUB2: "High-pressure turbine 2nd-stage hub",
};

export function recordName(record) {
  const version = record.configuration_id.split("-").at(-1);
  return record.engine_id + (record.engine_id === record.configuration_id ? "" : " · " + version);
}

export function showEngines(collection, selected, onPick, selecting = false) {
  const records = collection.engine_records;
  const count = new Set(records.map((record) => record.engine_id)).size;
  const options = records.map((record) => {
    const active = record === selected;
    const info = make("span", {
      text: recordName(record),
      children: [make("small", { text: record.model + " · " + record.recorded_at.slice(11, 16) + " ET" })],
    });
    return button(
      active ? "option active" : "option",
      [
        symbol("engine"),
        info,
        make("span", { className: "push", children: [icon(selecting && active ? "check" : "right")] }),
      ],
      () => (selecting ? onPick(record) : showRecord(collection, record, selected, onPick)),
    );
  });
  if (selecting && selected)
    options.push(
      button("send", ["View selected record"], () => showRecord(collection, selected, selected, onPick)),
    );
  if (selecting && selected) options.unshift(button("link", [icon("x", 15), "Clear engine"], () => onPick(null)));
  openPanel(
    selecting ? "Select an engine" : "Engine records",
    make("p", {
      text:
        count +
        " synthetic engines · " +
        records.length +
        " records as of " +
        formatDate(collection.assessment_date) +
        ". Choose a record time to compare part changes.",
    }),
    ...options,
  );
}

export function showRecord(collection, record, selected, onPick) {
  const parts = record.components.map((part) =>
    make("div", {
      className: "part",
      children: [
        make("b", { text: PART_NAMES[part.position] ?? part.position }),
        make("div", {
          className: "row muted",
          children: [
            make("span", { text: "Part " + part.part_number }),
            make("span", { text: "Serial " + (part.serial_number ?? "not recorded") }),
          ],
        }),
        make("div", {
          className: "muted",
          text:
            "Powder date · " +
            (part.powder_production_date ? formatDate(part.powder_production_date) : "Not recorded"),
        }),
      ],
    }),
  );
  const info = make("div", {
    className: "record",
    children: [
      make("b", { text: record.configuration_id }),
      make("p", { text: [record.model, record.engine_serial_number].filter(Boolean).join(" · ") }),
      make("span", {
        className: "muted",
        text:
          "Synthetic · " +
          formatDate(record.recorded_at.slice(0, 10)) +
          " at " +
          record.recorded_at.slice(11, 16) +
          " ET",
      }),
    ],
  });
  openPanel(
    "Engine record",
    button("link", [icon("left", 15), "All engines"], () => showEngines(collection, selected, onPick)),
    info,
    ...parts,
    button("send", ["Use " + recordName(record), icon("check")], () => onPick(record)),
  );
}

export function showDirectives(collection) {
  const sections = collection.directives.map((d) => {
    const [title, description] = d.topic.split(": ");
    const section = make("section", {
      className: "part",
      children: [
        make("div", { className: "tag", text: "AD " + d.ad_id }),
        make("h3", { text: title }),
        make("p", { className: "muted", text: "Effective " + formatDate(d.effective_date) }),
      ],
    });
    if (d.applicability?.wording)
      section.append(
        button("link", ["View wording"], () =>
          openPanel(
            "AD " + d.ad_id,
            button("link", [icon("left", 15), "All directives"], () => showDirectives(collection)),
            make("h3", { text: title }),
            make("p", { text: description ?? d.topic }),
            link("Open published rule", d.source_url),
            make("section", {
              className: "quote",
              children: [
                make("h3", { text: "(c) Applicability" }),
                make("p", { text: d.applicability.wording }),
              ],
            }),
          ),
        ),
      );
    section.append(link("Open published rule", d.source_url));
    return section;
  });
  if (collection.history?.length) {
    sections.push(make("h3", { className: "history-title", text: "Historical references" }));
    for (const old of collection.history) {
      sections.push(
        make("section", {
          className: "part",
          children: [
            make("div", { className: "tag", text: "AD " + old.ad_id }),
            make("h3", { text: "Replaced by AD " + old.superseded_by }),
            make("p", { className: "muted", text: "Replaced " + formatDate(old.superseded_on) }),
            link("Open published rule", old.source_url),
          ],
        }),
      );
    }
  }
  openPanel(
    "Directives",
    make("p", {
      text:
        "As of " +
        formatDate(collection.assessment_date) +
        " · " +
        collection.directives.length +
        " directives. Other FAA directives may apply.",
    }),
    ...sections,
  );
}
