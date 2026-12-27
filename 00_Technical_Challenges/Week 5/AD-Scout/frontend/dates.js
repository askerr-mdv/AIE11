// Dates people can read. AD numbers such as 2024-05-11 look like dates, so they must never be changed.
const MONTHS =
  "January February March April May June July August September October November December".split(" ");
const directives = new Set();

/** Tell this file which AD numbers exist, so plainDates can leave them alone. */
export function rememberDirectives(ids) {
  for (const id of ids) directives.add(id);
}

/** "2024-04-11" becomes "April 11, 2024". */
export function formatDate(value) {
  const [year, month, day] = value.split("-").map(Number);
  return `${MONTHS[month - 1]} ${day}, ${year}`;
}

/** A moment in the reader's own time zone, such as "December 24, 2026 at 12:43 AM". */
export function formatTime(value) {
  const at = new Date(value);
  const time = at.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
  return `${MONTHS[at.getMonth()]} ${at.getDate()}, ${at.getFullYear()} at ${time}`;
}

/** Spell out the dates inside a sentence. Anything that could be an AD number stays as written. */
export function plainDates(text) {
  const pattern =
    /(?<![\w/.-])(\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01]))(?:T(\d\d:\d\d)(?::\d\d)?(Z|\+00:00|-05:00))?(?![\w/-])/g;
  return text.replace(pattern, (found, date, time, zone, at) => {
    const namedAsDirective = /\b(?:ADs?|airworthiness directives?)(?: number)?\s*$/i.test(text.slice(0, at));
    if (!time && (directives.has(date) || namedAsDirective)) return found;
    return formatDate(date) + (time ? ` at ${time} ${zone === "-05:00" ? "ET" : "UTC"}` : "");
  });
}
