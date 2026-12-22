# BVH check of the hand-held phone rig (lkit.figure + hand.py): hand, forearm, head, body vs phone over 31 poses.
# Run: blender python handtest.py -- <repo> <tex folder>   -> must print "RESULT 0 of 31"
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
handp = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('t_') and any(k in o.name for k in ('_fore', '_arm', '_hand', '_fng'))]
head = [o for o in bpy.data.objects if o.name.startswith('pw_head')]
bodyc = [o for o in bpy.data.objects if o.name.startswith('pw_body')]
print('hand objects', len(handp))
bad = 0; n = 0
poses = [(r / 4, l / 4, False) for r in range(-1, 5) for l in range(5)] + [(0, 0, True)]
for reach, lift, ear in poses:
    lkit.pose_arm(P, reach=reach, lift=lift, ear=ear); bpy.context.view_layer.update()
    B = bvh(phb); hits = [o.name for o in handp + head if B.overlap(bvh(o))]
    Hd = bvh(head[0]); hits += ['HEAD:' + o.name for o in handp if Hd.overlap(bvh(o))]
    Bd = bvh(bodyc[0]); hits += ['BODY:' + o.name for o in handp if not o.name.endswith(('_shd_arm', '_arm')) and Bd.overlap(bvh(o))]
    sh = P['shd'].location; el = P['elb'].location
    for i in range(41):
        q = sh.lerp(el, i / 40)
        if (q - sh).length < 0.1 or not (0 < q.z < 1.08): continue
        if (q.x ** 2 + q.y ** 2) ** 0.5 - (0.38 - 0.21 * q.z / 1.08) < 0.0: hits.append('BODY:upper arm centre line'); break
    n += 1
    if hits: bad += 1; print('HIT reach=%.2f lift=%.2f ear=%s %s' % (reach, lift, ear, sorted(set(hits))[:6]))
print('RESULT %d of %d poses with something through something' % (bad, n))
