#!/bin/bash
# Start a new video from a style's working example (engine + shots + script), so it renders straight away.
#   bash new_video.sh <style> <short-name> [--dir <parent>]     → ~/faceless-shorts/<short-name>/
#   bash new_video.sh --list                                    the styles
set -eu
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
if [ "${1:-}" = "--list" ]; then for d in "$SKILL"/styles/*/; do echo "$(basename "$d")"; done; exit 0; fi
USAGE="usage: new_video.sh <style> <short-name> [--dir <parent>]   (styles: $(ls "$SKILL/styles" | tr '\n' ' '))"
STYLE="${1:?$USAGE}"; NAME="${2:?$USAGE}"; shift 2
PARENT="$HOME/faceless-shorts"
while [ $# -gt 0 ]; do case "$1" in --dir) PARENT="${2:?}"; shift 2 ;; *) echo "unknown option $1" >&2; exit 2 ;; esac; done
SRC="$SKILL/styles/$STYLE/example"
[ -d "$SRC" ] || { echo "no style '$STYLE' ($USAGE)" >&2; exit 2; }
DST="$PARENT/$NAME"
[ -e "$DST" ] && { echo "$DST already exists: pick another name" >&2; exit 2; }
mkdir -p "$PARENT"; cp -R "$SRC" "$DST"; mkdir -p "$DST/renders" "$DST/review"
rm -f "$DST/data/narration.wav" "$DST/data/mix.wav"
# Channel branding: copy config/brand.yaml, assets/brand/* and assets/fonts/* from the repo (or $BRAND_DIR) into
# the project, so build.py can brand the video. Without a brand.yaml the video simply has no channel branding.
BRAND_ROOT="${BRAND_DIR:-$(cd "$SKILL/../../.." && pwd)}"
if [ -f "$BRAND_ROOT/config/brand.yaml" ]; then
  mkdir -p "$DST/brand" "$DST/fonts"
  cp "$BRAND_ROOT/config/brand.yaml" "$DST/brand/"
  [ -d "$BRAND_ROOT/assets/brand" ] && cp "$BRAND_ROOT"/assets/brand/* "$DST/brand/" 2>/dev/null || true
  [ -d "$BRAND_ROOT/assets/fonts" ] && cp "$BRAND_ROOT"/assets/fonts/*.[ot]tf "$DST/fonts/" 2>/dev/null || true
  [ -d "$BRAND_ROOT/assets/doodles" ] && mkdir -p "$DST/brand/doodles" && cp -r "$BRAND_ROOT"/assets/doodles/icons "$BRAND_ROOT"/assets/doodles/emoji "$DST/brand/doodles/" 2>/dev/null || true
  echo "branding: $BRAND_ROOT/config/brand.yaml"
fi
echo "$DST"
echo "style: $STYLE. Read $SKILL/styles/$STYLE/STYLE.md, then rewrite script.json + src/shots.js"
