"""pipeline3d/humans/waiting.py: people who stand, sit and wait, alone and in groups (22 Dec 2026, on act.py).

A waiting person is built from calm stretches of real capture (CMU "standing still", "wait for bus", "sitting in chair",
"conversation"), strung together in an order drawn from a seed. Where one stretch ends and the next has the feet
elsewhere, the person shifts the weight and takes one or two small steps; arms, head and eyes are laid on top (a phone,
a hand in the pocket, hands together, a look down the road). Every frame can be posed in any order.

    import human, waiting
    P = human.build('him', 'pax_m'); human.tune_poles(P); human.add_phone(P, 'r')
    w = waiting.stand(P, (x, y), face, 20.0, mood='phone', seed=3, look=dict(bus=(8, 3, 1.4), near=[other_P]))
    w.pose(P, t)                                             # every frame; nothing else needed (eyes and blinks included)
    s = waiting.sit(P, seat_point, face, 20.0, mood='calm', seed=5)          # seat_point as human.sit(): on the cushion
    a, b = waiting.talk(Pa, Pb, (x, y), face, 20.0, seed=1)                  # two people facing each other, 1.05 m apart
    sw = waiting.Sway(20.0, seed=2)                                          # a bus that sways: the same sw for everybody
    waiting.stand(P, xy, face, 20.0, sway=sw, rail=('l', (x, y, z)));  waiting.sit(P, seat, face, 20.0, sway=sw)

mood: 'calm' (arms hang, now and then hands together or a hand at the trouser pocket), 'watch' (calm, but looks for the
bus most of the time), 'bored' (shifts more often, looks round more, arms folded now and then), 'phone' (reads a phone
in one hand: human.add_phone first; neck about 37 deg, phone 32-35 cm from the eyes, looks up now and then), 'cold' (arms
folded, hands together or at the pockets, shoulders up, shifts every 5-9 s), 'fidget' (a child who holds still badly: a
new stance every 2-5 s, the head goes everywhere). Two people talking: talk().
look: {'bus': point the bus comes from, 'near': [waiting figures or points], 'ahead': point, 'window': point}; all optional.
Other arguments of stand(): arms='clasp' | 'pocket' | 'fold' (the hold to start in), first='still_a' ... (the stretch to
start with, see STAND), rail=(side, point) + sway=Sway (holding on in a bus).
What it is made of: compose() (the stretches and the steps between them; the hips stay within about 12 cm of the mark),
tone() (the acting taken out of the trunk), breathe(), looks() + Look (eyes and head; blinks come from face.life: about
17 a minute, fewer while reading), arm_plan() + hold_clasp / hold_pocket / hold_fold / hold_phone, Sway.
Takes are stored cut short in motions/takes/wait_*.npz (CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu).
"""
import math, zlib
import numpy as np
import act
from act import qmul, qinv, qrot, qyaw, qaxis, qnlerp, qfix, ss, smooth, FPS, SIDES, _n

# name: (take, from s, to s, own arms are calm, weight)        standing stretches; the feet stay within a few cm
STAND = {
    'still_a': ('wait_113_21', 0.0, 9.0, True, 1.0),
    'still_b': ('wait_111_28a', 0.0, 4.1, False, 0.7),
    'still_c': ('wait_111_28b', 0.0, 9.4, False, 1.0),
    'strong_a': ('wait_137_41a', 0.0, 14.3, False, 1.0),
    'strong_b': ('wait_137_41b', 0.0, 4.7, False, 0.5),
    'strong_c': ('wait_137_41c', 0.0, 8.4, False, 0.8),
    'bus_a': ('wait_40_10a', 0.0, 5.8, False, 0.7),
    'bus_b': ('wait_40_10b', 0.0, 3.6, False, 0.5),
    'bus_c': ('wait_40_11', 0.0, 4.1, False, 0.6),
}
ARMS = 'wait_113_21'                 # calm hanging arms for stretches whose own arms act (hands on hips, a watch)
SOURCES = {'wait_113_21': ('113_21', 2.4, 11.4), 'wait_111_28a': ('111_28', 0.0, 4.1), 'wait_111_28b': ('111_28', 6.5, 15.9),
           'wait_137_41a': ('137_41', 2.8, 17.1), 'wait_137_41b': ('137_41', 19.3, 24.0), 'wait_137_41c': ('137_41', 34.5, 42.9),
           'wait_40_10a': ('40_10', 0.0, 5.8), 'wait_40_10b': ('40_10', 39.8, 43.4), 'wait_40_11': ('40_11', 1.4, 5.5),
           'wait_18_08': ('18_08', 2.4, 17.4), 'wait_19_08': ('19_08', 2.4, 17.4), 'wait_114_05': ('114_05', 0.0, 13.6)}

def store():
    """cut the takes this module uses out of the full CMU clips (ACT_TAKES) into motions/takes/ (run once)"""
    for k, (src, a, b) in SOURCES.items(): act.save(act.load(src).cut(a, b), k); print('saved', k)

def _seed_of(P, seed):
    return (zlib.crc32(P['arm'].name.encode()) if seed is None else int(seed) * 7919 + zlib.crc32(P['char'].encode()) % 1000) & 0x7FFFFFFF

def _pingpong(n, length, start=0, rev=False, ease=0.6):
    """(float) frame numbers that run to and fro over 0..n-1 for `length` frames: a calm stretch played on, then back.
    The turn is eased over `ease` seconds, so nothing bounces where the play direction changes."""
    if n < 3: return np.zeros(length)
    per = 2 * (n - 1); pad = int(2 * ease * FPS); j = (np.arange(-pad, length + pad) + start) % per
    v = smooth(np.where(j < n - 1, 1.0, -1.0)[:, None], ease * FPS / 3.0)[:, 0]
    tri = lambda x: x if x < n else per - x
    i = tri(int(j[0])) + np.cumsum(v) - v[0]; i = i[pad:pad + length]
    lo, hi = i.min(), i.max()                                                  # the eased turns stop a little short of the ends
    if lo < 0 or hi > n - 1: i = (i - lo) * min(1.0, (n - 1) / max(hi - lo, 1e-6)) + max(0.0, min(lo, n - 1 - (hi - lo)))
    i = np.clip(i, 0, n - 1)
    return (n - 1 - i) if rev else i

def _centre(m):
    """the stretch moved so its mean place is the origin and its usual heading is +x"""
    h = float(np.median(m.heading())); p = m.pos['pelvis'][:, :2].mean(0)
    return m._turn(-h, p, -p)

def _ball(m, s, G, i0, i1):
    b = m.pos['ank_' + s][i0:i1] + qrot(m.q['foot_' + s][i0:i1], G.ball[s] / G.leg)
    return b.mean(0), float(np.median(np.unwrap(act.yaw_of(m.q['foot_' + s][i0:i1]))))

