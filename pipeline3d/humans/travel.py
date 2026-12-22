"""pipeline3d/humans/travel.py: how our people get from A to B (22 Dec 2026, built on act.py, opt-in).

A walk of any length is put together from real captured pieces: standing -> first step (weight goes to the stance foot
first), loops of a real walk cut where the pose and speed match, a captured corner (sharp or smooth 90 degrees, bent to
the angle asked), a captured stop, a captured turn on the spot. The joined motion is then bent so the body passes the
path's points and stops on the mark, facing the way asked; act.Performance locks every footprint.

    import human, travel
    P = human.build('her', 'pax_f'); human.tune_poles(P)
    w = travel.go(P, [(-3, 0), (0, 0), (0, 2)], face_end=math.radians(90), t_go=0.4, seed=3)   # stand, walk, corner, stop
    w.pose(P, t)                      # every frame, any order (an act.Performance: hands / gaze go after it)
    w.seconds, w.marks                # marks (seconds): 'go' (first move), 'arrive' (standing on the mark), 'turned',
                                      # 'k1in' / 'k1out' (corner at path point 1)
    travel.go(P, [(0, 0), (6, 0)], stop=False, t_go=None)                      # already walking, walks on out of shot
    travel.turn(P, (0, 0), face0, face1)                                       # a turn while standing (any angle)
    travel.go(P, pts, ground=travel.stairs((1.0, 0), 0.0, 5, -0.17, 0.29))     # steps: see stairs(), go_steps()
    travel.Suitcase(P, w, side='r')                                            # a pulled cabin case: see the class

seed picks the takes (other actors), mirrored or not, the speed (1.0-1.35 m/s unless speed= is given), how much the
arms swing and small timing changes, so two walkers are never copies. A short-legged figure steps faster (cadence goes
with 1 / sqrt(leg length), speed with sqrt(leg length)), so a child beside an adult takes more, shorter steps.
style: 'plain' | 'brisk' | 'slow' (which walk is looped) + optional ' smooth' (rounded corners instead of sharp ones).
Units: metres and radians outside; inside a Motion positions are in leg lengths (act.py).
"""
import math, os, random
import numpy as np
import act
from act import FPS, SIDES, smooth, ss, unwrap_near

REF_LEG = 0.87                      # the leg length the speeds in m/s are meant for (an adult)
R = math.radians

# ---------------------------------------------------------------- the pieces (CMU takes, seconds)
# cut = part of the take that is used; win_in / win_out = where another piece may be joined on (seconds of the cut piece)
WALKS = {'plain': [('35_01', 0.0, 2.97), ('35_02', 0.0, 3.4), ('104_19w', 0.0, 2.9)], 'brisk': [('07_01', 0.0, 2.6), ('07_02', 0.0, 2.7)],
         'slow': [('16_34', 0.0, 1.9), ('83_36w', 0.0, 2.3)]}
STARTS = [dict(take='83_37', cut=(0.0, 3.5), out=(1.7, 3.3)), dict(take='83_36', cut=(0.5, 4.1), out=(1.7, 3.4)),
          dict(take='82_08', cut=(0.0, 5.0), out=(2.0, 4.5)), dict(take='104_19', cut=(0.6, 5.0), out=(1.9, 4.2))]
STOPS = [dict(take='16_33', cut=(0.0, 2.38), win=(0.15, 1.3)), dict(take='16_34', cut=(0.0, 2.9), win=(0.15, 1.6)),
         dict(take='83_37', cut=(5.6, 7.98), win=(0.15, 1.5)), dict(take='83_36', cut=(6.0, 8.85), win=(0.15, 1.4)),
         dict(take='104_19', cut=(3.6, 7.68), win=(0.15, 1.5))]
# corners: sign = the way the take turns (+1 left); mirrored they serve the other way
CORNERS = {'sharp': [dict(take='69_24', cut=(0.0, 3.55), sign=1, win=(0.15, 0.85), out=(2.1, 3.35)),
                     dict(take='69_20', cut=(0.0, 4.2), sign=-1, win=(0.3, 1.45), out=(3.05, 4.0))],
           'smooth': [dict(take='69_31', cut=(0.0, 3.1), sign=1, win=(0.15, 0.5), out=(2.5, 2.95)),
                      dict(take='69_28', cut=(0.0, 3.87), sign=-1, win=(0.15, 0.9), out=(2.95, 3.7))]}
TURNS = {90: [dict(take='69_16', cut=(1.45, 3.75), sign=1), dict(take='69_16', cut=(3.35, 5.65), sign=1), dict(take='69_16', cut=(5.35, 8.2), sign=1),
              dict(take='69_18', cut=(0.3, 2.85), sign=-1), dict(take='69_18', cut=(5.45, 8.0), sign=-1)],
         180: [dict(take='69_16', cut=(1.45, 5.65), sign=1), dict(take='69_16', cut=(3.35, 8.2), sign=1), dict(take='69_18', cut=(0.3, 4.15), sign=-1)]}
DERIVED = {'83_36w': ('83_36', 2.0, 4.3), '104_19w': ('104_19', 2.3, 5.2)}     # walks cut out of longer takes

RAW_CUT = {'82_08': (8.3, 13.3)}                                             # long takes: only this part is kept (bake())
USED = ('35_01', '35_02', '104_19', '07_01', '07_02', '16_33', '16_34', '83_36', '83_37', '82_08', '69_24', '69_20', '69_31', '69_28', '69_16', '69_18')

def _src(name):
    """a take by name: the copy in motions/takes ('<id>_tv', written by bake()) or else the full take, cut the same"""
    if name in DERIVED: n, a, b = DERIVED[name]; return _src(n).cut(a, b)
    try: m = act.load(name + '_tv')
    except FileNotFoundError:
        m = act.load(name); m = m.cut(*RAW_CUT[name]) if name in RAW_CUT else m
    m.name = name; return m

def bake():
    """save the takes this module uses into motions/takes as <id>_tv.npz (run once with ACT_TAKES pointing at the full
    takes), so nothing depends on a folder outside the repo"""
    for n in USED:
        m = act.load(n); m = m.cut(*RAW_CUT[n]) if n in RAW_CUT else m; act.save(m, n + '_tv'); print('baked', n, '%.1f s' % m.seconds)

def _piece(d, mirror=False):
    key = (d['take'], d['cut'], mirror)
    if key not in _PIECES:
        m = _src(d['take']).cut(*d['cut'])
        _PIECES[key] = m.mirror() if mirror else m
    return _PIECES[key]                                  # shared: never changed in place
_PIECES = {}

# ---------------------------------------------------------------- measuring a motion
def _pxy(m, sigma=10.0): return smooth(m.pos['pelvis'][:, :2], sigma)

