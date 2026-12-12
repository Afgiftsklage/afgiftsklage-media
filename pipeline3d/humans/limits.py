"""Human joint limits for the MakeHuman / MPFB figures (Mads, 11 Dec 2026: "the wrist looks broken ... make a rule
for a maximum bend for all joints, it has to look human").

Every joint is measured against its bind pose (the skin's rest shape = anatomical neutral): the child bone's turn
relative to its parent, split into SWING (the bone's direction bends away) and TWIST (it rolls about its own length).

  check(P)          per-frame report: every joint past its limit, in degrees (shot checks: 'over' must be 0)
  fix_wrist(P, s)   called by human._arm_to (and hold_phone) after the hand target is set: tries a few elbow
                    positions (a person drops or lifts the elbow before bending the wrist), then clamps whatever
                    wrist bend is still past the limit. The held prop turns with the hand.
  clamp_curl(...)   finger and thumb joint angles stay inside their range (used by human._curl / _turn)

Limits are comfortable ranges for film (a bit inside the medical maximum: AAOS / Norkin & White normal ROM), so a
pose never reads as strained. Wrist: flexion 80 / extension 70 / radial 20 / ulnar 30 (medical) -> 65 / 55 / 18 / 28.
"""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector

D = math.degrees
R = math.radians

# swing limits in degrees. Signed joints: (neg, pos) per hand-frame axis; cone joints: one max angle
WRIST = dict(flex=65.0, ext=55.0, radial=18.0, ulnar=28.0, twist=45.0)   # twist: the wrist skin can't roll far (no twist bone)
PULL_MAX = 14.0                 # cm the hand may come in towards the shoulder to spare the wrist
PULL_COST = 1.5                 # cost per cm (wrist cost is in degrees past the limit)
SPIN_COST = 0.08                # cost per degree of turning a hold about its free axis
ELBOW_ROLL = 60.0               # the forearm may roll (pronate / supinate) this far at the elbow to spare the wrist
CONE = {  # bone: (max swing deg, max twist deg) against the parent, from the bind pose
    'lowerarm': (150.0, 60.0),   # elbow: bends to ~150 (no backwards bend: IK pole keeps that)
    'upperarm': (130.0, 80.0),   # shoulder relative to the collar bone (generous: arms reach up)
    'clavicle': (30.0, 30.0),
    'neck_01': (40.0, 45.0),
    'head': (45.0, 50.0),        # neck + head together turn ~80, nod ~70
    'spine_01': (30.0, 20.0), 'spine_02': (25.0, 20.0), 'spine_03': (25.0, 20.0),
    'calf': (150.0, 25.0),       # knee
    'thigh': (125.0, 45.0),      # hip
    'foot': (50.0, 30.0),        # ankle
}
# finger joints: curl (towards the palm) range in degrees, (min, max); min < 0 = a little back-bend
FINGER = {1: (-20.0, 90.0), 2: (-5.0, 110.0), 3: (-10.0, 85.0)}
THUMB = {2: (-15.0, 70.0), 3: (-20.0, 85.0)}
THUMB_SWING = 100.0              # thumb_01 (base / CMC joint) cone from rest
SPREAD = 25.0                    # sideways spread of a finger's first joint

DEBUG = False
AUTO = True                      # human calls fix_wrist after every arm target; False = old behaviour


# ---------- measure ----------
def _rel(arm, name, posed=True):
    b = arm.data.bones[name]; p = b.parent
    if posed:
        pb = arm.pose.bones[name]
        C = pb.matrix.to_3x3().normalized(); Pm = arm.pose.bones[p.name].matrix.to_3x3().normalized()
    else:
        C = b.matrix_local.to_3x3().normalized(); Pm = p.matrix_local.to_3x3().normalized()
    return Pm.inverted() @ C

def deviation(arm, name):
    """the bone's turn from its bind pose relative to its parent, in its own frame (quaternion)"""
    return (_rel(arm, name, False).inverted() @ _rel(arm, name, True)).to_quaternion()

def swing_twist(q):
    """q = swing @ twist, twist about the bone's y (its length). Returns (swing quaternion, twist angle rad)"""
    t = Quaternion((q.w, 0.0, q.y, 0.0))
    if t.magnitude < 1e-9: t = Quaternion()
    t.normalize()
    sw = q @ t.inverted()
    ang = 2.0 * math.atan2(t.y, t.w)
    if ang > math.pi: ang -= 2 * math.pi
    if ang < -math.pi: ang += 2 * math.pi
    return sw, ang

