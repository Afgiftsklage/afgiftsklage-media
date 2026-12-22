"""pipeline3d/humans/motion_score.py: does a figure move like a person? Numbers with a human band (22 Dec 2026).

hand_check / limits.check / checks.Steady look at one frame or one finger. This module looks at the MOVE: it reads the
world position and rotation of every joint on every frame and scores foot slide, pops, the speed profile of each hand
reach, who starts moving when, how much the torso joins a reach, frozen joints, balance and sitting down / standing up.
Every number has a band, and every band was set on real motion capture (CMU clips, run through the SAME code), so a
report line reads "real people: x, ours: y". If real capture fails a check the check is wrong, not the people.

In a shot (bpy; nothing but reading pose bones):
    import motion_score
    rec = motion_score.Recorder({'her': P_her, 'insp': P_insp}, fps=24, props={'card': [card_a, card_b]})
    for f in range(n): pose_everything(f / 24); bpy.context.view_layer.update(); rec.add(f / 24)
    rep = rec.report()      # rep['figs']['her']['metrics']['foot_slide_mm'] = {'value', 'band', 'real', 'ok', ...}
    print(motion_score.table(rep))
props: name -> the objects that play that ONE thing (a card that changes hands is often two objects, one shown at a
time); the thing must never jump. mesh=False skips the slow per-frame hand_check / rest_gap (limits and Steady stay).

On raw capture (plain python3 + numpy, no bpy):
    python3 motion_score.py clip /tmp/cmu/143_18.glb          one clip, every metric
    python3 motion_score.py real                              all reference clips -> the REAL table (paste below)
    tr = motion_score.load_glb(path); rep = motion_score.score(tr)

A Track is the common form: fps, pos[name] (n, 3) metres z up, rot[name] (n, 3, 3) world, for the joints in JOINTS /
BONES. Capture is resampled to the shot's 24 fps first, so per-frame numbers compare.

What the metrics mean (bands in BANDS, what capture measured in REAL; value None = nothing of that kind happened in
the clip, so it is not judged):
  foot_slide_mm       worst drift of a planted, weight-bearing foot in one stance. A foot is planted while its heel or
                      ball is on its low level; the better-anchored of the two counts, so rolling from heel to ball or
                      pivoting on the ball is no slide. Seated feet are not judged (people slide them), and a quick low
                      step beside a standing other foot is a step. foot_slide_mm_s = the fastest the planted foot went.
  foot_wobble_mm      a planted foot moving up and down. foot_sink_mm / foot_float_mm (shots only, the floor is known):
                      sole under the floor, planted sole in the air.
  pops, rot_pops      one-frame snaps: a joint whose second difference stands out POP_RATIO times from the frames around
                      it. Capture has a few (marker dropouts, up to 22 x): the band is 2 per 10 s and pop_worst 25 x.
  reach_*             every hand move over REACH_MIN (not while walking): n speed peaks (1 = one bell), where the peak
                      sits, peak / mean speed (constant speed = 1.0; capture 1.3-2.0, median 1.6), how far the path bows
                      off the straight line (capture 7-56 % of its length, never 0), and reach_twins = the share of
                      reaches whose speed curve is exactly smoothstep's or flat (capture: none).
                      Capture does NOT confirm "peak at 35-50 %": the median reach peaks at 50 %, clips range 28-72 %.
  lead_spread_ms      per reach: spread of the starts of eyes / head / trunk / hand. People start in sequence (capture:
                      median 210 ms); a rig driven by one eased parameter starts everything on one frame (0).
                      lead_joined = how many of head, trunk, shoulder moved at all (capture: always all three).
  torso_share         shoulder travel as a share of the hand's travel in a reach (capture: median 0.4, never under 0.03).
  frozen_share        share of joint-frames that turn less than FROZEN_DEG_S (capture: 1 %, at most 8 %);
                      still_longest_s = longest time the whole body is dead still (capture: never).
  com_margin_mm       standing still on two feet: how far the centre of mass (Winter's segment table) is inside the
                      feet's outline on the worst frame (< 0 = outside).
  sit_* / stand_*     trunk lean peak (capture: 42-72 deg sitting down, 32-56 standing up: people fold forward), the
                      centre of mass against the feet half way down (people stay over their feet) and as the hips leave
                      the seat, the hip speed as it meets the seat (people drop the last bit: 0.05-0.8 m/s, not 0).
  hand_hits, joints_over, finger_jumps, grip_gap_mm, prop_jump_mm (shots only): the kit's own checks, every frame.
Not everything a viewer sees is a number here: read the contact sheet too (bench.py strip).
"""
import math, json, struct, sys, os
import numpy as np

FPS = 24.0
SIDES = ('l', 'r')
JOINTS = ['pelvis', 'spine', 'chest', 'neck', 'head', 'head_top'] + [j + '_' + s for s in SIDES for j in
          ('shoulder', 'elbow', 'wrist', 'hand', 'hip', 'knee', 'ankle', 'ball', 'toe')]
BONES = ['pelvis', 'spine', 'spine2', 'chest', 'neck', 'head'] + [b + '_' + s for s in SIDES for b in
         ('clav', 'upperarm', 'forearm', 'hand', 'thigh', 'calf', 'foot')]
PARENT = {'spine': 'pelvis', 'spine2': 'spine', 'chest': 'spine2', 'neck': 'chest', 'head': 'neck'}
for _s in SIDES:
    PARENT.update({'clav_' + _s: 'chest', 'upperarm_' + _s: 'clav_' + _s, 'forearm_' + _s: 'upperarm_' + _s,
                   'hand_' + _s: 'forearm_' + _s, 'thigh_' + _s: 'pelvis', 'calf_' + _s: 'thigh_' + _s, 'foot_' + _s: 'calf_' + _s})
# our rig (MPFB game-engine rig) and the CMU skeleton -> the common names. (bone, 'head' | 'tail') for positions.
OURS_POS = {'pelvis': ('pelvis', 0), 'spine': ('spine_02', 0), 'chest': ('spine_03', 0), 'neck': ('neck_01', 0),
            'head': ('head', 0), 'head_top': ('head', 1)}
OURS_ROT = {'pelvis': 'pelvis', 'spine': 'spine_01', 'spine2': 'spine_02', 'chest': 'spine_03', 'neck': 'neck_01', 'head': 'head'}
CMU_POS = {'pelvis': 'root', 'spine': 'upperback', 'chest': 'thorax', 'neck': 'lowerneck', 'head': 'head', 'head_top': 'head_end'}
CMU_ROT = {'pelvis': 'root', 'spine': 'lowerback', 'spine2': 'upperback', 'chest': 'thorax', 'neck': 'lowerneck', 'head': 'head'}
for _s in SIDES:
    OURS_POS.update({'shoulder_' + _s: ('upperarm_' + _s, 0), 'elbow_' + _s: ('lowerarm_' + _s, 0), 'wrist_' + _s: ('hand_' + _s, 0),
                     'hand_' + _s: ('middle_01_' + _s, 0), 'hip_' + _s: ('thigh_' + _s, 0), 'knee_' + _s: ('calf_' + _s, 0),
                     'ankle_' + _s: ('foot_' + _s, 0), 'ball_' + _s: ('ball_' + _s, 0), 'toe_' + _s: ('ball_' + _s, 1)})
    OURS_ROT.update({'clav_' + _s: 'clavicle_' + _s, 'upperarm_' + _s: 'upperarm_' + _s, 'forearm_' + _s: 'lowerarm_' + _s,
                     'hand_' + _s: 'hand_' + _s, 'thigh_' + _s: 'thigh_' + _s, 'calf_' + _s: 'calf_' + _s, 'foot_' + _s: 'foot_' + _s})
    CMU_POS.update({'shoulder_' + _s: _s + 'humerus', 'elbow_' + _s: _s + 'radius', 'wrist_' + _s: _s + 'wrist', 'hand_' + _s: _s + 'fingers',
                    'hip_' + _s: _s + 'femur', 'knee_' + _s: _s + 'tibia', 'ankle_' + _s: _s + 'foot', 'ball_' + _s: _s + 'toes',
                    'toe_' + _s: _s + 'toes_end'})
    CMU_ROT.update({'clav_' + _s: _s + 'clavicle', 'upperarm_' + _s: _s + 'humerus', 'forearm_' + _s: _s + 'radius', 'hand_' + _s: _s + 'wrist',
                    'thigh_' + _s: _s + 'femur', 'calf_' + _s: _s + 'tibia', 'foot_' + _s: _s + 'foot'})

