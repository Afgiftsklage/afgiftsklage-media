"""pipeline3d/humans/grasp.py: fingers that touch what they hold, never go through it (10 Dec 2026).

Why: the hand poses in human.py are hand-set finger angles. They look right for one hand and one object, but on other
cast members or props the fingers sink into the phone, card or scanner (Mads, 10 Dec 2026: "fingers going through
everything").

How (the method robot-grasp planners such as GraspIt!'s AutoGrasp use, and Blender grip add-ons copy with collision
stops): the hand-set pose stays the target shape. Each finger starts nearly open and sweeps towards that shape; the
moment one of its segments touches the object, the joints up to that segment stop and only the joints beyond it keep
closing. A finger that should touch (GRIPS[style]['touch']) and is still in the air at the hand-set shape keeps closing
a little further (GRIPS 'over') until it touches. The thumb sweeps from its rest pose to its hand-set pose the same
way. Contact is measured on the character's real skin: a few dozen skin vertices per hand / finger bone, carried
rigidly by that bone, against a BVH of the held object, as a signed distance plus a ray from each point's previous
position (so a 0.8 mm card can't be stepped through). Side-to-side finger spread from the hand-set pose is kept.

    import grasp
    human.hold_phone(P)                              # arm + hand-set fingers first
    grasp.grasp(P, 'r', P['ph'], style='phone')      # then fit the fingers to the phone
    rep = grasp.check(P, [P['ph']], side='r')        # per-frame check on the evaluated meshes: rep['hits'] must be 0

human.py's hold calls run grasp() themselves while human.AUTO_GRASP is True (default). The result is cached per hand
pose and object placement in the hand, so a held object costs the full sweep once, not every frame.
Grip styles follow the GRASP taxonomy (Feix et al. 2016) and photos of everyday holds; see GRIPS.
"""
import math, bpy
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

FINGERS = ('index', 'middle', 'ring', 'pinky')
MARGIN = 0.0012          # stop this far from the surface (m): skin touching, not sinking
START = 0.12             # the sweep starts at this fraction of the hand-set curl (fingers nearly straight)
STEPS = 40

# touch: fingers that rest on the object (they close past the hand-set shape until they touch, up to 'over' degrees
# per joint); the others only stop early if they would go through it. thumb: 'sweep' (rest -> hand-set, stops on
# contact), 'reach' (like sweep, then up to 30 % further until the pad touches), None (left as set).
GRIPS = {
    # phone read in one hand: back on the palm and fingers, fingers round the far long edge, thumb on the near edge
    'phone': dict(touch=FINGERS, over=(4, 10, 12), thumb='sweep', mode='sweep', thumb_from_rest=True, retry=True),
    # a card shown to someone (Mads's reference): palm on its back, fingers up behind it, tips over the top edge,
    # thumb flat on the print
    'show':  dict(touch=FINGERS, over=(4, 6, 14), thumb='reach', place=0.012, mode='sweep', retry=True),
    # a paper ticket / slip (lateral pinch, the most common precision hold): slip against the side of the curled
    # index finger, the thumb pad pressing it from the other side; the other fingers curled out of the way
    'pinch': dict(touch=FINGERS, over=(4, 8, 8), thumb='reach', place=0.012, mode='sweep', retry=True),
    # a rugged handheld terminal (ticket scanner) held like a big phone: as 'phone', but it is 3 cm thick, so it may
    # move further when placed; the thumb lies along its near side (off the screen)
    'terminal': dict(touch=FINGERS, over=(4, 10, 12), thumb='sweep', mode='sweep', place=0.02, retry=True),
    # a handheld scanner / remote (medium wrap): fingers round the body, thumb along the side
    'wrap':  dict(touch=FINGERS, over=(8, 12, 12), thumb='sweep', mode='sweep', snug=True),
    # a cup or a pole (medium / large wrap): the whole hand round it
    'cup':   dict(touch=FINGERS, over=(10, 14, 14), thumb='reach'),
    # a bag handle or strap (hook grip): fingers 2-5 bent round it, thumb relaxed alongside
    'hook':  dict(touch=FINGERS, over=(6, 14, 14), thumb=None),
    # a whistle or other small tube in a loose fist (small diameter wrap)
    'fist':  dict(touch=FINGERS, over=(8, 12, 12), thumb='sweep'),
    # a flat palm on a surface (door frame, pole side, bag on the lap): only stop fingers that would go in
    'flat':  dict(touch=(), over=(0, 0, 0), thumb='sweep'),
}

# ---------- skin samples that follow the hand bones ----------
def _bones(side):
    out = ['hand_' + side] + ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    for f in FINGERS: out += ['%s_0%d_%s' % (f, j, side) for j in (1, 2, 3)]
    return out

