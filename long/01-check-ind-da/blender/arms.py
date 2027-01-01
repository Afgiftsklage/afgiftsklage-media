"""arms.py: nobody's arm goes through their own leg, body or a pole (Mads, 23 Dec 2026: "make it so arms can't go through
anything"). Found with checks.arm_through of media main ba800a4: hands 2-8 cm inside thighs, laps and coats in nearly
every shot with people (her left hand from 2:32 on, for one).

clear.py beside this file is the kit's own solver (pipeline3d/humans/clear.py, media main ba800a4, copied because this
video's kit is pinned to 3f5b588). It looks at a whole shot and finds the smallest turn of each arm that keeps it out of
the body and changes slowly. The kit solves when a shot is first posed; here that would cost minutes per render id on the
PC, so it is done once in the cloud and kept in arms.json (committed). A frame then reads its bit of the turn.

    solve again (after any change to who stands where or how they move):
      DA_ARMS=solve DA_ARMS_OUT=<file.json> CHECK_STEP=2 shots.py -- check 10 1 <render ids>      one file per run, then
      DA_ARMS=fit DA_ARMS_IN=<that file> DA_ARMS_OUT=<file2.json> CHECK_STEP=6 shots.py -- check 10 1 <render ids>
                                                                                                  only as far as the real clothes need
      python arms.py more <file.json> <file2.json> <hits.json> <file3.json>                        where a check of every frame still finds one
      python arms.py join <file2.json> ...                                                        writes arms.json
    DA_ARMS=0 = arms as posed (A/B).

A card on a reader, a scanner and her own phone near the camera keep their place: there only the elbow may swing out. A phone
that hangs, or a passer-by's, goes along with the arm. When we look out of a figure's own eyes, its arms stay as framed."""
import json, math, os, sys
import acting
HERE = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(HERE, 'arms.json')
MODE = os.environ.get('DA_ARMS', '1')
THINGS = ('in_pole', 'v_pole', 'da_s_pad')          # poles and seat cushions near the arms (closed meshes)
STEP = 2                                            # solved at every second film frame (CHECK_STEP)
MIN = 0.004                                         # turns smaller than this (radians) are left out
_DB = None; _REC = {}

def _kit():
    """the solver, with the two helpers it needs from the newer kit's checks.py"""
    import checks
    if not hasattr(checks, '_own_mesh'): checks._own_mesh = _own_mesh
    import clear
    return clear

ARM = ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')
PART = dict({'thigh': 'leg', 'calf': 'leg', 'foot': 'leg', 'ball': 'leg', 'pelvis': 'body', 'spine': 'body', 'clavicle': 'body', 'neck': 'head', 'head': 'head', 'jaw': 'head'}, **{b: 'arm' for b in ARM})
def _own_mesh(P, dg):
    """checks._own_mesh of media main ba800a4: the figure as rendered, [(world points, faces, part of each point, object)]"""
    import numpy as np
    out = []
    for o in P['own']:
        if o.type != 'MESH' or o.hide_render or not o.vertex_groups: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        if n:
            co = np.empty(n * 3); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world); V = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; gp = {}
            for g in o.vertex_groups:
                b = g.name.split('.')[0]; gp[g.index] = (PART.get(b.split('_')[0]), b[-1] if b[-2:] in ('_l', '_r') else '', b.split('_')[0])
            lab = [None] * n
            for v in me.vertices:
                w, gi = 0.0, None
                for g in v.groups:
                    if g.weight > w and gp.get(g.group, (None,))[0]: w, gi = g.weight, g.group
                lab[v.index] = gp[gi] if gi is not None else None
            out.append((V, [tuple(p.vertices) for p in me.polygons], lab, o))
        e.to_mesh_clear()
    return out

def _seen(P): return P.get('human') and P['root'].matrix_world.translation.z > -50 and '_M' in P

def frame(rid, t, figs, cam, scene, fps):
    """called after every posed frame"""
    if MODE == '0' or not rid: return
    if MODE == 'solve': return _note(rid, t, figs, cam, scene, fps)
    _undo(figs)
    if MODE == 'fit': return _fit(rid, t, figs)
    global _DB
    if _DB is None: _DB = json.load(open(FILE))          # no file, no render: without it the hands are back in the thighs
    db = _DB.get(rid)
    if not db: return
    todo = []
    for P in figs:
        l = db.get(P['root'].name)
        if not l or not _seen(P): continue
        for s, t0, hz, c in l:
            lead = 0.06 if P['root'].name in acting.PLAIN else 1e-3      # caseD: solved from 2513 on, but the look out of his eyes opens on 2512: his left hand hopped 44 mm
            if not (t0 - lead <= t <= t0 + (len(c) - 1) / hz + 1.0 / hz): continue
            v = _at(c, (t - t0) * hz)
            if max(abs(x) for x in v) > 1e-4: todo.append((P, s, v))
    if todo: _turn(todo)

