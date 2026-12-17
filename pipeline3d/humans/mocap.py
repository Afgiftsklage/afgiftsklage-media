"""pipeline3d/humans/mocap.py: turn CMU motion capture (ASF/AMC) into small looping motion files for human.py.

CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu): "The motion capture data may be copied, modified, or
redistributed without permission" (their FAQ). We keep only what a retarget needs: per frame, the direction of each
body segment in figure space (x forward, y left, z up) and the pelvis offset, for one seamless cycle.
    python3 mocap.py walk /tmp/dl/cmu/07.asf /tmp/dl/cmu/07_01.amc motions/walk.json      (needs numpy only)
"""
import sys, json, math
import numpy as np

def _rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if axis == 'x': return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == 'y': return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def _euler(vals, order):
    """vals in degrees for the axes in order (e.g. 'xyz'): the x rotation is applied first"""
    M = np.eye(3)
    for ax, v in zip(order, vals): M = _rot(ax, v) @ M
    return M

def parse_asf(path):
    B = {'root': {'dir': np.zeros(3), 'len': 0.0, 'axis': np.eye(3), 'dof': ['tx', 'ty', 'tz', 'rx', 'ry', 'rz'], 'parent': None}}
    lines = [l.strip() for l in open(path)]
    i = 0; scale = 1.0; children = {}
    while i < len(lines):
        l = lines[i]
        if l.startswith('length') and ':units' in ''.join(lines[max(0, i - 3):i]): scale = float(l.split()[1])
        if l == 'begin':
            b = {'dof': []}; i += 1
            while lines[i] != 'end':
                p = lines[i].split()
                if p[0] == 'name': name = p[1]
                elif p[0] == 'direction': b['dir'] = np.array([float(v) for v in p[1:4]])
                elif p[0] == 'length': b['len'] = float(p[1])
                elif p[0] == 'axis': b['axis'] = _euler([float(v) for v in p[1:4]], p[4].lower())
                elif p[0] == 'dof': b['dof'] = [d.lower() for d in p[1:]]
                i += 1
            B[name] = b
        if l.startswith(':hierarchy'):
            i += 1
            while not lines[i].startswith('end'):
                p = lines[i].split()
                if p[0] != 'begin':
                    for c in p[1:]: children[c] = p[0]
                i += 1
        i += 1
    for c, p in children.items(): B[c]['parent'] = p
    order = []                                # parents before children
    def add(n):
        if n in order: return
        if B[n]['parent']: add(B[n]['parent'])
        order.append(n)
    for n in B: add(n)
    return B, order

def parse_amc(path):
    frames = []; cur = None
    for l in open(path):
        l = l.strip()
        if not l or l[0] in '#:': continue
        if l.isdigit(): cur = {}; frames.append(cur); continue
        p = l.split(); cur[p[0]] = [float(v) for v in p[1:]]
    return frames

def fk(B, order, fr):
    """joint end positions (CMU units, y up) and world rotations for one frame"""
    pos, R = {}, {}
    r = fr['root']; rd = {d: v for d, v in zip(B['root']['dof'], r)}
    pos['root'] = np.array([rd['tx'], rd['ty'], rd['tz']])
    R['root'] = _euler([rd['rx'], rd['ry'], rd['rz']], 'xyz')
    for n in order:
        if n == 'root': continue
        b = B[n]; C = b['axis']
        vals = fr.get(n, [])
        m = {d: v for d, v in zip(b['dof'], vals)}
        L = C @ _euler([m.get('rx', 0.0), m.get('ry', 0.0), m.get('rz', 0.0)], 'xyz') @ C.T
        R[n] = R[b['parent']] @ L
        pos[n] = pos[b['parent']] + R[n] @ (b['dir'] * b['len'])
    return pos, R

# segment -> (from joint, to joint) in CMU names; "from" is the parent's end point
SEG = {
    'thigh': ('{s}hipjoint', '{s}femur'), 'calf': ('{s}femur', '{s}tibia'), 'foot': ('{s}tibia', '{s}foot'), 'ball': ('{s}foot', '{s}toes'),
    'clavicle': ('thorax', '{s}clavicle'), 'upperarm': ('{s}clavicle', '{s}humerus'), 'lowerarm': ('{s}humerus', '{s}radius'),
    'hand': ('{s}radius', '{s}hand'),
}
SPINE = {'spine_01': ('root', 'lowerback'), 'spine_02': ('lowerback', 'upperback'), 'spine_03': ('upperback', 'thorax'),
         'neck_01': ('thorax', 'upperneck'), 'head': ('upperneck', 'head')}

def to_fig(v, fwd):
    """CMU (y up) vector -> figure space (x = walking direction, y = left, z = up)"""
    up = np.array([0, 1, 0]); f = fwd / np.linalg.norm(fwd); left = np.cross(up, f)
    return np.array([v @ f, v @ left, v @ up])

