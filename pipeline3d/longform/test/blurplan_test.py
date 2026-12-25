# pipeline3d/longform/test/blurplan_test.py: does the motion blur planner give every frame the steps it needs?
#   python blurplan_test.py            (cloud CPU, renders nothing; exit 1 when a frame gets the wrong number of sub-frames)
#   LKIT_SUBS=0 python blurplan_test.py      the same with the old count (boxes only): MISSED marks what it does not see
# hold: the camera stands still. drift: it barely moves. Both must stay at the lowest number, or calm frames get dearer.
# whip: 90 degrees in 6 frames, eased: every fast frame needs blur (they came out sharp until 23 Dec 2026).
# cut: two jumps inside the shutter, one large and one in the middle of a slow move: rendered once, or two angles mix in one frame.
# The rest came out as double edges until 25 Dec 2026 (blursteps.py). dive: into a sheet that fills the picture. prop: one small
# thing crosses a still room. person: someone walks past in a still room. pane: out of the window of something that drives.
# back: the prop again, far out of focus: the lens hides the steps, so it needs few.
import os, sys
os.environ['SEQMB_PLAN'] = '1'; os.environ.setdefault('SEQMB_SUB', '2')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.argv = [sys.argv[0], '--', 'seqmb', '100', '1', 'all']
import tempfile
from lkit import *
OUT = tempfile.mkdtemp(); OLD = os.environ.get('LKIT_SUBS') == '0'
IDS = ['hold', 'whip', 'cut', 'drift', 'dive', 'prop', 'person', 'pane', 'back']; L = 0.4      # 12 frames each
kit.configure(dur=L * len(IDS), workdir=OUT, seed=3)
TL['shot_list'] = [(k, round(L * i, 3), round(L * (i + 1), 3)) for i, k in enumerate(IDS)]
R = {k: (k, 'main') for k in IDS}
X = {}
def build(ids, mblur):
    base16(mblur); cube = bpy.ops.mesh.primitive_cube_add
    for i in range(36):
        for z in (0, 2): cube(size=0.5, location=(8 * math.cos(i * math.pi / 18), 8 * math.sin(i * math.pi / 18), z))
    room = [(x, 60 + y, z) for x in (-3, -2, -1, 0, 1, 2, 3) for y in (3, 4, 5, 6) for z in (0, 1, 2)]       # 84 still things
    for p in room: cube(size=0.3, location=p)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 40, 0)); X['sheet'] = bpy.context.object
    cube(size=0.12, location=(0, 0, -100)); X['prop'] = bpy.context.object
    arm = bpy.data.objects.new('walker', bpy.data.armatures.new('walker')); bpy.context.scene.collection.objects.link(arm); X['person'] = arm
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for i in range(8): b = arm.data.edit_bones.new('b%d' % i); b.head = (0, 0, 0.2 * i); b.tail = (0, 0, 0.2 * i + 0.1)
    bpy.ops.object.mode_set(mode='OBJECT'); arm.location.z = -100
    cube(size=1, location=(0, 0, -100)); X['pane'] = bpy.context.object; X['pane'].scale = (3, 0.02, 2)
    X['pane'].data.materials.append(mat('pane', (1, 1, 1), 0.0)); X['pane'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1.0
def pose(scene, *a):
    f = scene.frame_current_final; rid = CUR['id']; yaw = 0.0; u = f / FPS - shot(rid)[0]; c = S['cam']; c.rotation_mode = 'XYZ'; c.location = (0, 0, 1); tilt = 90
    c.data.dof.use_dof = rid == 'back'; c.data.lens = 35
    for k in ('prop', 'person', 'pane'): X[k].location = (0, 0, -100)
    if rid == 'whip': v = min(1, max(0, (f - 15) / 6)); yaw = 90 * v * v * (3 - 2 * v)
    if rid == 'cut': yaw = 0.3 * f + (70 if f >= 28.15 else 0) + (5 if f >= 32.2 else 0)
    if rid in ('prop', 'person', 'pane', 'back'): yaw = 90; c.location = (0, 60, 1)
    if rid == 'dive': c.location = (0.1, 40, 0.1 + 1.2 * (0.34 / 1.2) ** (u / L)); tilt = 0; yaw = 90; c.rotation_euler = (0, 0, 0)
    if rid == 'drift': yaw = 0.05 * f
    if rid == 'prop': X['prop'].location = (-0.6 + 3 * u, 62, 1)
    if rid == 'back': X['prop'].location = (-0.6 + 3 * u, 62, 1); c.data.dof.focus_distance = 0.3; c.data.dof.aperture_fstop = 1.2
    if rid == 'person': X['person'].location = (-0.9 + 4 * u, 62, 0)
    if rid == 'pane': c.location.x = 12 * u - 2; X['pane'].location = (c.location.x, 60.5, 1)
    c.rotation_euler = (math.radians(tilt), 0, math.radians(yaw - 90)); bpy.context.view_layer.update()
run_long(build, pose, R, OUT)
got = lambda rid, f: LOG['subs']['%s:%d' % (rid, f)][0]
ok = True; at = lambda rid, *k: [int(round(shot(rid)[0] * FPS)) + i for i in k]
for rid, frames, want, test in (('hold', range(1, 11), '2', lambda n: n == 2), ('whip', range(16, 20), '10 or more', lambda n: n >= 10),
                                ('cut', (28, 32), '1', lambda n: n == 1), ('cut', (26, 30, 34), '2 or more', lambda n: n >= 2), ('drift', at('drift', *range(1, 11)), '2', lambda n: n == 2),
                                ('dive', at('dive', 8, 9, 10, 11), '6 or more', lambda n: n >= 6), ('prop', at('prop', 2, 5, 8), '10 or more', lambda n: n >= 10),
                                ('person', at('person', 2, 5, 8), '10 or more', lambda n: n >= 10), ('pane', at('pane', 2, 5, 8), '10 or more', lambda n: n >= 10), ('back', at('back', 2, 5, 8), '2 to 4', lambda n: 2 <= n <= 4)):
    ns = [got(rid, f) for f in frames]; good = all(test(n) for n in ns); ok &= good
    by = {LOG.get('subs_by', {}).get('%s:%d' % (rid, f), '') for f in frames} - {''}
    print('BLURPLAN', rid, list(frames), ns, 'wanted', want, 'OK' if good else 'MISSED' if OLD else 'WRONG', '/'.join(sorted(by)))
if not OLD:      # the rays alone must see the street through the pane (the old count sees it by its corners here)
    CUR['id'] = 'pane'; f = at('pane', 5)[0]; sc = bpy.context.scene; bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
    sc.frame_set(f, subframe=0.0); a = blursteps.start(sc); sc.frame_set(f, subframe=0.35); px, by = blursteps.moved(sc, a); good = px > 50; ok &= good
    print('BLURPLAN pane by the rays alone: %.0f px (%s)' % (px, by), 'wanted 50 or more', 'OK' if good else 'WRONG')
print('BLURPLAN', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