# ---- the bands. (low, high, unit, what). None = open on that side. "real" (what capture measured) is in REAL below.
BANDS = {
    'foot_slide_mm':    (None, 120.0, 'mm', 'worst drift of a planted, weight-bearing foot in one stance'),
    'foot_slide_mm_s':  (None, 330.0, 'mm/s', 'fastest a planted foot moved'),
    'foot_wobble_mm':   (None, 55.0, 'mm', 'planted foot moving up and down'),
    'foot_sink_mm':     (None, 10.0, 'mm', 'sole under the floor (shots only: the floor is known)'),
    'foot_float_mm':    (None, 15.0, 'mm', 'planted sole above the floor (shots only)'),
    'pops':             (None, 2.0, 'n/10 s', 'one-frame snaps of a joint position (events per 10 s, per shot if shorter)'),
    'rot_pops':         (None, 2.0, 'n/10 s', 'one-frame snaps of a joint rotation'),
    'pop_worst':        (None, 25.0, 'x', 'the worst snap: how many times it stands out from the frames around it'),
    'reach_peaks':      (None, 3.0, 'n', 'speed peaks in a hand reach (median; 1 = one bell)'),
    'reach_peak_at':    (0.25, 0.75, 'share', 'where the speed peak sits in a reach (median)'),
    'reach_peak_mean':  (1.25, 2.1, 'ratio', 'peak / mean hand speed in a reach (median; constant speed = 1.0)'),
    'reach_bow':        (0.05, 0.6, 'share', 'how far the hand path bows off the straight line (median)'),
    'reach_twins':      (None, 0.2, 'share', 'reaches whose speed curve is exactly an eased tween (smoothstep or flat)'),
    'lead_spread_ms':   (20.0, None, 'ms', 'spread of the starts of eyes / head / trunk / hand round a reach (median; 0 = all on one frame)'),
    'lead_joined':      (2.0, None, 'n', 'how many of head, trunk, shoulder move with a reach (mean)'),
    'torso_share':      (0.025, None, 'share', 'shoulder travel / hand travel in a reach (median)'),
    'frozen_share':     (None, 0.10, 'share', 'joint-frames turning under FROZEN_DEG_S'),
    'still_longest_s':  (None, 0.10, 's', 'longest time the whole body is dead still'),
    'com_margin_mm':    (-60.0, None, 'mm', 'centre of mass inside the feet when standing still (worst frame; < 0 = outside)'),
    'sit_lean_deg':     (35.0, 75.0, 'deg', 'trunk lean peak while sitting down'),
    'sit_com_mid_cm':   (None, 9.0, 'cm', 'centre of mass outside the feet half way down (< 0 = over the feet)'),
    'sit_seat_m_s':     (0.04, 0.9, 'm/s', 'hip speed as it meets the seat (people drop the last bit)'),
    'sit_dur_s':        (0.4, 2.2, 's', 'time from standing to seated'),
    'stand_lean_deg':   (28.0, 70.0, 'deg', 'trunk lean peak while standing up'),
    'stand_com_off_cm': (None, 25.0, 'cm', 'centre of mass behind the feet as the hips leave the seat'),
    'stand_dur_s':      (0.25, 2.0, 's', 'time from seat to standing'),
    'hand_hits':        (None, 0.0, 'n', 'frames with hand skin through a held prop (human.hand_check)'),
    'joints_over':      (None, 0.0, 'n', 'frames with a joint past its range (limits.check)'),
    'finger_jumps':     (None, 0.0, 'n', 'one-frame finger jumps (checks.Steady)'),
    'grip_gap_mm':      (None, 5.0, 'mm', 'held prop away from the hand skin (checks.rest_gap, worst)'),
    'prop_jump_mm':     (None, 60.0, 'mm', 'a prop that teleports: worst one-frame step beyond its neighbours'),
}
# what the reference capture measured (python3 motion_score.py real, 47 CMU clips, 22 Dec 2026): metric -> (low, median,
# high) over the clips where it could be measured. foot_sink / foot_float and the kit checks need our floor and meshes.
REAL = {
    'foot_slide_mm':     (2.016, 36.273, 116.644),   # band (None, 120.0): 46 of 46 clips pass
    'foot_slide_mm_s':   (11.305, 142.912, 316.979),   # band (None, 330.0): 46 of 46 clips pass
    'foot_wobble_mm':    (2.497, 19.731, 54.359),   # band (None, 55.0): 46 of 46 clips pass
    'pops':              (0.0, 0.0, 2.0),   # band (None, 2.0): 47 of 47 clips pass
    'rot_pops':          (0.0, 0.0, 2.0),   # band (None, 2.0): 47 of 47 clips pass
    'pop_worst':         (0.0, 0.0, 22.3),   # band (None, 25.0): 47 of 47 clips pass
    'reach_peaks':       (1.0, 1.0, 3.0),   # band (None, 3.0): 35 of 35 clips pass
    'reach_peak_at':     (0.285, 0.5, 0.94),   # band (0.25, 0.75): 34 of 35 clips pass
    'reach_peak_mean':   (1.3, 1.59, 1.99),   # band (1.25, 2.1): 35 of 35 clips pass
    'reach_bow':         (0.07, 0.165, 0.559),   # band (0.05, 0.6): 35 of 35 clips pass
    'reach_twins':       (0.0, 0.0, 0.0),   # band (None, 0.2): 35 of 35 clips pass
    'lead_spread_ms':    (21.0, 208.5, 437.5),   # band (20.0, None): 34 of 34 clips pass
    'lead_joined':       (3.0, 3.0, 3.0),   # band (2.0, None): 35 of 35 clips pass
    'torso_share':       (0.029, 0.412, 1.835),   # band (0.025, None): 35 of 35 clips pass
    'frozen_share':      (0.001, 0.01, 0.079),   # band (None, 0.1): 47 of 47 clips pass
    'still_longest_s':   (0.0, 0.0, 0.0),   # band (None, 0.1): 47 of 47 clips pass
    'com_margin_mm':     (-58.812, 44.42, 89.107),   # band (-60.0, None): 33 of 33 clips pass
    'sit_lean_deg':      (42.2, 52.15, 71.6),   # band (35.0, 75.0): 8 of 8 clips pass
    'sit_com_mid_cm':    (-7.4, -5.6, 6.8),   # band (None, 9.0): 8 of 8 clips pass
    'sit_seat_m_s':      (0.05, 0.4, 0.79),   # band (0.04, 0.9): 8 of 8 clips pass
    'sit_dur_s':         (0.42, 0.77, 2.04),   # band (0.4, 2.2): 8 of 8 clips pass
    'stand_lean_deg':    (32.0, 43.4, 55.8),   # band (28.0, 70.0): 9 of 9 clips pass
    'stand_com_off_cm':  (-1.0, 4.1, 22.7),   # band (None, 25.0): 9 of 9 clips pass
    'stand_dur_s':       (0.29, 0.71, 1.79),   # band (0.25, 2.0): 9 of 9 clips pass
}

LOW = 0.016            # a contact point within this (m) of its own low level is on the floor
EDGE = 1               # frames dropped at each end of a stance (touch-down and lift-off are moving contacts)
STANCE_MIN = 0.17      # s: shorter low spells are not stances
LEVEL_WIN = 0.6        # s: a contact point's floor level = its lowest height within this time either side
TOUCH_V = 0.35         # m/s: a planted foot faster than this at the start or end of a stance is touching down / lifting off
SHUFFLE_S = 0.4        # s: a planted foot that moves fast for no longer than this, while the other foot stands, took a low step
TOUCH_FRAMES = 4       # at most this many frames are cut off each end for that
SLIDE_WIN = 3          # frames over which a planted foot's speed is taken
POP_MM = 12.0          # second difference (mm per frame^2 at 24 fps) a snap must exceed ...
POP_RATIO = 9.0        # ... and stand out this much from the frames around it
POP_DEG = 12.0         # the same for a joint's local rotation (deg per frame^2)
POP_JOINTS = ('pelvis', 'chest', 'head', 'shoulder', 'elbow', 'wrist')
POP_BONES = ('spine', 'spine2', 'chest', 'neck', 'head', 'upperarm', 'forearm')
REACH_MIN = 0.12       # m: smaller hand moves are not judged as reaches
REACH_V = 0.07         # m/s: a hand slower than this is not moving
WALK_V = 0.35          # m/s: pelvis faster than this = walking (arm swing is not a reach)
FROZEN_DEG_S = 0.3
STILL_MM_S = 1.5
STATIC_V = 0.10        # m/s: centre of mass slower than this ...
STATIC_S = 0.6         # ... for this long, on two planted feet = standing still (balance is judged)
FOOT_HALF = 0.04       # m: half foot width (the contact points lie on the foot's centre line)
SEAT_S = 1.0           # s: low hips for at least this long = sitting (shorter = a squat, a pick-up)
SEAT_NEAR = 0.015      # m: hips within this of their resting seat height are on the seat
SEATED = 0.78          # hip height under this share of standing height = sitting (or on the way)
# Winter (2009), Biomechanics and Motor Control of Human Movement, table 4.1: mass share, centre from the proximal end
SEGMENTS = [('trunk', 0.497, 0.50), ('headneck', 0.081, 0.55)] + [(n + '_' + s, m, c) for s in SIDES for n, m, c in
            (('upperarm', 0.028, 0.436), ('forearm', 0.016, 0.430), ('hand', 0.006, 0.506),
             ('thigh', 0.100, 0.433), ('shank', 0.0465, 0.433), ('foot', 0.0145, 0.50))]


