import sys, bpy, math
LK = sys.argv[sys.argv.index('--')+1]; TEX = sys.argv[sys.argv.index('--')+2]
sys.argv = ['x', '--', 'list']
sys.path.insert(0, LK + '/pipeline3d/longform'); sys.path.insert(0, LK + '/pipeline3d/blender')
import lkit, kit
from mathutils.bvhtree import BVHTree
kit.make_materials(); lkit.TEXDIR[0] = TEX
P = lkit.figure('t', kit.M['you'], scarf=True, phone=True)
def bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    t = BVHTree.FromPolygons([mw @ x.co for x in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear(); return t
phb = [o for o in bpy.data.objects if o.name.startswith('ph_body')][0]
hand = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('t_') and any(k in o.name for k in ('_fore', '_arm', '_hand', '_fng', '_thb'))]
body = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(('pw_head', 'pw_body')) or (o.data.materials and o.data.materials[0].name == 'scarf'))]
bad = 0; n = 0
poses = [(r / 4, l / 4, False) for r in range(-2, 5) for l in range(5)] + [(0, 0, True)]
for reach, lift, ear in poses:
    lkit.pose_arm(P, reach=reach, lift=lift, ear=ear); bpy.context.view_layer.update()
    B = bvh(phb); hits = [o.name for o in hand + body if B.overlap(bvh(o))]
    # gap: is the hand still touching the phone (not floating)? nearest distance palm surface -> phone
    n += 1
    if hits: bad += 1; print('HIT reach=%.2f lift=%.2f ear=%s %s' % (reach, lift, ear, hits))
print('RESULT %d of %d poses with something through the phone' % (bad, n))
