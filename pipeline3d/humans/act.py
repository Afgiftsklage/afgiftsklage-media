"""pipeline3d/humans/act.py: whole-body performances from real motion capture (22 Dec 2026, opt-in).

Mads, 22 Dec 2026: "Make our humans act, walk, grab as naturally as possible." human.pose() / sit() blend between posed
states, so a person sat down like a lift, turned on a turntable and stopped dead. Here a whole action (start, walk, stop,
turn, sit, stand, wait) is ONE piece of motion taken from real people, put on our figure with its weight shifts, trunk
lean and steps, and placed exactly where the shot needs it.

    import human, act
    P = human.build('her', 'pax_f'); human.tune_poles(P)
    m = act.load('143_18')                      # a take (motions/takes/143_18.npz)
    m = m.cut(0.2, 3.4)                         # seconds
    m = act.join([walk, stop, turn], ...)       # best-matching transitions
    perf = act.Performance(P, m, ground=None)   # feet locked to footprints, legs reach, ready to pose any frame
    perf.pose(P, t)                             # every frame, any order (stateless); hand actions go after it

Data: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu, "free for all uses"; created with funding from NSF
EIA-0196217). convert() reads a clip's bare skeleton (glb) and stores only what a retarget needs.

A Motion holds arrays over n frames at FPS, in a z-up world (metres / the actor's leg length, x = where the actor faced
at the start of the capture volume's own zero):
  pelvis (n,3)  the point between the hip joints            ank_l/r (n,3)  the ankles
  q[bone] (n,4) world rotation away from upright-and-facing-+x: pelvis spine_01..03 neck_01 head clavicle foot ball
  d[key] (n,3)  unit vectors: knee_l/r (where the knee points), upperarm, lowerarm, hand, palm (out of the palm) _l/_r
  con_l/r (n,2) heel / ball of the foot on the floor
"""
import json, math, os, struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TAKES = os.path.join(HERE, 'motions', 'takes')
FPS = 60
SIDES = ('l', 'r')
QB = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r',
      'foot_l', 'foot_r', 'ball_l', 'ball_r')
DB = tuple('%s_%s' % (k, s) for k in ('knee', 'upperarm', 'lowerarm', 'hand', 'palm') for s in SIDES)
PB = ('pelvis', 'ank_l', 'ank_r')

# ---------------------------------------------------------------- small vector maths (quaternions are w x y z)
def _n(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def qmul(a, b):
    aw, ax, ay, az = np.moveaxis(np.asarray(a, float), -1, 0); bw, bx, by, bz = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw], -1)

def qinv(q): return np.asarray(q) * np.array([1.0, -1.0, -1.0, -1.0])

def qrot(q, v):
    q = np.asarray(q, float); v = np.asarray(v, float)
    u = q[..., 1:]; w = q[..., :1]
    t = 2.0 * np.cross(u, v)
    return v + w * t + np.cross(u, t)

def qaxis(axis, ang):
    ang = np.asarray(ang, float)[..., None] * 0.5
    return np.concatenate([np.cos(ang), np.sin(ang) * np.broadcast_to(_n(np.asarray(axis, float)), ang.shape[:-1] + (3,))], -1)

def qyaw(a): return qaxis((0, 0, 1), a)

def yaw_of(q):
    """heading (radians) of a rotation: where its x axis points on the floor"""
    f = qrot(q, np.array([1.0, 0, 0])); return np.arctan2(f[..., 1], f[..., 0])

def qfix(q):
    """one sign per track, so blending and filtering never go the long way round"""
    q = np.array(q, float); s = np.sign(np.sum(q[1:] * q[:-1], -1)); s[s == 0] = 1
    q[1:] *= np.cumprod(s)[:, None]; return q

def qnlerp(a, b, k):
    k = np.asarray(k, float); k = k[..., None] if k.ndim else k
    s = np.sign(np.sum(a * b, -1, keepdims=True)); s[s == 0] = 1
    return _n(a * (1 - k) + b * s * k)

def qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])

def ss(x):
    x = np.clip(x, 0.0, 1.0); return x * x * x * (x * (x * 6 - 15) + 10)

def smooth(a, sigma):
    """gaussian over time (frames), edges held"""
    if sigma <= 0: return a
    r = int(3 * sigma) + 1; w = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); w /= w.sum()
    p = np.concatenate([np.repeat(a[:1], r, 0), a, np.repeat(a[-1:], r, 0)])
    out = np.zeros_like(a, dtype=float)
    for i, wi in enumerate(w): out += wi * p[i:i + len(a)]
    return out

def unwrap_near(a, ref): return ref + (a - ref + math.pi) % (2 * math.pi) - math.pi

# ---------------------------------------------------------------- the motion
class Motion:
    def __init__(self, pos, q, d, con, name=''):
        self.pos = pos; self.q = q; self.d = d; self.con = con; self.name = name; self.marks = {}

    @property
    def n(self): return len(self.pos['pelvis'])
    @property
    def seconds(self): return (self.n - 1) / FPS

    def copy(self):
        m = Motion({k: v.copy() for k, v in self.pos.items()}, {k: v.copy() for k, v in self.q.items()},
                   {k: v.copy() for k, v in self.d.items()}, {k: v.copy() for k, v in self.con.items()}, self.name)
        m.marks = dict(self.marks); return m

    def _map(self, f):
        """same frame operation on every array (f(array) -> array)"""
        return Motion({k: f(v) for k, v in self.pos.items()}, {k: f(v) for k, v in self.q.items()},
                      {k: f(v) for k, v in self.d.items()}, {k: f(v) for k, v in self.con.items()}, self.name)

    def cut(self, a=0.0, b=None):
        """seconds a..b of the take"""
        i = max(0, int(round(a * FPS))); j = self.n if b is None else min(self.n, int(round(b * FPS)) + 1)
        m = self._map(lambda v: v[i:j].copy()); m.marks = {k: t - i / FPS for k, t in self.marks.items()}; return m

    def mirror(self):
        """left and right swapped (a right turn from a left turn, the other hand)"""
        sw = lambda k: k[:-1] + ('r' if k[-1] == 'l' else 'l') if k in SIDES or k[-2:] in ('_l', '_r') else k
        F = np.array([1.0, -1.0, 1.0]); Q = np.array([1.0, -1.0, 1.0, -1.0])
        m = Motion({sw(k): v * F for k, v in self.pos.items()}, {sw(k): v * Q for k, v in self.q.items()},
                   {sw(k): v * F for k, v in self.d.items()}, {sw(k): v.copy() for k, v in self.con.items()}, self.name + '~')
        m.marks = dict(self.marks); return m

    def resample(self, src):
        """frames taken at the (float) source frames in src: retiming, slowing down, holding"""
        src = np.clip(np.asarray(src, float), 0, self.n - 1); i = np.minimum(src.astype(int), self.n - 2 if self.n > 1 else 0)
        w = (src - i)[:, None]; j = np.minimum(i + 1, self.n - 1)
        m = Motion({k: v[i] * (1 - w) + v[j] * w for k, v in self.pos.items()},
                   {k: qnlerp(v[i], v[j], w[:, 0]) for k, v in self.q.items()},
                   {k: _n(v[i] * (1 - w) + v[j] * w) for k, v in self.d.items()},
                   {k: v[np.rint(src).astype(int)].copy() for k, v in self.con.items()}, self.name)
        for k in m.q: m.q[k] = qfix(m.q[k])
        for k, t in self.marks.items(): m.marks[k] = float(np.argmin(np.abs(src - t * FPS))) / FPS
        return m

    def speed(self, f):
        """play f times as fast (1.1 = a little brisker); f may be a function of the source second"""
        if callable(f):
            dt = np.array([1.0 / max(1e-3, f(i / FPS)) for i in range(self.n)]); T = np.concatenate([[0], np.cumsum(dt[:-1])])
            return self.resample(np.interp(np.arange(0, T[-1] + 1e-6), T, np.arange(self.n)))
        return self.resample(np.arange(0, self.n - 1 + 1e-6, f))

    # ---- where it happens
    def heading(self, sigma=9.0):
        """the body's heading over time (radians, unwrapped, smoothed)"""
        a = 0.6 * np.unwrap(yaw_of(self.q['pelvis'])); b = np.unwrap(yaw_of(self.q['spine_03']))
        b = b + 2 * math.pi * round((a[0] / 0.6 - b[0]) / (2 * math.pi))
        return smooth((a + 0.4 * b)[:, None], sigma)[:, 0]

    def _turn(self, ang, piv, off):
        """turn every frame i by ang[i] about piv[i] (xy), then move by off[i]"""
        n = self.n; ang = np.broadcast_to(np.asarray(ang, float), (n,)); piv = np.broadcast_to(piv, (n, 2)); off = np.broadcast_to(off, (n, 2))
        qz = qyaw(ang); m = self.copy(); c, s = np.cos(ang), np.sin(ang)
        for k, v in m.pos.items():
            x, y = v[:, 0] - piv[:, 0], v[:, 1] - piv[:, 1]
            v[:, 0] = c * x - s * y + piv[:, 0] + off[:, 0]; v[:, 1] = s * x + c * y + piv[:, 1] + off[:, 1]
        for k in m.q: m.q[k] = qfix(qmul(qz, m.q[k]))
        for k in m.d: m.d[k] = qrot(qz, m.d[k])
        return m

    def place(self, xy=(0, 0), face=0.0, at=0.0):
        """move the whole take so that at second `at` the pelvis is over xy and the body heads towards face"""
        i = min(self.n - 1, int(round(at * FPS))); p = self.pos['pelvis'][i, :2].copy(); h = self.heading()[i]
        return self._turn(face - h, p, np.asarray(xy, float) - p)

    def steer(self, xy=None, face=None, a=0.0, b=None):
        """bend the travel between seconds a and b so the take ENDS with the pelvis over xy, heading face. The change is
        spread over the distance walked and turned, so a standing foot is never moved."""
        i = int(round(a * FPS)); j = self.n - 1 if b is None else min(self.n - 1, int(round(b * FPS)))
        p = self.pos['pelvis'][:, :2]; h = self.heading()
        # progress only while something travels: both ankles' and the pelvis' own speed
        sp = sum(np.linalg.norm(np.diff(self.pos[k][:, :2], axis=0), axis=1) for k in ('ank_l', 'ank_r')) + 1e-6
        u = np.zeros(self.n); seg = np.cumsum(sp[i:j]); u[i + 1:j + 1] = seg / seg[-1]; u[j + 1:] = 1.0
        u = np.clip(smooth(u[:, None], 6.0)[:, 0], 0, 1)
        dh = 0.0 if face is None else float(unwrap_near(face, h[-1]) - h[-1])
        ang = dh * u
        v = np.diff(p, axis=0); c, s = np.cos(ang[:-1]), np.sin(ang[:-1])
        newp = np.concatenate([p[:1], p[:1] + np.cumsum(np.stack([c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1]], 1), 0)])
        if xy is not None: newp = newp + (np.asarray(xy, float) - newp[-1])[None] * u[:, None]
        return self._turn(ang, p, newp - p)

    # ---- arms, head
    def overlay(self, other, keys, k):
        """take the named channels from `other` (same length or shorter: held) by weight k (array n, or a number).
        keys: 'arms' | 'arm_l' | 'arm_r' | 'upper' (spine, neck, head, clavicles, arms) | 'head' | channel names.
        The other motion's directions are turned with the difference in heading, so an arm gesture follows the body."""
        G = {'arm_l': ['clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l', 'palm_l'],
             'arm_r': ['clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r', 'palm_r'], 'head': ['neck_01', 'head']}
        G['arms'] = G['arm_l'] + G['arm_r']; G['upper'] = ['spine_01', 'spine_02', 'spine_03'] + G['head'] + G['arms']
        ks = []
        for a in ([keys] if isinstance(keys, str) else keys): ks += G.get(a, [a])
        m = self.copy(); n = self.n; o = other.resample(np.minimum(np.arange(n), other.n - 1))
        k = np.broadcast_to(np.asarray(k, float), (n,)); dq = qyaw(self.heading() - o.heading())
        for c in ks:
            if c in m.q: m.q[c] = qfix(qnlerp(m.q[c], qmul(dq, o.q[c]), k))
            else: m.d[c] = _n(m.d[c] * (1 - k)[:, None] + qrot(dq, o.d[c]) * k[:, None])
        return m

    def add_turn(self, bones, axis, deg, body=True):
        """extra rotation (degrees, array n) on world-rotation channels about an axis in the body's heading frame
        ((0,1,0) = nod forward, (0,0,1) = turn left, (1,0,0) = tip to the right shoulder); arms hang from the chest, so
        turn 'chest' = spines + neck + head + clavicles + arms together, with the spine sharing it (30 / 65 / 100 %)"""
        m = self.copy(); hz = qyaw(self.heading()); ax = qrot(hz, np.broadcast_to(np.asarray(axis, float), (self.n, 3)))
        deg = np.radians(np.broadcast_to(np.asarray(deg, float), (self.n,)))
        if bones == 'chest':
            share = {'spine_01': 0.3, 'spine_02': 0.65}
            names = ['spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r'] + \
                    ['%s_%s' % (a, s) for a in ('upperarm', 'lowerarm', 'hand', 'palm') for s in SIDES]
        elif bones == 'head': share = {'neck_01': 0.45}; names = ['neck_01', 'head']
        else: share = {}; names = list(bones)
        for b in names:
            q = qaxis(ax, deg * share.get(b, 1.0))
            if b in m.q: m.q[b] = qfix(qmul(q, m.q[b]))
            else: m.d[b] = qrot(q, m.d[b])
        return m

    def calm_head(self, yaw=0.5, pitch=0.5, roll=0.4, level=0.0):
        """the head looks where the body goes: the actor's own glances (they look for the edge of the capture floor) kept
        to these shares, its small bob kept. A Gaze put on top decides where they look."""
        m = self.copy(); hz = qyaw(self.heading())
        for b in ('neck_01', 'head'):
            r = qmul(qinv(hz), self.q[b]); f = qrot(r, np.array([1.0, 0, 0])); y = np.arctan2(f[:, 1], f[:, 0])
            p = np.arcsin(np.clip(f[:, 2], -1, 1)); r2 = qmul(qaxis((0, 1, 0), p), qmul(qinv(qyaw(y)), r)); a = 2 * np.arctan2(r2[:, 1], r2[:, 0]); a = (a + math.pi) % (2 * math.pi) - math.pi
            y, p, a = y * yaw, (p - np.radians(level)) * pitch + np.radians(level), a * roll
            m.q[b] = qfix(qmul(hz, qmul(qyaw(y), qmul(qaxis((0, 1, 0), -p), qaxis((1, 0, 0), a)))))
        return m

