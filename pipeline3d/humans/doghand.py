"""pipeline3d/humans/doghand.py: a person and their small dog (22 Dec 2026, opt-in; needs act.py + dog.py).

Mads, 22 Dec 2026: "Make our humans act, walk, grab as naturally as possible ... sitting down, dogs". Three things a
passenger does with a dog, each ONE object that poses the person (captured motion, act.py), the dog (dog.py) and the
hands on the coat for any second t, in any frame order:

    import human, act, dog, doghand
    P = human.build('her', 'pax_f'); human.tune_poles(P); D = dog.build('dog', lead=True, lead_len=1.05)

    pk = doghand.Pickup(P, D, at=(0, 0), face=0.0)          # she stands at `at`, the dog stands across in front of her
    pk.pose(t)                                              # squats, lifts it (its legs dangle and tread), holds it against
                                                            # her on one forearm, strokes its neck (pk.dur seconds; pk.t_grab, pk.t_hold)
    lp = doghand.Lap(P, D, seat_point, face=0.0)            # seat_point as human.sit(): she sits, the dog lies across her lap
    lp.pose(t)                                              # one hand round it, the other strokes head -> back; the dog leans in; she looks up
                                                            # Lap(..., strokes=[(start s, seconds, from 0..1, to 0..1), ...], window=point)
    ld = doghand.Lead(P, D, start=(-3, 0), face=0.0)        # walks with the dog on the lead at her left, stops; the dog
    ld.pose(t)                                              # stops a moment later, looks round at her and sits
    doghand.Lead(P, D, face=0.0, perf=travel.go(P, [(-3, 0), (1.5, 0)], seed=3))   # the same on a walk of any length (travel.py)

Pieces a video thread can use by itself:
    doghand.palm_on(P, 'r', point, normal, along, curl=(14, 16, 10), spread=1.0)   # a palm lying in the coat (world point
                                                            # and normal from dog.contacts / dog.surface / dog.stroke_path)
    doghand.Track(P, perf)                                  # where a performance puts chest, head, wrists, thighs (tables)
    doghand.contact_check(P, D, 'r')                        # mm: palm gap over the skin, deepest finger (for tests)

Rules that keep it honest: the dog's chest point only leaves its standing place when the carry weight k > 0, and k only
rises once both palms have arrived (Pickup.t_grab); the carried dog's place is a table of the person's own chest path,
so it is a pure function of t; the hands are solved onto the POSED dog every frame (dog first, hands after).
Takes used (CMU, see ACT.md): 115_06 (squat and lift with both hands), 82_08 (standing), 114_05 (sitting),
83_37 + 16_33 (walk, stop). Short cuts of them are stored in motions/takes as dog_*.npz.
"""
import math
import numpy as np
import act, dog

R_ = math.radians
def _e(a, b, t): return dog.sstep5((t - a) / (b - a)) if b > a else (1.0 if t >= a else 0.0)
def _u(v): return dog.unit(np.asarray(v, float))

def take(name, make):
    """a stored cut (motions/takes/<name>.npz); made from the raw takes and saved the first time"""
    try: return act.load(name)
    except FileNotFoundError:
        m = make(); m.name = name; act.save(m, name); return act.load(name)

# ---------------------------------------------------------------- where a performance puts the body (tables)
class Track:
    """world positions of a few joints over a performance, sampled once (fps) so that anything that must be a pure,
    cheap function of time (the carried dog's path, where the dog looks) can read them: at('chest', t) etc.
    keys: pelvis chest head hand_l hand_r thigh_l thigh_r calf_l calf_r + 'heading' (rad)"""
    B = dict(pelvis='pelvis', chest='spine_03', head='head', hand_l='hand_l', hand_r='hand_r', thigh_l='thigh_l', thigh_r='thigh_r',
             calf_l='calf_l', calf_r='calf_r')
    def __init__(self, P, pf, fps=20.0, base=(0, 0, 0)):
        import bpy
        n = int(pf.seconds * fps) + 2; self.fps = fps; self.n = n; self.d = {k: np.zeros((n, 3)) for k in self.B}; self.d['heading'] = np.zeros(n)
        pb = P['arm'].pose.bones
        for i in range(n):
            t = min(i / fps, pf.seconds); pf.pose(P, t, base=base, eyes=False, hands=False); bpy.context.view_layer.update(); W = P['arm'].matrix_world
            for k, b in self.B.items(): self.d[k][i] = (W @ pb[b].matrix).translation
            self.d['heading'][i] = pf.sample(t)['head']
        self.d['head'] = self.d['head'] + np.array([0, 0, 0.09])              # about the eyes
    def at(self, key, t):
        x = min(max(t * self.fps, 0.0), self.n - 1.001); i = int(x); w = x - i; a = self.d[key]; return a[i] * (1 - w) + a[i + 1] * w
    def fwd(self, t): h = self.at('heading', t); return np.array([math.cos(h), math.sin(h), 0.0])
    def left(self, t): h = self.at('heading', t); return np.array([-math.sin(h), math.cos(h), 0.0])

def steady_hang(pf, sigma=5.0):
    """a Performance whose 'this arm simply hangs' weight (act.apply: fingers curled, palm to the thigh) is smoothed over
    time: read frame by frame it can go from 0 to 1 in three frames of a walk, and the fingers jump. Returns pf."""
    if getattr(pf, '_steady', False) or not hasattr(pf, 'm'): return pf
    d = pf.m.d; hg = {s: act.smooth((act.ss((-d['lowerarm_' + s][:, 2] - 0.72) / 0.16) * act.ss((-d['upperarm_' + s][:, 2] - 0.75) / 0.15))[:, None], sigma)[:, 0] for s in act.SIDES}
    raw = pf.sample
    def sample(t):
        fr = raw(t); x = min(max(t * act.FPS, 0.0), pf.n - 1.0); i = int(x); j = min(i + 1, pf.n - 1)
        fr['hang'] = {s: float(hg[s][i] * (1 - (x - i)) + hg[s][j] * (x - i)) for s in act.SIDES}; return fr
    pf.sample = sample; pf._steady = True; return pf

# ---------------------------------------------------------------- a palm in the coat
FUR = 0.003            # how far over the dog's skin a resting palm lies (the coat is ~11 mm deep: the hand sinks in)

def palm_on(P, side, point, normal, along, curl=(14, 16, 10), spread=1.0, thumb=0.5, spin=25.0, sink=0.0, wrap=0.0, on=None, elbow=(-0.35, 0.45, -0.45)):
    """<side> palm flat on a soft surface: point (world, on the surface), normal (world, out of the surface towards the
    hand), along = the way the fingers point (world; made flat to the surface). curl = degrees of the three finger joints
    (the little finger a bit more), spread 0..1 fans the fingers a little, thumb 0 = in, 1 = out; wrap adds curl towards
    the little finger (a hand round a small body). on = the posed dog (D): every finger then closes only until it lies
    on the coat (no finger in the body, none in the air). elbow = where the elbow is drawn to, from the shoulder (back, out,
    up in metres; a seated person with a dog on the lap: (-0.25, 0.12, -0.6), elbows by the ribs).
    Call after Performance.pose(); blend in with act.blend_to."""
    import human
    from mathutils import Vector
    sgn = 1 if side == 'l' else -1
    pb_ = human._to_body(P, point=Vector(tuple(point))); n = human._to_body(P, vec=Vector(tuple(normal))); a = human._to_body(P, vec=Vector(tuple(along)))
    r1 = human._frame(a, -n); L = human._knuckle_len(P, side); c = pb_ - n * sink
    w1 = c - r1 @ Vector((0.0, 0.70 * L, human.PALM_SKIN * L)); r1 = r1 @ human._palm_off(P, side)
    sh = P['_M']['upperarm_' + side].translation
    human._arm_to(P, side, w1, r1, Vector((sh.x + elbow[0], sh.y + sgn * elbow[1], sh.z + elbow[2])), free=(n, c, 2.4 * spin, 0.0, spin))
    fingers(P, side, curl, spread, thumb, wrap, on=on)

def _axis_d(ax, p):
    """distance from p to the polyline ax (n, 3)"""
    a, b = ax[:-1], ax[1:]; ab = b - a; t = np.clip(np.sum((p - a) * ab, axis=1) / np.maximum(np.sum(ab * ab, axis=1), 1e-12), 0, 1)
    return float(np.min(np.linalg.norm(p - (a + t[:, None] * ab), axis=1)))

def _near_bvh(D, centre, r=0.16):
    """the posed dog's skin near a point, as a BVH (a hand only meets what is within reach of it)"""
    from mathutils.bvhtree import BVHTree
    c = D['last'].setdefault('_nb', {}); key = tuple(np.round(centre, 3))        # (kept with this pose of the dog only)
    if c.get('key') != key:
        if '_trunk' not in D:                                   # the legs below elbow and knee are not something a finger lies on: they hang past it
            limb = [i for i, n in enumerate(dog.BN) if n.split('.')[0] in ('radius', 'metacarpus', 'paw_f', 'tibia', 'metatarsus', 'paw_h')]
            D['_trunk'] = (D['_W'][:, limb].sum(axis=1) < 0.35) & (D['_comp'] < 4)       # (nor is the thigh's filling inside the skin)
        p, _ = dog._skin(D, np.arange(len(D['_P']))); T = D['_tris']; near = (np.linalg.norm(p - np.asarray(centre), axis=1) < r) & D['_trunk']
        tr = T[near[T].any(axis=1)]
        c['key'] = key; c['bvh'] = BVHTree.FromPolygons([tuple(v) for v in p], [tuple(int(i) for i in t) for t in tr]) if len(tr) else None
    return c['bvh']