def speed_of(m, sigma=10.0):
    """(n,) speed of the body over the floor, leg lengths / s (the step's own sway smoothed away)"""
    return np.linalg.norm(np.gradient(_pxy(m, sigma), axis=0), axis=1) * FPS

def dist_of(m):
    """(n,) distance walked up to each frame, leg lengths"""
    c = m.__dict__.setdefault('_fc', {})
    if 'd' not in c: v = speed_of(m); c['d'] = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1])) / FPS])
    return c['d']

def course(m):
    """(n,) the way the body travels (radians, unwrapped); the way it faces where it stands"""
    h = m.heading(); p = _pxy(m, 16.0); v = np.gradient(p, axis=0) * FPS; sp = np.linalg.norm(v, axis=1)
    c = unwrap_near(np.arctan2(v[:, 1], v[:, 0]), h); k = np.clip((sp - 0.3) / 0.4, 0, 1)
    return h + k * (c - h)

def strikes(m, s):
    """frames at which foot s lands"""
    return [a for a, b in act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4)) if a > 0]

def onset(m, v=0.07):
    """frame at which a standing body starts to go (the weight shift before the first step)"""
    sp = speed_of(m, 5.0); i = int(np.argmax(sp > 0.35)); j = i
    while j > 0 and sp[j] > v: j -= 1
    lift = [a for s in SIDES for a, b in act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4) == 0) if a > 0]
    return max(0, min([j] + [a - 12 for a in lift if a > 0]))

def rest(m, v=0.18):
    """frame at which a stopping body stands (both feet down, the body nearly still)"""
    sp = speed_of(m, 5.0); both = (m.con['l'].max(1) > 0) & (m.con['r'].max(1) > 0); i = m.n - 1
    while i > 0 and sp[i - 1] < v and both[i - 1]: i -= 1
    return i

def _rot(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s], [s, c]])

# ---------------------------------------------------------------- joining at the best moment
def _feats(m, frames):
    c = m.__dict__.setdefault('_fc', {})
    if 'h' not in c: c['h'] = m.heading()
    for i in frames:
        if int(i) not in c: c[int(i)] = act._feat(m, int(i), c['h'])
    return np.array([c[int(i)] for i in frames])

def _link(a, b, fa, fb, extra=None, blend=0.3):
    """a, then b, joined where frame (one of fa) of a matches frame (one of fb) of b best; extra (len fa, len fb) is
    added to the mismatch. Returns (motion, frame in a, frame in b, cost)."""
    w = max(2, int(round(blend * FPS)) // 2)
    fa = np.array([i for i in fa if w < i < a.n - 1 - w]); fb = np.array([j for j in fb if w < j < b.n - 1 - w])
    D = np.linalg.norm(_feats(a, fa)[:, None] - _feats(b, fb)[None], axis=2)
    if extra is not None: D = D + extra(fa[:, None], fb[None, :])
    x = np.unravel_index(np.argmin(D), D.shape); ia, ib = int(fa[x[0]]), int(fb[x[1]])
    return act.join2(a, b, ia / FPS, ib / FPS, blend), ia, ib, float(D[x])

class _Chain:
    """the motion so far + the frames that matter (keys) + where the next piece may join on"""
    def __init__(self, m, out):
        self.m = m.copy(); self.out = list(out); self.keys = []; self.log = []
    def key(self, f, xy=None, face=None, name=None, straight=True):
        self.keys.append([int(f), None if xy is None else np.array(xy, float), face, straight]); self.kf = int(f)
        if name: self.m.marks[name] = f / FPS
    def add(self, b, fb, out, extra=None, blend=0.3, fa=None, tag=''):
        """join b on; returns the shift to add to b's frames. out = b's frames where the next may join"""
        m, ia, ib, c = _link(self.m, b, self.out if fa is None else fa, fb, extra, blend)
        mk = dict(self.m.marks); mk.update({k: t + (ia - ib) / FPS for k, t in b.marks.items()})
        self.m = m; self.m.marks = mk; sh = ia - ib; self.out = [j + sh for j in out if j > ib + 6]; self.log.append((tag, b.name, round(ia / FPS, 2), round(ib / FPS, 2), round(c, 2)))
        return sh

# ---------------------------------------------------------------- walk loops
def _loop(name, mirror, cycles):
    """a straight walk of about <cycles> gait cycles made by looping the take between two matching foot strikes"""
    key = (name, mirror)
    if key not in _LOOPS:
        m = _src(name); m = m.mirror() if mirror else m; best = None
        for s in SIDES:
            st = [f for f in strikes(m, s) if 9 <= f < m.n - 10]
            for x in range(len(st)):
                for y in range(x + 1, len(st)):
                    c = float(np.linalg.norm(_feats(m, [st[x]])[0] - _feats(m, [st[y]])[0])) - 0.25 * (y - x)
                    if best is None or c < best[0]: best = (c, st[x], st[y])
        if best is None: raise ValueError('travel: no loop in take %s' % name)
        _, i, j = best
        # straight: the same heading at both ends, the way from one to the other along +x
        h = m.heading(); ang = np.zeros(m.n); ang[i:j + 1] = -(h[j] - h[i]) * np.linspace(0, 1, j - i + 1); ang[j + 1:] = ang[j]
        p = m.pos['pelvis'][:, :2]; v = np.diff(p, axis=0); c, s_ = np.cos(ang[:-1]), np.sin(ang[:-1])
        newp = np.concatenate([p[:1], p[:1] + np.cumsum(np.stack([c * v[:, 0] - s_ * v[:, 1], s_ * v[:, 0] + c * v[:, 1]], 1), 0)])
        m = m._turn(ang, p, newp - p); q = _pxy(m, 3.0); d = q[j] - q[i]
        m = m._turn(-math.atan2(d[1], d[0]), q[i].copy(), -q[i])
        _LOOPS[key] = (m, i, j)
    m, i, j = _LOOPS[key]; out = m.copy(); cf = _cycle(m)[0]
    while out.n < i + cycles * cf + (m.n - j) + 12:
        f = out.n - 1 - (m.n - 1 - j)                          # the frame of `out` that is m's frame j
        out = act.join2(out, m, f / FPS, i / FPS, 0.3)
    return out
_LOOPS = {}

def _cycle(m):
    """(frames, leg lengths) of one gait cycle of a steady walk"""
    st = strikes(m, 'l'); d = dist_of(m)
    if len(st) < 2: st = strikes(m, 'r')
    return float(np.median(np.diff(st))), float(np.median(np.diff(d[st])))

# ---------------------------------------------------------------- corners and turns: where they begin and end
def _corner(d, mirror):
    """a captured corner: motion, frames in / out (walking straight before / after), their places seen from the
    corner point, the angle walked, and how the body's course differs from the straight lines there"""
    m = _piece(d, mirror); h = m.heading(); p = _pxy(m); n = m.n
    e0, e1 = (int(x * FPS) for x in d['win']); o0, o1 = (int(x * FPS) for x in d['out']); o1 = min(o1, n - 12)
    h0 = float(np.mean(h[e0:e1])); h1 = float(np.mean(h[o0:o1])); mid = int(np.argmax(np.abs(h - h0) > 0.5 * abs(h1 - h0)))
    fi = mid
    while fi > e0 + 6 and abs(h[fi] - h0) > R(7): fi -= 1
    fo = mid
    while fo < o1 - 6 and abs(h[fo] - h1) > R(7): fo += 1
    fi = max(e0 + 6, fi - 10); fo = min(o1 - 6, fo + 10)
    ci = math.atan2(*(p[fi] - p[max(0, e0 - 6)])[::-1]); co = math.atan2(*(p[o1] - p[fo])[::-1]); co = float(unwrap_near(co, ci + (h1 - h0)))
    ui = np.array([math.cos(ci), math.sin(ci)]); uo = np.array([math.cos(co), math.sin(co)]); cr = ui[0] * uo[1] - ui[1] * uo[0]
    if abs(cr) > 0.3:
        w = p[fo] - p[fi]; a = (w[0] * uo[1] - w[1] * uo[0]) / cr; A = p[fi] + ui * a
    else: A = p[fi + int(np.argmax((p[fi:fo + 1] - p[fi]) @ ui))]
    cs = course(m)
    return dict(m=m, fi=fi, fo=fo, rin=_rot(-ci) @ (p[fi] - A), rout=_rot(-co) @ (p[fo] - A), ang=co - ci,
                dci=float(cs[fi] - ci), dco=float(cs[fo] - co), win=list(range(e0, min(e1, fi) + 1)), out=list(range(fo, o1 + 1)))

def _gentle(loop, cyc_f, cyc_d, r):
    """a bend too small for a corner take: a stretch of the walk loop, steered"""
    d = dist_of(loop); fi = int(1.3 * cyc_f); fo = int(np.argmax(d > d[fi] + 2 * r)); cs = course(loop)
    return dict(m=loop, fi=fi, fo=fo, rin=np.array([-r, 0.0]), rout=np.array([r, 0.0]), ang=0.0, dci=float(cs[fi]), dco=float(cs[fo]),
                win=list(range(9, fi + 1)), out=list(range(fo, min(loop.n - 10, fo + int(1.2 * cyc_f)))))

def _turn_piece(d, mirror):
    """a captured turn on the spot: motion, the frame the turn starts (still standing) and the frame it is over"""
    m = _piece(d, mirror); h = m.heading(); n = m.n; a = h[-1] - h[0]
    f0 = int(np.argmax(np.abs(h - h[0]) > R(4))); f1 = n - 1 - int(np.argmax(np.abs(h[::-1] - h[-1]) > R(4)))
    lift = [x for s in SIDES for x, y in act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4) == 0)]
    land = [y for s in SIDES for x, y in act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4) == 0)]
    f0 = max(10, min([f0 - 6] + [x - 14 for x in lift if x > 0])); f1 = min(n - 11, max([f1 + 6] + [y + 8 for y in land if y < n]))
    if abs(a) > R(135):                                   # two quarter turns in the take: the wait between them goes
        w = np.abs(np.gradient(h)) * FPS; still = smooth((w < R(22)).astype(float)[:, None], 6.0)[:, 0]; still[:f0] = 0; still[f1:] = 0
        m2 = m.speed(lambda t: 1.0 + 3.0 * still[min(n - 1, int(t * FPS))]); k = lambda f: int(np.searchsorted(np.cumsum(1.0 / (1.0 + 3.0 * still)), f + 1))
        f1 = min(m2.n - 11, int(round(np.sum(1.0 / (1.0 + 3.0 * still[:f1]))))); f0 = int(round(np.sum(1.0 / (1.0 + 3.0 * still[:f0])))); m = m2
    return dict(m=m, f0=f0, f1=f1, ang=float(a))

