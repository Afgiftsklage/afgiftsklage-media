# pipeline3d/longform/test/ready_test.py: does ready.py catch the faults it claims to? (no Blender; needs numpy, Pillow, git)
#   python ready_test.py          exit 1 when a planted fault passes or a clean one is flagged
# The scene pass itself is proven on real videos (see the pull request): this tests what is done with its numbers.
import copy, json, math, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); P3 = os.path.join(HERE, '..', '..'); sys.path[:0] = [P3, os.path.join(HERE, '..')]
import audit, ready
import numpy as np
from PIL import Image
ok = True
def want(name, good):
    global ok; ok &= bool(good); print('READYTEST', 'OK   ' if good else 'WRONG', name)
B = ['pelvis', 'head', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'upperarm_l', 'upperarm_r', 'foot_l', 'foot_r']; N = 40
def shot():        # a slow push and somebody who walks and turns a little
    q = lambda a: [math.cos(a / 2), 0, 0, math.sin(a / 2)]
    return {'f': [0, N], 'bones': B, 'cam': {str(f): [0, 0.01 * f, 1, 0, 1, 0, 0, 0, 1, 35] for f in range(N)},
            'joints': {'you': {str(f): [[0.04 * f, 3, 0.1 * j] + q(0.02 * f) + [3.0, 1] for j in range(len(B))] for f in range(N)}}}
def finds(D): return [w for fn in (audit.camera, audit.jumps, audit.turns) for _, w, _t in fn(D)]
want('a calm shot has no finds', finds(shot()) == [])
D = shot(); D['joints']['you']['20'][2][0] += 0.05; want('a hand that jumps 5 cm in one frame', 'you hand_l jumps' in finds(D))
D = shot(); D['joints']['you']['20'][2][0] += 0.05
for v in D['joints']['you'].values(): v[2][8] = 0
want('...not when it is out of the picture', finds(D) == [])
D = shot(); D['joints']['you']['20'][5][3:7] = [0, 1, 0, 0]; want('a forearm that is turned round for one frame', finds(D) == ['you lowerarm_r spins'])
D = shot()
for f in range(20, N): D['joints']['you'][str(f)][5][3:7] = [0, 1, 0, 0]
want('a forearm that takes the other way round and stays there', finds(D) == ['you lowerarm_r spins'])
D = shot(); D['cam']['20'][0] += 0.05; want('a camera that jerks 5 cm', 'camera jolt' in finds(D))
D = shot()
for f in range(N): a = math.radians(min(60, max(0, 10 * (f - 15)))); D['cam'][str(f)] = [0, 0, 1, 0, 0, -1, math.sin(a), math.cos(a), 0, 35]
want('a picture that rolls 60 degrees looking straight down', finds(D) == ['camera roll'])
D = shot()
for f in range(20, N): D['cam'][str(f)][0] += 5; D['joints']['you'][str(f)][2][2] += 0.3
want('a new pose at a cut is no fault', finds(D) == [])
# --- pictures at a cut
tmp = tempfile.mkdtemp(); rnd = np.random.default_rng(1); scene = rnd.uniform(40, 200, (96, 54)).astype('uint8'); flat = np.full((96, 54), 8, 'uint8')
def cut(first, D=None):
    D = {'s': D or shot()}; out = []; nots = {}; fs = [0, 1, N - 2, N - 1]
    for f in fs: Image.fromarray(first if f == 0 and first is not None else scene).save(os.path.join(tmp, '%d.png' % f))
    ready.edges(D, {'s': fs}, lambda i, f: os.path.join(tmp, '%d.png' % f), lambda c, i, f, w, t: out.append((f, w)), nots); return out
want('good frames at a cut', cut(None) == []); want('a black first frame', cut(flat * 0) == [(0, 'first black')]); want('an empty first frame', cut(flat) == [(0, 'first empty')])
for m in (22, 128, 235): want('a board in front of the lens, brightness %d' % m, cut(rnd.normal(m, 3.5, (96, 54)).clip(0, 255).astype('uint8')) == [(0, 'first empty')])
D = shot(); D['cam']['0'] = [9, 9, 1, 1, 0, 0, 0, 0, 1, 35]; want('the last shot\'s camera in the first frame', cut(None, D) == [(0, 'first stale')])
# --- the brief, the fault table, the void PASS
full = ('Branch claude/x, 1.087 frames, smoke stills with the first frame after every cut. SEQMB_PNGCOMP=0 SPEED_LIGHTTREE=0 SPEED_DENOISE_GPU=1 SEQMB_SUB=2, OPTIX, log "SUBS on". '
        'LKIT_EXPECT, then sentinel, one shot per process. progress.json, resumes, framediff, speech check, then stop.')
