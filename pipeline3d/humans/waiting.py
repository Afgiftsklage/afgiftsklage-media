"""pipeline3d/humans/waiting.py: people who stand, sit and wait, alone and in groups (22 Dec 2026, on act.py).

A waiting person is built from calm stretches of real capture (CMU "standing still", "wait for bus", "sitting in chair",
"conversation"), strung together in an order drawn from a seed. Where one stretch ends and the next has the feet
elsewhere, the person shifts the weight and takes one or two small steps; arms, head and eyes are laid on top (a phone,
a hand in the pocket, hands together, a look down the road). Every frame can be posed in any order.

    import human, waiting
    P = human.build('him', 'pax_m'); human.tune_poles(P); human.add_phone(P, 'r')
    w = waiting.stand(P, (x, y), face, 20.0, mood='phone', seed=3, look=dict(bus=(8, 3, 1.4), near=[other_P]))
    w.pose(P, t)                                             # every frame; nothing else needed (eyes and blinks included)
    s = waiting.sit(P, seat_point, face, 20.0, mood='calm', seed=5)          # seat_point as human.sit(): on the cushion
    a, b = waiting.talk(Pa, Pb, (x, y), face, 20.0, seed=1)                  # two people facing each other, 1.05 m apart
    s = waiting.sit(P, seat, face, 20.0, style='window' | 'apart' | 'crossed', bag=obj)      # each sitter their own way; a bag on the lap
    sw = waiting.Sway(20.0, seed=2)                                          # a bus that sways: the same sw for everybody (each answers in their own size and time)
    waiting.stand(P, xy, face, 20.0, sway=sw, rail=('l', (x, y, z)));  waiting.sit(P, seat, face, 20.0, sway=sw)

mood: 'calm' (arms hang, now and then hands together or a hand at the trouser pocket), 'watch' (calm, but looks for the
bus most of the time), 'bored' (shifts more often, looks round more, arms folded now and then), 'phone' (reads a phone
in one hand: human.add_phone first; neck about 37 deg, phone 32-35 cm from the eyes, looks up now and then), 'cold' (arms
folded, hands together or at the pockets, shoulders up, shifts every 5-9 s), 'fidget' (a child who holds still badly: a
new stance every 2-5 s, the head goes everywhere). Two people talking: talk().
look: {'bus': point the bus comes from, 'near': [waiting figures or points], 'ahead': point, 'window': point}; all optional.
Other arguments of stand(): arms='clasp' | 'pocket' | 'fold' (the hold to start in), first='still_a' ... (the stretch to
start with, see STAND), rail=(side, point) + sway=Sway (holding on in a bus).
An arm that only hangs is act.free_arm (bent 28-45 deg, drifting, small acts of its own, answering the other hand); the
trunk settles into another carriage every few seconds (live_trunk).
What it is made of: compose() (the stretches and the steps between them; the hips stay within about 12 cm of the mark),
tone() (the acting taken out of the trunk), breathe(), looks() + Look (eyes and head; blinks come from face.life: about
17 a minute, fewer while reading), arm_plan() + hold_clasp / hold_pocket / hold_fold / hold_phone, Sway.
Small things (23 Dec 2026): every stander does one small visible thing inside the first 5.5 s and then every 5-12 s, each
at their own moment (w.acts): small_acts() + shift_weight() (the hips over one foot, the other hip drops, that knee
relaxes; a half step), hold_sleeve / hold_chin (a cuff pulled straight, a quick scratch behind the ear). A reader: PHONE_AT (the
phone low in front of the chest's middle line), PHONE_NECK (the head bows 30 deg, the eyes do the rest), _unhunch (back
straight). talk(): talk_plan() gives turns; the talker's hand (hold_talk) lands on beats, the listener nods and shifts.
Sitters do the same (seat_acts, _sit_acts). A shot can be directed instead of drawn: acts=[...] in stand() / sit(),
look={'keys': [...]}, Sway(events=[...]). _quiet() stands a waiting body upright and takes the actor's swaying out.
Takes are stored cut short in motions/takes/wait_*.npz (CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu).
"""
import math, zlib
import numpy as np
import act
from act import qmul, qinv, qrot, qyaw, qaxis, qnlerp, qfix, ss, smooth, FPS, SIDES, _n

# name: (take, from s, to s, own arms are calm, weight)        standing stretches; the feet stay within a few cm
STAND = {
    'still_a': ('wait_113_21', 0.0, 9.0, True, 1.0),
    'still_b': ('wait_111_28a', 0.0, 4.1, False, 0.7),
    'still_c': ('wait_111_28b', 0.0, 9.4, False, 1.0),
    'strong_a': ('wait_137_41a', 0.0, 14.3, False, 1.0),
    'strong_b': ('wait_137_41b', 0.0, 4.7, False, 0.5),
    'strong_c': ('wait_137_41c', 0.0, 8.4, False, 0.8),
    'bus_a': ('wait_40_10a', 0.0, 5.8, False, 0.7),
    'bus_b': ('wait_40_10b', 0.0, 3.6, False, 0.5),
    'bus_c': ('wait_40_11', 0.0, 4.1, False, 0.6),
}
ARMS = 'wait_113_21'                 # calm hanging arms for stretches whose own arms act (hands on hips, a watch)
SOURCES = {'wait_113_21': ('113_21', 2.4, 11.4), 'wait_111_28a': ('111_28', 0.0, 4.1), 'wait_111_28b': ('111_28', 6.5, 15.9),
           'wait_137_41a': ('137_41', 2.8, 17.1), 'wait_137_41b': ('137_41', 19.3, 24.0), 'wait_137_41c': ('137_41', 34.5, 42.9),
           'wait_40_10a': ('40_10', 0.0, 5.8), 'wait_40_10b': ('40_10', 39.8, 43.4), 'wait_40_11': ('40_11', 1.4, 5.5),
           'wait_18_08': ('18_08', 2.4, 17.4), 'wait_19_08': ('19_08', 2.4, 17.4), 'wait_114_05': ('114_05', 0.0, 13.6)}

def store():
    """cut the takes this module uses out of the full CMU clips (ACT_TAKES) into motions/takes/ (run once)"""
    for k, (src, a, b) in SOURCES.items(): act.save(act.load(src).cut(a, b), k); print('saved', k)

def _seed_of(P, seed):
    return (zlib.crc32(P['arm'].name.encode()) if seed is None else int(seed) * 7919 + zlib.crc32(P['char'].encode()) % 1000) & 0x7FFFFFFF

def _pingpong(n, length, start=0, rev=False, ease=0.6):
    """(float) frame numbers that run to and fro over 0..n-1 for `length` frames: a calm stretch played on, then back.
    The turn is eased over `ease` seconds, so nothing bounces where the play direction changes."""
    if n < 3: return np.zeros(length)
    per = 2 * (n - 1); pad = int(2 * ease * FPS); j = (np.arange(-pad, length + pad) + start) % per
    v = smooth(np.where(j < n - 1, 1.0, -1.0)[:, None], ease * FPS / 3.0)[:, 0]
    tri = lambda x: x if x < n else per - x
    i = tri(int(j[0])) + np.cumsum(v) - v[0]; i = i[pad:pad + length]
    lo, hi = i.min(), i.max()                                                  # the eased turns stop a little short of the ends
    if lo < 0 or hi > n - 1: i = (i - lo) * min(1.0, (n - 1) / max(hi - lo, 1e-6)) + max(0.0, min(lo, n - 1 - (hi - lo)))
    i = np.clip(i, 0, n - 1)
    return (n - 1 - i) if rev else i

def _centre(m):
    """the stretch moved so its mean place is the origin and its usual heading is +x"""
    h = float(np.median(m.heading())); p = m.pos['pelvis'][:, :2].mean(0)
    return m._turn(-h, p, -p)

def _ball(m, s, G, i0, i1):
    b = m.pos['ank_' + s][i0:i1] + qrot(m.q['foot_' + s][i0:i1], G.ball[s] / G.leg)
    return b.mean(0), float(np.median(np.unwrap(act.yaw_of(m.q['foot_' + s][i0:i1]))))

def _join(a, b, G, rng, lift=0.034, quick=1.0):
    """a, then b (both centred on the mark). Feet that stand elsewhere in b get there by a small real step: weight onto
    the other foot, lift, put down. b is first moved up to 4.5 cm so that as few feet as possible have to move."""
    L = G.leg; w0 = int(0.5 * FPS)
    A = {s: _ball(a, s, G, a.n - w0, a.n) for s in SIDES}; B = {s: _ball(b, s, G, 0, w0) for s in SIDES}
    def need(off):
        return [s for s in SIDES if np.linalg.norm((A[s][0] - B[s][0])[:2] - off) > 0.022 / L or abs(A[s][1] - B[s][1]) > math.radians(6.5)]
    cands = [np.zeros(2)] + [(A[s][0] - B[s][0])[:2] for s in SIDES if np.linalg.norm((A[s][0] - B[s][0])[:2]) < 0.045 / L]
    off = min(cands, key=lambda o: (len(need(o)), float(np.linalg.norm(o)))); st = need(off)
    b = b._turn(0.0, (0, 0), off)
    # the foot that carries less weight goes first
    pa = a.pos['pelvis'][-1, :2]; st.sort(key=lambda s: -float(np.linalg.norm(a.pos['ank_' + s][-1, :2] - pa)))
    W = int(FPS * (0.9 + 0.55 * len(st)) / quick); W = min(W, a.n - 2, b.n - 2); k = ss(np.linspace(0, 1, W)); na = a.n
    pa_ = {c: v[na - W:] for c, v in a.pos.items()}; pb_ = {c: v[:W] for c, v in b.pos.items()}
    mid_p = {c: pa_[c] * (1 - k)[:, None] + pb_[c] * k[:, None] for c in pa_}
    mid_q = {c: qnlerp(a.q[c][na - W:], b.q[c][:W], k) for c in a.q}
    mid_d = {c: _n(a.d[c][na - W:] * (1 - k)[:, None] + b.d[c][:W] * k[:, None]) for c in a.d}
    mid_c = {s: np.ones((W, 2)) for s in SIDES}
    win = [(0.30, 0.78)] if len(st) == 1 else [(0.10, 0.47), (0.53, 0.90)]
    for s, (u0, u1) in zip(st, win):
        f0, f1 = int(u0 * W), int(u1 * W); w = np.zeros(W); w[f0:f1] = ss(np.linspace(0, 1, f1 - f0)); w[f1:] = 1.0
        d = float(np.linalg.norm(B[s][0][:2] + off - A[s][0][:2])) * L
        p = pa_['ank_' + s] * (1 - w)[:, None] + pb_['ank_' + s] * w[:, None]
        p[:, 2] += (lift + 0.12 * d) / L * np.sin(math.pi * w) ** 1.3 * (w > 0) * (w < 1)
        mid_p['ank_' + s] = p
        peel = qaxis((0, 1, 0), math.radians(12.0) * np.sin(math.pi * w) ** 0.6 * (w > 0) * (w < 1))      # the heel leaves first and lands last
        for c in ('foot_' + s, 'ball_' + s): mid_q[c] = qmul(qnlerp(a.q[c][na - W:], b.q[c][:W], w), peel)
        mid_c[s][f0:f1] = 0.0
        # the hips go over the standing foot while this one is in the air
        o = 'r' if s == 'l' else 'l'; c = 0.5 * (f0 + f1); sg = 0.55 * (f1 - f0)
        env = np.exp(-0.5 * ((np.arange(W) - c) / sg) ** 2) * np.sin(math.pi * np.linspace(0, 1, W)) ** 0.5
        tgt = mid_p['ank_' + o][:, :2]; pe = mid_p['pelvis']
        pe[:, :2] += 0.30 * (tgt - pe[:, :2]) * env[:, None]; pe[:, 2] -= 0.006 / L * env
    cat = lambda x, mid, y: np.concatenate([x[:na - W], mid, y[W:]])
    m = act.Motion({c: cat(a.pos[c], mid_p[c], b.pos[c]) for c in a.pos}, {c: qfix(cat(a.q[c], mid_q[c], b.q[c])) for c in a.q},
                   {c: cat(a.d[c], mid_d[c], b.d[c]) for c in a.d}, {c: cat(a.con[c], mid_c[c], b.con[c]) for c in a.con}, 'wait')
    m.steps = getattr(a, 'steps', []) + [((na - W + int(u0 * W)) / FPS, s) for s, (u0, u1) in zip(st, win)]
    m.joins = getattr(a, 'joins', []) + [(na - W) / FPS]
    return m

MOODS = {          # piece length (s), how much of the capture's own head is kept, step quickness, extra
    'calm':   dict(piece=(9.0, 20.0), head=0.35, quick=1.0),
    'phone':  dict(piece=(10.0, 22.0), head=0.25, quick=1.0),
    'bored':  dict(piece=(6.0, 12.0), head=0.5, quick=1.0),
    'cold':   dict(piece=(5.0, 9.0), head=0.3, quick=1.25),
    'fidget': dict(piece=(2.5, 5.0), head=0.6, quick=1.15),
    'talk':   dict(piece=(9.0, 20.0), head=0.6, quick=1.0),
    'ride':   dict(piece=(9.0, 20.0), head=0.3, quick=1.0),
    'watch':  dict(piece=(8.0, 16.0), head=0.35, quick=1.0),
}

def _vlimit(q, deg):
    """rotations (n,4) held to deg, soft over the last quarter (act._limit for a whole track)"""
    q = q * np.where(q[:, :1] < 0, -1.0, 1.0); a = 2 * np.arccos(np.clip(q[:, 0], -1, 1)); mx = math.radians(deg); s = 0.75 * mx
    b = np.where(a <= s, a, s + (mx - s) * np.tanh((a - s) / (mx - s))); v = _n(q[:, 1:])
    return np.concatenate([np.cos(b / 2)[:, None], np.sin(b / 2)[:, None] * v], 1)

def tone(m, deg=8.0):
    """the acting taken out of a wait: hips and back stay within deg of upright-and-facing (a bow to look down the road
    becomes a slight lean); the arms' and head's own moves are dealt with elsewhere"""
    m = m.copy(); hz = qyaw(m.heading())
    for b, k in (('pelvis', 0.7), ('spine_01', 0.8), ('spine_02', 0.9), ('spine_03', 1.0)):
        m.q[b] = qfix(qmul(hz, _vlimit(qmul(qinv(hz), m.q[b]), deg * k)))
    return m

def _calm_arms(m, rng):
    """hanging arms of the calm take, to and fro, on a stretch whose own arms act"""
    o = act.load(ARMS); o = _centre(o).resample(_pingpong(o.n, m.n, int(rng.integers(0, o.n))))
    for s in SIDES: o.d['lowerarm_' + s] = _n(0.62 * o.d['lowerarm_' + s] + 0.38 * o.d['upperarm_' + s])      # that actor carried the forearms a little raised
    return m.overlay(o, 'arms', 1.0)