# ---------------------------------------------------------------- bending the travel through the keys
def warp(m, keys):
    """bend the joined motion so that at each key frame the pelvis is over the key's point and the body travels / faces
    the key's way: keys [(frame, xy or None, direction or None)], in leg lengths. Between two keys the change is spread
    over the distance the feet travel, so a standing foot is not moved (act.Performance then locks each print)."""
    keys = sorted(keys, key=lambda k: k[0]); n = m.n; p = m.pos['pelvis'][:, :2]; cs = course(m)
    sp = sum(np.linalg.norm(np.diff(m.pos[k][:, :2], axis=0), axis=1) for k in ('ank_l', 'ank_r')) + 1e-6
    prog = np.concatenate([[0.0], np.cumsum(sp)])
    def spread(vals):                                  # vals per key (None = free) -> per frame, by progress
        ks = [(k[0], v) for k, v in zip(keys, vals) if v is not None]
        if not ks: return None
        out = np.zeros((n,) + np.shape(ks[0][1]))
        out[:ks[0][0] + 1] = ks[0][1]; out[ks[-1][0]:] = ks[-1][1]
        for (f0, v0), (f1, v1) in zip(ks[:-1], ks[1:]):
            if f1 <= f0: continue
            u = (prog[f0:f1 + 1] - prog[f0]) / max(prog[f1] - prog[f0], 1e-9); u = np.clip(smooth(u[:, None], 5.0)[:, 0], 0, 1)
            u = (u - u[0]) / max(u[-1] - u[0], 1e-9)
            out[f0:f1 + 1] = np.asarray(v0) + (np.asarray(v1) - np.asarray(v0)) * (u[:, None] if np.ndim(v0) else u)
        return out
    dh = []; last = 0.0
    for f, xy, c in [k[:3] for k in keys]:
        if c is None: dh.append(None); continue
        last = float(unwrap_near(c - cs[f], last)); dh.append(last)
    ang = spread(dh); ang = np.zeros(n) if ang is None else ang
    v = np.diff(p, axis=0); c, s = np.cos(ang[:-1]), np.sin(ang[:-1])
    newp = np.concatenate([p[:1], p[:1] + np.cumsum(np.stack([c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1]], 1), 0)])
    off = spread([None if xy is None else np.asarray(xy, float) - newp[f] for f, xy, c in [k[:3] for k in keys]])
    if off is not None: newp = newp + off
    out = m._turn(ang, p, newp - p)
    # a straight stretch stays straight: what is left of a slow drift off the line between two keys is taken out
    q = _pxy(out, 34.0); lat = np.zeros(n); kx = [k for k in keys if k[1] is not None]; d2 = np.zeros((n, 2))
    for k0, k1 in zip(kx[:-1], kx[1:]):
        f0, f1 = k0[0], k1[0]; ch = np.asarray(k1[1], float) - np.asarray(k0[1], float); ln = np.linalg.norm(ch)
        if (len(k1) > 3 and not k1[3]) or f1 - f0 < 50 or ln < 0.8: continue
        u = ch / ln; nrm = np.array([-u[1], u[0]]); dev = (q[f0:f1 + 1] - np.asarray(k0[1], float)) @ nrm
        w = np.minimum(1.0, np.minimum(np.arange(f1 - f0 + 1), np.arange(f1 - f0, -1, -1)) / 45.0); w = w * w * (3 - 2 * w)
        dev = dev - (dev[0] + (dev[-1] - dev[0]) * np.linspace(0, 1, len(dev)))
        d2[f0:f1 + 1] = -(dev * w)[:, None] * nrm[None]
    if np.abs(d2).max() > 1e-4: out = out._turn(0.0, (0, 0), smooth(d2, 6.0))
    out.marks = dict(m.marks); out.stretch = [round(float(np.linalg.norm(np.asarray(b[1]) - np.asarray(a[1])) / max(1e-6, np.linalg.norm(p[b[0]] - p[a[0]]))), 2) for a, b in zip(kx[:-1], kx[1:]) if np.linalg.norm(p[b[0]] - p[a[0]]) > 0.5]
    return out

