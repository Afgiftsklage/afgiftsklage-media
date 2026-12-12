"""Eyes that move and lids that blink for the MakeHuman figures (12 Dec 2026).

The MPFB game rig has no face bones: the eyes are one mesh on the head bone, so the people never blinked and never
moved their eyes. setup(P) adds four bones under 'head' at build time (eye_l/r at each eyeball's fitted centre,
lid_l/r on the same pivot for the upper lid), moves each eyeball's vertices to its eye bone and gives the upper-lid skin
and upper lashes a falloff weight to the lid bone, so turning the lid bone about the eye's sideways axis slides the
lid down over the eyeball, the way a real lid moves. MakeHuman's left (+x in MPFB space) is the figure's left.
"""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix

LID_OPEN = 0.0          # lid bone angle at rest (deg)
LID_SHUT = 38.0         # degrees down for a full blink (upper margin from ~+4 mm to under the lower margin)

def _pts(o, dg):
    """rest-shape vertex positions with the ORIGINAL vertex order (shape keys on; subsurf, masks and other modifiers
    off, else the indices would not match the mesh's own vertices)"""
    was = [(m, m.show_viewport) for m in o.modifiers]
    for m, _ in was: m.show_viewport = False
    dg.update()
    e = o.evaluated_get(dg); m = e.to_mesh()
    a = np.array([tuple(v.co) for v in m.vertices]); e.to_mesh_clear()
    for m, v in was: m.show_viewport = v
    assert len(a) == len(o.data.vertices)
    return a

def _sphere(c):
    A = np.c_[2 * c, np.ones(len(c))]; b = (c ** 2).sum(1)
    s = np.linalg.lstsq(A, b, rcond=None)[0]; cen = s[:3]
    return cen, math.sqrt(s[3] + cen @ cen)

def _kind(o):
    n = o.name.lower()
    if 'high-poly' in n or 'low-poly' in n: return 'eyes'
    if 'eyelash' in n: return 'lash'
    return None

def _setw(o, gname, idx_w, head_reduce=True):
    g = o.vertex_groups.get(gname) or o.vertex_groups.new(name=gname)
    hg = o.vertex_groups.get('head')
    for i, w in idx_w:
        if w <= 0: continue
        g.add([int(i)], float(w), 'REPLACE')
        if head_reduce and hg is not None:
            try: hw = hg.weight(int(i))
            except RuntimeError: hw = 0.0
            if hw > 0: hg.add([int(i)], max(0.0, hw * (1.0 - w)), 'REPLACE')

def lid_weight(rel, R):
    """upper-lid falloff for points rel (mm, eye-centred, MPFB axes: -y forward, +z up): 1 at the lid margin over the
    eyeball, fading out up towards the brow, sideways towards the corners and outwards from the eyeball's surface"""
    x, y, z = rel[:, 0], rel[:, 1], rel[:, 2]
    r = np.linalg.norm(rel, axis=1)
    R = R * 1000
    front = y < -4.0
    wz = np.clip(1.0 - (z - 6.0) / 6.0, 0, 1) * (z > 2.6)
    wx = np.clip(1.0 - (np.abs(x) - 8.0) / 6.0, 0, 1)
    wr = np.clip(1.0 - (r - (R + 2.5)) / 4.0, 0, 1) * (r > R - 0.2)
    return np.where(front, wz * wx * wr, 0.0)

