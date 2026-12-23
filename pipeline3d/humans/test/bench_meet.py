"""test/bench_meet.py: passenger and inspector dealing with each other (meet.py): handover 'act', scan 'act', and the
stage 'approach'."""
import math, os
import bench, human, act, meet
from mathutils import Vector
R = math.radians

def _light(P):
    """bench only: the inspector's black clothes swallow his arms in the workbench render, so here they are grey-blue"""
    import bpy
    for o in P['mesh']:
        if human._kind(o) != 'garment' or o is P.get('scanner') or o.parent is P.get('scanner'): continue
        n = o.name.lower(); col = (0.10, 0.11, 0.13, 1.0) if any(w in n for w in ('pant', 'trous', 'shoe', 'boot')) else (0.33, 0.40, 0.50, 1.0)
        m = bpy.data.materials.new('bench_light_' + o.name); m.diffuse_color = col
        for s in o.material_slots: s.material = m

@bench.register('handover', 'act')
def _(S):
    her, insp = S.figs['her'], S.figs['insp']; M = S.mark
    _light(insp)
    give = meet.Handover(her, insp, t0=1.0, after=meet.card_read)
    back = meet.Handover(insp, her, t0=give.t_end + 1.1, before=meet.card_read, after=meet.card_rest)
    S.dur = back.t_end + 0.9; S.h = (give, back)
    b_her = meet.standing(her, M['her'][:2], 0.0, S.dur, 'listen', leans=[give, back], toward=M['insp'][:2], sway=1.0,
                          shifts=[(0.15, -0.035), (give.t_end + 0.5, 0.05), (back.t_end - 0.35, -0.04)])
    b_in = meet.standing(insp, M['insp'][:2], R(180), S.dur, 'calm', leans=[give, back], toward=M['her'][:2], shifts=[(back.t_end - 0.1, 0.03)])
    S.props['card'] = [her['card'], insp['card']]
    eye_i = lambda t: human.eye_world(insp); eye_h = lambda t: human.eye_world(her)
    card = lambda t: (give if t < back.t0 - 0.3 else back).card_point()
    g_her = act.Gaze([(0.0, eye_i), (give.t0 - 0.25, card), (give.t_swap + 0.1, eye_i), (give.t_end - 0.1, card), (back.t0 - 0.45, eye_i),
                      (back.t0 + 0.35, card), (back.t_swap + 0.25, eye_i), (back.t_end - 0.15, card), (back.t_end + 0.45, eye_i)], head=0.5)     # a card in the hand is looked at with the eyes more than with the head
    g_in = act.Gaze([(0.0, eye_h), (give.t0 + 0.45, card), (give.t_end + 0.55, eye_h), (give.t_end + 0.95, card), (back.t_swap - 0.05, eye_h), (back.t_end + 0.3, (-3.0, 2.5, 1.4))], head=0.6)
    def pose(t):
        b_her.pose(her, t); b_in.pose(insp, t)
        (give if t < back.t0 - 0.3 else back).pose(t)
        g_her.pose(her, t); g_in.pose(insp, t)
        meet.nod(insp, t, [give.t_end + 0.1, back.t_release + 0.05], 6.0); meet.nod(her, t, back.t_release + 0.45, 7.0)       # he: 'fine'; she: 'thanks', a beat after him
    return pose