def _straight(m, G, soft=0.004, pc=50):
    """the hips of a standing stretch put at the height where THIS figure's straighter leg is just straight (actors'
    hips sit at different heights over their legs: 2-5 % too low gives our figure bent knees, worst on a child)"""
    L = G.leg; dz = act.ankle_lift(m, G); need = None
    for s in SIDES: m.pos['ank_' + s][:, 2] += dz[s] / L               # every actor's ankle sits at its own height: all stretches onto ours, or the next one floats or sinks
    m.pos['pelvis'][:, 2] += 0.5 * (dz['l'] + dz['r']) / L; pel = m.pos['pelvis'] * L
    for s in SIDES:
        v = pel + qrot(m.q['pelvis'], G.hipoff[s]) - m.pos['ank_' + s] * L; lim = 0.997 * (G.thigh[s] + G.calf[s])
        hor = np.minimum(np.linalg.norm(v[:, :2], axis=1), lim * 0.999); nd = v[:, 2] - np.sqrt(lim * lim - hor * hor); need = nd if need is None else np.maximum(need, nd)
    m.pos['pelvis'][:, 2] += float(np.clip(-np.percentile(need, pc) - soft, -0.03, 0.09)) / L
    return m

def _quiet(m, G, twist=0.35, rock=0.45, side=0.4, sigma=22.0, back=1.0):
    """a waiting body that rests: the actor's turning of the trunk to and fro (35 deg in two seconds) is kept to `twist`,
    its quick rocking of the trunk to `rock` (the slow part stays), its slow swaying from foot to foot to `side` (the real
    weight shifts are put in on purpose: shift_weight), and the hips stand over the feet: at most 2.5 cm in
    front of the ankles, the back no further back than `back` degrees forward. The feet are not touched."""
    keep = {k: getattr(m, k, []) for k in ('steps', 'joins', 'pieces')}; L = G.leg; m = m.copy()
    up = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r'] + ['%s_%s' % (a, s) for a in ('upperarm', 'lowerarm', 'hand', 'palm') for s in SIDES]
    fy = 0.5 * sum(np.unwrap(act.yaw_of(m.q['foot_' + s])) for s in SIDES); h = m.heading(); mid = smooth(fy[:, None], 30.0)[:, 0]; mid = mid - np.median(mid) + np.median(h)
    m = m.add_turn(up, (0, 0, 1), np.degrees(-(1.0 - twist) * (h - mid)))
    for b in ('pelvis', 'spine_01', 'spine_02', 'spine_03'):
        q = m.q[b]; sl = _n(smooth(q, sigma)); m.q[b] = qfix(qnlerp(sl, q, np.full(m.n, rock)))
    x = m.pos['pelvis'][:, 0] - 0.5 * (m.pos['ank_l'][:, 0] + m.pos['ank_r'][:, 0]); sx = smooth(x[:, None], 40.0)[:, 0]
    m.pos['pelvis'][:, 0] += np.minimum(sx, 0.025 / L) + 0.35 * (x - sx) - x
    air = smooth(np.maximum(m.con['l'].min(1) < 1, m.con['r'].min(1) < 1).astype(float)[:, None], 14.0)[:, 0]; air = np.clip(2.5 * air, 0, 1)      # (a step needs its weight shift: there it stays)
    y = m.pos['pelvis'][:, 1] - 0.5 * (m.pos['ank_l'][:, 1] + m.pos['ank_r'][:, 1]); cut = (1.0 - side) * (1.0 - air) * y; m.pos['pelvis'][:, 1] -= cut
    for b, dg in (('pelvis', 60.0), ('spine_01', 85.0), ('spine_02', 70.0)): m = m.add_turn([b], (1, 0, 0), -np.clip(cut, -0.09, 0.09) * dg)       # what act.stand() tilted for that sway goes with it
    v = qrot(qmul(qinv(qyaw(m.heading())), m.q['spine_03']), np.array([0.0, 0, 1.0])); lean = smooth(np.degrees(np.arctan2(v[:, 0], v[:, 2]))[:, None], 40.0)[:, 0]
    m = m.add_turn('chest', (0, 1, 0), np.maximum(back - lean, 0.0)); m = _straight(m, G)
    for k, v_ in keep.items(): setattr(m, k, v_)
    return m

def live_trunk(m, seed, L, amount=1.0, env=None):
    """a standing trunk that lives: every 2-4.5 s it settles into another carriage (a little taller, a little sunk or bowed
    forward, a little to a side, a little turned; sd about 2-3 deg), eased over 1-2 s and bent from the hips up, never a
    plank over the ankles: the hips go back as the chest comes forward, the pelvis takes a fifth. The head keeps its place
    in space (it looks at something), the arms hang. env = (n,) 0..1: where it applies (a walk that stops: 0 while it walks)."""
    rng = np.random.default_rng(seed + 97); n = m.n; tt = np.arange(n) / FPS; v = np.zeros((n, 3)); cur = np.zeros(3); t = rng.uniform(-1.5, 0.8); side = float(rng.choice([-1.0, 1.0])); up = bool(rng.integers(0, 2))
    keep = {k: getattr(m, k, []) for k in ('steps', 'joins', 'pieces')}
    while t < tt[-1]:
        new = np.array([rng.uniform(-3.2, -0.8) if up else rng.uniform(2.2, 5.2), side * rng.uniform(0.3, 2.2), rng.uniform(-3.0, 3.0)]) * amount
        d = rng.uniform(1.0, 1.9); v += (new - cur) * _ease_at(tt, t, d)[:, None]; cur = new; up = not up if rng.random() < 0.8 else up; side = -side if rng.random() < 0.6 else side; t += d + rng.uniform(0.8, 2.8)
    if n and tt[-1] > 0: v -= np.median(v, 0) * np.array([0.5, 1.0, 1.0])
    f, w = rng.uniform(0.10, 0.22, 3), rng.uniform(0, 6.28, 3); v += 0.45 * amount * np.sin(2 * math.pi * f * tt[:, None] + w)
    if env is not None: v = v * np.asarray(env)[:, None]
    for i, ax in enumerate(((0, 1, 0), (1, 0, 0), (0, 0, 1))):
        for b, k in (('pelvis', 0.2), ('spine_01', 0.45), ('spine_02', 0.75), ('spine_03', 1.0), ('clavicle_l', 1.0), ('clavicle_r', 1.0), ('neck_01', 0.5)): m = m.add_turn([b], ax, k * v[:, i])
    h = m.heading(); x = -0.0035 / L * v[:, 0]
    m.pos['pelvis'][:, 0] += x * np.cos(h); m.pos['pelvis'][:, 1] += x * np.sin(h)
    for k, a in keep.items(): setattr(m, k, a)
    return m

STANCE = 0.235     # metres between the ankles at most
def compose(G, seconds, seed, mood='calm', pool=None, first=None):
    """a standing Motion of `seconds` at the origin, facing +x: calm stretches in a seeded order with steps between"""
    rng = np.random.default_rng(seed); md = MOODS[mood]; pool = pool or STAND; names = list(pool)
    wts = np.array([pool[k][4] for k in names]); total = int(seconds * FPS) + 2; m = None; last = []; mir0 = bool(rng.integers(0, 2))
    while m is None or m.n < total + FPS:
        ok = [i for i, k in enumerate(names) if k not in last[-2:]] or list(range(len(names)))
        k = first if (m is None and first) else names[int(rng.choice(ok, p=wts[ok] / wts[ok].sum()))]; last.append(k)
        take, a, b, own, _ = pool[k]; src = act.load(take).cut(a, b)
        if bool(rng.integers(0, 2)) ^ mir0: src = src.mirror()
        ln = int(min(rng.uniform(*md['piece']), 2.2 * src.seconds) * FPS)
        if m is None: ln = max(ln, int(3.0 * FPS))
        pc = src.resample(_pingpong(src.n, ln, int(rng.integers(0, src.n)), bool(rng.integers(0, 2))))
        if not own: pc = _calm_arms(pc, rng)
        pc = _centre(tone(pc)); wd = float(np.median(pc.pos['ank_l'][:, 1] - pc.pos['ank_r'][:, 1])) * G.leg
        if abs(wd) > STANCE:                                                  # an actor's wide stance (35 cm and more between the ankles) brought in: people in a queue stand narrower
            for s_, sg_ in (('l', 1.0), ('r', -1.0)): pc.pos['ank_' + s_][:, 1] -= sg_ * math.copysign(0.5 * (abs(wd) - STANCE), wd) / G.leg
        pc = _straight(pc, G)
        ex = float(np.linalg.norm(pc.pos['pelvis'][:, :2], axis=1).max()) * G.leg                       # the hips stay within 10 cm of the mark (the feet don't move)
        if ex > 0.10: pc.pos['pelvis'][:, :2] *= 0.10 / ex
        t_in = 0.0 if m is None else m.seconds; pcs = (getattr(m, 'pieces', []) if m is not None else []) + [(round(t_in, 1), k)]
        m = pc if m is None else _join(m, pc, G, rng, quick=md['quick']); m.pieces = pcs
    m = _quiet(m, G, *((0.7, 0.8, 0.8) if mood == 'fidget' else (0.35, 0.45, 0.4)))
    st, jn, pcs = getattr(m, 'steps', []), getattr(m, 'joins', []), m.pieces; m = m.cut(0.0, seconds + 0.5); m.steps = st; m.joins = jn; m.pieces = pcs
    # the capture's head (looking up, tipped to a shoulder: acting) is mostly given back to the chest; the looks come later
    m.q['head'] = qfix(qnlerp(m.q['spine_03'], m.q['head'], np.full(m.n, md['head'])))
    return m

def breathe(m, seed, rate=0.25, deg=0.7):
    """breathing on top of the capture: the chest tips back and the shoulders rise as the air goes in (in 42 %, out 58 %)"""
    rng = np.random.default_rng(seed + 5); t = np.arange(m.n) / FPS; ph = np.cumsum(np.full(m.n, rate / FPS) * (1 + 0.12 * np.sin(t * 0.21 + rng.uniform(0, 6))))
    u = (ph + rng.uniform(0, 1)) % 1.0; v = np.where(u < 0.42, 0.5 - 0.5 * np.cos(math.pi * u / 0.42), 0.5 + 0.5 * np.cos(math.pi * (u - 0.42) / 0.58))
    m = m.add_turn(['spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r'], (0, 1, 0), -deg * (v - 0.4))
    for s, sg in (('l', 1.0), ('r', -1.0)): m = m.add_turn(['clavicle_' + s], (1, 0, 0), sg * 1.3 * deg * (v - 0.4))
    return m

# ---------------------------------------------------------------- where they look
class Look:
    """keys [(second, target, head share)]: target = world point, f(t) -> point, or None (as the body carries the head).
    The eyes jump; the head follows by its share of the angle (small looks: eyes only), slower for a bigger turn."""
    def __init__(self, keys, reading=None, max_down=None, space=None): self.keys = sorted(keys, key=lambda k: k[0]); self.reading = reading or (lambda t: False); self.max_down = max_down; self.space = space      # max_down: deg the head itself bows (the eyes do the rest)
    def _pt(self, tg, t): return tg(t) if callable(tg) else tg
    def key(self, t):
        c = [k for k in self.keys if k[0] <= t]; return c[-1] if c else (0.0, None, 0.0)
    def pose(self, P, t, nod=0.0, tip=0.0):
        import bpy, face, human
        from mathutils import Matrix, Vector, Quaternion
        M = P['_M']; M0 = P['M0']; pb = P['arm'].pose.bones; W = human._body_mw(P); iW = W.inverted()
        base = (M['head'] @ M0['head'].inverted()).to_quaternion(); eye0 = human.eye(P)
        l_ = base @ Vector((0, 1, 0)); rl = math.asin(max(-1.0, min(1.0, l_.z))); f_ = base @ Vector((1, 0, 0))          # people hold the eyes level: of the body's tilt the head keeps 40 %, 6 deg at most
        base = Quaternion(f_, 0.105 * math.tanh(0.4 * rl / 0.105) - rl) @ base
        def want(tg, share):
            if tg is None: return base
            v = (iW @ act.to_world(P, tg, t, self.space)) - eye0; f = base @ Vector((1, 0, 0))
            y0, p0 = math.atan2(f.y, f.x), math.atan2(f.z, math.hypot(f.x, f.y)); y1, p1 = math.atan2(v.y, v.x), math.atan2(v.z, math.hypot(v.x, v.y))
            dy = (y1 - y0 + math.pi) % (2 * math.pi) - math.pi; dp = p1 - p0
            part = lambda d: math.copysign(max(0.0, abs(d) - math.radians(4)) * share, d)
            dy = max(-1.2, min(1.2, part(dy))); dp = max(-0.9, min(0.6, part(dp)))
            if self.max_down is not None: dp = min(0.0, max(dp, -math.radians(self.max_down) - p0)) if dp < 0 else dp
            q = Quaternion((0, 0, 1), dy) @ base; r = q @ Vector((0, 1, 0)); return Quaternion(r, -dp) @ q
        past = ([self.keys[0]] + [k for k in self.keys[1:] if k[0] <= t - 0.1])[-5:] if self.keys else []     # the first key is how they stand at the start
        cur = want(past[0][1], past[0][2]) if past else base
        for t0, tg, sh in past[1:]:
            b = want(tg, sh); a = math.degrees(cur.rotation_difference(b).angle); T = 0.35 + a / 110.0
            cur = cur.slerp(b, float(ss((t - t0 - 0.1) / T)))
        if nod: cur = Quaternion(cur @ Vector((0, 1, 0)), nod) @ cur
        if tip: cur = Quaternion(cur @ Vector((1, 0, 0)), -tip) @ cur                    # the head tips to the left (+) or right shoulder (rad)
        qc = (M['spine_03'] @ M0['spine_03'].inverted()).to_quaternion()
        rel = act._limit(np.array(qc.inverted() @ cur), 74.0); pn = 'spine_03'; prev = M['spine_03']
        for b, share in (('neck_01', 0.45), ('head', 1.0)):
            hd = (prev @ M0[pn].inverted() @ M0[b]).translation; r = (qc @ Quaternion(act._pow(rel, share))).to_matrix() @ M0[b].to_3x3()
            m = Matrix.Translation(hd) @ r.to_4x4(); pb[b].rotation_mode = 'QUATERNION'
            pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m; M[b] = m; prev = m; pn = b
        bpy.context.view_layer.update()
        t0, tg, sh = self.key(t); e = act.to_world(P, tg, t, self.space) if tg is not None else None
        if e is None: e = W @ (human.eye(P) + (base @ Vector((4, 0, -0.3))))
        face.life(P, t, look_at=Vector(e), reading=bool(self.reading(t)), blinks=[k[0] + 0.04 for k in self.keys if k[2] >= 0.5 and 0.3 < k[0] <= t][-2:])

