# Concept explainers

An animated way to present a lecture, alongside the notebook (which stays the main version).
Each idea gets its own short sequence:

1. a coloured picture of what is happening: in T8 the string (character boxes, highlighted
   matches, cut marks, the regex pattern laid over the text); in T9 the file on disk with a read
   cursor, the lines of a try/except that actually ran, the call stack unwinding, or the DataFrame
   being selected and filtered,
2. a short code chunk of one to three lines that appears at once,
3. on the next click, the **real output**. Every chunk runs while the deck is rendered, so what you
   see is what Python printed.

Activities stop on "Predict the output, then click" before the output appears. The notebook's
notes and answers are the speaker notes.

| Lecture | Source | Page |
|---|---|---|
| T8 String Processing | `t8_strings_explainer.py` | `T8_Strings_Processing_explainer.html` |
| T9 Files and Exceptions | `t9_files_explainer.py` | `T9_Files_and_Exceptions_explainer.html` |
| T10 Data Visualization and Linear Regression | `t10_regression_explainer.py` | `T10_Linear_Regression_explainer.html` |
| T15 Machine Learning | `t15_ml_explainer.py` | `T15_Machine_Learning_explainer.html` |
| R2 T10 + T15 Exam Essentials (one hour) | `r2_exam_essentials_explainer.py` | `R2_T10_T15_Exam_Essentials_explainer.html` |

Shared plumbing (frame, palette, code chunks, character boxes) is in `explainer_base.py`; each
lecture's file subclasses `ExplainerBase`.

### What T9 adds

* **File cards.** T9 chunks run in a scratch folder. A chunk with a file card shows the file as it
  is on disk before the chunk runs, and the card changes to the real contents after the click.
* **Execution path.** For try/except/else/finally the whole statement stays on screen. The lines
  that ran light up in order, red where an exception was raised, and lines that never ran are
  dimmed. The path is recorded with `sys.settrace` while the deck renders, so it is the real one.
* **Tracebacks** are drawn as the call stack unwinding, next to the real traceback text.

### What T10 adds

* **Live plot canvas.** Matplotlib runs with the Agg backend. Plot chunks print nothing, so their
  output is the plot itself, redrawn natively in Manim from the real figure state after the chunk
  runs (axes limits, labels, title, lines, markers, scatter points, legend). Consecutive chunks
  build one figure step by step.
* **Regression pictures.** Anatomy of a figure, a window sliding along a time series, the slope and
  intercept of a line, squared residuals shrinking as the line approaches the least-squares fit,
  residual sticks dropping into a residual plot, R squared as a bar, and the 1D versus 2D shape
  question behind scikit-learn. All numbers come from the same seeded data as the notebook.

### What T15 adds

* **Data geometry.** Pictures are drawn in Manim from the real data the chunks compute: the
  first-order response, the pump scatter with the new pumps dropping in, a k-NN number line with
  distance bars and votes, digits as 8x8 pixel grids that flatten to 64 features, the train/test
  split of 40 plants, a grid of predicted digits with the misses outlined, a confusion matrix with
  precision and recall bars, k-fold strips with score bars, a model comparison with error bars, and
  the 1000-dot accuracy trap.
* **Workflow strip.** create, fit, predict, score lights up the current step in section 2.
* **Side-by-side layout.** Plot-like visuals sit on the right, code and output on the left.

## Light and dark

Each explainer is rendered twice. `<lecture>_explainer.html` checks the viewer's clock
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
pip install manim manim-slides pandas   # Linux also needs: libpango1.0-dev libcairo2-dev pkg-config
python explainers/build.py t9           # one lecture, both themes (about 12 minutes for T9)
python explainers/build.py t15          # T15 also needs scikit-learn
python explainers/build.py              # every lecture
```

`build.py` writes the two decks, adds the theme button and writes the page that picks one. Render
intermediates go to `explainers/_render/` (gitignored). Fonts: Inter for text, DejaVu Sans Mono
for code. A code font with ligatures (JetBrains Mono, Fira Code) breaks the character boxes.

Chunks run in one shared namespace, top to bottom, like a notebook kernel. If the notebook changes,
copy the change into the matching `self.chunk(...)` call so the deck shows the new output.
