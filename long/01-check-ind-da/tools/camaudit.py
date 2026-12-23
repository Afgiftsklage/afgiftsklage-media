# tools/camaudit.py : check the camera dump (blender/motion/*.json from `shots.py -- motion 25 4 all`) against
# Mads's camera rules (pipeline3d/blender/CAMERA.md): one move per shot, no cut inside one place unless the camera
# makes the transition (blender/camplan.py), no pops. Plain python + numpy, from long/01-check-ind-da:
#   python3 tools/camaudit.py [blender/motion]
# FAIL lines break a rule; 'note' lines are plain cuts between places (fine for a change of place or time).
import json, os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
import camplan
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'blender', 'motion')
FPS = 30
CUT_M, CUT_DEG = 0.35, 10.0                     # a one-frame jump bigger than this is a cut
MOVE_DEG_S, MOVE_M_S, MOVE_LENS_S = 4.0, 0.06, 4.0   # cam.check's thresholds for "the camera is moving"
SHAKE_SKIP = 0.25                               # slams (a short jolt on a hit) are not moves

def ang(a, b): return math.degrees(math.acos(max(-1, min(1, float(a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)))))

OF = os.path.join(D, '_order.txt')      # playing order: shots.py -- list > blender/motion/_order.txt
order = [l.strip() for l in open(OF) if l.strip()] if os.path.exists(OF) else None
if order is None:
    order = sorted(f[:-5] for f in os.listdir(D) if f.endswith('.json'))
