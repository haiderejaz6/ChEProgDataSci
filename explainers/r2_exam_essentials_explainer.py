"""R2 T10 + T15 Essentials: concept explainer (Manim + manim-slides).

The one-hour exam review as a deck. It reuses the live plot canvas of the T10
explainer for Part A and the k-NN number line of the T15 explainer for Part B.

    EXPLAINER_THEME=dark manim-slides render r2_exam_essentials_explainer.py R2ExamEssentialsExplainer

R2_ONLY=s1,s5 animates only those parts (development aid). Parts: title, partA,
s1, s2, s3, s4, partB, s5, s6, s7, recap. Speaker notes and answers are read
from R2_T10_T15_Exam_Essentials.ipynb.
"""

from __future__ import annotations

import json
import os
import re
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import numpy as np  # noqa: E402

from manim import (  # noqa: E402
    Arrow, Circle, CurvedArrow, DashedVMobject, Dot, Rectangle, ReplacementTransform,
)
from explainer_base import *  # noqa: E402,F401,F403
import t10_regression_explainer as t10  # noqa: E402
from t10_regression_explainer import PI, DashedLine, Plot, T10RegressionExplainer, tx  # noqa: E402
from t15_ml_explainer import T15MLExplainer, marker  # noqa: E402

NB_PATH = Path(__file__).resolve().parent.parent / "R2_T10_T15_Exam_Essentials.ipynb"
_NB = json.loads(NB_PATH.read_text(encoding="utf-8"))["cells"]


def nbn(i: int) -> str:
    """Speaker notes: the notebook's notes cell i as plain text."""
    s = "".join(_NB[i]["source"]).strip()
    s = re.sub(r"^(Detailed|Instructor) notes:\s*", "", s)
    return re.sub(r"[`*]", "", s)


# ---------------------------------------------------------------- canvas: square markers, marker-only, axhline
_figure_spec = t10.figure_spec
_Canvas = t10.Canvas


def figure_spec_r2(fig, recolor=None):
    spec = _figure_spec(fig, recolor)
    ax = fig.axes[0]
    for se, ln in zip(spec["series"], ax.get_lines()):
        se["shape"] = ln.get_marker()
        se["noline"] = ln.get_linestyle() in ("None", "", " ")
        if ln.get_transform() != ax.transData:  # axhline: x is in axes units
            se["xy"] = np.array([[spec["xlim"][0], se["xy"][0, 1]], [spec["xlim"][1], se["xy"][-1, 1]]])
    return spec


class CanvasR2(_Canvas):
    def __init__(self, spec, cx, cy, W, H, blank=False):
        super().__init__(spec, cx, cy, W, H, blank)
        if blank:
            return
        for i, se in enumerate(spec["series"]):
            name = f"s{i}"
            if se["kind"] != "line" or name not in self.parts:
                continue
            g, key = self.parts[name]
            if se.get("shape") == "s":
                g.submobjects[1] = VGroup(*[
                    Square(0.15, fill_color=se["color"], fill_opacity=1, stroke_width=0)
                    .move_to(self.pl.p(*q)) for q in se["xy"]])
            if se.get("noline"):
                g.submobjects[0] = VGroup()
                key = key[:2] + ("markers",) + key[3:]
            self.parts[name] = (g, key + (se.get("shape"),))


t10.figure_spec = figure_spec_r2
t10.Canvas = CanvasR2


