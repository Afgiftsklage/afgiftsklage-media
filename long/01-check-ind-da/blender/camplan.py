# camplan.py : the Danish video's camera rules on top of each shot's own camera (10 Dec 2026, PR 19 method).
#
# Mads's rules (pipeline3d/blender/CAMERA.md, pc-queue/BRIEF-CHECKLIST.md): one eased move per shot, never a cut
# inside one place, and transitions between places made by the camera. The shots in shots.py keep their own camera
# code; this file only says
#   PLACE    where each render id is (cuts between two different places are fine)
#   BOUNDS   how the camera crosses a cut that stays in one place: 'through' (push into the paper / phone on the desk
#            until it fills the frame, out of the next one) or 'blur' (focus melts to soft shapes, the next shot comes
#            sharp) for a new topic or story in the same room
#   INCUTS   the same for cuts INSIDE one render id
# and apply() bends the shot's own camera into those transitions. Pure python (no bpy): tools/camaudit.py reads the
# same tables to check the camera dump (shots.py -- motion) against the rules.
import math, json, os
_TL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'remotion', 'src', 'timeline.json')
CUE = json.load(open(_TL))['cues'] if os.path.exists(_TL) else {}

DESK = 'desk'; BUS = 'bus inside'; STREET = 'street'; STAGE216 = 'stage 216'; STAGE100 = 'stage 100'
PLACE_HINTS = [   # (test on the camera position, place); first match wins
    (lambda p: p[1] < -380, DESK), (lambda p: 180 < p[1] < 215, BUS), (lambda p: -25 < p[1] < 5, STREET),
    (lambda p: -230 < p[1] < -195 and p[0] > 30, STAGE100), (lambda p: -230 < p[1] < -195, STAGE216),
    (lambda p: 580 < p[1] < 620, 'train'), (lambda p: 390 < p[1] < 420, 'metro'), (lambda p: 300 < p[1] < 330, 'station')]
def place_of(p):
    for f, n in PLACE_HINTS:
        if f(p): return n
    return 'elsewhere'

# cuts between two render ids that stay in one place, and how the camera crosses them
BOUNDS = {
    # empty desk -> empty desk (the chapter card is a Remotion overlay): no cut at all, the camera carries on
    ('log2', 'card3'): 'cont', ('card3', 'slips3'): 'cont', ('card4', 'kort4'): 'cont', ('card8', 'pend8'): 'cont',
    ('card9', 'price9'): 'cont', ('write10', 'reason10'): 'cont',
    # the same phone on the desk, new screen: out of one screen into the next
    ('form10', 'write10'): 'through',
    # the desk changes (things appear or go) or a new chapter starts: a focus blur bridges it
    ('price9', 'card10'): 'blur', ('card10', 'route10'): 'blur', ('site10', 'form10'): 'blur', ('gaeld10', 'card11'): 'blur',
    # a new number on the same stage, a new story in the same bus
    ('movia10', 'dsb10'): 'blur', ('dsb10', 'not10'): 'blur',
    ('caseC', 'caseD'): 'blur', ('caseD', 'why3'): 'blur', ('cmp4.L', 'late4'): 'blur',
    ('won4', 'lost4'): 'blur', ('lost4', 'tips4'): 'blur', ('no2b', 'yes2'): 'blur',
    # a triptych opening or closing: the split itself is the transition (the full frame becomes a pane)
    ('buy5', 'tri5.bus'): 'layout', ('tri5.bus', 'land5'): 'layout', ('tri11.bus', 'bus11'): 'layout',
}
# cuts inside one render id that stay in one place: rid -> [(time in s, kind)]
INCUTS = {   # times = the first frame of the new camera (from the motion dump, 10 Dec; from chapter 4 on moved with their
             # shot by the two 22 Dec re-voices: +1.18 s, dead6 +1.14 s; each shot moved as a whole, no re-voiced line inside)
    'rule2': [(29.40, 'blur')], 'log2': [(38.333, 'blur'), (40.833, 'blur')], 'land5': [(197.4, 'blur')],
    'caseD': [(86.333, 'blur')], 'won4': [(160.533, 'blur'), (163.633, 'blur')], 'tips4': [(180.1, 'blur')],
    'dead6': [(210.567, 'blur')],
    'field3': [(round(math.floor((CUE.get('fMetro', 1.0) - 0.9) * 30 + 1e-6) / 30, 3), 'blur')],   # C['fMetro'] - 0.9 on a frame (shots.py field_cam switches back to the wide here)
    # her phone ("Checket ind") fills the frame; the slip that lands on that frame fills it in the same spot (review B3.1)
    'hook': [(round(CUE.get('slip1', 0) + 0.07, 3), 'match', 'phone:in_you', 'slip0', 0.9, 1.4)],
    # her phone goes dark in her hand; the same phone lies dark on the desk, then the slip lands beside it (B3.4)
    # (at x 500 px on both sides, where her phone already sits: the panel on the right stays clear of it)
    'fyn6': [(round(CUE.get('paid6', 0) - 1.6, 3), 'match', 'phone:in_you', 'dkscr', 0.9, 1.4, 500)],
    'tri1.bus': [(20.067, 'blur')],      # point of view while boarding -> the platform view as the vehicle leaves (shots.py tri_pane)
}

