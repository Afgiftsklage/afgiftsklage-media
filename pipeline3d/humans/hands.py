"""pipeline3d/humans/hands.py: hand actions on top of act.py (22 Dec 2026, opt-in: nothing here runs unless called).

A person who takes a card out of a pocket does not move one arm from pose A to pose B. The weight goes to the other
leg, the shoulder drops, the hand goes to the hip with the wrist bent and the fingers in, comes out with the card, the
eyes are on the place before the hand is, the fingers open on the way and close on contact. Here that is built from the
parts the kit already has: a captured standing take underneath (act.Performance), the kit's grips as the END poses
(human.hold_card / hold_phone / tap_card, their finger fit made once and kept), act.set_arm for the way between them,
and one prop object that is carried by whatever holds it at that moment (pocket, tray, hand) and never jumps.

    import human, act, hands
    P = human.build('her', 'pax_f'); human.tune_poles(P); human.add_card(P, 'r')
    a = hands.card_from_pocket(P, at=(0, 0), face=0.0, show_to=(1.1, 0, 1.5), t0=0.6)    # an Actor
    def pose(t): a.pose(t)                         # every frame, any order (stateless)
    a.marks                                        # {'reach': s, 'grab': s, 'out': s, 'shown': s, ...}

Ready actions (each returns an Actor; all times in seconds of the shot):
    card_from_pocket(P, at, face, show_to, t0)     card out of the trouser pocket, up, shown to a person
    phone_check(P, at, face, t0, taps)             phone out of the pocket, read, thumb taps, back in the pocket
    phone_read(P, at, face, seconds, scrolls)      the phone already in the hand: reading, small thumb scrolls, a glance up
    answer_offer(P, at, face, offer, look, eyes, t0)   the other person's answer to a held-out card, ticket or phone
    take_ticket(P, at, face, ticket, t0)           a slip lying in a machine's tray: reach, pinch, up, read, into the pocket
    tap_reader(P, reader, a, b, t_tap)             walk up, tap the card on a reader, walk on (captured walk-stop-walk)
Round 2 (23 Dec 2026): show_card (the shown card aimed at the other person's eyes), calm_arms (a standing take's arms
kept hanging: no hands on hips, behind the back or at the head), in_thigh (what is in a pocket rests inside the leg,
tiny, and comes to the hand under the fingers), phone_read.
Round 3 (23 Dec 2026): offer_card (the card shown with the elbow at the ribs, pinched by one end, print tipped up to the
reader: card_from_pocket ends in it), edge_grip (a card held by one short edge, square to the forearm: tap_reader lays
it flat on the glass with it; give tap_reader face_n = the way the reader looks), _Glass (the reading thumb's tip solved
onto points of the screen), take_ticket pulls the slip out along its own length (pull=) before it lifts it. Cards and
phones lie in the pocketed fingers inside the leg at full size and come out with the hand (CARD_POCKET, PHONE_POCKET).
Round 4 (23 Dec 2026): answer_offer (what the OTHER person does when something is held out: look, half step, lean, hand
up, nod, back), offer_card held out 25-35 cm in front of the body, pinch / thumb_on / shut (a real key pinch: thumb pad
on top, fingers shut), take_ticket pinches from above, glances up and pockets the slip, phone_low / phone_seat (phone at
the lower chest, forearm up), tap_rhythm, free_finger (the other hand's index joins on the phone). Actor(perf=) takes a
ready body (meet.standing), Actor.after = functions run after the gaze (a nod).
Round 5 (23 Dec 2026): answer_offer really takes hold of the card a card_from_pocket holds out (hold_end: thumb over, finger
under, on the free corner, about 1 s while she still has it; hold=0 = the old reading from a distance; the giver's arm gives by
itself: marks['taken']), phone_check lifts the thumb 1.3 cm clear between taps and shifts the weight, free_finger comes from
below with the elbow at the ribs, take_ticket pockets the slip with the elbow going back.
Round 6 (23 Dec 2026): the phone slides out of the pocket with the hand (PHONE_SLIDE, PHONE_HANG: its tail last) and back the
same way; while two hands hold the card it is drawn towards the reader and tilted, 0.9 s, she looks from the card to his face.
Round 8 (23 Dec 2026, close-up grips): wrap() solves a whole hand round a phone at once on its real skin (natural bend per finger, neighbours
side by side, pads on it, nothing inside; the phone settles in the hollow of the hand), phone_home (the one place every wrapped hold starts from),
_Glass on the same skin (thumb poses that stay out of the phone's edge), WRAP['key'] = the loose fist under a pinched card (shut, meet.give_grip),
EDGE = the pinch at the reader. meet.phone_at uses it too. WRAP_ON = False gives the grips of rounds 1-7. The fit costs a few seconds, once.
The parts, for a new action: stand() (a captured standing take placed on a spot), body() (weight shift, lean, turn on
top of it), Actor (performance + arms + props + gaze posed in the right order), Arm (a time line of arm poses with
pre-shaped fingers), Kept (a kit hold with its finger fit made once), Prop (the one object), pocket() (the hand at / in
a trouser pocket), act.Gaze for the eyes.
"""
import math
import numpy as np
import act

R = math.radians
SG = {'l': 1.0, 'r': -1.0}                      # the side's own outward direction along body y

# ---------------------------------------------------------------- small helpers
def _upd():
    import bpy
    bpy.context.view_layer.update()

def ss(u):
    u = min(max(u, 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)

def _soft(u): return 0.5 * (u + u * u * (3 - 2 * u))                 # fingers: between a straight ramp and an eased one

def ramp(t, a, b): return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)

def env(t, t0, rise, hold, fall):
    """0 -> 1 over rise from t0, stays hold, back to 0 over fall (smooth)"""
    return ss((t - t0) / rise) * (1.0 - ss((t - t0 - rise - hold) / fall))

def fingers(P, side):
    """{bone: rotation} of this hand's fingers now"""
    return {b.name: b.matrix_basis.to_quaternion() for b in P['arm'].pose.bones['hand_' + side].children_recursive}

def set_fingers(P, side, q, k=1.0):
    pb = P['arm'].pose.bones
    for n, v in q.items():
        pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = v.copy() if k >= 1.0 else pb[n].rotation_quaternion.slerp(v, k)

def shape(P, side, name):
    """the fingers of a free-hand shape of the kit ('open', 'relaxed', 'tense', 'fist', 'point'), still, read once"""
    import human
    C = P.setdefault('_hx_shape', {})
    if (side, name) not in C:
        keep = fingers(P, side); old = human.ALIVE; human.ALIVE = 0.0
        try: human.hand_shape(P, side, name)
        finally: human.ALIVE = old
        C[(side, name)] = fingers(P, side); set_fingers(P, side, keep)
    return C[(side, name)]

def to_body(P, p):
    """a point (or f(t) -> world point) in the figure's body space (the space of the kit's holds), from the root as it is
    posed now. A plain point is a world point, or for a figure parented to a bus the bus's own (act.to_world; an Actor's
    space= says otherwise)."""
    import human
    return human._body_mw(P).inverted() @ act.to_world(P, p, None, P.get('_space'))

def _space_m(P):
    """the matrix that takes this figure's plain points to the world (None = they are world points)"""
    o = act.space_of(P, P.get('_space')); return None if o is None else o.matrix_world.copy()

# ---------------------------------------------------------------- the body underneath
def stand(P, at=(0, 0), face=0.0, take='113_21_stand', a=0.0, b=None, head=0.2, arms=20.0, mirror=False, span=None, still=1.0):
    """a captured standing take (slow sway, live arms; still = how far the actor's restless rocking is calmed, act.settle) on a spot: Motion, second 0 = second a of the take.
    Takes in motions/takes: '113_21_stand' (shifts weight every 2-3 s, knees soft, feet 20 cm apart, arms hang all
    10.4 s: the default), 'wait_18_08' (quiet for its first 6 s only), '111_28_stand' (feet 40 cm apart and the hands go
    to the hips from second 2: not for a calm passenger). The captured head is calmed (head = share kept) so act.Gaze
    decides where she looks; span = (from, to) seconds of the take to use (a and b count inside it); the arms are kept within `arms` degrees of hanging (calm_arms; 0 = as captured)."""
    L = act.Geom(P).leg; m = act.load(take); m = calm_arms(m, arms) if arms else m
    if span: m = m.cut(*span)                                       # the quiet part of a take that also has acting in it
    if mirror: m = m.mirror()                                       # a second person from the same take: mirrored, another start
    while b is not None and b > m.seconds + 1e-6: m = _there_and_back(m)   # longer than the take: it plays on backwards (standing reads the same)
    m = act.settle(calm_head(m.cut(a, b), head), still)
    if still > 0.0: import meet; m = meet._breathe(m, P)            # what is left to see on somebody who stands still: the breath
    if arms: import meet; m = meet.arms_loose(m, 0.65)              # an idle arm: loose at the side, elbow soft, fingers shut (act._hang)
    return m.place((at[0] / L, at[1] / L), face, at=0.0)

def _there_and_back(m):
    r = m._map(lambda v: np.concatenate([v, v[-2::-1]])); r.marks = dict(m.marks); return r

def calm_arms(m, deg=20.0, sides='lr'):
    """the arms simply hang: each arm part stays within deg of the way it hangs in this take (the sway and the small
    swings stay, a hand that goes to the hip, behind the back or up to the head does not). The hanging direction is
    read from the whole take (the frames where the forearm points down), so cut the take after this."""
    m = m.copy(); hz = act.qyaw(m.heading()); hi = act.qinv(hz); lim = math.radians(deg); s0 = 0.6 * lim
    for sd in sides:
        low = act.qrot(hi, m.d['lowerarm_' + sd]); hang = low[:, 2] < -0.80
        for b in ('upperarm_', 'lowerarm_', 'hand_', 'palm_'):
            v = act.qrot(hi, m.d[b + sd])
            if hang.sum() >= max(10, 0.15 * m.n): ref = np.median(v[hang], axis=0)
            else: ref = {'u': (0.0, 0.10 * SG[sd], -1.0), 'l': (0.16, 0.04 * SG[sd], -1.0), 'h': (0.14, -0.05 * SG[sd], -1.0), 'p': (0.0, -SG[sd], 0.0)}[b[0]]
            ref = np.asarray(ref, float); ref /= np.linalg.norm(ref)
            if b == 'palm_': ref = np.median(v[hang], axis=0) if hang.sum() >= 10 else ref; ref /= np.linalg.norm(ref)
            c = np.clip(v @ ref, -1.0, 1.0); ang = np.arccos(c)
            new = np.where(ang <= s0, ang, s0 + (lim - s0) * np.tanh((ang - s0) / (lim - s0)))
            ax = v - c[:, None] * ref; ax /= np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-9)
            v2 = np.cos(new)[:, None] * ref + np.sin(new)[:, None] * ax
            m.d[b + sd] = act.qrot(hz, v2)
    return m

def calm_head(m, k=0.2):
    """keep only share k of what the captured head does against the chest: an actor who looks round the studio (113_21:
    50 degrees to the side with a tilt) would fight every act.Gaze put on top"""
    m = m.copy(); c = m.q['spine_03']
    for b, kb in (('neck_01', k), ('head', k)):
        rel = act.qmul(act.qinv(c), m.q[b]); m.q[b] = act.qfix(np.array([act.qmul(c[i], act._pow(rel[i], kb)) for i in range(m.n)]))
    return m

def body(m, P, t0, rise=0.5, hold=1.0, fall=0.7, turn=0.0, lean=0.0, tip=0.0, shift=(0.0, 0.0), drop=0.0):
    """a body cue on top of a Motion (before act.Performance): from t0 it comes in over `rise`, stays `hold`, goes
    over `fall`. turn / lean / tip = chest degrees (to its left / forward / towards its right shoulder; the spine
    shares it), shift = pelvis metres (forward, to its left; the feet stay), drop = pelvis metres down.
    Give the cue a start 0.1-0.3 s before the hand's: the trunk leads a reach."""
    n = m.n; t = np.arange(n) / act.FPS; e = np.array([env(x, t0, rise, hold, fall) for x in t]); L = act.Geom(P).leg
    for ax, deg in (((0, 0, 1), turn), ((0, 1, 0), lean), ((1, 0, 0), tip)):
        if deg: m = m.add_turn('chest', ax, deg * e)
    if shift[0] or shift[1] or drop:
        m = m.copy(); h = m.heading(); c, s = np.cos(h), np.sin(h); p = m.pos['pelvis']
        p[:, 0] += (c * shift[0] - s * shift[1]) * e / L; p[:, 1] += (s * shift[0] + c * shift[1]) * e / L; p[:, 2] -= drop * e / L
    return m

# ---------------------------------------------------------------- a kit hold, its finger fit made once
class Kept:
    """hold = Kept(P, 'r', lambda: human.hold_card(P, 1.0, aim=0.0), prop=P['card']); hold() poses the arm every frame
    and puts the kept fingers on: the grip fit runs once (hold.fit(), on still fingers), so a frame costs the arm only
    and the fingers can never tip between two answers. hold.q = the kept finger rotations."""
    def __init__(self, P, side, fn, prop=None):
        self.P = P; self.side = side; self.fn = fn; self.prop = prop; self.q = None

    def fit(self):
        import human
        old = human.ALIVE; human.ALIVE = 0.0
        try: self.fn()
        finally: human.ALIVE = old
        _upd(); self.q = fingers(self.P, self.side)
        if self.prop is not None: self.P.setdefault('grasp_placed', set()).add(self.prop.name)
        return self

    def arm(self):
        """the arm only (the fingers stay as they are)"""
        k = self.P.setdefault('_kept', {}); k[self.side] = True
        try: self.fn()
        finally: k.pop(self.side, None)

    def __call__(self):
        if self.q is None: self.fit()
        self.arm(); set_fingers(self.P, self.side, self.q)

# ---------------------------------------------------------------- fingers that lie round a thing the way real ones do (23 Dec 2026, grips)
# The kit's grip fit (grasp.py) closes each finger by itself until it touches: on a phone turned in the palm that left the index
# bent BACK 49 degrees at the knuckle and straight, the little finger folded 109 degrees, 16 mm of air under both, and gaps between
# all of them. Here the whole hand is solved at once: every finger wants its natural bend (WRAP: knuckle, middle joint, end joint in
# degrees on top of the rest pose, a cascade from index to little finger), lies against its neighbour, has the pad of its end joint on the
# thing, no skin inside it, and the thing itself may settle a few millimetres and degrees in the hand (a hollow palm, not a flat board).
WRAP = dict(
    phone=dict(fing={'index': (16, 30, 15), 'middle': (22, 38, 20), 'ring': (27, 44, 23), 'pinky': (30, 50, 25)}, sig={'index': (12.0, 6.0, 5.0, 5.0)},
               move=(6.0, 7.0, 6.0), turn=(3.0, 8.0, 12.0), palm=4.0, lift=0.008, thumb=dict(inset=0.026), on=('index', 'middle', 'ring', 'pinky')),       # people: index and middle carry its back, ring and little finger bent round the far edge / under the lower one (Le et al., MobileHCI 2016 and CHI 2018)
    key=dict(fing={'index': (36, 54, 26), 'middle': (48, 77, 38), 'ring': (54, 83, 41), 'pinky': (58, 85, 42)}, sig=dict({f: (9.0, 11.0, 8.0, 10.0) for f in ('middle', 'ring', 'pinky')}, index=(0.2, 0.2, 0.2, 0.5)), on=()),      # under a pinched card: a loose fist, each finger a little further in than the one before, side by side
)
WRAP_ON = True                              # False = the fits of rounds 1-7 (to compare)
def _hand_np(P, side):
    """this hand's skin as numbers, once: per finger its three bones (rest offsets, bend and spread axes, lengths, thickness) and the skin points that move with them"""
    import grasp
    from mathutils import Vector
    C = P.setdefault('_hx_np', {})
    if side in C: return C[side]
    keep = fingers(P, side); set_fingers(P, side, shape(P, side, 'relaxed')); _upd(); S = grasp.samples(P, side, per_bone=240); set_fingers(P, side, keep); _upd()
    B = P['arm'].data.bones; M4 = lambda m: np.array(m, dtype=float); s_ = '_' + side; H = {'bones': {}, 'len': B['hand' + s_].length}; Mc = S['_Mcur']; hz = B['hand' + s_].matrix_local.to_3x3().col[2]
    for f in grasp.FINGERS + ('thumb',):
        ns = ['%s_0%d%s' % (f, j, s_) for j in (1, 2, 3)]; ax = [np.array(grasp._curl_axis(P, n, side)) for n in ns]
        zl = np.array((B[ns[0]].matrix_local.to_3x3().inverted() @ hz).normalized()) * (1.0 if side == 'r' else -1.0)
        pts = []
        for j, n in enumerate(ns):
            wl = S.get(n, []); fix = np.zeros((len(wl), 3)); W = np.zeros((3, len(wl))); Lc = np.zeros((3, len(wl), 3))
            for i, w3 in enumerate(wl):
                for b, w, loc in w3:
                    if b in ns: k = ns.index(b); W[k, i] = w; Lc[k, i] = tuple(loc)
                    else: fix[i] += w * np.array(Mc[b] @ loc)
            own = Lc[j]; up = np.cross(ax[j], (0.0, 1.0, 0.0)); up = up if up @ np.array((B[n].matrix_local.to_3x3().inverted() @ hz)) > 0 else -up
            r = float(np.median(np.hypot(own[:, 0], own[:, 2]))) if len(wl) else 0.008
            pad = (own @ up > 0.35 * r) & (own[:, 1] > 0.25 * B[n].length) & (own[:, 1] < 0.95 * B[n].length)
            pts.append(dict(fix=fix, W=W, L=Lc, pad=pad, r=r))
        xl = np.array((B[ns[0]].matrix_local.to_3x3().inverted() @ B['hand' + s_].matrix_local.to_3x3().col[0]).normalized())
        H[f] = dict(xl=xl, names=ns, rel=[M4(grasp._rel(P, n)) for n in ns], ax=ax, zl=zl, len=[B[n].length for n in ns], pts=pts)
    H['palm'] = np.array([tuple(sum((w * (Mc[b] @ loc) for b, w, loc in wl), Vector())) for wl in S.get('hand' + s_, [])])
    C[side] = H; return H

