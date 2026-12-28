#!/usr/bin/env python3
"""jitter.py: finds shaking in a video and takes it out, and leaves small and fast movements alone (26 Dec 2026). Guide: JITTER.md.

  python3 pipeline3d/humans/jitter.py check <video folder> [shots...]     pose every frame, list the jitter        exit 1 = found
  python3 pipeline3d/humans/jitter.py fix   <video folder> [shots...]     the same, then write blender/steady.json and check again
  python3 pipeline3d/humans/jitter.py film  <file.mp4>                    a finished film, whatever made it (look, no repair)

What counts as jitter is not how small or how fast something moves, but movement that nobody can make on purpose at 30 pictures a second:
  SHAKE    back and forth at least five turns in a row at 9 Hz or more (every one or two frames). Real people measured: a wave or a
           handshake turns every second frame at the very fastest, 7.5 Hz. The trunk is too heavy for that too, so it is judged from 7 Hz
  TWITCH   one or two frames that leave the path and come back
  POP      one step far longer than the steps on both sides of it (a real hand needs three or four frames to get up to speed)
A tap, a wave, a nod, a grab or a trembling lip is none of these, however quick. Everything is measured in pixels of the 1080p
picture, so 8 mm far away is nothing and 1 mm in a close-up is something. Only what is in the picture counts.
Two more are only shown and never repaired, because somebody may mean them: WOBBLE (4 to 8 Hz, a wave of the hand is one) and
RESTLESS (somebody whose feet stand still, but whose head never comes to rest: act.settle calms the take).

The repair changes only the limb and the frames that shake: a hand stays where it was, the arm is solved to it again. steady.json holds
those frames; lkit.run_long puts them on after the video's own pose function. No file, no change. Commit the file."""
import functools, json, math, os, sys
import numpy as np
FPS = 30
PX = dict(SHAKE=1.0, TWITCH=2.5, POP=4.0, WOBBLE=3.0, RESTLESS=2.0)       # smallest move that counts, in pixels at 1080 x 1920
DIGITS = ('thumb', 'index', 'middle', 'ring', 'pinky')
LEVER = {'head': 0.11, 'neck_01': 0.07, 'spine_03': 0.14, 'spine_02': 0.13, 'spine_01': 0.13, 'pelvis': 0.13}      # m: how far the skin is from the bone's axis
TRUNK = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head')
BIG_PX = 60.0            # a joint that jumps further than this may be a cut or a swap somebody wrote: shown, not repaired (a hand that spins on its place is always a fault)

# ---------------------------------------------------------------- the measure: a track is (n, d) in pixels, one row per frame
def steps(x): return np.linalg.norm(np.diff(x, axis=0), axis=1)

def smooth(x, k=(-2, 3, 6, 7, 6, 3, -2)):
    k = np.array(k, float) / sum(k); m = len(k) // 2
    p = np.concatenate([2 * x[:1] - x[m:0:-1], x, 2 * x[-1:] - x[-2:-m - 2:-1]])
    return np.stack([np.convolve(p[:, c], k, 'valid') for c in range(x.shape[1])], 1)
SLOW = np.exp(-0.5 * (np.arange(-9, 10) / 3.5) ** 2)

def shakes(x, lim=1.0, turns=5, gap=2, over=1.0, base=None, least=1, mean=1.7):
    """[(first, last, px)]: at least <turns> turning points in a row, <least> to <gap> frames apart, each swing over <lim> px AND over
    <over> x what the thing travels per frame anyway (a fast move bends by itself, and hides what is smaller than its own step).
    The path itself must go back and forth, not only what is left of it without its mean (a tapping finger rests between two taps).
    mean: turns that come slower than this on average (frames) must be eight in a row"""
    n = len(x); out = []; best = []
    if n < 10 + 10 * (base is not None): return out
    m = smooth(x) if base is None else smooth(x, base); r = x - m
    if np.abs(r).max() < lim / 4: return out
    v = steps(smooth(m, (1, 2, 3, 2, 1))); v = np.concatenate([v[:1], v]); W = 14 * max(1, gap // 2)
    for a in range(0, max(1, n - W + 5), 5):
        a = min(a, max(0, n - W)); w = r[a:a + W]
        if (np.ptp(w, 0) ** 2).sum() < lim * lim: continue
        w = w - w.mean(0); u = np.linalg.eigh(w.T @ w)[1][:, -1]; y = w @ u; z = x[a:a + W] @ u; d = np.diff(y); run = []       # along the line it shakes on; z: the path itself
        def close():
            if len(run) >= turns and (len(run) >= turns + 3 or run[-1] - run[0] <= mean * (len(run) - 1)): best.append((a + run[0], a + run[-1], float(np.median(np.abs(np.diff(y[run]))))))
        for i in (i for i in range(1, len(y) - 1) if d[i - 1] * d[i] < 0):
            if run and least <= i - run[-1] <= gap and abs(y[i] - y[run[-1]]) > max(lim, over * v[a + run[-1]:a + i + 1].max()) and (z[i] - z[run[-1]]) * np.sign(y[i] - y[run[-1]]) > 0.3 * lim: run.append(i)
            else: close(); run = [i]
        close()
    for e in sorted(best, key=lambda e: -e[2] * (e[1] - e[0])):       # windows overlap: one entry per stretch
        q = next((q for q in out if e[0] <= q[1] + 2 and e[1] >= q[0] - 2), None)
        if q is None: out.append(list(e))
        else: q[0], q[1] = min(q[0], e[0]), max(q[1], e[1])
    return [tuple(e) for e in out]

def twitches(x, lim=2.5, ratio=2.2):
    """[(first, last, px)]: one or two frames away from the path the frames on both sides of them make"""
    n = len(x); out = []; s = steps(x)
    if n < 6 or s.max() < lim / 2: return out
    for w in (1, 2):
        T = [-2.0, -1.0, float(w), w + 1.0]; c = [[np.prod([(j - T[b]) / (T[a] - T[b]) for b in range(4) if b != a]) for a in range(4)] for j in range(w)]
        for i in range(2, n - w - 1):
            if max(s[i - 1], s[i + w - 1]) < lim / 2: continue
            p = (x[i - 2], x[i - 1], x[i + w], x[i + w + 1]); dev = min(float(np.linalg.norm(x[i + j] - sum(c[j][a] * p[a] for a in range(4)))) for j in range(w))
            if dev < lim or dev < np.linalg.norm(x[i + w] - x[i - 1]): continue
            if dev > ratio * max(s[max(0, i - 4):i - 1].max(), s[i + w:i + w + 3].max()): out.append((i, i + w - 1, dev))
    keep = []
    for e in sorted(out, key=lambda e: -e[2]):
        if not any(abs(e[0] - k[0]) <= 2 for k in keep): keep.append(e)
    return keep

def pops(x, lim=4.0, ratio=3.5):
    """[(frame, frame, px)]: the step INTO this frame is far longer than the three steps on each side of it"""
    s = steps(x)
    return [(i + 1, i + 1, float(s[i])) for i in range(1, len(s) - 1) if s[i] > lim and s[i] > ratio * max(s[max(0, i - 3):i].max(), s[i + 1:i + 4].max(), 1e-6)]

def events(x, seen, only=None, mean=1.7):
    """all of them, on the stretches of the track that are in the picture: [(kind, px, first, last)]"""
    out = []; e = np.flatnonzero(np.diff(np.r_[0, np.asarray(seen, int), 0]))
    for a, b in zip(e[::2], e[1::2]):
        if b - a < 6: continue
        y = x[a:b]
        for kind, f in (('TWITCH', lambda: twitches(y, PX['TWITCH'])), ('POP', lambda: pops(y, PX['POP'])), ('SHAKE', lambda: shakes(y, PX['SHAKE'], mean=mean)),
                        ('WOBBLE', lambda: shakes(y, PX['WOBBLE'], turns=7, gap=4, base=SLOW, least=2, mean=9))):
            if only and kind not in only: continue
            for i, j, px in f():
                if kind == 'SHAKE' and any(k in ('TWITCH', 'POP') and a + i - 1 <= f0 <= a + j + 1 for k, _, f0, _ in out): continue      # the ringing of a twitch
                if kind == 'WOBBLE' and any(k == 'SHAKE' and f0 <= a + j and f1 >= a + i for k, _, f0, f1 in out): continue
                out.append((kind, px, a + i, a + j))
    return out
def slowest(part): return 2.0 if part.split(' ')[-1] in TRUNK else 1.7       # frames between two turns: what counts as a shake there

# ---------------------------------------------------------------- rotations (w, x, y, z)
def qmul(a, b):
    w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0)
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)
def qinv(q): return q * np.array([1, -1, -1, -1.0])
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def qrot(q, v): u = q[..., 1:]; t = 2 * np.cross(u, v); return v + q[..., :1] * t + np.cross(u, t)
def turned(v):
    """the turn about v by its length (radians)"""
    a = np.linalg.norm(v, axis=-1, keepdims=True); return np.concatenate([np.cos(a / 2), unit(v) * np.sin(a / 2)], -1)
