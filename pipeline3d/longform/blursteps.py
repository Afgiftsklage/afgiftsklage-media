"""blursteps.py: how far things move on screen inside one frame, so seqmb renders enough steps for its motion blur.

seqmb averages N renders spread over the shutter. N comes from the largest movement, in pixels. Until 25 Dec 2026 lkit only
looked at three points of every object's box and dropped the fastest 2 %. Four things slipped through and came out as two
copies of an edge instead of a smear: a surface that fills the picture (its corners are outside: a dive into a phone or a
sheet), people (their arms don't show in the boxes), one small prop that moves alone in a still set, and the last of a train
at the edge of the picture. Eight videos carried their own repair (subs.py, five versions). This is the best of the five:
  rays     a grid of rays from the lens: what each one hits and how far that point moves (Danish long video; glass is looked through)
  joints   every person's joints in the picture, 90th percentile per person (Danish long video)
  own      every object that moves by itself, its fastest box corner, no list of names (Reel 25, Kortet i skuffen)
A movement in a part that is out of focus counts less: the blur of the lens hides the steps.
Use: a = start(sc) at the start of the shutter, (px, who) = moved(sc, a) at its end. Costs 0.1 to 0.3 s a frame.
It only ever adds steps to lkit's old count, so a calm frame keeps its number. LKIT_SUBS=0 switches it off (the log says so).
Test: test/blurplan_test.py. Not seen: a phone screen that swaps inside the shutter (no movement; see SEQMB_ONCE)."""
import bpy, math
import numpy as np
from mathutils import Vector

GRID = 24, 14       # rays along the longer and the shorter side of the picture
PX = 2.5            # copies of a sharp edge may sit this far apart (px, as lkit's SEQMB_PX)
SOFT = 0.35         # in a part out of focus: this share of its blur circle
SMALL = 10.0        # an object smaller than this on screen (px) shows no copies
JUMP = 0.5          # metres inside one shutter: put there, not moved there (the same limit as bake.Replay.movers)

class View:
    """the camera at one moment: world points -> picture (px) and distance"""
    def __init__(s, sc):
        k = sc.render.resolution_percentage / 100.0; s.W, s.H = sc.render.resolution_x * k, sc.render.resolution_y * k
        s.cam = sc.camera; s.mw = s.cam.matrix_world.normalized(); s.inv = np.array(s.mw.inverted())
        fr = [c / -c.z for c in s.cam.data.view_frame(scene=sc)]        # right top, right bottom, left bottom, left top, at 1 m
        s.x0, s.x1, s.y0, s.y1 = fr[2].x, fr[1].x, fr[1].y, fr[0].y; s.frame = fr
    def px(s, p):
        q = p @ s.inv[:3, :3].T + s.inv[:3, 3]; z = -q[..., 2]; zz = np.where(z > 1e-3, z, 1e-3)
        return (q[..., 0] / zz - s.x0) / (s.x1 - s.x0) * s.W, (q[..., 1] / zz - s.y0) / (s.y1 - s.y0) * s.H, z
    def inside(s, x, y): return (x > -0.02 * s.W) & (x < 1.02 * s.W) & (y > -0.02 * s.H) & (y < 1.02 * s.H)
    def sharp(s, z):
        """1 where the picture is sharp at this distance, less where the lens blurs the steps away"""
        d = s.cam.data; q = d.dof; z = np.maximum(z, 0.02)
        if not q.use_dof: return np.ones(np.shape(z))
        at = q.focus_distance
        if q.focus_object: at = -(s.mw.inverted() @ q.focus_object.matrix_world.translation).z
        f = d.lens / 1000.0; at = max(at, f * 1.5)
        c = f * f / (max(0.1, q.aperture_fstop) * (at - f)) * np.abs(z - at) / z        # blur circle on the sensor (m)
        return PX / np.maximum(PX, SOFT * c / (d.sensor_width / 1000.0) * max(s.W, s.H))

_GLASS = {}
def _glass(o):
    """a pane you look through: every material lets the light through"""
    k = tuple(m.material.name if m.material else '' for m in o.material_slots)
    if k not in _GLASS:
        def clear(n):
            m = bpy.data.materials.get(n); b = m and m.node_tree and next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
            return bool(b) and ((not b.inputs['Alpha'].is_linked and b.inputs['Alpha'].default_value < 0.5) or b.inputs['Transmission Weight'].default_value > 0.5)
        _GLASS[k] = bool(k) and all(clear(n) for n in k)
    return _GLASS[k]

def _shown(sc):
    """the sets and props in the scene now (people are left to their joints: casting rays on dressed bodies is slow)"""
    return [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and o.visible_camera and o.matrix_world.translation.z > -20
            and abs(o.matrix_world.determinant()) > 1e-15 and len(o.data.polygons) and not any(m.type == 'ARMATURE' for m in o.modifiers)]

def _boxes(obs): return np.array([[c[:] for c in o.bound_box] for o in obs]).reshape(-1, 8, 3)

def _joints(sc, v):
    out = {}
    for a in bpy.data.objects:
        if a.type != 'ARMATURE' or a.hide_render or a.matrix_world.translation.z < -20 or sc.objects.get(a.name) is None or len(a.pose.bones) < 4: continue
        x, y, z = v.px(np.array([(a.matrix_world @ b.head)[:] for b in a.pose.bones])); out[a.name] = (x, y, z, (z > 0.05) & v.inside(x, y))
    return out

