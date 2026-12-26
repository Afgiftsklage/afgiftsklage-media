#!/usr/bin/env python3
"""ready.py: may this video go to the PC queue? ONE command, one answer. Guide: READY.md.

  python3 pipeline3d/ready.py reels/26-boernebillet            checks the last commit, writes reels/26-boernebillet/READY.json
  python3 pipeline3d/ready.py --verify reels/26-boernebillet [commit]      is there a PASS, and is it for this commit?
  flags: --ids a,b (a part: never a PASS), --jobs N, --brief <file>, --commit <sha>, --keep (leave the work folder)

It checks the COMMIT, not your folder: the files are taken out into a temporary worktree, as the PC will get them.
Exit code 0 = PASS, 1 = FAIL, 2 = the check itself could not run. Cloud only (bpy, numpy, Pillow). It renders small stills
on the CPU and never touches the video's branch, its out/ folder or the PC queue."""
import argparse, collections, datetime, fnmatch, glob, hashlib, json, os, re, shutil, signal, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
CHECKS = collections.OrderedDict((
    ('pose', 'every frame poses without an error (and the video\'s own FRAME_CHECKS)'), ('first', 'the first frame of a shot is posed like the ones after it'),
    ('files', 'every texture, photo and picture the scene asks for is there'),
    ('camera', 'one move per shot, no jolt, no roll (cam.check + audit.py)'), ('joints', 'no joint jumps in one frame'), ('turns', 'no bone spins in one frame'),
    ('fingers', 'no finger jumps (checks.Steady)'), ('jitter', 'nobody and nothing shakes, twitches or pops (humans/jitter.py)'), ('limits', 'no joint past what a body can do (limits.check)'), ('arms', 'no arm through a body or a thing (checks.arm_through)'),
    ('clothes', 'no shoe or waistband through the cloth over it (checks.layer_poke)'), ('cuffs', 'no skin through a sleeve (checks.cuff_poke)'), ('clip', 'nobody passes through the set or a prop'),
    ('blur', 'enough blur steps in every frame (blursteps.py against what the video\'s own runner plans)'), ('edges', 'first and last frames of a shot: not black, empty or stale'),
    ('faces', 'eyes lit, lens right for the size of the face'), ('text', 'no text cut off on a texture'), ('brief', 'the PC brief has the lines the PC needs'),
    ('faults', 'every row of KIT-FAULTS.md is fixed in this kit, checked here, or looked at by name')))
MUST = 'pose files blur edges brief'.split()       # never waived: when one of these can't run there is no PASS
# kinds that a sound video has too: (check, end of the find, the size in its text, below this it is a warning and not a FAIL, why)
MILD = (('camera', 'camera jolt', r'jerks (\d+) mm', 20, 'a dive that eases out after a cut'), ('fingers', '', r'jumps (\d+) mm', 10, 'a living finger moves that fast'),
        ('arms', ('>body', '>leg_l', '>leg_r'), r'is (\d+) mm', 40, 'a sleeve pressed against his own clothes'))
SOLVED = 'SEQMB_SUB SEQMB_MAX SEQMB_PX SEQMB_ONCE LKIT_SUBS'.split()       # what the brief says about the steps, for the plan

# ---------------------------------------------------------------- the scene pass: runs inside Blender, one shot per process
def paths(args):
    here = p = os.getcwd()
    while not os.path.isdir(os.path.join(p, 'pipeline3d')) and os.path.dirname(p) != p: p = os.path.dirname(p)
    sys.argv = ['shots.py', '--'] + args; sys.path[:0] = [here] + [os.path.join(p, 'pipeline3d', d) for d in ('longform', 'blender', 'humans', 'props')]; return here

def shots(here, hook):
    """runs shots.py and calls hook(lkit, its run_long) just before the statement that calls run_long. Not earlier: a video may bring its
    own version of lkit (subs.py), and that must be the one that is checked"""
    import ast; p = os.path.join(here, 'shots.py'); t = ast.parse(open(p, encoding='utf-8').read(), p)
    calls = lambda n: any(isinstance(x, ast.Call) and getattr(x.func, 'attr', getattr(x.func, 'id', '')) == 'run_long' for x in ast.walk(n))
    k = next((i for i, n in enumerate(t.body) if calls(n)), None)
    if k is None: raise SystemExit('Error: shots.py never called lkit.run_long')
    G = {'__name__': '__main__', '__file__': p, '__builtins__': __builtins__}
    def ready_hook():
        import lkit; new = hook(lkit, lkit.run_long); lkit.run_long = new
        if 'run_long' in G: G['run_long'] = new
    G['ready_hook'] = ready_hook; t.body.insert(k, ast.fix_missing_locations(ast.copy_location(ast.parse('ready_hook()').body[0], t.body[k])))
    exec(compile(t, p, 'exec'), G)

def runner(work, args):
    """the video's own runner, but out/, frames/ and its logs go to <work>, so that several can run at once"""
    shots(paths(args), lambda lkit, true: lambda build, pose, renders, workdir: true(build, pose, renders, work))

