"""test/bench_hands.py: variant 'act' of the hand shots (hands.py): take_card, phone_tap, tap_reader and the new stage
'ticket' (a slip taken out of a ticket machine's tray) and 'phone_read' (reading the phone in the hand, thumb scrolls)."""
import math, sys, os
import bench, human, act, hands
from mathutils import Vector, Matrix
R = math.radians

@bench.register('take_card', 'act')
def _(S):
    her, insp = S.figs['her'], S.figs['insp']; M = S.mark
    b = hands.Actor(insp, hands.body(hands.stand(insp, M['insp'][:2], R(180), '113_21_stand', 3.6, 10.0), insp, 2.3, 0.7, 2.0, 0.9, lean=5.0))
    b.body_only(0.0); eye_i = tuple(human.eye_world(insp))
    a = hands.card_from_pocket(her, M['her'][:2], 0.0, show_to=eye_i, t0=0.55)
    a.body_only(0.0); eye_h = tuple(human.eye_world(her))
    b.gaze = act.Gaze([(0.0, eye_h), (a.marks['reach'] + 0.35, hands.at(her['card'])), (a.marks['grab'] + 0.5, hands.at(her['card'])),
                       (a.marks['shown'] + 1.5, eye_h)], head=0.6)
    S.dur = min(6.0, a.seconds, b.seconds); S.act = a
    def pose(t):
        a.pose(t); b.pose(t)
    return pose

@bench.register('phone_tap', 'act')
def _(S):
    him = S.figs['him']; M = S.mark
    a = hands.phone_check(him, M['him'][:2], 0.0, t0=0.4, taps=(4.3, 4.78), away=5.7)
    S.dur = min(8.4, a.seconds); S.act = a; S.mark['taps'] = (4.3, 4.78)
    return a.pose

@bench.stage('ticket')
def _(S):
    """she stands at a ticket machine; a paper ticket lies in its tray at 0.80 m, half over the lip. She reaches down,
    takes it with a pinch, brings it up and looks at it"""
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    human.add_card(her, 'r', size=(0.085, 0.054, 0.0006), color='#f7e39a', grip='edge'); S.props['card'] = [her['card']]
    bench.box('machine', (0.30, 0.56, 1.70), (0.62, -0.02, 0.85), '#2f4f8f'); bench.box('machine_screen', (0.01, 0.30, 0.22), (0.467, -0.02, 1.32), '#1d2733')
    bench.box('machine_slot', (0.02, 0.13, 0.012), (0.462, -0.13, 0.86), '#11151b')
    bench.box('machine_tray', (0.12, 0.16, 0.02), (0.41, -0.13, 0.79), '#3a3f47')
    tray = Matrix.Translation((0.352, -0.13, 0.8004)) @ Matrix(((0, 1, 0), (-1, 0, 0), (0, 0, 1))).to_4x4()      # long side across, 2.5 cm over the lip
    S.mark = dict(her=Vector((0, 0, 0)), tray=tray)
    S.dur = 6.0; S.cam = bench.cam34(bench._stand_pts((0, 0)) + [(0.78, 0.3, 1.7), (0.78, -0.3, 0)], yaw=-62, lens=50)

@bench.register('ticket', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    a = hands.take_ticket(her, M['her'][:2], 0.0, ticket=M['tray'], t0=0.5)
    S.dur = min(6.0, a.seconds); S.act = a
    return a.pose

@bench.register('ticket', 'old')
def _(S):
    """what a video thread could do before: the slip is in the hand from the first frame; an eased hold_card raise"""
    her = S.figs['her']; M = S.mark
    def pose(t):
        human.pose(her, M['her'], 0.0, t, arms='keep_r')
        human.hold_card(her, bench.eio(bench.rm(t, 1.2, 1.9)), aim=0.0); human.look(her, 0.35 * bench.eio(bench.rm(t, 0.9, 1.5)), 0.0)
    return pose

@bench.register('tap_reader', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    a = hands.tap_reader(her, M['reader'], stop=(M['stop'].x + 0.06, M['stop'].y - 0.05), face=0.0)
    S.dur = min(6.3, a.seconds); S.act = a; print('tap_reader marks', a.marks)
    return a.pose

@bench.stage('phone_read')
def _(S):
    """he stands and reads the phone in his hand: small thumb scrolls at an uneven rhythm, one glance up"""
    S.cast('him', 'pax_m', {'shirt': '#3f6ea8'}); human.add_phone(S.figs['him'], 'r'); S.props['phone'] = [S.figs['him']['ph']]
    S.mark = dict(him=Vector((0, 0, 0)))
    S.dur = 8.0; S.alive = 1.0; S.cam = bench.cam34(bench._stand_pts((0, 0)), yaw=-35, lens=50)

@bench.register('phone_read', 'act')
def _(S):
    him = S.figs['him']; M = S.mark
    a = hands.phone_read(him, M['him'][:2], 0.0, seconds=8.0, glances=(5.4,))
    S.dur = min(8.0, a.seconds); S.act = a; print('phone_read marks', a.marks)
    return a.pose
