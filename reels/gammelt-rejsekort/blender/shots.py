# reels/gammelt-rejsekort/blender/shots.py: Reel "Kortet i skuffen" (money left on old anonymous Rejsekort; script v1,
# Mads yes 22 Dec 2026) as Blender plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials).
# ONE PICTURE: the old blue travel card. Frame one: it lies in the messy kitchen drawer that slides open. It is lifted
# out and turned (the map of Denmark), held up by the calendar, it is one of thousands, it flies into the bus with the
# rest, it falls in the bin, it lies by the phone, its map lights up in five places, and the drawer shuts on it.
# The card is our own plain design: no logo, not a copy of the real one.
# The clock: ../remotion/src/timeline.json (tools/timeline.py, from the edited voice vo/vo.json). Captions, cards, the
# counter and the end card are drawn on top of the plate afterwards.
# CAMERA (pipeline3d/blender/CAMERA.md): one move per shot, a cut only for a new place or time, no whip.
#   python -I ../tools/fetch_props.py <asset folder>               (once per computer: the kitchen's CC0 models + textures)
#   ~/bpyenv/bin/python shots.py -- camcheck
#   ~/bpyenv/bin/python shots.py -- still 20 8 drawer@1.0 map@28.5  (cloud test stills, CPU Cycles)
#   ~/bpyenv/bin/python shots.py -- check 10 1 all                  (every 2nd frame: errors, objects in the lens)
#   blender -b --python shots.py -- seqmb 100 256 all               (PC final)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
for p_ in ('longform', 'blender'): sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', p_))
sys.path.insert(0, _D)
import subs; subs.load()      # the sub-render count for the motion blur (before lkit loads)
from lkit import *
import lkit, cam, look
from mathutils import Matrix, Quaternion
HERE = _D
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1).items(): kit.K.setdefault(k_, v_)

# ---------- the clock ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
C = _T['cues']; DUR = _T['duration']
SEGT = [(s['id'], s['start'], s['end']) for s in _T['shots']]
SPAN = {sid: (a, b) for sid, a, b in SEGT}
TL.update(_T); TL['shot_list'] = SEGT; TL['layout'] = {s: 'reel' for s, a, b in SEGT}
kit.configure(dur=DUR, workdir=HERE, seed=41)
tex_dir(os.path.join(HERE, 'tex'))
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in SEGT}
_SEGJ = {'fps': FPS, 'frames': int(round(DUR * FPS)), 'segments': [[sid, int(round(a * FPS)), int(round(b * FPS))] for sid, a, b in SEGT]}
_p = os.path.join(HERE, 'segments.json')
if not os.path.exists(_p) or json.load(open(_p)) != _SEGJ: json.dump(_SEGJ, open(_p, 'w'), indent=1)
ENV['kitchen'] = dict(bg=(0.30, 0.36, 0.46), bs=0.20, sun=0.0, exp=0.0)        # own lights do the work
ENV['space'] = dict(bg=(0.010, 0.016, 0.034), bs=0.25, sun=0.0, exp=0.0)
TINY = (1e-4,) * 3
CARD = (0.0856, 0.0540, 0.0008)

# ---------- materials ----------
def pbr(name, folder, tile, tint=(1, 1, 1), bump=0.6, rough=None):
    m = mat(name, (0.5, 0.5, 0.5), 0.5); look.ground(m, 'skuffe/' + folder, tile, tint, box=True, bump=bump, fallback=(0.35, 0.28, 0.2), frough=0.5)
    m['afk_pro'] = 1
    if rough is not None:
        b = m.node_tree.nodes['Principled BSDF']
        for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
        b.inputs['Roughness'].default_value = rough
    return m
def flat(name, hexc, rough=0.5, metal=0.0, coat=0.0, sheen=0.0): return look.plain(name, srgb(hexc)[:3], rough, metal=metal, coat=coat, sheen=sheen)
_TX = {}
def tex_pbr(key, rough=0.45, coat=0.0, emit=0.0, alpha=False, blank_back=False):
    """a printed picture as a real surface (no glow unless asked)"""
    n = 'tp_%s_%.2f_%.2f' % (key, rough, emit)
    if n in _TX: return _TX[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; m['afk_pro'] = 1; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True); t.interpolation = 'Cubic'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    if blank_back:      # a calendar page is printed on one side
        g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (0.84, 0.90, 0.95, 1)
        nt.links.new(g.outputs['Backfacing'], mx.inputs['Factor']); nt.links.new(t.outputs['Color'], mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    if alpha: nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if emit: nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    _TX[n] = m; return m

# ---------- the card: one mesh, printed on both sides ----------
def card_mesh(k=1.0, front='card', back='cardback', name='card'):
    """rounded card, k times real size; +z = front, -z = back (turn it about its long or short axis: both read upright
    when it is turned about its short (y) axis)"""
    import bmesh
    w, h, d = (x * k for x in CARD)
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= w; v.co.y *= h; v.co.z *= d
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-7], offset=0.0032 * k, segments=8, affect='EDGES', profile=0.5)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        f.material_index = 0 if f.normal.z > 0.9 else (1 if f.normal.z < -0.9 else 2)
        for l in f.loops:
            u = l.vert.co.x / w + 0.5; l[uv].uv = (1 - u if f.normal.z < -0.9 else u, l.vert.co.y / h + 0.5)
    bm.to_mesh(me); bm.free()
    for m in (tex_pbr(front, 0.42, coat=0.08), tex_pbr(back, 0.42, coat=0.08), flat('card_edge', '#dfe7f2', 0.4)): me.materials.append(m)
    return me
def new_card(name, me=None, k=1.0):
    o = bpy.data.objects.new(name, me or card_mesh(k)); bpy.context.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; return o

# ---------- the kitchen, far from the street ----------
KO = Vector((0.0, -400.0, 0.0))
def k3(x, y, z): return KO + Vector((x, y, z))
def kt(x, y, z): return tuple(k3(x, y, z))
DW, DD, DZ0, DH = 0.46, 0.44, 0.715, 0.10            # the drawer's inside: width, depth, floor height, wall height
TOP = 0.90                                            # worktop
OPEN = 0.40                                           # how far it slides out
WALL = 0.64
def load_model(name):
    p = look.asset('skuffe/%s/%s.gltf' % (name, name))
    if p is None: LOG.setdefault('missing', []).append(name); print('MISSING MODEL', name); return []
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for s_ in o.material_slots:
            if s_.material: s_.material['afk_pro'] = 1
    return new
