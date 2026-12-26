# pipeline3d/blender/cam.py : camera presets, transitions and the camera-rule checker (10 Dec 2026).
#
# Higgsfield's idea without its AI: named, one-line camera moves instead of 40 lines of camera code per Reel.
# Every frame is still our own Blender render. Works with kit.py (Reels) and longform/lkit.py (long videos).
#
#   import cam
#   A = cam.F((7.6, -10.6, 3.0), (1.5, -2.6, 1.5), lens=35, fstop=2.0, focus=(2.8, -3.1, 1.2))   # a framing
#   CAMS = [                                                        # the CAMERA timeline: one entry per camera shot
#       cam.seg('stop',  0.0, 2.5, cam.rack(A, focus_to=(2.85, -1, 1.4))),
#       cam.seg('stop',  2.5, 4.6, cam.handover(A, B)),             # same place -> it must NOT be a new shot ...
#       ...]                                                        # ... the checker fails that (merge the two)
#   frame = cam.at(CAMS, t)          -> (loc, target, lens, fstop, focus, shake): feed it to kit.aim_camera(...)
#   print(cam.check(CAMS))           -> the rules, checked before anything is rendered
#
# The camera timeline is separate from the narration's shot list on purpose: one camera segment can run across
# several spoken lines (Mads 8 Dec 2026: same place = one eased camera move, no cut). A new segment = a cut.
#
# The rules in check() come from Mads (video-care-standard; Reel 18 PC-BRIEF sections 8 + 9):
#   - one move per shot (a hand-over, a push, a rack focus ...); otherwise only a barely visible drift
#   - at most one whip per Reel
#   - same place = no cut: hand over with one eased move. Cut only for a change of place or time.
#   - transitions between places come from the camera (through a screen or paper, a blur bridge, into a light,
#     following through a door), not from effects added in the edit
#   - nothing freezes, nothing pops: everything eased
import math
import numpy as np

FPS = 30
def snap(t):
    """THE rule for a cut time: the whole frame it is seen on, rounded exactly like kit.shot_at rounds the set. A voice cue
    falls between frames; while the camera cut on the raw time and the set on the rounded one, a cut could show one frame
    of the new set through the old camera: black or an empty table (Reel 21 f799, Reel 26 f297 + f606, 24 Dec 2026).
    seg() snaps its own ends. Snap any other cut you write yourself (`if t >= cam.snap(cue)`), never a movement."""
    return int(round(t * FPS)) / FPS
SENSOR = 36.0      # mm, Blender's default; with sensor fit AUTO it spans the LONGER side (the height in a 9:16 Reel)

# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def rm(t, a, b): return clamp((t - a) / (b - a)) if b != a else (1.0 if t >= a else 0.0)
def e_io(u): return u * u * (3 - 2 * u)
def e_io5(u): return u ** 3 * (u * (6 * u - 15) + 10)                 # smoother start/stop than e_io
def e_out(u): return 1 - (1 - u) ** 3
def e_in(u): return u ** 3
EASE = {'io': e_io, 'io5': e_io5, 'out': e_out, 'in': e_in, 'lin': lambda u: u}

def V(x): return np.asarray(x, dtype=float)
def lerp(a, b, k): return a + (b - a) * k

# ---------------- a framing ----------------
class F:
    """where the camera is (loc), what it looks at (tgt), lens in mm, f-stop, the focus point, hand-held amount"""
    def __init__(self, loc, tgt, lens=35.0, fstop=2.8, focus=None, shake=0.2):
        self.loc, self.tgt, self.lens, self.fstop = V(loc), V(tgt), float(lens), float(fstop)
        self.focus = V(focus) if focus is not None else V(tgt); self.shake = float(shake)
    def tuple(self): return (tuple(self.loc), tuple(self.tgt), self.lens, self.fstop, tuple(self.focus), self.shake)
    def moved(self, **kw):
        f = F(self.loc, self.tgt, self.lens, self.fstop, self.focus, self.shake)
        for k, v in kw.items(): setattr(f, k, V(v) if k in ('loc', 'tgt', 'focus') else float(v))
        return f