FIT_THUMB = False     # fitting the thumb too made it hop (its base is where the dog's neck and shoulder fold); off: it keeps the asked shape
FINGER_R = 0.0075      # half a finger's thickness (pax_f; near enough for all)
def fingers(P, side, curl=(14, 16, 10), spread=1.0, thumb=0.5, wrap=0.0, on=None):
    """finger shape of a hand that lies on fur: soft curl, a little apart. on = D: each finger's curl is then solved
    (rest-hand forward kinematics under the posed hand, no depsgraph) so that it rests on the posed coat."""
    import human, limits
    from mathutils import Vector, Quaternion
    F = (('index', 0.0, -5.0), ('middle', 0.08, 0.0), ('ring', 0.16, 4.0), ('pinky', 0.26, 9.0)); scale = {f[0]: 1.0 for f in F}
    if on is not None:
        B = P['arm'].data.bones; pb = P['arm'].pose.bones; hz = B['hand_' + side].matrix_local.to_3x3().col[2]
        Mw = P['arm'].matrix_world @ pb['hand_' + side].matrix @ B['hand_' + side].matrix_local.inverted()
        bvh = _near_bvh(on, np.array(Mw @ B['middle_01_' + side].head_local)); o_ = on['last']['out']
        # inside or outside: by the distance to the dog's own middle line (a face normal flips at every fold of the skin)
        ax = np.array([o_[n_][1] for n_ in ('pelvis', 'spine1', 'spine2', 'spine3', 'spine4', 'neck1', 'neck2', 'head')] + [o_['head'][1] + o_['head'][0] @ (dog.RT['head'] - dog.RH['head']) * 0.6])
        def cq(n, ang):
            b = B[n]; ax = b.matrix_local.to_3x3().col[1].cross(hz)
            return Quaternion((b.matrix_local.to_3x3().inverted() @ ax.normalized()).normalized(), limits.clamp_curl(n[:-2], ang))
        def clear(f, more, j, sc):
            nm = ['%s_0%d_%s' % (f, q, side) for q in (1, 2, 3)]
            fk = human._hand_fk(P, side, {n_: cq(n_, R_(a * sc * (1.0 + more + wrap * j * 0.35))) for n_, a in zip(nm, curl)}); lo = 1.0
            for q in (fk[nm[1]][0], fk[nm[2]][0], fk[nm[2]][1], 0.5 * (fk[nm[1]][0] + fk[nm[2]][0])):
                w = Mw @ q; hit = bvh.find_nearest(w)
                if hit[0] is None: continue
                lo = min(lo, hit[3] * (1.0 if _axis_d(ax, np.array(w)) >= _axis_d(ax, np.array(hit[0])) else -1.0))
            return lo - FINGER_R - 0.0015
        if bvh is not None:
            for j, (f, more, sp) in enumerate(F):
                # every curl from a little bent back to well closed is weighed by how well the finger then lies on the coat
                # (in it costs most, in the air a little), and the finger takes the weighted middle: a small move of the
                # body under the hand gives a small move of the finger, never a flip between two answers
                xs = np.linspace(0.35, 1.65, 9); cl = np.array([clear(f, more, j, x) for x in xs])
                cost = np.minimum(np.where(cl < 0, (cl / 0.005) ** 2, cl / 0.010), 4.0) + 1.0 * (xs - 1.0) ** 2       # (capped: where nothing fits, the asked curl stays)
                wt = np.exp(-(cost - cost.min()) / 1.6); scale[f] = float((wt * xs).sum() / wt.sum())
    for j, (f, more, sp) in enumerate(F):
        for q, a in zip((1, 2, 3), curl): human._curl(P, '%s_0%d_%s' % (f, q, side), R_(a * scale[f] * (1.0 + more + wrap * j * 0.35)), side)
        if sp: human._spread(P, side, f, sp * spread)
    tmix = lambda x: {k: human.RELAX['thumb'][k] * (1 - x) + human.RELAX['thumb_tense'][k] * x for k in human.RELAX['thumb']}
    if FIT_THUMB and on is not None and bvh is not None:         # the thumb: the shape nearest the asked one that lies on the coat
        tn = ['thumb_0%d_%s' % (q, side) for q in (1, 2, 3)]; sx = 1 if side == 'r' else -1; Hm = B['hand_' + side].matrix_local.to_3x3()
        def tq(n, axis, ang): return Quaternion((B[n].matrix_local.to_3x3().inverted() @ (Hm @ Vector(axis))).normalized(), ang)
        def tclear(x):
            pr = tmix(x); q1 = tq(tn[0], (1, 0, 0), R_(pr['flat'])) @ tq(tn[0], (0, 0, 1), R_(-pr['swing'] * sx))
            fk = human._hand_fk(P, side, {tn[0]: q1, tn[1]: cq(tn[1], R_(pr['j2'])), tn[2]: cq(tn[2], R_(pr['j3']))}); lo = 1.0
            for q in (fk[tn[1]][1], fk[tn[2]][1]):
                w = Mw @ q; hit = bvh.find_nearest(w)
                if hit[0] is not None: lo = min(lo, hit[3] * (1.0 if (w - hit[0]).dot(hit[1]) >= 0 else -1.0))
            return lo - FINGER_R - 0.002
        xs = np.linspace(-0.3, 2.0, 11); cl = np.array([tclear(x) for x in xs])
        cost = np.minimum(np.where(cl < 0, (cl / 0.004) ** 2, cl / 0.020), 5.0) + 0.35 * (xs - thumb) ** 2
        wt = np.exp(-(cost - cost.min()) / 0.8); thumb = float((wt * xs).sum() / wt.sum())
    th = tmix(thumb)
    human._thumb_soft(P, side, th, 1.0)

def shoulders_breathe(P, t, deg=0.9, rate=0.27):
    """the collar bones rise and fall a little with the breath (captured takes hold them still against the chest, and an
    arm on IK then has a dead shoulder). Call right after Performance.pose(), before any hand call."""
    from mathutils import Matrix, Vector
    base = P.get('clav_base'); M = P.get('_M')
    if not base or M is None: return
    a = deg * (math.sin(2 * math.pi * rate * t) + 0.5 * dog.vnoise(t * 0.4, 7.0))
    for side, sg in (('l', 1.0), ('r', -1.0)):
        M3 = M['clavicle_' + side].to_3x3().inverted(); k = a * (1.0 + 0.15 * sg)
        base[side] = base[side] @ Matrix.Rotation(R_(k * sg), 4, (M3 @ Vector((1.0, 0.0, 0.0))).normalized())
        P['arm'].pose.bones['clavicle_' + side].matrix_basis = base[side].copy()

def palm_point(P, side):
    """world point on the palm's skin (centre) and the palm's outward normal, of the hand as it is posed now"""
    import bpy, human
    from mathutils import Vector
    pb = P['arm'].pose.bones; M = P['arm'].matrix_world @ pb['hand_' + side].matrix; L = human._knuckle_len(P, side)
    Rp = M.to_3x3() @ human._palm_off(P, side).inverted()                      # the palm frame (y fingers, z out of the palm)
    return np.array(M.translation + Rp @ Vector((0.0, 0.70 * L, human.PALM_SKIN * L))), np.array(Rp.col[2])

def _posed_bvh(D):
    from mathutils.bvhtree import BVHTree
    idx = np.arange(len(D['_P'])); p, _ = dog._skin(D, idx)
    return BVHTree.FromPolygons([tuple(v) for v in p], [tuple(int(i) for i in t) for t in D['_tris'] if D['_comp'][t[0]] < 4])

def contact_check(P, D, side, bvh=None):
    """after both are posed (view layer updated): dict(palm_mm = the palm skin's height over the dog's skin (+ = above,
    in the coat up to ~11), deep_mm = how far the deepest finger joint's centre line is under the skin of the trunk (0 = none),
    deep_legs_mm = the same against the whole dog, lower legs included (a hanging leg may lie across a finger))"""
    from mathutils import Vector
    bvh = bvh or _posed_bvh(D); pp, pn = palm_point(P, side)
    def sd(p):
        loc, nrm, _, dist = bvh.find_nearest(Vector(tuple(p)))
        return dist * (1.0 if (Vector(tuple(p)) - loc).dot(nrm) >= 0 else -1.0)
    pb = P['arm'].pose.bones; W = P['arm'].matrix_world; deep = 0.0; deep_t = 0.0; tb = _near_bvh(D, pp, 0.25)
    def sdt(p):
        loc, nrm, _, dist = tb.find_nearest(Vector(tuple(p)))
        return dist * (1.0 if (Vector(tuple(p)) - loc).dot(nrm) >= 0 else -1.0)
    for b in pb['hand_' + side].children_recursive:
        for q in (W @ b.head, W @ b.tail):
            deep = min(deep, sd(q) + 0.004)                                      # a finger is ~8 mm thick: its centre line may sit 4 mm in the coat
            if tb is not None: deep_t = min(deep_t, sdt(q) + 0.004)
    return dict(palm_mm=round(sd(pp) * 1000, 1), deep_mm=round(-deep_t * 1000, 1), deep_legs_mm=round(-deep * 1000, 1))

# ---------------------------------------------------------------- 1. pick the dog up
def _stand_b(): return take('dog_stand_b', lambda: act.load('82_08').cut(2.0, 6.4))        # a person standing, arms down

def _soften(m, sigma=1.4):
    """a take played much slower is a chain of straight pieces (one per source frame): round the corners"""
    m = m.copy(); nz = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
    for k in m.pos: m.pos[k] = act.smooth(m.pos[k], sigma)
    for k in m.q: m.q[k] = nz(act.smooth(act.qfix(m.q[k]), sigma))
    for k in m.d: m.d[k] = nz(act.smooth(m.d[k], sigma))
    return m

def _eyes(P, gz, key, t, point):
    """the eyes themselves on `point` while the gaze is on its key target `key`: the head bows only part of the way to a
    dog in the arms or on the lap (its target lies a little past the dog), the eyes do the rest"""
    import face
    c = [k_ for k_ in gz.keys if k_[0] <= t]
    if c and c[-1][1] is key: face.life(P, t, look_at=point, blinks=[k_[0] + 0.05 for k_ in gz.keys if k_[0] > 0.3][::2])

