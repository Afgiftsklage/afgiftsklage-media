"""English long video: the captured movement layer (pipeline3d/humans ACT.md, 23 Dec 2026) under the calls the shots
already make. EN_ACT=1 turns it on, EN_ACT=0 is the walk and the stances of 22 Dec (nothing here is imported then).

  lf.walk(...)            -> the same dict, plus its own recipe (w['spec']), so the walk can be performed instead
  hum_en.pose_walker(P,w) -> walk_pose(): travel.go along the same points, starting and arriving at the same seconds; the
                             place and heading the performance really has go back into w['loc'] / w['face'], so cameras,
                             phones and looks follow the person
  human.look(P, ...)      -> on a performed body an act.Gaze (the captured head turned towards the point), never a reset head
  hum_en.hold_at          -> on a performed body the act arm solver
"""
import os, math, json, zlib
from mathutils import Vector, Matrix
import numpy as np
import human, act, travel, waiting
import kit, lf, lkit, arms_en

ON = os.environ.get('EN_ACT', '1') == '1'
LSY = 800.0             # the station's y (shots.LS)
W_ = {}                 # (figure, recipe) -> the built walk
REPORT = []             # one line per built walk (EN_ACT_LOG=1 prints them)

def seed_of(*a): return zlib.crc32(json.dumps(a).encode()) % 9973

NEW_METRO = os.environ.get('EN_METRO', '1') == '1'                # metro_en.py: the sill reaches the platform, the aisle runs between two rows of benches
AISLE = 1.45 if NEW_METRO else 0.95
def metro_floor(x, y):
    """platform 0, carriage floor 6 cm up behind the door line"""
    return 0.06 if y < LSY - (0.06 if NEW_METRO else 0.25) else 0.0

_walk0 = lf.walk
def walk(t, t0, pts, speed=1.3, face0=None, face1=None, hop_h=0.16):
    w = _walk0(t, t0, pts, speed=speed, face0=face0, face1=face1, hop_h=hop_h)
    w['spec'] = dict(t0=float(t0), t1=float(w['t1']), pts=[tuple(round(float(c), 4) for c in p) for p in pts],
                     face0=None if face0 is None else round(float(face0), 5), face1=None if face1 is None else round(float(face1), 5))
    w['t'] = t; w['loc0'] = w['loc'].copy()
    return w

STAIRS = travel.stairs((-1.0, LSY + 12.78), -math.pi / 2, 12, -0.2, 0.36, z0=2.4)      # shots.stairs(), walked down
BUS_STEP = travel.stairs((2.85, -3.2), math.pi / 2, 1, 0.25 if os.environ.get('EN_BUS', '1') == '1' else 0.335, 0.45, z0=0.15)             # from the pavement up into the bus (its floor 0.485; it kneels only in r6_kids)

def tidy_path(pts):
    """the points a person walks through: the boarding paths carry extra points for the old gliding root (in front of
    the door, in the doorway, inside) that lie closer together than a stride. A point goes when the way hardly bends there or
    when it is nearer than 0.5 m to the last kept one."""
    P = [np.array(p[:2], float) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = out[-1], P[i], P[i + 1]
        if np.linalg.norm(b - a) < 0.5 or np.linalg.norm(P[-1] - b) < 0.35: continue
        u, v = b - a, c - b; bend = abs((math.atan2(v[1], v[0]) - math.atan2(u[1], u[0]) + math.pi) % (2 * math.pi) - math.pi)
        if bend < math.radians(8) and np.linalg.norm(v) > 0.3: continue
        out.append(b)
    out.append(P[-1]); return [tuple(map(float, p)) for p in out]

def door_path(sp):
    """on or off the metro (lf.metro_in's points, five or six of them, either way round): one line through the door and
    one turn in the carriage, as people walk it, instead of three right angles inside two metres. None: not a door path"""
    p = [tuple(q) for q in sp['pts']]
    if len(p) < 5: return None
    up = abs(p[0][2]) < 1e-3 and abs(p[3][2] - 0.06) < 1e-3 and abs(p[2][0] - p[3][0]) < 1e-3
    if not up: return None
    dx = p[2][0]; f = p[0]; i = p[-1]; yl = LSY - 0.25; ya = LSY - AISLE
    cross = lambda a, b: a[0] + (b[0] - a[0]) * (a[1] - yl) / max(1e-6, a[1] - b[1])
    far = len(p) >= 6 and abs(p[4][1] - (LSY - AISLE)) < 1e-3                # board_metro(aisle=True)
    if not far and len(p) != 5: return None
    end = (i[0], LSY - AISLE + 0.05) if far else (i[0], i[1])                     # down the aisle on the door side of the poles (door +-1.0, y -1.3)
    best = None
    for c in np.arange(-0.5, 0.51, 0.05):                                # where the turn into the aisle is
        b = (dx + float(c), ya if far else LSY - 0.75); o = abs(cross(f, b) - dx)
        cost = 4 * max(0.0, o - 0.12) + 0.3 * abs(c) - (0.2 * abs(c) if far and c * (i[0] - dx) > 0 else 0)
        if best is None or cost < best[0]: best = (cost, b, o)
    _, b, o = best
    if o <= 0.33: return [f[:2], b, end]
    s = 1.0 if f[0] > dx else -1.0                                       # too flat an angle: round in front of the door first
    return [f[:2], (dx + 0.12 * s, LSY + 0.75), (dx, ya), end] if far else [f[:2], (dx + 0.12 * s, LSY + 0.75), end]

VMAX = 1.75             # m/s: brisk, not a run
TUNE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'walks_en.json')       # the pace, step length and take picked for every walk
_TUNE = {}
def bounce(W, ground=None):
    """how much the body goes up and down within 0.6 s of level walking (m): 4 to 6 cm is a person, 10 cm and more is
    legs that do not reach (steps too long for them)"""
    F = act.FPS; a = int(W.marks['go'] * F) + 15; b = int(W.marks['arrive'] * F) - 10; w = 36; r = 0.0
    fl = None if ground is None else np.array([ground(*p) for p in W.pel[:, :2]])
    for i in range(0, max(1, b - a - w), 2):
        k = slice(a + i, a + i + w)
        if fl is not None and np.ptp(fl[max(0, a + i - 20):a + i + w + 20]) > 0.01: continue
        if W.pel[k, 2].size: r = max(r, float(np.ptp(W.pel[k, 2])))
    return r

