from __future__ import annotations

import re
import string
import sys
from bisect import bisect_right
from pathlib import Path

ESCAPE: re.Pattern[str] = re.compile(rf"\\[{re.escape(string.punctuation)}]")
CODE: re.Pattern[str] = re.compile(
    rf"{ESCAPE.pattern}|(?P<code>(?P<ticks>`+)(?!`)(?:[^\n]|\n(?![ \t]*\n))*?(?<!`)(?P=ticks)(?!`))|`+"
)
URL_ATOM: str = r"[^()\s\\]|\\[^\n]"
URL_GROUP: str = rf"\((?:{URL_ATOM}|\((?:{URL_ATOM})*\))*\)"
LINK: str = rf"""\]\([ \t]*(?:<[^<>\n]*>|(?:{URL_ATOM}|{URL_GROUP})*)(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^)\n]*\)))?[ \t]*\)"""
HIDDEN: re.Pattern[str] = re.compile(rf"{CODE.pattern}|(?P<hidden><!--[\s\S]*?(?:-->|\Z)|{LINK})")
LATEX: re.Pattern[str] = re.compile(r"\\([\\()])")
DASH: re.Pattern[str] = re.compile(r"(?<= )-{2,3}(?= )")
DOLLARS: re.Pattern[str] = re.compile(r"\\[\\$]|\$+")
PROSE: re.Pattern[str] = re.compile(r"(?<![\\\w])[A-Za-z]{4,}(?:[ \t]+[A-Za-z]{1,3})*[ \t]+[A-Za-z]{4,}\b")
QUOTE: re.Pattern[str] = re.compile(r"(?: {0,3}>[ \t]?)+")
FENCE: re.Pattern[str] = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
ALERT: re.Pattern[str] = re.compile(r"[ \t]*\[!([^\]\s]+)\][ \t]*")
ALERT_NAMES: set[str] = {"NOTE", "TIP", "IMPORTANT", "WARNING", "CAUTION"}
DEFINITION: re.Pattern[str] = re.compile(r"\b(?:marks|marked|label)\b", re.IGNORECASE)
PIPE: re.Pattern[str] = re.compile(r"\\[\\|]|(\|)")
DELIMITER: re.Pattern[str] = re.compile(r":?-+:?")
BOLD: re.Pattern[str] = re.compile(r"(\*\*|__)((?!\s).*?\S)\1")
LIST: re.Pattern[str] = re.compile(r" {0,3}(?:[-+*]|\d{1,9}[.)])(?:[ \t]|$)")
TITLE: re.Pattern[str] = re.compile(
    r"[ \t]*(?:[-+*]|\d{1,9}[.)])[ \t]+\*\*([^.\s*]+(?:[ \t]+[^.\s*]+){0,3})\.\*\*"
)
INDENT: re.Pattern[str] = re.compile(r" {0,3}\t| {4}")
BLOCK: re.Pattern[str] = re.compile(
    r"(?: {4}|\t| {0,3}(?:>|#{1,6}(?:\s|$)|(?:[-+*]|\d{1,9}[.)])(?:\s|$)|(?:[-*_][ \t]*){3,}$))"
)
ODD: str = "Odd number of unescaped $ signs. Put literal $ in inline code."
ASCII_REPLACEMENTS: dict[str, str] = {
    "§": "section", "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"',
    "…": "...", "≤": "<=", "≥": ">=", "≠": "!=", "×": "x",
    "←": "<-", "→": "->", "↔": "<->", "⇔": "<->", "⇒": "=>", "⇐": "<=",
}
TYPOGRAPHY: re.Pattern[str] = re.compile(
    rf"[{''.join(ASCII_REPLACEMENTS)}\u2190-\u21FF]|(?P<emoji>[\U0001F300-\U0001FAFF\u2600-\u27BF])"
)


def cells(row: str) -> list[str]:
    row = row.strip()
    parts: list[str] = []
    start: int = 0
    # GFM splits even pipes inside backticks.
    for pipe in PIPE.finditer(row):
        if pipe[1]:
            if pipe.start():
                parts.append(row[start:pipe.start()])
            start = pipe.end()
    if start < len(row):
        parts.append(row[start:])
    return parts