def _swing_xz(sw):
    """swing as (about x, about z) in radians (rotation vector components)"""
    sw = sw.copy()
    if sw.w < 0: sw.negate()
    ang = sw.angle
    if ang < 1e-9: return 0.0, 0.0
    ax = sw.axis
    return ax.x * ang, ax.z * ang

def wrist_angles(P, side):
    """(flex, radial, twist) in degrees: flex > 0 bends the palm side in (fingers towards the inner forearm),
    < 0 extends; radial > 0 bends towards the thumb, < 0 towards the little finger (ulnar)"""
    q = deviation(P['arm'], 'hand_' + side)
    sw, tw = swing_twist(q)
    ax, az = _swing_xz(sw)
    # hand frame: +z out of the palm, y along the fingers. A turn about +x moves y towards +z = flexion.
    # +x points to the thumb side on the right hand, to the little finger on the left (MPFB rolls); a turn about +z
    # moves y towards -x: ulnar on the right, radial on the left
    radial = -az if side == 'r' else az
    return D(ax), D(radial), D(tw)

def _ellipse_over(a, b, la, lb):
    return math.hypot(a / la, b / lb)

def wrist_over(P, side):
    """how far past the wrist limit (0 = inside); degrees-ish (scaled to the nearer limit)"""
    f, r, t = wrist_angles(P, side)
    lf = WRIST['flex'] if f >= 0 else WRIST['ext']
    lr = WRIST['radial'] if r >= 0 else WRIST['ulnar']
    e = _ellipse_over(f, r, lf, lr)
    sw = max(0.0, e - 1.0) * min(lf, lr)
    tw = max(0.0, abs(t) - WRIST['twist'])
    return sw + tw

def check(P, tol=1.0):
    """every joint past its limit: {'over': n, 'joints': {bone: 'what'}}. Call after posing the frame (and after
    view_layer.update()). Shot checks: fail the frame if over > 0 (tol degrees of slack)."""
    arm = P['arm']; B = arm.data.bones; bad = {}
    for s in ('l', 'r'):
        f, r, t = wrist_angles(P, s)
        if wrist_over(P, s) > tol:
            bad['hand_' + s] = 'flex %.0f radial %.0f twist %.0f' % (f, r, t)
        for f_ in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            for j in (1, 2, 3):
                n = '%s_0%d_%s' % (f_, j, s)
                if n not in B: continue
                sw, tw = swing_twist(deviation(arm, n))
                a = D(sw.angle if sw.w >= 0 else (2 * math.pi - sw.angle))
                if a > 180: a = 360 - a
                lim = _finger_lim(f_, j)
                if a > lim + tol: bad[n] = 'bend %.0f > %.0f' % (a, lim)
    for n in B.keys():
        base = n[:-2] if n[-2:] in ('_l', '_r') else n
        if base not in CONE or B[n].parent is None: continue
        sw, tw = swing_twist(deviation(arm, n))
        a = D(sw.angle);  a = 360 - a if a > 180 else a
        ms, mt = CONE[base]
        if a > ms + tol or abs(D(tw)) > mt + tol:
            bad[n] = 'swing %.0f/%.0f twist %.0f/%.0f' % (a, ms, D(tw), mt)
    return {'over': len(bad), 'joints': bad}


# ---------- fix the wrist ----------
def _clamped_dev(P, side):
    """the wrist deviation pulled back inside the limit (quaternion in the hand frame), or None if inside"""
    q = deviation(P['arm'], 'hand_' + side)
    sw, tw = swing_twist(q)
    ax, az = _swing_xz(sw)
    f = D(ax); r = D(-az if side == 'r' else az)
    lf = WRIST['flex'] if f >= 0 else WRIST['ext']
    lr = WRIST['radial'] if r >= 0 else WRIST['ulnar']
    e = _ellipse_over(f, r, lf, lr)
    t = D(tw); tl = WRIST['twist']
    if e <= 1.0 and abs(t) <= tl: return None
    if e > 1.0: f, r = f / e, r / e
    t = max(-tl, min(tl, t))
    az2 = -R(r) if side == 'r' else R(r)
    v = Vector((R(f), 0.0, az2))
    sw2 = Quaternion(v.normalized(), v.length) if v.length > 1e-9 else Quaternion()
    return sw2 @ Quaternion((0, 1, 0), R(t))

