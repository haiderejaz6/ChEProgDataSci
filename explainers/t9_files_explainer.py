"""T9 Files and Exceptions: concept explainer (Manim + manim-slides).

Same style as the T8 explainer: one idea per slide, the code appears at once, and
its real output follows on the next click. What changes for this topic is what
gets pictured:

* a file card shows what is really on disk after a chunk runs (the chunks run in
  a scratch folder and the card is read back from it), with a read cursor for
  readline and for-loops;
* for try/except/else/finally the whole statement stays on screen and the lines
  that actually ran light up in order (recorded with sys.settrace while the deck
  renders), with skipped lines dimmed afterwards;
* the call stack is drawn as frames that unwind when an error is not caught,
  next to the real traceback;
* DataFrames are drawn as labelled grids for selecting, masking and new columns.

    EXPLAINER_THEME=dark  manim-slides render t9_files_explainer.py T9FilesExplainer
    EXPLAINER_THEME=light manim-slides render t9_files_explainer.py T9FilesExplainer

explainers/build.py renders both themes and writes the page that picks one.
"""

from __future__ import annotations

import contextlib
import io
import linecache
import os
import sys
import tempfile
import textwrap
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from manim import (  # noqa: E402
    Arrow, CurvedArrow, Dot, Polygon, Rectangle, ReplacementTransform, Transform,
)
from explainer_base import *  # noqa: E402,F401,F403 - shared frame, palette and building blocks
from explainer_base import ExplainerBase  # noqa: E402

_CELLS = [0]


def run_traced(src: str, ns: dict, workdir: str, full_tb: bool = False):
    """Run a chunk like a notebook cell, in the scratch folder, recording the line path.

    Returns (output lines, error?, steps) where steps is a list of [lineno, raised].
    """
    _CELLS[0] += 1
    CELL = f"<cell {_CELLS[0]}>"  # one name per chunk, so the trace only follows this chunk's lines
    linecache.cache[CELL] = (len(src), None, [ln + "\n" for ln in src.split("\n")], CELL)
    code = compile(src, CELL, "exec")
    steps: list[list] = []

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != CELL:
            return None
        if event == "line":
            steps.append([frame.f_lineno, False])
        elif event == "exception" and steps:
            steps[-1][1] = True
        return tracer

    buf = io.StringIO()
    err = False
    here = os.getcwd()
    os.chdir(workdir)
    try:
        with contextlib.redirect_stdout(buf):
            sys.settrace(tracer)
            try:
                exec(code, ns)
            except Exception as exc:  # noqa: BLE001 - shown on screen on purpose
                err = True
                sys.settrace(None)
                if full_tb:
                    tb = exc.__traceback__.tb_next  # drop this function's own frame
                    text = "".join(traceback.format_exception(type(exc), exc, tb))
                    print(text.rstrip())
                else:
                    print(traceback.format_exception_only(type(exc), exc)[-1].rstrip())
            finally:
                sys.settrace(None)
    finally:
        os.chdir(here)
    return buf.getvalue().rstrip("\n").split("\n"), err, steps


