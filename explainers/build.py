"""Render a concept explainer in both themes and write the page that picks one.

    python explainers/build.py t9         # one lecture, both themes
    python explainers/build.py            # every lecture in LECTURES
    python explainers/build.py t9 --skip-render   # re-export from an earlier render

Output, next to this file, for each lecture (STEM below):
    <STEM>.html          picks dark or light by the viewer's clock
    <STEM>-dark.html     + <STEM>-dark_assets/ (video clips)
    <STEM>-light.html    + <STEM>-light_assets/

Light is used from 07:00 to 18:59 local time, dark otherwise. The ☀/☾ button
in the corner of each deck switches theme for the rest of the day.
Render intermediates go to explainers/_render/ (gitignored).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# key: (source file, scene class, output stem, page title)
LECTURES = {
    "t8": ("t8_strings_explainer.py", "T8StringsExplainer", "T8_Strings_Processing_explainer",
           "T8 Strings: concept explainer"),
    "t9": ("t9_files_explainer.py", "T9FilesExplainer", "T9_Files_and_Exceptions_explainer",
           "T9 Files and Exceptions: concept explainer"),
    "t10": ("t10_regression_explainer.py", "T10RegressionExplainer", "T10_Linear_Regression_explainer",
            "T10 Data Visualization and Linear Regression: concept explainer"),
    "t15": ("t15_ml_explainer.py", "T15MLExplainer", "T15_Machine_Learning_explainer",
            "T15 Machine Learning: concept explainer"),
    "r2": ("r2_exam_essentials_explainer.py", "R2ExamEssentialsExplainer", "R2_T10_T15_Exam_Essentials_explainer",
           "R2 T10 + T15 Essentials: concept explainer"),
}
LIGHT_FROM, LIGHT_UNTIL = 7, 19  # light theme for hours [7, 19)

TOGGLE = """
<a id="theme-switch" href="#" title="Switch light / dark" style="position:fixed;top:10px;right:14px;z-index:50;
 font:16px/1 sans-serif;padding:6px 9px;border-radius:6px;text-decoration:none;opacity:.55;
 color:{fg};background:{bg};border:1px solid {fg}33">{icon}</a>
<script>
(function () {{
  var a = document.getElementById("theme-switch");
  a.addEventListener("click", function (e) {{
    e.preventDefault();
    try {{ localStorage.setItem("explainer-theme", JSON.stringify(
      {{theme: "{other}", day: new Date().toDateString()}})); }} catch (_) {{}}
    location.href = "{other_file}" + location.hash;
  }});
}})();
</script>
"""

CHOOSER = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>
(function () {{
  var theme = null;
  try {{
    var saved = JSON.parse(localStorage.getItem("explainer-theme") || "null");
    if (saved && saved.day === new Date().toDateString()) theme = saved.theme;
  }} catch (_) {{}}
  var q = new URLSearchParams(location.search).get("theme");
  if (q === "light" || q === "dark") theme = q;
  if (!theme) {{
    var h = new Date().getHours();
    theme = (h >= {light_from} && h < {light_until}) ? "light" : "dark";
  }}
  location.replace("{stem}-" + theme + ".html" + location.hash);
}})();
</script>
</head>
<body style="font-family:sans-serif;padding:2rem">
<p>Opening the concept explainer: <a href="{stem}-light.html">light</a> or <a href="{stem}-dark.html">dark</a>.</p>
</body>
</html>
"""

PALETTE = {"dark": ("#14171f", "#e8eaf0", "☀"), "light": ("#fbfaf7", "#1f2328", "☾")}


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lectures", nargs="*", metavar="LECTURE",
                    help=f"which explainers to build: {', '.join(LECTURES)} (default: all)")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()
    unknown = set(args.lectures) - set(LECTURES)
    if unknown:
        ap.error(f"unknown lecture(s): {', '.join(sorted(unknown))}")
    for key in args.lectures or list(LECTURES):
        build(key, args.skip_render)


def build(key, skip_render):
    source, scene, stem, title = LECTURES[key]
    SOURCE, SCENE, STEM, TITLE = HERE / source, scene, stem, title
    bindir = Path(sys.executable).parent
    manim_slides = shutil.which("manim-slides", path=str(bindir)) or "manim-slides"

    for theme in ("dark", "light"):
        work = HERE / "_render" / key / theme
        work.mkdir(parents=True, exist_ok=True)
        if not skip_render:
            env = dict(os.environ, EXPLAINER_THEME=theme)
            run([manim_slides, "render", str(SOURCE), SCENE], cwd=work, env=env)
        out_html = HERE / f"{STEM}-{theme}.html"
        assets = HERE / f"{STEM}-{theme}_assets"
        if assets.exists():
            shutil.rmtree(assets)  # clip names change on every render
        run([manim_slides, "convert", "--folder", str(work / "slides"), SCENE, str(out_html),
             "-c", "progress=true", "-c", "controls=true", "-c", "slide_number=c/t", "-c", "hash=true",
             "-c", f"title={TITLE}", "-c", f"background_color={PALETTE[theme][0]}"])
        other = "light" if theme == "dark" else "dark"
        bg, fg, icon = PALETTE[theme]
        html = out_html.read_text(encoding="utf-8")
        toggle = TOGGLE.format(fg=fg, bg=bg, icon=icon, other=other, other_file=f"{STEM}-{other}.html")
        html = html.replace("</body>", toggle + "</body>", 1)
        # letterbox colour around the 4:3 video should match the theme
        html = html.replace("</head>", f"<style>html,body,.reveal{{background:{bg} !important}}</style></head>", 1)
        out_html.write_text(html, encoding="utf-8")

    (HERE / f"{STEM}.html").write_text(
        CHOOSER.format(title=TITLE, stem=STEM, light_from=LIGHT_FROM, light_until=LIGHT_UNTIL),
        encoding="utf-8")
    print("done:", HERE / f"{STEM}.html")


if __name__ == "__main__":
    main()
