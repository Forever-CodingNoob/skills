---
name: beamer-slides
description: Use when the user asks for LaTeX Beamer slides, a talk or presentation deck, slide animation with \pause or overlays, or a build setup for slides. Covers the user's format, slide style, and the tectonic plus Makefile build.
---

# Beamer slides the user's way

The user builds Beamer decks with **XeLaTeX through `tectonic`, driven by a `Makefile`**. They make the deck **one slide at a time**: they say what each slide must contain, the agent writes it, compiles it, and replies briefly. Follow every rule below; each one comes from a correction the user made.

## Build (devops)

- **Engine:** XeLaTeX. The user likes both `tectonic` and `xelatex`, always behind the `Makefile`. `tectonic` is the default, because it downloads packages itself and runs BibTeX and the reruns. Use `ENGINE=xelatex` where `tectonic` is missing.
- **Layout:** one root directory holds the shared `preamble.tex`, the theme `.sty` files, the logo, a generated `main.tex`, and the `Makefile`. Each deck is a subdirectory `<deck>/` with `main.tex`, `reference.bib`, and `img/`. Paths in a deck are relative to the root, for example `<deck>/img/x.png`. The user's own root is `~/meeting/`.
- **New root:** copy `template/` from this skill: `cp -r <skill-dir>/template <root>`. It has the NSLab theme, `preamble.tex`, the `Makefile`, and an `example/` deck that builds.
- **Makefile commands:**
  - `make new NAME=<deck>`: start a deck as a copy of `example/`.
  - `make <deck>`: write `main.tex` to include that deck, then build `main.pdf`.
  - `make`: rebuild the deck that `main.tex` includes now.
  - `HANDOUT=1`: build without animation (`\PassOptionsToClass{handout}{beamer}`), one page per frame.
  - `ENGINE=xelatex`: build with `xelatex`, `bibtex`, `xelatex`, `xelatex` in place of `tectonic`.
  - `make list`, `make clean`.
- **`\deck`:** the generated `main.tex` defines `\deck` as the deck directory. Use `\bibliography{\deck/reference}`, so a copied deck needs no path edit.
- **Older roots:** `make new`, `ENGINE`, and `\deck` exist only in `template/Makefile`. An older root (for example `~/meeting/`) can have an older Makefile. Check first with `rg -q 'deck' Makefile`. If the check fails, do not use these three features, and ask the user if you can replace the root `Makefile` with `template/Makefile`. The template Makefile keeps all the old commands, and no deck in `~/meeting/` defines `\deck`. `make new` also needs an `example/` deck in the root: if it is missing, copy `template/example/` into the root as well.
- **Compile after every edit**, in the same turn, so `main.pdf` next to the sources is always current. Never build into a hidden directory the user cannot see.
- **Check the build output** for errors and `Overfull` warnings. Render pages with `pdftoppm` and look at them **only** when there is an `Overfull` warning on the edited frame, a new complex diagram, or a visual bug that the user reports. Otherwise do not render: the user wants speed.
- **Page tools:** `pdftoppm` and `pdfinfo` come from poppler (`poppler-utils`). If they are missing, tell the user that you cannot check the pages, and do not report a visual check. The user decides if poppler is installed.
- **Handout mode must also work.** Beamer treats every overlay spec as true in handout mode, so step alternatives stack. Give every non-final alternative `| handout:0`, for example `\only<1| handout:0>{...}`. The `\cl` macro already drops its highlight in handout mode. After you add step alternatives, build with `HANDOUT=1` once and look at that frame.

## Template and shared files

- Theme: SimpleDarkBlue (CTAN `beamertheme-simpledarkblue`, Unlicense) modified for NSLab: lab color `NSLabCyan`, white NSLab logo in a cyan footer bar, 16:9 (`aspectratio=169`). The files are in `template/`.
- Covered items fade: `\setbeamercovered{still covered={\opaqueness<1->{15}}, again covered={\opaqueness<1->{100}}}`.
- The number at the bottom right is the **frame number** (`\insertframenumber`), so it stays the same through one animated slide.
- Put xcolor options in the class line (`xcolor={dvipsnames,svgnames}`), not in a second `\usepackage{xcolor}`, which clashes.
- **Reusable macros and TikZ styles go into `preamble.tex`**, not into a deck. `preamble.tex` and the theme are shared by all decks: before you add a name, check with `rg` that no other deck uses it. Ask before other changes to shared files.
- `template/preamble.tex` already has the code-highlight macro `\cl<n>{...}`, the note box `\notebox{...}`, the mark `\sat`, the theorem and definition boxes, and the TikZ styles: `st`, `ok`, `bad`, `tr` (boxes), `edge`, `tedge`, `sedge` (regular, transient, merged arrows), `blk`, `blkt`, `blks` (code blocks), `cond` (branch condition node), `lbl` (edge label), `asm`, `asr`, `off`, `gone`, `fpath` (CFG nodes).
- CJK: `ctex` and `xeCJK` are loaded with the CJK font line commented out. Uncomment it for CJK text.

