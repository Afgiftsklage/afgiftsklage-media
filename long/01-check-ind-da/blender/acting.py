"""acting.py: the film's people move with real motion capture (pipeline3d/humans/ACT.md, 23 Dec 2026).

The shots say where a person is at second t (pose_pawn / stand / walk / human.sit) and the old kit blends between posed
states there. This file keeps every shot as it is and changes what the bodies do:

1. the first time a render id is posed, its frames are run through once with nothing posed: that gives every person's
   track (place, heading, seated or not, carried along by a vehicle or not);
2. each track becomes ONE performance for the whole shot: waiting.stand / waiting.sit for somebody who stays put,
   travel.go / travel.run for each walk, arriving on the same spot at the same second, joined with cross-fades;
3. pose_pawn & co. then put that performance on the figure at second t. Every frame can be posed on its own (a render
   split over machines or restarted gives the same picture).

Kept on the old poses: whoever the camera looks out of (pov: her hand and phone are framed to the pixel), sitting down
and getting up inside a shot, and anything this file cannot fit (it says so: ACT lines in the log). DA_ACT=0 = all old.
"""
import copy, math, os, zlib
import bpy
from mathutils import Vector

ON = os.environ.get('DA_ACT', '1') == '1'
act = travel = waiting = meet = human = _SIT_OWN = None
HZ = 15.0                    # track samples a second
TRY = os.environ.get('DA_ACT_TRY') == '1'
LOW = 0.84                   # hips lower than this share of standing height on a walk = plan it again
PAD = 0.3                    # seconds a performance lasts beyond the shot (motion blur reads a little outside it)
REC = None                   # while a shot is run through: {figure name: [sample]}
SCORE = {}                   # render id -> {figure name: Part}
NOW = [0.0]; RID = [None]; CAR = [0.0]      # CAR: how far the vehicle outside has rolled this frame
FIGS = {}
OLD = set((os.environ.get('DA_ACT_OLD') or '').split(',')) - {''}      # figure names or rid:name kept on the old poses

def install(human_module):
    """human.pose / clip / sit / look go through this file (the performances themselves never call them)"""
    global act, travel, waiting, meet, human, ON, _SIT_OWN
    if not ON: return
    human = human_module
    try: import act as a_, travel as t_, waiting as w_, meet as m_
    except ImportError as e: ON = False; print('ACT off:', e); return
    act, travel, waiting, meet = a_, t_, w_, m_; _SIT_OWN = w_._sit_own; _soft_lift()
    if os.environ.get('DA_TURN', '1') != '0': import armblend; armblend.install(act)      # no arm that whips round on its way to a reader
    pose0, clip0, sit0, look0 = human.pose, human.clip, human.sit, human.look
    for n in ('clip_arm', 'hands_on', 'hand_on', 'tap_card', 'hold_card', 'hold_phone', 'hold_scanner', 'read_scanner', 'phone_ear'):
        f = getattr(human, n, None)                    # the run-through poses nothing
        if f is not None: setattr(human, n, (lambda *a, _f=f, **kw: _f(*a, **kw) if REC is None else 0.0))
    def pose(P, loc, face=0.0, t=0.0, *a, **kw):
        if not take(P, loc, face, 'on', ground=kw.get('ground')): pose0(P, loc, face, t, *a, **kw)
    def clip(P, loc, face, t, *a, **kw):
        if not take(P, loc, face, 'on'): clip0(P, loc, face, t, *a, **kw)
    def sit(P, seat, face=0.0, t=0.0, floor_z=0.0, k=1.0, *a, **kw):
        if not take(P, seat, face, 'sit', floor_z, k): sit0(P, seat, face, t, floor_z, k, *a, **kw)
    def look(P, pitch=0.0, yaw=0.0):
        if REC is not None: return
        if P.get('act') is None: return look0(P, pitch, yaw)
        glance(P, pitch, yaw)
    human.pose, human.clip, human.sit, human.look = pose, clip, sit, look

def _soft_lift():
    """up a step a foot whose toes already stand under the next edge was lifted clear of it at once (hook, 1.20 s: 9 cm in one
    frame): it speeds up over a few frames instead, 18 mm a frame faster each frame of 30 a second"""
    up0 = travel.Walk._up_swing
    if getattr(up0, 'soft', False): return
    def up(self, s, g0, g1):
        up0(self, s, g0, g1); a = self.ank[s]; f = 30.0 / act.FPS; step = 0.0
        for i in range(max(1, g0), g1): step = min(step + 0.018 * f * f, 0.09 * f); a[i, 2] = min(a[i, 2], a[i - 1, 2] + step)
    up.soft = True; travel.Walk._up_swing = up
    clear0 = travel.Walk._clear
    def clear(self):
        """and down a step: a foot let down 18 cm in one frame (tri10.bus, 325.80 s) starts down a few frames earlier"""
        import numpy as np
        clear0(self); f = 30.0 / act.FPS
        for s in ('l', 'r'):
            a = self.ank[s]; on = np.zeros(self.n, bool)
            for c in self.prints[s]: on[int(c[0] * act.FPS + .5):int(c[1] * act.FPS + .5)] = True
            for g0, g1 in act._runs(~on):
                if g0 < 1 or g1 >= self.n or a[g0 - 1, 2] - a[g1, 2] < 0.10 or max(a[i - 1, 2] - a[i, 2] for i in range(g0, g1 + 1)) < 0.12 * f: continue
                step = 0.03 * f
                for i in range(g1, g0, -1): a[i - 1, 2] = min(a[i - 1, 2], a[i, 2] + step); step = min(step + 0.03 * f * f, 0.10 * f)
    travel.Walk._clear = clear