def qbetween(a, b):
    """the shortest turn that brings direction a onto b"""
    a, b = unit(a), unit(b); return unit(np.concatenate([1 + (a * b).sum(-1, keepdims=True), np.cross(a, b)], -1))
def qnear(q):
    """no sign flips from one frame to the next"""
    d = np.sign((q[1:] * q[:-1]).sum(-1)); d[d == 0] = 1; return q * np.concatenate([np.ones((1,) + d.shape[1:]), np.cumprod(d, 0)])[..., None]

# ---------------------------------------------------------------- one recorded shot (record() below writes it)
class Take:
    """a shot: cam, people (every bone, every frame) and things, as measured from the posed scene"""
    def __init__(self, path):
        z = np.load(path); self.m = m = json.loads(str(z['meta'])); self.rid = m['rid']; self.f0 = m['f0']; self.n = m['n']
        cam = z['cam'].astype(float); self.C = cam[:, :16].reshape(-1, 4, 4); self.f = cam[:, 16] / cam[:, 17] * np.maximum(cam[:, 18], cam[:, 19]); self.wh = cam[:, 18:20]
        self.f = self.f * 1920.0 / np.maximum(self.wh[:, 0], self.wh[:, 1]); self.wh = self.wh * 1920.0 / self.wh.max(1, keepdims=True)
        d = np.linalg.norm(np.diff(self.C[:, :3, 3], axis=0), axis=1); c = np.einsum('ni,ni->n', self.C[1:, :3, 2], self.C[:-1, :3, 2])
        self.cut = np.r_[True, (d > 0.5) | (c < math.cos(math.radians(8)))]; self.people = {k[2:]: Figure(self, k[2:], z['B_' + k[2:]], z['W_' + k[2:]], z['H_' + k[2:]] if 'H_' + k[2:] in z.files else None) for k in z.files if k.startswith('B_')}
        self.O = z['O'].astype(float); self.L = z['L'].astype(float) if 'L' in z.files else None; self.V = z['V']
    def view(self, p):
        """(px per metre at p, is it in the picture)"""
        d = np.einsum('nji,nj->ni', self.C[:, :3, :3], np.nan_to_num(p) - self.C[:, :3, 3]); far = np.maximum(-d[:, 2], 0.02)
        u, v = (d[:, i] / far * self.f / self.wh[:, i] for i in (0, 1)); return self.f / far, (d[:, 2] < 0) & (np.abs(u) < 0.52) & (np.abs(v) < 0.52)
    def path(self, p, scale):
        """a path in metres as a path in pixels, seen by a camera that doesn't move: the camera is judged by itself"""
        d = np.diff(np.nan_to_num(p), axis=0) * scale[1:, None]; return np.concatenate([np.zeros((1, d.shape[1])), np.cumsum(d, 0)])
    def camera(self):
        """how the picture itself moves: the camera's turn and its travel against what is 2 m away"""
        k = self.f; T = np.concatenate([self.C[:, :3, 0], self.C[:, :3, 1], self.C[:, :3, 2], self.C[:, :3, 3] / 2.0], 1); return self.path(T, k)
    def find(self):
        """[dict(who, part, kind, px, a, b)], film frame numbers, worst first"""
        out = []; none = np.zeros(self.n, bool)
        def add(who, part, x, seen, hid=none):
            for c in np.split(np.arange(self.n), np.flatnonzero(self.cut)[1:]):          # a camera cut starts a new picture
                out.extend(dict(who=who, part=part, kind=k, px=round(px, 1), a=self.f0 + int(c[0] + i), b=self.f0 + int(c[0] + j)) for k, px, i, j in events(x[c], seen[c], mean=slowest(part)) if not hid[c][i:j + 1].all())
        for nm, P in self.people.items():
            for part, (x, seen) in P.tracks().items(): add(nm, part, x, seen, P.hid[:, P.ix[part.split(' ')[-1]]])
            out.extend(P.restless())
        for nm, (x, seen) in self.things().items(): add(nm, 'thing', x, seen)
        add('camera', 'camera', self.camera(), ~none)
        return sorted(out, key=lambda e: -e['px'])
    def things(self):
        """meshes that move by themselves: a thing that rides on another is judged against it, so one shake is one line"""
        m = self.m; ix = {n: i for i, n in enumerate(m['objs'])}; out = {}
        for j, nm in enumerate(m['objs']):
            if m['types'][j] != 'MESH' or not m['dim'][j]: continue
            ok = np.isfinite(self.O[:, j, 0]) & self.V[:, j]; up = m['oparent'][j]
            if ok.sum() < 8 or m['obone'][j] or up in self.people: continue
            p, q = self.O[:, j, :3], self.O[:, j, 3:]
            while up in ix and m['types'][ix[up]] != 'MESH': up = m['oparent'][ix[up]]
            if up in ix: P_, Q_ = self.O[:, ix[up], :3], self.O[:, ix[up], 3:]; p_, q_ = qrot(qinv(Q_), p - P_), qmul(qinv(Q_), q)
            else: p_, q_ = p, q
            sc, seen = self.view(p); r = min(0.5 * m['dim'][j], 1.0); q_ = np.nan_to_num(q_); lev = np.concatenate([qrot(q_, np.tile(a, (self.n, 1))) for a in np.eye(3)[:2]], 1) * r
            out[nm] = (self.path(np.concatenate([p_, lev], 1), sc), seen & ok)
        return out

class Figure:
    def __init__(self, take, name, B, W, H=None):
        self.t, self.name = take, name; self.hid = np.zeros(B.shape[:2], bool) if H is None else H.astype(bool); self.bones = take.m['bones'][name]; self.ix = {n: i for i, n in enumerate(self.bones)}
        self.up = [self.ix.get(p, -1) for p in take.m['parent'][name]]; self.len = np.array(take.m['len'][name])
        self.ok = np.isfinite(B[:, 0, 0]) & np.isfinite(W[:, 0, 0]); B = np.nan_to_num(B.astype(float)); W = np.nan_to_num(W.astype(float))
        self.s = np.maximum(np.linalg.norm(W[:, :3, 0], axis=1), 1e-6); self.W = W; self.q = np.where(np.abs(B[..., 3:]).sum(-1, keepdims=True) > 0, B[..., 3:], [1.0, 0, 0, 0]); self.p = B[..., :3]      # armature space
        self.lq = np.empty_like(self.q); self.lp = np.empty_like(self.p)                                    # against the parent bone
        for i, u in enumerate(self.up):
            if u < 0: self.lq[:, i], self.lp[:, i] = self.q[:, i], self.p[:, i]
            else: self.lq[:, i] = qmul(qinv(self.q[:, u]), self.q[:, i]); self.lp[:, i] = qrot(qinv(self.q[:, u]), self.p[:, i] - self.p[:, u])
        self.lq = qnear(self.lq); self.lq0, self.lp0 = self.lq.copy(), self.lp.copy()
    def fk(self):
        """armature space again from the local turns (parents come before children in Blender's list)"""
        for i, u in enumerate(self.up):
            if u < 0: self.q[:, i], self.p[:, i] = self.lq[:, i], self.lp[:, i]
            else: self.q[:, i] = qmul(self.q[:, u], self.lq[:, i]); self.p[:, i] = self.p[:, u] + qrot(self.q[:, u], self.lp[:, i])
    def world(self, p): return np.einsum('nij,nj->ni', self.W[:, :3, :3], p) + self.W[:, :3, 3]
    def turn(self, v): return np.einsum('nij,nj->ni', self.W[:, :3, :3], v)
    def tracks(self):
        """{what: (pixels, in the picture)}: 'at x' = where a joint is, 'turn x' = how the skin round a bone turns, 'tip x' = a finger in its hand"""
        out = {}; T = self.t
        for i, n in enumerate(self.bones):
            d = n.split('_')[0]
            if n.lower() == 'root' or d in ('eye', 'lid', 'jaw'): continue          # eyes jump and lids snap: that is what they do
            P = self.world(self.p[:, i]); sc, seen = T.view(P); seen = seen & self.ok; e = lambda v: np.tile(v, (T.n, 1))
            if d in DIGITS:
                if n.split('_')[1] != '03': continue
                h = self.ix['hand_' + n[-1]]; tip = self.p[:, i] + qrot(self.q[:, i], e([0, self.len[i], 0])); loc = qrot(qinv(self.q[:, h]), tip - self.p[:, h]) * self.s[:, None]
                out['tip ' + n] = (T.path(loc, sc), seen); continue
            out['at ' + n] = (T.path(P, sc), seen); r = LEVER.get(n, 0.04)
            out['turn ' + n] = (T.path(np.concatenate([self.turn(qrot(self.q[:, i], e([r, 0, 0]))), self.turn(qrot(self.q[:, i], e([0, 0, r])))], 1) / self.s[:, None], sc), seen)
        return out
    def restless(self, hold=60, speed=0.07):
        """both feet stand still for two seconds or more, and the head goes on at over <speed> m/s all that time (quiet people: 0.01-0.03)"""
        if not {'foot_l', 'foot_r', 'head'} <= set(self.ix): return []
        T = self.t; w = {b: self.world(self.p[:, self.ix[b]]) for b in ('foot_l', 'foot_r', 'head')}; v = {b: np.r_[0, steps(smooth(x))] * FPS if T.n > 8 else np.zeros(T.n) for b, x in w.items()}
        sc, seen = T.view(w['head']); on = self.ok & seen & ~T.cut & (v['foot_l'] < 0.03) & (v['foot_r'] < 0.03); e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); out = []
        for a, b in zip(e[::2], e[1::2]):
            q = float(np.median(v['head'][a:b])) if b - a >= hold else 0.0; px = q / FPS * float(np.median(sc[a:b]))
            if q > speed and np.percentile(v['head'][a:b], 20) > 0.5 * speed and px > PX['RESTLESS']: out.append(dict(who=self.name, part='head %.0f mm/s while the feet stand' % (1000 * q), kind='RESTLESS', px=round(px, 1), a=T.f0 + int(a), b=T.f0 + int(b) - 1))
        return out

