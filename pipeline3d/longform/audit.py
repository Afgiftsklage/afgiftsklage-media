"""audit.py: one-frame faults in the movement of a shot, from the numbers ready.py's scene pass writes down (plain Python).
It replaces the four tools that lived on the long videos' branches only: camjolt.py, jointaudit.py, turnaudit.py (Danish long
video) and fullcheck/turns.py (English long video), same limits. D is one shot: D['cam'][frame] = [x y z, forward x y z,
up x y z, lens]; D['joints'][person][frame][joint] = [x y z, quaternion w x y z, metres to the lens, in the picture 0/1].
Every function returns [(frame, what, text)]; `what` stays the same however often a check is run."""
import math
MOVE = ('pelvis', 'head', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'foot_l', 'foot_r')       # places
TURN = ('hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'upperarm_l', 'upperarm_r', 'head', 'foot_l', 'foot_r')

sub = lambda a, b: [x - y for x, y in zip(a, b)]
def angle(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))))
def turned(p, q): return math.degrees(2 * math.acos(min(1.0, abs(sum(x * y for x, y in zip(p, q))))))
def frames(R): return {int(k): v for k, v in R.items()}
def cuts(cam):
    """frames that show another place or another side than the frame before: nobody sees who took a new pose there"""
    return {f for f in cam if f - 1 in cam and (math.dist(cam[f][:3], cam[f - 1][:3]) > 0.5 or angle(cam[f][3:6], cam[f - 1][3:6]) > 8.0)}

def camera(D, mm=12.0):
    """a jolt: one step of the camera unlike the steps on both sides (a dive and a whip are fast but even). A roll: the picture
    turns round its middle, as when the lens passes straight down on a sheet; nobody asked for it, so over 25 degrees in 0.3 s is a fault"""
    C = frames(D['cam']); out = []; roll = {}
    for f in sorted(C):
        if all(k in C for k in (f - 2, f - 1, f + 1)):
            v = [sub(C[j][:3], C[j - 1][:3]) for j in (f - 1, f, f + 1)]; n = [math.hypot(*x) for x in v]
            if max(n) <= 0.6 and max(n[0], n[2]) <= 0.35:
                j = 1000 * math.hypot(*(v[1][k] - (v[0][k] + v[2][k]) / 2 for k in range(3)))
                if j > mm: out.append((f, 'camera jolt', 'the camera jerks %.0f mm in one frame' % j))
        if f - 1 in C and f not in cuts({f: C[f], f - 1: C[f - 1]}):
            fw = C[f][3:6]; u = C[f - 1][6:9]; d = sum(x * y for x, y in zip(u, fw)); p = [x - d * y for x, y in zip(u, fw)]; n = math.hypot(*p) or 1.0
            roll[f] = angle([x / n for x in p], C[f][6:9])
    last = -99
    for f in sorted(roll):
        s = sum(roll.get(k, 0.0) for k in range(f, f + 9))
        if s > 25.0 and f > last + 15: last = f; out.append((f, 'camera roll', 'the picture turns %.0f degrees round its middle in 0.3 s' % s))
    return out

def jumps(D, mm=20.0):
    """a joint that jumps once: its step (without the hips' own) unlike the steps on both sides. A foot counts only when its step is
    twice the steps beside it, in the world: a walking foot swings and lands within two frames"""
    cut = cuts(frames(D['cam'])); out = []
    for who, R in D['joints'].items():
        R = frames(R); names = D['bones']
        for n in MOVE:
            if n not in names: continue
            j, h = names.index(n), names.index('pelvis')
            at = lambda f: R[f][j][:3] if n == 'pelvis' else sub(R[f][j][:3], R[f][h][:3])
            for f in sorted(R):
                if not all(k in R for k in (f - 2, f - 1, f + 1)) or {f - 1, f, f + 1} & cut or not R[f][j][8]: continue
                s = [sub(at(b), at(a)) for a, b in ((f - 2, f - 1), (f - 1, f), (f, f + 1))]
                e = 1000 * min(math.dist(s[1], s[0]), math.dist(s[1], s[2]))
                if n.startswith('foot'):
                    w = [math.dist(R[a][j][:3], R[b][j][:3]) for a, b in ((f - 2, f - 1), (f - 1, f), (f, f + 1))]
                    if w[1] < 2 * max(w[0], w[2]): continue
                if e > mm: out.append((f, '%s %s jumps' % (who, n), '%s: %s jumps %.0f mm in one frame' % (who, n, e)))
    return out

def turns(D):
    """a bone that spins round in one frame while its place stays right (a forearm that takes the other way round)"""
    cut = cuts(frames(D['cam'])); out = []
    for who, R in D['joints'].items():
        R = frames(R); names = D['bones']
        for n in TURN:
            if n not in names: continue
            j = names.index(n); T = {f: turned(R[f - 1][j][3:7], R[f][j][3:7]) for f in R if f - 1 in R and f not in cut}
            for f, d in sorted(T.items()):
                near = [T[k] for k in (f - 1, f + 1) if k in T]
                there_and_back = f + 1 in T and f - 1 in T and d > 2.2 * T[f - 1] + 4.0 and turned(R[f - 1][j][3:7], R[f + 1][j][3:7]) < 0.3 * d      # wrong for one frame only
                if d > 18.0 and near and (d > 2.2 * max(near) + 4.0 or there_and_back) and R[f][j][8]:
                    out.append((f, '%s %s spins' % (who, n), '%s: %s turns %.0f degrees in one frame (beside it %s), %.1f m from the lens' % (who, n, d, '/'.join('%.0f' % x for x in near), R[f][j][7])))
    return out