def phone_home(P, side):
    """the phone where every wrapped hold starts from, worked out from this hand's bones only (human.add_phone's place, turned and slid as in PALM), so the
    grip never depends on what an earlier fit or shot did with it"""
    import human
    from mathutils import Matrix, Vector
    ph = P['ph']; B = P['arm'].data.bones; b = B['hand_' + side]; k = human._hand_k(P, side); sx = 1 if side == 'r' else -1
    y = (b.matrix_local.inverted() @ B['middle_03_' + side].head_local).y + 0.004 - human.PHONE[0] / 2; a = R(-90.0 + PALM['turn'] * sx); d = PALM['along'] * k
    ph.location = Vector((-math.sin(a) * d, y - b.length + math.cos(a) * d, human.GRIP_Z)); ph.rotation_euler = Matrix.Rotation(a, 3, 'Z').to_euler(); ph['afk_grip'] = (-math.sin(a) * d, math.cos(a) * d, 0.0, PALM['turn']); _upd()

def _rot(ax, a):
    c, s = math.cos(a), math.sin(a); x, y, z = ax; C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s, 0], [y * x * C + z * s, c + y * y * C, y * z * C - x * s, 0], [z * x * C - y * s, z * y * C + x * s, c + z * z * C, 0], [0, 0, 0, 1.0]])

def _finger_np(F, p):
    """p = (knuckle, middle, end joint, spread) degrees -> (skin points per segment, joints of the finger's axis) in the hand bone's frame"""
    a = np.radians(p)
    if F['names'][0].startswith('thumb'): a = np.array((a[1], a[2], a[3], a[0])); M = F['rel'][0] @ _rot(F['xl'], a[0]) @ _rot(F['zl'], a[3])      # a thumb: p = (swing, flat, j2, j3) as human._thumb_set has them
    else: M = F['rel'][0] @ _rot(F['zl'], a[3]) @ _rot(F['ax'][0], a[0])
    Ms = [M]
    for j in (1, 2): M = M @ F['rel'][j] @ _rot(F['ax'][j], a[j]); Ms.append(M)
    out = []
    for s in F['pts']:
        q = s['fix'].copy()
        for k in range(3): q += s['W'][k][:, None] * (s['L'][k] @ Ms[k][:3, :3].T + Ms[k][:3, 3])
        out.append(q)
    J = [m[:3, 3] for m in Ms] + [Ms[2][:3, 3] + Ms[2][:3, 1] * F['len'][2]]
    return out, J

def _seg_d(p, J):
    """distance from a point to a finger's axis"""
    best = 1.0
    for a, b in zip(J[:-1], J[1:]):
        d = b - a; u = min(1.0, max(0.0, float((p - a) @ d / max(d @ d, 1e-12)))); best = min(best, float(np.linalg.norm(p - a - d * u)))
    return best

def _lm(f, x, lo, hi, step, n=40, lam=1e-2):
    """a small least-squares descent (numbers only, the same answer every time)"""
    r = f(x); c = r @ r
    for _ in range(n):
        J = np.empty((len(r), len(x)))
        for i in range(len(x)): y = x.copy(); y[i] += step[i]; J[:, i] = (f(y) - r) / step[i]
        A = J.T @ J; g = J.T @ r; ok = False
        for _ in range(6):
            y = np.clip(x - np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), g), lo, hi); ry = f(y); cy = ry @ ry
            if cy < c: ok = True; break
            lam *= 5.0
        if not ok: break
        done = c - cy < 1e-4 * c; x, r, c = y, ry, cy; lam = max(lam * 0.3, 1e-6)
        if done: break
    return x, c

def _bone_q(F, p):
    """the pose of one finger or thumb (degrees, as _finger_np takes it) as bone rotations"""
    from mathutils import Quaternion
    a = [R(float(v)) for v in p]
    if F['names'][0].startswith('thumb'): return {F['names'][0]: Quaternion(F['xl'], a[1]) @ Quaternion(F['zl'], a[0]), F['names'][1]: Quaternion(F['ax'][1], a[2]), F['names'][2]: Quaternion(F['ax'][2], a[3])}
    return {F['names'][0]: Quaternion(F['zl'], a[3]) @ Quaternion(F['ax'][0], a[0]), F['names'][1]: Quaternion(F['ax'][1], a[1]), F['names'][2]: Quaternion(F['ax'][2], a[2])}

THUMB_LO, THUMB_HI, THUMB_ST = np.array((-75.0, -75.0, -8.0, -12.0)), np.array((45.0, 60.0, 55.0, 60.0)), np.array((0.2,) * 4)
THUMB_WANT, THUMB_SIG = np.array((-20.0, -20.0, 14.0, 14.0)), np.array((30.0, 30.0, 11.0, 11.0))       # at ease: both end joints a little bent
def _thumb_res(F, p, T, R_, half, corner, tg, up, sy=0.8, margin=0.0022, want=None):
    """what is wrong with thumb pose p over a glass (T, R_ = the prop in the hand): pad at tg (across, along: metres from the glass's middle; None = wherever
    it is easiest along it), `up` metres over it, no skin in the prop, both end joints a little bent. In numbers for _lm."""
    import grasp
    Q, J = _finger_np(F, p); q = (Q[2] - T) @ R_; c = (J[2] + 0.62 * (J[3] - J[2]) - T) @ R_
    into = sum(float(np.sum(np.minimum(grasp._np_sd_phone((s - T) @ R_, half, corner) - m, 0) ** 2)) for s, m in zip(Q, (margin, margin, min(margin, up))))      # (the pad itself may touch)
    r = list((p - (THUMB_WANT if want is None else want)) / THUMB_SIG) + [2.0 * math.sqrt(into) * 1000, (float(q[:, 2].min()) - half[2] - up) * 1000 / 0.7]
    return r + [(c[0] - tg[0]) * 1000 / 2.0, (c[1] - tg[1]) * 1000 / (sy * 2.5) if tg[1] is not None else 0.0]

def wrap(P, side, prop=None, size=(0.01, 0.01, 0.01), kind='phone', corner=0.008, o=None, margin=0.0014):
    """lay this hand's four fingers round a box-shaped prop that already sits roughly right in the hand (see WRAP). Moves the prop a little
    in the hand and sets the fingers (not the thumb, not the arm). prop None = only the fingers' own shape (WRAP['key']: the hand under a pinched card). -> {'q': {bone: rotation}, 'pose': {finger: degrees}, 'move': mm / degrees,
    'gap': mm of air per finger, 'in': mm of skin inside}. Work it out once per figure, hand and prop, and keep it."""
    import grasp
    from mathutils import Matrix, Quaternion, Vector
    o = dict(WRAP[kind], **(o or {})); H = _hand_np(P, side); fs = list(o['fing']); L = H['len']; half = np.array(size) * 0.5; k = P['leg'] / 0.9; th = o.get('thumb') if prop is not None else None; nf = 6 + 4 * len(fs); sx = 1.0
    if prop is None: o = dict(dict(move=(0.01,) * 3, turn=(0.01,) * 3, lift=0.0), **o)
    R0 = np.eye(3) if prop is None else np.array(prop.rotation_euler.to_matrix()); T0 = np.zeros(3) if prop is None else np.array(prop.location) + np.array((0.0, L, 0.0)); T0 = T0 + np.array((0, 0, o['lift'])) * k
    pri = np.array([list(o['fing'][f]) + [0.0] for f in fs], dtype=float); sig = np.array([o.get('sig', {}).get(f, (9.0, 11.0, 8.0, 5.0)) for f in fs]); free = np.array([m for m in o['move']] + [t for t in o['turn']])
    def prop_at(v): return T0 + v[:3] * 0.001, R0 @ _rot((0, 0, 1.0), math.radians(v[3]))[:3, :3] @ _rot((0, 1.0, 0), math.radians(v[4]))[:3, :3] @ _rot((1.0, 0, 0), math.radians(v[5]))[:3, :3]
    def sd(p, T, R_): return np.full(len(p), margin) if prop is None else grasp._np_sd_phone((p - T) @ R_, half, corner)
    if th: tb = R0.T @ (H['thumb']['rel'][0][:3, 3] - T0); sx = 1.0 if tb[0] > 0 else -1.0
    def res(x, s=1.0, info=None):
        v = x[:6]; T, R_ = prop_at(v); r = list(v / free); A = []
        dp = sd(H['palm'], T, R_); r += [2.0 * math.sqrt(float(np.sum(np.minimum(dp - off[0], 0) ** 2))) * 1000, max(0.0, float(dp.min()) - margin) * 1000 / o.get('palm', 1.5)]
        for i, f in enumerate(fs):
            p = x[6 + 4 * i:10 + 4 * i]; Q, J = _finger_np(H[f], p); A.append(J); r += list((p - pri[i] * np.array((s, s, s, 1.0))) / sig[i]); r.append((p[2] + 5 - 0.55 * (p[1] + 7)) / 9.0)
            d = np.concatenate([sd(q, T, R_) for q in Q]); r.append(2.0 * math.sqrt(float(np.sum(np.minimum(d - off[0], 0) ** 2))) * 1000)
            pd = float(sd(Q[2] if f == 'pinky' else Q[2][H[f]['pts'][2]['pad']], T, R_).min()); r.append((pd - margin) * 1000 / 0.8 if f in o['on'] else 0.0)
            if info is not None: info[f] = (round(pd * 1000, 1), round(float(d.min()) * 1000, 1))
        for i in range(len(fs) - 1):
            a, b = H[fs[i]], H[fs[i + 1]]
            for (g, h, ja, jb) in ((a, b, A[i], A[i + 1]), (b, a, A[i + 1], A[i])):
                for j, u in ((1, 0.6), (2, 0.5)):
                    q = ja[j] + (ja[j + 1] - ja[j]) * u; e = (_seg_d(q, jb) - 0.92 * (g['pts'][j]['r'] + h['pts'][j]['r'])) * 1000; r.append(e / 0.8 if e < 0 else e / 3.5)
        if th: r += _thumb_res(H['thumb'], x[nf:nf + 4], T, R_, half, corner, (sx * (half[0] - th['inset']), None), off[0] - 0.0006)
        return np.array(r)
    lo = np.array([-25.0] * 6 + [-13, 0, 0, -16] * len(fs)); hi = np.array([25.0] * 6 + [82, 105, 72, 16] * len(fs)); st = np.array([0.05] * 6 + [0.2] * (4 * len(fs)))
    if th: lo, hi, st = np.concatenate([lo, THUMB_LO]), np.concatenate([hi, THUMB_HI]), np.concatenate([st, THUMB_ST])
    best = None; off = [0.0019]
    for y0 in ((0.0, -9.0, -18.0) if prop is not None else (0.0,)):            # a hand can settle in more than one way: from three places along the palm, the easiest one is kept
        x = np.concatenate([(0.0, y0, 0.0, 0.0, 0.0, 0.0), (pri * np.array((0.2, 0.2, 0.2, 1.0))).ravel(), np.array((-10.0, 25.0, 5.0, 5.0)) if th else np.zeros(0)])
        for s in (0.3, 0.55, 0.8, 1.0): x, c = _lm(lambda y: res(y, s), x, lo, hi, st, n=14 if s < 1 else 40)
        if best is None or c < best[1]: best = (x, c)
    x, c = best
    for again in range(6):                                     # looked at on the real skin: while a triangle of it still meets the prop, once more with a little more air
        info = {}; res(x, 1.0, info); T, R_ = prop_at(x[:6])
        if prop is not None: prop.location = Vector(T) - Vector((0.0, L, 0.0)); prop.rotation_euler = Matrix(R_.tolist()).to_euler()
        q = {}
        for i, f in enumerate(fs): q.update(_bone_q(H[f], x[6 + 4 * i:10 + 4 * i]))
        if th: q.update(_bone_q(H['thumb'], x[nf:nf + 4])); info['thumb'] = (round(float(sd(_finger_np(H['thumb'], x[nf:nf + 4])[0][2], T, R_).min()) * 1000, 1),) * 2
        set_fingers(P, side, q); _upd()
        if prop is not None: P.setdefault('grasp_placed', set()).add(prop.name)
        ms = grasp._meshes([prop]) if prop is not None else []
        if not ms or again == 5 or not grasp.check(P, ms, side)['hits']: break
        off[0] += 0.0003; x, c = _lm(lambda y: res(y, 1.0), x, lo, hi, st, n=25)
    return dict(q=q, thumb=x[nf:].copy(), sx=sx, pose={f: tuple(round(float(v)) for v in x[6 + 4 * i:10 + 4 * i]) for i, f in enumerate(fs + (['thumb'] if th else []))}, move=tuple(round(float(v), 1) for v in x[:6]), gap={f: v[0] for f, v in info.items()}, inside={f: v[1] for f, v in info.items()}, cost=round(float(c), 1))

# ---------------------------------------------------------------- the trouser pocket
POCKET = dict(fwd=0.035, out=0.026, down=-0.02, fy=(0.07, -0.60, 1.0), pz=(-0.57, -0.82, 0.0),           # in: wrist from the hip joint; fingers; palm (on the thigh's front)
              fwd0=0.085, out0=0.105, down0=-0.10, fy0=(0.18, -0.12, 1.0), pz0=(-0.25, -0.97, 0.0),       # at the opening, hand out
              elbow=(-0.50, 0.20, -0.30))
def pocket(P, side='r', depth=1.0, o=None):
    """the hand at its own side's trouser pocket: depth 1 = in (wrist at the hip side, bent, the fingers down inside the
    cloth), 0 = out, a hand's length above it. Sizes are from the hip joint along the thigh, scaled with the leg."""
    import human
    from mathutils import Vector
    o = dict(POCKET, **(o or {})); M = P['_M']; sg = SG[side]; k = P['leg'] / 0.71; u = ss(depth)
    hip = M['thigh_' + side].translation; dn = (M['calf_' + side].translation - hip).normalized()
    fw = Vector((1, 0, 0)); fw = (fw - dn * fw.dot(dn)).normalized(); out = dn.cross(fw) * -sg; out = out if out.y * sg > 0 else -out
    mix = lambda a, b: a + (b - a) * u
    def v3(c): return fw * c[0] + out * c[1] + dn * c[2]
    w = hip + (fw * mix(o['fwd0'], o['fwd']) + out * mix(o['out0'], o['out']) + dn * mix(o['down0'], o['down'])) * k
    r0 = human._frame(v3(o['fy0']), v3(o['pz0'])); r1 = human._frame(v3(o['fy']), v3(o['pz']))
    P.setdefault('_in', {})[side] = tuple(hip + (fw * o['fwd'] + out * o['out'] + dn * o['down']) * k)      # clear.py: a hand in here is meant to be inside
    sh = human._torso(P, P['rest']['upperarm_' + side]); e = o['elbow']
    human._arm_to(P, side, w, human._mix_r(r0, r1, u), Vector((e[0], sg * e[1], sh.z + e[2])))

def in_thigh(P, obj, side='r', down=0.20, fwd=0.0, out=0.0, small=0.12):
    """a resting place for Prop.plan: the prop lies inside the thigh of `side` (its long side along the leg, its flat side
    to the front), where no camera sees it: what is in a pocket is not seen. It follows the leg. The hand that goes into
    the pocket takes it from there under the cloth."""
    import human
    from mathutils import Vector, Matrix
    def f():
        M = P['_M']; sg = SG[side]; k = P['leg'] / 0.71; hip = M['thigh_' + side].translation; dn = (M['calf_' + side].translation - hip).normalized()
        fw = Vector((1, 0, 0)); fw = (fw - dn * fw.dot(dn)).normalized(); o = fw.cross(dn)
        W = human._body_mw(P) @ (Matrix.Translation(hip + (dn * down + fw * fwd + o * (out * sg)) * k) @ Matrix((o, dn, -fw)).transposed().to_4x4())
        _upd(); par = obj.matrix_world @ obj.matrix_basis.inverted(); obj.matrix_basis = par.inverted() @ W
    f.small = small                                 # drawn at this size there (a thigh is not much wider than a phone), full size by the time the hand has it
    return f

def outside(P, obj, grow=0.0):
    """share of a prop's corners that show outside the figure's own body and clothes (0 = hidden inside): a check for a
    pocket pose, not for every frame"""
    import bpy
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    for p in pts:
        best = None
        for o in P['own']:
            oe = o.evaluated_get(dg); iw = oe.matrix_world.inverted(); ok, loc, nrm, _ = oe.closest_point_on_mesh(iw @ p)
            if ok:
                d = (iw @ p - loc); s = d.dot(nrm)
                if best is None or d.length < best[0]: best = (d.length, s)
        if best is None or best[1] > -grow: n += 1
    return n / len(pts)

# ---------------------------------------------------------------- the one prop
def _home(P, obj, key='raw'):
    """how this prop sits in the hand before an action is built (kept the first time, put back every later time): an
    earlier actor may have left it lying in a pocket or a tray"""
    H = P.setdefault('_hx_home', {}); k = (obj.name, key)
    if k in H: obj.matrix_basis = H[k].copy()
    else: H[k] = obj.matrix_basis.copy()
    _upd()

