# pipeline3d/humans/test/jitter_test.py: does jitter.py find shaking, repair it, and leave small and fast movements alone?
#   python jitter_test.py            the measure and the repair on a made-up shot (numpy only, some seconds)
#   python jitter_test.py scene      a small real scene: jitter.py fix, and what the shot runner then poses (bpy, about a minute)
#   python jitter_test.py real <folder with CMU .glb clips>     real people as our figures play them (test/get_cmu.py fetches the clips)
# exit 1 when a planted shake passes, a real movement is flagged, or the repair moves something it should not
import json, math, os, subprocess, sys, tempfile, textwrap
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..')); import jitter as J
ok = True; TMP = tempfile.mkdtemp()
def want(name, good, more=''):
    global ok; ok &= bool(good); print('JITTERTEST', 'OK   ' if good else 'WRONG', name, more, flush=True)

BONES = [('root', '', (0, 0, 0)), ('pelvis', 'root', (0, 0, 1.0)), ('spine_01', 'pelvis', (0, 0, .1)), ('spine_02', 'spine_01', (0, 0, .13)), ('spine_03', 'spine_02', (0, 0, .13)), ('neck_01', 'spine_03', (0, 0, .2)), ('head', 'neck_01', (0, 0, .1))]
for s, y in (('l', 1), ('r', -1)):
    BONES += [('clavicle_' + s, 'spine_03', (0, .03 * y, .15)), ('upperarm_' + s, 'clavicle_' + s, (0, .15 * y, 0)), ('lowerarm_' + s, 'upperarm_' + s, (0, .02 * y, -.28)), ('hand_' + s, 'lowerarm_' + s, (.05, 0, -.25))]
    BONES += [('index_0%d_%s' % (k, s), 'hand_' + s if k == 1 else 'index_0%d_%s' % (k - 1, s), (0, 0, -.09) if k == 1 else (0, 0, -.035)) for k in (1, 2, 3)]
    BONES += [('thigh_' + s, 'pelvis', (0, .1 * y, -.05)), ('calf_' + s, 'thigh_' + s, (.01, 0, -.43)), ('foot_' + s, 'calf_' + s, (-.01, 0, -.43)), ('ball_' + s, 'foot_' + s, (.12, 0, -.06))]
NAMES = [b[0] for b in BONES]; N = 120; t = np.arange(N) / 30.0; ix = {n: i for i, n in enumerate(NAMES)}
def about(ax, a): a = np.broadcast_to(np.asarray(a, float), (N,)) / 2; return np.concatenate([np.cos(a)[:, None], np.sin(a)[:, None] * np.eye(3)[ax][None]], 1)
def shot(turns={}, moves={}, cam=None, box=None):
    """turns: {bone: [(axis, angle per frame)]}, moves: {bone: (n, 3) added}: a person 2.6 m in front of a still camera -> Take"""
    q = np.zeros((N, len(BONES), 4)); p = np.zeros((N, len(BONES), 3))
    for i, (n, up, at) in enumerate(BONES):
        l = about(0, 0.0)
        for ax, a in turns.get(n, []): l = J.qmul(l, about(ax, a))
        o = np.tile(np.array(at, float), (N, 1)) + moves.get(n, 0.0)
        if up: u = ix[up]; q[:, i] = J.qmul(q[:, u], l); p[:, i] = p[:, u] + J.qrot(q[:, u], o)
        else: q[:, i], p[:, i] = l, o
    C = np.tile(np.array([[0, 0, 1.0, 2.6], [1, 0, 0, 0], [0, 1, 0, 1.1], [0, 0, 0, 1]]), (N, 1, 1)); C[:, :3, 3] += 0 if cam is None else cam
    row = np.concatenate([C.reshape(N, 16), np.tile([35.0, 36.0, 1080, 1920], (N, 1))], 1); O = np.zeros((N, 2, 7)); O[..., 3] = 1; O[:, 0, :3] = [1.0, .2, 1.2]; O[:, 1, :3] = [0, .05, 0]; O[:, 0, :3] += 0 if box is None else box; L = O.copy(); O[:, 1, :3] += O[:, 0, :3]
    m = dict(rid='s', f0=0, n=N, bones={'you': NAMES}, len={'you': [.05] * len(NAMES)}, parent={'you': [b[1] for b in BONES]}, objs=['box', 'label'], types=['MESH', 'MESH'], oparent=['', 'box'], obone=['', ''], dim=[.2, .1], pscale=[1.0, 1.0], camera='Cam', err={})
    f = os.path.join(TMP, 's.npz'); np.savez(f, meta=json.dumps(m), cam=row, O=O, L=L, V=np.ones((N, 2), bool), B_you=np.concatenate([p, q], 2), W_you=np.tile(np.eye(4), (N, 1, 1))); return J.Take(f)
