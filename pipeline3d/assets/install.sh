#!/bin/bash
# install.sh <path to a Reel's remotion folder> : put the asset kit into that Reel.
# Copies the GLB files to <remotion>/public/kit/ and the helper to <remotion>/src/kit.tsx.
# Both copies are ignored by git (see .gitignore): the kit has one home, this folder. Run it again after the kit changes.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
dst="${1:?usage: install.sh <reel>/remotion}"
mkdir -p "$dst/public/kit" "$dst/src"
cp "$here"/public/kit/*.glb "$dst/public/kit/"
cp "$here/src/kit.tsx" "$dst/src/kit.tsx"
echo "kit installed in $dst: $(ls "$dst/public/kit" | wc -l) models + src/kit.tsx"