def _pin(m, pins):
    """the stances named in pins [(side, frame)] stand exactly where the foot is at that frame (a tread needs the foot
    to the centimetre); the steps before and after bridge the change"""
    if not pins: return m
    st = getattr(m, 'stretch', None); m = m.copy(); m.stretch = st
    for s in SIDES:
        a = m.pos['ank_' + s]; n = m.n; d = np.zeros((n, 2)); runs = act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4)); fixed = np.zeros(n, bool)
        for i0, i1 in runs:
            f = [f for sd, f in pins if sd == s and i0 <= f < i1]
            if f: d[i0:i1] = a[f[0], :2] - a[i0:i1, :2]
            fixed[i0:i1] = True
        for g0, g1 in act._runs(~fixed):
            A = d[g0 - 1] if g0 > 0 else np.zeros(2); B = d[g1] if g1 < n else np.zeros(2); u = ss(np.arange(1, g1 - g0 + 1) / (g1 - g0 + 1.0))[:, None]
            d[g0:g1] = A * (1 - u) + B * u
        a[:, :2] += d
    return m

# ---------------------------------------------------------------- variety
def arm_swing(m, k):
    """the arms swing k times as far about their own middle (0.7 = held quieter, 1.2 = freer)"""
    if abs(k - 1.0) < 1e-3: return m
    m = m.copy(); hz = act.qyaw(m.heading()); iz = act.qinv(hz)
    for s in SIDES:
        for b in ('upperarm_', 'lowerarm_', 'hand_', 'palm_'):
            d = act.qrot(iz, m.d[b + s]); mid = act._n(smooth(d, 40.0)); kk = k if b != 'palm_' else 1.0
            m.d[b + s] = act.qrot(hz, act._n(mid + (d - mid) * kk))
    return m

def _uneven(m, rng, amt=0.035):
    """a person's steps are not a metronome: the pace drifts a few per cent over seconds"""
    ph = [rng.uniform(0, 6.28) for _ in range(3)]; fr = [rng.uniform(0.15, 0.3), rng.uniform(0.35, 0.6), rng.uniform(0.7, 1.0)]
    return m.speed(lambda t: 1.0 + amt * sum(math.sin(6.28 * f * t + p) for f, p in zip(fr, ph)) / 1.6)

def _pad(m, front=0.0, back=0.0, f_go=0, f_rest=None):
    """more standing before the first move / after the stop: the standing frames played to and fro (a slow sway)"""
    idx = np.arange(m.n, dtype=float)
    nf = int(round(front * FPS)); nb = int(round(back * FPS)); pre = np.zeros(0); post = np.zeros(0)
    if nf > 0:
        span = max(int(f_go), 1); x = np.arange(nf, 0, -1); pre = np.abs(((x + span) % (2 * span)) - span).astype(float)      # ends at frame 0+
    if nb > 0:
        a = (m.n - 1) if f_rest is None else int(f_rest); span = max(m.n - 1 - a, 1); x = np.arange(1, nb + 1)
        post = (m.n - 1) - np.abs(((x + span) % (2 * span)) - span).astype(float)
    out = m.resample(np.concatenate([pre, idx, post])) if (nf or nb) else m
    out.marks = {k: t + nf / FPS for k, t in m.marks.items()}; return out

# ---------------------------------------------------------------- the walk
def _leg(P):
    if '_tv_leg' not in P: P['_tv_leg'] = act.Geom(P).leg
    return P['_tv_leg']

def _pick(rng, items): return items[rng.randrange(len(items))]