def name(P): return P['root'].name

# ---------------------------------------------------------------- 1. the run-through
def note(P, loc, face, kind, floor=0.0, k=1.0, ground=None):
    P['root'].location = loc; P['root'].rotation_euler = (0, 0, face); P['root'].scale = (1, 1, 1)
    FIGS[name(P)] = P; REC['now'][name(P)] = [Vector(loc), float(face), kind, float(floor), float(k)]
    if getattr(ground, 'door', None): REC['door'].setdefault(name(P), ground.door)

PLAIN = set()       # figures who keep the old, calm pose in THIS frame: a look out of their eyes inside a shot they otherwise perform in (caseD)
def mark_pov(P):
    """this figure keeps its old poses in this shot: the camera looks out of its eyes, or the phone is at its ear (the
    captured body can't hold that yet: ACT.md)"""
    if REC is not None: REC['pov'].add(name(P))

def note_tap(P):
    """a card is at a reader now: whoever walks up to it has to be there"""
    REC['tap'].setdefault(name(P), []).append(NOW[0])

def record(rid, a, b, run):
    """run(t) poses render id rid at second t (nothing is really posed while REC is set)"""
    global REC
    REC = dict(now={}, pov=set(), tr={}, door={}, tap={}); n = max(2, int(math.ceil((b - a) * HZ)) + 1)
    try:
        for i in range(n):
            t = a + (b - a) * i / (n - 1); REC['now'] = {}; CAR[0] = 0.0; NOW[0] = t; run(t)
            for k, s in REC['now'].items(): REC['tr'].setdefault(k, []).append([t] + s + [CAR[0]])
        rec = REC
    finally: REC = None
    return rec

def begin(rid, a, b, run):
    """compile render id rid once"""
    if not ON or REC is not None or rid in SCORE: return
    import time
    t0 = time.time(); now = NOW[0]; rec = record(rid, a, b, run); NOW[0] = now; SCORE[rid] = out = {}; t1 = time.time(); why = {}
    if os.environ.get('DA_ACT_DUMP'):                                   # the tracks, to fit performances without building the film's sets
        import pickle; pickle.dump(dict(tr={k: [[s[0], tuple(s[1])] + list(s[2:]) for s in v] for k, v in rec['tr'].items()}, door=rec['door'], tap=rec['tap'], pov=rec['pov'], char={k: FIGS[k].get('char') for k in rec['tr']}, ph={k: 'ph' in FIGS[k] for k in rec['tr']}, par={k: FIGS[k]['root'].parent is not None for k in rec['tr']}), open(os.path.join(os.environ['DA_ACT_DUMP'], rid + '.pkl'), 'wb'))
    sat = {k: FIGS[k].get('seated') for k in rec['tr']}
    for k, tr in rec['tr'].items():
        P = FIGS[k]
        if k in rec['pov']: why[k] = 'pov'; continue
        if k in OLD or rid + ':' + k in OLD: why[k] = 'kept old'; continue
        if tr[0][0] - a > 0.2 or b - tr[-1][0] > 0.2: pass            # on screen for a part of the shot only: fine
        try: out[k] = part(P, rid, tr, rec['door'].get(k), rec['tap'].get(k, ()))
        except Exception as e: why[k] = '%s: %s' % (type(e).__name__, str(e)[:90])
    for k, v in sat.items():                                             # fitting a performance poses the figure and clears its flag: the shots would take a sitter for somebody who stands, or skip them
        if v is None: FIGS[k].pop('seated', None)
        else: FIGS[k]['seated'] = v
    print('ACT', rid, 'frames %.1f s, performances %.1f s' % (t1 - t0, time.time() - t1), {k: v.say for k, v in out.items()}, 'OLD', why, flush=True)

# ---------------------------------------------------------------- 2. a track becomes a performance
SIT_AS = {('won4', 'ex_in'): 'cmp4', ('won4', 'ex_in.002'): 'cmp4', ('why3', 'ex_in.002'): 'cmp4', ('caseD', 'ex_in.001'): 'tips4', ('slow3', 'ex_in.001'): 'tips4'}      # sits as in that shot (with their own seed a hand found no lap: it hovered beside the thigh)
def seed_of(rid, k): rid = SIT_AS.get((rid, k), rid); return zlib.crc32((rid.split('.')[0] + k).encode()) % 9973

def _arm_bones(P):
    pb = P['arm'].pose.bones
    return [pb[b + '_r'] for b in ('clavicle', 'upperarm', 'lowerarm', 'hand')] + list(pb['hand_r'].children_recursive)

def _keep_arm(P):
    """the arm as the performance left it. A shot can lay several holds on it in one frame (people.pose_pawn takes the last
    frame's hold, then pose_arm this one's); each starts from here, or the frame would depend on the one before it"""
    P['_held'] = None; P['_held_look'] = False; M = P['_M']; pb = P['arm'].pose.bones
    P['_free_head'] = [(b, M[b].copy(), pb[b].matrix_basis.copy(), pb[b].rotation_mode) for b in ('neck_01', 'head')]
    if 'ph' not in P: return
    c = P['arm'].pose.bones
    P['_free'] = ([(b, b.matrix_basis.copy(), b.rotation_mode) for b in _arm_bones(P)], {k: v.copy() for k, v in P['_M'].items() if k.endswith('_r')},
                  [(k, k.influence) for k in (c['lowerarm_r'].constraints['IK'], c['hand_r'].constraints['Copy Rotation'])])

