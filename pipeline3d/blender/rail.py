# pipeline3d/blender/rail.py: an open-air local-train set for Afgiftsklage Reels (Reel 8 first).
# Generic on purpose: no operator look (no real livery, logo, station name or sign). A small country halt in daylight:
# a low platform with a white edge line, a simple shelter, lamp posts and a fence; fields and trees along a single
# diesel line (no overhead wires); a two-car train in dark green with a cream window band; a cut-open carriage with
# open windows and the countryside rushing past.
# Use after kit.build_base() and daylight(): from rail import *   (re-uses metro.build_train with its own colours)
from kit import *
import metro
from metro import CAR_L, CAR_W, CAR_H, DOORS_X, PLAT_Y, build_train, pose_train

RO = Vector((0, 600, 0))           # the halt, far from the street and the metro
metro.SO = RO                      # build_train/pose_train place the train at metro.SO

def rail_materials():
    metro.metro_materials()        # fills the M keys build_train uses, then we recolour them for daylight
    M['train'] = mat('rtrain', srgb('#2f5b45'), 0.38, 0.15)
    M['trainstripe'] = mat('rband', srgb('#efe6cf'), 0.45)
    M['twin'] = mat('rtwin', (0.02, 0.03, 0.04), 0.08, emit=(0.55, 0.65, 0.75), es=0.12)
    M['tdoor'] = mat('rtdoor', srgb('#e8dcc0'), 0.4)
    M['tfloor'] = mat('rtfloor', (0.16, 0.16, 0.17), 0.6)
    M['tseat'] = mat('rtseat', srgb('#7a4a3a'), 0.7)
    M['tpole'] = mat('rtpole', (0.8, 0.8, 0.82), 0.25, 0.8)
    M['inwallR'] = mat('rinwall', srgb('#e4e0d6'), 0.6)
    M['grass'] = mat('grass', srgb('#5d8a3e'), 0.9)
    M['field'] = mat('field', srgb('#a89a5a'), 0.95)
    M['ballast'] = mat('ballast', (0.16, 0.15, 0.14), 0.95)
    M['sleeper'] = mat('sleeper', (0.12, 0.09, 0.07), 0.9)
    M['rplat'] = mat('rplat', (0.42, 0.42, 0.41), 0.85)
    M['redge'] = mat('redge', (0.92, 0.92, 0.9), 0.5)
    M['leaf'] = mat('leaf', srgb('#3f6b33'), 0.85)
    M['leaf2'] = mat('leaf2', srgb('#2f5530'), 0.85)
    M['bark'] = mat('bark', (0.12, 0.08, 0.05), 0.9)
    M['fence'] = mat('fence', (0.3, 0.32, 0.34), 0.5, 0.6)
    M['shroof'] = mat('shroof', (0.2, 0.22, 0.24), 0.5, 0.4)
    M['sglassD'] = mat('sglassD', (0.6, 0.7, 0.8), 0.05, alpha=0.18)

def tree(name, loc, parent=None, h=None, kind=None):
    h = h or random.uniform(4.5, 8.0); kind = kind or random.choice(('round', 'round', 'fir'))
    root = empty(name, loc, parent)
    cyl('tr_trunk', 0.16, h * 0.45, (0, 0, h * 0.22), M['bark'], root, verts=10)
    if kind == 'fir':
        cyl('tr_fir', h * 0.22, h * 0.8, (0, 0, h * 0.58), M['leaf2'], root, r2=0.0, verts=12)
    else:
        for k in range(3):
            sph('tr_crown', h * random.uniform(0.18, 0.24), (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), h * (0.62 + 0.1 * k)), random.choice((M['leaf'], M['leaf2'])), root)
    return root

