# pipeline3d/blender/test/metro_train_check.py: measures that the new metro (metrotrain.py, metrox=1) keeps what the
# scenes rely on from the kit's train and carriage. No render. Builds both in one file and compares:
#   train: T['doors'] (count, order, x), leaf places at door 0 / 0.5 / 1 under metro.pose_train and lkit's formula,
#          the clear doorway, the floor height in the doorway, nothing solid in the walk-in space behind an open door
#   carriage: keys root/shake/tdash, floor and seat-top heights, the seat line, the three poles, the overhead rail,
#          free space where people sit and stand, the tunnel lights' line
#   /home/user/tools/bl.sh pipeline3d/blender/test/metro_train_check.py
# Prints one line per check and exits 1 if any fails.
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import bpy
import kit
from kit import *
from mathutils.bvhtree import BVHTree
import metro
FAIL = []
def ok(name, cond, info=''):
    print('CHECK %-52s %s  %s' % (name, 'ok  ' if cond else 'FAIL', info))
    if not cond: FAIL.append(name)
def kids(o):
    out = []
    for c in o.children: out.append(c); out += kids(c)
    return out
def world_tris(root, skip=()):
    """[(object name, [3 world points])] of every rendered mesh under root"""
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in kids(root):
        if o.type != 'MESH' or o.hide_render or any(s in o.name for s in skip): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); mw = o.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        for t in me.loop_triangles: out.append((o.name, [vs[i] for i in t.vertices]))
        e.to_mesh_clear()
    return out
def in_box(tris, lo, hi):
    """names of objects with a triangle that reaches into the box (vertex inside, or the triangle's box overlaps and its plane cuts it: coarse but safe)"""
    lo, hi = Vector(lo), Vector(hi); hit = {}
    for nm, t in tris:
        a = Vector((min(p.x for p in t), min(p.y for p in t), min(p.z for p in t))); b = Vector((max(p.x for p in t), max(p.y for p in t), max(p.z for p in t)))
        if a.x > hi.x or b.x < lo.x or a.y > hi.y or b.y < lo.y or a.z > hi.z or b.z < lo.z: continue
        n = (t[1] - t[0]).cross(t[2] - t[0])
        if n.length < 1e-12: continue
        ds = [n.dot(Vector((x, y, z)) - t[0]) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        if min(ds) > 0 or max(ds) < 0: continue
        hit[nm] = hit.get(nm, 0) + 1
    return hit
def bvh_of(tris):
    vs = []; fs = []
    for nm, t in tris:
        n = len(vs); vs += t; fs.append((n, n + 1, n + 2))
    return BVHTree.FromPolygons(vs, fs)
def bbox(o):
    bpy.context.view_layer.update(); ps = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(p[i] for p in ps) for i in range(3)], [max(p[i] for p in ps) for i in range(3)]

build_base(False)
SO = Vector((0, 400, 0)); metro.SO = SO.copy(); metro.build_station()
kit.K['metrox'] = 0; T0 = metro.build_train('T0', cars=2); C0 = metro.build_carriage(Vector((0, 260, 0)))
kit.K['metrox'] = 1; T1 = metro.build_train('T1', cars=2); C1 = metro.build_carriage(Vector((0, 230, 0)))
ok('hand-over happened', T1.get('metrox') == 1 and 'mats' in C1)
kit.K['metrox'] = 1; TR = metro.build_train('RTrain', cars=2)
ok('RTrain stays the kit train', not TR.get('metrox'))
for o in [TR['root']] + kids(TR['root']): bpy.data.objects.remove(o, do_unlink=True)

# ---- train
ok('doors: same count', len(T0['doors']) == len(T1['doors']), '%d / %d' % (len(T0['doors']), len(T1['doors'])))
ok('doors: same x, same order', all(abs(a[2] - b[2]) < 1e-6 for a, b in zip(T0['doors'], T1['doors'])), str([round(d[2], 2) for d in T1['doors']]))
ok('root at metro.SO', (T1['root'].location - T0['root'].location).length < 1e-6)
for d in (0.0, 0.5, 1.0):
    metro.pose_train(T0, 3.0, d); metro.pose_train(T1, 3.0, d); bpy.context.view_layer.update()
    e = max(max(abs(a[0].location.x - b[0].location.x), abs(a[1].location.x - b[1].location.x)) for a, b in zip(T0['doors'], T1['doors']))
    ok('leaves at the kit places, door=%.1f' % d, e < 1e-6 and (T1['root'].location - T0['root'].location).length < 1e-6, 'max dx %.6f' % e)