def soft_knees(W, sigma=2.5, low=0.003):
    """a leg that is stretched to its last millimetres turns 1 cm of length into 15 degrees of knee, so the knee snapped when
    a foot landed (22 to 27 deg per picture squared; people about 10). The knee's bend is smoothed over time and the ankle
    follows it along the leg: 2 to 3 mm on a planted foot, about 12 mm for the moment of a landing. Told to the kit thread."""
    if getattr(W, 'soft_en', False) or hasattr(act, 'soft_knees'): return W
    G = W.g; pq = W.m.q['pelvis']
    for s in act.SIDES:
        a, b = G.thigh[s], G.calf[s]; v = W.ank[s] - (W.pel + act.qrot(pq, G.hipoff[s])); d = np.linalg.norm(v, axis=1)
        f = np.pi - np.arccos(np.clip((a * a + b * b - np.minimum(d, (a + b) * 0.9999) ** 2) / (2 * a * b), -1, 1)); f = act.smooth(f[:, None], sigma)[:, 0]
        d2 = np.sqrt(a * a + b * b + 2 * a * b * np.cos(f)); new = W.ank[s] - v / d[:, None] * (d - d2)[:, None]
        new[:, 2] = np.maximum(new[:, 2], W.ank[s][:, 2] - low); W.ank[s] = new
    W.soft_en = True; return W

def soft_hands(W, fast=14.0, sigma=6.0, pad=10):
    """the recorded hand sometimes flips from bent back to bent in within three pictures (6.37 s, 90 degrees; the marker
    data of the hand is thin). Where a hand turns more than <fast> degrees per picture against the forearm, its direction and
    the palm's are eased over about half a second; everywhere else the recording stays as it is."""
    if getattr(W, 'hands_en', False): return W
    d = W.m.d; W.flips = []
    for s in act.SIDES:
        h, l = d['hand_' + s], d['lowerarm_' + s]; hot = np.zeros(len(h), bool)
        for v in (h, d['palm_' + s]):
            a = np.degrees(np.arccos(np.clip(np.sum(act._n(v[1:]) * act._n(v[:-1]), 1), -1, 1))) - np.degrees(np.arccos(np.clip(np.sum(act._n(l[1:]) * act._n(l[:-1]), 1), -1, 1)))
            for i in np.nonzero(a > fast)[0]: hot[max(0, i - pad):i + pad + 2] = True
        if not hot.any(): continue
        k = np.clip(act.smooth(hot.astype(float)[:, None], 2.0), 0, 1); W.flips.append((s, int(hot.sum())))
        for n in ('hand_' + s, 'palm_' + s): v = act._n(d[n]); d[n] = act._n(v * (1 - k) + act._n(act.smooth(v, sigma)) * k)
    if W.flips and os.environ.get('EN_ACT_LOG'): print('ACTHANDS', W.flips, 'pictures eased', flush=True)
    W.hands_en = True; return W