# ---------------------------------------------------------------- the repair, on the recorded shot
def ease(u): u = np.clip(u, 0, 1); return u * u * u * (u * (6 * u - 15) + 10)

def mend(x, kind, a, b, again=0):
    """the track x (n, d) with the jitter in frames a..b taken out; frames further than a few from it stay as they are"""
    n = len(x); y = x.copy(); idx = np.arange(n)
    if kind == 'TWITCH' or (kind == 'SHAKE' and b - a < 2):         # from the frame before to the frame after, at the speed the path had there
        a, b = max(a - again, 1), min(b + again, n - 2); p0, p1 = x[a - 1], x[b + 1]; L = b + 1 - (a - 1)
        m0 = (x[a - 1] - x[a - 2]) * L if a > 1 else 0 * p0; m1 = (x[b + 2] - x[b + 1]) * L if b + 2 < n else 0 * p1; far = np.linalg.norm(p1 - p0)
        for m in (m0, m1): k = np.linalg.norm(m); m *= min(1.0, 3 * far / k) if k > 0 else 1.0
        u = ((idx[a:b + 1] - (a - 1)) / L)[:, None]; y[a:b + 1] = (2 * u ** 3 - 3 * u ** 2 + 1) * p0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (3 * u ** 2 - 2 * u ** 3) * p1 + (u ** 3 - u ** 2) * m1
    elif kind == 'POP':                                              # the same step, but over eight frames instead of one
        k = 4 + 2 * again; D = x[a] - x[a - 1] - 0.5 * ((x[a - 1] - x[a - 2] if a > 1 else 0) + (x[a + 1] - x[a] if a + 1 < n else 0)); y[a:] -= D
        k0, k1 = min(k, a), min(k, n - a); y += ease((idx - (a - 1 - k0 + 0.5)) / (k0 + k1))[:, None] * D
        if a - k0 <= 1: y += (x[0] - y[0]) * (1 - ease(idx / max(k0 + k1, 1)))[:, None]
    else:                                                            # the mean path of the shaking, faded in and out beside it
        sg = 1.6 + 0.8 * again; r = int(3 * sg) + 1; k = np.exp(-0.5 * (np.arange(-r, r + 1) / sg) ** 2); p = np.pad(x, ((r, r), (0, 0)), 'reflect', reflect_type='odd') if n > r + 1 else np.pad(x, ((r, r), (0, 0)), 'edge')
        g = np.stack([np.convolve(p[:, c], k / k.sum(), 'valid') for c in range(x.shape[1])], 1); f = 3.0 + again
        w = ease(np.minimum((idx - (a - 1 - f)) / f, ((b + 1 + f) - idx) / f))[:, None]; y = x + w * (g - x)
    return y

def _solve(P, up, lo, end, want, q_end, on):
    """shoulder-elbow-hand (or hip-knee-foot): the two bones reach <want> again with the elbow on the side it is on; the hand keeps its own turn"""
    i, j, k = P.ix[up], P.ix[lo], P.ix[end]; S, E, H = P.p[:, i], P.p[:, j], P.p[:, k]; a, b = np.linalg.norm(E - S, axis=1), np.linalg.norm(H - E, axis=1)
    to = want - S; d = np.clip(np.linalg.norm(to, axis=1), np.abs(a - b) + 1e-5, a + b - 1e-5); u = unit(to); sw = qrot(qbetween(H - S, to), E - S)
    side = unit(sw - (sw * u).sum(1, keepdims=True) * u); x = (a * a - b * b + d * d) / (2 * d); E1 = S + x[:, None] * u + np.sqrt(np.maximum(a * a - x * x, 0))[:, None] * side; H1 = S + d[:, None] * u
    qi = qmul(qbetween(E - S, E1 - S), P.q[:, i]); qj = qmul(qbetween(H - E, H1 - E1), P.q[:, j]); p = P.up[i]; on = on[:, None]
    P.lq[:, i] = np.where(on, qmul(qinv(P.q[:, p]), qi), P.lq[:, i]); P.lq[:, j] = np.where(on, qmul(qinv(qi), qj), P.lq[:, j]); P.lq[:, k] = np.where(on, qmul(qinv(qj), q_end), P.lq[:, k])
    P.lq = qnear(P.lq); P.fk()

def wrist(q, s, lim):
    """a hand's turn against its forearm, from the bind pose, and what limits.py allows of it -> (the nearest turn inside, degrees past the limit)"""
    q = q * np.where(q[:, :1] < 0, -1, 1); t = np.zeros_like(q); t[:, 0], t[:, 2] = q[:, 0], q[:, 2]; t[np.abs(t).sum(1) < 1e-9, 0] = 1; t = unit(t); sw = qmul(q, qinv(t)); sw = sw * np.where(sw[:, :1] < 0, -1, 1)
    tw = np.degrees(2 * np.arctan2(t[:, 2], t[:, 0])); tw = (tw + 180) % 360 - 180; v = np.degrees(2 * np.arctan2(np.linalg.norm(sw[:, 1:], axis=1), sw[:, 0]))[:, None] * unit(sw[:, 1:]); sg = -1 if s == 'r' else 1
    lf, lr = np.where(v[:, 0] >= 0, lim['flex'], lim['ext']), np.where(sg * v[:, 2] >= 0, lim['radial'], lim['ulnar']); e = np.hypot(v[:, 0] / lf, v[:, 2] / lr); tl = lim.get('twist', 45.0)
    return qmul(turned(np.radians(v / np.maximum(e, 1)[:, None])), turned(np.radians(np.clip(tw, -tl, tl))[:, None] * [0, 1, 0])), np.maximum(e - 1, 0) * np.minimum(lf, lr) + np.maximum(np.abs(tw) - tl, 0)

def ease_wrists(T, P):
    """a repair moves the forearm under the hand: where that bends or rolls a wrist past the kit's limit, the hand gives way, eased in and out"""
    seg = stretches(T, P.ok); lim = {k: v - 1.0 for k, v in T.m.get('limits', {}).items()}; k = np.hanning(11)[1:-1]; k = k / k.sum()
    for s, rest in T.m.get('wrists', {}).get(P.name, {}).items() if lim else ():
        i = P.ix['hand_' + s]; rest = np.array(rest); base = qmul(qinv(rest), P.lq[:, i]); past0 = wrist(qmul(qinv(rest), P.lq0[:, i]), s, lim)[1]; add = np.zeros((T.n, 3)); on = P.touched.any(1)
        for a, b in {seg(f) for f in np.flatnonzero(on & P.ok)}:          # the video's own hand may be past it: as far as the frames beside the repair are, so may the repair
            f = np.arange(a, b); g = f[~on[a:b]]; past0[a:b] = np.maximum(past0[a:b], np.interp(f, g, past0[g])) if len(g) else past0[a:b]
        for _ in range(80):
            now = qmul(base, turned(add)); to, past = wrist(now, s, lim); bad = on & P.ok & (past > past0 + 0.25)
            if not bad.any(): break
            d = qmul(qinv(now), to); d = d * np.where(d[:, :1] < 0, -1, 1); d = np.where(bad[:, None], 2 * d[:, 1:] * ((past - past0) / np.maximum(past, 1e-6))[:, None], 0.0)
            for a, b in {seg(f) for f in np.flatnonzero(bad)}: add[a:b] += np.stack([np.convolve(np.pad(d[a:b, c], 4), k, 'valid') for c in range(3)], 1)
        P.lq[:, i] = unit(qmul(rest, qmul(base, turned(add)))); P.touched[:, i] |= np.abs(add).max(1) > 1e-7
    P.lq = qnear(P.lq); P.fk()