def scene(rid, work):
    """every frame of one shot, posed once and measured while the runner's own clip check walks through it; the fast frames once more
    at the end of their shutter; everything measured goes to <work>/scene.json"""
    here = paths(['clip', '10', '1', rid]); import math, traceback, bpy
    from bpy_extras.object_utils import world_to_camera_view
    def own(name):          # main's own newest measure, whatever kit the video is on
        import importlib.util as u
        f = [os.path.join(HERE, d, name + '.py') for d in ('longform', 'humans')]; s = u.spec_from_file_location('ready_' + name, next(x for x in f if os.path.exists(x)))
        m = u.module_from_spec(s); s.loader.exec_module(m); return m
    blur, checks, jitter = own('blursteps'), own('checks'), own('jitter'); R = {'rid': rid, 'cam': {}, 'joints': {}, 'need': {}, 'inside': {}, 'bad': [], 'not': {}, 'track': {'fr': [], 'cam': [], 'obj': {}}}
    bad = lambda check, f, what, text: R['bad'].append([check, f, what, text])
    lost = {}
    def hook(lkit_, true_):
        nonlocal lkit, true, kit; import kit as kit_; lkit, true, kit = lkit_, true_, kit_
        try:                 # look.asset answers None for a file that isn't there, and the surface quietly goes flat
            import look; there = look.asset
            def asset(rel):
                p = there(rel)
                if p is None and rel: lost[rel] = 1
                return p
            look.asset = asset
        except Exception: pass
        return run
    lkit = true = kit = None
    def run(build, solve, renders, workdir):
        G = sys._getframe(1).f_globals; sc = bpy.context.scene; R['ids'] = list(renders); f0, f1 = (int(round(x * FPS)) for x in lkit.shot(renders[rid][0])); R['f'] = [f0, f1]
        R['settled'] = hasattr(lkit, 'settled'); pose = lkit.settled(solve) if R['settled'] else solve; pose = lkit.steadied(pose, here) if hasattr(lkit, 'steadied') else pose; go = {'next': f0}
        def seen(sc_):        # the clip check asks for every 2nd frame: the ones between are taken on the way
            bpy.app.handlers.frame_change_pre.clear(); f = sc.frame_current
            if go['next'] == f0 and 'see' not in go: go['see'] = measure(G, sc, pose, renders, f0, f1)
            if f < go['next']: pose(sc); return
            while go['next'] <= f: go['see'](go['next']); go['next'] += 1
        try: true(build, seen, renders, work)
        except SystemExit: pass
        if kit.LOG.get('EXC') or not os.path.exists(work + '/clip.json'): R['not']['clip'] = str(kit.LOG.get('EXC') or 'no clip.json').strip().splitlines()[-1][:160]
        if 'see' not in go: raise SystemExit('Error: ' + R['not'].get('clip', 'the runner posed nothing'))
        while go['next'] < f1: go['see'](go['next']); go['next'] += 1
        go['see'](None)
    def measure(G, sc, pose, renders, f0, f1):
        sc.render.resolution_percentage = 100; people = []; seen = set()
        def find(x, d):       # the people the shots built, whether or not the video lists them in lkit.FIGURES
            if id(x) in seen or d > 4: return
            seen.add(id(x))
            if isinstance(x, dict):
                if getattr(x.get('arm'), 'type', '') == 'ARMATURE' and 'root' in x: people.append(x); return
                for v in list(x.values()): find(v, d + 1)
            elif isinstance(x, (list, tuple)):
                for v in x[:200]: find(v, d + 1)
        find(getattr(lkit, 'FIGURES', []), 0); find(lkit.S, 0)
        for k, v in list(G.items()):
            if isinstance(v, (dict, list)) and not k.startswith('__') and k not in ('M', 'K'): find(v, 1)
        steady = checks.Steady(fps=FPS); BONES = R['bones'] = ['pelvis', 'head'] + [n + s for n in ('hand', 'lowerarm', 'upperarm', 'foot') for s in ('_l', '_r')]
        track = [o for o in bpy.data.objects if o.type in ('MESH', 'EMPTY') and (o.parent is None or any(k in o.name for k in ('_hand', '_ph', '_head', '_body', 'card')))]
        def at(f, s=0.0, look=True):
            sc.frame_set(f, subframe=s)
            try: pose(sc)
            except Exception:
                if look: e = traceback.format_exc().strip().splitlines(); bad('pose', f, e[-1][:80], e[-1] + ' @ ' + [x for x in e if 'line' in x][-1].strip())
            bpy.context.view_layer.update()
        def here_(P): return not P['root'].hide_render and P['root'].matrix_world.translation.z > -20 and max(P['root'].matrix_world.to_scale()) > 0.05
        def bones(P):
            W, pb, o = P['arm'].matrix_world, P['arm'].pose.bones, []
            for n in BONES:
                m = W @ pb[n].matrix; v = world_to_camera_view(sc, sc.camera, m.translation)
                o.append([round(x, 5) for x in (*m.translation, *m.to_quaternion())] + [round(v.z, 3), int(v.z > 0 and -0.05 < v.x < 1.05 and -0.05 < v.y < 1.05)])
            return o
        name = lambda P: P['root'].name
        def guard(check, fn):
            if check in R['not']: return
            try: fn()
            except Exception: R['not'][check] = traceback.format_exc().strip().splitlines()[-1][:160]
        ang = lambda p, q: math.degrees(p.to_quaternion().rotation_difference(q.to_quaternion()).angle)
        fast = []; was = {}; shake = jitter.Recorder(sc, people, rid, f0, f1 - f0)
        def frame(f):
            i = f - f0; at(f)
            if i == 0:        # a new process: does the first pose equal the second? (a kit with lkit.settled poses it twice itself)
                once = {name(P): bones(P) for P in people if here_(P)}; at(f)
                if not R['settled']:
                    for P in people:
                        if here_(P) and name(P) in once:
                            for n, p, q in zip(BONES, once[name(P)], bones(P)):
                                d = 1000 * math.dist(p[:3], q[:3]); t = math.degrees(2 * math.acos(min(1, abs(sum(x * y for x, y in zip(p[3:7], q[3:7]))))))
                                if q[8] and (d > 15 or t > 8): bad('first', f, '%s %s' % (name(P), n), '%s: %s stands %.0f mm and %.0f degrees off in the first frame a process renders' % (name(P), n, d, t))
            guard('jitter', lambda: shake.add(f)); cam = sc.camera; mw = cam.matrix_world.copy(); q = mw.to_quaternion(); V = lkit.Vector
            R['cam'][f] = [round(x, 5) for x in (*mw.translation, *(q @ V((0, 0, -1))), *(q @ V((0, 1, 0))), cam.data.lens)]
            T = R['track']; T['fr'].append(f); T['cam'].append(R['cam'][f][:6] + [cam.data.lens])
            for o in track:
                w = o.matrix_world.translation
                if w.z < -20 or o.hide_render: continue
                v = world_to_camera_view(sc, cam, w)
                if v.z > 0 and -0.2 < v.x < 1.2 and -0.2 < v.y < 1.2: T['obj'].setdefault(o.name, {})[i] = [round(v.x * sc.render.resolution_x, 2), round(v.y * sc.render.resolution_y, 2), round(v.z, 3), round(w.z, 4)]
            now = [P for P in people if here_(P)]
            if i % 12 == 0:        # a person the search above did not find would be skipped by every check of people
                known = {P['arm'].name for P in people}
                for o in sc.objects:
                    if o.type == 'ARMATURE' and o.name not in known and not o.hide_render and o.matrix_world.translation.z > -20 and all(b in o.pose.bones for b in ('pelvis', 'lowerarm_l')): R.setdefault('missed', {})[o.name] = f
            for P in now: guard('joints', lambda: R['joints'].setdefault(name(P), {}).__setitem__(f, bones(P))); guard('fingers', lambda: steady.add(P, f))
            for fc in getattr(lkit, 'FRAME_CHECKS', []):
                try: fc(rid, f / FPS)
                except Exception as e: bad('pose', f, 'FRAME_CHECKS ' + str(e)[:60], str(e)[:200])
            if i % 3 == 0:
                def lim():
                    import limits
                    for P in now:
                        for n, w in limits.check(P)['joints'].items(): bad('limits', f, '%s %s' % (name(P), n), '%s: %s %s' % (name(P), n, w))
                guard('limits', lim)
            if i % 6 == 0:
                for P in now:
                    if P.get('cuff_skin'):
                        def cuff():
                            n = checks.cuff_poke(P, cam=cam, scene=sc)[1]
                            if n >= 3: bad('cuffs', f, name(P), '%s: forearm skin shows through the sleeve (%d points)' % (name(P), n))
                        guard('cuffs', cuff)
            if i % 12 == 0:
                close = [P for P in now if f in R['joints'].get(name(P), {}) and any(b[8] for b in R['joints'][name(P)][f])]
                for P in close:
                    def through():
                        J = dict(zip(BONES, R['joints'][name(P)][f])); sides = tuple(s for s in 'lr' if J['hand_' + s][8] or J['lowerarm_' + s][8])
                        near = [Q for Q in now if Q is not P and (Q['root'].matrix_world.translation - P['root'].matrix_world.translation).length < 1.3]
                        for (s, w), mm in checks.arm_through(P, near, sides=sides)['hits'].items():
                            px = mm / 1000 * sc.render.resolution_y / (max(0.05, J['hand_' + s][7]) * 2 * math.tan(cam.data.angle_y / 2))
                            if mm > 20 and px > 25: bad('arms', f, '%s %s>%s' % (name(P), s, w), '%s: arm %s is %.0f mm inside %s (%.0f px)' % (name(P), s, mm, w, px))
                    if sides_ok(P): guard('arms', through)
                    def cloth():
                        if not any(o.vertex_groups.get('afk_tuck_pull') for o in P['own']): R.setdefault('untucked', {}).setdefault(name(P), f); return
                        for g, n in checks.layer_poke(P, cam, scene=sc).items():
                            if n >= 3: bad('clothes', f, '%s %s' % (name(P), g), '%s: %s shows through the cloth over it (%d points)' % (name(P), g, n))
                    guard('clothes', cloth)
            # what the blur needs. From this frame to the next first (no extra pose): when little moves, two steps do. The rest: below
            def steps():
                if was: blur.JUMP = 1.5; px, who = blur.moved(sc, was['A']); blur.JUMP = 0.5; R['need'][f - 1] = [round(0.35 * px, 1), who, 0]; px > 6 and fast.append(f - 1)
                was['A'] = blur.start(sc)
            guard('blur', steps)
        def shutter(f):       # from the frame to the end of its shutter (0.35 of a frame, as in the runner)
            at(f); A = blur.start(sc); mw = sc.camera.matrix_world.copy(); at(f, 0.35, look=False); px, who = blur.moved(sc, A); m1 = sc.camera.matrix_world.copy(); one = 0
            far = lambda p, q: max((q.translation - p.translation).length / 0.4, ang(p, q) / 3.0)
            if far(mw, m1) > 1.0:      # a cut inside the shutter goes in one step, a whip in even ones
                ms = [mw]
                for k in range(1, 6): at(f, 0.35 * k / 6, look=False); ms.append(sc.camera.matrix_world.copy())
                st = [far(p, q) for p, q in zip(ms, ms[1:] + [m1])]; one = int(max(st) > 0.6 * sum(st))
            R['need'][f] = [round(px, 1), who, one]
        def see(f):
            if f is not None: return frame(f)
            for f in fast + [f1 - 1]: guard('blur', lambda: shutter(f))
            end()
        def end():
            r = steady.report(top=10 ** 6)
            for mm, fig, side, digit, f, kind in r['worst']:
                if any(b[8] for g in (f - 1, f) for n, b in zip(BONES, R['joints'].get(fig, {}).get(g, [])) if n in ('hand_' + side, 'lowerarm_' + side)): bad('fingers', f, '%s %s %s' % (fig, side, digit), '%s: %s %s jumps %.0f mm in one frame' % (fig, 'left' if side == 'l' else 'right', digit, mm))
            def shaking():
                shake.save(work + '/jitter.npz')
                for e in jitter.grouped(jitter.Take(work + '/jitter.npz').find()):
                    s = '%s %s: %s of %.1f px%s' % (e['who'], e['part'], e['kind'], e['px'], ', frames %d to %d' % (e['a'], e['b']) if e['b'] > e['a'] else '')
                    if e['kind'] in jitter.FIX: bad('jitter', e['a'], '%s %s' % (e['who'], e['part']), s + (' (jitter.py fix <video> %s repairs it)' % rid if e['kind'] != 'POP' or e['part'] not in ('thing', 'camera') else ' (swapped on purpose? then accept it)'))
                    elif e['part'] != 'thing': R.setdefault('looks', []).append('may be meant, look at %s frame %d: %s' % (rid, e['a'], s))
            guard('jitter', shaking)
            if not people:
                for k in ('joints', 'turns', 'fingers', 'limits', 'arms', 'clothes', 'cuffs', 'first', 'faces'): R['not'].pop(k, None)
            R['people'] = len(people); R['figures'] = len(getattr(lkit, 'FIGURES', [])); R['engine'] = sc.render.engine
            for k in ('joints', 'turns', 'fingers', 'limits', 'arms', 'clothes', 'cuffs', 'first', 'faces') if R.get('missed') else (): R['not'].setdefault(k, 'nobody found the figure %s: put what human.build() gives into lkit.FIGURES' % ', '.join(sorted(R['missed'])))
            for im in bpy.data.images:
                if im.source == 'FILE' and im.users and im.filepath and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath, library=im.library)): lost[im.filepath] = 1
            R['lost'] = sorted(lost)
            R['has'] = sorted({re.sub(r'[.\d]+$', '', o.name) for o in bpy.data.objects if o.type == 'MESH'} | {x.material.name for o in bpy.data.objects if o.type == 'MESH' for x in o.material_slots if x.material} | {o.name + ' (person)' for o in bpy.data.objects if o.type == 'ARMATURE'}
                              | {'afk_tuck' for o in bpy.data.objects if o.type == 'MESH' and o.vertex_groups.get('afk_tuck_pull')})
            if G.get('CAMS') is not None and rid == R['ids'][0]:
                import cam as CK
                def rules():
                    for l in CK.check(G['CAMS']).splitlines():
                        if 'FAIL' in l and not l.startswith('camera check'): bad('camera', f0, 'rule ' + re.sub(r'\d[\d.]*', '#', l.strip())[:70], l.strip())
                guard('camera', rules)
            S_ = lkit.settings_line(sc) if hasattr(lkit, 'settings_line') else {}
            R['settings'] = {k: str(S_[k]) for k in ('steady', 'alive', 'pro', 'cuffs', 'grips', 'humans', 'look', 'cabin', 'seats', 'subs') if k in S_}
        return see
    def sides_ok(P): return 'own' in P
    shots(here, hook)
    if 'f' not in R: raise SystemExit('Error: shots.py never called lkit.run_long')
    out = work + '/scene.json'; json.dump(R, open(out + '.part', 'w')); os.replace(out + '.part', out)