def _weigh(m, keys, face, L, side=0.034, roll=4.5):
    """slow weight shifts over planted feet written into a placed Motion: keys [(second, -1..1 = right .. left foot)];
    the hips go over that foot, the other hip drops, the back curves the other way and the head stays level"""
    from waiting import _ease_at
    tt = np.arange(m.n) / act.FPS; w = np.zeros(m.n); cur = 0.0
    for t0, v in keys: w += (v - cur) * _ease_at(tt, t0, 1.05); cur = v
    m = m.copy(); m.pos['pelvis'] = m.pos['pelvis'] + (w * side / L)[:, None] * np.array([-math.sin(face), math.cos(face), 0.0])
    m = m.add_turn(['pelvis'], (1, 0, 0), w * roll).add_turn(['spine_01'], (1, 0, 0), 0.4 * w * roll)
    return m.add_turn('chest', (1, 0, 0), -1.3 * np.interp(tt - 0.15, tt, w))

PAUSE_AT = 0.10
def _pickup_motion(more=0.0):
    def squat():
        sq = act.load('115_06').cut(0.15, 1.50)                                  # both hands down to an object, up to the chest
        f = lambda s: float(np.interp(s, [0, .2, .3, .52, .60, .72, .82, 1.2, 1.35], [1, .8, .55, .5, .27, .27, .42, .48, .7]))
        return sq.speed(f)                                                       # a dog is not a box: slower down, a beat at the bottom, slower up
    def squat2():
        # (round 4) the way down took 0.4 s: a person lowering herself to a small dog takes about a second, and rises
        # with it more carefully than with a box
        sq = act.load('115_06').cut(0.15, 1.50)
        f = lambda s: float(np.interp(s, [0, .2, .3, .52, .60, .72, .82, 1.2, 1.35], [1, .8, .55, .5, .27, .27, .42, .48, .7])) * float(np.interp(s, [0, .12, .25, .45, .55, .8, .95, 1.35], [.8, .55, .42, .45, 1.3, 1.3, .62, .8]))
        return _soften(sq.speed(f))
    a = take('dog_stand_a', lambda: act.load('82_08').cut(0.3, 2.0)); b = take('dog_pick_squat5', squat2); c = _stand_b()
    m = act.join2(a, b, ta=a.seconds - 0.3, tb=0.27, blend=0.5)          # (tb was 0.08: that leaves room for a 0.2 s cross-fade only, a twitch as she starts to bend)
    # (round 5) at the bottom she stays a moment: both hands are seen under the dog before anything rises
    i0 = float(np.argmin(m.pos['pelvis'][:, 2])) + PAUSE_AT * act.FPS; d_ = np.arange(m.n) - i0; w_ = np.exp(-0.5 * (d_ / (0.17 * act.FPS)) ** 2)
    c_t = np.concatenate([[0.0], np.cumsum(1.0 / (1.0 - 0.72 * w_[:-1]))]); m = m.resample(np.interp(np.arange(int(c_t[-1]) + 1), c_t, np.arange(m.n)))
    if more > 0:                                                         # stands on for longer: the same calm stretch to and fro
        from waiting import _pingpong
        c = c.resample(_pingpong(c.n, int((c.seconds + more) * act.FPS)))
    return act.join2(m, c, ta=m.seconds - 0.22, tb=0.25, blend=0.45)

