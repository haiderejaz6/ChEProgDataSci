"""Shared plumbing for the CHE-226 concept explainers (Manim + manim-slides).

Each lecture's explainer subclasses ExplainerBase. This module sets the 4:3
frame, the light/dark palette (EXPLAINER_THEME=dark|light), and provides the
building blocks: character boxes, code chunks that run for real and show their
output on the next click, section, concept and agenda slides.
"""

from __future__ import annotations

import contextlib
import io
import os
import re
import textwrap
import tokenize
import traceback

from manim import (
    DOWN, LEFT, ORIGIN, RIGHT, UP, UL,
    AnimationGroup, Arrow, Code, Create, FadeIn, FadeOut, Indicate, LaggedStart, Line,
    MarkupText, RoundedRectangle, Square, SurroundingRectangle, Text, TransformFromCopy,
    VGroup, config,
)
from manim_slides import Slide

# ---------------------------------------------------------------- frame: 4:3
config.pixel_width = 1280
config.pixel_height = 960
config.frame_rate = 30
config.frame_height = 8.0
config.frame_width = 8.0 * 4 / 3

# ---------------------------------------------------------------- themes
THEME = os.environ.get("EXPLAINER_THEME", "dark").lower()
PALETTES = {
    "dark": dict(bg="#14171f", panel="#1d2230", out="#0b0e14", border="#323a4d", ink="#e8eaf0",
                 muted="#8b93a7", accent="#f5a524", blue="#5ab0ff", green="#7ee787",
                 red="#ff7b72", purple="#d2a8ff", ws="#5d6680", code_style="monokai",
                 on_green="#14171f"),
    "light": dict(bg="#fbfaf7", panel="#f0f2f6", out="#ffffff", border="#c9d0db", ink="#1f2328",
                  muted="#5f6b7d", accent="#b45f00", blue="#0a5bc4", green="#1a7f37",
                  red="#cf222e", purple="#7c3aed", ws="#a3acba", code_style="default",
                  on_green="#ffffff"),
}
P = PALETTES[THEME]
BG, PANEL, OUT_BG, BORDER = P["bg"], P["panel"], P["out"], P["border"]
INK, MUTED, ACCENT, BLUE = P["ink"], P["muted"], P["accent"], P["blue"]
GREEN, RED, PURPLE, WS = P["green"], P["red"], P["purple"], P["ws"]

SANS = "Inter"
MONO = "DejaVu Sans Mono"  # no programming ligatures, so glyphs map 1:1 to characters

config.background_color = BG

FW, FH = config.frame_width, config.frame_height
LEFT_X = -FW / 2 + 0.45
BODY_W = FW - 0.9
BOTTOM = -FH / 2 + 0.55  # keep clear of the footer


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def mono(s: str, color: str | None = None) -> str:
    """Pango markup for an inline code span."""
    return f'<span font_family="{MONO}" foreground="{color or BLUE}">{esc(s)}</span>'


def compact_comments(src: str, gap: int = 3) -> str:
    """Pull trailing comments in to one column just past the longest code line."""
    comments = {}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            comments[tok.start[0]] = tok.start[1]
    lines = src.split("\n")
    ends = {}
    for ln, col in comments.items():
        code = lines[ln - 1][:col].rstrip()
        if code:
            ends[ln] = len(code)
    if not ends:
        return src
    width = max(ends.values()) + gap
    for ln, end in ends.items():
        lines[ln - 1] = lines[ln - 1][:end].ljust(width) + lines[ln - 1][comments[ln]:]
    return "\n".join(lines)


def run_cell(src: str, ns: dict) -> tuple[list[str], bool]:
    """Execute a chunk in the shared namespace, like a notebook kernel."""
    buf = io.StringIO()
    err = False
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(src, "<cell>", "exec"), ns)
        except Exception as exc:  # noqa: BLE001 - shown on screen on purpose
            err = True
            print(traceback.format_exception_only(type(exc), exc)[-1].rstrip())
    return buf.getvalue().rstrip("\n").split("\n"), err