class Prop:
    """a prop the kit parented to a hand bone (add_card, add_phone), which can also rest somewhere else. plan = [(second,
    where)], where = 'hand' | a function that poses the hand the way it holds the prop THERE (the prop rests where that
    hold would have it: in the pocket before the hand comes, so the switch is exact) | a world Matrix (lying on a tray:
    it stays still; the last millimetres between the tray and the grip that takes it are closed over `ease` seconds from
    the moment of contact)."""
    def __init__(self, P, obj, side, style='show', plan=(), ease=0.12):
        self.P = P; self.obj = obj; self.side = side; self.style = style; self.plan = sorted(plan, key=lambda k: k[0]); self.ease = ease
        self.basis = obj.matrix_basis.copy(); self.alt = None; self.turn = lambda t: 1.0

    def keep(self): self.basis = self.obj.matrix_basis.copy()        # after the grip fit placed it in the hand
    def regrip(self, alt, turn):
        """a second way the prop sits in the hand (alt = its matrix in the hand bone, as obj.matrix_basis) and turn(t) ->
        0 (alt) .. 1 (the kit's grip): a phone lies along the fingers in the pocket and is settled into the palm on the
        way up. Resting places given as a hold are read with alt."""
        self.alt = alt; self.turn = turn
    def home(self): self.obj.matrix_basis = self.basis.copy()        # in the hand (the kit's holds read it there)

    def where(self, t):
        cur = 'hand'; t0 = -1e9; prev = 'hand'
        for s, w in self.plan:
            if s <= t: prev = cur; cur = w; t0 = s
        return cur, prev, t0

    def rest(self, t):
        """before the arms are posed: the world matrix this frame's resting place gives (None = in the hand)"""
        cur, prev, t0 = self.where(t); out = []; self.t = t; self._s = (getattr(cur, 'small', 1.0), getattr(prev, 'small', 1.0))
        for w in (cur, prev if t - t0 < self.ease else None):
            if w is None or isinstance(w, str): out.append(None)
            elif callable(w):
                if self.alt is not None and not getattr(w, 'own', False): self.obj.matrix_basis = self.alt.copy()
                w(); _upd(); out.append(self.obj.matrix_world.copy()); self.home()
            else: S = _space_m(self.P); out.append(w.copy() if S is None else S @ w)          # (a resting place is a plain point: on a bus, the bus's own)
        return out, (t - t0) / self.ease if self.ease > 0 else 1.0

    def place(self, rest):
        """after the arms are posed"""
        (cur, prev), u = rest; held = cur is None and (prev is None or u >= 1.0)       # not yet "held" while it comes to the hand
        H = self.P.setdefault('held', {})
        k = 1.0 if self.alt is None else self.turn(self.t)
        if held and k >= 0.999: H[self.side] = ([self.obj], self.style)      # in the pocket and while it is settled into the palm the fingers lie along it and move: no fixed grip yet
        else: H.pop(self.side, None)
        if k < 1.0: self.obj.matrix_basis = _mix4(self.alt, self.basis, k)          # how it sits in the hand now
        if cur is None and (prev is None or u >= 1.0): return
        _upd(); o = self.obj; par = o.matrix_world @ o.matrix_basis.inverted(); hand = o.matrix_world.copy()
        a = hand if prev is None else prev; b = hand if cur is None else cur
        W = b if u >= 1.0 else _mix4(a, b, ss(u)); k = 1.0 if u >= 1.0 else ss(u); sc = self._s[1] + (self._s[0] - self._s[1]) * k
        if sc != 1.0:
            from mathutils import Matrix
            W = W @ Matrix.Scale(sc, 4)
        o.matrix_basis = par.inverted() @ W

def _mix4(a, b, k):
    from mathutils import Matrix
    return Matrix.Translation(a.translation.lerp(b.translation, k)) @ a.to_quaternion().slerp(b.to_quaternion(), min(max(k, 0.0), 1.0)).to_matrix().to_4x4()

# ---------------------------------------------------------------- an arm over time
class Arm:
    """a time line of arm poses for one arm. arm.to(t, dur, pose, ...): from second t the arm goes, over dur, from
    wherever it is to `pose` (a function that poses this arm: a Kept hold, pocket, any kit hold; None = back to what
    the body does). Moves may overlap (start the next before the last has arrived: no stop between them).
    lift: the wrist's arc (m). open: 0..1 how far the fingers open on the way (most at 70 %, shut on arrival).
    grip: (a, b) shares of the move between which the fingers go from the old shape to the new one.
    curve: share of time -> share of the way (default act.bell: fastest at a third, long arrival)."""
    def __init__(self, P, side): self.P = P; self.side = side; self.segs = []; self.base = None

    def to(self, t, dur, pose=None, lift=0.03, elbow=None, open=0.0, grip=(0.0, 1.0), curve=None):
        self.segs.append(dict(t=t, dur=dur, pose=pose, lift=lift, elbow=elbow, open=open, grip=grip, curve=curve or act.bell))
        self.segs.sort(key=lambda g: g['t']); return self

    def out(self, t):
        """0..1: how far this hand is from hanging at second t (what the other arm answers to)"""
        x = 0.0
        for g in self.segs:
            if t > g['t']: x += ((0.0 if g['pose'] is None else 1.0) - x) * g['curve'](min((t - g['t']) / g['dur'], 1.0))
        return x

    def _state(self, fn):
        if fn is None: return self.base
        fn(); return act.arm_state(self.P, self.side)

    def pose(self, t):
        P = self.P; s = self.side
        if self.base is None: self.base = act.arm_state(P, s)
        on = [g for g in self.segs if t > g['t']]
        if not on: return
        done = [i for i, g in enumerate(on) if t >= g['t'] + g['dur']]; i0 = done[-1] if done else -1
        cur = self._state(on[i0]['pose']) if i0 >= 0 else self.base; live = on[i0 + 1:]
        if not live:
            if on[i0]['pose'] is None: act.set_arm(P, cur, cur, 1.0)
            return
        for g in live:
            B = self._state(g['pose']); u = (t - g['t']) / g['dur']; k = g['curve'](u); a, b = g['grip']
            act.set_arm(P, cur, B, k, _soft(ramp(u, a, b)), g['lift'], g['elbow'])
            if g['open'] > 0: set_fingers(P, s, shape(P, s, 'open'), g['open'] * math.sin(math.pi * min(1.0, u) ** 1.7) ** 2)
            if g is not live[-1]: cur = act.arm_state(P, s)

# ---------------------------------------------------------------- one figure, everything in the right order
class Actor:
    """the performance underneath, then the arms, the props, last the eyes: a.pose(t) for any frame in any order.
    a.arm('r') -> Arm; a.props (list of Prop); a.gaze (act.Gaze or None); a.extra (functions f(t) run after the arms,
    e.g. a thumb); a.marks {name: second}. An arm with nothing to do lives by itself (act.free_arm: a.idle = 'lr', the sides it may
    take; '' = the take's own arms) and answers what the other one does; a hand that has worked goes back to it."""
    def __init__(self, P, motion, space=None, perf=None, **kw):
        self.P = P; self.space = space; self.pf = perf or act.Performance(P, motion, **kw); self.arms = {}; self.props = []; self.gaze = None; self.extra = []; self.marks = {}; self.idle = 'lr' if perf is None else ''
        self.pre = []                                              # functions f(t) run on the body's own pose, before the arms (e.g. fingers that carry a card)
        self.after = []                                            # functions f(t) run after the gaze (a nod)

    def arm(self, side):
        if side not in self.arms: self.arms[side] = Arm(self.P, side)
        return self.arms[side]

    @property
    def seconds(self): return self.pf.seconds

    def body_only(self, t):
        self.P['_space'] = self.space                              # how plain points are read while this actor poses (to_body)
        for p in self.props: p.home()
        self.pf.pose(self.P, t); _upd()

    def pose(self, t):
        P = self.P; self.body_only(t)
        for s in self.idle: o = self.arms.get('r' if s == 'l' else 'l'); act.free_arm(P, s, t, drive=o.out if o is not None else None)
        for f in self.pre: f(t)
        for a in self.arms.values(): a.base = act.arm_state(P, a.side)
        rest = [p.rest(t) for p in self.props]
        for a in self.arms.values():
            if rest: act.set_arm(P, a.base, a.base, 1.0)              # a prop's resting place was asked with this arm
            a.pose(t)
        for f in self.extra: f(t)
        for p, r in zip(self.props, rest): p.place(r)
        _upd()
        if self.gaze is not None: self.gaze.pose(P, t)
        for f in self.after: f(t)
        P.pop('_space', None)

def at(obj):
    """a gaze target that follows an object: lambda t -> its world position (as posed this frame)"""
    f = lambda t: tuple(obj.matrix_world.translation)
    f.obj = obj; return f                           # (answer_offer reads from it which card is meant)

at_obj = at                                         # (the actions below call the place on the floor `at`)
_OFFERS = {}                                        # card object's name -> the Actor that holds it out (card_from_pocket): the hand that takes hold of it tells it when

SHOW = dict(up=-0.07, fwd=0.14, out=0.30, tilt=0.2, free=90.0, elbow=(-0.12, 0.30, -0.50))
def show_card(P, to, side='r', name='card', reach=0.72, height=0.0, turn=0.0, o=None):
    """a card held up for someone to read (to = their eyes, world): at chest height in front of its own shoulder, palm and
    print towards their eyes (also up to a taller person's), the elbow low. Like human.hold_card(lift=1), but 9 cm
    higher and aimed at the eyes themselves: under act.py the print then ends about 20 degrees off their eyes instead
    of 55 (measured in take_card; the wrist cannot bend back far enough for a print held square with a level forearm,
    and the arm solver gives way to the side). A pose function like the kit's holds; fingers by the kit's show grip."""
    import human
    from mathutils import Vector
    o = dict(SHOW, **(o or {})); sg = SG[side]; card = P[name]; sh = human._torso(P, P['rest']['upperarm_' + side]); co = human._card_off(P, name)
    tb = to_body(P, to); a = math.atan2(tb.y, tb.x) + turn; d = Vector((math.cos(a), math.sin(a), 0.0))
    C = sh + Vector((o['fwd'], 0.0, o['up'] + height)) + d * (o['out'] * reach) * (P['leg'] / 0.9); z = (tb - C).normalized()
    r3 = human._hand_r(P, name, human._frame(Vector((0, 0, 1)) - d * o['tilt'], z)); e = o['elbow']
    human._arm_to(P, side, C - r3 @ co, r3, Vector((e[0], sg * e[1], sh.z + e[2])), free=(r3 @ Vector((0, 0, 1)), C, o['free']))
    human._grip_card(P, side, name); human._fit(P, side, card, 'show')

OFFER = dict(fwd=0.585, inn=0.09, down=0.27, up=0.80, across=0.45, along=1.0, roll=0.55, free=35.0, elbow=(-0.15, 0.12, -0.60))
FIST = {'middle': (46, 62, 30), 'ring': (56, 66, 32), 'pinky': (62, 66, 34)}      # the fingers under a pinched card: shut, not a flat hand
def shut(P, side, k=1.0, tab=None):
    """the three outer fingers of a key pinch close into the palm (k 0..1), under the index finger that carries the card"""
    import human
    C = P.setdefault('_hx_shape', {}); key = (side, 'shut') if tab is None else (side, 'shut', id(tab))
    if key not in C and tab is None and WRAP_ON:
        keep = fingers(P, side); C[key] = {n: q for n, q in wrap(P, side, kind='key')['q'].items() if not n.startswith('index')}; set_fingers(P, side, keep)
    if key not in C:
        keep = fingers(P, side)
        for f, angs in (tab or FIST).items():
            for j, a in zip((1, 2, 3), angs): human._curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a), side)
        C[key] = {n: q for n, q in fingers(P, side).items() if n.split('_')[0] in (tab or FIST)}; set_fingers(P, side, keep)
    set_fingers(P, side, C[key], k)

def thumb_on(P, side='r', name='card', inn=0.014, over=0.0, lift=0.007):
    """the thumb pad laid ON a pinched card, over the index finger that carries it: the thumb's four angles are solved so
    its tip lies `inn` metres in from the card's near edge, on the face it looks at, and raised until no skin is in the
    card. Worked out once per hand and card (after meet.give_grip) and kept. Returns {bone: rotation}."""
    import human, grasp, itertools
    from mathutils import Vector
    C = P.setdefault('_hx_thumb', {}); key = (side, name, inn, over, lift) + tuple(round(v, 4) for v in P[name].location)      # (a slip held by its lower edge lies elsewhere in the hand than a card by its short end)
    if key in C: return C[key]
    pb = P['arm'].pose.bones; B = P['arm'].data.bones; s_ = '_' + side; card = P[name]; keep = fingers(P, side); _upd()
    size = card.get('afk_size', human.CARD); H = (P['arm'].matrix_world @ pb['hand' + s_].matrix).inverted() @ card.matrix_world
    C0 = H.translation; H3 = H.to_3x3().normalized(); ia = 0 if abs(H3.col[0].y) > abs(H3.col[1].y) else 1; x = H3.col[ia]; n = H3.col[2]      # the card's side that runs along the fingers
    hi = B['hand' + s_].matrix_local.inverted(); root = hi @ B['thumb_01' + s_].head_local; along = x if x.y > 0 else -x      # hand bone: +y = to the fingers
    n = n if n.dot(root - (hi @ B['middle_01' + s_].head_local)) > 0 else -n; wide = n.cross(along)
    names = ['thumb_0%d%s' % (i, s_) for i in (1, 2, 3)]; rel = []; par = B['hand' + s_]
    for nm in names: rel.append(par.matrix_local.inverted() @ B[nm].matrix_local); par = B[nm]
    tail = Vector((0.0, B[names[2]].length * 0.8, 0.0))
    def tip(p):
        human._thumb_set(P, side, dict(swing=p[0], flat=p[1], j2=p[2], j3=p[3])); M = None
        for nm, r in zip(names, rel): A = r @ pb[nm].rotation_quaternion.to_matrix().to_4x4(); M = A if M is None else M @ A
        return M @ tail, (M.to_3x3() @ Vector((0, 1, 0)))
    grid = [(p, tip(p)) for p in itertools.product(range(-60, 41, 10), range(-70, 61, 10), (0, 15, 30, 45), (0, 15, 30))]
    ms = grasp._meshes([card]); hid = card.hide_render; card.hide_render = False; best = None
    for up in (lift, lift + 0.002, lift + 0.004, lift + 0.006):
        tg = C0 - along * (0.5 * size[ia] - inn) + wide * over + n * up
        cost = lambda v: (v[0] - tg).length + 0.004 * (1.0 - v[1].dot((along * 0.8 - n * 0.25 + wide * 0.0).normalized()))
        p, _ = min(grid, key=lambda g: cost(g[1])); p = list(p); c = cost(tip(p)); st = 5.0
        while st > 0.3:
            moved = False
            for i, d in itertools.product(range(4), (-1, 1)):
                q = list(p); q[i] += d * st
                if not (0 <= q[2] <= 60 and -5 <= q[3] <= 50): continue
                cq = cost(tip(q))
                if cq < c - 1e-7: p, c, moved = q, cq, True
            if not moved: st *= 0.5
        e = (tip(p)[0] - tg).length; _upd(); hb = grasp.check(P, ms, side, where=True).get('bones', {}); hits = sum(v for k, v in hb.items() if k.startswith('thumb'))
        got = dict(q={k: pb[k].rotation_quaternion.copy() for k in names}, err=e, hits=hits, up=up, p=tuple(round(v, 1) for v in p))
        if best is None or hits < best['hits']: best = got
        if hits == 0: break
    card.hide_render = hid; set_fingers(P, side, keep); _upd(); P['_hx_thumb_info'] = {k: v for k, v in best.items() if k != 'q'}
    C[key] = best['q']; return C[key]

def pinch(P, side='r', name='card', along='x', open_=0.0):
    """the whole key pinch on this hand's fingers: the card or slip lies on the side of the bent index finger, the thumb
    pad on top of it, the other fingers shut. along = the card's own axis that runs out of the hand ('x' its long side as
    meet.give_grip has it; 'y' for a slip held by its lower edge). open_ 0..1 = thumb lifted, index a little open (just
    before it grips, or after). Fingers and the card's place in the hand; not the arm."""
    import meet
    from mathutils import Matrix, Vector
    card = P[name]; C = P.setdefault('_hx_pin', {}); key = (side, name, along)
    if key not in C:
        g = meet.give_grip(P, side, name); keep = fingers(P, side)
        if (side, name) not in C: C[(side, name)] = card.matrix_basis.copy()                # where give_grip put it
        B0 = C[(side, name)]; M3 = B0.to_3x3(); size = card.get('afk_size', (0.0856, 0.054))
        if along == 'y': f = M3.col[0].copy(); B1 = (M3 @ Matrix.Rotation(-math.pi / 2, 3, 'Z')).to_4x4(); B1.translation = B0.translation + f * (0.5 * (size[1] - size[0]))
        else: B1 = B0
        card.matrix_basis = B1.copy(); set_fingers(P, side, g['q']); shut(P, side); set_fingers(P, side, thumb_on(P, side, name)); _upd()
        q1 = fingers(P, side); wide = {n: (q.slerp(g['open'][n], 0.60 if WRAP_ON else 0.75) if n.startswith('thumb') else q.slerp(g['open'][n], 0.35) if n.startswith('index') else q) for n, q in q1.items()}
        C[key] = (B1.copy(), q1, wide); set_fingers(P, side, keep)
    B1, q1, wide = C[key]; card.matrix_basis = B1.copy(); P.setdefault('grasp_placed', set()).add(card.name)
    set_fingers(P, side, q1 if open_ <= 0 else {n: q.slerp(wide[n], open_) for n, q in q1.items()}); _upd()
    return C[key]