want('a full brief', ready.brief_lines(full, True, 1087) == []); want('a brief with the wrong number of frames', [k for k, _ in ready.brief_lines(full, True, 1086)] == ['frames'])
want('a brief without the blur line and the sentinel', [k for k, _ in ready.brief_lines(full.replace('SUBS on', '').replace('sentinel', ''), True, 1087)] == ['blur line', 'sentinel'])
kf = ready.faults(open(os.path.join(P3, 'KIT-FAULTS.md'), encoding='utf-8').read())
want('KIT-FAULTS.md: %d rows, each with a check' % len(kf), len(kf) >= 26 and len({r['id'] for r in kf}) == len(kf) and all(len(r) == 6 and ('`' in r['check'] or 'look' in r['check']) for r in kf))
import re
want('every "by default" names a commit that is in this kit', all(subprocess.run(['git', 'merge-base', '--is-ancestor', m, 'HEAD'], cwd=HERE, capture_output=True).returncode == 0
     for r in kf if 'by default' in r['main'] for m in re.findall(r'by default `([0-9a-f]+)`', r['main']) or ['none']))
g = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=tmp, capture_output=True, text=True, check=True).stdout.strip()
def save(p, s): os.makedirs(os.path.dirname(os.path.join(tmp, p)), exist_ok=True); open(os.path.join(tmp, p), 'w').write(s); g('add', '-A'); g('commit', '-qm', 'x'); return g('rev-parse', 'HEAD')
g('init', '-q'); a = save('reels/x/blender/shots.py', '1'); b = save('reels/x/READY.json', json.dumps({'verdict': 'PASS', 'commit': a, 'waived': {}, 'accepted': []})); want('PASS holds with READY.json on top', ready.verify(tmp, 'reels/x', b) == 0)
c = save('reels/x/blender/shots.py', '2'); want('PASS is void after a change in the video', ready.verify(tmp, 'reels/x', c) == 1)
g('checkout', '-q', '-B', 'k', b); c = save('pipeline3d/kit.py', '3'); want('PASS is void after a change in the kit', ready.verify(tmp, 'reels/x', c) == 1)
save('reels/x/READY.json', json.dumps({'verdict': 'FAIL', 'commit': c, 'waived': {}, 'accepted': []})); want('a FAIL is no PASS', ready.verify(tmp, 'reels/x', 'HEAD') == 1)
# --- the verdict: what blocks a PASS and what the PASS file keeps
def verdict(bad=(), nots={}, notes={}, whole=True, D={}):
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()): code = ready.report(None, tmp, 'reels/x', tmp, c, notes, D, list(bad), dict(nots), [], {}, {}, 0, 1, whole)
    r = json.load(open(os.path.join(tmp, 'READY.json'))); return code, r['verdict'], r
hit = [('clip', 'hook', 7, 'clip hook you>seat_3', 'you passes through seat_3')]; why = 'seen in the still, he sits'
want('nothing found = PASS', verdict()[:2] == (0, 'PASS')); want('a find blocks', verdict(hit)[:2] == (1, 'FAIL')); want('a check that could not run blocks', verdict(nots={'faces': 'x'})[:2] == (1, 'FAIL'))
r = verdict(D={'a': {'settings': {'look': '1', 'cuffs': '1'}}, 'b': {'settings': {'look': '1', 'cuffs': '0'}}})[2]['expect']; want('LKIT_EXPECT names only what every shot shares', 'look=1' in r and 'cuffs' not in r)
r = verdict(hit, {'faces': 'x'}, {'accept': {'clip hook you>seat*': why}, 'waive': {'faces': why}}); want('accepted and waived, with the reasons in the file', r[0] == 0 and r[2]['accepted'][0]['reason'] == why and r[2]['waived']['faces']['reason'] == why and r[2]['checks']['faces'] == 'waived')
want('waiving a check does not hide what it found', verdict(hit, notes={'waive': {'clip': why}})[1] == 'FAIL'); want('a part of the shots is never a PASS', verdict(whole=False)[:2] == (1, 'PARTIAL'))
jolt = [('camera', 'hook', 9, 'camera hook camera jolt', 'the camera jerks 17 mm in one frame')]; r = verdict(jolt)
want('a 17 mm jolt is a warning, 25 mm is a FAIL', r[:2] == (0, 'PASS') and len(r[2]['warnings']) == 1 and verdict([jolt[0][:4] + ('the camera jerks 25 mm in one frame',)])[1] == 'FAIL')
arm = lambda what, mm: [('arms', 'hook', 9, 'arms hook you l>' + what, 'you: arm l is %d mm inside %s (40 px)' % (mm, what))]
want('a sleeve 30 mm into his own coat is a warning; 60 mm, or 30 mm into somebody else, is a FAIL', verdict(arm('body', 30))[0] == 0 and verdict(arm('body', 60))[0] == verdict(arm('insp:body', 30))[0] == 1)
g('checkout', '-q', '-f', '-B', 'n', b); r = save('reels/x/ready.json', '{}'); want('PASS holds with the reasons committed on top', ready.verify(tmp, 'reels/x', r) == 0)
# --- what may never be waived, and a fault of ready.py itself: exit 2, not a FAIL
def run(notes): save('reels/x/ready.json', notes); return subprocess.run([sys.executable, os.path.join(P3, 'ready.py'), os.path.join(tmp, 'reels/x')], capture_output=True, text=True, env=dict(os.environ, READY_PYTHON=sys.executable))
r = run('{"waive": {"blur": "no time for it today"}}'); want('blur can\'t be waived', r.returncode == 2 and 'waived' in r.stdout)
r = run('{broken'); want('a broken ready.json is "could not check"', r.returncode == 2 and 'COULD NOT CHECK' in r.stdout)
print('READYTEST', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