def plan(L, path, face_end=None, face_start=None, t_go=0.4, stop=True, speed=None, style='plain', seed=0, after=0.8,
         turn_wait=0.0, swing=None, uneven=True, zones=()):
    """the Motion of go() for a leg length L (no figure needed): see go()"""
    rng = random.Random(1000003 * (seed + 1) + 17); pts = [np.array(p[:2], float) / L for p in path]
    if len(pts) < 2: raise ValueError('travel.go: a path needs two points (use travel.turn to turn on the spot)')
    st = style.split(); kind = ([s for s in st if s in WALKS] or ['plain'])[0]; ckind = 'smooth' if 'smooth' in st else 'sharp'
    v = (1.0 + 0.35 * rng.random()) if speed is None else float(speed)
    if speed is None and kind == 'slow': v *= 0.8
    if speed is None and kind == 'brisk': v *= 1.12
    wname = _pick(rng, WALKS[kind])[0]; wmir = rng.random() < 0.5
    base = _loop(wname, wmir, 2); cyc_f, cyc_d = _cycle(base); vn = cyc_d / (cyc_f / FPS)
    r = v / (REF_LEG * vn); ft = min(1.22, max(0.85, r ** 0.5)); sf = min(1.25, max(0.7, r / ft))      # pace: half steps, half cadence
    tau = ft * math.sqrt(REF_LEG / L)                                                               # short legs step faster
    dirs = [math.atan2(*(b - a)[::-1]) for a, b in zip(pts[:-1], pts[1:])]
    for i in range(1, len(dirs)): dirs[i] = float(unwrap_near(dirs[i], dirs[i - 1]))
    lens = [float(np.linalg.norm(b - a)) for a, b in zip(pts[:-1], pts[1:])]
    def stream(dist): return _loop(wname, wmir, dist / (cyc_d * sf) + 2.5)
    WD = 4.0                                                                    # cost of 100 % wrong stride length
    def reach(ch, b, fb, fkey, D, out, tag, direct=True, dry=False):
        """join piece b on so that about D (leg lengths) lie between the chain's last key and b's frame fkey: straight
        on, or with as much of the walk loop in between as fits. Returns b's frame shift."""
        da = dist_of(ch.m); db = dist_of(b); k0 = ch.kf; Dn = max(D, 0.05) / sf
        ex = lambda i, j: WD * np.abs(np.log(np.maximum((da[i] - da[k0]) + (db[fkey] - db[j]), 0.02) / Dn))
        opt = []
        if direct:
            m1, ia, ib, c1 = _link(ch.m, b, ch.out, fb, ex); opt.append((c1, 0))
        dmin = min(da[i] - da[k0] for i in ch.out) + db[fkey] - db[max(fb)]
        if Dn - dmin > 0.35 * cyc_d or not direct:
            s = stream(max(Dn - dmin, 0.5)); m2, ia2, ib2, c2 = _link(ch.m, s, ch.out, range(9, int(9 + cyc_f + 2)))
            d2 = dist_of(m2); sh = ia2 - ib2
            ex2 = lambda i, j: WD * np.abs(np.log(np.maximum((d2[i] - d2[k0]) + (db[fkey] - db[j]), 0.02) / Dn))
            fa2 = range(ia2 + 12, m2.n - 10); m3, ia3, ib3, c3 = _link(m2, b, fa2, fb, ex2); opt.append((c2 * 0.5 + c3, 1))
        if dry: return min(opt)[0]
        if min(opt)[1] == 0: return ch.add(b, fb, out, ex, tag=tag)
        ch.add(s, range(9, int(9 + cyc_f + 2)), range(12, s.n - 10), tag='walk'); return ch.add(b, fb, out, ex2, tag=tag)

    # ---- the beginning
    f0 = dirs[0] if face_start is None else float(unwrap_near(face_start, dirs[0]))
    if t_go is None:
        s = stream(lens[0]); ch = _Chain(s, range(12, s.n - 10)); ch.key(10, pts[0], dirs[0]); ch.m.marks['go'] = 0.0; lead = 10
    else:
        d = _pick(rng, STARTS); s = _piece(d, rng.random() < 0.5); g = onset(s)
        o0, o1 = (int(x * FPS) for x in d['out'])
        if abs(f0 - dirs[0]) > R(35):                                             # turn to the way first, then go
            tp = _turn_for(f0, dirs[0], rng); ch = _Chain(tp['m'], range(tp['f1'], tp['m'].n - 10)); ch.key(0, pts[0], f0); ch.m.marks['go'] = tp['f0'] / FPS
            sh = ch.add(s, range(9, max(g, 12)), range(o0, o1), tag='start'); ch.key(g + sh, pts[0], dirs[0])
        else:
            ch = _Chain(s, range(o0, o1)); ch.key(0, pts[0], f0); ch.m.marks['go'] = g / FPS
            if g > 3: ch.key(g, pts[0], f0)
    prev = pts[0]; pins = []
    def do_zones(j, prev):
        """steps on stretch j: one footprint on every tread (keys at the moments the body passes over each foot)"""
        for z in zones:
            at = np.array(z['at'][:2], float) / L; u = np.array([math.cos(z['face']), math.sin(z['face'])]); a_, b_ = pts[j], pts[j + 1]
            w = (b_ - a_) / max(np.linalg.norm(b_ - a_), 1e-9); t_ = (at - a_) @ w
            if abs(u @ w) < 0.9 or not (0.0 < t_ < np.linalg.norm(b_ - a_)) or abs((at - a_) @ np.array([-w[1], w[0]])) > 1.5: continue
            n = z['n']; go_ = z['going'] / L; toe, heel = 0.225, 0.08; sgn = 1.0 if u @ w > 0 else -1.0
            if sgn < 0: raise ValueError('travel: walk steps in the direction given to stairs() (use a negative rise to go down)')
            d = [-(toe + (0.17 if z['rise'] > 0 else 0.0))] + [(k - 1) * go_ + heel + 0.02 for k in range(1, n + 1)]
            st = stream((n + 5) * cyc_d / 2 + 2 * cyc_d); ev = sorted((a, b, s_) for s_ in SIDES for a, b in act._runs(act._tidy(st.con[s_].max(1) > 0, 3, 4)) if a > 1.2 * cyc_f)
            fr = []
            for a, b, s_ in ev[:n + 1]:
                dx = st.pos['pelvis'][a:b, 0] - st.pos['ank_' + s_][a:b, 0]; fr.append(a + int(np.argmin(np.abs(dx))))
            base = a_ + w * t_; Ks = [base + w * x for x in d]
            sh = reach(ch, st, range(9, fr[0] - 3), fr[0], float(np.linalg.norm(Ks[0] - prev)), range(fr[-1] + 2, min(st.n - 10, fr[-1] + int(1.3 * cyc_f))), 'steps', direct=False)
            for i_, (f, K) in enumerate(zip(fr, Ks)): ch.key(f + sh, K, None, 'step%d' % i_); pins.append((ev[i_][2], f + sh))
            ch.keys[-1][2] = dirs[j]; prev = Ks[-1]
        return prev
    # ---- every corner
    for k in range(1, len(pts) - 1):
        prev = do_zones(k - 1, prev); W = pts[k]; phi = dirs[k] - dirs[k - 1]; di, do = dirs[k - 1], dirs[k]
        if abs(phi) > R(140):                                                     # back the way we came: stop, turn on the spot, go
            _stop_on(ch, reach, rng, W, di, np.linalg.norm(W - prev)); tp = _turn_for(di, do, rng)
            sh = ch.add(tp['m'], range(9, tp['f0'] + 1), range(tp['f1'], tp['m'].n - 10), tag='turn'); ch.key(tp['f1'] + sh, W, do, 'k%dout' % k)
            d = _pick(rng, STARTS); s = _piece(d, rng.random() < 0.5); g = onset(s); o0, o1 = (int(x * FPS) for x in d['out'])
            ch.add(s, range(9, max(g, 12)), range(o0, o1), tag='start'); prev = W; continue
        if abs(phi) < R(28):
            rr = min(0.7, 0.45 * lens[k - 1], 0.45 * lens[k]); c = _gentle(stream(2 * rr + cyc_d), cyc_f, cyc_d, rr)
        else:
            sg = 1 if phi > 0 else -1; cands = []
            for d in CORNERS['smooth' if (ckind == 'smooth' or abs(phi) < R(55)) else 'sharp']:
                c = _corner(d, d['sign'] != sg); Ki = W + _rot(di) @ c['rin']
                cands.append((reach(ch, c['m'], c['win'], c['fi'], float(np.linalg.norm(Ki - prev)), c['out'], 'corner', dry=True) + 0.3 * rng.random(), len(cands), c))
            c = min(cands)[2]
        Ki = W + _rot(di) @ c['rin']; Ko = W + _rot(do) @ c['rout']
        sh = reach(ch, c['m'], c['win'], c['fi'], float(np.linalg.norm(Ki - prev)), c['out'], 'corner')
        ch.key(c['fi'] + sh, Ki, di + c['dci'], 'k%din' % k); ch.key(c['fo'] + sh, Ko, do + c['dco'], 'k%dout' % k, straight=False); prev = Ko
    # ---- the end
    prev = do_zones(len(pts) - 2, prev); W = pts[-1]; D = float(np.linalg.norm(W - prev)); dl = dirs[-1]
    if stop:
        fe = dl if face_end is None else float(unwrap_near(face_end, dl)); small = abs(fe - dl) <= R(25)
        fr = _stop_on(ch, reach, rng, W, fe if small else dl, D, name='arrive')
        if not small:
            tp = _turn_for(dl, fe, rng); w0 = fr + int(turn_wait * FPS)
            fa = [f for f in range(w0, ch.m.n - 10)] or [ch.m.n - 11]
            sh = ch.add(tp['m'], range(9, tp['f0'] + 1), [], fa=fa[:40], extra=lambda i, j: 0.004 * (i - w0) + 0.004 * (tp['f0'] - j), tag='turn')
            ch.key(tp['f0'] + sh, W, dl); ch.key(tp['f1'] + sh, W, fe, 'turned'); fr = tp['f1'] + sh
        ch.m = ch.m.cut(0, min(ch.m.seconds, fr / FPS + after))
        if ch.m.n - 1 > fr + 6: ch.key(ch.m.n - 1, W, fe)
        m = _pin(warp(ch.m, ch.keys), pins); st_0 = m.stretch
        m = _pad(m, back=max(0.0, after - (m.n - 1 - fr) / FPS), f_rest=fr)
    else:
        dd = dist_of(ch.m)
        if dd[-10] - dd[ch.kf] < D / sf + 0.3 * cyc_d:
            s = stream(D + 2 * cyc_d); ch.add(s, range(9, int(9 + cyc_f + 2)), range(12, s.n - 10), tag='walk'); dd = dist_of(ch.m)
        f = int(np.argmax(dd > dd[ch.kf] + D / sf)) or ch.m.n - 11
        ch.key(f, W, dl, 'arrive'); m = _pin(warp(ch.m, ch.keys), pins); st_0 = m.stretch; m = m.cut(0, f / FPS)
    for z in zones:                                                             # into the climb: the trunk leans a little forward on steps (more going up)
        if 'step0' in m.marks:
            f0 = int(m.marks['step0'] * FPS); f1 = int(m.marks['step%d' % z['n']] * FPS); x = np.zeros(m.n); x[max(0, f0 - 10):f1] = 7.0 if z['rise'] > 0 else 2.5
            mk = dict(m.marks); m = m.add_turn('chest', (0, 1, 0), smooth(x[:, None], 14.0)[:, 0]); m.marks = mk
    g = m.marks.get('go', 0.0); st_ = st_0
    # ---- the person
    sw = (0.8 + 0.4 * rng.random()) if swing is None else swing; m = arm_swing(m, sw)
    if t_go is not None:
        m = m.cut(max(0.0, g - t_go * tau)); g2 = m.marks.get('go', 0.0)
        if g2 < t_go * tau - 0.02: m = _pad(m, front=t_go * tau - g2, f_go=max(2, int(g2 * FPS)))
    if uneven: m = _uneven(m, rng)
    m = m.speed(tau)
    m.info = dict(log=ch.log, stop=bool(stop), stretch=st_, speed=v, walk=wname, mirror=wmir, swing=sw, tau=tau, sf=sf); return m

