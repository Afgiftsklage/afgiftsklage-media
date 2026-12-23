# pipeline3d/humans/dog.py : a small terrier that moves like a dog (rigged, skinned, real hair), made in code.
#
# Mads, 22 Dec 2026: "Make our humans act, walk, grab as naturally as possible ... sitting down, dogs". The dog of
# Reel 24 (reels/24-hunden/blender/realdog.py) was a sitting metaball statue: only head and tail turned. This one keeps
# its approved look (white terrier, tan head / ears / saddle / tail, same coat and size) on a real skeleton.
#
#   import dog                                   # pipeline3d/humans on sys.path; bpy + numpy only, nothing downloaded
#   D = dog.build('dog')                         # armature + skinned body + fur + eyes, nose, collar, tag (+ lead=True)
#   plan = dog.Plan(loc=(0, 0), face=0.0)        # a timeline of behaviours (face 0 = +x, like human.pose)
#   plan.stand(1.0); plan.walk(2.0, speed=0.7); plan.stand(0.6); plan.sit(3.0); plan.look(at=(0.4, 0.3, 1.5), t=5.0)
#   dog.pose(D, t, plan)                         # every frame, ANY order: the pose is a pure function of t
#   dog.pose(D, t, plan, carry=fn)               # fn(t) -> None or dict(chest=(x,y,z), k=0..1, face, pitch, ...): held
#   C = dog.contacts(D)                          # world points + normals for the human's hands (chest, rump, collar)
#   P, N = dog.stroke_path(D, n=16, side=0.0)    # head -> neck -> back, on the deformed body
#   dog.lead(D, hand_point)                      # the lead hangs as a catenary from the collar ring to the hand
#
# Behaviours (Plan): stand (weight shifts, breathing, ear flicks, blinks, the head looks about in quick turns), walk,
# trot (curved paths: turn=), stop (each paw finishes its step and squares up), sit, lie, get up; overlays look(at=),
# perk, sniff, pant, wag, shake. carry=: lifted under the chest (paws let go one by one when they can no longer
# reach, the rump sags, limbs lag behind the hand like pendulums), held (support, tuck, drape), settling on a lap
# (surface=), leaning into a stroke. Tests and numbers: test/bench_dog.py (clip / measure / still).
# The eyes turn to what it looks at (S['eye'], up to 28 degrees; a little white shows at the corner), the head turns at
# most HEAD_MAX degrees from the chest (less in someone's arms) and tips back ~17 degrees at most; knee and elbow fold
# no further than the passive limits (LIMITS); a stance paw that runs out of reach lifts its heel instead of sliding.
# Plan.follow(ts, ss) walks a given distance-over-time (a dog beside a person); Plan.look(at=fn(t)) follows a moving
# point; surface(D, origin, direction) = a point on the posed coat for a hand.
# Known limits: skin is linear-blend, so the armpits and the folded hind leg crease and the legs read as soft tubes
# (the coat hides most of it); sitting and lying fold the hip (24 degrees) and shoulder (24) past the passive limits;
# walk <-> trot still slips one fore paw ~2 mm; the head's quick turns move the nose up to ~5 cm in one frame.
#
# STATELESS: Plan.bake() precomputes tables once (distance, gait phase per leg); pose() only reads them. A planted paw
# is a function of (leg, step number), so it cannot slide and frames may be posed out of order. The held dog's dangle
# is a convolution over the carry path's past (the path is a function of t), not a simulation.
#
# Frame: the dog's own x = forward, y = left, z = up; rest pose = standing square, withers 0.27 m (the sitting dog of
# Reel 24 stood ~0.35 m to the top of its head; this one sits just as tall). The armature object stays at the world
# origin: bones are posed in world space.
#
# Numbers and where they come from (canine gait literature; values marked * are from memory of the paper, not
# re-read on 22 Dec 2026 because the fetch budget ran out: check before quoting them anywhere public):
#   - Walk = lateral sequence, LH-LF-RH-RF, each foot a quarter cycle after the last; trot = diagonal pairs.
#     Hildebrand M. (1968) "Symmetrical gaits of dogs in relation to body build", J. Morphol. 124:353-360 *.
#   - Duty factor at a walk ~0.60-0.65, at a trot ~0.40-0.50 (same source; Fischer & Lilje (2011) "Dogs in Motion") *.
#   - Walk-trot change near Froude number 0.5 (Alexander & Jayes 1983, J. Zool. 201:135) *: hip height 0.225 m gives
#     v = sqrt(0.5 * 9.81 * 0.225) = 1.05 m/s. So: walk 0.6-0.9 m/s, trot 1.2-1.8 m/s.
#   - Stride length at a walk ~1.2-1.5 x withers height (Fischer & Lilje) *: we use the short end for a terrier, 0.30 m at 0.7 m/s = 2.3 strides/s;
#     stride frequency scales ~mass^-0.14 (Heglund & Taylor 1988, J. Exp. Biol. 138:301) *: a 6 kg dog trots ~3 Hz.
#   - Joint excursion at a walk: shoulder ~30, elbow ~45-50, carpus ~90-100, hip ~30-35, stifle ~40-45, tarsus
#     ~35-40 degrees (Hottinger et al. 1996, Am. J. Vet. Res. 57:381, large breeds) *. Measured here: see bench_dog.
#   - Passive joint limits (goniometer, healthy small dogs; flexion / extension in degrees): shoulder 51/160,
#     elbow 51/174, carpus 32/204, hip 58/181, stifle 58/172, tarsus 40/188. Read 22 Dec 2026 from: "Goniometric
#     assessment in French Bulldogs", Front. Vet. Sci. 2019, 6:424 (CC BY). LIMITS below; joint_angles() reports them.
#   - Breathing at rest 18-34 /min (standard veterinary reference range); panting ~5 Hz, the chest's resonant
#     frequency (Crawford 1962, J. Appl. Physiol. 17:249) *.
#   - Shake-off: a wet dog shakes at ~4.5-7 Hz, faster the smaller (f ~ mass^-0.22; Dickerson, Mills & Hu 2012,
#     J. R. Soc. Interface 9:3208) *: ~5.8 Hz for 6 kg, starting at the head and running to the tail.
#   - Tail wag ~4-6 Hz in a small dog; head turns are quick steps (0.15-0.3 s) with holds, not sine waves.
# Visual reference only (not in the repo): Muybridge, "Animal Locomotion" (1887), dog plates (public domain).
# No model, texture or motion file is loaded: every vertex and every curve is computed here.
import math, os
import numpy as np
try:
    import bpy, bmesh
    from mathutils import Matrix, Vector
except Exception:                                   # the solver and Plan are plain numpy (stick tests, checks)
    bpy = None

R_ = math.radians
LEGS = ('LH', 'LF', 'RH', 'RF')                     # footfall order of the walk
SIDE = {'LH': 1.0, 'LF': 1.0, 'RH': -1.0, 'RF': -1.0}
FRONT = {'LH': False, 'LF': True, 'RH': False, 'RF': True}

# ---------------------------------------------------------------- small maths
def v3(*a): return np.array(a if len(a) == 3 else a[0], dtype=float)
def unit(v):
    n = float(np.linalg.norm(v)); return v / n if n > 1e-12 else v * 0.0
def lerp(a, b, k): return a + (b - a) * k
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def sstep(a, b, x):
    if a == b: return 0.0 if x < a else 1.0
    k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k)
def sstep5(k):
    k = clamp(k); return k * k * k * (k * (6 * k - 15) + 10)
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def ypr(yaw, pitch=0.0, roll=0.0):
    """yaw (turn left), pitch (nose UP), roll (right side down... i.e. about +x)"""
    return rz(yaw) @ ry(-pitch) @ rx(roll)
def rlog(R):
    c = clamp((np.trace(R) - 1) / 2, -1.0, 1.0); a = math.acos(c)
    if a < 1e-9: return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    n = np.linalg.norm(w)
    if n < 1e-9:                                    # near 180 degrees: take the axis from the diagonal
        ax = np.sqrt(np.maximum((np.diag(R) + 1) / 2, 0)); return ax * a
    return w / n * a
def rexp(w):
    a = float(np.linalg.norm(w))
    if a < 1e-12: return np.eye(3)
    k = w / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * (K @ K)
def rslerp(A, B, k): return A @ rexp(rlog(A.T @ B) * k)
def frame(d, side):
    """orthonormal frame whose x axis is d and whose y axis is as near `side` as it can be"""
    x = unit(np.asarray(d, float)); y = np.asarray(side, float) - x * float(np.dot(side, x))
    if np.linalg.norm(y) < 1e-9: y = np.cross([0, 0, 1.0], x) if abs(x[2]) < 0.9 else np.cross(x, [1.0, 0, 0])
    y = unit(y); return np.stack([x, y, np.cross(x, y)], axis=1)
def hsh(i, salt=0.0):
    """deterministic 0..1 from an integer (no random state anywhere in this module)"""
    x = math.sin(i * 12.9898 + salt * 78.233 + 0.5) * 43758.5453
    return x - math.floor(x)
def vnoise(x, salt=0.0):
    """smooth 1D value noise, -1..1"""
    i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    return lerp(hsh(i, salt), hsh(i + 1, salt), f) * 2 - 1

# ---------------------------------------------------------------- the skeleton (rest: standing square)
def _bones():
    B = []                                          # (name, parent, head, tail)
    def b(n, p, h, t): B.append((n, p, v3(*h), v3(*t)))
    S = [(-0.075, 0, 0.250), (-0.035, 0, 0.256), (0.005, 0, 0.258), (0.045, 0, 0.257), (0.090, 0, 0.250)]
    b('pelvis', None, S[0], (-0.135, 0, 0.240))
    for i in range(4): b('spine%d' % (i + 1), 'pelvis' if i == 0 else 'spine%d' % i, S[i], S[i + 1])
    b('neck1', 'spine4', S[4], (0.122, 0, 0.286)); b('neck2', 'neck1', (0.122, 0, 0.286), (0.150, 0, 0.318))
    b('head', 'neck2', (0.150, 0, 0.318), (0.295, 0, 0.317))
    b('jaw', 'head', (0.190, 0, 0.306), (0.272, 0, 0.297))
    T = [(-0.135, 0, 0.240), (-0.158, 0, 0.262), (-0.172, 0, 0.290), (-0.178, 0, 0.320), (-0.176, 0, 0.350), (-0.168, 0, 0.378)]
    for i in range(5): b('tail%d' % (i + 1), 'pelvis' if i == 0 else 'tail%d' % i, T[i], T[i + 1])
    for s, sn in ((1.0, 'L'), (-1.0, 'R')):
        b('ear1.' + sn, 'head', (0.166, 0.033 * s, 0.372), (0.172, 0.040 * s, 0.392))
        b('ear2.' + sn, 'ear1.' + sn, (0.172, 0.040 * s, 0.392), (0.203, 0.043 * s, 0.380))
        y = 0.042 * s
        b('scapula.' + sn, 'spine4', (0.070, 0.034 * s, 0.262), (0.120, y, 0.200))
        b('humerus.' + sn, 'scapula.' + sn, (0.120, y, 0.200), (0.062, y, 0.150))
        b('radius.' + sn, 'humerus.' + sn, (0.062, y, 0.150), (0.066, y, 0.048))
        b('metacarpus.' + sn, 'radius.' + sn, (0.066, y, 0.048), (0.074, y, 0.018))
        b('paw_f.' + sn, 'metacarpus.' + sn, (0.074, y, 0.018), (0.104, y, 0.008))
        y = 0.045 * s
        b('femur.' + sn, 'pelvis', (-0.095, y, 0.225), (-0.065, y, 0.148))
        b('tibia.' + sn, 'femur.' + sn, (-0.065, y, 0.148), (-0.118, y, 0.072))
        b('metatarsus.' + sn, 'tibia.' + sn, (-0.118, y, 0.072), (-0.110, y, 0.018))
        b('paw_h.' + sn, 'metatarsus.' + sn, (-0.110, y, 0.018), (-0.080, y, 0.008))
    return B

BONES = _bones()
BN = [b[0] for b in BONES]
PAR = {b[0]: b[1] for b in BONES}
RH = {b[0]: b[2] for b in BONES}                    # rest head
RT = {b[0]: b[3] for b in BONES}                    # rest tail
BLEN = {n: float(np.linalg.norm(RT[n] - RH[n])) for n in BN}
SPINE = ['spine1', 'spine2', 'spine3', 'spine4']
TAIL = ['tail%d' % i for i in range(1, 6)]
HIPC = v3(-0.095, 0, 0.225)                         # hip centre (between the two hip joints)
STERNUM = v3(0.060, 0, 0.142)                       # under the chest: where a lifting hand goes
PAW_Z = 0.018                                       # height of the paw joint (MCP / MTP) when the pads are on the ground
LEGB = {'LF': ['scapula.L', 'humerus.L', 'radius.L', 'metacarpus.L', 'paw_f.L'], 'RF': ['scapula.R', 'humerus.R', 'radius.R', 'metacarpus.R', 'paw_f.R'],
        'LH': [None, 'femur.L', 'tibia.L', 'metatarsus.L', 'paw_h.L'], 'RH': [None, 'femur.R', 'tibia.R', 'metatarsus.R', 'paw_h.R']}
# passive joint limits in degrees (flexion, extension), see header
HEAD_MAX = 72.0                                     # degrees the head may turn away from the chest's own direction (more when it sniffs the ground)
LIMITS = {'shoulder': (51, 160), 'elbow': (51, 174), 'carpus': (32, 204), 'hip': (58, 181), 'stifle': (58, 172), 'tarsus': (40, 188)}

