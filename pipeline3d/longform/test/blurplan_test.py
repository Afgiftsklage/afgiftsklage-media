# pipeline3d/longform/test/blurplan_test.py: does the motion blur planner tell a fast camera turn from a camera cut?
#   python blurplan_test.py            (cloud CPU, renders nothing; exit 1 when a frame gets the wrong number of sub-frames)
# hold: the camera stands still. whip: 90 degrees in 6 frames, eased: every fast frame needs blur (they came out sharp until 23 Dec 2026).
# cut: two jumps inside the shutter, one large and one in the middle of a slow move: rendered once, or two angles mix in one frame.
import os, sys
os.environ['SEQMB_PLAN'] = '1'; os.environ.setdefault('SEQMB_SUB', '2')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.argv = [sys.argv[0], '--', 'seqmb', '10', '1', 'all']
import tempfile
from lkit import *
OUT = tempfile.mkdtemp()
kit.configure(dur=1.2, workdir=OUT, seed=3)
TL['shot_list'] = [('hold', 0.0, 0.4), ('whip', 0.4, 0.8), ('cut', 0.8, 1.2)]
R = {k: (k, 'main') for k, _, _ in TL['shot_list']}
def build(ids, mblur):
    base16(mblur)
    for i in range(36):
        for z in (0, 2): bpy.ops.mesh.primitive_cube_add(size=0.5, location=(8 * math.cos(i * math.pi / 18), 8 * math.sin(i * math.pi / 18), z))
def pose(scene, *a):
    f = scene.frame_current_final; rid = CUR['id']; yaw = 0.0
    if rid == 'whip': u = min(1, max(0, (f - 15) / 6)); yaw = 90 * u * u * (3 - 2 * u)
    if rid == 'cut': yaw = 0.3 * f + (70 if f >= 28.15 else 0) + (5 if f >= 32.2 else 0)
    c = S['cam']; c.rotation_mode = 'XYZ'; c.location = (0, 0, 1); c.rotation_euler = (math.radians(90), 0, math.radians(yaw - 90)); bpy.context.view_layer.update()
run_long(build, pose, R, OUT)
got = lambda rid, f: LOG['subs']['%s:%d' % (rid, f)][0]
ok = True
for rid, frames, want, test in (('hold', range(1, 11), '2', lambda n: n == 2), ('whip', range(16, 20), '10 or more', lambda n: n >= 10),
                                ('cut', (28, 32), '1', lambda n: n == 1), ('cut', (26, 30, 34), '2 or more', lambda n: n >= 2)):
    ns = [got(rid, f) for f in frames]; good = all(test(n) for n in ns); ok &= good
    print('BLURPLAN', rid, list(frames), ns, 'wanted', want, 'OK' if good else 'WRONG')
print('BLURPLAN', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
