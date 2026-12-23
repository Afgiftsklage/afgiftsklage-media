"""pipeline3d/humans/clear.py: arms don't go through anything of their owner (Mads, 23 Dec 2026: "make it so arms can't go through
anything. They went through the legs when bending down to the dog").

    pose = clear.keep(pose, [her, him], seconds, things=[pole, bag, D['body']])      one line at the end of a shot: pose(t) is the shot's own pose function (all of it:
                                  bodies, holds, props), the figures, how long the shot is. From then on pose(t) puts a forearm or a
                                  hand that would be inside a thigh, a shin, the trunk or the head beside it instead. things = mesh objects near the
                                  arms that they must not go through either (closed meshes; a dog from dog.py may move and bend).

How: at the first call the whole shot is posed once (12 times a second, about 0.1 s each) and the smallest turn of each arm is found
that keeps it out of the body AND changes slowly: solved for all moments together, because an arm that is pushed out frame by frame
jerks (it did: 10-50 cm kinks). A frame is then posed as before plus its bit of that turn, so frames can still be posed in any order.
An arm that is never inside anything is not touched at all.

    P['_pin'] = {'l': 0..2}       this frame's hands that must stay where they are (on a reader, a pole, a card that two people hold):
                                  only the elbow swings out. Set by the hold after the body is posed; act.apply empties it.
    P['_in'] = {'l': wrist}       (body space) a hand that is meant to be inside: hands.pocket() sets it.

The body is measured once per figure, clothes included (rest pose): around each bone the distance of the outermost cloth in 16
directions and 10 slices. checks.arm_through() measures the result on the real meshes, test/through_test.py runs it over the shots."""
import math
import numpy as np

BODY = {'thigh_l': ('leg_l', 0.0, 'calf_l'), 'thigh_r': ('leg_r', 0.0, 'calf_r'), 'calf_l': ('leg_l', 0.0, 'foot_l'), 'calf_r': ('leg_r', 0.0, 'foot_r'), 'pelvis': ('torso', -0.10, 'spine_01'),
        'spine_01': ('torso', 0.0, 'spine_02'), 'spine_02': ('torso', 0.0, 'spine_03'), 'spine_03': ('torso', 0.0, 'neck_01'), 'head': ('torso', -0.08, 0.20)}      # bone: which surface, from where to where along it (m, or the next joint)
NA, NS = 16, 10
DEBUG = False
WEIGHT = 4.0                # how much a point inside counts against moving the arm
GAP = 0.004                 # the skin stays this far off the cloth (m)
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')

def _frame(P, bone):
    m = np.array(P['M0'][bone]); return m[:3, :3], m[:3, 3]