def even_steps(W, amax=20.0, far=0.30):
    """a short step whose foot is in the air for a third of a second can still do all its sideways travel in a tenth of it
    (a turn on the spot, 3:46 and 6:31: 8 cm between two pictures). The kit's _time_steps looks at the time in the air only.
    The travel is spread over the whole step, and the lift goes with it. Steps of a walk (longer than <far>) stay as they are."""
    if getattr(W, 'even_en', False): return W
    F = act.FPS; W.evened = []
    for s in act.SIDES:
        con = W.m.con[s]; runs = act._runs(act._tidy((con[:, 0] > 0) | (con[:, 1] > 0), 3, 4)); a = W.ank[s].copy()
        for (_, g0), (g1, _) in zip(runs[:-1], runs[1:]):
            i = np.arange(g0 - 1, g1 + 1); n = len(i)
            if g0 < 2 or g1 > len(a) - 2 or n < 8 or abs(W._gz(*a[g0 - 1, :2]) - W._gz(*a[g1, :2])) > 0.02: continue      # up or down a step: not ours
            d = float(np.linalg.norm(a[g1, :2] - a[g0 - 1, :2])); acc = float(np.linalg.norm(np.diff(a[g0 - 2:g1 + 2, :2], 2, axis=0), axis=1).max()) * F * F
            if not 0.02 < d < far or acc <= amax: continue
            u = np.linspace(0, 1, n); e = u ** 3 * (10 - 15 * u + 6 * u * u)
            xy = a[g0 - 1, :2] * (1 - e)[:, None] + a[g1, :2] * e[:, None]
            soft = act.smooth(a[i, 2][:, None], 3.0)[:, 0]; k = np.sin(np.pi * u) ** 0.5                       # the ends keep their footprint
            a[i, :2] = xy; a[i, 2] = a[i, 2] * (1 - k) + soft * k; W.evened.append((s, round(g0 / F, 2), round(d, 2), round(acc)))
        W.ank[s] = a
    W.even_en = True; return W

def tune_key(P, sp, pts, dur): return '%s %s %.2f' % (P['arm'].name, ' '.join('%.2f,%.2f' % tuple(p[:2]) for p in pts), dur)

def build(P, sp, ground=None, pre=0.4, post=0.8, path=None, **kw):
    """the performed walk for one recipe: about as long as the old one, with steps the figure's legs can take"""
    pts = path or door_path(sp) or tidy_path(sp['pts']); dur = sp['t1'] - sp['t0']; who = P['arm'].name; key = tune_key(P, sp, pts, dur)
    seed = seed_of(who, sp['pts'])       # not the second: moving a start keeps the same walk
    def take(v, stride, sd):
        per = travel.person(who); per['stride'] *= stride
        return travel.go(P, pts, face_end=sp['face1'], face_start=sp['face0'], t_go=pre, speed=v, seed=sd, ground=ground, after=post, person=per, **kw)
    if not _TUNE and os.path.exists(TUNE): _TUNE.update(json.load(open(TUNE)))
    if key in _TUNE and not os.environ.get('EN_ACT_RETUNE'): e, v, stride, k = _TUNE[key]; W = take(v, stride, seed + k)
    else:
        L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])); v0 = min(VMAX, max(0.5, L / max(0.6, dur - 0.5))); best = None
        for k in (0, 1, 2):
            for stride in (0.85, 0.72, 1.0):
                for v in sorted({round(min(VMAX, v0 * f), 2) for f in (1.22, 1.08, 0.95)}, reverse=True):
                    try: W = take(v, stride, seed + k)
                    except Exception: continue
                    d = W.marks['arrive'] - W.marks['go']; st = [float(x) for x in (W.info.get('stretch') or [])]
                    e = max(0.0, bounce(W, ground) - 0.06) / 0.02 + max(0.0, abs(math.log(d / dur)) - 0.09) / 0.18 + 2.0 * max([0.0] + [(math.log(x) if x > 1 else -0.6 * math.log(x)) - 0.15 for x in st if x > 0.05]) + 6.0 * max(0.0, W.drop - 0.04)
                    if best is None or e < best[0] - 1e-6: best = (e, v, stride, k, W)
                    if e < 0.3: break
                if best and best[0] < 0.3: break
            if best and best[0] < 0.3: break
        e, v, stride, k, W = best; _TUNE[key] = [round(e, 2), v, stride, k]
        old = json.load(open(TUNE)) if os.path.exists(TUNE) else {}; old[key] = _TUNE[key]
        with open(TUNE, 'w') as fh: json.dump(old, fh, indent=0, sort_keys=True)
    d = W.marks['arrive'] - W.marks['go']; W.path_en = pts; W.seed_en = seed + k
    REPORT.append(dict(who=who, t0=round(sp['t0'], 2), dur=round(dur, 2), new=round(d, 2), v=v, stride=stride, k=k, cost=e, bounce=round(100 * bounce(W, ground), 1), drop=round(100 * W.drop, 1), stretch=[round(float(s), 2) for s in (W.info.get('stretch') or [])], path=[[round(float(c), 2) for c in p[:2]] for p in pts]))
    return W

