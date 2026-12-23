# pipeline3d/blender/metrotrain.py: a better metro train and carriage for Afgiftsklage Reels (22 Dec 2026).
# Opt-in: metro.build_train / metro.build_carriage hand over to this module only when metrox=1 is in kit.K
# (see METROTRAIN.md). Generic on purpose, like metro.py: no Metro look (no white train, no yellow front, no M sign,
# no station names), no logo, no fleet number, no readable text. The kit's graphite body and teal stripe stay.
#
# The train (build_train): a profiled body with a curved roof, a dark window band with real tinted glass and a lit
# saloon behind it (side benches, poles, grab rails with loops, ceiling light strips), two outside-hung sliding doors
# per side with tall windows in gaskets and an open door bay behind each, an open walk-through bellows between the
# cars, bogies, and a driverless front with a big dark windscreen and low lamp bars (white in front, red behind).
# The carriage (build_carriage): the cut-open set people ride in, with the same floor, seat line, poles and rail as
# metro.build_carriage, plus a real far wall with windows, moulded seats, a ceiling, door bays and a tunnel outside.
#
# Built on train.py (the regional train): its mesh builder, procedural paint/glass/cloth shaders and its bogie are
# imported unchanged; the metro's own proportions and parts are here. No texture files, no bpy.ops, no modifiers.
# Every material is tagged afk_pro (look.py leaves it alone). Object names start with mtr_ (train) or mtc_ (carriage).
# The clip check of lkit treats every visible mesh as solid except names with 'floor' or 'step' in them: only the
# floors (mtr_floor, mtc_floor) and the door sills (mtr_step) are named that way.
import bpy, bmesh, math
from mathutils import Vector, Matrix
import train as _tr
from train import MB, _obj, _rrect, _holed, _clip, _pbr, _paint, _glass, _speckle, _display, _new, srgb, _ss, _kids

# ---------------------------------------------------------------- what the scenes rely on (same as metro.py)
CAR_L = 12.0
CAR_PITCH = CAR_L + 0.4           # centre to centre, as metro.build_train
CAR_W = 2.65
DOORS_X = (-3.4, 3.4)             # door centres along a car
PLAT_Y = -1.55                    # platform edge the train is built for (platform top at z = 0)
FLOOR_Z = 0.05                    # car floor top (the kit train's doorway starts there)
LEAF_W = 0.66                     # one door leaf: metro.pose_train puts the leaves at door x -+ 0.33 ...
DOOR_SLIDE = 0.62                 # ... and slides each 0.62 m
DOOR_A = 0.63                     # half the doorway in the body (the open leaves leave 1.24 m clear, as before)
DOOR_H = 2.02                     # doorway height above the car floor
ROOF_Z = 2.72                     # roof top above the platform (the kit box was 3.05: too tall for a metro)
RAIL_Z = -0.97                    # rail head of metro.build_station

STYLE = dict(
    body='#2b3038',               # graphite body (metro.py's 'train')
    door='#363c46',               # doors a tone lighter (metro.py's 'tdoor')
    stripe='#3fb6a8',             # the teal stripe (metro.py's 'trainstripe')
    band='#0b0d10',               # dark glossy window band
    skirt='#1a1d21',              # underframe, roof gear
    roof='#3a3f46',
    liner='#dfddd6',              # interior wall and ceiling panels
    liner2='#a4a9ad',             # lower wall panels, door leaves inside
    seat='#3b6f8f',               # seat cloth (metro.py's 'tseat')
    shell='#2a2e34',              # moulded seat shells, bench ends
    floor='#34373c',
    contrast='#b9962f',           # the strip on the floor at the doors, sill edge
    pole='#bfc4cb',               # poles and rails: brushed steel (metro.py's 'tpole')
    glass=(0.30, 0.36, 0.36),     # side window tint (what one pane lets through)
    wind=(0.065, 0.08, 0.085),     # windscreen tint: dark
    wind_rough=0.25,              # how soft the windscreen mirrors the hall lights (0.01 = a clean mirror: the tubes show as hard white slabs)
    light=(1.0, 0.9, 0.75),       # interior light colour
    light_w=260.0,                # one ceiling area light per car of the train (watt)
    strip=6.0,                    # ceiling strip glow
    head_w=30.0,                  # one spot light under the windscreen for the beam on the track (0 = none)
    grime=0.30,                   # brake dust low on the sides (0 = factory clean)
    pole_r=0.035,                 # carriage poles: the kit's radius, a hand placed on the kit pole's surface still touches (0.03 reads slimmer)
    car_w=310.0,                  # carriage: the light under the ceiling (watt)
    car_open_w=260.0,             # carriage: the soft light through the cut-away side (watt)
    car_fill_w=140.0,             # carriage: the kit's cool fill from the camera side (watt)
)

HW = CAR_W / 2
T_WALL = 0.07
LEAN = math.atan2(0.05, 2.2)      # the side leans in 5 cm from the floor line to the cant rail
SA, CA = math.sin(LEAN), math.cos(LEAN)
U_S0, U_S1 = 0.60, 0.70           # stripe (heights up the side plane from the floor line)
U_B0, U_B1 = 0.80, 1.93           # window band
U_DOOR = DOOR_H / CA
U_TOP = 2.20 / CA                 # cant rail
U_CEIL = 2.07
ROOF_N = 2.5
X_REAR = -(CAR_L / 2 - 0.15)      # gangway end wall
X_N0 = CAR_L / 2 - 0.30           # where the front starts to round
NOSE_D = 0.85                     # how far the front reaches past X_N0 at floor height
MIDW = 2.04                       # the two big windows between the doors: one bay
ENDW = (4.76, 5.66)               # the small window bay at each end
CEIL_Z = FLOOR_Z + U_CEIL * CA - T_WALL * SA + 0.10
BOGIE_X = 3.9
WI = HW - T_WALL - 0.02           # inside wall face at seat height


def sp(x, u, w=0.0, side=-1):
    """a point on the leaning side plane: x along the car, u up the plane from the floor line, w out of it"""
    return (x, side * (HW - u * SA + w * CA), FLOOR_Z + u * CA + w * SA)


# ---------------------------------------------------------------- materials (procedural, all tagged afk_pro)
def _grille(name):
    """a dark slotted vent panel"""
    m = _speckle(name, (0.16, 0.165, 0.17), (0.24, 0.245, 0.25), 60.0, 0.45, 0.7, bump=1.0, stripes=110.0)
    return m