def free_arm(P):
    if P.get('_free') is None: return
    for b, m, r in P['_free'][0]: b.rotation_mode = r; b.matrix_basis = m
    for k, v in P['_free'][1].items(): P['_M'][k] = v.copy()
    for c, i in P['_free'][2]: c.influence = i

def free_head(P):
    """neck and head as the performance left them, before any look of this frame"""
    pb = P['arm'].pose.bones
    for b, m, q, r in P.get('_free_head') or (): pb[b].rotation_mode = r; pb[b].matrix_basis = q; P['_M'][b] = m.copy()

class body_head:
    """with body_head(P): a phone is held where the body's own head reads it. A hold that is worked out a second time in the
    frame (pose_pawn takes the last frame's, pose_arm this one's) found her head already bent to the screen and came out 6 cm
    lower: her hand fell in the first frame of every phone move (6:55, 23 Dec)"""
    def __init__(self, P): self.P = P
    def __enter__(self):
        M = self.P['_M']; self.now = M['head']; k = self.P.get('_free_head')
        if k: M['head'] = k[1][1].copy()
    def __exit__(self, *a): self.P['_M']['head'] = self.now

class Part:
    """one figure in one shot: .pose(P, t, loc) at shot second t"""
    def __init__(self, perf, t0, base, say, wait=None, gaze=None, seat=False): self.perf, self.t0, self.base, self.say, self.wait, self.gaze, self.seat = perf, t0, base, say, wait, gaze, seat; self.pace = self.late = self.miss = self.stray = self.back = 0.0
    def pose(self, P, t):
        u = t - self.t0; b = self.base(t)
        if self.wait is not None:
            self.wait.base = b; self.wait.pose(P, u)
            if self.seat: P['seated'] = 1.0        # human.sit leaves it so, act.apply clears it: people.pose_pawn and the shots read it to know who sits
        else:
            self.perf.pose(P, u, base=b, eyes=self.gaze is None)
            if self.gaze is not None: self.gaze.pose(P, u)
        _keep_arm(P)

def _interp(ts, xs):
    import numpy as np
    return lambda t: float(np.interp(t, ts, xs))

def _simplify(pts, tol=0.06):
    """the few points that keep the path within tol metres (Douglas-Peucker)"""
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; d = b - a; L = d.length; best = (0.0, 0)
    for i in range(1, len(pts) - 1):
        p = pts[i] - a; e = abs(p.x * d.y - p.y * d.x) / L if L > 1e-6 else p.length
        if e > best[0]: best = (e, i)
    if best[0] <= tol: return [a, b]
    return _simplify(pts[:best[1] + 1], tol)[:-1] + _simplify(pts[best[1]:], tol)

def _thin(pts, leg):
    """travel.plan needs room between corners: points with a shorter leg on either side go, the least important first"""
    pts = list(pts)
    while len(pts) > 2:
        c = []
        for i in range(1, len(pts) - 1):
            a, b, p = pts[i - 1], pts[i + 1], pts[i]
            if min((p - a).length, (b - p).length) < leg: d = b - a; c.append((abs((p - a).x * d.y - (p - a).y * d.x) / max(d.length, 1e-6), i))
        if not c: break
        pts.pop(min(c)[1])
    return pts

def _one(pts):
    """one soft bend: only the corner furthest from the straight line (two bends after each other can be joined badly: _back)"""
    if len(pts) < 4: return pts
    a, b = pts[0], pts[-1]; d = (b - a).normalized()
    return [a, max(pts[1:-1], key=lambda p: abs((p - a).x * d.y - (p - a).y * d.x)), b]

def dip(W, ground, t1=None):
    """how low the hips go on a walk, over the ground below them, as a share of their own standing height (1 = never lower)"""
    import numpy as np
    n = len(W.pel) if t1 is None else max(2, int(t1 * act.FPS)); q = W.pel[:n]
    z = q[:, 2] - (np.array([ground(x, y) for x, y in q[:, :2]]) if ground is not None else 0.0)
    if ground is not None: z = np.maximum(z, act.smooth(z[:, None], 18.0)[:, 0])                # the ground jumps under them at the edge of a step, the hips do not
    return float(z.min() / np.percentile(z, 85))

def _stray(W, t0, T, xy, t1):
    """how far (metres) the hips leave the way the shot goes: a cut corner can lead through a pole or a seat"""
    import numpy as np
    i = np.arange(max(0, int((T[0] - t0) * act.FPS)), min(len(W.pel), int((t1 - t0) * act.FPS)), 5)
    if not len(i): return 0.0
    q = W.pel[i, :2]; A, B = xy[:-1], xy[1:]; D = B - A; u = np.clip(((q[:, None] - A) * D).sum(2) / np.maximum((D * D).sum(1), 1e-9), 0, 1)
    return float(np.linalg.norm(q[:, None] - (A + u[..., None] * D), axis=2).min(1).max())

def _back(W, t0, t, t1):
    """how far (metres) the hips turn round and go back within 0.4 s: a plan with corners close together can join two
    pieces of the walk half a metre too far back (tri6.bus 214.7: a man who had gone past slid back into the picture)"""
    import numpy as np
    k = int(0.4 * act.FPS); q = W.pel[max(0, int((t - t0) * act.FPS)):max(0, int((t1 - t0) * act.FPS)), :2]
    if len(q) < 2 * k + 1: return 0.0
    a, b = q[k:-k] - q[:-2 * k], q[2 * k:] - q[k:-k]; lb = np.linalg.norm(b, axis=1)
    return float(np.minimum(np.linalg.norm(a, axis=1), np.where(lb > 0.05, -(a * b).sum(1) / np.maximum(lb, 1e-6), 0.0)).max(initial=0.0))