def samples(P, side, per_bone=400):
    """skin points of the hand, grouped by the bone that moves each most. Every point keeps all its hand-bone weights
    and its position in each of those bones' frames at the current pose, so it moves like the skin does (linear
    blend) when the fingers turn. Read from the armature-deformed mesh in the hand bone's frame; call at the hand-set
    pose (grasp() does), so the blend is exact there and close for the small turns the fit makes."""
    sk = P['skin']; arm = P['arm']; pb = arm.pose.bones
    off = [m for m in sk.modifiers if m.type != 'ARMATURE' and m.show_viewport]
    for m in off: m.show_viewport = False                 # keep vertex indices (masks drop vertices)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = sk.evaluated_get(dg); me = ev.to_mesh()
    names = _bones(side)
    Fh = arm.matrix_world @ pb['hand_' + side].matrix; Fi = Fh.inverted()
    Mcur = {n: pb['hand_' + side].matrix.inverted() @ pb[n].matrix for n in names}   # bone frames in the hand frame
    Mi = {n: m.inverted() for n, m in Mcur.items()}
    gidx = {sk.vertex_groups[n].index: n for n in names if n in sk.vertex_groups}
    deform = set(g.index for g in sk.vertex_groups if g.name in arm.data.bones)   # bone groups only (not masks)
    buckets = {n: [] for n in names}
    for v in sk.data.vertices:
        ws = [(gidx[g.group], g.weight) for g in v.groups if g.group in gidx and g.weight > 0.02]
        if not ws: continue
        tot = sum(g.weight for g in v.groups if g.group in deform and g.weight > 0.02)
        hw = sum(w for _, w in ws)
        if hw < 0.6 * tot: continue                       # mostly forearm: not part of the hand
        fin = [x for x in ws if x[0] != 'hand_' + side and x[1] > 0.12]
        dom = max(fin, key=lambda x: x[1])[0] if fin else 'hand_' + side   # any real finger/thumb share: that chain checks it
        p = Fi @ (sk.matrix_world @ me.vertices[v.index].co)
        buckets[dom].append([(n, w / hw, Mi[n] @ p) for n, w in ws])
    ev.to_mesh_clear()
    for m in off: m.show_viewport = True
    bpy.context.view_layer.update()
    out = {}
    for n, pts in buckets.items():
        if not pts: continue
        step = max(1, len(pts) // per_bone)
        out[n] = pts[::step]
    out['_Mcur'] = Mcur
    return out

def _pts_of(S, n, Mnew):
    """positions (hand frame) of bone n's samples with the chain's new bone frames Mnew (others stay as they are)"""
    Mc = S['_Mcur']; out = []
    for wl in S.get(n, []):
        p = Vector((0, 0, 0))
        for b, w, loc in wl: p += w * ((Mnew.get(b) or Mc[b]) @ loc)
        out.append(p)
    return out

# ---------- joint maths ----------
def _rel(P, b):
    B = P['arm'].data.bones
    return B[b].parent.matrix_local.inverted() @ B[b].matrix_local

def _q(pb):
    return pb.rotation_quaternion.copy() if pb.rotation_mode == 'QUATERNION' else pb.rotation_euler.to_quaternion()

def _curl_axis(P, bone, side):
    """the axis human._curl turns a finger bone about (bone-local)"""
    B = P['arm'].data.bones; b = B[bone]
    n = B['hand_' + side].matrix_local.to_3x3().col[2]
    ax = b.matrix_local.to_3x3().col[1].cross(n)
    return (b.matrix_local.to_3x3().inverted() @ ax.normalized()).normalized()

def _swing_twist(q, axis):
    """split q = swing @ twist, twist about axis; returns (swing, twist angle)"""
    v = Vector((q.x, q.y, q.z)); p = axis * v.dot(axis)
    tw = Quaternion((q.w, p.x, p.y, p.z))
    if tw.magnitude < 1e-9: return q.copy(), 0.0
    tw.normalize()
    ang = 2.0 * math.atan2(Vector((tw.x, tw.y, tw.z)).dot(axis), tw.w)
    if ang > math.pi: ang -= 2 * math.pi
    if ang < -math.pi: ang += 2 * math.pi
    return q @ Quaternion(axis, ang).inverted(), ang

def _pow(q0, q1, u):
    """rotation from q0 towards q1 by fraction u (u > 1 goes further the same way)"""
    d = q1 @ q0.inverted()
    if d.w < 0: d.negate()
    ax, ang = d.to_axis_angle()
    return Quaternion(ax, ang * u) @ q0

# ---------- the held object, in the hand bone's frame ----------
class Target:
    """signed distance / ray hits against one or more meshes, in a given frame (default world)"""
    def __init__(self, objs, frame=None):
        dg = bpy.context.evaluated_depsgraph_get()
        Fi = frame.inverted() if frame is not None else Matrix.Identity(4)
        self.trees = []
        for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
            if o is None or o.type != 'MESH': continue
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            mw = Fi @ o.matrix_world
            verts = [mw @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
            ev.to_mesh_clear()
            if polys: self.trees.append(BVHTree.FromPolygons(verts, polys))
    DIRS = (Vector((0.5773, 0.5774, 0.5773)), Vector((-0.6, 0.48, -0.64)), Vector((0.31, -0.89, 0.33)))
    def _inside(self, t, p):
        """ray parity (closed meshes): odd number of surface crossings = inside; majority of three directions, so a
        ray grazing an edge of a thin card can't flip it"""
        votes = 0
        for d in self.DIRS:
            n = 0; o = p.copy()
            for _ in range(16):
                loc, nrm, i, dist = t.ray_cast(o, d)
                if loc is None: break
                n += 1; o = loc + d * 1e-5
            votes += n % 2
        return votes >= 2
    def sd(self, p):
        """distance to the nearest surface, negative inside (the sign from ray parity near the surface: face normals
        alone give the wrong sign next to edges and corners)"""
        best = None
        for t in self.trees:
            loc, n, i, d = t.find_nearest(p)
            if loc is None: continue
            s = -d if (d < 0.06 and self._inside(t, p)) else d
            if best is None or s < best: best = s
        return 1.0 if best is None else best
    def crosses(self, a, b):
        d = b - a; L = d.length
        if L < 1e-9: return False
        d /= L
        return any(t.ray_cast(a, d, L)[0] is not None for t in self.trees)

# ---------- one chain (finger or thumb) closing with contact stops ----------
def _seg_pts(P, side, names, quats, S):
    """sample points of each segment in the hand bone's frame for the given joint quaternions"""
    M = Matrix.Identity(4); Mnew = {}
    for n, q in zip(names, quats):
        M = M @ _rel(P, n) @ q.to_matrix().to_4x4(); Mnew[n] = M
    return [_pts_of(S, n, Mnew) for n in names]

def _contact(tg, pts, prev):
    """per segment: touching (closer than MARGIN / inside) or stepped through the surface since prev"""
    res = []
    for j, ps in enumerate(pts):
        hit = any(tg.sd(p) < MARGIN for p in ps)
        if not hit and prev is not None:
            hit = any(tg.crosses(a, b) for a, b in zip(prev[j], ps))
        res.append(hit)
    return res

def _sweep(P, side, names, qfun, u_end, tg, S, steps=STEPS):
    """close a 3-joint chain: qfun(j, u) gives joint j's quaternion at sweep parameter u (0 = open). Joints stop on
    contact (a contact on segment k stops joints 0..k). Returns the final u per joint and whether anything touched."""
    u = [0.0, 0.0, 0.0]; frozen = [False] * 3; touched = False
    quats = lambda us: [qfun(j, us[j]) for j in range(3)]
    prev = _seg_pts(P, side, names, quats(u), S)
    if any(_contact(tg, prev, None)):
        return u, True, True                               # already touching when open: caller handles it
    for s in range(1, steps + 1):
        t = u_end * s / steps
        nu = [u[j] if frozen[j] else t for j in range(3)]
        pts = _seg_pts(P, side, names, quats(nu), S)
        c = _contact(tg, pts, prev)
        if any(c[j] and not all(frozen[:j + 1]) for j in range(3)):
            lo, hi = list(u), nu
            for _ in range(7):                              # bisection between the last clear pose and this one
                mid = [(a + b) / 2 for a, b in zip(lo, hi)]
                pm = _seg_pts(P, side, names, quats(mid), S)
                cm = _contact(tg, pm, prev)
                if any(cm[j] and not all(frozen[:j + 1]) for j in range(3)): hi = mid
                else: lo = mid
            nu = lo; pts = _seg_pts(P, side, names, quats(nu), S)
            k = max(j for j in range(3) if c[j])
            for j in range(k + 1): frozen[j] = True
            touched = True
        u = nu; prev = pts
        if all(frozen): break
    return u, touched, False

def _finger(P, side, f, tg, S, g):
    pb = P['arm'].pose.bones
    names = ['%s_0%d_%s' % (f, j, side) for j in (1, 2, 3)]
    axes = [_curl_axis(P, n, side) for n in names]
    sw, a_set = [], []
    for n, ax in zip(names, axes):
        s_, a_ = _swing_twist(_q(pb[n]), ax); sw.append(s_); a_set.append(a_)
    want = f in g['touch']
    over = [math.radians(o) for o in g['over']] if want else [0.0, 0.0, 0.0]
    a0 = [a * START for a in a_set]
    span = [a_set[j] - a0[j] for j in range(3)]
    # u = 1 is the hand-set shape; past it (fingers that should touch) the extra 'over' is shared out by u
    u_end = 1.0 + (1.0 if want and any(over) else 0.0)
    def qfun(j, u):
        a = a0[j] + span[j] * min(u, 1.0) + over[j] * max(0.0, u - 1.0)
        return sw[j] @ Quaternion(axes[j], a)
    u, touched, bad = _sweep(P, side, names, qfun, u_end, tg, S)
    if bad:                                                # touching even nearly straight: open it further
        for k in range(1, 9):
            a0 = [a_set[j] * START - math.radians(4 * k) for j in range(3)]
            span = [a_set[j] - a0[j] for j in range(3)]
            pts = _seg_pts(P, side, names, [qfun(j, 0.0) for j in range(3)], S)
            if not any(_contact(tg, pts, None)): break
        u, touched, bad = _sweep(P, side, names, qfun, u_end, tg, S)
    for j, n in enumerate(names):
        pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = qfun(j, u[j])
    return dict(u=u, touched=touched, stuck=bad)

def _thumb(P, side, tg, S, mode):
    pb = P['arm'].pose.bones
    names = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    q_set = [_q(pb[n]) for n in names]
    q_open = [Quaternion() for _ in names]
    u_end = 1.3 if mode == 'reach' else 1.0
    qfun = lambda j, u: _pow(q_open[j], q_set[j], u)
    u, touched, bad = _sweep(P, side, names, qfun, u_end, tg, S)
    if bad:
        # the rest thumb already touches: start from a thumb turned away (out of the palm plane or to the side) instead
        B = P['arm'].data.bones
        Mh = B['hand_' + side].matrix_local.to_3x3(); M1i = B[names[0]].matrix_local.to_3x3().inverted()
        axs = [(M1i @ (Mh @ Vector(a))).normalized() for a in ((1, 0, 0), (0, 0, 1))]
        tries = [(axs[0], -1), (axs[0], 1), (axs[1], -1), (axs[1], 1)]
        done = False
        for deg in (15, 30, 45, 60, 75):
            for ax, sg in tries:
                q_open[0] = Quaternion(ax, math.radians(sg * deg))
                pts = _seg_pts(P, side, names, [qfun(j, 0.0) for j in range(3)], S)
                if not any(_contact(tg, pts, None)): done = True; break
            if done: break
        u, touched, bad = _sweep(P, side, names, qfun, u_end, tg, S)
    for j, n in enumerate(names):
        pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = qfun(j, u[j])
    return dict(u=u, touched=touched, stuck=bad, qfun=qfun)

def _frames(P, side):
    """every hand bone's frame in the hand bone's frame, from the current joint rotations"""
    pb = P['arm'].pose.bones; out = {}
    for n in _bones(side)[1:]:
        par = P['arm'].data.bones[n].parent.name
        base = out.get(par, Matrix.Identity(4))
        out[n] = base @ _rel(P, n) @ _q(pb[n]).to_matrix().to_4x4()
    return out

def seat(P, side, obj, max_push=0.03):
    """push a bone-parented object out of the palm along the palm normal (hand +z) if the palm sinks into it"""
    arm = P['arm']
    if obj.parent is not arm or obj.parent_bone != 'hand_' + side: return 0.0
    S = samples(P, side); pts = _pts_of(S, 'hand_' + side, {}); push = 0.0
    bpy.context.view_layer.update()
    Fh = arm.matrix_world @ arm.pose.bones['hand_' + side].matrix
    for _ in range(15):
        d = min(Target([obj], Fh).sd(p) for p in pts) if pts else 1.0
        if d >= MARGIN: break
        step = min(max_push - push, max(0.0007, MARGIN - d))
        if step <= 0: break
        obj.location.z += step; push += step
        bpy.context.view_layer.update()
    return push

def _key(P, side, objs, style, Fh):
    pb = P['arm'].pose.bones
    k = [side, style]
    for n in _bones(side)[1:]:
        q = _q(pb[n]); k += [round(c, 3) for c in q]
    for o in objs:
        m = Fh.inverted() @ o.matrix_world
        k += [o.name] + [round(c, 4) for row in m for c in row]
    return tuple(k)

def _side_fn(obj):
    """side of a thin object (card, ticket) a world point is on, along its thinnest axis (+1 / -1): the print side or
    the back. (Nearest-face normals can't tell: both faces point out.) Thicker objects: always +1 (no lock)."""
    vs = [v.co for v in obj.data.vertices] if obj.type == 'MESH' and obj.data.vertices else [Vector()]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    ax = min(range(3), key=lambda i: hi[i] - lo[i]); c = (lo[ax] + hi[ax]) / 2
    if (hi[ax] - lo[ax]) * obj.matrix_world.to_scale()[ax] > 0.004:
        return lambda p_world: 1                           # thicker than a card: fingers may go round its edges
    Mi = obj.matrix_world.inverted()
    return lambda p_world: 1 if (Mi @ p_world)[ax] >= c else -1

# ---------- 1. place the object in the hand (people shift what they hold until it sits) ----------
def _meshes(objs):
    """the meshes of the held objects and all their children that show in the render (hidden ones are skipped, e.g. the
    plain scanner box under props.upgrade_scanner's model)"""
    out = []
    def walk(o):
        if o.type == 'MESH' and o not in out and not (o.hide_render or o.hide_viewport): out.append(o)
        for c in o.children: walk(c)
    for o in objs: walk(o)
    return out

def _hand_tree(P, side, Fi, radius=0.17):
    """the deformed hand skin (all modifiers) in the hand bone's frame, as a BVH"""
    dg = bpy.context.evaluated_depsgraph_get()
    sk = P['skin']; ev = sk.evaluated_get(dg); me = ev.to_mesh()
    arm = P['arm']; c = Fi @ (arm.matrix_world @ arm.pose.bones['hand_' + side].tail)
    M = Fi @ sk.matrix_world
    verts = [M @ v.co for v in me.vertices]
    keep = set(i for i, v in enumerate(verts) if (v - c).length < radius)
    polys = [tuple(p.vertices) for p in me.polygons if all(i in keep for i in p.vertices)]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None, [verts[i] for i in keep]

def _obj_geom(objs, Fi):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in _meshes(objs):
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = Fi @ o.matrix_world
        out.append(([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        ev.to_mesh_clear()
    return out

def _overlap(htree, geom, d):
    n = 0
    for vs, ps in geom:
        if ps: n += len(htree.overlap(BVHTree.FromPolygons([v + d for v in vs], ps)))
    return n

def place(P, side, objs, limit=0.012):
    """shift the held object(s) (bone-parented to the hand) by the smallest move, up to <limit> m, that takes them
    out of the hand-set fingers and palm; the hand stays as it is. Returns the move (hand frame, m)."""
    arm = P['arm']; pb = arm.pose.bones
    movable = [o for o in objs if o.parent is arm and o.parent_bone == 'hand_' + side]
    if not movable: return Vector()
    bpy.context.view_layer.update()
    Fi = (arm.matrix_world @ pb['hand_' + side].matrix).inverted()
    htree, _ = _hand_tree(P, side, Fi)
    if htree is None: return Vector()
    geom = _obj_geom(movable, Fi)
    # each digit's tip stays on the side of the object it started on (the thumb on a card's print, the fingers
    # behind it): a move that slides a thin card past the thumb would also clear the crossings
    side_of = _side_fn(movable[0]); Fh = Fi.inverted()
    tips = [arm.matrix_world @ pb['%s_03_%s' % (c, side)].head for c in FINGERS + ('thumb',)]
    def sides(d):                                          # moving the object by d = moving the tips by -d
        dw = Fh.to_3x3() @ d
        return [side_of(tp - dw) for tp in tips]
    s0 = sides(Vector())
    def cost(d):
        if sides(d) != s0: return 1e12
        return _overlap(htree, geom, d) * 1000 + d.length * 1000.0                # hits first, then the smallest move
    best = Vector(); bc = cost(best)
    if bc < 1: return best
    dirs = [Vector((x, y, z)).normalized() for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z]
    step = 0.004
    while step > 0.0004:
        improved = False
        for dv in dirs:
            c = best + dv * step
            if c.length > limit: continue
            cc = cost(c)
            if cc < bc - 1e-9: best, bc, improved = c, cc, True
        if not improved: step *= 0.5
    for o in movable: o.location = o.location + best          # bone space axes = the hand bone's frame
    bpy.context.view_layer.update()
    return best

def _palm_tree(P, side, Fi, radius=0.17):
    """the palm, the back of the hand and the ball of the thumb (skin nearest the hand bone or thumb_01, not the
    fingers or the outer thumb), hand frame BVH"""
    from mathutils.geometry import intersect_point_line
    dg = bpy.context.evaluated_depsgraph_get()
    sk = P['skin']; ev = sk.evaluated_get(dg); me = ev.to_mesh()
    arm = P['arm']; pb = arm.pose.bones; M = Fi @ sk.matrix_world; Ma = Fi @ arm.matrix_world
    c = Ma @ pb['hand_' + side].tail
    verts = [M @ v.co for v in me.vertices]
    segs = [(n, Ma @ pb[n].head, Ma @ pb[n].tail) for n in _bones(side) + ['lowerarm_' + side]]
    def owner(p):
        best = None
        for n, h, t in segs:
            q, f = intersect_point_line(p, h, t); f = min(max(f, 0.0), 1.0)
            d = (p - (h + (t - h) * f)).length
            if best is None or d < best[0]: best = (d, n)
        return best[1]
    polys = []
    for p_ in me.polygons:
        ctr = sum((verts[i] for i in p_.vertices), Vector()) / len(p_.vertices)
        if (ctr - c).length < radius * 0.6 and owner(ctr) in ('hand_' + side, 'thumb_01_' + side): polys.append(tuple(p_.vertices))
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None

def snug(P, side, objs, limit=0.025):
    """move the held object(s) towards the palm (hand -z) until they rest on the skin (palm or the opened fingers),
    up to <limit> m: the prop sits in the hand, not floating over it (Mads, 11 Dec 2026: "the grip is loose")"""
    arm = P['arm']; pb = arm.pose.bones
    movable = [o for o in objs if o.parent is arm and o.parent_bone == 'hand_' + side]
    if not movable: return 0.0
    bpy.context.view_layer.update()
    Fi = (arm.matrix_world @ pb['hand_' + side].matrix).inverted()
    htree = _palm_tree(P, side, Fi)
    if htree is None: return 0.0
    geom = _obj_geom(movable, Fi)
    def hit_polys(d):
        out = set()
        for vs, ps in geom:
            if ps: out |= {a for a, _ in htree.overlap(BVHTree.FromPolygons([v + d for v in vs], ps))}
        return out
    s0 = hit_polys(Vector())                                 # skin already touching it (fingers, thumb): ignore
    if _DEBUG: print('  snug start overlap', len(s0), [o.name for o in movable])
    def touch(d): return bool(hit_polys(d) - s0)
    dz = Vector((0, 0, -1)); lo, hi = 0.0, None
    for s_ in range(1, 26):
        t = limit * s_ / 25
        if touch(dz * t): hi = t; break
        lo = t
    if hi is None: return 0.0                                # nothing under it within reach: leave it
    for _ in range(5):
        m = (lo + hi) / 2
        if touch(dz * m): hi = m
        else: lo = m
    lo = max(0.0, lo - 0.0005)
    if _DEBUG: print('  snug moved mm', round(lo * 1000, 1), 'hit at', hi)
    for o in movable: o.location = o.location + dz * lo
    bpy.context.view_layer.update()
    return lo

# ---------- 2. close resting fingers until they touch ----------
def _close_touch(P, side, f, tg, S, over):
    pb = P['arm'].pose.bones
    names = ['%s_0%d_%s' % (f, j, side) for j in (1, 2, 3)]
    axes = [_curl_axis(P, n, side) for n in names]
    q0 = [_q(pb[n]) for n in names]
    ov = [math.radians(o) for o in over]
    qfun = lambda j, u: q0[j] @ Quaternion(axes[j], ov[j] * u)
    u, touched, bad = _sweep(P, side, names, qfun, 1.0, tg, S, steps=20)
    if bad or not touched: u = [0.0, 0.0, 0.0]               # already touching, or nothing within reach: leave it
    for j, n in enumerate(names):
        pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = qfun(j, u[j])
    return dict(u=u, touched=touched or bad, stuck=False)

def _thumb_touch(P, side, tg, S, reach):
    pb = P['arm'].pose.bones
    names = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    q_set = [_q(pb[n]) for n in names]; q_open = [Quaternion() for _ in names]
    u_end = 1.25 if reach else 1.0
    qfun = lambda j, u: _pow(q_open[j], q_set[j], u)
    if reach:
        u, touched, bad = _sweep(P, side, names, lambda j, v: qfun(j, 1.0 + v * (u_end - 1.0)), 1.0, tg, S, steps=16)
        if bad or not touched: u = [0.0, 0.0, 0.0]
        u = [1.0 + x * (u_end - 1.0) for x in u]
        for j, n in enumerate(names): pb[n].rotation_quaternion = qfun(j, u[j])
    else:
        u = [1.0, 1.0, 1.0]
    return dict(u=u, touched=reach, stuck=False, qfun=qfun)

def _open_hand(P, side):
    """fingers nearly straight (START of their hand-set curl, spread kept); returns the saved pose"""
    pb = P['arm'].pose.bones; saved = {n: _q(pb[n]) for n in _bones(side)[1:]}
    for f in FINGERS:
        for j in (1, 2, 3):
            n = '%s_0%d_%s' % (f, j, side); ax = _curl_axis(P, n, side)
            sw, a = _swing_twist(saved[n], ax)
            pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = sw @ Quaternion(ax, a * START)
    return saved                                          # the thumb keeps its hand-set pose (settle() fixes it)

def grasp(P, side, obj, style='wrap', report=False, place_limit=None, mode=None):
    """fit <side> hand to obj (a mesh or a list of meshes; children of a mesh count too) in grip style <style>.
    Call after the arm and the hand-set fingers are posed for the frame.
    mode 'fit' (default; the hand-set shape stays): 1. the object shifts (max 12 mm, once per object) to sit out of
    the palm and fingers, 2. fingers that rest on it close until they touch, 3. whatever still goes through on the
    real deformed skin opens a little (settle) until nothing crosses. mode 'sweep': every finger closes from open with
    contact stops (for things the hand grabs that aren't parented to it, e.g. a pole)."""
    g = GRIPS[style]; mode = mode or g.get('mode', 'fit')
    objs = [o for o in (obj if isinstance(obj, (list, tuple)) else [obj]) if o is not None]
    if not objs: return {}
    arm = P['arm']; pb = arm.pose.bones
    names = _bones(side)[1:]
    placed = P.setdefault('grasp_placed', set()); variant = P.setdefault('grasp_variant', {})
    q_set = [_q(pb[n]) for n in names]                    # the hand-set shape (every attempt starts from it)
    loc0 = {o.name: o.location.copy() for o in objs}
    todo = [o for o in objs if o.name not in placed]
    v0 = variant.get(objs[0].name, 0)
    rep = _attempt(P, side, objs, g, style, mode, todo, place_limit, v0)
    if g.get('retry') and todo and v0 == 0:
        # thin props (card, ticket): if something still crosses, try again with the thumb opened while the object is
        # placed and closed onto it from rest (wide slips, a card held low); keep whichever crosses less
        h0 = check(P, _meshes(objs), side)['hits']
        if h0:
            first = ([_q(pb[n]) for n in names], {o.name: o.location.copy() for o in objs}, rep)
            for n, q in zip(names, q_set): pb[n].rotation_quaternion = q
            for o in objs: o.location = loc0[o.name]
            rep = _attempt(P, side, objs, g, style, mode, todo, place_limit, 1)
            if check(P, _meshes(objs), side)['hits'] < h0:
                for o in objs: variant[o.name] = 1
            else:
                for n, q in zip(names, first[0]): pb[n].rotation_quaternion = q
                for o in objs: o.location = first[1][o.name]
                rep = first[2]
            bpy.context.view_layer.update()
            P['grasp_cache'][_key(P, side, objs, style + mode, arm.matrix_world @ pb['hand_' + side].matrix)] = (
                [_q(pb[n]) for n in names], rep)
    for o in todo: placed.add(o.name)
    import limits                                          # no finger bent past a human finger (11 Dec 2026)
    if limits.clamp_fingers(P, side): bpy.context.view_layer.update()
    bo = 'none'
    if g.get('retry') and not todo:
        rep['backoff'] = bo = _thumb_backoff(P, side, objs)
    if g.get('retry'):
        # last word on every frame, whatever came before (cache, placement frame, finger clamp, backoff): if the real
        # skin still crosses, settle every digit on it now (Reel 22, 11 Dec 2026)
        ms = _meshes(objs)
        bpy.context.view_layer.update()
        if ms and (bo is None if bo != 'none' else check(P, ms, side)['hits']):   # the backoff has checked already
            rep['final'] = settle(P, side, ms)
            limits.clamp_fingers(P, side); bpy.context.view_layer.update()
            if rep['final'] == -1 and not P.get('_still_thumb'):
                rep['still_thumb'] = _still_thumb(P, side, obj, style, place_limit, mode, names, q_set, ms)
    return rep if report else {}

def _still_thumb(P, side, obj, style, place_limit, mode, names, q_set, ms):
    """last resort for a thin prop whose living thumb still crosses after the backoff and settle (Danish long video,
    12 Dec 2026: pax_f's card as her hand turns to the reader, thumb_02 8 hits on 4 frames, clean with ALIVE=0): fit
    again with the thumb's living motion half, then fully, taken out (the rest of the hand keeps moving). The smallest
    change that clears wins; nothing clears -> the fewest crossings. Returns the share taken out (None = no still twin)."""
    pb = P['arm'].pose.bones; st = P.get('still', {}); t = P.get('t')
    th = [n for n in names if n.startswith('thumb')]
    if not th or not all(st.get(n) and st[n][0] == t for n in th): return None
    q0 = dict(zip(names, q_set))
    best = (check(P, ms, side)['hits'], [_q(pb[n]) for n in names], 0.0)
    for w in (0.5, 1.0):
        for n in names: pb[n].rotation_quaternion = q0[n]
        for n in th: pb[n].rotation_quaternion = q0[n].slerp(st[n][1], w)
        P['_still_thumb'] = True
        try: grasp(P, side, obj, style, place_limit=place_limit, mode=mode)
        finally: P.pop('_still_thumb', None)
        bpy.context.view_layer.update(); h = check(P, ms, side)['hits']
        if h < best[0]: best = (h, [_q(pb[n]) for n in names], w)
        if h == 0: break
    for n, q in zip(names, best[1]): pb[n].rotation_quaternion = q
    bpy.context.view_layer.update()
    return best[2]

def _thumb_backoff(P, side, objs):
    """thin props once placed (a pinched slip, a shown card, the phone): the living fingers can turn the thumb into
    the paper on a later frame (Reel 22, 11 Dec 2026), and a placed prop gets no retry; where the prop sits in the
    hand also depends on the frame it was first held on. If the real skin still crosses, move the thumb the smallest
    step that clears it: its base turned out of the palm plane or to the side, or its two outer joints uncurled
    (2-16 deg). Returns (what, degrees) (0.0 = untouched, None = didn't clear)."""
    ms = _meshes(objs)
    if not ms or check(P, ms, side)['hits'] == 0: return 0.0
    pb = P['arm'].pose.bones; B = P['arm'].data.bones
    names = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    q0 = [_q(pb[n]) for n in names]
    Mh = B['hand_' + side].matrix_local.to_3x3(); M1i = B[names[0]].matrix_local.to_3x3().inverted()
    axs = [(M1i @ (Mh @ Vector(a))).normalized() for a in ((1, 0, 0), (0, 0, 1))]
    curl = [_curl_axis(P, n, side) for n in names[1:]]
    def tries(deg):
        r = math.radians(deg)
        for ax in axs:
            for sg in (1, -1): yield ('base', [Quaternion(ax, sg * r) @ q0[0], q0[1], q0[2]])
        yield ('uncurl', [q0[0]] + [q @ Quaternion(a, -r) for q, a in zip(q0[1:], curl)])
    for deg in (2, 4, 6, 9, 12, 16):
        for what, qs in tries(deg):
            for n, q in zip(names, qs): pb[n].rotation_quaternion = q
            bpy.context.view_layer.update()
            if check(P, ms, side)['hits'] == 0: return (what, float(deg))
    for n, q in zip(names, q0): pb[n].rotation_quaternion = q
    bpy.context.view_layer.update()
    return None

def _attempt(P, side, objs, g, style, mode, todo, place_limit, var):
    """one fit: place the objects not yet placed, then close and settle. var 1 = thumb opened for the placement and
    closed onto the object from rest (see grasp())"""
    arm = P['arm']; pb = arm.pose.bones; names = _bones(side)[1:]
    for o in todo:
        lim = g.get('place', 0.012) if place_limit is None else place_limit
        if mode == 'sweep':                               # the fingers will close round it: only the palm counts
            saved = _open_hand(P, side)
            if var == 1:
                for j in (1, 2, 3):
                    n = 'thumb_0%d_%s' % (j, side); saved[n] = _q(pb[n])
                    pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = Quaternion()
            bpy.context.view_layer.update()
            place(P, side, [o], lim)
            if g.get('snug'): snug(P, side, [o])
            for n, q in saved.items(): pb[n].rotation_quaternion = q
        else:
            place(P, side, [o], lim)
    bpy.context.view_layer.update()
    Fh = arm.matrix_world @ pb['hand_' + side].matrix
    cache = P.setdefault('grasp_cache', {})
    key = _key(P, side, objs, style + mode + ('v1' if var else ''), Fh)
    if key in cache:
        for n, q in zip(names, cache[key][0]):
            pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q
        return cache[key][1]
    S = samples(P, side)
    tg = Target(_meshes(objs), Fh)
    if mode == 'sweep':
        rep = {f: _finger(P, side, f, tg, S, g) for f in FINGERS}
        if g.get('thumb_from_rest') or var == 1: rep['thumb'] = _thumb(P, side, tg, S, g['thumb'])   # closes onto the print
        else: rep['thumb'] = _thumb_touch(P, side, tg, S, g['thumb'] == 'reach')
    else:
        rep = {f: (_close_touch(P, side, f, tg, S, g['over']) if f in g['touch'] else dict(u=[0] * 3, touched=False, stuck=False))
               for f in FINGERS}
        rep['thumb'] = _thumb_touch(P, side, tg, S, g['thumb'] == 'reach')
    rep['settle'] = settle(P, side, _meshes(objs), rep)
    if g.get('tight', True):
        pre = [_q(pb[n]) for n in names]; bpy.context.view_layer.update()
        h0 = check(P, _meshes(objs), side)['hits']
        rep['tight'] = tighten(P, side, objs)
        if rep['tight']:
            rep['settle2'] = settle(P, side, _meshes(objs), rep)
            if check(P, _meshes(objs), side)['hits'] > h0:  # tightening made it cross: keep the looser fit
                for n, q in zip(names, pre): pb[n].rotation_quaternion = q
                rep['tight'] = {}
    cache[key] = ([_q(pb[n]) for n in names], rep)
    if len(cache) > 4000: cache.clear()
    return rep

# ---------- per-frame check on the real (evaluated, deformed, subdivided) meshes ----------
def check(P, objs, side=None, radius=0.22, where=False):
    """count skin triangles of the hand(s) that intersect each held object; rep['hits'] == 0 means no finger, palm or
    thumb goes through anything. Also reports the deepest hand vertex inside a closed object (m), and with
    where=True how many hits sit nearest each hand bone (rep['bones'])."""
    from mathutils.geometry import intersect_point_line
    dg = bpy.context.evaluated_depsgraph_get()
    sk = P['skin']; ev = sk.evaluated_get(dg); me = ev.to_mesh(); mw = sk.matrix_world
    arm = P['arm']; pb = arm.pose.bones
    sides = ('l', 'r') if side is None else (side,)
    centres = [arm.matrix_world @ pb['hand_' + s].tail for s in sides]
    verts = [mw @ v.co for v in me.vertices]
    keep = set(i for i, v in enumerate(verts) if min((v - c).length for c in centres) < radius)
    polys = [tuple(p.vertices) for p in me.polygons if all(i in keep for i in p.vertices)]
    ev.to_mesh_clear()
    rep = {'hits': 0, 'depth': 0.0, 'per': {}, 'bones': {}}
    if not polys: return rep
    hand_tree = BVHTree.FromPolygons(verts, polys)
    segs = []
    if where:
        for s_ in sides:
            for n in _bones(s_) + ['lowerarm_' + s_]:
                segs.append((n, arm.matrix_world @ pb[n].head, arm.matrix_world @ pb[n].tail))
    for o in objs:
        if o is None: continue
        tg = Target([o])
        pairs = [pr for t in tg.trees for pr in hand_tree.overlap(t)]
        rep['per'][o.name] = len(pairs); rep['hits'] += len(pairs)
        for a, _ in pairs if where else ():
            c = sum((verts[i] for i in polys[a]), Vector()) / len(polys[a])
            best = None
            for n, h, t in segs:
                q, f = intersect_point_line(c, h, t); f = min(max(f, 0.0), 1.0)
                d = (c - (h + (t - h) * f)).length
                if best is None or d < best[0]: best = (d, n)
            rep['bones'][best[1]] = rep['bones'].get(best[1], 0) + 1
        for i in keep:
            sd = tg.sd(verts[i])
            if -0.02 < sd < -rep['depth']: rep['depth'] = -sd     # deeper than 2 cm = far side of a thin object
    return rep

def settle(P, side, objs, rep=None, max_iter=30):
    """last step of grasp(): check the real deformed skin and move whichever finger or thumb still crosses the object
    by the small turn that removes the most crossing triangles (fingers open 2-6 degrees at the joints up to the
    crossing segment; the thumb tries small turns out of the palm plane, sideways and at its joints). The real mesh
    matters for thin things: a finger can straddle a 0.8 mm card with every vertex outside it."""
    pb = P['arm'].pose.bones; B = P['arm'].data.bones
    Mh = B['hand_' + side].matrix_local.to_3x3()
    def hits():
        bpy.context.view_layer.update(); return check(P, objs, side, where=True)
    def rot(n, ax_local, deg):
        pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = _q(pb[n]) @ Quaternion(ax_local, math.radians(deg))
    def hand_axis(n, v):
        return (B[n].matrix_local.to_3x3().inverted() @ (Mh @ Vector(v))).normalized()
    side_of = _side_fn(objs[0])
    def tip_side(c):
        """which side of the object the digit's last joint is on: a move may never push a finger or the thumb
        through a thin card to its other side, however many crossings that would remove"""
        bpy.context.view_layer.update()
        return side_of(P['arm'].matrix_world @ pb['%s_03_%s' % (c, side)].head)
    side0 = {c: tip_side(c) for c in FINGERS + ('thumb',)}
    r = hits()
    for it in range(max_iter):
        if r['hits'] == 0: return it
        chains = set()
        for bn in r['bones']:
            c = bn.split('_')[0]
            if c in FINGERS or c == 'thumb': chains.add((c, int(bn.split('_')[1])))
        if not chains: return -1
        improved = False
        for c, k in sorted(chains):
            moves = []
            if c == 'thumb':
                for j in (1, 2, 3):
                    n = 'thumb_0%d_%s' % (j, side)
                    for deg in (-3, 3, -6, 6, -10, 10):
                        moves.append([(n, _curl_axis(P, n, side), deg)])
                n1 = 'thumb_01_' + side
                for v in ((1, 0, 0), (0, 0, 1), (0, 1, 0)):
                    for deg in (-3, 3, -6, 6, -10, 10): moves.append([(n1, hand_axis(n1, v), deg)])
            else:
                for deg in (-2, -5, -10, -16):
                    moves.append([('%s_0%d_%s' % (c, j, side), _curl_axis(P, '%s_0%d_%s' % (c, j, side), side), deg) for j in range(1, k + 1)])
                n = '%s_0%d_%s' % (c, k, side)
                moves.append([(n, _curl_axis(P, n, side), -6)])
            # smallest change first: a move scores its remaining crossings plus its size, so the thumb lifts a little
            # off the card's face instead of swinging away from it
            bestm, bestr, bests = None, r, r['hits']
            for mv in moves:
                saved = [(n, _q(pb[n])) for n, _, _ in mv]
                for n, ax, deg in mv: rot(n, ax, deg)
                rr = hits()
                if tip_side(c) != side0[c]: rr = dict(rr, hits=10 ** 6)    # went through to the other side
                sc_ = rr['hits'] + 3.0 * max(abs(d) for _, _, d in mv)
                if rr['hits'] < r['hits'] and sc_ < bests + (3.0 * 18 if bestm is None else 0):
                    if bestm is None or sc_ < bests: bestm, bestr, bests = mv, rr, sc_
                for n, q in saved: pb[n].rotation_quaternion = q
            if bestm:
                for n, ax, deg in bestm: rot(n, ax, deg)
                r = bestr; improved = True
        if not improved: return -1
    bpy.context.view_layer.update()
    return max_iter if check(P, objs, side)['hits'] == 0 else -1

# ---------- 4. the thumb pad on a point of a phone screen (thumb_at) ----------
def _nelder_mead(f, x0, step, iters=260, tol=1e-9):
    n = len(x0); pts = [list(x0)] + [[x0[j] + (step[j] if j == i else 0.0) for j in range(n)] for i in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = sorted(range(n + 1), key=lambda i: vals[i]); pts = [pts[i] for i in order]; vals = [vals[i] for i in order]
        if vals[-1] - vals[0] < tol: break
        c = [sum(p[j] for p in pts[:-1]) / n for j in range(n)]
        xr = [c[j] + (c[j] - pts[-1][j]) for j in range(n)]; fr = f(xr)
        if fr < vals[0]:
            xe = [c[j] + 2 * (c[j] - pts[-1][j]) for j in range(n)]; fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = [c[j] + 0.5 * (pts[-1][j] - c[j]) for j in range(n)]; fc = f(xc)
            if fc < vals[-1]: pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    pts[i] = [pts[0][j] + 0.5 * (pts[i][j] - pts[0][j]) for j in range(n)]; vals[i] = f(pts[i])
    i = min(range(n + 1), key=lambda i: vals[i]); return pts[i], vals[i]

def _sd_phone(p, half, r):
    """signed distance to a box (half sizes) whose four edges along z are rounded with radius r (the phone's shape)"""
    qx = abs(p.x) - (half[0] - r); qy = abs(p.y) - (half[1] - r)
    d2 = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r
    wz = abs(p.z) - half[2]
    return min(max(d2, wz), 0.0) + math.hypot(max(d2, 0.0), max(wz, 0.0))

def _np_samples(S, bones):
    """the samples of <bones> as numpy arrays for fast blending: weights (N, nb) over S's bone list and each sample's
    position in each of those bones' frames (nb, N, 3)"""
    import numpy as np
    wls = [wl for b in bones for wl in S.get(b, [])]
    bl = sorted({b for wl in wls for b, _, _ in wl})
    W = np.zeros((len(wls), len(bl))); Lc = np.zeros((len(bl), len(wls), 3))
    for i, wl in enumerate(wls):
        for b, w, loc in wl:
            k = bl.index(b); W[i, k] = w; Lc[k, i] = (loc.x, loc.y, loc.z)
    return bl, W, Lc

def _np_blend(bl, W, Lc, Mframes, Mpre):
    """sample positions: sum_b w_b (Mpre @ M_b) @ loc_b, with Mframes overriding some bones' frames"""
    import numpy as np
    out = np.zeros((W.shape[0], 3))
    for k, b in enumerate(bl):
        M = Mpre @ Mframes[b]
        R = np.array(M.to_3x3()); t = np.array(M.translation)
        out += W[:, k:k + 1] * (Lc[k] @ R.T + t)
    return out

def _np_sd_phone(p, half, r):
    import numpy as np
    q = np.abs(p)
    qx = q[:, 0] - (half[0] - r); qy = q[:, 1] - (half[1] - r)
    d2 = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    wz = q[:, 2] - half[2]
    return np.minimum(np.maximum(d2, wz), 0) + np.hypot(np.maximum(d2, 0), np.maximum(wz, 0))

def _np_sd_rbox(p, half, r):
    """signed distance to a box with every edge rounded (radius r): the scanner's shape (bevel on all edges)"""
    import numpy as np
    q = np.abs(p) - (np.array(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r

def _rest_samples(P, side, bones, near=None):
    """exact linear-blend skin samples for vertices driven mostly by <bones>: rest positions (shape keys applied, no
    armature) and every deform weight, so positions follow any pose exactly: p = sum_b w_b Pose_b Rest_b^-1 p_rest.
    Returns (bone list, W (N, nb), Lc (nb, N, 3) = Rest_b^-1 p_rest, vertex indices)"""
    import numpy as np
    sk = P['skin']; arm = P['arm']; B = arm.data.bones
    mods = [m for m in sk.modifiers if m.show_viewport]
    for m in mods: m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = sk.evaluated_get(dg); me = ev.to_mesh()
    Ma = arm.matrix_world.inverted() @ sk.matrix_world
    rest = [Ma @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    for m in mods: m.show_viewport = True
    bpy.context.view_layer.update()
    gname = {g.index: g.name for g in sk.vertex_groups if g.name in B}
    want = set(bones); rows = []
    for v in sk.data.vertices:
        ws = [(gname[g.group], g.weight) for g in v.groups if g.group in gname and g.weight > 0.0]
        tot = sum(w for _, w in ws)
        if tot <= 0: continue
        if sum(w for b, w in ws if b in want) < 0.12 * tot: continue
        rows.append((v.index, [(b, w / tot) for b, w in ws]))
    bl = sorted({b for _, ws in rows for b, _ in ws})
    W = np.zeros((len(rows), len(bl))); Lc = np.zeros((len(bl), len(rows), 3))
    Ri = {b: B[b].matrix_local.inverted() for b in bl}
    for i, (vi, ws) in enumerate(rows):
        for b, w in ws:
            k = bl.index(b); W[i, k] = w; Lc[k, i] = tuple(Ri[b] @ rest[vi])
    return bl, W, Lc, [vi for vi, _ in rows]

LIM1 = 75
def thumb_at(P, side, phone, size, screen_uv, lift=0.0, press=0.0, base=None, margin=0.0012, passes=2, contact=False, wrap=None):
    """turn the thumb (3 joints) so its pad rests on the phone screen at screen_uv (u from the left edge as the holder
    sees the screen, v from the top, 0..1 of the screen area); lift 0..1 raises it off the glass (~2 cm at 1), press
    (m) sinks the pad that far (0 = touching). No thumb skin goes into the phone (rounded-box test on the blended
    skin, then the real mesh check). base: the thumb quaternions to start from (default: the current ones).
    wrap: dict(sx=+-1 (which long edge), y, inset, deep, lim=(3 max turns, deg)[, drop, along, round_all]) turns the
    thumb over that long edge instead (human._wrap_thumb): its last segment touches the front face inset..deep in
    from the edge (or up to drop down the side), lying flat; round_all = every edge of the box is rounded.
    Returns {'err': pad distance from the point (m), 'hits': real-mesh crossings, 'x': the turns}."""
    import numpy as np
    arm = P['arm']; pb = arm.pose.bones; B = arm.data.bones
    names = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    bpy.context.view_layer.update()
    Fh = arm.matrix_world @ pb['hand_' + side].matrix
    Mp = Fh.inverted() @ phone.matrix_world; Mpi = Mp.inverted()           # phone frame <-> hand frame
    half = (size[0] / 2, size[1] / 2, size[2] / 2); r = min(0.008, half[0] * 0.9)
    sdf = _np_sd_rbox if (wrap or {}).get('round_all') else _np_sd_phone     # every edge rounded, or only the four along z
    sw, sh = size[0] - 0.008, size[1] - 0.012                              # the screen plane of add_phone
    u, v = screen_uv
    tgt = np.array(((u - 0.5) * sw, (0.5 - v) * sh, half[2] + margin + 0.02 * lift - press))
    if wrap:                                                # wrap: the pad on the front, <inset> in from the thumb's long edge
        tgt = np.array((wrap['sx'] * (half[0] - wrap['inset']), wrap['y'], half[2] + margin - press))
    q_start = base or [_q(pb[n]) for n in names]
    for n, q in zip(names, q_start): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q
    A = _rest_samples(P, side, names)
    # the pad: on the posed skin of the last thumb segment, the points within 9 mm of its far end, and of those the
    # one furthest to the palm side (the rest mesh doesn't line up with the bone frames, so measure it posed)
    k3 = A[0].index(names[2])
    Hi0 = pb['hand_' + side].matrix.inverted()
    F0 = {b: Hi0 @ pb[b].matrix for b in A[0]}
    cand = np.nonzero(A[1][:, k3] > 0.5)[0]
    Pc = _np_blend(A[0], A[1][cand], A[2][:, cand], F0, Matrix.Identity(4))
    R3 = F0[names[2]].to_3x3()
    ydir = np.array(R3 @ Vector((0, 1, 0))); pdir = np.array(R3 @ _curl_axis(P, names[2], side).cross(Vector((0, 1, 0))).normalized())
    along = Pc @ ydir; near = along > along.max() - 0.009
    kp = int(cand[np.nonzero(near)[0][int((Pc[near] @ pdir).argmax())]])
    Ap = (A[0], A[1][kp:kp + 1], A[2][:, kp:kp + 1])
    m3 = A[1][:, k3] > 0.5                                   # skin that moves with the last thumb segment
    gap = margin + 0.02 * lift - press
    acc = [0.0] * 5
    Hi = pb['hand_' + side].matrix.inverted()
    for it in range(passes):
        bpy.context.view_layer.update()
        q0 = [_q(pb[n]) for n in names]
        Fcur = {b: Hi @ pb[b].matrix for b in A[0]}                # every weighted bone's frame in the hand frame
        axes = [_curl_axis(P, n, side) for n in names]
        Mh = B['hand_' + side].matrix_local.to_3x3(); M1i = B[names[0]].matrix_local.to_3x3().inverted()
        hx = (M1i @ (Mh @ Vector((1, 0, 0)))).normalized(); hz = (M1i @ (Mh @ Vector((0, 0, 1)))).normalized()
        def frames(x, q0=q0, axes=axes, hx=hx, hz=hz, Fcur=Fcur):
            qs = [Quaternion(hz, x[0]) @ Quaternion(hx, x[1]) @ Quaternion(axes[0], x[2]) @ q0[0],
                  Quaternion(axes[1], x[3]) @ q0[1], Quaternion(axes[2], x[4]) @ q0[2]]
            F = dict(Fcur); par = Matrix.Identity(4)
            for n, q in zip(names, qs):
                pn = B[n].parent.name
                F[n] = (F[pn] if n != names[0] else Fcur[pn] if pn in Fcur else Hi @ pb[pn].matrix) @ _rel(P, n) @ q.to_matrix().to_4x4()
            return qs, F
        def cost(x, frames=frames, acc=list(acc)):
            qs, F = frames(x)
            padp = _np_blend(*Ap, F, Mpi)[0]
            d = sdf(_np_blend(*A[:3], F, Mpi), half, r)
            # the pad over the point (in the screen plane), and the thumb tip's closest skin at the wanted height
            P3 = _np_blend(A[0], A[1][m3], A[2][:, m3], F, Mpi); d3 = d[m3]; kc = int(d3.argmin())
            cp = P3[kc] if contact else padp                # the touching skin point (or the fixed pad point)
            if wrap:
                # pad over the edge strip (y is only a wish), lying flat on the face, the last segment along the edge
                cp = P3[kc]; ylim = half[1] - 0.015          # the last segment's touching skin
                inn = wrap['sx'] * (half[0] - float(cp[0]))       # how far in from the long edge the thumb touches
                top = float(cp[2]) > half[2] - 0.001               # on the face (else on the side's upper strip)
                band = (max(wrap['inset'] - inn, 0.0) if top else 0.0) + max(inn - wrap.get('deep', 0.014), 0.0)
                c = (band ** 2 * 4 + (float(d3[kc]) - gap) ** 2 * 4 + min(float(cp[2]) - (half[2] - wrap.get('drop', 0.0)), 0.0) ** 2 * 40
                     + max(abs(float(cp[1])) - ylim, 0.0) ** 2 * 40 + (float(cp[1]) - tgt[1]) ** 2 * 0.05) * 1e4
                dv = np.array(Mpi.to_3x3() @ (F[names[2]].to_3x3() @ Vector((0, 1, 0))))
                c += (dv[0] ** 2 * wrap.get('along', 0.15) + dv[2] ** 2 * 0.6) * 10
                c += sum(max(0.0, q.angle - math.radians(lm)) ** 2 for q, lm in zip(qs, wrap['lim'])) * 400
            else:
                c = (float(((cp[:2] - tgt[:2]) ** 2).sum()) + (float(d3[kc]) - gap) ** 2 * 4) * 1e4
                c += min(float(cp[2]) - half[2], 0.0) ** 2 * 4e4          # in front of the glass: the same place behind the phone is as near to it, and a thumb that rests far round the edge ended up there
            pen = float((np.maximum(margin - d, 0) ** 2).sum())
            tot = [a + b for a, b in zip(acc, x)]           # joint limits on the total turn from the start pose
            lim = sum(max(0.0, abs(a) - math.radians(LIM1)) ** 2 for a in tot[:3]) + sum(max(0.0, -a - math.radians(20), a - math.radians(90)) ** 2 for a in tot[3:])
            return c + pen * 4e6 + lim * 50 + sum(a * a for a in tot) * 1e-3
        if it == 0:                                        # coarse search from many starts, then refine the best few
            grid = [[a, b, c, d, d] for a in (-0.6, 0.0, 0.6) for b in (-0.6, 0.0, 0.6) for c in (-0.6, 0.0, 0.6) for d in (0.15, 0.6)]
            rough = sorted((_nelder_mead(cost, st, [0.2] * 5, iters=120) for st in grid), key=lambda t: t[1])[:4]
            starts = [x for x, _ in rough]
        else:
            starts = [[0.0] * 5]
        best, bv = None, None
        for st in starts:
            x, fv = _nelder_mead(cost, st, [0.08 if it == 0 else 0.04] * 5, iters=500)
            x, fv = _nelder_mead(cost, x, [0.02] * 5, iters=250)
            if bv is None or fv < bv: best, bv = x, fv
        qs, F = frames(best)
        for n, q in zip(names, qs): pb[n].rotation_quaternion = q
        acc = [a + b for a, b in zip(acc, best)]
        padp = _np_blend(*Ap, F, Mpi)[0]
        d3 = sdf(_np_blend(*A[:3], F, Mpi), half, r)[m3]; kc = int(d3.argmin())
        cp = _np_blend(A[0], A[1][m3], A[2][:, m3], F, Mpi)[kc] if contact else padp
        err = float(np.sqrt(((cp[:2] - tgt[:2]) ** 2).sum() + (float(d3[kc]) - gap) ** 2 + min(float(cp[2]) - half[2], 0.0) ** 2))
        if wrap:
            cp = _np_blend(A[0], A[1][m3], A[2][:, m3], F, Mpi)[kc]
            inn = wrap['sx'] * (half[0] - float(cp[0])); top = float(cp[2]) > half[2] - 0.001
            band = (max(wrap['inset'] - inn, 0.0) if top else 0.0) + max(inn - wrap.get('deep', 0.014), 0.0)
            err = float(np.sqrt(band ** 2 + (float(d3[kc]) - gap) ** 2 + min(float(cp[2]) - (half[2] - wrap.get('drop', 0.0)), 0.0) ** 2))
        if _DEBUG:
            dd = sdf(_np_blend(*A[:3], F, Mpi), half, r); dom = A[1].argmax(1)
            bad = {A[0][b]: int(((dd < margin) & (dom == b)).sum()) for b in range(len(A[0])) if ((dd < margin) & (dom == b)).any()}
            P3 = _np_blend(A[0], A[1][m3], A[2][:, m3], F, Mpi)
            print('  pad', [round(c * 1000) for c in padp], 'tgt', [round(c * 1000) for c in tgt], 'tip skin x %d..%d y %d..%d z %d..%d' % tuple(round(c * 1000) for c in (P3[:, 0].min(), P3[:, 0].max(), P3[:, 1].min(), P3[:, 1].max(), P3[:, 2].min(), P3[:, 2].max())))
            for dx0 in (-0.3, 0.3):
                xx = list(best); xx[0] += dx0; print('  x0%+.1f cost %.4g' % (dx0, cost(xx)), end='')
                xx = list(best); xx[3] += dx0; print('  x3%+.1f cost %.4g' % (dx0, cost(xx)), end='')
            print()
            print('thumb_at pass', it, 'cost %.4g' % bv, 'err_mm %.1f' % (err * 1000), 'pen %.3g' % float((np.maximum(margin - dd, 0) ** 2).sum() * 4e6), 'min_d_mm %.1f' % (dd.min() * 1000), 'bad', bad, 'x', [round(math.degrees(a)) for a in best])
    bpy.context.view_layer.update()
    rep = check(P, _meshes([phone]), side, where=True)
    Mw = phone.matrix_world
    return {'err': err, 'hits': rep['hits'], 'bones': rep.get('bones'), 'x': acc,
            'pad_w': Mw @ Vector(tuple(padp)), 'tgt_w': Mw @ Vector(tuple(tgt))}
_DEBUG = False

def gaps(P, side, objs, radius=0.17):
    """per digit: how far its last two segments' real (deformed) skin is from the held object(s), in m (0 = touching).
    The skin is split by the nearest bone segment, as check(where=True) does."""
    from mathutils.geometry import intersect_point_line
    dg = bpy.context.evaluated_depsgraph_get()
    sk = P['skin']; ev = sk.evaluated_get(dg); me = ev.to_mesh(); mw = sk.matrix_world
    arm = P['arm']; pb = arm.pose.bones
    c = arm.matrix_world @ pb['hand_' + side].tail
    verts = [mw @ v.co for v in me.vertices if (mw @ v.co - c).length < radius]
    ev.to_mesh_clear()
    segs = [(n, arm.matrix_world @ pb[n].head, arm.matrix_world @ pb[n].tail) for n in _bones(side) + ['lowerarm_' + side]]
    tg = Target(_meshes(objs))
    out = {}
    for v in verts:
        best = None
        for n, h, t in segs:
            q, f = intersect_point_line(v, h, t); f = min(max(f, 0.0), 1.0)
            d = (v - (h + (t - h) * f)).length
            if best is None or d < best[0]: best = (d, n)
        n = best[1]
        if not (n.endswith('_02_' + side) or n.endswith('_03_' + side)): continue
        dig = n.split('_')[0]
        d = min((t.find_nearest(v)[3] for t in tg.trees), default=1.0)
        if d < out.get(dig, 1.0): out[dig] = d
    return out

# ---------- 5. close the grip until the skin touches (Mads 11 Dec 2026: "the grip is loose") ----------
TIGHT = dict(fingers=math.radians(45), thumb=math.radians(25), sink=0.0008, w=(1.0, 1.0, 1.0))
def tighten(P, side, objs, digits=FINGERS + ('thumb',)):
    """after the fit: each digit curls further (mostly at its two outer joints) until its skin touches the object,
    if it touches within TIGHT's limit; digits with nothing in reach stay as they are. Uses the exact skin blend
    (rest positions + weights); the skin may sink TIGHT['sink'] into the object at the control cage, where the
    smoothed surface still sits just on it. Returns {digit: extra curl in degrees}."""
    import numpy as np
    arm = P['arm']; pb = arm.pose.bones; B = arm.data.bones
    chains = {d: ['%s_0%d_%s' % (d, j, side) for j in (1, 2, 3)] for d in digits}
    allb = [n for c in chains.values() for n in c]
    A = _rest_samples(P, side, allb)
    bpy.context.view_layer.update()
    Fh = arm.matrix_world @ pb['hand_' + side].matrix; Hi = pb['hand_' + side].matrix.inverted()
    trees = []                                             # (tree, closed): open sheets (screens) are unsigned
    dg = bpy.context.evaluated_depsgraph_get()
    for o in _meshes(objs):
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = Fh.inverted() @ o.matrix_world
        vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
        cnt = {}
        for p_ in me.polygons:
            for e in p_.edge_keys: cnt[e] = cnt.get(e, 0) + 1
        closed = bool(cnt) and all(c == 2 for c in cnt.values())
        ev.to_mesh_clear()
        if ps: trees.append((BVHTree.FromPolygons(vs, ps), closed))
    if not trees: return {}
    thin = min((min(o.dimensions) for o in _meshes(objs) if min(o.dimensions) > 0), default=1.0)
    sink_obj = min(TIGHT['sink'], 0.25 * thin)              # a 0.3 mm slip allows almost no sinking
    def sdmin(pts):
        best = 1.0
        for p in pts:
            v = Vector(p)
            for t, closed in trees:
                loc, n, i, d = t.find_nearest(v, 0.05)
                if loc is None: continue
                s = -d if closed and (v - loc).dot(n) < 0 else d
                if s < best: best = s
        return best
    Fcur = {b: Hi @ pb[b].matrix for b in A[0]}
    out = {}
    for d, names in chains.items():
        links = []
        for n in names:                                    # each segment's own skin (sampled)
            if n not in A[0]: links.append(None); continue
            rows = np.nonzero(A[1][:, A[0].index(n)] > 0.5)[0]
            rows = rows[::max(1, len(rows) // 90)]
            links.append((A[0], A[1][rows], A[2][:, rows]) if len(rows) else None)
        if all(l is None for l in links): continue
        axes = [_curl_axis(P, n, side) for n in names]
        q0 = [_q(pb[n]) for n in names]
        w = TIGHT['w']; sink = sink_obj; tmax = TIGHT['thumb' if d == 'thumb' else 'fingers']
        def link_sd(t):
            F = dict(Fcur)
            for j, n in enumerate(names):
                pn = B[n].parent.name
                base_ = F[pn] if pn in F else Hi @ pb[pn].matrix
                F[n] = base_ @ _rel(P, n) @ (q0[j] @ Quaternion(axes[j], w[j] * t[j])).to_matrix().to_4x4()
            return [sdmin(_np_blend(*l, F, Matrix.Identity(4))) if l is not None else 1.0 for l in links]
        # GraspIt-style AutoGrasp on the exact skin: all joints close together; a segment that touches stops its
        # joint and the ones before it; the rest keep closing (the finger wraps round the edge)
        t = [0.0, 0.0, 0.0]; frozen = [False] * 3
        sd0 = link_sd(t)
        if min(sd0) < -sink: continue                       # already in: settle's business
        for k in range(3):
            if sd0[k] < 0.0005:
                for jj in range(k + 1): frozen[jj] = True
        step = tmax / 30; touched = False
        for _ in range(30):
            if all(frozen): break
            nt = [t[jj] if frozen[jj] else min(t[jj] + step, tmax) for jj in range(3)]
            if nt == t: break
            sd = link_sd(nt)
            hit = [k for k in range(3) if sd[k] < 0.0003]
            bad = [k for k in range(3) if sd[k] < -sink]
            if bad:                                         # went in: stop these joints at the last clear pose
                for jj in range(max(bad) + 1): frozen[jj] = True
                touched = True; continue
            t = nt
            if hit:
                for jj in range(max(hit) + 1): frozen[jj] = True
                touched = True
        if not touched: continue                            # nothing within reach: leave the finger as it was
        for j, n in enumerate(names):
            pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q0[j] @ Quaternion(axes[j], w[j] * t[j])
        out[d] = [round(math.degrees(x), 1) for x in t]
    bpy.context.view_layer.update()
    return out