def build_halt():
    """the country halt: ground, track, platform, shelter, lamps, fence, trees and fields"""
    rail_materials()
    st = empty('Halt', RO)
    box('h_grass', (400, 300, 0.2), (0, 0, -1.25), M['grass'], st)
    for (x, y, w, d) in ((-60, 60, 90, 70), (55, 75, 80, 60), (-40, -90, 120, 70), (70, -80, 70, 60)):
        box('h_field', (w, d, 0.1), (x, y, -1.12), M['field'], st)
    box('h_ballast', (400, 3.6, 0.3), (0, 0, -1.1), M['ballast'], st)
    sl = box('h_sleeper', (0.25, 2.6, 0.1), (0, 0, -0.93), M['sleeper'], None)
    for i in range(-160, 161): dup(sl, (i * 0.9, 0, -0.93), st)
    sl.location = (0, 0, -300)
    for ry in (-0.72, 0.72): box('h_rail', (400, 0.08, 0.14), (0, ry, -0.84), M['rail'], st)
    # platform on the -y side
    box('h_plat', (60, 5.0, 1.0), (0, PLAT_Y - 2.5, -0.5), M['rplat'], st)
    box('h_edge', (60, 0.3, 0.02), (0, PLAT_Y - 0.25, 0.005), M['redge'], st)
    for sx in (-30, 30): box('h_ramp', (6, 5.0, 0.2), (sx + (3 if sx > 0 else -3), PLAT_Y - 2.5, -0.6), M['rplat'], st, rot=(0, math.radians(9 if sx > 0 else -9), 0))
    # shelter
    sx, sy = -6.5, PLAT_Y - 3.9
    box('h_shroof', (4.2, 1.9, 0.12), (sx, sy, 2.55), M['shroof'], st, bevel=0.03)
    for dx in (-2.0, 2.0): cyl('h_shpost', 0.06, 2.5, (sx + dx, sy - 0.8, 1.25), M['fence'], st)
    box('h_shback', (4.0, 0.05, 2.1), (sx, sy - 0.85, 1.2), M['sglassD'], st)
    box('h_bench', (2.4, 0.45, 0.1), (sx, sy - 0.45, 0.55), M['metal'], st, bevel=0.03)
    # lamp posts and a fence along the back of the platform
    for x in (-24, -12, 0, 12, 24):
        cyl('h_lpost', 0.06, 4.2, (x, PLAT_Y - 4.6, 2.1), M['fence'], st)
        box('h_lhead', (0.6, 0.25, 0.12), (x + 0.25, PLAT_Y - 4.5, 4.2), M['fence'], st, bevel=0.03)
    box('h_fence', (60, 0.05, 1.0), (0, PLAT_Y - 4.95, 0.5), M['fence'], st)
    for x in range(-30, 31, 3): cyl('h_fpost', 0.04, 1.1, (x, PLAT_Y - 4.95, 0.55), M['fence'], st)
    # a hedge and trees behind the fence, scattered trees across the line and along the fields
    box('h_hedge', (60, 1.2, 1.4), (0, PLAT_Y - 6.0, 0.6), M['leaf2'], st, bevel=0.3)
    for i in range(24):
        x = -110 + i * 9.5 + random.uniform(-2, 2)
        tree('h_tree', (x, random.choice((-1, 1)) * random.uniform(7.5, 16) + (0 if abs(x) > 34 else 4), -1.1), st)
    for i in range(16):
        tree('h_treeF', (random.uniform(-150, 150), random.uniform(25, 90), -1.1), st, h=random.uniform(6, 10))
    if K.get('haltx', 0) >= 1:      # stations.py: the better open-air platform (opt-in, STATIONS.md)
        import stations; stations.upgrade_halt(st)
    return st