metro.pose_train(T0, 0.0, 1.0); metro.pose_train(T1, 0.0, 1.0); bpy.context.view_layer.update()
for i, ((l0, r0, x0), (l1, r1, x1)) in enumerate(zip(T0['doors'], T1['doors'])):
    c0 = bbox(r0)[0][0] - bbox(l0)[1][0]; c1 = bbox(r1)[0][0] - bbox(l1)[1][0]
    ok('door %d: clear opening when open' % i, c1 >= c0 - 1e-4, 'kit %.3f m, new %.3f m' % (c0, c1))
    ok('door %d: opening centred on the door x' % i, abs((bbox(r1)[0][0] + bbox(l1)[1][0]) / 2 - (SO.x + x1)) < 1e-3)
metro.pose_train(T1, 0.0, 0.0); bpy.context.view_layer.update()
for i, (l1, r1, x1) in enumerate(T1['doors'][:2]):
    g = bbox(r1)[0][0] - bbox(l1)[1][0]
    ok('door %d: no gap between shut leaves' % i, g <= 0.002, '%.4f m' % g)
metro.pose_train(T1, 0.0, 1.0); bpy.context.view_layer.update()
tr = world_tris(T1['root']); bv = bvh_of(tr)
solid = [t for t in tr if 'floor' not in t[0] and 'step' not in t[0]]
for i, (l1, r1, x1) in enumerate(T1['doors']):
    wx = SO.x + x1
    for yy in (-1.45, -1.30, -1.0, -0.5):
        loc, nrm, idx, dist = bv.ray_cast(Vector((wx, SO.y + yy, 1.0)), Vector((0, 0, -1)))
        ok('door %d: floor under y=%.2f' % (i, yy), loc is not None and abs(loc.z - 0.05) < 0.006, 'z %.3f (%s)' % (loc.z if loc else -9, tr[idx][0] if loc else '-'))
    h = in_box(solid, (wx - 0.60, SO.y - 1.55, 0.07), (wx + 0.60, SO.y - 0.05, 1.98))
    ok('door %d: walk-in space clear (1.2 x 1.5 x 1.9 m)' % i, not h, str(h))
    h = in_box(solid, (wx - 0.62, SO.y - 1.56, 0.0), (wx + 0.62, SO.y - 1.50, 0.04))
    ok('door %d: nothing over the platform edge' % i, not h, str(h))
lo = [min(p[i] for nm, t in tr for p in t) for i in range(3)]; hi = [max(p[i] for nm, t in tr for p in t) for i in range(3)]
ok('train stays off the platform (y > PLAT_Y)', lo[1] - SO.y > metro.PLAT_Y, 'min y %.3f' % (lo[1] - SO.y))
ok('train clears the far platform (y < 1.7)', hi[1] - SO.y < 1.7, 'max y %.3f' % (hi[1] - SO.y))
ok('train under the hall lights (z < 4.5)', hi[2] < 4.5, 'top %.2f' % hi[2])
ok('wheels on the rail head (-0.97)', abs(min(p.z for nm, t in tr if 'bogie' in nm for p in t) - (-0.97 - 0.028)) < 0.01, 'lowest bogie z %.3f' % min(p.z for nm, t in tr if 'bogie' in nm for p in t))
print('INFO train box x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  tris %d (kit %d)' % (lo[0] - SO.x, hi[0] - SO.x, lo[1] - SO.y, hi[1] - SO.y, lo[2], hi[2], len(tr), len(world_tris(T0['root']))))
print('INFO lights: kit', sorted((o.name, o.data.type, o.data.energy) for o in kids(T0['root']) if o.type == 'LIGHT'), '| new', sorted((o.name, o.data.type, o.data.energy, o.data.use_shadow) for o in kids(T1['root']) if o.type == 'LIGHT'))

# ---- carriage
for k in ('root', 'shake', 'tdash'): ok('carriage key ' + k, k in C1)
ok('carriage: shake hangs on root at 0', C1['shake'].parent == C1['root'] and C1['shake'].location.length < 1e-9)
ok('carriage: 8 tunnel lights on root at y 2.6, z 1.6', len(C1['tdash']) == 8 and all(o.parent == C1['root'] and abs(o.location.y - 2.6) < 1e-6 and abs(o.location.z - 1.6) < 1e-6 for o in C1['tdash']))
I0, I1 = C0['root'].location.copy(), C1['root'].location.copy()
t0 = world_tris(C0['root'], skip=('ca_tunnel',)); t1 = world_tris(C1['root'], skip=('mtc_tunnel',)); b0, b1 = bvh_of(t0), bvh_of(t1)
def down(bv, I, x, y, z=1.3):
    loc, n, i, d = bv.ray_cast(I + Vector((x, y, z)), Vector((0, 0, -1))); return (loc.z - I.z) if loc else None
