# turns.py OUTDIR shots... : hands, forearms, upper arms, heads and feet that spin round in one frame (after the Danish long video's
# tools/turnaudit.py, 24 Dec). The other checks compare places: a forearm that whips round its own length leaves the wrist where it
# was and passes them all. One shot per process, as the PC renders it (steady.json only fits that way). Any number of workers may share OUTDIR. Prints TURN lines and TURNS <shot>: n finds.
import sys, os, math, time
OUT = sys.argv[1]; IDS = sys.argv[2:]; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath(HERE + '/../../..') + '/'
os.environ.setdefault('AFK_HUMANS', '/tmp/hum/humans.blend'); os.environ['CAMLOG'] = '/dev/null'; os.makedirs(OUT, exist_ok=True)
sys.argv = ['shots.py', '--', 'still', '25', '8', 'c_five@1', 'look=1']
sys.path[:0] = [HERE, B + 'pipeline3d/longform', B + 'pipeline3d/blender', B + 'pipeline3d/humans']
import lkit; cap = {}
lkit.run_long = lambda b, p, r, w: cap.update(build=b, pose=p, renders=r)
g = {'__file__': HERE + '/shots.py', '__name__': 'shots'}; exec(compile(open(HERE + '/shots.py').read(), HERE + '/shots.py', 'exec'), g)
import bpy, hum_en
from bpy_extras.object_utils import world_to_camera_view
cap['build']([i for i in cap['renders'] if i in IDS] or list(cap['renders']), False); lkit.preload(); sc = bpy.context.scene; print('READY', flush=True)
BONES = ('hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'upperarm_l', 'upperarm_r', 'head', 'foot_l', 'foot_r')
for o in bpy.data.objects:                       # only bones are measured: skin and clothes needn't follow them
    if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers):
        for m in o.modifiers: m.show_viewport = False
import grasp; _fit0 = grasp.grasp; _fitted = set()
def _fit1(P, side, obj, *k, **kw):               # fingers aren't measured and, without the skin, a fit never comes clean: one fit per held thing
    key = (P['arm'].name, side, getattr(obj, 'name', None))
    if key in _fitted: return {}
    _fitted.add(key); return _fit0(P, side, obj, *k, **kw)
grasp.grasp = _fit1; grasp.settle = lambda *k, **kw: 0
for sid in IDS:
    try: os.mkdir(OUT + '/' + sid)
    except FileExistsError: continue
    lkit.CUR['id'] = sid; a, b = lkit.shot(sid); last, turns, eye, t0 = {}, {}, None, time.time()
    for f in range(int(round(a * 30)), int(round(b * 30))):
        sc.frame_set(f); cap['pose'](sc); bpy.context.view_layer.update(); cam = sc.camera.matrix_world.translation.copy()
        if eye is not None and (cam - eye).length > 0.4: last.clear()        # a cut
        eye = cam
        for P in hum_en.HUM:
            if P['root'].scale.x < 0.05 or P['root'].hide_render or P['root'].matrix_world.translation.z < -20: continue
            mw = P['arm'].matrix_world; pb = P['arm'].pose.bones; nm = P['arm'].name
            for n in BONES:
                m = mw @ pb[n].matrix; q = m.to_quaternion(); o = last.get((nm, n)); last[nm, n] = (f, q)
                if o and o[0] == f - 1:
                    d = math.degrees(o[1].rotation_difference(q).angle); v = world_to_camera_view(sc, sc.camera, m.translation)
                    turns.setdefault((nm, n), {})[f] = (min(d, 360 - d), v.z, v.z > 0 and -0.05 < v.x < 1.05 and -0.1 < v.y < 1.1)
    bad = []
    for (nm, n), T in turns.items():
        for f, (d, r, seen) in T.items():
            near = [T[f + i][0] for i in (-1, 1) if f + i in T]
            if d > 18.0 and near and d > 2.2 * max(near) + 4.0: bad.append((seen, d, nm, n, f, near, r))
    for seen, d, nm, n, f, near, r in sorted(bad, reverse=True):
        print('TURN %s@%.2f %s %s %.0f deg in a frame (beside it %s), %.1f m from the camera%s' % (sid, f / 30, nm, n, d, '/'.join('%.0f' % x for x in near), r, '' if seen else ', out of the picture'))
    top = max(((T[f][0], nm, n, f) for (nm, n), T in turns.items() for f in T), default=None)
    print('TURNS %s: %d finds, fastest %s, %.0f s' % (sid, len(bad), top and '%.0f deg %s %s @%.2f' % (top[0], top[1], top[2], top[3] / 30), time.time() - t0), flush=True)
print('ALLDONE', flush=True); os._exit(0)