GRIP_IN = (1.4, 2.6)     # how much further the lifting fingers close than a resting hand's (chest hand, rump hand)
class Pickup:
    """she stands at `at` facing `face`; the dog stands across in front of her (head to her left with head='l').
    pose(t): she looks at it, squats, the hands go under its chest (behind the front legs) and under its rump, it is
    lifted to her chest as she stands. The dog looks up at her; in the air its legs dangle and tread and the tail drops;
    held it lies along her forearm against her. She looks down at it, once down the street, shifts her weight, hitches it
    up and strokes the side of its neck twice (pet()); it answers with ears, eyes and tail. lively=False: none of that.
    plan: your own dog.Plan standing at .dog_loc / .dog_face (else one is made: looks, wag). Attributes: dur, t_grab
    (both hands are under it), t_hold (it is at her chest), perf, track, plan, carry."""
    def __init__(self, P, D, at=(0.0, 0.0), face=0.0, head='l', reach=0.40, plan=None, hold=(0.255, 0.03, 0.05), base=(0, 0, 0), gaze=True, deeper=0.174, bend=42.0, heel=24.0, floor_z=None, lively=True, knees=(16.0, -4.0), shift=0.12, under=0.5, nose=3.0, pin=0.08, turn=5.0):
        base = act.floor_base(base, floor_z); self.P, self.D = P, D; L = act.Geom(P).leg; self.base = base; sg = 1.0 if head == 'l' else -1.0; self.sg = sg
        self.nose, self.pin, self.turn = nose, pin, turn
        self.under = under                                           # where the chest hand lifts: 0.5 under the middle of the chest, 2 nearer her
        self.lively = lively                                         # False: the dog hangs and is held as before round 4 (no paddling, no pat)
        m = _pickup_motion(2.6 if lively else 0.0)
        # the dog's chest is 14 cm off the floor: her hands must get under it, so the captured squat (hands to 0.35 m)
        # goes deeper and the back bends further, in proportion to how far down she already is
        z = m.pos['pelvis'][:, 2]; w = np.clip((np.percentile(z, 90) - z) / max(np.percentile(z, 90) - z.min(), 1e-6), 0, 1) ** 1.3
        m.pos['pelvis'][:, 2] = z - deeper / L * w; m = m.add_turn('chest', (0, 1, 0), bend * w)
        for s_, y_ in (('l', knees[0 if sg > 0 else 1]), ('r', -knees[1 if sg > 0 else 0])):      # knees apart in the squat (degrees): the arm on the dog's head side goes down between them, not through the thigh
            if 'knee_' + s_ in m.d: m.d['knee_' + s_] = act._n(act.qrot(act.qyaw(np.radians(y_) * w), m.d['knee_' + s_]))
        # she never takes a step: each foot stands on one spot in one direction for the whole shot (two actors stood
        # differently), and in the deep squat the heels come off the floor (the ankle bends no further): the foot turns
        # about its ball. Written straight into the take, so the performance needs no foot lock.
        G = act.Geom(P); dz0 = act.ankle_lift(m, G)                      # (how much act lifts this actor's ankles and hips to ours: lost once the feet are rewritten, given back below)
        for s_ in act.SIDES:
            m.con[s_][:] = 1.0; y = float(np.median(np.unwrap(act.yaw_of(m.q['foot_' + s_]))))
            q = act.qmul(act.qyaw(np.full(m.n, y)), act.qaxis((0, 1, 0), np.radians(heel * (1.0 if s_ == 'l' else 0.72)) * w))   # (one heel comes up further: nobody squats square)
            b0 = np.median(m.pos['ank_' + s_] + act.qrot(act.qyaw(np.full(m.n, y)), G.ball[s_] / L), axis=0); b0[2] = 0.0
            m.pos['ank_' + s_] = b0 - act.qrot(q, G.ball[s_] / L); m.q['foot_' + s_] = act.qfix(q); m.q['ball_' + s_] = act.qfix(act.qyaw(np.full(m.n, y)))
        m = m.place((at[0] / L, at[1] / L), face, at=0.0)
        if lively:                                                       # held: she stands on one leg, then the other
            pz_ = m.pos['pelvis'][:, 2]; j = int(np.argmin(pz_)); u_ = np.flatnonzero((np.arange(m.n) > j) & (pz_ > pz_[0] - 0.03 / L)); t_ = (u_[0] if len(u_) else m.n - 1) / act.FPS
            # going down the arms simply hang; near the bottom the hands reach for the dog (they came forward with the back, all on one frame)
            tt_ = np.arange(m.n) / act.FPS; w_ = 1.0 - act.ss(np.clip((tt_ - (j / act.FPS - 1.35)) / 0.75, 0, 1)); w_ = w_ * act.ss(np.clip((tt_ - 0.5) / 0.6, 0, 1))
            for c_ in [x + '_' + s_ for x in ('upperarm', 'lowerarm', 'hand', 'palm') for s_ in act.SIDES]:
                m.d[c_] = act._n(m.d[c_] * (1 - 0.85 * w_)[:, None] + m.d[c_][int(0.4 * act.FPS)] * (0.85 * w_)[:, None])
            m = _weigh(m, [(t_ + 0.35, 0.9 * sg), (t_ + 2.55, -0.9 * sg), (t_ + 4.7, 0.5 * sg)], face, L)
        dz1 = act.ankle_lift(m, G); zo = (0.5 * (dz0['l'] + dz0['r']) - 0.5 * (dz1['l'] + dz1['r'])) * (1.0 - w)   # standing: hips as high as in any other shot (she stood with bent knees); the squat keeps its depth
        self.perf = pf = act.Performance(P, m, lock=False, z_off=zo); self.dur = pf.seconds; self.track = tr = Track(P, pf, base=base)
        z = 0.5 * (tr.d['hand_l'][:, 2] + tr.d['hand_r'][:, 2]); i = int(np.argmin(z)); self.t_low = i / tr.fps
        self.t_grab = tg = self.t_low + 0.10
        pz = tr.d['pelvis'][:, 2]; up = np.flatnonzero((np.arange(tr.n) > i) & (pz > pz[0] - 0.03)); self.t_up = (up[0] if len(up) else tr.n - 1) / tr.fps
        self.t_hold = th = self.t_up + 0.35
        f, l = tr.fwd(self.t_low), tr.left(self.t_low); c = tr.at('pelvis', self.t_low); floor = base[2]
        self.dog_face = face + sg * math.pi / 2; self.dog_loc = tuple((c + f * reach - l * sg * shift)[:2])
        if plan is None:
            plan = dog.Plan(loc=self.dog_loc, face=self.dog_face, ground=floor); plan.stand(self.dur + 1.0)
            eye = lambda t: tr.at('head', t)
            plan.look(yaw=R_(25), pitch=R_(-4), t=0.15, hold=0.6)
            plan.look(at=eye, t=0.75, hold=tg - 0.75 + 0.5, tilt=R_(5)); plan.perk(dur=0.7, t=0.75); plan.wag(dur=1.3, amp=0.6, t=0.9)
            plan.look(yaw=R_(-26) * sg, pitch=R_(-14), t=tg + 0.45, hold=0.7, turn=0.55)                 # lifted: looks down / round a moment
            if lively:
                plan.look(yaw=R_(26) * sg, pitch=R_(-14), t=tg + 1.05, hold=0.5, turn=0.5)             # ... at the floor going away, the other way
                plan.look(at=eye, t=th - 0.1, hold=1.5, tilt=R_(-6), turn=0.5); plan.wag(dur=1.3, amp=0.6, t=th + 0.25)
                plan.look(yaw=R_(-22) * sg, pitch=R_(2), t=th + 1.45, hold=0.9); plan.perk(dur=0.6, t=th + 1.45)      # something over there
                plan.look(at=eye, t=th + 2.25, hold=2.9, tilt=R_(7)); plan.wag(dur=2.6, amp=0.75, t=th + 2.6)   # the hand on its head: back to her, wags
                plan.look(yaw=R_(20) * sg, pitch=R_(-8), t=th + 5.15, hold=self.dur)
            else:
                plan.look(at=eye, t=th - 0.1, hold=self.dur, tilt=R_(-6)); plan.wag(dur=1.6, amp=0.5, t=th + 0.2)
        self.plan = plan.bake()
        St = dog.state(tg, plan); o = dog.solve(St); Gc, hc = o['spine4']
        self.c0 = hc + Gc @ (dog.STERNUM - dog.RH['spine4'])                              # under its chest as it stands
        self.hold = np.array(hold, float)                                                # sternum from her chest bone: forward, to her left (x head side), up
        self.carry = self._carry
        self.gz = None
        if gaze:
            dh = lambda t: np.array(self.D['last']['out']['head'][1]) if self.D.get('last') else self.c0
            far = lambda t: tr.at('head', t) + tr.fwd(t) * 4.0 + tr.left(t) * 0.5 * sg - np.array([0, 0, 0.9 if lively else 0.0])      # (down the street, not over the roofs)
            dn = lambda t: dh(t) + (tr.fwd(t) * 0.20 - tr.left(t) * 0.10 * sg) * _e(tg + 0.3, th, t)          # held under her chin: she looks down past it (chin down), not sideways at it (ear to shoulder; and straight under her eyes the direction flips)
            self._dn = dn; self.gz = act.Gaze([(0.0, None)] + ([(0.45, dn), (th + 1.35, far), (th + 2.05, dn), (th + 4.9, far)] if lively else [(0.45, dh)]) + ([] if lively else [(th + 0.9, lambda t: dh(t) + np.array([0, 0, 0.05]))]), head=0.78 if lively else 0.8)

    def _carry(self, t):
        tg, th, tr, sg = self.t_grab, self.t_hold, self.track, self.sg; lv = 1.0 if self.lively else 0.0
        if t < tg: return None
        k = _e(tg, tg + 0.28, t)                                   # the hands take the weight
        up = _e(tg + 0.16, th, t) ** 0.9                           # from the floor to her chest
        inn = _e(th - 0.5, th + 0.5, t) if lv else 1.0             # ... and in against her
        h = tr.at('heading', t); f = np.array([math.cos(h), math.sin(h), 0.0]); l = np.array([-f[1], f[0], 0.0])
        hx = self.hold[0] + 0.07 * (1 - inn)
        H = tr.at('chest', t) + f * hx + l * sg * self.hold[1] + np.array([0, 0, self.hold[2]])
        # the dog rides on her arms: it goes where her chest goes from the grab on (her legs lift it), and the arms
        # bring it from arm's length in to the hold
        c1 = self.c0 + (tr.at('chest', t) - tr.at('chest', tg)) * k
        c = c1 + (H - c1) * up; c = c + f * 0.04 * math.sin(math.pi * up)                 # round her knees, not through them
        bump = lambda t0, d: math.sin(math.pi * dog.clamp((t - t0) / d)) ** 2
        hitch = lv * bump(th + 0.95, 0.6)                          # she shifts it higher on her arm once
        pat = lv * self.pet(t)[2]                                  # her free hand strokes its head and neck (hands())
        rock = lv * _e(th, th + 0.8, t) * math.sin(2 * math.pi * 0.36 * (t - th))        # she sways with it
        c = c + np.array([0, 0, 0.024 * hitch]) + l * 0.010 * rock
        nose = R_(9) * math.sin(math.pi * dog.clamp((t - tg) / 0.9)) ** 2 * (1 - up) + R_(self.nose - 10 * (1 - lv)) * _e(tg + 0.5, th, t) + R_(3) * hitch
        air = _e(tg + 0.12, tg + 0.4, t) * (1 - _e(th - 0.25, th + 0.45, t))             # in the air between floor and chest
        d = dict(chest=c, k=k, face=h + sg * (math.pi / 2 - R_(self.turn) * up) + R_(2.5) * rock, pitch=nose, roll=-sg * R_(9 + 5 * lv * inn) * up + R_(2) * rock,
                 support=_e(tg - 0.05, tg + 0.22, t) * (0.92 - (0.50 - 0.18 * _e(tg + 0.5, th - 0.2, t)) * lv * air), tuck=(0.25 + 0.3 * lv) * _e(tg + 0.5, th + 0.2, t), drape=0.25 * _e(tg + 0.7, th + 0.3, t))
        if lv:   # in the air the legs dangle and tread a moment, the tail drops; held: they fold, and one hind leg kicks once at the hitch
            d.update(limp=_e(tg + 0.05, tg + 0.35, t) * (1 - 0.45 * _e(th, th + 0.6, t)), paddle=0.9 * _e(tg + 0.2, tg + 0.45, t) * (1 - _e(th - 0.6, th + 0.1, t)) + 0.35 * hitch,
                     tail_down=1.25 * air, slack=air, loose=_e(tg + 0.42, tg + 0.72, t), ears_back=0.7 * air + 0.6 * pat, blink=0.6 * pat, breath=1.6, stroke=0.8 * pat, stroke_side=-0.3 * sg)
        return d

    def beats(self, t):
        """(pat 0..1 = the chest hand is off the coat, hitch 0..1) of the held phase"""
        th = self.t_hold; bump = lambda t0, d: math.sin(math.pi * dog.clamp((t - t0) / d)) ** 2
        return (self.pet(t)[2], bump(th + 0.95, 0.6)) if self.lively else (0.0, 0.0)

    def pet(self, t):
        """the held dog lies along her other forearm and against her: the hand round its breast comes off and strokes it
        behind the ear and down the neck twice. (0..1 = the hand has gone from the breast to the head, u from behind the ear 0 to the shoulder 1, pressure 0..1,
        height over the coat m)"""
        if not self.lively: return 0.0, 0.0, 0.0, 0.0
        x = t - (self.t_hold + 1.95); AIR, D1, UP = 0.62, 0.85, 0.42; a0, a1, b0, b1 = AIR, AIR + D1, AIR + D1 + UP, AIR + 2 * D1 + UP
        k = act.bell(x / AIR) * (1 - act.bell((x - b1) / 0.75)); s_ = lambda q: float(dog.sstep5(dog.clamp(q)))
        if x < a1: u = 0.85 * s_((x - a0) / D1)
        elif x < b0: u = 0.85 - 0.85 * s_((x - a1) / UP)
        else: u = s_((x - b0) / D1)
        pr = max(math.sin(math.pi * dog.clamp((x - a0 + 0.08) / (D1 + 0.12))), math.sin(math.pi * dog.clamp((x - b0 + 0.08) / (D1 + 0.12)))) ** 0.5
        return k, u, pr, 0.022 * math.sin(math.pi * dog.clamp((x - a1) / UP)) ** 1.4

    def hands(self, t):
        """both palms onto the posed dog (call after perf.pose and dog.pose): under the chest and behind the rump to lift;
        held: the rump hand's forearm goes under its seat, the other hand comes round its chest onto the far ribs"""
        P, D, tg, sg = self.P, self.D, self.t_grab, self.sg; tr = self.track; kp = u = 0.0
        if t < tg - 0.4:                                             # both arms are idle until she goes down to the dog
            z = tr.d['pelvis'][:, 2]; ki = float(act.ss((tr.at('pelvis', t)[2] / z.max() - 0.945) / 0.045)) * (1.0 - act.bell((t - tg + 0.95) / 0.5))
            for s_ in act.SIDES: act.free_arm(P, s_, t, seed=4, k=ki)
        f, l = tr.fwd(t), tr.left(t); up = _e(tg + 0.16, self.t_hold, t); lv = self.lively
        rnd = _e(self.t_hold - 0.55, self.t_hold + 0.45, t) if lv else 0.0       # the hands go round it as it comes in
        near = -0.022 * sg                                           # the dog's side that faces her: its left when its head is at her left
        ch = dog.surface(D, (0.018, near * (0.5 if lv else -1.0), -0.2), (0, 0, 1), FUR)        # under the chest, behind the front legs
        rp = dog.surface(D, (-0.40, near * -0.5, 0.03), (1.0, 0, 0.50), FUR)      # the seat: behind and under the rump
        if lv:      # the skin's own normal flickers where a hanging leg folds it: the hand takes the bone's direction instead
            o_ = D['last']['out']; Gp, Gc = o_['pelvis'][0], o_['spine4'][0]
            rig = lambda o, d: o_['pelvis'][1] + Gp @ (D['_P'][dog._surf(D, dog.v3(*o), dog.v3(*d))] - dog.RH['pelvis'])   # the seat point rides on the pelvis bone (the skin there is pulled about by the hind legs)
            cn = _u(Gc @ np.array([0.0, -0.30 * sg, -1.0]))                # (and the chest point on the chest bone: the skin there moves with every treading fore leg)
            ch = (o_['spine4'][1] + Gc @ (D['_P'][dog._surf(D, dog.v3(0.018, near * self.under, -0.2), dog.v3(0, 0, 1))] - dog.RH['spine4']) + cn * (FUR + 0.024 * _e(tg + 0.15, tg + 0.5, t)), cn)      # (lifted, the hanging fore legs push the skin of the chest out)
            rp = (rig((-0.40, near * 0.5, 0.03), (1.0, 0, 0.50)) + _u(Gp @ np.array([-1.0, 0, -0.5])) * FUR, _u(Gp @ np.array([-1.0, 0, -0.5])))
        if rnd > 0:
            Gs, hs_ = o_['spine2']; vi = D['_P'][dog._surf(D, dog.v3(-0.02, -0.012 * sg, -0.2), dog.v3(0, 0, 1))]     # under its belly: the forearm behind the hand carries the rump, a hind leg on either side of it
            rp2 = (hs_ + Gs @ (vi - dog.RH['spine2']) + _u(Gs @ np.array([0.0, 0, -1.0])) * FUR, _u(Gs @ np.array([0.0, 0, -1.0])))
            rp = (rp[0] + (rp2[0] - rp[0]) * rnd, _u(rp[1] + (rp2[1] - rp[1]) * rnd))
            kp, u, pr, hh = self.pet(t)                                   # the other hand cups its breast from the front, and comes off it to stroke the head
            lo = dog.surface(D, (0.5, -0.012 * sg, 0.165), (-1.0, 0, 0.0), FUR); ch2 = (lo[0], _u(Gc @ np.array([1.0, 0, -0.25])))
            ch = (ch[0] + (ch2[0] - ch[0]) * rnd, _u(ch[1] + (ch2[1] - ch[1]) * rnd))
            if kp > 0:                                                    # on the side of its neck away from her, from behind the ear down to the shoulder: her elbow stays low
                Q = np.array([dog.surface(D, (qx, -0.5 * sg, qz), (0.0, sg, 0.0), FUR)[0] for qx, qz in ((0.150, 0.305), (0.128, 0.285), (0.106, 0.262), (0.085, 0.236), (0.066, 0.208))])
                x = dog.clamp(u) * 3.999; i = int(x); w = x - i; hp = Q[i] * (1 - w) + Q[i + 1] * w; hn = _u(f + l * sg * 0.10 + np.array([0, 0, 0.12]))
                hp = hp + hn * hh
                ch = (ch[0] + (hp - ch[0]) * kp + f * 0.05 * math.sin(math.pi * kp), _u(ch[1] + (hn - ch[1]) * kp))
        pat, hitch = self.beats(t)
        hs, rs = ('l', 'r') if sg > 0 else ('r', 'l')                # the hand on the head's side goes under the chest
        for side, (p, n), t1, lead in ((hs, ch, tg - 0.12, 0.72), (rs, rp, tg, 0.66)):
            k = act.bell((t - (t1 - lead)) / lead)
            if k <= 0: continue
            sd = 1.0 if side == 'l' else -1.0
            al = f * (1.0 - 0.45 * up) + np.array([0, 0, 0.25]) - l * sd * (0.25 + 0.6 * up)   # fingers away from her, under and up the far side; held: the forearms come across in front of her
            cl = (15, 17, 10) if side == hs else (9, 11, 7); wr = lv * (1 - rnd)          # wr: lifting, the fingers go round its far side (they are what is seen of the hold)
            if lv: al = al + np.array([0, 0, 0.35]) * wr
            el = (-0.35, 0.45, -0.45)
            if lv:
                if side == hs:
                    al = al * (1 - rnd) + (f * 0.85 + np.array([0, 0, 0.35]) - l * sd * 0.25) * rnd; cl = tuple(c_ * (1 + 0.9 * rnd * (1 - kp) + GRIP_IN[0] * wr) for c_ in cl)
                    al = al * (1 - kp) + (np.array([0, 0, 0.75]) - l * sd * (0.75 - 0.2 * u)) * kp
                else:
                    al = al * (1 - rnd) + (o_['spine4'][0] @ np.array([1.0, 0, 0]) + f * 0.25) * rnd; cl = tuple(c_ * (1 + 1.2 * rnd + GRIP_IN[1] * wr) for c_ in cl)
                el = (-0.35 + 0.2 * rnd, 0.45 - 0.22 * rnd, -0.45 - 0.1 * rnd)                  # elbows come in to her sides
                if side == hs: el = tuple(a_ + (b_ - a_) * kp for a_, b_ in zip(el, (0.02, 0.20, -0.62)))
            # (plain soft curls here: under a hanging dog the legs and the tail's root leave no clean surface to fit each finger to)
            act.blend_to(P, side, lambda: palm_on(P, side, p, n, al, curl=cl, spread=0.6 * (1 - 0.6 * rnd), thumb=0.1 + 0.4 * rnd, wrap=0.3, elbow=el), k, lift=0.015)
            P.setdefault('_pin', {})[side] = self.pin * dog.clamp((k - 0.85) / 0.15)      # on the dog: clear.py moves only the elbow

    def pose(self, t):
        self.perf.pose(self.P, t, base=self.base); shoulders_breathe(self.P, t); S = dog.pose(self.D, t, self.plan, self.carry); self.hands(t)
        if self.gz:
            self.gz.pose(self.P, t)
            if self.lively: _eyes(self.P, self.gz, self._dn, t, tuple(0.4 * np.array(self.D['last']['out']['head'][1]) + 0.6 * self._dn(t)))
        return S