fails = 0; out = []; last = {}
nb = camplan.neighbours(order)
for rid in order:
    f = os.path.join(D, rid + '.json')
    if not os.path.exists(f): out.append(f'{rid:<12s} FAIL no motion dump'); fails += 1; continue
    r = json.load(open(f)); C = np.array(r['cam']); fr = r['fr']; n = len(C)
    if n < 3: continue
    loc, fw, lens = C[:, :3], C[:, 3:6], C[:, 6]
    tr = np.r_[0, np.linalg.norm(np.diff(loc, axis=0), axis=1)]
    an = np.r_[0, [ang(fw[k], fw[k - 1]) for k in range(1, n)]]
    def big(k):       # a jump far bigger than the frames around it (a fast eased move is not a cut)
        nt = np.median(np.r_[tr[max(1, k - 3):k], tr[k + 1:k + 4]]) if n > 4 else 0.0
        na = np.median(np.r_[an[max(1, k - 3):k], an[k + 1:k + 4]]) if n > 4 else 0.0
        return (tr[k] > CUT_M and tr[k] > 4 * nt) or (an[k] > CUT_DEG and an[k] > 4 * na)
    cuts = [k for k in range(1, n) if big(k)]
    key = rid.rsplit('.', 1)[0] + '.bus' if rid.endswith(('.train', '.metro')) else rid.replace('.R', '.L') if rid.endswith('.R') else rid   # as camplan.apply
    allowed = {round(it[0] * FPS) for it in camplan.INCUTS.get(key, ())}
    mcuts = {round(it[0] * FPS): (it[4] if len(it) > 5 else camplan.M_IN, it[5] if len(it) > 5 else camplan.M_OUT)
             for it in camplan.INCUTS.get(key, ()) if it[1] == 'match'}   # match cuts inside the shot: (push s, pull s)
    line = f'{rid:<12s}'
    for k in cuts:
        pa, pb = camplan.place_of(loc[k - 1]), camplan.place_of(loc[k])
        if pa != pb: line += f'  cut {fr[k] / FPS:.2f} {pa}->{pb} (note)'
        elif any(abs(fr[k] - x) <= 1 for x in allowed): line += f'  cut {fr[k] / FPS:.2f} bridged'
        else: line += f'  FAIL cut {fr[k] / FPS:.2f} inside {pa}'; fails += 1
    # moves per piece (between cuts); transitions (through / blur windows) and slams don't count
    edges = [0] + cuts + [n]
    for a0, b0 in zip(edges, edges[1:]):
        # hand-held shake is not a move: measure the path smoothed over 1 s
        def sm(x):
            w = min(30, max(1, (b0 - a0) // 3)); k_ = np.ones(w) / w
            return np.stack([np.convolve(np.pad(x[a0:b0, i], (w // 2, w - 1 - w // 2), mode='edge'), k_, 'valid') for i in range(x.shape[1])], 1)
        L, Fw, Ln = sm(loc), sm(fw), sm(lens[:, None])[:, 0]
        mv = []; spd = [0.0]
        for k in range(1, b0 - a0):
            spd.append(max(ang(Fw[k], Fw[k - 1]) * FPS / MOVE_DEG_S, np.linalg.norm(L[k] - L[k - 1]) * FPS / MOVE_M_S, abs(Ln[k] - Ln[k - 1]) * FPS / MOVE_LENS_S))
            m = ang(Fw[k], Fw[k - 1]) * FPS > MOVE_DEG_S or np.linalg.norm(L[k] - L[k - 1]) * FPS > MOVE_M_S or abs(Ln[k] - Ln[k - 1]) * FPS > MOVE_LENS_S
            mv.append(m)
        runs, cur = [], None
        for k, m in enumerate(mv + [False]):
            if m and cur is None: cur = k
            if not m and cur is not None:
                # a run that never gets well above the threshold is a slow drift, not a move
                if k - cur >= int(SHAKE_SKIP * FPS) and max(spd[cur:k + 1]) > 1.6: runs.append([cur, k])
                cur = None
        merged = []
        for x in runs:
            if merged and x[0] - merged[-1][1] < 0.25 * FPS: merged[-1][1] = x[1]
            else: merged.append(x)
        # a transition at either end of the shot is part of the cut, not the body
        # (a match cut's push and pull, at the shot's ends or around a match cut inside it, count the same way)
        pn, pp = nb.get(key, (None, None))[1], nb.get(key, (None, None))[0]
        def win(kind, pair, i):
            if kind == 'through': return camplan.T_IN if i == 2 else camplan.T_OUT
            if kind == 'match': return camplan.MATCH[pair][i]
            return 0.0
        t_in = int(win(camplan.BOUNDS.get((key, pn)), (key, pn), 2) * FPS) if b0 == n else 0
        t_out = int(win(camplan.BOUNDS.get((pp, key)), (pp, key), 3) * FPS) if a0 == 0 else 0
        mk_b = next((v for f0, v in mcuts.items() if b0 < n and abs(fr[b0] - f0) <= 1), None)
        mk_a = next((v for f0, v in mcuts.items() if a0 > 0 and abs(fr[a0] - f0) <= 1), None)
        if mk_b: t_in = int(mk_b[0] * FPS)
        if mk_a: t_out = int(mk_a[1] * FPS)
        body = [x for x in merged if not (t_out and x[1] <= t_out + 2) and not (t_in and x[0] >= (b0 - a0) - t_in - 2)]
        if len(body) > 1:
            line += f'  FAIL {len(body)} moves in {(b0 - a0) / FPS:.1f}s from {fr[a0] / FPS:.2f}'; fails += 1
    # the cut INTO this shot
    prv = nb.get(rid, (None, None))[0]
    if prv in last:
        pe = last[prv]; d = np.linalg.norm(loc[0] - pe[0]); dg = ang(fw[0], pe[1])
        pa, pb = camplan.place_of(pe[0]), camplan.place_of(loc[0])
        kind = camplan.BOUNDS.get((prv, rid))
        if (d > CUT_M or dg > CUT_DEG) and pa == pb and kind is None:
            line += f'  FAIL cut from {prv} inside {pa}'; fails += 1
        elif kind == 'cont' and (d > 0.05 or dg > 2):
            line += f'  FAIL carried-on camera jumps {d:.2f} m {dg:.1f} deg from {prv}'; fails += 1
    last[rid] = (loc[-1], fw[-1])
    out.append(line)
print('\n'.join(out))
print(f'camera audit: {len(order)} render ids, ' + ('OK' if not fails else f'{fails} FAIL'))
sys.exit(1 if fails else 0)