def _leaves(m, L):
    """the second the hips really leave the spot (a walk can begin with a shift of weight or a turn on the spot)"""
    import numpy as np
    q = m.pos['pelvis'][:, :2] * L; near = np.linalg.norm(q - q[0], axis=1) < 0.14; far = np.flatnonzero(~near)
    return max(0.05, (int(far[0]) if len(far) else 0) / act.FPS - 0.35)

def _miss(W, t0, there):
    """how far (metres) the hips are from the places the shot sends them to, at the seconds they should stand (or sit) there"""
    out = 0.0
    for t, p in there:
        i = int(round((t - t0) * act.FPS))
        if 0 <= i < len(W.pel): out = max(out, math.hypot(W.pel[i, 0] - p[0], W.pel[i, 1] - p[1]))
    return out

def part(P, rid, tr, door=None, taps=()):
    """the performance for a track. A walk that has to sink to its knees to reach the feet the plan gave it (a step in
    the wrong place, a stop too close to a corner), rushes, misses its place or slides back is planned again: without the
    step, with other takes, with one bend"""
    best = None
    for q, zoned, leg in ((0, True, 0.6), (0, False, 0.75), (1, False, 0.9), (2, False, 1.4), (3, True, 1.4), (5, False, 0.9), (6, True, 0.9), (4, False, 2.2)):
        try: pt = _part(P, rid, tr, door, zoned, q, leg, taps)
        except (ValueError, IndexError) as e:
            if q == 0 and best is None and zoned: raise
            continue
        if pt.wait is not None: return pt
        d = dip(pt.perf, pt.perf.ground, getattr(pt.perf, 't_seat', None))
        sc = min(d, LOW) - 0.25 * max(0.0, pt.pace - 1.6) - 0.04 * max(0.0, pt.late - 0.5) - max(0.0, pt.miss - 0.12) - max(0.0, pt.stray - 0.25) - max(0.0, pt.back - 0.12)                 # a rushed walk (long lunging steps to make up for a corner) is no better than a low one
        if TRY: print('TRY', rid, name(P), q, zoned, leg, 'low %.2f pace %.2f late %.1f miss %.2f stray %.2f back %.2f' % (d, pt.pace, pt.late, pt.miss, pt.stray, pt.back), pt.say)
        if best is None or sc > best[0] + 1e-6: best = (sc, pt, d)
        if d >= LOW and pt.pace <= 1.6 and pt.late < 1.0 and pt.miss < 0.15 and pt.stray < 0.3 and pt.back < 0.15: break
    best[1].say += ' low %.2f pace %.2f late %.1f miss %.2f stray %.2f back %.2f' % (best[2], best[1].pace, best[1].late, best[1].miss, best[1].stray, best[1].back)
    if best[2] < 0.7: raise ValueError('no walk that stays on its feet (%.2f)' % best[2])
    return best[1]