def _head_of(Q):
    """a figure -> f(t): the world point between its eyes. For a waiting person it is worked out from their own motion
    at second t (so nothing depends on who was posed first); for anybody else it is where they are now: pose them first."""
    import human
    from mathutils import Vector
    def f(t):
        w = Q.get('_wait')
        if w is None: return tuple(human.eye_world(Q))
        pf = w.perf; x = min(max(t * FPS, 0.0), pf.n - 1.0); i = int(x); j = min(i + 1, pf.n - 1); p = pf.pel[i] * (1 - (x - i)) + pf.pel[j] * (x - i)
        r = Q['rest']; hip = 0.5 * (r['thigh_l'].z + r['thigh_r'].z)
        v = (p[0] + w.base[0], p[1] + w.base[1], p[2] + w.base[2] - hip + r['head'].z + 0.07); o = Q['root'].parent
        return v if o is None else tuple(o.matrix_world @ Vector(v))                       # (a function's answer is a world point: act.to_world)
    return f

WEIGHTS = {  # mood: {target: (weight, shortest s, longest s, head share)}
    'calm':   dict(ahead=(3.0, 1.5, 5.0, 0.25), bus=(2.2, 1.5, 4.5, 0.75), near=(1.0, 0.8, 2.0, 0.55), floor=(1.5, 1.2, 3.5, 0.6), side=(1.0, 1.0, 3.0, 0.6)),
    'bored':  dict(ahead=(2.0, 1.0, 3.5, 0.3), bus=(3.0, 1.2, 4.0, 0.8), near=(1.3, 0.8, 2.0, 0.6), floor=(2.0, 1.2, 4.0, 0.65), side=(2.0, 1.0, 3.0, 0.7), up=(0.7, 0.8, 1.8, 0.6)),
    'cold':   dict(ahead=(2.0, 1.5, 4.0, 0.25), bus=(3.5, 1.5, 4.5, 0.75), near=(0.6, 0.8, 1.6, 0.5), floor=(2.5, 1.5, 4.0, 0.6), side=(0.8, 1.0, 2.5, 0.6)),
    'fidget': dict(ahead=(1.5, 0.6, 1.8, 0.4), bus=(2.0, 0.7, 2.0, 0.85), near=(2.5, 0.6, 1.8, 0.75), floor=(2.0, 0.6, 2.0, 0.7), side=(2.5, 0.6, 1.8, 0.85), up=(1.5, 0.6, 1.5, 0.7)),
    'phone':  dict(phone=(1.0, 5.0, 14.0, 0.5), bus=(0.6, 1.0, 2.6, 0.7), ahead=(0.4, 0.8, 2.0, 0.6), near=(0.2, 0.7, 1.5, 0.5)),
    'watch':  dict(ahead=(1.5, 1.0, 3.0, 0.25), bus=(6.0, 2.0, 6.0, 0.85), near=(0.6, 0.8, 1.6, 0.5), floor=(1.0, 1.0, 2.5, 0.6), side=(1.0, 1.0, 2.0, 0.6)),
    'talk':   dict(near=(6.0, 1.5, 5.0, 0.8), side=(1.0, 0.5, 1.4, 0.35), floor=(1.0, 0.5, 1.4, 0.4), bus=(0.5, 0.8, 1.8, 0.6)),
    'ride':   dict(ahead=(3.0, 2.0, 6.0, 0.25), window=(3.0, 2.0, 7.0, 0.7), near=(0.5, 0.8, 1.6, 0.5), floor=(2.0, 1.5, 4.0, 0.6)),
    'window': dict(window=(7.0, 3.0, 9.0, 0.85), ahead=(1.0, 1.0, 2.5, 0.3), floor=(0.6, 1.0, 2.0, 0.5), near=(0.4, 0.7, 1.4, 0.5)),
}

def looks(P, xy, face, seconds, seed, mood='calm', look=None, eye_z=None, floor=0.0):
    """a seeded row of looks for a waiting person: [(second, target, head share)] for Look"""
    rng = np.random.default_rng(seed + 11); look = dict(look or {}); W = dict(WEIGHTS.get(mood, WEIGHTS['calm']))
    ez = eye_z if eye_z is not None else 1.72 * P['leg'] / 0.9 * 0.93 + floor; c, s = math.cos(face), math.sin(face)
    def rel(fwd, left, z): return (xy[0] + c * fwd - s * left, xy[1] + s * fwd + c * left, z)
    near = [(_head_of(n) if isinstance(n, dict) else tuple(n)) for n in look.get('near', [])]
    if 'bus' not in look: W.pop('bus', None)
    if 'window' not in look: W.pop('window', None)
    if not near: W.pop('near', None)
    if 'phone' in W and P.get('ph') is None: W.pop('phone')
    keys = []; t = -rng.uniform(0.0, 2.0); prev = None; names = list(W)
    while t < seconds + 1:
        ok = [n for n in names if n != prev or n == 'ahead'] or names; w = np.array([W[n][0] for n in ok])
        n = ok[int(rng.choice(len(ok), p=w / w.sum()))]
        if mood == 'phone' and prev != 'phone' and 'phone' in W: n = 'phone'
        _, lo, hi, sh = W[n]; prev = n
        if n == 'ahead': tg = look.get('ahead') if ('ahead' in look and rng.random() < 0.5) else rel(6.0, rng.uniform(-1.6, 1.6), ez + rng.uniform(-0.9, 0.15))
        elif n == 'bus': b = look['bus']; tg = (b[0] + rng.uniform(-0.6, 0.6), b[1] + rng.uniform(-0.6, 0.6), b[2])
        elif n == 'window': b = look['window']; tg = (b[0] + rng.uniform(-1.5, 1.5), b[1], b[2] + rng.uniform(-0.3, 0.2))
        elif n == 'near': tg = near[0 if rng.random() < 0.5 else int(rng.integers(0, len(near)))]      # the first one named is looked at most
        elif n == 'floor': tg = rel(rng.uniform(1.2, 2.6), rng.uniform(-0.5, 0.5), floor)
        elif n == 'side': tg = rel(rng.uniform(1.5, 4.0), rng.choice([-1, 1]) * rng.uniform(2.5, 5.0), ez + rng.uniform(-0.5, 0.1))
        elif n == 'up': tg = rel(4.0, rng.uniform(-1.5, 1.5), ez + rng.uniform(0.8, 1.8))
        elif n == 'phone': ph = P['ph']; tg = (lambda t_, o=ph: tuple(o.matrix_world.translation))
        keys.append((max(t, 0.0), tg, sh * (rng.uniform(0.85, 1.1) if n != 'phone' else 1.0), n)); t += rng.uniform(lo, hi)
    if look.get('keys'):                                                    # directed: [(second, what, head share or None)]
        def tg_(n):
            if not isinstance(n, str): return n
            if n == 'near': return near[0]
            if n == 'phone': return lambda t_, o=P['ph']: tuple(o.matrix_world.translation)
            return {'ahead': lambda: look.get('ahead') or rel(6.0, 0.3, ez - 0.25), 'bus': lambda: tuple(look['bus']), 'window': lambda: tuple(look['window']), 'floor': lambda: rel(1.7, 0.15, floor),
                    'lap': lambda: rel(0.42, 0.0, ez - 0.62), 'left': lambda: rel(3.0, 3.0, ez - 0.2), 'right': lambda: rel(3.0, -3.0, ez - 0.2)}[n]()
        dflt = dict(phone=0.5, ahead=0.4, near=0.6, floor=0.6, lap=0.6)
        return sorted([(max(float(k[0]), 0.0), tg_(k[1]), (k[2] if len(k) > 2 and k[2] is not None else dflt.get(k[1] if isinstance(k[1], str) else '', 0.75)), k[1] if isinstance(k[1], str) else 'point') for k in look['keys']], key=lambda k: k[0])
    first = [k for k in keys if k[0] <= 0.0][-1:]; return first + [k for k in keys if k[0] > 0.0]

# ---------------------------------------------------------------- arms: holds on top of the captured arm
def _M(P, b): return P['_M'][b]

def _drift(P, salt, amp=0.005):
    """a held hand is never fixed to the body: a slow seeded wander (metres, body space) for this second"""
    from mathutils import Vector
    t = P.get('t') or 0.0; r = np.random.default_rng(zlib.crc32(P['arm'].name.encode()) + salt); f = r.uniform(0.11, 0.33, (3, 2)); ph = r.uniform(0, 6.28, (3, 2))
    return Vector([float(amp * 0.5 * (math.sin(6.283 * f[i, 0] * t + ph[i, 0]) + math.sin(6.283 * f[i, 1] * t + ph[i, 1]))) for i in range(3)])

def hold_pocket(P, side):
    """thumb hooked in the trouser pocket: the hand lies on the front of the hip, fingers down"""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9
    th, kn = _M(P, 'thigh_' + side).translation, _M(P, 'calf_' + side).translation; ax = (kn - th).normalized()
    out = Vector((0.55, sg * 0.83, 0.0)); out = (out - ax * out.dot(ax)).normalized()
    pt = th + ax * (0.030 * k + _drift(P, 7 if side == 'l' else 8, 0.014).x) + out * (0.098 * k + P.get('pocket_out', 0.0))       # P['pocket_out'] = metres more for a thick coat
    W = human._body_mw(P)
    human.hand_on(P, side, W @ pt, W.to_3x3() @ out, along=W.to_3x3() @ (ax + Vector((0.25, 0, 0))), k=1.0)
    human.relax(P, side, 0.7)

def hold_clasp(P, side, low=-0.075):
    """hands together in front of the body, below the navel: the left hand lies in the right (call for both sides).
    low = metres lower (0.0 = wrists at the hip joints, arms nearly straight: a guard's stance)"""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9
    pe = _M(P, 'pelvis'); c = 0.5 * (_M(P, 'thigh_l').translation + _M(P, 'thigh_r').translation)
    fw = (_M(P, 'spine_01') @ P['M0']['spine_01'].inverted()).to_3x3() @ Vector((1, 0, 0))
    lf = (_M(P, 'spine_01') @ P['M0']['spine_01'].inverted()).to_3x3() @ Vector((0, 1, 0))
    fr = P.setdefault('_clasp_x', {})                                              # how far the clothes stand out there (read once, rest pose)
    if 'x' not in fr:
        r = P['rest']; c0 = 0.5 * (r['thigh_l'] + r['thigh_r']); hs = [human._chest_hit(P, yy * k, c0.z + zz * k) for yy in (-0.06, 0.0, 0.06) for zz in (0.035, 0.035 - low, -0.03 - low)]
        fr['x'] = max([h.x - c0.x for h in hs if h is not None] or [0.12 * k])
    front = fr['x'] + (0.030 if side == 'r' else 0.052) * k                        # the right hand against the body, the left over it
    wr = c + fw * front + lf * sg * 0.062 * k + Vector((0, 0, (0.045 if side == 'l' else 0.03) - low)) * k
    d = _drift(P, 1, 0.007); wr = wr + Vector((0.15 * d.x, d.y, d.z)) + (_drift(P, 2 if side == 'l' else 3, 0.002))        # both hands wander together, each a little by itself
    y = (fw * 0.10 - lf * sg * 0.80 + Vector((0, 0, -0.58))).normalized()         # fingers across and down
    r3 = human._frame(y, -fw + Vector((0, 0, 0.15)))                              # palm to the body
    sh = human._torso(P, P['rest']['upperarm_' + side])
    human._arm_to(P, side, wr, r3, Vector((-0.30, sg * 0.75, sh.z - 0.42)))
    human.relax(P, side, 0.85 if side == 'r' else 1.0)

def hold_fold(P, side):
    """arms folded: the right forearm lies on the left one, each hand at the other elbow; the forearms stay in front of
    the chest's cloth (call for both sides)"""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9
    T = _M(P, 'spine_03') @ P['M0']['spine_03'].inverted(); r = P['rest']
    cz = 0.5 * (r['spine_02'].z + r['spine_03'].z) + 0.135 * k; fr = P.setdefault('_fold_x', {})
    if 'x' not in fr:
        hs = [human._chest_hit(P, yy * k, cz + zz * k) for yy in (0.0, 0.10, -0.10) for zz in (-0.03, 0.0, 0.03)]      # under the bust: the cloth the forearms lie against
        fr['x'] = max([h.x for h in hs if h is not None] or [0.12])
    x = fr['x'] + (0.058 if side == 'r' else 0.036) * k                           # wrist centre in front of the cloth
    wr = T @ Vector((x, -sg * 0.045 * k, cz + (0.012 if side == 'r' else -0.022) * k))
    y = T.to_3x3() @ Vector((-0.25, -sg, 0.12 if side == 'r' else 0.0)); z = T.to_3x3() @ Vector((-1.0, 0.0, 0.1))
    r3 = human._frame(y, z); sh = human._torso(P, r['upperarm_' + side]); d = _drift(P, 4, 0.006); wr = wr + Vector((0.0, 0.5 * d.y, d.z)) + _drift(P, 5 if side == 'l' else 6, 0.002)
    human._arm_to(P, side, wr, r3, Vector((0.05, sg * 0.8, sh.z - 0.55)))
    human.relax(P, side, 1.5 if side == 'r' else 1.7)