def blend(A, B, k):
    """A -> B by k: position, aim, lens, f-stop and focus together. The aim is blended as a direction (slerp) so a
    pan turns at an even speed instead of swinging through the middle."""
    loc = lerp(A.loc, B.loc, k)
    da, db = A.tgt - A.loc, B.tgt - B.loc; la, lb = np.linalg.norm(da), np.linalg.norm(db)
    ua, ub = da / la, db / lb; om = math.acos(clamp(float(ua @ ub), -1, 1))
    u = ua if om < 1e-6 else (math.sin((1 - k) * om) * ua + math.sin(k * om) * ub) / math.sin(om)
    tgt = loc + u * lerp(la, lb, k)
    return F(loc, tgt, lerp(A.lens, B.lens, k), lerp(A.fstop, B.fstop, k), lerp(A.focus, B.focus, k), lerp(A.shake, B.shake, k))

def drift(t, seed=0.0, amp=0.006):
    """a barely visible hand-held drift so no frame ever freezes; never counts as a move"""
    return V((amp * math.sin(t * 0.9 + seed), amp * 0.7 * math.sin(t * 0.7 + 2 * seed), amp * 0.5 * math.sin(t * 0.5 + seed)))

# ---------------- presets ----------------
# A preset is called with (t, a, b) = the time and the segment's start and end, and returns an F.
# `kind` names it for the checker; `move` says if it is the shot's one move; `whip` marks a whip.
class Preset:
    kind, move, whip = 'hold', False, False
    def __call__(self, t, a, b): raise NotImplementedError
    def window(self, a, b, t0=None, t1=None):
        """the move's own time window inside the segment (default: the whole segment), as absolute times"""
        return (a if t0 is None else (a + t0 if t0 >= 0 else b + t0)), (b if t1 is None else (a + t1 if t1 >= 0 else b + t1))

class hold(Preset):
    """locked off on one subject with a barely visible drift"""
    def __init__(self, A, amp=0.006, seed=0.0): self.A, self.amp, self.seed = A, amp, seed
    def __call__(self, t, a, b): return self.A.moved(loc=self.A.loc + drift(t, self.seed, self.amp))

class move(Preset):
    """the general eased move A -> B (dolly, pan, truck, zoom: whatever differs between A and B). t0/t1 set the
    move's window inside the segment (seconds from its start, or negative from its end); before and after it holds."""
    kind, move = 'move', True
    def __init__(self, A, B, t0=None, t1=None, ease='io5', amp=0.004, seed=1.0):
        self.A, self.B, self.t0, self.t1, self.ease, self.amp, self.seed = A, B, t0, t1, EASE[ease], amp, seed
    def __call__(self, t, a, b):
        w0, w1 = self.window(a, b, self.t0, self.t1); f = blend(self.A, self.B, self.ease(rm(t, w0, w1)))
        return f.moved(loc=f.loc + drift(t, self.seed, self.amp))

class push(move): kind = 'push'          # in towards the subject (A far, B near)
class pull(move): kind = 'pull'          # back to reveal (A near, B far)
class pan(move): kind = 'pan'            # the aim moves along; the camera stays (nearly) put
class truck(move): kind = 'truck'        # the camera slides sideways along a desk, a platform, a carriage
class handover(move):
    """same place, next subject: one eased move from subject A's framing to subject B's (Mads 8 Dec 2026:
    "moving the camera instead of cutting ... created a smoother transition"). Default: hold A for the first 35 %,
    move, hold B; set t0/t1 to put the move where the voice hands over."""
    kind = 'handover'
    def __init__(self, A, B, t0=None, t1=None, ease='io5', **kw):
        super().__init__(A, B, t0, t1, ease, **kw); self._def = (t0 is None and t1 is None)
    def __call__(self, t, a, b):
        if self._def: self.t0, self.t1 = 0.35 * (b - a), 0.75 * (b - a)
        return super().__call__(t, a, b)

