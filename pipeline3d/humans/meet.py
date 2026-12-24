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
    b = meet.walk_up(insp, (3.75, -0.72), (0.8, -0.62), (0.1, 0.0), 9.0)    # walks 3 m, slows down, turns to the seat at (0.1, 0), stands
    b.pose(insp, t); meet.scanner_hang(insp, 'l')                    # b.t_stop, b.t_say, b.t_said
    meet.ask(insp, act.bell((t - b.t_say) / 0.6) * (1 - act.bell((t - b.t_say - 0.95) / 0.75)), 'r', human.eye_world(him), t)    # open hand: your ticket?
    meet.phone_up(him, human.eye_world(insp), act.bell((t - b.t_say - 0.9) / 0.85), 'r', t)     # the seated one: from reading to held out

Sitting down and standing up (one captured person each; trunk lean held to about 40 degrees, hands on the thighs, breathing):
    a = meet.sit_down(her, seat, face, t0=0.5, seconds=7.0)           # stands in front of the seat, a step, turns, sits, stays seated
    a = meet.walk_sit(her, [(3.2, 0.75)], seat, face, seconds=9.0)    # walks up from that point (travel.py), stops, turns, sits, sits
    b = meet.stand_up(her, seat, face, t0=2.0, seconds=8.0)           # sits until t0, feet in, up, then stands
    b = meet.stand_up(her, seat, face, t0=2.0, seconds=9.0, then=[(1.3, 0.35), (3.4, 0.75)])    # ... and walks off along the points
    a.pose(her, t)                                                    # then act.Gaze; a.t_sit, b.t_up, b.t_stand, .marks
seat = the world point on the cushion under the hips (as human.sit), face = the way the sitter looks (rad).