# ---------------------------------------------------------------- joining takes
def _feat(m, i, h):
    """pose + velocity at frame i in the frame of its own heading (metres / leg): what must match at a cut"""
    c, s = math.cos(-h[i]), math.sin(-h[i]); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    i0, i1 = max(0, i - 3), min(m.n - 1, i + 3); dt = max(1, i1 - i0) / FPS
    p = m.pos['pelvis'][i]; o = np.array([p[0], p[1], 0.0])
    f = [R @ (m.pos[k][i] - o) * w for k, w in (('pelvis', 2.0), ('ank_l', 2.0), ('ank_r', 2.0))]
    f += [R @ (m.pos[k][i1] - m.pos[k][i0]) / dt * w for k, w in (('pelvis', 0.6), ('ank_l', 0.35), ('ank_r', 0.35))]
    f += [R @ qrot(m.q['spine_03'][i], np.array([0, 0, 1.0])) * 0.6, R @ qrot(m.q['spine_03'][i], np.array([1.0, 0, 0])) * 0.6]
    f += [R @ m.d[k][i] * 0.35 for k in ('upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r')]
    return np.concatenate(f)

def best_cut(a, b, wa=(0.5, 1.0), wb=(0.0, 0.5), step=2):
    """(second in a, second in b, cost): where a flows into b best; wa / wb = search windows as shares of each take"""
    ha, hb = a.heading(), b.heading()
    ia = range(int(wa[0] * (a.n - 1)), int(wa[1] * (a.n - 1)) + 1, step); ib = range(int(wb[0] * (b.n - 1)), int(wb[1] * (b.n - 1)) + 1, step)
    A = np.array([_feat(a, i, ha) for i in ia]); B = np.array([_feat(b, i, hb) for i in ib])
    D = np.linalg.norm(A[:, None] - B[None], axis=2); x = np.unravel_index(np.argmin(D), D.shape)
    return list(ia)[x[0]] / FPS, list(ib)[x[1]] / FPS, float(D[x])

def join2(a, b, ta=None, tb=None, blend=0.3, wa=(0.5, 1.0), wb=(0.0, 0.5)):
    """a, then b from the matching moment on; b is moved so its pelvis and heading continue a's. blend = seconds of
    cross-fade, centred on the cut. Returns the joined Motion; .marks['join'] = its second."""
    if ta is None or tb is None: ta, tb, _ = best_cut(a, b, wa, wb)
    ia, ib = int(round(ta * FPS)), int(round(tb * FPS)); w = max(2, int(round(blend * FPS)) // 2)
    w = max(1, min(w, ia, ib, a.n - 1 - ia, b.n - 1 - ib)) if min(ia, ib, a.n - 1 - ia, b.n - 1 - ib) > 0 else 0
    # line b up on a: heading, then the mean of pelvis and the planted feet
    ha, hb = a.heading()[ia], b.heading()[ib]
    b2 = b._turn(ha - hb, b.pos['pelvis'][ib, :2].copy(), (0, 0))
    wt = {'pelvis': 0.4, 'ank_l': 0.1 + 1.0 * float(a.con['l'][ia].max() * b.con['l'][ib].max()),
          'ank_r': 0.1 + 1.0 * float(a.con['r'][ia].max() * b.con['r'][ib].max())}
    off = sum((a.pos[k][ia, :2] - b2.pos[k][ib, :2]) * v for k, v in wt.items()) / sum(wt.values())
    b2 = b2._turn(0.0, (0, 0), off)
    A = a._map(lambda v: v[:ia + w + 1]); Bm = b2._map(lambda v: v[ib - w:])
    ov = 2 * w + 1; k = ss(np.linspace(0, 1, ov))
    def mix(x, y, kind):
        lo, hi = x[:-ov], y[ov:]; p, q = x[-ov:], y[:ov]
        if kind == 'q': mid = qnlerp(p, q, k)
        elif kind == 'c': mid = np.where((k < 0.5)[:, None], p, q)
        else:
            mid = p * (1 - k)[:, None] + q * k[:, None]
            if kind == 'd': mid = _n(mid)
        return np.concatenate([lo, mid, hi])
    m = Motion({c: mix(A.pos[c], Bm.pos[c], 'p') for c in PB}, {c: qfix(mix(A.q[c], Bm.q[c], 'q')) for c in A.q},
               {c: mix(A.d[c], Bm.d[c], 'd') for c in A.d}, {c: mix(A.con[c], Bm.con[c], 'c') for c in A.con if c in Bm.con}, a.name + '+' + b.name)
    m.marks = dict(a.marks); m.marks.update({k_: t - ib / FPS + ia / FPS for k_, t in b.marks.items()}); m.marks['join'] = ia / FPS
    return m

def join(parts, blend=0.3, **kw):
    m = parts[0]
    for p in parts[1:]: m = join2(m, p, blend=blend, **kw)
    return m

def hold(m, seconds, at=None):
    """freeze-frame padding (a take that is too short); use idle takes instead wherever it shows"""
    i = m.n - 1 if at is None else int(round(at * FPS))
    return m.resample(np.concatenate([np.arange(0, i), np.full(int(seconds * FPS), i), np.arange(i, m.n)]))

# ---------------------------------------------------------------- sitting: the actor's chair -> our seat
def seated(m, z=0.86):
    """[(i0, i1)] frames where the actor sits (pelvis low and still)"""
    p = m.pos['pelvis']; v = np.linalg.norm(np.gradient(smooth(p, 3.0), axis=0), axis=1) * FPS
    return [(a, b) for a, b in _runs(_tidy((p[:, 2] < z) & (v < 0.12), 12, 12))]

HANG_AT = 0.875     # seated hips higher than this many leg lengths over the floor: the feet cannot stand on it, the legs hang (a child on an adult seat)
def seat_height(P, seat, floor_z=0.0):
    """the seated hip joints' height over the floor in this figure's leg lengths (about 0.6-0.85 for an adult on a bus seat)"""
    L = Geom(P).leg; return ((seat[2] - floor_z) + 0.11 * (L / 0.9)) / L

def seat_high(P, seat, floor_z=0.0):
    """True when this seat is too high for the figure's feet to reach the floor (seat_fit then lets the legs hang)"""
    return seat_height(P, seat, floor_z) - 0.03 > HANG_AT

def hangs(m):
    """True for a Motion whose legs hang from a seat (made by seat_fit / hang_legs)"""
    return 'lift' in m.con

def hang_legs(m, P, face, k=1.0, swing=None, seat=None, edge=0.26):
    """legs that hang from a seat too high for the feet (a child on an adult seat): the thighs lie on the cushion, the
    knees stay where they are, the lower legs hang from them a little forward, toes down, feet off the floor.
    k = 0..1 (number or per frame): how much of this (1 = seated). swing = {side: degrees per frame}: the lower leg
    swung forward (+) and back, e.g. waiting.sit's small swings. seat (world point) + edge (m from it to the cushion's
    front edge, along face): the lower legs lean forward as far as needed to clear that edge. Call again to change
    the swing: it is worked out from the hips every time."""
    G = Geom(P); L = G.leg; n = m.n; m = m.copy(); f = np.array([math.cos(face), math.sin(face), 0.0]); lt = np.array([-f[1], f[0], 0.0]); up = np.array([0, 0, 1.0])
    k = np.broadcast_to(np.asarray(k, float), (n,)); on = k > 0.99
    if 'lift' not in m.con: dz = ankle_lift(m, G); m.con['lift'] = np.tile(np.array([dz['l'], dz['r']]), (n, 1))     # what the take's own flat feet say; ankle_lift reads it from here on
    dz = {s: float(np.median(m.con['lift'][:, i])) for i, s in enumerate(SIDES)}; pel = m.pos['pelvis'] * L + up * 0.5 * (dz['l'] + dz['r'])
    for s, sg, lean in (('l', 1.0, 9.0), ('r', -1.0, 5.0)):
        hip = pel + qrot(m.q['pelvis'], G.hipoff[s]); hm = np.median(hip[on], 0) if on.any() else hip.mean(0)
        drop = 0.05 * L / 0.9; th, cf = G.thigh[s], G.calf[s]
        knee = hm + f * math.sqrt(th * th - drop * drop) - up * drop + lt * sg * 0.008
        if seat is not None:
            short = edge + 0.02 - float((knee - np.asarray(seat, float)) @ f)
            if short > 0: lean += math.degrees(math.atan2(short, cf * 0.5))                       # the calf rests on the edge
        phi = np.radians(lean + (0.0 if swing is None else np.asarray(swing[s], float)))
        ank = knee + cf * (np.sin(phi)[:, None] * f - np.cos(phi)[:, None] * up) if np.ndim(phi) else np.tile(knee + cf * (math.sin(phi) * f - math.cos(phi) * up), (n, 1))
        ank = (ank - up * dz[s]) / L; m.pos['ank_' + s] = m.pos['ank_' + s] * (1 - k)[:, None] + ank * k[:, None]
        q = qmul(qyaw(np.full(n, face + sg * math.radians(5.0))), qaxis((0, 1, 0), np.radians(26.0) - 0.55 * np.broadcast_to(phi, (n,))))      # toes down, less when the leg swings forward
        for c in ('foot_' + s, 'ball_' + s): m.q[c] = qfix(qnlerp(m.q[c], q, k))
        m.d['knee_' + s] = _n(m.d['knee_' + s] * (1 - k)[:, None] + _n(f + lt * sg * 0.06 + up * 0.05)[None] * k[:, None])
        m.con[s] = np.where((k > 0.5)[:, None], 0.0, m.con[s])
    return m

def seat_fit(m, P, seat, face=0.0, floor_z=0.0, run=0, z_stand=None, edge=0.26):
    """move and bend a sit / stand take so the seated pelvis comes to rest on our seat: seat = world point on the
    cushion under the hips (as human.sit), face = the way the sitter looks. The height is adapted only below standing
    height, in proportion, so the way down keeps the actor's timing and lean.
    A seat too high for this figure's feet (seat_high(): a child on an adult seat): the legs hang while seated
    (hang_legs; edge = metres from seat to the cushion's front edge) and the hips sit up to 0.08 m further forward so
    the knees come to that edge."""
    G = Geom(P); L = G.leg; r = seated(m)
    if not -len(r) <= run < len(r): raise ValueError('act.seat_fit: the take has %d stretch(es) where the actor sits still, run=%d is not one of them' % (len(r), run))
    a, b = r[run]; mid = (a + b) // 2
    dz = ankle_lift(m, G); zt = ((seat[2] - floor_z) + 0.11 * (L / 0.9) - 0.5 * (dz['l'] + dz['r'])) / L; p = m.pos['pelvis']
    zs = float(np.median(p[a:b, 2])); zu = float(np.percentile(p[:, 2], 90)) if z_stand is None else z_stand
    high = zt > HANG_AT; n0 = m.n
    m = m.copy(); z = m.pos['pelvis'][:, 2]; w = np.clip((zu - z) / max(zu - zs, 1e-6), 0, 1.15)
    m.pos['pelvis'][:, 2] = z + (zt - zs) * ss(w) ** 0.7
    m = m.place((seat[0] / L, seat[1] / L), face, at=mid / FPS); m.marks['sit'] = a / FPS; m.marks['up'] = b / FPS
    # sitting: the pelvis rests on the cushion, it doesn't wander over it
    q = m.pos['pelvis']
    if not high:
        r = seated(m, 0.9)
        if not r: raise ValueError('act.seat_fit: on a seat %.2f m over the floor %s has the hips at %.2f of the leg length and does not come to rest there (a seat works up to %.2f, higher ones with hanging legs)' % (seat[2] - floor_z, P.get('char', 'the figure'), zt, HANG_AT))
        a, b = r[min(run, len(r) - 1)]
    k = np.zeros(m.n); k[a:b] = 1; k = np.clip(smooth(k[:, None], 5.0)[:, 0], 0, 1)[:, None]
    tgt = np.median(q[a:b], 0); m.pos['pelvis'] = q * (1 - 0.7 * k) + tgt * 0.7 * k
    if high:
        kk = np.ones(n0) if b - a > 0.9 * n0 else np.clip(smooth(k, 6.0)[:, 0], 0, 1); fw = np.array([math.cos(face), math.sin(face), 0.0])
        short = edge + 0.02 - math.sqrt(max(G.thigh['l'] ** 2 - (0.05 * L / 0.9) ** 2, 0.0))             # the knees come to the cushion's edge
        if short > 0: m.pos['pelvis'] = m.pos['pelvis'] + fw[None] * (min(short, 0.08) / L) * kk[:, None]
        m = hang_legs(m, P, face, kk, seat=seat, edge=edge)
    return m

# ---------------------------------------------------------------- CMU skeleton glb -> Motion
_C = np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])       # capture (y up, facing +z, left +x) -> ours (x forward, y left, z up)

def read_glb(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); bin_ = b[20 + n + 8:]
    def acc(i):
        a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        return np.frombuffer(bin_, np.float32, a['count'] * c, bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], c).astype(float)
    N = J['nodes']; an = J['animations'][0]; T = {}; R = {}; nf = 0; times = None
    for ch in an['channels']:
        s = an['samplers'][ch['sampler']]; v = acc(s['output']); tm = acc(s['input'])[:, 0]; nd = ch['target']['node']
        if times is None or len(tm) > len(times): times = tm
        (R if ch['target']['path'] == 'rotation' else T)[nd] = (tm, v)
    f = np.arange(0, times[-1] + 1e-6, 1.0 / FPS); nf = len(f)
    par = {c: i for i, x in enumerate(N) for c in x.get('children', [])}
    P, Q = {}, {}
    def samp(tv):
        tm, v = tv; i = np.clip(np.searchsorted(tm, f, 'right') - 1, 0, max(0, len(tm) - 2)); j = np.minimum(i + 1, len(tm) - 1)
        w = np.clip((f - tm[i]) / np.maximum(tm[j] - tm[i], 1e-9), 0, 1); return v[i], v[j], w
    for i, x in enumerate(N):                          # parents come first in these files
        t = np.broadcast_to(np.array(x.get('translation', [0, 0, 0]), float), (nf, 3))
        if i in T: a, b_, w = samp(T[i]); t = a * (1 - w)[:, None] + b_ * w[:, None]
        q = np.broadcast_to(np.array([1.0, 0, 0, 0]), (nf, 4))
        if 'rotation' in x: r = x['rotation']; q = np.broadcast_to(np.array([r[3], r[0], r[1], r[2]]), (nf, 4))
        if i in R: a, b_, w = samp(R[i]); q = qnlerp(np.roll(a, 1, 1), np.roll(b_, 1, 1), w)
        if i in par: p = par[i]; Q[i] = qmul(Q[p], q); P[i] = P[p] + qrot(Q[p], t)
        else: Q[i], P[i] = q, t
    nm = {i: x['name'] for i, x in enumerate(N)}
    return {nm[i]: v for i, v in P.items()}, {nm[i]: v for i, v in Q.items()}