def _part(P, rid, tr, door, zoned, again, leg, taps):
    import numpy as np
    k = name(P); sd = seed_of(rid, k) + 37 * again; T = np.array([s[0] for s in tr]); car = np.array([s[6] for s in tr])
    kinds = [s[3] for s in tr]; a, b = T[0], T[-1]; dur = b - a + 2 * PAD; t0 = a - PAD
    face = np.unwrap([s[2] for s in tr]); xy = np.array([[s[1].x, s[1].y] for s in tr]); z = np.array([s[1].z for s in tr])
    sit = None
    if 'sit' in kinds and 'on' in kinds:                             # comes to the seat and sits down
        n = kinds.index('sit')
        if 'on' in kinds[n:] or tr[-1][5] < 0.999: raise ValueError('gets up, or is still sitting down when the shot ends')
        k_sit = next(i for i in range(n, len(tr)) if tr[i][5] > 0.9); fl = tr[-1][4]
        sit = (Vector((tr[-1][1].x, tr[-1][1].y, tr[-1][1].z - fl)), float(face[-1]), float(T[k_sit]), fl)
        T, xy, z, face, car, tr = T[:n], xy[:n], z[:n], face[:n], car[:n], tr[:n]
    elif 'sit' in kinds:
        if any(s[5] < 0.999 for s in tr): raise ValueError('gets up in the shot')
        if np.ptp(xy, axis=0).max() > 0.02: raise ValueError('the seat moves')
        fl = tr[0][4]; seat = Vector((xy[0][0], xy[0][1], z[0] - fl)); near = P['root'].parent
        w = _sit(P, seat, float(face[0]), dur, 'calm', seed=sd, sway=waiting.Sway(dur + 1.0, seed=zlib.crc32(rid.encode()) % 97, amount=0.5) if near is not None else None,
                        look={'window': _rel(seat, face[0], 2.0, 3.0 if seat.y > 0 else -3.0, 1.3)}, style=[None, 'apart', None, None if P['root'].name == 'in_you' else 'crossed'][sd % 4])      # (crossed, her short legs pulled her hips 16 cm down into the cushion)
        _local_looks(P, w); _free_hand(P, w); return Part(w.perf, t0, lambda t: (0.0, 0.0, fl), 'sit', wait=w, seat=True)
    # carried along by a vehicle from (or until) one moment: the moment that leaves the least walking of their own
    off = np.zeros(len(T)); own = lambda o: float(np.hypot(np.diff(xy[:, 0] - o), np.diff(xy[:, 1])).sum())
    if np.ptp(car) > 0.05:
        n = np.arange(len(T)); rides = [np.where(n >= j, car - car[j], 0.0) for j in n] + [np.where(n <= j, car - car[j], 0.0) for j in n]
        best = min(rides, key=own); off = best if own(best) < own(off) - 0.1 else off
    xy = xy.copy(); xy[:, 0] -= off; cx = _interp(T, off)
    v = np.zeros(len(T)); v[1:-1] = np.linalg.norm(xy[2:] - xy[:-2], axis=1) / (T[2:] - T[:-2])
    if len(T) > 1: v[0] = np.linalg.norm(xy[1] - xy[0]) / (T[1] - T[0]); v[-1] = np.linalg.norm(xy[-1] - xy[-2]) / (T[-1] - T[-2])
    on = v > 0.15; seg = []
    for i in range(len(T)):
        if on[i]:
            if seg and T[i] - T[seg[-1][1]] < 0.55: seg[-1][1] = i
            else: seg.append([i, i])
    path = lambda i, j: float(np.linalg.norm(np.diff(xy[i:j + 1], axis=0), axis=1).sum())
    seg = [s for s in ([max(0, i - 1), min(len(T) - 1, j + 1)] for i, j in seg) if path(*s) > 0.2]
    # the door they go through, if any: steps under the feet
    ground = None; z0 = float(np.median(z))
    if door is not None: ground, z0 = _door(xy, door)
    elif np.ptp(z) > 0.05: raise ValueError('the floor changes height (%.2f m) outside a known door' % np.ptp(z))
    base = lambda t: (cx(t), 0.0, z0)
    if not seg:
        w = waiting.stand(P, tuple(np.median(xy, axis=0)), float(np.median(face)), dur, ['calm', 'watch', 'bored', 'calm'][sd % 4], seed=sd, first_act=(0.5, 3.0)); _local_looks(P, w, (lambda u: cx(u + t0)) if np.ptp(off) > 0.05 else None); _free_hand(P, w)
        return Part(w.perf, t0, base, 'wait', wait=w)
    if door is not None and ground is not None and len(seg) == 1 and path(*seg[0]) / max(T[seg[0][1]] - T[seg[0][0]], 0.1) > 1.9:
        return _run_aboard(P, k, sd, T, xy, face, seg[0], door, ground, base, t0, b)
    L = travel._leg(P); M = None; tm = t0; pace = late = 0.0; there = []; done = turned_ = t0; says = []               # M: the motion so far, its frame 0 at shot second t0
    for n_, (i, j) in enumerate(seg):
        first, last = n_ == 0, n_ == len(seg) - 1
        moving_in = first and i == 0; moving_out = last and sit is None and j == len(T) - 1 and v[-1] > 0.4
        ts, te = T[i], T[j]; ln = path(i, j); vm = ln / max(te - ts, 0.1); run = vm > 2.1
        pts = _simplify([Vector((x, y)) for x, y in xy[i:j + 1]], 0.12 if run or (last and sit is not None) else 0.06)
        if not run: pts = _one(_thin(pts, leg)) if again >= 5 else _thin(pts, leg)
        if moving_out: d = (pts[-1] - pts[-2]).normalized(); pts[-1] = pts[-1] + d * (vm * (PAD + 0.6))
        if moving_in: d = (pts[1] - pts[0]).normalized(); pts[0] = pts[0] - d * (vm * (PAD + 0.1))
        pre = (ts - t0) if first else 0.8
        post = (b + PAD - te) if last else T[seg[n_ + 1][0]] - te + 1.0
        wait_pre = first and not moving_in and pre > 2.2; wait_post = last and sit is None and not moving_out and post > 2.2
        j2 = min(len(T) - 1, j + int(0.6 * HZ)); fe = float(face[j2] if j2 > j else face[j]); dl = math.atan2(*(pts[-1] - pts[-2])[::-1])
        if not first: turned = float(M.heading()[min(M.n - 1, max(0, int((ts - 0.2 - tm) * act.FPS)))])      # the way they really stand: the join lays the new walk on it, heading and all
        kw = dict(face_end=None if moving_out else fe, face_start=None if moving_in else float(face[max(0, i - 1)]) if first else turned,
                  t_go=None if moving_in else (1.0 if wait_pre else max(0.15, pre)), stop=not moving_out, seed=sd + n_, after=1.2 if wait_post else max(0.2, post))
        want = te - ts + (PAD + 0.6 if moving_out else 0.0) + (PAD + 0.1 if moving_in else 0.0); sp = vm * (1.0 if moving_in or moving_out else 1.12); best = None
        hs = [ground(x, y) for x, y in xy[i:j + 1]] if ground is not None else [0.0]; zones = ground.zones if zoned and max(hs) - min(hs) > 0.1 else ()      # this walk goes over the step
        if last and sit is not None:                                 # the last walk goes to the seat: meet.walk_sit, on the seat when the shot says so
            want = sit[2] - ts; sp = 1.0; seat_ = Vector(sit[0][:2]); pts = pts[:1] + [p for p in pts[1:-1] if (p - seat_).length > 1.1] + pts[-1:]      # its own turn in front of the seat, not the track's
            way = np.vstack([xy[i:j + 1], [sit[0][:2]]]); best = None
            for out in ((1.0, 1.35, 1.6) if len(pts) > 2 else (1.0,)):   # travel cuts corners: a corner pushed out a little keeps them on the shot's way (round a pole)
                q_ = [pts[0]] + [p + (p - pts[0].lerp(pts[-1], 0.5)) * (out - 1.0) for p in pts[1:-1]]; sp = 1.0
                for _ in range(4):
                    S_ = meet.walk_sit(P, [tuple(p) for p in q_], sit[0], sit[1], seconds=b + PAD - ts + 3.0, t_go=0.3 if first else 0.8, go=dict(speed=sp, seed=sd + n_, face_start=kw['face_start']))
                    lv = _leaves(S_.m, L); got = S_.t_sit - lv
                    if abs(got - want) < 0.12 or sp >= 1.35: break
                    sp = min(1.35, max(0.6, sp * got / want))
                e = _stray(S_, ts - lv, np.array([ts]), way, ts + got) + 0.15 * max(0.0, lv - 1.5) + 0.1 * abs(got - want)
                if TRY: print('   SIT', out, [tuple(round(c, 2) for c in p) for p in q_], 'sp %.2f leaves %.2f takes %.2f (%.2f) cost %.2f' % (sp, lv, got, want, e))
                if best is None or e < best[0]: best = (e, S_, lv, got)
            e, S_, lv, got = best
            f = min(1.15, max(0.85, got / want)); m = S_.m.speed(f); m.info = {}; ta = ts - lv / f; ta = ta if first else max(ta, min(turned_, done + 0.6) - 0.45 / f); tsit = ta + S_.t_sit / f
            says.append('walks %.1f m and sits at %.2f (track %.2f)' % (ln, tsit, sit[2]))
            if first: M, tm = m, ta
            else: M, tm = _join(M, tm, m, ta, ta + 0.45 / f, {}, (ts, tsit - 1.6))      # while the new walk still stands as it was planned to: the join turns it by any difference, and the whole way with it
            break
        for _ in range(7):                                          # the pace that arrives in the time the voice gives
            if run: kr = {q: v_ for q, v_ in kw.items()}; m = travel.run_plan(L, [tuple(p) for p in pts], speed=sp, **kr)
            else: m = travel.plan(L, [tuple(p) for p in pts], speed=sp, zones=zones, person=k, **kw)
            got = m.marks['arrive'] - m.marks.get('go', 0.0); e = abs(math.log(got / want))
            if best is None or e < best[0]: best = (e, m, got, sp)
            if e < 0.03: break
            if zones and got > want * 1.25: zones = (); continue        # a planned step wants a stop in front of it, which the voice has no time for: straight on, the feet still find the height
            sp, was = min(4.2 if run else 1.65, max(1.5 if run else 0.45, sp * got / want)), sp
            if sp == was: break
        e, m, got, sp = best; f = min(1.3, max(0.8, got / want)); f = f if run else min(f, max(1.0, 1.75 / sp))
        if not run: pace = max(pace, sp * f)
        if abs(f - 1) > 0.01: mk = dict(m.marks); inf = getattr(m, 'info', {}); m = m.speed(f); m.info = inf
        ta = te + (PAD + 0.6 if moving_out else 0.0) - m.marks['arrive']          # this walk's frame 0 at that shot second: it arrives on time
        if last and not moving_in and not any(q > te - 0.5 for q in taps): ta = max(ta, ts - m.marks['go'])      # nothing waits for them there (no card tap): they set off on time instead and take the time a person takes
        info = getattr(m, 'info', {}); says.append('%s %.1f m %.2f m/s%s' % ('run' if run else 'walk', ln, ln / want, '' if abs(got / f - want) < 0.12 else ' (%.1f s for %.1f)' % (got / f, want)))
        if not first: ta = max(ta, min(turned_, done + 0.6) - 0.45 * m.marks['go'] / 0.8)      # not before they have arrived from the walk before
        done = ta + m.marks['arrive']; turned_ = ta + max(m.marks['arrive'], m.marks.get('turned', 0.0)); late = max(late, done - te); there.append((done + 0.3, tuple(pts[-1])))
        if TRY: print('   SEG', n_, [tuple(round(c, 2) for c in p) for p in pts], 'face', kw['face_start'], kw['face_end'], 'go %.2f arrive %.2f want %.2f-%.2f' % (ta + m.marks['go'], done, ts, te), {q: round(float(x), 2) for q, x in m.marks.items() if isinstance(x, (int, float))})
        if first:
            if wait_pre:
                w = waiting.stand(P, tuple(xy[max(0, i - 1)]), float(face[max(0, i - 1)]), pre + 1.5, 'watch', seed=sd, first_act=(0.5, 3.0))
                M, tm = _join(w.m, t0, m, ta, ta + m.marks['go'] - 0.45, info)
            else: M, tm = m, ta
        else: M, tm = _join(M, tm, m, ta, ta + 0.45 * m.marks['go'] / 0.8, info, None if moving_out else (ta + m.marks['go'], done))
        if wait_post:
            w = waiting.stand(P, tuple(xy[-1]), fe, post + 1.5, 'calm', seed=sd + 1, first_act=(0.8, 4.0)); at = max(te, done); M, tm = _join(M, tm, w.m, at + 0.2, at + 0.75, info) if at < b else (M, tm)      # not before they have really arrived: a walk that sets off on time and takes longer than the shot's was swallowed whole (the man at the reader, 2:20)
        M.info = info
    cls = travel.Run if any(s.startswith('run') for s in says) and ground is None else travel.Walk
    if sit is not None:
        W = meet.Sitter(P, M, ground=ground); W.lap_k = lambda u, a=tsit - tm: max(act.bell((u - a + 0.35) / 0.8), 1e-4 if u > a - 1.6 else 0.0)
        W.t_seat = tsit - tm - 1.2; pt = Part(W, tm, base, ' + '.join(says), gaze=act.Gaze([(0.0, None)])); pt.pace, pt.late, pt.miss = pace, late, _miss(W, tm, there + [(tsit + 1.0, tuple(sit[0][:2]))]); pt.stray = _stray(W, tm, T, np.vstack([xy, [sit[0][:2]]]), tsit); pt.back = _back(W, tm, T[0], tsit - 1.6); return pt
    M.info = dict(getattr(M, 'info', {}) or {}); W = cls(P, M, ground=ground) if cls is travel.Walk else cls(P, M)
    t0w = tm; gz = act.Gaze([(0.0, None)])
    pt = Part(W, t0w, base, ' + '.join(says) + (' door' if ground is not None else ''), gaze=gz); pt.pace, pt.late, pt.miss = pace, late, _miss(W, t0w, there if not moving_out else there[:-1]); pt.stray = _stray(W, t0w, T, xy, b); pt.back = _back(W, t0w, T[0], b); return pt