def _at(c, x):
    """the turn between the solved moments (a smooth curve through them)"""
    n = len(c); x = min(max(x, 0.0), n - 1.0)
    if n < 2: return c[0]
    i = min(int(x), n - 2); f = x - i; p = [c[min(max(i + j, 0), n - 1)] for j in (-1, 0, 1, 2)]
    return [0.5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f ** 2 + (3 * b - a - 3 * d + e) * f ** 3) for a, b, d, e in zip(*p)]

def _turn(todo):
    """clear.turn for many arms with two scene updates in all, not two per arm"""
    import bpy
    bpy.context.view_layer.update(); _put([(P, s, _limbs(P, s), c) for P, s, c in todo])

def _limbs(P, s):
    """upper arm, forearm, hand and collar bone as posed (needs a fresh scene)"""
    import numpy as np
    pb = P['arm'].pose.bones; B = _kit()._b(P); return [B @ np.array(pb[b + s].matrix) for b in ('upperarm_', 'lowerarm_', 'hand_', 'clavicle_')]

LIMB = ('upperarm_', 'lowerarm_', 'hand_')
def _state(P, s):
    """how arm s stands now: its bones and whether the solver of the pose (IK) holds it"""
    pb = P['arm'].pose.bones
    return [pb[b + s].matrix_basis.copy() for b in LIMB] + [pb['lowerarm_' + s].constraints['IK'].influence, pb['hand_' + s].constraints['Copy Rotation'].influence]

def _undo(figs):
    """a person who sits still is not posed again every frame: take last frame's turn off first, or it adds up (zone7, 23 Dec: the arms
    of the man on the train had gone round into his chest after a second)"""
    for P in figs:
        for s, (was, turned, Ms) in list(P.get('_turned', {}).items()):
            if _state(P, s) == turned:
                pb = P['arm'].pose.bones
                for b, m, M in zip(LIMB, was, Ms): pb[b + s].matrix_basis = m; P['_M'][b + s] = M
                pb['lowerarm_' + s].constraints['IK'].influence, pb['hand_' + s].constraints['Copy Rotation'].influence = was[3:]
                _STILL[P['root'].name] = _STILL.get(P['root'].name, 0) + 1
            del P['_turned'][s]
            if s == 'r' and P.get('hph') is not None and not P.get('_card'):
                import people; people.sync_phone(P)
_STILL = {}

def _put(todo):
    """[(figure, side, its limbs as posed, turn)]"""
    import bpy, numpy as np, act
    from mathutils import Matrix
    clear = _kit()
    for P, s, _, _ in todo:
        old = P.setdefault('_turned', {}).get(s)
        if not old or _state(P, s) != old[1]: P['_turned'][s] = [_state(P, s), None, [P['_M'][b + s].copy() for b in LIMB]]
    for P, s, (U, L, H, C), c in todo:
        S, E, W = U[:3, 3], L[:3, 3], H[:3, 3]; E1, W1, _, Ru, Rl, Rd = clear._turned(np.array(c)[None], S[None], E[None], W[None])
        pb = P['arm'].pose.bones; M0, M = P['M0'], P['_M']; pn = 'clavicle_' + s; prev = Matrix(C.tolist())
        pb['lowerarm_' + s].constraints['IK'].influence = 0.0; pb['hand_' + s].constraints['Copy Rotation'].influence = 0.0
        for b, r3, o in (('upperarm_' + s, Ru[0] @ U[:3, :3], S), ('lowerarm_' + s, Rl[0] @ L[:3, :3], E1[0]), ('hand_' + s, Rd[0] @ H[:3, :3], W1[0])):
            m = np.eye(4); m[:3, :3] = r3; m[:3, 3] = o; m = Matrix(m.tolist()); pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m; prev = m; pn = b; M[b] = m
    bpy.context.view_layer.update()
    for P, s, _, _ in todo: act._keep_wrist(P, s)
    bpy.context.view_layer.update()
    for P, s, _, _ in todo: P['_turned'][s][1] = _state(P, s)
    for P, s, _, _ in todo:
        if s == 'r' and P.get('hph') is not None and not P.get('_card'):
            import people; people.sync_phone(P)          # our phone with its screens follows the hand

