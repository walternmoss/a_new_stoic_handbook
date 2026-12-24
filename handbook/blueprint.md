# Build & Pre-Press Blueprint: *A New Stoic Handbook*

This document captures the reproducible build environment, automation, stylesheet rules, and pre-press verification checks used to produce the PDF proof of *A New Stoic Handbook*.

## 1. Environment

- **Platform:** macOS 14 (Apple Silicon / `arm64`)
- **Conda Environment:** `pdfproof`
- **Pandoc:** `3.15` (official `pandoc-3.15-arm64-macOS.pkg` or standalone `arm64` binary; do not build from Haskell source)
- **WeasyPrint:** `70.0`

Verify versions before building:

```bash
conda activate pdfproof
pandoc --version | head -n 1
weasyprint --version
```

## 2. Repository Files

- `handbook.md` — Source manuscript (front matter, Prologue, Parts I–IV, Epilogue, Appendices A–D)
- `print.css` — Paged-media stylesheet applied exclusively during the WeasyPrint pass
- `Makefile` — Automated `pandoc` → `weasyprint` build target
- `proof.html` — Intermediate standalone HTML (build artifact, safe to clean)
- `proof.pdf` — Final pre-press PDF proof

## 3. Makefile Reference

Save the following as `Makefile` in your `handbook` directory (ensure recipe lines are indented with **tab** characters, not spaces):

```makefile
# A New Stoic Handbook — Pre-Press Build Pipeline
# Requires: Conda env (pdfproof) with pandoc 3.15 and weasyprint 70.0

SRC       := handbook.md
CSS       := print.css
HTML      := proof.html
PDF       := proof.pdf
TITLE     := A New Stoic Handbook

.PHONY: all html pdf clean rebuild check

all: pdf

html: $(HTML)

$(HTML): $(SRC)
	pandoc "$(SRC)" \
		--standalone \
		--metadata title="$(TITLE)" \
		-o "$(HTML)"

pdf: $(HTML) $(CSS)
	weasyprint --stylesheet "$(CSS)" "$(HTML)" "$(PDF)"

rebuild: clean pdf

check: $(HTML)
	@echo "=== Checking H1 count (expect 2 in HTML; #title-block-header hidden in print.css) ==="
	grep -n '<h1' "$(HTML)"
	@echo "=== Verifying PDF output ==="
	ls -lh "$(PDF)"

clean:
	rm -f "$(HTML)" "$(PDF)"
```

## 4. Build Commands

Run via `make`:

```bash
make          # builds proof.html and proof.pdf
make rebuild  # cleans artifacts and builds from scratch
make check    # checks <h1> tags and verifies proof.pdf size
make clean    # removes proof.html and proof.pdf
```

Equivalent manual pipeline:

```bash
pandoc handbook.md --standalone --metadata title="A New Stoic Handbook" -o proof.html && \
weasyprint --stylesheet print.css proof.html proof.pdf
```

*Expected harmless warnings:* WeasyPrint may log 3–4 warnings about Pandoc's embedded default CSS (`text-rendering: optimizeLegibility`, `@media (max-width: 600px)`, and `overflow-x: auto`). These are safely ignored during paged-media rendering.

## 5. Key Stylesheet & Layout Decisions (`print.css`)

- **Duplicate Title Fix:** `handbook.md` includes a top-level `# A New Stoic Handbook` heading, and Pandoc `--standalone --metadata title=...` also emits `<header id="title-block-header">`. Hide Pandoc's generated header in print:

```css
header#title-block-header {
  display: none;
}
```

- **Page 1 Running Header Suppression:** Use `@page :first` with `@top-center { content: none; }` so the running title starts on page 2.
- **Typography:** Primary serif stack (`"Gentium Plus"`, `"EB Garamond"`, Georgia, serif) at `10.5pt` / `1.5` line height for clean polytonic Greek, macrons, and italic transliterations.
- **Tables & Multi-Page Splits:**
  - `thead { display: table-header-group; }` ensures Appendix B and Appendix C column headers repeat automatically across page breaks.
  - `tr { break-inside: avoid; }` prevents rows from splitting mid-entry.
  - `.lexicon-table` uses `table-layout: fixed` with column widths `25% / 33% / 42%`. Long phrases like *to eis heauton anachōrein* wrap cleanly onto two lines without crowding the Greek column.
- **Appendix B Origin Note:** Wrapped in a Pandoc fenced div (`::: {.lexicon-note}`) and styled at `8.5pt` / `1.35` line height, `#444444`, with `break-inside: avoid`. Covers *amor fati* (modern Nietzschean coinage) alongside *praemeditatio malorum*, *memento mori*, and *virtutis materia* (Latin formulations / later devotional usage).

## 6. Pre-Press Audit Sign-Off

- [x] Front matter formatting, CC BY-NC 4.0 license, and GitHub Pages URL verified
- [x] Single title on page 1 (duplicate `<header id="title-block-header">` hidden)
- [x] Run-in bold labels consistent (**The Maxim**, **The Doctrine**, **The Practice**, **The Discipline of ...**, **Diagnostic Check**)
- [x] *hēgemonikon* italicized consistently (including §0.1); §3.3 bolding cleaned up
- [x] Repeating `thead` headers verified across Appendix B and Appendix C page splits
- [x] Polytonic Greek script, macrons, and alphabetical order verified in Appendix B
- [x] Non-Stoic / Latin origin notes expanded and styled via `.lexicon-note`
- [x] Appendices A–D order, Appendix C cross-references (§1.2, §1.3, §3.3), and Epilogue phrasing verified