"""one-frame jolts of the camera path: python3 tools/camjolt.py <DA_CAMDUMP folder> [mm, default 12]
A point-of-view camera sits on her head, so a jolt of her body (an old pose climbing a step) shakes the whole picture:
tri1.metro, 19.47 s, 5 cm in one frame (23 Dec 2026). Cuts (over 0.6 m in a frame) and blur transitions are not counted
when the camera is under way at over 0.35 m a frame."""
import glob, json, math, os, sys

def jolts(d, mm):
    F, C = d['fr'], d['cam']; out = []
    for i in range(2, len(F) - 1):
        if F[i + 1] - F[i - 2] != 3: continue
        v = [[C[j][k] - C[j - 1][k] for k in range(3)] for j in (i - 1, i, i + 1)]
        n = [math.hypot(*x) for x in v]
        if max(n) > 0.6 or max(n[0], n[2]) > 0.35: continue
        j = 1000 * math.hypot(*(v[1][k] - (v[0][k] + v[2][k]) / 2 for k in range(3)))
        if j > mm: out.append((round(j), F[i]))
    return out

if __name__ == '__main__':
    mm = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0; n = 0; files = sorted(glob.glob(os.path.join(sys.argv[1], '*.json')))
    for f in files:
        for j, fr in sorted(jolts(json.load(open(f)), mm), reverse=True):
            n += 1; print('JOLT %5d mm  %-12s frame %d = %.2f s' % (j, os.path.basename(f)[:-5], fr, fr / 30.0))
    print('camera jolts: %d render ids, %d over %g mm' % (len(files), n, mm)); sys.exit(1 if n else 0)