def _join(a, b, G, rng, lift=0.034, quick=1.0):
    """a, then b (both centred on the mark). Feet that stand elsewhere in b get there by a small real step: weight onto
    the other foot, lift, put down. b is first moved up to 4.5 cm so that as few feet as possible have to move."""
    L = G.leg; w0 = int(0.5 * FPS)
    A = {s: _ball(a, s, G, a.n - w0, a.n) for s in SIDES}; B = {s: _ball(b, s, G, 0, w0) for s in SIDES}
    def need(off):
        return [s for s in SIDES if np.linalg.norm((A[s][0] - B[s][0])[:2] - off) > 0.022 / L or abs(A[s][1] - B[s][1]) > math.radians(6.5)]
    cands = [np.zeros(2)] + [(A[s][0] - B[s][0])[:2] for s in SIDES if np.linalg.norm((A[s][0] - B[s][0])[:2]) < 0.045 / L]
    off = min(cands, key=lambda o: (len(need(o)), float(np.linalg.norm(o)))); st = need(off)
    b = b._turn(0.0, (0, 0), off)
    # the foot that carries less weight goes first
    pa = a.pos['pelvis'][-1, :2]; st.sort(key=lambda s: -float(np.linalg.norm(a.pos['ank_' + s][-1, :2] - pa)))
    W = int(FPS * (0.9 + 0.55 * len(st)) / quick); W = min(W, a.n - 2, b.n - 2); k = ss(np.linspace(0, 1, W)); na = a.n
    pa_ = {c: v[na - W:] for c, v in a.pos.items()}; pb_ = {c: v[:W] for c, v in b.pos.items()}
    mid_p = {c: pa_[c] * (1 - k)[:, None] + pb_[c] * k[:, None] for c in pa_}
    mid_q = {c: qnlerp(a.q[c][na - W:], b.q[c][:W], k) for c in a.q}
    mid_d = {c: _n(a.d[c][na - W:] * (1 - k)[:, None] + b.d[c][:W] * k[:, None]) for c in a.d}
    mid_c = {s: np.ones((W, 2)) for s in SIDES}
    win = [(0.30, 0.78)] if len(st) == 1 else [(0.10, 0.47), (0.53, 0.90)]
    for s, (u0, u1) in zip(st, win):
        f0, f1 = int(u0 * W), int(u1 * W); w = np.zeros(W); w[f0:f1] = ss(np.linspace(0, 1, f1 - f0)); w[f1:] = 1.0
        d = float(np.linalg.norm(B[s][0][:2] + off - A[s][0][:2])) * L
        p = pa_['ank_' + s] * (1 - w)[:, None] + pb_['ank_' + s] * w[:, None]
        p[:, 2] += (lift + 0.12 * d) / L * np.sin(math.pi * w) ** 1.3 * (w > 0) * (w < 1)
        mid_p['ank_' + s] = p
        peel = qaxis((0, 1, 0), math.radians(12.0) * np.sin(math.pi * w) ** 0.6 * (w > 0) * (w < 1))      # the heel leaves first and lands last
        for c in ('foot_' + s, 'ball_' + s): mid_q[c] = qmul(qnlerp(a.q[c][na - W:], b.q[c][:W], w), peel)
        mid_c[s][f0:f1] = 0.0
        # the hips go over the standing foot while this one is in the air
        o = 'r' if s == 'l' else 'l'; c = 0.5 * (f0 + f1); sg = 0.55 * (f1 - f0)
        env = np.exp(-0.5 * ((np.arange(W) - c) / sg) ** 2) * np.sin(math.pi * np.linspace(0, 1, W)) ** 0.5
        tgt = mid_p['ank_' + o][:, :2]; pe = mid_p['pelvis']
        pe[:, :2] += 0.30 * (tgt - pe[:, :2]) * env[:, None]; pe[:, 2] -= 0.006 / L * env
    cat = lambda x, mid, y: np.concatenate([x[:na - W], mid, y[W:]])
    m = act.Motion({c: cat(a.pos[c], mid_p[c], b.pos[c]) for c in a.pos}, {c: qfix(cat(a.q[c], mid_q[c], b.q[c])) for c in a.q},
                   {c: cat(a.d[c], mid_d[c], b.d[c]) for c in a.d}, {c: cat(a.con[c], mid_c[c], b.con[c]) for c in a.con}, 'wait')
    m.steps = getattr(a, 'steps', []) + [((na - W + int(u0 * W)) / FPS, s) for s, (u0, u1) in zip(st, win)]
    m.joins = getattr(a, 'joins', []) + [(na - W) / FPS]
    return m

MOODS = {          # piece length (s), how much of the capture's own head is kept, step quickness, extra
    'calm':   dict(piece=(9.0, 20.0), head=0.35, quick=1.0),
    'phone':  dict(piece=(10.0, 22.0), head=0.25, quick=1.0),
    'bored':  dict(piece=(6.0, 12.0), head=0.5, quick=1.0),
    'cold':   dict(piece=(5.0, 9.0), head=0.3, quick=1.25),
    'fidget': dict(piece=(2.5, 5.0), head=0.6, quick=1.15),
    'talk':   dict(piece=(9.0, 20.0), head=0.6, quick=1.0),
    'ride':   dict(piece=(9.0, 20.0), head=0.3, quick=1.0),
    'watch':  dict(piece=(8.0, 16.0), head=0.35, quick=1.0),
}

def _vlimit(q, deg):
    """rotations (n,4) held to deg, soft over the last quarter (act._limit for a whole track)"""
    q = q * np.where(q[:, :1] < 0, -1.0, 1.0); a = 2 * np.arccos(np.clip(q[:, 0], -1, 1)); mx = math.radians(deg); s = 0.75 * mx
    b = np.where(a <= s, a, s + (mx - s) * np.tanh((a - s) / (mx - s))); v = _n(q[:, 1:])
    return np.concatenate([np.cos(b / 2)[:, None], np.sin(b / 2)[:, None] * v], 1)

def tone(m, deg=8.0):
    """the acting taken out of a wait: hips and back stay within deg of upright-and-facing (a bow to look down the road
    becomes a slight lean); the arms' and head's own moves are dealt with elsewhere"""
    m = m.copy(); hz = qyaw(m.heading())
    for b, k in (('pelvis', 0.7), ('spine_01', 0.8), ('spine_02', 0.9), ('spine_03', 1.0)):
        m.q[b] = qfix(qmul(hz, _vlimit(qmul(qinv(hz), m.q[b]), deg * k)))
    return m

def _calm_arms(m, rng):
    """hanging arms of the calm take, to and fro, on a stretch whose own arms act"""
    o = act.load(ARMS); o = _centre(o).resample(_pingpong(o.n, m.n, int(rng.integers(0, o.n))))
    for s in SIDES: o.d['lowerarm_' + s] = _n(0.62 * o.d['lowerarm_' + s] + 0.38 * o.d['upperarm_' + s])      # that actor carried the forearms a little raised
    return m.overlay(o, 'arms', 1.0)

def _straight(m, G, soft=0.004, pc=50):
    """the hips of a standing stretch put at the height where THIS figure's straighter leg is just straight (actors'
    hips sit at different heights over their legs: 2-5 % too low gives our figure bent knees, worst on a child)"""
    L = G.leg; dz = act.ankle_lift(m, G); need = None
    for s in SIDES: m.pos['ank_' + s][:, 2] += dz[s] / L               # every actor's ankle sits at its own height: all stretches onto ours, or the next one floats or sinks
    m.pos['pelvis'][:, 2] += 0.5 * (dz['l'] + dz['r']) / L; pel = m.pos['pelvis'] * L
    for s in SIDES:
        v = pel + qrot(m.q['pelvis'], G.hipoff[s]) - m.pos['ank_' + s] * L; lim = 0.997 * (G.thigh[s] + G.calf[s])
        hor = np.minimum(np.linalg.norm(v[:, :2], axis=1), lim * 0.999); nd = v[:, 2] - np.sqrt(lim * lim - hor * hor); need = nd if need is None else np.maximum(need, nd)
    m.pos['pelvis'][:, 2] += float(np.clip(-np.percentile(need, pc) - soft, -0.03, 0.09)) / L
    return m

