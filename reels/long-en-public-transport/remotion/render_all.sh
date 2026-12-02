#!/bin/bash
# render_all.sh : the whole film in pieces of 1,500 frames (a piece that exists is skipped, so a stopped run can be restarted), then joined.
set -e
total=$(python3 -c "import json;t=json.load(open('src/timeline.json'));print(round(t['duration']*t['fps']))")
mkdir -p out/parts; : > out/parts/list.txt
for ((a=0; a<total; a+=1500)); do
  b=$(( a+1499 < total-1 ? a+1499 : total-1 )); f=$(printf "out/parts/p_%05d.mp4" $a)
  if [ ! -f "$f" ]; then FRAMES=$a-$b CONC=${CONC:-4} node render.mjs Film "$f.tmp.mp4" | tail -1; mv "$f.tmp.mp4" "$f"; fi
  echo "file '$(basename $f)'" >> out/parts/list.txt; echo "done $f $(date +%T)"
done
ffmpeg -v error -y -f concat -safe 0 -i out/parts/list.txt -c copy out/Film.mp4 && echo "joined out/Film.mp4"