# ---------------------------------------------------------------- the driver
def git(*a, cwd=None, ok=False):
    r = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)
    if r.returncode and not ok: raise SystemExit2('git %s: %s' % (' '.join(a), r.stderr.strip()))
    return r.stdout.strip() if not r.returncode else None
class SystemExit2(Exception): pass
RUNNING = []

def faults(text):
    """the rows of KIT-FAULTS.md: id, fault, how it looks, found in, on main, check"""
    return [dict(zip(('id', 'fault', 'looks', 'found', 'main', 'check'), [c.strip() for c in l.strip().strip('|').split('|')])) for l in text.splitlines() if re.match(r'\|\s*KF-\d+', l)]

def same_picture(repo, a, b, video):
    """the PASS file itself and the reasons (ready.json, copied into it) may be committed on top: nothing else may differ"""
    if a == b: return True
    d = git('diff', '--name-only', a, b, '--', video, 'pipeline3d', cwd=repo, ok=True)
    return d is not None and all(os.path.dirname(x) == video.rstrip('/') and os.path.basename(x) in ('READY.json', 'ready.json') for x in d.split('\n') if x)

def verify(repo, video, commit):
    p = os.path.join(repo, video, 'READY.json')
    if not os.path.exists(p): print('NO PASS: %s has no READY.json. Run ready.py on it.' % video); return 1
    r = json.load(open(p)); c = git('rev-parse', commit, cwd=repo)
    if r.get('verdict') != 'PASS': print('NO PASS: the last run said %s for %s.' % (r.get('verdict'), r['commit'][:7])); return 1
    if not same_picture(repo, r['commit'], c, video): print('VOID: the PASS is for %s, this is %s. Run ready.py again.' % (r['commit'][:7], c[:7])); return 1
    print('PASS for %s. Waived: %s. Accepted: %d. %s' % (r['commit'][:7], ', '.join(r['waived']) or 'nothing', len(r['accepted']), r.get('expect', ''))); return 0

