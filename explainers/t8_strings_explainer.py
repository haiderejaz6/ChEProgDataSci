"""T8 String Processing: concept explainer (Manim + manim-slides).

One idea per slide: a coloured picture of what happens to the string, then a
short code chunk that appears at once, then (on the next click) its real output.
Every chunk is executed while the deck renders, in one shared namespace, so the
output on screen is what Python actually prints.

Two themes are rendered from this one file; EXPLAINER_THEME picks which:

    EXPLAINER_THEME=dark  manim-slides render t8_strings_explainer.py T8StringsExplainer
    EXPLAINER_THEME=light manim-slides render t8_strings_explainer.py T8StringsExplainer

explainers/build.py does both renders, exports both decks and writes the page
that picks one by time of day. The frame is 4:3 for the classroom projector.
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


class T8StringsExplainer(Slide):
    """T8: Strings, a deeper look, as a concept explainer."""

    skip_reversing = True

    # ============================================================ plumbing
    def setup(self):
        super().setup()
        self.ns: dict = {}
        self.header = VGroup()
        self._section = ("", "")
        self.footer = Text("CHE-226  ·  T8 Strings  ·  Concept explainer", font=SANS,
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

    # ============================================================ the deck
    def construct(self):
        self.title_slides()
        self.s1_format_numbers()
        self.s2_widths()
        self.s3_strip_case()
        self.s4_compare()
        self.s5_search()
        self.class_break()
        self.s6_split_join()
        self.s7_partition()
        self.s8_regex_match()
        self.s9_regex_extract()
        self.s10_lab_log()
        self.recap()

    def title_slides(self):
        t8 = Text("T8", font=MONO, font_size=110, color=ACCENT, weight="BOLD")
        ttl = Text("Strings: A Deeper Look", font=SANS, font_size=46, color=INK, weight="SEMIBOLD")
        sub = Text("CHE-226  Programming and Data Science", font=SANS, font_size=24, color=MUTED)
        ed = Text("Concept explainer", font=MONO, font_size=22, color=GREEN)
        VGroup(t8, ttl, sub, ed).arrange(DOWN, buff=0.35).shift(UP * 0.3)
        self.play(FadeIn(t8, shift=DOWN * 0.3), FadeIn(ttl), run_time=0.8)
        self.play(FadeIn(sub), FadeIn(ed, shift=UP * 0.2), run_time=0.5)

        self.next_slide(notes="Learning objective: format numbers into readable reports; clean, compare, "
                              "search, split, and join text; use simple regular expressions to validate "
                              "and extract values from instrument tags and log lines. Spans two classes.")
        self.clear_body()
        head = Text("Learning objective", font=MONO, font_size=18, color=ACCENT, weight="BOLD")
        body = VGroup(*[self.note(s, size=26) for s in [
            "Format numbers into readable engineering reports.",
            "Clean, compare, search, split, and join text.",
            "Use simple regular expressions to validate instrument",
            "tags and extract values from log lines.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        how = VGroup(*[self.note(s, size=22, color=MUTED) for s in [
            "Each idea gets a picture of what happens to the string,",
            "then a short piece of code. Click to <b>run it for real</b>.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        VGroup(head, body, how).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(ORIGIN)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(b, shift=RIGHT * 0.2) for b in body],
                                            lag_ratio=0.25), run_time=1.0)
        self.play(FadeIn(how), run_time=0.4)

        self.agenda("Agenda: This Class", [
            "1.  Formatting numbers in f-strings",
            "2.  Field widths, alignment, and the format method",
            "3.  Stripping whitespace and changing case",
            "4.  Comparing strings",
            "5.  Searching for substrings",
        ])

    # ------------------------------------------------------------ 1
    def s1_format_numbers(self):
        self.section("1", "Formatting Numbers in f-strings")
        self.concept([
            f"After the colon in {mono('{value:spec}')}, a presentation type",
            "controls how a number looks:",
            f"   {mono('f', ACCENT)} fixed-point    {mono('e', ACCENT)} scientific    "
            f"{mono('%', ACCENT)} percent    {mono('d', ACCENT)} integer",
            f"   {mono(',', ACCENT)} thousands separator     {mono('+', ACCENT)} always show the sign",
        ])

        # anatomy of one spec
        self.visual_slide(notes="Order in the mini-language: fill and alignment, sign, width, grouping, "
                                "precision, type. Formatting changes only how the value looks.")
        spec = Text("{Q:,.1f}", font=MONO, font_size=96, color=INK,
                    t2c={"[0:1]": MUTED, "[2:3]": MUTED, "[7:8]": MUTED, "[3:4]": ACCENT,
                         "[4:6]": BLUE, "[6:7]": GREEN}).move_to(UP * 1.5)
        self.play(FadeIn(spec, shift=DOWN * 0.2), run_time=0.5)
        anns = VGroup()
        for target, txt, col, x in [(spec[1], "value", INK, -3.3), (spec[3], "thousands", ACCENT, -1.1),
                                    (spec[4:6], "1 decimal", BLUE, 1.1), (spec[6], "fixed-point", GREEN, 3.3)]:
            lab = Text(txt, font=SANS, font_size=24, color=col).move_to([x, -0.1, 0])
            anns.add(VGroup(lab, Arrow(lab.get_top(), target.get_bottom(), buff=0.12, stroke_width=3,
                                       color=col, max_tip_length_to_length_ratio=0.12)))
        self.play(LaggedStart(*[FadeIn(a) for a in anns], lag_ratio=0.25), run_time=1.0)
        raw = Text("Q = 1234567.891", font=MONO, font_size=34, color=MUTED).move_to(DOWN * 1.4)
        res = Text("1,234,567.9", font=MONO, font_size=48, color=GREEN).move_to(DOWN * 2.5)
        self.play(FadeIn(raw), run_time=0.3)
        self.play(TransformFromCopy(raw, res), run_time=0.8)

        # gallery: one value, one spec, one result per row
        self.visual_slide(notes="One row per presentation type. The same stored number can be shown "
                                "many ways; the spec after the colon decides.")
        rows = [("0.000197", ".2e", "1.97e-04", "rate constant: scientific"),
                ("1234567.891", ",.1f", "1,234,567.9", "heat duty: thousands, 1 decimal"),
                ("0.4375", ".1%", "43.8%", "conversion: ×100, add %"),
                ("7", "d", "7", "trays: integer"),
                ("7", "+d", "+7", "deviation: always a sign")]
        grid = VGroup()
        for v, s, r, why in rows:
            vt = Text(v, font=MONO, font_size=26, color=MUTED)
            st = Text(":" + s, font=MONO, font_size=26, color=ACCENT)
            rt = Text(r, font=MONO, font_size=30, color=GREEN)
            wt = Text(why, font=SANS, font_size=18, color=MUTED)
            grid.add(VGroup(vt, st, rt, wt))
        for k, row in enumerate(grid):
            y = 2.2 - 0.95 * k
            row[0].move_to([-2.2, y, 0], aligned_edge=RIGHT)
            row[1].move_to([-1.85, y, 0], aligned_edge=LEFT)
            row[2].move_to([0.3, y, 0], aligned_edge=LEFT)
            row[3].next_to(row[2], DOWN, buff=0.08, aligned_edge=LEFT)
        head = VGroup(Text("value", font=SANS, font_size=18, color=MUTED).move_to([-2.2, 2.9, 0], aligned_edge=RIGHT),
                      Text("spec", font=SANS, font_size=18, color=MUTED).move_to([-1.85, 2.9, 0], aligned_edge=LEFT),
                      Text("printed", font=SANS, font_size=18, color=MUTED).move_to([0.3, 2.9, 0], aligned_edge=LEFT))
        self.play(FadeIn(head), run_time=0.3)
        for row in grid:
            self.play(FadeIn(row[0]), FadeIn(row[1]), run_time=0.25)
            self.play(TransformFromCopy(VGroup(row[0], row[1]), row[2]), FadeIn(row[3]), run_time=0.5)

        self.chunk('''
            k = 0.000197          # rate constant, 1/s
            print(f"{k:.2e}")
        ''', notes="Scientific notation with two digits after the point: the right choice for very "
                   "small or very large engineering values such as rate constants.")
        self.chunk('''
            Q = 1234567.891       # heat duty, W
            print(f"{Q:,.1f}")
        ''', notes="The comma inserts thousands separators; .1f is fixed-point with one decimal.")
        self.chunk('''
            x = 0.4375            # conversion
            print(f"{x:.1%}")
        ''', notes=".1% multiplies by 100, keeps one decimal and adds the percent sign.")
        self.chunk('''
            n = 7                 # number of trays
            print(f"{n:d}  {n:+d}")
        ''', notes="d works only on integers and raises ValueError for a float. + forces a sign even for "
                   "positive numbers, useful for deviations from a setpoint.")
        self.chunk('''
            print(f"{k:.2e}  {Q:,.1f}  {x:.1%}  {n:d}  {n:+d}")
        ''', notes="The notebook's original cell: all five in one line. These are formatting choices "
                   "only; the stored values are unchanged.")
        self.chunk('''
            print(f"{0.00321:.1e} | {0.875:.0%} | {-2.5:+.1f} | {1500000:,}")
        ''', kind="predict", prompt="What does each field print?",
            answer_notes="Answer: 3.2e-03 | 88% | -2.5 | 1,500,000. 0.875 as .0% is 87.5 percent, rounded "
                         "to 88; the + spec keeps the existing minus sign; a plain comma spec groups digits.")

    # ------------------------------------------------------------ 2
    def field(self, content, width, align, fill=" ", col=GREEN):
        s = f"{content:{fill}{align}{width}}"
        start = s.index(content) if content else 0
        colors = {i: col for i in range(start, start + len(content))}
        for i, ch in enumerate(s):
            if not (start <= i < start + len(content)) and fill != " ":
                colors[i] = ACCENT
        size = 0.36 if width <= 12 else 0.31
        return self.boxes(s, size=size, font_size=20 if width <= 12 else 17, index=False, colors=colors)

    def s2_widths(self):
        self.section("2", "Field Widths, Alignment, and the format Method")
        self.concept([
            "A width reserves that many characters.",
            f"{mono('<', ACCENT)} left    {mono('>', ACCENT)} right    {mono('^', ACCENT)} center   "
            "(a fill character goes before it)",
            f"The older {mono('str.format')} method fills {mono('{}')} placeholders",
            "by position or by name.",
        ])

        self.visual_slide(notes="Each box is one character of the printed line. The width is the number "
                                "of boxes; the alignment decides where the text sits; dots are padding "
                                "spaces.")
        specs = [("'Feed':<10", "Feed", 10, "<", " "), ("350.0:>8", "350.0", 8, ">", " "),
                 ("'END':-^27", "END", 27, "^", "-")]
        rows = VGroup()
        for label, c, w, a, f in specs:
            lab = Text("{" + label + "}", font=MONO, font_size=24, color=BLUE)
            rows.add(VGroup(lab, self.field(c, w, a, f)))
        for k, r in enumerate(rows):
            r[0].move_to([LEFT_X, 2.3 - 1.5 * k, 0], aligned_edge=LEFT)
            r[1].next_to(r[0], DOWN, buff=0.25, aligned_edge=LEFT)
        words = ["left: text starts at box 0, padding after", "right: padding first, numbers line up",
                 "center with '-' as the fill character"]
        caps = VGroup(*[self.caption(w, size=18) for w in words])
        for cap, r in zip(caps, rows):
            cap.next_to(r[0], RIGHT, buff=0.4)
        for r, cap in zip(rows, caps):
            self.play(FadeIn(r[0]), FadeIn(cap), run_time=0.3)
            self.play(LaggedStart(*[FadeIn(b, shift=UP * 0.1) for b in r[1]], lag_ratio=0.03), run_time=0.7)

        self.chunk('''
            print(f"{'Stream':<10}{'T (K)':>8}{'P (bar)':>9}")
        ''', notes="The header row: Stream left-aligned in 10, then T and P right-aligned in 8 and 9.")
        self.chunk('''
            streams = [("Feed", 350.0, 5.0), ("Product", 412.3, 1.2)]
            for name, T, P in streams:
                print(f"{name:<10}{T:>8.1f}{P:>9.2f}")
        ''', notes="Same widths for the data rows, so the numbers sit under their headings. Width and "
                   "precision combine: >8.1f is right-aligned in 8 with one decimal. This is the stream "
                   "table from T5, now with aligned columns.")
        self.chunk('''
            print(f"{'END':-^27}")              # centered, '-' fill
            print("-" * 27)                     # * repeats a string
        ''', notes="A fill character goes before the alignment symbol. + joins strings and * repeats "
                   "them, another way to draw a rule line.")
        self.chunk('''
            print("{} at {:.1f} K".format("Feed", 350.0))
            print("{name} at {T:.1f} K".format(name="Feed", T=350.0))
        ''', notes="str.format predates f-strings and still appears in older code and libraries. "
                   "Placeholders fill by position or by name; the same specs work after the colon.")
        self.chunk('''
            print("{1} before {0}".format("A", "B"))
            print(f"[{'CO2':>6}]")
            print("=" * 3 + "ab" * 2)
        ''', kind="predict", prompt="What does each line print? Count the characters.",
            answer_notes="Answer: B before A (placeholders by position); [   CO2] (three spaces, then CO2 "
                         "right-aligned in 6); ===abab.")

    # ------------------------------------------------------------ 3
    def s3_strip_case(self):
        self.section("3", "Stripping Whitespace and Changing Case")
        self.concept([
            f"{mono('strip')}, {mono('lstrip')}, {mono('rstrip')} remove surrounding whitespace.",
            f"{mono('lower')}, {mono('upper')}, {mono('capitalize')}, {mono('title')} change case.",
            "Strings are <b>immutable</b>: each method returns a <i>new</i> string.",
        ])

        # strip, visually
        self.visual_slide(notes="Text from a keyboard, a file or an instrument carries stray spaces and a "
                                "trailing newline. Here they are made visible: dots are spaces, the "
                                "return mark is the newline.")
        raw = "  Ethanol \n"
        lab = self.note(f"raw = {mono(repr(raw), GREEN)}", size=26).move_to(UP * 2.4)
        cells = self.boxes(raw, size=0.72, font_size=32).move_to(UP * 0.9)
        self.play(FadeIn(lab), LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.05), run_time=0.8)
        ws = [0, 1, 9, 10]
        cap = self.caption(f"{mono('strip()')} removes whitespace from both ends only").move_to(DOWN * 0.6)
        self.play(*[c[0].animate.set_stroke(RED, 4) for i, c in enumerate(cells) if i in ws],
                  FadeIn(cap), run_time=0.6)
        kept = VGroup(*[cells[i] for i in range(2, 9)])
        self.play(*[FadeOut(cells[i], shift=DOWN * 0.4) for i in ws], run_time=0.6)
        self.play(kept.animate.move_to(DOWN * 1.9), run_time=0.6)
        res = self.note(f"name = {mono(repr(raw.strip()), GREEN)}", size=26).next_to(kept, DOWN, buff=0.5)
        self.play(FadeIn(res), run_time=0.4)

        self.chunk('''
            raw = "  Ethanol \\n"            # as typed or read from a file
            name = raw.strip()              # remove spaces and the newline
            print(repr(raw), repr(name))
        ''', notes="repr shows the invisible characters: the fastest way to debug a comparison that "
                   "should match but does not. strip also accepts characters to remove, e.g. strip('*').")
        self.chunk('''
            print(name.lower(), name.upper())
        ''', notes="Normalizing case before comparing ('Ethanol', 'ETHANOL', 'ethanol') is standard "
                   "practice for user input.")
        self.chunk('''
            print("heat exchanger e-101".title())
            print("xylene".capitalize())
        ''', notes="title capitalizes every word; capitalize only the first letter of the whole string.")

        # immutability, visually
        self.visual_slide(notes="Strings are immutable. strip() and lower() build new strings; unless you "
                                "assign the result, it is thrown away and the name still points at the "
                                "original. This is the bug in the next activity.")
        def bind(y, text, col=BLUE):
            n = Text("component", font=MONO, font_size=26, color=col).move_to([-4.7, y, 0], aligned_edge=LEFT)
            b = self.boxes(text, size=0.55, font_size=26, index=False).move_to([-0.9, y, 0], aligned_edge=LEFT)
            ar = Arrow(n.get_right(), b.get_left(), buff=0.15, color=col, stroke_width=4)
            return n, ar, b

        n1, a1, b1 = bind(2.3, " Water")
        self.play(FadeIn(n1), Create(a1), FadeIn(b1), run_time=0.6)
        call = Text("component.strip()", font=MONO, font_size=22, color=INK).move_to([-4.7, 1.1, 0], aligned_edge=LEFT)
        tmp = self.boxes("Water", size=0.55, font_size=26, index=False).move_to([-0.9, 1.1, 0], aligned_edge=LEFT)
        self.play(FadeIn(call), TransformFromCopy(b1, tmp), run_time=0.7)
        gone = self.caption("new string, not assigned: thrown away", size=20).next_to(tmp, DOWN, buff=0.15,
                                                                                         aligned_edge=LEFT)
        self.play(FadeIn(gone), tmp.animate.set_opacity(0.25), call.animate.set_opacity(0.5), run_time=0.6)
        still = self.caption(f"{mono('component')} still points at {mono(repr(' Water'), RED)}", size=22)
        still.move_to([0, -0.2, 0])
        self.play(FadeIn(still), Indicate(b1, color=RED), run_time=0.7)
        fix = Text("component = component.strip().lower()", font=MONO, font_size=24, color=GREEN)
        fix.move_to([-4.7, -1.3, 0], aligned_edge=LEFT)
        n2, a2, b2 = bind(-2.4, "water", GREEN)
        self.play(FadeIn(fix), run_time=0.4)
        self.play(FadeIn(n2), Create(a2), TransformFromCopy(b1, b2), run_time=0.8)
        ok = self.caption("assigned: the name points at the new string", size=20).next_to(b2, DOWN, buff=0.15,
                                                                                             aligned_edge=LEFT)
        self.play(FadeIn(ok), run_time=0.3)

        self.chunk('''
            component = " Water"
            component.strip()
            component.lower()
            if component == "water":
                print("Found water")
            else:
                print("Not found:", repr(component))
        ''', kind="bug", prompt="The user typed " + mono('" Water"') + ". This should print "
                                + mono("Found water") + ", but it does not. Why?",
            answer_notes="Answer: prints Not found: ' Water'. strip and lower return new strings and the "
                         "results are discarded, so component is unchanged.")
        self.chunk('''
            component = " Water"
            component = component.strip().lower()    # keep the result
            if component == "water":
                print("Found water")
        ''', notes="The fix, run for real. Chaining the calls on one line is idiomatic.")

    # ------------------------------------------------------------ 4
    def s4_compare(self):
        self.section("4", "Comparing Strings")
        self.concept([
            f"{mono('==')} compares strings exactly, case included.",
            f"{mono('<')} and {mono('>')} compare character by character,",
            "using Unicode code points:",
            f"uppercase ({mono('65-90', ACCENT)}) sorts before lowercase ({mono('97-122', ACCENT)}).",
        ])

        # code point ruler
        self.visual_slide(notes="Every character is stored as a number, its code point (ord). Digits "
                                "come first, then uppercase, then lowercase. Comparison and sorting use "
                                "these numbers.")
        groups = [("0-9", "48-57", PURPLE, 1.4), ("A-Z", "65-90", BLUE, 3.0), ("a-z", "97-122", GREEN, 3.0)]
        bar = VGroup()
        for chars, nums, col, w in groups:
            r = RoundedRectangle(corner_radius=0.08, width=w, height=0.8, fill_color=col, fill_opacity=0.2,
                                 stroke_color=col, stroke_width=2)
            t = Text(chars, font=MONO, font_size=30, color=col).move_to(r)
            n = Text(nums, font=MONO, font_size=20, color=MUTED).next_to(r, DOWN, buff=0.12)
            bar.add(VGroup(r, t, n))
        bar.arrange(RIGHT, buff=0.35).move_to(UP * 1.8)
        arrow = Arrow(bar.get_left() + DOWN * 1.15, bar.get_right() + DOWN * 1.15, buff=0, color=MUTED,
                      stroke_width=3)
        small = self.caption("smaller", size=18).next_to(arrow, DOWN, buff=0.15).align_to(arrow, LEFT)
        big = self.caption("larger", size=18).next_to(arrow, DOWN, buff=0.15).align_to(arrow, RIGHT)
        self.play(LaggedStart(*[FadeIn(b, shift=UP * 0.2) for b in bar], lag_ratio=0.3),
                  Create(arrow), FadeIn(small), FadeIn(big), run_time=1.2)
        ex = VGroup(
            self.note(f"{mono('ord(' + chr(34) + 'A' + chr(34) + ')')} = {mono('65', BLUE)}     "
                      f"{mono('ord(' + chr(34) + 'a' + chr(34) + ')')} = {mono('97', GREEN)}", size=26),
            self.note(f"so {mono(chr(34) + 'Xylene' + chr(34), BLUE)} sorts before "
                      f"{mono(chr(34) + 'benzene' + chr(34), GREEN)}", size=26),
            self.caption(f"fix: {mono('sorted(names, key=str.lower)')}", size=22),
        ).arrange(DOWN, buff=0.35).move_to(DOWN * 1.4)
        self.play(LaggedStart(*[FadeIn(e) for e in ex], lag_ratio=0.5), run_time=1.2)

        self.chunk('''
            print("water" == "Water")              # case matters
        ''', notes="== compares exactly; 'w' and 'W' are different characters.")
        self.chunk('''
            print(ord("A"), ord("Z"), ord("a"))    # Unicode code points
            print("Benzene" < "Toluene")           # 'B' (66) < 'T' (84)
        ''', notes="Lexicographic: compare the first characters; if equal, the second, and so on.")
        self.chunk('''
            names = ["toluene", "Xylene", "benzene"]
            print(sorted(names))
            print(sorted(names, key=str.lower))
        ''', notes="Every uppercase letter comes before every lowercase letter, so mixed-case sorting "
                   "looks wrong until you pass key=str.lower.")
        self.chunk('''
            print("Z" < "a")
            print("10" < "9")
            print("R-10" < "R-9")
        ''', kind="predict", prompt="True or False for each?",
            answer_notes="Answer: True, True, True. 'Z' is 90 and 'a' is 97. '10' < '9' because '1' (49) is "
                         "less than '9' (57); the comparison never reaches the 0.")

        # why "R-10" < "R-9"
        self.visual_slide(notes="Walk through it character by character. The first difference decides. "
                                "Convert the number part with int() before sorting, or zero-pad the tags.")
        a = self.boxes("R-10").move_to(UP * 1.4)
        b = self.boxes("R-9").next_to(a, DOWN, buff=0.7, aligned_edge=LEFT)
        la = Text('"R-10"', font=MONO, font_size=24, color=MUTED).next_to(a, LEFT, buff=0.4)
        lb = Text('"R-9"', font=MONO, font_size=24, color=MUTED).next_to(b, LEFT, buff=0.4)
        VGroup(a, b, la, lb).set_x(-0.8)
        self.play(FadeIn(a), FadeIn(b), FadeIn(la), FadeIn(lb), run_time=0.5)
        for i in range(2):
            self.play(*self.tint(a, i, i + 1, GREEN), *self.tint(b, i, i + 1, GREEN), run_time=0.4)
        ca = Text("ord('1') = 49", font=MONO, font_size=24, color=ACCENT).next_to(a, RIGHT, buff=0.4)
        cb = Text("ord('9') = 57", font=MONO, font_size=24, color=ACCENT).next_to(b, RIGHT, buff=0.4)
        cb.align_to(ca, LEFT)
        self.play(*self.tint(a, 2, 3, ACCENT, 0.35), *self.tint(b, 2, 3, ACCENT, 0.35), FadeIn(ca),
                  FadeIn(cb), run_time=0.6)
        self.play(a[3].animate.set_opacity(0.25), run_time=0.3)
        verdict = self.note("49 &lt; 57, so " + mono('"R-10" < "R-9"', GREEN) + " is True", size=28)
        verdict.move_to(DOWN * 1.6)
        fix = self.caption(f"Fix: sort by {mono('int(tag[2:])')} or zero-pad ({mono('R-09')})", size=24)
        fix.next_to(verdict, DOWN, buff=0.35)
        self.play(FadeIn(verdict), run_time=0.5)
        self.play(FadeIn(fix), run_time=0.3)

    # ------------------------------------------------------------ 5
    def tag_boxes(self):
        return self.boxes("TIC-101A", size=0.62, font_size=30)

    def s5_search(self):
        self.section("5", "Searching for Substrings")
        self.concept([
            f"{mono('in')} tests for a substring.",
            f"{mono('count')}, {mono('find')}, {mono('index')} locate it:",
            f"   {mono('find')} returns {mono('-1', ACCENT)} if missing, {mono('index')} raises an error.",
            f"{mono('startswith')} and {mono('endswith')} check the ends.",
        ], notes="ISA tags: the first letters encode what is measured and what the device does "
                 "(T temperature, I indicate, C control).")

        self.chunk('''
            tag = "TIC-101A"           # temperature controller
            print("IC" in tag)
        ''', visual=self.tag_boxes, after=lambda v: [Create(self.span(v, 1, 3, GREEN))],
            notes="Positions are zero-based, exactly like list indices. 'IC' sits at positions 1-2.")
        self.chunk('''
            print(tag.count("1"))
        ''', visual=self.tag_boxes,
            after=lambda v: [*self.tint(v, 4, 5, GREEN, 0.35), *self.tint(v, 6, 7, GREEN, 0.35)],
            notes="count returns how many times the substring appears, without overlaps.")
        self.chunk('''
            print(tag.find("-"), tag.find("X"))
        ''', visual=self.tag_boxes, after=lambda v: [Create(self.span(v, 3, 4, ACCENT))],
            notes="find gives the first position, or -1 when the substring is missing, so it is safe "
                  "inside an if. index is the same but raises ValueError when missing.")
        self.chunk('''
            print(tag.find("1"), tag.rfind("1"))   # left, right
        ''', visual=self.tag_boxes,
            after=lambda v: [Create(self.span(v, 4, 5, BLUE)), Create(self.span(v, 6, 7, PURPLE))],
            notes="rfind searches from the right. Both accept optional start and end positions.")
        self.chunk('''
            print(tag[:3], tag[4:7])               # slicing
        ''', visual=self.tag_boxes,
            after=lambda v: [Create(self.span(v, 0, 3, BLUE)), Create(self.span(v, 4, 7, GREEN))],
            notes="tag[:3] is the function letters, tag[4:7] the loop number. Stop index excluded.")
        self.chunk('''
            print(tag.startswith("T"), tag.endswith(("A", "B")))
        ''', visual=self.tag_boxes,
            after=lambda v: [*self.tint(v, 0, 1, GREEN, 0.35), *self.tint(v, 7, 8, GREEN, 0.35)],
            notes="startswith and endswith check the ends; they accept a tuple of options.")
        self.chunk('''
            print(tag.find("1"), tag.index("C"), tag[4:7])
            print(tag.lower().startswith("tic"), tag.count("I"))
        ''', kind="predict", prompt="Using " + mono('tag = "TIC-101A"') + ", what does each call return?",
            visual=self.tag_boxes,
            after=lambda v: [Create(self.span(v, 4, 5, BLUE)), Create(self.span(v, 2, 3, ACCENT)),
                             Create(self.span(v, 4, 7, GREEN, buff=0.1))],
            answer_notes="Answer: 4 2 101, then True 1. After lower(), the tag starts with 'tic'.")

    def class_break(self):
        self.next_slide(notes="Class break. Covered so far: number formatting, field widths and alignment, "
                              "stripping and case, comparing strings, searching.")
        self.clear_body()
        self.drop_header()
        h = Text("Class Break", font=SANS, font_size=54, color=ACCENT, weight="SEMIBOLD")
        s = Text("Covered: formatting, widths and alignment, strip and case,\ncomparing, searching",
                 font=SANS, font_size=24, color=MUTED, line_spacing=1.2)
        VGroup(h, s).arrange(DOWN, buff=0.5)
        self.play(FadeIn(h), FadeIn(s), run_time=0.7)
        self.agenda("Agenda: Next Class", [
            "6.   Replacing, splitting, and joining",
            "7.   partition, splitlines, and character tests",
            "8.   Regular expressions: matching patterns",
            "9.   Regular expressions: extracting data",
            "10. Putting it together: cleaning a lab log",
        ])

    # ------------------------------------------------------------ 6
    def s6_split_join(self):
        self.section("6", "Replacing, Splitting, and Joining")
        self.concept([
            f"{mono('replace')} swaps every occurrence of a substring.",
            f"{mono('split')} breaks a string into a list at a separator.",
            f"{mono('join')} glues a list of strings back together.",
            f'<span foreground="{MUTED}" size="small">Ties to T-03.01.02 Composition Measures (KA-03)</span>',
        ])

        # the whole pipeline, visually
        self.visual_slide(notes="Parsing text into numbers is the everyday use: clean, split on the field "
                                "separator, split each field on the key-value separator, convert with "
                                "float, store in a dictionary (T6).")
        src = "H2O:0.70, EtOH:0.25, MeOH:0.05"
        s0 = self.boxes(src, size=0.27, font_size=15, index=False).move_to(UP * 2.4)
        cap0 = self.caption(f"{mono('line')}: composition as text", size=18).next_to(s0, UP, buff=0.15)
        self.play(FadeIn(s0), FadeIn(cap0), run_time=0.5)
        sp = [i for i, ch in enumerate(src) if ch == " "]
        self.play(*[s0[i][0].animate.set_stroke(RED, 3) for i in sp], run_time=0.4)
        clean = src.replace(" ", "")
        s1 = self.boxes(clean, size=0.27, font_size=15, index=False).move_to(UP * 1.3)
        cap1 = self.caption(mono('.replace(" ", "")') + "  spaces removed", size=18).next_to(s1, DOWN, buff=0.12)
        self.play(LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in s1], lag_ratio=0.02), FadeIn(cap1),
                  run_time=0.7)
        commas = [i for i, ch in enumerate(clean) if ch == ","]
        self.play(*[s1[i][0].animate.set_fill(ACCENT, 0.5).set_stroke(ACCENT, 3) for i in commas],
                  run_time=0.4)
        parts = clean.split(",")
        pieces = VGroup(*[self.boxes(p, size=0.3, font_size=16, index=False) for p in parts])
        pieces.arrange(RIGHT, buff=0.5).move_to(DOWN * 0.2)
        cap2 = self.caption(mono('.split(",")') + "  cut at each comma, commas dropped", size=18)
        cap2.next_to(pieces, DOWN, buff=0.12)
        self.play(*[FadeIn(pc, shift=DOWN * 0.2) for pc in pieces], FadeIn(cap2), run_time=0.7)
        anims = []
        for pc, p in zip(pieces, parts):
            c = p.index(":")
            anims += self.tint(pc, 0, c, BLUE, 0.3) + self.tint(pc, c + 1, len(p), GREEN, 0.3)
            anims.append(pc[c][1].animate.set_color(ACCENT))
        self.play(*anims, run_time=0.6)
        d = self.note("{" + ", ".join(f"{mono(repr(p.split(':')[0]), BLUE)}: {mono(str(float(p.split(':')[1])), GREEN)}"
                                      for p in parts) + "}", size=26).move_to(DOWN * 1.9)
        cap3 = self.caption(mono('name, frac = p.split(":")') + "  then  " + mono("float(frac)"), size=18)
        cap3.next_to(d, DOWN, buff=0.15)
        self.play(TransformFromCopy(pieces, d), FadeIn(cap3), run_time=0.8)

        self.chunk('''
            line = "H2O:0.70, EtOH:0.25, MeOH:0.05"
            print(line.replace(" ", ""))
        ''', notes="replace swaps every occurrence and returns a new string, as always.")
        self.chunk('''
            parts = line.replace(" ", "").split(",")
            print(parts)
        ''', notes="split(',') splits on every comma; the separator itself is dropped.")
        self.chunk('''
            comp = {}
            for p in parts:
                name, frac = p.split(":")
                comp[name] = float(frac)    # text to number
            print(comp)
        ''', notes="Split each field on the colon, convert the fraction with float, store in a dict. "
                   "The values are now numbers you can calculate with.")

        # join, visually
        self.visual_slide(notes="join is called on the separator, not on the list, and every item must "
                                "already be a string. ', '.join(map(str, numbers)) handles numbers.")
        keys = ["H2O", "EtOH", "MeOH"]
        items = VGroup(*[self.boxes(k, size=0.45, font_size=22, index=False) for k in keys])
        items.arrange(RIGHT, buff=0.7).move_to(UP * 1.6)
        for it in items:
            for c in it:
                c[0].set_fill(BLUE, 0.2).set_stroke(BLUE)
        sep = self.boxes(" + ", size=0.45, font_size=22, index=False,
                         colors={1: ACCENT}).move_to(UP * 0.2)
        cap = self.note(mono('" + "', ACCENT) + mono(".join(comp)", INK), size=26).next_to(sep, UP, buff=0.25)
        self.play(FadeIn(items), run_time=0.4)
        self.play(FadeIn(sep), FadeIn(cap), run_time=0.4)
        joined = " + ".join(keys)
        col = {}
        pos = 0
        for k in keys:
            for i in range(pos, pos + len(k)):
                col[i] = BLUE
            pos += len(k)
            if pos < len(joined):
                col[pos + 1] = ACCENT
                pos += 3
        res = self.boxes(joined, size=0.45, font_size=22, index=False, colors=col).move_to(DOWN * 1.6)
        self.play(LaggedStart(*[FadeIn(c, shift=DOWN * 0.2) for c in res], lag_ratio=0.06), run_time=1.0)

        self.chunk('''
            print(" + ".join(comp))         # a dict gives its keys
            print(", ".join(map(str, [350, 352])))
        ''', notes="join glues with the separator between items. Numbers must become strings first.")
        self.chunk('''
            print("350,,352".split(","))
            print("  350   352 ".split())
            print("a:b:c".split(":", 1))
        ''', kind="predict", prompt=f"What does each {mono('split')} return?",
            answer_notes="Answer: ['350', '', '352'] (an explicit separator keeps the empty field, a missing "
                         "reading); ['350', '352'] (whitespace splitting collapses runs and trims); "
                         "['a', 'b:c'] (maxsplit of 1).")

        # the predict answer, visually
        self.visual_slide(notes="Two commas in a row mean an empty field between them: a missing reading. "
                                "split() with no argument treats any run of whitespace as one separator.")
        r1 = self.boxes("350,,352", size=0.55, font_size=26, index=False, colors={3: ACCENT, 4: ACCENT})
        r1.move_to(UP * 2.0)
        gap = SurroundingRectangle(VGroup(r1[3][0], r1[4][0]), color=RED, buff=0.05, stroke_width=4)
        g1 = self.note(f"{mono(chr(39) + '350' + chr(39), GREEN)}  {mono(chr(39) * 2, RED)}  "
                       f"{mono(chr(39) + '352' + chr(39), GREEN)}   empty field between the commas",
                       size=22).next_to(r1, DOWN, buff=0.3)
        self.play(FadeIn(r1), run_time=0.3)
        self.play(Create(gap), FadeIn(g1), run_time=0.6)
        r2 = self.boxes("  350   352 ", size=0.45, font_size=22, index=False).move_to(DOWN * 0.6)
        ws = [i for i, ch in enumerate("  350   352 ") if ch == " "]
        g2 = self.note(f"{mono(chr(39) + '350' + chr(39), GREEN)}  {mono(chr(39) + '352' + chr(39), GREEN)}"
                       "   any run of whitespace is one cut, ends trimmed", size=22).next_to(r2, DOWN, buff=0.3)
        self.play(FadeIn(r2), run_time=0.3)
        self.play(*[r2[i][0].animate.set_fill(WS, 0.35) for i in ws], FadeIn(g2), run_time=0.6)

    # ------------------------------------------------------------ 7
    def s7_partition(self):
        self.section("7", "partition, splitlines, and Character Tests")
        self.concept([
            f"{mono('partition')} splits once into (before, separator, after).",
            f"{mono('splitlines')} splits multi-line text into lines.",
            f"{mono('isdigit')}, {mono('isalpha')}, ... test what characters a string holds.",
        ])

        def part_vis():
            b = self.boxes("T=350.2", size=0.62, font_size=30)
            return b

        self.chunk('''
            reading = "T=350.2"
            key, sep, value = reading.partition("=")   # always 3 parts
            print(key, sep, value)
        ''', visual=part_vis,
            after=lambda v: [*self.tint(v, 0, 1, BLUE, 0.35), *self.tint(v, 1, 2, ACCENT, 0.35),
                             *self.tint(v, 2, 7, GREEN, 0.35)],
            notes="partition always returns exactly three parts, so unpacking never fails, even when the "
                  "separator is missing (sep and the last part are then empty strings). rpartition splits "
                  "at the last occurrence, handy for file extensions.")
        self.chunk('''
            print("T350".partition("="))
        ''', notes="No separator: the whole string comes back as the first part, the other two are empty.")

        def lines_vis():
            return self.boxes("FIC-101\nTIC-205\nLIC-310", size=0.38, font_size=20, index=False)

        self.chunk('''
            block = "FIC-101\\nTIC-205\\nLIC-310"
            print(block.splitlines())
        ''', visual=lines_vis,
            after=lambda v: [*self.tint(v, 7, 8, ACCENT, 0.5), *self.tint(v, 15, 16, ACCENT, 0.5)],
            notes="splitlines cuts at each newline (the return marks) and handles \\r\\n too, so it is "
                  "safer than split('\\n') on files from different operating systems.")
        self.chunk('''
            print("101".isdigit(), "TIC".isalpha(), "TIC101".isalnum())
        ''', notes="isdigit, isalpha, isalnum, isspace, isupper and islower all return False for an "
                   "empty string. They look at characters, not at whether text is a number.")
        self.chunk('''
            print("350".isdigit(), "350.2".isdigit(), "-5".isdigit())
        ''', kind="predict", prompt=f"Would each of these pass an {mono('isdigit()')} check?",
            answer_notes="Answer: True False False. The point and the minus sign are not digits.")

        # isdigit per character
        self.visual_slide(notes="isdigit is True only when every character is a digit. The robust way to "
                                "ask whether text is a number is to try float(text) and catch ValueError, "
                                "which T9 covers.")
        rows = VGroup()
        for s in ["350", "350.2", "-5"]:
            cols = {i: (GREEN if ch.isdigit() else RED) for i, ch in enumerate(s)}
            b = self.boxes(s, size=0.7, font_size=34, index=False, colors=cols)
            for i, ch in enumerate(s):
                b[i][0].set_fill(cols[i], 0.18).set_stroke(cols[i], 3)
            verdict = Text(str(s.isdigit()), font=MONO, font_size=30, color=GREEN if s.isdigit() else RED)
            lab = Text(repr(s), font=MONO, font_size=26, color=MUTED)
            rows.add(VGroup(lab, b, verdict))
        for k, r in enumerate(rows):
            y = 1.8 - 1.4 * k
            r[0].move_to([-3.2, y, 0], aligned_edge=RIGHT)
            r[1].move_to([-2.7, y, 0], aligned_edge=LEFT)
            r[2].move_to([2.6, y, 0], aligned_edge=LEFT)
        for r in rows:
            self.play(FadeIn(r[0]), FadeIn(r[1]), run_time=0.3)
            self.play(FadeIn(r[2], shift=LEFT * 0.2), run_time=0.3)
        cap = self.caption("one non-digit character is enough to fail", size=22).move_to(DOWN * 2.6)
        self.play(FadeIn(cap), run_time=0.3)

    # ------------------------------------------------------------ 8
    def regex_row(self, tag, segs, verdict):
        """segs: list of (start, end, colour) over the tag; verdict: (ok, why)."""
        b = self.boxes(tag, size=0.55, font_size=26, index=False)
        lab_ok = Text("✓" if verdict[0] else "✗", font=SANS, font_size=36,
                      color=GREEN if verdict[0] else RED)
        why = self.caption(verdict[1], size=18)
        return VGroup(b, lab_ok, why), segs

    def s8_regex_match(self):
        self.section("8", "Regular Expressions: Matching Patterns")
        self.concept([
            "A regular expression describes a text pattern.",
            f"{mono('re.fullmatch')} checks whether a <i>whole</i> string fits it.",
            "Write patterns as raw strings " + mono('r"..."') + " so backslashes stay literal.",
        ])

        parts = [("[A-Z]", BLUE, "one capital letter"), ("{2,3}", BLUE, "2 or 3 of them"),
                 ("-", ACCENT, "a literal dash"), (r"\d", GREEN, "one digit"), ("{3}", GREEN, "exactly 3")]

        def pattern_mob(size=54):
            return VGroup(*[Text(p, font=MONO, font_size=size, color=c) for p, c, _ in parts]).arrange(RIGHT, buff=0.06)

        # reading the pattern
        self.visual_slide(notes="Building blocks: character classes such as \\d (digit), \\w (word "
                                "character), \\s (whitespace), [A-Z] (a range); quantifiers *, +, ? and "
                                "{n,m}. Colours: blue for the letter part, amber for the dash, green for "
                                "the digit part. The same colours are used on the tags next.")
        pat = pattern_mob().move_to(UP * 2.0)
        self.play(FadeIn(pat), run_time=0.5)
        expl = VGroup()
        for (p, c, e) in parts:
            expl.add(VGroup(Text(p, font=MONO, font_size=26, color=c), Text(e, font=SANS, font_size=24, color=INK)))
        col = max(r[0].width for r in expl)
        for k, row in enumerate(expl):
            y = pat.get_bottom()[1] - 0.8 - 0.5 * k
            row[0].move_to([-2.4, y, 0], aligned_edge=LEFT)
            row[1].move_to([-2.4 + col + 0.5, y, 0], aligned_edge=LEFT)
        self.play(LaggedStart(*[AnimationGroup(Indicate(m, color=c), FadeIn(r, shift=RIGHT * 0.2))
                                for m, r, (_, c, _) in zip(pat, expl, parts)], lag_ratio=0.4), run_time=2.0)

        # the pattern laid over each tag
        self.visual_slide(notes="fullmatch needs the entire string to fit. Read each tag against the "
                                "colours: where the colours run out or a box turns red, the match fails.")
        pat2 = pattern_mob(40).move_to(UP * 2.75)
        self.play(FadeIn(pat2), run_time=0.3)
        cases = [
            ("TIC-101", [(0, 3, BLUE), (3, 4, ACCENT), (4, 7, GREEN)], (True, "3 capitals, dash, 3 digits")),
            ("PI-20", [(0, 2, BLUE), (2, 3, ACCENT), (3, 5, GREEN), (5, 6, RED)],
             (False, "only 2 digits")),
            ("fic-101", [(0, 3, RED)], (False, "lowercase is not in [A-Z]")),
            ("LAHH-310", [(0, 3, BLUE), (3, 4, RED)], (False, "4 capitals: too many")),
        ]
        rows = VGroup()
        for k, (tag, segs, verdict) in enumerate(cases):
            row, _ = self.regex_row(tag, segs, verdict)
            y = 1.55 - 1.2 * k
            row[0].move_to([-4.6, y, 0], aligned_edge=LEFT)
            row[1].move_to([0.75, y, 0])
            row[2].move_to([1.25, y, 0], aligned_edge=LEFT)
            rows.add(row)
        for (tag, segs, verdict), row in zip(cases, rows):
            b = row[0]
            self.play(FadeIn(b), run_time=0.25)
            anims = []
            for s, e, c in segs:
                if e <= s:  # a dash that was expected
                    continue
                if e > len(tag):  # missing character: a dashed red box after the end
                    ghost = Square(side_length=0.55, stroke_color=RED, stroke_width=3).next_to(b, RIGHT, buff=0.05)
                    ghost.set_stroke(opacity=0.9)
                    q = Text("?", font=MONO, font_size=26, color=RED).move_to(ghost)
                    row.add(ghost, q)
                    anims += [Create(ghost), FadeIn(q)]
                    continue
                anims += self.tint(b, s, e, c, 0.3)
            self.play(*anims, run_time=0.5)
            self.play(FadeIn(row[1], scale=1.3), FadeIn(row[2]), run_time=0.35)

        self.chunk('''
            import re

            pattern = r"[A-Z]{2,3}-\\d{3}"
            print(re.fullmatch(pattern, "TIC-101"))
            print(re.fullmatch(pattern, "PI-20"))
        ''', notes="fullmatch returns a match object when the whole string fits, otherwise None. "
                   "A raw string keeps the backslash in \\d for the re module.")
        self.chunk('''
            for tag in ["TIC-101", "PI-20", "fic-101", "LAHH-310"]:
                ok = re.fullmatch(pattern, tag)    # match or None
                print(f"{tag:<9} {'valid' if ok else 'invalid'}")
        ''', notes="The notebook's loop. None counts as False in an if, so the match object doubles as a "
                   "yes/no answer. Regular expressions are the standard tool for validating tags, dates "
                   "or chemical formulas.")
        self.chunk('''
            for t in ["TI-100", "TIC-1000", "T-100", "PDI-007"]:
                print(t, bool(re.fullmatch(pattern, t)))
        ''', kind="predict", prompt="The pattern is " + mono(r'r"[A-Z]{2,3}-\d{3}"') + ". Which of these match?",
            answer_notes="Answer: TI-100 True; TIC-1000 False (four digits, and fullmatch needs the whole "
                         "string); T-100 False (only one letter); PDI-007 True (leading zeros are digits).")

    # ------------------------------------------------------------ 9
    def log_line(self, s, size=26):
        return Text(s, font=MONO, font_size=size, color=INK)

    def glyph_spans(self, text_mob, s, pattern, group=0):
        """Map regex matches on s to the glyphs of a Text (which has no glyphs for spaces)."""
        idx, gi = [], 0
        for ch in s:
            idx.append(gi if ch != " " else None)
            if ch != " ":
                gi += 1
        out = []
        for m in re.finditer(pattern, s):
            a, b = m.span(group)
            gl = [idx[i] for i in range(a, b) if idx[i] is not None]
            out.append(VGroup(*[text_mob[i] for i in gl]))
        return out

    def s9_regex_extract(self):
        self.section("9", "Regular Expressions: Extracting Data")
        self.concept([
            f"{mono('re.findall')} returns every match in a string.",
            f"{mono('re.sub')} replaces matches;  {mono('re.split')} splits on a pattern.",
            f"Parentheses {mono('( )')} capture groups you can read back.",
        ])
        full = "2026-10-05 08:15 T=350.2K P=5.10bar F=12.5kg/s"

        def line_vis():
            t = self.log_line(full, 24)
            p = self.note("pattern " + mono(r"\d+\.\d+", ACCENT) + "  digits, a point, digits", size=20, color=MUTED)
            return VGroup(p, t).arrange(DOWN, buff=0.25)

        def findall_after(v):
            spans = self.glyph_spans(v[1], full, r"\d+\.\d+")
            return [Create(SurroundingRectangle(sp, color=ACCENT, buff=0.05)) for sp in spans] + \
                   [sp.animate.set_color(GREEN) for sp in spans]

        self.chunk('''
            line = "2026-10-05 08:15 T=350.2K P=5.10bar F=12.5kg/s"
            nums = re.findall(r"\\d+\\.\\d+", line)     # decimal numbers
            print(nums)
        ''', visual=line_vis, after=findall_after,
            notes="findall with no groups returns a list of every matched string. The date and time are "
                  "skipped because they have no decimal point.")

        def cap_vis():
            t = self.log_line(full, 24)
            p = self.note("pattern " + mono("T=", INK) + mono(r"(\d+\.?\d*)", PURPLE) + mono("K", INK)
                          + "   the brackets capture the number", size=20, color=MUTED)
            return VGroup(p, t).arrange(DOWN, buff=0.25)

        def cap_after(v):
            whole = self.glyph_spans(v[1], full, r"T=(\d+\.?\d*)K", 0)[0]
            grp = self.glyph_spans(v[1], full, r"T=(\d+\.?\d*)K", 1)[0]
            return [Create(SurroundingRectangle(whole, color=ACCENT, buff=0.08)), grp.animate.set_color(PURPLE)]

        self.chunk('''
            m = re.search(r"T=(\\d+\\.?\\d*)K", line)
            print(m.group(0), "->", m.group(1))
            print(float(m.group(1)))
        ''', visual=cap_vis, after=cap_after,
            notes="search returns a match object for the first hit, or None, so check before calling "
                  "group. group(0) is the whole match (amber box), group(1) the bracketed part (purple). "
                  "Convert it with float to calculate with it.")

        def sub_vis():
            s = "T =   350   K"
            b = self.boxes(s, size=0.5, font_size=24, index=False)
            p = self.note("pattern " + mono(r"\s+", ACCENT) + "  one or more whitespace characters", size=20,
                          color=MUTED)
            return VGroup(p, b).arrange(DOWN, buff=0.25)

        def sub_after(v):
            s = "T =   350   K"
            anims = []
            for m in re.finditer(r"\s+", s):
                anims.append(Create(self.span(v[1], m.start(), m.end(), ACCENT)))
            return anims

        self.chunk('''
            print(re.sub(r"\\s+", " ", "T =   350   K"))    # squeeze spaces
        ''', visual=sub_vis, after=sub_after,
            notes="re.sub replaces every match. Each amber run of spaces becomes a single space.")

        def split_vis():
            s = "T=350 P=5"
            b = self.boxes(s, size=0.6, font_size=28, index=False)
            p = self.note("pattern " + mono("[ =]", ACCENT) + "  a space or an equals sign", size=20, color=MUTED)
            return VGroup(p, b).arrange(DOWN, buff=0.25)

        def split_after(v):
            return [a for i, ch in enumerate("T=350 P=5") if ch in " =" for a in self.tint(v[1], i, i + 1, ACCENT, 0.5)]

        self.chunk('''
            print(re.split(r"[ =]", "T=350 P=5"))
        ''', visual=split_vis, after=split_after,
            notes="re.split cuts wherever the pattern matches, here at either separator.")

        bug = "T=350.2K P=5.10bar"

        def bug_vis():
            return self.log_line(bug, 30)

        def bug_after(v):
            spans = self.glyph_spans(v, bug, r"\d+")
            return [Create(SurroundingRectangle(sp, color=RED, buff=0.05)) for sp in spans]

        self.chunk('''
            line = "T=350.2K P=5.10bar"
            values = re.findall(r"\\d+", line)
            print(values)
        ''', kind="bug", prompt="This should pull T and P out as two numbers. It runs, but returns the wrong list. Why?",
            visual=bug_vis, after=bug_after,
            answer_notes="Answer: prints ['350', '2', '5', '10']. \\d+ matches runs of digits only, so each "
                         "decimal point splits a number in two (four red boxes).")

        def fix_after(v):
            spans = self.glyph_spans(v, bug, r"\d+\.?\d*")
            return [Create(SurroundingRectangle(sp, color=GREEN, buff=0.05)) for sp in spans]

        self.chunk('''
            values = re.findall(r"\\d+\\.?\\d*", line)   # point optional
            print(values)
        ''', visual=bug_vis, after=fix_after,
            notes="The fix: digits, an optional point, more digits. Two green boxes, two numbers. A "
                  "pattern should be as specific as the data require.")

    # ------------------------------------------------------------ 10
    def s10_lab_log(self):
        self.section("10", "Putting It Together: Cleaning a Lab Log")
        self.concept([
            "Real log files mix comments, blank lines, messy spacing, and units.",
            "<b>Strip</b>, <b>skip</b>, <b>split</b>, and <b>convert</b> each line,",
            "then report with aligned f-strings.",
        ])
        log_lines = ["# batch 17, reactor R-101", "  08:00 , 350.2 K", "08:15,351.9 K", "",
                     "08:30 , 355.0 K"]

        # the pipeline, line by line
        self.visual_slide(notes="This is data cleaning, the unglamorous step that takes most of the time in "
                                "real data science. Grey lines are skipped; for the others the value after "
                                "the comma is kept and the unit dropped.")
        rows = VGroup()
        for k, ln in enumerate(log_lines):
            t = Text(ln if ln else "(blank line)", font=MONO, font_size=26,
                     color=INK if ln else WS, slant="ITALIC" if not ln else "NORMAL")
            t.move_to([LEFT_X + 0.2, 2.4 - 0.75 * k, 0], aligned_edge=LEFT)
            rows.add(t)
        self.play(LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.15), run_time=0.8)
        temps = []
        out = VGroup()
        tl = Text("temps = []", font=MONO, font_size=26, color=BLUE).move_to([LEFT_X + 0.2, -1.6, 0], aligned_edge=LEFT)
        self.play(FadeIn(tl), run_time=0.3)
        for k, (ln, r) in enumerate(zip(log_lines, rows)):
            if not ln.strip() or ln.startswith("#"):
                tag = self.caption("skip", size=20).next_to(r, RIGHT, buff=0.4)
                self.play(r.animate.set_color(WS), FadeIn(tag), run_time=0.4)
                continue
            value = ln.split(",")[1]
            num = value.split()[0]
            spans = self.glyph_spans(r, ln, re.escape(num))
            unit = self.glyph_spans(r, ln, r"K")
            temps.append(float(num))
            self.play(*[sp.animate.set_color(GREEN) for sp in spans], *[u.animate.set_color(WS) for u in unit],
                      run_time=0.4)
            arrow = Text("→ " + num, font=MONO, font_size=26, color=GREEN).next_to(r, RIGHT, buff=0.4)
            self.play(FadeIn(arrow, shift=RIGHT * 0.2), run_time=0.3)
            new_tl = Text(f"temps = {temps}", font=MONO, font_size=26, color=BLUE).move_to(tl, aligned_edge=LEFT)
            self.play(TransformFromCopy(arrow, new_tl), FadeOut(tl), run_time=0.5)
            tl = new_tl
        mean = Text(f"mean = {sum(temps) / len(temps):.1f} K", font=MONO, font_size=28, color=ACCENT)
        mean.next_to(tl, DOWN, buff=0.35, aligned_edge=LEFT)
        self.play(FadeIn(mean), run_time=0.4)

        self.chunk('''
            log = """# batch 17, reactor R-101
              08:00 , 350.2 K
            08:15,351.9 K

            08:30 , 355.0 K"""
            print(len(log.splitlines()), "lines")
        ''', notes="The raw log: a comment, messy spacing, a blank line. splitlines gives five lines.")
        self.chunk('''
            for line in log.splitlines():
                if not line.strip() or line.startswith("#"):
                    continue                        # skip blank/comment
                print(repr(line))
        ''', notes="Step 1: splitlines breaks the text into lines; strip detects blank lines; an if with "
                   "continue (T3) skips blanks and comments. repr shows the messy spacing that is left.")
        self.chunk('''
            value = "  08:00 , 350.2 K".split(",")[1]
            print(repr(value), "->", float(value.split()[0]))
        ''', notes="Step 2 on one line: split at the comma, take the second part, split on whitespace to "
                   "drop the unit, convert with float. split() also gets rid of the stray spaces.")
        self.chunk('''
            temps = []
            for line in log.splitlines():
                if not line.strip() or line.startswith("#"):
                    continue
                value = line.split(",")[1]                # '350.2 K'
                temps.append(float(value.split()[0]))     # drop the unit
            print(temps, f"mean = {sum(temps) / len(temps):.1f} K")
        ''', notes="The whole loop from the notebook. T9 reads the same kind of text from an actual file, "
                   "and pandas then does much of this in one call for well-formed tables.")
        self.chunk('''
            float("----")
        ''', kind="cold", prompt="One line reads " + mono("08:45, ---- K") + " because the sensor dropped out.\n"
                                 "What happens when the loop reaches it, and what would you change?",
            answer_notes="Answer: float('----') raises ValueError and the whole loop stops, losing every later "
                         "reading. Fixes: check the value with a regex before converting, or wrap the "
                         "conversion in try/except and skip bad lines, the first topic of T9.")

    def recap(self):
        self.next_slide(notes="Lab practice: parse a composition string into a dictionary, validate a list of "
                              "instrument tags with a regex, and clean a messy lab log into a formatted "
                              "report. Next lecture: T9, files and exceptions.")
        self.clear_body()
        self.drop_header()
        h = Text("Recap", font=SANS, font_size=44, color=ACCENT, weight="SEMIBOLD")
        q = chr(39)
        pts = VGroup(*[self.note(s, size=24) for s in [
            f"Format specs after the colon ({mono('.2f')}, {mono('.2e')}, {mono('.1%')}, {mono(',')}, "
            f"widths, {mono('< > ^')})",
            "turn numbers into readable reports.",
            f"Strings are immutable: {mono('strip')}, {mono('lower')}, {mono('replace')} return new strings.",
            f"Comparison is by character code, so {mono(q + '10' + q + ' < ' + q + '9' + q)}.",
            f"{mono('split')}, {mono('join')}, {mono('partition')} parse structured text;",
            "regular expressions validate and extract tags and numbers.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
        if pts.width > BODY_W:
            pts.scale_to_fit_width(BODY_W)
        nxt = Text("Next: T9, files and exceptions", font=MONO, font_size=22, color=GREEN)
        VGroup(h, pts, nxt).arrange(DOWN, aligned_edge=LEFT, buff=0.5).move_to(ORIGIN)
        self.play(FadeIn(h), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in pts], lag_ratio=0.2),
                  run_time=1.3)
        self.play(FadeIn(nxt), run_time=0.3)