class Track:
    """joint positions and bone rotations over time. pos[name] (n, 3) metres, z up; rot[name] (n, 3, 3) world.
    extra: 'gaze' (n, 3) world direction of the eyes (shots only)."""
    def __init__(self, fps, pos, rot, extra=None, name=''):
        self.fps = float(fps); self.pos = pos; self.rot = rot; self.extra = extra or {}; self.name = name
        self.n = len(next(iter(pos.values()))); self.dt = 1.0 / self.fps

    def cut(self, t0, t1):
        a = max(0, int(round(t0 * self.fps))); b = min(self.n, int(round(t1 * self.fps)))
        return Track(self.fps, {k: v[a:b] for k, v in self.pos.items()}, {k: v[a:b] for k, v in self.rot.items()},
                     {k: (v[a:b] if isinstance(v, np.ndarray) else v) for k, v in self.extra.items()}, self.name)


# ---------- raw capture: a CMU clip as .glb (38 joints, y up, metres, 60 fps) ----------
def _quat_mat(q):
    """(n, 4) xyzw -> (n, 3, 3)"""
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    x, y, z, w = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def load_glb(path, fps=FPS, t0=0.0, t1=None):
    """a skeleton-only glTF binary -> Track at <fps> (linear resample of the local channels, then forward kinematics)"""
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]; js = json.loads(b[20:20 + n]); bin_ = b[20 + n + 8:]
    def acc(i):
        a = js['accessors'][i]; bv = js['bufferViews'][a['bufferView']]
        w = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(bin_, np.float32, a['count'] * w, off).reshape(a['count'], w).astype(np.float64)
    nodes = js['nodes']; an = js['animations'][0]
    dur = max(js['accessors'][s['input']]['max'][0] for s in an['samplers'])
    t1 = dur if t1 is None else min(t1, dur)
    ts = np.arange(t0, t1 + 1e-9, 1.0 / fps); m = len(ts)
    loc_q = {}; loc_t = {}
    for ch in an['channels']:
        s = an['samplers'][ch['sampler']]; tt = acc(s['input'])[:, 0]; v = acc(s['output']); i = ch['target']['node']
        if ch['target']['path'] == 'rotation':
            v = v.copy()
            for k in range(1, len(v)):                    # keep neighbours on the same hemisphere before blending
                if np.dot(v[k], v[k - 1]) < 0: v[k] = -v[k]
            loc_q[i] = np.stack([np.interp(ts, tt, v[:, c]) for c in range(4)], -1)
        elif ch['target']['path'] == 'translation':
            loc_t[i] = np.stack([np.interp(ts, tt, v[:, c]) for c in range(3)], -1)
    parent = {}
    for i, nd in enumerate(nodes):
        for c in nd.get('children') or []: parent[c] = i
    Rw = {}; Pw = {}
    def fk(i):
        if i in Rw: return
        nd = nodes[i]
        q = loc_q.get(i); R = _quat_mat(q) if q is not None else np.repeat(_quat_mat(np.array([nd.get('rotation', [0, 0, 0, 1])], float)), m, 0)
        T = loc_t.get(i); T = T if T is not None else np.repeat(np.array([nd.get('translation', [0, 0, 0])], float), m, 0)
        if i in parent:
            fk(parent[i]); p = parent[i]
            Rw[i] = Rw[p] @ R; Pw[i] = Pw[p] + np.einsum('nij,nj->ni', Rw[p], T)
        else: Rw[i] = R; Pw[i] = T
    for i in range(len(nodes)): fk(i)
    C = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])      # y up -> z up
    ix = {nd['name']: i for i, nd in enumerate(nodes)}
    pos = {k: Pw[ix[v]] @ C.T for k, v in CMU_POS.items()}
    rot = {k: C @ Rw[ix[v]] @ C.T for k, v in CMU_ROT.items()}
    still = [k for k, v in CMU_ROT.items() if ix[v] not in loc_q or np.ptp(loc_q[ix[v]], axis=0).max() < 1e-6]
    return Track(fps, pos, rot, {'unmeasured': still}, name=os.path.basename(path).split('.')[0])


# ---------- small helpers ----------
def _speed(p, dt):
    """(n, 3) -> (n,) speed, central differences"""
    if len(p) < 3: return np.zeros(len(p))
    return np.linalg.norm(np.gradient(p, dt, axis=0), axis=1)

def _smooth(x, k=1):
    for _ in range(k):
        x = np.convolve(np.concatenate([x[:1], x, x[-1:]]), [0.25, 0.5, 0.25], 'valid')
    return x

def _angle(Ra, Rb):
    """angle (deg) between rotation stacks"""
    tr = np.einsum('nij,nij->n', Ra, Rb)
    return np.degrees(np.arccos(np.clip((tr - 1.0) * 0.5, -1.0, 1.0)))

def _ang_speed(R, dt, span=1):
    """(n, 3, 3) -> (n,) deg/s over +-span frames"""
    n = len(R); out = np.zeros(n)
    if n < 2 * span + 1: return out
    a = _angle(R[:-2 * span], R[2 * span:]) / (2 * span * dt)
    out[span:n - span] = a; out[:span] = a[0]; out[n - span:] = a[-1]
    return out

def _local(tr, b):
    p = PARENT.get(b)
    return tr.rot[b] if p is None else np.einsum('nji,njk->nik', tr.rot[p], tr.rot[b])

def _runs(mask, min_len=1):
    """[(a, b)] with mask true on a..b-1"""
    out = []; a = None
    for i, m in enumerate(mask):
        if m and a is None: a = i
        if not m and a is not None:
            if i - a >= min_len: out.append((a, i))
            a = None
    if a is not None and len(mask) - a >= min_len: out.append((a, len(mask)))
    return out

def _hull(pts):
    """convex hull of 2D points, counter-clockwise"""
    pts = sorted(set(map(tuple, np.round(pts, 5))))
    if len(pts) <= 2: return np.array(pts)
    def half(ps):
        h = []
        for p in ps:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h
    lo = half(pts); up = half(pts[::-1])
    return np.array(lo[:-1] + up[:-1])

def _outside(p, hull):
    """signed distance (m) of 2D point p to a convex hull: > 0 outside, < 0 inside"""
    if len(hull) == 0: return float('nan')
    if len(hull) == 1: return float(np.linalg.norm(p - hull[0]))
    best = None; inside = len(hull) >= 3
    for i in range(len(hull)):
        a = hull[i]; b = hull[(i + 1) % len(hull)]; ab = b - a
        u = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-12), 0, 1)
        d = np.linalg.norm(p - (a + u * ab)); best = d if best is None else min(best, d)
        if inside and (ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) < 0: inside = False
    return -best if inside else best

def _heading(tr):
    """(n, 3, 3): columns = forward, left, up of the pelvis, from the hip joints (same on any skeleton)"""
    left = tr.pos['hip_l'] - tr.pos['hip_r']; left[:, 2] = 0
    left /= np.maximum(np.linalg.norm(left, axis=1, keepdims=True), 1e-9)
    up = np.zeros_like(left); up[:, 2] = 1
    fwd = np.cross(left, up)
    return np.stack([fwd, left, up], -1)


