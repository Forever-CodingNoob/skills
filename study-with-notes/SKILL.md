---
name: study-with-notes
description: Use when the user studies a paper or a codebase by asking questions and wants a note kept. Triggers include "keep a note", "maintain a note while I ask". Not for one-off questions without a note request.
---

# Study notes the user's way

The user studies a **paper or a codebase** by asking questions. The agent answers in chat AND keeps a study note (default `note.md` in the project directory) in sync, in the same turn. The agent edits the note directly, not through subagents. Follow every rule below. Each one comes from a correction the user made.

## New note

When no note file exists, create `note.md` (or the name the user gave) with this layout:

1. A title line naming the source: paper citation + URL, or repository path.
2. A `[!NOTE]` alert: "Statements marked [INFERENCE] are the agent's own conclusions, not stated in the source."
3. A bold **Contents** list linking to the numbered sections.
4. Numbered `## N. Topic` sections, one per topic. Each section reads as one self-contained text.
5. A final section `## N. Not checked` containing one `[!CAUTION]` block.

## Per-question checklist

For each question, follow these steps in order:

1. **Opt-out check:** if the user marks the question as not to be recorded ("need not be recorded"), answer in chat only and do not touch the note.
2. **Read the source:** for paper formulas, algorithms, or figures, render the page image (`pdftoppm -r 110 -png -f N -l N`). Text extraction loses math symbols, so always render. For code, cite as `path:line`.
3. **Read the note:** open the file immediately before each edit. The user watches it live and may change it between turns. Keep the user's changes.
4. **Find the topic section:** add a new numbered section only for a genuinely new topic, place it before "Not checked" (which stays last), renumber, and update the Contents list.
5. **Rewrite that section:** fold the new content into its text, table, or list so the section reads as one text (see the worked example below). Do not append a block at the end.
6. **[INFERENCE] in a WARNING block:** collect every claim the source does not state into one `[!WARNING]` block in that section, placed next to the text that depends on it. Label each claim `[INFERENCE]`. Do not use the label for facts the source does state.
7. **Re-read the section:** check that the order of parts, terms, symbols, cross-references ("the table above"), and section numbers agree. If a new statement contradicts an older one, rewrite the older one.
8. **Run the check:** `python3 <skill-dir>/scripts/check_note.py note.md` where `<skill-dir>` is the directory that contains this SKILL.md (needs Python 3.8+). Fix every finding before replying. If a WARN is a false positive, leave it and state the reason in one line in your reply.
9. **Reply:** answer in chat (see the chat answer recipe), then state in one line which note section changed.

## Rewriting a section: worked example

A section has a table of operators. The user asks what `join` does.

**BEFORE (the existing section):**

```markdown
## 3. Operators

**Meet** ($\sqcap$) returns the greatest lower bound.

| Op | Symbol | Returns |
|---|---|---|
| Meet | $\sqcap$ | greatest lower bound |
```

**AFTER (correct):** the new row sits inside the table, and the paragraph covers both operators.

```markdown
## 3. Operators

**Meet** ($\sqcap$) returns the greatest lower bound. **Join** ($\sqcup$) returns the least upper bound.

| Op | Symbol | Returns |
|---|---|---|
| Meet | $\sqcap$ | greatest lower bound |
| Join | $\sqcup$ | least upper bound |
```

**WRONG:** a bullet appended at the end turns the section into patches ("what I see are patches").

```markdown
## 3. Operators

**Meet** ($\sqcap$) returns the greatest lower bound.

| Op | Symbol | Returns |
|---|---|---|
| Meet | $\sqcap$ | greatest lower bound |

- **Join** ($\sqcup$): returns the least upper bound.
```

## Full rewrite safety

Before rewriting a section or the whole file, read all text the rewrite replaces, in the same turn, with no gaps. Build the new text from that read, not from memory. Afterwards check that each fact, source, citation, and `[INFERENCE]` label is still present. Do not claim "no fact was removed" before completing that check.

## Chat answer recipe

Answer only the question asked ("your answer is too lengthy"). Use short sentences and common words. Do not start with a new term or a new distinction.

1. Direct answer first.
2. One small example with numbers.
3. At most one table or one short list.
4. Source (paper section, page, figure, or `path:line`).
5. One line naming the changed note section.

A note entry has the same length limit as the chat answer. Extra topics get one line. Full text only on request.

## Typography

- **Math:** `$...$` (never `\(...\)`).
- **ASCII only:** write `->`, `>=`, `-`. Do not use section signs, en dashes, em dashes, curly quotes, or emojis.
- **Simple English:** ASD-STE100-like. Short sentences, common words, one idea per sentence.
- **Sentences:** do not join two sentences with a semicolon.
- **Bold `Title:` bullets:** colon after the title, not a period.
- **No hard-wrapped lines:** one paragraph per line.
- **Backslashes in math:** never put a backslash before punctuation in math mode (`\#`, `\,`, `\;`, `\{`, `\|`, `\_`). The viewer's Markdown parser strips it. Use `\lbrace`, `\rbrace`, or rewrite.
- **Inline code for code-like terms:** write `eq#` as inline code, not math. A literal dollar sign goes in inline code (`D$`). Two literal `$` on one line open a math span.
- **Tables:** a `|` inside a table cell breaks the table, and inline code inside bold text in a table cell does not render.
- **Emphasis:** bold the important words in a sentence. A sentence with no important word gets no bold.
- **Lists of exclusions:** combine into one sentence ("It does not require X, Y, or Z") instead of listing each as a separate "no X" item.
- **Terms:** define every term at first use.

## Alert blocks

Valid names: `[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`. (`[!TIPS]` does not exist.)

| Alert | Use for |
|---|---|
| `[!IMPORTANT]` | Main result of a section |
| `[!NOTE]` | Definition or background fact |
| `[!TIP]` | Advice on how to read the paper or code |
| `[!WARNING]` | All `[INFERENCE]` statements in that section, one block per section |
| `[!CAUTION]` | The "Not checked" list in the last section |

An alert block is not a patch. Add one only when it has a clear function in the section.

## Sources and verification

- **Source every fact:** paper section, page, figure, or `path:line`.
- **[INFERENCE]:** label every claim the source does not state. Place it in the section's `[!WARNING]` block.
- **Verify section numbers:** check them in the source before citing (some papers number from 0).
- **External claims:** check claims from other tools or papers against the primary source on the web, not memory.
- **Typos in the source:** never call something a typo before checking the rendered page image.
- **Corrections:** when an answer is corrected, replace the text in the note with the corrected version. Do not add a log of the checks ("give me updated answer, not reference check log").

## Red flags

Stop if you catch yourself thinking:

| Thought | What to do instead |
|---|---|
| "I'll just add a bullet at the end" | Rewrite the section so the new fact sits inside its text or table |
| "The [INFERENCE] label inline is enough" | Move it into the section's `[!WARNING]` block |
| "The check is overkill for a small edit" | Run `python3 <skill-dir>/scripts/check_note.py note.md` and fix every finding |
| "I'll use `\(` instead of `$`" | The viewer renders `$...$` only |
| "This dash/quote looks fine" | ASCII only: `-`, straight quotes |
