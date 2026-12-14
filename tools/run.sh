#!/bin/sh
# Usage: sh tools/run.sh <script.py> [args...]   runs a tools/ script in headless Blender 5.3 and prints only
# the useful lines. Set BLENDER to use another install.
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
HERE="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
SCRIPT="$1"; shift
START=$(date +%s)
"$BL" --background --factory-startup --python "$HERE/$SCRIPT" -- "$@" 2>&1 \
  | grep -E "Error|Traceback|File \"|RENDERED|SAVED|INFO|WARN|failed|^  [a-zA-Z_].*\(|^[A-Za-z]+Error|OUTSIDE|FINGERPRINT" \
  | grep -v "^Fra:" | head -80
echo "elapsed: $(( $(date +%s) - START ))s"
