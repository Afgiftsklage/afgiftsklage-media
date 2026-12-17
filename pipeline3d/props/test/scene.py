# pipeline3d/props/test/scene.py: test stills of the real-looking machines (props.py) at the template bus stop, day photo.
#   t=0.5 wide: check-in pair + ticket machine on the pavement, a woman taps her card     t=1.5 close: the tap, green
#   t=2.5 the ticket machine, a man buying                                               t=3.5 close: screen + terminal
#   t=4.5 the bus reader on its grab pole                                                t=5.5 wall reader + touch stand
#   t=6.5 the bus inspector's scanner in hand (needs the human figures: humans=1)        t=7.5 product line-up
#   AFK_ASSETS=/tmp/ph/dl AFK_HUMANS=/tmp/hum/humans.blend HUMANS_CODE=<dir with human.py> \
#     ~/bpyenv/bin/python -I scene.py -- still 50 64 0.5 1.5 2.5 pworld=2
import os, sys, math, bpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender')); sys.path.insert(0, os.path.join(HERE, '..'))
if os.environ.get('HUMANS_CODE'): sys.path.insert(0, os.environ['HUMANS_CODE'])
import kit
from kit import *
import props
kit.configure(dur=8.0, workdir=HERE)
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1, humans=1).items(): kit.K.setdefault(k_, v_)
HUM = int(kit.K['humans'])
SHOTS = [('s%02d' % (i + 1), float(i), float(i + 1)) for i in range(8)]
G = 0.15                                   # pavement top
ST_IN = Vector((1.2, -5.2, G)); ST_OUT = Vector((1.75, -5.2, G))
TM = Vector((-1.0, -4.6, G)); PR = Vector((4.6, -6.6, G)); WR = Vector((6.4, -5.6, G)); TS = Vector((5.6, -4.4, G))
HER = ST_IN + Vector((0.0, -0.62, 0)); MAN = TM + Vector((0.0, -0.75, 0)); INSP = Vector((7.6, -6.4, G))
LINE = Vector((10.5, -5.4, G))             # product line-up