def convert(path, name='', sigma=1.6):
    """a CMU skeleton clip (glb, 60 fps, metres) -> Motion. sigma: marker jitter filter (frames)."""
    J, Q = read_glb(path)
    J = {k: v @ _C.T for k, v in J.items()}
    def cq(q): return np.concatenate([q[:, :1], q[:, 1:] @ _C.T], 1)      # the axis turns with the frame
    Q = {k: qfix(cq(v)) for k, v in Q.items()}
    leg = np.median(np.linalg.norm(J['ltibia'] - J['lfemur'], axis=1) + np.linalg.norm(J['lfoot'] - J['ltibia'], axis=1))
    S = lambda v: smooth(v, sigma)
    q = {'pelvis': Q['root'], 'spine_01': Q['lowerback'], 'spine_02': Q['upperback'], 'spine_03': Q['thorax'],
         'neck_01': qnlerp(Q['lowerneck'], Q['upperneck'], np.full(len(Q['root']), 0.5)), 'head': Q['head']}
    pos = {'pelvis': 0.5 * (J['lfemur'] + J['rfemur'])}; d = {}; con = {}
    for s in SIDES:
        q['clavicle_' + s] = Q[s + 'clavicle']; q['foot_' + s] = Q[s + 'foot']; q['ball_' + s] = Q[s + 'toes']
        pos['ank_' + s] = J[s + 'foot']
        d['knee_' + s] = qrot(Q[s + 'femur'], np.array([1.0, 0, 0]))
        d['upperarm_' + s] = J[s + 'radius'] - J[s + 'humerus']; d['lowerarm_' + s] = J[s + 'hand'] - J[s + 'radius']
        d['hand_' + s] = J[s + 'fingers_end'] - J[s + 'hand']; d['palm_' + s] = qrot(Q[s + 'hand'], np.array([0, 0, -1.0]))
    fl = min(np.percentile(J[s + 'toes'][:, 2], 3) for s in SIDES)          # the floor under the balls of the feet
    for s in SIDES:
        con[s] = contacts(J[s + 'foot'], J[s + 'toes'], fl)
    # the capture's foot rotation carries a small standing offset per subject: level it over the flat-footed frames
    for s in SIDES:
        flat = con[s].min(1) > 0
        if flat.sum() > 8:
            up = _n(qrot(q['foot_' + s][flat], np.array([0, 0, 1.0])).mean(0)[None])[0]
            # express the tilt in the foot's own frame (constant offset)
            loc = _n(np.array([qrot(qinv(x), np.array([0, 0, 1.0])) for x in q['foot_' + s][flat]]).mean(0)[None])[0]
            ax = np.cross(np.array([0, 0, 1.0]), loc); ang = math.asin(min(1.0, np.linalg.norm(ax)))
            if ang > 1e-4:
                off = qaxis(ax / np.linalg.norm(ax), ang)
                q['foot_' + s] = qmul(q['foot_' + s], off); q['ball_' + s] = qmul(q['ball_' + s], off)
    m = Motion({k: S(v - np.array([0, 0, fl])) / leg for k, v in pos.items()}, {k: qfix(_n(S(v))) for k, v in q.items()},
               {k: _n(smooth(_n(v), 4.0 if k[:4] == 'palm' else sigma)) for k, v in d.items()}, con, name)
    return neutral(m)

TRUNK = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r')
def neutral_of(m):
    """the actor's own mean upright posture: {bone: heading-relative rotation}. The skeleton's zero is not how the actor
    stands (a swayed back, a head carried forward), so it must not be put on our figure."""
    z = m.pos['pelvis'][:, 2]; up = z > np.percentile(z, 95) - 0.05
    lean = np.degrees(np.arccos(np.clip(qrot(m.q['spine_03'], np.array([0, 0, 1.0]))[:, 2], -1, 1))); up &= lean < np.percentile(lean[up], 60) + 6
    hz = qinv(qyaw(m.heading())); out = {}
    for b in TRUNK:
        r = qfix(qmul(hz, m.q[b]))[up]
        if b in ('neck_01', 'head'):                          # how far it is carried forward, not where they looked
            f = qrot(r, np.array([1.0, 0, 0])); q = qaxis((0, 1, 0), np.median(np.arctan2(-f[:, 2], np.hypot(f[:, 0], f[:, 1]))))
        else: q = r.mean(0)
        out[b] = q / np.linalg.norm(q)
    return out

def neutral(m, ref=None, pitch=dict(spine_01=1.0, spine_02=1.5, spine_03=2.0, neck_01=4.0, head=2.0)):
    """re-zero the trunk, neck, head and shoulders on the actor's own upright posture (ref: neutral_of() of another clip
    of the same person, for a take in which they never stand straight)"""
    ref = neutral_of(m) if ref is None else ref; m = m.copy()
    for b in TRUNK:
        off = qinv(ref[b]); m.q[b] = qfix(qmul(qmul(m.q[b], off), qaxis((0, 1, 0), np.array(math.radians(pitch.get(b, 0.0))))))
    # the arms hang from the chest: nothing to do, their directions are absolute
    return m

def contacts(ank, ball, floor, v_on=0.25, hz=0.05):
    """(n,2) heel / ball on the floor: low and nearly still (a little hysteresis, gaps under 4 frames closed)"""
    out = []
    a0 = np.percentile(ank[:, 2], 8)
    for p, z0 in ((ank, a0), (ball, floor)):
        v = np.linalg.norm(np.gradient(smooth(p, 1.5), axis=0), axis=1) * FPS
        on = (v < v_on) & (p[:, 2] < z0 + hz); loose = (v < 1.7 * v_on) & (p[:, 2] < z0 + 1.4 * hz)
        for _ in range(3): on = on | (loose & (np.r_[on[1:], False] | np.r_[False, on[:-1]]))
        out.append(_tidy(on, 5, 6))
    return np.stack(out, 1).astype(float)

def _runs(on):
    e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); return list(zip(e[::2], e[1::2]))

def _tidy(on, gap, short):
    on = on.copy()
    for a, b in _runs(~on):
        if b - a < gap and a > 0 and b < len(on): on[a:b] = True
    for a, b in _runs(on):
        if b - a < short: on[a:b] = False
    return on

def save(m, name):
    os.makedirs(TAKES, exist_ok=True); D = {}
    for k, v in m.pos.items(): D['p_' + k] = v.astype(np.float32)
    for k, v in m.q.items(): D['q_' + k] = np.round(v * 32000).astype(np.int16)
    for k, v in m.d.items(): D['d_' + k] = np.round(v * 32000).astype(np.int16)
    for k, v in m.con.items(): D['c_' + k] = v.astype(np.uint8)
    np.savez_compressed(os.path.join(TAKES, name + '.npz'), marks=json.dumps(m.marks), **D)

def quiet(m, z=0.93, v=0.15):
    """frames (bool) in which the actor simply stands: both feet flat, hips up and still"""
    p = m.pos['pelvis']; sp = np.linalg.norm(np.gradient(smooth(p, 3.0), axis=0), axis=1) * FPS
    return (sp < v) & (m.con['l'].min(1) > 0) & (m.con['r'].min(1) > 0) & (p[:, 2] > z)

FWD = 0.045                                                              # leg lengths: how far people's hips stand in front of their ankles
def upright(m, up=6.0):
    """take out what belongs to the capture's skeleton, not to the movement: hips carried up to 15 cm in front of the
    ankles (our figure would lean as if falling), legs measured a little short (it would stand with soft knees), and a
    head that tips back further than `up` degrees"""
    m = m.copy(); h = m.heading(); hz = qinv(qyaw(h)); p = m.pos['pelvis']; st = quiet(m)
    f = 0.5 * sum(qrot(hz, p - m.pos['ank_' + s])[:, 0] for s in SIDES); hi = p[:, 2] > 0.93
    sp = np.linalg.norm(np.gradient(smooth(p[:, :2], 3.0), axis=0), axis=1) * FPS; go = hi & (sp > 0.4)
    # standing and walking are measured apart (a step forward stands differently than it walks) and faded into each other
    ws = smooth(st.astype(float)[:, None], 14.0)[:, 0]; ws = np.clip(ws / max(ws.max(), 1e-6), 0, 1) if st.sum() > 12 else 0 * ws
    if go.sum() <= 60: ws = np.ones(m.n)
    fs = float(np.median(f[st])) if st.sum() > 12 else (float(f[hi].mean()) + 0.01 if hi.sum() > 60 else FWD)
    fw = float(f[go].mean()) + 0.01 if go.sum() > 60 else fs
    cap = lambda x: -max(0.0, min(0.14, x - FWD))
    off = ws * cap(fs) + (1 - ws) * cap(fw); p += off[:, None] * np.stack([np.cos(h), np.sin(h), 0 * h], 1)
    con = (m.con['l'].min(1) > 0) | (m.con['r'].min(1) > 0)
    e = np.max([np.linalg.norm(p - m.pos['ank_' + s], axis=1) * np.where(m.con[s].min(1) > 0, 1.0, 0.0) for s in SIDES], 0)
    lift = lambda pick, pc: max(0.0, min(0.05, 1.0 - float(np.percentile(e[pick], pc)))) if pick.sum() > 12 else 0.0
    p[:, 2] += (ws * lift(st if st.sum() > 12 else con & hi, 50 if st.sum() > 12 else 95) + (1 - ws) * lift(con & go, 90)) * ss((p[:, 2] - 0.7) / 0.22)
    d = qrot(m.q['head'], np.array([1.0, 0, 0])); a = np.degrees(np.arcsin(np.clip(d[:, 2], -1, 1))); over = np.maximum(0, a - up)
    if over.max() > 0:
        cut = smooth((over - 6.0 * np.tanh(over / 6.0))[:, None], 4.0)[:, 0]      # soft: at most `up` + 6 degrees
        side = qrot(qyaw(yaw_of(m.q['head'])), np.array([0, 1.0, 0]))
        for b, k in (('neck_01', 0.5), ('head', 1.0)): m.q[b] = qfix(qmul(qaxis(side, np.radians(cut * k)), m.q[b]))
    return m

def stand(m, side=0.6, fwd=0.6, sigma=16.0):
    """how a standing person carries a weight shift. The takes' actors rock 8-13 cm from foot to foot every second or two and
    the capture's stiff trunk goes along, so our figure tipped from the ankles like a plank. While both feet stand still:
    the quick part of the rocking goes, `side` of the slow part stays, the hip on the free side drops (its knee softens by
    itself), and the back curves over the standing leg so the shoulders travel only half as far as the hips."""
    if m.marks.get('stood'): return m
    m = m.copy(); m.marks = dict(m.marks, stood=1); n = m.n; p = m.pos['pelvis']; a, b = m.pos['ank_l'], m.pos['ank_r']
    v = lambda x: np.linalg.norm(np.gradient(smooth(x, 3.0), axis=0), axis=1) * FPS
    on = (m.con['l'].min(1) > 0) & (m.con['r'].min(1) > 0) & (p[:, 2] > 0.93) & (v(p) < 0.35) & (np.linalg.norm((a - b)[:, :2], axis=1) < 0.5)
    if on.sum() < 12: return m
    k = 12; on = np.min(np.stack([np.pad(on.astype(float), k, 'edge')[i:i + n] for i in range(2 * k + 1)]), 0)      # fades in after the last step, out before the next
    w = smooth(on[:, None], 6.0)[:, 0]; h = m.heading(); L = np.stack([-np.sin(h), np.cos(h)], 1); F = np.stack([np.cos(h), np.sin(h)], 1)
    c = (p - 0.5 * (a + b))[:, :2]; x = (c * L).sum(1); y = (c * F).sum(1)
    slow = lambda z: smooth(z[:, None], sigma)[:, 0]
    x1 = side * slow(x); y1 = FWD + fwd * (slow(y) - FWD)
    p[:, :2] += (w * (x1 - x))[:, None] * L + (w * np.clip(y1 - y, -0.06, 0.06))[:, None] * F
    t = w * np.clip(x1, -0.09, 0.09)
    for bone, deg in (('pelvis', 60.0), ('spine_01', 85.0), ('spine_02', 70.0)): m = m.add_turn([bone], (1.0, 0, 0), t * deg)
    return m

def settle(m, still=1.0, sigma=110.0, rest=0.10):
    """a person who stands and waits RESTS: the takes' actors rock, turn and look about without a break (the hips 15 cm from
    foot to foot, the head at 100-130 mm/s at every moment), and on screen that reads as shaking. While both feet stand still,
    the hips, trunk, neck, head and arms keep only their slow drift (gaussian of `sigma` frames) and `rest` of everything
    quicker; the feet are not touched, a step in the take keeps its weight shift. Call it on the bare take, BEFORE what is
    meant (body cues, weight_shift, sigh, lean, breathing) is put on. still = 0..1, how much of this is done.
        m = act.settle(act.load('113_21_stand'))"""
    if still <= 0.0 or m.n < 8: return m
    m = m.copy(); n = m.n; p = m.pos['pelvis']; a, b = m.pos['ank_l'], m.pos['ank_r']
    v = lambda x: np.linalg.norm(np.gradient(smooth(x, 3.0), axis=0), axis=1) * FPS
    on = (m.con['l'].min(1) > 0) & (m.con['r'].min(1) > 0) & (p[:, 2] > 0.90) & (v(a) < 0.12) & (v(b) < 0.12)
    if on.sum() < 30: return m
    still = still * (0.35 + 0.65 * float(ss((float(np.median(v(p)[on])) - 0.020) / 0.025)))         # an actor who stood quietly already keeps most of it (else he freezes)
    e = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    for i, j in zip(e[::2], e[1::2]):                                                            # each stretch by itself: a step puts the body somewhere else
        if j - i < 30: continue
        t = np.arange(j - i); w = np.ones(j - i)
        if i > 0: w = w * ss(t / 40.0)                                                           # fades in after a step, out before the next
        if j < n: w = w * ss((j - i - 1 - t) / 40.0)
        w = w * still * (1.0 - rest); W = w[:, None]; x = p[i:j]; p[i:j] = x + W * (smooth(x, sigma) - x)
        for c in m.q:
            if not c.startswith(('foot', 'ball')): q = qfix(m.q[c][i:j]); m.q[c][i:j] = qnlerp(q, _n(smooth(q, sigma)), w)
        for c in m.d: x = m.d[c][i:j]; m.d[c][i:j] = _n(x + W * (_n(smooth(x, sigma)) - x))
    for c in m.q: m.q[c] = qfix(m.q[c])
    return m

_CACHE = {}
def load(name):
    """a stored take (motions/takes/<name>.npz)"""
    if name not in _CACHE:
        f = [p for p in (os.path.join(d, name + '.npz') for d in (TAKES, os.environ.get('ACT_TAKES', TAKES))) if os.path.exists(p)]
        if not f: raise FileNotFoundError('act: no take %r in %s' % (name, TAKES))
        z = np.load(f[0]); g = lambda p: {k[2:]: z[k].astype(float) for k in z.files if k.startswith(p)}
        m = Motion(g('p_'), {k: _n(v) for k, v in g('q_').items()}, {k: _n(v) for k, v in g('d_').items()}, g('c_'), name)
        m.marks = json.loads(str(z['marks'])); _CACHE[name] = stand(upright(m))
    return _CACHE[name].copy()

# ---------------------------------------------------------------- our figure's feet and legs
class Geom:
    """the few lengths of a figure the feet need (body space, metres, x forward)"""
    def __init__(self, P):
        import human
        keep = {k: P[k] for k in ('seated', 'bend', 't', '_kdir') if k in P}             # building a performance must not change the pose the figure is in
        human._fk_setup(P); P.update(keep); r = P['rest']; self.leg = P['leg']; self.ank = {}; self.heel = {}; self.ball = {}; self.toe = {}
        self.thigh = {}; self.calf = {}
        self.hip = np.array(0.5 * (r['thigh_l'] + r['thigh_r'])); self.hipoff = {}
        for s in SIDES:
            a = np.array(r['foot_' + s]); b = np.array(r['ball_' + s]); t = np.array(P['rest_tail']['ball_' + s])
            bk = a - b; bk[2] = 0; bk /= np.linalg.norm(bk)
            self.ank[s] = a; self.ball[s] = np.array([b[0], b[1], 0]) - a; self.toe[s] = np.array([t[0], t[1], 0]) - a
            self.heel[s] = np.array([a[0], a[1], 0]) + bk * 0.035 - a
            self.thigh[s] = (r['calf_' + s] - r['thigh_' + s]).length; self.calf[s] = (r['foot_' + s] - r['calf_' + s]).length
            self.hipoff[s] = np.array(r['thigh_' + s]) - self.hip

