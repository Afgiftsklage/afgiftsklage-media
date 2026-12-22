"""pipeline3d/humans/meet.py: two people who deal with each other: a passenger and a ticket inspector (22 Dec 2026, on act.py).

A card that really changes hands (the giver starts, the taker's hand leaves a moment later, both hold it for half a
second, the giver lets go only after the taker has it, her arm comes back a beat later), a phone held up for a scanner
that comes up from the hip, points, is pressed and goes back to the chest to be read, and an inspector who walks up to a
seat, stops, turns and speaks. Bodies come from captured takes (act.Performance), the arms from the kit's holds, the
eyes from act.Gaze. Every frame can be posed in any order.

    import human, act, meet
    human.add_card(her, 'r'); human.add_card(insp, 'r')              # the two ends of ONE card: only one shows at a time
    give = meet.Handover(her, insp, t0=1.0, after=meet.card_read)    # she gives at second 1.0, he then reads it
    back = meet.Handover(insp, her, t0=give.t_end + 1.4, before=meet.card_read)
    b_her = meet.standing(her, (0, 0), 0.0, 9.0, 'listen', leans=[give, back], toward=(1, 0))    # a captured body under her
    b_in = meet.standing(insp, (1, 0), math.pi, 9.0, 'calm', leans=[give, back], toward=(0, 0))
    def pose(t):
        b_her.pose(her, t); b_in.pose(insp, t)                       # bodies first
        (give if t < back.t0 - 0.3 else back).pose(t)                # then the card and the two arms
        ...act.Gaze(...).pose(P, t) last (give.card_point is a target that follows the card)

    sc = meet.Scan(insp, him, t0=1.2)                                # insp: add_scanner(insp, 'l'); him: add_phone(him, 'r')
    sc.pose(t)                                                       # after both bodies; sc.t_press, sc.t_read, sc.t_end
    b = meet.walk_up(insp, (3.75, -0.72), (0.8, -0.62), (0.1, 0.0), 9.0)    # walks 3 m, turns to the seat at (0.1, 0), stands, small talking gesture
    b.pose(insp, t); meet.scanner_hang(insp, 'l')                    # b.t_stop, b.t_say, b.t_said
    meet.phone_up(him, human.eye_world(insp), act.bell((t - b.t_say - 0.9) / 0.85), 'r', t)     # the seated one: from reading to held out

Takes: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), cut short into motions/takes/meet_*.npz (store()).
"""
import math
import numpy as np
import act
from act import ss, bell, FPS

# ---------------------------------------------------------------- takes
# name: (CMU take, from s, to s)
SOURCES = {'meet_listen': ('18_08', 2.6, 9.7),       # the listener in a conversation
           'meet_calm': ('111_28', 6.2, 9.0),        # standing still, upright, arms hang, one small weight shift
           'meet_sit': ('114_05', 0.0, 11.0),        # sitting in a chair
           'meet_walkturn': ('83_37', 0.55, 5.15),   # starts to walk, 3 m, stops with a quarter turn to the right
           'meet_gesture': ('19_08', 0.4, 2.5)}      # a talker's small forearm gesture, upper arms stay down

def store():
    """cut the takes this module uses out of the full CMU clips (ACT_TAKES) into motions/takes/ (run once)"""
    for k, (src, a, b) in SOURCES.items(): act.save(act.load(src).cut(a, b), k); print('saved', k)

def take(name):
    """a stored take of this module, or (before store() has run) its cut from the full clip"""
    try: return act.load('meet_' + name)
    except FileNotFoundError:
        src, a, b = SOURCES['meet_' + name]; return act.load(src).cut(a, b)

def _win(n, a, b, ease=0.45):
    """0..1 over frames: up from second a over `ease`, down to second b"""
    t = np.arange(n) / FPS
    return ss((t - a) / ease) * (1 - ss((t - (b - ease)) / ease))

def lean_to(m, spans, toward, deg=5.0, shift=0.025):
    """a standing take leaning a little towards a point while something is exchanged. spans = [(from s, to s)],
    toward = (x, y) in the take's own units (metres / leg). The chest tips deg degrees, the hips come shift (m / leg)."""
    k = np.zeros(m.n)
    for a, b in spans: k = np.maximum(k, _win(m.n, a, b))
    h = m.heading(); p = m.pos['pelvis'][:, :2]; d = np.asarray(toward, float)[None] - p
    ang = np.arctan2(d[:, 1], d[:, 0]) - h; d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    out = m.add_turn('chest', (0, 1, 0), deg * k * np.cos(ang)).add_turn('chest', (1, 0, 0), deg * k * np.sin(ang))
    out.pos['pelvis'][:, :2] += d * (shift * k)[:, None]
    return out

