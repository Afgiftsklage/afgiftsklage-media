# The English long video's camera timeline, built from the legacy camera (camtable.json) and the places below.
#
# 1. The legacy camera is split into its camera shots at every cut (a jump in one frame).
# 2. Each camera shot gets a PLACE (the list below, by start time). Neighbouring shots in the same place are one
#    scene: they become ONE camera segment, a oner that keeps each shot's own framing in its middle and moves from
#    one subject to the next where the cut used to be (Mads 8 Dec: move, don't cut, inside one place).
# 3. A lone shot keeps its legacy camera unless it moved twice (then it becomes a oner through its own framings).
# 4. Between two desk topics (same desk, different props) the camera blurs out and in again (cam.blur_in/out).
# OVERRIDE below replaces the automatic body of a scene where a hand-directed move reads better.
import math
import numpy as np

# camera shot start (s) -> place. Desk topics are separate places: the props change, so it is a new scene. A jump in
# story time at the same set is a new place too (station:tourist, station:buy ...): a cut is fine for a change of time.
# station:log (the machine's log, checked later), stop:third (the same stop with a third child),
# station:help (later, on the way to get help) are new situations.
# station:buy / :app / :either are the two alternatives (machine OR app) and 'either way': a change of situation.
PLACES = [
    (0.00, 'station'), (3.90, 'station'), (5.25, 'station'), (7.15, 'desk:five'), (9.80, 'station'), (11.00, 'station'),
    (12.67, 'station:tourist'), (15.00, 'train'), (17.49, 'desk:slips'), (21.30, 'desk:slips'), (24.43, 'desk:rules'),
    (27.70, 'desk:rules'), (33.50, 'stop'), (36.30, 'stop'), (38.23, 'station'), (41.30, 'station'), (43.00, 'station:phone'),
    (45.90, 'station:phone'), (47.87, 'station:buy'), (51.60, 'station:app'), (53.74, 'station:either'), (56.10, 'stop'), (61.60, 'stop'),
    (63.90, 'field'), (70.00, 'field'), (77.40, 'bus'), (79.60, 'stop'), (83.00, 'bus'), (84.90, 'desk:3sec'),
    (87.37, 'stop'), (89.20, 'stop'), (93.60, 'stop'), (95.53, 'stop:spin'), (101.80, 'stop:spin'), (106.92, 'station'),
    (113.80, 'desk:fwd'), (115.90, 'station'), (120.00, 'map'), (137.20, 'map'), (145.25, 'station'), (149.93, 'train'),
    (153.40, 'train'), (156.60, 'train'), (159.00, 'desk:batt'), (161.00, 'train:crack'), (165.24, 'desk:later'),
    (169.30, 'desk:later'), (174.99, 'desk:copies'), (180.30, 'train'), (184.75, 'desk:pass'), (188.93, 'station'), (193.30, 'station:five'),
    (197.00, 'station:five'), (199.30, 'station:log'), (202.30, 'desk:five2'), (205.83, 'desk:five2'), (212.00, 'stop'),
    (217.30, 'stop'), (221.55, 'desk:kids'), (222.58, 'train'), (226.07, 'train'), (228.90, 'station:off'), (234.01, 'desk:id'),
    (238.80, 'desk:id'), (241.66, 'desk:slip'), (247.20, 'desk:board'), (251.20, 'desk:board'), (256.40, 'desk:board'),
    (262.75, 'desk:remind'), (267.26, 'desk:remind'), (270.48, 'desk:remind'), (276.64, 'desk:home'),
    (281.47, 'desk:list'), (288.87, 'desk:list'), (297.47, 'desk:list'), (306.60, 'station'), (310.49, 'desk:kinds'),
    (316.65, 'bus'), (320.39, 'station'), (326.21, 'station:help'), (328.50, 'desk:card'), (332.93, 'desk:never'), (340.14, 'desk:counts'),
    (342.80, 'desk:first'), (362.18, 'desk:odboard'), (366.90, 'desk:odboard'), (372.12, 'field'), (378.30, 'station'),
    (384.80, 'station'),
]
DUR = 403.0
FORCE = {9988, 10204}  # frames with a small legacy cut under the thresholds (332.93: wk_card's 750/125 desk -> wk_never, since its framing moved right; 340.13: wk_never -> od_first desk topic)
FPS = 30

