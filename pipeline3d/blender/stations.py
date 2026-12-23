# pipeline3d/blender/stations.py: better station surroundings for Afgiftsklage Reels (22 Dec 2026), opt-in.
#   haltx=1     the open-air platform of rail.build_halt() as a real Danish regional halt (haltx=2: dressed as a town
#               station with a designed canopy, a far platform and a station building)
#   stationx=1  the underground hall of metro.build_station() as a real, modern metro station
# Off by default: without the switch rail.py and metro.py build exactly what they always built (this file is not
# even imported). With it, the kit's set is built first and then upgraded in place: surfaces are replaced, box parts
# are hidden (hide_render, never deleted: Reels look some of them up by name) and better ones stand in the same
# places. NOTHING people or trains rely on moves: platform top z = 0, platform edge y = PLAT_Y, platform length and
# depth, track centre y = 0, rail head height, shelter / bench / lamp / fence / pillar / bench positions.
# Generic on purpose: no operator look, no logo, no station name, no readable text anywhere (sign frames are empty:
# the Reel hangs its own image plane in them; displays show dim dots only).
# Code-built only: bmesh geometry and procedural shaders, no texture files. Every material is tagged afk_pro, so
# look.py leaves it alone. Objects are named hx_* (halt) and mh_* (hall) and hang under the set's root empty.
# Nothing runs per frame. The module draws its random numbers from its own generator, so the kit's global random
# stream (tree positions, extras) is the same with the switch on or off.
#
#   a Reel:   stations.HALT['dress'] = 'town'        before lkit.set_rail() / rail.build_halt(), then run with haltx=1
#             stations.canopy(st, ...) / stations.name_sign(st, ...) / stations.dusk(st, 1.0)   helpers, see STATIONS.md
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

PLAT_Y = -1.55                      # platform edge of both sets (metro.PLAT_Y)
RAIL_Y = 0.72                       # half the gauge the kit uses
HALT_RAIL_Z = -0.77                 # rail head, halt (kit: box rails 0.14 high centred on z -0.84)
HALL_RAIL_Z = -0.97                 # rail head, hall (kit: centred on z -1.04)

HALT = dict(
    dress='country',                # 'country' (today's composition, upgraded) | 'town' (canopy, far platform, station building)
    far=None,                       # across the second track: None = by dress ('verge' for country, 'platform' for town)
    track2=4.3,                     # centre of the second track (y); None = single track
    canopy=None,                    # (x0, x1) of the canopy; None = by dress (town: (-17, 17), country: none)
    sign=None,                      # name-sign frame position; None = by dress (town: Reel 21's (-6.0, PLAT_Y - 0.9, 2.72))
    slab='#8f908c', slab2='#7c7d79', grout='#3c3c3a', coping='#a7a7a1', tactile='#c2c1b8', line='#ecece6',
    steel='#353c41', galv='#8b9195', wood='#94683f', roof='#2b3034', soffit='#eef0ec',
    brick='#9b4c33', render='#e6dfcc', rooftile='#8c3d2c',
    leaf=('#3d6a31', '#55813a', '#2e5630', '#6b8f3f'),
)
HALL = dict(
    wall='#2f5f63', wall2='#d6dad6',            # the kit's teal and pale band (metro.py tile / tile2)
    floor='#6f7275', floor2='#5d6063', grout='#26282a', coping='#b9bbb8', tactile='#d3d0c2',
    steel='#b9bdc0', dark='#1c1f22', column='#d9dcd8', bench='#8f6b45',
    tunnel=60.0,                    # how far the tunnel runs on beyond each end wall (m)
)
X = {}                              # what the last halt upgrade built (materials, lamp points, the sign frame), for the helpers and dusk()
XS = {}                             # the same for the hall

# ================================================================ geometry: one mesh from many parts
_ICO = {}
def _ico(sub):
    if sub not in _ICO:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        bm.verts.ensure_lookup_table(); _ICO[sub] = ([tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]); bm.free()
    return _ICO[sub]

