// Shared DOM helpers. Render question and model text as text nodes.
export const byId = (id) => document.getElementById(id);
/** Create an element with text and children. */
export function make(tag, { text, className, children = [], ...attributes } = {}) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

const paths = {
  search: "M20.5 20.5 16 16 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0",
  scan: "M3 8V5q0-2 2-2h3m8 0h3q2 0 2 2v3m0 8v3q0 2-2 2h-3M8 21H5q-2 0-2-2v-3M3 12h18M7 9h10M7 15h10",
  plus: "M5 12h14M12 5v14",
  x: "M5 5l14 14M19 5 5 19",
  up: "M12 20V4m-7 7 7-7 7 7",
  out: "M5 19 19 5M6.5 5H19v12.5",
  down: "M6 9l6 6 6-6",
  right: "M9 6l6 6-6 6",
  left: "M15 6l-6 6 6 6",
  check: "m4 13 5 5L20 6",
  book: "M12 21c-3-2.5-6-3-10-2V4c4-1 7-.5 10 2 3-2.5 6-3 10-2v15c-4-1-7-.5-10 2V6",
  date: "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M7 3v4m10-4v4M3 10h18",
  shield: "M12 2q5 3 9 3v6q0 7-9 11-9-4-9-11V5q4 0 9-3Zm-4 9 3 3 5-5",
  time: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2",
  missing:
    "M13 22H6q-2 0-2-2V4q0-2 2-2h8l5 5v4m-6-9v6h6M8 12h4m-4 4h2m10 1a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0m-1 2.5 3 3",
  history: "M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v5l4 2",
  engine:
    "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0M12 10Q8 6 12 2M14 12q4-4 8 0M12 14q4 4 0 8M10 12q-4 4-8 0M13.5 10.5q0-5 5.5-5.5M13.5 13.5q5 0 5.5 5.5M10.5 13.5q0 5-5.5 5.5M10.5 10.5Q5 11 5 5",
};
export function icon(name, size = 18) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const attrs = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": 1.8,
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "aria-hidden": true,
  };
  for (const [key, value] of Object.entries(attrs)) svg.setAttribute(key, value);
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", paths[name]);
  svg.append(path);
  return svg;
}

export function symbol(name, color = 0) {
  return make("span", { className: "symbol c" + color, children: [icon(name, 22)] });
}

export function button(className, children, onClick) {
  const node = make("button", { type: "button", className, children });
  node.addEventListener("click", onClick);
  return node;
}

export function link(text, url) {
  if (!url?.startsWith("https://")) return document.createTextNode(text);
  return make("a", {
    href: url,
    rel: "noopener noreferrer",
    target: "_blank",
    children: [text, icon("out", 15)],
  });
}

export function formatDate(value) {
  return new Date(value + "T00:00:00").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export const drawer = byId("dialog");
export function openPanel(title, ...children) {
  byId("dtitle").textContent = title;
  byId("body").replaceChildren(...children);
  if (!drawer.open) drawer.showModal();
  drawer.scrollTop = 0;
  byId("close").focus();
}

byId("close").onclick = () => drawer.close();
drawer.onclick = (event) => {
  if (event.clientX < drawer.getBoundingClientRect().left) drawer.close();
};
document.querySelectorAll("[data-i]").forEach((n) => n.replaceWith(icon(n.dataset.i, n.dataset.s)));
