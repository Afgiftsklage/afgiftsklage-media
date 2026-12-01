#!/bin/bash
# preview.sh <Composition> <out.jpg> <sec> [sec ...] : a larger contact sheet for the preview/ folder (3 across)
set -e
comp="$1"; out="$2"; shift 2
rm -rf out/stills; SCALE=0.5 JPG=1 node stills.mjs "$comp" "$@" 2>&1 | grep -E "Error|error" || true
n=$(ls out/stills/*.jpg | wc -l); cols=$(( n < 3 ? n : 3 )); rows=$(( (n + cols - 1) / cols ))
ffmpeg -v error -y -pattern_type glob -i 'out/stills/*.jpg' -vf "scale=640:-1,tile=${cols}x${rows}" -frames:v 1 -q:v 4 "$out"
echo "$out: $n frames"