def ankle_lift(m, G):
    """{side: metres} our ankle's height over a flat foot minus the actor's (heels, shoes): the whole leg rides on it"""
    out = {}
    if 'lift' in m.con: return {s: float(np.median(m.con['lift'][:, i])) for i, s in enumerate(SIDES)}      # hanging legs (hang_legs): no flat foot to measure on
    for s in SIDES:
        z = m.pos['ank_' + s][:, 2] * G.leg; flat = m.con[s].min(1) > 0
        out[s] = float(G.ank[s][2] - (np.median(z[flat]) if flat.sum() > 5 else np.percentile(z, 5)))
    return out

def soft_knees(pf, sigma=2.5, low=0.003):
    """a leg stretched to its last millimetres turns 1 cm of length into 15 degrees of knee, so the knee snapped when a foot
    landed. The knee's bend is smoothed over time and the ankle follows along the leg: 2-3 mm on a planted foot, about a
    centimetre for the moment of a landing. (Found, measured and cured by the English long video, 23 Dec 2026.) Performance
    calls it; low = how far down a foot may go (m)."""
    G = pf.g; pq = pf.m.q['pelvis']
    for s in SIDES:
        a, b = G.thigh[s], G.calf[s]; v = pf.ank[s] - (pf.pel + qrot(pq, G.hipoff[s])); d = np.maximum(np.linalg.norm(v, axis=1), 1e-6)
        f = np.pi - np.arccos(np.clip((a * a + b * b - np.minimum(d, (a + b) * 0.9999) ** 2) / (2 * a * b), -1, 1)); f = smooth(f[:, None], sigma)[:, 0]
        d2 = np.sqrt(a * a + b * b + 2 * a * b * np.cos(f)); new = pf.ank[s] - v / d[:, None] * (d - d2)[:, None]
        new[:, 2] = np.maximum(new[:, 2], pf.ank[s][:, 2] - low); pf.ank[s] = new
    return pf

class Performance:
    """a Motion fitted to a figure: feet locked to one footprint per stance, legs in reach, ready to pose.
    ground: f(x, y) -> floor height (steps, a bus floor). scale: stride scale on top of the leg length.
    yaw_free: degrees a planted foot may still turn (a pivot in a turn on the spot) before it is kept as one print."""
    def __init__(self, P, m, ground=None, reach=0.9975, yaw_free=7.0, z_off=None, lock=True, knee_soft=0.0, base=None, floor_z=None):
        self.m = m; self.g = Geom(P); G = self.g; L = G.leg; n = m.n; self.n = n; self.ground = ground
        if base is not None or floor_z: self.base = floor_base(base, floor_z)
        self.pel = m.pos['pelvis'] * L; self.ank = {s: m.pos['ank_' + s] * L for s in SIDES}
        # the actor's ankle height differs from ours: same height above the floor when flat
        dz = ankle_lift(m, G)
        for s in SIDES: self.ank[s] = self.ank[s] + np.array([0, 0, dz[s]])
        self.pel = self.pel + np.array([0, 0, 0.5 * (dz['l'] + dz['r'])])
        if z_off is not None: self.pel = self.pel + np.stack([np.zeros(n), np.zeros(n), np.broadcast_to(z_off, (n,))], 1)
        self.fq = {s: m.q['foot_' + s].copy() for s in SIDES}; self.bq = {s: m.q['ball_' + s].copy() for s in SIDES}
        self.prints = {s: [] for s in SIDES}
        if lock:
            for s in SIDES: wide = self._time_steps(s); self._lock(s, yaw_free); self._lift_steps(s, wide)
        self._legs(reach); soft_knees(self)
        self.head = m.heading(); self.hang = hang_of(m)

    def _gz(self, x, y): return 0.0 if self.ground is None else float(self.ground(x, y))

    def _time_steps(self, s, amax=22.0, most=0.34):
        """time for every step: where two takes are joined a foot can leave one print and stand on the next, 20 cm away, a
        tenth of a second later (it snapped over the floor). It leaves earlier and lands later until the step needs no more
        than amax m/s2. Ordinary steps are long enough and stay as they are. (Found and cured by the English long video.)"""
        con = self.m.con[s].copy(); on = _tidy((con[:, 0] > 0) | (con[:, 1] > 0), 3, 4); runs = _runs(on); wide = []; ball = self.ank[s] + qrot(self.fq[s], self.g.ball[s])
        def spot(i0, i1): both = np.flatnonzero((con[i0:i1] > 0).all(1)) + i0; return np.median(ball[both if len(both) else slice(i0, i1), :2], 0)
        for (a0, a1), (b0, b1) in zip(runs[:-1], runs[1:]):
            d = float(np.linalg.norm(spot(b0, b1) - spot(a0, a1))); short = int(math.ceil(FPS * min(most, math.sqrt(6 * d / amax)))) - (b0 - a1)
            if d < 0.02 or short <= 0: continue
            x = min(short - short // 2, max(0, a1 - a0 - 6)); y = min(short - x, max(0, b1 - b0 - 6)); x = min(short - y, max(0, a1 - a0 - 6))
            con[a1 - x:b0 + y] = 0; wide.append((a1 - x, b0 + y, d))
        if wide: self.m = self.m.copy(); self.m.con[s] = con
        return wide

    def _lift_steps(self, s, wide, lift=0.05):
        for g0, g1, d in wide: self.ank[s][g0:g1, 2] += min(lift, 0.25 * d) * np.sin(np.pi * np.arange(1, g1 - g0 + 1) / (g1 - g0 + 1.0)) ** 2

    def _lock(self, s, yaw_free):
        G = self.g; m = self.m; n = self.n; a = self.ank[s]; fq = self.fq[s]; bq = self.bq[s]
        heel, ball = m.con[s][:, 0] > 0, m.con[s][:, 1] > 0; on = _tidy(heel | ball, 3, 4)
        a2 = a.copy(); q2 = fq.copy(); b2 = bq.copy(); runs = _runs(on); yaw = np.unwrap(yaw_of(fq))
        dz_print = []
        for i0, i1 in runs:
            both = np.flatnonzero(heel[i0:i1] & ball[i0:i1]) + i0
            if len(both) == 0: both = np.arange(i0, i1)
            bl = a[both] + qrot(fq[both], G.ball[s]); bp = np.median(bl, 0)
            y = yaw[i0:i1]
            turn = math.degrees(yaw[both].max() - yaw[both].min())
            if turn < yaw_free: yy = np.full(i1 - i0, np.median(yaw[both]))
            else: yy = smooth(y[:, None], 4.0)[:, 0]
            z = self._gz(bp[0], bp[1])
            f0, f1 = both[0], both[-1]
            qf = qyaw(yy)                                             # flat, at this heading
            # the foot is flat from f0 to f1; before that it rolls over the heel, after it over the ball
            for i in range(i0, i1):
                rel = qmul(qinv(qyaw(yaw[i])), fq[i])                  # pitch and roll of the actor's foot
                k = 0.0
                if i < f0: k = ss((f0 - i) / 6.0)
                elif i > f1: k = ss((i - f1) / 6.0)
                rel = qnlerp(np.array([1.0, 0, 0, 0]), rel, np.array(k)); q2[i] = qmul(qf[i - i0], rel)
                P0 = np.array([bp[0], bp[1], z])
                up = qrot(rel, np.array([1.0, 0, 0]))[2]; b2[i] = q2[i] if up > 0 else qf[i - i0]     # toes up: the heel carries the foot; toes down: the ball
                a2[i] = P0 + qrot(qyaw(yy[(f0 if i < f0 else i) - i0]), G.heel[s] - G.ball[s]) - qrot(q2[i], G.heel[s]) if up > 0 else P0 - qrot(q2[i], G.ball[s])
            self.prints[s].append((i0 / FPS, i1 / FPS, (float(bp[0]), float(bp[1]), z), float(np.median(yy))))
        # in the air: the correction runs smoothly from one print to the next
        ca = a2 - a; ed = [(-1, None)] ; last = None
        def corr_q(i): return qmul(q2[i], qinv(fq[i]))
        gaps = []; prev = None
        for i0, i1 in runs + [(n, n)]:
            gaps.append((0 if prev is None else prev, i0)); prev = i1
        for g0, g1 in gaps:
            if g1 <= g0: continue
            A = ca[g0 - 1] if g0 > 0 else None; B = ca[g1] if g1 < n else None
            qA = corr_q(g0 - 1) if g0 > 0 else None; qB = corr_q(g1) if g1 < n else None
            if A is None and B is None: continue
            if A is None: A, qA = B, qB
            if B is None: B, qB = A, qA
            u = ss(np.arange(1, g1 - g0 + 1) / (g1 - g0 + 1.0))
            a2[g0:g1] = a[g0:g1] + A * (1 - u)[:, None] + B * u[:, None]
            qc = qnlerp(np.broadcast_to(qA, (g1 - g0, 4)), np.broadcast_to(qB, (g1 - g0, 4)), u)
            q2[g0:g1] = qmul(qc, fq[g0:g1])
            # the toes: from the push-off bend back to the actor's, then level with the foot for the landing
            rel = np.array([qmul(qinv(fq[i]), bq[i]) for i in range(g0, g1)]); b2[g0:g1] = qmul(q2[g0:g1], rel)
            if g0 > 0:
                r0 = qmul(qinv(q2[g0 - 1]), b2[g0 - 1]); kk = 1 - ss(np.arange(1, g1 - g0 + 1) / 8.0)
                b2[g0:g1] = qmul(q2[g0:g1], qnlerp(rel, np.broadcast_to(r0, rel.shape), kk))
            # never through the floor
            for i in range(g0, g1):
                pts = [a2[i] + qrot(q2[i], G.heel[s]), a2[i] + qrot(q2[i], G.ball[s])]
                tip = pts[1] + qrot(b2[i], G.toe[s] - G.ball[s]); pts.append(tip)
                low = min(p[2] - self._gz(p[0], p[1]) for p in pts)
                if low < 0: a2[i, 2] -= low
        q2 = qfix(q2); b2 = qfix(b2)
        self.ank[s] = a2; self.fq[s] = q2; self.bq[s] = b2

    def _legs(self, reach):
        """the body follows the floor under the feet, then comes down where a leg would have to stretch"""
        G = self.g; n = self.n; pel = self.pel.copy()
        if self.ground is not None:
            base = np.zeros(n)
            z = {s: np.full(n, np.nan) for s in SIDES}
            for s in SIDES:
                for t0, t1, p, _ in self.prints[s]: z[s][int(t0 * FPS + .5):int(t1 * FPS + .5)] = p[2]
                idx = np.flatnonzero(~np.isnan(z[s]))
                z[s] = np.interp(np.arange(n), idx, z[s][idx]) if len(idx) else np.zeros(n)
            base = smooth((0.5 * (z['l'] + z['r']))[:, None], 9.0)[:, 0]; pel[:, 2] += base
        pel = pel + self._upright(pel)
        need = np.zeros(n); pq = self.m.q['pelvis']
        still = smooth(quiet(self.m).astype(float)[:, None], 10.0)[:, 0]                 # who stands, stands on straight legs
        for s in SIDES:
            hip = pel + qrot(pq, G.hipoff[s]); v = hip - self.ank[s]; lim = (reach + (max(reach, 0.999) - reach) * still) * (G.thigh[s] + G.calf[s])
            hor = np.minimum(np.linalg.norm(v[:, :2], axis=1), lim * 0.999)
            need = np.maximum(need, v[:, 2] - np.sqrt(lim * lim - hor * hor))
        if need.max() > 0:
            k = 7; pad = np.pad(need, k, 'edge'); mx = np.max(np.stack([pad[i:i + n] for i in range(2 * k + 1)]), 0)
            pel[:, 2] -= smooth(mx[:, None], 3.5)[:, 0]
        self.drop = float(need.max()); self.pel = pel

    def _upright(self, pel, ext=0.998, cap=0.07, half=0.45):
        """people stand and walk on straight legs: where the hips ride so low that no leg gets straight within a step's
        time (the actor's leg was measured short, or a stride was shortened), the body comes up until one does. Nothing
        happens while somebody sits, squats or stands on two different levels."""
        G = self.g; n = self.n; pq = self.m.q['pelvis']; up = np.full(n, 9.0); hh = np.zeros(n); L = 0.5 * sum(G.thigh[s] + G.calf[s] for s in SIDES); zz = {}
        for s in SIDES:
            v = pel + qrot(pq, G.hipoff[s]) - self.ank[s]; lim = ext * (G.thigh[s] + G.calf[s]); hor = np.minimum(np.linalg.norm(v[:, :2], axis=1), lim * 0.999)
            on = self.m.con[s].max(1) > 0; up = np.minimum(up, np.where(on, np.sqrt(lim * lim - hor * hor) - v[:, 2], 9.0)); hh = np.maximum(hh, v[:, 2])
            zz[s] = np.array([self._gz(a[0], a[1]) for a in self.ank[s]]) if self.ground is not None else np.zeros(n)
        up = np.where(up > 8.0, np.nan, up); idx = np.flatnonzero(~np.isnan(up))
        if len(idx) == 0: return np.zeros((n, 3))
        up = np.clip(np.interp(np.arange(n), idx, up[idx]), 0.0, cap * L); k = int(half * FPS)
        run = lambda a, f: f(np.stack([np.pad(a, k, 'edge')[i:i + n] for i in range(0, 2 * k + 1, 3)]), 0)
        w = ss((run(hh, np.min) / L - 0.88) / 0.06) * (run(np.abs(zz['l'] - zz['r']), np.max) < 1e-3)
        up = smooth((run(up, np.min) * w)[:, None], 9.0)[:, 0]; self.rise = float(up.max())
        return np.stack([0 * up, 0 * up, up], 1)

    @property
    def seconds(self): return (self.n - 1) / FPS

    def sample(self, t):
        x = min(max(t * FPS, 0.0), self.n - 1.0); i = min(int(x), self.n - 2) if self.n > 1 else 0; w = x - i; j = min(i + 1, self.n - 1)
        L = lambda a: a[i] * (1 - w) + a[j] * w; Q = lambda a: qnlerp(a[i], a[j], np.array(w))
        if self.__dict__.get('_spd') is None:                            # m/s of the hips over the floor, seen 0.2 s ahead and back (free_arm lets go before the first step)
            v = np.linalg.norm(np.gradient(smooth(self.pel[:, :2], 6.0), axis=0), axis=1) * FPS if self.n > 2 else np.zeros(self.n); e = 12; q = np.pad(v, e, 'edge'); self._spd = smooth(np.max(np.stack([q[j_:j_ + self.n] for j_ in range(0, 2 * e + 1, 3)]), 0)[:, None], 4.0)[:, 0]
        return dict(spd=float(L(self._spd)), hang={s: float(self.hang[s][i] * (1 - w) + self.hang[s][j] * w) for s in SIDES}, pel=L(self.pel), ank={s: L(self.ank[s]) for s in SIDES}, head=float(self.head[i] * (1 - w) + self.head[j] * w),
                    q=dict({k: Q(v) for k, v in self.m.q.items() if k[:4] not in ('foot', 'ball')},
                           **{'foot_' + s: Q(self.fq[s]) for s in SIDES}, **{'ball_' + s: Q(self.bq[s]) for s in SIDES}),
                    d={k: L(v) / max(np.linalg.norm(L(v)), 1e-9) for k, v in self.m.d.items()})

    base = (0.0, 0.0, 0.0)      # where the whole performance is moved to (see floor_base); pose(base=...) overrides it for one call

    def pose(self, P, t, base=None, eyes=True, hands=True, tense=None):
        """put frame t on the figure. base = offset of the whole performance (e.g. the floor the scene stands on; default:
        self.base). Afterwards the arms are free:
        hold_*, _arm_to, clip_arm ... may take one over (their body space is the root at the pelvis, turned to the heading)."""
        apply(P, self.sample(t), t, base=self.base if base is None else base, eyes=eyes, hands=hands, tense=tense)

def _limit(q, deg):
    """a rotation held to deg (soft over the last quarter)"""
    q = q * (1.0 if q[0] >= 0 else -1.0); a = 2 * math.acos(min(1.0, q[0])); m = math.radians(deg); s = 0.75 * m
    if a <= s: return q
    b = s + (m - s) * math.tanh((a - s) / (m - s)); v = q[1:] / max(np.linalg.norm(q[1:]), 1e-9)
    return np.concatenate([[math.cos(b / 2)], math.sin(b / 2) * v])

def _pow(q, k):
    q = q * (1.0 if q[0] >= 0 else -1.0); a = 2 * math.acos(min(1.0, q[0])); n = np.linalg.norm(q[1:])
    if n < 1e-9: return np.array([1.0, 0, 0, 0])
    return np.concatenate([[math.cos(a * k / 2)], math.sin(a * k / 2) * q[1:] / n])

def _share(Q):
    """the captured back bends in one joint; ours shares the same bend over three (and the neck carries its part)"""
    r = _limit(qmul(qinv(Q['pelvis']), Q['spine_03']), 72.0)
    Q['spine_01'] = qmul(Q['pelvis'], _pow(r, 0.38)); Q['spine_02'] = qmul(Q['pelvis'], _pow(r, 0.70)); old = Q['spine_03']
    Q['spine_03'] = qmul(Q['pelvis'], r); d = qmul(Q['spine_03'], qinv(old))
    for c in ('clavicle_l', 'clavicle_r'): Q[c] = qmul(Q['spine_03'], _limit(qmul(qinv(Q['spine_03']), qmul(d, Q[c])), 28.0))
    h = _limit(qmul(qinv(Q['spine_03']), Q['head']), 78.0); Q['neck_01'] = qmul(Q['spine_03'], _pow(h, 0.45)); Q['head'] = qmul(Q['spine_03'], h)

def _ankle(bind, r):
    """a foot kept inside the ankle's range (a deep step back can ask 2-3 degrees more)"""
    import limits
    from mathutils import Quaternion
    sw, tw = limits.swing_twist((bind.inverted() @ r).to_quaternion()); A, T = limits.CONE['foot']; sw = Quaternion(_limit(np.array(sw), A - 0.5))
    T = math.radians(T - 0.5); s = 0.75 * T; b = tw if abs(tw) < s else math.copysign(s + (T - s) * math.tanh((abs(tw) - s) / (T - s)), tw)
    return bind @ (sw @ Quaternion((0, 1, 0), b)).to_matrix()

def _pron(a):
    """forearm + wrist turn that brings the palm where the actor's is: as asked up to 80 deg, and back to 0 at 180, so a
    palm the capture lost for a moment cannot flip the hand over"""
    m = math.radians(80.0); x = abs(a)
    return math.copysign(x if x <= m else m * (math.pi - x) / (math.pi - m), a)

def _seen(r3, want):
    """how well a palm direction tells a turn about the bone (0 when it points along it: the angle would then jump)"""
    y = r3.col[1].normalized(); return float(ss((want - y * want.dot(y)).length / 0.55))

# ---------------------------------------------------------------- hands: from the body's own arm to a hold and back
def _bs(P):
    """armature -> body space (the space of P['T'] and of the kit's holds)"""
    from mathutils import Matrix
    return P['arm'].matrix_basis.copy() if P['arm'].parent is P['body'] else P['body'].matrix_world.inverted() @ P['arm'].matrix_world

def arm_state(P, side):
    """this moment's arm, however it was made (FK or IK): matrices in body space + the finger poses"""
    import bpy
    bpy.context.view_layer.update(); B = _bs(P); pb = P['arm'].pose.bones
    st = {b: B @ pb['%s_%s' % (b, side)].matrix for b in ('clavicle', 'upperarm', 'lowerarm', 'hand')}
    st['fing'] = {}; st['side'] = side
    for b in pb['hand_' + side].children_recursive: st['fing'][b.name] = b.matrix_basis.to_quaternion()
    return st

def _chest_now(P, side):
    """where the bone the collar bone hangs on stands at this moment, in body space: worked out from the pose itself, so it holds
    before the view layer is fresh. P['_M'] keeps the chest as the capture left it, and a lean, a shrug or a gesture clip may
    have moved it since: hung on that one the whole arm dropped 2 to 3 cm in the first and the last frame of the gesture"""
    from mathutils import Matrix
    b = P['arm'].pose.bones['clavicle_' + side].parent; m = Matrix.Identity(4)
    while b is not None:
        q = b.parent; r = b.bone.matrix_local if q is None else q.bone.matrix_local.inverted() @ b.bone.matrix_local
        m = r @ b.matrix_basis @ m; b = q
    return _bs(P) @ m

def _swivel(S, E, W):
    u = (W - S).normalized(); e = E - S; e = e - u * e.dot(u); return e

def set_arm(P, A, B, k, kf=None, lift=0.0, elbow=None):
    """put the arm k of the way from state A to state B (0..1): the wrist travels on a slightly raised arc (lift, m), the
    elbow swings along, the hand turns with it; kf = the same for the fingers. Ends with the arm on FK."""
    import bpy
    from mathutils import Matrix, Vector
    s = A['side']; pb = P['arm'].pose.bones; iB = _bs(P).inverted(); kf = k if kf is None else kf
    pb['lowerarm_' + s].constraints['IK'].influence = 0.0; pb['hand_' + s].constraints['Copy Rotation'].influence = 0.0
    def mixr(a, b, x): return a.to_quaternion().slerp(b.to_quaternion(), x).to_matrix()
    c = mixr(A['clavicle'], B['clavicle'], k); ch = A['clavicle'].translation
    Mc = Matrix.Translation(ch) @ c.to_4x4()
    # the shoulder joint rides on the collar bone
    So = (A['clavicle'].inverted() @ A['upperarm'].translation); S = Mc @ So
    wa, wb = A['hand'].translation, B['hand'].translation
    W = wa.lerp(wb, k); W.z += lift * math.sin(math.pi * k) if 0 < k < 1 else 0.0
    l1 = (A['lowerarm'].translation - A['upperarm'].translation).length; l2 = (A['hand'].translation - A['lowerarm'].translation).length
    ea = _swivel(A['upperarm'].translation, A['lowerarm'].translation, wa); eb = _swivel(B['upperarm'].translation, B['lowerarm'].translation, wb)
    for e, o in ((ea, eb), (eb, ea)):
        if e.length < 0.04: e += (o.normalized() if o.length > 1e-6 else Vector((-1, 0, -0.3))) * 0.02 * (1 - e.length / 0.04)      # fades in: a hard limit made the elbow snap
    e = ea.normalized().lerp(eb.normalized(), k)
    if elbow is not None: e = e + Vector(elbow) * math.sin(math.pi * k)
    v = W - S; d = min(v.length, (l1 + l2) * 0.9995); u = v.normalized(); e = e - u * e.dot(u); e.normalize()
    ca = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))); E = S + (u * ca + e * math.sqrt(1 - ca * ca)) * l1; W = S + u * d
    def limb(x, a, b):                                            # each end's own twist, carried by the shortest swing
        ra = a.to_3x3(); rb = b.to_3x3()
        qa = ra.col[1].normalized().rotation_difference(x).to_matrix() @ ra; qb = rb.col[1].normalized().rotation_difference(x).to_matrix() @ rb
        return mixr(qa, qb, k)
    Mu = Matrix.Translation(S) @ limb((E - S).normalized(), A['upperarm'], B['upperarm']).to_4x4()
    Ml = Matrix.Translation(E) @ limb((W - E).normalized(), A['lowerarm'], B['lowerarm']).to_4x4()
    # the hand turns the short way round in space; but between two poses that are almost half a turn apart the short way flips from one
    # frame to the next (a card carried in a swinging arm, then held flat to a reader: 13 cm in one frame): there it goes the way
    # the forearm and the wrist can turn, which has only one answer
    qa, qb = A['hand'].to_quaternion(), B['hand'].to_quaternion(); far = float(ss((math.degrees(2 * math.acos(min(1.0, abs(qa.dot(qb))))) - 115.0) / 40.0))
    qh = qa.slerp(qb, k)
    if far > 0.0:
        ra, rb = (X['lowerarm'].to_quaternion().inverted() @ X['hand'].to_quaternion() for X in (A, B)); qh = qh.slerp(Ml.to_quaternion() @ ra.slerp(rb, k), far)
    Mh = Matrix.Translation(W) @ qh.to_matrix().to_4x4()
    M0 = P['M0']; par = P['par']; prev = _chest_now(P, s); pn = par['clavicle_' + s]
    for b, m in (('clavicle_' + s, Mc), ('upperarm_' + s, Mu), ('lowerarm_' + s, Ml), ('hand_' + s, Mh)):
        pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m
        prev = m; pn = b; P['_M'][b] = m
    for n, q in B['fing'].items():
        pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = A['fing'][n].slerp(q, kf)
    bpy.context.view_layer.update(); _keep_wrist(P, s)

