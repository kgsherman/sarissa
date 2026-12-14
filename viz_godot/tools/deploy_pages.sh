#!/bin/sh
# Publishes the web export (build/web) to the gh-pages branch, which GitHub Pages serves.
#
#   sh viz_godot/tools/deploy_pages.sh
#
# Run tools/build_all.sh first if the ship, the scripts or the shaders changed. The branch is replaced
# by one new commit each time, so old exports do not pile up in the repository's history. The commit
# uses this repository's git name and email, and pushes with the GitHub CLI's login when `gh` is
# installed.
HERE="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
PROJ="$(cd "$HERE/.." && (pwd -W 2>/dev/null || pwd))"
ROOT="$(cd "$HERE/../.." && (pwd -W 2>/dev/null || pwd))"
WEB="$PROJ/build/web"

[ -f "$WEB/index.html" ] && [ -f "$WEB/index.wasm" ] && [ -f "$WEB/index.pck" ] || {
  echo "No web export in $WEB. Build it first:  sh viz_godot/tools/build_all.sh web"; exit 1; }
REMOTE="$(git -C "$ROOT" remote get-url origin)" || { echo "This checkout has no 'origin' remote."; exit 1; }
NAME="$(git -C "$ROOT" config user.name)"
EMAIL="$(git -C "$ROOT" config user.email)"
SOURCE="$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo unknown)"

TMP="$(mktemp -d)" || exit 1
cp -r "$WEB/." "$TMP/" || exit 1
cp "$PROJ/THIRD_PARTY_LICENSES.txt" "$TMP/licenses.txt"
touch "$TMP/.nojekyll"                     # serve the files as they are, without a Jekyll build

cd "$TMP" || exit 1
git init -q -b gh-pages
git add -A
git -c user.name="$NAME" -c user.email="$EMAIL" -c core.autocrlf=false commit -q -m "Deploy web export (source $SOURCE)" || exit 1
if command -v gh >/dev/null 2>&1; then
  GIT_TERMINAL_PROMPT=0 git -c credential.helper= -c credential.helper='!gh auth git-credential' push -f "$REMOTE" gh-pages
else
  git push -f "$REMOTE" gh-pages
fi
STATUS=$?
cd "$ROOT" && rm -rf "${TMP:?}"
[ $STATUS -eq 0 ] && echo "Deployed. GitHub Pages takes a minute or two to pick up a new commit."
exit $STATUS
