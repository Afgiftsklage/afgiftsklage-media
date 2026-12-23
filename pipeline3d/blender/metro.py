# pipeline3d/blender/metro.py: an underground metro set for Afgiftsklage Reels (Reel 7 first, then Reel 9).
# Generic on purpose: no Metro look (no white train, no yellow front, no M sign, no station names).
# A tiled platform hall, a graphite driverless train with a teal stripe and sliding doors, and a cut-open carriage.
# Use after kit.build_base(): from metro import *  (the street from build_base stays far away and unused).
from kit import *

SO = Vector((0, 400, 0))          # the station, far from the street
CAR_L, CAR_W, CAR_H = 12.0, 2.65, 3.0
DOORS_X = (-3.4, 3.4)             # door centres along each car (platform side is -y)
PLAT_Y = -1.55                    # platform edge (y, relative to SO); the train runs along y = 0

def metro_materials():
    M['tile'] = mat('tile', srgb('#2f5f63'), 0.25, emit=srgb('#2f5f63'), es=0.12)
    M['tile2'] = mat('tile2', srgb('#d6dad6'), 0.3, emit=srgb('#d6dad6'), es=0.08)
    M['plat'] = mat('plat', (0.07, 0.07, 0.075), 0.45)
    M['edge'] = mat('edge', (0.75, 0.75, 0.72), 0.4)
    M['trackbed'] = mat('trackbed', (0.03, 0.03, 0.035), 0.8)
    M['rail'] = mat('rail', (0.4, 0.42, 0.45), 0.3, 0.8)
    M['ceil'] = mat('ceil', (0.08, 0.09, 0.1), 0.6)
    M['ltube'] = mat('ltube', (1, 1, 1), 0.3, emit=(0.86, 0.95, 1.0), es=14)
    M['train'] = mat('train', srgb('#2b3038'), 0.32, 0.3)
    M['trainstripe'] = mat('trainstripe', srgb('#3fb6a8'), 0.4, emit=srgb('#3fb6a8'), es=0.6)
    M['twin'] = mat('twin', (0.01, 0.012, 0.015), 0.55, emit=(0.95, 0.62, 0.32), es=0.45)
    M['tdoor'] = mat('tdoor', srgb('#363c46'), 0.3, 0.3)
    M['tfloor'] = mat('tfloor', (0.12, 0.12, 0.13), 0.5)
    M['tseat'] = mat('tseat', srgb('#3b6f8f'), 0.6)
    M['tpole'] = mat('tpole', (0.75, 0.77, 0.8), 0.25, 0.8)

def build_station():
    """platform hall: floor, edge strip, sunken track bed with rails, tiled walls, ceiling with light tubes, pillars, benches"""
    metro_materials()
    st = empty('Station', SO)
    box('st_plat', (80, 7.0, 0.6), (0, PLAT_Y - 3.5, -0.3), M['plat'], st)
    box('st_edge', (80, 0.35, 0.02), (0, PLAT_Y - 0.2, 0.005), M['edge'], st)
    box('st_far', (80, 3.0, 0.6), (0, 3.2, -0.3), M['plat'], st)
    box('st_bed', (80, 3.4, 0.2), (0, 0, -1.2), M['trackbed'], st)
    for ry in (-0.72, 0.72): box('st_rail', (80, 0.08, 0.14), (0, ry, -1.04), M['rail'], st)
    box('st_wallB', (80, 0.3, 5.5), (0, PLAT_Y - 7.0, 2.4), M['tile'], st)
    box('st_wallB2', (80, 0.32, 1.1), (0, PLAT_Y - 6.98, 0.55), M['tile2'], st)
    box('st_wallF', (80, 0.3, 6.5), (0, 4.8, 2.0), M['tile'], st)
    box('st_wallF2', (80, 0.32, 0.9), (0, 4.78, 2.6), M['tile2'], st)
    box('st_ceil', (80, 13, 0.3), (0, -1.5, 4.8), M['ceil'], st)
    for x in range(-36, 37, 6):
        box('st_tube', (3.6, 0.12, 0.06), (x, PLAT_Y - 2.4, 4.6), M['ltube'], st)
        box('st_tube2', (3.6, 0.12, 0.06), (x, 2.6, 4.6), M['ltube'], st)
    for x in (-20, -10, 0, 10, 20):
        box('st_pillar', (0.6, 0.6, 4.8), (x, PLAT_Y - 4.6, 2.4), M['tile2'], st, bevel=0.06)
        box('st_bench', (1.8, 0.5, 0.45), (x + 2.2, PLAT_Y - 6.3, 0.23), M['metal'], st, bevel=0.04)
    for x in range(-30, 31, 10):
        light('st_l', 'AREA', (x, PLAT_Y - 2.4, 4.5), 260, (0.86, 0.95, 1.0), st, size=4, size_y=1.2, shape='RECTANGLE', shadow=True)
        light('st_lf', 'AREA', (x, 2.6, 4.5), 110, (0.86, 0.95, 1.0), st, size=4, size_y=1.0, shape='RECTANGLE', shadow=False)
    if K.get('stationx', 0) >= 1:   # stations.py: the better metro hall (opt-in, STATIONS.md)
        import stations; stations.upgrade_station(st)
    return st

