"""One-frame jumps of people over the whole film: python3 tools/jointaudit.py <folder> [mm]

<folder> is the DA_CAMDUMP folder of a steady run (blender/shots.py): per render id the camera path and, per figure and
frame, where the hips, head, hands, elbows and feet are. The steady check itself compares finger tips with the thing
they hold, so an arm that jumps together with its phone passes it (23 Dec 2026, 6:55: the hand fell 8 cm between two frames).

A joint jumps when the step from one frame to the next differs from the steps on both sides of it by more than [mm] (default
20), after the movement of the hips is taken out. A fast swing changes its steps a little every frame; a jump does it once. A walking
foot swings and lands within two frames, so a foot counts only when its step is twice the steps on both sides, in the world.
Cuts inside a shot (camera moves over 0.5 m or 8 degrees) are left out, and so are figures the shot moves to another place there.
"""
import glob, json, math, os, sys

def audit(path, lim):
    d = json.load(open(path)); rid = os.path.basename(path)[:-5]; names = d.get('joints'); out = []
    if not names: return None
    fr, cam = d['fr'], dict(zip(d['fr'], d['cam'])); cut = set()
    for a, b in zip(fr, fr[1:]):
        A, B = cam[a], cam[b]; c = sum(x * y for x, y in zip(A[3:6], B[3:6]))
        if math.dist(A[:3], B[:3]) > 0.5 or c < math.cos(math.radians(8)): cut.add(b)
    for fig, rec in d['people'].items():
        rec = {int(f): v for f, v in rec.items()}
        for j, n in enumerate(names):
            def at(f):
                v = rec[f]; q = v[3 * j:3 * j + 3]
                return q if j == 0 else [x - y for x, y in zip(q, v[:3])]
            for f in sorted(rec):
                if not all(k in rec for k in (f - 2, f - 1, f + 1)) or {f - 1, f, f + 1} & cut: continue
                p = [at(k) for k in (f - 2, f - 1, f, f + 1)]
                s0, s1, s2 = ([y - x for x, y in zip(u, v)] for u, v in zip(p, p[1:]))
                e = min(math.dist(s1, s0), math.dist(s1, s2)) * 1000
                if n.startswith('foot'):
                    w = [math.dist(rec[u][3 * j:3 * j + 3], rec[v][3 * j:3 * j + 3]) for u, v in ((f - 2, f - 1), (f - 1, f), (f, f + 1))]
                    if w[1] < 2 * max(w[0], w[2]): continue
                if e > lim: out.append((e, rid, fig, n, f))
    return out

if __name__ == '__main__':
    lim = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0; res, n, none = [], 0, []
    for p in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
        r = audit(p, lim)
        if r is None: none.append(os.path.basename(p)[:-5]); continue
        n += 1; res += r
    for e, rid, fig, j, f in sorted(res, reverse=True): print('JUMP %5.0f mm  %-12s %-10s %-10s frame %d = %.2f s' % (e, rid, fig, j, f, f / 30))
    print('joint audit: %d render ids, %d jumps over %g mm%s' % (n, len(res), lim, '; no joints in ' + ' '.join(none) if none else ''))
    sys.exit(1 if res or none else 0)