def chain_of(part):
    n = part.split(' ')[1]; d = n.split('_')[0]
    return (d, n[-1]) if d in DIGITS else ('arm', n[-1]) if d in ('clavicle', 'upperarm', 'lowerarm', 'hand') else ('leg', n[-1]) if d in ('thigh', 'calf', 'foot', 'ball') else ('trunk', '')
LIMB = {'arm': ('upperarm_', 'lowerarm_', 'hand_', ('clavicle_', 'upperarm_', 'lowerarm_')), 'leg': ('thigh_', 'calf_', 'foot_', ('thigh_', 'calf_'))}
FIX = ('SHAKE', 'TWITCH', 'POP')

def stretches(T, there):
    """f -> (first, end): the frames round f without a camera cut and with the person or thing in the scene all the time"""
    e = np.unique(np.r_[0, np.flatnonzero(T.cut), np.flatnonzero(np.diff(there.astype(int))) + 1, T.n]); return lambda f: next((int(a), int(b)) for a, b in zip(e, e[1:]) if a <= f < b)

def store(T, rec, frames, there, value):
    """puts <frames> into rec, with a frame on each side (the blur needs the way in and out), but never over a cut. '<f>+' is where the
    movement goes on to after the last frame before a cut or the end, for the blur of that frame"""
    seg = stretches(T, there); num = lambda v: [round(float(x), 6) for x in v]
    for f in sorted({int(f) for f in frames if there[f]}):
        a, b = seg(f)
        for g in range(max(a, f - 1), min(b, f + 2)):
            rec[str(T.f0 + g)] = num(value(g))
            if g == b - 1 and b - a > 1: rec['%d+' % (T.f0 + g)] = num(2 * value(g) - value(g - 1))
    return rec

def fix_figure(T, P, rounds=6):
    """repairs one person in place; returns what could not be repaired"""
    seg = stretches(T, P.ok); touched = np.zeros((T.n, len(P.bones)), bool); P.touched = touched
    def scan():
        out = []
        for part, (x, seen) in P.tracks().items():
            for c in np.split(np.arange(T.n), np.flatnonzero(T.cut)[1:]): out += [(part, k, px, int(c[0] + i), int(c[0] + j)) for k, px, i, j in events(x[c], seen[c], FIX, slowest(part))]
        big = [(chain_of(e[0]), e[3]) for e in out if e[1] == 'POP' and e[2] > BIG_PX and e[0].startswith('at ')]          # a limb that is put somewhere else is left alone whole, its turn too
        return [e for e in out if not (e[1] == 'POP' and any(c in (chain_of(e[0]), ('trunk', '')) or c[1] == chain_of(e[0])[1] != '' for c, a in big if abs(a - e[3]) <= 1))]
    first = {}
    for again in range(rounds):
        ev = scan(); 
        if not ev: break
        raw = {n: (P.p[:, i].copy(), qnear(P.q[:, i])) for n, i in P.ix.items()}; todo = {}
        for part, k, px, a, b in ev: todo.setdefault(chain_of(part), []).append((part, k, a, b))
        for c in todo: first.setdefault(c, again)
        def run(x, k, a, b, lvl): s, e = seg(a); y = x.copy(); y[s:e] = mend(x[s:e], k, a - s, b - s, lvl); return y
        def local(bones, wins, lvl):
            for n in bones:
                if n not in P.ix: continue
                i = P.ix[n]
                for part, k, a, b in wins:
                    q = run(P.lq[:, i], k, a, b, lvl); touched[:, i] |= np.abs(q - P.lq[:, i]).max(1) > 1e-7; P.lq[:, i] = unit(q)
                    if n == 'pelvis' or (n.startswith('clavicle') and steps(P.lp[max(a - 1, 0):b + 2, i]).max(initial=0) > 2e-4):          # a shoulder that is pushed forward: the collar bone moves, it doesn't only turn
                        p = run(P.lp[:, i], k, a, b, lvl); touched[:, i] |= np.abs(p - P.lp[:, i]).max(1) > 1e-7; P.lp[:, i] = p
        def merged(wins):          # a limb is mended once per stretch, whichever of its joints showed it
            out = []
            for part, k, a, b in sorted(wins, key=lambda w: (FIX.index(w[1]) != 1, w[2])):
                if not any(k == o[1] and a <= o[3] + 1 and b >= o[2] - 1 for o in out): out.append((part, k, a, b))
                else: i = next(i for i, o in enumerate(out) if k == o[1] and a <= o[3] + 1 and b >= o[2] - 1); o = out[i]; out[i] = (o[0], k, min(a, o[2]), max(b, o[3]))
            return out
        def along(x, y, a):          # the whole limb hops, but the hand was moving too fast for the step to count by itself: it hops along
            if not 1 < a < T.n - 1: return False
            u, v = (z[a] - z[a - 1] - 0.5 * (z[a - 1] - z[a - 2] + z[a + 1] - z[a]) for z in (x, y)); m, n = np.linalg.norm(u), np.linalg.norm(v); return n > 0.4 * m and u @ v > 0.7 * m * n > 0
        moved = np.zeros(T.n, bool)
        if ('trunk', '') in todo: w = merged(todo['trunk', '']); local(TRUNK, w, again - first['trunk', '']); P.fk(); moved = touched[:, [P.ix[b] for b in TRUNK if b in P.ix]].any(1)
        for kind in ('arm', 'leg'):
            up, lo, end, bones = LIMB[kind]
            for s in 'lr':
                wins = todo.get((kind, s), []); hip = kind == 'leg' and not touched[:, P.ix['pelvis']].any()
                if (not wins and (not moved.any() or hip)) or end + s not in P.ix: continue
                want, q_end = raw[end + s]; lvl = again - first.get((kind, s), again); w = merged(wins)
                for part, k, a, b in w:
                    own = [x for x in wins if x[0].split(' ')[1] in (end + s, 'ball_' + s) and x[2] <= b + 1 and x[3] >= a - 1]
                    hop = k == 'POP' and along(raw[up + s][0], raw[end + s][0], a)
                    if hop or any(x[0].startswith('at') for x in own): want = run(want, k, a, b, lvl)
                    if hop or own: q_end = unit(run(q_end, k, a, b, lvl))
                local([n + s for n in bones], w, lvl); P.fk(); ids = [P.ix[n + s] for n in (up, lo, end)]; on = touched[:, ids].any(1) | moved | (np.linalg.norm(want - raw[end + s][0], axis=1) > 1e-7) | (np.abs(q_end - raw[end + s][1]).max(1) > 1e-7); touched[on, ids[0]] = touched[on, ids[1]] = touched[on, ids[2]] = True
                _solve(P, up + s, lo + s, end + s, want, q_end, on)
                if kind == 'leg': local(['ball_' + s], [x for x in w if any(y[0].endswith('ball_' + s) for y in wins)], lvl); P.fk()
        for (d, s), wins in todo.items():
            if d in DIGITS: local(['%s_0%d_%s' % (d, i, s) for i in (1, 2, 3)], merged(wins), again - first[d, s])
        P.lq = qnear(P.lq); P.fk(); ease_wrists(T, P)
    return scan()

def fix(T):
    """repairs a take in place -> (the part of steady.json for this shot, what is left)"""
    out = {'people': {}, 'things': {}}; left = []
    for nm, P in T.people.items():
        left += [(nm,) + e for e in fix_figure(T, P)]; t = P.touched
        if not t.any(): continue
        for i, b in enumerate(P.bones):
            fr = np.flatnonzero(t[:, i])
            if not len(fr): continue
            out['people'].setdefault(nm, {})[b] = store(T, {}, fr, P.ok, lambda f, go=b == 'pelvis' or np.abs(P.lp[:, i] - P.lp0[:, i]).max() > 1e-7: np.concatenate([P.lp[f, i], P.lq[f, i]]) if go else P.lq[f, i])
    return out, left