def _turn_for(a0, a1, rng):
    """the captured turn on the spot that fits a turn from a0 to a1 best (mirrored when it turns the other way)"""
    phi = a1 - a0; sg = 1 if phi > 0 else -1; d = _pick(rng, TURNS[90 if abs(phi) <= R(135) else 180])
    return _turn_piece(d, d['sign'] != sg)

def _stop_on(ch, reach, rng, W, face, D, name=None):
    """a captured stop joined on so the body comes to rest over W (the best fitting of the stops, a little luck in
    it); returns the frame at which it stands"""
    cands = []
    for d in STOPS:
        for mir in (False, True):
            s = _piece(d, mir); fr = rest(s); e0, e1 = (int(x * FPS) for x in d['win'])
            cands.append((reach(ch, s, range(e0, e1), fr, D, range(fr, s.n - 10), 'stop', dry=True) + 0.3 * rng.random(), len(cands), s, fr, e0, e1, d['take']))
    _, _, s, fr, e0, e1, nm = min(cands)
    sh = reach(ch, s, range(e0, e1), fr, D, range(fr, s.n - 10), 'stop:' + nm); ch.key(fr + sh, W, face, name); return fr + sh

class Walk(act.Performance):
    """an act.Performance with .marks (seconds) and .info (what was picked); on a ground with steps the swinging foot
    clears every edge on a smooth arc"""
    CLEAR = 0.025
    def __init__(self, P, m, ground=None, **kw):
        act.Performance.__init__(self, P, m, ground=ground, **kw); self.marks = dict(m.marks); self.info = getattr(m, 'info', {})
    def at(self, t):
        """world (x, y) of the body, heading (rad) at second t"""
        i = min(self.n - 1, max(0, int(round(t * FPS)))); return float(self.pel[i, 0]), float(self.pel[i, 1]), float(self.head[i])
    def sample(self, t):
        # past the end a standing figure keeps the small sway of its last second (to and fro) instead of freezing
        T = self.seconds; w = min(0.9, T - self.marks.get('turned', self.marks.get('arrive', T)) - 0.1) if self.info.get('stop') else 0.0
        if t > T and w > 0.25: x = (t - T) % (2 * w); t = T - (x if x < w else 2 * w - x)
        return act.Performance.sample(self, t)
    def _legs(self, reach):
        if self.ground is not None: self._clear()
        act.Performance._legs(self, reach)
    def _clear(self):
        G = self.g; n = self.n; dz = act.ankle_lift(self.m, G); raw = {s: self.m.pos['ank_' + s][:, 2] * G.leg + dz[s] for s in SIDES}
        for s in SIDES:
            a = self.ank[s]; q = self.fq[s]; b = self.bq[s]; on = np.zeros(n, bool)
            for t0, t1, p, _ in self.prints[s]: on[int(t0 * FPS + .5):int(t1 * FPS + .5)] = True
            for g0, g1 in act._runs(~on):
                if g1 - g0 < 4: continue
                k = np.arange(g0, g1); tp = np.minimum(1.0, np.minimum(k - g0 + 1, g1 - k) / 5.0); lift = np.zeros(g1 - g0)
                if g0 > 0 and g1 < n:                              # the swing's own height again, without the one-frame lift act gave it at an edge
                    u = ss(np.arange(1, g1 - g0 + 1) / (g1 - g0 + 1.0)); a[g0:g1, 2] = raw[s][g0:g1] + (a[g0 - 1, 2] - raw[s][g0 - 1]) * (1 - u) + (a[g1, 2] - raw[s][g1]) * u
                for x, i in enumerate(k):
                    pts = [a[i] + act.qrot(q[i], G.heel[s]), a[i] + act.qrot(q[i], G.ball[s])]; pts.append(pts[1] + act.qrot(b[i], G.toe[s] - G.ball[s]))
                    pts += [pts[0] + (pts[0] - pts[1]) * 0.25, pts[2] + (pts[2] - pts[1]) * 0.12]               # a little room behind the heel, before the toe
                    lift[x] = max(0.0, max(self._gz(p[0], p[1]) + self.CLEAR * tp[x] - p[2] for p in pts))
                if lift.max() < 1e-4: continue
                r = 9; pad = np.pad(lift, r, 'constant'); dil = np.max(np.stack([pad[j:j + len(lift)] for j in range(2 * r + 1)]), 0)
                sm = np.maximum(lift, smooth(dil[:, None], 4.5)[:, 0]) * ss(np.minimum(1.0, np.minimum((k - g0 + 1) / 9.0, (g1 - k) / 4.0)))
                a[g0:g1, 2] += np.maximum(sm, lift * 0)
            self.ank[s] = a