def extract_cycle(asf, amc, fps_out=120, trim=(0.15, 0.85), smooth=25.0, min_gap=40):
    B, order = parse_asf(asf); F = parse_amc(amc)
    P = [fk(B, order, f)[0] for f in F]
    n = len(P)
    root = np.array([p['root'] for p in P])
    a, b = int(n * trim[0]), int(n * trim[1])
    fwd = root[b] - root[a]; fwd[1] = 0
    # heel strikes of the left foot: local minima of the left ankle height while it moves least
    lz = np.array([p['ltibia'][1] for p in P])
    vel = np.r_[0, np.linalg.norm(np.diff(np.array([p['ltibia'] for p in P]), axis=0), axis=1)]
    cand = [i for i in range(a + 2, b - 2) if lz[i] <= lz[i - 1] and lz[i] <= lz[i + 1]]
    # strikes = the start of each still phase (ankle slows down and drops)
    strikes = []
    for i in range(a + 1, b):
        if vel[i] < np.percentile(vel[a:b], 30) and vel[i - 1] >= np.percentile(vel[a:b], 30): strikes.append(i)
    strikes = [s for k, s in enumerate(strikes) if k == 0 or s - strikes[k - 1] > min_gap]
    if len(strikes) < 2: raise RuntimeError('no full cycle found %s' % strikes)
    i0, i1 = strikes[0], strikes[1]
    # units: CMU length unit -> metres via the leg (femur + tibia), reported so human.py can scale stride to its legs
    leg = B['lfemur']['len'] + B['ltibia']['len']
    cyc_len = np.linalg.norm((root[i1] - root[i0]) * np.array([1, 0, 1]))
    out = {'source': 'CMU mocap %s' % amc.split('/')[-1], 'leg_units': leg, 'cycle_len_units': float(cyc_len),
           'stride_per_leg': float(cyc_len / leg), 'seconds_at_120fps': (i1 - i0) / 120.0, 'frames': []}
    N = max(8, int(round((i1 - i0) / 120.0 * fps_out)))
    for k in range(N + 1):                    # one extra sample at the next strike, for the loop fix below
        u = k / N; x = i0 + u * (i1 - i0); j = int(math.floor(x)); w = x - j
        def lp(name): return P[j][name] * (1 - w) + P[min(j + 1, n - 1)][name] * w
        fr = {}
        for seg, (a_, b_) in SEG.items():
            for s, S in (('l', 'l'), ('r', 'r')):
                fa, fb = a_.format(s=S), b_.format(s=S)
                d = to_fig(lp(fb) - lp(fa), fwd); fr['%s_%s' % (seg, s)] = list(d / np.linalg.norm(d))
        for seg, (a_, b_) in SPINE.items():
            d = to_fig(lp(b_) - lp(a_), fwd); fr[seg] = list(d / np.linalg.norm(d))
        # pelvis: left axis from the hip joints, up from the lower back; offset from the straight-line progression
        hipL = to_fig(lp('lhipjoint') - lp('root'), fwd); hipR = to_fig(lp('rhipjoint') - lp('root'), fwd)
        fr['pelvis_left'] = list((hipL - hipR) / np.linalg.norm(hipL - hipR))
        base = root[i0] + (root[i1] - root[i0]) * u
        fr['pelvis_off'] = list(to_fig(lp('root') - base, fwd) / leg)      # in leg lengths
        out['frames'].append(fr)
    # seamless loop: the subject is never exactly periodic, so spread the gap between the last sample (= next strike)
    # and the first one linearly over the cycle, then drop the extra sample
    F0, F1 = dict(out['frames'][0]), dict(out['frames'][-1])
    out['loop_gap_deg'] = float(max(math.degrees(math.acos(max(-1, min(1, np.dot(F0[k_], F1[k_])))))
                                    for k_ in F0 if k_ != 'pelvis_off'))
    for k, fr in enumerate(out['frames']):
        u = k / N
        for key in fr:
            v = np.array(fr[key]) - u * (np.array(F1[key]) - np.array(F0[key]))
            if key != 'pelvis_off': v = v / np.linalg.norm(v)
            fr[key] = [float(a) for a in v]
    out['frames'] = out['frames'][:N]
    # light circular smoothing (marker jitter in the raw capture shows as shaking at 60 fps)
    sig = smooth * N / ((i1 - i0) / 120.0) / 1000.0        # smooth in ms -> samples
    if sig > 0.3:
        r = int(3 * sig) + 1; w = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); w /= w.sum()
        keys = list(out['frames'][0])
        A = {k_: np.array([f[k_] for f in out['frames']]) for k_ in keys}
        for k_ in keys:
            S = sum(w[j + r] * np.roll(A[k_], -j, axis=0) for j in range(-r, r + 1))
            if k_ != 'pelvis_off': S = S / np.linalg.norm(S, axis=1, keepdims=True)
            for i, f in enumerate(out['frames']): f[k_] = [round(float(a), 5) for a in S[i]]
    return out

if __name__ == '__main__':
    kind, asf, amc, outp = sys.argv[1:5]
    # optional: trim start/end (fractions of the take) and the shortest gap between two strikes (frames at 120 fps);
    # short run takes need e.g.  run 09.asf 09_01.amc motions/run.json 0.02 0.98 30
    ex = [float(a) for a in sys.argv[5:8]]
    kw = {}
    if len(ex) >= 2: kw['trim'] = (ex[0], ex[1])
    if len(ex) >= 3: kw['min_gap'] = int(ex[2])
    c = extract_cycle(asf, amc, **kw)
    json.dump(c, open(outp, 'w'), separators=(',', ':'))
    print(kind, c['source'], len(c['frames']), 'frames, cycle %.2f s, stride/leg %.2f, loop gap %.1f deg' % (c['seconds_at_120fps'], c['stride_per_leg'], c['loop_gap_deg']))