METROX_SKIP = ('RTrain',)         # metrox=1: names that stay the kit train (lkit.set_rail builds the regional train with build_train)
def build_train(name, cars=2):
    """a generic driverless train of `cars` cars; returns dict with root and per-door leaf pairs. x = 0 puts car 1's centre at the station's x = 0"""
    if K.get('metrox', 0) >= 1 and name not in METROX_SKIP and not ('train' in M and M['train'].name.startswith('rtrain')):   # the better metro train (metrotrain.py), off by default; never the regional recolour of rail.py
        import metrotrain; return metrotrain.build_train(name, cars)
    T = {}
    root = empty(name, SO); T['root'] = root; T['doors'] = []
    for c in range(cars):
        cx = -c * (CAR_L + 0.4)
        box('tr_body', (CAR_L, CAR_W, CAR_H), (cx, 0, 1.55), M['train'], root, bevel=0.22)
        box('tr_skirt', (CAR_L - 0.4, CAR_W - 0.1, 0.5), (cx, 0, -0.15), M['dark'], root, bevel=0.05)
        for sy in (-1, 1):
            box('tr_win', (CAR_L - 0.8, 0.04, 0.9), (cx, sy * (CAR_W / 2 + 0.005), 2.05), M['twin'], root)
            box('tr_stripe', (CAR_L - 0.2, 0.04, 0.12), (cx, sy * (CAR_W / 2 + 0.01), 1.35), M['trainstripe'], root)
        for dx in DOORS_X:
            x = cx + dx
            box('tr_dgap', (1.36, 0.05, 2.1), (x, -(CAR_W / 2 + 0.006), 1.1), M['twin'], root)
            l = box('tr_dl', (0.66, 0.06, 2.06), (x - 0.33, -(CAR_W / 2 + 0.03), 1.1), M['tdoor'], root)
            r = box('tr_dr', (0.66, 0.06, 2.06), (x + 0.33, -(CAR_W / 2 + 0.03), 1.1), M['tdoor'], root)
            for lf in (l, r): box('tr_dwin', (0.42, 0.02, 0.9), (0, -0.03, 0.35), M['twin'], lf)
            T['doors'].append((l, r, x))
        light('tr_in', 'AREA', (cx, 0, 2.7), 220, (1.0, 0.9, 0.75), root, size=CAR_L - 1, size_y=1.6, shape='RECTANGLE', shadow=False)
    # front end of car 1: rounded nose in the train's own colour, a dark window, two small lamps (no yellow front)
    box('tr_nose', (0.5, CAR_W - 0.1, CAR_H - 0.3), (CAR_L / 2 + 0.15, 0, 1.5), M['train'], root, bevel=0.2)
    box('tr_nosewin', (0.06, CAR_W - 0.6, 1.0), (CAR_L / 2 + 0.41, 0, 2.05), M['twin'], root)
    for sy in (-0.85, 0.85): sph('tr_lamp', 0.1, (CAR_L / 2 + 0.42, sy, 0.75), M['head'], root, scale=(0.4, 1, 1))
    return T

def pose_train(T, x, door=0.0):
    T['root'].location = SO + Vector((x, 0, 0))
    for (l, r, cx) in T['doors']:
        l.location.x = cx - 0.33 - door * 0.62; r.location.x = cx + 0.33 + door * 0.62

def build_carriage(IO):
    """a cut-open carriage far away at IO: floor, side seats along the walls, poles, a near wall cut low"""
    if K.get('metrox', 0) >= 1:      # the better carriage (metrotrain.py), off by default
        import metrotrain; return metrotrain.build_carriage(IO)
    C = {}
    root = empty('Carriage', IO); C['root'] = root
    sh = empty('CarShake', (0, 0, 0), root); C['shake'] = sh
    box('ca_floor', (10.0, 2.5, 0.2), (0, 0, 0.35), M['tfloor'], sh, bevel=0.04)
    box('ca_skirt', (10.05, 2.55, 0.5), (0, 0, 0.05), M['train'], sh, bevel=0.06)
    box('ca_wallF', (10.0, 0.1, 1.8), (0, 1.22, 1.35), M['train'], sh, bevel=0.03)
    box('ca_winF', (9.2, 0.03, 0.85), (0, 1.16, 1.75), M['twin'], sh)
    box('ca_wallN', (10.0, 0.1, 0.4), (0, -1.22, 0.62), M['train'], sh, bevel=0.03)
    box('ca_endA', (0.1, 2.5, 1.9), (5.0, 0, 1.3), M['train'], sh, bevel=0.03)
    box('ca_endB', (0.1, 2.5, 1.9), (-5.0, 0, 1.3), M['train'], sh, bevel=0.03)
    seat = box('ca_seat', (2.2, 0.5, 0.42), (0, 0, -60), M['tseat'], None, bevel=0.05)
    back = box('ca_back', (2.2, 0.12, 0.6), (0, 0, -60), M['tseat'], None, bevel=0.04)
    for sx in (-3.6, -1.2, 1.2, 3.6):
        dup(seat, (sx, 0.85, 0.66), sh); dup(back, (sx, 1.08, 0.98), sh)
    for px in (-2.4, 0.0, 2.4): cyl('ca_pole', 0.035, 2.3, (px, 0.0, 1.6), M['tpole'], sh)
    box('ca_rail', (9.0, 0.04, 0.04), (0, 0.4, 2.65), M['tpole'], sh)
    light('ca_key', 'AREA', (0, -0.2, 4.0), 480, (1.0, 0.92, 0.8), root, size=8, size_y=2.2, shape='RECTANGLE')
    aim(light('ca_fill', 'AREA', (3, -6, 3), 140, (0.6, 0.8, 1.0), root, size=5, shadow=False), (0, 0, 1))
    box('ca_tunnel', (80, 16, 0.2), (0, 0, -0.62), M['trackbed'], root)
    C['tdash'] = [box('ca_tl%d' % i, (0.8, 0.1, 0.06), (0, 2.6, 1.6), M['ltube'], root) for i in range(8)]   # tunnel lights rushing past
    return C
