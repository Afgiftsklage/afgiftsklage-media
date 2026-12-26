"""subs.py: how many sub-renders a motion-blurred frame needs (24 Dec, the PC's sentinel: the last frame of form10 showed
the phone's text twice). lkit's seqmb averages N renders spread over the shutter and picks N from how far things move on
screen, but it looks at the corners of every object's box and drops the fastest 2 %. Two things slip through: a surface
that fills the picture (all its corners are outside: the dive into the phone), and people who walk past in a big still set
(their few objects are the fastest 2 %, and their arms and legs don't show in the boxes at all).
This file measures what the picture shows: a grid of rays from the lens (what is hit, how far does it move on screen) and
the joints of every person. A movement in a part that is out of focus counts less: the blur of the lens hides the steps.
25 Dec (found in Reel 26): the rays stopped at the glass, so the street racing past outside the bus windows did not count.
They look through panes now, and everything that moves by itself counts with its fastest point that is really in the picture
(_loose: a lamp post outside the window is too thin for the grid).
From the Danish video (2c4e848), plus one change: a point counts when it is in the picture at the start OR the end of the shutter.
load() gives shots.py the pinned kit's lkit with this measure added; no file of the kit is changed. DA_SUBS=0 = as before."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

NX, NY = 24, 14
PX = 2.5            # copies of a sharp edge may sit this far apart (px, as in lkit)
SOFT = 0.35         # in a part out of focus: this share of its blur circle
SMALL = 10.0        # something smaller than this on screen (px) shows no copies
PLAIN = ('tyre',)    # round and black: that it spins can't be seen (the rest of the bus tells how fast it drives)
JUMP = 0.5          # metres inside one shutter: put there, not moved there (the scenery starts over at the end of its row)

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

_CLEAR = {}
def _pane(o):
    """glass you look through: every material lets the light through"""
    k = tuple(m.material.name if m.material else '' for m in o.material_slots)
    if k not in _CLEAR:
        def clear(n):
            m = bpy.data.materials.get(n); b = m and m.node_tree and next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
            return bool(b) and ((not b.inputs['Alpha'].is_linked and b.inputs['Alpha'].default_value < 0.5) or b.inputs['Transmission Weight'].default_value > 0.5)
        _CLEAR[k] = bool(k) and all(clear(n) for n in k)
    return _CLEAR[k]

def _shown(sc):
    """what stands in the scene now. People are left to their joints: a scene ray cast would build a search tree of every
    dressed body in every frame. The sets keep theirs."""
    return [q for q in sc.objects if q.type == 'MESH' and not q.hide_render and q.visible_camera and q.matrix_world.translation.z > -20
            and not any(m.type == 'ARMATURE' for m in q.modifiers) and abs(q.matrix_world.determinant()) > 1e-15 and len(q.data.polygons)]

class _Solid:
    """rays against everything but glass: first which boxes a ray meets (all at once), then the meshes in those, near to far"""
    def __init__(s, obs):
        s.obs = [q for q in obs if not _pane(q)]; s.inv = np.array([q.matrix_world.inverted() for q in s.obs]).reshape(-1, 4, 4)
        bb = np.array([[c[:] for c in q.bound_box] for q in s.obs]).reshape(-1, 8, 3); s.lo, s.hi = bb.min(1) - 1e-4, bb.max(1) + 1e-4
        s.dg = bpy.context.evaluated_depsgraph_get()
    def cast(s, o, D, far=None, skip=None):
        """per ray (o + d * t): (t, name, local point) of the first thing hit, or None. far: stop there (any hit will do); skip: this one doesn't count"""
        ol = np.einsum('nij,j->ni', s.inv[:, :3, :3], np.array(o)) + s.inv[:, :3, 3]; dl = np.einsum('nij,rj->nri', s.inv[:, :3, :3], np.array([d[:] for d in D]))
        dl = np.where(np.abs(dl) < 1e-9, 1e-9, dl); a = (s.lo[:, None] - ol[:, None]) / dl; b = (s.hi[:, None] - ol[:, None]) / dl
        t0 = np.maximum(np.minimum(a, b).max(2), 0.0); t1 = np.maximum(a, b).min(2); out = []
        for r in range(len(D)):
            best, own = far or 1e9, None
            for n in sorted(np.nonzero(t0[:, r] <= t1[:, r])[0], key=lambda n: t0[n, r]):
                if t0[n, r] >= best or (far and own): break
                q = s.obs[n]
                if q.name == skip: continue
                v = Vector(dl[n, r]); ln = v.length; ok, loc, _n, _i = q.ray_cast(Vector(ol[n]), v / ln, depsgraph=s.dg)
                if ok:
                    t = (loc - Vector(ol[n])).length / ln
                    if t < best: best, own = t, (t, q.name, loc.copy())
            out.append(own)
        return out

