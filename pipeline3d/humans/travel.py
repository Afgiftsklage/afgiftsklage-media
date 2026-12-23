"""pipeline3d/humans/travel.py: how our people get from A to B (22 Dec 2026, built on act.py, opt-in).

A walk of any length is put together from real captured pieces: standing -> first step (weight goes to the stance foot
first), loops of a real walk cut where the pose and speed match, a captured stop, a captured turn on the spot. Corners are
walked as curves: the walk is put together straight and then bent onto a smooth line through the path (Curve, bend: a
planted foot stays planted, 20 % slower in a tight bend). act.Performance locks every footprint.
Points closer together than a step are merged and every plan is checked: hips never under 85 % of standing, within
0.45 m of every point. If a plan fails, other takes and then fewer corners are tried; if nothing works: ValueError.

    import human, travel
    P = human.build('her', 'pax_f'); human.tune_poles(P)
    w = travel.go(P, [(-3, 0), (0, 0), (0, 2)], face_end=math.radians(90), t_go=0.4, seed=3)   # stand, walk, corner, stop
    w.pose(P, t)                      # every frame, any order (an act.Performance: hands / gaze go after it)
    w.seconds, w.marks                # marks (seconds): 'go' (first move), 'arrive' (standing on the mark), 'turned',
                                      # 'k1in' / 'k1out' (passing path point 1)
    travel.go(P, [(0, 0), (6, 0)], stop=False, t_go=None)                      # already walking, walks on out of shot
    travel.turn(P, (0, 0), face0, face1)                                       # a turn while standing (any angle)
    travel.go(P, pts, ground=travel.stairs((1.0, 0), 0.0, 5, -0.17, 0.29))     # steps: see stairs(), go_steps()
    travel.Suitcase(P, w, side='r')                                            # a pulled cabin case: see the class
    travel.look_steps(w, ground) / travel.Rail(P, w, 'r', line) / travel.Pole(P, w, 'l', xy)   # eyes and a hand on steps, at a bus door
    travel.go(P, path, person='Mette')                                         # this person's own gait: see person()
    travel.Climb(kid, w)                                                       # a small child's hand pushing on the thigh at a high step
    travel.go(P, [(-9, 0), (0, 0)], style='run', speed=2.8, t_go=0.6)           # a jog for the bus: stands, runs, slows, stops (see run())
Every walk is tidied by step_width() (no feet on one line), calm() (hip sway, pelvis roll, chest turn, arm swing inside
what people do), posture() (one lean for all the pieces) and arms_in() (arms by the side). Down a step the foot reaches
with the toes and the heel follows; a step over half the figure's leg length is climbed (knee up, slower).

seed picks the takes (other actors), mirrored or not, the speed (1.15-1.4 m/s unless speed= is given), how much the
arms swing and small timing changes, so two walkers are never copies. A short-legged figure steps faster (cadence goes
with 1 / sqrt(leg length), speed with sqrt(leg length)), so a child beside an adult takes more, shorter steps.
style: 'plain' | 'brisk' | 'slow' (which walk is looped) + optional ' sharp' (a captured corner turned within one step, 145 deg/s;
the default is the corner people walk: spread over 2-3 steps, 80-130 deg/s, head first, see lead_turn()).
style 'run': a jog (run(), a Run): its own footprints (run_contacts: a stance lasts 0.2 s), both feet off the floor between them.
Units: metres and radians outside; inside a Motion positions are in leg lengths (act.py).
"""
import math, os, random, zlib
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
         dict(take='104_19', cut=(3.6, 7.68), win=(0.15, 1.5))]
# corners: sign = the way the take turns (+1 left); mirrored they serve the other way
CORNERS = {'sharp': [dict(take='69_24', cut=(0.0, 3.55), sign=1, win=(0.15, 0.85), out=(2.1, 3.35)),
                     dict(take='69_20', cut=(0.0, 4.2), sign=-1, win=(0.3, 1.45), out=(3.05, 4.0))]}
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
    m = m.calm_head(); m.name = name; return run_contacts(m) if name in RUN_TAKES else m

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

# ---------------------------------------------------------------- a walk along a curve
def _band5(a, b, c, X):
    """solves M y = X for a symmetric matrix with diagonals a, b (one off), c (two off). By hand: numpy's own solver takes
    seconds when several renders share the cores"""
    n = len(a); a, b, c = a.tolist(), b.tolist(), c.tolist(); D = [0.0] * n; E = [0.0] * n; F = [0.0] * n; x, y = X[:, 0].tolist(), X[:, 1].tolist()
    for i in range(n):
        d = a[i]; e = b[i]
        if i > 0: d -= E[i - 1] ** 2 * D[i - 1]; e -= E[i - 1] * F[i - 1] * D[i - 1]; x[i] -= E[i - 1] * x[i - 1]; y[i] -= E[i - 1] * y[i - 1]
        if i > 1: d -= F[i - 2] ** 2 * D[i - 2]; x[i] -= F[i - 2] * x[i - 2]; y[i] -= F[i - 2] * y[i - 2]
        D[i] = d; E[i] = e / d; F[i] = c[i] / d
    for i in range(n - 1, -1, -1):
        x[i] /= D[i]; y[i] /= D[i]
        if i + 1 < n: x[i] -= E[i] * x[i + 1]; y[i] -= E[i] * y[i + 1]
        if i + 2 < n: x[i] -= F[i] * x[i + 2]; y[i] -= F[i] * y[i + 2]
    return np.stack([x, y], 1)

class Curve:
    """the way a person walks through path points: a smooth line (a smoothing spline) from the first point to the last
    that passes the others closely and never bends faster than people turn while walking: <turn> degrees / s at <v> m/s.
    keep = stretches [(point, point)] that must stay straight (a stair). Units as the points (metres). at(s) = place,
    ang(s) = direction (rad) at distance s; .len, .miss = how far it passes the worst point, .rate = its fastest bend."""
    STEP = 0.04
    def __init__(self, pts, v=1.25, turn=115.0, keep=()):
        pts = [np.array(p[:2], float) for p in pts]; seg = [float(np.linalg.norm(b - a)) for a, b in zip(pts[:-1], pts[1:])]; cum = np.concatenate([[0.0], np.cumsum(seg)])
        n = max(12, int(math.ceil(cum[-1] / self.STEP)) + 1); s = np.linspace(0, cum[-1], n); ds = s[1] - s[0]
        X = np.stack([np.interp(s, cum, [p[i] for p in pts]) for i in (0, 1)], 1); w = np.full(n, ds); w[0] = w[-1] = 1e5
        for a, b in keep: w[(s > a) & (s < b)] = 1e4
        b0 = np.full(n, 6.0); b0[[0, -1]] = 1.0; b0[[1, -2]] = 5.0; b1 = np.full(n, -4.0); b1[[0, -2]] = -2.0; b2 = np.ones(n); best = None      # the bending energy's five diagonals
        for r in np.geomspace(0.04, 3.0, 26):                                  # rounder and rounder until a walker can turn that fast
            q = r ** 4 / ds ** 3; Y = _band5(w + q * b0, q * b1, q * b2, w[:, None] * X); d = np.gradient(Y, axis=0); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); l = np.linalg.norm(d, axis=1)
            k = np.abs(np.gradient(a) / np.maximum(l, 1e-6)); miss = max([0.0] + [float(np.linalg.norm(Y - p, axis=1).min()) for p in pts[1:-1]]); rate = math.degrees(float(k.max())) * v
            if best is None or miss < 0.3 or rate > 200.0: best = (Y, miss, rate)
            if rate <= turn or (miss > 0.3 and rate <= 200.0): break
        self.Y, self.miss, self.rate = best; Y = self.Y; self.s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(Y, axis=0), axis=1))]); self.len = float(self.s[-1])
        d = np.gradient(Y, self.s, axis=0); self.a = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); self.pts = pts; far = [float(np.linalg.norm(Y - p, axis=1).min()) for p in pts[1:-1]]; self.worst = int(np.argmax(far)) + 1 if far else None
        self.where = [0.0] + [float(self.s[int(np.linalg.norm(Y - p, axis=1).argmin())]) for p in pts[1:-1]] + [self.len]      # the distance at which each path point is passed
    def ang(self, s): return np.interp(s, self.s, self.a)
    def at(self, s):
        s = np.asarray(s, float); p = np.stack([np.interp(s, self.s, self.Y[:, i]) for i in (0, 1)], -1); o0, o1 = np.minimum(s, 0.0), np.maximum(s - self.len, 0.0)
        return p + np.stack([o0 * math.cos(self.a[0]) + o1 * math.cos(self.a[-1]), o0 * math.sin(self.a[0]) + o1 * math.sin(self.a[-1])], -1)

def bend(m, runs, L):
    """a walk along straight lines bent onto Curves (metres; L = the leg length). runs = [(second it ends, start point
    and direction of the straight line (leg lengths, rad), Curve)]: the distance along the line becomes the distance
    along the curve, what is beside it stays beside it. Every joint is taken along by its own place on the way, so a
    standing foot stays where it stands and points the way it was set down; the body turns over it, step by step."""
    st = getattr(m, 'stretch', None); mk = dict(m.marks); m = m.copy(); m.marks = mk; m.stretch = st
    def put(p):
        out = p.copy(); turn = np.zeros(m.n); f0 = 0
        for t1, K, th, cv in runs:
            f1 = m.n if t1 is None else min(m.n, int(t1 * FPS)); i = slice(f0, f1); f0 = f1; q = p[i, :2] - K; x = (q[:, 0] * math.cos(th) + q[:, 1] * math.sin(th)); y = q[:, 1] * math.cos(th) - q[:, 0] * math.sin(th)
            a = cv.ang(x * L); out[i, :2] = cv.at(x * L) / L + np.stack([-np.sin(a), np.cos(a)], 1) * y[:, None]; turn[i] = a - th
        return out, turn
    m.pos['pelvis'], ap = put(m.pos['pelvis']); qp = act.qyaw(ap)
    for s in SIDES:
        m.pos['ank_' + s], af = put(m.pos['ank_' + s]); qf = act.qyaw(af)
        for b in ('foot_', 'ball_'): m.q[b + s] = act.qfix(act.qmul(qf, m.q[b + s]))
        m.d['knee_' + s] = act.qrot(act.qyaw(0.5 * (ap + af)), m.d['knee_' + s])
    for b in m.q:
        if b[:4] not in ('foot', 'ball'): m.q[b] = act.qfix(act.qmul(qp, m.q[b]))
    for b in m.d:
        if b[:4] != 'knee': m.d[b] = act.qrot(qp, m.d[b])
    # a bend costs a little pace (a fifth in a tight one)
    w = np.degrees(np.abs(np.gradient(smooth(ap[:, None], 8.0)[:, 0]))) * FPS; k = 1.0 - 0.22 * np.clip(smooth(w[:, None], 14.0)[:, 0] / 90.0, 0, 1)
    if k.min() < 0.97: m = m.speed(lambda t: float(k[min(len(k) - 1, int(t * FPS))])); m.stretch = st
    return m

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

def arms_in(m, deg=9.0, fore=14.0):
    """arms that an actor carried away from the body (in a corner, a stop) hang by the side again: the upper arm stays
    within <deg> degrees of straight down sideways, the forearm within <fore> (forward and back swing is not touched)"""
    m = m.copy(); hz = act.qyaw(m.heading()); iz = act.qinv(hz)
    for s in SIDES:
        sg = 1.0 if s == 'l' else -1.0
        for b, lim in (('upperarm_', R(deg)), ('lowerarm_', R(fore)), ('hand_', R(fore + 6.0))):
            d = act.qrot(iz, m.d[b + s]); out = np.arcsin(np.clip(sg * d[:, 1], -1, 1)); x = np.maximum(out, 0.0) / lim
            new = np.where(out > 0, lim * np.tanh(x) * (0.55 + 0.45 / (1.0 + x * x)), out); y = sg * np.sin(new)
            k = np.sqrt(np.maximum(1.0 - y * y, 1e-9) / np.maximum(d[:, 0] ** 2 + d[:, 2] ** 2, 1e-9)); d2 = np.stack([d[:, 0] * k, y, d[:, 2] * k], 1)
            hang = ss((-d[:, 2] - 0.3) / 0.4)[:, None]                                    # only an arm that hangs (a lifted hand is somebody doing something)
            m.d[b + s] = act.qrot(hz, act._n(d * (1 - hang) + d2 * hang))
    return m

def arms_fore(m, fore=25.0, bend=34.0, top=48.0):
    """the front of an ordinary walk's arm swing: the upper arm goes forward to about <fore> degrees at most, the elbow is
    bent about <bend> and the forearm comes up to about <top> degrees from hanging: the hand stays under the navel (the
    captured actors' forearms came up to 65 with the fingers straight: a paddle). Soft limits; only what swings in front, only
    while walking."""
    mk = dict(m.marks); st = getattr(m, 'stretch', None); m = m.copy(); hz = act.qyaw(m.heading()); iz = act.qinv(hz); wk = smooth(ss((speed_of(m, 8.0) - 0.2) / 0.3)[:, None], 10.0)[:, 0]
    soft = lambda a, lim: np.where(a > 0.7 * lim, 0.7 * lim + 0.3 * lim * np.tanh((a - 0.7 * lim) / (0.3 * lim)), a)
    def pitch(d, an): c, s_ = np.cos(an), np.sin(an); return np.stack([d[:, 0] * c - d[:, 2] * s_, d[:, 1], d[:, 0] * s_ + d[:, 2] * c], 1)      # + = swings forward
    for s in SIDES:
        D = {b: act.qrot(iz, m.d[b + s]) for b in ('upperarm_', 'lowerarm_', 'hand_', 'palm_')}; ang = lambda d: np.arctan2(d[:, 0], -d[:, 2]); u, f = ang(D['upperarm_']), ang(D['lowerarm_'])
        hang = ss((-D['upperarm_'][:, 2] - 0.6) / 0.2) * wk; u2 = soft(u, R(fore)); f2 = np.minimum(soft(f + (u2 - u), R(top)), u2 + soft(np.maximum(f - u, 0.0), R(bend + 6.0)) + np.minimum(f - u, 0.0))
        du, df = smooth(((u2 - u) * hang)[:, None], 1.5)[:, 0], smooth(((f2 - f) * hang)[:, None], 1.5)[:, 0]
        m.d['upperarm_' + s] = act.qrot(hz, act._n(pitch(D['upperarm_'], du)))
        for b in ('lowerarm_', 'hand_', 'palm_'): m.d[b + s] = act.qrot(hz, act._n(pitch(D[b], df)))
    m.marks = mk; m.stretch = st; return m

def elbows_back(m, k, most=50.0, out=12.0, bend=82.0):
    """a runner's elbow goes straight back, not up to the shoulder: the upper arm swings back at most about <most> degrees
    from hanging and <out> degrees out to the side, the forearm goes along with it and the elbow stays bent at least
    <bend> degrees. k = how much per frame (0 = standing, 1 = running)"""
    m = m.copy(); hz = act.qyaw(m.heading()); iz = act.qinv(hz); k = np.clip(np.broadcast_to(np.asarray(k, float), (m.n,)), 0, 1)
    soft = lambda a, lim: np.where(a > 0.6 * lim, 0.6 * lim + 0.4 * lim * np.tanh((a - 0.6 * lim) / (0.4 * lim)), a)
    def turn(v, ax, an): c = np.cos(an)[:, None]; return v * c + np.cross(ax, v) * np.sin(an)[:, None] + ax * (ax * v).sum(1)[:, None] * (1 - c)
    for s in SIDES:
        sg = 1.0 if s == 'l' else -1.0; D = {b: act.qrot(iz, m.d[b + s]) for b in ('upperarm_', 'lowerarm_', 'hand_', 'palm_')}; u = D['upperarm_']
        side = np.arcsin(np.clip(sg * u[:, 1], -1, 1)); back = np.arctan2(-u[:, 0], -u[:, 2]); b2 = np.where(back > 0, soft(back, R(most)), back); s2 = np.where(side > 0, soft(side, R(out)), side)
        w = act._n(np.stack([-np.sin(b2) * np.cos(s2), sg * np.sin(s2), -np.cos(b2) * np.cos(s2)], 1)); w = act._n(u * (1 - k)[:, None] + w * k[:, None])
        ax = np.cross(u, w); an = np.arcsin(np.clip(np.linalg.norm(ax, axis=1), 0, 1)); ax = act._n(ax + np.array([0, 1e-9, 0])); D = {b: turn(v, ax, an) for b, v in D.items()}; D['upperarm_'] = w
        f = D['lowerarm_']; fl = np.arccos(np.clip((w * f).sum(1), -1, 1)); up = np.maximum(R(bend) - fl, 0.0); up = R(bend) * 0.5 * (1 - np.exp(-up / (R(bend) * 0.5))) * k      # not bent enough: the forearm comes up in front
        a2 = np.cross(w, f); a2 = act._n(a2 + np.array([0, -0.15, 0]))
        for b in ('lowerarm_', 'hand_', 'palm_'): D[b] = turn(D[b], a2, up)
        for b, v in D.items(): m.d[b + s] = act.qrot(hz, act._n(v))
    return m

def arms_clear(m, deg=14.0):
    """a runner's forearms swing in front of the body but a hand does not cross to the other side: forearm and hand
    point at most <deg> degrees inward (softly); forward and back swing is not touched"""
    m = m.copy(); hz = act.qyaw(m.heading()); iz = act.qinv(hz); lim = R(deg)
    for s in SIDES:
        sg = 1.0 if s == 'l' else -1.0
        for b in ('lowerarm_', 'hand_'):
            d = act.qrot(iz, m.d[b + s]); a = np.arcsin(np.clip(-sg * d[:, 1], -1, 1)); x = np.maximum(a, 0.0) / lim
            y = -sg * np.sin(np.where(a > 0, lim * np.tanh(x), a)); k = np.sqrt(np.maximum(1.0 - y * y, 1e-9) / np.maximum(d[:, 0] ** 2 + d[:, 2] ** 2, 1e-9))
            m.d[b + s] = act.qrot(hz, act._n(np.stack([d[:, 0] * k, y, d[:, 2] * k], 1)))
    return m