def _firm(P, s, cam, scene):
    """1 = the hand must stay where the shot put it (a card on the reader, a phone near enough to read), 0 = the thing may go along
    with the arm: it hangs, or nobody can tell where that phone is to a few centimetres"""
    if s != 'r' or '_hold' not in P: return 1.0
    lift, reach, ear = P['_hold']; k = 1.0 - min(max(-reach / 0.4, 0.0), 1.0); tp = P.get('tap') if P.get('_card') else None
    if tp: k = tp[1]                                   # how far the card has come to the ring
    k = min(max((k - 0.5) / 0.45, 0.0), 1.0)          # on its way up it may still go round the body
    if tp: return k
    if not P['root'].name.endswith('_you'): return 0.0          # only her phone is ever read; a passer-by's goes with the arm, also close to the camera
    d = max(-(cam.matrix_world.inverted() @ (P['arm'].matrix_world @ P['arm'].pose.bones['hand_r'].head)).z, 0.05)
    big = 0.18 * cam.data.lens / cam.data.sensor_width * 1920.0 / d          # length of the hand on a 1920 wide picture
    return k * min(max((big - 60.0) / 60.0, 0.0), 1.0)

# ---------------------------------------------------------------- working it out (cloud only)
def _note(rid, t, figs, cam, scene, fps):
    import bpy, numpy as np, checks, atexit
    from bpy_extras.object_utils import world_to_camera_view as w2c
    clear = _kit(); bpy.context.view_layer.update()
    if not _REC: atexit.register(_solve_all)
    fr = int(round(t * fps)); figs = [P for P in figs if _seen(P)]
    if not figs: _REC.setdefault(rid, {}); return
    things = [o for o in scene.objects if o.type == 'MESH' and o.name.startswith(THINGS) and not o.hide_render and len(o.data.polygons) < 3000]
    T = clear._meshes(things, clear._arms(figs)) if things else ()
    for P in figs:
        P['_pin'] = {s: 1.5 * _firm(P, s, cam, scene) for s in 'lr' if checks._held(P, s) is not None}; P['_in'] = {}
        mw = P['arm'].matrix_world; pb = P['arm'].pose.bones; see = {}
        pov = (mw @ pb['head'].tail - cam.matrix_world.translation).length < 0.5          # we look out of this figure's eyes: arm and phone are framed as they are
        if pov: P['_pin'] = {'l': 2.0, 'r': 2.0}
        for s in 'lr':
            q = [w2c(scene, cam, mw @ p) for p in (pb['lowerarm_' + s].head, pb['hand_' + s].head, pb['hand_' + s].tail)]
            see[s] = not pov and any(v.z > 0.05 and -0.1 < v.x < 1.1 and -0.1 < v.y < 1.1 for v in q)
        near = np.array(P['body'].matrix_world.translation)
        rec = dict(clear._read(P, clear._profile(P)[0]), T=[x[:3] for x in T if np.abs(x[2][:2, 3] - near[:2]).max() < 1.5], B=np.array(P['body'].matrix_world))
        _REC.setdefault(rid, {}).setdefault(P['root'].name, (P, {}))[1][fr] = (rec, see)

def _solve_all():
    import numpy as np, time
    clear = _kit(); out = {}; hz = 30.0 / STEP; t0 = time.time()
    for rid, F in _REC.items():
        out[rid] = {}
        for nm, (P, fr) in F.items():
            ks = sorted(fr); runs = [[ks[0]]]
            for k in ks[1:]:
                if k - runs[-1][-1] <= STEP: runs[-1].append(k)
                else: runs.append([k])
            for run in runs:
                if len(run) < 4: continue
                rec = [fr[k][0] for k in run]
                for s in 'lr':
                    if not any(fr[k][1][s] for k in run): continue          # never in the picture
                    prof = clear._profile(P); b = clear.depth(rec, s, *prof, np.zeros((len(rec), 5))); c = clear.solve(rec, s, *prof)
                    if c is None or np.abs(c).max() < MIN: continue
                    a = clear.depth(rec, s, *prof, c)
                    out[rid].setdefault(nm, []).append([s, round(run[0] / 30.0, 4), hz, [[round(float(x), 4) for x in r] for r in c]])
                    print('ARMS %s %s %s %.2f-%.2f inside %.0f -> %.0f mm, turn up to %.0f deg' % (rid, nm, s, run[0] / 30, run[-1] / 30, b.max() * 1000, a.max() * 1000, math.degrees(np.abs(c).max())), flush=True)
        clear._TREE.clear()
    with open(os.environ['DA_ARMS_OUT'], 'w') as fh: json.dump(out, fh)
    print('ARMS solved in %.0f s' % (time.time() - t0), flush=True)

