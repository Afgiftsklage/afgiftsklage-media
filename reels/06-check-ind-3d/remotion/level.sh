#!/bin/bash
# level.sh in.mp4 out.mp4 : gain + limiter to about -16 LUFS, video copied
set -e
in="$1"; out="$2"
I=$(ffmpeg -hide_banner -i "$in" -af ebur128=peak=true -f null - 2>&1 | grep -A1 "Integrated loudness" | grep "I:" | tail -1 | awk '{print $2}')
G=$(python3 -c "print(round(-16.0-($I)+0.4,2))")
echo "in $I LUFS, gain $G dB"
ffmpeg -v error -y -i "$in" -c:v copy -af "volume=${G}dB,alimiter=limit=0.78:attack=2:release=50:level=false" -c:a aac -b:a 256k -movflags +faststart "$out"
ffmpeg -hide_banner -i "$out" -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
