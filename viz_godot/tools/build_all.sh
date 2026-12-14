#!/bin/sh
# Rebuilds the Godot viewer from the Blender models, end to end. Run from anywhere:
#
#   sh viz_godot/tools/build_all.sh            all three steps
#   sh viz_godot/tools/build_all.sh ships      steps 1 and 2 (after the ship changed)
#   sh viz_godot/tools/build_all.sh web        step 3 only (after scripts or shaders changed)
#
#   1. Blender exports each saved .blend to source/*.glb, with materials.json
#   2. Godot regroups the GLBs into ships/*.scn and writes materials/*.tres
#   3. Godot exports the project for the web into build/web
#
# It needs Godot 4.7 and Blender 5.3. By default it runs `godot` and `blender` from the PATH; to use
# other installs, set GODOT and BLENDER, or put those two assignments in tools/local.env (not
# committed), for example:
#   GODOT="/c/path/to/Godot_v4.7.2-stable_win64_console.exe"
#   BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
HERE="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
[ -f "$HERE/local.env" ] && . "$HERE/local.env"
GODOT="${GODOT:-godot}"
BLENDER="${BLENDER:-blender}"
PROJ="$(cd "$HERE/.." && (pwd -W 2>/dev/null || pwd))"
ROOT="$(cd "$HERE/../.." && (pwd -W 2>/dev/null || pwd))"
SHIP="$ROOT/warship_detailed"
EXPORTER="$ROOT/viz/tools/export_glb.py"
WHAT="${1:-all}"
QUIET="leaked at exit|PagedAllocator|ObjectDB instances|RID allocations|^ +at: "

blender_export() {  # <blend> <glb> [materials.json]
  "$BLENDER" --background --factory-startup "$1" --python "$EXPORTER" -- "$2" "$SHIP/scripts" $3 --godot 2>&1 \
    | grep -E "^INFO|^WARN|Error|Traceback|File \"" | grep -vE "INFO (Draco|MeshOptimizer)"
}

if [ "$WHAT" = all ] || [ "$WHAT" = ships ]; then
  echo "== 1. Blender: export the models"
  mkdir -p "$PROJ/source"
  blender_export "$SHIP/sarissa_acs_detailed.blend" "$PROJ/source/sarissa_standard.glb" "$PROJ/source/materials.json" || exit 1
  blender_export "$SHIP/sarissa_acs_detailed_long.blend" "$PROJ/source/sarissa_long.glb" || exit 1
  echo "== 2. Godot: build the ship scenes"
  "$GODOT" --headless --path "$PROJ" --script res://tools/build_ships.gd 2>&1 | grep -vE "$QUIET"
  [ -f "$PROJ/ships/sarissa_standard.scn" ] && [ -f "$PROJ/ships/sarissa_long.scn" ] || { echo "ship build failed"; exit 1; }
fi

if [ "$WHAT" = all ] || [ "$WHAT" = web ]; then
  echo "== 3. Godot: export for the web"
  if [ ! -f "$PROJ/tools/templates/web_nothreads_release.zip" ]; then
    echo "The web export template is missing: tools/templates/web_nothreads_release.zip"
    echo "It is part of the Godot 4.7.2 export templates (see README.md, 'Web export template')."
    exit 1
  fi
  mkdir -p "$PROJ/build/web"
  "$GODOT" --headless --path "$PROJ" --import 2>&1 | grep -E "ERROR|error" | grep -vE "$QUIET"
  "$GODOT" --headless --path "$PROJ" --export-release "Web" "$PROJ/build/web/index.html" 2>&1 | grep -vE "$QUIET|^\[|^$"
  [ -f "$PROJ/build/web/index.wasm" ] || { echo "web export failed"; exit 1; }
  ls -la "$PROJ/build/web"
  echo "Serve it with:  node viz_godot/tools/serve.mjs   then open http://localhost:8060/"
fi