def _keep_wrist(P, side):
    """an FK hand held inside the wrist's range (needs a fresh view layer)"""
    import limits
    q = limits._clamped_dev(P, side)
    if q is None: return
    h = P['arm'].pose.bones['hand_' + side]; h.rotation_mode = 'QUATERNION'; h.rotation_quaternion = q; h.location = (0, 0, 0)

def _m2q(m):
    """rotation matrices (...,3,3) -> quaternions"""
    t = m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]
    c = np.stack([1 + t, 1 + 2 * m[..., 0, 0] - t, 1 + 2 * m[..., 1, 1] - t, 1 + 2 * m[..., 2, 2] - t], -1)
    a, b, d = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    e, f, g = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    Q = np.stack([np.stack([c[..., 0], a, b, d], -1), np.stack([a, c[..., 1], e, f], -1), np.stack([b, e, c[..., 2], g], -1), np.stack([d, f, g, c[..., 3]], -1)], -2)
    i = np.argmax(c, -1); q = np.take_along_axis(Q, i[..., None, None], -2)[..., 0, :]; q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    return q * np.where(q[..., :1] < 0, -1.0, 1.0)

def _swtw(q):
    """(swing about x, swing about z, twist about y), radians"""
    tw = 2 * np.arctan2(q[..., 2], q[..., 0]); tw = (tw + math.pi) % (2 * math.pi) - math.pi
    t = np.stack([np.cos(tw / 2), 0 * tw, np.sin(tw / 2), 0 * tw], -1); s = qmul(q, qinv(t)); s = s * np.where(s[..., :1] < 0, -1.0, 1.0)
    a = 2 * np.arccos(np.clip(s[..., 0], -1, 1)); n = np.maximum(np.linalg.norm(s[..., 1:], axis=-1), 1e-9)
    return s[..., 1] / n * a, s[..., 3] / n * a, tw

def _ry(a):
    c, s = np.cos(a), np.sin(a); o = np.zeros_like(c); i = o + 1
    return np.stack([np.stack([c, o, s], -1), np.stack([o, i, o], -1), np.stack([-s, o, c], -1)], -2)

def _hinge(P, side):
    """which way this figure's elbow bends, in the upper arm's and the forearm's own frames (read once from the rig's IK)"""
    import bpy
    H = P.setdefault('_hinge', {})
    if side in H: return H[side]
    pb = P['arm'].pose.bones; sg = 1 if side == 'l' else -1; T = P['T']; r = P['rest']['upperarm_' + side]
    keep = {b: pb[b + side].matrix_basis.copy() for b in ('upperarm_', 'lowerarm_', 'hand_')}; hd, el = T['hd_' + side], T['el_' + side]; old = (hd.location.copy(), el.location.copy())
    for b in keep: pb[b + side].matrix_basis.identity()
    hd.location = r + type(r)((0.28, 0.0, -0.22)); el.location = r + type(r)((-0.3, sg * 0.35, -0.5)); c = pb['lowerarm_' + side].constraints['IK']; c.influence = 1.0
    bpy.context.view_layer.update(); B = _bs(P); U, L, Hn = (np.array((B @ pb[b + side].matrix)) for b in ('upperarm_', 'lowerarm_', 'hand_'))
    n = np.cross(L[:3, 3] - U[:3, 3], Hn[:3, 3] - L[:3, 3]); n /= np.linalg.norm(n); out = []
    for m in (U, L): v = m[:3, :3].T @ n; v[1] = 0; out.append(v / np.linalg.norm(v))
    c.influence = 0.0; hd.location, el.location = old
    for b in keep: pb[b + side].matrix_basis = keep[b]
    bpy.context.view_layer.update(); H[side] = out
    return out

