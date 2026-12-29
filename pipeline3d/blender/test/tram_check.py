# pipeline3d/blender/test/tram_check.py: measures tram.py without a render (about 20 s). Exit 1 when something is off.
#   ~/bpyenv/bin/python pipeline3d/blender/test/tram_check.py
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import metrotrain, tram
bad = []
def ok(name, cond, val=''):
    print(('ok   ' if cond else 'FAIL ') + name, val)
    if not cond: bad.append(name)
def tris(root, names=None):
    bpy.context.view_layer.update(); out = []
    for o in metrotrain._kids(root):
        if o.type != 'MESH' or (names and not o.name.startswith(names)): continue
        for v in o.data.vertices: out.append(o.matrix_world @ v.co)
    return out
M0 = metrotrain.build_train('M', cars=1, origin=(0, 60, 0)); n0 = M0['tris']
T = tram.build_tram('T', (0, 0, 0), 'odense_letbane'); tram.pose_train(T, 0, 0)
M1 = metrotrain.build_train('M2', cars=1, origin=(0, 90, 0))
ok('the metro train is unchanged by importing tram.py', M1['tris'] == n0 and metrotrain.CAR_L == 12.0 and metrotrain.RAIL_Z == -0.97, (n0, M1['tris']))
P = tris(T['root']); zs = [p.z for p in P]; ys = [p.y for p in P]; xs = [p.x for p in P]
ok('nothing under the rail head', min(zs) >= tram.RAIL_Z - 0.012, round(min(zs), 3))
wh = [p.z for p in tris(T['root'], 'mtr_bogie')]; ok('wheels stand on the rail', abs(min(wh) - tram.RAIL_Z) < 0.012, round(min(wh), 3))
ok('clear of the platform edge at y -1.55', min(ys) > -1.55, round(min(ys), 3))
ok('length as given', abs((max(xs) - min(xs)) - T['len']) < 0.6, (round(max(xs) - min(xs), 2), round(T['len'], 2)))
ok('six doors on the platform side', len(T['doors']) == 6, [round(d[2], 2) for d in T['doors']])
tram.pose_train(T, 0, 1.0); P = tris(T['root'])
for l, r, x in T['doors']:
    hit = [p for p in P if abs(p.x - x) < 0.55 and -1.6 < p.y < -0.35 and 0.12 < p.z < 1.95]
    ok('open door at x %.2f is free (1.1 m wide, 1.9 m high, 1 m deep)' % x, not hit, len(hit))
nm = [m.name for m in T['mats'].values()]; ok('no picture textures (so no logo or text)', not any(n.type == 'TEX_IMAGE' for m in T['mats'].values() for n in m.node_tree.nodes))
tram.pose_train(T, 5.0, 0); tram.face_other_way(T); bpy.context.view_layer.update(); w = (T['doors'][0][0].matrix_world.translation, T['root'].matrix_world.translation)
ok('turned round: the doors open to +y', max((T['doors'][0][0].matrix_world @ v.co).y for v in T['doors'][0][0].data.vertices) > 1.2)
C = tram.build_carriage((0, -60, 0), 'odense_letbane'); ok('no tunnel round the carriage', not any(o.name.startswith(('mtc_tunnel', 'mtc_tl')) and not o.hide_render for o in metrotrain._kids(C['root'])))
print('TRAM CHECK', 'FAIL ' + ', '.join(bad) if bad else 'PASS'); sys.stdout.flush(); os._exit(1 if bad else 0)
