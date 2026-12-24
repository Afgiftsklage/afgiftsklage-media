# pipeline3d/longform/test/first_pose_test.py: is the first frame of every process and shot posed right? (lkit.settled)
#   python first_pose_test.py            (cloud CPU, a few tiny pictures; exit 1 when it is not)
# A ball is parked 30 m down until it is posed; a cube goes where the ball's matrix_world says it is. Posed once, the first
# frame of a shot has the cube 30 m down. Also counts the calls: one extra per shot or jump, none between neighbouring frames.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.argv = [sys.argv[0], '--', 'seq', '5', '1', 'all']
import tempfile
from lkit import *
OUT = tempfile.mkdtemp()
kit.configure(dur=1.0, workdir=OUT, seed=3)
TL['shot_list'] = [('one', 0.0, 0.2), ('two', 0.6, 0.8)]
R = {k: (k, 'main') for k, _, _ in TL['shot_list']}
calls = []; seen = []
def build(ids, mblur):
    base16(mblur)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(0, 0, -30)); S['ball'] = bpy.context.active_object
    bpy.ops.mesh.primitive_cube_add(size=0.2, location=(0, 0, -30)); S['cube'] = bpy.context.active_object
def pose(scene, *a):
    calls.append((CUR['id'], scene.frame_current_final))
    S['ball'].location = (0, 3, {'one': 1.0, 'two': 21.0}[CUR['id']])
    S['cube'].location = S['ball'].matrix_world.translation
    if CUR['id'] == 'one' and S['cube'].location.z < 0: raise RuntimeError('a check inside pose() that only the parked state fails')
bpy.app.handlers.render_pre.append(lambda sc, *a: seen.append((CUR['id'], sc.frame_current, round(S['cube'].matrix_world.translation.z, 3))))
run_long(build, pose, R, OUT)
bad = [x for x in seen if x[2] != {'one': 1.0, 'two': 21.0}[x[0]]]; n = len(seen)
ok = n > 4 and not bad and len(calls) == n + 2
print('FIRST POSE', 'frames', n, 'poses', len(calls), 'wrong', bad); print('FIRST POSE TEST', 'OK' if ok else 'FAILED'); sys.exit(0 if ok else 1)