def _run_aboard(P, k, sd, T, xy, face, seg, door, ground, base, t0, b):
    """somebody runs along the bus and in through its door: a real run with the last metres bending round to the door
    (a runner can't take the track's square corner), slowing to a walk half a metre before the kerb and on up the step"""
    import numpy as np
    e, ins = Vector(door[0][:2]), Vector(door[1][:2]); n = (ins - e).normalized(); s0 = Vector(xy[seg[0]]); i, j = seg
    al = Vector((-n.y, n.x)); al = al if (e - s0).dot(al) > 0 else -al; R_ = 0.85                         # along the side of the bus, in the track's own lane
    arc = [e - al * R_ + al * (R_ * math.sin(q)) - n * (R_ * math.cos(q)) for q in (0.0, math.pi / 6, math.pi / 3)] + [e]
    q = np.array([(Vector(p) - e).dot(n) for p in xy]); near = np.array([(Vector(p) - e).length for p in xy]); tk = float(T[int(np.argmin(near))]) + 0.5      # where the run alone would stand still: he is over the kerb half a second before
    moving = i == 0; pts = [s0] + [p for p in arc if (p - s0).dot(al) > 0.5]; ln = sum((y - x).length for x, y in zip(pts, pts[1:])); v = ln / (tk - T[i])
    want = tk - T[i]
    if moving: d = (pts[1] - pts[0]).normalized(); pts[0] = pts[0] - d * (v * (PAD + 0.1)); want += PAD + 0.1
    L = travel._leg(P); best = None; sp = min(4.2, max(2.2, v * 1.15))
    for _ in range(6):
        m = travel.run_plan(L, [tuple(p) for p in pts], face_end=math.atan2(n.y, n.x), t_go=None if moving else 0.4, speed=sp, seed=sd, after=0.6)
        got = m.marks['arrive'] - m.marks.get('go', 0.0); er = abs(math.log(got / want))
        if best is None or er < best[0]: best = (er, m, got)
        if er < 0.02: break
        sp = min(4.4, max(1.8, sp * got / want))
    er, m, got = best; f = min(1.25, max(0.85, got / want)); inf = m.info; m = m.speed(f); m.info = inf; ta = tk - m.marks['arrive']
    end = Vector(xy[-1]) if q[-1] > 0.5 else ins
    v_ = travel.speed_of(m, 6.0) * L; fr = int(np.argmax(v_)); fr += int(np.argmax(v_[fr:] < 1.45)); c = Vector(m.pos['pelvis'][fr][:2]) * L; sj = fr / act.FPS
    w = travel.plan(L, [tuple(c), tuple(e), tuple(end)], face_end=float(face[-1]), t_go=None, speed=1.4, seed=sd + 1, after=max(0.3, b + PAD - tk), person=k)      # no foot plan for the step: it wants a stop first
    M, tm = _join(m, ta, w, ta + sj - 0.3, ta + sj, inf); M.info = dict(inf)
    say = 'run %.1f m %.2f m/s, walks from %.2f, aboard %.2f' % (ln, ln / (tk - T[i]), ta + sj, ta + sj - 0.3 + w.marks['arrive'])
    return Part(travel.Run(P, M, ground=ground), tm, base, say, gaze=act.Gaze([(0.0, None)]))