PHONE_POLE = (-0.05, 0.0, -0.60)   # the elbow pole: back and down from the shoulder, so the elbow hangs by the ribs
PHONE_TURN = -20.0      # degrees the phone is turned in its own plane, top towards the other hand (a hand that comes up from below holds it so)
def hold_phone(P, side, lift=0.45, reach=0.0):
    """the kit's reading hold with ONE grip: the fingers are fitted to the phone once (on the figure's first call, done by
    stand() / sit() on second 0) and kept, so the hold costs no fit per frame and no finger can tip between two answers"""
    import human, grasp, bpy
    from mathutils import Quaternion, Vector
    g = P.setdefault('_wait_grip', {}); pb = P['arm'].pose.bones
    if side not in g:
        al = human.ALIVE; human.ALIVE = 0.0
        try: human.hold_phone(P, lift=lift, reach=reach, side=side, look=False)
        finally: human.ALIVE = al
        bpy.context.view_layer.update()
        import hands
        if hands.WRAP_ON: hands.phone_home(P, side); hands.wrap(P, side, P['ph'], human.PHONE, o=dict(thumb=dict(inset=0.014)))      # all five fingers really round it (as in meet.py)
        g[side] = ({n: pb[n].rotation_quaternion.copy() for n in grasp._bones(side)[1:]}, P['ph'].location.copy(), P['ph'].rotation_euler.copy())
        return
    P.setdefault('_kept', {})[side] = True
    try: human.hold_phone(P, lift=lift, reach=reach, side=side, look=False)
    finally: P['_kept'].pop(side, None)
    # the arm itself by act's steady solver: the kit's wrist search can tip the elbow between two answers as the body sways
    # The elbow hangs by the ribs and the forearm comes up from below (the kit's pole put it out to the side like a wing);
    # the phone may turn up to 28 deg in its own plane, which is how a hand that comes from below holds it.
    T = P['T']; sg = 1.0 if side == 'l' else -1.0; sh = P['rest']['upperarm_' + side]
    w0 = T['hd_' + side].location.copy(); r3 = T['hd_' + side].rotation_euler.to_matrix(); c = w0 + r3 @ human._phone_off(P, side)
    # the phone belongs in front of the reader's own chest and face, wherever the hips point (a sitter turned on the seat
    # had it out over one knee): its centre goes on the chest's middle line, and it turns with the chest
    T3 = P['_M']['spine_03'] @ P['M0']['spine_03'].inverted(); fw = T3.to_3x3() @ Vector((1.0, 0.0, 0.0)); fw.z = 0.0; fw.normalize()
    fw = (fw + Vector((0.7, 0.0, 0.0))).normalized(); e = T3 @ P['rest']['spine_03']           # (the chest's place and most of its turn: a hand does not follow every sway of the chest)
    c1 = Vector((e.x, e.y, c.z)) + fw * (0.30 + 0.17 * reach) + Vector((-fw.y, fw.x, 0.0)) * (sg * 0.03)
    qz = Quaternion((0.0, 0.0, 1.0), math.atan2(fw.y, fw.x)); w0 = c1 + qz @ (w0 - c); r3 = qz.to_matrix() @ r3; c = c1
    ax = (human.eye(P) - c).normalized(); q = Quaternion(ax, math.radians(-sg * PHONE_TURN)); w0 = c + q @ (w0 - c); r3 = q.to_matrix() @ r3
    act.arm_ik(P, side, w0, r3, Vector((PHONE_POLE[0], sh.y + sg * PHONE_POLE[1], sh.z + PHONE_POLE[2])), free=(ax, c, 25.0))
    q, loc, rot = g[side]
    for n, v in q.items(): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = v
    P['ph'].location = loc; P['ph'].rotation_euler = rot; P.setdefault('grasp_placed', set()).add(P['ph'].name)

HOLDS = {'pocket': hold_pocket, 'clasp': hold_clasp, 'fold': hold_fold}
PHONE_NECK = 30.0     # degrees a reader's head bows from level (20-35 in people; the eyes look down the rest of the way)
def _unhunch(m, keep=2.0, hips=0.45):
    """a reader's upper back stays almost straight: the chest's mean forward lean is taken down to `keep` degrees"""
    v = qrot(qmul(qinv(qyaw(m.heading())), m.q['spine_03']), np.array([0.0, 0, 1.0])); lean = float(np.degrees(np.arctan2(v[:, 0], v[:, 2])).mean())
    if lean <= keep: return m
    st = {k: getattr(m, k, []) for k in ('steps', 'joins', 'pieces')}; m = m.add_turn('chest', (0, 1, 0), -(lean - keep))
    m.pos['pelvis'][:, 0] += math.radians(lean - keep) * hips       # (leg lengths) the hips come forward under the straightened back, or they would stand leaning backwards
    for k, x in st.items(): setattr(m, k, x)
    return m

def _plumb(m, L, hips=0.025, back=0.0):
    """a stander whose actor leaned back with the hips pushed forward is stood up: the hips at most `hips` m in front of
    the ankles on average, the chest's mean lean no further back than `back` degrees"""
    m = m.copy(); ax = 0.5 * (m.pos['ank_l'][:, 0] + m.pos['ank_r'][:, 0]); over = float((m.pos['pelvis'][:, 0] - ax).mean()) * L - hips
    if over > 0: m.pos['pelvis'][:, 0] -= over / L
    v = qrot(qmul(qinv(qyaw(m.heading())), m.q['spine_03']), np.array([0.0, 0, 1.0])); lean = float(np.degrees(np.arctan2(v[:, 0], v[:, 2])).mean())
    if lean < back: m = m.add_turn('chest', (0, 1, 0), back - lean)
    return m

PHONE_AT = {'stand': (-0.50, -0.22), 'sit': (-0.55, -0.20)}      # (lift, reach) of the kit's reading hold: low in front of the chest, the elbow by the ribs, the neck bent 20-35 deg
ARM_PLAN = {   # mood: [(what, sides, weight, shortest s, longest s)]; 'hang' = the captured arms
    'calm':   [('hang', '', 3.0, 8, 20), ('clasp', 'lr', 2.0, 10, 25), ('pocket', 'one', 2.0, 10, 25)],
    'bored':  [('hang', '', 2.0, 5, 12), ('clasp', 'lr', 1.5, 8, 16), ('pocket', 'one', 2.0, 8, 18), ('fold', 'lr', 2.0, 10, 20), ('pocket', 'lr', 1.0, 8, 16)],
    'cold':   [('fold', 'lr', 3.0, 12, 25), ('clasp', 'lr', 1.5, 8, 16), ('pocket', 'lr', 1.5, 8, 16)],
    'phone':  [('hang', '', 2.0, 10, 22), ('pocket', 'other', 2.0, 12, 25)],
    'fidget': [('hang', '', 2.0, 2, 5), ('swing', 'one', 3.0, 2.5, 5), ('pocket', 'one', 1.0, 3, 6)],        # 'swing': one arm swings to and fro (a child)
    'talk':   [('hang', '', 1.0, 30, 60)], 'ride': [('hang', '', 1.0, 30, 60)],
    'watch':  [('hang', '', 2.0, 8, 16), ('pocket', 'one', 2.0, 8, 18), ('clasp', 'lr', 1.0, 8, 16)],
}

def arm_plan(seconds, seed, mood='calm', phone_side=None, start=None, joins=()):
    """[(what, side, from s, to s)]: which hold each arm is in; the arms change at their own moments, one after the other"""
    rng = np.random.default_rng(seed + 23); plan = ARM_PLAN.get(mood, ARM_PLAN['calm']); out = []; t = -rng.uniform(2.0, 6.0); prev = None
    w = np.array([p[2] for p in plan])
    while t < seconds + 1:
        i = int(rng.choice(len(plan), p=w / w.sum()))
        if len(plan) > 1 and plan[i][0] == prev: continue
        if start and not out: i = [p[0] for p in plan].index(start)
        what, sides, _, lo, hi = plan[i]; d = rng.uniform(lo, hi); prev = what
        near = [j for j in joins if abs(j + 0.5 - (t + d)) < 0.45 * lo]            # the arms change as the stance changes: one posture change
        if near: d = min(near, key=lambda j: abs(j + 0.5 - (t + d))) + rng.uniform(0.1, 0.7) - t
        if sides == 'one': sides = rng.choice(['l', 'r'])
        if sides == 'other': sides = 'l' if phone_side == 'r' else 'r'
        if phone_side: sides = sides.replace(phone_side, '')
        lag = rng.uniform(0.12, 0.3) * rng.choice([-1, 1])
        for s in sides:
            if what == 'clasp' and phone_side: continue
            out.append((what, s, t + (lag if s == 'l' else 0.0), t + d - 1.2 + (lag * 0.7 if s == 'l' else 0.0)))
        t += d
    return out


# ---------------------------------------------------------------- the small things a waiting person does
ACTS = {   # mood: (shortest gap s, longest gap s, {what: weight}); 'shift' = the weight onto the other leg, 'step' = a half step,
           # 'sleeve' = one hand pulls the other cuff straight, 'chin' = a hand scratches behind the ear
    'calm':   (5.0, 12.0, dict(shift=4.0, step=1.5, sleeve=1.3, chin=0.9)),
    'watch':  (5.0, 11.0, dict(shift=4.0, step=2.2, sleeve=1.0, chin=0.8)),
    'bored':  (4.0, 9.0, dict(shift=4.0, step=2.0, sleeve=1.2, chin=1.2)),
    'cold':   (5.0, 12.0, dict(shift=3.0, step=3.0)),
    'phone':  (6.0, 14.0, dict(shift=4.0, step=1.5)),
    'fidget': (3.0, 7.0, dict(shift=3.0, step=2.0)),
    'talk':   (7.0, 18.0, dict(shift=4.0, step=1.0)),
    'ride':   (6.0, 14.0, dict(shift=1.0)),
    'seat':   (3.0, 7.0, dict(settle=2.0, foot=2.0, hand=1.5)),      # sit(): 'settle' = the weight comes off the seat for a moment and goes down a little elsewhere,
              # 'foot' = a foot is put somewhere else, 'hand' = a hand slides along the thigh and back (on a bag: 'bag' = the bag is pulled in)
}

def small_acts(seconds, seed, mood='calm', first=(0.7, 5.5), busy=()):
    """[(second, what, side, seconds it takes)]: the small things this person does while waiting, each at their own
    moment (the first one inside `first`, so that a short shot shows it; then one every 5-12 s). busy = seconds at
    which the stance already changes (nothing is put within 1.8 s of those)."""
    rng = np.random.default_rng(seed + 61); lo, hi, W = ACTS.get(mood, ACTS['calm']); names = list(W); w = np.array([W[k] for k in names]); out = []
    t = rng.uniform(*first) if first else rng.uniform(0.3 * lo, hi); prev = None
    while t < seconds - 0.8:
        k = names[int(rng.choice(len(names), p=w / w.sum()))]
        if k == prev and k != 'shift': k = 'shift'
        if not any(abs(t - b) < 1.8 for b in busy): out.append((float(t), k, SIDES[int(rng.integers(0, 2))], float(rng.uniform(1.1, 1.6)))); prev = k
        t += rng.uniform(lo, hi)
    return out

def _ease_at(tt, t0, d):
    return ss(np.clip((tt - t0) / d, 0.0, 1.0))

def shift_weight(m, G, acts, seed, amount=1.0):
    """the weight shifts and half steps of `acts` written into a standing Motion (facing +x at the origin). A shift: the
    hips go 4-5 cm over one foot, the other hip drops 5-7 deg and comes a little forward, so that leg's knee relaxes;
    the chest tips back the other way a moment later and the head stays level. A half step: the free foot is lifted and
    put down 7-13 cm further on or back, and the hips follow halfway. Returns the Motion; .steps gets the half steps."""
    rng = np.random.default_rng(seed + 67); L = G.leg; n = m.n; tt = np.arange(n) / FPS; keep = {k: getattr(m, k, []) for k in ('steps', 'joins', 'pieces')}
    m = m.copy(); w = np.zeros(n); cur = 0.0; steps = []; sgn0 = float(rng.choice([-1.0, 1.0])); amp_y = rng.uniform(0.040, 0.054) * amount; roll = rng.uniform(6.0, 8.0) * amount
    off = {s: np.zeros((n, 3)) for s in SIDES}; tot = {s: 0.0 for s in SIDES}; pel = np.zeros((n, 2))
    for t0, what, side, d in acts:
        if what == 'shift':
            new = sgn0 if cur == 0.0 else (-cur if rng.random() < 0.75 else 0.0)
            new = math.copysign(rng.uniform(0.8, 1.0), new) if new else 0.0
            w += (new - cur) * _ease_at(tt, t0, d); cur = new
        elif what == 'step':
            s = side if cur == 0.0 else ('r' if cur > 0 else 'l'); sg = 1.0 if s == 'l' else -1.0       # the foot that carries less
            to = -sg * rng.uniform(0.75, 0.95)                                                          # weight right over the other foot first
            w += (to - cur) * _ease_at(tt, t0 - 0.55, 0.75); back = to * rng.uniform(0.25, 0.6); w += (back - to) * _ease_at(tt, t0 + 0.45, 1.0); cur = back
            dx = float(rng.choice([-1.0, 1.0])) * rng.uniform(0.07, 0.13)
            if abs(tot[s] + dx) > 0.14: dx = -dx
            tot[s] += dx; o = np.array([dx, sg * rng.uniform(-0.005, 0.035), 0.0]); dd = rng.uniform(0.48, 0.62); u = _ease_at(tt, t0, dd)
            off[s][:, :2] += o[None, :2] * u[:, None]; air = (u > 0) & (u < 1)
            off[s][:, 2] += (0.030 + 0.12 * abs(dx)) * np.sin(math.pi * u) ** 1.3 * air
            peel = qaxis((0, 1, 0), math.radians(11.0) * np.sin(math.pi * u) ** 0.6 * air)
            for c in ('foot_' + s, 'ball_' + s): m.q[c] = qfix(qmul(m.q[c], peel))
            m.con[s][air] = 0.0; pel += 0.5 * o[None, :2] * _ease_at(tt, t0 + 0.08, dd + 0.55)[:, None]; steps.append((t0, s))
    if not np.any(w) and not steps:
        for k, v in keep.items(): setattr(m, k, v)
        return m
    wide = np.abs(m.pos['ank_l'][:, 1] - m.pos['ank_r'][:, 1]) * L; a = np.clip(0.33 * smooth(wide[:, None], 12.0)[:, 0], 0.040 * amount, 0.065 * amount) * amp_y / 0.047      # about a third of the way to the foot
    for s in SIDES: m.pos['ank_' + s] = m.pos['ank_' + s] + off[s] / L
    m.pos['pelvis'][:, 0] += pel[:, 0] / L; m.pos['pelvis'][:, 1] += (pel[:, 1] + w * a) / L
    lag = lambda v, sec: np.interp(tt - sec, tt, v)
    m = m.add_turn(['pelvis'], (1, 0, 0), w * roll).add_turn(['pelvis'], (0, 0, 1), w * 2.5).add_turn(['spine_01'], (1, 0, 0), 0.4 * w * roll)
    wc = lag(w, 0.14); m = m.add_turn('chest', (1, 0, 0), -1.6 * wc).add_turn('head', (1, 0, 0), 1.2 * lag(w, 0.3))
    for k, v in keep.items(): setattr(m, k, v)
    m.steps = list(keep['steps']) + steps
    return m