def fix_things(T, out, left):
    """props, vehicles and the camera: the same repair on the object that starts the movement (what rides on it follows)"""
    m = T.m; ix = {n: i for i, n in enumerate(m['objs'])}; kids = {}
    if T.L is None: return
    for j, u in enumerate(m['oparent']): kids.setdefault(u, []).append(j)
    def family(j): return [j] + [k for c in kids.get(m['objs'][j], []) for k in family(c)]
    for again in range(6):
        found = [(nm, e) for nm, (x, seen) in T.things().items() for c in np.split(np.arange(T.n), np.flatnonzero(T.cut)[1:]) for e in [(k, px, int(c[0] + i), int(c[0] + j)) for k, px, i, j in events(x[c], seen[c], FIX)]]
        cam = [e for c in np.split(np.arange(T.n), np.flatnonzero(T.cut)[1:]) for e in [(k, px, int(c[0] + i), int(c[0] + j)) for k, px, i, j in events(T.camera()[c], np.ones(len(c), bool), ('SHAKE', 'TWITCH'))]]
        todo = {}
        for nm, (k, px, a, b) in found:
            if k == 'POP': continue                    # a prop that jumps is mostly one that is swapped or handed over: shown, not repaired
            j = ix[nm]; w = slice(max(0, a - 4), min(T.n, b + 5))
            while m['oparent'][j] in ix:               # does the thing it hangs on make the same move? then that one is the source
                if np.abs(np.diff(T.L[w, j], axis=0)).max() > 1e-4: break
                j = ix[m['oparent'][j]]
            todo.setdefault(j, set()).add((k, a, b))
        for k, px, a, b in cam:
            if m.get('camera') in ix: todo.setdefault(ix[m['camera']], set()).add((k, a, b))
        if not todo: break
        for j, wins in todo.items():
            nm = m['objs'][j]; old = T.L[:, j].copy(); new = np.nan_to_num(old); new[:, 3:] = qnear(np.where(np.abs(new[:, 3:]).sum(1, keepdims=True) > 0, new[:, 3:], [1.0, 0, 0, 0]))
            for k, a, b in sorted(wins, key=lambda w: w[1]):
                s, e = stretches(T, np.isfinite(old[:, 0]))(a)
                if e - s > 4 and b < e: new[s:e] = mend(new[s:e], k, a - s, b - s, again)
            new[:, 3:] = unit(new[:, 3:]); ch = np.flatnonzero(np.nan_to_num(np.abs(new - old)).max(1) > 1e-7); T.L[:, j] = np.where(np.isfinite(old), new, old)
            if not len(ch): continue
            Q, p = T.O[:, j, 3:].copy(), T.O[:, j, :3].copy(); Qp = qmul(Q, qinv(old[:, 3:]))                                   # world = parent part x own part
            Q1 = qmul(Qp, new[:, 3:]); p1 = p + qrot(Qp, new[:, :3] - old[:, :3]) * T.m['pscale'][j]; turn = qmul(Q1, qinv(Q))
            for c in family(j):
                q0, x0 = T.O[:, c, 3:].copy(), T.O[:, c, :3].copy(); T.O[:, c, 3:] = qmul(turn, q0); T.O[:, c, :3] = p1 + qrot(turn, x0 - p)
            if nm == m.get('camera'):
                R = lambda q: np.stack([qrot(q, np.tile(a, (T.n, 1))) for a in np.eye(3)], -1); T.C[:, :3, :3] = R(T.O[:, j, 3:]); T.C[:, :3, 3] = T.O[:, j, :3]
            rec = out['things'].setdefault(nm, {})
            was = [int(k) - T.f0 for k in rec if '+' not in k]; store(T, rec, ch, np.isfinite(old[:, 0]), lambda f: new[f])
            for f in was: rec[str(T.f0 + f)] = [round(float(v), 6) for v in new[f]]
    left += [(nm, 'thing') + e for nm, e in found if e[0] == 'POP' or again == 5] + [('camera', 'camera') + e for e in cam if again == 5]

# ---------------------------------------------------------------- inside Blender
def people_of(lkit, G):
    """every person the video built, whether or not it is in lkit.FIGURES"""
    out, seen = [], set()
    def find(x, d):
        if id(x) in seen or d > 4: return
        seen.add(id(x))
        if isinstance(x, dict):
            if getattr(x.get('arm'), 'type', '') == 'ARMATURE' and 'root' in x: out.append(x); return
            for v in list(x.values()): find(v, d + 1)
        elif isinstance(x, (list, tuple)):
            for v in x[:200]: find(v, d + 1)
    find(getattr(lkit, 'FIGURES', []), 0); find(getattr(lkit, 'S', {}), 0)
    for k, v in list(G.items()):
        if isinstance(v, (dict, list)) and not k.startswith('__') and k not in ('M', 'K'): find(v, 1)
    return out

def called(S, most=4):
    """{object name: the way to it in lkit.S}. Blender numbers its names by what else was built (pax_f, pax_f.001), the way stays the same"""
    out, seen = {}, set(); todo = [((), S)]
    while todo:
        way, x = todo.pop(0)
        if id(x) in seen: continue
        seen.add(id(x)); o = x.get('arm') if isinstance(x, dict) else x
        if hasattr(o, 'matrix_world'): out.setdefault(o.name, list(way))
        if len(way) < most: todo += [(way + (k,), v) for k, v in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, (list, tuple)) and len(x) < 200 else ()) if isinstance(k, (str, int)) and (isinstance(v, (dict, list, tuple)) or hasattr(v, 'matrix_world'))]
    return out

class Sight:
    """what stands between the lens and a limb: a thumb that trembles behind the slip it holds is nobody's business. A bone is hidden
    only when its root, its middle and its end are all behind something solid that isn't its owner (glass and thin holes let through)"""
    def __init__(self, sc, arms):
        self.sc, self.clear = sc, {}; self.own = {k: {o.name for o in P.get('own', [])} | {o.name for o in sc.objects if any(m.type == 'ARMATURE' and m.object == P['arm'] for m in getattr(o, 'modifiers', []))} for k, P in arms.items()}
    def through(self, dg, o, face):
        """can the lens see through this face: glass, a cut-out, or an object that isn't rendered"""
        if o.hide_render: return True
        try: e = o.evaluated_get(dg); m = e.material_slots[e.data.polygons[face].material_index].material          # the face as it is posed: a modifier may have made more of them
        except (AttributeError, IndexError): return False
        if m is None: return False
        if m.name not in self.clear:
            v = False
            for n in (m.node_tree.nodes if m.node_tree else ()):
                i = n.inputs; v |= n.type in ('BSDF_GLASS', 'BSDF_TRANSPARENT', 'BSDF_REFRACTION'); v |= n.type == 'BSDF_PRINCIPLED' and (i['Transmission Weight'].is_linked or i['Transmission Weight'].default_value > 0.2 or i['Alpha'].is_linked or i['Alpha'].default_value < 0.9)
            self.clear[m.name] = bool(v)
        return self.clear[m.name]
    def free(self, dg, eye, p, own):
        d = p - eye; far = d.length; d = d / far; at = max(self.sc.camera.data.clip_start, 0.005)
        for _ in range(12):
            if at >= far - 0.004: return True
            ok, loc, _n, face, o, _m = self.sc.ray_cast(dg, eye + d * at, d, distance=far - 0.004 - at)
            if not ok: return True
            hit = (loc - eye).length
            if o.name in own:
                if far - hit < 0.25: return True                    # its own skin or sleeve
            if not self.through(dg, o, face): return False
            at = hit + 0.001
        return True
    def hidden(self, name, arm):
        """[per bone] hidden from the lens in the frame that is posed now"""
        import bpy; c = self.sc.camera; dg = bpy.context.evaluated_depsgraph_get(); mc = c.matrix_world.inverted(); w = arm.matrix_world; eye = c.matrix_world.translation; out = []; own = self.own[name]
        k = max(self.sc.render.resolution_x, self.sc.render.resolution_y); lim = [0.55 * c.data.sensor_width / c.data.lens * x / k for x in (self.sc.render.resolution_x, self.sc.render.resolution_y)]
        for b in arm.pose.bones:
            P = [w @ (b.head.lerp(b.tail, u)) for u in (0.0, 0.5, 1.0)]; q = [mc @ p for p in P]; P = [p for p, x in zip(P, q) if x.z < -0.02 and abs(x.x) < -x.z * lim[0] and abs(x.y) < -x.z * lim[1]]
            out.append(bool(P) and not any(self.free(dg, eye, p, own) for p in P))
        return out

