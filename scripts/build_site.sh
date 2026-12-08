#!/usr/bin/env bash
# Build the course site into _site/.
#
# Each notebook becomes three files: a read page (.html), a reveal.js deck
# (.slides.html) and the raw .ipynb. Converting is the slow part, so results
# are kept in .nbcache/, keyed by a hash of the notebook's path and contents.
# A notebook that has not changed since the last build is copied from the
# cache instead of being converted again. In CI, .nbcache/ is restored and
# saved by actions/cache.
#
# Usage: scripts/build_site.sh            (run from the repository root)
set -euo pipefail

SITE=_site
CACHE=.nbcache
rm -rf "$SITE"
mkdir -p "$SITE" "$CACHE"
: > "$CACHE/.used"
converted=0
reused=0

# convert NOTEBOOK OUT_DIR [read-only]
#   read-only: make only the read page (used for past exam papers)
convert() {
  local nb=$1 out=$2 mode=${3:-full}
  local stem key dir
  stem=$(basename "$nb" .ipynb)
  key=$( { echo "$nb $mode"; cat "$nb"; } | sha256sum | cut -c1-20)
  dir="$CACHE/$key"
  echo "$key" >> "$CACHE/.used"

  if [ -f "$dir/$stem.html" ]; then
    reused=$((reused + 1))
  else
    echo "  converting $nb"
    rm -rf "$dir"; mkdir -p "$dir"
    jupyter nbconvert --log-level=WARN --to html "$nb" --output-dir "$dir" \
      --HTMLExporter.theme=light
    if [ "$mode" = full ]; then
      jupyter nbconvert --log-level=WARN --to slides "$nb" --output-dir "$dir"
    fi
    converted=$((converted + 1))
  fi

  mkdir -p "$out"
  cp "$dir"/* "$out/"
  cp "$nb" "$out/"
}

echo "Live notebooks"
for nb in *.ipynb; do convert "$nb" "$SITE"; done

echo "Fall 2025 archive"
for nb in archive/fall25/*.ipynb; do
  [ -e "$nb" ] && convert "$nb" "$SITE/archive/fall25"
done
for nb in archive/fall25/exams/*.ipynb; do
  [ -e "$nb" ] && convert "$nb" "$SITE/archive/fall25/exams" read-only
done
cp archive/fall25/exams/*.pdf "$SITE/archive/fall25/exams/" 2>/dev/null || true

# Static pages and assets. Every top-level .html page is published, so a new
# page needs no change here.
cp ./*.html favicon.png "$SITE/"
cp -r images assets data "$SITE/"
mkdir -p "$SITE/manim"
cp manim/*.html "$SITE/manim/"
cp -r manim/*_assets "$SITE/manim/"

# Drop cache entries this build did not use, so the cache stays small.
for d in "$CACHE"/*/; do
  [ -d "$d" ] || continue
  grep -qx "$(basename "$d")" "$CACHE/.used" || rm -rf "$d"
done

echo "Done: $converted notebook(s) converted, $reused reused from cache."