def offer_card(P, to, side='r', name='card', reach=1.0, height=0.0, turn=0.0, open_=0.0, o=None):
    """a card held out for someone to read (to = their eyes, world), the way people do it: the elbow comes a little
    forward of the ribs and stays bent, the forearm points at them just above level, the hand is 25-35 cm in front of the
    body and the card sticks out towards them, pinched by one end between the thumb (on the print) and
    the side of the index finger (meet.give_grip) at waist to lower-chest height, its print tipped up about 45 degrees towards the
    reader, the wrist near neutral. A pose function like the kit's holds.

        hands.offer_card(P, human.eye_world(inspector))"""
    import human, meet
    from mathutils import Vector, Matrix
    o = dict(OFFER, **(o or {})); sg = SG[side]; meet.give_grip(P, side, name); k = P['leg'] / 0.9
    sh = human._torso(P, P['rest']['upperarm_' + side]); tb = to_body(P, to); a = math.atan2(tb.y, tb.x) + turn
    d = Vector((math.cos(a), math.sin(a), 0.0)); inn = Vector((-d.y, d.x, 0.0)) * -sg                  # towards her own middle
    C = sh + (d * (o['fwd'] * reach) + inn * o['inn']) * k + Vector((0.0, 0.0, (height - o['down']) * k))
    z = ((tb - C).normalized() + Vector((0, 0, o['up'])) - inn * o['roll']).normalized()                 # the print: to their eyes, tipped up, rolled a little to her own outside (a palm half up)
    x = inn * o['across'] + d * o['along']; x = (x - z * x.dot(z)).normalized()                         # the card's free end: across and a little forward
    r3 = human._hand_r(P, name, Matrix((x, z.cross(x), z)).transposed()); e = o['elbow']
    human._arm_to(P, side, C - r3 @ human._card_off(P, name), r3, Vector((e[0], sg * e[1], sh.z + e[2])), free=(z, C, o['free']))
    meet._pinch(P, side, name, open_); shut(P, side); set_fingers(P, side, thumb_on(P, side, name)); _upd()

THUMB_R = dict(r=(0.0140, 0.0115, 0.0100))
def _thumb_round(P, side, card, size, field, w, r=None):
    """the thumb round the near side edge of a card that lies in the hand (view_grip): the pad on the front, somewhere in
    field, no part of the thumb nearer the card than its own thickness r. w = the way to the thumb, hand space. Sets the
    fingers; returns (metres the pad misses, metres the thumb still lies too near)."""
    import human, itertools
    from mathutils import Vector
    r = r or THUMB_R['r']; pb = P['arm'].pose.bones; B = P['arm'].data.bones; s_ = '_' + side; H = (P['arm'].matrix_world @ pb['hand' + s_].matrix).inverted() @ card.matrix_world; Ci = H.inverted(); sx = 1 if H.to_3x3().col[0].dot(w) > 0 else -1
    names = ['thumb_0%d%s' % (i, s_) for i in (1, 2, 3)]; rel = []; par = B['hand' + s_]
    for nm in names: rel.append(par.matrix_local.inverted() @ B[nm].matrix_local); par = B[nm]
    hx, hy = size[0] / 2, size[1] / 2; out = lambda v, lo, hi: max(lo - v, 0.0, v - hi)
    def look(p):
        human._thumb_set(P, side, dict(swing=p[0], flat=p[1], j2=p[2], j3=p[3])); M = Ci; near = 0.0
        for k, (nm, m) in enumerate(zip(names, rel)):
            M = M @ m @ pb[nm].rotation_quaternion.to_matrix().to_4x4(); L = B[nm].length
            for u in ((0.4, 0.7, 1.0) if k == 0 else (0.25, 0.5, 0.75, 1.0) if k == 1 else (0.3, 0.6, 0.85)):
                q = M @ Vector((0, L * u, 0)); near = max(near, r[k] - math.sqrt(out(q.x, -hx, hx) ** 2 + out(q.y, -hy, hy) ** 2 + q.z ** 2) if q.z > -0.002 or k == 0 else 0.03 - q.z)
        t = M @ Vector((0, B[names[2]].length * 0.8, 0)); inn, up = hx - sx * t.x, hy + t.y
        return math.sqrt(out(inn, *field[0]) ** 2 + out(up, *field[1]) ** 2 + (t.z - r[2]) ** 2), near
    cost = lambda p: (lambda g: g[0] + 4.0 * max(0.0, g[1]) + 0.00002 * (abs(p[0]) + abs(p[1]) + 0.5 * abs(p[2] - 20) + 0.5 * abs(p[3] - 15)))(look(p))
    P0 = sorted(((cost(p), p) for p in itertools.product(range(-60, 41, 12), range(-70, 61, 13), (0, 20, 40), (0, 25))), key=lambda g: g[0])[:4]; best = None
    for c, p in P0:
        p = list(p); st = 8.0
        while st > 0.3:
            moved = False
            for i, d in itertools.product(range(4), (-1, 1)):
                q = list(p); q[i] += d * st
                if not (-65 <= q[0] <= 45 and -75 <= q[1] <= 65 and 0 <= q[2] <= 60 and -5 <= q[3] <= 60): continue
                cq = cost(q)
                if cq < c - 1e-7: p, c, moved = q, cq, True
            if not moved: st *= 0.5
        if best is None or c < best[0]: best = (c, p)
    return look(best[1])

VIEW = dict(fing={'index': (4, 10, 6), 'middle': (4, 10, 6), 'ring': (4, 12, 7), 'pinky': (28, 40, 16)}, splay=6.0, lean=5.0, thumb=((0.004, 0.026), (0.010, 0.044)), rest=0.0065, rise=0.010)
def view_grip(P, side='r', name='card', o=None):
    """a card held up in front of the open palm, which looks the way the print does (Mads, 24 Dec 2026: "have the car[d]
    covering the palm", "let the pinky be at the bottom left, on the side"): its back against the index, middle and ring
    finger, the little finger bent forward against the far side edge just above the lower corner, the thumb over the near
    side edge. lean = degrees the hand leans out while the card stays level, splay = degrees the little finger is turned
    out in the palm, rest = metres from its bone to the side edge, rise = metres it lies above the lower corner, thumb =
    the field its pad may lie in on the front: metres in from the side edge, metres up from the lower edge. The card tips
    and backs off until no finger is in it, then the fingers close on it. Worked out once per figure, hand, card and lean.
    Fingers and the card's place in the hand; not the arm. Returns dict(q = fingers, hits = skin triangles still in the
    card, err = metres the thumb misses its place)."""
    import human, meet, grasp
    from mathutils import Vector, Matrix
    keep = P.setdefault('_hx_view', {}); key = (side, name, (o or {}).get('lean', VIEW['lean'])); card = P[name]
    if key not in keep:
        o = dict(VIEW, **(o or {})); pb = P['arm'].pose.bones; s_ = '_' + side; old = human.ALIVE; human.ALIVE = 0.0; hid = card.hide_render
        def bend(tab): meet._fingers(P, side, tab, dict(swing=0.0, flat=0.0, j2=0.0, j3=0.0)); human._spread(P, side, 'pinky', o['splay']); _upd()
        try:
            bend(o['fing']); L = pb['hand' + s_].length; size = card.get('afk_size', human.CARD); Hi = pb['hand' + s_].matrix.inverted()
            at_ = lambda b, end='head': Hi @ getattr(pb[b + s_], end)
            pn = at_('index_01').cross(at_('pinky_01')).normalized(); pn = pn if pn.z > 0 else -pn; w = at_('index_01') - at_('ring_01'); t = [at_(f + '_03', 'tail') for f in ('index', 'middle', 'ring')]      # pn = the way the palm looks, w to the thumb
            y0 = sum((a - at_(f + '_01') for a, f in zip(t, ('index', 'middle', 'ring'))), Vector()).normalized(); w = (w - y0 * w.dot(y0)).normalized(); z0 = w.cross(y0); z0 = z0 if z0.dot(pn) > 0 else -z0
            mid = sum(t, Vector()) / 3; pk = [at_('pinky_01'), at_('pinky_02'), at_('pinky_03'), at_('pinky_03', 'tail')]; card.hide_render = False; ms = grasp._meshes([card])
            def hits(thumb): return {k: v for k, v in grasp.check(P, ms, side, where=True).get('bones', {}).items() if k.startswith('thumb') == thumb}
            def put(off, tilt):
                """off = metres in front of the finger ends, tilt = degrees the lower edge comes forward, off the palm"""
                a = math.radians(tilt); z = z0 * math.cos(a) - y0 * math.sin(a); y = y0 * math.cos(a) + z0 * math.sin(a)
                yc = Matrix.Rotation(math.radians(-o['lean'] * (1 if y.cross(z).dot(w) > 0 else -1)), 3, z) @ y; xc = yc.cross(z); wc = xc if xc.dot(w) > 0 else -xc
                c = mid + z * off; h = [(p - c).dot(z) for p in pk]; e = None
                for p, q, a_, b_ in zip(pk, pk[1:], h, h[1:]):
                    if a_ < 0.0 <= b_: e = p.lerp(q, a_ / (a_ - b_))                                  # where the little finger comes through the card's plane: the card's side edge rests there
                e = pk[-1] if e is None else e
                c = c + yc * (e.dot(yc) - o['rise'] + size[1] / 2 - c.dot(yc)) + wc * (e.dot(wc) + o['rest'] + size[0] / 2 - c.dot(wc))
                card.location = c - Vector((0, L, 0)); card.rotation_euler = Matrix((xc, yc, z)).transposed().to_euler(); _upd(); return z
            off, tilt = min(((f, k) for f in (0.0050, 0.0065, 0.0080, 0.011) for k in range(-40, 11, 2)), key=lambda c: (put(*c), sum(hits(False).values()) * 100 + c[0] * 1000 + abs(c[1]) * 0.05)[1]); z = put(off, tilt)
            fg = dict(o['fing'])
            for f in ('index', 'middle', 'ring'):                     # each finger closes until it meets the card's back
                for d in range(1, 16):
                    was = fg[f]; fg[f] = (was[0] + 1,) + tuple(was[1:]); bend(fg)
                    if any(k.startswith(f) for k in hits(False)): fg[f] = was; bend(fg); break
            err, hug = _thumb_round(P, side, card, size, o['thumb'], w); _upd()
            keep[key] = dict(q=fingers(P, side), basis=card.matrix_basis.copy(), hits={**hits(True), **hits(False)}, err=err, hug=hug, off=off, tilt=tilt, palm=round(math.degrees(pn.angle(z)), 1))
        finally: human.ALIVE = old; card.hide_render = hid
    g = keep[key]; card.matrix_basis = g['basis'].copy(); P.setdefault('grasp_placed', set()).add(card.name); set_fingers(P, side, g['q']); _upd()
    return g

VIEWER = dict(up=0.11, fwd=0.05, out=0.07, side=0.12, yaw=20.0, pitch=10.0, roll=0.0, free=5.0, elbow=(0.30, -0.10, -0.80), lean=5.0)
STRAIGHT = dict(up=0.33, fwd=0.0, out=0.55, side=0.054, yaw=8.0, pitch=18.0, roll=0.0, free=5.0, elbow=(0.20, 0.50, -0.60), lean=5.0)      # the arm nearly straight, to the viewer and up, 25 degrees above the line to the lens: straight AT it the wrist would have to bend back 105 degrees, so the card tips down a little to a low, close camera (about 0.95 m high, 1.5 m away)
def view_card(P, to, side='r', name='card', reach=1.0, height=0.0, turn=0.0, o=None):
    """a card held up to the camera (to = the lens, world) beside the collar, the elbow down, the palm to the lens and
    the card level in front of it, between the little finger at the bottom of one side edge and the thumb at the other
    (view_grip). o = STRAIGHT holds it up on a straight arm. A pose function like the kit's holds.     hands.view_card(P, lens)"""
    import human
    from mathutils import Matrix, Vector
    o = dict(VIEWER, **(o or {})); sg = SG[side]; gr = dict(lean=o['lean']); view_grip(P, side, name, gr); sh = human._torso(P, P['rest']['upperarm_' + side])
    tb = to_body(P, to); a = math.atan2(tb.y, tb.x) + turn; d = Vector((math.cos(a), math.sin(a), 0.0))
    C = sh + (Vector((o['fwd'], sg * o['side'], o['up'] + height)) + d * (o['out'] * reach)) * (P['leg'] / 0.9); z = (tb - C).normalized()
    z.rotate(Matrix.Rotation(math.radians(-sg * o['yaw']), 3, 'Z'))      # yaw = degrees the card looks past the lens, to the middle of the body
    z.rotate(Matrix.Rotation(math.radians(o['pitch']), 3, z.cross(Vector((0, 0, -1)))))      # pitch = degrees it looks down past the lens
    r3 = human._hand_r(P, name, human._frame(Matrix.Rotation(math.radians(sg * o['roll']), 3, z) @ Vector((0, 0, 1)), z)); e = o['elbow']      # roll = degrees the card's top tips out to her own side
    human._arm_to(P, side, C - r3 @ human._card_off(P, name), r3, Vector((e[0], sg * e[1], sh.z + e[2])), free=(r3 @ (P[name].rotation_euler.to_matrix() @ Vector((0, 0, 1))), C, o['free']))
    view_grip(P, side, name, gr)

# ---------------------------------------------------------------- ready actions
def card_from_pocket(P, at=(0, 0), face=0.0, show_to=(1.1, 0.0, 1.5), t0=0.6, side='r', name='card', take='113_21_stand', a=0.0,
                     seconds=7.6, glance=True, reach=1.0, pocket_o=None, reply=None, viewer=False, base=None, floor_z=None, space=None):
    """she stands, digs her card out of the trouser pocket of `side` (thumb outside, a small feel for it) and holds it out
    to someone at the world point show_to (their eyes). t0 = when the body starts (weight to the other leg); the hand
    starts 0.15 s later, is in the pocket 0.75 s after that, out again at about t0 + 1.75 and the card is held out at about
    t0 + 2.6 (marks['shown']). Then she waits like a person: a look down at the card and back, the card nudged a little
    nearer, the weight over to the other leg; at `reply` (the second the other one has nodded; default shown + 1.9,
    False = never) she nods back and the arm sinks to a low rest in front of the belly.

        a = hands.card_from_pocket(P, (0, 0), 0.0, show_to=human.eye_world(insp), t0=0.6); a.pose(t); a.marks['shown']
    viewer=True with show_to = the camera's place: she holds it up to the viewer instead, beside the collar with the
    elbow down (view_card); viewer='straight': on a nearly straight arm, up and forward (a low, close camera: see STRAIGHT).
    The other person's side of it: hands.answer_offer. A raised floor / a moving bus: floor_z=, base=, space=
    (act.floor_base, act.to_world).
    """
    import human, meet
    from mathutils import Vector
    sg = SG[side]; m = stand(P, at, face, take, a, a + seconds)
    t1 = t0 + 0.15; T = dict(reach=t1, inp=t1 + 0.75, grab=t1 + 1.20, out=t1 + 1.62, shown=t1 + (2.85 if viewer == 'straight' else 2.50)); T['reply'] = T['shown'] + 1.9 if reply is None else reply
    rp = T['reply'] if reply is not False else 1e6; sh = T['shown']
    m = body(m, P, t0, 0.45, 1.20, 0.7, tip=-4.0 * sg, turn=5.0 * sg, shift=(0.0, -0.018 * sg), lean=2.5)      # weight off the pocket leg, shoulder down after the hand
    m = body(m, P, t0 + 1.75, 0.7, rp - t0 - 2.35, 0.9, turn=-7.0 * sg, lean=5.0, shift=(0.03, 0.0))        # into the offer: that shoulder comes forward with the arm
    if not viewer: m = meet.weight_shift(m, sh + 0.95, 0.022 * sg, dur=1.3)                                 # held up to the viewer she simply stands: the picture is the card
    m = meet.weight_shift(m, rp + 0.9, -0.03 * sg, dur=1.5)
    if rp < 1e5: m = meet.sigh(m, rp + 0.35)
    A = Actor(P, m, space=space, base=base, floor_z=floor_z); A.marks = T; card = P[name]; A.body_only(0.0)
    def held():                                               # shown, not frozen
        t = P.get('t') or 0.0; w = 0.25 * math.sin(1.3 * t) + 0.25 * math.sin(0.7 * t + 1.0); g = 0.0; tk = T.get('taken')      # (slow and small: a card that wanders reads as a shaking hand)
        if tk: h_ = tk[1] - tk[0]; off_ = env(t, tk[0] - 0.75, 0.70, h_ + 0.05, 0.80); g = env(t, tk[0] + 0.02, 0.40, max(0.05, h_ - 0.42), 0.50); g2 = env(t, tk[0] + 0.40 * h_, 0.30, max(0.0, 0.6 * h_ - 0.45), 0.35); dip = math.exp(-((t - tk[0] - 0.05) / 0.09) ** 2) + 0.6 * math.exp(-((t - tk[1] - 0.05) / 0.10) ** 2)      # the other one has hold of it: her arm gives, the card comes up and turns to his eyes, then a second, smaller tilt; a small dip as he closes on it and as he lets go
        nud = env(t, sh + 0.75, 0.35, 0.45, 0.5) if not tk and not viewer else 0.0; low = ss((t - (rp + 0.25 if not tk else min(rp + 0.25, tk[1] + 0.35))) / 1.05); sag = ss((t - sh - 1.0) / 1.4) * (1.0 - low)      # nudged nearer; the arm tires a little; lowered when it has been seen
        if tk: sag *= 0.4
        if viewer:
            v = dict(VIEWER); f = 0.0 if viewer != 'straight' else 1.0 - low                    # seen: a straight arm comes in again
            if viewer == 'straight': v = {k: a if k == 'lean' else tuple(x + (y - x) * low for x, y in zip(a, VIEWER[k])) if k == 'elbow' else a + (VIEWER[k] - a) * low for k, a in STRAIGHT.items()}
            v['side'] += 0.08 * low; v['yaw'] += 8.0 * low
            view_card(P, show_to, side, name, reach=1.0 - 0.25 * low + (0.02 * w + 0.10 * nud) * (1.0 - 0.8 * f), height=0.003 * math.sin(0.9 * t + 2.0) + 0.01 * nud - 0.015 * sag - 0.09 * low, turn=0.03 * w, o=v); return
        offer_card(P, show_to, side, name, reach=reach * (0.95 - 0.37 * low) + 0.02 * w + 0.06 * nud + (0.05 * off_ + 0.13 * g - 0.055 * g2 if tk else 0.0), height=0.003 * math.sin(0.9 * t + 2.0) + 0.018 * nud - 0.02 * sag - 0.05 * low + (0.032 * g + 0.018 * g2 + 0.075 * off_ - 0.006 * dip if tk else 0.0),
                   turn=0.03 * w - sg * 0.55 * low, o=dict(up=OFFER['up'] * (1.0 - 0.95 * g + 0.35 * g2), roll=OFFER['roll'] * (1.0 - 0.60 * g - 0.5 * g2)) if g > 0.0 else None)
    meet.give_grip(P, side, name); _home(P, card, 'give_' + side)
    show = Kept(P, side, held, prop=card).fit()
    pr = Prop(P, card, side, 'pinch'); pr.keep(); A.props.append(pr)
    po = dict(CARD_POCKET, **(pocket_o or {}))
    flat = {n: q.slerp(shape(P, side, 'open')[n], 0.35) for n, q in show.q.items()}
    def inside(d, f=None, **k): return lambda: (pocket(P, side, d, dict(po, **k)), set_fingers(P, side, f or show.q))
    pr.plan = [(-1e9, inside(1.0)), (T['grab'], 'hand')]             # it lies where the fingers will close on it, under the cloth
    arm = A.arm(side)
    mouth, half = (inside(1.0, flat, **o_) for o_ in POCKET_IN)
    arm.to(t1, 0.58, mouth, lift=0.0, elbow=(-0.5, 0.25 * sg, 0.0), grip=(0.1, 0.8))                              # up to the pocket's mouth at the waist, fingers flat and pointing down
    arm.to(t1 + 0.42, 0.38, half, lift=0.0, elbow=(-0.8, 0.1 * sg, 0.0), curve=ss)                                                         # the finger tips first, along the thigh
    arm.to(t1 + 0.60, 0.46, inside(1.0, flat, down=po['down'] + 0.014), lift=0.0, elbow=(-0.8, 0.1 * sg, 0.0), curve=ss)                    # down to the bottom
    arm.to(t1 + 0.92, 0.36, inside(1.0), lift=0.0, grip=(0.0, 1.0), curve=ss)                                 # feels for it, closes on it
    arm.to(T['grab'] + 0.04, 0.26, inside(1.0, **POCKET_IN[1]), lift=0.0, curve=ss)                            # out the way it came in, wrist first
    arm.to(T['grab'] + 0.18, 0.30, inside(1.0, **POCKET_IN[0]), lift=0.0, curve=ss)
    arm.to(T['grab'] + 0.36, sh - T['grab'] - 0.36, show, lift=0.02, elbow=(-0.3, 0.2 * sg, -0.2))           # forward from the elbow
    K = [(0.0, show_to)]; cd = globals()['at'](card)
    if glance: K += [(t1 - 0.05, lambda t: tuple(human._body_mw(P) @ (P['_M']['thigh_' + side].translation + Vector((0.45, 0.02 * sg, 0.0))))),      # a glance down towards the pocket, not a stare at the hip
                     (T['grab'] + 0.25, cd)]
    K += [(sh - 0.40, show_to)] + ([] if viewer else [(sh + 0.72, cd), (sh + 1.30, show_to)])
    if rp < 1e5: K += [(rp + 0.75, cd), (rp + 1.45, show_to)]
    A.gaze = act.Gaze(K, head=0.55, space=space)
    A.after.append(lambda t: meet.nod(P, t, [rp + 0.18], 5.0, 0.5)); T['side'] = side; _OFFERS[card.name] = A
    return A

