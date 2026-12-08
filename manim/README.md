# Manim slide decks (experimental)

An alternative way to present a lecture. The Jupyter notebook stays the main version.
In this version each code cell is typed onto the screen, then **actually executed** while
the deck is rendered, and its real output is revealed in an output panel. Activities stop
on the code with "Predict the output, then click", so the class answers before the output
appears.

| Lecture | Source | Deck |
|---|---|---|
| T8 String Processing | `t8_strings_manim.py` | `T8_Strings_Processing_manim.html` |

The T8 deck follows `T8_Strings_Processing.ipynb` section by section and keeps its code
cells and chemical engineering examples (stream table, instrument tags, composition
string, reactor log). It adds a few animated explanations: the parts of a format spec,
why `"R-10" < "R-9"`, string indices on `"TIC-101A"`, parsing a composition string into a
dict, and regex matches highlighted in a log line. For the two "spot the bug" activities
it also runs the fixed version. The notebook's detailed notes and answers are the
speaker notes.

## Presenting

Open the HTML file (on the site, use **Manim slides (beta)** on the T8 card). It is a
reveal.js page:

* `→` / `Space` plays the next step, `←` goes back.
* `S` opens the speaker view with the notes and answers.
* `F` is full screen. The frame is 4:3 to fit the classroom projector.

The page loads reveal.js from a CDN, so the presenting machine needs internet. For an
offline copy, add `-c offline=true` to the convert command below on a machine that can
reach cdn.jsdelivr.net.

## Re-rendering after an edit

The exported page and its `*_assets/` folder of video clips are committed, so the site
build does not need Manim. To change the deck, edit the `.py` file and render again:

```bash
pip install manim manim-slides          # Linux also needs: libpango1.0-dev libcairo2-dev pkg-config
cd manim
manim-slides render t8_strings_manim.py T8StringsManim
rm -rf T8_Strings_Processing_manim_assets     # clip names change on each render
manim-slides convert T8StringsManim T8_Strings_Processing_manim.html \
  -c progress=true -c controls=true -c slide_number=c/t -c hash=true \
  -c "title=T8 Strings (Manim edition)"
```

The render takes about 3 minutes. The `media/` and `slides/` folders it leaves behind are
gitignored. Fonts: Inter for text and DejaVu Sans Mono for code. A code font with
programming ligatures (JetBrains Mono, Fira Code) breaks the typing animation.

Code cells are written in the `.py` file exactly as in the notebook and run in one shared
namespace, top to bottom, like a notebook kernel. If a notebook cell changes, copy the
change into the matching `code_cell(...)` call so the deck shows the new output.