class rack(Preset):
    """the camera holds; the focus moves from one subject to the other (counts as the shot's move)"""
    kind, move = 'rack', True
    def __init__(self, A, focus_to, t0=None, t1=None, fstop=None, amp=0.004):
        self.A, self.fb, self.t0, self.t1, self.fs, self.amp = A, V(focus_to), t0, t1, fstop, amp
    def __call__(self, t, a, b):
        w0, w1 = self.window(a, b, self.t0, self.t1); k = e_io5(rm(t, w0, w1))
        return self.A.moved(loc=self.A.loc + drift(t, 2.0, self.amp), focus=lerp(self.A.focus, self.fb, k),
                            fstop=self.fs if self.fs else self.A.fstop)

class orbit(Preset):
    """a slow arc round one subject, at most 25 degrees (Mads 7 Dec 2026: no swings round the figure)"""
    kind, move = 'orbit', True
    def __init__(self, centre, radius, az0, az1, height, lens=35, fstop=2.8, aim_h=None, t0=None, t1=None, ease='io5'):
        if abs(az1 - az0) > 25: raise ValueError('orbit: at most 25 degrees (camera rule)')
        self.c, self.r, self.a0, self.a1, self.h, self.lens, self.fs = V(centre), radius, az0, az1, height, lens, fstop
        self.aim = self.c + V((0, 0, aim_h if aim_h is not None else 0)); self.t0, self.t1, self.ease = t0, t1, EASE[ease]
    def __call__(self, t, a, b):
        w0, w1 = self.window(a, b, self.t0, self.t1); az = math.radians(lerp(self.a0, self.a1, self.ease(rm(t, w0, w1))))
        loc = self.c + V((self.r * math.cos(az), self.r * math.sin(az), self.h))
        return F(loc, self.aim, self.lens, self.fs, self.aim, 0.15)

class follow(Preset):
    """keeps a moving subject in frame from a fixed offset, smoothed (a damped spring, never a hard clamp,
    so the camera lags a little and catches up: it never jerks). subject(t) -> world position."""
    kind, move = 'follow', True
    def __init__(self, subject, offset, lens=32, fstop=2.8, aim_off=(0, 0, 0), lag=0.35):
        self.s, self.off, self.lens, self.fs, self.aoff, self.lag = subject, V(offset), lens, fstop, V(aim_off), lag
    def _smooth(self, t, a):
        n = max(1, int(round((t - a) * FPS * 2))); dt = (t - a) / n if n else 0; x = V(self.s(a)); v = np.zeros(3)
        w = 2 * math.pi / max(0.05, self.lag * 2.2)                         # critically damped spring
        for i in range(1, n + 1):
            g = V(self.s(a + i * dt)); acc = w * w * (g - x) - 2 * w * v; v = v + acc * dt; x = x + v * dt
        return x
    def __call__(self, t, a, b):
        p = self._smooth(t, a); return F(p + self.off, p + self.aoff, self.lens, self.fs, p + self.aoff, 0.25)

