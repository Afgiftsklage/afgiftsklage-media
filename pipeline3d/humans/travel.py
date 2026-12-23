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
    travel.look_steps(w, ground) / travel.Rail(P, w, 'r', line) / travel.Pole(P, w, 'l', xy)   # eyes and a hand on steps, at a bus door
    travel.go(P, path, person='Mette')                                         # this person's own gait: see person()
    travel.Climb(kid, w)                                                       # a small child's hand pushing on the thigh at a high step
Every walk is tidied by step_width() (no feet on one line), calm() (hip sway, pelvis roll, chest turn, arm swing inside
what people do), posture() (one lean for all the pieces) and arms_in() (arms by the side). Down a step the foot reaches
with the toes and the heel follows; a step over half the figure's leg length is climbed (knee up, slower).

seed picks the takes (other actors), mirrored or not, the speed (1.15-1.4 m/s unless speed= is given), how much the
arms swing and small timing changes, so two walkers are never copies. A short-legged figure steps faster (cadence goes
with 1 / sqrt(leg length), speed with sqrt(leg length)), so a child beside an adult takes more, shorter steps.
style: 'plain' | 'brisk' | 'slow' (which walk is looped) + optional ' smooth' (rounded corners instead of sharp ones).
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
    m = m.calm_head(); m.name = name; return m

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

def step_width(m, width=0.095):
    """nobody walks on a line: every walking footprint stands at least width / 2 (leg lengths; 0.095 = 8.5 cm for an
    adult) to its own side of the body's path. Corners and standing feet are left alone."""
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
    return m

def posture(m, lean=2.0, keep=0.2):
    """one person, one posture: the pieces of a walk come from different actors, some stooped, some tipped to a side.
    The slow part of the chest's lean is brought to <lean> degrees forward and upright sideways (keep = the share of
    an actor's own lean that stays: into a start, out of a stop)"""
    mk = dict(m.marks); st = getattr(m, 'stretch', None); hz = act.qinv(act.qyaw(m.heading())); up = act.qrot(act.qmul(hz, m.q['spine_03']), np.array([0, 0, 1.0]))
    fw = smooth(np.degrees(np.arcsin(np.clip(up[:, 0], -1, 1)))[:, None], 40.0)[:, 0]; sd = smooth(np.degrees(np.arcsin(np.clip(up[:, 1], -1, 1)))[:, None], 40.0)[:, 0]
    m = m.add_turn('chest', (0, 1, 0), -(1.0 - keep) * (fw - lean)).add_turn('chest', (1, 0, 0), 0.9 * sd); m.marks = mk; m.stretch = st; return m