# ---------------------------------------------------------------- 2. the dog on her lap
def _sit_motion():
    m = take('dog_lap_sit', lambda: act.load('114_05').cut(0.4, 12.6))
    # (round 5) the actor bends forward to get up from 10.2 s on: there the calm stretch before it runs on, back again
    i = np.arange(m.n) - 9.75 * act.FPS; return m.resample(9.75 * act.FPS - (np.sqrt(i * i + (0.35 * act.FPS) ** 2) - 0.0))

def still_legs(m, at=0.3, keep=0.25):
    """a seated take with the legs kept where they are at second `at` (the actor crossed and stretched them; with a dog or
    a bag on the lap a person does not): feet and knees fixed, the pelvis keeps `keep` of its own small moves"""
    m = m.copy(); i = int(at * act.FPS)
    for s_ in act.SIDES:
        m.pos['ank_' + s_][:] = m.pos['ank_' + s_][i]; m.d['knee_' + s_][:] = m.d['knee_' + s_][i]
        if not act.hangs(m): m.con[s_][:] = 1.0                         # (a child's legs hang from an adult seat: no foot on the floor)
        for b_ in ('foot_', 'ball_'): m.q[b_ + s_][:] = m.q[b_ + s_][i]
    q0 = np.broadcast_to(m.q['pelvis'][i], m.q['pelvis'].shape); m.q['pelvis'] = act.qfix(act.qnlerp(q0, m.q['pelvis'], np.full(m.n, keep)))
    m.pos['pelvis'] = m.pos['pelvis'][i] + (m.pos['pelvis'] - m.pos['pelvis'][i]) * keep
    return m