def build_rail_carriage(IO):
    """a cut-open regional carriage far away at IO: floor, seats in bays of four facing each other, open windows
    on the far side (no glass), the countryside rushing past outside (poles and trees on a loop)"""
    C = {}
    root = empty('RCarriage', IO); C['root'] = root
    sh = empty('RCarShake', (0, 0, 0), root); C['shake'] = sh
    box('rc_floor', (11.0, 2.6, 0.2), (0, 0, 0.35), M['tfloor'], sh, bevel=0.04)
    box('rc_skirt', (11.05, 2.65, 0.5), (0, 0, 0.05), M['train'], sh, bevel=0.06)
    # far wall: below the windows, a strip above, pillars between window openings
    box('rc_wallFlo', (11.0, 0.1, 0.75), (0, 1.27, 0.82), M['inwallR'], sh, bevel=0.02)
    box('rc_wallFhi', (11.0, 0.1, 0.45), (0, 1.27, 2.32), M['inwallR'], sh, bevel=0.02)
    box('rc_outFlo', (11.0, 0.04, 0.75), (0, 1.33, 0.82), M['train'], sh)
    for px in (-5.45, -3.3, -1.1, 1.1, 3.3, 5.45): box('rc_pillar', (0.3, 0.12, 0.85), (px, 1.27, 1.65), M['inwallR'], sh)
    box('rc_wallN', (11.0, 0.1, 0.4), (0, -1.27, 0.62), M['train'], sh, bevel=0.03)
    box('rc_endA', (0.1, 2.6, 2.1), (5.5, 0, 1.45), M['inwallR'], sh, bevel=0.03)
    box('rc_endB', (0.1, 2.6, 2.1), (-5.5, 0, 1.45), M['inwallR'], sh, bevel=0.03)
    box('rc_ceilF', (11.0, 0.9, 0.08), (0, 0.9, 2.55), M['inwallR'], sh)
    seat = box('rc_seat', (0.5, 0.95, 0.42), (0, 0, -60), M['tseat'], None, bevel=0.05)
    back = box('rc_back', (0.12, 0.95, 0.7), (0, 0, -60), M['tseat'], None, bevel=0.04)
    for bx in (-3.3, 1.1):          # two bays of four on the far side
        for side in (-1, 1):
            dup(seat, (bx + side * 0.75, 0.72, 0.66), sh); dup(back, (bx + side * 1.02, 0.72, 1.05), sh)
    for px in (-1.1, 3.3): cyl('rc_pole', 0.035, 2.2, (px, -0.1, 1.55), M['tpole'], sh)
    box('rc_rail', (10.0, 0.04, 0.04), (0, 0.2, 2.45), M['tpole'], sh)
    light('rc_key', 'AREA', (0, -0.3, 4.0), 260, (1.0, 0.96, 0.9), root, size=9, size_y=2.4, shape='RECTANGLE')
    aim(light('rc_fill', 'AREA', (3, -6, 3), 90, (0.8, 0.9, 1.0), root, size=5, shadow=False), (0, 0, 1))
    # outside, not shaking: ground, a line of poles and trees that loop past
    box('rc_ground', (120, 60, 0.2), (0, 30, -0.7), M['grass'], root)
    box('rc_fieldO', (120, 30, 0.1), (0, 32, -0.58), M['field'], root)
    C['poles'] = [cyl('rc_tp%d' % i, 0.06, 3.2, (0, 3.2, 0.9), M['fence'], root, verts=8) for i in range(6)]
    C['trees'] = [tree('rc_tree%d' % i, (0, random.uniform(6, 14), -0.6), root, h=random.uniform(5, 8)) for i in range(10)]
    C['tree_off'] = [random.uniform(0, 1) for _ in C['trees']]
    return C

def pose_rail_carriage(C, t, speed=14.0):
    C['shake'].location = (0, 0, 0.004 * math.sin(t * 7.0) + 0.002 * math.sin(t * 11.3 + 1)); C['shake'].rotation_euler = (0.003 * math.sin(t * 2.2), 0, 0)   # soft sway, no 4-7 Hz buzz
    for i, p in enumerate(C['poles']): p.location.x = 30 - ((t * speed + i * 10) % 60)
    for i, tr in enumerate(C['trees']): tr.location.x = 40 - ((t * speed * 0.7 + C['tree_off'][i] * 80) % 80)