def _two_bone(a, c, l1, l2, pole, amin=45.0, amax=172.0):
    """joint between a and c for bone lengths l1, l2, bent towards `pole`; c is pulled in when out of reach (softly,
    so a leg never snaps straight)"""
    d = c - a; L = float(np.linalg.norm(d)); u = d / max(L, 1e-9)
    lo = math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * math.cos(R_(amin)))      # the joint's own limits (LIMITS)
    hi = math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * math.cos(R_(amax)))
    soft = 0.05 * hi; x0 = hi - soft
    Lc = L if L < x0 else hi - soft * math.exp(-(L - x0) / soft) * 0.999 - 1e-5
    Lc = max(Lc, lo)
    x = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc); h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    p = pole - u * float(np.dot(pole, u))
    p = unit(p) if np.linalg.norm(p) > 1e-9 else unit(np.cross(u, [0, 1.0, 0]))
    if L < 1e-6: u = v3(0, 0, -1.0)
    return a + u * x + p * h, a + u * Lc

def _trunk(hip, Rp, spine):
    out = {}
    out['pelvis'] = (Rp, hip - Rp @ (HIPC - RH['pelvis']))
    G = Rp; prev = 'pelvis'
    for i, n in enumerate(SPINE):
        tw, pi, yw = spine[i]
        Gn = G @ rz(yw) @ ry(-pi) @ rx(tw)
        out[n] = (Gn, out[prev][1] + G @ (RH[n] - RH[prev])); G = Gn; prev = n
    return out

def trunk_from_chest(point, Rc, spine):
    """pelvis (hip, R) such that the chest bone has world rotation Rc and the sternum sits at `point`"""
    o = _trunk(np.zeros(3), np.eye(3), spine); Gc, hc = o['spine4']
    Rp = Rc @ Gc.T
    st = hc + Gc @ (STERNUM - RH['spine4'])
    return np.asarray(point, float) - Rp @ st, Rp

def solve(S):
    """state -> {bone: (G 3x3 world rotation relative to rest, head position)}. S keys: hip, R_pel, spine [(twist,
    pitch, yaw)]*4, head_R (world), neck_pitch, jaw, ears {L: (lift, turn), R: ...}, tail [(pitch, yaw)]*5,
    legs {LH..: dict(p, meta, paw, pole, scap)}"""
    out = _trunk(S['hip'], S['R_pel'], S['spine'])
    Gc, hc = out['spine4']
    # neck and head: the head's world rotation is given (a dog keeps its head level whatever the body does)
    rel = Gc.T @ S['head_R']; w = rlog(rel); a = float(np.linalg.norm(w))
    if a > R_(100): w = w / a * R_(100)
    npi = S.get('neck_pitch', 0.0)
    G1 = Gc @ rexp(w * 0.33) @ ry(-npi); G2 = Gc @ rexp(w * 0.66) @ ry(-npi); Gh = Gc @ rexp(w)
    h1 = hc + Gc @ (RH['neck1'] - RH['spine4']); h2 = h1 + G1 @ (RH['neck2'] - RH['neck1']); hh = h2 + G2 @ (RH['head'] - RH['neck2'])
    out['neck1'] = (G1, h1); out['neck2'] = (G2, h2); out['head'] = (Gh, hh)
    out['jaw'] = (Gh @ ry(S.get('jaw', 0.0)), hh + Gh @ (RH['jaw'] - RH['head']))
    for sn, s in (('L', 1.0), ('R', -1.0)):
        lift, turn = S.get('ears', {}).get(sn, (0.0, 0.0))
        Ge = Gh @ rz(turn * s) @ rx(-lift * s); he = hh + Gh @ (RH['ear1.' + sn] - RH['head'])
        out['ear1.' + sn] = (Ge, he)
        out['ear2.' + sn] = (Ge @ rx(-lift * s * 0.8) @ ry(-abs(lift) * 0.6), he + Ge @ (RH['ear2.' + sn] - RH['ear1.' + sn]))
    G, h = out['pelvis']; prev = 'pelvis'
    for i, n in enumerate(TAIL):
        pi, yw = S['tail'][i]
        Gn = G @ rz(yw) @ ry(-pi); hn = h + G @ (RH[n] - RH[prev])
        out[n] = (Gn, hn); G, h, prev = Gn, hn, n
    # legs
    Rp, hp = out['pelvis']
    for leg in LEGS:
        L = S['legs'][leg]; s = SIDE[leg]; names = LEGB[leg]; left = (Gc if FRONT[leg] else Rp) @ v3(0, 1, 0)
        if FRONT[leg]:
            Gs = Gc @ ry(L.get('scap', 0.0)); hs = hc + Gc @ (RH[names[0]] - RH['spine4'])
            out[names[0]] = (Gs, hs); a = hs + Gs @ (RT[names[0]] - RH[names[0]])
        else:
            a = hp + Rp @ (RH[names[1]] - RH['pelvis'])
        l1, l2, l3 = BLEN[names[1]], BLEN[names[2]], BLEN[names[3]]
        meta = unit(L['meta']); p = np.asarray(L['p'], float)
        c = p - meta * l3
        b, c2 = _two_bone(a, c, l1, l2, L['pole'], 51.0 if FRONT[leg] else 58.0, 170.0 if FRONT[leg] else 168.0)
        p = p + (c2 - c)
        side = np.cross(L['pole'], c2 - a)
        if np.dot(side, left) < 0: side = -side
        if np.linalg.norm(side) < 1e-9: side = left
        side = unit(side)
        ys = v3(0, 1, 0)
        for n, d0, d1 in ((names[1], a, b), (names[2], b, c2), (names[3], c2, p)):
            out[n] = (frame(d1 - d0, side) @ frame(RT[n] - RH[n], ys).T, d0)
        n = names[4]
        out[n] = (frame(L['paw'], side) @ frame(RT[n] - RH[n], ys).T, p)
        L['_joints'] = (a, b, c2, p)
    return out

def joint_angles(S, out):
    """interior joint angles in degrees after solve() (180 = straight), for the range checks"""
    A = {}
    def ang(p, q, r):
        u, w = p - q, r - q; return math.degrees(math.acos(clamp(float(np.dot(unit(u), unit(w))), -1, 1)))
    for leg in LEGS:
        a, b, c, p = S['legs'][leg]['_joints']; n = LEGB[leg]
        toe = p + out[n[4]][0] @ (RT[n[4]] - RH[n[4]])
        if FRONT[leg]:
            top = out[n[0]][1]
            A[leg] = {'shoulder': ang(top, a, b), 'elbow': ang(a, b, c), 'carpus': ang(b, c, p)}
        else:
            Rp, hp = out['pelvis']; fwd = a + Rp @ v3(0.87, 0, 0.5)     # the pelvis line: the ilium runs forward and ~30 degrees up from the hip
            A[leg] = {'hip': ang(fwd, a, b), 'stifle': ang(a, b, c), 'tarsus': ang(b, c, p)}
    return A

def mats(out, scale=None):
    """{bone: 4x4 world deformation matrix D} (rest point -> posed point); scale = {bone: uniform factor}"""
    M = {}
    for n, (G, h) in out.items():
        s = (scale or {}).get(n, 1.0)
        D = np.eye(4); D[:3, :3] = G * s; D[:3, 3] = h - (G * s) @ RH[n]; M[n] = D
    return M

# ---------------------------------------------------------------- postures
# per posture: hip height, hip shift along the body, trunk pitch (nose up), spine flexion per joint,
# paw joint position in the body's path frame (x along, y out from the midline), the direction of the
# metacarpus / metatarsus (in the heading frame), where the elbow / knee points, and the paw's direction
POST = {
    'stand': dict(hip_z=0.225, hip_dx=0.0, pitch=0.0, spine=(0, 0, 0, 0), neck=0.0,
                  f=dict(x=0.076, y=0.042, z=PAW_Z, meta=(0.258, 0, -0.966), pole=(-1, 0, 0.1), paw=(0.949, 0, -0.316)),
                  h=dict(x=-0.108, y=0.047, z=PAW_Z, meta=(0.147, 0, -0.989), pole=(1, 0.12, 0.15), paw=(0.949, 0, -0.316))),
    'sit': dict(hip_z=0.078, hip_dx=-0.040, pitch=R_(50), spine=(R_(-5), R_(-4), R_(-3), R_(-2)), neck=R_(6),
                f=dict(x=0.020, y=0.036, z=PAW_Z, meta=(0.20, 0, -0.98), pole=(-1, 0, 0.1), paw=(0.949, 0, -0.316)),
                h=dict(x=-0.010, y=0.064, z=0.015, meta=(0.99, 0.08, -0.06), pole=(0.8, 0.38, 0.6), paw=(0.97, 0.12, -0.2))),
    'lie': dict(hip_z=0.071, hip_dx=-0.02, pitch=R_(10), spine=(R_(2), 0, 0, R_(-2)), neck=R_(10),
                f=dict(x=0.225, y=0.046, z=0.014, meta=(1, 0, -0.04), pole=(-1, 0.25, -0.35), paw=(0.99, 0, -0.12)),
                h=dict(x=0.026, y=0.070, z=0.015, meta=(0.99, 0.10, -0.05), pole=(0.80, 0.36, 0.30), paw=(0.97, 0.12, -0.2))),
}
PNAMES = ('stand', 'sit', 'lie')

def _mix(w, key, sub=None):
    """blend a posture value by the weights w = {posture: weight}"""
    acc = None
    for n in PNAMES:
        if w.get(n, 0.0) == 0.0: continue
        v = POST[n][sub][key] if sub else POST[n][key]
        v = np.asarray(v, float) * w[n]; acc = v if acc is None else acc + v
    return acc

def stride_len(v): return 0.30 * math.sqrt(max(v, 0.05) / 0.7)      # metres: 0.30 m at 0.7 m/s (2.3 strides/s), 0.44 m at 1.5 m/s (3.4 /s): a small dog takes short quick steps
GAIT = {'walk': dict(off=(0.0, 0.25, 0.5, 0.75), duty=0.63), 'trot': dict(off=(0.0, 0.5, 0.5, 0.0), duty=0.45)}