def build_scene(mblur=True):
    build_base(mblur)
    S['bus'] = build_bus('Bus')
    S['in'] = props.stander(ST_IN, -math.pi / 2, 'in')
    S['out'] = props.stander(ST_OUT, -math.pi / 2, 'out')
    S['tm'] = props.ticket_machine(TM, -math.pi / 2)
    S['pr'] = props.pole_reader(PR, -math.pi / 2, z=1.30)
    # a plain wall for the wall reader (a station hall's tiled wall stands in)
    box('wallblk', (1.4, 0.2, 2.6), (WR.x, WR.y + 0.1, G + 1.3), M['metal'])
    S['wr'] = props.wall_reader(WR, -math.pi / 2)
    S['ts'] = props.stander(TS, -math.pi / 2, 'both', style='touch')
    # line-up: classic stander, touch stand, bus reader, wall reader, scanner on a plinth
    S['l1'] = props.stander(LINE + Vector((-1.2, 0, 0)), -math.pi / 2 + 0.35, 'in', name='lu_st')
    S['l2'] = props.stander(LINE + Vector((-0.55, 0, 0)), -math.pi / 2 + 0.35, 'both', style='touch', name='lu_ts')
    S['l3'] = props.pole_reader(LINE + Vector((0.1, 0, 0)), -math.pi / 2 + 0.35, z=1.15, pole_h=1.6, name='lu_pr')
    S['l4'] = props.scanner('lu_sc')
    S['l4']['root'].location = LINE + Vector((0.75, -0.1, 1.02)); S['l4']['root'].rotation_euler = (math.radians(55), 0, math.radians(-15))
    box('lu_plinth', (0.32, 0.32, 1.0), tuple(LINE + Vector((0.75, 0.05, 0.5))), M['metal'])
    if HUM:
        import human
        S['her'] = human.build('her', 'pax_f', 'real', tints={'sweater': '#f6c419', 'pants': '#283040', 'boots': '#2a2420'})
        S['man'] = human.build('man', 'pax_m', 'real')
        S['insp'] = human.build('insp', 'insp_b', 'real'); human.dress_inspector(S['insp'], 'bus')
        for k in ('her', 'man', 'insp'): human.tune_poles(S[k])
        human.add_card(S['her'], color='#f4f2ec')
        human.add_scanner(S['insp']); props.upgrade_scanner(S['insp'])
    if kit.K['look'] >= 1:
        import look; look.hero_light(ST_IN + Vector((0.2, 0, 0)))

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    pose_bus(S['bus'], 0.0, 0.0, door=1.0)
    k_tap = 1.0 if 1.0 <= t < 2.0 else 0.0
    props.state(S['in'], 'in' if k_tap else 'idle', k_tap)
    props.state(S['out'], 'idle')
    props.screen(S['tm'], 'machine_pay' if 3.0 <= t < 4.0 else 'machine_home'); props.ticket_out(S['tm'], 0.7 if 3.0 <= t < 4.0 else 0.0)
    props.state(S['pr'], 'in' if 4.0 <= t < 5.0 else 'idle', 1.0)
    props.state(S['wr'], 'out' if 5.0 <= t < 6.0 else 'idle', 1.0)
    props.screen(S['l4'], 'ok' if t >= 7.0 else 'idle')
    if HUM:
        import human
        human.pose(S['her'], HER, math.pi / 2, t, 0.0, arms='keep_r')
        if k_tap: human.tap_card(S['her'], props.tap(S['in']), 1.0)
        else: human.hold_card(S['her'], 0.8, 0.0)
        human.look(S['her'], math.radians(28), 0)
        human.pose(S['man'], MAN, math.pi / 2, t, 0.0, arms='still'); human.look(S['man'], math.radians(12), 0)
        human.pose(S['insp'], INSP, math.radians(100), t, 0.0, arms='keep_r', bend=0.08)
        human.hold_scanner(S['insp'], 1.0, target=INSP + Vector((0.2, 0.6, 1.0))); human.look(S['insp'], math.radians(35), 0)
    s = int(t)
    if s == 0:
        aim_camera(S['cam'], (3.2, -9.6, 1.55), (0.6, -5.0, 1.05), 32, 4.0, ST_IN + Vector((0, 0, 1.1)), t, shake=0)
    elif s == 1:
        f = props.tap(S['in'])
        aim_camera(S['cam'], f + Vector((0.55, -0.75, 0.25)), f + Vector((0, 0, -0.03)), 50, 2.8, f, t, shake=0)
    elif s == 2:
        aim_camera(S['cam'], TM + Vector((1.6, -2.9, 1.5)), TM + Vector((0, 0, 1.05)), 38, 3.5, TM + Vector((0, -0.3, 1.2)), t, shake=0)
    elif s == 3:
        f = TM + Vector((0.05, -0.33, 1.1))
        aim_camera(S['cam'], f + Vector((0.55, -0.8, 0.25)), f, 45, 3.2, f, t, shake=0)
    elif s == 4:
        f = PR + Vector((0, -0.05, 1.32))
        aim_camera(S['cam'], f + Vector((0.45, -0.75, 0.15)), f, 50, 2.8, f, t, shake=0)
    elif s == 5:
        f = WR + Vector((0, -0.08, 1.25))
        aim_camera(S['cam'], f + Vector((-0.45, -0.8, 0.1)), f, 50, 2.8, f, t, shake=0)
    elif s == 6:
        bpy.context.view_layer.update()
        f = S['insp']['props_scanner']['root'].matrix_world.translation.copy() if HUM else INSP + Vector((0.1, 0.3, 1.15))
        aim_camera(S['cam'], INSP + Vector((-0.32, -0.12, 1.78)), f, 50, 2.8, f, t, shake=0)
    else:
        f = LINE + Vector((-0.2, 0, 0.9))
        aim_camera(S['cam'], f + Vector((0.25, -3.4, 0.3)), f, 24, 5.6, f, t, shake=0)

run(build_scene, pose, SHOTS, None)
