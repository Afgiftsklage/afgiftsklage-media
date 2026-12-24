"""subs.py: how many sub-renders a motion-blurred frame needs (24 Dec 2026).
lkit's seqmb averages N renders spread over the shutter and picks N from how far things move on screen, but it looks at three
points of every object's box and drops the fastest 2 %. In this Reel that misses the one thing people look at: the card is a
single object among hundreds of still ones, and a card close to the lens has its corners outside the picture. Too few renders
show as double edges (first seen in the Danish long video, whose subs.py this one follows; the people part is not needed here).
This file measures what the picture shows, from the start to the end of the shutter:
- a grid of rays from the lens: what each ray hits and how far that point moves on screen (camera moves, large surfaces);
- every object that moves by itself (the card, drawer, calendar pages, bus doors, bin lid): its fastest box corner in view.
A movement in a part that is out of focus counts less, because the blur of the lens hides the steps.
load() gives shots.py the kit's lkit with this measure added; no file of the kit is changed. SKUFFE_SUBS=0 = as before."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector

NX, NY = 14, 24     # the picture is 9:16
PX = 2.5            # copies of a sharp edge may sit this far apart (px, as in lkit)
SOFT = 0.35         # in a part out of focus: this share of its blur circle
SMALL = 10.0        # an object smaller than this on screen (px) shows no copies
LAST = [0.0, 0.0, '']
BOX = {}

class View:
    """the camera at one moment: world points -> picture (px) and distance"""
    def __init__(s, sc):
        k = sc.render.resolution_percentage / 100.0; s.W, s.H = sc.render.resolution_x * k, sc.render.resolution_y * k
        s.cam = sc.camera; s.inv = np.array(s.cam.matrix_world.normalized().inverted())
        fr = [c / -c.z for c in s.cam.data.view_frame(scene=sc)]                   # right top, right bottom, left bottom, left top, at 1 m
        s.x0, s.x1, s.y0, s.y1 = fr[2].x, fr[1].x, fr[1].y, fr[0].y; s.frame = fr
    def px(s, p):
        q = p @ s.inv[:3, :3].T + s.inv[:3, 3]; z = -q[..., 2]; zz = np.where(z > 1e-3, z, 1e-3)
        return (q[..., 0] / zz - s.x0) / (s.x1 - s.x0) * s.W, (q[..., 1] / zz - s.y0) / (s.y1 - s.y0) * s.H, z
    def soft(s, z):
        """how far apart copies may sit at this distance: PX when sharp, more when out of focus"""
        d = s.cam.data; q = d.dof; z = np.maximum(z, 0.02)
        if not q.use_dof: return np.full(np.shape(z), PX)
        at = q.focus_distance
        if q.focus_object: at = -(s.cam.matrix_world.normalized().inverted() @ q.focus_object.matrix_world.translation).z
        f = d.lens / 1000.0; at = max(at, f * 1.5)
        c = f * f / (max(0.1, q.aperture_fstop) * (at - f)) * np.abs(z - at) / z     # blur circle on the sensor (m)
        return np.maximum(PX, SOFT * c / (d.sensor_width / 1000.0) * max(s.W, s.H))

def _shown(sc):
    return [q for q in sc.objects if q.type == 'MESH' and not q.hide_render and q.visible_camera and q.matrix_world.translation.z > -20
            and abs(q.matrix_world.determinant()) > 1e-15 and len(q.data.polygons)]

def _boxes(obs):
    for q in obs:
        if q.name not in BOX: BOX[q.name] = [c[:] for c in q.bound_box]
    return np.array([BOX[q.name] for q in obs])

def before(sc):
    """at the start of the shutter: what each ray hits, and where every object is"""
    v = View(sc); dg = bpy.context.evaluated_depsgraph_get(); mw = v.cam.matrix_world.normalized(); o = mw.translation; fr = v.frame
    uv = [((i + 0.5) / NX, (j + 0.5) / NY) for i in range(NX) for j in range(NY)]
    D = [(mw.to_3x3() @ fr[2].lerp(fr[1], a).lerp(fr[3].lerp(fr[0], a), b)).normalized() for a, b in uv]
    obs = _shown(sc); M = np.array([q.matrix_world for q in obs]); bb = _boxes(obs)
    # first which boxes a ray meets (all at once), then the meshes in those, near to far
    inv = np.array([q.matrix_world.inverted() for q in obs]); lo, hi = bb.min(1) - 1e-4, bb.max(1) + 1e-4; d3 = np.array([d[:] for d in D])
    ol = np.einsum('nij,j->ni', inv[:, :3, :3], np.array(o)) + inv[:, :3, 3]; dl = np.einsum('nij,rj->nri', inv[:, :3, :3], d3)
    ds = np.where(np.abs(dl) < 1e-9, 1e-9, dl); a = (lo[:, None] - ol[:, None]) / ds; b = (hi[:, None] - ol[:, None]) / ds
    t0 = np.maximum(np.minimum(a, b).max(2), 0.0); t1 = np.maximum(a, b).min(2); rays = []
    for r, d in enumerate(D):
        best, own = 1e9, None
        for n in sorted(np.nonzero(t0[:, r] <= t1[:, r])[0], key=lambda n: t0[n, r]):
            if t0[n, r] >= best: break
            w = Vector(dl[n, r]); ln = w.length; ok, loc, _n, _i = obs[n].ray_cast(Vector(ol[n]), w / ln, depsgraph=dg)
            if ok and (loc - Vector(ol[n])).length / ln < best: best, own = (loc - Vector(ol[n])).length / ln, (obs[n].name, loc.copy())
        rays.append((o + d * (best if own else 60.0), own))
    return v, rays, uv, {q.name: M[n] for n, q in enumerate(obs)}

def after(sc, was):
    """at the end of the shutter: the movement that counts, in px of a sharp edge"""
    v0, rays, uv, M0 = was; v = View(sc); P, A = [], []
    for (p, own), (a, b) in zip(rays, uv):
        if own:
            ob = bpy.data.objects.get(own[0])
            if ob is None or abs(ob.matrix_world.determinant()) < 1e-15 or ob.matrix_world.translation.z < -20: continue    # put away inside the shutter
            p = ob.matrix_world @ own[1]
        P.append(p[:]); A.append((a * v.W, b * v.H))
    x, y, z = v.px(np.array(P)); A = np.array(A); d = np.where(z > 1e-3, np.hypot(x - A[:, 0], y - A[:, 1]) * PX / v.soft(z), 4.0 * v.W)
    ray = float(np.sort(d)[int(0.97 * (len(d) - 1))]); own, who = 0.0, ''
    obs = [q for q in _shown(sc) if q.name in M0]; M1 = np.array([q.matrix_world for q in obs]); Ms = np.array([M0[q.name] for q in obs])
    k = np.nonzero(np.abs(M1 - Ms).max((1, 2)) > 1e-6)[0]
    if len(k):
        c = _boxes([obs[i] for i in k]); at = lambda M: np.einsum('nij,ncj->nci', M[k][:, :3, :3], c) + M[k][:, None, :3, 3]
        ax, ay, az = v0.px(at(Ms)); bx, by, bz = v.px(at(M1)); inn = lambda x_, y_: (x_ > -0.02 * v.W) & (x_ < 1.02 * v.W) & (y_ > -0.02 * v.H) & (y_ < 1.02 * v.H)
        ok = (az > 0.02) & (bz > 0.02) & (inn(ax, ay) | inn(bx, by)); big = np.maximum(np.ptp(ax, 1), np.ptp(ay, 1)) > SMALL
        m = np.where(ok & big[:, None], np.hypot(bx - ax, by - ay) * PX / v.soft((az + bz) / 2), 0.0).max(1)
        own, who = float(m.max()), obs[k[int(m.argmax())]].name
    LAST[:] = [ray, own, who]
    if os.environ.get('SEQMB_PLAN'): print('SUBS', CUR(), sc.frame_current, 'rays %.1f own %.1f %s' % (ray, own, who), flush=True)
    return max(ray, own)

def CUR(): return sys.modules['lkit'].CUR['id']

def load():
    """the kit's lkit, its need_sub also asking this file"""
    if os.environ.get('SKUFFE_SUBS', '1') == '0' or 'lkit' in sys.modules: return
    p = next(os.path.join(d, 'lkit.py') for d in sys.path if os.path.exists(os.path.join(d, 'lkit.py')))
    s = open(p, encoding='utf-8').read()
    for a, b in (
        ('p0 = screen_pts(); m0 = sc.camera.matrix_world.copy()', 'p0 = screen_pts(); m0 = sc.camera.matrix_world.copy(); b_ = _subs.before(sc)'),
        ('p1 = screen_pts(); m1 = sc.camera.matrix_world.copy()', 'p1 = screen_pts(); m1 = sc.camera.matrix_world.copy(); d_ = _subs.after(sc, b_)'),
        ('if not ds: return SUB, 0.0', 'if not ds: ds = [0.0]'),
        ('d = ds[int(0.98 * (len(ds) - 1))] ', 'd = max(d_, ds[int(0.98 * (len(ds) - 1))]) ')):
        if s.count(a) != 1: raise RuntimeError("subs.py: the kit's lkit changed, not found once: " + a)
        s = s.replace(a, b)
    import types
    m = types.ModuleType('lkit'); m.__file__ = p; m._subs = sys.modules[__name__]; sys.modules['lkit'] = m
    exec(compile(s, p, 'exec'), m.__dict__); print('SUBS on: rays and moving objects count for the motion blur', flush=True)