def compose(G, seconds, seed, mood='calm', pool=None, first=None):
    """a standing Motion of `seconds` at the origin, facing +x: calm stretches in a seeded order with steps between"""
    rng = np.random.default_rng(seed); md = MOODS[mood]; pool = pool or STAND; names = list(pool)
    wts = np.array([pool[k][4] for k in names]); total = int(seconds * FPS) + 2; m = None; last = []; mir0 = bool(rng.integers(0, 2))
    while m is None or m.n < total + FPS:
        ok = [i for i, k in enumerate(names) if k not in last[-2:]] or list(range(len(names)))
        k = first if (m is None and first) else names[int(rng.choice(ok, p=wts[ok] / wts[ok].sum()))]; last.append(k)
        take, a, b, own, _ = pool[k]; src = act.load(take).cut(a, b)
        if bool(rng.integers(0, 2)) ^ mir0: src = src.mirror()
        ln = int(min(rng.uniform(*md['piece']), 2.2 * src.seconds) * FPS)
        if m is None: ln = max(ln, int(3.0 * FPS))
        pc = src.resample(_pingpong(src.n, ln, int(rng.integers(0, src.n)), bool(rng.integers(0, 2))))
        if not own: pc = _calm_arms(pc, rng)
        pc = _straight(_centre(tone(pc)), G)
        ex = float(np.linalg.norm(pc.pos['pelvis'][:, :2], axis=1).max()) * G.leg                       # the hips stay within 10 cm of the mark (the feet don't move)
        if ex > 0.10: pc.pos['pelvis'][:, :2] *= 0.10 / ex
        t_in = 0.0 if m is None else m.seconds; pcs = (getattr(m, 'pieces', []) if m is not None else []) + [(round(t_in, 1), k)]
        m = pc if m is None else _join(m, pc, G, rng, quick=md['quick']); m.pieces = pcs
    st, jn, pcs = getattr(m, 'steps', []), getattr(m, 'joins', []), m.pieces; m = m.cut(0.0, seconds + 0.5); m.steps = st; m.joins = jn; m.pieces = pcs
    # the capture's head (looking up, tipped to a shoulder: acting) is mostly given back to the chest; the looks come later
    m.q['head'] = qfix(qnlerp(m.q['spine_03'], m.q['head'], np.full(m.n, md['head'])))
    return m

def breathe(m, seed, rate=0.25, deg=0.7):
    """breathing on top of the capture: the chest tips back and the shoulders rise as the air goes in (in 42 %, out 58 %)"""
    rng = np.random.default_rng(seed + 5); t = np.arange(m.n) / FPS; ph = np.cumsum(np.full(m.n, rate / FPS) * (1 + 0.12 * np.sin(t * 0.21 + rng.uniform(0, 6))))
    u = (ph + rng.uniform(0, 1)) % 1.0; v = np.where(u < 0.42, 0.5 - 0.5 * np.cos(math.pi * u / 0.42), 0.5 + 0.5 * np.cos(math.pi * (u - 0.42) / 0.58))
    m = m.add_turn(['spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r'], (0, 1, 0), -deg * (v - 0.4))
    for s, sg in (('l', 1.0), ('r', -1.0)): m = m.add_turn(['clavicle_' + s], (1, 0, 0), -sg * 1.3 * deg * (v - 0.4))
    return m

# ---------------------------------------------------------------- where they look
class Look:
    """keys [(second, target, head share)]: target = world point, f(t) -> point, or None (as the body carries the head).
    The eyes jump; the head follows by its share of the angle (small looks: eyes only), slower for a bigger turn."""
    def __init__(self, keys, reading=None): self.keys = sorted(keys, key=lambda k: k[0]); self.reading = reading or (lambda t: False)
    def _pt(self, tg, t): return tg(t) if callable(tg) else tg
    def key(self, t):
        c = [k for k in self.keys if k[0] <= t]; return c[-1] if c else (0.0, None, 0.0)
    def pose(self, P, t, nod=0.0):
        import bpy, face, human
        from mathutils import Matrix, Vector, Quaternion
        M = P['_M']; M0 = P['M0']; pb = P['arm'].pose.bones; W = human._body_mw(P); iW = W.inverted()
        base = (M['head'] @ M0['head'].inverted()).to_quaternion(); eye0 = human.eye(P)
        def want(tg, share):
            if tg is None: return base
            v = (iW @ Vector(self._pt(tg, t))) - eye0; f = base @ Vector((1, 0, 0))
            y0, p0 = math.atan2(f.y, f.x), math.atan2(f.z, math.hypot(f.x, f.y)); y1, p1 = math.atan2(v.y, v.x), math.atan2(v.z, math.hypot(v.x, v.y))
            dy = (y1 - y0 + math.pi) % (2 * math.pi) - math.pi; dp = p1 - p0
            part = lambda d: math.copysign(max(0.0, abs(d) - math.radians(4)) * share, d)
            dy = max(-1.2, min(1.2, part(dy))); dp = max(-0.9, min(0.6, part(dp)))
            q = Quaternion((0, 0, 1), dy) @ base; r = q @ Vector((0, 1, 0)); return Quaternion(r, -dp) @ q
        past = ([self.keys[0]] + [k for k in self.keys[1:] if k[0] <= t - 0.1])[-5:] if self.keys else []     # the first key is how they stand at the start
        cur = want(past[0][1], past[0][2]) if past else base
        for t0, tg, sh in past[1:]:
            b = want(tg, sh); a = math.degrees(cur.rotation_difference(b).angle); T = 0.35 + a / 110.0
            cur = cur.slerp(b, float(ss((t - t0 - 0.1) / T)))
        if nod: cur = Quaternion(cur @ Vector((0, 1, 0)), nod) @ cur
        qc = (M['spine_03'] @ M0['spine_03'].inverted()).to_quaternion()
        rel = act._limit(np.array(qc.inverted() @ cur), 74.0); pn = 'spine_03'; prev = M['spine_03']
        for b, share in (('neck_01', 0.45), ('head', 1.0)):
            hd = (prev @ M0[pn].inverted() @ M0[b]).translation; r = (qc @ Quaternion(act._pow(rel, share))).to_matrix() @ M0[b].to_3x3()
            m = Matrix.Translation(hd) @ r.to_4x4(); pb[b].rotation_mode = 'QUATERNION'
            pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m; M[b] = m; prev = m; pn = b
        bpy.context.view_layer.update()
        t0, tg, sh = self.key(t); e = self._pt(tg, t) if tg is not None else None
        if e is None: e = W @ (human.eye(P) + (base @ Vector((4, 0, -0.3))))
        face.life(P, t, look_at=Vector(e), reading=bool(self.reading(t)), blinks=[k[0] + 0.04 for k in self.keys if k[2] >= 0.5 and 0.3 < k[0] <= t][-2:])

def _head_of(Q):
    """a figure -> f(t): the world point between its eyes. For a waiting person it is worked out from their own motion
    at second t (so nothing depends on who was posed first); for anybody else it is where they are now: pose them first."""
    import human
    def f(t):
        w = Q.get('_wait')
        if w is None: return tuple(human.eye_world(Q))
        pf = w.perf; x = min(max(t * FPS, 0.0), pf.n - 1.0); i = int(x); j = min(i + 1, pf.n - 1); p = pf.pel[i] * (1 - (x - i)) + pf.pel[j] * (x - i)
        r = Q['rest']; hip = 0.5 * (r['thigh_l'].z + r['thigh_r'].z)
        return (p[0] + w.base[0], p[1] + w.base[1], p[2] + w.base[2] - hip + r['head'].z + 0.07)
    return f