def check_cells(parts: list[str], width: int, line: int, findings: list[tuple[int, str, str]]) -> None:
    if len(parts) != width:
        findings.append((line, "ERROR", rf"Table row has {len(parts)} cells; expected {width}. "
                         r"Remove the | from the cell (use \mid in math, or reword)."))
    for cell in parts:
        masked: str = CODE.sub(lambda m: "\0" if m["code"] else "\1", cell)
        if any("\0" in bold[2] for bold in BOLD.finditer(masked)):
            findings.append((line, "ERROR", "Inline code inside bold in a table cell. Remove the surrounding bold."))


def check_inline(
    text: str, table_delimiters: set[int], inference_lines: list[int], findings: list[tuple[int, str, str]],
) -> None:
    starts: list[int] = [0, *(m.end() for m in re.finditer("\n", text)), len(text)]
    masked: str = HIDDEN.sub(lambda m: re.sub(r"[^\n]", "\0", m[0]) if m["code"] or m["hidden"] else m[0], text)
    for line in inference_lines:
        if masked.find("[INFERENCE]", starts[line - 1], starts[line]) != -1:
            findings.append((line, "WARN", "Move [INFERENCE] into the section's [!WARNING] block."))
    for delimiter in LATEX.finditer(masked):
        if delimiter[1] != "\\":
            findings.append((bisect_right(starts, delimiter.start()), "ERROR", rf"Replace {delimiter[0]}: use $...$."))
    spans: list[tuple[int, int]] = []
    opened: re.Match[str] | None = None
    last: int = 0
    odd: bool = False
    for mark in DOLLARS.finditer(masked):
        sign: str = mark[0]
        if sign[0] != "$":
            continue
        line: int = bisect_right(starts, mark.start())
        if line != last:
            if odd:
                findings.append((last, "ERROR", ODD))
            last, odd = line, False
            if opened is not None and opened[0] == "$":
                opened = None
        odd ^= len(sign) % 2 == 1
        if len(sign) > 2:
            continue
        if opened is not None and opened[0] == sign:
            escape: re.Match[str] | None = ESCAPE.search(masked, opened.end(), mark.start())
            if escape:
                hint: str = (r"Use \newline or \cr for a line break." if escape[0] == r"\\"
                             else r"Use \lbrace/\rbrace or inline code.")
                findings.append((bisect_right(starts, escape.start()), "ERROR",
                                 f"Backslash before punctuation in math ({escape[0]}). {hint}"))
            suspicious: bool = sign == "$" and (
                masked[opened.end()].isspace() or masked[mark.start() - 1].isspace()
                or masked[mark.end():mark.end() + 1].isdigit()
            )
            if suspicious or PROSE.search(masked, opened.end(), mark.start()):
                findings.append((bisect_right(starts, opened.start()), "WARN", "Math span looks like prose. Put literal $ in inline code."))
            spans.append((opened.start(), mark.end()))
            opened = None
        elif opened is None or sign == "$$":
            opened = mark
    if odd:
        findings.append((last, "ERROR", ODD))
    spans.append((len(masked), len(masked)))
    start: int = 0
    for opening, closing in spans:
        for dash in DASH.finditer(masked, start, opening):
            line = bisect_right(starts, dash.start())
            if line not in table_delimiters:
                findings.append((line, "WARN", "Replace the ASCII dash with a comma or reword."))
        start = closing


