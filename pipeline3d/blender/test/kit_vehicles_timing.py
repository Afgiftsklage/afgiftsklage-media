# pipeline3d/blender/test/kit_vehicles_timing.py: times every opt-in vehicle and place of the kit switched OFF and ON,
# on the machine it runs on (meant for the PC's GPU, where none of them has been measured). Stills only.
# It starts one Blender per job (the modules' own test scenes), keeps each job's log, samples the video memory with
# nvidia-smi while the job runs, and writes summary.json and summary.md into the output folder.
#   PC:    blender -b --python pipeline3d\blender\test\kit_vehicles_timing.py -- <out folder> [quick] [only=bus,street,...] [minutes=60]
#   cloud: /home/user/tools/bl.sh pipeline3d/blender/test/kit_vehicles_timing.py -- <out folder> quick
#   quick      = a quarter of the size and 8 samples, to see that every job starts (not a timing)
#   only=...   = a comma list of groups: bus, street, halt, hall, metro, train
#   minutes=60 = stop starting new jobs after this many minutes (the running job always finishes)
# Nothing here changes a scene or a file outside <out folder>. Each pair renders the same views with one switch off / on.
import os, sys, time, json, re, subprocess, threading
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(A[0]) if A and '=' not in A[0] and A[0] != 'quick' else os.path.join(HERE, 'kit_vehicles_timing_out')
QUICK = 'quick' in A
KV = dict(a.split('=', 1) for a in A if '=' in a)
ONLY = [s for s in KV.get('only', '').split(',') if s]
MINUTES = float(KV.get('minutes', 60))
RES, SMP = ('25', '8') if QUICK else ('100', '256')
os.makedirs(OUT, exist_ok=True)

try:
    import bpy
    EXE = bpy.app.binary_path
except Exception:
    EXE = ''
def cmd(script, args):
    """the command that runs one test scene: the Blender this runs in, or plain Python where bpy is a module (cloud)"""
    s = os.path.join(ROOT, script)
    return ([EXE, '-b', '--python', s, '--'] if EXE else [sys.executable, s, '--']) + [str(a) for a in args]

T = 'pipeline3d/blender/test/'
def o(name): return os.path.join(OUT, name)
# (group, job name, switch state, script, arguments, extra environment)
JOBS = [
    ('bus', 'bus-day', 'off', T + 'busx_test.py', [o('bus-day-off'), 'door2m,side', 'day', SMP, 'busx=0', 'res=' + RES], {}),
    ('bus', 'bus-day', 'on', T + 'busx_test.py', [o('bus-day-on'), 'door2m,side', 'day', SMP, 'busx=1', 'res=' + RES], {}),
    ('bus', 'bus-night', 'off', T + 'busx_test.py', [o('bus-night-off'), 'door2m,rear34', 'night', SMP, 'busx=0', 'res=' + RES], {}),
    ('bus', 'bus-night', 'on', T + 'busx_test.py', [o('bus-night-on'), 'door2m,rear34', 'night', SMP, 'busx=1', 'res=' + RES], {}),
    ('street', 'street-night', 'off', T + 'streets_test.py', ['off', RES, SMP, o('street'), 'night', 'wait', 'door'], {}),
    ('street', 'street-night', 'on', T + 'streets_test.py', ['on', RES, SMP, o('street'), 'night', 'wait', 'door'], {}),
    ('street', 'street-day', 'off', T + 'streets_test.py', ['off', RES, SMP, o('street'), 'day', 'wait', 'door'], {}),
    ('street', 'street-day', 'on', T + 'streets_test.py', ['on', RES, SMP, o('street'), 'day', 'wait', 'door'], {}),
    ('street', 'street-night-really-lit-fronts', 'on', T + 'streets_test.py', ['on', RES, SMP, o('street-lit'), 'night', 'wait', 'door', 'sx_matte=0'], {}),
    ('halt', 'halt-town', 'off', T + 'stations_test.py', ['halt', 'off', RES, SMP, o('stations'), 'r21', 'along', 'town', 'people'], {}),
    ('halt', 'halt-town', 'on', T + 'stations_test.py', ['halt', 'on', RES, SMP, o('stations'), 'r21', 'along', 'town', 'people'], {}),
    ('hall', 'hall', 'off', T + 'stations_test.py', ['hall', 'off', RES, SMP, o('stations'), 'person', 'along', 'people'], {}),
    ('hall', 'hall', 'on', T + 'stations_test.py', ['hall', 'on', RES, SMP, o('stations'), 'person', 'along', 'people'], {}),
    ('metro', 'metro', 'off', T + 'metro_train_test.py', [RES, SMP, 'door_open', 'in_sit', 'metrox=0', 'people=1'], {'AFK_OUT': o('metro')}),
    ('metro', 'metro', 'on', T + 'metro_train_test.py', [RES, SMP, 'door_open', 'in_sit', 'metrox=1', 'people=1'], {'AFK_OUT': o('metro')}),
    ('train', 'train', 'off', 'pipeline3d/blender/traintest/train_test.py', ['old', RES, SMP, o('train'), 'door', 'open'], {}),
    ('train', 'train', 'on', 'pipeline3d/blender/traintest/train_test.py', ['new', RES, SMP, o('train'), 'door', 'open'], {}),
]
if ONLY: JOBS = [j for j in JOBS if j[0] in ONLY]