def standing(P, xy, face, seconds, take_name='listen', leans=(), toward=None, start=0.0, deg=5.0, mirror=False, sway=0.6):
    """a person standing at xy (m), facing face (rad), for `seconds`, on a captured calm take; leans = things with
    .t0 and .t_end (a Handover, a Scan) during which the body leans towards the point toward (m). -> act.Performance"""
    L = act.Geom(P).leg; m = take(take_name)
    if mirror: m = m.mirror()
    m = m.cut(start, start + seconds + 0.2)
    if m.seconds < seconds: m = m.resample(_pingpong(m.n, int(seconds * FPS) + 2))
    m = m.place((0, 0), face, at=0.0); h = m.heading()
    m = m._turn(face - float(h.mean()), m.pos['pelvis'][0, :2].copy(), (0, 0))            # the mean heading is the facing
    c = m.pos['pelvis'][:, :2].mean(0); m.pos['pelvis'][:, :2] = c + (m.pos['pelvis'][:, :2] - c) * sway     # the hips' travel over the feet
    m = m._turn(0.0, (0, 0), np.array(xy, float) / L - c)
    if leans and toward is not None:
        m = lean_to(m, [(x.t0 - 0.1, x.t_end + 0.1) for x in leans], np.array(toward, float) / L, deg)
    return act.Performance(P, m)

def seated(P, seat, face, seconds, leans=(), toward=None, start=0.0, deg=9.0, mirror=False):
    """a person sitting on a seat (seat = world point on the cushion under the hips, as human.sit; face = the way they
    look) for `seconds`, on a captured take, both feet on the floor; leans as in standing(). -> act.Performance"""
    L = act.Geom(P).leg; src = take('sit')
    if mirror: src = src.mirror()
    both = (src.con['l'].min(1) > 0) & (src.con['r'].min(1) > 0)       # the actor stretches and crosses the legs: not on a bus seat
    for sd in act.SIDES:
        src.pos['ank_' + sd][:] = np.median(src.pos['ank_' + sd][both], 0); src.con[sd][:] = 1.0
        for c in ('foot_' + sd, 'ball_' + sd): q = src.q[c][both].mean(0); src.q[c][:] = q / np.linalg.norm(q)
        kd = act._n(src.d['knee_' + sd][both].mean(0)[None])[0]; src.d['knee_' + sd] = act._n(0.25 * src.d['knee_' + sd] + 0.75 * kd)
    m = src.resample(_pingpong(src.n, int((seconds + 0.3) * FPS) + 2, int(start * FPS)))
    m = act.seat_fit(m, P, seat, face, z_stand=1.03)
    if leans and toward is not None:
        m = lean_to(m, [(x.t0 - 0.1, x.t_end + 0.1) for x in leans], np.array(toward, float) / L, deg, shift=0.0)
    return act.Performance(P, m)

def walk_up(P, start, stop, to, seconds, say=None, hand='r', stand='calm', gesture=0.8):
    """someone walks from start to stop (m, about 3 m apart), turns to the point `to` (m) during the last steps, stands
    there on a calm take and, at second `say` (default 0.35 s after standing), makes a small talking gesture with one
    forearm. -> act.Performance with .t_stop (stands), .t_say, .t_said (gesture over).
        b = meet.walk_up(insp, (3.4, -0.7), (0.7, -0.6), seat_xy, S.dur);  b.pose(insp, t)"""
    L = act.Geom(P).leg; s0, s1, tt = (np.array(v[:2], float) / L for v in (start, stop, to))
    d = s1 - s0; h0 = math.atan2(d[1], d[0]); face = math.atan2(tt[1] - s1[1], tt[0] - s1[0])
    w = take('walkturn')
    if act.unwrap_near(face, h0) - h0 > 0: w = w.mirror()               # the actor turns right
    h = w.heading(); i = int(np.argmax(np.abs(h - h[:60].mean()) > math.radians(10))); p = w.pos['pelvis'][:, :2]
    v = p[i] - p[0]; w = w._turn(h0 - math.atan2(v[1], v[0]), p[0].copy(), s0 - p[0])   # the walk points at the stop
    w = w.steer(face=face, a=i / FPS - 0.3).steer(xy=s1, a=0.3, b=i / FPS + 0.3)    # the turn as wide as needed; the steps as long
    n = int(seconds * FPS) + 2; st = take(stand); st = st.cut(0.0, min(st.seconds, 3.1)); st = st.resample(_pingpong(st.n, max(n - w.n + 40, 60)))
    m = act.join2(w, st, ta=w.seconds - 0.2, tb=0.2, blend=0.5)
    pf_say = w.seconds + 0.15 if say is None else say
    if gesture:
        g = take('gesture'); o = g.resample(np.clip(np.arange(m.n) - int(pf_say * FPS), 0, g.n - 1).astype(float))
        m = m.overlay(o, 'arm_' + hand, gesture * _win(m.n, pf_say, pf_say + g.seconds, 0.4))
    pf = act.Performance(P, m); pf.t_stop = w.seconds - 0.2; pf.t_say = pf_say; pf.t_said = pf_say + (g.seconds if gesture else 0.0)
    return pf

