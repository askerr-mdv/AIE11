"""Split a published Airworthiness Directive into passages an engineer can cite.

The published text is plain text with fixed-width tables. This module:
  1. keeps only the rule text (no preamble or public comments),
  2. reads it into numbered paragraphs such as "(c)(1)(iii)",
  3. joins related paragraphs using PASSAGE_PLAN,
  4. turns each table row into its own passage.
"""

from __future__ import annotations

import html
import re

# Which paragraphs belong together, decided by reading each directive.
# A new directive needs its own entry here before it can be indexed.
PASSAGE_PLAN: dict[str, list[list[str]]] = {
    "2023-20-11": [
        ["(a)", "(b)", "(f)"],
        ["(c)"],
        ["(d)", "(e)"],
        ["(g)", "(h)"],
        ["(i)"],
        ["(j)"],
        ["(k)", "(l)"],
    ],
    "2024-05-11": [
        ["(a)", "(b)", "(f)"],
        ["(c)"],
        ["(d)", "(e)"],
        ["(g)"],
        ["(h)(1)"],
        ["(h)(2)"],
        ["(h)(3)"],
        ["(h)(4)"],
        ["(h)(5)"],
        ["(h)(6)", "(h)(7)", "(h)(8)"],
        ["(h)(9)", "(h)(10)"],
        ["(i)(1)", "(i)(2)"],
        ["(i)(3)", "(i)(4)"],
        ["(i)(5)"],
        ["(j)"],
        ["(k)"],
        ["(l)", "(m)"],
    ],
    "2025-26-04": [
        ["(a)", "(b)", "(f)"],
        ["(c)"],
        ["(d)", "(e)"],
        ["(g)", "(h)", "(i)"],
        ["(j)"],
        ["(k)"],
        ["(l)", "(m)"],
    ],
}

SECTION = re.compile(r"^\(([a-z])\) (\S.*)$")            # "(c) Applicability" at the margin
NUMBERED = re.compile(r"^    \((\d+)\) (.*)$")           # "    (1) This AD applies..."
ROMAN = re.compile(r"^    \(([ivx]+)\) (.*)$")           # "    (iii) HPC rear hub..."
TABLE_TITLE = re.compile(r"^\s+Table (\d+) to Paragraph (\([a-z]\)\(\d+\))")
RULE_LINE = re.compile(r"^-{20,}$")
PART_NUMBER = re.compile(r"\b30G\d{4}\b")


def join_lines(lines: list[str]) -> str:
    """Rejoin wrapped lines. A line ending in a hyphen continues the same word."""
    text = ""
    for line in (part.strip() for part in lines):
        if line:
            text += line if not text or text.endswith("-") else f" {line}"
    return text


def rule_text(page: str) -> list[str]:
    """Return the rule's lines, without the preamble, signature or page markers."""
    text = html.unescape(re.sub(r"<[^>]+>", "", page)).replace("\r\n", "\n")
    start = text.rindex("\n(a) Effective Date") + 1
    end = text.index("\n    Issued ", start)
    # A page marker can fall inside a sentence or table, so remove its blank lines too.
    text = re.sub(r"\n\s*\[\[Page \d+\]\]\s*\n(?=\S| {4})", "\n", text[start:end])
    if "[[Page" in text:
        raise ValueError("A page marker was not removed")
    return text.split("\n")


def read_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    """Read a fixed-width table. A row can wrap across several printed lines."""
    first, second, last = [i for i, line in enumerate(lines) if RULE_LINE.match(line)]
    body = [line for line in lines[second + 1 : last] if line.strip()]

    # Each row starts at the margin. Its first line shows where the columns begin.
    starts = [0] + [m.end() for m in re.finditer(r"\S {2,}(?=\S)", body[0])]
    edges = list(zip(starts, starts[1:] + [None]))

    def cells(block: list[str]) -> list[str]:
        columns = [join_lines([line[a:b].strip() for line in block]) for a, b in edges]
        return [re.sub(r"\.{2,}$", "", column) for column in columns]

    blocks: list[list[str]] = []
    for line in body:
        if not line.startswith(" "):
            blocks.append([])
        blocks[-1].append(line)
    return cells(lines[first + 1 : second]), [cells(block) for block in blocks]


