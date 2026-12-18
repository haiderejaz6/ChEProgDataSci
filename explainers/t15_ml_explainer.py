"""T15 Machine Learning: concept explainer (Manim + manim-slides).

Same style as the T8 and T9 explainers: one idea per slide, the code appears at
once, and its real output follows on the next click. What changes for this topic
is what gets pictured, and every picture is drawn in Manim from the data the
chunks really compute while the deck renders:

* the first-order response curve with its 63.2 % and 95 % points, and the three
  kinds of learning as small coloured cards;
* the pump scatter (vibration against bearing temperature) with a
  create / fit / predict / score strip that lights up step by step, and the new
  pumps dropping in and taking the colour of their k nearest neighbours;
* a k-NN number line: distance bars, the k nearest highlighted, and the vote
  tally, for k = 1, 3 and 5;
* handwritten digits as 8 x 8 pixel grids that flatten into 64 features, and the
  shapes of data, images and target;
* the 40-plant train/test split and the log-log fit, a grid of predicted digits
  with the misses outlined, a confusion matrix with precision and recall bars,
  ten k-fold strips with their scores, a model comparison with error bars, and
  the 1000-dot accuracy trap.

Chunks run in one namespace, like a notebook kernel, so later chunks use earlier
names. A chunk's visual goes beside the code (chunk(..., beside=True)) when it
is a plot, and above it otherwise.

    EXPLAINER_THEME=dark  manim-slides render t15_ml_explainer.py T15MLExplainer
    EXPLAINER_THEME=light manim-slides render t15_ml_explainer.py T15MLExplainer

explainers/build.py renders both themes and writes the page that picks one.
"""

from __future__ import annotations

import sys
import textwrap
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from manim import (  # noqa: E402
    Arc, Arrow, Brace, Circle, DashedLine, Dot, GrowFromEdge, ManimColor, Polygon, Rectangle,
    ReplacementTransform, Star, Triangle, VMobject, interpolate_color,
)
from explainer_base import *  # noqa: E402,F401,F403 - shared frame, palette and building blocks
from explainer_base import ExplainerBase  # noqa: E402

warnings.filterwarnings("ignore")

DL, UR, DR = DOWN + LEFT, UP + RIGHT, DOWN + RIGHT
COLW = 5.7   # code column in a beside chunk
VISW = 4.0   # visual column in a beside chunk


class Plot(VGroup):
    """A framed plot area with ticks. plot.p(x, y) maps data to the screen (valid after moves and scaling)."""

    def __init__(self, w, h, xr, yr, xt=(), yt=(), xl="", yl="", fs=13, yfs=None, fill=OUT_BG):
        super().__init__()
        self.w, self.h, self.xr, self.yr = w, h, xr, yr
        self.frame = Rectangle(width=w, height=h, stroke_color=BORDER, stroke_width=1.8,
                               fill_color=fill, fill_opacity=1)
        self.add(self.frame)
        for v, lab in xt:
            pos = self.p(v, yr[0])
            self.add(Line(pos, pos + DOWN * 0.06, stroke_color=MUTED, stroke_width=1.2))
            self.add(Text(lab, font=MONO, font_size=fs, color=MUTED).next_to(pos, DOWN, buff=0.09))
        for v, lab in yt:
            pos = self.p(xr[0], v)
            self.add(Line(pos, pos + LEFT * 0.06, stroke_color=MUTED, stroke_width=1.2))
            self.add(Text(lab, font=MONO, font_size=yfs or fs, color=MUTED).next_to(pos, LEFT, buff=0.09))
        if xl:
            self.add(Text(xl, font=SANS, font_size=fs + 2, color=MUTED).next_to(self.frame, DOWN, buff=0.34 + fs / 100))
        if yl:
            self.add(Text(yl, font=SANS, font_size=fs + 2, color=MUTED).next_to(self.frame, UP, buff=0.1, aligned_edge=LEFT))

    def p(self, x, y):
        fx = (x - self.xr[0]) / (self.xr[1] - self.xr[0])
        fy = (y - self.yr[0]) / (self.yr[1] - self.yr[0])
        f = self.frame
        return f.get_corner(DL) + RIGHT * f.width * fx + UP * f.height * fy

    @property
    def s(self):
        return self.frame.width / self.w


def marker(kind, color, r=0.09, fill=0.85):
    if kind == "o":
        m = Circle(radius=r)
    elif kind == "^":
        m = Triangle().scale(r * 1.25)
    elif kind == "s":
        m = Square(side_length=r * 1.7)
    else:
        m = Star(outer_radius=r * 1.7)
    return m.set_fill(color, fill).set_stroke(color, 1.5)


def px(v, lo=0.0, hi=1.0):
    return (v - lo) / (hi - lo)