def hold_sleeve(P, side, t=0.0, part='hand'):
    """one hand pulls the other cuff straight. part='arm': <side> forearm comes up across the belly; part='hand': <side>
    hand takes the OTHER arm's cuff and tugs twice. t = seconds since the gesture began (the tugs)."""
    import human
    from mathutils import Vector
    k = P['leg'] / 0.9; T = _M(P, 'spine_01') @ P['M0']['spine_01'].inverted(); r = P['rest']; hip = 0.5 * (r['thigh_l'] + r['thigh_r'])
    arm = side if part == 'arm' else ('r' if side == 'l' else 'l'); sa = 1.0 if arm == 'l' else -1.0
    fr = P.setdefault('_clasp_x', {})
    if 'x' not in fr: hold_clasp(P, side)                                        # (reads how far the clothes stand out)
    x = (t - 0.62) / 1.15; tug = 0.017 * math.sin(2 * math.pi * 2 * x) * math.sin(math.pi * x) ** 0.7 if 0.0 < x < 1.0 else 0.0       # two pulls, the first the bigger one
    ya = Vector((0.30, -sa * 1.0, 0.22)).normalized()                             # the cuffed forearm points across the body and a little up
    wa = Vector((hip.x + fr['x'] + 0.075 * k, sa * 0.035 * k, hip.z + 0.14 * k)) + ya * tug
    if part == 'arm':
        r3 = human._frame(ya, Vector((-0.75, 0.0, -0.45))); sh = human._torso(P, r['upperarm_' + arm])
        human._arm_to(P, arm, T @ wa, T.to_3x3() @ r3, Vector((sh.x - 0.25, sh.y + sa * 0.22, sh.z - 0.75))); human.relax(P, arm, 0.9); return
    sb = -sa; yb = Vector((0.12, -sb * 0.95, -0.22)).normalized(); r3 = human._frame(yb, Vector((-0.80, 0.0, -0.45)))        # the other hand lies over it from the front, its own forearm across the belly (elbow down, not out)
    c = wa - ya * 0.035 * k + Vector((0.030 * k, 0.0, 0.016 * k)); hl = human._knuckle_len(P, side)
    wr = c - r3.col[1] * (0.62 * hl) - r3.col[2] * (human.PALM_SKIN * hl); sh = human._torso(P, r['upperarm_' + side])
    human._arm_to(P, side, T @ wr, T.to_3x3() @ r3, Vector((sh.x - 0.25, sh.y + sb * 0.22, sh.z - 0.75))); human.relax(P, side, 1.5)

CHIN = 1.35            # seconds from the hand's start to its leaving again: a quick scratch (0.7 s on the skin); held longer it read as smoking
CHIN_CURL = {'index': (18, 34, 18), 'middle': (24, 40, 22), 'ring': (42, 54, 28), 'pinky': (48, 58, 30)}       # a loose half-closed hand: two fingers reach, the other two stay in
def _chin_hand(P, side):
    """the scratching hand's fingers; returns where the tip of the middle finger is, in the hand bone's own frame"""
    import human
    fr = P.setdefault('_chin_tip', {})
    human.relax(P, side, 1.0)
    for f, an in CHIN_CURL.items():
        for q, a in zip((1, 2, 3), an): human._curl(P, '%s_0%d_%s' % (f, q, side), math.radians(a), side)
    if side not in fr:
        B = P['arm'].data.bones; nm = ['%s_0%d_%s' % (f, q, side) for f in ('index', 'middle') for q in (1, 2, 3)]; st = P.get('still', {})
        fk = human._hand_fk(P, side, {n: st[n][1] for n in nm if n in st}); iv = B['hand_' + side].matrix_local.inverted()
        fr[side] = 0.5 * ((iv @ fk['index_03_' + side][1]) + (iv @ fk['middle_03_' + side][1]))
    return fr[side]

def hold_chin(P, side, t=0.0):
    """a hand comes up and scratches just behind the ear with two finger tips, quickly (elbow in front of the chest, not
    out). Up: the forearm folds in front of the shoulder with the palm turned in, and only then goes back to the ear; away:
    the hand leaves forward and out, and falls from there (another way than it came)."""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9; r = P['rest']; H = _M(P, 'head') @ P['M0']['head'].inverted()
    T = _M(P, 'spine_03') @ P['M0']['spine_03'].inverted(); loc = _chin_hand(P, side)
    y = Vector((-0.62, -sg * 0.22, 0.75)).normalized(); r3 = human._frame(y, Vector((-0.45, -sg * 0.88, -0.10)))
    sc = 0.011 * math.sin(2 * math.pi * 3.2 * t) * math.sin(math.pi * min(max((t - 0.5) / 0.95, 0.0), 1.0)) ** 0.5
    tip = r['head'] + Vector((-0.012 * k, sg * 0.074 * k, 0.020 * k + sc))      # behind the ear lobe
    q1 = (H.to_3x3() @ r3); w1 = (H @ tip) - q1 @ loc; q1 = q1.to_quaternion(); sh = r['upperarm_' + side]
    def way(d, y_, z_): return T @ (sh + Vector((d[0], sg * d[1], d[2])) * k), (T.to_3x3() @ human._frame(Vector((y_[0], sg * y_[1], y_[2])), Vector((z_[0], sg * z_[1], z_[2])))).to_quaternion()
    a = float(ss((t - 0.10) / 0.62)); b = float(ss((t - CHIN + 0.10) / 0.46))
    w0, q0 = way((0.23, -0.03, -0.10), (0.42, -0.25, 0.86), (-0.35, -0.93, 0.0))        # on the way up: before the shoulder, finger tips up, palm in
    w2, q2 = way((0.25, 0.20, -0.29), (0.84, 0.18, -0.25), (0.10, -0.94, -0.30))         # on the way out: lower, further out, finger tips forward, palm in and down
    wr = w0.lerp(w1, a); q = q0.slerp(q1, a); wr = wr.lerp(w2, b); q = q.slerp(q2, b); s0 = human._torso(P, sh)
    e = float(ss((t - CHIN - 0.02) / 0.52)); keep = act.SWIVEL                        # the elbow stays in front until the hand is clear of the shoulder, then sinks (with the hand at the neck a small turn of the pole threw it 12 cm back in one frame)
    act.SWIVEL = keep[np.abs(keep) <= math.radians(24.0) + 1e-6]
    try: human._arm_to(P, side, wr, q.to_matrix(), Vector((s0.x + 0.25 - 0.30 * e, s0.y + sg * (0.12 + 0.10 * e), s0.z - 0.6)))
    finally: act.SWIVEL = keep
    _chin_hand(P, side)

TALK_ELBOW = (-0.16, 0.08, -0.60)
def hold_talk(P, side, beat=0.0, high=0.0, at=(0.0, 0.0, 0.0)):
    """a talker's hand: the forearm lifted from a hanging elbow, the hand between waist and chest, half open, palm in and
    up. beat = -0.4 .. 1 (drawn back .. the stroke's end), high = 0..1 (waist .. lower chest), at = (towards the listener,
    out, up) in metres: this beat's own place (_beat_at)"""
    import human
    from mathutils import Vector
    sg = 1.0 if side == 'l' else -1.0; k = P['leg'] / 0.9; T = _M(P, 'spine_02') @ P['M0']['spine_02'].inverted(); r = P['rest']; hip = 0.5 * (r['thigh_l'] + r['thigh_r'])
    d = _drift(P, 41 if side == 'l' else 42, 0.012)
    wr = Vector((hip.x + (0.165 + 0.035 * beat) * k, sg * (0.150 + 0.015 * beat) * k, hip.z + (0.275 + 0.07 * high - 0.055 * beat) * k)) + d + Vector((at[0], sg * at[1], at[2])) * k; op = at[0] / 0.12      # a hand that goes out to the listener opens
    y = Vector((0.80, -sg * 0.25 * (1.0 - op), 0.62 - 0.40 * beat - 0.15 * op)); z = Vector((0.10, -sg * (0.80 - 0.25 * max(beat, 0.0) - 0.25 * op), 0.42 + 0.30 * max(beat, 0.0) + 0.25 * op))
    sh = human._torso(P, r['upperarm_' + side])
    keep = act.SWIVEL                                                              # the elbow stays by the ribs: a free search jumped 5-7 cm between two answers on a beat (as act.held_wrist)
    act.SWIVEL = keep[np.abs(keep) <= math.radians(16.0) + 1e-6]
    try: human._arm_to(P, side, T @ wr, T.to_3x3() @ human._frame(y, z), Vector((sh.x + TALK_ELBOW[0], sh.y + sg * TALK_ELBOW[1], sh.z + TALK_ELBOW[2])))
    finally: act.SWIVEL = keep
    human.relax(P, side, 0.6)

def _beat_at(beats, t):
    """where the talking hand is at second t (hold_talk's at): every beat has its own place, a big one goes out to the
    listener, a small one stays by the waist; between two it wanders over"""
    if not beats: return (0.0, 0.0, 0.0)
    w = np.array([math.exp(-0.5 * ((t - tb) / 0.26) ** 2) + 1e-6 for tb, a in beats]); w /= w.sum(); o = []
    for tb, a in beats:
        r = np.random.default_rng(int(abs(tb) * 1000) + 5); big = min(max((a - 0.5) / 0.7, 0.0), 1.0)
        o.append((0.115 * big + r.uniform(-0.015, 0.015), r.uniform(-0.035, 0.045), 0.075 * big + r.uniform(-0.055, 0.015)))
    return tuple(float(x) for x in w @ np.array(o))

def _stroke(x):
    """one beat of a talking hand over time (x = seconds from the beat): drawn back a little, down quickly, eased out"""
    if x < -0.46 or x > 0.62: return 0.0
    if x < -0.18: return -0.4 * float(ss((x + 0.46) / 0.28))
    if x < 0.0: return -0.4 + 1.4 * float(ss((x + 0.18) / 0.18))
    return 1.0 - float(ss(x / 0.62))

def talk_plan(seconds, seed, hands=('r', 'r')):
    """who talks when, and what their hands do: (turns [(from s, to s, who 0|1)], phrases per person [(from s, to s, side,
    [(beat second, size)], high)], nods per person [(second, n, size rad)]). The talker's hand comes up for a phrase and
    lands on 2-4 beats; the talker's head dips on some beats; the listener nods now and then."""
    rng = np.random.default_rng(seed + 71); turns = []; ph = ([], []); nods = ([], []); t = -rng.uniform(0.3, 2.0); who = int(rng.integers(0, 2))
    while t < seconds:
        d = rng.uniform(2.6, 5.5); turns.append((t, t + d, who)); a = t + rng.uniform(0.15, 0.6)
        while a < t + d - 1.2:
            ln = min(t + d - 0.2 - a, rng.uniform(1.5, 3.0)); bs = []; b = a + rng.uniform(0.50, 0.62)
            while b < a + ln - 0.35: bs.append((b, rng.uniform(0.55, 1.0))); b += rng.uniform(0.48, 0.85)
            if rng.random() < 0.8 and bs:
                hi = rng.uniform(0.0, 1.0); ph[who].append((a, a + ln, hands[who], bs, hi))
                if rng.random() < 0.22: ph[who].append((a + 0.07, a + ln - 0.1, 'l' if hands[who] == 'r' else 'r', [(x + 0.03, 0.7 * s) for x, s in bs], hi))
                nods[who].extend((x - 0.05, 1, 0.045 * s) for x, s in bs if rng.random() < 0.5)
            a += ln + rng.uniform(0.5, 1.4)
        x = t + rng.uniform(0.8, 1.8)
        while x < t + d - 0.3: nods[1 - who].append((x, int(rng.integers(1, 3)), rng.uniform(0.06, 0.10))); x += rng.uniform(1.6, 3.4)
        t += d + rng.uniform(0.15, 0.6); who = 1 - who
    # no two beats alike: in every phrase one beat is the big one, the others are small (its own dice: the turns stay as they were)
    r2 = np.random.default_rng(seed + 171)
    for who in (0, 1):
        for i, (a, b, s, bs, hi) in enumerate(ph[who]):
            if not bs: continue
            j = int(r2.integers(0, len(bs))); ph[who][i] = (a, b, s, [(x, float(r2.uniform(1.0, 1.3) if n == j else r2.uniform(0.22, 0.6))) for n, (x, z) in enumerate(bs)], hi)
    return turns, ph, nods

GEST = {'sleeve_arm': lambda P, s, t: hold_sleeve(P, s, t, 'arm'), 'sleeve': lambda P, s, t: hold_sleeve(P, s, t, 'hand'), 'chin': hold_chin}

def _arm_free(plan, s, t, phone_side=None, rail=None):
    if s == phone_side or (rail is not None and rail[0] == s): return False
    return not any(w not in ('hang',) and sd == s and t0 - 1.6 < t < t1 + 2.6 for w, sd, t0, t1 in plan)

# ---------------------------------------------------------------- a bus that sways
class Sway:
    """the push a moving bus gives its passengers over time: .a(t) = (forward, sideways) in m/s2, slow and seeded
    (bends, braking, the road). The same Sway goes to everybody on the bus."""
    def __init__(self, seconds, seed=0, amount=1.0, events=None):
        """events = [(second, forward, sideways m/s2)]: the brakes, a bend: a push that comes in 0.5 s and lets go in 0.9 s
        (None: one every 2.5-5 s, drawn from the seed; (): none)"""
        rng = np.random.default_rng(seed + 31); n = int((seconds + 4) * FPS); t = np.arange(n) / FPS
        def band(f0, f1, k, amp):
            v = np.zeros(n)
            for _ in range(k): v += np.sin(2 * math.pi * rng.uniform(f0, f1) * t + rng.uniform(0, 6.3)) * rng.uniform(0.5, 1.0)
            return amp * v / math.sqrt(k)
        self.fw = amount * (band(0.08, 0.25, 3, 0.65) + band(0.4, 0.9, 3, 0.30)); self.sd = amount * (band(0.07, 0.3, 3, 0.75) + band(0.4, 0.9, 3, 0.42))
        self.rattle = amount * band(2.0, 4.0, 4, 0.0015); r2 = np.random.default_rng(seed + 37)
        if events is None:
            events = []; x = r2.uniform(0.8, 2.0)
            while x < seconds + 2:
                big = r2.uniform(1.0, 1.7) * r2.choice([-1.0, 1.0]); a = r2.uniform(0, 1) < 0.5; events.append((x, big if a else 0.3 * big, 0.3 * big if a else big)); x += r2.uniform(2.5, 5.0)
        self.events = list(events)
        for x, f_, s_ in self.events:
            w = _ease_at(t, x, 0.5) * (1.0 - _ease_at(t, x + 0.75, 0.9)); self.fw += amount * f_ * w; self.sd += amount * s_ * w
    def _lag(self, v, tau):
        """the body answers late: a first-order lag of tau seconds, then a little overshoot back"""
        k = 1.0 / max(1.0, tau * FPS); out = np.zeros_like(v); x = float(v[0])       # (already leaning with it on the first frame)
        for i, a in enumerate(v): x += (a - x) * k; out[i] = x
        return out