def real_t1(W, sp):
    """the film second the performed walk arrives: the old arrival when a change of pace under 10 % reaches it, else its own"""
    d = W.marks['arrive'] - W.marks['go']; old = sp['t1'] - sp['t0']; r = min(1.10, max(0.93, d / old)); return sp['t0'] + d / r, r

def walk_time(W, sp, t):
    go_, ar = W.marks['go'], W.marks['arrive']; t1, r = real_t1(W, sp)
    if t <= sp['t0']: return go_ + (t - sp['t0'])
    if t >= t1: return ar + (t - t1)
    return go_ + (t - sp['t0']) * r

def ground_for(sp):
    zs = [p[2] if len(p) > 2 else 0.0 for p in sp['pts']]
    if max(zs) - min(zs) < 0.005: return None, zs[0]
    return metro_floor, 0.0

def join_before(a, b, ta, tb=0.2, blend=0.6):
    """a (standing) then b (the walk): act.join2, but b keeps its place in the world (join2 moves b onto a) and its marks"""
    m = act.join2(a, b, ta=ta, tb=tb, blend=blend); F = act.FPS
    ia, ib = int(round(ta * F)), int(round(tb * F)); k = m.n - 5; kb = min(b.n - 1, ib + (k - ia)); k = ia + kb - ib
    pm, pb = m.pos['pelvis'][k, :2].copy(), b.pos['pelvis'][kb, :2]
    m2 = m._turn(float(b.heading()[kb] - m.heading()[k]), pm, (0, 0))
    m2 = m2._turn(0.0, (0, 0), pb - m2.pos['pelvis'][k, :2]); m2.marks = dict(m.marks); m2.info = getattr(b, 'info', {}); return m2

class Go:
    """standing from <since>, then one walk, then standing till <until>: one motion, no change-over"""
    def __init__(self, P, sp, ground, z0, since, until, path=None, mood='calm', head=False, turned=0.0, **kw):
        pre = max(0.0, sp['t0'] - since); post = max(0.0, until - sp['t1']); L = P_leg(P)
        W = build(P, sp, ground=ground, pre=min(pre, 0.5) if pre > 0.05 else 0.3, post=0.9 if post > 0 else 0.4, path=path, **kw)
        m = W.m; info = W.info; seed = W.seed_en
        W0_path = W.path_en; self.z0 = z0; self.sp = sp; mk = dict(W.marks); ch = False
        if pre > 1.3:
            pts = W.path_en; f0 = sp['face0'] if sp['face0'] is not None else math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])
            s = waiting.stand(P, pts[0], f0, pre + 1.0, mood, seed=seed, acts_on=False); g = m.marks['go']; tb = max(0.1, g - 0.35)
            m = join_before(s.m, m, ta=pre - 0.35, tb=tb, blend=0.6); ch = True
        end = m.marks.get('turned', m.marks['arrive'])
        if post > 2.0 and info.get('stop', True):
            x, y = sp['pts'][-1][:2] if path is None else path[-1][:2]
            s = waiting.stand(P, W.path_en[-1], float(W.head[-1]), post + 2.0, mood, seed=seed + 1, acts_on=False)
            mk2 = dict(m.marks); m = act.join2(m, s.m, ta=min(end + 0.5, m.seconds - 0.35), tb=0.4, blend=0.6); m.marks = {**m.marks, **mk2}; ch = True
        if ch: m.info = info; W2 = travel.Walk(P, m, ground=ground); W2.info = dict(info, stop=False); W = W2
        self.W = soft_hands(soft_knees(even_steps(W))); self.push = travel.Climb(P, self.W) if ground is not None else None       # a small child pushes on the knee at the bus step
        # where cameras, phones and looks think the person is: the body's way without the sway of each step
        F = act.FPS; w = max(1, int(0.30 * F)); self.xy = act.smooth(W.pel[:, :2], w); self.hd = act.smooth(np.unwrap(W.head)[:, None], w)[:, 0]
        if ground is None: self.z = None
        else:
            g_ = np.array([ground(*p) for p in W.pel[:, :2]]); self.z = act.smooth(g_[:, None], int(0.12 * F))[:, 0]
        self.off = (0.0, 0.0); self.turned = turned
        if head and pre > 1.3:                 # she stands under a close phone camera first: her head where the rig expects it, the walk goes with it
            f0 = sp['face0'] if sp['face0'] is not None else float(self.hd[0]); self.off = head_offset(P, lambda t: self.pose(P, t), np.linspace(max(since, sp['t0'] - 6.0), sp['t0'] - 0.4, 5), W0_path[0], f0 + turned)
        i0, i1 = (int(max(0.0, self.s(x)) * F) for x in (max(since, sp['t0'] - 6.0), sp['t0'] - 0.3))
        self.fix = np.array(W0_path[0][:2]) - self.xy[i0:max(i1, i0 + 1)].mean(0) if head and pre > 1.3 else np.array(self.off)       # until she goes, "where she stands" is the spot itself
    def s(self, t): return walk_time(self.W, self.sp, t)
    def at(self, t):
        x = min(max(self.s(t) * act.FPS, 0.0), len(self.xy) - 1.0); i = min(int(x), len(self.xy) - 2); f = x - i
        g = lambda a: a[i] * (1 - f) + a[i + 1] * f
        u = min(1.0, max(0.0, t - self.sp['t0'])); u = u * u * (3 - 2 * u); p = g(self.xy) + self.fix * (1 - u) + np.array(self.off) * u; return Vector((float(p[0]), float(p[1]), self.z0 if self.z is None else float(g(self.z)))), float(g(self.hd)) + self.turned * (1 - u)
    def pose(self, P, t, off=(0, 0, 0)):
        s = self.s(t); self.W.pose(P, s, base=(off[0] + self.off[0], off[1] + self.off[1], self.z0 + off[2]))
        if self.push is not None and self.push.on: self.push.pose(P, s)
        # act counts time from the performance's start; breathing, blinks and living fingers run on the film's clock
        P['t'] = t