# ---------- posture ----------
def posture(tr):
    """hip height against standing height, and when the figure sits: {'r' (n,) ~1 standing / ~0.6 on a chair, 'hz' hip
    height (smoothed), 'lean' trunk angle from upright (deg), 'seated' mask (on the way down or up counts),
    'on_seat' mask (hips resting at seat height: the feet carry no weight), 'runs' [(a, b, seat_z)]}"""
    P = tr.pos
    leg = np.mean([np.linalg.norm(P['hip_' + s] - P['knee_' + s], axis=1).mean() + np.linalg.norm(P['knee_' + s] - P['ankle_' + s], axis=1).mean() for s in SIDES])
    floor = min(np.percentile(P['ankle_' + s][:, 2], 10) for s in SIDES)
    hip = 0.5 * (P['hip_l'] + P['hip_r']); r = (hip[:, 2] - floor) / leg
    sh = 0.5 * (P['shoulder_l'] + P['shoulder_r']) - hip
    lean = np.degrees(np.arccos(np.clip(sh[:, 2] / np.linalg.norm(sh, axis=1), -1, 1)))
    hz = _smooth(hip[:, 2], 1); seated = r < SEATED; on = np.zeros(tr.n, bool); runs = []
    for a, b in _runs(seated, int(SEAT_S * tr.fps)):
        seat_z = float(np.percentile(hz[a:b], 10)); runs.append((a, b, seat_z)); on[a:b] = hz[a:b] < seat_z + SEAT_NEAR
    return {'r': r, 'hz': hz, 'hip': hip, 'lean': lean, 'seated': seated, 'on_seat': on, 'runs': runs}


# ---------- feet ----------
def _heels(tr):
    """a heel point per foot, rigid in the foot bone: under and behind the ankle at the height of the ball joint,
    taken on the flattest frame. The same construction on our rig and on capture (neither has a heel joint)."""
    out = {}
    for s in SIDES:
        an = tr.pos['ankle_' + s]; ba = tr.pos['ball_' + s]; R = tr.rot['foot_' + s]
        i0 = int(np.argmin(an[:, 2] + ba[:, 2] + 2.0 * np.abs(an[:, 2] - np.percentile(an[:, 2], 10))))
        f = ba[i0] - an[i0]; L = np.linalg.norm(f[:2]); f[2] = 0; f /= max(np.linalg.norm(f), 1e-9)
        h = an[i0] - f * 0.30 * L; h[2] = ba[i0, 2]
        out[s] = an + np.einsum('nij,j->ni', R, R[i0].T @ (h - an[i0]))
    return out

def _local_min(z, w):
    """running minimum of z over +-w frames"""
    n = len(z); return np.array([z[max(0, i - w):i + w + 1].min() for i in range(n)])

def feet(tr, post=None):
    """stances of each foot and how far the planted foot travelled. A contact point is on the floor while it is within
    LOW of its own lowest height in the second around it (a capture floor is never level, and ours has steps), a foot is
    planted while its heel or ball is; touch-down and lift-off frames (still moving, at most TOUCH_FRAMES) are cut off.
    Returns (metrics, detail, contact) with contact[s] = {'heel' | 'ball' | 'toe': (points (n, 3), low mask (n,))}."""
    dt = tr.dt; heels = _heels(tr); det = []; contact = {}; slide = []; vmax = []; wob = []
    w = int(round(LEVEL_WIN * tr.fps)); F = {}
    on_seat = (post or posture(tr))['on_seat']            # seated people do slide their feet: only feet that carry weight are judged
    for s in SIDES:
        pts = {'heel': heels[s], 'ball': tr.pos['ball_' + s], 'toe': tr.pos['toe_' + s]}
        low = {k: p[:, 2] < _local_min(p[:, 2], w) + LOW for k, p in pts.items()}
        step = {k: np.concatenate([np.zeros((1, 2)), np.diff(pts[k][:, :2], axis=0)]) for k in ('heel', 'ball')}
        mv = np.zeros((tr.n, 2)); best = np.full(tr.n, np.inf)
        for k in ('heel', 'ball'):                        # the better-anchored of heel and ball carries the foot this frame
            ok = low[k] & np.concatenate([[False], low[k][:-1]]); d = np.linalg.norm(step[k], axis=1)
            take = ok & (d < best); mv[take] = step[k][take]; best = np.where(take, d, best)
        F[s] = dict(pts=pts, low=low, mv=mv, sp=np.where(np.isfinite(best), best, 0.0) / dt, planted=low['heel'] | low['ball'])
    for s in SIDES:                                       # a quick low step beside a planted other foot is a step (people shuffle), not a slide
        f = F[s]; o = F['r' if s == 'l' else 'l']; f['shuffle'] = np.zeros(tr.n, bool)
        for a, b in _runs(f['planted'] & (f['sp'] > TOUCH_V)):
            if (b - a) * dt <= SHUFFLE_S and (o['planted'][a:b] & (o['sp'][a:b] < TOUCH_V)).mean() >= 0.8: f['shuffle'][a:b] = True
    for s in SIDES:
        f = F[s]; pts, low, mv, sp = f['pts'], f['low'], f['mv'], f['sp']
        stance = np.zeros(tr.n, bool)
        for a, b in _runs(f['planted'] & ~f['shuffle'], max(3, int(round(STANCE_MIN * tr.fps)))):
            a2 = a + 1; b2 = b
            for _ in range(TOUCH_FRAMES):
                if b2 - a2 > 2 and sp[a2] > TOUCH_V: a2 += 1
                if b2 - a2 > 2 and sp[b2 - 1] > TOUCH_V: b2 -= 1
            if b2 - a2 < max(2, int(round(STANCE_MIN * tr.fps)) - 1): continue
            stance[a2:b2] = True
            for a3, b3 in _runs(~on_seat[a2:b2], 3):      # the loaded parts of the stance
                a3 += a2; b3 += a2
                path = np.concatenate([np.zeros((1, 2)), np.cumsum(mv[a3:b3], axis=0)])  # where the anchor drifted to (noise cancels)
                d = float(np.linalg.norm(path - path[0], axis=1).max() * 1000.0)
                ww = min(SLIDE_WIN, len(path) - 1)
                v = float(np.linalg.norm(path[ww:] - path[:-ww], axis=1).max() / (ww * dt) * 1000.0)
                z = np.minimum(pts['heel'][a3:b3, 2], pts['ball'][a3:b3, 2])
                slide.append(d); vmax.append(v); wob.append(float(np.ptp(z) * 1000.0))
                det.append({'foot': s, 'frames': [int(a3), int(b3)], 'slide_mm': round(d, 1), 'max_mm_s': round(v, 0)})
        contact[s] = {k: (pts[k], low[k] & stance) for k in pts}
        contact[s]['stance'] = stance
    m = {'foot_slide_mm': max(slide) if slide else None, 'foot_slide_mm_s': max(vmax) if vmax else None,
         'foot_wobble_mm': max(wob) if wob else None}
    det.sort(key=lambda r: -r['slide_mm'])
    return m, {'stances': len(det), 'worst_stances': det[:5]}, contact


# ---------- pops ----------
def _pop_scan(d, abs_min, ratio):
    """indices where d stands out from the frames around it (not its direct neighbours, which a snap also lifts)"""
    hits = []
    for i in np.nonzero(d > abs_min)[0]:
        nb = np.concatenate([d[max(0, i - 6):max(0, i - 1)], d[i + 2:i + 7]])
        if len(nb) < 4: continue
        ref = max(float(np.median(nb)), abs_min / ratio)
        if d[i] > ratio * ref and d[i] >= d[max(0, i - 1):i + 2].max(): hits.append((int(i), float(d[i]), float(d[i] / ref)))
    return hits

def _events(hits):
    """[(frame, joint, value, ratio)] -> one row per frame (neighbouring frames merged): (frame, [joints], worst value, ratio)"""
    out = []
    for f, j, v, r in sorted(hits):
        if out and f - out[-1][0] <= 1 + (out[-1][4] - out[-1][0]):
            o = out[-1]; o[1].append(j); o[4] = f
            if v > o[2]: o[2], o[3] = v, r
        else: out.append([f, [j], v, r, f])
    return [(o[0], sorted(set(o[1])), o[2], o[3]) for o in sorted(out, key=lambda o: -o[2])]