def _backdrop(name, c0, c1):
    """the tunnel outside the carriage (wall, cable runs, track bed): mottled dark concrete that shows its own dim tone
    and takes no light. A path that leaves the carriage ends there instead of bouncing on through a tunnel nobody
    sees lit (measured by the checker: the lit tunnel cost about a third of the carriage's extra render time), and
    the shadowless fill can no longer light the tunnel wall through the car body."""
    m, nt, b = _new(name); nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission')
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.25, 1.0, 1.6); L(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0; nz.inputs['Roughness'].default_value = 0.7; L(mp.outputs[0], nz.inputs['Vector'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(nz.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = (*c0, 1); mx.inputs['B'].default_value = (*c1, 1)
    L(mx.outputs['Result'], em.inputs['Color']); L(em.outputs[0], out.inputs['Surface'])
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    return m

def _seen_only(m):
    """a glow that shows to the camera (also through glass and in mirror reflections) but lights nothing: the area
    lights do the lighting. Light picked up from a glowing strip by chance hits is what makes an interior noisy."""
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF'); s = b.inputs['Emission Strength']; L = nt.links.new
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    L(lp.outputs['Is Camera Ray'], mx.inputs[0]); L(lp.outputs['Is Glossy Ray'], mx.inputs[1])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    if s.is_linked: L(s.links[0].from_socket, mu.inputs[0])
    else: mu.inputs[0].default_value = s.default_value
    L(mx.outputs[0], mu.inputs[1]); L(mu.outputs[0], s)
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    return m

def _materials(root, st, pre='mtr_'):
    c = {k: srgb(v) for k, v in st.items() if isinstance(v, str)}
    g = st['grime']; M = {}
    M['paint'] = _paint(pre + 'paint', c['body'], root, 0.26, 0.7, g, z0=-0.3, z1=0.75, dirt=(0.10, 0.085, 0.07))
    M['doorp'] = _paint(pre + 'doorpaint', c['door'], root, 0.28, 0.7, g * 0.8, z0=-0.3, z1=0.75, dirt=(0.10, 0.085, 0.07))
    M['stripe'] = _paint(pre + 'stripe', c['stripe'], root, 0.32, 0.6, g * 0.6, z0=-0.3, z1=0.75)
    M['band'] = _paint(pre + 'band', c['band'], root, 0.14, 0.9, g * 0.4, z0=-0.3, z1=0.75, dirt=(0.09, 0.085, 0.075))
    M['skirt'] = _paint(pre + 'skirtpaint', c['skirt'], root, 0.5, 0.15, g * 1.5, z0=-0.9, z1=0.1, dirt=(0.12, 0.10, 0.08))
    M['under'] = _paint(pre + 'under', (0.03, 0.031, 0.033), root, 0.62, 0.0, g * 1.9, z0=-1.0, z1=-0.1, dirt=(0.13, 0.105, 0.08))
    M['roof'] = _paint(pre + 'roof', c['roof'], root, 0.5, 0.15, g * 0.8, z0=3.1, z1=2.3, dirt=(0.05, 0.048, 0.045))
    M['gear'] = _paint(pre + 'roofgear', c['skirt'], root, 0.5, 0.1, g * 0.7, z0=3.2, z1=2.6, dirt=(0.07, 0.06, 0.055))
    M['rubber'] = _pbr(pre + 'rubber', (0.012, 0.012, 0.013), 0.72)
    M['bellows'] = _speckle(pre + 'bellows', (0.03, 0.03, 0.033), (0.055, 0.053, 0.051), 30.0, 0.7)
    M['seam'] = _pbr(pre + 'seam', (0.02, 0.021, 0.023), 0.6)
    M['trim'] = _pbr(pre + 'trim', (0.13, 0.14, 0.15), 0.32, 0.9)
    M['steel'] = _pbr(pre + 'steel', (0.62, 0.63, 0.65), 0.28, 1.0)
    M['glass'] = _glass(pre + 'glass', st['glass'])
    M['glassd'] = _glass(pre + 'glass_door', tuple(min(1.0, v * 1.25) for v in st['glass']))
    M['glassc'] = _glass(pre + 'glass_clear', (0.82, 0.88, 0.88), r0=0.05)
    M['wind'] = _glass(pre + 'windscreen', st['wind'], rough=st['wind_rough'], r0=0.09)
    M['liner'] = _pbr(pre + 'liner', c['liner'], 0.55)
    M['liner2'] = _pbr(pre + 'liner2', c['liner2'], 0.5, coat=0.15)
    M['floor'] = _speckle(pre + 'floorvinyl', c['floor'], tuple(v * 1.7 + 0.01 for v in c['floor']), 220.0, 0.5)
    M['contrast'] = _speckle(pre + 'contrast', c['contrast'], tuple(v * 0.8 for v in c['contrast']), 160.0, 0.55, bump=0.4, stripes=120.0)
    M['yellow'] = M['contrast']
    M['seat'] = _speckle(pre + 'seat', c['seat'], tuple(v * 0.68 for v in c['seat']), 260.0, 0.9, bump=0.25)
    M['shell'] = _pbr(pre + 'seatshell', c['shell'], 0.42, coat=0.2)
    M['pole'] = _pbr(pre + 'pole', c['pole'], 0.26, 0.9)
    M['strap'] = _pbr(pre + 'strap', (0.03, 0.03, 0.033), 0.6)
    M['tread'] = _speckle(pre + 'tread', (0.42, 0.43, 0.45), (0.3, 0.31, 0.33), 90.0, 0.42, 1.0, bump=0.6, stripes=95.0)
    M['wheel'] = _speckle(pre + 'wheel', (0.07, 0.05, 0.04), (0.13, 0.09, 0.06), 45.0, 0.75, 0.6)
    M['wtread'] = _pbr(pre + 'wheeltread', (0.66, 0.66, 0.67), 0.22, 1.0)
    M['grille'] = _grille(pre + 'grille')
    lc = st['light']
    M['strip'] = _pbr(pre + 'lightstrip', (1, 1, 1), 0.4, emit=lc, es=st['strip'])
    M['status'] = _pbr(pre + 'doorlamp', (0.3, 0.2, 0.05), 0.3, emit=(1.0, 0.62, 0.18), es=1.6)
    M['head_on'] = _pbr(pre + 'headlamp', (1, 1, 1), 0.2, emit=(1.0, 0.96, 0.9), es=45.0)
    M['head_off'] = _pbr(pre + 'headlamp_off', (0.55, 0.56, 0.58), 0.08, 0.6, 1.0)
    M['tail_on'] = _pbr(pre + 'taillamp', (0.5, 0.02, 0.02), 0.25, emit=(1.0, 0.05, 0.03), es=9.0)
    M['tail_off'] = _pbr(pre + 'taillamp_off', (0.22, 0.012, 0.012), 0.12, 0.0, 1.0)
    M['display'] = _display(pre + 'display')
    for k in ('strip', 'status', 'head_on', 'tail_on', 'display'): _seen_only(M[k])
    return M


# ---------------------------------------------------------------- cross-sections and layout of the train
def _outer_half():
    """outer skin, +y half, from the lower body edge up to the roof centre: points [(y, z)] and the kind of each segment"""
    pts = [(1.27, -0.40), (HW, -0.26)]; kinds = ['low', 'low']
    for u, k in ((0.0, 'side_lo'), (U_S0, 'stripe'), (U_S1, 'side_mid'), (U_B0, 'bandz'), (U_B1, 'fascia_lo'), (U_DOOR, 'fascia')):
        pts.append((HW - u * SA, FLOOR_Z + u * CA)); kinds.append(k)
    y0, z0 = HW - U_TOP * SA, FLOOR_Z + U_TOP * CA; n = 12
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        y = y0 * math.cos(a) ** (2 / ROOF_N); z = z0 + (ROOF_Z - z0) * math.sin(a) ** (2 / ROOF_N)
        pts.append((y if i < n else 0.0, z)); kinds.append('shoulder' if y > 0.95 else 'roof')
    return pts, kinds[:-1]
def _liner_half():
    """inside wall and ceiling, +y half, floor to the ceiling centre"""
    pts = []; kinds = []
    for u, k in ((0.0, 'l_lo'), (U_B0, 'l_band'), (U_B1, 'l_hi'), (U_DOOR, 'l_top')):
        pts.append((HW - u * SA - T_WALL * CA, FLOOR_Z + u * CA - T_WALL * SA)); kinds.append(k)
    y1, z1 = HW - U_CEIL * SA - T_WALL * CA, FLOOR_Z + U_CEIL * CA - T_WALL * SA; r = 0.10
    for i in range(5):
        a = math.pi / 2 * i / 4; pts.append((y1 - r + r * math.cos(a), z1 + r * math.sin(a))); kinds.append('cove')
    pts.append((0.0, z1 + r)); kinds[-1] = 'ceil'
    return pts, kinds[:-1]
SKIP = {'solid': (), 'win': ('bandz', 'l_band'), 'door': ('side_lo', 'stripe', 'side_mid', 'bandz', 'fascia_lo', 'l_lo', 'l_band', 'l_hi')}

def _layout(kind):
    """x-intervals of one car: (x0, x1, type)"""
    d0, d1 = DOORS_X; x1 = X_N0 if kind == 'cab' else -X_REAR
    iv = [(X_REAR, -ENDW[1], 'solid'), (-ENDW[1], -ENDW[0], 'win'), (-ENDW[0], d0 - DOOR_A, 'solid'), (d0 - DOOR_A, d0 + DOOR_A, 'door'), (d0 + DOOR_A, -MIDW, 'solid'),
          (-MIDW, 0.0, 'win'), (0.0, MIDW, 'win'),
          (MIDW, d1 - DOOR_A, 'solid'), (d1 - DOOR_A, d1 + DOOR_A, 'door'), (d1 + DOOR_A, ENDW[0], 'solid'), (ENDW[0], ENDW[1], 'win'), (ENDW[1], x1, 'solid')]
    return iv


# ---------------------------------------------------------------- shared part builders (P maps (x, u, w) to a point)
def _winpanel(mb, P, M, x0, x1, u0, u1, cx, cu, hw, hh, r, tw, m_out, m_in):
    """a wall panel x0..x1, u0..u1 with a round-cornered window: outer and inner face, gasket, one tinted pane"""
    lp = _rrect(cx, cu, hw, hh, r); g = -0.024
    for f in _holed(x0, x1, u0, u1, lp):
        mb.face([P(x, u, 0.0) for x, u in f], m_out); mb.face([P(x, u, -tw) for x, u in reversed(f)], m_in)
    n = len(lp)
    for i in range(n):
        a, b = lp[i], lp[(i + 1) % n]
        mb.face((P(a[0], a[1], 0), P(b[0], b[1], 0), P(b[0], b[1], g), P(a[0], a[1], g)), M['rubber'], True)
        mb.face((P(a[0], a[1], g), P(b[0], b[1], g), P(b[0], b[1], -tw), P(a[0], a[1], -tw)), M['liner2'], True)
    lo = _rrect(cx, cu, hw + 0.012, hh + 0.012, r + 0.012); li = _rrect(cx, cu, hw - 0.024, hh - 0.024, r - 0.02)
    for i in range(n):
        j = (i + 1) % n
        mb.face((P(*lo[i], 0.006), P(*lo[j], 0.006), P(*li[j], 0.006), P(*li[i], 0.006)), M['rubber'])
        mb.face((P(*lo[i], 0.0), P(*lo[j], 0.0), P(*lo[j], 0.006), P(*lo[i], 0.006)), M['rubber'], True)
        mb.face((P(*li[i], 0.006), P(*li[j], 0.006), P(*li[j], g), P(*li[i], g)), M['rubber'], True)
    mb.face([P(x, u, g) for x, u in lp], M['glass'])

def _leaf(M, sgn, P=sp):
    """one outside-hung door leaf, platform side, origin at the leaf's own centre line: sgn +1 = the leaf towards +x
    (its meeting edge at local x = -0.33). Runs 1.2 cm proud of the body side."""
    mb = MB(); w0, w1 = 0.052, 0.012; h = LEAF_W / 2; x0, x1, u0, u1 = -h + 0.003, h, 0.012, U_DOOR + 0.022
    def Q(x, u, w): return P(sgn * x, u, w)
    cx, cu, ww, wh, wr = 0.01, 1.36, 0.215, 0.56, 0.07
    lp = _rrect(cx, cu, ww, wh, wr)
    for f in _holed(x0, x1, u0, u1, lp):
        mb.face([Q(x, u, w0) for x, u in f], M['doorp']); mb.face([Q(x, u, w1) for x, u in reversed(f)], M['liner2'])
    n = len(lp)
    for i in range(n):
        a, b = lp[i], lp[(i + 1) % n]; mb.face((Q(*a, w0), Q(*b, w0), Q(*b, w1), Q(*a, w1)), M['rubber'], True)
    for a, b in (((x0, u0), (x1, u0)), ((x1, u0), (x1, u1)), ((x1, u1), (x0, u1)), ((x0, u1), (x0, u0))):
        mb.face((Q(*a, w0), Q(*b, w0), Q(*b, w1), Q(*a, w1)), M['rubber'])
    lo = _rrect(cx, cu, ww + 0.012, wh + 0.012, wr + 0.012); li = _rrect(cx, cu, ww - 0.022, wh - 0.022, wr - 0.02)
    for i in range(n):
        j = (i + 1) % n
        mb.face((Q(*lo[i], w0 + 0.005), Q(*lo[j], w0 + 0.005), Q(*li[j], w0 + 0.005), Q(*li[i], w0 + 0.005)), M['rubber'])
        mb.face((Q(*lo[i], w0), Q(*lo[j], w0), Q(*lo[j], w0 + 0.005), Q(*lo[i], w0 + 0.005)), M['rubber'], True)
        mb.face((Q(*li[i], w0 + 0.005), Q(*li[j], w0 + 0.005), Q(*li[j], 0.03), Q(*li[i], 0.03)), M['rubber'], True)
    mb.face([Q(x, u, 0.03) for x, u in lp], M['glassd'])
    def sb(a, b, c, d, e, f, m):
        mb.hexa((Q(a, c, e), Q(b, c, e), Q(b, d, e), Q(a, d, e), Q(a, c, f), Q(b, c, f), Q(b, d, f), Q(a, d, f)), m)
    sb(-h, -h + 0.02, u0, u1, 0.004, 0.058, M['rubber'])                    # the rubber meeting edge
    sb(x0, x1, 0.20, 0.204, w0, w0 + 0.0015, M['seam'])                     # kick panel seam
    return mb

def _dframe(M):
    """what is fixed around one door, platform side: frame trim, the door track cover above, the guide rail below, status lamp"""
    mb = _sbox(MB()); a = DOOR_A; t = LEAF_W + DOOR_SLIDE + 0.06
    for s in (-1, 1): mb.sbox(min(s * a, s * (a + 0.035)), max(s * a, s * (a + 0.035)), 0.0, U_DOOR + 0.02, 0.0, 0.010, M['rubber'])
    mb.sbox(-a - 0.035, a + 0.035, U_DOOR, U_DOOR + 0.025, 0.0, 0.010, M['rubber'])
    mb.sbox(-t, t, U_DOOR + 0.026, U_DOOR + 0.115, 0.0, 0.068, M['trim'])                 # track cover: the leaves hang behind it
    mb.sbox(-t, t, U_DOOR + 0.115, U_DOOR + 0.125, 0.0, 0.03, M['seam'])
    for s in (-1, 1): mb.sbox(min(s * (a + 0.03), s * t), max(s * (a + 0.03), s * t), -0.035, 0.008, 0.0, 0.062, M['trim'])   # bottom guide beside the doorway
    mb.sbox(-0.07, 0.07, U_DOOR + 0.05, U_DOOR + 0.09, 0.068, 0.071, M['seam'])
    mb.sbox(-0.055, 0.055, U_DOOR + 0.06, U_DOOR + 0.08, 0.071, 0.073, M['status'])
    return mb

def _sbox(mb):
    """MB.sbox on this module's side plane"""
    def f(x0, x1, u0, u1, w0, w1, m, side=-1):
        mb.hexa((sp(x0, u0, w0, side), sp(x1, u0, w0, side), sp(x1, u1, w0, side), sp(x0, u1, w0, side),
                 sp(x0, u0, w1, side), sp(x1, u0, w1, side), sp(x1, u1, w1, side), sp(x0, u1, w1, side)), m)
    mb.sbox = f; return mb

def _sill(M):
    """the door sill and gap filler towards the platform: tread plate with a contrast edge (named mtr_step: walked on)"""
    mb = MB(); h = DOOR_A + 0.03; yi = -(HW - T_WALL); z = FLOOR_Z; ya, yb = PLAT_Y + 0.13, PLAT_Y + 0.082
    sec = [(yi, 0.0), (yi, z), (ya, z), (yb, z - 0.002), (yb, z - 0.04), (-HW, z - 0.075), (-HW + 0.01, 0.0)]
    for i, m in enumerate((M['tread'], M['tread'], M['contrast'], M['seam'], M['seam'], M['seam'], M['seam'])):
        a, b = sec[i], sec[(i + 1) % len(sec)]; mb.face(((-h, a[0], a[1]), (h, a[0], a[1]), (h, b[0], b[1]), (-h, b[0], b[1])), m)
    mb.face([(-h, p[0], p[1]) for p in sec], M['seam']); mb.face([(h, p[0], p[1]) for p in reversed(sec)], M['seam'])
    return mb

# ---- interior furniture, in a frame with the floor at z = 0 and the wall's inside face at y = 0 (the car is at -y)
def _bench(M, n, pitch=0.44):
    """a side bench of n moulded seats along the wall: shell, cloth pads, a boxed-in base, end panels"""
    mb = MB(); L = n * pitch; R = Matrix.Rotation(math.radians(-7), 3, 'X')
    mb.box((-L / 2, -0.40, 0.02), (L / 2, -0.04, 0.33), M['shell'])                                   # the boxed base (heater) with a kick space in front
    mb.box((-L / 2 - 0.005, -0.405, 0.10), (L / 2 + 0.005, -0.40, 0.104), M['seam'])
    for i in range(n):
        x = -L / 2 + pitch * (i + 0.5)
        mb.rbox((pitch - 0.012, 0.47, 0.06), (x, -0.335, 0.357), M['shell'], 0.025)                   # seat shell
        mb.rbox((pitch - 0.07, 0.40, 0.05), (x, -0.345, 0.395), M['seat'], 0.02)                      # cloth pad: top at 0.42
        mb.rbox((pitch - 0.012, 0.055, 0.56), (x, -0.075, 0.62), M['shell'], 0.025, rot=R)            # back shell
        mb.rbox((pitch - 0.07, 0.045, 0.40), (x, -0.112, 0.64), M['seat'], 0.02, rot=R)               # back pad
    for s in (-1, 1): mb.rbox((0.03, 0.54, 0.415), (s * (L / 2 + 0.017), -0.30, 0.2275), M['shell'], 0.012)   # bench ends, no higher than the seat (a sitter's arm may hang there)
    return mb

def _screen(M, H):
    """the draught screen at a bench end beside a door: solid below, clear glass above, a pole floor to ceiling at the aisle"""
    mb = MB(); d = 0.52
    mb.box((-0.014, -d, 0.0), (0.014, 0.0, 0.92), M['liner2'])
    mb.face(((0, -d, 0.92), (0, -0.01, 0.92), (0, -0.01, 1.78), (0, -d, 1.78)), M['glassc'])
    mb.box((-0.012, -d, 1.78), (0.012, 0.0, 1.80), M['steel'])
    mb.box((-0.012, -0.012, 0.92), (0.012, 0.0, 1.78), M['steel'])
    mb.cyl((0, -d, 0.0), (0, -d, H), 0.017, M['pole'], 12, False)
    for z in (0.012, H - 0.012): mb.cyl((0, -d, z - 0.012), (0, -d, z + 0.012), 0.032, M['steel'], 12)
    return mb

def _pole(M, H, r=0.018):
    mb = MB(); mb.cyl((0, 0, 0.0), (0, 0, H), r, M['pole'], 16, False)
    for z in (0.014, H - 0.014): mb.cyl((0, 0, z - 0.014), (0, 0, z + 0.014), r + 0.018, M['steel'], 16)
    return mb

def _grabrail(M, L, drop, r=0.016, loops=True):
    """an overhead rail of length L along x, hung `drop` under the ceiling (origin: on the ceiling, over the rail's
    middle), with hanging loops"""
    mb = MB(); z = -drop
    mb.cyl((-L / 2, 0, z), (L / 2, 0, z), r, M['pole'], 12)
    nb = max(2, int(round(L / 1.6)) + 1)
    for i in range(nb):
        x = -L / 2 + 0.12 + (L - 0.24) * i / (nb - 1)
        mb.cyl((x, 0, z), (x, 0, 0.0), r * 0.85, M['pole'], 10, False); mb.cyl((x, 0, -0.012), (x, 0, 0.0), r + 0.014, M['steel'], 10)
    if loops:
        ns = max(1, int((L - 0.5) / 0.46))
        for i in range(ns):
            x = -(ns - 1) * 0.23 + i * 0.46
            if any(abs(x - (-L / 2 + 0.12 + (L - 0.24) * k / (nb - 1))) < 0.1 for k in range(nb)): continue
            mb.box((x - 0.013, -0.003, z - 0.15), (x + 0.013, 0.003, z + r + 0.004), M['strap'])
            mb.box((x - 0.016, -r - 0.004, z + r), (x + 0.016, r + 0.004, z + r + 0.005), M['strap'])
            a, b, c = Vector((x - 0.055, 0, z - 0.25)), Vector((x + 0.055, 0, z - 0.25)), Vector((x, 0, z - 0.145))
            for p, q in ((a, b), (b, c), (c, a)): mb.cyl(p, q, 0.009, M['strap'], 8)
    return mb

def _ceilkit(M, x0, x1, ys, yv, z, seam_step=1.2, y0=None, y1=None):
    """what hangs on a ceiling at height z: light strips along x at each y in ys, a slotted vent run at yv = (ya, yb), panel seams"""
    mb = MB()
    for y in ys:
        mb.box((x0, y - 0.05, z - 0.012), (x1, y + 0.05, z - 0.001), M['strip'])
        mb.box((x0, y - 0.065, z - 0.006), (x1, y + 0.065, z), M['trim'])
    if yv:
        n = int((x1 - x0) / 1.2)
        for i in range(n):
            xa = x0 + (x1 - x0) * (i + 0.12) / n; xb = x0 + (x1 - x0) * (i + 0.88) / n
            ym = (yv[0] + yv[1]) / 2
            mb.box((xa, yv[0], z - 0.004), (xb, yv[1], z), M['liner2'])
            for ya_, yb_ in ((yv[0] + 0.03, ym - 0.02), (ym + 0.02, yv[1] - 0.03)): mb.box((xa + 0.04, ya_, z - 0.007), (xb - 0.04, yb_, z - 0.003), M['grille'])
    if y0 is not None:
        n = int((x1 - x0) / seam_step)
        for i in range(1, n): mb.box((x0 + (x1 - x0) * i / n - 0.0015, y0, z - 0.0012), (x0 + (x1 - x0) * i / n + 0.0015, y1, z), M['seam'])
    return mb


# ---------------------------------------------------------------- the train's own parts
def _shell(M, kind):
    """the car body: outer skin, inside lining, door reveals, end walls with the open gangway, cant rail, seams"""
    mb = _sbox(MB()); op, ok = _outer_half(); lp, lk = _liner_half()
    omat = dict(low=M['paint'], side_lo=M['paint'], stripe=M['stripe'], side_mid=M['paint'], bandz=M['band'], fascia_lo=M['paint'], fascia=M['paint'], shoulder=M['paint'], roof=M['roof'])
    lmat = dict(l_lo=M['liner2'], l_band=M['liner'], l_hi=M['liner'], l_top=M['liner'], cove=M['liner'], ceil=M['liner'])
    for x0, x1, typ in _layout(kind):
        for sgn in (1, -1):
            for i, k in enumerate(ok):
                if k in SKIP[typ]: continue
                mb.extrude([(sgn * op[i][0], op[i][1]), (sgn * op[i + 1][0], op[i + 1][1])], x0, x1, omat[k], True)
            for i, k in enumerate(lk):
                if k in SKIP[typ]: continue
                mb.extrude([(sgn * lp[i][0], lp[i][1]), (sgn * lp[i + 1][0], lp[i + 1][1])], x0, x1, lmat[k], True)
            if typ == 'door':      # the reveal: both jambs and the head, through the wall
                for xx in (x0, x1): mb.face((sp(xx, 0, 0, sgn), sp(xx, U_DOOR, 0, sgn), sp(xx, U_DOOR, -T_WALL, sgn), sp(xx, 0, -T_WALL, sgn)), M['trim'])
                mb.face((sp(x0, U_DOOR, 0, sgn), sp(x1, U_DOOR, 0, sgn), sp(x1, U_DOOR, -T_WALL, sgn), sp(x0, U_DOOR, -T_WALL, sgn)), M['trim'])
    full = [(y, z) for y, z in op] + [(-y, z) for y, z in reversed(op[:-1])]
    lin = [(y, z) for y, z in lp] + [(-y, z) for y, z in reversed(lp[:-1])]
    gw, gz = 0.68, FLOOR_Z + 1.98
    def wall(x, sec, m):
        mid = _clip(_clip(sec, 0, gw, False), 0, -gw, True)
        for pc in (_clip(sec, 0, gw, True), _clip(sec, 0, -gw, False), _clip(mid, 1, gz, True), _clip(mid, 1, FLOOR_Z, False)):
            if len(pc) >= 3: mb.face([(x, p[0], p[1]) for p in pc], m)
    for xe in [X_REAR] + ([] if kind == 'cab' else [-X_REAR]):
        sg = -1 if xe < 0 else 1
        wall(xe, full, M['skirt']); wall(xe - sg * 0.06, lin, M['liner2'])
        xa, xb = min(xe, xe - sg * 0.06), max(xe, xe - sg * 0.06)
        for sy in (-1, 1): mb.box((xa, sy * gw - 0.012, FLOOR_Z), (xb, sy * gw + 0.012, gz), M['trim'])
        mb.box((xa, -gw, gz - 0.012), (xb, gw, gz + 0.012), M['trim'])
    xa, xb = X_REAR, (X_N0 if kind == 'cab' else -X_REAR)
    for side in (-1, 1):
        mb.sbox(xa, xb, U_TOP - 0.012, U_TOP + 0.02, -0.002, 0.02, M['trim'], side)                   # cant rail / rain gutter
        seams = set()
        for x0, x1, typ in _layout(kind):
            if typ == 'win': seams.update((round(x0, 4), round(x1, 4)))
            if typ != 'door': mb.sbox(x0, x1, -0.006, 0.0, 0.0, 0.0012, M['seam'], side)              # the floor line seam
        for xs in sorted(seams):
            mb.sbox(xs - 0.0015, xs + 0.0015, 0.0, U_S0, 0.0, 0.001, M['seam'], side)
            mb.sbox(xs - 0.0015, xs + 0.0015, U_B1, U_TOP - 0.012, 0.0, 0.001, M['seam'], side)
    return mb

def _window(M, bay):
    """one window bay, platform side"""
    mb = MB(); _winpanel(mb, sp, M, -bay / 2, bay / 2, U_B0, U_B1, 0.0, (U_B0 + U_B1) / 2, bay / 2 - 0.10, 0.475, 0.10, T_WALL, M['band'], M['liner'])
    return mb

def _interior(M, kind):
    """ceiling strips and vents, the contrast strips on the floor at the doors, an end display"""
    x0, x1 = X_REAR + 0.1, (X_N0 if kind == 'cab' else -X_REAR) - 0.1
    mb = _ceilkit(M, x0, x1, (-0.46, 0.46), (-0.16, 0.16), CEIL_Z, 1.2, -1.0, 1.0)
    yi = HW - T_WALL
    for dx in DOORS_X:
        for s in (-1, 1): mb.box((dx - DOOR_A, min(s * yi, s * (yi - 0.13)), FLOOR_Z), (dx + DOOR_A, max(s * yi, s * (yi - 0.13)), FLOOR_Z + 0.0015), M['contrast'])
    return mb

def _under(M, kind):
    """floor underside, the equipment boxes between the bogies and a side skirt over them"""
    mb = MB(); x1 = X_N0 if kind == 'cab' else -X_REAR
    mb.box((X_REAR, -1.27, -0.26), (x1, 1.27, -0.004), M['under']); mb.box((-2.4, -1.27, -0.40), (2.4, 1.27, -0.26), M['under'])
    for cx, lx, cy, wy, h in ((-1.45, 1.5, 0.0, 2.2, 0.36), (0.25, 1.4, -0.5, 1.1, 0.42), (0.3, 1.2, 0.62, 0.9, 0.32), (1.6, 0.9, 0.0, 2.1, 0.38)):
        mb.rbox((lx, wy, h), (cx, cy, -0.40 - h / 2), M['under'], 0.03)
    for s in (-1, 1):
        sec = [(s * 1.27, -0.40), (s * 1.24, -0.70), (s * 1.215, -0.70), (s * 1.245, -0.40)]
        mb.extrude(sec, -2.35, 2.35, M['skirt'], False, True, True)
        for i in range(1, 4): mb.box((-2.35 + 4.7 * i / 4 - 0.002, s * 1.255 - 0.02, -0.69), (-2.35 + 4.7 * i / 4 + 0.002, s * 1.255 + 0.02, -0.41), M['seam'])
    return mb

def _bellows(M):
    """half of the open walk-through at the -x end: corrugated rubber nearly as wide as the car, a floor plate, a coupler bar"""
    mb = MB(); n = 6; d = (CAR_PITCH - CAR_L) / 2 + 0.15; zc = 1.12; base = _rrect(0, zc, 1.14, 1.20, 0.32, 4)
    def ring(k):
        s = 1.0 if k % 2 == 0 else 0.93
        return [(X_REAR - d * k / n, y * s, zc + (z - zc) * s) for y, z in base]
    for k in range(n):
        a, b = ring(k), ring(k + 1)
        for i in range(len(base)):
            j = (i + 1) % len(base); mb.face((a[i], a[j], b[j], b[i]), M['bellows'], True)
    mb.box((X_REAR - d, -0.70, FLOOR_Z - 0.03), (X_REAR + 0.02, 0.70, FLOOR_Z - 0.001), M['tread'])
    for sy in (-1, 1): mb.box((X_REAR - d, sy * 0.70 - 0.01, FLOOR_Z), (X_REAR, sy * 0.70 + 0.01, FLOOR_Z + 1.98), M['liner2'])   # inner side panels of the gangway
    mb.box((X_REAR - d, -0.70, FLOOR_Z + 1.97), (X_REAR, 0.70, FLOOR_Z + 1.99), M['liner2'])
    mb.cyl((X_REAR + 0.4, 0, -0.52), (X_REAR - d, 0, -0.52), 0.07, M['under'], 12)
    return mb

def _endcap(M):
    """a single car has no neighbour to walk through to: a flush panel closes the gangway opening at its rear
    (outside in the underframe colour, lined inside) instead of half a bellows open to the track"""
    mb = MB(); gw, gz = 0.68, FLOOR_Z + 1.98
    mb.box((X_REAR - 0.004, -gw - 0.03, FLOOR_Z - 0.02), (X_REAR + 0.02, gw + 0.03, gz + 0.03), M['skirt'])
    mb.box((X_REAR + 0.02, -gw, FLOOR_Z), (X_REAR + 0.058, gw, gz), M['liner2'])
    mb.cyl((X_REAR + 0.4, 0, -0.52), (X_REAR - 0.2, 0, -0.52), 0.07, M['under'], 12)
    return mb

def _roofgear(M, kind):
    """two low air-conditioning pods and an antenna fin"""
    mb = MB()
    for cx, lx in ((-2.6, 2.4), (2.4, 2.4)):
        mb.rbox((lx, 1.5, 0.26), (cx, 0, ROOF_Z + 0.0), M['gear'], 0.07, 3)
        for s in (-1, 1): mb.box((cx - lx / 2 + 0.2, s * 0.752 - 0.003, ROOF_Z - 0.06), (cx + lx / 2 - 0.2, s * 0.752 + 0.003, ROOF_Z + 0.06), M['seam'])
        for dx in (-lx / 4, lx / 4): mb.cyl((cx + dx, 0, ROOF_Z + 0.125), (cx + dx, 0, ROOF_Z + 0.136), 0.36, M['seam'], 20)
    mb.rbox((0.3, 0.05, 0.14), (0.0, 0, ROOF_Z + 0.05), M['gear'], 0.02)
    return mb

def _nose_depth(z):
    zt = FLOOR_Z + U_TOP * CA
    if z <= 0.8: return NOSE_D
    if z <= zt: return NOSE_D - 0.40 * ((z - 0.8) / (zt - 0.8)) ** 1.6      # the windscreen leans back, a little more towards the top
    t = min(1.0, (z - zt) / (ROOF_Z - zt)); return (NOSE_D - 0.44) * (1 - t) ** 0.7 + 0.04
NOSE_N = 3.0; NOSE_A = 20
def _nose_pt(a, y, z):
    e = 2 / NOSE_N
    return Vector((X_N0 + _nose_depth(z) * math.sin(a) ** e, y * math.cos(a) ** e, z))
def _nose(M):
    """the driverless front: the car's own section swept round a blunt rounded plan, the upper half one big dark
    windscreen that leans back and wraps round the corners, the stripe carried round under it, a shelf inside"""
    mb = MB(); op0, ok0 = _outer_half(); na = NOSE_A; op, ok = [], []
    for j, k in enumerate(ok0):      # finer rows than the body needs, so the curved glass mirrors the hall lights smoothly
        n = max(1, int(math.ceil((Vector(op0[j + 1]) - Vector(op0[j])).length / 0.13)))
        for i in range(n): op.append((op0[j][0] + (op0[j + 1][0] - op0[j][0]) * i / n, op0[j][1] + (op0[j + 1][1] - op0[j][1]) * i / n)); ok.append(k)
    op.append(op0[-1])
    glass = ('bandz', 'fascia_lo', 'fascia')
    for sgn in (1, -1):
        for j, k in enumerate(ok):
            for i in range(na):
                a0, a1 = math.pi / 2 * i / na, math.pi / 2 * (i + 1) / na
                q = [_nose_pt(a0, sgn * op[j][0], op[j][1]), _nose_pt(a1, sgn * op[j][0], op[j][1]), _nose_pt(a1, sgn * op[j + 1][0], op[j + 1][1]), _nose_pt(a0, sgn * op[j + 1][0], op[j + 1][1])]
                if k in glass: m = M['wind'] if i >= 3 else M['band']
                elif k == 'stripe': m = M['stripe']
                elif k == 'roof': m = M['roof'] if i < 3 else M['paint']
                else: m = M['paint']
                if (q[0] - q[1]).length < 1e-6 and (q[2] - q[3]).length < 1e-6: continue
                mb.face(q, m, True)
    def ringz(j, inset=0.0):
        y, z = op[j]; pts = [_nose_pt(math.pi / 2 * i / na, y, z) for i in range(na + 1)]
        pts += [Vector((p.x, -p.y, p.z)) for p in reversed(pts[:-1])]
        if inset: pts = [Vector((X_N0 + (p.x - X_N0) * (1 - inset), p.y * (1 - inset * 0.5), p.z)) for p in pts]
        return pts
    mb.face(ringz(0), M['under'])                                                      # closed underneath
    jb = ok.index('bandz')
    mb.face(list(reversed(ringz(jb, 0.02))), M['seam'])                                # the shelf under the windscreen
    mb.box((X_N0 + 0.50, -1.08, FLOOR_Z), (X_N0 + 0.52, 1.08, op[jb][1]), M['liner2'])   # and the panel that closes the space under it
    # frit border and a centre wiper on the glass
    zt = FLOOR_Z + U_TOP * CA
    p0 = _nose_pt(math.pi / 2, 0, op[jb][1] + 0.05) + Vector((0.012, 0, 0)); p1 = _nose_pt(math.pi / 2, 0, op[jb][1] + 0.62) + Vector((0.012, 0.0, 0))
    mb.cyl(p0, p1, 0.011, M['rubber'], 8); mb.rbox((0.03, 0.07, 0.05), p0, M['rubber'], 0.01)
    # coupler under the front, behind a small hatch seam
    mb.cyl((X_N0 + 0.2, 0, -0.52), (X_N0 + NOSE_D + 0.06, 0, -0.52), 0.075, M['under'], 12); mb.rbox((0.16, 0.3, 0.26), (X_N0 + NOSE_D + 0.08, 0, -0.52), M['under'], 0.04)
    return mb

def _lamps(M):
    """a slim lamp bar low on each front corner: white outboard, red inboard. Material slots: 0 housing, 1 head lens,
    2 tail lens (the last car swaps 1 and 2 to show red). Returns the builder and the two lamp positions."""
    mb = MB(); mb.slot(M['seam']); mb.slot(M['head_on']); mb.slot(M['tail_off']); spots = {}
    z = 0.50; yb = HW
    def surf(a): return _nose_pt(a, yb, z)
    for sy in (-1, 1):
        a = math.radians(58); p = surf(a); t = (surf(a + 0.01) - surf(a - 0.01)).normalized(); nr = t.cross(Vector((0, 0, 1))).normalized()
        if nr.x < 0: nr = -nr
        p = Vector((p.x, sy * p.y, p.z)); nr = Vector((nr.x, sy * nr.y, nr.z)); ta = Vector((0, 0, 1)).cross(nr).normalized(); b = nr.cross(ta)
        R = Matrix((ta, b, nr)).transposed()
        mb.rbox((0.46, 0.10, 0.06), p - nr * 0.012, M['seam'], 0.025, 2, rot=R)
        mb.rbox((0.25, 0.06, 0.012), p + ta * (sy * 0.09) + nr * 0.02, M['head_on'], 0.005, 1, rot=R)
        mb.rbox((0.12, 0.05, 0.012), p + ta * (sy * -0.13) + nr * 0.02, M['tail_off'], 0.005, 1, rot=R)
        spots[sy] = p + ta * (sy * 0.10) + nr * 0.03
    return mb, spots


# ---------------------------------------------------------------- the train
def build_train(name, cars=2, origin=None, **style):
    """a metro train of `cars` cars. Same placement as metro.build_train: the root sits at metro.SO (or `origin`),
    car 1 is centred on x = 0 with its front to +x, the next cars follow at -CAR_PITCH, the platform is on the -y side.
    Returns T like the kit: root, doors = [(left leaf, right leaf, door x)] for the platform-side doors (the leaves
    hang on the root and slide along x, so metro.pose_train and lkit.pose_train move them as they are), plus
    metrox = 1, o, cars, lights, mats, lamp, tris."""
    if origin is None:
        import metro; origin = metro.SO
    st = dict(STYLE); st.update(style)
    o = Vector(origin); root = _obj(name, None, None, o)
    M = _materials(root, st)
    T = dict(root=root, o=o.copy(), doors=[], cars=[], lights=[], mats=M, style=st, metrox=1)
    D = {}
    def part(key, fn, nm, parent, loc=(0, 0, 0), rz=0.0):
        if key not in D:
            ob = fn().make(nm, parent, loc, rz); D[key] = ob.data; return ob
        return _obj(nm, D[key], parent, loc, rz)
    H = CEIL_Z - FLOOR_Z
    for c in range(cars):
        last = cars > 1 and c == cars - 1
        kind = 'cab' if (c == 0 or last) else 'mid'
        cx = -c * CAR_PITCH
        car = _obj('mtr_car%d' % (c + 1), None, root, (cx, 0, 0), math.pi if last else 0.0); T['cars'].append(car)
        part('shell_' + kind, lambda: _shell(M, kind), 'mtr_shell', car)
        def floor():
            fl = MB(); fl.box((X_REAR, -(HW - T_WALL), 0.0), ((X_N0 if kind == 'cab' else -X_REAR), HW - T_WALL, FLOOR_Z), M['floor'])
            if kind == 'cab': fl.box((X_N0, -1.0, 0.0), (X_N0 + 0.55, 1.0, FLOOR_Z), M['floor'])
            return fl
        part('floor_' + kind, floor, 'mtr_floor', car)
        part('inner_' + kind, lambda: _interior(M, kind), 'mtr_inner', car)
        part('under_' + kind, lambda: _under(M, kind), 'mtr_underframe', car)
        part('roof', lambda: _roofgear(M, kind), 'mtr_roofgear', car)
        if cars > 1: part('bel', lambda: _bellows(M), 'mtr_bellows', car)
        else: part('endcap', lambda: _endcap(M), 'mtr_endcap', car)      # one car alone: nothing to walk through to
        if kind == 'mid': part('bel', lambda: _bellows(M), 'mtr_bellows', car, rz=math.pi)
        for bx in (-BOGIE_X, BOGIE_X): part('bogie', lambda: _tr._bogie(M), 'mtr_bogie', car, (bx, 0, RAIL_Z - _tr.RAIL_Z))
        for x0, x1, typ in _layout(kind):
            if typ != 'win': continue
            bay = round(x1 - x0, 4)
            for rz in (0.0, math.pi): part('win%.2f' % bay, lambda: _window(M, bay), 'mtr_window', car, ((x0 + x1) / 2, 0, 0), rz)
        if kind == 'cab':
            part('nose', lambda: _nose(M), 'mtr_nose', car)
            if 'lamps' not in D:
                lm, spots = _lamps(M); T['lamp'] = tuple(spots[-1])
            lo = part('lamps', lambda: lm, 'mtr_lamps', car)
            if last:      # the tail: red on, white off
                for i, m in ((1, M['head_off']), (2, M['tail_on'])):
                    lo.material_slots[i].link = 'OBJECT'; lo.material_slots[i].material = m
            elif st['head_w'] > 0:      # the beam on the track ahead
                ld = bpy.data.lights.new('mtr_beam', 'SPOT'); ld.energy = st['head_w']; ld.color = (1.0, 0.96, 0.9); ld.spot_size = math.radians(70); ld.spot_blend = 0.8; ld.shadow_soft_size = 0.1
                lb = _obj('mtr_beam', ld, car, (X_N0 + NOSE_D + 0.1, 0, 0.5)); lb.rotation_euler = (0, math.radians(-78), 0); T['lights'].append(lb)
        # seats: a long side bench under the two big windows and a short one at each end, both sides
        for rz, sy in ((0.0, 1), (math.pi, -1)):
            part('bench8', lambda: _bench(M, 8), 'mtr_bench', car, (0.0, sy * WI, FLOOR_Z), rz)
            for ex in (-(ENDW[0] + ENDW[1]) / 2, (ENDW[0] + ENDW[1]) / 2):
                if kind == 'cab' and ex > 0: continue                    # the front stays open: standing room at the windscreen
                part('bench2', lambda: _bench(M, 2, 0.40), 'mtr_bench', car, (ex, sy * WI, FLOOR_Z), rz)
            for dx in DOORS_X:
                for s in (-1, 1): part('screen', lambda: _screen(M, H), 'mtr_screen', car, (dx + s * (DOOR_A + 0.10), sy * WI, FLOOR_Z), rz)
            part('rail', lambda: _grabrail(M, 3.6, 0.22), 'mtr_grabrail', car, (0.0, sy * 0.62, CEIL_Z))
        for px in (-1.3, 0.0, 1.3): part('pole', lambda: _pole(M, H), 'mtr_pole', car, (px, 0.0, FLOOR_Z))
        if kind == 'cab': part('pole', lambda: _pole(M, H), 'mtr_pole', car, (X_N0 - 0.75, 0.0, FLOOR_Z))
        # doors: frame and sill on both sides; the far side's leaves are fixed, the platform side's hang on the root
        for dx in DOORS_X:
            for rz in (0.0, math.pi):
                part('dframe', lambda: _dframe(M), 'mtr_doorframe', car, (dx, 0, 0), rz)
                part('sill', lambda: _sill(M), 'mtr_step', car, (dx, 0, 0), rz)
                sd = -1 if rz == 0.0 else 1
                if (sd == -1) != last:      # this side faces the platform (-y in the world)
                    wx = cx + (-dx if last else dx)
                    l = part('leafL', lambda: _leaf(M, -1), 'mtr_leaf', root, (wx - LEAF_W / 2, 0, 0))
                    r = part('leafR', lambda: _leaf(M, 1), 'mtr_leaf', root, (wx + LEAF_W / 2, 0, 0))
                    T['doors'].append((l, r, wx))
                else:                       # the far side: fixed shut (on a turned car that is its own -y side)
                    s_ = -1 if rz else 1
                    part('leafL', lambda: _leaf(M, -1), 'mtr_leaf', car, (dx - s_ * LEAF_W / 2, 0, 0), rz)
                    part('leafR', lambda: _leaf(M, 1), 'mtr_leaf', car, (dx + s_ * LEAF_W / 2, 0, 0), rz)
        # a dim dot display in the fascia over the two big windows, both sides (no text)
        for rz in (0.0, math.pi):
            def dest():
                dm = MB(); dm.box((-0.42, -0.004, -0.06), (0.42, 0.004, 0.06), M['seam']); dm.face(((-0.4, -0.0045, -0.045), (0.4, -0.0045, -0.045), (0.4, -0.0045, 0.045), (-0.4, -0.0045, 0.045)), M['display'])
                return dm
            p = sp(0.0, (U_DOOR + U_TOP) / 2 + 0.01, 0.004, -1)
            dd = part('dest', dest, 'mtr_dest', car, (0.0, p[1] if rz == 0.0 else -p[1], p[2]), rz); dd.rotation_euler.x = -LEAN if rz == 0.0 else -LEAN
        # light: one long ceiling light per car (it casts shadows and can only leave through glass and open doors)
        ld = bpy.data.lights.new('mtr_light', 'AREA'); ld.shape = 'RECTANGLE'
        x0, x1 = X_REAR + 0.3, (X_N0 if kind == 'cab' else -X_REAR) - 0.2
        ld.size = x1 - x0; ld.size_y = 0.6; ld.energy = st['light_w']; ld.color = st['light'][:3]
        try: ld.use_shadow = True
        except Exception: pass
        T['lights'].append(_obj('mtr_light', ld, car, ((x0 + x1) / 2, 0, CEIL_Z - 0.03)))
    T['doors'] = _kit_order(T['doors'])
    T['tris'] = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in _kids(root) if ob.type == 'MESH')
    pose_train(T, 0.0, 0.0)
    return T

def _kit_order(doors):
    """the kit lists the doors car by car (car 1 first), each car from its -3.4 door to its +3.4 door"""
    def key(d):
        c = int(round((DOORS_X[1] - d[2]) / CAR_PITCH - 0.25)); return (max(0, c), d[2])
    return sorted(doors, key=key)

def pose_train(T, x, door=0.0):
    """same as metro.pose_train: x along the track from the origin; door 0 = shut .. 1 = open (each leaf slides 0.62 m)"""
    T['root'].location = T['o'] + Vector((x, 0, 0))
    d = max(0.0, min(1.0, door))
    for (l, r, cx) in T['doors']:
        l.location.x = cx - LEAF_W / 2 - d * DOOR_SLIDE; r.location.x = cx + LEAF_W / 2 + d * DOOR_SLIDE


# ---------------------------------------------------------------- the cut-open carriage
CA_FLOOR = 0.45                   # floor top, as metro.build_carriage
CA_W = 1.17                       # the far wall's inside face (the kit wall: centre 1.22, 0.1 thick)
CA_H = 2.30                       # floor to ceiling (the kit poles are 2.3 m)
CA_L = 13.2                       # the kit carriage is 10 m of seats; this one adds a door bay at each end
CA_DOOR = 5.75                    # door centres on the far wall
CA_CUT = -0.35                    # the ceiling stops here: the near side is open for the cameras

def build_carriage(IO, **style):
    """the cut-open carriage at IO, a stand-in for metro.build_carriage: same root, floor height (0.45), seat line
    (seat top 0.87, seats y 0.60..1.10 against the far wall, x -4.7..4.7), poles (x -2.4, 0, 2.4 on the centre line),
    overhead rail (y 0.4, z 2.65), low near wall. New: the far wall with four windows and glass, moulded seats, a
    ceiling over the far half (the near half stays open for cameras and light), a door bay with shut doors at each end
    of the seats (where the kit had its end walls), end walls with an open gangway, a tunnel wall outside.
    Returns C with root, shake and tdash (lkit.pose_metro_car uses them), plus lights, mats, tris."""
    st = dict(STYLE); st.update(style)
    root = _obj('Carriage', None, None, Vector(IO)); C = {'root': root, 'style': st, 'lights': []}
    sh = _obj('CarShake', None, root, (0, 0, 0)); C['shake'] = sh
    M = _materials(root, st, 'mtc_'); C['mats'] = M
    M['tunnel'] = _backdrop('mtc_tunnel', (0.004, 0.004, 0.0045), (0.016, 0.0155, 0.015)); M['tcable'] = _backdrop('mtc_tunnelcable', (0.0015, 0.0015, 0.0015), (0.003, 0.003, 0.003))
    M['tlight'] = _pbr('mtc_tunnellight', (1, 1, 1), 0.3, emit=(0.86, 0.95, 1.0), es=14.0)
    F, W, H, L2 = CA_FLOOR, CA_W, CA_H, CA_L / 2; ZC = F + H; WO = W + 0.10
    def P(x, u, w): return (x, WO + w, F + u)                     # the far wall's plane: u up from the floor, w outwards
    # floor and under-body (the kit's sizes, longer)
    fl = MB(); fl.box((-L2, -1.25, F - 0.2), (L2, 1.25, F), M['floor']); fl.make('mtc_floor', sh)
    mb = MB()
    mb.box((-L2 - 0.025, -1.275, F - 0.65), (L2 + 0.025, 1.275, F - 0.15), M['paint'])
    for dx in (-CA_DOOR, CA_DOOR): mb.box((dx - DOOR_A, W - 0.13, F), (dx + DOOR_A, W, F + 0.0015), M['contrast'])       # contrast strip at the doors
    for dx in (-CA_DOOR, CA_DOOR): mb.box((dx - DOOR_A, W, F - 0.002), (dx + DOOR_A, WO + 0.02, F + 0.001), M['tread'])   # sill in the doorway
    # far wall: lower panels, window bays, door openings, the strip over the windows
    u0, u1 = 0.90, 1.88; bays = [(-4.8, -2.4), (-2.4, 0.0), (0.0, 2.4), (2.4, 4.8)]
    iv = [(-L2, -CA_DOOR - DOOR_A, 'solid'), (-CA_DOOR - DOOR_A, -CA_DOOR + DOOR_A, 'door'), (-CA_DOOR + DOOR_A, -4.8, 'solid')] + [(a, b, 'win') for a, b in bays] + \
         [(4.8, CA_DOOR - DOOR_A, 'solid'), (CA_DOOR - DOOR_A, CA_DOOR + DOOR_A, 'door'), (CA_DOOR + DOOR_A, L2, 'solid')]
    def quad(x0, x1, a, b, w, m): mb.face((P(x0, a, w), P(x1, a, w), P(x1, b, w), P(x0, b, w)), m)
    for x0, x1, typ in iv:
        if typ == 'door':
            quad(x0, x1, DOOR_H, H, -0.10, M['liner']); quad(x0, x1, DOOR_H, H + 0.2, 0.0, M['paint'])
            for xx in (x0, x1): mb.face((P(xx, 0, 0), P(xx, DOOR_H, 0), P(xx, DOOR_H, -0.10), P(xx, 0, -0.10)), M['trim'])
            mb.face((P(x0, DOOR_H, 0), P(x1, DOOR_H, 0), P(x1, DOOR_H, -0.10), P(x0, DOOR_H, -0.10)), M['trim'])
            continue
        quad(x0, x1, 0.0, u0, -0.10, M['liner2']); quad(x0, x1, u1, H, -0.10, M['liner'])
        quad(x0, x1, -0.2, u0, 0.0, M['paint']); quad(x0, x1, u1, H + 0.2, 0.0, M['paint'])
        if typ == 'win': _winpanel(mb, P, M, x0, x1, u0, u1, (x0 + x1) / 2, (u0 + u1) / 2, (x1 - x0) / 2 - 0.11, 0.41, 0.10, 0.10, M['band'], M['liner'])
        else:
            quad(x0, x1, u0, u1, -0.10, M['liner']); quad(x0, x1, u0, u1, 0.0, M['band'])
        mb.box((x0, W - 0.0012, F + u0 - 0.002), (x1, W, F + u0 + 0.002), M['seam'])                 # the waist seam
    for a, b in bays[1:]: mb.box((a - 0.0015, W - 0.0012, F), (a + 0.0015, W, F + H), M['seam'])     # panel seams between the bays
    # ceiling over the far half, the roof skin above it, the cut edge
    mb.box((-L2, CA_CUT, ZC), (L2, W, ZC + 0.03), M['liner'])
    mb.box((-L2, CA_CUT, ZC + 0.03), (L2, WO, ZC + 0.2), M['roof'])
    mb.box((-L2, CA_CUT - 0.004, ZC - 0.004), (L2, CA_CUT, ZC + 0.2), M['seam'])
    for i in range(5):      # the cove where wall meets ceiling
        a0, a1 = math.pi / 2 * i / 5, math.pi / 2 * (i + 1) / 5; r = 0.09
        mb.face(((-L2, W - r + r * math.cos(a0), ZC - r + r * math.sin(a0)), (L2, W - r + r * math.cos(a0), ZC - r + r * math.sin(a0)),
                 (L2, W - r + r * math.cos(a1), ZC - r + r * math.sin(a1)), (-L2, W - r + r * math.cos(a1), ZC - r + r * math.sin(a1))), M['liner'], True)
    # the low near wall (the kit's size), with a capping
    mb.box((-L2, -1.27, F - 0.03), (L2, -1.17, F + 0.37), M['paint'])
    mb.box((-L2, -1.275, F + 0.37), (L2, -1.165, F + 0.385), M['trim'])
    # end walls with the open gangway and a dark stub of bellows behind
    gw, gz = 0.68, F + 1.98
    for s in (-1, 1):
        xe = s * L2; xa, xb = min(xe, xe - s * 0.06), max(xe, xe - s * 0.06)
        mb.box((xa, gw, F), (xb, W, ZC), M['liner2']); mb.box((xa, -1.17, F), (xb, -gw, ZC), M['liner2']); mb.box((xa, -gw, gz), (xb, gw, ZC), M['liner2'])
        for sy in (-1, 1): mb.box((xa - 0.004, sy * gw - 0.012, F), (xb + 0.004, sy * gw + 0.012, gz), M['trim'])
        mb.box((xa - 0.004, -gw, gz - 0.012), (xb + 0.004, gw, gz + 0.012), M['trim'])
        x0, x1 = sorted((xe, xe + s * 0.55))
        mb.box((x0, -gw - 0.02, F - 0.03), (x1, gw + 0.02, F), M['tread'])
        for sy in (-1, 1): mb.box((x0, sy * (gw + 0.02) - 0.01, F), (x1, sy * (gw + 0.02) + 0.01, gz + 0.02), M['bellows'])
        mb.box((x0, -gw - 0.02, gz + 0.01), (x1, gw + 0.02, gz + 0.03), M['bellows'])
        mb.box((xe + s * 0.54, -gw - 0.02, F), (xe + s * 0.56, gw + 0.02, gz + 0.02), M['seam'])
    # door gear covers over the doors, with a dim status strip
    for dx in (-CA_DOOR, CA_DOOR):
        mb.box((dx - DOOR_A - 0.06, W - 0.07, F + DOOR_H + 0.02), (dx + DOOR_A + 0.06, W, F + DOOR_H + 0.15), M['liner2'])
        mb.box((dx - 0.06, W - 0.073, F + DOOR_H + 0.07), (dx + 0.06, W - 0.07, F + DOOR_H + 0.10), M['status'])
    mb.make('mtc_shell', sh)
    ck = _ceilkit(M, -L2 + 0.1, L2 - 0.1, (0.78,), (-0.08, 0.18), ZC, 1.2, CA_CUT, W - 0.09); ck.make('mtc_ceiling', sh)
    # benches on the kit's seat line: four of five seats, centred where the kit's four benches were
    D = {}
    def part(key, fn, nm, loc, rz=0.0):
        if key not in D:
            ob = fn().make(nm, sh, loc, rz); D[key] = ob.data; return ob
        return _obj(nm, D[key], sh, loc, rz)
    for sx in (-3.6, -1.2, 1.2, 3.6): part('bench', lambda: _bench(M, 5, 0.44), 'mtc_bench', (sx, W, F))
    for sx in (-4.8, 4.8): part('screen', lambda: _screen(M, H), 'mtc_screen', (sx, W, F))
    for px in (-2.4, 0.0, 2.4): part('pole', lambda: _pole(M, H, st['pole_r']), 'mtc_pole', (px, 0.0, F))          # the kit's three poles
    part('rail', lambda: _grabrail(M, 9.0, ZC - 2.65, 0.02), 'mtc_grabrail', (0.0, 0.4, ZC))                         # the kit's rail: y 0.4, z 2.65
    for dx in (-CA_DOOR, CA_DOOR):       # shut doors seen from inside: the train's own leaves, hung outside the wall
        for key, sgn, ox in (('leafR', 1, -LEAF_W / 2), ('leafL', -1, LEAF_W / 2)):
            part(key, lambda: _leaf(M, sgn), 'mtc_leaf', (dx + ox, WO + 0.012 - (HW + 0.012), F - FLOOR_Z), math.pi)
    # a dim dot display under the ceiling at each end wall (no text)
    for s in (-1, 1):
        def disp():
            dm = MB(); dm.box((-0.36, -0.02, -0.07), (0.36, 0.02, 0.07), M['seam']); dm.face(((-0.34, -0.0205, -0.05), (0.34, -0.0205, -0.05), (0.34, -0.0205, 0.05), (-0.34, -0.0205, 0.05)), M['display'])
            return dm
        d = part('disp', disp, 'mtc_display', (s * (L2 - 0.09), 0.25, ZC - 0.17), -s * math.pi / 2)
    # lights: one under the ceiling (shadows), a soft one through the open side, the kit's cool fill
    def area(nm, loc, w, col, sx, sy, shadow, aim=None):
        ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy; ld.energy = w; ld.color = col
        try: ld.use_shadow = shadow
        except Exception: pass
        ob = _obj(nm, ld, root, loc)
        if aim is not None: ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        C['lights'].append(ob); return ob
    area('mtc_key', (0, 0.62, ZC - 0.04), st['car_w'], st['light'][:3], CA_L - 1.0, 0.7, True)
    area('mtc_open', (0, -1.7, 3.7), st['car_open_w'], (1.0, 0.92, 0.8), 8.0, 1.6, True, aim=(0, 0.4, 1.2))
    area('mtc_fill', (3, -6, 3), st['car_fill_w'], (0.6, 0.8, 1.0), 5.0, 5.0, False, aim=(0, 0, 1))
    # the tunnel: track bed (the kit's), a wall with cable runs beyond the far windows, lights rushing past
    tn = MB(); tn.box((-40, -8, -0.72), (40, 8, -0.52), M['tunnel']); tn.box((-40, 3.1, -0.6), (40, 3.3, 5.0), M['tunnel'])
    for z, r in ((1.05, 0.04), (1.2, 0.03), (2.55, 0.05)): tn.cyl((-40, 3.06, z), (40, 3.06, z), r, M['tcable'], 8, False)
    tn.make('mtc_tunnel', root)
    C['tdash'] = []
    td = MB(); td.box((-0.4, -0.05, -0.03), (0.4, 0.05, 0.03), M['tlight']); tdo = td.make('mtc_tl0', root, (0, 2.6, 1.6)); C['tdash'].append(tdo)
    for i in range(1, 8): C['tdash'].append(_obj('mtc_tl%d' % i, tdo.data, root, (0, 2.6, 1.6)))
    C['tris'] = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in _kids(root) if ob.type == 'MESH')
    return C
