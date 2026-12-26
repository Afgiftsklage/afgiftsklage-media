"""subs.py: how many sub-renders a motion-blurred frame needs (24 Dec, the PC's sentinel: the last frame of form10 showed
the phone's text twice). lkit's seqmb averages N renders spread over the shutter and picks N from how far things move on
screen, but it looks at the corners of every object's box and drops the fastest 2 %. Two things slip through: a surface
that fills the picture (all its corners are outside: the dive into the phone), and people who walk past in a big still set
(their few objects are the fastest 2 %, and their arms and legs don't show in the boxes at all).
This file measures what the picture shows: a grid of rays from the lens (what is hit, how far does it move on screen) and
the joints of every person. A movement in a part that is out of focus counts less: the blur of the lens hides the steps.
Reel 25 (24 Dec) also counts every object that moves by itself (_own): the grid missed the last of the departing train at the
edge of the picture. This Reel takes that version (26 Dec; before, the Danish one): a card or ticket that glides in from the
picture's edge had 2 steps in 16 frames where up to 21 are needed (found by ready.py's blur check).
load() gives shots.py the pinned kit's lkit with this measure added; no file of the kit is changed. DA_SUBS=0 = as before."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

NX, NY = 24, 14
PX = 2.5            # copies of a sharp edge may sit this far apart (px, as in lkit)
SOFT = 0.35         # in a part out of focus: this share of its blur circle

def _size(sc):
    k = sc.render.resolution_percentage / 100.0
    return sc.render.resolution_x * k, sc.render.resolution_y * k

def _px(sc, cam, p, W, H):
    v = world_to_camera_view(sc, cam, p)
    return (v.x * W, v.y * H, v.z)

def _soft(cam, W, H, dist):
    """how far apart copies may sit at this distance: PX when sharp, more when out of focus"""
    d = cam.data; q = d.dof
    if not q.use_dof or dist <= 0.02: return PX
    s = q.focus_distance
    if q.focus_object: s = -(cam.matrix_world.normalized().inverted() @ q.focus_object.matrix_world.translation).z
    f = d.lens / 1000.0; s = max(s, f * 1.5)
    c = f * f / (max(0.1, q.aperture_fstop) * (s - f)) * abs(dist - s) / dist      # blur circle on the sensor (m)
    return max(PX, SOFT * c / (d.sensor_width / 1000.0) * max(W, H))

def before(sc):
    """at the start of the shutter: what each ray hits, where every joint is"""
    cam = sc.camera; W, H = _size(sc); dg = bpy.context.evaluated_depsgraph_get(); mw = cam.matrix_world.copy()
    fr = [mw @ c for c in cam.data.view_frame(scene=sc)]      # right top, right bottom, left bottom, left top
    o = mw.translation; uv = [((i + 0.5) / NX, (j + 0.5) / NY) for i in range(NX) for j in range(NY)]
    D = [(fr[2].lerp(fr[1], u).lerp(fr[3].lerp(fr[0], u), v) - o).normalized() for u, v in uv]
    # people are left to their joints: a scene ray cast would build a search tree of every dressed body in every frame. The
    # sets keep theirs. First which boxes a ray meets (all at once), then the meshes in those, near to far.
    obs = [q for q in sc.objects if q.type == 'MESH' and not q.hide_render and q.visible_camera and q.matrix_world.translation.z > -20
           and not any(m.type == 'ARMATURE' for m in q.modifiers) and abs(q.matrix_world.determinant()) > 1e-15 and len(q.data.polygons)]
    inv = np.array([q.matrix_world.inverted() for q in obs]); bb = np.array([[c[:] for c in q.bound_box] for q in obs])
    lo, hi = bb.min(1) - 1e-4, bb.max(1) + 1e-4; d3 = np.array([d[:] for d in D])
    ol = np.einsum('nij,j->ni', inv[:, :3, :3], np.array(o)) + inv[:, :3, 3]; dl = np.einsum('nij,rj->nri', inv[:, :3, :3], d3)
    dl = np.where(np.abs(dl) < 1e-9, 1e-9, dl); a = (lo[:, None] - ol[:, None]) / dl; b = (hi[:, None] - ol[:, None]) / dl
    t0 = np.maximum(np.minimum(a, b).max(2), 0.0); t1 = np.maximum(a, b).min(2); rays = []
    for r, d in enumerate(D):
        best, own = 1e9, None
        for n in sorted(np.nonzero(t0[:, r] <= t1[:, r])[0], key=lambda n: t0[n, r]):
            if t0[n, r] >= best: break
            q = obs[n]; v = Vector(dl[n, r]); ln = v.length
            ok, loc, _n, _i = q.ray_cast(Vector(ol[n]), v / ln, depsgraph=dg)
            if ok:
                t = (loc - Vector(ol[n])).length / ln
                if t < best: best, own = t, (q.name, loc.copy())
        rays.append((o + d * (best if own else 60.0), own, (uv[r][0] * W, uv[r][1] * H)))
    return rays, _joints(sc, cam, W, H), _own(sc)

def _own(sc):
    """where every loose object (no figure) stands at the start of the shutter, with the corners of its box"""
    return {q.name: (q.matrix_world.copy(), [Vector(c) for c in q.bound_box]) for q in sc.objects
            if q.type == 'MESH' and not q.hide_render and not any(m.type == 'ARMATURE' for m in q.modifiers)}

def _own_px(sc, cam, was, W, H):
    """the fastest corner in the picture of an object that moved by itself; one that grows or shrinks (a slice that pops on)
    does not count: that is no movement"""
    best = 0.0
    for n, (m, cs) in was.items():
        q = bpy.data.objects.get(n)
        if q is None or q.hide_render or q.matrix_world.translation.z < -20: continue
        w = q.matrix_world; a, b = abs(m.determinant()), abs(w.determinant())
        if b < 1e-12 or abs(a - b) > 0.05 * b or max(abs(w[i][j] - m[i][j]) for i in range(3) for j in range(4)) < 1e-6: continue
        for c in cs:
            u, v = _px(sc, cam, m @ c, W, H), _px(sc, cam, w @ c, W, H)
            # 26 Dec 2026: in the picture at the START or the END of the shutter. With only the end, a card that leaves the
            # picture got 2 steps for its last sliver (rules frame 548: 43 px)
            if u[2] > 0.02 and v[2] > 0.02 and any(-0.02 * W < p[0] < 1.02 * W and -0.02 * H < p[1] < 1.02 * H for p in (u, v)):
                best = max(best, math.hypot(v[0] - u[0], v[1] - u[1]) * PX / _soft(cam, W, H, v[2]))
    return best

def _joints(sc, cam, W, H):
    out = {}
    for a in bpy.data.objects:
        if a.type != 'ARMATURE' or a.matrix_world.translation.z < -20: continue
        for b in a.pose.bones:
            v = _px(sc, cam, a.matrix_world @ b.head, W, H)
            if v[2] > 0.05 and -0.02 * W < v[0] < 1.02 * W and -0.02 * H < v[1] < 1.02 * H: out[(a.name, b.name)] = v
    return out

def after(sc, was):
    """at the end of the shutter: the movement that counts, in px of a sharp edge"""
    cam = sc.camera; W, H = _size(sc); rays, j0, m0 = was; ds = []
    for p, l, x0 in rays:
        if l is not None:
            ob = bpy.data.objects.get(l[0])
            if ob is not None:
                if abs(ob.matrix_world.determinant()) < 1e-9 or ob.matrix_world.translation.z < -20: continue      # put away inside the shutter (a phone screen swaps): not a movement
                p = ob.matrix_world @ l[1]
        v = _px(sc, cam, p, W, H)
        if v[2] <= 0.001: ds.append(4.0 * W); continue
        ds.append(math.hypot(v[0] - x0[0], v[1] - x0[1]) * PX / _soft(cam, W, H, v[2]))
    ds.sort(); d = ds[int(0.97 * (len(ds) - 1))] if ds else 0.0
    j1 = _joints(sc, cam, W, H); who = {}
    for k, v in j0.items():
        if k in j1: who.setdefault(k[0], []).append(math.hypot(j1[k][0] - v[0], j1[k][1] - v[1]) * PX / _soft(cam, W, H, v[2]))
    pe = {n: sorted(q)[int(0.9 * (len(q) - 1))] for n, q in who.items() if len(q) >= 4}
    LAST[:] = [d, max(pe.values(), default=0.0), _own_px(sc, cam, m0, W, H)]
    return max(LAST)
LAST = [0.0, 0.0, 0.0]

def load():
    """the pinned kit's lkit, its need_sub also asking this file"""
    if os.environ.get('DA_SUBS', '1') == '0' or 'lkit' in sys.modules: return
    p = next(os.path.join(d, 'lkit.py') for d in sys.path if os.path.exists(os.path.join(d, 'lkit.py')))
    s = open(p, encoding='utf-8').read()
    for a, b in (
        ('sc.frame_set(f, subframe=0.0); p0 = screen_pts(); m0 = sc.camera.matrix_world.copy()',) * 2,
        ('sc.frame_set(f, subframe=sh); p1 = screen_pts(); m1 = sc.camera.matrix_world.copy()',) * 2,
        ('if not ds: return SUB, 0.0', 'if not ds: ds = [0.0]'),
        ('d = ds[int(0.98 * (len(ds) - 1))] ', 'd = max(d_, ds[int(0.98 * (len(ds) - 1))]) ')):
        if a == b: b = a + ('; b_ = _subs.before(sc)' if 'p0 =' in a else '; d_ = _subs.after(sc, b_)')
        if s.count(a) != 1: raise RuntimeError('subs.py: the kit\'s lkit changed, not found once: ' + a)
        s = s.replace(a, b)
    import types
    m = types.ModuleType('lkit'); m.__file__ = p; m._subs = sys.modules[__name__]; sys.modules['lkit'] = m
    exec(compile(s, p, 'exec'), m.__dict__); print('SUBS on: rays and joints count for the motion blur', flush=True)