def camera_shots(L, table_frames):
    """split the legacy camera into shots at one-frame jumps (> 0.25 m or > 8 deg or a lens change > 4 mm)"""
    fs = sorted(table_frames); cuts = [fs[0]]
    prev = L(fs[0] / FPS)
    for f in fs[1:]:
        cur = L(f / FPS)
        d0, d1 = prev.tgt - prev.loc, cur.tgt - cur.loc
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(d0 @ d1) / (np.linalg.norm(d0) * np.linalg.norm(d1) + 1e-12)))))
        if np.linalg.norm(cur.loc - prev.loc) > 0.25 or ang > 8 or abs(cur.lens - prev.lens) > 4 or f in FORCE: cuts.append(f)
        prev = cur
    out = []
    for a, b in zip(cuts, cuts[1:] + [fs[-1] + 1]):
        out.append((a / FPS, b / FPS))
    return out

def place_of(t):
    return min(PLACES, key=lambda p: abs(p[0] - t))[1]

def moving_runs(L, a, b, step=1):
    """how many separate moves the legacy camera makes in [a, b) (same thresholds as cam.check)"""
    fr = [L(a + k / FPS) for k in range(0, max(2, int(round((b - a) * FPS))), step)]
    mv = []
    for p, q in zip(fr, fr[1:]):
        d0, d1 = p.tgt - p.loc, q.tgt - q.loc
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(d0 @ d1) / (np.linalg.norm(d0) * np.linalg.norm(d1) + 1e-12))))) * FPS / step
        mv.append(ang > 4.0 or np.linalg.norm(q.loc - p.loc) * FPS / step > 0.06 or abs(q.lens - p.lens) * FPS / step > 4.0)
    runs, cur = [], None
    for k, m in enumerate(mv):
        if m and cur is None: cur = k
        if not m and cur is not None:
            if k - cur >= 3: runs.append((cur, k))
            cur = None
    if cur is not None and len(mv) - cur >= 3: runs.append((cur, len(mv)))
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < 0.25 * FPS: merged[-1] = (merged[-1][0], r[1])
        else: merged.append(r)
    return len(merged)

def scene_keys(L, shots):
    """oner keys for a scene made of several legacy shots: the scene's first and last framing, and each shot's own
    framing at its middle. The camera travels from one to the next without stopping (one move), easing only at the
    scene's start and end."""
    a0, b1 = shots[0][0], shots[-1][1] - 1 / FPS
    keys = [(a0, L(a0))]
    for i, (a, b) in enumerate(shots):
        m = (a + b) / 2
        if i == 0: m = a + (b - a) * 0.6
        if i == len(shots) - 1: m = a + (b - a) * 0.4
        keys.append((m, L(m)))
    keys.append((b1, L(b1)))
    return keys

# MATCH CUTS on the case object (Mads 17 Dec 2026, Reel 20's card -> desk cut): the outgoing scene ends pushing in until
# the object fills the frame; the next scene opens on the same object, the same size and spot, and pulls out in one
# decelerating move. cut time -> (time of the outgoing framing, time of a framing of the object in the next scene,
# distance from the object at the cut (m), lens at the cut (mm), push-in s, pull-out s). The surface is the legacy
# camera's focus point and the push runs along the legacy camera's own line, so both halves line up on screen.
MATCH = {
    # her phone: the trip planner at the station (r3_plan) -> the same phone in her hand on the train, battery low
    # (r4_batt, new chapter). Same over-the-shoulder rig on both sides (camtable: D 0.89 m, 46 mm). Mads 6 Dec: the two
    # phone close-ups ran into each other with no transition; this joins them through the phone.
    149.93: (149.90, None, 0.25, 30.0, 0.7, 1.5),
}
# where the object sits on the far side: tB None = the same person in the same pose a frame later, standing somewhere
# else (the station -> the train carriage), so the phone is mapped by her move: (who, face) before -> (who, face) after
# (shots.py sh_r3_plan / sh_r4_batt). Exact, where a later framing of the phone would have her weight shifted.
def _ls(x, y, z=0.0): return (x, 800.0 + y, z)          # the Reel 16 station (shots.py LS)
RIG = {149.93: ((_ls(-1.2, 1.9), -math.pi / 2 + 0.5), (_ls(1.6, -1.55, 0.06), math.pi - 0.15))}
def _rig_map(t_cut, p, vec=False):
    (w0, f0), (w1, f1) = RIG[t_cut]; a = f1 - f0; c, s_ = math.cos(a), math.sin(a)
    v = np.array(p, float) - (0 if vec else np.array(w0, float))
    v = np.array([c * v[0] - s_ * v[1], s_ * v[0] + c * v[1], v[2]])
    return tuple(v if vec else v + np.array(w1, float))