def hold_end(P, card, side='r', back=0.0, up=0.0, open_=0.0, turn=R(68.0), elbow=(0.10, 0.90, -0.20), free=20.0):
    """<side> hand takes the free end of a card that ANOTHER person is holding (card = their object, already posed this
    frame): thumb pad on top, index finger under it, as they hold their own end. back / up = metres short of it (towards
    himself) / above it, open_ 0..1 = thumb lifted. The grip is the figure's own key pinch (pinch), worked out once on a
    hidden card of the same size.     hands.hold_end(insp, her['card'], 'r')"""
    import human
    from mathutils import Vector, Matrix
    n = _feel(P, card, side); sg = SG[side]; iW = human._body_mw(P).inverted(); M = card.matrix_world
    R3 = (iW.to_3x3() @ M.to_3x3().normalized() @ Matrix.Rotation(math.pi, 3, 'Z')).normalized(); C = iW @ M.translation      # the same card, lying the other way round in this hand
    sz = P[n].get('afk_size', human.CARD); hx = 0.5 * sz[0] - 0.014; hy = 0.5 * sz[1] - 0.014                   # where the thumb lies: 14 mm in from the end; the further the hand is turned (radians, + = towards its own elbow), the nearer the corner on that side
    g = C - R3.col[0] * hx + R3.col[1] * (hy * math.sin(turn) * (1.0 if side == 'l' else -1.0))
    if turn: R3 = Matrix.Rotation(-sg * turn, 3, R3.col[2]) @ R3
    C = g + R3.col[0] * hx
    r3 = human._hand_r(P, n, R3); s0 = human._torso(P, P['rest']['upperarm_' + side]); z = tuple(R3.col[2]); off = human._card_off(P, n); o = Vector((0.0, 0.0, up)) - R3.col[0] * back; fix = Vector()
    for i in range(3):                                           # a wrist at its limit turns the hand a little: the place is put right after it, so the thumb lies on the spot all the same
        w = C + o + fix; human._arm_to(P, side, w - r3 @ off, r3, Vector((elbow[0], sg * elbow[1], s0.z + elbow[2])), free=(z, tuple(g + o + fix), free)); _upd()
        if i < 2: H = act._bs(P) @ P['arm'].pose.bones['hand_' + side].matrix; h3 = H.to_3x3().normalized(); fix = fix + g + o - (H.translation + h3 @ (off - r3.transposed() @ R3.col[0] * hx))
    pinch(P, side, n, 'x', open_)

def _feel(P, card, side):
    """the hidden card (P[name]) on which this hand's pinch is worked out: the size of the card it will take hold of"""
    import human
    size = tuple(card.get('afk_size', human.CARD)); n = 'feel_%s_%d_%d' % (side, round(size[0] * 1e4), round(size[1] * 1e4))
    if n not in P:
        keep = dict(P.get('held', {})); human.add_card(P, side, size=size, name=n); o = P[n]
        if o in P['mesh']: P['mesh'].remove(o)
        for x in [o] + list(o.children_recursive): x.hide_render = True
        P['held'] = keep; _upd(); pinch(P, side, n, 'x')
    return n

def answer_offer(P, at, face, offer, look, eyes, t0, seconds=7.6, side=None, gap=0.13, step=None, deg=None, done=None, take='calm', start=0.0, mirror=False,
                 hold=0.9, base=None, floor_z=None, space=None):
    """the other person when a card or ticket is held out to them: about 0.3 s after t0 (the second it is on its way to
    them) the eyes go down to it, they lean in and take a small half step, the hand of `side` comes up open and takes
    hold of the card's free end, thumb over, fingers under (marks['touch'] = t0 + 1.25), while the giver still holds it;
    for `hold` seconds both have it, they draw it 5-7 cm their way, the giver's arm gives and the card is tilted to their eyes; they look up, let go
    (marks['release']), nod (marks['nod']) and the hand sinks.
    offer = the world point where it is held out (e.g. the card's place at marks['shown'] of the first actor),
    look = a gaze target that follows it (hands.at(card): this is also how it knows which card to take hold of),
    eyes = the first person's eyes (point or f(t)). hold=0, or a card that no card_from_pocket holds out: they read it from `gap` metres without touching.
    Stand them 0.9-1.25 m apart (at 1.4 m the hand ends 5 cm short); the half step grows with the distance by itself.
    side None = the giver's own side (right to right: the card runs out across the giver's middle, and that hand meets it with a straight
    wrist), 'l' when nothing is taken hold of. Built on meet.standing (its lean and step). Pose the one who offers first.   -> an Actor

        a = hands.card_from_pocket(her, (0, 0), 0.0, show_to=eye); a.pose(a.marks['shown']); c = tuple(her['card'].matrix_world.translation)
        b = hands.answer_offer(insp, (1.1, 0), math.pi, c, hands.at(her['card']), human.eye_world(her), t0=a.marks['shown'] - 0.75)
        def pose(t): a.pose(t); b.pose(t)"""
    import human, meet
    from types import SimpleNamespace
    from mathutils import Vector
    card = getattr(look, 'obj', None); giver = _OFFERS.get(card.name) if card is not None and hold > 0 else None
    side = side or ('l' if giver is None else giver.marks.get('side', 'r')); sg = SG[side]; T = dict(look=t0 + 0.25, reach=t0 + 0.42, near=t0 + 1.25, nod=t0 + 1.95)
    if giver is not None: T.update(touch=t0 + 1.25, release=t0 + 1.25 + hold, nod=t0 + 1.25 + hold + 0.10); done = T['release'] + 0.16 if done is None else done; giver.marks['taken'] = (T['touch'], T['release'])
    if giver is not None:                                                                                  # she watches him take hold, then looks up at his face to see what he makes of it; he reads along the card
        c_, r_ = T['touch'], T['release']; face_ = giver.gaze.keys[0][1]; giver.gaze.keys = sorted([k_ for k_ in giver.gaze.keys if not c_ - 0.3 < k_[0] < r_ + 0.4] + [(c_ - 0.12, at_obj(card)), (c_ + 0.42 * hold, face_)], key=lambda k_: k_[0])
        def look(t): M_ = card.matrix_world; u_ = ss((t - c_ - 0.1) / 0.45) - ss((t - c_ - 0.62 * hold) / 0.30); return tuple(M_.translation + M_.to_3x3().normalized().col[0] * (0.05 - 0.10 * u_))
    step = (min(0.42, max(0.04, 0.27 + math.hypot(offer[0] - at[0], offer[1] - at[1]) - 0.60)) if giver is not None else 0.15) if step is None else step; deg = (10.0 if giver is not None else 8.0) if deg is None else deg
    done = t0 + 2.35 if done is None else done; T.update(done=done, end=done + 1.0)
    v = Vector((offer[0] - at[0], offer[1] - at[1])); v = v.normalized() * step; L_ = act.Geom(P).leg
    def life(m):
        if step: m = meet.step_in(m, side, t0 + 0.38, (v.x / L_, v.y / L_), dur=0.48, lift=0.030, hips=0.6)
        if giver is not None: m = meet.step_in(m, side, T['release'] + 0.42, (-0.75 * v.x / L_, -0.75 * v.y / L_), dur=0.52, hips=0.75)      # done: up straight, and half a step back out of her space
        return meet.sigh(m, done + 0.30)
    pf = meet.standing(P, at, face, seconds, take, leans=[SimpleNamespace(t0=T['look'] + 0.1, t_end=done + (0.15 if giver is not None else 0.35))], toward=(offer[0], offer[1]), deg=deg, shift=0.03, start=start, mirror=mirror,
                       life=life, free=True, drive={('r' if side == 'l' else 'l'): lambda t: arm.out(t)}, shifts=[(max(0.2, t0 - 2.2), 0.02 * sg), (done + 0.5, -0.03 * sg)], turn=-5.0 * sg, base=base, floor_z=floor_z)
    A = Actor(P, None, space=space, perf=pf); A.marks = T; arm = A.arm(side); A.body_only(0.0)
    def up():
        t = P.get('t') or 0.0
        if giver is not None:                                                                              # onto the real card: short of it and open, in over it, shut; opens, draws back
            c_, r_ = T['touch'], T['release']; hold_end(P, card, side, back=0.055 * (1.0 - ss((t - c_ + 0.36) / 0.34)) + 0.07 * ss((t - r_ - 0.05) / 0.32), up=-0.006 * (1.0 - ss((t - c_ + 0.30) / 0.30)),
                                                       open_=0.50 * (1.0 - ss((t - c_ + 0.40) / 0.48) + ss((t - r_ + 0.08) / 0.48))); return
        O = to_body(P, offer); s0 = human._torso(P, P['rest']['upperarm_' + side]); d = O - s0; d.z = 0.0; d.normalize()
        near = env(t, T['near'] + 0.1, 0.5, 0.2, 0.6)                                                      # a little nearer as they read it, and back
        C = O - d * (gap - 0.03 * near) + Vector((0.0, 0.0, -0.045 + 0.005 * math.sin(1.9 * t + 1.0))); L = human._hand_len(P, side)
        y = (d + Vector((0.0, -0.25 * sg, 0.22))).normalized(); r3 = human._frame(y, Vector((0.10, -0.55 * sg, 0.85)))      # fingers at it, palm half up and inwards
        human._arm_to(P, side, C - r3 @ Vector((0.0, 1.75 * L, 0.0)), r3, Vector((-0.20, sg * 0.30, s0.z - 0.60))); set_fingers(P, side, half)
    half = {n: q.slerp(shape(P, side, 'open')[n], 0.45) for n, q in shape(P, side, 'relaxed').items()}
    if giver is not None: _feel(P, card, side); half = None
    D_ = T['near'] - T['reach'] - (0.12 if giver is not None else 0.0); E_ = 0.24; arm.to(T['reach'] - E_, D_ + E_, up, lift=0.03, elbow=(-0.25, 0.25 * sg, -0.2), grip=(0.0, 1.0), curve=lambda u: act.bell((u * (D_ + E_) - E_) / D_))      # the fingers uncurl a moment before the hand leaves
    arm.to(done, 1.0, None, lift=0.0, elbow=(-0.25, 0.2 * sg, -0.2))
    A.gaze = act.Gaze([(0.0, eyes), (T['look'], look), (T['nod'] - 0.35, eyes), (done + 0.55, look), (done + 1.25, eyes)], head=0.6, space=space)
    if giver is not None:                                                                                  # both hands are on one card: clear.py moves only the elbows
        on = lambda t: 2.0 * float(ss((t - T['touch'] + 0.45) / 0.35) - ss((t - T['release'] - 0.10) / 0.40)); gs = giver.marks.get('side', 'r')
        A.extra.append(lambda t: P.setdefault('_pin', {}).update({side: on(t)})); giver.extra.append(lambda t: giver.P.setdefault('_pin', {}).update({gs: on(t)}))
    A.after.append(lambda t: meet.nod(P, t, [T['nod']], 8.0, 0.6))
    return A

CARD_POCKET = dict(down=0.02, fwd=0.005, out=0.021, down0=-0.09, fy=(-0.38, -0.50, 1.0), fy0=(0.6, 0.0, 0.6), out0=0.10, fwd0=0.085)   # at the opening the fingers point forward and down: the pose the arm solver is at ease in (cost 0.3, was 7); out: 2.4 cm deeper than first fitted, so the whole hand is under the cloth (a patch of thumb and palm showed through)
POCKET_IN = (dict(down=-0.115, fwd=0.055, out=0.092, fy=(0.55, -0.22, 0.85), pz=(-0.15, -0.98, 0.0), elbow=(-0.75, 0.08, -0.22)),      # a hand on its way in or out: at the pocket's mouth, outside the cloth, fingers down
             dict(down=-0.070, fwd=0.030, out=0.058, fy=(0.25, -0.62, 1.0), pz=(-0.30, -0.93, 0.0), elbow=(-0.65, 0.08, -0.30)))      # half in: the fingers under the cloth, the palm still out
PHONE_POCKET = dict(down0=-0.075, fwd0=0.085, out0=0.065, pz0=(-0.25, -0.97, 0.0), fy0=(0.6, 0.0, 0.6), elbow=(-0.50, 0.18, -0.30), pz=(-0.5, -0.6, 0.0), fwd=0.01, out=0.021, down=0.04, fy=(0.0, -0.40, 1.0))   # in: searched so the phone in the fingers is inside the leg (hands.outside 0.12)
PHONE_SLIDE = (dict(down=-0.030, fwd=0.035, out=0.062, fy=(-0.30, -0.55, 1.0), pz=(-0.50, -0.80, 0.0), elbow=(-0.45, 0.32, -0.40)),
               dict(down=-0.080, fwd=0.060, out=0.072, fy=(0.10, -0.32, 1.0), pz=(-0.35, -0.93, 0.0), elbow=(-0.60, 0.08, -0.35)),
               dict(down=-0.110, fwd=0.090, out=0.075, fy=(0.50, -0.12, 0.8), pz=(-0.25, -0.97, 0.0), elbow=(-0.55, 0.12, -0.32)))      # on the way out of the pocket: hand and phone along their own length, wrist first, the tail of the phone last; then it swings forward
PHONE_IN = (-0.015, 0.03, -0.004, 0.0)      # in the pocket the phone lies along the fingers: shift in the hand bone (m), turn about the palm's normal (deg)
PHONE_HANG = 22.0                           # deg
PALM = dict(turn=35.0, along=0.015)
def phone_seat(P, grip='palm', side='r'):
    """how the phone sits in the hand for one-thumb use: the kit's grips (human.phone_grip: 'corner', 'read', 'thumb') or
    'palm': like 'corner' (turned in the palm, the forearm comes up from below) but not slid out to its corner, so the
    palm is under the phone's lower half and the thumb reaches the lower middle of the glass, not only one corner"""
    import human
    if grip != 'palm': return human.phone_grip(P, grip, side)
    old = human.PHONE_CORNER; human.PHONE_CORNER = dict(PALM)
    try: human.phone_grip(P, 'corner', side)
    finally: human.PHONE_CORNER = old

READ = dict(drop=0.335, out=0.41, inn=0.075, elbow=(0.16, 0.20, -0.55))
def phone_low(P, side='r', dz=0.0, dx=0.0, o=None):
    """the phone held the way people read one standing: in front of the lower chest, about 35-40 cm from the eyes, the
    forearm coming up from an elbow that hangs a little in front of the ribs, the glass tipped to the (bowed) eyes. It
    hangs from the chest (meet._eye0), not from the head, so a look up does not carry it. dz / dx = metres up / forward
    on top (a drift, a bob under the thumb, the arm sinking while he looks up). A pose function like the kit's holds
    (fingers and thumb by human.hold_phone).

        hands.phone_low(P, 'r', dz=-0.04)"""
    import human, meet
    from mathutils import Vector, Matrix
    o = dict(READ, **(o or {})); sg = SG[side]; k = P['leg'] / 0.9; ph = P['ph']
    human.hold_phone(P, lift=0.45, reach=0.5, side=side)                       # the kit's grip; its arm is replaced below
    e = meet._eye0(P); sh = human._torso(P, P['rest']['upperarm_' + side])
    C = Vector(((o['out'] + dx) * k, sg * o['inn'], e.z + (dz - o['drop']) * k)); z = (e + Vector((0.05, 0.0, -0.03)) - C).normalized()
    across = Vector((0.35, -sg, 0.12)).normalized(); y = (across - z * across.dot(z)).normalized(); x = y.cross(z)
    M3 = Matrix((x, y, z)).transposed() @ Matrix.Rotation(math.radians(-90), 3, 'Z') @ ph.rotation_euler.to_matrix().inverted()
    el = o['elbow']; human._arm_to(P, side, C - M3 @ human._phone_off(P, side), M3, Vector((el[0], sg * el[1], sh.z + el[2])))

