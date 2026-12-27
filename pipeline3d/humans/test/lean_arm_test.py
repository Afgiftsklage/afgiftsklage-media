"""pipeline3d/humans/test/lean_arm_test.py: an arm mixed in on a chest that has leaned since the capture (act.set_arm), and a thumb put
on the glass from behind the phone (grasp.thumb_at).
  1  the chest as the capture left it: _chest_now is P['_M']'s chest, so every arm that was right stays where it was
  2  the chest leaned 5 degrees afterwards: set_arm at k = 0.0001 and at 0.9999 leaves the hand where it is (it fell 2 to 3 cm)
  3  a thumb that starts behind the phone: the pad ends in front of the glass, or 'err' says that it does not
Prints LEAN ARM TEST OK or exits 1.
  AFK_HUMANS=/path/humans.blend ~/bpyenv/bin/python lean_arm_test.py"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
bpy.ops.wm.read_factory_settings(use_empty=True)
from mathutils import Quaternion
import human, act, waiting, grasp
fails = []
P = human.build('her', 'pax_f', 'real', {'sweater': '#3f6f7a', 'pants': '#283040'}); human.tune_poles(P); human.add_phone(P, 'r')
pb = P['arm'].pose.bones; v = waiting.stand(P, (0.0, 0.0), 0.0, 8.0, 'calm', seed=4)
def hand(s): bpy.context.view_layer.update(); return (act._bs(P) @ pb['hand_' + s].matrix).copy()
def lean(deg): q = pb['spine_02']; q.rotation_mode = 'QUATERNION'; q.rotation_quaternion = q.rotation_quaternion @ Quaternion((1.0, 0.0, 0.0), math.radians(deg)); bpy.context.view_layer.update()
# 1 the chest as captured
worst = 0.0
for f in range(0, 200, 25):
    v.pose(P, f / 30.0)
    for s in 'lr':
        par = P['par']['clavicle_' + s]; d = act._chest_now(P, s); w = P['_M'][par]; worst = max(worst, (d.translation - w.translation).length, max(abs(d[i][j] - w[i][j]) for i in range(3) for j in range(3)))
print('1 chest worked out against the captured one: %.1e' % worst)
if worst > 2e-5: fails.append('the chest worked out is not the captured one (%.1e)' % worst)
# 2 leaned afterwards
for s in 'lr':
    for deg in (0.0, 5.0, -5.0):
        for k in (1e-4, 1.0 - 1e-4):
            v.pose(P, 2.0); lean(deg); a = act.arm_state(P, s); h0 = hand(s); act.set_arm(P, a, a, k); d = (hand(s).translation - h0.translation).length * 1000
            old = (P['_M'][P['par']['clavicle_' + s]] @ (act._chest_now(P, s).inverted() @ h0)).translation; old = (old - h0.translation).length * 1000
            print('2 side %s lean %+.0f k %.4f: hand moves %.3f mm (hung on the captured chest %.1f)' % (s, deg, k, d, old))
            if d > 0.2: fails.append('side %s, chest leaned %+.0f: the hand jumps %.1f mm at k = %.4f' % (s, deg, d, k))
            if deg and old < 5: fails.append('the lean moves nothing: the test proves nothing')
# 3 the thumb: from the hold's own start, and from a start turned round the edge to the back of the phone
size = tuple(P['ph'].dimensions)
for turn in (0.0, 60.0, 90.0, -60.0):
    human.pose(P, (0, 0, 0), 0.0, t=1.0, walk_k=0.0, arms='still'); human.hold_phone(P, lift=0.5, reach=0.1, side='r'); bpy.context.view_layer.update()
    q = [grasp._q(pb['thumb_0%d_r' % j]) for j in (1, 2, 3)]; q[0] = q[0] @ Quaternion((0.0, 1.0, 0.0), math.radians(turn))
    o = grasp.thumb_at(P, 'r', P['ph'], size, (0.85, 0.45), base=q); bpy.context.view_layer.update()
    # the pad's own place: the last thumb segment's skin nearest the point asked for, in the phone's frame
    m = P['ph'].matrix_world.inverted() @ P['arm'].matrix_world; tip = m @ pb['thumb_03_r'].tail; front = tip.z > size[2] / 2 - 0.002
    print('3 thumb start turned %+.0f: err %.1f mm, tip %.1f mm %s the glass' % (turn, o['err'] * 1000, abs(tip.z - size[2] / 2) * 1000, 'above' if tip.z > size[2] / 2 else 'below'))
    if not front and o['err'] < 0.003: fails.append('thumb started %+.0f: it ends behind the glass and says %.1f mm off' % (turn, o['err'] * 1000))
print('LEAN ARM TEST OK' if not fails else 'LEAN ARM TEST FAILED'); [print('  ', x) for x in fails]
sys.exit(1 if fails else 0)