def brief_lines(text, new_runner, total):
    """what every PC brief must say (pc-queue checklist, 10-12 Dec, plus the blur, cut and sentinel lessons of 24 Dec 2026)"""
    t = text.lower(); need = [
        ('frames', r'(?<!\d)%s(?!\d)' % re.escape(str(total)), 'the number of frames, %d as the timeline has it' % total, re.sub(r'(?<=\d)[.,](?=\d{3})', '', t)),
        ('commit', r'claude/[\w./-]+|\b[0-9a-f]{7,40}\b', 'the branch or the commit to render', t), ('look gate', r'smoke|look gate', 'smoke stills to look at before the full render', t),
        ('sub', r'seqmb_sub\s*=\s*\d', 'SEQMB_SUB=2 (the fast set)', t), ('pngcomp', r'seqmb_pngcomp\s*=\s*0', 'SEQMB_PNGCOMP=0 (the fast set)', t),
        ('lighttree', r'speed_lighttree\s*=\s*0', 'SPEED_LIGHTTREE=0 (the fast set)', t), ('denoise', r'speed_denoise_gpu\s*=\s*1', 'SPEED_DENOISE_GPU=1 (the fast set)', t),
        ('blur line', r'subs on', 'the log must print "SUBS on", or the fast frames get double edges', t), ('first frames', r'first frame|kf-0?[23]\b', 'the first frame after every cut is among the stills to look at', t),
        ('optix', r'optix', 'the device must be OPTIX', t), ('progress', r'current\.json|status file|progress', 'how the PC shows its progress', t), ('resume', r'resum', 'a stopped run resumes', t),
        ('framediff', r'framediff', 'framediff on the finished frames', t), ('speech', r'speech check|whisper', 'the speech check before Mads sees it', t), ('stop', r'\bstop\b', 'when to stop and report', t)]
    if new_runner: need += [('expect', r'lkit_expect', 'LKIT_EXPECT (READY.json holds the finished line)', t), ('sentinel', r'sentinel', 'the sentinel step', t),
                            ('one shot per process', r'one (render )?(id|shot)[^.\n]{0,20}(per|a|at a) (process|blender|time)|per id|lkit_outdir', 'one shot per process for frames that stay (the background moves otherwise)', t)]
    return [(k, why) for k, pat, why, tx in need if not re.search(pat, tx)]

