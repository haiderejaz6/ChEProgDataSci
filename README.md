## How the site is built

Every push to `main` runs `.github/workflows/deploy.yml`, which calls `scripts/build_site.sh`
and publishes `_site/` straight to GitHub Pages (Settings > Pages > Source: **GitHub Actions**;
there is no `gh-pages` branch). Each notebook becomes a read page (`.html`), a slide deck
(`.slides.html`) and the raw `.ipynb`. Converted notebooks are cached between runs, keyed on
each notebook's contents, so a push converts only the notebooks it changed. Every top-level
`.html` page is published automatically, so adding a page needs no workflow change.
Edits to README files alone do not trigger a deploy. To build locally:

```bash
pip install -r requirements-site.txt
scripts/build_site.sh      # then open _site/index.html
```

## Reference ontology

`ontology.html` browses the department's reference ontology for chemical engineering
(`data/reference_ontology.json`) — 16 knowledge areas, independent of any one course's
syllabus, grounded in PEC 2023–2024 accreditation guidelines and AIChE/ABET programme
criteria. The page is written for students: it shows where CHE-226 sits (KA-01) and,
for a given topic, which notebook to open.

Notebooks are not one-per-topic. Each teaches a slice of Python and borrows its worked
examples from wherever on the map they fit, so `assets/js/ontology.js` carries two maps
keyed by notebook filename:

* `NOTEBOOK_TEACHES` — the programming/data-science topic the notebook actually teaches
  (nearly always inside KA-01). Rendered as an amber chip on that topic.
* `NOTEBOOK_EXAMPLES` — the engineering topics its examples borrow, anywhere on the map
  (T1's ideal-gas law, T2's `Q = m·Cp·ΔT`, T3's Reynolds number, T4's Arrhenius constant).
  Rendered as a blue "example" chip.

An empty `NOTEBOOK_EXAMPLES` entry means that notebook still runs on generic examples —
the gap to close on its next revision, by weaving a context in, not by writing a new
notebook for the topic. Update both maps when a notebook gains or loses an example; the
"topics the notebooks reach" count on the page comes from them.

The page opens with **What each lecture covers**: one card per notebook, listing the topic it teaches
and the example topics grouped by knowledge area; each topic links into the full outline. The full
outline has a **graph view** (`assets/js/ontology-graph.js`, plain SVG with no library): chemical
engineering at the centre, the 16 areas around it, then units and topics, with zoom, pan, click to
expand, and a "CHE-226 coverage" mode. `ontology.html#graph` opens it directly. Both views read the
same two maps, so updating `NOTEBOOK_TEACHES` / `NOTEBOOK_EXAMPLES` updates everything.

Each notebook card on the home page, and on the ontology page, carries a banner illustration from
`images/lectures/t<n>.svg`. When adding a notebook, add its SVG (400 x 120 viewBox, mid-tone colours
on a faint tint so it reads in both themes) and its entry in `NOTEBOOK_TITLE` in `ontology.js`.

## Fall 2025 archive

`archive.html` is the students' practice page: past exam papers, plus the notebooks
frozen exactly as they were taught in Fall 2025. The live notebooks at the repo root
are revised topic by topic during the term; the copies in `archive/fall25/` are never
edited, so a link handed out in Fall 2025 keeps working and students can still practise
on the material the Fall 2025 papers were set from. Both versions stay listed — the
current one on the home page, the frozen one in the archive.

The page is driven by `data/archive_fall25.json` (notebook cards and exam cards) and
rendered by `assets/js/archive.js`; nothing appears on the site until it has an entry
there. To publish a past paper, see `archive/fall25/exams/README.md`. To freeze another
term, copy the notebooks into `archive/<term>/`, add a matching JSON file and page, and
extend the archive section of `scripts/build_site.sh`.

## Manim decks (experimental)

`manim/` holds animated versions of selected lectures, made with
[Manim](https://www.manim.community/) and [manim-slides](https://github.com/jeertmans/manim-slides).
Code is typed on screen, run for real, and its output revealed. The first is T8, linked as
**Manim slides (beta)** on its notebook card, next to the notebook, as an extra option for
students who prefer that style. The exported reveal.js page and its video clips are
committed, and the site build copies them in. To edit or re-render, see `manim/README.md`.

## Run and present notebooks live (Binder + RISE)

Each notebook card's "Open in Binder" link launches the repo on mybinder.org straight
into that file in the classic Jupyter Notebook interface, with a live kernel — students
and TAs can run cells, not just read a static export. `requirements.txt` and
`runtime.txt` at the repo root pin the environment mybinder.org builds
(`notebook==6.5.7` + `rise==5.7.1`, since RISE's slideshow toolbar button only ships for
the classic notebook UI, plus the scientific stack the notebooks import: numpy, pandas,
matplotlib, seaborn, scipy, scikit-learn, ipywidgets).

RISE reads the same `slideshow.slide_type` cell metadata that the site build already feeds
to `jupyter nbconvert --to slides` for the static `.slides.html` pages, so a notebook
opened in Binder presents identically — just live. Click the toolbar's slideshow icon
(or press Alt+R) to enter/exit presentation mode.

When adding a new top-level notebook, add its "Open in Binder" link alongside the
existing "Open in Colab" one (same `nb-action nb-action-binder` pattern in `index.html`),
pointing at
`https://mybinder.org/v2/gh/haiderejaz6/ChEProgDataSci/main?urlpath=notebooks%2F<file>.ipynb`.
If it imports a new third-party package, add it to `requirements.txt` too — Binder only
rebuilds the environment image when that file changes, so a missing dependency fails
silently as an import error inside the launched notebook, not at build time.

## Resources

`resources.html` lists extra lectures that support the semester project and sit outside the T-numbered topic sequence (currently `R1_GitHub_for_Semester_Projects.ipynb`). Resource notebooks live at the repo root like the others, so the site build already makes their slides, read page and raw copy; they get a card on `resources.html` instead of `index.html`. Name them `R<n>_<Title>.ipynb`.

## Disclaimer

These lecture materials are prepared for the course **Programming and Data Science** for undergraduate students of Chemical Engineering. 

The content is based on the textbook *"Intro to Python for Computer Science and Data Science"* by Paul Deitel and Harvey Deitel. This repository is intended **solely for educational purposes** to support student learning. 

All materials are provided for **non-commercial use only**. Please do not redistribute or use them for commercial purposes without proper attribution to the original authors.