SWIVEL = np.radians(np.arange(-88.0, 89.0, 8.0))
def arm_ik(P, side, wrist, r3, elbow, free=None):
    """hand to a place and a turn (body space) without a search that can flip between frames: every elbow swivel (and, with
    free = (axis, centre, max deg), every turn of the hold that doesn't change the shot) is weighed by how comfortable
    wrist, forearm and shoulder are, and the arm takes the weighted middle, so a small move of the body gives a small move
    of the elbow. The kit's holds come here by themselves under a performance."""
    import human, limits
    from mathutils import Matrix, Vector
    au, al = _hinge(P, side); M0 = P['M0']; M = P['_M']; pb = P['arm'].pose.bones; sg = 1.0 if side == 'l' else -1.0
    pb['lowerarm_' + side].constraints['IK'].influence = 0.0; pb['hand_' + side].constraints['Copy Rotation'].influence = 0.0
    human.shoulder_follow(P, side); cn, un, ln, hn = ('%s_%s' % (b, side) for b in ('clavicle', 'upperarm', 'lowerarm', 'hand')); p = P['par'][cn]
    Mc = M[p] @ M0[p].inverted() @ M0[cn] @ pb[cn].matrix_basis; S = np.array((Mc @ M0[cn].inverted() @ M0[un]).translation)
    A3 = lambda m: np.array(m.to_3x3()); rel_lh = A3(M0[ln]).T @ A3(M0[hn]); cu = A3(Mc) @ A3(M0[cn]).T @ A3(M0[un])
    l1 = (M0[ln].translation - M0[un].translation).length; l2 = (M0[hn].translation - M0[ln].translation).length
    W0 = np.array(wrist, float); H0 = np.array(r3, float); ph = SWIVEL; e0 = np.array(elbow, float) - S
    sp = np.radians(np.linspace(-free[2], free[2], 9)) if free is not None and free[2] > 1 else np.zeros(1)
    if len(sp) > 1: ax = _n(np.array(free[0], float)); ce = np.array(free[1], float)
    def solve(ph, sp):
        """(k,) swivels and hold turns -> frames and cost"""
        if free is not None and free[2] > 1:
            qs = qaxis(np.broadcast_to(ax, ph.shape + (3,)), sp); W = ce + qrot(qs, W0 - ce); H = np.stack([qrot(qs, H0[:, i]) for i in range(3)], -1)
        else: W = np.broadcast_to(W0, ph.shape + (3,)); H = np.broadcast_to(H0, ph.shape + (3, 3))
        v = W - S; d0 = np.linalg.norm(v, axis=-1); u = v / d0[..., None]; Lm = l1 + l2; s = 0.97 * Lm
        d = np.where(d0 > s, s + (0.998 * Lm - s) * np.tanh((d0 - s) / (0.998 * Lm - s)), d0); d = np.maximum(d, abs(l1 - l2) + 0.03)
        e = e0 - u * np.sum(u * e0, -1, keepdims=True); e = _n(e); e = qrot(qaxis(u, ph), e)
        ca = np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)[..., None]; E = S + (u * ca + e * np.sqrt(1 - ca * ca)) * l1; We = S + u * d[..., None]
        yu, yl = _n(E - S), _n(We - E); n = _n(np.cross(u, e) * -1.0)
        n = np.where(np.sum(n * np.cross(yu, yl), -1, keepdims=True) < 0, -n, n)
        def fr(y, a): return np.stack([n, y, np.cross(n, y)], -1) @ np.stack([a, [0, 1, 0], np.cross(a, [0, 1, 0])], -1).T
        U, L0 = fr(yu, au), fr(yl, al)
        _, _, tw = _swtw(_m2q(rel_lh.T @ np.swapaxes(L0, -1, -2) @ H)); ro = np.where(np.abs(tw) < 2.6, tw, np.sign(tw) * 2.6 * (math.pi - np.abs(tw)) / (math.pi - 2.6))
        ro = math.radians(58) * np.tanh(0.8 * ro / math.radians(58)); L = L0 @ _ry(ro)
        fx, fz, t2 = _swtw(_m2q(rel_lh.T @ np.swapaxes(L, -1, -2) @ H)); f, r = np.degrees(fx), np.degrees(fz) * sg; t2 = np.degrees(t2)
        w = limits.WRIST; el = np.hypot(f / np.where(f >= 0, w['flex'], w['ext']), r / np.where(r >= 0, w['radial'], w['ulnar']))
        _, _, tu = _swtw(_m2q(cu.T @ U)); inn = -sg * (E[..., 1] - S[1]) - 0.02
        c = el * el + 25 * np.maximum(0, el - 0.8) ** 2 + 0.6 * (t2 / w['twist']) ** 2 + 6 * np.maximum(0, np.abs(t2) / w['twist'] - 0.8) ** 2 + 0.3 * (ro / 1.0) ** 2 \
            + (ph / math.radians(50)) ** 2 + (sp / math.radians(45)) ** 2 + 8 * np.maximum(0, np.abs(tu) - 1.1) ** 2 + 400 * np.maximum(0, inn) ** 2 + 60 * np.maximum(0, (d0 - s) / Lm) ** 2
        return S, E, We, U, L, H, c
    PH, SP = np.meshgrid(ph, sp, indexing='ij'); PH, SP = PH.ravel(), SP.ravel(); c = solve(PH, SP)[-1]; wt = np.exp(-(c - c.min()) / 0.12); wt /= wt.sum()
    S_, E, We, U, L, H, c = solve(np.array([np.sum(wt * PH)]), np.array([np.sum(wt * SP)])); P.setdefault('_armcost', {})[side] = float(c[0])
    prev = M[p]; pn = p
    for b, o, m in ((cn, None, None), (un, S_, U[0]), (ln, E[0], L[0]), (hn, We[0], H[0])):
        m4 = Mc if m is None else Matrix.Translation(Vector(o)) @ Matrix(m.tolist()).to_4x4()
        pb[b].rotation_mode = 'QUATERNION'; pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m4; prev = m4; pn = b; M[b] = m4
    import bpy
    bpy.context.view_layer.update(); _keep_wrist(P, side); bpy.context.view_layer.update()

def held_wrist(P, side, free=None, swing=8.0):
    """human._limit_wrist under a performance: a hold that placed the arm by itself (hold_phone) gets the steady arm solver
    too. The elbow stays within `swing` degrees of where the hold wants it (no wing), a prop may lie 20 degrees turned in its
    own plane. (From the English long video, 23 Dec 2026: the kit's search moved the elbow 6 cm for one frame of a walk.)"""
    import human
    global SWIVEL
    T = P['T']; w = T['hd_' + side].location.copy(); keep = SWIVEL
    if free is None: free = ((human.eye(P) - w).normalized(), w, 20.0)
    SWIVEL = keep[np.abs(keep) <= math.radians(swing) + 1e-6]
    try: arm_ik(P, side, w, T['hd_' + side].rotation_euler.to_matrix(), T['el_' + side].location.copy(), free)
    finally: SWIVEL = keep

def bell(u):
    """how far a reach has come at share u of its time: fastest at a third of the way, long slow arrival (people)"""
    u = min(max(u, 0.0), 1.0); w = u ** 0.82; return w * w * w * (w * (w * 6 - 15) + 10)

def blend_to(P, side, hold, k, kf=None, lift=0.03, elbow=None):
    """the arm k of the way from what the body is doing to a kit hold: hold() poses it (e.g. lambda: human.hold_card(P,
    1.0)). Call after Performance.pose(). k from bell(); at k = 1 it is the hold itself."""
    if k <= 0.0: return
    A = arm_state(P, side); hold()
    if k >= 1.0 and (kf is None or kf >= 1.0): return
    set_arm(P, A, arm_state(P, side), k, kf, lift, elbow)

# ---------------------------------------------------------------- the arm that has nothing to do
IDLE_KINDS = ('rub', 'brush', 'rehang', 'curl', 'rehang')
def _idle_plan(key, end=600.0):
    """(own angles, wave speeds, wave phases, [(second, what, seconds, size)]) of one idle arm: drawn once from the seed, so any second can be posed by itself"""
    c = _IDLE.get(key)
    if c is None:
        r = np.random.default_rng(key); own = r.uniform(-1, 1, 8); f = r.uniform((0.08, 0.22, 0.42), (0.16, 0.36, 0.62), (6, 3)); ph = r.uniform(0, 2 * math.pi, (6, 3)); acts = []; t = r.uniform(0.6, 3.4); last = None
        while t < end:
            k = IDLE_KINDS[int(r.integers(0, len(IDLE_KINDS)))]
            if k == last: k = 'rehang' if last != 'rehang' else 'rub'
            d = float(r.uniform(*dict(rub=(1.0, 1.7), brush=(1.1, 1.6), rehang=(1.1, 1.6), curl=(1.3, 1.9))[k])); acts.append((float(t), k, d, float(r.uniform(0.7, 1.15)))); last = k; t += d + r.uniform(2.2, 4.8)
        c = _IDLE[key] = (own, f, ph, acts)
    return c
_IDLE = {}

def _thigh_out(P, side):
    """how far the clothes stand out from the thigh's axis (rest pose, front and outer side): (shares of the thigh's length, metres), read once"""
    c = P.setdefault('_thigh_out', {})
    if side not in c:
        import human
        sg = 1.0 if side == 'l' else -1.0; M0 = P['M0']; a = np.array(M0['thigh_' + side].translation); b = np.array(M0['calf_' + side].translation); L = float(np.linalg.norm(b - a)); x = (b - a) / L; W = P['body'].matrix_world.inverted(); pts = []
        for o in P['mesh']:
            if o.type != 'MESH' or human._kind(o) not in ('garment', 'skin'): continue
            n = len(o.data.vertices); v = np.empty(3 * n); o.data.vertices.foreach_get('co', v); m = np.array(W @ o.matrix_world); pts.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        v = np.concatenate(pts) - a; u = v @ x; d = v - u[:, None] * x; r = np.linalg.norm(d, axis=1); ok = (r < 0.24 * P['leg'] / 0.9) & (d[:, 1] * sg > -0.25 * r) & (d[:, 0] > -0.5 * r)
        at = np.linspace(-0.5, 1.0, 13); k = P['leg'] / 0.9; out = []
        for s in at:
            w = ok & (np.abs(u / L - s) < 0.09); out.append(float(np.percentile(r[w], 92)) if w.sum() > 8 else 0.09 * k)
        c[side] = (at, np.clip(np.array(out), 0.07 * k, 0.19 * k))
    return c[side]

def free_arm(P, side, t, drive=None, seed=0, k=1.0):
    """the arm that has nothing to do while its owner stands: elbow 18-30 degrees bent (each person their own; 28-45 read as an arm held out in front), the hand
    before or beside the thigh, never frozen: it drifts 1-2 cm, and every 3-6 s does something small (rubs the finger
    tips, brushes the thigh, is hung anew, closes and opens). It hangs from the shoulder, not from the trunk: it stays
    upright when the owner bows. drive = 0..1, how far the OTHER hand is out (a number, or f(t): then this arm answers
    0.12 s late): the elbow bends, the hand goes 4-8 cm back and in, the shoulder gives a little. When the figure walks
    it fades out by itself (the captured swing takes over). k = 0..1 for coming in and out. Call it after the body is
    posed and before the other hand's hold; stateless. The hand is held clear of the thigh and of a skirt or coat.
        b.pose(her, t); act.free_arm(her, 'l', t, drive=lambda x: act.bell((x - 1.0) / 0.8), seed=3); human.hold_card(her, 1.0)"""
    import human, zlib
    from mathutils import Matrix, Vector
    fr = P.get('act') or {}; k = k * float(1.0 - ss((fr.get('spd', 0.0) - 0.22) / 0.28))
    if k <= 0.002: return
    sg = 1.0 if side == 'l' else -1.0; S_ = P['leg'] / 0.9
    own, f, ph, acts = _idle_plan((zlib.crc32(P['arm'].name.encode()) * 2 + (side == 'l') + 7919 * int(seed)) & 0x7FFFFFFF)
    wave = lambda i: 0.55 * float(np.sin(2 * math.pi * f[i] * t + ph[i]) @ np.array([0.62, 0.28, 0.10]))                # -1..1, slow with a little quicker on top
    d = float(drive(t - 0.12) if callable(drive) else (drive or 0.0)); d = min(max(d, 0.0), 1.0)
    bend = 23.0 + 5.0 * own[0] + 5.0 * wave(0) + 13.0 * d                 # elbow
    fwd = -11.0 + 3.0 * own[1] + 4.0 * wave(1) - 9.0 * d                  # upper arm, forward of straight down
    out = 9.5 + 2.0 * own[2] + 1.6 * wave(2) + 2.0 * d                    # upper arm, away from the body
    inn = 17.0 + 7.0 * own[3] + 7.0 * wave(3) + 9.0 * d                   # the forearm turned in before the body
    palm = 10.0 * own[4] + 9.0 * wave(4); cu = 1.0 + 0.16 * wave(5); rub = 0.0; tip = 0.0; press = 0.0
    for t0, what, dur, amp in acts:
        u = (t - t0) / dur
        if u >= 1.6 or u <= 0.0: continue
        e = float(ss(u / 0.42) * (1.0 - ss((u - 0.55) / 0.45)))           # up a little slower than down
        if what == 'rub': bend += 9.0 * amp * e; rub = e; tip = math.sin(2 * math.pi * 1.7 * (t - t0)) * e; inn += 4.0 * e
        elif what == 'brush': x = math.sin(2 * math.pi * min(u, 1.0)) * (1.0 - 0.25 * u if u < 1 else 0.0); fwd += 7.0 * amp * x; bend -= 7.0 * amp * e; press = e; cu -= 0.22 * e
        elif what == 'curl': cu += 0.42 * amp * e; bend += 5.0 * amp * e
        else:                                                             # hung anew: lifted, let go, one small swing after it
            e = float(ss(u / 0.40) * (1.0 - ss((u - 0.46) / 0.34))); after = math.exp(-3.5 * max(u - 0.80, 0.0)) * math.sin(5.2 * max(u - 0.80, 0.0)) * float(1.0 - ss((u - 1.2) / 0.4))
            bend += 9.0 * amp * e - 5.0 * amp * after; fwd += 2.5 * amp * e - 3.0 * amp * after; out += 2.5 * amp * e; cu -= 0.18 * e
    M = P['_M']; M0 = P['M0']; yaw = 0.6 * yaw_of(np.array((M['spine_03'] @ M0['spine_03'].inverted()).to_quaternion())); R3 = np.array(Matrix.Rotation(float(yaw), 3, 'Z'))
    cb = P['clav_base'][side]; keep = cb.copy(); global SWIVEL; sw = SWIVEL
    if d > 0.0:                                                          # the shoulder goes back a little as the other one reaches
        iv = M['clavicle_' + side].to_3x3().inverted(); P['clav_base'][side] = cb @ Matrix.Rotation(math.radians(sg * 4.5 * d), 4, (iv @ Vector((0, 0, 1))).normalized())
    p = P['par']['clavicle_' + side]; Mc = M[p] @ M0[p].inverted() @ M0['clavicle_' + side] @ P['clav_base'][side]; S = np.array((Mc @ M0['clavicle_' + side].inverted() @ M0['upperarm_' + side]).translation)
    l1 = (M0['lowerarm_' + side].translation - M0['upperarm_' + side].translation).length; l2 = (M0['hand_' + side].translation - M0['lowerarm_' + side].translation).length
    r_ = math.radians; up = _n(np.array([math.sin(r_(fwd)), sg * math.sin(r_(out)), -math.cos(r_(fwd)) * math.cos(r_(out))])); a = r_(fwd + bend)
    lo = np.array([math.sin(a) * math.cos(r_(inn)), sg * (0.35 * math.sin(r_(out)) - math.sin(a) * math.sin(r_(inn))), -math.cos(a)]); up = R3 @ up; lo = R3 @ _n(lo)
    E = S + l1 * up; W = E + l2 * lo; hang = _n(lo + np.array([0, 0, -0.22])); hl = human._knuckle_len(P, side)
    th = np.array(M['thigh_' + side].translation); kn = np.array(M['calf_' + side].translation); ax = kn - th; lt = float(np.linalg.norm(ax)); ax = ax / lt; at, ro = _thigh_out(P, side)
    for q, half in ((0.0, 0.026), (0.95 * hl, 0.021), (1.75 * hl, 0.013)):      # wrist, knuckles, finger tips: outside the cloth
        c = W + hang * q - th; u = float(c @ ax); v = c - ax * u; n = float(np.linalg.norm(v)); need = float(np.interp(u / lt, at, ro)) + half * S_ + (0.004 - 0.010 * press) + P.get('pocket_out', 0.0)
        x = (need - n) / 0.007; W = W + v / max(n, 1e-6) * 0.007 * (math.log1p(math.exp(min(x, 40.0))) if x > -30 else 0.0)
    pal = R3 @ np.array([-0.30 + 0.012 * palm, -sg * 0.95, 0.0])
    def hold():
        global SWIVEL
        SWIVEL = sw[np.abs(sw) <= r_(10.0) + 1e-6]
        P['T']['hd_' + side].location = Vector(W)
        try: arm_ik(P, side, W, np.array(human._frame(Vector(hang), Vector(pal))), E)
        finally: SWIVEL = sw
        _hang(P, side, 1.0)
        for fg in ('index', 'middle', 'ring', 'pinky'):
            for j, g in zip((1, 2, 3), HANG['curl'][fg]):
                g = g * cu
                if rub and fg in ('index', 'middle'): g = g + rub * (9.0 if j < 3 else 4.0) + (4.5 if j == 2 else 2.5) * tip * (1.0 if fg == 'index' else 0.6)
                human._curl(P, '%s_0%d_%s' % (fg, j, side), r_(g), side)
        if rub: human._thumb_soft(P, side, dict(swing=12.0 + 12.0 * rub, flat=-26.0 - 10.0 * rub, j2=12.0 + 8.0 * rub - 6.0 * tip, j3=16.0 + 10.0 * rub - 8.0 * tip))
    try: blend_to(P, side, hold, k, lift=0.0)
    finally: P['clav_base'][side] = keep