def _pingpong(n, length, start=0):
    i = (np.arange(length) + start) % (2 * (n - 1)); i = np.where(i < n, i, 2 * (n - 1) - i).astype(float)
    return np.clip(act.smooth(i[:, None], 9.0)[:, 0], 0, n - 1)       # the turn-round is eased: the take slows, stops and runs back

# ---------------------------------------------------------------- a card held by one end (so another hand can take the other)
# The kit's 'show' grip lays the card across the whole palm. To give it away it is held as people hold a card they hand
# over (a key pinch): flat on the thumb side of the curled index finger, the thumb pad on top, two thirds of it sticking
# out past the hand. The place in the hand is worked out from the figure's own finger bones, so it fits every cast member.
GIVE = dict(back=0.016, fing={'index': (28, 42, 22), 'middle': (36, 50, 24), 'ring': (40, 50, 24), 'pinky': (44, 52, 26)},
            thumb=dict(swing=-14.0, flat=-52.0, j2=24.0, j3=22.0),
            open={'index': (18, 26, 12), 'middle': (26, 34, 16), 'ring': (34, 42, 20), 'pinky': (40, 46, 22)},
            thumb_open=dict(swing=-22.0, flat=16.0, j2=6.0, j3=6.0))

def _fingers(P, side, tab, th):
    import human
    for f, angs in tab.items():
        for j, a in zip((1, 2, 3), angs): human._curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a), side)
    human._thumb_set(P, side, th)

def _finger_q(P, side):
    import grasp
    pb = P['arm'].pose.bones; return {n: pb[n].rotation_quaternion.copy() for n in grasp._bones(side)[1:]}

def give_grip(P, side='r', name='card'):
    """put the card in the hand the way it is handed over and close the fingers on it. Worked out once per figure,
    hand and card and kept (P['meet_pinch']): the card lies on the side of the index finger, the thumb comes down from the
    open hand until its skin meets the card. So every frame gets the same hold whatever was posed before."""
    import human, grasp, bpy
    from mathutils import Vector, Matrix
    keep = P.setdefault('meet_pinch', {}); key = (side, name)
    if key in keep: return keep[key]
    arm = P['arm']; pb = arm.pose.bones; B = arm.data.bones; o = P[name]; s_ = '_' + side
    Mi = B['hand' + s_].matrix_local.inverted(); L = B['hand' + s_].length
    f = ((Mi @ B['middle_03' + s_].tail_local) - (Mi @ B['middle_01' + s_].head_local)).normalized()        # along the fingers
    A = (Mi @ B['index_01' + s_].head_local) - (Mi @ B['ring_01' + s_].head_local); A = (A - f * A.dot(f)).normalized()   # to the thumb side
    on = human.ALIVE; human.ALIVE = 0.0
    _fingers(P, side, GIVE['open'], GIVE['thumb_open']); q0 = _finger_q(P, side)
    _fingers(P, side, GIVE['fing'], GIVE['thumb']); q1 = _finger_q(P, side); human.ALIVE = on
    def put(d, x):
        for n in q0:
            if n.startswith(d): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q0[n].slerp(q1[n], x)
        bpy.context.view_layer.update()
    for d in ('index', 'middle', 'ring', 'pinky'): put(d, 1.0)
    put('thumb', 0.0)
    Hi = pb['hand' + s_].matrix.inverted(); i1, i2 = pb['index_01' + s_], pb['index_02' + s_]; q = Hi @ i2.head.lerp(i2.tail, 0.55)
    n = (Hi.to_3x3() @ (i1.tail - i1.head)).cross(Hi.to_3x3() @ (i2.tail - i2.head)).normalized()      # the plane the index finger curls in
    A = n if n.dot(A) > 0 else -n; f = (f - A * f.dot(A)).normalized()
    size = o.get('afk_size', human.CARD); y = A.cross(f); R3 = Matrix((f, y, A)).transposed()
    hid = o.hide_render; o.hide_render = False; ms = grasp._meshes([o])
    def hits(thumb):
        bpy.context.view_layer.update(); h = grasp.check(P, ms, side, where=True).get('bones', {})
        return sum(v for n, v in h.items() if n.startswith('thumb') == thumb)
    def place(r): o.location = q + A * r + f * (size[0] / 2 - GIVE['back']) - Vector((0, L, 0)); o.rotation_euler = R3.to_euler()
    r = 0.030; place(r)                                          # the card comes down onto the side of the index finger
    while r > 0.003 and hits(False) == 0: r -= 0.001; place(r)
    r += 0.001; place(r); base = hits(True)
    lo, hi = 0.0, 1.0; put('thumb', 1.0)                         # the thumb comes down onto the card
    if hits(True) > 0:
        for _ in range(7):
            mid = 0.5 * (lo + hi); put('thumb', mid)
            if hits(True) > 0: hi = mid
            else: lo = mid
    else: lo = 1.0
    put('thumb', lo); o.hide_render = hid; P.get('grasp_placed', set()).add(o.name)
    keep[key] = dict(q=_finger_q(P, side), open=q0, r=r, thumb=lo, base=base)
    return keep[key]