@bench.register('scan', 'act')
def _(S):
    him, insp = S.figs['him'], S.figs['insp']; M = S.mark; _light(insp)
    sc = meet.Scan(insp, him, t0=1.0); S.dur = sc.t_end + 0.4; S.sc = sc
    b_him = meet.seated(him, M['seat'], 0.0, S.dur, leans=[sc], toward=M['insp'][:2], deg=22.0)
    class _L: t0 = sc.t_start; t_end = sc.t_back
    b_in = meet.standing(insp, M['insp'][:2], M['insp_face'], S.dur, 'calm', leans=[_L], toward=(M['seat'].x + 0.3, M['seat'].y), deg=9.0, turn=-14.0, shift=0.03, steps=[(sc.t_start - 0.2, 'l', (-0.17, -0.03))])
    eye_i = lambda t: human.eye_world(insp); eye_h = lambda t: human.eye_world(him)
    g_him = act.Gaze([(0.0, sc.phone_point), (0.45, eye_i), (sc.t_start + 0.3, sc.scanner_point), (sc.t_press + 0.35, eye_i), (sc.t_look + 0.9, sc.phone_point)])
    g_in = act.Gaze([(0.0, eye_h), (sc.t0 + 0.25, sc.phone_point), (sc.t_back + 0.25, sc.scanner_point), (sc.t_look, eye_h)], head=0.5)
    def pose(t):
        b_him.pose(him, t); act.lap(him, 'l', 1.0); b_in.pose(insp, t)
        sc.pose(t)
        g_him.pose(him, t); g_in.pose(insp, t)
    return pose

@bench.stage('approach')
def _(S):
    """the inspector walks 3 m up the aisle to a seated passenger who reads his phone, stops, turns to him and speaks;
    the passenger looks up and holds the phone up"""
    him = S.cast('him', 'pax_m', {'shirt': '#3f6ea8'}); insp = S.cast('insp', 'insp_b', inspector=True)
    human.add_phone(him, 'r'); human.add_scanner(insp, 'l')
    S.props['phone'] = [him['ph']]; S.props['scanner'] = [insp['scanner']]
    seat = S.seat((0.0, 0.0), face=0.0)
    S.mark = dict(seat=seat, start=Vector((3.75, -0.72, 0)), insp=Vector((0.80, -0.62, 0)))
    S.dur = 9.0; S.cam = bench.cam34([(-0.4, -0.3, 0), (0.2, 0.3, 1.4), (3.75, -0.72, 0), (3.75, -0.72, 1.85)], yaw=68, lens=40)

@bench.register('approach', 'act')
def _(S):
    him, insp = S.figs['him'], S.figs['insp']; M = S.mark; seat = M['seat']
    _light(insp)
    b_in = meet.walk_up(insp, M['start'], M['insp'], (seat.x + 0.1, seat.y), S.dur)
    t_up = b_in.t_say + 0.9                                           # he has been spoken to: the phone comes up
    class _L: t0 = t_up; t_end = S.dur + 1.0
    b_him = meet.seated(him, seat, 0.0, S.dur, leans=[_L], toward=M['insp'][:2], deg=14.0)
    S.walk = b_in
    import numpy as np                                                 # the camera stands at the side and pans with him: both fill 60-70 % of the height at the stop
    xs = act.smooth(np.maximum(0.3, act.smooth(b_in.pel[:, :1], 25.0) - 0.45), 20.0)
    def look(t): return (float(xs[min(len(xs) - 1, max(0, int(t * act.FPS))), 0]), -0.3, 0.92)
    S.cam = dict(loc=(1.3, 3.3, 1.3), look=look, lens=45)
    eye_i = lambda t: human.eye_world(insp); eye_h = lambda t: human.eye_world(him); ph = lambda t: him['ph'].matrix_world.translation.copy()
    g_him = act.Gaze([(0.0, ph), (b_in.t_say + 0.25, eye_i), (t_up + 0.2, ph), (t_up + 0.95, eye_i)])
    g_in = act.Gaze([(0.0, None), (b_in.t_stop - 1.3, eye_h), (t_up + 0.5, ph)])
    def pose(t):
        b_him.pose(him, t); act.lap(him, 'l', 1.0)
        b_in.pose(insp, t); meet.scanner_hang(insp, 'l')
        meet.phone_up(him, human.eye_world(insp) - Vector((0, 0, 0.35)), act.bell((t - t_up) / 0.85), 'r', t, out=0.40, tip=0.5)    # forearm forward, the glass to the inspector
        g_him.pose(him, t); g_in.pose(insp, t)
    return pose