def setup(P):
    """add eye + lid bones and weights to figure P (call once, right after human.build)"""
    if P.get('face'): return P['face']
    arm = P['arm']; dg = bpy.context.evaluated_depsgraph_get()
    old = arm.data.pose_position; arm.data.pose_position = 'REST'; dg.update()
    eyes = next(o for o in P['own'] if _kind(o) == 'eyes')
    lash = next((o for o in P['own'] if _kind(o) == 'lash'), None)
    Ma = arm.matrix_world.inverted()
    E = _pts(eyes, dg)
    info = {}
    for s, sg in (('l', 1), ('r', -1)):
        idx = np.where(E[:, 0] * sg > 0)[0]
        cen, R = _sphere(E[idx])
        info[s] = dict(cen=cen, R=R, eye_idx=idx)
    # bones (armature space = mesh space here: the meshes sit on the armature with an identity parent matrix)
    M_e = Ma @ eyes.matrix_world
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for s in ('l', 'r'):
        c = M_e @ Vector(info[s]['cen'])
        for nm in ('eye_' + s, 'lid_' + s):
            b = eb.new(nm); b.head = c; b.tail = c + Vector((0, -0.02, 0)); b.roll = 0.0
            b.parent = eb['head']; b.use_deform = True
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights
    for s in ('l', 'r'):
        g = eyes.vertex_groups.get('eye_' + s) or eyes.vertex_groups.new(name='eye_' + s)
        ids = [int(i) for i in info[s]['eye_idx']]
        g.add(ids, 1.0, 'REPLACE')
        hg = eyes.vertex_groups.get('head')
        if hg: hg.remove(ids)
        cen, R = info[s]['cen'], info[s]['R']
        for o in (P['skin'], lash):
            if o is None: continue
            pts = _pts(o, dg)
            rel = (pts - cen) * 1000
            side = (pts[:, 0] - 0.0) * (1 if s == 'l' else -1) > 0
            w = lid_weight(rel, R) * side
            if o is lash: w = np.where(side & (rel[:, 2] > 0.5) & (rel[:, 1] < 0), 1.0, 0.0)   # upper lashes ride the lid
            hx = [g.index for g in o.vertex_groups if g.name.lower().startswith('helper')]
            if hx:                                       # MakeHuman helper geometry (masked out): leave it alone
                for v in o.data.vertices:
                    if w[v.index] > 0 and any(x.group in hx and x.weight > 0 for x in v.groups): w[v.index] = 0.0
            _setw(o, 'lid_' + s, [(i, w[i]) for i in np.where(w > 0.001)[0]])
    arm.data.pose_position = old
    pb = arm.pose.bones
    for s in ('l', 'r'):
        for nm in ('eye_' + s, 'lid_' + s): pb[nm].rotation_mode = 'XYZ'
    P['face'] = info
    return info

def eyes(P, yaw=0.0, pitch=0.0, blink=0.0, lid_follow=0.35):
    """eye direction in degrees (yaw > 0 to the figure's left, pitch > 0 down) and blink 0 open .. 1 shut.
    The upper lid follows a downward look by lid_follow (a real lid covers more of the eye when you look down)."""
    if not P.get('face'): setup(P)
    pb = P['arm'].pose.bones
    for s in ('l', 'r'):
        pb['eye_' + s].rotation_euler = (math.radians(-pitch), 0.0, math.radians(yaw))
        lid = LID_OPEN + blink * (LID_SHUT - LID_OPEN) + max(0.0, pitch) * lid_follow
        pb['lid_' + s].rotation_euler = (math.radians(-min(lid, LID_SHUT)), 0.0, 0.0)

# ---------- eye life: blinks, small darts, real 3D look targets (from the 50-tutorial study, 12 Dec 2026) ----------
BLINK_EVERY = (2.4, 4.8)      # seconds between blinks, calm (about one every 3-4 s); reading/focused uses READ_EVERY
READ_EVERY = (4.5, 8.0)       # fewer blinks while reading a phone or a slip
BLINK_SHAPE = (2.0, 1.5, 3.5) # frames at 24 fps: close, hold shut, open (close fast, open slower)
DART_EVERY = (0.7, 2.6)       # seconds between small eye darts (saccades) while looking at something
DART_DEG = (1.0, 3.5)         # dart size (deg); reading steps sideways instead
DART_FRAMES = 1.5             # a dart takes ~1-2 frames (saccades are 30-60 ms)
EYE_YAW_MAX, EYE_UP_MAX, EYE_DOWN_MAX = 30.0, 18.0, 28.0
FPS = 24.0

def _h(*a):
    """stable hash -> 0..1"""
    x = 0
    for v in a: x = (x * 1000003 + int(v)) & 0xFFFFFFFF
    x ^= x >> 13; x = (x * 0x5bd1e995) & 0xFFFFFFFF; x ^= x >> 15
    return (x & 0xFFFFFF) / float(0x1000000)

def _seed(P):
    return sum(map(ord, P['arm'].name)) * 7 + 3