REST = {'ex_in': 0.0, 'in_you': 0.02, 'in_sit': 0.0}      # how far (m) the hips go back until they are at the backrest
SINK = {'in_you': 0.025}                    # and down into the cushion (m)
BACK = (12.0, 13.5, 15.0)                   # how far (degrees) a sitter's back leans to it, hips to neck in the motion; as posed about 7 less
def _sit_back(m, P, face, *a, **kw):
    """on our seats (24 Dec, the PC's test pictures): the captured sitter leans 13-24 degrees back, over the top of a
    backrest that ends at the ribs, with air behind the waist. The whole trunk comes up from the hips to a normal lean (the head keeps
    where it looks); the hips themselves are put further back by _sit"""
    import numpy as np
    want = BACK[int(copy.deepcopy(a[1]).integers(0, 3))]
    m = _SIT_OWN(m, P, face, a[0], a[1], 0.0, *a[3:], **kw); st, ln = getattr(m, 'steps', []), getattr(m, 'lean', 0.0)
    r = P['rest']; ch = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01'); hz = act.qinv(act.qyaw(m.heading()))
    v = sum(act.qrot(act.qmul(hz, m.q[p]), np.array(r[c] - r[p])) for p, c in zip(ch, ch[1:])); now = float(np.degrees(np.arctan2(-v[:, 0], v[:, 2])).mean())
    up = now - want
    trunk = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'] + ['%s_%s' % (q, s) for q in ('upperarm', 'lowerarm', 'hand', 'palm') for s in 'lr']
    if up > 0: m = m.add_turn(trunk, (0, 1, 0), up).add_turn(['neck_01'], (0, 1, 0), 0.5 * up)
    m.steps, m.lean = st, ln
    if TRY: print('   SIT BACK', P['root'].name, P.get('char'), 'leaned %.1f, now %.1f' % (now, min(now, want)))
    return m

