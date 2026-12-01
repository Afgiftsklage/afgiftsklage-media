#!/usr/bin/env python3
"""track_sign.py <reel.mp4> <frame0> <frame1> <r,g,b> <out.json> [y0 y1]
Finds a flat-coloured sign (a chip drawn by the Reel's own overlay) in every frame from frame0 to frame1 and writes its
left, right, top, bottom per frame: the rects that remotion/src/SignPatch.tsx covers with a new sign.
Look at the numbers before using them: a lamp or a caption that touches the sign shows up as a jump in one edge."""
import json, subprocess, sys
import numpy as np
src, f0, f1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rgb = [int(v) for v in sys.argv[4].split(',')]
y0, y1 = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (0, 1920)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', f"select='between(n,{f0},{f1})'", '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 1920, 1080, 3).astype(int)
out = {}
for i, im in enumerate(fr):
    m = (abs(im[:, :, 0] - rgb[0]) < 9) & (abs(im[:, :, 1] - rgb[1]) < 9) & (abs(im[:, :, 2] - rgb[2]) < 10)
    m[:y0] = False; m[y1:] = False
    cols = np.nonzero(m.sum(0) > 40)[0]; rows = np.nonzero(m.sum(1) > 150)[0]
    out[f0 + i] = None if len(cols) < 50 or len(rows) < 20 else [int(cols.min()), int(cols.max()), int(rows.min()), int(rows.max())]
    print(f0 + i, out[f0 + i])
json.dump(out, open(sys.argv[5], 'w'))
