#!/bin/sh
# Renders a ship's final stills and saves its animated .blend and manifest.
#
#   sh tools/render_all.sh <ship> [set|all] [variant]
#
# The sets come from STILLS in ships/<ship>/ship.py (Sarissa has "wide" and "close"); a ship without
# STILLS gets four whole-ship views. Stills go to ships/<ship>/renders (the first variant) or
# ships/<ship>/renders/<variant>. Each pose is a separate Blender run.
HERE="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
SHIP="$1"; WHAT="${2:-all}"; VARIANT="$3"
[ -n "$SHIP" ] || { echo "usage: sh tools/render_all.sh <ship> [set|all] [variant]"; exit 1; }
JOBS="$(python "$HERE/stills.py" "$SHIP" "$WHAT" "$VARIANT" | tr -d '\r')" || exit 1     # Windows Python ends lines with CR LF
[ -n "$JOBS" ] || { echo "nothing to render for set '$WHAT'"; exit 1; }
echo "$JOBS" | while read -r PREFIX DEPLOY SAVE CAMS OUT; do
  EXTRA=""
  [ "$SAVE" = save ] && EXTRA="--animate 120 --save auto"
  sh "$HERE/run.sh" build.py --ship "$SHIP" ${VARIANT:+--variant "$VARIANT"} --earth 1 --plume 1 --res 2560x1440 --samples 256 \
    --deploy "$DEPLOY" --tag "$PREFIX" --cams "$CAMS" --out "$OUT" $EXTRA
done