def _sit(P, seat, face, *a, seed=0, **kw):
    """waiting.sit; a few of its cuts begin before the actor sits (seat_fit finds no seated stretch): then the next cut"""
    who = P['root'].name.split('.')[0]; own = _sit_back if who in REST else _SIT_OWN      # the bus seats only
    seat = Vector(seat) - Vector((math.cos(face), math.sin(face), 0.0)) * REST.get(who, 0.0) - Vector((0.0, 0.0, SINK.get(who, 0.0)))
    for q in range(5):
        try: waiting._sit_own = own; return waiting.sit(P, seat, face, *a, seed=seed + q * 101, **kw)
        except IndexError: pass
        finally: waiting._sit_own = _SIT_OWN
    raise ValueError('no seated take fits')

def _join(A, ta0, B, tb0, at, info, onto=None):
    """motion A (frame 0 at shot second ta0), then B (frame 0 at tb0) from shot second `at` on"""
    a = min(max(at - ta0, 0.1), A.seconds - 0.1); b = min(max(at - tb0, 0.1), B.seconds - 0.1)
    m = act.join2(A, B, ta=a, tb=b, blend=0.6)
    if onto and onto[1] > onto[0] + 0.3:                            # the join laid B on where A really stood: back to the place B was planned to end at, spread over its steps (seconds onto[0]..onto[1])
        mk = m.marks; m = m.steer(xy=B.pos['pelvis'][-1, :2], face=float(B.heading()[-1]), a=max(0.0, onto[0] - ta0), b=onto[1] - ta0); m.marks = mk
    m.info = info; return m, ta0

def _free_hand(P, w):
    """a figure with a phone or card in the right hand: only the left hand goes to a pocket, scratches and so on"""
    if 'ph' in P: w.arms = [a for a in w.arms if a[1] == 'l' and a[0] == 'pocket']; w.gest = [g for g in w.gest if g[1] == 'l' and g[0] == 'chin']

def _rel(p, face, fwd, left, z): c, s = math.cos(face), math.sin(face); return (p[0] + c * fwd - s * left, p[1] + s * fwd + c * left, z)

def _local_looks(P, w, ride=None):
    """waiting's look targets are world points; ours are in the vehicle's own space when the figure rides in one. ride(t) = how far
    (m, along x) a vehicle it is not parented to has carried it: what it looks at rides along (a rider's head turned 28 degrees in
    one frame as the metro carried her past the point, 21.23 s)"""
    par = P['root'].parent
    if w.look is None or (par is None and ride is None): return
    for i, key in enumerate(list(w.look.keys)):
        tg = key[1]
        if tg is None or callable(tg): continue
        if par is None: w.look.keys[i] = (key[0], (lambda t, p=Vector(tg): p + Vector((ride(t), 0.0, 0.0)))) + tuple(key[2:])
        else: w.look.keys[i] = (key[0], (lambda t, p=Vector(tg): par.matrix_world @ p)) + tuple(key[2:])

def _door(xy, door):
    """(floor heights over the base, base height) for a track through a vehicle door (people.door_ground's own numbers),
    with .zones like travel.stairs() so the walk puts its feet on the step instead of across its edge"""
    edge, ins, h1, h2 = door; e = Vector(edge[:2]); d = Vector(ins[:2]) - e; L = d.length
    q = lambda p: (Vector((p[0], p[1])) - e).dot(d) / (L * L)
    up = q(xy[-1]) > q(xy[0]); f0 = math.atan2(d.y, d.x); one = h2 - h1 < 0.02; n = 1 if one else 2
    def f(x, y): u = q((x, y)); return h2 if u >= 0.62 else (h1 if u >= 0.28 else 0.0)
    at = e + d * (0.28 if up or one else 0.62)
    f.zones = [dict(at=(at.x, at.y), face=f0 if up else f0 + math.pi, n=n, rise=(h2 / n) * (1 if up else -1), going=0.34 * L)]
    return f, float(edge[2])

# ---------------------------------------------------------------- 3. in the frame
def take(P, loc, face, kind, floor=0.0, k=1.0, ground=None):
    """called instead of the old pose: True when this file has dealt with it"""
    if not ON: return False
    if REC is not None: note(P, loc, face, kind, floor, k, ground); return True
    if name(P) in PLAIN: return False
    pt = SCORE.get(RID[0], {}).get(name(P))
    if pt is None: return False
    pt.pose(P, NOW[0]); return True

def driven(P): return ON and P.get('act') is not None

def gaze_to(P, point, k=1.0):
    """eyes on a world point, head and neck after them by k (on top of the captured head)"""
    if k <= 0.02: return
    p = Vector(point); act.Gaze([(-9.0, lambda t: p)]).pose(P, NOW[0], min(1.0, k))      # as a function: the newer kit reads a plain point in the space of the bus the figure rides in, and everybody aboard looked out of the window

def glance(P, pitch, yaw):
    """human.look() on a performing body: the same direction, as a place to look at"""
    a = math.hypot(pitch, yaw)
    if a < 0.02: return
    f = P['root'].rotation_euler.z + yaw; W = human._body_mw(P); e = W @ human.eye(P); par = P['root'].parent
    d = Vector((math.cos(f), math.sin(f), -math.tan(max(-1.2, min(1.2, pitch))))) * 2.0
    if par is not None: d = par.matrix_world.to_3x3() @ d
    gaze_to(P, e + d, min(1.0, a / 0.3))
