#!/usr/bin/env python3
"""Does any Remotion overlay (caption, chip, number, box) sit on a phone screen? (rule: never text over the phone)
  1. blender: shots.py -- screens 6 1 all          -> blender/motion/screens/<id>.json (screen boxes per frame)
  2. python3 tools/overlaycheck.py times            -> prints the seconds to check (screens >= 11 % of the frame high)
  3. cd remotion && PROPS='{"alpha":true}' SCALE=0.5 node stills.mjs Long01 <those seconds>
  4. python3 tools/overlaycheck.py check            -> overlap of opaque overlay pixels with each screen box
Panes: triptych x offsets 0 / 642 / 1284 (636 wide), two columns 0 / 963 (957 wide), as make_plate.py lays them out."""
import json, os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.join(HERE, '..', 'blender'); RM = os.path.join(HERE, '..', 'remotion')
OFF = {'bus': 0, 'train': 642, 'metro': 1284, 'L': 0, 'R': 963}
STEP = 0.5
THR = int(os.environ.get("OV_THR", "200"))   # alpha: 200 = solid text and boxes (the caption band gradient is lighter)

def boxes():
    out = {}
    for p in sorted(glob.glob(os.path.join(BL, 'motion', 'screens', '*.json'))):
        rid = os.path.basename(p)[:-5]; d = json.load(open(p)); ox = OFF.get(rid.rsplit('.', 1)[-1], 0) if '.' in rid else 0
        for r in d['rows']:
            if 'bb' not in r or r['h'] < 0.11 * d['H'] or r.get('in', 1) < 0.5: continue
            k = round(round(r['t'] / STEP) * STEP, 2)
            x0, y0, x1, y1 = r['bb']
            out.setdefault(k, []).append((rid, r['tex'], (x0 + ox, y0, x1 + ox, y1)))
    return out

if sys.argv[1:] == ['times']:
    print(' '.join('%.2f' % t for t in sorted(boxes())))
elif sys.argv[1:] == ['check']:
    from PIL import Image
    bad = 0; n = 0
    for t, bl in sorted(boxes().items()):
        f = os.path.join(RM, 'out', 'stills', 'Long01_%s.png' % ('%.2f' % t).rjust(6, '0'))
        if not os.path.exists(f): print('MISSING', t); continue
        a = Image.open(f).convert('RGBA').split()[3]; s = a.size[0] / 1920.0
        for rid, tex, (x0, y0, x1, y1) in bl:
            box = (int(x0 * s), int(y0 * s), max(int(x0 * s) + 1, int(x1 * s)), max(int(y0 * s) + 1, int(y1 * s)))
            crop = a.crop(box); px = list(crop.getdata()); n += 1
            frac = sum(1 for v in px if v > THR) / max(1, len(px))
            if frac > 0.02: bad += 1; print('OVER %-12s %7.2f %-16s %4.0f %%' % (rid, t, tex, 100 * frac))
    print('overlay check: %d screen boxes, %d with overlay on them' % (n, bad))
    sys.exit(1 if bad else 0)
else:
    print(__doc__)
