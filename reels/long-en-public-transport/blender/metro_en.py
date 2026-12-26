"""The shared kit's better metro train (metrotrain.py) and hall (after stations.upgrade_station) in this film's station.

The film's station (lf.build_station) is a box train between flat walls. It shows for about 80 s, the opening and the
ending among them. upgrade() runs after it and swaps what is seen, not where things are: platform top z = 0, edge
y = 0, back wall y = 13.85, pillars, ceiling lights, the door at x = 0 and the 6 cm step stay, so walks, cameras and
the machine keep their places. EN_METRO=0 gives the old station back.

Two differences a shot must know:
  - the second door is at x = 6.8 (it was 4.6): a shot that uses it moves the train, pose_train(4.6 - 6.8, ...)
  - in the carriage the benches stand along both walls and the poles on the centre line (y -1.55) at x 3.4, 4.7;
    the way between the benches is y -0.9 .. -2.2 and free of poles from x -7.0 to 3.3
"""
import math, random, bpy
from mathutils import Vector
import lf
from kit import empty, eio, clamp

DEPTH, HALF, YC = 14.0, 40.0, -1.55        # platform depth, half the hall's length, the track's centre line
CAR0 = -9.0                                 # centre of the first of two cars: their doors sit at x -12.4, -5.6, 0, 6.8
PILLARS = [x + 2.2 for x in range(-26, 30, 9)]
T = {}

def _drop(names, root):
    """take the old parts out of the scene (every child of root whose name starts with one of names)"""
    for o in list(root.children_recursive):
        if o.name.startswith(names): bpy.data.objects.remove(o, do_unlink=True)

def train(root):
    import metrotrain
    slide = empty('train', (0, 0, 0), root)                                     # moves along the track; the kit's root hangs on it, turned round
    X = metrotrain.build_train('MetroEN', cars=2, origin=(CAR0, YC, 0.01), head_w=0.0, light_w=235.0)
    X['root'].parent = slide; X['root'].rotation_euler = (0, 0, math.pi)        # its platform side is -y, ours +y
    M = X['mats']                                                               # it drives towards +x: the kit's tail leads, so the lamps swap
    lamps = [o for c in X['cars'] for o in c.children if o.name.startswith('mtr_lamps')]
    for o, (a, b) in zip(lamps, ((M['head_off'], M['tail_on']), (M['head_on'], M['tail_off']))):
        for i, m in ((1, a), (2, b)): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m
    for c in X['cars']:                                                         # three poles less: they stood in front of her in the carriage shots (x 2.1) and in the middle of the ticket check (x -7.7, -9.0)
        for o in list(c.children):
            x = CAR0 - (c.location.x + (-1 if c.rotation_euler.z else 1) * o.location.x)
            if o.name.startswith('mtr_pole') and min(abs(x - 2.1), abs(x + 7.7), abs(x + 9.0)) < 0.01: bpy.data.objects.remove(o, do_unlink=True)
    T.update(root=slide, x=X, doors=X['doors'], leaves=[]); return T

def pose_train(x, doors_open):
    """lf.pose_train for the new train: x along the track, doors 0 shut .. 1 open"""
    import metrotrain as mt
    T['root'].location.x = x; d = eio(clamp(doors_open)) * mt.DOOR_SLIDE
    for l, r, cx in T['doors']: l.location.x = cx - mt.LEAF_W / 2 - d; r.location.x = cx + mt.LEAF_W / 2 + d

