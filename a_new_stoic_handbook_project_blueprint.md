# A New Stoic Handbook — Project Blueprint

**Author:** Walter N. Moss  
**Edition:** 1.0 (December 2026)  
**License:** Creative Commons Attribution–NonCommercial 4.0 International (`CC BY-NC 4.0`)  
**Live Site:** https://walternmoss.github.io/a_new_stoic_handbook/  
**Repository:** https://github.com/walternmoss/a_new_stoic_handbook  
**Local Root:** `/Users/walternmoss/Documents/New_Stoic_Handbook`

---

## 1. Project Overview & Goals

*A New Stoic Handbook* is an open, single-source Stoic philosophy manual and integrated study environment hosted on GitHub Pages. It is designed to be calm, readable, and non-toxic—avoiding noisy social-media feeds in favor of structured doctrine, daily spiritual exercises, audio study notes, and classical primary-text tools.

The site is organized around the classical Stoic triad:
1. **The Field** — Physics, Theology, and the Discipline of Desire
2. **The Fence** — Logic, Epistemology, and the Discipline of Assent
3. **The Fruit** — Ethics, Social Theory, and the Discipline of Action
4. **The Gymnasium** — Unified Daily Training and Spiritual Exercises

---

## 2. Repository Architecture

```text
New_Stoic_Handbook/
├── index.html                  # Overview landing page & 3-card hub
├── handbook.html               # Edition 1.0 PDF download hub & reader entry
├── reader.html                 # Browser-based full-text edition (Pandoc HTML)
├── podcast.html                # 6-episode audio player, RSS box & study notes links
├── resources.html              # 3 live companion apps + curated outside links
├── feed.xml                    # Podcast RSS feed
├── blueprint.md                # This project blueprint
├── assets/
│   ├── A_New_Stoic_Handbook_6x9.pdf   # Primary 6" × 9" KDP trade-trim PDF (~128 KB)
│   └── A_New_Stoic_Handbook.pdf       # Print-friendly US Letter PDF (~123 KB)
├── images/
│   └── favicon.png             # Site-wide browser tab favicon
├── audio/
│   ├── episode_01_foundations.mp3
│   ├── episode_02_the_field.mp3
│   ├── episode_03_the_fence.mp3
│   ├── episode_04_the_fruit.mp3
│   ├── episode_05_gymnasium_part_a.mp3
│   └── episode_06_gymnasium_part_b.mp3
├── notes/
│   ├── 01_foundations.html
│   ├── 02_the_field.html
│   ├── 03_the_fence.html
│   ├── 04_the_fruit.html
│   ├── 05_gymnasium_part_a.html
│   └── 06_gymnasium_part_b.html
└── handbook/                   # Local manuscript build workspace (Pandoc / WeasyPrint)
    ├── handbook.md             # Single-source manuscript
    ├── template.html
    ├── print*.css
    ├── A_New_Stoic_Handbook_6x9.pdf
    └── A_New_Stoic_Handbook.pdf
```

> **Note:** Keep `/assets` at the repo root (avoid nested `site/assets/` directories). If PDFs are ignored by `.gitignore`, use `git add -f assets/*.pdf` or update `.gitignore` so GitHub Pages serves them properly.

---

## 3. Design System & Navigation

All primary pages share a cohesive, minimal parchment-and-forest-green visual system defined via CSS custom properties:

```css
:root {
  --bg: #f6f4ef;          /* Warm parchment background */
  --card: #ffffff;        /* Crisp white panels/cards */
  --text: #1e2022;        /* Primary charcoal body text */
  --muted: #555b61;       /* Secondary copy & metadata */
  --border: #e2ddd3;      /* Subtle warm hairline borders */
  --accent: #2c4c3b;      /* Stoic forest green accent */
  --accent-soft: #eef3f0; /* Soft tint for badges & buttons */
}
```

### Standard Navigation Order
Every main page uses the exact same top tab sequence:
1. **Overview** (`index.html`)
2. **Handbook** (`handbook.html`)
3. **Podcast & Notes** (`podcast.html`)
4. **Resources** (`resources.html`)

### Favicon
Every root HTML page (`index.html`, `handbook.html`, `podcast.html`, `resources.html`, `reader.html`) includes the favicon link inside `<head>`:

```html
<link rel="icon" type="image/png" href="images/favicon.png" />
```

---

## 4. Page-by-Page Breakdown

### `index.html` — Overview
- Clean hero header (title, concise subtitle, primary button to `handbook.html`, secondary button to `podcast.html`). No author eyebrow above `<h1>`.
- **The Architecture of the System** summary panel (Field, Fence, Fruit, Gymnasium).
- 3-card grid without redundant status pills:
  - **The Handbook** → `handbook.html`
  - **Podcast & Study Notes** → `podcast.html`
  - **Companion Resources** → `resources.html`

