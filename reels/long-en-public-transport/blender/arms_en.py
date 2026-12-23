"""arms_en.py: arms that don't go through their owner's legs, body or head (Mads, 23 Dec 2026: "make it so arms can't go through anything").

The kit's humans/clear.py finds, for a whole shot at once, the smallest smooth turn of each arm that keeps it outside the
clothes. Here that is worked out beforehand in the cloud (fullcheck/armplan.py) and kept in arms_en.json, so the PC only
applies it and every frame can still be posed alone, in any order.

    before()          at the start of every posed frame: the arms are what the shots left them as
    after(sid, t)     when the shot is posed: the kept turns are added
    pin(P, side, k)   a hold says that this hand must stay where it is (a phone the camera aims at, a pole, a case handle):
                      only the elbow may swing. Read by armplan.py.
EN_ARMS=0 switches it off."""
import json, os
import numpy as np

ON = os.environ.get('EN_ARMS', '1') == '1'
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'arms_en.json')
TABLE = json.load(open(FILE)) if os.path.exists(FILE) else {}      # {shot: {'t0': s, 'hz': n, 'arms': {'<figure> <side>': [[5 numbers], ...]}}}
BONES = ('upperarm_', 'lowerarm_', 'hand_')
_was = []                   # what before() puts back

def pin(P, side, k=1.0):
    d = P.setdefault('_pin', {}); d[side] = max(d.get(side, 0.0), float(k))

def at(c, x):
    """the turn at moment x (in steps of the table), a smooth curve through the kept ones"""
    n = len(c); x = min(max(x, 0.0), n - 1.0); i = min(int(x), max(n - 2, 0)); f = x - i
    p = [np.asarray(c[min(max(i + j, 0), n - 1)], float) for j in (-1, 0, 1, 2)]
    return 0.5 * (2 * p[1] + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f ** 2 + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)

def before(figs):
    while _was:
        P, s, basis, inf, M = _was.pop(); pb = P['arm'].pose.bones
        for b, m in zip(BONES, basis): pb[b + s].matrix_basis = m
        pb['lowerarm_' + s].constraints['IK'].influence, pb['hand_' + s].constraints['Copy Rotation'].influence = inf
        if M is None: P.pop('_M', None)
        else: P['_M'].update(M)
    for P in figs: P['_pin'] = {}; P['_in'] = {}; P['_along'] = {}

def turn(P, s, v):
    import clear
    pb = P['arm'].pose.bones; M = P.get('_M')
    _was.append((P, s, [pb[b + s].matrix_basis.copy() for b in BONES],
                 (pb['lowerarm_' + s].constraints['IK'].influence, pb['hand_' + s].constraints['Copy Rotation'].influence),
                 None if M is None else {b + s: M[b + s] for b in BONES if b + s in M}))
    if M is None: P['_M'] = {}
    hand = lambda: P['arm'].matrix_world @ pb['hand_' + s].matrix
    H = hand(); clear.turn(P, s, v)
    for o in P.get('_along', {}).get(s, ()): o.matrix_world = hand() @ H.inverted() @ o.matrix_world

def after(sid, t, figs):
    T = TABLE.get(sid) if ON else None
    if not T: return
    import bpy
    fresh = False
    for P in figs:
        for s in 'lr':
            c = T['arms'].get(P['arm'].name + ' ' + s)
            if c is None or P['root'].matrix_world.translation.z < -40: continue
            v = at(c, (t - T['t0']) * T['hz'])
            if float(np.abs(v).max()) < 1e-4: continue
            if not fresh: bpy.context.view_layer.update(); fresh = True
            turn(P, s, v)