def _set_hand_world(P, side, q_dev):
    """turn the hand target so the hand's deviation from the forearm becomes q_dev"""
    arm = P['arm']; B = arm.data.bones; pb = arm.pose.bones
    n = 'hand_' + side
    Fp = pb['lowerarm_' + side].matrix.to_3x3().normalized()
    Hn = Fp @ _rel(arm, n, False) @ q_dev.to_matrix()          # new hand rotation, armature space
    W = arm.matrix_world.to_3x3().normalized() @ Hn
    hd = P['T']['hd_' + side]
    par = hd.parent.matrix_world.to_3x3().normalized() if hd.parent else Matrix.Identity(3)
    # keep the hand target's position where the wrist is (the IK target): only its rotation changes
    hd.rotation_euler = (par.inverted() @ W).to_euler()

def clamp_ankle(P, side, margin=1.0):
    """turn the foot target so the ankle stays inside CONE['foot'] (swing / twist from the bind pose, relative to the
    calf). The step code (pose(..., ground=)) plants the foot flat on a kerb or a bus floor while the IK knee bends,
    which can bend the ankle past what an ankle does (Reel 22: 53 / 50 on the kerb-to-bus step). Returns the degrees
    it was over (0 = untouched). Call after a view_layer.update()."""
    arm = P['arm']; pb = arm.pose.bones; n = 'foot_' + side
    q = deviation(arm, n)
    sw, tw = swing_twist(q)
    a = D(sw.angle); a = 360 - a if a > 180 else a
    lim_s, lim_t = CONE['foot'][0] - margin, CONE['foot'][1] - margin
    t = D(tw)
    over = max(0.0, a - CONE['foot'][0]) + max(0.0, abs(t) - CONE['foot'][1])
    if over <= 0.0: return 0.0
    if sw.w < 0: sw.negate()
    if a > lim_s: sw = Quaternion().slerp(sw, lim_s / a)
    t = max(-lim_t, min(lim_t, t))
    qn = sw @ Quaternion((0, 1, 0), R(t))
    Fp = pb['calf_' + side].matrix.to_3x3().normalized()
    Hn = Fp @ _rel(arm, n, False) @ qn.to_matrix()                     # new foot rotation, armature space
    W = arm.matrix_world.to_3x3().normalized() @ Hn
    ft = P['T']['ft_' + side]
    par = ft.parent.matrix_world if ft.parent else Matrix.Identity(4)
    ft.rotation_euler = (par.to_3x3().normalized().inverted() @ W).to_euler()
    # the foot rolls about its ball, as a person's heel lifts when the ankle runs out of bend: the ball (the foot
    # bone's tail) stays where it was, so the toes don't dig into the step; the ankle moves instead
    mw = arm.matrix_world
    head, tail = mw @ pb[n].head, mw @ pb[n].tail
    head_new = tail - mw.to_3x3() @ (Hn @ Vector((0.0, pb[n].length, 0.0)))
    ft.location = ft.location + par.to_3x3().inverted() @ (head_new - head)
    return over

def _fig(P, v):
    """armature space -> figure space (x forward, y left, z up)"""
    return Vector((-v.y, v.x, v.z))

PROBE = True    # 11 Dec 2026 (Danish long video): run the wrist search on a bare copy of the rig in its own tiny scene,
                # so each try re-evaluates 1 armature, not the whole set (2,700 objects, every skin and garment)
PROBE_SCENE = 'afk_ik_probe'

