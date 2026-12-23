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
    import meet
    her = S.figs['her']; M = S.mark
    pf = meet.sit_down(her, M['seat'], 0.0, t0=0.3, seconds=S.dur); S.perf = pf
    S.cam = bench.cam34([(-0.45, -0.3, 0), (1.0, 0.4, 0), (0.3, 0.0, 1.78)], yaw=-52, lens=45)      # the stage's own camera also holds the walk of the old variant: too far
    ahead = (pf.xy0[0] + 3 * math.cos(pf.face0), pf.xy0[1] + 3 * math.sin(pf.face0), 1.45)
    gz = act.Gaze([(0.0, ahead), (0.12, M['seat'] + Vector((-0.1, 0, 0.35))), (0.75, None), (pf.t_sit + 0.3, (4, 0.8, 1.3)), (pf.t_sit + 1.7, (2.0, -4.0, 1.5)), (pf.t_sit + 3.3, (4, 0.5, 1.2))], head=0.5)     # a glance at the seat (eyes more than head), then she moves; later out of the window
    def pose(t):
        pf.pose(her, t); gz.pose(her, t)
    return pose

@bench.register('stand_up', 'act')
def _(S):
    import meet
    her = S.figs['her']; M = S.mark
    S.dur = 6.5; pf = meet.stand_up(her, M['seat'], 0.0, t0=1.2, seconds=S.dur); S.perf = pf; print('MARKS up %.2f stand %.2f' % (pf.t_up, pf.t_stand))
    S.cam = bench.cam34([(-0.45, -0.3, 0), (1.0, 0.4, 0), (0.3, 0.0, 1.78)], yaw=-52, lens=45)      # the stage's own camera also holds the walk of the old variant: too far
    gz = act.Gaze([(0.0, (4, 1.5, 1.2)), (pf.t0 + 0.1, None), (pf.t_up + 0.5, (3.0, -1.6, 1.4)), (pf.t_stand + 1.1, (4, 0.2, 1.45)), (pf.t_stand + 2.2, (3.0, 2.0, 1.3))])     # up: a look down the aisle she will take, then ahead
    def pose(t):
        pf.pose(her, t); gz.pose(her, t)
    return pose

def _follow(pf, dur, yaw=-72.0, dist=4.6, lens=45.0):
    """a side camera that stands still and pans with the walker (the figure fills about two thirds of the height)"""
    import numpy as np
    xs = act.smooth(pf.pel[:, :2], 25.0); c = xs.mean(0); y = math.radians(yaw)
    loc = (float(c[0] + math.cos(y) * dist), float(c[1] + math.sin(y) * dist), 1.25)
    def look(t):
        p = xs[min(len(xs) - 1, max(0, int(t * act.FPS)))]; return (float(p[0]), float(p[1]), 0.92)
    return dict(loc=loc, look=look, lens=lens)

@bench.stage('walk_sit')
def _(S):
    """she walks 3 m along the aisle to a bus seat, turns, sits down and sits"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    seat = S.seat((0.0, 0.0), face=0.0)
    S.mark = dict(seat=seat, a=Vector((3.2, 0.75, 0)))
    S.dur = 9.0; S.cam = bench.cam34([(3.2, 0.75, 0), (3.2, 0.75, 1.8), (-0.4, -0.3, 0), (0, 0.3, 1.7)], yaw=-70, lens=45)

@bench.register('walk_sit', 'act')
def _(S):
    import meet
    her = S.figs['her']; M = S.mark
    pf = meet.walk_sit(her, [M['a'][:2]], M['seat'], 0.0, seconds=S.dur); S.perf = pf
    S.cam = _follow(pf, S.dur)
    gz = act.Gaze([(0.0, None), (pf.t0 - 1.0, M['seat'] + Vector((-0.1, 0, 0.3))), (pf.t0 + 0.5, None), (pf.t_sit + 0.4, (4, 0.8, 1.3)), (pf.t_sit + 1.8, (2.0, -4.0, 1.5)), (pf.t_sit + 3.4, (4, 0.5, 1.2))], head=0.6)
    def pose(t):
        pf.pose(her, t); gz.pose(her, t)
    return pose

@bench.stage('stand_walk')
def _(S):
    """she sits on a bus seat, stands up and walks off along the aisle"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    seat = S.seat((0.0, 0.0), face=0.0)
    S.mark = dict(seat=seat, way=[(1.3, 0.35), (3.4, 0.75)])
    S.dur = 8.0; S.cam = bench.cam34([(3.4, 0.75, 0), (3.4, 0.75, 1.8), (-0.4, -0.3, 0), (0, 0.3, 1.7)], yaw=-70, lens=45)

@bench.register('stand_walk', 'act')
def _(S):
    import meet
    her = S.figs['her']; M = S.mark
    pf = meet.stand_up(her, M['seat'], 0.0, t0=1.5, seconds=S.dur, then=M['way']); S.perf = pf
    S.cam = _follow(pf, S.dur)
    gz = act.Gaze([(0.0, (4, 1.5, 1.2)), (pf.t0 + 0.1, None)])
    def pose(t):
        pf.pose(her, t); gz.pose(her, t)
    return pose