def start(sc):
    """at the start of the shutter: what each ray hits, where every joint and every object is"""
    v = View(sc); fr = v.frame; o = v.mw.translation; nx, ny = GRID if v.W >= v.H else GRID[::-1]; near = v.cam.data.clip_start
    uv = [((i + 0.5) / nx, (j + 0.5) / ny) for i in range(nx) for j in range(ny)]
    D = [(v.mw.to_3x3() @ fr[2].lerp(fr[1], a).lerp(fr[3].lerp(fr[0], a), b)).normalized() for a, b in uv]
    obs = _shown(sc); M = {q.name: np.array(q.matrix_world) for q in obs}; P, own = [o + d * 60.0 for d in D], [None] * len(D)
    solid = [q for q in obs if not _glass(q)]
    if solid:       # first which boxes a ray meets (all at once), then the meshes in those, near to far
        dg = bpy.context.evaluated_depsgraph_get(); bb = _boxes(solid); lo, hi = bb.min(1) - 1e-4, bb.max(1) + 1e-4
        inv = np.array([q.matrix_world.inverted() for q in solid])
        ol = np.einsum('nij,j->ni', inv[:, :3, :3], np.array(o)) + inv[:, :3, 3]; dl = np.einsum('nij,rj->nri', inv[:, :3, :3], np.array([d[:] for d in D]))
        ds = np.where(np.abs(dl) < 1e-9, 1e-9, dl); a = (lo[:, None] - ol[:, None]) / ds; b = (hi[:, None] - ol[:, None]) / ds
        t0 = np.maximum(np.minimum(a, b).max(2), near); t1 = np.maximum(a, b).min(2)
        for r, d in enumerate(D):
            best = 1e9
            for n in sorted(np.nonzero(t0[:, r] <= t1[:, r])[0], key=lambda n: t0[n, r]):
                if t0[n, r] >= best: break
                w = Vector(dl[n, r]); ln = w.length; s0 = Vector(ol[n]) + w * near
                ok, loc, _n, _i = solid[n].ray_cast(s0, w / ln, depsgraph=dg)
                if ok and near + (loc - s0).length / ln < best: best = near + (loc - s0).length / ln; P[r] = o + d * best; own[r] = (solid[n].name, loc.copy())
    return v, P, own, uv, M, _joints(sc, v)

def moved(sc, was):
    """at the end of the shutter: (the largest movement that counts, in px of a sharp edge; what made it)"""
    v0, P, own, uv, M0, j0 = was; v = View(sc); pts, at0 = [], []; got = [(0.0, 'nothing moves')]
    for p, w, (a, b) in zip(P, own, uv):
        if w:
            q = bpy.data.objects.get(w[0])
            if q is None or q.hide_render or abs(q.matrix_world.determinant()) < 1e-9 or q.matrix_world.translation.z < -20: continue      # put away inside the shutter (a phone screen swaps): not a movement
            p = q.matrix_world @ w[1]
        pts.append(p[:]); at0.append((a * v.W, b * v.H))
    if pts:
        x, y, z = v.px(np.array(pts)); at0 = np.array(at0)
        d = np.where(z > 1e-3, np.hypot(x - at0[:, 0], y - at0[:, 1]) * v.sharp(z), 4.0 * v.W); k = np.argsort(d)[int(0.97 * (len(d) - 1))]
        got.append((float(d[k]), 'the picture itself'))
    j1 = _joints(sc, v)
    for n, (x0, y0, z0, in0) in j0.items():
        if n not in j1 or len(j1[n][0]) != len(x0): continue
        x, y, z, in1 = j1[n]; k = in0 & in1
        if k.sum() >= 4: d = np.sort(np.hypot(x - x0, y - y0)[k] * v.sharp(z[k])); got.append((float(d[int(0.9 * (len(d) - 1))]), n + ' (person)'))
    obs = [q for q in _shown(sc) if q.name in M0]
    if obs:
        A = np.array([M0[q.name] for q in obs]); B = np.array([q.matrix_world for q in obs]); size = np.abs(np.linalg.det(B[:, :3, :3])); was_ = np.abs(np.linalg.det(A[:, :3, :3]))
        k = np.nonzero((np.abs(B - A).max((1, 2)) > 1e-6) & (np.abs(size - was_) <= 0.05 * size) & (np.linalg.norm(B[:, :3, 3] - A[:, :3, 3], axis=1) < JUMP))[0]
        if len(k):      # (one that grows or shrinks, a slice that pops on, is no movement either)
            c = _boxes([obs[i] for i in k]); at = lambda M: np.einsum('nij,ncj->nci', M[k][:, :3, :3], c) + M[k][:, None, :3, 3]
            ax, ay, az = v0.px(at(A)); bx, by, bz = v.px(at(B)); ok = (az > 0.02) & (bz > 0.02) & (v0.inside(ax, ay) | v.inside(bx, by))
            ok &= (np.maximum(np.ptp(ax, 1), np.ptp(ay, 1)) > SMALL)[:, None]
            m = np.where(ok, np.hypot(bx - ax, by - ay) * v.sharp((az + bz) / 2), 0.0).max(1); i = int(m.argmax()); got.append((float(m[i]), obs[k[i]].name))
    return max(got)
