"""T8 String Processing, as a Manim slide deck (experimental).

Every code cell from T8_Strings_Processing.ipynb is typed onto the screen, then
actually executed while the deck is rendered, and its real output is revealed in
an output panel underneath. Activities pause on the code ("predict first") and
only show the output on the next click.

Render and export (see manim/README.md for setup):

    manim-slides render -qh manim/t8_strings_manim.py T8StringsManim
    manim-slides convert T8StringsManim manim/T8_Strings_Processing_manim.html \
        -c progress=true -c controls=true -c slide_number=true

The frame is 4:3 to match the classroom projector.
"""

from __future__ import annotations

import contextlib
import io
import textwrap
import traceback

from manim import (
    DOWN,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    UL,
    AnimationGroup,
    Arrow,
    Code,
    Create,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    Line,
    MarkupText,
    RoundedRectangle,
    ShowIncreasingSubsets,
    Square,
    SurroundingRectangle,
    Text,
    Transform,
    TransformFromCopy,
    VGroup,
    Write,
    config,
    linear,
)
from manim_slides import Slide

# ---------------------------------------------------------------- frame: 4:3
config.pixel_width = 1280
config.pixel_height = 960
config.frame_rate = 30
config.frame_height = 8.0
config.frame_width = 8.0 * 4 / 3  # 10.667 units

# ---------------------------------------------------------------- palette
BG = "#14171f"
PANEL = "#1d2230"
OUT_BG = "#0b0e14"
BORDER = "#323a4d"
INK = "#e8eaf0"
MUTED = "#8b93a7"
ACCENT = "#f5a524"  # amber, as on the course site
BLUE = "#5ab0ff"
GREEN = "#7ee787"
RED = "#ff7b72"
PURPLE = "#d2a8ff"

SANS = "Inter"
MONO = "DejaVu Sans Mono"

config.background_color = BG

FW = config.frame_width
FH = config.frame_height
LEFT_X = -FW / 2 + 0.45
BODY_W = FW - 0.9


def mono(s: str, color: str = BLUE) -> str:
    """Pango markup for an inline code span."""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<span font_family="{MONO}" foreground="{color}">{s}</span>'


def compact_comments(src: str, gap: int = 3) -> str:
    """Pull trailing comments in to one shared column, just past the longest code line.

    The notebook pads comments out to column 40+; on a 4:3 slide that padding
    forces the whole cell to shrink. Only whitespace before a comment changes.
    """
    import tokenize

    comments = {}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            comments[tok.start[0]] = tok.start[1]
    lines = src.split("\n")
    code_ends = {}
    for ln, col in comments.items():
        code = lines[ln - 1][:col].rstrip()
        if code:  # trailing comment, not a whole-line one
            code_ends[ln] = len(code)
    if not code_ends:
        return src
    width = max(code_ends.values()) + gap
    for ln, end in code_ends.items():
        line = lines[ln - 1]
        lines[ln - 1] = line[:end].ljust(width) + line[comments[ln]:]
    return "\n".join(lines)


def run_cell(src: str, ns: dict) -> tuple[list[str], bool]:
    """Execute a code cell in a shared namespace, like a notebook kernel.

    Returns (output lines, raised?). An exception is reported the way Jupyter
    ends a traceback: 'ErrorType: message'.
    """
    buf = io.StringIO()
    err = False
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(src, "<cell>", "exec"), ns)
        except Exception as exc:  # noqa: BLE001 - shown on screen on purpose
            err = True
            print(traceback.format_exception_only(type(exc), exc)[-1].rstrip())
    lines = buf.getvalue().rstrip("\n").split("\n")
    return lines, err


