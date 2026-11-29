#!/bin/bash
# Cloud container (Linux, no GPU): Blender 5.3 as a Python module + software OpenGL for EEVEE.
# Good for stills, track.json and checks. Full renders are ~60 s per frame here (Mac M2: ~2 s), so render shots on a GPU machine.
set -e
VENV=${VENV:-$HOME/bpyenv}
apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri libgles2 libxkbcommon0 libsm6 libxi6 libxrender1 libxxf86vm1 libxfixes3 >/dev/null || \
  (apt-get update -q >/dev/null && apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri libgles2 libxkbcommon0 libsm6 libxi6 libxrender1 libxxf86vm1 libxfixes3 >/dev/null)
python3 -m venv "$VENV"
"$VENV/bin/pip" install -q "bpy==5.3.0" numpy pillow
echo "Blender ready: $VENV/bin/python reels/<reel>/shots.py -- still 50 16 3.2"