def _pinch(P, side, name, open_=0.0):
    import bpy
    g = give_grip(P, side, name); pb = P['arm'].pose.bones; k = 0.45 * min(max(open_, 0.0), 1.0)      # not flung open: a thumb's width
    for n, q in g['q'].items(): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q.slerp(g['open'][n], k) if k > 0 else q
    P.setdefault('held', {})[side] = ([P[name]], 'pinch')
    bpy.context.view_layer.update()

def card_hold(P, C, R3, side='r', name='card', open_=0.0):
    """<side> hand holds its card by one end with the card's centre at world point C and the card turned R3 (world 3x3:
    x = the card's long axis, away from the wrist; z = the face the thumb lies on). open_ 0..1 = the hand opened round
    it (before it grips, after it lets go)."""
    import human
    from mathutils import Vector, Matrix
    give_grip(P, side, name); sgn = 1 if side == 'l' else -1
    B = human._body_mw(P).inverted(); Cb = B @ Vector(C); Rb = (B.to_3x3() @ Matrix(R3)).normalized()
    r3 = human._hand_r(P, name, Rb); co = human._card_off(P, name)
    sh = human._torso(P, P['rest']['upperarm_' + side])
    human._arm_to(P, side, Cb - r3 @ co, r3, Vector((-0.25, sgn * 0.5, sh.z - 0.5)))
    _pinch(P, side, name, open_)

def card_hang(P, side='r', name='card'):
    """the card in the hand of the arm as the body has it (hanging at the side): only the fingers hold it"""
    import human
    give_grip(P, side, name); _pinch(P, side, name)

def _R(x, z):
    """3x3 from the long axis x and the face normal z (x kept, z squared to it)"""
    from mathutils import Matrix
    x = x.normalized(); z = (z - x * z.dot(x)).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed()

def card_rest(P, side='r'):
    """(C, R3) world: the card held low in front of the hip, the way a person carries it while waiting"""
    import human
    from mathutils import Vector
    r = P['rest']; sgn = 1 if side == 'l' else -1; W = human._body_mw(P); k = P['leg'] / 0.9
    C = Vector((0.22 * k, sgn * 0.17, 0.5 * (r['thigh_l'].z + r['spine_01'].z) + 0.05))
    return W @ C, W.to_3x3() @ _R(Vector((1, -sgn * 0.35, -0.12)), Vector((0.1, -sgn * 0.55, 1)))

def card_read(P, side='r'):
    """(C, R3) world: the card brought up in front of the chest and tipped to the holder's own eyes, to be read"""
    import human
    from mathutils import Vector
    sgn = 1 if side == 'l' else -1; W = human._body_mw(P); k = P['leg'] / 0.9; e = human.eye(P)
    sh = human._torso(P, P['rest']['upperarm_' + side])
    C = Vector((sh.x + 0.30 * k, sgn * 0.06, e.z - 0.38 * k))
    return W @ C, W.to_3x3() @ _R(Vector((0.45, -sgn * 1.0, 0.25)), (e - C))

def _mixf(a, b, k, lift=0.0):
    """between two card frames (C, R3): k 0..1, the path raised a little in the middle"""
    C = a[0].lerp(b[0], k); C.z += lift * math.sin(math.pi * k)
    return C, a[1].to_quaternion().slerp(b[1].to_quaternion(), k).to_matrix()

