#!/bin/sh
# Exports the ships the three.js viewer shows into viz/public/models: one GLB per saved variant
# (ships/<ship>/<ship>_<variant>.blend), the material parameters, and ships.json (the manifest).
#
#   sh viz/tools/export_all.sh [ship ...]        default: sarissa
#
# Set BLENDER to use another install.
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
HERE="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
ROOT="$(cd "$HERE/../.." && (pwd -W 2>/dev/null || pwd))"
OUT="$ROOT/viz/public/models"
SHIPS="${*:-sarissa}"
mkdir -p "$OUT"
MAT="$OUT/materials.json"
for ship in $SHIPS; do
  for blend in "$ROOT/ships/$ship/${ship}"_*.blend; do
    [ -f "$blend" ] || { echo "no saved variants of '$ship': build with tools/build.py --ship $ship --save auto"; exit 1; }
    name="$(basename "$blend" .blend)"
    "$BL" --background --factory-startup "$blend" --python "$ROOT/tools/export_glb.py" -- "$OUT/$name.glb" $MAT 2>&1 \
      | grep -E "^INFO|Error|Traceback|File \"" | grep -vE "INFO (Draco|MeshOptimizer)"
    MAT=""        # every ship uses the same material library: write it once
  done
done
python "$ROOT/tools/viewer_manifest.py" "$OUT/ships.json" $SHIPS || exit 1
ls -la "$OUT"