def lay(name, parent, x, y, z, rot=(0, 0, 0), scale=1.0, only=None, objs=None):
    """put a model down so its lowest point is at z (parent space), its middle at x, y"""
    objs = objs if objs is not None else load_model(name)
    if only:
        for o in [o for o in objs if o.type == 'MESH' and not any(k in o.name for k in only)]: objs.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    ms = [o for o in objs if o.type == 'MESH']
    if not ms: return None
    e = empty('g_' + name); 
    for o in objs:
        if o.parent is None: o.parent = e
    e.rotation_euler = rot; e.scale = (scale,) * 3; bpy.context.view_layer.update()
    P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
    lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
    e.location = (x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, z - lo[2])
    if parent is not None: e.parent = parent
    return e
def battery(name, key, parent, x, y, z, rz):
    r, L = 0.0071, 0.049; g = empty(name, (x, y, z + r), parent); g.rotation_euler = (math.radians(90), 0, rz)
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); n = 32
    ring = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), s * L / 2)) for i in range(n)] for s in (-1, 1)]
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new((ring[0][i], ring[0][j], ring[1][j], ring[1][i])); f.smooth = True
        for l, (u, v) in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))): l[uv].uv = (v, u / n)
    bm.to_mesh(me); bm.free(); me.materials.append(tex_pbr(key, 0.3, coat=0.5)); o = bpy.data.objects.new(name + '_b', me); bpy.context.collection.objects.link(o); o.parent = g
    st = flat('steel_b', '#c9ccd0', 0.25, metal=1.0)
    cyl(name + '_e', r * 0.97, L + 0.0006, (0, 0, 0), st, g, verts=32); cyl(name + '_n', r * 0.38, 0.0016, (0, 0, L / 2 + 0.0008), st, g, verts=20)
    return g
def tube(name, pts, r, m, parent, closed=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.resolution_u = 6
    s = cu.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1); s.use_cyclic_u = closed
    for b, p in zip(s.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); cu.materials.append(m)
    if parent is not None: o.parent = parent
    return o
def rubber(name, col, parent, x, y, z, R0, seed):
    q = random.Random(seed); n = 9
    return tube(name, [(x + R0 * (1 + q.uniform(-.32, .32)) * math.cos(2 * math.pi * i / n), y + R0 * (1 + q.uniform(-.32, .32)) * math.sin(2 * math.pi * i / n), z + q.uniform(0.0012, 0.006)) for i in range(n)], 0.0011, flat('rub_' + col, col, 0.55), parent)