class Handover:
    """one card going from giver to taker (figures; each has its own card object from human.add_card: only one of the
    two shows at a time, and they change over while both hands hold it in the same place).
    t0 = the second the giver's hand starts. before / after = f(P, side) -> (C, R3): where the giver holds the card
    before and where the taker takes it afterwards: None = in the hand of the body's own (captured) arm, hanging;
    card_read = up in front of the chest to look at it; card_rest = low in front of the hip.
    Times (seconds): t_touch (the taker's hand is on it), t_swap, t_release (the giver's fingers open), t_end (both arms
    are done). Call pose(t) after both bodies are posed; card_point(t) = where the card is (for act.Gaze)."""
    def __init__(self, giver, taker, t0=1.0, name='card', sides=('r', 'r'), before=None, after=None,
                 reach=0.85, lag=0.3, overlap=0.5, beat=0.25, away=0.95, share=0.5, height=0.20, tilt=12.0):
        self.g, self.k = giver, taker; self.name = name; self.sg, self.sk = sides; self.before = before; self.after = after
        self.t0 = t0; self.reach = reach; self.share = share; self.height = height; self.tilt = tilt; self.away = away
        self.t_start_taker = t0 + lag; self.t_touch = t0 + lag + reach * 0.95; self.t_swap = self.t_touch + 0.14
        self.t_release = self.t_touch + overlap; self.t_retract = self.t_release + beat; self.t_end = self.t_retract + away

    def meet_frame(self, t):
        """(C, R3) world for the giver's card where the two hands meet: between the two shoulders, between elbow and
        chest height, the card's free end towards the taker, its face turned half up"""
        import human
        from mathutils import Vector, Matrix
        g, k = self.g, self.k
        a = human._body_mw(g) @ human._torso(g, g['rest']['upperarm_' + self.sg]); b = human._body_mw(k) @ human._torso(k, k['rest']['upperarm_' + self.sk])
        d = b - a; dz = d.z; d.z = 0; n = d.length; d.normalize(); left = Vector((0, 0, 1)).cross(d)
        s = self.share - 0.05 * (1 - ss((t - self.t0 - self.reach) / max(self.t_touch - self.t0 - self.reach, 0.05)))     # she still comes a little closer while he reaches
        C = a + d * (n * s); C.z = 0.5 * (a.z + b.z) - self.height
        sg = 1.0 if self.sg == 'r' else -1.0; ti = math.radians(self.tilt)
        return C, _R(d + Vector((0, 0, 0.75 * dz / max(n, 0.3))), Vector((0, 0, 1))        # sloped like the line between a short and a tall person's arms
         * math.cos(ti) + left * (sg * math.sin(ti)))

    def card_point(self, t=None):
        """world point of the card that shows (a target for act.Gaze; after pose())"""
        o = self.g[self.name] if not self.g[self.name].hide_render else self.k[self.name]
        return o.matrix_world.translation.copy()

    def pose(self, t):
        import human, bpy
        from mathutils import Matrix
        g, k = self.g, self.k; cg, ck = g[self.name], k[self.name]; sg, sk = self.sg, self.sk
        for o in (cg, ck):
            o.hide_render = False
            for c in o.children: c.hide_render = False
        FLIP = Matrix.Rotation(math.pi, 3, 'Z')                  # the taker's card lies the other way round in the same place
        # ---- the giver: from where she holds it to the meeting place; holds; opens; a beat later the arm goes home
        u = bell((t - self.t0) / self.reach); mf = self.meet_frame(t)
        op_g = ss((t - (self.t_release - 0.15)) / 0.46)
        real = [None]                                            # where her card really is at the meeting place (an arm may fall a little short)
        def giver(frame=None):
            card_hold(g, *(frame or mf), side=sg, name=self.name, open_=op_g)
            if frame is None: Mg = cg.matrix_world; real[0] = (Mg.translation.copy(), Mg.to_3x3().normalized() @ FLIP)
        back = bell((t - self.t_retract) / self.away)
        if back > 0.0:
            if back < 1.0: A = act.arm_state(g, sg); giver(); act.set_arm(g, act.arm_state(g, sg), A, back, back, 0.04)
            else: real[0] = (mf[0], mf[1] @ FLIP)
        elif self.before is None:
            if u < 1.0:
                card_hang(g, sg, self.name)
                if u > 0.0: A = act.arm_state(g, sg); giver(); act.set_arm(g, A, act.arm_state(g, sg), u, u, 0.05)
            else: giver()
        elif u < 1.0: giver(_mixf(self.before(g, sg), mf, u, 0.05)); Mg = cg.matrix_world; real[0] = (Mg.translation.copy(), Mg.to_3x3().normalized() @ FLIP)
        else: giver()
        if back > 0.0: g.get('held', {}).pop(sg, None)
        bpy.context.view_layer.update()
        # ---- the taker: leaves `lag` later, opens the hand on the way, closes on the card, takes it away after the release
        T = self.t_touch - self.t_start_taker; ut = bell((t - self.t_start_taker) / T)
        op_k = 1.0 - ss((t - (self.t_touch - 0.30)) / 0.46)
        w = bell((t - (self.t_release + 0.05)) / self.away)
        fm = (mf[0], mf[1] @ FLIP); fr = real[0] or fm
        def taker(frame=None):                                   # the planned place on the way, the real card as the hand arrives
            frame = frame or _mixf(fm, fr, ss((ut - 0.6) / 0.35)); card_hold(k, frame[0], frame[1], side=sk, name=self.name, open_=op_k)
        if w > 0.0:
            if self.after is not None: taker(_mixf(fr, self.after(k, sk), w, 0.04))
            else:
                card_hang(k, sk, self.name)
                if w < 1.0: A = act.arm_state(k, sk); taker(fr); act.set_arm(k, act.arm_state(k, sk), A, w, 1.0, 0.04)
        elif ut >= 1.0: taker()
        elif ut > 0.0: act.blend_to(k, sk, taker, ut, ut, 0.05)
        if ut < 1.0: k.get('held', {}).pop(sk, None)
        bpy.context.view_layer.update()
        mine = t >= self.t_swap
        if mine and back <= 0.0 and w <= 0.0:                    # between the swap and the release her hand stays on HIS card
            Mk = ck.matrix_world; giver((Mk.translation.copy(), Mk.to_3x3().normalized() @ FLIP)); bpy.context.view_layer.update()
        for o, on in ((cg, not mine), (ck, mine)):
            o.hide_render = not on
            for c in o.children: c.hide_render = not on