def stairs(at, face, n, rise, going, z0=0.0):
    """a floor with steps for go(ground=): f(x, y) -> height. at = (x, y) of the first edge met (walking up: the foot
    of the first riser; down: the top edge), face = the way walked (rad), n risers of `rise` metres (negative = down)
    each `going` metres deep; z0 = the floor before the steps. A bus floor 0.30 m up behind a door at x = 1:
    travel.stairs((1.0, 0), 0.0, 1, 0.30, 0.40). go() puts one footprint on every tread (walk along `face`)."""
    at = (float(at[0]), float(at[1])); c, s_ = math.cos(face), math.sin(face)
    def f(x, y):
        d = (x - at[0]) * c + (y - at[1]) * s_
        return z0 if d < 0 else z0 + rise * min(n, int(d / going) + 1)
    f.zones = [dict(at=at, face=face, n=n, rise=rise, going=going)]; return f

def go(P, path, face_end=None, face_start=None, t_go=0.4, stop=True, speed=None, style='plain', seed=0, ground=None,
       after=0.8, turn_wait=0.0, swing=None, uneven=True, **perf):
    """walk the figure along path [(x, y), ...] (metres, world): returns a Walk (act.Performance) to pose at any second.

        w = travel.go(P, [(-3, 0), (0, 0), (0, 2)], face_end=math.radians(90), t_go=0.4, seed=3); w.pose(P, t)

    t_go: seconds of standing before the first move (None: already walking at the first point). stop: come to rest on
    the last point (pelvis over it) facing face_end (default: the way walked; a bigger difference is a captured turn on
    the spot after turn_wait seconds), then stand `after` seconds; stop=False: still walking at the last point.
    face_start: the way the figure faces at first (default: along the first stretch; over 35 degrees off = turns first).
    speed: m/s for an adult (None: seed picks 1.0-1.35); style / seed: see the module text. ground: f(x, y) -> floor z.
    Corners under 28 degrees are steered, 28-140 are captured corners bent to the angle, more is stop + turn + go."""
    L = _leg(P); m = plan(L, path, face_end, face_start, t_go, stop, speed, style, seed, after, turn_wait, swing, uneven, zones=getattr(ground, 'zones', ()))
    return Walk(P, m, ground=ground, **perf)

def turn_plan(L, xy, face0, face1, t_go=0.3, after=0.8, seed=0):
    rng = random.Random(1000003 * (seed + 1) + 29); tp = _turn_for(face0, float(unwrap_near(face1, face0)), rng); m = tp['m']
    c = np.array(xy[:2], float) / L; f1 = float(unwrap_near(face1, face0))
    m = warp(m, [(0, c, face0), (tp['f0'], c, face0), (tp['f1'], c, f1), (m.n - 1, c, f1)]); m.marks = {'go': tp['f0'] / FPS, 'turned': tp['f1'] / FPS}
    tau = math.sqrt(REF_LEG / L) ** 0.5
    m = m.cut(max(0.0, m.marks['go'] - t_go)); g = m.marks['go']
    if g < t_go - 0.02: m = _pad(m, front=t_go - g, f_go=max(2, int(g * FPS)))
    fr = int(m.marks['turned'] * FPS); m = _pad(m.cut(0, min(m.seconds, fr / FPS + after)), back=max(0.0, after - (m.n - 1 - fr) / FPS), f_rest=fr)
    m = m.speed(tau); m.info = dict(ang=tp['ang']); return m

def turn(P, xy, face0, face1, t_go=0.3, after=0.8, seed=0, ground=None, **perf):
    """turn on the spot at xy (metres) from facing face0 to face1 (radians): a captured turn with its steps, bent to the
    angle. Returns a Walk; marks 'go' (starts to turn) and 'turned'.

        w = travel.turn(P, (0, 0), 0.0, math.radians(52)); w.pose(P, t)"""
    return Walk(P, turn_plan(_leg(P), xy, face0, face1, t_go, after, seed), ground=ground, **perf)