def _profile(P):
    """{bone: (y0, y1, radii (NS, NA))} in the bone's own rest frame, y along the bone; and the forearm's thickness. Read once from
    the figure as rendered (clothes on, hidden skin off), standing in its rest pose."""
    c = P.get('_clear')
    if c is not None: return c
    import bpy, checks
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    a = P['arm']; old = a.data.pose_position; a.data.pose_position = 'REST'
    try:
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); sets = checks._own_mesh(P, dg); W = np.array(a.matrix_world.inverted()); W = np.array(P['arm'].matrix_basis) @ W
    finally: a.data.pose_position = old; bpy.context.evaluated_depsgraph_get().update()
    def surf(keep):
        V_, F_, k = [], [], 0
        for V, F, lab, o in sets:
            ok = [bool(l) and keep(l) for l in lab]; f = [q for q in F if all(ok[i] for i in q)]
            if f: V_.append(V @ W[:3, :3].T + W[:3, 3]); F_ += [tuple(i + k for i in q) for q in f]; k += len(V)
        return BVHTree.FromPolygons([tuple(v) for v in np.concatenate(V_)], F_)
    def cast(tree, R, o, y0, y1, ns, far):
        T = np.full((ns, NA), np.nan)
        for s in range(ns):
            p = Vector(o + R[:, 1] * (y0 + (y1 - y0) * s / (ns - 1)))
            for t in range(NA):
                a_ = 2 * math.pi * t / NA; d = Vector(R[:, 0] * math.cos(a_) + R[:, 2] * math.sin(a_)); q, g = p, 0.0
                for _ in range(12):                              # the outermost layer
                    h = tree.ray_cast(q + d * 1e-4, d, far - g)
                    if h[0] is None: break
                    g = (h[0] - p).dot(d); T[s, t] = g; q = h[0]
        for s in range(ns):                                      # gaps: from the neighbours round the bone, else the slice next door
            ok = ~np.isnan(T[s])
            if 4 <= ok.sum() < NA: i = np.arange(NA); T[s] = np.interp(i, np.concatenate([i[ok] - NA, i[ok], i[ok] + NA]), np.tile(T[s][ok], 3))
        good = [s for s in range(ns) if not np.isnan(T[s]).any()]
        for s in range(ns):
            if s not in good: T[s] = T[min(good, key=lambda g: abs(g - s))] if good else 0.0
        return 0.5 * T + 0.25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1))
    k = P['leg'] / 0.9; tree = {'torso': surf(lambda l: l[0] in ('body', 'head')), 'leg_l': surf(lambda l: l[0] == 'leg' and l[1] == 'l' and l[2] in ('thigh', 'calf')), 'leg_r': surf(lambda l: l[0] == 'leg' and l[1] == 'r' and l[2] in ('thigh', 'calf'))}; out = {}
    for b, (w, y0, y1) in BODY.items():
        R, o = _frame(P, b); y1 = y1 * k if not isinstance(y1, str) else float((np.array(P['M0'][y1].translation) - o) @ R[:, 1]); out[b] = (y0 * k, y1, cast(tree[w], R, o, y0 * k, y1, NS, 0.30 * k))
    thick = {}
    for s in 'lr':
        R, o = _frame(P, 'lowerarm_' + s); L = float(np.linalg.norm(np.array(P['M0']['hand_' + s].translation) - o)); at = np.linspace(0.15, 1.0, 6)
        T = cast(surf(lambda l: l[1] == s and l[2] == 'lowerarm'), R, o, 0.15 * L, 0.93 * L, 6, 0.12 * k); thick[s] = (at, np.median(T, 1))
    P['_clear'] = (out, thick); return P['_clear']