# ---------------------------------------------------------------- the plan (a timeline, baked to tables)
class Plan:
    """a timeline of what the dog does on its own feet. Segments follow each other (stand / walk / trot / sit / lie);
    overlays (look, wag, shake, pant, sniff, perk) sit at absolute times `t=` or, without t, at the cursor."""
    DT = 1.0 / 120.0

    def __init__(self, loc=(0.0, 0.0), face=0.0, ground=0.0, seed=1, calm=1.0):
        self.loc = (float(loc[0]), float(loc[1])); self.face = float(face); self.ground = float(ground)
        self.seed = seed; self.calm = calm
        self.segs = []; self.t = 0.0; self.ev = {k: [] for k in ('look', 'wag', 'shake', 'pant', 'sniff', 'perk', 'blink')}
        self._baked = False

    # ---- segments
    def _seg(self, kind, dur, **kw):
        self.segs.append(dict(kind=kind, t0=self.t, t1=self.t + dur, **kw)); self.t += dur; self._baked = False; return self
    def stand(self, dur=1.0, trans=0.9): return self._seg('stand', dur, post='stand', trans=trans)
    def sit(self, dur=2.0, trans=0.95): return self._seg('sit', dur, post='sit', trans=trans)
    def lie(self, dur=2.0, trans=1.2): return self._seg('lie', dur, post='lie', trans=trans)
    def walk(self, dist=1.0, speed=0.7, turn=0.0, gait='walk', trans=0.7):
        """dist metres along the path at `speed` m/s (walk 0.5-0.9, trot 1.2-1.8); turn = heading change (rad, + = left)"""
        ta, td = 0.40, 0.45
        dur = dist / speed + (ta + td) / 2
        return self._seg('walk', dur, post='stand', trans=trans, dist=dist, speed=speed, turn=turn, gait=gait, ta=ta, td=td)
    def trot(self, dist=2.0, speed=1.5, turn=0.0): return self.walk(dist, speed, turn, gait='trot')
    def follow(self, ts, ss, gait=None, turn=0.0):
        """go as somebody else goes: ss[i] = metres along the path at second ts[i] after the cursor (a person's own
        walk with its start and its stop: doghand.Lead). The dog stands until the distance starts to grow and after it
        stops; the step rate follows the speed. gait: 'walk' / 'trot' (default: by the speed)."""
        ts = np.asarray(ts, float); ss = np.asarray(ss, float); ss = np.maximum.accumulate(ss - ss[0])
        mv = np.flatnonzero(np.gradient(ss, ts) > 0.04)
        if len(mv) < 2: return self.stand(float(ts[-1] - ts[0]))
        a, b = max(mv[0] - 1, 0), min(mv[-1] + 1, len(ts) - 1)
        if ts[a] - ts[0] > 0.02: self.stand(float(ts[a] - ts[0]))
        dur = float(ts[b] - ts[a]); dist = float(ss[b] - ss[a]); sp = float(np.median(np.gradient(ss, ts)[mv]))
        gait = gait or ('trot' if sp > 1.0 else 'walk')
        self._seg('walk', dur, post='stand', trans=0.7, dist=dist, speed=sp, turn=turn, gait=gait, ta=0.4, td=0.45, prof=(ts[a:b + 1] - ts[a], ss[a:b + 1] - ss[a]))
        if ts[-1] - ts[b] > 0.02: self.stand(float(ts[-1] - ts[b]))
        return self

    # ---- overlays
    def _t(self, t): return self.t if t is None else float(t)
    def look(self, at=None, yaw=0.0, pitch=0.0, t=None, hold=1.5, tilt=0.0, turn=None):
        """turn the head: at = world point to look at (tracked; or a function t -> point, e.g. the owner's face as she
        bends down), else yaw / pitch relative to the body (rad). turn = seconds the head takes to get there (default: a dog's
        quick turn, 0.2-0.35 s; a calm one ~0.5)"""
        self.ev['look'].append(dict(t=self._t(t), hold=hold, at=None if at is None else (at if callable(at) else v3(*at)), yaw=yaw, pitch=pitch, tilt=tilt, turn=turn)); self._baked = False; return self
    def wag(self, dur=2.0, amp=1.0, t=None): self.ev['wag'].append(dict(t=self._t(t), dur=dur, amp=amp)); return self
    def shake(self, dur=1.1, t=None): self.ev['shake'].append(dict(t=self._t(t), dur=dur)); return self
    def pant(self, dur=3.0, t=None): self.ev['pant'].append(dict(t=self._t(t), dur=dur)); return self
    def sniff(self, dur=2.0, t=None, fade=0.45): self.ev['sniff'].append(dict(t=self._t(t), dur=dur, fade=fade)); return self       # (fade: seconds the head takes down, and up again)
    def perk(self, dur=1.0, t=None): self.ev['perk'].append(dict(t=self._t(t), dur=dur)); return self

    # ---- baking
    def bake(self):
        if not self.segs: self.stand(1.0)
        DT = self.DT; T = self.t + 3.0; N = int(T / DT) + 2
        self.N = N; tt = np.arange(N) * DT
        s = np.zeros(N); v = np.zeros(N); cad = np.zeros(N); gait = np.zeros(N); duty = np.full((4, N), 0.63)
        W = {n: np.zeros(N) for n in PNAMES}; W['stand'][:] = 1.0
        tgt = np.zeros(N, dtype=int)                 # index into PNAMES: the posture the paws are stepping to
        runs = []                                    # (k0, k1, f, order {leg: delay as a fraction of a cycle})
        # path: heading as a function of distance
        hs = [0.0]; hh = [self.face]; s0 = 0.0; prev_post = 'stand'
        for sg in self.segs:
            k0, k1 = int(round(sg['t0'] / DT)), int(round(sg['t1'] / DT))
            if sg['kind'] == 'walk':
                sp, ta, td = sg['speed'], sg['ta'], sg['td']; dur = sg['t1'] - sg['t0']
                fa = None
                if sg.get('prof') is not None:                    # a given distance over time (follow)
                    pt_, ps_ = sg['prof']; kk = np.arange(k0, min(k1, N)); sm = np.interp(tt[kk] - sg['t0'] + DT / 2, pt_, ps_) - np.interp(tt[kk] - sg['t0'] - DT / 2, pt_, ps_)
                    vv = np.convolve(np.pad(sm / DT, 12, mode='constant'), np.ones(25) / 25.0, mode='valid'); v[kk] = vv
                    fa = np.maximum(vv, 0.25) / (0.30 * np.sqrt(np.maximum(vv, 0.25) / 0.7))      # the step rate goes with the speed (stride_len)
                else:
                    for k in range(k0, min(k1, N)):
                        tl = tt[k] - sg['t0']
                        v[k] = sp * sstep(0, ta, tl) * (1 - sstep(dur - td, dur, tl))
                f = sp / stride_len(sp)
                g = GAIT[sg['gait']]
                runs.append(dict(k0=k0, k1=k1, f=f, off=g['off'], duty=g['duty'], sync=True, fa=fa))
                gait[k0:] = 1.0 if sg['gait'] == 'trot' else 0.0
                hs.append(s0 + sg['dist']); hh.append(hh[-1] + sg['turn']); s0 += sg['dist']
            if sg['post'] != prev_post:
                tr = sg['trans']
                for k in range(k0, N):
                    e = sstep5((tt[k] - sg['t0']) / tr)
                    for n in PNAMES: W[n][k] = lerp(W[n][k0 - 1] if k0 > 0 else (1.0 if n == 'stand' else 0.0), 1.0 if n == sg['post'] else 0.0, e)
                # every paw steps once to its new place: hind first when sitting down, front first when getting up / lying down
                order = dict(LH=0.0, RH=0.22, LF=0.42, RF=0.66) if sg['post'] == 'sit' else dict(LF=0.0, RF=0.25, LH=0.42, RH=0.66)
                if sg['post'] == 'lie': order = dict(LH=0.0, RH=0.15, LF=0.55, RF=0.8)     # the chest goes down first, then the paws walk out
                if sg['kind'] != 'walk':
                    f = 1.0 / (tr * 0.62)
                    runs.append(dict(k0=k0 + int(0.06 * tr / DT), k1=k0 + int(0.80 * tr / DT), f=f, off=None, order=order, duty=0.60, sync=False))
                prev_post = sg['post']
            tgt[k0:] = PNAMES.index(sg['post'])
        s[1:] = np.cumsum(v[:-1]) * DT
        self.tt, self.s, self.v, self.W, self.tgt, self.gait = tt, s, v, W, tgt, gait
        # the path itself, by distance (2 mm steps), extended straight at both ends
        ds = 0.002; smax = max(s0, 0.0) + 1.0; n_s = int((smax + 1.0) / ds) + 2
        sg_ = -1.0 + np.arange(n_s) * ds
        hd = np.interp(sg_, hs, hh)
        # round the corners of the heading profile so a turn does not start with a jerk
        ker = np.ones(61) / 61.0; hd = np.convolve(np.pad(hd, 30, mode='edge'), ker, mode='valid')
        px = np.cumsum(np.cos(hd)) * ds; py = np.cumsum(np.sin(hd)) * ds
        i0 = int(round(1.0 / ds)); px += self.loc[0] - px[i0]; py += self.loc[1] - py[i0]
        self.ps, self.px, self.py, self.ph = sg_, px, py, hd
        # per-leg phase: integer part = step number, fraction < duty = stance (see header: STATELESS)
        phi = np.zeros((4, N)); frozen = np.ones((4, N), dtype=bool)
        cur = [0.0] * 4; adv = [False] * 4; start_at = [-1] * 4; rate = [0.0] * 4; dcur = [0.63] * 4; dnext = [None] * 4
        run_at = {r['k0']: r for r in runs}; active = None
        for k in range(N):
            if k in run_at:
                active = run_at[k]
                for i, leg in enumerate(LEGS):
                    dly = active['order'][leg] if active.get('order') else active['off'][i]
                    if not adv[i]:
                        cur[i] = math.floor(cur[i] + 1e-9) + active['duty']       # end of stance: lifts as soon as its turn comes
                        start_at[i] = k + int(dly / active['f'] / DT)
                        dcur[i] = active['duty']
                    else: dnext[i] = active['duty']                                # mid-step: the new duty counts from its next touchdown (a paw in stance must not be thrown into swing)
            if active is not None and k >= active['k1']: active = None
            for i in range(4):
                if active is not None and not adv[i] and start_at[i] >= 0 and k >= start_at[i]:
                    adv[i] = True; start_at[i] = -1
                if adv[i]:
                    if active is not None:
                        rate[i] = active['f'] if active.get('fa') is None else float(active['fa'][min(k - active['k0'], len(active['fa']) - 1)])
                        if active['sync'] and i > 0 and adv[0]:                     # hold the gait's phase lag behind the left hind
                            err = (cur[0] - cur[i] - active['off'][i] + 0.5) % 1.0 - 0.5
                            rate[i] *= 1.0 + 0.25 * clamp(err / 0.05, -1, 1)
                    nxt = cur[i] + rate[i] * DT
                    if active is None and math.floor(nxt) > math.floor(cur[i]) :   # after the run: finish the step, then stand
                        nxt = float(math.floor(nxt)); adv[i] = False
                    if dnext[i] is not None and math.floor(nxt) > math.floor(cur[i]): dcur[i] = dnext[i]; dnext[i] = None
                    cur[i] = nxt
                phi[i, k] = cur[i]; frozen[i, k] = not adv[i]; duty[i, k] = dcur[i]
        self.phi, self.frozen, self.duty = phi, frozen, duty
        nf = np.zeros((4, N), dtype=int)             # next index at or after k where the leg stands still
        for i in range(4):
            nxt = N - 1
            for k in range(N - 1, -1, -1):
                if frozen[i, k]: nxt = k
                nf[i, k] = nxt
        self.nf = nf
        # head fixations: a deterministic sequence of quick turns with holds; explicit look() events override
        fx = []; t = -2.0; i = 0
        while t < T:
            hold = (0.7 + 2.6 * hsh(i, self.seed + 1) ** 1.5) * self.calm
            big = hsh(i, self.seed + 2) < 0.35
            yaw = (hsh(i, self.seed + 3) * 2 - 1) * (R_(55) if big else R_(14))
            pitch = (hsh(i, self.seed + 4) * 2 - 1) * R_(10) - R_(2)
            fx.append(dict(t=t, yaw=yaw, pitch=pitch, tilt=(hsh(i, self.seed + 5) * 2 - 1) * R_(4) * (1 if big else 0.3), at=None, idle=True))
            t += hold; i += 1
        for e in self.ev['look']:
            fx = [f for f in fx if not (e['t'] - 0.25 <= f['t'] < e['t'] + e['hold'])]
            fx.append(dict(t=e['t'], yaw=e['yaw'], pitch=e['pitch'], tilt=e['tilt'], at=e['at'], idle=False, turn=e.get('turn')))
        fx.sort(key=lambda f: f['t']); self.fx = fx; self.fxt = np.array([f['t'] for f in fx])
        # blinks: every 2-6 s, plus one with every big head turn
        bl = []; t = 0.7 + hsh(0, self.seed + 9)
        j = 0
        while t < T: bl.append(t); t += 2.0 + 4.0 * hsh(j, self.seed + 10); j += 1
        for a, b in zip(fx[:-1], fx[1:]):
            if abs(b['yaw'] - a['yaw']) > R_(25) or not b['idle']: bl.append(b['t'] + 0.05)
        self.blinks = np.array(sorted(bl))
        # ear flicks: now and then one ear twitches
        fl = []; t = 1.3; j = 0
        while t < T: fl.append((t, 'L' if hsh(j, self.seed + 12) < 0.5 else 'R')); t += 1.5 + 5.0 * hsh(j, self.seed + 13); j += 1
        self.flicks = fl
        self._baked = True
        return self

    # ---- lookups
    def _k(self, t): return clamp(t / self.DT, 0.0, self.N - 1.001)
    def _arr(self, a, t):
        k = self._k(t); i = int(k); f = k - i; return a[i] * (1 - f) + a[i + 1] * f
    def path(self, s):
        """(x, y, heading) at distance s along the path"""
        return float(np.interp(s, self.ps, self.px)), float(np.interp(s, self.ps, self.py)), float(np.interp(s, self.ps, self.ph))
    def neutral(self, leg, k):
        """where the paw joint of `leg` belongs at table index k: under its hip / shoulder, for the posture being stepped to"""
        post = POST[PNAMES[self.tgt[k]]]; L = post['f' if FRONT[leg] else 'h']
        x, y, h = self.path(self.s[k] + L['x'] - 0.032 * clamp(self.v[k] / 0.6))   # moving: the stance lies a little behind the joint
        yo = L['y'] * SIDE[leg]
        return np.array([x - math.sin(h) * yo, y + math.cos(h) * yo, self.ground + L['z'], h])     # + the heading the paw is set down at
    def plant(self, i, n):
        """world position of leg i's paw joint during step n"""
        ph = self.phi[i]; N = self.N
        ktd = int(np.searchsorted(ph, n - 1e-9)); ktd = min(ktd, N - 1)
        kmid = int(np.searchsorted(ph, n + self.duty[i, ktd] * 0.5)); kmid = min(kmid, N - 1)
        return self.neutral(LEGS[i], min(kmid, self.nf[i, ktd]))
    def paw(self, i, t):
        """(position, swing 0..1 or -1 in stance, step length) of leg i at time t"""
        ph = self._arr(self.phi[i], t); n = math.floor(ph + 1e-9); u = ph - n
        k = int(self._k(t)); d = self.duty[i, k]
        P0 = self.plant(i, n)
        if u <= d or self.frozen[i, k] and u < 1e-6: return P0[:3], -1.0, 0.0, float(P0[3])
        w = (u - d) / (1 - d); P1 = self.plant(i, n + 1)
        e = w - math.sin(2 * math.pi * w) / (2 * math.pi)        # cycloid: the paw meets the ground with no slip
        q = lerp(P0, P1, e); return q[:3], w, float(np.linalg.norm(P1[:3] - P0[:3])), float(q[3])

def _ev(evs, t, fade=0.25):
    """strength 0..1 of the overlay events at time t and the time since the active one started"""
    k = 0.0; tl = 0.0
    for e in evs:
        fade = e.get('fade', fade); a = sstep(e['t'], e['t'] + fade, t) * (1 - sstep(e['t'] + e['dur'] - fade, e['t'] + e['dur'], t)) * e.get('amp', 1.0)
        if a > k: k, tl = a, t - e['t']
    return k, tl

def _carry_get(c, key, default): return c[key] if (c is not None and key in c and c[key] is not None) else default

def _pendulum(carry, t, f=1.5, zeta=0.32, span=1.4, n=42):
    """where a hanging limb lags behind its support: the support path's past acceleration through a damped pendulum
    (f Hz; a 15 cm limb swings at ~1.3-1.6 Hz). Pure function of t: carry(t) is sampled over the last `span` seconds."""
    dt = span / n; w0 = 2 * math.pi * f; wd = w0 * math.sqrt(1 - zeta * zeta); acc = np.zeros(3)
    def pt(tq):
        c = carry(tq); return None if c is None or c.get('chest') is None else (np.asarray(c['chest'], float), _carry_get(c, 'k', 1.0))
    for j in range(n):
        tau = (j + 0.5) * dt; p0, p1, p2 = pt(t - tau - dt), pt(t - tau), pt(t - tau + dt)
        if p0 is None or p1 is None or p2 is None: continue
        a = (p0[0] - 2 * p1[0] + p2[0]) / (dt * dt) * p1[1]          # (the weight k scales the pull, not the place: the dog need not stand at the origin)
        acc -= a * (math.exp(-zeta * w0 * tau) * math.sin(wd * tau) / wd) * dt
    return np.clip(acc, -0.06, 0.06)

