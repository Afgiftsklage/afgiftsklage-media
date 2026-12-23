"""test/bench_hands.py: variant 'act' of the hand shots (hands.py): take_card, phone_tap, tap_reader and the new stage
'ticket' (a slip taken out of a ticket machine's tray) and 'phone_read' (reading the phone in the hand, thumb scrolls)."""
import math, sys, os
import bench, human, act, meet, hands
from mathutils import Vector, Matrix
R = math.radians

@bench.register('take_card', 'act')
def _(S):
    her, insp = S.figs['her'], S.figs['insp']; M = S.mark
    import bench_meet; bench_meet._light(insp)                         # his black sleeve would hide the hand that takes hold of the card
    b = hands.Actor(insp, None, perf=meet.standing(insp, M['insp'][:2], R(180), 1.0, 'calm')); b.body_only(0.0); eye_i = tuple(human.eye_world(insp))
    a = hands.card_from_pocket(her, M['her'][:2], 0.0, show_to=eye_i, t0=0.55)
    a.pose(a.marks['shown']); c = tuple(her['card'].matrix_world.translation); a.body_only(0.0); eye_h = tuple(human.eye_world(her))
    b = hands.answer_offer(insp, M['insp'][:2], R(180), c, hands.at(her['card']), eye_h, t0=a.marks['shown'] - 0.75, start=0.4)
    b.gaze.keys = sorted(b.gaze.keys + [(a.marks['reach'] + 0.45, lambda t: tuple(human._body_mw(her) @ Vector((0.25, -0.1, 0.95)))), (a.marks['grab'] - 0.25, eye_h)], key=lambda k: k[0])   # he notices what she is doing
    S.dur = min(7.2, a.seconds, b.seconds); S.act = a; S.act2 = b
    b.after.append(lambda t: meet.nod(insp, t, [0.08], 6.0, 0.6))      # 'your ticket, please'
    def pose(t):
        a.pose(t); b.pose(t)
    return pose

@bench.register('phone_tap', 'act')
def _(S):
    him = S.figs['him']; M = S.mark
    a = hands.phone_check(him, M['him'][:2], 0.0, t0=0.4, away=6.9, glance=5.0, seconds=9.9)
    S.dur = min(9.4, a.seconds); S.act = a; S.cam = bench.cam34([(-0.24, -0.2, 0.80), (0.46, 0.2, 1.86)], yaw=-98, lens=50, height=1.50)      # from his phone side: from the stage's own camera the phone hides the thumb that taps
    S.mark['taps'] = a.marks['taps']; print('phone_tap marks', a.marks)
    return a.pose

def ticket_machine(front=0.50, y=0.0, tray_y=-0.12, tray_z=0.875):
    """a ticket machine whose front stands at x = front (it faces -x) with an open tray bin under a dark recess: floor,
    two cheeks and a 4.5 cm lip. Returns the world matrix of a 7.5 x 10.5 cm slip that fell into it: one end on the
    floor of the bin, leaning on the lip, 4 cm of it over the lip towards the passenger."""
    f = front; B = bench.box
    B('machine', (0.30, 0.56, 1.70), (f + 0.15, y, 0.85), '#2f4f8f'); B('machine_screen', (0.01, 0.30, 0.22), (f - 0.003, y, 1.36), '#1d2733')
    B('machine_recess', (0.006, 0.172, 0.13), (f - 0.001, tray_y, tray_z + 0.065), '#0d1014')
    B('machine_tray', (0.10, 0.18, 0.015), (f - 0.05, tray_y, tray_z - 0.0075), '#3a3f47')
    B('machine_lip', (0.008, 0.18, 0.06), (f - 0.096, tray_y, tray_z + 0.015), '#4a505a')
    for s in (-1, 1): B('machine_cheek%d' % s, (0.10, 0.008, 0.075), (f - 0.05, tray_y + s * 0.094, tray_z + 0.0225), '#4a505a')
    c, n = math.cos(R(36)), math.sin(R(36)); far = Vector((f - 0.043, tray_y, tray_z + 0.007))
    yv = Vector((c, 0, -n)); M = Matrix((Vector((0, -1, 0)), yv, Vector((n, 0, c)))).transposed().to_4x4()
    M.translation = far - yv * 0.0525
    return M

@bench.stage('ticket')
def _(S):
    """she stands in front of a ticket machine; a paper slip lies in its tray bin (0.88 m), leaning on the lip. She looks
    down, reaches, pinches the end that sticks out, pulls it out towards her, brings it up and reads it"""
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    human.add_card(her, 'r', size=(0.075, 0.105, 0.0006), color='#fbf3c4', grip='edge'); S.props['card'] = [her['card']]
    S.mark = dict(her=Vector((0, 0, 0)), tray=ticket_machine())
    S.dur = 6.0; S.cam = bench.cam34([(-0.30, -0.3, 0.50), (0.25, 0.3, 1.72), (0.53, -0.28, 0.8)], yaw=-76, lens=50)

@bench.register('ticket', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    a = hands.take_ticket(her, M['her'][:2], 0.0, ticket=M['tray'], t0=0.5)
    S.dur = min(7.2, a.seconds); S.act = a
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
    a = hands.tap_reader(her, M['reader'], stop=(M['stop'].x + 0.06, M['stop'].y - 0.05), face=0.0, face_n=(math.cos(R(155)), math.sin(R(155)), 0.0))   # the stage's pole looks along 155 degrees
    S.dur = min(6.3, a.seconds); S.act = a; S.cam = bench.cam34(bench._stand_pts((-0.9, 0), (1.3, 0), (0.25, -0.45)), yaw=-138, lens=50)   # from behind her reader side: the pole hid the tap from the stage's own camera
    print('tap_reader marks', a.marks)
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
    a = hands.phone_read(him, M['him'][:2], 0.0, seconds=8.0, glances=(5.6,), other=2.75)
    S.dur = min(8.0, a.seconds); S.act = a; print('phone_read marks', a.marks)
    return a.pose
