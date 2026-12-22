"""test/bench_act.py: variant 'act' = the whole-body performances of act.py on the bench stages."""
import math, sys, os
import bench, human, act, face as hface
from mathutils import Vector
R = math.radians

def shift(perf_pose, t0):
    return lambda t: perf_pose(max(0.0, t - t0))

@bench.register('walk_stop_turn', 'act')
def _(S):
    her = S.figs['her']; M = S.mark; L = act.Geom(her).leg
    m = act.load('83_37').mirror().cut(0.55, 6.0)
    m = m.place((M['a'].x / L, 0), 0.0, at=0.0).steer((M['b'].x / L, M['b'].y / L), M['face1'], a=0.3, b=4.3)
    pf = act.Performance(her, m); S.perf = pf; S.dur = min(S.dur, pf.seconds)
    gz = act.Gaze([(2.3, M['reader'])])
    def pose(t):
        pf.pose(her, t); gz.pose(her, t)
    return pose

@bench.register('sit_down', 'act')
def _(S):
    her = S.figs['her']; M = S.mark; L = act.Geom(her).leg
    sit = act.seat_fit(act.load('113_15').cut(0.0, 5.0), her, M['seat'], 0.0)
    pf = act.Performance(her, sit); S.perf = pf; S.dur = pf.seconds
    gz = act.Gaze([(0.0, M['seat']), (0.8, None), (2.6, (4, 0.8, 1.3))])
    def pose(t):
        pf.pose(her, t); k = act.bell((t - pf.m.marks['sit'] + 0.35) / 0.8)
        for s in 'lr': act.lap(her, s, k)
        gz.pose(her, t)
    return pose

@bench.register('stand_up', 'act')
def _(S):
    her = S.figs['her']; M = S.mark; L = act.Geom(her).leg
    m = act.seat_fit(act.load('114_06').cut(1.6, 6.6), her, M['seat'], 0.0)
    pf = act.Performance(her, m); S.perf = pf; S.dur = min(S.dur, pf.seconds)
    gz = act.Gaze([(0.0, (4, 1.5, 1.2)), (0.7, None), (2.4, (4, -0.5, 1.4))])
    def pose(t):
        pf.pose(her, t); k = 1 - act.bell((t - pf.m.marks['up'] + 0.1) / 0.6)
        for s in 'lr': act.lap(her, s, k)
        gz.pose(her, t)
    return pose
