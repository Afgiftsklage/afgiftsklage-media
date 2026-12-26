# pipeline3d/blender/camtest/rules_test.py : the checker must catch every broken rule (plain python, no Blender).
#   python3 pipeline3d/blender/camtest/rules_test.py
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cam
A = cam.F((7, -10, 3), (1.5, -2.6, 1.5), 35); B = cam.F((4.4, -6.6, 1.55), (2.85, -4, 1.25), 45); C = cam.F((3, 3, 1.6), (2.9, -4, 1.2), 35)
class twice(cam.Preset):       # a shot that moves twice: push in, hold, then pan away
    kind, move = 'move', True
    def __call__(self, t, a, b):
        return cam.blend(A, B, cam.e_io5(cam.rm(t, a, a + 1))) if t < a + 1.6 else cam.blend(B, C, cam.e_io5(cam.rm(t, a + 1.6, a + 2.6)))
class popper(cam.Preset):      # a one-frame jump
    kind, move = 'hold', False
    def __call__(self, t, a, b): return A.moved(loc=A.loc + (cam.V((0.9, 0, 0)) if abs(t - (a + 1.0)) < 0.5 / 30 else 0))
bad = [cam.seg('stop', 0, 3, twice(), name='two moves'),
       cam.seg('stop', 3, 5, cam.hold(B), name='same place cut'),
       cam.seg('door', 5, 7, cam.whip(B, C, at=1.0), name='whip 1'),
       cam.seg('street', 7, 9, cam.whip(C, A, at=1.0), name='whip 2'),
       cam.seg('bench', 9, 11, popper(), name='pop'),
       cam.seg('stop2', 11, 13, cam.orbit((2.85, -4, 0), 4, -100, -82, 1.5, aim_h=1.2), name='orbit 18 deg')]
rep = cam.check(bad); print(rep)
need = ['more than one move', 'inside one place', 'whips (rule', 'pop at']
missing = [n for n in need if n not in rep]
try: cam.orbit((0, 0, 0), 3, 0, 40, 1); missing.append('orbit > 25 deg accepted')
except ValueError: pass
# where a transition takes over from the shot, nothing may jump: the bend of the path there is no sharper than just before and after (KF-29)
import numpy as np
blur = lambda: dict(enter=cam.blur_out(dur=0.5), exit=cam.blur_in(dur=0.5))
through = lambda: dict(enter=cam.through_out((3, -3, 1), (1, -1, 0.5)), exit=cam.through_in((2.85, -4, 1.25), (0.3, -0.9, 0.1)))
for nm, kw in (('blur', blur), ('through', through)):
    for body in (cam.hold(B), cam.push(A, B), cam.handover(A, B, t0=0.2, t1=-0.3)):
        s = cam.seg('stop', 0, 4, body, **kw()); L = np.array([s(f / 30).loc for f in range(120)]); d = np.linalg.norm(np.diff(L, 2, axis=0), axis=1) * 1000
        for f in (round(s.ba * 30), round(s.bb * 30)):
            if d[f - 2:f].max() > max(d[f - 4], d[f + 1]) + 1: missing.append('%s %s jumps %.1f mm at its seam, frame %d' % (nm, body.kind, d[f - 2:f].max(), f))
print('RULES TEST', 'OK' if not missing else 'FAILED: ' + ', '.join(missing)); sys.exit(1 if missing else 0)