class T9FilesExplainer(ExplainerBase):
    """T9: Files and Exceptions, as a concept explainer."""

    FOOTER = "CHE-226  ·  T9 Files and Exceptions  ·  Concept explainer"

    def setup(self):
        super().setup()
        self.work = tempfile.mkdtemp(prefix="t9_explainer_")

    # ============================================================ building blocks
    def disk(self, name):
        p = Path(self.work) / name
        return p.read_text(encoding="utf-8") if p.exists() else None

    def file_card(self, name, text=None, width=2.6, size=18, show_nl=True, title=None):
        """A file as a card: name on a tab, one row per line, newlines as a return mark.

        card.rows[k] is line k; card.eof_y is just below the last line.
        """
        missing = False
        if text is None:
            text = self.disk(name)
            missing = text is None
            text = text or ""
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines = lines[:-1]
            ends_nl = True
        else:
            ends_nl = False
        rows = VGroup()
        for k, ln in enumerate(lines):
            has_nl = k < len(lines) - 1 or ends_nl
            t = Text(ln if ln else " ", font=MONO, font_size=size, color=INK)
            row = VGroup(t)
            if show_nl and has_nl:
                row.add(Text("↵", font=MONO, font_size=size, color=WS).next_to(t, RIGHT, buff=0.06))
            rows.add(row)
        if len(rows):
            rows.arrange(DOWN, aligned_edge=LEFT, buff=0.14)
        else:
            rows.add(VGroup(Text("(no file yet)" if missing else "(empty)", font=SANS, font_size=size, color=MUTED, slant="ITALIC")))
        inner_w = max(width - 0.5, rows.width)
        body = RoundedRectangle(corner_radius=0.1, width=inner_w + 0.5, height=max(rows.height + 0.45, 0.8),
                                fill_color=OUT_BG, fill_opacity=1, stroke_color=BORDER, stroke_width=1.8)
        rows.move_to(body.get_corner(UL) + RIGHT * 0.3 + DOWN * 0.22, aligned_edge=UL)
        tab_t = Text(title or name, font=MONO, font_size=15, color=ACCENT, weight="BOLD")
        tab = RoundedRectangle(corner_radius=0.06, width=tab_t.width + 0.3, height=tab_t.height + 0.2,
                               fill_color=PANEL, fill_opacity=1, stroke_color=BORDER, stroke_width=1.5)
        tab_t.move_to(tab)
        tabg = VGroup(tab, tab_t).next_to(body, UP, buff=-0.02, aligned_edge=LEFT).shift(RIGHT * 0.15)
        card = VGroup(body, tabg, rows)
        card.rows = rows
        card.body = body
        card.n = len(lines)
        card.text = (missing, text)
        if card.width > BODY_W:
            card.scale_to_fit_width(BODY_W)
        return card

    def cursor(self, card, k):
        """A read-position marker pointing at line k (k == n means end of file)."""
        tri = Polygon([0, 0.13, 0], [0, -0.13, 0], [0.2, 0, 0], fill_color=ACCENT, fill_opacity=1,
                      stroke_width=0)
        tri.move_to(self.cursor_pos(card, k))
        return tri

    def cursor_pos(self, card, k):
        x = card.body.get_left()[0] + 0.14
        if card.n == 0:
            return [x, card.body.get_y(), 0]
        if k < card.n:
            return [x, card.rows[k].get_y(), 0]
        last = card.rows[card.n - 1]
        return [x, last.get_bottom()[1] - 0.2, 0]

    def cursor_step(self, k0, k1):
        """After-hook: show the read cursor at line k0, then move it to k1."""
        def after(v):
            cur = self.cursor(v, k0)
            self.play(FadeIn(cur), run_time=0.2)
            return [cur.animate.move_to(self.cursor_pos(v, k1))]
        return after

    def code_line_ys(self, code):
        """y of every displayed code line (blank lines have no glyphs, so interpolate)."""
        lines = code.code_lines
        known = [(i, ln.get_y()) for i, ln in enumerate(lines) if ln.width > 0]
        (i0, y0), (i1, y1) = known[0], known[-1]
        pitch = (y0 - y1) / (i1 - i0) if i1 > i0 else 0.4
        return [y0 - (i - i0) * pitch for i in range(len(lines))], pitch

    def flow(self, code, steps, label=None, skip_defs=True, step_time=0.22):
        """Light up the executed lines in order; dim the ones that never ran.

        Returns the mobjects it added so the caller can clear them.
        """
        ys, pitch = self.code_line_ys(code)
        path = []
        for ln, raised in steps:
            i = ln - 1
            if skip_defs and self._src_lines[i].startswith("def "):
                continue
            if path and path[-1][0] == i:
                path[-1][1] = path[-1][1] or raised
                continue
            path.append([i, raised])
        if not path:
            return VGroup()
        bg = code[0]
        added = VGroup()
        if label is not None:
            tag = Text(label, font=MONO, font_size=18, color=ACCENT, weight="BOLD")
            tag.move_to(bg.get_corner(UP + RIGHT) + LEFT * (tag.width / 2 + 0.2) + DOWN * 0.22)
            self.play(FadeIn(tag), run_time=0.2)
            added.add(tag)
        bar = Rectangle(width=bg.width - 0.16, height=pitch * 0.98, fill_color=GREEN, fill_opacity=0.22,
                        stroke_width=0).move_to([bg.get_x(), ys[path[0][0]], 0])
        self.add(bar)
        self.bring_to_back(bar)
        self.bring_to_back(bg)
        added.add(bar)
        gx = bg.get_left()[0] - 0.14
        seen = set()
        for i, raised in path:
            col = RED if raised else GREEN
            anims = [bar.animate.move_to([bg.get_x(), ys[i], 0]).set_fill(col, 0.28 if raised else 0.22)]
            if i not in seen or raised:
                d = Dot([gx, ys[i], 0], radius=0.065, color=col)
                anims.append(FadeIn(d, scale=0.5))
                added.add(d)
                seen.add(i)
            self.play(*anims, run_time=step_time)
            if raised:
                self.wait(0.25)
        src = self._src_lines

        def ran(i):
            t = src[i].strip()
            if i in seen or not t or src[i].startswith("def "):
                return True  # blank lines and definitions are never dimmed
            # "try:", "else:", "finally:" have no line of their own in the trace: they ran
            # if the first line of their block did
            if t in ("try:", "else:", "finally:") and i + 1 < len(src):
                return ran(i + 1)
            return False

        dim = [code.code_lines[i].animate.set_opacity(0.28) for i in range(len(code.code_lines)) if not ran(i)]
        anims = [FadeOut(bar)] + dim
        self.play(*anims, run_time=0.4)
        added.remove(bar)
        return added

    def undim(self, code):
        return [ln.animate.set_opacity(1) for ln in code.code_lines]

    def output_panel(self, lines, err, under, tb=False, width=None, size=24):
        width = width or BODY_W
        rows = VGroup()
        for k, ln in enumerate(lines):
            s = ln.strip()
            col = RED if (err and k == len(lines) - 1) else INK
            if tb and (s.startswith("File") or s.startswith("Traceback")):
                col = MUTED
            elif tb and s and set(s) <= set("^~"):
                col = RED
            rows.add(Text(ln if ln.strip() else " ", font=MONO, font_size=size, color=col))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.16 * size / 24)
        cw = Text("M", font=MONO, font_size=size).width
        for t, ln in zip(rows, lines):
            lead = len(ln) - len(ln.lstrip(" "))
            if lead:
                t.shift(RIGHT * lead * cw)
        if rows.width > width - 0.6:
            rows.scale_to_fit_width(width - 0.6)
        box = RoundedRectangle(corner_radius=0.12, width=width, height=rows.height + 0.5,
                               fill_color=OUT_BG, fill_opacity=1, stroke_color=RED if err else GREEN,
                               stroke_width=1.8, stroke_opacity=0.8)
        box.next_to(under, DOWN, buff=0.35).set_x(0)
        rows.move_to(box.get_left() + RIGHT * 0.3, aligned_edge=LEFT).set_y(box.get_y())
        label = Text("Error" if err else "Out", font=MONO, font_size=16,
                     color=RED if err else GREEN, weight="BOLD")
        label.next_to(box, UP, buff=0.06, aligned_edge=LEFT)
        return VGroup(box, label, rows)

    def chunk(self, src, *, kind="demo", prompt="", notes="", answer_notes="",
              visual=None, after=None, flows=None, full_tb=False, side=None, code_size=24):
        """One code chunk, as in T8, plus three options for this topic.

        flows: list of (label, step filter) pairs; after the click, the executed lines are lit up
               once per entry before the output appears. A filter takes the step list and returns
               the part to show (None means all of it).
        side:  callable returning a file card. It is drawn above the code with what is on disk
               before the chunk runs, and turns into what is on disk afterwards on the click.
        full_tb: show the whole traceback, not only its last line.
        """
        src = textwrap.dedent(src).strip("\n")
        before = side() if side is not None else None
        lines, err, steps = run_traced(src, self.ns, self.work, full_tb=full_tb)
        self._last = lines
        self._src_lines = src.split("\n")

        self.new_slide(notes=notes)
        y = self.top()
        intro = []
        if kind != "demo":
            label = {"predict": "ACTIVITY · PREDICT, THEN RUN", "bug": "ACTIVITY · SPOT THE BUG",
                     "cold": "ACTIVITY · COLD CALL", "trace": "ACTIVITY · TRACE THE PATH"}[kind]
            tag = Text(label, font=MONO, font_size=16, color=ACCENT, weight="BOLD")
            q = self.note(prompt, size=24)
            if q.width > BODY_W:
                q.scale_to_fit_width(BODY_W)
            head = VGroup(tag, q).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
            head.move_to([LEFT_X, y, 0], aligned_edge=UL)
            intro.append(head)
            y = head.get_bottom()[1] - 0.3
        vis = None
        card = None
        if visual is not None:
            vis = visual()
            vis.move_to([0, y, 0], aligned_edge=UP)
            intro.append(vis)
            y = vis.get_bottom()[1] - 0.35
        if side is not None:
            card = side()
            intro.append(before)
        scale = code_size / 24
        for _ in range(5):  # shrink the code (never the output) until the slide fits
            code = self.make_code(compact_comments(src))
            code.scale(scale)
            yy = y
            beside = card is not None and code.width + max(card.width, before.width) + 0.35 <= BODY_W
            if card is not None and not beside:  # card above the code
                before.move_to([0, yy, 0], aligned_edge=UP)
                card.move_to(before, aligned_edge=UL)
                yy = min(before.get_bottom()[1], card.get_bottom()[1]) - 0.35
            if beside:  # code left, card right
                code.move_to([LEFT_X, yy, 0], aligned_edge=UL)
                before.move_to([FW / 2 - 0.45, yy - 0.25, 0], aligned_edge=UP + RIGHT)
                card.move_to(before, aligned_edge=UL)
            else:
                code.move_to([0, yy, 0], aligned_edge=UP)
            btn = self.run_button(code)
            under = btn
            if beside:
                lowest = min(btn.get_bottom()[1], before.get_bottom()[1], card.get_bottom()[1])
                under = Line([0, lowest, 0], [0.01, lowest, 0])
            out = self.output_panel(lines, err, under, tb=full_tb)
            over = BOTTOM - out.get_bottom()[1]
            if over > 0 and not beside and card is None and code.width < BODY_W * 0.5:
                # a narrow, tall chunk: output to the right of the code
                code.move_to([LEFT_X, yy, 0], aligned_edge=UL)
                btn = self.run_button(code)
                w = FW / 2 - 0.45 - (code.get_right()[0] + 0.35)
                out = self.output_panel(lines, err, code, tb=full_tb, width=w)
                out.shift(code.get_corner(UP + RIGHT) + RIGHT * 0.35 + DOWN * 0.3 - out[0].get_corner(UL))
                over = BOTTOM - out.get_bottom()[1]
            if over > 0 and scale <= 0.7:  # last resort: a smaller output font
                out = self.output_panel(lines, err, under, tb=full_tb, size=20)
                over = BOTTOM - out.get_bottom()[1]
            if over <= 0 or scale <= 0.7:
                break
            scale = max(0.7, scale * (code.height - over - 0.05) / code.height)
        self.check_fit(out, f"chunk {src.splitlines()[0][:40]!r}")

        self.play(*[FadeIn(m) for m in intro], FadeIn(code, shift=UP * 0.1), FadeIn(btn), run_time=0.45)
        if kind != "demo":
            think = Text("Predict the output, then click", font=SANS, font_size=20, color=MUTED,
                         slant="ITALIC").move_to(out[0])
            self.play(FadeIn(think), run_time=0.25)
            self.next_slide(notes=answer_notes or notes)
            self.play(FadeOut(think), run_time=0.15)
        else:
            self.next_slide(notes=notes)
        self.play(Indicate(btn, color=GREEN, scale_factor=1.12), run_time=0.35)
        if flows:
            for k, (label, pick) in enumerate(flows):
                if k:
                    self.next_slide(notes=answer_notes or notes)
                    self.play(*[FadeOut(m) for m in marks], *self.undim(code), run_time=0.3)
                marks = self.flow(code, pick(steps) if pick else steps, label=label)
        self.play(Create(out[0]), FadeIn(out[1]),
                  LaggedStart(*[FadeIn(r, shift=RIGHT * 0.12) for r in out[2]], lag_ratio=0.25),
                  run_time=min(0.5 + 0.15 * len(out[2]), 1.4))
        if card is not None:
            if self._card_text(before) != self._card_text(card):
                self.play(FadeOut(before.rows), FadeOut(before.body), FadeIn(card.body), FadeOut(before[1]),
                          FadeIn(card[1]), run_time=0.35)
                self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in card.rows], lag_ratio=0.2),
                          run_time=min(0.4 + 0.15 * len(card.rows), 1.2))
            else:
                self.remove(before)
                self.add(card)
            vis = card if vis is None else vis
        if after is not None and vis is not None:
            anims = after(vis)
            if anims:
                self.play(*anims, run_time=0.8)
        return code, out, vis

    @staticmethod
    def _card_text(card):
        return card.text

    def iterations(self, first_line):
        """Step filters that cut a loop's trace into its passes (a pass starts at first_line)."""
        def make(k):
            def pick(steps):
                passes, cur = [], None
                for st in steps:
                    if st[0] == first_line:
                        cur = []
                        passes.append(cur)
                    if cur is not None:
                        cur.append(st)
                return passes[k]
            return pick
        return make

    def badge(self, text, color, size=20):
        t = Text(text, font=MONO, font_size=size, color=color, weight="BOLD")
        r = RoundedRectangle(corner_radius=0.1, width=t.width + 0.3, height=t.height + 0.22,
                             fill_color=color, fill_opacity=0.15, stroke_color=color, stroke_width=2)
        t.move_to(r)
        return VGroup(r, t)

    def block(self, title, lines, color, width=3.6, size=20):
        """A labelled box standing for a block of code (try, except, ...) or a stack frame."""
        head = Text(title, font=MONO, font_size=size, color=color, weight="BOLD")
        body = VGroup(*[Text(l, font=MONO, font_size=size - 3, color=INK) for l in lines])
        if len(body):
            body.arrange(DOWN, aligned_edge=LEFT, buff=0.1)
            content = VGroup(head, body).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
        else:
            content = VGroup(head)
        box = RoundedRectangle(corner_radius=0.12, width=max(width, content.width + 0.4),
                               height=content.height + 0.36, fill_color=PANEL, fill_opacity=1,
                               stroke_color=color, stroke_width=2.2)
        content.move_to(box.get_left() + RIGHT * 0.2, aligned_edge=LEFT)
        g = VGroup(box, content)
        g.box = box
        return g

    # ---------------------------------------------------------------- DataFrame grid
    def df_grid(self, df, size=20, index_name="", fmt=None, colw=None):
        """Draw a DataFrame as a table. grid.cell[(r, c)]: r=-1 header row, c=-1 index column."""
        fmt = fmt or (lambda v: f"{v:g}" if isinstance(v, float) else str(v))
        cols = list(df.columns)
        texts = {}
        texts[(-1, -1)] = Text(index_name or " ", font=MONO, font_size=size, color=MUTED)
        for c, name in enumerate(cols):
            texts[(-1, c)] = Text(str(name), font=MONO, font_size=size, color=BLUE, weight="BOLD")
        for r, (lab, row) in enumerate(df.iterrows()):
            texts[(r, -1)] = Text(str(lab), font=MONO, font_size=size, color=MUTED)
            for c, name in enumerate(cols):
                texts[(r, c)] = Text(fmt(row[name]), font=MONO, font_size=size, color=INK)
        nr = len(df)
        widths = {c: max(texts[(r, c)].width for r in range(-1, nr)) + 0.4 for c in range(-1, len(cols))}
        if colw:
            widths.update(colw)
        h = texts[(-1, 0)].height + 0.34 if cols else 0.5
        h = max(h, 0.46)
        grid = VGroup()
        grid.cell = {}
        grid.rect = {}
        x0 = 0.0
        xs = {}
        for c in range(-1, len(cols)):
            xs[c] = x0 + widths[c] / 2
            x0 += widths[c]
        for r in range(-1, nr):
            for c in range(-1, len(cols)):
                rect = Rectangle(width=widths[c], height=h, stroke_color=BORDER, stroke_width=1.2,
                                 fill_color=PANEL if (r == -1 or c == -1) else OUT_BG, fill_opacity=1)
                rect.move_to([xs[c], -(r + 1) * h, 0])
                t = texts[(r, c)]
                t.move_to(rect)
                if c >= 0 and r >= 0 and not isinstance(df.iloc[r, c], str):
                    t.align_to(rect, RIGHT).shift(LEFT * 0.2)
                grid.rect[(r, c)] = rect
                grid.cell[(r, c)] = VGroup(rect, t)
                grid.add(grid.cell[(r, c)])
        grid.nr, grid.nc = nr, len(cols)
        grid.cols = cols
        grid.labels = list(df.index)
        return grid

    def grid_col(self, grid, c, rows=True):
        return VGroup(*[grid.rect[(r, c)] for r in range(-1 if not rows else 0, grid.nr)])

    def grid_row(self, grid, r):
        return VGroup(*[grid.rect[(r, c)] for c in range(-1, grid.nc)])

    def hl(self, group, color, buff=0.03):
        return SurroundingRectangle(group, color=color, buff=buff, stroke_width=4)

    # ============================================================ the deck
    def construct(self):
        self.title_slides()
        self.s1_write()
        self.s2_read()
        self.s3_json()
        self.s4_try_except()
        self.s5_else_finally()
        self.class_break()
        self.s6_traceback()
        self.s7_csv()
        self.s8_pandas()
        self.s9_select()
        self.s10_loader()
        self.recap()

    def title_slides(self):
        t9 = Text("T9", font=MONO, font_size=110, color=ACCENT, weight="BOLD")
        ttl = Text("Files and Exceptions", font=SANS, font_size=46, color=INK, weight="SEMIBOLD")
        sub = Text("CHE-226  Programming and Data Science", font=SANS, font_size=24, color=MUTED)
        ed = Text("Concept explainer", font=MONO, font_size=22, color=GREEN)
        VGroup(t9, ttl, sub, ed).arrange(DOWN, buff=0.35).shift(UP * 0.3)
        self.play(FadeIn(t9, shift=DOWN * 0.3), FadeIn(ttl), run_time=0.8)
        self.play(FadeIn(sub), FadeIn(ed, shift=UP * 0.2), run_time=0.5)

        self.next_slide(notes="Learning objective: save and load process data as text, JSON, and CSV files, "
                              "handle errors with try, except, else, and finally instead of crashing, read a "
                              "traceback, and load a CSV into a pandas DataFrame to select, filter, and "
                              "summarize it. Teaches KA-01. Spans two class meetings.")
        self.clear_body()
        head = Text("Learning objective", font=MONO, font_size=18, color=ACCENT, weight="BOLD")
        body = VGroup(*[self.note(s, size=26) for s in [
            "Save and load process data as text, JSON, and CSV files.",
            f"Handle errors with {mono('try')}, {mono('except')}, {mono('else')}, {mono('finally')} "
            "instead of crashing.",
            "Read a traceback from the bottom up.",
            "Load a CSV into a pandas DataFrame, then select,",
            "filter, and summarize it.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        how = VGroup(*[self.note(s, size=22, color=MUTED) for s in [
            "Each idea gets a picture: the file on disk, the lines that run,",
            "or the table. Then a short piece of code: click to <b>run it for real</b>.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        VGroup(head, body, how).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(ORIGIN)
        if body.width > BODY_W:
            VGroup(head, body, how).scale_to_fit_width(BODY_W)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(b, shift=RIGHT * 0.2) for b in body],
                                            lag_ratio=0.25), run_time=1.0)
        self.play(FadeIn(how), run_time=0.4)

        self.agenda("Agenda: This Class", [
            "1.  Writing a text file",
            "2.  Reading a text file",
            "3.  Saving structured data with JSON",
            "4.  Handling exceptions: try and except",
            "5.  else, finally, and raising your own exceptions",
        ])

    # ------------------------------------------------------------ 1
    def s1_write(self):
        self.section("1", "Writing a Text File")
        self.concept([
            f"{mono('open(name, \"w\")')} opens a file for writing; {mono('write')} adds text.",
            f"{mono('write')} does <b>not</b> add a newline: write {mono(chr(92) + 'n')} yourself.",
            f"The {mono('with')} statement closes the file when the block ends,",
            "even if an error occurs.",
        ], notes="Files outlive the program, which is the whole point: data survive after the kernel stops. "
                 "The with statement is a context manager: it guarantees the file is closed, which flushes "
                 "buffered data to disk; a file left open may be incomplete.")

        # the three modes, pictured
        self.visual_slide(notes="Modes: 'r' read (the default), 'w' write (creates the file or empties an "
                                "existing one), 'a' append (adds to the end), and a 'b' suffix for binary data.")
        before = "08:00,350.2\n08:15,351.9\n"
        cols = VGroup()
        for mode, colr, desc in [("r", BLUE, "read, the default"), ("w", RED, "write: empties it first"),
                                 ("a", GREEN, "append: adds to the end")]:
            card = self.file_card("log.txt", before, width=3.0, size=17)
            m = Text(f'"{mode}"', font=MONO, font_size=34, color=colr, weight="BOLD")
            d = self.caption(desc, size=18)
            col = VGroup(m, d, card).arrange(DOWN, buff=0.25)
            col.card = card
            cols.add(col)
        cols.arrange(RIGHT, buff=0.35, aligned_edge=UP).move_to(UP * 0.7)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.15) for c in cols], lag_ratio=0.2), run_time=0.9)
        # r: a cursor walks down
        rc = cols[0].card
        cur = self.cursor(rc, 0)
        self.play(FadeIn(cur), run_time=0.3)
        self.play(cur.animate.move_to(self.cursor_pos(rc, 1)), run_time=0.4)
        self.play(cur.animate.move_to(self.cursor_pos(rc, 2)), run_time=0.4)
        # w: wipe then new line
        wc = cols[1].card
        self.play(*[r.animate.set_color(RED).set_opacity(0.0) for r in wc.rows], run_time=0.6)
        new_w = Text("08:45,356.1", font=MONO, font_size=17, color=INK).move_to(wc.rows[0], aligned_edge=LEFT)
        self.play(FadeIn(new_w, shift=RIGHT * 0.1), run_time=0.4)
        # a: added below
        ac = cols[2].card
        new_a = Text("08:45,356.1", font=MONO, font_size=17, color=GREEN)
        new_a.next_to(ac.rows[-1], DOWN, buff=0.14, aligned_edge=LEFT)
        grow = ac.body.copy().stretch_to_fit_height(ac.body.height + 0.35).align_to(ac.body, UP)
        self.play(Transform(ac.body, grow), run_time=0.3)
        self.play(FadeIn(new_a, shift=RIGHT * 0.1), run_time=0.4)
        warn = self.note(f'{mono(chr(34) + "w" + chr(34), RED)} on an existing file throws its contents away. '
                         f'Use {mono(chr(34) + "a" + chr(34), GREEN)} to keep them.', size=24)
        warn.move_to(DOWN * 2.6)
        if warn.width > BODY_W:
            warn.scale_to_fit_width(BODY_W)
        self.play(FadeIn(warn), run_time=0.4)

        card = lambda: self.file_card("reactor_log.txt")  # noqa: E731
        self.chunk('''
            readings = [("08:00", 350.2), ("08:15", 351.9), ("08:30", 355.0)]
            print(len(readings), readings[0])
        ''', notes="Three timed temperature readings as (time, kelvin) tuples, the data we will save.")
        self.chunk('''
            with open("reactor_log.txt", "w") as f:
                f.write("time,T_K\\n")          # header line
            print(f.closed)
        ''', side=card, notes="After the with block, the file is closed (f.closed is True) and its "
                              "contents are on disk. The card is read back from the real file. "
                              "Note the newline we wrote ourselves.")
        self.chunk('''
            with open("reactor_log.txt", "w") as f:
                f.write("time,T_K\\n")
                for time, T in readings:
                    f.write(f"{time},{T}\\n")
            print("saved")
        ''', side=card, notes="The notebook's full cell. Opening with 'w' again starts the file afresh, so "
                              "the header is written once. One f-string per reading, each ending in a newline. "
                              "The file appears in the notebook's working folder.")

        self.visual_slide(notes="write takes exactly one string and returns the number of characters written. "
                                "Without the newline, everything runs together on one line.")
        good = self.file_card("with \\n", "time,T_K\n08:00,350.2\n08:15,351.9\n", width=3.6, size=20)
        bad = self.file_card("without \\n", "time,T_K08:00,350.208:15,351.9", width=3.6, size=20)
        cg = self.caption(mono('f.write(f"{time},{T}\\n")', GREEN), size=20)
        cb = self.caption(mono('f.write(f"{time},{T}")', RED), size=20)
        left = VGroup(cg, good).arrange(DOWN, buff=0.3)
        right = VGroup(cb, bad).arrange(DOWN, buff=0.3)
        VGroup(left, right).arrange(RIGHT, buff=0.6, aligned_edge=UP).move_to(UP * 0.6)
        self.play(FadeIn(left), run_time=0.5)
        self.play(FadeIn(right), run_time=0.5)
        self.play(Create(self.hl(bad.rows, RED, buff=0.08)), run_time=0.4)

        self.chunk('''
            with open("scratch_log.txt", "w") as f:
                f.write("08:00,350.2\\n08:15,351.9\\n")
            with open("scratch_log.txt", "w") as f:
                f.write("08:45,356.1\\n")
            print(open("scratch_log.txt").read())
        ''', kind="cold", prompt="Two readings are written, then the same file is opened with "
                                 + mono('"w"') + " again.\nWhat is in the file afterwards? How would you keep all three?",
            answer_notes="Answer: only 08:45,356.1. Opening with 'w' truncates the file to empty before "
                         "writing, so the first two readings are lost. To keep them, open the second time "
                         "with 'a' (append). A classic way to destroy a day of logged data.")

        self.visual_slide(notes="What happened on disk: the second open with 'w' emptied the file before writing.")
        c1 = self.file_card("after 1st open", "08:00,350.2\n08:15,351.9\n", width=3.2, size=20)
        c2 = self.file_card("2nd open, \"w\" empties it", "", width=3.2, size=20)
        c3 = self.file_card("after 2nd write", self.disk("scratch_log.txt"), width=3.2, size=20)
        row = VGroup(c1, c2, c3).arrange(RIGHT, buff=0.55, aligned_edge=UP).move_to(UP * 0.8)
        if row.width > BODY_W:
            row.scale_to_fit_width(BODY_W)
        arrs = VGroup(Arrow(c1.get_right(), c2.get_left(), color=RED, buff=0.08),
                      Arrow(c2.get_right(), c3.get_left(), color=MUTED, buff=0.08))
        self.play(FadeIn(c1), run_time=0.4)
        self.play(Create(arrs[0]), FadeIn(c2), run_time=0.5)
        self.play(Create(arrs[1]), FadeIn(c3), run_time=0.5)
        lost = self.note("two readings lost", size=24, color=RED).next_to(c1, DOWN, buff=0.3)
        self.play(*[r.animate.set_opacity(0.3) for r in c1.rows], FadeIn(lost), run_time=0.5)
        self.chunk('''
            with open("scratch_log.txt", "a") as f:
                f.write("09:00,357.4\\n")
            print(open("scratch_log.txt").read())
        ''', side=lambda: self.file_card("scratch_log.txt"),
            notes="The fix: append mode keeps what is there and adds to the end.")

    # ------------------------------------------------------------ 2
    def s2_read(self):
        self.section("2", "Reading a Text File")
        self.concept([
            f"Opened with {mono('\"r\"')} (the default), a file can be looped over line by line.",
            "Each line is a string that ends in a newline,",
            f"so {mono('strip')} it, {mono('split')} it, and convert the numbers.",
            "The file object remembers <b>where it is</b>: a read cursor.",
        ], notes="Iterating over the file object reads one line at a time, so even a file larger than "
                 "memory can be processed.")

        card = lambda: self.file_card("reactor_log.txt", width=2.6, size=17)  # noqa: E731

        self.chunk('''
            f = open("reactor_log.txt")      # "r" by default
            header = f.readline()            # one line
            print(repr(header))
        ''', side=card, after=self.cursor_step(0, 1),
            notes="readline returns one line including its newline (repr shows the \\n) and moves the cursor "
                  "to the start of the next line.")
        self.chunk('''
            print(repr(f.readline()))        # next line
            f.close()
        ''', side=card, after=self.cursor_step(1, 2),
            notes="The next readline continues from where the last one stopped. Without with, close the "
                  "file yourself.")

        # one line -> numbers, with T8's character boxes
        self.visual_slide(notes="The same strip and split from T8, applied to each line of the file.")
        ln = "08:00,350.2\n"
        b = self.boxes(ln, size=0.55, font_size=26).move_to(UP * 2.0)
        cap = self.caption(f"one line from the file: {mono(repr(ln))}", size=20).next_to(b, UP, buff=0.2)
        self.play(FadeIn(b), FadeIn(cap), run_time=0.5)
        self.play(b[-1][0].animate.set_stroke(RED, 4), run_time=0.3)
        b2 = self.boxes(ln.strip(), size=0.55, font_size=26).move_to(UP * 0.5)
        c2 = self.caption(mono(".strip()") + "  newline gone", size=20).next_to(b2, DOWN, buff=0.45)
        self.play(TransformFromCopy(VGroup(*b[:-1]), b2), FadeIn(c2), run_time=0.6)
        self.play(*self.tint(b2, 0, 5, BLUE, 0.3), *self.tint(b2, 6, 11, GREEN, 0.3),
                  b2[5][0].animate.set_fill(ACCENT, 0.5).set_stroke(ACCENT, 3), run_time=0.5)
        res = self.note(f"{mono(repr('08:00'), BLUE)}   and   {mono('float(' + repr('350.2') + ')', GREEN)} "
                        f"→ {mono('350.2', GREEN)}", size=26).move_to(DOWN * 1.1)
        c3 = self.caption(mono('time, T = line.strip().split(",")'), size=22).next_to(res, DOWN, buff=0.3)
        self.play(FadeIn(res, shift=DOWN * 0.2), FadeIn(c3), run_time=0.6)

        def loop_after(v):
            anims = []
            cur = self.cursor(v, 0)
            self.play(FadeIn(cur), run_time=0.2)
            for k in range(1, v.n + 1):
                self.play(cur.animate.move_to(self.cursor_pos(v, k)),
                          *([v.rows[k - 1].animate.set_color(GREEN)] if k > 1 else
                            [v.rows[0].animate.set_color(MUTED)]), run_time=0.35)
            eof = Text("end", font=MONO, font_size=14, color=ACCENT).next_to(cur, RIGHT, buff=0.08)
            anims.append(FadeIn(eof))
            return anims

        self.chunk('''
            temps = []
            with open("reactor_log.txt") as f:
                header = f.readline()
                for line in f:
                    time, T = line.strip().split(",")
                    temps.append(float(T))
            print(header.strip(), temps)
        ''', side=card, after=loop_after,
            notes="The notebook's cell. readline advances past the header, and the for loop continues from "
                  "there, one line per pass. At the end the cursor sits at the end of the file.")
        self.chunk('''
            with open("reactor_log.txt") as f:
                print(f.readlines())                    # all lines, as a list
        ''', notes="f.read() returns the whole file as one string and f.readlines() a list of lines; both "
                   "load everything at once. Looping over f reads one line at a time.")

        def bug_after(v):
            cur = self.cursor(v, 1)
            self.play(FadeIn(cur), run_time=0.2)
            self.play(cur.animate.move_to(self.cursor_pos(v, v.n)),
                      *[r.animate.set_color(GREEN) for r in v.rows[1:]], run_time=0.8)
            stuck = Text("2nd pass starts here: nothing left", font=SANS, font_size=16, color=RED)
            stuck.next_to(v.body, DOWN, buff=0.12)
            return [Indicate(cur, color=RED), FadeIn(stuck)]

        self.chunk('''
            with open("reactor_log.txt") as f:
                f.readline()
                vals = [float(ln.split(",")[1]) for ln in f]
                print(f"mean = {sum(vals) / len(vals):.1f} K")
                n = sum(1 for ln in f)
                print(f"{n} readings")
        ''', kind="bug", prompt="It should print the mean, then the number of readings. Why is the count wrong?",
            answer_notes="Answer: prints 0 readings. The comprehension already consumed the file, so the "
                         "second pass over f starts at the end and finds nothing. Fix: use len(vals), or "
                         "f.seek(0) and skip the header again.")

        self.visual_slide(notes="Why: the file object keeps one read position. The comprehension moved it to the "
                                "end, and the second loop starts from there.")
        v = self.file_card("reactor_log.txt", width=3.4, size=24).move_to(UP * 0.9)
        lab1 = self.caption(mono("f.readline()") + "  skips the header", size=22)
        lab2 = self.caption(mono("[... for ln in f]") + "  reads every line, cursor at the end", size=22)
        lab3 = self.caption(mono("sum(1 for ln in f)") + "  starts at the end: 0 lines", size=22)
        labs = VGroup(lab1, lab2, lab3).arrange(DOWN, aligned_edge=LEFT, buff=0.2).next_to(v, DOWN, buff=0.7)
        self.play(FadeIn(v), run_time=0.4)
        cur = self.cursor(v, 0)
        self.play(FadeIn(cur), run_time=0.2)
        self.play(cur.animate.move_to(self.cursor_pos(v, 1)), v.rows[0].animate.set_color(MUTED),
                  FadeIn(lab1), run_time=0.5)
        self.remove(cur)  # bug_after draws its own cursor at the same spot
        self.play(*bug_after(v), FadeIn(lab2), run_time=1.0)
        self.play(FadeIn(lab3), run_time=0.4)
        self.chunk('''
            print(f"{len(vals)} readings")             # the list already knows
        ''', notes="The simplest fix. f.seek(0) would also rewind the cursor to the start of the file. "
                   "Updating a file in place is awkward; write a modified copy and os.replace the original.")

    # ------------------------------------------------------------ 3
    def s3_json(self):
        self.section("3", "Saving Structured Data with JSON")
        self.concept([
            "JSON stores dictionaries and lists as readable text.",
            f"{mono('json.dump')} writes an object to a file; {mono('json.load')} reads it back.",
            f"{mono('dumps')} and {mono('loads')} (with an <b>s</b>) work with strings instead.",
            f"{mono('indent=2')} pretty-prints it.",
        ], notes="Serialization means turning an in-memory object into a sequence of characters or bytes "
                 "that can be saved or sent; deserialization rebuilds it. JSON supports dictionaries with "
                 "string keys, lists, strings, numbers, True/False, and None.")

        # dict <-> text, pictured
        self.visual_slide(notes="JSON is language-neutral and human-readable: the standard format for web APIs "
                                "and configuration files. The T6 flowsheet saves directly as JSON.")
        inner = VGroup(self.badge('"water": 0.7', GREEN, 18), self.badge('"ethanol": 0.3', GREEN, 18))
        inner.arrange(DOWN, buff=0.12, aligned_edge=LEFT)
        rows = VGroup(self.badge('"name": "S1"', BLUE, 18), self.badge('"flow_kg_h": 100.0', BLUE, 18),
                      VGroup(self.badge('"w":', PURPLE, 18), inner).arrange(RIGHT, buff=0.15, aligned_edge=UP))
        rows.arrange(DOWN, buff=0.15, aligned_edge=LEFT)
        box = SurroundingRectangle(rows, color=BORDER, buff=0.22, corner_radius=0.12, stroke_width=2)
        lab = Text("stream  (a dict in memory)", font=SANS, font_size=18, color=MUTED).next_to(box, UP, buff=0.12)
        mem = VGroup(box, rows, lab)
        import json as _json
        stream = {"name": "S1", "flow_kg_h": 100.0, "w": {"water": 0.7, "ethanol": 0.3}}
        txt = self.file_card("stream_S1.json", _json.dumps(stream, indent=2) + "\n", width=3.6, size=16,
                             show_nl=False, title="stream_S1.json  (indent=2)")
        g = VGroup(mem, txt).arrange(RIGHT, buff=1.6).move_to(UP * 0.4)
        a1 = Arrow(mem.get_right() + UP * 0.4, txt.get_left() + UP * 0.4, color=ACCENT, buff=0.15)
        a2 = Arrow(txt.get_left() + DOWN * 0.4, mem.get_right() + DOWN * 0.4, color=BLUE, buff=0.15)
        l1 = Text("json.dump", font=MONO, font_size=18, color=ACCENT).next_to(a1, UP, buff=0.08)
        l2 = Text("json.load", font=MONO, font_size=18, color=BLUE).next_to(a2, DOWN, buff=0.08)
        self.play(FadeIn(mem), run_time=0.5)
        self.play(Create(a1), FadeIn(l1), run_time=0.5)
        self.play(FadeIn(txt, shift=RIGHT * 0.2), run_time=0.6)
        self.play(Create(a2), FadeIn(l2), run_time=0.5)
        cap = self.caption("serialize: object → text          deserialize: text → object", size=22)
        cap.move_to(DOWN * 2.7)
        self.play(FadeIn(cap), run_time=0.3)

        self.chunk('''
            import json
            stream = {"name": "S1", "flow_kg_h": 100.0,
                      "w": {"water": 0.7, "ethanol": 0.3}}
            print(json.dumps(stream))                  # dumps -> a string
        ''', notes="dumps gives the JSON text as a string. Note the double quotes: JSON always uses them.")
        self.chunk('''
            with open("stream_S1.json", "w") as f:
                json.dump(stream, f)                    # serialize to the file
            print(open("stream_S1.json").read())
        ''',            notes="dump writes the same text into a file. Any editor can open it.")
        self.chunk('''
            with open("stream_S1.json") as f:
                back = json.load(f)                     # deserialize
            print(back["w"]["ethanol"], back == stream)
        ''', notes="load rebuilds the dictionary, nested dict included; it compares equal to the original.")
        self.chunk('''
            print(json.dumps(stream, indent=2))
        ''', notes="indent pretty-prints: one key per line, nested levels indented.")

        # pickle warning
        self.visual_slide(notes="Python's pickle module serializes almost any object, but loading a pickle can "
                                "execute arbitrary code, so never unpickle data from a source you do not trust; "
                                "prefer JSON for data exchange.")
        j = self.block("json", ["dicts, lists, str, numbers,", "True/False, None", "readable text, any language",
                                "safe to load"], GREEN, width=4.2)
        p = self.block("pickle", ["almost any Python object", "binary, Python only",
                                  "loading can run code", "never unpickle untrusted data"], RED, width=4.2)
        VGroup(j, p).arrange(RIGHT, buff=0.5).move_to(UP * 0.3)
        self.play(FadeIn(j, shift=UP * 0.1), run_time=0.4)
        self.play(FadeIn(p, shift=UP * 0.1), run_time=0.4)
        self.play(Indicate(p[1][1][3], color=RED), run_time=0.6)

        def round_vis():
            rows = VGroup()
            for a, b in [("(300, 400)", "[300, 400]"), ("1", "'1'")]:
                ta = Text(a, font=MONO, font_size=24, color=INK)
                arr = Text("→", font=MONO, font_size=24, color=MUTED)
                tb = Text(b, font=MONO, font_size=24, color=RED)
                rows.add(VGroup(ta, arr, tb).arrange(RIGHT, buff=0.3))
            rows.arrange(DOWN, buff=0.2, aligned_edge=LEFT)
            cap = VGroup(Text("tuple becomes list", font=SANS, font_size=18, color=MUTED),
                         Text("int key becomes str", font=SANS, font_size=18, color=MUTED))
            for c, r in zip(cap, rows):
                c.next_to(r, RIGHT, buff=0.5)
            g = VGroup(rows, cap)
            g.set_opacity(0)
            return g

        self.chunk('''
            data = {"T_range_K": (300, 400), 1: "one"}
            print(json.loads(json.dumps(data)))
        ''', kind="predict", prompt="A dictionary goes through a JSON round trip. What comes back?",
            visual=round_vis, after=lambda v: [v.animate.set_opacity(1)],
            answer_notes="Answer: {'T_range_K': [300, 400], '1': 'one'}. JSON has no tuple type, so the tuple "
                         "returns as a list, and JSON keys must be strings, so the integer key 1 comes back as "
                         "'1'. The round trip is not always exact.")

    # ------------------------------------------------------------ 4
    def s4_try_except(self):
        self.section("4", "Handling Exceptions: try and except")
        self.concept([
            f"An <b>exception</b> is a runtime error such as {mono('ZeroDivisionError')} or {mono('ValueError')}.",
            "Uncaught, it stops the program on the spot.",
            f"Code in a {mono('try')} block that raises one jumps to the matching",
            f"{mono('except')} block instead of crashing.",
        ], notes="Without try, the first error ends the program and prints a traceback.")

        self.chunk('''
            print(2.0 / 0.0)
        ''', notes="Dividing by zero raises ZeroDivisionError. Uncaught, it stops the cell.")
        self.chunk('''
            print(float("abc"))
        ''', notes="Converting text that is not a number raises ValueError. The last line of the error names "
                   "the type and gives a message.")

        # the jump, pictured
        self.visual_slide(notes="With try, control jumps to the first except clause whose type matches and then "
                                "continues after the try statement; the rest of the try block is skipped.")
        t = self.block("try:", ["x = n_A / n_total", "print(x)"], BLUE, width=4.0)
        e = self.block("except ZeroDivisionError:", ['print("Total moles is zero")'], ACCENT, width=4.0)
        nxt = self.block("next statement", [], MUTED, width=4.0)
        col = VGroup(t, e, nxt).arrange(DOWN, buff=0.45).move_to(LEFT * 1.6 + UP * 0.2)
        self.play(FadeIn(col), run_time=0.5)
        ok = self.badge("n_total = 5", GREEN, 18)
        bad = self.badge("n_total = 0", RED, 18)
        VGroup(ok, bad).arrange(DOWN, buff=1.6).next_to(col, RIGHT, buff=0.9)
        # normal path
        p1 = VGroup(
            Arrow(t.get_right() + UP * 0.2, nxt.get_right() + UP * 0.1, color=GREEN, buff=0.05,
                  path_arc=-1.2, stroke_width=4),
        )
        self.play(FadeIn(ok), run_time=0.3)
        self.play(t.box.animate.set_fill(GREEN, 0.2), run_time=0.3)
        self.play(Create(p1), e.animate.set_opacity(0.3), run_time=0.7)
        self.play(nxt.box.animate.set_fill(GREEN, 0.2), run_time=0.3)
        # error path
        self.next_slide(notes="Now with n_total = 0: the division raises, print(x) is skipped, and control "
                              "jumps to except.")
        self.play(FadeOut(p1), FadeOut(ok), e.animate.set_opacity(1), t.box.animate.set_fill(PANEL, 1),
                  nxt.box.animate.set_fill(PANEL, 1), run_time=0.3)
        self.play(FadeIn(bad), run_time=0.3)
        boom = t[1][1][0]
        self.play(boom.animate.set_color(RED), Indicate(boom, color=RED), run_time=0.5)
        self.play(t[1][1][1].animate.set_opacity(0.3), run_time=0.3)
        j = CurvedArrow(t.box.get_left() + DOWN * 0.1, e.box.get_left() + UP * 0.1, color=RED, angle=1.5)
        self.play(Create(j), run_time=0.5)
        self.play(e.box.animate.set_fill(ACCENT, 0.2), run_time=0.3)
        j2 = Arrow(e.box.get_bottom(), nxt.box.get_top(), color=GREEN, buff=0.05)
        self.play(Create(j2), nxt.box.animate.set_fill(GREEN, 0.2), run_time=0.5)
        cap = self.caption("the rest of try is skipped; the program goes on", size=22).move_to(DOWN * 2.8)
        self.play(FadeIn(cap), run_time=0.3)

        mf = '''
            def mole_fraction(n_A, n_total):
                try:
                    return n_A / n_total
                except ZeroDivisionError:
                    print("Total moles is zero; returning None")
                    return None

            print(mole_fraction({a}))
        '''
        self.chunk(mf.format(a="2.0, 5.0"), flows=[("n_total = 5.0", None)],
                   notes="On click the lines that actually run light up in order, recorded from the real "
                         "run. Nothing fails, so the except block is skipped (dimmed).")
        self.chunk(mf.format(a="2.0, 0.0"), flows=[("n_total = 0.0", None)],
                   notes="Now the division raises (red), the return in try never finishes, and control jumps "
                         "to the matching except. The function returns None instead of crashing.")

        self.concept([
            "Catch <b>specific</b> exception types.",
            f"A bare {mono('except:')} also catches typos ({mono('NameError')}) and Ctrl-C, hiding real bugs.",
            f"Several types can share a clause: {mono('except (ValueError, TypeError):')}",
            f"{mono('except ValueError as e:')} gives you the message in {mono('e')}.",
            f"Keep the {mono('try')} block small: only the statement that might fail.",
        ], notes="To find out what a function can raise, check its documentation, or trigger the error "
                 "deliberately in a notebook.")
        self.chunk('''
            try:
                float("350,2")                          # comma, not a point
            except ValueError as e:
                print("Bad reading:", e)
        ''', flows=[(None, None)], notes="as e binds the exception object; printing it shows the message.")

        self.chunk('''
            for text in ["4", "0", "abc"]:
                try:
                    n_total = float(text)
                    print(f"x_A = {2.0 / n_total:.2f}")
                except ValueError:
                    print(f"'{text}' is not a number")
                except ZeroDivisionError:
                    print("Total cannot be zero")
        ''', kind="trace", prompt="Which message prints for the inputs " + mono('"4"') + ", " + mono('"0"') + ", and "
                                  + mono('"abc"') + "?",
            flows=[(f"text = {t!r}", self.iterations(1)(k)) for k, t in enumerate(["4", "0", "abc"])],
            code_size=22,
            answer_notes="Answer: x_A = 0.50, then Total cannot be zero, then 'abc' is not a number. "
                         "float('abc') raises ValueError before any division; float('0') succeeds and the "
                         "division raises ZeroDivisionError. The list stands in for three calls to input(). Click through: one pass per input.")

    # ------------------------------------------------------------ 5
    def s5_else_finally(self):
        self.section("5", "else, finally, and raise")
        self.concept([
            f"{mono('else')} runs only if {mono('try')} raised nothing.",
            f"{mono('finally')} <b>always</b> runs, error or not.",
            f"{mono('raise')} signals an error yourself when input breaks a physical rule.",
        ], notes="Raising an exception is how a function refuses bad input loudly instead of returning a "
                 "nonsense value.")

        self.chunk('''
            def to_kelvin(T_C):
                if T_C < -273.15:
                    raise ValueError(f"{T_C} C is below absolute zero")
                return T_C + 273.15
            print(to_kelvin(25.0))
        ''', flows=[("T_C = 25.0", None)], notes="Valid input: the check passes and the function returns.")
        self.chunk('''
            print(to_kelvin(-300.0))
        ''', notes="Impossible input: the function refuses loudly. Choose a fitting built-in type (ValueError for "
                   "a bad value, TypeError for a wrong type) and a message that says what was wrong. Good "
                   "candidates: negative absolute temperature, mass fraction above 1, negative flow.")

        # which blocks run, pictured
        self.visual_slide(notes="else holds code that should run only when the try succeeded, which keeps the "
                                "try block minimal. finally is for clean-up that must happen regardless; the with "
                                "statement is essentially a built-in try/finally for files.")
        names = ["try", "except", "else", "finally"]
        colors = [BLUE, ACCENT, GREEN, PURPLE]
        labels = VGroup(*[Text(n + ":", font=MONO, font_size=28, color=c, weight="BOLD")
                          for n, c in zip(names, colors)]).arrange(DOWN, buff=0.45, aligned_edge=LEFT)
        h1 = Text("error raised", font=SANS, font_size=22, color=RED)
        h2 = Text("no error", font=SANS, font_size=22, color=GREEN)
        labels.move_to(LEFT * 2.6 + DOWN * 0.1)
        h1.move_to([0.4, labels.get_top()[1] + 0.6, 0])
        h2.move_to([3.0, labels.get_top()[1] + 0.6, 0])
        self.play(FadeIn(labels), FadeIn(h1), FadeIn(h2), run_time=0.5)
        marks_err = ["runs until it fails", "runs", "skipped", "runs"]
        marks_ok = ["runs to the end", "skipped", "runs", "runs"]
        for x, marks in [(0.4, marks_err), (3.0, marks_ok)]:
            col = VGroup()
            for m, lab in zip(marks, labels):
                c = MUTED if m == "skipped" else INK
                t = Text(m, font=SANS, font_size=20, color=c, slant="ITALIC" if m == "skipped" else "NORMAL")
                t.move_to([x, lab.get_y(), 0])
                col.add(t)
            self.play(LaggedStart(*[FadeIn(t, shift=DOWN * 0.1) for t in col], lag_ratio=0.3), run_time=0.9)
        fin = SurroundingRectangle(VGroup(labels[3], h2.copy().set_y(labels[3].get_y())), color=PURPLE,
                                   buff=0.15, stroke_width=3)
        self.play(Create(fin), run_time=0.4)

        tke = '''
            try:
                T_K = to_kelvin({v})
                print("converted")
            except ValueError as e:
                print("Rejected:", e)
            else:
                print("T_K =", T_K)
            finally:
                print("check complete")
        '''
        self.chunk(tke.format(v="-300.0"), code_size=21, flows=[("T_C = -300.0", None)],
                   notes="The notebook's concept cell (with the print added). to_kelvin raises, so the rest of "
                         "try and the else block are skipped; except runs, then finally.")
        self.chunk(tke.format(v="25.0"), kind="predict", code_size=20,
                   prompt="Now the input is valid. In what order are the lines printed?",
                   flows=[("T_C = 25.0", None)],
                   answer_notes="Answer: converted, then T_K = 298.15, then check complete. No exception, so "
                                "except is skipped, else runs, and finally runs last. Compare with the previous "
                                "slide, where except ran and else was skipped, but finally still ran.")

    def class_break(self):
        self.next_slide(notes="Class break. Covered so far: writing and reading text files, JSON, try and except, "
                              "else, finally, and raise.")
        self.clear_body()
        self.drop_header()
        h = Text("Class Break", font=SANS, font_size=54, color=ACCENT, weight="SEMIBOLD")
        s = Text("Covered: writing and reading text files, JSON,\ntry and except, else, finally, and raise",
                 font=SANS, font_size=24, color=MUTED, line_spacing=1.2)
        VGroup(h, s).arrange(DOWN, buff=0.5)
        self.play(FadeIn(h), FadeIn(s), run_time=0.7)
        self.agenda("Agenda: Next Class", [
            "6.   Tracebacks and stack unwinding",
            "7.   The csv module",
            "8.   Loading a CSV into a pandas DataFrame",
            "9.   Selecting, filtering, and adding columns",
            "10. Putting it together: a robust data loader",
        ])

    # ------------------------------------------------------------ 6
    def frame_box(self, name, line, color=BLUE):
        return self.block(name, [line], color, width=5.6, size=20)

    def s6_traceback(self):
        self.section("6", "Tracebacks and Stack Unwinding")
        self.concept([
            "When an exception is not caught, Python <b>unwinds</b> the call stack",
            "and prints a <b>traceback</b>.",
            "Read it from the <b>bottom</b>: the last line names the error,",
            "the lines above show where it came from.",
        ], notes="If a function raises and does not catch the exception, the function's frame is removed from "
                 "the call stack (T4) and the exception passes to its caller, then the caller's caller, and so "
                 "on: stack unwinding.")

        src = '''
            def mass_fraction(m_i, m_total):
                return m_i / m_total

            def stream_report(masses):
                total = sum(masses)
                return [mass_fraction(m, total) for m in masses]

            print(stream_report([0.0, 0.0]))
        '''
        self.chunk(src, flows=[("masses = [0.0, 0.0]", None)],
                   notes="An empty stream: total is 0.0, so the first call to mass_fraction divides by zero. "
                         "Nothing catches it, so the error escapes every function. The full traceback is on "
                         "the next slides.")
        full, _, _ = run_traced(textwrap.dedent(src).strip("\n"), dict(), self.work, full_tb=True)

        # the stack, pictured
        self.visual_slide(notes="Each call pushes a frame on the call stack; each return pops it. An uncaught "
                                "exception pops frames one by one, looking for an except that matches.")
        frames = [("<module>", "print(stream_report([0.0, 0.0]))"),
                  ("stream_report(masses)", "return [mass_fraction(m, total) ...]"),
                  ("mass_fraction(m_i, m_total)", "return m_i / m_total")]
        boxes = VGroup(*[self.frame_box(n, l) for n, l in frames])
        base_y = -2.0
        title = Text("call stack", font=SANS, font_size=20, color=MUTED).move_to([-3.6, 2.9, 0])
        self.play(FadeIn(title), run_time=0.2)
        for k, b in enumerate(boxes):
            b.move_to([-1.2, base_y + k * 1.25, 0])
            self.play(FadeIn(b, shift=DOWN * 0.5), run_time=0.45)
        top = boxes[2]
        err = self.badge("ZeroDivisionError", RED, 20).next_to(top, RIGHT, buff=0.3)
        self.play(top.box.animate.set_stroke(RED).set_fill(RED, 0.15), FadeIn(err, scale=0.8), run_time=0.5)
        cap = self.caption("no except here: the frame is popped and the error moves down", size=20)
        cap.move_to(DOWN * 3.15)
        self.play(FadeIn(cap), run_time=0.3)
        for k in (2, 1, 0):
            self.play(err.animate.next_to(boxes[k], RIGHT, buff=0.3), run_time=0.35)
            self.play(boxes[k].box.animate.set_stroke(RED).set_fill(RED, 0.15), run_time=0.2)
            self.play(FadeOut(boxes[k], shift=UP * 0.4), run_time=0.35)
        end = self.note("stack empty: the program stops and prints the traceback", size=24, color=RED)
        end.move_to([0, base_y + 1.0, 0])
        self.play(err.animate.move_to([0, base_y + 2.0, 0]), FadeIn(end), run_time=0.5)

        # the real traceback, read bottom-up
        self.visual_slide(notes="The traceback lists every frame it passed through, outermost first. The bottom "
                                "line gives the type and message; the frame just above it is where the error was "
                                "raised; the frames above that show how execution got there.")
        rows = VGroup()
        for ln in full:
            s = ln.strip()
            col = INK
            if s.startswith("File") or s.startswith("Traceback"):
                col = MUTED
            elif s and set(s) <= set("^~"):
                col = RED
            if ln is full[-1]:
                col = RED
            rows.add(Text(ln if ln.strip() else " ", font=MONO, font_size=19, color=col))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        cw = Text("M", font=MONO, font_size=19).width
        for t, ln in zip(rows, full):
            lead = len(ln) - len(ln.lstrip(" "))
            if lead:
                t.shift(RIGHT * lead * cw)
        if rows.width > BODY_W - 3.0:
            rows.scale_to_fit_width(BODY_W - 3.0)
        panel = RoundedRectangle(corner_radius=0.12, width=rows.width + 0.6, height=rows.height + 0.5,
                                 fill_color=OUT_BG, fill_opacity=1, stroke_color=RED, stroke_width=1.8)
        rows.move_to(panel)
        tbg = VGroup(panel, rows).move_to([LEFT_X + 0.35, 0.2, 0], aligned_edge=LEFT)
        self.play(FadeIn(tbg), run_time=0.5)
        file_rows = [k for k, ln in enumerate(full) if ln.strip().startswith("File")]
        order = list(reversed(file_rows))
        tags = VGroup()
        last = rows[-1]
        step = Text("1  the error", font=SANS, font_size=18, color=RED)
        step.next_to(panel, RIGHT, buff=0.2).set_y(last.get_y())
        self.play(Create(self.hl(last, RED, buff=0.06)), FadeIn(step), run_time=0.5)
        tags.add(step)
        names = {"mass_fraction": "2  raised here", "stream_report": "3  called from",
                 "<module>": "4  started here"}
        for k in order:
            fn = full[k].rsplit(" in ", 1)[-1]
            t = Text(names.get(fn, fn), font=SANS, font_size=18, color=ACCENT)
            t.next_to(panel, RIGHT, buff=0.2).set_y(rows[k].get_y())
            self.play(Create(self.hl(VGroup(rows[k], rows[k + 1]), ACCENT, buff=0.05)), FadeIn(t),
                      run_time=0.5)
            tags.add(t)
        up = Arrow([LEFT_X + 0.1, panel.get_bottom()[1] + 0.2, 0], [LEFT_X + 0.1, panel.get_top()[1] - 0.2, 0],
                   color=MUTED, buff=0, stroke_width=3)
        self.play(Create(up), run_time=0.4)
        hint = self.caption("read it from the bottom up", size=20).next_to(tbg, DOWN, buff=0.25)
        self.play(FadeIn(hint), run_time=0.3)

        # cold call
        self.next_slide(notes="Which function actually raised the error, and where would you put the check that "
                              "prevents it?")
        self.clear_body()
        tag = Text("ACTIVITY · COLD CALL", font=MONO, font_size=16, color=ACCENT, weight="BOLD")
        q = self.note("Which function actually raised the error?\n"
                      "Where would you put the check that prevents it?", size=26)
        VGroup(tag, q).arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to([LEFT_X, self.top(), 0], aligned_edge=UL)
        st = VGroup(*[self.frame_box(n, l) for n, l in reversed(frames)]).arrange(DOWN, buff=0.2)
        st.move_to(DOWN * 0.6 + LEFT * 1.8)
        think = Text("Think, then click", font=SANS, font_size=20, color=MUTED, slant="ITALIC")
        think.next_to(st, DOWN, buff=0.3)
        self.play(FadeIn(tag), FadeIn(q), FadeIn(st), FadeIn(think), run_time=0.5)
        self.next_slide(notes="Answer: mass_fraction raised ZeroDivisionError (the last frame), called from the "
                              "comprehension inside stream_report, called from the top-level print. The best place "
                              "for a check is stream_report, right after computing total. The error surfaced in "
                              "one function but the cause is the data passed to another.")
        self.play(FadeOut(think), run_time=0.15)
        a1 = self.badge("raised here", RED, 18).next_to(st[0], RIGHT, buff=0.2)
        a2 = self.badge("check here: total == 0", GREEN, 18).next_to(st[1], RIGHT, buff=0.2)
        for a in (a1, a2):
            if a.get_right()[0] > FW / 2 - 0.2:
                a.shift(LEFT * (a.get_right()[0] - FW / 2 + 0.2))
        self.play(st[0].box.animate.set_stroke(RED), FadeIn(a1), run_time=0.4)
        self.play(st[1].box.animate.set_stroke(GREEN), FadeIn(a2), run_time=0.4)

        self.chunk('''
            def stream_report(masses):
                total = sum(masses)
                if total == 0:
                    raise ValueError("stream has no flow")
                return [mass_fraction(m, total) for m in masses]

            print(stream_report([0.0, 0.0]))
        ''', flows=[("masses = [0.0, 0.0]", None)],
            notes="The fix: reject the bad data where it enters, with a message that names the real problem. "
                  "Teach students to read tracebacks before asking for help.")

    # ------------------------------------------------------------ 7
    def s7_csv(self):
        self.section("7", "The csv Module")
        self.concept([
            "CSV (comma-separated values) is the common format for tables.",
            f"The {mono('csv')} module writes rows safely and reads each line back",
            "as a list of strings, handling <b>quoting</b> for you.",
            f"Open CSV files with {mono('newline=' + chr(34) * 2)}.",
        ], notes="Opening with newline='' is what the csv documentation asks for, to avoid blank lines between "
                 "rows on Windows.")
        self.chunk('''
            import csv
            rows = [["fuel", "HHV_MJ_kg"], ["Methane", 55.5],
                    ["Coal, bituminous", 30.0]]         # note the comma
            with open("fuels.csv", "w", newline="") as f:
                csv.writer(f).writerows(rows)
            print(open("fuels.csv").read())             # the raw text
        ''',            notes="csv.writer quotes a field that contains the delimiter, so 'Coal, bituminous' is written in "
                  "double quotes and will be read back as one field.")
        self.chunk('''
            with open("fuels.csv", newline="") as f:
                for row in csv.reader(f):
                    print(row)
        ''', notes="csv.reader returns every field as a string; numbers still need float.")

        line = '"Coal, bituminous",30.0'

        def split_vis():
            b = self.boxes(line, size=0.36, font_size=17, index=False)
            return b

        def split_after(v):
            anims = []
            cuts = [i for i, ch in enumerate(line) if ch == ","]
            for i in cuts:
                inside = i < line.index('"', 1)
                anims.append(v[i][0].animate.set_fill(RED if inside else ACCENT, 0.5).set_stroke(
                    RED if inside else ACCENT, 3))
            first = line.index(",")
            anims += self.tint(v, 0, first, RED, 0.2) + self.tint(v, first + 1, line.index('"', 1) + 1, RED, 0.2)
            return anims

        self.visual_slide(notes="A quoted field may contain the delimiter. csv reads the quotes as a wrapper; "
                                "split(',') does not know about quotes and cuts at every comma.")
        b1 = self.boxes(line, size=0.36, font_size=17, index=False).move_to(UP * 2.0)
        c1 = self.caption("one line of fuels.csv", size=20).next_to(b1, UP, buff=0.2)
        self.play(FadeIn(b1), FadeIn(c1), run_time=0.5)
        q2 = line.index('"', 1)
        b2 = b1.copy().move_to(UP * 0.4)
        l2 = self.note(mono('line.split(",")', RED) + "   cuts at every comma: 3 fields", size=22)
        l2.next_to(b2, DOWN, buff=0.25)
        self.play(TransformFromCopy(b1, b2), run_time=0.4)
        cuts = [i for i, ch in enumerate(line) if ch == ","]
        self.play(*[b2[i][0].animate.set_fill(RED, 0.5).set_stroke(RED, 3) for i in cuts], FadeIn(l2),
                  run_time=0.5)
        b3 = b1.copy().move_to(DOWN * 1.4)
        l3 = self.note(mono("csv.reader", GREEN) + "   quotes wrap a field: 2 fields", size=22)
        l3.next_to(b3, DOWN, buff=0.25)
        self.play(TransformFromCopy(b1, b3), run_time=0.4)
        self.play(*self.tint(b3, 0, q2 + 1, GREEN, 0.25), *self.tint(b3, q2 + 2, len(line), BLUE, 0.25),
                  b3[0][1].animate.set_opacity(0.35), b3[q2][1].animate.set_opacity(0.35),
                  b3[q2 + 1][0].animate.set_fill(ACCENT, 0.5).set_stroke(ACCENT, 3), FadeIn(l3), run_time=0.6)

        self.chunk('''
            with open("fuels.csv") as f:
                for line in f:
                    print(line.strip().split(","))
        ''', kind="bug", prompt="This reads the same file by hand, splitting on commas.\n"
                                "It runs, but one row comes out wrong. Which one, and why?",
            visual=split_vis, after=split_after,
            answer_notes="Answer: the coal row splits into three fields, ['\"Coal', ' bituminous\"', '30.0'], "
                         "because split does not understand quoting. The csv module exists precisely for this; "
                         "commas inside fields are common in names and addresses.")
        self.chunk('''
            with open("fuels.csv", newline="") as f:
                for row in csv.DictReader(f):           # header -> keys
                    print(row["fuel"], float(row["HHV_MJ_kg"]))
        ''', notes="csv.DictReader reads each row as a dictionary keyed by the header, which is often clearer. "
                   "For anything beyond small files, pandas reads CSVs in one call and converts numbers "
                   "automatically.")

    # ------------------------------------------------------------ 8
    def s8_pandas(self):
        self.section("8", "Loading a CSV into a pandas DataFrame")
        self.concept([
            f"pandas reads a whole CSV into a <b>DataFrame</b>:",
            "a table with labelled columns and a row index.",
            "Each column is a <b>Series</b>, a 1D NumPy array with labels.",
            f"{mono('head')}, {mono('shape')}, and {mono('describe')} give a first look.",
        ], notes="A DataFrame is essentially the T7 sensor table with names on the columns and rows, plus a "
                 "different type allowed in each column.")
        self.chunk('''
            import pandas as pd
            fuels = pd.DataFrame({
                "fuel": ["Hydrogen", "Methane", "Propane",
                         "Diesel", "Coal", "Wood (dry)"],
                "HHV_MJ_kg": [141.8, 55.5, 50.4, 45.6, 30.0, 19.0],
                "phase": ["gas", "gas", "gas",
                          "liquid", "solid", "solid"]})
            print(fuels.shape)
        ''', notes="A DataFrame from a dictionary of columns: six fuels, three columns. The fuel values are "
                   "approximate higher heating values, fine for illustration.")

        # anatomy
        self.visual_slide(notes="Columns have names; rows have an index (0 to 5 here, because none was given). "
                                "Each column can hold a different type. A single column is a Series.")
        df = self.ns["fuels"]
        g = self.df_grid(df, size=20).move_to(DOWN * 0.1 + LEFT * 0.6)
        self.play(LaggedStart(*[FadeIn(g.cell[(r, c)]) for r in range(-1, g.nr) for c in range(-1, g.nc)],
                              lag_ratio=0.01), run_time=0.9)
        hdr = VGroup(*[g.rect[(-1, c)] for c in range(g.nc)])
        lc = self.hl(hdr, BLUE)
        tc = Text("columns (labels)", font=SANS, font_size=18, color=BLUE).next_to(lc, UP, buff=0.1)
        self.play(Create(lc), FadeIn(tc), run_time=0.4)
        idx = VGroup(*[g.rect[(r, -1)] for r in range(g.nr)])
        li = self.hl(idx, MUTED)
        ti = Text("index", font=SANS, font_size=18, color=MUTED).next_to(li, LEFT, buff=0.12)
        self.play(Create(li), FadeIn(ti), run_time=0.4)
        col = self.grid_col(g, 1)
        ls = self.hl(col, GREEN)
        ts = Text('a Series:\nfuels["HHV_MJ_kg"]', font=MONO, font_size=16, color=GREEN, line_spacing=1.1)
        ts.next_to(g, RIGHT, buff=0.25).set_y(col.get_y())
        self.play(Create(ls), FadeIn(ts), run_time=0.5)
        row = self.grid_row(g, 0)
        lr = self.hl(row, ACCENT)
        tr = Text("a row", font=SANS, font_size=18, color=ACCENT).next_to(g, DOWN, buff=0.15)
        tr.next_to(lr, DOWN, buff=0.08)
        tr.move_to([g.get_left()[0] + tr.width / 2, g.get_bottom()[1] - 0.25, 0])
        self.play(Create(lr), FadeIn(tr), run_time=0.4)

        self.chunk('''
            fuels.to_csv("fuel_hhv.csv", index=False)
            print(open("fuel_hhv.csv").readline())
        ''', side=lambda: self.file_card("fuel_hhv.csv", width=3.0, size=17),
            notes="to_csv writes a DataFrame back to disk. index=False leaves out the 0 to 5 row labels.")
        self.chunk('''
            df = pd.read_csv("fuel_hhv.csv")                 # load it back
            print(df.head(3))
        ''', notes="read_csv infers numeric columns, handles quoting, and has options for separators, headers, "
                   "skipped rows, and missing values (empty fields become NaN). head shows the first rows.")
        self.chunk('''
            print(df.shape)
            print(df.dtypes)
        ''', notes="shape is (rows, columns). dtypes shows that read_csv turned the heating values into float64 "
                   "on its own; text columns are object (or str).")
        self.chunk('''
            print(df.describe())
        ''', notes="describe summarizes numeric columns: count, mean, std, min, quartiles, max.")
        self.chunk('''
            hhv = df["HHV_MJ_kg"]                            # one column: a Series
            print(f"{hhv.mean():.1f}", hhv.max())
        ''', notes="A Series supports the same vectorized arithmetic and methods as a NumPy array: mean, max, "
                   "idxmax.")

        self.visual_slide(notes="Sneak peek, T-16.03.01 Fuel Classification and Characterisation (KA-16).")
        tag = Text("SNEAK PEEK · T-16.03.01 Fuel Classification and Characterisation (KA-16)", font=MONO,
                   font_size=16, color=PURPLE, weight="BOLD")
        txt = VGroup(*[self.note(s, size=26) for s in [
            "A fuel's heating value is the energy released per kilogram burned.",
            "A DataFrame makes a fuel table easy to rank and compare.",
            "You will study fuels and combustion fully in energy engineering.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.25)
        if txt.width > BODY_W:
            txt.scale_to_fit_width(BODY_W)
        VGroup(tag, txt).arrange(DOWN, aligned_edge=LEFT, buff=0.4).move_to([LEFT_X, self.top() - 0.3, 0],
                                                                         aligned_edge=UL)
        self.play(FadeIn(tag), LaggedStart(*[FadeIn(t, shift=RIGHT * 0.2) for t in txt], lag_ratio=0.25),
                  run_time=0.9)
        bars = VGroup()
        vals = list(zip(df["fuel"], df["HHV_MJ_kg"]))
        for name, v in vals:
            lab = Text(name, font=SANS, font_size=18, color=INK)
            bar = Rectangle(width=v / 141.8 * 5.5, height=0.3, fill_color=ACCENT, fill_opacity=0.8,
                            stroke_width=0)
            num = Text(f"{v:g}", font=MONO, font_size=16, color=MUTED)
            bars.add(VGroup(lab, bar, num))
        for b in bars:
            b[0].move_to([-3.0, 0, 0], aligned_edge=RIGHT)
            b[1].move_to([-2.8, 0, 0], aligned_edge=LEFT)
            b[2].next_to(b[1], RIGHT, buff=0.1)
        bars.arrange(DOWN, buff=0.15)
        for b in bars:
            b[0].align_to(bars[0][0], RIGHT)
            b[1].align_to(bars[0][1], LEFT)
            b[2].next_to(b[1], RIGHT, buff=0.1)
        bars.move_to(DOWN * 1.5)
        unit = Text("HHV, MJ/kg (approximate)", font=SANS, font_size=16, color=MUTED).next_to(bars, DOWN, buff=0.15)
        self.play(LaggedStart(*[FadeIn(b, shift=RIGHT * 0.3) for b in bars], lag_ratio=0.1), FadeIn(unit),
                  run_time=1.0)

        self.chunk('''
            print(df["HHV_MJ_kg"].max())
            print(df.loc[df["HHV_MJ_kg"].idxmax(), "fuel"])
            print(df["phase"].value_counts()["gas"])
        ''', kind="predict", prompt="Which fuel has the highest heating value per kilogram,\nand what does this print?",
            answer_notes="Answer: 141.8, then Hydrogen, then 3. idxmax returns the row label of the maximum, and "
                         "loc[row, column] reads one cell. Per kilogram hydrogen wins by far, but per cubic meter "
                         "it is poor, which is why storage is its main problem.")

        self.visual_slide(notes="Where the answers come from in the table.")
        g = self.df_grid(df, size=20).move_to(UP * 0.3)
        self.play(FadeIn(g), run_time=0.5)
        hc = self.grid_col(g, 1)
        self.play(Create(self.hl(hc, BLUE)), run_time=0.4)
        mx = int(df["HHV_MJ_kg"].values.argmax())
        c1 = self.hl(g.rect[(mx, 1)], RED, buff=0.02)
        t1 = Text(".max() → 141.8", font=MONO, font_size=18, color=RED).next_to(g, RIGHT, buff=0.2)
        t1.set_y(g.rect[(mx, 1)].get_y())
        self.play(Create(c1), FadeIn(t1), run_time=0.4)
        lab = self.hl(g.rect[(mx, -1)], ACCENT, buff=0.02)
        t2 = Text(".idxmax() → 0", font=MONO, font_size=18, color=ACCENT).next_to(g, LEFT, buff=0.2)
        t2.set_y(g.rect[(mx, -1)].get_y())
        self.play(Create(lab), FadeIn(t2), run_time=0.4)
        cell = self.hl(g.rect[(mx, 0)], GREEN, buff=0.02)
        t3 = Text('.loc[0, "fuel"] → Hydrogen', font=MONO, font_size=18, color=GREEN)
        t3.next_to(g, DOWN, buff=0.3)
        self.play(Create(cell), FadeIn(t3), run_time=0.4)
        gas = [r for r in range(g.nr) if df["phase"].iloc[r] == "gas"]
        self.play(*[g.rect[(r, 2)].animate.set_fill(PURPLE, 0.3) for r in gas], run_time=0.4)
        t4 = Text('value_counts()["gas"] → 3', font=MONO, font_size=18, color=PURPLE).next_to(t3, DOWN, buff=0.15)
        self.play(FadeIn(t4), run_time=0.3)

    # ------------------------------------------------------------ 9
    def s9_select(self):
        self.section("9", "Selecting, Filtering, and Adding Columns")
        self.concept([
            f"{mono('df[\"col\"]')} selects a column; {mono('df.loc[rows, cols]')} selects by label.",
            "A boolean <b>mask</b> filters rows, just like NumPy.",
            "A new column is one vectorized assignment.",
            f'<span foreground="{MUTED}" size="small">Ties to T-07.02.02 McCabe-Thiele Method (KA-07)</span>',
        ], notes="loc selects by row and column label, iloc by integer position.")
        self.chunk('''
            # approximate K-values (y/x) on one tray, near 1 atm
            vle = pd.DataFrame({"K": [1.55, 0.63, 0.27]},
                               index=["benzene", "toluene", "p-xylene"])
            print(vle)
        ''', notes="This time the index is the component names, so rows can be selected by name. The K-values "
                   "are rough illustrative numbers.")
        self.chunk('''
            print(vle.loc["p-xylene", "K"])                    # one cell, by labels
        ''', notes="loc[row label, column label] reads one cell.")
        self.chunk('''
            vle["alpha"] = vle["K"] / vle.loc["p-xylene", "K"]   # new column
            print(vle.round(2))
        ''', notes="Assigning to a new column name adds it, computed element-wise for every row: each K divided "
                   "by the K of p-xylene. Relative volatility: the larger it is, the easier distillation separates "
                   "the pair.")

        # new column + mask, pictured
        self.visual_slide(notes="The new column is computed for every row at once. The mask is a column of "
                                "True/False; indexing with it keeps the True rows.")
        v = self.ns["vle"].round(2)
        g0 = self.df_grid(v[["K"]], size=22)
        g = self.df_grid(v, size=22)
        g.move_to(UP * 1.3 + LEFT * 1.2)
        g0.move_to(g, aligned_edge=LEFT)
        self.play(FadeIn(g0), run_time=0.4)
        newcol = VGroup(*[g.cell[(r, 1)] for r in range(-1, g.nr)])
        self.play(FadeIn(newcol, shift=LEFT * 0.4), run_time=0.6)
        f = Text('vle["K"] / 0.27', font=MONO, font_size=18, color=GREEN).next_to(newcol, RIGHT, buff=0.25)
        self.play(FadeIn(f), Create(self.hl(VGroup(*[g.rect[(r, 1)] for r in range(g.nr)]), GREEN)),
                  run_time=0.5)
        mask = (v["alpha"] > 2).tolist()
        mcells = VGroup()
        for r, m in enumerate(mask):
            t = Text(str(m), font=MONO, font_size=20, color=GREEN if m else RED)
            rect = Rectangle(width=1.2, height=g.rect[(r, 1)].height, stroke_color=BORDER, stroke_width=1.2,
                             fill_color=(GREEN if m else RED), fill_opacity=0.15)
            rect.move_to([g.get_right()[0] + 2.2, g.rect[(r, 1)].get_y(), 0])
            t.move_to(rect)
            mcells.add(VGroup(rect, t))
        mh = Text('alpha > 2', font=MONO, font_size=18, color=ACCENT).next_to(mcells, UP, buff=0.2)
        self.next_slide(notes="Now the mask: one True or False per row.")
        self.play(FadeOut(f), LaggedStart(*[FadeIn(c, shift=LEFT * 0.2) for c in mcells], lag_ratio=0.2),
                  FadeIn(mh), run_time=0.8)
        self.next_slide(notes="Indexing with the mask keeps the True rows only.")
        drop = [r for r, m in enumerate(mask) if not m]
        self.play(*[self.grid_row(g, r).animate.set_opacity(0.25) for r in drop],
                  *[g.cell[(r, c)][1].animate.set_opacity(0.25) for r in drop for c in range(-1, g.nc)],
                  *[mcells[r].animate.set_opacity(0.25) for r in drop], run_time=0.6)
        kept = [g.labels[r] for r, m in enumerate(mask) if m]
        res = self.note(mono('vle[vle["alpha"] > 2].index.tolist()') + "  →  " + mono(str(kept), GREEN), size=22)
        res.move_to(DOWN * 1.6)
        if res.width > BODY_W:
            res.scale_to_fit_width(BODY_W)
        self.play(FadeIn(res), run_time=0.4)

        self.chunk('''
            print(vle["alpha"] > 2)                            # the mask
        ''', notes="Comparing a column gives a boolean Series, the mask, labelled by the same index.")
        self.chunk('''
            print(vle[vle["alpha"] > 2].index.tolist())        # filter rows
        ''', notes="Exactly the NumPy pattern with labels attached.")
        self.chunk('''
            print(vle.sort_values("alpha").iloc[0].name)       # lowest alpha
        ''', notes="sort_values orders rows by a column; iloc[0] is the first row by position, and .name is its "
                   "index label.")

        self.visual_slide(notes="Sneak peek, T-07.02.02 McCabe-Thiele Method (KA-07).")
        tag = Text("SNEAK PEEK · T-07.02.02 McCabe-Thiele Method (KA-07)", font=MONO, font_size=16,
                   color=PURPLE, weight="BOLD")
        txt = VGroup(*[self.note(s, size=26) for s in [
            f"Relative volatility, {mono('alpha = K_light / K_heavy')}, measures how easily",
            "distillation separates two components; it sets the equilibrium curve",
            "in a McCabe-Thiele diagram. Values near 1 mean a very hard separation.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.25)
        if txt.width > BODY_W:
            txt.scale_to_fit_width(BODY_W)
        VGroup(tag, txt).arrange(DOWN, aligned_edge=LEFT, buff=0.4).move_to([LEFT_X, self.top() - 0.3, 0],
                                                                         aligned_edge=UL)
        self.play(FadeIn(tag), LaggedStart(*[FadeIn(t, shift=RIGHT * 0.2) for t in txt], lag_ratio=0.25),
                  run_time=0.9)
        # equilibrium curves y = a x / (1 + (a-1) x)
        from manim import Axes
        ax = Axes(x_range=[0, 1, 0.5], y_range=[0, 1, 0.5], x_length=3.6, y_length=3.0,
                  axis_config={"color": MUTED, "stroke_width": 2, "include_ticks": False}).move_to(DOWN * 1.6)
        diag = ax.plot(lambda x: x, color=MUTED, stroke_width=2)
        curves = VGroup()
        legend = VGroup()
        for a, c in [(1.1, RED), (2.5, ACCENT), (6.0, GREEN)]:
            curves.add(ax.plot(lambda x, a=a: a * x / (1 + (a - 1) * x), color=c, stroke_width=4))
            legend.add(Text(f"alpha = {a:g}", font=MONO, font_size=16, color=c))
        legend.arrange(DOWN, aligned_edge=LEFT, buff=0.12).next_to(ax, RIGHT, buff=0.4)
        xl = Text("x (liquid)", font=SANS, font_size=14, color=MUTED).next_to(ax, DOWN, buff=0.08)
        yl = Text("y (vapour)", font=SANS, font_size=14, color=MUTED).next_to(ax, LEFT, buff=0.08)
        self.play(Create(ax), Create(diag), FadeIn(xl), FadeIn(yl), run_time=0.5)
        self.play(LaggedStart(*[Create(c) for c in curves], lag_ratio=0.3), FadeIn(legend), run_time=1.0)

        self.chunk('''
            a_BT = vle.loc["benzene", "K"] / vle.loc["toluene", "K"]
            a_TX = vle.loc["toluene", "K"] / vle.loc["p-xylene", "K"]
            print(round(a_BT, 2), round(a_TX, 2))
        ''', kind="predict", prompt="Using " + mono("vle") + ": which pair is easier to separate by distillation,\n"
                                    "benzene from toluene, or toluene from p-xylene?",
            answer_notes="Answer: 2.46 and 2.33: benzene from toluene is slightly easier, with a higher relative "
                         "volatility, though both are comfortable separations. A whole column design starts from "
                         "numbers like these.")

    # ------------------------------------------------------------ 10
    def loader_chart(self):
        read = self.block("pd.read_csv(path)", [], BLUE, width=3.4)
        ok = self.block("file found", ["print rows and mean T", "return df"], GREEN, width=3.6)
        bad = self.block("FileNotFoundError", ['print "No file named ..."', "return None"], RED, width=3.6)
        VGroup(ok, bad).arrange(RIGHT, buff=0.8)
        chart = VGroup(read, VGroup(ok, bad)).arrange(DOWN, buff=0.8)
        a_ok = Arrow(read.box.get_bottom(), ok.box.get_top(), color=GREEN, buff=0.08, stroke_width=4)
        a_bad = Arrow(read.box.get_bottom(), bad.box.get_top(), color=RED, buff=0.08, stroke_width=4)
        lo = Text("try", font=MONO, font_size=16, color=MUTED).next_to(a_ok, LEFT, buff=0.05)
        lb = Text("except", font=MONO, font_size=16, color=MUTED).next_to(a_bad, RIGHT, buff=0.05)
        g = VGroup(chart, a_ok, a_bad, lo, lb)
        g.read, g.ok, g.bad, g.a_ok, g.a_bad = read, ok, bad, a_ok, a_bad
        return g

    def s10_loader(self):
        self.section("10", "Putting It Together: A Robust Data Loader")
        self.concept([
            f"A loader that combines {mono('try')}/{mono('except')} with pandas",
            "reports a missing file clearly instead of crashing,",
            "and summarizes the data when the file is there.",
        ], notes="This ties the lecture together: a function (T4) wraps a pandas read in a try block, catches the "
                 "one exception the caller can do something about, and returns None as a clear signal.")

        self.visual_slide(notes="Two outcomes, one function. Other errors (a malformed file, a missing column) are "
                                "deliberately not caught, so they surface with a full traceback.")
        ch = self.loader_chart().move_to(DOWN * 0.1)
        self.play(FadeIn(ch.read), run_time=0.4)
        self.play(Create(ch.a_ok), FadeIn(ch[3]), FadeIn(ch.ok), run_time=0.5)
        self.play(Create(ch.a_bad), FadeIn(ch[4]), FadeIn(ch.bad), run_time=0.5)

        self.chunk('''
            def load_log(path):
                try:
                    df = pd.read_csv(path)
                except FileNotFoundError:
                    print(f"No file named {path!r}; check the name and folder")
                    return None
                mean_T = df["T_K"].mean()
                print(f"{path}: {len(df)} rows, mean T = {mean_T:.1f} K")
                return df

            log = load_log("reactor_log.txt")
        ''', flows=[('path = "reactor_log.txt"', None)],
            notes="reactor_log.txt is a CSV in all but name, since read_csv cares about content, not the "
                  "extension. The file exists, so except is skipped and the summary prints.")

        def chart_vis():
            return self.loader_chart().scale(0.6)

        def chart_after(v):
            return [v.a_bad.animate.set_stroke(width=8), v.bad.box.animate.set_fill(RED, 0.25),
                    v.a_ok.animate.set_opacity(0.25), v.ok.animate.set_opacity(0.3)]

        self.chunk('''
            log = load_log("reactor_logg.txt")
            print(log)
        ''', kind="cold", prompt="What will the loader print if we misspell the file name,\n"
                                 "and why is that better than the default behaviour?",
            visual=chart_vis, after=chart_after,
            answer_notes="Answer: it prints the friendly 'No file named ...' message and then None. Without try, "
                         "read_csv raises FileNotFoundError with a long traceback and stops the notebook. The "
                         "caller can test for None and decide what to do, for example ask for another path.")
        self.chunk('''
            pd.read_csv("reactor_logg.txt")       # without the loader
        ''', notes="For comparison: the same mistake without try. The notebook stops here. The same structure is "
                   "the start of every data pipeline the remaining lectures build.")

    def recap(self):
        self.next_slide(notes="Lab practice: log simulated readings to a CSV, reload them with pandas, reject "
                              "impossible values with raise, and rank a fuel table by heating value. Next lecture: "
                              "T10, visualization and linear regression.")
        self.clear_body()
        self.drop_header()
        h = Text("Recap", font=SANS, font_size=44, color=ACCENT, weight="SEMIBOLD")
        pts = VGroup(*[self.note(s, size=24) for s in [
            f"{mono('with open(...)')} reads and writes files safely; "
            f"{mono(chr(34) + 'w' + chr(34))} overwrites, {mono(chr(34) + 'a' + chr(34))} appends.",
            "JSON saves dictionaries and lists; never unpickle untrusted data.",
            f"{mono('try')}/{mono('except')} catches specific exceptions; {mono('else')} runs on success,",
            f"{mono('finally')} always; {mono('raise')} rejects impossible input.",
            "Read tracebacks from the bottom up.",
            "The csv module and pandas read tables; a DataFrame adds labels",
            "to NumPy-style selection, filtering, and vectorized columns.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        if pts.width > BODY_W:
            pts.scale_to_fit_width(BODY_W)
        nxt = Text("Next: T10, visualization and linear regression", font=MONO, font_size=22, color=GREEN)
        VGroup(h, pts, nxt).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(ORIGIN)
        self.play(FadeIn(h), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in pts], lag_ratio=0.2),
                  run_time=1.3)
        self.play(FadeIn(nxt), run_time=0.3)