def P_leg(P): human._fk_setup(P); return P['leg']

def span(t):
    sid = kit.shot_at(lkit.TL['shot_list'], t)[0]
    for i, a, b in lkit.TL['shot_list']:
        if i == sid: return a, b
    return t - 1, t + 1

def go(P, t, sp, ground=None, z0=0.0, since=None, until=None, path=None, off=(0, 0, 0), **kw):
    """pose P at film second t on the performance of this recipe; returns (place, heading)"""
    key = (P['arm'].name, sp['t0'], sp['t1'], sp['face0'], sp['face1'], tuple(sp['pts']), since, until)
    if key not in W_:
        mk = lambda sp, turned=0.0: Go(P, sp, ground, z0, since if since is not None else sp['t0'] - 0.3, until if until is not None else sp['t1'] + 0.5, path=path, turned=turned, **kw)
        P['en_yaw'] = 0.0; W_[key] = mk(sp); y = P['en_yaw']
        if abs(y) > 0.03 and sp['face0'] is not None: W_[key] = mk(dict(sp, face0=sp['face0'] - y), y)            # as in stand()
        if os.environ.get('EN_ACT_LOG'): print('ACTWALK', json.dumps(REPORT[-1]), flush=True)
    G = W_[key]; G.pose(P, t, off); p, f = G.at(t); p = p + Vector(off); P['en_loc'] = p.copy(); P['en_go'] = G; return p, f

def walk_pose(P, w, offset=(0, 0, 0)):
    """hum_en.pose_walker on a performed walk; False = not ours (the old path poses it)"""
    sp = w.get('spec')
    if sp is None or P.pop('noact', False): return False
    a, b = span(w['t'])
    d = w['loc'] - w['loc0']; off = Vector((d.x, d.y, 0.0)) + Vector(offset)          # what the shot added itself (she leaves with the train)
    g = P.get('ground')
    if g is not None and not getattr(g, 'zones', None): return False
    P.pop('ground', None)
    gr, z0 = ground_for(sp) if g is None else (g, 0.0)
    kw = dict(w.get('kw', {})); since = max(a - 0.2, sp['t0'] - 30) if sp['t0'] > a else None
    if 'pre' in kw: since = sp['t0'] - kw.pop('pre')
    until = b + 0.2 if sp['t1'] < b else None
    p, f = go(P, w['t'], sp, gr, z0, since, until, off=off, path=w.get('path'), **kw)
    w['loc'], w['face'] = p, f; G = P['en_go']; w['t1'] = real_t1(G.W, sp)[0]
    w['k'] = min(1.0, max(0.0, (w['t'] - sp['t0']) / (w['t1'] - sp['t0']))); w['moving'] = 0 < w['k'] < 1
    return True