for x, y in ((0.0, -0.5), (3.0, 0.0), (-4.0, 0.3), (4.9, 0.0)):
    a, b = down(b0, I0, x, y), down(b1, I1, x, y)
    ok('carriage floor height at (%.1f, %.1f)' % (x, y), a is not None and b is not None and abs(a - b) < 1e-3, 'kit %s new %s' % (a, b))
for x in (-4.5, -3.6, -2.7, -1.2, 0.3, 1.2, 2.2, 3.6, 4.5):
    for y in (0.68, 0.85, 0.98):
        a, b = down(b0, I0, x, y), down(b1, I1, x, y)
        if a is None or b is None or abs(a - b) > 0.012: ok('seat top at (%.1f, %.2f)' % (x, y), False, 'kit %s new %s' % (a, b))
ok('seat top on the kit seat line (27 points, within 12 mm)', not any(f.startswith('seat top') for f in FAIL))
def fwd(bv, I, x, z):      # from the aisle towards the far wall: where does a sitter's back meet the seat back
    loc, n, i, d = bv.ray_cast(I + Vector((x, 0.3, z)), Vector((0, 1, 0))); return (loc.y - I.y) if loc else None
for z in (1.0, 1.15):
    a, b = fwd(b0, I0, 1.2, z), fwd(b1, I1, 1.2, z)
    ok('seat back at z=%.2f not in front of the kit one' % z, b is not None and b >= a - 0.012, 'kit y %.3f new y %.3f' % (a, b))
a, b = fwd(b0, I0, 1.2, 0.7), fwd(b1, I1, 1.2, 0.7)
ok('seat front edge not in front of the kit one', b >= a - 0.005, 'kit y %.3f new y %.3f' % (a, b))
for px in (-2.4, 0.0, 2.4):
    for z in (1.0, 1.6, 2.4):
        loc, n, i, d = b1.ray_cast(I1 + Vector((px, -0.6, z)), Vector((0, 1, 0)))
        l0 = b0.ray_cast(I0 + Vector((px, -0.6, z)), Vector((0, 1, 0)))[0]      # the kit pole's surface: a hand placed on it must still touch
        ok('pole at x=%.1f, z=%.1f' % (px, z), loc is not None and l0 is not None and abs((loc.y - I1.y) - (l0.y - I0.y)) < 0.002 and 'pole' in t1[i][0], 'hit y %.3f (kit %.3f) %s' % ((loc.y - I1.y) if loc else 9, (l0.y - I0.y) if l0 else 9, t1[i][0] if loc else '-'))
loc, n, i, d = b1.ray_cast(I1 + Vector((1.0, 0.4, 2.2)), Vector((0, 0, 1)))
ok('overhead rail at y 0.4, z 2.65', loc is not None and abs((loc.z - I1.z) - (2.65 - 0.02)) < 0.006 and 'rail' in t1[i][0], 'underside z %.3f %s' % ((loc.z - I1.z) if loc else 9, t1[i][0] if loc else '-'))
s1 = [t for t in t1 if 'floor' not in t[0]]
h = in_box(s1, I1 + Vector((-4.68, 0.62, 0.90)), I1 + Vector((4.68, 1.00, 1.95)))
ok('sitting space clear (over the seats, to 1.08 m above them)', not h, str(h))
h = in_box([t for t in s1 if 'pole' not in t[0]], I1 + Vector((-4.75, -1.10, 0.47)), I1 + Vector((4.75, 0.55, 2.35)))
ok('standing space clear (aisle, floor to 1.9 m, poles apart)', not h, str(h))
h = in_box(s1, I1 + Vector((-6.5, -4.0, 0.9)), I1 + Vector((6.5, -1.3, 2.7)))
ok('camera side open (nothing above the low near wall)', not h, str(h))
lo0 = min(p.z for nm, t in t0 if 'wallN' in nm for p in t) - I0.z; hi0 = max(p.z for nm, t in t0 if 'wallN' in nm for p in t) - I0.z
h = in_box(s1, I1 + Vector((-4.9, -1.4, hi0 + 0.03)), I1 + Vector((4.9, -1.12, 2.7)))
ok('low near wall no higher than the kit one (%.2f)' % hi0, not h, str(h))
print('INFO carriage tris new %d (kit %d); lights kit' % (len(t1), len(t0)), sorted((o.name, o.data.energy) for o in kids(C0['root']) if o.type == 'LIGHT'), '| new', sorted((o.name, o.data.energy, o.data.use_shadow) for o in kids(C1['root']) if o.type == 'LIGHT'))
print('METRO_CHECK', 'FAILED: ' + '; '.join(FAIL) if FAIL else 'all ok')
sys.exit(1 if FAIL else 0)
