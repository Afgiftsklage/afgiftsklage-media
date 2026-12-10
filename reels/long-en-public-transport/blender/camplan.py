# reels/long-en-public-transport/blender/camplan.py : the English long video's CAMERA timeline (10 Dec 2026).
#
# Mads's camera rules (pipeline3d/blender/CAMERA.md, cam.py): one move per shot, no cut inside one place (move the
# camera instead), transitions between places made by the camera, nothing freezes or pops. The shot functions in
# shots.py still pose the scene and propose a framing (shoot -> LEG); this file decides what the camera does:
#   legacy()      the shot code's own camera, as it was (a shot that already keeps the rules)
#   oner(keys)    ONE continuous eased move through framings at given times (it never stops between keys, so it
#                 counts as one move): replaces a cut inside one place by moving to the next subject
#   cam.*         any cam.py preset or transition (blur_in/blur_out, through_in/through_out, hold, handover ...)
# Framings come from camtable.json: L(t) = the legacy camera at time t (every frame, written by
#   CAMPLAN=0 CHECK_STEP=1 CAMLOG=raw.json blender -b --python shots.py -- check 25 1 all ; python camplan.py --table raw.json
#   one shot only: ... check 25 1 <shot id> ; python camplan.py --table raw.json --merge
# Check before any render (no Blender):  python camplan.py --check
import json, os, math, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '../../../pipeline3d/blender')))
import cam
FPS = 30
TABLE_F = os.path.join(HERE, 'camtable.json')
TABLE = {}
if os.path.exists(TABLE_F):
    for k, v in json.load(open(TABLE_F)).items(): TABLE[int(k)] = v

def L(t, **kw):
    """the legacy framing at time t (nearest frame in the table), optionally changed (loc=, tgt=, lens=, fstop=, focus=)"""
    f = int(round(t * FPS)); r = TABLE.get(f)
    if r is None:
        ks = sorted(TABLE); f = min(ks, key=lambda k: abs(k - f)); r = TABLE[f]
    loc, tgt, lens, fstop, focus, shake = r
    F = cam.F(loc, tgt, lens, fstop, focus, shake)
    return F.moved(**kw) if kw else F

class legacy(cam.Preset):
    """the shot code's own camera (live LEG in Blender, the table outside it)"""
    kind, move = 'legacy', True
    LIVE = {}
    def __call__(self, t, a, b):
        g = legacy.LIVE
        if g and abs(g.get('t', -9) - t) < 1e-6:
            return cam.F(tuple(g['loc']), tuple(g['tgt']), g['lens'], g['fstop'], tuple(g['focus']), g['shake'])
        return L(t)

def _herm(ts, ps, t):
    """cubic Hermite through (ts, ps): interior tangents from the neighbours, zero at both ends (eased start and stop)"""
    n = len(ts)
    if t <= ts[0]: return ps[0]
    if t >= ts[-1]: return ps[-1]
    i = max(0, min(n - 2, int(np.searchsorted(ts, t, side='right')) - 1))
    def m(k):
        if k == 0 or k == n - 1: return ps[k] * 0
        return (ps[k + 1] - ps[k - 1]) / (ts[k + 1] - ts[k - 1])
    h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * ps[i] + h10 * h * m(i) + h01 * ps[i + 1] + h11 * h * m(i + 1)

class oner(cam.Preset):
    """one continuous camera move through framings keys = [(t, F), ...] (absolute times). Holds (with a drift) before
    the first key and after the last; eases out of the first and into the last. Camera position and aim point are
    smooth curves through the keys. even (0..1) blends the keys' own timing with an even pace along the whole path,
    so the camera never slows to a stop between keys: the checker (and the eye) sees ONE move, not several."""
    kind, move = 'oner', True
    def __init__(self, keys, even=0.5, amp=0.004, seed=2.0):
        self.ts = np.array([k[0] for k in keys], float); self.Fs = [k[1] for k in keys]; self.amp, self.seed = amp, seed
        self.P = {a: [np.asarray(getattr(F, a), float) for F in self.Fs] for a in ('loc', 'tgt', 'focus')}
        self.S = {a: [np.asarray([getattr(F, a)], float) for F in self.Fs] for a in ('lens', 'fstop', 'shake')}
        self.even = even
        # path length along the keys' own timing, sampled finely; the even pace is eased (io5) over the whole move
        t0, t1 = self.ts[0], self.ts[-1]; n = max(8, int((t1 - t0) * 120)); self.tt = np.linspace(t0, t1, n + 1)
        X = [self._raw(t) for t in self.tt]
        d = [0.0] + [float(np.linalg.norm(q - p)) for p, q in zip(X, X[1:])]; self.cc = np.cumsum(d)
    def _raw(self, t):
        return np.concatenate([_herm(self.ts, self.P['loc'], t), 0.5 * _herm(self.ts, self.P['tgt'], t), 0.01 * _herm(self.ts, self.S['lens'], t)])
    def _warp(self, t):
        t0, t1 = self.ts[0], self.ts[-1]
        if t <= t0 or t >= t1 or self.even <= 0 or self.cc[-1] < 1e-6: return t
        own = float(np.interp(t, self.tt, self.cc)); ev = self.cc[-1] * cam.e_io5((t - t0) / (t1 - t0))
        c = (1 - self.even) * own + self.even * ev
        return float(np.interp(c, self.cc, self.tt))
    def __call__(self, t, a, b):
        u = self._warp(t)
        loc = _herm(self.ts, self.P['loc'], u); tgt = _herm(self.ts, self.P['tgt'], u)
        return cam.F(loc + cam.drift(t, self.seed, self.amp), tgt, float(_herm(self.ts, self.S['lens'], u)[0]),
                     float(_herm(self.ts, self.S['fstop'], u)[0]), _herm(self.ts, self.P['focus'], u), float(_herm(self.ts, self.S['shake'], u)[0]))

def LG(): return legacy()
def seg(place, a, b, body=None, enter=None, exit=None, subject=None, name=None):
    return cam.seg(place, a, b, body or LG(), enter=enter, exit=exit, subject=subject, name=name)

from camplan_segs import build
PLAN = build(seg, L, oner, cam, list(TABLE.keys())) if TABLE else []

def frame(t, LEG):
    """the camera for time t: None = use the shot code's own framing (legacy segment, no transition running)"""
    if not PLAN: return None
    legacy.LIVE = LEG
    s = cam.seg_at(PLAN, t)
    in_tr = (s.enter is not None and t < s.ba) or (s.exit is not None and t >= s.bb)
    if isinstance(s.body, legacy) and not in_tr: return None
    loc, tgt, lens, fstop, focus, shake = s(t).tuple()
    return loc, tgt, lens, fstop, focus, shake

if __name__ == '__main__':
    if '--table' in sys.argv:        # raw CAMLOG -> camtable.json {frame: [loc, tgt, lens, fstop, focus, shake]}
        raw = json.load(open(sys.argv[sys.argv.index('--table') + 1]))
        out = json.load(open(TABLE_F)) if '--merge' in sys.argv and os.path.exists(TABLE_F) else {}   # --merge: refresh only the frames in raw
        for rid, t, loc, tgt, lens, fstop, focus, shake, env in raw:
            out[str(int(round(t * FPS)))] = [loc, tgt, round(lens, 3), round(fstop, 3), focus, round(shake, 3)]
        json.dump(out, open(TABLE_F, 'w'), separators=(',', ':')); print('camtable:', len(out), 'frames')
    if '--check' in sys.argv:
        cam.project.__defaults__ = (16 / 9,)          # a 16:9 film, not a vertical Reel
        print(cam.check(PLAN))
