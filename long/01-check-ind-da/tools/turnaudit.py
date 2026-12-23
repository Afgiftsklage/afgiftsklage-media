"""turnaudit.py: hands, forearms, upper arms, heads and feet that spin round in one frame. tools/jointaudit.py compares places;
a forearm that whips half a turn round its own length leaves the wrist where it was, so it passed every check (tips4, 178.97 s,
23 Dec 2026). From the blender folder, one render id per process as on the PC:
    python ../tools/turnaudit.py <render id> [from second] [to second]
A line per find: bone, degrees in that frame, the frames before and after, metres to the camera. Exit code 1 when anything is found."""
import sys, os, runpy, math
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'); os.chdir(D); D = os.getcwd()
rid = sys.argv[1]; span = [float(x) for x in sys.argv[2:4]]
sys.argv = ['shots.py', '--', 'list']; sys.path[:0] = [D, os.path.join(D, '..', '..', '..', 'pipeline3d', 'blender')]
g = runpy.run_path(os.path.join(D, 'shots.py')); import bpy, lkit, people
g['build_da']([rid], False); lkit.preload(); sc = bpy.context.scene; bpy.app.handlers.frame_change_pre.clear()
CUR = lkit.CUR if hasattr(lkit, 'CUR') else g['CUR']; sid, lay = g['RENDERS'][rid]; CUR['id'] = rid; g['set_pane'](lay)
FPS = 30; a, b = g['shot'](sid) if len(span) < 2 else span
BONES = ('hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'upperarm_l', 'upperarm_r', 'head', 'foot_l', 'foot_r')
for o in bpy.data.objects:                       # only the bones are measured: skin and clothes needn't follow them (four times as fast)
    if o.type == 'MESH' and not os.environ.get('SKIN'):
        for m in o.modifiers: m.show_viewport = False
last, turns, far, eye = {}, {}, [], None
try: import armblend
except ImportError: armblend = None
for f in range(int(math.ceil(a * FPS - 1e-6)), int(math.ceil(b * FPS - 1e-6))):
    if armblend: armblend.FAR[0] = 0.0
    sc.frame_set(f); g['pose'](sc); bpy.context.view_layer.update(); cam = g['S']['cam'].matrix_world.translation
    if eye is not None and (cam - eye).length > 1.5: last.clear()       # a cut: nobody sees who took another pose there
    eye = cam.copy()
    if armblend and armblend.FAR[0] > 0.0: far.append(f / FPS)
    for P in g['FIGS'] + people.EXTRA:
        if not P.get('human') or P['root'].matrix_world.translation.z < -50: continue
        mw = P['arm'].matrix_world; pb = P['arm'].pose.bones; nm = P['root'].name
        for n in BONES:
            m = mw @ pb[n].matrix; q = m.to_quaternion(); o = last.get((nm, n)); last[nm, n] = (f, q)
            if o and o[0] == f - 1:
                d = math.degrees(o[1].rotation_difference(q).angle); turns.setdefault((nm, n), {})[f] = (min(d, 360 - d), (m.translation - cam).length)
bad = []
for (nm, n), T in turns.items():
    for f, (d, r) in T.items():
        near = [T[f + i][0] for i in (-1, 1) if f + i in T]
        if d > 18.0 and near and d > 2.2 * max(near) + 4.0: bad.append((d, nm, n, f, near, r))
for d, nm, n, f, near, r in sorted(bad, reverse=True): print('TURN %s %.2f s %s %s %.0f deg in a frame (beside it %s), %.1f m from the camera' % (rid, f / FPS, nm, n, d, '/'.join('%.0f' % x for x in near), r))
top = max(((d, nm, n, f) for (nm, n), T in turns.items() for f, (d, r) in T.items()), default=None)
print('TURNS %s: %d finds, %d joints, fastest %s' % (rid, len(bad), len(turns), top and '%.0f deg %s %s %.2f s' % (top[0], top[1], top[2], top[3] / FPS)))
if far: print('ARMBLEND %s: the way a real arm turns used in %d frames, %.2f to %.2f s' % (rid, len(far), far[0], far[-1]))
sys.stdout.flush(); os._exit(1 if bad else 0)