def step_width(m, width=0.095, gap=0.062):
    """nobody walks on a line: every walking footprint stands at least width / 2 (leg lengths; 0.095 = 8.5 cm for an
    adult) to its own side of the body's path, corners and standing feet left alone; then no ankle lands nearer than <gap>
    (5.5 cm) to the line of the other one, corners too."""
    st = getattr(m, 'stretch', None); mk = dict(m.marks); m = m.copy(); m.stretch = st; m.marks = mk; n = m.n
    p = _pxy(m, 30.0); c = smooth(course(m)[:, None], 12.0)[:, 0]; nrm = np.stack([-np.sin(c), np.cos(c)], 1); sp = speed_of(m, 8.0)
    k = ss(np.clip((sp - 0.3) / 0.4, 0, 1)) * (1.0 - ss(np.clip((np.abs(np.gradient(c)) * FPS - 0.35) / 0.5, 0, 1)))
    for s in SIDES:
        sg = 1.0 if s == 'l' else -1.0; a = m.pos['ank_' + s]; d = np.zeros((n, 2)); fixed = np.zeros(n, bool)
        for i0, i1 in act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4)):
            j = (i0 + i1) // 2; lat = float(np.mean((a[i0:i1, :2] - p[i0:i1]) @ nrm[j])); kk = float(np.min(k[i0:i1]))
            d[i0:i1] = sg * max(0.0, 0.5 * width - sg * lat) * kk * nrm[j]; fixed[i0:i1] = True
        for g0, g1 in act._runs(~fixed):
            A = d[g0 - 1] if g0 > 0 else np.zeros(2); B = d[g1] if g1 < n else np.zeros(2); u = ss(np.arange(1, g1 - g0 + 1) / (g1 - g0 + 1.0))[:, None]
            d[g0:g1] = A * (1 - u) + B * u
        a[:, :2] += d
    # and measured from foot to foot (first step, corners, a start or stop off the line): the ankle of the foot that lands is at least <gap> to its own side of the other one
    ev = sorted((i0, i1, s) for s in SIDES for i0, i1 in act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4))); D = {s: np.zeros((n, 2)) for s in SIDES}; fix = {s: np.zeros(n, bool) for s in SIDES}; at = {}
    for i0, i1, s in ev:
        q = np.median(m.pos['ank_' + s][i0:i1, :2], 0); o = at.get('r' if s == 'l' else 'l'); x = np.zeros(2); fix[s][i0:i1] = True
        if o is not None and sp[i0] > 0.25: x = nrm[i0] * (1.0 if s == 'l' else -1.0) * min(0.12, max(0.0, gap - (1.0 if s == 'l' else -1.0) * float((q - o) @ nrm[i0])))
        D[s][i0:i1] = x; at[s] = q + x
    for s in SIDES:
        d = D[s]
        for g0, g1 in act._runs(~fix[s]):
            A = d[g0 - 1] if g0 > 0 else np.zeros(2); B = d[g1] if g1 < n else np.zeros(2); u = ss(np.arange(1, g1 - g0 + 1) / (g1 - g0 + 1.0))[:, None]
            d[g0:g1] = A * (1 - u) + B * u
        m.pos['ank_' + s][:, :2] += d
    return m

def posture(m, lean=2.0, keep=0.2):
    """one person, one posture: the pieces of a walk come from different actors, some stooped, some tipped to a side.
    The slow part of the chest's lean is brought to <lean> degrees forward and upright sideways (keep = the share of
    an actor's own lean that stays: into a start, out of a stop)"""
    mk = dict(m.marks); st = getattr(m, 'stretch', None); hz = act.qinv(act.qyaw(m.heading())); up = act.qrot(act.qmul(hz, m.q['spine_03']), np.array([0, 0, 1.0]))
    fw = smooth(np.degrees(np.arcsin(np.clip(up[:, 0], -1, 1)))[:, None], 40.0)[:, 0]; sd = smooth(np.degrees(np.arcsin(np.clip(up[:, 1], -1, 1)))[:, None], 40.0)[:, 0]
    m = m.add_turn('chest', (0, 1, 0), -(1.0 - keep) * (fw - lean)).add_turn('chest', (1, 0, 0), 0.9 * sd); m.marks = mk; m.stretch = st; return m

def calm(m, sway=0.055, roll=10.0, twist=12.0, arm=34.0, low=27.0):
    """an actor's big habits brought inside what people do when they just walk (ranges while walking): the hips' sway
    from side to side (leg lengths; 0.055 = 5 cm for an adult), the pelvis' roll and the chest's turn (degrees), one
    arm's swing (degrees at the shoulder; an arm that swings under <low> swings a little more). The rest is not touched."""
    mk = dict(m.marks); st = getattr(m, 'stretch', None); hd = m.heading(); iz = act.qinv(act.qyaw(hd)); wk = speed_of(m, 8.0) > 0.5
    if wk.sum() < 40: return m
    rg = lambda x: float(np.percentile(x[wk], 97) - np.percentile(x[wk], 3))
    def dev(nm, f):
        v = f(act.qmul(iz, m.q[nm])); return v - smooth(v[:, None], 40.0)[:, 0]
    r = dev('pelvis', lambda q: np.degrees(np.arcsin(np.clip(act.qrot(q, np.array([0, 0, 1.0]))[:, 1], -1, 1)))); y = dev('spine_03', lambda q: np.degrees(np.unwrap(act.yaw_of(q))))
    if rg(r) > roll: m = m.add_turn(['pelvis'], (1, 0, 0), (1.0 - roll / rg(r)) * r)
    if rg(y) > twist: m = m.add_turn('chest', (0, 0, 1), -(1.0 - twist / rg(y)) * y)
    else: m = m.copy()
    p = m.pos['pelvis']; nrm = np.stack([-np.sin(hd), np.cos(hd)], 1); lat = np.sum((p[:, :2] - smooth(p[:, :2], 30.0)) * nrm, 1)
    if rg(lat) > sway: p[:, :2] += nrm * (lat * (sway / rg(lat) - 1.0) * smooth(wk.astype(float)[:, None], 15.0)[:, 0])[:, None]
    hz = act.qyaw(hd)
    for s in SIDES:
        # the swing is measured where it happens (the pieces of one walk come from different actors: one hardly swings, the next flails)
        d = act.qrot(iz, m.d['upperarm_' + s]); a = np.degrees(np.arctan2(d[:, 0], -d[:, 2])); dv = a - smooth(a[:, None], 40.0)[:, 0]
        amp = 2.83 * np.sqrt(smooth((dv * dv)[:, None], 50.0)[:, 0]) + 1e-3; k = np.where(amp > arm, arm / amp, np.where(amp < low, np.minimum(2.3, low / amp), 1.0))
        k = 1.0 + (smooth(k[:, None], 25.0)[:, 0] - 1.0) * smooth(wk.astype(float)[:, None], 20.0)[:, 0]
        if np.abs(k - 1.0).max() > 0.02:
            for b in ('upperarm_', 'lowerarm_', 'hand_'):
                d = act.qrot(iz, m.d[b + s]); mid = act._n(smooth(d, 40.0)); m.d[b + s] = act.qrot(hz, act._n(mid + (d - mid) * k[:, None]))
    for s in SIDES:                                     # a take without shoulder girdle data: the shoulder goes a little forward and back with its arm
        b = 'clavicle_' + s
        if b not in m.q or float(np.degrees(np.unwrap(act.yaw_of(act.qmul(act.qinv(m.q['spine_03']), m.q[b])))[wk].std())) > 0.6: continue
        d = act.qrot(iz, m.d['upperarm_' + s]); a = np.degrees(np.arctan2(d[:, 0], -d[:, 2])); a = smooth((a - smooth(a[:, None], 40.0)[:, 0])[:, None], 3.0)[:, 0]
        m = m.add_turn([b], (0, 0, 1), (-0.14 if s == 'l' else 0.14) * a); m = m.add_turn([b], (1, 0, 0), (-0.05 if s == 'l' else 0.05) * np.abs(a))
    m.marks = mk; m.stretch = st; return m

def lead_turn(m, L=REF_LEG, ahead=0.42, head=0.62, chest=0.2, lean=0.8, cap=38.0, still=0.45):
    """nobody turns as one block: the eyes and head go into a turn first, the shoulders next, the hips last, and a
    walker leans a little into the bend. The head is turned by <head> and the chest by <chest> of the way the hips will
    face <ahead> seconds later (at most <cap> degrees), the chest tips inward by <lean> of what the speed and the bend
    ask (atan(v * turn rate / g)). On the spot the shoulders lead more (<still> instead of <chest>). L = the figure's leg length (metres). Used by go(), turn() and run()."""
    mk = dict(m.marks); st = getattr(m, 'stretch', None); n = m.n; h = smooth(np.unwrap(m.heading())[:, None], 5.0)[:, 0]; k = int(ahead * FPS)
    ld = np.degrees(np.concatenate([h[k:], np.full(min(k, n), h[-1])])[:n] - h); ld = smooth(np.clip(ld, -cap, cap)[:, None], 5.0)[:, 0]
    if np.abs(ld).max() < 2.0: return m
    w = np.gradient(h) * FPS; v = speed_of(m, 10.0) * L; tip = -np.degrees(np.arctan(v * w / 9.81)) * lean
    chest = still + (chest - still) * ss(smooth(v[:, None], 20.0)[:, 0] / 0.5)
    m = m.add_turn('chest', (0, 0, 1), chest * ld).add_turn('head', (0, 0, 1), head * ld)
    if np.abs(tip).max() > 0.5: m = m.add_turn('chest', (1, 0, 0), smooth(tip[:, None], 8.0)[:, 0])      # (+ = to the right: a left turn needs -; until round 7 the trunk tipped out of the bend)
    m.marks = mk; m.stretch = st; return m

def pass_wide(m, t, side, by, dur=1.2):
    """a walk (Motion) that passes something close to its <side> with <by> (leg lengths) more room: from second t, over
    <dur> seconds of walking, the path goes over to the other side and stays there. hands.tap_reader's walk past the post."""
    mk = dict(m.marks); i = min(m.n - 1, int(t * FPS)); h = float(m.heading()[i]); o = (-1.0 if side == 'l' else 1.0) * by
    m = m.steer(xy=m.pos['pelvis'][-1, :2] + o * np.array([-math.sin(h), math.cos(h)]), a=t, b=min(m.seconds, t + dur)); m.marks = mk; return m

def turn_feet(m, f0, f1, open_=48.0):
    """the feet of a turn on the spot: the captured actor turned one foot by the whole angle and stood heel to heel for
    half a second before the other one came. People turn in small steps: the first foot opens by at most about <open_>
    degrees from the other one, to its own side, the other foot follows at once, and the first one is set straight with
    a last short step if the turn is wider than that; up to 66 degrees two steps are enough, one with each foot. f0 .. f1 = the frames of the turn. Quarter turns (two steps in the
    take) only; anything else comes back as it was."""
    n = m.n; two = R(66)
    air = {s: [r_ for r_ in act._runs(~act._tidy(m.con[s].max(1) > 0, 3, 4)) if r_[1] > f0 - 12 and r_[0] < f1 + 8 and r_[1] < n - 2 and r_[0] > 2] for s in SIDES}
    h = np.unwrap(m.heading()); h1 = float(np.mean(h[min(n - 1, f1):])); phi = h1 - float(h[f0]); sg = 1.0 if phi > 0 else -1.0
    if any(len(a) != 1 for a in air.values()) or not R(25) < abs(phi) < R(125): return m
    ld, fo = sorted(SIDES, key=lambda s: air[s][0][0]); (a0, a1), (b0, b1) = air[ld][0], air[fo][0]
    mk = dict(m.marks); st = getattr(m, 'stretch', None); m = m.copy(); m.marks = mk; m.stretch = st; side = lambda s: 1.0 if s == 'l' else -1.0
    yaw = {s: np.unwrap(act.yaw_of(m.q['foot_' + s])) for s in SIDES}; yaw = {s: v - 2 * math.pi * round((v[f0] - h[f0]) / (2 * math.pi)) for s, v in yaw.items()}
    yF = float(np.median(yaw[fo][max(0, f0 - 20):b0])); end = {s: h1 + side(s) * R(6) for s in SIDES}; small = abs(phi) <= two; y1 = yF + sg * min(sg * (end[ld] - yF), R(90.0 if small else open_)); three = abs(end[ld] - y1) > R(9)
    if not three: y1 = end[ld]
    c1 = np.mean(m.pos['pelvis'][min(n - 2, f1):, :2], 0); u = np.array([math.cos(h1), math.sin(h1)]); v = np.array([-u[1], u[0]]); fw = float(np.mean([(np.mean(m.pos['ank_' + s][min(n - 2, f1 + 4):, :2], 0) - c1) @ u for s in SIDES])); fw = min(max(fw, -0.10), 0.02)
    at = lambda a, w, d: c1 + np.array([math.cos(a), math.sin(a)]) * d + np.array([-math.sin(a), math.cos(a)]) * w
    P1 = at(h[f0] + 0.6 * (y1 - side(ld) * R(6) - h[f0]), side(ld) * 0.125, fw + 0.01); PL = at(h1, side(ld) * 0.115, fw - 0.01); PF = at(h1, side(fo) * 0.115, fw + 0.02)
    if not three: P1 = PL
    nb = min(b0, a1 + int((0.10 if small else 0.20) * FPS)); db = b1 - b0; plan_ = {ld: [(a0, a1, P1, y1, 0.030)], fo: [(nb, nb + db, PF, end[fo], 0.032)]}
    if three: c0 = nb + db + int(0.12 * FPS); plan_[ld].append((c0, c0 + int((0.26 + 0.12 * min(1.0, abs(end[ld] - y1) / R(60))) * FPS), PL, end[ld], 0.022))
    if plan_[ld][-1][1] > n - 3 or nb + db > n - 3: return m
    for s in SIDES:
        k_ = 'ank_' + s; q0 = m.q['foot_' + s]; i0 = plan_[s][0][0]; y = yaw[s].copy(); a = m.pos[k_]; z0 = float(np.median(a[max(0, i0 - 12):i0, 2])); j0 = max(1, min(i0 - 1, f0 - 6)); y[j0:i0] = y[j0] + (yF - y[j0]) * ss((np.arange(j0, i0) - j0) / 14.0) if s == fo else y[j0]
        a[j0:i0, :2] = a[j0, :2]; pit = np.zeros(n); p, w = a[i0 - 1].copy(), float(y[i0 - 1]); con = m.con[s]; con[j0:] = 1
        for g0, g1, q, yy, lift in plan_[s]:
            x = np.clip((np.arange(g0, n) - g0 + 1.0) / (g1 - g0 + 1.0), 0, 1); e = x ** 3 * (10 - 15 * x + 6 * x * x)
            a[g0:, :2] = p[:2] + (q - p[:2]) * e[:, None]; up = np.sin(math.pi * x ** 0.85) ** 1.5; pit[g0:g1] = (R(20) * np.sin(math.pi * np.clip(x / 0.7, 0, 1)) ** 1.5)[:g1 - g0]
            a[g0:, 2] = z0 + lift * up + 0.13 * np.sin(pit[g0:]); y[g0:] = w + (yy - w) * ss(x); p = np.array([q[0], q[1], z0]); w = yy; con[g0:g1] = 0
        qn = act.qmul(act.qyaw(y[j0:]), act.qaxis((0.0, 1.0, 0.0), pit[j0:])); old = act.qyaw(yaw[s][j0:])
        kd = act.qrot(act.qmul(act.qyaw(y[j0:]), act.qinv(old)), m.d['knee_' + s][j0:]); m.d['knee_' + s][j0:] = act._n(kd)
        m.q['foot_' + s] = act.qfix(np.concatenate([q0[:j0], qn])); m.q['ball_' + s] = act.qfix(np.concatenate([m.q['ball_' + s][:j0], act.qmul(act.qyaw(y[j0:]), act.qaxis((0.0, 1.0, 0.0), 0.4 * pit[j0:]))]))
    m.marks['turned'] = max(m.marks.get('turned', 0.0), max(plan_[ld][-1][1], nb + db) / FPS); return m

def arms_rest(m, k, out=6.0, back=7.0, elbow=30.0, seed=0):
    """arms that come to rest: each arm goes k (n values 0..1, or {side: values}) of the way to simply hanging, the upper
    arm <back> degrees behind and <out> degrees beside straight down, the elbow bent <elbow> degrees (each side a little
    different, with a slow drift): after a run, after a case has been let go. The hand sinks, it does not swing out."""
    mk = dict(m.marks); st = getattr(m, 'stretch', None); m = m.copy(); m.marks = mk; m.stretch = st; hz = act.qyaw(m.heading()); tt = np.arange(m.n) / FPS; rng = random.Random(seed + 11)
    for s in SIDES:
        kk = np.clip(np.broadcast_to(np.asarray(k[s] if isinstance(k, dict) else k, float), (m.n,)), 0, 1)
        if kk.max() <= 0: continue
        sg = 1.0 if s == 'l' else -1.0; a, b, c = (rng.uniform(0, 6.28) for _ in range(3)); e = elbow + rng.uniform(-5, 6) + 4.0 * np.sin(1.1 * tt + a) + 2.0 * np.sin(2.3 * tt + b); u = -back + 1.8 * np.sin(0.8 * tt + c)
        for nm, an, o in (('upperarm_', u, out), ('lowerarm_', u + e, 0.3 * out), ('hand_', u + 1.15 * e, 0.0)):
            an, o_ = np.radians(an), R(o); d = np.stack([np.sin(an) * math.cos(o_), np.full(m.n, sg * math.sin(o_)), -np.cos(an) * math.cos(o_)], 1)
            m.d[nm + s] = act._n(m.d[nm + s] * (1 - kk)[:, None] + act.qrot(hz, act._n(d)) * kk[:, None])
    return m

