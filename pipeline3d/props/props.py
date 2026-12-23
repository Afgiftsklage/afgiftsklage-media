# pipeline3d/props/props.py: real-looking transit machines for the Blender Reels and long videos (Mads 10 Dec 2026:
# "Walk is a lot better now. Perhaps make the machines more real too then? like the ticket machine and the ticket checker?")
#
# Modelled on photos of the readers and machines people in Denmark know (see PROPS.md), but generic: no logos, no brand
# names, no operator colours on the machines. Real materials for Cycles (look=1): powder-coated metal with orange peel,
# brushed steel with fingerprints, scuffed ABS plastic, rubber, a lens over a lit card ring, screens behind cover glass
# with smudges, matte printed labels. Every material is flagged afk_pro, so look.py leaves it alone. No Pillow: screens
# and labels are the pre-drawn PNGs in tex/ (redraw with bake_tex.py in the cloud).
#
# Convention: every prop stands on its root empty at the floor; its FRONT faces +X before `face` turns it (face = the
# direction the front looks, radians, 0 = +x: the same convention as human.pose). Width runs along Y, up is Z. Metres.
#
#   import props                                    # pipeline3d/props on sys.path
#   R = props.stander((x, y, 0), face, kind='in')   # free-standing check-in pole (classic, blue light ring); kind 'in'|'out'|'both'
#   R = props.stander(..., style='touch')           # the newer slim stand with a touch screen (one stand for in and out)
#   R = props.pole_reader((x, y, floor), face)      # bus reader clamped to a yellow grab pole (pole=False: clamp only)
#   R = props.wall_reader((x, y, 0), face)          # the same reader on a wall bracket (station, metro)
#   M = props.ticket_machine((x, y, 0), face)       # free-standing ticket machine
#   props.state(R, 'idle'|'in'|'out'|'error', k)    # reader: screen image + ring colour, k 0..1 blends the flash in
#   props.screen(R, 'machine_pay')                  # any tex/ name (or a full path to a Reel's own PNG)
#   props.ticket_out(M, u)                          # a ticket slides out of the slot (u 0..1)
#   props.tap(R)                                    # world point on the card target, for human.tap_card(P, props.tap(R), k)
#   S = props.scanner()                             # the inspector's rugged handheld (long axis +Y, screen +Z, window at +Y)
#   props.upgrade_scanner(P)                        # after human.add_scanner(P): swaps in this model, keeps P['scanner_screen']
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'tex')
COL = {}

def _srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def _c(v): return _srgb(v) if isinstance(v, str) else tuple(v)

def _coll():
    c = COL.get('c')
    if c is None or c.name not in bpy.data.collections:
        c = bpy.data.collections.new('Props'); bpy.context.scene.collection.children.link(c); COL['c'] = c
    return c