def state(t, plan, carry=None, **over):
    """everything solve() needs at time t. Pure function of (t, plan, carry)."""
    if not plan._baked: plan.bake()
    P = plan; k = int(P._k(t)); G0 = P.ground
    w = {n: float(P._arr(P.W[n], t)) for n in PNAMES}
    s = float(P._arr(P.s, t)); v = float(P._arr(P.v, t)); gk = clamp(v / 0.45); trot = float(P.gait[k]) * gk
    d = float(P.duty[0, k]); dF = float(P.duty[1, k])
    shake, tsh = _ev(P.ev['shake'], t, 0.18); pant, _ = _ev(P.ev['pant'], t, 0.4); sniff, tsn = _ev(P.ev['sniff'], t, 0.45)
    wag, _ = _ev(P.ev['wag'], t, 0.3); perk, _ = _ev(P.ev['perk'], t, 0.12)
    pant = max(pant, over.get('pant', 0.0)); wag = max(wag, over.get('wag', 0.0))
    up = w['stand']                                     # 1 = on its feet
    # ---- trunk on the path
    hip_dx = float(_mix(w, 'hip_dx')); hip_z = float(_mix(w, 'hip_z')); pitch = float(_mix(w, 'pitch'))
    spine_p = _mix(w, 'spine'); neck_p = float(_mix(w, 'neck'))
    xh, yh, hdg_h = P.path(s + HIPC[0] + hip_dx); xs, ys_, hdg_s = P.path(s + 0.085 + hip_dx)
    yaw = math.atan2(ys_ - yh, xs - xh) if (abs(xs - xh) + abs(ys_ - yh)) > 1e-9 else hdg_h
    bend = (hdg_s - hdg_h)                              # the spine bends along a curved path
    phL = float(P._arr(P.phi[0], t)); phF = float(P._arr(P.phi[1], t))
    uL = phL - math.floor(phL); uF = phF - math.floor(phF)
    # gait: hips highest at mid-stance of each hind leg, shoulders at mid-stance of each fore leg; the pelvis
    # swings with the hind legs (left hip forward at left touchdown) and the chest counter-swings
    A = lerp(0.0045, 0.008, trot) * gk
    dzh = A * math.cos(4 * math.pi * (uL - d / 2)); dzs = A * math.cos(4 * math.pi * (uF - dF / 2))
    pyaw = -R_(lerp(6.0, 3.0, trot)) * gk * math.cos(2 * math.pi * uL)
    proll = R_(3.2) * gk * math.sin(2 * math.pi * uL)
    sway = 0.004 * gk * math.sin(2 * math.pi * (uL - 0.1))          # weight over the standing hind leg
    # idle: slow weight shifts, breathing
    idle = (1 - gk)
    wsx = 0.009 * vnoise(t * 0.27, P.seed + 20) * idle * (0.4 + 0.6 * up); wsr = R_(2.6) * vnoise(t * 0.27 + 0.3, P.seed + 20) * idle * up
    br_f = lerp(0.42, 5.2, pant)                                    # breaths per second (rest ~25 /min, panting ~5 Hz)
    br = math.sin(2 * math.pi * br_f * t) if pant < 0.5 else math.sin(2 * math.pi * 5.2 * t)
    br_slow = math.sin(2 * math.pi * 0.42 * t)
    chest_s = 1.0 + lerp(0.034 * (0.5 + 0.5 * br_slow) ** 1.5, 0.016 * br, pant)      # the flanks move ~2 mm at rest
    # sniff: nose to the ground: chest dips, neck and head go down, the nose works in quick little moves
    sn = sniff * up
    pitch += -R_(18) * sn + (dzs - dzh) / 0.185
    left = v3(-math.sin(yaw), math.cos(yaw), 0.0); fwd = v3(math.cos(yaw), math.sin(yaw), 0.0)
    hip = v3(xh, yh, G0 + hip_z + dzh - 0.003 * gk) + left * (sway + wsx)
    # shake: a twist wave from the head to the tail (see header), feet stay down
    f_sh = 5.8
    def shk(delay, amp):
        tl = tsh - delay
        return amp * shake * math.sin(2 * math.pi * f_sh * tl) if tl > 0 else 0.0
    R_pel = ypr(yaw + pyaw * (1 - 0.0), pitch, proll + wsr + shk(0.16, R_(9)))
    spine = []
    for j in range(4):
        tw = shk(0.16 - 0.035 * (j + 1), R_(7)) - (proll + wsr) * 0.25
        spine.append((tw, float(spine_p[j]), bend / 4 - pyaw * 0.3 + (R_(1.2) * vnoise(t * 0.31 + j, P.seed + 22) * idle)))
    hip[2] -= 0.008 * shake
    # ---- carried: the chest is given, the trunk hangs from it
    ck = 0.0; cdict = None
    if carry is not None:
        cdict = carry(t)
        if cdict is not None and cdict.get('chest') is not None: ck = clamp(_carry_get(cdict, 'k', 1.0))
    held = dict(k=ck)
    if ck > 0:
        c = cdict; cf = _carry_get(c, 'face', yaw); cp = _carry_get(c, 'pitch', 0.0); cr = _carry_get(c, 'roll', 0.0)
        sup = clamp(_carry_get(c, 'support', 0.0))                  # 0 = hangs from the chest only, 1 = rump held too
        lag = _pendulum(carry, t) if _carry_get(c, 'dangle', True) else np.zeros(3)
        cfw = v3(math.cos(cf), math.sin(cf), 0); clf = v3(-math.sin(cf), math.cos(cf), 0)
        # gravity bends the spine: the rump hangs below the chest (most when the body is level, none when upright)
        sag = R_(34) * (1 - sup) * max(0.0, math.cos(cp)) - float(np.dot(lag, cfw)) * 3.0 * (1 - sup)
        swy = float(np.dot(lag, clf)) * 4.0 * (1 - sup)
        sp_c = [(0.0, sag * q, swy * 0.25) for q in (0.16, 0.22, 0.24, 0.20)]
        Rc = ypr(cf, cp, cr)
        hip_c, Rp_c = trunk_from_chest(np.asarray(c['chest'], float), Rc, sp_c)
        Rp_c = Rp_c @ ry(-(-sag * 0.18))
        hip = lerp(hip, hip_c, ck); R_pel = rslerp(R_pel, Rp_c, ck)
        spine = [tuple(lerp(np.array(a), np.array(b), ck)) for a, b in zip(spine, sp_c)]
        held.update(lag=lag, sup=sup, face=cf, pitch=cp, surface=c.get('surface'), settle=c.get('settle'), drape=_carry_get(c, 'drape', 0.0),
                    tuck=_carry_get(c, 'tuck', 0.0), limp=clamp(_carry_get(c, 'limp', 0.0)), paddle=clamp(_carry_get(c, 'paddle', 0.0)), loose=c.get('loose'), slack=clamp(_carry_get(c, 'slack', 0.0)))
        yaw = lerp(yaw, yaw + ((cf - yaw + math.pi) % (2 * math.pi) - math.pi), ck)
        fwd = v3(math.cos(yaw), math.sin(yaw), 0.0); left = v3(-math.sin(yaw), math.cos(yaw), 0.0)
    if cdict is not None and cdict.get('breath') is not None: chest_s = 1.0 + (chest_s - 1.0) * float(cdict['breath'])
    tr = _trunk(hip, R_pel, spine); Gc, hc = tr['spine4']
    # ---- legs
    legs = {}
    for i, leg in enumerate(LEGS):
        sd = SIDE[leg]; fr = FRONT[leg]; key = 'f' if fr else 'h'
        p, sw, step, ph_ = P.paw(i, t)
        meta = _mix(w, 'meta', key) * v3(1, sd, 1); pole = _mix(w, 'pole', key) * v3(1, sd, 1); pawd = _mix(w, 'paw', key) * v3(1, sd, 1)
        Rh = rz(yaw); Rpw = rz(ph_); fwp = v3(math.cos(ph_), math.sin(ph_), 0.0)      # a planted paw keeps the heading it landed with
        if fr: base = hc + Gc @ (RT[LEGB[leg][0]] - RH['spine4'])
        else: base = tr['pelvis'][1] + R_pel @ (RH[LEGB[leg][1]] - RH['pelvis'])
        piv = (hc + Gc @ (RH[LEGB[leg][0]] - RH['spine4'])) if fr else base     # the limb swings about the top of the scapula / the hip
        lean = float(np.dot(p - piv, fwd))                   # paw ahead (+) or behind (-) of it
        fl = 0.0; pd = 0.0; lift = 0.0
        if sw >= 0:
            big = clamp(step / 0.06) ** 0.5
            hmax = (lerp(0.030, 0.040, trot) if fr else lerp(0.022, 0.030, trot)) * big
            lift = hmax * math.sin(math.pi * sw ** 0.8) ** 1.3
            # swing: the carpus folds (the paw trails, then reaches), the hock folds less
            fl = (R_(72) if fr else R_(30)) * big * math.sin(math.pi * clamp(sw / 0.85) ** 0.9)
            pd = (R_(50) if fr else R_(35)) * big * math.sin(math.pi * sw ** 0.7) * (1 - sw)
        else:
            # stance: as the leg goes back the pastern leans with it a little (the paw stays flat)
            fl = clamp(-lean / 0.12, -0.5, 1.0) * (R_(7) if fr else R_(16)) * up
        # heel-off: late in stance the dog rolls onto its toes (the toe tip stays put, the paw joint rises);
        # this is what lets a short leg take a full stride. It carries on into the start of the swing.
        ho = sstep(0.045, 0.125, -lean) * up * (1 - ck); Lp = BLEN[LEGB[leg][4]]
        a0 = 0.3217                                          # the resting paw points 18 degrees down to the toe tip
        p0_ = p; meta0_ = Rh @ (ry(fl) @ meta)               # ry(+) turns a down-pointing bone backwards
        def heel(ho_):
            th_ = ho_ * R_(58)
            q_ = p0_ + v3(0, 0, lift) + fwp * (Lp * (math.cos(a0) - math.cos(a0 + th_))) + v3(0, 0, Lp * (math.sin(a0 + th_) - math.sin(a0)))
            return q_, unit(lerp(meta0_, unit(q_ - base), min(0.55 * ho_, 0.8))), th_
        if sw < 0 and ck == 0 and up > 0.5 and -lean > 0.03:
            # a planted paw the leg can no longer reach (a long stance while the gait changes, the outer legs in a
            # turn): the heel comes up further instead of the toe being dragged along the floor
            nm_ = LEGB[leg]; l1_, l2_, l3_ = BLEN[nm_[1]], BLEN[nm_[2]], BLEN[nm_[3]]; am_ = R_(170.0 if fr else 168.0)
            lim_ = 0.945 * math.sqrt(l1_ * l1_ + l2_ * l2_ - 2 * l1_ * l2_ * math.cos(am_))
            a_ = (hc + Gc @ (RH[nm_[0]] - RH['spine4']) + (Gc @ ry(clamp(-lean / 0.30, -0.3, 0.3))) @ (RT[nm_[0]] - RH[nm_[0]])) if fr else base
            def over_(ho_):
                q_, m_, _ = heel(ho_); return float(np.linalg.norm(q_ - m_ * l3_ - a_)) - lim_
            if over_(ho) > 0:
                lo_, hi_ = ho, 1.5
                if over_(hi_) < 0:
                    for _ in range(14):
                        mid_ = 0.5 * (lo_ + hi_)
                        if over_(mid_) > 0: lo_ = mid_
                        else: hi_ = mid_
                ho = hi_
        p, meta, th = heel(ho)
        pawd = Rpw @ (ry((fl * 0.4 if sw >= 0 else 0.0) + pd + th) @ pawd)
        pole = Rh @ pole
        scap = clamp(-lean / 0.30, -0.3, 0.3) if fr else 0.0
        # carried: a paw that cannot reach its place lets go and hangs
        if ck > 0:
            Lmax = sum(BLEN[n] for n in LEGB[leg][1:4])
            reach = float(np.linalg.norm(p - base)) / Lmax
            g = ck * sstep(0.96, 1.10, reach) if ck < 1 else 1.0
            if held['loose'] is not None: g = max(held['loose'], ck * sstep(0.90, 1.08, reach))      # (lifted slowly: each paw stays on the floor until the leg has run out)
            lag = held['lag']; cfw = v3(math.cos(held['face']), math.sin(held['face']), 0); clf = v3(-cfw[1], cfw[0], 0)
            body_dn = (Gc if fr else R_pel) @ v3(0, 0, -1)
            dn = unit(v3(0, 0, -1) * 0.88 + body_dn * 0.12)     # limbs hang by gravity, a little by habit
            tk = held['tuck']; dr = held['drape']
            if fr:
                hang = base + dn * lerp(0.165, 0.12, dr) + cfw * lerp(-0.012, 0.085, dr) + clf * sd * 0.004 + lag * 1.0
                hm = unit(dn * 1.0 - cfw * lerp(0.45, -0.5, dr)); hp_ = unit(dn * 1.0 + cfw * lerp(0.15, 0.6, dr))
                hpole = -cfw + v3(0, 0, 0.2)
            else:
                hang = base + dn * lerp(0.150, 0.085, tk) + cfw * lerp(0.030, 0.085, tk) + clf * sd * lerp(0.0, 0.02, tk) + lag * 1.15
                hm = unit(dn * 1.0 + cfw * lerp(0.45, 1.3, tk)); hp_ = unit(dn * 0.9 + cfw * 0.5)
                hpole = cfw + clf * sd * lerp(0.15, 0.6, tk) + v3(0, 0, 0.3)
            # (new keys, 0 = as before) limp: the hanging legs are not the standing ones: the fore legs fold at elbow and
            # wrist, the hind legs trail down and back with the toes pointed, no two alike; paddle: they tread the air
            lp_ = held['limp']; pdl = held['paddle']
            if lp_ > 0 or pdl > 0:
                un = vnoise(t * 0.5 + 3.1 * i, 77.0); ph_p = 2 * math.pi * 3.1 * t + (0.0 if leg in ('LF', 'RH') else math.pi) + (0.5 if fr else 0.0)
                if fr:
                    h2 = base + dn * (0.100 + 0.012 * sd * 0.6 + 0.008 * un) + cfw * (0.050 - 0.014 * sd) + clf * sd * 0.007 + lag * v3(1.4, 1.4, 0.3)
                    hm2 = unit(dn * 1.0 - cfw * 0.10); hp2 = unit(dn * 1.0 - cfw * 0.75)
                    h2 = h2 + held['slack'] * (dn * 0.052 - cfw * (0.022 - 0.010 * sd))          # slack: the whole weight is on the hands, the legs hang almost at full length
                else:
                    h2 = base + dn * (0.128 - 0.010 * sd * 0.6 + 0.008 * un) - cfw * (0.040 + 0.016 * sd) + clf * sd * 0.014 + lag * v3(1.7, 1.7, 0.3)
                    hm2 = unit(dn * 1.0 - cfw * 0.20); hp2 = unit(dn * 1.0 - cfw * 0.05)
                    h2 = h2 + held['slack'] * (dn * 0.040 + cfw * (0.030 + 0.012 * sd))
                hang = hang - lag * v3(0, 0, (1.0 if fr else 1.15) * lp_ * 0.7)          # (a limp leg is not pushed up into the body when the lift slows)
                hang = lerp(hang, h2, lp_); hm = unit(lerp(hm, hm2, lp_)); hp_ = unit(lerp(hp_, hp2, lp_))
                hang = hang + pdl * (cfw * (0.034 if fr else 0.030) * math.sin(ph_p) + dn * (-0.020) * max(0.0, math.cos(ph_p)))
                hp_ = unit(hp_ + cfw * 0.5 * pdl * math.cos(ph_p))
            # settling on a surface (a lap): the paws find it and the legs fold as if lying down
            sf = held['surface']
            if sf is not None:
                st_ = held['settle']
                if st_ is None:                              # by itself: only when it comes DOWN onto the surface (not on the way up past it)
                    dz = float(c['chest'][2]) - sf; cb = carry(t - 0.12)
                    down = cb is not None and cb.get('chest') is not None and float(cb['chest'][2]) >= float(c['chest'][2]) - 1e-4
                    st_ = (1 - sstep(0.015, 0.11, dz)) * sstep(-0.05, -0.01, dz) * (1.0 if down else 0.0)
                Lp = POST['lie'][key]
                ax = hip + cfw * (Lp['x'] - HIPC[0] - POST['lie']['hip_dx']) + clf * Lp['y'] * sd
                rest = v3(ax[0], ax[1], sf + Lp['z'])
                if fr: rest = base + cfw * 0.085 + clf * sd * 0.006; rest[2] = sf + Lp['z']
                hang = lerp(hang, rest, st_)
                hm = unit(lerp(hm, rz(held['face']) @ (np.asarray(Lp['meta'], float) * v3(1, sd, 1)), st_))
                hp_ = unit(lerp(hp_, rz(held['face']) @ (np.asarray(Lp['paw'], float) * v3(1, sd, 1)), st_))
                hpole = lerp(hpole, rz(held['face']) @ (np.asarray(Lp['pole'], float) * v3(1, sd, 1)), st_)
            p = lerp(p, hang, g); meta = unit(lerp(unit(meta), hm, g)); pawd = unit(lerp(unit(pawd), hp_, g)); pole = lerp(pole, hpole, g)
            scap *= (1 - g)
        legs[leg] = dict(p=p, meta=meta, paw=pawd, pole=pole, scap=scap, swing=sw, lift=lift)
    # ---- head: quick turns with holds
    j = int(np.searchsorted(P.fxt, t, side='right')) - 1; j = max(j, 0)
    def aim(f, hp):
        if f['at'] is not None:
            dv = np.asarray(f['at'](t) if callable(f['at']) else f['at'], float) - hp; pt = math.atan2(dv[2], math.hypot(dv[0], dv[1]))
            pt = clamp(pt, -R_(50), R_(9)) + 0.14 * clamp(pt - R_(9), 0.0, R_(60))      # looking up: the head tips back ~17 degrees at most (26 looked like a howl), the eyes do the rest
            return (math.atan2(dv[1], dv[0]) - yaw + math.pi) % (2 * math.pi) - math.pi, pt, f['tilt']
        q = lerp(1.0, 0.35, gk) if f['idle'] else 1.0       # walking: mostly ahead
        return f['yaw'] * q, f['pitch'] * q, f['tilt']
    hp0 = hc + Gc @ (RH['head'] - RH['spine4'])
    y1, p1, r1 = aim(P.fx[j], hp0); y0, p0, r0 = aim(P.fx[j - 1], hp0) if j > 0 else (y1, p1, r1)
    ang = math.degrees(math.hypot(y1 - y0, p1 - p0)); dur = P.fx[j].get('turn') or 0.11 + 0.0028 * ang       # a 40 degree turn takes ~0.22 s
    e = sstep5((t - P.fx[j]['t']) / dur)
    tl = t - P.fx[j]['t'] - dur
    if tl > 0: e += 0.05 * math.exp(-tl / 0.07) * math.sin(tl / 0.07 * 2.2)           # a small settle after the turn
    hy = clamp(lerp(y0, y1, e), -R_(85), R_(85)); hpit = lerp(p0, p1, e); hroll = lerp(r0, r1, e)
    hpit += -R_(4) * gk - R_(56) * sn + R_(3) * math.sin(2 * math.pi * 5.5 * t) * sn + R_(1.2) * br * pant
    hy = hy * (1 - sn * 0.8) + R_(10) * sn * vnoise(t * 1.3, P.seed + 31)
    hroll += shk(0.0, R_(38)); hy *= (1 - shake)
    hpit += (dzs / A) * R_(2.0) * gk if A > 0 else 0.0                           # the head nods a little with each fore step
    if ck > 0: hpit += R_(6) * ck
    hy += R_(1.3) * vnoise(t * 1.1, P.seed + 51) * (1 - shake); hpit += R_(0.9) * vnoise(t * 0.9, P.seed + 52)
    stroke = clamp(over.get('stroke', _carry_get(cdict, 'stroke', 0.0)))      # a hand on its head / neck: it leans into it, eyes half shut
    if stroke > 0:
        sd_ = over.get('stroke_side', _carry_get(cdict, 'stroke_side', 0.0))
        hpit += R_(9) * stroke * (0.7 + 0.3 * math.sin(2 * math.pi * 0.55 * t)); hroll += R_(11) * stroke * sd_; hy *= (1 - 0.6 * stroke)
    head_R = ypr(yaw + hy, clamp(hpit, -R_(70), R_(24) + R_(30) * sstep(0.2, 0.8, w['sit'])), hroll)      # (a sitting dog's whole front is tipped up: its head may follow)
    # the head turns only so far from the chest (held against a person it used to twist right round and the neck
    # stretched): past ~40 degrees it gives less and less, never more than HEAD_MAX; the eyes do the rest
    rv = rlog(Gc.T @ head_R); ra = float(np.linalg.norm(rv))
    kh_ = clamp(float(_carry_get(cdict, 'k', 0.0))); r0_ = R_(40 - 14 * kh_)          # (in someone's arms it cranes less: the face it looks at is close)
    if ra > r0_:
        lim = R_(HEAD_MAX + 45 * sn - 24 * kh_) - r0_; ra2 = r0_ + lim * math.tanh((ra - r0_) / lim); head_R = Gc @ rexp(rv * (ra2 / ra))
    # eyes: they go to the target at once (the head follows), up to ~28 degrees to the side and ~20 up or down
    def eye_at(f):
        if f['at'] is None: return 0.0, 0.0
        dv = head_R.T @ unit(np.asarray(f['at'](t) if callable(f['at']) else f['at'], float) - hp0)
        return clamp(math.atan2(dv[1], dv[0]), -R_(28), R_(28)), clamp(math.atan2(dv[2], math.hypot(dv[0], dv[1])), -R_(20), R_(20))
    ey1, ep1 = eye_at(P.fx[j]); ey0, ep0 = eye_at(P.fx[j - 1]) if j > 0 else (ey1, ep1)
    ee = sstep5((t - P.fx[j]['t']) / 0.07); eye = (lerp(ey0, ey1, ee) * (1 - shake), lerp(ep0, ep1, ee) * (1 - shake))
    neck_pitch = -R_(10) * gk * up - R_(62) * sn - R_(4) * shake + (R_(2.2) * (dzs / A) * gk if A > 0 else 0.0)   # the neck gives with each fore step
    # ---- ears, jaw, eyes, tail
    ears = {}
    for sn_ in ('L', 'R'):
        lift = R_(14) * perk; turn = 0.0
        for (tf, es) in P.flicks:
            if es == sn_ and 0 <= t - tf < 0.22: lift += R_(26) * math.sin(math.pi * (t - tf) / 0.22) ** 2
        lift += -shk(0.03, R_(30)) * (1 if sn_ == 'L' else -1) - R_(10) * stroke - R_(24) * clamp(_carry_get(cdict, 'ears_back', 0.0))
        if abs(hy) > R_(20) and not P.fx[j]['idle']: lift += R_(8)
        ears[sn_] = (lift, turn)
    jaw = R_(17) * pant + R_(2.5) * pant * br
    blink = 0.0
    jb = int(np.searchsorted(P.blinks, t, side='right')) - 1
    if jb >= 0:
        tb = t - P.blinks[jb]
        if tb < 0.2: blink = math.sin(math.pi * tb / 0.2) ** 0.7
    blink = max(blink, shake, 0.55 * stroke, clamp(_carry_get(cdict, 'blink', 0.0)))
    sit_k = w['sit'] + w['lie']
    tail = []
    wf = 5.0
    for q in range(5):
        base_p = (R_(14) * sit_k if q == 0 else R_(-6) * sit_k) + R_(-5) * gk * (1 if q < 2 else 0) + R_(3) * wag + R_(15) * _carry_get(cdict, 'tail_down', 0.0)
        sway_y = R_(5) * gk * math.sin(2 * math.pi * (uL - 0.12 * q)) + R_(5.0) * vnoise(t * 0.7 - q * 0.22, P.seed + 40) * idle
        wag_y = wag * R_(9 + 4.5 * q) * math.sin(2 * math.pi * wf * t - 0.55 * q)
        tail.append((base_p, sway_y + wag_y + shk(0.34 + 0.03 * q, R_(16))))
    if wag > 0:                                            # a big wag moves the whole rear end
        R_pel = R_pel @ rz(wag * R_(2.2) * math.sin(2 * math.pi * wf * t + 0.6) * (1 - gk))
    S = dict(hip=hip, R_pel=R_pel, spine=spine, head_R=head_R, neck_pitch=neck_pitch, jaw=jaw, ears=ears, tail=tail, legs=legs,
             blink=blink, eye=eye, pant=pant, chest_s=chest_s, yaw=yaw, held=held, t=t, ground=G0, w=w, speed=v)
    return S