_PTS = {}
def _points(me):
    """some points of a mesh: up to 40 corners, and points along its 24 longest edges (a lamp post has corners at its ends only)"""
    if me.name not in _PTS:
        v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); P = [v[::max(1, len(v) // 40)]]
        if len(me.edges):
            e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
            e = e[np.argsort(-np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1), kind='stable')[:24]]; P += [v[e[:, 0]] * (1 - k) + v[e[:, 1]] * k for k in (0.1, 0.3, 0.5, 0.7, 0.9)]
        _PTS[me.name] = np.concatenate(P)
    return _PTS[me.name]

def _at(sc, mw, P, W, H):
    """world points in the picture of a camera that stands at mw: x, y (px), distance"""
    fr = [c / -c.z for c in sc.camera.data.view_frame(scene=sc)]; m = np.array(mw.normalized().inverted()); q = P @ m[:3, :3].T + m[:3, 3]; z = -q[:, 2]; zz = np.maximum(z, 1e-3)
    return (q[:, 0] / zz - fr[2].x) / (fr[1].x - fr[2].x) * W, (q[:, 1] / zz - fr[1].y) / (fr[0].y - fr[1].y) * H, z

def _loose(sc, cam, mw0, M0, W, H, least):
    """the fastest point in the picture of anything that moves by itself, if that is more than least. Hidden things don't count"""
    obs = [q for q in _shown(sc) if q.name in M0]; L = []; loose = [q for q in obs if not q.name.startswith(PLAIN)]; mw = cam.matrix_world; best, LOOSE[0] = 0.0, ''
    for q in loose:
        a, b = M0[q.name], q.matrix_world; s0, s1 = abs(a.determinant()), abs(b.determinant())
        if abs(s0 - s1) > 0.05 * s1 or max(abs(a[i][j] - b[i][j]) for i in range(3) for j in range(4)) < 1e-6 or (a.translation - b.translation).length > JUMP: continue      # (one that grows, a slice that pops on, does not move)
        c = np.array([x[:] for x in q.bound_box]); A, B = np.array(a), np.array(b)
        x0, y0, z0 = _at(sc, mw0, c @ A[:3, :3].T + A[:3, 3], W, H); x1, y1, z1 = _at(sc, mw, c @ B[:3, :3].T + B[:3, 3], W, H)
        if z1.max() < 0.02: continue
        if min(z0.min(), z1.min()) > 0.02:
            if x1.max() < 0 or x1.min() > W or y1.max() < 0 or y1.min() > H or max(np.ptp(x1), np.ptp(y1)) < SMALL: continue
            d = float(np.hypot(x1 - x0, y1 - y0).max())
        else: d = 1e9
        if d > least: L.append((d, q, A, B))
    if not L: return 0.0
    L.sort(key=lambda x: -x[0]); S = None; eye = mw.translation
    for d, q, A, B in L:
        if d <= max(best, least): break
        P = _points(q.data); w = P @ B[:3, :3].T + B[:3, 3]; x0, y0, z0 = _at(sc, mw0, P @ A[:3, :3].T + A[:3, 3], W, H); x1, y1, z1 = _at(sc, mw, w, W, H)
        k = [i for i in np.nonzero((z0 > 0.05) & (z1 > 0.05) & (((x1 > 0) & (x1 < W) & (y1 > 0) & (y1 < H)) | ((x0 > 0) & (x0 < W) & (y0 > 0) & (y0 < H))))[0]]      # in the picture at the start or at the end (a slip that leaves it)
        k = sorted(((math.hypot(x1[i] - x0[i], y1[i] - y0[i]) * PX / _soft(cam, W, H, z1[i]), i) for i in k), reverse=True); k = [v for v in k if v[0] > max(best, least)]
        if not k: continue
        if S is None: S = _Solid(obs)
        for (v, i), hit in zip(k, S.cast(eye, [Vector(w[i]) - eye for _v, i in k], far=0.985, skip=q.name)):
            if hit is None: best, LOOSE[0] = v, q.name; break
    return best
LOOSE = ['']

def before(sc):
    """at the start of the shutter: what each ray hits, where every joint is"""
    cam = sc.camera; W, H = _size(sc); mw = cam.matrix_world.copy()
    fr = [mw @ c for c in cam.data.view_frame(scene=sc)]      # right top, right bottom, left bottom, left top
    o = mw.translation; uv = [((i + 0.5) / NX, (j + 0.5) / NY) for i in range(NX) for j in range(NY)]
    D = [(fr[2].lerp(fr[1], u).lerp(fr[3].lerp(fr[0], u), v) - o).normalized() for u, v in uv]
    obs = _shown(sc); rays = [(o + d * (h[0] if h else 60.0), h and h[1:], (u[0] * W, u[1] * H)) for d, u, h in zip(D, uv, _Solid(obs).cast(o, D))]
    return rays, _joints(sc, cam, W, H), mw, {q.name: q.matrix_world.copy() for q in obs}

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
    cam = sc.camera; W, H = _size(sc); rays, j0, mw0, M0 = was; ds = []
    for p, l, x0 in rays:
        if l is not None:
            ob = bpy.data.objects.get(l[0])
            if ob is not None:
                if abs(ob.matrix_world.determinant()) < 1e-9 or ob.matrix_world.translation.z < -20: continue      # put away inside the shutter (a phone screen swaps): not a movement
                if (ob.matrix_world.translation - M0[l[0]].translation).length > JUMP: continue
                p = ob.matrix_world @ l[1]
        v = _px(sc, cam, p, W, H)
        if v[2] <= 0.001: ds.append(4.0 * W); continue
        ds.append(math.hypot(v[0] - x0[0], v[1] - x0[1]) * PX / _soft(cam, W, H, v[2]))
    ds.sort(); d = ds[int(0.97 * (len(ds) - 1))] if ds else 0.0
    j1 = _joints(sc, cam, W, H); who = {}
    for k, v in j0.items():
        if k in j1: who.setdefault(k[0], []).append(math.hypot(j1[k][0] - v[0], j1[k][1] - v[1]) * PX / _soft(cam, W, H, v[2]))
    pe = {n: sorted(q)[int(0.9 * (len(q) - 1))] for n, q in who.items() if len(q) >= 4}
    pe = max(pe.values(), default=0.0); LAST[:] = [d, pe, _loose(sc, cam, mw0, M0, W, H, max(d, pe))]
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
    exec(compile(s, p, 'exec'), m.__dict__); print('SUBS on: rays and joints count for the motion blur, also behind glass', flush=True)