def catch_breath(m, t, deep=1.0, shift=0.03):
    """what a runner does once he stands (second t): the arms sink, he bends forward a little and comes up again, three
    heavy breaths, each smaller and slower (the shoulders rise about 2 cm, the chest opens, both fall), and the weight goes
    over to one leg. deep = how much of it. Feet and hips' height are not touched."""
    mk = dict(m.marks); st = getattr(m, 'stretch', None); tt = np.arange(m.n) / FPS; b = np.zeros(m.n); t0 = t - 0.25; i = 0; amp = [1.0, 0.85, 0.65, 0.42, 0.25]; dur = [1.05, 1.2, 1.4, 1.7, 2.0]
    while t0 < tt[-1]:                                                         # in: 40 % of the breath, out: the rest
        A, D = (amp[i], dur[i]) if i < len(amp) else (0.16, 2.6); x = (tt - t0) / D; b += np.where((x >= 0) & (x < 1), A * np.where(x < 0.4, ss(np.clip(x / 0.4, 0, 1)), 1.0 - ss(np.clip((x - 0.4) / 0.6, 0, 1))), 0.0); t0 += D; i += 1
    b = deep * smooth(b[:, None], 2.0)[:, 0]; bow = deep * 11.0 * ss((tt - t + 0.2) / 0.7) * (1.0 - ss((tt - t - 1.0) / 2.2)); m = arms_rest(m, ss((tt - t + 0.70) / 0.80))
    m = m.add_turn('chest', (0, 1, 0), bow - 4.0 * b).add_turn('head', (0, 1, 0), -0.75 * bow + 2.4 * b).add_turn(['clavicle_l'], (1, 0, 0), 13.0 * b).add_turn(['clavicle_r'], (1, 0, 0), -13.0 * b)
    w = ss((tt - t - 0.55) / 1.0) * (1.0 - 1.7 * ss((tt - t - 3.4) / 1.3)); m = m.add_turn('chest', (1, 0, 0), 2.2 * w).add_turn(['pelvis'], (1, 0, 0), -1.6 * w)
    h = m.heading(); m.pos['pelvis'][:, :2] += np.stack([-np.sin(h), np.cos(h)], 1) * (shift * w)[:, None]; m.marks = mk; m.stretch = st; return m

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

def person(name):
    """a person's own way of walking, the same every time for the same name (small: strangers should not notice a
    'style', only that two people are not copies): dict(speed, stride, swing, lean, take, mirror, start).
    speed = share of the pace asked, stride = longer steps at a slower beat (> 1) or shorter, quicker ones, swing = how
    far the arms swing, lean = degrees the chest is carried forward, take / mirror / start = which actor is looped.

        travel.go(P, path, person='Mette')        # or person=True: the figure's own name"""
    r = random.Random(zlib.crc32(str(name).encode('utf8')) + 7)
    return dict(speed=0.95 + 0.10 * r.random(), stride=0.95 + 0.10 * r.random(), swing=0.72 + 0.48 * r.random(), lean=-1.0 + 3.5 * r.random(),
                take=r.randrange(60), mirror=r.random() < 0.5, start=r.randrange(60), width=0.085 + 0.035 * r.random())

def plan(L, path, face_end=None, face_start=None, t_go=0.4, stop=True, speed=None, style='plain', seed=0, after=0.8,
         turn_wait=0.0, swing=None, uneven=True, zones=(), person=None, stride=1.0):
    """the Motion of go() for a leg length L (no figure needed): see go(). A path that comes out as no walk (hips far
    down, legs apart: corners or a stair too close to each other) is tried again with other takes, then with fewer
    corners; if nothing works a ValueError says where the path is too tight."""
    pts = [tuple(float(x) for x in p[:2]) for p in path]
    if len(pts) < 2: raise ValueError('travel.go: a path needs two points (use travel.turn to turn on the spot)')
    kw = dict(face_end=face_end, face_start=face_start, t_go=t_go, stop=stop, speed=speed, style=style, after=after, turn_wait=turn_wait, swing=swing, uneven=uneven, zones=zones, person=person, stride=stride)
    near = 0.14 * L; best = None; err = None
    while len(pts) > 2:                                                          # points on top of each other: one is enough
        d = [math.dist(a, b) for a, b in zip(pts[:-1], pts[1:])]; i = int(np.argmin(d))
        if d[i] >= near: break
        del pts[i if i + 1 == len(pts) - 1 else i + 1]
    def missed(q):                                                               # how far the walk would pass the worst of the points asked for
        Y = np.concatenate([r_[3].Y for r_ in _strip(L, q, max(0.8, 1.25 * math.sqrt(L / REF_LEG)), zones, 'sharp' in style.split())[2]]); return max(float(np.linalg.norm(Y - np.array(p[:2], float), axis=1).min()) for p in path)
    while len(pts) > 3 and missed(pts) > 0.4:                                    # a hairpin drawn with two points close together: one point, so it can be a stop and a turn
        o = min((missed(pts[:i] + pts[i + 1:]), i) for i in range(1, len(pts) - 1))
        if o[0] > missed(pts) - 0.15: break
        del pts[o[1]]
    while True:
        for k in range(3 if len(pts) > 2 or zones else 2):
            try: m = _plan(L, pts, seed=seed + 7919 * k, **kw)
            except _NoWay as e: err = e; continue
            low = lowest(m)
            if best is None or low[0] > best[0][0] + 0.02: best = (low, m)
            m.info['low'] = low; m.info['dropped'] = len(path) - len(pts)
            if low[0] >= LOW + 0.02: return m
        if best is not None and best[0][0] >= LOW: return best[1]
        if len(pts) <= 2: break
        def off(i):                                                              # the corner that matters least goes first
            a, b, c = (np.array(pts[i + x]) for x in (-1, 0, 1)); u = (c - a) / max(np.linalg.norm(c - a), 1e-9); return float(np.linalg.norm(b - a - u * min(max(float((b - a) @ u), 0.0), np.linalg.norm(c - a))))
        i = min(range(1, len(pts) - 1), key=off)
        if off(i) > MISS: break
        del pts[i]
    lens = [math.dist(a, b) for a, b in zip(path[:-1], path[1:])]; j = int(np.argmin(lens))
    why = str(err) if best is None else 'the hips would sink to %d %% of standing height at second %.1f' % (100 * best[0][0], best[0][1])
    raise ValueError('travel.go: no natural walk for this path (%s). The shortest stretch is %.2f m, between point %d and %d of %d; people need about %.1f m between two corners, before a stair and after it. '
                     'Leave out a point, move them apart, or split it: go() to a stop, then travel.turn() or a second go() (act.Chain joins them).' % (why, lens[j], j, j + 1, len(path), 0.7 * L / 0.8))

class _NoWay(ValueError): pass
LOW = 0.85; MISS = 0.45                                   # lowest hips on a flat floor (share of standing) that still is walking; how far (m) a path point may be passed when corners are left out

def lowest(m):
    """(share of the standing height, second): how far down the hips must come at worst for the legs to reach the
    footprints of m on a flat floor (a step's worth of up and down is 0.9-1; under 0.84 it is no walk). Steps are left out."""
    n = m.n; p = m.pos['pelvis']; z = p[:, 2] / 1.03; mk = m.marks; skip = np.zeros(n, bool); st = sorted(k for k in mk if k[:4] == 'step' and k[4:].isdigit())
    if st: ts = [mk[k] for k in st]; skip[max(0, int((min(ts) - 0.7) * FPS)):int((max(ts) + 0.8) * FPS)] = True
    for s in SIDES:
        a = m.pos['ank_' + s]
        for i0, i1 in act._runs(act._tidy(m.con[s].max(1) > 0, 3, 4)):
            f = np.flatnonzero(m.con[s][i0:i1].min(1) > 0); f = f if len(f) else np.arange(i1 - i0); q = np.median(a[i0:i1, :2][f], 0); i1 = min(i1, i0 + int(f[-1]) + 1)
            h = np.linalg.norm(p[i0:i1, :2] - q, axis=1); z[i0:i1] = np.minimum(z[i0:i1], (np.sqrt(np.maximum(1.0 - np.minimum(h, 1.0) ** 2, 0.0)) + 0.09) / 1.09)
    z = np.where(skip, 1.0, z); i = int(z.argmin()); return float(z[i]), round(i / FPS, 2)

def _strip(L, path, v, zones, sharp):
    """a path pulled straight for _plan: its corners become Curves, only what is a stop (back the way one came) or a
    'sharp' corner stays a corner. Returns (points in leg lengths, zones there, runs for bend())"""
    P_ = [np.array(p, float) for p in path]; d = [math.atan2(*(b - a)[::-1]) for a, b in zip(P_[:-1], P_[1:])]
    for i in range(1, len(d)): d[i] = float(unwrap_near(d[i], d[i - 1]))
    ang = lambda i: abs(d[i] - d[i - 1]); room = lambda i: min(np.linalg.norm(P_[i] - P_[i - 1]), np.linalg.norm(P_[i + 1] - P_[i])); stops = set()
    hard = lambda i: i in stops or abs(d[i] - d[i - 1]) > R(140) or (sharp and R(55) <= abs(d[i] - d[i - 1]) and min(np.linalg.norm(P_[i] - P_[i - 1]), np.linalg.norm(P_[i + 1] - P_[i])) > 1.7 * L)
    while True:                                                                 # a hairpin that cannot be walked round without leaving the path: stop, turn, go on
        cut = [0] + [i for i in range(1, len(P_) - 1) if hard(i)] + [len(P_) - 1]; more = []
        for a, b in zip(cut[:-1], cut[1:]):
            if b - a < 2: continue
            cv = Curve(P_[a:b + 1], v)
            if cv.miss > 0.4: more += [i for i in [a + cv.worst] if ang(i) > R(95) and room(i) > 0.55 * L]
        if not more: break
        stops |= set(more)
    K = np.zeros(2); th = 0.0; out = [K]; zs = []; runs = []; last = None
    for a, b in zip(cut[:-1], cut[1:]):
        sub = P_[a:b + 1]; keep = []; mine = []; acc = 0.0
        for j in range(len(sub) - 1):
            w = sub[j + 1] - sub[j]; ln = float(np.linalg.norm(w)); w = w / max(ln, 1e-9)
            for z in zones:
                t = float((np.array(z['at'][:2], float) - sub[j]) @ w); side = abs(float((np.array(z['at'][:2], float) - sub[j]) @ np.array([-w[1], w[0]]))); c = float(w @ np.array([math.cos(z['face']), math.sin(z['face'])]))
                if abs(c) < 0.9 or not 0.0 < t < ln or side > 1.5: continue
                if c < 0: raise ValueError('travel: walk steps in the direction given to stairs() (use a negative rise to go down)')
                e = t + (z['n'] - 1) * z['going']; keep.append((acc + max(0.05, t - 0.35), acc + min(ln - 0.05, e + 0.35))); mine.append((acc + t, z))
            acc += ln
        cv = Curve(sub, v, keep=keep)
        if last is not None: th += float(unwrap_near(cv.a[0] - last, d[a] - d[a - 1]))
        u = np.array([math.cos(th), math.sin(th)]); seg = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(np.array(sub), axis=0), axis=1))])
        for t, z in mine:                                                       # where on the curve the first edge is
            j = max(0, int(np.searchsorted(seg, t)) - 1); w = act._n((sub[j + 1] - sub[j])[None])[0]; s_ = float(cv.s[int(np.abs((cv.Y - np.array(z['at'][:2], float)) @ w).argmin())]); zs.append(dict(z, at=tuple((K + u * s_ / L) * L), face=th))
        runs.append([None, K, th, cv]); K = K + u * cv.len / L; out.append(K); last = cv.a[-1]
    return out, zs, runs, cut