def tap_rhythm(a, b, seed=0, gap=0.42):
    """seconds of one-thumb taps between a and b: bursts of 3-6 taps about `gap` apart (people: 0.38 s; a shade slower reads better), a
    pause of 0.45-0.85 s between bursts"""
    rng = np.random.default_rng(seed + 11); out = []; x = a
    while x < b:
        for _ in range(int(rng.integers(3, 7))):
            if x >= b: break
            out.append(round(float(x), 3)); x += gap + 0.06 * (rng.random() - 0.5)
        x += 0.06 + 0.42 * rng.random()
    return tuple(out)

def _phone_fit(P, side, held, grip):
    """the phone seated in the hand and the fingers fitted round it: worked out once per figure, hand and grip and kept, so
    a second action built on the same figure (whatever the first left behind) holds it the same way. -> (Kept hold,
    where the phone sat before)"""
    import human
    ph = P['ph']; C = P.setdefault('_hx_phone', {}); key = (side, grip); _home(P, ph); loc0 = ph.location.copy()
    if grip: phone_seat(P, grip, side)
    read = Kept(P, side, held, prop=ph)
    if key in C: ph.matrix_basis = C[key][0].copy(); read.q = {n: q.copy() for n, q in C[key][1].items()}; read()
    else:
        read.fit()
        if WRAP_ON and grip == 'palm':                              # the fingers really round it, the thumb over the glass from the start
            phone_home(P, side); P['_hx_wrap'] = wrap(P, side, ph, human.PHONE); P['_hx_wrap']['basis'] = ph.matrix_basis.copy(); th = _Glass(P, side, read, 0, over=0.0245); th.at(0.3, 0.6, 0.0); read.q = fingers(P, side); _upd()
        C[key] = (ph.matrix_basis.copy(), {n: q.copy() for n, q in read.q.items()})
    return read, loc0

def phone_check(P, at=(0, 0), face=0.0, t0=0.4, taps=None, away=5.7, side='r', take='wait_18_08', a=0.0, seconds=8.6, lift=0.45,
                pocket_o=None, grip='palm', reach=0.5, head=0.5, mirror=False, span=(0.3, 6.0), base=None, floor_z=None, space=None, glance=None, seed=5):
    """he stands, takes the phone out of his trouser pocket, reads it (neck about 38 degrees down, phone about 35 cm from
    the eyes, a small drift), taps with the thumb at the seconds in `taps` (a lift, a press of about 0.1 s, a lift), and
    from `away` puts it back in the pocket. P needs human.add_phone(P, side). taps=None: a typing rhythm from the
    moment he reads until 0.5 s before `away` (tap_rhythm). The thumb's tip travels 2-4 cm over the glass between taps,
    the phone gives a few millimetres under each one, he glances up once (glance=second, None = none) and the arm sinks
    a little while he does. The phone is held by phone_low (lower chest, 35-40 cm from the eyes).

        a = hands.phone_check(P, (0, 0), 0.0, t0=0.4, taps=(4.3, 4.8), away=5.7); a.pose(t); a.marks['read']
    A raised floor / a moving bus: floor_z=, base=, space= (act.floor_base, act.to_world).
    """
    import human
    from mathutils import Vector
    sg = SG[side]; ph = P['ph']; po = dict(PHONE_POCKET, **(pocket_o or {})); m = stand(P, at, face, take, a, a + seconds, mirror=mirror, span=span)
    t1 = t0 + 0.15; T = dict(reach=t1, inp=t1 + 0.70, grab=t1 + 1.05, out=t1 + 1.6, read=t1 + 2.70, away=away, back=away + 1.45, let=away + 1.62, end=away + 2.55)
    m = body(m, P, t0, 0.45, 1.1, 0.8, tip=-4.0 * sg, turn=5.0 * sg, shift=(0.0, -0.022 * sg), lean=2.0)       # weight off the pocket leg, shoulder down
    m = body(m, P, T['out'] + 0.1, 0.8, away - T['out'] - 0.5, 0.9, lean=4.0, shift=(-0.012, 0.0))             # over the phone
    m = body(m, P, away + 0.25, 0.5, 0.9, 0.8, tip=-4.0 * sg, turn=4.0 * sg, shift=(0.0, -0.02 * sg), lean=1.5)
    if taps is None: taps = tap_rhythm(T['read'] + 0.30, away - 0.5, seed) if glance is None else tap_rhythm(T['read'] + 0.30, glance - 0.15, seed) + tap_rhythm(glance + 1.0, away - 0.35, seed + 1)
    taps = tuple(x for x in taps if glance is None or not glance - 0.1 < x < glance + 0.9); T['taps'] = taps; T['glance'] = glance
    swipes = tuple(round(a_ + 0.42, 3) for a_, b_ in zip(taps, taps[1:]) if 0.75 < b_ - a_ and (glance is None or not a_ - 0.2 < glance < b_)); T['swipes'] = swipes      # a small swipe in a longer pause between two bursts
    if glance is not None: m = body(m, P, glance - 0.1, 0.45, 0.4, 0.6, lean=-2.5)
    import meet
    for x in np.arange(T['read'] + 0.35, away - 0.9, 2.3): m = meet.weight_shift(m, float(x), 0.042 * sg * (1.0 if round((x - T['read']) / 2.3) % 2 == 0 else -1.0), dur=1.2)      # nobody reads for four seconds on both legs: over to one, later back to the other
    m = meet.weight_shift(meet.sigh(m, T['let'] + 0.45), T['let'] + 0.55, 0.03 * sg, dur=1.0)                    # away with it: a breath out, back on both feet
    A = Actor(P, m, space=space, base=base, floor_z=floor_z); A.marks = T; A.body_only(0.0)
    up = (lambda t: env(t, glance + 0.12, 0.45, 0.35, 0.6)) if glance is not None else (lambda t: 0.0)
    def held():
        t = P.get('t') or 0.0; w = 0.6 * math.sin(0.9 * t + 0.4) + 0.4 * math.sin(2.1 * t)
        press = sum(math.exp(-((t - x - 0.02) / 0.07) ** 2) for x in taps)                                     # the phone gives a little under the thumb
        phone_low(P, side, dz=0.16 * (lift - 0.45) + 0.007 * w - 0.005 * press - 0.055 * up(t), dx=0.17 * (reach - 0.5) + 0.006 * math.sin(0.6 * t + 2.0) + 0.015 * up(t))
    read, loc0 = _phone_fit(P, side, held, grip); pr = Prop(P, ph, side, 'phone'); pr.keep(); A.props.append(pr)
    th = _Glass(P, side, read, seed, over=0.0245); T['thumb_err'] = round(th.err, 4); T['thumb_span'] = round(th.span, 4)
    rt = np.random.default_rng(seed + 5); tp = [(x, (0.15 if i % 2 else 0.85) + 0.16 * (float(rt.random()) - 0.5), float(rt.random())) for i, x in enumerate(taps)]      # far keys in turn: the tip travels 2-3 cm between taps
    flat = {n: q.slerp(shape(P, side, 'open')[n], 0.45) for n, q in read.q.items()}
    def inside(d, f=None, **k): return lambda: (pocket(P, side, d, dict(po, **k)), set_fingers(P, side, f or flat))
    up1, up2, up3 = (inside(1.0, **o_) for o_ in PHONE_SLIDE)                                                        # the phone slides out along the thigh between palm and cloth, its lower end last
    deep = inside(1.0)                                                                  # it lies where the fingers will have it: inside the leg, full size
    pr.plan = [(-1e9, deep), (T['grab'] - 0.02, 'hand'), (T['let'], deep)]            # taken and left under the cloth, hand in the pocket
    from mathutils import Matrix, Euler
    alt = Matrix.Translation(loc0 + Vector(PHONE_IN[:3])) @ Euler((0.0, 0.0, R(PHONE_IN[3] * -sg))).to_matrix().to_4x4()
    pv = loc0 + Vector((0.0, -0.035, 0.0)); alt = Matrix.Translation(pv) @ Matrix.Rotation(R(PHONE_HANG), 4, 'X') @ Matrix.Translation(-pv) @ alt      # between thumb and fingertips it hangs a little away from the palm: the tail is still in the cloth when the hand is out
    pr.regrip(alt, lambda t: ss((t - T['out'] - 0.02) / 0.5) * (1.0 - ss((t - away - 0.1) / 0.6)))
    arm = A.arm(side)
    mouth, half = (inside(1.0, flat, **o_) for o_ in POCKET_IN)
    arm.to(t1, 0.58, mouth, lift=0.0, elbow=(-0.5, 0.25 * sg, 0.0), grip=(0.05, 0.9))                              # up to the pocket's mouth, then down into it, finger tips first
    arm.to(t1 + 0.44, 0.34, half, lift=0.0, curve=ss)
    arm.to(t1 + 0.68, 0.37, inside(1.0), lift=0.0, grip=(0.0, 1.0))
    arm.to(T['grab'] + 0.02, 0.28, up1, lift=0.0, curve=ss)
    arm.to(T['grab'] + 0.18, 0.30, up2, lift=0.0, curve=ss)
    arm.to(T['grab'] + 0.34, 0.34, up3, lift=0.0, curve=ss)
    arm.to(T['grab'] + 0.54, 1.10, read, lift=0.0, grip=(0.05, 0.50))                                         # the fingers have it by the time it is settled in the palm
    arm.to(away, 0.95, up3, lift=0.02, grip=(0.0, 0.95))                                                      # down to the pocket's mouth, the free end of the phone first
    arm.to(away + 0.74, 0.32, up2, lift=0.0, curve=ss); arm.to(away + 0.92, 0.32, up1, lift=0.0, curve=ss); arm.to(away + 1.10, 0.36, inside(1.0), lift=0.0, curve=ss)      # in
    arm.to(T['let'] + 0.05, 0.35, inside(0.75), lift=0.0)                             # lets go, hand out
    arm.to(T['let'] + 0.30, 0.85, None, lift=0.0, elbow=(-0.4, 0.2 * sg, 0.0), grip=(0.0, 1.0))
    def thumb(t):
        k = ss((t - T['read'] + 0.65) / 0.7) * (1.0 - ss((t - away + 0.15) / 0.75))
        if k > 0.0: keep = {n: q for n, q in fingers(P, side).items() if n.startswith('thumb')}; th.pose(t, [(x, 0.5, 0.4) for x in swipes], tp); (k < 1.0) and set_fingers(P, side, {n: fingers(P, side)[n].slerp(q, 1.0 - k) for n, q in keep.items()})
    A.extra.append(thumb)
    hip = lambda t: tuple(human._body_mw(P) @ (P['_M']['thigh_' + side].translation + Vector((0.12, 0.10 * sg, 0.0))))
    spot = lambda t: human._body_mw(P) @ (human.eye(P) + Vector((0.22, 0.0, -0.30)))
    def scr(t):                                                       # the screen; not followed down into the pocket
        k = ss((t - away) / 0.3); return tuple(ph.matrix_world.translation.lerp(spot(t), k))
    far = lambda t: tuple(human._body_mw(P) @ Vector((4.0, 0.6, 1.5)))
    K = [(0.0, far), (T['grab'] + 0.45, scr)] + ([(glance, far), (glance + 0.8, scr)] if glance is not None else []) + [(away - 0.15, far)]
    A.gaze = act.Gaze(K, head=head)
    return A

class _Thumb:
    """the phone hand's thumb over time. Three poses read once from the kit (resting on the near edge, on the glass, just
    over the glass) and a slide along the glass. pose(t, events, hover): events = [(second, 'tap' | 'scroll')]. A tap:
    lift 0.28 s, press 0.13 s, off. A scroll: down, a 2 cm slide in 0.35 s, off while still moving, back through the
    air. hover = 0..1: the thumb waits over the glass between events instead of going back to the edge."""
    def __init__(self, P, side, read):
        import human
        self.P = P; self.side = side; old = human.ALIVE; human.ALIVE = 0.0
        th = lambda: {n: q for n, q in fingers(P, side).items() if n.startswith('thumb')}
        try:
            read.arm(); human.thumb(P, tap=1.0, side=side); _upd(); self.down = th()
            human._thumb_set(P, side, dict(swing=-40.0, flat=-26.0, j2=10.0, j3=12.0)); self.over = {n: self.down[n].slerp(q, 0.10) for n, q in th().items()}   # just off the glass, not a raised thumb
        finally: human.ALIVE = old
        self.rest = {n: q for n, q in read.q.items() if n.startswith('thumb')}
        B = P['arm'].data.bones; b = B['thumb_01_' + side]
        self.ax = (b.matrix_local.to_3x3().inverted() @ B['hand_' + side].matrix_local.to_3x3().col[2]).normalized()

    def track(self, t, events, hover=0.0):
        k = hover; d = 0.0; s = 0.0
        for i, (x, kind) in enumerate(events):
            u = t - x
            if kind == 'tap':
                k = max(k, ss(u / 0.30) * (1 - ss((u - 0.58) / 0.32))); d = max(d, ss((u - 0.27) / 0.13) * (1 - ss((u - 0.47) / 0.13)))
                if i + 1 < len(events) and events[i + 1][0] - x < 0.9 and x + 0.5 < t < events[i + 1][0] + 0.1: k = 1.0     # stays over the screen between two close taps
            else:
                if not -0.4 < u < 1.3: continue
                k = max(k, ss((u + 0.30) / 0.30) * (1 - ss((u - 0.85) / 0.45))); d = max(d, ss(u / 0.12) * (1 - ss((u - 0.34) / 0.14)))
                s += ss((u + 0.35) / 0.35) * (1.0 - 2.0 * ss((u - 0.04) / 0.36)) * (1 - ss((u - 0.55) / 0.55))
        return k, d, s

    def pose(self, t, events, hover=0.0, slide=7.0, side=0.0):
        from mathutils import Quaternion
        k, d, s = self.track(t, events, hover)
        if k <= 0 and d <= 0: return
        pb = self.P['arm'].pose.bones
        for n in self.rest: pb[n].rotation_quaternion = self.rest[n].slerp(self.over[n], k).slerp(self.down[n], d)
        s = 0.7 * (s + k * side)                          # side -1: the whole stroke on the side of the fitted press where no thumb skin meets the glass (mesh-checked)
        if s:
            n = 'thumb_01_' + self.side; pb[n].rotation_quaternion = Quaternion(self.ax, R(slide * s)) @ pb[n].rotation_quaternion