def check(note: str) -> list[tuple[int, str, str]]:
    findings: list[tuple[int, str, str]] = []
    math_lines: list[str] = []
    table_delimiters: set[int] = set()
    inference_lines: list[int] = []
    quote_alerts: list[tuple[int, str]] = []
    fence: str = ""
    quote_depth: int = 0
    width: int = 0
    previous: str = ""
    alert_at: int = -1
    after_blank: bool = True
    in_list: bool = False
    indented: bool = False
    for line, row in enumerate(note.splitlines(), 1):
        quote: re.Match[str] | None = QUOTE.match(row)
        content: str = row[quote.end():] if quote else row
        depth: int = quote[0].count(">") if quote else 0
        while quote_alerts and quote_alerts[-1][0] > depth:
            quote_alerts.pop()
        marker: re.Match[str] | None = FENCE.fullmatch(content)
        if depth < quote_depth:
            fence = ""
        if fence or (marker and (marker[1][0] == "~" or "`" not in marker[2])):
            if not fence and marker:
                fence, quote_depth = marker[1], depth
            elif marker and depth == quote_depth and marker[1].startswith(fence) and not marker[2].strip():
                fence, quote_depth = "", 0
            width, previous = 0, ""
            after_blank, indented = True, False
            math_lines.append("")
            continue
        for glyph in TYPOGRAPHY.finditer(row):
            replacement: str | None = ASCII_REPLACEMENTS.get(glyph[0])
            message: str
            if replacement is not None:
                message = f"Use `{replacement}` instead of `{glyph[0]}`."
            elif glyph["emoji"]:
                message = f"Remove emoji `{glyph[0]}`."
            else:
                message = f"Use ASCII instead of `{glyph[0]}`."
            findings.append((line, "ERROR", message))
        blank: bool = not row.strip()
        if LIST.match(row):
            in_list = True
        elif not blank and not row.startswith((" ", "\t")):
            in_list = False
        indented = INDENT.match(row) is not None and (indented or (after_blank and not in_list))
        after_blank = blank
        math_lines.append("" if indented else row)
        if indented:
            width, previous = 0, ""
            continue
        title: re.Match[str] | None = TITLE.match(content)
        if title:
            findings.append((line, "WARN", f"Use **{title[1]}:** for the bullet title."))
        alert: re.Match[str] | None = ALERT.fullmatch(content) if quote else None
        if alert:
            if alert[1] not in ALERT_NAMES:
                findings.append((line, "ERROR", f"Unknown alert type {alert[1]}. Use NOTE, TIP, IMPORTANT, WARNING, or CAUTION."))
            if alert_at == line - 1:
                findings.append((line, "ERROR", "Consecutive alert headers. Keep one header per alert."))
            alert_at = line
            if quote_alerts and quote_alerts[-1][0] == depth:
                quote_alerts.pop()
            quote_alerts.append((depth, alert[1]))
        if "[INFERENCE]" in row:
            kind: str = quote_alerts[-1][1] if quote_alerts else ""
            defines_label: bool = (
                kind == "NOTE" and not content.lstrip().startswith("[INFERENCE]") and DEFINITION.search(content) is not None
            )
            if not quote or (kind not in ("", "WARNING") and not defines_label):
                inference_lines.append(line)
        boundary: bool = blank or BLOCK.match(row) is not None
        width = 0 if boundary else width
        if width:
            check_cells(cells(row), width, line, findings)
        elif previous and ("|" in row or "|" in previous):
            delim: list[str] = cells(row)
            header: list[str] = cells(previous)
            if delim and len(header) == len(delim) and all(DELIMITER.fullmatch(part.strip()) for part in delim):
                width = len(header)
                table_delimiters.add(line)
                check_cells(header, width, line - 1, findings)
        previous = "" if boundary else row
    check_inline("\n".join(math_lines), table_delimiters, inference_lines, findings)
    return sorted(findings, key=lambda finding: finding[0])