# ---- second pass: only as far as the real clothes need. The solver knows each body as its rest pose, clothes and all; a suit
# jacket stands off the thighs there, so a hand on a lap was lifted into the air (the lady on the seat, 2:33).
FIT = (0.0, 0.2, 0.35, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0); TOL = 0.008          # shares of the turn that are tried; how deep a resting hand may press (m)
_SHARE = {}; _LAB = {}; _SUB = {}
def _fit(rid, t, figs):
    import bpy, atexit
    global _DB
    if _DB is None: _DB = json.load(open(os.environ['DA_ARMS_IN'])); atexit.register(_fit_done)
    bpy.context.view_layer.update(); by = {P['root'].name: P for P in figs if _seen(P)}; todo = []
    for nm, l in _DB.get(rid, {}).items():
        if nm not in by: continue
        for k, (s, t0, hz, c) in enumerate(l):
            if t0 - 1e-3 <= t <= t0 + (len(c) - 1) / hz + 1e-3: todo.append(((rid, nm, k), by[nm], s, _limbs(by[nm], s), _at(c, (t - t0) * hz)))
    best = {}
    for f in FIT:
        left = [x for x in todo if x[0] not in best or best[x[0]][1] > TOL]
        if not left: break
        _put([(P, s, L, [f * v for v in c]) for _, P, s, L, c in left])
        for k, P, s, L, c in left:
            d = depth(P, s)
            if k not in best or d < best[k][1] - 0.001: best[k] = (f, d)
    for k, (f, d) in best.items(): _SHARE.setdefault(k, []).append((t, f, d))