hard = lambda T: [e for e in T.find() if e['kind'] in J.FIX]
at = lambda f, v: np.where(np.isin(np.arange(N), f), v, 0.0)
buzz = lambda a, b, v: np.where((np.arange(N) >= a) & (np.arange(N) < b), v * (-1.0) ** np.arange(N), 0.0)

def made_up():
    tap = np.clip(np.sin(2 * math.pi * 6 * t), 0, 1) * 0.5; reach = 1.4 * J.ease((np.arange(N) - 50) / 7.0); nod = 0.2 * np.sin(2 * math.pi * 2.5 * t); wave = 0.6 * np.sin(2 * math.pi * 5.0 * t)
    life = {'pelvis': [(2, 0.05 * np.sin(t))], 'upperarm_l': [(1, -reach)], 'upperarm_r': [(1, -1.2)], 'lowerarm_r': [(1, -1.0)], 'index_01_l': [(1, tap)], 'head': [(1, nod)]}
    mv = {'pelvis': np.stack([0 * t, 0.01 * np.sin(2 * t), 0.01 * np.sin(3 * t)], 1)}
    plus = lambda **k: {**life, **{b: life.get(b, []) + v for b, v in k.items()}}
    want('a finger that taps 6 times a second, a nod and a grab in 0.23 s are left alone', hard(shot(life, mv)) == [], hard(shot(life, mv))[:2])
    want('a wave of 5 Hz, 40 cm, is left alone', hard(shot(plus(lowerarm_r=[(0, wave)]), mv)) == [])
    walk = np.stack([0 * t, 1.4 * (t - 2), 0.02 * np.abs(np.sin(2 * math.pi * 1.9 * t))], 1); step = 0.5 * np.sin(2 * math.pi * 0.95 * t); go = {'thigh_l': [(0, step)], 'thigh_r': [(0, -step)], 'calf_l': [(0, -np.abs(step))], 'calf_r': [(0, -np.abs(step))]}
    want('somebody who walks past is left alone', hard(shot(go, {'pelvis': walk})) == [], hard(shot(go, {'pelvis': walk}))[:2])
    T0 = shot(life, mv).people['you']
    for name, kind, part, turns, moves in (
            ('an elbow that flicks out for one frame while the hand stays', 'TWITCH', 'lowerarm_r', plus(upperarm_r=[(0, at([70], 0.12))], lowerarm_r=[(0, at([70], -0.25))]), mv),
            ('a hand that shakes 4 mm at 15 Hz', 'SHAKE', 'hand_r', plus(lowerarm_r=[(0, buzz(40, 60, 0.008))]), mv),
            ('a finger that flips for one frame', 'TWITCH', 'index_03_r', plus(index_02_r=[(0, at([33], 0.6))]), mv),
            ('hips that shake 3 mm while somebody stops', 'SHAKE', 'pelvis', life, {'pelvis': mv['pelvis'] + buzz(30, 52, 0.0015)[:, None] * [0, 1, 0]}),
            ('an arm that is somewhere else from one frame to the next', 'POP', 'lowerarm_r', plus(upperarm_r=[(0, np.where(np.arange(N) >= 80, 0.05, 0.0))]), mv)):
        T = shot(turns, moves); ev = hard(T); P = T.people['you']; hit = [e for e in ev if e['kind'] == kind and e['part'].endswith(part)]; was = P.p.copy(); out, left = J.fix(T); d = np.linalg.norm(P.p - was, axis=2) * 1000
        want('found: ' + name, hit, '%.1f px' % hit[0]['px'] if hit else ev[:2]); want('  repaired, nothing left', not left and hard(T) == [], hard(T)[:2])
        far = [f for f in range(N) if all(abs(f - g) > 14 for e in ev for g in range(e['a'], e['b'] + 1))]; other = [i for n, i in ix.items() if n.endswith('_l')]
        want('  the rest of the shot is as it was, the other side too', d[far].max() < 1e-3 and (part == 'pelvis' or d[:, other].max() < 1e-3), '%.3f mm' % d[far].max())
        true = np.linalg.norm(P.p[:, [ix['hand_r'], ix['lowerarm_r']]] - T0.p[:, [ix['hand_r'], ix['lowerarm_r']]], axis=2).max() * 1000
        if kind != 'POP': want('  the arm is back where it should have been', true < 6.0, 'off by %.1f mm at most' % true)
    late = lambda v: [(1, np.where(np.arange(N) >= 80, v, 0.0))]; T = shot(plus(hand_r=late(2.2)), mv); ev = hard(T); left = J.fix(T)[1]; px = max([e['px'] for e in ev] or [0])
    want('a hand that spins round on its place in one frame: repaired however far it spins', px > J.BIG_PX and not left and hard(T) == [], '%.0f px' % px)
    push = np.where((np.arange(N) >= 60) & (np.arange(N) < 75), 0.025, 0.0)[:, None]; T = shot(life, {**mv, 'clavicle_r': push * [1, 0, 0]}); ev = hard(T); P = T.people['you']; h = P.p[:, ix['hand_r']].copy(); out, left = J.fix(T); rec = out['people'].get('you', {}).get('clavicle_r', {})
    want('a shoulder that is pushed 25 mm forward in one frame, and back: repaired, its place is stored too', any(e['part'] == 'at upperarm_r' for e in ev) and not left and hard(T) == [] and len(rec.get('60', [])) == 7, hard(T)[:2])
    late_hand = plus(upperarm_r=[(1, -0.9 * J.ease((np.arange(N) - 48) / 13.0))]); T = shot(late_hand, {**mv, 'clavicle_r': push * [1, 0, 0]}); P = T.people['you']; s0 = J.steps(P.p[:, ix['hand_r']])[59]; J.fix(T); s1 = J.steps(P.p[:, ix['hand_r']])[59]
    want('  a hand that hops along with it while it reaches out goes the same soft way', hard(T) == [] and s0 > 0.015 and s1 < 0.011, '%.0f mm in one frame before, %.0f after' % (1000 * s0, 1000 * s1))
    arm = plus(upperarm_r=[(0, buzz(40, 70, 0.06))], hand_r=[(1, 0.6 + 0 * t)]); T = shot(arm, mv); T.m.update(limits=dict(flex=65.0, ext=55.0, radial=18.0, ulnar=28.0, twist=45.0), wrists={'you': {'r': [1.0, 0, 0, 0]}}); P = T.people['you']
    i = ix['hand_r']; P.touched = np.zeros((N, len(NAMES)), bool); P.touched[50:62, i] = True; bump = np.zeros(N); bump[50:62] = 0.35 * np.sin(np.linspace(0, math.pi, 12)); P.lq[:, i] = J.qmul(P.lq[:, i], about(1, bump)); past = lambda: J.wrist(P.lq[:, i], 'r', T.m['limits'])[1]
    a = past().max(); J.ease_wrists(T, P); turn = np.degrees(2 * np.arctan2(P.lq[:, i, 2], P.lq[:, i, 0])); far = np.r_[0:36, 76:N]
    want('a repair that rolls a wrist past its limit: the hand gives way, softly, and nowhere else', a > 5 and past().max() < 0.1 and np.abs(np.diff(turn)).max() < 6 and np.abs(turn[far] - math.degrees(0.6)).max() < 0.01, 'was %.1f degrees past, now %.1f, %.1f degrees in one frame at most' % (a, past().max(), np.abs(np.diff(turn)).max()))
    def held(twist, more): T = shot(plus(hand_r=[(1, twist + more)]), mv); T.m.update(limits=dict(flex=65.0, ext=55.0, radial=18.0, ulnar=28.0, twist=45.0), wrists={'you': {'r': [1.0, 0, 0, 0]}}); return T, T.people['you']
    roll = lambda P: np.degrees(2 * np.arctan2(P.lq[:, i, 2], P.lq[:, i, 0]))
    T, P = held(1.05, 0 * t); P.touched = np.zeros((N, len(NAMES)), bool); P.touched[40:80, i] = True; P.lq[:, i] = J.qmul(P.lq[:, i], about(1, np.where(P.touched[:, i], math.radians(1), 0.0))); J.ease_wrists(T, P)
    want('a hand that the video itself holds 15 degrees past the limit: only what the repair added goes', np.abs(roll(P) - math.degrees(1.05)).max() < 1.1, 'moved %.1f degrees' % np.abs(roll(P) - math.degrees(1.05)).max())
    T, P = held(1.0, at([60], -0.3)); J.fix(T); want('  and a flick of such a hand is repaired without a new dip', np.abs(roll(P) - math.degrees(1.0)).max() < 0.5 and hard(T) == [], '%.1f degrees off' % np.abs(roll(P) - math.degrees(1.0)).max())
    T = shot(plus(upperarm_r=late(1.2), hand_r=late(2.2)), mv); was = T.people['you'].q.copy(); ev = hard(T); out = J.fix(T)[0]; want('an arm that is put somewhere else on purpose, its hand turned too: shown, left alone', ev and not out['people'] and np.abs(T.people['you'].q - was).max() < 1e-6, [(e['part'], e['px']) for e in ev][:3])
    box = np.stack([0.3 * J.ease((t - 1) / 0.5), buzz(80, 95, 0.004), 0 * t], 1); T = shot(life, mv, box=box); ev = hard(T); out = {'people': {}, 'things': {}}; left = []; J.fix_things(T, out, left)
    want('a box that is put down quickly and shakes later: only the shake is found', ev and all(e['a'] >= 78 for e in ev), ev[:1]); want('  repaired on the box, the label rides along', list(out['things']) == ['box'] and hard(T) == [] and not left, (list(out['things']), left[:2]))
    T = shot(life, mv, box=np.stack([0 * t, buzz(100, N, 0.004), 0 * t], 1)); out = {'people': {}, 'things': {}}; J.fix_things(T, out, []); want('a shake up to the last frame: the file knows where the blur of the last frame goes', '%d+' % (N - 1) in out['things']['box'])
    T = shot(life, {'pelvis': mv['pelvis'] + buzz(70, 96, 0.004)[:, None] * [0, 0, 1]}); T.cut[80] = True; rec = J.fix(T)[0]['people']['you']['pelvis']
    want('hips that only shift: stored, and nothing runs over a cut', '75' in rec and '79+' in rec and hard(T) == [], hard(T)[:2])
    T = shot(life, mv, cam=np.stack([0 * t, buzz(20, 40, 0.003), 0 * t], 1)); want('a camera that shakes is found', any(e['who'] == 'camera' for e in hard(T)))
    sway = {'spine_01': [(0, 0.10 * np.sin(2 * math.pi * 0.8 * t))]}; want('somebody who stands and rocks is shown, not flagged', [e['kind'] for e in shot(sway).find()] == ['RESTLESS'], shot(sway).find()[:2])
    want('somebody who stands and breathes is not', shot({'spine_01': [(0, 0.01 * np.sin(2 * math.pi * 0.3 * t))]}).find() == [])

