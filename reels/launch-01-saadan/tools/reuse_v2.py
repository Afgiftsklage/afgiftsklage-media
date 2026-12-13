# reuse_v2.py: copy the v2 frames that v3 keeps into the v3 out\ folder, under their new numbers (v3 brief, section 10).
# v3 = v2 with a 1.7 s longer opening (shots.py OPEN). From v2 frame 181 on, every frame is the same picture, 51 frames
# later: v2 frame o -> v3 frame o + 51, in whichever v3 beat holds that frame. Frames 0-231 of v3 are new and are
# rendered by `seqmb` (it skips frames already on disk, so it renders exactly the missing ones).
# COPIES only: never moves, renames or deletes anything in the v2 folder. Skips a target that already exists.
#   python reuse_v2.py <v2 blender\out folder> <v3 spans.txt> <v3 blender\out folder>
import os, sys, shutil
SHIFT, FIRST = 51, 181
v2, spans, v3 = sys.argv[1], sys.argv[2], sys.argv[3]
beats = []
for line in open(spans, encoding='utf-8', errors='replace'):
    p = line.split()
    if len(p) == 4 and p[0] == 'SPAN': beats.append((p[1], int(p[2]), int(p[3])))
assert beats and beats[-1][2] == 1257, 'spans.txt must be the v3 spans (last beat ends at 1257): %s' % beats[-1:]
def beat_of(n):
    for rid, a, b in beats:
        if a <= n < b: return rid
src = {}
for rid in os.listdir(v2):
    d = os.path.join(v2, rid)
    if not os.path.isdir(d): continue
    for f in os.listdir(d):
        if f.endswith('.jpg') and f[:-4].isdigit(): src[int(f[:-4])] = os.path.join(d, f)
need = list(range(FIRST, 1206))
missing = [o for o in need if o not in src or os.path.getsize(src[o]) == 0]
if missing: sys.exit('v2 frames missing, nothing copied: %d (first %s)' % (len(missing), missing[:5]))
done = skipped = 0
for o in need:
    n = o + SHIFT; rid = beat_of(n); d = os.path.join(v3, rid); os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, '%05d.jpg' % n)
    if os.path.exists(dst): skipped += 1; continue
    shutil.copy2(src[o], dst); done += 1
print('copied %d, already there %d, v3 frames %d-%d from v2 %d-%d; left to render: v3 frames 0-%d' % (done, skipped, FIRST + SHIFT, 1205 + SHIFT, FIRST, 1205, FIRST + SHIFT - 1))
