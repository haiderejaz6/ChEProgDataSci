# Concept explainers

An animated way to present a lecture, alongside the notebook (which stays the main version).
Each idea gets its own short sequence:

1. a coloured picture of what happens to the string or number (character boxes, highlighted
   matches, cut marks, the regex pattern laid over the text),
2. a short code chunk of one to three lines that appears at once,
3. on the next click, the **real output**. Every chunk runs while the deck is rendered, so what you
   see is what Python printed.

Activities stop on "Predict the output, then click" before the output appears. The notebook's
notes and answers are the speaker notes.

| Lecture | Source | Page |
|---|---|---|
| T8 String Processing | `t8_strings_explainer.py` | `T8_Strings_Processing_explainer.html` |

## Light and dark

Each explainer is rendered twice. `T8_Strings_Processing_explainer.html` checks the viewer's clock
and opens the light deck from 07:00 to 18:59, the dark one otherwise. The ☀/☾ button in the top
right corner switches theme for the rest of that day. To force one, add `?theme=light` or
`?theme=dark` to the URL.

## Presenting

* `→` / `Space` next step, `←` back.
* `S` opens the speaker view with notes and answers.
* `F` is full screen. The frame is 4:3 for the classroom projector.

reveal.js loads from a CDN, so the presenting machine needs internet.

## Re-rendering after an edit

The exported pages and their `*_assets/` folders of clips are committed, so the site build does not
need Manim. After editing the `.py` file:

```bash
pip install manim manim-slides      # Linux also needs: libpango1.0-dev libcairo2-dev pkg-config
python explainers/build.py          # renders both themes and exports them (about 8 minutes)
```

`build.py` writes the two decks, adds the theme button and writes the page that picks one. Render
intermediates go to `explainers/_render/` (gitignored). Fonts: Inter for text, DejaVu Sans Mono
for code. A code font with ligatures (JetBrains Mono, Fira Code) breaks the character boxes.

Chunks run in one shared namespace, top to bottom, like a notebook kernel. If the notebook changes,
copy the change into the matching `self.chunk(...)` call so the deck shows the new output.