class path(Preset):
    """the camera travels along waypoints (a smooth Catmull-Rom curve), e.g. following you in through the train
    door; aim(t) -> world point it looks at. Even speed along the curve, eased at both ends."""
    kind, move = 'path', True
    def __init__(self, points, aim, lens=28, fstop=2.8, t0=None, t1=None, ease='io5'):
        self.P = [V(p) for p in points]; self.aim, self.lens, self.fs, self.t0, self.t1, self.ease = aim, lens, fstop, t0, t1, EASE[ease]
        pts = [self.P[0]] + self.P + [self.P[-1]]; self.samples = []
        for i in range(1, len(pts) - 2):
            p0, p1, p2, p3 = pts[i - 1:i + 3]
            for s in np.linspace(0, 1, 40, endpoint=False):
                self.samples.append(0.5 * (2 * p1 + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3))
        self.samples.append(self.P[-1]); d = [0.0]
        for p, q in zip(self.samples, self.samples[1:]): d.append(d[-1] + np.linalg.norm(q - p))
        self.d = np.array(d) / d[-1]
    def __call__(self, t, a, b):
        w0, w1 = self.window(a, b, self.t0, self.t1); k = self.ease(rm(t, w0, w1))
        i = int(np.searchsorted(self.d, k)); i = max(1, min(i, len(self.d) - 1)); f = rm(k, self.d[i - 1], self.d[i])
        loc = lerp(self.samples[i - 1], self.samples[i], f); tg = V(self.aim(t))
        return F(loc, tg, self.lens, self.fs, tg, 0.15)

class whip(Preset):
    """a fast pan from A to B in `dur` seconds round time `at` (seconds from the segment start); motion blur does the
    smear. At most ONE per Reel."""
    kind, move, whip = 'whip', True, True
    def __init__(self, A, B, at, dur=0.22): self.A, self.B, self.at, self.dur = A, B, at, dur
    def __call__(self, t, a, b):
        c = a + self.at; return blend(self.A, self.B, e_io(rm(t, c - self.dur / 2, c + self.dur / 2)))

class crash_zoom(Preset):
    """a hard punch of the lens on the stake (a number, a red scanner), with a little overshoot and settle"""
    kind, move = 'crash_zoom', True
    def __init__(self, A, lens_to, at, dur=0.28): self.A, self.l1, self.at, self.dur = A, lens_to, at, dur
    def __call__(self, t, a, b):
        u = rm(t, a + self.at, a + self.at + self.dur); k = 1 + 0.08 * math.sin(math.pi * u) * (1 - u) if u < 1 else 1
        return self.A.moved(lens=lerp(self.A.lens, self.l1, e_out(u)) * (k if u > 0 else 1), loc=self.A.loc + drift(t, 3.0, 0.004))

# ---------------- transitions (between two places; each half lives in its own segment) ----------------
# The cut sits where the two halves meet, at a moment the frame shows almost nothing of either place
# (a screen or a sheet of paper fills it, or it is out of focus, or blown out by a light). Reel 18 is the model.
class through_in(Preset):
    """end of a shot: the camera pushes into a flat surface (a phone screen, a sheet of paper, a door's glass) until it
    fills the frame. surface = its centre, normal = the way it faces. Accelerates into the cut."""
    kind, move = 'through_in', True
    def __init__(self, surface, normal, A=None, dur=0.6, end_dist=0.035, lens=None):
        self.A, self.s, self.n, self.dur, self.d, self.lens = A, V(surface), (None if normal is None else V(normal) / np.linalg.norm(normal)), dur, end_dist, lens
    def __call__(self, t, a, b):
        if self.n is None: n = self.A.loc - self.s; self.n = n / np.linalg.norm(n)     # face the camera
        B = F(self.s + self.n * self.d, self.s, self.lens or self.A.lens, self.A.fstop, self.s, 0.0)
        f = blend(self.A, B, e_in(rm(t, b - self.dur, b)) ** 0.8)
        return f.moved(loc=f.loc + drift(t, 4.0, 0.004 * (1 - rm(t, b - self.dur, b))))
class through_out(Preset):
    """start of the next shot: out of a matching surface (paper -> paper, screen -> screen) back to framing B.
    Decelerates out of the cut, so the two halves read as one move."""
    kind, move = 'through_out', True
    def __init__(self, surface, normal, B=None, dur=0.7, start_dist=0.035, lens=None):
        self.B, self.s, self.n, self.dur, self.d, self.lens = B, V(surface), (None if normal is None else V(normal) / np.linalg.norm(normal)), dur, start_dist, lens
    def __call__(self, t, a, b):
        if self.n is None: n = self.B.loc - self.s; self.n = n / np.linalg.norm(n)
        A = F(self.s + self.n * self.d, self.s, self.lens or self.B.lens, self.B.fstop, self.s, 0.0)
        f = blend(A, self.B, e_out(rm(t, a, a + self.dur)) ** 1.25)
        return f.moved(loc=f.loc + drift(t, 5.0, 0.004 * rm(t, a, a + self.dur)))