def lap(P, side, k):
    """a seated hand resting on its thigh, k = 0..1"""
    import human
    from mathutils import Vector
    if k <= 0.0: return
    M = P['_M']; L = P['leg'] / 0.9
    th, kn = M['thigh_' + side].translation, M['calf_' + side].translation; x = (kn - th).normalized()
    up = Vector((0, 0, 1)); up = (up - x * up.dot(x)).normalized()
    P.setdefault('thigh_top', {})[side] = th.lerp(kn, 0.55) + up * 0.078 * L
    blend_to(P, side, lambda: human._lap_hand(P, side), k, lift=0.02)

class Gaze:
    """where a person looks: keys [(second, target)], target = world point, f(t) -> point, or None (where the body goes).
    The eyes jump first, the head follows about 0.15 s later and only as far as people turn it."""
    def __init__(self, keys, head=0.8, space=None): self.keys = sorted(keys, key=lambda k: k[0]); self.head = head; self.space = space      # space: see to_world (a figure parented to a moving bus: plain points are the bus's own)
    def _pt(self, tg, t): return tg(t) if callable(tg) else tg
    def eyes(self, t):
        c = [k for k in self.keys if k[0] <= t]; return self._pt(c[-1][1], t) if c else None
    def pose(self, P, t, k=1.0):
        import bpy, face
        from mathutils import Matrix, Vector, Quaternion
        import human
        M = P['_M']; M0 = P['M0']; pb = P['arm'].pose.bones; W = human._body_mw(P); iW = W.inverted()
        base = M['head'] @ M0['head'].inverted()
        eye0 = human.eye(P)
        def want(tg, share=1.0):
            """the captured head, turned part of the way to the target"""
            q0 = base.to_quaternion()
            if tg is None: return q0
            v = (iW @ to_world(P, tg, t, self.space)) - eye0; f = q0 @ Vector((1, 0, 0))
            y0, p0 = math.atan2(f.y, f.x), math.atan2(f.z, math.hypot(f.x, f.y)); y1, p1 = math.atan2(v.y, v.x), math.atan2(v.z, math.hypot(v.x, v.y))
            dy = (y1 - y0 + math.pi) % (2 * math.pi) - math.pi; dp = p1 - p0
            part = lambda d: math.copysign(max(0.0, abs(d) - math.radians(5)) * self.head * share, d)
            dy = max(-1.25, min(1.25, part(dy))); dp = max(-0.9, min(0.7, part(dp)))
            q = Quaternion((0, 0, 1), dy) @ q0; r = q @ Vector((0, 1, 0)); return Quaternion(r, -dp) @ q
        cur = want(self.keys[0][1]) if self.keys and self.keys[0][0] <= 0 else base.to_quaternion()
        for i, (t0, tg) in enumerate(self.keys):
            if t < t0 + 0.12 or (i == 0 and t0 <= 0): continue
            stay = self.keys[i + 1][0] - t0 if i + 1 < len(self.keys) else 9.0                       # a short glance is the eyes' work: the head goes half as far (a head that follows every one bobs)
            b = want(tg, 0.5 + 0.5 * float(ss((stay - 0.7) / 0.9))); a = math.degrees(cur.rotation_difference(b).angle); T = 0.36 + a / 105.0
            cur = cur.slerp(b, float(ss((t - t0 - 0.12) / T)))
        qc = (M['spine_03'] @ M0['spine_03'].inverted()).to_quaternion()
        rel = _limit(np.array(qc.inverted() @ cur), 76.0); q = base.to_quaternion().slerp(qc @ Quaternion(rel), k)
        rel = np.array(qc.inverted() @ q); pn = 'spine_03'; prev = M['spine_03']
        for b, share in (('neck_01', 0.45), ('head', 1.0)):
            hd = (prev @ M0[pn].inverted() @ M0[b]).translation; r = (qc @ Quaternion(_pow(rel, share))).to_matrix() @ M0[b].to_3x3()
            m = Matrix.Translation(hd) @ r.to_4x4(); pb[b].rotation_mode = 'QUATERNION'
            pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m; M[b] = m; prev = m; pn = b
        bpy.context.view_layer.update()
        c = [k_ for k_ in self.keys if k_[0] <= t]; e = to_world(P, c[-1][1], t, self.space) if c and c[-1][1] is not None else None
        if e is None: e = W @ (human.eye(P) + (base.to_quaternion() @ Vector((4, 0, -0.35))))
        face.life(P, t, look_at=Vector(e), blinks=[k_[0] + 0.05 for k_ in self.keys if k_[0] > 0.3][::2])

# ---------------------------------------------------------------- where: a raised floor, a moving bus (ONE way for every object)
def floor_base(base=None, floor_z=None):
    """-> (x, y, z), the offset a performance is posed with. Every object of this layer takes the same two arguments:
      floor_z = z      the floor the figure stands on is at world height z; every point you give stays a world point
                       (a seat's z too: the seat is then z_seat - floor_z above its floor)
      base = (x, y, z) the whole action is moved by this: places, paths and seats are given relative to it
    Both together add up. Look targets, readers, rails and other points the figure reaches for are never moved by base."""
    b = [0.0, 0.0, 0.0]
    if base is not None:
        for i, v in enumerate(tuple(base)[:3]): b[i] = float(v)
    if floor_z: b[2] += float(floor_z)
    return tuple(b)

def seat_local(seat, floor_z=None):
    """a seat point as seat_fit wants it (over the performance's own floor) from the point a call was given: with
    floor_z it was a world point, so its height comes down by floor_z; with base= it is relative already"""
    return (seat[0], seat[1], seat[2] - (floor_z or 0.0))

def space_of(P, space=None):
    """the object in whose space plain points are given: space=None -> the figure's parent (a bus it rides on) or, with
    no parent, the world; 'world' -> the world even for a parented figure; an object -> that object"""
    if space is None: return P['root'].parent
    return None if isinstance(space, str) else space

def to_world(P, p, t=None, space=None):
    """a target as given to this layer -> world point (Vector). A function f(t) is called and its answer taken as a WORLD
    point (it usually reads a posed object: human.eye_world(other), hands.at(card)); a plain point is in `space`
    (space_of: by default the figure's own parent, so on a moving bus you give the bus's own coordinates). Call
    bpy.context.view_layer.update() after moving the bus and before posing."""
    from mathutils import Vector
    if callable(p): return Vector(p((P.get('t') or 0.0) if t is None else t))
    o = space_of(P, space); p = Vector(p); return p if o is None else o.matrix_world @ p

def to_world_dir(P, v, space=None):
    """a direction given in `space` (see to_world) -> world"""
    from mathutils import Vector
    o = space_of(P, space); v = Vector(v); return v if o is None else (o.matrix_world.to_3x3() @ v)

# ---------------------------------------------------------------- one performance after another on the same figure
def _perf(obj):
    """the act.Performance inside any object of this layer (a Walk, a Waiting, a hands.Actor, a doghand object, a Plus)"""
    o = obj
    for _ in range(5):
        if isinstance(o, Performance): return o
        o = getattr(o, 'perf', None) or getattr(o, 'pf', None) or getattr(o, 'obj', None)
        if o is None: break
    raise TypeError('act: %r has no Performance inside (expected a travel / meet body, a Waiting, a hands Actor ...)' % (obj,))

def base_of(obj):
    """the offset an object poses its body with (x, y, z)"""
    b = getattr(obj, 'base', None)
    if b is not None and not isinstance(b, dict):
        try:
            if len(b) == 3: return tuple(float(v) for v in b)
        except TypeError: pass
    return tuple(_perf(obj).base)

def _pose_obj(obj, P, t):
    f = obj.pose; co = getattr(getattr(f, '__func__', f), '__code__', None)
    if co is not None:
        names = [n for n in co.co_varnames[:co.co_argcount] if n != 'self']
        return f(P, t) if names and names[0] == 'P' else f(t)
    try: return f(P, t)
    except TypeError: return f(t)

def where(obj, t=None):
    """(x, y, heading) of an object's body at its own second t (default: its end), base included: where the next one has
    to start.   x, y, f = act.where(w);  v = waiting.stand(her, (x, y), f, 12.0)"""
    pf = _perf(obj); b = base_of(obj); T = getattr(obj, 'seconds', pf.seconds); t = T if t is None else min(max(t, 0.0), T)
    fr = pf.sample(t); return float(fr['pel'][0] + b[0]), float(fr['pel'][1] + b[1]), float(fr['head'])

def start_at(obj, prev, t_prev=None, t=0.0):
    """move `obj` (built at act.where(prev)) so that its hips at its own second t stand exactly where prev's are at
    prev's second t_prev (default: prev's end): its base is shifted by the few centimetres a captured take starts off its
    mark. -> (dx, dy, heading difference in degrees) that was left. Things obj reaches for (a seat, a reader) do not
    move: use it for standing and walking, not for sitting."""
    x, y, f = where(prev, t_prev); x1, y1, f1 = where(obj, t); b = base_of(obj); nb = (b[0] + x - x1, b[1] + y - y1, b[2])
    if hasattr(obj, 'base') and not isinstance(getattr(obj, 'base'), dict) and not isinstance(obj, Performance): obj.base = nb
    pf = _perf(obj)
    if pf is obj or not hasattr(obj, 'base') or isinstance(getattr(obj, 'base'), dict): pf.base = nb
    return x - x1, y - y1, math.degrees(unwrap_near(f1, f) - f)

class Plus:
    """an object of this layer + your own calls on top of it, as ONE thing for a Chain:
        act.Plus(w, lambda P, t: gz.pose(P, t))        # a walk and its Gaze; t = the object's own second"""
    def __init__(self, obj, *fns): self.obj = obj; self.fns = fns; self.seconds = getattr(obj, 'seconds', _perf(obj).seconds)
    def pose(self, P, t):
        _pose_obj(self.obj, P, t)
        for f in self.fns: f(P, t)

def _frame_of(obj, t):
    """an object's body frame at its own second t, base added (so two objects' frames can be mixed)"""
    pf = _perf(obj); b = np.array(base_of(obj)); T = getattr(obj, 'seconds', None); t = max(t, 0.0) if T is None else min(max(t, 0.0), T)
    fr = dict(pf.sample(t)); fr['pel'] = fr['pel'] + b; fr['ank'] = {s: fr['ank'][s] + b for s in SIDES}; fr['_t'] = t
    i = min(pf.n - 1, max(0, int(round(min(t, pf.seconds) * FPS)))); fr['_con'] = {s: bool(pf.m.con[s][i].max() > 0) for s in SIDES}
    return fr

def _speed(obj, t):
    """m/s of an object's hips over the floor at its own second t"""
    pf = _perf(obj); i = min(pf.n - 1, max(0, int(round(t * FPS)))); a, b = max(0, i - 6), min(pf.n - 1, i + 6)
    return float(np.linalg.norm(pf.pel[b, :2] - pf.pel[a, :2])) * FPS / max(b - a, 1)

def _lift_off(obj, s, t0, t1):
    """the first second in t0..t1 (the object's own) at which its <s> foot is off the floor, or None"""
    pf = _perf(obj); i0, i1 = (min(pf.n - 1, max(0, int(round(x * FPS)))) for x in (t0, t1)); off = np.flatnonzero(pf.m.con[s][i0:i1 + 1].max(1) <= 0)
    return None if len(off) == 0 else (i0 + int(off[0])) / FPS