def _probe(P):
    """this figure's probe: an armature object sharing the figure's armature data (same bones, same rest), its own
    hand / elbow targets under a stand-in for the body, the same arm constraints, all in a scene of its own that
    nothing renders. Built once per figure."""
    pr = P.get('_probe')
    if pr is not None:
        try: pr['arm'].name; return pr
        except ReferenceError: pass
    sc = bpy.data.scenes.get(PROBE_SCENE) or bpy.data.scenes.new(PROBE_SCENE)
    arm = P['arm']; tag = arm.name + '_probe'
    def emp(n, parent=None):
        o = bpy.data.objects.new(n, None); sc.collection.objects.link(o); o.parent = parent; return o
    body = emp(tag + '_body')
    pa = bpy.data.objects.new(tag, arm.data); sc.collection.objects.link(pa)
    sc.view_layers[0].update()                                       # builds the probe's pose
    T = {}
    for s_ in ('l', 'r'):
        T['hd_' + s_] = emp('%s_hd_%s' % (tag, s_), body); T['el_' + s_] = emp('%s_el_%s' % (tag, s_), body)
        for t in ('hd_', 'el_'): T[t + s_].rotation_mode = P['T'][t + s_].rotation_mode
        c = pa.pose.bones['lowerarm_' + s_].constraints.new('IK'); c.target = T['hd_' + s_]; c.pole_target = T['el_' + s_]
        c = pa.pose.bones['hand_' + s_].constraints.new('COPY_ROTATION'); c.target = T['hd_' + s_]
    pr = dict(scene=sc, arm=pa, body=body, T=T)
    P['_probe'] = pr
    return pr

def _probe_sync(P, side):
    """put the probe where the figure is right now (world placement, every bone's pose basis, the arm constraints'
    settings, both arms' targets)"""
    pr = _probe(P); arm = P['arm']; pa = pr['arm']
    pa.matrix_world = arm.matrix_world.copy()
    pr['body'].matrix_world = P['body'].matrix_world.copy()
    src = arm.pose.bones; dst = pa.pose.bones
    for b in src:
        d = dst[b.name]; d.rotation_mode = b.rotation_mode; d.matrix_basis = b.matrix_basis.copy()
    for s_ in ('l', 'r'):
        for t in ('hd_', 'el_'):
            o, q = P['T'][t + s_], pr['T'][t + s_]
            q.location = o.location.copy(); q.rotation_euler = o.rotation_euler.copy(); q.scale = o.scale.copy()
        ci, cj = src['lowerarm_' + s_].constraints['IK'], dst['lowerarm_' + s_].constraints['IK']
        for a in ('chain_count', 'pole_angle', 'use_stretch', 'use_tail', 'iterations', 'influence', 'weight'):
            setattr(cj, a, getattr(ci, a))
        cj.influence = ci.influence
        dst['hand_' + s_].constraints['Copy Rotation'].influence = src['hand_' + s_].constraints['Copy Rotation'].influence
    pr['scene'].view_layers[0].update()
    return pr

def _upd(P):
    """re-evaluate after a try: the probe's own scene during the search, else the real scene"""
    J = P.get('_jl') or {}
    pr = J.get('probe')
    if pr is None:
        bpy.context.view_layer.update(); return
    vl = pr['scene'].view_layers[0]; vl.update()
    P['arm'] = pr['arm'].evaluated_get(vl.depsgraph)            # read the evaluated pose (not the active scene)

def _apply(P, side, x):
    """put one try on the rig: x = (pole deg, roll deg, pull cm, spin deg)"""
    pole, roll, pull, spin = x
    J = P['_jl']; pr = J.get('probe')
    pb = (pr['arm'] if pr else P['arm']).pose.bones                  # write to the original, read the evaluated
    el = P['T']['el_' + side]; hd = P['T']['hd_' + side]
    w = J['w0']; r = J['r0']
    if J['free'] is not None and spin:
        ax, c, _ = J['free']; q = Quaternion(ax, R(spin))
        w = c + q @ (w - c); r = q.to_matrix() @ r
    hd.location = w + (J['sh'] - w).normalized() * (pull / 100.0)
    hd.rotation_euler = r.to_euler()
    el.location = J['sh'] + Quaternion(J['axis'], R(pole)) @ (J['e0'] - J['sh']) if J['axis'] is not None else J['e0']
    pb['lowerarm_' + side].rotation_mode = 'QUATERNION'
    pb['lowerarm_' + side].rotation_quaternion = Quaternion((0, 1, 0), R(J.get('roll0', 0.0) + roll))
    _upd(P)