def key(name, parent, x, y, z, rz, m, L=0.034):
    import bmesh
    g = empty(name, (x, y, z), parent); g.rotation_euler = (0, 0, rz)
    # bow (a ring), blade with cut teeth
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0088, minor_radius=0.0026, major_segments=36, minor_segments=10); b = bpy.context.object; b.name = name + '_bow'; b.scale.z = 0.5; b.data.materials.append(m); b.parent = g; smooth(b)
    q = random.Random(name); top = [(0.010 + i * (L / 9), 0.0030 - (q.uniform(0.0003, 0.0022) if 2 < i < 9 else 0)) for i in range(10)]
    P = [(0.010, -0.0035)] + [(0.010 + L, -0.0035), (0.010 + L + 0.003, -0.0005)] + top[::-1]
    me = bpy.data.meshes.new(name); bm = bmesh.new(); f = bm.faces.new([bm.verts.new((px, py, -0.001)) for px, py in P])
    r_ = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, 0.002), verts=[v for v in r_['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new(name + '_bl', me); bpy.context.collection.objects.link(o); o.parent = g
    return g
def sheet(name, w, h, key_, parent, loc, rot, curl=0.0, wob=0.0, seed=1):
    """a printed sheet with real bend (w along x)"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=1); o = bpy.context.object; o.name = name; q = random.Random(seed); ph = q.uniform(0, 6)
    for v in o.data.vertices:
        v.co.z = curl * (v.co.y * 2) ** 2 * h + wob * math.sin(v.co.x * 7 + ph) * math.cos(v.co.y * 6 + ph); v.co.x *= w; v.co.y *= h
    o.data.materials.append(tex_pbr(key_, 0.75)); smooth(o); o.parent = parent; o.location = loc; o.rotation_euler = rot; return o

CX, CY = 0.015, -0.205                                # where the card lies in the drawer (drawer space: y 0 = front inside edge ... see below)
def build_kitchen(ids):
    G = {}
    oak = pbr('k_oak', 'oak_veneer_01', 0.9, (0.92, 0.80, 0.66), 0.4)
    inner = pbr('k_inner', 'white_oak_veneer', 0.7, (1.0, 0.93, 0.82), 0.3)
    front = flat('k_front', '#3f5650', 0.42, coat=0.15); top = pbr('k_top', 'oak_veneer_01', 1.1, (0.98, 0.84, 0.68), 0.45)   # painted fronts, an oiled oak worktop
    grout = flat('k_grout', '#b9b5a8', 0.9); tilem = flat('k_tile', '#e6e3d8', 0.16, coat=0.4)
    wallm = pbr('k_wall', 'plastered_wall_04', 1.6, (0.78, 0.80, 0.74), 0.25)
    brass = flat('k_brass', '#b98a4a', 0.28, metal=1.0); steel = flat('k_steel', '#b9bdc2', 0.28, metal=1.0); dark = flat('k_dark', '#15171a', 0.6)
    R = empty('kitchen', tuple(KO)); G['root'] = R
    # cabinets: a run of fronts with a gap where the drawer lives; the worktop; the wall
    box('k_top', (3.2, 0.66, 0.036), (0, 0.31, TOP - 0.018), top, R, bevel=0.004)
    for x in (-1.04, -0.52, 0.52, 1.04):
        box('k_dfr', (0.515, 0.02, 0.155), (x, -0.010, 0.785), front, R, bevel=0.002)
        box('k_hnd', (0.16, 0.012, 0.012), (x, -0.045, 0.80), brass, R, bevel=0.004)
    for x in (-1.04, -0.52, 0.0, 0.52, 1.04): box('k_door', (0.515, 0.02, 0.585), (x, -0.010, 0.405), front, R, bevel=0.002)
    box('k_back', (3.2, 0.02, 0.86), (0, 0.60, 0.43), dark, R); box('k_carc', (3.2, 0.60, 0.02), (0, 0.30, 0.695), dark, R)
    for x in (-0.262, 0.262): box('k_side', (0.018, 0.58, 0.16), (x, 0.31, 0.785), inner, R)
    box('k_floor', (6, 5, 0.02), (0, -1.5, -0.01), pbr('k_flo', 'oak_veneer_01', 1.4, (0.42, 0.33, 0.27), 0.3), R)
    box('k_tiles', (3.2, 0.02, 0.36), (0, WALL + 0.013, TOP + 0.18), grout, R)
    t0_ = box('k_t', (0.0885, 0.008, 0.0885), (0, 0, 0), tilem, R, bevel=0.0022); smooth(t0_); q = random.Random(9)      # hand-made glazed tiles: each sits a hair differently
    for r_ in range(4):
        for c_ in range(-16, 17):
            o = t0_ if (r_, c_) == (0, -16) else t0_.copy()
            if o is not t0_: bpy.context.collection.objects.link(o)
            o.location = (c_ * 0.0905, WALL + 0.001, TOP + 0.045 + r_ * 0.0905); o.rotation_euler = (q.uniform(-.012, .012), 0, q.uniform(-.012, .012))
    box('k_wallp', (6, 0.02, 2.2), (0, WALL + 0.015, TOP + 0.36 + 1.1), wallm, R)
    box('k_rail', (3.2, 0.014, 0.018), (0, WALL - 0.004, TOP + 0.365), oak, R, bevel=0.003)
    # the drawer: origin at the inside front edge when shut; +y runs into the cabinet
    D = empty('drawer', (0, 0, 0), R); G['drawer'] = D
    box('d_front', (0.515, 0.02, 0.155), (0, -0.010, 0.785), front, D, bevel=0.002); box('d_hnd', (0.16, 0.012, 0.012), (0, -0.045, 0.80), brass, D, bevel=0.004)
    for x in (-0.05, 0.05): cyl('d_hpost', 0.004, 0.03, (x, -0.030, 0.80), brass, D, rot=(math.radians(90), 0, 0))
    box('d_floor', (DW + 0.02, DD, 0.008), (0, DD / 2, DZ0 - 0.004), inner, D)
    for x in (-1, 1): box('d_side', (0.012, DD, DH), (x * (DW / 2 + 0.006), DD / 2, DZ0 + DH / 2), inner, D, bevel=0.002)
    for y in (0.006, DD - 0.006): box('d_end', (DW, 0.012, DH), (0, y, DZ0 + DH / 2), inner, D, bevel=0.002)
    # clutter. Everything has weight: it lies on the floor or on something
    z = DZ0
    sheet('c_menu', 0.17, 0.245, 'menu', D, (-0.125, 0.285, z + 0.006), (0, 0, 0.22), 0.05, 0.002, 3)
    sheet('c_rec', 0.062, 0.16, 'receipt', D, (0.165, 0.10, z + 0.010), (0, 0.05, -0.5), 0.12, 0.002, 5)
    lay('measuring_tape_01', D, 0.150, 0.275, z, (0, math.radians(90), 0.5)); lay('small_plastic_torch', D, -0.165, 0.135, z, (0, 0, 0.15), 0.8)
    lay('medical_tape', D, 0.175, 0.185, z); lay('medical_tape', D, -0.060, 0.395, z, scale=1.25)
    lay('vintage_lighter', D, -0.075, 0.068, z, (math.radians(90), 0, 0.9), only=('body', 'hammer', 'flint'))
    lay('screwdriver', D, 0.02, 0.34, z + 0.012, (math.radians(90), 0, 1.25)); lay('wooden_spoon', D, 0.075, 0.40, z + 0.012, (0, 0, 1.35), 0.75)
    for i, (n, x, y, r) in enumerate((('pen_blue', 0.085, 0.055, 0.12), ('pencil_used', 0.10, 0.125, -0.35), ('pen_red', -0.02, 0.255, 2.7), ('eraser', -0.015, 0.045, 0.5))):
        lay('stationery_supplies', D, x, y, z + (0.0 if i != 1 else 0.004), (0, 0, r), only=(n,))
    for i, (x, y, r, k) in enumerate(((0.055, 0.205, 0.5, 'batA'), (0.075, 0.222, 0.62, 'batB'), (-0.105, 0.205, -0.9, 'batA'), (0.205, 0.335, 1.4, 'batB'), (0.12, 0.030, 1.45, 'batA'))): battery('c_bat%d' % i, k, D, x, y, z, r)
    kr = [k_ for k_ in (flat('k_nick', '#cfd2d4', 0.3, metal=1.0), brass)]
    tube('c_ring', [(-0.03 + 0.013 * math.cos(a), 0.115 + 0.013 * math.sin(a), z + 0.004) for a in [i * math.pi / 3 for i in range(6)]], 0.0009, kr[0], D)
    key('c_key1', D, -0.040, 0.100, z + 0.0032, -1.9, kr[1]); key('c_key2', D, -0.022, 0.102, z + 0.0052, -1.2, kr[0], 0.030); key('c_key3', D, -0.045, 0.122, z + 0.003, 2.6, kr[0], 0.028)
    coin_g = flat('k_gold', '#c79a3e', 0.33, metal=1.0); coin_c = flat('k_copp', '#a8643c', 0.4, metal=1.0)
    for i, (x, y, r, m_, dz) in enumerate(((0.125, 0.170, 0.0135, coin_g, 0), (0.108, 0.158, 0.0117, coin_g, 0.0021), (0.045, 0.105, 0.0135, coin_g, 0), (0.030, 0.150, 0.0108, coin_c, 0), (-0.135, 0.045, 0.0117, coin_g, 0), (0.205, 0.050, 0.0108, coin_c, 0), (0.060, 0.030, 0.0117, coin_g, 0), (-0.205, 0.255, 0.0135, coin_g, 0))):
        o = cyl('c_coin%d' % i, r, 0.0021, (x, y, z + 0.00105 + dz), m_, D, verts=48); o.rotation_euler = (0.03 if dz else 0, 0, i)
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.93, minor_radius=0.0005, major_segments=48, minor_segments=6); q_ = bpy.context.object; q_.data.materials.append(m_); q_.parent = o; q_.location = (0, 0, 0.00105); smooth(q_)
    for i, (c, x, y, r) in enumerate((('#b8743a', -0.055, 0.165, 0.026), ('#c23b2e', 0.150, 0.075, 0.021), ('#2c6e9b', -0.18, 0.330, 0.024), ('#c9a03a', 0.00, 0.375, 0.020))): rubber('c_rb%d' % i, c, D, x, y, z, r, i + 2)
    # the worktop and the wall
    lay('wooden_cutting_board', R, -0.52, 0.50, TOP, (math.radians(78), 0, 0)); lay('pot_enamel_01', R, 0.50, 0.40, TOP, (0, 0, 0.5)); lay('potted_plant_04', R, -0.40, 0.36, TOP)
    lay('food_apple_01', R, 0.24, 0.50, TOP); lay('food_lime_01', R, 0.325, 0.53, TOP, (1.4, 0, 0))
    # the calendar: pages on a wire binding, hinged at the top edge
    PW, PH = 0.30, 0.39; CZ = 1.80; G['cal'] = (PW, PH, CZ)
    box('cal_board', (PW + 0.012, 0.003, PH + 0.03), (0, WALL - 0.0015, CZ - PH / 2), flat('cal_bd', '#cfc6b4', 0.8), R)
    G['pages'] = []
    for i in range(7):
        h = empty('cal_h%d' % i, (0, WALL - 0.012 + i * 0.0006, CZ), R)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=2, y_subdivisions=16, size=1); o = bpy.context.object; o.name = 'cal_p%d' % i
        for v in o.data.vertices: v.co.x *= PW; v.co.y = (v.co.y - 0.5) * PH
        o.data.materials.append(tex_pbr('cal%d' % i, 0.8, blank_back=True)); smooth(o); o.parent = h; o.rotation_euler = (math.radians(90), 0, 0); G['pages'].append(h)
    wire = flat('cal_wire', '#2a2d31', 0.35, metal=1.0)
    for i in range(15):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.010, minor_radius=0.0011, major_segments=24, minor_segments=8, location=(0, 0, 0)); o = bpy.context.object; o.data.materials.append(wire); o.parent = R
        o.location = ((i - 7) * PW / 15.5, WALL - 0.012, CZ + 0.002); o.rotation_euler = (0, math.radians(90), 0); smooth(o)
    rg = json.load(open(os.path.join(HERE, 'ring.json'))); rx, rz = (rg['u'] - 0.5) * PW, CZ - rg['v'] * PH
    q = random.Random(6); n = 12
    pts = [(rx + (0.0195 + 0.0025 * i / n) * math.cos(1.9 - 2 * math.pi * i / 11.0), WALL - 0.0098, rz + (0.0165 + 0.002 * i / n) * math.sin(1.9 - 2 * math.pi * i / 11.0)) for i in range(n + 1)]
    G['ring'] = tube('cal_ring', pts, 0.0012, flat('cal_red', '#d3261c', 0.5), R, closed=False); G['ring_at'] = k3(rx, WALL, rz)
    # the bin: a steel pedal bin on the floor beside the cabinets, lid hinged at the back
    B = empty('bin', (1.75, -0.55, 0), R); G['bin'] = B; br, bh = 0.155, 0.42
    import bmesh
    me = bpy.data.meshes.new('bin_b'); bm = bmesh.new(); prof = [(br, 0.01), (br, bh), (br - 0.004, bh + 0.004), (br - 0.008, bh), (br - 0.010, 0.02)]; n = 72
    rr = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z_)) for i in range(n)] for r, z_ in prof]
    for a, b_ in zip(rr, rr[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b_[(i + 1) % n], b_[i])).smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(flat('bin_w', '#d9d6cc', 0.35, coat=0.4)); o = bpy.data.objects.new('bin_body', me); bpy.context.collection.objects.link(o); o.parent = B
    # the bag: a wavy dark liner folded over the rim, and the rubbish
    me = bpy.data.meshes.new('bin_bag'); bm = bmesh.new(); q = random.Random(3); n = 96; bag = [(br + 0.004, bh - 0.05), (br + 0.005, bh + 0.004), (br - 0.006, bh + 0.008), (br - 0.016, bh - 0.05), (br - 0.022, bh - 0.16), (br - 0.03, bh - 0.27), (0.004, bh - 0.28)]
    fold = [(q.uniform(0, 6.28), q.choice((5, 7, 11, 13, 17, 23)), q.uniform(0.3, 1.0)) for _ in range(9)]
    W_ = lambda i, j: (0.0012 if j < 3 else 0.0026) * sum(a_ * math.sin(k_ * 2 * math.pi * i / n + p_ + 0.35 * j * (k_ % 3)) for p_, k_, a_ in fold) / 1.8      # irregular folds, tight over the rim
    rr = [[bm.verts.new(((r + W_(i, j) * (r > 0.05)) * math.cos(2 * math.pi * i / n), (r + W_(i, j) * (r > 0.05)) * math.sin(2 * math.pi * i / n), z_ + 0.6 * W_(i + 31, j))) for i in range(n)] for j, (r, z_) in enumerate(bag)]
    for a, b_ in zip(rr, rr[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b_[(i + 1) % n], b_[i])).smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(flat('bag', '#23272b', 0.35, coat=0.3)); o = bpy.data.objects.new('bin_bag', me); bpy.context.collection.objects.link(o); o.parent = B
    zf = bh - 0.215; G['bin_floor'] = zf
    white = flat('crump', '#e9e4d8', 0.85); kraft = flat('kraft', '#a57f55', 0.85)
    for i, (x, y, r, m_, dz) in enumerate(((-0.06, 0.05, 0.05, white, 0), (0.07, 0.055, 0.045, kraft, 0), (-0.075, -0.05, 0.042, kraft, -0.005), (0.055, -0.065, 0.048, white, -0.01), (0.0, 0.0, 0.06, white, -0.045), (0.0, 0.095, 0.035, white, 0.005))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r); o = bpy.context.object; o.name = 'crump%d' % i; q = random.Random(i + 11)
        dirs = [Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized() for _ in range(80)]
        for v in o.data.vertices:         # crumpled paper: flat facets with sharp creases
            d_ = v.co.normalized(); dd = sorted((d_.dot(c_) for c_ in dirs), reverse=True); v.co = d_ * r * (0.72 + 0.55 * (dd[0] - dd[1]) + 0.16 * q.random() * 0.4)
        o.data.materials.append(m_); o.parent = B; o.location = (x, y, zf - 0.02 + dz)
    lay('yellow_onion', B, 0.105, -0.005, zf - 0.015, (0.6, 0.2, 0), 0.9); lay('food_lime_01', B, -0.10, 0.005, zf - 0.01, (0.4, 1.2, 0), 0.8); sheet('b_rec', 0.06, 0.14, 'receipt', B, (0.03, -0.055, zf + 0.030), (0.25, 0.1, 1.2), 0.10, 0.004, 8)
    L = empty('lid', (0, br - 0.004, bh + 0.010), B); G['lid'] = L
    box('lid_h', (0.075, 0.016, 0.020), (0, br + 0.006, bh + 0.004), flat('bin_h', '#8f8d86', 0.35, coat=0.2), B)      # the hinge
    o = cyl('lid_d', br + 0.004, 0.014, (0, -br + 0.004, 0.007), flat('bin_w', '#d9d6cc', 0.35, coat=0.4), L, verts=96); bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.004; bv.segments = 3; smooth(o)
    # the phone on the worktop
    ph = box('ph_body', (0.075, 0.158, 0.008), (0.0, 0.232, TOP + 0.0045), flat('ph_b', '#101215', 0.25, metal=0.8, coat=0.6), R, bevel=0.0035); G['ph'] = ph; ph.rotation_euler = (0, 0, -0.07)
    G['scr'] = img_plane('ph_scr', 0.0705, 0.0705 * 1748 / 828, 'phone.f0', ph, (0, 0, 0.0043), strength=0.85)
    # the light: a big soft window on the left, a warm lamp over the worktop, a faint cool fill from the room
    a = light('k_win', 'AREA', kt(-2.1, -0.9, 2.0), 62, (0.86, 0.92, 1.0), shape='RECTANGLE', size=1.5, size_y=1.3); kit.aim(a, kt(0, 0.1, 0.9))
    a = light('k_lamp', 'AREA', kt(0.55, -0.35, 2.15), 26, (1.0, 0.74, 0.46), shape='DISK', size=0.42); kit.aim(a, kt(0.0, 0.0, 0.85))
    a = light('k_wash', 'AREA', kt(0.9, -1.3, 2.3), 6, (1.0, 0.86, 0.70), size=1.6); kit.aim(a, kt(0, WALL, 1.6))
    a = light('k_binl', 'AREA', kt(2.35, -1.15, 1.7), 14, (1.0, 0.82, 0.6), size=0.5); kit.aim(a, kt(1.75, -0.55, 0.3))
    for o in bpy.data.objects:
        if o.name.startswith('k_') and o.type == 'LIGHT': o.visible_camera = False
    return G

# ---------- the dark space: thousands of cards ----------
FO = Vector((0.0, 400.0, 40.0)); FK = 4.0            # the cards here are 4 x real size
def build_field():
    G = {'cards': []}
    bpy.ops.mesh.primitive_plane_add(size=1); b = bpy.context.object; b.name = 'f_floor'; b.scale = (90, 90, 1); b.location = FO + Vector((0, 20, -0.55)); b.data.materials.append(flat('f_floor', '#0a1018', 0.32))
    me = card_mesh(FK, name='f_card'); q = random.Random(12)
    dx, dy = 0.44, 0.40
    for r in range(46):
        for c in range(-19, 20):
            if abs(c) > 4 + r * 0.42: continue
            o = bpy.data.objects.new('f_%d_%d' % (r, c), me); bpy.context.collection.objects.link(o)
            o.location = FO + Vector((c * dx + (dx / 2 if r % 2 else 0), r * dy, 0)); o['z0'] = q.uniform(-0.03, 0.03); o['ph'] = q.uniform(0, 6.28); o['d'] = math.hypot(c * dx, r * dy)
            o.rotation_euler = (math.radians(62) + q.uniform(-.05, .05), q.uniform(-.05, .05), q.uniform(-.06, .06)); G['cards'].append(o)
    bpy.ops.mesh.primitive_plane_add(size=1); b = bpy.context.object; b.name = 'f_back'; b.scale = (120, 60, 1); b.location = FO + Vector((0, 24, 20)); b.rotation_euler = (math.radians(90), 0, 0); b.data.materials.append(flat('f_back', '#04070c', 0.95))
    a = light('f_key', 'AREA', tuple(FO + Vector((-5.5, -4.5, 6.5))), 1000, (1.0, 0.90, 0.78), size=6.0); kit.aim(a, tuple(FO + Vector((0, 5, 0))))
    a = light('f_rim', 'AREA', tuple(FO + Vector((3.0, 17.0, 9.0))), 900, (0.45, 0.65, 1.0), size=7); kit.aim(a, tuple(FO + Vector((0, 6, 0))))
    return G

# ---------- the map: the card's back, 10 x real size, the outline raised, five lamps ----------
MO_ = Vector((0.0, 460.0, 40.0)); MK = 10.0; MAPPOS = (0.56, 0.50, 0.80)
def build_map():
    G = {}; J = json.load(open(os.path.join(HERE, 'dk_map.json')))
    import bmesh
    w, h = CARD[0] * MK, CARD[1] * MK; H = h * MAPPOS[2]; ox, oy = (MAPPOS[0] - 0.5) * w, (0.5 - MAPPOS[1]) * h
    o = new_card('m_card', card_mesh(MK, front='cardplain', back='cardplain', name='m_card')); o.location = MO_
    cu = bpy.data.curves.new('m_dk', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = 0.5; cu.bevel_depth = 0.0012; cu.bevel_resolution = 2
    for r in J['rings']:
        s = cu.splines.new('POLY'); s.points.add(len(r) - 1); s.use_cyclic_u = True
        for p, (x, y) in zip(s.points, r): p.co = (ox + x * H, oy + y * H, 0, 1)
    m = bpy.data.objects.new('m_dk', cu); bpy.context.collection.objects.link(m); m.location = MO_; cu.materials.append(flat('m_white', '#eef3fb', 0.45, coat=0.2)); G['dk'] = m
    G['pins'] = []; lampm = look.plain('m_lamp', (1.0, 0.78, 0.25), 0.3, emit=(1.0, 0.50, 0.06), es=2.2); stem = flat('m_stem', '#1b2430', 0.3, metal=0.7)
    off = {'Odense A': (-0.0085, 0.0), 'Odense B': (0.0085, -0.004)}          # two places in Odense, drawn side by side
    for k in ('Aalborg', 'Aarhus', 'Odense A', 'Odense B', 'København'):
        x, y = J['places'][k]; dx, dy = off.get(k, (0, 0)); e = empty('pin_' + k); e.location = MO_ + Vector((ox + x * H + dx, oy + y * H + dy, 0.0)); 
        cyl('pin_s', 0.0016, 0.05, (0, 0, 0.025), stem, e, verts=16); sph('pin_l', 0.0088, (0, 0, 0.054), lampm, e)
        l = light('pin_g', 'POINT', (0, 0, 0.075), 0.0, (1.0, 0.70, 0.28), e, shadow_soft_size=0.02); G['pins'].append((k, e, l))
    G['labs'] = []
    for k, key_, dx, dy in (('Aalborg', 'lab_aal', 0.078, 0.004), ('Aarhus', 'lab_aar', -0.070, 0.004), ('Odense A', 'lab_ode', -0.045, -0.052), ('København', 'lab_kbh', -0.004, 0.048)):
        x, y = J['places'][k]; mt = tex_pbr(key_, 0.5, emit=0.55, alpha=True); pw, ph_ = mt.node_tree.nodes['Image Texture'].image.size
        bpy.ops.mesh.primitive_plane_add(size=1); q = bpy.context.object; q.name = key_
        for v in q.data.vertices: v.co.x *= pw * 0.00016; v.co.y *= ph_ * 0.00016
        q.data.materials.append(mt); q.location = MO_ + Vector((ox + x * H + dx, oy + y * H + dy, 0.046)); q.visible_shadow = False; G['labs'].append((k, q))
    bpy.ops.mesh.primitive_plane_add(size=1); b = bpy.context.object; b.name = 'm_floor'; b.scale = (12, 12, 1); b.location = MO_ + Vector((0, 0, -0.03)); b.data.materials.append(flat('m_floor', '#1c4380', 0.55))
    a = light('m_key', 'AREA', tuple(MO_ + Vector((-0.9, 0.5, 1.0))), 11, (1.0, 0.92, 0.82), size=0.5); kit.aim(a, tuple(MO_)); G['key'] = a
    a = light('m_rim', 'AREA', tuple(MO_ + Vector((0.9, 1.0, 0.5))), 8, (0.5, 0.68, 1.0), size=0.6); kit.aim(a, tuple(MO_))
    a = light('m_pool', 'AREA', tuple(MO_ + Vector((0.0, 0.0, 1.9))), 16, (0.62, 0.78, 1.0), shape='DISK', size=0.5); a.visible_glossy = False; kit.aim(a, tuple(MO_))      # a pool of light round the card: no black bands
    G['c'] = MO_ + Vector((ox, oy, 0)); return G

# ---------- the bus shot: the cards fly in through the front door ----------
BX = -0.35                                            # the bus's x: its front door centre is at 2.85 + BX
NB = 110; BK = 3.6
def build_stream():
    me = card_mesh(BK, name='b_card'); L = []
    q = random.Random(5)
    for i in range(NB):
        o = new_card('b_%d' % i, me); L.append((o, q.uniform(0, 1), Vector((q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(-1, 1))).normalized(), q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(3.0, 6.0)))
    return L

def build(ids, mblur):
    LOG['sets'] = ids; base16(mblur); S['props'] = []
    if {'drawer', 'cal', 'bin', 'phone', 'end'} & set(ids): S['kit'] = build_kitchen(ids); S['card'] = new_card('hero_card')
    if 'field' in ids: S['field'] = build_field()
    if 'map' in ids: S['map'] = build_map()
    if 'bus' in ids:
        S['bus'] = build_bus('Bus'); S['stream'] = build_stream(); look.hero_light(STOP)
        if S['bus'].get('parts', {}).get('driver') is not None: S['bus']['parts']['driver'].hide_render = True

# ---------- the card's own path in the kitchen (position + turn), one smooth curve through the beats ----------
def qe(rx, ry, rz): return Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_quaternion()
LIE = (Vector((CX, CY, DZ0 + 0.031)), qe(9, -7, 14))                           # in the open drawer, on top of the things
SHOWF = (Vector((0.0, -0.215, 1.035)), qe(42, 0, 0))                            # lifted out, front to us
SHOWB = (Vector((0.0, -0.215, 1.045)), qe(42, 0, 0) @ qe(0, 180, 0))            # turned: the map
UPB = (Vector((0.048, 0.02, 1.500)), qe(80, 0, -7) @ qe(0, 180, 0))             # up by the calendar
CALP = Vector((0.076, 0.36, 1.470))                                               # by the calendar's empty corner
def bob(t, a=1.0): return Vector((0.0016 * math.sin(t * 1.1), 0.001 * math.sin(t * 0.8 + 1), 0.0022 * math.sin(t * 1.5))) * a
def wob(t, a=1.0): return qe(1.3 * a * math.sin(t * 1.2 + 0.5), 1.8 * a * math.sin(t * 0.9), 0.8 * a * math.sin(t * 0.7))
def drawer_y(t):
    if t < 20: return -OPEN * lerp(0.60, 1.0, eo(rm(t, C['open'] - 0.05, C['opened'])))
    return -OPEN * (1 - eio(rm(t, C['shut'], C['shutEnd'])))
def hero(t, sid):
    o = S['card']; G = S['kit']; o.parent = None
    if sid in ('drawer', 'end'):
        base = Vector((LIE[0].x, drawer_y(t) + OPEN + LIE[0].y, LIE[0].z)); q = LIE[1]; p = base
        if sid == 'drawer':
            u = eio5(rm(t, C['reach'] + 0.25, C['turn'])); p = base.lerp(SHOWF[0], u) + Vector((0, -0.02 * math.sin(math.pi * u), 0)); q = LIE[1].slerp(SHOWF[1], u)
            v = eio5(rm(t, C['turn'] - 0.05, C['turned']))
            if v > 0: q = SHOWF[1] @ qe(0, 180 * v, 0); p = SHOWF[0].lerp(SHOWB[0], v)
            w_ = eio5(rm(t, C['up'] - 0.1, C['up'] + 1.35))
            if w_ > 0: p = SHOWB[0].lerp(UPB[0], w_); q = SHOWB[1].slerp(UPB[1], w_)
            k = u; p = p + bob(t, k); q = q @ wob(t, k)
        if sid == 'end': p = Vector((0.004, 0.075, TOP + 0.0006)); q = qe(0, 0, 7)      # Mads 22 Dec 2026: the card stays out on the worktop, the drawer shuts without it
        o.location = KO + p; o.rotation_quaternion = q
    elif sid == 'cal':
        o.location = KO + CALP + bob(t); o.rotation_quaternion = UPB[1] @ wob(t)
    elif sid == 'bin':
        B = G['bin'].location; u = rm(t, C['fall'], C['land']); f = u * u; rest = B + Vector((0.004, -0.012, G['bin_floor'] + 0.052))
        s_ = rm(t, C['land'], C['land'] + 0.22); top = rest + Vector((-0.02, 0.03, 0.34))
        p = top.lerp(rest, f) + Vector((0, 0, 0.010 * math.sin(math.pi * s_) * (1 - s_)))
        q0, q1 = qe(-50, 40, -60), qe(13, 9, -14); q = q0.slerp(q1, eo(u)) @ qe(5 * math.sin(math.pi * 2 * s_) * (1 - s_), 0, 0)
        o.location = KO + p; o.rotation_quaternion = q
    elif sid == 'phone':
        o.location = k3(-0.004, 0.151, TOP + 0.0086); o.rotation_quaternion = qe(0, 0, 5) @ qe(15.8, 0, 0)      # leaning on the phone's bottom edge, below the button: both stay above the captions

PHONE_KEYS = [(0.0, 'phone.f0'), (C['type'], 'phone.f1'), (C['type'] + 0.30, 'phone.f2'), (C['type'] + 0.62, 'phone.f3'), (C['send'], 'phone.f4')]
def kitchen_scene(t, sid):
    env('kitchen'); G = S['kit']; G['drawer'].location.y = drawer_y(t) if sid in ('drawer', 'end') else 0.0
    # calendar: page i turns up over the wire in its own slot; June stays
    n = 6; t0, t1 = C['flip'], C['june'] + 0.12; dt = (t1 - t0) / (n + 1.2)
    for i, h in enumerate(G['pages']):
        u = eio(rm(t, t0 + i * dt, t0 + i * dt + 2.2 * dt)) if (i < n and sid not in ('drawer',)) else 0.0
        h.rotation_euler = (math.radians(-178 * u), 0, 0)                      # up and over: it ends behind the board line, above the wire
        k = 1 - eio(rm(u, 0.55, 1.0)); h.scale = TINY if k < 0.004 else (1, max(k, 0.01), max(k, 0.01))      # past the top it slips away over the wire
    r = G['ring'].data; r.bevel_factor_end = eio(rm(t, C['ring'], C['ring'] + 0.42)) if sid not in ('drawer',) else 0.0
    G['ring'].scale = (1, 1, 1) if r.bevel_factor_end > 0.001 else TINY
    if sid == 'bin': G['lid'].rotation_euler = (math.radians(-108 * (1 - eio(rm(t, C['lid'], C['lidShut'])))), 0, 0)
    else: G['lid'].rotation_euler = (0, 0, 0)
    for o in [G['ph']] + list(G['ph'].children): o.hide_render = sid != 'phone'
    if sid == 'phone':
        k = [k_ for t_, k_ in PHONE_KEYS if t >= t_][-1]; show(G['scr'], k)
    hero(t, sid)
def field_scene(t):
    env('space'); a, b = SPAN['field']
    for o in S['field']['cards']:
        o.location.z = FO.z + o['z0'] + 0.02 * math.sin(t * 1.3 + o['ph']) - 0.45 * (1 - eo(rm(t, a - 0.05 + 0.10 * o['d'], a + 0.55 + 0.10 * o['d'])))
def bus_scene(t):
    env('day'); door = 1 - eio(rm(t, C['doors'] + 0.06, C['doors'] + 0.5)); pose_bus(S['bus'], BX, 0.0, door=door)
    a = C['stream']; span = C['doors'] - a; inn = Vector((2.85 + BX, LANE_Y + 0.15, 1.35)); door_p = Vector((2.85 + BX, LANE_Y - 1.32, 1.45))
    for o, u0, ax, jx, jz, spin in S['stream']:
        T = 1.25; s0 = a - 0.7 + (span + 0.7 - T * 0.9) * u0; u = (t - s0) / T
        if u <= 0 or u >= 1: o.location = (0, 0, -100); continue
        st = Vector((0.6 + BX + 1.5 * jx, -8.0, 2.2 + 1.0 * jz)); m1 = Vector((2.55 + BX + 0.7 * jx, -5.2, 2.3 + 0.6 * jz)); d_ = door_p + Vector((0.20 * jx, 0, 0.40 * jz)); e_ = inn + Vector((0.2 * jx, 0.3, 0.3 * jz))
        v = u * (0.55 + 0.45 * u)                                            # a little faster towards the door
        P = [st, m1, d_, e_]; o.location = P[0] * (1 - v) ** 3 + P[1] * 3 * v * (1 - v) ** 2 + P[2] * 3 * v * v * (1 - v) + P[3] * v ** 3
        o.rotation_quaternion = Quaternion(ax, spin * t) @ qe(60, 0, 20 * jx)
        if 'check' in kit.argv and abs(o.location.y - (LANE_Y - 1.28)) < 0.16 and (abs(o.location.x - 2.85 - BX) > 0.50 or not 0.75 < o.location.z < 2.25): LOG['busdoor'] = LOG.get('busdoor', 0) + 1; print('SIDE', round(t, 2), o.name, tuple(round(v_, 2) for v_ in o.location))
def map_scene(t):
    env('space'); G = S['map']; a, b = SPAN['map']
    up = eo(rm(t, a - 0.15, a + 0.75)); G['dk'].scale = (1, 1, 0.002 + 0.040 * up)          # extrude 0.5 each way -> 2 cm relief
    for i, (k, e, l) in enumerate(G['pins']):
        t0 = C['pins'] + 0.15 * i; s_ = eb(rm(t, t0, t0 + 0.30)); e.scale = (max(1e-4, s_),) * 3; e.location.z = MO_.z + 0.02 * up
        l.data.energy = 0.10 * eo(rm(t, t0 + 0.08, t0 + 0.35)) * (1 + 0.06 * math.sin(t * 5 + i))
    for k, q in G['labs']:
        i = [p[0] for p in G['pins']].index(k); t0 = C['pins'] + 0.15 * i + 0.12; s_ = eo(rm(t, t0, t0 + 0.28)); q.scale = (max(1e-4, s_),) * 3

# ---------- camera ----------
F = cam.F
class keys(cam.Preset):
    """one continuous move through several framings: each leg is eased and hands over to the next while it still moves"""
    kind, move = 'path', True
    def __init__(self, K_, amp=0.0012): self.K, self.amp = K_, amp
    def __call__(self, t, a, b):
        f = self.K[0][2]
        for t0, t1, g in self.K[1:]:
            u = rm(t, t0, t1)
            if u > 0: f = cam.blend(f, g, eio5(u))
        return f.moved(loc=f.loc + cam.drift(t, 1.0, self.amp))
SH = 0.03
D_A = F(kt(0.0, -0.500, 1.215), kt(0.0, -0.165, 0.770), 31, 5.6, kt(CX, -0.2, 0.75), SH)       # the whole open drawer
D_B = F(kt(0.010, -0.420, 1.120), kt(0.012, -0.200, 0.765), 34, 4.0, kt(CX, -0.2, 0.75), SH)   # in on the card
D_C = F(kt(0.0, -0.470, 1.290), kt(0.0, -0.215, 1.030), 42, 5.0, kt(0, -0.215, 1.04), SH)       # the card held up to us
D_C2 = F(kt(0.0, -0.425, 1.245), kt(0.0, -0.215, 1.032), 42, 5.0, kt(0, -0.215, 1.04), SH)      # slowly closer while the map is read, so the camera follows the card without a stop
D_D = F(kt(-0.01, -0.46, 1.60), kt(0.0, WALL, 1.540), 38, 18.0, kt(0.05, 0.02, 1.500), SH)       # card and calendar
CAL_A = F(kt(0.014, -0.34, 1.60), kt(0.024, WALL, 1.530), 38, 8.0, kt(0, WALL, 1.6), SH)
CAL_B = F(kt(0.028, -0.17, 1.59), kt(0.030, WALL, 1.520), 38, 8.0, kt(0, WALL, 1.6), SH)
FA = F(tuple(FO + Vector((0.0, -0.95, 0.42))), tuple(FO + Vector((0, 0, 0.0))), 42, 4.0, tuple(FO), 0.05)
FB = F(tuple(FO + Vector((0.0, -2.9, 3.1))), tuple(FO + Vector((0, 5.0, -0.2))), 30, 8.0, tuple(FO + Vector((0, 3, 0))), 0.05)
BUS_A = F((1.15, -7.6, 1.75), (2.15, LANE_Y, 1.62), 30, 5.6, (2.5, LANE_Y - 1.3, 1.5), 0.15)
BUS_B = F((1.45, -6.9, 1.70), (2.30, LANE_Y, 1.62), 31, 5.6, (2.5, LANE_Y - 1.3, 1.5), 0.15)
_b = Vector((1.75, -0.55, 0))
BIN_A = F(kt(1.62, -1.02, 1.02), kt(1.75, -0.545, 0.33), 38, 5.6, kt(1.75, -0.55, 0.30), SH)
BIN_B = F(kt(1.66, -0.94, 0.93), kt(1.75, -0.545, 0.33), 38, 5.6, kt(1.75, -0.55, 0.30), SH)
PH_A = F(kt(0.0, 0.052, 1.300), kt(0.0, 0.196, TOP), 44, 8.0, kt(0.0, 0.2, TOP), SH)
PH_B = F(kt(0.0, 0.072, 1.255), kt(0.0, 0.200, TOP), 44, 8.0, kt(0.0, 0.2, TOP), SH)
_mc = MO_ + Vector(((MAPPOS[0] - 0.5) * CARD[0] * MK - 0.032, 0, 0))
MAP_A = F(tuple(_mc + Vector((0.02, -0.56, 0.82))), tuple(_mc + Vector((0.0, -0.02, 0))), 38, 6.3, tuple(_mc), SH)
MAP_B = F(tuple(_mc + Vector((0.0, -0.34, 1.02))), tuple(_mc + Vector((0.0, -0.01, 0))), 38, 6.3, tuple(_mc), SH)
E_A = F(kt(0.0, -0.560, 1.330), kt(0.0, -0.190, 0.775), 30, 5.6, kt(CX, -0.2, 0.75), SH)
E_0 = F(kt(0.006, -0.500, 1.215), kt(0.006, -0.190, 0.770), 30, 5.6, kt(CX, -0.2, 0.75), SH)       # already pulling back from the card when the shot starts
E_B = F(kt(0.0, -0.820, 1.330), kt(0.0, -0.02, 0.860), 32, 5.6, kt(0, -0.02, 0.80), SH)
def sg(place, sid, preset, subj): return cam.seg(place, SPAN[sid][0], SPAN[sid][1], preset, name=sid, subject=tuple(subj))
CAMS = [
    sg('kitchen', 'drawer', keys([(0, 0, D_A), (0.10, 4.30, D_B), (C['reach'] - 0.10, C['turn'] + 0.45, D_C), (C['turn'] + 0.10, C['up'] + 0.40, D_C2), (C['up'] - 0.35, C['up'] + 1.6, D_D)]), k3(0, -0.2, 0.8)),
    sg('field', 'field', cam.pull(FA, FB, t0=0.10, t1=SPAN['field'][1] - SPAN['field'][0] + 0.3), FO),
    sg('wall', 'cal', cam.push(CAL_A, CAL_B), k3(0, WALL, 1.6)),
    sg('street', 'bus', cam.push(BUS_A, BUS_B), (2.5, LANE_Y - 1.3, 1.5)),
    sg('bin', 'bin', cam.push(BIN_A, BIN_B), k3(1.75, -0.55, 0.3)),
    sg('worktop', 'phone', cam.push(PH_A, PH_B), k3(0.03, 0.19, TOP)),
    sg('map', 'map', cam.pull(MAP_A, MAP_B, t0=0.0, t1=C['pins'] + 0.4 - SPAN['map'][0]), _mc),
    sg('kitchen', 'end', keys([(0, 0, E_0), (SPAN['end'][0] - 0.6, C['shut'] + 0.10, E_A), (C['shut'] - 0.75, C['shutEnd'] + 0.35, E_B)]), k3(0, -0.2, 0.8)),
]

# ---------- every frame ----------
def pose(scene, *args):
    t = scene.frame_current_final / FPS; sid = kit.shot_at(TL['shot_list'], t)[0]
    if sid == 'field': field_scene(t)
    elif sid == 'bus': bus_scene(t)
    elif sid == 'map': map_scene(t)
    else: kitchen_scene(t, sid)
    c_ = cam.at(CAMS, t); aim(S['cam'], c_[0], c_[1], c_[2], c_[3], c_[4], t, shake=c_[5])
    bpy.context.view_layer.update()

if 'camcheck' in kit.argv: print(cam.check(CAMS))
else:
    run_long(build, pose, RENDERS, HERE)
    if kit.argv and kit.argv[0] == 'check': print('BUSDOOR', LOG.get('busdoor', 0), 'cards through the bus side;', 'CHECK', LOG.get('check'))