## Deck structure

Title page, Outline (`\tableofcontents`), then `\section{...}` parts (each gets a section title page from the theme), a Conclusion section, References (`[allowframebreaks]`, `acm` style), Q&A. Add sections as soon as the deck has more than one topic.

## Slide style

- **Simple slides.** No explanation sentences at the bottom unless they are necessary. Keep legends. One idea per slide; split a heavy slide into two.
- **Animation:** every concept slide is animated step by step. Use `\pause` for lists. For diagrams use `\visible<n->{...}` (future parts fully hidden, so the result is not shown early); `\pause` is unreliable inside TikZ and does not fade TikZ pictures or tables inside `columns`, so use explicit `\uncover<n->` there.
- **Code:** gray line numbers, a closing `}` on its own line, and the current line highlighted per step with `\cl<n>{...}`. Typeset code as a `tabular` of `\cl` lines, so a line can be highlighted.
- **Examples from a paper** are copied verbatim, with the paper's own comments in gray. Spell out acronyms in the title (for example "Spectre-PHT: Pattern History Table").
- **Diagrams are drawn in TikZ by the agent**, not pasted from the paper, and they follow the paper's figure structure exactly (for example round nodes for branch conditions in an execution tree).
  - Label path conditions **on the edges**, never under the boxes.
  - Label an edge with the **condition** ($c_1$, $\neg c_1$), not the full path predicate ($\pi \wedge c_1$). Be consistent across all edges and across parallel slides (for example "Explicit" and "Haunted" versions).
  - Regular paths: full black arrows. Transient or alternative paths: dashed red. A merged path: violet. Always add a legend.
  - Linked-list memory diagrams for store histories, with framed regions marking which part is which (for example store buffer versus main memory).
- **Key rules in a box:** put the one rule that the audience must remember in `\notebox{...}`.
- **Definitions** go in a `definition` block. Theorems in a `theorem` block.
- **Derivations:** short, one line per step, each line revealed with `\uncover<n->`. Introduce every symbol before it is used, and connect it to the diagram (for example name $\widehat{\psi}_{cf}$ as "branch conditions" next to the box it belongs to). Say where a notion comes from (for example "Recall RelSE: ...") rather than presenting it as new.
- **Intuition slides:** centered, large, two or three rows, revealed with `\uncover`. Every arrow must be true: use $\implies$ where the converse fails.
- **Transition slides:** one centered line, no title.
- **Citations:** `\cite{}` in the frame title at the **first occurrence only**.
- **Text:** ASCII only. A long dash is `---` (a Unicode dash disappears when the CJK font is off). In `reference.bib`, protect proper nouns with braces (`{Binsec/Rel}`, `{Spectre}`) and add the venue.

## Working with the user

- Write only the slides the user asks for, in the order they ask.
- The session agent edits the slides directly. Subagents never edit slides. The only subagent is the reader below.
- **Read-through by a subagent:** after you add or reword slides, and before you reply, render every page of `main.pdf` to an image with `pdftoppm`, and dispatch one new subagent to read the deck from the first slide to the last. Do this once for each request, not after each edit. Use the normal build, because the handout build drops the text of the animation steps.
  - **Brief:** give it only the folder with the images, the note that consecutive images with the same slide number are the steps of one slide, one sentence about the audience, and this task: "Read the slides in order, as a listener in the talk. Open nothing else. Report at most 10 points, the worst first. A point is a term, symbol, or reason that the listener needs and that neither this slide nor an earlier one explains, or two slides that contradict each other. Quote the text and give the slide number. Leave out what the speaker can say in one sentence." Do not describe the project or your changes: a reader who knows them fills the gaps from memory, as you do.
  - **Fixes:** check each point against its source first. Then reword it in plain words, replace text, or move a slide. Do not add explanation sentences. In your reply, list the points that the user must explain in the talk.
  - **No subagent tool:** tell the user that nobody did the read-through.
- Reply briefly: what changed, the step list of a new slide, and the decisions the user can reverse. Do not restate unchanged content.
- When the user reports a fault, fix the root cause on every slide that shares it (for example the same tree on the "Explicit" and "Haunted" slides).