def pops(tr, extra_pos=None):
    """one-frame snaps, counted as events per 10 s. Position: |p[i-1] - 2 p[i] + p[i+1]| in mm (scaled to 24 fps);
    rotation: the change of a joint's local angular step in deg. Feet and knees are left out of the position test (a
    heel strike IS a one-frame stop that runs up the leg; foot slide covers the feet)."""
    k = (tr.fps / FPS) ** 2; out = []; rout = []; per10 = 10.0 / max(tr.n * tr.dt, 10.0)
    series = {j: tr.pos[j] for j in JOINTS if j.split('_')[0] in POP_JOINTS}
    series.update(extra_pos or {})
    for j, p in series.items():
        if len(p) < 12: continue
        d = np.zeros(len(p)); d[1:-1] = np.linalg.norm(p[:-2] - 2 * p[1:-1] + p[2:], axis=1) * 1000.0 * k
        out += [(f, j, round(v, 1), round(r, 1)) for f, v, r in _pop_scan(d, POP_MM, POP_RATIO)]
    for b in BONES:
        if b.split('_')[0] not in POP_BONES or tr.n < 12: continue
        L = _local(tr, b)
        w = np.einsum('nji,njk->nik', L[:-1], L[1:])                 # step i -> i+1
        d = np.zeros(tr.n); d[1:-1] = _angle(w[:-1], w[1:]) * k
        rout += [(f, b, round(v, 1), round(r, 1)) for f, v, r in _pop_scan(d, POP_DEG, POP_RATIO)]
    ev = _events(out); rev = _events(rout)
    worst = max([e[3] for e in ev + rev], default=0.0)
    return {'pops': len(ev) * per10, 'rot_pops': len(rev) * per10, 'pop_worst': worst}, {'pops': ev[:8], 'rot_pops': rev[:8]}


# ---------- reaches ----------
def _channels(tr):
    """speed signals of the parts that take part in a reach"""
    H = _heading(tr); dt = tr.dt
    def in_pelvis(p): return np.einsum('nji,nj->ni', H, p - tr.pos['pelvis'])
    ch = {'head': _ang_speed(tr.rot['head'], dt), 'trunk': _ang_speed(tr.rot['chest'], dt),
          'pelvis': _speed(tr.pos['pelvis'], dt) * np.array(1.0)}
    for s in SIDES:
        ch['hand_' + s] = _smooth(_speed(in_pelvis(tr.pos['wrist_' + s]), dt))
        ch['shoulder_' + s] = _smooth(_speed(in_pelvis(tr.pos['shoulder_' + s]), dt))
    if 'gaze' in tr.extra:
        g = tr.extra['gaze']; c = np.clip(np.einsum('ni,ni->n', g[:-1], g[1:]), -1, 1)
        ch['eyes'] = np.concatenate([[0.0], np.degrees(np.arccos(c)) / dt])
    return ch, in_pelvis

LEAD_WIN = 0.5         # s: a channel's start counts for a reach when it lies within this of the hand's start
LEAD_MIN = {'eyes': 40.0, 'head': 12.0, 'trunk': 5.0, 'shoulder': 0.035}      # peak a channel needs to count as moving (deg/s, m/s)

def _onset(sig, a, b, frac=0.15):
    """walk back / forward from the peak of sig in a..b to where it falls under frac of the peak: (onset, offset, peak)"""
    if b - a < 2: return None
    i = a + int(np.argmax(sig[a:b])); pk = sig[i]; lo = i; hi = i
    while lo > a and sig[lo - 1] > frac * pk: lo -= 1
    while hi < b - 1 and sig[hi + 1] > frac * pk: hi += 1
    return lo, hi, float(pk)

def _spread(lead):
    """spread (ms) of the starts of eyes, head, trunk and hand. The shoulder is left out: it is tied to the hand."""
    v = [x for k, x in lead.items() if k != 'shoulder']
    return (max(v) - min(v)) if len(v) > 1 else None

def reaches(tr):
    """every hand move over REACH_MIN while not walking: speed profile, path, who leads, torso share"""
    ch, in_pelvis = _channels(tr); dt = tr.dt; n = tr.n; out = []
    walk = _smooth(ch['pelvis'], 3) > WALK_V
    for s in SIDES:
        v = ch['hand_' + s]; q = in_pelvis(tr.pos['wrist_' + s])
        for a, b in _runs(v > REACH_V, 3):
            # split where the speed dips deep between two lobes (out and back without a pause)
            cuts = [a]; pk = v[a:b].max(); i = a + 1
            while i < b - 1:
                if v[i] < 0.3 * pk and v[i] <= v[i - 1] and v[i] <= v[i + 1] and i - cuts[-1] >= 3: cuts.append(i)
                i += 1
            cuts.append(b)
            for a1, b1 in zip(cuts[:-1], cuts[1:]):
                if b1 - a1 < max(4, int(0.2 * tr.fps)) or walk[a1:b1].mean() > 0.3: continue
                p = q[a1:b1 + 1] if b1 < n else q[a1:b1]; chord = np.linalg.norm(p[-1] - p[0])
                if chord < REACH_MIN: continue
                vv = v[a1:b1]; pkv = float(vv.max()); ipk = int(np.argmax(vv))
                keep = np.nonzero(vv > 0.1 * pkv)[0]; u0, u1 = keep[0], keep[-1] + 1
                vv2 = vv[u0:u1]
                peaks = 0
                for i in range(len(vv2)):                 # local maxima worth > 25 % of the main peak with a real dip between
                    if vv2[i] >= vv2[max(0, i - 1)] and vv2[i] >= vv2[min(len(vv2) - 1, i + 1)] and vv2[i] > 0.25 * pkv:
                        l = vv2[:i]; r = vv2[i + 1:]
                        dl = vv2[i] - l.min() if len(l) else vv2[i]; dr = vv2[i] - r.min() if len(r) else vv2[i]
                        if i == ipk - u0 or min(dl, dr) > 0.2 * pkv:
                            if i == 0 or vv2[i] > vv2[i - 1]: peaks += 1
                line = (p[-1] - p[0]) / max(chord, 1e-9); off = (p - p[0]) - np.outer((p - p[0]) @ line, line)
                bow = float(np.linalg.norm(off, axis=1).max() / chord)
                # an eased tween: the normalised speed curve IS the ease's derivative (smoothstep 6u(1-u), or flat)
                u = (np.arange(len(vv2)) + 0.5) / len(vv2); nv = vv2 / max(vv2.mean(), 1e-9)
                twin = min(float(np.sqrt(np.mean((nv - 6 * u * (1 - u) / (6 * u * (1 - u)).mean()) ** 2))),
                           float(np.sqrt(np.mean((nv - 1.0) ** 2))))
                # who starts when: each channel's own start nearest the hand's start (within LEAD_WIN either side)
                ho = _onset(v, a1, b1); lead = {'hand': 0.0}; joined = 0
                w0 = max(0, ho[0] - int(LEAD_WIN * tr.fps)); w1 = min(n, b1 + int(0.25 * tr.fps))
                for cname in ('eyes', 'head', 'trunk', 'shoulder'):
                    sig = ch.get(cname if cname != 'shoulder' else 'shoulder_' + s)
                    if sig is None or w1 - w0 < 4: continue
                    pk = float(sig[w0:w1].max())
                    if pk < LEAD_MIN[cname]: continue
                    joined += cname != 'eyes'
                    starts = [a_ + w0 for a_, b_ in _runs(sig[w0:w1] > max(0.25 * pk, 0.5 * LEAD_MIN[cname])) if a_ > 0]   # a_ == 0: already moving
                    starts = [x for x in starts if abs(x - ho[0]) <= LEAD_WIN * tr.fps]
                    if starts: lead[cname] = round((min(starts, key=lambda x: abs(x - ho[0])) - ho[0]) * dt * 1000.0)
                sh = tr.pos['shoulder_' + s]; wr = tr.pos['wrist_' + s]; e = min(b1, n - 1)
                torso = float(np.linalg.norm(sh[e] - sh[a1]) / max(np.linalg.norm(wr[e] - wr[a1]), 1e-9))
                out.append({'hand': s, 'frames': [int(a1), int(b1)], 'cm': round(chord * 100, 1), 'dur_s': round((b1 - a1) * dt, 2),
                            'peaks': peaks, 'peak_at': round((ipk - u0 + 0.5) / max(u1 - u0, 1), 2),
                            'peak_mean': round(pkv / max(float(vv2.mean()), 1e-9), 2), 'bow': round(bow, 3), 'twin_rms': round(twin, 3),
                            'lead_ms': lead, 'joined': joined, 'spread_ms': _spread(lead),
                            'torso_share': round(torso, 3), 'trunk_deg': round(float(_angle(tr.rot['chest'][a1:a1 + 1], tr.rot['chest'][e:e + 1])[0]), 1)})
    med = lambda k: float(np.median([r[k] for r in out if r[k] is not None])) if [r for r in out if r[k] is not None] else None
    m = {'reach_peaks': med('peaks'), 'reach_peak_at': med('peak_at'), 'reach_peak_mean': med('peak_mean'), 'reach_bow': med('bow'),
         'reach_twins': float(np.mean([r['twin_rms'] < TWIN_RMS for r in out])) if out else None,
         'lead_spread_ms': med('spread_ms'), 'lead_joined': float(np.mean([r['joined'] for r in out])) if out else None,
         'torso_share': med('torso_share')}
    return m, {'n': len(out), 'reaches': out}