def _events(seed, t, lo, hi, salt):
    """the event time at or before t, and the next one, from a seeded jittered sequence (no state: any frame order)"""
    gap = 0.5 * (lo + hi); n = int(t // gap) + 2
    def at(k): return k * gap + (_h(seed, salt, k) - 0.5) * (hi - lo) * 0.9
    k = n
    while at(k) > t: k -= 1
    return at(k), at(k + 1), k

def blink_amount(P, t, reading=False, extra=()):
    """0..1 lid closure at time t: seeded blinks plus extra blink start times (e.g. on a big head turn)"""
    seed = _seed(P)
    lo, hi = READ_EVERY if reading else BLINK_EVERY
    t0, _, k = _events(seed, t, lo, hi, 11)
    starts = [t0] + [s for s in extra if s <= t]
    c, hld, o = (f / FPS for f in BLINK_SHAPE)
    v = 0.0
    for s in starts:
        u = t - s
        if u < 0: continue
        full = _h(seed, 17, k) > 0.15            # about 1 in 7 blinks is a half blink
        a = 1.0 if full else 0.55
        if u < c: v = max(v, a * (u / c) ** 1.5)
        elif u < c + hld: v = max(v, a)
        elif u < c + hld + o:
            w = (u - c - hld) / o; v = max(v, a * (1 - w * w * (3 - 2 * w)))
    return v

def _dart(P, t, reading):
    """small gaze offset (yaw, pitch deg) that jumps every DART_EVERY seconds"""
    seed = _seed(P)
    t0, t1, k = _events(seed, t, *DART_EVERY, 23)
    def off(j):
        if reading:       # reading: short steps along a line, back to the start every ~4 steps
            return ((j % 4) * 2.2 - 3.3, 0.4 * ((j // 4) % 2))
        a = _h(seed, 29, j) * 2 * math.pi; r = DART_DEG[0] + _h(seed, 31, j) * (DART_DEG[1] - DART_DEG[0])
        return (r * math.cos(a), 0.6 * r * math.sin(a))
    a, b = off(k - 1), off(k)
    u = min(1.0, max(0.0, (t - t0) * FPS / DART_FRAMES))
    u = u * u * (3 - 2 * u)
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u

def _world(o):
    """o's world matrix from its own and its parents' current values, without a depsgraph update (None if a
    constraint or a non-object parent makes that unsafe)"""
    if o.constraints or o.parent_type not in ('OBJECT',): return None
    if o.parent is None: return o.matrix_basis.copy()
    pw = _world(o.parent)
    return None if pw is None else pw @ o.matrix_parent_inverse @ o.matrix_basis

def _head_mat(arm):
    """the head bone's pose matrix (armature space) chained from matrix_basis: spine, neck and head carry no
    constraints, so no update is needed (None if one does)"""
    pb = arm.pose.bones; chain = []
    b = pb['head']
    while b is not None:
        if b.constraints: return None
        chain.append(b); b = b.parent
    M = Matrix.Identity(4)
    for b in reversed(chain):
        rest = b.bone.matrix_local if b.parent is None else b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local
        M = M @ rest @ b.matrix_basis
    return M

def aim(P, target, update=False):
    """per-eye yaw/pitch (deg) that point each eye at a world point (both eyes converge on near things like a phone).
    Reads the head from the bones' own values and runs no view-layer update (12 Dec 2026, Reel 24: the update it
    used to run after a hold's grip fit moved the fitted fingers into the scanner on the first frame of a run);
    update=True, or a constraint in the chain, falls back to an update."""
    if not P.get('face'): setup(P)
    arm = P['arm']
    W = None if update else _world(arm)
    H = None if (update or W is None) else _head_mat(arm)
    if H is None:
        bpy.context.view_layer.update()
        W, H = arm.matrix_world, arm.pose.bones['head'].matrix
    bones = arm.data.bones
    out = {}
    for s in ('l', 'r'):
        M = W @ H @ (bones['head'].matrix_local.inverted() @ bones['eye_' + s].matrix_local)
        d = M.inverted() @ Vector(target)
        out[s] = (math.degrees(math.atan2(-d.x, d.y)), math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y))))
    return out

def life(P, t, look_at=None, reading=False, blinks=(), gaze=(0.0, 0.0), alive=1.0, lid_follow=0.35):
    """living eyes for time t (seconds): seeded blinks every ~3-4 s (fewer while reading), a 1-2 frame dart every
    0.7-2.6 s, and the eyes aimed at look_at (a world point: the phone screen, the inspector's face, a sign) so they
    hold it while the head moves and converge on near things. blinks: extra blink start times (blink on a head turn
    over ~25 deg, or as a beat before speaking). gaze: a fixed (yaw, pitch) offset in degrees when there is no target.
    Call after pose/look/hold_* for that frame; alive=0 freezes darts and blinks (stills for checks)."""
    if not P.get('face'): setup(P)
    dy, dp = _dart(P, t, reading) if alive else (0.0, 0.0)
    if look_at is not None: base = aim(P, look_at)
    else: base = {s: gaze for s in ('l', 'r')}
    b = blink_amount(P, t, reading, blinks) * alive
    pb = P['arm'].pose.bones
    for s in ('l', 'r'):
        yaw = max(-EYE_YAW_MAX, min(EYE_YAW_MAX, base[s][0] + dy * alive))
        pitch = max(-EYE_UP_MAX, min(EYE_DOWN_MAX, base[s][1] + dp * alive))
        pb['eye_' + s].rotation_euler = (math.radians(-pitch), 0.0, math.radians(yaw))
        lid = b * LID_SHUT + max(0.0, pitch) * lid_follow - max(0.0, -pitch) * 0.25
        pb['lid_' + s].rotation_euler = (math.radians(-max(-6.0, min(lid, LID_SHUT))), 0.0, 0.0)
    return b