def self_test() -> None:
    good: str = (
        r"Cost: \$8 or `$12`; $\alpha + \beta$." " 汉字 Beyoncé $α + β$.\n"
        "Inline ``code ` with $\nacross lines`` is fine.\n"
        "````markdown\n```\n$\\#$ and $ —\n> [!TIPS]\n````\n"
        "| Name | Value |\n| --- | --- |\n| **Label** | $x \\mid y$ |\n\n"
        "> [INFERENCE] An ordinary quote is allowed.\n\n    Price: $10\n\tAnother $20\n\n- **Title:** Good.\n"
        "> [!NOTE]\n> The label [INFERENCE] marks a conclusion.\n\n"
        "> [!WARNING]\n> [INFERENCE] This is my conclusion.\n\n"
        "Use `[INFERENCE]` as a label. `$` is literal.\n"
        r"$2^n$, $1 + x$, $0 \le i < n$, $10$, and $100 \le 25$." "\n"
        "See [page](https://example.org/a($10)) and ![image](<./price$20.png> \"Image\").\n"
        "Comment <!-- $10\nanother $20 --> then `\\(x\\) -- $10`.\n"
        "\n- **Fig. 3 shows the lattice.**\n- **e.g.**\n- **A title with five words.**\n"
    )
    bad: str = (
        "$eq^\\#$ and $$\\{a\\}$$\nCosts $10 today and tomorrow $20.\nUnpaired $ here.\n"
        "Name | Value\n--- | ---\n| Set | `x|y` |\n| **Label `x`** | value |\n"
        "> [!WARNING]\n> [!TIPS]\n$$\n\\exists\\, x\n$$\n> ~~~\n> $\n\nOutside $.\n"
        "Costs $10 and $20.\nCaptured $x $ text.\n[INFERENCE] My conclusion.\n"
        "- **Title.** Text.\nTry \\(x\\) here.\nUse -- or --- in prose.\nAvoid 😀 and ☀.\n"
        "1. **Four words make titles.** Text.\n> [!NOTE]\n> [INFERENCE] My conclusion has a label.\n\n"
        "> [!TIP]\n> [INFERENCE] Another conclusion.\n\nCaptured $ x$ text.\n"
        r"$$x\\y$$" "\n"
    )
    expected: list[tuple[int, str, str]] = [
        (1, "ERROR", "Backslash"), (1, "ERROR", "Backslash"), (2, "WARN", "prose"),
        (3, "ERROR", "Odd"), (6, "ERROR", r"Remove the | from the cell (use \mid in math, or reword)."),
        (7, "ERROR", "inside bold"),
        (9, "ERROR", "Unknown alert"), (9, "ERROR", "Consecutive alert"),
        (11, "ERROR", "Backslash"), (16, "ERROR", "Odd"),
        (17, "WARN", "prose"), (18, "WARN", "prose"), (19, "WARN", "[!WARNING]"),
        (20, "WARN", "**Title:**"), (21, "ERROR", "$...$"), (21, "ERROR", "$...$"),
        (22, "WARN", "dash"), (22, "WARN", "dash"), (23, "ERROR", "😀"), (23, "ERROR", "☀"),
        (24, "WARN", "**Four words make titles:**"), (26, "WARN", "[!WARNING]"), (29, "WARN", "[!WARNING]"),
        (31, "WARN", "prose"), (32, "ERROR", r"\newline or \cr for a line break"),
    ]
    actual: list[tuple[int, str, str]] = check(bad)
    assert len(actual) == len(expected), actual
    for (line, level, message), (want_line, want_level, snippet) in zip(actual, expected):
        assert (line, level) == (want_line, want_level) and snippet in message, actual
    assert not check(good), check(good)
    glyphs: str = "§–—‘’“”…←→↔⇔⇒⇐↑⇿≤≥≠×"
    replacements: tuple[str | None, ...] = ("section", "-", "-", "'", "'", '"', '"', "...",
                                            "<-", "->", "<->", "<->", "=>", "<=", None, None, "<=", ">=", "!=", "x")
    actual = check(f"{glyphs[0]}`{glyphs[1:]}`")
    assert len(actual) == len(glyphs), actual
    for char, replacement, (line, level, message) in zip(glyphs, replacements, actual):
        hint: str = "Use ASCII" if replacement is None else f"`{replacement}`"
        assert (line, level) == (1, "ERROR") and char in message and hint in message, actual


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} NOTE.md | --self-test", file=sys.stderr)
        return 2
    name: str = sys.argv[1]
    if name == "--self-test":
        self_test()
        print("Self-test passed.")
        return 0
    try:
        findings: list[tuple[int, str, str]] = check(Path(name).read_text("utf-8"))
    except (OSError, UnicodeError) as error:
        print(f"{name}: {error}", file=sys.stderr)
        return 2
    for line, level, message in findings:
        print(f"{name}:{line}: {level}: {message}")
    errors: int = sum(level == "ERROR" for _, level, _ in findings)
    print(f"Summary: {errors} error(s), {len(findings) - errors} warning(s).")
    return int(errors > 0)


if __name__ == "__main__":
    raise SystemExit(main())