# ---------------------------------------------------------------- standing, with turns on the spot
# shots whose people stand still under kit.pose_pawn at one spot and heading: they stand in a captured wait instead
# (weight on one leg, small shifts); a shot that turns or moves them by itself is not in here
STANDS = dict(in_car={'pax_m': 'bored', 'old_f': 'calm', 'pax_m2': 'bored'}, r2_slow='calm', r2_fwd='calm', r6_own='calm', r6_five='calm', wk_card={'insp_b': 'watch', 'pax_f': 'calm', 'pax_m': 'calm'})
class Stay:
    """standing at xy from <since> to <until>; turns = [(film second it starts, heading)]: captured turns with their steps"""
    def __init__(self, P, xy, z, f0, since, until, turns=(), mood='calm', seed=None, acts=False, head=None, turned=0.0):
        self.turned = turned; P_leg(P); seed = seed_of(P['arm'].name, [round(float(c), 2) for c in xy], round(f0, 2)) if seed is None else seed; self.seed = seed; self.z = z; self.t0 = since; f = float(f0)
        first = turns[0][0] if turns else until
        m = waiting.stand(P, xy, f, max(1.5, first - since + 1.2), mood, seed=seed, acts_on=acts).m; self.marks = []; T = [0.0]
        for i, (tg, f1) in enumerate(turns):
            f1 = f + ((float(f1) - f + math.pi) % (2 * math.pi) - math.pi)
            tn = travel.turn(P, xy, f, f1, t_go=0.5, after=1.2, seed=seed + i); dur = tn.marks['turned'] - tn.marks['go']; ta = tg - since
            m = join_before(m, tn.m, ta=max(0.2, ta - 0.3), tb=0.2, blend=0.5) if ta > 0.35 else tn.m.cut(max(0.0, 0.5 - ta), tn.m.seconds)
            nxt = (turns[i + 1][0] if i + 1 < len(turns) else until) - since; te = min(ta + dur + 0.6, m.seconds - 0.3)
            if nxt > te + 0.5: m = act.join2(m, waiting.stand(P, xy, f1, nxt - te + 2.0, mood, seed=seed + 7 + i, acts_on=acts).m, ta=te, tb=0.4, blend=0.6)
            self.marks.append((tg, tg + dur, f, f1)); f = f1
        self.W = soft_knees(even_steps(travel.Walk(P, m, ground=None))); self.xy = xy
        F = act.FPS; self.hd = act.smooth(np.unwrap(self.W.head)[:, None], int(0.25 * F))[:, 0]
        self.f0 = f0; self.off = (0.0, 0.0)
        a, b = head or (max(since, until - 6.0) if turns else since, until); self.off = head_offset(P, lambda t: self.pose(P, t), np.linspace(a, b, 5), xy, self.heading(b))
    def heading(self, t):
        """the asked heading, eased through each turn (what cameras and phones follow)"""
        f = self.f0
        for a, b, f0, f1 in self.marks:
            u = min(1.0, max(0.0, (t - a) / max(0.1, b - a))); f = f0 + (f1 - f0) * u * u * (3 - 2 * u) if t > a else f
        return f + self.turned
    def pose(self, P, t): self.W.pose(P, min(max(0.0, t - self.t0), self.W.seconds), base=(self.off[0], self.off[1], self.z)); P['t'] = t

def stand(P, loc, f0, t, turns=(), mood='calm', since=None, until=None, acts=False, seed=None, head=None):
    """the figure stands at loc facing f0 (turning on the spot at <turns>) at film second t; returns its heading"""
    a, b = span(t); a = a - 0.3 if since is None else since; b = b + 0.3 if until is None else until; loc = Vector(loc)
    key = ('stand', P['arm'].name, tuple(round(c, 3) for c in loc), round(float(f0), 3), tuple((round(x, 3), round(float(y), 3)) for x, y in turns), round(a, 3), round(b, 3), mood)
    if key not in W_:
        W_[key] = S = Stay(P, (loc.x, loc.y), loc.z, f0, a, b, turns, mood, seed, acts, head)
        if abs(P['en_yaw']) > 0.03:                # the shoulders square to where the shot thinks they are: a phone camera looks over one of them
            y = P['en_yaw']; W_[key] = Stay(P, (loc.x, loc.y), loc.z, f0 - y, a, b, [(x, f - y) for x, f in turns], mood, S.seed, acts, head, turned=y)
        if os.environ.get('EN_ACT_LOG'): print('ACTSTAND', P['arm'].name, 'from %.1f to %.1f' % (a, b), 'turns', [(round(x[0], 2), round(x[1], 2)) for x in W_[key].marks], flush=True)
    P.pop('ground', None); G = W_[key]; G.pose(P, t); P['en_loc'] = loc.copy(); P['en_go'] = G; return G.heading(t)

