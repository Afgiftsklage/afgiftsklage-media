# pipeline3d/humans/test/scene.py: one bus-stop still to compare figures (Mads 10 Dec 2026: "make the chess pieces more human").
#   insp=0 bus/metro inspector (black jacket, ID card, body camera) | insp=1 train inspector (navy suit, cap)
#   figs=0 the vinyl pawns we use now | figs=1 real people (MakeHuman, CC0) | figs=2 the same people, vinyl finish (one smooth colour per surface)
#   AFK_ASSETS=/tmp/ph/dl AFK_HUMANS=/tmp/hum/humans.blend ~/bpyenv/bin/python scene.py -- still 50 64 2.0 figs=1 pworld=2
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender')); sys.path.insert(0, os.path.join(HERE, '..'))
import kit
from kit import *
kit.configure(dur=8.0, workdir=HERE)
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1, figs=1, insp=0).items(): kit.K.setdefault(k_, v_)
SHOTS = [('s01', 0.0, 2.0), ('s02', 2.0, 4.0), ('s03', 4.0, 6.0), ('s04', 6.0, 8.0)]   # s03: a 2 s walk clip, s04: the inspector
FIG = int(kit.K['figs'])
HER = Vector((2.25, -4.75, 0.15)); OLD = Vector((3.75, -4.15, 0.15)); INSP = Vector((2.85, -2.95, 0.15))
WALK0 = Vector((0.2, -5.6, 0.15))

def cap(P):
    """the inspector's peaked cap (kit colours), on the head bone"""
    import human
    h = P['head']; m_cap, m_band, m_dark = M['cap'], M['band'], M['dark']
    # head bone frame: y up the head, z forward; the crown sits on top of the hair
    c = cyl('hcap_crown', 0.112, 0.07, (0, 0.205, 0.01), m_cap, h, rot=(math.radians(-90), 0, 0), verts=32)
    cyl('hcap_band', 0.115, 0.03, (0, 0.18, 0.01), m_band, h, rot=(math.radians(-90), 0, 0), verts=32)
    t = cyl('hcap_top', 0.135, 0.025, (0, 0.245, 0.0), m_cap, h, rot=(math.radians(-100), 0, 0), verts=32)
    v = cyl('hcap_visor', 0.085, 0.012, (0, 0.172, 0.105), m_dark, h, rot=(math.radians(-75), 0, 0), verts=32); v.scale = (1.15, 0.95, 1)
    box('hcap_badge', (0.03, 0.03, 0.006), (0, 0.205, 0.114), M['scarf'], h)

def build_scene(mblur=True):
    build_base(mblur)
    S['bus'] = build_bus('Bus')
    if FIG == 0:
        S['her'] = build_pawn('her', M['you'], scarf=True, phone=True)
        S['old'] = build_pawn('old', M['pB'], h=0.92)
        S['man'] = build_pawn('man', M['pC'])
        S['insp'] = build_pawn('insp', M['uni']); dress_inspector(S['insp'])
    else:
        import human
        st = 'real' if FIG == 1 else 'vinyl'
        S['her'] = human.build('her', 'pax_f', st, tints={'sweater': '#f6c419', 'pants': '#283040', 'boots': '#2a2420'})
        S['old'] = human.build('old', 'old_f', st, tints={'suit': '#5d6b7e', 'flats': '#2b2b2e'})
        S['man'] = human.build('man', 'pax_m', st, tints={} if st == 'real' else {'suit': '#3b4a3f', 'shoes': '#3a2c22'})
        kind = ('bus', 'train', 'metro')[int(kit.K['insp'])]     # insp=0 bus, 1 train, 2 metro
        if kind == 'train':      # navy suit, light-blue shirt, tie, plain navy cap
            S['insp'] = human.build('insp', 'insp', st, tints={'suit': '#1d2a44', 'shoes': '#111114'})
        else:                             # bus / metro: black padded jacket, black trousers, ID card, body camera
            S['insp'] = human.build('insp', 'insp_b', st)
        human.dress_inspector(S['insp'], kind)
        for k in ('her', 'old', 'man', 'insp'): human.tune_poles(S[k])
        human.add_phone(S['her'])
    if kit.K['look'] >= 1:
        import look; look.hero_light(HER)

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    pose_bus(S['bus'], 0.0, 0.0, door=1.0)
    man_loc = WALK0 + Vector((1.25 * ((t - 3.0) if 4.0 <= t < 6.0 else (t % 2.0)), 0, 0))
    if FIG == 0:
        pose_pawn(S['her'], HER, math.radians(75), 0.012 * math.sin(t * 2.2)); pose_phone(S['her'], 'idle', t)
        pose_pawn(S['old'], OLD, math.radians(125), 0.01 * math.sin(t * 1.7))
        pose_pawn(S['man'], man_loc, 0.0, 0.04 * (0.5 - 0.5 * math.cos(2 * math.pi * t * 1.85)), 0.035)
        pose_pawn(S['insp'], INSP, math.radians(-100), 0.0)
    else:
        import human
        human.pose(S['her'], HER, math.radians(75), t, 0.0, arms='still'); human.hold_phone(S['her'], lift=0.45); human.look(S['her'], math.radians(30), math.radians(-8))
        human.pose(S['old'], OLD, math.radians(125), t, 0.0, arms='still'); human.look(S['old'], math.radians(-4), math.radians(-20))
        human.pose(S['man'], man_loc, 0.0, t, 1.0, speed=1.25, dist=man_loc.x - WALK0.x); human.look(S['man'], math.radians(5), 0)
        human.pose(S['insp'], INSP, math.radians(-100), t, 0.0, arms='still'); human.look(S['insp'], math.radians(8), math.radians(15))
    if t >= 6.0:  # the inspector in the door, chest up
        f = INSP + Vector((0, 0, 1.45))
        aim_camera(S['cam'], INSP + Vector((-0.75, -1.45, 1.42)), f + Vector((0, 0, -0.14)), 45, 2.2, f, t, shake=0.0)
    elif t >= 4.0:  # tracking beside the man as he walks past her
        mx = man_loc.x
        aim_camera(S['cam'], (mx + 0.6, -10.4, 1.15), (mx + 0.45, -5.6, 0.95), 35, 4.0, man_loc + Vector((0, 0, 1.0)), t, shake=0.0)
    elif t < 2.0:   # medium wide: the stop, the man walking past, the inspector in the door
        aim_camera(S['cam'], (5.0, -8.6, 1.5), (2.45, -4.3, 1.05), 30, 2.8, HER + Vector((0, 0, 1.3)), t, shake=0.0)
    else:         # close: her face and the phone
        f = HER + Vector((0, 0, 1.25))
        aim_camera(S['cam'], HER + Vector((0.55, 1.05, 1.5)), f + Vector((0.08, 0.05, -0.08)), 45, 2.0, f, t, shake=0.0)

run(build_scene, pose, SHOTS, None)
