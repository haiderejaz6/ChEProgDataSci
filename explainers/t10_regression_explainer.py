"""T10 Data Visualization and Linear Regression: concept explainer (Manim + manim-slides).

Same style as the T8 and T9 explainers: one idea per slide, the code appears at once and its
real output follows on the next click. What changes for this topic is what gets pictured:

* a live plot canvas. Matplotlib runs with the Agg backend; a plot chunk prints nothing, so its
  "output" is the plot itself, redrawn natively in Manim from the real figure state after the
  chunk ran (limits, labels, title, lines, markers, scatter points, legend). Consecutive chunks
  build one figure step by step;
* the pictures behind a fit: anatomy of a figure, a window sliding along a time series, slope and
  intercept of a line, squared residuals shrinking as a candidate line reaches the least-squares
  line, residual sticks dropping into a residual plot, R squared as a bar, and the 1D versus 2D
  question behind scikit-learn.

    EXPLAINER_THEME=dark  manim-slides render t10_regression_explainer.py T10RegressionExplainer
    EXPLAINER_THEME=light manim-slides render t10_regression_explainer.py T10RegressionExplainer

explainers/build.py renders both themes and writes the page that picks one.
Speaker notes and answers are read from T10_Linear_Regression.ipynb.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import to_hex  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

from manim import (  # noqa: E402
    Arrow, Circle, DashedVMobject, DoubleArrow, Dot, Polygon, Rectangle, ReplacementTransform,
    Transform, UpdateFromAlphaFunc, VMobject, ValueTracker, always_redraw, linear, smooth,
)
from explainer_base import *  # noqa: E402,F401,F403 - shared frame, palette and building blocks
from explainer_base import ExplainerBase  # noqa: E402

NB_PATH = Path(__file__).resolve().parent.parent / "T10_Linear_Regression.ipynb"
_NB = json.loads(NB_PATH.read_text(encoding="utf-8"))["cells"]


def nbn(i: int) -> str:
    """Speaker notes: the notebook's notes cell i as plain text."""
    s = "".join(_NB[i]["source"]).strip()
    s = re.sub(r"^Detailed notes:\s*", "", s)
    return re.sub(r"[`*]", "", s)


# ---------------------------------------------------------------- text cache
_TXT: dict = {}


def tx(s, size=20, color=None, font=SANS, weight=None, slant=None):
    key = (s, size, color or INK, font, weight, slant)
    if key not in _TXT:
        kw = {}
        if weight:
            kw["weight"] = weight
        if slant:
            kw["slant"] = slant
        _TXT[key] = Text(s, font=font, font_size=size, color=color or INK, **kw)
    return _TXT[key].copy()


def fmt(v) -> str:
    s = f"{v:.6g}"
    return "0" if s in ("-0", "-0.0") else s


def nice_ticks(lo, hi, n=5):
    t = MaxNLocator(nbins=n, steps=[1, 2, 2.5, 5, 10]).tick_values(lo, hi)
    eps = (hi - lo) * 1e-9
    return [float(v) for v in t if lo - eps <= v <= hi + eps]