WEIGHTS = {  # mood: {target: (weight, shortest s, longest s, head share)}
    'calm':   dict(ahead=(3.0, 1.5, 5.0, 0.25), bus=(2.2, 1.5, 4.5, 0.75), near=(1.0, 0.8, 2.0, 0.55), floor=(1.5, 1.2, 3.5, 0.6), side=(1.0, 1.0, 3.0, 0.6)),
    'bored':  dict(ahead=(2.0, 1.0, 3.5, 0.3), bus=(3.0, 1.2, 4.0, 0.8), near=(1.3, 0.8, 2.0, 0.6), floor=(2.0, 1.2, 4.0, 0.65), side=(2.0, 1.0, 3.0, 0.7), up=(0.7, 0.8, 1.8, 0.6)),
    'cold':   dict(ahead=(2.0, 1.5, 4.0, 0.25), bus=(3.5, 1.5, 4.5, 0.75), near=(0.6, 0.8, 1.6, 0.5), floor=(2.5, 1.5, 4.0, 0.6), side=(0.8, 1.0, 2.5, 0.6)),
    'fidget': dict(ahead=(1.5, 0.6, 1.8, 0.4), bus=(2.0, 0.7, 2.0, 0.85), near=(2.5, 0.6, 1.8, 0.75), floor=(2.0, 0.6, 2.0, 0.7), side=(2.5, 0.6, 1.8, 0.85), up=(1.5, 0.6, 1.5, 0.7)),
    'phone':  dict(phone=(1.0, 5.0, 14.0, 0.5), bus=(0.6, 1.0, 2.6, 0.7), ahead=(0.4, 0.8, 2.0, 0.6), near=(0.2, 0.7, 1.5, 0.5)),
    'watch':  dict(ahead=(1.5, 1.0, 3.0, 0.25), bus=(6.0, 2.0, 6.0, 0.85), near=(0.6, 0.8, 1.6, 0.5), floor=(1.0, 1.0, 2.5, 0.6), side=(1.0, 1.0, 2.0, 0.6)),
    'talk':   dict(near=(6.0, 1.5, 5.0, 0.8), side=(1.0, 0.5, 1.4, 0.35), floor=(1.0, 0.5, 1.4, 0.4), bus=(0.5, 0.8, 1.8, 0.6)),
    'ride':   dict(ahead=(3.0, 2.0, 6.0, 0.25), window=(3.0, 2.0, 7.0, 0.7), near=(0.5, 0.8, 1.6, 0.5), floor=(2.0, 1.5, 4.0, 0.6)),
    'window': dict(window=(7.0, 3.0, 9.0, 0.85), ahead=(1.0, 1.0, 2.5, 0.3), floor=(0.6, 1.0, 2.0, 0.5), near=(0.4, 0.7, 1.4, 0.5)),
}

def looks(P, xy, face, seconds, seed, mood='calm', look=None, eye_z=None):
    """a seeded row of looks for a waiting person: [(second, target, head share)] for Look"""
    rng = np.random.default_rng(seed + 11); look = dict(look or {}); W = dict(WEIGHTS.get(mood, WEIGHTS['calm']))
    ez = eye_z if eye_z is not None else 1.72 * P['leg'] / 0.9 * 0.93; c, s = math.cos(face), math.sin(face)
    def rel(fwd, left, z): return (xy[0] + c * fwd - s * left, xy[1] + s * fwd + c * left, z)
    near = [(_head_of(n) if isinstance(n, dict) else tuple(n)) for n in look.get('near', [])]
    if 'bus' not in look: W.pop('bus', None)
    if 'window' not in look: W.pop('window', None)
    if not near: W.pop('near', None)
    if 'phone' in W and P.get('ph') is None: W.pop('phone')
    keys = []; t = -rng.uniform(0.0, 2.0); prev = None; names = list(W)
    while t < seconds + 1:
        ok = [n for n in names if n != prev or n == 'ahead'] or names; w = np.array([W[n][0] for n in ok])
        n = ok[int(rng.choice(len(ok), p=w / w.sum()))]
        if mood == 'phone' and prev != 'phone': n = 'phone'
        _, lo, hi, sh = W[n]; prev = n
        if n == 'ahead': tg = look.get('ahead') if ('ahead' in look and rng.random() < 0.5) else rel(6.0, rng.uniform(-1.6, 1.6), ez + rng.uniform(-0.9, 0.15))
        elif n == 'bus': b = look['bus']; tg = (b[0] + rng.uniform(-0.6, 0.6), b[1] + rng.uniform(-0.6, 0.6), b[2])
        elif n == 'window': b = look['window']; tg = (b[0] + rng.uniform(-1.5, 1.5), b[1], b[2] + rng.uniform(-0.3, 0.2))
        elif n == 'near': tg = near[0 if rng.random() < 0.5 else int(rng.integers(0, len(near)))]      # the first one named is looked at most
        elif n == 'floor': tg = rel(rng.uniform(1.2, 2.6), rng.uniform(-0.5, 0.5), 0.0)
        elif n == 'side': tg = rel(rng.uniform(1.5, 4.0), rng.choice([-1, 1]) * rng.uniform(2.5, 5.0), ez + rng.uniform(-0.5, 0.1))
        elif n == 'up': tg = rel(4.0, rng.uniform(-1.5, 1.5), ez + rng.uniform(0.8, 1.8))
        elif n == 'phone': ph = P['ph']; tg = (lambda t_, o=ph: tuple(o.matrix_world.translation))
        keys.append((max(t, 0.0), tg, sh * (rng.uniform(0.85, 1.1) if n != 'phone' else 1.0), n)); t += rng.uniform(lo, hi)
    first = [k for k in keys if k[0] <= 0.0][-1:]; return first + [k for k in keys if k[0] > 0.0]

# ---------------------------------------------------------------- arms: holds on top of the captured arm
def _M(P, b): return P['_M'][b]

def _drift(P, salt, amp=0.005):
    """a held hand is never fixed to the body: a slow seeded wander (metres, body space) for this second"""
    from mathutils import Vector
    t = P.get('t') or 0.0; r = np.random.default_rng(zlib.crc32(P['arm'].name.encode()) + salt); f = r.uniform(0.11, 0.33, (3, 2)); ph = r.uniform(0, 6.28, (3, 2))
    return Vector([float(amp * 0.5 * (math.sin(6.283 * f[i, 0] * t + ph[i, 0]) + math.sin(6.283 * f[i, 1] * t + ph[i, 1]))) for i in range(3)])

def hold_pocket(P, side):
    """thumb hooked in the trouser pocket: the hand lies on the front of the hip, fingers down"""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9
    th, kn = _M(P, 'thigh_' + side).translation, _M(P, 'calf_' + side).translation; ax = (kn - th).normalized()
    out = Vector((0.55, sg * 0.83, 0.0)); out = (out - ax * out.dot(ax)).normalized()
    pt = th + ax * (0.085 * k + _drift(P, 7 if side == 'l' else 8, 0.008).x) + out * (0.098 * k + P.get('pocket_out', 0.0))       # P['pocket_out'] = metres more for a thick coat
    W = human._body_mw(P)
    human.hand_on(P, side, W @ pt, W.to_3x3() @ out, along=W.to_3x3() @ (ax + Vector((0.25, 0, 0))), k=1.0)
    human.relax(P, side, 0.7)

