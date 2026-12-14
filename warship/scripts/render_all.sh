#!/bin/sh
# Final stills + the animated .blend. Run from the warship folder: sh scripts/render_all.sh
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(cd "$HERE/.." && pwd -W 2>/dev/null || (cd "$HERE/.." && pwd))/renders"
COMMON="--earth 1 --plume 1 --res 2560x1440 --samples 256 --out $OUT"
sh "$HERE/run.sh" build.py $COMMON --deploy 1 --tag cruise --cams hero_front,hero_rear,side,top,turret,weapons,engine,power,radiators \
   --animate 120 --save "$OUT/../sarissa_acs.blend"
sh "$HERE/run.sh" build.py $COMMON --deploy 0 --tag combat --cams combat,nose_on,hero_front,spine
sh "$HERE/run.sh" build.py $COMMON --deploy 0.45 --tag deploying --cams spine
