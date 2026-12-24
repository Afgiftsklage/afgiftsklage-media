# long/01-check-ind-da/blender/sets_da.py: the set look for the Danish long video (DA_SETS=1, the default; DA_SETS=0 =
# the kit sets as before). build_da() calls apply() once, after the kit (pipeline3d/longform/lkit.py, lf.py, rail.py) has
# built the sets and before look.finish() turns the kit materials physical.
#
# Why (Mads, 22 Dec 2026: "the animations, cuts and editing can be widely improved"): next to the real people the lkit
# sets read as toys: blue box seats, one flat floor colour, plain walls and ceiling, flat platforms. This dresses them
# with the ideas of pipeline3d/blender/cabin.py (main's modelled seats for the GLB bus, LOOK.md "A better bus cabin"):
# a modelled seat in moquette, a worn vinyl floor, panel seams, window frames, poles with flanges; stone and tactile
# paving and panelled walls on the metro platform; paving, a tactile line and living greens at the country halt.
#
# Hard rule: NOTHING anyone touches moves. Every new seat lies inside the old seat box and back box it replaces
# (checked at build: envelope()); seat and back heights, poles, doors and readers stay where they were. All other new
# geometry sits in a wall plane, on the ceiling or out of every walk path. No new lights. In a check run (HANDCHECK=1
# or SETCHECK=1) every posed frame also tests every real person's skin and clothes against every new mesh: a vertex
# inside a new part that was not already inside the old box it replaced is an error ("SETCLIP <person> <part>").
import os, sys, math
import bpy
from mathutils import Vector, Matrix
import kit
from kit import srgb, box, cyl, empty, link, smooth

ON = os.environ.get('DA_SETS', '1') != '0'
_PR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'pipeline3d', 'props')
if _PR not in sys.path: sys.path.insert(0, _PR)          # props.py (materials), also when DA_PROPS=0
NEW = []          # [(object, [old objects whose union it must stay inside] or [])]: what the clip check looks at
LOGD = {}

# ------------------------------------------------------------------ small node helpers
def _mat(name, col, rough=0.5, metal=0.0, coat=0.0, sheen=0.0):
    import look
    m = bpy.data.materials.new(name); nt, b = look._fresh(m); m['afk_pro'] = 1
    b.inputs['Base Color'].default_value = (*col[:3], 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.08
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    return m, nt, b
def _n(nt, kind, **inp):
    n = nt.nodes.new(kind)
    for k, v in inp.items(): n.inputs[k].default_value = v
    return n
def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]
def _band(nt, s, lo, hi):
    """1 where lo < s < hi"""
    return _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', s, lo), _math(nt, 'LESS_THAN', s, hi))