class blur_in(Preset):
    """end of a shot: the focus slides to a point close to the lens and the aperture opens, so the place melts into
    soft shapes by the cut (a rack-focus bridge)"""
    kind, move = 'blur_in', True
    def __init__(self, A=None, dur=0.5, fstop=1.2): self.A, self.dur, self.fs = A, dur, fstop
    def __call__(self, t, a, b):
        k = e_io(rm(t, b - self.dur, b)); near = self.A.loc + (self.A.tgt - self.A.loc) / np.linalg.norm(self.A.tgt - self.A.loc) * 0.12
        return self.A.moved(focus=lerp(self.A.focus, near, k), fstop=lerp(self.A.fstop, self.fs, k), loc=self.A.loc + drift(t, 6.0, 0.004))
class blur_out(Preset):
    """start of the next shot: from soft to sharp on the new subject"""
    kind, move = 'blur_out', True
    def __init__(self, B=None, dur=0.55, fstop=1.2): self.B, self.dur, self.fs = B, dur, fstop
    def __call__(self, t, a, b):
        k = e_io(rm(t, a, a + self.dur)); near = self.B.loc + (self.B.tgt - self.B.loc) / np.linalg.norm(self.B.tgt - self.B.loc) * 0.12
        return self.B.moved(focus=lerp(near, self.B.focus, k), fstop=lerp(self.fs, self.B.fstop, k), loc=self.B.loc + drift(t, 7.0, 0.004))
class into_light(through_in):
    """end of a shot: push and tilt into a bright light (a lamp, a glowing stamp, a screen at full white); the light
    blooms over the frame by the cut. Pair with light_out (or through_out on a bright surface)."""
    kind = 'into_light'
    def __init__(self, light, A=None, dur=0.6, end_dist=0.7, normal=None): super().__init__(light, normal, A, dur, end_dist)
class light_out(through_out):
    kind = 'light_out'
    def __init__(self, light, B=None, dur=0.7, start_dist=0.7, normal=None): super().__init__(light, normal, B, dur, start_dist)

TRANSITION_PAIRS = {'through_in': ('through_out', 'light_out'), 'into_light': ('light_out', 'through_out'),
                    'blur_in': ('blur_out',)}

# ---------------- segments ----------------
ENTER = ('through_out', 'light_out', 'blur_out')
class seg:
    """one camera shot: a place, start and end (seconds) and ONE body preset. Optionally `enter` (how the camera
    comes in from the last place: through_out / light_out / blur_out) and `exit` (how it leaves for the next one:
    through_in / into_light / blur_in). Leave a transition's framing as None: it is taken from the body, so the
    transition starts (or ends) exactly where the body is. subject = the world point the viewer's eye is on."""
    def __init__(self, place, a, b, body, enter=None, exit=None, subject=None, name=None):
        a, b = snap(a), snap(b)
        self.place, self.a, self.b, self.body, self.enter, self.exit = place, a, b, body, enter, exit
        self.subject, self.name = subject, name or '%s %.2f' % (place, a)
        self.ba = a + (enter.dur if enter else 0.0); self.bb = b - (exit.dur if exit else 0.0)
        if self.bb <= self.ba: raise ValueError(f'{self.name}: transitions longer than the shot')
        if enter is not None and getattr(enter, 'B', 1) is None: enter.B = body(self.ba, self.ba, self.bb)
        if exit is not None and getattr(exit, 'A', 1) is None: exit.A = body(self.bb, self.ba, self.bb)
        self.presets = [p for p in (enter, body, exit) if p is not None]
    def __call__(self, t):
        if self.enter is not None and t < self.ba: return self._seam(self.enter, t, self.ba, rm(t, self.a, self.ba))
        if self.exit is not None and t >= self.bb: return self._seam(self.exit, t, self.bb, rm(t, self.b, self.bb))
        return self.body(t, self.ba, self.bb)
    def _seam(self, trans, t, seam, k):
        """the body and a transition each drift on their own, so the picture jumped 5 to 21 px in one frame where one takes over
        (Reel 26 f124 + f284, 26 Dec 2026). What stands between them at the seam is given to the transition and fades out
        towards the cut (k = 1 at the seam, 0 at the cut)."""
        gap = self.body(seam, self.ba, self.bb).loc - trans(seam, self.a, self.b).loc; f = trans(t, self.a, self.b)
        return f.moved(loc=f.loc + gap * e_io(k))