def stand_here(P, loc, face, t):
    """kit.pose_pawn in a shot of STANDS"""
    if P.get('kid'): return False
    sid = kit.shot_at(lkit.TL['shot_list'], t)[0]; m = STANDS.get(sid)
    if m is None or Vector(loc).z < -50: return False
    if isinstance(m, dict): m = m.get(P['arm'].name.split('.')[0])
    if m is None: return False
    stand(P, loc, face, t, mood=m); return True

def arm_part(P, side, hold, up):
    """a hold blended with what the captured arm does: up 1 = the hold, 0 = the arm of the body; the fingers keep the hold's grip"""
    k = act.bell(up)
    A = act.arm_state(P, side); hold()
    if k >= 0.999: return
    B = act.arm_state(P, side); act.set_arm(P, A, B, k, kf=1.0, lift=0.03)

_look0 = human.look
def look(P, pitch=0.0, yaw=0.0, *a, **k):
    if P.get('act') is None: return _look0(P, pitch, yaw, *a, **k)
    if abs(pitch) < 1e-6 and abs(yaw) < 1e-6: return
    f = P['root'].rotation_euler.z + yaw; e = human.eye_world(P)
    tg = e + Vector((math.cos(f) * math.cos(pitch), math.sin(f) * math.cos(pitch), -math.sin(pitch))) * 3.0
    act.Gaze([(0.0, tuple(tg))], head=1.0).pose(P, P.get('t') or 0.0, k=min(1.0, math.hypot(pitch, yaw) / 0.12))      # a turn that fades to nothing ends on the captured head

_hand_on0 = human.hand_on
def hand_on(P, side, point, normal, along=(0, 0, 1), k=1.0):
    arms_en.pin(P, side, k)
    if P.get('act') is None or k >= 0.999: return _hand_on0(P, side, point, normal, along=along, k=k)
    act.blend_to(P, side, lambda: _hand_on0(P, side, point, normal, along=along, k=1.0), k)       # from what the captured arm does, not from a hanging one

_hold_kit = human.hold_scanner
def _hold_scanner0(P, raise_=0.0, target=None, side=None):
    """the kit's hold with one kept grip (grips.json, as for the phones): fitted anew on every frame the thumb flipped between
    two answers 5 to 12 degrees apart, in every shot with an inspector (26 Dec 2026)"""
    with human.kept_grip(P, side or P.get('scanner_side', 'r'), 'scanner'): return _hold_kit(P, raise_, target, side)
SCAN_SWING = 40.0
AIM_NEAR = 0.35
def _scan_hold(P, sd, target, side):
    """the raised hold with the steady arm solver and the elbow hanging beside him, not up at shoulder height"""
    was = P.get('act'); P['act'] = was or 1; sw = act.SWIVEL; act.SWIVEL = sw[abs(sw) <= math.radians(SCAN_SWING) + 1e-6]
    try: _hold_scanner0(P, 1.0, target, side)
    finally:
        act.SWIVEL = sw
        if was is None: P.pop('act', None)

def hold_scanner(P, raise_=0.0, target=None, side=None):
    """a performed inspector carries the scanner in the arm as it swings and raises it from there (the kit's hold keeps
    it at the waist with the elbow out, also while walking)"""
    sd = side or P.get('scanner_side', 'r'); arms_en.pin(P, sd, max(0.0, raise_ - 0.6) / 0.4 if target is not None else 0.0)       # aimed at a phone: the hand stays
    if P.get('act') is None:
        if target is None: return _hold_scanner0(P, raise_, target, side)
        _hold_scanner0(P, 0.0, None, side)                      # on the way up: from hold to hold in one arc (solved anew each frame the elbow twitched twice, 2:41)
        act.blend_to(P, sd, lambda: _scan_hold(P, sd, target, side), max(raise_, 1e-4), kf=1.0); return
    import meet
    with human.kept_grip(P, sd, 'scanner'): meet.scanner_hang(P, sd)
    k = act.bell(raise_)
    if k <= 0.001: return
    if target is not None:       # held where the phone already is, the scanner had no direction to aim in and shook: then it points ahead and a little down
        sg = 1 if sd == 'l' else -1; C1 = human._torso(P, P['rest']['upperarm_' + sd]) + Vector((0.36, -sg * 0.12, -0.13)) * (P['leg'] / 0.9)
        v = human._to_body(P, point=Vector(target)) - C1; u = human._ss(min(1.0, v.length / AIM_NEAR))
        d = (v.normalized() * u + Vector((1.0, -sg * 0.1, -0.3)).normalized() * (1 - u)); target = human._body_mw(P) @ (C1 + d.normalized() * max(v.length, 0.3))
    act.blend_to(P, sd, lambda: _scan_hold(P, sd, target, side), k, kf=1.0)