class R2ExamEssentialsExplainer(T10RegressionExplainer):
    """R2: the T10 + T15 exam essentials, as a concept explainer."""

    FOOTER = "CHE-226  ·  R2 T10 + T15 Essentials  ·  Concept explainer"
    STEPS = ("import", "split", "create", "fit", "score")
    LO, HI = 335, 370

    # number line, votes and workflow strip from T15
    numline = T15MLExplainer.numline
    nearest = T15MLExplainer.nearest
    vote_marks = T15MLExplainer.vote_marks
    strip = T15MLExplainer.strip
    txt = T15MLExplainer.txt
    badge = T15MLExplainer.badge
    box = T15MLExplainer.box

    def setup(self):
        super().setup()
        only = os.environ.get("R2_ONLY", "")
        self.only = set(only.split(",")) if only else None
        run_cell("import numpy as np\nimport pandas as pd\nimport matplotlib.pyplot as plt\n"
                 'plt.rcParams.update({"font.size": 14})', self.ns)

    def construct(self):
        self.sect("title")
        self.title_slides()
        for key, fn in (("partA", self.part_a), ("s1", self.s1_read), ("s2", self.s2_panels),
                        ("s3", self.s3_rolling), ("s4", self.s4_fit), ("partB", self.part_b),
                        ("s5", self.s5_knn), ("s6", self.s6_workflow), ("s7", self.s7_scores),
                        ("recap", self.recap)):
            self.sect(key)
            fn()

    # ============================================================ helpers
    def step(self, notes=""):
        self.next_slide(notes=notes)

    def say(self, s, y=-3.1, color=None, size=21, x=0):
        t = tx(s, size, color or MUTED)
        if t.width > BODY_W:
            t.scale_to_fit_width(BODY_W)
        return t.move_to([x, y, 0])

    def think(self, y=-3.15, x=0, label="Think, then click"):
        return Text(label, font=SANS, font_size=20, color=MUTED, slant="ITALIC").move_to([x, y, 0])

    def ask(self, label, prompt, build, reveal, notes="", answer_notes="", think_y=-3.15, think_x=0):
        """A no-code activity: question + picture, think, click, answer."""
        self.new_slide(notes=notes or answer_notes)
        head = self.question(label, prompt)
        vis = build(head.get_bottom()[1] - 0.3)
        th = self.think(think_y, think_x)
        self.play(FadeIn(head), FadeIn(vis), FadeIn(th), run_time=0.5)
        self.next_slide(notes=answer_notes)
        self.play(FadeOut(th), run_time=0.15)
        reveal(vis)
        self.wait(0.1)

    def code_at(self, src, y=None, x=0, scale=1.0, width=None, edge=UP):
        c = self.make_code(compact_comments(textwrap.dedent(src).strip("\n")))
        c.scale(scale)
        if width and c.width > width:
            c.scale_to_fit_width(width)
        c.move_to([x, self.top() if y is None else y, 0], aligned_edge=edge)
        return c

    def figchunk(self, src, before, after, notes=""):
        """Code with a hand-drawn figure: run button, then the figure changes on the click."""
        src = textwrap.dedent(src).strip("\n")
        run_cell(src, self.ns)
        self.new_slide(notes=notes)
        code = self.code_at(src)
        btn = self.run_button(code)
        y = btn.get_bottom()[1] - 0.2
        old = before(y)
        self.play(FadeIn(code), FadeIn(btn), FadeIn(old), run_time=0.45)
        self.next_slide(notes=notes)
        self.play(Indicate(btn, color=GREEN, scale_factor=1.12), run_time=0.35)
        new = after(y)
        self.play(FadeOut(old), FadeIn(new), run_time=0.8)
        self.check_fit(new, "figchunk")

    def arrow_(self, a, b, color=MUTED, width=4):
        return Arrow(a, b, color=color, buff=0.08, stroke_width=width, max_tip_length_to_length_ratio=0.3)

    def card(self, text, w, color=BORDER, size=17, h=0.46):
        r = RoundedRectangle(corner_radius=0.08, width=w, height=h, fill_color=PANEL, fill_opacity=1,
                             stroke_color=color, stroke_width=2)
        t = Text(text, font=MONO, font_size=size, color=INK)
        if t.width > w - 0.3:
            t.scale_to_fit_width(w - 0.3)
        t.move_to(r.get_left() + RIGHT * 0.15, aligned_edge=LEFT)
        g = VGroup(r, t)
        g.r = r
        return g

    def divider(self, part, title, sub, notes=""):
        self.next_slide(notes=notes)
        self.clear_body()
        self.drop_header()
        big = tx(part, 72, ACCENT, MONO, "BOLD")
        ttl = tx(title, 38, INK, weight="SEMIBOLD")
        s = tx(sub, 22, MUTED)
        VGroup(big, ttl, s).arrange(DOWN, buff=0.4)
        self.play(FadeIn(big, shift=DOWN * 0.3), FadeIn(ttl, shift=UP * 0.2), FadeIn(s), run_time=0.7)
        self._section = (part, title)

    # ============================================================ opening
    def title_slides(self):
        r2 = tx("R2", 110, ACCENT, MONO, "BOLD")
        ttl = VGroup(tx("T10 + T15 Essentials:", 38, INK, weight="SEMIBOLD"),
                     tx("Plots, Fits and Honest Models", 38, INK, weight="SEMIBOLD")).arrange(DOWN, buff=0.15)
        sub = tx("CHE-226  Programming and Data Science", 24, MUTED)
        ed = tx("Concept explainer", 22, GREEN, MONO)
        VGroup(r2, ttl, sub, ed).arrange(DOWN, buff=0.35).shift(UP * 0.2)
        self.play(FadeIn(r2, shift=DOWN * 0.3), FadeIn(ttl), run_time=0.8)
        self.play(FadeIn(sub), FadeIn(ed, shift=UP * 0.2), run_time=0.5)

        self.next_slide(notes="Learning objective: read plotting code and picture the figure, judge a "
                              "straight-line fit from its residuals, and write a k-NN workflow that reports an "
                              "honest test score. Teaches KA-01. A one-hour review of T10 and T15; the full "
                              "notebooks have everything else.")
        self.clear_body()
        head = tx("Learning objective", 20, ACCENT, MONO, "BOLD")
        rows = VGroup()
        for col, s in ((BLUE, "Read plotting code and picture the figure."),
                       (GREEN, "Judge a straight-line fit from its residuals."),
                       (PURPLE, "Write a k-NN workflow that reports an honest test score.")):
            rows.add(VGroup(Square(0.22, fill_color=col, fill_opacity=1, stroke_width=0),
                            tx(s, 26)).arrange(RIGHT, buff=0.25))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.4)
        VGroup(head, rows).arrange(DOWN, aligned_edge=LEFT, buff=0.5)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows], lag_ratio=0.3),
                  run_time=1.0)

        self.next_slide(notes=nbn(2).split("Cells that")[0].replace("Plot cells are pre-run. ", "")
                        + " If you fall behind: drop the bar chart in Section 2, give the funnel pattern in "
                          "Section 4 ten seconds, skip the extrapolation slide. Never drop Sections 6 or 7.")
        self.clear_body()
        h = tx("Agenda (60 min)", 36, INK, weight="SEMIBOLD")

        def block(title, col, items):
            g = VGroup(tx(title, 23, col, weight="BOLD"))
            for n, name, mins in items:
                row = VGroup(tx(n, 23, ACCENT, MONO, "BOLD"), tx(name, 23), tx(mins, 19, MUTED, MONO))
                row.arrange(RIGHT, buff=0.3)
                g.add(row)
            return g.arrange(DOWN, aligned_edge=LEFT, buff=0.24)

        a = block("Part A. T10: plots and fits", BLUE, [
            ("1", "Read a plot command", "8 min"), ("2", "Panels and plot types", "7 min"),
            ("3", "Rolling averages", "7 min"), ("4", "Fit a line, then check the residuals", "11 min")])
        b = block("Part B. T15: machine learning", PURPLE, [
            ("5", "k-NN: what k counts", "8 min"), ("6", "The workflow, in order", "8 min"),
            ("7", "Training score versus test score", "8 min")])
        VGroup(h, a, b).arrange(DOWN, aligned_edge=LEFT, buff=0.5)
        self.play(FadeIn(h), FadeIn(a, shift=RIGHT * 0.2), FadeIn(b, shift=RIGHT * 0.2), run_time=0.9)

    def part_a(self):
        self.divider("Part A", "T10: Plots and Fits", "Sections 1 to 4",
                     notes="Clock targets: Section 2 by 0:08, Section 3 by 0:15, Section 4 by 0:22, "
                           "Part B by 0:33.")

    def part_b(self):
        self.divider("Part B", "T15: Machine Learning", "Sections 5 to 7",
                     notes="Clock targets: Section 6 by 0:41, Section 7 by 0:49, recap by 0:57. Never drop "
                           "Sections 6 or 7.")

    # ============================================================ 1
    def s1_read(self):
        self.section("1", "Read a Plot Command")
        self.concept([
            f"{mono('plt.plot(x, y, fmt)')} joins the points <b>in list order</b>.",
            f"The short string {mono('fmt')} sets the look: marker and line.",
            "No line style in the string means <b>no line</b>.",
        ], notes=nbn(8))

        # three format strings
        self.visual_slide(notes="Three format strings from the notebook's table. o is a dot marker, s a square "
                                "marker, - a solid line, -- a dashed line. A marker alone draws no line. Order in "
                                "a script: data first, then plot, then labels and title, then plt.show() last.")
        x = np.array([0, 1, 2, 3, 4])
        y = np.array([1.0, 2.6, 2.0, 3.6, 3.2])
        specs = [('"o-"', "marker: dots", "line: solid", BLUE, "o", "solid"),
                 ('"s--"', "marker: squares", "line: dashed", GREEN, "s", "dashed"),
                 ('"o"', "marker: dots", "line: NONE", ACCENT, "o", None)]
        cards = []
        for i, (f, m, l, col, mk, ls) in enumerate(specs):
            cx = -3.35 + 3.35 * i
            pl = Plot(cx, 0.45, 3.1, 2.9, (-0.4, 4.4), (0, 4.6), xticks=[], yticks=[], left=0.15,
                      bottom=0.15, right=0.15, top=0.15)
            g = VGroup(pl.axes())
            if ls:
                g.add(pl.line(x, y, col, 4, dashed=ls == "dashed"))
            for a, b in zip(x, y):
                g.add(marker(mk, col, 0.11, 1).move_to(pl.p(a, b)))
            g.add(tx(f, 32, col, MONO, "BOLD").move_to([cx, 2.35, 0]))
            g.add(tx(m, 21).move_to([cx, -1.5, 0]))
            g.add(tx(l, 21, RED if ls is None else INK, weight="BOLD" if ls is None else None)
                  .move_to([cx, -2.0, 0]))
            cards.append(g)
        for i, g in enumerate(cards):
            self.play(FadeIn(g, shift=UP * 0.15), run_time=0.6)

        self.chunk('''
            t = np.array([0, 10, 20, 30, 40])
            DO = np.array([8.0, 6.5, 5.5, 5.0, 4.8])
            print(t, DO)
        ''', notes="Context: dissolved oxygen falls as cells start consuming it, the kind of trend a bioprocess "
                   "engineer watches. Data first.")
        self.plot_chunk('''
            plt.figure(figsize=(6, 4.5))
            plt.plot(t, DO, "s--")
        ''', notes="Ask before clicking: five points, what marker, what line? Squares joined by a dashed line.")
        self.plot_chunk('''
            plt.xlabel("Time (min)")
            plt.ylabel("Dissolved O2 (mg/L)")
            plt.title("Bioreactor start-up")
            plt.show()
        ''', last=True, notes=nbn(8))

        # line cards
        lines = ["(a) plt.show()", "(b) X = 1 - np.exp(-0.8 * L)", '(c) plt.title("Conversion vs length")',
                 "(d) L = np.linspace(0, 3, 7)", '(e) plt.plot(L, X, "s")', '(f) plt.xlabel("L (m)")']

        def build(ytop):
            g = VGroup(*[self.card(s, 6.2, size=20, h=0.55) for s in lines]).arrange(DOWN, buff=0.14)
            g.move_to([0, ytop, 0], aligned_edge=UP)
            return g

        def reveal(g):
            slots = [c.get_center().copy() for c in g]
            order = [3, 1, 4, 2, 5, 0]  # d b e c f a
            self.play(*[g[i].animate.move_to(slots[k]) for k, i in enumerate(order)], run_time=1.6)
            d, b, e = g[3], g[1], g[4]
            ar = VGroup(*[CurvedArrow(p.get_left() + LEFT * 0.1, q.get_left() + LEFT * 0.1, angle=PI * 0.8,
                                      color=ACCENT, stroke_width=4, tip_length=0.16)
                          for p, q in ((d, b), (b, e))])
            lab = VGroup(tx("must come", 18, ACCENT), tx("in this order", 18, ACCENT)).arrange(DOWN, buff=0.08)
            lab.next_to(ar, LEFT, buff=0.2)
            anyw = VGroup(tx("c, f: anywhere", 18, BLUE), tx("before a", 18, BLUE)).arrange(DOWN, buff=0.08)
            anyw.next_to(VGroup(g[2], g[5]), RIGHT, buff=0.25)
            self.play(*[Create(a) for a in ar], FadeIn(lab), FadeIn(anyw),
                      *[c.r.animate.set_stroke(ACCENT, 3) for c in (d, b, e)], run_time=0.9)

        self.ask("ACTIVITY · PUT THE LINES IN ORDER",
                 "Plot conversion against length in a packed bed. Give the order.\n"
                 "Then: lines or markers? y runs from ... to ...?",
                 build, reveal, answer_notes=nbn(11))

        self.chunk('''
            L = np.linspace(0, 3, 7)
            X = 1 - np.exp(-0.8 * L)
            print(L)
            print(X.round(3))
        ''', kind="predict", prompt="What values does y take at the start and at the end?",
            answer_notes=nbn(11))

        self.visual_slide(notes=nbn(11))
        L, X = self.ns["L"], self.ns["X"]
        pl = Plot(-0.5, -0.35, 8.0, 5.3, (-0.15, 3.15), (-0.05, 1.05), xticks=[0, 0.5, 1, 1.5, 2, 2.5, 3],
                  yticks=[0, 0.2, 0.4, 0.6, 0.8, 1], xlabel="L (m)", ylabel="", title="Conversion vs length")
        sq = VGroup(*[marker("s", BLUE, 0.11, 1).move_to(pl.p(a, b)) for a, b in zip(L, X)])
        self.play(FadeIn(pl.frame()), run_time=0.4)
        self.play(LaggedStart(*[FadeIn(s, scale=1.6) for s in sq], lag_ratio=0.15), run_time=1.0)
        bx = pl.x0 + pl.w + 0.25
        lo, hi = pl.p(3, 0)[1], pl.p(3, X[-1])[1]
        br = VGroup(Line([bx, lo, 0], [bx, hi, 0], color=ACCENT, stroke_width=5),
                    Line([bx - 0.15, lo, 0], [bx, lo, 0], color=ACCENT, stroke_width=5),
                    Line([bx - 0.15, hi, 0], [bx, hi, 0], color=ACCENT, stroke_width=5))
        lab = VGroup(tx("y: 0 to", 20, ACCENT), tx(f"about {X[-1]:.2f}", 20, ACCENT, weight="BOLD")).arrange(DOWN)
        lab.next_to(br, RIGHT, buff=0.15)
        note = self.say('"s": square markers, no line', y=-3.25, color=BLUE)
        self.play(Create(br), FadeIn(lab), FadeIn(note), run_time=0.7)

        def build_c(ytop):
            pl = Plot(0, -0.9, 7.0, 3.9, (-2, 42), (4.5, 8.3), xlabel="Time (min)", ylabel="DO (mg/L)",
                      fixed=True)
            g = VGroup(pl.frame(), pl.line(self.ns["t"], self.ns["DO"], BLUE, 3.5, dashed=True))
            for a, b in zip(self.ns["t"], self.ns["DO"]):
                g.add(marker("s", BLUE, 0.09, 1).move_to(pl.p(a, b)))
            g.pl = pl
            return g

        def reveal_c(g):
            xl = g[0][1]
            r = SurroundingRectangle(xl, color=ACCENT, buff=0.12, stroke_width=4)
            note = self.say("the x-axis label, nothing else", y=-3.2, color=ACCENT, size=23)
            self.play(Create(r), Indicate(xl, color=ACCENT, scale_factor=1.25), FadeIn(note), run_time=1.0)

        self.ask("ACTIVITY · COLD CALL", f"What does plt.xlabel set?", build_c, reveal_c,
                 answer_notes="Wanted: the x-axis label, nothing else. The title is set by plt.title and a legend "
                              "needs label= in plot plus plt.legend().", think_y=-3.2)

    # ============================================================ 2
    def panel(self, cx, cy, W, H, name, col=BLUE, size=28):
        r = RoundedRectangle(corner_radius=0.12, width=W, height=H, fill_color=PANEL, fill_opacity=1,
                             stroke_color=col, stroke_width=3).move_to([cx, cy, 0])
        return VGroup(r, tx(name, size, col, MONO, "BOLD").move_to(r))

    def mini(self, cx, cy, W, H, kind, x, y, col, **kw):
        """A small panel: kind is line, scatter or bar."""
        lo = min(y) - (max(y) - min(y)) * 0.12
        hi = max(y) + (max(y) - min(y)) * 0.12
        if kind == "bar":
            lo, hi = 0, max(y) * 1.1
        dx = (max(x) - min(x)) * 0.07
        kw.setdefault("tick_size", 13)
        pl = Plot(cx, cy, W, H, (min(x) - dx - (0.4 if kind == "bar" else 0), max(x) + dx +
                                 (0.4 if kind == "bar" else 0)), (lo, hi), **kw)
        g = VGroup(pl.frame())
        if kind == "line":
            g.add(pl.line(x, y, col, 3.5), pl.dots(x, y, col, 0.07))
        elif kind == "scatter":
            g.add(pl.dots(x, y, col, 0.08))
        else:
            bw = (x[1] - x[0]) * 0.75 * pl.sx
            for a, b in zip(x, y):
                h = max(b * pl.sy, 0.012)
                g.add(Rectangle(width=bw, height=h, fill_color=col, fill_opacity=0.85, stroke_width=0)
                      .move_to(pl.p(a, 0) + UP * h / 2))
        g.pl = pl
        return g

    def s2_panels(self):
        self.section("2", "Panels and Plot Types")
        self.concept([
            f"{mono('fig, ax = plt.subplots(rows, cols)')} makes a grid.",
            f"{mono('ax[0]')} is the first panel; each panel gets its own calls.",
            f"{mono('.plot')} = line, {mono('.scatter')} = dots, {mono('.bar')} = bars.",
            f"{mono('ax[0].set_ylabel(...)')} labels <b>only</b> panel 0.",
        ], notes="With plt.subplots the method names gain set_: ax.set_xlabel, ax.set_title, where the plt "
                 "shortcut is plt.xlabel.")

        self.visual_slide(notes="The two numbers are rows then columns. (1, 2): one row, two panels side by side.")
        cap = self.say("subplots(rows, cols): rows, then columns", y=-3.1, color=ACCENT, size=24)
        t1 = tx("plt.subplots(1, 2)", 28, INK, MONO).move_to([0, 2.2, 0])
        a = self.panel(-2.3, -0.3, 4.1, 3.0, "ax[0]", BLUE)
        b = self.panel(2.3, -0.3, 4.1, 3.0, "ax[1]", GREEN)
        side = tx("1 row, 2 columns: side by side", 21, MUTED).move_to([0, -2.4, 0])
        self.play(FadeIn(t1), FadeIn(a), FadeIn(b), FadeIn(side), FadeIn(cap), run_time=0.7)
        self.step("(2, 1): two rows, one column, so the panels are stacked.")
        t2 = tx("plt.subplots(2, 1)", 28, INK, MONO).move_to(t1)
        na = self.panel(0, 0.65, 5.4, 1.75, "ax[0]", BLUE)
        nb_ = self.panel(0, -1.3, 5.4, 1.75, "ax[1]", GREEN)
        st = tx("2 rows, 1 column: stacked", 21, MUTED).move_to(side)
        self.play(ReplacementTransform(t1, t2), ReplacementTransform(a, na), ReplacementTransform(b, nb_),
                  ReplacementTransform(side, st), run_time=1.0)

        tray = np.arange(1, 9)
        T = np.array([78, 80, 83, 87, 92, 96, 99, 100])
        self.visual_slide(notes="The same tray temperatures drawn three ways. plot joins the points, scatter "
                                "leaves dots, bar draws one bar per value.")
        for i, (kind, name, col) in enumerate((("line", ".plot: line", BLUE), ("scatter", ".scatter: dots", GREEN),
                                               ("bar", ".bar: bars", ACCENT))):
            cx = -3.3 + 3.3 * i
            g = self.mini(cx, 0.1, 3.3, 3.6, kind, tray, T, col, xticks=[1, 4, 8], left=0.55, right=0.1,
                          bottom=0.45, top=0.2, yticks=[0, 50, 100] if kind == "bar" else [80, 90, 100])
            lab = tx(name, 24, col, MONO, "BOLD").move_to([cx + 0.2, 2.35, 0])
            self.play(FadeIn(g), FadeIn(lab), run_time=0.6)

        self.chunk('''
            tray = np.arange(1, 9)
            T_tray = np.array([78, 80, 83, 87, 92, 96, 99, 100])
            print(tray, T_tray - 78)
        ''', notes="Context: temperature rises down a distillation column, from the light-end top tray to the "
                   "reboiler. T_tray - 78 is the rise above the top tray.")

        def figure(y, stage, flag=False):
            H = min(3.3, y - BOTTOM)
            cy = y - H / 2
            g = VGroup()
            for i, cx in enumerate((-2.45, 2.55)):
                pl = Plot(cx, cy, 4.7, H, (0.3, 8.7), (75, 103) if i == 0 else (0, 25), xticks=[2, 4, 6, 8],
                          yticks=[80, 90, 100] if i == 0 else [0, 10, 20], tick_size=14, left=0.95, right=0.1,
                          bottom=0.45, top=0.42)
                g.add(pl.axes(), tx(f"ax[{i}]", 18, BLUE if i == 0 else GREEN, MONO, "BOLD")
                      .move_to([pl.x0 + pl.w / 2, pl.y0 + pl.h + 0.22, 0]))
                if stage >= 1 and i == 0:
                    g.add(pl.line(tray, T, BLUE, 3.5), pl.dots(tray, T, BLUE, 0.07))
                if stage >= 1 and i == 1:
                    for a, b in zip(tray, T - 78):
                        h = max(b * pl.sy, 0.012)
                        g.add(Rectangle(width=0.75 * pl.sx, height=h, fill_color=BLUE, fill_opacity=0.85,
                                        stroke_width=0).move_to(pl.p(a, 0) + UP * h / 2))
                if stage >= 2 and i == 0:
                    g.add(tx("T (C)", 19).rotate(PI / 2).move_to([pl.x0 - 0.72, pl.y0 + pl.h / 2, 0]))
                if flag and i == 1:
                    r = DashedVMobject(Rectangle(width=0.4, height=pl.h, stroke_color=RED, stroke_width=4)
                                       .move_to([pl.x0 - 0.68, pl.y0 + pl.h / 2, 0]), num_dashes=24)
                    g.add(r, tx("no label", 17, RED, weight="BOLD").rotate(PI / 2).move_to(r))
            return g

        self.figchunk('''
            fig, ax = plt.subplots(1, 2, figsize=(8, 3.6))
            ax[0].plot(tray, T_tray, "o-")
            ax[1].bar(tray, T_tray - 78)
        ''', lambda y: figure(y, 0), lambda y: figure(y, 1),
            notes="One row, two panels. Each panel gets its own call.")
        self.figchunk('''
            ax[0].set_ylabel("T (C)")
            plt.show()
        ''', lambda y: figure(y, 1), lambda y: figure(y, 2), notes=nbn(15))

        self.visual_slide(notes=nbn(15))
        g = figure(1.6, 2)
        flag = figure(1.6, 2, flag=True)
        msg = self.say("set_ylabel was called on ax[0] only", y=2.3, color=INK, size=25)
        msg2 = self.say("a common way to lose a label", y=-2.6, color=RED, size=24)
        self.play(FadeIn(g), FadeIn(msg), run_time=0.5)
        self.play(FadeIn(VGroup(*flag[-2:])), FadeIn(msg2), run_time=0.5)
        self.play(Indicate(VGroup(*flag[-2:]), color=RED, scale_factor=1.15), run_time=0.8)

        # read the figure
        src = '''
            fig, ax = plt.subplots(2, 1)
            ax[0].scatter(conc, absorb)
            ax[1].plot(time, absorb)
            ax[0].set_title("Calibration")
        '''

        def build(ytop):
            code = self.code_at(src, y=ytop - 0.2, x=LEFT_X, scale=0.8, width=5.3, edge=UL)
            blank = DashedVMobject(Rectangle(width=3.8, height=3.9, stroke_color=MUTED, stroke_width=2),
                                   num_dashes=60).move_to([2.9, -0.9, 0])
            q = tx("figure?", 30, MUTED).move_to(blank)
            g = VGroup(code, VGroup(blank, q))
            return g

        conc = np.array([1, 2, 3, 4, 5, 6])
        ab = np.array([0.12, 0.25, 0.35, 0.49, 0.6, 0.73])

        def reveal(g):
            top = self.mini(2.6, 0.2, 4.2, 2.3, "scatter", conc, ab, BLUE, title="Calibration",
                            xticks=[], yticks=[], left=0.2, bottom=0.2, right=0.1)
            bot = self.mini(2.6, -2.0, 4.2, 1.8, "line", conc, ab, GREEN, xticks=[], yticks=[],
                            left=0.2, bottom=0.2, right=0.1, top=0.1)
            tags = VGroup()
            for s, pos in (("1  stacked", [-2.6, -1.2, 0]), ("2  bottom: a line", [-2.6, -1.9, 0]),
                           ("3  title: top only", [-2.6, -2.6, 0])):
                tags.add(self.pill(s, ACCENT, 20).move_to(pos))
            self.play(FadeOut(g[1]), FadeIn(top), FadeIn(bot), run_time=0.7)
            self.play(LaggedStart(*[FadeIn(t, shift=RIGHT * 0.2) for t in tags], lag_ratio=0.4), run_time=1.0)

        self.ask("ACTIVITY · READ THE FIGURE (NO RUNNING)",
                 "1. Stacked or side by side? 2. Is the bottom panel dots or a line?\n"
                 "3. Which panel has a title?", build, reveal, answer_notes=nbn(17), think_x=-2.4)

        def build2(ytop):
            code = self.code_at("fig, ax = plt.subplots(2, 1)", y=ytop, scale=1.0)
            a = self.panel(0, -0.35, 5.0, 1.4, "ax[0]", BLUE)
            b = self.panel(0, -1.95, 5.0, 1.4, "ax[1]", GREEN)
            return VGroup(code, a, b)

        def reveal2(g):
            code = self.code_at("fig, ax = plt.subplots(1, 2)", y=g[0].get_top()[1])
            a = self.panel(-2.4, -1.0, 4.2, 2.6, "ax[0]", BLUE)
            b = self.panel(2.4, -1.0, 4.2, 2.6, "ax[1]", GREEN)
            self.play(ReplacementTransform(g[0], code), run_time=0.5)
            self.play(ReplacementTransform(g[1], a), ReplacementTransform(g[2], b), run_time=1.0)

        self.ask("ACTIVITY · COLD CALL", "What single change puts them side by side?", build2, reveal2,
                 answer_notes="Wanted: plt.subplots(1, 2): one row, two columns.", think_y=-3.2)

    # ============================================================ 3
    def s3_rolling(self):
        self.section("3", "Rolling Averages")
        self.concept([
            f"{mono('s.rolling(n).mean()')}: each value becomes the mean of",
            "the last <b>n</b> readings.",
            f"Same length as {mono('s')}, but the first <b>n - 1</b> values are {mono('NaN')}.",
            "Larger n: <b>smoother</b>, but it <b>lags</b> behind real changes.",
        ], notes="rolling(n).mean() is a moving average. Not enough readings yet means NaN.")

        self.chunk('''
            rng = np.random.default_rng(0)
            pH = pd.Series(7 + 0.02 * np.arange(40) + rng.normal(0, 0.15, 40))
            print(pH.head(3).round(2).tolist())
        ''', notes="Synthetic data: a slow upward drift in a neutralisation tank's pH plus sensor noise, seeded "
                   "so the plot is the same every time.")
        self.plot_chunk('''
            plt.figure(figsize=(6, 4.5))
            plt.plot(pH, alpha=0.5, label="raw")
        ''', notes="alpha=0.5 makes the raw line faint so the smooth one will stand out.")
        self.plot_chunk('''
            plt.plot(pH.rolling(6).mean(), label="rolling(6)")
            plt.xlabel("Reading"); plt.ylabel("pH"); plt.legend()
            plt.show()
        ''', last=True, notes=nbn(21))

        self.rolling_window()

        # activity: ten cells, window of 4
        P_in = [2.0, 2.4, 2.2, 2.6, 3.0, 2.8, 3.2, 3.0, 3.4, 3.2]

        def build():
            cells = VGroup(*[self.cell(f"{v:.1f}", INK, 0.66, 18) for v in P_in]).arrange(RIGHT, buff=0.1)
            res = VGroup(*[self.cell("?", MUTED, 0.66, 18, fill=BG) for _ in P_in]).arrange(RIGHT, buff=0.1)
            cells.shift(UP * 0.42)
            res.shift(DOWN * 0.42)
            a = tx("P", 20, MUTED, MONO).next_to(cells, LEFT, buff=0.2)
            b = tx("mean", 17, MUTED, MONO).next_to(res, LEFT, buff=0.2)
            g = VGroup(cells, res, a, b)
            g.cells, g.res = cells, res
            return g

        def reveal(g):
            cells, res = g.cells, g.res
            vals = self.ns["P"].rolling(4).mean().round(2).tolist()
            win = SurroundingRectangle(VGroup(*cells[0:4]), color=ACCENT, buff=0.04, stroke_width=5)
            self.play(Create(win), run_time=0.3)
            for i, v in enumerate(vals):
                if i >= 4:
                    self.play(win.animate.move_to(VGroup(*cells[i - 3:i + 1])), run_time=0.25)
                if np.isnan(v):
                    new = self.cell("nan", RED, 0.66, 17, fill=BG, stroke=RED).move_to(res[i])
                else:
                    new = self.cell(f"{v:g}", GREEN, 0.66, 17, stroke=GREEN).move_to(res[i])
                self.play(ReplacementTransform(res[i], new), run_time=0.2)
            self.play(FadeOut(win), run_time=0.2)

        self.predict_visual(
            "Window of 4: how many values, how many NaN, first number?",
            '''
            P = pd.Series([2.0, 2.4, 2.2, 2.6, 3.0, 2.8, 3.2, 3.0, 3.4, 3.2])
            print(P.rolling(4).mean().round(2).tolist())
            ''', build, reveal, notes=nbn(24), answer_notes=nbn(24), code_size=20)

        def build_s(ytop):
            pl = Plot(0, -0.6, 9.0, 4.4, (0.5, 10.5), (1.8, 3.6), xticks=list(range(1, 11)),
                      xlabel="Reading", ylabel="pressure", fixed=True)
            x = np.arange(1, 11)
            g = VGroup(pl.frame(), pl.line(x, P_in, BLUE, 3.5), pl.dots(x, P_in, BLUE, 0.08))
            g.pl = pl
            return g

        def reveal_s(g):
            pl = g.pl
            sm = self.ns["P"].rolling(4).mean().values[3:]
            x = np.arange(4, 11)
            curve = pl.line(x, sm, ACCENT, 5)
            v = pl.dash(pl.p(4, 1.8), pl.p(4, 3.6), ACCENT)
            lab = tx("starts at the 4th reading", 20, ACCENT, weight="BOLD").move_to(pl.p(5.7, 3.45))
            self.play(Create(v), run_time=0.4)
            self.play(Create(curve), FadeIn(pl.dots(x, sm, ACCENT, 0.08)), FadeIn(lab), run_time=1.2)

        self.ask("ACTIVITY · SKETCH IT", "Sketch both curves. Where does the rolling one start?",
                 build_s, reveal_s, answer_notes=nbn(24), think_y=-3.2)

    def rolling_window(self):
        y = self.ns["pH"].values
        n, w = 40, 6
        sm = self.ns["pH"].rolling(w).mean().values
        self.visual_slide(notes="A window of 6 readings. For positions 0 to 4 there is no full window yet, so the "
                                "result is NaN.")
        pl = Plot(0, 0.15, 9.8, 5.4, (-1, 40), (6.6, 8.2), xticks=[0, 10, 20, 30, 39], xlabel="Reading",
                  ylabel="pH", yticks=[7, 7.5, 8])
        raw = pl.line(range(n), y, BLUE, 2.5, opacity=0.5)
        dots = pl.dots(range(n), y, BLUE, 0.05, 0.9)
        self.play(FadeIn(pl.frame()), Create(raw), FadeIn(dots), run_time=0.8)

        def window(i):
            xl, xr = pl.p(max(i - w + 1, 0) - 0.4, 6.6)[0], pl.p(i + 0.4, 6.6)[0]
            return Rectangle(width=xr - xl, height=pl.h, fill_color=ACCENT, fill_opacity=0.15,
                             stroke_color=ACCENT, stroke_width=3).move_to([(xl + xr) / 2, pl.y0 + pl.h / 2, 0])

        win = window(0)
        c = self.say("first 5 positions: no full window yet, so NaN", color=RED)
        self.play(FadeIn(win), FadeIn(c), run_time=0.4)
        xl, xr = pl.p(-0.4, 6.6)[0], pl.p(4.4, 6.6)[0]
        band = Rectangle(width=xr - xl, height=0.45, fill_color=RED, fill_opacity=0.25, stroke_color=RED,
                         stroke_width=2).move_to([(xl + xr) / 2, pl.y0 + 0.23, 0])
        nan = tx("NaN x 5", 15, RED, MONO, "BOLD").move_to(band)
        if nan.width > band.width - 0.06:
            nan.scale_to_fit_width(band.width - 0.06)
        for i in range(1, 5):
            self.play(win.animate.become(window(i)), run_time=0.3)
        self.play(FadeIn(band), FadeIn(nan), run_time=0.3)
        c2 = self.say("each full window gives one point of the smooth curve", color=ACCENT)
        self.play(FadeOut(c), FadeIn(c2), run_time=0.3)
        trail = VGroup()
        for i in range(5, n):
            d = Dot(pl.p(i, sm[i]), radius=0.06, color=ACCENT)
            trail.add(d)
            self.play(win.animate.become(window(i)), FadeIn(d), run_time=0.45 if i < 9 else 0.08)
        curve = pl.line(range(5, n), sm[5:], ACCENT, 4.5)
        self.play(FadeOut(win), FadeOut(trail), Create(curve), run_time=0.9)

    # ============================================================ 4
    def s4_fit(self):
        self.section("4", "Fit a Line, Then Check the Residuals")
        self.concept([
            f"{mono('stats.linregress(x, y)')} gives the least-squares",
            f"{mono('slope')}, {mono('intercept')} and {mono('rvalue')}.",
            f"Prediction: {mono('y_fit = slope * x + intercept')}",
            f"<b>Residual</b> = measured - predicted: {mono('y - y_fit')}",
            f"R squared = {mono('rvalue**2')}: 1 is perfect, 0 explains nothing.",
            "Predicting outside the data (extrapolation) is risky.",
        ], notes=nbn(28))

        self.chunk('''
            from scipy import stats
            T_C = np.array([0, 50, 100, 150, 200, 250, 300.0])
            mV = np.array([0.0, 2.1, 4.0, 6.2, 8.2, 10.3, 12.3])
            print(T_C.size, "calibration points")
        ''', notes="A thermocouple calibration: temperature in C, output in mV.")
        self.chunk('''
            fit = stats.linregress(T_C, mV)
            print(f"slope {fit.slope:.4f} mV/C, R^2 {fit.rvalue**2:.4f}")
        ''', notes="The slope has units (mV per C) and is the sensor's sensitivity. R squared is 0.9999.")
        self.chunk('''
            y_fit = fit.slope * T_C + fit.intercept
            print("residuals", (mV - y_fit).round(2))
        ''', notes="Residuals are what the line fails to explain. For a least-squares line with an intercept "
                   "they sum to zero, so they scatter on both sides of the line.")
        self.plot_chunk('''
            plt.figure(figsize=(6, 4.5))
            plt.scatter(T_C, mV)
            plt.plot(T_C, y_fit)
            plt.xlabel("T (C)"); plt.ylabel("output (mV)")
        ''', last=True, notes="The fitted line through the points looks perfect. The residuals check it.")
        self.residual_drop()

        # three patterns
        self.visual_slide(notes=nbn(31))
        x = np.linspace(1, 10, 15)
        r = np.random.default_rng(2).normal(0, 1, 15)
        sign = (-1.0) ** np.arange(15)
        pats = [("random band", "good fit", r, GREEN),
                ("U or arch", "data are curved", 0.5 * (x - 5.5) ** 2 - 3, RED),
                ("funnel", "spread grows", sign * x * (0.6 + 0.4 * abs(r)) / 3, ACCENT)]
        head = tx("residual plot: plt.scatter(x, y - y_fit) and plt.axhline(0)", 19, MUTED, MONO)
        head.move_to([0, 2.45, 0])
        for i, (name, mean, res, col) in enumerate(pats):
            cx = -3.35 + 3.35 * i
            m = max(abs(res)) * 1.15
            pl = Plot(cx, -0.1, 3.2, 3.4, (0.3, 10.7), (-m, m), xticks=[], yticks=[], left=0.1, bottom=0.1,
                      right=0.1, top=0.1)
            g = VGroup(pl.axes(), pl.line([0.3, 10.7], [0, 0], MUTED, 2.5), pl.dots(x, res, col, 0.08),
                       tx(name, 26, col, weight="BOLD").move_to([cx, -2.3, 0]),
                       tx(mean, 20).move_to([cx, -2.85, 0]))
            self.play(*([FadeIn(head)] if not i else []), FadeIn(g, shift=UP * 0.1), run_time=0.6)

        self.extrapolate()
        self.vapour()

    def residual_drop(self):
        T, mV, fit = self.ns["T_C"], self.ns["mV"], self.ns["fit"]
        pred = self.ns["y_fit"]
        res = mV - pred
        top = Plot(-0.1, 1.05, 9.4, 3.3, (-15, 315), (-1, 14), xticks=[0, 100, 200, 300], yticks=[0, 5, 10],
                   ylabel="mV", tick_size=13, bottom=0.35, left=0.95, top=0.1)
        low = Plot(-0.1, -1.85, 9.4, 2.6, (-15, 315), (-0.15, 0.15), xticks=[0, 50, 100, 150, 200, 250, 300],
                   yticks=[-0.1, 0, 0.1], ytl=["-0.1", "0", "0.1"], xlabel="T (C)", ylabel="residual",
                   tick_size=13, bottom=0.62, left=0.95, top=0.1)
        mag = 20.0
        g = VGroup(top.frame(), top.line([0, 300], [fit.intercept, fit.slope * 300 + fit.intercept], BLUE, 3.5),
                   top.dots(T, mV, BLUE, 0.07))
        sticks = VGroup(*[Line(top.p(x, p), top.p(x, p + e * mag), color=GREEN if e > 0 else RED, stroke_width=7)
                          for x, p, e in zip(T, pred, res)])
        self.visual_slide(notes="A residual is the vertical gap between a point and the line. Green: the point "
                                "is above the line. Red: below. The sticks are drawn 20 times too long.")
        cap = self.say("residual sticks, drawn 20 times too long so you can see them", y=-3.3)
        self.play(FadeIn(g), run_time=0.5)
        self.play(LaggedStart(*[Create(s) for s in sticks], lag_ratio=0.2), FadeIn(cap), run_time=1.3)
        self.step("Move each residual down onto a zero line: that is the residual plot.")
        zero = low.line([-15, 315], [0, 0], MUTED, 2.5)
        new = VGroup(*[Line(low.p(x, 0), low.p(x, e), color=GREEN if e > 0 else RED, stroke_width=7)
                       for x, e in zip(T, res)])
        self.play(FadeOut(cap), FadeIn(low.frame()), Create(zero), run_time=0.6)
        self.play(*[ReplacementTransform(s.copy(), n) for s, n in zip(sticks, new)], run_time=1.4)
        self.play(FadeIn(low.dots(T, res, ACCENT, 0.08)), run_time=0.4)

    def extrapolate(self):
        T, mV, fit = self.ns["T_C"], self.ns["mV"], self.ns["fit"]
        f = lambda t: fit.slope * t + fit.intercept  # noqa: E731
        self.visual_slide(notes="Extrapolation: the line will return a number for 1000 C, but nothing in the data "
                                "supports it.")
        pl = Plot(0, -0.2, 9.6, 5.2, (0, 1100), (0, 46), xticks=[0, 300, 600, 1000], xlabel="T (C)",
                  ylabel="output (mV)")
        data = pl.line([0, 300], [f(0), f(300)], BLUE, 4)
        msg = self.say("the data stop at 300 C", y=2.7, color=BLUE, size=24)
        self.play(FadeIn(pl.frame()), Create(data), FadeIn(pl.dots(T, mV, BLUE, 0.07)), FadeIn(msg), run_time=0.9)
        self.step("The line carries on, but no measurement supports it out there.")
        a, b = pl.p(300, 0), pl.p(1100, 46)
        zone = Rectangle(width=b[0] - a[0], height=b[1] - a[1], fill_color=RED, fill_opacity=0.12,
                         stroke_width=0).move_to((a + b) / 2)
        nod = tx("no data", 30, RED, weight="BOLD").move_to(pl.p(560, 37))
        ext = pl.line([300, 1000], [f(300), f(1000)], ACCENT, 4, dashed=True)
        msg2 = self.say("extrapolation: a number, but nothing supports it", y=2.7, color=RED, size=24)
        self.play(FadeIn(zone), FadeIn(nod), Create(ext), FadeOut(msg), FadeIn(msg2), run_time=1.1)
        d = Dot(pl.p(1000, f(1000)), radius=0.1, color=ACCENT)
        q = tx("?", 64, ACCENT, weight="BOLD").next_to(d, DOWN, buff=0.2)
        v = tx(f"{f(1000):.0f} mV at 1000 C ?", 20, ACCENT).next_to(q, DOWN, buff=0.15).shift(LEFT * 0.6)
        self.play(FadeIn(d, scale=2), FadeIn(q), FadeIn(v), run_time=0.6)

    def vapour(self):
        run_cell('''T = np.arange(20, 101, 10.0)
Psat = np.array([2.3, 4.2, 7.4, 12.3, 19.9, 31.2, 47.4, 70.1, 101.3])
f = stats.linregress(T, Psat)''', self.ns)
        T, P, f = self.ns["T"], self.ns["Psat"], self.ns["f"]
        line = f.slope * T + f.intercept
        res = P - line

        def build(ytop):
            pl = Plot(0, -0.75, 9.2, 4.3, (15, 105), (-22, 108), xticks=list(range(20, 101, 20)),
                      yticks=[0, 50, 100], xlabel="T (C)", ylabel="P sat (kPa)", title=f"straight-line fit, "
                      f"R^2 = {f.rvalue**2:.3f}", tick_size=14, fixed=True)
            g = VGroup(pl.frame(), pl.line([20, 100], [line[0], line[-1]], BLUE, 3.5), pl.dots(T, P, ACCENT, 0.09))
            g.pl = pl
            return g

        def reveal(g):
            pl = g.pl
            sticks = VGroup(*[Line(pl.p(x, q), pl.p(x, v), color=GREEN if v > q else RED, stroke_width=7)
                              for x, q, v in zip(T, line, P)])
            self.play(LaggedStart(*[Create(s) for s in sticks], lag_ratio=0.15), run_time=1.1)
            low = Plot(0, -0.75, 9.2, 4.3, (15, 105), (-18, 26), xticks=list(range(20, 101, 20)),
                       yticks=[-10, 0, 10, 20], xlabel="T (C)", ylabel="residual (kPa)",
                       title="residuals: a U shape, the data are curved", tick_size=14, fixed=True)
            new = VGroup(*[Line(low.p(x, 0), low.p(x, v), color=GREEN if v > 0 else RED, stroke_width=7)
                           for x, v in zip(T, res)])
            zero = low.line([15, 105], [0, 0], MUTED, 2.5)
            self.play(FadeOut(g), FadeIn(low.frame()), Create(zero),
                      *[ReplacementTransform(s, n) for s, n in zip(sticks, new)], run_time=1.3)
            self.play(FadeIn(low.dots(T, res, ACCENT, 0.09)), Create(low.line(T, res, ACCENT, 2.5, opacity=0.6)),
                      run_time=0.7)

        self.ask("ACTIVITY · DIAGNOSE THE FIT",
                 "A straight line through the vapour pressure of water, 20 to 100 C.\n"
                 "Residual pattern: random band, U shape, or funnel?", build, reveal, answer_notes=nbn(34),
                 think_y=-3.2)

        self.plot_chunk('''
            f = stats.linregress(T, Psat)
            plt.figure(figsize=(6, 4))
            plt.scatter(T, Psat - (f.slope * T + f.intercept))
            plt.axhline(0, color="k"); plt.title(f"R^2 = {f.rvalue**2:.3f}")
        ''', last=True, notes=nbn(34))

        self.visual_slide(notes="The fix is a curved model: fit ln(P) against 1/T in kelvin. Vapour pressure "
                                "rises exponentially (Antoine equation).")
        x = 1000 / (T + 273.15)
        lp = np.log(P)
        m, c = np.polyfit(x, lp, 1)
        r2 = np.corrcoef(x, lp)[0, 1] ** 2
        pl = Plot(0, -0.35, 8.8, 4.9, (2.6, 3.5), (0.4, 5), xticks=[2.6, 2.8, 3.0, 3.2, 3.4], yticks=[1, 2, 3, 4, 5],
                  xlabel="1000 / T  (1/K)", ylabel="ln(Psat)")
        head = self.say("the fix: a model that fits the curve", y=2.65, color=INK, size=25)
        self.play(FadeIn(pl.frame()), FadeIn(head), run_time=0.5)
        self.play(FadeIn(pl.dots(x, lp, ACCENT, 0.09)), run_time=0.5)
        self.play(Create(pl.line([x[-1], x[0]], [m * x[-1] + c, m * x[0] + c], GREEN, 3.5)), run_time=0.8)
        self.play(FadeIn(tx(f"almost straight, R^2 = {r2:.4f}", 23, GREEN, weight="BOLD")
                         .move_to(pl.p(3.2, 4.3))), run_time=0.4)

    # ============================================================ 5
    def legend_knn(self):
        return VGroup(VGroup(marker("o", BLUE, 0.1), self.txt("normal", 16, INK)).arrange(RIGHT, buff=0.12),
                      VGroup(marker("o", RED, 0.1), self.txt("high", 16, INK)).arrange(RIGHT, buff=0.12)
                      ).arrange(RIGHT, buff=0.5)

    def tick_labels(self, row, drop=0.4):
        return VGroup(*[self.txt(str(v), 14, MUTED).move_to(row.xm(v) + DOWN * drop)
                        for v in range(self.LO, self.HI + 1, 5)])

    def s5_knn(self):
        self.section("5", "k-NN: What k Counts")
        self.concept([
            "To classify a new sample, k-NN finds the <b>k training</b>",
            "<b>samples nearest</b> to it and takes a <b>majority vote</b>.",
            f"{mono('k')} is the number of <b>neighbours that vote</b>,",
            "not classes, not features.",
            "Two classes: choose an <b>odd</b> k, so the vote cannot tie.",
        ], notes=nbn(39))

        self.chunk('''
            from sklearn.neighbors import KNeighborsClassifier
        ''', notes="Import the classifier.")

        def data_vis():
            row = self.numline(8.0)
            lab = self.caption("reactor temperature (K): six training readings", size=18).next_to(row, DOWN, buff=0.5)
            g = VGroup(row, lab, self.legend_knn().next_to(lab, DOWN, buff=0.2))
            return g

        self.chunk('''
            X1 = [[340], [345], [350], [358], [362], [365]]
            y1 = ["normal", "normal", "normal", "high", "high", "high"]
            print(len(X1), "rows, 1 feature, 2 classes")
        ''', visual=data_vis, notes="Two classes (normal, high), one feature (temperature).")

        def loop_vis():
            rows = VGroup(*[self.numline(4.8, labels=False, k_label=f"k = {k}") for k in (1, 3, 5)])
            rows.arrange(DOWN, buff=0.36, aligned_edge=LEFT)
            x = rows[0].xm(352)[0]
            q = DashedLine(np.array([x, rows[0].line.get_y() + 0.28, 0]),
                           np.array([x, rows[2].line.get_y() - 0.2, 0]), ACCENT, 2.5)
            ql = self.txt("352", 16, ACCENT, weight="BOLD").next_to(q, UP, buff=0.04)
            labs = self.tick_labels(rows[2], 0.36)
            space = Line(ORIGIN, RIGHT * 1.9, stroke_opacity=0).next_to(rows, RIGHT, buff=0)
            g = VGroup(rows, q, ql, labs, space)
            g.rows = list(rows)
            return g

        def loop_after(v):
            anims = []
            for k, row in zip((1, 3, 5), v.rows):
                anims += self.vote_marks(row, 352, k)
            return anims

        self.chunk('''
            for k in [1, 3, 5]:
                model = KNeighborsClassifier(n_neighbors=k).fit(X1, y1)
                print(k, model.predict([[352]]))
        ''', visual=loop_vis, after=loop_after, notes=nbn(39), code_size=21)

        def trace_vis():
            row = self.numline(8.0, q=355, labels=False)
            spacer = Dot(row.line.get_center() + DOWN * 1.8, radius=0.001).set_opacity(0)
            g = VGroup(row, self.tick_labels(row, 0.32), spacer)
            g.row = row
            return g

        def trace_after(v):
            row = v.row
            bars = VGroup()
            for i, x in enumerate(row.X1):
                lo, hi = sorted([x, 355])
                lvl = row.line.get_y() - 0.62 - 0.21 * i
                bar = Line([row.xm(lo)[0], lvl, 0], [row.xm(hi)[0], lvl, 0],
                           stroke_color=RED if row.y1[i] == "high" else BLUE, stroke_width=6)
                lab = self.txt(str(abs(x - 355)), 14, INK, weight="BOLD").next_to(
                    bar, LEFT if x < 355 else RIGHT, buff=0.1)
                bars.add(VGroup(bar, lab))
            self.play(LaggedStart(*[FadeIn(b) for b in bars], lag_ratio=0.2), run_time=1.0)
            near, n, h = self.nearest(355, 3)
            rings = VGroup(*[Circle(radius=0.19, color=ACCENT, stroke_width=3.5).move_to(row.pts[i]) for i in near])
            tally = VGroup(self.txt(f"high {h}", 18, RED, weight="BOLD"), self.txt(f"normal {n}", 18, BLUE,
                           weight="BOLD"), self.txt("→ high", 18, ACCENT, weight="BOLD")).arrange(DOWN, buff=0.12)
            tally.move_to([row.xm(339)[0], row.line.get_y() - 1.3, 0])
            return [Create(rings), FadeIn(tally)]

        self.chunk('''
            m3 = KNeighborsClassifier(n_neighbors=3).fit(X1, y1)
            print(m3.predict([[355]]))
        ''', kind="predict", prompt="Same training data. With k = 3, classify 355 K by hand.",
            visual=trace_vis, after=trace_after, answer_notes=nbn(42))

        def tie_build(ytop):
            row = self.numline(8.6, q=355, labels=False)
            row.shift(UP * (-0.1 - row.line.get_y()))
            leg = self.legend_knn().move_to([0, -1.15, 0])
            g = VGroup(row, self.tick_labels(row, 0.45), leg)
            g.row = row
            return g

        def tie_reveal(g):
            row = g.row
            ring = lambda i: Circle(radius=0.22, color=ACCENT, stroke_width=4).move_to(row.pts[i])  # noqa: E731
            first = VGroup(ring(3), ring(2), ring(4))
            self.play(*[Create(c) for c in first], run_time=0.7)
            fourth = VGroup(*[DashedVMobject(ring(i), num_dashes=14) for i in (1, 5)])
            note = self.say("4th seat: 345 and 365 are both 10 away", y=-1.75, color=INK)
            self.play(Create(fourth), FadeIn(note), run_time=0.7)
            self.play(ReplacementTransform(fourth[0], ring(1)), FadeOut(fourth[1]), run_time=0.6)
            tally = VGroup(self.pill("normal 2", BLUE, 24), self.pill("high 2", RED, 24),
                           self.pill("TIE", ACCENT, 24)).arrange(RIGHT, buff=0.5).move_to([0, -2.4, 0])
            cap = self.say("two classes: pick an odd k", y=-3.15, color=ACCENT, size=24)
            self.play(FadeIn(tally), FadeIn(cap), run_time=0.6)

        self.ask("ACTIVITY · THINK", "Why is k = 4 a poor choice here?", tie_build, tie_reveal,
                 notes="The fourth neighbour of 355 K is 345 or 365, both 10 away.",
                 answer_notes="With k = 4 the vote can split 2 to 2 (the fourth neighbour is 345 or 365, both "
                              "10 away), a tie. scikit-learn breaks it silently (by label order), so the answer "
                              "is arbitrary; with two classes an odd k avoids that.")

        opts = ["(a) rows", "(b) samples to predict", "(c) classes", "(d) neighbours that vote"]

        def show_build(ytop):
            g = VGroup(*[self.card(s, 7.0, size=26, h=0.8) for s in opts]).arrange(DOWN, buff=0.25)
            g.move_to([0, ytop - 0.1, 0], aligned_edge=UP)
            return g

        def show_reveal(g):
            tick = tx("correct", 22, GREEN, weight="BOLD").next_to(g[3], RIGHT, buff=0.2)
            self.play(g[3].r.animate.set_stroke(GREEN, 5).set_fill(GREEN, 0.25), FadeIn(tick),
                      *[g[i].animate.set_opacity(0.35) for i in range(3)], run_time=0.8)

        self.ask("ACTIVITY · SHOW OF HANDS", "k is the number of ...", show_build, show_reveal,
                 answer_notes="Show of hands answer: (d). k is the number of neighbours that vote.",
                 think_y=-3.2)

    # ============================================================ 6
    def s6_workflow(self):
        self.section("6", "The Workflow, in Order")
        self.visual_slide(notes="The test set exists to measure performance on data the model has never seen.")
        tag = self.tag("CONCEPT").move_to([LEFT_X, self.top(), 0], aligned_edge=UL)
        rows = VGroup()
        for i, (a, b) in enumerate((("import", "the model"), ("split", "into training and test sets"),
                                    ("create", "the model (choose k here)"), ("fit", "on the training rows only"),
                                    ("score", "on the test rows")), 1):
            n = self.box(f"{i}  {a}", ACCENT, w=2.4, h=0.65, size=21)
            t = tx(b, 24)
            row = VGroup(n, t).arrange(RIGHT, buff=0.35)
            rows.add(row)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.25).move_to([LEFT_X, tag.get_bottom()[1] - 0.3, 0],
                                                                 aligned_edge=UL)
        cap = self.say("the test set: data the model has never seen", y=-3.15, color=GREEN, size=23)
        self.play(FadeIn(tag), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows], lag_ratio=0.3),
                  run_time=1.4)
        self.play(FadeIn(cap), run_time=0.3)

        def st(i):
            return lambda: self.strip(i)

        self.chunk('''
            from sklearn.model_selection import train_test_split
        ''', visual=st(1), notes="Step 1: import. The classifier was imported in Section 5.")

        def batches():
            pl = Plot(0, 0, 7.0, 2.5, (145, 255), (0.7, 6.3), xticks=[150, 200, 250], yticks=[1, 3, 5],
                      xlabel="T (C)", ylabel="time (h)", tick_size=13, bottom=0.55, left=0.8, top=0.1)
            rng = np.random.default_rng(3)
            X = rng.uniform([150, 1], [250, 6], (80, 2))
            ok = X[:, 0] + 5 * X[:, 1] > 215
            dots = VGroup(*[Dot(pl.p(a, b), radius=0.06, color=GREEN if o else RED) for (a, b), o in zip(X, ok)])
            leg = VGroup(self.badge("pass", GREEN, 15), self.badge("fail", RED, 15)).arrange(DOWN, buff=0.15)
            leg.next_to(pl.frame(), RIGHT, buff=0.2)
            return VGroup(pl.frame(), dots, leg)

        self.chunk('''
            rng = np.random.default_rng(3)
            X = rng.uniform([150, 1], [250, 6], (80, 2))
            y = np.where(X[:, 0] + 5 * X[:, 1] > 215, "pass", "fail")
            print(X.shape, y[:3])
        ''', visual=batches, notes="Invented data: a batch passes when calcined hot enough for long enough. Two "
                                   "classes.", code_size=21)
        self.chunk('''
            X_tr, X_te, y_tr, y_te = train_test_split(X, y, random_state=0)
            print(X_tr.shape, X_te.shape)
        ''', visual=st(2), notes="Step 2: split. Four arrays in a fixed order: X train, X test, y train, y test. "
                                 "The default is a 75/25 split.")
        self.split_dots()
        self.chunk('''
            cat = KNeighborsClassifier(n_neighbors=5)
            print(cat.n_neighbors, "neighbours vote")
        ''', visual=st(3), notes="Step 3: create. Two classes, so k = 5 (odd). Nothing has been learned yet.")
        self.chunk('''
            cat.fit(X_tr, y_tr)
            print(cat.n_samples_fit_, "rows learned")
        ''', visual=st(4), notes="Step 4: fit gets the _tr pair only.")
        self.chunk('''
            print(f"test accuracy {cat.score(X_te, y_te):.2f}")
        ''', visual=st(5), notes=nbn(46))
        self.pipeline()

        lines = ["(a) print(clf.score(Xd_te, yd_te))", "(b) from sklearn.neighbors import KNeighborsClassifier",
                 "(c) clf.fit(Xd_tr, yd_tr)", "(d) Xd_tr, Xd_te, yd_tr, yd_te = train_test_split(Xd, yd)",
                 "(e) clf = KNeighborsClassifier(n_neighbors=3)", "(f) print(clf.score(Xd_tr, yd_tr))",
                 "(g) clf.fit(Xd, yd)"]

        def build(ytop):
            g = VGroup(*[self.card(s, 8.0, size=18, h=0.48) for s in lines]).arrange(DOWN, buff=0.1)
            g.move_to([0, ytop + 0.05, 0], aligned_edge=UP)
            return g

        def reveal(g):
            y0 = g[0].get_y()
            x0 = -0.85
            order = [1, 3, 4, 2, 0]  # b d e c a
            anims = [g[i].animate.move_to([0, y0 - 0.56 * k, 0]) for k, i in enumerate(order)]
            anims += [g[5].animate.stretch_to_fit_width(5.2).move_to([-2.0, y0 - 3.15, 0]),
                      g[6].animate.stretch_to_fit_width(5.2).move_to([-2.0, y0 - 3.75, 0])]
            self.play(*anims, run_time=1.6)
            self.play(*[g[i].r.animate.set_stroke(GREEN, 3) for i in order], run_time=0.4)
            extra = VGroup()
            for i, why in ((5, "scores on training rows"), (6, "fits on all data")):
                # redraw so the stretched card keeps normal text
                c = self.card(lines[i], 5.2, color=RED, size=18, h=0.48).move_to(g[i])
                self.remove(g[i])
                self.add(c)
                strike = Line(c[1].get_left(), c[1].get_right(), color=RED, stroke_width=4)
                extra.add(strike, tx(why, 19, RED, weight="BOLD").next_to(c, RIGHT, buff=0.25))
            self.play(Create(extra[0]), Create(extra[2]), FadeIn(extra[1]), FadeIn(extra[3]), run_time=0.9)

        self.ask("ACTIVITY · PUT THE LINES IN ORDER",
                 "A dryer-fault classifier, shuffled. Two lines should not be used.",
                 build, reveal, answer_notes=nbn(48), think_y=-3.3)

        def vote_build(ytop):
            head = tx("n_neighbors=4, classes pass and fail", 22, INK, MONO).move_to([0, ytop - 0.4, 0])
            voters = VGroup(*[Circle(radius=0.45, color=MUTED, stroke_width=3, fill_color=PANEL, fill_opacity=1)
                              for _ in range(4)]).arrange(RIGHT, buff=0.5).move_to([0, -0.3, 0])
            qs = VGroup(*[tx("?", 30, MUTED).move_to(v) for v in voters])
            return VGroup(head, voters, qs)

        def vote_reveal(g):
            v, q = g[1], g[2]
            self.play(*[c.animate.set_fill(GREEN if i < 2 else RED, 0.85).set_stroke(GREEN if i < 2 else RED)
                        for i, c in enumerate(v)], FadeOut(q), run_time=0.7)
            tally = VGroup(self.pill("pass 2", GREEN, 24), self.pill("fail 2", RED, 24),
                           self.pill("TIE", ACCENT, 24)).arrange(RIGHT, buff=0.5).move_to([0, -1.75, 0])
            cap = self.say("No: an even k can tie. Use an odd value.", y=-2.75, color=ACCENT, size=25)
            self.play(FadeIn(tally), FadeIn(cap), run_time=0.6)

        self.ask("ACTIVITY · COLD CALL", "Would n_neighbors=4 be fine for pass/fail?", vote_build, vote_reveal,
                 answer_notes="Wanted: no, an even k can tie; use an odd value.")

    def split_dots(self):
        from sklearn.model_selection import train_test_split
        tr, te = train_test_split(np.arange(80), random_state=0)
        self.visual_slide(notes="80 batches, one dot each. The split shuffles them and holds back a quarter.")
        dots = VGroup(*[Dot(radius=0.11, color=MUTED) for _ in range(80)]).arrange_in_grid(8, 10, buff=0.2)
        dots.move_to([0, 0, 0])
        head = self.say("80 batches, one dot each", y=2.4, color=INK, size=26)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(d, scale=1.5) for d in dots], lag_ratio=0.01), run_time=1.0)
        train = VGroup(*[Dot(radius=0.11, color=BLUE) for _ in tr]).arrange_in_grid(10, 6, buff=0.2)
        train.move_to([-2.4, -0.2, 0])
        test = VGroup(*[Dot(radius=0.11, color=ACCENT) for _ in te]).arrange_in_grid(10, 2, buff=0.2)
        test.move_to([2.6, -0.2, 0])
        self.play(*[ReplacementTransform(dots[i], d) for i, d in zip(tr, train)],
                  *[ReplacementTransform(dots[i], d) for i, d in zip(te, test)], FadeOut(head), run_time=1.6)
        a = tx("train: 60 rows", 26, BLUE, weight="BOLD").move_to([-2.4, 2.4, 0])
        b = tx("test: 20 rows", 26, ACCENT, weight="BOLD").move_to([2.6, 2.4, 0])
        self.play(FadeIn(a), FadeIn(b), run_time=0.5)

    def pipeline(self):
        self.visual_slide(notes="Fit sees the training rows only. The test rows stay outside until scoring.")

        def group(n, cols, color, label, x):
            d = VGroup(*[Dot(radius=0.07, color=color) for _ in range(n)]).arrange_in_grid(n // cols, cols, buff=0.1)
            d.move_to([x, 0.1, 0])
            return VGroup(d, tx(label, 22, color, weight="BOLD").move_to([x, -1.7, 0]))

        train = group(60, 6, BLUE, "train (60)", -3.9)
        test = group(20, 4, ACCENT, "test (20)", 3.9)
        model = self.box("model: k-NN, k = 5", PURPLE, w=3.2, h=1.4, size=20).move_to([0, 0.1, 0])
        self.play(FadeIn(train), FadeIn(test), FadeIn(model), run_time=0.6)
        a = self.arrow_(train[0].get_right(), model.get_left(), BLUE, 6)
        al = tx("fit", 26, BLUE, MONO, "BOLD").next_to(a, UP, buff=0.1)
        self.play(Create(a), FadeIn(al), run_time=0.7)
        b = self.arrow_(test[0].get_left(), model.get_right(), ACCENT, 6)
        bl = tx("score", 26, ACCENT, MONO, "BOLD").next_to(b, UP, buff=0.1)
        res = self.pill("test accuracy 0.90", GREEN, 24).move_to([0, -2.6, 0])
        self.play(Create(b), FadeIn(bl), run_time=0.7)
        self.play(FadeIn(res), run_time=0.5)

    # ============================================================ 7
    def s7_scores(self):
        self.section("7", "Training Score versus Test Score")
        self.concept([
            f"{mono('model.score(X, y)')} measures accuracy",
            "<b>on whatever rows you pass in</b>.",
            f"Rows used in {mono('fit')}: a <b>training</b> score. Optimistic.",
            "Rows held back by the split: a <b>test</b> score. Honest.",
            "No split at all? Then the score is a training score.",
        ], notes=nbn(52))

        self.chunk('''
            rng = np.random.default_rng(1)
            Xn = rng.normal(size=(200, 2))
            yn = rng.choice(["ok", "fault"], 200)
            print(Xn.shape, yn[:4])
        ''', notes="The labels are random, so there is nothing to learn.")

        Xn, yn = self.ns["Xn"], self.ns["yn"]
        col = [BLUE if v == "ok" else RED for v in yn]
        self.visual_slide(notes="All 200 real points. Blue and red are mixed everywhere: the sensor readings say "
                                "nothing about the label.")
        pl = Plot(-0.6, -0.35, 8.4, 5.3, (-3, 3), (-3, 3), xlabel="sensor 1", ylabel="sensor 2")
        pts = VGroup(*[Dot(pl.p(*q), radius=0.055, color=c) for q, c in zip(Xn, col) if max(abs(q)) < 2.95])
        leg = VGroup(self.badge("ok", BLUE, 18), self.badge("fault", RED, 18)).arrange(DOWN, buff=0.2)
        leg.next_to(pl.frame(), RIGHT, buff=0.3)
        head = self.say("coin-flip labels: an honest score is about 0.5", y=2.65, color=INK, size=24)
        self.play(FadeIn(pl.frame()), FadeIn(head), run_time=0.4)
        self.play(LaggedStart(*[FadeIn(p) for p in pts], lag_ratio=0.01), FadeIn(leg), run_time=1.2)

        self.chunk('''
            Xn_tr, Xn_te, yn_tr, yn_te = train_test_split(Xn, yn, random_state=0)
            print(Xn_tr.shape, Xn_te.shape)
        ''', notes="150 rows to fit, 50 rows to test.")
        self.chunk('''
            m1 = KNeighborsClassifier(n_neighbors=1).fit(Xn_tr, yn_tr)
            print(f"train {m1.score(Xn_tr, yn_tr):.2f}")
        ''', kind="predict", prompt="Random labels, k = 1, scored on the rows used in fit. What score?",
            answer_notes="1.00: with k = 1 every training point's nearest neighbour is itself.")
        self.neighbours_train()
        self.chunk('''
            print(f"test  {m1.score(Xn_te, yn_te):.2f}")
        ''', kind="predict", prompt="Same model, scored on the 50 held-back rows. What score?",
            answer_notes="Near chance: 0.42 with this seed.")
        self.neighbours_test()
        self.two_bars()
        self.judge()

    def window_plot(self):
        return Plot(-1.3, -0.25, 6.6, 5.4, (-0.8, 0.8), (-0.8, 0.8), xticks=[], yticks=[], left=0.15,
                    bottom=0.15, right=0.15, top=0.15)

    def neighbours_train(self):
        X, y = self.ns["Xn_tr"], self.ns["yn_tr"]
        self.visual_slide(notes="A zoom on part of the training data. Ask a training point for its nearest stored "
                                "neighbour and it finds itself, at distance zero.")
        pl = self.window_plot()
        keep = [i for i in range(len(X)) if max(abs(X[i])) < 0.75]
        col = lambda i: BLUE if y[i] == "ok" else RED  # noqa: E731
        dots = VGroup(*[Dot(pl.p(*X[i]), radius=0.09, color=col(i)) for i in keep])
        rings = VGroup(*[Circle(radius=0.16, color=ACCENT, stroke_width=3).move_to(d) for d in dots])
        side = VGroup(tx("zoom: training points", 20, MUTED), tx("nearest neighbour", 24, ACCENT),
                      tx("of a training point:", 24, ACCENT), tx("ITSELF", 34, ACCENT, weight="BOLD")
                      ).arrange(DOWN, buff=0.18).move_to([3.6, 0.6, 0])
        self.play(FadeIn(pl.axes()), FadeIn(dots), run_time=0.6)
        self.play(LaggedStart(*[Create(r) for r in rings], lag_ratio=0.04), FadeIn(side), run_time=1.5)
        sc = self.pill("train 1.00", GREEN, 24).move_to([3.6, -1.5, 0])
        self.play(FadeIn(sc), run_time=0.4)

    def neighbours_test(self):
        X, y = self.ns["Xn_tr"], self.ns["yn_tr"]
        Xt, yt = self.ns["Xn_te"], self.ns["yn_te"]
        self.visual_slide(notes="Test points (squares) copy the label of their nearest training point. With "
                                "coin-flip labels that copy is wrong about half the time or more.")
        pl = self.window_plot()
        col = lambda v: BLUE if v == "ok" else RED  # noqa: E731
        tr = VGroup(*[Dot(pl.p(*X[i]), radius=0.08, color=col(y[i])) for i in range(len(X))
                      if max(abs(X[i])) < 0.75])
        links, squares = VGroup(), VGroup()
        wrong = []
        for q, lab in zip(Xt, yt):
            j = int(np.argmin(((X - q) ** 2).sum(1)))
            if max(abs(q)) > 0.72 or max(abs(X[j])) > 0.75:
                continue
            squares.add(Square(0.2, fill_color=col(lab), fill_opacity=1, stroke_color=INK, stroke_width=2.5)
                        .move_to(pl.p(*q)))
            bad = y[j] != lab
            links.add(Line(pl.p(*q), pl.p(*X[j]), color=RED if bad else GREEN, stroke_width=5))
            if bad:
                wrong.append(len(squares) - 1)
        side = VGroup(tx("squares: test points", 20, INK), tx("dots: training points", 20, INK),
                      tx("green link: match", 20, GREEN), tx("red link: miss", 20, RED)
                      ).arrange(DOWN, buff=0.22).move_to([3.6, 0.9, 0])
        self.play(FadeIn(pl.axes()), FadeIn(tr), FadeIn(side), run_time=0.6)
        self.play(FadeIn(squares), run_time=0.4)
        self.play(LaggedStart(*[Create(s) for s in links], lag_ratio=0.1), run_time=1.3)
        self.play(*[Indicate(squares[i], color=RED, scale_factor=1.5) for i in wrong], run_time=0.8)
        sc = self.pill("test 0.42", RED, 24).move_to([3.6, -1.3, 0])
        self.play(FadeIn(sc), run_time=0.4)

    def two_bars(self):
        self.visual_slide(notes=nbn(52))
        base, H = -2.2, 4.2
        axis = Line([-3.5, base, 0], [3.5, base, 0], color=MUTED, stroke_width=2.5)
        g = VGroup(axis)
        for x, v, lab, col in ((-1.6, 1.00, "train", GREEN), (1.6, 0.42, "test", RED)):
            r = Rectangle(width=1.5, height=H * v, fill_color=col, fill_opacity=0.85, stroke_width=0)
            r.move_to([x, base + H * v / 2, 0])
            g.add(r, tx(f"{v:.2f}", 28, P["on_green"], MONO, "BOLD").move_to([x, base + 0.45, 0]),
                  tx(lab, 24).move_to([x, base - 0.35, 0]))
        chance = DashedVMobject(Line([-3.5, base + H * 0.5, 0], [3.5, base + H * 0.5, 0], color=ACCENT,
                                     stroke_width=4), num_dashes=40)
        cl = tx("chance 0.5", 20, ACCENT).next_to(chance, RIGHT, buff=0.15)
        cap = self.say("the gap is the warning sign", y=-3.15, color=ACCENT, size=27)
        self.play(FadeIn(g, shift=UP * 0.2), run_time=0.8)
        self.play(Create(chance), FadeIn(cl), FadeIn(cap), run_time=0.7)

    def judge(self):
        src = '''
            Xc_tr, Xc_te, yc_tr, yc_te = train_test_split(Xc, yc)
            model = KNeighborsClassifier(n_neighbors=3)
            model.fit(Xc_tr, yc_tr)
            print(model.score(Xc_tr, yc_tr))
        '''

        def hl(code, line, color):
            rows = code.code_lines
            gap = (rows[0].get_y() - rows[3].get_y()) / 3
            return Rectangle(width=code.width - 0.12, height=gap, fill_color=color, fill_opacity=0.2,
                             stroke_color=color, stroke_width=3).move_to(
                [code.get_x(), rows[0].get_y() - gap * (line - 1), 0])

        self.new_slide(notes="An AI assistant says: This prints the accuracy on new compressors.")
        head = self.question("ACTIVITY · JUDGE THE CLAIM",
                             'An AI assistant says: "This prints the accuracy on new compressors."\n'
                             "Right or wrong? Which rows is the score measured on?")
        code = self.code_at(src, y=head.get_bottom()[1] - 0.35)
        th = self.think(-2.2)
        self.play(FadeIn(head), FadeIn(code), FadeIn(th), run_time=0.5)
        self.next_slide(notes=nbn(54))
        r1, r3 = hl(code, 4, RED), hl(code, 3, BLUE)
        verdict = self.pill("Wrong: training rows", RED, 26).move_to([0, code.get_bottom()[1] - 0.65, 0])
        why = self.say("score gets Xc_tr, yc_tr: the same rows as fit", y=verdict.get_y() - 0.75, color=INK)
        self.play(FadeOut(th), Create(r3), Create(r1), run_time=0.6)
        self.play(FadeIn(verdict), FadeIn(why), run_time=0.5)
        self.next_slide(notes="Fix one line: print(model.score(Xc_te, yc_te)).")
        new = self.code_at(src.replace("score(Xc_tr, yc_tr)", "score(Xc_te, yc_te)"), y=code.get_top()[1])
        g1 = hl(new, 4, GREEN)
        ok = self.pill("Fixed: test rows", GREEN, 26).move_to(verdict)
        why2 = self.say("change one line: score on Xc_te, yc_te", y=why.get_y(), color=INK)
        self.play(FadeOut(r3), ReplacementTransform(r1, g1), ReplacementTransform(code, new),
                  ReplacementTransform(verdict, ok), ReplacementTransform(why, why2), run_time=0.9)
        self.add(new, g1)

        def build(ytop):
            c = self.code_at('''
                model.fit(Xc, yc)
                print(model.score(Xc, yc))
            ''', y=ytop - 0.1)
            return VGroup(c)

        def reveal(g):
            v = self.pill("Still a training score", RED, 26).move_to([0, g.get_bottom()[1] - 0.6, 0])
            self.play(FadeIn(v), run_time=0.5)
            fixed = self.code_at('''
                Xc_tr, Xc_te, yc_tr, yc_te = train_test_split(Xc, yc)
                model.fit(Xc_tr, yc_tr)
                print(model.score(Xc_te, yc_te))
            ''', y=v.get_bottom()[1] - 0.3)
            lab = tx("split, fit on train, score on test", 21, GREEN, weight="BOLD")
            lab.next_to(fixed, DOWN, buff=0.25)
            self.check_fit(lab, "nosplit")
            self.play(FadeIn(fixed, shift=UP * 0.1), FadeIn(lab), run_time=0.8)

        self.ask("ACTIVITY · COLD CALL", "What if there were no split at all?", build, reveal,
                 answer_notes="Still a training score. The fix then needs three lines: split, fit on the training "
                              "pair, score on the test pair.", think_y=-2.4)

    # ============================================================ recap
    def recap(self):
        self.next_slide(notes="Recap: seven things to know.")
        self.clear_body()
        self.drop_header()
        h = tx("Recap: Seven Things to Know", 34, ACCENT, weight="SEMIBOLD").move_to([0, 3.15, 0])
        self.play(FadeIn(h), run_time=0.5)

        def sw(*m):
            return VGroup(*m)

        def i_fmt():
            line = DashedVMobject(Line(LEFT * 0.4, RIGHT * 0.4, color=BLUE, stroke_width=4), num_dashes=5)
            return sw(line, *[Square(0.14, fill_color=BLUE, fill_opacity=1, stroke_width=0).move_to(RIGHT * x)
                              for x in (-0.4, 0, 0.4)])

        def i_panels():
            return sw(*[Rectangle(width=0.4, height=0.45, color=GREEN, stroke_width=3).move_to(RIGHT * x)
                        for x in (-0.24, 0.24)])

        def poly(pts, col, w=4):
            return VGroup(*[Line(a, b, color=col, stroke_width=w) for a, b in zip(pts[:-1], pts[1:])])

        def i_roll():
            zz = poly([RIGHT * x + UP * y for x, y in zip(np.linspace(-0.4, 0.4, 7),
                                                          (-.2, .05, -.1, .12, -.02, .25, .12))], MUTED, 2)
            sm = poly([LEFT * 0.1 + DOWN * 0.08, RIGHT * 0.4 + UP * 0.16], ACCENT, 5)
            return sw(zz, sm)

        def i_res():
            return sw(*[Dot(RIGHT * x + UP * (1.6 * x * x - 0.15), radius=0.06, color=RED)
                        for x in np.linspace(-0.4, 0.4, 5)], Line(LEFT * 0.45, RIGHT * 0.45, color=MUTED))

        def i_knn():
            return sw(*[Dot(RIGHT * x, radius=0.1, color=c) for x, c in ((-0.3, BLUE), (0, RED), (0.3, RED))])

        def i_flow():
            return sw(*[Square(0.14, fill_color=ACCENT if i > 2 else MUTED, fill_opacity=1, stroke_width=0)
                        .move_to(RIGHT * (i * 0.19 - 0.38)) for i in range(5)])

        def i_score():
            return sw(Rectangle(width=0.25, height=0.45, fill_color=GREEN, fill_opacity=1, stroke_width=0)
                      .move_to(LEFT * 0.18),
                      Rectangle(width=0.25, height=0.2, fill_color=RED, fill_opacity=1, stroke_width=0)
                      .move_to(RIGHT * 0.18 + DOWN * 0.125))

        items = [
            (i_fmt, [f'{mono(chr(34) + "s--" + chr(34))}: squares + dashed; {mono(chr(34) + "s" + chr(34))}: '
                     "no line.", "Data, plot, labels, show() last."]),
            (i_panels, [f"{mono('subplots(1, 2)')} side by side, {mono('(2, 1)')} stacked;",
                        f"each {mono('ax[i]')} gets its own labels."]),
            (i_roll, [f"{mono('rolling(n).mean()')}: smoother, lags,", "first <b>n - 1</b> values NaN."]),
            (i_res, ["Residual = measured - predicted.", "Random band: good. U or arch: curved data."]),
            (i_knn, ["k = number of neighbours that vote;", "odd k for two classes."]),
            (i_flow, ["import, split, create,", "<b>fit on train</b>, <b>score on test</b>."]),
            (i_score, ["Score on the fitted rows = training score,", "not a test score."]),
        ]
        for i, (icon, text) in enumerate(items):
            if i:
                self.step("Ask the class to say the next point before it appears.")
            y = 2.3 - 0.9 * i
            ic = icon()
            ic.move_to([-4.2, y, 0])
            n = tx(str(i + 1), 24, ACCENT, MONO, "BOLD").move_to([-3.35, y, 0])
            t = VGroup(*[self.note(s, size=24) for s in text]).arrange(DOWN, aligned_edge=LEFT, buff=0.08)
            t.move_to([-2.9, y, 0], aligned_edge=LEFT)
            if t.get_right()[0] > FW / 2 - 0.3:
                print("!!! LAYOUT OVERFLOW recap", i)
            self.play(FadeIn(ic), FadeIn(n), FadeIn(t, shift=RIGHT * 0.2), run_time=0.5)