def match_presets(L, cam, t_cut):
    """(exit for the scene ending at t_cut, enter for the one starting there)"""
    tA, tB, d, lens, din, dout = MATCH[t_cut]
    def sn(t):
        f = L(t); n = np.array(f.loc) - np.array(f.focus); return tuple(f.focus), tuple(n / np.linalg.norm(n))
    sA, nA = sn(tA)
    if tB is None: sB, nB = _rig_map(t_cut, sA), _rig_map(t_cut, nA, vec=True)
    else: sB, nB = sn(tB)
    return (cam.through_in(sA, nA, dur=din, end_dist=d, lens=lens),
            cam.through_out(sB, nB, dur=dout, start_dist=d, lens=lens))

OVERRIDE = {}          # scene start time -> function(seg, L, oner, cam, a, b, enter, exit) -> a segment (hand-directed)
def ls(x, y, z=0.0): return (x, 800.0 + y, z)          # the Reel 16 station (shots.py LS)
def scene(a):
    def deco(fn): OVERRIDE[a] = fn; return fn
    return deco

@scene(0.0)
def _open_station(seg, L, oner, cam, a, b, enter, exit_):
    """five at the machine, the tickets print -> the camera eases back and up, turning with them to the train door:
    one move (was three shots). The tray close-up is left to the 'why' scene (9.8 s), where the four tickets are the
    reveal; flying into the tray here meant a near-whip turn (frame check: tickets popping at 4.1 s)."""
    # 22 Dec 2026 (swarm A, the hook frame): the old first framing (L(0), 30 mm from the platform edge into the
    # machine) had one of the five in frame and two cut by the right edge, and the pan left the tray before she took
    # the ticket. Now: all five and the machine in one 3/4 frame (machine left third, the nearest friend as the soft
    # foreground), a slow drift while the tickets print and she takes the first one (4.0 s), then ONE follow move:
    # pan right and crane up with them to the open door, ending on her with the ticket and the door (meaning:
    # follow = we are with them as they get on). Pan ~25 deg over 2.8 s.
    A = cam.F(ls(-6.2, 1.6, 1.6), ls(-2.6, 3.75, 1.02), 32, 4.0, ls(-3.0, 4.2, 1.1), 0.4)
    A1 = cam.F(ls(-6.12, 1.45, 1.66), ls(-2.55, 3.65, 1.0), 32, 4.0, ls(-3.1, 4.4, 1.0), 0.4)   # drift: a little parallax
    C = cam.F(ls(-6.0, 1.0, 2.1), ls(-1.55, 2.1, 0.95), 32, 4.5, ls(-1.8, 2.7, 1.0), 0.4)
    keys = [(0.0, A), (5.1, A1), (b - 1 / 30, C)]
    return seg('station', a, b, oner(keys, even=0.2), enter=enter, exit=exit_, name='station open')


def _props():
    """real machines on (props=1, the default; plain python without Blender: on)"""
    import sys
    k = sys.modules.get('kit')
    return k is None or k.K.get('props', 1) >= 1

@scene(9.80)
def _why_tray(seg, L, oner, cam, a, b, enter, exit_):
    """the train leaves without them -> push along the platform to the machine tray: four tickets still in it.
    A long lens from 2.4 m instead of flying the camera 7 m into the tray (one move)."""
    if _props():     # the real machine's open tray (hum_en.real_machine): 0.42 m wide, so the camera comes 30 % closer
        T = cam.F(ls(-2.16, 3.73, 0.99), ls(-3.42, 4.81, 0.70), 70, 4.0, ls(-3.42, 4.81, 0.70), 0.25)
        end = ls(-2.27, 3.83, 0.98)
    else:
        T = cam.F(ls(-1.6, 3.2, 1.2), ls(-3.4, 4.75, 0.78), 70, 2.8, ls(-3.4, 4.75, 0.78), 0.25)
        end = ls(-1.75, 3.35, 1.18)
    keys = [(a, L(a)), (10.45, L(10.45)), (11.9, T), (b - 1 / 30, T.moved(loc=end))]
    return seg('station', a, b, oner(keys, even=0.2), enter=enter, exit=exit_, name='station why')

@scene(38.23)
def _stairs_gate(seg, L, oner, cam, a, b, enter, exit_):
    """people come down the stairs, she is first; the camera sinks from platform height to the floor as she walks
    through the gate that isn't there (one move, was a side view of the stairs + a cut to the floor)"""
    S0 = cam.F(ls(2.2, 3.6, 2.2), ls(-1.0, 10.5, 1.7), 26, 5.0, ls(-1.0, 10.0, 1.4), 0.45)
    B = L(42.5)
    B1 = B.moved(loc=ls(1.75, 4.4, 0.95))
    keys = [(a, S0), (41.6, B1), (b - 1 / 30, B)]
    return seg('station', a, b, oner(keys, even=0.25), enter=enter, exit=exit_, name='station stairs')