def head_offset(P, pose, ts, xy, face):
    """how far the performed head stands from where the shots' phone rig and cameras expect it (over the spot, facing
    <face>), averaged over the seconds ts: a captured stand leans on one leg, up to 13 cm to the side"""
    e = np.zeros(2); y = 0.0
    for t in ts:
        pose(t); v = human.eye_world(P); e += (v.x, v.y); M = P['_M']; d = human._body_mw(P).to_3x3() @ (M['upperarm_l'].translation - M['upperarm_r'].translation)
        y += (math.atan2(d.y, d.x) - math.pi / 2 - face + math.pi) % (2 * math.pi) - math.pi
    P['en_yaw'] = y / len(ts)                                         # and how far the shoulders are turned from <face>
    e /= len(ts); x = P['rest']['head'].x + 0.09
    return float(xy[0] + math.cos(face) * x - e[0]), float(xy[1] + math.sin(face) * x - e[1])

def install():
    lf.walk = walk; human.look = look; human.hand_on = hand_on; human.hold_scanner = hold_scanner

# ---------------------------------------------------------------- from an old pose into a performed one, without a jump
def snap(P):
    """the figure as it stands now, however it was posed (IK, clips, holds): every bone in world space"""
    import bpy
    bpy.context.view_layer.update(); A = P['arm'].matrix_world.copy()
    return {b.name: A @ b.matrix for b in P['arm'].pose.bones}

def mix(P, S, k):
    """k of the way from the snapshot S to the performed pose the figure has now (0 = S, 1 = now); bone by bone, each in
    its parent, so limbs keep their length. Ends with everything on FK, as a performance is."""
    import bpy
    if k >= 0.999: return
    bpy.context.view_layer.update(); pb = P['arm'].pose.bones; A = P['arm'].matrix_world; iA = A.inverted(); M0, par = P['M0'], P['par']
    now = {b.name: b.matrix.copy() for b in pb}; old = {n: iA @ m for n, m in S.items()}; prev = {}
    Bs = act._bs(P)
    for b in P['order']:
        p = par[b]
        if p is None: prev[b] = now[b]; continue              # the rig's root bone belongs to nobody: a turn left on it would stay on every later frame
        top = par[p] is None; lo = old[b] if top else old[p].inverted() @ old[b]; ln = now[b] if top else now[p].inverted() @ now[b]
        l0, q0, _ = lo.decompose(); l1, q1, s1 = ln.decompose(); m = Matrix.LocRotScale(l0.lerp(l1, k), q0.slerp(q1, k), s1)
        rest = P['arm'].data.bones[p].matrix_local.inverted() @ P['arm'].data.bones[b].matrix_local
        if top: m = prev[p].inverted() @ m
        pb[b].matrix_basis = rest.inverted() @ m; prev[b] = prev[p] @ m
        if b in P['_M']: P['_M'][b] = Bs @ prev[b]
    bpy.context.view_layer.update()

def _not_behind(P, tg, t):
    """24 Dec 2026: a point right behind somebody flipped the head from one shoulder to the other in one frame (60 degrees
    at 4.73 s, when the woman beside her had walked past). Past 125 degrees the look comes back towards straight ahead,
    0 at 180, so both sides meet there. Nobody looks at what is straight behind them."""
    from mathutils import Vector
    import human
    p = Vector(tg(t) if callable(tg) else tg); W = human._body_mw(P); eye = human.eye(P)
    f = (P['_M']['head'] @ P['M0']['head'].inverted()).to_quaternion() @ Vector((1, 0, 0)); v = W.inverted() @ p - eye
    y0 = math.atan2(f.y, f.x); d = (math.atan2(v.y, v.x) - y0 + math.pi) % (2 * math.pi) - math.pi; a = abs(d); lim = math.radians(125)
    if a <= lim: return p
    u = (a - lim) / (math.pi - lim); y = y0 + math.copysign(lim * (1 - u * u * (3 - 2 * u)), d); r = math.hypot(v.x, v.y)
    return W @ (eye + Vector((r * math.cos(y), r * math.sin(y), v.z)))

def gaze(P, t, keys, head=0.8):
    """[(film second, world point | f(t) | None = where the body goes)]: eyes first, the head after"""
    act.Gaze([(k[0], None if k[1] is None else (lambda s, g=k[1]: _not_behind(P, g, t))) for k in keys], head=head).pose(P, t)
