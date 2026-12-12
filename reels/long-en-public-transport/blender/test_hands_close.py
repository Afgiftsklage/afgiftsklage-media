import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
sys.path[:0] = [os.path.join(ROOT, 'pipeline3d/blender'), os.path.join(ROOT, 'pipeline3d/longform')]
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import kit
kit.configure(14, HERE)
import lf
lf.base16x9(False)
img = bpy.data.images.new('scr', 64, 128)
lf.build_hand_phone({'app': img})
def bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    t = BVHTree.FromPolygons([mw @ x.co for x in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear(); return t
body = bpy.data.objects['hp_body']
parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('hp_thumb', 'hp_fist', 'hp_arm')]
print('parts', len(parts))
bad = 0; n = 0
for face in (0, 0.7, 1.9, 3.0):
    for press in (0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 1.0):
        for up in (0.5, 1.0):
            lf.pose_close_phone(Vector((1, 2, 0)), face, up, 1.0, press=press); bpy.context.view_layer.update()
            B = bvh(body); hits = sorted({o.name for o in parts if B.overlap(bvh(o))}); n += 1
            if hits: bad += 1; print('HIT face', face, 'press', press, 'up', up, hits[:5])
print('RESULT %d of %d close-up poses with the hand through the phone' % (bad, n))
# stretch of the thumb at full press
import hand
r0, m0, t0 = lf.PH['thumb_rest']; tip = Vector((-0.004, -(0.006 + lf.PH['thumb_r'][2] + 0.0008), -0.03))
print('thumb stretch at press', round((tip - r0).length / (2 * lf.PH['thumb_len']), 3))