STROKE_ELBOW = lambda u: (0.22 - 0.30 * u, 0.30 - 0.04 * u, -0.34 - 0.16 * u); STROKE_UP = 1.3; STROKE_SIDE = -0.5; LAP_FWD = 0.047; STROKE_F = lambda u: 0.1 + 1.0 * max(0.0, u - 0.3)
SCRATCH = (0.78, 0.15, 0.011)      # Lap 'scratch': how much more the fingers bend, how much they work (shares of the curl), how far the palm lifts (m)
LAP_ELBOW = (-0.25, 0.12, -0.60); HOLD_ELBOW = (-0.20, 0.16, -0.60); HOLD_N = (0.25, 0.25); HOLD_AL = (0.15, -0.10); HOLD_CURL = (20, 17, 10); HOLD_THUMB = 3.0; STROKE_THUMB = 2.5     # seated with a dog on the lap: the elbows hang by the ribs (out to the side they pulled the shoulder up)
# what the stroking hand does by default: (start s, seconds, from, to[, 'stroke' | 'scratch' | 'thumb']): a long stroke, two short
# ones in a row, a rest, the finger tips behind the ears with the hand still, only the thumb while she looks out, a slow half stroke
LAP_PLAN = ((0.72, 1.00, 0.09, 0.72), (2.10, 0.50, 0.14, 0.41), (2.88, 0.62, 0.11, 0.50), (5.15, 1.45, 0.27, 0.31, 'scratch'), (7.35, 1.35, 0.52, 0.55, 'thumb'), (9.05, 1.25, 0.22, 0.60))
class Lap:
    """she sits on `seat` (world point on the cushion under the hips, as human.sit) facing `face`; the dog lies across
    her lap, head to her left (head='l'). One hand lies round its shoulders, the other strokes it: strokes = [(start s,
    seconds, from, to)] along dog.stroke_path (0 = between the ears, 1 = the tail's root), with a fifth value 'scratch' (the
    hand lies still, the finger tips work) or 'thumb' (only the thumb moves); None = LAP_PLAN, a mix in which no two are alike. She looks down at it, then
    (t_window) up at `window` (world point; default out to her left). The dog leans into the hand, half shuts its eyes,
    lays the ears back, wags, looks up at her and then where she looks; at t_shift it gets up a little and lies down again.
    upright = degrees the lounging actor is sat up."""
    def __init__(self, P, D, seat, face=0.0, head='l', strokes=None,
                 window=None, t_window=None, floor_z=0.0, plan=None, rest_u=0.62, gaze=True, fit=False, base=None, upright=14.0):
        self.P, self.D = P, D; sg = 1.0 if head == 'l' else -1.0; self.sg = sg; self.fit = fit   # fit=True: each finger is fitted to the coat every frame (closer, but the fingers flutter)
        B = act.floor_base(base, floor_z)                         # a raised floor: floor_z (the seat stays a world point) or base (the seat is relative to it), see act.floor_base
        m = still_legs(act.seat_fit(_sit_motion(), P, act.seat_local(tuple(seat), floor_z), face))
        own = strokes is None; strokes = list(LAP_PLAN if own else strokes); i3 = min(3 if own else 2, len(strokes) - 1); i1 = min(2 if own else 1, len(strokes) - 1)
        self.t_window = tw = strokes[i3][0] + strokes[i3][1] + 0.35 if t_window is None else t_window
        self.t_shift = ts = strokes[i1][0] + strokes[i1][1] - 0.05 + (0.55 if own else 0.0)          # the dog gets up a little, turns and lies down again
        # the actor lounged 19 deg back (with the head bowed to the dog that read as asleep): she sits up, a little over the dog, and back when she looks out
        tt = np.arange(m.n) / act.FPS; e_ = lambda a, b: act.ss(np.clip((tt - a) / (b - a), 0, 1)); out_ = e_(tw + 0.1, tw + 1.3) - e_(tw + 2.4, tw + 3.7)
        m = m.calm_head(0.4, 0.5, 0.15); m = m.add_turn('chest', (0, 1, 0), upright - 6.0 * out_ + 2.0 * (e_(ts, ts + 0.7) - e_(ts + 1.2, ts + 2.4)) + 1.2 * act.smooth(np.sin(tt * 0.9 + 0.7)[:, None], 6.0)[:, 0])
        self.perf = pf = act.Performance(P, m, base=B); self.base = B; self.dur = pf.seconds; self.track = tr = Track(P, pf, base=B)
        self.strokes = strokes; self.rest_u = rest_u; self._hand_plan(); self.stroke_hand = 'r' if sg > 0 else 'l'; self.hold_hand = 'l' if sg > 0 else 'r'
        # the lap: the top of the thighs, 45 % of the way to the knees (smoothed: it carries the dog)
        Ls = P['leg'] / 0.9; top = 0.5 * (tr.d['thigh_l'] * 0.55 + tr.d['calf_l'] * 0.45 + tr.d['thigh_r'] * 0.55 + tr.d['calf_r'] * 0.45) + np.array([0, 0, 0.105 * Ls])
        self.lap = act.smooth(top, 6.0)
        f, l = tr.fwd(1.0), tr.left(1.0); self.f, self.l = f, l
        self.window = np.array(window, float) if window is not None else tr.at('head', 1.0) + l * sg * 3.0 + f * 1.5 + np.array([0, 0, 0.15])
        self.dog_face = face + sg * math.pi / 2
        if plan is None:
            plan = dog.Plan(loc=tuple(self.lap[0][:2]), face=self.dog_face); plan.stand(self.dur + 1.0)
            eye = lambda t: tr.at('head', t); s3 = strokes[-1]; tq = strokes[i1 if own else 0][0] + strokes[i1 if own else 0][1]          # tq: the hand stops
            plan.look(yaw=R_(24) * sg, pitch=R_(-4), t=0.0, hold=1.0)
            plan.look(at=eye, t=tq + 0.05, hold=min(1.5, max(0.4, ts - tq - 0.1)) if own else 1.5, tilt=R_(9) * sg); plan.perk(dur=0.5, t=tq + 0.05)      # the hand stops: more?
            plan.look(yaw=R_(-18) * sg, pitch=R_(-14), t=ts - 0.05, hold=0.75)                                            # looks where it is going to lie
            plan.look(yaw=R_(12) * sg, pitch=R_(-9), t=ts + 0.75, hold=tw - ts - 0.75)
            plan.look(at=eye, t=tw - 0.2, hold=1.15, tilt=R_(-7) * sg)
            plan.look(at=tuple(self.window), t=tw + 0.95, hold=1.35); plan.perk(dur=1.0, t=tw + 0.95)                      # what is out there?
            plan.look(at=eye, t=max(tw + 2.35, s3[0] - 0.45) if len(strokes) > i3 + 1 else tw + 2.6, hold=1.1, tilt=R_(8) * sg)
            plan.look(yaw=R_(10) * sg, pitch=R_(-16), t=max(tw + 3.4, s3[0] + 0.55), hold=self.dur)                       # and puts the head down under the hand
            plan.wag(dur=1.7, amp=0.7, t=tq - 0.1); plan.wag(dur=1.3, amp=0.35, t=strokes[i3][0] + 0.2); plan.wag(dur=1.5, amp=0.7, t=tw - 0.1); plan.wag(dur=1.8, amp=0.5, t=max(tw + 2.4, s3[0] - 0.4))
        self.plan = plan.bake(); self.carry = self._carry
        self.gz = None
        if gaze:
            dh = lambda t: np.array(self.D['last']['out']['head'][1]) if self.D.get('last') else self.lap[0]
            dn = lambda t: dh(t) * 0.45 + (self._lap(t) + np.array([0, 0, 0.10])) * 0.55 + self.f * 0.10          # chin down to the middle of the dog, not an ear to the shoulder
            ahead = tr.at('head', 1.0) + self.f * 4.0 - self.l * sg * 0.7 + np.array([0, 0, -0.15]); s1 = strokes[min(1, len(strokes) - 1)]; self._dn = dn; back = tq + 0.10 if own else ts + 0.1
            self.gz = act.Gaze([(0.0, dn), (s1[0] + 0.15 - (0.35 if own else 0.0), tuple(ahead)), (back, dn), (tw, tuple(self.window)), (tw + 2.35, dn)], head=0.58, space='world')

    def _lap(self, t):
        x = min(max(t * self.track.fps, 0.0), self.track.n - 1.001); i = int(x); w = x - i; return self.lap[i] * (1 - w) + self.lap[i + 1] * w

    HP_FPS = 60.0
    def _hand_plan(self):
        """the stroking hand over the whole performance as tables (so that every second can be read by itself): place along
        the path, height over the coat, pressure, how much the finger tips scratch, how much the thumb strokes"""
        n = int((self.dur + 1.0) * self.HP_FPS); tt = np.arange(n) / self.HP_FPS; u = np.full(n, float(self.rest_u)); h = np.zeros(n); pr = np.full(n, 0.3); scr = np.zeros(n); th = np.zeros(n); end, pu = -9.0, float(self.rest_u)
        for e in self.strokes:
            t0, d, u0, u1 = e[:4]; kind = e[4] if len(e) > 4 else 'stroke'
            air = min(0.66, 0.30 + 0.55 * abs(u0 - pu), max(t0 - end, 0.10)); i = (tt >= t0 - air) & (tt < t0); x = (tt[i] - t0 + air) / air      # a short way back takes a short time
            u[i] = pu + (u0 - pu) * x * x * (3 - 2 * x); h[i] = (0.012 + 0.036 * min(1.0, abs(u0 - pu) / 0.5)) * np.sin(math.pi * x) ** 1.3; pr[i] = 0.0
            i = (tt >= t0) & (tt < t0 + d); x = (tt[i] - t0) / d; w = x ** 0.62; u[i] = u0 + (u1 - u0) * w * w * (3 - 2 * w)                    # off at once, eases out
            edge = np.minimum(1.0, 4 * x) * np.minimum(1.0, 5 * (1 - x) + 0.3); pr[i] = edge if kind == 'stroke' else 0.3 + (0.45 if kind == 'scratch' else 0.08) * edge
            if kind == 'scratch': scr[i] = np.sin(math.pi * np.clip(x / 0.56, 0, 1)) ** 0.6 + 0.8 * np.sin(math.pi * np.clip((x - 0.64) / 0.36, 0, 1)) ** 0.6      # two goes, a breath between them
            elif kind == 'thumb': th[i] = np.sin(math.pi * x) ** 0.5
            j = tt >= t0 + d; u[j] = u1; h[j] = 0.0; pr[j] = 0.3; end, pu = t0 + d, u1
        sm = lambda v, s: act.smooth(v[:, None], s * self.HP_FPS)[:, 0]
        self._hp = np.stack([sm(u, 0.055), sm(h, 0.03), sm(pr, 0.05), sm(scr, 0.09), sm(th, 0.10)])

    def _hp_at(self, t):
        x = min(max(t * self.HP_FPS, 0.0), self._hp.shape[1] - 1.001); i = int(x); w = x - i; return self._hp[:, i] * (1 - w) + self._hp[:, i + 1] * w

    def touch(self, t):
        """(u along the stroke path, height over the coat in metres, pressure 0..1) of the stroking hand"""
        return tuple(float(v) for v in self._hp_at(t)[:3])

    def _carry(self, t):
        sg = self.sg; lp = self._lap(t); u, h, pr = self.touch(t - 0.12)     # the dog answers the hand a moment later
        pr = 0.0 if pr <= 0.3 else (pr - 0.3) / 0.7                         # (0.3 = the hand only lies there)
        x = (t - self.t_shift) / 1.25; up = math.sin(math.pi * dog.clamp(x)) ** 1.3; new = _e(0.15, 0.85, x); wr = math.sin(2 * math.pi * 1.6 * dog.clamp(x)) * up      # up on its legs a little, a wriggle, down again lying a bit differently
        sigh = math.sin(math.pi * dog.clamp((t - self.t_shift - 1.3) / 1.5))   # ... and a long breath out
        c = lp + self.l * sg * (0.065 - 0.014 * new) + self.f * (LAP_FWD - 0.010 * pr - 0.004 * new) + np.array([0, 0, 0.012 + 0.030 * up - 0.004 * pr])      # leans in to her and into the hand
        return dict(chest=c, k=1.0, face=self.dog_face + R_(4) - R_(11) * new * sg + R_(5) * wr, pitch=R_(5) + R_(6) * up + R_(2) * pr, roll=(R_(3) + R_(5) * pr + R_(6) * wr) * sg, support=1.0, tuck=0.8, drape=0.0, surface=float(lp[2]) + 0.012,
                    settle=1.0 - 0.45 * up, dangle=False, stroke=pr * (0.6 + 0.4 * (1 - u)), stroke_side=0.6 * sg, ears_back=0.9 * pr, blink=0.95 * pr * (1 - 0.5 * u), breath=1.7 + 1.3 * sigh)

    def hands(self, t):
        P, D, sg, f, l = self.P, self.D, self.sg, self.f, self.l
        # the holding hand lies on its breast from in front, under the collar: the forearm comes past her own ribs over the thigh, the
        # fingers go round to the shoulder away from her (round 5: laid from the far side the wrist went through the dog's chest)
        pp = [dog.surface(D, (0.5, qy * sg, qz), (-1.0, 0.0, 0.0), FUR)[0] for qy, qz in ((-0.012, 0.188), (0.012, 0.188), (0.0, 0.204))]
        fd = D['last']['out']['spine4'][0] @ np.array([1.0, 0, 0]); fd[2] = 0.0; fd = _u(fd)
        palm_on(P, self.hold_hand, sum(pp) / 3.0, _u(fd + f * HOLD_N[0] + np.array([0, 0, HOLD_N[1]])), _u(f * 1.0 - fd * HOLD_AL[0] + np.array([0, 0, HOLD_AL[1]])), curl=HOLD_CURL, spread=0.35, thumb=HOLD_THUMB, wrap=0.15, on=D, elbow=HOLD_ELBOW)
        # the stroking hand follows the coat
        u, h, pr = self.touch(t); Pp, Nn = dog.stroke_path(D, n=25, side=STROKE_SIDE * sg, fur=FUR)
        x = u * 24.0; i = min(int(x), 23); w = x - i; p = Pp[i] * (1 - w) + Pp[i + 1] * w; n = _u(Nn[i] * (1 - w) + Nn[i + 1] * w)
        n = _u(n + np.array([0, 0, STROKE_UP]))                           # a hand lies on top of a dog, it does not turn right round its neck
        al = f * STROKE_F(u) + l * sg * (1.0 - 0.45 * u)          # (fingers across her, not away from her: the wrist would come out of her belly)
        k = 1.0 + 0.38 * math.exp(-((u - 0.14) / 0.24) ** 2)   # fingers bend more over the round of the head and neck, lie flatter along the back
        scr, th = (float(v) for v in self._hp_at(t)[3:]); so = math.sin(2 * math.pi * 2.9 * t) * scr; c_ = 1.0 + SCRATCH[0] * scr + SCRATCH[1] * so      # finger tips that scratch: more bent, to and fro, the palm a little off the coat
        tb = STROKE_THUMB + th * (0.35 + 0.58 * math.sin(2 * math.pi * 0.85 * t))
        palm_on(P, self.stroke_hand, p + n * (h + SCRATCH[2] * scr) + al * (0.012 * so), n, al, curl=(11 * k * c_, 14 * k * c_, 9 * k * c_), spread=1.0, thumb=tb, wrap=0.15, on=D if self.fit else None, elbow=STROKE_ELBOW(u))      # (up by the head the elbow comes forward: the forearm crosses in front of her, not through her)
        P.setdefault('_pin', {}).update({self.hold_hand: 0.3, self.stroke_hand: 0.3})      # both hands are on the dog: clear.py moves only the elbows

    def pose(self, t):
        self.perf.pose(self.P, t); shoulders_breathe(self.P, t); S = dog.pose(self.D, t, self.plan, self.carry); self.hands(t)
        if self.gz:
            self.gz.pose(self.P, t); _eyes(self.P, self.gz, self._dn, t, tuple(self.D['last']['out']['head'][1]))
        return S