# ---------------------------------------------------------------- a pulled two-wheeled cabin case
class Suitcase:
    """a cabin case on two wheels pulled behind a Walk: the hand holds the handle, the wheels follow their own track
    (a trailer: they cut corners and never slide sideways), the case tilts over to be pulled and stands up again when
    the walker stands. Everything is worked out once from the walk, so any frame can be posed in any order.

        w = travel.go(P, path); case = travel.Suitcase(P, w, side='r')
        def pose(t): w.pose(P, t); case.pose(P, t); gaze.pose(P, t)

    size = (width, height, depth) of the body, handle = how far the handle is pulled out, obj = your own model (origin
    on the floor between the wheels, +z up the case, the handle on its +x face) instead of the plain built one.
    .objs = the objects (for motion_score props / hiding)."""
    def __init__(self, P, w, side='r', size=(0.36, 0.55, 0.23), handle=0.40, wheel=0.035, color='#2f5d8a', obj=None, name='case'):
        self.side = side; self.len = size[1] + handle - 0.02; self.r = wheel; L = _leg(P); k = L / REF_LEG; sg = 1.0 if side == 'l' else -1.0
        n = w.n; pel = smooth(w.pel[:, :2], 9.0); hd = smooth(w.head[:, None], 9.0)[:, 0]
        v = np.linalg.norm(np.gradient(pel, axis=0), axis=1) * FPS
        mv = ss(np.clip(smooth(np.clip((v - 0.12) / 0.3, 0, 1)[:, None], 16.0)[:, 0], 0, 1))                # 1 = being pulled, 0 = parked
        r = P['rest']; sh = r['upperarm_' + side]; La = (r['lowerarm_' + side] - sh).length + (r['hand_' + side] - r['lowerarm_' + side]).length + 0.085 * k
        hz = min(sh.z - 0.86 * La, self.len * 0.93 + wheel); th0 = math.acos(min(1.0, (hz - wheel) / self.len)); th = th0 * mv           # pulled: the arm nearly straight, back and down
        bx = -0.42 * La * mv + 0.08 * k * (1 - mv); by = sg * ((abs(sh.y) + 0.05 * k) * mv + 0.37 * k * (1 - mv)); c, s = np.cos(hd), np.sin(hd); self.mv = mv
        G = pel + np.stack([c * bx - s * by, s * bx + c * by], 1); d = self.len * np.sin(th)
        u = np.zeros((n, 2)); u[0] = (-c[0], -s[0]); A = np.zeros((n, 2)); A[0] = G[0] + d[0] * u[0]
        for i in range(1, n):
            x = A[i - 1] - G[i]; ln = np.linalg.norm(x); tr = x / ln if ln > 0.05 else u[i - 1]; kk = float(ss(min(1.0, d[i] / 0.30)))
            u[i] = act._n((tr * kk + np.array([-c[i], -s[i]]) * (1 - kk))[None])[0]          # upright: square behind the hand; leaning: its own track
            A[i] = G[i] + d[i] * u[i]
        gz = np.array([w._gz(a[0], a[1]) for a in A]) if w.ground is not None else np.zeros(n)
        if w.ground is not None: gz = smooth(gz[:, None], 4.0)[:, 0]
        self.A = np.concatenate([A, gz[:, None]], 1); self.H = np.concatenate([G, (gz + wheel + self.len * np.cos(th))[:, None]], 1); self.u = u; self.n = n
        self.objs = [obj] if obj is not None else self._build(P, size, handle, wheel, color, name); self.root = self.objs[0]

    def _build(self, P, size, handle, wheel, color, name):
        import bpy, human
        wd, ht, dp = size; root = bpy.data.objects.new(name, None); P['col'].objects.link(root); out = [root]
        def mat(nm, col):
            m = bpy.data.materials.new(nm); c = human._srgb(col); m.diffuse_color = (c[0], c[1], c[2], 1.0); return m
        mb, md = mat(name + '_body', color), mat(name + '_dark', '#24262b')
        def part(nm, prim, scale, loc, m, rot=(0, 0, 0)):
            if prim == 'box': bpy.ops.mesh.primitive_cube_add(size=1.0)
            else: bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=1.0, vertices=20)
            o = bpy.context.active_object; o.name = name + '_' + nm; o.scale = scale; o.location = loc; o.rotation_euler = rot; o.data.materials.append(m)
            for c in list(o.users_collection): c.objects.unlink(o)
            P['col'].objects.link(o); o.parent = root; out.append(o); return o
        part('body', 'box', (dp, wd, ht - 0.03), (-dp / 2 - 0.005, 0, 0.03 + (ht - 0.03) / 2), mb)
        for sy in (-1, 1):
            part('wheel%d' % sy, 'cyl', (2 * wheel, 2 * wheel, 0.03), (0.0, sy * (wd / 2 - 0.035), wheel), md, (math.pi / 2, 0, 0))
            part('rod%d' % sy, 'box', (0.012, 0.014, handle + 0.02), (-0.02, sy * 0.075, ht + handle / 2 - 0.03), md)
        part('grip', 'box', (0.022, 0.19, 0.026), (-0.02, 0, ht + handle - 0.02), md)
        return out

    def at(self, t):
        """(floor point between the wheels, handle grip point, 3x3 turn of the case) in the world at second t"""
        from mathutils import Vector, Matrix
        x = min(max(t * FPS, 0.0), self.n - 1.0); i = min(int(x), self.n - 2); f = x - i
        A = self.A[i] * (1 - f) + self.A[i + 1] * f; H = self.H[i] * (1 - f) + self.H[i + 1] * f; u = act._n((self.u[i] * (1 - f) + self.u[i + 1] * f)[None])[0]
        zc = Vector(H - A - np.array([0, 0, self.r])).normalized(); yc = Vector((0, 0, 1)).cross(Vector((-u[0], -u[1], 0.0))).normalized(); xc = yc.cross(zc).normalized()
        return Vector(A), Vector(H), Matrix((xc, yc, zc)).transposed()

    def pose(self, P, t, hold=1.0, base=(0, 0, 0)):
        """put the case where it is at second t and the hand on its handle (call after the walk's pose; hold 0..1 lets
        the hand go)"""
        import bpy, human
        from mathutils import Vector
        A, H, R3 = self.at(t); B = Vector(base); self.root.location = A + B; self.root.rotation_euler = R3.to_euler()
        if hold <= 0.0: return
        s = self.side; sg = 1.0 if s == 'l' else -1.0; bpy.context.view_layer.update(); iW = human._body_mw(P).inverted(); W0 = human._body_mw(P)
        def put():
            h = iW @ (H + B); bar = (iW.to_3x3() @ R3.col[1]).normalized(); sh = P['_M']['upperarm_' + s].translation if '_M' in P else P['rest']['upperarm_' + s]
            y = (h - Vector(sh)); y.z -= 0.10; y.x += 0.25 * y.length; y.normalize(); z = -(y.cross(bar)).normalized()                 # the palm looks back, at the handle
            r3 = human._frame(y, z); wrist = h - r3 @ Vector((0.0, 0.085, 0.0)) * (P['leg'] / 0.9) - z * 0.028
            human._arm_to(P, s, wrist, r3, Vector(sh) + Vector((-0.40, sg * 0.25, -0.35)), free=(tuple(y), tuple(h), 14.0)); human.fist(P, s, 0.92)
        act.blend_to(P, s, put, hold)