# ---------------------------------------------------------------- a phone shown to a scanner
def _eye0(P):
    """where the eyes are when the head sits straight on the chest (body space): holds hang from the chest, not from a
    head that looks about"""
    import human
    from mathutils import Vector
    return human._torso(P, P['rest']['head'] + Vector((0.09, 0.0, 0.07)))

def phone_at(P, C, top, normal, side='r', spin=20.0):
    """<side> hand holds its phone (human.add_phone) with the glass centred on world point C, the screen facing along
    `normal` and the phone's top edge towards `top` (world vectors; the wrist may turn it up to `spin` degrees in its own
    plane). The kit's reading grip."""
    import human
    from mathutils import Vector, Matrix
    sgn = 1 if side == 'l' else -1; ph = P['ph']; B = human._body_mw(P).inverted(); B3 = B.to_3x3()
    z = (B3 @ Vector(normal)).normalized(); x = B3 @ Vector(top); x = (x - z * x.dot(z)).normalized(); y = z.cross(x)
    M3 = Matrix((x, y, z)).transposed() @ Matrix.Rotation(math.radians(-90), 3, 'Z') @ ph.rotation_euler.to_matrix().inverted()
    Cb = B @ Vector(C); sh = human._torso(P, P['rest']['upperarm_' + side])
    for _ in range(1 if ('ph', side) in P.setdefault('meet_primed', set()) else 2):   # the kit seats a prop in the hand on its first call: do that call twice, so the first frame posed is like every other
        human._arm_to(P, side, Cb - M3 @ human._phone_off(P, side), M3, Vector((-0.25, sgn * 0.55, sh.z - 0.5)), free=(z, Cb, spin))
        human.grip(P, side); human._fit(P, side, ph, 'phone'); human._wrap_thumb(P, side, ph, human.PHONE, human.PHONE_T)
    P['meet_primed'].add(('ph', side))

def phone_read(P, side='r'):
    """(C, top, normal) world: the phone where its owner reads it, low in front of the chest, screen to the eyes"""
    import human
    from mathutils import Vector
    sgn = 1 if side == 'l' else -1; W = human._body_mw(P); W3 = W.to_3x3(); e = _eye0(P); k = P['leg'] / 0.9
    C = Vector((0.29 * k, sgn * 0.08, e.z - 0.40 * k)); z = (e - C).normalized()
    y = Vector((0.35, -sgn, 0.12)); y = (y - z * y.dot(z)).normalized()
    return W @ C, W3 @ y.cross(z), W3 @ z

def phone_show(P, to, side='r', t=0.0):
    """(C, top, normal) world: the phone held up and out towards the world point `to` (the inspector's scanner hand or
    chest), screen up and tipped to them; drifts a few millimetres, as a held-out hand does"""
    import human
    from mathutils import Vector
    sgn = 1 if side == 'l' else -1; W = human._body_mw(P); W3 = W.to_3x3(); e = _eye0(P); k = P['leg'] / 0.9
    sh = human._torso(P, P['rest']['upperarm_' + side]); tb = W.inverted() @ Vector(to)
    h = Vector((tb.x - sh.x, tb.y - sh.y, 0.0)).normalized(); up = Vector((0, 0, 1))
    C = Vector((sh.x, sh.y * 0.6, e.z - 0.36 * k)) + h * (0.40 * k)
    C = sh + _short(C - sh, 0.80 * _arm_len(P, side))                      # the phone lies on the palm: the wrist is nearer than its centre
    C += Vector((0.004 * math.sin(1.9 * t + 1.0), 0.003 * math.sin(1.3 * t), 0.004 * math.sin(2.3 * t + 2.0)))
    z = (up * 0.97 + h * 0.24).normalized(); tilt = 0.03 * math.sin(1.1 * t + 0.5)
    return W @ C, W3 @ (h + up * tilt), W3 @ z