def vram_now():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5)
        return max(int(x) for x in r.stdout.split() if x.strip().isdigit())
    except Exception:
        return None

# the seconds of each rendered still, as the five test scenes print them
PAT = [re.compile(p) for p in (
    r'^BUSX_TEST (\S+) \S+ \S+ ([\d.]+) s',                      # BUSX_TEST door2m day glb_busx1_door10 12.3 s
    r'^STREETTEST still \S+ \S+ (\S+) ([\d.]+)s',                # STREETTEST still on night wait 12.3s cpu 45.6s
    r'^STATIONTEST still (\S+) seconds ([\d.]+)',                # STATIONTEST still <path> seconds 12.3
    r'^METRO_TEST \d (\S+) ([\d.]+) s',                          # METRO_TEST 1 door_open 12.3 s
    r'^TRAINTEST \S+ (\S+) render_s ([\d.]+)')]                  # TRAINTEST new door render_s 12.3
def stills(text):
    out = {}
    for line in text.splitlines():
        for p in PAT:
            m = p.match(line.strip())
            if m: out[re.sub(r'-(off|on)-', '-', os.path.splitext(os.path.basename(m.group(1)))[0])] = float(m.group(2))   # the same name for the off and the on still
    return out

def run(job):
    group, name, state, script, args, env = job
    e = dict(os.environ); e.update(env)
    logf = o('log-%s-%s.txt' % (name, state)); peak = [vram_now()]; stop = threading.Event()
    def watch():
        while not stop.wait(0.5):
            v = vram_now()
            if v is not None: peak[0] = max(peak[0] or 0, v)
    th = threading.Thread(target=watch, daemon=True); th.start()
    t0 = time.time()
    with open(logf, 'w', encoding='utf-8', errors='replace') as f:
        rc = subprocess.call(cmd(script, args), cwd=ROOT, env=e, stdout=f, stderr=subprocess.STDOUT)
    wall = round(time.time() - t0, 1); stop.set(); th.join(2)
    text = open(logf, encoding='utf-8', errors='replace').read()
    dev = re.findall(r"['\"]device['\"]: ?['\"](\w+)['\"]", text)
    R = dict(group=group, job=name, state=state, exit=rc, whole_run_s=wall, peak_vram_mb=peak[0], stills=stills(text),
             device=dev[-1] if dev else None, log=os.path.basename(logf))
    if rc != 0: R['last_lines'] = text.splitlines()[-30:]
    print('KITTIME', json.dumps({k: v for k, v in R.items() if k != 'last_lines'})); sys.stdout.flush()
    return R

def summary(RS, note):
    json.dump(dict(quick=QUICK, res=RES, samples=SMP, idle_vram_mb=IDLE, note=note, runs=RS), open(o('summary.json'), 'w'), indent=1)
    L = ['# Kit vehicles and places: switch off against on (%s%% of 1080x1920, %s samples)%s' % (RES, SMP, ' QUICK RUN, not a timing' if QUICK else ''), '',
         'Video memory with nothing running: %s MB. %s' % (IDLE, note), '',
         '| job | view | off s | on s | change | peak MB off | peak MB on | device |', '|---|---|---|---|---|---|---|---|']
    by = {}
    for r in RS: by.setdefault(r['job'], {})[r['state']] = r
    for job, d in by.items():
        a, b = d.get('off'), d.get('on')
        views = list((b or a)['stills']) or ['(no still)']
        for v in views:
            sa = a['stills'].get(v) if a else None; sb = b['stills'].get(v) if b else None
            ch = '%+.0f %%' % ((sb / sa - 1) * 100) if sa and sb else ''
            L.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (job, v, sa if sa is not None else '', sb if sb is not None else '', ch,
                     a['peak_vram_mb'] if a else '', b['peak_vram_mb'] if b else '', (b or a)['device'] or '?'))
    bad = [r for r in RS if r['exit'] != 0]
    if bad: L += ['', 'FAILED: ' + ', '.join('%s %s (exit %s, see %s)' % (r['job'], r['state'], r['exit'], r['log']) for r in bad)]
    open(o('summary.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

IDLE = vram_now(); RS = []; T0 = time.time(); note = ''
for j in JOBS:
    if (time.time() - T0) / 60 > MINUTES:
        note = 'Stopped after %d minutes: %d of %d jobs done.' % (MINUTES, len(RS), len(JOBS)); break
    RS.append(run(j)); summary(RS, note)
summary(RS, note)
print('KITTIME done', len(RS), 'of', len(JOBS), 'jobs,', round((time.time() - T0) / 60, 1), 'minutes ->', o('summary.md'))
sys.exit(1 if any(r['exit'] != 0 for r in RS) else 0)