# where the camera goes 'through' on each desk shot: surface point (relative to the desk origin) and its normal
SURF = {'form10': ((-0.28, 0.0, 0.026), (0.0, 0.0, 1.0)), 'write10': ((-0.28, 0.0, 0.026), (0.0, 0.0, 1.0))}   # the desk phone's screen
DESK_SURF = ((0.0, 0.0, 0.01), (0.0, 0.0, 1.0))

T_IN, T_OUT = 0.5, 0.6          # transition lengths (s): into the paper / blur, out of it
CLIP = 0.32                     # stop 0.32 m off the surface: beyond the clip start (0.1) and kit's nearest focus (0.3)
THROUGH_LENS = 80.0             # long lens there, so a phone screen or a slip fills the 16:9 frame (13.5 cm wide)

def _v(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def _sub(a, b): return tuple(x - y for x, y in zip(a, b))
def _len(a): return math.sqrt(sum(x * x for x in a))
def _ein(u): return u ** 3
def _eout(u): return 1 - (1 - u) ** 3
def _eio(u): return u * u * (3 - 2 * u)
def _cl(x): return max(0.0, min(1.0, x))
def _eleave(k):
    """k 1 -> 0 on the way out of a transition: leaves softly, then settles. _eout(k) (until 23 Dec) was fastest in its last frame
    and stopped dead there: the camera came out of the phone at 16 cm a frame and stood still in the next (write10, 338.30 s)"""
    return max(0.0, 1.0 - (1.0 - k) ** 1.5) ** 2.5

def neighbours(order):
    """{rid: (previous rid, next rid)} in playing order (one pane per triptych: the .bus / .L pane carries the cut)"""
    seq = [r for r in order if not r.endswith(('.train', '.metro', '.R'))]
    return {r: (seq[i - 1] if i else None, seq[i + 1] if i + 1 < len(seq) else None) for i, r in enumerate(seq)}

def _through(cam, surf, k, entering):
    """bend cam (loc, tgt, lens, fstop, focus, shake, ...) towards a framing CLIP above the surface, by k"""
    (s, n) = surf
    end = (tuple(si + ni * CLIP for si, ni in zip(s, n)), tuple(s), THROUGH_LENS, cam[3], tuple(s), 0.0)
    w = _eleave(k) if entering else _ein(k) ** 0.8
    loc = _v(cam[0], end[0], w)
    tgt = _v(cam[1], end[1], min(1.0, w * 1.6))     # the aim settles on the surface first, so it stays in frame
    foc = _v(cam[4], end[4], w)
    # looking straight down, "up" is whichever way the aim leans: the picture turned 54 degrees into the phone, stood upright for the
    # one frame of the cut and came out at 61. The phone (top towards +y) stays upright all the way (23 Dec)
    LEVEL[0] = ((0.0, 1.0, 0.0), w, 0.0, _eio(_cl(w / 0.12)))
    return (loc, tgt, cam[2] + (THROUGH_LENS - cam[2]) * w, cam[3], foc, cam[5] * (1 - w)) + tuple(cam[6:])

def _blur(cam, k):
    """focus slides to 0.3 m in front of the lens and the aperture opens: the place melts by k = 1. The focus
    distance moves in dioptres (1/d), so the blur grows evenly instead of only in the last few frames"""
    d = _sub(cam[1], cam[0]); l = _len(d) or 1.0
    d0 = max(0.3, _len(_sub(cam[4], cam[0]))); w = _eio(k)
    df = 1.0 / ((1 - w) / d0 + w / 0.3)
    foc = tuple(c + x / l * df for c, x in zip(cam[0], d))
    return (cam[0], cam[1], cam[2], cam[3] + (1.2 - cam[3]) * w, foc, cam[5]) + tuple(cam[6:])

def _blendcam(A, B, w):
    """camera tuple A -> B by w (position, aim as a direction, lens, f-stop, focus); B's extras (shake, jolt) kept"""
    loc = _v(A[0], B[0], w)
    da = _sub(A[1], A[0]); db = _sub(B[1], B[0]); la, lb = _len(da), _len(db)
    d = _v(tuple(x / la for x in da), tuple(x / lb for x in db), w); ld = _len(d) or 1.0
    tgt = tuple(l + x / ld * (la + (lb - la) * w) for l, x in zip(loc, d))
    return (loc, tgt, A[2] + (B[2] - A[2]) * w, A[3] + (B[3] - A[3]) * w, _v(A[4], B[4], w), B[5]) + tuple(B[6:])
def _eio5(u): return u ** 3 * (u * (6 * u - 15) + 10)
CONT_MAX = 3.0                  # a carried-on camera reaches the new shot's own path within 3 s (or 85 % of the shot)

def cont_prev(rid, order):
    """the render id whose last framing this one carries on from, or None"""
    prv = neighbours(order).get(rid, (None, None))[0]
    return prv if BOUNDS.get((prv, rid)) == 'cont' else None

def surface(rid, DO):
    s, n = SURF.get(rid, DESK_SURF)
    return (tuple(DO[i] + s[i] for i in range(3)), n)

# MATCH CUTS on the case object (Mads 17 Dec 2026; review 22 Dec B3): the end of A pushes in until the object (her phone
# screen, a slip) fills the frame; B opens on its own object filling the frame in the same spot, the same way up, and pulls
# out in one move to its own framing. Sizes match by height (both objects are portrait): the camera stands
# d = height * lens / (MATCH_FILL * 20.25 mm) off the surface (20.25 mm = the 36 mm sensor's 16:9 height), as in
# Reel 20 (FILL 0.92), with the shot's own lens (a dolly), longer only where the camera would stand nearer than MATCH_NEAR.
# shots.py hands apply() msurf(name, cam) -> (centre, normal, up, height) of the named object as posed this frame, and
# turns the camera about its axis by LEVEL so the object's top is the picture's top.
MATCH_FILL = 0.92
MATCH_NEAR = 0.36               # the kit camera focuses no closer than 0.3 m: a phone screen at 0.17 m (her POV lens) was soft
M_IN, M_OUT = 0.8, 1.3          # default push in (s, accelerating into the cut) and pull out (s, decelerating)
# (rid A, rid B) -> (object out, object in, push s, pull s[, x px]) for BOUNDS kind 'match'; INCUTS take (t, 'match', same)
MATCH = {}
# Tried on 22 Dec and dropped: why3 -> field3 (the passenger into one of the 253) and field10 -> gaeld10 (a red late
# check-in into the slip). The field is packed, so near pawns block the view and one pawn never fills the frame alone;
# those two cuts stay as they were. slips3 -> caseA and the cuts between the cases (review B3.2) don't fit either: each
# case opens wide on the street with the phone at the ear or too small to read.
LEVEL = [None]                  # (up, weight, lens shift, weight of the levelling) for this frame, or None. On the way out the
                                # levelling holds until the move is nearly done: by w alone phone and slip leant 13 degrees (fyn6 225.9)

def _match(cam, surf, k, entering, spot=960):
    """bend cam towards the framing where the object fills the frame, by k (1 = filled, the cut)"""
    c, n, up, h = surf
    lens = max(cam[2], MATCH_NEAR * MATCH_FILL * 20.25 / h)     # never closer than MATCH_NEAR: a longer lens instead
    d = h * lens / (MATCH_FILL * 20.25)
    end = tuple(ci + ni * d for ci, ni in zip(c, n))
    w = _eleave(k) if entering else _ein(k) ** 0.7
    loc = _v(cam[0], end, w)
    tgt = _v(cam[1], tuple(c), min(1.0, w * 1.5))
    foc = _v(cam[4], tuple(c), w)
    LEVEL[0] = (tuple(up), w, (960 - spot) / 1920.0, _eio(_cl(w / 0.12)) if entering else w)    # + the lens shift that puts the object at x = spot px
    return (loc, tgt, cam[2] + (lens - cam[2]) * w, cam[3], foc, cam[5] * (1 - w)) + tuple(cam[6:])

def apply(rid, t, a, b, cam, order, DO=(0.0, 0.0, 0.0), prev_end=None, msurf=None):
    """the shot's own camera tuple -> the camera with this file's transitions"""
    key = rid.rsplit('.', 1)[0] + '.bus' if rid.endswith(('.train', '.metro')) else rid.replace('.R', '.L') if rid.endswith('.R') else rid
    prv, nxt = neighbours(order).get(key, (None, None))
    cam = tuple(cam); LEVEL[0] = None
    mo = MATCH.get((key, nxt)) if BOUNDS.get((key, nxt)) == 'match' else None
    if mo and msurf is not None and t >= b - mo[2]:
        cam = _match(cam, msurf(mo[0], cam), _cl((t - (b - mo[2])) / mo[2]), False, *mo[4:5])
    mi = MATCH.get((prv, key)) if BOUNDS.get((prv, key)) == 'match' else None
    if mi and msurf is not None and t < a + mi[3]:
        cam = _match(cam, msurf(mi[1], cam), 1 - _cl((t - a) / mi[3]), True, *mi[4:5])
    kin = BOUNDS.get((key, nxt)); kout = BOUNDS.get((prv, key))
    if kin in ('through', 'blur') and t >= b - T_IN:
        k = _cl((t - (b - T_IN)) / T_IN)
        cam = _through(cam, surface(key, DO), k, False) if kin == 'through' else _blur(cam, k)
    if kout == 'cont' and prev_end is not None:
        d = min(CONT_MAX, 0.85 * (b - a))
        cam = _blendcam(tuple(prev_end), cam, _eio5(_cl((t - a) / d)))
    elif kout in ('through', 'blur') and t < a + T_OUT:
        k = _cl((t - a) / T_OUT)
        cam = _through(cam, surface(key, DO), 1 - k, True) if kout == 'through' else _blur(cam, 1 - k)
    for it in INCUTS.get(key, ()):
        tc, kind = it[:2]
        if kind == 'match':
            if msurf is None: continue
            ti, to = (it[4], it[5]) if len(it) > 5 else (M_IN, M_OUT)
            if tc - ti <= t < tc: cam = _match(cam, msurf(it[2], cam), _cl((t - (tc - ti)) / ti), False, *it[6:7])
            elif tc <= t < tc + to: cam = _match(cam, msurf(it[3], cam), 1 - _cl((t - tc) / to), True, *it[6:7])
            continue
        if tc - T_IN <= t < tc:
            cam = _blur(cam, _cl((t - (tc - T_IN)) / T_IN)) if kind == 'blur' else cam
        elif tc <= t < tc + T_OUT:
            cam = _blur(cam, 1 - _cl((t - tc) / T_OUT)) if kind == 'blur' else cam
    return cam