# ================================================================ Blender side
def _hex(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)

def _link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    return o

def _mat(name, col, rough=0.5, coat=0.0, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; c = _hex(col) if isinstance(col, str) else col
    b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = c; m['afk_pro'] = 1
    return m

def _meta_mesh(name, elems, res=0.005, thresh=0.6):
    """metaball volumes -> mesh data (as realdog.py: an evaluated copy, no operators)"""
    mb = bpy.data.metaballs.new(name + '_mb'); mb.resolution = res; mb.render_resolution = res; mb.threshold = thresh
    K = 1.0 / 0.574 * 0.95
    for kind, co, size, rot in elems:
        e = mb.elements.new(type=kind); e.co = co; e.radius = size[0] * K if kind == 'BALL' else 1.0
        if kind == 'ELLIPSOID': e.size_x, e.size_y, e.size_z = (v * K for v in size)
        if kind == 'CAPSULE': e.radius = size[0] * K; e.size_x = size[1]
        if rot is not None: e.rotation = rot
        e.stiffness = 2.0
    mo = bpy.data.objects.new(name + '_mbo', mb); bpy.context.scene.collection.objects.link(mo)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg)); me.name = name
    bpy.data.objects.remove(mo); bpy.data.metaballs.remove(mb)
    return me

def _cap(a, b, r):
    a, b = Vector(a), Vector(b); d = b - a
    return ('CAPSULE', (a + b) / 2, (r, d.length / 2), Vector((1, 0, 0)).rotation_difference(d.normalized()))

def _ell(c, r, rot=None): return ('ELLIPSOID', c, r, rot)

