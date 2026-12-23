"""test/travel_paths_test.py [n=60] [seed=11]: travel.go on random paths with short legs, hairpins and stairs with corners
close by. Every walk must keep the hips at 84 % of standing or more, pass within 0.5 m of every path point and never split
the feet more than a leg length, or raise a ValueError that says why. Motion only, no pictures (about 1 s a path).

    ACT_TAKES=... AFK_HUMANS=... ~/bpyenv/bin/python -I test/travel_paths_test.py 60 11
"""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import bench, numpy as np, act, travel


def people():
    import human
    out = {}
    for c in ('pax_m', 'com_f', 'kid_5'):
        bench._scene(); P = human.build(c, c); out[c] = {'_g': act.Geom(P), 'char': c}
    return out

def measure(w, pts):
    G = w.g; st = 0.5 * sum(G.thigh[s] + G.calf[s] + G.ank[s][2] for s in 'lr'); z = [np.array([w._gz(*x[:2]) for x in w.ank[s]]) for s in 'lr']
    flat = np.abs(z[0] - z[1]) < 1e-3; near = np.min(np.stack([np.pad(flat, 30, 'edge')[i:i + w.n] for i in range(61)]), 0)      # half a second away from any step
    h = float(np.min(np.where(near, (w.pel[:, 2] - z[0]) / st, 1.0))); sp = float((np.linalg.norm((w.ank['l'] - w.ank['r'])[:, :2], axis=1) / G.leg).max())
    miss = max(min(math.dist(q, x[:2]) for x in w.pel[::3]) for q in pts)
    return h, sp, miss

def main(n=60, seed=11):
    who = people(); real = act.Geom; act.Geom = lambda P: P['_g'] if '_g' in P else real(P); r = random.Random(seed); bad = []; no = []; low = []
    def one(tag, c, p, **kw):
        try: w = travel.go(who[c], p, **kw)
        except ValueError as e: no.append((tag, str(e))); return
        h, sp, miss = measure(w, p); low.append(h)
        if h < 0.84 or sp > 1.02 or miss > 0.5: bad.append((tag, c, round(h, 3), round(sp, 2), round(miss, 2), p, kw))
    one('reported', 'com_f', [(-0.4, -0.73), (-0.15, -0.32), (0.12, -0.14), (0.86, 0.04), (1.6, 0.1)], face_start=3.01, face_end=0.06, t_go=1.6, speed=1.26, seed=5135)
    for k in range(n):
        c = r.choice(list(who)); a = r.uniform(-3.1, 3.1); kw = dict(seed=r.randrange(9999))
        if k % 3 == 2:                                                 # a stair with a corner right before and after it
            b, q = a + r.uniform(-1.6, 1.6), a + r.uniform(-1.6, 1.6); m = r.randint(1, 5); rise = r.choice((0.17, -0.17, 0.15)); d0, d1 = r.uniform(0.2, 0.9), r.uniform(0.2, 0.9); X = d0 + 0.29 * m + d1; u = (math.cos(a), math.sin(a))
            p = [(-math.cos(b), -math.sin(b)), (0.0, 0.0), (u[0] * X, u[1] * X), (u[0] * X + math.cos(q), u[1] * X + math.sin(q))]
            kw['ground'] = travel.stairs((u[0] * d0, u[1] * d0), a, m, rise, 0.29, z0=0.0 if rise > 0 else -rise * m)
        else:
            p = [(0.0, 0.0)]
            for i in range(r.randint(1, 5)):
                l = r.choice((r.uniform(0.05, 0.6), r.uniform(0.3, 1.0), r.uniform(1, 3))); p.append((p[-1][0] + l * math.cos(a), p[-1][1] + l * math.sin(a))); a += r.choice((r.uniform(-1.5, 1.5), r.uniform(-3.1, 3.1)))
            if r.random() < 0.5: kw['face_start'] = r.uniform(-3, 3)
            if r.random() < 0.5: kw['face_end'] = r.uniform(-3, 3)
        one(k, c, p, **kw)
    print('paths %d  walked %d  refused %d  hips lowest %.3f median %.3f' % (n + 1, len(low), len(no), min(low), float(np.median(low))))
    for x in no: print('refused', x)
    for x in bad: print('BAD', x)
    print('OK' if not bad else 'FAIL'); return 1 if bad else 0

if __name__ == '__main__': sys.exit(main(*[int(a) for a in sys.argv[1:3]]))