class MB:
    """collects boxes, prisms, cylinders and blobs with their materials; make() turns them into one mesh object"""
    def __init__(s): s.v = []; s.f = []; s.mi = []; s.sm = []; s.mats = []; s.T = None
    def _mi(s, m):
        for i, x in enumerate(s.mats):
            if x is m: return i
        s.mats.append(m); return len(s.mats) - 1
    def _add(s, pts):
        n = len(s.v)
        if s.T is None: s.v += [tuple(p) for p in pts]
        else: s.v += [tuple(s.T @ Vector(p)) for p in pts]
        return n
    def face(s, pts, m, smooth=False):
        n = s._add(pts); s.f.append(tuple(range(n, n + len(pts)))); s.mi.append(s._mi(m)); s.sm.append(smooth)
    def box(s, a, b, m, top=None):
        (x0, y0, z0), (x1, y1, z1) = a, b
        n = s._add([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        i = s._mi(m); it = s._mi(top) if top is not None else i
        for q, k in (((0, 3, 2, 1), i), ((4, 5, 6, 7), it), ((0, 1, 5, 4), i), ((1, 2, 6, 5), i), ((2, 3, 7, 6), i), ((3, 0, 4, 7), i)):
            s.f.append(tuple(n + j for j in q)); s.mi.append(k); s.sm.append(False)
    def cbox(s, c, size, m, top=None):
        s.box((c[0] - size[0] / 2, c[1] - size[1] / 2, c[2] - size[2] / 2), (c[0] + size[0] / 2, c[1] + size[1] / 2, c[2] + size[2] / 2), m, top)
    def prism(s, prof, x0, x1, m, caps=True, mats=None, axis='x', smooth=False):
        """extrude a closed profile along an axis: axis 'x' takes (y, z) points, 'y' takes (x, z), 'z' takes (x, y)"""
        k = len(prof)
        def P(u, p): return (u, p[0], p[1]) if axis == 'x' else ((p[0], u, p[1]) if axis == 'y' else (p[0], p[1], u))
        n = s._add([P(x0, p) for p in prof] + [P(x1, p) for p in prof])
        for j in range(k):
            j2 = (j + 1) % k
            s.f.append((n + j, n + j2, n + k + j2, n + k + j)); s.mi.append(s._mi(mats[j] if mats else m)); s.sm.append(smooth)
        if caps:
            s.f.append(tuple(n + j for j in range(k - 1, -1, -1))); s.mi.append(s._mi(m)); s.sm.append(False)
            s.f.append(tuple(n + k + j for j in range(k))); s.mi.append(s._mi(m)); s.sm.append(False)
    def cyl(s, p0, p1, r0, m, n=10, r1=None, caps=True, smooth=True):
        p0 = Vector(p0); p1 = Vector(p1); r1 = r0 if r1 is None else r1
        ax = (p1 - p0).normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u)
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        b = s._add([p0 + (u * c + w * sn) * r0 for c, sn in ring] + [p1 + (u * c + w * sn) * r1 for c, sn in ring]); i = s._mi(m)
        for j in range(n):
            j2 = (j + 1) % n; s.f.append((b + j, b + j2, b + n + j2, b + n + j)); s.mi.append(i); s.sm.append(smooth)
        if caps:
            s.f.append(tuple(b + j for j in range(n - 1, -1, -1))); s.mi.append(i); s.sm.append(False)
            s.f.append(tuple(b + n + j for j in range(n))); s.mi.append(i); s.sm.append(False)
    def blob(s, c, r, m, rng, sub=2, scale=(1, 1, 1), jit=0.16):
        V, F = _ico(sub); c = Vector(c); i = s._mi(m); pts = []
        for v in V:
            k = r * (1 + rng.uniform(-jit, jit)); pts.append((c.x + v[0] * k * scale[0], c.y + v[1] * k * scale[1], c.z + v[2] * k * scale[2]))
        n = s._add(pts)
        for f in F: s.f.append(tuple(n + j for j in f)); s.mi.append(i); s.sm.append(True)
    def tris(s): return sum(len(f) - 2 for f in s.f)
    def make(s, name, parent=None, loc=(0, 0, 0), rz=0.0):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        me.polygons.foreach_set('material_index', s.mi); me.polygons.foreach_set('use_smooth', s.sm)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        for m in s.mats: me.materials.append(m)
        me.update()
        return _obj(name, me, parent, loc, rz)

def _obj(name, data, parent=None, loc=(0, 0, 0), rz=0.0, scale=None):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    o.location = loc; o.rotation_euler = (0, 0, rz)
    if scale: o.scale = scale
    return o

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def _c(c): return srgb(c) if isinstance(c, str) else tuple(c[:3])
def _mul(c, k): return tuple(min(1.0, v * k) for v in c)

# ================================================================ materials (procedural, afk_pro)
class NT:
    """a small node-tree helper: sockets or plain numbers go in, sockets come out"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.m['afk_pro'] = 1
        s.nt = s.m.node_tree; s.b = s.nt.nodes.get('Principled BSDF')
        s.tc = s.nt.nodes.new('ShaderNodeTexCoord'); s.co = s.tc.outputs['Object']
    def n(s, typ, **kw):
        nd = s.nt.nodes.new('ShaderNode' + typ)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA': sock.default_value = (*v, 1)
        else: sock.default_value = v
    def math(s, op, a, b=None, clamp=False):
        nd = s.n('Math', operation=op, use_clamp=clamp); s.put(nd.inputs[0], a)
        if b is not None: s.put(nd.inputs[1], b)
        return nd.outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        nd = s.n('Mix', data_type='RGBA', blend_type=blend); s.put(nd.inputs[0], f); s.put(nd.inputs[6], a); s.put(nd.inputs[7], b); return nd.outputs[2]
    def mixf(s, f, a, b):
        nd = s.n('Mix', data_type='FLOAT'); s.put(nd.inputs[0], f); s.put(nd.inputs[2], a); s.put(nd.inputs[3], b); return nd.outputs[0]
    def rng(s, v, a, b, c=0.0, d=1.0):
        nd = s.n('MapRange'); s.put(nd.inputs['Value'], v); nd.inputs['From Min'].default_value = a; nd.inputs['From Max'].default_value = b
        nd.inputs['To Min'].default_value = c; nd.inputs['To Max'].default_value = d; return nd.outputs[0]
    def noise(s, scale, detail=2.0, rough=0.5, vec=None, col=False):
        nd = s.n('TexNoise'); nd.inputs['Scale'].default_value = scale; nd.inputs['Detail'].default_value = detail; nd.inputs['Roughness'].default_value = rough
        s.nt.links.new(vec if vec is not None else s.co, nd.inputs['Vector']); return nd.outputs[1 if col else 0]
    def xyz(s, vec=None):
        nd = s.n('SeparateXYZ'); s.nt.links.new(vec if vec is not None else s.co, nd.inputs[0]); return nd.outputs[0], nd.outputs[1], nd.outputs[2]
    def vec(s, x, y, z):
        nd = s.n('CombineXYZ')
        for i, v in enumerate((x, y, z)): s.put(nd.inputs[i], v)
        return nd.outputs[0]
    def scaled(s, sc, vec=None):
        nd = s.n('Mapping'); nd.inputs['Scale'].default_value = sc; s.nt.links.new(vec if vec is not None else s.co, nd.inputs['Vector']); return nd.outputs[0]
    def fract(s, v, period): return s.math('FRACT', s.math('DIVIDE', v, period))
    def bump(s, h, strength=0.5, dist=0.01):
        nd = s.n('Bump'); nd.inputs['Strength'].default_value = strength; nd.inputs['Distance'].default_value = dist
        s.put(nd.inputs['Height'], h); s.nt.links.new(nd.outputs[0], s.b.inputs['Normal'])
    def set(s, col=None, rough=None, metal=None, coat=None, emit=None, es=None, alpha=None):
        b = s.b
        if col is not None: s.put(b.inputs['Base Color'], col)
        if rough is not None: s.put(b.inputs['Roughness'], rough)
        if metal is not None: s.put(b.inputs['Metallic'], metal)
        if coat is not None: s.put(b.inputs['Coat Weight'], coat); b.inputs['Coat Roughness'].default_value = 0.06
        if emit is not None: s.put(b.inputs['Emission Color'], emit)
        if es is not None: s.put(b.inputs['Emission Strength'], es)
        if alpha is not None: s.put(b.inputs['Alpha'], alpha)
        return s.m

def _glow_only(m, on=True):
    """a small glowing part that should be seen but not used as a light source (keeps the render fast and clean)"""
    try: m.cycles.emission_sampling = 'NONE' if on else 'AUTO'
    except Exception: pass
    return m

def m_pbr(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0, vary=0.0):
    """plain surface; vary > 0 adds a slow roughness and tone variation so big faces are not uniform"""
    s = NT(name); col = _c(col); s.set(col=col, rough=rough, metal=metal, coat=coat if coat else None, emit=_c(emit) if emit is not None else None, es=es if emit is not None else None)
    if vary:
        n = s.noise(1.3, 3.0); s.put(s.b.inputs['Roughness'], s.rng(n, 0.3, 0.7, max(0.03, rough - vary), min(1.0, rough + vary)))
        s.put(s.b.inputs['Base Color'], s.mix(s.rng(s.noise(0.7, 4.0), 0.3, 0.7), _mul(col, 1 - vary * 0.6), _mul(col, 1 + vary * 0.4)))
    return s.m

def m_paving(name, edge, sgn, tile=(0.5, 0.5), c1='#8f908c', c2='#7c7d79', grout='#3c3c3a', cop='#a7a7a1', tact='#c2c1b8',
             rough=0.84, cop_w=0.6, tact_w=0.4, off=0.5, speck=0.0, coat=0.0, bands=True, bump=0.7):
    """a platform top: slabs with joints; towards the edge (y = edge, platform on the sgn side) a strip of tactile
    studs and the coping stones. All flat (bump only), so feet and the kit's white line stay where they are."""
    s = NT(name); x, y, z = s.xyz(); c1, c2, grout, cop, tact = _c(c1), _c(c2), _c(grout), _c(cop), _c(tact)
    row = s.math('FLOOR', s.math('DIVIDE', y, tile[1])); odd = s.math('MULTIPLY', s.math('FRACT', s.math('MULTIPLY', row, 0.5)), 2.0 * off * tile[0])
    xs = s.math('ADD', x, odd); g = 0.006
    mortar = s.math('MAXIMUM', s.math('LESS_THAN', s.fract(xs, tile[0]), g / tile[0]), s.math('LESS_THAN', s.fract(y, tile[1]), g / tile[1]))
    wn = s.n('TexWhiteNoise', noise_dimensions='2D'); s.nt.links.new(s.vec(s.math('FLOOR', s.math('DIVIDE', xs, tile[0])), row, 0.0), wn.inputs['Vector'])
    slab = s.mix(mortar, s.mix(s.rng(wn.outputs['Value'], 0.0, 1.0, 0.15, 0.85), c1, c2), grout)
    big = s.rng(s.noise(0.3, 4.0, 0.6), 0.25, 0.75, 0.80, 1.08); fine = s.rng(s.noise(48.0, 2.0), 0.2, 0.8, 0.93, 1.07)
    col = s.mix(1.0, slab, s.math('MULTIPLY', big, fine), 'MULTIPLY')
    if speck:
        vo = s.n('TexVoronoi'); vo.inputs['Scale'].default_value = 90.0; s.nt.links.new(s.co, vo.inputs['Vector'])
        col = s.mix(s.math('MULTIPLY', s.math('LESS_THAN', vo.outputs['Distance'], 0.22), speck), col, _mul(c1, 1.9))
    h = s.math('SUBTRACT', 1.0, mortar)
    if bands:
        d = s.math('MULTIPLY', s.math('SUBTRACT', y, edge), sgn)
        mc = s.math('LESS_THAN', d, cop_w); mt = s.math('MULTIPLY', s.math('LESS_THAN', d, cop_w + tact_w), s.math('SUBTRACT', 1.0, mc))
        jx = s.math('LESS_THAN', s.fract(x, 1.2), 0.006); jy = s.math('LESS_THAN', s.math('ABSOLUTE', s.math('SUBTRACT', d, cop_w + tact_w)), 0.005)
        fx = s.math('SUBTRACT', s.fract(x, 0.06), 0.5); fy = s.math('SUBTRACT', s.fract(y, 0.06), 0.5)
        r = s.math('SQRT', s.math('ADD', s.math('MULTIPLY', fx, fx), s.math('MULTIPLY', fy, fy)))
        dome = s.rng(r, 0.36, 0.2)
        tcol = s.mix(dome, _mul(tact, 0.78), tact)
        ccol = s.mix(jx, s.mix(1.0, cop, fine, 'MULTIPLY'), grout)
        col = s.mix(mt, col, tcol); col = s.mix(mc, col, ccol); col = s.mix(jy, col, grout)
        h = s.mixf(mt, h, dome); h = s.mixf(mc, h, s.math('SUBTRACT', 1.0, jx))
    s.set(col=col, rough=s.rng(s.noise(2.2, 3.0), 0.3, 0.7, rough - 0.10, min(1.0, rough + 0.06)), coat=coat if coat else None)
    s.bump(h, bump, 0.005)
    return s.m

def m_concrete(name, col, joint=0.0, z0=None, z1=None, dirt=(0.13, 0.105, 0.08), rough=0.86, k=0.75, bumpy=0.25, along='xy'):
    """cast concrete: tone variation, vertical joints every `joint` m along the wall, dirt rising from z0 to z1"""
    s = NT(name); col = _c(col); x, y, z = s.xyz()
    c = s.mix(1.0, col, s.rng(s.noise(0.9, 4.0, 0.6), 0.2, 0.8, 0.78, 1.12), 'MULTIPLY')
    if joint:
        j = s.math('LESS_THAN', s.fract(s.math('ADD', x, y) if along == 'xy' else x, joint), 0.012 / joint)
        c = s.mix(j, c, _mul(col, 0.35))
    if z0 is not None:
        g = s.math('POWER', s.rng(z, z1, z0), 1.5)
        st = s.rng(s.noise(4.0, 5.0, 0.65, vec=s.scaled((1.0, 1.0, 0.15))), 0.3, 0.7, 0.35, 1.0)
        c = s.mix(s.math('MULTIPLY', s.math('MULTIPLY', g, st), k, clamp=True), c, dirt)
    s.set(col=c, rough=rough)
    if bumpy: s.bump(s.noise(70.0, 3.0), bumpy, 0.002)
    return s.m

def m_ballast(name, col=(0.2, 0.185, 0.17)):
    """crushed stone: one small cell per stone, each its own grey-brown, and a stony bump"""
    s = NT(name)
    vo = s.n('TexVoronoi'); vo.inputs['Scale'].default_value = 24.0; s.nt.links.new(s.co, vo.inputs['Vector'])
    bw = s.n('RGBToBW'); s.nt.links.new(vo.outputs['Color'], bw.inputs[0])
    c = s.mix(1.0, s.mix(s.rng(s.noise(0.25, 3.0), 0.3, 0.7), col, (0.24, 0.19, 0.14)), s.rng(bw.outputs[0], 0.0, 1.0, 0.45, 1.45), 'MULTIPLY')
    s.set(col=c, rough=0.92); s.bump(s.math('SUBTRACT', 1.0, vo.outputs['Distance']), 1.0, 0.03)
    return s.m

def m_grass(name, c0, c1, dry, bump=0.5):
    """mown or rough grass: big slow patches, mid-size clumps, dry spots and a blade-scale grain"""
    s = NT(name); c0, c1, dry = _c(c0), _c(c1), _c(dry)
    c = s.mix(s.rng(s.noise(0.05, 4.0, 0.6), 0.32, 0.68), c0, c1)
    c = s.mix(s.rng(s.noise(0.45, 4.0, 0.7), 0.42, 0.72, 0.0, 0.7), c, dry)
    c = s.mix(1.0, c, s.rng(s.noise(2.6, 3.0, 0.7), 0.25, 0.75, 0.62, 1.15), 'MULTIPLY')
    c = s.mix(1.0, c, s.rng(s.noise(30.0, 2.0), 0.2, 0.8, 0.8, 1.12), 'MULTIPLY')
    s.set(col=c, rough=0.9)
    if bump: s.bump(s.noise(14.0, 3.0, 0.7), bump, 0.05)
    return s.m

def m_field(name, c0, c1, rows=14.0, ang=0.35):
    """a crop field: slow tone drift and the sprayer's tramlines every `rows` metres"""
    s = NT(name); c0, c1 = _c(c0), _c(c1); x, y, z = s.xyz()
    u = s.math('ADD', s.math('MULTIPLY', x, math.cos(ang)), s.math('MULTIPLY', y, math.sin(ang)))
    c = s.mix(s.rng(s.noise(0.04, 3.0), 0.3, 0.7), c0, c1)
    c = s.mix(s.math('MULTIPLY', s.math('LESS_THAN', s.fract(u, rows), 0.05), 0.45), c, _mul(c0, 0.55))
    c = s.mix(s.math('MULTIPLY', s.math('LESS_THAN', s.fract(u, 0.75), 0.45), 0.12), c, _mul(c0, 0.7))
    s.set(col=c, rough=0.93); return s.m

def m_leaf(name, c0, c1, bump=0.9, unit=1.0, holes=0.16):
    """foliage: every blob broken into lighter and darker leaf masses, with gaps that open up towards the outline so a
    crown has a ragged, see-through edge instead of a ball's; each tree a slightly different green.
    unit = metres per object unit (the tree meshes are 1 high and scaled per tree, so they pass about 0.1)"""
    s = NT(name); c0, c1 = _c(c0), _c(c1); k = 1.0 / unit
    oi = s.n('ObjectInfo')
    c = s.mix(s.rng(s.noise(0.9 * k, 4.0, 0.65), 0.3, 0.7), c0, c1)
    fine = s.noise(4.5 * k, 3.0, 0.7)
    c = s.mix(1.0, c, s.rng(fine, 0.25, 0.75, 0.5, 1.3), 'MULTIPLY')
    c = s.mix(1.0, c, s.rng(oi.outputs['Random'], 0.0, 1.0, 0.8, 1.15), 'MULTIPLY')
    s.set(col=c, rough=0.6)
    if holes:
        lw = s.n('LayerWeight'); lw.inputs['Blend'].default_value = 0.5
        thr = s.math('SUBTRACT', 0.69, s.math('MULTIPLY', lw.outputs['Facing'], holes * 1.5))
        lp = s.n('LightPath')                                   # only the lens sees the gaps: shadows and bounces take the crown as solid (cheaper)
        s.set(alpha=s.math('MAXIMUM', s.math('LESS_THAN', s.noise(7.0 * k, 2.0, 0.6), thr), s.math('SUBTRACT', 1.0, lp.outputs['Is Camera Ray'])))
    s.bump(fine, bump, 0.1 * unit * 3.0)
    return s.m

def m_wood(name, c0, c1, rough=0.55, grain=(0.6, 14.0, 14.0)):
    s = NT(name); c0, c1 = _c(c0), _c(c1)
    n = s.noise(3.0, 4.0, 0.6, vec=s.scaled(grain)); s.set(col=s.mix(s.rng(n, 0.3, 0.7), c0, c1), rough=rough)
    s.bump(n, 0.2, 0.002); return s.m

def m_glass(name, tint=(0.86, 0.93, 0.92), rough=0.02, r0=0.07, band=None, band_col=(0.9, 0.92, 0.92)):
    """a thin pane: tinted light and shadows pass, it mirrors by angle (no refraction, cheap); band=(z0, z1): a frosted
    strip between those heights (the collision band every glass shelter has)"""
    s = NT(name); nt = s.nt; nt.nodes.remove(s.b); s.b = None
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    tr = s.n('BsdfTransparent'); tr.inputs['Color'].default_value = (*tint[:3], 1)
    gl = s.n('BsdfGlossy'); gl.inputs['Roughness'].default_value = rough
    lw = s.n('LayerWeight'); lw.inputs['Blend'].default_value = 0.5
    f = s.math('ADD', s.math('MULTIPLY', s.math('POWER', lw.outputs['Facing'], 5.0), 1.0 - r0), r0, clamp=True)
    mx = s.n('MixShader'); s.put(mx.inputs[0], f); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); res = mx.outputs[0]
    if band:
        x, y, z = s.xyz()
        inb = s.math('MULTIPLY', s.math('GREATER_THAN', z, band[0]), s.math('LESS_THAN', z, band[1]))
        df = s.n('BsdfDiffuse'); df.inputs['Color'].default_value = (*band_col, 1)
        m1 = s.n('MixShader'); m1.inputs[0].default_value = 0.72; nt.links.new(tr.outputs[0], m1.inputs[1]); nt.links.new(df.outputs[0], m1.inputs[2])
        m2 = s.n('MixShader'); s.put(m2.inputs[0], inb); nt.links.new(res, m2.inputs[1]); nt.links.new(m1.outputs[0], m2.inputs[2]); res = m2.outputs[0]
    nt.links.new(res, out.inputs['Surface']); return s.m

def m_mesh(name, col, cell=(0.05, 0.2), wire=0.006, metal=0.6):
    """a welded-wire fence panel as one sheet: the wires are the opaque part of an alpha grid"""
    s = NT(name); x, y, z = s.xyz(); u = s.math('ADD', x, y)
    a = s.math('MAXIMUM', s.math('LESS_THAN', s.fract(u, cell[0]), wire / cell[0]), s.math('LESS_THAN', s.fract(z, cell[1]), wire * 1.3 / cell[1]))
    s.set(col=_c(col), rough=0.45, metal=metal, alpha=a); return s.m

