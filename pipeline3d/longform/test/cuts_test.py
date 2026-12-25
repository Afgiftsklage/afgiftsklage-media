# pipeline3d/longform/test/cuts_test.py: does the camera change place on the very frame the set does?
#   python cuts_test.py            (renders nothing; exit 1 on a fault)
# Cut times are voice times, so they fall anywhere between two frames. For 4,000 of them: at every frame round the cut, also
# inside its shutter, kit.shot_at (the set) and cam.at (the camera) must name the same shot. Then the near clip in a dive.
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
sys.argv = [sys.argv[0], '--', 'still', '10', '1']
import kit, cam, bpy
rnd = random.Random(5); bad = []; A = cam.F((0, 0, 0), (0, 1, 0)); B = cam.F((9, 0, 0), (9, 1, 0))
for c in [799.2 / 30, 296.5 / 30, 297 / 30, 605.4999 / 30] + [rnd.uniform(1, 60) for _ in range(4000)]:
    segs = [cam.seg('a', 0, c, cam.hold(A, amp=0)), cam.seg('b', c, 70, cam.hold(B, amp=0))]; shots = [('a', 0, c), ('b', c, 70)]
    for f in range(int(c * 30) - 2, int(c * 30) + 4):
        for sub in (0.0, 0.175, 0.35):
            t = (f + sub) / 30; view = 'a' if cam.at(segs, t)[0][0] < 1 else 'b'
            if view != kit.shot_at(shots, t)[0] or view != cam.seg_at(segs, t).place or hasattr(kit, 'snap') and (t >= kit.snap(c) - 1e-6) != (view == 'b'): bad.append((round(c * 30, 3), f, sub))
print('CUTS camera and set on different frames:', len(bad), bad[:4], 'OK' if not bad else 'WRONG')
o = bpy.data.objects.new('c', bpy.data.cameras.new('c')); o.data.clip_start = 0.1; near = []
for d in (2.0, 0.2, 0.05, 0.035, 2.0): kit.aim_camera(o, (0, 0, d), (0, 0, 0), 35, 2.8, (0, 0, 0), 0.0, shake=0.0); near.append(round(o.data.clip_start, 4))
o.data.clip_start = 0.03; kit.aim_camera(o, (0, 0, 2), (0, 0, 0), 35, 2.8, (0, 0, 0), 0.0, shake=0.0); near.append(round(o.data.clip_start, 4))
good = near == [0.1, 0.1, 0.025, 0.0175, 0.1, 0.03]; print('CUTS near clip at 2 m, 20 cm, 5 cm, 3.5 cm, 2 m, and with a video\'s own 3 cm:', near, 'OK' if good else 'WRONG')
print('CUTS', 'PASSED' if good and not bad else 'FAILED'); sys.exit(0 if good and not bad else 1)
