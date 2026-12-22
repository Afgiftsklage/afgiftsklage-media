# pipeline3d/longform/test/native_test.py: which transforms may Cycles' own motion blur move inside a shutter?
#   python pipeline3d/longform/test/native_test.py        (bpy as a module, or blender -b --python ...)
# Builds four cubes, bakes two frames, and checks bake.Replay in its motion-only mode (SEQMB_NATIVE=1 in the runner):
# a cube that travels is moved between the frame and the shutter end; a cube that jumps 5 m, one that is scaled to
# nothing (a screen swap) and one that flips half a turn hold their frame value, so they cannot render as a streak.
import bpy, os, sys, math, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bake

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
obs = {}
for i, nm in enumerate(('travel', 'jump', 'swap', 'flip')):
    bpy.ops.mesh.primitive_cube_add(size=0.2, location=(i, 0, 0)); o = bpy.context.object; o.name = nm; obs[nm] = o
SH = 0.35
def pose(sc, *_):
    t = sc.frame_current + sc.frame_subframe; end = sc.frame_subframe > 0.3
    obs['travel'].location.x = 0.0 + 0.1 * t
    obs['jump'].location.x = 1.0 + (5.0 if end else 0.0)
    obs['swap'].scale = (0.0, 0.0, 0.0) if end else (1.0, 1.0, 1.0)
    obs['flip'].rotation_euler.z = math.pi if end else 0.0

wd = tempfile.mkdtemp(); B = bake.Baker(wd, {'ids': ['t']})
for f in (1, 2):
    for end in (0, 1):
        sc.frame_set(f, subframe=SH * end); pose(sc); bpy.context.view_layer.update(); B.add(f, end)
B.save('t')
sc.frame_set(1, subframe=0.0)
for i, o in enumerate(obs.values()): o.location.x = float(i); o.scale = (1, 1, 1); o.rotation_euler.z = 0.0   # back to the fresh build
bpy.context.view_layer.update()
R = bake.Replay(wd, {'id': 't'}, SH)
fails = []
mv, va, vb = R.movers('t', 1)
names = sorted(R.S.items[i][1].name for i in mv)
if names != ['travel']: fails.append('movers are %s, expected only the travelling cube' % names)
if R.held.get('t:1') != 3: fails.append('held count is %s, expected 3' % R.held.get('t:1'))
sc.frame_set(1, subframe=0.0); R(sc)                                   # the whole state at the frame
R.motion = True
sc.frame_set(1, subframe=SH); R(sc); bpy.context.view_layer.update()   # what Cycles asks for at the shutter end
x = {nm: round(o.matrix_world.translation.x, 4) for nm, o in obs.items()}
if abs(x['travel'] - (0.1 * (1 + SH))) > 1e-4: fails.append('the travelling cube is at %s at the shutter end, expected %s' % (x['travel'], 0.1 * (1 + SH)))
if abs(x['jump'] - 1.0) > 1e-4: fails.append('the jumping cube moved inside the shutter (%s)' % x['jump'])
if min(obs['swap'].scale) < 0.99: fails.append('the swapped cube was scaled inside the shutter (%s)' % tuple(obs['swap'].scale))
if abs(obs['flip'].matrix_world.to_euler().z) > 1e-3: fails.append('the flipped cube turned inside the shutter')
R.motion = False
sc.frame_set(1, subframe=SH); R(sc); bpy.context.view_layer.update()   # a plain replay still takes the shutter-end state
if abs(obs['jump'].matrix_world.translation.x - 6.0) > 1e-4: fails.append('plain replay lost the jump at the shutter end')
print('NATIVE TEST', 'FAIL' if fails else 'OK', fails)
sys.exit(1 if fails else 0)
