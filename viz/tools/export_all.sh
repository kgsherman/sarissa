#!/bin/sh
# Re-exports both ship variants from their saved .blend files into viz/public/models.
# Run from anywhere:  sh viz/tools/export_all.sh
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
HERE="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"
ROOT="$(cd "$HERE/../.." && pwd -W 2>/dev/null || (cd "$HERE/../.." && pwd))"
SHIP="$ROOT/warship_detailed"
OUT="$ROOT/viz/public/models"
run() {  # <blend> <glb> [materials.json]
  "$BL" --background --factory-startup "$1" --python "$HERE/export_glb.py" -- "$2" "$SHIP/scripts" $3 2>&1 \
    | grep -E "^INFO|Error|Traceback|File \"" | grep -vE "INFO (Draco|MeshOptimizer)"
}
run "$SHIP/sarissa_acs_detailed.blend" "$OUT/sarissa_standard.glb" "$OUT/materials.json"
run "$SHIP/sarissa_acs_detailed_long.blend" "$OUT/sarissa_long.glb"
ls -la "$OUT"