def hold_clasp(P, side, low=-0.075):
    """hands together in front of the body, below the navel: the left hand lies in the right (call for both sides).
    low = metres lower (0.0 = wrists at the hip joints, arms nearly straight: a guard's stance)"""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9
    pe = _M(P, 'pelvis'); c = 0.5 * (_M(P, 'thigh_l').translation + _M(P, 'thigh_r').translation)
    fw = (_M(P, 'spine_01') @ P['M0']['spine_01'].inverted()).to_3x3() @ Vector((1, 0, 0))
    lf = (_M(P, 'spine_01') @ P['M0']['spine_01'].inverted()).to_3x3() @ Vector((0, 1, 0))
    fr = P.setdefault('_clasp_x', {})                                              # how far the clothes stand out there (read once, rest pose)
    if 'x' not in fr:
        r = P['rest']; c0 = 0.5 * (r['thigh_l'] + r['thigh_r']); hs = [human._chest_hit(P, yy * k, c0.z + zz * k) for yy in (-0.06, 0.0, 0.06) for zz in (0.035, 0.035 - low, -0.03 - low)]
        fr['x'] = max([h.x - c0.x for h in hs if h is not None] or [0.12 * k])
    front = fr['x'] + (0.030 if side == 'r' else 0.052) * k                        # the right hand against the body, the left over it
    wr = c + fw * front + lf * sg * 0.062 * k + Vector((0, 0, (0.045 if side == 'l' else 0.03) - low)) * k
    d = _drift(P, 1, 0.007); wr = wr + Vector((0.15 * d.x, d.y, d.z)) + (_drift(P, 2 if side == 'l' else 3, 0.002))        # both hands wander together, each a little by itself
    y = (fw * 0.10 - lf * sg * 0.80 + Vector((0, 0, -0.58))).normalized()         # fingers across and down
    r3 = human._frame(y, -fw + Vector((0, 0, 0.15)))                              # palm to the body
    sh = human._torso(P, P['rest']['upperarm_' + side])
    human._arm_to(P, side, wr, r3, Vector((-0.30, sg * 0.75, sh.z - 0.42)))
    human.relax(P, side, 0.85 if side == 'r' else 1.0)

def hold_fold(P, side):
    """arms folded: the right forearm lies on the left one, each hand at the other elbow; the forearms stay in front of
    the chest's cloth (call for both sides)"""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9
    T = _M(P, 'spine_03') @ P['M0']['spine_03'].inverted(); r = P['rest']
    cz = 0.5 * (r['spine_02'].z + r['spine_03'].z) + 0.135 * k; fr = P.setdefault('_fold_x', {})
    if 'x' not in fr:
        hs = [human._chest_hit(P, yy * k, cz + zz * k) for yy in (0.0, 0.10, -0.10) for zz in (-0.03, 0.0, 0.03)]      # under the bust: the cloth the forearms lie against
        fr['x'] = max([h.x for h in hs if h is not None] or [0.12])
    x = fr['x'] + (0.058 if side == 'r' else 0.036) * k                           # wrist centre in front of the cloth
    wr = T @ Vector((x, -sg * 0.045 * k, cz + (0.012 if side == 'r' else -0.022) * k))
    y = T.to_3x3() @ Vector((-0.25, -sg, 0.12 if side == 'r' else 0.0)); z = T.to_3x3() @ Vector((-1.0, 0.0, 0.1))
    r3 = human._frame(y, z); sh = human._torso(P, r['upperarm_' + side]); d = _drift(P, 4, 0.006); wr = wr + Vector((0.0, 0.5 * d.y, d.z)) + _drift(P, 5 if side == 'l' else 6, 0.002)
    human._arm_to(P, side, wr, r3, Vector((0.05, sg * 0.8, sh.z - 0.55)))
    human.relax(P, side, 1.5 if side == 'r' else 1.7)

PHONE_POLE = (-0.05, 0.0, -0.60)   # the elbow pole: back and down from the shoulder, so the elbow hangs by the ribs
PHONE_TURN = -20.0      # degrees the phone is turned in its own plane, top towards the other hand (a hand that comes up from below holds it so)
def hold_phone(P, side, lift=0.45, reach=0.0):
    """the kit's reading hold with ONE grip: the fingers are fitted to the phone once (on the figure's first call, done by
    stand() / sit() on second 0) and kept, so the hold costs no fit per frame and no finger can tip between two answers"""
    import human, grasp, bpy
    from mathutils import Quaternion, Vector
    g = P.setdefault('_wait_grip', {}); pb = P['arm'].pose.bones
    if side not in g:
        al = human.ALIVE; human.ALIVE = 0.0
        try: human.hold_phone(P, lift=lift, reach=reach, side=side, look=False)
        finally: human.ALIVE = al
        bpy.context.view_layer.update()
        g[side] = ({n: pb[n].rotation_quaternion.copy() for n in grasp._bones(side)[1:]}, P['ph'].location.copy())
        return
    P.setdefault('_kept', {})[side] = True
    try: human.hold_phone(P, lift=lift, reach=reach, side=side, look=False)
    finally: P['_kept'].pop(side, None)
    # the arm itself by act's steady solver: the kit's wrist search can tip the elbow between two answers as the body sways
    # The elbow hangs by the ribs and the forearm comes up from below (the kit's pole put it out to the side like a wing);
    # the phone may turn up to 28 deg in its own plane, which is how a hand that comes from below holds it.
    T = P['T']; sg = 1.0 if side == 'l' else -1.0; sh = P['rest']['upperarm_' + side]
    w0 = T['hd_' + side].location.copy(); r3 = T['hd_' + side].rotation_euler.to_matrix(); c = w0 + r3 @ human._phone_off(P, side)
    ax = (human.eye(P) - c).normalized(); q = Quaternion(ax, math.radians(-sg * PHONE_TURN)); w0 = c + q @ (w0 - c); r3 = q.to_matrix() @ r3
    act.arm_ik(P, side, w0, r3, Vector((PHONE_POLE[0], sh.y + sg * PHONE_POLE[1], sh.z + PHONE_POLE[2])), free=(ax, c, 25.0))
    q, loc = g[side]
    for n, v in q.items(): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = v
    P['ph'].location = loc; P.setdefault('grasp_placed', set()).add(P['ph'].name)

HOLDS = {'pocket': hold_pocket, 'clasp': hold_clasp, 'fold': hold_fold}
ARM_PLAN = {   # mood: [(what, sides, weight, shortest s, longest s)]; 'hang' = the captured arms
    'calm':   [('hang', '', 3.0, 8, 20), ('clasp', 'lr', 2.0, 10, 25), ('pocket', 'one', 2.0, 10, 25)],
    'bored':  [('hang', '', 2.0, 5, 12), ('clasp', 'lr', 1.5, 8, 16), ('pocket', 'one', 2.0, 8, 18), ('fold', 'lr', 2.0, 10, 20), ('pocket', 'lr', 1.0, 8, 16)],
    'cold':   [('fold', 'lr', 3.0, 12, 25), ('clasp', 'lr', 1.5, 8, 16), ('pocket', 'lr', 1.5, 8, 16)],
    'phone':  [('hang', '', 2.0, 10, 22), ('pocket', 'other', 2.0, 12, 25)],
    'fidget': [('hang', '', 2.0, 2, 5), ('swing', 'one', 3.0, 2.5, 5), ('pocket', 'one', 1.0, 3, 6)],        # 'swing': one arm swings to and fro (a child)
    'talk':   [('hang', '', 1.0, 30, 60)], 'ride': [('hang', '', 1.0, 30, 60)],
    'watch':  [('hang', '', 2.0, 8, 16), ('pocket', 'one', 2.0, 8, 18), ('clasp', 'lr', 1.0, 8, 16)],
}

def arm_plan(seconds, seed, mood='calm', phone_side=None, start=None, joins=()):
    """[(what, side, from s, to s)]: which hold each arm is in; the arms change at their own moments, one after the other"""
    rng = np.random.default_rng(seed + 23); plan = ARM_PLAN.get(mood, ARM_PLAN['calm']); out = []; t = -rng.uniform(2.0, 6.0); prev = None
    w = np.array([p[2] for p in plan])
    while t < seconds + 1:
        i = int(rng.choice(len(plan), p=w / w.sum()))
        if len(plan) > 1 and plan[i][0] == prev: continue
        if start and not out: i = [p[0] for p in plan].index(start)
        what, sides, _, lo, hi = plan[i]; d = rng.uniform(lo, hi); prev = what
        near = [j for j in joins if abs(j + 0.5 - (t + d)) < 0.45 * lo]            # the arms change as the stance changes: one posture change
        if near: d = min(near, key=lambda j: abs(j + 0.5 - (t + d))) + rng.uniform(0.1, 0.7) - t
        if sides == 'one': sides = rng.choice(['l', 'r'])
        if sides == 'other': sides = 'l' if phone_side == 'r' else 'r'
        if phone_side: sides = sides.replace(phone_side, '')
        lag = rng.uniform(0.12, 0.3) * rng.choice([-1, 1])
        for s in sides:
            if what == 'clasp' and phone_side: continue
            out.append((what, s, t + (lag if s == 'l' else 0.0), t + d - 1.2 + (lag * 0.7 if s == 'l' else 0.0)))
        t += d
    return out