def m_dots(name, col=(1.0, 0.62, 0.18), es=0.8, pitch=0.012, plane='xz'):
    """a dark display with rows of dim dots, lit but unreadable on purpose (no text)"""
    s = NT(name); x, y, z = s.xyz(); u = s.math('ADD', x, y) if plane == 'xz' else y; v = z
    fu = s.math('SUBTRACT', s.fract(u, pitch), 0.5); fv = s.math('SUBTRACT', s.fract(v, pitch), 0.5)
    dot = s.math('LESS_THAN', s.math('ADD', s.math('MULTIPLY', fu, fu), s.math('MULTIPLY', fv, fv)), 0.1)
    cu = s.math('FLOOR', s.math('DIVIDE', u, pitch * 2.0)); cv = s.math('FLOOR', s.math('DIVIDE', v, pitch * 9.0))
    wn = s.n('TexWhiteNoise', noise_dimensions='2D'); s.nt.links.new(s.vec(cu, cv, 0.0), wn.inputs['Vector'])
    row = s.math('LESS_THAN', s.math('ABSOLUTE', s.math('SUBTRACT', s.fract(v, pitch * 9.0), 0.5)), 0.33)
    on = s.math('MULTIPLY', s.math('MULTIPLY', dot, s.math('GREATER_THAN', wn.outputs['Value'], 0.62)), row)
    s.set(col=(0.006, 0.006, 0.007), rough=0.15, coat=1.0, emit=col, es=s.math('MULTIPLY', on, es)); return _glow_only(s.m)

def m_poster(name, a, b, c, seed=0.0, es=0.5):
    """an advertising panel with no message: soft abstract colour fields behind glass, dimly back-lit"""
    s = NT(name); n1 = s.noise(0.55, 1.0, 0.4, vec=s.scaled((1.0, 1.0, 1.0), None)); n2 = s.noise(0.9, 0.0, 0.5)
    off = s.n('Mapping'); off.inputs['Location'].default_value = (seed * 7.3, seed * 3.1, seed * 5.7); s.nt.links.new(s.co, off.inputs['Vector'])
    n1 = s.noise(0.55, 1.0, 0.4, vec=off.outputs[0]); n2 = s.noise(1.1, 0.0, 0.5, vec=off.outputs[0])
    col = s.mix(s.rng(n1, 0.44, 0.50), _c(a), _c(b)); col = s.mix(s.rng(n2, 0.56, 0.60), col, _c(c))
    s.set(col=col, rough=0.12, coat=1.0, emit=col, es=es); return _glow_only(s.m)

def m_brick(name, col, col2, mortar=(0.55, 0.53, 0.5)):
    s = NT(name); x, y, z = s.xyz(); v = s.vec(s.math('ADD', x, y), z, 0.0)
    br = s.n('TexBrick'); s.nt.links.new(v, br.inputs['Vector'])
    for k, val in (('Scale', 1.0), ('Mortar Size', 0.012), ('Mortar Smooth', 0.1), ('Bias', 0.0), ('Brick Width', 0.24), ('Row Height', 0.075)): br.inputs[k].default_value = val
    s.put(br.inputs['Color1'], _c(col)); s.put(br.inputs['Color2'], _c(col2)); s.put(br.inputs['Mortar'], mortar)
    s.set(col=s.mix(1.0, br.outputs['Color'], s.rng(s.noise(0.5, 3.0), 0.3, 0.7, 0.85, 1.1), 'MULTIPLY'), rough=0.85)
    s.bump(s.math('SUBTRACT', 1.0, br.outputs['Fac']), 0.5, 0.004); return s.m

def m_panels(name, col, w=1.5, h=0.75, seam=0.006, rough=0.3, coat=0.5, metal=0.0, tone=0.06, emit=0.0):
    """wall cladding: enamelled panels w x h in a stack bond with dark open seams, each panel a hair different"""
    s = NT(name); col = _c(col); x, y, z = s.xyz(); u = s.math('ADD', x, y)
    jx = s.math('LESS_THAN', s.fract(u, w), seam / w); jz = s.math('LESS_THAN', s.fract(z, h), seam / h); j = s.math('MAXIMUM', jx, jz)
    wn = s.n('TexWhiteNoise', noise_dimensions='2D'); s.nt.links.new(s.vec(s.math('FLOOR', s.math('DIVIDE', u, w)), s.math('FLOOR', s.math('DIVIDE', z, h)), 0.0), wn.inputs['Vector'])
    c = s.mix(1.0, col, s.rng(wn.outputs['Value'], 0.0, 1.0, 1.0 - tone, 1.0 + tone), 'MULTIPLY')
    c = s.mix(j, c, (0.012, 0.014, 0.016))
    s.set(col=c, rough=s.mixf(j, s.rng(s.noise(1.6, 3.0), 0.3, 0.7, max(0.04, rough - 0.08), rough + 0.1), 0.8), coat=coat, metal=metal)
    if emit: s.set(emit=c, es=emit)
    s.bump(s.math('SUBTRACT', 1.0, j), 0.8, 0.004); return s.m

def m_rail(name, rust=True):
    if rust: return m_pbr(name, (0.17, 0.10, 0.065), 0.8, 0.3, vary=0.12)
    return m_pbr(name, (0.62, 0.63, 0.65), 0.24, 1.0, vary=0.08)

# ================================================================ parts both sets use
def _rails(mb, yc, ztop, x0, x1, top, side, h=0.149):
    """a pair of real-profile rails (flat-bottom, head / web / foot) centred on y = yc, head at ztop"""
    for sy in (-RAIL_Y, RAIL_Y):
        y = yc + sy; z = ztop - h
        prof = [(-0.0625, 0), (0.0625, 0), (0.0625, 0.011), (0.011, 0.03), (0.008, 0.104), (0.0335, 0.113), (0.0335, 0.142), (0.024, h),
                (-0.024, h), (-0.0335, 0.142), (-0.0335, 0.113), (-0.008, 0.104), (-0.011, 0.03), (-0.0625, 0.011)]
        mats = [side] * 14; mats[7] = top; mats[6] = top; mats[8] = top
        mb.prism([(y + a, z + b) for a, b in prof], x0, x1, side, caps=False, mats=mats)

def _fastening(mb, x, yc, zfoot, clip, pad):
    """under each rail at one sleeper or base plate: a pad and two spring clips"""
    for sy in (-RAIL_Y, RAIL_Y):
        y = yc + sy
        mb.box((x - 0.085, y - 0.105, zfoot - 0.006), (x + 0.085, y + 0.105, zfoot + 0.004), pad)
        for s2 in (-1, 1):
            mb.box((x - 0.05, y + s2 * 0.062 - 0.028, zfoot + 0.004), (x + 0.05, y + s2 * 0.062 + 0.028, zfoot + 0.034), clip)

def _lamp_mesh(S, M, h=4.3, reach=0.62):
    """a platform lamp: tapered post on a base sleeve, a short arm, a flat LED luminaire with its lens underneath.
    Local frame: post at the origin, the head reaches towards +y."""
    mb = MB()
    mb.cyl((0, 0, 0), (0, 0, 0.3), 0.085, M['steel'], 12); mb.cyl((0, 0, 0.3), (0, 0, h), 0.06, M['steel'], 12, r1=0.042)
    mb.cyl((0, 0, 0), (0, 0, 0.012), 0.13, M['galv'], 12)
    mb.cyl((0, 0, h - 0.04), (0, reach - 0.2, h + 0.05), 0.03, M['steel'], 8)
    mb.box((-0.11, reach - 0.3, h + 0.02), (0.11, reach + 0.3, h + 0.075), M['steel'])
    mb.box((-0.08, reach - 0.24, h + 0.012), (0.08, reach + 0.24, h + 0.021), M['lens'])
    return mb

def _bench(mb, M, cx, cy, top, L=2.4, D=0.45, back=None):
    """a slatted bench on two steel frames; seat top at `top`, the same footprint as the kit's plank. back = +1 / -1:
    a low back rest on that y side"""
    n = 5; w = 0.074
    for i in range(n):
        y = cy - D / 2 + w / 2 + i * (D - w) / (n - 1)
        mb.box((cx - L / 2, y - w / 2, top - 0.032), (cx + L / 2, y + w / 2, top), M['wood'])
    for sx in (-1, 1):
        x = cx + sx * (L / 2 - 0.35)
        mb.box((x - 0.025, cy - D / 2 + 0.02, top - 0.075), (x + 0.025, cy + D / 2 - 0.02, top - 0.032), M['steel'])
        mb.box((x - 0.025, cy - 0.03, 0.012), (x + 0.025, cy + 0.03, top - 0.075), M['steel'])
        mb.box((x - 0.04, cy - D / 2 + 0.03, 0.0), (x + 0.04, cy + D / 2 - 0.03, 0.014), M['steel'])
        if back:
            yb = cy + back * (D / 2 + 0.05)
            mb.box((x - 0.02, yb - 0.018, top - 0.06), (x + 0.02, yb + 0.018, top + 0.42), M['steel'])
    if back:
        yb = cy + back * (D / 2 + 0.05) - back * 0.03
        for z in (top + 0.2, top + 0.33): mb.box((cx - L / 2, yb - 0.014, z), (cx + L / 2, yb + 0.014, z + 0.085), M['wood'])

def _bin(mb, M, x, y, r=0.2, h=0.82):
    """a litter bin: a steel drum on a short foot with a dark opening under a flat rain lid"""
    mb.cyl((x, y, 0), (x, y, 0.1), r * 0.55, M['steel'], 10); mb.cyl((x, y, 0.1), (x, y, h), r, M['bin'], 14)
    mb.cyl((x, y, h), (x, y, h + 0.012), r * 0.93, M['void'], 14); mb.cyl((x, y, h - 0.03), (x, y, h + 0.006), r + 0.012, M['steel'], 14, caps=False)
    for a in (0.6, 2.7, 4.8): mb.cyl((x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.85, h), (x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.85, h + 0.16), 0.012, M['steel'], 6)
    mb.cyl((x, y, h + 0.16), (x, y, h + 0.185), r + 0.03, M['steel'], 14)