class ExplainerBase(Slide):
    """Plumbing and building blocks shared by every concept explainer.

    Subclasses set FOOTER and write construct().
    """

    FOOTER = "CHE-226  ·  Concept explainer"

    skip_reversing = True

    # ============================================================ plumbing
    def setup(self):
        super().setup()
        self.ns: dict = {}
        self.header = VGroup()
        self._section = ("", "")
        self.footer = Text(self.FOOTER, font=SANS,
                           font_size=14, color=MUTED).to_corner(DOWN + LEFT, buff=0.25)
        self.add(self.footer)

    def body(self):
        keep = {id(self.header), id(self.footer)}
        return [m for m in self.mobjects if id(m) not in keep]

    def clear_body(self, run_time=0.35):
        items = self.body()
        if items:
            self.play(*[FadeOut(m) for m in items], run_time=run_time)

    def drop_header(self):
        if len(self.header):
            self.play(FadeOut(self.header), run_time=0.25)
            self.header = VGroup()

    def set_header(self):
        number, title = self._section
        if len(self.header) and self.header.key == self._section:
            return
        num = Text(number, font=MONO, font_size=20, color=ACCENT, weight="BOLD")
        ttl = Text(title, font=SANS, font_size=22, color=INK, weight="MEDIUM").next_to(num, RIGHT, buff=0.2)
        row = VGroup(num, ttl).move_to([LEFT_X, FH / 2 - 0.4, 0], aligned_edge=LEFT)
        rule = Line([-FW / 2 + 0.45, 0, 0], [FW / 2 - 0.45, 0, 0], stroke_width=1.5, color=BORDER)
        rule.next_to(row, DOWN, buff=0.15).set_x(0)
        new = VGroup(row, rule)
        new.key = self._section
        if len(self.header):
            self.play(FadeOut(self.header), FadeIn(new), run_time=0.3)
        else:
            self.play(FadeIn(new), run_time=0.3)
        self.header = new

    def top(self) -> float:
        return FH / 2 - 0.95

    def new_slide(self, notes=""):
        self.next_slide(notes=notes)
        self.clear_body()
        self.set_header()

    def check_fit(self, mob, what):
        if mob.get_bottom()[1] < BOTTOM - 0.05 or mob.width > FW - 0.4:
            print(f"!!! LAYOUT OVERFLOW in {self._section[0]} {what}: bottom={mob.get_bottom()[1]:.2f} "
                  f"width={mob.width:.2f}")

    # ============================================================ building blocks
    def boxes(self, s, size=0.62, font_size=30, index=True, colors=None):
        """Character boxes. Spaces show as a dot and newlines as a return mark."""
        cells = VGroup()
        for i, ch in enumerate(s):
            shown, col = ch, INK
            if ch == " ":
                shown, col = "␣", WS
            elif ch == "\n":
                shown, col = "↵", WS
            if colors and i in colors:
                col = colors[i]
            sq = Square(side_length=size, stroke_color=BORDER, stroke_width=2,
                        fill_color=PANEL, fill_opacity=1)
            # Lay the glyph out after a reference "H" so all glyphs share one baseline
            # ('.' and ',' would otherwise be centred and read as a middle dot).
            pair = Text("H" + shown, font=MONO, font_size=font_size, color=col)
            pair.shift(sq.get_center() - pair[0].get_center())
            t = pair[1]
            t.set_x(sq.get_x())
            cell = VGroup(sq, t)
            if index:
                cell.add(Text(str(i), font=MONO, font_size=max(12, font_size // 2), color=MUTED)
                         .next_to(sq, DOWN, buff=0.08))
            cells.add(cell)
        cells.arrange(RIGHT, buff=0.05, aligned_edge=UP)
        return cells

    def span(self, cells, i, j, color, buff=0.05):
        return SurroundingRectangle(VGroup(*[c[0] for c in cells[i:j]]), color=color, buff=buff,
                                    stroke_width=4)

    def tint(self, cells, i, j, color, opacity=0.25):
        return [c[0].animate.set_fill(color, opacity=opacity).set_stroke(color) for c in cells[i:j]]

    def note(self, markup, size=24, color=None):
        return MarkupText(markup, font=SANS, font_size=size, color=color or INK)

    def caption(self, markup, size=22):
        return self.note(markup, size=size, color=MUTED)

    # ---------------------------------------------------------------- code + output
    def make_code(self, src):
        code = Code(
            code_string=src, language="python", formatter_style=P["code_style"],
            add_line_numbers=False, background="window",
            background_config={"fill_color": PANEL, "stroke_color": BORDER, "stroke_width": 1.5,
                               "corner_radius": 0.15},
            paragraph_config={"font": MONO, "font_size": 24, "line_spacing": 0.85},
        )
        if code.width > BODY_W:
            code.scale_to_fit_width(BODY_W)
        return code

    def output_panel(self, lines, err, under):
        rows = VGroup()
        for k, ln in enumerate(lines):
            rows.add(Text(ln if ln.strip() else " ", font=MONO, font_size=24,
                          color=RED if (err and k == len(lines) - 1) else INK))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.16)
        cw = Text("M", font=MONO, font_size=24).width
        for t, ln in zip(rows, lines):
            lead = len(ln) - len(ln.lstrip(" "))
            if lead:
                t.shift(RIGHT * lead * cw)
        if rows.width > BODY_W - 0.6:
            rows.scale_to_fit_width(BODY_W - 0.6)
        box = RoundedRectangle(corner_radius=0.12, width=BODY_W, height=rows.height + 0.5,
                               fill_color=OUT_BG, fill_opacity=1, stroke_color=RED if err else GREEN,
                               stroke_width=1.8, stroke_opacity=0.8)
        box.next_to(under, DOWN, buff=0.35).set_x(0)
        rows.move_to(box.get_left() + RIGHT * 0.3, aligned_edge=LEFT).set_y(box.get_y())
        label = Text("Error" if err else "Out", font=MONO, font_size=16,
                     color=RED if err else GREEN, weight="BOLD")
        label.next_to(box, UP, buff=0.06, aligned_edge=LEFT)
        return VGroup(box, label, rows)

    def run_button(self, code):
        txt = Text("▶  Run", font=MONO, font_size=18, color=P["on_green"], weight="BOLD")
        pill = RoundedRectangle(corner_radius=0.15, width=txt.width + 0.4, height=txt.height + 0.25,
                                fill_color=GREEN, fill_opacity=1, stroke_width=0)
        txt.move_to(pill)
        return VGroup(pill, txt).next_to(code, DOWN, buff=0.12, aligned_edge=RIGHT)

    def chunk(self, src, *, kind="demo", prompt="", notes="", answer_notes="",
              visual=None, after=None):
        """One code chunk: (visual) + code at once -> click -> real output (+ highlights).

        visual(): returns a mobject drawn above the code, shown with it.
        after(vis): returns animations played once the output is out.
        kind: demo | predict | bug | cold. Non-demo kinds put the question above the code.
        """
        src = textwrap.dedent(src).strip("\n")
        lines, err = run_cell(src, self.ns)

        self.new_slide(notes=notes)
        y = self.top()
        intro = []
        if kind != "demo":
            label = {"predict": "ACTIVITY · PREDICT, THEN RUN", "bug": "ACTIVITY · SPOT THE BUG",
                     "cold": "ACTIVITY · COLD CALL"}[kind]
            tag = Text(label, font=MONO, font_size=16, color=ACCENT, weight="BOLD")
            q = self.note(prompt, size=24)
            if q.width > BODY_W:
                q.scale_to_fit_width(BODY_W)
            head = VGroup(tag, q).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
            head.move_to([LEFT_X, y, 0], aligned_edge=UL)
            intro.append(head)
            y = head.get_bottom()[1] - 0.3
        vis = None
        if visual is not None:
            vis = visual()
            vis.move_to([0, y, 0], aligned_edge=UP)
            intro.append(vis)
            y = vis.get_bottom()[1] - 0.35
        code = self.make_code(compact_comments(src))
        code.move_to([0, y, 0], aligned_edge=UP)
        btn = self.run_button(code)
        out = self.output_panel(lines, err, btn)
        self.check_fit(out, f"chunk {src.splitlines()[0][:40]!r}")

        self.play(*[FadeIn(m) for m in intro], FadeIn(code, shift=UP * 0.1), FadeIn(btn),
                  run_time=0.45)
        if kind != "demo":
            think = Text("Predict the output, then click", font=SANS, font_size=20, color=MUTED,
                         slant="ITALIC").move_to(out[0])
            self.play(FadeIn(think), run_time=0.25)
            self.next_slide(notes=answer_notes or notes)
            self.play(FadeOut(think), run_time=0.15)
        else:
            self.next_slide(notes=notes)
        self.play(Indicate(btn, color=GREEN, scale_factor=1.12), run_time=0.35)
        self.play(Create(out[0]), FadeIn(out[1]),
                  LaggedStart(*[FadeIn(r, shift=RIGHT * 0.12) for r in out[2]], lag_ratio=0.35),
                  run_time=min(0.5 + 0.2 * len(out[2]), 1.4))
        if after is not None and vis is not None:
            anims = after(vis)
            if anims:
                self.play(*anims, run_time=0.8)
        return code, out, vis

    # ---------------------------------------------------------------- slide types
    def section(self, number, title, notes=""):
        self.next_slide(notes=notes)
        self.clear_body()
        self.drop_header()
        big = Text(number, font=MONO, font_size=96, color=ACCENT, weight="BOLD")
        ttl = Text(title, font=SANS, font_size=40, color=INK, weight="SEMIBOLD")
        if ttl.width > BODY_W:
            ttl.scale_to_fit_width(BODY_W)
        VGroup(big, ttl).arrange(DOWN, buff=0.35)
        self.play(FadeIn(big, shift=DOWN * 0.3), FadeIn(ttl, shift=UP * 0.2), run_time=0.7)
        self._section = (number, title)

    def concept(self, lines, notes=""):
        self.new_slide(notes=notes)
        tag = Text("CONCEPT", font=MONO, font_size=16, color=ACCENT, weight="BOLD")
        paras = VGroup(*[self.note(l, size=26) for l in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.28)
        if paras.width > BODY_W:
            paras.scale_to_fit_width(BODY_W)
        VGroup(tag, paras).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(
            [LEFT_X, self.top(), 0], aligned_edge=UL)
        self.play(FadeIn(tag), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in paras],
                                           lag_ratio=0.3), run_time=1.0)

    def visual_slide(self, notes=""):
        """Start an explanation slide; the caller draws and animates it."""
        self.new_slide(notes=notes)

    def agenda(self, title, items, notes=""):
        self.next_slide(notes=notes)
        self.clear_body()
        self.drop_header()
        h = Text(title, font=SANS, font_size=36, color=INK, weight="SEMIBOLD")
        rows = VGroup(*[Text(i, font=SANS, font_size=26, color=INK) for i in items])
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        for r, i in zip(rows, items):
            r[:len(i.split()[0])].set_color(ACCENT)
        VGroup(h, rows).arrange(DOWN, aligned_edge=LEFT, buff=0.55).move_to(ORIGIN)
        self.play(FadeIn(h), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows],
                                         lag_ratio=0.15), run_time=1.0)