def calm(m, sway=0.055, roll=10.0, twist=12.0, arm=34.0, low=20.0):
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
        d = act.qrot(iz, m.d['upperarm_' + s]); a = np.degrees(np.arctan2(d[:, 0], -d[:, 2]))
        if rg(a) > arm or rg(a) < low:
            k = arm / rg(a) if rg(a) > arm else min(1.8, low / max(rg(a), 1.0))
            for b in ('upperarm_', 'lowerarm_', 'hand_'):
                d = act.qrot(iz, m.d[b + s]); mid = act._n(smooth(d, 40.0)); m.d[b + s] = act.qrot(hz, act._n(mid + (d - mid) * k))
    for s in SIDES:                                     # a take without shoulder girdle data: the shoulder goes a little forward and back with its arm
        b = 'clavicle_' + s
        if b not in m.q or float(np.degrees(np.unwrap(act.yaw_of(act.qmul(act.qinv(m.q['spine_03']), m.q[b])))[wk].std())) > 0.6: continue
        d = act.qrot(iz, m.d['upperarm_' + s]); a = np.degrees(np.arctan2(d[:, 0], -d[:, 2])); a = smooth((a - smooth(a[:, None], 40.0)[:, 0])[:, None], 3.0)[:, 0]
        m = m.add_turn([b], (0, 0, 1), (-0.14 if s == 'l' else 0.14) * a); m = m.add_turn([b], (1, 0, 0), (-0.05 if s == 'l' else 0.05) * np.abs(a))
    m.marks = mk; m.stretch = st; return m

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
         turn_wait=0.0, swing=None, uneven=True, zones=(), person=None):
    """the Motion of go() for a leg length L (no figure needed): see go()"""
    rng = random.Random(1000003 * (seed + 1) + 17); pts = [np.array(p[:2], float) / L for p in path]
    if len(pts) < 2: raise ValueError('travel.go: a path needs two points (use travel.turn to turn on the spot)')
    st = style.split(); kind = ([s for s in st if s in WALKS] or ['plain'])[0]; ckind = 'smooth' if 'smooth' in st else 'sharp'
    v = ((1.0 + 0.35 * rng.random()) if zones else (1.15 + 0.25 * rng.random())) if speed is None else float(speed)      # people take steps a little slower
    if speed is None and kind == 'slow': v *= 0.8
    if speed is None and kind == 'brisk': v *= 1.12
    wname = _pick(rng, WALKS[kind])[0]; wmir = rng.random() < 0.5
    who = globals()['person'](person) if person is not None and not isinstance(person, dict) else person
    if who:
        wname = WALKS[kind][who['take'] % len(WALKS[kind])][0]; wmir = who['mirror']
        if speed is None: v *= who['speed']
    base = _loop(wname, wmir, 2); cyc_f, cyc_d = _cycle(base); vn = cyc_d / (cyc_f / FPS)
    r = v / (REF_LEG * vn); ft = min(1.22, max(0.85, r ** 0.5 / (who['stride'] if who else 1.0))); sf = min(1.25, max(0.7, r / ft))      # pace: half steps, half cadence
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
            d = [-(toe + ((0.45 if z['rise'] > Walk.CLIMB * L else 0.17 + min(0.13, max(0.0, z['rise'] - 0.17))) if z['rise'] > 0 else 0.0))] + [(k - 1) * go_ + heel + 0.02 + far for k in range(1, n + 1)]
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
    m = calm(m); m = posture(step_width(m, who['width'] if who and 'width' in who else 0.085 + 0.03 * random.Random(seed + 91).random()))
    for z in zones:                                                             # into the climb: the trunk leans a little forward on steps (more going up)
        if 'step0' in m.marks:
            f0 = int(m.marks['step0'] * FPS); f1 = int(m.marks['step%d' % z['n']] * FPS); x = np.zeros(m.n); high = z['rise'] > Walk.CLIMB * L
            x[max(0, f0 - 10):f1 + (12 if high else 0)] = (20.0 if high else 7.0) if z['rise'] > 0 else 2.5
            mk = dict(m.marks); m = m.add_turn('chest', (0, 1, 0), smooth(x[:, None], 14.0)[:, 0]); m.marks = mk
            if high:                                                            # a climb takes its time
                t0, t1 = m.marks['step0'] - 0.15, m.marks['step%d' % z['n']] + 0.45; m = m.speed(lambda t: 1.0 - 0.45 * float(ss(min(1.0, max(0.0, (t - t0 + 0.2) / 0.3))) * (1.0 - ss(min(1.0, max(0.0, (t - t1) / 0.3))))))
    g = m.marks.get('go', 0.0); st_ = st_0
    # ---- the person
    sw = ((who['swing'] if who else 0.8 + 0.4 * rng.random())) if swing is None else swing; mk = dict(m.marks); m = arm_swing(arms_in(m), sw); m.marks = mk
    if who and abs(who['lean']) > 0.05: mk = dict(m.marks); m = m.add_turn('chest', (0, 1, 0), who['lean']); m.marks = mk
    if t_go is not None:
        m = m.cut(max(0.0, g - t_go * tau)); g2 = m.marks.get('go', 0.0)
        if g2 < t_go * tau - 0.02: m = _pad(m, front=t_go * tau - g2, f_go=max(2, int(g2 * FPS)))
    if uneven: m = _uneven(m, rng)
    m = m.speed(tau)
    m.info = dict(log=ch.log, stop=bool(stop), stretch=st_, speed=v, walk=wname, mirror=wmir, swing=sw, tau=tau, sf=sf, person=who); return m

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
        self.hang = {s: smooth((ss((-act._n(m.d['lowerarm_' + s])[:, 2] - 0.72) / 0.16) * ss((-act._n(m.d['upperarm_' + s])[:, 2] - 0.75) / 0.15))[:, None], 8.0)[:, 0] for s in SIDES}
    def pose(self, P, t, base=(0, 0, 0), eyes=True, hands=True, tense=None):
        fr = self.sample(t); act.apply(P, fr, t, base=base, eyes=eyes, hands=False, tense=tense)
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
    TOE, HEEL_UP, ROLL, FORWARD, CLIMB, BACK = 34.0, 30.0, 0.24, 0.07, 0.5, 0.2
    def _toe_first(self):
        """down a step people reach for the lower floor with the ball of the foot (toes first, the ankle stretched),
        then let the heel down; the foot left above comes up on its ball while the body is lowered. Marks the swings
        that go down (self._down[side] = {first frame: 'land' | 'follow'}): 'follow' is the foot that comes after, when
        the other one already stands below (an ordinary step, only without the lift)."""
        G = self.g; n = self.n; Y = (0.0, 1.0, 0.0); self._down = {s: {} for s in SIDES}; pit = lambda q: -float(act.qrot(q, np.array([1.0, 0, 0]))[2])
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
                if getattr(self, '_down', {}).get(s, {}).get(i0) == 'climb' and i1 > i0 + 1: u = (np.arange(i0, i1) - i0 + 1.0) / (i1 - i0 + 1.0); zs[i0:i1] = pa[2] + (pb[2] - pa[2]) * ss(np.clip(u / 0.6, 0, 1))      # a climb: the body is pushed up at once
            z[s] = zs
        pel[:, 2] += smooth((0.5 * (z['l'] + z['r']))[:, None], 9.0)[:, 0]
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
            k = 7; pad = np.pad(need, k, 'edge'); mx = np.max(np.stack([pad[i:i + n] for i in range(2 * k + 1)]), 0); pel[:, 2] -= smooth(mx[:, None], 3.5)[:, 0]
        self.drop = float(need.max()); self.pel = pel
    def _rise(self, reach, thr=0.985, cap=0.08):
        """steps bent shorter than the actor took them leave both knees bent (the body still rides at the height of a
        long stride): on a level floor the body comes up until the straighter leg is nearly straight, as in any walk"""
        G = self.g; n = self.n; pq = self.m.q['pelvis']; up = np.full(n, 9.0); room = np.full(n, 9.0); gz = {}
        for s in SIDES:
            v = self.pel + act.qrot(pq, G.hipoff[s]) - self.ank[s]; ll = G.thigh[s] + G.calf[s]; hor = np.linalg.norm(v[:, :2], axis=1)
            up = np.minimum(up, np.sqrt(np.maximum((thr * ll) ** 2 - hor * hor, 0.0)) - v[:, 2]); room = np.minimum(room, np.sqrt(np.maximum((reach * ll) ** 2 - hor * hor, 0.0)) - v[:, 2])
            if self.ground is not None: gz[s] = np.array([self._gz(a[0], a[1]) for a in self.ank[s]])
        up = np.clip(up, 0.0, cap)
        if self.ground is not None:
            flat = (np.abs(gz['l'] - gz['r']) < 1e-3).astype(float); k = 14; pad = np.pad(flat, k, 'edge'); up = up * ss(smooth(np.min(np.stack([pad[i:i + n] for i in range(2 * k + 1)]), 0)[:, None], 5.0)[:, 0])
        up = np.minimum(smooth(up[:, None], 5.0)[:, 0], np.maximum(room, 0.0)); up = smooth(up[:, None], 2.0)[:, 0]
        self.rise = float(up.max()); self.pel = self.pel + np.stack([np.zeros(n), np.zeros(n), up], 1)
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
    Corners under 28 degrees are steered, 28-140 are captured corners bent to the angle, more is stop + turn + go.
    person: a name (or True = the figure's name): this person's own gait, the same in every shot (see person())."""
    if person is True: person = P['root'].name
    L = _leg(P); m = plan(L, path, face_end, face_start, t_go, stop, speed, style, seed, after, turn_wait, swing, uneven, zones=getattr(ground, 'zones', ()), person=person)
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

def _hand_to(P, s, pt, y, z, k, curl=0.4, free=None, kf=None):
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
        human._arm_to(P, s, wrist, r3, sh + Vector((-0.30, sg * 0.22, -0.40)), free=fr); human.fist(P, s, curl)
    act.blend_to(P, s, put, k, kf)

def _fade(t, a, b, t_in=0.55, t_out=0.5, soft=False):
    f = (lambda u: float(ss(min(1.0, max(0.0, u))))) if soft else act.bell
    return f((t - (a - t_in)) / t_in) * (1.0 - f((t - b) / t_out))

class Rail:
    """a hand that rests lightly on a handrail while the walker passes it and slides along: line = the rail's top as
    points [(x, y, z), ...] (metres, world), side = the hand next to it.

        rail = travel.Rail(P, w, 'r', [(0.7, -0.45, 0.9), (2.2, -0.45, 1.75)]); ...; w.pose(P, t); rail.pose(P, t)"""
    def __init__(self, P, w, side, line, lead=0.10):
        self.side = side; sg = 1.0 if side == 'l' else -1.0; r = P['rest']; sy = abs(r['upperarm_' + side].y); n = w.n; self.n = n
        pts = np.array(line, float); seg = np.diff(pts, axis=0); sl = np.linalg.norm(seg[:, :2], axis=1); cum = np.concatenate([[0.0], np.cumsum(sl)])
        c, s_ = np.cos(w.head), np.sin(w.head); pel = smooth(w.pel[:, :2], 4.0)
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
        _hand_to(P, self.side, tuple(p), tuple(y), tuple(z), k, curl=0.33, kf=_fade(t, self.a + 0.4, self.b - 0.45, 0.95, 0.9, soft=True))

class Pole:
    """a hand that takes an upright pole (a bus door's) while the walker passes it and lets go again: xy = where the
    pole stands, z = the height taken (default: about shoulder height over the higher of the two floors), side = the hand
    next to it. The hand stays on its spot of the pole; the body moves past.

        pole = travel.Pole(P, w, 'l', (1.04, 0.62)); ...; w.pose(P, t); pole.pose(P, t)"""
    def __init__(self, P, w, side, xy, z=None, radius=0.02):
        self.side = side; sg = 1.0 if side == 'l' else -1.0; r = P['rest']; sh = r['upperarm_' + side]; n = w.n
        La = (r['lowerarm_' + side] - sh).length + (r['hand_' + side] - r['lowerarm_' + side]).length
        c, s_ = np.cos(w.head), np.sin(w.head); pel = smooth(w.pel[:, :2], 4.0); q = pel + np.stack([-s_ * sg * abs(sh.y), c * sg * abs(sh.y)], 1)
        v = np.array(xy[:2], float) - q; d = np.linalg.norm(v, axis=1); fwd = v[:, 0] * c + v[:, 1] * s_
        hipz = w.pel[:, 2]; shz = hipz + (sh.z - 0.5 * (r['thigh_l'].z + r['thigh_r'].z))
        self.z = float(max(shz.min(), shz.max() - 0.25 * sh.z) - 0.12 * sh.z) if z is None else z
        on = (np.sqrt(d * d + (shz - self.z) ** 2) < 0.86 * La) & (fwd > -0.06); idx = np.flatnonzero(on)
        self.a, self.b = (idx[0] / FPS, idx[-1] / FPS) if len(idx) > 4 else (1e9, 1e9); self.xy = (float(xy[0]), float(xy[1])); self.rad = radius
        i = idx[len(idx) // 2] if len(idx) else 0; self.palm = act._n(np.array([v[i, 0], v[i, 1], 0.0])[None])[0]          # the palm looks at the pole from where the body passes
    def pose(self, P, t, k=1.0):
        k = k * _fade(t, self.a, self.b, 0.5, 0.45)
        if k <= 0.0: return
        sg = 1.0 if self.side == 'l' else -1.0; a = -sg * R(30); c, s_ = math.cos(a), math.sin(a); d = self.palm
        z = np.array([c * d[0] - s_ * d[1], s_ * d[0] + c * d[1], 0.0]); up = np.array([0.0, 0.0, -sg]); y = np.cross(z, up)        # thumb up, the palm looks inward: the hand comes past the pole's outer side
        p = np.array([self.xy[0], self.xy[1], self.z]) - z * (self.rad - 0.012)
        _hand_to(P, self.side, tuple(p), tuple(y), tuple(z), k, curl=0.5, free=((0.0, 0.0, 1.0), 30.0), kf=_fade(t, self.a + 0.5, self.b - 0.55, 1.0, 0.95, soft=True))

# ---------------------------------------------------------------- a pulled two-wheeled cabin case
class Suitcase:
    """a cabin case on two wheels pulled behind a Walk: the hand holds the handle, the wheels follow their own track
    (a trailer: they cut corners and never slide sideways), the case tilts over to be pulled and stands up again when
    the walker stands. Everything is worked out once from the walk, so any frame can be posed in any order.

        w = travel.go(P, path); case = travel.Suitcase(P, w, side='r')
        def pose(t): w.pose(P, t); case.pose(P, t); gaze.pose(P, t)

    size = (width, height, depth) of the body, handle = how far the handle is pulled out, obj = your own model (origin
    on the floor between the wheels, +z up the case, the handle on its +x face) instead of the plain built one.
    handle=None: the grip stands about hip high when upright; tilt = degrees the pulled case leans (the arm hangs nearly
    straight, a little behind the body); let_go=False keeps the hand on the handle while the case stands.
    .objs = the objects (for motion_score props / hiding)."""
    def __init__(self, P, w, side='r', size=(0.36, 0.55, 0.23), handle=None, wheel=0.035, color='#2f5d8a', obj=None, name='case', tilt=35.0, let_go=True):
        L = _leg(P); k = L / REF_LEG; sg = 1.0 if side == 'l' else -1.0; self.side = side; self.r = wheel
        r = P['rest']; sh = r['upperarm_' + side]; La = (r['lowerarm_' + side] - sh).length + (r['hand_' + side] - r['lowerarm_' + side]).length; hk = 0.085 * k
        if handle is None: handle = min(0.50, max(0.12, r['thigh_' + side].z + 0.03 - wheel - size[1] + 0.02))      # upright the grip is about hip high
        self.len = size[1] + handle - 0.02; self.handle = handle
        n = w.n; pel = smooth(w.pel[:, :2], 9.0); hd = smooth(w.head[:, None], 9.0)[:, 0]
        v = np.linalg.norm(np.gradient(pel, axis=0), axis=1) * FPS
        mv = np.clip((v - 0.12) / 0.3, 0, 1); i0, i1 = int(w.marks.get('go', 0.0) * FPS) + 20, int(w.marks.get('arrive', 0.0) * FPS) - 40
        if i1 > i0: mv[i0:i1] = 1.0                                                                      # slower in a corner is not parking
        mv = ss(np.clip(smooth(mv[:, None], 16.0)[:, 0], 0, 1))                                             # 1 = being pulled, 0 = parked
        # pulled: the arm hangs nearly straight, a little back; the case leans <tilt> degrees (less if the arm is too short for that)
        sz = sh.z - 0.035 * k; D = 0.95 * La + hk; hz = wheel + self.len * math.cos(R(tilt)); hz = max(hz, sz - D * math.cos(R(8)))
        th0 = math.acos(min(1.0, (hz - wheel) / self.len)); th = th0 * mv; dz = max(sz - hz, D * math.cos(R(32))); back = math.sqrt(max(D * D - dz * dz, 0.0))
        bx = (sh.x - 0.01 * k - back) * mv - 0.03 * k * (1 - mv); hzm = wheel + self.len * np.cos(th); lat = np.sqrt(np.maximum(D * D - (sh.z - 0.035 * k * mv - hzm) ** 2 - (bx - sh.x) ** 2, 0.0))      # as far out as keeps the arm straight while the case comes upright
        by = sg * np.minimum(0.40 * k, abs(sh.y) + 0.035 * k + lat); c, s = np.cos(hd), np.sin(hd); self.mv = mv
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
        self.kf = np.clip(smooth(smooth(mv[:, None], 22.0), 14.0)[:, 0] * 1.04, 0.0, 1.0)                 # the fingers close over most of a second, not in three frames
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
        x = min(max(t * FPS, 0.0), self.n - 1.0); mv = float(self.mv[int(x)])
        def put():
            h = iW @ (H + B); bar = (iW.to_3x3() @ R3.col[1]).normalized(); sh = P['_M']['upperarm_' + s].translation if '_M' in P else P['rest']['upperarm_' + s]
            y = (h - Vector(sh)).normalized()                                                                                          # the hand in line with the arm
            z = -(y.cross(bar)).normalized()                                                                                          # the palm looks back, at the handle
            if self.let_go: kz = float(ss(min(1.0, mv / 0.8))); z = (z * kz + Vector((0.0, -sg, 0.0)) * (1 - kz)).normalized()                # parked: turned as a hanging hand is, so letting go is a small move
            r3 = human._frame(y, z); wrist = h - r3 @ Vector((0.0, 0.085, 0.0)) * (P['leg'] / 0.9) - z * 0.028
            human._arm_to(P, s, wrist, r3, Vector(sh) + Vector((-0.50, sg * 0.15, 0.10)), free=(tuple(y), tuple(h), 28.0)); human.fist(P, s, 0.92)
        act.blend_to(P, s, put, hold * (float(ss(min(1.0, mv / 0.9))) if self.let_go else 1.0), kf=hold * (float(self.kf[int(x)]) if self.let_go else 1.0))        # parked: the hand lets go and hangs beside the handle