@scene(43.00)
def _phone_board(seg, L, oner, cam, a, b, enter, exit_):
    """later, at the platform edge: push in over her shoulder to the ticket on her phone, then the camera stays at her
    shoulder, eases back, widens and turns with her as she gets on (one move, was two shots)"""
    import numpy as np
    P = L(44.6)
    d = np.array(P.tgt) - np.array(P.loc); d = d / np.linalg.norm(d)
    E1 = P.moved(loc=tuple(np.array(P.loc) + 0.03 * d))
    # swarm A 22 Dec: E2 was 0.8 m behind her head, so the walk-off frames (46-47 s) were the back of her head filling
    # the left third; now the camera eases further back and up, and she steps in through the door as a whole figure
    E2 = cam.F(ls(-1.55, 2.6, 1.95), ls(0.15, -0.75, 1.0), 32, 3.5, ls(0.2, -0.8, 1.0), 0.4)   # eases back and up as she walks off to the right
    keys = [(a, L(a)), (44.6, P), (45.55, E1), (b - 1 / 30, E2)]
    return seg('station:phone', a, b, oner(keys, even=0.15), enter=enter, exit=exit_, name='station phone board')

@scene(56.10)
def _check_in(seg, L, oner, cam, a, b, enter, exit_):
    """she checks in over her shoulder -> the camera stays on the phone until the thumb has pressed (58.1 to 58.5 s), then draws back
    in one move to her and the bus. 26 Dec 2026: the automatic body was already on its way at 57.5, and "Check in", the thumb
    and the whole phone were out of the picture from 58.0 to 58.9 s, over empty road."""
    import numpy as np
    P = L(58.3); n = np.array(P.loc) - np.array(P.focus); n = n / np.linalg.norm(n)
    P1 = P.moved(loc=tuple(np.array(P.loc) + 0.03 * n))
    M = cam.F((4.21, -5.35, 1.78), (2.915, -3.554, 1.136), 44, 3.0, (3.022, -3.728, 1.146), 0.3)
    keys = [(a, L(a)), (58.1, P), (58.75, P1), (60.9, M), (b - 1 / 30, L(b - 1 / 30))]
    return seg('stop', a, b, oner(keys, even=0.15), enter=enter, exit=exit_, name='stop check in')

@scene(87.37)
def _app_fails(seg, L, oner, cam, a, b, enter, exit_):
    """the app fails over her shoulder -> the camera eases back and up as she steps back and the bus leaves, ending on
    her and the departure sign together (one move, was three shots: phone, wide, sign)"""
    import numpy as np
    P = L(88.6)                                  # the pushed-in over-the-shoulder framing: the error is readable at once
    away = np.array([1.84, -3.5, 0.13]); away = away / np.linalg.norm(away)
    P1 = P.moved(loc=tuple(np.array(P.loc) + 0.05 * away))
    E = cam.F((5.3, -8.0, 1.85), (3.6, -4.1, 1.55), 40, 4.0, (3.9, -4.2, 1.6), 0.35)
    M = cam.F((4.3, -6.0, 1.8), (2.5, -4.3, 1.25), 40, 4.0, (2.5, -4.4, 1.2), 0.35)    # keeps her in frame as she steps back
    keys = [(a, P), (88.9, P1), (90.9, M), (b - 1 / 30, E)]
    return seg('stop', a, b, oner(keys, even=0.35), enter=enter, exit=exit_, name='stop app fails')

@scene(33.50)
def _stop_ready(seg, L, oner, cam, a, b, enter, exit_):
    """the bus pulls in -> one even push from the wide to over her shoulder, landing on the ticket (was a hold then a rush)"""
    keys = [(a, L(a + 0.05)), (37.0, L(37.0)), (b - 1 / 30, L(b - 1 / 30))]
    return seg('stop', a, b, oner(keys, even=0.7), enter=enter, exit=exit_, name='stop ready')