# ---------------------------------------------------------------- 3. walking with the dog on a lead
def _lead_motion():
    def walk(): return act.join2(act.load('83_37').mirror().cut(0.55, 3.6), act.load('16_33'), wa=(0.6, 1.0), wb=(0.0, 0.35))
    a = take('dog_lead_walk', walk); c = _stand_b()
    m = act.join2(a, c, ta=a.seconds - 0.2, tb=0.25, blend=0.5); tt = np.arange(m.n) / act.FPS        # (the actor threw a hand forward at the stop: from there on the arms simply hang)
    return m.overlay(c, 'arms', act.ss(np.clip((tt - (a.seconds - 1.15)) / 0.75, 0, 1)))

class Lead:
    """she walks from `start` along `face` with the dog on the lead at her `side` ('l'), and stops (captured walk and
    stop; motion= another act.Motion; perf= a ready act.Performance instead, e.g. a walk of any length from travel.py:
    Lead(P, D, face=0.0, perf=travel.go(P, [(-3, 0), (1.5, 0)], seed=3)); the path must be fairly straight along face). The dog trots half a step ahead, stops a moment after her, looks at her, sniffs the ground, looks up and sits (sit = seconds after her stop).
    The lead (D built with lead=True, lead_len ~1.05) hangs from her fist to the collar. The dog walks beside her (ahead,
    out: metres in front of / out from her hips; it keeps clear of her path, so from a front 3/4 camera the lead does not
    cross her legs); her lead arm hangs on the dog's side; slack = metres of sag in the lead, loop = the loop held below
    the fist: both swing with her steps (swing()), and the lead comes tight for a moment as they set off and when she
    has stopped and the dog has not (pull())."""
    def __init__(self, P, D, start=(0.0, 0.0), face=0.0, side='l', motion=None, lag=0.22, ahead=0.16, out=0.52, sit=1.85, plan=None, gaze=True, perf=None, slack=0.12, loop=0.15,
                 base=None, floor_z=None):
        self.P, self.D, self.side = P, D, side; L = act.Geom(P).leg; sg = 1.0 if side == 'l' else -1.0; self.sg = sg
        if perf is None:
            m = (motion or _lead_motion()).place((start[0] / L, start[1] / L), face, at=0.0)
            v_ = act.smooth(np.linalg.norm(np.gradient(m.pos['pelvis'][:, :2], axis=0), axis=1)[:, None], 3.0)[:, 0] * act.FPS * L; te = np.flatnonzero(v_ > 0.25)[-1] / act.FPS
            m = _weigh(m, [(te + 0.75, -0.9 * sg), (te + 2.9, 0.8 * sg)], face, L); import travel, waiting
            m = waiting.live_trunk(m, 3, L, 0.9, env=1.0 - act.ss(act.smooth(v_[:, None], 14.0)[:, 0] / 0.30)); perf = travel.Walk(P, m)       # stands on the far leg, later on the other
        if base is not None or floor_z: perf.base = act.floor_base(base, floor_z)      # a raised floor (act.floor_base); a ready perf= keeps its own base otherwise
        B = tuple(perf.base); self.base = B
        self.perf = pf = steady_hang(perf); self.dur = pf.seconds; self.track = tr = Track(P, pf, base=B)
        f = np.array([math.cos(face), math.sin(face), 0.0]); l = np.array([-f[1], f[0], 0.0]); p0 = tr.d['pelvis'][0]
        s = act.smooth(((tr.d['pelvis'] - p0) @ f)[:, None], 2.0)[:, 0]; s = np.maximum.accumulate(s - s[0]); tt = np.arange(tr.n) / tr.fps
        v = np.gradient(s, tt); mv = np.flatnonzero(v > 0.25); self.t_go = tt[mv[0]]; self.t_stop = tt[mv[-1]]
        drift = float(((tr.d['pelvis'] - p0) @ l).max() if sg > 0 else -((tr.d['pelvis'] - p0) @ l).min())      # she does not walk dead straight: the dog keeps clear of her nearest pass
        out = out + 0.55 * max(0.0, drift); self.out = out
        self.dog_face = face; self.dog_loc = tuple((p0 + f * ahead + l * sg * out)[:2])
        if plan is None:
            plan = dog.Plan(loc=self.dog_loc, face=face, ground=B[2])
            ts = tt + lag; ts[0] = 0.0
            j = min(mv[-1] + 3, tr.n - 1)                                # (its own stop; what she does after is not its path)
            plan.follow(ts[:j + 1], s[:j + 1], gait='trot' if np.median(v[mv]) > 1.0 else 'walk'); t_end = plan.t
            plan.stand(sit).sit(max(2.0, self.dur - plan.t + 1.0))
            eye = lambda t: tr.at('head', t); ts_ = self.t_stop + lag; tm = 0.5 * (self.t_go + self.t_stop); sniff = sit >= 1.5
            plan.look(at=eye, t=max(0.1, self.t_go - 0.35), hold=0.75); plan.wag(dur=1.2, amp=0.7, t=max(0.0, self.t_go - 0.4))       # off we go?
            plan.look(yaw=0.0, pitch=R_(-5), t=self.t_go + 0.45, hold=tm - self.t_go - 0.35)                                       # where it is going
            plan.look(yaw=R_(26) * sg, pitch=R_(-14), t=tm + 0.1, hold=0.6)                                                        # something at the edge of the path
            plan.look(yaw=0.0, pitch=R_(-4), t=tm + 0.7, hold=max(0.3, ts_ - tm - 0.55))
            if sniff:
                plan.look(at=eye, t=ts_ + 0.15, hold=0.5); plan.look(yaw=R_(20) * sg, pitch=R_(-10), t=ts_ + 0.62, hold=1.2, turn=0.6); plan.sniff(dur=1.6, t=ts_ + 0.66, fade=0.68)     # stopped? then the pavement gets a sniff
            t2 = ts_ + (2.0 if sniff else 0.15)
            plan.look(at=eye, t=t2, hold=1.9, tilt=R_(7) * sg, turn=0.4 if sniff else None); plan.perk(dur=0.8, t=t2); plan.wag(dur=2.0, amp=0.7, t=t_end + sit + 0.5)
            plan.look(yaw=R_(-16) * sg, pitch=R_(3), t=t2 + 1.9, hold=1.2); plan.perk(dur=1.0, t=t2 + 1.9)                          # someone comes the other way
            plan.look(at=eye, t=t2 + 3.1, hold=self.dur, tilt=R_(-5) * sg)
        self.plan = plan.bake(); self.slack = slack; self.loop_len = loop; self.lag = lag
        # the lead swings: the loop below the fist and the sag of the lead are two small pendulums driven by the hand's
        # own path (worked out once over the whole walk, so any second can be posed by itself)
        hp = tr.d['hand_' + side]; fs = 120.0; tq = np.arange(0.0, (tr.n - 1) / tr.fps, 1.0 / fs)
        hq = np.stack([np.interp(tq, tt, act.smooth(hp, 1.2)[:, i]) for i in range(2)], 1); acc = np.gradient(np.gradient(hq, 1.0 / fs, axis=0), 1.0 / fs, axis=0)
        acc = np.clip(act.smooth(acc, 3.0), -9.0, 9.0); self._sw = {}
        for key, ln_, zeta in (('loop', max(0.5 * loop, 0.05) + 0.03, 0.22), ('sag', 0.30, 0.30)):
            w2 = 9.81 / ln_; x = np.zeros(2); v = np.zeros(2); out_ = np.zeros((len(tq), 2))
            for i in range(len(tq)):
                v += (-w2 * x - 2 * zeta * math.sqrt(w2) * v - acc[i]) / fs; x += v / fs; out_[i] = x
            self._sw[key] = (tq, np.clip(out_, -0.6 * ln_, 0.6 * ln_))
        self.gz = None
        if gaze:
            dh = lambda t: np.array(self.D['last']['out']['head'][1])
            dn = lambda t: dh(t) + tr.fwd(t) * 0.42 + np.array([0, 0, 0.12]); self._dn = dn; ts_ = self.t_stop      # (the head turns to beside the dog, the eyes go the rest of the way: straight at a dog by her heel the head turned 90 degrees)
            self._far = far = lambda t: tr.at('head', t) + tr.fwd(t) * 6.0 - tr.left(t) * 1.3 * sg + np.array([0, 0, -0.5]); tm = 0.5 * (self.t_go + ts_)
            ks = [(0.0, dn), (self.t_go + 0.15, None)] + ([(tm - 0.1, dn), (tm + 0.75, None)] if ts_ - self.t_go > 2.4 else [])
            self.gz = act.Gaze(ks + [(ts_ - 0.05, dn), (ts_ + 1.5, far), (ts_ + 2.45, dn), (ts_ + 3.95, far), (ts_ + 5.3, dn)], head=0.72)

    def swing(self, key, t):
        """metres (world x, y) the lead's loop ('loop') or its sag ('sag') hangs away from straight down at second t"""
        tq, x = self._sw[key]; return np.array([np.interp(t, tq, x[:, 0]), np.interp(t, tq, x[:, 1]), 0.0])

    def pull(self, t):
        """0..1: the lead comes tight for a moment as they set off (the dog is first) and when she has stopped and the dog has not"""
        b = lambda c, w: math.exp(-0.5 * ((t - c) / w) ** 2)
        return min(1.0, 0.75 * b(self.t_go + 0.25, 0.22) + 1.0 * b(self.t_stop + 0.5 * self.lag + 0.12, 0.26))

    def hand(self, t):
        """the lead arm: carried a little bent and quieter than a free arm; gives towards the dog when the lead comes taut.
        Returns the world point where the lead leaves the fist."""
        import bpy, human
        from mathutils import Vector
        P, D, side, sg = self.P, self.D, self.side, self.sg
        ring = np.array(D['last']['ring']); ln = D.get('lead_len', 1.3)
        A = act.arm_state(P, side); Wb = human._body_mw(P); sh = P['_M']['upperarm_' + side].translation; sc = P['leg'] / 0.9
        w0 = np.array(Wb @ A['hand'].translation); taut = max(dog.sstep(0.80, 1.0, float(np.linalg.norm(ring - w0)) / ln), self.pull(getattr(self, '_t', P.get('t') or 0.0)))
        d = np.array(Wb.inverted().to_3x3() @ Vector(tuple(_u(ring - w0))))
        st = 1.0 - float(dog.sstep(0.15, 0.55, (P.get('act') or {}).get('spd', 1.0))); t0 = getattr(self, '_t', P.get('t') or 0.0)      # standing: the lead hand is carried higher (elbow 35-40 deg) and wanders a little
        wv = lambda a, b, c: st * (0.65 * math.sin(2 * math.pi * a * t0 + c) + 0.35 * math.sin(2 * math.pi * b * t0 + 2.1 * c))
        # the arm hangs at her side, a little out on the dog's side, and swings less than the free one; a pull draws the hand towards the dog
        t_ = getattr(self, '_t', P.get('t') or 0.0); tk = math.sin(math.pi * dog.clamp((t_ - self.t_stop - 0.95) / 1.25)) ** 1.5       # stopped: she takes up the lead a little, forearm up and down again
        wrist = Vector((sh.x + 0.035 + 0.13 * tk + 0.055 * st + 0.020 * wv(0.19, 0.43, 1.3), sh.y + sg * (0.085 - 0.02 * tk + 0.022 * math.sin(2 * math.pi * dog.clamp((t_ - self.t_stop - 0.95) / 1.25))) + 0.012 * wv(0.15, 0.37, 4.0), sh.z - (0.535 - 0.115 * tk - 0.075 * st * (1.0 - 0.6 * tk) - 0.012 * wv(0.23, 0.47, 2.2)) * sc)) + Vector(tuple(d * 0.13 * taut))
        r3 = human._frame(Vector((0.22 + 0.45 * tk + 0.5 * taut * d[0], sg * 0.05 + 0.5 * taut * d[1], -0.97)), Vector((-0.25, -sg, 0.0)))
        def hold():
            human._arm_to(P, side, wrist, r3, Vector((sh.x - 0.4, sh.y + sg * (0.25 - 0.17 * st), sh.z - 0.45)))
        act.blend_to(P, side, hold, max(0.45 + 0.45 * taut, 0.45 + 0.5 * tk, 0.45 + 0.40 * st), lift=0.0)
        human.hand_shape(P, side, 'fist', 1.0); human._thumb_soft(P, side, human.POINT_T, 1.0)     # closed on the lead, the thumb over the fingers (half closed, the thumb stood out like a pointing finger)
        bpy.context.view_layer.update()
        # the lead comes out of the closed fist: the middle of the curl, a little towards the little finger (the palm's own point lay in front of the fingers)
        pb = P['arm'].pose.bones; W = P['arm'].matrix_world; q = lambda f: 0.25 * (np.array(W @ pb['%s_01_%s' % (f, side)].head) + np.array(W @ pb['%s_02_%s' % (f, side)].head) + np.array(W @ pb['%s_03_%s' % (f, side)].head) + np.array(W @ pb['%s_03_%s' % (f, side)].tail))
        return 0.4 * q('middle') + 0.6 * q('ring')

    def lead(self, h, n=32, nl=9):
        """the lead as people carry it: the length that isn't needed is held as a loop in the fist (it hangs a hand's
        length below it), and the rest runs to the collar in a soft curve instead of dropping down the trouser leg"""
        D = self.D; a = np.asarray(D['last']['ring'], float); b = np.asarray(h, float); ln = D.get('lead_len', 1.3); ch = float(np.linalg.norm(b - a))
        t = getattr(self, '_t', self.P.get('t') or 0.0); pl = self.pull(t)
        free = min(ln, ch + 0.012 + self.slack * (1.0 - pl) * dog.sstep(0.15, 0.6, ch)); spare = max(0.0, ln - free)      # a pull takes the sag out
        cat = dog.catenary(a, b, free, n - nl, D['last']['S'].get('ground', 0.0) + 0.004)
        sag = self.swing('sag', t) * min(1.0, (free - ch) / 0.10); k = np.linspace(0.0, 1.0, n - nl)
        cat = cat + (np.sin(math.pi * k) ** 1.2 * k ** 0.4)[:, None] * 0.55 * sag[None]                 # the sag swings, most near her hand
        hl = min(0.5 * spare, self.loop_len) * dog.sstep(0.0, 0.08, spare); d = a - b; d[2] = 0.0; d = _u(d) if np.linalg.norm(d) > 1e-6 else np.array([1.0, 0, 0])
        u = np.linspace(0.0, 2 * math.pi, nl + 1)[1:]                       # a teardrop hanging from the fist, in the lead's own plane
        dep = 0.5 * (1 - np.cos(u)); sw = self.swing('loop', t) * (hl / max(self.loop_len, 1e-6))
        loop = b[None] + d[None] * (0.32 * hl * np.sin(u) * np.sin(u / 2))[:, None] + np.array([0, 0, -1.0])[None] * (hl * dep * (1.0 - 0.5 * float(sw @ sw) / max(hl * hl, 1e-6)))[:, None] + dep[:, None] * sw[None]
        pts = np.concatenate([cat, loop]); D['last']['lead'] = pts
        if D.get('lead') is not None:
            sp = D['lead'].data.splines[0]
            if len(sp.points) == n: sp.points.foreach_set('co', np.concatenate([pts, np.ones((n, 1))], axis=1).reshape(-1)); D['lead'].data.update_tag()
        return pts

    def pose(self, t):
        self._t = t; self.perf.pose(self.P, t, base=self.base); shoulders_breathe(self.P, t); S = dog.pose(self.D, t, self.plan)
        act.free_arm(self.P, 'r' if self.side == 'l' else 'l', t, drive=lambda x: 0.6 * math.sin(math.pi * dog.clamp((x - self.t_stop - 0.95) / 1.25)) ** 1.5, seed=3)      # the arm without the lead: lives while she stands
        h = self.hand(t); self.lead(h)
        if self.gz: self.gz.pose(self.P, t); _eyes(self.P, self.gz, self._dn, t, tuple(self.D['last']['out']['head'][1]))
        return S