PARTS = ('thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'head')

def _inside(prof, X, pts, rad, parts):
    """how deep points (K moments, n, 3) of radius rad (n) are inside the body: depth (K, n), way out (K, n, 3). X[bone] = (R (K, 3, 3),
    o (K, 3)); parts = [(bone, factor (K, n) or 1.0)]: a factor takes a part away for some points at some moments (a pocket)."""
    push = np.zeros(pts.shape); deep = np.zeros(pts.shape[:2])
    for b, f in parts:
        R, o = X[b]; y0, y1, T = prof[b]; q = np.einsum('kni,kij->knj', pts - o[:, None], R); h = (y1 - y0) / (NS - 1); s = (q[..., 1] - y0) / h; r = np.hypot(q[..., 0], q[..., 2]); a = (np.arctan2(q[..., 2], q[..., 0]) / (2 * math.pi) * NA) % NA
        s_ = np.clip(s, 0, NS - 1.0001); i = s_.astype(int); fs = s_ - i; j = a.astype(int) % NA; fa = a - a.astype(int); j1 = (j + 1) % NA
        g = (T[i, j] * (1 - fa) + T[i, j1] * fa) * (1 - fs) + (T[i + 1, j] * (1 - fa) + T[i + 1, j1] * fa) * fs
        over = np.maximum(np.maximum(-s, s - (NS - 1)), 0.0) * h; end = np.sqrt(np.maximum(1.0 - (over / 0.05) ** 2, 0.0))          # the part's ends are rounded off over 5 cm
        d = np.maximum((g * end + rad * (end > 0) - r) * f, 0.0)
        if not d.any(): continue
        out = np.einsum('kni,kji->knj', np.stack([q[..., 0], 0 * r, q[..., 2]], -1) / np.maximum(r, 1e-6)[..., None], R)
        push += out * (d * d)[..., None]; deep = np.maximum(deep, d)
    return deep, push / np.maximum(np.linalg.norm(push, axis=2), 1e-12)[..., None]

SWING = 0.5                 # a hand pinned with 2 instead of 1: its elbow hardly swings either (a wrist at its limit would take the fingers off a card)
SINK = 0.012                # an arm may press this far into a thing: sleeves and fur give way
def _meshes(things, near):
    """the things of one moment as numbers: [(vertices, triangles, object -> world, name)]; a rigid mesh keeps the same two arrays, of one
    that bends (a dog) only what is near the arms counts. near = points along the arms, in the world"""
    import bpy
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in things:
        if o.hide_render: continue
        rigid = not any(m.type in ('ARMATURE', 'HOOK', 'MESH_DEFORM', 'SURFACE_DEFORM', 'LATTICE') for m in o.modifiers) and o.data.shape_keys is None and len(o.data.vertices) < 5000
        k = (o.name, o.data.name); M = np.array(o.matrix_world)
        if not (rigid and k in _RIGID):
            e = o.evaluated_get(dg); me = e.to_mesh(); V = np.empty(3 * len(me.vertices)); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
            if k not in _RIGID or len(_RIGID[k][0]) != len(V): me.calc_loop_triangles(); F = np.empty(3 * len(me.loop_triangles), int); me.loop_triangles.foreach_get('vertices', F); _RIGID[k] = (V, F.reshape(-1, 3))
            e.to_mesh_clear()
        F = _RIGID[k][1]
        if not rigid:
            q = V @ M[:3, :3].T + M[:3, 3]; lo, hi = q.min(0) - 0.1, q.max(0) + 0.1; n = near[((near > lo) & (near < hi)).all(1)]
            if not len(n): continue
            F = F[(np.linalg.norm(q[F[:, 0]][:, None] - n[None, ::3], axis=2).min(1) < 0.16)]
            if not len(F): continue
            u, F = np.unique(F, return_inverse=True); V = V[u]; F = F.reshape(-1, 3)
        else: V = _RIGID[k][0]
        out.append((V, F, M, o.name))
    return out
_RIGID = {}; _TREE = {}
def _arms(figs):
    p = []
    for P in figs:
        A = P['arm']
        for s in 'lr': e, w = (np.array(A.matrix_world @ A.pose.bones[b + s].head) for b in ('lowerarm_', 'hand_')); h = np.array(A.matrix_world @ A.pose.bones['middle_01_' + s].head); p.append(np.concatenate([e + (w - e) * np.linspace(0, 1, 13)[:, None], w + (h - w) * np.linspace(0.2, 2, 9)[:, None]]))
    return np.concatenate(p)
def _held(P, figs=()):
    """names of the things a figure has in its hands; and the small ones anyone else holds out: a hand that takes a card must reach it"""
    import bpy
    small = {n for Q in figs if Q is not P for n in _held(Q) if max(bpy.data.objects[n].dimensions) < 0.25} if figs else set()
    return small | {o.name for objs, _ in P.get('held', {}).values() for o in (objs if isinstance(objs, (list, tuple)) else [objs]) if o is not None}

class _Things:
    """how deep points are in the things around, at each moment"""
    def __init__(self, rec, rad):
        self.rad = rad - SINK; self.k = []
        from mathutils.bvhtree import BVHTree
        for r in rec:
            l = []
            for V, F, M in r.get('T', ()):
                if id(V) not in _TREE: _TREE[id(V)] = (V, BVHTree.FromPolygons(V.tolist(), F.tolist()), V.min(0), V.max(0))
                l.append(_TREE[id(V)][1:] + (np.linalg.inv(M) @ r['B'],))
            self.k.append(l)
    def deep(self, p, w):
        """p (K, n, 3) body space, w (K, n) how much each point counts -> depth, way out"""
        from mathutils import Vector
        d = np.zeros(p.shape[:2]); out = np.zeros(p.shape)
        for k, l in enumerate(self.k):
            for tr, lo, hi, M in l:
                sc = float(np.linalg.norm(M[:3, 0])); q = p[k] @ M[:3, :3].T + M[:3, 3]; m = (self.rad + 0.001) * sc; m = np.maximum(m, 0.001 * sc)[:, None]
                for i in np.flatnonzero(((q > lo - m) & (q < hi + m)).all(1) & (w[k] > 0.01)):
                    v = Vector(q[i]); h = tr.find_nearest(v, 0.25 * sc)
                    if h[0] is None: continue
                    g = v - h[0]; inside = g.dot(h[1]) < 0; x = (g.length if inside else -g.length) / sc + self.rad[i]
                    if x <= 0 or (inside and g.length > 0.12 * sc): continue
                    n = np.array(-g if inside else g); n = n if np.linalg.norm(n) > 1e-7 else np.array(h[1]); n = _unit(n @ (M[:3, :3] / sc)); x *= w[k, i]      # (back to body space: the turn's transpose)
                    if x > d[k, i]: d[k, i] = x; out[k, i] = n
        return d, out

def _rots(v):
    """rotation vectors (K, 3) -> matrices (K, 3, 3)"""
    a = np.linalg.norm(v, axis=1); u = v / np.maximum(a, 1e-12)[:, None]; K = np.zeros((len(v), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -u[:, 2], u[:, 1], u[:, 2], -u[:, 0], -u[:, 1], u[:, 0]
    return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * K @ K

def _unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def _turned(c, S, E, W, F=None):
    """the arm (S, E, W: (K, 3), hand points F (K, m, 3)) after the turn c (K, 5): about the shoulder (3), the elbow's hinge, the swing of
    the elbow round the line shoulder-wrist. -> E, W, F and the rotations of the upper arm, the forearm and the hand"""
    Rs = _rots(_unit(W - S) * c[:, 4:5]); E1 = S + np.einsum('kij,kj->ki', Rs, E - S)
    Rh = _rots(_unit(np.cross(E1 - S, W - E1)) * c[:, 3:4]); W1 = E1 + np.einsum('kij,kj->ki', Rh, W - E1); Rw = _rots(c[:, :3])
    at = lambda p: S + np.einsum('kij,kj->ki', Rw, p - S); F2 = None
    if F is not None: F2 = E1[:, None] + np.einsum('kij,knj->kni', Rh, F - E1[:, None]); F2 = S[:, None] + np.einsum('kij,knj->kni', Rw, F2 - S[:, None])
    return at(E1), at(W1), F2, Rw @ Rs, Rw @ Rh @ Rs, Rw @ Rh

def _b(P):
    a = P['arm']; return np.array(a.matrix_basis if a.parent is P['body'] else P['body'].matrix_world.inverted() @ a.matrix_world)

def _read(P, prof):
    """one moment of a figure as numbers (body space)"""
    B = _b(P); pb = P['arm'].pose.bones; get = lambda b: B @ np.array(pb[b].matrix); r = {'X': {b: get(b) for b in prof}}
    for s in 'lr':
        F = []
        for f in FINGERS:
            for j in ((1, 3) if f != 'thumb' else (2, 3)):
                n = '%s_0%d_%s' % (f, j, s); F.append(get(n)[:3, 3])
                if j == 3: F.append(B[:3, :3] @ np.array(pb[n].tail) + B[:3, 3])
        q = (P.get('_in') or {}).get(s); S, E, W = (get(b + s)[:3, 3] for b in ('upperarm_', 'lowerarm_', 'hand_'))
        r[s] = (S, E, W, np.array(F), min(max((P.get('_pin') or {}).get(s, 0.0), 0.0), 2.0), 0.0 if q is None else 1.0 - min(max((float(np.linalg.norm(W - np.array(q))) - 0.095) / 0.055, 0.0), 1.0))
    return r

class _Arm:
    """the points of arm s over all moments rec, and how deep they are in the body after the turns c"""
    def __init__(self, rec, s, prof, thick):
        st = lambda i: np.array([r[s][i] for r in rec]); self.S, self.E, self.W, self.F, self.pin, self.pocket = (st(i) for i in range(6)); self.prof = prof
        self.X = {b: (np.array([r['X'][b][:3, :3] for r in rec]), np.array([r['X'][b][:3, 3] for r in rec])) for b in prof}; self.at, th = thick[s]; m = self.F.shape[1]
        self.rad = np.concatenate([th, np.full(m, 0.009)]) + GAP; out = self.pocket[:, None] * np.concatenate([self.at > 0.5, np.ones(m, bool)]); o = 'thigh_' + ('r' if s == 'l' else 'l')
        self.th = _Things(rec, self.rad - GAP) if any(r.get('T') for r in rec) else None; self.wt = np.ones((len(rec), len(self.at) + m))
        self.parts = [(b, 1.0 if b == o else 1.0 - out) for b in PARTS if b in prof]
    def pts(self, c): E1, W1, F1, _, _, _ = _turned(c, self.S, self.E, self.W, self.F); return np.concatenate([E1[:, None] + (W1 - E1)[:, None] * self.at[None, :, None], F1], 1)
    def deep(self, p):
        d, n = _inside(self.prof, self.X, p, self.rad, self.parts)
        if self.th is None: return d, n
        d2, n2 = self.th.deep(p, self.wt); return np.maximum(d, d2), _unit(n * (d * d)[..., None] + n2 * (d2 * d2)[..., None])
def depth(rec, s, prof, thick, c):
    """metres inside, per moment, after the turns c (the skin's GAP to the cloth not counted)"""
    a = _Arm(rec, s, prof, thick); a.rad = a.rad - GAP; return a.deep(a.pts(c))[0].max(1)

def solve(rec, s, prof, thick, smooth=0.3, rounds=14):
    """the turns (K, 5) that keep arm s out of the body over all moments rec, or None if it never is inside. An arm deep in a leg can
    leave it on either side: if the short way does not get it out, the way round the outside and the inside are tried too."""
    r = _solve(rec, s, prof, thick, smooth, rounds)
    if r is None or r[2] < 0.012: return None if r is None else r[1]
    dp = depth(rec, s, prof, thick, np.zeros((len(rec), 5))); free = np.array([1.0 - min(max(m[s][4], m[s][5]) / 0.3, 1.0) for m in rec])
    for wide in (4.0, 9.0):
        x = np.exp(-0.5 * (np.arange(-24, 25) / wide) ** 2); u = np.minimum(np.convolve((dp > 0.015) * 1.0, x, 'same' if len(rec) >= 49 else 'full')[-len(rec) - (0 if len(rec) >= 49 else 24):][:len(rec)] / 3.0, 1.0) * free
        for a in (0.4, -0.4, 0.8, -0.8, 1.3):
            c0 = np.zeros((len(rec), 5)); c0[:, 0] = a * u; q = _solve(rec, s, prof, thick, smooth, rounds, c0)
            if DEBUG: print('   start %.1f: cost %.3f, inside %.0f mm (best so far %.3f, %.0f)' % (a, q[0], q[2] * 1000, r[0], r[2] * 1000))
            if q[0] < 0.85 * r[0]: r = q
    return r[1]

def _band(H, g, b=10):
    """H x = g for a matrix with nothing further than b from its diagonal: block by block (a full solve of 600 x 600 took all cores)"""
    n = len(g); i = list(range(0, n, b)); C = []; y = []
    for k, a in enumerate(i):
        e = min(a + b, n); D = H[a:e, a:e]; r = g[a:e]
        if k: L = H[a:e, a - b:a]; D = D - L @ C[-1]; r = r - L @ y[-1]
        q = np.linalg.solve(D, np.column_stack([H[a:e, e:min(e + b, n)], r])); C.append(q[:, :-1]); y.append(q[:, -1])
    x = [y[-1]]
    for k in range(len(i) - 2, -1, -1): x.insert(0, y[k] - C[k] @ x[0])
    return np.concatenate(x)

def _solve(rec, s, prof, thick, smooth, rounds, c=None):
    a = _Arm(rec, s, prof, thick); K = len(rec); S, E, W, pin, pocket, pts = a.S, a.E, a.W, a.pin, a.pocket, a.pts; n = len(a.rad); c0 = c; c = np.zeros((K, 5))
    p = pts(c); d, nr = a.deep(p)
    if d.max() < 0.002: return None
    if c0 is not None: c = c0.copy(); p = pts(c); d, nr = a.deep(p)
    hold = np.minimum(np.maximum(pin, pocket), 1.0); keep = np.empty((K, 5)); keep[:, :3] = (0.004 + 40.0 * hold ** 2)[:, None]; keep[:, 3] = 0.008 + 40.0 * hold ** 2; keep[:, 4] = 0.006 + SWING * np.maximum(pin - 1.0, 0.0)
    D = np.zeros((max(K - 2, 0), K)); i = np.arange(max(K - 2, 0)); D[i, i] = 1; D[i, i + 1] = -2; D[i, i + 2] = 1; D1 = np.zeros((K - 1, K)); i = np.arange(K - 1); D1[i, i] = -1; D1[i, i + 1] = 1
    sm = np.kron(smooth * D.T @ D + 0.02 * smooth * D1.T @ D1, np.eye(5)); best = None
    bend = np.arccos(np.clip((_unit(E - S) * _unit(W - E)).sum(1), -1, 1))
    for it in range(rounds):
        J = np.empty((K, n, 5))
        for j in range(5): e = c.copy(); e[:, j] += 1e-3; J[:, :, j] = ((pts(e) - p) * nr).sum(2) / 1e-3
        w = (d > 0) * WEIGHT; AA = np.einsum('kni,knj,kn->kij', J, J, w); g = np.einsum('kni,kn->ki', J, w * d); H = sm.copy()
        for k in range(K): H[5 * k:5 * k + 5, 5 * k:5 * k + 5] += AA[k] + np.diag(keep[k])
        H[np.arange(5 * K), np.arange(5 * K)] += 0.01; step = _band(H, g.ravel() - (sm @ c.ravel() + (keep * c).ravel())).reshape(K, 5); m = np.abs(step).max(); c = c + step * min(1.0, 0.35 / max(m, 1e-9))
        c[:, 3] = np.clip(c[:, 3], -np.maximum(bend - 0.08, 0.0), np.maximum(2.4 - bend, 0.0)); p = pts(c); d, nr = a.deep(p); v = c.ravel(); e = float(WEIGHT * (d ** 2).sum() + v @ sm @ v + (keep * c * c).sum())
        if best is None or e < best[0]: best = (e, c.copy(), float(d.max()))
        if m < 0.002: break
    return best

def turn(P, s, c):
    """turn arm s of the posed figure by c (5 numbers of solve())"""
    import bpy, act
    from mathutils import Matrix
    pb = P['arm'].pose.bones; B = _b(P); M0, M = P['M0'], P['_M']; get = lambda b: B @ np.array(pb[b].matrix); U, L, H, C = (get(b + s) for b in ('upperarm_', 'lowerarm_', 'hand_', 'clavicle_')); S, E, W = U[:3, 3], L[:3, 3], H[:3, 3]
    E1, W1, _, Ru, Rl, Rd = _turned(np.array(c)[None], S[None], E[None], W[None]); pn = 'clavicle_' + s; prev = Matrix(C.tolist())
    pb['lowerarm_' + s].constraints['IK'].influence = 0.0; pb['hand_' + s].constraints['Copy Rotation'].influence = 0.0
    for b, r3, o in (('upperarm_' + s, Ru[0] @ U[:3, :3], S), ('lowerarm_' + s, Rl[0] @ L[:3, :3], E1[0]), ('hand_' + s, Rd[0] @ H[:3, :3], W1[0])):
        m = np.eye(4); m[:3, :3] = r3; m[:3, 3] = o; m = Matrix(m.tolist()); pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m; prev = m; pn = b; M[b] = m
    bpy.context.view_layer.update(); act._keep_wrist(P, s); bpy.context.view_layer.update()

ON = True                   # clear.ON = False: arms as posed (to compare)
class keep:
    """see the top of the file. pose = clear.keep(pose, figures, seconds, start=0.0); pose(t) as before. hz: moments a second that are solved."""
    def __init__(self, pose, figs, seconds, start=0.0, hz=12.0, things=()):
        self.raw = pose; self.figs = list(figs.values()) if isinstance(figs, dict) else list(figs); self.a = start; self.n = max(int(math.ceil(seconds * hz)) + 1, 4); self.hz = hz; self.things = list(things); self.c = None
    def plan(self):
        import bpy
        rec = [[] for _ in self.figs]; on = [None] * len(self.figs)
        for k in range(self.n):
            for P in self.figs: P['_pin'] = {}; P['_in'] = {}
            self.raw(self.a + k / self.hz); bpy.context.view_layer.update()
            T = _meshes(self.things, _arms(self.figs)) if self.things else ()
            for i, P in enumerate(self.figs):
                if P.get('act') is None or '_M' not in P: rec[i].append(None); continue
                held = _held(P, self.figs); rec[i].append(dict(_read(P, _profile(P)[0]), T=[x[:3] for x in T if x[3] not in held], B=np.array(P['body'].matrix_world)))
        self.c = []; _TREE.clear()
        for i, P in enumerate(self.figs):
            if any(r is None for r in rec[i]): continue
            for s in 'lr':
                c = solve(rec[i], s, *_profile(P))
                if c is not None: self.c.append((P, s, c))
    def at(self, c, t):
        x = min(max((t - self.a) * self.hz, 0.0), self.n - 1.0); i = min(int(x), self.n - 2); f = x - i; p = [c[min(max(i + j, 0), self.n - 1)] for j in (-1, 0, 1, 2)]
        return 0.5 * (2 * p[1] + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f ** 2 + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)
    def __call__(self, t):
        import bpy
        if not ON: return self.raw(t)
        if self.c is None: self.plan()
        r = self.raw(t); bpy.context.view_layer.update()
        for P, s, c in self.c:
            v = self.at(c, t)
            if float(np.abs(v).max()) > 1e-4 and P.get('act') is not None: turn(P, s, v)
        return r