def _cost(P, side, x, wu=2.0):
    """wrist past its limit + elbow roll past its limit + an elbow where no one puts it + how far the try is from
    the asked pose. x = (pole: elbow turned round the shoulder-wrist line, roll: forearm roll (pronation /
    supination), pull: hand brought in towards the shoulder in cm (the elbow bends more, so the forearm can point
    where the hand needs it), spin: hand + prop turned about the hold's free axis, e.g. a shown card in its own
    plane, so the print still faces the same way)"""
    _apply(P, side, x)
    pole, roll, pull, spin = x
    pb = P['arm'].pose.bones
    c = wrist_over(P, side)
    _, tw = swing_twist(deviation(P['arm'], 'lowerarm_' + side))
    c += 2.0 * max(0.0, abs(D(tw)) - ELBOW_ROLL)
    sw, tw = swing_twist(deviation(P['arm'], 'upperarm_' + side))   # the shoulder stays in its range too
    a = D(sw.angle); a = 360 - a if a > 180 else a
    c += wu * max(0.0, abs(D(tw)) - CONE['upperarm'][1]) + wu * max(0.0, a - CONE['upperarm'][0])
    s_ = _fig(P, pb['upperarm_' + side].head); e_ = _fig(P, pb['lowerarm_' + side].head)
    c += 400.0 * max(0.0, e_.z - s_.z + 0.03)                        # elbow above the shoulder: no
    sgn = 1 if side == 'l' else -1
    c += 300.0 * max(0.0, -sgn * (e_.y - s_.y) - 0.06)               # elbow pulled in across the chest: no
    if SMOOTH:   # quadratic: one clear nearest pose (flat L1 faces gave many equal answers that hopped frame to frame)
        over_s = max(0.0, abs(spin) - P['_jl'].get('soft', 180.0))     # free = (.., max, pull, soft): past soft, dearer
        return c + 0.001 * pole * pole + 0.0005 * roll * roll + PULL_COST * pull + 0.002 * spin * spin + SPIN_SOFT_COST * over_s * over_s
    return c + 0.04 * abs(pole) + 0.02 * abs(roll) + PULL_COST * pull + SPIN_COST * abs(spin)

def _upper_over(P, side):
    """how far (deg) the upper arm is past its cone (swing or twist); the IK alone can twist it a little too far"""
    sw, tw = swing_twist(deviation(P['arm'], 'upperarm_' + side))
    a = D(sw.angle); a = 360 - a if a > 180 else a
    return max(0.0, abs(D(tw)) - CONE['upperarm'][1]) + max(0.0, a - CONE['upperarm'][0])

def fix_wrist(P, side, free=None, report=False):
    """keep the wrist human. If the hand target bends the wrist past WRIST, search (deterministic: same input, same
    result) for the nearest pose a person would use: the elbow dropped or lifted round the shoulder-wrist line, the
    forearm rolled (up to ELBOW_ROLL), the hand brought in (up to PULL_MAX cm) and, when the hold says which turn
    doesn't matter (free = (axis, centre, max deg[, max pull cm]) in body space, e.g. a shown card spins in its own plane), the hand
    and prop turned about that axis (free[4], when given: turns past it cost more). Then clamp whatever is still past the limit (the hand, and what it holds, turns
    back that much)."""
    if not AUTO: return None
    pb = P['arm'].pose.bones
    if pb['lowerarm_' + side].constraints['IK'].influence < 0.5 or pb['hand_' + side].constraints['Copy Rotation'].influence < 0.5:
        return None
    pb['lowerarm_' + side].rotation_mode = 'QUATERNION'
    if not PROBE:
        return _fix(P, side, free, report)
    # the whole fix runs on the probe (each try re-evaluates one bare armature); the real rig then takes the
    # result (hand + elbow targets, forearm roll) and is evaluated once
    real = (P['arm'], P['T'])
    pr = _probe_sync(P, side)
    P['arm'] = pr['arm'].evaluated_get(pr['scene'].view_layers[0].depsgraph); P['T'] = pr['T']
    P['_jl'] = dict(probe=pr)
    try:
        r = _fix(P, side, free, report)
        out = [(t, pr['T'][t + side]) for t in ('hd_', 'el_')]
        roll = pr['arm'].pose.bones['lowerarm_' + side].rotation_quaternion.copy()
    finally:
        P['arm'], P['T'] = real; P.pop('_jl', None)
    for t, q in out:
        o = P['T'][t + side]; o.location = q.location.copy(); o.rotation_euler = q.rotation_euler.copy()
    pb['lowerarm_' + side].rotation_quaternion = roll
    bpy.context.view_layer.update()
    return r