# ================================================================ trees
def _tree_meshes(M, rng):
    """tree shapes of height 1 (scaled per tree): trunk, real branches, foliage in many small clusters at the branch
    ends. Each comes twice: [near] for the trees by the platform, [far] (a fifth of the triangles) for belts and horizon."""
    out = {'broad': [], 'fir': [], 'tall': [], 'bush': []}
    def data(mb, name):
        o = mb.make(name); me = o.data; bpy.data.objects.remove(o, do_unlink=True); return me
    for v in range(3):                                   # broad-leaved crowns: three different skeletons
        st_ = rng.getstate(); pair = []
        for lod in (0, 1):
            rng.setstate(st_); mb = MB(); leaf = (M['leafF'] if lod else M['leaf'])[v]
            mb.cyl((0, 0, 0), (0, 0, 0.36), 0.034, M['bark'], 8, r1=0.022); mb.cyl((0, 0, 0.36), (rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0.74), 0.022, M['bark'], 6, r1=0.006)
            k = 5 + v % 2; a0 = rng.uniform(0, 6.28); ends = [(0, 0, 0.8)]
            for i in range(k):
                a = a0 + i * 6.283 / k + rng.uniform(-0.3, 0.3); R = rng.uniform(0.19, 0.3); z0 = 0.25 + 0.03 * i + rng.uniform(-0.02, 0.02)
                e = (math.cos(a) * R, math.sin(a) * R, rng.uniform(0.5, 0.66)); mid = (e[0] * 0.55, e[1] * 0.55, z0 + (e[2] - z0) * 0.45)
                mb.cyl((0, 0, z0), mid, 0.014, M['bark'], 5, r1=0.01, caps=False); mb.cyl(mid, e, 0.01, M['bark'], 5, r1=0.004, caps=False); ends.append(e)
                ends.append((e[0] * 0.5 + rng.uniform(-0.05, 0.05), e[1] * 0.5 + rng.uniform(-0.05, 0.05), e[2] + rng.uniform(0.1, 0.22)))
            for e in ends:
                mb.blob((e[0], e[1], e[2] + 0.03), rng.uniform(0.10, 0.14), leaf, rng, 3 - lod, (1, 1, 0.82), 0.1)
                for j in range(5 if not lod else 2):
                    a = rng.uniform(0, 6.28); d = rng.uniform(0.07, 0.14)
                    mb.blob((e[0] + math.cos(a) * d, e[1] + math.sin(a) * d, e[2] + rng.uniform(-0.07, 0.12)), rng.uniform(0.055, 0.095), leaf, rng, 2 - lod, (1, 1, 0.85), 0.12)
            pair.append(data(mb, 'hx_treeB%d_%d' % (v, lod)))
        out['broad'].append(pair)
    st_ = rng.getstate(); pair = []
    for lod in (0, 1):                                    # a spruce: whorls of drooping boughs (star-shaped skirts, not cones)
        r2 = random.Random(77); mb = MB(); leaf = (M['leafF'] if lod else M['leaf'])[2]
        mb.cyl((0, 0, 0), (0, 0, 0.9), 0.02, M['bark'], 6, r1=0.004)
        tiers = 15 if not lod else 10; n = 9 if not lod else 6
        for i in range(tiers):
            t = i / (tiers - 1.0); z = 0.15 + t * 0.74; r = 0.2 * (1 - t) ** 0.8 + 0.012; a0 = r2.uniform(0, 6.283); pts = []
            for j in range(2 * n):
                a = a0 + j * 6.283 / (2 * n); tip = j % 2 == 0
                rr = r * (r2.uniform(0.82, 1.18) if tip else r2.uniform(0.42, 0.6)); zz = z - (0.05 * (1 - 0.6 * t) if tip else 0.0) + r2.uniform(-0.012, 0.012)
                pts.append((math.cos(a) * rr, math.sin(a) * rr, zz))
            b0 = mb._add(pts + [(0, 0, z + 0.12 + 0.06 * (1 - t))])
            for j in range(2 * n): mb.f.append((b0 + j, b0 + (j + 1) % (2 * n), b0 + 2 * n)); mb.mi.append(mb._mi(leaf)); mb.sm.append(False)
        pair.append(data(mb, 'hx_treeF_%d' % lod))
    rng.setstate(st_); [rng.random() for _ in range(189)]   # the module's generator moves on exactly as it did with the old cone spruce: every tree keeps its place
    out['fir'].append(pair)
    st_ = rng.getstate(); pair = []
    for lod in (0, 1):                                    # a tall narrow crown (poplar / birch)
        rng.setstate(st_); mb = MB(); leaf = (M['leafF'] if lod else M['leaf'])[3]
        mb.cyl((0, 0, 0), (0, 0, 0.8), 0.02, M['bark2'], 7, r1=0.006)
        for i in range(13):
            z = 0.3 + i * 0.052; r = 0.07 + 0.05 * math.sin(i / 12 * 3.0)      # one column of foliage, not a stack of balls: little sideways scatter, tall blobs
            mb.blob((rng.uniform(-0.04, 0.04) * 0.4, rng.uniform(-0.04, 0.04) * 0.4, z), r, leaf, rng, 2 - lod, (1, 1, 1.7), 0.16)
            for j in range(3 if not lod else 1): mb.blob((rng.uniform(-0.09, 0.09) * 0.8, rng.uniform(-0.09, 0.09) * 0.8, z + rng.uniform(0, 0.05)), r * 0.6, leaf, rng, 2 - lod, (1, 1, 1.4), 0.16)
        pair.append(data(mb, 'hx_treeT_%d' % lod))
    out['tall'].append(pair)
    for v in range(2):                                   # shrubs for hedgerows
        mb = MB(); leaf = M['leafF'][v * 2]
        for i in range(14): mb.blob((rng.uniform(-0.5, 0.5), rng.uniform(-0.35, 0.35), rng.uniform(0.2, 0.7)), rng.uniform(0.22, 0.36), leaf, rng, 2, (1, 1, 0.85), 0.12)
        me = data(mb, 'hx_bush%d' % v); out['bush'].append([me, me])
    return out

def _bg(o):
    """far scenery: the lens, mirrors and shadows see it, diffuse bounce rays skip it and go on to the sky (render time;
    nothing near the people changes)"""
    o.visible_diffuse = False; return o

def _inst(name, me, parent, loc, s, rz, sz=1.0):
    o = _obj(name, me, parent, loc, rz, (s, s, s * sz)); o['hx_inst'] = 1; return o

# ================================================================ helpers a Reel can call
def _halt_mats(S):
    M = {}
    M['steel'] = m_pbr('hx_steel', S['steel'], 0.42, 0.55, coat=0.2, vary=0.06); M['galv'] = m_pbr('hx_galv', S['galv'], 0.5, 0.8, vary=0.1)
    M['roof'] = m_pbr('hx_roof', S['roof'], 0.55, 0.3, vary=0.08); M['soffit'] = m_panels('hx_soffit', S['soffit'], 1.5, 0.6, 0.005, 0.5, 0.0, tone=0.03)
    M['lens'] = _glow_only(m_pbr('hx_lens', (0.9, 0.9, 0.88), 0.3, emit=(1.0, 0.95, 0.86), es=1.2))
    M['void'] = m_pbr('hx_void', (0.01, 0.01, 0.012), 0.6); M['bin'] = m_pbr('hx_bin', S['galv'], 0.4, 0.85, vary=0.12)
    M['wood'] = m_wood('hx_wood', _mul(_c(S['wood']), 0.75), _mul(_c(S['wood']), 1.2))
    M['concrete'] = m_concrete('hx_concrete', (0.42, 0.42, 0.40), 0.0)
    return M

def canopy(st, x0=-17.0, x1=17.0, col_y=PLAT_Y - 4.7, front_y=PLAT_Y - 0.8, back_y=PLAT_Y - 5.05, z=3.15, rise=0.25, bay=6.0,
           lamp_every=3.0, power=0.0, M=None, name='hx_canopy'):
    """a designed platform canopy: slim steel columns on concrete bases along the back of the platform (col_y), a
    tapered cantilever beam on each, purlins, a pale panelled soffit with flush light panels, a dark roof skin, a
    front fascia, a rear gutter and down pipes. The soffit is at z over the columns and rises by `rise` to the front
    edge (front_y), so the platform under it and the 2.5 m along the edge stay free. power > 0 adds one real area
    light per bay (W) for dusk and night; by day the light panels only glow. Returns {'root', 'soffit_z', 'lamps', 'lights'}."""
    M = M or X.get('M') or _halt_mats(HALT)
    k = rise / (front_y - col_y)
    def zs(y): return z + (y - col_y) * k                      # underside of the soffit
    mb = MB(); n = max(2, int(round((x1 - x0 - 4.0) / bay)) + 1); xs = [x0 + 2.0 + i * (x1 - x0 - 4.0) / (n - 1) for i in range(n)]
    pd = 0.10                                                  # purlin depth: beams carry purlins, purlins carry the soffit
    for x in xs:
        mb.box((x - 0.19, col_y - 0.21, 0.0), (x + 0.19, col_y + 0.21, 0.16), M['concrete'])
        mb.box((x - 0.12, col_y - 0.14, 0.16), (x + 0.12, col_y + 0.14, 0.175), M['galv'])
        mb.box((x - 0.07, col_y - 0.10, 0.175), (x + 0.07, col_y + 0.10, zs(col_y) - pd), M['steel'])
        zt = lambda y: zs(y) - pd                              # beam top
        prof = [(back_y + 0.1, zt(back_y + 0.1) - 0.14), (col_y - 0.1, zt(col_y - 0.1) - 0.36), (col_y + 0.1, zt(col_y + 0.1) - 0.36),
                (front_y - 0.08, zt(front_y - 0.08) - 0.12), (front_y - 0.08, zt(front_y - 0.08)), (back_y + 0.1, zt(back_y + 0.1))]
        mb.prism(prof, x - 0.012, x + 0.012, M['steel'])
        mb.prism([(p[0], p[1] - 0.014) for p in prof[:4]] + [(p[0], p[1]) for p in reversed(prof[:4])], x - 0.075, x + 0.075, M['steel'])   # bottom flange
        mb.prism([(back_y + 0.1, zt(back_y + 0.1) - 0.014), (front_y - 0.08, zt(front_y - 0.08) - 0.014), (front_y - 0.08, zt(front_y - 0.08)), (back_y + 0.1, zt(back_y + 0.1))], x - 0.075, x + 0.075, M['steel'])
        mb.cyl((x, col_y - 0.14, 0.05), (x, col_y - 0.14, zs(back_y) - 0.05), 0.035, M['galv'], 8)             # down pipe
        mb.cyl((x, col_y - 0.14, zs(back_y) - 0.06), (x, back_y + 0.05, zs(back_y) - 0.02), 0.035, M['galv'], 8)
    npl = 6
    for i in range(npl):
        y = back_y + 0.25 + i * (front_y - back_y - 0.45) / (npl - 1)
        mb.prism([(y - 0.03, zs(y - 0.03) - pd), (y + 0.03, zs(y + 0.03) - pd), (y + 0.03, zs(y + 0.03)), (y - 0.03, zs(y - 0.03))], x0 + 0.05, x1 - 0.05, M['galv'])
    sf = [(back_y, zs(back_y)), (front_y, zs(front_y)), (front_y, zs(front_y) + 0.07), (back_y, zs(back_y) + 0.07)]
    mb.prism(sf, x0, x1, M['roof'], mats=[M['soffit'], M['roof'], M['roof'], M['roof']])
    mb.box((x0 - 0.02, front_y - 0.02, zs(front_y) - 0.11), (x1 + 0.02, front_y + 0.03, zs(front_y) + 0.10), M['steel'])     # fascia
    for x in (x0 - 0.02, x1 - 0.03): mb.prism([(back_y, zs(back_y) - 0.11), (front_y, zs(front_y) - 0.11), (front_y, zs(front_y) + 0.10), (back_y, zs(back_y) + 0.10)], x, x + 0.05, M['steel'])
    mb.box((x0, back_y - 0.13, zs(back_y) - 0.06), (x1, back_y + 0.0, zs(back_y) + 0.05), M['galv'])                         # gutter
    lamps = []; yl = col_y + 2.6; nl = max(1, int((x1 - x0 - 3.0) / lamp_every) + 1)
    for i in range(nl):
        x = x0 + 1.5 + i * (x1 - x0 - 3.0) / max(1, nl - 1)
        if min(abs(x - c) for c in xs) < 0.25: x += 0.4
        mb.box((x - 0.64, yl - 0.09, zs(yl) - 0.022), (x + 0.64, yl + 0.09, zs(yl) + 0.01), M['steel'])
        mb.box((x - 0.6, yl - 0.06, zs(yl) - 0.027), (x + 0.6, yl + 0.06, zs(yl) - 0.02), M['lens']); lamps.append((x, yl, zs(yl) - 0.03))
    o = mb.make(name, st); lights = []
    if power > 0:
        import kit
        for i, x in enumerate(xs[:-1]):
            xm = (x + xs[i + 1]) / 2
            lights.append(kit.light('hx_canl', 'AREA', (xm, yl, zs(yl) - 0.06), power, (1.0, 0.94, 0.85), st, size=1.3, size_y=0.2, shape='RECTANGLE', shadow=True))
    X.setdefault('canopy_lamps', []).extend(lamps)
    if lights: X['canopy_lit'] = True
    return {'root': o, 'soffit_z': zs, 'lamps': lamps, 'lights': lights, 'columns': [(x, col_y) for x in xs]}

def name_sign(st, loc=(-6.0, PLAT_Y - 0.9, 2.72), w=2.2, h=0.35, top=None, M=None, name='hx_sign'):
    """an empty station-name sign frame hanging from the canopy, its face towards the platform (-y). The text is the
    Reel's own image plane (w x h) at `loc`, rotation (90 deg, 0, 0): this builds the box behind it, a slim rim and two
    hangers up to `top` (default 0.75 m above). Returns {'loc', 'rot', 'size'} for that plane."""
    M = M or X.get('M') or _halt_mats(HALT); x, y, z = loc; top = z + 0.75 if top is None else top
    mb = MB()
    mb.box((x - w / 2 - 0.05, y + 0.015, z - h / 2 - 0.035), (x + w / 2 + 0.05, y + 0.065, z + h / 2 + 0.035), M['steel'])
    for zz in (z - h / 2 - 0.035, z + h / 2 + 0.012): mb.box((x - w / 2 - 0.05, y - 0.012, zz), (x + w / 2 + 0.05, y + 0.015, zz + 0.023), M['galv'])
    for xx in (x - w / 2 - 0.05, x + w / 2 + 0.027): mb.box((xx, y - 0.012, z - h / 2 - 0.035), (xx + 0.023, y + 0.015, z + h / 2 + 0.035), M['galv'])
    for xx in (x - w / 2 + 0.25, x + w / 2 - 0.25): mb.cyl((xx, y + 0.04, z + h / 2 + 0.03), (xx, y + 0.04, top), 0.012, M['galv'], 6)
    mb.make(name, st)
    return {'loc': tuple(loc), 'rot': (math.radians(90), 0, 0), 'size': (w, h)}