def _body_elems():
    E = [
        _ell((0.055, 0, 0.203), (0.078, 0.058, 0.066)),            # ribcage
        _ell((-0.020, 0, 0.212), (0.075, 0.053, 0.051)),           # belly / back (tucked up behind the ribs)
        _ell((-0.090, 0, 0.212), (0.058, 0.053, 0.053)),           # loin and rump
        _cap((0.080, 0, 0.232), (0.150, 0, 0.305), 0.040),         # neck
        _ell((0.175, 0, 0.345), (0.054, 0.047, 0.041)),            # skull, a flat top
        _ell((0.233, 0, 0.325), (0.036, 0.025, 0.026)),            # stop / nose bridge
        _ell((0.260, 0, 0.317), (0.034, 0.021, 0.020)),            # muzzle, a terrier's long snout
        _ell((0.150, 0, 0.300), (0.040, 0.036, 0.040)),            # back of the head into the neck
    ]
    for s in (1, -1):
        yf, yh = 0.042 * s, 0.045 * s
        E += [_ell((0.205, 0.024 * s, 0.319), (0.030, 0.027, 0.026)),                      # cheeks
              _ell((0.098, 0.040 * s, 0.200), (0.040, 0.026, 0.055)),                      # shoulder
              ('BALL', (0.058, yf, 0.152), (0.0215,), None),                               # elbow
              _cap((0.064, yf, 0.150), (0.065, yf, 0.100), 0.0185),                        # forearm: fuller above
              _cap((0.065, yf, 0.100), (0.066, yf, 0.050), 0.0150),
              ('BALL', (0.066, yf, 0.048), (0.0160,), None),                               # carpus
              _cap((0.066, yf, 0.048), (0.074, yf, 0.022), 0.0135),                        # pastern
              _ell((0.088, yf, 0.0135), (0.029, 0.0205, 0.0135)),                          # front paw
              _ell((-0.085, 0.043 * s, 0.185), (0.048, 0.030, 0.060)),                     # thigh
              ('BALL', (-0.062, yh, 0.150), (0.0230,), None),                              # stifle
              _cap((-0.068, yh, 0.150), (-0.094, yh, 0.110), 0.0200),                      # gaskin: muscle above,
              _cap((-0.094, yh, 0.110), (-0.116, yh, 0.078), 0.0150),                      # tendon below
              ('BALL', (-0.121, yh, 0.074), (0.0155,), None),                              # the point of the hock
              _cap((-0.118, yh, 0.072), (-0.110, yh, 0.022), 0.0120),                      # rear pastern
              _ell((-0.097, yh, 0.0130), (0.028, 0.0195, 0.0128))]                         # hind paw
    T = [RH['tail1']] + [RT[n] for n in TAIL]
    for i in range(5): E.append(_cap(tuple(T[i]), tuple(T[i + 1]), lerp(0.0135, 0.0085, i / 4)))
    return E

def _ear_mesh(s):
    """button ear as in realdog.py (a flap that rises from the skull and folds forward), in this module's frame"""
    bm = bmesh.new(); W0, Ht, fold = 0.052, 0.058, 0.014
    vs = [bm.verts.new(v) for v in ((-W0 / 2, 0, 0), (W0 / 2, 0, 0), (0.01, Ht, 0))]; bm.faces.new(vs)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
    def bend(h):
        n = 24; y = z = 0.0; dh = h / n
        for i in range(n):
            hh = (i + 0.5) * dh; phi = R_(155) * max(0.0, min(1.0, (hh - fold) / 0.014))
            y -= math.sin(phi) * dh; z += math.cos(phi) * dh
        return y, z
    for v in bm.verts:
        x, h = v.co.x, v.co.y; y, z = bend(h)
        v.co = Vector((x, y - 0.004 * math.sin(max(0, min(1, (x + W0 / 2) / W0)) * math.pi), z))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.0025)
    from mathutils import Euler
    M = Matrix.Translation((0.031 * s, 0.006, 0.05)) @ Euler((R_(-6), R_(22) * s, R_(-12) * s)).to_matrix().to_4x4() @ Matrix.Diagonal((s, 1, 1, 1))
    for v in bm.verts:
        o = M @ v.co; v.co = Vector((0.175 - o.y, o.x, 0.321 + o.z))       # old frame (faces -y) -> x forward
    if s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm

def _seg_dist(P, a, b):
    ab = b - a; L2 = float(ab @ ab); tpar = np.clip(((P - a) @ ab) / max(L2, 1e-12), 0, 1)
    return np.linalg.norm(P - (a + tpar[:, None] * ab), axis=1)

def _weights(P, comp):
    """skin weights by distance to the bones (numpy; no bpy operator). comp: 0 body, 1 jaw, 2 ear L, 3 ear R"""
    nb = len(BN); n = len(P); Wt = np.zeros((n, nb))
    rad = {}                                             # how far a leg bone's pull reaches
    for nme in BN:
        base = nme.split('.')[0]
        rad[nme] = {'scapula': 0.045, 'humerus': 0.050, 'radius': 0.040, 'metacarpus': 0.032, 'paw_f': 0.034,
                    'femur': 0.046, 'tibia': 0.040, 'metatarsus': 0.032, 'paw_h': 0.034}.get(base, None)
    for j, nme in enumerate(BN):
        base = nme.split('.')[0]
        if base in ('jaw', 'ear1', 'ear2'): continue
        a, b = RH[nme], RT[nme]
        if base == 'head': a = v3(0.165, 0, 0.335); b = v3(0.275, 0, 0.318)     # the skull's own axis
        if base == 'pelvis': a = v3(-0.060, 0, 0.240); b = v3(-0.135, 0, 0.225)
        d = _seg_dist(P, a, b)
        wj = 1.0 / (d * d + 1e-5) ** 2
        if rad[nme] is not None:
            r = rad[nme]; cut = 1 - np.clip((d - r) / (0.8 * r), 0, 1); wj = wj * cut * cut * (3 - 2 * cut)
            s = 1.0 if nme.endswith('.L') else -1.0
            wj = wj * (P[:, 1] * s > -0.004)
            if base == 'scapula': wj = wj * 0.6
            if base == 'humerus': wj = wj * 0.8
        if base.startswith('tail'): wj = wj * (P[:, 0] < -0.118) * (P[:, 2] > 0.222 + ((-0.135 - P[:, 0]) * 0.3))
        if base in ('spine1', 'spine2', 'spine3', 'spine4', 'pelvis'): wj = wj * 1.0
        Wt[:, j] = wj
    Wt[comp != 0] = 0.0
    Wt[comp == 1, BN.index('jaw')] = 1.0; Wt[comp == 4, BN.index('femur.L')] = 1.0; Wt[comp == 5, BN.index('femur.R')] = 1.0
    for cid, sn in ((2, 'L'), (3, 'R')):
        m = comp == cid
        if not m.any(): continue
        a = RH['ear1.' + sn]; z = P[m, 2] - a[2]; x = P[m, 0] - a[0]
        k2 = np.clip((np.maximum(z, 0) / 0.02) * 0.6 + np.clip(x / 0.02, 0, 1) * 0.6, 0, 1)   # past the fold: the tip
        kh = np.clip(1 - z / 0.008, 0, 1) * (x < 0.01)                                         # the root stays on the skull
        Wt[m, BN.index('ear2.' + sn)] = k2 * (1 - kh); Wt[m, BN.index('ear1.' + sn)] = (1 - k2) * (1 - kh); Wt[m, BN.index('head')] = kh
    return Wt

def _trunk_keeps(P, Wt, comp):
    """(round 5) the belly, flank and breast stay with the trunk: by distance alone the skin of the belly was pulled by the
    shin next to it, and with the hind leg folded (lying, on a lap) it went up with the knee like a web and left the flank
    hollow. A point nearer the trunk's own shape than the leg's keeps only the trunk's bones."""
    q = lambda c, r: np.linalg.norm((P - np.array(c)) / np.array(r), axis=1)
    tr = np.minimum.reduce([q((0.055, 0, 0.203), (0.078, 0.058, 0.066)), q((-0.020, 0, 0.212), (0.075, 0.053, 0.051)), q((-0.090, 0, 0.212), (0.058, 0.053, 0.053))])
    ay = np.abs(P[:, 1]); Q = np.stack([P[:, 0], ay, P[:, 2]], 1); ql = lambda c, r: np.linalg.norm((Q - np.array(c)) / np.array(r), axis=1)
    hind = np.minimum.reduce([ql((-0.085, 0.043, 0.185), (0.048, 0.030, 0.060)), _seg_dist(Q, v3(-0.066, 0.045, 0.160), v3(-0.064, 0.045, 0.140)) / 0.0235,
                              _seg_dist(Q, v3(-0.064, 0.045, 0.148), v3(-0.118, 0.045, 0.072)) / 0.0200])
    k = np.clip((hind - tr) / TK_W + TK_0, 0, 1); k = k * k * (3 - 2 * k); k[(comp != 0) | (P[:, 2] < 0.12)] = 0.0
    hj = [BN.index(n + sn) for n in ('femur', 'tibia', 'metatarsus', 'paw_h') for sn in ('.L', '.R')]
    Wt = Wt.copy(); Wt[:, hj] *= (1 - k)[:, None]
    lo = [j for j in hj if not BN[j].startswith('femur')]
    return Wt

TK_W, TK_0 = 0.35, 0.5
THIGH = ((-0.069, 0.037, 0.169), (0.048, 0.027, 0.031))      # centre, half-sizes (along the femur, sideways, across)
def _smooth_weights(Wt, edges, comp, it=4):
    n = len(Wt); a, b = edges[:, 0], edges[:, 1]
    keep = comp[a] == comp[b]; a, b = a[keep], b[keep]
    deg = np.zeros(n); np.add.at(deg, a, 1); np.add.at(deg, b, 1); deg = np.maximum(deg, 1)
    for _ in range(it):
        acc = np.zeros_like(Wt); np.add.at(acc, a, Wt[b]); np.add.at(acc, b, Wt[a])
        new = 0.5 * Wt + 0.5 * acc / deg[:, None]
        new[comp != 0] = Wt[comp != 0]; Wt = new
    idx = np.argsort(-Wt, axis=1)[:, 4:]                # keep the four strongest
    np.put_along_axis(Wt, idx, 0.0, axis=1)
    return Wt / np.maximum(Wt.sum(axis=1, keepdims=True), 1e-12)

def _tan(P, comp):
    """0 white .. 1 tan for rest points P (n,3): tan head (white blaze and chin), tan neck top, a saddle over the back,
    the rump round the tail, a patch on each haunch, a tan tail with a white tip; ragged edges"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; n = len(P)
    e = 0.012 * (np.sin(x * 190 + 1.3) * np.sin(y * 230 + 0.4) + 0.6 * np.sin(z * 310 + x * 140))
    k = np.zeros(n)
    head = (x > 0.118 + (0.33 - z) * 0.55 + e) & (z > 0.262)
    k[head] = 1.0
    neck_top = (x > 0.06) & (x <= 0.16) & (z > 0.262 + (x - 0.06) * 0.25 + e) ; k[neck_top] = 1.0
    saddle = (z > 0.208 + e) & (x > -0.20) & (x < 0.035 + e) & (np.abs(y) < 0.075)
    k[saddle] = np.clip((0.035 + e[saddle] - x[saddle]) / 0.02, 0, 1)
    k[np.linalg.norm(P - v3(-0.135, 0, 0.225), axis=1) < 0.062 + e] = 1.0
    for s in (1, -1): k[np.linalg.norm(P - v3(-0.090, 0.058 * s, 0.195), axis=1) < 0.034 + e] = 1.0
    k[(z < 0.150) | ((x > 0.055) & (z < 0.235) & (x < 0.16))] = 0.0                    # white legs, chest, belly
    blaze = (x > 0.17) & (np.abs(y) < 0.010 + 0.10 * np.clip(x - 0.215, 0, 1) + 0.25 * np.clip(x - 0.262, 0, 1)) & (z > 0.31)
    k[blaze] = 0.0
    k[(z < 0.306) & (x > 0.185)] = 0.0                                                 # chin
    k[comp == 1] = 0.0
    k[(comp == 2) | (comp == 3)] = 1.0
    th = comp >= 4; k[th] = np.clip((z[th] + e[th] - 0.160) / 0.006, 0, 1)            # (the haunch's patch goes on over the folded thigh)
    tail = (x < -0.14) & (z > 0.25); k[tail] = 1.0; k[tail & (z > 0.358)] = 0.0
    return k

def _fur_node_group():
    ng = bpy.data.node_groups.get('dog_fur_follow')
    if ng: return ng
    ng = bpy.data.node_groups.new('dog_fur_follow', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i = ng.nodes.new('NodeGroupInput'); o = ng.nodes.new('NodeGroupOutput'); d = ng.nodes.new('GeometryNodeDeformCurvesOnSurface')
    ng.links.new(i.outputs[0], d.inputs[0]); ng.links.new(d.outputs[0], o.inputs[0])
    return ng

def _hair_mat(name):
    """the coat of realdog.py: Principled Hair, melanin from the strand's `tan` attribute"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    try: h.model = 'CHIANG'
    except Exception: pass
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tan'; at.attribute_type = 'GEOMETRY'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.11; mr.inputs['To Max'].default_value = 0.62
    nt.links.new(at.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], h.inputs['Melanin'])
    h.inputs['Melanin Redness'].default_value = 0.78; h.inputs['Roughness'].default_value = 0.42
    h.inputs['Radial Roughness'].default_value = 0.55; h.inputs['Coat'].default_value = 0.18
    if 'Random Color' in h.inputs: h.inputs['Random Color'].default_value = 0.12
    if 'Random Roughness' in h.inputs: h.inputs['Random Roughness'].default_value = 0.15
    nt.links.new(h.outputs[0], out.inputs['Surface'])
    m.diffuse_color = _hex('#e9dcc6'); m['afk_pro'] = 1
    return m