def at(segs, t):
    """the camera at time t: (loc, target, lens, fstop, focus, shake)"""
    s = seg_at(segs, t)
    if s.a - 1e-6 <= t < s.b - 1e-6: return s(t).tuple()
    return segs[-1](min(t, segs[-1].b - 1e-6)).tuple()

def seg_at(segs, t):
    for s in segs:
        if s.a - 1e-6 <= t < s.b - 1e-6: return s
    return segs[-1]

# ---------------- the checker ----------------
def _ang(a, b): return math.degrees(math.acos(clamp(float(a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12), -1, 1)))

def project(f, p, aspect=9 / 16):
    """where world point p lands on screen (x, y in 0..1, y down) for framing f; None when behind the camera.
    Sensor fit AUTO: the 36 mm spans the longer side, the height of a vertical Reel."""
    fwd = f.tgt - f.loc; fwd /= np.linalg.norm(fwd); right = np.cross(fwd, V((0, 0, 1))); right /= np.linalg.norm(right)
    up = np.cross(right, fwd); d = V(p) - f.loc; z = d @ fwd
    if z <= 1e-6: return None
    half_h = SENSOR / 2 / f.lens; half_w = half_h * aspect
    return (0.5 + (d @ right) / z / half_w / 2, 0.5 - (d @ up) / z / half_h / 2)