def clock(st, loc=(-11.5, PLAT_Y - 2.3, 2.72), r=0.3, top=None, M=None, name='hx_clock'):
    """a round station clock with two faces along the platform: hour marks and two hands, no digits"""
    M = M or X.get('M') or _halt_mats(HALT); x, y, z = loc; top = z + 0.7 if top is None else top
    face = _glow_only(m_pbr(name + '_face', (0.9, 0.9, 0.87), 0.35, emit=(1.0, 0.97, 0.9), es=0.35)); mb = MB()
    mb.cyl((x - 0.07, y, z), (x + 0.07, y, z), r, M['steel'], 28); mb.cyl((x - 0.074, y, z), (x + 0.074, y, z), r - 0.03, face, 28)
    for sx in (-1, 1):
        xf = x + sx * 0.076
        for i in range(12):
            a = i * math.pi / 6; r0 = r - (0.085 if i % 3 == 0 else 0.06); r1 = r - 0.04
            mb.cyl((xf, y + math.sin(a) * r0, z + math.cos(a) * r0), (xf, y + math.sin(a) * r1, z + math.cos(a) * r1), 0.007 if i % 3 else 0.011, M['void'], 4)
        for a, L, t in ((math.radians(305), r * 0.5, 0.012), (math.radians(60), r * 0.74, 0.009)):
            mb.cyl((xf + sx * 0.003, y, z), (xf + sx * 0.003, y + sx * math.sin(a) * L, z + math.cos(a) * L), t, M['void'], 4)
    mb.cyl((x, y, z + r), (x, y, top), 0.016, M['steel'], 6)
    return mb.make(name, st)

def dusk(st, k=1.0, post=600.0, shelter=60.0):
    """evening: the lamp lenses and light panels turn up and each platform lamp gets a real light (a spot down from
    its head); call it after the set is built. k scales everything; the canopy's own lights come from canopy(power=)."""
    import kit
    for m in bpy.data.materials:
        if m.name.split('.')[0] in ('hx_lens', 'hx_shlight') and m.node_tree:
            b = m.node_tree.nodes.get('Principled BSDF')
            if b: b.inputs['Emission Strength'].default_value = 9.0 * k; _glow_only(m, False)
    out = []
    for (x, y, z) in X.get('lamps', []):
        l = kit.light('hx_lampl', 'SPOT', (x, y, z - 0.03), post * k, (1.0, 0.9, 0.75), st, spot_size=2.3, spot_blend=0.6, shadow_soft_size=0.12); out.append(l)
    for (x, y, z) in X.get('shelter_lamps', []):
        out.append(kit.light('hx_shl', 'AREA', (x, y, z - 0.03), shelter * k, (1.0, 0.92, 0.8), st, size=1.6, size_y=0.1, shape='RECTANGLE'))
    if not X.get('canopy_lit'):
        for (x, y, z) in X.get('canopy_lamps', [])[::2]: out.append(kit.light('hx_canl', 'AREA', (x, y, z - 0.03), 110.0 * k, (1.0, 0.94, 0.85), st, size=1.2, size_y=0.12, shape='RECTANGLE'))
    return out

# ================================================================ the open-air platform
def _kids(st, *prefix): return [o for o in st.children if o.name.startswith(prefix)]
def _hide(objs):
    for o in objs:
        o.hide_render = True; o.hide_viewport = True
        for c in o.children: c.hide_render = True; c.hide_viewport = True
def _swap(objs, m):
    for o in objs:
        if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(m)

def _shelter(st, M, sx, sy, face=1, name='hx_shelter'):
    """the waiting shelter on the kit's footprint (roof 4.2 x 1.9 at 2.5 m, posts along the back, bench in the same
    place with its seat at the same height): steel posts with cantilever arms, a framed roof with a pale underside
    and a light strip, a glass back and two half-depth glass ends with a frosted band, a slatted bench with a back.
    face = 1: open towards +y (the track); -1: turned round (far platform)."""
    mb = MB(); f = face
    def Y(v): return sy + f * v
    def bx(a, b, m, top=None): mb.box((a[0], min(Y(a[1]), Y(b[1])), a[2]), (b[0], max(Y(a[1]), Y(b[1])), b[2]), m, top)
    for dx in (-2.0, 0.0, 2.0):
        x = sx + dx
        bx((x - 0.1, -0.9, 0.0), (x + 0.1, -0.7, 0.012), M['galv']); bx((x - 0.04, -0.84, 0.012), (x + 0.04, -0.76, 2.42), M['steel'])
        prof = [(Y(-0.95), 2.36), (Y(-0.7), 2.30), (Y(0.93), 2.43), (Y(0.93), 2.49), (Y(-0.95), 2.49)]
        mb.prism(prof if f > 0 else prof[::-1], x - 0.03, x + 0.03, M['steel'])
    bx((sx - 2.1, -0.95, 2.49), (sx + 2.1, 0.95, 2.535), M['soffit']); bx((sx - 2.1, -0.95, 2.535), (sx + 2.1, 0.95, 2.56), M['roof'])
    for (a, b) in (((sx - 2.12, 0.93, 2.47), (sx + 2.12, 0.97, 2.6)), ((sx - 2.12, -0.97, 2.47), (sx + 2.12, -0.93, 2.6)),
                   ((sx - 2.12, -0.97, 2.47), (sx - 2.08, 0.97, 2.6)), ((sx + 2.08, -0.97, 2.47), (sx + 2.12, 0.97, 2.6))): bx(a, b, M['steel'])
    bx((sx - 2.1, -1.07, 2.44), (sx + 2.1, -0.97, 2.52), M['galv'])                                   # gutter
    mb.cyl((sx + 2.0, Y(-0.9), 0.02), (sx + 2.0, Y(-0.9), 2.45), 0.025, M['galv'], 6)
    for i in range(4):                                                                               # glass back, four panes
        x0 = sx - 2.0 + i * 1.0 + (0.05 if i % 2 == 0 else 0.02); x1 = sx - 2.0 + (i + 1) * 1.0 - (0.02 if i % 2 == 0 else 0.05)
        bx((x0, -0.812, 0.2), (x1, -0.80, 2.2), M['glass'])
    for z in (0.16, 2.2): bx((sx - 2.0, -0.825, z), (sx + 2.0, -0.787, z + 0.04), M['steel'])
    for dx in (-2.03, 2.018):                                                                        # half-depth glass ends
        bx((sx + dx, -0.78, 0.2), (sx + dx + 0.012, -0.05, 2.2), M['glass'])
        for z in (0.16, 2.2): bx((sx + dx - 0.012, -0.80, z), (sx + dx + 0.024, -0.05, z + 0.04), M['steel'])
    bx((sx - 1.2, -0.33, 2.478), (sx + 1.2, -0.27, 2.49), M['shlight'])
    sub = MB(); _bench(sub, M, sx, Y(-0.45), 0.60, 2.4, 0.45, back=-f)
    mb.v += sub.v; off = len(mb.v) - len(sub.v)
    for fc, mi, sm in zip(sub.f, sub.mi, sub.sm): mb.f.append(tuple(off + j for j in fc)); mb.mi.append(mb._mi(sub.mats[mi])); mb.sm.append(sm)
    X.setdefault('shelter_lamps', []).append((sx, Y(-0.3), 2.478))
    return mb.make(name, st)

def _fence(mb, M, x0, x1, y, h=1.2, bay=2.5):
    """a welded-mesh panel fence: flat steel posts, a mesh sheet per bay, double wires top and bottom"""
    n = int(round((x1 - x0) / bay))
    for i in range(n + 1):
        x = x0 + i * (x1 - x0) / n
        mb.box((x - 0.03, y - 0.02, 0.0), (x + 0.03, y + 0.02, h + 0.05), M['fence']); mb.box((x - 0.035, y - 0.025, h + 0.05), (x + 0.035, y + 0.025, h + 0.06), M['fence'])
    mb.face([(x0, y, 0.06), (x1, y, 0.06), (x1, y, h), (x0, y, h)], M['mesh'])
    for z in (0.08, h - 0.02, h - 0.22): mb.box((x0, y - 0.006, z - 0.006), (x1, y + 0.006, z + 0.006), M['fence'])

def _hedge(mb, M, rng, x0, x1, yc, w, z0, z1, step=0.5):
    """a clipped hedge: a long loaf with an uneven top and sides, in leaf material"""
    n = int((x1 - x0) / step); ring = []
    sec = [(-0.5, 0.0), (-0.52, 0.55), (-0.42, 0.93), (-0.18, 1.0), (0.18, 1.0), (0.42, 0.93), (0.52, 0.55), (0.5, 0.0)]
    for i in range(n + 1):
        x = x0 + i * (x1 - x0) / n; hz = z1 + 0.07 * math.sin(i * 0.37) + rng.uniform(-0.05, 0.05)
        ring.append([(x + rng.uniform(-0.05, 0.05), yc + a * w * (1 + rng.uniform(-0.07, 0.07)), z0 + b * (hz - z0) * (1 + (rng.uniform(-0.03, 0.03) if b > 0 else 0))) for a, b in sec])
    b0 = mb._add([p for r in ring for p in r]); k = len(sec); mi = mb._mi(M['hedge'])
    for i in range(n):
        for j in range(k - 1):
            a = b0 + i * k + j; mb.f.append((a, a + 1, a + k + 1, a + k)); mb.mi.append(mi); mb.sm.append(True)
    for i in (0, n): mb.f.append(tuple(b0 + i * k + j for j in range(k))); mb.mi.append(mi); mb.sm.append(False)

def _signal(mb, M, x, y, zg, face=1):
    """a lineside light signal as a shape: mast on a concrete foot, a dark head with three hooded lenses (one lit),
    a ladder behind. No plates, no numbers."""
    mb.box((x - 0.3, y - 0.3, zg - 0.1), (x + 0.3, y + 0.3, zg + 0.25), M['concrete']); mb.cyl((x, y, zg + 0.25), (x, y, zg + 4.6), 0.055, M['galv'], 8)
    xf = x + face * 0.09
    mb.box((min(x, xf) - 0.02, y - 0.19, zg + 3.5), (max(x, xf) + 0.02, y + 0.19, zg + 4.55), M['void'])
    mb.cyl((x - 0.02 * face, y, zg + 4.55), (xf + 0.02 * face, y, zg + 4.55), 0.19, M['void'], 12)
    for i, z in enumerate((zg + 3.72, zg + 4.02, zg + 4.32)):
        mb.cyl((xf, y, z), (xf + face * 0.16, y, z + 0.02), 0.085, M['void'], 10, caps=False)
        mb.cyl((xf + face * 0.021, y, z), (xf + face * 0.03, y, z), 0.062, M['sigred'] if i == 0 else M['sigoff'], 10)
    for s2 in (-0.17, 0.17): mb.cyl((x - face * 0.22, y + s2, zg + 0.3), (x - face * 0.22, y + s2, zg + 4.3), 0.012, M['galv'], 4)
    for i in range(13): mb.cyl((x - face * 0.22, y - 0.17, zg + 0.5 + i * 0.3), (x - face * 0.22, y + 0.17, zg + 0.5 + i * 0.3), 0.009, M['galv'], 4)
    for z in (zg + 2.0, zg + 4.2): mb.cyl((x, y, z), (x - face * 0.22, y, z), 0.012, M['galv'], 4)

def _house(mb, M, x, y, w, d, eave, ridge, wall, roof, zg, axis='x', windows=0, floors=1, chimney=True, win=None, fz=None):
    """a simple building: walls, a pitched roof with a small overhang, rows of framed windows on both long sides"""
    if axis == 'x':
        mb.box((x - w / 2, y - d / 2, zg), (x + w / 2, y + d / 2, eave), wall)
        mb.prism([(y - d / 2 - 0.3, eave - 0.05), (y + d / 2 + 0.3, eave - 0.05), (y, ridge)], x - w / 2 - 0.25, x + w / 2 + 0.25, roof)
        if chimney: mb.box((x + w * 0.22, y - 0.3, eave), (x + w * 0.22 + 0.6, y + 0.3, ridge + 0.5), wall)
        if windows and win:
            for fl in range(floors):
                zc = (zg if fz is None else fz) + 1.6 + fl * 2.9
                for i in range(windows):
                    xc = x - w / 2 + (i + 0.5) * w / windows
                    for sy in (-1, 1):
                        yy = y + sy * d / 2
                        mb.box((xc - 0.58, yy - 0.05, zc - 0.78), (xc + 0.58, yy + 0.05, zc + 0.78), win[0])
                        mb.box((xc - 0.5, yy - 0.065, zc - 0.7), (xc + 0.5, yy + 0.065, zc + 0.7), win[1])
                        mb.box((xc - 0.025, yy - 0.075, zc - 0.7), (xc + 0.025, yy + 0.075, zc + 0.7), win[0]); mb.box((xc - 0.5, yy - 0.075, zc + 0.2), (xc + 0.5, yy + 0.075, zc + 0.25), win[0])
    else:
        mb.box((x - d / 2, y - w / 2, zg), (x + d / 2, y + w / 2, eave), wall)
        mb.prism([(x - d / 2 - 0.3, eave - 0.05), (x + d / 2 + 0.3, eave - 0.05), (x, ridge)], y - w / 2 - 0.25, y + w / 2 + 0.25, roof, axis='y')