TWIN_RMS = 0.045       # normalised speed curve this close (rms) to smoothstep's or to flat = an eased tween, not a person


# ---------- frozen joints, stillness ----------
def frozen(tr):
    span = max(1, int(round(0.08 * tr.fps))); per = {}
    for b in BONES:
        if b in tr.extra.get('unmeasured', ()): continue      # capture: a bone the skeleton file never moves (CMU clavicles)
        w = _ang_speed(_local(tr, b) if b != 'pelvis' else tr.rot[b], tr.dt, span)
        per[b] = float((w < FROZEN_DEG_S).mean())
    v = np.max([_speed(tr.pos[j], tr.dt) for j in JOINTS], axis=0) * 1000.0
    runs = _runs(v < STILL_MM_S)
    worst = sorted(per.items(), key=lambda kv: -kv[1])[:6]
    return ({'frozen_share': float(np.mean(list(per.values()))), 'still_longest_s': max([b - a for a, b in runs], default=0) * tr.dt},
            {'most_frozen': [(k, round(v_, 2)) for k, v_ in worst if v_ > 0.01], 'slowest_mm_s': round(float(np.percentile(v, 5)), 2)})


# ---------- balance, sitting down, standing up ----------
def com(tr):
    """whole-body centre of mass (n, 3) from Winter's segment table"""
    P = tr.pos; mid = lambda a, b: 0.5 * (P[a] + P[b])
    ends = {'trunk': (mid('hip_l', 'hip_r'), mid('shoulder_l', 'shoulder_r')), 'headneck': (P['neck'], P['head_top'])}
    for s in SIDES:
        ends.update({'upperarm_' + s: (P['shoulder_' + s], P['elbow_' + s]), 'forearm_' + s: (P['elbow_' + s], P['wrist_' + s]),
                     'hand_' + s: (P['wrist_' + s], P['hand_' + s]), 'thigh_' + s: (P['hip_' + s], P['knee_' + s]),
                     'shank_' + s: (P['knee_' + s], P['ankle_' + s]), 'foot_' + s: (P['ankle_' + s], P['toe_' + s])})
    c = 0.0
    for name, m, k in SEGMENTS:
        a, b = ends[name]; c = c + m * (a + (b - a) * k)
    return c

def _support(contact, i, all_feet=False):
    """support polygon on frame i: the low contact points of both feet, widened to the foot's width"""
    pts = []
    for s in SIDES:
        heel, ball, toe = (contact[s][k][0][i, :2] for k in ('heel', 'ball', 'toe'))
        ax = toe - heel; ax = ax / max(np.linalg.norm(ax), 1e-9); side = np.array([-ax[1], ax[0]]) * FOOT_HALF
        for k in ('heel', 'ball', 'toe'):
            p, low = contact[s][k]
            if low[i] or all_feet or (k == 'toe' and contact[s]['ball'][1][i]): pts += [p[i, :2] + side, p[i, :2] - side]
    return _hull(np.array(pts)) if pts else np.zeros((0, 2))

def balance(tr, contact, post=None):
    dt = tr.dt; n = tr.n; post = post or posture(tr)
    c = com(tr); cv = _smooth(_speed(c[:, :2], dt), 2)
    r, hz, lean, seated = post['r'], post['hz'], post['lean'], post['seated']
    out = np.array([_outside(c[i, :2], _support(contact, i)) for i in range(n)])
    static = np.zeros(n, bool)
    for a, b in _runs((cv < STATIC_V) & ~seated & (r > 0.9) & np.isfinite(out) & contact['l']['stance'] & contact['r']['stance'], int(STATIC_S * tr.fps)):
        static[a:b] = True
    m = {'com_margin_mm': float(-out[static].max() * 1000.0) if static.sum() >= 3 else None}
    det = {'static_frames': int(static.sum()), 'seated_frames': int(seated.sum()), 'events': []}
    vz = np.gradient(hz, dt)
    for k in ('sit_lean_deg', 'sit_com_mid_cm', 'sit_seat_m_s', 'sit_dur_s', 'stand_lean_deg', 'stand_com_off_cm', 'stand_dur_s'): m[k] = None
    def feet_out(i): return _outside(c[i, :2], _support(contact, i, all_feet=True)) * 100.0
    W = int(2.5 * tr.fps)
    for a, b, seat_z in post['runs']:
        if a > 0:                                         # sat down: from 5 % of the way down to 1.5 cm over the seat
            top = hz[max(0, a - W):a].max(); i0 = a
            while i0 > 0 and hz[i0] < top - 0.05 * (top - seat_z): i0 -= 1
            i1 = a
            while i1 < b - 1 and hz[i1] > seat_z + SEAT_NEAR: i1 += 1
            if r[i0] > 0.88 and i1 > i0 + 2:
                im = i0 + int(np.argmin(np.abs(hz[i0:i1] - 0.5 * (hz[i0] + seat_z))))
                ev = {'kind': 'sit', 'frames': [int(i0), int(i1)], 'lean_deg': round(float(lean[i0:i1 + 1].max()), 1),
                      'com_mid_cm': round(float(feet_out(im)), 1), 'com_seat_cm': round(float(feet_out(i1)), 1),
                      'seat_m_s': round(float(-vz[max(i0, i1 - 1)]), 2), 'peak_m_s': round(float(-vz[i0:i1 + 1].min()), 2), 'dur_s': round((i1 - i0) * dt, 2)}
                det['events'].append(ev)
                m.update({'sit_lean_deg': ev['lean_deg'], 'sit_com_mid_cm': ev['com_mid_cm'], 'sit_seat_m_s': ev['seat_m_s'], 'sit_dur_s': ev['dur_s']})
        if b < n:                                         # stood up: from 1.5 cm over the seat to 5 % under standing
            top = hz[b:b + W].max(); i0 = b
            while i0 > a and hz[i0] > seat_z + SEAT_NEAR: i0 -= 1
            i1 = b
            while i1 < n - 1 and hz[i1] < top - 0.05 * (top - seat_z): i1 += 1
            if r[i1] > 0.88 and i1 > i0 + 2:
                j0 = max(a, i0 - int(1.0 * tr.fps))
                ev = {'kind': 'stand', 'frames': [int(i0), int(i1)], 'lean_deg': round(float(lean[j0:i1 + 1].max()), 1),
                      'com_off_cm': round(float(feet_out(i0)), 1), 'peak_m_s': round(float(vz[i0:i1 + 1].max()), 2), 'dur_s': round((i1 - i0) * dt, 2)}
                det['events'].append(ev)
                m.update({'stand_lean_deg': ev['lean_deg'], 'stand_com_off_cm': ev['com_off_cm'], 'stand_dur_s': ev['dur_s']})
    return m, det


# ---------- one figure ----------
def judge(metrics):
    """metric values -> {name: {'value', 'band', 'unit', 'ok', 'real', 'what'}} (ok None = not judged)"""
    out = {}
    for k, v in metrics.items():
        lo, hi, unit, what = BANDS[k]
        ok = None if v is None else bool((lo is None or v >= lo - 1e-9) and (hi is None or v <= hi + 1e-9))
        out[k] = {'value': None if v is None else round(float(v), 3), 'band': [lo, hi], 'unit': unit, 'ok': ok,
                  'real': REAL.get(k), 'what': what}
    return out

def score(tr, extra_pos=None):
    """all skeleton metrics of one Track: {'metrics': judge(...), 'detail': {...}, 'fail': [names]}"""
    m = {}; det = {}
    post = posture(tr)
    a, d, contact = feet(tr, post); m.update(a); det['feet'] = d
    a, d = pops(tr, extra_pos); m.update(a); det['pops'] = d
    a, d = reaches(tr); m.update(a); det['reaches'] = d
    a, d = frozen(tr); m.update(a); det['frozen'] = d
    a, d = balance(tr, contact, post); m.update(a); det['balance'] = d
    j = judge(m)
    return {'name': tr.name, 'frames': tr.n, 'fps': tr.fps, 'metrics': j, 'detail': det, 'fail': [k for k, v in j.items() if v['ok'] is False]}