class _Glass:
    """the phone hand's thumb over the glass: its tip is put on points of the screen, not on poses guessed by hand. Eight
    thumb poses are solved once (thumb chain worked out from the rest bones, no scene update): low / higher on the glass
    x middle / a little to the thumb's side x touching / hovering 1 cm over it. pose(t, strokes) blends them.
    strokes = [(second, length 0..1, side 0..1)]: the pad comes down low, slides up the glass in about 0.4 s, lifts
    off while still moving and goes back through the air; between strokes it hovers and drifts. err = the worst
    miss of the eight solved points (m)."""
    LOW, HIGH, MID, SIDE, ON, OVER = 0.044, 0.008, 0.010, 0.022, 0.0110, 0.0195      # (LOW..SIDE are only used if the thumb reaches nothing: see reach below)
    CLEAR = 0.010                                                                    # the thumb's axis over the glass
    SPAN = 0.032                                                                     # the longest stroke (m)      # metres from the screen's centre: towards the wrist (low, high), towards the thumb's side, off the glass
    def __init__(self, P, side, read, seed=0, over=None):
        import human, itertools
        from mathutils import Vector
        w = P.get('_hx_wrap')
        if WRAP_ON and w is not None and w.get('thumb') is not None and (w['basis'] - P['ph'].matrix_basis).to_translation().length < 1e-5: self._on_skin(P, side, w, seed, over); return
        self.P = P; self.side = side; self.seed = seed; arm = P['arm']; pb = arm.pose.bones; B = arm.data.bones; s_ = '_' + side; ph = P['ph']
        old = human.ALIVE; human.ALIVE = 0.0
        try: read.arm(); set_fingers(P, side, read.q); _upd()
        finally: human.ALIVE = old
        Hh = arm.matrix_world @ pb['hand' + s_].matrix; Mp = Hh.inverted() @ ph.matrix_world; bb = [Vector(c) for c in ph.bound_box]
        dim = [max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)]; ctr = Vector([0.5 * (max(c[i] for c in bb) + min(c[i] for c in bb)) for i in range(3)])
        an = dim.index(min(dim)); al = dim.index(max(dim)); ax = 3 - an - al; E = lambda i: Vector([1.0 if j == i else 0.0 for j in range(3)])
        Mi = ph.matrix_world.inverted(); eye = Mi @ human.eye_world(P); wr = Mi @ Hh.translation; tb = Mi @ (arm.matrix_world @ pb['thumb_01' + s_].head)
        n = E(an) * (1 if eye[an] > ctr[an] else -1); low = E(al) * (1 if wr[al] > ctr[al] else -1); th = E(ax) * (1 if tb[ax] > ctr[ax] else -1)
        names = ['thumb_0%d%s' % (i, s_) for i in (1, 2, 3)]; rel = []; par = B['hand' + s_]
        for nme in names: rel.append(par.matrix_local.inverted() @ B[nme].matrix_local); par = B[nme]
        tipv = Vector((0.0, B[names[2]].length, 0.0)); keepq = [pb[nme].rotation_quaternion.copy() for nme in names]
        def tip(p):
            human._thumb_set(P, side, dict(swing=p[0], flat=p[1], j2=p[2], j3=p[3])); M = None; J = []
            for nme, r in zip(names, rel): A = r @ pb[nme].rotation_quaternion.to_matrix().to_4x4(); M = A if M is None else M @ A; J.append(M.translation.copy())
            t_ = M @ tipv; J.append(J[2].lerp(t_, 0.5)); J.append(J[1].lerp(J[2], 0.5)); return t_, J                # the tip, and points along the thumb (its joints and middles)
        grid = [(p, tip(p)) for p in itertools.product(range(-70, 41, 10), range(-60, 71, 10), (0, 15, 30, 45), (0, 15, 30))]
        self.key = {}; self.err = 0.0
        # where on the glass this thumb gets at all in this grip (a hand that holds a phone by its lower corner reaches the
        # lower third only): the stroke is laid inside that, not on points chosen by hand
        Mpi = Mp.inverted(); half = 0.5 * dim[an]; rc = []
        def into(J):
            """how far the thumb's own length is inside the phone (its joints stay a thumb's half thickness off it), summed (m)"""
            c = 0.0
            for q in J[1:]:
                v = Mpi @ q - ctr
                if abs(v.dot(low)) < 0.5 * dim[al] + 0.006 and abs(v.dot(th)) < 0.5 * dim[ax] + 0.006: c += max(0.0, half + self.CLEAR - v.dot(n))
            return c
        for p, (x, J) in grid:
            if into(J) > 0.005: continue
            v = Mpi @ x - ctr; a_ = v.dot(low); b_ = v.dot(th); h_ = v.dot(n) - half
            if abs(h_ - self.ON) < 0.006 and abs(a_) < 0.5 * dim[al] - 0.008 and abs(b_) < 0.5 * dim[ax] - 0.006: rc.append((a_, b_))
        zone = {(0, 0): (self.LOW, self.MID), (0, 1): (self.LOW, self.SIDE), (1, 0): (self.HIGH, self.MID), (1, 1): (self.HIGH, self.SIDE)}
        self.nr = len(rc)
        if len(rc) >= 8:
            A_ = np.array(rc); c_ = np.median(A_, 0); w_, v_ = np.linalg.eigh(np.cov((A_ - c_).T)); d1 = v_[:, 1] * (1.0 if v_[0, 1] > 0 else -1.0); d2 = np.array([-d1[1], d1[0]])
            s1 = (A_ - c_) @ d1; s2 = (A_ - c_) @ d2; mid = np.abs(s2) < 0.008; hi_, lo_ = float(np.percentile(s1[mid], 90)), float(np.percentile(s1[mid], 10))      # the thumb's own sweep (an arc about its base), not the phone's length
            m_ = 0.5 * (hi_ + lo_); hi_ = min(hi_, m_ + 0.5 * self.SPAN); lo_ = max(lo_, m_ - 0.5 * self.SPAN)
            for iu, sv in enumerate((hi_, lo_)):
                row = s2[np.abs(s1 - sv) < 0.006]; e2 = (float(np.percentile(row, 30)), float(np.percentile(row, 80))) if len(row) >= 4 else (0.0, 0.0)
                for il in (0, 1): zone[(iu, il)] = tuple(c_ + d1 * sv + d2 * e2[il])
        self.zone = zone; self.span = zone[(0, 0)][0] - zone[(1, 0)][0]
        for iu in (0, 1):
            for il in (0, 1):
                lo, la = zone[(iu, il)]
                for ih, up in enumerate((self.ON, over or self.OVER)):
                    tg = Mp @ (ctr + low * lo + th * la + n * (0.5 * dim[an] + up))
                    cost = lambda p, xj: (xj[0] - tg).length + 1.0 * into(xj[1]) + 0.00006 * (abs(p[2] - 12) + abs(p[3] - 8))        # the end joints stay nearly straight: a pad, not a claw
                    if ih == 0: p, x = min(grid, key=lambda g: cost(*g)); p = list(p)
                    c = cost(p, tip(p)); st = 5.0                                   # the hovering pose is found from the touching one: the same thumb, lifted
                    while st > 0.3:
                        moved = False
                        for i in range(4):
                            for d in (-st, st):
                                q = list(p); q[i] += d; cq = cost(q, tip(q))
                                if cq < c - 1e-7: p, c, moved = q, cq, True
                        if not moved: st *= 0.5
                    self.err = max(self.err, (tip(p)[0] - tg).length); self.key[(iu, il, ih)] = {nme: pb[nme].rotation_quaternion.copy() for nme in names}
        for nme, q in zip(names, keepq): pb[nme].rotation_quaternion = q

    UP = 0.007                                                                       # the waiting thumb's skin over the glass
    def _on_skin(self, P, side, w, seed, over):
        """the same eight poses on a phone held by wrap(): solved with the thumb's real skin round the spot where the holding hand's thumb lies at ease, so nothing goes into the edge"""
        import human
        self.P = P; self.side = side; self.seed = seed; F = _hand_np(P, side)['thumb']; ph = P['ph']; L = P['arm'].data.bones['hand_' + side].length; half = np.array(human.PHONE) * 0.5; sx = w['sx']
        R_ = np.array(ph.rotation_euler.to_matrix()); T = np.array(ph.location) + np.array((0.0, L, 0.0)); up_ = self.UP * (1.0 if over is None else over / self.OVER)
        Q, J = _finger_np(F, w['thumb']); c = (J[2] + 0.62 * (J[3] - J[2]) - T) @ R_; low = 1.0 if (R_.T @ -T)[1] > 0 else -1.0       # towards the wrist
        self.key = {}; self.err = 0.0; got = {}
        for iu, a_ in ((0, 0.012), (1, -0.012)):
            for il, b_ in ((0, -0.009), (1, 0.004)):
                p = w['thumb'].copy(); tg = (c[0] + sx * b_, c[1] + low * a_)
                for ih, h_ in ((0, 0.0004), (1, up_)):
                    p, _ = _lm(lambda y: np.array(_thumb_res(F, y, T, R_, half, 0.008, tg, h_, want=w['thumb'])), p, THUMB_LO, THUMB_HI, THUMB_ST, n=40); self.key[(iu, il, ih)] = _bone_q(F, p)
                    Q, J = _finger_np(F, p); g = (J[2] + 0.62 * (J[3] - J[2]) - T) @ R_; got[(iu, il, ih)] = g; self.err = max(self.err, math.hypot(g[0] - tg[0], g[1] - tg[1]) if ih == 0 else 0.0)
        self.span = float(np.linalg.norm(got[(0, 0, 0)][:2] - got[(1, 0, 0)][:2])); self.nr = 8

    def at(self, u, l, d):
        """the thumb with its tip u (0 low .. 1 higher) up the glass, l (0..1) to the thumb's side, d (0 hovering .. 1 on it)"""
        pb = self.P['arm'].pose.bones; K = self.key; m = lambda a, b, k: {n: a[n].slerp(b[n], k) for n in a}
        f = lambda iu, il: m(K[(iu, il, 1)], K[(iu, il, 0)], d); g = lambda iu: m(f(iu, 0), f(iu, 1), l)
        for n, q in m(g(0), g(1), u).items(): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q

    def pose(self, t, strokes, taps=()):
        """taps = [(second, u 0..1 up the glass, l 0..1 to the thumb's side)]: the tip goes there through the air, comes
        down at that second for about 0.1 s and lifts"""
        s3 = lambda x: (lambda y: y * y * (3.0 - 2.0 * y))(min(max(x, 0.0), 1.0)); sd = self.seed; u = 0.30 + 0.10 * math.sin(0.9 * t + sd) + 0.06 * math.sin(2.3 * t + 2.0 * sd); l = 0.45 + 0.3 * math.sin(0.5 * t + 1.3 * sd); d = 0.0; w = 0.0
        for x, ln, sdw in strokes:
            v = t - x
            if not -0.5 < v < 1.3: continue
            k = ss((v + 0.42) / 0.30) * (1.0 - ss((v - 0.56) / 0.62)); w = max(w, k)                    # how much this stroke owns the thumb
            go = ss((v + 0.02) / 0.48) - ss((v - 0.56) / 0.62)                                          # up the glass, back through the air
            u += k * ((0.08 - u) + (0.32 + 0.40 * ln) * go); l += k * (sdw - l)
            d = max(d, ss((v + 0.18) / 0.16) * (1.0 - ss((v - 0.30) / 0.15)))                            # down before it moves, off while still moving
        for x, tu, tl in taps:
            v = t - x
            if not -0.38 < v < 0.5: continue
            k = s3((v + 0.38) / 0.36) * (1.0 - s3((v - 0.14) / 0.34)); u += k * (tu - u); l += k * (tl - l)
            d = max(d, s3((v + 0.17) / 0.17) * (1.0 - s3((v - 0.04) / 0.18)))
        self.at(min(max(u, 0.0), 1.0), min(max(l, 0.0), 1.0), d)

FREE = dict(y=(0.65, -0.42, 0.56), down=0.2, inn=1.0, elbow=(-0.10, 0.08, -0.60))
def free_finger(P, side, point, normal, k=1.0, kf=None):
    """the free <side> hand's index fingertip on the world point `point` of a glass (facing along `normal`) that the other
    hand holds in front of the chest: the forearm comes across from its own side, the elbow low, the finger slopes down onto
    the glass, the other fingers curled. k = 0..1 of the way from what the arm was doing (kf = the same for the fingers)."""
    import human, meet
    from mathutils import Vector
    if k <= 0.0 and not kf: return
    sg = SG[side]; W = human._body_mw(P); iW = W.inverted(); s_ = '_' + side
    def put():
        h = iW @ Vector(point); nb = (iW.to_3x3() @ Vector(normal)).normalized(); sh = Vector(P['_M']['upperarm' + s_].translation)
        o = FREE; y = Vector((o['y'][0], sg * o['y'][1], o['y'][2])); y = ((y - nb * y.dot(nb)).normalized() - nb * o['down']).normalized()          # up along the glass from below and from its own side, 11 degrees down onto it, the palm half turned inwards: so the upper arm hangs and the elbow stays at the ribs (searched)
        z = -nb + Vector((0.0, -sg * o['inn'], 0.0)); r3 = human._frame(y, (z - y * z.dot(y)).normalized()); wrist = h - r3 @ Vector((0.0, 0.17, 0.0)) * (P['leg'] / 0.9)
        for _ in range(2):                                       # the second time with the fingertip where it really is
            human._arm_to(P, side, wrist, r3, sh + Vector((o['elbow'][0], sg * o['elbow'][1], o['elbow'][2])), free=(tuple(nb), tuple(h), 30.0))
            meet._fingers(P, side, meet.POINT['fing'], meet.POINT['thumb']); _upd()
            tip = act._bs(P) @ P['arm'].pose.bones['index_03' + s_].tail; wrist = wrist + (h - tip)
    act.blend_to(P, side, put, max(k, 1e-4), k if kf is None else kf, lift=0.06, elbow=(-0.5, 0.1 * sg, -1.4))       # the elbow stays low on the way up and down

def phone_read(P, at=(0, 0), face=0.0, seconds=8.0, scrolls=None, glances=(), side='r', take='113_21_stand', a=1.6, mirror=False, span=None,
               lift=0.45, reach=0.5, grip='palm', head=0.5, seed=1, other=None, base=None, floor_z=None, space=None):
    """he stands and reads the phone he already holds in one hand: head down, the phone drifting a little, the thumb
    waiting over the glass and scrolling now and then (scrolls = the seconds; None = an uneven rhythm from `seed`,
    every 1.2-3 s, sometimes two in a row). glances = seconds at which he looks up for a moment (about 0.9 s) and back.
    other = a second at which the free hand comes up for a moment (about 1.9 s in all): its index finger taps the glass
    and swipes once, and the hand goes down again (None = never).
    P needs human.add_phone(P, side). Any length: the standing take plays on. For a second reader next to the first
    give mirror=True and another a (start in the take) and seed.

        a = hands.phone_read(P, (0, 0), 0.0, seconds=10.0, glances=(6.2,)); a.pose(t); a.marks['scrolls']
    A raised floor / a moving bus: floor_z=, base=, space= (act.floor_base, act.to_world).
    """
    import human, meet
    from mathutils import Vector
    sg = SG[side]; ph = P['ph']; m = stand(P, at, face, take, a, a + seconds, mirror=mirror, span=span)
    m = body(m, P, -2.0, 1.0, seconds + 4.0, 1.0, lean=4.0, shift=(-0.012, 0.0))                              # over the phone all the time
    for g in glances: m = meet.sigh(body(m, P, g - 0.1, 0.45, 0.5, 0.6, lean=-2.5), g + 0.1)                                      # the chest comes up a little with the eyes
    if other is not None: m = body(m, P, other - 0.08, 0.65, 0.75, 0.9, turn=5.0 * sg, lean=1.5)                                   # that shoulder comes forward with the free hand
    A = Actor(P, m, space=space, base=base, floor_z=floor_z); A.body_only(0.0)
    if scrolls is None:
        rng = np.random.default_rng(seed); scrolls = []; x = 0.9 + 0.8 * rng.random()
        while x < seconds - 0.8:
            late = [g + 1.5 for g in glances if g - 0.5 < x < g + 1.5] + ([other + 2.1] if other is not None and other - 0.4 < x < other + 2.1 else [])      # not while he looks up or the other hand is there: straight after it
            if late: x = max(late); continue
            scrolls.append(round(float(x), 2))
            x += 0.62 + 0.1 * rng.random() if rng.random() < 0.3 else 1.2 + 1.8 * rng.random()
    ev = [(x, 'scroll') for x in scrolls]; A.marks = dict(scrolls=tuple(scrolls), glances=tuple(glances))
    def held():
        t = P.get('t') or 0.0; w = 0.6 * math.sin(0.9 * t + 0.4 + seed) + 0.4 * math.sin(2.1 * t + 2.0 * seed)
        push = sum(math.exp(-((t - x - 0.15) / 0.12) ** 2) for x in scrolls)                                  # the phone gives a little under the thumb
        up = sum(env(t, g + 0.12, 0.45, 0.35, 0.6) for g in glances)                                           # the arm sinks a little while he looks up
        phone_low(P, side, dz=0.16 * (lift - 0.45) + 0.007 * w - 0.004 * push - 0.055 * up, dx=0.17 * (reach - 0.5) + 0.006 * math.sin(0.6 * t + 2.0 + seed) + 0.015 * up)
    read, _ = _phone_fit(P, side, held, grip); pr = Prop(P, ph, side, 'phone'); pr.keep(); A.props.append(pr)
    th = _Glass(P, side, read, seed); A.marks['thumb_err'] = round(th.err, 4); A.marks['thumb_span'] = round(th.span, 4)
    rs = np.random.default_rng(seed + 7); st = [(x, float(rs.random()), float(rs.random())) for x in scrolls]      # no two strokes alike
    A.arm(side).to(-1.0, 0.5, read)                                                                           # in the hand from the first frame
    A.extra.append(lambda t: th.pose(t, st))
    if other is not None:
        fs = 'l' if side == 'r' else 'r'; A.marks['other'] = other
        def second(t):
            k = act.bell((t - other) / 0.80) * (1.0 - act.bell((t - other - 1.25) / 0.95))
            kf = ss((t - other) / 1.05) * (1.0 - ss((t - other - 1.20) / 1.05))
            if k <= 0.0 and kf <= 0.0: return
            Mw = ph.matrix_world; bb = [Vector(c) for c in ph.bound_box]; dim = [max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)]; an = dim.index(min(dim)); al = dim.index(max(dim))
            c = sum(bb, Vector()) / 8.0; n = Mw.to_3x3().col[an].normalized(); n = n if n.dot(human.eye_world(P) - Mw @ c) > 0 else -n; up = Mw.to_3x3().col[al].normalized(); up = up if up.z > 0 else -up
            v = t - other - 0.80; d = ss(v / 0.10) * (1.0 - ss((v - 0.06) / 0.10)) + ss((v - 0.26) / 0.10) * (1.0 - ss((v - 0.50) / 0.10)); sw = ss((v - 0.32) / 0.25)      # a tap, then a short swipe up
            clear_ = 0.05 * (1.0 - ss((v + 0.42) / 0.34) + ss((v - 0.46) / 0.24))                      # in over the glass from in front of it and off it again the same way: never through the phone's edge
            free_finger(P, fs, Mw @ c + n * (0.5 * dim[an] + 0.003 + clear_ + 0.014 * (1.0 - min(1.0, d))) + up * (0.018 + 0.022 * sw), n, k, kf)
        A.extra.append(second)
    far = lambda t: tuple(human._body_mw(P) @ Vector((4.0, 0.9 * sg * -1.0, 1.55)))
    def scr(t):                                                       # the eyes move down the text and jump back up with a scroll
        past = [0.0] + [x for x in scrolls if x <= t]; u = t - past[-1]; g = min(1.0, u / 1.6)
        if len(past) > 1: g0 = min(1.0, (past[-1] - past[-2]) / 1.6); g = g0 + (g - g0) * ss(u / 0.35)
        return tuple(ph.matrix_world @ Vector((0.0, 0.02 - 0.03 * g, 0.0)))
    K = [(0.0, scr)]
    for g in glances: K += [(g, far), (g + 0.9, scr)]
    A.gaze = act.Gaze(K, head=head)
    return A

def hand_for(P, prop, side, world):
    """the hand-bone matrix (body space) that puts a hand-parented prop at a world matrix, as it sits in the hand now"""
    import human
    from mathutils import Matrix
    L = human._hand_len(P, side); loc = Matrix.Translation((0.0, L, 0.0)) @ prop.matrix_parent_inverse @ prop.matrix_basis
    return human._body_mw(P).inverted() @ world @ loc.inverted()