def hall(root):
    import stations as s
    S = s.HALL; rng = random.Random(407); mul, c_ = s._mul, s._c; M = {}
    M['steel'] = s.m_pbr('mx_steel', S['steel'], 0.26, 1.0, vary=0.08); M['dark'] = s.m_pbr('mx_dark', S['dark'], 0.5, 0.4, vary=0.06)
    M['void'] = s.m_pbr('mx_void', (0.006, 0.006, 0.008), 0.7); M['bin'] = s.m_pbr('mx_bin', S['steel'], 0.35, 1.0, vary=0.12)
    M['wood'] = s.m_wood('mx_wood', mul(c_(S['bench']), 0.75), mul(c_(S['bench']), 1.15), 0.45)
    M['floor'] = s.m_paving('mx_floor', 0.0, 1.0, tile=(1.2, 0.6), c1=S['floor'], c2=S['floor2'], grout=S['grout'], cop=S['coping'], tact=S['tactile'], rough=0.36, cop_w=0.42, tact_w=0.4, speck=0.45, bump=0.3)
    M['wall'] = s.m_panels('mx_wall', S['wall'], 1.6, 0.8, 0.008, 0.26, 0.6); M['wall2'] = s.m_panels('mx_wall2', S['wall2'], 1.6, 0.55, 0.008, 0.3, 0.5, tone=0.035)
    M['col'] = s.m_panels('mx_col', S['column'], 1000.0, 1.1, 0.006, 0.3, 0.5, tone=0.03)
    M['conc'] = s.m_concrete('mx_conc', (0.2, 0.2, 0.2), 2.5, z0=-1.2, z1=-0.3, k=0.6); M['slab'] = s.m_concrete('mx_slab', (0.17, 0.17, 0.165), 5.0, rough=0.8, along='x')
    M['tunnel'] = s.m_concrete('mx_tunnel', (0.075, 0.075, 0.08), 1.5, rough=0.9, along='x'); M['ceil'] = s.m_pbr('mx_ceil', (0.02, 0.022, 0.025), 0.8)
    M['baffle'] = s.m_pbr('mx_baffle', (0.3, 0.31, 0.32), 0.45, 0.6, vary=0.05); M['cable'] = s.m_pbr('mx_cable', (0.015, 0.015, 0.017), 0.5)
    M['railtop'] = s.m_rail('mx_railtop', False); M['railside'] = s.m_pbr('mx_railside', (0.1, 0.075, 0.06), 0.7, 0.4)
    M['clip'] = s.m_pbr('mx_clip', (0.05, 0.045, 0.04), 0.6, 0.6); M['pad'] = s.m_pbr('mx_pad', (0.02, 0.02, 0.02), 0.8)
    M['lline'] = s.m_pbr('mx_lline', (1, 1, 1), 0.3, emit=(0.86, 0.95, 1.0), es=8.3)
    M['gap'] = s._glow_only(s.m_pbr('mx_gap', (1, 1, 1), 0.3, emit=(0.75, 0.9, 1.0), es=1.2)); M['svc'] = s._glow_only(s.m_pbr('mx_svc', (1, 1, 1), 0.3, emit=(0.8, 0.9, 1.0), es=4.0))
    M['dots'] = s.m_dots('mx_dots', plane='yz'); M['pass'] = s.m_panels('mx_pass', S['wall2'], 1.2, 0.6, 0.006, 0.35, 0.3, tone=0.03)
    M['passl'] = s.m_pbr('mx_passl', (1, 1, 1), 0.3, emit=(1.0, 0.96, 0.9), es=5.0)
    pal = (('#274a55', '#c8b27a', '#d8d4c8'), ('#7a3b34', '#d9cfc0', '#2f5f63'), ('#3b5a3a', '#e0d8c4', '#b8743a'), ('#2b3550', '#b9c4cc', '#c99a3d'))
    M['poster'] = [s.m_poster('mx_poster%d' % i, *pal[i % 4], seed=i + 1.0) for i in range(6)]
    H, D, YB, YF = HALF, DEPTH, DEPTH - 0.15, -4.45                              # YB, YF: faces of the back wall and of the wall behind the track
    SX0, SX1 = -2.65, 0.65                                                       # the stairs (shots.stairs) come down between these

    mb = s.MB()                                                                  # platform: a paved top, a steel nose with a lit refuge under it
    prof = [(0.0, -0.035), (0.0, 0.0), (D, 0.0), (D, -1.2), (0.45, -1.2), (0.45, -0.12), (0.0, -0.12)]
    mb.prism(prof, -H, H, M['conc'], mats=[M['steel'], M['floor'], M['conc'], M['conc'], M['conc'], M['void'], M['conc']])
    mb.box((-H, 0.16, -0.128), (H, 0.2, -0.12), M['gap']); mb.make('mx_floor', root)
    mb = s.MB()                                                                  # the ledge behind the track, slab track, rails
    mb.prism([(-3.25, 0.0), (YF, 0.0), (YF, -1.2), (-3.25, -1.2)], -H, H, M['conc'])
    for z in (-0.26, -0.38, -0.5): mb.cyl((-H, -3.21, z), (H, -3.21, z), 0.024, M['cable'], 6, caps=False)
    XE = H + S['tunnel']
    mb.box((-XE, -3.25, -1.4), (XE, 0.45, -1.17), M['slab']); mb.box((-XE, YC - 0.11, -1.17), (XE, YC + 0.11, -1.166), M['dark'])
    for i in range(-70, 71):
        for sy in (-s.RAIL_Y, s.RAIL_Y): mb.box((i * 0.65 - 0.1, YC + sy - 0.17, -1.17), (i * 0.65 + 0.1, YC + sy + 0.17, -1.125), M['conc'])
        s._fastening(mb, i * 0.65, YC, -1.119, M['clip'], M['pad'])
    s._rails(mb, YC, s.HALL_RAIL_Z, -XE, XE, M['railtop'], M['railside']); mb.make('mx_track', root)

    mb = s.MB(); Z1 = 4.65                                                       # walls: teal panels over a pale band; the back wall opens where the stairs come down
    for x0, x1 in ((-H, SX0 - 0.1), (SX1 + 0.1, H)):
        mb.box((x0, YB, 1.1), (x1, YB + 0.3, Z1), M['wall']); mb.box((x0, YB - 0.01, 0.0), (x1, YB + 0.3, 1.1), M['wall2'])
        mb.box((x0, YB - 0.024, 0.0), (x1, YB - 0.01, 0.12), M['steel']); mb.box((x0, YB - 0.02, 1.1), (x1, YB, 1.125), M['steel'])
    for a, b in ((SX0 - 0.2, SX0 - 0.103), (SX1 + 0.103, SX1 + 0.2)): mb.box((a, YB + 0.003, 0.0), (b, YB + 3.6, Z1 - 0.003), M['pass'])      # 3 mm behind the back wall's end: in one plane the two flicker
    mb.box((SX0 - 0.1, YB - 0.72, 0.0), (SX1 + 0.1, YB + 0.1, 2.2), M['conc'])                          # under the landing
    for i in range(1, 12): mb.box((-2.58, 8.83 + i * 0.36, 0.0), (0.58, 9.19 + i * 0.36, 0.2 * i), M['conc'])      # solid under the steps (seen from the side, the world's blue showed through)
    mb.box((SX0 - 0.1, YB - 0.72, 2.2), (SX1 + 0.1, YB + 3.6, 2.4), M['conc'], M['floor']); mb.box((SX0 - 0.2, YB + 3.6, 2.2), (SX1 + 0.2, YB + 3.7, Z1), M['pass'])      # the landing the stairs come from
    mb.box((-H, YF - 0.3, -1.2), (H, YF, Z1), M['wall']); mb.box((-H, YF, 2.15), (H, YF + 0.01, 3.05), M['wall2'])
    for i, x in enumerate((-35, -25, -15, -7.5, 5, 13, 21, 29, 37)):
        mb.box((x - 0.62, YB - 0.04, 1.33), (x + 0.62, YB, 3.07), M['dark']); mb.box((x - 0.55, YB - 0.045, 1.4), (x + 0.55, YB - 0.04, 3.0), M['poster'][i % 6])
    for i, x in enumerate((-30, -18, -6, 6, 18, 30)):
        mb.box((x - 1.72, YF, 0.38), (x + 1.72, YF + 0.05, 2.0), M['dark']); mb.box((x - 1.64, YF + 0.05, 0.46), (x + 1.64, YF + 0.055, 1.92), M['poster'][(i + 3) % 6])
    mb.make('mx_walls', root)

    mb = s.MB()                                                                  # ceiling: baffles either side of the light lines, ducts and a cable tray over the track
    mb.box((-H, YF - 0.3, Z1), (H, D + 3.8, Z1 + 0.3), M['ceil'])
    for i in range(-79, 80):
        x = i * 0.5
        for y0, y1 in ((0.05, 1.5), (3.7, 5.3), (7.5, 8.9), (11.1, YB - 0.05), (YF + 0.02, -3.2)):
            if y0 == 11.1 and SX0 - 0.2 < x < SX1 + 0.2: continue                # headroom over the stairs
            mb.box((x - 0.012, y0, 4.2), (x + 0.012, y1, Z1), M['baffle'])
    for y, r in ((-1.75, 0.26), (-2.5, 0.16)): mb.cyl((-H, y, 4.3), (H, y, 4.3), r, M['steel'], 12, caps=False)
    for i in range(-13, 14): mb.box((i * 3.0 - 0.02, -2.7, 4.3), (i * 3.0 + 0.02, -1.45, Z1), M['dark'])
    mb.box((-H, -1.05, 4.42), (H, -0.65, 4.47), M['dark'])
    for z in (4.475, 4.49): mb.cyl((-H, -0.85, z), (H, -0.93, z), 0.02, M['cable'], 5, caps=False)
    for y in (2.6, 6.4, 10.0):
        mb.box((-H + 0.2, y - 0.16, 4.6), (H - 0.2, y + 0.16, Z1), M['dark']); mb.box((-H + 0.2, y - 0.06, 4.57), (H - 0.2, y + 0.06, 4.6), M['lline'])
    mb.box((SX0 + 0.3, YB + 0.6, Z1 - 0.03), (SX1 - 0.3, YB + 0.72, Z1), M['passl']); mb.make('mx_ceiling', root)

    mb = s.MB()                                                                  # hanging displays (dots, no text), a clock, round columns, benches, bins
    for x in (-17.0, 8.0, 26.0):
        mb.box((x - 0.07, 1.3, 2.62), (x + 0.07, 3.7, 3.0), M['dark'])
        for sx in (-1, 1): mb.face([(x + sx * 0.071, 1.4, 2.68), (x + sx * 0.071, 3.6, 2.68), (x + sx * 0.071, 3.6, 2.94), (x + sx * 0.071, 1.4, 2.94)], M['dots'])
        for y in (1.55, 3.45): mb.cyl((x, y, 3.0), (x, y, 4.6), 0.014, M['steel'], 6)
    mb.make('mx_signs', root); s.clock(root, (-8.6, 3.2, 2.9), 0.27, 4.2, M, 'mx_clock')
    mb = s.MB()
    for x in PILLARS:
        mb.cyl((x, 4.4, 0.0), (x, 4.4, 0.26), 0.42, M['steel'], 32); mb.cyl((x, 4.4, 0.26), (x, 4.4, 4.42), 0.395, M['col'], 32, caps=False); mb.cyl((x, 4.4, 4.42), (x, 4.4, Z1), 0.42, M['dark'], 32)
    for x in (-21.0, -11.0, 8.0, 17.0, 25.0): s._bench(mb, M, x, YB - 0.55, 0.455, 1.8, 0.5); s._bin(mb, M, x - 1.7, YB - 0.4, 0.17, 0.78)
    mb.make('mx_furniture', root)

    for e in (-1, 1):                                                            # the ends: a wall, a portal, the tunnel running on with its lights
        mb = s.MB(); x0 = e * H; TL = S['tunnel']
        def bx(xa, xb, ya, yb, za, zb, m): mb.box((min(x0 + e * xa, x0 + e * xb), ya, za), (max(x0 + e * xa, x0 + e * xb), yb, zb), m)
        bx(0, 0.4, 0.0, D, -1.2, 4.95, M['wall']); bx(-0.012, 0.0, 0.0, D, 0.0, 1.1, M['wall2']); bx(0, 0.4, -3.25, 0.0, 3.6, 4.95, M['conc']); bx(0, 0.4, YF - 0.3, -3.25, -1.2, 4.95, M['wall'])
        bx(-0.06, 0.42, 0.0, 0.06, -1.2, 3.66, M['dark']); bx(-0.06, 0.42, -3.31, -3.25, -1.2, 3.66, M['dark']); bx(-0.06, 0.42, -3.31, 0.06, 3.6, 3.66, M['dark'])
        bx(0.4, TL, 0.0, 0.3, -1.2, 3.9, M['tunnel']); bx(0.4, TL, -3.55, -3.25, -1.2, 3.9, M['tunnel']); bx(0.4, TL, -3.55, 0.3, 3.6, 3.9, M['tunnel']); bx(TL, TL + 0.3, -3.55, 0.3, -1.4, 3.9, M['void'])
        for z in (1.9, 2.35): bx(0.4, TL, -3.25, -3.11, z, z + 0.05, M['dark'])
        for k in range(int(TL // 7.5)): bx(3.0 + k * 7.5, 3.3 + k * 7.5, -3.25, -3.21, 2.85, 2.93, M['svc'])
        mb.make('mx_end%s' % ('A' if e > 0 else 'B'), root)

def upgrade():
    root = lf.ST['root']
    _drop(('st_floor', 'st_edge', 'st_tact', 'st_pit', 'st_wall', 'st_warmline', 'st_ceil', 'st_end', 'st_tunnel', 'pillar', 'strip', 'train', 'tr_'), root)
    hall(root); lf.ST['train'] = train(root); lf.pose_train = pose_train