# ================================================================ materials (Cycles first; EEVEE still reads them)
MATS = {}
def _nodes(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.name = 'Principled BSDF'
    nt.links.new(b.outputs[0], o.inputs[0]); return nt, b
def _in(b, *names):
    for n in names:
        if n in b.inputs: return b.inputs[n]
def _noise(nt, scale, detail=3.0, stretch=None, co=None):
    tc = co or nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    src = tc.outputs['Object'] if hasattr(tc, 'outputs') and 'Object' in tc.outputs else tc
    if stretch:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
        nt.links.new(src, mp.inputs['Vector']); nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    else: nt.links.new(src, nz.inputs['Vector'])
    return nz, tc
def _range(nt, src, a, b, lo=0.0, hi=1.0):
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    mr.inputs['To Min'].default_value = a; mr.inputs['To Max'].default_value = b; mr.clamp = True
    nt.links.new(src, mr.inputs['Value']); return mr.outputs['Result']

def mat(name, col, rough=0.5, metal=0.0, coat=0.0, coat_rough=0.08, rvar=0.0, rscale=8.0, bump=0.0, bscale=600.0,
        brushed=False, ao=0.0, smudge=0.0, emit=None, es=0.0, trans=0.0, ior=1.45, sss=0.0, sheen=0.0):
    """one physically based surface. rvar: patchy roughness (wear, smudges) at rscale; bump: fine grain (orange peel,
    plastic texture) at bscale; brushed: streaky steel along the face; ao: darker dirt in corners (Cycles AO);
    smudge: fingerprints on the coat (screens, glass, steel)"""
    key = name
    if key in MATS and MATS[key].name in bpy.data.materials: return MATS[key]
    m = bpy.data.materials.new('pr_' + name); nt, b = _nodes(m); m['afk_pro'] = 1
    col = _c(col)
    _in(b, 'Base Color').default_value = (*col[:3], 1); _in(b, 'Roughness').default_value = rough
    _in(b, 'Metallic').default_value = metal
    if coat: _in(b, 'Coat Weight', 'Coat').default_value = coat; _in(b, 'Coat Roughness').default_value = coat_rough
    if trans: _in(b, 'Transmission Weight', 'Transmission').default_value = trans; _in(b, 'IOR').default_value = ior
    if sss: _in(b, 'Subsurface Weight', 'Subsurface').default_value = sss
    if sheen: _in(b, 'Sheen Weight', 'Sheen').default_value = sheen
    if emit is not None:
        _in(b, 'Emission Color').default_value = (*_c(emit)[:3], 1); _in(b, 'Emission Strength').default_value = es
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if brushed:      # long streaks: noise squashed along one axis (the face's width), feeding roughness and a faint bump
        nz, _ = _noise(nt, 320.0, 4.0, stretch=(1.0, 0.006, 1.0), co=tc)
        nt.links.new(_range(nt, nz.outputs['Fac'], rough * 0.85, rough * 1.15, 0.3, 0.7), _in(b, 'Roughness'))
        bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.015; bm_.inputs['Distance'].default_value = 0.0004
        nt.links.new(nz.outputs['Fac'], bm_.inputs['Height']); nt.links.new(bm_.outputs[0], _in(b, 'Normal'))
    elif rvar:
        nz, _ = _noise(nt, rscale, 4.0, co=tc)
        nt.links.new(_range(nt, nz.outputs['Fac'], rough * (1 - rvar), rough * (1 + rvar) + 0.05 * rvar, 0.35, 0.68), _in(b, 'Roughness'))
    if bump and not brushed:
        nz2, _ = _noise(nt, bscale, 2.0, co=tc)
        bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = bump; bm_.inputs['Distance'].default_value = 0.0005
        nt.links.new(nz2.outputs['Fac'], bm_.inputs['Height']); nt.links.new(bm_.outputs[0], _in(b, 'Normal'))
    if smudge:       # fingerprints and wipes: blotchy rougher patches on the clear coat (or the steel itself)
        nz3, _ = _noise(nt, 22.0, 6.0, co=tc)
        mr = _range(nt, nz3.outputs['Fac'], 0.02, 0.02 + 0.35 * smudge, 0.52, 0.7)
        nt.links.new(mr, _in(b, 'Coat Roughness') if coat else _in(b, 'Roughness'))
    if ao:           # dirt that collects in corners and seams
        a = nt.nodes.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = 0.04; a.only_local = True
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['A'].default_value = (*col[:3], 1); mx.inputs['B'].default_value = (*col[:3], 1)
        inv = _range(nt, a.outputs['AO'], ao, 0.0)
        nt.links.new(inv, mx.inputs['Factor'])
        dk = nt.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MIX'
        dk.inputs['A'].default_value = (*col[:3], 1); dk.inputs['B'].default_value = (col[0] * 0.35, col[1] * 0.33, col[2] * 0.3, 1)
        nt.links.new(inv, dk.inputs['Factor']); nt.links.new(dk.outputs['Result'], _in(b, 'Base Color'))
    MATS[key] = m; return m

def _img(path):
    p = path if os.path.isabs(path) else os.path.join(TEX, path if path.endswith('.png') else path + '.png')
    return bpy.data.images.load(p, check_existing=True)

def screen_mat(name, image, strength=1.4, smudge=0.6):
    """a display: the picture is light from behind black glass; the glass reflects and shows fingerprints"""
    m = bpy.data.materials.new('pr_scr_' + name); nt, b = _nodes(m); m['afk_pro'] = 1
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(image); t.name = 'img'; t.interpolation = 'Cubic'
    _in(b, 'Base Color').default_value = (0.005, 0.005, 0.006, 1); _in(b, 'Roughness').default_value = 0.25
    _in(b, 'Coat Weight', 'Coat').default_value = 1.0; _in(b, 'Coat Roughness').default_value = 0.03
    nt.links.new(t.outputs[0], _in(b, 'Emission Color')); _in(b, 'Emission Strength').default_value = strength
    if smudge:
        nz, _ = _noise(nt, 18.0, 6.0)
        nt.links.new(_range(nt, nz.outputs['Fac'], 0.02, 0.02 + 0.3 * smudge, 0.5, 0.72), _in(b, 'Coat Roughness'))
    return m

def print_mat(name, image, rough=0.62, glow=0.0):
    """a printed label or sticker: the picture is the colour of the surface (matte), not light"""
    m = bpy.data.materials.new('pr_prt_' + name); nt, b = _nodes(m); m['afk_pro'] = 1
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(image); t.name = 'img'
    nt.links.new(t.outputs[0], _in(b, 'Base Color')); _in(b, 'Roughness').default_value = rough
    if glow: nt.links.new(t.outputs[0], _in(b, 'Emission Color')); _in(b, 'Emission Strength').default_value = glow
    return m

def set_image(m, image):
    t = m.node_tree.nodes.get('img')
    if t: t.image = _img(image)

def materials():
    """the shared surfaces (made once per file)"""
    return dict(
        coat_blue=mat('coat_blue', '#1d2c44', 0.42, coat=0.25, rvar=0.35, rscale=6, bump=0.08, bscale=900, ao=0.5),
        coat_graphite=mat('coat_graphite', '#2b3037', 0.45, coat=0.2, rvar=0.35, rscale=6, bump=0.08, bscale=900, ao=0.5),
        coat_dark=mat('coat_dark', '#16191d', 0.5, coat=0.15, rvar=0.3, bump=0.06, bscale=900, ao=0.4),
        steel=mat('steel', '#b9bcc0', 0.26, metal=1.0, brushed=True, ao=0.35),
        steel_dark=mat('steel_dark', '#7c8085', 0.32, metal=1.0, rvar=0.4, rscale=12, ao=0.3),
        chrome=mat('chrome', '#d8dadc', 0.12, metal=1.0, rvar=0.5, rscale=14, smudge=0.4),
        abs_grey=mat('abs_grey', '#6d7680', 0.48, rvar=0.35, rscale=9, bump=0.12, bscale=1400, ao=0.6),
        abs_dark=mat('abs_dark', '#262b31', 0.42, rvar=0.35, rscale=9, bump=0.1, bscale=1400, ao=0.5),
        abs_black=mat('abs_black', '#121417', 0.38, rvar=0.3, rscale=9, bump=0.08, bscale=1400, ao=0.4),
        rubber=mat('rubber', '#141516', 0.78, rvar=0.2, bump=0.15, bscale=800, ao=0.3),
        key_grey=mat('key_grey', '#a7adb4', 0.35, metal=0.9, rvar=0.4, rscale=40),
        key_red=mat('key_red', '#c9302c', 0.4, coat=0.4), key_yel=mat('key_yel', '#e3b51e', 0.4, coat=0.4),
        key_grn=mat('key_grn', '#2f9e55', 0.4, coat=0.4),
        lens=mat('lens', '#f2f6fa', 0.03, trans=1.0, ior=1.49, coat=0.0, smudge=0.5),
        frost=mat('frost', '#f4f7fb', 0.35, emit='#eaf3ff', es=1.2, sss=0.0),
        slot=mat('slot', '#050506', 0.6),
        yellow_pole=mat('yellow_pole', '#e7b21c', 0.3, coat=0.6, coat_rough=0.1, rvar=0.4, rscale=10, smudge=0.4),
        bolt=mat('bolt', '#8d9196', 0.3, metal=1.0),
        paper=mat('paper', '#f3f1ea', 0.75, sheen=0.3),
        amber_led=mat('amber_led', '#3a2a10', 0.3, emit='#ffb347', es=2.5),
        red_win=mat('red_win', '#2a0606', 0.08, coat=1.0, emit='#ff2a1a', es=0.6),
    )

def ring_mat(name, col='#2f86ff', es=4.0):
    m = bpy.data.materials.new('pr_ring_' + name); nt, b = _nodes(m); m['afk_pro'] = 1
    c = _c(col); _in(b, 'Base Color').default_value = (*c, 1); _in(b, 'Roughness').default_value = 0.25
    _in(b, 'Emission Color').default_value = (*c, 1); _in(b, 'Emission Strength').default_value = es
    return m

# ================================================================ geometry
def _obj(name, bm, m, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if isinstance(m, (list, tuple)):
        for mm in m: me.materials.append(mm)
    elif m is not None: me.materials.append(m)
    o = bpy.data.objects.new(name, me); _coll().objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    return o

def _finish(bm, sharp=0.6):
    for e in bm.edges:
        e.smooth = not (e.is_manifold and e.calc_face_angle(0.0) > sharp) and e.is_manifold
    for f in bm.faces: f.smooth = True

def rbox(name, size, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), r=0.0, seg=6, edge=0.003, eseg=2, taper=(1.0, 1.0), top=False):
    """a box with rounded vertical corners (r) and softened edges (edge): size = (x depth, y width, z height),
    centred on loc (top=True: loc is the bottom centre). taper scales the top face (x, y)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if v.co.z > 0: v.co.x *= taper[0]; v.co.y *= taper[1]
        if top: v.co.z += size[2] / 2
    if r > 0:
        ed = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().z) > 0.8]
        bmesh.ops.bevel(bm, geom=ed, offset=min(r, 0.49 * min(size[0], size[1])), segments=seg, affect='EDGES', profile=0.5)
    if edge > 0:
        ed = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0.0) > 0.7]
        if ed: bmesh.ops.bevel(bm, geom=ed, offset=edge, segments=eseg, affect='EDGES', profile=0.5, clamp_overlap=True)
    _finish(bm)
    return _obj(name, bm, m, parent, loc, rot)

def cyl(name, r, depth, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=40, edge=0.0, r2=None, cap=True):
    """a cylinder along Z centred on loc (rot (0, pi/2, 0) points it along X)"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    if edge > 0:
        ed = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0.0) > 0.7]
        if ed: bmesh.ops.bevel(bm, geom=ed, offset=edge, segments=2, affect='EDGES', profile=0.5, clamp_overlap=True)
    _finish(bm, 0.9)
    return _obj(name, bm, m, parent, loc, rot)