Round 3 (whole-body life): standing(..., shifts=[(second, +-0.035)], steps=[(second, 'l', (dx, dy))], turn=-14, arms=15)
= the weight going over to one leg, a small step towards what is reached for, the chest turning with the reaching
shoulder, hanging hands at the side of the thigh (not in front of it); it also breathes. Scan reads the handheld with
the elbow at the ribs (tap=True, the default: the free hand's finger taps the screen once; finger_on()), the passenger's glass is
tipped to the inspector (tip). stand_up(pace=1.8, settle=True): a rise of human length, then a small step and a weight
shift; with then=[...] the first step starts as she straightens. walk_sit has no wait between stopping and turning.

Takes: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), cut short into motions/takes/meet_*.npz (store()).
"""
import math
import numpy as np
import act, travel
from act import ss, bell, FPS

# ---------------------------------------------------------------- takes
# name: (CMU take, from s, to s)
SOURCES = {'meet_listen': ('18_08', 2.6, 9.7),       # the listener in a conversation
           'meet_calm': ('111_28', 6.2, 9.0),        # standing still, upright, arms hang, one small weight shift
           'meet_sit': ('114_05', 0.0, 11.0),        # sitting in a chair
           'meet_walkturn': ('83_37', 0.55, 5.15),   # starts to walk, 3 m, stops with a quarter turn to the right
           'meet_gesture': ('19_08', 0.4, 2.5),      # a talker's small forearm gesture, upper arms stay down
           'meet_sitdown': ('113_15', 0.0, 4.4),     # stands beside a chair, a step and a quarter turn, sits down, sits
           'meet_standup': ('114_06', 0.0, 8.5)}     # sits, pulls the feet in, stands up, stands, turns and walks off

def store(only=None):
    """cut the takes this module uses out of the full CMU clips (ACT_TAKES) into motions/takes/ (run once; only = names).
    The new ones are stored as act.load() gives them (straightened on the whole clip: act.upright finds little left to
    do when it meets the short cut again)."""
    for k, (src, a, b) in SOURCES.items():
        if only and k not in only: continue
        act.save(act.load(src).cut(a, b), k); act._CACHE.pop(k, None); print('saved', k)

TRIM = {'calm': (0.4, 2.65), 'listen': (0.0, 6.0)}      # the ends of these takes have an arm on its way somewhere: played to and fro it became a flick

def take(name):
    """a stored take of this module, or (before store() has run) its cut from the full clip"""
    try: m = act.load('meet_' + name)
    except FileNotFoundError:
        src, a, b = SOURCES['meet_' + name]; m = act.load(src).cut(a, b)
    return m.cut(*TRIM[name]) if name in TRIM else m

def _win(n, a, b, ease=0.45):
    """0..1 over frames: up from second a over `ease`, down to second b"""
    t = np.arange(n) / FPS
    return ss((t - a) / ease) * (1 - ss((t - (b - ease)) / ease))

def lean_to(m, spans, toward, deg=5.0, shift=0.025, turn=0.0, hinge=0.7):
    """a standing take leaning a little towards a point while something is exchanged. spans = [(from s, to s)],
    toward = (x, y) in the take's own units (metres / leg). The chest tips deg degrees, the hips come shift (m / leg);
    turn = degrees the chest also turns (+ = to its left: a RIGHT hand that reaches comes forward with its shoulder; the
    hips follow by a third); hinge = the share of the lean that the pelvis makes too (0 = the back alone bends)."""
    k = np.zeros(m.n)
    for a, b in spans: k = np.maximum(k, _win(m.n, a, b))
    h = m.heading(); p = m.pos['pelvis'][:, :2]; d = np.asarray(toward, float)[None] - p
    ang = np.arctan2(d[:, 1], d[:, 0]) - h; d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    out = m.add_turn('chest', (0, 1, 0), deg * k * np.cos(ang)).add_turn('chest', (1, 0, 0), deg * k * np.sin(ang))
    if hinge: out = out.add_turn(['pelvis'], (0, 1, 0), hinge * deg * k * np.cos(ang)).add_turn(['pelvis'], (1, 0, 0), 0.4 * hinge * deg * k * np.sin(ang))      # from the hips: the back stays long
    out.pos['pelvis'][:, :2] += d * (shift * k)[:, None]
    if turn:
        kt = act.smooth(k[:, None], 3.0)[:, 0]; out = out.add_turn('chest', (0, 0, 1), turn * kt)
        out.q['pelvis'] = act.qfix(act.qmul(act.qyaw(np.radians(turn * kt / 3.0)), out.q['pelvis']))
    return out

def step_in(m, side, t, d, dur=0.5, lift=0.031, hips=0.5):
    """a standing take with one small step: at second t the <side> foot goes d = (dx, dy) (the take's own units, metres /
    leg) in `dur` seconds, the hips follow by `hips` of it a moment later. For someone who comes half a step nearer to
    reach something instead of stretching the arm."""
    m = m.copy(); tt = np.arange(m.n) / FPS; u = np.clip((tt - t) / dur, 0.0, 1.0); k = ss(np.clip((u - 0.12) / 0.76, 0.0, 1.0)); d = np.array([d[0], d[1], 0.0])     # up first, then over, then down: no sliding
    lift = min(lift, 0.018 + 0.11 * float(np.hypot(d[0], d[1])))                             # a small step is a low one
    a = m.pos['ank_' + side]; a += d[None] * k[:, None]; a[:, 2] += lift * np.sin(math.pi * u) ** 2
    m.con[side][(u > 0.1) & (u < 0.9)] = 0.0
    m.pos['pelvis'] += hips * d[None] * ss((tt - t - 0.1) / (dur + 0.25))[:, None]
    return m

def arms_back(m, deg=8.0):
    """a take whose hanging arms hang at the side: straightened up (act.upright) the actors' hands lie in front of the
    thighs. Each arm swings back by up to deg degrees at the shoulder, by as much as it simply hangs (act.hang_of)."""
    h = act.hang_of(m); out = m
    for s in act.SIDES:
        out = out.add_turn(['upperarm_' + s], (0, 1, 0), deg * h[s]).add_turn(['lowerarm_' + s, 'hand_' + s, 'palm_' + s], (0, 1, 0), 0.6 * deg * h[s])
    out.marks = dict(m.marks); return out

def weight_shift(m, t, amount=0.03, dur=1.1, tip=1.6):
    """a standing take with the weight going over to one leg at second t: the hips travel `amount` (leg lengths; + = to
    the person's left) in `dur` seconds and stay, the chest tips back over the feet by `tip` degrees. A person who
    stands for more than a few seconds does this now and then."""
    tt = np.arange(m.n) / FPS; k = ss((tt - t) / dur); h = m.heading(); left = np.stack([-np.sin(h), np.cos(h)], 1)
    sg = 1.0 if amount > 0 else -1.0; out = m.add_turn('chest', (1, 0, 0), sg * tip * k).add_turn(['pelvis'], (1, 0, 0), -0.6 * sg * tip * k)
    out.pos['pelvis'][:, :2] += left * (amount * k)[:, None]; out.pos['pelvis'][:, 2] -= 0.004 * np.sin(math.pi * np.clip((tt - t) / dur, 0, 1)) ** 2
    out.marks = dict(m.marks); return out

def tall(m, k=1.0):
    """a standing take with the back made long: the kit's grown men stand with a round upper back and the belly out, and
    any lean on top reads as a hunch. The pelvis tips 5 degrees forward, the chest and all above it come up by 3."""
    out = m.add_turn(['pelvis'], (0, 1, 0), 5.0 * k).add_turn('chest', (0, 1, 0), -3.0 * k); out.marks = dict(m.marks); return out

def sigh(m, t, k=1.0):
    """'so, that is done': from second t a short breath in (0.3 s, the chest and shoulders come up), then a long one out: the
    shoulders sink about 1.5 cm below where they were and come back over the next two seconds.   m = meet.sigh(m, h.t_release + 0.2)"""
    tt = np.arange(m.n) / FPS - t; v = k * (ss(tt / 0.32) * (1 - ss((tt - 0.30) / 0.55)) - 1.0 * ss((tt - 0.40) / 0.60) * (1 - ss((tt - 1.3) / 1.8)))
    out = m.add_turn('chest', (0, 1, 0), -1.8 * v)
    for s, sg in (('l', 1.0), ('r', -1.0)): out = out.add_turn(['clavicle_' + s], (1, 0, 0), sg * 4.5 * v)
    out.marks = dict(m.marks); return out

def narrow(m, width=0.24):
    """a standing take with the feet no wider apart than `width` (leg lengths between the ankles; the actor of 'calm'
    stands half a metre wide): both feet come in sideways by the same amount, the hips' sideways travel shrinks with it"""
    h = float(m.heading().mean()); side = np.array([-math.sin(h), math.cos(h), 0.0])
    sep = float(np.median((m.pos['ank_l'] - m.pos['ank_r']) @ side))
    if sep <= width: return m
    m = m.copy(); c = 0.5 * (np.median(m.pos['ank_l'], 0) + np.median(m.pos['ank_r'], 0)); k = width / sep
    for s, sg in (('l', -1.0), ('r', 1.0)): m.pos['ank_' + s] = m.pos['ank_' + s] + side * (sg * 0.5 * (sep - width))
    p = m.pos['pelvis']; off = (p - c) @ side; p -= side[None] * (off * (1 - k))[:, None]
    return m

def _knots(tt, keys, dur=0.6):
    """a value that goes from key to key ([(second, value), ...]) in `dur` seconds each, eased; 0 before the first"""
    v = np.zeros(len(tt)); last = 0.0
    for t0, x in sorted(keys): v += (x - last) * ss((tt - t0) / dur); last = x
    return v

def arm_life(m, seed=0, keys=(), wander=1.0):
    """hanging arms that are never frozen: each elbow opens and closes a few degrees and the arm drifts at the shoulder in
    its own slow rhythm (wander), by as much as the arm simply hangs. keys = [(second, 'l' | 'r', extra elbow bend in
    degrees)]: an idle arm that comes up a little (15-45) while the other one works and sinks again.
        m = meet.arm_life(m, 3, [(1.4, 'l', 35), (2.8, 'l', 0)])"""
    h = act.hang_of(m); tt = np.arange(m.n) / FPS; out = m; rng = np.random.RandomState(1000 + seed)
    for s in act.SIDES:
        a, b, c, d = rng.uniform(0, 6.28, 4); w = wander * h[s]
        el = (3.0 * np.sin(0.8 * tt + a) + 1.0 * np.sin(1.7 * tt + b) + 1.5) * w + _knots(tt, [(t, x) for t, sd, x in keys if sd == s], 0.7) * np.maximum(h[s], 0.3)
        sh = (1.2 * np.sin(0.6 * tt + c) + 0.4 * np.sin(1.5 * tt + d)) * w - 0.0 * el
        out = out.add_turn(['upperarm_' + s], (0, 1, 0), sh + 0.22 * np.maximum(el, 0)).add_turn(['lowerarm_' + s, 'hand_' + s, 'palm_' + s], (0, 1, 0), sh - 0.78 * el)
    out.marks = dict(m.marks); return out

def _dress(m, P, L, leans=(), toward=None, deg=5.0, shift=0.025, turn=0.0, steps=(), shifts=(), arms=15.0, loose=0.6, idle=(), seed=None):
    """what standing() and walk_up() put on a calm take: the lean, the steps, the weight shifts, loose living arms"""
    if leans and toward is not None:
        m = lean_to(m, [(x.t0 - 0.1, getattr(x, 't_straight', x.t_end + 0.1)) for x in leans], np.array(toward[:2], float) / L, deg, shift, turn)
    for t_, sd, d, *hp in steps: m = step_in(m, sd, t_, np.array(d[:2], float) / L, **(dict(hips=hp[0], dur=0.55) if hp else {}))       # steps = [(second, 'l' | 'r', (dx, dy) m)]: a small step at that second
    for t_, a in shifts: m = weight_shift(m, t_, a)                                 # shifts = [(second, leg lengths to the left)]: the weight goes over to one leg
    for x in (getattr(x, 'of', x) for x in leans):                                  # it is over: a breath out (the taker's comes when he has it, the giver's a little later)
        if isinstance(x, Handover): m = sigh(m, x.t_release + (0.55 if x.g is P else 0.30))
        elif isinstance(x, Scan): m = sigh(m, x.t_press + (0.70 if x.p is P else 0.55))
    if arms: m = arms_back(m, arms)
    if loose: m = arms_loose(m, loose)
    return arm_life(m, sum(map(ord, P['arm'].name)) % 89 if seed is None else seed, idle)

def _busy(P, leans):
    """what each arm of P does in these exchanges: {side: f(t) 0..1 = how far that hand is out} (for the other arm's answer)"""
    out = {}
    for x in (getattr(x, 'of', x) for x in leans):                    # (.of: a lean of your own that stands for a Handover or a Scan)
        if isinstance(x, (Handover, Scan)):
            s = x.side_of(P)
            if s: out.setdefault(s, []).append(x)
    def f(xs):
        xs = sorted(xs, key=lambda x: x.t0)
        def g(t):
            x = [x for x in xs if x.t0 - 0.05 <= t] or xs[:1]; return x[-1].hand_out(P, t)
        return g
    return {s: f(xs) for s, xs in out.items()}

class _Free:
    """a body whose arms, while they have nothing to do, are alive (act.free_arm): bent, drifting, answering the other
    hand. .free = {side: drive or None}; a side not in it keeps the captured arm (a hand that carries a scanner)."""
    free = None; seed = 0
    def _arms(self, P, t):
        for s, d in (self.free or {}).items(): act.free_arm(P, s, t, drive=d, seed=self.seed)

class Stander(_Free, act.Performance):
    def pose(self, P, t, **kw):
        act.Performance.pose(self, P, t, **kw); fr = P['act']; v = fr.get('spd', 0.0); fr['spd'] = 0.0      # a half step towards somebody is no walk: the arm stays with its owner (let go and taken back within one step it jumped)
        try: self._arms(P, t)
        finally: fr['spd'] = v

class WalkUp(_Free, travel.Walk):
    def pose(self, P, t, **kw): travel.Walk.pose(self, P, t, **kw); self._arms(P, t)

def _free_sides(P, leans, free):
    """which arms live by themselves: free = True (both, not the one that carries a scanner), False, or a string 'l' / 'r' / 'lr'"""
    if not free: return {}
    carry = P.get('scanner_side', 'r') if P.get('scanner') is not None else ''
    b = _busy(P, leans); o = {'l': 'r', 'r': 'l'}
    return {s: b.get(o[s]) for s in (act.SIDES if free is True else free) if free is not True or s != carry}

def standing(P, xy, face, seconds, take_name='listen', leans=(), toward=None, start=0.0, deg=5.0, mirror=False, sway=0.6, width=0.24,
             turn=0.0, shift=0.025, life=None, steps=(), shifts=(), arms=15.0, base=None, floor_z=None, close=True, near=0.88, loose=0.6, idle=(), free=True, drive=None, still=1.0):
    """a person standing at xy (m), facing face (rad), for `seconds`, on a captured calm take; leans = things with
    .t0 and .t_end (a Handover, a Scan) during which the body leans towards the point toward (m); width = the widest
    the feet stand apart (leg lengths, see narrow()). -> act.Performance
    close=True: with a Handover in leans and the other person (toward) more than `near` m away, this one takes a half
    step in (the giver just before it, the taker 0.15 s after the giver's hand starts: an answer) and leans a little
    more, so both elbows stay bent and the hands can meet up to about 1.4 m apart; afterwards the giver steps back and
    the taker's other foot comes along. free = the arms with nothing to do live by themselves (act.free_arm: soft elbow, a slow drift, they
    answer the busy hand of the Handover or Scan in leans; drive = {side: f(t)} gives that yourself); free=False = the take's own
    arms, for those: idle = [(second, side, degrees)]: an idle arm that bends (arm_life). loose = how far hanging arms are
    brought to a loose hang at the body (arms_loose; 0 = the actor's own). base / floor_z: a raised floor (act.floor_base)."""
    L = act.Geom(P).leg; m = take(take_name).calm_head(0.7, 0.8, 0.25)            # (the listener held the head tipped to one shoulder)
    if take_name == 'calm': m = tall(m)
    hs = [x for x in leans if isinstance(x, Handover) and (x.g is P or x.k is P)] if close and toward is not None else []
    if hs:
        dv = np.array(toward[:2], float) - np.array(xy[:2], float); far = float(np.linalg.norm(dv)) - near
        if far > 0.0:
            h0 = min(hs, key=lambda x: x.t0); sd = h0.sg if h0.g is P else h0.sk; st = far / 2 / 0.7 + 0.02
            dv = dv / np.linalg.norm(dv) * st; so = 'r' if sd == 'l' else 'l'
            steps = list(steps) + [(h0.t0 + (-0.50 if h0.g is P else 0.15), sd, tuple(dv), 0.7)]
            steps += [(h0.t_end - 0.25, sd, tuple(-dv), 0.7)] if h0.g is P else [(h0.t_release + 0.45, so, tuple(0.8 * dv), 0.3)]
            deg = deg + 14.0 * far; shift = shift + 0.05 * far
    if mirror: m = m.mirror()
    m = narrow(m, width).cut(start, start + seconds + 0.2)
    if m.seconds < seconds: m = m.resample(_pingpong(m.n, int(seconds * FPS) + 2))
    m = m.place((0, 0), face, at=0.0); h = m.heading()
    m = m._turn(face - float(h.mean()), m.pos['pelvis'][0, :2].copy(), (0, 0))            # the mean heading is the facing
    c = m.pos['pelvis'][:, :2].mean(0); m.pos['pelvis'][:, :2] = c + (m.pos['pelvis'][:, :2] - c) * sway     # the hips' travel over the feet
    m = m._turn(0.0, (0, 0), np.array(xy, float) / L - c)
    m = act.settle(m, still)                                                      # the actor's restless rocking goes, what is meant is put on after it
    m = _dress(m, P, L, leans, toward, deg, shift, turn, steps, shifts, arms, loose, idle)
    m = _breathe(m, P)
    if life: m = life(m)
    pf = Stander(P, m, base=base, floor_z=floor_z); pf.free = dict(_free_sides(P, leans, free), **(drive or {})); return pf

def seated(P, seat, face, seconds, leans=(), toward=None, start=0.0, deg=9.0, mirror=False, base=None, floor_z=None, edge=0.26):
    """a person sitting on a seat (seat = world point on the cushion under the hips, as human.sit; face = the way they
    look) for `seconds`, on a captured take, both feet on the floor (a child on an adult seat: the legs hang, see
    act.seat_fit); leans as in standing(). base / floor_z: a raised floor (act.floor_base). -> act.Performance"""
    L = act.Geom(P).leg; src = take('sit').calm_head(0.7, 0.8, 0.2);      # (the sitter's head lolled to one shoulder)
    seat = act.seat_local(seat, floor_z)
    if mirror: src = src.mirror()
    both = (src.con['l'].min(1) > 0) & (src.con['r'].min(1) > 0)       # the actor stretches and crosses the legs: not on a bus seat
    for sd in act.SIDES:
        src.pos['ank_' + sd][:] = np.median(src.pos['ank_' + sd][both], 0); src.con[sd][:] = 1.0
        for c in ('foot_' + sd, 'ball_' + sd): q = src.q[c][both].mean(0); src.q[c][:] = q / np.linalg.norm(q)
        kd = act._n(src.d['knee_' + sd][both].mean(0)[None])[0]; src.d['knee_' + sd] = act._n(0.25 * src.d['knee_' + sd] + 0.75 * kd)
    m = src.resample(_pingpong(src.n, int((seconds + 0.3) * FPS) + 2, int(start * FPS)))
    m = act.seat_fit(m, P, seat, face, z_stand=1.03, edge=edge)
    if leans and toward is not None:
        m = lean_to(m, [(x.t0 - 0.1, getattr(x, 't_straight', x.t_end + 0.1)) for x in leans], np.array(toward[:2], float) / L, deg, shift=0.0, hinge=0.5)
    for x in leans:
        if isinstance(x, (Handover, Scan)): m = sigh(m, getattr(x, 't_release', getattr(x, 't_press', 0.0) + 0.2) + 0.55)
    return act.Performance(P, m, base=base, floor_z=floor_z)

def walk_up(P, start, stop, to, seconds, say=None, hand='r', stand='calm', gesture=0.0, base=None, floor_z=None, slow=0.22, free=True, **dress):
    """someone walks from start to stop (m, about 3 m apart), turns to the point `to` (m) during the last steps, stands
    there on a calm take. .t_say (default as the last foot settles) is when he should speak: lay meet.ask() on it (an open
    hand), or gesture=0.45 for the captured talker's forearm. slow = how much the last steps slow down. Further
    arguments as in standing(): leans, toward, deg, shift, turn, steps, shifts, idle, loose (seconds of the shot; a
    function of the finished performance's t_say is not needed: build once, read .t_say, build again).
    -> act.Performance with .t_stop (stands), .t_say, .t_said (gesture over).
        b = meet.walk_up(insp, (3.4, -0.7), (0.7, -0.6), seat_xy, S.dur);  b.pose(insp, t)"""
    L = act.Geom(P).leg; s0, s1, tt = (np.array(v[:2], float) / L for v in (start, stop, to))
    d = s1 - s0; h0 = math.atan2(d[1], d[0]); face = math.atan2(tt[1] - s1[1], tt[0] - s1[0])
    w = take('walkturn')
    if act.unwrap_near(face, h0) - h0 > 0: w = w.mirror()               # the actor turns right
    h = w.heading(); i = int(np.argmax(np.abs(h - h[:60].mean()) > math.radians(10))); p = w.pos['pelvis'][:, :2]
    v = p[i] - p[0]; w = w._turn(h0 - math.atan2(v[1], v[0]), p[0].copy(), s0 - p[0])   # the walk points at the stop
    w = w.steer(face=face, a=i / FPS - 0.3).steer(xy=s1, a=0.3, b=i / FPS + 0.3)    # the turn as wide as needed; the steps as long
    if slow: T = w.seconds; w = w.speed(lambda x: 1.06 - (slow + 0.06) * float(ss((x - T + 1.9) / 1.0)))             # nobody stops at full stride
    n = int(seconds * FPS) + 2; st = take(stand).calm_head(0.7, 0.8, 0.25); st = tall(st) if stand == 'calm' else st; st = arms_loose(arms_back(narrow(st)), 0.6); st = st.resample(_pingpong(st.n, max(n - w.n + 40, 60)))
    m = act.join2(w, st, ta=w.seconds - 0.2, tb=0.2, blend=0.5)
    pf_say = w.seconds - 0.30 if say is None else say
    if gesture:
        g = take('gesture'); o = g.resample(np.clip(np.arange(m.n) - int(pf_say * FPS), 0, g.n - 1).astype(float))
        m = m.overlay(o, 'arm_' + hand, gesture * _win(m.n, pf_say, pf_say + g.seconds, 0.4))
    kd = dict(arms=0.0, loose=0.0); kd.update(dress); m = _breathe(_dress(m, P, L, **kd), P)
    pf = WalkUp(P, m, base=base, floor_z=floor_z); pf.free = {} if gesture else _free_sides(P, kd.get('leans', ()), free); pf.t_stop = w.seconds - 0.2; pf.t_say = pf_say; pf.t_said = pf_say + (g.seconds if gesture else 0.0)
    return pf

# ---------------------------------------------------------------- sitting down, standing up (ready calls)
def soft_lean(m, most=44.0, free=15.0):
    """a take with the trunk's forward lean held to about `most` degrees (the actor sat down on a low chair in an empty
    room with 66; on a bus or train seat people lean 35-45). Below `free` degrees nothing changes; the hips' own tip
    goes down by nearly half as much, the arms hang from the chest and come along."""
    hz = act.qinv(act.qyaw(m.heading())); u = act.qrot(act.qmul(hz, m.q['spine_03']), np.array([0, 0, 1.0]))
    l = np.degrees(np.arctan2(u[:, 0], u[:, 2])); l2 = np.where(l > free, free + (most - free) * np.tanh((l - free) / (most - free)), l)
    d = act.smooth((l2 - l)[:, None], 2.0)[:, 0]
    out = m.add_turn('chest', (0, 1, 0), d).add_turn(['pelvis'], (0, 1, 0), 0.45 * d); out.marks = dict(m.marks)
    return out

def _breathe(m, P):
    """breathing on a take whose actor sat stock-still (waiting.breathe; each figure in its own rhythm)"""
    import waiting
    return waiting.breathe(m, sum(map(ord, P['arm'].name)) % 97)

def _calm_wrists(m, most=55.0, sigma=5.0):
    """a hand that pushes on a seat is captured bent 90 degrees back with its direction jumping round the forearm (the
    hand markers are hidden): the hand's direction is smoothed and the bend held to `most` degrees"""
    m = m.copy()
    for sd in act.SIDES:
        f = m.d['lowerarm_' + sd]; h = act._n(act.smooth(m.d['hand_' + sd], sigma)); c = np.clip((h * f).sum(1), -1, 1); a = np.degrees(np.arccos(c))
        lim = np.where(a > 0.6 * most, 0.6 * most + 0.4 * most * np.tanh((a - 0.6 * most) / (0.4 * most)), a)
        p = act._n(h - f * c[:, None]); r = np.radians(lim)[:, None]; m.d['hand_' + sd] = act._n(f * np.cos(r) + p * np.sin(r))
        m.d['palm_' + sd] = act._n(act.smooth(m.d['palm_' + sd], sigma))
    return m

def _bump(tt, a, dur):
    u = np.clip((tt - a) / dur, 0.0, 1.0); return np.sin(math.pi * u ** 0.8) ** 2

def sit_life(m, t_sit, face, every=2.6, until=None):
    """what people do once they have sat down: a second or so later the hips scoot back into the seat (the trunk rocks
    forward and back), then every few seconds the chest turns a little and the weight goes from one side to the other.
    On a finished sit take (seconds of the shot)."""
    tt = np.arange(m.n) / FPS; T = m.seconds if until is None else until; f = np.array([math.cos(face), math.sin(face), 0.0]); lt = np.array([-f[1], f[0], 0.0])
    a = t_sit + 1.0; r = _bump(tt, a, 1.1); k = ss((tt - a - 0.2) / 0.6); out = m.add_turn('chest', (0, 1, 0), 13.0 * r).add_turn('head', (0, 1, 0), -7.0 * r)
    p = out.pos['pelvis']; k0 = float(ss((t_sit - 0.0) / 1.0)); p += f[None] * (0.045 * (1 - k) * ss((tt - t_sit + 1.2) / 1.0))[:, None]; p[:, 2] += 0.012 * _bump(tt, a + 0.1, 0.8)
    i = 0; t = a + 1.7; sg = 1.0
    while t < T - 0.3:
        e = ss((tt - t) / 0.9) * (1 - ss((tt - t - every + 0.3) / 1.0)); out = out.add_turn('chest', (0, 0, 1), sg * 6.0 * e).add_turn('chest', (1, 0, 0), sg * 2.5 * e)
        out.pos['pelvis'] += lt[None] * (-sg * 0.010 * e)[:, None]; sg = -0.8 * sg; t += every; i += 1
    out.marks = dict(m.marks); return out

def _hand_life(side, t, t0, seed=0):
    """(how far along the thigh the hand has slid, how much it is lifted) for a lap hand after t0: now and then one of the
    two hands is taken up and laid down a little further on, never both at once"""
    x = t - t0; P_ = 5.2; o = (1.5 if side == 'r' else 3.7) + 0.35 * math.sin(seed); al = li = 0.0; pos = (0.0, 0.08, -0.03, 0.05)
    n = int(math.floor((x - o) / P_)) if x > o else -1
    if n < 0: return 0.0, 0.0
    u = (x - o - n * P_) / 0.75; al = pos[n % 4] + (pos[(n + 1) % 4] - pos[n % 4]) * float(ss(u)); li = math.sin(math.pi * min(u, 1.0)) ** 2
    return al, li

class Sitter(travel.Walk):
    """the body of sit_down() / stand_up() / walk_sit(): a travel.Walk whose pose() also lays the hands on the
    thighs while seated. Seconds: t0 (starts to move), t_sit (hips on the seat) or t_up (hips leave it), t_stand
    (upright again), marks (the walk's own, if any). The arms are taken over with weight ~0 from 1.6 s before sitting (until
    1.6 s after rising): a hand that pushes on the seat is bent further than our wrist goes, and the wrist's limit
    must not come in with a jump when the hand starts for the thigh."""
    lap_k = None; lag = {'l': 0.0, 'r': 0.0}; lean_deg = None; t_hands = None      # t_hands: the second from which the seated hands stir (None = never)
    def pose(self, P, t, **kw):
        travel.Walk.pose(self, P, t, **kw)
        if self.lap_k is not None:
            a = 0.0
            if self.lean_deg is not None: a = float(np.interp(t * FPS, np.arange(len(self.lean_deg)), self.lean_deg))
            for s in act.SIDES:
                al, li = (0.0, 0.0) if self.t_hands is None else _hand_life(s, t, self.t_hands, len(P['arm'].name))
                if hasattr(self, 't_sit'): al += 0.12 * float(1 - ss((t - self.t_sit + 0.1) / 0.7))      # on the way down the hands land near the knees and slide up as she leans back
                k = float(self.lap_k(t - self.lag[s])); _lap(P, s, k, 0.47 + 0.30 * ss((a + 2.0) / 43.0) + al, li)      # leaned back the hands come up the thighs: the elbows stay bent

def _lean_deg(m):
    """the trunk's forward lean per frame (degrees)"""
    hz = act.qinv(act.qyaw(m.heading())); u = act.qrot(act.qmul(hz, m.q['spine_03']), np.array([0, 0, 1.0]))
    return act.smooth(np.degrees(np.arctan2(u[:, 0], u[:, 2]))[:, None], 4.0)[:, 0]

def _lap(P, side, k, along=0.55, lift=0.0):
    """act.lap with the hand's place on the thigh free (along = share of the way from hip to knee): a hand that stays in
    the middle of the thigh while the trunk leans forward pushes its elbow up behind the back; people's hands slide to the knees"""
    import human
    from mathutils import Vector
    if k <= 0.0: return
    M = P['_M']; L = P['leg'] / 0.9
    th, kn = M['thigh_' + side].translation, M['calf_' + side].translation; x = (kn - th).normalized()
    up = Vector((0, 0, 1)); up = (up - x * up.dot(x)).normalized()
    P.setdefault('thigh_top', {})[side] = th.lerp(kn, along) + up * (0.080 + 0.035 * lift + 0.055 * max(0.0, 0.85 - along)) * L
    act.blend_to(P, side, lambda: human._lap_hand(P, side), k, lift=0.02, elbow=(-0.12, 0.45 if side == 'l' else -0.45, 0.0))      # the elbow goes round the outside (behind the back on one side, in front on the other: straight across it snapped)

def arms_loose(m, k=0.7, out=0.10, elbow=0.20):
    """a take whose hanging arms hang loosely at the body: by as much as an arm simply hangs (act.hang_of) it comes k of
    the way to: upper arm straight down, `out` to the side, forearm and hand a little forward (a soft elbow). The rest of
    the actor's own arm movement (its sway with the body) stays.  m = meet.arms_loose(meet.take('calm'))"""
    h = act.hang_of(m); hd = m.heading(); F = np.stack([np.cos(hd), np.sin(hd), 0 * hd], 1); Lt = np.stack([-np.sin(hd), np.cos(hd), 0 * hd], 1)
    up = np.array([0, 0, 1.0]); out_ = m.copy()
    for s, sg in (('l', 1.0), ('r', -1.0)):
        w = (k * h[s])[:, None]
        for b, f, o in (('upperarm_' + s, -0.05, out), ('lowerarm_' + s, elbow, 0.35 * out), ('hand_' + s, 1.3 * elbow, 0.0)):
            out_.d[b] = act._n(m.d[b] * (1 - w) + act._n(F * f + Lt * (sg * o) - up[None]) * w)
    out_.marks = dict(m.marks); return out_

def _fwd_turn(m, come_from, face, mirror, most=55.0):
    """the sit take's own quarter turn made as wide as the shot needs: come_from = the heading (rad) the person arrives
    with, face = the way the seat looks. -> (take, mirrored?)"""
    h = m.heading(); own = float(h[-1] - h[0])                           # the actor turns left (+) by about 80 degrees
    if come_from is None: return (m.mirror() if mirror else m), mirror
    want = float(act.unwrap_near(face - come_from, 0.0))                 # -180..180
    if mirror is None: mirror = want * own < 0
    if mirror: m = m.mirror(); own = -own
    if want * own < 0: want += math.copysign(2 * math.pi, own)           # asked to turn the take's way round
    extra = max(-math.radians(most), min(math.radians(most), want - own))
    h = m.heading(); i = int(np.argmax(np.abs(h - h[-1]) < math.radians(4)))    # the turn is over
    return m.steer(face=float(h[-1] + extra), a=0.1, b=max(0.6, i / FPS)), mirror

def _too_high(P, seat, what):
    """a child and an adult seat: the takes sit down and stand up with the feet on the floor, which cannot look right"""
    if not act.seat_high(P, seat): return
    L = act.Geom(P).leg; top = (act.HANG_AT + 0.03) * L - 0.11 * (L / 0.9)
    raise ValueError('meet.%s: the seat (%.2f m over its floor) is too high for %s (legs %.2f m): the feet do not reach the floor, and getting on or off '
                     'such a seat is a climb this captured take does not have. Cut to the child already seated: waiting.sit() or meet.seated() (the legs hang), '
                     'or use a seat no higher than %.2f m for this figure.' % (what, seat[2], P['root'].name, L, top))

def sit_shape(m, most=38.0, down=1.5, step=0.6, free=10.0):
    """a sit-down take made to go down the way people do on a bus seat. The actor of 'sitdown' stepped in front of the
    chair with a 0.57 m straddle, bowed 60 degrees with the hips still high, then dropped in 0.7 s. Here:
    step = share of the actor's sideways travel that is kept (the person starts nearer, both steps get shorter);
    down = seconds from the last foot landing to the hips on the seat: the hips start down at once and arrive softly;
    most = the trunk's forward lean (degrees), which now grows only as the hips go down and back (free = lean allowed
    while still standing). Works on the raw take (before act.seat_fit).  m = meet.sit_shape(meet.take('sitdown'))"""
    z = m.pos['pelvis'][:, 2]; i_s = int(act.seated(m, 0.9)[0][0]); zu = float(np.percentile(z[:i_s], 80))
    i_dn = int(np.nonzero(z[:i_s] > zu - 0.015)[0][-1])                                   # the drop starts
    off = np.minimum(m.con['l'].min(1), m.con['r'].min(1))[:i_dn] < 1; i_ft = int(np.nonzero(off)[0][-1]) + 1 if off.any() else max(i_dn - 20, 0)    # both feet stand
    if step < 1.0 and i_ft > 4:                                                           # a shorter way in: start nearer, each foot keeps its landing place
        m = m.copy(); d = {}; prog = {}
        for sd in act.SIDES:
            a = m.pos['ank_' + sd][:, :2]; d[sd] = a[i_ft] - a[0]; sp = np.linalg.norm(np.diff(a[:i_ft + 1], axis=0), axis=1)
            u = np.ones(m.n); u[:i_ft + 1] = np.concatenate([[0], np.cumsum(sp)]) / max(sp.sum(), 1e-6); prog[sd] = u
        dm = (1 - step) * 0.5 * (d['l'] + d['r'])
        for sd in act.SIDES: m.pos['ank_' + sd][:, :2] += dm[None] * (1 - prog[sd])[:, None]
        pp = act.smooth((0.5 * (prog['l'] + prog['r']))[:, None], 5.0)[:, 0]
        for k in m.pos:
            if not k.startswith('ank_'): m.pos[k][:, :2] += dm[None] * (1 - pp)[:, None]
    k = max(int(round(down * FPS)) - 8, i_s - i_ft); u = np.arange(k + 1) / k
    idx = np.concatenate([np.arange(i_ft), i_ft + (i_s - i_ft) * (0.45 * u + 0.55 * (1 - (1 - u) ** 2)), i_s + 72 * (1 - (1 - np.arange(1, 73) / 80.0) ** 1.35) / (1 - 0.1 ** 1.35), np.arange(i_s + 73, m.n)]).astype(float)      # and leans back without a pause: the actor's wait is shortened, his way back slowed
    _ease(idx, i_ft + k + 1, None, 5.0); marks = dict(m.marks); m = m.resample(idx); z = m.pos['pelvis'][:, 2]; h = np.zeros(m.n); h[i_ft:i_ft + k + 1] = (ss(0.80 * u) / float(ss(0.80))) ** 0.9 * (0.82 + 0.18 * u); h[i_ft + k + 1:] = 1.0
    z[i_ft:i_ft + k + 1] = z[i_ft] + (z[i_ft + k] - z[i_ft]) * h[i_ft:i_ft + k + 1]
    hz = act.qinv(act.qyaw(m.heading())); v = act.qrot(act.qmul(hz, m.q['spine_03']), np.array([0, 0, 1.0]))
    l = np.degrees(np.arctan2(v[:, 0], v[:, 2])); cap = free + (most - free) * ss(h / 0.35); cap[i_ft:i_ft + k + 1] *= 1 - 0.22 * ss((u - 0.62) / 0.38); cap[i_ft + k + 1:] *= 0.78        # the trunk is on its way back already when the hips arrive
    lo = 0.6 * cap
    l2 = np.where(l > lo, lo + (cap - lo) * np.tanh((l - lo) / np.maximum(cap - lo, 1e-3)), l)
    i_c = i_ft + k; x = np.clip((np.arange(m.n) - i_c + 14.0) / (1.05 * FPS), 0, 1); e = 0.5 * ss(x) + 0.5 * (1 - (1 - x) ** 2); l3 = l2[i_c - 14] + (-3.0 - l2[i_c - 14]) * e      # once the seat is touched the trunk goes back at once, in one flow (the actor stayed bent for half a second)
    l2 = np.where(np.arange(m.n) >= i_c - 14, np.minimum(l2, l3), l2)
    d = act.smooth((l2 - l)[:, None], 3.0)[:, 0]
    out = m.add_turn('chest', (0, 1, 0), d).add_turn(['pelvis'], (0, 1, 0), 0.45 * d).add_turn('head', (0, 1, 0), -0.7 * d); out.marks = marks     # the actor held the head up against the bow: it must not tip back now
    return out

def _sit_take(P, seat, face, lean, come_from, mirror, most=55.0, down=1.5, step=0.6):
    m, mirror = _fwd_turn(arms_back(_calm_wrists(sit_shape(take('sitdown').calm_head(0.4, 0.4, 0.12), lean, down, step)), 12.0), come_from, face, mirror, most)
    m = act.seat_fit(m, P, seat, face); r = act.seated(m, 0.9)[0]; x = (np.arange(m.n) - r[0]) / FPS
    m.pos['pelvis'][:, 2] += 0.018 * act.smooth(np.interp(x, [-0.55, 0.0, 0.17, 0.36, 0.6], [0.0, 1.0, -0.5, -0.1, 0.0])[:, None], 2.5)[:, 0]      # the weight comes onto the cushion: the hips touch 1.5 cm high and sink in
    return m, r[0], m.n - 1

def _ease(idx, a, b, sigma):
    """smooth a list of frame numbers between a and b in place, seeing its neighbours (smoothed alone, its ends jump)"""
    c = int(3 * sigma) + 2; a = max(a, 0); b = len(idx) if b is None else min(b, len(idx)); lo = max(a - c, 0); hi = min(b + c, len(idx))
    idx[a:b] = act.smooth(idx[lo:hi, None], sigma)[a - lo:b - lo, 0]

def _then_sit(m, i_sit, n):
    """frame numbers that play m to its end and then go to and fro over its seated part (eased turn-rounds): n frames"""
    e = m.n - 1 - 10; i0 = min(i_sit + int(0.7 * FPS), e - 30); w = e - i0; x = np.arange(max(n - e - 1, 0)) + 1
    y = x % (2 * w); tail = e - np.where(y < w, y, 2 * w - y)
    idx = np.concatenate([np.arange(e + 1), tail]).astype(float)[:max(n, 2)]
    _ease(idx, i0, None, 9.0)
    return np.clip(idx, 0, m.n - 1)

def _tuck(m, i_up, k):
    """the actor sat with the legs stretched out and pulled the feet in before getting up; on a bus there is a seat
    in front: the seated feet stand k of the way in already (the last bit is still pulled in before the rise)"""
    m = m.copy()
    for sd in act.SIDES:
        on = act._tidy(m.con[sd].max(1) > 0, 3, 4); runs = [r for r in act._runs(on)]
        a = [r for r in runs if r[0] < i_up - 90]; b = [r for r in runs if r[1] > i_up + 10]
        if not a or not b or a[0] == b[0]: continue
        e = a[0][1]; d = (np.median(m.pos['ank_' + sd][b[0][0]:b[0][1]], 0) - np.median(m.pos['ank_' + sd][a[0][0]:e], 0)) * np.array([1.0, 1.0, 0.0])
        w = 1 - ss((np.arange(m.n) - e) / max(b[0][0] - e, 1.0)); m.pos['ank_' + sd] = m.pos['ank_' + sd] + k * d[None] * w[:, None]
        kn = act._n(m.d['knee_' + sd][b[0][0] + 5][None])[0]; m.d['knee_' + sd] = act._n(m.d['knee_' + sd] * (1 - k * w)[:, None] + kn[None] * (k * w)[:, None])
    return m

def sit_down(P, seat, face, t0=0.0, seconds=8.0, lean=40.0, come_from=None, mirror=None, lap=True, **perf):
    """a person standing in front of a seat takes a step, turns the back to it, sits down and stays seated with small
    life until `seconds`. seat = world point on the cushion under the hips (as human.sit), face = the way the sitter
    looks (rad), t0 = the second they start to move (they stand until then), come_from = the heading (rad) they stand
    with at first (default: the take's own, a quarter turn to the right of face; mirror=True: to the left).
    -> Sitter (act.Performance): .t0, .t_sit (hips on the seat), .xy0 (where they stand at first, m).
    A raised floor: base= or floor_z= (act.floor_base). A seat too high for the figure's feet (a child on an adult
    seat, act.seat_high) raises a ValueError: cut to waiting.sit() / meet.seated(), where the legs hang.
        b = meet.sit_down(her, seat, 0.0, t0=0.5, seconds=7.0);  b.pose(her, t)
        act.Gaze([(0.0, seat), (b.t0 + 0.8, None)]).pose(her, t)        # a look at the seat first, then ahead
    Walking up first: walk_sit(). Getting up again later: stand_up(..., t0=...) and pose whichever is on."""
    seat = act.seat_local(seat, perf.get('floor_z')); _too_high(P, seat, 'sit_down')
    m, i_sit, _ = _sit_take(P, seat, face, lean, come_from, mirror)
    n = int(seconds * FPS) + 2; n0 = int(round(t0 * FPS))
    idx = np.concatenate([np.zeros(n0), _then_sit(m, i_sit, max(n - n0, m.n))])
    if n0: _ease(idx, 0, n0 + 20, 5.0)
    mm = _breathe(sit_life(arm_life(m.resample(idx), 5), t0 + i_sit / FPS, face), P); pf = Sitter(P, mm, **perf); pf.lean_deg = _lean_deg(mm); pf.t0 = t0; pf.t_sit = t0 + i_sit / FPS; pf.t_hands = pf.t_sit + 0.6
    pf.xy0 = tuple(pf.pel[0, :2]); pf.face0 = float(pf.head[0]); pf.lag = {'l': 0.14, 'r': 0.0}
    if lap: pf.lap_k = lambda t, a=pf.t_sit: max(bell((t - a + 1.0) / 1.05), 1e-4 if t > a - 1.9 else 0.0)     # the hands go to the thighs on the way down; ~0 a while before: see Sitter
    return pf

def walk_sit(P, path, seat, face, seconds=10.0, t_go=0.3, lean=40.0, mirror=None, lap=True, go=None, turn_in=70.0, **perf):
    """a person walks along path [(x, y), ...] (m; the last point is left out if it is nearer than 0.3 m to where the
    sit take starts, in front of the seat), stops, turns the back to the seat, sits down and stays seated.
    go = more arguments for travel.plan (speed, style, seed). -> Sitter: .t_arrive, .t_sit, .marks (the walk's).
        b = meet.walk_sit(her, [(1.9, 0.5)], seat, 0.0, seconds=9.0);  b.pose(her, t)"""
    L = act.Geom(P).leg; pts = [np.array(p[:2], float) for p in path]; seat = act.seat_local(seat, perf.get('floor_z')); _too_high(P, seat, 'walk_sit')
    probe, i_sit, _ = _sit_take(P, seat, face, lean, None, False)             # where the sit starts, to know the way in
    for _ in range(2):                                                       # the arriving heading decides the turn, the turn decides the spot
        p0 = probe.pos['pelvis'][0, :2] * L
        while len(pts) > 1 and np.linalg.norm(pts[-1] - p0) < 0.3: pts.pop()
        d = p0 - pts[-1]; come = math.atan2(d[1], d[0])
        probe, i_sit, _ = _sit_take(P, seat, face, lean, come, mirror, most=max(80.0 - turn_in, 10.0) + 25.0)
    p0 = probe.pos['pelvis'][0, :2] * L; h = probe.heading(); h0 = float(act.unwrap_near(h[0], come))
    fe = come + max(-math.radians(turn_in), min(math.radians(turn_in), h0 - come))      # the walk's last steps turn up to turn_in degrees, the sit's own steps the rest
    w = travel.go(P, [tuple(p) for p in pts] + [tuple(p0)], **dict(dict(face_end=fe, t_go=t_go, stop=True, after=0.4), **(go or {}))).m      # go(), not plan(): it picks steps these legs can take
    pv = np.linalg.norm(np.diff(act.smooth(probe.pos['pelvis'][:, :2], 3.0), axis=0), axis=1) * FPS * L
    i_go = int(np.argmax((pv > 0.12) | (np.abs(h[1:] - h[0]) > math.radians(3.0))))       # the sit take's own first move: she does not stand and wait in front of the seat
    ta = min(w.seconds - 0.1, w.marks.get('arrive', w.seconds) - 0.08); tb = max(0.2, i_go / FPS); m = act.join2(w, probe, ta=ta, tb=tb, blend=0.4)
    i_turn = int(np.argmax(np.abs(h - h[-1]) < math.radians(4)))             # the join turned and moved the sit a little: back onto the seat,
    m = m.steer(xy=probe.pos['pelvis'][-1, :2], face=float(h[-1]), a=max(0.0, ta - 1.5), b=ta - tb + i_turn / FPS)   # spread over the steps before it
    i_sit = i_sit + int(round((ta - tb) * FPS))
    n = int(seconds * FPS) + 2
    mm = _breathe(sit_life(m.resample(_then_sit(m, i_sit, max(n, m.n))), i_sit / FPS, face), P); pf = Sitter(P, mm, **perf); pf.t_hands = i_sit / FPS + 0.6; pf.lean_deg = _lean_deg(mm); pf.t0 = ta; pf.t_arrive = float(w.marks.get('arrive', ta)); pf.t_sit = i_sit / FPS
    pf.marks = dict(w.marks); pf.lag = {'l': 0.0, 'r': 0.14}
    if lap: pf.lap_k = lambda t, a=pf.t_sit: max(bell((t - a + 1.0) / 1.05), 1e-4 if t > a - 1.9 else 0.0)     # the hands go to the thighs on the way down; ~0 a while before: see Sitter
    return pf

def stand_up(P, seat, face, t0=1.0, seconds=8.0, then=None, lean=None, mirror=False, lap=True, go=None, tuck=0.55, pace=1.8, settle=True, clear=0.28, lap_off=0.33, **perf):
    """a seated person (small life until t0) pulls the feet in, leans forward, stands up and then: then=None stands
    there on a calm take; then=[(x, y), ...] walks off along those points (m; a first point more than about 30 degrees
    off `face` makes them turn on the spot first, which takes a second; go = more arguments for travel.plan: speed,
    style, seed, stop=False to walk on out of shot). seat, face as sit_down().
    -> Sitter: .t0 (starts to move), .t_up (hips leave the seat), .t_stand (upright), .xy1 (where they stand, m).
        b = meet.stand_up(her, seat, 0.0, t0=2.0, seconds=8.0, then=[(1.6, 0.4), (1.6, 3.0)]);  b.pose(her, t)
    pace = seconds from the start of the lean to standing straight (people take 1.6-2.0; the actor took about 1; None = the
    actor's own). settle (then=None): once up she steps `clear` metres clear of the seat (one foot, the other follows;
    xy1 is where she then stands), the weight goes over to one leg and the arms hang loosely.
    Sitting down earlier in the same shot: a = meet.sit_down(...), b = meet.stand_up(...) and
    act.Chain(P, [(0.0, a), (t_change, b)]) (t_change while seated, before b.t0), see ACT.md. A raised floor: base= or
    floor_z= (act.floor_base). A child on an adult seat: ValueError (see sit_down)."""
    seat = act.seat_local(seat, perf.get('floor_z')); _too_high(P, seat, 'stand_up')
    src = _calm_wrists(soft_lean(take('standup'), lean) if lean else take('standup'))          # the actor rose with about 40 degrees of lean: kept (lean = a cap in degrees)
    if mirror: src = src.mirror()
    r = act.seated(src)[0]; z = src.pos['pelvis'][:, 2]; i_up = int(r[1])
    src = _tuck(src, i_up, tuck)
    i_st = i_up + int(np.argmax(z[i_up:] > np.percentile(z, 90) - 0.02)); i_end = min(src.n - 1, i_st + int((0.5 if then is None else -0.12) * FPS))       # walking off: the first step starts as she straightens
    i_end2 = i_end if then is None else min(src.n - 1, i_st + int(0.62 * FPS)); i_more = i_end2 - max(i_end, i_st); q = src.cut(0.0, i_end2 / FPS); q = act.seat_fit(q, P, seat, face, z_stand=float(np.percentile(z, 90)))
    hz = q.heading(); u = act.qrot(act.qmul(act.qinv(act.qyaw(hz)), q.q['spine_03']), np.array([0, 0, 1.0]))
    lf = np.degrees(np.arctan2(u[:, 0], u[:, 2])); con = np.minimum(q.con['l'].min(1), q.con['r'].min(1))
    late = np.arange(q.n) > i_up - 90; mv = late & ((lf - np.median(lf[:max(i_up - 60, 30)]) > 3.0) | (con < 1))
    i_on = max(10, (int(np.argmax(mv)) if mv.any() else i_up) - 6)                                # the first thing that moves
    i_ln = int(np.argmax(late & (lf - np.median(lf[:max(i_up - 60, 30)]) > 3.0))) or i_on           # the lean starts
    if pace and i_st > i_ln and pace * FPS > i_st - i_ln:
        f = min(pace * FPS / (i_st - i_ln), 1.9); k = int(round((i_st - i_ln) * f))
        idx = np.concatenate([np.arange(i_ln), i_ln + np.arange(k) / f, np.arange(i_st, q.n)]).astype(float)
        _ease(idx, i_ln - 12, None, 4.0); q = q.resample(idx)
        i_up = i_ln + int(round((i_up - i_ln) * f)); i_st = i_ln + k
    q2 = q
    if i_end2 > i_end: q = q.cut(0.0, (q.n - 1 - i_more) / FPS)
    L = act.Geom(P).leg; xy1 = q.pos['pelvis'][-1, :2] * L; f1 = float(q.heading()[-1])
    if then is None:
        st = arms_loose(arms_back(narrow(take('calm')))); need = max(seconds - t0 - (q.n - 1 - i_on) / FPS + 0.5, 1.0)
        st = st.resample(_pingpong(st.n, int(need * FPS) + 2)); m = act.join2(q, st, ta=q.seconds - 0.25, tb=0.25, blend=0.5)
        if settle:                                               # up, and not a statue: a small step, the weight over to the other leg
            ts = i_st / FPS; c, s_ = math.cos(f1), math.sin(f1); sd = 'l' if mirror else 'r'; sg = 1.0 if sd == 'l' else -1.0
            so = 'r' if sd == 'l' else 'l'; d1 = max(clear, 0.11) / L; d2 = max(clear - 0.04, 0.0) / L
            m = step_in(m, sd, ts - 0.05, ((d1 * c - sg * 0.035 * s_), (d1 * s_ + sg * 0.035 * c)), dur=0.55, lift=0.035, hips=0.5)
            if d2 > 0.05: m = step_in(m, so, ts + 0.42, (d2 * c, d2 * s_), dur=0.5, lift=0.03, hips=0.5)
            m = weight_shift(m, ts + 1.35, -sg * 0.035, 1.2); m = weight_shift(m, ts + 3.6, sg * 0.05, 1.4)
            m = arm_life(m, sum(map(ord, P['arm'].name)) % 89, [(ts + 0.55, 'l' if sd == 'r' else 'r', 18.0), (ts + 2.0, 'l' if sd == 'r' else 'r', 0.0)])
            xy1 = xy1 + 0.5 * (d1 + d2) * L * np.array([c, s_])
    else:
        kw = dict(t_go=0.0, after=1.0); kw.update(go or {})
        w = travel.go(P, [tuple(xy1)] + [tuple(p[:2]) for p in then], face_start=f1, **kw).m
        m = act.join2(q, w, ta=q.seconds - 0.2, tb=0.2, blend=0.5); m.marks.update({k: v + q.seconds - 0.4 for k, v in w.marks.items()})
        # the feet go over to the walk at the join, the trunk and hips later: she unfolds at the actor's own pace, knees and back
        # together, and still leans a little into the first step (all of it in that half second was a back that snapped upright)
        mk = dict(m.marks); x = np.minimum(np.arange(m.n), q2.n - 1); k = 1 - ss((np.arange(m.n) - (i_st - 0.10 * FPS)) / (0.72 * FPS)); m = m.overlay(q2, ['upper', 'pelvis'], k)
        i = np.arange(m.n) - i_st; m = m.add_turn('chest', (0, 1, 0), 6.0 * ss(i / (0.2 * FPS)) * (1 - ss((i - 0.35 * FPS) / (0.5 * FPS)))); m.marks = mk
        kp = (1 - ss((np.arange(m.n) - (i_st - 0.30 * FPS)) / (0.70 * FPS)))[:, None]; m.pos['pelvis'] = m.pos['pelvis'] * (1 - kp) + q2.pos['pelvis'][x] * kp
    n0 = int(round(t0 * FPS)); x = np.arange(n0, 0, -1); y = x % (2 * i_on) if i_on else x * 0      # before t0: the seated part, to and fro, ending where the move begins
    head = i_on - np.where(y < i_on, y, 2 * i_on - y); idx = np.concatenate([head, np.arange(i_on, m.n)]).astype(float)
    if n0 > 24: idx[:n0] = np.clip(act.smooth(idx[:n0 + 12, None], 9.0)[:n0, 0], 0, i_on)
    marks = dict(m.marks); mm = _breathe(m.resample(idx), P); pf = Sitter(P, mm, **perf); pf.lean_deg = _lean_deg(mm); sh = t0 - i_on / FPS
    pf.t0 = t0; pf.t_up = i_up / FPS + sh; pf.t_stand = i_st / FPS + sh; pf.xy1 = tuple(xy1); pf.face1 = f1
    pf.marks = {k: v + sh for k, v in marks.items()}
    if lap: pf.lap_k = lambda t, a=pf.t_up: max(1 - bell((t - a - lap_off) / 0.75), 1e-4 if t < a + 1.6 else 0.0)      # the hands push off the thighs and leave them as she straightens
    return pf

def _pingpong(n, length, start=0):
    i = (np.arange(length) + start) % (2 * (n - 1)); i = np.where(i < n, i, 2 * (n - 1) - i).astype(float)
    return np.clip(act.smooth(i[:, None], 9.0)[:, 0], 0, n - 1)       # the turn-round is eased: the take slows, stops and runs back

# ---------------------------------------------------------------- a card held by one end (so another hand can take the other)
# The kit's 'show' grip lays the card across the whole palm. To give it away it is held as people hold a card they hand
# over (a key pinch): flat on the thumb side of the curled index finger, the thumb pad on top, two thirds of it sticking
# out past the hand. The place in the hand is worked out from the figure's own finger bones, so it fits every cast member.
GIVE = dict(back=0.016, fing={'index': (36, 54, 26), 'middle': (36, 50, 24), 'ring': (40, 50, 24), 'pinky': (44, 52, 26)},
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
    import human, grasp, bpy, hands
    from mathutils import Vector, Matrix
    keep = P.setdefault('meet_pinch', {}); key = (side, name)
    if key in keep: return keep[key]
    arm = P['arm']; pb = arm.pose.bones; B = arm.data.bones; o = P[name]; s_ = '_' + side
    Mi = B['hand' + s_].matrix_local.inverted(); L = B['hand' + s_].length
    f = ((Mi @ B['middle_03' + s_].tail_local) - (Mi @ B['middle_01' + s_].head_local)).normalized()        # along the fingers
    A = (Mi @ B['index_01' + s_].head_local) - (Mi @ B['ring_01' + s_].head_local); A = (A - f * A.dot(f)).normalized()   # to the thumb side
    on = human.ALIVE; human.ALIVE = 0.0; was = {n: (pb[n].rotation_mode, pb[n].rotation_quaternion.copy(), pb[n].rotation_euler.copy()) for n in grasp._bones(side)[1:]}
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
    into = (lambda: hits(True) + hits(False)) if hands.WRAP_ON else (lambda: hits(True))      # (thumb skin over a bent index tip counts as the index's: any new hit is the thumb's)
    lo, hi = 0.0, 1.0; put('thumb', 1.0)                         # the thumb comes down onto the card
    if into() > 0:
        for _ in range(7):
            mid = 0.5 * (lo + hi); put('thumb', mid)
            if into() > 0: hi = mid
            else: lo = mid
    else: lo = 1.0
    put('thumb', lo); o.hide_render = hid; P.get('grasp_placed', set()).add(o.name)
    q1 = _finger_q(P, side)
    if hands.WRAP_ON:                                            # the three fingers under the card: a loose fist, side by side (hands.WRAP['key']); as the hand opens they only loosen
        hands.shut(P, side); hands.set_fingers(P, side, hands.thumb_on(P, side, name)); q1 = _finger_q(P, side); soft = hands.shape(P, side, 'relaxed'); q0 = {n: q1[n].slerp(q, 0.72) if n.startswith('thumb') else q if n.startswith('index') else q1[n].slerp(soft[n], 0.7) for n, q in q0.items()}
    keep[key] = dict(q=q1, open=q0, r=r, thumb=lo, base=base)
    for n, (md, q, e) in was.items(): pb[n].rotation_mode = md; pb[n].rotation_quaternion = q; pb[n].rotation_euler = e      # the hand as it was: working this out must not show in the frame it happens in
    bpy.context.view_layer.update()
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
    t = P.get('t') or 0.0; C = Vector((sh.x + 0.30 * k, sgn * 0.06, e.z - 0.38 * k)); n = e - C                # held, not nailed: it drifts and is tilted a little to and fro
    C += Vector((0.010 * math.sin(1.3 * t + 0.4), 0.008 * math.sin(0.9 * t), 0.014 * math.sin(1.7 * t + 1.0)))
    n += Vector((0, sgn, 0)) * (0.30 * n.length * math.sin(2.0 * t)) + Vector((0, 0, 1)) * (0.18 * n.length * math.sin(2.7 * t + 0.7))
    return W @ C, W.to_3x3() @ _R(Vector((0.45, -sgn * 1.0, 0.25)), n)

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
    overlap = seconds both hands are on the card (people: 0.2-0.3, counted from the first touch; the last centimetre of the reach is made with the card already in the fingers).
    Times (seconds): t_touch (the taker's hand is on it), t_swap, t_release (the giver's fingers open), t_end (both arms
    are done). Call pose(t) after both bodies are posed; card_point(t) = where the card is (for act.Gaze)."""
    def __init__(self, giver, taker, t0=1.0, name='card', sides=('r', 'r'), before=None, after=None,
                 reach=0.85, lag=0.3, overlap=0.20, beat=0.06, away=0.95, share=0.5, height=0.20, tilt=12.0, base=None, floor_z=None, space=None):
        # (base, floor_z, space: accepted like everywhere, not needed: a Handover follows the two bodies wherever they are posed)
        self.g, self.k = giver, taker; self.name = name; self.sg, self.sk = sides; self.before = before; self.after = after
        self.t0 = t0; self.reach = reach; self.share = share; self.height = height; self.tilt = tilt; self.away = away
        self.t_start_taker = t0 + lag; self.t_arrive = t0 + lag + reach * 0.95; self.t_touch = self.t_start_taker + 0.86 * reach * 0.95; self.t_swap = self.t_touch + min(0.14, 0.5 * overlap)
        self.t_release = self.t_touch + overlap; self.t_retract = self.t_release + beat; self.t_end = self.t_retract + away; self.t_straight = self.t_release + 0.75       # the bodies come up again once the card is over

    def side_of(self, P): return self.sg if P is self.g else self.sk if P is self.k else None
    def hand_out(self, P, t):
        """0..1: how far P's hand is out from the body at second t (what its other arm answers to)"""
        lv = lambda f: 0.0 if f is None else 0.55 if f is not card_rest else 0.35
        if P is self.g: a = lv(self.before); return (a + (1.0 - a) * bell((t - self.t0) / self.reach)) * (1.0 - bell((t - self.t_retract) / self.away))
        b = lv(self.after); return bell((t - self.t_start_taker) / (self.t_arrive - self.t_start_taker)) * (1.0 - (1.0 - b) * bell((t - self.t_release) / self.away))

    def meet_frame(self, t):
        """(C, R3) world for the giver's card where the two hands meet: between the two shoulders, between elbow and
        chest height, the card's free end towards the taker, its face turned half up"""
        import human
        from mathutils import Vector, Matrix
        g, k = self.g, self.k
        a = human._body_mw(g) @ human._torso(g, g['rest']['upperarm_' + self.sg]); b = human._body_mw(k) @ human._torso(k, k['rest']['upperarm_' + self.sk])
        d = b - a; dz = d.z; d.z = 0; n = d.length; d.normalize(); left = Vector((0, 0, 1)).cross(d)
        s = self.share - 0.05 * (1 - ss((t - self.t0 - self.reach) / max(self.t_touch - self.t0 - self.reach, 0.05)))     # she still comes a little closer while he reaches
        C = a + d * (n * s + 0.045 * ss((t - self.t_touch + 0.12) / 0.5)); C.z = 0.5 * (a.z + b.z) - self.height      # the card keeps travelling a little while both hold it: joined hands are never still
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
        give_grip(g, sg, self.name); give_grip(k, sk, self.name)      # both cards sit in their hands from the first frame posed, also the hidden one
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
        back = bell((t - self.t_retract) / self.away); fk = float(ss((t - self.t_release - 0.1) / 0.62))       # the fingers let go and fall shut as the arm starts home, not when it is there
        if back > 0.0 or fk > 0.0:
            if back < 1.0:                                       # home in two parts: most of the way at once, the last bit settles (an arm that falls back is no eased tween)
                ub = (t - self.t_retract) / self.away; kb = 0.85 * bell(ub / 0.8) + 0.15 * float(ss((ub - 0.35) / 0.65))
                A = act.arm_state(g, sg); giver(); act.set_arm(g, act.arm_state(g, sg), A, kb, max(fk, kb), 0.065)
            else: real[0] = (mf[0], mf[1] @ FLIP)
        elif self.before is None:
            if u < 1.0:
                card_hang(g, sg, self.name)
                if u > 0.0: A = act.arm_state(g, sg); giver(); act.set_arm(g, A, act.arm_state(g, sg), u, u, 0.07)
            else: giver()
        elif u < 1.0: giver(_mixf(self.before(g, sg), mf, u, 0.05)); Mg = cg.matrix_world; real[0] = (Mg.translation.copy(), Mg.to_3x3().normalized() @ FLIP)
        else: giver()
        if back > 0.0 or fk > 0.0: g.get('held', {}).pop(sg, None)
        bpy.context.view_layer.update()
        # ---- the taker: leaves `lag` later, opens the hand on the way, closes on the card, takes it away after the release
        T = self.t_arrive - self.t_start_taker; ut = bell((t - self.t_start_taker) / T)
        op_k = 1.0 - ss((t - (self.t_touch - 0.30)) / 0.46)
        w = bell((t - self.t_release) / self.away)
        fm = (mf[0], mf[1] @ FLIP); fr = real[0] or fm
        def taker(frame=None):                                   # the planned place on the way, the real card as the hand arrives
            frame = frame or _mixf(fm, fr, ss((ut - 0.6) / 0.35)); card_hold(k, frame[0], frame[1], side=sk, name=self.name, open_=op_k)
        if w > 0.0:
            if self.after is not None: taker(_mixf(fr, self.after(k, sk), w, 0.04))
            else:
                card_hang(k, sk, self.name)
                if w < 1.0: A = act.arm_state(k, sk); taker(fr); act.set_arm(k, act.arm_state(k, sk), A, w, 1.0, 0.065)
        elif ut >= 1.0: taker()
        else:                                                    # the fingers uncurl a moment before the hand leaves
            kf = float(ss((t - self.t_start_taker + 0.22) / (T + 0.16)))
            if kf > 0.0: act.blend_to(k, sk, taker, max(ut, 1e-6), kf, 0.075)
        if ut < 1.0: k.get('held', {}).pop(sk, None)
        bpy.context.view_layer.update()
        mine = t >= self.t_swap
        if mine and back <= 0.0 and fk <= 0.0 and w <= 0.0:                    # between the swap and the release her hand stays on HIS card
            Mk = ck.matrix_world; giver((Mk.translation.copy(), Mk.to_3x3().normalized() @ FLIP)); bpy.context.view_layer.update()
        for o, on in ((cg, not mine), (ck, mine)):
            o.hide_render = not on
            for c in o.children: c.hide_render = not on
        for P, s in ((g, sg), (k, sk)): P.setdefault('_pin', {})[s] = float(ss((self.hand_out(P, t) - 0.45) / 0.4))      # hands that meet stay where they meet: only an elbow gives way (clear.py)

def nod(P, t, at, deg=7.0, dur=0.55):
    """a small nod on top of whatever the head does: call AFTER the Gaze. at = the second it starts (or a list of
    seconds), deg = how far the chin goes down. Stateless.   meet.nod(insp, t, [h.t_swap + 0.2], 6.0)"""
    import human, bpy
    from mathutils import Vector, Quaternion
    a = 0.0
    for t0 in (at if isinstance(at, (list, tuple)) else [at]):
        u = (t - t0) / dur
        if 0.0 < u < 1.0: a += deg * math.sin(math.pi * u ** 0.7) ** 2
    if a == 0.0: return
    pb = P['arm'].pose.bones; ax = P['arm'].matrix_world.to_3x3().inverted() @ (human._body_mw(P).to_3x3() @ Vector((0, 1, 0)))
    for b, sh in (('neck_01', 0.35), ('head', 0.65)):
        loc = (pb[b].matrix.to_3x3().inverted() @ ax).normalized(); pb[b].rotation_mode = 'QUATERNION'
        pb[b].rotation_quaternion = pb[b].rotation_quaternion @ Quaternion(loc, math.radians(a * sh)); bpy.context.view_layer.update()

# ---------------------------------------------------------------- a phone shown to a scanner
def _eye0(P):
    """where the eyes are when the head sits straight on the chest (body space): holds hang from the chest, not from a
    head that looks about"""
    import human
    from mathutils import Vector
    return human._torso(P, P['rest']['head'] + Vector((0.09, 0.0, 0.07)))

def _grip_fit(P, side, key, prop, fing):
    """the ONE finger fit of a hold (per figure, hand and prop), made on still fingers the first time and kept: (finger
    rotations, where the prop sits in the hand). The fit is the hand's own business (prop and fingers in the hand's
    space), so it does not matter on which frame it is made."""
    import human, grasp, bpy, hands
    g = P.setdefault('_meet_grip', {}); k = (key, side)
    if k not in g:
        al = human.ALIVE; human.ALIVE = 0.0
        try: fing(); fing()                                      # (twice: the kit seats a prop in the hand on its first call)
        finally: human.ALIVE = al
        bpy.context.view_layer.update(); pb = P['arm'].pose.bones
        if key == 'ph' and hands.WRAP_ON: hands.phone_home(P, side); hands.wrap(P, side, prop, human.PHONE, o=dict(thumb=dict(inset=0.014)))      # a phone: all five fingers really round it, the thumb at the glass's near edge (it covers nothing the other one has to see)
        g[k] = ({n: pb[n].rotation_quaternion.copy() for n in grasp._bones(side)[1:]}, prop.location.copy(), prop.rotation_euler.copy())
    prop.location = g[k][1]; prop.rotation_euler = g[k][2]; P.setdefault('grasp_placed', set()).add(prop.name)
    return g[k]

def _grip_put(P, side, key, prop, fing):
    """the hold's fingers without a fit: the hand-set shape (fing(), its fits standing down), then the kept fingers"""
    import bpy
    q, loc, rot = _grip_fit(P, side, key, prop, fing); kp = P.setdefault('_kept', {}); kp[side] = True; pb = P['arm'].pose.bones
    try: fing()
    finally: kp.pop(side, None)
    for n, v in q.items(): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = v
    prop.location = loc; prop.rotation_euler = rot; bpy.context.view_layer.update()

def phone_at(P, C, top, normal, side='r', spin=20.0):
    """<side> hand holds its phone (human.add_phone) with the glass centred on world point C, the screen facing along
    `normal` and the phone's top edge towards `top` (world vectors; the wrist may turn it up to `spin` degrees in its own
    plane). The kit's reading grip."""
    import human, hands
    from mathutils import Vector, Matrix
    sgn = 1 if side == 'l' else -1; ph = P['ph']; B = human._body_mw(P).inverted(); B3 = B.to_3x3()
    def fing(): human.grip(P, side); human._fit(P, side, ph, 'phone'); human._wrap_thumb(P, side, ph, human.PHONE, human.PHONE_T)
    if human.ALIVE or hands.WRAP_ON: _grip_fit(P, side, 'ph', ph, fing)           # living fingers would be fitted again on every frame (3 s): one fit per hold, kept; first of all, because it also says how the phone lies in the hand
    z = (B3 @ Vector(normal)).normalized(); x = B3 @ Vector(top); x = (x - z * x.dot(z)).normalized(); y = z.cross(x)
    M3 = Matrix((x, y, z)).transposed() @ Matrix.Rotation(math.radians(-90), 3, 'Z') @ ph.rotation_euler.to_matrix().inverted()
    Cb = B @ Vector(C); sh = human._torso(P, P['rest']['upperarm_' + side])
    if human.ALIVE or hands.WRAP_ON:
        human._arm_to(P, side, Cb - M3 @ human._phone_off(P, side), M3, Vector((-0.25, sgn * 0.55, sh.z - 0.5)), free=(z, Cb, spin))
        _grip_put(P, side, 'ph', ph, fing); return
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
    return W @ C, W3 @ (_about(z, 40.0 * sgn) @ y.cross(z)), W3 @ z

def _about(ax, deg):
    from mathutils import Matrix
    return Matrix.Rotation(math.radians(deg), 3, ax)

def phone_show(P, to, side='r', t=0.0, out=0.40, flat=0.0, tip=0.0):
    """(C, top, normal) world: the phone held up and out towards the world point `to` (the inspector's scanner hand or
    chest), screen up and tipped to them, `out` metres in front of the shoulder (0.40 = towards a scanner; 0.28 = just
    shown); flat = 0: the glass still half towards its owner, 1: lying flat for a scanner that comes from above; drifts a
    few millimetres, as a held-out hand does"""
    import human
    from mathutils import Vector
    sgn = 1 if side == 'l' else -1; W = human._body_mw(P); W3 = W.to_3x3(); e = _eye0(P); k = P['leg'] / 0.9
    sh = human._torso(P, P['rest']['upperarm_' + side]); tb = W.inverted() @ Vector(to)
    h = Vector((tb.x - sh.x, tb.y - sh.y, 0.0)).normalized(); up = Vector((0, 0, 1))
    C = Vector((sh.x, sh.y * 0.6, e.z - 0.43 * k)) + h * (out * k)            # at the height where a palm-up wrist is at ease (higher, no wrist can tip the glass away from its owner)
    C = sh + _short(C - sh, 0.80 * _arm_len(P, side))                      # the phone lies on the palm: the wrist is nearer than its centre
    C += Vector((0.004 * math.sin(1.9 * t + 1.0), 0.003 * math.sin(1.3 * t), 0.004 * math.sin(2.3 * t + 2.0)))
    z = (up * (0.88 + 0.09 * flat) + h * min(0.59 * flat - 0.35 + tip, 0.27) - up.cross(h) * (0.10 * -sgn)).normalized(); tilt = 0.03 * math.sin(1.1 * t + 0.5)      # tip: the glass turned on towards them (0.45 = about 25 degrees more)
    return W @ C, W3 @ (_about(z, 58.0 * sgn) @ (h + up * tilt)), W3 @ z

def phone_up(P, to, k, side='r', t=0.0, out=0.40, flat=0.0, tip=0.0):
    """the phone between being read (k = 0) and held out towards the world point `to` (k = 1); t only drives the drift.
        meet.phone_up(him, human.eye_world(insp), act.bell((t - 3.0) / 0.8), 'r', t)"""
    phone_at(P, *_mix3(phone_read(P, side), phone_show(P, to, side, t, out, flat, tip), k, 0.02), side=side, spin=20.0)   # the phone lies across the palm as the wrist likes it (_about); a wide free turn had two answers and jumped between them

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

def scanner_at(P, C, aim, screen, side=None, press=0.0, low=0.0):
    """<side> hand holds its scanner (human.add_scanner) centred on world point C, its scan window pointing along `aim`
    and its screen facing along `screen` (world vectors; aim is kept, the screen squared to it). press 0..1 = the thumb
    pushes the scan key."""
    import human
    from mathutils import Vector
    side = side or P.get('scanner_side', 'r'); sgn = 1 if side == 'l' else -1; B = human._body_mw(P).inverted(); B3 = B.to_3x3()
    scanner_grip(P); y = (B3 @ Vector(aim)).normalized(); z = B3 @ Vector(screen); z = (z - y * z.dot(y)).normalized()
    from mathutils import Matrix
    Ms = Matrix((y.cross(z), y, z)).transposed(); Cb = B @ Vector(C)
    if human.ALIVE: _grip_fit(P, side, 'scanner', P['scanner'], lambda: _scanner_fing(P, side))      # the scanner sits in the hand before the arm is solved
    r3, co = human._scanner_hand(P, side, Ms); sh = human._torso(P, P['rest']['upperarm_' + side])
    pole = Vector((-0.25, sgn * 0.55, sh.z - 0.5)).lerp(Vector((-0.45, sgn * 0.16, sh.z - 0.75)), low)      # low = 1: the elbow down at the ribs (reading), not out to the side
    human._arm_to(P, side, Cb - r3 @ co, r3, pole, free=(r3 @ (P['scanner'].rotation_euler.to_matrix() @ Vector((0, 1, 0))), Cb, 20.0))
    _scanner_hand_on(P, side, press)

def _scanner_fing(P, side):
    import human
    style = human._scanner_fingers(P, side, 0.85); human._fit(P, side, P['scanner'], style)
    if style == 'terminal': human._wrap_thumb(P, side, P['scanner'], P.get('scanner_size', human.SCANNER), human.SCAN_T, taper=0.85, inset=0.009, deep=0.02, drop=0.012, round_all=True)

def _scanner_hand_on(P, side, press=0.0):
    import human, bpy
    if human.ALIVE: _grip_put(P, side, 'scanner', P['scanner'], lambda: _scanner_fing(P, side))      # one fit per hold (see phone_at)
    else: _scanner_fing(P, side)
    if press > 0.0:                                              # the index finger taps the side key: off it and down again (never into the case)
        for j, a in ((2, -6.0), (3, -8.0)):
            pb = P['arm'].pose.bones['index_0%d_%s' % (j, side)]; from mathutils import Quaternion
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion((1, 0, 0), math.radians(a * press))
        bpy.context.view_layer.update()

def scanner_hang(P, side=None):
    """the scanner in the hand of the arm as the body has it (hanging at the hip): only the fingers hold it"""
    scanner_grip(P); _scanner_hand_on(P, side or P.get('scanner_side', 'r'))

POINT = dict(fing={'index': (10, 14, 8), 'middle': (40, 50, 26), 'ring': (45, 53, 28), 'pinky': (47, 54, 28)}, thumb=dict(swing=4.0, flat=-30.0, j2=16.0, j3=14.0))

def finger_on(P, side, point, normal, k=1.0):
    """<side> hand's index fingertip on the world point `point` of a surface that faces along `normal` (a screen held in
    the other hand): the finger comes down on it from its own side, the other fingers curled. k = 0..1 of the way from what
    the arm was doing (after the body is posed).
        meet.finger_on(insp, 'r', sc.scanner_point(), n, act.bell((t - 4.0) / 0.7))"""
    import human, bpy
    from mathutils import Vector
    if k <= 0.0: return
    sg = 1.0 if side == 'l' else -1.0; W = human._body_mw(P); iW = W.inverted(); R3 = iW.to_3x3(); s_ = '_' + side
    def put():
        h = iW @ Vector(point); nb = (R3 @ Vector(normal)).normalized(); sh = Vector(P['_M']['upperarm' + s_].translation)
        y = Vector((0.66, -sg * 0.72, -0.12)); y = (y - nb * (y.dot(nb) + 0.40)).normalized()      # along the fingers: across to the other hand, 25 degrees down onto the glass
        z = Vector((-0.55, 0.0, -1.0)); r3 = human._frame(y, (z - y * z.dot(y)).normalized())    # the palm down, the elbow out at the side: the forearm comes round in front of the belly, not through it
        wrist = h - r3 @ Vector((0.0, 0.17, 0.0)) * (P['leg'] / 0.9)
        for _ in range(2):                                       # the second time with the fingertip where it really is
            human._arm_to(P, side, wrist, r3, sh + Vector((0.04, sg * 0.55, -0.50)), free=(tuple(y), tuple(h), 35.0))
            _fingers(P, side, POINT['fing'], POINT['thumb']); bpy.context.view_layer.update()
            pb = P['arm'].pose.bones; tip = act._bs(P) @ pb['index_03' + s_].tail; hm = act._bs(P) @ pb['hand' + s_].matrix
            wrist = Vector(hm.translation) + (h - tip)
    act.blend_to(P, side, put, k, k, lift=0.02)

def ask(P, k, side='r', to=None, t=0.0):
    """'may I see your ticket?': the <side> hand comes up in front of the belt, open, palm up, towards the world point `to`
    (or straight ahead), elbow bent at the side. k = 0..1 of the way from what the arm was doing (after the body).
        meet.ask(insp, act.bell((t - b.t_say) / 0.6) * (1 - act.bell((t - b.t_say - 0.85) / 0.7)), 'r', human.eye_world(him), t)"""
    import human
    from mathutils import Vector
    if k <= 0.0: return
    sg = 1.0 if side == 'l' else -1.0; kk = P['leg'] / 0.9; sh = human._torso(P, P['rest']['upperarm_' + side]); d = Vector((1, 0, 0))
    if to is not None: d = human._body_mw(P).inverted() @ Vector(to) - sh; d.z = 0; d.normalize(); d.y = max(-0.6, min(0.6, d.y)); d.normalize()
    def put():
        wr = sh + d * (0.27 * kk) + Vector((0.0, sg * 0.03, -0.36 * kk + 0.008 * math.sin(2.2 * t)))
        y = (d + Vector((0, -sg * 0.12, 0.10))).normalized(); z = Vector((-0.30, -sg * 0.42, 1.0)); r3 = human._frame(y, (z - y * z.dot(y)).normalized())
        human._arm_to(P, side, wr, r3, sh + Vector((-0.22, sg * 0.16, -0.50))); human.relax(P, side)
    act.blend_to(P, side, put, k, k, lift=0.02)

class Scan:
    """an inspector scans the phone a passenger holds up. insp has a scanner (human.add_scanner), pax a phone
    (human.add_phone). t0 = the second the passenger starts to raise the phone. The scanner hand leaves 0.35 s later, comes
    up from the hip, points at the screen, settles, is pressed (t_press), goes to the chest to be read (t_read .. t_look:
    eyes on the result, then on the passenger), and down again (t_end). The passenger lowers the phone after the press.
    card='card': a card instead of the phone; the passenger holds it out themselves (hands.card_from_pocket, posed first)
    and only the inspector's side is done here: near=0.085, over=0.012 bring its nose over the card's front half, looking down at it.
    Call pose(t) after both bodies are posed. Gaze targets (after pose): phone_point(), scanner_point().
        sc = meet.Scan(insp, him, t0=1.0);  ...bodies...;  sc.pose(t)"""
    def __init__(self, insp, pax, t0=1.0, pax_side='r', side=None, up=0.75, lag=0.35, reach=0.95, settle=0.42, read=1.7, near=0.185, lower=True, tip=0.24, tap=True, out=0.46, card=None, over=0.0,
                 base=None, floor_z=None, space=None):                    # (the last three: accepted like everywhere, not needed: a Scan follows the two bodies)
        self.i, self.p = insp, pax; self.tip = tip; self.tap = tap; self.ps = pax_side; self.s = side or insp.get('scanner_side', 'r'); self.near = near; self.lower = lower; self.out = out; self.what = card or 'ph'; self.over = over
        self.t0 = t0; self.up = up; self.reach = reach; self.t_start = t0 + lag; self.t_aim = self.t_start + reach
        self.t_press = self.t_aim + settle; self.t_back = self.t_press + 0.16; self.t_read = self.t_back + 0.85
        self.t_look = self.t_read + read; self.t_down = self.t_look + 0.25; self.t_end = self.t_down + 1.0
        self.t_straight = self.t_press + 0.65; self.t_pax_down = self.t_press + 0.48; self.t_tap = self.t_read + 0.5      # the free hand's finger on the screen (tap=True)

    def side_of(self, P): return self.s if P is self.i else self.ps if P is self.p else None
    def hand_out(self, P, t):
        """0..1: how far P's hand is out (see Handover.hand_out)"""
        if P is self.p: return bell((t - self.t0) / self.up) * (1.0 - bell((t - self.t_pax_down) / 0.95))
        return bell((t - self.t_start) / self.reach) * (1.0 - 0.4 * bell((t - self.t_back) / 0.85)) * (1.0 - bell((t - self.t_down) / 1.0))

    def phone_point(self, t=None): return self.p[self.what].matrix_world.translation.copy()
    def scanner_point(self, t=None): return self.i['scanner_screen'].matrix_world.translation.copy()

    def pose(self, t):
        import human, bpy
        from mathutils import Vector
        i, p = self.i, self.p
        # ---- the passenger: from reading to held out, a small drift, down again after the beep
        Wi = human._body_mw(i); to = Wi @ human._torso(i, i['rest']['upperarm_' + self.s] + Vector((0.25, 0, -0.25)))
        k = bell((t - self.t0) / self.up) * (1 - bell((t - self.t_pax_down) / 0.95) if self.lower else 1.0)
        ta = -0.24 + self.tip * float(ss((t - self.t_aim + 0.40) / 0.7)) + 0.16 * float(ss((t - self.t_aim - 0.04) / 0.30) * (1 - ss((t - self.t_press - 0.10) / 0.5)))           # he turns the glass to the scanner once he sees where it comes from, and a little more as it hunts for the code
        if self.what == 'ph': phone_up(p, to, k, self.ps, t, out=self.out, flat=1.0, tip=ta)
        bpy.context.view_layer.update()
        # ---- the inspector: hip -> aimed at the screen (settles, press) -> chest (reads) -> hip
        ph = p[self.what].matrix_world; pc = ph.translation.copy(); pn = (ph.to_3x3() @ Vector((0, 0, 1))).normalized()
        if pn.dot(human.eye_world(i) - pc) < 0: pn = -pn                  # the glass side
        W3 = Wi.to_3x3(); sg = 1 if self.s == 'l' else -1; kk = i['leg'] / 0.9; ey = human.eye_world(i)
        shb = human._torso(i, i['rest']['upperarm_' + self.s])
        q0 = Wi @ (shb + Vector((0.02, -sg * 0.27, -0.20)) * kk)            # low in front of the chest: from here a wrist can aim forward and down
        a = (q0 - pc).normalized() * 0.75 + pn * 0.25; a.z *= 0.6; a.normalize()          # from his side and a little above: a wrist cannot point a scanner steeply down
        st = ss((t - self.t_aim) / 0.3); pr = math.sin(math.pi * min(max((t - self.t_press + 0.16) / 0.26, 0.0), 1.0))   # the finger is down again at t_press
        e = float(1 - ss((t - self.t_aim + 0.06) / 0.30)) - 0.22 * math.sin(math.pi * min(max((t - self.t_aim - 0.08) / 0.34, 0.0), 1.0)) ** 2      # aims a hand's breadth beside the code, comes over, a touch too far, on it: then the beep
        lat = Vector((0, 0, 1)).cross(a).normalized(); pt = pc + lat * (0.045 * e) + Vector((0, 0, 0.012 * e))
        C1 = pc + lat * (0.028 * e) + a * (self.near + 0.02 * (1 - st) - 0.006 * pr)          # comes in the last bit as it settles; a small push with the press
        C1 += Vector((0, 0, 1)) * (0.030 * (1 - float(ss((t - self.t_aim + 0.05) / 0.4))) + 0.004 * math.sin(3.1 * t)) + W3 @ Vector((0.004 * math.sin(2.3 * t), 0.007 * math.sin(1.7 * t + 1.0), 0))      # comes in high, finds the code, never stock-still
        C1.z += self.over
        C1 = q0 + _short(C1 - q0, 0.52 * kk)                               # as near as the arm goes easily: from further off he still points at it
        aim = (pt - C1).normalized(); F1 = (C1, aim, (ey - C1).normalized())
        ur = ss((t - self.t_tap - 0.25) / 0.5); kt = bell((t - self.t_tap + 0.75) / 0.75) * (1 - bell((t - self.t_tap - 0.22) / 0.85)) if self.tap else 0.0
        kh = bell((t - self.t_tap + 1.05) / 0.85) * (1 - bell((t - self.t_tap - 0.4) / 0.9)) if self.tap else 0.0          # the handheld is brought out and to the middle for the finger
        Cr = Wi @ (shb + Vector((0.31 + 0.11 * kh, -sg * (0.08 + 0.07 * kh), -0.28 + 0.03 * ur + 0.004 * math.sin(1.9 * t))) * kk)           # read where people hold a handheld: in front of the lower chest on its own side, elbow at the ribs
        e0 = Wi @ _eye0(i); F2 = (Cr, W3 @ Vector((0.55, sg * 0.84, 0.42)).normalized(), (e0 - Cr).normalized())       # turned in its own plane to where the wrist is at ease (tried every 20 degrees)
        u1 = bell((t - self.t_start) / self.reach); u2 = bell((t - self.t_back) / 0.85); u3 = bell((t - self.t_down) / 1.0)
        def at():
            if u2 < 1.0:                                         # the wrist cannot always turn the window fully onto the screen: then the hand moves
                scanner_at(i, *F1, side=self.s, press=pr); bpy.context.view_layer.update()      # sideways until the line it does point along meets the phone
                Mo = i['scanner'].matrix_world; av = (Mo.to_3x3() @ Vector((0, 1, 0))).normalized(); d = pt - Mo.translation
                mv = d - av * d.dot(av); mv.z *= not self.over      # held over a card it stays above it
                G1 = (F1[0] + mv, av, F1[2])
            else: G1 = F1
            scanner_at(i, *(G1 if u2 <= 0.0 else _mix3(G1, F2, u2, 0.0)), side=self.s, press=pr, low=ss(u2 * 1.4))
        if u1 <= 0.0 or u3 >= 1.0: scanner_hang(i, self.s)
        elif u3 > 0.0: scanner_hang(i, self.s); A = act.arm_state(i, self.s); at(); act.set_arm(i, act.arm_state(i, self.s), A, u3, 1.0, 0.03)
        elif u1 < 1.0: scanner_hang(i, self.s); A = act.arm_state(i, self.s); at(); act.set_arm(i, A, act.arm_state(i, self.s), u1, 1.0, 0.06)
        else: at()
        bpy.context.view_layer.update()
        if self.tap:                                             # the other hand comes over, one finger taps the screen once, goes home
            if kt > 0.0:
                Ms = i['scanner'].matrix_world.to_3x3().normalized(); n = (Ms @ Vector((0, 0, 1))).normalized()
                if n.dot(ey - self.scanner_point()) < 0: n = -n
                off = 0.035 * (1 - math.sin(math.pi * min(max((t - self.t_tap + 0.12) / 0.3, 0.0), 1.0)) ** 2) if t < self.t_tap + 0.18 else 0.035
                finger_on(i, 'r' if self.s == 'l' else 'l', self.scanner_point() + n * (0.002 + off), n, kt)
        i.setdefault('_pin', {}).update({self.s: float(ss((self.hand_out(i, t) - 0.45) / 0.4)), 'r' if self.s == 'l' else 'l': float(ss((kt - 0.5) / 0.4))}); p.setdefault('_pin', {})[self.ps] = float(ss((self.hand_out(p, t) - 0.45) / 0.4))
