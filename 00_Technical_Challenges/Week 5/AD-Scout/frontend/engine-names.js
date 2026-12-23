// Turn the ways people write an engine ("engine 10", "eng #10", "engine ten") into its record name, "ENG-010".
const WORDS =
  "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(
    " ",
  );
const UNITS =
  "%|percent|cycles?|flights?|fcs?|csn|hours?|hrs?|fh|minutes?|days?|weeks?|months?|years?|times?|parts?|visits?|shop|inspections?|(?:am|pm)\\b";
const ENGINE = new RegExp(
  "\\b(?:engine|engin|eng)" +
    "(?:[\\s_-]*(?:number|num|no\\.?|id|#))?" +
    "[\\s_:#-]*" +
    "(\\d{1,3}|" + WORDS.join("|") + ")\\b" +
    // Leave measurements, dates and longer numbers alone: "engine 5,000 cycles", "engine 10 days", "engine one-time".
    "(?![.,:/]\\d|-(?!v\\d)|\\s*(?:" + UNITS + ")\\b|\\s*%)",
  "gi",
);

export function standardEngineNames(question) {
  return question.replace(ENGINE, (_, value) => {
    const word = WORDS.indexOf(value.toLowerCase());
    return "ENG-" + String(word < 0 ? Number(value) : word).padStart(3, "0");
  });
}