class T15MLExplainer(ExplainerBase):
    """T15: Machine Learning with scikit-learn, as a concept explainer."""

    FOOTER = "CHE-226  ·  T15 Machine Learning  ·  Concept explainer"

    # ============================================================ building blocks
    def badge(self, text, color, size=20):
        t = Text(text, font=MONO, font_size=size, color=color, weight="BOLD")
        r = RoundedRectangle(corner_radius=0.1, width=t.width + 0.3, height=t.height + 0.22,
                             fill_color=color, fill_opacity=0.15, stroke_color=color, stroke_width=2)
        t.move_to(r)
        return VGroup(r, t)

    def txt(self, s, size=18, color=INK, font=MONO, weight=None):
        kw = {"weight": weight} if weight else {}
        return Text(s, font=font, font_size=size, color=color, **kw)

    def arrow(self, a, b, color=MUTED, **kw):
        return Arrow(a, b, color=color, buff=0.08, stroke_width=3.5, max_tip_length_to_length_ratio=0.3, **kw)

    def box(self, text, color, w=None, h=0.7, size=20, fill=PANEL):
        t = Text(text, font=MONO, font_size=size, color=INK)
        r = RoundedRectangle(corner_radius=0.12, width=w or t.width + 0.4, height=h, fill_color=fill,
                             fill_opacity=1, stroke_color=color, stroke_width=2.2)
        t.move_to(r)
        return VGroup(r, t)

    def digit(self, img, cell=0.17):
        """An 8 x 8 image as pixel squares, darker = larger value (0 to 16)."""
        rows = VGroup()
        lo, hi = ManimColor(PANEL), ManimColor(INK)
        for r in range(8):
            row = VGroup()
            for c in range(8):
                v = float(img[r][c]) / 16.0
                row.add(Square(cell, fill_color=interpolate_color(lo, hi, v), fill_opacity=1,
                               stroke_color=BORDER, stroke_width=0.4))
            row.arrange(RIGHT, buff=0)
            rows.add(row)
        rows.arrange(DOWN, buff=0)
        rows.rows = rows.submobjects
        return rows

    def tile(self, img, pred, true, cell=0.075):
        d = self.digit(img, cell)
        bad = int(pred) != int(true)
        col = RED if bad else GREEN
        lab = VGroup(self.txt(str(pred), 17, col, weight="BOLD"), self.txt("/", 15, MUTED),
                     self.txt(str(true), 17, INK)).arrange(RIGHT, buff=0.05)
        lab.next_to(d, DOWN, buff=0.1)
        frame = SurroundingRectangle(VGroup(d, lab), color=RED if bad else BORDER, buff=0.07,
                                     corner_radius=0.06, stroke_width=3 if bad else 1)
        g = VGroup(frame, d, lab)
        g.frame = frame
        g.bad = bad
        return g

    def tag(self, s, color=ACCENT):
        return Text(s, font=MONO, font_size=16, color=color, weight="BOLD")

    # ---------------------------------------------------------------- chunk with a beside option
    def out_panel(self, lines, err, width, size=24):
        rows = VGroup()
        for k, ln in enumerate(lines):
            rows.add(Text(ln if ln.strip() else " ", font=MONO, font_size=size,
                          color=RED if (err and k == len(lines) - 1) else INK))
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
        rows.move_to(box.get_left() + RIGHT * 0.3, aligned_edge=LEFT).set_y(box.get_y())
        label = Text("Error" if err else "Out", font=MONO, font_size=16,
                     color=RED if err else GREEN, weight="BOLD")
        label.next_to(box, UP, buff=0.06, aligned_edge=LEFT)
        return VGroup(box, label, rows)

    def chunk(self, src, *, kind="demo", prompt="", notes="", answer_notes="", visual=None, after=None,
              beside=False, colw=COLW, out_right=False):
        """One code chunk: (visual) + code at once -> click -> real output (+ after-animations).

        beside=True puts the visual in the right column, code and output on the left.
        Otherwise the visual sits above the code and is scaled down to leave room for the output.
        """
        src = textwrap.dedent(src).strip("\n")
        lines, err = run_cell(src, self.ns)
        self.new_slide(notes=notes)
        y = self.top()
        intro = []
        if kind != "demo":
            label = {"predict": "ACTIVITY · PREDICT, THEN RUN", "bug": "ACTIVITY · SPOT THE BUG",
                     "cold": "ACTIVITY · COLD CALL", "trace": "ACTIVITY · TRACE THE VARIABLE",
                     "tps": "ACTIVITY · THINK-PAIR-SHARE"}[kind]
            q = self.note(prompt, size=24)
            if q.width > BODY_W:
                q.scale_to_fit_width(BODY_W)
            head = VGroup(self.tag(label), q).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
            head.move_to([LEFT_X, y, 0], aligned_edge=UL)
            intro.append(head)
            y = head.get_bottom()[1] - 0.3
        vis = visual() if visual is not None else None
        code = self.make_code(compact_comments(src))
        if beside:
            if code.width > colw:
                code.scale_to_fit_width(colw)
            code.move_to([LEFT_X, y, 0], aligned_edge=UL)
            btn = self.run_button(code)
            out = self.out_panel(lines, err, colw)
            out.shift(np.array([code.get_left()[0], btn.get_bottom()[1] - 0.35, 0]) - out[0].get_corner(UL))
            if vis is not None:
                visw = BODY_W - colw - 0.1
                if vis.width > visw:
                    vis.scale_to_fit_width(visw)
                room = y - (BOTTOM + 0.1)
                if vis.height > room:
                    vis.scale_to_fit_height(room)
                vis.move_to([FW / 2 - 0.45, y, 0], aligned_edge=UR)
                intro.append(vis)
        else:
            if code.width > BODY_W:
                code.scale_to_fit_width(BODY_W)
            code.move_to([0, 0, 0], aligned_edge=UP)
            btn = self.run_button(code)
            out = self.out_panel(lines, err, BODY_W)
            out.shift(np.array([0, btn.get_bottom()[1] - 0.35, 0]) - out[0].get_corner(UP))
            block = VGroup(code, btn, out)
            block_h = code.get_top()[1] - out[0].get_bottom()[1]
            if out_right and vis is not None:
                code.move_to([0, y, 0], aligned_edge=UP)
                btn = self.run_button(code)
                area_top = btn.get_bottom()[1] - 0.35
                vis.scale_to_fit_height(min(vis.height, area_top - BOTTOM - 0.1))
                vis.move_to([LEFT_X, area_top, 0], aligned_edge=UL)
                intro.append(vis)
                out = self.out_panel(lines, err, max(2.3, FW / 2 - 0.45 - vis.get_right()[0] - 0.3))
                out.shift(np.array([FW / 2 - 0.45, area_top - 0.1, 0]) - out[0].get_corner(UR))
                vis = vis if vis is not None else None
                block = VGroup()
                block_h = 0
            elif vis is not None:
                room = (y - BOTTOM) - block_h - 0.35
                if vis.height > room:
                    vis.scale_to_fit_height(max(room, 0.8))
                if vis.width > BODY_W:
                    vis.scale_to_fit_width(BODY_W)
                vis.move_to([0, y, 0], aligned_edge=UP)
                intro.append(vis)
                y = vis.get_bottom()[1] - 0.35
            if not out_right:
                block.shift(UP * (y - code.get_top()[1]))
        self.check_fit(out, f"chunk {src.splitlines()[0][:40]!r}")
        self.check_fit(code, "code")

        self.play(*[FadeIn(m) for m in intro], FadeIn(code, shift=UP * 0.1), FadeIn(btn), run_time=0.45)
        if kind != "demo":
            think = Text("Predict the output, then click" if kind != "tps" else "Discuss, then click",
                         font=SANS, font_size=20, color=MUTED, slant="ITALIC").move_to(out[0])
            self.play(FadeIn(think), run_time=0.25)
            self.next_slide(notes=answer_notes or notes)
            self.play(FadeOut(think), run_time=0.15)
        else:
            self.next_slide(notes=notes)
        self.play(Indicate(btn, color=GREEN, scale_factor=1.12), run_time=0.35)
        self.play(Create(out[0]), FadeIn(out[1]),
                  LaggedStart(*[FadeIn(r, shift=RIGHT * 0.12) for r in out[2]], lag_ratio=0.35),
                  run_time=min(0.5 + 0.2 * len(out[2]), 1.4))
        if after is not None:
            anims = after(vis)
            if anims:
                self.play(*anims, run_time=0.8)
        return code, out, vis

    def question_slide(self, label, prompt, build, answer_notes, reveal, notes=""):
        """A no-code activity: question + picture, think, click, answer."""
        self.new_slide(notes=notes or prompt)
        q = self.note(prompt, size=24)
        if q.width > BODY_W:
            q.scale_to_fit_width(BODY_W)
        head = VGroup(self.tag(label), q).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        head.move_to([LEFT_X, self.top(), 0], aligned_edge=UL)
        vis = build()
        vis.move_to([0, head.get_bottom()[1] - 0.35, 0], aligned_edge=UP)
        room = (head.get_bottom()[1] - 0.35) - (BOTTOM + 0.7)
        if vis.height > room:
            vis.scale_to_fit_height(room)
            vis.move_to([0, head.get_bottom()[1] - 0.35, 0], aligned_edge=UP)
        think = Text("Think, then click", font=SANS, font_size=20, color=MUTED, slant="ITALIC")
        think.move_to([0, BOTTOM + 0.3, 0])
        self.play(FadeIn(head), FadeIn(vis), FadeIn(think), run_time=0.5)
        self.next_slide(notes=answer_notes)
        self.play(FadeOut(think), run_time=0.15)
        reveal(vis)

    def sneak(self, code, title, lines, draw, notes=""):
        self.new_slide(notes=notes)
        tag = Text(f"SNEAK PEEK · {code} {title}", font=MONO, font_size=16, color=PURPLE, weight="BOLD")
        txt = VGroup(*[self.note(s, size=24) for s in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        if txt.width > BODY_W:
            txt.scale_to_fit_width(BODY_W)
        VGroup(tag, txt).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(
            [LEFT_X, self.top() - 0.1, 0], aligned_edge=UL)
        self.play(FadeIn(tag), LaggedStart(*[FadeIn(t, shift=RIGHT * 0.2) for t in txt], lag_ratio=0.25),
                  run_time=0.9)
        vis = draw()
        vis.move_to([0, txt.get_bottom()[1] - 0.45, 0], aligned_edge=UP)
        room = (txt.get_bottom()[1] - 0.45) - (BOTTOM + 0.1)
        if vis.height > room:
            vis.scale_to_fit_height(room)
            vis.move_to([0, txt.get_bottom()[1] - 0.45, 0], aligned_edge=UP)
        self.play(FadeIn(vis), run_time=0.8)
        return vis

    # ============================================================ the deck
    def construct(self):
        import os
        only = os.environ.get("T15_ONLY")  # development aid: render a few parts, e.g. T15_ONLY=s2_workflow
        parts = ["title_slides", "s1_what_is_ml", "s2_workflow", "s3_knn", "s4_digits", "s5_split", "class_break",
                 "s6_digit_classifier", "s7_confusion", "s8_kfold", "s9_compare", "s10_responsible", "recap"]
        for name in parts:
            if only and name not in only.split(","):
                continue
            getattr(self, name)()

    def title_slides(self):
        t15 = Text("T15", font=MONO, font_size=110, color=ACCENT, weight="BOLD")
        ttl = Text("Machine Learning with scikit-learn", font=SANS, font_size=44, color=INK, weight="SEMIBOLD")
        sub = Text("CHE-226  Programming and Data Science", font=SANS, font_size=24, color=MUTED)
        ed = Text("Concept explainer", font=MONO, font_size=22, color=GREEN)
        VGroup(t15, ttl, sub, ed).arrange(DOWN, buff=0.35).shift(UP * 0.3)
        self.play(FadeIn(t15, shift=DOWN * 0.3), FadeIn(ttl), run_time=0.8)
        self.play(FadeIn(sub), FadeIn(ed, shift=UP * 0.2), run_time=0.5)

        self.next_slide(notes="Learning objective: explain what it means for a model to learn from data, train and "
                              "test a classifier and a regressor with scikit-learn's fit/predict pattern, evaluate "
                              "them honestly with test sets, confusion matrices, and cross-validation, and question "
                              "a model's accuracy before trusting it with a safety decision. Teaches KA-01. Spans "
                              "two class meetings; see the class break partway through.")
        self.clear_body()
        head = Text("Learning objective", font=MONO, font_size=18, color=ACCENT, weight="BOLD")
        body = VGroup(*[self.note(s, size=26) for s in [
            "Explain what it means for a model to learn from data.",
            f"Train and test a classifier and a regressor: {mono('fit')}, {mono('predict')}, {mono('score')}.",
            "Evaluate honestly: test sets, confusion matrices, cross-validation.",
            "Question a model's accuracy before trusting it with a safety decision.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
        how = VGroup(*[self.note(s, size=22, color=MUTED) for s in [
            "Each idea gets a picture drawn from the real data: points, distances, pixels,",
            "folds. Then a short piece of code: click to <b>run it for real</b>.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        g = VGroup(head, body, how).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(ORIGIN)
        if g.width > BODY_W:
            g.scale_to_fit_width(BODY_W)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(b, shift=RIGHT * 0.2) for b in body], lag_ratio=0.25),
                  run_time=1.0)
        self.play(FadeIn(how), run_time=0.4)

        self.agenda("Agenda: This Class", [
            "1.  What is machine learning?",
            "2.  The scikit-learn workflow",
            "3.  k-nearest neighbors",
            "4.  A real dataset: handwritten digits",
            "5.  Training and test sets",
        ])

    # ------------------------------------------------------------ 1
    def s1_what_is_ml(self):
        self.section("1", "What Is Machine Learning?")
        self.concept([
            "A <b>model</b> maps inputs to an output.",
            "Physics sometimes gives that map as an equation.",
            "Machine learning <b>estimates</b> it from examples",
            "when no equation is available.",
        ], notes="A model maps inputs to an output. Physics sometimes gives that map as an equation; machine "
                 "learning estimates it from examples when no equation is available.")

        # known map vs learned map
        self.visual_slide(notes="The first-order response is a system whose map from input to output is known "
                                "exactly. Machine learning is for the many maps no one has written down, such as "
                                "product quality from dozens of sensor readings. Stress that machine learning "
                                "complements physics; it does not replace it.")

        def lane(y, title, tcol, inputs, mid, out_txt, caption, midcol):
            ttl = self.txt(title, 18, tcol, weight="BOLD").move_to([LEFT_X, y + 1.0, 0], aligned_edge=LEFT)
            ins = VGroup(*[self.badge(t, BLUE, 20) for t in inputs]).arrange(DOWN, buff=0.12)
            mid_box = self.box(mid, midcol, w=3.9, h=1.1, size=22)
            outb = self.badge(out_txt, GREEN, 20)
            row = VGroup(ins, mid_box, outb).arrange(RIGHT, buff=1.0).move_to([0, y, 0])
            a1 = self.arrow(ins.get_right(), mid_box.get_left(), tcol)
            a2 = self.arrow(mid_box.get_right(), outb.get_left(), tcol)
            cap = self.caption(caption, size=20).next_to(mid_box, DOWN, buff=0.18)
            return VGroup(ttl, ins, mid_box, outb, a1, a2, cap), mid_box

        top, tbox = lane(1.7, "PHYSICS: THE MAP IS KNOWN", BLUE, ["t"], "y = 1 − e^(−t/τ)", "y",
                         "written down as an equation", BLUE)
        bot, bbox = lane(-1.75, "MACHINE LEARNING: THE MAP IS LEARNED", ACCENT, ["T", "P", "flow"], "model",
                         "ŷ", "estimated from examples", ACCENT)
        ex = VGroup(*[self.txt(s_, 16, INK) for s_ in ["(x₁, y₁)", "(x₂, y₂)", "(x₃, y₃)", "…"]]).arrange(RIGHT, buff=0.3)
        exb = RoundedRectangle(corner_radius=0.1, width=ex.width + 0.4, height=ex.height + 0.3, fill_color=OUT_BG,
                               fill_opacity=1, stroke_color=GREEN, stroke_width=2).move_to(ex)
        ex_t = self.txt("examples: inputs + known outputs", 15, GREEN).next_to(exb, UP, buff=0.1)
        exg = VGroup(exb, ex, ex_t)
        exg.shift(np.array([bbox.get_x() + 1.2, -0.35, 0]) - exb.get_center())
        learn = self.arrow(exb.get_bottom() + RIGHT * 0.0, np.array([exb.get_x(), bbox.get_top()[1] + 0.02, 0]), GREEN)
        learn_l = self.txt("learn", 16, GREEN).next_to(learn, RIGHT, buff=0.12)
        self.play(FadeIn(top, shift=UP * 0.1), run_time=0.6)
        self.play(FadeIn(bot), run_time=0.6)
        self.play(FadeIn(exg, shift=DOWN * 0.2), run_time=0.4)
        self.play(Create(learn), FadeIn(learn_l), run_time=0.5)

        # code: time axis
        def times_vis():
            line = Line(LEFT * 4.2, RIGHT * 4.2, stroke_color=BORDER, stroke_width=2)
            ts = np.linspace(0, 25, 100)
            dots = VGroup(*[Dot(line.get_left() + RIGHT * 8.4 * (v / 25), radius=0.035, color=BLUE) for v in ts])
            labs = VGroup()
            for v in (0, 5, 10, 15, 20, 25):
                pos = line.get_left() + RIGHT * 8.4 * (v / 25)
                labs.add(self.txt(str(v), 15, MUTED).next_to(pos, DOWN, buff=0.16))
            tau = Line(UP * 0.0, UP * 0.5, stroke_color=ACCENT, stroke_width=3).move_to(
                line.get_left() + RIGHT * 8.4 * (5 / 25) + UP * 0.25)
            tl = self.txt("τ = 5 min", 17, ACCENT, weight="BOLD").next_to(tau, UP, buff=0.06)
            ul = self.txt("100 sample times, minutes after the step", 16, MUTED, font=SANS).next_to(labs, DOWN, buff=0.15)
            return VGroup(line, dots, labs, tau, tl, ul)

        self.chunk('''
            import numpy as np
            tau = 5.0                       # time constant, min
            t = np.linspace(0, 25, 100)     # min after step
            print(t.shape, t[-1])
        ''', visual=times_vis, notes="Make 100 time points from 0 to 25 minutes after a step change. tau, the time "
                                     "constant, is 5 minutes.")

        def resp_vis():
            t, y = self.ns["t"], self.ns["y"]
            pl = Plot(4.0, 3.2, (0, 25), (0, 1.05), [(0, "0"), (5, "5"), (10, "10"), (15, "15"), (20, "20"), (25, "25")],
                      [(0, "0"), (0.5, "0.5"), (1, "1")], "time (min)", "fraction of final change")
            curve = VMobject(stroke_color=BLUE, stroke_width=4)
            curve.set_points_as_corners([pl.p(a, b) for a, b in zip(t, y)])
            g = VGroup(pl, curve)
            g.pl = pl
            return g

        def resp_after(v):
            pl, tau = v.pl, self.ns["tau"]
            y = self.ns["y"]
            f1 = 1 - float(np.exp(-1))
            f3 = 1 - float(np.exp(-3))
            vl = DashedLine(pl.p(tau, 0), pl.p(tau, 1.05), color=MUTED, stroke_width=2.5)
            vl3 = DashedLine(pl.p(3 * tau, 0), pl.p(3 * tau, 1.05), color=MUTED, stroke_width=2.5)
            d1 = Dot(pl.p(tau, f1), radius=0.09, color=ACCENT)
            d3 = Dot(pl.p(3 * tau, f3), radius=0.09, color=GREEN)
            l1 = self.txt(f"{f1:.1%} at τ", 15, ACCENT, weight="BOLD").move_to(pl.p(10.2, 0.42))
            l3 = self.txt(f"{f3:.0%} at 3τ", 15, GREEN, weight="BOLD").move_to(pl.p(20.5, 0.78))
            return [Create(vl), Create(vl3), FadeIn(d1), FadeIn(d3), FadeIn(l1), FadeIn(l3)]

        self.chunk('''
            y = 1 - np.exp(-t / tau)
            print(y[:3].round(3), y[-1].round(3))
        ''', visual=resp_vis, after=resp_after, beside=True,
            notes="The first-order response: after a step change, the output covers 1 - exp(-t/tau) of the way to "
                  "its new value. It starts at 0 and settles near 1. The dashed lines mark one and three time "
                  "constants.")

        # three kinds of learning
        self.visual_slide(notes="Supervised learning learns from labeled examples, inputs paired with known outputs: "
                                "classification predicts a category (faulty or healthy, which digit), regression "
                                "predicts a number (a cost, a yield). Unsupervised learning finds structure without "
                                "labels, for example k-means clustering grouping operating data into regimes.")
        rng = np.random.default_rng(1)

        def card(title, col, sub1, sub2):
            frame = RoundedRectangle(corner_radius=0.15, width=3.0, height=3.9, fill_color=PANEL,
                                     fill_opacity=1, stroke_color=col, stroke_width=2.5)
            t = self.txt(title, 19, col, weight="BOLD").move_to(frame.get_top() + DOWN * 0.38)
            s1 = self.caption(sub1, size=17).move_to(frame.get_bottom() + UP * 0.78)
            s2 = self.caption(sub2, size=17).next_to(s1, DOWN, buff=0.08)
            area = Rectangle(width=2.6, height=1.9, stroke_color=BORDER, stroke_width=1.2, fill_color=OUT_BG,
                             fill_opacity=1).move_to(frame.get_center() + UP * 0.2)
            g = VGroup(frame, t, area, s1, s2)
            g.area = area
            return g

        c1 = card("CLASSIFICATION", BLUE, "predicts a category", "faulty or healthy")
        c2 = card("REGRESSION", GREEN, "predicts a number", "a cost, a yield")
        c3 = card("UNSUPERVISED", PURPLE, "finds structure", "k-means regimes")

        def to_area(area, xy, i):
            """map unit-square points into the card's drawing area."""
            return area.get_corner(DL) + RIGHT * area.width * xy[0] + UP * area.height * xy[1]

        a = rng.normal([0.28, 0.65], 0.09, (7, 2)).clip(0.06, 0.94)
        b = rng.normal([0.72, 0.35], 0.09, (7, 2)).clip(0.06, 0.94)
        xs = np.sort(rng.uniform(0.08, 0.92, 9))
        ys = 0.15 + 0.7 * xs + rng.normal(0, 0.06, 9)
        m, k = np.polyfit(xs, ys, 1)
        from sklearn.cluster import KMeans
        blobs = np.vstack([rng.normal(c, 0.07, (7, 2)) for c in ([0.25, 0.3], [0.7, 0.75], [0.78, 0.25])]).clip(0.06, 0.94)
        lab = KMeans(3, n_init=10, random_state=0).fit_predict(blobs)
        cards = VGroup(c1, c2, c3).arrange(RIGHT, buff=0.3).move_to(DOWN * 0.1)
        self.play(FadeIn(cards, lag_ratio=0.15), run_time=0.7)
        # drawings are created after arranging so they land inside the final areas
        cls_pts = VGroup(*[marker("o", BLUE, 0.06).move_to(to_area(c1.area, p, 0)) for p in a],
                         *[marker("^", RED, 0.06).move_to(to_area(c1.area, p, 0)) for p in b])
        bound = DashedLine(to_area(c1.area, (0.08, 0.1), 0), to_area(c1.area, (0.92, 0.95), 0), color=MUTED,
                           stroke_width=2.5)
        reg_pts = VGroup(*[marker("o", GREEN, 0.06).move_to(to_area(c2.area, (x, yy), 0)) for x, yy in zip(xs, ys)])
        fit = Line(to_area(c2.area, (0.05, m * 0.05 + k), 0), to_area(c2.area, (0.95, m * 0.95 + k), 0),
                   color=INK, stroke_width=3)
        un_pts = VGroup(*[marker("o", MUTED, 0.06, 0.8).move_to(to_area(c3.area, p, 0)) for p in blobs])
        self.play(FadeIn(cls_pts), FadeIn(reg_pts), FadeIn(un_pts), run_time=0.5)
        self.play(Create(bound), Create(fit), run_time=0.6)
        cols = [ACCENT, PURPLE, GREEN]
        self.play(*[p.animate.set_fill(cols[l], 0.85).set_stroke(cols[l], 1.5) for p, l in zip(un_pts, lab)],
                  run_time=0.8)
        sup = Brace(VGroup(c1, c2), UP, color=MUTED, buff=0.1)
        supl = self.txt("supervised: labeled examples", 16, MUTED).next_to(sup, UP, buff=0.08)
        unl = self.txt("unsupervised: no labels", 16, PURPLE).move_to([c3.get_x(), supl.get_y(), 0])
        self.play(FadeIn(sup), FadeIn(supl), FadeIn(unl), run_time=0.5)

        # sneak peek
        def peek():
            t = np.linspace(0, 14, 200)
            y1 = 1 - np.exp(-t / 2.0)
            z = 0.35
            wd = np.sqrt(1 - z * z)
            y2 = 1 - np.exp(-z * t) * (np.cos(wd * t) + z / wd * np.sin(wd * t))
            pl = Plot(5.2, 2.6, (0, 14), (0, 1.5), [(0, "0"), (7, "7"), (14, "14")], [(0, "0"), (1, "1")],
                      "time", "y")
            c1_ = VMobject(stroke_color=BLUE, stroke_width=4).set_points_as_corners([pl.p(a, b) for a, b in zip(t, y1)])
            c2_ = VMobject(stroke_color=ACCENT, stroke_width=4).set_points_as_corners([pl.p(a, b) for a, b in zip(t, y2)])
            l1 = self.txt("first order", 16, BLUE, weight="BOLD").move_to(pl.p(10, 0.7))
            l2 = self.txt("second order (overshoots)", 16, ACCENT, weight="BOLD").move_to(pl.p(9.5, 1.36))
            return VGroup(pl, c1_, c2_, l1, l2)

        self.sneak("T-10.01.03", "First and Second Order Response (KA-10)", [
            f"A first-order system responds to a step change as {mono('y = 1 − e^(−t/τ)')}.",
            "You will study dynamic response fully in process dynamics and control.",
        ], peek, notes="Sneak peek, T-10.01.03 First and Second Order Response (KA-10).")

        def gauges():
            pl = Plot(7.0, 1.7, (0, 1), (0, 2), [(0, "0"), (0.5, "0.5"), (1, "1")], [(0.5, "t = 3τ"), (1.5, "t = τ")],
                      "fraction of the final change", yfs=18)
            q1 = self.txt("?", 28, MUTED, weight="BOLD").move_to(pl.p(0.5, 1.5))
            q3 = self.txt("?", 28, MUTED, weight="BOLD").move_to(pl.p(0.5, 0.5))
            g = VGroup(pl, q1, q3)
            g.pl = pl
            g.qs = (q1, q3)
            return g

        def gauges_after(v):
            pl = v.pl
            f1, f3 = 1 - float(np.exp(-1)), 1 - float(np.exp(-3))
            anims = [FadeOut(v.qs[0]), FadeOut(v.qs[1])]
            for yy, f, col in ((1.5, f1, ACCENT), (0.5, f3, GREEN)):
                bar = Polygon(pl.p(0, yy - 0.3), pl.p(f, yy - 0.3), pl.p(f, yy + 0.3), pl.p(0, yy + 0.3),
                              fill_color=col, fill_opacity=0.75, stroke_width=0)
                lab = self.txt(f"{f:.3f}", 20, INK, weight="BOLD").next_to(pl.p(f, yy), LEFT, buff=0.15)
                anims += [GrowFromEdge(bar, LEFT), FadeIn(lab)]
            return anims

        self.chunk('''
            print(round(1 - np.exp(-1), 3), round(1 - np.exp(-3), 3))
        ''', kind="predict", prompt="What fraction of the final change has the system covered at t = τ, and at t = 3τ?",
            visual=gauges, after=gauges_after,
            answer_notes="Answer: 0.632 and 0.95. One time constant gives 63.2 percent of the response; three give "
                         "95 percent, the usual engineering rule for when a first-order system has effectively "
                         "settled.")

    # ------------------------------------------------------------ 2
    STEPS = ["create", "fit", "predict", "score"]

    def strip(self, step):
        """The four-step workflow strip; `step` (1-4) is lit, earlier ones are done."""
        pills = VGroup()
        for i, name in enumerate(self.STEPS, 1):
            lit = i == step
            done = i < step
            t = Text(f"{i} {name}", font=MONO, font_size=14, color=BG if lit else (INK if done else MUTED),
                     weight="BOLD")
            r = RoundedRectangle(corner_radius=0.1, width=t.width + 0.22, height=0.36,
                                 fill_color=ACCENT if lit else PANEL, fill_opacity=1 if lit else 1,
                                 stroke_color=ACCENT if lit else (GREEN if done else BORDER), stroke_width=2)
            t.move_to(r)
            pills.add(VGroup(r, t))
        pills.arrange(RIGHT, buff=0.1)
        return pills

    def pump_vis(self, step, stars=False, model=0):
        X = np.array(self.ns["X"], dtype=float)
        y = self.ns["y"]
        pl = Plot(3.9, 2.9, (0, 10), (50, 90), [(0, "0"), (5, "5"), (10, "10")], [(50, "50"), (70, "70"), (90, "90")],
                  "vibration (mm/s)", "bearing temperature (°C)")
        pts = VGroup()
        for (a, b), lab in zip(X, y):
            m = marker("o", GREEN, 0.09) if lab == "ok" else marker("^", RED, 0.09)
            m.move_to(pl.p(a, b))
            pts.add(m)
        leg = VGroup(VGroup(marker("o", GREEN, 0.07), self.txt("ok", 15, INK)).arrange(RIGHT, buff=0.1),
                     VGroup(marker("^", RED, 0.07), self.txt("fault", 15, INK)).arrange(RIGHT, buff=0.1)
                     ).arrange(RIGHT, buff=0.4)
        st = self.strip(step)
        g = VGroup(st, pl, leg).arrange(DOWN, buff=0.3)
        pl_pos = pl
        pts_move = VGroup(*[marker("o", GREEN, 0.09) if lab == "ok" else marker("^", RED, 0.09) for lab in y])
        for m, (a, b) in zip(pts_move, X):
            m.move_to(pl_pos.p(a, b))
        g.add(pts_move)
        g.pl = pl
        g.pts = pts_move
        g.leg = leg
        if model:
            mb = RoundedRectangle(corner_radius=0.12, width=3.0, height=0.55, fill_color=PANEL, fill_opacity=1,
                                  stroke_color=ACCENT, stroke_width=2.2)
            mt = self.txt("model", 15, ACCENT, weight="BOLD").move_to(mb.get_left() + RIGHT * 0.6)
            mg = VGroup(mb, mt).next_to(leg, DOWN, buff=0.25)
            g.add(mg)
            g.model = mb
            g.stored = VGroup(*[marker("o", GREEN, 0.045) if lab == "ok" else marker("^", RED, 0.045) for lab in y])
            g.slot = lambda i, mb=mb: mb.get_center() + RIGHT * (0.0 + 0.24 * i * mb.width / 3.0)
            for i, m_ in enumerate(g.stored):
                m_.move_to(g.slot(i))
            if model == 3:
                g.add(g.stored)
        if stars:
            sa = marker("*", MUTED, 0.1, 0.0).move_to(pl.p(2.8, 62))
            sb = marker("*", MUTED, 0.1, 0.0).move_to(pl.p(7.0, 82))
            la = self.txt("A", 14, INK, weight="BOLD").next_to(sa, UP, buff=0.04)
            lb = self.txt("B", 14, INK, weight="BOLD").next_to(sb, UP, buff=0.04)
            g.add(sa, sb, la, lb)
            g.stars = (sa, sb)
        return g

    def s2_workflow(self):
        self.section("2", "The scikit-learn Workflow")
        self.concept([
            "Every scikit-learn model follows the same steps:",
            f"create an estimator, {mono('fit')} it on labeled data,",
            f"then {mono('predict')} for new inputs.",
            f"{mono('score')} reports how well it does.",
        ], notes="Every scikit-learn model follows the same steps: create an estimator, fit it on labeled data, then "
                 "predict for new inputs. score reports how well it does. scikit-learn wraps each algorithm in an "
                 "estimator object with the same interface, so switching from k-nearest neighbors to a decision tree "
                 "changes one line.")

        self.chunk('''
            X = [[2.0, 55], [2.5, 60], [3.0, 58],
                 [7.5, 80], [8.0, 85], [6.5, 78]]
            y = ["ok"] * 3 + ["fault"] * 3
            print(len(X), y[2:4])
        ''', visual=lambda: self.pump_vis(0), beside=True,
            notes="Pump data: [vibration mm/s, bearing temperature C] -> condition. X is 2D (samples by features, "
                  "as in T10) and y holds one label per sample. The pump numbers are invented for illustration.")
        self.chunk('''
            from sklearn.neighbors import (
                KNeighborsClassifier)
            knn = KNeighborsClassifier(n_neighbors=3)
            print(knn)
        ''', visual=lambda: self.pump_vis(1, model=1), beside=True,
            notes="Step 1, create: an estimator object with its settings (here k = 3). Nothing has been learned yet.")

        def fit_after(v):
            sc = v.pl.s
            for i, dst in enumerate(v.stored):
                dst.scale(sc).move_to(v.slot(i))
            return [TransformFromCopy(src, dst) for src, dst in zip(v.pts, v.stored)]

        self.chunk('''
            knn.fit(X, y)
            print(knn.n_samples_fit_)
        ''', visual=lambda: self.pump_vis(2, model=1), after=fit_after, beside=True,
            notes="Step 2, fit: learn from examples whose answers are known, so it needs X and y. For k-nearest "
                  "neighbors, fit mostly just stores the examples (n_samples_fit_ is how many it holds).")

        def pred_after(v):
            new = [[2.8, 62], [7.0, 82]]
            labs = self.ns["knn"].predict(new)
            idx = self.ns["knn"].kneighbors(new)[1]
            anims, lines = [], VGroup()
            for star, lab, ids in zip(v.stars, labs, idx):
                col = GREEN if lab == "ok" else RED
                for j in ids:
                    lines.add(DashedLine(star.get_center(), v.pts[j].get_center(), color=col, stroke_width=2))
                anims.append(star.animate.set_fill(col, 0.9).set_stroke(col, 2))
            anims.append(Create(lines))
            return anims

        self.chunk('''
            new = [[2.8, 62], [7.0, 82]]
            print(knn.predict(new))
        ''', visual=lambda: self.pump_vis(3, stars=True, model=3), after=pred_after, beside=True,
            notes="Step 3, predict: apply what was learned to new inputs, so it needs only X. Each new pump takes "
                  "the majority label of its 3 nearest training pumps (the dashed lines).")

        def score_after(v):
            rings = VGroup(*[Circle(radius=0.16 * v.pl.s, color=GREEN, stroke_width=3).move_to(m) for m in v.pts])
            note = self.txt("6 of 6 correct", 16, GREEN, weight="BOLD").next_to(v.model, DOWN, buff=0.12)
            return [FadeIn(rings), FadeIn(note)]

        self.chunk('''
            print(knn.score(X, y))
        ''', visual=lambda: self.pump_vis(4, model=3), after=score_after, beside=True,
            notes="Step 4, score: accuracy, the fraction predicted correctly. Scoring on the same data used for "
                  "fitting, as here, is optimistic; Section 5 fixes that.")

        def fit_pred():
            def panel(title, col, items, out_t, out_c):
                fr = RoundedRectangle(corner_radius=0.15, width=4.5, height=3.0, fill_color=PANEL, fill_opacity=1,
                                      stroke_color=col, stroke_width=2.4)
                t = self.txt(title, 22, col, weight="BOLD").move_to(fr.get_top() + DOWN * 0.4)
                ins = VGroup(*[self.badge(s, c, 20) for s, c in items]).arrange(DOWN, buff=0.15)
                m = self.box("model", col, w=1.3, h=0.7, size=18)
                o = self.badge(out_t, out_c, 20)
                row = VGroup(ins, m, o).arrange(RIGHT, buff=0.45).move_to(fr.get_center() + DOWN * 0.2)
                if row.width > 4.2:
                    row.scale_to_fit_width(4.2)
                a1 = self.arrow(ins.get_right(), m.get_left(), col)
                a2 = self.arrow(m.get_right(), o.get_left(), col)
                g = VGroup(fr, t, row, a1, a2)
                g.ins = ins
                return g
            f = panel("fit", ACCENT, [("X", BLUE), ("y", PURPLE)], "learns", GREEN)
            p = panel("predict", BLUE, [("X_new", BLUE)], "labels", GREEN)
            g = VGroup(f, p).arrange(RIGHT, buff=0.4)
            g.f, g.p = f, p
            return g

        def fp_reveal(v):
            ynote = self.txt("needs the labels y", 17, PURPLE, weight="BOLD").next_to(v.f, DOWN, buff=0.2)
            xnote = self.txt("needs only X", 17, BLUE, weight="BOLD").next_to(v.p, DOWN, buff=0.2)
            self.play(v.f.ins[1][0].animate.set_stroke(ACCENT, 5), FadeIn(ynote), run_time=0.5)
            self.play(FadeIn(xnote), run_time=0.4)

        self.question_slide("ACTIVITY · COLD CALL",
                            f"In one sentence each: what does {mono('fit')} do, and what does {mono('predict')} do? "
                            "Which one needs the labels y?",
                            fit_pred, "Answer: fit learns from examples whose answers are known, so it needs X and y; "
                                      "predict applies what was learned to new inputs, so it needs only X. For "
                                      "k-nearest neighbors, fit mostly just stores the examples, which leads into "
                                      "the next section.", fp_reveal)

    # ------------------------------------------------------------ 3
    LO, HI = 335, 370

    def numline(self, width=6.4, q=None, labels=True, k_label=None, qlabel=True):
        """The reactor-temperature number line with its six training points."""
        X1 = [v[0] for v in self.ns["X1"]]
        y1 = self.ns["y1"]
        line = Line(LEFT * width / 2, RIGHT * width / 2, stroke_color=BORDER, stroke_width=3)
        g = VGroup(line)
        xm = lambda v: line.get_left() + RIGHT * width * (v - self.LO) / (self.HI - self.LO)  # noqa: E731
        ticks = VGroup()
        for v in range(self.LO, self.HI + 1, 5):
            ticks.add(Line(xm(v), xm(v) + DOWN * 0.07, stroke_color=MUTED, stroke_width=1.2))
            if labels:
                ticks.add(self.txt(str(v), 13, MUTED).next_to(xm(v) + DOWN * 0.07, DOWN, buff=0.06))
        g.add(ticks)
        pts = VGroup()
        for v, lab in zip(X1, y1):
            col = BLUE if lab == "normal" else RED
            d = marker("o", col, 0.12, 0.9).move_to(xm(v))
            pts.add(d)
        g.add(pts)
        g.pts, g.xm, g.X1, g.y1, g.line = pts, xm, X1, y1, line
        if q is not None:
            mark = Polygon(UP * 0.0, LEFT * 0.12 + UP * 0.22, RIGHT * 0.12 + UP * 0.22, fill_color=ACCENT,
                           fill_opacity=1, stroke_width=0).rotate(np.pi)
            mark.move_to(xm(q) + UP * 0.38)
            stem = DashedLine(mark.get_bottom(), xm(q), color=ACCENT, stroke_width=2)
            g.add(mark, stem)
            if qlabel:
                g.add(self.txt(str(q), 16, ACCENT, weight="BOLD").next_to(mark, UP, buff=0.05))
            g.q = mark
        if k_label:
            kl = self.txt(k_label, 20, INK, weight="BOLD").next_to(line.get_left(), LEFT, buff=0.35)
            g.add(kl)
        return g

    def nearest(self, q, k):
        X1 = [v[0] for v in self.ns["X1"]]
        order = sorted(range(6), key=lambda i: (abs(X1[i] - q), i))
        near = order[:k]
        y1 = self.ns["y1"]
        n = sum(y1[i] == "normal" for i in near)
        return near, n, k - n

    def vote_marks(self, row, q, k, tally=True):
        near, n, h = self.nearest(q, k)
        rings = VGroup(*[Circle(radius=0.19, color=ACCENT, stroke_width=3.5).move_to(row.pts[i]) for i in near])
        sel = SurroundingRectangle(VGroup(*[row.pts[i] for i in near]), color=ACCENT, buff=0.16, stroke_width=2.5,
                                   corner_radius=0.12)
        anims = [Create(rings), Create(sel)]
        t = VGroup(self.txt(f"normal {n}", 16, BLUE, weight="BOLD"), self.txt(f"high {h}", 16, RED, weight="BOLD"))
        t.arrange(DOWN, aligned_edge=LEFT, buff=0.04)
        win = self.txt("→ normal" if n > h else "→ high", 16, ACCENT, weight="BOLD")
        tt = VGroup(t, win).arrange(RIGHT, buff=0.2)
        tt.next_to(row.line.get_right(), RIGHT, buff=0.35)
        if tally:
            anims.append(FadeIn(tt))
        return anims

    def s3_knn(self):
        self.section("3", "k-Nearest Neighbors")
        self.concept([
            "k-NN classifies a new sample by finding the k training samples",
            "closest to it and taking a <b>majority vote</b> of their labels.",
            f"{mono('k')} is a <b>hyperparameter</b>: you choose it, the model does not learn it.",
        ], notes="k-NN classifies a new sample by finding the k training samples closest to it and taking a "
                 "majority vote of their labels. k is a hyperparameter: you choose it, the model does not learn it.")

        def legend():
            return VGroup(VGroup(marker("o", BLUE, 0.1), self.txt("normal", 16, INK)).arrange(RIGHT, buff=0.12),
                          VGroup(marker("o", RED, 0.1), self.txt("high", 16, INK)).arrange(RIGHT, buff=0.12)
                          ).arrange(RIGHT, buff=0.5)

        def data_vis():
            row = self.numline(7.6)
            lab = self.caption("reactor temperature (K): six training readings", size=18).next_to(row, DOWN, buff=0.5)
            g = VGroup(row, lab, legend().next_to(lab, DOWN, buff=0.2))
            g.row = row
            return g

        self.chunk('''
            X1 = [[340], [345], [350], [358], [362], [365]]
            y1 = ["normal"] * 3 + ["high"] * 3
            print(len(X1), y1[2:4])
        ''', visual=data_vis, notes="Training temperatures are 340, 345, 350 (normal) and 358, 362, 365 (high), in K.")

        def loop_vis():
            rows = VGroup()
            for k in (1, 3, 5):
                rows.add(self.numline(5.4, q=352, labels=(k == 5), k_label=f"k = {k}", qlabel=(k == 1)))
            rows.arrange(DOWN, buff=0.3, aligned_edge=LEFT)
            rows.shift(LEFT * 0.7)
            rows.rows = list(rows)
            return rows

        def loop_after(v):
            anims = []
            for k, row in zip((1, 3, 5), v.rows):
                anims += self.vote_marks(row, 352, k)
            return anims

        self.chunk('''
            for k in [1, 3, 5]:
                m = KNeighborsClassifier(n_neighbors=k).fit(X1, y1)
                print(k, m.predict([[352]]))
        ''', visual=loop_vis, after=loop_after,
            notes="k-NN is lazy learning: it stores the training data and does all the work at prediction time, "
                  "measuring the distance (Euclidean by default) from the new point to every stored point. A small "
                  "k follows the training data closely and is sensitive to noise; a large k smooths the boundary but "
                  "can blur real distinctions. An odd k avoids ties in two-class problems. Features on very different "
                  "scales should be standardized first. Parameters learned from data (like a regression slope) are "
                  "different from hyperparameters set beforehand (like k); tuning k comes in Section 9.")

        def trace_vis():
            row = self.numline(5.4, q=355)
            spacer = Dot(row.line.get_center() + DOWN * 2.0, radius=0.001).set_opacity(0)
            g = VGroup(row, spacer)
            g.row = row
            return g

        def trace_after(v):
            row = v.row
            X1 = row.X1
            d = [abs(x - 355) for x in X1]
            anims, bars = [], VGroup()
            for i, (x, dist) in enumerate(zip(X1, d)):
                yy = 0.62 + 0.0 * i
                lo, hi = sorted([x, 355])
                lvl = row.line.get_y() - 0.6 - 0.24 * i
                bar = Line([row.xm(lo)[0], lvl, 0], [row.xm(hi)[0], lvl, 0],
                           stroke_color=RED if row.y1[i] == "high" else BLUE, stroke_width=5)
                lab = self.txt(str(dist), 15, INK, weight="BOLD").next_to(bar, RIGHT if x < 355 else LEFT, buff=0.1)
                bars.add(VGroup(bar, lab))
            self.play(LaggedStart(*[FadeIn(b, shift=UP * 0.05) for b in bars], lag_ratio=0.2), run_time=1.0)
            return self.vote_marks(row, 355, 3)

        self.chunk('''
            m3 = KNeighborsClassifier(n_neighbors=3).fit(X1, y1)
            print(m3.predict([[355]]), m3.kneighbors([[355]])[1])
        ''', kind="trace", prompt="Training temperatures are 340, 345, 350 (normal) and 358, 362, 365 (high).\n"
                                  "By hand, with k = 3, classify a reading of 355 K.",
            visual=trace_vis, after=trace_after,
            answer_notes="Answer: high. The distances from 355 are 5 (350), 3 (358), 7 (362), 10 (345), 10 (365), "
                         "15 (340); the three nearest are 358, 350, and 362, which vote high, normal, high. The "
                         "printed indices [3, 2, 4] identify those same three neighbors.")

    # ------------------------------------------------------------ 4
    def digit_strip(self, idxs, cell=0.17, labels=True):
        d = self.ns["digits"]
        items = VGroup()
        for i in idxs:
            g = self.digit(d.images[i], cell)
            lab = self.txt(str(d.target[i]), 22, ACCENT, weight="BOLD").next_to(g, DOWN, buff=0.12)
            items.add(VGroup(g, lab) if labels else VGroup(g))
        items.arrange(RIGHT, buff=0.35)
        return items

    def s4_digits(self):
        self.section("4", "A Real Dataset: Handwritten Digits")
        self.concept([
            "scikit-learn bundles small datasets for practice.",
            "The digits dataset holds <b>1797</b> images of handwritten 0 to 9,",
            "each <b>8 by 8</b> pixels, flattened into <b>64</b> numbers per sample.",
        ], notes="scikit-learn bundles small datasets for practice. The digits dataset holds 1797 images of "
                 "handwritten 0-9, each 8 by 8 pixels, flattened into 64 numbers per sample.")

        def five():
            g = VGroup(self.digit_strip(range(5), 0.2))
            cap = self.caption("digits.images[0] to [4], with digits.target below each", size=18)
            g.add(cap)
            g.arrange(DOWN, buff=0.3)
            return g

        self.chunk('''
            from sklearn.datasets import load_digits
            digits = load_digits()
            print(digits.target[:5])
        ''', visual=five, notes="This is a classic benchmark for classification (it comes from the UCI machine "
                                "learning repository, originally postal code recognition). Each image is 8 x 8 "
                                "pixels with intensities 0 to 16. digits.target holds the true labels. Real "
                                "engineering datasets rarely arrive this clean: most of the effort in a data science "
                                "study goes into collecting, cleaning, and preparing data before any model is trained.")

        # flatten
        self.visual_slide(notes="Models in scikit-learn need one row of numbers per sample, so digits.data holds each "
                                "image flattened to 64 features, while digits.images keeps the 2D form for plotting; "
                                "the flattening is the reshape from T7.")
        img = self.ns["digits"].images[0]
        grid = self.digit(img, 0.36)
        grid.move_to([-3.4, 0.9, 0])
        gl = self.txt("digits.images[0]   8 × 8", 18, MUTED).next_to(grid, DOWN, buff=0.2)
        lo, hi = ManimColor(PANEL), ManimColor(INK)
        strip = VGroup()
        for r in range(8):
            seg = VGroup(*[Rectangle(width=0.13, height=0.5, fill_color=interpolate_color(lo, hi, float(img[r][c]) / 16),
                                     fill_opacity=1, stroke_color=BORDER, stroke_width=0.4)
                           for c in range(8)]).arrange(RIGHT, buff=0)
            strip.add(seg)
        strip.arrange(RIGHT, buff=0.1).move_to([0.8, -1.9, 0])
        shift = RIGHT * (4.3 - strip.get_x()) * 0
        strip.move_to([0.0, -1.6, 0])
        arr = self.txt("row 0", 13, ACCENT)
        self.play(FadeIn(grid), FadeIn(gl), run_time=0.5)
        anims = []
        for r in range(8):
            anims.append(TransformFromCopy(grid.rows[r], strip[r]))
        self.play(LaggedStart(*anims, lag_ratio=0.35), run_time=3.0)
        br = Brace(strip, DOWN, color=ACCENT, buff=0.1)
        bl = self.txt("digits.data[0]: 64 features", 20, ACCENT, weight="BOLD").next_to(br, DOWN, buff=0.1)
        rl = VGroup(*[self.txt(f"r{r}", 12, MUTED).next_to(strip[r], UP, buff=0.06) for r in range(8)])
        self.play(FadeIn(br), FadeIn(bl), FadeIn(rl), run_time=0.5)

        def first_row():
            g = self.digit(img, 0.3)
            hl = SurroundingRectangle(g.rows[0], color=ACCENT, buff=0.0, stroke_width=4)
            cells = VGroup(*[VGroup(Square(0.62, fill_color=PANEL, fill_opacity=1, stroke_color=BORDER, stroke_width=1.5),
                                    self.txt(f"{int(img[0][c])}", 22, INK)) for c in range(8)])
            for cl in cells:
                cl[1].move_to(cl[0])
            cells.arrange(RIGHT, buff=0.05)
            ar = Arrow(hl.get_right(), hl.get_right() + RIGHT * 0.7, color=ACCENT, buff=0.05)
            row = VGroup(VGroup(g, hl), ar, cells).arrange(RIGHT, buff=0.3)
            cap = self.caption("first row of pixels (0 = blank, 16 = darkest)", size=18).next_to(cells, DOWN, buff=0.2)
            return VGroup(row, cap)

        self.chunk('''
            print(digits.data[0][:8])      # first row of pixels
        ''', visual=first_row)

        def shapes():
            def col(title, shape, w, h, kind):
                if kind == "data":
                    body = Rectangle(width=w, height=h, fill_color=BLUE, fill_opacity=0.25, stroke_color=BLUE,
                                     stroke_width=2.5)
                    lines = VGroup(*[Line(body.get_left() + RIGHT * 0.0 + UP * (h / 2 - h * (i + 1) / 8),
                                          body.get_right() + UP * (h / 2 - h * (i + 1) / 8), stroke_color=BLUE,
                                          stroke_width=0.8, stroke_opacity=0.6) for i in range(7)])
                    obj = VGroup(body, lines)
                elif kind == "images":
                    obj = VGroup(*[Square(w, fill_color=GREEN, fill_opacity=0.2 + 0.1 * i, stroke_color=GREEN,
                                          stroke_width=2).shift(RIGHT * 0.14 * i + UP * 0.14 * i) for i in range(4)])
                else:
                    obj = Rectangle(width=0.24, height=h, fill_color=PURPLE, fill_opacity=0.35, stroke_color=PURPLE,
                                    stroke_width=2.5)
                t = self.txt(title, 20, INK, weight="BOLD")
                q = self.txt("?", 28, MUTED, weight="BOLD")
                g = VGroup(t, obj, q).arrange(DOWN, buff=0.2)
                g.q, g.shape, g.t = q, shape, t
                return g
            gs = VGroup(col("digits.data", "(1797, 64)", 1.3, 1.6, "data"),
                        col("digits.images", "(1797, 8, 8)", 1.0, 1.0, "images"),
                        col("digits.target", "(1797,)", 0.24, 1.6, "target")).arrange(RIGHT, buff=1.4, aligned_edge=UP)
            return gs

        def shapes_after(v):
            anims = []
            for c in v:
                new = self.txt(c.shape, 22, GREEN, weight="BOLD").move_to(c.q)
                anims += [FadeOut(c.q), FadeIn(new)]
            return anims

        self.chunk('''
            print(digits.data.shape, digits.images.shape, digits.target.shape)
        ''', kind="predict", prompt="Before running, give the shape of each array.", visual=shapes, after=shapes_after,
            answer_notes="Answer: (1797, 64) (1797, 8, 8) (1797,). 1797 samples throughout; 64 = 8 x 8 features "
                         "per flattened image; one label per sample.")

    # ------------------------------------------------------------ 5
    def plants_plot(self, log=False, split=False, fit=False, resid=False):
        cap, cost = self.ns["cap"], self.ns["cost"]
        if log:
            xr, yr = (np.log(8), np.log(650)), (np.log(8), np.log(220))
            xt = [(np.log(v), str(v)) for v in (10, 30, 100, 300)]
            yt = [(np.log(v), str(v)) for v in (10, 30, 100)]
            xs, ys = np.log(cap), np.log(cost)
            xl, yl = "capacity (kt/yr), log scale", "cost (M$), log scale"
        else:
            xr, yr = (0, 520), (0, 150)
            xt = [(v, str(v)) for v in (0, 200, 400)]
            yt = [(v, str(v)) for v in (0, 50, 100, 150)]
            xs, ys = cap, cost
            xl, yl = "capacity (kt/yr)", "cost (M$)"
        pl = Plot(4.0, 3.2, xr, yr, xt, yt, xl, yl)
        te = set()
        if split:
            Xte = self.ns["X_te"][:, 0]
            te = {int(np.argmin(abs(np.log(cap) - v))) for v in Xte}
        dots = VGroup()
        for i, (a, b) in enumerate(zip(xs, ys)):
            col = ACCENT if i in te else BLUE
            dots.add(marker("o", col, 0.07, 0.85).move_to(pl.p(a, b)))
        g = VGroup(pl, dots)
        g.pl, g.dots, g.te = pl, dots, te
        if fit:
            reg = self.ns["reg"]
            x0, x1 = np.log(10), np.log(500)
            ln = Line(pl.p(x0, reg.intercept_ + reg.coef_[0] * x0), pl.p(x1, reg.intercept_ + reg.coef_[0] * x1),
                      color=INK, stroke_width=3.5)
            lab = self.txt(f"slope ≈ {reg.coef_[0]:.2f}", 16, INK, weight="BOLD").move_to(pl.p(np.log(180), np.log(14)))
            g.add(ln, lab)
            g.ln, g.lab = ln, lab
        if split:
            leg = VGroup(VGroup(marker("o", BLUE, 0.07), self.txt("train", 14, INK)).arrange(RIGHT, buff=0.1),
                         VGroup(marker("o", ACCENT, 0.07), self.txt("test", 14, INK)).arrange(RIGHT, buff=0.1)
                         ).arrange(RIGHT, buff=0.4)
            leg.next_to(pl, DOWN, buff=0.7)
            g.add(leg)
        return g

    def s5_split(self):
        self.section("5", "Training and Test Sets")
        self.concept([
            "A model must be judged on data it has <b>not seen</b>.",
            f"{mono('train_test_split')} holds back part of the data for testing;",
            f"{mono('random_state')} makes the split reproducible.",
        ], notes="Scoring a model on its own training data rewards memorization; a held-out test set estimates how "
                 "it will do on new cases. The split shuffles first, so a random_state makes results reproducible, as "
                 "a seed did in T4.")

        def plant_grid():
            cap = self.ns["cap"]
            g = VGroup()
            for c in cap:
                side = 0.14 + 0.4 * np.sqrt(c / 500)
                g.add(Square(side, fill_color=MUTED, fill_opacity=0.35, stroke_color=MUTED, stroke_width=1.5))
            g.arrange_in_grid(rows=4, cols=10, buff=0.18)
            cap_t = self.caption("40 synthetic plants; square size = capacity", size=18).next_to(g, DOWN, buff=0.25)
            return VGroup(g, cap_t)

        self.chunk('''
            rng = np.random.default_rng(3)
            cap = rng.uniform(10, 500, 40)       # kt/yr
            print(cap[:4].round())
        ''', visual=plant_grid, notes="40 synthetic plants with capacities between 10 and 500 kt per year.")

        self.chunk('''
            noise = rng.lognormal(0, 0.1, 40)
            cost = 50 * (cap / 100) ** 0.6 * noise
            print(cost[:4].round(1))
        ''', visual=lambda: self.plants_plot(), beside=True,
            notes="Cost follows the six-tenths rule, cost proportional to capacity to the power 0.6, with scatter "
                  "(a lognormal factor). The cost is in millions of dollars.")

        self.chunk('''
            X = np.log(cap).reshape(-1, 1)
            y = np.log(cost)
            print(X.shape, y.shape)
        ''', visual=lambda: self.plants_plot(log=True), beside=True,
            notes="Taking logs turns the power law into a straight line whose slope is the exponent. X is 2D "
                  "(samples by features); y is 1D.")

        def split_flow():
            src = VGroup(self.box("X, y", BLUE, w=1.5, h=0.8, size=22),
                         self.box("40 samples", MUTED, w=1.9, h=0.5, size=14)).arrange(DOWN, buff=0.15)
            fn = self.box("train_test_split", ACCENT, w=3.4, h=0.8, size=20)
            outs = VGroup(self.badge("X_tr, y_tr", BLUE, 20), self.badge("X_te, y_te", ACCENT, 20)).arrange(DOWN, buff=0.4)
            row = VGroup(src, fn, outs).arrange(RIGHT, buff=0.9).move_to(ORIGIN)
            a1 = self.arrow(src.get_right(), fn.get_left(), MUTED)
            a2 = self.arrow(fn.get_right(), outs[0].get_left(), BLUE)
            a3 = self.arrow(fn.get_right(), outs[1].get_left(), ACCENT)
            note = self.txt("test_size=0.25   random_state=11", 16, MUTED).next_to(fn, DOWN, buff=0.25)
            return VGroup(row, a1, a2, a3, note)

        self.chunk('''
            from sklearn.model_selection import (
                train_test_split)
            X_tr, X_te, y_tr, y_te = train_test_split(
                X, y, test_size=0.25, random_state=11)
            print(len(X_tr) + len(X_te))
        ''', visual=split_flow, notes="The default when test_size is not given is also 0.25. The split shuffles "
                                      "first, so random_state makes it reproducible.")

        self.chunk('''
            from sklearn.linear_model import (
                LinearRegression)
            reg = LinearRegression().fit(X_tr, y_tr)
            print(f"exponent {reg.coef_[0]:.2f}")
        ''', visual=lambda: self.plants_plot(log=True, split=True, fit=True), beside=True,
            notes="The same fit/predict/score calls work for regression and classification alike. In log-log "
                  "coordinates the fitted line has slope about 0.6, the six-tenths rule recovered from the data.")

        def resid_after(v):
            pl = v.pl
            reg = self.ns["reg"]
            segs = VGroup()
            cap = self.ns["cap"]
            for i in v.te:
                a, b = np.log(cap[i]), np.log(self.ns["cost"][i])
                segs.add(Line(pl.p(a, b), pl.p(a, reg.intercept_ + reg.coef_[0] * a), color=ACCENT, stroke_width=2.5))
            return [Create(segs)]

        self.chunk('''
            r2 = reg.score(X_te, y_te)
            print(f"test R^2 {r2:.3f}")
        ''', visual=lambda: self.plants_plot(log=True, split=True, fit=True), after=resid_after, beside=True,
            notes="R^2 on the held-out test plants only: the short orange segments are the misses of the line on "
                  "plants the model never saw.")

        def sneak_draw():
            r = 2 ** 0.6
            pl = Plot(5.0, 2.3, (0, 3), (0, 2.3), [(1, "×1"), (2, "×2")], [(1, "×1"), (2, "×2")],
                      "capacity", "cost")
            xs = np.linspace(0.05, 2.6, 60)
            curve = VMobject(stroke_color=ACCENT, stroke_width=4).set_points_as_corners(
                [pl.p(x, 1.0 * x ** 0.6) for x in xs])
            lin = DashedLine(pl.p(0.05, 0.05), pl.p(2.25, 2.25), color=MUTED, stroke_width=2)
            d = Dot(pl.p(2, r), radius=0.08, color=ACCENT)
            lab = self.txt(f"double the capacity: cost ×{r:.2f}", 16, ACCENT, weight="BOLD").move_to(pl.p(1.75, 0.4))
            return VGroup(pl, lin, curve, d, lab)

        self.sneak("T-11.04.01", "Capital Cost Estimation (KA-11)", [
            f"The six-tenths rule, cost ∝ capacity<sup>0.6</sup>, scales plant cost with size.",
            "A regression on past plants estimates the exponent.",
            "You will study cost estimation fully in plant design and economics.",
        ], sneak_draw, notes="Sneak peek, T-11.04.01 Capital Cost Estimation (KA-11).")

        def count_grid():
            sq = VGroup(*[Square(0.42, fill_color=MUTED, fill_opacity=0.3, stroke_color=MUTED, stroke_width=1.5)
                          for _ in range(40)]).arrange_in_grid(rows=4, cols=10, buff=0.1)
            lab = self.txt("40 samples", 20, MUTED).next_to(sq, DOWN, buff=0.2)
            g = VGroup(sq, lab)
            g.sq, g.lab = sq, lab
            return g

        def count_after(v):
            te_idx = set(int(np.argmin(abs(self.ns["X"][:, 0] - val))) for val in self.ns["X_te"][:, 0])
            order = [i for i in range(40) if i not in te_idx] + sorted(te_idx)
            pos = VGroup(*[Square(0.42) for _ in range(40)])
            tr = VGroup(*[Square(0.42) for _ in range(30)]).arrange_in_grid(rows=3, cols=10, buff=0.1)
            te = VGroup(*[Square(0.42) for _ in range(10)]).arrange(RIGHT, buff=0.1)
            both = VGroup(tr, te).arrange(DOWN, buff=0.35).move_to(v.sq.get_center())
            targets = {}
            for j, i in enumerate(order):
                targets[i] = (tr[j] if j < 30 else te[j - 30]).get_center()
            anims = []
            for i, sq in enumerate(v.sq):
                col = ACCENT if i in te_idx else BLUE
                anims.append(sq.animate.move_to(targets[i]).set_fill(col, 0.55).set_stroke(col, 2))
            self.play(*anims, run_time=1.4)
            trl = self.txt(f"train {len(self.ns['X_tr'])}", 20, BLUE, weight="BOLD").next_to(tr, RIGHT, buff=0.3)
            tel = self.txt(f"test {len(self.ns['X_te'])}", 20, ACCENT, weight="BOLD").next_to(te, RIGHT, buff=0.3)
            return [FadeOut(v.lab), FadeIn(trl), FadeIn(tel)]

        self.chunk('''
            print(len(X_tr), len(X_te))
        ''', kind="predict", prompt=f"40 samples with test_size=0.25. How many land in each set?",
            visual=count_grid, after=count_after,
            answer_notes="Answer: 30 and 10. test_size=0.25 holds back a quarter. The default, when test_size is not "
                         "given, is also 0.25.")

    def class_break(self):
        self.next_slide(notes="Class break. Covered so far: what machine learning is, the fit/predict workflow, "
                              "k-NN, the digits dataset, train and test sets.")
        self.clear_body()
        self.drop_header()
        h = Text("Class Break", font=SANS, font_size=54, color=ACCENT, weight="SEMIBOLD")
        s = Text("Covered: what machine learning is, the fit/predict workflow,\nk-NN, the digits dataset, train and test sets",
                 font=SANS, font_size=24, color=MUTED, line_spacing=1.2)
        VGroup(h, s).arrange(DOWN, buff=0.5)
        self.play(FadeIn(h), FadeIn(s), run_time=0.7)
        self.agenda("Agenda: Next Class", [
            "6.   Training a digit classifier",
            "7.   Confusion matrices, precision, and recall",
            "8.   K-fold cross-validation",
            "9.   Comparing models and tuning hyperparameters",
            "10. Responsible AI: when 98 percent is not good enough",
        ])

    # ------------------------------------------------------------ 6
    def s6_digit_classifier(self):
        self.section("6", "Training a Digit Classifier")
        self.concept([
            "Split the digits, fit k-NN on the <b>training</b> images,",
            "predict the <b>test</b> images,",
            "and compare the predictions with the true labels.",
        ], notes="Split the digits, fit k-NN on the training images, predict the test images, and compare "
                 "predictions with the true labels. The full workflow in six lines: split, create, fit, predict, "
                 "compare, score.")

        def split_bar():
            n_tr, n_te = len(self.ns["y_train"]), len(self.ns["y_test"])
            tot = n_tr + n_te
            w = 8.4
            a = Rectangle(width=w * n_tr / tot, height=0.6, fill_color=BLUE, fill_opacity=0.5, stroke_color=BLUE,
                          stroke_width=2)
            b = Rectangle(width=w * n_te / tot, height=0.6, fill_color=ACCENT, fill_opacity=0.55, stroke_color=ACCENT,
                          stroke_width=2)
            bar = VGroup(a, b).arrange(RIGHT, buff=0)
            la = self.txt(f"train  {n_tr}", 20, BLUE, weight="BOLD").move_to(a)
            lb = self.txt(f"test  {n_te}", 20, ACCENT, weight="BOLD").move_to(b)
            cap = self.caption(f"all {tot} images, 25 percent held back by default", size=18).next_to(bar, DOWN, buff=0.2)
            return VGroup(bar, la, lb, cap)

        self.chunk('''
            X_train, X_test, y_train, y_test = train_test_split(
                digits.data, digits.target, random_state=11)
            print(X_train.shape, X_test.shape)
        ''', visual=split_bar, notes="The default split holds back 25 percent, 450 test images here.")

        def train_vis():
            d = self.ns["digits"]
            Xt, yt = self.ns["X_train"], self.ns["y_train"]
            imgs = VGroup(*[VGroup(self.digit(Xt[i].reshape(8, 8), 0.14),
                                   self.txt(str(yt[i]), 18, ACCENT, weight="BOLD")).arrange(DOWN, buff=0.1)
                            for i in range(8)]).arrange(RIGHT, buff=0.2)
            m = self.box("knn   k = 5", ACCENT, w=2.4, h=0.8, size=20)
            col = VGroup(imgs, m).arrange(DOWN, buff=0.7)
            ar = self.arrow(imgs.get_bottom() + DOWN * 0.1, m.get_top(), ACCENT)
            cap = self.caption("training images and their labels", size=17).next_to(imgs, UP, buff=0.15)
            return VGroup(col, ar, cap)

        self.chunk('''
            knn = KNeighborsClassifier()       # default k = 5
            knn.fit(X_train, y_train)
            print(knn.n_neighbors)
        ''', visual=train_vis, notes="Create with the default k = 5, then fit on the training images only.")

        def tiles_vis():
            Xe, ye, pr = self.ns["X_test"], self.ns["y_test"], self.ns["predicted"]
            ts = VGroup(*[self.tile(Xe[i].reshape(8, 8), pr[i], ye[i], 0.085) for i in range(20)])
            ts.arrange_in_grid(rows=2, cols=10, buff=0.22)
            cap = VGroup(self.txt("predicted", 16, GREEN, weight="BOLD"), self.txt("/", 16, MUTED),
                         self.txt("true", 16, INK, weight="BOLD"),
                         self.txt("    red outline = a miss", 16, RED)).arrange(RIGHT, buff=0.15)
            cap.next_to(ts, DOWN, buff=0.2)
            g = VGroup(ts, cap)
            g.ts = ts
            return g

        def tiles_after(v):
            bad = [t for t in v.ts if t.bad]
            return [Indicate(t.frame, color=RED, scale_factor=1.25) for t in bad] or None

        self.chunk('''
            predicted = knn.predict(X_test)
            print(predicted[:20])
            print(y_test[:20])
        ''', visual=tiles_vis, after=tiles_after,
            notes="The first 20 test images, drawn from the real pixel data. Prediction above the slash, truth "
                  "below. One of the twenty is wrong: a handwritten 3 read as a 5.")

        def acc_vis():
            wrong = self.ns["wrong"]
            n_te = len(self.ns["y_test"])
            nw = len(wrong)
            w = 8.0
            a = Rectangle(width=w * (n_te - nw) / n_te, height=0.55, fill_color=GREEN, fill_opacity=0.5,
                          stroke_color=GREEN, stroke_width=2)
            b = Rectangle(width=max(w * nw / n_te, 0.05), height=0.55, fill_color=RED, fill_opacity=0.7,
                          stroke_color=RED, stroke_width=2)
            bar = VGroup(a, b).arrange(RIGHT, buff=0)
            la = self.txt(f"{n_te - nw} right", 20, GREEN, weight="BOLD").move_to(a)
            lb = self.txt(f"{nw} wrong", 18, RED, weight="BOLD").next_to(b, DOWN, buff=0.15)
            chips = VGroup(*[self.badge(f"{p}→{e}", RED, 16) for p, e in wrong]).arrange(RIGHT, buff=0.12)
            cap = self.caption("the misses as (predicted → true)", size=18).next_to(chips, UP, buff=0.12)
            col = VGroup(VGroup(bar, la, lb), VGroup(cap, chips)).arrange(DOWN, buff=0.5)
            return col

        self.chunk('''
            wrong = [(p, e) for p, e in zip(predicted, y_test) if p != e]
            print(f"{len(wrong)} wrong, accuracy {knn.score(X_test, y_test):.2%}")
        ''', visual=acc_vis,
            notes="The list comprehension from T5 picks out the (predicted, expected) pairs that disagree, which is "
                  "the first thing to look at: are the errors random, or does the model confuse particular pairs "
                  "such as 3 and 8? k-NN does remarkably well on this dataset with no tuning. Accuracy is a good "
                  "summary only when the classes are roughly balanced, as the ten digits are here.")

        def base_build():
            pl = Plot(7.4, 1.8, (0, 1), (0, 2), [(0, "0"), (0.25, "25%"), (0.5, "50%"), (0.75, "75%"), (1, "100%")],
                      [(1.5, "model"), (0.5, "baseline")], "accuracy", yfs=17)
            acc = self.ns["knn"].score(self.ns["X_test"], self.ns["y_test"])
            bar = Polygon(pl.p(0, 1.2), pl.p(acc, 1.2), pl.p(acc, 1.8), pl.p(0, 1.8), fill_color=GREEN,
                          fill_opacity=0.7, stroke_width=0)
            lab = self.txt(f"{acc:.1%}", 20, INK, weight="BOLD").next_to(pl.p(acc, 1.5), LEFT, buff=0.15)
            q = self.txt("?", 28, MUTED, weight="BOLD").move_to(pl.p(0.3, 0.5))
            g = VGroup(pl, bar, lab, q)
            g.pl, g.q = pl, q
            return g

        def base_reveal(v):
            yt = self.ns["y_test"]
            base = np.bincount(yt).max() / len(yt)
            pl = v.pl
            bar = Polygon(pl.p(0, 0.2), pl.p(base, 0.2), pl.p(base, 0.8), pl.p(0, 0.8), fill_color=RED,
                          fill_opacity=0.7, stroke_width=0)
            lab = self.txt(f"{base:.0%}", 20, INK, weight="BOLD").next_to(pl.p(base, 0.5), RIGHT, buff=0.15)
            self.play(FadeOut(v.q), GrowFromEdge(bar, LEFT), FadeIn(lab), run_time=0.8)
            msg = self.note("An accuracy is only impressive compared with a <b>baseline</b>.", size=24)
            msg.next_to(v, DOWN, buff=0.4)
            self.play(FadeIn(msg), run_time=0.4)

        self.question_slide("ACTIVITY · COLD CALL",
                            "The model scores about 98 percent. What accuracy would a useless model get by always\n"
                            "guessing the same digit (the baseline)? Why does that comparison matter?",
                            base_build, "Answer: about 10 percent, since the ten digits appear roughly equally often. "
                                        "An accuracy is only impressive compared with a baseline; Section 10 shows a "
                                        "case where the trivial baseline is 98 percent.", base_reveal)

    # ------------------------------------------------------------ 7
    def haz_plot(self, mode="raw"):
        rate, wind = self.ns["rate"], self.ns["wind"]
        pl = Plot(4.0, 3.3, (0, 10), (0, 10), [(0, "0"), (5, "5"), (10, "10")], [(0, "0"), (5, "5"), (10, "10")],
                  "release rate (kg/s)", "wind (m/s)")
        g = VGroup(pl)
        yh = self.ns["yh"] if "yh" in self.ns else None
        pts = VGroup()
        if mode == "raw":
            for a, b in zip(rate, wind):
                pts.add(Dot(pl.p(a, b), radius=0.03, color=MUTED))
        elif mode in ("label", "split"):
            te = set()
            if mode == "split":
                Xte = self.ns["Xh_te"]
                key = {(round(a, 6), round(b, 6)): i for i, (a, b) in enumerate(zip(rate, wind))}
                te = {key[(round(a, 6), round(b, 6))] for a, b in Xte}
            for i, (a, b) in enumerate(zip(rate, wind)):
                m = marker("^", RED, 0.055, 0.9) if yh[i] else marker("o", GREEN, 0.05, 0.9)
                m.move_to(pl.p(a, b))
                if mode == "split" and i not in te:
                    m.set_opacity(0.3)
                pts.add(m)
            g.te = te
        elif mode == "pred":
            Xte, yte, ph = self.ns["Xh_te"], self.ns["yh_te"], self.ns["pred_h"]
            for (a, b), t, p_ in zip(Xte, yte, ph):
                col = RED if p_ else GREEN
                m = marker("^" if t else "o", col, 0.06, 0.9).move_to(pl.p(a, b))
                pts.add(m)
        g.add(pts)
        bl = DashedLine(pl.p(1.5, 1), pl.p(10, 6.667), color=ACCENT, stroke_width=3)
        bt = self.txt("rate / wind = 1.5", 13, ACCENT, weight="BOLD").move_to(pl.p(7.0, 5.5)).rotate(0.0)
        if mode != "raw":
            g.add(bl)
        g.pl, g.pts = pl, pts
        leg = VGroup()
        if mode in ("label", "split", "pred"):
            leg = VGroup(VGroup(marker("o", GREEN, 0.07), self.txt("safe", 14, INK)).arrange(RIGHT, buff=0.1),
                         VGroup(marker("^", RED, 0.07), self.txt("hazardous", 14, INK)).arrange(RIGHT, buff=0.1)
                         ).arrange(RIGHT, buff=0.35).next_to(pl, DOWN, buff=0.7)
            g.add(leg)
        return g

    def conf_matrix(self, cm, size=1.25):
        mx = cm.max()
        cells = {}
        names = [["TN", "FP"], ["FN", "TP"]]
        g = VGroup()
        for r in range(2):
            for c in range(2):
                good = r == c
                col = GREEN if good else RED
                rect = Rectangle(width=size, height=size, fill_color=col, fill_opacity=0.12 + 0.6 * cm[r][c] / mx,
                                 stroke_color=col, stroke_width=2).move_to(RIGHT * size * c + DOWN * size * r)
                n = self.txt(str(int(cm[r][c])), 32, INK, weight="BOLD").move_to(rect.get_center() + UP * 0.1)
                nm = self.txt(names[r][c], 15, INK).move_to(rect.get_bottom() + UP * 0.2)
                cells[(r, c)] = VGroup(rect, n, nm)
                g.add(cells[(r, c)])
        hdr = VGroup(self.txt("safe", 15, MUTED).next_to(cells[(0, 0)], UP, buff=0.1),
                     self.txt("hazard", 15, MUTED).next_to(cells[(0, 1)], UP, buff=0.1))
        top = self.txt("predicted", 16, INK, weight="BOLD").next_to(hdr, UP, buff=0.1).set_x(g.get_center()[0])
        side = VGroup(self.txt("safe", 15, MUTED).next_to(cells[(0, 0)], LEFT, buff=0.1),
                      self.txt("hazard", 15, MUTED).next_to(cells[(1, 0)], LEFT, buff=0.1))
        tl = self.txt("true", 16, INK, weight="BOLD").rotate(np.pi / 2).next_to(side, LEFT, buff=0.12)
        out = VGroup(g, hdr, top, side, tl)
        out.cells = cells
        return out

    def s7_confusion(self):
        self.section("7", "Confusion Matrices, Precision, and Recall")
        self.concept([
            "A <b>confusion matrix</b> counts each (true, predicted) pair.",
            "For a yes/no question, <b>precision</b> asks how many alarms were real;",
            "<b>recall</b> asks how many real cases were caught.",
        ], notes="A confusion matrix counts each (true, predicted) pair. For a yes/no question, precision asks how "
                 "many alarms were real; recall asks how many real cases were caught. The toy scenario labels a "
                 "release hazardous (1) when the release rate is high relative to the wind that dilutes it.")

        self.chunk('''
            rng = np.random.default_rng(5)
            rate = rng.uniform(0, 10, 300)
            wind = rng.uniform(1, 10, 300)
            print(rate[:3].round(1), wind[:3].round(1))
        ''', visual=lambda: self.haz_plot("raw"), beside=True,
            notes="300 synthetic release scenarios: a release rate and a wind speed for each.")
        self.chunk('''
            noise = rng.normal(0, 0.3, 300)
            ratio = rate / wind + noise
            yh = (ratio > 1.5).astype(int)
            print(yh.sum(), len(yh))
        ''', visual=lambda: self.haz_plot("label"), beside=True,
            notes="A scenario is hazardous (1) when rate / wind, plus some noise, exceeds 1.5. The dashed line is "
                  "the noiseless boundary. Real consequence models are far richer, but the evaluation question is "
                  "the same.")
        self.chunk('''
            Xh = np.column_stack([rate, wind])
            Xh_tr, Xh_te, yh_tr, yh_te = train_test_split(
                Xh, yh, random_state=2)
            print(len(Xh_tr), len(Xh_te))
        ''', visual=lambda: self.haz_plot("split"), beside=True, colw=6.3,
            notes="A fresh train/test split of the 300 scenarios: 225 train, 75 test. Faded points are training "
                  "scenarios; the bright ones are held out.")
        self.chunk('''
            h = KNeighborsClassifier().fit(Xh_tr, yh_tr)
            pred_h = h.predict(Xh_te)
            print(pred_h[:12])
        ''', visual=lambda: self.haz_plot("pred"), beside=True,
            notes="The 75 test scenarios, shaped by the truth (triangle = hazardous) and coloured by what the model "
                  "predicted (red = hazard predicted).")

        def cm_vis():
            cm = self.ns["confusion_matrix"](self.ns["yh_te"], self.ns["pred_h"])
            m = self.conf_matrix(cm, 1.15)
            m.cm = cm
            return m

        def cm_after(v):
            return [Indicate(v.cells[(0, 1)], color=RED, scale_factor=1.12),
                    Indicate(v.cells[(1, 0)], color=RED, scale_factor=1.12)]

        self.chunk('''
            from sklearn.metrics import confusion_matrix
            print(confusion_matrix(yh_te, pred_h))
        ''', visual=cm_vis, after=cm_after, beside=True,
            notes="Rows are the true class and columns the predicted class, so the diagonal holds correct "
                  "predictions and everything else is a mistake. The off-diagonal cells are false positives (a false "
                  "alarm) and false negatives (a missed case). For digits it would be 10 x 10 and show exactly which "
                  "digits get confused.")

        def plume():
            def panel(rate_, wind_, label):
                ratio = rate_ / wind_
                hazard = ratio > 1.5
                col = RED if hazard else GREEN
                fr = RoundedRectangle(corner_radius=0.12, width=3.6, height=2.0, fill_color=OUT_BG, fill_opacity=1,
                                      stroke_color=BORDER, stroke_width=1.5)
                L = 0.45 + 0.28 * ratio * 2.2
                L = min(L, 2.7)
                spread = 0.12 + 0.07 * L
                src = fr.get_left() + RIGHT * 0.4
                cone = Polygon(src, src + RIGHT * L + UP * spread, src + RIGHT * L + DOWN * spread,
                               fill_color=col, fill_opacity=0.35, stroke_color=col, stroke_width=2)
                sd = Dot(src, radius=0.08, color=INK)
                wa = Arrow(fr.get_top() + LEFT * 1.0 + DOWN * 0.15, fr.get_top() + LEFT * 0.2 + DOWN * 0.15,
                           color=BLUE, buff=0, stroke_width=3, max_tip_length_to_length_ratio=0.3)
                wl = self.txt(f"wind {wind_:g} m/s", 13, BLUE).next_to(wa, LEFT, buff=0.1)
                t = self.txt(f"{label}: rate {rate_:g}, rate/wind = {ratio:.1f}", 14, col, weight="BOLD")
                t.next_to(fr, DOWN, buff=0.12)
                return VGroup(fr, cone, sd, wa, wl, t)
            return VGroup(panel(8, 2, "hazardous"), panel(2, 8, "safe")).arrange(RIGHT, buff=0.4)

        self.sneak("T-13.02.01", "Consequence Modelling (KA-13)", [
            "Consequence models estimate how far a toxic or flammable release spreads.",
            "Classifying a scenario as hazardous or not is a yes/no prediction, judged by its misses.",
            "You will study it fully in process safety.",
        ], plume, notes="Sneak peek, T-13.02.01 Consequence Modelling (KA-13).")

        def pr_build():
            cm = self.ns["confusion_matrix"](self.ns["yh_te"], self.ns["pred_h"])
            tn, fp, fn, tp = [int(v) for v in cm.ravel()]
            def row(n, label):
                segs = VGroup(*[Square(0.27, fill_color=PANEL, fill_opacity=1, stroke_color=BORDER, stroke_width=1.5)
                                for _ in range(n)]).arrange(RIGHT, buff=0.04)
                t = self.txt(label, 17, INK, weight="BOLD")
                return VGroup(t, segs).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
            r1 = row(tp + fp, f"alarms raised: {tp + fp}")
            r2 = row(tp + fn, f"real hazards: {tp + fn}")
            g = VGroup(r1, r2).arrange(DOWN, aligned_edge=LEFT, buff=0.45)
            g.r1, g.r2, g.nums = r1, r2, (tn, fp, fn, tp)
            return g

        def pr_after(v):
            tn, fp, fn, tp = v.nums
            anims = []
            for r, good, bad, lab, badlab in ((v.r1, tp, fp, f"precision = TP/(TP+FP) = {tp}/{tp + fp} = "
                                               f"{tp / (tp + fp):.2f}", "false alarms"),
                                              (v.r2, tp, fn, f"recall = TP/(TP+FN) = {tp}/{tp + fn} = "
                                               f"{tp / (tp + fn):.2f}", "missed")):
                segs = r[1]
                for i, s in enumerate(segs):
                    col = GREEN if i < good else RED
                    anims.append(s.animate.set_fill(col, 0.6).set_stroke(col, 2))
                t = self.txt(lab, 16, INK, weight="BOLD").next_to(r[0], RIGHT, buff=0.4)
                t2 = self.txt(badlab, 15, RED).next_to(segs[-1], DOWN, buff=0.1)
                anims += [FadeIn(t), FadeIn(t2)]
            return anims

        self.chunk('''
            from sklearn.metrics import (
                precision_score, recall_score)
            print(f"precision {precision_score(yh_te, pred_h):.2f}, "
                  f"recall {recall_score(yh_te, pred_h):.2f}")
        ''', kind="tps", prompt="For this hazard model, which mistake is worse: a false alarm or a missed hazard?\n"
                                "So should we care more about precision or recall?",
            visual=pr_build, after=pr_after,
            answer_notes="Answer: a missed hazard (false negative) is worse: people are exposed with no warning, "
                         "while a false alarm costs an unnecessary response. So recall matters most here, even at "
                         "some cost in precision. Counterpoint: too many false alarms train operators to ignore them. "
                         "The run gives precision 0.79 and recall 0.90: 2 of 21 true hazards were missed, and 5 of "
                         "24 alarms were false.")

    # ------------------------------------------------------------ 8
    def fold_strips(self, n=10, bw=0.46, bh=0.17, gap=0.04, scores=None, lo=0.97, hi=1.0, sizes=None):
        """n strips of n blocks; in strip i, block i is the test fold. Optional score dots on the right."""
        strips = VGroup()
        for i in range(n):
            row = VGroup(*[Rectangle(width=bw, height=bh, fill_color=BLUE, fill_opacity=0.5, stroke_color=BLUE,
                                     stroke_width=1) for _ in range(n)]).arrange(RIGHT, buff=gap)
            strips.add(row)
        strips.arrange(DOWN, buff=0.07, aligned_edge=LEFT)
        labels = VGroup(*[self.txt(f"fold {i + 1}", 12, MUTED).next_to(strips[i], LEFT, buff=0.12) for i in range(n)])
        g = VGroup(strips, labels)
        g.strips = strips
        if scores is not None:
            pl = Plot(3.4, strips.height + 0.1, (lo, hi), (-0.5, n - 0.5),
                      [(v, f"{v:.2f}") for v in (0.97, 0.98, 0.99, 1.0)], [], "test score", fs=12)
            pl.next_to(strips, RIGHT, buff=0.35).align_to(strips, UP).shift(UP * 0.05)
            g.add(pl)
            g.pl = pl
            g.scores = scores
        g.n = n
        return g

    def diag(self, v):
        return [row[i].animate.set_fill(ACCENT, 0.9).set_stroke(ACCENT, 1.5) for i, row in enumerate(v.strips)]

    def score_dots(self, v):
        pl = v.pl
        n = v.n
        dots, nums = VGroup(), VGroup()
        for i, s in enumerate(v.scores):
            d = Dot(pl.p(float(s), n - 1 - i), radius=0.075 * pl.s, color=ACCENT)
            dots.add(d)
        return dots

    def s8_kfold(self):
        self.section("8", "K-Fold Cross-Validation")
        self.concept([
            "One train/test split can be lucky or unlucky.",
            "<b>K-fold</b> cross-validation splits the data into k folds,",
            "tests on each fold in turn, and trains on the rest,",
            "giving k scores.",
        ], notes="One train/test split can be lucky or unlucky. K-fold cross-validation splits the data into k folds "
                 "and tests on each fold in turn, training on the rest, giving k scores. With 10 folds, every sample "
                 "is used for testing exactly once and for training nine times, and the model is refit from scratch "
                 "for each fold.")

        def kf_vis():
            g = self.fold_strips(10, bw=0.3, bh=0.2, gap=0.03)
            sizes = [len(te) for _, te in self.ns["kfold"].split(self.ns["digits"].data)]
            tl = VGroup(*[self.txt(f"{s_}", 12, ACCENT).next_to(row, RIGHT, buff=0.1)
                          for s_, row in zip(sizes, g.strips)])
            hd = self.txt("test images", 12, ACCENT).next_to(tl, UP, buff=0.08)
            leg = VGroup(VGroup(Square(0.18, fill_color=BLUE, fill_opacity=0.5, stroke_color=BLUE), self.txt("train", 15, INK)).arrange(RIGHT, buff=0.1),
                         VGroup(Square(0.18, fill_color=ACCENT, fill_opacity=0.9, stroke_color=ACCENT), self.txt("test", 15, INK)).arrange(RIGHT, buff=0.1)
                         ).arrange(RIGHT, buff=0.4)
            out = VGroup(VGroup(g, tl, hd), leg).arrange(DOWN, buff=0.3)
            out.strips, out.n = g.strips, 10
            return out

        self.chunk('''
            from sklearn.model_selection import (
                KFold, cross_val_score)
            kfold = KFold(n_splits=10, shuffle=True,
                          random_state=11)
            print(kfold.get_n_splits())
        ''', visual=kf_vis, after=lambda v: self.diag(v), beside=True,
            notes="shuffle=True with a random_state avoids folds that happen to follow some ordering in the file, a "
                  "real risk with process data logged in time order. Each strip is one round: the orange block is "
                  "the test fold, the blue ones train the model.")

        def sc_vis():
            g = self.fold_strips(10, scores=self.ns["scores"])
            for i, row in enumerate(g.strips):
                row[i].set_fill(ACCENT, 0.9).set_stroke(ACCENT, 1.5)
            return g

        def sc_after(v):
            dots = self.score_dots(v)
            return [FadeIn(dots)]

        self.chunk('''
            scores = cross_val_score(KNeighborsClassifier(),
                digits.data, digits.target, cv=kfold)
            print(scores.round(3))
        ''', visual=sc_vis, after=sc_after,
            notes="The model is refit from scratch for each fold; each dot is the accuracy on that fold's test "
                  "images.")

        def ms_vis():
            g = self.fold_strips(10, scores=self.ns["scores"])
            for i, row in enumerate(g.strips):
                row[i].set_fill(ACCENT, 0.9).set_stroke(ACCENT, 1.5)
            dots = self.score_dots(g)
            g.add(dots)
            g.dots = dots
            g.add(Dot(g.pl.get_top() + UP * 0.45, radius=0.001).set_opacity(0))  # room for the mean label
            return g

        def ms_after(v):
            pl, sc = v.pl, self.ns["scores"]
            m, s = float(sc.mean()), float(sc.std())
            band = Polygon(pl.p(m - s, -0.5), pl.p(m + s, -0.5), pl.p(m + s, 9.5), pl.p(m - s, 9.5),
                           fill_color=GREEN, fill_opacity=0.25, stroke_width=0)
            ln = Line(pl.p(m, -0.5), pl.p(m, 9.5), color=GREEN, stroke_width=3.5)
            lab = self.txt(f"mean {m:.2%}  ± {s:.2%}", 15, GREEN, weight="BOLD").next_to(pl, UP, buff=0.1)
            lab.align_to(pl, RIGHT)
            return [FadeIn(band), Create(ln), FadeIn(lab)]

        self.chunk('''
            print(f"mean {scores.mean():.2%}, "
                  f"std {scores.std():.2%}")
        ''', visual=ms_vis, after=ms_after,
            notes="The mean of the scores is a more reliable estimate of performance than one split; the standard "
                  "deviation shows how much that estimate depends on which samples land in the test set. The cost "
                  "is k times the training work.")

        def five_vis():
            g = self.fold_strips(5, bw=0.8, bh=0.3, gap=0.05)
            q = self.txt("?", 40, MUTED, weight="BOLD").next_to(g.strips, RIGHT, buff=0.6)
            out = VGroup(g, q)
            out.g, out.q, out.strips = g, q, g.strips
            return out

        def five_after(v):
            n = len(self.ns["_five"]) if "_five" in self.ns else 5
            new = self.txt(str(n), 40, GREEN, weight="BOLD").move_to(v.q)
            return self.diag(v.g) + [FadeOut(v.q), FadeIn(new)]

        self.chunk('''
            s5 = cross_val_score(KNeighborsClassifier(),
                digits.data, digits.target, cv=5)
            print(len(s5))
        ''', kind="predict", prompt="How many scores will this return? Roughly what will their mean be?",
            visual=five_vis, after=lambda v: [*(self.diag(v.g)), FadeOut(v.q), FadeIn(
                self.txt(str(len(self.ns["s5"])), 40, GREEN, weight="BOLD").move_to(v.q))],
            answer_notes="Answer: 5, one per fold (cv=5 means 5 folds); the mean is again around 96 to 99 percent. "
                         "Without shuffle, the folds follow file order, so the scores may vary more.")

    # ------------------------------------------------------------ 9
    def cv_results(self):
        if not hasattr(self, "_cv"):
            cvs = self.ns["cross_val_score"]
            self._cv = {n: cvs(m, self.ns["digits"].data, self.ns["digits"].target, cv=self.ns["kfold"])
                        for n, m in self.ns["models"].items()}
        return self._cv

    def model_icons(self):
        def cardf(title, col):
            fr = RoundedRectangle(corner_radius=0.14, width=2.9, height=2.4, fill_color=PANEL, fill_opacity=1,
                                  stroke_color=col, stroke_width=2.3)
            t = self.txt(title, 18, col, weight="BOLD").move_to(fr.get_bottom() + UP * 0.35)
            return fr, t
        rng = np.random.default_rng(4)
        # k-NN: points and a query circle
        fr, t = cardf("k-NN", BLUE)
        c = fr.get_center() + UP * 0.2
        pts = VGroup(*[marker("o" if i < 5 else "^", BLUE if i < 5 else RED, 0.07).move_to(
            c + RIGHT * (rng.normal(-0.5 if i < 5 else 0.5, 0.25)) + UP * rng.normal(0, 0.3)) for i in range(10)])
        q = Circle(radius=0.38, color=ACCENT, stroke_width=3).move_to(c)
        knn = VGroup(fr, t, pts, q)
        # tree
        fr, t = cardf("DecisionTree", GREEN)
        root = self.box("x < 3?", GREEN, w=1.0, h=0.4, size=13).move_to(fr.get_center() + UP * 0.8)
        l = self.box("ok", GREEN, w=0.6, h=0.36, size=13).move_to(fr.get_center() + UP * 0.15 + LEFT * 0.7)
        r = self.box("y < 70?", GREEN, w=0.9, h=0.4, size=13).move_to(fr.get_center() + UP * 0.15 + RIGHT * 0.7)
        rl = self.box("ok", GREEN, w=0.5, h=0.34, size=12).move_to(fr.get_center() + DOWN * 0.45 + RIGHT * 0.25)
        rr = self.box("fault", RED, w=0.7, h=0.34, size=12).move_to(fr.get_center() + DOWN * 0.45 + RIGHT * 1.05)
        ed = VGroup(*[Line(a.get_bottom(), b.get_top(), stroke_color=MUTED, stroke_width=1.5)
                      for a, b in ((root, l), (root, r), (r, rl), (r, rr))])
        tree = VGroup(fr, t, ed, root, l, r, rl, rr)
        # naive Bayes: two bells
        fr, t = cardf("GaussianNB", PURPLE)
        xs = np.linspace(-1.1, 1.1, 40)
        base = fr.get_center() + DOWN * 0.45
        b1 = VMobject(stroke_color=BLUE, stroke_width=3.5).set_points_as_corners(
            [base + RIGHT * (x - 0.35) + UP * 1.1 * np.exp(-((x) / 0.35) ** 2) for x in xs])
        b2 = VMobject(stroke_color=RED, stroke_width=3.5).set_points_as_corners(
            [base + RIGHT * (x + 0.35) + UP * 1.1 * np.exp(-((x) / 0.35) ** 2) for x in xs])
        axl = Line(base + LEFT * 1.2, base + RIGHT * 1.2, stroke_color=MUTED, stroke_width=1.5)
        nb = VGroup(fr, t, axl, b1, b2)
        return VGroup(knn, tree, nb).arrange(RIGHT, buff=0.3)

    def s9_compare(self):
        self.section("9", "Comparing Models and Tuning Hyperparameters")
        self.concept([
            "Cross-validation gives a fair way to compare different estimators",
            f"and to choose a hyperparameter such as {mono('k')}:",
            "try each option and keep the best mean score.",
        ], notes="Cross-validation gives a fair way to compare different estimators and to choose a hyperparameter "
                 "such as k: try each option and keep the best mean score.")

        self.chunk('''
            from sklearn.tree import DecisionTreeClassifier
            from sklearn.naive_bayes import GaussianNB
            Xd, yd = digits.data, digits.target
            print(GaussianNB())
        ''', visual=self.model_icons,
            notes="Because every estimator shares the same interface, switching algorithm changes one line. There "
                  "is no universally best algorithm; the best one depends on the data.")

        def dict_vis():
            rows = VGroup()
            for key, mod, col in (('"k-NN"', "KNeighborsClassifier()", BLUE),
                                  ('"DecisionTree"', "DecisionTreeClassifier(random_state=0)", GREEN),
                                  ('"GaussianNB"', "GaussianNB()", PURPLE)):
                k = self.badge(key, col, 18)
                a = self.txt("→", 22, MUTED)
                m = self.box(mod, col, h=0.5, size=16)
                rows.add(VGroup(k, a, m).arrange(RIGHT, buff=0.25))
            rows.arrange(DOWN, buff=0.18, aligned_edge=LEFT)
            return rows

        self.chunk('''
            models = {"k-NN": KNeighborsClassifier(),
                      "DecisionTree": DecisionTreeClassifier(random_state=0),
                      "GaussianNB": GaussianNB()}
            print(list(models))
        ''', visual=dict_vis, notes="A dictionary of models (T6) and one loop compare them fairly on identical folds.")

        def cmp_vis():
            res = self.cv_results()
            names = list(res)
            pl = Plot(6.0, 1.9, (0.8, 1.0), (-0.6, 2.6), [(v, f"{v:.2f}") for v in (0.8, 0.85, 0.9, 0.95, 1.0)],
                      [(2, names[0]), (1, names[1]), (0, names[2])], "mean cross-validated accuracy (axis starts at 0.80)",
                      fs=13, yfs=16)
            g = VGroup(pl)
            g.pl, g.names = pl, names
            return g

        def cmp_after(v):
            pl, res, names = v.pl, self.cv_results(), v.names
            best = max(names, key=lambda n: res[n].mean())
            anims = []
            for i, n in enumerate(names):
                y0 = 2 - i
                m, s = float(res[n].mean()), float(res[n].std())
                col = GREEN if n == best else BLUE
                bar = Polygon(pl.p(0.8, y0 - 0.32), pl.p(m, y0 - 0.32), pl.p(m, y0 + 0.32), pl.p(0.8, y0 + 0.32),
                              fill_color=col, fill_opacity=0.65, stroke_width=0)
                wh = VGroup(Line(pl.p(m - s, y0), pl.p(min(m + s, 1.0), y0), color=INK, stroke_width=3),
                            Line(pl.p(m - s, y0 - 0.15), pl.p(m - s, y0 + 0.15), color=INK, stroke_width=3),
                            Line(pl.p(min(m + s, 1.0), y0 - 0.15), pl.p(min(m + s, 1.0), y0 + 0.15), color=INK,
                                 stroke_width=3))
                lab = self.txt(f"{m:.2%} ± {s:.2%}", 15, INK, weight="BOLD").move_to(pl.p(1.0, y0) + RIGHT * 0.2,
                                                                                   aligned_edge=LEFT)
                anims += [GrowFromEdge(bar, LEFT), FadeIn(wh), FadeIn(lab)]
            return anims

        self.chunk('''
            for name, model in models.items():
                s = cross_val_score(model, Xd, yd, cv=kfold)
                print(f"{name:>12}: mean {s.mean():.2%}, std {s.std():.2%}")
        ''', visual=cmp_vis, after=cmp_after,
            notes="Bars are the mean cross-validated accuracy; the whiskers are plus and minus one standard "
                  "deviation. Accuracy is not the only criterion: interpretability (a decision tree can be read), "
                  "training and prediction time, and behavior outside the training range all matter for an "
                  "engineering deployment.")

        def tune_vis():
            Xt, yt, kf = self.ns["X_train"], self.ns["y_train"], self.ns["kfold"]
            KN, cvs = self.ns["KNeighborsClassifier"], self.ns["cross_val_score"]
            self._tune = {k: float(cvs(KN(n_neighbors=k), Xt, yt, cv=kf).mean()) for k in (1, 3, 5, 7)}
            vals = list(self._tune.values())
            lo_, hi_ = min(vals) - 0.0008, max(vals) + 0.0008
            pl = Plot(4.6, 2.5, (0, 8), (lo_, hi_), [(k, str(k)) for k in (1, 3, 5, 7)],
                      [(v, f"{v:.2%}") for v in (round(min(vals), 3), round(max(vals), 3))], "k (neighbors)",
                      "CV mean, training data only", fs=13)
            body = RoundedRectangle(corner_radius=0.1, width=1.1, height=0.8, fill_color=PANEL, fill_opacity=1,
                                    stroke_color=RED, stroke_width=3)
            sh = Arc(radius=0.3, start_angle=0, angle=np.pi, color=RED, stroke_width=6).next_to(body, UP, buff=-0.02)
            dot = Dot(body.get_center(), radius=0.07, color=RED)
            lock = VGroup(sh, body, dot)
            lt = self.txt("X_test", 20, ACCENT, weight="BOLD").next_to(lock, DOWN, buff=0.2)
            ls = self.txt("locked until\nthe very end", 14, RED).next_to(lt, DOWN, buff=0.1)
            lk = VGroup(lock, lt, ls)
            g = VGroup(pl, lk).arrange(RIGHT, buff=0.5)
            g.pl = pl
            return g

        def tune_after(v):
            pl, t = v.pl, self._tune
            ks = list(t)
            pts = [pl.p(k, t[k]) for k in ks]
            ln = VMobject(stroke_color=BLUE, stroke_width=3.5).set_points_as_corners(pts)
            dots = VGroup(*[Dot(p_, radius=0.08 * pl.s, color=BLUE) for p_ in pts])
            top = max(round(t[k], 4) for k in ks)
            rings = VGroup(*[Circle(radius=0.17 * pl.s, color=GREEN, stroke_width=3).move_to(pl.p(k, t[k]))
                             for k in ks if round(t[k], 4) == top])
            lab = self.txt("best k by cross-validation", 14, GREEN, weight="BOLD").next_to(pl, UP, buff=0.12).align_to(pl, RIGHT)
            return [Create(ln), FadeIn(dots), FadeIn(rings), FadeIn(lab)]

        self.chunk('''
            for k in [1, 3, 5, 7]:
                s = cross_val_score(KNeighborsClassifier(n_neighbors=k),
                                    X_train, y_train, cv=kfold)
                print(k, f"{s.mean():.2%}")
        ''', kind="cold", prompt="Why tune k with cross-validation on the training data,\n"
                                 "instead of just picking the k that scores best on the test set?",
            visual=tune_vis, after=tune_after, out_right=True,
            answer_notes="Answer: choosing k by test score leaks the test set into the design, so the test score is "
                         "no longer an honest estimate of performance on new data; the model has been tuned to that "
                         "particular test set. Tune with cross-validation on training data, then use the test set "
                         "once, at the end.")

    # ------------------------------------------------------------ 10
    def dot_field(self, cols=50, rows=20, step=0.125, r=0.043):
        dots = VGroup(*[Dot(radius=r, color=MUTED) for _ in range(cols * rows)])
        dots.arrange_in_grid(rows=rows, cols=cols, buff=step - 2 * r)
        for d in dots[:20]:
            d.set_color(RED)
        for d in dots[20:]:
            d.set_opacity(0.55)
        return dots

    def s10_responsible(self):
        self.section("10", "Responsible AI: When 98 Percent Is Not Good Enough")
        self.concept([
            "Accuracy can hide failure.",
            "If real failures are rare, a model that <b>never</b> predicts one",
            "scores highly and is useless.",
            "Engineers stay <b>accountable</b> for decisions made with a model.",
        ], notes="Accuracy can hide failure. If real failures are rare, a model that never predicts one scores "
                 "highly and is useless. Engineers stay accountable for decisions made with a model.")

        def dots_vis(lazy=False):
            def build():
                d = self.dot_field()
                cap = VGroup(VGroup(Dot(radius=0.06, color=RED), self.txt("failure (20)", 15, INK)).arrange(RIGHT, buff=0.1),
                             VGroup(Dot(radius=0.06, color=MUTED), self.txt("healthy (980)", 15, INK)).arrange(RIGHT, buff=0.1)
                             ).arrange(RIGHT, buff=0.5).next_to(d, DOWN, buff=0.25)
                g = VGroup(d, cap)
                g.d = d
                return g
            return build

        self.chunk('''
            y_true = np.zeros(1000, dtype=int)
            y_true[:20] = 1                      # 20 failures: 2%
            print(y_true.sum(), len(y_true))
        ''', visual=dots_vis(), notes="1000 components, 20 of which fail: 2 percent. Each dot is one component.")

        def lazy_after(v):
            return [v.d.animate.set_stroke(GREEN, 1.6)]

        self.chunk('''
            from sklearn.metrics import (
                accuracy_score, recall_score)
            y_lazy = np.zeros(1000, dtype=int)   # always "ok"
            print(y_lazy.sum())
        ''', visual=dots_vis(True), after=lazy_after,
            notes="The lazy model predicts 'no failure' for every component: every dot gets a green ring, including "
                  "the 20 red ones it should have flagged.")

        def gauges():
            pl = Plot(7.4, 1.8, (0, 1), (0, 2), [(0, "0"), (0.5, "50%"), (1, "100%")],
                      [(1.5, "accuracy"), (0.5, "recall")], "", yfs=18)
            note = self.txt("failures caught: 0 of 20", 18, RED, weight="BOLD").next_to(pl, DOWN, buff=0.25)
            g = VGroup(pl, note)
            g.pl, g.note = pl, note
            note.set_opacity(0)
            return g

        def gauges_after(v):
            pl = v.pl
            acc = float(self.ns["accuracy_score"](self.ns["y_true"], self.ns["y_lazy"]))
            rec = float(self.ns["recall_score"](self.ns["y_true"], self.ns["y_lazy"]))
            bar = Polygon(pl.p(0, 1.2), pl.p(acc, 1.2), pl.p(acc, 1.8), pl.p(0, 1.8), fill_color=GREEN,
                          fill_opacity=0.7, stroke_width=0)
            l1 = self.txt(f"{acc:.1%}", 22, INK, weight="BOLD").next_to(pl.p(acc, 1.5), LEFT, buff=0.15)
            l2 = self.txt(f"{rec:.1%}", 22, RED, weight="BOLD").next_to(pl.p(0, 0.5), RIGHT, buff=0.2)
            stub = Line(pl.p(0, 0.2), pl.p(0, 0.8), color=RED, stroke_width=6)
            return [GrowFromEdge(bar, LEFT), FadeIn(l1), FadeIn(l2), Create(stub), v.note.animate.set_opacity(1)]

        self.chunk('''
            print(f"accuracy {accuracy_score(y_true, y_lazy):.1%}")
            print(f"recall {recall_score(y_true, y_lazy):.1%}")
        ''', visual=gauges, after=gauges_after,
            notes="With 2 percent failures, predicting no failure every time is right 98 percent of the time and "
                  "catches none of the failures: accuracy 98 percent, recall 0. Rare events are exactly the ones "
                  "that matter in safety, reliability, and quality, so class imbalance is the normal case in "
                  "process engineering, not an edge case.")

        def ethics():
            model = self.box("model", MUTED, w=1.8, h=0.9, size=22)
            cross = VGroup(Line(model.get_corner(UL), model.get_corner(DR), stroke_color=RED, stroke_width=4),
                           Line(model.get_corner(UR), model.get_corner(DL), stroke_color=RED, stroke_width=4))
            ml = self.txt("cannot answer\nfor a failure", 15, RED).next_to(model, DOWN, buff=0.15)
            head = Circle(radius=0.2, color=GREEN, stroke_width=4)
            body = Arc(radius=0.4, start_angle=0, angle=np.pi, color=GREEN, stroke_width=4).next_to(head, DOWN, buff=0.05)
            person = VGroup(head, body)
            pl = self.txt("engineers and the\norganisation answer for it", 15, GREEN).next_to(person, DOWN, buff=0.15)
            return VGroup(VGroup(VGroup(model, cross), ml).arrange(DOWN, buff=0.1),
                          VGroup(person, pl).arrange(DOWN, buff=0.1)).arrange(RIGHT, buff=1.8)

        self.sneak("T-14.01.02", "Ethical Decision Making (KA-14)", [
            "Engineering ethics asks who bears the risk of a decision and who answers for it.",
            "A machine learning model changes the tools, not the responsibility.",
            "You will study professional ethics fully in a later course.",
        ], ethics, notes="Sneak peek, T-14.01.02 Ethical Decision Making (KA-14). Professional codes of conduct put "
                         "the safety, health, and welfare of the public first, and do not transfer that duty to "
                         "software.")

        def vessel():
            ves = RoundedRectangle(corner_radius=0.5, width=1.2, height=2.2, fill_color=PANEL, fill_opacity=1,
                                   stroke_color=BLUE, stroke_width=3)
            vt = self.txt("pressure\nvessel", 15, INK).move_to(ves)
            vb = self.badge("98% accurate", ACCENT, 18)
            sk = self.txt("skip manual inspection?", 16, MUTED, font=SANS)
            left = VGroup(VGroup(ves, vt), vb, sk).arrange(DOWN, buff=0.25)
            g = VGroup(left)
            g.left = left
            return g

        def vessel_reveal(v):
            items = ["accuracy on <b>what</b> data? <b>recall</b> on real failures?",
                     "trained on vessels like ours?",
                     "how does it behave outside that range?",
                     "can its decisions be explained and audited?",
                     "what human check remains?"]
            rows = VGroup(*[VGroup(Dot(radius=0.06, color=GREEN), self.note(s, size=20)).arrange(RIGHT, buff=0.15)
                            for s in items]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
            self.play(v.animate.shift(LEFT * 3.4), run_time=0.5)
            rows.move_to([0, v.get_y(), 0], aligned_edge=LEFT).shift(RIGHT * (v.get_right()[0] + 0.5))
            if rows.get_right()[0] > FW / 2 - 0.3:
                x0 = rows.get_left()[0]
                rows.scale_to_fit_width(FW / 2 - 0.3 - x0)
                rows.shift(RIGHT * (x0 - rows.get_left()[0]))
            acc = self.badge("accountable: engineers and the organisation, not the model", GREEN, 15)
            acc.next_to(rows, DOWN, buff=0.4, aligned_edge=LEFT)
            if acc.get_right()[0] > FW / 2 - 0.3:
                x0 = acc.get_left()[0]
                acc.scale_to_fit_width(FW / 2 - 0.3 - x0)
                acc.shift(RIGHT * (x0 - acc.get_left()[0]))
            self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows], lag_ratio=0.4), run_time=2.0)
            self.play(FadeIn(acc), run_time=0.4)

        self.question_slide("ACTIVITY · THINK-PAIR-SHARE",
                            "A vendor offers a model, 98 percent accurate, that decides when a pressure vessel\n"
                            "can skip its manual inspection. What would you ask before agreeing,\n"
                            "and who is accountable if it misses a failure?",
                            vessel, "Answer: good questions: accuracy on what data, and what is the recall on real "
                                    "failures; was it trained on vessels, service conditions, and failure modes like "
                                    "ours; how does it behave outside that range; can its decisions be explained and "
                                    "audited; what human check remains. On accountability: the engineers and the "
                                    "organization that choose to rely on it remain responsible; the model cannot be. "
                                    "Push pairs past 'test it more' toward what evidence would actually be convincing.",
                            vessel_reveal)

    def recap(self):
        self.next_slide(notes="Lab practice: train and cross-validate a classifier on a small plant dataset, report "
                              "its confusion matrix and recall, and write a short paragraph on whether it is fit for "
                              "use. Next: mini project workshop.")
        self.clear_body()
        self.drop_header()
        h = Text("Recap", font=SANS, font_size=44, color=ACCENT, weight="SEMIBOLD")
        pts = VGroup(*[self.note(s, size=24) for s in [
            "Machine learning estimates an input-output map from data:",
            "classification predicts categories, regression predicts numbers.",
            f"Every estimator follows create, {mono('fit')}, {mono('predict')}, {mono('score')}.",
            "Judge a model on held-out data; use cross-validation to compare",
            "models and tune hyperparameters, never the test set.",
            "Look beyond accuracy: confusion matrices, precision and recall",
            "expose what a model misses, and the engineer stays accountable.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        if pts.width > BODY_W:
            pts.scale_to_fit_width(BODY_W)
        nxt = Text("Next: mini project workshop", font=MONO, font_size=22, color=GREEN)
        VGroup(h, pts, nxt).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(ORIGIN)
        self.play(FadeIn(h), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in pts], lag_ratio=0.2), run_time=1.3)
        self.play(FadeIn(nxt), run_time=0.3)
