#!/bin/sh
# Usage: run.sh <script.py> [args...]   — runs headless Blender 5.3 and prints only the useful lines.
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
HERE="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"
SCRIPT="$1"; shift
START=$(date +%s)
"$BL" --background --factory-startup --python "$HERE/$SCRIPT" -- "$@" 2>&1 \
  | grep -E "Error|Traceback|File \"|RENDERED|SAVED|INFO|WARN|failed|^  [a-zA-Z_].*\(|^[A-Za-z]+Error" \
  | grep -v "^Fra:" | head -60
echo "elapsed: $(( $(date +%s) - START ))s"