def take_ticket(P, at=(0, 0), face=0.0, ticket=None, t0=0.5, side='r', name='card', take='113_21_stand', a=0.0, seconds=7.6, pull=0.07, away=None, glance=True,
                base=None, floor_z=None, space=None):
    """she stands at a machine; a slip lies in its tray (ticket = its world Matrix there: print up, its own y pointing away
    from her, the near edge free by 3-4 cm, about 0.8-0.95 m up and 0.35-0.45 m in front of her). She looks, the arm
    reaches (the shoulder stays low, the trunk hardly bends), the thumb comes down on top of the near edge, she draws the
    slip `pull` metres out along its own length, brings it up and reads it, looks up for a moment (glance), and puts it
    in the trouser pocket of `side` from second `away` (default marks['read'] + 1.75; False = she keeps it and reads on).
    The slip lies still until the fingers close. P[name] = human.add_card(P, side, name=name) (any size).

        a = hands.take_ticket(P, (0, 0), 0.0, ticket=tray_matrix, t0=0.5); a.pose(t); a.marks['grab']
    A raised floor / a moving bus: floor_z=, base=, space= (act.floor_base, act.to_world).
    """
    import human, meet
    from mathutils import Vector, Matrix
    sg = SG[side]; card = P[name]; m = stand(P, at, face, take, a, a + seconds)
    t1 = t0 + 0.25; T = dict(look=t0, reach=t1, grab=t1 + 0.95, up=t1 + 1.32, read=t1 + 2.25); keepit = away is False
    away = 1e6 if keepit else T['read'] + 1.75 if away is None else away
    T.update(away=away, pocket=away + 1.05, let=away + 1.25, end=away + 2.3)
    A = Actor(P, m, space=space, base=base, floor_z=floor_z); A.body_only(0.0)
    d = (to_body(P, tuple(ticket.translation)) - human._torso(P, P['rest']['upperarm_' + side])).length; far = max(0.0, min(1.0, (d - 0.42) / 0.2))
    m = body(m, P, t0 + 0.05, 0.75, 0.50, 0.9, lean=3.0 + 6.0 * far, turn=-(6.0 + 5.0 * far) * sg, tip=1.5 * sg, shift=(0.02 + 0.03 * far, 0.01 * sg))   # that shoulder comes forward with the arm, the back stays long
    m = body(m, P, T['up'] + 0.2, 0.8, 9.0 if keepit else away - T['up'] - 1.0, 0.8, lean=2.0)
    m = meet.weight_shift(m, T['read'] - 0.3, 0.025 * sg, dur=1.1)
    if not keepit: m = body(m, P, away + 0.1, 0.5, 0.75, 0.8, tip=-3.5 * sg, turn=5.0 * sg, shift=(0.0, -0.015 * sg), lean=2.0); m = meet.weight_shift(meet.sigh(m, T['let'] + 0.35), T['let'] + 0.40, -0.03 * sg, dur=1.0)      # put away: a breath out, the weight over
    A = Actor(P, m, space=space, base=base, floor_z=floor_z); A.marks = T; A.body_only(0.0)
    sh = lambda: human._torso(P, P['rest']['upperarm_' + side]); pin = lambda o=0.0: pinch(P, side, name, 'y', o)
    pin()
    def at_tray(back=0.0, up=0.0):
        def f():
            pin(); S = _space_m(P); H = hand_for(P, card, side, ticket if S is None else S @ ticket); w = H.translation + H.to_3x3() @ Vector((0.0, -back, 0.0)) + Vector((0, 0, up))
            human._arm_to(P, side, w, H.to_3x3(), Vector((-0.15, sg * 0.22, sh().z - 0.55)), free=(H.to_3x3() @ Vector((0, 1, 0)), w, 20.0))
        return f
    gl = T['read'] + 0.80
    def reading():
        t = P.get('t') or 0.0; w = 0.6 * math.sin(1.3 * t) + 0.4 * math.sin(0.7 * t + 1.0); e = meet._eye0(P); k = P['leg'] / 0.9; pin()
        dn = env(t, gl + 0.05, 0.45, 0.35, 0.6) if glance else 0.0; tl = 0.10 * math.sin(0.9 * t + 0.5) + 0.12 * env(t, T['read'] + 0.35, 0.3, 0.2, 0.4)      # sinks a little while she looks up; the slip tilts to the light
        C = Vector((sh().x + 0.40 * k, sg * 0.05 + 0.004 * w, e.z + (-0.43 - 0.04 * dn) * k + 0.006 * w)); z = ((e - C).normalized() + Vector((-0.10, 0.50 * sg, 0.40 + tl))).normalized()
        y = Vector((0.9, -0.55 * sg, 0.25)); y = (y - z * y.dot(z)).normalized(); r3 = human._hand_r(P, name, Matrix((y.cross(z), y, z)).transposed())
        human._arm_to(P, side, C - r3 @ human._card_off(P, name), r3, Vector((-0.15, sg * 0.15, sh().z - 0.60)), free=(z, C, 35.0))
    q = pinch(P, side, name, 'y')[1]; wide = P['_hx_pin'][(side, name, 'y')][2]
    def kept(fn, f=None): k = Kept(P, side, fn, prop=card); k.q = f or q; return k
    grab, near, read, out = kept(at_tray()), kept(at_tray(0.045, 0.015), wide), kept(reading), kept(at_tray(pull, 0.004)); pr = Prop(P, card, side, 'pinch', ease=0.10); pr.keep(); A.props.append(pr)
    pr.plan = [(-1e9, ticket.copy()), (T['grab'], 'hand')]
    arm = A.arm(side)
    arm.to(t1, 0.80, near, lift=0.03, grip=(0.0, 1.0))                 # out to it, the thumb up and the index under
    arm.to(t1 + 0.46, 0.50, grab, lift=0.0, curve=ss, grip=(0.1, 1.0))           # the thumb comes down on it
    arm.to(T['grab'] + 0.10, 0.36, out, lift=0.0, curve=ss)                         # drawn out along its own length
    arm.to(T['up'] + 0.08, T['read'] - T['up'] - 0.08, read, lift=0.02)
    if not keepit:
        po = dict(CARD_POCKET, down=-0.030, fwd=0.0, fy=(0.12, -0.35, 1.0), elbow=(-0.80, 0.10, -0.22)); flat = {n: v.slerp(shape(P, side, 'open')[n], 0.35) for n, v in q.items()}
        def inside(d_, f=None): return lambda: (pocket(P, side, d_, po), set_fingers(P, side, f or q))
        pr.plan.append((T['let'], inside(1.0)))
        arm.to(away, 0.85, inside(0.0), lift=0.0, elbow=(-0.4, 0.2 * sg, -0.1)); arm.to(away + 0.62, 0.52, inside(1.0), lift=0.0, curve=ss)
        arm.to(T['let'] - 0.02, 0.32, inside(1.0, flat), lift=0.0, curve=ss); arm.to(T['let'] + 0.08, 0.42, inside(0.15, flat), lift=0.0, curve=ss); arm.to(T['let'] + 0.34, 0.80, None, lift=0.0, elbow=(-0.4, 0.2 * sg, 0.0))      # out the way it went in, then down
    tk = globals()['at'](card); fwd = lambda t: tuple(human._body_mw(P) @ Vector((2.0, 0.0, 1.25))); far_ = lambda t: tuple(human._body_mw(P) @ Vector((3.0, 2.2 * sg, 1.35)))
    tray = lambda t: tuple(act.to_world(P, tuple(ticket.translation), None, P.get('_space')))
    K = [(0.0, fwd), (max(0.1, T['grab'] - 1.05), tray), (T['grab'] + 0.1, tk)]
    if glance: K += [(gl, far_), (gl + 0.70, tk)]
    if not keepit: K += [(away + 0.05, lambda t: tuple(human._body_mw(P) @ (P['_M']['thigh_' + side].translation + Vector((0.40, 0.05 * sg, 0.0))))), (away + 1.0, far_)]
    A.gaze = act.Gaze(sorted(K, key=lambda k: k[0]), head=0.6)
    return A

TOP = dict(fing={'index': (60, 16, 6), 'middle': (64, 18, 6), 'ring': (67, 20, 8), 'pinky': (70, 24, 10)},
           thumb=dict(swing=15.0, flat=10.0, j2=0.0, j3=0.0), over=0.016)       # the thumb's tip 1.7 cm behind the finger tips (searched once on pax_f)
EDGE = dict(TOP, fing={'index': (54, 26, 12), 'middle': (57, 29, 13), 'ring': (65, 34, 15), 'pinky': (69, 40, 19)}, over=0.016)       # as people pinch a card's rear end: index and middle pads on it, softly bent; ring and little finger folded further in
def edge_grip(P, side='r', name='card', o=None):
    """put the card in the hand held by one short edge between the thumb's pad (behind it) and the pads of the fingers (in
    front), the knuckles bent, so the card stands square to the forearm: the way a card is laid flat on a reader that
    faces you, with the wrist straight. Worked out once per figure, hand and card and kept: the fingers open and the
    thumb backs off until no skin is in the card (grasp.check). Returns dict(q = the fingers, n = the card's normal in
    the hand bone, hits = skin triangles still in the card)."""
    import human, meet, grasp
    from mathutils import Vector, Matrix
    keep = P.setdefault('_hx_edge', {}); key = (side, name)
    if key in keep: P[name].matrix_basis = keep[key]['basis'].copy(); _upd(); return keep[key]
    o = dict(EDGE if WRAP_ON else TOP, **(o or {})); pb = P['arm'].pose.bones; c = P[name]; s_ = '_' + side; old = human.ALIVE; human.ALIVE = 0.0
    def put(open_=0.0, back=0.0):
        f = {k: (v[0] - open_, v[1], v[2]) for k, v in o['fing'].items()}; th = dict(o['thumb'], flat=o['thumb']['flat'] - back)
        meet._fingers(P, side, f, th); _upd()
    try:
        put(); Hi = pb['hand' + s_].matrix.inverted(); L = pb['hand' + s_].length
        F = Hi @ ((pb['index_03' + s_].tail + pb['middle_03' + s_].tail) * 0.5); T = Hi @ pb['thumb_03' + s_].tail
        n = (F - T).normalized(); z = Vector((0, 0, 1)); x = (z - n * z.dot(n)).normalized(); y = n.cross(x)      # the card goes on from the pads the way the palm looks
        size = c.get('afk_size', human.CARD)
        c.location = (F + T) * 0.5 + x * (size[0] / 2 - o['over']) - Vector((0, L, 0)); c.rotation_euler = Matrix((x, y, n)).transposed().to_euler()
        hid = c.hide_render; c.hide_render = False; ms = grasp._meshes([c]); op = bk = 0.0
        def hits(thumb):
            hb = grasp.check(P, ms, side, where=True).get('bones', {}); return sum(v for k, v in hb.items() if k.startswith('thumb') == thumb)
        while op < 24.0 and hits(False) > 0: op += 2.0; put(op, bk)
        while bk < 30.0 and hits(True) > 0: bk += 2.5; put(op, bk)
        left = hits(True) + hits(False); c.hide_render = hid
    finally: human.ALIVE = old
    P.setdefault('grasp_placed', set()).add(c.name)
    keep[key] = dict(q=fingers(P, side), n=n, hits=left, open=op, back=bk, basis=c.matrix_basis.copy()); return keep[key]

TAP_TILT = -40.0; TAP_TIP = -29.0      # degrees the card's free end hangs below level on the reader (minus: it points up, so the forearm comes in from below and the wrist stays straight); TAP_TIP: see tap_reader(tip)
def walk_stop_walk():
    """a calm walk up, a stop of about 1.2 s and a walk on, as one Motion: CMU 16_34 (slow walk, stop) into 82_08 (stand
    still; casual walk forward), joined while both stand. Stored as the take 'walk_stop_walk'; marks 'stop' (both feet
    down) and 'go' (the first step leaves)."""
    try: return act.load('walk_stop_walk')
    except FileNotFoundError: pass
    a = act.load('16_34').cut(0.2); b = act.load('82_08').cut(0.0, 12.6)
    m = act.join2(a, b, ta=2.45, tb=8.20, blend=0.5); m.marks = {'stop': 1.95, 'go': 3.15}
    return m

def tap_reader(P, reader, stop=(0, 0), face=0.0, side='r', name='card', touch=None, hold=0.42, motion=None, face_n=None, base=None, floor_z=None, space=None, over=0.0, gap=0.031, tip=TAP_TIP):
    """she walks up to a check-in pole, slows into a short stop, taps her card on the reader and walks on: captured
    walking with a stop in it (walk_stop_walk(), or your own Motion with marks 'stop' and 'go'), feet planted.
    reader = world point on the reader's screen; stop = where the pelvis stands, face = the way she walks. The card is
    in her hand all the way (carried in the swinging hand); it touches the reader at `touch` (default: 0.15 s after
    both feet are down) for `hold` seconds; the reach starts during the last step. Keep the reader within about 0.45 m
    of that shoulder so the elbow stays bent: a.marks['reach_m'] says how far it is.
    face_n = the way the reader faces; with an upward part (a head tilted back) the card lies along the tilted glass.
    over = metres the card's middle stays short of the reader point (0 = right on it), gap = metres off the
    glass, tip = degrees (minus: the free end leans in to the glass, so the fingers behind the card have room).

        a = hands.tap_reader(P, reader_point, stop=(0, 0), face=0.0); a.pose(t); a.marks['touch'], a.marks['off']
    A raised floor / a moving bus: floor_z=, base=, space= (act.floor_base, act.to_world).
    """
    import human, meet, travel
    from mathutils import Vector, Matrix
    sg = SG[side]; L = act.Geom(P).leg; card = P[name]; m = motion or walk_stop_walk(); t_stop = m.marks['stop']; touch = t_stop + 0.15 if touch is None else touch
    t_go_ = m.marks['go']; m = calm_head(m, 0.5).place((stop[0] / L, stop[1] / L), face, at=0.5 * (t_stop + t_go_))
    m = travel.pass_wide(m, t_go_ + 0.1, side, 0.10 / L)                                            # room to the post as she walks on
    off = touch + hold; T = dict(reach=touch - 0.94, touch=touch, off=off, away=off + 0.95, stop=t_stop, go=t_go_)
    m = body(m, P, touch - 0.9, 0.6, hold + 0.35, 0.7, turn=7.0 * sg, lean=4.0, tip=-2.0 * sg)       # the chest turns the card side to the reader
    A = Actor(P, m, space=space, perf=travel.Walk(P, m, base=base, floor_z=floor_z)); A.marks = T; A.body_only(t_stop + 0.3)
    g = edge_grip(P, side, name); up = Vector((0, 0, 1))
    def on(g_=0.004, back=0.0, tip=0.0):
        """the card flat over the reader, its free half on the screen, the hand beside the reader on its own side, palm in;
        g_ = metres off the glass, back = metres towards her, tip = degrees the free end still stands off"""
        def f():
            W = human._body_mw(P); sh = W @ human._torso(P, P['rest']['upperarm_' + side]); rd = act.to_world(P, reader, None, P.get('_space'))
            n = act.to_world_dir(P, face_n, P.get('_space')) if face_n else (sh - rd); S = _space_m(P); up = Vector((0, 0, 1)) if S is None else (S.to_3x3() @ Vector((0, 0, 1))).normalized()
            if not face_n: n = n - up * n.dot(up)
            n.normalize(); up = (up - n * n.dot(up)).normalized()               # up along the glass
            t = up.cross(n) * sg                                                # along the glass, towards her own middle: the hand is on its own side of the reader, palm in (23 Dec 2026: it was the other way round, the hand turned outward)
            x = (t * math.cos(R(TAP_TILT)) - up * math.sin(R(TAP_TILT))); x = (x + n * math.sin(R(tip))).normalized(); z = -(n - x * n.dot(x)).normalized()
            C = rd + n * (g_ + back) - x * over; Wi = W.inverted(); Cb = Wi @ C; Rb = Wi.to_3x3() @ Matrix((x, z.cross(x), z)).transposed()
            r3 = human._hand_r(P, name, Rb); s0 = human._torso(P, P['rest']['upperarm_' + side])
            human._arm_to(P, side, Cb - r3 @ human._card_off(P, name), r3, Vector((-0.30, sg * 0.25, s0.z - 0.55)), free=(Rb.col[2], Cb, 30.0))
            set_fingers(P, side, g['q']); P.setdefault('held', {})[side] = ([card], 'pinch')
        return f
    tap = Kept(P, side, on(gap, 0.0, tip), prop=card); tap.q = g['q']
    near = Kept(P, side, on(0.044 + gap, 0.03, 10.0), prop=card); near.q = g['q']
    A.marks['grip'] = (g['hits'], g['open'], g['back'])
    A.marks['reach_m'] = round(float((to_body(P, reader) - human._torso(P, P['rest']['upperarm_' + side])).length), 3)
    pr = Prop(P, card, side, 'pinch'); pr.keep(); A.props.append(pr)
    A.pre.append(lambda t: set_fingers(P, side, tap.q))                                             # carried in the swinging hand
    A.pre.append(lambda t: act._hang(P, 'l' if side == 'r' else 'r', 1.0))                          # the free hand stays loosely curled through the swing (no curl that comes and goes with it)
    arm = A.arm(side)
    arm.to(T['reach'], 0.86, near, lift=0.05, elbow=(-0.35, 0.5 * sg, -0.35))                      # the elbow swings out and back on the way, never through the body
    arm.to(touch - 0.16, 0.18, tap, lift=0.0, curve=ss)                                            # the last centimetres straight onto the glass, flat
    arm.to(off, 0.30, near, lift=0.0, curve=ss)
    arm.to(off + 0.16, 0.80, None, lift=0.02, elbow=(-0.35, 0.5 * sg, -0.35), curve=lambda u: ss(u) ** 0.9)
    A.gaze = act.Gaze([(0.0, None), (touch - 1.0, tuple(reader)), (off + 0.12, None)], head=0.7, space=space)     # she watches it land and waits for the reader's answer
    A.after.append(lambda t: meet.nod(P, t, [off - 0.12], 4.0, 0.5))                              # beep: fine
    A.after.append(lambda t: P.setdefault('_pin', {}).update({side: env(t, touch - 0.40, 0.35, hold + 0.05, 0.35)}))      # clear.keep may swing the elbow, not take the card off its place
    return A