SHOTS = '''
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lkit import *
kit.configure(dur=2.0, workdir=HERE, seed=3); TL['shot_list'] = [('one', 0.0, 2.0)]; R = {'one': ('one', 'main')}
import lkit; from mathutils import Euler, Quaternion
def build(ids, mblur):
    base16(mblur); d = bpy.data.armatures.new('you'); a = bpy.data.objects.new('you', d); bpy.context.scene.collection.objects.link(a); bpy.context.view_layer.objects.active = a; bpy.ops.object.mode_set(mode='EDIT')
    for n, up, h, t in (('root', None, (0, 0, 0), (0, 0, .2)), ('pelvis', 'root', (0, 0, 1), (0, 0, 1.1)), ('clavicle_r', 'pelvis', (0, 0, 1.5), (-.1, 0, 1.5)), ('upperarm_r', 'clavicle_r', (-.2, 0, 1.5), (-.2, 0, 1.2)), ('lowerarm_r', 'upperarm_r', (-.2, 0, 1.2), (-.2, -.05, .95)), ('hand_r', 'lowerarm_r', (-.2, -.05, .95), (-.2, -.05, .85))):
        b = d.edit_bones.new(n); b.head, b.tail = h, t; b.parent = d.edit_bones[up] if up else None
    bpy.ops.object.mode_set(mode='OBJECT'); r = bpy.data.objects.new('you_root', None); bpy.context.scene.collection.objects.link(r); a.parent = r; S['you'] = {'arm': a, 'root': r, 'own': []}
    bpy.ops.mesh.primitive_cube_add(size=.2, location=(.4, 0, 1.2)); S['box'] = bpy.context.active_object; S['box'].name = 'box'
def pose(scene, *a):
    f = scene.frame_current_final; pb = S['you']['arm'].pose.bones; k = 1.0 if 30 <= f < 31 else 0.0; c = scene.camera; c.location = (0, -3, 1.2); c.rotation_euler = (math.pi / 2, 0, 0)
    for n, e in (('upperarm_r', (0.01 * f, 0, 0.2 * k)), ('lowerarm_r', (0.3, 0, -0.4 * k))): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = Euler(e).to_quaternion()
    S['box'].location = (.4 + .005 * f, 0, 1.2 + (.01 * (-1) ** int(f) if 10 <= f < 24 else 0))
def seen(sc, *a):
    S['you']['arm'].update_tag(); bpy.context.view_layer.update(); w = S['you']['arm'].matrix_world @ S['you']['arm'].pose.bones['lowerarm_r'].matrix
    print('SEEN %.2f %.5f %.5f %.5f %.5f' % (sc.frame_current_final, *w.translation, S['box'].matrix_world.translation.z), flush=True)
lkit.FRAME_CHECKS.append(lambda rid, t: seen(bpy.context.scene))
run_long(build, pose, R, HERE)
'''
def in_scene():
    B = os.path.join(TMP, 'reels', 'x', 'blender'); os.makedirs(B); os.symlink(os.path.realpath(os.path.join(HERE, '..', '..')), os.path.join(TMP, 'pipeline3d')); open(os.path.join(B, 'shots.py'), 'w').write(SHOTS); py = J.blender_python(); env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env['PYTHONPATH'] = os.pathsep.join(os.path.join(TMP, 'pipeline3d', d) for d in ('longform', 'blender', 'humans')); run = lambda *a, **k: subprocess.run([py, *a], cwd=B, env={**env, **k}, capture_output=True, text=True); jit = lambda m: run(os.path.join(TMP, 'pipeline3d', 'humans', 'jitter.py'), m, os.path.join(TMP, 'reels', 'x'))
    def film(**k):
        r = run('shots.py', '--', 'check', '10', '1', 'one', CHECK_STEP='1', **k); v = {float(l.split()[1]): np.array([float(x) for x in l.split()[2:]]) for l in r.stdout.splitlines() if l.startswith('SEEN')}
        if len(v) < 60: print(r.stdout[-1500:], r.stderr[-1500:])
        return np.array([v[f] for f in sorted(v)])
    r = jit('check'); want('check finds the elbow and the box', r.returncode == 1 and 'lowerarm_r, frame 30 ' in r.stdout and 'box' in r.stdout, r.stdout[-600:] + r.stderr[-600:] if r.returncode != 1 else '')
    r = jit('fix'); want('fix repairs both on the posed scene', r.returncode == 0 and os.path.exists(os.path.join(B, 'steady.json')), r.stdout[-900:] + r.stderr[-900:] if r.returncode else ''); want('check is clean with the file', jit('check').returncode == 0)
    a, b = film(LKIT_STEADY='0'), film(); d = np.abs(a - b); e = np.linalg.norm(a[:, :3] - b[:, :3], axis=1)
    want('the runner poses the repaired frames', e[30] > 0.03 and d[10:24, 3].max() > 0.006, 'elbow moved %.0f mm in frame 30, the box up to %.0f mm' % (1000 * e[30], 1000 * d[:, 3].max()))
    want('  and every other frame as before', e[[f for f in range(60) if abs(f - 30) > 1]].max() < 1e-4 and d[36:, 3].max() < 1e-4 and d[:5, 3].max() < 1e-4, '%.5f %.5f' % (e[[f for f in range(60) if abs(f - 30) > 1]].max(), d[36:, 3].max()))
    s = open(os.path.join(B, 'shots.py')).read(); open(os.path.join(B, 'shots.py'), 'w').write(s.replace('base16(mblur);', "base16(mblur); bpy.data.objects.new('you', None); bpy.data.objects.new('box', None);"))
    r = jit('check'); want('  also when Blender numbers the names another way', r.returncode == 0, r.stdout[-500:] + r.stderr[-300:] if r.returncode else '')
    ahead = 'AT = []\ndef pose(scene, *a):\n    f = AT[0] if AT else scene.frame_current_final\n    if not AT: AT.append((f + 40) % 60); pose(scene); AT.clear()\n   '
    open(os.path.join(B, 'shots.py'), 'w').write(s.replace('def pose(scene, *a):\n    f = scene.frame_current_final;', ahead).replace('run_long(', "import jitter; pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id'))\nrun_long("))
    r = jit('check'); want('  also when each frame first runs through another moment of the shot', r.returncode == 0 and 'AT = []' in open(os.path.join(B, 'shots.py')).read(), r.stdout[-500:] + r.stderr[-300:] if r.returncode else '')
    open(os.path.join(B, 'shots.py'), 'w').write(s.replace('0.01 * f, 0, 0.2 * k', '0.01 * f + 0.5, 0, 0.2 * k')); r = jit('check'); want('a file from before a new pose is refused', r.returncode == 1 and 'run jitter.py fix again' in r.stdout.replace('Run', 'run'), r.stdout[-300:])
    os.remove(os.path.join(B, 'steady.json')); wall = "S['box'].name = 'box'; bpy.ops.mesh.primitive_cube_add(size=.6, location=(-.4, -.8, 1.2)); w = bpy.context.active_object"
    open(os.path.join(B, 'shots.py'), 'w').write(s.replace("S['box'].name = 'box'", wall)); r = jit('check'); want('an elbow behind a wall is left alone', r.returncode == 1 and 'lowerarm_r' not in r.stdout and 'box' in r.stdout, r.stdout[-500:] + r.stderr[-300:] if 'lowerarm_r' in r.stdout or r.returncode != 1 else '')
    open(os.path.join(B, 'shots.py'), 'w').write(s.replace("S['box'].name = 'box'", wall + "; m = bpy.data.materials.new('g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1; w.data.materials.append(m)")); r = jit('check'); want('  behind glass it is found', 'lowerarm_r, frame 30 ' in r.stdout, r.stdout[-500:] if 'lowerarm_r' not in r.stdout else '')
    skinned = "S['box'].name = 'box'; k = S['box'].copy(); k.data = k.data.copy(); k.name = 'skin'; bpy.context.scene.collection.objects.link(k); k.modifiers.new('skin', 'ARMATURE').object = a; S['skin'] = k"
    reads = "(0.3, 0, -0.4 * k * awake())"; awake = "def awake(): %sreturn float(S['skin'].modifiers[0].show_viewport)\ndef pose(scene, *a):"
    for what, how in (('the skin rests while the bones are measured, and a pose that asks for the scene wakes it', 'bpy.context.evaluated_depsgraph_get(); '), ('  so does one that brings its own bpy', 'import bpy as b; b.context.evaluated_depsgraph_get(); '), ('  one that reads it another way is caught, not measured wrongly', '')):
        open(os.path.join(B, 'shots.py'), 'w').write(s.replace("S['box'].name = 'box'", skinned).replace('def pose(scene, *a):', awake % how).replace('(0.3, 0, -0.4 * k)', reads if how else '(0.3, 0, 0.2 * awake())'))
        r = jit('check'); want(what, 'lowerarm_r, frame 30 ' in r.stdout if how else 'NOT CHECKED' in r.stdout and 'without the skin' in r.stdout, r.stdout[-500:] + r.stderr[-300:])
    open(os.path.join(B, 'shots.py'), 'w').write(s.replace("S['box'].name = 'box'", skinned).replace('def pose(scene, *a):', 'H = {}\ndef pose(scene, *a):\n    n = H[scene.frame_current] = H.get(scene.frame_current, 0) + 1').replace("S['box'].location = (.4", "S['box'].location = (.4 + (.005 if n > 1 else 0)"))
    r = jit('check'); want('  one that goes on from where it ended last time is not', 'NOT CHECKED' not in r.stdout and 'lowerarm_r, frame 30 ' in r.stdout, r.stdout[-500:] + r.stderr[-300:])
    kept = "H = {}\ndef awake(): H[0] = H.get(0) or S['skin'].modifiers[0].show_viewport; return float(H[0])\ndef pose(scene, *a):"
    open(os.path.join(B, 'shots.py'), 'w').write(s.replace("S['box'].name = 'box'", skinned).replace('def pose(scene, *a):', kept).replace('(0.3, 0, -0.4 * k)', '(0.3, 0, 0.2 * awake())')); r = jit('check')
    want('  one that reads the skin and then holds on to the answer is caught too', 'NOT CHECKED' in r.stdout and 'without the skin' in r.stdout, r.stdout[-300:] + r.stderr[-300:])
    open(os.path.join(B, 'shots.py'), 'w').write(s.replace('def pose(scene, *a):', "def pose(scene, *a):\n    assert 'look=1' in sys.argv"))
    want('look=1 reaches shots.py', 'the pose failed' in jit('check').stdout and 'the pose failed' not in run(os.path.join(HERE, '..', 'jitter.py'), 'check', os.path.join(TMP, 'reels', 'x'), 'look=1').stdout)