def _mix(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend; n.clamp_factor = True
    for sock, x in ((n.inputs['Factor'], fac), (n.inputs['A'], a), (n.inputs['B'], b)):
        if isinstance(x, (int, float)): sock.default_value = x
        elif isinstance(x, tuple): sock.default_value = (*x[:3], 1)
        else: nt.links.new(x, sock)
    return n.outputs['Result']
def _mixf(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'FLOAT'; n.clamp_factor = True
    for sock, x in ((n.inputs['Factor'], fac), (n.inputs['A'], a), (n.inputs['B'], b)):
        if isinstance(x, (int, float)): sock.default_value = x
        else: nt.links.new(x, sock)
    return n.outputs['Result']
def _xyz(nt, space='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs[space], sp.inputs[0])
    return tc, sp
def _noise(nt, vec, scale, detail=4.0):
    n = _n(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail); nt.links.new(vec, n.inputs['Vector']); return n.outputs['Fac']
def _range(nt, v, f0, f1, t0, t1):
    n = _n(nt, 'ShaderNodeMapRange', **{'From Min': f0, 'From Max': f1, 'To Min': t0, 'To Max': t1}); nt.links.new(v, n.inputs['Value']); return n.outputs[0]
def _bump(nt, b, h, strength, dist=0.001, normal=None):
    bp = _n(nt, 'ShaderNodeBump', Strength=strength, Distance=dist); nt.links.new(h, bp.inputs['Height'])
    if normal is not None: nt.links.new(normal, bp.inputs['Normal'])
    nt.links.new(bp.outputs[0], b.inputs['Normal']); return bp.outputs[0]
def _plane2(nt, sp, a, b_):
    """a 2D vector (a, b_, 0) from two separated axes (for brick / panel patterns on walls)"""
    c = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sp.outputs[a], c.inputs[0]); nt.links.new(sp.outputs[b_], c.inputs[1]); return c.outputs[0]
def _seams(nt, coord, period, width):
    """1 on a thin line every `period` metres along a float coordinate"""
    fr = _math(nt, 'FRACT', _math(nt, 'DIVIDE', coord, period))
    return _math(nt, 'MAXIMUM', _math(nt, 'LESS_THAN', fr, width / period), _math(nt, 'GREATER_THAN', fr, 1.0 - width / period))

def _reg(o, env=()):
    o['da_new'] = 1; NEW.append((o, list(env))); return o
def _apply_mods(o):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; return o
PEND = []
def rb(name, size, loc, m_, bevel, rot=None, segs=3):
    """a rounded box; its bevel is applied later in one go (flush()), so copies share one mesh"""
    o = box(name, size, loc, m_, None, bevel=bevel, rot=rot)
    if bevel: o.modifiers['bev'].segments = segs; PEND.append(o)
    return o
def flush():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in PEND:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    PEND.clear()

# ------------------------------------------------------------------ materials
def bus_floor(name='da_busfloor', door=(-0.66, 0.31, -1.13, -1.05)):
    """vinyl bus floor: dark blue-grey with light flecks, low grime, rougher where nobody walks, a polished aisle and the
    yellow line at the doorway (a mask in the shader, so there is nothing a foot can catch on)"""
    m, nt, b = _mat(name, (0.052, 0.06, 0.074), 0.5)
    tc, sp = _xyz(nt)
    vo = _n(nt, 'ShaderNodeTexVoronoi', Scale=330.0); nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    sc = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vo.outputs['Color'], sc.inputs[0])
    fl1 = _math(nt, 'GREATER_THAN', sc.outputs['Red'], 0.93); fl2 = _math(nt, 'LESS_THAN', sc.outputs['Red'], 0.05)
    g = _range(nt, _noise(nt, tc.outputs['Object'], 1.3, 8.0), 0.3, 0.7, 0.72, 1.06)
    col = _mix(nt, 1.0, (0.052, 0.06, 0.074), g, 'MULTIPLY')
    col = _mix(nt, _math(nt, 'MULTIPLY', fl1, 0.6), col, (0.15, 0.16, 0.165))      # fine flecks, only a little lighter
    col = _mix(nt, _math(nt, 'MULTIPLY', fl2, 0.5), col, (0.07, 0.12, 0.13))
    # the yellow line across the doorway (in_floor local: the door opening is x -0.70..0.35 on the near side y = -1.15)
    door = _math(nt, 'MULTIPLY', _band(nt, sp.outputs['X'], door[0], door[1]), _band(nt, sp.outputs['Y'], door[2], door[3]))
    col = _mix(nt, door, col, srgb('#d3a316'))
    nt.links.new(col, b.inputs['Base Color'])
    aisle = _math(nt, 'LESS_THAN', _math(nt, 'ABSOLUTE', sp.outputs['Y']), 0.4)
    rr = _range(nt, _noise(nt, tc.outputs['Object'], 2.6, 6.0), 0.35, 0.68, 0.36, 0.62)
    nt.links.new(_mixf(nt, _math(nt, 'MULTIPLY', aisle, 0.55), rr, 0.26), b.inputs['Roughness'])
    _bump(nt, b, _noise(nt, tc.outputs['Object'], 900.0, 2.0), 0.12, 0.0005)
    return m
def wall_panel(name, col, seam_period=None, seam_axis='X', seam_w=0.004, rough=(0.38, 0.6), grime=0.08):
    """painted / laminate panel: patchy roughness, a little grime, optional seams every seam_period metres"""
    m, nt, b = _mat(name, col, 0.5)
    tc, sp = _xyz(nt)
    g = _range(nt, _noise(nt, tc.outputs['Object'], 2.2, 7.0), 0.3, 0.7, 1.0 - grime, 1.0)
    c = _mix(nt, 1.0, col, g, 'MULTIPLY')
    if seam_period:
        s = _seams(nt, sp.outputs[seam_axis], seam_period, seam_w)
        c = _mix(nt, _math(nt, 'MULTIPLY', s, 0.75), c, (col[0] * 0.45, col[1] * 0.45, col[2] * 0.48))
    nt.links.new(c, b.inputs['Base Color'])
    nt.links.new(_range(nt, _noise(nt, tc.outputs['Object'], 5.0, 5.0), 0.35, 0.68, rough[0], rough[1]), b.inputs['Roughness'])
    _bump(nt, b, _noise(nt, tc.outputs['Object'], 1200.0, 2.0), 0.05, 0.0004)
    return m
def stone_panels(name, col, w=1.2, h=0.6, axes=('X', 'Z'), rough=(0.35, 0.6), mortar=0.006, var=0.12):
    """large wall panels / tiles with joints (Brick Texture on two object axes), each panel a slightly different tone"""
    m, nt, b = _mat(name, col, 0.5)
    tc, sp = _xyz(nt)
    v2 = _plane2(nt, sp, *axes)
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = w; br.inputs['Row Height'].default_value = h
    br.inputs['Mortar Size'].default_value = mortar; br.inputs['Mortar Smooth'].default_value = 0.2
    br.inputs['Color1'].default_value = (*[c * (1 - var) for c in col], 1); br.inputs['Color2'].default_value = (*[min(1, c * (1 + var)) for c in col], 1)
    br.inputs['Mortar'].default_value = (col[0] * 0.4, col[1] * 0.4, col[2] * 0.42, 1)
    nt.links.new(v2, br.inputs['Vector'])
    g = _range(nt, _noise(nt, tc.outputs['Object'], 0.9, 6.0), 0.3, 0.7, 0.86, 1.04)
    nt.links.new(_mix(nt, 1.0, br.outputs['Color'], g, 'MULTIPLY'), b.inputs['Base Color'])
    rr = _range(nt, _noise(nt, tc.outputs['Object'], 3.0, 5.0), 0.35, 0.68, rough[0], rough[1])
    nt.links.new(_mixf(nt, br.outputs['Fac'], rr, 0.8), b.inputs['Roughness'])
    _bump(nt, b, _math(nt, 'SUBTRACT', 1.0, br.outputs['Fac']), 0.25, 0.002)
    return m
def tactile(name, col, pitch=0.06, axes=('X', 'Y')):
    """tactile warning paving: a field of round studs (bump only: the surface stays flat for feet)"""
    m, nt, b = _mat(name, col, 0.55)
    tc, sp = _xyz(nt)
    v2 = _plane2(nt, sp, *axes)
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '2D'; vo.inputs['Scale'].default_value = 1.0 / pitch
    vo.inputs['Randomness'].default_value = 0.0; nt.links.new(v2, vo.inputs['Vector'])
    stud = _math(nt, 'LESS_THAN', vo.outputs['Distance'], 0.32)
    g = _range(nt, _noise(nt, tc.outputs['Object'], 1.5, 6.0), 0.3, 0.7, 0.8, 1.05)
    c = _mix(nt, 1.0, col, g, 'MULTIPLY')
    nt.links.new(_mix(nt, _math(nt, 'MULTIPLY', stud, 0.07), c, (1, 1, 1)), b.inputs['Base Color'])     # the studs a little lighter
    sm = _n(nt, 'ShaderNodeMapRange', **{'From Min': 0.42, 'From Max': 0.2, 'To Min': 0.0, 'To Max': 1.0}); nt.links.new(vo.outputs['Distance'], sm.inputs['Value'])
    _bump(nt, b, sm.outputs[0], 0.5, 0.004)
    nt.links.new(_mixf(nt, stud, 0.62, 0.4), b.inputs['Roughness'])
    return m
def foliage(m, col_a, col_b, scale=2.2, bump=0.6):
    """a living green in place of one flat colour (hedges, tree crowns, grass): leaf clumps in two tones, a deep bump"""
    import look
    nt, b = look._fresh(m); m['afk_pro'] = 1
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = _n(nt, 'ShaderNodeTexVoronoi', Scale=scale * 9.0); nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    nz = _noise(nt, tc.outputs['Object'], scale, 6.0)
    c = _mix(nt, _range(nt, nz, 0.35, 0.65, 0.0, 1.0), col_a, col_b)
    c = _mix(nt, 1.0, c, _range(nt, vo.outputs['Distance'], 0.0, 0.6, 0.85, 1.12), 'MULTIPLY')
    nt.links.new(c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.78; b.inputs['Sheen Weight'].default_value = 0.25
    try: b.inputs['Subsurface Weight'].default_value = 0.08
    except Exception: pass
    _bump(nt, b, vo.outputs['Distance'], bump, 0.03)
    return m

# ------------------------------------------------------------------ the bus interior (lkit.set_bus_inside)
FL = 0.45
def _old_seats(shake):
    """the kit's box seats and backs (dups of 'seat' / 'seatb') under the bus shake, paired by row"""
    seats = [o for o in shake.children if o.type == 'MESH' and o.name.split('.')[0] == 'seat']
    backs = [o for o in shake.children if o.type == 'MESH' and o.name.split('.')[0] == 'seatb']
    pairs = []
    for s in seats:
        bk = min(backs, key=lambda o: (o.location - (s.location + Vector((-0.3, 0, 0.29)))).length)
        pairs.append((s, bk))
    return pairs
def bus_seat_master(M_):
    """one modelled city-bus seat in the old box's own frame (centre of the seat box at (0, 0, 0.66), back box at
    x -0.3): everything stays inside the old seat box (x +-0.26, y +-0.25, z 0.45..0.87) and back box (x -0.36..-0.24,
    z 0.60..1.30), rounded no further out than the old 6 cm / 5 cm bevels.
    39 cm from the backrest to the front edge (24 Dec; it was 50, deeper than our people's thighs are long: with their
    backs at the backrest their shins came down through the cushion)"""
    root = empty('da_seat_master', (0, 0, -80))
    parts = []
    def P(o): o.parent = root; parts.append(o); return o
    z0 = -0.66                                           # the master's z = 0 is the old seat box centre
    P(rb('da_s_pan', (0.405, 0.47, 0.034), (0.0025, 0, 0.785 + z0), M_['shell'], 0.012))
    P(rb('da_s_pad', (0.37, 0.44, 0.072), (0.015, 0, 0.832 + z0), M_['fab'], 0.03, segs=4))       # top at 0.868; front edge at x 0.20
    P(rb('da_s_back', (0.034, 0.47, 0.53), (-0.248, 0, 0.94 + z0), M_['shell'], 0.012, rot=(0, -0.055, 0)))   # leans back 3 deg
    P(rb('da_s_bpad', (0.05, 0.42, 0.42), (-0.215, 0, 0.965 + z0), M_['fab'], 0.022, rot=(0, -0.055, 0), segs=4))
    P(rb('da_s_lip', (0.03, 0.46, 0.05), (-0.26, 0, 1.205 + z0), M_['shell'], 0.012))            # the rounded top rail of the back
    P(cyl('da_s_leg', 0.03, 0.30, (-0.03, 0, 0.62 + z0), M_['steel'], None, verts=16))
    P(rb('da_s_foot', (0.15, 0.10, 0.012), (-0.03, 0, FL + 0.006 + z0), M_['steel'], 0.004))
    P(rb('da_s_brace', (0.16, 0.03, 0.03), (-0.115, 0, 0.72 + z0), M_['steel'], 0.008, rot=(0, 0.6, 0)))      # leg to the back of the pan
    flush()
    return root, parts
def bus_inside(I, M):
    import cabin, props
    shake = I['shake']
    PM = {}
    PM['fab'] = cabin.fabric('da_moquette', srgb('#223d6e'), srgb('#9c8a4a'), srgb('#2f7f8f'))     # muted flecks: they shimmered at 40 %
    PM['shell'] = props.mat('da_shell', '#2a2f36', 0.42, rvar=0.35, rscale=9, bump=0.1, bscale=1400)
    PM['steel'] = props.mat('da_steel', '#80858a', 0.3, metal=1.0, rvar=0.4, rscale=12)
    PM['pole'] = props.mat('da_pole', '#eab51b', 0.3, coat=0.6, coat_rough=0.1, rvar=0.4, rscale=10, smudge=0.4)
    PM['alu'] = props.mat('da_alu', '#9aa0a6', 0.35, metal=1.0, rvar=0.3, rscale=20)
    PM['black'] = props.mat('da_blk', '#15171a', 0.5, rvar=0.3, rscale=9)
    PM['red'] = props.mat('da_red', '#c9302c', 0.38, coat=0.5)
    # 1. seats: the box seats go, a modelled seat sits in each one's place (linked copies, one mesh per part)
    pairs = _old_seats(shake)
    root, parts = bus_seat_master(PM)
    for s, bk in pairs:
        bk.location.x += 0.078      # the seat is shorter than the box was: its back stands that much further forward
        e = empty('da_seat', tuple(s.location), shake)
        for o in parts:
            c = o.copy(); link(c); c.parent = e; c.location = o.location; c.rotation_euler = o.rotation_euler; _reg(c, (s, bk))
        # aisle seat (every seat of this bus is on the aisle): a yellow grab loop on the aisle-side top of the back
        bpy.ops.mesh.primitive_torus_add(major_radius=0.048, minor_radius=0.011, major_segments=28, minor_segments=10)
        h = bpy.context.object; h.name = 'da_s_handle'; smooth(h); h.data.materials.append(PM['pole'])
        h.parent = e; h.rotation_euler = (0, math.radians(90), 0); h.location = (-0.26, -math.copysign(0.13, s.location.y), 1.215 - 0.66)
        _reg(h, (s, bk))
        for o in (s, bk): o.hide_render = True; o.visible_camera = False     # kept in place (the clip check's envelope), never seen
    for o in parts: o.hide_render = True
    # 2. surfaces: floor, walls, ceiling, poles (new materials on these objects only; the shared kit ones stay)
    fm = bus_floor(); wm = wall_panel('da_inwall', srgb('#cfd8e0'), rough=(0.36, 0.58), grime=0.07)
    lowm = wall_panel('da_inwall_lo', srgb('#aeb8c2'), rough=(0.4, 0.62), grime=0.1)
    cm = wall_panel('da_inceil', srgb('#e9edf0'), seam_period=1.0, seam_axis='X', seam_w=0.004, rough=(0.45, 0.6), grime=0.04)
    for o in shake.children:
        if o.type != 'MESH': continue
        n = o.name.split('.')[0]
        if n == 'in_floor': o.material_slots[0].material = fm
        elif n == 'in_arch': o.material_slots[0].material = PM['shell']
        elif n.startswith(('in_wF_lo', 'in_wN1_lo', 'in_wN2_lo')) and not n.endswith('x'): o.material_slots[0].material = lowm
        elif n.startswith(('in_wF_up', 'in_wF_pl', 'in_wN1_up', 'in_wN1_pl', 'in_wN2_up', 'in_wN2_pl', 'in_dhead', 'in_front_up', 'in_rear_up',
                           'in_front_pl', 'in_rear_pl', 'cab_low')) and not n.endswith('x'): o.material_slots[0].material = wm
        elif n == 'in_ceil': o.material_slots[0].material = cm
        elif n in ('in_pole', 'in_rail'): o.material_slots[0].material = PM['pole']
    # 3. poles: floor and ceiling flanges (on the pole itself, so a pole moved in build() keeps them)
    CEIL = 2.78
    for o in list(shake.children):
        if o.name.split('.')[0] != 'in_pole': continue
        hh = o.dimensions.z
        for nm, z, th in (('da_flange_f', -hh / 2 + 0.003, 0.006), ('da_flange_c', hh / 2 - 0.03, 0.012)):    # a thin foot plate: a shoe beside the pole rests on it (caseB)
            f = cyl(nm, 0.036, th, (0, 0, z), PM['alu'], o, verts=24); _reg(f)
    # 4. the far wall (the side every interior camera looks at): window frames, a transom bar, a ledge of ad frames
    #    and a route strip above the windows, stop buttons on the pillars. All in the wall plane (y 1.11..1.19).
    SILL, TOP = 1.45, 2.45; yw = 1.15
    for z, hz in ((TOP - 0.012, 0.03), (2.12, 0.035)):
        _reg(box('da_wF_bar', (7.9, 0.07, hz), (0, yw, z), PM['black'], shake))
    pls = sorted(o.location.x for o in shake.children if o.name.startswith('in_wF_pl'))
    for x in pls:
        _reg(box('da_wF_gask', (0.14, 0.075, TOP - SILL), (x, yw, (SILL + TOP) / 2), PM['black'], shake))
    pal = [(srgb('#e9e3d3'), srgb('#2f6f8f')), (srgb('#e3ecee'), srgb('#c2553f')), (srgb('#efe8d8'), srgb('#3f7f5a')), (srgb('#e6e9ef'), srgb('#6c5a9a'))]
    cards = []
    for k, (x0, x1) in enumerate(zip(pls[:-1], pls[1:])):
        cx = (x0 + x1) / 2; w = (x1 - x0) - 0.34
        if w < 0.4: continue
        fr = _reg(box('da_ad_fr', (w + 0.04, 0.008, 0.25), (cx, yw - 0.034, 2.615), PM['alu'], shake))
        if k == 3:      # the route strip: a line with the stops on it (no names, no operator look)
            bg_ = _reg(box('da_route', (w, 0.004, 0.21), (cx, yw - 0.040, 2.615), props.mat('da_white', '#f1f2ee', 0.6), shake))
            _reg(box('da_route_ln', (w - 0.1, 0.003, 0.014), (cx, yw - 0.043, 2.6), PM['red'], shake))
            for i in range(7):
                _reg(cyl('da_route_st', 0.011, 0.004, (cx - (w - 0.14) / 2 + i * (w - 0.14) / 6, yw - 0.044, 2.6), props.mat('da_white', '#f1f2ee', 0.6), shake, rot=(math.pi / 2, 0, 0), verts=16))
            continue
        bgc, band = pal[k % len(pal)]
        mm = props.mat('da_card%d' % (k % len(pal)), bgc, 0.55)
        _reg(box('da_ad', (w, 0.004, 0.21), (cx, yw - 0.040, 2.615), mm, shake))
        _reg(box('da_ad_band', (w, 0.003, 0.05), (cx, yw - 0.043, 2.69), props.mat('da_band%d' % (k % len(pal)), band, 0.5), shake))
        _reg(box('da_ad_blk', (w * 0.55, 0.003, 0.022), (cx - w * 0.18, yw - 0.043, 2.59), props.mat('da_band%d' % (k % len(pal)), band, 0.5), shake))
    for x in pls[1:-1]:
        b_ = _reg(box('da_stopbtn', (0.05, 0.012, 0.075), (x, yw - 0.066, 1.62), PM['black'], shake))
        _reg(cyl('da_stopbtn_r', 0.014, 0.006, (x, yw - 0.074, 1.63), PM['red'], shake, rot=(math.pi / 2, 0, 0), verts=20))
    # 5. ceiling: the two light strips get aluminium housings (above every head)
    for o in shake.children:
        if o.name.split('.')[0] != 'in_strip': continue
        for dy in (-0.095, 0.095):
            _reg(box('da_strip_rail', (o.dimensions.x + 0.08, 0.025, 0.03), (o.location.x, o.location.y + dy, o.location.z + 0.004), PM['alu'], shake))
    LOGD['bus_seats'] = len(pairs)

def envelope():
    """every new seat part inside the old box seat + back it replaced (world space, 2 mm slack): raises if not"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bad = []; nv = 0
    for o, env in NEW:
        if not env or o.type != 'MESH': continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world.copy()
        boxes = [(e.matrix_world.inverted(), _lbb(e)) for e in env]
        for v in me.vertices:
            w = mw @ v.co; nv += 1
            if not any(_inside(inv @ w, bb, 0.002) for inv, bb in boxes): bad.append(o.name); break
        ev.to_mesh_clear()
    LOGD['envelope'] = {'verts': nv, 'outside': sorted(set(bad))[:8]}
    print('SETS envelope: %d seat vertices, %d parts outside the old seat boxes' % (nv, len(set(bad))))
    if bad: raise RuntimeError('SETS seat part outside the old seat box: %s' % sorted(set(bad))[:6])
def _lbb(o):
    xs = [Vector(c) for c in o.bound_box]
    return (Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs))), Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs))))
def _inside(p, bb, slack):
    lo, hi = bb
    return lo.x - slack <= p.x <= hi.x + slack and lo.y - slack <= p.y <= hi.y + slack and lo.z - slack <= p.z <= hi.z + slack

# ------------------------------------------------------------------ the metro platform and train (lf.build_station)
def metro(ST):
    import look
    root = ST['root']; kids = list(root.children)
    fm = bpy.data.materials.new('da_stfloor')
    look.ground(fm, 'granite_tile', 1.6, (0.24, 0.26, 0.28), bump=0.5, fallback=(0.06, 0.07, 0.075), frough=0.35)
    fm['afk_pro'] = 1
    wm = stone_panels('da_stwall', srgb('#26343b'), w=1.5, h=0.75, axes=('X', 'Z'), rough=(0.3, 0.5))
    pm = stone_panels('da_pillar', srgb('#33434b'), w=0.4, h=0.6, axes=('X', 'Z'), rough=(0.3, 0.5), mortar=0.005)
    pm2 = stone_panels('da_pillarY', srgb('#33434b'), w=0.4, h=0.6, axes=('Y', 'Z'), rough=(0.3, 0.5), mortar=0.005)
    tm = tactile('da_tact', srgb('#5d5e5a'), pitch=0.06)
    cm = wall_panel('da_stceil', srgb('#141b20'), seam_period=1.2, seam_axis='X', seam_w=0.01, rough=(0.6, 0.8), grime=0.05)
    for o in kids:
        if o.type != 'MESH': continue
        n = o.name.split('.')[0]
        if n == 'st_floor': o.material_slots[0].material = fm
        elif n in ('st_wallF', 'st_wallB'): o.material_slots[0].material = wm
        elif n == 'st_tact': o.material_slots[0].material = tm
        elif n == 'st_ceil': o.material_slots[0].material = cm
        elif n == 'pillar':
            # two faces of a pillar run along X, two along Y: one panel material per axis would need two slots;
            # give the pillar a second slot for the Y faces
            o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(pm); o.data.materials.append(pm2)
            for p in o.data.polygons: p.material_index = 1 if abs(p.normal.x) > 0.5 else 0
            # a brushed steel skirting at the foot (1 cm proud of the pillar, 1.4 m from any walker)
            _reg(box('da_pskirt', (o.dimensions.x + 0.02, o.dimensions.y + 0.02, 0.14), (o.location.x, o.location.y, 0.07), _steel(), root))
    # the train: moquette benches, a speckled rubber floor, a painted body with a clear coat
    T = ST.get('train')
    if T:
        import cabin
        fab = cabin.fabric('da_mfab', srgb('#1f5a63'), srgb('#d8b23a'), srgb('#0f2f3a'))
        rub = wall_panel('da_mfloor', srgb('#3b4a50'), rough=(0.5, 0.75), grime=0.12)
        body = _coat('da_mbody', srgb('#c4cbc9'))
        for o in T['root'].children_recursive:
            if o.type != 'MESH': continue
            n = o.name.split('.')[0]
            if n in ('tr_bench', 'tr_back'): o.material_slots[0].material = fab
            elif n == 'tr_floor': o.material_slots[0].material = rub
            elif n in ('tr_far', 'tr_roof', 'tr_panelLo', 'tr_panelHi', 'tr_post', 'tr_panel', 'tr_lintel') and o.material_slots and o.material_slots[0].material is M_.get('trainbody'):
                o.material_slots[0].material = body
    LOGD['metro'] = 1
def _steel():
    import props
    return props.mat('da_brushed', '#b4b8bc', 0.3, metal=1.0, brushed=True)
def _coat(name, col, rough=0.3):
    import props
    return props.mat(name, col, rough, coat=0.8, coat_rough=0.06, rvar=0.25, rscale=5)

# ------------------------------------------------------------------ the country halt (rail.build_halt) and its train
def halt(R):
    import look
    from metro import PLAT_Y
    st = R['halt']
    pm = bpy.data.materials.new('da_rplat')
    look.ground(pm, 'concrete_pavement', 1.4, (1.2, 1.2, 1.2), even=0.4, bump=0.6, fallback=(0.4, 0.4, 0.39), frough=0.8)   # grey, not the scan's warm brown
    pm['afk_pro'] = 1
    _tactile_band(pm, PLAT_Y - 2.5)
    for o in st.children:
        if o.type != 'MESH': continue
        n = o.name.split('.')[0]
        if n == 'h_plat': o.material_slots[0].material = pm
    for key, a, b_, sc_ in (('leaf', srgb('#3f6b33'), srgb('#56813d'), 1.6), ('leaf2', srgb('#2a4d2b'), srgb('#3d6534'), 1.8)):
        if key in M_: foliage(M_[key], a, b_, sc_)
    if 'grass' in M_: foliage(M_['grass'], srgb('#557f38'), srgb('#6d8f45'), 0.08, bump=0.15)
    if 'field' in M_: _field(M_['field'])
    T = R.get('train')
    if T:
        body = _coat('da_rbody', srgb('#2f5b45'), 0.34)
        try:
            look.grime(body, 0.25, z0=0.0, z1=1.1)
        except Exception: pass
        for o in T['root'].children:
            if o.type == 'MESH' and o.name.split('.')[0] in ('tr_body', 'tr_nose'): o.material_slots[0].material = body
    LOGD['halt'] = 1
def _tactile_band(m, plat_cy):
    """the halt platform's tactile line: 0.6..0.95 m in from the edge, studs by bump and a lighter stone (no geometry)"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc, sp = _xyz(nt)
    # h_plat is 5 m deep, centred at plat_cy; its edge (platform side) is at local y = +2.5
    band = _math(nt, 'MULTIPLY', _band(nt, sp.outputs['Y'], 2.5 - 0.95, 2.5 - 0.6), _math(nt, 'GREATER_THAN', sp.outputs['Z'], 0.45))
    base = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
    c = _mix(nt, _math(nt, 'MULTIPLY', band, 0.5), base if base is not None else (0.4, 0.4, 0.39), srgb('#d4d0c4'))   # a lighter stone, not a second white line
    nt.links.new(c, b.inputs['Base Color'])
    v2 = _plane2(nt, sp, 'X', 'Y')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '2D'; vo.inputs['Scale'].default_value = 1 / 0.06; vo.inputs['Randomness'].default_value = 0.0
    nt.links.new(v2, vo.inputs['Vector'])
    st = _range(nt, vo.outputs['Distance'], 0.42, 0.2, 0.0, 1.0)
    h = _math(nt, 'MULTIPLY', st, band)
    nrm = b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].is_linked else None
    _bump(nt, b, h, 0.6, 0.004, normal=nrm)
def _field(m):
    import look
    nt, b = look._fresh(m); m['afk_pro'] = 1
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 0.9; wv.inputs['Distortion'].default_value = 1.5
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    nz = _noise(nt, tc.outputs['Object'], 0.05, 6.0)
    c = _mix(nt, _range(nt, nz, 0.35, 0.65, 0.0, 1.0), srgb('#a89a5a'), srgb('#8f9a52'))
    c = _mix(nt, 1.0, c, _range(nt, wv.outputs['Fac'], 0.0, 1.0, 0.86, 1.06), 'MULTIPLY')
    nt.links.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.92; b.inputs['Sheen Weight'].default_value = 0.3
    return m

# ------------------------------------------------------------------ the street: the bus's door vestibules, the trees
def street(B):
    """the street bus's walk-in vestibules (lkit.open_bus_doors) get the interior's floor, panels and poles, so the
    bus she steps into is the bus we later sit in; the kit's round trees get a leafy surface. Materials only."""
    import props
    fl = bus_floor('da_vfloor', door=(-5.0, 5.0, -0.70, -0.62))          # the line just inside the doorway (v_floor local)
    vw = wall_panel('da_vest', srgb('#e8e0cf'), seam_period=0.6, seam_axis='Z', seam_w=0.003, rough=(0.4, 0.6), grime=0.08)
    pole = props.mat('da_pole', '#eab51b', 0.3, coat=0.6, coat_rough=0.1, rvar=0.4, rscale=10, smudge=0.4)
    for o in B['body'].children:
        if o.type != 'MESH': continue
        n = o.name.split('.')[0]
        if n == 'v_floor': o.material_slots[0].material = fl
        elif n in ('v_back', 'v_side', 'v_ceil'): o.material_slots[0].material = vw
        elif n == 'v_pole': o.material_slots[0].material = pole
    LOGD['street'] = 1
def trees():
    """the kit's round trees (street and past the bus windows): smooth, a little rounder (one subdivision), leafy"""
    if 'tree' not in M_ or M_['tree'].get('da_leafy'): return
    foliage(M_['tree'], srgb('#24512a'), srgb('#3c7034'), 0.9, bump=0.5); M_['tree']['da_leafy'] = 1
    seen = set()
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.material_slots or o.material_slots[0].material is not M_['tree']: continue
        if o.data.name not in seen:
            seen.add(o.data.name)
            for p in o.data.polygons: p.use_smooth = True
        if 'da_sub' not in o.modifiers:
            md = o.modifiers.new('da_sub', 'SUBSURF'); md.levels = 1; md.render_levels = 1
    LOGD['trees'] = len(seen)

# ------------------------------------------------------------------ the clip check (check runs only)
def _people_meshes(P):
    if 'col' not in P: return []
    return [o for o in P['col'].all_objects if o.type == 'MESH' and not o.hide_render]
def clip_check(figs):
    import numpy as np
    parts = []
    for o, env in NEW:
        if o.type != 'MESH': continue
        lo, hi = _lbb(o)
        parts.append((o, env, np.array(lo), np.array(hi)))
    def bbox_w(o, lo, hi):
        mw = np.array(o.matrix_world); cs = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ mw.T
        return cs[:, :3].min(0), cs[:, :3].max(0)
    def fn(rid, t):
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        live = []
        for o, env, lo, hi in parts:
            if o.matrix_world.translation.z < -20: continue
            wlo, whi = bbox_w(o, lo, hi); live.append((o, env, lo, hi, wlo, whi))
        STAT['frames'] += 1; kit.LOG['sets_clip'] = STAT
        if not live: return
        hits = set()
        for P in figs():
            if not P.get('human') or P['root'].location.z < -50: continue
            rp = np.array(P['root'].matrix_world.translation)
            near = [x for x in live if np.all(x[4] < rp + np.array((1.3, 1.3, 2.4))) and np.all(x[5] > rp - np.array((1.3, 1.3, 0.3)))]
            if not near: continue
            V = []
            for mo in _people_meshes(P):
                ev = mo.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
                if n:
                    a = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', a); mw = np.array(mo.matrix_world)
                    V.append(a.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
                ev.to_mesh_clear()
            if not V: continue
            V = np.concatenate(V)
            for o, env, lo, hi, wlo, whi in near:
                sel = V[np.all(V > wlo - 0.001, 1) & np.all(V < whi + 0.001, 1)]
                if not len(sel): continue
                inv = np.array(o.matrix_world.inverted()); L = sel @ inv[:3, :3].T + inv[:3, 3]
                ins = sel[np.all(L > lo + 0.004, 1) & np.all(L < hi - 0.004, 1)]
                STAT['tested'] += 1
                if not len(ins): continue
                ok = np.zeros(len(ins), bool)
                for e in env:
                    elo, ehi = _lbb(e); ie = np.array(e.matrix_world.inverted()); Le = ins @ ie[:3, :3].T + ie[:3, 3]
                    ok |= np.all(Le > np.array(elo) - 0.002, 1) & np.all(Le < np.array(ehi) + 0.002, 1)
                STAT['inside_old'] += int(ok.sum())
                if (~ok).sum() > 0: hits.add('%s %s' % (P['root'].name, o.name.split('.')[0]))
        if hits: raise RuntimeError('SETCLIP ' + ' | '.join(sorted(hits)))
    return fn
STAT = {'frames': 0, 'tested': 0, 'inside_old': 0}     # check runs: frames looked at, person-part pairs tested, vertices inside a new part that the old box already held (sitting)

# ------------------------------------------------------------------ entry
M_ = {}
def apply(S, figs=None):
    """dress every set the kit built for this run (S: shots.S). figs(): the people to clip-check (check runs)."""
    if not ON: kit.LOG['sets_da'] = 'off'; return
    import lkit, lf
    M_.update(kit.M)
    if 'in' in S: bus_inside(S['in'], kit.M)
    if 'bus' in S and 'body' in S['bus']: street(S['bus'])
    if 'in' in S or 'bus' in S: trees()
    if 'm_you' in S and lf.ST.get('root') is not None: metro(lf.ST)
    if 'rail' in S: halt(S['rail'])
    envelope()
    if figs is not None and (os.environ.get('HANDCHECK') == '1' or os.environ.get('SETCHECK') == '1'):
        lkit.FRAME_CHECKS.append(clip_check(figs)); LOGD['clip_check'] = 1
    LOGD['new_parts'] = len(NEW)
    kit.LOG['sets_da'] = dict(LOGD)
    print('SETS', LOGD)