def python_with_bpy():
    for p in (os.environ.get('READY_PYTHON'), sys.executable, os.path.expanduser('~/bpyenv/bin/python')):
        if p and os.path.exists(p) and subprocess.run([p, '-c', 'import importlib.util as u,sys; sys.exit(not (u.find_spec("bpy") and u.find_spec("numpy") and u.find_spec("PIL")))']).returncode == 0: return p
    raise SystemExit2('no Python with bpy, numpy and Pillow (pipeline3d/setup-cloud.sh makes one)')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('verify_commit', nargs='?'); ap.add_argument('--verify', action='store_true'); ap.add_argument('--commit', default='HEAD')
    ap.add_argument('--ids'); ap.add_argument('--jobs', type=int); ap.add_argument('--brief'); ap.add_argument('--keep', action='store_true'); a = ap.parse_args()
    folder = os.path.abspath(a.video); repo = git('rev-parse', '--show-toplevel', cwd=folder if os.path.isdir(folder) else None); video = os.path.relpath(folder, repo)
    if a.verify: return verify(repo, video, a.verify_commit or 'HEAD')
    commit = git('rev-parse', a.commit + '^{commit}', cwd=repo)
    dirty = [l.split(None, 1)[1] for l in git('status', '--porcelain', '--', video, 'pipeline3d', cwd=repo).splitlines() if os.path.basename(l.strip('"')) not in ('READY.json', 'ready.json') and '__pycache__' not in l]
    if dirty and a.commit == 'HEAD': print('Not in the commit, so not checked and not on the PC: ' + ', '.join(dirty[:6]) + (' ...' if len(dirty) > 6 else ''))
    py = python_with_bpy(); notes = {}; p = os.path.join(folder, 'ready.json')
    if os.path.exists(p): notes = json.load(open(p))
    for part in ('accept', 'waive', 'looked'):
        for k, why in notes.get(part, {}).items():
            if len(str(why).split()) < 3: raise SystemExit2('ready.json: "%s" in %s needs a reason in words' % (k, part))
            if part == 'waive' and k in MUST: raise SystemExit2('ready.json: %s can\'t be waived: repair what stops it' % k)
            if part == 'waive' and k not in CHECKS: raise SystemExit2('ready.json: waive names no check: ' + k)
            if part == 'accept' and (k.split(' ')[0] not in CHECKS or len(k.split(' ')) < 3 or '*' in ' '.join(k.split(' ')[:2])): raise SystemExit2('ready.json: accept needs "<check> <shot> <what>": ' + k)
    # the work folder is named by all that decides its content, so a run that was stopped goes on where it was
    own = ''.join(open(os.path.join(HERE, x)).read() for x in ('longform/blursteps.py', 'humans/checks.py', 'humans/jitter.py')) + open(__file__).read().split('- the ' + 'driver')[0]
    key = hashlib.sha1((own + commit + video + json.dumps([notes.get('env'), notes.get('files'), a.brief and open(a.brief, encoding='utf-8').read()])).encode()).hexdigest()[:8]
    tmp = os.path.join(tempfile.gettempdir(), 'ready_%s_%s' % (commit[:7], key)); os.makedirs(tmp, exist_ok=True); tree = os.path.join(tmp, 'tree'); lock = os.path.join(tmp, 'pid')
    if os.path.exists(lock) and os.path.exists('/proc/%s/stat' % open(lock).read()): raise SystemExit2('another ready.py is on this commit (process %s)' % open(lock).read())
    open(lock, 'w').write(str(os.getpid())); signal.signal(signal.SIGTERM, lambda *x: sys.exit(2)); t0 = time.time(); print('READY %s at %s' % (video, commit[:7]), flush=True)
    done = False
    try: code = check(a, repo, video, folder, commit, notes, py, tmp, tree, t0); done = True; return code
    finally:
        for p in RUNNING: p.poll() is None and p.kill()
        if done and not a.keep: git('worktree', 'remove', '--force', tree, cwd=repo, ok=True); shutil.rmtree(tmp, ignore_errors=True)
        else: os.remove(lock); print('work folder (the next run on this commit uses it):', tmp)