# ---------------------------------------------------------------- a bus that sways
class Sway:
    """the push a moving bus gives its passengers over time: .a(t) = (forward, sideways) in m/s2, slow and seeded
    (bends, braking, the road). The same Sway goes to everybody on the bus."""
    def __init__(self, seconds, seed=0, amount=1.0):
        rng = np.random.default_rng(seed + 31); n = int((seconds + 4) * FPS); t = np.arange(n) / FPS
        def band(f0, f1, k, amp):
            v = np.zeros(n)
            for _ in range(k): v += np.sin(2 * math.pi * rng.uniform(f0, f1) * t + rng.uniform(0, 6.3)) * rng.uniform(0.5, 1.0)
            return amp * v / math.sqrt(k)
        self.fw = amount * (band(0.08, 0.25, 3, 0.65) + band(0.5, 1.1, 3, 0.14)); self.sd = amount * (band(0.07, 0.3, 3, 0.75) + band(0.6, 1.3, 3, 0.18))
        self.rattle = amount * band(2.0, 4.0, 4, 0.0015)
    def _lag(self, v, tau):
        """the body answers late: a first-order lag of tau seconds, then a little overshoot back"""
        k = 1.0 / max(1.0, tau * FPS); out = np.zeros_like(v); x = 0.0
        for i, a in enumerate(v): x += (a - x) * k; out[i] = x
        return out

def _ride_stand(m, sw, rng, G, rail_side=None):
    """a standing passenger answers the sway: the feet stay, the hips move over the ankles against the push, the knees
    give, the chest and head follow later"""
    n = m.n; L = G.leg; fw = sw.fw[:n]; sd = sw.sd[:n]
    px = sw._lag(fw, 0.35); py = sw._lag(sd, 0.35); m = m.copy()
    # the push throws the body the other way; ankles let the hips go about 12 mm per m/s2, the trunk leans back into it
    m.pos['pelvis'][:, 0] += -0.014 * px / L; m.pos['pelvis'][:, 1] += -0.016 * py / L
    m.pos['pelvis'][:, 2] -= (0.012 + 0.010 * np.abs(sw._lag(np.hypot(fw, sd), 0.5))) / L          # soft knees, lower in the big pushes
    m.pos['pelvis'][:, 2] += sw.rattle[:n] / L
    cx = sw._lag(fw, 0.6); cy = sw._lag(sd, 0.6)
    m = m.add_turn('chest', (0, 1, 0), -2.6 * cx).add_turn('chest', (1, 0, 0), -3.2 * cy)
    hx = sw._lag(fw, 0.9); hy = sw._lag(sd, 0.9)
    m = m.add_turn('head', (0, 1, 0), 2.6 * (cx - hx) + 0.6 * hx).add_turn('head', (1, 0, 0), 3.2 * (cy - hy) + 1.0 * hy)      # the head stays behind, and more level
    return m

def _ride_sit(m, sw, rng):
    """a seated passenger: the seat carries the hips, the trunk sways over it and the head lags behind the trunk"""
    n = m.n; fw = sw.fw[:n]; sd = sw.sd[:n]; m = m.copy()
    cx = sw._lag(fw, 0.45); cy = sw._lag(sd, 0.45); hx = sw._lag(fw, 0.85); hy = sw._lag(sd, 0.85)
    m = m.add_turn('chest', (0, 1, 0), -2.2 * cx).add_turn('chest', (1, 0, 0), -3.6 * cy)
    m = m.add_turn('head', (0, 1, 0), 2.2 * (cx - hx) + 0.6 * hx).add_turn('head', (1, 0, 0), 3.6 * (cy - hy) + 1.2 * hy)      # the head follows the trunk late and stays more level
    m.pos['pelvis'][:, 2] += sw.rattle[:n] * 1.5
    return m

# ---------------------------------------------------------------- the waiting person
class Waiting:
    """what stand() / sit() / talk() return: .pose(P, t) for any t in 0..seconds, any order; .m the Motion, .perf the
    act.Performance, .look the Look, .arms the arm plan, .steps [(second, side)] the small steps taken"""
    def __init__(self, P, m, look, arms, mood, seed, phone_side=None, seated=False, rail=None, nods=(), shrug=0.0, base=(0, 0, 0)):
        self.P = P; self.m = m; self.perf = act.Performance(P, m, yaw_free=7.0); self.look = look; self.arms = arms; self.mood = mood
        # how much each arm simply hangs, smoothed over time: read per frame it can go from 0 to 1 in three frames (the fingers and the palm jump)
        d = m.d; hg = {s: smooth((ss((-d['lowerarm_' + s][:, 2] - 0.72) / 0.16) * ss((-d['upperarm_' + s][:, 2] - 0.75) / 0.15))[:, None], 5.0)[:, 0] for s in SIDES}
        pf = self.perf; raw = pf.sample
        def sample(t):
            fr = raw(t); x = min(max(t * FPS, 0.0), pf.n - 1.0); i = int(x); j = min(i + 1, pf.n - 1); fr['hang'] = {s: float(hg[s][i] * (1 - (x - i)) + hg[s][j] * (x - i)) for s in SIDES}; return fr
        pf.sample = sample
        P['_wait'] = self; self.seed = seed; self.phone_side = phone_side; self.seated = seated; self.rail = rail; self.lap_at = 0.5; self.nods = list(nods); self.base = base
        self.seconds = self.perf.seconds - 0.5; self.steps = getattr(m, 'steps', []); self.phone_lift = 0.33 if not seated else 0.22; self.phone_reach = 0.06 if not seated else 0.0
        if phone_side: self.perf.pose(P, 0.0, base=base, eyes=False); hold_phone(P, phone_side, self.phone_lift, self.phone_reach)      # the one grip fit
        if seated: self._lap_fit(P)

    def _lap_fit(self, P):
        """where the hands lie on the thighs: the spot nearest the hip that keeps the shoulders inside their range on
        this figure for the whole wait (tried once, on a few seconds spread over it)"""
        import bpy, limits
        look, self.look = self.look, None
        for al in (0.55, 0.62, 0.70, 0.78):
            self.lap_at = al; over = 0
            for t in np.linspace(0.0, self.seconds, 7):
                self.pose(P, float(t)); bpy.context.view_layer.update()
                over += sum(1 for b in limits.check(P)['joints'] if b.startswith(('upperarm', 'lowerarm', 'hand_')))
            if not over: break
        self.look = look

    def _nod(self, t):
        v = 0.0
        for t0, n, amp in self.nods:
            u = (t - t0) / (0.42 * n)
            if 0.0 < u < 1.0: v += amp * math.sin(math.pi * u) ** 0.7 * 0.5 * (1 - math.cos(2 * math.pi * n * u))
        return v

    def pose(self, P, t):
        import human
        t = min(max(t, 0.0), self.seconds); self.perf.pose(P, t, base=self.base, eyes=False)
        if self.seated:
            for s in SIDES:
                if s != self.phone_side: _lap(P, s, self.lap_at)
        for what, s, t0, t1 in self.arms:
            if what in ('hang', 'swing') or t < t0 or t > t1 + 1.3: continue
            k = act.bell((t - t0) / 1.15) * (1.0 - act.bell((t - t1) / 0.95))
            if t0 <= 0.0 and t < t1: k = 1.0
            if k > 0.0: act.blend_to(P, s, lambda: HOLDS[what](P, s), k, lift=0.035, elbow=(0.0, 0.05 if s == 'l' else -0.05, 0.0))
        if self.rail is not None:
            s, pt = self.rail; _rail_hand(P, s, pt)
        if self.phone_side: hold_phone(P, self.phone_side, self.phone_lift, self.phone_reach)
        if self.look is not None: self.look.pose(P, t, nod=self._nod(t))