def tube(name, r_out, r_in, depth, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=48, edge=0.0015):
    """a flat ring (annulus with thickness) along Z"""
    bm = bmesh.new()
    ring = [[], []]
    for k, rr in enumerate((r_out, r_in)):
        for z in (-depth / 2, depth / 2):
            ring[k].append([bm.verts.new((rr * math.cos(2 * math.pi * i / seg), rr * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    def quad(a, b, flip=False):
        for i in range(seg):
            j = (i + 1) % seg; vs = [a[i], a[j], b[j], b[i]]
            bm.faces.new(vs[::-1] if flip else vs)
    quad(ring[0][0], ring[0][1]); quad(ring[1][1], ring[1][0])   # outer wall, inner wall
    quad(ring[0][1], ring[1][1]); quad(ring[1][0], ring[0][0])   # top, bottom
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if edge > 0:
        ed = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0.0) > 0.7]
        bmesh.ops.bevel(bm, geom=ed, offset=edge, segments=2, affect='EDGES', profile=0.5, clamp_overlap=True)
    _finish(bm, 0.9)
    return _obj(name, bm, m, parent, loc, rot)

def dome(name, r, h, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """a shallow lens: a sphere cap of radius r (base) and height h, base on z=0, along +Z"""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context='VERTS')
    for v in bm.verts: v.co.x *= r; v.co.y *= r; v.co.z *= h
    for f in bm.faces: f.smooth = True
    return _obj(name, bm, m, parent, loc, rot)

def plane(name, w, h, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """an image panel facing +X: width w along Y (u to the right as seen from the front), height h along Z"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new(p) for p in ((0, -w / 2, -h / 2), (0, w / 2, -h / 2), (0, w / 2, h / 2), (0, -w / 2, h / 2))]
    f = bm.faces.new(vs)
    for lp, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = (u, v)
    return _obj(name, bm, m, parent, loc, rot)

def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); _coll().objects.link(o); o.parent = parent; o.location = loc; o.rotation_euler = rot
    o.empty_display_size = 0.05; return o

def _root(name, loc, face):
    r = empty(name, None, tuple(loc), (0, 0, face)); return r

def _glow(name, parent, loc, col, energy):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = _c(col); ld.shadow_soft_size = 0.03
    try: ld.use_shadow = False
    except Exception: pass
    o = bpy.data.objects.new(name, ld); _coll().objects.link(o); o.parent = parent; o.location = loc
    o.visible_camera = False
    try: o.visible_glossy = False
    except Exception: pass
    return o

def _card_target(R, name, parent, loc, rot, r=0.058, col='#2f86ff', es=4.0, glow=0.25, M=None):
    """the round card target every Danish reader has: a dark bezel, a lit coloured ring, a frosted white centre
    under a clear lens. Faces +X of `parent` after rot. Fills R['ring'], R['ring_mat'], R['tap'], R['glow']."""
    M = M or materials()
    e = empty(name, parent, loc, rot)
    tube(name + '_bezel', r * 1.18, r * 0.98, 0.008, M['abs_black'], e, (0.004, 0, 0), (0, math.pi / 2, 0))
    cyl(name + '_well', r * 1.0, 0.004, M['abs_black'], e, (0.002, 0, 0), (0, math.pi / 2, 0))
    rm = ring_mat(name, col, es)
    tube(name + '_ring', r * 0.96, r * 0.70, 0.006, rm, e, (0.006, 0, 0), (0, math.pi / 2, 0), edge=0.001)
    cyl(name + '_ctr', r * 0.69, 0.006, M['frost'], e, (0.006, 0, 0), (0, math.pi / 2, 0), edge=0.001)
    dome(name + '_lens', r * 1.0, r * 0.16, M['lens'], e, (0.009, 0, 0), (0, math.pi / 2, 0))
    t = empty(name + '_tap', e, (0.03, 0, 0)); R['tap'] = t
    R['ring'] = e; R['ring_mat'] = rm; R['ring_col'] = _c(col); R['ring_es'] = es
    R['glow'] = _glow(name + '_glow', e, (0.06, 0, 0), col, glow) if glow else None
    return e

def _screen(R, name, parent, w, h, image, loc, rot, strength=1.3, bezel=0.012, M=None, depth=0.008):
    """a display in a black bezel, set into the surface: R['screen'] (object), R['screen_mat']"""
    M = M or materials()
    e = empty(name, parent, loc, rot)
    rbox(name + '_bez', (depth, w + 2 * bezel, h + 2 * bezel), M['abs_black'], e, (-depth / 2 + 0.002, 0, 0), r=0.006, seg=3, edge=0.0015)
    sm = screen_mat(name, image, strength)
    s = plane(name + '_img', w, h, sm, e, (0.0025, 0, 0))
    R['screen'] = s; R['screen_mat'] = sm; R['screen_e'] = e
    return e

# ================================================================ the check-in stands
def stander(loc=(0, 0, 0), face=0.0, kind='in', style='classic', name=None, body=None, glow=0.25):
    """free-standing check-in pole on a platform or at a station entrance.
    classic: ~1.25 m slim post in dark blue-grey powder coat, its head tilted back to the passenger, a small colour
             display, a label strip ('ind', 'ud' or 'ind / ud') and the big lit card ring under a lens (the stands
             people knew from 2011 on).
    touch:   the newer slim stand (~1.35 m): graphite post, a portrait touch screen, the card ring below it; one stand
             for check-in and check-out."""
    M = materials(); name = name or 'stander_' + kind
    R = {'kind': 'stander', 'style': style}
    root = _root(name, loc, face); R['root'] = root
    if style == 'touch':
        bm_ = M['coat_graphite'] if body is None else mat('body_' + body, body, 0.45, coat=0.2, rvar=0.35, bump=0.08, bscale=900, ao=0.5)
        rbox(name + '_plate', (0.22, 0.26, 0.012), M['steel_dark'], root, (0, 0, 0), r=0.03, top=True)
        rbox(name + '_post', (0.075, 0.12, 1.02), bm_, root, (0, 0, 0.012), r=0.03, seg=6, top=True, taper=(1.0, 1.08))
        hd = empty(name + '_head', root, (0.01, 0, 1.03), (0, -math.radians(16), 0))
        rbox(name + '_headbox', (0.06, 0.20, 0.36), bm_, hd, (0, 0, 0.18), r=0.022, seg=5, edge=0.004)
        rbox(name + '_glass', (0.006, 0.188, 0.348), M['abs_black'], hd, (0.031, 0, 0.18), r=0.016, seg=4, edge=0.002)
        _screen(R, name + '_scr', hd, 0.15, 0.25, 'touch_idle', (0.034, 0, 0.215), (0, 0, 0), 1.2, bezel=0.004)
        _card_target(R, name + '_ct', hd, (0.034, 0, 0.055), (0, 0, 0), r=0.032, col='#f2f6ff', es=3.0, glow=glow, M=M)
        R['label'] = None
    else:
        bm_ = M['coat_blue'] if body is None else mat('body_' + body, body, 0.42, coat=0.25, rvar=0.35, bump=0.08, bscale=900, ao=0.5)
        # foot plate with four bolts
        rbox(name + '_plate', (0.24, 0.30, 0.014), M['steel_dark'], root, (0, 0, 0), r=0.035, top=True)
        for sx in (-0.085, 0.085):
            for sy in (-0.11, 0.11):
                cyl(name + '_bolt', 0.009, 0.008, M['bolt'], root, (sx, sy, 0.017), seg=6, edge=0.001)
        # the post: a soft lozenge in plan, a little wider towards the top
        rbox(name + '_post', (0.12, 0.17, 0.98), bm_, root, (0, 0, 0.014), r=0.05, seg=8, top=True, taper=(1.06, 1.12))
        # a light strip down the front edge (the blue glow on the side of the real stands)
        rbox(name + '_strip', (0.004, 0.012, 0.62), ring_mat(name + '_strip', '#2f86ff', 1.4), root, (0.0625, 0.0, 0.33), r=0.0, edge=0.001, top=True)
        # the head: tilted back so the display and the ring look up at the passenger
        hd = empty(name + '_head', root, (0.0, 0, 0.99), (0, -math.radians(22), 0))
        rbox(name + '_headbox', (0.135, 0.20, 0.36), bm_, hd, (0, 0, 0.18), r=0.055, seg=8, edge=0.006, taper=(0.96, 0.96))
        # front fascia: one dark glossy panel the parts sit in
        rbox(name + '_fascia', (0.008, 0.165, 0.32), M['abs_black'], hd, (0.066, 0, 0.18), r=0.035, seg=6, edge=0.002)
        lab = {'in': 'label_in', 'out': 'label_out', 'both': 'label_both'}.get(kind, 'label_in')
        R['label'] = plane(name + '_label', 0.12, 0.03, print_mat(name + '_lab', lab, 0.4, glow=0.6), hd, (0.0712, 0, 0.318))
        _screen(R, name + '_scr', hd, 0.105, 0.078, 'reader_idle', (0.071, 0, 0.245), (0, 0, 0), 1.3, bezel=0.006)
        _card_target(R, name + '_ct', hd, (0.069, 0, 0.11), (0, 0, 0), r=0.06, glow=glow, M=M)
    R['states'] = {'idle': 'reader_idle' if style != 'touch' else 'touch_idle', 'in': 'reader_in' if style != 'touch' else 'touch_in',
                   'out': 'reader_out' if style != 'touch' else 'touch_in', 'error': 'reader_error'}
    return R

def _reader_head(R, name, parent, M, body='abs_grey', fascia='abs_dark'):
    """the reader housing used in buses and on walls (~0.13 x 0.29 m): a rounded grey shell, a darker face, the display
    tilted back at the top, the card ring below. Origin = back centre of the housing, front +X."""
    hb = empty(name + '_house', parent)
    rbox(name + '_shell', (0.07, 0.125, 0.29), M[body], hb, (0.035, 0, 0), r=0.04, seg=8, edge=0.008)
    rbox(name + '_face', (0.01, 0.111, 0.272), M[fascia], hb, (0.068, 0, 0), r=0.036, seg=6, edge=0.002)
    # the display near the top, tipped back a little towards a standing passenger
    tp = empty(name + '_top', hb, (0.0785, 0, 0.072), (0, -math.radians(8), 0))
    _screen(R, name + '_scr', tp, 0.086, 0.064, 'reader_idle', (0.0, 0, 0.0), (0, 0, 0), 1.25, bezel=0.005, M=M, depth=0.006)
    _card_target(R, name + '_ct', hb, (0.072, 0, -0.045), (0, 0, 0), r=0.042, glow=0.18, M=M)
    # a small speaker grille under the ring
    for i in range(5): rbox(name + '_spk', (0.004, 0.026, 0.0025), M['slot'], hb, (0.0735, 0, -0.1 - i * 0.0058), edge=0.0)
    R['states'] = {'idle': 'reader_idle', 'in': 'reader_in', 'out': 'reader_out', 'error': 'reader_error'}
    return hb

def pole_reader(loc=(0, 0, 0), face=0.0, z=1.32, pole=True, pole_h=2.2, pole_r=0.0175, pole_col=None, name='pole_reader'):
    """the reader inside a bus, clamped to a grab pole just behind the front door. loc = the pole's foot on the bus
    floor; z = height of the housing centre above that floor (the real ones sit at about 1.2-1.4 m).
    pole=False: only the clamp (the bus model already has its pole)."""
    M = materials(); R = {'kind': 'reader'}
    root = _root(name, loc, face); R['root'] = root
    pm = M['yellow_pole'] if pole_col is None else mat('pole_' + pole_col, pole_col, 0.3, coat=0.6, rvar=0.4, rscale=10, smudge=0.4)
    if pole: cyl(name + '_pole', pole_r, pole_h, pm, root, (0, 0, pole_h / 2), seg=32)
    for dz in (-0.09, 0.09):     # two clamp collars and the bracket arm to the housing
        cyl(name + '_collar', pole_r + 0.008, 0.03, M['abs_dark'], root, (0, 0, z + dz), seg=32, edge=0.002)
        rbox(name + '_arm', (0.03, 0.03, 0.022), M['abs_dark'], root, (pole_r + 0.012, 0, z + dz), r=0.006, edge=0.002)
    hb = _reader_head(R, name, root, M); hb.location = (pole_r + 0.025, 0, z)
    return R

def wall_reader(loc=(0, 0, 0), face=0.0, z=1.25, name='wall_reader'):
    """the same reader on a wall bracket (station hall, metro). loc = the wall at floor level, front +X out of the wall"""
    M = materials(); R = {'kind': 'reader'}
    root = _root(name, loc, face); R['root'] = root
    rbox(name + '_plate', (0.012, 0.15, 0.36), M['steel'], root, (0.006, 0, z), r=0.02, edge=0.002)
    for sy in (-0.055, 0.055):
        for sz in (-0.15, 0.15): cyl(name + '_bolt', 0.006, 0.004, M['bolt'], root, (0.014, sy, z + sz), (0, math.pi / 2, 0), seg=6)
    rbox(name + '_arm', (0.03, 0.06, 0.12), M['abs_dark'], root, (0.027, 0, z), r=0.01, edge=0.002)
    hb = _reader_head(R, name, root, M); hb.location = (0.04, 0, z)
    return R

# ================================================================ the ticket machine
def ticket_machine(loc=(0, 0, 0), face=0.0, name='ticket_machine', body=None):
    """a free-standing ticket machine (~1.9 m): graphite cabinet, brushed-steel front with two grab handles, a lit header
    with a ticket pictogram, a hooded touch screen, the round card target on the left, a payment terminal with a PIN pad
    and privacy shield on the right, a ticket slot and a lit tray. Screen: 'machine_home' (props.screen to change)."""
    M = materials(); R = {'kind': 'machine'}
    root = _root(name, loc, face); R['root'] = root
    cab = M['coat_graphite'] if body is None else mat('body_' + body, body, 0.45, coat=0.2, rvar=0.35, bump=0.08, bscale=900, ao=0.5)
    W, D = 0.80, 0.56
    rbox(name + '_plinth', (D - 0.06, W - 0.06, 0.08), M['coat_dark'], root, (-0.01, 0, 0), r=0.02, edge=0.004, top=True)
    rbox(name + '_cab', (D, W, 1.66), cab, root, (0, 0, 0.08), r=0.035, seg=6, edge=0.006, top=True)
    # side vents near the floor
    for sy in (-W / 2 - 0.0005, W / 2 + 0.0005):
        for i in range(6): rbox(name + '_vent', (0.22, 0.003, 0.008), M['slot'], root, (-0.05, sy, 0.22 + i * 0.022), edge=0.0)
    # the front: one brushed steel plate, its seam lines
    FX = D / 2 + 0.006
    rbox(name + '_front', (0.012, W - 0.07, 1.54), M['steel'], root, (FX, 0, 0.14), r=0.012, seg=3, edge=0.003, top=True)
    for z in (0.60, 1.08): rbox(name + '_seam', (0.002, W - 0.09, 0.0025), M['slot'], root, (FX + 0.0065, 0, z), edge=0.0)
    # header: an overhanging lit box with the pictogram
    hd = empty(name + '_hd', root, (0.0, 0, 1.74))
    rbox(name + '_hood', (D + 0.10, W + 0.02, 0.22), cab, hd, (0.05, 0, 0), r=0.035, seg=6, edge=0.008, top=True)
    rbox(name + '_hoodlip', (0.04, W + 0.02, 0.02), M['coat_dark'], hd, (D / 2 + 0.08, 0, -0.008), r=0.0, edge=0.004, top=True)
    R['header'] = plane(name + '_header', W - 0.08, 0.15, print_mat(name + '_hdr', 'machine_header', 0.35, glow=2.2), hd, (D / 2 + 0.1015, 0, 0.11))
    _glow(name + '_hdl', hd, (D / 2 + 0.25, 0, -0.05), '#ffffff', 6.0)
    # the screen pod: a raised block, its face tilted back, a steel hood over it
    sp = empty(name + '_sp', root, (FX + 0.006, 0.0, 1.32), (0, -math.radians(8), 0))
    rbox(name + '_pod', (0.07, 0.56, 0.44), M['coat_dark'], sp, (0.03, 0, 0), r=0.02, seg=4, edge=0.005)
    _screen(R, name + '_scr', sp, 0.46, 0.345, 'machine_home', (0.066, 0, 0.0), (0, 0, 0), 1.15, bezel=0.018, M=M)
    rbox(name + '_shade', (0.11, 0.58, 0.012), M['steel'], sp, (0.06, 0, 0.235), r=0.006, edge=0.003, rot=(0, math.radians(-10), 0))
    # left: the card target on a round steel boss (as on the real machines)
    cyl(name + '_boss', 0.095, 0.02, M['steel_dark'], root, (FX + 0.016, -0.20, 0.95), (0, math.pi / 2, 0), seg=48, edge=0.004)
    _card_target(R, name + '_ct', root, (FX + 0.026, -0.20, 0.95), (0, 0, 0), r=0.072, glow=0.35, M=M)
    # right: the payment terminal (small LCD, 12 keys + three coloured function keys, card slot) in a privacy shield
    tm = empty(name + '_term', root, (FX + 0.006, 0.20, 0.93), (0, -math.radians(12), 0))
    rbox(name + '_tbody', (0.07, 0.15, 0.25), M['abs_dark'], tm, (0.035, 0, 0), r=0.014, seg=4, edge=0.004)
    plane(name + '_lcd', 0.085, 0.042, screen_mat(name + '_lcd', 'terminal_lcd', 0.9, smudge=0.4), tm, (0.0705, 0, 0.085))
    for i in range(12):
        cx, cz = (i % 3 - 1) * 0.026, 0.035 - (i // 3) * 0.022
        rbox(name + '_key', (0.008, 0.02, 0.015), M['key_grey'], tm, (0.073, cx - 0.012, cz), r=0.003, seg=2, edge=0.0015)
    for j, km in enumerate(('key_red', 'key_yel', 'key_grn')):
        rbox(name + '_fkey', (0.008, 0.024, 0.015), M[km], tm, (0.073, 0.052, 0.035 - j * 0.022), r=0.003, seg=2, edge=0.0015)
    rbox(name + '_tslot', (0.006, 0.075, 0.006), M['slot'], tm, (0.071, 0, -0.105), edge=0.0)
    for sy in (-0.081, 0.081): rbox(name + '_shield', (0.07, 0.006, 0.17), M['steel'], tm, (0.105, sy, 0.0), edge=0.002)
    rbox(name + '_shieldtop', (0.07, 0.168, 0.006), M['steel'], tm, (0.105, 0, 0.087), edge=0.002)
    # ticket slot and the lit tray below it
    rbox(name + '_slotplate', (0.012, 0.30, 0.05), M['abs_black'], root, (FX + 0.012, -0.02, 0.73), r=0.008, edge=0.002)
    rbox(name + '_slot', (0.006, 0.22, 0.006), M['slot'], root, (FX + 0.0185, -0.02, 0.735), edge=0.0)
    R['slot'] = empty(name + '_slotpt', root, (FX + 0.018, -0.02, 0.735))
    rbox(name + '_tray', (0.10, 0.36, 0.12), M['abs_black'], root, (FX - 0.02, -0.02, 0.60), r=0.01, edge=0.003)
    rbox(name + '_traylip', (0.016, 0.38, 0.03), M['steel'], root, (FX + 0.035, -0.02, 0.55), r=0.008, edge=0.003)
    rbox(name + '_trayled', (0.006, 0.30, 0.006), M['amber_led'], root, (FX + 0.012, -0.02, 0.655), edge=0.0)
    _glow(name + '_tl', root, (FX + 0.03, -0.02, 0.62), '#ffb347', 0.4)
    # the two grab handles down the sides of the front
    for sy in (-W / 2 + 0.05, W / 2 - 0.05):
        cyl(name + '_handle', 0.013, 0.62, M['chrome'], root, (FX + 0.075, sy, 1.20), seg=24)
        for zz in (0.90, 1.50):
            cyl(name + '_stand', 0.011, 0.075, M['chrome'], root, (FX + 0.038, sy, zz), (0, math.pi / 2, 0), seg=20)
    # a ticket that can slide out (hidden until ticket_out)
    tk = plane(name + '_ticket', 0.085, 0.055, M['paper'], R['slot'], (0, 0, 0), (0, math.pi / 2, 0))
    tk.hide_render = True; R['ticket'] = tk
    R['states'] = {'idle': 'machine_home', 'pay': 'machine_pay'}
    return R

def ticket_out(R, u):
    """u 0..1: the ticket slides out of the slot towards the tray (stays in the slot's lip at 1)"""
    tk = R['ticket']; tk.hide_render = u <= 0.001; tk.hide_viewport = tk.hide_render
    tk.location = (0.004 + 0.02 * u, 0, -0.03 * u * u); tk.rotation_euler = (0, math.pi / 2 + math.radians(35) * u, 0)
    tk.scale = (1, max(0.02, u), 1)

# ================================================================ states, screens, the tap point
def screen(R, image):
    set_image(R['screen_mat'], R.get('states', {}).get(image, image))

def state(R, name='idle', k=1.0, col=None):
    """reader feedback: screen image + the ring flashes green (in/out ok) or orange-red (error), k 0..1 blends it"""
    screen(R, R['states'].get(name, name))
    flash = {'in': '#2fd06a', 'out': '#2fd06a', 'error': '#ff5a1f'}.get(name)
    if col: flash = col
    base = Vector(R['ring_col']); tgt = Vector(_c(flash)) if flash else base
    c = base.lerp(tgt, max(0.0, min(1.0, k))) if flash else base
    b = R['ring_mat'].node_tree.nodes['Principled BSDF']
    _in(b, 'Emission Color').default_value = (*c, 1); _in(b, 'Base Color').default_value = (*c, 1)
    _in(b, 'Emission Strength').default_value = R['ring_es'] * (1 + 0.6 * k * (flash is not None))
    if R.get('glow'): R['glow'].data.color = tuple(c); R['glow'].data.energy = R['glow'].data.energy

def tap(R):
    """world position of the card target (a card held there is read)"""
    bpy.context.view_layer.update(); return R['tap'].matrix_world.translation.copy()

# ================================================================ the inspector's handheld
SCANNER = (0.08, 0.18, 0.03)
def scanner(name='scanner', parent=None, size=SCANNER, image='scanner_scan'):
    """a rugged handheld ticket scanner: black shell with rubber corner bumpers, a 4.5" screen behind glass, a few keys,
    yellow side triggers, a thicker scan head with a red window at the far end, a lanyard loop at the near end.
    Local axes: long axis +Y (window end), screen up +Z, centred on the body like human.add_scanner's box."""
    M = materials(); R = {'kind': 'scanner'}
    w, L, t = size
    root = empty(name, parent); R['root'] = root
    rbox(name + '_body', (w * 0.92, L * 0.86, t * 0.82), M['abs_black'], root, (0, -L * 0.04, 0), r=0.012, seg=5, edge=0.004)
    # scan head: thicker, wider block at +Y, with the red window in its end
    rbox(name + '_head', (w, L * 0.17, t * 1.12), M['rubber'], root, (0, L * 0.41, t * 0.04), r=0.014, seg=5, edge=0.005)
    win = rbox(name + '_win', (w * 0.62, 0.004, t * 0.5), M['red_win'], root, (0, L * 0.497, t * 0.06), r=0.004, seg=2, edge=0.001)
    # rubber corner bumpers at the near end
    for sx in (-1, 1):
        rbox(name + '_bump', (0.016, 0.028, t * 0.98), M['rubber'], root, (sx * (w * 0.46 - 0.006), -L * 0.455, 0), r=0.007, seg=3, edge=0.003)
        rbox(name + '_trig', (0.004, 0.032, 0.011), M['key_yel'], root, (sx * w * 0.465, L * 0.14, 0.0), r=0.002, seg=2, edge=0.001)
    # screen in the upper part of the face (a +X-facing panel turned to face +Z, image top towards the window), keys below
    FZ = t * 0.41
    rbox(name + '_glassrim', (w * 0.80, L * 0.47, 0.003), M['abs_black'], root, (0, L * 0.05, FZ), r=0.006, seg=3, edge=0.001)
    sm = screen_mat(name, image, 1.0, smudge=0.7)
    rot = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_euler()
    s = plane(name + '_scr', w * 0.70, L * 0.42, sm, root, (0, L * 0.05, FZ + 0.0018), tuple(rot))
    R['screen'] = s; R['screen_mat'] = sm
    for i in range(6):   # two rows of three keys
        x, y = (i % 3 - 1) * w * 0.26, -L * 0.24 - (i // 3) * 0.016
        rbox(name + '_k', (w * 0.2, 0.011, 0.003), M['key_grey' if i % 3 != 1 else 'abs_dark'], root, (x, y, FZ + 0.001), r=0.003, seg=2, edge=0.0008)
    rbox(name + '_scanbtn', (w * 0.42, 0.014, 0.004), M['key_yel'], root, (0, -L * 0.33, FZ + 0.001), r=0.006, seg=3, edge=0.001)
    tube(name + '_loop', 0.007, 0.0045, 0.004, M['rubber'], root, (0, -L * 0.47 - 0.004, -t * 0.2), (math.pi / 2, 0, 0), seg=20)   # the shell ends at -0.47 L (at -0.5 L the ring hung 2 mm off it)
    R['window'] = win
    R['states'] = {'idle': 'scanner_scan', 'ok': 'scanner_ok', 'bad': 'scanner_bad'}
    return R

def upgrade_scanner(P, image='scanner_scan'):
    """after human.add_scanner(P): hides its plain box (its screen and window too) and puts this scanner in its place,
    on the same bone with the same grip; P['scanner_screen'] becomes this model's screen (its material can be swapped as
    before) and P['props_scanner'] holds the dict (props.screen(P['props_scanner'], 'ok'|'bad'|'idle'))."""
    old = P['scanner']
    R = scanner(old.name + '_pro', parent=old, image=image)
    for o in [old] + list(old.children):
        if o.type == 'MESH' and not o.name.startswith(old.name + '_pro'):
            o.hide_render = True      # render-hidden only: hide_viewport would drop it from the depsgraph and make
    old.hide_render = True            # human._fit skip the grip fit (Reel 20, 10 Dec 2026)
    # the plain box was a child mesh; our model rides on it
    P['scanner_screen'] = R['screen']; P['props_scanner'] = R
    if 'mesh' in P:
        for o in R['root'].children_recursive:
            if o.type == 'MESH': P['mesh'].append(o)
    return R