def _plan(L, path, face_end, face_start, t_go, stop, speed, style, after, turn_wait, swing, uneven, zones, person, seed, stride=1.0):
    """one try of plan()"""
    rng = random.Random(1000003 * (seed + 1) + 17)
    st = style.split(); kind = ([s for s in st if s in WALKS] or ['plain'])[0]
    v = ((1.0 + 0.35 * rng.random()) if zones else (1.15 + 0.25 * rng.random())) if speed is None else float(speed)      # people take steps a little slower
    if speed is None and kind == 'slow': v *= 0.8
    if speed is None and kind == 'brisk': v *= 1.12
    wname = _pick(rng, WALKS[kind])[0]; wmir = rng.random() < 0.5
    who = globals()['person'](person) if person is not None and not isinstance(person, dict) else person
    if who:
        wname = WALKS[kind][who['take'] % len(WALKS[kind])][0]; wmir = who['mirror']
        if speed is None: v *= who['speed']
    base = _loop(wname, wmir, 2); cyc_f, cyc_d = _cycle(base); vn = cyc_d / (cyc_f / FPS)
    r = v / (REF_LEG * vn); ft = min(1.22 / min(1.0, stride) ** 0.6, max(0.85, r ** 0.5 / ((who['stride'] if who else 1.0) * stride))); sf = min(1.25, max(0.55, r / ft))      # pace: half steps, half cadence
    tau = ft * math.sqrt(REF_LEG / L)                                                               # short legs step faster
    pts, zones, runs, cut = _strip(L, path, max(0.8, v * math.sqrt(L / REF_LEG)), zones, 'sharp' in st); a0, a1 = runs[0][3].a[0], runs[-1][3].a[-1] - runs[-1][2]      # the path pulled straight; bend() puts the corners back
    face_start = None if face_start is None else float(unwrap_near(face_start - a0, 0.0)); face_end = None if face_end is None else float(face_end - a1)
    dirs = [r_[2] for r_ in runs]; lens = [float(np.linalg.norm(b - a)) for a, b in zip(pts[:-1], pts[1:])]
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
        d = _pick(rng, STARTS); smir = rng.random() < 0.5
        if who: d = STARTS[who['start'] % len(STARTS)]
        s = _piece(d, smir); g = onset(s)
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
            far = 0.09 if (n == 1 and z['rise'] < -0.2) else 0.0                                # off one high step (a bus) the foot lands further out
            d = [-(toe + ((0.45 if z['rise'] > Walk.CLIMB * L else (0.17 + min(0.13, max(0.0, z['rise'] - 0.17))) * float(np.interp(z['rise'] / L, [0.4, 0.58], [1.0, 0.4]))) if z['rise'] > 0 else 0.0))] + [(k - 1) * go_ + heel + 0.02 + far for k in range(1, n + 1)]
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
        sg = 1 if phi > 0 else -1; cands = []
        for d in CORNERS['sharp']:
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
            ch.key(tp['f0'] + sh, W, dl, 'turning'); ch.key(tp['f1'] + sh, W, fe, 'turned'); fr = tp['f1'] + sh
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
    # ---- the corners
    for i_ in range(len(runs) - 1): runs[i_][0] = m.marks['k%dout' % (i_ + 1)] if 'k%din' % (i_ + 1) not in m.marks else 0.5 * (m.marks['k%din' % (i_ + 1)] + m.marks['k%dout' % (i_ + 1)])
    for i_ in range(len(runs) - 1, 0, -1):                                       # the marks count the path's own points
        for e_ in ('in', 'out'):
            if 'k%d%s' % (i_, e_) in m.marks: m.marks['k%d%s' % (cut[i_], e_)] = m.marks.pop('k%d%s' % (i_, e_))
    f0_ = 0; px = _pxy(m, 4.0)
    for i_, (t1, K, th, cv) in enumerate(runs):
        f1_ = m.n if t1 is None else int(t1 * FPS); x = (px[f0_:f1_] - K) @ np.array([math.cos(th), math.sin(th)]) * L
        for j_, w_ in enumerate(cv.where[1:-1]):
            for e_, o_ in (('in', -0.45 * L), ('out', 0.45 * L)): m.marks['k%d%s' % (cut[i_] + 1 + j_, e_)] = (f0_ + int(np.argmax(x >= min(max(w_ + o_, x[0]), x.max())))) / FPS
        f0_ = f1_
    if any(len(r_[3].pts) > 2 or abs(r_[3].a[0] - r_[2]) > 1e-9 or np.abs(r_[3].Y[0]).max() > 1e-9 for r_ in runs): m = bend(m, runs, L)
    m = calm(m); m = posture(step_width(m, who['width'] if who and 'width' in who else 0.085 + 0.03 * random.Random(seed + 91).random()))
    for z in zones:                                                             # into the climb: the trunk leans a little forward on steps (more going up)
        if 'step0' in m.marks:
            f0 = int(m.marks['step0'] * FPS); f1 = int(m.marks['step%d' % z['n']] * FPS); x = np.zeros(m.n); high = z['rise'] > Walk.CLIMB * L
            x[max(0, f0 - 10):f1 + (12 if high else 0)] = (26.0 if high else 12.0 + 3.0 * min(1.0, max(0.0, (z['rise'] - 0.17) / 0.13)) + 10.0 * min(1.0, max(0.0, (z['rise'] / L - 0.36) / 0.2))) if z['rise'] > 0 else 2.5
            mk = dict(m.marks); m = m.add_turn('chest', (0, 1, 0), smooth(x[:, None], 14.0)[:, 0]); m.marks = mk
            slow = float(np.interp(z['rise'] / L, [0.2, 0.33, 0.5, 0.64], [0.20, 0.26, 0.32, 0.34])) if z['rise'] > 0 else 0.0
            if slow > 0.01:                                                     # the higher the step the slower it is taken
                t0, t1 = m.marks['step0'] - 0.1, m.marks['step%d' % z['n']] + (0.45 if high else 0.12); w_ = 0.45; m = m.speed(lambda t: 1.0 - slow * float(ss(min(1.0, max(0.0, (t - t0 + w_) / w_))) * (1.0 - ss(min(1.0, max(0.0, (t - t1) / w_))))))
    if 'turning' in m.marks and 'turned' in m.marks: m = turn_feet(m, int(m.marks['turning'] * FPS), int(m.marks['turned'] * FPS))
    m = lead_turn(m, L)
    g = m.marks.get('go', 0.0); st_ = st_0
    # ---- the person
    sw = ((who['swing'] if who else 0.8 + 0.4 * rng.random())) if swing is None else swing; mk = dict(m.marks); m = arms_fore(arm_swing(arms_in(m), sw)); m.marks = mk
    if who and abs(who['lean']) > 0.05: mk = dict(m.marks); m = m.add_turn('chest', (0, 1, 0), who['lean']); m.marks = mk
    if t_go is not None:
        m = m.cut(max(0.0, g - t_go * tau)); g2 = m.marks.get('go', 0.0)
        if g2 < t_go * tau - 0.02: m = _pad(m, front=t_go * tau - g2, f_go=max(2, int(g2 * FPS)))
    if uneven: m = _uneven(m, rng)
    m = m.speed(tau)
    m.info = dict(log=ch.log, stop=bool(stop), stretch=st_, speed=v, walk=wname, mirror=wmir, swing=sw, tau=tau, sf=sf, person=who, miss=round(max(r_[3].miss for r_ in runs), 3)); return m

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
    CLEAR = 0.025; SWING_UP = 0.15; OUT_EARLY = 2.0
    def __init__(self, P, m, ground=None, **kw):
        act.Performance.__init__(self, P, m, ground=ground, **kw); self.marks = dict(m.marks); self.info = getattr(m, 'info', {})
        # how much each arm simply hangs (act.apply's own measure), eased over time so the fingers do not flick with the swing
        wk = smooth(ss((speed_of(m, 8.0) - 0.2) / 0.3)[:, None], 10.0)[:, 0]                             # (a walker's fingers stay curled in the front of the swing too)
        self.hang = {s: smooth((ss((-act._n(m.d['lowerarm_' + s])[:, 2] - 0.72 + 0.34 * wk) / 0.16) * ss((-act._n(m.d['upperarm_' + s])[:, 2] - 0.75) / 0.15))[:, None], 8.0)[:, 0] for s in SIDES}
    def pose(self, P, t, base=None, eyes=True, hands=True, tense=None):
        fr = self.sample(t); act.apply(P, fr, t, base=self.base if base is None else base, eyes=eyes, hands=False, tense=tense)
        if self.ground is not None:                                                                      # going up a high step the hand rests on the raised thigh: clear.py lets it lie there instead of sending it round the leg
            up = max(P['_M']['thigh_l'].col[1][2], P['_M']['thigh_r'].col[1][2]); P['_pin'].update({s: 0.04 * float(ss((up + 0.72) / 0.25)) for s in SIDES})
        if hands:
            x = min(max(self._ts * FPS, 0.0), self.n - 1.0); i = min(int(x), self.n - 2); f = x - i
            for s in SIDES: act._hang(P, s, float(self.hang[s][i] * (1 - f) + self.hang[s][i + 1] * f), tense)
    def at(self, t):
        """world (x, y) of the body, heading (rad) at second t"""
        i = min(self.n - 1, max(0, int(round(t * FPS)))); return float(self.pel[i, 0]), float(self.pel[i, 1]), float(self.head[i])
    def sample(self, t):
        # past the end a standing figure keeps the small sway of its last second (to and fro) instead of freezing
        T = self.seconds; w = min(0.9, T - self.marks.get('turned', self.marks.get('arrive', T)) - 0.1) if self.info.get('stop') else 0.0
        if t > T and w > 0.25: x = (t - T) % (2 * w); t = T - (x if x < w else 2 * w - x)
        self._ts = t; return act.Performance.sample(self, t)
    def _legs(self, reach):
        if self.ground is not None: self._toe_first(); self._clear()
        if self.ground is None: act.Performance._legs(self, reach)
        else: self._legs_steps(reach)
        self._rise(reach)
    def _tall(self):
        """1 where the figure is up on its legs, 0 where it sits or goes down to a seat (0.45 s to each side): the walker's leg
        rules are for people on their feet, so a walk that ends on a seat can be a Walk too (meet.walk_sit)"""
        G = self.g; n = self.n; pq = self.m.q['pelvis']; hh = np.max(np.stack([(self.pel + act.qrot(pq, G.hipoff[s]) - self.ank[s])[:, 2] / (G.thigh[s] + G.calf[s]) for s in SIDES]), 0)
        k = int(0.45 * FPS); lo = np.min(np.stack([np.pad(hh, k, 'edge')[i:i + n] for i in range(0, 2 * k + 1, 3)]), 0)
        return smooth(ss((lo - 0.84) / 0.06)[:, None], 6.0)[:, 0]
    TOE, HEEL_UP, ROLL, FORWARD, CLIMB, BACK = 34.0, 30.0, 0.24, 0.07, 0.64, 0.2; PUSH = 42.0; EARLY = 0.24; EARLY_HIGH = 0.62      # (a step of more than half the leg, a child at a bus: the push starts before the foot is up there)
    def _toe_first(self):
        """down a step people reach for the lower floor with the ball of the foot (toes first, the ankle stretched),
        then let the heel down; the foot left above comes up on its ball while the body is lowered. Marks the swings
        that go down (self._down[side] = {first frame: 'land' | 'follow'}): 'follow' is the foot that comes after, when
        the other one already stands below (an ordinary step, only without the lift)."""
        self._quick_up(); self._both_down(); G = self.g; n = self.n; Y = (0.0, 1.0, 0.0); self._down = {s: {} for s in SIDES}; pit = lambda q: -float(act.qrot(q, np.array([1.0, 0, 0]))[2])
        for s in SIDES:
            o = 'r' if s == 'l' else 'l'; pr = sorted(self.prints[s]); a, q, b = self.ank[s], self.fq[s], self.bq[s]
            for (a0, a1, pa, _), (b0, b1, pb, yw) in zip(pr[:-1], pr[1:]):
                g0, g1, i1 = int(a1 * FPS + .5), int(b0 * FPS + .5), min(n, int(b1 * FPS + .5))
                if g1 - g0 < 6 or g1 >= n - 2: continue
                if pb[2] > pa[2] + self.CLIMB * G.leg:                                    # a step so high for this figure (a small child at a bus) that it is climbed
                    self._down[s][g0] = 'climb'; qf = act.qyaw(np.array(yw)); ball = np.array(pb)
                    for i in range(g1, i1):                                               # the foot is set down flat (no heel strike with the knee at the chest)
                        if pit(q[i]) >= -0.01: break
                        q[i] = qf; b[i] = qf; a[i] = ball - act.qrot(qf, G.ball[s])
                    w0 = max(g0, g1 - 14)
                    for i in range(w0, g1):
                        k = float(ss((i - w0 + 1.0) / (g1 - w0 + 1.0))); qy = act.qyaw(act.yaw_of(q[i])); q[i] = act.qnlerp(q[i], qy, np.array(k)); b[i] = act.qnlerp(b[i], qy, np.array(k))
                    up = [c for c in self.prints[o] if int(c[0] * FPS + .5) < g1 - 2 and int(c[1] * FPS + .5) >= g1 - 2]
                    if up: self._heel_up(o, up[0], g0 + int(0.3 * (g1 - g0)), g1, 34.0)     # the foot below goes up on its toes
                    continue
                if pb[2] > pa[2] + 0.10:                                                  # a step up: the foot left below pushes off over its ball while this one is set on the step
                    self._down[s][g0] = 'up'; lo = [c for c in self.prints[o] if int(c[0] * FPS + .5) < g1 - 2 and int(c[1] * FPS + .5) >= g1 - 2]
                    hi = float(ss((pb[2] - pa[2]) / G.leg / 0.12 - 3.6))               # 0 for an adult's step, 1 for a child's at a bus (0.55 of the leg): up on the toes early, that leg straight, so the hips only ever rise
                    if lo and lo[0][2][2] < pb[2] - 0.10: self._heel_up(o, lo[0], g0 + int((0.6 - 0.5 * hi) * (g1 - g0)), g1 + int(7 - 9 * hi), (self.PUSH + 14.0 * hi) * min(1.0, (pb[2] - lo[0][2][2]) / 0.30))
                    continue
                if pb[2] > pa[2] - 0.10: continue
                up = [c for c in self.prints[o] if int(c[0] * FPS + .5) < g1 - 2 and int(c[1] * FPS + .5) >= g1 - 2]
                if not up or up[0][2][2] < pb[2] + 0.10: self._down[s][g0] = 'follow'; continue
                self._down[s][g0] = 'land'; th = R(self.TOE) * min(1.0, (pa[2] - pb[2]) / 0.17); qf = act.qyaw(np.array(yw)); ball = np.array(pb); m_ = max(3, min(int(self.ROLL * FPS), i1 - g1 - 3))
                for i in range(g1, i1):                                                   # the ball stands, the heel comes down
                    e = th * (1.0 - float(ss((i - g1 + 1.0) / (m_ + 1.0)))) if i < g1 + m_ else 0.0
                    if i >= g1 + m_ and pit(q[i]) >= -0.01: break                    # (only what is left of the walk's heel strike is laid flat)
                    q[i] = act.qmul(qf, act.qaxis(Y, np.array(e))); b[i] = qf; a[i] = ball - act.qrot(q[i], G.ball[s])
                w0 = max(g0, g1 - 16)
                for i in range(w0, g1):                                                   # the end of the swing: the toes point down at the floor
                    k = float(ss((i - w0 + 1.0) / (g1 - w0 + 1.0))); qy = act.qyaw(act.yaw_of(q[i]))
                    q[i] = act.qnlerp(q[i], act.qmul(qy, act.qaxis(Y, np.array(th))), np.array(k)); b[i] = act.qnlerp(b[i], qy, np.array(k))
                self._heel_up(o, up[0], g0 + int(0.4 * (g1 - g0)), g1, self.HEEL_UP)        # the foot above: its heel comes off the floor as the body goes down
        for s in SIDES: self.fq[s] = act.qfix(self.fq[s]); self.bq[s] = act.qfix(self.bq[s])
    QUICK = 0.16
    def _quick_up(self):
        """a step of more than half the leg (a child at a bus): the foot is put up QUICK seconds sooner than the walk has it,
        so the push up starts sooner and lasts longer. The body's way and the marks stay."""
        for s in SIDES:
            pr = sorted(self.prints[s])
            for i, (a, b) in enumerate(zip(pr[:-1], pr[1:])):
                if b[2][2] < a[2][2] + 0.5 * self.g.leg: continue
                g0, g1 = int(a[1] * FPS + .5), int(b[0] * FPS + .5); e = min(int(self.QUICK * FPS), (g1 - g0) // 4); j = g1 - e
                if e < 2 or g1 >= self.n: continue
                src = np.linspace(g0, g1, j - g0 + 1); i_ = np.minimum(src.astype(int), self.n - 2); f = src - i_; tail = np.full(e, g1)
                self.ank[s][g0:g1 + 1] = np.concatenate([self.ank[s][i_] * (1 - f)[:, None] + self.ank[s][i_ + 1] * f[:, None], self.ank[s][tail]])
                for Q in (self.fq, self.bq): Q[s][g0:g1 + 1] = np.concatenate([act.qnlerp(Q[s][i_], Q[s][i_ + 1], f), Q[s][tail]])
                pr[i + 1] = (j / FPS,) + tuple(b[1:])
            self.prints[s] = pr
    def _both_down(self):
        """up a step the foot below stays on its toes and pushes until the weight is over the foot on the step (the higher
        the step for this figure, the longer); a level walk lets go of the floor at once"""
        G = self.g; n = self.n
        for s in SIDES:
            o = 'r' if s == 'l' else 'l'; pr = sorted(self.prints[s])
            for (a0, a1, pa, _), (b0, b1, pb, _) in zip(pr[:-1], pr[1:]):
                if pb[2] < pa[2] + 0.10: continue
                g1 = int(b0 * FPS + .5); po = sorted(self.prints[o]); hold = int(FPS * float(np.interp((pb[2] - pa[2]) / G.leg, [0.17, 0.33, 0.6], [0.03, 0.12, 0.10])))
                for i, c in enumerate(po[:-1]):
                    c0, c1, d1 = int(c[0] * FPS + .5), int(c[1] * FPS + .5), int(po[i + 1][0] * FPS + .5)
                    if not (c0 < g1 - 2 and d1 > g1 + 4 and c1 > g1 - 12): continue
                    j = min(g1 + (hold if c[2][2] < pb[2] - 0.05 else 4), d1 - int(0.30 * FPS))      # (a foot already on the step waits for the other one to land)
                    if j <= c1: continue
                    src = np.concatenate([np.full(j - c1, c1 - 1.0), np.linspace(c1 - 1.0, d1, d1 - j + 2)[1:-1]]); i_ = src.astype(int); w = src - i_; i2 = np.minimum(i_ + 1, n - 1)
                    self.ank[o][c1:d1] = self.ank[o][i_] * (1 - w)[:, None] + self.ank[o][i2] * w[:, None]
                    for Q in (self.fq, self.bq): Q[o][c1:d1] = act.qnlerp(Q[o][i_], Q[o][i2], w)
                    po[i] = (c[0], j / FPS) + tuple(c[2:]); self.prints[o] = po; break
    def _heel_up(self, o, pr, gm, g1, deg):
        """the standing foot o (print pr) comes up on its ball: from frame gm to <deg> degrees at g1, kept until it leaves"""
        G = self.g; n = self.n; Y = (0.0, 1.0, 0.0); pit = lambda q: -float(act.qrot(q, np.array([1.0, 0, 0]))[2])
        c0, c1, pc, ywc = pr; j1 = min(n, int(c1 * FPS + .5)); ao, qo, bo = self.ank[o], self.fq[o], self.bq[o]; qc = act.qyaw(np.array(ywc)); ballc = np.array(pc)
        if j1 - 1 <= gm: return
        old_a = ao[j1 - 1].copy()
        for i in range(gm, j1):
            e = R(deg) * float(ss(min(1.0, (i - gm) / max(1.0, g1 - gm))))
            if e > pit(qo[i]): qo[i] = act.qmul(qc, act.qaxis(Y, np.array(e))); bo[i] = qc; ao[i] = ballc - act.qrot(qo[i], G.ball[o])
        da = ao[j1 - 1] - old_a
        for x in range(min(12, n - j1)):
            k = 1.0 - float(ss((x + 1.0) / 13.0)); ao[j1 + x] = ao[j1 + x] + da * k; qo[j1 + x] = act.qnlerp(qo[j1 + x], qo[j1 - 1], np.array(k * 0.999))
    def _legs_steps(self, reach):
        """act.Performance._legs for a floor with steps, with one change: a foot on its way DOWN to a lower tread counts
        as low only late in its swing, so the body is lowered onto it instead of squatting before the foot is there"""
        G = self.g; n = self.n; pel = self.pel.copy(); z = {}
        for s in SIDES:
            zs = np.full(n, np.nan); pr = sorted(self.prints[s])
            for t0, t1, p, _ in pr: zs[int(t0 * FPS + .5):int(t1 * FPS + .5)] = p[2]
            idx = np.flatnonzero(~np.isnan(zs)); zs = np.interp(np.arange(n), idx, zs[idx]) if len(idx) else np.zeros(n)
            for (a0, a1, pa, _), (b0, b1, pb, _) in zip(pr[:-1], pr[1:]):
                i0, i1 = int(a1 * FPS + .5), int(b0 * FPS + .5)
                if pb[2] < pa[2] - 0.02 and i1 > i0 + 1: u = (np.arange(i0, i1) - i0 + 1.0) / (i1 - i0 + 1.0); zs[i0:i1] = pa[2] + (pb[2] - pa[2]) * u ** 2.6
                if pb[2] > pa[2] + 0.02: zs[i0:] -= pb[2] - pa[2]; zs[i0:i1] = pa[2] + zs[i1] * 0 - (pa[2] - zs[max(0, i0 - 1)])      # (up: see below)
            z[s] = zs
        pel[:, 2] += smooth((0.5 * (z['l'] + z['r']))[:, None], 9.0)[:, 0]
        lev = None; ups = []                                           # up a step the body rises in one long smooth push: a quarter of it from the foot below, the rest while that foot follows
        for t0, z1, s in sorted((c[0], c[2][2], s) for s in SIDES for c in self.prints[s]):
            if lev is not None and z1 > lev + 0.02: ups.append((max([t0] + [c[1] for c in self.prints['r' if s == 'l' else 'l'] if c[0] < t0 < c[1] and c[2][2] < z1 - 0.02]) * FPS, z1 - lev))
            lev = z1
        if ups and max(d for _, d in ups) > 0.2 * G.leg:               # the walk's own bob rests for that moment: the leg below stays straight while the foot is put up
            i = np.arange(n); k = np.max([ss(np.clip((i - t0 + 34.0) / 24.0, 0, 1)) * (1.0 - ss(np.clip((i - t0 - 26.0) / 24.0, 0, 1))) for t0, dz in ups], 0); pel[:, 2] += (np.percentile(self.pel[:, 2], 85) - self.pel[:, 2]) * k
        for t0, dz in ups: T = min(0.92, 0.52 + 1.0 * dz / G.leg) * FPS; pel[:, 2] += dz * ss(np.clip((np.arange(n) - t0) / T + float(np.interp(dz / G.leg, [0.4, 0.56, 0.62, 0.70], [self.EARLY, self.EARLY_HIGH, self.EARLY_HIGH, 0.36])), 0, 1))
        if ups and max(d for _, d in ups) > 0.2 * G.leg:               # and it goes on at an even pace, no lurch over the edge
            i = np.arange(n); k = np.max([ss(np.clip((i - t0 + 45.0) / 25.0, 0, 1)) * (1.0 - ss(np.clip((i - t0 - 40.0) / 25.0, 0, 1))) for t0, dz in ups], 0)[:, None]; pel[:, :2] += (smooth(pel[:, :2], 11.0) - pel[:, :2]) * k
        fw = np.zeros(n)                                               # down a step the body goes forward over the edge while it is lowered (it is not sat down behind it first)
        for s in SIDES:
            pr = sorted(self.prints[s])
            for g0, kind in getattr(self, '_down', {}).get(s, {}).items():
                if kind not in ('land', 'climb'): continue
                (a1, pa), (b0, pb) = [(x[1], x[2]) for x in pr if int(x[1] * FPS + .5) == g0][0], [(x[0], x[2]) for x in pr if int(x[0] * FPS + .5) > g0][0]
                g1 = int(b0 * FPS + .5); i = np.arange(n); pk = g1 - 0.10 * FPS; r0 = g0 + 0.25 * (g1 - g0)
                if kind == 'climb':                                    # the body waits behind the knee that is lifted, then goes up and over the foot
                    fw -= self.BACK * G.leg * ss(np.clip((i - g0) / max(g1 - 4.0 - g0, 1.0), 0, 1)) * (1.0 - ss(np.clip((i - g1 + 4.0) / (0.4 * FPS), 0, 1))); continue
                fw += self.FORWARD * min(1.0, (pa[2] - pb[2]) / 0.30) * ss(np.clip((i - r0) / max(pk - r0, 1.0), 0, 1)) * (1.0 - ss(np.clip((i - pk) / (0.42 * FPS), 0, 1)))
        if np.abs(fw).max() > 0: hd = self.m.heading(); pel[:, 0] += fw * np.cos(hd); pel[:, 1] += fw * np.sin(hd)
        need = np.zeros(n); pq = self.m.q['pelvis']; still = smooth(act.quiet(self.m).astype(float)[:, None], 10.0)[:, 0]
        for s in SIDES:
            hip = pel + act.qrot(pq, G.hipoff[s]); v = hip - self.ank[s]; lim = (reach + (max(reach, 0.999) - reach) * still) * (G.thigh[s] + G.calf[s])
            hor = np.minimum(np.linalg.norm(v[:, :2], axis=1), lim * 0.999); need = np.maximum(need, v[:, 2] - np.sqrt(lim * lim - hor * hor))
        if need.max() > 0:
            k = 3 if ups and max(d for _, d in ups) > 0.5 * G.leg else 7; pad = np.pad(need, k, 'edge'); mx = np.max(np.stack([pad[i:i + n] for i in range(2 * k + 1)]), 0); pel[:, 2] -= smooth(mx[:, None], 3.5)[:, 0]
        self.drop = float(need.max()); self.pel = pel
    def _rise(self, reach, thr=0.985, cap=0.08):
        """steps bent shorter than the actor took them leave both knees bent (the body still rides at the height of a
        long stride): on a level floor the body comes up until the straighter leg is nearly straight, as in any walk"""
        G = self.g; n = self.n; pq = self.m.q['pelvis']; up = np.full(n, 9.0); room = np.full(n, 9.0); gz = {}
        for s in SIDES:
            v = self.pel + act.qrot(pq, G.hipoff[s]) - self.ank[s]; ll = G.thigh[s] + G.calf[s]; hor = np.linalg.norm(v[:, :2], axis=1)
            up = np.minimum(up, np.sqrt(np.maximum((thr * ll) ** 2 - hor * hor, 0.0)) - v[:, 2]); room = np.minimum(room, np.sqrt(np.maximum((reach * ll) ** 2 - hor * hor, 0.0)) - v[:, 2])
            if self.ground is not None: gz[s] = np.array([self._gz(a[0], a[1]) for a in self.ank[s]])
        self.tall = self._tall(); up = np.clip(up, 0.0, cap) * self.tall
        if self.ground is not None:
            flat = (np.abs(gz['l'] - gz['r']) < 1e-3).astype(float); k = 14; pad = np.pad(flat, k, 'edge'); up = up * ss(smooth(np.min(np.stack([pad[i:i + n] for i in range(2 * k + 1)]), 0)[:, None], 5.0)[:, 0])
        up = np.minimum(smooth(up[:, None], 5.0)[:, 0], np.maximum(room, 0.0)); up = smooth(up[:, None], 2.0)[:, 0]
        self.rise = float(up.max()); self.pel = self.pel + np.stack([np.zeros(n), np.zeros(n), up], 1)
        if self.STRIDE: self._stride(reach, None if self.ground is None else gz)
    STRIDE = True; GIVE = ((0.0, 0.32, 0.72, 1.0), (6.5, 17.0, 8.5, 7.5)); HEEL_OFF = 0.15; TOE_OFF = 34.0
    def _stride(self, reach, gz=None, cap=0.06):
        """a walker's stance leg is nearly straight when the heel lands, gives a little while the weight comes on, is
        nearly straight again when the body has passed over it (GIVE: share of the stance, degrees at the knee), then the
        heel comes up; the captured skeletons ride 2-3 % lower, which shows as knees bent all the time. While walking the
        body is carried at the height that gives the standing leg this knee. Once the hip is HEEL_OFF (leg lengths) past
        the ankle the foot rolls up over its ball as far as its leg needs (the push-off), the knee bent TOE_OFF degrees when it leaves."""
        G = self.g; n = self.n; pq = self.m.q['pelvis']; pel = self.pel; X = np.array([1.0, 0, 0]); Y = (0.0, 1.0, 0.0); reach = max(reach, 0.9985)
        wk = smooth(ss((speed_of(self.m, 8.0) * G.leg / (G.leg / REF_LEG) ** 0.5 - 0.3) / 0.4)[:, None], 10.0)[:, 0] * self.tall
        if gz is not None:
            flat = (np.abs(gz['l'] - gz['r']) < 1e-3).astype(float); k = 14; pad = np.pad(flat, k, 'edge'); wk = wk * ss(smooth(np.min(np.stack([pad[i:i + n] for i in range(2 * k + 1)]), 0)[:, None], 5.0)[:, 0])
        if wk.max() < 0.05: return
        long = lambda s, deg: np.sqrt(G.thigh[s] ** 2 + G.calf[s] ** 2 + 2 * G.thigh[s] * G.calf[s] * np.cos(np.radians(deg)))      # hip to ankle with this much bend at the knee
        want = np.full((2, n), np.nan); tails = []; hd = self.m.heading(); fw = np.stack([np.cos(hd), np.sin(hd)], 1)
        for x, s in enumerate(SIDES):
            hip = pel + act.qrot(pq, G.hipoff[s]); v = hip - self.ank[s]; hor = np.linalg.norm(v[:, :2], axis=1); past = (v[:, :2] * fw).sum(1) / G.leg
            pit = np.arcsin(np.clip(act.qrot(self.fq[s], X)[:, 2], -1, 1)); hz = (self.ank[s] + act.qrot(self.fq[s], G.heel[s]))[:, 2] - (0.0 if gz is None else gz[s])
            for t0, t1, p, yw in sorted(self.prints[s]):
                i0, i1 = int(t0 * FPS + .5), min(n, int(t1 * FPS + .5)); fl = np.flatnonzero(np.abs(pit[i0:i1]) < R(2.0)) + i0
                if len(fl) < 3 or wk[i0:i1].max() < 0.05: continue
                st = i0
                while st > max(0, i0 - 8) and hz[st - 1] < 0.004 and pit[st - 1] > 0: st -= 1      # the heel touches before the foot counts as planted
                f1 = int(fl[-1]) + 1; late = np.flatnonzero(past[fl[0]:f1] > self.HEEL_OFF); f1 = fl[0] + max(3, int(late[0])) if len(late) else f1
                kn = np.interp((np.arange(st, f1) - st) / max(1.0, f1 - st), *self.GIVE); kn = smooth(kn[:, None], 2.0)[:, 0]
                want[x, st:f1] = np.sqrt(np.maximum(long(s, kn) ** 2 - hor[st:f1] ** 2, 0.0)) - v[st:f1, 2]
                if i1 < n - 1 and i1 > f1: tails.append((s, f1, i1, p, yw))
        both = np.where(np.isnan(want).all(0), np.nan, np.nanmin(np.where(np.isnan(want), 9.0, want), 0)); idx = np.flatnonzero(~np.isnan(both))
        if len(idx) < 4: return
        up = smooth(np.clip(np.interp(np.arange(n), idx, both[idx]), -0.03, cap)[:, None], 3.0)[:, 0] * wk
        pel = pel + np.stack([np.zeros(n), np.zeros(n), up], 1); self.rise = max(self.rise, float(up.max()))
        for s, f1, i1, p, yw in tails:                                     # the push-off: the heel comes up as far as the leg needs
            a, q = self.ank[s], self.fq[s]; ll = G.thigh[s] + G.calf[s]; hip = pel + act.qrot(pq, G.hipoff[s]); ball = a[f1 - 1] + act.qrot(q[f1 - 1], G.ball[s]); m_ = i1 - f1; ex = np.zeros(m_)
            for j, i in enumerate(range(f1, i1)):
                tg = float(long(s, 7.5 + (self.TOE_OFF - 7.5) * ((j + 1.0) / m_) ** 2.2))
                for dl in np.arange(0.0, R(46.0), R(1.5)):
                    qq = act.qmul(q[i], act.qaxis(Y, np.array(dl)))
                    if np.linalg.norm(hip[i] - (ball - act.qrot(qq, G.ball[s]))) <= tg: break
                ex[j] = dl * wk[i]
            ex = np.maximum.accumulate(smooth(np.concatenate([[0.0] * 4, ex, [ex[-1]] * 4])[:, None], 1.5)[4:-4, 0])
            if ex.max() < R(1.0): continue
            old = a[i1 - 1].copy(); qo = q[i1 - 1].copy()
            for j, i in enumerate(range(f1, i1)): q[i] = act.qmul(q[i], act.qaxis(Y, np.array(ex[j]))); a[i] = ball - act.qrot(q[i], G.ball[s])
            da = a[i1 - 1] - old; dq = act.qmul(act.qinv(qo), q[i1 - 1]); one = np.array([1.0, 0, 0, 0])
            for x in range(min(14, n - i1)):                               # the swing takes the foot over from there
                k = 1.0 - float(ss((x + 1.0) / 15.0)); a[i1 + x] = a[i1 + x] + da * k; q[i1 + x] = act.qmul(q[i1 + x], act.qnlerp(one, dq, np.array(k)))
            pt = np.arcsin(np.clip(-act.qrot(q, X)[:, 2], -1, 1)); lo, hi = R(58.0), R(72.0); ov = np.where(pt > lo, pt - lo - (hi - lo) * np.tanh((pt - lo) / (hi - lo)), 0.0) * wk      # the toes never point straight down
            self.fq[s] = act.qfix(act.qmul(q, act.qaxis(Y, -ov)))
        need = np.zeros(n)                                                 # and no leg is asked to be longer than it is
        for s in SIDES:
            v = pel + act.qrot(pq, G.hipoff[s]) - self.ank[s]; lim = reach * (G.thigh[s] + G.calf[s]); hor = np.minimum(np.linalg.norm(v[:, :2], axis=1), lim * 0.999); need = np.maximum(need, v[:, 2] - np.sqrt(lim * lim - hor * hor))
        if need.max() > 0:
            k = 5; pad = np.pad(need, k, 'edge'); pel[:, 2] -= smooth(np.max(np.stack([pad[i:i + n] for i in range(2 * k + 1)]), 0)[:, None], 2.5)[:, 0]
        self.drop2 = float(need.max()); self.pel = pel
    def _clear(self):
        G = self.g; n = self.n; dz = act.ankle_lift(self.m, G); raw = {s: self.m.pos['ank_' + s][:, 2] * G.leg + dz[s] for s in SIDES}
        for s in SIDES:
            a = self.ank[s]; q = self.fq[s]; b = self.bq[s]; on = np.zeros(n, bool)
            for t0, t1, p, _ in self.prints[s]: on[int(t0 * FPS + .5):int(t1 * FPS + .5)] = True
            for g0, g1 in act._runs(~on):
                if g1 - g0 < 4: continue
                k = np.arange(g0, g1); tp = np.minimum(1.0, np.minimum(k - g0 + 1, g1 - k) / 5.0); lift = np.zeros(g1 - g0)
                if g0 > 0 and g1 < n and a[g1, 2] < a[g0 - 1, 2] - 0.10:      # down a step: the foot is out over the lower tread early and is then let down (not tucked up while the body sinks)
                    u = (k - g0 + 1.0) / (g1 - g0 + 1.0); src = (g0 - 1) + (1.0 - (1.0 - u) ** (self.OUT_EARLY if a[g0 - 1, 2] - a[g1, 2] > 0.25 else 1.5)) * (g1 - g0 + 1.0); xs = np.arange(g0 - 1, g1 + 1); old = a[g0 - 1:g1 + 1, :2].copy()
                    a[g0:g1, 0] = np.interp(src, xs, old[:, 0]); a[g0:g1, 1] = np.interp(src, xs, old[:, 1])
                kind = getattr(self, '_down', {}).get(s, {}).get(g0)
                if kind == 'climb' and g0 > 0 and g1 < n:          # the knee comes up first, in front of the step; then the foot goes in over the edge
                    u = (k - g0 + 1.0) / (g1 - g0 + 1.0); xs = np.arange(g0 - 1, g1 + 1); old = a[g0 - 1:g1 + 1, :2].copy(); z0, z1 = a[g0 - 1, 2], a[g1, 2]; fl = self._gz(*(a[g0 - 1] + act.qrot(q[g0 - 1], G.ball[s]))[:2]); jr = len(xs) - 1
                    for j_ in range(len(xs)):                      # how far the foot can come forward on the lower floor: the toes just short of the riser
                        tip = old[j_] + (old[-1] - old[0]) / max(np.linalg.norm(old[-1] - old[0]), 1e-6) * (G.toe[s][0] + 0.02)
                        if self._gz(tip[0], tip[1]) > fl + 0.1: jr = max(1, j_ - 1); break
                    pr = jr / (len(xs) - 1.0); prog = pr * ss(np.clip(u / 0.42, 0, 1)) + (1.0 - pr) * ss(np.clip((u - 0.56) / 0.44, 0, 1)); src = (g0 - 1) + prog * (g1 - g0 + 1.0)
                    a[g0:g1, 0] = np.interp(src, xs, old[:, 0]); a[g0:g1, 1] = np.interp(src, xs, old[:, 1])
                    hump = np.maximum(raw[s][g0:g1] - (raw[s][g0 - 1] * (1 - u) + raw[s][g1] * u), 0.0) * (1.0 - ss(np.clip(u / 0.3, 0, 1)))
                    a[g0:g1, 2] = z0 + (z1 + 0.02 - z0) * ss(np.clip((u - 0.16) / 0.48, 0, 1)) - 0.02 * ss(np.clip((u - 0.8) / 0.2, 0, 1)) + hump; kind = None
                    tp = tp * 0 + 1.0
                    for x, i in enumerate(k):
                        pts = [a[i] + act.qrot(q[i], G.heel[s]), a[i] + act.qrot(q[i], G.ball[s])]; pts.append(pts[1] + act.qrot(b[i], G.toe[s] - G.ball[s]))
                        lift[x] = max(0.0, max(self._gz(p[0], p[1]) + 0.012 * min(1.0, (g1 - i) / 4.0) - p[2] for p in pts))
                    if lift.max() > 1e-4:
                        r = 5; pad = np.pad(lift, r, 'constant'); a[g0:g1, 2] += np.maximum(lift, smooth(np.max(np.stack([pad[j:j + len(lift)] for j in range(2 * r + 1)]), 0)[:, None], 2.5)[:, 0] * ss(np.minimum(1.0, (g1 - k) / 3.0)))
                    continue
                if kind == 'up' and g0 > 0 and g1 < n: self._up_swing(s, g0, g1); continue
                if kind and g0 > 0 and g1 < n:                     # down a step the foot is not picked up as in a walk: it skims past the edge and is let down
                    u = (k - g0 + 1.0) / (g1 - g0 + 1.0); hump = np.maximum(raw[s][g0:g1] - (raw[s][g0 - 1] * (1 - u) + raw[s][g1] * u), 0.0); z0, z1 = a[g0 - 1, 2], a[g1, 2]; ie = g0
                    f0 = self._gz(*(a[g0 - 1] + act.qrot(q[g0 - 1], G.ball[s]))[:2]); req = np.zeros(g1 - g0)      # req: how high the ankle must be for the sole to touch nothing
                    for x, i in enumerate(k):
                        hl = a[i] + act.qrot(q[i], G.heel[s]); bl = a[i] + act.qrot(q[i], G.ball[s]); pts = (hl + (hl - bl) * 0.25, hl, bl, bl + act.qrot(b[i], G.toe[s] - G.ball[s]))
                        req[x] = max(self._gz(p_[0], p_[1]) - (p_[2] - a[i, 2]) for p_ in pts)
                        if max(self._gz(p_[0], p_[1]) for p_ in pts[:3]) > f0 - 0.03: ie = i                # still over the floor it leaves
                    ie = min(ie, g1 - 8); d_ = 2.0 if kind == 'land' else -2.0; v = np.clip((k - ie + d_) / (g1 - ie + d_), 0.0, 1.0)
                    fall = ss(v) ** 1.2 if kind == 'land' else 1.0 - (1.0 - v) ** 2.4                       # the foot that follows drops off the edge at once: the knee is not carried high
                    keep = self.SWING_UP + (1.0 - self.SWING_UP) * (1.0 - ss(np.clip((u - 0.05) / 0.3, 0, 1))) if kind == 'land' else 1.0 - ss(np.clip(u / 0.25, 0, 1))
                    r_ = 5; pad = np.pad(req, r_, 'edge'); rq = smooth(np.max(np.stack([pad[j_:j_ + len(req)] for j_ in range(2 * r_ + 1)]), 0)[:, None], 3.0)[:, 0] + self.CLEAR
                    rq = rq * ss(np.minimum(1.0, np.minimum(k - g0 + 1, g1 - k) / 6.0)) + (z0 * (1 - u) + z1 * u) * (1.0 - ss(np.minimum(1.0, np.minimum(k - g0 + 1, g1 - k) / 6.0)))
                    a[g0:g1, 2] = smooth(np.concatenate([[z0] * 6, np.maximum(z0 + (z1 - z0) * fall + keep * hump, rq), [z1] * 6])[:, None], 2.0)[6:-6, 0]
                elif g0 > 0 and g1 < n:                            # the swing's own height again, without the one-frame lift act gave it at an edge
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

    UP_CLEAR = 0.035
    def _up_swing(self, s, g0, g1):
        """up a step the foot goes the short way: a line pulled taut over the edges between where it leaves and where it
        lands, UP_CLEAR over each edge, the toes hanging a little at first and level when they pass the last edge (the walk's
        own swing on top of the climb brought the thigh up to level: marching)"""
        G = self.g; a, q, b = self.ank[s], self.fq[s], self.bq[s]; m_ = g1 - g0; u = np.arange(1, m_ + 1) / (m_ + 1.0); p0, p1 = a[g0 - 1].copy(), a[g1].copy()
        k = ss(np.clip((u - 0.04) / 0.66, 0, 1)); w = p1[:2] - p0[:2]; D = max(float(np.linalg.norm(w)), 1e-6); w = w / D
        q[g0:g1] = act.qnlerp(np.broadcast_to(q[g0 - 1], (m_, 4)), np.broadcast_to(q[g1], (m_, 4)), k); b[g0:g1] = act.qnlerp(np.broadcast_to(b[g0 - 1], (m_, 4)), np.broadcast_to(b[g1], (m_, 4)), k)
        hl = act.qrot(q[g0:g1], G.heel[s]); bl = act.qrot(q[g0:g1], G.ball[s]); te = bl + act.qrot(b[g0:g1], G.toe[s] - G.ball[s]); sole = (hl + (hl - bl) * 0.15, hl, bl, te, te + (te - bl) * 0.10)
        e_ = float(np.interp((p1[2] - p0[2]) / G.leg, [0.45, 0.6], [0.35, 0.6])); v = (1 - e_) * u ** 3 * (10 - 15 * u + 6 * u * u) + e_ * u; c = self.UP_CLEAR * np.minimum(1.0, np.minimum(np.arange(1, m_ + 1) / 4.0, (m_ + 1.0 - np.arange(1, m_ + 1)) / 4.0)); pts = [(0.0, p0[2]), (D, p1[2])]
        def way():
            P_ = sorted(pts); h = []                                       # the taut line over the points (upper hull)
            for x in P_:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (x[1] - h[-2][1]) >= (h[-1][1] - h[-2][1]) * (x[0] - h[-2][0]): h.pop()
                h.append(x)
            h = np.array(h); ln = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]); r = np.stack([np.interp(v * ln[-1], ln, h[:, 0]), np.interp(v * ln[-1], ln, h[:, 1])], 1)
            return smooth(np.concatenate([np.tile(h[:1], (6, 1)), r, np.tile(h[-1:], (6, 1))]), 1.6)[6:-6]
        def short(r):
            xy = p0[:2] + w * r[:, :1]; return np.max(np.stack([[self._gz(x[0] + o[0], x[1] + o[1]) for x, o in zip(xy, so)] - so[:, 2] for so in sole]), 0) + c - r[:, 1]
        r = way()
        for _ in range(14):
            e = short(r); i = int(e.argmax())
            if e[i] < 0.004: break
            pts.append((float(np.clip(r[i, 0], 0.002, D - 0.002)), float(r[i, 1] + e[i] + 0.002))); r = way()
        e = np.maximum(short(r) - c, 0.0); r[:, 1] += np.maximum(e, smooth(e[:, None], 2.0)[:, 0])
        a[g0:g1, :2] = p0[:2] + w * r[:, :1]; a[g0:g1, 2] = r[:, 1]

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
       after=0.8, turn_wait=0.0, swing=None, uneven=True, person=None, **perf):
    """walk the figure along path [(x, y), ...] (metres, world): returns a Walk (act.Performance) to pose at any second.

        w = travel.go(P, [(-3, 0), (0, 0), (0, 2)], face_end=math.radians(90), t_go=0.4, seed=3); w.pose(P, t)

    t_go: seconds of standing before the first move (None: already walking at the first point). stop: come to rest on
    the last point (pelvis over it) facing face_end (default: the way walked; a bigger difference is a captured turn on
    the spot after turn_wait seconds), then stand `after` seconds; stop=False: still walking at the last point.
    face_start: the way the figure faces at first (default: along the first stretch; over 35 degrees off = turns first).
    speed: m/s for an adult (None: seed picks 1.15-1.4); style / seed: see the module text. ground: f(x, y) -> floor z.
    Corners are walked as curves, about 0.3 m inside the point (info['miss'] = the worst, m); over 140 degrees = stop + turn
    + go. Points too close together are merged (info['dropped']). A path nobody can walk raises ValueError.
    A raised floor: floor_z=0.30 or base=(x, y, z) (act.floor_base; the path is then relative to base), or ground=.
    person: a name (or True = the figure's name): this person's own gait, the same in every shot (see person())."""
    if person is True: person = P['root'].name
    if 'run' in style.split(): return run(P, path, face_end, face_start, t_go, stop, speed, seed, after=after, uneven=uneven, person=person, swing=swing, **perf)
    L = _leg(P); best = None
    for stride in (1.0, 0.88, 0.78, 0.7):                                         # steps too long for these legs make the body bob and dip: shorter, quicker ones then
        try: m = plan(L, path, face_end, face_start, t_go, stop, speed, style, seed, after, turn_wait, swing, uneven, zones=getattr(ground, 'zones', ()), person=person, stride=stride)
        except ValueError:
            if best is None: raise
            break
        w = Walk(P, m, ground=ground, **perf); w.info['bob'] = round(bob(w), 3); w.info['stride'] = stride
        if best is None or w.info['bob'] < best.info['bob'] - 0.004: best = w
        if best.info['bob'] <= BOB: break
    return best