def phone_up(P, to, k, side='r', t=0.0):
    """the phone between being read (k = 0) and held out towards the world point `to` (k = 1); t only drives the drift.
        meet.phone_up(him, human.eye_world(insp), act.bell((t - 3.0) / 0.8), 'r', t)"""
    phone_at(P, *_mix3(phone_read(P, side), phone_show(P, to, side, t), k, 0.02), side=side, spin=20.0 + 60.0 * k)   # held out, it may turn in its own plane as the wrist likes

def _arm_len(P, side):
    r = P['rest']; return (r['lowerarm_' + side] - r['upperarm_' + side]).length + (r['hand_' + side] - r['lowerarm_' + side]).length

def _short(v, most):
    """v, no longer than `most` (soft over the last fifth)"""
    d = v.length; s = 0.8 * most
    return v if d <= s else v * ((s + (most - s) * math.tanh((d - s) / (most - s))) / d)

def _mix3(a, b, k, lift=0.0):
    C = a[0].lerp(b[0], k); C.z += lift * math.sin(math.pi * k)
    return C, a[1].lerp(b[1], k), a[2].slerp(b[2], k)

def scanner_grip(P):
    """the kit mounts the scanner with its scan window towards the thumb for a right hand; in a left hand that same turn
    leaves the window pointing back at the holder, and no wrist can aim it at a passenger. Here a left-hand scanner is
    turned end for end in the hand (once; only for figures that use meet's scanner calls)."""
    o = P['scanner']
    if o.get('meet_grip') or P.get('scanner_side', 'r') != 'l' or abs(o.rotation_euler.z + math.pi / 2) > 0.01: return
    o.rotation_euler = (0, 0, math.pi / 2); o['meet_grip'] = 1; P.get('grasp_placed', set()).discard(o.name)

def scanner_at(P, C, aim, screen, side=None, press=0.0):
    """<side> hand holds its scanner (human.add_scanner) centred on world point C, its scan window pointing along `aim`
    and its screen facing along `screen` (world vectors; aim is kept, the screen squared to it). press 0..1 = the thumb
    pushes the scan key."""
    import human
    from mathutils import Vector
    side = side or P.get('scanner_side', 'r'); sgn = 1 if side == 'l' else -1; B = human._body_mw(P).inverted(); B3 = B.to_3x3()
    scanner_grip(P); y = (B3 @ Vector(aim)).normalized(); z = B3 @ Vector(screen); z = (z - y * z.dot(y)).normalized()
    from mathutils import Matrix
    Ms = Matrix((y.cross(z), y, z)).transposed(); Cb = B @ Vector(C)
    r3, co = human._scanner_hand(P, side, Ms); sh = human._torso(P, P['rest']['upperarm_' + side])
    human._arm_to(P, side, Cb - r3 @ co, r3, Vector((-0.25, sgn * 0.55, sh.z - 0.5)), free=(r3 @ (P['scanner'].rotation_euler.to_matrix() @ Vector((0, 1, 0))), Cb, 20.0))
    _scanner_hand_on(P, side, press)

def _scanner_hand_on(P, side, press=0.0):
    import human, bpy
    style = human._scanner_fingers(P, side, 0.85); human._fit(P, side, P['scanner'], style)
    if style == 'terminal': human._wrap_thumb(P, side, P['scanner'], P.get('scanner_size', human.SCANNER), human.SCAN_T, taper=0.85, inset=0.009, deep=0.02, drop=0.012, round_all=True)
    if press > 0.0:                                              # the index finger taps the side key: off it and down again (never into the case)
        for j, a in ((2, -6.0), (3, -8.0)):
            pb = P['arm'].pose.bones['index_0%d_%s' % (j, side)]; from mathutils import Quaternion
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion((1, 0, 0), math.radians(a * press))
        bpy.context.view_layer.update()

def scanner_hang(P, side=None):
    """the scanner in the hand of the arm as the body has it (hanging at the hip): only the fingers hold it"""
    scanner_grip(P); _scanner_hand_on(P, side or P.get('scanner_side', 'r'))