def _fix(P, side, free, report):
    """fix_wrist's work, on whichever rig P names (the probe, or the real one when PROBE is off)"""
    T = P['T']; pb = P['arm'].pose.bones
    pr = (P.get('_jl') or {}).get('probe')
    _upd(P)
    first = wrist_over(P, side)
    if first <= 0.5 and _upper_over(P, side) <= 0.0:                 # wrist and shoulder both in range: nothing to do
        return (first, first) if report else None
    hd = T['hd_' + side]; el = T['el_' + side]
    sh = P['rest']['upperarm_' + side].copy(); wr = hd.location.copy()
    axis = wr - sh; axis = axis.normalized() if axis.length > 1e-6 else None
    q_l = pb['lowerarm_' + side].rotation_quaternion                 # a roll the caller started from (_arm_to roll=)
    roll0 = D(2.0 * math.atan2(q_l.y, q_l.w)) if abs(q_l.y) > 1e-6 else 0.0
    P['_jl'] = dict(probe=pr, sh=sh, e0=el.location.copy(), axis=axis, w0=wr, r0=hd.rotation_euler.to_matrix(), roll0=roll0,
                    free=(Vector(free[0]).normalized(), Vector(free[1]), free[2]) if free else None,
                    soft=(free[4] if len(free) > 4 else free[2]) if free else 0.0)
    best = _search(P, side, free, first)
    _apply(P, side, best[1])
    if DEBUG: print('  fix_wrist', side, 'first %.1f' % first, 'pole %d roll %d pull %.1f spin %d' % best[1], 'left %.1f' % wrist_over(P, side))
    for _ in range(2):                                               # clamp the rest
        q = _clamped_dev(P, side)
        if q is None: break
        _set_hand_world(P, side, q)
        _upd(P)
    P.setdefault('wrist_fix', {})[side] = tuple(round(v, 1) for v in best[1]) + (round(first, 1),)
    if report:
        return first, wrist_over(P, side)
    return None

SPIN_SOFT_COST = 0.004   # per deg^2 of free spin past the hold's soft limit (free[4]): 40 deg past = 6.4, i.e. it is
                         # used before the clamp has to turn the hand off the asked plane by ~6 deg
SMOOTH = True   # 11 Dec 2026 (Reel 22 motion check): the wrist answer moves smoothly from frame to frame, never jumps
WRAP = 30.0     # deg of wrist twist before 180 over which the two roll directions are blended (see _search)
SPIN_BAND = 1.0 # cost units: two different fix_wrist answers closer than this in cost are blended (no one-frame swaps)
WU = 10.0       # weight of the shoulder past its cone while searching (no separate shoulder pass needed)