def _ride_stand(m, sw, rng, G, rail_side=None):
    """a standing passenger answers the sway: the feet stay, the hips move over the ankles against the push, the knees
    give, the chest and head follow later"""
    n = m.n; L = G.leg; g = 1.3 * rng.uniform(0.8, 1.25); fw = g * sw.fw[:n]; sd = g * sw.sd[:n]
    px = sw._lag(fw, 0.35); py = sw._lag(sd, 0.35); m = m.copy()
    # the push throws the body the other way; ankles let the hips go about 20 mm per m/s2, the trunk leans back into it
    m.pos['pelvis'][:, 0] += -0.019 * px / L; m.pos['pelvis'][:, 1] += -0.021 * py / L
    m.pos['pelvis'][:, 2] -= (0.012 + 0.010 * np.abs(sw._lag(np.hypot(fw, sd), 0.5))) / L          # soft knees, lower in the big pushes
    m.pos['pelvis'][:, 2] += sw.rattle[:n] / L
    cx = sw._lag(fw, 0.48); cy = sw._lag(sd, 0.48)
    m = m.add_turn('chest', (0, 1, 0), -3.4 * cx).add_turn('chest', (1, 0, 0), -4.2 * cy)
    hx = sw._lag(fw, 0.9); hy = sw._lag(sd, 0.9)
    m = m.add_turn('head', (0, 1, 0), 3.4 * (cx - hx) + 0.8 * hx).add_turn('head', (1, 0, 0), 4.2 * (cy - hy) + 1.4 * hy)      # the head stays behind, and more level
    return m

def _ride_sit(m, sw, rng):
    """a seated passenger: the seat carries the hips, the trunk sways over it at the same moment as everybody else's (a
    little smaller than a stander's), the shoulders go further than the hips and the head comes after them"""
    n = m.n; g = 1.3 * rng.uniform(0.85, 1.2); ts = rng.uniform(0.85, 1.2); fw = g * sw.fw[:n]; sd = g * sw.sd[:n]; m = m.copy()      # everybody gets the same push, and answers it in nearly their own size and time
    cx = sw._lag(fw, 0.38 * ts); cy = sw._lag(sd, 0.38 * ts); hx = sw._lag(cx, 0.32 * ts); hy = sw._lag(cy, 0.32 * ts); px = sw._lag(fw, 0.25); py = sw._lag(sd, 0.25)
    m = m.add_turn(['pelvis'], (1, 0, 0), -1.5 * py).add_turn('chest', (0, 1, 0), -4.6 * cx).add_turn('chest', (1, 0, 0), -5.6 * cy)
    m = m.add_turn('head', (0, 1, 0), 4.6 * (cx - hx) + 1.4 * hx).add_turn('head', (1, 0, 0), 5.6 * (cy - hy) + 2.2 * hy)      # the head follows the trunk late and stays more level
    m.pos['pelvis'][:, 2] += sw.rattle[:n] * 1.5
    return m

def seat_acts(seconds, seed, first=(0.7, 4.0), phone_side=None, bag=False):
    """[(second, what, side, seconds it takes)] for a seated person (ACTS['seat']), each at their own moment"""
    rng = np.random.default_rng(seed + 83); lo, hi, W = ACTS['seat']; names = list(W); w = np.array([W[k] for k in names]); out = []; t = rng.uniform(*first); prev = None
    while t < seconds - 1.2:
        k = names[int(rng.choice(len(names), p=w / w.sum()))]
        if k == prev: k = 'settle' if prev != 'settle' else 'foot'
        prev = k; s = SIDES[int(rng.integers(0, 2))]
        if k in ('hand', 'chin') and s == phone_side: s = 'r' if s == 'l' else 'l'
        out.append((float(t), 'bag' if k == 'hand' and bag else k, s, float(rng.uniform(1.4, 1.9)))); t += rng.uniform(lo, hi)
    return out

def _sit_acts(m, G, acts, face, seed):
    """what the body does in `acts` of a seated person: 'settle' = the trunk comes forward, the hips lift 1.5 cm and go down
    2-3 cm elsewhere, the back sinks into its new place; with a hand, a foot or a bag the trunk goes along a little"""
    rng = np.random.default_rng(seed + 89); L = G.leg; tt = np.arange(m.n) / FPS; keep = {k: getattr(m, k, None) for k in ('steps', 'lean')}; f = np.array([math.cos(face), math.sin(face), 0.0]); lt = np.array([-f[1], f[0], 0.0]); m = m.copy(); tot = np.zeros(2)
    for t0, what, side, d in acts:
        u = np.clip((tt - t0) / d, 0, 1); hump = np.sin(math.pi * u ** 0.85) ** 1.5; sg = 1.0 if side == 'l' else -1.0
        if what == 'settle':
            new = np.array([rng.uniform(-0.022, 0.012), sg * rng.uniform(0.012, 0.022)]); new = np.clip(tot + new, -0.03, 0.03) - tot; tot += new; e = ss((u - 0.25) / 0.45)[:, None]
            m.pos['pelvis'] = m.pos['pelvis'] + ((new[0] * f + new[1] * lt)[None] * e + np.array([0, 0, 0.015])[None] * hump[:, None]) / L
            m = m.add_turn('chest', (0, 1, 0), 7.0 * hump - 1.5 * e[:, 0]).add_turn('chest', (1, 0, 0), -sg * (3.5 * hump + 1.5 * e[:, 0])).add_turn(['pelvis'], (1, 0, 0), sg * 2.5 * hump).add_turn('head', (0, 1, 0), -3.0 * hump)
        elif what == 'foot': m = m.add_turn('chest', (1, 0, 0), sg * 2.2 * hump).add_turn('head', (1, 0, 0), -sg * 1.2 * hump)       # the weight goes to the other hip while the foot is off the floor
        elif what in ('hand', 'bag'): m = m.add_turn('chest', (0, 1, 0), (4.5 if what == 'hand' else 3.0) * hump)
        elif what == 'chin': m = m.add_turn('chest', (0, 0, 1), -sg * 2.5 * hump).add_turn('chest', (0, 1, 0), 2.0 * hump)
    for k, v in keep.items():
        if v is not None: setattr(m, k, v)
    return m

# ---------------------------------------------------------------- the waiting person
class Waiting:
    """what stand() / sit() / talk() return: .pose(P, t) for any t in 0..seconds, any order; .m the Motion, .perf the
    act.Performance, .look the Look, .arms the arm plan, .steps [(second, side)] the small steps taken"""
    def __init__(self, P, m, look, arms, mood, seed, phone_side=None, seated=False, rail=None, nods=(), shrug=0.0, base=(0, 0, 0), gest=(), talk=(), bag=None, acts=(), space=None):
        self.P = P; self.m = m; self.perf = act.Performance(P, m, yaw_free=7.0); self.look = look; self.arms = arms; self.mood = mood
        # how much each arm simply hangs, smoothed over time: read per frame it can go from 0 to 1 in three frames (the fingers and the palm jump)
        d = m.d; hg = {s: smooth((ss((-d['lowerarm_' + s][:, 2] - 0.72) / 0.16) * ss((-d['upperarm_' + s][:, 2] - 0.75) / 0.15))[:, None], 5.0)[:, 0] for s in SIDES}
        pf = self.perf; raw = pf.sample
        def sample(t):
            fr = raw(t); x = min(max(t * FPS, 0.0), pf.n - 1.0); i = int(x); j = min(i + 1, pf.n - 1); fr['hang'] = {s: float(hg[s][i] * (1 - (x - i)) + hg[s][j] * (x - i)) for s in SIDES}; return fr
        pf.sample = sample
        P['_wait'] = self; self.space = space; self.seed = seed; self.phone_side = phone_side; self.seated = seated; self.rail = rail; self.lap_at = 0.5; self.nods = list(nods); self.base = base
        self.seconds = self.perf.seconds - 0.5; self.steps = getattr(m, 'steps', []); self.phone_lift, self.phone_reach = PHONE_AT['sit' if seated else 'stand']
        self.gest = list(gest); self.talk = list(talk); self.bag = bag; self.acts = list(acts)      # gest [(what, side, from s, to s)], talk = phrases of talk_plan, bag = an object on the lap
        if phone_side: self.perf.pose(P, 0.0, base=base, eyes=False); hold_phone(P, phone_side, self.phone_lift, self.phone_reach)      # the one grip fit
        if seated:       # when the trunk comes forward the hands on the lap go along towards the knees (or the elbows fold up behind the back)
            v = qrot(qmul(qinv(qyaw(m.heading())), m.q['spine_03']), np.array([0.0, 0, 1.0])); a = np.degrees(np.arctan2(v[:, 0], v[:, 2])); self._fwd = np.clip(smooth((a - np.median(a))[:, None], 4.0)[:, 0], -4.0, 16.0)
            self._lap_fit(P)

    def _lap_fit(self, P):
        """where the hands lie on the thighs: the spot nearest the hip that keeps the shoulders inside their range on
        this figure for the whole wait (tried once, on a few seconds spread over it)"""
        import bpy, limits
        look, self.look = self.look, None
        best = None
        for al in (0.55, 0.62, 0.70, 0.78, 0.47, 0.86):
            self.lap_at = al; over = 0
            for t in np.linspace(0.0, self.seconds, 24):
                self.pose(P, float(t)); bpy.context.view_layer.update()
                over += sum(1 for b in limits.check(P)['joints'] if b.startswith(('upperarm', 'lowerarm', 'hand_')))
            if best is None or over < best[0]: best = (over, al)
            if not over: break
        self.lap_at = best[1]; self.look = look

    def _nod(self, t):
        v = 0.0
        for t0, n, amp in self.nods:
            u = (t - t0) / (0.42 * n)
            if 0.0 < u < 1.0: v += amp * math.sin(math.pi * u) ** 0.7 * 0.5 * (1 - math.cos(2 * math.pi * n * u))
        return v

    def _busy(self, s, t):
        """0..1: how far this side's hand is out in a hold of its own at second t (a scratch, a cuff, a talker's phrase, one hand at the pocket)"""
        v = 0.0
        for what, s_, t0, t1 in self.gest:
            if s_ == s: v = max(v, act.bell((t - t0) / 0.75) * (1.0 - act.bell((t - t1) / 0.85)))
        for t0, t1, s_, beats, high in self.talk:
            if s_ == s: v = max(v, act.bell((t - t0 - 0.07) / 0.7) * (1.0 - act.bell((t - t1) / 0.85)))
        return v

    def _idle(self, s, t):
        """0..1: how much this side's arm has nothing to do at second t"""
        if s == self.phone_side or (self.rail is not None and self.rail[0] == s): return 0.0
        k = 1.0
        for what, s_, t0, t1 in self.arms:
            if s_ != s or what == 'hang': continue
            if what == 'swing': k *= 1.0 - float(ss((t - t0) / 0.7) * (1.0 - ss((t - t1) / 0.7)))       # (a child's swinging arm is the captured one)
            elif (t0 + 1.15 < t or t0 <= 0.0) and t0 < t < t1: return 0.0                                # wholly in a hold: nothing to see
        for what, s_, t0, t1 in self.gest:                               # after a scratch the captured arm falls and swings out by itself
            if what == 'chin' and s_ == s: k *= 1.0 - float(ss((t - t0 - 0.1) / 0.5) * (1.0 - ss((t - t0 - CHIN - 1.5) / 1.1)))
        return k

    def pose(self, P, t):
        import human
        t = min(max(t, 0.0), self.seconds); self.perf.pose(P, t, base=self.base, eyes=False)
        if self.seated:
            h = lambda a: math.sin(math.pi * min(max((t - a[0]) / a[3], 0.0), 1.0) ** 0.85) ** 1.5
            top = _lap_bag(P, self.bag, sum(h(a) for a in self.acts if a[1] == 'bag')) if self.bag is not None else None
            go = 0.011 * float(np.interp(t * FPS, np.arange(len(self._fwd)), self._fwd))
            for s in SIDES:
                if s != self.phone_side: _lap(P, s, self.lap_at + go + 0.17 * sum(h(a) for a in self.acts if a[1] == 'hand' and a[2] == s), top)
        if not self.seated:                                              # an arm that only hangs lives, and answers what the other one does (act.free_arm)
            for s in SIDES:
                k = self._idle(s, t)
                if k > 0.0: act.free_arm(P, s, t, drive=lambda x, o='r' if s == 'l' else 'l': 0.8 * self._busy(o, x), seed=self.seed % 9973, k=k)
        for what, s, t0, t1 in self.arms:
            if what in ('hang', 'swing') or t < t0 or t > t1 + 1.3: continue
            k = act.bell((t - t0) / 1.15) * (1.0 - act.bell((t - t1) / 0.95))
            if t0 <= 0.0 and t < t1: k = 1.0
            if k > 0.0: act.blend_to(P, s, lambda: HOLDS[what](P, s), k, lift=0.035, elbow=(0.0, 0.05 if s == 'l' else -0.05, 0.0))
        for what, s, t0, t1 in self.gest:                                # a cuff pulled straight: up, done, down again
            if what != 'chin' and t0 - 0.05 < t < t1 + 0.9:
                k = act.bell((t - t0) / 0.75) * (1.0 - act.bell((t - t1) / 0.85))
                if k > 0.0: act.blend_to(P, s, lambda: GEST[what](P, s, t - t0), k, lift=0.07)
        for s in SIDES:                                                  # a talker's hand (one hold per side: where two phrases overlap the hand goes from one to the next, it is not laid over itself: the elbow jumped)
            now = [(act.bell((t - t0 - 0.07) / 0.7) * (1.0 - act.bell((t - t1) / 0.85)), beats, high) for t0, t1, s_, beats, high in self.talk if s_ == s and t0 < t < t1 + 0.9]
            now = [x for x in now if x[0] > 0.0]
            if not now: continue
            k = 1.0 - math.prod(1.0 - x[0] for x in now); W_ = sum(x[0] for x in now); beats = [x for _, bs, _ in now for x in bs]
            b = sum(x[0] * sum(a * _stroke(t - tb) for tb, a in x[1]) for x in now) / W_; high = sum(x[0] * x[2] for x in now) / W_
            act.blend_to(P, s, lambda: hold_talk(P, s, b, high, _beat_at(beats, t)), k, lift=0.012, elbow=(-0.35, 0.0, -0.10))
        if self.rail is not None:
            s, pt = self.rail; _rail_hand(P, s, pt, self.space)
        if self.phone_side: hold_phone(P, self.phone_side, self.phone_lift, self.phone_reach)
        dip = [(1.0 if s == 'l' else -1.0) * float(ss((t - t0 - 0.30) / 0.42) * (1.0 - ss((t - t1 + 0.05) / 0.45))) for what, s, t0, t1 in self.gest if what == 'chin']; d_ = sum(dip)
        if self.look is not None: self.look.pose(P, t, nod=self._nod(t) + 0.10 * abs(d_), tip=0.15 * d_)
        for what, s, t0, t1 in self.gest:                                # a scratch: after the look, the hand goes to where the head really is (it dips to the hand)
            if what == 'chin' and t0 - 0.05 < t < t1 + 0.75:
                k = act.bell((t - t0) / 0.62) * (1.0 - float(ss((t - t1 - 0.06) / 0.56)))
                if k > 0.0: act.blend_to(P, s, lambda: hold_chin(P, s, t - t0), k, kf=float(ss((t - t0) / 0.62) * (1.0 - ss((t - t1 + 0.15) / 0.75))), lift=0.0)