class Scan:
    """an inspector scans the phone a passenger holds up. insp has a scanner (human.add_scanner), pax a phone
    (human.add_phone). t0 = the second the passenger starts to raise the phone. The scanner hand leaves 0.35 s later, comes
    up from the hip, points at the screen, settles, is pressed (t_press), goes to the chest to be read (t_read .. t_look:
    eyes on the result, then on the passenger), and down again (t_end). The passenger lowers the phone after the press.
    Call pose(t) after both bodies are posed. Gaze targets (after pose): phone_point(), scanner_point().
        sc = meet.Scan(insp, him, t0=1.0);  ...bodies...;  sc.pose(t)"""
    def __init__(self, insp, pax, t0=1.0, pax_side='r', side=None, up=0.75, lag=0.35, reach=1.0, settle=0.35, read=1.5, near=0.22, lower=True):
        self.i, self.p = insp, pax; self.ps = pax_side; self.s = side or insp.get('scanner_side', 'r'); self.near = near; self.lower = lower
        self.t0 = t0; self.up = up; self.reach = reach; self.t_start = t0 + lag; self.t_aim = self.t_start + reach
        self.t_press = self.t_aim + settle; self.t_back = self.t_press + 0.45; self.t_read = self.t_back + 0.85
        self.t_look = self.t_read + read; self.t_down = self.t_look + 0.25; self.t_end = self.t_down + 1.0
        self.t_pax_down = self.t_press + 0.75

    def phone_point(self, t=None): return self.p['ph'].matrix_world.translation.copy()
    def scanner_point(self, t=None): return self.i['scanner_screen'].matrix_world.translation.copy()

    def pose(self, t):
        import human, bpy
        from mathutils import Vector
        i, p = self.i, self.p
        # ---- the passenger: from reading to held out, a small drift, down again after the beep
        Wi = human._body_mw(i); to = Wi @ human._torso(i, i['rest']['upperarm_' + self.s] + Vector((0.25, 0, -0.25)))
        k = bell((t - self.t0) / self.up) * (1 - bell((t - self.t_pax_down) / 0.95) if self.lower else 1.0)
        phone_up(p, to, k, self.ps, t)
        bpy.context.view_layer.update()
        # ---- the inspector: hip -> aimed at the screen (settles, press) -> chest (reads) -> hip
        ph = p['ph'].matrix_world; pc = ph.translation.copy(); pn = (ph.to_3x3() @ Vector((0, 0, 1))).normalized()
        if pn.dot(human.eye_world(i) - pc) < 0: pn = -pn                  # the glass side
        W3 = Wi.to_3x3(); sg = 1 if self.s == 'l' else -1; kk = i['leg'] / 0.9; ey = human.eye_world(i)
        shb = human._torso(i, i['rest']['upperarm_' + self.s])
        q0 = Wi @ (shb + Vector((0.02, -sg * 0.27, -0.20)) * kk)            # low in front of the chest: from here a wrist can aim forward and down
        a = ((q0 - pc).normalized() * 0.75 + pn * 0.25).normalized()
        st = ss((t - self.t_aim) / 0.3); pr = math.sin(math.pi * min(max((t - self.t_press + 0.16) / 0.26, 0.0), 1.0))   # the finger is down again at t_press
        C1 = pc + a * (self.near + 0.02 * (1 - st) - 0.006 * pr)          # comes in the last bit as it settles; a small push with the press
        C1 = q0 + _short(C1 - q0, 0.36 * kk)                               # as near as the arm goes easily: from further off he still points at it
        aim = (pc - C1).normalized(); F1 = (C1, aim, (ey - C1).normalized())
        Cr = Wi @ (shb + Vector((0.25, -sg * 0.20, -0.15)) * kk)           # in front of the chest, to be read
        F2 = (Cr, W3 @ Vector((1.0, sg * 0.30, 0.22)).normalized(), (ey - Cr).normalized())
        u1 = bell((t - self.t_start) / self.reach); u2 = bell((t - self.t_back) / 0.85); u3 = bell((t - self.t_down) / 1.0)
        def at(): scanner_at(i, *(F1 if u2 <= 0.0 else _mix3(F1, F2, u2, 0.03)), side=self.s, press=pr)
        if u1 <= 0.0 or u3 >= 1.0: scanner_hang(i, self.s)
        elif u3 > 0.0: scanner_hang(i, self.s); A = act.arm_state(i, self.s); at(); act.set_arm(i, act.arm_state(i, self.s), A, u3, 1.0, 0.03)
        elif u1 < 1.0: scanner_hang(i, self.s); A = act.arm_state(i, self.s); at(); act.set_arm(i, A, act.arm_state(i, self.s), u1, 1.0, 0.06)
        else: at()
        bpy.context.view_layer.update()