def _nm(fn, x0, step, lo, hi, tol=0.05, maxit=180):
    """Nelder-Mead from x0 in the dimensions that may move (lo < hi), staying inside [lo, hi]. Deterministic."""
    dims = [i for i in range(len(x0)) if hi[i] > lo[i]]
    def full(v):
        x = list(x0)
        for d, a in zip(dims, v): x[d] = min(hi[d], max(lo[d], a))
        return tuple(x)
    if not dims: return fn(tuple(x0)), tuple(x0)
    v0 = [x0[d] for d in dims]; pts = [v0]
    for j, d in enumerate(dims):
        v = list(v0); v[j] = v[j] + step[d] if v[j] + step[d] <= hi[d] else v[j] - step[d]; pts.append(v)
    val = [fn(full(v)) for v in pts]; n_ = len(pts)
    for _ in range(maxit):
        o = sorted(range(n_), key=lambda i: val[i]); pts = [pts[i] for i in o]; val = [val[i] for i in o]
        if max(max(abs(a - b) for a, b in zip(p, pts[0])) for p in pts[1:]) < tol: break
        c = [sum(p[j] for p in pts[:-1]) / (n_ - 1) for j in range(len(dims))]
        def at(t): return [cj + t * (cj - wj) for cj, wj in zip(c, pts[-1])]
        xr = at(1.0); fr = fn(full(xr))
        if fr < val[0]:
            xe = at(2.0); fe = fn(full(xe))
            pts[-1], val[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < val[-2]:
            pts[-1], val[-1] = xr, fr
        else:
            xc = at(0.5) if fr < val[-1] else at(-0.5); fc = fn(full(xc))
            if fc < min(fr, val[-1]):
                pts[-1], val[-1] = xc, fc
            else:
                for i in range(1, n_):
                    pts[i] = [a + 0.5 * (b - a) for a, b in zip(pts[0], pts[i])]; val[i] = fn(full(pts[i]))
    i = min(range(n_), key=lambda i: val[i])
    return val[i], full(pts[i])

def _search(P, side, free, first):
    """fix_wrist's search (on the probe when PROBE): the best (cost, (pole, roll, pull, spin)).
    SMOOTH (11 Dec 2026, Reel 22 motion check: a held card jumped when the old search switched between equally good
    elbow / roll answers from one frame to the next): ONE start, worked out from the pose itself, then a fine
    continuous refinement (Nelder-Mead to 0.05 deg) of a cost with a single clear minimum. The start: the forearm
    rolled by as much of the wrist's twist as the elbow allows (a person turns the forearm, not the wrist). Both the
    start and the refinement move smoothly as the asked pose moves, so the answer does too, and the same pose in
    gives the same answer in any frame order (no history)."""
    if not SMOOTH: return _search_old(P, side, free, first)
    smax = free[2] if free else 0.0
    pmax = free[3] if free and len(free) > 3 else PULL_MAX
    lo = (-120.0, -90.0, 0.0, -smax); hi = (120.0, 90.0, pmax, smax)
    fn = lambda x: _cost(P, side, x, WU)
    _apply(P, side, (0.0, 0.0, 0.0, 0.0)); t0 = wrist_angles(P, side)[2]
    _apply(P, side, (0.0, 10.0, 0.0, 0.0)); t1 = wrist_angles(P, side)[2]
    k = (t1 - t0 + 540.0) % 360.0 - 180.0; k /= 10.0                 # wrist twist per degree of forearm roll (~ -1)
    def tw_near(x, want):                                             # the wrist's twist at x, unwrapped near want
        _apply(P, side, x); t = wrist_angles(P, side)[2]
        return t + 360.0 * round((want - t) / 360.0)
    def branch(tt):
        """seed for a wrist twist of tt (deg, unwrapped), refined"""
        r0 = max(-ELBOW_ROLL, min(ELBOW_ROLL, -tt / k)) if abs(k) > 0.3 else 0.0
        s0 = 0.0
        if smax:                                                      # what the roll can't take, the hold's free spin
            ta = tw_near((0.0, r0, 0.0, 0.0), tt + k * r0)            # takes (a card turned in its own plane)
            tb = tw_near((0.0, r0, 0.0, 10.0), ta)
            ks = (tb - ta) / 10.0
            if abs(ks) > 0.3: s0 = max(-smax, min(smax, -ta / ks))
        c_, x_ = _nm(fn, (0.0, r0, 0.0, s0), (10.0, 10.0, 2.0, 10.0), lo, hi)
        if smax:
            # 12 Dec 2026 (Reel 24 motion check, inspector's scanner): from the seed alone the refinement sometimes
            # ends on the spin's stop (25) and sometimes on the better answer near 5, so the hand jumped 5 cm for one
            # frame. Also start from both spin stops and keep the cheapest; where two different answers cost about
            # the same, blend them (equal shares at equal cost) so the swap takes a few frames, not one
            sols = [(c_, x_)]
            for s1 in (-smax, smax):
                if abs(s1 - s0) > 5.0: sols.append(_nm(fn, (0.0, r0, 0.0, s1), (10.0, 10.0, 2.0, 10.0), lo, hi))
            sols.sort(key=lambda a: a[0])
            c_, x_ = sols[0]
            for c2, x2 in sols[1:]:
                if max(abs(a - b) for a, b in zip(x_, x2)) < 3.0: continue
                if c2 - c_ < SPIN_BAND:
                    e = (c2 - c_) / SPIN_BAND; w = 0.5 + 0.5 * e * e * (3 - 2 * e)
                    x_ = tuple(w * a + (1 - w) * b for a, b in zip(x_, x2)); c_ = fn(x_)
                break
        return c_, x_, (round(r0, 1), round(s0, 1))
    c, x, sd = branch(t0)
    info = [('seed', round(t0, 1), round(k, 2)) + sd]
    if abs(t0) > 180.0 - WRAP and abs(k) > 0.3:
        # the asked hand is turned nearly half round: rolling the forearm either way is about as good, and which
        # way wins flips where the twist passes 180. Blend both answers across that (equal shares at 180), so the
        # arm swings over in a few frames instead of jumping in one
        c2, x2, sd2 = branch(t0 - math.copysign(360.0, t0))
        e = (180.0 - abs(t0)) / WRAP; w = 0.5 + 0.5 * e * e * (3 - 2 * e)
        x = tuple(w * a_ + (1 - w) * b_ for a_, b_ in zip(x, x2)); c = fn(x)
        info.append(('other', round(c2, 1), sd2, round(w, 2)))
    P.setdefault('wrist_sols', {})[side] = [(round(c, 1), tuple(round(v, 1) for v in x))] + info
    _apply(P, side, x)
    return (c, x)

def _search_old(P, side, free, first):
    """the search before 11 Dec 2026 (SMOOTH = False): a 5-degree pattern search, coarse grid only when far off"""
    smax = free[2] if free else 0.0
    pmax = free[3] if free and len(free) > 3 else PULL_MAX           # a hold at a contact (phone on the ear): 0
    lim = (120.0, 90.0, pmax, smax)
    x0 = (0.0, 0.0, 0.0, 0.0); best = (_cost(P, side, x0), x0)
    if first > 10.0:                                                 # far off: a coarse look round first
        spins = sorted({0.0, -smax, smax, -smax / 2, smax / 2}) if smax else [0.0]
        for sp in spins:
            for u_ in sorted({0.0, pmax}):
                for p_ in (-90, -60, -30, 0, 30, 60, 90):
                    for r_ in (-60, 0, 60):
                        x = (float(p_), float(r_), u_, sp); c = _cost(P, side, x)
                        if c < best[0] - 1e-3: best = (c, x)
    for step in (40.0, 20.0, 10.0, 5.0):                              # then a pattern search
        moved = True
        while moved:
            moved = False
            for i, k in ((0, 1), (1, 1), (2, 0.2), (3, 1)):
                if lim[i] == 0: continue
                for sg in (1, -1):
                    x = list(best[1]); x[i] += sg * step * k
                    if abs(x[i]) > lim[i] or x[2] < 0: continue
                    c = _cost(P, side, tuple(x))
                    if c < best[0] - 1e-3: best = (c, tuple(x)); moved = True
    _apply(P, side, best[1])
    if _upper_over(P, side) > 0.0:                                   # the shoulder a little past its cone: a small local
        bx = best[1]; bc = _cost(P, side, bx, 40.0)                  # nudge (fine steps from the found pose, so the arm
        for step in (4.0, 2.0, 1.0, 0.5):                            # stays where it was frame to frame), weighing the
            moved = True                                             # shoulder far above the wrist (clamped below)
            while moved:
                moved = False
                for i in (0, 1, 3):
                    if lim[i] == 0: continue
                    for sg in (1, -1):
                        x = list(bx); x[i] += sg * step
                        if abs(x[i]) > lim[i]: continue
                        c = _cost(P, side, tuple(x), 40.0)
                        if c < bc - 1e-4: bx, bc = tuple(x), c; moved = True
        best = (best[0], bx); _apply(P, side, bx)
    return best


# ---------- fingers ----------
def clamp_curl(bone, ang):
    """a finger / thumb joint's curl (radians) inside its range"""
    try:
        f, j = bone.split('_')[0], int(bone.split('_')[1])
    except (IndexError, ValueError):
        return ang
    tab = THUMB if f == 'thumb' else FINGER
    if j not in tab: return ang
    lo, hi = tab[j]
    return max(R(lo), min(R(hi), ang))


def _finger_lim(f, j):
    """largest turn (deg) a finger / thumb joint may have from rest (curl + a little spread or side play)"""
    if f == 'thumb' and j == 1: return THUMB_SWING
    return max(abs(x) for x in (THUMB if f == 'thumb' else FINGER)[j]) + (SPREAD if j == 1 else 5.0)

def clamp_fingers(P, side):
    """every finger and thumb joint of <side> back inside its range (keeps the turn's direction, shortens it).
    grasp.grasp() calls this last, so a grip fit can never bend a finger past what a finger does."""
    pb = P['arm'].pose.bones; n_ = 0
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        for j in (1, 2, 3):
            n = '%s_0%d_%s' % (f, j, side)
            if n not in pb: continue
            b = pb[n]
            if b.rotation_mode != 'QUATERNION': continue
            q = b.rotation_quaternion.normalized()
            if q.w < 0: q.negate()
            lim = R(_finger_lim(f, j) - 1.0)
            if q.angle > lim:
                b.rotation_quaternion = Quaternion(q.axis, lim); n_ += 1
    return n_