def depth(P, s):
    """metres that forearm and hand s are inside the figure's own legs, body, head or other arm, on the meshes as rendered
    (checks.arm_through of media main ba800a4, with the parts of each mesh kept)"""
    import bpy, numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); own = []
    for o in P['own']:
        if o.type != 'MESH' or o.hide_render or not o.vertex_groups: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices); k = (o.name, n, len(me.polygons))
        if n:
            V = np.empty(n * 3); me.vertices.foreach_get('co', V); mw = np.array(e.matrix_world); V = V.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; own.append((k, V))
        e.to_mesh_clear()
        if n and k not in _LAB: _LAB[k] = next(x[1:3] for x in _own_mesh(dict(own=[o]), dg))
    pts = []
    for k, V in own:
        F, lab = _LAB[k]; q = (k, s, 'pts')
        if q not in _SUB: _SUB[q] = np.array([i for i, l in enumerate(lab) if l and l[1] == s and l[0] == 'arm' and l[2] != 'upperarm'], int)
        pts.append(V[_SUB[q]])
    pts = np.concatenate(pts); pts = pts[::max(1, len(pts) // 400)]; lo, hi = pts.min(0) - 0.002, pts.max(0) + 0.002; deep = 0.0
    for part, side in (('leg', 'l'), ('leg', 'r'), ('body', ''), ('head', ''), ('arm', 'r' if s == 'l' else 'l')):
        V_, F_, n = [], [], 0
        for k, V in own:
            F, lab = _LAB[k]; q = (k, part, side)
            if q not in _SUB:
                ok = [bool(l) and l[0] == part and (not side or l[1] == side) for l in lab]; f = [x for x in F if all(ok[i] for i in x)]; ix = sorted({i for x in f for i in x}); mp = {i: j for j, i in enumerate(ix)}
                _SUB[q] = (np.array(ix, int), [tuple(mp[i] for i in x) for x in f])
            ix, f = _SUB[q]
            if f: V_.append(V[ix]); F_ += [tuple(i + n for i in x) for x in f]; n += len(ix)
        if not F_: continue
        W = np.concatenate(V_)
        if (W.max(0) < lo).any() or (W.min(0) > hi).any(): continue
        tree = BVHTree.FromPolygons(W.tolist(), F_)
        for p in pts[((pts > W.min(0)) & (pts < W.max(0))).all(1)].tolist():
            p = Vector(p); h = tree.find_nearest(p, 0.15)
            if h[0] is None or h[3] <= deep or (p - h[0]).dot(h[1]) > 0.0: continue
            m = 0
            for r in _rays():
                q = tree.ray_cast(p, r, 0.6); m += q[0] is not None and q[1].dot(r) > 0.0
            if m >= 11: deep = h[3]          # really inside: nearly every way out meets an inner side first
    return deep

def _rays(_r=[]):
    from mathutils import Vector
    if not _r: _r += [Vector(v).normalized() for v in [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] + [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]]
    return _r

def _fit_done():
    """the shares become one calm curve per arm, never under what a moment needs, and go into the turns"""
    import numpy as np
    out = {}
    for rid, F in _DB.items():
        for nm, l in F.items():
            for k, (s, t0, hz, c) in enumerate(l):
                r = _SHARE.get((rid, nm, k))
                if not r: continue
                tt = np.array([x[0] for x in r]); ff = np.array([x[1] for x in r]); x = t0 + np.arange(len(c)) / hz
                top = np.array([ff[np.abs(tt - u) <= 0.45].max(initial=float(np.interp(u, tt, ff))) for u in x])          # the most that is needed within half a second
                w = np.exp(-0.5 * (np.arange(-int(hz), int(hz) + 1) / (0.2 * hz)) ** 2); w /= w.sum(); n = len(w) // 2; top = np.convolve(np.pad(top, n, mode='edge'), w, 'valid')
                c2 = np.array(c) * top[:, None]
                print('ARMFIT %s %s %s %.2f-%.2f share %.2f-%.2f left inside %.0f mm' % (rid, nm, s, x[0], x[-1], top.min(), top.max(), 1000 * max(q[2] for q in r)), flush=True)
                if np.abs(c2).max() < MIN: continue
                out.setdefault(rid, {}).setdefault(nm, []).append([s, t0, hz, [[round(float(v), 4) for v in q] for q in c2]])
        out.setdefault(rid, {})
    with open(os.environ['DA_ARMS_OUT'], 'w') as fh: json.dump(out, fh)

def _more(full, fitted, hits, out, mm=12.0):
    """third step: the second pass looks five times a second, and a hand that swings past a thigh can dip into it in between.
    hits = {render id|figure|side|part: [[t, mm], ...]} of a check of every frame; there the whole turn of the first pass comes back"""
    A, B, H = (json.load(open(f)) for f in (full, fitted, hits)); n = 0
    for rid, F in A.items():
        for nm, l in F.items():
            for s, t0, hz, c in l:
                bad = [x[0] for k, v in H.items() if k.split('|')[:3] == [rid, nm, s] and k.split('|')[3].split('_')[0] in ('leg', 'body', 'arm', 'head') for x in v if x[1] >= mm and t0 - 0.05 <= x[0] <= t0 + len(c) / hz]
                if not bad: continue
                L = B.setdefault(rid, {}).setdefault(nm, []); b = next((x for x in L if x[0] == s and abs(x[1] - t0) < 0.01), None)
                if b is None: b = [s, t0, hz, [[0.0] * 5 for _ in c]]; L.append(b)
                for i in range(len(c)):
                    d = min(abs(t0 + i / hz - t) for t in bad); w = min(max((0.5 - d) / 0.35, 0.0), 1.0); w = w * w * (3 - 2 * w)
                    b[3][i] = [round(p + (q - p) * w, 4) for p, q in zip(b[3][i], c[i])]
                n += 1; print('ARMMORE', rid, nm, s, '%d frames from %.2f s' % (len(bad), min(bad)))
    with open(out, 'w') as fh: json.dump(B, fh)
    return n

if __name__ == '__main__' and len(sys.argv) == 6 and sys.argv[1] == 'more': _more(*sys.argv[2:])
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'join':
    db = json.load(open(FILE)) if os.path.exists(FILE) else {}
    for f in sys.argv[2:]: db.update(json.load(open(f)))
    with open(FILE, 'w') as fh: json.dump({k: db[k] for k in sorted(db)}, fh, separators=(',', ':'), sort_keys=True)
    print(len(db), 'render ids,', sum(len(l) for v in db.values() for l in v.values()), 'arms')