def _add_fur(D, body, P, tris, comp, Wt, rng_seed, fur):
    """hair curves rooted on the rest mesh; a geometry-nodes modifier (Deform Curves on Surface) makes them follow
    the skinned body, so the coat bends with every joint"""
    rng = np.random.default_rng(rng_seed)
    A, B, C = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
    fn = np.cross(B - A, C - A); area = np.linalg.norm(fn, axis=1) / 2; cen = (A + B + C) / 3
    cmp_t = comp[tris[:, 0]]
    head = (cen[:, 0] > 0.13) & (cen[:, 2] > 0.275) & (cmp_t <= 1)
    tail = (cen[:, 0] < -0.14) & (cen[:, 2] > 0.25)
    dens = np.full(len(tris), 380000.0); dens[head] = 520000.0; dens[tail] = 420000.0; dens[(cmp_t == 2) | (cmp_t == 3)] = 700000.0
    exp_n = area * dens * fur
    cnt = rng.poisson(exp_n); ti = np.repeat(np.arange(len(tris)), cnt); n = len(ti)
    u = rng.random(n); w_ = rng.random(n); fl = u + w_ > 1; u[fl] = 1 - u[fl]; w_[fl] = 1 - w_[fl]
    bc = np.stack([1 - u - w_, u, w_], axis=1)
    root = A[ti] * bc[:, :1] + B[ti] * bc[:, 1:2] + C[ti] * bc[:, 2:3]
    VN = D['_vn']; nn = VN[tris[ti, 0]] * bc[:, :1] + VN[tris[ti, 1]] * bc[:, 1:2] + VN[tris[ti, 2]] * bc[:, 2:3]
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    x, y, z = root[:, 0], root[:, 1], root[:, 2]; c_ = cmp_t[ti]; hd = head[ti]; tl = tail[ti]
    # length and the way the coat lies (as realdog.py: short on paws and muzzle, longer on the body and tail)
    L = np.full(n, 0.011); L[z < 0.06] = 0.006; L[hd] = 0.006; L[hd & (x > 0.225)] = 0.0035; L[(c_ == 2) | (c_ == 3)] = 0.0028; L[tl] = 0.013
    L *= 0.75 + 0.5 * rng.random(n)
    comb = np.tile(v3(-0.8, 0, -0.6), (n, 1))                                   # back and sides: back and down
    comb[z < 0.15] = v3(-0.2, 0, -1)                                            # legs: down
    comb[(x > 0.07) & (z < 0.235) & (z >= 0.15) & ~hd] = v3(-0.1, 0, -1)        # chest: down
    comb[hd] = v3(-1, 0, -0.35); comb[hd & (x > 0.215)] = v3(-1, 0, 0.1)        # head: back; muzzle hair lies back
    comb[(c_ == 2) | (c_ == 3)] = v3(0.3, 0, 1.0)
    tdir = unit(RT['tail5'] - RH['tail1']); comb[tl] = v3(tdir[0] * 1.0 - 0.1, 0, tdir[2])
    comb = comb - nn * np.sum(comb * nn, axis=1, keepdims=True)
    comb /= np.maximum(np.linalg.norm(comb, axis=1, keepdims=True), 1e-9)
    jit = (rng.random((n, 3)) - 0.5) * 0.35
    segs = 4; pos = np.zeros((n, segs, 3)); q = root.copy()
    for k in range(segs):
        uu = k / (segs - 1); pos[:, k] = q
        d = nn * (0.55 - 0.45 * uu) + (comb + jit) * (0.5 + 0.6 * uu) + v3(0, 0, -0.25 * uu)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        q = q + d * (L / (segs - 1))[:, None]
    rad = np.tile(np.array([lerp(0.00045, 0.00008, k / (segs - 1)) for k in range(segs)]), n)
    tan = _tan(root, c_)
    cv = bpy.data.hair_curves.new(D['name'] + '_fur'); cv.add_curves([segs] * n)
    cv.attributes['position'].data.foreach_set('vector', pos.reshape(-1))
    ra = cv.attributes.get('radius') or cv.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', rad)
    ta = cv.attributes.new('tan', 'FLOAT', 'CURVE'); ta.data.foreach_set('value', tan)
    uvt = D['_uv'].reshape(-1, 3, 2)[ti]                 # the triangle's three corners in the per-face atlas
    suv = uvt[:, 0] * bc[:, :1] + uvt[:, 1] * bc[:, 1:2] + uvt[:, 2] * bc[:, 2:3]
    sa = cv.attributes.new('surface_uv_coordinate', 'FLOAT2', 'CURVE'); sa.data.foreach_set('vector', suv.reshape(-1))
    cv.materials.append(D['mats']['hair'])
    fo = _link(bpy.data.objects.new(D['name'] + '_fur', cv), D['root'])
    cv.surface = body; cv.surface_uv_map = 'UVMap'
    md = fo.modifiers.new('follow', 'NODES'); md.node_group = _fur_node_group()
    return fo, n

