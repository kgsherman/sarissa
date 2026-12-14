#!/bin/sh
# Final stills + the animated .blend for the detailed model. Run from the warship_detailed folder:
#   sh scripts/render_all.sh [wide|close|all] [2|3]
# The second argument is the number of tank banks, which picks the variant:
#   2 (default)  standard ship    -> renders/        and sarissa_acs_detailed.blend
#   3            long-range ship  -> renders/long/   and sarissa_acs_detailed_long.blend
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd -W 2>/dev/null || (cd "$HERE/.." && pwd))"
WHAT="${1:-all}"
BANKS="${2:-2}"
WIDE="hero_front,hero_rear,side,top,turret,weapons,engine,power,radiators"
CLOSE="d_tanks,d_tank2,d_coils,d_nozzle,d_shield,d_drums,d_spine,d_bay,d_dome,d_inter,d_battery,d_dorsal,d_bus,d_turret,d_gun,d_gun2,d_pod,d_dish"
if [ "$BANKS" = "3" ]; then
  OUT="$ROOT/renders/long"
  BLEND="$ROOT/sarissa_acs_detailed_long.blend"
  CLOSE="$CLOSE,d_inter2,d_bank"      # the second mid frame, and a view along the three banks
else
  OUT="$ROOT/renders"
  BLEND="$ROOT/sarissa_acs_detailed.blend"
fi
COMMON="--earth 1 --plume 1 --res 2560x1440 --samples 256 --banks $BANKS --out $OUT"
if [ "$WHAT" = "wide" ] || [ "$WHAT" = "all" ]; then
  sh "$HERE/run.sh" build.py $COMMON --deploy 1 --tag cruise --cams $WIDE --animate 120 --save "$BLEND"
  sh "$HERE/run.sh" build.py $COMMON --deploy 0 --tag combat --cams combat,nose_on,hero_front,spine,d_spine
  sh "$HERE/run.sh" build.py $COMMON --deploy 0.45 --tag deploying --cams spine
fi
if [ "$WHAT" = "close" ] || [ "$WHAT" = "all" ]; then
  sh "$HERE/run.sh" build.py $COMMON --deploy 1 --tag detail --cams $CLOSE
fi