def real(folder):
    import act, glob; tot = n = 0; bad = []
    for f in sorted(glob.glob(os.path.join(folder, '*.glb'))):
        m = act.convert(f); T = {'at ' + k: p * 900 for k, p in m.pos.items()}; n += 1; tot += m.n / act.FPS
        for k, q in m.q.items(): r = 1000 * J.LEVER.get(k, 0.04); T['turn ' + k] = np.concatenate([J.qrot(q, np.tile(a, (len(q), 1))) for a in np.eye(3)[:2]], 1) * r
        for k, d in m.d.items(): T['dir ' + k] = d * (40 if 'palm' in k else 90 if 'hand' in k else 260)
        ev = [dict(who=os.path.basename(f)[:-4], part=k, kind=e[0], px=e[1], a=e[2], b=e[3]) for k, x in T.items() for e in J.events(x[::act.FPS // 30], np.ones(len(x[::act.FPS // 30]), bool), J.FIX, J.slowest(k))]; bad += J.grouped(ev)
    print('\n'.join(J.lines(bad))); want('real people: %d clips, %.1f minutes, 1 px = 1 mm: at most one find a minute (flaws of the recording)' % (n, tot / 60), n and len(bad) <= tot / 60 + 1, '%d finds' % len(bad))

a = sys.argv[1:]; in_scene() if a[:1] == ['scene'] else real(a[1]) if a[:1] == ['real'] else made_up()
print('JITTERTEST', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