class T8StringsManim(Slide):
    """T8: Strings, a deeper look. Code is typed, executed, and its output revealed."""

    skip_reversing = True

    # ------------------------------------------------------------ helpers
    def setup(self):
        super().setup()
        self.ns: dict = {}
        self.header = VGroup()
        footer = Text("CHE-226  ·  T8 Strings  ·  Manim edition", font=SANS,
                      font_size=14, color=MUTED)
        footer.to_corner(DOWN + LEFT, buff=0.25)
        self.footer = footer
        self.add(footer)

    def body(self):
        """Everything on screen except the footer and header."""
        keep = {id(self.header), id(self.footer)}
        return [m for m in self.mobjects if id(m) not in keep]

    def clear_body(self, run_time=0.4):
        items = self.body()
        if items:
            self.play(*[FadeOut(m) for m in items], run_time=run_time)

    def set_header(self, number: str, title: str):
        new = VGroup()
        num = Text(number, font=MONO, font_size=20, color=ACCENT, weight="BOLD")
        ttl = Text(title, font=SANS, font_size=22, color=INK, weight="MEDIUM")
        ttl.next_to(num, RIGHT, buff=0.2)
        row = VGroup(num, ttl)
        row.move_to([LEFT_X, FH / 2 - 0.4, 0], aligned_edge=LEFT)
        rule = Line([-FW / 2 + 0.45, 0, 0], [FW / 2 - 0.45, 0, 0], stroke_width=1.5, color=BORDER)
        rule.next_to(row, DOWN, buff=0.15)
        rule.set_x(0)
        new.add(row, rule)
        if len(self.header):
            self.play(FadeOut(self.header, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2), run_time=0.5)
        else:
            self.play(FadeIn(new), run_time=0.5)
        self.header = new

    def body_top(self) -> float:
        return FH / 2 - 0.95

    # ------------------------------------------------------------ slide types
    def section(self, number: str, title: str, notes: str = ""):
        """Full-screen section divider."""
        self.next_slide(notes=notes)
        self.clear_body()
        if len(self.header):
            self.play(FadeOut(self.header), run_time=0.3)
            self.header = VGroup()
        big = Text(number, font=MONO, font_size=96, color=ACCENT, weight="BOLD")
        ttl = Text(title, font=SANS, font_size=40, color=INK, weight="SEMIBOLD")
        if ttl.width > BODY_W:
            ttl.scale_to_fit_width(BODY_W)
        grp = VGroup(big, ttl).arrange(DOWN, buff=0.35)
        self.play(FadeIn(big, shift=DOWN * 0.3), FadeIn(ttl, shift=UP * 0.2), run_time=0.8)
        self._section = (number, title)

    def concept(self, lines: list[str], notes: str = ""):
        """A concept card: short markup lines, then the section header stays."""
        self.next_slide(notes=notes)
        self.clear_body()
        self.set_header(*self._section)
        tag = Text("CONCEPT", font=MONO, font_size=16, color=ACCENT, weight="BOLD")
        paras = VGroup(*[MarkupText(l, font=SANS, font_size=26, color=INK) for l in lines])
        paras.arrange(DOWN, aligned_edge=LEFT, buff=0.28)
        if paras.width > BODY_W:
            paras.scale_to_fit_width(BODY_W)
        grp = VGroup(tag, paras).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        grp.move_to([LEFT_X, self.body_top(), 0], aligned_edge=UL)
        self.play(FadeIn(tag), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in paras],
                                           lag_ratio=0.35), run_time=1.2)
        return grp

    def make_code(self, src: str) -> Code:
        code = Code(
            code_string=src,
            language="python",
            formatter_style="monokai",
            add_line_numbers=False,
            background="window",
            background_config={"fill_color": PANEL, "stroke_color": BORDER, "stroke_width": 1.5,
                               "corner_radius": 0.15},
            paragraph_config={"font": MONO, "font_size": 22, "line_spacing": 0.85},
        )
        max_w = BODY_W
        if code.width > max_w:
            code.scale_to_fit_width(max_w)
        return code

    def type_code(self, code: Code, top: float):
        code.move_to([0, top, 0], aligned_edge=UP)
        self.play(FadeIn(code.background), run_time=0.3)
        for line in code.code_lines:
            n = len(line.submobjects)
            if n == 0:
                continue
            self.play(ShowIncreasingSubsets(line, rate_func=linear),
                      run_time=min(0.25 + 0.025 * n, 1.1))
        self.add(code)

    def output_panel(self, lines: list[str], err: bool, under) -> VGroup:
        rows = VGroup()
        for ln in lines:
            t = Text(ln if ln else " ", font=MONO, font_size=22,
                     color=RED if (err and ln is lines[-1]) else INK)
            rows.add(t)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.16)
        # restore leading spaces Pango drops from the bounding box
        cw = Text("M", font=MONO, font_size=22).width * 1.0
        for t, ln in zip(rows, lines):
            lead = len(ln) - len(ln.lstrip(" "))
            if lead:
                t.shift(RIGHT * lead * cw)
        max_w = BODY_W - 0.6
        if rows.width > max_w:
            rows.scale_to_fit_width(max_w)
        box = RoundedRectangle(corner_radius=0.12, width=BODY_W, height=rows.height + 0.55,
                               fill_color=OUT_BG, fill_opacity=1, stroke_color=RED if err else GREEN,
                               stroke_width=1.5, stroke_opacity=0.7)
        box.next_to(under, DOWN, buff=0.5)
        box.set_x(0)
        rows.move_to(box.get_left() + RIGHT * 0.3, aligned_edge=LEFT)
        rows.set_y(box.get_y())
        label = Text("Out" if not err else "Error", font=MONO, font_size=16,
                     color=RED if err else GREEN, weight="BOLD")
        label.next_to(box, UP, buff=0.08, aligned_edge=LEFT)
        return VGroup(box, label, rows)

    def run_button(self, code: Code) -> VGroup:
        tri = Text("▶  Run", font=MONO, font_size=18, color=BG, weight="BOLD")
        pill = RoundedRectangle(corner_radius=0.15, width=tri.width + 0.4, height=tri.height + 0.25,
                                fill_color=GREEN, fill_opacity=1, stroke_width=0)
        tri.move_to(pill)
        btn = VGroup(pill, tri)
        btn.next_to(code, DOWN, buff=0.12, aligned_edge=RIGHT)
        return btn

    def code_cell(self, src: str, *, kind: str = "demo", prompt: str = "",
                  notes: str = "", answer_notes: str = "", top=None, keep_header=True):
        """Type the code, (pause), run it for real, reveal the output.

        kind: 'demo' runs straight after typing, with one pause before the run;
              'predict' / 'bug' / 'cold' pause on a question so the class answers first.
        """
        src = textwrap.dedent(src).strip("\n")
        lines, err = run_cell(src, self.ns)

        self.next_slide(notes=notes)
        self.clear_body()
        self.set_header(*self._section)
        y = self.body_top() if top is None else top

        if kind != "demo":
            label = {"predict": "ACTIVITY · PREDICT, THEN RUN",
                     "bug": "ACTIVITY · SPOT THE BUG",
                     "cold": "ACTIVITY · COLD CALL"}[kind]
            tag = Text(label, font=MONO, font_size=16, color=ACCENT, weight="BOLD")
            q = MarkupText(prompt, font=SANS, font_size=24, color=INK)
            if q.width > BODY_W:
                q.scale_to_fit_width(BODY_W)
            head = VGroup(tag, q).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
            head.move_to([LEFT_X, y, 0], aligned_edge=UL)
            self.play(FadeIn(head, shift=RIGHT * 0.2), run_time=0.5)
            y = head.get_bottom()[1] - 0.3

        code = self.make_code(compact_comments(src))
        self.type_code(code, y)

        btn = self.run_button(code)
        out = self.output_panel(lines, err, btn)

        if kind != "demo":
            think = Text("Predict the output, then click", font=SANS, font_size=20,
                         color=MUTED, slant="ITALIC")
            think.move_to(out[0])
            self.play(FadeIn(think), FadeIn(btn), run_time=0.4)
            self.next_slide(notes=answer_notes or notes)
            self.play(FadeOut(think), run_time=0.2)
        else:
            self.play(FadeIn(btn), run_time=0.3)
            self.next_slide(notes=notes)

        self.play(Indicate(btn, color=GREEN, scale_factor=1.15), run_time=0.45)
        self.play(Create(out[0]), FadeIn(out[1]), run_time=0.35)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in out[2]], lag_ratio=0.5),
                  run_time=min(0.4 + 0.3 * len(out[2]), 2.0))
        return code, out

    # ------------------------------------------------------------ visuals
    def char_boxes(self, s: str, size=0.62, font_size=30):
        cells = VGroup()
        for i, ch in enumerate(s):
            sq = Square(side_length=size, stroke_color=BORDER, stroke_width=2,
                        fill_color=PANEL, fill_opacity=1)
            t = Text(ch, font=MONO, font_size=font_size, color=INK)
            t.move_to(sq)
            idx = Text(str(i), font=MONO, font_size=16, color=MUTED)
            idx.next_to(sq, DOWN, buff=0.1)
            cells.add(VGroup(sq, t, idx))
        cells.arrange(RIGHT, buff=0.06)
        return cells

    # ------------------------------------------------------------ the deck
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
        ed = Text("Manim edition: watch the code run", font=MONO, font_size=20, color=GREEN)
        grp = VGroup(t8, ttl, sub, ed).arrange(DOWN, buff=0.35).shift(UP * 0.3)
        self.play(FadeIn(t8, shift=DOWN * 0.3), Write(ttl), run_time=1.2)
        self.play(FadeIn(sub), FadeIn(ed, shift=UP * 0.2), run_time=0.6)

        self.next_slide(notes="Learning objective: format numbers into readable reports; clean, "
                              "compare, search, split, and join text; use simple regular expressions "
                              "to validate and extract values from instrument tags and log lines. "
                              "Spans two class meetings.")
        self.clear_body()
        head = Text("Learning objective", font=MONO, font_size=18, color=ACCENT, weight="BOLD")
        body = VGroup(*[MarkupText(s, font=SANS, font_size=26, color=INK) for s in [
            "Format numbers into readable engineering reports.",
            "Clean, compare, search, split, and join text.",
            "Use simple regular expressions to validate instrument",
            "tags and extract values from log lines.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        how = VGroup(*[MarkupText(s, font=SANS, font_size=22, color=MUTED) for s in [
            "How this deck works: each code cell is typed, then <b>run for real</b>.",
            "On activities, the output stays hidden until you have predicted it.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        grp = VGroup(head, body, how).arrange(DOWN, aligned_edge=LEFT, buff=0.45)
        grp.move_to(ORIGIN)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(b, shift=RIGHT * 0.2) for b in body],
                                            lag_ratio=0.3), run_time=1.2)
        self.play(FadeIn(how), run_time=0.5)

        self.agenda("Agenda: This Class", [
            "1.  Formatting numbers in f-strings",
            "2.  Field widths, alignment, and the format method",
            "3.  Stripping whitespace and changing case",
            "4.  Comparing strings",
            "5.  Searching for substrings",
        ])

    def agenda(self, title, items, notes=""):
        self.next_slide(notes=notes)
        self.clear_body()
        if len(self.header):
            self.play(FadeOut(self.header), run_time=0.3)
            self.header = VGroup()
        h = Text(title, font=SANS, font_size=36, color=INK, weight="SEMIBOLD")
        rows = VGroup(*[Text(i, font=SANS, font_size=26, color=INK) for i in items])
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        for r, i in zip(rows, items):
            r[:len(i.split()[0])].set_color(ACCENT)
        grp = VGroup(h, rows).arrange(DOWN, aligned_edge=LEFT, buff=0.55).move_to(ORIGIN)
        self.play(FadeIn(h), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows],
                                         lag_ratio=0.2), run_time=1.3)

    # ---- 1
    def s1_format_numbers(self):
        self.section("1", "Formatting Numbers in f-strings")
        self.concept([
            f"After the colon in {mono('{value:spec}')}, a presentation type",
            "controls how a number looks:",
            f"   {mono('f', ACCENT)} fixed-point    {mono('e', ACCENT)} scientific    "
            f"{mono('%', ACCENT)} percent    {mono('d', ACCENT)} integer",
            f"   {mono(',', ACCENT)} thousands separator     {mono('+', ACCENT)} always show the sign",
        ])

        # visual: anatomy of a format spec
        self.next_slide(notes="Anatomy of one spec. Order in the mini-language: fill and alignment, "
                              "sign, width, grouping, precision, type.")
        self.clear_body()
        self.set_header(*self._section)
        spec = Text("{Q:,.1f}", font=MONO, font_size=96, color=INK,
                    t2c={"[0:1]": MUTED, "[2:3]": MUTED, "[7:8]": MUTED, "[3:4]": ACCENT,
                         "[4:6]": BLUE, "[6:7]": GREEN})
        spec.move_to(UP * 1.5)
        # glyphs: { Q : , . 1 f }
        self.play(FadeIn(spec, shift=DOWN * 0.2), run_time=0.6)
        labels = [
            (spec[1], "value", INK, -3.3),
            (spec[3], "thousands", ACCENT, -1.1),
            (spec[4:6], "1 decimal", BLUE, 1.1),
            (spec[6], "fixed-point", GREEN, 3.3),
        ]
        anns = VGroup()
        for target, txt, col, x in labels:
            lab = Text(txt, font=SANS, font_size=24, color=col).move_to([x, -0.1, 0])
            ar = Arrow(lab.get_top(), target.get_bottom(), buff=0.12, stroke_width=3, color=col,
                       max_tip_length_to_length_ratio=0.12)
            anns.add(VGroup(lab, ar))
        self.play(LaggedStart(*[FadeIn(a) for a in anns], lag_ratio=0.3), run_time=1.3)
        raw = Text("Q = 1234567.891", font=MONO, font_size=34, color=MUTED).move_to(DOWN * 1.4)
        res = Text("1,234,567.9", font=MONO, font_size=48, color=GREEN).move_to(DOWN * 2.6)
        self.play(FadeIn(raw), run_time=0.4)
        self.play(TransformFromCopy(raw, res), run_time=1.0)

        self.code_cell('''
            k = 0.000197          # rate constant, 1/s
            Q = 1234567.891       # heat duty, W
            x = 0.4375            # conversion
            n = 7                 # number of trays

            print(f"{k:.2e}  {Q:,.1f}  {x:.1%}  {n:d}  {n:+d}")
        ''', notes="The format spec mini-language is: fill and alignment, sign, width, grouping, "
                   "precision, then type. .2e is the right choice for very small or very large "
                   "engineering values such as rate constants; .1% multiplies by 100 and adds the "
                   "percent sign; , inserts thousands separators; + forces a sign even for positive "
                   "numbers, useful for deviations from a setpoint. d works only on integers and "
                   "raises ValueError for a float. These are formatting choices only; the stored "
                   "value is unchanged.")

        self.code_cell('''
            print(f"{0.00321:.1e} | {0.875:.0%} | {-2.5:+.1f} | {1500000:,}")
        ''', kind="predict", prompt="What does each field print?",
            answer_notes="Answer: 3.2e-03 | 88% | -2.5 | 1,500,000. 0.875 as .0% is 87.5 percent, "
                         "rounded to 88; the + spec keeps the existing minus sign; a plain comma spec "
                         "groups an integer's digits.")

    # ---- 2
    def s2_widths(self):
        self.section("2", "Field Widths, Alignment, and the format Method")
        self.concept([
            "A width reserves that many characters.",
            f"{mono('<', ACCENT)} left    {mono('>', ACCENT)} right    {mono('^', ACCENT)} center   "
            "(a fill character goes before it)",
            f"The older {mono('str.format')} method fills {mono('{}')} placeholders",
            "by position or by name.",
        ])
        self.code_cell('''
            streams = [("Feed", 350.0, 5.0), ("Product", 412.3, 1.2)]

            print(f"{'Stream':<10}{'T (K)':>8}{'P (bar)':>9}")
            for name, T, P in streams:
                print(f"{name:<10}{T:>8.1f}{P:>9.2f}")
            print(f"{'END':-^27}")                          # centered, '-' fill

            print("{} at {:.1f} K".format("Feed", 350.0))    # format method
        ''', notes="Fixed widths turn a column of printed numbers into a readable stream table; this "
                   "is the same report T5 built, now with aligned columns. str.format predates "
                   "f-strings and still appears in older code; placeholders can be numbered ({0}, "
                   "{1}) or named ({name}), and the same format specs work after the colon. + joins "
                   "strings and * repeats them.")
        self.code_cell('''
            print("{1} before {0}".format("A", "B"))
            print(f"[{'CO2':>6}]")
            print("=" * 3 + "ab" * 2)
        ''', kind="predict", prompt="What does each line print? Count the characters.",
            answer_notes="Answer: B before A (placeholders by position); [   CO2] (three spaces, then "
                         "CO2 right-aligned in 6); ===abab.")

    # ---- 3
    def s3_strip_case(self):
        self.section("3", "Stripping Whitespace and Changing Case")
        self.concept([
            f"{mono('strip')}, {mono('lstrip')}, {mono('rstrip')} remove surrounding whitespace.",
            f"{mono('lower')}, {mono('upper')}, {mono('capitalize')}, {mono('title')} change case.",
            "Strings are <b>immutable</b>: each method returns a <i>new</i> string.",
        ])
        self.code_cell('''
            raw = "  Ethanol \\n"             # as typed or read from a file
            name = raw.strip()               # remove spaces and the newline
            print(repr(raw), repr(name))
            print(name.lower(), name.upper())
            print("heat exchanger e-101".title())
            print("xylene".capitalize())
        ''', notes="Text from a keyboard, a file, or an instrument usually carries stray spaces, tabs, "
                   "and a trailing newline. repr shows those invisible characters, the fastest way to "
                   "debug a comparison that should match but does not. Normalizing case before "
                   "comparing is standard practice for user input.")
        self.code_cell('''
            component = " Water"
            component.strip()
            component.lower()
            if component == "water":
                print("Found water")
            else:
                print("Not found:", repr(component))
        ''', kind="bug", prompt="The user typed " + mono('" Water"') + ". This should print "
                                + mono("Found water") + ", but it does not. Why?",
            answer_notes="Answer: prints Not found: ' Water'. strip and lower return new strings, and "
                         "the results are discarded, so component is unchanged. Fix: component = "
                         "component.strip().lower().")
        # show the fix running too
        self.code_cell('''
            component = " Water"
            component = component.strip().lower()     # the fix: keep the result
            if component == "water":
                print("Found water")
            else:
                print("Not found:", repr(component))
        ''', notes="The fix, run for real. Chaining the calls on one line is idiomatic.")

    # ---- 4
    def s4_compare(self):
        self.section("4", "Comparing Strings")
        self.concept([
            f"{mono('==')} compares strings exactly, case included.",
            f"{mono('<')} and {mono('>')} compare character by character,",
            "using Unicode code points:",
            f"uppercase ({mono('65-90', ACCENT)}) sorts before lowercase ({mono('97-122', ACCENT)}).",
        ])
        self.code_cell('''
            print("water" == "Water")              # case matters
            print(ord("A"), ord("Z"), ord("a"))    # Unicode code points
            print("Benzene" < "Toluene")           # 'B' (66) < 'T' (84)
            print(sorted(["toluene", "Xylene", "benzene"]))
            print(sorted(["toluene", "Xylene", "benzene"], key=str.lower))
        ''', notes="String comparison is lexicographic: compare the first characters; if equal, "
                   "compare the second, and so on. Every uppercase letter comes before every "
                   "lowercase letter, which is why mixed-case sorting looks wrong until you pass "
                   "key=str.lower.")
        self.code_cell('''
            print("Z" < "a")
            print("10" < "9")
            print("R-10" < "R-9")
        ''', kind="predict", prompt="True or False for each?",
            answer_notes="Answer: True, True, True. 'Z' is 90 and 'a' is 97. '10' < '9' because '1' "
                         "(49) is less than '9' (57). So tag R-10 sorts before R-9; convert the number "
                         "part with int() before sorting, or zero-pad the tags (R-09).")

        # visual: why "R-10" < "R-9"
        self.next_slide(notes="Walk through the comparison character by character. The first "
                              "difference decides; the comparison never looks at the 0.")
        self.clear_body()
        a = self.char_boxes("R-10").move_to(UP * 1.4)
        b = self.char_boxes("R-9")
        b.next_to(a, DOWN, buff=0.7, aligned_edge=LEFT)
        la = Text('"R-10"', font=MONO, font_size=24, color=MUTED).next_to(a, LEFT, buff=0.4)
        lb = Text('"R-9"', font=MONO, font_size=24, color=MUTED).next_to(b, LEFT, buff=0.4)
        VGroup(a, b, la, lb).set_x(0)
        self.play(FadeIn(a), FadeIn(b), FadeIn(la), FadeIn(lb), run_time=0.6)
        for i in range(2):
            self.play(Indicate(a[i][0], color=GREEN), Indicate(b[i][0], color=GREEN), run_time=0.5)
        hi_a = SurroundingRectangle(a[2], color=ACCENT, buff=0.04)
        hi_b = SurroundingRectangle(b[2], color=ACCENT, buff=0.04)
        ca = Text("ord('1') = 49", font=MONO, font_size=24, color=ACCENT)
        cb = Text("ord('9') = 57", font=MONO, font_size=24, color=ACCENT)
        ca.next_to(a, RIGHT, buff=0.4)
        cb.next_to(b, RIGHT, buff=0.4).align_to(ca, LEFT)
        self.play(Create(hi_a), Create(hi_b), FadeIn(ca), FadeIn(cb), run_time=0.8)
        verdict = MarkupText("49 &lt; 57, so " + mono('"R-10" < "R-9"', GREEN) + " is True",
                             font=SANS, font_size=28, color=INK).move_to(DOWN * 1.6)
        fix = MarkupText(f"Fix: sort by {mono('int(tag[2:])')} or zero-pad ({mono('R-09')})",
                         font=SANS, font_size=24, color=MUTED).next_to(verdict, DOWN, buff=0.35)
        self.play(Write(verdict), run_time=0.8)
        self.play(FadeIn(fix), run_time=0.4)

    # ---- 5
    def s5_search(self):
        self.section("5", "Searching for Substrings")
        self.concept([
            f"{mono('in')} tests for a substring.",
            f"{mono('count')}, {mono('find')}, {mono('index')} locate it:",
            f"   {mono('find')} returns {mono('-1', ACCENT)} if missing, {mono('index')} raises an error.",
            f"{mono('startswith')} and {mono('endswith')} check the ends.",
        ])

        # visual: index boxes for the tag
        self.next_slide(notes="ISA tags: the first letters encode what is measured and what the "
                              "device does (T temperature, I indicate, C control). Positions are "
                              "zero-based, exactly like list indices, and slicing works on strings.")
        self.clear_body()
        self.set_header(*self._section)
        lab = MarkupText(f'tag = {mono(chr(34) + "TIC-101A" + chr(34), GREEN)}   '
                         f'<span foreground="{MUTED}"># temperature controller</span>',
                         font=SANS, font_size=26, color=INK).move_to(UP * 2.3)
        boxes = self.char_boxes("TIC-101A", size=0.85, font_size=38).move_to(UP * 0.7)
        self.play(FadeIn(lab), LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in boxes],
                                           lag_ratio=0.08), run_time=1.0)
        q1 = Text('tag.find("-")  ->  3', font=MONO, font_size=28, color=INK).move_to(DOWN * 1.0)
        ar = Arrow(boxes[3].get_bottom() + DOWN * 0.45, boxes[3].get_bottom() + DOWN * 0.05,
                   color=ACCENT, buff=0)
        self.play(FadeIn(q1), boxes[3][0].animate.set_stroke(ACCENT, 4), Create(ar), run_time=0.8)
        q2 = Text('tag[4:7]  ->  "101"', font=MONO, font_size=28, color=INK).next_to(q1, DOWN, buff=0.4)
        hi = SurroundingRectangle(VGroup(*boxes[4:7]), color=GREEN, buff=0.06)
        self.play(FadeIn(q2), Create(hi), run_time=0.8)
        q3 = Text('tag.find("X")  ->  -1', font=MONO, font_size=28, color=INK).next_to(q2, DOWN, buff=0.4)
        self.play(FadeIn(q3), run_time=0.5)

        self.code_cell('''
            tag = "TIC-101A"                        # temperature controller

            print("IC" in tag)                      # substring test
            print(tag.count("1"))                   # non-overlapping occurrences
            print(tag.find("-"), tag.find("X"))     # position, or -1
            print(tag.rfind("1"))                   # search from the right
            print(tag.startswith("T"), tag.endswith(("A", "B")))
        ''', notes="find is safe inside an if; index is right when a missing substring really is an "
                   "error. Both accept optional start and end positions. startswith and endswith "
                   "accept a tuple of options, as in the last line.")
        self.code_cell('''
            print(tag.find("1"), tag.index("C"), tag[4:7])
            print(tag.lower().startswith("tic"), tag.count("I"))
        ''', kind="predict", prompt="Using " + mono('tag = "TIC-101A"') + ", what does each call return?",
            answer_notes="Answer: 4 2 101, then True 1. find returns the first match at index 4; C is "
                         "at index 2; the slice 4:7 is the loop number. After lower(), the tag starts "
                         "with 'tic'.")

    def class_break(self):
        self.next_slide(notes="Class break. Covered so far: number formatting, field widths and "
                              "alignment, stripping and case, comparing strings, searching.")
        self.clear_body()
        if len(self.header):
            self.play(FadeOut(self.header), run_time=0.3)
            self.header = VGroup()
        h = Text("Class Break", font=SANS, font_size=54, color=ACCENT, weight="SEMIBOLD")
        s = Text("Covered: formatting, widths and alignment, strip and case,\ncomparing, searching",
                 font=SANS, font_size=24, color=MUTED, line_spacing=1.2)
        VGroup(h, s).arrange(DOWN, buff=0.5)
        self.play(Write(h), FadeIn(s), run_time=1.0)
        self.agenda("Agenda: Next Class", [
            "6.   Replacing, splitting, and joining",
            "7.   partition, splitlines, and character tests",
            "8.   Regular expressions: matching patterns",
            "9.   Regular expressions: extracting data",
            "10. Putting it together: cleaning a lab log",
        ])

    # ---- 6
    def s6_split_join(self):
        self.section("6", "Replacing, Splitting, and Joining")
        self.concept([
            f"{mono('replace')} swaps every occurrence of a substring.",
            f"{mono('split')} breaks a string into a list at a separator.",
            f"{mono('join')} glues a list of strings back together.",
            f'<span foreground="{MUTED}" size="small">Ties to T-03.01.02 Composition Measures (KA-03)</span>',
        ])

        # visual: composition string to dict
        self.next_slide(notes="Parsing text into numbers is the everyday use: split on the field "
                              "separator, split each field on the key-value separator, convert with "
                              "float, store in a dictionary (T6).")
        self.clear_body()
        self.set_header(*self._section)
        src = Text('"H2O:0.70, EtOH:0.25, MeOH:0.05"', font=MONO, font_size=28, color=GREEN)
        src.move_to(UP * 2.2)
        self.play(FadeIn(src), run_time=0.5)
        step1 = Text('.replace(" ", "").split(",")', font=MONO, font_size=22, color=MUTED)
        step1.next_to(src, DOWN, buff=0.35)
        parts = VGroup(*[Text(f"'{p}'", font=MONO, font_size=28, color=INK)
                         for p in ["H2O:0.70", "EtOH:0.25", "MeOH:0.05"]]).arrange(RIGHT, buff=0.5)
        parts.next_to(step1, DOWN, buff=0.4)
        self.play(FadeIn(step1), run_time=0.4)
        self.play(TransformFromCopy(src, parts), run_time=1.0)
        step2 = Text('name, frac = p.split(":")   ->   float(frac)', font=MONO, font_size=22, color=MUTED)
        step2.next_to(parts, DOWN, buff=0.45)
        d = Text("{'H2O': 0.7, 'EtOH': 0.25, 'MeOH': 0.05}", font=MONO, font_size=28, color=ACCENT)
        d.next_to(step2, DOWN, buff=0.4)
        self.play(FadeIn(step2), run_time=0.4)
        self.play(TransformFromCopy(parts, d), run_time=1.0)
        note = Text("text  ->  numbers you can calculate with", font=SANS, font_size=22, color=MUTED)
        note.next_to(d, DOWN, buff=0.5)
        self.play(FadeIn(note), run_time=0.4)

        self.code_cell('''
            line = "H2O:0.70, EtOH:0.25, MeOH:0.05"     # composition as text

            parts = line.replace(" ", "").split(",")   # ['H2O:0.70', ...]
            comp = {}
            for p in parts:
                name, frac = p.split(":")
                comp[name] = float(frac)               # text to number
            print(comp)
            print(" + ".join(comp))                    # join the keys
        ''', notes="split() with no argument splits on any run of whitespace and drops empty strings; "
                   "split(',') splits on every comma, keeping empty fields. maxsplit limits the number "
                   "of splits. join is called on the separator, not the list, and every item must "
                   "already be a string; ', '.join(map(str, numbers)) handles numbers.")
        self.code_cell('''
            print("350,,352".split(","))
            print("  350   352 ".split())
            print("a:b:c".split(":", 1))
        ''', kind="predict", prompt=f"What does each {mono('split')} return?",
            answer_notes="Answer: ['350', '', '352'] (an explicit separator keeps the empty field, a "
                         "missing reading); ['350', '352'] (whitespace splitting collapses runs and "
                         "trims); ['a', 'b:c'] (maxsplit of 1).")

    # ---- 7
    def s7_partition(self):
        self.section("7", "partition, splitlines, and Character Tests")
        self.concept([
            f"{mono('partition')} splits once into (before, separator, after).",
            f"{mono('splitlines')} splits multi-line text into lines.",
            f"{mono('isdigit')}, {mono('isalpha')}, ... test what characters a string holds.",
        ])
        self.code_cell('''
            reading = "T=350.2"
            key, sep, value = reading.partition("=")   # always 3 parts
            print(key, value)

            block = "FIC-101\\nTIC-205\\nLIC-310"
            print(block.splitlines())

            print("101".isdigit(), "TIC".isalpha(), "TIC101".isalnum())
        ''', notes="partition always returns exactly three parts, so unpacking never fails even when "
                   "the separator is missing. rpartition splits at the last occurrence (file "
                   "extensions). splitlines handles \\n and \\r\\n, so it is safer than split('\\n'). "
                   "These tests look at characters, not at whether a string could be a number.")
        self.code_cell('''
            print("350".isdigit(), "350.2".isdigit(), "-5".isdigit())
        ''', kind="predict", prompt=f"Would each of these pass an {mono('isdigit()')} check?",
            answer_notes="Answer: True False False. The decimal point and the minus sign are not "
                         "digits, so isdigit is a poor test for numeric input. The robust way is to "
                         "try float(text) and catch ValueError, which T9 covers.")

    # ---- 8
    def s8_regex_match(self):
        self.section("8", "Regular Expressions: Matching Patterns")
        self.concept([
            "A regular expression describes a text pattern.",
            f"{mono('re.fullmatch')} checks whether a <i>whole</i> string fits it.",
            "Write patterns as raw strings " + mono('r"..."') + " so backslashes stay literal.",
        ])

        # visual: reading the pattern
        self.next_slide(notes="Building blocks: character classes such as \\d (digit), \\w, \\s, "
                              "[A-Z]; quantifiers *, +, ?, {n,m}. fullmatch requires the entire "
                              "string to match; re.search finds a match anywhere.")
        self.clear_body()
        self.set_header(*self._section)
        parts = [("[A-Z]", BLUE, "one capital letter"), ("{2,3}", ACCENT, "2 or 3 of them"),
                 ("-", INK, "a literal dash"), (r"\d", GREEN, "one digit"), ("{3}", PURPLE, "exactly 3")]
        pat = VGroup(*[Text(p, font=MONO, font_size=54, color=c) for p, c, _ in parts])
        pat.arrange(RIGHT, buff=0.08).move_to(UP * 1.8)
        self.play(Write(pat), run_time=0.8)
        expl = VGroup()
        for (p, c, e), m in zip(parts, pat):
            row = VGroup(Text(p, font=MONO, font_size=26, color=c),
                         Text(e, font=SANS, font_size=24, color=INK)).arrange(RIGHT, buff=0.4)
            expl.add(row)
        col = max(r[0].width for r in expl)
        y0 = pat.get_bottom()[1] - 0.8
        for k, row in enumerate(expl):
            y = y0 - 0.5 * k
            row[0].move_to([-2.4, y, 0], aligned_edge=LEFT)
            row[1].move_to([-2.4 + col + 0.5, y, 0], aligned_edge=LEFT)
        self.play(LaggedStart(*[AnimationGroup(Indicate(m, color=c), FadeIn(r, shift=RIGHT * 0.2))
                                for m, r, (_, c, _) in zip(pat, expl, parts)], lag_ratio=0.5),
                  run_time=2.5)
        ex = MarkupText(f"matches {mono('TIC-101', GREEN)}   but not {mono('fic-101', RED)} "
                        f"or {mono('PI-20', RED)}", font=SANS, font_size=24, color=INK)
        ex.next_to(expl, DOWN, buff=0.5).set_x(0)
        self.play(FadeIn(ex), run_time=0.5)

        self.code_cell('''
            import re

            pattern = r"[A-Z]{2,3}-\\d{3}"      # 2-3 capitals, '-', 3 digits
            for tag in ["TIC-101", "PI-20", "fic-101", "LAHH-310"]:
                ok = re.fullmatch(pattern, tag)  # a match object, or None
                print(f"{tag:<9} {'valid' if ok else 'invalid'}")
        ''', notes="A raw string tells Python not to treat backslashes as escape sequences, so r'\\d' "
                   "reaches the re module intact. LAHH-310 fails because it has four letters. "
                   "Regular expressions are the standard tool for validating formatted input such as "
                   "tag numbers, dates, or chemical formulas.")
        self.code_cell('''
            for t in ["TI-100", "TIC-1000", "T-100", "PDI-007"]:
                print(t, bool(re.fullmatch(pattern, t)))
        ''', kind="predict", prompt="The pattern is " + mono(r'r"[A-Z]{2,3}-\d{3}"') + ". Which of these match?",
            answer_notes="Answer: TI-100 True; TIC-1000 False (four digits, and fullmatch needs the "
                         "whole string); T-100 False (only one letter); PDI-007 True (leading zeros "
                         "are still digits).")

    # ---- 9
    def s9_regex_extract(self):
        self.section("9", "Regular Expressions: Extracting Data")
        self.concept([
            f"{mono('re.findall')} returns every match in a string.",
            f"{mono('re.sub')} replaces matches;  {mono('re.split')} splits on a pattern.",
            f"Parentheses {mono('( )')} capture groups you can read back.",
        ])

        # visual: matches highlighted in the log line
        self.next_slide(notes="findall with no groups returns a list of matched strings; with one "
                              "group it returns just the captured parts.")
        self.clear_body()
        self.set_header(*self._section)
        line_s = "2026-10-05 08:15 T=350.2K P=5.10bar F=12.5kg/s"
        line = Text(line_s, font=MONO, font_size=26, color=INK).move_to(UP * 1.6)
        pat = MarkupText("pattern  " + mono(r'\d+\.\d+', ACCENT) + "   digits, a point, digits",
                         font=SANS, font_size=24, color=MUTED).move_to(UP * 2.5)
        self.play(FadeIn(line), FadeIn(pat), run_time=0.6)
        import re as _re
        # map string positions to glyphs (Text drops spaces)
        glyph_idx, gi = [], 0
        for ch in line_s:
            glyph_idx.append(gi if ch != " " else None)
            if ch != " ":
                gi += 1
        boxes, found = VGroup(), VGroup()
        for m in _re.finditer(r"\d+\.\d+", line_s):
            gl = [glyph_idx[i] for i in range(m.start(), m.end()) if glyph_idx[i] is not None]
            seg = VGroup(*[line[i] for i in gl])
            boxes.add(SurroundingRectangle(seg, color=ACCENT, buff=0.05))
            found.add(Text(f"'{m.group()}'", font=MONO, font_size=30, color=GREEN))
        found.arrange(RIGHT, buff=0.6).move_to(DOWN * 0.2)
        self.play(LaggedStart(*[Create(b) for b in boxes], lag_ratio=0.4), run_time=1.2)
        self.play(*[TransformFromCopy(b, f) for b, f in zip(boxes, found)], run_time=1.0)
        cap = MarkupText("capture one value:  " + mono(r'T=(\d+\.?\d*)K', ACCENT) + "   "
                         f"→  group(1) = {mono('350.2', GREEN)}", font=SANS, font_size=24, color=INK)
        cap.move_to(DOWN * 1.6)
        self.play(FadeIn(cap), Indicate(boxes[0], color=GREEN), run_time=0.8)

        self.code_cell('''
            line = "2026-10-05 08:15 T=350.2K P=5.10bar F=12.5kg/s"

            nums = re.findall(r"\\d+\\.\\d+", line)          # decimal numbers
            print(nums)
            m = re.search(r"T=(\\d+\\.?\\d*)K", line)        # capture group 1
            print(float(m.group(1)))
            print(re.sub(r"\\s+", " ", "T =   350   K"))    # squeeze spaces
            print(re.split(r"[ =]", "T=350 P=5"))
        ''', notes="search returns a match object for the first hit, or None, so check before calling "
                   "group. group(0) is the whole match and group(1) the first parenthesized part. "
                   "flags=re.I makes a pattern case-insensitive; ^ and $ anchor a match. A pattern "
                   "should be as specific as the data require.")
        self.code_cell('''
            line = "T=350.2K P=5.10bar"
            values = re.findall(r"\\d+", line)
            print(values)
        ''', kind="bug", prompt="This should pull T and P out as two numbers. "
                                "It runs, but returns the wrong list. Why?",
            answer_notes="Answer: prints ['350', '2', '5', '10']. \\d+ matches runs of digits only, so "
                         "each decimal point splits a number in two. Fix: r'\\d+\\.?\\d*'.")
        self.code_cell('''
            line = "T=350.2K P=5.10bar"
            values = re.findall(r"\\d+\\.?\\d*", line)   # the fix
            print(values)
        ''', notes="The fix, run for real: digits, an optional point, more digits.")

    # ---- 10
    def s10_lab_log(self):
        self.section("10", "Putting It Together: Cleaning a Lab Log")
        self.concept([
            "Real log files mix comments, blank lines, messy spacing, and units.",
            "<b>Strip</b>, <b>skip</b>, <b>split</b>, and <b>convert</b> each line,",
            "then report with aligned f-strings.",
        ])
        self.code_cell('''
            log = """# batch 17, reactor R-101
              08:00 , 350.2 K
            08:15,351.9 K

            08:30 , 355.0 K"""
            temps = []
            for line in log.splitlines():
                if not line.strip() or line.startswith("#"):
                    continue                                # skip blank/comment
                value = line.split(",")[1]                  # '350.2 K'
                temps.append(float(value.split()[0]))       # drop the unit
            print(temps, f"mean = {sum(temps) / len(temps):.1f} K")
        ''', notes="splitlines breaks the text into lines, strip detects blank lines, an if with "
                   "continue (T3) skips blank lines and comments, split separates time from value and "
                   "value from unit, and float converts. This is data cleaning, the unglamorous step "
                   "that takes most of the time in real data science. T9 reads the same kind of text "
                   "from an actual file.")
        self.code_cell('''
            float("----")
        ''', kind="cold", prompt=f"One line reads {mono('08:45, ---- K')} because the sensor dropped out.\n"
                                 "What happens when the loop reaches it, and what would you change?",
            answer_notes="Answer: float('----') raises ValueError and the whole loop stops, losing "
                         "every later reading. Fixes: check the value with a regex before converting, "
                         "or wrap the conversion in try/except and skip bad lines, the first topic of T9.")

    def recap(self):
        self.next_slide(notes="Lab practice: parse a composition string into a dictionary, validate a "
                              "list of instrument tags with a regex, and clean a messy lab log into a "
                              "formatted report. Next lecture: T9, files and exceptions.")
        self.clear_body()
        if len(self.header):
            self.play(FadeOut(self.header), run_time=0.3)
            self.header = VGroup()
        h = Text("Recap", font=SANS, font_size=44, color=ACCENT, weight="SEMIBOLD")
        pts = VGroup(*[MarkupText(s, font=SANS, font_size=24, color=INK) for s in [
            f"Format specs after the colon ({mono('.2f')}, {mono('.2e')}, {mono('.1%')}, {mono(',')}, "
            f"widths, {mono('< > ^')})",
            "turn numbers into readable reports.",
            f"Strings are immutable: {mono('strip')}, {mono('lower')}, {mono('replace')} return new strings.",
            f"Comparison is by character code, so {mono(chr(39) + '10' + chr(39) + ' < ' + chr(39) + '9' + chr(39))}.",
            f"{mono('split')}, {mono('join')}, {mono('partition')} parse structured text;",
            "regular expressions validate and extract tags and numbers.",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
        if pts.width > BODY_W:
            pts.scale_to_fit_width(BODY_W)
        nxt = Text("Next: T9, files and exceptions", font=MONO, font_size=22, color=GREEN)
        VGroup(h, pts, nxt).arrange(DOWN, aligned_edge=LEFT, buff=0.5).move_to(ORIGIN)
        self.play(FadeIn(h), LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in pts],
                                         lag_ratio=0.2), run_time=1.6)
        self.play(FadeIn(nxt), run_time=0.4)