BOB = 0.065
def bob(w):
    """how much the body goes up and down within 0.6 s of level walking (m): 4-6 cm is a person, 10 cm is legs that do not
    reach (steps too long for them)"""
    a = int(w.marks.get('go', 0.0) * FPS) + 15; b = int(w.marks.get('arrive', w.seconds) * FPS) - 10; k = 36; r = 0.0
    fl = None if w.ground is None else np.array([w._gz(*p) for p in w.pel[:, :2]])
    for i in range(a, b - k, 2):
        if fl is not None and np.ptp(fl[max(0, i - 20):i + k + 20]) > 0.01: continue
        r = max(r, float(np.ptp(w.pel[i:i + k, 2])))
    return r

# ---------------------------------------------------------------- running (a jog for the bus, 23 Dec 2026)
# One actor (CMU subject 104, also our 104_19 walk): stand -> jog, a jog loop, jog -> slowing steps -> stand.
RUN_TAKES = ('104_04', '104_06', '104_08', '104_09', '104_10')
RUNS = ['104_04', '104_06j', '104_09j', '104_10j']
RUN_STARTS = [dict(take='104_08', cut=(0.0, 2.6), out=(1.55, 2.4)), dict(take='104_06', cut=(0.0, 2.8), out=(1.5, 2.6))]
RUN_STOPS = [dict(take='104_10', cut=(0.0, 2.78), win=(0.15, 1.0)), dict(take='104_09', cut=(0.0, 2.9), win=(0.15, 1.0))]
DERIVED.update({'104_06j': ('104_06', 1.2, 2.8), '104_09j': ('104_09', 0.0, 1.45), '104_10j': ('104_10', 0.0, 1.5)})
USED = USED + RUN_TAKES