@scene(149.93)
def _phone_dies(seg, L, oner, cam, a, b, enter, exit_):
    """out of her phone to the carriage -> over her shoulder to the phone; the camera stays there while it dies and she taps the dark screen
    twice (156.4 and 156.8 s), and draws back and up to the inspector as she looks up at him (157.0 s). 26 Dec 2026: the automatic body was
    on its way at 156 and both taps were below the picture."""
    P = L(155.8); W, E = L(151.99), L(158.5); n = np.array(P.loc) - np.array(P.focus); near = P.moved(loc=tuple(np.array(P.loc) + 0.03 * n / np.linalg.norm(n)))
    def mix(k, A=W, B=P): return A.moved(**{q: tuple(np.array(getattr(A, q)) * (1 - k) + np.array(getattr(B, q)) * k) for q in ('loc', 'tgt', 'focus')}, lens=A.lens * (1 - k) + B.lens * k)
    keys = [(a, L(a)), (151.6, W), (153.0, mix(0.5)), (154.2, mix(0.9)), (155.1, mix(0.99)), (156.0, P), (156.9, near), (157.3, mix(0.1, near, E)), (158.5, E), (b - 1 / 30, L(b - 1 / 30))]
    return seg('train', a, b, oner(keys, even=0.1), enter=enter, exit=exit_, name='train phone dies')

@scene(378.30)
def _end_board(seg, L, oner, cam, a, b, enter, exit_):
    """check in on the platform over her shoulder -> the camera lifts over her head as she walks to the train, and on
    up to the high wide as it leaves (one move; the auto version swept through her head at 386 s)
    F-ending 22 Dec: it held her phone only to 383.9 and was already rising at 0.7 m/s when the tick came up (384.06);
    the speed also dipped at M1 (0.99 -> 0.81 -> 1.18 m/s, a hitch).
    26 Dec 2026: from L(a) her shoulder hid "Check in" and the thumb as she pressed (381.3), and the tick had left the
    picture at 384.4. Now a little higher and further round to the side, almost still (< 0.1 m/s) until the tick is up,
    then one smooth rise from 384.7 (peak 1.3 m/s at 388.0) that dies away to the hold at 403."""
    M1 = cam.F(ls(-1.55, 2.2, 2.7), ls(-0.6, 0.6, 0.9), 26, 5.0, ls(-0.8, 1.0, 1.0), 0.4)    # up off her shoulder, above the heads
    M2 = cam.F(ls(1.2, 3.6, 2.9), ls(-0.4, 0.6, 1.0), 26, 5.0, ls(-0.3, 0.8, 1.0), 0.4)
    G = lambda m: cam.F((-1.685 - 0.61 * m, 801.724 + 0.01 * m, 1.750 + 0.74 * m), (-1.170, 801.716, 1.126), 47, 2.4, (-1.150, 801.680, 1.085), 0.2)
    g = G(0.06); up = g.moved(**{q: tuple(0.88 * np.array(getattr(g, q)) + 0.12 * np.array(getattr(M1, q))) for q in ('loc', 'tgt', 'focus')}, lens=45)
    keys = [(a, G(0.06)), (381.3, G(0.02)), (383.2, G(0.02)), (384.2, g), (385.0, up), (386.8, M1), (389.4, M2), (b - 1 / 30, L(b - 1 / 30))]
    return seg('station', a, b, oner(keys, even=0.25), enter=enter, exit=exit_, name='station end')

def build(seg, L, oner, cam, table_frames=None):
    shots = camera_shots(L, table_frames)
    scenes = []
    for a, b in shots:
        p = place_of(a)
        if scenes and scenes[-1][0] == p: scenes[-1][1].append((a, b))
        else: scenes.append([p, [(a, b)]])
    segs = []
    for i, (p, sh) in enumerate(scenes):
        a, b = sh[0][0], min(DUR, sh[-1][1])
        prevp = scenes[i - 1][0] if i else None; nextp = scenes[i + 1][0] if i + 1 < len(scenes) else None
        enter = cam.blur_out() if (prevp or '').startswith('desk') and p.startswith('desk') else None
        exit_ = cam.blur_in() if (nextp or '').startswith('desk') and p.startswith('desk') else None
        mk = [k for k in MATCH if abs(k - a) < 0.05]
        if mk: enter = match_presets(L, cam, mk[0])[1]
        mk = [k for k in MATCH if abs(k - b) < 0.05]
        if mk: exit_ = match_presets(L, cam, mk[0])[0]
        ov = [k for k in OVERRIDE if abs(k - a) < 0.05]
        if ov:
            segs.append(OVERRIDE[ov[0]](seg, L, oner, cam, a, b, enter, exit_)); continue
        if len(sh) == 1 and moving_runs(L, a, b) <= 1:
            body = None                                                     # legacy: it already keeps the rules
        elif len(sh) == 1:
            n = 4; ts = [a + (b - a - 1 / FPS) * k / n for k in range(n + 1)]
            body = oner([(t, L(t)) for t in ts])
        else:
            body = oner(scene_keys(L, sh))
        segs.append(seg(p, a, b, body, enter=enter, exit=exit_, name='%s %.2f' % (p, a)))
    return segs