class Recorder:
    """add(f) after every posed frame, then save(path): what Take reads"""
    def __init__(self, sc, people, rid, f0, n):
        import bpy
        self.sc, self.P, self.rid, self.f0, self.n = sc, people, rid, f0, n; self.obs = [o for o in bpy.data.objects if o.type in ('MESH', 'EMPTY', 'CAMERA', 'CURVE', 'FONT')]; a = lambda *s: np.full((n,) + s, np.nan, np.float32)
        self.cam = np.zeros((n, 20), np.float32); self.O, self.L = a(len(self.obs), 7), a(len(self.obs), 7); self.V = np.zeros((n, len(self.obs)), bool)
        self.arms = {P['arm'].name: P for P in people}; self.B = {k: a(len(P['arm'].pose.bones), 7) for k, P in self.arms.items()}; self.W = {k: a(4, 4) for k in self.arms}; self.H = {k: np.zeros((n, len(P['arm'].pose.bones)), bool) for k, P in self.arms.items()}; self.sight = Sight(sc, self.arms); self.err = {}; import lkit; self.called = called(getattr(lkit, 'S', {}))
        own = {o.name for P in people for o in P.get('own', [])}; self.skip = np.array([o.name in own for o in self.obs]); self.ps = np.ones(len(self.obs))
    def add(self, f, look=True):
        i = f - self.f0; c = self.sc.camera; r = self.sc.render; self.cam[i, :16] = np.array(c.matrix_world).ravel(); self.cam[i, 16:] = (c.data.lens, c.data.sensor_width, r.resolution_x, r.resolution_y)
        for j, o in enumerate(self.obs):
            if self.skip[j]: continue
            w = o.matrix_world; l = w.translation
            if l.z < -20: continue
            self.O[i, j] = (*l, *w.to_quaternion()); self.V[i, j] = not o.hide_render and max(w.to_scale()) > 1e-3; b = o.matrix_basis; self.L[i, j] = (*b.translation, *b.to_quaternion())
            if o.parent and self.ps[j] == 1: self.ps[j] = max(o.parent.matrix_world.to_scale())
        for k, P in self.arms.items():
            R = P['root'] if 'root' in P else P['arm']; w = P['arm'].matrix_world
            if R.hide_render or w.translation.z < -20 or max(w.to_scale()) < 0.05: continue
            self.W[k][i] = np.array(w)
            for j, x in enumerate(P['arm'].pose.bones): m = x.matrix; self.B[k][i, j] = (*m.translation, *m.to_quaternion())
            if look: self.H[k][i] = self.sight.hidden(k, P['arm'])
    def look(self, f, names):
        """the frame is posed again, skin and all: which bones of these people does something hide from the lens"""
        for k in names: self.H[k][f - self.f0] = self.sight.hidden(k, self.arms[k]['arm'])
    def stand(self):
        """every joint and every thing in the picture as it stands now, in metres"""
        return np.array([tuple(P['arm'].matrix_world @ x.head) for P in self.arms.values() for x in P['arm'].pose.bones] + [(0.0, 0.0, 0.0) if o.hide_render else tuple(o.matrix_world.translation) for o in self.obs])
    def names(self): return ['%s %s' % (k, x.name) for k, P in self.arms.items() for x in P['arm'].pose.bones] + [o.name for o in self.obs]
    def wrists(self):
        """each hand's turn against its forearm in the bind pose, and the kit's limits for it"""
        try: from limits import WRIST
        except ImportError: return {}
        q = lambda b: b.matrix_local.to_3x3().normalized().to_quaternion(); two = lambda B: {s: tuple(q(B['lowerarm_' + s]).inverted() @ q(B['hand_' + s])) for s in 'lr' if 'hand_' + s in B and 'lowerarm_' + s in B}
        return dict(limits=dict(WRIST), wrists={k: two(P['arm'].data.bones) for k, P in self.arms.items()})
    def save(self, path):
        def moves(x): x = x[np.isfinite(x[:, 0])]; return len(x) > 3 and np.ptp(x, axis=0).max() > 1e-4
        c = self.sc.camera; keep = {j for j in range(len(self.obs)) if not self.skip[j] and (moves(self.O[:, j]) or self.obs[j] == c)}; keep = sorted(keep); ob = [self.obs[j] for j in keep]
        meta = dict(rid=self.rid, f0=self.f0, n=self.n, bones={k: [x.name for x in P['arm'].pose.bones] for k, P in self.arms.items()}, len={k: [x.length for x in P['arm'].pose.bones] for k, P in self.arms.items()},
                    parent={k: [x.parent.name if x.parent else '' for x in P['arm'].pose.bones] for k, P in self.arms.items()}, objs=[o.name for o in ob], types=[o.type for o in ob], oparent=[o.parent.name if o.parent else '' for o in ob],
                    obone=[o.parent_bone for o in ob], dim=[float(max(o.dimensions)) if o.type == 'MESH' else 0.0 for o in ob], pscale=[float(self.ps[j]) for j in keep], camera=c.name, err=self.err, called=self.called, **self.wrists())
        there = [k for k in self.B if np.isfinite(self.B[k]).any()]
        np.savez_compressed(path + '.part.npz', meta=json.dumps(meta), cam=self.cam, O=self.O[:, keep], L=self.L[:, keep], V=self.V[:, keep], **{'B_' + k: self.B[k] for k in there}, **{'W_' + k: self.W[k] for k in there}, **{'H_' + k: self.H[k] for k in there}); os.replace(path + '.part.npz', path)

FILE = 'steady.json'
def named(T, out): out['called'] = {k: v for k, v in T.m.get('called', {}).items() if k in out['people'] or k in out['things']}; return out
def steady(pose, here, rid_of):
    """the video's pose function with the frames of steady.json put on after it. No file: the function itself, unchanged"""
    p = os.path.join(here, FILE)
    if not os.path.exists(p) or os.environ.get('LKIT_STEADY') == '0': return pose
    import bpy
    from mathutils import Matrix, Quaternion, Vector
    D = json.load(open(p))['shots']; undo = []; rest = {}; busy = []
    print('STEADY on: %s repairs %d frames in %s' % (FILE, sum(len({f for x in list(P.values()) for f in x if '+' not in f}) for d in D.values() for P in list(d['people'].values()) + [d['things']]), ' '.join(D)))
    def whose(d, name):
        """the object that has this name now"""
        import lkit; x = getattr(lkit, 'S', {}); way = d.get('called', {}).get(name)
        if way is None: return bpy.data.objects.get(name)
        try:
            for k in way: x = x[k]
        except (KeyError, IndexError, TypeError): return None
        return x['arm'] if isinstance(x, dict) else x
    def between(rec, f, u):
        a = rec.get(str(f))
        if a is None: return None
        if u < 1e-4: return a
        b = rec.get('%d+' % f) or rec.get(str(f + 1))
        if b is None: return None
        s = [x + (y - x) * u for x, y in zip(a, b)]; return s
    def pose2(scene, *a):
        if busy: return pose(scene, *a)          # the video poses another moment on its way to this frame (a run through the shot, the camera of the shot before): the frame number isn't that moment's
        while undo: undo.pop()()
        busy.append(1)
        try: r = pose(scene, *a)
        finally: busy.clear()
        d = D.get(rid_of()); f, u = scene.frame_current, scene.frame_subframe
        if d is None or not any(str(f) in x for P in list(d['people'].values()) + [d['things']] for x in list(P.values())): return r
        bpy.context.view_layer.update()
        for an, bones in d['people'].items():
            arm = whose(d, an)
            if arm is None: raise RuntimeError('%s names %s, who is not in this video: run jitter.py fix again' % (FILE, an))
            for n, rec in bones.items():
                v = between(rec, f, u)
                if v is None: continue
                pb = arm.pose.bones[n]; key = (arm.name, n)
                if key not in rest: b = pb.bone; rest[key] = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
                con = [(c, c.influence) for c in pb.constraints]; m0 = pb.matrix_basis.copy()
                if u < 1e-4 and str(f - 1) not in rec and n in ('upperarm_l', 'upperarm_r', 'thigh_l', 'thigh_r', 'pelvis', 'head'):      # the frame before the repair is stored as it was
                    now = (pb.parent.matrix.inverted() @ pb.matrix if pb.parent else pb.matrix).to_quaternion(); off = math.degrees(now.rotation_difference(Quaternion(v[-4:])).angle); off = min(off, 360 - off)
                    if off > 6.0: raise RuntimeError('%s is older than the shot %s: %s %s stands %.0f degrees away from it at frame %d. Run jitter.py fix again' % (FILE, rid_of(), an, n, off, f))
                undo.append(lambda pb=pb, m0=m0, con=con: (setattr(pb, 'matrix_basis', m0), [setattr(c, 'influence', x) for c, x in con]))
                for c, x in con: c.influence = 0.0
                R = rest[key]; q = R.to_quaternion().inverted() @ Quaternion(v[-4:]).normalized(); loc, _, sc = m0.decompose()
                if len(v) == 7: loc = R.to_quaternion().inverted() @ (Vector(v[:3]) - R.translation)
                pb.matrix_basis = Matrix.LocRotScale(loc, q, sc)
        for on, rec in d['things'].items():
            v = between(rec, f, u); o = whose(d, on)
            if v is None or o is None: continue
            m0 = o.matrix_basis.copy(); undo.append(lambda o=o, m0=m0: setattr(o, 'matrix_basis', m0)); o.matrix_basis = Matrix.LocRotScale(Vector(v[:3]), Quaternion(v[3:7]).normalized(), m0.to_scale())
        return r
    return pose2