class Chain:
    """one performance after another on the same figure without a jump:
        w = travel.go(her, [(0, 0), (3, 0)], seed=3); x, y, f = act.where(w)
        v = waiting.stand(her, (x, y), f, 12.0, 'phone', seed=4)
        ch = act.Chain(her, [(0.0, w), (w.seconds - 0.2, v)], blend=0.6);   ch.pose(t)      # every frame, any order
    parts = [(start second, object[, the object's own second at that start])]: any object of this layer (a travel / meet
    body, a Waiting, a hands Actor, a doghand object, another Chain's parts, act.Plus(object, your own calls)). From each
    start the body cross-fades over `blend` seconds from the earlier object (which plays on meanwhile, so let it be that
    much longer) to the new one, and each object's own additions are kept: BOTH are posed on the mixed body, then the
    arms, fingers and head go from what the earlier one made of them to what the new one makes (a walker's swinging arm
    comes up into the waiting one's phone hold; looks, props and lap hands are the objects' own).
    Feet: a foot both have on the floor at nearly the same place (15 mm) stays; further apart it takes one small
    settling step (the left first, then the right); a foot one of them has in the air simply goes over.
    Build the next one where the last one ends (act.where, act.start_at): the mix does not move anybody across the floor.
    Stateless: pose(t) depends on t alone. .seconds, .at(t) -> (object, its own second), .where(t) -> x, y, heading."""
    def __init__(self, P, parts, blend=0.6, near=0.015, lift=0.03):
        self.P = P; self.parts = sorted(((float(e[0]), e[1], float(e[2]) if len(e) > 2 else 0.0) for e in parts), key=lambda e: e[0])
        self.blend = float(blend); self.near = near; self.lift = lift; t0, o, ti = self.parts[-1]
        self.seconds = t0 + getattr(o, 'seconds', _perf(o).seconds) - ti; self.g = Geom(P)

    def _win(self, i):
        """(start, length) of the cross-fade into part i"""
        t0 = self.parts[i][0]; nx = self.parts[i + 1][0] if i + 1 < len(self.parts) else 1e9
        return t0, max(1e-3, min(self.blend, nx - t0))

    def _part(self, t):
        i = max([j for j, e in enumerate(self.parts) if e[0] <= t] or [0]); return i

    def at(self, t):
        i = self._part(t); t0, o, ti = self.parts[i]; return o, t - t0 + ti

    def where(self, t):
        fr = self._body(t)[0]; return float(fr['pel'][0]), float(fr['pel'][1]), float(fr['head'])

    def _foot(self, s, A, B, tA0, tB0, bl, u, fa, fb):
        """one ankle + foot rotations at share u of the window"""
        a0 = _frame_of(A, tA0); b1 = _frame_of(B, tB0 + bl); both = a0['_con'][s] and _frame_of(B, tB0)['_con'][s]
        d = float(np.linalg.norm(a0['ank'][s] - b1['ank'][s])) if b1['_con'][s] else float(np.linalg.norm(a0['ank'][s] - _frame_of(B, tB0)['ank'][s]))
        yw = abs(float(unwrap_near(yaw_of(a0['q']['foot_' + s]), yaw_of(b1['q']['foot_' + s])) - yaw_of(b1['q']['foot_' + s])))
        if not both or (d < self.near and yw < math.radians(4.0)) or _speed(A, tA0) > 0.35 or _speed(B, tB0) > 0.35: k = float(ss(u)); up = 0.0      # (walking into walking: the two strides are mixed; join where they match, act.best_cut)
        else:
            w0, w1 = {'l': (0.02, 0.54), 'r': (0.46, 0.98)}[s]; o = 'r' if s == 'l' else 'l'
            oth = a0['_con'][o] and _frame_of(B, tB0)['_con'][o] and float(np.linalg.norm(a0['ank'][o] - b1['ank'][o])) >= self.near
            if not oth: w0, w1 = 0.15, 0.85
            tl = _lift_off(B, s, tB0, tB0 + bl)                      # the new one lifts this foot inside the window: be there before it does
            if tl is not None:
                e = (tl - tB0 - 0.04) / bl
                if e - w0 < 0.2 / bl: w0 = max(0.0, e - 0.3 / bl)
                w1 = min(w1, e)
            v = min(1.0, max(0.0, (u - w0) / max(w1 - w0, 1e-3))); k = float(ss(v)); up = min(self.lift, 0.016 + 0.1 * d) * math.sin(math.pi * v) ** 2
        ank = fa['ank'][s] * (1 - k) + fb['ank'][s] * k + np.array([0.0, 0.0, up])
        return ank, qnlerp(fa['q']['foot_' + s], fb['q']['foot_' + s], np.array(k)), qnlerp(fa['q']['ball_' + s], fb['q']['ball_' + s], np.array(k)), k

    def _body(self, t):
        """(the body frame at second t with its base in it, A, tA, B, tB, k) ; A is None outside a cross-fade"""
        i = self._part(t); t0, B, ti = self.parts[i]; tB = t - t0 + ti
        if i == 0 or t < t0: return _frame_of(B, tB), None, 0.0, B, tB, 1.0
        w0, bl = self._win(i)
        if t >= w0 + bl: return _frame_of(B, tB), None, 0.0, B, tB, 1.0
        ta, A, tia = self.parts[i - 1]; tA = t - ta + tia; u = (t - w0) / bl; k = float(ss(u))
        fa, fb = _frame_of(A, tA), _frame_of(B, tB); fr = dict(_t=tB)
        fr['spd'] = fa.get('spd', 0.0) * (1 - k) + fb.get('spd', 0.0) * k; fr['pel'] = fa['pel'] * (1 - k) + fb['pel'] * k; fr['head'] = float(fa['head'] + (unwrap_near(fb['head'], fa['head']) - fa['head']) * k)
        fr['q'] = {c: qnlerp(fa['q'][c], fb['q'][c], np.array(k)) for c in fa['q']}
        fr['d'] = {c: _n(fa['d'][c] * (1 - k) + fb['d'][c] * k) for c in fa['d']}
        ha, hb = (f.get('hang') or {s: float(_hanging(f['d']['lowerarm_' + s][2], f['d']['upperarm_' + s][2])) for s in SIDES} for f in (fa, fb))
        fr['hang'] = {s: ha[s] * (1 - k) + hb[s] * k for s in SIDES}; fr['ank'] = {}
        for s in SIDES:
            fr['ank'][s], fr['q']['foot_' + s], fr['q']['ball_' + s], kf = self._foot(s, A, B, w0 - ta + tia, ti, bl, u, fa, fb)
            fr['d']['knee_' + s] = _n(fa['d']['knee_' + s] * (1 - kf) + fb['d']['knee_' + s] * kf) if kf != k else fr['d']['knee_' + s]
        G = self.g; need = 0.0                                       # a held foot and hips that have moved on: the hips come down before a leg would stretch
        for s in SIDES:
            v = fr['pel'] + qrot(fr['q']['pelvis'], G.hipoff[s]) - fr['ank'][s]; lim = 0.9975 * (G.thigh[s] + G.calf[s]); hor = float(np.linalg.norm(v[:2]))
            if hor < lim: need = max(need, float(v[2]) - math.sqrt(lim * lim - hor * hor))
        if need > 0: fr['pel'] = fr['pel'] - np.array([0.0, 0.0, need])
        return fr, A, tA, B, tB, k

    def _forced(self, obj, P, t, fr):
        """pose obj at its own second t on the body frame fr instead of its own"""
        pf = _perf(obj); b = np.array(base_of(obj)); f = dict(fr); f['pel'] = fr['pel'] - b; f['ank'] = {s: fr['ank'][s] - b for s in SIDES}
        had = 'sample' in pf.__dict__; old = pf.__dict__.get('sample'); pf.sample = lambda t_, f=f: dict(f); pf._ts = min(max(t, 0.0), pf.seconds)
        try: _pose_obj(obj, P, t)
        finally:
            if had: pf.sample = old
            else: del pf.sample

    def pose(self, *a):
        """ch.pose(t) (or ch.pose(P, t))"""
        import bpy
        t = float(a[-1]); P = self.P; fr, A, tA, B, tB, k = self._body(t)
        if A is None: _pose_obj(B, P, tB); return
        pb = P['arm'].pose.bones
        self._forced(A, P, tA, fr); SA = {s: arm_state(P, s) for s in SIDES}; HA = {b: pb[b].matrix_basis.to_quaternion() for b in ('neck_01', 'head')}
        self._forced(B, P, tB, fr); SB = {s: arm_state(P, s) for s in SIDES}
        for s in SIDES:
            dw = (SA[s]['hand'].translation - SB[s]['hand'].translation).length; da = SA[s]['hand'].to_quaternion().rotation_difference(SB[s]['hand'].to_quaternion()).angle
            df = max([q.rotation_difference(SB[s]['fing'][n]).angle for n, q in SA[s]['fing'].items() if n in SB[s]['fing']] or [0.0])
            if dw < 5e-4 and da < 0.01 and df < 0.01: continue                  # the same arm either way: nothing to mix
            set_arm(P, SA[s], SB[s], k, k, min(0.04, 0.15 * dw))
        for b in ('neck_01', 'head'):
            pb[b].rotation_mode = 'QUATERNION'; q = HA[b].slerp(pb[b].matrix_basis.to_quaternion(), k); pb[b].rotation_quaternion = q; pb[b].location = (0, 0, 0)
        bpy.context.view_layer.update()

def crossfade(P, a, b, t_join, blend=0.6, t_in=0.0):
    """a, then from second t_join b (from its own second t_in), cross-faded over `blend` seconds: act.Chain with two parts"""
    return Chain(P, [(0.0, a), (t_join, b, t_in)], blend=blend)

# a hand at the end of a hanging arm: fingers together, curled deeper towards the little finger (the kit's relaxed hand is
# made for a hand that rests or gestures and stands a little open; at the thigh it reads as spread)
HANG = dict(curl={'index': (20, 27, 13), 'middle': (24, 33, 16), 'ring': (28, 36, 18), 'pinky': (31, 37, 18)},
            spread={'index': 10.0, 'middle': 0.0, 'ring': -9.0, 'pinky': -12.0}, thumb=dict(swing=12.0, flat=-26.0, j2=12.0, j3=16.0))
def _hanging(low, up): return ss((-low - 0.72) / 0.16) * ss((-up - 0.75) / 0.15)      # z of the two arm bones' directions -> 0..1
def hang_of(m, sigma=8.0):
    """{side: (n,)} how much each arm simply hangs, eased over time: read frame by frame the fingers would flick with
    every swing of a walk"""
    return {s: smooth(_hanging(_n(m.d['lowerarm_' + s])[:, 2], _n(m.d['upperarm_' + s])[:, 2])[:, None], sigma)[:, 0] for s in SIDES}
def _hang(P, side, k, tense=None):
    import human
    A = human.RELAX
    if k <= 0.01: return human.relax(P, side, tense=tense)
    mix = lambda a, b: {n: tuple(x + (y - x) * k for x, y in zip(a[n], b[n])) if isinstance(a[n], tuple) else a[n] + (b[n] - a[n]) * k for n in a}
    try: human.RELAX = dict(A, **{n: mix(A[n], HANG[n]) for n in HANG}); human.relax(P, side, tense=tense)
    finally: human.RELAX = A

def apply(P, fr, t, base=(0, 0, 0), eyes=True, hands=True, tense=None):
    import human
    from mathutils import Matrix, Vector, Quaternion
    human._fk_setup(P); M0, par, pb = P['M0'], P['par'], P['arm'].pose.bones; rest = P['rest']
    yaw = fr['head']; pel = fr['pel']; hz = np.array(qinv(qyaw(np.array(yaw))))
    hip0 = 0.5 * (rest['thigh_l'] + rest['thigh_r'])
    P['root'].location = Vector((pel[0] + base[0], pel[1] + base[1], base[2])) ; P['root'].rotation_euler = (0, 0, yaw); P['root'].scale = (1, 1, 1)
    human._limbs_fk(P, legs=True, arms_l=True, arms_r=True)
    P['bend'] = 0.0; P['seated'] = 0.0; P['t'] = t; P['head_roll'] = 0.0; P['_kdir'] = None
    loc = lambda q: Quaternion(qmul(hz, q)).to_matrix()              # world rotation -> body space (turned to the heading)
    vec = lambda v: Vector(qrot(hz, np.asarray(v)))
    Q = dict(fr['q']); _share(Q)
    M = {}
    def put(b, r3, head=None):
        p = par[b]; prop = M0[b].copy() if p is None else M[p] @ M0[p].inverted() @ M0[b]
        M[b] = Matrix.Translation(prop.translation if head is None else head) @ r3.to_4x4()
        rel = M0[b] if p is None else M0[p].inverted() @ M0[b]; bs = Matrix.Identity(4) if p is None else M[p]
        pb[b].matrix_basis = rel.inverted() @ bs.inverted() @ M[b]
    def prop3(b): p = par[b]; return (M[p] @ M0[p].inverted() @ M0[b]).to_3x3()
    hang = fr.get('hang') or {s: float(_hanging(fr['d']['lowerarm_' + s][2], fr['d']['upperarm_' + s][2])) for s in SIDES}     # an arm that simply hangs (fr['hang'] = {side: 0..1}: the caller's own, e.g. smoothed over time)
    # pelvis: turned about the point between the hips, which the body empty then carries to its height
    Rp = loc(Q['pelvis'])
    for b in P['order']:
        nb = b.rsplit('_', 1)[0]; s = b[-1]
        if b == 'pelvis':
            h = hip0 + Rp @ (M0[b].translation - hip0); put(b, Rp @ M0[b].to_3x3(), h)
        elif b in Q and nb not in ('foot', 'ball'): put(b, loc(Q[b]) @ M0[b].to_3x3())
        elif nb in ('upperarm', 'lowerarm', 'hand') and s in 'lr':
            r = prop3(b); tgt = vec(fr['d'][b]); r = r.col[1].normalized().rotation_difference(tgt).to_matrix() @ r
            pw = vec(fr['d']['palm_' + s])
            if hang[s] > 0: pw = (pw * (1 - 0.6 * hang[s]) + Vector((-0.35, -1.0 if s == 'l' else 1.0, 0.0)).normalized() * 0.6 * hang[s]).normalized()      # the palm faces the thigh
            if nb == 'lowerarm':                                      # half the turn of the palm in the forearm, half in the wrist
                hp = (Matrix(r) @ M0[b].to_3x3().inverted() @ M0['hand_' + s].to_3x3())
                hp = hp.col[1].normalized().rotation_difference(vec(fr['d']['hand_' + s])).to_matrix() @ hp
                a = _pron(human._twist_angle(hp, pw)) * _seen(hp, pw); r = Matrix.Rotation(max(-0.95, min(0.95, 0.6 * a)), 3, r.col[1].normalized()) @ r
            elif nb == 'hand': r = Matrix.Rotation(max(-0.8, min(0.8, _pron(human._twist_angle(r, pw)) * _seen(r, pw))), 3, r.col[1].normalized()) @ r
            put(b, r)
        elif nb in ('thigh', 'calf', 'foot', 'ball'): put(b, prop3(b))
        else:
            p = par[b]; M[b] = M0[b].copy() if p is None else M[p] @ M0[p].inverted() @ M0[b]
    body = Vector((-hip0.x, -hip0.y, pel[2] - hip0.z)); P['body'].location = body; P['body'].rotation_euler = (0, 0, 0)
    for s in SIDES:
        a = fr['ank'][s] - np.array([pel[0], pel[1], 0.0]); an = vec(a) - body
        ff = qrot(fr['q']['foot_' + s], np.array([1.0, 0, 0])); kd = _n(fr['d']['knee_' + s] + 0.5 * ff)      # knee over the toes
        dy = float(unwrap_near(math.atan2(kd[1], kd[0]) - math.atan2(ff[1], ff[0]), 0.0)); mx = math.radians(26.0)      # the ankle turns no further
        if abs(dy) > 0.6 * mx: kd = qrot(qyaw(np.array(math.copysign(0.6 * mx + 0.4 * mx * math.tanh((abs(dy) - 0.6 * mx) / (0.4 * mx)), dy) - dy)), kd)
        human._leg_to(P, M, s, an, vec(kd))
        put('foot_' + s, _ankle(prop3('foot_' + s), loc(fr['q']['foot_' + s]) @ M0['foot_' + s].to_3x3())); put('ball_' + s, loc(fr['q']['ball_' + s]) @ M0['ball_' + s].to_3x3())
        P['T']['ft_' + s].location = vec(a)                           # for code that reads the foot targets
    P['_legM'] = M; human._clav_mark(P, M)
    P['act'] = fr; P['_pin'] = {}; P['_in'] = {}
    if hands:
        for s in SIDES: _hang(P, s, hang[s], tense)
    import bpy
    bpy.context.view_layer.update()
    for s in SIDES: _keep_wrist(P, s)                                 # the actor's wrist can bend past ours
    if eyes: human._auto_eyes(P, t)

if __name__ == '__main__':
    import sys
    # python3 act.py convert <clip.glb> <name> [start_s end_s]
    if sys.argv[1] == 'convert':
        m = convert(sys.argv[2], sys.argv[3]);
        if len(sys.argv) > 5: m = m.cut(float(sys.argv[4]), float(sys.argv[5]))
        save(m, sys.argv[3]); print('TAKE', sys.argv[3], m.n, 'frames', round(m.seconds, 2), 's')
