#!/bin/bash
# tools/finish.sh [picture.mp4] [out.mp4] : put the sound under the picture and level it to about -16 LUFS (what the platforms expect).
# Run from the Reel folder, after `python3 tools/make_sound.py` and `node render.mjs` (in remotion/).
set -e
pic="${1:-remotion/out/Long01.mp4}"; out="${2:-out/check-ind-da.mp4}"; mix="${MIX:-out/mix.wav}"
# measure, then one gain + a limiter (keeps the voice/effects balance exactly as mixed)
lufs=$(ffmpeg -hide_banner -nostats -i "$mix" -af ebur128=peak=true -f null - 2>&1 | grep -A8 "Summary" | grep "I:" | awk '{print $2}')
gain=$(python3 -c "print(round(-16.0 - ($lufs), 2))")
echo "mix is $lufs LUFS, gain $gain dB"
# the render is near-lossless (about 80 MB); re-encode once to a size that uploads everywhere (CRF=23 by default)
ffmpeg -v error -y -i "$pic" -i "$mix" -map 0:v -map 1:a -c:v libx264 -preset slow -crf "${CRF:-23}" -pix_fmt yuv420p -profile:v high \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -af "volume=${gain}dB,alimiter=limit=0.89:attack=3:release=60:level=disabled" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart -shortest "$out"
ffmpeg -hide_banner -nostats -i "$out" -af ebur128=peak=true -f null - 2>&1 | grep -A12 "Summary" | grep -E "I:|Peak:"
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate -of default=nw=1 "$out"
