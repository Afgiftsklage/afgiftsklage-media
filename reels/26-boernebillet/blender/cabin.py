# pipeline3d/blender/cabin.py: the better bus cabin for the GLB bus (opt-in: seats=1 on the command line, or K['seats'] = 1;
# seats=2 adds corner dirt and rounded edges in the shaders for a hero close-up, at a cost in render time).
#
# The shared bus model has 34 seats made of three chamfered boxes each, in one flat colour. They fill most of every
# interior frame and are what the eye uses to judge "real or toy". upgrade() takes those boxes out of the joined
# interior mesh and puts one modelled seat in their place 34 times as linked copies (a dark shell, a padded cushion and
# back in a flecked moquette, a steel pedestal, a yellow grab loop on aisle seats: 2,120 triangles stored once), breaks
# the flat floor, wall and trim materials (patchy roughness, grime, flecks, rounded edges) and adds three stop buttons
# and the yellow line at the middle door.
#
# Nothing moves: seat positions, cushion height (0.49 m over the floor) and the back rest are where the box seats
# were, so people seated in existing shots stay seated. A video that moved a seat row by editing the interior mesh
# (seat_room in Reel 22 and "Klag selv") sets cabin.SHIFT = {(x, y): dx} before the bus is built.
# Off by default: the videos that wait for the PC were approved with the box seats.
import bpy, bmesh, math, os, sys
from mathutils import Vector
import kit, look
from kit import srgb

fabric_colours = (srgb('#1d5961'), srgb('#d8b23a'), srgb('#0f2f3a'))
SHIFT = {}        # {(row x, row y): dx} in bus.py coordinates: move single seats (leg room for a seated lead)
NO_HANDLE = set() # {(row x, row y)}: aisle seats without the yellow grab loop (when it competes with the case object)
ROWS = [(x, y) for x in (-4.35, -3.55, -2.75, -1.95, -1.15, -0.35, 0.45, 1.25, 2.05, 2.85) for y in (0.98, 0.52)] + \
       [(x, y) for x in (-4.35, -3.55, -2.75, -1.95, 1.25, 2.05, 2.85) for y in (-0.98, -0.52)]
FLOOR = 0.40
def lift_at(x): return 0.30 if (abs(x - 2.72) < 0.9 or abs(x + 3.15) < 0.9) else 0.0