### `handbook.html` — Handbook Hub
- Displays the single edition badge: `Edition 1.0 • CC BY-NC 4.0`.
- Action buttons:
  - **Download PDF (6″ × 9″)** (Primary): `assets/A_New_Stoic_Handbook_6x9.pdf` with `download` attribute.
  - **Read Online**: `reader.html`
  - **Print Edition (Letter)**: `assets/A_New_Stoic_Handbook.pdf` (`target="_blank" rel="noopener"`)
  - **Podcast & Study Notes →**: `podcast.html`
- Print-on-demand (Amazon KDP 6″ × 9″) and CC BY-NC 4.0 license notes.

### `reader.html` — Browser Reader
- Full-text HTML export of `handbook/handbook.md` generated via Pandoc, including:
  - Prologue (*Technē Biou*)
  - Part I: The Field (Physics)
  - Part II: The Fence (Logic)
  - Part III: The Fruit (Ethics)
  - Part IV: The Gymnasium (Daily Exercises)
  - Epilogue: The Measure of Progress
  - Appendix A: Pocket *Enchiridion* (20 maxims)
  - Appendix B: Unified Stoic Lexicon (Greek & Latin)
  - Appendix C: Glossary of Modern Philosophical Terms
  - Appendix D: Further Reading

### `podcast.html` — Audio & Study Notes
- RSS feed copy box: `https://walternmoss.github.io/a_new_stoic_handbook/feed.xml`
- Six episode cards (`01` through `06`), each pairing an HTML5 `<audio controls preload="none">` player with a boxed, forest-green-tinted **Notes →** button (`.notes-link`) linking to `notes/01_foundations.html` – `notes/06_gymnasium_part_b.html`.

### `resources.html` — Companion Stoic Resources
- Clean 3-card grid (no status pills, no duplicate/dead cards):
  1. **The Stoic Path** — Interactive quiz game  
     `https://walternmoss.github.io/Stoic-Path-App/`
  2. **The Stoic Lexicon** — Domain-organized Greek & Latin vocabulary (Core vs. Expanded) with flashcards  
     `https://walternmoss.github.io/stoic_lexicon/`
  3. **Digital Stoic Library** — Ancient Greek texts (*Meditations*, *Enchiridion*, *Discourses*) with modern translations and Stoic commentary  
     `https://walternmoss.github.io/The-Digital-Stoic-Library/`
- **Outside Stoic Resources** panel (`#outside-resources`) featuring vetted, low-noise links:
  - [The College of Stoic Philosophers](https://collegeofstoicphilosophers.org)
  - [The Stoic Elder (Substack)](https://thestoicelder.substack.com)
  - [Stanford Encyclopedia of Philosophy: Stoicism](https://plato.stanford.edu/entries/stoicism/)
  - [Internet Encyclopedia of Philosophy: Stoicism](https://iep.utm.edu/stoicism/)
  - [Perseus Digital Library](https://www.perseus.tufts.edu/)

---

## 5. Build, Update & Deployment Workflow

### Updating the Manuscript & PDFs
1. Edit the single-source manuscript in `handbook/handbook.md`.
2. Rebuild the 6″ × 9″ and US Letter PDFs in `handbook/` (via `make rebuild` / Pandoc + WeasyPrint).
3. Copy the updated PDFs to the root `assets/` folder:
   ```bash
   cd /Users/walternmoss/Documents/New_Stoic_Handbook
   mkdir -p assets
   cp -f handbook/A_New_Stoic_Handbook_6x9.pdf handbook/A_New_Stoic_Handbook.pdf assets/
   ```
4. If updating `reader.html` from Pandoc, ensure `<link rel="icon" type="image/png" href="images/favicon.png" />` remains inside `<head>`.

### Standard GitHub Pages Deploy
```bash
cd /Users/walternmoss/Documents/New_Stoic_Handbook
git status -s
git add index.html handbook.html podcast.html resources.html reader.html images/favicon.png assets/A_New_Stoic_Handbook_6x9.pdf assets/A_New_Stoic_Handbook.pdf
git commit -m "Describe your update here"
git push origin main
```

### Post-Deploy Smoke Test Checklist
- [ ] Hard-refresh (`Cmd+Shift+R`) live URLs to bypass browser cache.
- [ ] Verify top nav order is `Overview → Handbook → Podcast & Notes → Resources` on all 4 main pages.
- [ ] Confirm `images/favicon.png` renders in the browser tab across all pages.
- [ ] Test **Download PDF (6″ × 9″)**, **Read Online**, and **Print Edition (Letter)** on `handbook.html` (no 404s or blank pages).
- [ ] Confirm all 6 podcast players and boxed **Notes →** buttons work on `podcast.html`.
- [ ] Confirm all 3 companion app links and external links open properly on `resources.html`.