def _lap(P, side, along=0.5):
    """a hand resting on its thigh, `along` of the way from hip to knee (act.lap with the spot to choose)"""
    import human
    from mathutils import Vector
    M = P['_M']; L = P['leg'] / 0.9; th, kn = M['thigh_' + side].translation, M['calf_' + side].translation; x = (kn - th).normalized()
    up = Vector((0, 0, 1)); up = (up - x * up.dot(x)).normalized()
    P.setdefault('thigh_top', {})[side] = th.lerp(kn, along) + up * 0.078 * L
    human._lap_hand(P, side)

def _rail_hand(P, side, point):
    """a hand closed round an upright pole or a rail at the world point"""
    import human
    from mathutils import Vector
    W = human._body_mw(P); p = W.inverted() @ Vector(point); sg = 1.0 if side == 'l' else -1.0
    sh = human._torso(P, P['rest']['upperarm_' + side]); to = (p - sh); to.z = 0; to.normalize()
    z = Vector((to.y, -to.x, 0.0)) * sg                               # as one holds a stick: the palm faces inwards, thumb up,
    y = to + Vector((0, 0, 0.38)) + z * 0.25                          # the forearm comes up to the pole from a hanging elbow; the fingers close round it
    r3 = human._frame(y, z); hl = human._knuckle_len(P, side)
    wr = p - r3.col[1] * (hl * 0.98) - r3.col[2] * 0.030
    human._arm_to(P, side, wr, r3, Vector((sh.x - 0.06, sh.y + sg * 0.06, sh.z - 0.62)), free=(Vector((0, 0, 1)), p, 40.0))   # (round the pole the hand is free)
    human.grip(P, side, 0.9)

def _finish(P, m, xy, face, seconds, seed, mood, look, phone, arms_start=None, **kw):
    import human
    L = P['leg']; st = getattr(m, 'steps', []); jn = getattr(m, 'joins', []); pcs = getattr(m, 'pieces', []); m = breathe(m, seed).cut(0.0, seconds + 0.5)
    side = None
    if mood == 'phone' and P.get('ph') is not None: side = phone if phone in SIDES else ('l' if P['ph'].parent_bone.endswith('_l') else 'r')
    plan = arm_plan(seconds, seed, mood, side, arms_start, jn)
    # the trunk and the shoulders join in when the arms go somewhere (nobody moves only the arms)
    tt = np.arange(m.n) / FPS; bump = np.zeros(m.n); rs = np.random.default_rng(seed + 29)
    for what, s_, t0, t1 in plan:
        if what == 'swing':                                                 # a child's arm swinging from the shoulder: the forearm and hand trail behind
            u = np.clip((tt - t0) / max(t1 + 1.0 - t0, 0.1), 0, 1); env = np.sin(math.pi * u) ** 0.6; f = rs.uniform(0.75, 1.0); ph = rs.uniform(0, 6.28); amp = rs.uniform(13.0, 19.0)
            for c, a, lg in (('upperarm_' + s_, 1.0, 0.0), ('lowerarm_' + s_, 1.45, 0.11), ('hand_' + s_, 1.6, 0.16), ('palm_' + s_, 1.6, 0.16)):
                m.d[c] = _n(qrot(qaxis((0, 1, 0), np.radians(a * amp) * env * np.sin(2 * math.pi * f * (tt - lg) + ph)), m.d[c]))
            bump += 0.5 * env * np.sin(2 * math.pi * f * tt + ph)
            continue
        if what == 'hang' or s_ != plan[[p[0:1] + p[2:3] for p in plan].index((what, t0))][1]: continue
        for tc, sg in ((t0 + 0.45, 1.0), (t1 + 0.4, -0.7)):
            if tc > 0.3: bump += sg * rs.uniform(1.8, 3.0) * np.exp(-0.5 * ((tt - tc) / 0.42) ** 2)
    if np.abs(bump).max() > 0: m = m.add_turn('chest', (0, 1, 0), bump).add_turn('head', (0, 1, 0), -0.4 * bump)
    m = m._turn(face, (0, 0), (xy[0] / L, xy[1] / L)); m.steps = st; m.pieces = pcs
    ks = looks(P, xy, face, seconds, seed, mood, look, eye_z=kw.pop('eye_z', None))
    lk = Look([k[:3] for k in ks], reading=lambda t, ks=ks: ([k for k in ks if k[0] <= t] or [ks[0]])[-1][3] == 'phone')
    lk.names = ks
    return Waiting(P, m, lk, plan, mood, seed, phone_side=side, **kw)

def stand(P, xy, face, seconds, mood='calm', seed=None, look=None, phone=None, sway=None, rail=None, arms=None, first=None):
    """a person standing and waiting at xy (world), facing face (rad), for `seconds`. Returns a Waiting: w.pose(P, t).
    look = {'bus': point, 'near': [figures / points]}; sway + rail = (side, world point): on a moving bus, holding on.
        w = waiting.stand(P, (0.4, 1.2), math.radians(90), 30.0, mood='bored', seed=4, look=dict(bus=(9, 2, 1.4)))"""
    seed = _seed_of(P, seed); G = act.Geom(P); m = compose(G, seconds, seed, 'ride' if sway is not None and mood == 'calm' else mood, first=first)
    if sway is not None: st = m.steps; m = _ride_stand(m, sway, np.random.default_rng(seed), G); m.steps = st
    if rail is not None: arms = arms or 'hang'
    if mood == 'cold':                                                     # shoulders up, a little hunched
        st = m.steps; m = m.add_turn('chest', (0, 1, 0), 4.0)
        for s, sg in (('l', 1.0), ('r', -1.0)): m = m.add_turn(['clavicle_' + s], (1, 0, 0), -sg * 7.0)
        m.steps = st
    return _finish(P, m, xy, face, seconds, seed, 'ride' if (sway is not None and mood == 'calm') else mood, look, phone, arms_start=arms, rail=rail)