class Skin:
    """bending the skin and the clothes over the bones is most of the work of a frame, and a pose hardly ever reads them: they rest while
    the bones are measured. Whoever asks for the evaluated scene (a grip that is fitted to the hand) wakes them first, until the next frame"""
    def __init__(self, people, G):
        import bpy, importlib.util as iu; arms = {P['arm'] for P in people}; skins = {o for o in bpy.data.objects if any(m.type == 'ARMATURE' and m.object in arms for m in getattr(o, 'modifiers', []))}; self.on = True
        for o in bpy.data.objects:          # a thing that rides on the skin itself keeps that skin awake
            skins -= {o.parent} if o.parent_type.startswith('VERTEX') else set(); skins -= {getattr(c, 'target', None) for c in [*o.constraints, *(c for b in (o.pose.bones if o.pose else ()) for c in b.constraints)]}
            skins -= {getattr(m, k, None) for m in getattr(o, 'modifiers', []) if o not in skins for k in ('target', 'object')}
        self.mods = [m for o in skins for m in o.modifiers if m.show_viewport]; skin = self
        class Ctx:
            def __getattr__(self, k): return getattr(bpy.context, k)
            def evaluated_depsgraph_get(self): skin.show(True); return bpy.context.evaluated_depsgraph_get()
        class Bpy:
            context = Ctx()
            def __getattr__(self, k): return getattr(bpy, k)
        ours = lambda f: f.startswith(os.getcwd()) or 'pipeline3d' in f.split(os.sep); fake = Bpy()
        names = lambda c: set(c.co_names).union(*(names(x) for x in c.co_consts if hasattr(x, 'co_names')))
        def wakes(f): n = names(f.__code__); return 'show_viewport' in n and bool(n & {'evaluated_get', 'evaluated_depsgraph_get'})          # it reads a bent mesh, and first which modifiers are on
        def waking(f): return functools.wraps(f)(lambda *a, **k: (skin.show(True), f(*a, **k))[1])
        if iu.find_spec('grasp'): import grasp          # the grips are fetched by the first pose that holds something: that is too late here
        sys.modules['bpy'] = fake; ds = [G] + [vars(m) for m in list(sys.modules.values()) if m is not sys.modules.get(__name__) and ours(getattr(m, '__file__', None) or '')]; new = {}
        for d in ds:
            if d.get('bpy') is bpy: d['bpy'] = fake
            for k, v in list(d.items()):
                if isinstance(v, type) and getattr(v, '__module__', '') == d.get('__name__'): [setattr(v, n, waking(f)) for n, f in list(vars(v).items()) if type(f) is type(waking) and wakes(f)]
                elif type(v) is type(waking) and wakes(v): d[k] = new.setdefault(v, waking(v))
    def show(self, on):
        import bpy
        if on == self.on: return
        self.on = on
        for m in self.mods: m.show_viewport = on
        if on: bpy.context.view_layer.update()