def check(segs, fps=FPS, eye_max=0.22, move_deg_s=4.0, move_m_s=0.06, whip_deg_s=150.0):
    """the camera rules, before rendering. Returns a report (text); lines starting FAIL break a rule, WARN are for a look."""
    out, fails = [], 0; whips = 0
    for i, s in enumerate(segs):
        n = max(2, int(round((s.b - s.a) * fps))); ts = [s.a + k / fps for k in range(n)]; fr = [s(t) for t in ts]
        # speed per frame: aim turn (deg/s) and travel (m/s), focus travel too (a rack is a move)
        ang = [0.0] + [_ang(fr[k].tgt - fr[k].loc, fr[k - 1].tgt - fr[k - 1].loc) * fps for k in range(1, n)]
        trav = [0.0] + [np.linalg.norm(fr[k].loc - fr[k - 1].loc) * fps for k in range(1, n)]
        foc = [0.0] + [abs(np.linalg.norm(fr[k].focus - fr[k].loc) - np.linalg.norm(fr[k - 1].focus - fr[k - 1].loc)) * fps for k in range(1, n)]
        lens = [0.0] + [abs(fr[k].lens - fr[k - 1].lens) * fps for k in range(1, n)]
        moving = [a_ > move_deg_s or b_ > move_m_s or c_ > 0.25 or d_ > 4.0 for a_, b_, c_, d_ in zip(ang, trav, foc, lens)]
        runs, cur = [], None
        for k, m in enumerate(moving):
            if m and cur is None: cur = k
            if not m and cur is not None:
                if k - cur >= 3: runs.append((cur, k))
                cur = None
        if cur is not None and n - cur >= 3: runs.append((cur, n))
        # runs closer than 0.25 s are one move
        merged = []
        for r in runs:
            if merged and r[0] - merged[-1][1] < 0.25 * fps: merged[-1] = (merged[-1][0], r[1])
            else: merged.append(r)
        trans = [p for p in (s.enter, s.exit) if p is not None]
        e0 = int(round(s.enter.dur * fps)) if s.enter else 0; e1 = n - (int(round(s.exit.dur * fps)) if s.exit else 0)
        body_moves = [r for r in merged if not (r[1] <= e0 + 2 or r[0] >= e1 - 2)]
        # a body move that runs straight into the exit transition is still one move (it hands over)
        body_moves = [(max(r[0], e0), min(r[1], e1)) for r in body_moves if min(r[1], e1) - max(r[0], e0) >= 3]
        kinds = '+'.join(p.kind for p in s.presets)
        line = f'  {i + 1:2d} {s.name:<22s} {s.a:6.2f}-{s.b:6.2f}  {kinds:<28s} moves {len(body_moves)}'
        if len(body_moves) > 1: line += '   FAIL: more than one move in one shot'; fails += 1
        if s.body.move is False and len(body_moves) == 1: line += '   FAIL: a hold that moves'; fails += 1
        elif len(body_moves) == 0 and not trans and (s.b - s.a) > 1.2: line += '   (holds: fine if the action moves)'
        out.append(line)
        pk = max(ang[e0:e1] or [0.0])                     # transitions may turn fast; only the body counts as a whip
        if any(p.whip for p in s.presets) or pk > whip_deg_s: whips += 1
        # pops: a single-frame jump far bigger than the frames around it
        for k in range(2, n - 2):
            nb = max(1e-4, np.median(trav[k - 2:k] + trav[k + 1:k + 3])); na = max(1e-3, np.median(ang[k - 2:k] + ang[k + 1:k + 3]))
            if (trav[k] > 6 * nb and trav[k] > 0.8) or (ang[k] > 6 * na and ang[k] > 40):
                out.append(f'     FAIL: pop at {ts[k]:.2f} s (one-frame jump)'); fails += 1; break
    if whips > 1: out.append(f'FAIL: {whips} whips (rule: at most one per Reel)'); fails += 1
    for A, B in zip(segs, segs[1:]):
        if abs(A.b - B.a) > 1e-3: out.append(f'FAIL: gap or overlap between {A.name} and {B.name}'); fails += 1
        if A.place == B.place:
            out.append(f'FAIL: cut at {B.a:.2f} s inside one place ({A.place}): hand over with one camera move instead'); fails += 1
        else:
            lt = A.exit.kind if A.exit else A.body.kind; ft = B.enter.kind if B.enter else B.body.kind
            if lt in TRANSITION_PAIRS and ft not in TRANSITION_PAIRS[lt]:
                out.append(f'WARN: {A.name} ends with {lt} but {B.name} starts with {ft} (expected {" or ".join(TRANSITION_PAIRS[lt])})')
            if lt not in TRANSITION_PAIRS and ft not in ('through_out', 'light_out', 'blur_out'):
                out.append(f'note: plain cut at {B.a:.2f} s ({A.place} -> {B.place}); fine for a change of time, or use a camera transition')
        if A.subject is not None and B.subject is not None and A.exit is None and B.enter is None:
            pa = project(A(A.b - 1e-4), A.subject); pb = project(B(B.a), B.subject)
            if pa and pb:
                d = math.hypot(pa[0] - pb[0], (pa[1] - pb[1]) * 16 / 9)
                if d > eye_max: out.append(f'WARN: eye-trace at {B.a:.2f} s: the subject jumps {d:.2f} frame widths across the cut')
    head = f'camera check: {len(segs)} shots, {whips} whip(s), ' + ('OK' if not fails else f'{fails} FAIL')
    return head + '\n' + '\n'.join(out)