def _sit_own(m, P, face, seconds, rng, lean=None):
    """everybody sits their own way: each foot a little further out or back and turned, the trunk upright or leaning back
    (lean = degrees back, None = drawn), and every 5-12 s one foot is put somewhere else (lifted, moved, set down)"""
    L = P['leg']; m = m.copy(); n = m.n; tt = np.arange(n) / FPS; f = np.array([math.cos(face), math.sin(face), 0.0]); lt = np.array([-f[1], f[0], 0.0])
    def spot(s, base=None):
        sg = 1.0 if s == 'l' else -1.0
        return np.array([rng.uniform(-0.10, 0.07) if base is None else float(np.clip(base[0] + rng.choice([-1, 1]) * rng.uniform(0.05, 0.11), -0.12, 0.11)),
                         sg * rng.uniform(-0.02, 0.05), math.radians(sg * rng.uniform(-3.0, 13.0))])
    cur = {s: spot(s) for s in SIDES}; off = {s: np.tile(cur[s], (n, 1)) for s in SIDES}; lift = {s: np.zeros(n) for s in SIDES}; moves = []
    t = rng.uniform(2.0, 7.0)
    while t < seconds - 1.0:
        s = SIDES[int(rng.integers(0, 2))]; new = spot(s, cur[s]); d = rng.uniform(0.6, 0.9); u = ss(np.clip((tt - t) / d, 0, 1))
        off[s] += (new - cur[s])[None] * u[:, None]; lift[s] += 0.022 * np.sin(math.pi * u) ** 1.2; cur[s] = new; moves.append((t, s)); m.con[s][(tt > t) & (tt < t + d)] = 0.0
        t += rng.uniform(5.0, 12.0)
    for s in SIDES:
        o = off[s]; m.pos['ank_' + s] = m.pos['ank_' + s] + (o[:, :1] * f + o[:, 1:2] * lt) / L + np.array([0, 0, 1.0]) * lift[s][:, None] / L
        for c in ('foot_' + s, 'ball_' + s): m.q[c] = qfix(qmul(qyaw(o[:, 2]), m.q[c]))
    lean = float(rng.choice([0.0, 3.0, 7.0])) if lean is None else float(lean)
    if lean: m = m.add_turn('chest', (0, 1, 0), -lean); m.pos['pelvis'] = m.pos['pelvis'] + f * (0.004 * lean / L)      # the hips slide forward a little as the back goes to the rest
    m.steps = moves; m.lean = lean
    return m

def sit(P, seat, face, seconds, mood='calm', seed=None, look=None, phone=None, sway=None, floor_z=0.0, lean=None):
    """a person sitting and waiting on a seat: seat = world point on the cushion under the hips (as human.sit), face =
    the way they look. Hands rest on the thighs (mood 'phone': one reads a phone; 'window': looks out of look['window']
    most of the time). sway = a Sway: on a moving bus. lean = degrees leaning back (None: drawn from the seed: 0, 3 or 7).
    Each sitter has the feet in their own place and moves one now and then (w.steps).
        s = waiting.sit(P, seat_point, 0.0, 30.0, mood='phone', seed=2, look=dict(window=(2, 3, 1.3)))"""
    seed = _seed_of(P, seed); rng = np.random.default_rng(seed); src = act.load('wait_114_05')
    if rng.integers(0, 2): src = src.mirror()
    # the actor crosses and stretches the legs (there is room in a studio): on a bus seat both feet stay on the floor
    both = (src.con['l'].min(1) > 0) & (src.con['r'].min(1) > 0)
    for sd in SIDES:
        src.pos['ank_' + sd][:] = np.median(src.pos['ank_' + sd][both], 0); src.con[sd][:] = 1.0
        for c in ('foot_' + sd, 'ball_' + sd): q = src.q[c][both].mean(0); src.q[c][:] = q / np.linalg.norm(q)
        kd = _n(src.d['knee_' + sd][both].mean(0)[None])[0]; src.d['knee_' + sd] = _n(0.25 * src.d['knee_' + sd] + 0.75 * kd)
    n = int((seconds + 0.6) * FPS); m = src.resample(_pingpong(src.n, n, int(rng.integers(0, src.n)), bool(rng.integers(0, 2))).astype(float))
    m.q['head'] = qfix(qnlerp(m.q['spine_03'], m.q['head'], np.full(m.n, 0.35)))
    m = act.seat_fit(m, P, seat, face, floor_z=floor_z, z_stand=1.03)
    m = _sit_own(m, P, face, seconds, np.random.default_rng(seed + 53), lean)
    moves = m.steps
    if sway is not None: m = _ride_sit(m, sway, rng)
    md = mood if mood in WEIGHTS and mood != 'calm' else ('ride' if sway is not None else 'calm')
    L = P['leg']; m = breathe(m, seed); side = None
    if mood == 'phone' and P.get('ph') is not None: side = phone if phone in SIDES else ('l' if P['ph'].parent_bone.endswith('_l') else 'r')
    m.steps = moves
    ks = looks(P, (seat[0], seat[1]), face, seconds, seed, md, look, eye_z=seat[2] + 0.72 * P['leg'] / 0.9)
    lk = Look([k[:3] for k in ks], reading=lambda t, ks=ks: ([k for k in ks if k[0] <= t] or [ks[0]])[-1][3] == 'phone'); lk.names = ks
    return Waiting(P, m, lk, [], mood, seed, phone_side=side, seated=True)

def talk(Pa, Pb, xy, face, seconds, seed=None, apart=1.05, look=None, calm=0.5):
    """two people who stand and talk: they face each other `apart` metres apart (0.9-1.2), centred on xy; Pa looks along
    face. The two bodies come from ONE captured conversation, so they stay in time with each other; the gestures are
    made smaller by `calm` (0 = as captured); whoever gestures less at a moment listens and nods. Returns (wa, wb).
        wa, wb = waiting.talk(Pa, Pb, (2.0, 0.5), math.radians(30), 20.0, seed=1);  wa.pose(Pa, t); wb.pose(Pb, t)"""
    seed = _seed_of(Pa, seed); rng = np.random.default_rng(seed); A, B = act.load('wait_18_08'), act.load('wait_19_08')
    if rng.integers(0, 2): A, B = B, A
    n0 = min(A.n, B.n); n = int((seconds + 0.6) * FPS); idx = _pingpong(n0, n, int(rng.integers(0, n0)), bool(rng.integers(0, 2))).astype(float)
    mir = bool(rng.integers(0, 2)); out = []; acts = []; c, s = math.cos(face), math.sin(face)
    for src in (A, B):
        m = src.mirror() if mir else src
        m = m.resample(idx); h = m.heading(); hm = float(np.median(h)); p = m.pos['pelvis'][:, :2]
        m = m._turn(-(h - hm) * 0.55, p, np.zeros(2))                       # the body turned away less than the actor's
        m = _centre(tone(m)); o = _calm_arms(m, rng); m = m.overlay(o, 'arms', calm)
        for c_ in m.d:
            if c_[:4] in ('palm', 'hand', 'lowe'): m.d[c_] = _n(smooth(m.d[c_], 2.5))      # mixed with the calm arms a palm can turn over in two frames
        m.q['head'] = qfix(qnlerp(m.q['spine_03'], m.q['head'], np.full(m.n, 0.5)))
        v = sum(np.linalg.norm(np.gradient(m.d['lowerarm_' + sd], axis=0), axis=1) for sd in SIDES) * FPS; acts.append(smooth(v[:, None], 45.0)[:, 0]); out.append(m)
    res = []
    for i, (P, m) in enumerate(zip((Pa, Pb), out)):
        sg = -1.0 if i == 0 else 1.0; L = act.Geom(P).leg; m = _straight(m, act.Geom(P)); pos = (xy[0] + sg * c * apart / 2, xy[1] + sg * s * apart / 2); f = face if i == 0 else face + math.pi
        m = breathe(m, seed + i)._turn(f, (0, 0), (pos[0] / L, pos[1] / L)); other = (Pa, Pb)[1 - i]
        lk_ = dict(look or {}); lk_['near'] = [other]
        ks = looks(P, pos, f, seconds, seed + 3 * i, 'talk', lk_); lk = Look([k[:3] for k in ks]); lk.names = ks
        # nods while the other one talks (gestures more)
        nods = []; r2 = np.random.default_rng(seed + 41 + i); t = r2.uniform(0.5, 2.5)
        while t < seconds:
            j = min(int(t * FPS), n - 1)
            if acts[1 - i][j] > 1.1 * acts[i][j]: nods.append((t, int(r2.integers(1, 4)), r2.uniform(0.07, 0.13)))
            t += r2.uniform(1.8, 4.0)
        res.append(Waiting(P, m, lk, [], 'talk', seed + i, nods=nods))
    return tuple(res)