def check(a, repo, video, folder, commit, notes, py, tmp, tree, t0):
    if not os.path.exists(os.path.join(tree, '.git')): git('worktree', 'add', '-q', '--detach', '--no-checkout', tree, commit, cwd=repo)
    git('sparse-checkout', 'set', '--cone', 'pipeline3d', video, cwd=tree); git('checkout', '-q', '-f', commit, cwd=tree)
    shas = re.findall(r'by default `([0-9a-f]{7,40})`', open(os.path.join(HERE, 'KIT-FAULTS.md'), encoding='utf-8').read())
    if git('rev-parse', '--is-shallow-repository', cwd=repo) == 'true' and any(git('cat-file', '-e', x + '^{commit}', cwd=repo, ok=True) is None for x in shas): raise SystemExit2('this clone lacks the history of the kit: git fetch --unshallow origin main')
    B = os.path.join(tree, video, 'blender'); lk = os.path.join(tree, 'pipeline3d', 'longform', 'lkit.py')
    if not os.path.exists(os.path.join(B, 'shots.py')) or not os.path.exists(lk): raise SystemExit2('%s has no blender/shots.py on the shared shot runner (pipeline3d/longform)' % video)
    for n in notes.get('files', []):       # big files that are fetched, not committed (the brief must fetch them on the PC too)
        os.makedirs(os.path.dirname(os.path.join(tree, video, n)), exist_ok=True); os.path.lexists(os.path.join(tree, video, n)) or os.symlink(os.path.join(folder, n), os.path.join(tree, video, n))
    src = open(lk, encoding='utf-8').read(); new_runner = 'LKIT_EXPECT' in src
    if 'SEQMB_PLAN' not in src:            # a kit from before 22 Dec can't plan without rendering: teach this copy to
        src, n = re.subn(r"(?m)^( *)(LOG\.setdefault\('subs'.*)$", r"\1\2\n\1if os.environ.get('SEQMB_PLAN'): n += 1; continue", src)
        if n == 1: open(lk, 'w', encoding='utf-8').write(src)
    bp = [os.path.abspath(a.brief)] if a.brief else sorted(glob.glob(os.path.join(tree, video, 'PC-BRIEF*.md'))) or [os.path.join(tree, video, notes['brief'])] * ('brief' in notes)
    brief = '\n'.join(open(x, encoding='utf-8').read() for x in bp if os.path.exists(x))
    env = dict(os.environ, AFK_ASSETS=os.environ.get('AFK_ASSETS') or next((x for x in (os.path.join(repo, '..', 'afk-assets'), os.path.expanduser('~/afk-assets')) if os.path.isdir(x)), ''), PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    for k in SOLVED + ['LKIT_REPLAY', 'LKIT_OUTDIR', 'LKIT_TAG', 'LKIT_EXPECT', 'SEQMB_NATIVE']: env.pop(k, None)
    env.update({k: str(v) for k, v in notes.get('env', {}).items()}); plan_env = dict(env, SEQMB_PLAN='1', SEQMB_SUB='2')
    for k in SOLVED:
        m = re.search(r"\b%s\s*=\s*['\"]?([\w:.,]+)" % k, brief)
        if m: plan_env[k] = m.group(1).strip('.,')
    bad = []; nots = {}; looks = []
    def add(check, rid, f, what, text): bad.append((check, rid, f, '%s %s %s' % (check, rid, what), text))
    W = lambda i, *n: os.path.join(tmp, 'shots', i, *n)
    def tail(i, log): return i + ': ' + next((l.strip()[:200] for l in reversed(open(W(i, log), errors='replace').read().splitlines()) if re.search(r'Error|FAILED|Killed|never called|not found', l)), 'see %s (--keep)' % log)
    ids = [x.strip() for x in subprocess.run([py, 'shots.py', '--', 'list'], cwd=B, env=env, capture_output=True, text=True).stdout.split('\n') if re.fullmatch(r'[\w.\-]+', x.strip())]
    if not ids: raise SystemExit2('shots.py -- list names no shots')
    todo = [i for i in ids if not a.ids or i in a.ids.split(',')]
    if a.ids and len(todo) != len(a.ids.split(',')): raise SystemExit2('--ids: this video has ' + ' '.join(ids))
    want = lambda px: min(int(plan_env.get('SEQMB_MAX', 24)), max(2, -int(-px // 2.5) + 1)); D = {}; fast = {}; edge = {}
    tag = lambda i, f: '%s@%.4f' % (i, f / FPS); me = os.path.abspath(__file__)
    def free(): return int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) / 1e6 if os.path.exists('/proc/meminfo') else 8.0
    def then(i):
        """the scene pass of a shot is there: what the runner plans for the blur in its fast frames (all others count as rendered), and stills:
        both sides of its cuts and one from the middle"""
        d = D[i] = json.load(open(W(i, 'scene.json'))); f0, f1 = d['f']; os.makedirs(W(i, 'out', i), exist_ok=True)
        fast[i] = {int(f): n for f, n in d['need'].items() if want(n[0]) > 2 or n[2] or int(f) in (f0, f1 - 1)}; edge[i] = sorted({f0, f0 + 1, f1 - 2, f1 - 1})
        for f in range(f0, f1):
            if f not in fast[i]: open(W(i, 'out', i, '%05d.jpg' % f), 'w').write('x')
        return [(i, 'plan', ['--runner', W(i), 'seqmb', '100', '16', i], 'log_seqmb.json', plan_env),
                (i, 'stills', ['--runner', W(i), 'still', '40', '12'] + [tag(i, f) for f in sorted({*edge[i], (f0 + f1) // 2})], 'log_still.json', env)]
    # 1. one process per shot and step (as on the PC), as many at once as cores and memory hold
    left = [(i, 'scene', ['--scene', i, W(i)], 'scene.json', env) for i in todo]; run = []; jobs = a.jobs or os.cpu_count() or 2; tries = collections.Counter(); started = 0.0
    while left or run:
        for j, p in run[:]:
            if p.poll() is None: continue
            run.remove((j, p)); i, step, ok = j[0], j[1], os.path.exists(W(j[0], j[3]))
            if not ok and p.returncode in (-9, 137) and tries[i, step] < 2: tries[i, step] += 1; jobs = max(1, jobs - 1); left.append(j); print('  %s %s ran out of memory, once more with fewer at a time' % (i, step), flush=True); continue
            if step == 'scene' and ok: left = then(i) + left
            elif step == 'scene': [nots.setdefault(k, tail(i, 'scene.txt')) for k in list(CHECKS)[:16]]
            print('  %s %s %s (%d steps left, %.0f min)' % (i, step, 'done' if ok else 'COULD NOT RUN', len(left) + len(run), (time.time() - t0) / 60), flush=True)
        if left and len(run) < jobs and (not run or free() > 4.0 and time.time() - started > 8):
            j = left.pop(0); i = j[0]; os.makedirs(W(i), exist_ok=True); started = time.time()
            if os.path.exists(W(i, j[3])): left = (then(i) if j[1] == 'scene' else []) + left; continue        # done in a run before this one
            p = subprocess.Popen([py, '-u', me] + j[2], cwd=B, env=j[4], stdout=open(W(i, j[1] + '.txt'), 'w'), stderr=subprocess.STDOUT); run.append((j, p)); RUNNING.append(p)
        time.sleep(0.5)
    D = {i: D[i] for i in todo if i in D}
    if not D: raise SystemExit2('no shot could be posed: ' + nots.get('pose', ''))
    sys.path.insert(0, os.path.join(HERE, 'longform')); import audit
    os.makedirs(os.path.join(tmp, 'motion'), exist_ok=True); total = 0
    for i, d in D.items():
        for c, f, what, text in d['bad']: add(c, i, f, what, text)
        for c, why in d['not'].items(): nots.setdefault(c, '%s: %s' % (i, why)); nots.setdefault('turns', why) if c == 'joints' else None
        for n in d.get('lost', []):
            if 'megascans' in n: looks.append('not on this machine, the PC needs it: ' + n)
            elif not any(b[3] == 'files - ' + n for b in bad): add('files', '-', 0, n, '%s is missing, the surface goes flat or pink (python3 pipeline3d/blender/fetch_assets.py, AFK_ASSETS)' % n)
        for f, what, text in audit.camera(d): add('camera', i, f, what, text)
        for f, what, text in audit.jumps(d): add('joints', i, f, what, text)
        for f, what, text in audit.turns(d): add('turns', i, f, what, text)
        looks += d.get('looks', [])
        if d.get('untucked'): nots.setdefault('clothes', 'human.tuck_layers() is not called for %s, so nothing measures shoes and waistbands' % ', '.join(sorted({n for x in D.values() for n in x.get('untucked', {})})))
        json.dump(dict(d['track'], W=1080, H=1920), open(os.path.join(tmp, 'motion', i + '.json'), 'w'))
    r = subprocess.run([py, os.path.join(HERE, 'longform', 'motioncheck.py'), os.path.join(tmp, 'motion')], capture_output=True, text=True)
    looks += ['motioncheck: ' + l for l in r.stdout.splitlines() if not l.startswith('EVENTS')]
    # 2. the blur steps the video's own runner plans against what each fast frame needs
    read = lambda i, n: json.load(open(W(i, n))) if os.path.exists(W(i, n)) else {}
    subs = {}; once = plan_env.get('SEQMB_ONCE', '')
    for i in D: subs.update(read(i, 'log_seqmb.json').get('subs', {}))
    for i in fast:
        for f, (px, who, cut) in sorted(fast[i].items()):
            got = subs.get('%s:%d' % (i, f)); need = want(px)
            if not got: nots.setdefault('blur', '%s frame %d: no number of steps from the runner; %s' % (i, f, tail(i, 'plan.txt') if os.path.exists(W(i, 'plan.txt')) else '')); continue
            if cut: add('blur', i, f, 'cut in shutter', 'the camera jumps between this frame and the end of its shutter: a cut that is not on a whole frame (cam.snap), or the roll flips because the lens looks straight down')
            elif got[0] == 1 and need > 2 and '%s:%d' % (i, f) not in once: add('blur', i, f, 'whip', 'a fast camera turn is taken for a cut and rendered once: sharp between blurred frames (needs %d steps)' % need)
            elif got[0] * 1.5 < need and '%s:%d' % (i, f) not in once: add('blur', i, f, 'steps', '%s blur steps where %d are needed: double edges (%s moves %.0f px in the shutter)' % (got[0], need, who, px))
    for i in D:
        for h in read(i, 'clip.json') or []: add('clip', i, h['frames'][0], '%s>%s' % (h['a'], h['b']), '%s passes through %s (%d frames, %.2f to %.2f s)' % (h['a'], h['b'], h['n'], h['t0'], h['t1']))
    edges(D, edge, lambda i, f: W(i, 'frames', tag(i, f) + '.jpg'), add, nots)
    log = ''.join(open(W(i, 'stills.txt'), errors='replace').read() for i in D if os.path.exists(W(i, 'stills.txt'))); F = re.findall(r'^FACE (\S+)@([\d.]+) (\S+) eyes (OK|BLACK) (\S+) \| lens (.*)$', log, re.M)
    for i, t, who, eyes, ratio, lens in F:
        if eyes == 'BLACK': add('faces', i, round(float(t) * FPS), who + ' eyes', '%s: black eyes (%s of the light on the cheek)' % (who, ratio))
        if lens.startswith('WIDE'): add('faces', i, round(float(t) * FPS), who + ' lens', '%s: the lens is too wide or looks down on the face (%s)' % (who, lens))
    for i, d in D.items():       # the runner prints a FACE line only for a face it sees, so silence is fine once it did look
        why = '' if not d['people'] else 'a kit from before 22 Dec, its stills say nothing about faces' * (not F) if not new_runner else 'lkit.FIGURES is empty' if not d['figures'] else \
              'the runner looks at faces in Cycles only (look=1)' if d['engine'] != 'CYCLES' else (read(i, 'log_still.json').get('faces_err') or [''])[0]
        if why: nots.setdefault('faces', i + ': ' + why)
    # 4. textures, brief, known faults
    tex = sorted(glob.glob(os.path.join(B, 'tex', '**', '*.png'), recursive=True))
    if tex:
        r = subprocess.run([py, os.path.join(HERE, 'props', 'textfit.py')] + tex, capture_output=True, text=True)
        for m in re.finditer(r'^CUT\s+(\S+?): (.*)$', r.stdout, re.M): add('text', '-', 0, m.group(1), 'something on %s is cut off: %s' % (m.group(1), m.group(2)))
        if 'images checked' not in r.stdout: nots['text'] = (r.stderr.strip().splitlines() or ['textfit said nothing'])[-1]
    total = sum(d['f'][1] - d['f'][0] for d in {tuple(d['f']): d for d in D.values()}.values())
    if not brief: nots['brief'] = 'no PC-BRIEF*.md in the video\'s folder (or --brief <file>, or "brief" in ready.json)'
    elif not a.ids:
        for k, why in brief_lines(brief, new_runner, total): add('brief', '-', 0, k, 'the brief lacks: ' + why)
    kf = faults(open(os.path.join(HERE, 'KIT-FAULTS.md'), encoding='utf-8').read()); state = {}; waive = notes.get('waive', {})
    ran = {c for c in CHECKS if c not in nots}
    has = {n for d in D.values() for n in d['has']}
    for r in kf:
        m = re.search(r'\bby default\b.*?`([0-9a-f]{7,40})`', r['main']); fixed = m and git('merge-base', '--is-ancestor', m.group(1), commit, cwd=repo, ok=True) is not None
        by = [c for c in re.findall(r'`(\w+)`', r['check']) if c in CHECKS]; only = re.search(r'only with `([^`]+)`', r['check'])
        if only and not any(only.group(1) in n for n in has): state[r['id']] = 'nothing here with ' + only.group(1)
        elif r['id'] in notes.get('looked', {}): state[r['id']] = 'looked at: ' + notes['looked'][r['id']]
        elif fixed: state[r['id']] = 'fixed in this kit (%s)' % m.group(1)
        elif by and all(c in ran for c in by): state[r['id']] = 'checked here (%s)' % ', '.join(by)
        elif by and all(c in ran or c in waive for c in by): state[r['id']] = 'waived with ' + ', '.join(c for c in by if c in waive)
        else: state[r['id']] = 'OPEN'; add('faults', '-', 0, r['id'], '%s (%s): this kit does not prevent it by itself, and %s: %s' % (r['id'], r['fault'], 'its check could not run' if by else 'no check sees it, look and write it under "looked"', r['check']))
    return report(a, repo, video, folder, commit, notes, D, bad, nots, looks, state, subs, t0, total, len(ids) == len(D))

def edges(D, edge, path, add, nots):
    """black, empty or stale pictures at a cut. Empty = next to no detail, dark, grey or white, while the next frame has four times as much. Stale = the camera stands somewhere
    else than one frame later, though from then on it hardly moves (the last shot's camera in the new set)"""
    import numpy as np; from PIL import Image; import math
    for i, fs in edge.items():
        d = D[i]; f0, f1 = d['f']; C = {int(k): v for k, v in d['cam'].items()}; px = {}
        for f in fs:
            if os.path.exists(path(i, f)): px[f] = np.asarray(Image.open(path(i, f)).convert('L')).astype(float)
            else: nots.setdefault('edges', '%s frame %d was not rendered' % (i, f))
        far = lambda a, b: math.dist(C[a][:3], C[b][:3]) + 2 * math.sin(min(math.pi / 2, math.acos(max(-1, min(1, sum(x * y for x, y in zip(C[a][3:6], C[b][3:6]))))) / 2))
        for f, nx, nn in ((f0, f0 + 1, f0 + 2), (f1 - 1, f1 - 2, f1 - 3)):
            w = 'first' if f == f0 else 'last'
            if f in px:
                m, s = px[f].mean(), px[f].std()
                if m < 3.0: add('edges', i, f, w + ' black', 'the %s frame of the shot is black (brightness %.1f of 255)' % (w, m)); continue
                if nx in px and (s < 8.0 and px[nx].std() > 4 * s or m < 60 and s < 3.0 and (px[nx].std() > 2 * s or abs(px[nx].mean() - m) > 2 * m)): add('edges', i, f, w + ' empty', 'the %s frame of the shot shows nothing (brightness %.0f, next to no detail); the frame beside it does' % (w, m)); continue
            if f1 - f0 > 4 and far(f, nx) > 0.5 and far(f, nx) > 6 * far(nx, nn): add('edges', i, f, w + ' stale', 'the camera stands %.1f m or a turn away from the frame beside it: another shot\'s camera, one frame long' % far(f, nx))

def report(a, repo, video, folder, commit, notes, D, bad, nots, looks, state, subs, t0, total, whole):
    groups = collections.OrderedDict()
    for c, rid, f, key, text in sorted(bad, key=lambda b: (list(CHECKS).index(b[0]), b[1], b[2])): groups.setdefault(key, []).append((c, rid, f, text))
    acc, waive = notes.get('accept', {}), notes.get('waive', {}); used = {}; fails = []; accepted = []; warns = []
    for key, g in groups.items():
        k = next((k for k in acc if fnmatch.fnmatchcase(key, k)), None); c, rid, f, text = g[0]
        if len(g) > 1 and c not in ('clip', 'brief'): w = max(g, key=lambda x: [float(n) for n in re.findall(r'\d+(?:\.\d+)?', x[3].split(':', 1)[-1])][:1] or [0]); f, text = w[2], w[3] + ' [%d frames, %d to %d]' % (len(g), g[0][2], g[-1][2])
        where = '' if rid == '-' else 'shot %s frame %d (%.2f s): ' % (rid, f, f / FPS); line = '%-8s %s%s' % (c, where, text)
        mild = next((m for m in MILD if m[0] == c and key.endswith(m[1])), None); size = [int(n) for x in g for n in re.findall(mild[2], x[3])] if mild else []
        if not k and size and max(size) < mild[3]: warns.append('%s | under %d mm: %s' % (line.strip(), mild[3], mild[4])); continue
        if k: used[k] = 1; accepted.append({'finding': key, 'text': line.strip(), 'reason': acc[k]})
        else: fails.append((line, key))
    failed = {l.split()[0] for l, _ in fails}; waived = {c: waive[c] for c in nots if c in waive}; unrun = {c: w for c, w in nots.items() if c not in waive}
    verdict = 'PASS' if not fails and not unrun and whole else 'PARTIAL' if not fails and not unrun else 'FAIL'
    print(); [print('FAIL ', l, '\n         accept as "%s"' % k if not l.startswith(('faults', 'brief')) else '') for l, k in fails]
    [print('NOT CHECKED ', c + ':', w) for c, w in unrun.items()]; [print('waived  ', c + ':', w, '| not checked because', nots[c]) for c, w in waived.items()]
    [print('warning ', l) for l in warns]
    [print('accepted', x['text'], '|', x['reason']) for x in accepted]; [print('unused in ready.json:', k) for k in list(acc) if k not in used]; [print('unused in ready.json: waive', k) for k in waive if k not in nots]
    if looks: print('to look at, no fault by itself: %d moments from motioncheck (in READY.json)' % len(looks))
    Z = [d.get('settings', {}) for d in D.values()]; S = {k: v for k, v in (Z[0] if Z else {}).items() if all(z.get(k) == v for z in Z)}      # one line for every process: only what all shots share
    expect = "LKIT_EXPECT='kit=%s %s sub=2 device=OPTIX'" % (commit[:7], ' '.join('%s=%s' % kv for kv in S.items() if kv[1] not in ('', '-'))) if S else ''
    out = {'verdict': verdict, 'commit': commit, 'video': video, 'when': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'), 'frames': total, 'shots': list(D), 'kit_faults_known': len(state),
           'checks': {c: 'waived' if c in waived else 'NOT CHECKED' if c in unrun else 'FAIL' if c in failed else 'ok' for c in CHECKS}, 'expect': expect,
           'waived': {c: {'reason': w, 'not checked because': nots[c]} for c, w in waived.items()}, 'accepted': accepted, 'fails': [l for l, _ in fails], 'warnings': warns, 'env': notes.get('env', {}), 'files': notes.get('files', []), 'not_checked': unrun, 'faults': state, 'look': looks,
           'blur': {'steps': sum(v[0] for v in subs.values() if isinstance(v[0], int)), 'fast_frames': len(subs)}, 'ready_kit': git('rev-parse', '--short=7', 'HEAD', cwd=HERE, ok=True)}
    json.dump(out, open(os.path.join(folder, 'READY.json'), 'w'), indent=1, ensure_ascii=False)
    print('\n%s: %s at %s. %d faults, %d checks not run, %d waived, %d accepted, %d warnings. %.0f min. Written: %s/READY.json' % (verdict, video, commit[:7], len(fails), len(unrun), len(waived), len(accepted), len(warns), (time.time() - t0) / 60, video))
    if verdict == 'PASS': print('Valid for this commit only: a new commit makes it void.', expect)
    return 0 if verdict == 'PASS' else 1

if __name__ == '__main__':
    if sys.argv[1:2] in (['--scene'], ['--runner']): (scene if sys.argv[1] == '--scene' else runner)(sys.argv[2], sys.argv[3] if sys.argv[1] == '--scene' else sys.argv[3:]); sys.stdout.flush(); os._exit(0)
    try: sys.exit(main())
    except SystemExit2 as e: print('COULD NOT CHECK:', e); sys.exit(2)
    except Exception:         # a fault in ready.py is no FAIL of the video
        import traceback; traceback.print_exc(); print('COULD NOT CHECK: ready.py itself stopped (above)'); sys.exit(2)