# ---------- in a shot (bpy) ----------
class Recorder:
    """rec = Recorder({'her': P, ...}, fps, props={'card': [objs]}); rec.add(t) after each posed frame (view layer
    updated); rec.report(). Only reads: evaluated pose bones (body, fingers, eyes), prop matrices, and the kit's checks.
    mesh=True also runs human.hand_check every frame and checks.rest_gap every <gap_every> frames (slow: skin BVH)."""
    def __init__(self, figs, fps=FPS, props=None, mesh=True, gap_every=6, ground=None):
        self.ground = ground                               # f(x, y) -> floor height, for steps (else the height the root stands on)
        self.figs = dict(figs); self.fps = float(fps); self.props = {k: list(v if isinstance(v, (list, tuple)) else [v]) for k, v in (props or {}).items()}
        self.mesh = mesh; self.gap_every = gap_every; self.t = []
        self.pos = {f: {j: [] for j in JOINTS} for f in self.figs}; self.rot = {f: {b: [] for b in BONES} for f in self.figs}
        self.gaze = {f: [] for f in self.figs}; self.fing = {f: [] for f in self.figs}; self.sole = {}; self.floor = {f: [] for f in self.figs}
        self.kit = {f: {'hits': 0, 'hit_frames': 0, 'over': 0, 'over_joints': {}, 'gap': 0.0} for f in self.figs}
        self.prop_rows = {k: [] for k in self.props}; self.steady = None

    def add(self, t):
        import human, limits, checks
        if self.steady is None: self.steady = checks.Steady(fps=self.fps)
        f = len(self.t); self.t.append(t)
        for name, P in self.figs.items():
            arm = P['arm']; pb = arm.pose.bones; mw = np.array(arm.matrix_world); R0 = mw[:3, :3]; t0 = mw[:3, 3]
            R0 = R0 / np.linalg.norm(R0, axis=0)
            for j, (b, tail) in OURS_POS.items():
                v = pb[b].tail if tail else pb[b].head
                self.pos[name][j].append(R0 @ np.array(v) * np.linalg.norm(mw[:3, 0]) + t0)
            for b, src in OURS_ROT.items(): self.rot[name][b].append(R0 @ np.array(pb[src].matrix)[:3, :3])
            if 'eye_l' in pb:
                g = R0 @ (np.array(pb['eye_l'].matrix)[:3, 1] + np.array(pb['eye_r'].matrix)[:3, 1])
                self.gaze[name].append(g / max(np.linalg.norm(g), 1e-9))
            self.fing[name].append([np.array(pb[b].matrix_basis.to_quaternion()) for b in pb.keys() if b.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')])
            self.floor[name].append(float(P['root'].matrix_world.translation.z))
            if P.get('contacts'):                              # heel, ball and toe of both soles, as the kit knows them
                Wm = P['arm'].matrix_world; self.sole.setdefault(name, []).append([float(v.z - (self.ground(v.x, v.y) if self.ground else 0.0)) for v in (Wm @ pb[b].matrix @ l for b, l in P['contacts'])])
            k = self.kit[name]
            c = limits.check(P)
            if c['over']: k['over'] += 1; k['over_joints'].update(c['joints'])
            self.steady.add(P, f)
            if self.mesh and P.get('held'):
                h = human.hand_check(P)['hits']; k['hits'] += h; k['hit_frames'] += 1 if h else 0
                if f % self.gap_every == 0:
                    for side, (objs, _) in P['held'].items():
                        if checks._held(P, side) is None: continue
                        g = checks.rest_gap(P, side, [o for o in objs if o is not None])
                        if g['gap_mm'] is not None: k['gap'] = max(k['gap'], g['gap_mm'])
        for pname, objs in self.props.items():
            vis = [o for o in objs if not o.hide_render and abs(o.matrix_world.to_3x3().determinant()) > 1e-9]
            self.prop_rows[pname].append((np.array(vis[0].matrix_world.translation), vis[0].name) if vis else None)

    def track(self, name):
        tr = Track(self.fps, {j: np.array(v) for j, v in self.pos[name].items()}, {b: np.array(v) for b, v in self.rot[name].items()}, name=name)
        if len(self.gaze[name]) == tr.n: tr.extra['gaze'] = np.array(self.gaze[name])
        return tr

    def _floor(self, name, P, tr):
        """the floor is known in a shot (the root stands on it): how far a sole goes under it, and how far a planted,
        weight-bearing foot hangs over it. Sole height = the ball joint's and the toe's height in the rest pose."""
        fl = np.array(self.floor[name]); sc = float(P['root'].scale[0]); sink = 0.0; flt = 0.0
        post = posture(tr); _, _, contact = feet(tr, post)
        z = self.sole.get(name)
        if z is not None and len(z) == len(fl):                # the sole itself (a high heel's ball joint is no sole)
            z = np.array(z) - (0.0 if self.ground else fl[:, None]); sink = float(-z.min()) * 1000.0
            for s, c in (('l', slice(0, 3)), ('r', slice(3, 6))):
                st = contact[s]['stance'] & ~post['on_seat']
                if st.any(): flt = max(flt, float(z[st][:, c].min(1).max()) * 1000.0)
            return {'foot_sink_mm': max(sink, 0.0), 'foot_float_mm': max(flt, 0.0)}
        for s in SIDES:
            hb = tr.pos['ball_' + s][:, 2] - fl - P['rest']['ball_' + s].z * sc
            ht = tr.pos['toe_' + s][:, 2] - fl - P['rest_tail']['ball_' + s].z * sc
            sink = max(sink, float(-np.minimum(hb, ht).min()) * 1000.0)
            st = contact[s]['stance'] & ~post['on_seat']
            hh = contact[s]['heel'][0][:, 2] - fl - P['rest']['ball_' + s].z * sc        # the heel point sits at ball height on a flat foot
            if st.any(): flt = max(flt, float(np.minimum(np.minimum(hb, ht), hh)[st].max()) * 1000.0)
        return {'foot_sink_mm': max(sink, 0.0), 'foot_float_mm': max(flt, 0.0)}

    def _props(self):
        """a prop must never teleport: the worst one-frame step that its neighbouring steps do not explain (mm)"""
        out = {}
        for pname, rows in self.prop_rows.items():
            worst = (0.0, None, '');
            st = [None if (a is None or b is None) else float(np.linalg.norm(b[0] - a[0]) * 1000.0) for a, b in zip(rows[:-1], rows[1:])]
            for i, d in enumerate(st):
                if d is None: continue
                nb = [x for x in st[max(0, i - 3):i] + st[i + 1:i + 4] if x is not None]
                ex = d - (max(nb) if nb else 0.0) * 1.5
                why = 'swap %s -> %s' % (rows[i][1], rows[i + 1][1]) if rows[i][1] != rows[i + 1][1] else 'step'
                if ex > worst[0]: worst = (ex, i + 1, why)
            gone = sum(1 for r in rows if r is None)
            out[pname] = {'jump_mm': round(worst[0], 1), 'frame': worst[1], 'why': worst[2], 'hidden_frames': gone}
        return out

    def save(self, path):
        """the recorded joints as .npz (rescore() reads it back: new bands or metrics without posing the shot again)"""
        d = {'fps': self.fps, 't': np.array(self.t)}
        for f in self.figs:
            d.update({'%s|pos|%s' % (f, j): np.array(v) for j, v in self.pos[f].items()})
            d.update({'%s|rot|%s' % (f, b): np.array(v) for b, v in self.rot[f].items()})
            if self.gaze[f]: d['%s|gaze' % f] = np.array(self.gaze[f])
        np.savez_compressed(path, **d)

    def report(self):
        st = self.steady.report() if self.steady else {'worst': [], 'hits': 0}
        props = self._props(); rep = {'fps': self.fps, 'frames': len(self.t), 'figs': {}, 'props': props, 'fail': []}
        jump = max([p['jump_mm'] for p in props.values()], default=None)
        for name, P in self.figs.items():
            tr = self.track(name); r = score(tr); k = self.kit[name]
            r['metrics'].update(judge(self._floor(name, P, tr)))
            fq = np.array(self.fing[name])                            # living fingers: share of finger joints that do not move at all
            if fq.ndim == 3 and len(fq) > 2:
                r['detail']['fingers_frozen_share'] = round(float((np.abs(np.diff(fq, axis=0)).max(axis=2) < 1e-5).mean()), 2)
            jumps = [w for w in st['worst'] if w[1] == P['root'].name]
            n_j = sum(1 for (fig, side), mm in st.get('max_mm', {}).items() if fig == P['root'].name and mm > self.steady.jump)
            extra = {'hand_hits': float(k['hit_frames']) if (self.mesh and P.get('held')) else None, 'joints_over': float(k['over']),
                     'finger_jumps': float(len(jumps)) if jumps else float(n_j),
                     'grip_gap_mm': k['gap'] if (self.mesh and P.get('held')) else None}
            r['metrics'].update(judge(extra))
            r['detail']['kit'] = {'over_joints': dict(list(k['over_joints'].items())[:6]), 'hand_hit_tris': k['hits'], 'finger_jumps': jumps[:5]}
            r['fail'] = [m for m, v in r['metrics'].items() if v['ok'] is False]
            rep['figs'][name] = r; rep['fail'] += ['%s.%s' % (name, m) for m in r['fail']]
        rep['metrics'] = judge({'prop_jump_mm': jump})
        if rep['metrics']['prop_jump_mm']['ok'] is False: rep['fail'].append('prop_jump_mm')
        return rep


def rescore(rep, npz):
    """a saved report + its saved joints -> the report scored again with today's code and bands. The kit's own checks
    and the floor numbers (they need the meshes) are kept from the saved report."""
    z = np.load(npz); fps = float(z['fps']); rep = dict(rep); rep['fail'] = []
    for name, old in rep['figs'].items():
        tr = Track(fps, {j: z['%s|pos|%s' % (name, j)] for j in JOINTS}, {b: z['%s|rot|%s' % (name, b)] for b in BONES}, name=name)
        if '%s|gaze' % name in z: tr.extra['gaze'] = z['%s|gaze' % name]
        r = score(tr)
        keep = {k: v['value'] for k, v in old['metrics'].items() if k not in r['metrics'] and k in BANDS}
        r['metrics'].update(judge(keep))
        for k in ('kit', 'fingers_frozen_share'):
            if k in old.get('detail', {}): r['detail'][k] = old['detail'][k]
        r['fail'] = [m for m, v in r['metrics'].items() if v['ok'] is False]
        rep['figs'][name] = r; rep['fail'] += ['%s.%s' % (name, m) for m in r['fail']]
    rep['metrics'] = judge({k: v['value'] for k, v in rep.get('metrics', {}).items() if k in BANDS})
    rep['fail'] += [k for k, v in rep['metrics'].items() if v['ok'] is False]
    return rep


# ---------- reading a report ----------
def _fmt(v):
    if v is None: return '-'
    return ('%.0f' % v) if abs(v) >= 100 else ('%.1f' % v) if abs(v) >= 10 else ('%.2f' % v)

def table(rep, only_judged=True):
    """a report (Recorder.report() or score()) as text: metric, ours, band, real people, verdict"""
    figs = rep['figs'] if 'figs' in rep else {rep.get('name', ''): rep}
    rows = ['%-10s %-18s %9s  %-15s %-22s %s' % ('figure', 'metric', 'ours', 'band', 'real (lo / med / hi)', '')]
    for name, r in figs.items():
        for k, v in r['metrics'].items():
            if only_judged and v['ok'] is None: continue
            lo, hi = v['band']; band = '%s..%s' % ('' if lo is None else _fmt(lo), '' if hi is None else _fmt(hi))
            real = ' / '.join(_fmt(x) for x in v['real']) if v.get('real') else '-'
            rows.append('%-10s %-18s %9s  %-15s %-22s %s' % (name[:10], k, _fmt(v['value']), band, real, 'ok' if v['ok'] else 'FAIL'))
    for k, v in rep.get('metrics', {}).items():
        if v['ok'] is not None: rows.append('%-10s %-18s %9s  %-15s %-22s %s' % ('props', k, _fmt(v['value']), '..%s' % _fmt(v['band'][1]), '-', 'ok' if v['ok'] else 'FAIL'))
    return '\n'.join(rows)


# ---------- the reference capture ----------
CMU_DIR = os.environ.get('AFK_CMU', '/tmp/cmu')
# clip id -> (what it is, start s, end s). Everyday moves of the kind the Reels need, from several subjects.
REFS = {
    '143_18': ('sit down and get up', 0, None), '143_19': ('sit on a stool and get up', 0, None), '113_15': ('sit in a chair and get up', 0, None),
    '75_17': ('medium sit', 0, None), '75_18': ('high sit', 0, None), '75_19': ('medium sit', 0, None), '114_05': ('sitting in a chair', 0, None),
    '111_10': ('get up from a chair', 0, None), '114_04': ('getting up from a chair', 0, None), '114_06': ('getting up from a chair', 0, None),
    '86_09': ('walking, sitting, looking, stand up', 0, None), '18_12': ('friends meet, A sits', 0, None), '19_12': ('friends meet, B joins', 0, None),
    '07_01': ('walk', 0, None), '08_01': ('walk', 0, None), '35_01': ('walk', 0, None), '104_19': ('casual walk', 0, None),
    '16_33': ('slow walk, stop', 0, None), '16_34': ('slow walk, stop', 0, None), '82_08': ('stand still; casual walk', 0, None),
    '69_16': ('turn in place', 0, None), '69_17': ('turn in place', 0, None), '69_18': ('turn in place', 0, None),
    '69_20': ('walk, 90 degree turn', 0, None), '69_24': ('walk, 90 degree turn', 0, None), '83_36': ('walk, turn 90, walk', 0, None),
    '104_27': ('walk, right-angle turns', 0, None), '69_68': ('walk, pick up, set down', 0, None),
    '22_13': ('A passes a soda to B', 0, None), '23_13': ('B takes the soda', 0, None), '13_09': ('drink soda', 0, None), '14_37': ('drink soda', 0, None),
    '18_01': ('walk, shake hands', 0, None), '19_01': ('walk, shake hands', 0, None), '141_23': ('shake hands', 0, None),
    '18_08': ('conversation with gestures', 0, None), '19_08': ('conversation with gestures', 0, None),
    '79_36': ('answering the phone', 0, None), '79_37': ('dialing a phone', 0, None), '80_25': ('answering a phone', 0, None), '80_26': ('dialing a phone', 0, None),
    '111_17': ('pick up', 0, None), '40_10': ('wait for the bus', 0, 30), '40_11': ('wait for the bus', 0, 30),
    '111_28': ('standing still', 0, None), '113_21': ('standing still', 0, None), '139_01': ('looking around', 0, None),
}

def real(ids=None, verbose=True):
    """score the reference clips: {metric: (low, median, high)} over the clips where it was measured, plus the rows"""
    rows = {}
    for cid in ids or REFS:
        p = os.path.join(CMU_DIR, cid + '.glb')
        if not os.path.exists(p): continue
        what, a, b = REFS.get(cid, ('', 0, None))
        r = score(load_glb(p, FPS, a, b)); rows[cid] = r
        if verbose: print('%-7s %-28s fail: %s' % (cid, what[:28], ', '.join('%s=%s' % (k, _fmt(r['metrics'][k]['value'])) for k in r['fail']) or '-'), file=sys.stderr)
    agg = {}
    for k in BANDS:
        v = [r['metrics'][k]['value'] for r in rows.values() if k in r['metrics'] and r['metrics'][k]['value'] is not None]
        ok = sum(1 for r in rows.values() if k in r['metrics'] and r['metrics'][k]['ok'])
        if v: agg[k] = (round(float(np.min(v)), 3), round(float(np.median(v)), 3), round(float(np.max(v)), 3), len(v), ok)
    return agg, rows


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['clip']:
        r = score(load_glb(a[1], FPS, float(a[2]) if len(a) > 2 else 0.0, float(a[3]) if len(a) > 3 else None))
        print(table(r, only_judged=False)); print(json.dumps(r['detail'], indent=1, default=str)[:6000])
    elif a[:1] == ['real']:
        agg, rows = real(a[1:] or None)
        print('REAL = {')
        for k, v in agg.items(): print("    %-20s %s,   # band %s: %d of %d clips pass" % ("'%s':" % k, v[:3], BANDS[k][:2], v[4], v[3]))
        print('}')
        json.dump({'agg': agg, 'clips': {c: {k: v['value'] for k, v in r['metrics'].items()} for c, r in rows.items()}},
                  open(os.environ.get('OUT', '/tmp/bench/real.json'), 'w'), indent=1)
    else: print(__doc__)