def _lap(P, side, along=0.5, top=None):
    """a hand resting on its thigh, `along` of the way from hip to knee (act.lap with the spot to choose); top = the
    centre of a bag's top (body space, from _lap_bag): the hand lies on that instead"""
    import human
    from mathutils import Vector
    M = P['_M']; L = P['leg'] / 0.9; th, kn = M['thigh_' + side].translation, M['calf_' + side].translation; x = (kn - th).normalized()
    up = Vector((0, 0, 1)); up = (up - x * up.dot(x)).normalized(); sg = 1.0 if side == 'l' else -1.0
    if top is not None:
        c, half = top; P.setdefault('thigh_top', {})[side] = c + Vector((0.025 + (0.02 if side == 'l' else 0.0), sg * min(0.07, 0.6 * half), -0.012)) + _drift(P, 31 if side == 'l' else 32, 0.004)
        human._lap_hand(P, side); return
    P.setdefault('thigh_top', {})[side] = th.lerp(kn, along) + up * 0.078 * L + Vector((0.0, sg * LAP_OUT * L, 0.0))
    human._lap_hand(P, side)

LAP_OUT = 0.014     # metres (pax_f) a resting hand lies out from the thigh's middle line: on top of the thigh, not between the two
def _lap_bag(P, bag, pull=0.0):
    """a bag (any object with its origin in its middle; its own x = its thickness front to back) stands on the lap,
    against the belly; pull 0..1 = lifted 2.5 cm and drawn in. Returns (the middle of its top in body space, half its width)."""
    import human
    from mathutils import Vector, Matrix
    M = P['_M']; L = P['leg'] / 0.9; d = bag.dimensions; pts = [M['thigh_' + s].translation.lerp(M['calf_' + s].translation, 0.42) for s in SIDES]
    c = 0.5 * (pts[0] + pts[1]) + Vector((0.0, 0.0, 0.070 * L + 0.5 * d.z + 0.025 * pull)) - Vector((0.03 * pull, 0.0, 0.0)); W = human._body_mw(P)
    bag.location = W @ c; bag.rotation_euler = (math.radians(3.0 * pull), math.radians(-6.0 - 5.0 * pull), P['root'].rotation_euler.z)       # (leans back against the belly a little)
    return c + Vector((0.0, 0.0, 0.5 * d.z)), 0.5 * d.y

def _rail_hand(P, side, point, space=None):
    """a hand closed round an upright pole or a rail at the point (act.to_world: a world point, or the bus's own for a
    figure parented to a bus)"""
    import human
    from mathutils import Vector
    W = human._body_mw(P); p = W.inverted() @ act.to_world(P, point, None, space); sg = 1.0 if side == 'l' else -1.0
    sh = human._torso(P, P['rest']['upperarm_' + side]); to = (p - sh); to.z = 0; to.normalize()
    z = Vector((to.y, -to.x, 0.0)) * sg                               # as one holds a stick: the palm faces inwards, thumb up,
    y = to + Vector((0, 0, 0.38)) + z * 0.25                          # the forearm comes up to the pole from a hanging elbow; the fingers close round it
    r3 = human._frame(y, z); hl = human._knuckle_len(P, side)
    wr = p - r3.col[1] * (hl * 0.98) - r3.col[2] * 0.030
    human._arm_to(P, side, wr, r3, Vector((sh.x - 0.06, sh.y + sg * 0.06, sh.z - 0.62)), free=(Vector((0, 0, 1)), p, 40.0))   # (round the pole the hand is free)
    human.grip(P, side, 0.9)

def _finish(P, m, xy, face, seconds, seed, mood, look, phone, arms_start=None, **kw):
    import human
    L = P['leg']; st = getattr(m, 'steps', []); jn = getattr(m, 'joins', []); pcs = getattr(m, 'pieces', []); m = breathe(m, seed).cut(0.0, seconds + 0.5)
    side = None
    if mood == 'phone' and P.get('ph') is not None: side = phone if phone in SIDES else ('l' if P['ph'].parent_bone.endswith('_l') else 'r')
    plan = kw.pop('plan', None); acts = kw.pop('acts', ())
    if plan is None: plan = arm_plan(seconds, seed, mood, side, arms_start, jn)
    # the trunk and the shoulders join in when the arms go somewhere (nobody moves only the arms)
    tt = np.arange(m.n) / FPS; bump = np.zeros(m.n); rs = np.random.default_rng(seed + 29)
    for what, s_, t0, t1 in plan:
        if what == 'swing':                                                 # a child's arm swinging from the shoulder: the forearm and hand trail behind
            u = np.clip((tt - t0) / max(t1 + 1.0 - t0, 0.1), 0, 1); env = np.sin(math.pi * u) ** 0.6; f = rs.uniform(0.75, 1.0); ph = rs.uniform(0, 6.28); amp = rs.uniform(13.0, 19.0)
            for c, a, lg in (('upperarm_' + s_, 1.0, 0.0), ('lowerarm_' + s_, 1.45, 0.11), ('hand_' + s_, 1.6, 0.16), ('palm_' + s_, 1.6, 0.16)):
                m.d[c] = _n(qrot(qaxis((0, 1, 0), np.radians(a * amp) * env * np.sin(2 * math.pi * f * (tt - lg) + ph)), m.d[c]))
            bump += 0.5 * env * np.sin(2 * math.pi * f * tt + ph)
            continue
        if what == 'hang' or s_ != plan[[p[0:1] + p[2:3] for p in plan].index((what, t0))][1]: continue
        for tc, sg in ((t0 + 0.45, 1.0), (t1 + 0.4, -0.7)):
            if tc > 0.3: bump += sg * rs.uniform(1.8, 3.0) * np.exp(-0.5 * ((tt - tc) / 0.42) ** 2)
    for t0, what, s_, d in acts:                                               # an arm that dropped from the ear swings out: back past the hip, a little forward, done
        if what != 'chin': continue
        for c, a, lg in (('upperarm_' + s_, 1.0, 0.0), ('lowerarm_' + s_, 1.5, 0.07), ('hand_' + s_, 1.7, 0.11), ('palm_' + s_, 1.7, 0.11)):
            x = np.maximum(tt - lg - (t0 + CHIN + 0.36), 0.0); m.d[c] = _n(qrot(qaxis((0, 1, 0), np.radians(7.0 * a) * ss(x / 0.25) * np.exp(-x / 0.50) * np.sin(2 * math.pi * 0.95 * x)), m.d[c]))
            x = np.maximum(tt - lg - (t0 + CHIN - 0.15), 0.0); o_ = ss(x / 0.40) * (1.0 - ss((x - 0.95) / 0.9)); m.d[c] = _n(qrot(qaxis((1, 0, 0), np.radians((8.0 if s_ == 'l' else -8.0) * a) * o_), m.d[c]))       # (clear of the thigh)
    if np.abs(bump).max() > 0: m = m.add_turn('chest', (0, 1, 0), bump).add_turn('head', (0, 1, 0), -0.4 * bump)
    m = m._turn(face, (0, 0), (xy[0] / L, xy[1] / L)); m.steps = st; m.pieces = pcs
    B = kw.get('base', (0, 0, 0)); xyw = (xy[0] + B[0], xy[1] + B[1]); xy = xyw
    ks = looks(P, xyw, face, seconds, seed, mood, look, eye_z=kw.pop('eye_z', None), floor=B[2])
    lk = Look([k[:3] for k in ks], reading=lambda t, ks=ks: ([k for k in ks if k[0] <= t] or [ks[0]])[-1][3] == 'phone', max_down=PHONE_NECK if side else None, space=kw.get('space'))
    lk.names = ks; gest = []; c, s_ = math.cos(face), math.sin(face)
    for t0, what, sd, d in acts:
        o = 'r' if sd == 'l' else 'l'
        if what == 'sleeve':                                                 # they look down at the cuff, and up again while the hands finish
            gest += [('sleeve_arm', o, t0, t0 + 1.95), ('sleeve', sd, t0 + 0.16, t0 + 1.72)]
            lk.keys = sorted(lk.keys + [(t0 + 0.2, (xy[0] + 0.45 * c, xy[1] + 0.45 * s_, 0.95 * P['leg'] / 0.9 + B[2]), 0.5), (t0 + 1.25, lk.key(t0 + 1.25)[1], lk.key(t0 + 1.25)[2])], key=lambda k: k[0])
        elif what == 'chin': gest.append(('chin', sd, t0, t0 + CHIN))
    return Waiting(P, m, lk, plan, mood, seed, phone_side=side, gest=gest, acts=acts, **kw)

def stand(P, xy, face, seconds, mood='calm', seed=None, look=None, phone=None, sway=None, rail=None, arms=None, first=None, acts_on=True, first_act=(0.7, 5.5),
          base=None, floor_z=None, space=None, acts=None):
    """a person standing and waiting at xy (world), facing face (rad), for `seconds`. Returns a Waiting: w.pose(P, t).
    look = {'bus': point, 'near': [figures / points]}; sway + rail = (side, world point): on a moving bus, holding on.
    Small things happen by themselves (w.acts: a weight shift onto one leg with a relaxed knee, a half step, a cuff pulled
    straight, a scratch), the first inside first_act seconds, then every 5-12 s; acts_on=False: none. Directed instead of
    drawn: acts=[(second, 'shift' | 'step' | 'sleeve' | 'chin', side, seconds)] and look['keys'] = [(second, 'ahead' |
    'bus' | 'near' | 'floor' | 'left' | 'right' | 'window' | 'phone' or a point, head share or None)].
    A raised floor: floor_z=0.30 (xy and all points stay world points) or base=(x, y, z) (xy is relative to it): see
    act.floor_base. A figure parented to a moving bus: xy, look points and the rail point are the bus's own (space=:
    act.to_world).
        w = waiting.stand(P, (0.4, 1.2), math.radians(90), 30.0, mood='bored', seed=4, look=dict(bus=(9, 2, 1.4)))"""
    seed = _seed_of(P, seed); G = act.Geom(P); m = compose(G, seconds, seed, 'ride' if sway is not None and mood == 'calm' else mood, first=first)
    if sway is not None: st = m.steps; m = _ride_stand(m, sway, np.random.default_rng(seed), G); m.steps = st
    if rail is not None: arms = arms or 'hang'
    if mood == 'cold':                                                     # shoulders up, a little hunched
        st = m.steps; m = m.add_turn('chest', (0, 1, 0), 4.0)
        for s, sg in (('l', 1.0), ('r', -1.0)): m = m.add_turn(['clavicle_' + s], (1, 0, 0), -sg * 7.0)
        m.steps = st
    md = 'ride' if (sway is not None and mood == 'calm') else mood; side = None
    if mood == 'phone' and P.get('ph') is not None: side = phone if phone in SIDES else ('l' if P['ph'].parent_bone.endswith('_l') else 'r')
    plan = arm_plan(seconds, seed, md, side, arms, getattr(m, 'joins', [])); own = acts; acts = []
    if side: m = _unhunch(m)
    m = live_trunk(m, seed, G.leg, 0.6 if sway is not None else 1.0 if side else 1.35)
    if acts_on:                                                            # the small things: a weight shift, a half step, a cuff, a scratch
        for t0, what, sd, d in (own if own is not None else small_acts(seconds, seed, md, first=first_act, busy=[j + 0.6 for j in getattr(m, 'joins', [])])):
            if what == 'sleeve' and not (_arm_free(plan, 'l', t0, side, rail) and _arm_free(plan, 'r', t0, side, rail)): what = 'shift'
            if what == 'chin' and not _arm_free(plan, sd, t0, side, rail): what = 'shift'
            acts.append((t0, what, sd, d))
        m = shift_weight(m, G, acts, seed, amount=0.6 if sway is not None else 1.0)
    return _finish(P, m, xy, face, seconds, seed, md, look, phone, arms_start=arms, rail=rail, plan=plan, acts=acts, base=act.floor_base(base, floor_z), space=space)

def _sit_own(m, P, face, seconds, rng, lean=None, seat=None, edge=0.26, feet=None):
    """everybody sits their own way: each foot a little further out or back and turned, the trunk upright or leaning back
    (lean = degrees back, None = drawn); feet = [(second, side)]: when a foot is put somewhere else (lifted, moved, set
    down; None: one every 5-12 s)"""
    L = P['leg']; m = m.copy(); n = m.n; tt = np.arange(n) / FPS; f = np.array([math.cos(face), math.sin(face), 0.0]); lt = np.array([-f[1], f[0], 0.0])
    def spot(s, base=None):
        sg = 1.0 if s == 'l' else -1.0
        return np.array([rng.uniform(-0.10, 0.07) if base is None else float(np.clip(base[0] + rng.choice([-1, 1]) * rng.uniform(0.05, 0.11), -0.12, 0.11)),
                         sg * rng.uniform(-0.02, 0.05), math.radians(sg * rng.uniform(-3.0, 13.0))])
    cur = {s: spot(s) for s in SIDES}; off = {s: np.tile(cur[s], (n, 1)) for s in SIDES}; lift = {s: np.zeros(n) for s in SIDES}; moves = []
    hang = act.hangs(m); sw = {s: np.zeros(n) for s in SIDES}
    t = rng.uniform(1.0, 5.0) if hang else 1e9
    while t < seconds - 0.5:                                               # legs that hang (a child on an adult seat): now and then they swing a little
        d = rng.uniform(1.8, 3.8); fq = rng.uniform(0.75, 1.05); amp = rng.uniform(7.0, 13.0); u = np.clip((tt - t) / d, 0, 1); env = np.sin(math.pi * u) ** 0.8
        s0 = SIDES[int(rng.integers(0, 2))]; one = rng.random() < 0.3
        for s, ph, a in ((s0, 0.0, 1.0), ('r' if s0 == 'l' else 'l', math.pi + rng.uniform(-0.5, 0.5), 0.0 if one else rng.uniform(0.6, 1.0))):
            sw[s] += a * amp * env * np.sin(2 * math.pi * fq * (tt - t) + ph)
        moves.append((t, s0)); t += d + rng.uniform(3.5, 9.0)
    t = rng.uniform(2.0, 7.0) if not hang else 1e9; todo = [] if hang else sorted(feet or [])
    while t < seconds - 1.0 if feet is None else todo:
        s = SIDES[int(rng.integers(0, 2))]
        if feet is not None: t, s = todo.pop(0)
        new = spot(s, cur[s]); d = rng.uniform(0.6, 0.9); u = ss(np.clip((tt - t) / d, 0, 1))
        off[s] += (new - cur[s])[None] * u[:, None]; lift[s] += 0.022 * np.sin(math.pi * u) ** 1.2; cur[s] = new; moves.append((t, s)); m.con[s][(tt > t) & (tt < t + d)] = 0.0
        t += rng.uniform(5.0, 12.0)
    for s in SIDES:
        if hang: break
        o = off[s]; m.pos['ank_' + s] = m.pos['ank_' + s] + (o[:, :1] * f + o[:, 1:2] * lt) / L + np.array([0, 0, 1.0]) * lift[s][:, None] / L
        for c in ('foot_' + s, 'ball_' + s): m.q[c] = qfix(qmul(qyaw(o[:, 2]), m.q[c]))
    lean = float(rng.choice([0.0, 3.0, 7.0])) if lean is None else float(lean)
    if lean: m = m.add_turn('chest', (0, 1, 0), -lean); m.pos['pelvis'] = m.pos['pelvis'] + f * (0.004 * lean / L)      # the hips slide forward a little as the back goes to the rest
    if hang: m = act.hang_legs(m, P, face, swing=sw, seat=seat, edge=edge)
    m.steps = moves; m.lean = lean
    return m