def upgrade_halt(st, **style):
    """called by rail.build_halt() when haltx >= 1: turns the kit's halt (already built under `st`) into a real one"""
    import kit
    S = dict(HALT); S.update(style)
    if kit.K.get('haltx', 0) >= 2 and 'dress' not in style and HALT['dress'] == 'country': S['dress'] = 'town'
    town = S['dress'] == 'town'; far = S['far'] or ('platform' if town else 'verge'); T2 = S['track2']
    rng = random.Random(2112); X.clear(); PY = PLAT_Y; ZG = -1.15                     # ZG: the kit's ground level
    M = _halt_mats(S); X['M'] = M; X['style'] = S
    M['pave'] = m_paving('hx_pave', PY, -1.0, c1=S['slab'], c2=S['slab2'], grout=S['grout'], cop=S['coping'], tact=S['tactile'])
    M['pave0'] = m_paving('hx_pave0', PY, -1.0, c1=S['slab'], c2=S['slab2'], grout=S['grout'], bands=False)
    M['cop'] = m_concrete('hx_cop', S['coping'], 1.2, rough=0.8)
    M['wall'] = m_concrete('hx_wall', (0.36, 0.36, 0.35), 2.0, z0=-1.0, z1=-0.2, k=0.9)
    M['line'] = m_pbr('hx_line', S['line'], 0.55, vary=0.1)
    M['ballast'] = m_ballast('hx_ballast'); M['sleeper'] = m_concrete('hx_sleeper', (0.27, 0.26, 0.245), 0.0, rough=0.9, bumpy=0.4)
    M['railtop'] = m_rail('hx_railtop', False); M['railside'] = m_rail('hx_railside', True)
    M['clip'] = m_pbr('hx_clip', (0.09, 0.07, 0.06), 0.7, 0.5); M['pad'] = m_pbr('hx_pad', (0.03, 0.03, 0.03), 0.8)
    M['glass'] = m_glass('hx_glass', band=(1.32, 1.5)); M['shlight'] = _glow_only(m_pbr('hx_shlight', (0.9, 0.9, 0.88), 0.3, emit=(1.0, 0.95, 0.86), es=1.0))
    M['fence'] = m_pbr('hx_fence', S['steel'], 0.45, 0.6); M['mesh'] = m_mesh('hx_mesh', S['steel'])
    M['leaf'] = [m_leaf('hx_leaf%d' % i, _mul(_c(c), 0.62), _c(c), unit=0.1) for i, c in enumerate(S['leaf'])]
    M['leafF'] = [m_leaf('hx_leafF%d' % i, _mul(_c(c), 0.62), _c(c), unit=0.1, holes=0.0) for i, c in enumerate(S['leaf'])]
    M['hedge'] = m_leaf('hx_hedgeleaf', _mul(_c(S['leaf'][2]), 0.6), _c(S['leaf'][2]), 1.0, 1.0, 0.0)
    M['bark'] = m_wood('hx_bark', (0.09, 0.07, 0.05), (0.17, 0.14, 0.11), 0.9, (6.0, 6.0, 0.6)); M['bark2'] = m_wood('hx_bark2', (0.5, 0.5, 0.47), (0.12, 0.12, 0.11), 0.8, (5.0, 5.0, 14.0))
    M['grass'] = m_grass('hx_grass', '#3f5f2c', '#55763a', '#7b7d48', 0.8)
    M['fields'] = [m_field('hx_field0', '#a89a5a', '#b7a868', 12.0, 0.3), m_field('hx_field1', '#5f8a3c', '#6f9a45', 16.0, 1.2),
                   m_field('hx_field2', '#6b5238', '#7a6044', 9.0, 0.1), m_field('hx_field3', '#8aa04a', '#9bb055', 14.0, 0.8)]
    M['sigred'] = _glow_only(m_pbr('hx_sigred', (0.5, 0.02, 0.02), 0.3, emit=(1.0, 0.08, 0.05), es=5.0)); M['sigoff'] = m_pbr('hx_sigoff', (0.02, 0.025, 0.02), 0.15, coat=1.0)
    M['white'] = m_pbr('hx_white', S['render'], 0.8, vary=0.08); M['tile'] = m_pbr('hx_rooftile', S['rooftile'], 0.75, vary=0.15)
    M['barn'] = m_pbr('hx_barn', (0.07, 0.065, 0.06), 0.8, vary=0.1); M['slate'] = m_pbr('hx_slate', (0.2, 0.21, 0.23), 0.6, vary=0.1)
    M['brick'] = m_brick('hx_brick', S['brick'], _mul(_c(S['brick']), 0.7)); M['brick2'] = m_brick('hx_brick2', '#c9a66b', '#b08d55')
    M['frame'] = m_pbr('hx_frame', (0.86, 0.86, 0.83), 0.5); M['pane'] = m_pbr('hx_pane', (0.03, 0.04, 0.05), 0.06, coat=1.0)
    M['post'] = m_wood('hx_post', (0.2, 0.17, 0.14), (0.33, 0.3, 0.26), 0.85, (8.0, 8.0, 0.8))
    M['asphalt'] = m_pbr('hx_asphalt', (0.09, 0.09, 0.095), 0.85, vary=0.1)

    # ---- what the kit built: keep every object, hide the box parts we replace, give the rest real surfaces
    _hide(_kids(st, 'h_plat', 'h_ballast', 'h_sleeper', 'h_rail', 'h_shroof', 'h_shpost', 'h_shback', 'h_bench', 'h_lpost', 'h_lhead', 'h_fence', 'h_fpost', 'h_hedge'))
    _swap(_kids(st, 'h_grass'), M['grass']); _swap(_kids(st, 'h_ramp'), M['pave0']); _swap(_kids(st, 'h_edge'), M['line'])
    for i, o in enumerate(_kids(st, 'h_field')): _swap([o], M['fields'][i % 4])

    # ---- platform: the same top (z = 0, y PLAT_Y-5 .. PLAT_Y, x -30 .. 30) with a coping nose and a wall down to the ballast
    mb = MB()
    prof = [(PY - 5.0, 0.0), (PY, 0.0), (PY, -0.09), (PY - 0.1, -0.09), (PY - 0.1, -1.3), (PY - 5.0, -1.3)]
    mb.prism(prof, -30.0, 30.0, M['wall'], mats=[M['pave'], M['cop'], M['cop'], M['wall'], M['wall'], M['wall']])
    mb.make('hx_plat', st)

    # ---- track: ballast bed with shoulders, concrete sleepers every 0.6 m with pads and clips, real-profile rails
    mb = MB(); yb = (T2 + 1.75) if T2 else 1.75
    mb.prism([(PY - 0.1, -1.3), (yb + 0.85, -1.3), (yb + 0.85, ZG + 0.01), (yb, -0.95), (PY - 0.1, -0.95)], -200.0, 200.0, M['ballast'])
    mb.make('hx_ballast', st)
    mb = MB()
    for i in range(-160, 161):
        x = i * 0.6
        mb.prism([(x - 0.15, -1.1), (x + 0.15, -1.1), (x + 0.11, -0.921), (x - 0.11, -0.921)], -1.3, 1.3, M['sleeper'], axis='y')
        _fastening(mb, x, 0.0, -0.919, M['clip'], M['pad'])
    tr = mb.make('hx_track', st); X['tris_track'] = mb.tris()
    mb = MB(); _rails(mb, 0.0, HALT_RAIL_Z, -200.0, 200.0, M['railtop'], M['railside']); rl = mb.make('hx_rails', st)
    if T2:
        _obj('hx_track2', tr.data, st, (0, T2, 0)); _obj('hx_rails2', rl.data, st, (0, T2, 0))
        mb = MB(); yt = T2 + 2.05                                                       # cable trough with lids along the far shoulder
        if far != 'platform':
            mb.box((-120.0, yt, -1.08), (120.0, yt + 0.4, -0.86), M['cop'])
            _signal(mb, M, -41.0, T2 + 2.9, ZG, 1)
        _signal(mb, M, 39.0, PY - 1.0, ZG, -1)
        mb.box((40.6, PY - 2.2, ZG), (41.8, PY - 1.7, 0.25), M['galv']); mb.box((40.55, PY - 2.25, 0.25), (41.85, PY - 1.65, 0.3), M['steel'])     # a lineside cabinet
        mb.make('hx_lineside', st)

    # ---- on the platform, in the kit's places: shelter + bench, bin, lamps, fence, hedge
    sx, sy = -6.5, PY - 3.9
    _shelter(st, M, sx, sy, 1)
    mb = MB(); _bin(mb, M, sx - 2.65, PY - 4.55); _fence(mb, M, -30.0, 30.0, PY - 4.95); mb.make('hx_furniture', st)
    cx = S['canopy'] if S['canopy'] is not None else ((-17.0, 17.0) if town else None)
    lamp = _lamp_mesh(S, M).make('hx_lamp', st, (0, 0, -300)); lamp.hide_render = True; X['lamps'] = []
    for x in (-24, -12, 0, 12, 24):
        if cx and cx[0] - 1.0 < x < cx[1] + 1.0: continue                              # under the canopy its own lights do the job
        _obj('hx_lamp', lamp.data, st, (x, PY - 4.6, 0)); X['lamps'].append((x, PY - 4.6 + 0.62, 4.31))
    mb = MB(); _hedge(mb, M, rng, -30.0, 30.0, PY - 6.0, 1.2, ZG - 0.05, 1.32); mb.make('hx_hedge', st)

    # ---- behind the platform: a paved yard at platform level with a bike shelter (country) or a station building (town)
    blocked = []                                                                        # (x0, x1, y0, y1) where no tree may stand
    mb = MB()
    if town:
        bx0, bx1, by0, by1 = -31.0, -11.0, PY - 18.5, PY - 10.0
        mb.box((bx0 - 4, by1 - 0.5, ZG), (bx1 + 4, PY - 6.9, -0.02), M['wall'], M['asphalt'])
        _house(mb, M, (bx0 + bx1) / 2, (by0 + by1) / 2, bx1 - bx0, by1 - by0, 6.4, 9.6, M['brick'], M['tile'], ZG, windows=7, floors=2, win=(M['frame'], M['pane']), fz=0.0)
        mb.box((bx0 - 0.1, by0 - 0.1, ZG), (bx1 + 0.1, by1 + 0.1, 0.35), M['cop'])                              # plinth
        mb.box((bx0 - 0.12, by0 - 0.12, 3.05), (bx1 + 0.12, by1 + 0.12, 3.2), M['cop'])                          # string course
        blocked.append((bx0 - 5, bx1 + 5, by0 - 3, PY - 6.5))
    else:
        bx0, bx1, by0, by1 = -20.5, -12.5, PY - 9.6, PY - 7.3
        mb.box((bx0 - 2.5, by0 - 0.6, ZG), (bx1 + 2.5, PY - 6.9, -0.02), M['wall'], M['asphalt'])
        for x in (bx0, (bx0 + bx1) / 2, bx1):
            for y in (by0 + 0.1, by1 - 0.1): mb.box((x - 0.04, y - 0.04, -0.02), (x + 0.04, y + 0.04, 2.15 if y < by0 + 0.5 else 2.45), M['steel'])
        mb.prism([(by0 - 0.25, 2.12), (by1 + 0.3, 2.47), (by1 + 0.3, 2.53), (by0 - 0.25, 2.18)], bx0 - 0.3, bx1 + 0.3, M['roof'], mats=[M['soffit'], M['roof'], M['roof'], M['roof']])
        for i in range(9): mb.box((bx0, by0 + 0.04, 0.25 + i * 0.2), (bx1, by0 + 0.07, 0.25 + i * 0.2 + 0.12), M['wood'])   # slatted back
        for i in range(8):                                                                                      # hoops to lean a bike on
            x = bx0 + 0.6 + i * 0.95
            for y in (by0 + 0.7, by0 + 1.5): mb.cyl((x, y, -0.02), (x, y, 0.8), 0.022, M['galv'], 6)
            mb.cyl((x, by0 + 0.7, 0.8), (x, by0 + 1.5, 0.8), 0.022, M['galv'], 6)
        blocked.append((bx0 - 3.5, bx1 + 3.5, by0 - 2.5, PY - 6.5))
    mb.make('hx_yard', st)

    # ---- across the tracks
    if T2 and far == 'platform':
        E = T2 + 1.55; M['paveF'] = m_paving('hx_paveF', E, 1.0, c1=S['slab'], c2=S['slab2'], grout=S['grout'], cop=S['coping'], tact=S['tactile'])
        mb = MB()
        mb.prism([(E + 3.4, 0.0), (E, 0.0), (E, -0.09), (E + 0.1, -0.09), (E + 0.1, -1.3), (E + 3.4, -1.3)][::-1], -30.0, 30.0, M['wall'],
                 mats=[M['wall'], M['wall'], M['cop'], M['cop'], M['paveF'], M['wall']])
        mb.box((-30.0, E + 0.1, 0.0), (30.0, E + 0.4, 0.015), M['line'])
        _fence(mb, M, -30.0, 30.0, E + 3.32); _bin(mb, M, 11.6, E + 2.9)
        mb.make('hx_platF', st)
        _shelter(st, M, 8.0, E + 2.3, -1, 'hx_shelterF')
        for x in (-20, -4, 20): _obj('hx_lamp', lamp.data, st, (x, E + 3.05, 0), math.pi); X['lamps'].append((x, E + 3.05 - 0.62, 4.31))
        mb = MB(); _hedge(mb, M, rng, -34.0, 34.0, E + 4.3, 1.1, ZG - 0.05, 1.5)
        hx = -52.0                                                                       # a street of houses behind the far platform
        while hx < 52:
            w = rng.choice((8.0, 9.5, 11.0)); two = rng.random() < 0.6
            _house(mb, M, hx + w / 2, E + 15.0 + rng.uniform(-1, 1), w, 8.0, 5.9 if two else 3.3, 9.2 if two else 6.6, rng.choice((M['brick'], M['brick2'], M['white'])),
                   rng.choice((M['tile'], M['tile'], M['slate'])), ZG, windows=int(w // 2.6), floors=2 if two else 1, win=(M['frame'], M['pane']), chimney=True, fz=0.0)
            hx += w + rng.choice((0.0, 2.5, 4.0))
        _bg(mb.make('hx_town', st))
        blocked.append((-56.0, 56.0, 4.5, E + 22.0))
    elif T2:
        mb = MB(); yv = T2 + 3.4                                                         # a post-and-wire fence along the line
        for i in range(-40, 41):
            mb.cyl((i * 3.0, yv, ZG), (i * 3.0, yv, ZG + 1.15), 0.045, M['post'], 6)
        for z in (0.35, 0.7, 1.05): mb.box((-120.0, yv - 0.004, ZG + z - 0.004), (120.0, yv + 0.004, ZG + z + 0.004), M['galv'])
        mb.make('hx_vergefence', st)

    # ---- trees: every kit tree keeps its root (place, name), and gets a real tree instead of a ball on a stick
    TM = _tree_meshes(M, rng); X['trees'] = 0
    def is_blocked(x, y): return any(a <= x <= b and c <= y <= d for a, b, c, d in blocked)
    for o in list(st.children):
        if not (o.name.startswith('h_tree') and o.type == 'EMPTY'): continue
        fir = any(c.name.startswith('tr_fir') for c in o.children); tk = [c for c in o.children if c.name.startswith('tr_trunk')]
        h = (max(v.co.z for v in tk[0].data.vertices) - min(v.co.z for v in tk[0].data.vertices)) / 0.45 if tk else 6.0
        _hide(list(o.children)); x, y = o.location.x, o.location.y
        if is_blocked(x, y) or (abs(x) < 30 and y < -2.0 and is_blocked(x, y - 12.0)) or (T2 and -3.0 < y < T2 + 3.6): continue   # lkit.set_rail moves near trees 12 m back
        me = (TM['fir'][0] if fir else (rng.choice(TM['broad']) if rng.random() < 0.8 else TM['tall'][0]))[0 if abs(x) < 60 and abs(y) < 45 else 1]
        _inst('hx_tree', me, o, (0, 0, 0), h * rng.uniform(1.0, 1.3), rng.uniform(0, 6.28)); X['trees'] += 1
    # shelter belts (laehegn) on both sides and woods at the ends close the view, a tree line stands on the horizon
    def plant(x, y, h, kinds=('broad', 'broad', 'broad', 'tall', 'fir')):
        if is_blocked(x, y): return
        k = rng.choice(kinds); _bg(_inst('hx_treeX', rng.choice(TM[k])[1], st, (x, y, ZG), h, rng.uniform(0, 6.28))); X['trees'] += 1
    for side, y0 in ((1, (T2 or 0) + (30.0 if far == 'platform' else 19.0)), (-1, -30.0)):
        x = -150.0
        while x < 150.0:
            plant(x, side * abs(y0) + rng.uniform(-2.5, 2.5), rng.uniform(9.0, 14.5)); x += rng.uniform(3.5, 7.0)
            if rng.random() < 0.35: plant(x, side * abs(y0) + rng.uniform(-3, 3), rng.uniform(2.0, 3.5), ('bush',))
    for sxx in (-1, 1):
        for i in range(26):
            y = rng.uniform(-60, 60)
            if -6.0 < y < (T2 or 0) + 5.0: continue
            plant(sxx * rng.uniform(125, 165), y, rng.uniform(10.0, 16.0))
    if far != 'platform' and T2:
        for i in range(22): plant(rng.uniform(-110, 110), T2 + rng.uniform(4.6, 7.5), rng.uniform(1.4, 2.6), ('bush',))
    for i in range(70):
        a = rng.uniform(0, 6.283); tx = math.cos(a) * rng.uniform(170, 195); ty = math.sin(a) * rng.uniform(120, 145)
        if -12.0 < ty < (T2 or 0) + 12.0: ty = -12.0 if ty < (T2 or 0) / 2 else (T2 or 0) + 12.0   # never on the line: a train may come from far out
        plant(tx, ty, rng.uniform(11.0, 17.0))
    mb = MB(); ring = []                                                                 # the far tree line: a dark band with an uneven top
    for i in range(121):
        a = i * 6.2832 / 120; ring.append((math.cos(a) * 198.0, math.sin(a) * 148.0, 9.0 + 3.0 * math.sin(i * 0.9) + 2.0 * math.sin(i * 2.3 + 1) + rng.uniform(-1, 1)))
    for i in range(120):
        p, q = ring[i], ring[i + 1]; mb.face([(p[0], p[1], ZG), (q[0], q[1], ZG), (q[0], q[1], ZG + q[2]), (p[0], p[1], ZG + p[2])], M['hedge'], True)
    _bg(mb.make('hx_treeline', st))
    # farms, a village church and a mast far out in the fields
    mb = MB()
    for (x, y, ax) in ((-48.0, 78.0, 'x'), (66.0, 96.0, 'x'), (-78.0, -74.0, 'x'), (96.0, -66.0, 'y')):
        _house(mb, M, x, y, 15.0, 6.5, ZG + 2.9, ZG + 6.0, M['white'], M['tile'], ZG, ax, windows=5 if ax == 'x' else 0, win=(M['frame'], M['pane']))
        _house(mb, M, x + (16.0 if ax == 'x' else 3.0), y + (9.0 if ax == 'x' else 17.0), 18.0, 9.0, ZG + 3.8, ZG + 7.6, M['barn'], M['slate'], ZG, 'y' if ax == 'x' else 'x', chimney=False)
        blocked.append((x - 12, x + 28, y - 8, y + 22))
    cxh, cyh = -112.0, 100.0
    _house(mb, M, cxh, cyh, 17.0, 8.0, ZG + 6.0, ZG + 10.5, M['white'], M['tile'], ZG, 'x', chimney=False)
    mb.box((cxh - 14.5, cyh - 3.2, ZG), (cxh - 8.5, cyh + 3.2, ZG + 15.0), M['white']); mb.prism([(cyh - 3.4, ZG + 15.0), (cyh + 3.4, ZG + 15.0), (cyh, ZG + 19.5)], cxh - 14.7, cxh - 8.3, M['tile'])
    mx, my = 118.0, 118.0
    mb.cyl((mx, my, ZG), (mx, my, ZG + 46.0), 0.55, M['galv'], 4, r1=0.16)
    for z in (30.0, 38.0, 43.0): mb.cyl((mx, my, ZG + z), (mx, my, ZG + z + 0.25), 1.1, M['galv'], 6); mb.box((mx - 0.2, my - 1.3, ZG + z + 0.3), (mx + 0.2, my - 1.0, ZG + z + 2.3), M['frame'])
    _bg(mb.make('hx_far', st))

    # ---- town dress: the canopy, an empty name-sign frame under it, a clock
    if cx:
        c = canopy(st, cx[0], cx[1], M=M)
        sg = S['sign'] if S['sign'] is not None else (-6.0, PY - 0.9, 2.72)
        X['sign'] = name_sign(st, sg, top=c['soffit_z'](sg[1] + 0.04) - 0.1, M=M)
        clock(st, (-11.5, PY - 2.3, 2.72), top=c['soffit_z'](PY - 2.3) - 0.1, M=M)
    X['root'] = st
    return st

# ================================================================ the metro hall
def upgrade_station(st, **style):
    """called by metro.build_station() when stationx >= 1: turns the kit's hall (already built under `st`) into a
    real station. The kit's lights stay as they are (the people are lit as before); only emissive parts are added."""
    S = dict(HALL); S.update(style); rng = random.Random(407); PY = PLAT_Y; XS.clear(); TL = S['tunnel']
    M = {}; XS['M'] = M; XS['style'] = S
    M['steel'] = m_pbr('mh_steel', S['steel'], 0.26, 1.0, vary=0.08); M['dark'] = m_pbr('mh_dark', S['dark'], 0.5, 0.4, vary=0.06)
    M['galv'] = M['steel']; M['void'] = m_pbr('mh_void', (0.006, 0.006, 0.008), 0.7)
    M['bin'] = m_pbr('mh_bin', S['steel'], 0.35, 1.0, vary=0.12); M['wood'] = m_wood('mh_wood', _mul(_c(S['bench']), 0.75), _mul(_c(S['bench']), 1.15), 0.45)
    M['floor'] = m_paving('mh_floor', PY, -1.0, tile=(1.2, 0.6), c1=S['floor'], c2=S['floor2'], grout=S['grout'], cop=S['coping'], tact=S['tactile'],
                          rough=0.36, cop_w=0.42, tact_w=0.4, speck=0.45, bump=0.3)
    M['edge'] = m_concrete('mh_edge', S['coping'], 1.2, rough=0.5, bumpy=0.1, along='x')
    M['wall'] = m_panels('mh_wall', S['wall'], 1.6, 0.8, 0.008, 0.26, 0.6); M['wall2'] = m_panels('mh_wall2', S['wall2'], 1.6, 0.55, 0.008, 0.3, 0.5, tone=0.035)
    M['col'] = m_panels('mh_col', S['column'], 1000.0, 1.1, 0.006, 0.3, 0.5, tone=0.03)
    M['conc'] = m_concrete('mh_conc', (0.2, 0.2, 0.2), 2.5, z0=-1.2, z1=-0.3, k=0.6); M['slab'] = m_concrete('mh_slab', (0.17, 0.17, 0.165), 5.0, rough=0.8, along='x')
    M['tunnel'] = m_concrete('mh_tunnel', (0.075, 0.075, 0.08), 1.5, rough=0.9, along='x'); M['ceil'] = m_pbr('mh_ceil', (0.02, 0.022, 0.025), 0.8)
    M['baffle'] = m_pbr('mh_baffle', (0.3, 0.31, 0.32), 0.45, 0.6, vary=0.05)
    M['railtop'] = m_rail('mh_railtop', False); M['railside'] = m_pbr('mh_railside', (0.1, 0.075, 0.06), 0.7, 0.4)
    M['clip'] = m_pbr('mh_clip', (0.05, 0.045, 0.04), 0.6, 0.6); M['pad'] = m_pbr('mh_pad', (0.02, 0.02, 0.02), 0.8); M['cable'] = m_pbr('mh_cable', (0.015, 0.015, 0.017), 0.5)
    M['lline'] = m_pbr('mh_lline', (1, 1, 1), 0.3, emit=(0.86, 0.95, 1.0), es=8.3)          # same light per metre of hall as the kit's tubes (13 x 3.6 m at 14)
    M['gap'] = _glow_only(m_pbr('mh_gap', (1, 1, 1), 0.3, emit=(0.75, 0.9, 1.0), es=1.2)); M['svc'] = _glow_only(m_pbr('mh_svc', (1, 1, 1), 0.3, emit=(0.8, 0.9, 1.0), es=4.0))
    M['dots'] = m_dots('mh_dots', plane='yz'); M['pass'] = m_panels('mh_pass', S['wall2'], 1.2, 0.6, 0.006, 0.35, 0.3, tone=0.03)
    M['passl'] = m_pbr('mh_passl', (1, 1, 1), 0.3, emit=(1.0, 0.96, 0.9), es=5.0); M['door'] = m_pbr('mh_door', (0.42, 0.44, 0.46), 0.4, 0.5, vary=0.05)
    M['help'] = _glow_only(m_pbr('mh_help', (1, 1, 1), 0.3, emit=srgb('#3fb6a8'), es=2.5))
    pal = (('#274a55', '#c8b27a', '#d8d4c8'), ('#7a3b34', '#d9cfc0', '#2f5f63'), ('#3b5a3a', '#e0d8c4', '#b8743a'), ('#2b3550', '#b9c4cc', '#c99a3d'))
    M['poster'] = [m_poster('mh_poster%d' % i, *pal[i % 4], seed=i + 1.0) for i in range(6)]

    # ---- what the kit built: keep every object; hide the box parts we replace; panel the walls
    _hide(_kids(st, 'st_plat', 'st_far', 'st_bed', 'st_rail', 'st_tube', 'st_pillar', 'st_bench'))
    _swap(_kids(st, 'st_wallB2', 'st_wallF2'), M['wall2']); _swap([o for o in _kids(st, 'st_wallB', 'st_wallF') if not o.name.startswith(('st_wallB2', 'st_wallF2'))], M['wall'])
    _swap(_kids(st, 'st_ceil'), M['ceil']); _swap(_kids(st, 'st_edge'), M['edge'])

    # ---- platform: the same top (z = 0, y PLAT_Y-7 .. PLAT_Y); a nose with a steel edge, a lit refuge under it
    mb = MB()
    prof = [(PY - 7.0, 0.0), (PY, 0.0), (PY, -0.035), (PY, -0.12), (PY - 0.45, -0.12), (PY - 0.45, -1.2), (PY - 7.0, -1.2)]
    mb.prism(prof, -40.0, 40.0, M['conc'], mats=[M['floor'], M['steel'], M['conc'], M['void'], M['conc'], M['conc'], M['conc']])
    mb.box((-40.0, PY - 0.2, -0.128), (40.0, PY - 0.16, -0.12), M['gap'])
    mb.make('mh_plat', st)
    mb = MB()                                                                            # the far ledge with a cable run on its face
    mb.prism([(1.7, 0.0), (4.65, 0.0), (4.65, -1.2), (1.7, -1.2)][::-1], -40.0, 40.0, M['conc'])
    for z in (-0.26, -0.38, -0.5): mb.cyl((-40.0, 1.66, z), (40.0, 1.66, z), 0.024, M['cable'], 6, caps=False)
    for i in range(-19, 20): mb.box((i * 2.0 - 0.02, 1.62, -0.56), (i * 2.0 + 0.02, 1.7, -0.2), M['steel'])
    mb.make('mh_far_ledge', st)
    # ---- slab track: concrete bed with joints and a drain, base plates with clips every 0.65 m, real-profile rails
    mb = MB(); XE = 40.0 + TL
    mb.box((-XE, PY - 0.45, -1.4), (XE, 1.7, -1.17), M['slab']); mb.box((-XE, -0.11, -1.17), (XE, 0.11, -1.166), M['dark'])
    for i in range(-70, 71):
        x = i * 0.65
        for sy in (-RAIL_Y, RAIL_Y): mb.box((x - 0.1, sy - 0.17, -1.17), (x + 0.1, sy + 0.17, -1.125), M['conc'])
        _fastening(mb, x, 0.0, -1.119, M['clip'], M['pad'])
    _rails(mb, 0.0, HALL_RAIL_Z, -XE, XE, M['railtop'], M['railside'])
    mb.make('mh_track', st)

    # ---- walls: skirting and trims, poster frames, vent grilles (the cladding itself is the panel shader on the kit walls)
    mb = MB(); yb = PY - 6.82                                                            # face of the pale band on the back wall (-8.37)
    mb.box((-40.0, yb, 0.0), (40.0, yb + 0.014, 0.12), M['steel']); mb.box((-40.0, yb, 1.1), (40.0, yb + 0.01, 1.125), M['steel'])
    for i, x in enumerate((-35, -25, -15, -5, 5, 15, 25, 35)):
        mb.box((x - 0.62, yb - 0.03, 1.33), (x + 0.62, yb + 0.012, 3.07), M['dark']); mb.box((x - 0.55, yb + 0.012, 1.4), (x + 0.55, yb + 0.016, 3.0), M['poster'][i % 6])
    yf = 4.62                                                                            # face of the pale band on the far wall
    for i, x in enumerate((-30, -18, -6, 6, 18, 30)):
        mb.box((x - 1.72, yf - 0.02, 0.38), (x + 1.72, yf + 0.03, 2.0), M['dark']); mb.box((x - 1.64, yf - 0.025, 0.46), (x + 1.64, yf - 0.02, 1.92), M['poster'][(i + 3) % 6])
    for x in (-36, -24, -12, 0, 12, 24, 36):
        mb.box((x - 1.2, 4.6, 3.45), (x + 1.2, 4.65, 4.2), M['void'])
        for k in range(8): mb.box((x - 1.2, 4.58, 3.47 + k * 0.09), (x + 1.2, 4.62, 3.5 + k * 0.09), M['baffle'])
    mb.make('mh_walls', st)

    # ---- ceiling with depth: baffle fields either side of the light lines, ducts over the track, continuous light lines
    mb = MB()
    for i in range(-79, 80):
        x = i * 0.5
        mb.box((x - 0.012, PY - 6.85, 4.2), (x + 0.012, PY - 3.75, 4.65), M['baffle']); mb.box((x - 0.012, PY - 1.15, 4.2), (x + 0.012, PY - 0.05, 4.65), M['baffle'])
        mb.box((x - 0.012, 3.4, 4.2), (x + 0.012, 4.65, 4.65), M['baffle'])
    for (y, r) in ((0.2, 0.26), (0.95, 0.16)): mb.cyl((-40.0, y, 4.3), (40.0, y, 4.3), r, M['steel'], 12, caps=False)
    for i in range(-13, 14):
        mb.box((i * 3.0 - 0.02, -0.1, 4.3), (i * 3.0 + 0.02, 1.15, 4.65), M['dark'])
        mb.cyl((i * 3.0, 0.2, 4.3), (i * 3.0 + 0.06, 0.2, 4.3), 0.275, M['dark'], 12, caps=False)
    mb.box((-40.0, -0.9, 4.42), (40.0, -0.5, 4.47), M['dark'])                            # a cable tray
    for z in (4.475, 4.49): mb.cyl((-40.0, -0.7, z), (40.0, -0.62, z), 0.02, M['cable'], 5, caps=False)
    for y in (PY - 2.4, 2.6):
        mb.box((-39.8, y - 0.16, 4.6), (39.8, y + 0.16, 4.65), M['dark']); mb.box((-39.8, y - 0.06, 4.57), (39.8, y + 0.06, 4.6), M['lline'])
    for x in (-27.0, -7.0, 13.0, 33.0):                                                  # camera domes under the baffles
        for y in (PY - 4.9, PY - 0.6):
            mb.cyl((x, y, 4.2), (x, y, 4.12), 0.07, M['steel'], 10); mb.blob((x, y, 4.12), 0.062, M['void'], rng, 2, (1, 1, 1), 0.0)
    mb.make('mh_ceiling', st)
    mb = MB()                                                                            # hanging sign boxes: dim dots, no text; a clock
    for x in (-14.0, 6.0, 26.0):
        mb.box((x - 0.07, PY - 3.6, 2.62), (x + 0.07, PY - 1.2, 3.0), M['dark'])
        for sx in (-1, 1): mb.face([(x + sx * 0.071, PY - 3.5, 2.68), (x + sx * 0.071, PY - 1.3, 2.68), (x + sx * 0.071, PY - 1.3, 2.94), (x + sx * 0.071, PY - 3.5, 2.94)], M['dots'])
        for y in (PY - 3.35, PY - 1.45): mb.cyl((x, y, 3.0), (x, y, 4.6), 0.014, M['steel'], 6)
    mb.make('mh_signs', st)
    clock(st, (-4.0, PY - 3.4, 2.9), 0.27, 4.2, M, 'mh_clock')

    # ---- columns (inside the kit's 0.6 m square), benches (same place and seat height), bins, a help point
    mb = MB()
    for x in (-20, -10, 0, 10, 20):
        y = PY - 4.6
        mb.cyl((x, y, 0.0), (x, y, 0.26), 0.3, M['steel'], 28); mb.cyl((x, y, 0.26), (x, y, 4.42), 0.275, M['col'], 28, caps=False); mb.cyl((x, y, 4.42), (x, y, 4.65), 0.3, M['dark'], 28)
        _bench(mb, M, x + 2.2, PY - 6.3, 0.455, 1.8, 0.5)
        _bin(mb, M, x - 1.6, PY - 6.6, 0.17, 0.78)
    hx, hy = -4.6, PY - 6.74                                                             # help point: a slim post by the wall, a lit ring, no text
    mb.box((hx - 0.14, hy - 0.07, 0.0), (hx + 0.14, hy + 0.07, 1.95), M['dark']); mb.box((hx - 0.14, hy - 0.07, 1.95), (hx + 0.14, hy + 0.07, 2.0), M['help'])
    mb.cyl((hx, hy + 0.07, 1.25), (hx, hy + 0.078, 1.25), 0.055, M['help'], 16); mb.cyl((hx, hy + 0.07, 1.25), (hx, hy + 0.082, 1.25), 0.035, M['steel'], 16)
    for k in range(5): mb.box((hx - 0.07, hy + 0.07, 1.45 + k * 0.03), (hx + 0.07, hy + 0.074, 1.462 + k * 0.03), M['void'])
    mb.make('mh_furniture', st)

    # ---- the ends: a wall with the way out and a service door, a portal, and the tunnel running on with its lights
    for e in (-1, 1):
        mb = MB(); x0 = e * 40.0
        def bx(xa, xb, ya, yb_, za, zb, m, top=None): mb.box((min(x0 + e * xa, x0 + e * xb), ya, za), (max(x0 + e * xa, x0 + e * xb), yb_, zb), m, top)
        py0, py1 = PY - 5.0, PY - 2.2                                                    # the way out: an opening in the end wall
        bx(0, 0.4, PY - 7.0, py0, -1.2, 4.95, M['wall']); bx(0, 0.4, py1, PY, -1.2, 4.95, M['wall']); bx(0, 0.4, py0, py1, 2.6, 4.95, M['wall']); bx(0, 0.4, py0, py1, -1.2, 0.0, M['conc'])
        bx(0, 0.4, PY, 1.7, 3.6, 4.95, M['conc']); bx(0, 0.4, 1.7, 4.8, -1.2, 4.95, M['wall'])
        bx(-0.012, 0.0, PY - 7.0, py0, 0.0, 1.1, M['wall2']); bx(-0.012, 0.0, py1, PY, 0.0, 1.1, M['wall2']); bx(-0.012, 0.0, 1.7, 4.8, 2.15, 3.05, M['wall2'])
        for (ya, yb_) in ((py0 - 0.08, py0), (py1, py1 + 0.08)): bx(-0.03, 0.42, ya, yb_, 0.0, 2.68, M['steel'])
        bx(-0.03, 0.42, py0 - 0.08, py1 + 0.08, 2.6, 2.68, M['steel'])
        bx(0.4, 5.2, py0, py1, -0.2, 0.0, M['conc'], M['floor'])                         # the passage: floor, pale walls, a lit ceiling, stairs up
        bx(0.4, 5.2, py0 - 0.1, py0, 0.0, 2.7, M['pass']); bx(0.4, 5.2, py1, py1 + 0.1, 0.0, 2.7, M['pass']); bx(0.4, 5.2, py0 - 0.1, py1 + 0.1, 2.6, 2.7, M['pass']); bx(5.2, 5.3, py0 - 0.1, py1 + 0.1, 0.0, 6.0, M['pass'])
        bx(0.8, 4.0, (py0 + py1) / 2 - 0.5, (py0 + py1) / 2 + 0.5, 2.585, 2.6, M['passl'])
        for k in range(10): bx(2.2 + k * 0.3, 5.2, py0, py1, 0.0, 0.17 * (k + 1), M['conc'])
        bx(-0.02, 0.0, PY - 6.6, PY - 5.55, 0.0, 2.15, M['steel']); bx(-0.03, -0.02, PY - 6.54, PY - 5.61, 0.02, 2.09, M['door']); bx(-0.07, -0.03, PY - 5.72, PY - 5.69, 1.0, 1.12, M['steel'])   # service door
        bx(-0.06, 0.42, PY - 0.06, PY, -1.2, 3.66, M['dark']); bx(-0.06, 0.42, 1.7, 1.76, -1.2, 3.66, M['dark']); bx(-0.06, 0.42, PY - 0.06, 1.76, 3.6, 3.66, M['dark'])                # portal frame
        # tunnel: walls, roof, a far end, cable trays and service lights that recede into the dark
        bx(0.4, TL, PY - 0.3, PY, -1.2, 3.9, M['tunnel']); bx(0.4, TL, 1.7, 2.0, -1.2, 3.9, M['tunnel']); bx(0.4, TL, PY - 0.3, 2.0, 3.6, 3.9, M['tunnel']); bx(TL, TL + 0.3, PY - 0.3, 2.0, -1.4, 3.9, M['void'])
        for z in (1.9, 2.35): bx(0.4, TL, 1.56, 1.7, z, z + 0.05, M['dark'])
        for z in (1.975, 2.425): mb.cyl((x0 + e * 0.4, 1.63, z), (x0 + e * TL, 1.63, z), 0.022, M['cable'], 5, caps=False)
        for k in range(int(TL // 7.5)): bx(3.0 + k * 7.5, 3.3 + k * 7.5, 1.66, 1.7, 2.85, 2.93, M['svc'])
        mb.make('mh_end%s' % ('A' if e > 0 else 'B'), st)
    XS['root'] = st
    return st