def parse_rule(lines: list[str]) -> tuple[dict[str, str], dict[str, str], dict[str, dict]]:
    """Return section headings, paragraph text by ID, and tables by the paragraph they follow."""
    headings: dict[str, str] = {}
    paragraphs: dict[str, list[str]] = {}
    tables: dict[str, dict] = {}
    section = number = current = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if title := TABLE_TITLE.match(line):
            end = i + [j for j, row in enumerate(lines[i:]) if RULE_LINE.match(row)][2]
            header, rows = read_table(lines[i : end + 1])
            tables[title[2]] = {"number": title[1], "title": line.strip(), "header": header, "rows": rows}
            i = end + 1
            continue
        if match := SECTION.match(line):
            section = current = f"({match[1]})"
            number = ""
            headings[section], paragraphs[section] = match[2].strip(), []
        elif match := NUMBERED.match(line):
            number = current = f"{section}({match[1]})"
            paragraphs[current] = [match[2]]
        elif match := ROMAN.match(line):
            current = f"{number or section}({match[1]})"
            paragraphs[current] = [match[2]]
        else:
            paragraphs[current].append(line)
        i += 1
    return headings, {key: join_lines(value) for key, value in paragraphs.items()}, tables


def row_evidence_ids(table: dict, row: list[str]) -> list[str]:
    """Name a row by table, part number and engine group, such as "T3:30G4407:G2"."""
    group = "G" + row[0].replace(" and ", "+")
    parts = PART_NUMBER.findall(" ".join(row)) or ["all"]
    inspected = [cell for cell in row if cell in ("Yes", "No")]
    return [":".join([f"T{table['number']}", part, group, *inspected]) for part in parts]


def build_passages(directive: dict, page: str) -> list[dict]:
    """Turn one published directive into passages with citation details."""
    ad_id = directive["ad_id"]
    headings, paragraphs, tables = parse_rule(rule_text(page))
    passages: list[dict] = []
    used: list[str] = []

    def add(name: str, heading: str, evidence_ids: list[str], body: str) -> None:
        passages.append(
            {
                "passage_id": f"{ad_id}:{name}",
                "ad_id": ad_id,
                "heading": heading,
                "evidence_ids": evidence_ids,
                "effective_date": directive["effective_date"],
                "status": directive["status"],
                "source_url": directive["source_url"],
                "text": f"AD {ad_id} | {heading}\n{body}",
            }
        )

    for group in PASSAGE_PLAN[ad_id]:
        ids = [key for key in paragraphs if any(key == g or key.startswith(f"{g}(") for g in group)]
        used += ids
        sections = list(dict.fromkeys(key[:3] for key in ids))
        heading = "; ".join(f"{s} {headings[s]}" for s in sections)
        body = "\n".join(f"{key} {paragraphs[key]}" for key in ids if paragraphs[key])

        table = tables.pop(group[0], None)
        if table is None:
            add("+".join(group), heading, ids, body)
            continue
        # Repeat the governing action with every row so a deadline never stands alone.
        for row in table["rows"]:
            row_ids = row_evidence_ids(table, row)
            details = "; ".join(f"{name}: {cell}" for name, cell in zip(table["header"], row, strict=True))
            add(row_ids[0], heading, ids + row_ids, f"{body}\n{table['title']}\n{details}")

    # Every paragraph must land in exactly one group, or text could silently go missing.
    skipped = [key for key in paragraphs if key not in used and paragraphs[key]]
    if skipped or tables or len(used) != len(set(used)):
        raise ValueError(f"{ad_id}: check PASSAGE_PLAN. Skipped {skipped}, unused tables {list(tables)}")
    return passages