def build(name='dog', fur=None, lead=False, lead_len=1.3, collar='#7c2a24', seed=24, res=0.005):
    """the dog, standing at the world origin facing +x. fur: strand count factor (default env FUR or 1.0; 0 = no coat,
    for motion tests in Workbench). Returns D (dict): arm, body, fur, eyes, lids, nose, tongue, collar, tag, lead."""
    if fur is None: fur = float(os.environ.get('FUR', '1.0'))
    D = dict(name=name, mats={}); root = bpy.data.objects.new(name, None); root.empty_display_size = 0.05; _link(root); D['root'] = root
    D['mats']['hair'] = _hair_mat(name + '_hair'); D['mats']['skin'] = _mat(name + '_skin', '#d9c9b4', 0.7); D['mats']['skin_tan'] = _mat(name + '_skin_tan', '#9a6a3c', 0.7)
    # ---- mesh: body + lower jaw + ears, one object
    bm = bmesh.new(); comp = []
    me0 = _meta_mesh(name + '_b', _body_elems(), res); bm.from_mesh(me0); bpy.data.meshes.remove(me0)
    bm.verts.ensure_lookup_table(); comp += [0] * len(bm.verts)
    me1 = _meta_mesh(name + '_j', [_ell((0.243, 0, 0.300), (0.032, 0.0165, 0.0105)), _ell((0.205, 0, 0.300), (0.022, 0.020, 0.012))], 0.004)
    bm.from_mesh(me1); bpy.data.meshes.remove(me1); bm.verts.ensure_lookup_table(); comp += [1] * (len(bm.verts) - len(comp))
    for cid, s in ((2, 1), (3, -1)):
        eb = _ear_mesh(s); em = bpy.data.meshes.new('tmp'); eb.to_mesh(em); eb.free(); bm.from_mesh(em); bpy.data.meshes.remove(em)
        bm.verts.ensure_lookup_table(); comp += [cid] * (len(bm.verts) - len(comp))
    for cid, s in ((4, 1), (5, -1)):                      # the thigh's own flesh, inside the skin: with the hind leg folded the skin between knee and flank is a hollow cup, and this fills it
        eb = bmesh.new(); bmesh.ops.create_icosphere(eb, subdivisions=3, radius=1.0); fd = unit(RT['femur.L'] - RH['femur.L']); c_ = v3(*THIGH[0]) * v3(1, s, 1)
        Rt = frame(fd, v3(0, 1, 0))
        for v in eb.verts: v.co = Vector(tuple(c_ + Rt @ (np.array(v.co) * np.array(THIGH[1]))))
        em = bpy.data.meshes.new('tmp'); eb.to_mesh(em); eb.free(); bm.from_mesh(em); bpy.data.meshes.remove(em)
        bm.verts.ensure_lookup_table(); comp += [cid] * (len(bm.verts) - len(comp))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name + '_body'); bm.to_mesh(me); bm.free()
    nv = len(me.vertices); P = np.zeros(nv * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    comp = np.array(comp)
    tris = np.zeros(len(me.polygons) * 3, dtype=np.int32); me.polygons.foreach_get('vertices', tris); tris = tris.reshape(-1, 3)
    edges = np.zeros(len(me.edges) * 2, dtype=np.int32); me.edges.foreach_get('vertices', edges); edges = edges.reshape(-1, 2)
    for p in me.polygons: p.use_smooth = True
    vn = np.zeros(nv * 3); me.vertices.foreach_get('normal', vn); D['_vn'] = vn.reshape(-1, 3)
    # per-face UV atlas (each triangle its own cell: no overlaps, which is all the fur node needs)
    nt = len(tris); g = int(math.ceil(math.sqrt(nt))); ci = np.arange(nt); cx = (ci % g) / g; cy = (ci // g) / g; cs = 1.0 / g
    uv = np.zeros((nt, 3, 2)); uv[:, 0] = np.stack([cx + 0.1 * cs, cy + 0.1 * cs], 1); uv[:, 1] = np.stack([cx + 0.9 * cs, cy + 0.1 * cs], 1); uv[:, 2] = np.stack([cx + 0.1 * cs, cy + 0.9 * cs], 1)
    ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', uv.reshape(-1)); D['_uv'] = uv
    tanv = _tan(P, comp)
    ca = me.color_attributes.new('tan', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.repeat(tanv, 4))
    wb = me.color_attributes.new('wb', 'FLOAT_COLOR', 'POINT')         # Workbench: the coat's colours on the bare skin
    c0, c1 = np.array(_hex('#efe6d6')), np.array(_hex('#a8672f')); wb.data.foreach_set('color', (c0[None] * (1 - tanv[:, None]) + c1[None] * tanv[:, None]).reshape(-1))
    me.color_attributes.active_color = wb; me.color_attributes.render_color_index = me.color_attributes.find('wb')
    me.materials.append(D['mats']['skin']); me.materials.append(D['mats']['skin_tan'])     # two plain skins: any viewport mode shows the markings
    me.polygons.foreach_set('material_index', (tanv[tris].mean(axis=1) > 0.5).astype(np.int32))
    body = _link(bpy.data.objects.new(name + '_body', me), root); D['body'] = body
    body.add_rest_position_attribute = True
    Wt = _weights(P, comp); Wt = _smooth_weights(_trunk_keeps(P, Wt / np.maximum(Wt.sum(axis=1, keepdims=True), 1e-12), comp), edges, comp)
    D['_P'], D['_W'], D['_tris'], D['_comp'] = P, Wt, tris, comp
    for j, nme in enumerate(BN):
        vg = body.vertex_groups.new(name=nme)
        for i in np.nonzero(Wt[:, j] > 1e-4)[0]: vg.add([int(i)], float(Wt[i, j]), 'REPLACE')
    # ---- armature
    ad = bpy.data.armatures.new(name + '_rig'); arm = _link(bpy.data.objects.new(name + '_rig', ad), root); D['arm'] = arm
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for nme, par, h, tl in BONES:
        eb = ad.edit_bones.new(nme); eb.head = h; eb.tail = tl; eb.roll = 0.0
        if par: eb.parent = ad.edit_bones[par]; eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    D['_L'] = {b.name: np.array(b.matrix_local) for b in ad.bones}
    D['_Li'] = {n: np.linalg.inv(m) for n, m in D['_L'].items()}
    am = body.modifiers.new('rig', 'ARMATURE'); am.object = arm
    arm.display_type = 'WIRE'; arm.hide_render = True
    # ---- coat
    D['fur'] = None; D['strands'] = 0
    if fur > 0: D['fur'], D['strands'] = _add_fur(D, body, P, tris, comp, Wt, seed, fur)
    # ---- eyes (dark, wet: the lights give the highlight; `glint` is a tiny bright dot for flat-lit shots), lids, nose, tongue
    def sphere(nm, r, mat, seg=20, half=False):
        b2 = bmesh.new(); bmesh.ops.create_uvsphere(b2, u_segments=seg, v_segments=seg // 2, radius=r)
        if half: bmesh.ops.delete(b2, geom=[v for v in b2.verts if v.co.x < -r * 0.05], context='VERTS')
        m2 = bpy.data.meshes.new(nm); b2.to_mesh(m2); b2.free()
        for p in m2.polygons: p.use_smooth = True
        m2.materials.append(mat); return _link(bpy.data.objects.new(nm, m2), root)
    eye_m = _mat(name + '_eye', '#1c0f07', 0.03, coat=1.0); lid_m = _mat(name + '_lid', '#7a4f2a', 0.75)
    pup_m = _mat(name + '_pupil', '#050404', 0.03, coat=1.0); wht_m = _mat(name + '_eyewhite', '#b9ada0', 0.25, coat=0.6)
    glint_m = _mat(name + '_glint', '#ffffff', 0.2, emit=3.0)
    nose_m = _mat(name + '_nose', '#141111', 0.38, coat=0.35); tong_m = _mat(name + '_tongue', '#c9616b', 0.35, coat=0.3)
    D['rigid'] = []                                      # (object, bone, rest matrix 4x4)
    def rigid(o, bone, M): D['rigid'].append((o, bone, np.array(M))); o.matrix_world = Matrix(M); return o
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(i) for i in t) for t in tris]); D['_bvh'] = bvh
    D['eyes'] = []; D['lids'] = []; D['glints'] = []
    for s in (1, -1):
        hit = bvh.ray_cast(Vector((0.5, 0.020 * s, 0.349)), Vector((-1, 0, 0)))[0]
        c = (np.array(hit) if hit is not None else v3(0.222, 0.02 * s, 0.349)) + v3(-0.0045, 0, 0)
        eo = sphere(name + '_eye' + ('L' if s > 0 else 'R'), 0.0085, eye_m, 24)
        eo.data.materials.append(pup_m); eo.data.materials.append(wht_m)         # dark iris, black pupil, a little white behind: it shows at the corner when the eye turns
        for pl in eo.data.polygons:
            ang_ = math.degrees(math.acos(max(-1.0, min(1.0, pl.center.normalized().x)))); pl.material_index = 1 if ang_ < 24 else (0 if ang_ < 74 else 2)
        D['eyes'].append(rigid(eo, 'head', Matrix.Translation(c)))
        lid = sphere(name + '_lid' + ('L' if s > 0 else 'R'), 0.0094, lid_m, 20, half=True)
        D['lids'].append((rigid(lid, 'head', Matrix.Translation(c)), c))
        gl = sphere(name + '_glint' + ('L' if s > 0 else 'R'), 0.0013, glint_m, 8)
        D['glints'].append(rigid(gl, 'head', Matrix.Translation(c + v3(0.0068, 0.002 * s, 0.0042))))
    hit = bvh.ray_cast(Vector((0.5, 0, 0.333)), Vector((-1, 0, 0)))[0]
    c = (np.array(hit) if hit is not None else v3(0.29, 0, 0.333)) + v3(-0.003, 0, 0)
    D['nose'] = rigid(sphere(name + '_nose', 0.011, nose_m, 24), 'head', Matrix.Translation(c) @ Matrix.Diagonal((0.8, 1.2, 0.85, 1)))
    D['tongue'] = rigid(sphere(name + '_tongue', 0.012, tong_m, 16), 'jaw', Matrix.Translation((0.236, 0, 0.309)) @ Matrix.Diagonal((2.4, 1.05, 0.28, 1)))
    # ---- collar with ring and tag (on the neck bone), optional lead
    leather = _mat(name + '_leather', collar, 0.48, coat=0.15); steel = _mat(name + '_steel', '#b8b9bb', 0.25, metal=1.0)
    nd = unit(RT['neck1'] - RH['neck1']); cc = v3(0.112, 0, 0.270)
    b2 = bmesh.new()
    Mr = Matrix(np.vstack([np.column_stack([frame(np.cross([0, 1.0, 0], nd), [0, 1.0, 0]) @ np.diag([1.0, 1.0, 1.0]), cc]), [0, 0, 0, 1]]))
    seg, mseg, Rj, rmin = 48, 10, 0.045, 0.0055
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(mseg):
            bq = 2 * math.pi * j / mseg
            rr = Rj + rmin * math.cos(bq)
            vs.append(b2.verts.new((rr * math.cos(a) * 1.04, rr * math.sin(a) * 0.96, rmin * 2.0 * math.sin(bq))))
    for i in range(seg):
        for j in range(mseg):
            b2.faces.new((vs[i * mseg + j], vs[((i + 1) % seg) * mseg + j], vs[((i + 1) % seg) * mseg + (j + 1) % mseg], vs[i * mseg + (j + 1) % mseg]))
    cm = bpy.data.meshes.new(name + '_collar'); b2.to_mesh(cm); b2.free()
    for p in cm.polygons: p.use_smooth = True
    cm.materials.append(leather)
    D['collar'] = rigid(_link(bpy.data.objects.new(name + '_collar', cm), root), 'neck1', Mr)
    D['_ring'] = (np.array(Mr) @ np.array([-(Rj * 1.04 + 0.006), 0, 0, 1.0]))[:3]   # the lead's ring: on top, behind the neck
    D['_tagp'] = (np.array(Mr) @ np.array([Rj * 1.04 + 0.004, 0, 0, 1.0]))[:3]      # the tag: under the throat
    b2 = bmesh.new(); bmesh.ops.create_cone(b2, cap_ends=True, segments=24, radius1=0.0085, radius2=0.0085, depth=0.0018)
    tm = bpy.data.meshes.new(name + '_tag'); b2.to_mesh(tm); b2.free(); tm.materials.append(steel)
    D['tag'] = _link(bpy.data.objects.new(name + '_tag', tm), root)
    D['lead'] = None
    if lead:
        cu = bpy.data.curves.new(name + '_lead', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(31); cu.materials.append(leather)
        D['lead'] = _link(bpy.data.objects.new(name + '_lead', cu), root); D['lead_len'] = lead_len
    D['last'] = None
    pose(D, 0.0, Plan().stand(1.0))
    return D

def _apply(D, S, out):
    M = mats(out, {'spine2': S.get('chest_s', 1.0), 'spine3': S.get('chest_s', 1.0)})
    D['last'] = dict(S=S, out=out, M=M)
    if bpy is None: return
    arm = D['arm']; L, Li = D['_L'], D['_Li']
    for nme in BN:
        par = PAR[nme]
        Bm = Li[nme] @ (M[nme] if par is None else np.linalg.inv(M[par]) @ M[nme]) @ L[nme]
        arm.pose.bones[nme].matrix_basis = Matrix(Bm)
    for o, bone, M0 in D['rigid']: o.matrix_world = Matrix(M[bone] @ M0)
    ey_, ep_ = S.get('eye', (0.0, 0.0)); Re = np.eye(4); Re[:3, :3] = rz(ey_) @ ry(-ep_)     # the eyes turn to what it looks at
    for eo in D['eyes']:
        M0 = next(m for (o, bn, m) in D['rigid'] if o is eo); eo.matrix_world = Matrix(M['head'] @ M0 @ Re)
    # eyelids: a half shell that turns down over the eye
    b = S.get('blink', 0.0)
    for (lid, c) in D['lids']:
        T = np.eye(4); T[:3, 3] = c; Rl = np.eye(4); Rl[:3, :3] = ry(R_(lerp(-168, -6, b)))
        lid.matrix_world = Matrix(M['head'] @ T @ Rl)
    # tongue: out and down a little when panting
    pant = S.get('pant', 0.0)
    for (o, bone, M0) in D['rigid']:
        if o is D['tongue']:
            T = np.eye(4); T[:3, 3] = v3(0.020 * pant, 0, -0.004 * pant) + v3(-0.02 * (1 - pant), 0, 0.0)
            o.matrix_world = Matrix(M['jaw'] @ T @ M0)
    # the tag hangs straight down from the collar ring
    ring = (M['neck1'] @ np.append(D['_ring'], 1.0))[:3]; D['last']['ring'] = ring
    fw = M['neck1'][:3, :3] @ v3(1, 0, 0); fw[2] = 0; fw = unit(fw) if np.linalg.norm(fw) > 1e-6 else v3(1, 0, 0)
    Tm = np.eye(4); Tm[:3, :3] = np.stack([np.cross(fw, [0, 0, 1.0]) * -1, v3(0, 0, 1), fw], axis=1); Tm[:3, 3] = (M['neck1'] @ np.append(D['_tagp'], 1.0))[:3] + v3(0, 0, -0.012)
    D['tag'].matrix_world = Matrix(Tm)

def pose(D, t, plan=None, carry=None, lead_to=None, **over):
    """pose the dog for time t (seconds). plan: a Plan; carry: None or a function t -> None | dict(chest=(x, y, z) the
    point under the chest where the hand lifts, k=0..1 how much it is carried, face=heading, pitch=nose-up angle,
    roll, support=0..1 rump supported (no sag), tuck=0..1 hind legs gathered, drape=0..1 front paws over a forearm,
    limp=0..1 hanging legs fold and dangle (not the standing pose), paddle=0..1 they tread the air, ears_back=0..1,
    loose=0..1 the paws have left the floor (None: when they can no longer reach, or at k = 1), slack=0..1 limp legs hang at full length,
    blink=0..1 lids, tail_down=-1..1 the tail lowers (+) or lifts, breath= gain on the chest's breathing (new keys: absent = as before),
    surface=z of a lap it settles on, settle=0..1 (default: from the height above the surface)); lead_to: hand point.
    stroke=0..1 + stroke_side (it leans into a stroking hand); over: pant=0..1, wag=0..1, stroke=0..1. Returns the state (S)."""
    if plan is None:                                     # no timeline: it just stands (or is carried) and looks about
        plan = D.get('_plan') or Plan().stand(180.0).bake(); D['_plan'] = plan
    S = state(t, plan, carry, **over); out = solve(S); _apply(D, S, out)
    if lead_to is not None and D.get('lead') is not None: lead(D, lead_to)
    return S

# ---------------------------------------------------------------- contact helpers (for the human's hands)
def _skin(D, idx):
    """world position and normal of rest-mesh vertices idx on the posed body (linear blend skinning, as Blender does)"""
    M = D['last']['M']; P, Wt = D['_P'][idx], D['_W'][idx]; VN = D['_vn'][idx]
    Ms = np.stack([M[n] for n in BN])                          # (nb, 4, 4)
    Mv = np.einsum('vb,bij->vij', Wt, Ms)
    p = np.einsum('vij,vj->vi', Mv[:, :3, :3], P) + Mv[:, :3, 3]
    n = np.einsum('vij,vj->vi', Mv[:, :3, :3], VN); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return p, n

def _surf(D, origin, direction):
    """index of the rest-mesh vertex first hit by a ray (cached per ray)"""
    key = tuple(np.round(np.concatenate([origin, direction]), 4)); cache = D.setdefault('_rays', {})
    if key not in cache:
        P = D['_P']; d = unit(np.asarray(direction, float)); rel = P - np.asarray(origin, float)
        along = rel @ d; perp = np.linalg.norm(rel - along[:, None] * d, axis=1)
        cand = np.nonzero((perp < 0.012) & (D['_comp'] == 0))[0]
        cache[key] = int(cand[np.argmin(along[cand])]) if len(cand) else int(np.argmin(perp))
    return cache[key]

def contacts(D, fur=0.006):
    """after pose(): {'chest', 'rump', 'back', 'head', 'side_l', 'side_r': (point, normal), 'collar': (ring point,
    forward), 'paws': {leg: point}}; points sit `fur` metres above the skin (the coat's thickness under a hand)"""
    rays = {'chest': ((0.060, 0, -0.2), (0, 0, 1)), 'rump': ((-0.5, 0, 0.200), (1, 0, 0)), 'back': ((-0.02, 0, 0.6), (0, 0, -1)),
            'head': ((0.172, 0, 0.6), (0, 0, -1)), 'side_l': ((0.02, 0.5, 0.21), (0, -1, 0)), 'side_r': ((0.02, -0.5, 0.21), (0, 1, 0)),
            'belly': ((-0.03, 0, -0.2), (0, 0, 1)), 'rump_under': ((-0.105, 0, -0.2), (0, 0, 1))}
    idx = np.array([_surf(D, v3(*o), v3(*d)) for o, d in rays.values()])
    p, n = _skin(D, idx); C = {k: (p[i] + n[i] * fur, n[i]) for i, k in enumerate(rays)}
    M = D['last']['M']
    C['collar'] = (D['last'].get('ring', (M['neck1'] @ np.append(D['_ring'], 1.0))[:3]), unit(M['neck1'][:3, :3] @ v3(1, 0, 0)))
    C['paws'] = {leg: D['last']['S']['legs'][leg]['_joints'][3] for leg in LEGS}
    return C

def surface(D, origin, direction, fur=0.006):
    """after pose(): (point, normal) on the posed coat where a ray given in the REST dog's frame (x forward, y left, z up;
    standing square at the origin) first meets the body, e.g. surface(D, (0.05, 0.02, -0.2), (0, 0, 1)) = under the chest,
    2 cm to its left. `fur` metres over the skin."""
    p, n = _skin(D, np.array([_surf(D, v3(*origin), v3(*direction))])); return p[0] + n[0] * fur, n[0]

def stroke_path(D, n=16, side=0.0, fur=0.006, start=0.0, end=1.0):
    """points and normals for a stroking hand: from between the ears, down the neck, along the back to the tail's root.
    side -1..1 slides it down the right / left flank (+ = the dog's left). Follows the posed, deformed body."""
    axis = [v3(0.180, 0, 0.345), v3(0.150, 0, 0.318), v3(0.118, 0, 0.280), v3(0.085, 0, 0.240), v3(0.045, 0, 0.215), v3(0.0, 0, 0.21), v3(-0.045, 0, 0.21), v3(-0.095, 0, 0.212), v3(-0.125, 0, 0.212)]
    cum = np.concatenate([[0], np.cumsum([np.linalg.norm(axis[i + 1] - axis[i]) for i in range(len(axis) - 1)])]); cum /= cum[-1]
    idx = []
    for i in range(n):
        u = lerp(start, end, i / max(n - 1, 1)); c = np.array([np.interp(u, cum, [a[k] for a in axis]) for k in range(3)])
        a = side * R_(70) * sstep(0.25, 0.5, u)                 # the flank only exists behind the neck
        d = v3(0, math.sin(a), math.cos(a)); idx.append(_surf(D, c + d * 0.3, -d))
    p, nrm = _skin(D, np.array(idx))
    return p + nrm * fur, nrm

def lead(D, hand, slack=None, n=32):
    """the lead from the collar ring to `hand` (world point): a catenary of D['lead_len'] metres, lying on the ground where it reaches it"""
    a = np.asarray(D['last']['ring'], float); b = np.asarray(hand, float); Lr = D.get('lead_len', 1.3) if slack is None else float(np.linalg.norm(b - a)) + slack
    pts = catenary(a, b, Lr, n, D['last']['S'].get('ground', 0.0) + 0.004)
    D['last']['lead'] = pts
    if bpy is not None and D.get('lead') is not None:
        sp = D['lead'].data.splines[0]
        if len(sp.points) != n: return pts
        co = np.concatenate([pts, np.ones((n, 1))], axis=1); sp.points.foreach_set('co', co.reshape(-1)); D['lead'].data.update_tag()
    return pts

def catenary(a, b, L, n=32, floor=None):
    d = b - a; h = math.hypot(d[0], d[1]); vz = d[2]; chord = math.sqrt(h * h + vz * vz)
    if L <= chord * 1.0005 or h < 1e-6:
        pts = a[None] + np.linspace(0, 1, n)[:, None] * d[None]
    else:
        # solve sqrt(L^2 - v^2) = 2 a sinh(h / 2a) for a (bisection on q = h / 2a)
        target = math.sqrt(L * L - vz * vz) / h; lo, hi = 1e-6, 50.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if math.sinh(mid) / mid < target: lo = mid
            else: hi = mid
        q = (lo + hi) / 2; ac = h / (2 * q)
        x0 = h / 2 - ac * math.atanh(clamp(vz / L, -0.999999, 0.999999)); x = np.linspace(0, h, n)   # the lowest point's x
        z = ac * np.cosh((x - x0) / ac); z = z - z[0]
        pts = np.stack([a[0] + d[0] * x / h, a[1] + d[1] * x / h, a[2] + z], axis=1)
    if floor is not None: pts[:, 2] = np.maximum(pts[:, 2], floor)
    return pts