# ---------------------------------------------------------------- plot frame
class Plot:
    """Maps data to screen units and draws an axes frame with ticks and labels."""

    def __init__(self, cx, cy, W, H, xlim, ylim, xticks=None, yticks=None, xtl=None, ytl=None,
                 xlabel="", ylabel="", title="", left=0.95, bottom=0.78, right=0.25, top=None,
                 tick_size=16, grid=True, fixed=False):
        top = top if top is not None else (0.55 if (title or fixed) else 0.18)
        if not xlabel and not fixed:
            bottom = min(bottom, 0.5)
        if not ylabel and not fixed:
            left = min(left, 0.7)
        self.cx, self.cy, self.W, self.H = cx, cy, W, H
        self.xlim, self.ylim = (float(xlim[0]), float(xlim[1])), (float(ylim[0]), float(ylim[1]))
        self.x0 = cx - W / 2 + left
        self.y0 = cy - H / 2 + bottom
        self.w = W - left - right
        self.h = H - bottom - top
        self.xt = nice_ticks(*self.xlim) if xticks is None else list(xticks)
        self.yt = nice_ticks(*self.ylim) if yticks is None else list(yticks)
        self.xtl = xtl if xtl is not None else [fmt(t) for t in self.xt]
        self.ytl = ytl if ytl is not None else [fmt(t) for t in self.yt]
        self.xlabel, self.ylabel, self.title = xlabel, ylabel, title
        self.ts, self.grid = tick_size, grid

    # data -> screen
    def p(self, x, y):
        return np.array([self.x0 + (x - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * self.w,
                         self.y0 + (y - self.ylim[0]) / (self.ylim[1] - self.ylim[0]) * self.h, 0.0])

    def shift(self, d):
        self.cx += d[0]; self.cy += d[1]; self.x0 += d[0]; self.y0 += d[1]

    @property
    def sy(self):  # screen units per y unit
        return self.h / (self.ylim[1] - self.ylim[0])

    @property
    def sx(self):
        return self.w / (self.xlim[1] - self.xlim[0])

    def inside(self, pt, tol=1e-6):
        return (self.x0 - tol <= pt[0] <= self.x0 + self.w + tol
                and self.y0 - tol <= pt[1] <= self.y0 + self.h + tol)

    # ---- pieces
    def axes(self):
        box = Rectangle(width=self.w, height=self.h, fill_color=OUT_BG, fill_opacity=1,
                        stroke_color=MUTED, stroke_width=2)
        box.move_to([self.x0 + self.w / 2, self.y0 + self.h / 2, 0])
        g = VGroup(box)
        for t, lab in zip(self.xt, self.xtl):
            a = self.p(t, self.ylim[0])
            if self.grid:
                g.add(Line(a, a + UP * self.h, stroke_width=1, color=BORDER, stroke_opacity=0.6))
            g.add(Line(a, a + DOWN * 0.07, stroke_width=1.8, color=MUTED))
            g.add(tx(lab, self.ts, MUTED, MONO).move_to(a + DOWN * 0.25))
        for t, lab in zip(self.yt, self.ytl):
            a = self.p(self.xlim[0], t)
            if self.grid:
                g.add(Line(a, a + RIGHT * self.w, stroke_width=1, color=BORDER, stroke_opacity=0.6))
            g.add(Line(a, a + LEFT * 0.07, stroke_width=1.8, color=MUTED))
            g.add(tx(lab, self.ts, MUTED, MONO).next_to(a + LEFT * 0.1, LEFT, buff=0.02))
        return g

    def xlab(self):
        if not self.xlabel:
            return None
        t = tx(self.xlabel, 19, INK)
        if t.width > self.w:
            t.scale_to_fit_width(self.w)
        return t.move_to([self.x0 + self.w / 2, self.y0 - 0.58, 0])

    def ylab(self):
        if not self.ylabel:
            return None
        t = tx(self.ylabel, 19, INK).rotate(PI / 2)
        if t.height > self.h:
            t.scale_to_fit_height(self.h)
        return t.move_to([self.x0 - 0.76, self.y0 + self.h / 2, 0])

    def ttl(self):
        if not self.title:
            return None
        t = tx(self.title, 21, INK, weight="MEDIUM")
        if t.width > self.w:
            t.scale_to_fit_width(self.w)
        return t.move_to([self.x0 + self.w / 2, self.y0 + self.h + 0.3, 0])

    def frame(self):
        g = VGroup(self.axes())
        for m in (self.xlab(), self.ylab(), self.ttl()):
            if m is not None:
                g.add(m)
        return g

    # ---- drawing in data coordinates
    def line(self, xs, ys, color, width=3.5, dashed=False, opacity=1.0):
        """A polyline clipped to the axes box (dense sampling, runs outside are dropped)."""
        xs, ys = np.asarray(xs, float), np.asarray(ys, float)
        pts = [self.p(x, y) for x, y in zip(xs, ys)]
        dense = []
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(2, int(np.linalg.norm(b - a) / 0.04))
            for k in range(n):
                dense.append(a + (b - a) * k / n)
        dense.append(pts[-1])
        runs, cur = [], []
        for q in dense:
            if self.inside(q):
                cur.append(q)
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        g = VGroup()
        for r in runs:
            if len(r) < 2:
                continue
            m = VMobject(stroke_color=color, stroke_width=width, stroke_opacity=opacity)
            m.set_points_as_corners(np.array(r))
            if dashed:
                m = DashedVMobject(m, num_dashes=max(6, int(sum(np.linalg.norm(r[i + 1] - r[i])
                                                              for i in range(len(r) - 1)) / 0.2)),
                                   dashed_ratio=0.55)
            g.add(m)
        return g

    def dots(self, xs, ys, color, r=0.07, opacity=1.0):
        return VGroup(*[Dot(self.p(x, y), radius=r, color=color, fill_opacity=opacity,
                            stroke_width=0) for x, y in zip(xs, ys)])

    def dash(self, a, b, color=MUTED, width=2.5):
        return DashedLine(a, b, color=color, stroke_width=width, dash_length=0.12)


def DashedLine(a, b, color=MUTED, stroke_width=2.5, dash_length=0.12):
    from manim import DashedLine as _DL
    return _DL(a, b, color=color, stroke_width=stroke_width, dash_length=dash_length)


PI = math.pi


# ---------------------------------------------------------------- figure -> canvas
CYCLE = {"#1f77b4": BLUE, "#ff7f0e": ACCENT, "#2ca02c": GREEN, "#d62728": PURPLE, "#ff0000": RED,
         "#000000": INK}


def figure_spec(fig, recolor=None):
    """Read the drawable state of the first Axes of a real Matplotlib figure."""
    fig.canvas.draw()
    ax = fig.axes[0]
    cmap = dict(CYCLE)
    cmap.update(recolor or {})

    def colour(c):
        return cmap.get(to_hex(c).lower(), INK)

    xl, yl = ax.get_xlim(), ax.get_ylim()
    spec = {"xlim": tuple(map(float, xl)), "ylim": tuple(map(float, yl)),
            "xlabel": ax.get_xlabel(), "ylabel": ax.get_ylabel(), "title": ax.get_title()}
    ts_axis = "TimeSeries" in type(ax.xaxis.get_major_formatter()).__name__
    for name, axis, lim in (("x", ax.xaxis, xl), ("y", ax.yaxis, yl)):
        if name == "x" and ts_axis:  # pandas time axis: x is minutes since the epoch
            t0 = lim[0]
            ticks = [t0 + 120 * k for k in range(int((lim[1] - t0) // 120) + 1)]
            labels = [(np.datetime64(int(round(v)), "m").astype("datetime64[m]").astype(str)[11:16])
                      for v in ticks]
        else:
            locs = axis.get_majorticklocs()
            labs = [t.get_text().replace("−", "-").split("\n")[0] for t in axis.get_majorticklabels()]
            eps = abs(lim[1] - lim[0]) * 1e-9
            keep = [(float(v), s) for v, s in zip(locs, labs) if min(lim) - eps <= v <= max(lim) + eps]
            ticks, labels = [k[0] for k in keep], [k[1] for k in keep]
        spec[name + "ticks"], spec[name + "tl"] = ticks, labels
    series = []
    for ln in ax.get_lines():
        xy = np.asarray(ln.get_xydata(), float)
        xy = xy[~np.isnan(xy).any(axis=1)]
        series.append({"kind": "line", "xy": xy, "color": colour(ln.get_color()),
                       "dashed": ln.get_linestyle() == "--",
                       "marker": ln.get_marker() not in ("None", "", None),
                       "alpha": ln.get_alpha() if ln.get_alpha() is not None else 1.0,
                       "label": ln.get_label()})
    for c in ax.collections:
        off = np.asarray(c.get_offsets(), float)
        series.append({"kind": "scatter", "xy": off, "color": colour(c.get_facecolor()[0]),
                       "alpha": 1.0, "label": c.get_label(), "dashed": False, "marker": True})
    spec["series"] = series
    leg = ax.get_legend()
    spec["legend"] = [(s["color"], s["dashed"], s["kind"], s["label"]) for s in series
                      if not s["label"].startswith("_")] if leg else []
    return spec


class Canvas:
    """A figure spec drawn natively: named parts (frame, labels, series, legend) with change keys."""

    def __init__(self, spec, cx, cy, W, H, blank=False):
        self.parts = {}
        if blank:
            box = Rectangle(width=W - 0.4, height=H - 0.3, fill_color=OUT_BG, fill_opacity=1,
                            stroke_color=BORDER, stroke_width=2).move_to([cx, cy, 0])
            self.parts["axes"] = (box, "blank")
            self.pl = None
            return
        s = spec
        pl = self.pl = Plot(cx, cy, W, H, s["xlim"], s["ylim"], s["xticks"], s["yticks"], s["xtl"],
                            s["ytl"], s["xlabel"], s["ylabel"], s["title"], fixed=True)
        lims = (s["xlim"], s["ylim"], W, H)
        self.parts["axes"] = (pl.axes(), ("axes", lims, tuple(s["xtl"]), tuple(s["ytl"])))
        for name, m in (("xlabel", pl.xlab()), ("ylabel", pl.ylab()), ("title", pl.ttl())):
            if m is not None:
                self.parts[name] = (m, (name, s[name]))
        dense = []
        for i, se in enumerate(s["series"]):
            xy = se["xy"]
            if len(xy) == 0:
                continue
            if se["kind"] == "line":
                g = VGroup(pl.line(xy[:, 0], xy[:, 1], se["color"], 3.5, se["dashed"], se["alpha"]))
                if se["marker"]:
                    g.add(pl.dots(xy[:, 0], xy[:, 1], se["color"], 0.07, se["alpha"]))
            else:
                g = pl.dots(xy[:, 0], xy[:, 1], se["color"], 0.085)
            self.parts[f"s{i}"] = (g, ("series", lims, se["kind"], se["color"], se["dashed"], se["alpha"],
                                       hash(xy.tobytes())))
            for a, b in zip(xy[:-1], xy[1:]):
                for k in range(4):
                    dense.append(pl.p(*(a + (b - a) * k / 4)))
            dense.append(pl.p(*xy[-1]))
        if s["legend"]:
            self.parts["legend"] = (self._legend(s["legend"], dense), ("legend", tuple(s["legend"])))

    def _legend(self, entries, dense):
        pl = self.pl
        rows = VGroup()
        for color, dashed, kind, label in entries:
            if kind == "line":
                swatch = (pl.dash(ORIGIN, RIGHT * 0.5, color, 3.5) if dashed
                          else Line(ORIGIN, RIGHT * 0.5, color=color, stroke_width=3.5))
            else:
                swatch = Dot(radius=0.075, color=color)
            sw = VGroup(Line(ORIGIN, RIGHT * 0.5, stroke_width=0), swatch.move_to(RIGHT * 0.25))
            rows.add(VGroup(sw, tx(label, 17, INK)).arrange(RIGHT, buff=0.15))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        box = RoundedRectangle(corner_radius=0.08, width=rows.width + 0.35, height=rows.height + 0.3,
                               fill_color=PANEL, fill_opacity=0.95, stroke_color=BORDER, stroke_width=1.5)
        rows.move_to(box)
        g = VGroup(box, rows)
        best = None
        for corner in (UP + RIGHT, UP + LEFT, DOWN + RIGHT, DOWN + LEFT):
            tgt = np.array([pl.x0 + pl.w / 2 + corner[0] * (pl.w / 2 - 0.12),
                            pl.y0 + pl.h / 2 + corner[1] * (pl.h / 2 - 0.12), 0.0])
            g.move_to(tgt - np.array([corner[0] * box.width / 2, corner[1] * box.height / 2, 0]))
            hit = sum(1 for q in dense if abs(q[0] - g.get_x()) < box.width / 2 + 0.1
                      and abs(q[1] - g.get_y()) < box.height / 2 + 0.1)
            if best is None or hit < best[0]:
                best = (hit, g.get_center().copy())
        g.move_to(best[1])
        return g

    def mobs(self):
        return [m for m, _ in self.parts.values()]


class T10RegressionExplainer(ExplainerBase):
    """T10: Data Visualization and Linear Regression, as a concept explainer."""

    FOOTER = "CHE-226  ·  T10 Data Visualization and Linear Regression  ·  Concept explainer"

    def setup(self):
        super().setup()
        only = os.environ.get("T10_ONLY", "")  # development: animate only these sections
        self.only = set(only.split(",")) if only else None
        self.quiet = False
        self._pfig = None
        self._pspec = None
        self.ns["__name__"] = "__main__"

    # ---- development switch: run every chunk but only animate the chosen sections
    def play(self, *a, **k):
        if not self.quiet:
            super().play(*a, **k)

    def next_slide(self, *a, **k):
        if not self.quiet:
            super().next_slide(*a, **k)

    def wait(self, *a, **k):
        if not self.quiet:
            super().wait(*a, **k)

    def sect(self, key):
        self.quiet = self.only is not None and key not in self.only

    # ============================================================ small building blocks
    def tag(self, label):
        return Text(label, font=MONO, font_size=16, color=ACCENT, weight="BOLD")

    def fit_check(self, mob, what):
        self.check_fit(mob, what)
        return mob

    def put(self, mob, x=0, y=None, edge=UP):
        mob.move_to([x, self.top() if y is None else y, 0], aligned_edge=edge)
        return mob

    def question(self, label, prompt, size=24):
        if "\n" not in prompt:
            prompt = textwrap.fill(prompt, 72 if size >= 24 else 86)
        q = self.note(prompt, size=size)
        if q.width > BODY_W:
            q.scale_to_fit_width(BODY_W)
        head = VGroup(self.tag(label), q).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        head.move_to([LEFT_X, self.top(), 0], aligned_edge=UL)
        return head

    def cap(self, s, size=20, color=None):
        return tx(s, size, color or MUTED)

    def pill(self, text, color, size=18):
        t = tx(text, size, color, MONO, "BOLD")
        r = RoundedRectangle(corner_radius=0.1, width=t.width + 0.3, height=t.height + 0.22,
                             fill_color=color, fill_opacity=0.15, stroke_color=color, stroke_width=2)
        return VGroup(r, t.move_to(r))

    def cell(self, text, color=INK, size=0.85, fs=24, fill=PANEL, stroke=BORDER, opacity=1.0):
        sq = Square(side_length=size, stroke_color=stroke, stroke_width=2.5, fill_color=fill,
                    fill_opacity=opacity)
        t = tx(text, fs, color, MONO, "BOLD").move_to(sq)
        if t.width > size - 0.1:
            t.scale_to_fit_width(size - 0.1)
        return VGroup(sq, t)

    # ============================================================ chunks
    def output_panel(self, lines, err, under, size=24):
        if lines == [""]:
            box = RoundedRectangle(corner_radius=0.12, width=BODY_W, height=0.7, fill_color=OUT_BG,
                                   fill_opacity=1, stroke_color=GREEN, stroke_width=1.8,
                                   stroke_opacity=0.8)
            box.next_to(under, DOWN, buff=0.3).set_x(0)
            rows = tx("(no output)", 20, MUTED, SANS, slant="ITALIC").move_to(box.get_left() + RIGHT * 0.3,
                                                                              aligned_edge=LEFT)
            rows.set_y(box.get_y())
            label = Text("Out", font=MONO, font_size=16, color=GREEN, weight="BOLD")
            label.next_to(box, UP, buff=0.06, aligned_edge=LEFT)
            return VGroup(box, label, VGroup(rows))
        rows = VGroup()
        for k, ln in enumerate(lines):
            rows.add(Text(ln if ln.strip() else " ", font=MONO, font_size=size,
                          color=RED if (err and k == len(lines) - 1) else INK))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.16)
        cw = Text("M", font=MONO, font_size=size).width
        for t, ln in zip(rows, lines):
            lead = len(ln) - len(ln.lstrip(" "))
            if lead:
                t.shift(RIGHT * lead * cw)
        if rows.width > BODY_W - 0.6:
            rows.scale_to_fit_width(BODY_W - 0.6)
        box = RoundedRectangle(corner_radius=0.12, width=BODY_W, height=rows.height + 0.5,
                               fill_color=OUT_BG, fill_opacity=1, stroke_color=RED if err else GREEN,
                               stroke_width=1.8, stroke_opacity=0.8)
        box.next_to(under, DOWN, buff=0.3).set_x(0)
        rows.move_to(box.get_left() + RIGHT * 0.3, aligned_edge=LEFT).set_y(box.get_y())
        label = Text("Error" if err else "Out", font=MONO, font_size=16,
                     color=RED if err else GREEN, weight="BOLD")
        label.next_to(box, UP, buff=0.06, aligned_edge=LEFT)
        return VGroup(box, label, rows)

    def chunk(self, src, *, kind="demo", prompt="", notes="", answer_notes="", visual=None,
              after=None, code_size=24, plot=False, recolor=None, trim=None, last=False):
        """One code chunk: (visual) + code at once -> click -> real output.

        plot=True: the output is the Matplotlib figure, drawn in a canvas under the code.
        """
        src = textwrap.dedent(src).strip("\n")
        lines, err = run_cell(src, self.ns)
        if trim:
            lines = trim(lines)
        spec = prev = None
        if plot:
            fig = plt.gcf()
            spec = figure_spec(fig, recolor)
            prev = self._pspec if fig is self._pfig else None
            self._pfig, self._pspec = fig, spec
            if last:
                plt.close("all")  # like plt.show() in a notebook: the next plot starts a new figure

        self.new_slide(notes=notes)
        y = self.top()
        intro = []
        if kind != "demo":
            label = {"predict": "ACTIVITY · PREDICT, THEN RUN", "bug": "ACTIVITY · SPOT THE BUG",
                     "cold": "ACTIVITY · COLD CALL"}[kind]
            head = self.question(label, prompt, 20 if visual is not None else 24)
            intro.append(head)
            y = head.get_bottom()[1] - (0.18 if visual is not None else 0.3)
        vis = None
        if visual is not None:
            vis = visual()
            c0 = vis.get_center().copy()
            vis.move_to([0, y, 0], aligned_edge=UP)
            if hasattr(vis, "pl"):
                vis.pl.shift(vis.get_center() - c0)
            intro.append(vis)
            y = vis.get_bottom()[1] - 0.18
        scale = code_size / 24
        while True:
            code = self.make_code(compact_comments(src))
            code.scale(scale)
            code.move_to([0, y, 0], aligned_edge=UP)
            btn = self.run_button(code)
            if plot or visual is None:
                break
            out = self.output_panel(lines, err, btn, size=20 if visual is not None else 24)
            if out.get_bottom()[1] >= BOTTOM - 0.02 or scale <= 0.7:
                break
            scale -= 0.04
        canvas_old = canvas_new = out = None
        if plot:
            top = btn.get_bottom()[1] - 0.12
            H = min(5.0, top - BOTTOM)
            W = min(BODY_W, 8.4)
            cy = top - H / 2
            canvas_old = Canvas(prev, 0, cy, W, H, blank=prev is None)
            canvas_new = Canvas(spec, 0, cy, W, H)
            self.fit_check(VGroup(*canvas_new.mobs()), f"plot {src.splitlines()[0][:30]!r}")
            intro += canvas_old.mobs()
        else:
            out = self.output_panel(lines, err, btn, size=20 if visual is not None else 24)
            self.check_fit(out, f"chunk {src.splitlines()[0][:40]!r}")
        if vis is not None:
            self.check_fit(vis, f"visual {src.splitlines()[0][:30]!r}")

        self.play(*[FadeIn(m) for m in intro], FadeIn(code, shift=UP * 0.1), FadeIn(btn), run_time=0.45)
        if kind != "demo":
            anchor = out[0] if out is not None else canvas_old.mobs()[0]
            think = Text("Predict the output, then click", font=SANS, font_size=20, color=MUTED,
                         slant="ITALIC").move_to(anchor)
            self.play(FadeIn(think), run_time=0.25)
            self.next_slide(notes=answer_notes or notes)
            self.play(FadeOut(think), run_time=0.15)
        else:
            self.next_slide(notes=notes)
        self.play(Indicate(btn, color=GREEN, scale_factor=1.12), run_time=0.35)
        if plot:
            self.play(*self.canvas_anims(canvas_old, canvas_new), run_time=1.2)
        else:
            self.play(Create(out[0]), FadeIn(out[1]),
                      LaggedStart(*[FadeIn(r, shift=RIGHT * 0.12) for r in out[2]], lag_ratio=0.35),
                      run_time=min(0.5 + 0.2 * len(out[2]), 1.4))
        if after is not None and vis is not None:
            anims = after(vis)
            if anims:
                self.play(*anims, run_time=0.8)
        self.wait(0.1)  # let replaced mobjects settle into their clean final state
        return code, out, vis

    def plot_chunk(self, src, **kw):
        return self.chunk(src, plot=True, **kw)

    def canvas_anims(self, old, new):
        """Morph the old figure state into the new one; unchanged parts stay as they are."""
        anims = []
        for name in list(old.parts) + [n for n in new.parts if n not in old.parts]:
            o, n = old.parts.get(name), new.parts.get(name)
            if o and n and o[1] == "blank":
                anims += [FadeOut(o[0]), FadeIn(n[0])]
            elif o and n:
                if o[1] != n[1]:
                    anims.append(ReplacementTransform(o[0], n[0]))
                continue
            if n and not o:
                if name[0] == "s" and name[1:].isdigit():
                    anims.append(Create(n[0]) if n[1][2] == "line" else
                                 LaggedStart(*[FadeIn(d, scale=1.5) for d in n[0]], lag_ratio=0.12))
                else:
                    anims.append(FadeIn(n[0]))
            elif o and not n:
                anims.append(FadeOut(o[0]))
        return anims

    def cold(self, prompt, build, reveal, notes="", answer_notes=""):
        """A cold-call slide without code: question and a picture, then the answer on the click."""
        self.new_slide(notes=notes)
        head = self.question("ACTIVITY · COLD CALL", prompt)
        vis = build(head.get_bottom()[1] - 0.25)
        self.play(FadeIn(head), *[FadeIn(m) for m in vis.mobs], run_time=0.5)
        self.next_slide(notes=answer_notes or notes)
        reveal(vis)

    def predict_visual(self, prompt, src, build, reveal, notes="", answer_notes="", code_size=24):
        """Predict, then run: a picture above the code, the answer drawn on top after the click."""
        def after(v):
            reveal(v)
        return self.chunk(src, kind="predict", prompt=prompt, visual=build, after=after,
                          notes=notes, answer_notes=answer_notes, code_size=code_size)

    def sneak(self, title, body, notes=""):
        self.new_slide(notes=notes)
        tag = self.tag("SNEAK PEEK")
        h = tx(title, 28, INK, weight="SEMIBOLD")
        paras = VGroup(*[self.note(l, size=26) for l in body]).arrange(DOWN, aligned_edge=LEFT, buff=0.28)
        if paras.width > BODY_W:
            paras.scale_to_fit_width(BODY_W)
        VGroup(tag, h, paras).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(
            [LEFT_X, self.top(), 0], aligned_edge=UL)
        self.play(FadeIn(tag), FadeIn(h), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in paras],
                                                      lag_ratio=0.3), run_time=1.0)

    # ============================================================ shared plots
    def data(self):
        from scipy import stats
        T, mV = self.ns["T_cal"], self.ns["mV_cal"]
        return T, mV, self.ns.get("fit") or stats.linregress(T, mV)

    def cal_plot(self, cx, cy, W, H, **kw):
        T, mV, fit = self.data()
        kw.setdefault("xlabel", "T (C)")
        kw.setdefault("ylabel", "output (mV)")
        return Plot(cx, cy, W, H, kw.pop("xlim", (-10, 310)), kw.pop("ylim", (-1, 14)), **kw)

    # ============================================================ the deck
    def construct(self):
        self.sect("title")
        self.title_slides()
        for key, fn in (("s1", self.s1_plotting), ("s2", self.s2_series), ("s3", self.s3_time),
                        ("s4", self.s4_linear), ("s5", self.s5_linregress)):
            self.sect(key)
            fn()
        self.sect("break")
        self.class_break()
        for key, fn in (("s6", self.s6_fitted), ("s7", self.s7_extrap), ("s8", self.s8_resid),
                        ("s9", self.s9_material), ("s10", self.s10_sklearn)):
            self.sect(key)
            fn()
        self.sect("recap")
        self.recap()

    def title_slides(self):
        t = Text("T10", font=MONO, font_size=110, color=ACCENT, weight="BOLD")
        ttl = Text("Data Visualization and Linear Regression", font=SANS, font_size=40, color=INK,
                   weight="SEMIBOLD")
        if ttl.width > BODY_W:
            ttl.scale_to_fit_width(BODY_W)
        sub = Text("CHE-226  Programming and Data Science", font=SANS, font_size=24, color=MUTED)
        ed = Text("Concept explainer", font=MONO, font_size=22, color=GREEN)
        VGroup(t, ttl, sub, ed).arrange(DOWN, buff=0.35).shift(UP * 0.3)
        self.play(FadeIn(t, shift=DOWN * 0.3), FadeIn(ttl), run_time=0.8)
        self.play(FadeIn(sub), FadeIn(ed, shift=UP * 0.2), run_time=0.5)

        self.next_slide(notes="Learning objective: plot process data and time series with Matplotlib and "
                              "pandas, fit a straight line to data with linregress and scikit-learn, and judge "
                              "the fit with residuals and R squared before trusting its predictions. Teaches "
                              "KA-01. Spans two class meetings.")
        self.clear_body()
        head = Text("Learning objective", font=MONO, font_size=18, color=ACCENT, weight="BOLD")
        body = VGroup(*[self.note(s, size=26) for s in [
            "Plot process data and time series with Matplotlib",
            "and pandas.",
            f"Fit a straight line with {mono('linregress')} and scikit-learn.",
            "Judge the fit with residuals and R² before",
            "trusting its predictions.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        how = VGroup(*[self.note(s, size=22, color=MUTED) for s in [
            "Each idea gets a picture: the figure's parts, a sliding window,",
            "the squares of a fit. Plots are drawn from the <b>real figure</b>",
            "after the code runs: click to run it.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        VGroup(head, body, how).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(ORIGIN)
        if body.width > BODY_W:
            VGroup(head, body, how).scale_to_fit_width(BODY_W)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(b, shift=RIGHT * 0.2) for b in body],
                                            lag_ratio=0.25), run_time=1.0)
        self.play(FadeIn(how), run_time=0.4)

        self.agenda("Agenda: This Class", [
            "1.  Plotting with Matplotlib",
            "2.  Several series on one plot",
            "3.  Time series and rolling averages",
            "4.  What is a linear relationship?",
            "5.  Fitting a line with linregress",
        ])

    # ------------------------------------------------------------ 1
    def s1_plotting(self):
        self.section("1", "Plotting with Matplotlib")
        self.concept([
            f"{mono('plt.subplots')} makes a figure and axes; {mono('ax.plot(x, y)')} draws a line.",
            "Always label both axes with units and give the plot a title.",
        ], notes=nbn(5))

        self.visual_slide(notes="The parts of a figure. The figure is the whole page, the axes is the "
                                "rectangle where data is drawn, and every label belongs to the axes.")
        self.anatomy()

        self.chunk('''
            import numpy as np
            import matplotlib.pyplot as plt
            plt.rcParams.update({"font.size": 14})
        ''', notes="Imports, and one rcParams line so the labels are readable on a projector.")
        self.chunk('''
            t_min = np.arange(8)
            T_K = np.array([350, 352, 351, 355, 358, 360, 359, 361])
            print(T_K)
        ''', notes="Eight temperature readings, one per minute. The print is added here to show the data.")
        self.plot_chunk('''
            fig, ax = plt.subplots(figsize=(6, 4.5))
        ''', notes="A figure and one axes. Empty for now: default limits 0 to 1, no data.")
        self.plot_chunk('''
            ax.plot(t_min, T_K, marker="o")
        ''', notes="ax.plot draws the line; marker='o' shows the actual measurements.")
        self.plot_chunk('''
            ax.set_xlabel("Time (min)"); ax.set_ylabel("Temperature (K)")
        ''', notes="Labels with units are not decoration; a plot without them cannot be checked or reused.")
        self.plot_chunk('''
            ax.set_title("Reactor temperature, T1 data")
        ''', last=True, notes="The notebook's figure is now complete. plt.show() is left out: in the deck the figure "
                   "is drawn from the real Matplotlib state.")

        spec = self._pspec

        def build(ytop):
            c = Canvas(spec, 0, ytop - 2.2, 9.0, 4.4)
            c.mobs = c.mobs()
            c.top = ytop
            c.note1 = self.cap("question: is it drifting?", 24, ACCENT).move_to([0, -3.1, 0])
            c.mobs.append(c.note1)
            return c

        def reveal(c):
            def make(a):
                s = dict(spec)
                lo, hi = spec["ylim"]
                s["ylim"] = (lo + (0 - lo) * a, hi + (400 - hi) * a)
                s["yticks"] = nice_ticks(*s["ylim"])
                s["ytl"] = [fmt(t) for t in s["yticks"]]
                return s
            hold = VGroup(*[m for m in c.mobs if m is not c.note1])
            self.remove(*hold.submobjects)
            self.add(hold)

            def upd(m, a):
                cv = Canvas(make(a), 0, c.top - 2.2, 9.0, 4.4)
                m.become(VGroup(*cv.mobs()))
            self.play(FadeOut(c.note1), run_time=0.2)
            self.play(UpdateFromAlphaFunc(hold, upd), run_time=3.0, rate_func=smooth)
            n2 = VGroup(tx("question: how hot?", 24, BLUE),
                        tx("the same 11 K rise now looks almost flat", 22, MUTED)).arrange(RIGHT, buff=0.5)
            n2.move_to([0, -3.1, 0])
            self.play(FadeIn(n2), run_time=0.5)
        self.cold("The y-axis above starts at 350 K, not 0 K. Does that exaggerate the warming trend?\n"
                  "When is a non-zero axis the right choice?", build, reveal, notes=nbn(5),
                  answer_notes=nbn(7))

    def anatomy(self):
        T = np.array([350, 352, 351, 355, 358, 360, 359, 361])
        pl = Plot(0.3, -0.45, 4.9, 4.5, (-0.35, 7.35), (348, 363), xlabel="Time (min)",
                  ylabel="Temperature (K)", title="Reactor temperature, T1 data", tick_size=14)
        figbox = RoundedRectangle(corner_radius=0.15, width=5.3, height=4.9, fill_color=PANEL,
                                  fill_opacity=1, stroke_color=BLUE, stroke_width=3.5)
        figbox.move_to([0.3, -0.45, 0])
        axes = pl.axes()
        outline = Rectangle(width=pl.w, height=pl.h, stroke_color=GREEN, stroke_width=4, fill_opacity=0)
        outline.move_to([pl.x0 + pl.w / 2, pl.y0 + pl.h / 2, 0])
        xs = np.arange(8)
        ln = pl.line(xs, T, ACCENT, 4)
        mk = pl.dots(xs, T, BLUE, 0.08)
        xl, yl, tt = pl.xlab(), pl.ylab(), pl.ttl()
        self.play(FadeIn(figbox), run_time=0.4)
        self.play(FadeIn(axes), Create(outline), run_time=0.5)
        self.play(Create(ln), FadeIn(mk), run_time=0.7)
        self.play(FadeIn(xl), FadeIn(yl), FadeIn(tt), run_time=0.5)

        def call(text, color, pos, target):
            t = tx(text, 22, color, SANS, "SEMIBOLD").move_to(pos, aligned_edge=LEFT)
            ar = Arrow(t.get_left(), target, buff=0.1, color=color, stroke_width=3,
                       max_tip_length_to_length_ratio=0.25)
            return VGroup(t, ar)
        items = [
            ("Figure", BLUE, [3.3, 1.6, 0], figbox.get_right() + UP * 0.9, figbox),
            ("Axes", GREEN, [3.3, 0.55, 0], [pl.x0 + pl.w, pl.y0 + pl.h * 0.6, 0], outline),
            ("line", ACCENT, [3.3, -0.3, 0], pl.p(5.5, (T[5] + T[6]) / 2), ln),
            ("marker", BLUE, [3.3, -1.1, 0], pl.p(6, T[6]) + RIGHT * 0.09, mk[6]),
            ("x-axis label", ACCENT, [3.3, -1.9, 0], xl.get_right() + RIGHT * 0.05, xl),
            ("title", INK, [3.3, 2.55, 0], tt.get_right() + RIGHT * 0.05, tt),
        ]
        for text, col, pos, tgt, el in items:
            c = call(text, col, pos, tgt)
            self.play(FadeIn(c), Indicate(el, color=col, scale_factor=1.04), run_time=0.55)
        yl_call = VGroup(tx("y-axis label", 22, ACCENT, SANS, "SEMIBOLD"))
        yl_call[0].move_to([-4.0, -0.4, 0])
        # the y label sits at the far left of the figure: callout from the left edge
        yl_call.add(Arrow(yl_call[0].get_right(), yl.get_left() + LEFT * 0.0, buff=0.08, color=ACCENT,
                          stroke_width=3, max_tip_length_to_length_ratio=0.3))
        self.fit_check(VGroup(figbox, yl_call), "anatomy")
        self.play(FadeIn(yl_call), Indicate(yl, color=ACCENT, scale_factor=1.15), run_time=0.55)

    # ------------------------------------------------------------ 2
    def curves(self):
        ns = self.ns
        return ns["V"], ns["P_ideal"], ns["P_vdw"]

    def s2_series(self):
        self.section("2", "Several Series on One Plot")
        self.concept([
            f"Calling {mono('ax.plot')} again adds another series to the same axes.",
            f"{mono('label=')} plus {mono('ax.legend()')} identifies each one;",
            "line styles keep them distinguishable in print.",
        ], notes=nbn(11))
        self.chunk('''
            R, T = 0.08314, 300.0
            a_w, b_w = 3.640, 0.04267
            print(R * T, "bar L/mol")
        ''', notes="Gas constant and temperature, and the van der Waals constants for CO2. "
                   "The print is added to show R T.")
        self.chunk('''
            V = np.linspace(0.1, 1.0, 100)
            print(V[:3], V[-1])
        ''', notes="Molar volume, 100 points from 0.1 to 1.0 L/mol, a NumPy array.")
        self.chunk('''
            P_ideal = R * T / V
            P_vdw = R * T / (V - b_w) - a_w / V**2
            print(P_ideal[:2].round(1), P_vdw[:2].round(1))
        ''', notes="Each pressure curve is one vectorized line, no loop. The second has the real-gas "
                   "correction: excluded volume b and attraction a.")
        self.plot_chunk('''
            fig, ax = plt.subplots(figsize=(6, 4.5))
        ''')
        self.plot_chunk('''
            ax.plot(V, P_ideal, label="ideal gas")
        ''', notes="The first series. label= is stored for the legend.")
        self.plot_chunk('''
            ax.plot(V, P_vdw, "--", label="van der Waals")
        ''', notes="A second ax.plot adds a series to the same axes; '--' makes it dashed.")
        self.plot_chunk('''
            ax.set_xlabel("V (L/mol)"); ax.set_ylabel("P (bar)"); ax.legend()
        ''', notes="Labels with units, and legend() builds the key from the labels.", last=True)

        self.visual_slide(notes="The gap between the two curves is the real-gas correction. It is large "
                                "at small volume and fades as V grows: the curves meet.")
        V, Pi, Pv = self.curves()
        pl = Plot(-0.6, -0.3, 8.6, 5.2, (0, 1.05), (0, 260), xlabel="V (L/mol)", ylabel="P (bar)")
        self.play(FadeIn(pl.frame()), run_time=0.5)
        a = pl.line(V, Pi, BLUE)
        b = pl.line(V, Pv, ACCENT, dashed=True)
        self.play(Create(a), Create(b), run_time=0.9)
        shade = Polygon(*([pl.p(v, p) for v, p in zip(V, Pi)] + [pl.p(v, p) for v, p in zip(V[::-1], Pv[::-1])]),
                        fill_color=PURPLE, fill_opacity=0.3, stroke_width=0)
        self.play(FadeIn(shade), run_time=0.7)
        lab = tx("the gap: the real-gas effect", 22, PURPLE, SANS, "SEMIBOLD").move_to(pl.p(0.52, 130))
        self.play(FadeIn(lab), run_time=0.4)
        l2 = tx("big at small V", 20, MUTED).move_to(pl.p(0.2, 200)).shift(RIGHT * 0.9)
        l3 = tx("curves meet at large V", 20, MUTED).move_to(pl.p(0.8, 85))
        self.play(FadeIn(l2), FadeIn(l3), run_time=0.4)

        self.sneak("T-04.02.01 PVT Behaviour (KA-04)", [
            "Real gases depart from PV = nRT at high pressure and small volume.",
            "Plotting both curves shows where, and by how much.",
            "You will study equations of state fully in chemical engineering thermodynamics.",
        ], notes="Preview of thermodynamics: the plot you just made is the PVT diagram idea.")

        def build():
            pl = Plot(0, 0, 7.4, 2.45, (0, 1.05), (0, 260), xlabel="V (L/mol)", ylabel="P (bar)", tick_size=14,
                      bottom=0.62, left=0.9)
            g = VGroup(pl.frame(), pl.line(V, Pi, BLUE), pl.line(V, Pv, ACCENT, dashed=True))
            g.pl = pl
            return g

        def reveal(g):
            pl = g.pl
            V1 = 0.5
            pi, pv = self.ns["R"] * self.ns["T"] / V1, self.ns["R"] * self.ns["T"] / (V1 - self.ns["b_w"]) - self.ns["a_w"] / V1 ** 2
            vl = pl.dash(pl.p(V1, 0), pl.p(V1, 260), MUTED)
            d1, d2 = Dot(pl.p(V1, pi), radius=0.09, color=BLUE), Dot(pl.p(V1, pv), radius=0.09, color=ACCENT)
            l1 = tx(f"{pi:.1f} bar", 20, BLUE, MONO, "BOLD").next_to(d1, RIGHT, buff=0.15).shift(UP * 0.3)
            l2 = tx(f"{pv:.1f} bar", 20, ACCENT, MONO, "BOLD").next_to(d2, RIGHT, buff=0.15).shift(DOWN * 0.3)
            self.play(Create(vl), run_time=0.4)
            self.play(FadeIn(d1), FadeIn(d2), FadeIn(l1), FadeIn(l2), run_time=0.5)
        self.predict_visual(
            "At V = 0.5 L/mol, is the real-gas pressure of CO2 above or below the ideal-gas value? "
            "Decide from the plot, then check the numbers.",
            '''
            V1 = 0.5
            print(f"ideal {R * T / V1:.1f} bar, "
                  f"vdW {R * T / (V1 - b_w) - a_w / V1**2:.1f} bar")
            ''', build, reveal, notes=nbn(11), answer_notes=nbn(15), code_size=20)

    # ------------------------------------------------------------ 3
    def s3_time(self):
        self.section("3", "Time Series and Rolling Averages")
        self.concept([
            "A time series is a sequence of values in time order.",
            f"A pandas Series with a time index plots in one call, and {mono('rolling(n).mean()')}",
            "smooths noise with a moving average.",
        ], notes=nbn(19))
        self.chunk('''
            import pandas as pd
            rng = np.random.default_rng(0)
        ''', notes="pandas, and a seeded random generator so the noise is the same every time (as in T4).")
        self.chunk('''
            times = pd.date_range("2026-10-05 08:00", periods=48, freq="15min")
            print(len(times), times[-1])
        ''', notes="A regular time index: 48 readings, 15 minutes apart, 08:00 to 19:45.")
        self.chunk('''
            T_out = pd.Series(360 + 0.1 * np.arange(48)
                              + rng.normal(0, 1.5, 48), index=times)
            print(T_out.head(3).round(1))
        ''', notes="Slow upward drift plus random noise, labelled by the time index.")
        self.plot_chunk('''
            ax = T_out.plot(figsize=(6, 4.5), alpha=0.5, label="raw")
        ''', notes="Series.plot calls Matplotlib and uses the index as the x-axis; alpha=0.5 makes the "
                   "raw line faint so the smooth one stands out.")
        self.plot_chunk('''
            T_out.rolling(8).mean().plot(ax=ax, label="2 h moving average")
        ''', notes="The smooth curve starts after the first 7 points: a window of 8 needs 8 readings.")
        self.plot_chunk('''
            ax.set_xlabel("Time"); ax.set_ylabel("Outlet T (K)"); ax.legend()
        ''', last=True)

        self.visual_slide(notes="rolling(8).mean() averages each value with the seven before it: two hours "
                                "at 15-minute sampling. Wider windows smooth more but respond later.")
        self.rolling_visual()

        def build():
            cells = VGroup(*[self.cell(f"{v:.0f}", INK, 0.8, 22) for v in (350, 353, 356, 353, 350)])
            cells.arrange(RIGHT, buff=0.15)
            res = VGroup(*[self.cell("", INK, 0.8, 22, fill=BG, stroke=BORDER, opacity=0.3) for _ in range(5)])
            res.arrange(RIGHT, buff=0.15)
            lab1 = tx("s", 22, MUTED, MONO).next_to(cells, LEFT, buff=0.3)
            lab2 = tx("rolling(3).mean()", 18, MUTED, MONO).next_to(res, LEFT, buff=0.3)
            res.shift(DOWN * 1.05)
            lab2.next_to(res, LEFT, buff=0.3)
            cells.shift(DOWN * 0.0)
            lab1.next_to(cells, LEFT, buff=0.3)
            g = VGroup(cells, res, lab1, lab2)
            g.cells, g.res = cells, res
            g.shift(RIGHT * 1.2)
            return g

        def reveal(g):
            cells, res = g.cells, g.res
            vals = [350.0, 353.0, 356.0, 353.0, 350.0]
            win = Rectangle(width=3 * 0.95 - 0.15 + 0.1, height=0.95, stroke_color=ACCENT, stroke_width=5,
                            fill_opacity=0).move_to(VGroup(*cells[0:3]))
            self.play(Create(win), run_time=0.3)
            for i in range(5):
                if i >= 2:
                    v = float(np.mean(vals[i - 2:i + 1]))
                    new = self.cell(f"{v:.1f}", GREEN, 0.8, 18, fill=PANEL, stroke=GREEN).move_to(res[i])
                else:
                    new = self.cell("nan", MUTED, 0.8, 18, fill=BG, stroke=BORDER, opacity=0.5).move_to(res[i])
                if i:
                    self.play(win.animate.move_to(VGroup(*cells[max(0, i - 2):i + 1]).get_center()
                                                  if i >= 2 else win.get_center()), run_time=0.35)
                self.play(ReplacementTransform(res[i], new), run_time=0.3)
                res[i] = new
            self.play(FadeOut(win), run_time=0.3)
        self.predict_visual(
            "A 3-point rolling mean of five readings. How many values come back, and what are the first two?",
            '''
            s = pd.Series([350.0, 353.0, 356.0, 353.0, 350.0])
            print(s.rolling(3).mean().tolist())
            ''', build, reveal, notes=nbn(19), answer_notes=nbn(22))

    def rolling_visual(self):
        T = self.ns["T_out"].values
        times = self.ns["times"]
        n = 48
        sm = np.array([np.nan] * 7 + [T[i - 7:i + 1].mean() for i in range(7, n)])
        lo, hi = math.floor(T.min()) - 1, math.ceil(T.max()) + 1
        xt = list(range(0, 48, 8))
        pl = Plot(0, 0.15, 9.8, 5.4, (-1, 48), (lo, hi), xticks=xt, xtl=[times[i].strftime("%H:%M") for i in xt],
                  xlabel="Time", ylabel="Outlet T (K)")
        self.play(FadeIn(pl.frame()), run_time=0.5)
        raw = pl.line(range(n), T, BLUE, 2.5, opacity=0.5)
        dots = pl.dots(range(n), T, BLUE, 0.05, 0.8)
        self.play(Create(raw), FadeIn(dots), run_time=0.8)

        def window(i):
            xl, xr = pl.p(i - 7 - 0.4, 0)[0], pl.p(i + 0.4, 0)[0]
            rect = Rectangle(width=xr - xl, height=pl.h, fill_color=ACCENT, fill_opacity=0.15,
                             stroke_color=ACCENT, stroke_width=3).move_to([(xl + xr) / 2, pl.y0 + pl.h / 2, 0])
            m = T[i - 7:i + 1].mean()
            ml = Line(pl.p(i - 7 - 0.4, m), pl.p(i + 0.4, m), color=GREEN, stroke_width=4)
            d = Dot(pl.p(i, m), radius=0.09, color=GREEN)
            return VGroup(rect, ml, d)
        w = window(7)
        c1 = self.cap("first 7 points: no full window yet (NaN)", 20, MUTED).move_to([0, -3.15, 0])
        self.play(FadeIn(w), FadeIn(c1), run_time=0.6)
        c2 = tx("mean of the 8 points in the window", 20, ACCENT).move_to([0, -3.15, 0])
        self.play(ReplacementTransform(c1, c2), run_time=0.4)
        trail = VGroup()
        drop = Dot(pl.p(7, sm[7]), radius=0.06, color=GREEN)
        trail.add(drop)
        self.play(FadeIn(drop, scale=2), run_time=0.4)
        for i in (8, 9, 10):
            nw = window(i)
            d = Dot(pl.p(i, sm[i]), radius=0.06, color=GREEN)
            trail.add(d)
            self.play(Transform(w, nw), FadeIn(d, scale=2), run_time=0.7)
        for i in range(11, n):
            nw = window(i)
            d = Dot(pl.p(i, sm[i]), radius=0.06, color=GREEN)
            trail.add(d)
            self.play(Transform(w, nw), FadeIn(d), run_time=0.09, rate_func=linear)
        curve = pl.line(range(7, n), sm[7:], GREEN, 4.5)
        c3 = tx("each window's mean joins the smooth curve", 20, GREEN).move_to([0, -3.15, 0])
        self.play(FadeOut(w), FadeOut(trail), Create(curve), ReplacementTransform(c2, c3), run_time=0.9)

    # ------------------------------------------------------------ 4
    def s4_linear(self):
        self.section("4", "What Is a Linear Relationship?")
        self.concept([
            f"Two quantities are linearly related if {mono('y = m x + b')}:",
            "the slope m is the change in y per unit x,",
            "and the intercept b is y at x = 0. Each has units.",
        ], notes=nbn(26))

        self.visual_slide(notes=nbn(26))
        self.line_visual()

        self.chunk('''
            m = 0.0410          # mV per C
            b = 0.00            # mV at 0 C
        ''', notes="The slope has units mV per C: the thermocouple's sensitivity. The intercept is the "
                   "output at 0 C.")

        def build():
            pl = Plot(0, 0, 7.6, 2.4, (-10, 310), (-1, 14), xlabel="T (C)", ylabel="mV", tick_size=14,
                      bottom=0.62, left=0.8)
            xs = np.array([0.0, 300.0])
            g = VGroup(pl.frame(), pl.line(xs, 0.041 * xs, BLUE, 3))
            g.pl = pl
            return g

        def after(g):
            pl = g.pl
            Tc = self.ns["T_C"]
            mv = self.ns["mV"]
            dots = pl.dots(Tc, mv, ACCENT, 0.1)
            labs = VGroup(*[tx(f"{v:g}", 18, ACCENT, MONO, "BOLD").next_to(pl.p(t, v), UL, buff=0.1)
                            for t, v in zip(Tc, mv)])
            self.play(LaggedStart(*[FadeIn(d, scale=2) for d in dots], lag_ratio=0.3), FadeIn(labs), run_time=0.9)
            return []
        self.chunk('''
            T_C = np.array([0.0, 100.0, 250.0])
            mV = m * T_C + b
            print(mV)
        ''', visual=build, after=after, notes="Vectorized: one line gives the output at all three "
                                            "temperatures. The three points sit on the line.")

        def build_c(ytop):
            H = ytop - BOTTOM - 0.1
            pl = Plot(-0.6, ytop - H / 2, 8.4, H, (0, 20), (-20, 45), xlabel="signal (mA)", ylabel="flow (kg/h)")
            c = type("V", (), {})()
            c.pl = pl
            c.mobs = [pl.frame()]
            return c

        def reveal_c(c):
            pl = c.pl
            xs = np.array([0.0, 20.0])
            ys = 2.5 * xs - 10
            red = Rectangle(width=4 * pl.sx, height=pl.h, fill_color=RED, fill_opacity=0.2,
                            stroke_width=0).move_to([pl.p(2, 0)[0], pl.y0 + pl.h / 2, 0])
            lab = tx("outside calibrated range", 19, RED, SANS, "SEMIBOLD").rotate(PI / 2).move_to(
                pl.p(2, 22))
            ok = tx("calibrated: 4 to 20 mA", 19, GREEN, SANS, "SEMIBOLD").move_to(pl.p(15.3, 8))
            line = pl.line(xs, ys, BLUE, 4.5)
            zero = pl.dash(pl.p(0, 0), pl.p(20, 0), MUTED, 2)
            self.play(FadeIn(red), FadeIn(lab), run_time=0.5)
            self.play(Create(line), FadeIn(zero), run_time=0.9)
            d0 = Dot(pl.p(0, -10), radius=0.1, color=RED)
            l0 = tx("intercept: -10 kg/h at 0 mA", 19, RED, MONO, "BOLD").move_to(pl.p(0.5, -15.5), aligned_edge=LEFT)
            d4 = Dot(pl.p(4, 0), radius=0.1, color=GREEN)
            l4 = tx("4 mA gives 0 kg/h", 19, GREEN, MONO, "BOLD").move_to(pl.p(4.4, -4.5), aligned_edge=LEFT)
            self.play(FadeIn(d0), FadeIn(l0), FadeIn(d4), FadeIn(l4), FadeIn(ok), run_time=0.7)
            sl = tx("slope 2.5 kg/h per mA", 22, BLUE, SANS, "SEMIBOLD").move_to(pl.p(14.5, 38)).shift(LEFT * 0.9)
            self.play(FadeIn(sl), run_time=0.6)
        self.cold("A calibration line for a flow meter reads flow = 2.5 * signal - 10, with flow in kg/h and "
                  "signal in mA. What are the units of 2.5 and of -10, and what does -10 tell you?",
                  build_c, reveal_c, notes=nbn(26), answer_notes=nbn(28))

    def line_visual(self):
        pl = Plot(-1.8, -0.2, 6.4, 5.6, (0, 300), (-3, 24), xlabel="T (C)", ylabel="output (mV)")
        m, b = ValueTracker(0.041), ValueTracker(0.0)
        xs = np.array([0.0, 300.0])
        self.play(FadeIn(pl.frame()), run_time=0.5)
        line = always_redraw(lambda: pl.line(xs, m.get_value() * xs + b.get_value(), BLUE, 4.5))
        yat = lambda x: m.get_value() * x + b.get_value()  # noqa: E731

        def tri():
            a, c, d = pl.p(100, yat(100)), pl.p(200, yat(100)), pl.p(200, yat(200))
            run = Line(a, c, color=ACCENT, stroke_width=5)
            rise = Line(c, d, color=GREEN, stroke_width=5)
            t1 = tx("run = 100 C", 18, ACCENT, MONO).next_to(run, DOWN, buff=0.08)
            t2 = tx(f"rise = {m.get_value() * 100:.2f} mV", 18, GREEN, MONO).next_to(rise, RIGHT, buff=0.1)
            return VGroup(run, rise, t1, t2)
        triangle = always_redraw(tri)
        icpt = always_redraw(lambda: VGroup(
            Dot(pl.p(0, b.get_value()), radius=0.1, color=PURPLE),
            tx(f"b = {b.get_value():.2f} mV", 20, PURPLE, MONO, "BOLD").move_to(
                pl.p(0, b.get_value()) + RIGHT * 1.05 + DOWN * 0.3)))
        read_m = always_redraw(lambda: tx(f"m = {m.get_value():.3f} mV per C", 21, GREEN, MONO, "BOLD")
                               .move_to([3.45, 1.7, 0]))
        read_b = always_redraw(lambda: tx(f"b = {b.get_value():.2f} mV", 21, PURPLE, MONO, "BOLD")
                               .move_to([3.45, 0.9, 0]))
        eq = tx("y = m x + b", 30, INK, MONO, "BOLD").move_to([3.45, 2.7, 0])
        self.play(Create(line), run_time=0.6)
        self.play(FadeIn(triangle), run_time=0.5)
        rr = self.note("slope: <b>rise / run</b>\nchange in y per unit x", size=20, color=MUTED).move_to([3.45, -0.1, 0])
        self.play(FadeIn(eq), FadeIn(read_m), FadeIn(rr), run_time=0.5)
        self.play(FadeIn(icpt), FadeIn(read_b), run_time=0.5)
        t_cap = tx("change m: the line tilts", 22, GREEN, SANS, "SEMIBOLD").move_to([3.45, -1.5, 0])
        self.play(FadeIn(t_cap), run_time=0.3)
        for v in (0.07, 0.015, 0.041):
            self.play(m.animate.set_value(v), run_time=1.3)
        t_cap2 = tx("change b: the line shifts", 22, PURPLE, SANS, "SEMIBOLD").move_to([3.45, -2.2, 0])
        self.play(FadeIn(t_cap2), run_time=0.3)
        for v in (4.0, -2.0, 0.0):
            self.play(b.animate.set_value(v), run_time=1.3)

    # ------------------------------------------------------------ 5
    def s5_linregress(self):
        self.section("5", "Fitting a Line with linregress")
        self.concept([
            f"{mono('scipy.stats.linregress(x, y)')} finds the least-squares line through noisy data.",
            f"It returns the slope, the intercept, and {mono('rvalue')}, the correlation coefficient.",
        ], notes=nbn(32))
        self.chunk('''
            from scipy import stats
            rng = np.random.default_rng(1)
        ''', notes="SciPy's stats module, and a fresh seeded generator so the calibration noise is repeatable.")
        self.chunk('''
            T_cal = np.arange(0, 301, 50.0)
            mV_cal = 0.041 * T_cal + rng.normal(0, 0.15, 7)
            print(mV_cal.round(2))
        ''', notes="Seven bath temperatures and readings: the true line 0.041 mV per C plus noise. "
                   "The print is added to show the readings.")

        self.visual_slide(notes=nbn(32))
        self.squares_visual()

        self.chunk('''
            fit = stats.linregress(T_cal, mV_cal)
            print(f"slope = {fit.slope:.4f} mV/C")
            print(f"intercept = {fit.intercept:.3f} mV, r = {fit.rvalue:.4f}")
        ''', code_size=22, notes=nbn(32))

        def build():
            T, mV, fit = self.data()
            pl = Plot(0, 0, 7.6, 2.5, (-10, 310), (-1, 14), xlabel="T (C)", ylabel="mV", tick_size=14,
                      bottom=0.62, left=0.8)
            xs = np.array([0.0, 300.0])
            g = VGroup(pl.frame(), pl.line(xs, fit.slope * xs + fit.intercept, BLUE, 3.5),
                       pl.dots(T, mV, ACCENT, 0.08))
            g.pl = pl
            return g

        def reveal(g):
            pl = g.pl
            T, mV, fit = self.data()
            y = fit.slope * 180 + fit.intercept
            v = pl.dash(pl.p(180, -1), pl.p(180, y), ACCENT, 3)
            h = pl.dash(pl.p(180, y), pl.p(-10, y), ACCENT, 3)
            lab = tx(f"{y:.2f} mV", 22, ACCENT, MONO, "BOLD").next_to(pl.p(180, y), DOWN, buff=0.25).shift(RIGHT * 0.9)
            x180 = tx("180 C", 20, ACCENT, MONO, "BOLD").next_to(pl.p(180, -1), UP, buff=0.1).shift(RIGHT * 0.45)
            self.play(Create(v), FadeIn(x180), run_time=0.5)
            self.play(Create(h), FadeIn(lab), run_time=0.6)
        self.predict_visual(
            "Using the fitted slope and intercept printed above, estimate the reading at 180 C by hand, "
            "then check.", '''
            print(f"{fit.slope * 180 + fit.intercept:.2f} mV")
            ''', build, reveal, notes=nbn(32), answer_notes=nbn(35))

    def squares_visual(self):
        T, mV, fit = self.data()
        pl = Plot(-1.6, -0.2, 7.0, 5.6, (-10, 310), (-1, 14), xlabel="T (C)", ylabel="output (mV)")
        m, b = ValueTracker(0.030), ValueTracker(1.0)
        self.play(FadeIn(pl.frame()), run_time=0.5)
        pts = pl.dots(T, mV, ACCENT, 0.11)
        self.play(LaggedStart(*[FadeIn(d, scale=2) for d in pts], lag_ratio=0.12), run_time=0.9)
        c1 = tx("which line is best?", 24, INK, SANS, "SEMIBOLD").move_to([4.2, 2.6, 0])
        self.play(FadeIn(c1), run_time=0.3)
        xs = np.array([-10.0, 310.0])
        line = always_redraw(lambda: pl.line(xs, m.get_value() * xs + b.get_value(), BLUE, 4.5))

        def sq():
            g = VGroup()
            mm, bb = m.get_value(), b.get_value()
            for x, y in zip(T, mV):
                pr = mm * x + bb
                r = y - pr
                side = abs(r) * pl.sy
                if side < 0.012:
                    continue
                y0, y1 = sorted((pr, y))
                a = pl.p(x, y0)
                s = Rectangle(width=side, height=side, fill_color=RED, fill_opacity=0.28,
                              stroke_color=RED, stroke_width=1.5)
                s.move_to(a + np.array([side / 2, side / 2, 0]))
                g.add(s, Line(pl.p(x, pr), pl.p(x, y), color=RED, stroke_width=3))
            return g
        squares = always_redraw(sq)

        def ssq():
            return float(sum((y - (m.get_value() * x + b.get_value())) ** 2 for x, y in zip(T, mV)))
        ss_best = float(sum((y - (fit.slope * x + fit.intercept)) ** 2 for x, y in zip(T, mV)))
        ss_ref = ssq()
        mh = 3.0

        def meter():
            v = ssq()
            frac = min(1.0, math.sqrt(v / ss_ref) * 0.92)
            outer = Rectangle(width=0.8, height=mh, stroke_color=MUTED, stroke_width=2, fill_opacity=0)
            outer.move_to([4.0, -0.4, 0])
            h = max(0.04, frac * mh)
            inner = Rectangle(width=0.8, height=h, stroke_width=0, fill_color=RED, fill_opacity=0.8)
            inner.move_to(outer.get_bottom() + UP * h / 2)
            t = tx(f"{v:.2f}", 26, RED, MONO, "BOLD").next_to(outer, DOWN, buff=0.15)
            return VGroup(outer, inner, t)
        title = tx("sum of squares", 20, INK, SANS, "SEMIBOLD").move_to([4.0, 1.45, 0])
        mt = always_redraw(meter)
        self.play(Create(line), run_time=0.6)
        self.play(FadeIn(squares), FadeIn(mt), FadeIn(title), run_time=0.7)
        cap = self.note("each square:\n(measured - line)²", size=20, color=RED).move_to([4.0, 2.45, 0])
        c1b = tx("area of all squares = sum of squares", 20, MUTED).move_to([-1.6, -3.28, 0])
        self.play(FadeOut(c1), FadeIn(cap), FadeIn(c1b), run_time=0.4)
        self.play(m.animate.set_value(0.052), b.animate.set_value(0.3), run_time=1.6)
        self.play(m.animate.set_value(0.034), b.animate.set_value(1.5), run_time=1.6)
        self.play(m.animate.set_value(0.0456), b.animate.set_value(-0.9), run_time=1.6)
        self.play(m.animate.set_value(fit.slope), b.animate.set_value(fit.intercept), run_time=2.0)
        done = tx("least squares: the smallest total area", 22, GREEN, SANS, "SEMIBOLD").move_to([-1.6, -3.28, 0])
        done2 = tx("(bar: square-root scale)", 15, MUTED).move_to([4.0, -3.0, 0])
        self.play(FadeOut(c1b), FadeIn(done), FadeIn(done2), run_time=0.5)

    # ------------------------------------------------------------ class break
    def class_break(self):
        self.next_slide(notes="Class break. Covered so far: Matplotlib plots, several series, time series and "
                              "rolling means, linear relationships, fitting with linregress.")
        self.clear_body()
        self.drop_header()
        h = Text("Class Break", font=SANS, font_size=54, color=ACCENT, weight="SEMIBOLD")
        s = Text("Covered: Matplotlib plots, several series, time series\nand rolling means, linear "
                 "relationships, linregress", font=SANS, font_size=24, color=MUTED, line_spacing=1.2)
        VGroup(h, s).arrange(DOWN, buff=0.5)
        self.play(FadeIn(h), FadeIn(s), run_time=0.7)
        self.agenda("Agenda: Next Class", [
            "6.   Plotting the data with the fitted line",
            "7.   Predictions: interpolation and extrapolation",
            "8.   Residuals and R squared",
            "9.   Regression on material property data",
            "10. Putting it together: the same fit in scikit-learn",
        ])

    # ------------------------------------------------------------ 6
    def wiggle(self):
        T, mV, fit = self.data()
        dev = mV - 0.041 * T
        co = np.polyfit(T, dev, 6)
        xs = np.linspace(0, 300, 200)
        return xs, np.polyval(co, xs), dev

    def s6_fitted(self):
        self.section("6", "Plotting the Data with the Fitted Line")
        self.concept([
            "Show measured points as markers and the fitted line as a line,",
            "on the same axes.",
            "The eye can then judge the fit at once.",
        ], notes=nbn(41))
        self.plot_chunk('''
            fig, ax = plt.subplots(figsize=(6, 4.5))
        ''')
        self.plot_chunk('''
            ax.scatter(T_cal, mV_cal, label="calibration data")
        ''', notes="Markers for what was measured.")
        self.plot_chunk('''
            T_line = np.linspace(0, 300, 2)
            ax.plot(T_line, fit.slope * T_line + fit.intercept,
                    "r-", label="least-squares fit")
        ''', notes="A straight line only needs two points to draw, which is why T_line has just two values.")
        self.plot_chunk('''
            ax.set_xlabel("Bath temperature (C)")
            ax.set_ylabel("Thermocouple output (mV)")
            ax.legend()
        ''', last=True, notes="Always plot the data with the fit before trusting any statistic.")

        spec = self._pspec
        xs, wig, dev = self.wiggle()
        T, mV, fit = self.data()

        def build(ytop):
            c = type("V", (), {})()
            c.cv = Canvas(spec, 0, ytop - 2.6, 8.4, 5.1)
            c.mobs = c.cv.mobs()
            c.ytop = ytop
            return c

        def reveal(c):
            self.play(*[FadeOut(m) for m in c.mobs], run_time=0.5)
            y = c.ytop - 2.4
            dmin, dmax = float(dev.min()), float(dev.max())
            pad = (dmax - dmin) * 0.55
            ylim = (min(dmin, wig.min()) - 0.1 * pad, max(dmax, wig.max()) + 0.1 * pad)
            pl1 = Plot(-2.45, y, 4.8, 3.9, (-10, 310), ylim, xlabel="T (C)", ylabel="mV - 0.041 T", tick_size=13)
            pl2 = Plot(2.45, y, 4.8, 3.9, (-10, 310), ylim, xlabel="T (C)", ylabel="", tick_size=13)
            trend = fit.slope * xs + fit.intercept - 0.041 * xs
            t1 = VGroup(pl1.frame(), pl1.line(xs, trend, GREEN, 4.5), pl1.dots(T, dev, ACCENT, 0.09))
            t2 = VGroup(pl2.frame(), pl2.line(xs, wig, RED, 4), pl2.dots(T, dev, ACCENT, 0.09))
            l1 = tx("fits the trend", 26, GREEN, SANS, "SEMIBOLD").move_to([-2.45, y + 2.1, 0])
            l2 = tx("fits the noise", 26, RED, SANS, "SEMIBOLD").move_to([2.45, y + 2.1, 0])
            z = self.cap("zoomed in: the y axis is measured mV minus 0.041 T",
                         19).move_to([0, -3.2, 0])
            self.play(FadeIn(t1), FadeIn(l1), FadeIn(z), run_time=0.7)
            self.play(FadeIn(t2), FadeIn(l2), run_time=0.7)
        self.cold("The fitted line does not pass through every point. Is the fit wrong? "
                  "What is least squares actually doing?", build, reveal, notes=nbn(41), answer_notes=nbn(43))

    # ------------------------------------------------------------ 7
    def zone_plot(self, xmax, ymax, cx=0.0, cy=0.0, W=8.6, H=3.3):
        T, mV, fit = self.data()
        pl = Plot(cx, cy, W, H, (0, xmax), (0, ymax), xlabel="T (C)", ylabel="mV", tick_size=14,
                  bottom=0.66, left=0.8)
        xe = min(300.0, xmax)
        gz = Rectangle(width=pl.p(300, 0)[0] - pl.x0, height=pl.h, fill_color=GREEN, fill_opacity=0.18,
                       stroke_width=0).move_to([(pl.x0 + pl.p(300, 0)[0]) / 2, pl.y0 + pl.h / 2, 0])
        rz = Rectangle(width=pl.x0 + pl.w - pl.p(300, 0)[0], height=pl.h, fill_color=RED, fill_opacity=0.15,
                       stroke_width=0).move_to([(pl.x0 + pl.w + pl.p(300, 0)[0]) / 2, pl.y0 + pl.h / 2, 0])
        xs = np.array([0.0, xmax])
        g = VGroup(pl.frame(), gz, rz, pl.line(xs, fit.slope * xs + fit.intercept, BLUE, 3.5),
                   pl.dots(T, mV, ACCENT, 0.07))
        g.pl = pl
        return g

    def s7_extrap(self):
        self.section("7", "Predictions: Interpolation and Extrapolation")
        self.concept([
            "Predicting inside the range of the data is <b>interpolation</b> and is usually safe.",
            "Predicting outside it is <b>extrapolation</b>: the line keeps going,",
            "but the physics may not.",
        ], notes=nbn(47))
        self.chunk('''
            def mV_to_C(mV):
                """Invert the calibration."""
                return (mV - fit.intercept) / fit.slope
        ''', notes="Inverting the fitted line turns a calibration into a measurement: read the voltage, "
                   "compute the temperature.")

        def build():
            g = self.zone_plot(400, 14)
            pl = g.pl
            g.add(tx("interpolation", 20, GREEN, SANS, "SEMIBOLD").move_to(pl.p(150, 12.3)),
                  tx("extrapolation", 20, RED, SANS, "SEMIBOLD").move_to(pl.p(352, 12.3)).scale(0.75),
                  tx("data: 0 to 300 C", 16, MUTED).move_to(pl.p(150, 10.6)))
            return g

        def after(g):
            pl = g.pl
            T, mV, fit = self.data()
            x = (6.0 - fit.intercept) / fit.slope
            h = pl.dash(pl.p(0, 6), pl.p(x, 6), ACCENT, 3)
            v = pl.dash(pl.p(x, 6), pl.p(x, 0), ACCENT, 3)
            l1 = tx("6 mV", 18, ACCENT, MONO, "BOLD").next_to(pl.p(0, 6), RIGHT, buff=0.12).shift(UP * 0.18)
            l2 = tx(f"{x:.0f} C", 20, ACCENT, MONO, "BOLD").next_to(pl.p(x, 0), UP, buff=0.12).shift(RIGHT * 0.4)
            self.play(Create(h), FadeIn(l1), run_time=0.6)
            self.play(Create(v), FadeIn(l2), run_time=0.6)
            return []
        self.chunk('''
            print(f"{mV_to_C(6.0):.0f} C")      # interpolation
        ''', visual=build, after=after, notes="6 mV is inside the calibrated range, so the answer rests on "
                                               "data on both sides: interpolation.")

        def build2():
            g = self.zone_plot(400, 14)
            pl = g.pl
            g.add(tx("inside the data", 20, GREEN, SANS, "SEMIBOLD").move_to(pl.p(150, 12.3)))
            return g

        def after2(g):
            T, mV, fit = self.data()
            xe = (45.0 - fit.intercept) / fit.slope
            lab_hold = VGroup()

            cx0, cy0 = g.pl.cx, g.pl.cy

            def frame_at(a):
                xmax = 400 + (1250 - 400) * a
                ymax = 14 + (50 - 14) * a
                return self.zone_plot(xmax, ymax, cx0, cy0)

            def upd(m, a):
                m.become(frame_at(a))
            self.play(UpdateFromAlphaFunc(g, upd), run_time=2.5, rate_func=smooth)
            pl = frame_at(1).pl
            h = pl.dash(pl.p(0, 45), pl.p(xe, 45), ACCENT, 3)
            v = pl.dash(pl.p(xe, 45), pl.p(xe, 0), ACCENT, 3)
            l1 = tx("45 mV", 18, ACCENT, MONO, "BOLD").next_to(pl.p(0, 45), RIGHT, buff=0.12).shift(UP * 0.18)
            l2 = tx(f"{xe:.0f} C", 20, ACCENT, MONO, "BOLD").next_to(pl.p(xe, 0), UP, buff=0.12).shift(LEFT * 0.5)
            nd = tx("no data here", 24, RED, SANS, "SEMIBOLD").move_to(pl.p(850, 14))
            dd = tx("data: 0 to 300 C", 16, MUTED).move_to(pl.p(150, 22))
            self.play(Create(h), FadeIn(l1), run_time=0.6)
            self.play(Create(v), FadeIn(l2), FadeIn(nd), FadeIn(dd), run_time=0.7)
            return []
        self.chunk('''
            print(f"{mV_to_C(45.0):.0f} C")     # extrapolation
        ''', visual=build2, after=after2, notes=nbn(47))

        def build_c(ytop):
            c = type("V", (), {})()
            items = [("Check the range", "45 mV is far beyond the 0 to 300 C calibration", RED),
                     ("Calibrate higher", "extend the calibration to cover the temperatures you report", GREEN),
                     ("or use a reference table", "the standard table for the thermocouple type", BLUE)]
            c.items = []
            c.mobs = []
            for i, (h, d, col) in enumerate(items):
                head = tx(h, 26, col, SANS, "SEMIBOLD")
                det = tx(d, 21, MUTED)
                card = VGroup(head, det).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
                box = RoundedRectangle(corner_radius=0.12, width=BODY_W, height=card.height + 0.4,
                                       fill_color=PANEL, fill_opacity=1, stroke_color=col, stroke_width=2.5)
                card.move_to(box.get_left() + RIGHT * 0.4, aligned_edge=LEFT)
                c.items.append(VGroup(box, card))
            VGroup(*c.items).arrange(DOWN, buff=0.3).move_to([0, ytop - 3.1, 0])
            nd = tx("1100 C?", 52, RED, MONO, "BOLD").move_to([0, ytop - 0.6, 0])
            c.nd = nd
            c.mobs = [nd]
            return c

        def reveal_c(c):
            self.play(LaggedStart(*[FadeIn(i, shift=UP * 0.2) for i in c.items], lag_ratio=0.4), run_time=1.6)
        self.cold("The function returned about 1100 C for 45 mV. Would you put that number in a report? "
                  "What would you do first?", build_c, reveal_c, notes=nbn(47), answer_notes=nbn(49))

    # ------------------------------------------------------------ 8
    def stick_plot(self, cx, cy, W, H, mag=10.0, show_sticks=True, **kw):
        T, mV, fit = self.data()
        pred = fit.slope * T + fit.intercept
        res = mV - pred
        pl = self.cal_plot(cx, cy, W, H, **kw)
        xs = np.array([0.0, 300.0])
        g = VGroup(pl.frame(), pl.line(xs, fit.slope * xs + fit.intercept, BLUE, 3.5))
        sticks = VGroup()
        for x, p, r in zip(T, pred, res):
            col = GREEN if r > 0 else RED
            sticks.add(Line(pl.p(x, p), pl.p(x, p + r * mag), color=col, stroke_width=6))
        dots = pl.dots(T, pred + res * mag, ACCENT, 0.08)
        return pl, g, sticks, dots, res

    def s8_resid(self):
        self.section("8", "Residuals and R Squared")
        self.concept([
            "A residual is <b>measured minus predicted</b>.",
            f"R squared, {mono('r**2')}, is the fraction of the variation in y that the line explains:",
            "1 is a perfect fit, 0 explains nothing.",
        ], notes=nbn(53))

        self.visual_slide(notes="A residual is the vertical gap between a point and the line. Green: the "
                                "point is above the line. Red: below.")
        pl, g, sticks, dots, res = self.stick_plot(0, -0.2, 9.2, 5.2)
        self.play(FadeIn(g), run_time=0.6)
        self.play(FadeIn(dots), run_time=0.4)
        self.play(LaggedStart(*[Create(s) for s in sticks], lag_ratio=0.2), run_time=1.4)
        c = self.cap("sticks drawn 10 times too long so you can see them", 20).move_to([0, -3.1, 0])
        l1 = tx("above the line: residual > 0", 22, GREEN, SANS, "SEMIBOLD").move_to([-2.4, 2.72, 0])
        l2 = tx("below the line: residual < 0", 22, RED, SANS, "SEMIBOLD").move_to([2.4, 2.72, 0])
        self.play(FadeIn(c), FadeIn(l1), FadeIn(l2), run_time=0.6)

        self.chunk('''
            pred = fit.slope * T_cal + fit.intercept
            print(pred.round(2))
        ''', notes="Predicted readings: the line evaluated at each calibration temperature.")
        self.chunk('''
            resid = mV_cal - pred
            print(resid.round(3))
        ''', notes="Measured minus predicted: seven residuals, a few hundredths to a fifth of a mV.")

        self.visual_slide(notes="Plotting the residuals against x: a good linear model leaves random noise "
                                "around zero, with no trend, curve or funnel shape.")
        T = self.ns["T_cal"]
        res = self.ns["resid"]
        top = Plot(-0.2, 1.55, 9.4, 2.9, (-10, 310), (-1, 14), xlabel="", ylabel="mV", tick_size=13,
                   bottom=0.35, left=0.8)
        pred = self.ns["pred"]
        pl2 = Plot(-0.2, -1.5, 9.4, 3.0, (-10, 310), (-0.3, 0.3), xlabel="T (C)", ylabel="residual (mV)",
                   tick_size=13, bottom=0.62, left=0.95, yticks=[-0.2, 0, 0.2], ytl=["-0.2", "0", "0.2"])
        mag = 10.0
        gtop = VGroup(top.frame(), top.line([0, 300], [self.ns["fit"].intercept,
                                                       self.ns["fit"].slope * 300 + self.ns["fit"].intercept],
                                            BLUE, 3.5))
        sticks = VGroup(*[Line(top.p(x, p), top.p(x, p + r * mag), color=GREEN if r > 0 else RED, stroke_width=6)
                          for x, p, r in zip(T, pred, res)])
        self.play(FadeIn(gtop), FadeIn(sticks), FadeIn(pl2.frame()), run_time=0.7)
        zero = pl2.line([-10, 310], [0, 0], MUTED, 2.5)
        zl = tx("0", 14, MUTED, MONO)
        self.play(Create(zero), run_time=0.3)
        new = VGroup(*[Line(pl2.p(x, 0), pl2.p(x, r), color=GREEN if r > 0 else RED, stroke_width=6)
                       for x, r in zip(T, res)])
        self.play(*[ReplacementTransform(s.copy(), n) for s, n in zip(sticks, new)], run_time=1.4)
        pts = pl2.dots(T, res, ACCENT, 0.09)
        self.play(FadeIn(pts), run_time=0.4)
        ok = tx("random scatter around 0: a straight line is a fair model", 21, GREEN, SANS, "SEMIBOLD").move_to([0, -3.35, 0])
        self.play(FadeIn(ok), run_time=0.4)

        self.visual_slide(notes=nbn(53))
        self.r2_visual()
        self.chunk('''
            print(f"R^2 = {fit.rvalue**2:.4f}")
        ''', notes=nbn(53))

        self.visual_slide(notes="For a least-squares fit with an intercept, the residuals always sum to "
                                "(numerically) zero: the line balances the points above against those below.")
        self.balance_visual()
        self.chunk('''
            print(f"sum of residuals = {resid.sum():.1e}")
        ''', notes="Zero up to rounding error in the sixteenth digit.")

        def build():
            pl = Plot(0, 0, 7.6, 2.3, (-0.5, 3.5), (0, 8), xlabel="x", ylabel="y", tick_size=14,
                      bottom=0.62, left=0.8, xticks=[0, 1, 2, 3], yticks=[0, 2, 4, 6, 8])
            x = np.array([0.0, 1.0, 2.0, 3.0])
            c = VGroup(pl.frame(), pl.dots(x, 2 * x + 1, ACCENT, 0.1))
            c.pl, c.x = pl, x
            return c

        def reveal(c):
            pl, x = c.pl, c.x
            line = pl.line([-0.5, 3.5], [0, 8], BLUE, 4)
            zs = VGroup(*[Line(pl.p(xx, 2 * xx + 1) + LEFT * 0.12, pl.p(xx, 2 * xx + 1) + RIGHT * 0.12,
                               color=GREEN, stroke_width=5) for xx in x])
            t = tx("every residual = 0", 22, GREEN, SANS, "SEMIBOLD").move_to(pl.p(2.6, 1.2))
            r2 = tx("R² = 1", 34, GREEN, MONO, "BOLD").move_to(pl.p(0.5, 6.7))
            self.play(Create(line), run_time=0.6)
            self.play(FadeIn(zs), FadeIn(t), FadeIn(r2), run_time=0.6)
        self.predict_visual(
            "These points lie exactly on y = 2x + 1. What slope, intercept, and R squared will linregress report?",
            '''
            x = np.array([0.0, 1.0, 2.0, 3.0])
            f = stats.linregress(x, 2 * x + 1)
            print(f.slope, f.intercept, f.rvalue ** 2)
            ''', build, reveal, notes=nbn(53), answer_notes=nbn(56), code_size=20)

    def r2_visual(self):
        T, mV, fit = self.data()
        pred = fit.slope * T + fit.intercept
        res = mV - pred
        mean = float(mV.mean())
        sst, ssr = float(((mV - mean) ** 2).sum()), float((res ** 2).sum())
        pl = Plot(0, 1.2, 9.4, 3.6, (-10, 310), (-1, 14), xlabel="T (C)", ylabel="mV", tick_size=13,
                  bottom=0.62, left=0.8)
        self.play(FadeIn(pl.frame()), FadeIn(pl.dots(T, mV, ACCENT, 0.09)), run_time=0.6)
        ml = pl.line([-10, 310], [mean, mean], PURPLE, 3.5, dashed=True)
        mlab = tx(f"mean = {mean:.1f} mV", 18, PURPLE, MONO, "BOLD").move_to(pl.p(60, mean + 1.0))
        sticks1 = VGroup(*[Line(pl.p(x, mean), pl.p(x, y), color=ACCENT, stroke_width=5) for x, y in zip(T, mV)])
        self.play(Create(ml), FadeIn(mlab), run_time=0.5)
        self.play(LaggedStart(*[Create(s) for s in sticks1], lag_ratio=0.1), run_time=0.9)
        bw = 9.0
        x0 = -bw / 2
        bar1 = Rectangle(width=bw, height=0.45, fill_color=ACCENT, fill_opacity=0.75, stroke_width=0)
        bar1.move_to([0, -1.55, 0])
        t1 = tx(f"total variation: sum of (y - mean)² = {sst:.1f}", 20, INK).next_to(bar1, UP, buff=0.1)
        self.play(FadeIn(bar1), FadeIn(t1), run_time=0.6)
        lineg = pl.line([0, 300], [fit.intercept, fit.slope * 300 + fit.intercept], BLUE, 3.5)
        self.play(FadeOut(sticks1), FadeOut(ml), FadeOut(mlab), Create(lineg), run_time=0.7)
        sticks2 = VGroup(*[Line(pl.p(x, p), pl.p(x, y), color=RED, stroke_width=5) for x, p, y in zip(T, pred, mV)])
        self.play(FadeIn(sticks2), run_time=0.4)
        sw = max(0.05, bw * ssr / sst)
        bar2 = Rectangle(width=sw, height=0.45, fill_color=RED, fill_opacity=0.9, stroke_width=0)
        bar2.move_to([x0 + sw / 2, -2.45, 0])
        outline = Rectangle(width=bw, height=0.45, stroke_color=BORDER, stroke_width=1.5, fill_opacity=0).move_to([0, -2.45, 0])
        t2 = tx(f"unexplained: sum of residual² = {ssr:.3f}", 20, RED).next_to(outline, UP, buff=0.1)
        self.play(FadeIn(outline), FadeIn(bar2), FadeIn(t2), run_time=0.7)
        r2 = tx(f"R² = 1 - {ssr:.3f} / {sst:.1f} = {1 - ssr / sst:.4f}", 30, GREEN, MONO, "BOLD").move_to([0, -3.2, 0])
        self.play(FadeIn(r2, shift=UP * 0.2), run_time=0.6)

    def balance_visual(self):
        res = self.ns["resid"]
        scale = 6.0
        pos = [r for r in res if r > 0]
        neg = [-r for r in res if r < 0]
        beam = Line([-4.6, -1.5, 0], [4.6, -1.5, 0], color=INK, stroke_width=6)
        ful = Polygon([-0.35, -2.2, 0], [0.35, -2.2, 0], [0, -1.5, 0], fill_color=MUTED, fill_opacity=1, stroke_width=0)
        self.play(FadeIn(beam), FadeIn(ful), run_time=0.5)

        def stack(vals, color, xc):
            g = VGroup()
            y = -1.5
            for v in vals:
                h = v * scale
                r = Rectangle(width=1.5, height=h, fill_color=color, fill_opacity=0.55, stroke_color=color,
                              stroke_width=2).move_to([xc, y + h / 2, 0])
                lab = tx(f"{v:.3f}", 16, INK, MONO)
                lab.move_to(r) if h > 0.2 else lab.move_to(r.get_right() + RIGHT * 0.5 + UP * 0.18)
                g.add(VGroup(r, lab))
                y += h
            return g
        sp, sn = stack(pos, GREEN, -2.3), stack(neg, RED, 2.3)
        self.play(LaggedStart(*[FadeIn(b, shift=DOWN * 0.3) for b in sp], lag_ratio=0.25), run_time=1.0)
        self.play(LaggedStart(*[FadeIn(b, shift=DOWN * 0.3) for b in sn], lag_ratio=0.25), run_time=1.0)
        tp, tn = sum(pos), sum(neg)
        l1 = tx(f"above the line: +{tp:.3f}", 22, GREEN, SANS, "SEMIBOLD").move_to([-2.3, 0.9, 0])
        l2 = tx(f"below the line: -{tn:.3f}", 22, RED, SANS, "SEMIBOLD").move_to([2.3, 0.9, 0])
        l3 = tx("equal: the sum of residuals is about 0", 24, INK, SANS, "SEMIBOLD").move_to([0, -2.85, 0])
        self.fit_check(l3, "balance")
        self.play(FadeIn(l1), FadeIn(l2), run_time=0.5)
        self.play(FadeIn(l3), run_time=0.5)

    # ------------------------------------------------------------ 9
    def s9_material(self):
        self.section("9", "Regression on Material Property Data")
        self.concept([
            "The same fit works on any pair of measured quantities.",
            "Here: how the tensile strength of plain carbon steel changes with its carbon content.",
        ], notes=nbn(60))
        self.chunk('''
            rng = np.random.default_rng(7)
            C_pct = np.array([0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80])
        ''', notes="Seven steels from 0.1 to 0.8 wt% carbon, and a fresh seeded generator.")
        self.chunk('''
            UTS = 300 + 700 * C_pct + rng.normal(0, 25, 7)
            print(UTS.round(0))
        ''', notes="Synthetic ultimate tensile strength in MPa: a straight line plus noise. "
                   "The print is added to show the values.")
        rc = {"#1f77b4": PURPLE}
        self.plot_chunk('''
            fit_s = stats.linregress(C_pct, UTS)
            fig, ax = plt.subplots(figsize=(6, 4.5))
        ''', recolor=rc, notes="The same linregress call, on different data, then a fresh figure.")
        self.plot_chunk('''
            ax.scatter(C_pct, UTS)
        ''', recolor=rc, notes="Nothing in the code is specific to thermocouples.")
        self.plot_chunk('''
            ax.plot(C_pct, fit_s.slope * C_pct + fit_s.intercept, "r-")
        ''', recolor=rc)
        self.plot_chunk('''
            ax.set_xlabel("Carbon content (wt %)"); ax.set_ylabel("UTS (MPa)")
        ''', recolor=rc, notes=nbn(60), last=True)

        self.sneak("T-12.01.02 Mechanical Properties (KA-12)", [
            "Strength, hardness, and ductility depend on composition and processing.",
            "A regression line gives a first estimate from data.",
            "You will study material properties and selection fully in materials engineering.",
        ], notes="Preview of materials engineering: strength versus carbon content is the classic example.")

        spec = self._pspec

        def build():
            C, U = self.ns["C_pct"], self.ns["UTS"]
            fs = self.ns["fit_s"]
            pl = Plot(0, 0, 7.8, 2.45, (0, 0.9), (300, 900), xlabel="Carbon (wt %)", ylabel="UTS (MPa)",
                      tick_size=14, bottom=0.62, left=0.95)
            g = VGroup(pl.frame(), pl.line([0, 0.9], [fs.intercept, fs.slope * 0.9 + fs.intercept], RED, 3.5),
                       pl.dots(C, U, PURPLE, 0.09))
            g.pl = pl
            return g

        def reveal(g):
            pl = g.pl
            fs = self.ns["fit_s"]
            y = fs.slope * 0.45 + fs.intercept
            v = pl.dash(pl.p(0.45, 300), pl.p(0.45, y), ACCENT, 3)
            h = pl.dash(pl.p(0.45, y), pl.p(0, y), ACCENT, 3)
            lab = tx(f"{y:.0f} MPa", 22, ACCENT, MONO, "BOLD").next_to(pl.p(0.45, y), DOWN, buff=0.2).shift(RIGHT * 0.9)
            ip = tx("inside the data: interpolation", 20, GREEN, SANS, "SEMIBOLD").move_to(pl.p(0.58, 340))
            self.play(Create(v), run_time=0.5)
            self.play(Create(h), FadeIn(lab), FadeIn(ip), run_time=0.7)
        self.predict_visual(
            "Read the slope from the plot. Roughly what strength does the model predict for 0.45 wt% carbon?",
            '''
            print(f"slope {fit_s.slope:.0f} MPa per wt%, R^2 {fit_s.rvalue**2:.3f}")
            print(f"UTS(0.45%) = {fit_s.slope * 0.45 + fit_s.intercept:.0f} MPa")
            ''', build, reveal, notes=nbn(60), answer_notes=nbn(64), code_size=20)

    # ------------------------------------------------------------ 10
    def s10_sklearn(self):
        self.section("10", "Putting It Together: The Same Fit in scikit-learn")
        self.concept([
            f"scikit-learn's {mono('LinearRegression')} does the same least-squares fit with the",
            f"{mono('fit')} / {mono('predict')} / {mono('score')} pattern used by every model in T15.",
            "Its X must be 2D: rows are samples, columns are features.",
        ], notes=nbn(68))

        self.visual_slide(notes=nbn(68))
        self.reshape_visual()
        self.chunk('''
            from sklearn.linear_model import LinearRegression
            X = T_cal.reshape(-1, 1)
            print(X.shape)
        ''', notes="reshape(-1, 1): as many rows as needed, one column. Shape (7, 1): 7 samples, 1 feature.")

        def build():
            return self.pipeline_visual()

        def after(g):
            m = self.ns["model"]
            fill = tx(f"coef_ = {m.coef_[0]:.4f}", 20, GREEN, MONO, "BOLD")
            fill2 = tx(f"intercept_ = {m.intercept_:.4f}", 20, GREEN, MONO, "BOLD")
            col = VGroup(fill, fill2).arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to(g.model_box)
            self.play(FadeOut(g.empty), FadeIn(col, shift=UP * 0.1),
                      g.model_box[0].animate.set_stroke(GREEN, 4), run_time=0.8)
            return []
        self.chunk('''
            model = LinearRegression()
            model.fit(X, mV_cal)
        ''', visual=build, after=after, notes="Create the model, then fit it: the learned slope and intercept "
                                              "are stored inside the model.")
        self.chunk('''
            print(model.coef_, model.intercept_)
        ''', notes="The numbers match linregress exactly: both solve the same least-squares problem. "
                   "coef_ holds one slope per feature.")
        self.chunk('''
            print(model.predict([[180.0]]))
        ''', notes="Same prediction as before, 7.39 mV. predict also wants 2D input: one sample, one feature.")
        self.chunk('''
            print(f"R^2 = {model.score(X, mV_cal):.4f}")
        ''', notes="score reports R squared for regressors.")

        def build_c():
            return self.shape_question()

        def trim(lines):
            first = lines[0].rstrip(":")
            return [first + " ..."]

        def after_c(g):
            ok = self.note("← reshape(-1, 1)\nsays this one", size=18, color=GREEN).move_to(g.q)
            self.play(Indicate(g.left, color=GREEN, scale_factor=1.05), FadeOut(g.q), FadeIn(ok), run_time=0.8)
            return []
        self.chunk('''
            LinearRegression().fit(T_cal, mV_cal)
        ''', kind="cold", prompt="What would go wrong with model.fit(T_cal, mV_cal), and why does "
                                  "scikit-learn insist on a 2D X?",
                   visual=build_c, after=after_c, trim=trim, notes=nbn(68), answer_notes=nbn(71))

    def reshape_visual(self):
        T = self.ns["T_cal"]
        row = VGroup(*[self.cell(f"{v:.0f}", INK, 0.7, 20) for v in T]).arrange(RIGHT, buff=0.08).move_to(UP * 2.05)
        l1 = tx("T_cal: one row of 7 numbers, shape (7,)", 24, INK, SANS, "SEMIBOLD").next_to(row, UP, buff=0.2)
        self.play(FadeIn(row), FadeIn(l1), run_time=0.7)
        col = VGroup(*[self.cell(f"{v:.0f}", ACCENT, 0.46, 15, stroke=ACCENT) for v in T]).arrange(DOWN, buff=0.04)
        col.move_to([-0.6, -1.15, 0])
        l2 = tx(".reshape(-1, 1)", 28, ACCENT, MONO, "BOLD").move_to([-2.9, 0.55, 0])
        self.play(FadeIn(l2), run_time=0.3)
        self.play(*[ReplacementTransform(a.copy(), b) for a, b in zip(row, col)], run_time=1.5)
        br_l = Line(col.get_corner(UP + LEFT) + LEFT * 0.2, col.get_corner(DOWN + LEFT) + LEFT * 0.2, color=GREEN,
                    stroke_width=5)
        s1 = tx("7 samples (rows)", 24, GREEN, SANS, "SEMIBOLD").next_to(br_l, LEFT, buff=0.2)
        br_t = Line(col.get_corner(UP + LEFT) + UP * 0.14, col.get_corner(UP + RIGHT) + UP * 0.14, color=BLUE,
                    stroke_width=5)
        s2 = tx("1 feature (column)", 24, BLUE, SANS, "SEMIBOLD").next_to(br_t, RIGHT, buff=0.2)
        sh = tx("shape (7, 1)", 28, INK, MONO, "BOLD").move_to([2.9, -1.15, 0])
        self.fit_check(VGroup(col, s1), "reshape")
        self.play(Create(br_l), FadeIn(s1), Create(br_t), FadeIn(s2), FadeIn(sh), run_time=0.8)

    def pipeline_visual(self):
        st = []
        for name, col, sub in (("fit", BLUE, "learn slope and intercept"), ("predict", ACCENT, "evaluate at new x"),
                               ("score", PURPLE, "R² on the data")):
            t = tx(name, 22, col, MONO, "BOLD")
            box = RoundedRectangle(corner_radius=0.12, width=2.0, height=0.55, fill_color=col, fill_opacity=0.15,
                                   stroke_color=col, stroke_width=2.5)
            s = tx(sub, 15, MUTED)
            st.append(VGroup(VGroup(box, t.move_to(box)), s.next_to(box, DOWN, buff=0.08)))
        data = VGroup(tx("X, mV_cal", 18, INK, MONO, "BOLD")).move_to(ORIGIN)
        db = RoundedRectangle(corner_radius=0.1, width=2.0, height=0.7, fill_color=PANEL, fill_opacity=1,
                              stroke_color=BORDER, stroke_width=2)
        data = VGroup(db, data[0].move_to(db))
        mbox = RoundedRectangle(corner_radius=0.15, width=3.6, height=1.15, fill_color=OUT_BG, fill_opacity=1,
                                stroke_color=MUTED, stroke_width=3)
        mt = tx("model", 18, MUTED, MONO, "BOLD").next_to(mbox, UP, buff=-0.0).shift(UP * 0.18)
        empty = tx("coef_, intercept_ not set yet", 17, MUTED, SANS, slant="ITALIC").move_to(mbox)
        mb = VGroup(mbox, mt)
        stage = VGroup(data, st[0][0], mb).arrange(RIGHT, buff=0.75)
        arrs = VGroup(Arrow(data.get_right(), st[0][0].get_left(), buff=0.08, color=MUTED, stroke_width=3,
                            max_tip_length_to_length_ratio=0.3),
                      Arrow(st[0][0].get_right(), mb.get_left() + LEFT * 0.0, buff=0.08, color=MUTED, stroke_width=3,
                            max_tip_length_to_length_ratio=0.3))
        st[0][1].next_to(st[0][0], DOWN, buff=0.08)
        row2 = VGroup(st[1][0], st[2][0]).arrange(RIGHT, buff=1.2).move_to([0, stage.get_y() - 1.15, 0]).align_to(mb, RIGHT)
        for i in (1, 2):
            st[i][1].next_to(st[i][0], DOWN, buff=0.08)
        a2 = Arrow(mb.get_bottom(), st[1][0].get_top(), buff=0.06, color=MUTED, stroke_width=3,
                   max_tip_length_to_length_ratio=0.3)
        a3 = Arrow(st[1][0].get_right(), st[2][0].get_left(), buff=0.06, color=MUTED, stroke_width=3,
                   max_tip_length_to_length_ratio=0.3)
        empty.move_to(mbox)
        g = VGroup(stage, arrs, st[0][1], row2, st[1][1], st[2][1], a2, a3, empty)
        g.model_box = mbox
        g.empty = empty
        return g

    def shape_question(self):
        T = self.ns["T_cal"]
        arr = VGroup(*[self.cell(f"{v:.0f}", INK, 0.5, 14) for v in T]).arrange(RIGHT, buff=0.06)
        lab = tx("T_cal, shape (7,)", 20, INK, MONO, "BOLD").next_to(arr, LEFT, buff=0.3)
        top = VGroup(lab, arr).move_to([0, 0.9, 0])
        colv = VGroup(*[Square(0.2, stroke_color=GREEN, stroke_width=2, fill_color=GREEN, fill_opacity=0.25)
                        for _ in T]).arrange(DOWN, buff=0.02)
        t_l = tx("7 samples x 1 feature?", 20, GREEN, SANS, "SEMIBOLD")
        left = VGroup(colv, t_l).arrange(DOWN, buff=0.1)
        rowv = VGroup(*[Square(0.2, stroke_color=BLUE, stroke_width=2, fill_color=BLUE, fill_opacity=0.25)
                        for _ in T]).arrange(RIGHT, buff=0.02)
        t_r = tx("1 sample x 7 features?", 20, BLUE, SANS, "SEMIBOLD")
        right = VGroup(rowv, t_r).arrange(DOWN, buff=0.1)
        bottom = VGroup(left, right).arrange(RIGHT, buff=2.6, aligned_edge=UP).move_to([0, -0.55, 0])
        q = tx("?", 60, ACCENT, MONO, "BOLD").move_to([0, -0.55, 0])
        a1 = Arrow(arr.get_bottom() + LEFT * 0.8, left.get_top() + UP * 0.05, buff=0.08, color=GREEN, stroke_width=3)
        a2 = Arrow(arr.get_bottom() + RIGHT * 0.8, right.get_top() + UP * 0.05, buff=0.08, color=BLUE, stroke_width=3)
        g = VGroup(top, bottom, q, a1, a2)
        g.left, g.q = left, q
        return g

    # ------------------------------------------------------------ recap
    def recap(self):
        self.next_slide(notes="Lab practice: calibrate a sensor from noisy data, plot data plus fit plus "
                              "residuals, and compare ideal and van der Waals curves for another gas. "
                              "Next lecture: T15, machine learning.")
        self.clear_body()
        self.drop_header()
        h = Text("Recap", font=SANS, font_size=44, color=ACCENT, weight="SEMIBOLD")
        pts = VGroup(*[self.note(s, size=24) for s in [
            "Label every axis with units; one axes can hold several series with",
            "a legend; pandas plots and rolling means make time series quick.",
            "Least squares fits y = m x + b; slope and intercept have units and meaning.",
            f"{mono('linregress')} and scikit-learn give the same line.",
            "Check residuals and R squared, and be wary of extrapolation",
            "outside the data.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        if pts.width > BODY_W:
            pts.scale_to_fit_width(BODY_W)
        nxt = Text("Next: T15, machine learning", font=MONO, font_size=22, color=GREEN)
        VGroup(h, pts, nxt).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(ORIGIN)
        self.play(FadeIn(h), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in pts], lag_ratio=0.2),
                  run_time=1.3)
        self.play(FadeIn(nxt), run_time=0.3)
