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

# camera shot start (s) -> place. Desk topics are separate places: the props change, so it is a new scene.
PLACES = [
    (0.00, 'station'), (3.90, 'station'), (5.25, 'station'), (7.15, 'desk:five'), (9.80, 'station'), (11.00, 'station'),
    (12.67, 'station'), (15.00, 'train'), (17.49, 'desk:slips'), (21.30, 'desk:slips'), (24.43, 'desk:rules'),
    (27.70, 'desk:rules'), (33.50, 'stop'), (36.30, 'stop'), (38.23, 'station'), (41.30, 'station'), (43.00, 'station'),
    (45.90, 'station'), (47.87, 'station'), (51.60, 'station'), (53.74, 'station'), (56.10, 'stop'), (61.60, 'stop'),
    (63.90, 'field'), (70.00, 'field'), (77.40, 'bus'), (79.60, 'stop'), (83.00, 'bus'), (84.90, 'desk:3sec'),
    (87.37, 'stop'), (89.20, 'stop'), (93.60, 'stop'), (95.53, 'stop'), (101.80, 'stop'), (106.92, 'station'),
    (113.80, 'desk:fwd'), (115.90, 'station'), (120.00, 'map'), (137.20, 'map'), (145.25, 'station'), (149.93, 'train'),
    (153.40, 'train'), (156.60, 'train'), (159.00, 'desk:batt'), (161.00, 'desk:crack'), (165.24, 'desk:later'),
    (169.30, 'desk:later'), (180.30, 'train'), (184.75, 'desk:pass'), (188.93, 'station'), (193.30, 'station'),
    (197.00, 'station'), (199.30, 'station'), (202.30, 'desk:five2'), (205.83, 'desk:five2'), (212.00, 'stop'),
    (217.30, 'stop'), (221.55, 'desk:kids'), (222.58, 'train'), (226.07, 'train'), (228.90, 'train'), (234.01, 'desk:id'),
    (238.80, 'desk:id'), (241.66, 'desk:slip'), (247.20, 'desk:board'), (251.20, 'desk:board'), (255.00, 'desk:board'),
    (260.90, 'desk:board'), (262.75, 'desk:remind'), (267.26, 'desk:remind'), (270.48, 'desk:remind'), (276.64, 'desk:home'),
    (281.47, 'desk:list'), (288.87, 'desk:list'), (297.47, 'desk:list'), (306.60, 'station'), (310.49, 'desk:kinds'),
    (316.65, 'bus'), (320.39, 'station'), (326.21, 'station'), (328.50, 'desk:card'), (332.93, 'desk:never'),
    (342.80, 'desk:first'), (362.18, 'desk:odboard'), (366.90, 'desk:odboard'), (372.12, 'field'), (378.30, 'station'),
    (384.80, 'station'),
]
DUR = 403.0
FPS = 30

def camera_shots(L, table_frames):
    """split the legacy camera into shots at one-frame jumps (> 0.25 m or > 8 deg or a lens change > 4 mm)"""
    fs = sorted(table_frames); cuts = [fs[0]]
    prev = L(fs[0] / FPS)
    for f in fs[1:]:
        cur = L(f / FPS)
        d0, d1 = prev.tgt - prev.loc, cur.tgt - cur.loc
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(d0 @ d1) / (np.linalg.norm(d0) * np.linalg.norm(d1) + 1e-12)))))
        if np.linalg.norm(cur.loc - prev.loc) > 0.25 or ang > 8 or abs(cur.lens - prev.lens) > 4: cuts.append(f)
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

OVERRIDE = {}          # scene start time -> function(seg, L, oner, cam, a, b, enter, exit) -> a segment (hand-directed)
def ls(x, y, z=0.0): return (x, 800.0 + y, z)          # the Reel 16 station (shots.py LS)
def scene(a):
    def deco(fn): OVERRIDE[a] = fn; return fn
    return deco

@scene(0.0)
def _open_station(seg, L, oner, cam, a, b, enter, exit_):
    """five at the machine -> push in to the tray as she takes the first ticket -> pull back and turn with them to
    the train door: one move (was three shots)"""
    C = cam.F(ls(-4.9, 2.2, 1.55), ls(-0.5, 0.9, 1.0), 30, 4.0, ls(-0.8, 1.0, 1.0), 0.4)
    keys = [(0.0, L(0.0)), (3.0, L(3.0)), (4.25, L(4.4)), (4.95, L(4.95)), (6.2, C), (b - 1 / 30, C.moved(loc=ls(-4.6, 2.0, 1.52)))]
    return seg('station', a, b, oner(keys, even=0.35), enter=enter, exit=exit_, name='station open')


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
        if a in OVERRIDE:
            segs.append(OVERRIDE[a](seg, L, oner, cam, a, b, enter, exit_)); continue
        if len(sh) == 1 and moving_runs(L, a, b) <= 1:
            body = None                                                     # legacy: it already keeps the rules
        elif len(sh) == 1:
            n = 4; ts = [a + (b - a - 1 / FPS) * k / n for k in range(n + 1)]
            body = oner([(t, L(t)) for t in ts])
        else:
            body = oner(scene_keys(L, sh))
        segs.append(seg(p, a, b, body, enter=enter, exit=exit_, name='%s %.2f' % (p, a)))
    return segs