# ---------------------------------------------------------------- one shot, in its own process (as the PC renders it)
def scene(rid, out, span=None):
    """runs the video's shots.py up to its run_long, poses every frame of one shot and writes what stands where to <out>"""
    import ast, time, traceback; here = p = os.getcwd()
    while not os.path.isdir(os.path.join(p, 'pipeline3d')):
        if os.path.dirname(p) == p: raise SystemExit('Error: no pipeline3d folder above ' + here)
        p = os.path.dirname(p)
    sys.argv = ['shots.py', '--', 'steady', '10', '1', rid] + os.environ.get('JITTER_ARGS', '').split(); sys.path[:0] = [here] + [os.path.join(p, 'pipeline3d', d) for d in ('longform', 'blender', 'humans', 'props')]
    src = os.path.join(here, 'shots.py'); t = ast.parse(open(src, encoding='utf-8').read(), src); calls = lambda n: any(isinstance(x, ast.Call) and getattr(x.func, 'attr', getattr(x.func, 'id', '')) == 'run_long' for x in ast.walk(n))
    k = next((i for i, n in enumerate(t.body) if calls(n)), None)
    if k is None: raise SystemExit('Error: shots.py never calls lkit.run_long')
    G = {'__name__': '__main__', '__file__': src, '__builtins__': __builtins__}
    def run(build, solve, renders, workdir):
        import bpy, lkit; sc = bpy.context.scene
        if rid == '?': print('SHOTS ' + ' '.join(renders)); return
        build([rid], False); lkit.preload(); bpy.context.view_layer.update(); pose = lkit.settled(solve) if hasattr(lkit, 'settled') else solve; pose = steady(pose, here, lambda: lkit.CUR.get('id'))
        bpy.app.handlers.frame_change_pre.clear(); lkit.CUR['id'] = rid; a, b = lkit.shot(renders[rid][0])
        if hasattr(lkit, 'set_pane'): lkit.set_pane(renders[rid][1])
        f0, f1 = int(round(a * FPS)), int(round(b * FPS))
        if span: f0, f1 = max(f0, span[0]), min(f1, span[1])
        P = people_of(lkit, G); skin = Skin(P, G); R = Recorder(sc, P, rid, f0, f1 - f0); t0 = time.time()
        def put(f, awake=False):
            skin.show(awake); sc.frame_set(f)
            try: pose(sc)
            except Exception: R.err[f] = traceback.format_exc().strip().splitlines()[-1][:200]
            bpy.context.view_layer.update()
        for f in range(f0, f1):
            put(f); R.add(f, False)
            if (f - f0) % 100 == min(20, (f1 - f0) // 2) and not skin.on:          # to be sure: the same frame with the skin on
                x = R.stand()
                for _ in range(4):          # a search that starts where the last one ended comes to rest first: that is not the skin
                    put(f); z, x = x, R.stand()
                    if np.abs(z - x).max() < 1e-4: break
                put(f, True); y = R.stand(); d = np.abs(y - x).max(1)
                k = int(d.argmax())
                if d[k] > 1e-3: raise RuntimeError('frame %d: %s stands %.1f mm elsewhere without the skin: something reads it in a way that Skin does not see' % (f, R.names()[k], 1000 * d[k]))
            if f % 30 == 0: print('frame %d of %d-%d, %.0f s' % (f, f0, f1, time.time() - t0), flush=True)
        first = out + '.first.npz'; R.save(first); look = {}
        for e in Take(first).find():          # only what was found is worth the question whether anybody can see it
            if e['who'] in R.arms and e['kind'] != 'RESTLESS':
                for f in range(e['a'], e['b'] + 1): look.setdefault(f, set()).add(e['who'])
        for f in sorted(look): put(f, True); R.look(f, look[f])
        R.save(out); os.remove(first)
        print('RECORDED %s: %d frames, %d people, %d errors, %.0f s' % (rid, f1 - f0, len(P), len(R.err), time.time() - t0), flush=True)
    G['jitter_hook'] = lambda: (__import__('lkit').__dict__.__setitem__('run_long', run), G.__setitem__('run_long', run) if 'run_long' in G else None)
    t.body.insert(k, ast.fix_missing_locations(ast.copy_location(ast.parse('jitter_hook()').body[0], t.body[k]))); exec(compile(t, src, 'exec'), G)

# ---------------------------------------------------------------- the driver
def blender_python():
    import subprocess
    for p in (os.environ.get('READY_PYTHON'), sys.executable, os.path.expanduser('~/bpyenv/bin/python')):
        if p and os.path.exists(p) and subprocess.run([p, '-c', 'import importlib.util as u, sys; sys.exit(not (u.find_spec("bpy") and u.find_spec("numpy")))']).returncode == 0: return p
    raise SystemExit('no Python with bpy and numpy (pipeline3d/setup-cloud.sh makes one)')

def record(video, shots, work, jobs=None, env=None, spans=None):
    """{shot: Take} of every shot named (all of them when none is), a few processes at a time"""
    import subprocess, time; B = os.path.join(os.path.abspath(video), 'blender'); py = blender_python(); me = os.path.abspath(__file__); os.makedirs(work, exist_ok=True); env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1', **(env or {}))
    if not os.path.exists(os.path.join(B, 'shots.py')): raise SystemExit('%s has no blender/shots.py' % video)
    if not shots:
        r = subprocess.run([py, me, 'scene', '?', '-'], cwd=B, env=env, capture_output=True, text=True); l = [x for x in r.stdout.splitlines() if x.startswith('SHOTS ')]
        if not l: raise SystemExit('shots.py named no shots: ' + (r.stderr.strip().splitlines() or ['?'])[-1])
        shots = l[0].split()[1:]
    free = int(open('/proc/meminfo').read().split('MemAvailable:')[1].split()[0]) / 1e6 if os.path.exists('/proc/meminfo') else 8; jobs = jobs or max(1, min(3, int(free // 3.5))); todo = list(shots); run = {}; T = {}
    while todo or run:
        while todo and len(run) < jobs:
            i = todo.pop(0); out = os.path.join(work, i + '.npz'); log = open(os.path.join(work, i + '.log'), 'w'); sp = (spans or {}).get(i)
            if os.path.exists(out): os.remove(out)
            run[i] = (subprocess.Popen([py, '-u', me, 'scene', i, out] + ([str(x) for x in sp] if sp else []), cwd=B, env=env, stdout=log, stderr=subprocess.STDOUT), out)
        time.sleep(0.5)
        for i, (p, out) in list(run.items()):
            if p.poll() is None: continue
            del run[i]
            if not os.path.exists(out): print('NOT CHECKED %s: %s' % (i, (open(os.path.join(work, i + '.log'), errors='replace').read().strip().splitlines() or ['?'])[-1][:200]), flush=True); T[i] = None; continue
            T[i] = Take(out)
    return {i: T[i] for i in shots}

def grouped(found):
    """one entry per movement, not one per joint: what shakes in the same frames is one shake"""
    out = []; HARD = ('SHAKE', 'TWITCH', 'POP')
    for e in sorted(found, key=lambda e: (e['kind'] not in HARD, -e['px'])):
        q = next((q for q in out if q['who'] == e['who'] and (q['kind'] in HARD) == (e['kind'] in HARD) and e['a'] <= q['b'] + 3 and e['b'] >= q['a'] - 3), None)
        if q is None and e['part'] == 'thing': q = next((q for q in out if q['part'] == 'thing' and q['kind'] == e['kind'] and abs(q['a'] - e['a']) < 2), None)
        if q: q['more'] += 1; q['a'], q['b'] = min(q['a'], e['a']), max(q['b'], e['b'])
        else: out.append(dict(e, more=0))
    return out
def lines(found, head='  '):
    return [head + '%-8s %5.1f px  %s %s, frame %d%s = %.2f s%s' % (e['kind'], e['px'], e['who'], e['part'] if e['part'] != 'camera' else '', e['a'], '-%d' % e['b'] if e['b'] > e['a'] else '', e['a'] / FPS, ' (+%d more in the same movement)' % e['more'] if e['more'] else '') for e in grouped(found)]

def film(path, W=720):
    """a finished film, whatever made it: some 1,200 marks are followed over 18 frames at a time, and what several neighbours do together
    in the same frames is a movement of the picture (one mark alone is noise). Needs OpenCV. Cuts are found by the picture itself."""
    import cv2; cv2.setNumThreads(2); cap = cv2.VideoCapture(path)
    if not cap.isOpened(): raise SystemExit('Error: %s is no film that OpenCV can open' % path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0; prev = None; live = []; out = []; f = 0; cuts = []; K = None
    def close(b):
        """b: a batch of marks followed together: start frame, paths"""
        x = np.stack(b['p'], 1)                                     # marks, frames, 2
        if x.shape[1] < 10: return
        good = b['ok']; x = x[good] * K; m = []
        for t in x: m += [(t.mean(0), k, px, b['f'] + i, b['f'] + j) for k, px, i, j in events(t.astype(float), np.ones(len(t), bool), FIX)]
        for k in FIX:
            e = [y for y in m if y[1] == k]
            while e:
                s = max(e, key=lambda y: sum(np.linalg.norm(y[0] - z[0]) < 110 and abs(y[3] - z[3]) <= 2 for z in e)); g = [z for z in e if np.linalg.norm(s[0] - z[0]) < 110 and abs(s[3] - z[3]) <= 2]; e = [z for z in e if not any(z is y for y in g)]
                near = int((np.linalg.norm(x.mean(1) - s[0], axis=1) < 110).sum())
                if len(g) >= 6 and len(g) >= 0.12 * near:
                    c = np.median([z[0] for z in g], 0); out.append(dict(who='picture', part='at %d,%d (%d marks)' % (c[0], c[1], len(g)), kind=k, px=float(np.median([z[2] for z in g])), a=min(z[3] for z in g), b=max(z[4] for z in g)))
    while True:
        ok, im = cap.read()
        if not ok: break
        h, w = im.shape[:2]; K = max(h, w) / 1920.0; K = (min(h, w) / W) / K; g = cv2.cvtColor(cv2.resize(im, (int(w * W / min(h, w)), int(h * W / min(h, w))), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            small = [cv2.calcHist([y], [0], None, [32], [0, 256]).ravel() / y.size for y in (prev, g)]
            if np.abs(small[0] - small[1]).sum() > 0.5 or np.abs(prev.astype(np.int16) - g).mean() > 38:
                for b in live: close(b)
                live = []; cuts.append(f)
        for b in live:
            p0 = b['p'][-1].astype(np.float32)[:, None]; o = dict(winSize=(17, 17), maxLevel=3); p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, **o); pb, sb, _ = cv2.calcOpticalFlowPyrLK(g, prev, p1, None, **o)
            b['ok'] &= (st[:, 0] > 0) & (sb[:, 0] > 0) & (np.linalg.norm((pb - p0)[:, 0], axis=1) < 0.6); b['p'].append(p1[:, 0])
        for b in [b for b in live if len(b['p']) >= 24]: close(b); live.remove(b)
        if f % 12 == 0 or (cuts and cuts[-1] == f):
            q = cv2.goodFeaturesToTrack(g, 1200, 0.004, 9)
            if q is not None: live.append(dict(f=f, p=[q[:, 0]], ok=np.ones(len(q), bool)))
        prev = g; f += 1
    if not f: raise SystemExit('Error: no picture could be read from ' + path)
    for b in live: close(b)
    return out, f, fps, cuts

def main(a):
    own = [x for x in a if '=' in x and not os.path.exists(x)]; a = [x for x in a if x not in own]          # look=1 and the like: for the video's shots.py
    if own: os.environ['JITTER_ARGS'] = ' '.join(own)
    if len(a) == 2 and a[0] == 'film':
        ev, n, fps, cuts = film(a[1]); l = lines(ev); print('\n'.join(l)); print('FILM %s: %d frames at %.4g, %d cuts, %d places that shake%s' % (os.path.basename(a[1]), n, fps, len(cuts), len(l), '' if abs(fps - FPS) < 1.5 else ' (the limits are made for 30 pictures a second)')); return int(bool(l))
    if len(a) >= 3 and a[0] == 'scene': return scene(a[1], a[2], tuple(int(x) for x in a[3:5]) if len(a) > 4 else None)
    if len(a) < 2 or a[0] not in ('check', 'fix'): print(__doc__); return 2
    import tempfile; mode, video, shots = a[0], a[1].rstrip('/'), a[2:]; work = os.path.join(tempfile.gettempdir(), 'jitter_' + os.path.basename(video)); FP = os.path.join(video, 'blender', FILE); hard = 0
    T = record(video, shots, work, env={'LKIT_STEADY': '0'} if mode == 'fix' else None); D = json.load(open(FP)) if os.path.exists(FP) else {'shots': {}}; again = {}; stays = 0
    for i, t in T.items():
        if t is None: hard += 1; stays += 1; continue
        hard += len(t.m['err']); ev = t.find(); bad = [e for e in ev if e['kind'] in FIX]; hard += len(bad); print('%s: %s' % (i, 'steady' if not ev else '%d find%s' % (len(lines(ev)), 's' * (len(lines(ev)) > 1)))); print('\n'.join(lines(ev))) if ev else None
        for f, e in list(t.m['err'].items())[:2]: print('  the pose failed at frame %s: %s' % (f, e))
        if mode == 'fix':
            D['shots'].pop(i, None)
            if not bad: continue
            left = []; out, l = fix(t); left += l; fix_things(t, out, left)
            span = (0, -1)
            if out['people'] or out['things']: D['shots'][i] = named(t, out); fr = [int(f.strip('+')) for P in list(out['people'].values()) + [out['things']] for x in P.values() for f in x]; span = again[i] = (min(fr) - 12, max(fr) + 13)
            rest = [e for e in t.find() if e['kind'] in FIX and not span[0] <= e['a'] < span[1]]; stays += len(rest)      # the posed scene is looked at again only round the repair
            if rest: print('  not repaired:'); print('\n'.join(lines(rest, '    ')))
    if mode == 'check': print('JITTER: %d in %d shots' % (hard, len(T))); return int(hard > 0)
    json.dump(D, open(FP + '.part', 'w'), separators=(',', ':')); os.replace(FP + '.part', FP) if D['shots'] else (os.remove(FP + '.part'), os.path.exists(FP) and os.remove(FP))
    hard = stays
    if again:
        print('Checking the repair on the posed scene ...', flush=True)
        for i, t in record(video, list(again), os.path.join(work, 'after'), spans=again).items():
            if t is None: hard += 1; continue
            bad = [e for e in t.find() if e['kind'] in FIX]; hard += len(bad) + len(t.m['err']); print('%s: %s' % (i, 'repaired' if not bad else 'STILL THERE')); print('\n'.join(lines(bad))) if bad else None
            for f, e in list(t.m['err'].items())[:2]: print('  the pose failed at frame %s: %s' % (f, e))
    print('JITTER after the repair: %d. %s' % (hard, 'Commit %s with the video.' % FP if D['shots'] else 'Nothing to repair.')); return int(hard > 0)

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