def _apply(o):
    """apply the bevel modifier so copies share one mesh (Cycles instances them)"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; return o
def rb(name, size, loc, m_, bevel, rot=None):
    o = kit.box(name, size, loc, m_, None, bevel=bevel, rot=rot)
    o.modifiers['bev'].segments = 4
    return _apply(o)
def fabric(name, col, fleck_a, fleck_b):
    m_ = bpy.data.materials.new(name); nt, b = look._fresh(m_); m_['afk_pro'] = 1
    N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord')
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 150.0; L(tc.outputs['Object'], vo.inputs['Vector'])
    sp = N('ShaderNodeSeparateColor'); L(vo.outputs['Color'], sp.inputs[0])
    ra = N('ShaderNodeMath'); ra.operation = 'GREATER_THAN'; ra.inputs[1].default_value = 0.92; L(sp.outputs['Red'], ra.inputs[0])
    rb_ = N('ShaderNodeMath'); rb_.operation = 'LESS_THAN'; rb_.inputs[1].default_value = 0.12; L(sp.outputs['Red'], rb_.inputs[0])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 5.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.78; mr.inputs['To Max'].default_value = 1.12; L(nz.outputs['Fac'], mr.inputs['Value'])
    base = N('ShaderNodeMix'); base.data_type = 'RGBA'; base.blend_type = 'MULTIPLY'; base.inputs['Factor'].default_value = 1.0
    base.inputs['A'].default_value = (*col, 1); L(mr.outputs[0], base.inputs['B'])
    m1 = N('ShaderNodeMix'); m1.data_type = 'RGBA'; L(ra.outputs[0], m1.inputs['Factor']); L(base.outputs['Result'], m1.inputs['A']); m1.inputs['B'].default_value = (*fleck_a, 1)
    m2 = N('ShaderNodeMix'); m2.data_type = 'RGBA'; L(rb_.outputs[0], m2.inputs['Factor']); L(m1.outputs['Result'], m2.inputs['A']); m2.inputs['B'].default_value = (*fleck_b, 1)
    L(m2.outputs['Result'], b.inputs['Base Color'])
    # weave: two crossed wave textures as a fine bump
    hs = []
    for i, axis in enumerate(('X', 'Y')):
        w = N('ShaderNodeTexWave'); w.bands_direction = axis; w.inputs['Scale'].default_value = 420.0; w.inputs['Distortion'].default_value = 0.6
        L(tc.outputs['Object'], w.inputs['Vector']); hs.append(w)
    mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(hs[0].outputs['Fac'], mx.inputs[0]); L(hs[1].outputs['Fac'], mx.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.0008; L(mx.outputs[0], bp.inputs['Height'])
    L(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.93; b.inputs['Sheen Weight'].default_value = 0.7
    try: b.inputs['Sheen Roughness'].default_value = 0.45
    except Exception: pass
    return m_
def worn(m_, rough=(0.3, 0.7), rscale=3.0, grime=0.25, flecks=0.0, bevel=0.0, ao=0.0, bump=0.0):
    """break a flat look.plain() material in place: patchy roughness, low-frequency grime, optional flecks, corner dirt, rounded edges"""
    nt = m_.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    base = b.inputs['Base Color']; src = base.links[0].from_socket if base.is_linked else None; col = tuple(base.default_value)
    tc = N('ShaderNodeTexCoord')
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = rscale; nz.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.35; mr.inputs['From Max'].default_value = 0.68
    mr.inputs['To Min'].default_value = rough[0]; mr.inputs['To Max'].default_value = rough[1]; L(nz.outputs['Fac'], mr.inputs['Value']); L(mr.outputs[0], b.inputs['Roughness'])
    g = N('ShaderNodeMapRange'); g.inputs['From Min'].default_value = 0.3; g.inputs['From Max'].default_value = 0.7; g.inputs['To Min'].default_value = 1.0 - grime; g.inputs['To Max'].default_value = 1.0
    nz2 = N('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = rscale * 0.45; nz2.inputs['Detail'].default_value = 8.0; L(tc.outputs['Object'], nz2.inputs['Vector']); L(nz2.outputs['Fac'], g.inputs['Value'])
    mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
    if src: L(src, mu.inputs['A'])
    else: mu.inputs['A'].default_value = col
    L(g.outputs[0], mu.inputs['B']); out = mu.outputs['Result']
    if flecks:
        vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260.0; L(tc.outputs['Object'], vo.inputs['Vector'])
        sp = N('ShaderNodeSeparateColor'); L(vo.outputs['Color'], sp.inputs[0])
        gt = N('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.8; L(sp.outputs['Green'], gt.inputs[0])
        fm = N('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = flecks; L(gt.outputs[0], fm.inputs[0])
        fx = N('ShaderNodeMix'); fx.data_type = 'RGBA'; L(fm.outputs[0], fx.inputs['Factor']); L(out, fx.inputs['A']); fx.inputs['B'].default_value = (0.55, 0.56, 0.55, 1); out = fx.outputs['Result']
    if ao:
        a = N('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = 0.22; a.samples = 8
        ar = N('ShaderNodeMapRange'); ar.inputs['From Min'].default_value = 0.55; ar.inputs['From Max'].default_value = 1.0; ar.inputs['To Min'].default_value = 1.0 - ao; L(a.outputs['AO'], ar.inputs['Value'])
        am = N('ShaderNodeMix'); am.data_type = 'RGBA'; am.blend_type = 'MULTIPLY'; am.inputs['Factor'].default_value = 1.0; L(out, am.inputs['A']); L(ar.outputs[0], am.inputs['B']); out = am.outputs['Result']
    L(out, base)
    nrm = None
    if bevel:
        bv = N('ShaderNodeBevel'); bv.samples = 8; bv.inputs['Radius'].default_value = bevel; nrm = bv.outputs[0]
    if bump:
        nz3 = N('ShaderNodeTexNoise'); nz3.inputs['Scale'].default_value = 1400.0; nz3.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], nz3.inputs['Vector'])
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0005; L(nz3.outputs['Fac'], bp.inputs['Height'])
        if nrm is not None: L(nrm, bp.inputs['Normal'])
        nrm = bp.outputs[0]
    if nrm is not None: L(nrm, b.inputs['Normal'])

def upgrade(B, rich=False):
    """B: the dict look.glb_bus() returns. Returns {'seats': [seat empties], 'fabric': material}.
    rich (seats=2): also corner dirt and rounded edges in the floor, wall and trim shaders (AO and Bevel nodes). They
    cost render time on every pixel of those surfaces, so they are for a hero close-up, not the default."""
    ao = 1.0 if rich else 0.0
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'props')); import props
    PM = props.materials()
    g = B['parts']['interior'].parent                         # the GLB's chassis empty: bus.py coordinates apply under it
    I = B['parts']['interior']; bpy.context.view_layer.update()
    names = [s.material.name if s.material else '' for s in I.material_slots]
    # 1. take the box seats out of the joined interior mesh (keep the driver's seat and the rear bench)
    inv = g.matrix_world.inverted() @ I.matrix_world
    bm = bmesh.new(); bm.from_mesh(I.data)
    kill = [f for f in bm.faces if names[f.material_index].split('.')[0] in ('bus_seat', 'seat_shell_pbr') and -4.6 < (inv @ f.calc_center_median()).x < 3.3]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(I.data); bm.free(); I.data.update()
    # 2. one rounded seat (shell, pads, handle, pedestal), then linked copies
    fab = fabric('moquette', *fabric_colours)      # Reel 26: the only line changed from media main f22f392
    shell = props.mat('seat_shell', '#262b31', 0.42, rvar=0.35, rscale=9, bump=0.1, bscale=1400, ao=0.5)
    master = kit.empty('seat_master', (0, 0, -80))
    def part(o):
        o.parent = master; return o
    part(rb('s_base', (0.43, 0.42, 0.035), (0, 0, 0.405), shell, 0.012))
    part(rb('s_pad', (0.40, 0.39, 0.075), (0.005, 0, 0.4525), fab, 0.03))
    part(rb('s_back', (0.04, 0.42, 0.68), (-0.262, 0, 0.77), shell, 0.016, rot=(0, -0.10, 0)))
    part(rb('s_bpad', (0.05, 0.37, 0.50), (-0.228, 0, 0.745), fab, 0.022, rot=(0, -0.10, 0)))
    part(kit.cyl('s_leg', 0.024, 0.39, (-0.03, 0, 0.195), PM['steel_dark'], None, verts=16))
    part(rb('s_foot', (0.16, 0.11, 0.012), (-0.03, 0, 0.006), PM['steel_dark'], 0.004))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.0115, major_segments=28, minor_segments=10)
    hd = bpy.context.object; hd.name = 's_handle'; kit.smooth(hd); hd.data.materials.append(PM['yellow_pole']); hd.rotation_euler = (0, math.radians(90), 0)
    hmaster = hd; hd.location = (0, 0, -80)
    new = []; seats = []
    for (x, y) in ROWS:
        e = kit.empty('seat', (x + SHIFT.get((x, y), 0.0), y, FLOOR + lift_at(x)), g); e['row'] = (x, y); seats.append(e)
        for o in master.children:
            c = o.copy(); kit.link(c); c.parent = e; new.append(c)
        if abs(y) < 0.6 and (x, y) not in NO_HANDLE:                                      # aisle seat: a grab loop on the aisle-side top corner
            h = hmaster.copy(); kit.link(h); h.parent = e; h.location = (-0.335, -math.copysign(0.14, y), 1.115); new.append(h)
    # 3. surfaces that stay: floor, walls, poles, rear bench
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            n = s.material.name.split('.')[0] if s.material else ''
            if n == 'bus_pole': s.material = PM['yellow_pole']
            if n == 'bus_seat': s.material = fab
    for m_ in bpy.data.materials:
        n = m_.name.split('.')[0]
        if n == 'floor_pbr': worn(m_, rough=(0.32, 0.78), rscale=2.6, grime=0.35, flecks=0.22, ao=0.45 * ao, bump=0.12)
        elif n == 'interior_pbr': worn(m_, rough=(0.38, 0.62), rscale=5.0, grime=0.10, bevel=0.012 * ao, ao=0.25 * ao, bump=0.06)
        elif n in ('trim_dark', 'trim_black', 'rubber'): worn(m_, rough=(0.35, 0.7), rscale=8.0, grime=0.15, bevel=0.006 * ao)
    # 4. small things that say "bus": stop buttons on three poles, a yellow line at the middle door
    red = props.mat('stop_red', '#c9302c', 0.4, coat=0.4)
    for (x, y) in ((0.10, 0.20), (2.4, 0.26), (-2.4, 0.26)):
        e = kit.empty('stopbtn', (x, y, FLOOR + 1.22), g)
        o = rb('sb_case', (0.05, 0.045, 0.085), (0, 0, 0), PM['abs_grey'], 0.01); o.parent = e; o.location = (0.0, -0.04, 0)
        c = kit.cyl('sb_btn', 0.014, 0.012, (0.0, -0.066, 0.008), red, e, rot=(math.pi / 2, 0, 0), verts=20)
    yl = props.mat('floor_yellow', '#d9a514', 0.6, rvar=0.3, rscale=14, bump=0.1, bscale=900)
    kit.box('door_line', (1.36, 0.07, 0.004), (0.10, -1.275 + 0.16, FLOOR + 0.002), yl, g)
    return {'seats': seats, 'fabric': fab}