def _sit_style(m, P, face, style, win=-1.0):
    """one of the ways people sit, written into a seated Motion: 'window' = the trunk leans 7 deg to the window side
    (win: 1 = on their left, -1 = right) and turns a little to it, the head stays more level; 'apart' = feet and knees
    apart; 'crossed' = legs out a little, one ankle over the other; 'upright' = as captured"""
    L = P['leg']; f = np.array([math.cos(face), math.sin(face), 0.0]); lt = np.array([-f[1], f[0], 0.0]); st = getattr(m, 'steps', []); ln = getattr(m, 'lean', 0.0)
    if act.hangs(m) and style in ('apart', 'crossed'): style = None        # legs that hang (a child): the feet are not placed
    if style == 'window':
        m = m.add_turn('chest', (1, 0, 0), -win * 7.0).add_turn('chest', (0, 0, 1), win * 5.0).add_turn('head', (1, 0, 0), win * 3.5)
        m.pos['pelvis'] = m.pos['pelvis'] + lt * (win * 0.012 / L)
    elif style == 'apart':
        m = m.copy()
        for s, sg in (('l', 1.0), ('r', -1.0)):
            m.pos['ank_' + s] = m.pos['ank_' + s] + (lt * sg * 0.075 + f * 0.03) / L; q = qyaw(np.full(m.n, sg * math.radians(9.0)))
            for c in ('foot_' + s, 'ball_' + s): m.q[c] = qfix(qmul(q, m.q[c]))
            m.d['knee_' + s] = _n(qrot(qyaw(np.full(m.n, sg * math.radians(13.0))), m.d['knee_' + s]))
    elif style == 'crossed':
        m = m.copy(); a, b = ('l', 'r') if win < 0 else ('r', 'l'); sb = 1.0 if b == 'l' else -1.0           # b's ankle lies over a's
        m.pos['ank_' + a] = m.pos['ank_' + a] + (f * 0.13 - lt * sb * 0.03) / L
        m.pos['ank_' + b] = m.pos['ank_' + a] + (f * 0.085 + lt * sb * (-0.025) + np.array([0, 0, 0.055])) / L
        for s, yw in ((a, -sb * 6.0), (b, sb * 16.0)):
            q = qmul(qyaw(np.full(m.n, math.radians(yw))), qaxis((0, 1, 0), np.full(m.n, math.radians(-14.0 if s == b else -8.0))))
            for c in ('foot_' + s, 'ball_' + s): m.q[c] = qfix(qmul(qmul(qyaw(np.full(m.n, face)), q), qmul(qyaw(np.full(m.n, -face)), m.q[c])))
    m.steps = st; m.lean = ln
    return m

SEAT_MAX = 1.50     # hip joints over the floor in leg lengths (a child of 5 on a 0.49 m seat: 1.36, an adult on a bar stool: 1.3): higher than this nobody just sits
def sit(P, seat, face, seconds, mood='calm', seed=None, look=None, phone=None, sway=None, floor_z=0.0, lean=None, style=None, bag=None,
        base=None, space=None, edge=0.26, acts=None, acts_on=True, first_act=(0.7, 4.0)):
    """a person sitting and waiting on a seat: seat = world point on the cushion under the hips (as human.sit), face =
    the way they look. Hands rest on the thighs (mood 'phone': one reads a phone; 'window': looks out of look['window']
    most of the time). sway = a Sway: on a moving bus. lean = degrees leaning back (None: drawn from the seed: 0, 3 or 7).
    Each sitter has the feet in their own place and moves one now and then (w.steps).
    style = 'window' (leans to look['window']'s side) | 'apart' (feet and knees apart) | 'crossed' (ankles crossed) | None;
    bag = an object (origin in its middle): it stands on the lap with both hands resting on it.
    Small things happen by themselves (w.acts), the first inside first_act seconds, then every 3-7 s: the seat shifted, a
    foot put elsewhere, a hand along the thigh, the bag pulled in; acts_on=False: none. Directed instead:
    acts=[(second, 'settle' | 'foot' | 'hand' | 'chin' | 'bag', side, seconds)] and look['keys'] (see stand(); also 'lap').
    A raised floor: floor_z=0.30 with the seat as a world point (0.79 for a 0.49 m seat on that floor), or base=(x, y, z)
    with the seat relative to it (act.floor_base). On a bus the figure is parented to: seat and look points are the
    bus's own (space=: act.to_world).
    A child on an adult seat (act.seat_high): sits with the knees at the cushion's front edge (edge = metres from seat
    to that edge), the lower legs hang, the feet are off the floor, and now and then the legs swing a little (w.steps).
        s = waiting.sit(P, seat_point, 0.0, 30.0, mood='phone', seed=2, look=dict(window=(2, 3, 1.3)))"""
    seed = _seed_of(P, seed); rng = np.random.default_rng(seed); src = act.load('wait_114_05').cut(0.0, 10.0)        # (after that the actor bends forward and gets ready to stand)
    if rng.integers(0, 2): src = src.mirror()
    # the actor crosses and stretches the legs (there is room in a studio): on a bus seat both feet stay on the floor
    both = (src.con['l'].min(1) > 0) & (src.con['r'].min(1) > 0)
    for sd in SIDES:
        src.pos['ank_' + sd][:] = np.median(src.pos['ank_' + sd][both], 0); src.con[sd][:] = 1.0
        for c in ('foot_' + sd, 'ball_' + sd): q = src.q[c][both].mean(0); src.q[c][:] = q / np.linalg.norm(q)
        kd = _n(src.d['knee_' + sd][both].mean(0)[None])[0]; src.d['knee_' + sd] = _n(0.25 * src.d['knee_' + sd] + 0.75 * kd)
    n = int((seconds + 0.6) * FPS); m = src.resample(_pingpong(src.n, n, int(rng.integers(0, src.n)), bool(rng.integers(0, 2))).astype(float))
    m.q['head'] = qfix(qnlerp(m.q['spine_03'], m.q['head'], np.full(m.n, 0.35)))
    B = act.floor_base(base, floor_z); B0 = act.floor_base(base); seat_w = (seat[0] + B0[0], seat[1] + B0[1], seat[2] + B0[2])      # the seat in the world; the motion is made relative to B
    seat = (seat_w[0] - B[0], seat_w[1] - B[1], seat_w[2] - B[2])
    hh = act.seat_height(P, seat)                                              # the hip joints over the floor, in leg lengths (0.6-0.85 on a bus seat; a child of 7 on one: about 1)
    if not 0.30 < hh < SEAT_MAX:
        raise ValueError('waiting.sit: the seat is %.2f m over the floor; %s would have the hips at %.2f of the leg length (it works from 0.30 to %.2f, for this figure seats of %.2f-%.2f m). '
                         'Is the seat a world point while the floor is raised? Then give floor_z= (or base=).' % (seat[2], P['char'], hh, SEAT_MAX, *[x * act.Geom(P).leg - 0.11 * act.Geom(P).leg / 0.9 for x in (0.30, SEAT_MAX)]))
    m = act.seat_fit(m, P, seat, face, z_stand=1.03, edge=edge); side = None
    if mood == 'phone' and P.get('ph') is not None: side = phone if phone in SIDES else ('l' if P['ph'].parent_bone.endswith('_l') else 'r')
    todo = [] if not acts_on else list(acts) if acts is not None else seat_acts(seconds, seed, first_act, side, bag is not None)
    if act.hangs(m): todo = [a for a in todo if a[1] != 'foot']
    todo = [a for a in todo if not (a[1] in ('hand', 'chin') and a[2] == side)]
    m = _sit_own(m, P, face, seconds, np.random.default_rng(seed + 53), lean, seat=seat, edge=edge, feet=[(a[0], a[2]) for a in todo if a[1] == 'foot'] if acts_on else None)
    if mood == 'phone' and P.get('ph') is not None: m = _unhunch(m, keep=-2.0, hips=0.0)        # a reader sits back, the head bows
    if style:
        w_ = (look or {}).get('window'); win = -1.0
        if w_ is not None: win = 1.0 if (-(w_[0] - seat_w[0]) * math.sin(face) + (w_[1] - seat_w[1]) * math.cos(face)) > 0 else -1.0
        m = _sit_style(m, P, face, style, win)
    moves = m.steps; m = _sit_acts(m, act.Geom(P), todo, face, seed)
    if sway is not None: m = _ride_sit(m, sway, rng)
    v = qrot(qmul(qinv(qyaw(m.heading())), m.q['spine_03']), np.array([0.0, 0, 1.0])); r_ = -np.degrees(np.arctan2(v[:, 1], v[:, 2]))      # own lean + style + seat shift + sway add up: nobody tips further to a side than about 9 deg
    m = m.add_turn('chest', (1, 0, 0), 9.0 * np.tanh(r_ / 9.0) - r_)
    md = mood if mood in WEIGHTS and mood != 'calm' else ('ride' if sway is not None else 'calm')
    m = breathe(m, seed); m.steps = moves
    ks = looks(P, (seat_w[0], seat_w[1]), face, seconds, seed, md, look, eye_z=seat_w[2] + 0.72 * P['leg'] / 0.9, floor=B[2])
    lk = Look([k[:3] for k in ks], reading=lambda t, ks=ks: ([k for k in ks if k[0] <= t] or [ks[0]])[-1][3] == 'phone', max_down=PHONE_NECK if side else None, space=space); lk.names = ks
    return Waiting(P, m, lk, [], mood, seed, phone_side=side, seated=True, bag=bag, base=B, space=space, acts=todo, gest=[('chin', a[2], a[0], a[0] + CHIN) for a in todo if a[1] == 'chin'])

def talk(Pa, Pb, xy, face, seconds, seed=None, apart=1.05, look=None, calm=0.9, gestures=True, base=None, floor_z=None, space=None):
    """two people who stand and talk: they face each other `apart` metres apart (0.9-1.2), centred on xy; Pa looks along
    face. The two bodies come from ONE captured conversation, so they stay in time with each other; the gestures are
    made smaller by `calm` (0 = as captured). gestures=True: they take turns (waiting.talk_plan); the talker's hand comes
    up from a hanging elbow to between waist and chest and lands on the beats, the head dips with some of them; the
    listener looks at the talker, nods now and then and shifts the weight. (wa.turns = [(from s, to s, who)].) Returns (wa, wb).
        wa, wb = waiting.talk(Pa, Pb, (2.0, 0.5), math.radians(30), 20.0, seed=1);  wa.pose(Pa, t); wb.pose(Pb, t)"""
    seed = _seed_of(Pa, seed); rng = np.random.default_rng(seed); A, B = act.load('wait_18_08'), act.load('wait_19_08'); B_ = act.floor_base(base, floor_z)
    if rng.integers(0, 2): A, B = B, A
    n0 = min(A.n, B.n); n = int((seconds + 0.6) * FPS); idx = _pingpong(n0, n, int(rng.integers(0, n0)), bool(rng.integers(0, 2))).astype(float)
    mir = bool(rng.integers(0, 2)); out = []; acts = []; c, s = math.cos(face), math.sin(face)
    for src in (A, B):
        m = src.mirror() if mir else src
        m = m.resample(idx); h = m.heading(); hm = float(np.median(h)); p = m.pos['pelvis'][:, :2]
        m = m._turn(-(h - hm) * 0.55, p, np.zeros(2))                       # the body turned away less than the actor's
        m = _centre(tone(m)); o = _calm_arms(m, rng); m = m.overlay(o, 'arms', calm)
        for c_ in m.d:
            if c_[:4] in ('palm', 'hand', 'lowe'): m.d[c_] = _n(smooth(m.d[c_], 2.5))      # mixed with the calm arms a palm can turn over in two frames
        m.q['head'] = qfix(qnlerp(m.q['spine_03'], m.q['head'], np.full(m.n, 0.5)))
        v = sum(np.linalg.norm(np.gradient(m.d['lowerarm_' + sd], axis=0), axis=1) for sd in SIDES) * FPS; acts.append(smooth(v[:, None], 45.0)[:, 0]); out.append(m)
    res = []; r3_ = np.random.default_rng(seed + 43); hands = tuple('r' if r3_.random() < 0.75 else 'l' for _ in range(2))
    turns, phr, tnods = talk_plan(seconds, seed, hands) if gestures else ([], ([], []), None)
    for i, (P, m) in enumerate(zip((Pa, Pb), out)):
        sg = -1.0 if i == 0 else 1.0; L = act.Geom(P).leg; m = _straight(m, act.Geom(P))
        if gestures: m = _plumb(m, L)
        m = live_trunk(m, seed + 5 * i, L, 1.1)
        if gestures: m = shift_weight(m, act.Geom(P), small_acts(seconds, seed + 5 * i, 'talk', first=(1.0, 6.5)), seed + 5 * i, amount=0.85)
        pos = (xy[0] + sg * c * apart / 2, xy[1] + sg * s * apart / 2); f = face if i == 0 else face + math.pi
        m = breathe(m, seed + i)._turn(f, (0, 0), (pos[0] / L, pos[1] / L)); other = (Pa, Pb)[1 - i]
        lk_ = dict(look or {}); lk_['near'] = [other]
        ks = looks(P, (pos[0] + B_[0], pos[1] + B_[1]), f, seconds, seed + 3 * i, 'talk', lk_, floor=B_[2]); lk = Look([k[:3] for k in ks], space=space); lk.names = ks
        # nods while the other one talks (gestures more)
        nods = []; r2 = np.random.default_rng(seed + 41 + i); t = r2.uniform(0.5, 2.5)
        while t < seconds:
            j = min(int(t * FPS), n - 1)
            if acts[1 - i][j] > 1.1 * acts[i][j]: nods.append((t, int(r2.integers(1, 4)), r2.uniform(0.07, 0.13)))
            t += r2.uniform(1.8, 4.0)
        if gestures: nods = tnods[i]
        res.append(Waiting(P, m, lk, [], 'talk', seed + i, nods=nods, talk=phr[i], base=B_, space=space)); res[-1].turns = turns
    return tuple(res)
