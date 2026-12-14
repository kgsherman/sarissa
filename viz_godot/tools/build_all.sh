#!/bin/sh
# Rebuilds the Godot viewer from the Blender models, end to end. Run from anywhere:
#
#   sh viz_godot/tools/build_all.sh            all three steps
#   sh viz_godot/tools/build_all.sh ships      steps 1 and 2 (after the ship changed)
#   sh viz_godot/tools/build_all.sh web        step 3 only (after scripts or shaders changed)
#
#   1. Blender exports each saved variant (ships/<ship>/<ship>_<variant>.blend) to source/*.glb,
#      with materials.json and the manifest ships.json
#   2. Godot regroups the GLBs into ships/*.scn and writes materials/*.tres
#   3. Godot exports the project for the web into build/web
#
# SHIPS lists the ships the viewer shows (default: sarissa), for example  SHIPS="sarissa tender".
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
SHIPS="${SHIPS:-sarissa}"
EXPORTER="$ROOT/tools/export_glb.py"
WHAT="${1:-all}"
QUIET="leaked at exit|PagedAllocator|ObjectDB instances|RID allocations|^ +at: "

blender_export() {  # <blend> <glb> [materials.json]
  "$BLENDER" --background --factory-startup "$1" --python "$EXPORTER" -- "$2" $3 --godot 2>&1 \
    | grep -E "^INFO|^WARN|Error|Traceback|File \"" | grep -vE "INFO (Draco|MeshOptimizer)"
}

if [ "$WHAT" = all ] || [ "$WHAT" = ships ]; then
  echo "== 1. Blender: export the models"
  mkdir -p "$PROJ/source"
  MAT="$PROJ/source/materials.json"
  for ship in $SHIPS; do
    for blend in "$ROOT/ships/$ship/${ship}"_*.blend; do
      [ -f "$blend" ] || { echo "no saved variants of '$ship': build with tools/build.py --ship $ship --save auto"; exit 1; }
      blender_export "$blend" "$PROJ/source/$(basename "$blend" .blend).glb" $MAT || exit 1
      MAT=""      # every ship uses the same material library: write it once
    done
  done
  python "$ROOT/tools/viewer_manifest.py" "$PROJ/source/ships.json" $SHIPS || exit 1
  echo "== 2. Godot: build the ship scenes"
  "$GODOT" --headless --path "$PROJ" --script res://tools/build_ships.gd 2>&1 | grep -vE "$QUIET"
  [ -f "$PROJ/ships/ships.json" ] || { echo "ship build failed"; exit 1; }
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