def run_contacts(m, fast=1.2, v_on=1.5, heel_z=0.03, ball_z=0.045):
    """footprints for a take with running in it. act.contacts() wants a foot nearly still (0.25 leg lengths / s) and
    finds nothing in a stance of 0.2 s; here, wherever the body goes faster than <fast> (leg lengths / s), a heel or
    ball counts as down when it is at the floor and slower than <v_on> (the body does 3-4). Slower parts (standing,
    the first and last steps) keep the take's own contacts. Heel and ball places are taken from the ankle and the
    foot's rotation (heel 0.05 behind, ball 0.15 in front, leg lengths)."""
    m = m.copy(); k = smooth((speed_of(m, 6.0) > fast).astype(float)[:, None], 3.0)[:, 0] > 0.5
    for s in SIDES:
        a = m.pos['ank_' + s]; q = m.q['foot_' + s]; flat = m.con[s].min(1) > 0
        zf = float(np.median(a[flat, 2])) if flat.sum() > 8 else float(np.percentile(a[:, 2], 5)); on = []
        for x, hz in ((-0.05, heel_z), (0.15, ball_z)):
            p = a + act.qrot(q, np.array([x, 0.0, -zf])); v = np.linalg.norm(np.gradient(smooth(p, 1.5), axis=0), axis=1) * FPS
            on.append((p[:, 2] < hz) & (v < v_on))
        both = act._tidy(on[0] | on[1], 3, 5); new = np.stack([on[0] & both, on[1] & both], 1)
        for a0, a1 in act._runs(both):                       # the ball carries the whole stance (the lock needs one flat moment)
            new[a0:a1, 1] = True
            if not new[a0:a1, 0].any(): new[a0:(a0 + a1 + 1) // 2, 0] = True
        c = np.where(k[:, None], new, m.con[s] > 0); on_ = c.max(1) > 0
        for a0, a1 in act._runs(~on_):                       # a foot that is set down, comes up on its ball and stands again (the last steps of a stop) is one footprint
            if 0 < a0 and a1 < m.n and a1 - a0 < 16 and np.linalg.norm(p[a1, :2] - p[a0 - 1, :2]) < 0.07 and p[a0:a1, 2].max() < 0.06: c[a0:a1, 1] = True      # (p: the ball)
        m.con[s] = c.astype(float)
    return m

def flights(m):
    """[(first frame, end frame)] with both feet off the floor"""
    return act._runs(~(act._tidy(m.con['l'].max(1) > 0, 3, 4) | act._tidy(m.con['r'].max(1) > 0, 3, 4)))

def run_plan(L, path, face_end=None, face_start=None, t_go=0.4, stop=True, speed=None, seed=0, after=0.8, uneven=True,
             person=None, swing=None, lean=9.5, bounce=None):
    """the Motion of run() for a leg length L (no figure needed): see run()"""
    rng = random.Random(1000003 * (seed + 1) + 41); pts = [np.array(p[:2], float) / L for p in path]
    if len(pts) < 2: raise ValueError('travel.run: a path needs two points')
    who = globals()['person'](person) if person is not None and not isinstance(person, dict) else person
    v = (2.6 + 0.5 * rng.random()) * (who['speed'] if who else 1.0) if speed is None else float(speed)
    wname = RUNS[who['take'] % len(RUNS)] if who else _pick(rng, RUNS); wmir = who['mirror'] if who else rng.random() < 0.5
    base = _loop(wname, wmir, 2); cyc_f, cyc_d = _cycle(base); vn = cyc_d / (cyc_f / FPS); r = v / (REF_LEG * vn)
    cad = 158.0 + 10.0 * min(1.0, max(-1.0, (v - 2.6) / 0.8))                     # steps a minute people jog at (an adult): it hardly changes with the pace,
    ft = min(1.2, max(0.9, cad / (2 * 60.0 * FPS / cyc_f) / (who['stride'] if who else 1.0)))      # the stride does
    sf = min(1.15, max(0.5, r / ft)); tau = ft * math.sqrt(REF_LEG / L)
    dirs = [math.atan2(*(b - a)[::-1]) for a, b in zip(pts[:-1], pts[1:])]
    for i in range(1, len(dirs)): dirs[i] = float(unwrap_near(dirs[i], dirs[i - 1]))
    if max([abs(b - a) for a, b in zip(dirs[:-1], dirs[1:])] or [0.0]) > R(40): raise ValueError('travel.run: no sharp corners in a run (bends up to 40 degrees per point)')
    lens = [float(np.linalg.norm(b - a)) for a, b in zip(pts[:-1], pts[1:])]; D = sum(lens)
    def stream(dist): return _loop(wname, wmir, dist / (cyc_d * sf) + 2.5)
    rf = range(9, int(9 + cyc_f + 2)); WD = 4.0
    f0 = dirs[0] if face_start is None else float(unwrap_near(face_start, dirs[0]))
    if t_go is None:
        s = stream(D); ch = _Chain(s, range(12, s.n - 10)); ch.key(10, pts[0], dirs[0]); ch.m.marks['go'] = 0.0
    else:
        d = RUN_STARTS[who['start'] % len(RUN_STARTS)] if who else _pick(rng, RUN_STARTS); s = _piece(d, rng.random() < 0.5); g = onset(s); o0, o1 = (int(x * FPS) for x in d['out'])
        if abs(f0 - dirs[0]) > R(35):                                             # turn to the way first, then go
            tp = _turn_for(f0, dirs[0], rng); ch = _Chain(tp['m'], range(tp['f1'], tp['m'].n - 10)); ch.key(0, pts[0], f0); ch.m.marks['go'] = tp['f0'] / FPS
            sh = ch.add(s, range(9, max(g, 12)), range(o0, o1), tag='start'); ch.key(g + sh, pts[0], dirs[0])
        else:
            ch = _Chain(s, range(o0, o1)); ch.key(0, pts[0], f0); ch.m.marks['go'] = g / FPS
            if g > 3: ch.key(g, pts[0], f0)
    k0 = ch.kf
    def fit(b, fb, fkey, dry=False):
        """piece b joined on so that D lies between the first key and b's frame fkey: straight on (a short dash), or
        with as much of the loop in between as the way needs; dry: only the cost of doing so"""
        da = dist_of(ch.m); db = dist_of(b); Dn = D / sf; opt = []
        if t_go is not None:
            ex1 = lambda i, j: WD * np.abs(np.log(np.maximum((da[i] - da[k0]) + (db[fkey] - db[j]), 0.02) / Dn)); opt.append((_link(ch.m, b, ch.out, fb, ex1)[3], 0))
        st = stream(max(Dn - (da[ch.out[0]] - da[k0]) - (db[fkey] - db[max(fb)]), 0.5)); m2, ia, ib, c2 = _link(ch.m, st, ch.out, rf)
        d2 = dist_of(m2); ex = lambda i, j: WD * np.abs(np.log(np.maximum((d2[i] - d2[k0]) + (db[fkey] - db[j]), 0.02) / Dn))
        opt.append((0.5 * c2 + _link(m2, b, range(ia + 12, m2.n - 10), fb, ex)[3], 1))
        if dry: return min(opt)[0]
        if min(opt)[1] == 0: return ch.add(b, fb, range(fkey, b.n - 10), ex1, tag='stop')
        ch.add(st, rf, range(12, st.n - 10), tag='run'); return ch.add(b, fb, range(fkey, b.n - 10), ex, tag='stop')
    if stop:
        fe = dirs[-1] if face_end is None else float(unwrap_near(face_end, dirs[-1])); cands = []
        if abs(fe - dirs[-1]) > R(25): raise ValueError('travel.run: stop facing the way run (turn afterwards with travel.turn)')
        for dS in RUN_STOPS:                                                      # the stop (either foot first) that needs the strides changed least
            for mir in (False, True):
                sp = _piece(dS, mir); fr = rest(sp); e0, e1 = (int(x * FPS) for x in dS['win']); cands.append((fit(sp, range(e0, e1), fr, dry=True) + 0.1 * rng.random(), len(cands), sp, fr, e0, e1))
        _, _, sp, fr, e0, e1 = min(cands)
        fr = fit(sp, range(e0, e1), fr) + fr; ch.m.marks['arrive'] = fr / FPS
        ch.m = ch.m.cut(0, min(ch.m.seconds, fr / FPS + after)); fend = fr
    else:
        dd = dist_of(ch.m)
        if dd[-10] - dd[k0] < D / sf + 0.3 * cyc_d: st = stream(D / sf - (dd[ch.out[0]] - dd[k0]) + 2 * cyc_d); ch.add(st, rf, range(12, st.n - 10), tag='run'); dd = dist_of(ch.m)
        fend = int(np.argmax(dd > dd[k0] + D / sf)) or ch.m.n - 11; ch.m.marks['arrive'] = fend / FPS; fe = dirs[-1]
    # ---- keys: every path point is passed at its share of the way, heading along the bend
    dd = dist_of(ch.m); acc = 0.0
    for i in range(1, len(pts) - 1):
        acc += lens[i - 1]; f = int(np.argmax(dd > dd[k0] + (dd[fend] - dd[k0]) * acc / D)); ch.key(f, pts[i], 0.5 * (dirs[i - 1] + dirs[i]), 'k%d' % i, straight=False)
    ch.key(fend, pts[-1], fe if stop else dirs[-1], straight=len(pts) == 2)
    if stop and ch.m.n - 1 > fend + 6: ch.key(ch.m.n - 1, pts[-1], fe)
    m = warp(ch.m, ch.keys); st_0 = m.stretch
    if st_0 and min(st_0) < 0.55: raise ValueError('travel.run: %.1f m is too short for a run (strides would shrink to %d %%): walk it (style=\'brisk\') or give 3 m or more' % (D * L, 100 * min(st_0)))
    m = _pad(m, back=max(0.0, after - (m.n - 1 - fend) / FPS), f_rest=fend) if stop else m.cut(0, fend / FPS)
    # ---- the runner: feet a little apart, a forward lean that comes and goes with the pace, a softer bounce
    mk = dict(m.marks); sp = speed_of(m, 10.0); kr = smooth(ss((sp - 1.2) / 1.2)[:, None], 10.0)[:, 0]
    m = posture(step_width(m, 0.05), lean=1.5 + (lean - 1.5) * kr, keep=0.3)
    b = min(0.95, max(0.5, 0.82 * (sf / 0.8) ** 0.7)) if bounce is None else float(bounce)
    z = m.pos['pelvis'][:, 2]; z0 = smooth(z[:, None], 0.6 * cyc_f)[:, 0]; m.pos['pelvis'][:, 2] = z0 + (z - z0) * (1.0 - (1.0 - b) * kr)
    sw = (who['swing'] if who else 0.85 + 0.25 * rng.random()) if swing is None else swing; m = elbows_back(arm_swing(arms_clear(arms_in(m)), 0.5 + 0.5 * sw), kr); m.marks = mk
    g = m.marks.get('go', 0.0)
    if t_go is not None:
        m = m.cut(max(0.0, g - t_go * tau)); g2 = m.marks.get('go', 0.0)
        if g2 < t_go * tau - 0.02: m = _pad(m, front=t_go * tau - g2, f_go=max(2, int(g2 * FPS)))
    if uneven: m = _uneven(m, rng, 0.02)
    m = m.speed(tau)
    if stop: m = catch_breath(m, m.marks['arrive'], deep=min(1.2, max(0.6, v / 2.7)))
    m.info = dict(log=ch.log, stop=bool(stop), stretch=st_0, speed=v, walk=wname, mirror=wmir, swing=sw, tau=tau, sf=sf, bounce=b, run=True, person=who); return m

FIST_ = {'index': (62, 88, 40), 'middle': (70, 92, 44), 'ring': (76, 94, 46), 'pinky': (80, 94, 46)}      # human.fist's fingers
class Run(Walk):
    """a Walk for a motion with running in it: while the body runs it rides at the height the runner had (a bent
    stance knee, both feet off the floor in between); Walk would pull it up until a leg is straight. Standing and
    walking parts are treated as in a Walk. .flights = [(second, second)] with both feet in the air."""
    def __init__(self, P, m, **kw):
        Walk.__init__(self, P, m, **kw); self.flights = [(a / FPS, b / FPS) for a, b in flights(m)]
        self.grip = 0.42 * smooth(ss((speed_of(m, 8.0) - 0.8) / 0.9)[:, None], 14.0)[:, 0]
    def pose(self, P, t, base=None, eyes=True, hands=True, tense=None):
        k = float(np.interp(min(max(t, 0.0), self.seconds) * FPS, np.arange(self.n), self.grip)) if hands else 0.0
        if k <= 0.0: return Walk.pose(self, P, t, base, eyes, hands, tense)
        import human                                         # a runner's hands are half closed, not flat
        A, H = human.RELAX, act.HANG; half = lambda c: {f: tuple(x + (y - x) * k for x, y in zip(c[f], FIST_[f])) for f in c}
        try: human.RELAX = dict(A, curl=half(A['curl'])); act.HANG = dict(H, curl=half(H['curl'])); Walk.pose(self, P, t, base, eyes, hands, tense)
        finally: human.RELAX = A; act.HANG = H
    def _legs(self, reach):
        G = self.g; n = self.n; raw = self.pel.copy(); self._swing_feet(); Walk._legs(self, reach)
        k = smooth(ss((speed_of(self.m, 8.0) - 1.0) / 0.9)[:, None], 8.0)[:, 0]; pel = self.pel.copy(); pel[:, 2] += (raw[:, 2] - pel[:, 2]) * k
        need = np.zeros(n); pq = self.m.q['pelvis']; hk = min(1.0, max(0.6, 0.45 + 0.6 * getattr(self.m, 'info', {}).get('sf', 1.0)))      # short strides (a slow jog): the heels come up less behind
        for s in SIDES:
            z = self.ank[s][:, 2]; zl = smooth(np.minimum(z, G.ank[s][2] + 0.10)[:, None], 2.0)[:, 0]; self.ank[s][:, 2] = np.where(z > zl, zl + (z - zl) * (1.0 - (1.0 - hk) * k), z)
            # a foot in the air that our (shorter) leg cannot reach comes to the leg; the body is not pulled down to it
            hip = pel + act.qrot(pq, G.hipoff[s]); v = self.ank[s] - hip; ll = G.thigh[s] + G.calf[s]; d = np.linalg.norm(v, axis=1) / ll; air = np.full(n, 99.0)
            for t0, t1, _, _ in self.prints[s]: i0, i1 = int(t0 * FPS + .5), int(t1 * FPS + .5); air = np.minimum(air, np.where(np.arange(n) < i0, i0 - np.arange(n), np.where(np.arange(n) >= i1, np.arange(n) - i1 + 1, 0)))
            d2 = np.where(d > 0.93, 0.93 + 0.05 * np.tanh((d - 0.93) / 0.05), d); wa = np.clip(air / 5.0, 0, 1) * k
            self.ank[s] = hip + v * (1.0 + wa * (d2 / np.maximum(d, 1e-6) - 1.0))[:, None]
            v = hip - self.ank[s]; lim = reach * ll
            hor = np.minimum(np.linalg.norm(v[:, :2], axis=1), lim * 0.999); need = np.maximum(need, v[:, 2] - np.sqrt(lim * lim - hor * hor))
        if need.max() > 0:
            w = 5; pad = np.pad(need, w, 'edge'); pel[:, 2] -= smooth(np.max(np.stack([pad[i:i + n] for i in range(2 * w + 1)]), 0)[:, None], 2.5)[:, 0]
        self.drop_run = float(need.max()); self.pel = pel
        for s in SIDES:                                      # a foot in the air stays out of the floor (its pitch and place were changed above)
            a = self.ank[s]; q = self.fq[s]; pts = [a + act.qrot(q, G.heel[s]), a + act.qrot(q, G.ball[s])]; pts.append(pts[1] + act.qrot(self.bq[s], G.toe[s] - G.ball[s]))
            low = np.min([p[:, 2] for p in pts], 0) - (0.0 if self.ground is None else np.array([self._gz(x[0], x[1]) for x in a])); on = np.zeros(n, bool)
            for t0, t1, _, _ in self.prints[s]: on[int(t0 * FPS + .5):int(t1 * FPS + .5)] = True
            a[:, 2] += smooth(np.where(on, 0.0, np.maximum(0.004 - low, 0.0))[:, None], 1.0)[:, 0] * 1.15

    def _swing_feet(self, down=76.0, up=40.0):
        """a runner's heel comes up behind until the sole faces the sky; our ankle (and the knee, which act.apply aims
        over the toes) cannot follow a foot that points straight down or further: in the air the foot points at most
        <down> degrees down, its toes straight"""
        n = self.n; Y = (0.0, 1.0, 0.0); kr = smooth(ss((speed_of(self.m, 8.0) - 1.0) / 0.9)[:, None], 8.0)[:, 0]
        for s in SIDES:
            q = self.fq[s]; b = self.bq[s]; on = np.zeros(n, bool); yw = np.zeros(n)
            for t0, t1, p, y in self.prints[s]: i0, i1 = int(t0 * FPS + .5), int(t1 * FPS + .5); on[i0:i1] = True; yw[i0:i1] = y
            idx = np.flatnonzero(on)
            if len(idx) == 0 or on.all(): continue
            yw = np.interp(np.arange(n), idx, np.unwrap(yw[idx])); f = act.qrot(q, np.array([1.0, 0, 0])); e = np.arctan2(-f[:, 2], f[:, 0] * np.cos(yw) + f[:, 1] * np.sin(yw))
            pad = np.pad(e, 4, 'edge'); e2 = smooth(np.median(np.stack([pad[i:i + n] for i in range(9)]), 0)[:, None], 1.5)[:, 0]      # (the capture's foot flips for a few frames in mid swing)
            gap = np.minimum.reduce([np.abs(np.arange(n) - i) for i in idx[np.r_[True, np.diff(idx) > 1] | np.r_[np.diff(idx) > 1, True]]])
            w = np.maximum(ss((np.abs(e) - R(40.0)) / R(22.0)), np.clip(gap / 4.0, 0, 1) * kr) * (~on); e = e + (e2 - e) * np.clip(gap / 4.0, 0, 1) * kr
            ec = np.clip(e, -R(up), R(down)); ec = ec + (smooth(ec[:, None], 2.5)[:, 0] - ec) * np.clip(gap / 4.0, 0, 1) * kr; new = act.qmul(act.qyaw(yw), act.qaxis(Y, ec))
            q2 = act.qfix(act.qnlerp(q, new, w)); rel = act.qmul(act.qinv(q), b); rel = rel * np.where(rel[:, :1] < 0, -1.0, 1.0)      # the toes: their own bend, at most 30 degrees in the air
            a = 2 * np.arccos(np.clip(rel[:, 0], -1, 1)); air = np.clip(gap / 6.0, 0, 1) * (~on)
            kk = np.where(a > R(30.0), R(30.0) / np.maximum(a, 1e-6), 1.0); rel = act.qnlerp(rel, act.qnlerp(np.broadcast_to(np.array([1.0, 0, 0, 0]), rel.shape), rel, kk), air)
            self.fq[s] = q2; self.bq[s] = act.qfix(act.qnlerp(act.qmul(q2, rel), q2, w))

def run(P, path, face_end=None, face_start=None, t_go=0.4, stop=True, speed=None, seed=0, after=0.8, uneven=True,
        person=None, swing=None, lean=9.5, bounce=None, **perf):
    """jog the figure along path [(x, y), ...] (metres): somebody running for the bus, not a sprint. The same as
    go(P, path, style='run', ...); returns a Run (a Walk) to pose at any second.

        w = travel.run(P, [(-9, 0), (0, 0)], t_go=0.6, speed=2.8, seed=2); w.pose(P, t); act.Gaze([(0.0, door)]).pose(P, t)

    Stands t_go seconds (None: already running at the first point), breaks into a jog, runs the path (bends up to 40
    degrees per point are steered; no corners), slows over a few steps and stands on the last point for `after`
    seconds (stop=False: still running there). speed: m/s for an adult (None: 2.6-3.1 by seed; 2.0-2.3 = a slow jog,
    over 3.3 the strides get long); a short-legged figure runs slower with quicker steps. lean: degrees the chest leans
    forward while running. bounce: share of the actor's up and down kept (None: by stride). marks: 'go', 'arrive'."""
    if person is True: person = P['root'].name
    return Run(P, run_plan(_leg(P), path, face_end, face_start, t_go, stop, speed, seed, after, uneven, person, swing, lean, bounce), **perf)

def turn_plan(L, xy, face0, face1, t_go=0.3, after=0.8, seed=0):
    rng = random.Random(1000003 * (seed + 1) + 29); tp = _turn_for(face0, float(unwrap_near(face1, face0)), rng); m = tp['m']
    c = np.array(xy[:2], float) / L; f1 = float(unwrap_near(face1, face0))
    m = warp(m, [(0, c, face0), (tp['f0'], c, face0), (tp['f1'], c, f1), (m.n - 1, c, f1)]); m.marks = {'go': tp['f0'] / FPS, 'turned': tp['f1'] / FPS}; m = turn_feet(m, tp['f0'], tp['f1'])
    tau = math.sqrt(REF_LEG / L) ** 0.5
    m = m.cut(max(0.0, m.marks['go'] - t_go)); g = m.marks['go']
    if g < t_go - 0.02: m = _pad(m, front=t_go - g, f_go=max(2, int(g * FPS)))
    fr = int(m.marks['turned'] * FPS); m = _pad(m.cut(0, min(m.seconds, fr / FPS + after)), back=max(0.0, after - (m.n - 1 - fr) / FPS), f_rest=fr)
    m = lead_turn(m, L); m = m.speed(tau); m.info = dict(ang=tp['ang']); return m

def turn(P, xy, face0, face1, t_go=0.3, after=0.8, seed=0, ground=None, **perf):
    """turn on the spot at xy (metres) from facing face0 to face1 (radians): a captured turn with its steps, bent to the
    angle. Returns a Walk; marks 'go' (starts to turn) and 'turned'.

        w = travel.turn(P, (0, 0), 0.0, math.radians(52)); w.pose(P, t)"""
    return Walk(P, turn_plan(_leg(P), xy, face0, face1, t_go, after, seed), ground=ground, **perf)

# ---------------------------------------------------------------- eyes and a hand on steps
def look_steps(w, ground, ahead=1.6, head=0.55, keys=()):
    """where a walker looks on steps: down at the treads a little ahead for the first step(s), up and ahead in between
    (a stair of 4+ steps), down again for the last two, then up. Returns an act.Gaze (pose it last); keys = more
    (second, target) pairs of your own.

        gz = travel.look_steps(w, ground); ...; w.pose(P, t); gz.pose(P, t)"""
    def down(t):
        x, y, h = w.at(t); px, py = x + ahead * math.cos(h), y + ahead * math.sin(h); return (px, py, ground(px, py) + 0.05)
    ks = [(0.0, None)]; mk = w.marks; n = max([int(k[4:]) for k in mk if k.startswith('step')] or [0])
    if 'step0' in mk:
        ks.append((max(0.05, mk['step0'] - 1.0), down))
        if n >= 4: ks += [(mk['step1'] + 0.15, None), (mk['step%d' % (n - 2)] - 0.1, down), (mk['step%d' % n] - 0.3, None)]
        else: ks.append((mk['step%d' % max(0, n - 1)] + 0.05, None))
    return act.Gaze(ks + list(keys), head=head)

class Climb:
    """a small child at a step that is high for it (go() climbs it by itself: knee up in front of the step, body pushed
    up, slower): the hand on the side of the first foot pushes on that thigh while the body comes up. Pose it after
    the walk; .on = False if this walk has no such step.

        w = travel.go(kid, path, ground=g); push = travel.Climb(kid, w); ...; w.pose(kid, t); push.pose(kid, t)"""
    def __init__(self, P, w):
        ev = sorted((g0, s) for s in SIDES for g0, kind in getattr(w, '_down', {}).get(s, {}).items() if kind == 'climb'); self.on = bool(ev)
        if not ev: return
        g0, self.side = ev[0]; g1 = min(int(p[0] * FPS + .5) for p in w.prints[self.side] if int(p[0] * FPS + .5) > g0); self.a = g1 / FPS + 0.27; self.b = g1 / FPS + 0.72
    def pose(self, P, t, k=1.0):
        if not self.on: return
        k = k * _fade(t, self.a, self.b, 0.36, 0.5, soft=True)
        if k <= 0.0: return
        import human
        from mathutils import Vector
        W = human._body_mw(P); M = P['_legM']; th, kn = W @ M['thigh_' + self.side].translation, W @ M['calf_' + self.side].translation; x = (kn - th).normalized()
        up = Vector((0, 0, 1)); up = (up - x * up.dot(x)); up = up.normalized() if up.length > 0.2 else (W.to_3x3() @ Vector((1, 0, 0)))
        _hand_to(P, self.side, tuple(th.lerp(kn, 0.62) + up * 0.085 * (P['leg'] / 0.9)), tuple(x), tuple(-up), k, curl=0.25, free=(tuple(up), 40.0))

def _hand_to(P, s, pt, y, z, k, curl=0.4, free=None, kf=None, elbow=(-0.30, 0.22, -0.40)):
    """<s> hand to the world point pt: fingers along y, palm looking along z (world), k = 0..1 of the way from what the
    arm was doing"""
    import human
    from mathutils import Vector
    if k <= 0.0: return
    sg = 1.0 if s == 'l' else -1.0; W = human._body_mw(P); iW = W.inverted(); R3 = iW.to_3x3()
    def put():
        h = iW @ Vector(pt); r3 = human._frame((R3 @ Vector(y)).normalized(), (R3 @ Vector(z)).normalized()); sh = Vector(P['_M']['upperarm_' + s].translation)
        wrist = h - r3 @ Vector((0.0, 0.075, 0.0)) * (P['leg'] / 0.9) - r3.col[2] * 0.03
        fr = None if free is None else (tuple(R3 @ Vector(free[0])), tuple(h), free[1])
        human._arm_to(P, s, wrist, r3, sh + Vector((elbow[0], sg * elbow[1], elbow[2])), free=fr); human.fist(P, s, curl)
    act.blend_to(P, s, put, k, kf)

def _in_space(P, space, pts=(), dirs=()):
    """points and directions given in `space` (act.space_of: by default the figure's parent, a bus) -> world tuples"""
    from mathutils import Vector
    o = act.space_of(P, space)
    if o is None: return [tuple(p) for p in pts], [tuple(d) for d in dirs]
    M = o.matrix_world; M3 = M.to_3x3()
    return [tuple(M @ Vector(tuple(p))) for p in pts], [tuple(M3 @ Vector(tuple(d))) for d in dirs]

def _fade(t, a, b, t_in=0.55, t_out=0.5, soft=False):
    f = (lambda u: float(ss(min(1.0, max(0.0, u))))) if soft else act.bell
    return f((t - (a - t_in)) / t_in) * (1.0 - f((t - b) / t_out))

class Rail:
    """a hand that rests lightly on a handrail while the walker passes it and slides along: line = the rail's top as
    points [(x, y, z), ...] (metres, world; for a figure parented to a bus: the bus's own, see act.to_world), side = the
    hand next to it. lead = metres the hand goes ahead of the shoulder (None: 0.27 down, 0.10 up). base / floor_z: only if the walk gets its base per call (w.pose(P, t, base=...)); else the walk's own.

        rail = travel.Rail(P, w, 'r', [(0.7, -0.45, 0.9), (2.2, -0.45, 1.75)]); ...; w.pose(P, t); rail.pose(P, t)"""
    def __init__(self, P, w, side, line, lead=None, space=None, base=None, floor_z=None):
        self.side = side; sg = 1.0 if side == 'l' else -1.0; r = P['rest']; sy = abs(r['upperarm_' + side].y); n = w.n; self.n = n; self.space = space
        B = np.array(act.floor_base(base, floor_z) if (base is not None or floor_z) else act.base_of(w))      # where the walk is posed: the line is NOT moved by it (act.floor_base)
        pts = np.array(line, float); down = pts[0, 2] > pts[-1, 2] + 0.05
        if (pts[-1, :2] - pts[0, :2]) @ (w.pel[-1, :2] - w.pel[0, :2]) < 0: down = pts[-1, 2] > pts[0, 2] + 0.05
        self.down = down; lead = (0.27 if down else 0.10) if lead is None else lead                   # going down the hand is laid on the rail ahead of the body, the elbow in front of the back
        seg = np.diff(pts, axis=0); sl = np.linalg.norm(seg[:, :2], axis=1); cum = np.concatenate([[0.0], np.cumsum(sl)])
        c, s_ = np.cos(w.head), np.sin(w.head); pel = smooth(w.pel[:, :2], 4.0) + B[:2]
        q = pel + np.stack([c * lead - s_ * sg * sy, s_ * lead + c * sg * sy], 1)                # a little ahead of the shoulder
        u = np.zeros(n); self.pt = np.zeros((n, 3)); self.dir = np.zeros((n, 3))
        for i in range(n):
            best = None
            for j in range(len(seg)):
                x = float(np.dot(q[i] - pts[j, :2], seg[j, :2]) / max(sl[j] ** 2, 1e-9)); xc = min(1.0, max(0.0, x)); d = float(np.linalg.norm(pts[j, :2] + seg[j, :2] * xc - q[i]))
                if best is None or d < best[0]: best = (d, j, xc, x)
            d, j, xc, x = best; u[i] = cum[j] + x * sl[j]; self.pt[i] = pts[j] + seg[j] * xc; self.dir[i] = seg[j] / np.linalg.norm(seg[j])
        on = (u > 0.0) & (u < cum[-1]); idx = np.flatnonzero(on); self.a, self.b = ((idx[0] / FPS, idx[-1] / FPS) if len(idx) > 6 else (1e9, 1e9))
        if np.dot(self.dir[idx[0]] if len(idx) else self.dir[0], [c[0], s_[0], 0.0]) < 0: self.dir = -self.dir
        self.pt = smooth(self.pt, 2.0); self.dir = act._n(smooth(self.dir, 3.0))
    def pose(self, P, t, k=1.0):
        k = k * _fade(t, self.a, self.b)
        if k <= 0.0: return
        x = min(max(t * FPS, 0.0), self.n - 1.0); i = min(int(x), self.n - 2); f = x - i
        p = self.pt[i] * (1 - f) + self.pt[i + 1] * f; y = self.dir[i]; sg = 1.0 if self.side == 'l' else -1.0
        z = np.array([0.0, 0.0, -1.0]) - sg * 0.8 * np.cross([0.0, 0.0, 1.0], y); z = z - y * float(z @ y)                    # the palm looks down and a little in: a hand laid on the rail, not clamped round it
        (p,), (y, z) = _in_space(P, self.space, [p], [y, z])                                                                  # under a moving parent (a bus): the line is the bus's own
        _hand_to(P, self.side, tuple(p), tuple(y), tuple(z), k, curl=0.33, kf=_fade(t, self.a + 0.4, self.b - 0.45, 0.95, 0.9, soft=True), **(dict(elbow=(-0.10, 0.26, -0.55)) if self.down else {}))
        P.setdefault('_pin', {})[self.side] = float(k)

class Pole:
    """a hand that takes an upright pole (a bus door's) while the walker passes it and lets go again: xy = where the
    pole stands, z = the height taken (default: about shoulder height over the higher of the two floors), side = the hand
    next to it. The hand stays on its spot of the pole; the body moves past. when = (first, last second on the pole), palm =
    (x, y) the way the palm looks: only if the figure bends while passing (a child pulling itself up a step), which the
    hand's own guess, made for an upright walker, does not see.

        pole = travel.Pole(P, w, 'l', (1.04, 0.62)); ...; w.pose(P, t); pole.pose(P, t)"""
    def __init__(self, P, w, side, xy, z=None, radius=0.02, space=None, base=None, floor_z=None, when=None, palm=None):
        self.side = side; sg = 1.0 if side == 'l' else -1.0; r = P['rest']; sh = r['upperarm_' + side]; n = w.n; self.space = space
        B = np.array(act.floor_base(base, floor_z) if (base is not None or floor_z) else act.base_of(w))
        La = (r['lowerarm_' + side] - sh).length + (r['hand_' + side] - r['lowerarm_' + side]).length
        c, s_ = np.cos(w.head), np.sin(w.head); pel = smooth(w.pel[:, :2], 4.0) + B[:2]; q = pel + np.stack([-s_ * sg * abs(sh.y), c * sg * abs(sh.y)], 1)
        v = np.array(xy[:2], float) - q; d = np.linalg.norm(v, axis=1); fwd = v[:, 0] * c + v[:, 1] * s_
        hipz = w.pel[:, 2] + B[2]; shz = hipz + (sh.z - 0.5 * (r['thigh_l'].z + r['thigh_r'].z))
        self.z = float(max(shz.min(), shz.max() - 0.25 * sh.z) - 0.12 * sh.z) if z is None else z
        on = (np.sqrt(d * d + (shz - self.z) ** 2) < 0.86 * La) & (fwd > -0.06); idx = np.flatnonzero(on)
        self.a, self.b = (idx[0] / FPS, idx[-1] / FPS) if len(idx) > 4 else (1e9, 1e9); self.xy = (float(xy[0]), float(xy[1])); self.rad = radius
        i = idx[len(idx) // 2] if len(idx) else 0; self.palm = act._n(np.array([v[i, 0], v[i, 1], 0.0])[None])[0]          # the palm looks at the pole from where the body passes
        if when is not None: self.a, self.b = float(when[0]), float(when[1])
        if palm is not None: self.palm = act._n(np.array([palm[0], palm[1], 0.0], float)[None])[0]
        self.off = 0.07 if radius < 0.03 else 0.12
    def pose(self, P, t, k=1.0):
        k = k * _fade(t, self.a, self.b, 0.5, 0.45)
        if k <= 0.0: return
        sg = 1.0 if self.side == 'l' else -1.0; a = -sg * R(30); c, s_ = math.cos(a), math.sin(a); d = self.palm
        z = np.array([c * d[0] - s_ * d[1], s_ * d[0] + c * d[1], 0.0]); up = np.array([0.0, 0.0, -sg]); y = np.cross(z, up)        # thumb up, the palm looks inward: the hand comes past the pole's outer side
        p = np.array([self.xy[0], self.xy[1], self.z]) - z * (self.rad - 0.006 + self.off * float(ss((t - self.b + 0.05) / 0.25)))      # letting go, it comes off the pole before it goes with the body
        (p,), (y, z, ax) = _in_space(P, self.space, [p], [y, z, (0.0, 0.0, 1.0)])
        _hand_to(P, self.side, tuple(p), tuple(y), tuple(z), k, curl=0.5, free=(ax, 30.0), kf=_fade(t, self.a + 0.5, self.b - 0.55, 1.0, 0.95, soft=True))
        P.setdefault('_pin', {})[self.side] = float(ss((k - 0.75) / 0.25))            # (letting go, clear.py may lead the hand round the pole)

# ---------------------------------------------------------------- a pulled two-wheeled cabin case
def _between(a, b): return math.acos(max(-1.0, min(1.0, a.dot(b))))

class Suitcase:
    """a cabin case on two wheels pulled behind a Walk: the hand holds the handle, the wheels follow their own track
    (a trailer: they cut corners and never slide sideways), the case tilts over to be pulled and stands up again when
    the walker stands. Everything is worked out once from the walk, so any frame can be posed in any order.

        w = travel.go(P, path); case = travel.Suitcase(P, w, side='r')
        def pose(t): w.pose(P, t); case.pose(P, t); gaze.pose(P, t)

    size = (width, height, depth) of the body, handle = how far the handle is pulled out, obj = your own model (origin
    on the floor between the wheels, +z up the case, the handle on its +x face) instead of the plain built one.
    handle=None: pulled out so far that the case leans <tilt> degrees and trails behind a straight arm that slants <slant>
    degrees back and down (the wheels 0.6-0.7 m behind her); the hand takes the handle in <grab> seconds before the first
    step (.t_grab; .look() = a Gaze with the glance down at it); let_go=False keeps the hand on the handle while the case stands.
    .objs = the objects (for motion_score props / hiding). park = how far behind the hip the handle of the standing case is."""
    def __init__(self, P, w, side='r', size=(0.36, 0.55, 0.23), handle=None, wheel=0.035, color='#2f5d8a', obj=None, name='case', tilt=30.0, let_go=True,
                 space=None, base=None, floor_z=None, slant=28.0, grab=0.55, park=0.38):
        L = _leg(P); k = L / REF_LEG; sg = 1.0 if side == 'l' else -1.0; self.side = side; self.r = wheel; self.w = w; self.space = space
        self.base = act.floor_base(base, floor_z) if (base is not None or floor_z) else None            # None: the walk's own base (act.base_of), every frame
        r = P['rest']; sh = r['upperarm_' + side]; La = (r['lowerarm_' + side] - sh).length + (r['hand_' + side] - r['lowerarm_' + side]).length; hk = 0.085 * k
        if handle is None: handle = min(0.62, max(0.12, (sh.z - 0.035 * k - (0.95 * La + hk) * math.cos(R(slant)) - wheel) / math.cos(R(tilt)) - size[1] + 0.02))      # pulled out so far that the case trails behind a straight arm that slants <slant> degrees back
        self.len = size[1] + handle - 0.02; self.handle = handle
        n = w.n; pel = smooth(w.pel[:, :2], 9.0); hd = smooth(w.head[:, None], 9.0)[:, 0]
        v = np.linalg.norm(np.gradient(pel, axis=0), axis=1) * FPS
        mv = np.clip((v - 0.12) / 0.3, 0, 1); i0, i1 = int(w.marks.get('go', 0.0) * FPS) + 20, int(w.marks.get('arrive', 0.0) * FPS) - 40
        if i1 > i0: mv[i0:i1] = 1.0                                                                      # slower in a corner is not parking
        mv = ss(np.clip(smooth(mv[:, None], 16.0)[:, 0], 0, 1))                                             # 1 = being pulled, 0 = parked
        # pulled: the arm hangs nearly straight, a little back; the case leans <tilt> degrees (less if the arm is too short for that)
        sz = sh.z - 0.035 * k; D = 0.95 * La + hk; hz = wheel + self.len * math.cos(R(tilt)); hz = max(hz, sz - D * math.cos(R(8)))
        th0 = math.acos(min(1.0, (hz - wheel) / self.len)); th = th0 * mv; dz = max(sz - hz, D * math.cos(R(32))); back = math.sqrt(max(D * D - dz * dz, 0.0))
        # standing up: the case rolls on a little until its handle is just behind the hip (<park> metres), the elbow bends, the hand turns over the bar
        t_go = w.marks.get('go'); first = 0.0 if t_go is None or t_go <= grab + 0.25 else 1.0 - ss(np.clip((np.arange(n) / FPS - t_go) / 0.9, 0, 1))      # before she goes it stands a hand further back: she turns and leans to it on a long arm
        pk = 1 - mv; dy = 0.07 * k * pk; dz = sz - (wheel + self.len * np.cos(th)); Dk = D * (1 - 0.02 * pk); bx = sh.x - 0.01 * k - np.minimum(back * mv + (park + 0.14 * first) * k * pk, np.sqrt(np.maximum(Dk ** 2 - dz ** 2 - dy ** 2, (0.12 * k) ** 2)) + 0.07 * k * first)
        by = sg * (abs(sh.y) + 0.035 * k + dy); c, s = np.cos(hd), np.sin(hd); self.mv = mv
        G = pel + np.stack([c * bx - s * by, s * bx + c * by], 1); d = self.len * np.sin(th)
        u = np.zeros((n, 2)); u[0] = (-c[0], -s[0]); A = np.zeros((n, 2)); A[0] = G[0] + d[0] * u[0]
        for i in range(1, n):
            x = A[i - 1] - G[i]; ln = np.linalg.norm(x); tr = x / ln if ln > 0.05 else u[i - 1]; kk = float(ss(min(1.0, d[i] / 0.30)))
            u[i] = act._n((tr * kk + np.array([-c[i], -s[i]]) * (1 - kk))[None])[0]          # upright: square behind the hand; leaning: its own track
            A[i] = G[i] + d[i] * u[i]
        gz = np.array([w._gz(a[0], a[1]) for a in A]) if w.ground is not None else np.zeros(n)
        if w.ground is not None: gz = smooth(gz[:, None], 4.0)[:, 0]
        self.A = np.concatenate([A, gz[:, None]], 1); self.H = np.concatenate([G, (gz + wheel + self.len * np.cos(th))[:, None]], 1); self.u = u; self.n = n
        self.let_go = let_go
        # the hand: takes the handle before the first step (a reach of <grab> seconds, the fingers close at its end), lets go when the case is parked
        go = w.marks.get('go'); tt = np.arange(n) / FPS; self.t_grab = self.t_let = None; end = np.flatnonzero(mv > 0.04); tp = (end[-1] + 1) / FPS if len(end) else 0.0
        if let_go and tp + 0.95 < w.seconds:                                                             # it stands: a moment later the fingers open, then the arm goes back to hanging
            self.t_let = tp + 0.12; self.hold = np.array([1.0 - float(act.bell((t - self.t_let - 0.08) / 0.75)) for t in tt]); self.kf = 1.0 - ss(np.clip((tt - self.t_let) / 0.7, 0, 1))
        else: self.hold = np.ones(n); self.kf = np.ones(n)                                               # (no time left for that: the hand stays on the handle)
        if go is not None and go > grab + 0.25:
            self.t_grab = go - 0.15; a0 = self.t_grab - grab; first = tt < go + 1.0
            self.hold = np.where(first, np.array([float(act.bell((t - a0) / grab)) for t in tt]), self.hold); self.kf = np.where(first, ss(np.clip((tt - (self.t_grab - 0.38)) / 0.62, 0, 1)), self.kf)
        self._body(w, sg, tt, go)
        self.objs = [obj] if obj is not None else self._build(P, size, handle + wheel, wheel, color, name); self.root = self.objs[0]      # (+ wheel: .len is counted from the axle, the model from the floor)
        self.bar = (-0.02, 0.0, self.len + wheel) if obj is None else None                                  # where the bar really is on the case: the fingers go round that

    def _body(self, w, sg, tt, go):
        """what the trunk and the arm do about the case, put into the walk itself (once per walk): she turns and leans to
        the handle while she takes it, and the arm that lets go sinks to the side"""
        if getattr(w, '_cased', False): return
        w._cased = True; m = w.m; mk = dict(m.marks)
        if self.t_grab is not None:
            a = self.t_grab; r = ss((tt - a + 0.72) / 0.62) * (1.0 - ss((tt - go - 0.10) / 0.75))
            m = m.add_turn('chest', (0, 0, 1), sg * 17.0 * r).add_turn('chest', (1, 0, 0), -sg * 9.0 * r).add_turn('chest', (0, 1, 0), 5.0 * r).add_turn('head', (1, 0, 0), sg * 5.0 * r)
        if self.t_let is not None: m = arms_rest(m, {self.side: ss((tt - self.t_let + 0.5) / 0.4), 'r' if self.side == 'l' else 'l': ss((tt - self.t_let + 0.3) / 0.9)})
        m.marks = mk; w.m = m
    def look(self, keys=(), head=0.4):
        """an act.Gaze for the walker: a glance down at the handle while the hand takes it, then where she goes (keys =
        more (second, target) pairs of your own). Pose it last."""
        ks = [(0.0, None)]
        if self.t_grab is not None:
            from mathutils import Vector
            B = lambda: Vector(self.base if self.base is not None else act.base_of(self.w)); ks += [(max(0.02, self.t_grab - 0.75), lambda t: tuple(self.at(t)[1] + B())), (self.t_grab - 0.08, None)]
        return act.Gaze(ks + list(keys), head=head)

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

    def pose(self, P, t, hold=1.0, base=None):
        """put the case where it is at second t and the hand on its handle (call after the walk's pose; hold 0..1 lets
        the hand go). base: default the walk's own (or the one given when it was built). Under a figure parented to a
        moving bus the case rides in the bus's own space too."""
        import bpy, human
        from mathutils import Vector, Matrix
        A, H, R3 = self.at(t); H = A + R3 @ Vector(self.bar) if self.bar else H; B = Vector(base if base is not None else (self.base if self.base is not None else act.base_of(self.w)))
        o = act.space_of(P, self.space)
        if o is None: self.root.location = A + B; self.root.rotation_euler = R3.to_euler()
        else:                                                                                        # the walk's own space is the parent's: the case and the handle go there with it
            S = o.matrix_world; self.root.matrix_world = S @ (Matrix.Translation(A + B) @ R3.to_4x4()); H = S @ (H + B) - B; R3 = S.to_3x3().normalized() @ R3
        if hold <= 0.0: return
        s = self.side; sg = 1.0 if s == 'l' else -1.0; bpy.context.view_layer.update(); iW = human._body_mw(P).inverted(); W0 = human._body_mw(P)
        x = np.arange(self.n) / FPS; hd = float(np.interp(t, x, self.hold)); kf = float(np.interp(t, x, self.kf)); pk = 1.0 - float(np.interp(t, x, self.mv))
        gr = 0.0 if self.t_grab is None else 1.0 - float(ss((t - self.t_grab - 0.9) / 0.6))      # taking it: the hand in line with a long arm, the elbow low
        def put():
            h = iW @ (H + B); bar = (iW.to_3x3() @ R3.col[1]).normalized(); bar = bar if bar.y > 0 else -bar; sh = Vector(P['_M']['upperarm_' + s].translation if '_M' in P else P['rest']['upperarm_' + s])
            y = ((h - sh).normalized() * (1.0 - pk) + (Vector((-0.35, 0.0, -0.94)).lerp((h - sh).normalized(), 0.5 * gr)) * pk).normalized(); y = (y - bar * y.dot(bar)).normalized(); up = Vector((0, 0, 1)); fw = bar.cross(up).normalized()      # pulling: the hand in line with the arm, the palm on the back of the handle; standing: the hand hangs over the bar, the palm back and down
            z = -(y.cross(bar)).normalized(); r3 = human._frame(y, z); wrist = h - r3 @ Vector((0.0, 0.085, 0.0)) * (P['leg'] / 0.9) - z * 0.028
            human._arm_to(P, s, wrist, r3, Vector(sh) + Vector((-0.50, sg * 0.15, 0.10)).lerp(Vector((-0.30, sg * 0.40, -0.35)).lerp(Vector((-0.30, sg * 0.33, -0.42)), gr), pk), free=(tuple(y), tuple(h), 28.0)); human.fist(P, s, 0.92)
        act.blend_to(P, s, put, hold * hd, kf=hold * kf, lift=-0.07 * P['leg'] / 0.9)                  # (the hand swings back under the shoulder on a long arm, not over the top)
