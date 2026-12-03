#!/bin/bash
# sheet.sh <Composition> <out.jpg> <sec> [sec ...] : test frames side by side in ONE image (cheap to look at)
set -e
comp="$1"; out="$2"; shift 2
rm -rf out/stills; SCALE=0.5 JPG=1 node stills.mjs "$comp" "$@" 2>&1 | grep -E "Error|error|wrote" | grep -v wrote || true
n=$(ls out/stills/*.jpg | wc -l); cols=$(( n < 4 ? n : 4 )); rows=$(( (n + cols - 1) / cols ))
ffmpeg -v error -y -pattern_type glob -i 'out/stills/*.jpg' -vf "scale=480:-1,tile=${cols}x${rows}" -frames:v 1 -q:v 3 "$out"
echo "$out: $n frames"
