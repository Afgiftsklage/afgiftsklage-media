# pipeline3d/blender/streets.py: the opt-in upgrade of the kit street and the bus stop (22 Dec 2026). Guide: STREETS.md.
# Switch: streetx=1 on the command line (kit.K). Off by default: with the switch off this file is never imported and
# kit.build_street() builds exactly what it always built. It needs the pro look (look=1); without it nothing happens.
#
# What it adds around the staging, without moving any of it (road, kerb line and height, pavement level and width,
# stop pole, flag and timetable, shelter posts, glass planes, roof, bench top, the lights):
#   the stop      a real shelter in place of the kit / GLB one: box-section posts on bolted base plates, glass with a
#                 frosted band, a roof with an edge profile, gutter and downpipe, a slatted bench on steel legs, a
#                 light box with an abstract panel (no text), a lit strip where the shelter lamp already is, a waste
#                 bin, a tactile field at the door positions, granite bus-kerb stones along the stop
#   the street    gutter and drain grates, manhole covers, street lamps with a real mast, arm and luminaire at the
#                 kit's lamp positions (the kit's point lights stay and do the lighting), a bike stand with two
#                 bicycles, trees of leaves instead of one ball (the kit's near trees keep their objects), tree
#                 grates, a utility cabinet, bollards, parked cars
#   the fronts    Danish city fronts on the far side at the kit's building line (y = 7.6) with a side street, and
#                 set back behind a hedge and a lawn on the near side (y = -16): plinth, shopfronts with recessed
#                 doors and abstract sign shapes, brick or render upper floors with recessed windows, sills, rooms
#                 that are lit, dim, curtained or dark, cornices, gutters, downpipes, roofs with dormers and chimneys
# Generic on purpose: no names, no logos, no readable text, no real shop or operator design.
# Keys (kit.K): streetx (0), sx_seed (11), sx_fronts (1), sx_near (1), sx_cars (1), sx_furn (1), sx_stop (1), sx_win (1.0), sx_lens (3.0),
#   sx_matte (1: the fronts are a self-lit backdrop, 0: really lit, about twice the render time), sx_amb (1.0), sx_moon (0.55)
import bpy, bmesh, math, random
from mathutils import Vector, Quaternion

LOG = {}
FRONTS = []
EM = []          # (material, node, input, night strength, day factor): emission that follows the shot's world (sync)
_ST = {'mode': None}
MATTE = {}       # material name -> its self-lit twin (sx_matte=1)

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)

# ---------------------------------------------------------------- mesh builder (the pattern of train.py)
class MB:
    """collects faces (own corners, a material, a smooth flag); make() welds them into one object"""
    def __init__(s): s.v = []; s.f = []; s.fm = []; s.fs = []; s.mats = []
    def slot(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def face(s, pts, m, smooth=False):
        n = len(s.v); s.v.extend(tuple(p) for p in pts); s.f.append(tuple(range(n, n + len(pts)))); s.fm.append(s.slot(m)); s.fs.append(smooth)
    def box(s, lo, hi, m, smooth=False):
        x0, y0, z0 = (min(lo[i], hi[i]) for i in range(3)); x1, y1, z1 = (max(lo[i], hi[i]) for i in range(3))
        p = ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        for a, b, c, d in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            s.face((p[a], p[b], p[c], p[d]), m, smooth)
    def rbox(s, lo, hi, m, r=0.02, seg=2):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        size = [abs(hi[i] - lo[i]) for i in range(3)]; c = Vector([(hi[i] + lo[i]) / 2 for i in range(3)])
        for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        r = min(r, 0.49 * min(size))
        if r > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=0.5, affect='EDGES')
        for f in bm.faces: s.face([v.co + c for v in f.verts], m, True)
        bm.free()
    def cyl(s, p0, p1, r, m, n=14, caps=True, r1=None, smooth=True):
        p0, p1 = Vector(p0), Vector(p1); ax = (p1 - p0).normalized(); r1 = r if r1 is None else r1
        a = ax.orthogonal().normalized(); b = ax.cross(a)
        ring = [(a * math.cos(2 * math.pi * i / n) + b * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            s.face((p0 + ring[i] * r, p0 + ring[j] * r, p1 + ring[j] * r1, p1 + ring[i] * r1), m, smooth)
        if caps:
            s.face([p0 + q * r for q in reversed(ring)], m); s.face([p1 + q * r1 for q in ring], m)
    def tube(s, path, r, m, n=8, closed=False, caps=True):
        """a round tube swept along a list of points (parallel-transport frame, so it does not twist)"""
        P = [Vector(p) for p in path]; k = len(P)
        def tan(i):
            a = P[(i - 1) % k] if (closed or i > 0) else P[i]; b = P[(i + 1) % k] if (closed or i < k - 1) else P[i]
            return (b - a).normalized()
        t = tan(0); a = t.orthogonal().normalized(); rings = []
        for i in range(k):
            t = tan(i); a = (a - t * a.dot(t)).normalized(); b = t.cross(a)
            rings.append([P[i] + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * r for j in range(n)])
        for i in range(k if closed else k - 1):
            A, B = rings[i], rings[(i + 1) % k]
            for j in range(n):
                s.face((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]), m, True)
        if caps and not closed:
            s.face(list(reversed(rings[0])), m); s.face(rings[-1], m)
    def loft(s, rings, m, caps=True, smooth=False):
        """quads between consecutive closed rings of equal length (+ end caps)"""
        k = len(rings[0])
        for A, B in zip(rings[:-1], rings[1:]):
            for j in range(k): s.face((A[j], A[(j + 1) % k], B[(j + 1) % k], B[j]), m, smooth)
        if caps: s.face(list(reversed(rings[0])), m); s.face(rings[-1], m)
    def make(s, name, parent=None, loc=(0, 0, 0), rz=0.0, sharp=32.0):
        return _obj(name, s.mesh(name, sharp), parent, loc, rz)
    def mesh(s, name, sharp=32.0):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.fm); me.polygons.foreach_set('use_smooth', s.fs)
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        try: me.set_sharp_from_angle(angle=math.radians(sharp))
        except Exception: pass
        me.update(); LOG['tris'] = LOG.get('tris', 0) + sum(len(p.vertices) - 2 for p in me.polygons)
        return me

def _obj(name, data, parent=None, loc=(0, 0, 0), rz=0.0, scale=None):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    o.location = loc; o.rotation_euler = (0, 0, rz)
    if scale: o.scale = scale
    LOG['objects'] = LOG.get('objects', 0) + 1
    return o

# ---------------------------------------------------------------- materials (all tagged afk_pro: look.py leaves them alone)
def _new(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    m['afk_pro'] = 1
    return m, m.node_tree, m.node_tree.nodes.get('Principled BSDF')
def _pbr(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0, day=1.0, mottle=0.0, mscale=6.0, bump=0.0, low=0.0):
    """a plain physically based surface; mottle = slow colour and roughness variation, bump = fine grain,
    low = dirt that gathers towards the ground (0..1 m)"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    b.inputs['Base Color'].default_value = (*col[:3], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    try: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.06
    except Exception: pass
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit[:3], 1); b.inputs['Emission Strength'].default_value = es
        EM.append((m.name, 'Principled BSDF', 'Emission Strength', es, day)); _nolamp(m)
    if mottle or bump or low:
        ge = N('ShaderNodeNewGeometry'); src = None
        if mottle:
            nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = mscale; nz.inputs['Detail'].default_value = 5.0; nz.inputs['Roughness'].default_value = 0.6
            L(ge.outputs['Position'], nz.inputs['Vector'])
            mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7
            mr.inputs['To Min'].default_value = 1.0 - mottle; mr.inputs['To Max'].default_value = 1.0 + mottle * 0.6; L(nz.outputs[0], mr.inputs['Value'])
            mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
            mx.inputs['A'].default_value = (*col[:3], 1); L(mr.outputs[0], mx.inputs['B']); src = mx.outputs['Result']
            rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = max(0.02, rough - 0.12); rr.inputs['To Max'].default_value = min(1.0, rough + 0.12)
            L(nz.outputs[0], rr.inputs['Value']); L(rr.outputs[0], b.inputs['Roughness'])
        if low:
            sp = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sp.inputs[0])
            hm = N('ShaderNodeMapRange'); hm.inputs['From Min'].default_value = 1.1; hm.inputs['From Max'].default_value = 0.1; hm.inputs['To Max'].default_value = low; L(sp.outputs['Z'], hm.inputs['Value'])
            dk = N('ShaderNodeMix'); dk.data_type = 'RGBA'; L(hm.outputs[0], dk.inputs['Factor'])
            if src is not None: L(src, dk.inputs['A'])
            else: dk.inputs['A'].default_value = (*col[:3], 1)
            dk.inputs['B'].default_value = (col[0] * 0.35, col[1] * 0.33, col[2] * 0.3, 1); src = dk.outputs['Result']
        if src is not None: L(src, b.inputs['Base Color'])
        if bump:
            n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 90.0; n2.inputs['Detail'].default_value = 3.0; L(ge.outputs['Position'], n2.inputs['Vector'])
            bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.004
            L(n2.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def _nolamp(m):
    """a glowing surface that is seen and reflected but never sampled as a lamp: the kit's real lights do the lighting,
    so the new glow adds no noise and no fireflies (and nothing to the light list when the light tree is off)"""
    try: m.cycles.emission_sampling = 'NONE'
    except Exception:
        try: m.emission_sampling = 'NONE'
        except Exception: LOG['nolamp_err'] = 1
def _emit(name, col, es, day=0.1, lights=False):
    """a lit surface that takes no light itself (rooms behind windows, lenses); by day it falls to es x day"""
    m, nt, b = _new(name); nt.nodes.clear(); N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col[:3], 1); em.inputs['Strength'].default_value = es
    nt.links.new(em.outputs[0], out.inputs['Surface']); EM.append((m.name, em.name, 'Strength', es, day))
    _nolamp(m)
    return m
def _glass(name, tint, rough=0.012, r0=0.075, band=None, refl=1.0):
    """a pane as one thin sheet: lets tinted light and shadow rays through, mirrors by angle (no refraction).
    band=(z0, z1, z2, z3): two frosted safety bands at those world heights"""
    m, nt, b = _new(name); nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); tr = N('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint[:3], 1)
    gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Color'].default_value = (refl, refl, refl, 1); gl.inputs['Roughness'].default_value = rough
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; L(lw.outputs['Facing'], pw.inputs[0])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 1.0 - r0; L(pw.outputs[0], mu.inputs[0])
    ad = N('ShaderNodeMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = r0; ad.use_clamp = True; L(mu.outputs[0], ad.inputs[0])
    mx = N('ShaderNodeMixShader'); L(ad.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2])
    last = mx.outputs[0]
    if band:
        ge = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sp.inputs[0])
        def inband(a, c):
            g1 = N('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; g1.inputs[1].default_value = a; L(sp.outputs['Z'], g1.inputs[0])
            g2 = N('ShaderNodeMath'); g2.operation = 'LESS_THAN'; g2.inputs[1].default_value = c; L(sp.outputs['Z'], g2.inputs[0])
            g3 = N('ShaderNodeMath'); g3.operation = 'MULTIPLY'; L(g1.outputs[0], g3.inputs[0]); L(g2.outputs[0], g3.inputs[1]); return g3.outputs[0]
        mxb = N('ShaderNodeMath'); mxb.operation = 'MAXIMUM'; L(inband(band[0], band[1]), mxb.inputs[0]); L(inband(band[2], band[3]), mxb.inputs[1])
        fr = N('ShaderNodeBsdfDiffuse'); fr.inputs['Color'].default_value = (0.6, 0.63, 0.64, 1)
        ft = N('ShaderNodeBsdfTransparent'); ft.inputs['Color'].default_value = (0.86, 0.88, 0.88, 1)
        fm = N('ShaderNodeMixShader'); fm.inputs[0].default_value = 0.16; L(ft.outputs[0], fm.inputs[1]); L(fr.outputs[0], fm.inputs[2])
        m2 = N('ShaderNodeMixShader'); L(mxb.outputs[0], m2.inputs[0]); L(last, m2.inputs[1]); L(fm.outputs[0], m2.inputs[2]); last = m2.outputs[0]
    L(last, out.inputs['Surface']); return m
def _facade_uv(nt):
    """(along the wall, height, 0) in the building's own space, whichever way the wall faces"""
    L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    ge = N('ShaderNodeNewGeometry'); vt = N('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'; vt.convert_from = 'WORLD'; vt.convert_to = 'OBJECT'
    L(ge.outputs['True Normal'], vt.inputs[0]); sn = N('ShaderNodeSeparateXYZ'); L(vt.outputs[0], sn.inputs[0])
    ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(sn.outputs['X'], ab.inputs[0])
    gt = N('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5; L(ab.outputs[0], gt.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'FLOAT'; L(gt.outputs[0], mx.inputs['Factor']); L(sp.outputs['X'], mx.inputs['A']); L(sp.outputs['Y'], mx.inputs['B'])
    cb = N('ShaderNodeCombineXYZ'); L(mx.outputs['Result'], cb.inputs['X']); L(sp.outputs['Z'], cb.inputs['Y'])
    return cb.outputs[0], tc.outputs['Object'], sp.outputs['Z']
def _brick(name, c1, c2, mortar):
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    uv, oc, z = _facade_uv(nt)
    br = N('ShaderNodeTexBrick'); br.offset = 0.5; br.inputs['Scale'].default_value = 1.0
    br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*c2, 1); br.inputs['Mortar'].default_value = (*mortar, 1)
    br.inputs['Mortar Size'].default_value = 0.004; br.inputs['Mortar Smooth'].default_value = 0.5; br.inputs['Bias'].default_value = 0.0
    br.inputs['Brick Width'].default_value = 0.24; br.inputs['Row Height'].default_value = 0.0667; L(uv, br.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.45; nz.inputs['Detail'].default_value = 4.0; L(oc, nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7; mr.inputs['To Min'].default_value = 0.78; mr.inputs['To Max'].default_value = 1.12; L(nz.outputs[0], mr.inputs['Value'])
    hm = N('ShaderNodeMapRange'); hm.inputs['From Min'].default_value = 0.0; hm.inputs['From Max'].default_value = 1.6; hm.inputs['To Min'].default_value = 0.72; hm.inputs['To Max'].default_value = 1.0; L(z, hm.inputs['Value'])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(mr.outputs[0], mu.inputs[0]); L(hm.outputs[0], mu.inputs[1])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    # far away a course of bricks is thinner than a pixel and the mortar lines beat into bands that read as boards:
    # from 12 to 28 m the pattern fades into its mean colour
    lp = N('ShaderNodeLightPath'); fd = N('ShaderNodeMapRange'); fd.inputs['From Min'].default_value = 12.0; fd.inputs['From Max'].default_value = 28.0; L(lp.outputs['Ray Length'], fd.inputs['Value'])
    far = N('ShaderNodeMix'); far.data_type = 'RGBA'; L(fd.outputs[0], far.inputs['Factor']); L(br.outputs['Color'], far.inputs['A'])
    far.inputs['B'].default_value = (*[0.46 * c1[i] + 0.46 * c2[i] + 0.08 * mortar[i] for i in range(3)], 1)
    L(far.outputs['Result'], mx.inputs['A']); L(mu.outputs[0], mx.inputs['B']); L(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.82
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.003; bp.invert = True
    L(br.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def _tiles(name, col, row=0.33, wid=0.22):
    """roof tiles or slates: courses along the slope"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    cb = N('ShaderNodeCombineXYZ'); L(sp.outputs['X'], cb.inputs['X']); L(sp.outputs['Z'], cb.inputs['Y'])
    br = N('ShaderNodeTexBrick'); br.offset = 0.5; br.inputs['Color1'].default_value = (*col, 1); br.inputs['Color2'].default_value = (col[0] * 0.75, col[1] * 0.72, col[2] * 0.7, 1)
    br.inputs['Mortar'].default_value = (col[0] * 0.25, col[1] * 0.25, col[2] * 0.25, 1); br.inputs['Mortar Size'].default_value = 0.012; br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = wid; br.inputs['Row Height'].default_value = row * 0.77; L(cb.outputs[0], br.inputs['Vector'])
    L(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.55
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.01; bp.invert = True
    L(br.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def _leafy(name, c0, c1, scale=14.0, bump=0.8, rough=0.75):
    """leaves, hedge, grass: two greens mixed by noise with a strong fine bump"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    ge = N('ShaderNodeNewGeometry'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6.0; nz.inputs['Roughness'].default_value = 0.7
    L(ge.outputs['Position'], nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.32; mr.inputs['From Max'].default_value = 0.68; L(nz.outputs[0], mr.inputs['Value'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(mr.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = (*c0, 1); mx.inputs['B'].default_value = (*c1, 1)
    L(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    try: b.inputs['Sheen Weight'].default_value = 0.3
    except Exception: pass
    if bump:
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.03
        L(nz.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def _studs(name, col, pitch=0.06):
    """tactile paving: a grid of low domes, as a bump (nothing to trip on, nothing that lifts a foot)"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.55
    ge = N('ShaderNodeNewGeometry'); mp = N('ShaderNodeVectorMath'); mp.operation = 'SCALE'; mp.inputs['Scale'].default_value = 1.0 / pitch; L(ge.outputs['Position'], mp.inputs[0])
    fr = N('ShaderNodeVectorMath'); fr.operation = 'FRACTION'; L(mp.outputs[0], fr.inputs[0])
    sb = N('ShaderNodeVectorMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = (0.5, 0.5, 0.5); L(fr.outputs[0], sb.inputs[0])
    fl = N('ShaderNodeVectorMath'); fl.operation = 'MULTIPLY'; fl.inputs[1].default_value = (1, 1, 0); L(sb.outputs[0], fl.inputs[0])
    ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(fl.outputs[0], ln.inputs[0])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.18; mr.inputs['From Max'].default_value = 0.34; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    try: mr.interpolation_type = 'SMOOTHSTEP'
    except Exception: pass
    L(ln.outputs['Value'], mr.inputs['Value'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.006
    L(mr.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    dk = N('ShaderNodeMix'); dk.data_type = 'RGBA'; L(mr.outputs[0], dk.inputs['Factor']); dk.inputs['A'].default_value = (col[0] * 0.8, col[1] * 0.8, col[2] * 0.8, 1); dk.inputs['B'].default_value = (*col, 1)
    L(dk.outputs['Result'], b.inputs['Base Color'])
    return m
def _iron(name, slots=0.0, rings=False):
    """cast iron for grates and covers: dark, a little rusty, with slots or rings as a pattern (no lettering)"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    b.inputs['Metallic'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.55
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30.0; nz.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(nz.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = (0.035, 0.034, 0.033, 1); mx.inputs['B'].default_value = (0.075, 0.058, 0.045, 1)
    L(mx.outputs['Result'], b.inputs['Base Color'])
    if slots or rings:
        wv = N('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = slots or 3.2; wv.inputs['Distortion'].default_value = 0.0
        if rings: wv.wave_type = 'RINGS'; wv.rings_direction = 'Z'
        else: wv.bands_direction = 'X'
        L(tc.outputs['Object'], wv.inputs['Vector'])
        cr = N('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.35; cr.inputs['From Max'].default_value = 0.6; L(wv.outputs['Fac'], cr.inputs['Value'])
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.012; L(cr.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
        d2 = N('ShaderNodeMix'); d2.data_type = 'RGBA'; d2.blend_type = 'MULTIPLY'; d2.inputs['Factor'].default_value = 1.0; L(mx.outputs['Result'], d2.inputs['A'])
        gr = N('ShaderNodeMapRange'); gr.inputs['To Min'].default_value = 0.25; L(cr.outputs[0], gr.inputs['Value']); L(gr.outputs[0], d2.inputs['B']); L(d2.outputs['Result'], b.inputs['Base Color'])
    return m
def _poster(name, es=1.6, seed=0.0):
    """the light box panel: soft abstract colour fields and one band, lit from behind; nothing to read"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed, seed * 0.7, seed * 1.3); L(tc.outputs['Object'], mp.inputs[0])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 0.0; L(mp.outputs[0], nz.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = 0.38; e[0].color = (*srgb('#e9e4d8'), 1); e[1].position = 0.44; e[1].color = (*srgb('#d9a441'), 1)
    for pos, col in ((0.52, '#d9a441'), (0.56, '#2f5d6b'), (0.66, '#2f5d6b'), (0.70, '#c7553a')):
        el = e.new(pos); el.color = (*srgb(col), 1)
    L(nz.outputs[0], cr.inputs[0])
    wv = N('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 0.55; wv.inputs['Distortion'].default_value = 1.5; wv.bands_direction = 'DIAGONAL'; L(mp.outputs[0], wv.inputs['Vector'])
    st = N('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.86; st.inputs['From Max'].default_value = 0.9; L(wv.outputs['Fac'], st.inputs['Value'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(st.outputs[0], mx.inputs['Factor']); L(cr.outputs[0], mx.inputs['A']); mx.inputs['B'].default_value = (*srgb('#1d2a33'), 1)
    b.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1); b.inputs['Roughness'].default_value = 0.2
    try: b.inputs['Coat Weight'].default_value = 1.0
    except Exception: pass
    L(mx.outputs['Result'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es; EM.append((m.name, 'Principled BSDF', 'Emission Strength', es, 0.45)); _nolamp(m)
    return m

def _dim(c, k): return (c[0] * k, c[1] * k, c[2] * k)
def _materials():
    X = {}
    X['steel'] = _pbr('sx_steel', srgb('#3a4248'), 0.42, 0.75, coat=0.2, mottle=0.12, mscale=9.0)             # shelter frame: dark painted steel
    X['galv'] = _pbr('sx_galv', srgb('#8b9296'), 0.45, 0.9, mottle=0.2, mscale=40.0)                           # galvanised: masts, hoops, bolts
    X['alu'] = _pbr('sx_alu', srgb('#a9afb3'), 0.35, 0.9, mottle=0.08)
    X['roofdark'] = _pbr('sx_shroof', srgb('#22282c'), 0.5, 0.4, mottle=0.15)
    X['liner'] = _pbr('sx_liner', srgb('#c9ccca'), 0.6)
    X['wood'] = _pbr('sx_wood', srgb('#8a5d36'), 0.55, coat=0.25, mottle=0.3, mscale=3.0, bump=0.15)
    X['joint'] = _pbr('sx_joint', (0.012, 0.012, 0.013), 0.9)
    X['shglass'] = _glass('sx_shglass', (0.9, 0.95, 0.96), band=(0.99, 1.03, 1.5, 1.56))
    X['boxglass'] = _glass('sx_boxglass', (0.97, 0.97, 0.97), r0=0.05)
    X['poster'] = _poster('sx_poster', 1.2, 0.0); X['poster2'] = _poster('sx_poster2', 1.1, 3.7)
    X['led'] = _emit('sx_led', (1.0, 0.9, 0.78), 3.0, day=0.15, lights=True)
    X['lens'] = _emit('sx_lens', (1.0, 0.78, 0.48), _K('sx_lens', 3.0), day=0.0)
    X['bin'] = _pbr('sx_bin', srgb('#2c3a34'), 0.45, 0.3, coat=0.3, mottle=0.15, low=0.3)
    X['black'] = _pbr('sx_black', (0.01, 0.01, 0.011), 0.6)
    X['rubber'] = _pbr('sx_rubber', (0.012, 0.012, 0.012), 0.85)
    X['granite'] = _pbr('sx_granite', srgb('#7c7a75'), 0.5, mottle=0.25, mscale=60.0, bump=0.25, low=0.0)
    X['tactile'] = _studs('sx_tactile', srgb('#77756f'))
    X['gutter'] = _pbr('sx_gutter', (0.022, 0.024, 0.028), 0.22, mottle=0.5, mscale=2.5)
    X['grate'] = _iron('sx_grate', slots=22.0); X['cover'] = _iron('sx_cover', slots=5.0, rings=True); X['iron'] = _iron('sx_iron')
    X['mast'] = _pbr('sx_mast', srgb('#4b5458'), 0.45, 0.8, mottle=0.15, mscale=20.0, low=0.4)
    X['cabinet'] = _pbr('sx_cabinet', srgb('#7c8780'), 0.55, 0.2, mottle=0.2, low=0.5)
    X['bark'] = _pbr('sx_bark', srgb('#3b3128'), 0.9, mottle=0.4, mscale=25.0, bump=0.6)
    X['leaf'] = _leafy('sx_leaf', srgb('#2f4a22'), srgb('#5d7a35'), 5.0, 0.0, 0.6)
    X['leafcore'] = _pbr('sx_leafcore', srgb('#16200f'), 0.9)
    X['hedge'] = _leafy('sx_hedge', srgb('#16260f'), srgb('#2c4420'), 26.0, 1.0, 0.8)
    X['grass'] = _leafy('sx_grass', srgb('#2e4a22'), srgb('#4c6a30'), 3.0, 0.4, 0.9)
    X['soil'] = _pbr('sx_soil', srgb('#2a221b'), 0.95, bump=0.5)
    # bicycles and cars
    X['bike1'] = _pbr('sx_bike1', srgb('#1d1f22'), 0.35, 0.5, coat=0.6); X['bike2'] = _pbr('sx_bike2', srgb('#7a2f2a'), 0.35, 0.5, coat=0.6)
    X['chrome'] = _pbr('sx_chrome', (0.75, 0.76, 0.78), 0.2, 1.0)
    X['car'] = [_pbr('sx_car%d' % i, srgb(c), 0.28, 0.4, coat=1.0, low=0.25) for i, c in enumerate(('#2b3440', '#8e9498', '#5a2325', '#d9dbdc'))]
    X['carglass'] = _pbr('sx_carglass', (0.012, 0.016, 0.02), 0.04, coat=1.0)
    X['tail'] = _pbr('sx_cartail', (0.25, 0.01, 0.01), 0.25, coat=1.0); X['headl'] = _pbr('sx_carhead', (0.7, 0.72, 0.74), 0.15, 0.6, coat=1.0)
    X['plate'] = _pbr('sx_carplate', (0.75, 0.75, 0.72), 0.5)
    # fronts
    X['walls'] = dict(
        brick_red=_brick('sx_brick_red', srgb('#7b3b2c'), srgb('#64302a'), srgb('#6f5348')),
        brick_yel=_brick('sx_brick_yel', srgb('#b08d5c'), srgb('#a17f50'), srgb('#9f8358')),
        brick_dark=_brick('sx_brick_dark', srgb('#4a3530'), srgb('#3d2b27'), srgb('#4f4540')),
        r_ochre=_pbr('sx_r_ochre', _dim(srgb('#b8935a'), 0.72), 0.85, mottle=0.14, mscale=1.6, bump=0.3, low=0.35),
        r_white=_pbr('sx_r_white', _dim(srgb('#cfcabd'), 0.72), 0.85, mottle=0.12, mscale=1.6, bump=0.3, low=0.4),
        r_red=_pbr('sx_r_red', _dim(srgb('#8a5247'), 0.72), 0.85, mottle=0.14, mscale=1.6, bump=0.3, low=0.35),
        r_grey=_pbr('sx_r_grey', _dim(srgb('#8e969a'), 0.72), 0.85, mottle=0.12, mscale=1.6, bump=0.3, low=0.4),
        r_green=_pbr('sx_r_green', _dim(srgb('#7d8f7a'), 0.72), 0.85, mottle=0.12, mscale=1.6, bump=0.3, low=0.4))
    X['plinth'] = _pbr('sx_plinth', srgb('#4b4a48'), 0.6, mottle=0.3, mscale=30.0, bump=0.3, low=0.4)
    X['trim'] = _pbr('sx_trim', srgb('#a39e91'), 0.75, mottle=0.1, bump=0.15)
    X['trimd'] = _pbr('sx_trimd', srgb('#6a655c'), 0.75, mottle=0.1, bump=0.15)
    X['frames'] = dict(white=_pbr('sx_fr_white', srgb('#d8d6cf'), 0.5), green=_pbr('sx_fr_green', srgb('#1f3a2c'), 0.45, coat=0.3),
                       dark=_pbr('sx_fr_dark', srgb('#22262a'), 0.45, coat=0.3), red=_pbr('sx_fr_red', srgb('#5a1f1c'), 0.45, coat=0.3))
    X['zinc'] = _pbr('sx_zinc', srgb('#6f777c'), 0.4, 0.85, mottle=0.2, mscale=12.0)
    X['roofs'] = dict(tile=_tiles('sx_tile', srgb('#8a4130')), slate=_tiles('sx_slate', srgb('#2e3236'), 0.25, 0.3), tiled=_tiles('sx_tiled', srgb('#4f2b24')))
    X['winglass'] = _glass('sx_winglass', (0.72, 0.76, 0.78), rough=0.02, r0=0.08, refl=0.55)
    X['shopglass'] = _glass('sx_shopglass', (0.8, 0.83, 0.84), rough=0.015, r0=0.1)
    k = _K('sx_win', 1.0)
    X['rooms'] = dict(
        warm=(_emit('sx_room_warm', (1.0, 0.72, 0.42), 1.9 * k), _emit('sx_room_warm_s', (1.0, 0.66, 0.36), 0.9 * k)),
        soft=(_emit('sx_room_soft', (1.0, 0.8, 0.55), 1.1 * k), _emit('sx_room_soft_s', (1.0, 0.74, 0.48), 0.55 * k)),
        lamp=(_emit('sx_room_lamp', (1.0, 0.62, 0.3), 0.45 * k), _emit('sx_room_lamp_s', (1.0, 0.58, 0.28), 0.2 * k)),
        cool=(_emit('sx_room_cool', (0.55, 0.7, 1.0), 0.4 * k), _emit('sx_room_cool_s', (0.5, 0.64, 1.0), 0.18 * k)),
        stair=(_emit('sx_room_stair', (0.95, 0.9, 0.78), 0.9 * k), _emit('sx_room_stair_s', (0.95, 0.9, 0.78), 0.5 * k)))
    X['roomdark'] = _pbr('sx_room_dark', (0.012, 0.013, 0.016), 0.8)
    X['curtain'] = _pbr('sx_curtain', srgb('#a39c8d'), 0.9); X['curtain2'] = _pbr('sx_curtain2', srgb('#6f5a48'), 0.9); X['blind'] = _pbr('sx_blind', srgb('#b5b1a6'), 0.7)
    X['shopdim'] = (_emit('sx_shop_dim', (1.0, 0.8, 0.58), 0.5 * k), _emit('sx_shop_dim_s', (1.0, 0.8, 0.58), 0.2 * k))
    X['shoplit'] = (_emit('sx_shop_lit', (1.0, 0.8, 0.56), 1.7 * k), _emit('sx_shop_lit_s', (1.0, 0.8, 0.56), 0.85 * k))
    X['shelf'] = _pbr('sx_shelf', (0.03, 0.028, 0.026), 0.7)
    X['signs'] = [_pbr('sx_sign%d' % i, srgb(c), 0.5, coat=0.3) for i, c in enumerate(('#1f2d3a', '#3a3f2b', '#5b2a26', '#2a2a2c', '#c9c4b6'))]
    X['signlit'] = [_pbr('sx_signlit%d' % i, srgb(c), 0.4, emit=srgb(c), es=1.7, day=0.2) for i, c in enumerate(('#e8d9b0', '#d98c4a', '#8fb7c9'))]
    X['door'] = [_pbr('sx_door%d' % i, srgb(c), 0.4, coat=0.4, mottle=0.1) for i, c in enumerate(('#1f3a2c', '#3b2a20', '#22303c', '#5a1f1c'))]
    X['doorlamp'] = _emit('sx_doorlamp', (1.0, 0.8, 0.55), 2.0, day=0.0)
    return X
def _K(key, default):
    import kit
    return float(kit.K.get(key, default))

# ---------------------------------------------------------------- day / night
def sync(sc=None, *args):
    """lit rooms, signs and lamp lenses follow the shot's world (the same rule look.py uses); changes only on a switch.
    With sx_matte=1 it also keeps the fronts' own light (street lamps, sun / moon, sky) in step with the shot's lights."""
    try:
        import look
        sc = sc or bpy.context.scene; mode = look._classify(sc)
    except Exception: return
    c = bpy.data.collections.get('sx_sunpass')
    if c is not None and not _ST.get('suns'):
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.type == 'SUN':
                try: o.light_linking.blocker_collection = c; _ST['suns'] = _ST.get('suns', 0) + 1; _ST['sun'] = o.name
                except Exception as e: LOG['sunpass_err'] = str(e)
    if mode != _ST['mode']:
        _ST['mode'] = mode
        for mn, nn, inp, es, day in EM:
            m = bpy.data.materials.get(mn)
            if m is None or m.node_tree is None or nn not in m.node_tree.nodes: continue
            m.node_tree.nodes[nn].inputs[inp].default_value = es * (day if mode == 'day' else 1.0)
    g = bpy.data.node_groups.get('sx_frontlight')
    if g is not None:
        try: look.sync(sc)        # look.py's handler comes after this one: its day sun must be in place before the fronts' light is read
        except Exception: pass
        _frontlight_values(sc, mode, g)

# ---------------------------------------------------------------- the fronts as a self-lit backdrop (sx_matte=1)
# A front that takes real light costs a full light path per pixel where the city photo used to end the ray at once
# (measured: about twice the render time). As a backdrop, each front material shows its own procedural colour times
# the light it would get: the kit's two rows of street lamps (inverse square, by the surface normal), the sun / moon and
# the sky, with a little shade in window reveals. No shadows fall on the fronts and they bounce nothing; the pavement,
# the stop, the cars and the people keep real light. sx_matte=0 brings the really lit fronts back for a hero shot.
def _frontlight():
    g = bpy.data.node_groups.get('sx_frontlight')
    if g is not None: bpy.data.node_groups.remove(g)
    g = bpy.data.node_groups.new('sx_frontlight', 'ShaderNodeTree')
    g.interface.new_socket(name='Light', in_out='OUTPUT', socket_type='NodeSocketColor')
    N = g.nodes.new; L = g.links.new
    def M(op, a, b=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def rgb(name):
        n = N('ShaderNodeRGB'); n.name = name; n.outputs[0].default_value = (0, 0, 0, 1); return n.outputs[0]
    def scale(col, fac):
        n = N('ShaderNodeVectorMath'); n.operation = 'SCALE'; L(col, n.inputs[0]); L(fac, n.inputs['Scale']); return n.outputs[0]
    def add(a, b):
        n = N('ShaderNodeVectorMath'); n.operation = 'ADD'; L(a, n.inputs[0]); L(b, n.inputs[1]); return n.outputs[0]
    ge = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sp.inputs[0])
    sn = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], sn.inputs[0])
    # sky: more on faces that look up, a little on faces that look down
    total = scale(rgb('sx_amb'), M('ADD', M('MULTIPLY', sn.outputs['Z'], 0.42), 0.57))
    # sun / moon: no shadow (the kit's sun passes the fronts anyway)
    sd = N('ShaderNodeCombineXYZ'); sd.name = 'sx_sund'; sd.inputs['Z'].default_value = 1.0
    dt = N('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L(ge.outputs['Normal'], dt.inputs[0]); L(sd.outputs[0], dt.inputs[1])
    total = add(total, scale(rgb('sx_sun'), M('MAXIMUM', dt.outputs['Value'], 0.0)))
    # street lamps: per row the nearest lamp and its two neighbours
    lamps = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.split('.')[0] == 'lpl']
    _ST['lamp'] = lamps[0].name if lamps else None
    acc = None
    for near in (True, False):
        row = sorted([o.location.copy() for o in lamps if (o.location.y < 0) == near], key=lambda v: v.x)
        if len(row) < 2: continue
        x0, step, ly, lz = row[0].x, row[1].x - row[0].x, row[0].y, row[0].z
        u = M('SUBTRACT', sp.outputs['X'], x0); dxn = M('SUBTRACT', u, M('MULTIPLY', M('ROUND', M('DIVIDE', u, step)), step))
        dy = M('SUBTRACT', ly, sp.outputs['Y']); dz = M('SUBTRACT', lz, sp.outputs['Z']); rsum = None
        for k in (-step, 0.0, step):
            lv = N('ShaderNodeCombineXYZ'); L(M('SUBTRACT', k, dxn), lv.inputs['X']); L(dy, lv.inputs['Y']); L(dz, lv.inputs['Z'])
            d2 = N('ShaderNodeVectorMath'); d2.operation = 'DOT_PRODUCT'; L(lv.outputs[0], d2.inputs[0]); L(lv.outputs[0], d2.inputs[1])
            nl = N('ShaderNodeVectorMath'); nl.operation = 'DOT_PRODUCT'; L(ge.outputs['Normal'], nl.inputs[0]); L(lv.outputs[0], nl.inputs[1])
            t = M('DIVIDE', M('MAXIMUM', nl.outputs['Value'], 0.0), M('POWER', M('MAXIMUM', d2.outputs['Value'], 0.5), 1.5))
            rsum = t if rsum is None else M('ADD', rsum, t)
        rsum = M('MULTIPLY', rsum, M('MULTIPLY', M('GREATER_THAN', sp.outputs['X'], row[0].x - step / 2), M('LESS_THAN', sp.outputs['X'], row[-1].x + step / 2)))
        acc = rsum if acc is None else M('ADD', acc, rsum)
    if acc is not None: total = add(total, scale(rgb('sx_lamp'), acc))
    else: rgb('sx_lamp')
    out = N('NodeGroupOutput'); L(total, out.inputs[0])
    return g
def _frontlight_values(sc, mode, g):
    """the four values of the fronts' own light, read from the shot: lamp and sun / moon energy and colour, sun direction, sky"""
    import look
    k = look.K(); la = bpy.data.objects.get(_ST.get('lamp') or ''); su = bpy.data.objects.get(_ST.get('sun') or '')
    if su is None:                                            # the kit makes its sun / moon after the street
        su = next((o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'), None); _ST['sun'] = su.name if su else None
    lamp = [la.data.energy * c / (4 * math.pi ** 2) for c in la.data.color] if la is not None and not la.hide_render else [0, 0, 0]
    sun = [0, 0, 0]; sd = (0, 0, 1)
    if su is not None and not su.hide_render:
        f = 1.0 if mode == 'day' else _K('sx_moon', 0.55)       # the moon on a whole row of fronts reads flat: tone it down
        sun = [su.data.energy * c * f / math.pi for c in su.data.color]; sd = tuple(su.matrix_world.to_3x3() @ Vector((0, 0, 1)))
    bg = sc.world.node_tree.nodes.get('Background') if sc.world and sc.world.node_tree else None
    photo = sc.world is not None and sc.world.node_tree is not None and sc.world.node_tree.nodes.get('pro_env') is not None and sc.world.node_tree.nodes['pro_env'].image is not None and mode in ('day', 'night')
    if photo: amb = [v * k['dhdri'] / 0.9 for v in AMB_DAY] if mode == 'day' else [v * k['hdri'] / 0.35 for v in AMB_NIGHT]
    elif bg is not None: amb = [bg.inputs[0].default_value[i] * bg.inputs[1].default_value for i in range(3)]
    else: amb = [0, 0, 0]
    amb = [v * _K('sx_amb', 1.0) for v in amb]
    vals = tuple(round(v, 5) for v in (*lamp, *sun, *sd, *amb))
    if vals == _ST.get('lv'): return
    _ST['lv'] = vals
    g.nodes['sx_lamp'].outputs[0].default_value = (*lamp, 1); g.nodes['sx_sun'].outputs[0].default_value = (*sun, 1)
    g.nodes['sx_amb'].outputs[0].default_value = (*amb, 1)
    for i, a in enumerate('XYZ'): g.nodes['sx_sund'].inputs[a].default_value = sd[i]
AMB_NIGHT = (0.022, 0.027, 0.04)     # mean sky light of the night / day city photo at look.py's default strength
AMB_DAY = (0.5, 0.56, 0.68)
def _twin(m, g):
    """the self-lit twin of a front material: its colour (the same procedural nodes) x the fronts' light, as emission"""
    if m is None or m.node_tree is None: return m
    if m.name in MATTE: return MATTE[m.name]
    b = m.node_tree.nodes.get('Principled BSDF')
    if b is None: MATTE[m.name] = m; return m               # glass, lit rooms: as they are
    t = m.copy(); t.name = m.name + '_mt'; t['afk_pro'] = 1; nt = t.node_tree; N = nt.nodes.new; L = nt.links.new
    b = nt.nodes['Principled BSDF']; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    gn = N('ShaderNodeGroup'); gn.node_tree = g
    at = N('ShaderNodeAttribute'); at.attribute_name = 'sx_ao'
    li = N('ShaderNodeVectorMath'); li.operation = 'SCALE'; L(gn.outputs[0], li.inputs[0]); L(at.outputs['Fac'], li.inputs['Scale'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    bc = b.inputs['Base Color']
    if bc.is_linked: L(bc.links[0].from_socket, mx.inputs['A'])
    else: mx.inputs['A'].default_value = bc.default_value[:]
    L(li.outputs[0], mx.inputs['B'])
    em = N('ShaderNodeEmission'); L(mx.outputs['Result'], em.inputs['Color']); last = em.outputs[0]
    es = b.inputs['Emission Strength'].default_value
    if es > 0:                                              # a lit sign keeps its glow (and follows day / night)
        e2 = N('ShaderNodeEmission'); e2.name = 'sx_glow'; e2.inputs['Color'].default_value = b.inputs['Emission Color'].default_value[:]; e2.inputs['Strength'].default_value = es
        for mn, nn, inp, es0, day in list(EM):
            if mn == m.name: EM.append((t.name, 'sx_glow', 'Strength', es0, day))
        ad = N('ShaderNodeAddShader'); L(last, ad.inputs[0]); L(e2.outputs[0], ad.inputs[1]); last = ad.outputs[0]
    L(last, out.inputs['Surface']); nt.nodes.remove(b); _nolamp(t)
    MATTE[m.name] = t; return t
def _matte(o, g):
    """one front becomes a backdrop: twins in its material slots and a face value 'sx_ao' (shade in reveals and recesses)"""
    me = o.data; w = o.get('sx_w', 1e9); fl = o.get('sx_flank', 0); dp = o.get('sx_depth', 1e9); vals = []
    V = me.vertices
    for p in me.polygons:
        c = p.center; n = p.normal; ao = 1.0
        for axis in ('f',) + (('l',) if fl < 0 else ('r',) if fl > 0 else ()):      # the front, and a corner building's side
            if axis == 'f': d = c.y; nd = -n.y; ds = [V[i].co.y for i in p.vertices]; along = c.x; ln = w
            elif axis == 'l': d = c.x; nd = -n.x; ds = [V[i].co.x for i in p.vertices]; along = dp - c.y; ln = dp
            else: d = w - c.x; nd = n.x; ds = [w - V[i].co.x for i in p.vertices]; along = c.y; ln = dp
            if nd > 0.7 and d > 0.02 and max(ds) < 3.2: ao = min(ao, 1.0 - 0.45 * min(1.0, d / 0.75))             # set-back faces
            elif abs(nd) < 0.3 and min(ds) > -0.01 and max(ds) < 0.9 and 0.01 < along < ln - 0.01: ao = min(ao, 0.62)   # reveals
        vals.append(ao)
    a = me.attributes.new('sx_ao', 'FLOAT', 'FACE'); a.data.foreach_set('value', vals)
    for sl in o.material_slots: sl.material = _twin(sl.material, g)

# ---------------------------------------------------------------- the stop
GLB_SHELTER = dict(x0=-5.11, x1=-1.17, yb=-6.855, yf=-5.655, roof=(-5.39, -0.89, -7.005, -5.005, 2.44, 2.54), bench=(-3.44, 2.6, -6.69, -6.32, 0.6375),
                   led=(-2.6, -5.9, 2.4, 3.6), mid=True)
KIT_SHELTER = dict(x0=-4.9, x1=-1.5, yb=-6.75, yf=-5.5, roof=(-5.0, -1.4, -6.85, -5.15, 2.5, 2.6), bench=(-3.2, 2.2, -6.625, -6.175, 0.67),
                   led=(-3.2, -5.8, 2.42, 2.6), mid=False, box=False)
def _plate(mb, X, x, y, z, s=0.17, joint=True):
    """a bolted base plate with a joint line cut in the paving around it"""
    if joint: mb.box((x - s / 2 - 0.035, y - s / 2 - 0.035, z), (x + s / 2 + 0.035, y + s / 2 + 0.035, z + 0.0015), X['joint'])
    mb.box((x - s / 2, y - s / 2, z), (x + s / 2, y + s / 2, z + 0.012), X['galv'])
    for dx in (-1, 1):
        for dy in (-1, 1): mb.cyl((x + dx * (s / 2 - 0.028), y + dy * (s / 2 - 0.028), z + 0.012), (x + dx * (s / 2 - 0.028), y + dy * (s / 2 - 0.028), z + 0.026), 0.011, X['galv'], 6)
def _shelter(X, L, Z=0.15):
    mb = MB(); st = X['steel']; x0, x1, yb, yf = L['x0'], L['x1'], L['yb'], L['yf']; xm = (x0 + x1) / 2
    rx0, rx1, ry0, ry1, rz0, rz1 = L['roof']; ph = rz0 - 0.03 - Z
    posts = [(x0, yb), (x1, yb), (x0, yf), (x1, yf)] + ([(xm, yb)] if L['mid'] else [])
    for (x, y) in posts:
        mb.box((x - 0.035, y - 0.035, Z), (x + 0.035, y + 0.035, Z + ph), st); _plate(mb, X, x, y, Z)
    # rails and glass clamps on the back and the closed end
    for z in (0.12, ph - 0.02):
        mb.box((x0, yb - 0.02, Z + z - 0.02), (x1, yb + 0.02, Z + z + 0.02), st)
        mb.box((x0 - 0.02, yb, Z + z - 0.02), (x0 + 0.02, yf, Z + z + 0.02), st)
    gz0, gz1 = Z + 0.18, Z + 2.04
    spans = [(x0, xm), (xm, x1)] if L['mid'] else [(x0, x1)]
    for a, b in spans:
        mb.box((a + 0.06, yb - 0.006, gz0), (b - 0.06, yb + 0.006, gz1), X['shglass'])
        for xx in (a + 0.075, b - 0.075):
            for zz in (gz0 + 0.25, gz1 - 0.25): mb.box((xx - 0.035, yb - 0.02, zz - 0.03), (xx + 0.035, yb + 0.02, zz + 0.03), X['galv'])
    mb.box((x0 - 0.006, yb + 0.06, gz0), (x0 + 0.006, yf - 0.06, gz1), X['shglass'])
    for yy in (yb + 0.075, yf - 0.075):
        for zz in (gz0 + 0.25, gz1 - 0.25): mb.box((x0 - 0.02, yy - 0.035, zz - 0.03), (x0 + 0.02, yy + 0.035, zz + 0.03), X['galv'])
    # light box at the end nearest the bus door, only where the old stop already has its poster box (GLB stop): with the kit's own
    # stop it would be a new upright between the cameras and the people in the shelter
    if L.get('box', True):
        by0, by1, bz0, bz1 = yb + 0.095, yf - 0.055, Z + 0.16, Z + 1.94
        mb.rbox((x1 - 0.075, by0, bz0), (x1 + 0.075, by1, bz1), st, 0.012, 2)
        for sgn, pm in ((1, X['poster']), (-1, X['poster2'])):
            xx = x1 + sgn * 0.0765
            mb.face([(xx, by0 + 0.07, bz0 + 0.08), (xx, by1 - 0.07, bz0 + 0.08), (xx, by1 - 0.07, bz1 - 0.08), (xx, by0 + 0.07, bz1 - 0.08)], pm)
            xg = x1 + sgn * 0.081
            mb.face([(xg, by0 + 0.05, bz0 + 0.06), (xg, by1 - 0.05, bz0 + 0.06), (xg, by1 - 0.05, bz1 - 0.06), (xg, by0 + 0.05, bz1 - 0.06)], X['boxglass'])
        for yy in (by0 + 0.12, by1 - 0.12): mb.box((x1 - 0.03, yy - 0.03, Z), (x1 + 0.03, yy + 0.03, bz0 + 0.01), st)
    # roof: liner, slab, an aluminium edge profile all round, a gutter at the back with a downpipe
    mb.box((rx0 + 0.02, ry0 + 0.02, rz0 - 0.012), (rx1 - 0.02, ry1 - 0.02, rz0 + 0.005), X['liner'])
    mb.box((rx0 + 0.01, ry0 + 0.01, rz0 + 0.005), (rx1 - 0.01, ry1 - 0.01, rz1 - 0.012), X['roofdark'])
    for lo, hi in (((rx0, ry1 - 0.035, rz0 - 0.03), (rx1, ry1, rz1)), ((rx0, ry0, rz0 - 0.03), (rx1, ry0 + 0.035, rz1)),
                   ((rx0, ry0, rz0 - 0.03), (rx0 + 0.035, ry1, rz1)), ((rx1 - 0.035, ry0, rz0 - 0.03), (rx1, ry1, rz1))):
        mb.box(lo, hi, X['alu'])
    mb.box((rx0 + 0.05, ry0 - 0.075, rz0 - 0.05), (rx1 - 0.05, ry0, rz0 + 0.03), X['alu'])                     # gutter
    mb.box((rx0 + 0.07, ry0 - 0.06, rz0 - 0.035), (rx1 - 0.07, ry0 - 0.012, rz0 + 0.032), X['joint'])
    mb.tube([(x0 - 0.06, ry0 - 0.04, rz0 - 0.05), (x0 - 0.06, ry0 - 0.04, rz0 - 0.2), (x0 - 0.06, yb - 0.07, rz0 - 0.36), (x0 - 0.06, yb - 0.07, Z + 0.12), (x0 - 0.06, yb - 0.12, Z + 0.05)], 0.028, X['alu'], 8)
    for (x, y) in posts:                                                                                        # cantilever arms under the roof
        if abs(y - yb) < 1e-6: mb.box((x - 0.025, yb, rz0 - 0.03), (x + 0.025, ry1 - 0.08, rz0 - 0.012), st)
    mb.box((x0, yf - 0.02, rz0 - 0.03), (x1, yf + 0.02, rz0 - 0.012), st)
    # the lit strip sits just above the kit's shelter lamp (an area light that points down), so it is the visible source
    lx, ly, lz, ll = L['led']
    mb.box((lx - ll / 2, ly - 0.05, lz + 0.006), (lx + ll / 2, ly + 0.05, rz0 - 0.012), X['alu'])
    mb.face([(lx - ll / 2 + 0.03, ly - 0.035, lz + 0.0055), (lx + ll / 2 - 0.03, ly - 0.035, lz + 0.0055), (lx + ll / 2 - 0.03, ly + 0.035, lz + 0.0055), (lx - ll / 2 + 0.03, ly + 0.035, lz + 0.0055)], X['led'])
    # bench: timber slats on two steel legs, the top exactly where the kit's bench top is
    bx, bl, by0, by1, bt = L['bench']; n = 5; gap = 0.016; sw = ((by1 - by0) - (n - 1) * gap) / n
    for i in range(n):
        y = by0 + i * (sw + gap); mb.rbox((bx - bl / 2, y, bt - 0.034), (bx + bl / 2, y + sw, bt), X['wood'], 0.006, 1)
    for sx in (-1, 1):
        x = bx + sx * (bl / 2 - 0.3)
        mb.box((x - 0.025, by0 + 0.01, bt - 0.074), (x + 0.025, by1 - 0.01, bt - 0.034), st)
        y = by0 + 0.035                                                    # one leg at the back, as before: nothing new in front of a sitter's heels
        mb.box((x - 0.025, y - 0.025, Z), (x + 0.025, y + 0.025, bt - 0.074), st)
        mb.box((x - 0.06, y - 0.06, Z), (x + 0.06, y + 0.06, Z + 0.008), X['galv'])
        mb.loft([[(x - 0.02, y + 0.025, bt - 0.074), (x + 0.02, y + 0.025, bt - 0.074), (x + 0.02, y + 0.025, bt - 0.22), (x - 0.02, y + 0.025, bt - 0.22)],
                 [(x - 0.02, y + 0.17, bt - 0.074), (x + 0.02, y + 0.17, bt - 0.074), (x + 0.02, y + 0.17, bt - 0.085), (x - 0.02, y + 0.17, bt - 0.085)]], st)
    return mb.make('sx_shelter')
def _bin(X, x, y, Z=0.15):
    mb = MB(); b = X['bin']
    mb.box((x - 0.11, y - 0.11, Z), (x + 0.11, y + 0.11, Z + 0.0015), X['joint']); mb.cyl((x, y, Z), (x, y, Z + 0.012), 0.085, X['galv'], 12)
    mb.cyl((x, y, Z + 0.012), (x, y, Z + 0.2), 0.035, X['galv'], 10)
    mb.cyl((x, y, Z + 0.2), (x, y, Z + 0.84), 0.2, b, 24); mb.cyl((x, y, Z + 0.185), (x, y, Z + 0.215), 0.205, X['galv'], 24)
    mb.cyl((x, y, Z + 0.84), (x, y, Z + 0.96), 0.185, X['black'], 24)                                          # the opening
    mb.cyl((x, y, Z + 0.96), (x, y, Z + 1.0), 0.215, b, 24); mb.cyl((x, y, Z + 1.0), (x, y, Z + 1.06), 0.215, b, 24, r1=0.06)
    for a in range(4):
        ca, sa = math.cos(a * math.pi / 2 + 0.6), math.sin(a * math.pi / 2 + 0.6)
        mb.cyl((x + ca * 0.195, y + sa * 0.195, Z + 0.84), (x + ca * 0.195, y + sa * 0.195, Z + 0.96), 0.014, b, 6)
    return mb.make('sx_bin')
def _stop_ground(X, glb, Z=0.15):
    """tactile fields at the two doors, granite bus-kerb stones along the stop, a foot for the pole: all within 2 mm
    of the kit's surfaces, so nobody's feet change height"""
    mb = MB()
    for (a, b, d) in ((2.4, 3.3, 0.9), (-1.98, -1.08, 0.3)): mb.box((a, -3.74 - d, Z), (b, -3.74, Z + 0.0015), X['tactile'])
    for i in range(12):                                                    # kerb stones 1 m long, 4 mm joints
        a = -5.5 + i + 0.002; b = a + 0.996
        mb.box((a, -3.727, 0.0005), (b, -3.473, 0.1615), X['granite'])
    px, py = (4.86, -4.0) if glb else (4.6, -4.0)
    mb.box((px - 0.13, py - 0.13, Z), (px + 0.13, py + 0.13, Z + 0.0015), X['joint']); mb.cyl((px, py, Z), (px, py, Z + 0.035), 0.095 if glb else 0.11, X['galv'], 16)
    for a in range(4):
        ca, sa = math.cos(a * math.pi / 2 + 0.785), math.sin(a * math.pi / 2 + 0.785)
        mb.cyl((px + ca * 0.072, py + sa * 0.072, Z + 0.035), (px + ca * 0.072, py + sa * 0.072, Z + 0.047), 0.01, X['galv'], 6)
    return mb.make('sx_stop_ground')

# ---------------------------------------------------------------- street furniture
def _lamp_mesh(X):
    """mast at the origin, arm towards +y, luminaire over y = 1.2 with its lens just above the kit's point light (z = 5.25)"""
    mb = MB(); g = X['mast']
    mb.box((-0.2, -0.2, 0.15), (0.2, 0.2, 0.1515), X['joint']); mb.cyl((0, 0, 0.15), (0, 0, 0.17), 0.17, X['galv'], 16)
    for a in range(4):
        ca, sa = math.cos(a * math.pi / 2 + 0.785), math.sin(a * math.pi / 2 + 0.785); mb.cyl((ca * 0.13, sa * 0.13, 0.17), (ca * 0.13, sa * 0.13, 0.19), 0.014, X['galv'], 6)
    mb.cyl((0, 0, 0.17), (0, 0, 1.25), 0.095, g, 16); mb.cyl((0, 0, 1.25), (0, 0, 1.33), 0.095, g, 16, r1=0.07)
    mb.box((-0.045, -0.099, 0.45), (0.045, -0.09, 0.85), X['galv'])                                           # the service door
    mb.cyl((0, 0, 1.33), (0, 0, 5.1), 0.07, g, 16, r1=0.05)
    path = [(0, 0, 5.1)] + [(0, 0.32 * (1 - math.cos(t)), 5.1 + 0.32 * math.sin(t)) for t in (0.4, 0.8, 1.2, 1.5708)] + [(0, 0.95, 5.44)]
    mb.tube(path, 0.042, g, 10)
    # luminaire: a flat tapered head; the whole underside is the lens (it takes no light, so the lamp 6 cm under it cannot burn it out)
    y0, y1 = 0.85, 1.55
    top = [(-0.1, y0, 5.49), (0.1, y0, 5.49), (0.13, y1, 5.45), (-0.13, y1, 5.45)]; bot = [(-0.13, y0, 5.41), (0.13, y0, 5.41), (0.16, y1, 5.39), (-0.16, y1, 5.39)]
    mb.loft([bot, top], g, caps=False); mb.face(top, g); mb.face(list(reversed(bot)), X['lens'])
    return mb
def _hoop(mb, X, x, y0, y1, Z=0.15, h=0.8):
    r = 0.12; pts = [(x, y0, Z)] + [(x, y0 + r * (1 - math.cos(t)), Z + h - r + r * math.sin(t)) for t in (0, 0.52, 1.05, 1.5708)]
    pts += [(x, y1 - r * (1 - math.cos(t)), Z + h - r + r * math.sin(t)) for t in (1.5708, 1.05, 0.52, 0)] + [(x, y1, Z)]
    mb.tube(pts, 0.024, X['galv'], 8)
    for y in (y0, y1): mb.cyl((x, y, Z), (x, y, Z + 0.008), 0.06, X['galv'], 10)
def _bike(mb, X, x, y, face, paint, Z=0.15, lean=0.06, step=False):
    """a city bicycle standing along y (face = +1 / -1), leaning a little on its hoop"""
    R = 0.34; wb = 1.08
    def P(a, h, side=0.0): return (x + side + lean * h, y + face * a, Z + h)
    def wheel(a):
        mb.tube([P(a + R * math.cos(t * math.pi / 10), R + R * math.sin(t * math.pi / 10)) for t in range(20)], 0.02, X['rubber'], 6, closed=True)
        mb.tube([P(a + (R - 0.03) * math.cos(t * math.pi / 8), R + (R - 0.03) * math.sin(t * math.pi / 8)) for t in range(16)], 0.008, X['chrome'], 4, closed=True)
        mb.cyl(P(a, R, -0.05), P(a, R, 0.05), 0.02, X['chrome'], 8)
        for t in range(8):
            mb.tube([P(a, R), P(a + (R - 0.03) * math.cos(t * math.pi / 4 + 0.2), R + (R - 0.03) * math.sin(t * math.pi / 4 + 0.2))], 0.0025, X['chrome'], 3, caps=False)
        g = [P(a + (R + 0.035) * math.cos(t), R + (R + 0.035) * math.sin(t)) for t in [0.25 + i * 0.3 for i in range(9)]]
        mb.tube(g, 0.022, paint, 5)                                                                             # mudguard
    wheel(-wb / 2); wheel(wb / 2)
    bb = P(-0.1, 0.29); seat = P(-0.3, 0.86); head = P(0.36, 0.88); hb = P(0.3, 0.6 if step else 0.82)
    fr = [(P(-wb / 2, R), bb), (bb, seat), (P(-wb / 2, R), P(-0.27, 0.78)), (bb, P(0.33, 0.62 if not step else 0.56)), (P(-0.27, 0.74 if not step else 0.5), hb), (P(wb / 2, R), P(0.4, 0.72)), (P(0.4, 0.72), P(0.33, 1.04))]
    for a, b in fr: mb.tube([a, b], 0.016, paint, 6)
    mb.rbox((seat[0] - 0.07, min(seat[1] - face * 0.14, seat[1] + face * 0.1), seat[2] + 0.02), (seat[0] + 0.07, max(seat[1] - face * 0.14, seat[1] + face * 0.1), seat[2] + 0.07), X['black'], 0.02, 2)
    hx = P(0.33, 1.04); mb.tube([(hx[0] - 0.27, hx[1] - face * 0.1, hx[2] + 0.02), (hx[0] - 0.14, hx[1], hx[2]), (hx[0] + 0.14, hx[1], hx[2]), (hx[0] + 0.27, hx[1] - face * 0.1, hx[2] + 0.02)], 0.012, X['chrome'], 6)
    mb.cyl(P(-0.1, 0.29, -0.06), P(-0.1, 0.29, -0.05), 0.09, X['chrome'], 12)                                    # chain ring
    rk = P(-wb / 2 - 0.02, 2 * R + 0.07); mb.box((rk[0] - 0.07, min(rk[1] - 0.2, rk[1] + 0.2), rk[2]), (rk[0] + 0.07, max(rk[1] - 0.2, rk[1] + 0.2), rk[2] + 0.012), X['black'])
def _tree_meshes(X, seed=3):
    """(trunk, crown) meshes in the kit's own tree spaces: trunk origin 1.1 m over the ground, crown origin 2.05 m higher"""
    rng = random.Random(seed); tb = MB(); cb = MB()
    tb.cyl((0, 0, -1.1), (0, 0, 1.5), 0.15, X['bark'], 10, r1=0.1); tb.cyl((0, 0, -1.1), (0, 0, -0.9), 0.21, X['bark'], 10, r1=0.15)
    lobes = []
    for i in range(11):
        a = rng.uniform(0, 6.283); rr = rng.uniform(0.25, 0.95); c = Vector((rr * math.cos(a), rr * math.sin(a), rng.uniform(-0.55, 0.7))); lobes.append((c, rng.uniform(0.5, 0.75)))
    for i, (c, r) in enumerate(lobes[:6]):
        p0 = Vector((0, 0, 1.1 + 0.1 * i)); p1 = Vector((c.x * 0.85, c.y * 0.85, 2.05 + c.z * 0.8)); mid = (p0 + p1) / 2 + Vector((0, 0, 0.15))
        tb.tube([p0, mid, p1], 0.035, X['bark'], 5)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.95)
    for f in bm.faces: cb.face([(v.co.x, v.co.y, v.co.z * 0.75 + 0.05) for v in f.verts], X['leafcore'], True)
    bm.free()
    for (c, r) in lobes:
        for j in range(150):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized(); p = c + d * r * rng.uniform(0.55, 1.0)
            if p.length > 1.5: p *= 1.5 / p.length
            nrm = (d + Vector((rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7)))).normalized()
            a = nrm.orthogonal().normalized(); a.rotate(Quaternion(nrm, rng.uniform(0, 6.283))); b = nrm.cross(a)
            l = rng.uniform(0.13, 0.2); w = l * 0.5
            cb.face((p - a * l, p - b * w, p + a * l, p + b * w), X['leaf'])
    return tb.mesh('sx_tree_trunk'), cb.mesh('sx_tree_crown')
def _car_mesh(X, paint, estate=False):
    """a parked car, nose towards +x, wheels on z = 0: a body lofted from its side profile, glass house, wheels"""
    mb = MB()
    body = [(-2.08, 0.3), (-2.11, 0.55), (-2.07, 0.8), (-1.96, 0.9), (1.02, 0.9), (1.5, 0.84), (1.86, 0.76), (2.06, 0.64), (2.1, 0.45), (2.04, 0.28), (1.72, 0.22), (1.72, 0.3), (1.58, 0.58), (1.28, 0.66), (0.98, 0.58), (0.84, 0.3), (0.84, 0.22),
            (-0.84, 0.22), (-0.84, 0.3), (-0.98, 0.58), (-1.28, 0.66), (-1.58, 0.58), (-1.72, 0.3), (-1.72, 0.22)]
    def ring(y, k): return [(x * (1 - 0.012 * k), y, 0.6 + (z - 0.6) * (1 - 0.07 * k)) for x, z in body]
    mb.loft([ring(-0.89, 1), ring(-0.85, 0), ring(0.85, 0), ring(0.89, 1)], paint, smooth=False)
    gh = [(-1.94, 0.9), (-1.78, 1.34), (-1.3, 1.45), (0.05, 1.46), (0.42, 1.4), (1.04, 0.9)] if estate else [(-1.9, 0.9), (-1.5, 1.33), (-1.05, 1.45), (0.05, 1.46), (0.42, 1.4), (1.04, 0.9)]
    def gring(y, k): return [(x, y, 0.9 + (z - 0.9) * k) for x, z in gh]
    mb.loft([gring(-0.84, 0.02), gring(-0.7, 1.0), gring(0.7, 1.0), gring(0.84, 0.02)], X['carglass'], smooth=False)
    top = gh[1:5]
    mb.loft([[(x, -0.68, z + 0.012) for x, z in top] + [(x, -0.68, z - 0.02) for x, z in reversed(top)], [(x, 0.68, z + 0.012) for x, z in top] + [(x, 0.68, z - 0.02) for x, z in reversed(top)]], paint)
    for xa, za, xb, zb in ((gh[0][0], 0.9, gh[1][0], gh[1][1]), (gh[5][0], 0.9, gh[4][0], gh[4][1]), (-0.35, 0.9, -0.35, 1.455)):   # pillars
        for sy in (-1, 1):
            y0 = sy * 0.845; y1 = sy * 0.705
            mb.loft([[(xa - 0.05, y0, za), (xa + 0.05, y0, za), (xb + 0.05, y1, zb), (xb - 0.05, y1, zb)], [(xa - 0.05, y0 - sy * 0.03, za), (xa + 0.05, y0 - sy * 0.03, za), (xb + 0.05, y1 - sy * 0.03, zb), (xb - 0.05, y1 - sy * 0.03, zb)]], paint)
    for wx in (-1.28, 1.28):
        for sy in (-1, 1):
            mb.cyl((wx, sy * 0.68, 0.31), (wx, sy * 0.88, 0.31), 0.31, X['rubber'], 20); mb.cyl((wx, sy * 0.86, 0.31), (wx, sy * 0.885, 0.31), 0.2, X['chrome'], 14)
            mb.cyl((wx, sy * 0.5, 0.36), (wx, sy * 0.84, 0.36), 0.36, X['black'], 16)
    for sy in (-1, 1):
        mb.box((2.02, sy * 0.52, 0.6), (2.09, sy * 0.82, 0.72), X['headl']); mb.box((-2.1, sy * 0.52, 0.66), (-2.04, sy * 0.84, 0.8), X['tail'])
        mb.rbox((0.86, sy * 0.9, 0.92), (1.0, sy * 1.02, 1.02), paint, 0.02, 1)
    mb.box((2.09, -0.26, 0.38), (2.115, 0.26, 0.49), X['plate']); mb.box((-2.125, -0.26, 0.5), (-2.1, 0.26, 0.61), X['plate'])
    mb.box((1.9, -0.8, 0.3), (2.12, 0.8, 0.36), X['black']); mb.box((-2.13, -0.8, 0.3), (-1.9, 0.8, 0.36), X['black'])
    return mb.mesh('sx_car')

# ---------------------------------------------------------------- fronts
STYLES = [dict(wall='brick_red', frame='white', roof='tile', trim='trim'), dict(wall='r_ochre', frame='white', roof='tile', trim='trim'),
          dict(wall='brick_yel', frame='green', roof='slate', trim='trim'), dict(wall='r_white', frame='dark', roof='tiled', trim='trimd'),
          dict(wall='r_red', frame='white', roof='slate', trim='trim'), dict(wall='brick_dark', frame='white', roof='slate', trim='trim'),
          dict(wall='r_grey', frame='white', roof='tile', trim='trim'), dict(wall='r_green', frame='white', roof='tiled', trim='trim'),
          dict(wall='brick_red', frame='green', roof='slate', trim='trimd'), dict(wall='brick_yel', frame='red', roof='tile', trim='trim')]
def _front(X, rng, name, w, floors, style, ground, loc, rz, depth=10.0, flank=0, lit=0.5):
    """one building in its own space: the front is the plane y = 0 and looks towards -y, x runs along the street,
    the body goes back to y = depth. flank: -1 / +1 = windows also on the x = 0 / x = w end (a street corner)"""
    mb = MB(); wall = X['walls'][style['wall']]; trim = X[style['trim']]; fr = X['frames'][style['frame']]; roof = X['roofs'][style['roof']]
    bw = rng.choice((2.3, 2.5, 2.7)); nb = max(2, int(round(w / bw))); bw = w / nb
    gh = rng.choice((3.5, 3.8)) if ground == 'shop' else rng.choice((3.1, 3.4)); fh = rng.choice((2.9, 3.05, 3.2))
    ww = rng.choice((1.05, 1.2, 1.3)); wh = rng.choice((1.5, 1.65, 1.75)); cross = rng.random() < 0.6; surround = style['wall'].startswith('r_') and rng.random() < 0.7
    H = gh + floors * fh + 0.35; DP = 0.75
    def F(u, d, z, fl=0):                    # facade coordinates -> building space; fl: 0 front, -1 / +1 the two ends
        if fl == 0: return (u, -d, z)
        if fl < 0: return (-d, depth - u, z)
        return (w + d, u, z)
    def bx(u0, u1, d0, d1, z0, z1, m, fl=0): mb.box(F(u0, d0, z0, fl), F(u1, d1, z1, fl), m)
    def quad(u0, u1, d, z0, z1, m, fl=0): mb.face([F(u0, d, z0, fl), F(u1, d, z0, fl), F(u1, d, z1, fl), F(u0, d, z1, fl)], m)
    def room(u0, u1, z0, z1, back, mats, fl=0):
        if mats is None: quad(u0, u1, -0.4, z0, z1, X['roomdark'], fl); return
        a, s = mats
        quad(u0, u1, -back, z0, z1, a, fl)
        mb.face([F(u0, -0.18, z0, fl), F(u0, -back, z0, fl), F(u0, -back, z1, fl), F(u0, -0.18, z1, fl)], s)
        mb.face([F(u1, -0.18, z0, fl), F(u1, -back, z0, fl), F(u1, -back, z1, fl), F(u1, -0.18, z1, fl)], s)
        mb.face([F(u0, -0.18, z1, fl), F(u1, -0.18, z1, fl), F(u1, -back, z1, fl), F(u0, -back, z1, fl)], a)
        mb.face([F(u0, -0.18, z0, fl), F(u1, -0.18, z0, fl), F(u1, -back, z0, fl), F(u0, -back, z0, fl)], s)
    def window(uc, sill, ww_, wh_, fl=0, d0=0.0, state=None, sillm=None, plain=False):
        u0, u1, head = uc - ww_ / 2, uc + ww_ / 2, sill + wh_; f = 0.055
        for a, b, c, d in ((u0, u1, sill, sill + f), (u0, u1, head - f, head), (u0, u0 + f, sill, head), (u1 - f, u1, sill, head)): bx(a, b, d0 - 0.2, d0 - 0.13, c, d, fr, fl)
        if not plain:
            bx(uc - 0.025, uc + 0.025, d0 - 0.2, d0 - 0.13, sill, head, fr, fl)
            if cross: bx(u0, u1, d0 - 0.2, d0 - 0.13, sill + wh_ * 0.66, sill + wh_ * 0.66 + 0.045, fr, fl)
        quad(u0 + 0.01, u1 - 0.01, d0 - 0.165, sill + 0.01, head - 0.01, X['winglass'], fl)
        bx(u0 - 0.05, u1 + 0.05, d0 - 0.13, d0 + 0.06, sill - 0.06, sill, sillm or trim, fl)
        if surround and d0 == 0.0:
            for a, b, c, d in ((u0 - 0.11, u1 + 0.11, head, head + 0.13), (u0 - 0.11, u0, sill, head), (u1, u1 + 0.11, sill, head)): bx(a, b, 0.0, 0.03, c, d, trim, fl)
        elif d0 == 0.0 and not style['wall'].startswith('r_'): bx(u0 - 0.06, u1 + 0.06, 0.0, 0.012, head, head + 0.2, trim, fl)
        r = rng.random() if state is None else state
        kind = None if r > lit else rng.choice(('warm', 'warm', 'soft', 'soft', 'lamp', 'lamp', 'cool'))
        if d0 == 0.0: room(u0 + 0.004, u1 - 0.004, sill + 0.004, head - 0.004, DP - 0.02, X['rooms'][kind] if kind else None, fl)
        else: quad(u0, u1, d0 - 0.175, sill, head, X['rooms'][kind][0] if kind else X['roomdark'], fl)
        c = rng.random()
        if d0 == 0.0:
            cm = X['curtain'] if rng.random() < 0.7 else X['curtain2']
            if c < 0.4:
                cw = ww_ * rng.uniform(0.16, 0.3)
                bx(u0 + 0.06, u0 + 0.06 + cw, -0.27, -0.24, sill + 0.06, head - 0.06, cm, fl); bx(u1 - 0.06 - cw, u1 - 0.06, -0.27, -0.24, sill + 0.06, head - 0.06, cm, fl)
            elif c < 0.58: bx(u0 + 0.06, u1 - 0.06, -0.25, -0.23, head - wh_ * rng.uniform(0.25, 0.7), head - 0.06, X['blind'], fl)
            elif c < 0.68: bx(u0 + 0.06, u1 - 0.06, -0.27, -0.24, sill + 0.06, head - 0.06, cm, fl)
            if rng.random() < 0.18: bx(uc - 0.3 + rng.uniform(0, 0.3), uc - 0.3 + rng.uniform(0.35, 0.5), -0.12, -0.02, sill, sill + rng.uniform(0.12, 0.3), X['hedge'], fl)   # a plant on the sill
    # ---- upper floors: bands and piers with the windows between them
    def storeys(fl, length, nbays, z0, nfl, first=0):
        b_w = length / nbays
        for i in range(first, nfl):
            zf = z0 + i * fh; sill = zf + 0.88; head = sill + wh
            bx(0, length, -DP, 0, zf, sill, wall, fl); bx(0, length, -DP, 0, head, zf + fh, wall, fl)
            for b in range(nbays + 1):
                a = 0.0 if b == 0 else (b - 0.5) * b_w + ww / 2; c = length if b == nbays else (b + 0.5) * b_w - ww / 2
                bx(a, c, -DP, 0, sill, head, wall, fl)
            for b in range(nbays): window((b + 0.5) * b_w, sill, ww, wh, fl)
    storeys(0, w, nb, gh, floors)
    bx(0, w, -DP, 0, gh + floors * fh, H, wall)
    if flank:
        nf = max(2, int(depth / 2.8)); storeys(flank, depth, nf, gh, floors); bx(0, depth, -DP, 0, gh + floors * fh, H, wall, flank)
        gs = 0.95; gt = gh - 0.55; fb = depth / nf; fw = min(1.7, fb - 0.9)                                       # the corner's street floor: larger windows, mostly lit
        bx(0, depth, -DP, 0, 0, gs, wall, flank); bx(0, depth, -DP, 0, gt, gh, wall, flank); bx(0, depth, 0, 0.04, 0, 0.55, X['plinth'], flank)
        for b in range(nf + 1):
            a = 0.0 if b == 0 else (b - 0.5) * fb + fw / 2; c = depth if b == nf else (b + 0.5) * fb - fw / 2
            bx(a, c, -DP, 0, gs, gt, wall, flank)
        for b in range(nf): window((b + 0.5) * fb, gs, fw, gt - gs, flank, state=rng.random() * 0.75)
        bx(0, depth, 0, 0.09, H - 0.34, H - 0.2, trim, flank); bx(0, depth, 0, 0.17, H - 0.2, H - 0.06, trim, flank); bx(0, depth, 0, 0.24, H - 0.06, H, trim, flank); bx(0, depth, 0, 0.05, gh - 0.1, gh + 0.08, trim, flank)
    # the body behind the front and its ends
    x_lo = DP if flank < 0 else 0.0; x_hi = w - DP if flank > 0 else w
    mb.box((x_lo, DP, gh), (x_hi, depth, H), wall)
    # ---- cornice, string course, gutter, downpipe
    bx(-0.03, w + 0.03, 0, 0.09, H - 0.34, H - 0.2, trim); bx(-0.05, w + 0.05, 0, 0.17, H - 0.2, H - 0.06, trim); bx(-0.05, w + 0.05, 0, 0.24, H - 0.06, H, trim)
    bx(0, w, 0, 0.05, gh - 0.1, gh + 0.08, trim)
    mb.cyl(F(0.0, 0.3, H + 0.01), F(w, 0.3, H + 0.01), 0.075, X['zinc'], 8)
    dpx = 0.16 if rng.random() < 0.5 else w - 0.16
    mb.tube([F(dpx, 0.3, H - 0.05), F(dpx, 0.3, H - 0.3), F(dpx, 0.07, H - 0.55), F(dpx, 0.07, 0.25), F(dpx, 0.16, 0.12)], 0.05, X['zinc'], 8)
    # ---- roof: a steep front slope, a flat top, dormers, chimneys
    rh = rng.choice((2.6, 3.0, 3.4)); rd = rh / math.tan(math.radians(52))
    e0, e1 = -0.26, depth + 0.1
    prof = [(e0, H), (e0 + rd, H + rh), (e1 - rd, H + rh), (e1, H)]
    for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]): mb.face([(0, ya, za), (w, ya, za), (w, yb, zb), (0, yb, zb)], roof)
    for xx in (0, w): mb.face([(xx, y, z) for y, z in prof], wall)
    for b in range(nb):
        if (b + (nb % 2)) % 2 == 0 and nb >= 3:
            uc = (b + 0.5) * bw; dz0 = H + 0.5; dy = 0.2
            mb.box((uc - 0.62, dy, dz0), (uc + 0.62, dy + 1.9, dz0 + 1.5), X['zinc']); mb.box((uc - 0.72, dy - 0.1, dz0 + 1.5), (uc + 0.72, dy + 2.0, dz0 + 1.58), X['zinc'])
            window(uc, dz0 + 0.3, 0.86, 1.05, 0, d0=-0.02, sillm=X['zinc'], plain=True)
    for cx in ([0.9] + ([w - 0.9] if w > 9 else [])):
        if rng.random() < 0.8:
            mb.box((cx - 0.32, e0 + rd + 0.4, H + rh - 0.2), (cx + 0.32, e0 + rd + 0.95, H + rh + 1.15), wall); mb.box((cx - 0.36, e0 + rd + 0.36, H + rh + 1.15), (cx + 0.36, e0 + rd + 0.99, H + rh + 1.22), trim)
    # ---- street level
    if ground == 'shop':
        PD = 3.0; pw = 0.42
        shops = []; b = 0
        while b < nb:
            k = min(nb - b, rng.choice((2, 2, 3))); shops.append((b, b + k)); b += k
        mb.box((0, PD, 0), (w, depth, gh), wall)
        for (b0, b1) in shops:
            ua, ub = b0 * bw, b1 * bw; openlate = rng.random() < 0.45; sm = X['shoplit'] if openlate else X['shopdim']
            if lit <= 0.0: sm = X['shopdim']
            bx(ua, ua + pw / 2, -PD, 0, 0, gh, wall); bx(ub - pw / 2, ub, -PD, 0, 0, gh, wall)
            bx(ua, ua + pw / 2, 0, 0.035, 0, 0.5, X['plinth']); bx(ub - pw / 2, ub, 0, 0.035, 0, 0.5, X['plinth'])
            bx(ua + pw / 2, ub - pw / 2, -PD, 0, 2.95, gh, wall)                                                       # the wall over the shop window
            fm = rng.choice(X['signs'][:4]); sgn = rng.choice(X['signs']); frs = X['frames']['dark'] if rng.random() < 0.6 else fr
            bx(ua + pw / 2 - 0.02, ub - pw / 2 + 0.02, 0, 0.05, 2.95, gh - 0.14, fm)                                    # fascia
            # abstract sign: a disc and a few bars of different length (shapes, not letters)
            su = ua + pw / 2 + 0.35; sz = (2.95 + gh - 0.14) / 2; lm = rng.choice(X['signlit']) if rng.random() < 0.55 else sgn
            if sgn is fm: sgn = X['signs'][4]
            mb.cyl(F(su, 0.05, sz), F(su, 0.075, sz), 0.15, lm if lm is not fm else X['signs'][4], 14); su += 0.3
            while su < ub - pw / 2 - 0.9:
                l = rng.uniform(0.25, 0.9); hh = rng.choice((0.06, 0.1, 0.16))
                bx(su, su + l, 0.05, 0.07, sz - hh / 2, sz + hh / 2, lm if rng.random() < 0.5 else sgn); su += l + rng.uniform(0.08, 0.2)
                if rng.random() < 0.25: su += 0.5
            door_b = rng.randrange(b0, b1)
            room(ua + pw / 2 + 0.003, ub - pw / 2 - 0.003, 0.02, 2.947, PD - 0.02, sm)                                # 3 mm inside the walls: in one plane with them the two flicker
            for bb in range(b0, b1):
                u0 = max(bb * bw, ua + pw / 2); u1 = min((bb + 1) * bw, ub - pw / 2)
                if bb == door_b:                                                                                         # a recessed door
                    uc = (u0 + u1) / 2; dr = 0.85; dm = rng.choice(X['door'])
                    bx(u0, u1, -dr, 0, 2.5, 2.95, frs); bx(u0, u1, -dr - 0.02, -dr + 0.04, 0.0, 0.03, X['plinth'])
                    for a_, b_ in ((u0, uc - 0.52), (uc + 0.52, u1)):
                        if b_ - a_ > 0.08: bx(a_, b_, -dr - 0.03, -dr + 0.03, 0, 2.5, frs)
                    for a_ in (u0, u1):
                        g_ = a_ + (0.006 if a_ == u0 else -0.006)                                                        # off the wall's plane (see room above)
                        mb.face([F(g_, -dr, 0.5), F(g_, 0.0 - 0.06, 0.5), F(g_, -0.06, 2.5), F(g_, -dr, 2.5)], X['shopglass'])
                        bx(a_ - 0.03, a_ + 0.03, -dr, -0.03, 0, 0.5, frs); bx(a_ - 0.03, a_ + 0.03, -0.09, -0.03, 0.5, 2.5, frs)
                    for a_, b_, c_, d_ in ((uc - 0.52, uc + 0.52, 0.03, 0.2), (uc - 0.52, uc + 0.52, 2.38, 2.5), (uc - 0.52, uc - 0.44, 0.2, 2.38), (uc + 0.44, uc + 0.52, 0.2, 2.38)): bx(a_, b_, -dr - 0.025, -dr + 0.025, c_, d_, dm)
                    quad(uc - 0.44, uc + 0.44, -dr, 0.2, 2.38, X['shopglass']); mb.cyl(F(uc + 0.36, -dr + 0.05, 0.95), F(uc + 0.36, -dr + 0.05, 1.45), 0.014, X['chrome'], 6)
                else:
                    bx(u0, u1, -0.14, 0.0, 0, 0.5, X['plinth']); bx(u0, u1, -0.14, 0.03, 0.5, 0.56, frs)
                    for a_, b_, c_, d_ in ((u0, u1, 0.56, 0.62), (u0, u1, 2.88, 2.95), (u0, u0 + 0.06, 0.62, 2.88), (u1 - 0.06, u1, 0.62, 2.88), ((u0 + u1) / 2 - 0.025, (u0 + u1) / 2 + 0.025, 0.62, 2.88)): bx(a_, b_, -0.13, -0.06, c_, d_, frs)
                    quad(u0 + 0.05, u1 - 0.05, -0.1, 0.6, 2.9, X['shopglass'])
                    for q in range(rng.choice((1, 2, 2))):                                                               # dark shapes inside: shelves, a counter
                        sa = rng.uniform(u0 + 0.1, u1 - 0.9); bx(sa, sa + rng.uniform(0.5, 0.8), -rng.uniform(1.6, 2.7), -rng.uniform(0.7, 1.4), 0.02, rng.uniform(0.8, 1.9), X['shelf'])
    else:
        ph = 0.75; door_b = rng.randrange(0, nb); gsill = 1.35; gwh = min(wh, gh - gsill - 0.45); top = gsill + gwh; gate = ground == 'gate' and nb >= 4
        gb = (door_b + 1) % nb if gate else None; dw = 1.15; dh = 2.05; holes = []
        if gate:                                                                                                         # a gateway through to the yard
            g0, g1, gz = gb * bw + 0.25, (gb + 1) * bw - 0.25, top
            mb.box((0, DP, 0), (g0, depth, gh), wall); mb.box((g1, DP, 0), (w, depth, gh), wall); mb.box((g0, DP, gz), (g1, depth, gh), wall)
            bx(g0 - 0.12, g0, 0, 0.03, 0, gz + 0.12, trim); bx(g1, g1 + 0.12, 0, 0.03, 0, gz + 0.12, trim); bx(g0 - 0.12, g1 + 0.12, 0, 0.03, gz, gz + 0.12, trim)
            mb.box((g0 - 4, depth + 5.5, 0), (g1 + 4, depth + 6, 7), X['walls']['r_white'])                               # the yard's back building
            mb.face([(g0 + 0.3, depth + 5.49, 1.2), (g0 + 1.3, depth + 5.49, 1.2), (g0 + 1.3, depth + 5.49, 2.7), (g0 + 0.3, depth + 5.49, 2.7)], X['rooms']['warm'][0] if lit > 0 else X['roomdark'])
            mb.box((g0, -0.02, -0.3), (g1, depth + 5.5, 0.0), X['plinth']); mb.box((g0 - 4, depth, -0.3), (g1 + 4, depth + 5.5, -0.01), X['plinth'])
            holes.append((g0, g1))
        else: mb.box((0, DP, 0), (w, depth, gh), wall)
        bx(0, w, -DP, 0, top, gh, wall)
        edges = [0.0]
        for b in range(nb):
            uc = (b + 0.5) * bw
            if b == gb: edges += [g0, g1]; continue
            if b == door_b:
                dm = rng.choice(X['door']); d0_, d1_ = uc - dw / 2, uc + dw / 2; holes.append((d0_, d1_)); edges += [d0_, d1_]
                bx(d0_, d1_, -DP, 0, 0, 0.3, X['plinth'])
                bx(d0_, d1_, -0.32, -0.26, 0.3, 0.3 + dh, dm)
                for a_, b_ in ((d0_ + 0.12, uc - 0.04), (uc + 0.04, d1_ - 0.12)):                                           # panels on the leaf
                    bx(a_, b_, -0.26, -0.245, 0.45, 1.1, dm); bx(a_, b_, -0.26, -0.245, 1.25, 0.3 + dh - 0.15, dm)
                bx(d0_, d1_, -0.33, -0.24, 0.3 + dh, 0.3 + dh + 0.05, fr)
                quad(d0_ + 0.03, d1_ - 0.03, -0.3, 0.3 + dh + 0.05, top, X['rooms']['stair'][0] if lit > 0 and rng.random() < 0.8 else X['roomdark'])   # the light over the door
                quad(d0_ + 0.03, d1_ - 0.03, -0.29, 0.3 + dh + 0.05, top, X['winglass']); bx(uc - 0.02, uc + 0.02, -0.3, -0.26, 0.3 + dh + 0.05, top, fr)
                mb.cyl(F(d1_ - 0.14, -0.26, 1.3), F(d1_ - 0.14, -0.2, 1.3), 0.03, X['chrome'], 8)
                bx(d0_ - 0.1, d1_ + 0.1, 0, 0.32, 0, 0.15, X['granite']); bx(d0_ - 0.02, d1_ + 0.02, -0.26, 0.06, 0.15, 0.3, X['granite'])   # two steps
                for a_, b_ in ((d0_ - 0.13, d0_), (d1_, d1_ + 0.13)): bx(a_, b_, 0, 0.035, ph, top + 0.13, trim)
                bx(d0_ - 0.13, d1_ + 0.13, 0, 0.05, top, top + 0.13, trim)
                bx(uc - 0.07, uc + 0.07, 0.0, 0.12, top + 0.2, top + 0.36, X['doorlamp'] if lit > 0 else X['zinc'])          # the door lamp
            else:
                edges += [uc - ww / 2, uc + ww / 2]; window(uc, gsill, ww, gwh, 0)
        edges.append(w)
        for a_, b_ in zip(edges[0::2], edges[1::2]):
            if b_ - a_ > 0.01: bx(a_, b_, -DP, 0, gsill, top, wall)
        cuts = [0.0] + [v for h in sorted(holes) for v in h] + [w]                                                        # the wall under the windows, open at the door and the gate
        for a_, b_ in zip(cuts[0::2], cuts[1::2]):
            if b_ - a_ > 0.01: bx(a_, b_, -DP, 0, 0, gsill, wall); bx(a_, b_, 0, 0.04, 0, ph, X['plinth'])
    o = mb.make(name, loc=loc, rz=rz); o['sx_w'] = w; o['sx_flank'] = flank; o['sx_depth'] = depth; FRONTS.append(o); return o

def _row(X, rng, tag, x0, x1, place, grounds, lit, flank_at=None, last=None):
    """buildings from x0 to x1 along a line; place(xa, w) -> (loc, rz). No two neighbours share a style."""
    x = x0; i = 0; prev = last
    while x < x1 - 4:
        w = rng.choice((10.0, 12.5, 12.5, 15.0, 17.0)); w = min(w, x1 - x)
        if x1 - (x + w) < 6: w = x1 - x
        st = rng.choice([s for s in STYLES if s is not prev and (prev is None or s['wall'] != prev['wall'])]); prev = st
        fl = 0
        if flank_at:
            if abs(x + w - flank_at[0]) < 0.01: fl = 1
            if abs(x - flank_at[1]) < 0.01: fl = -1
        loc, rz, flip = place(x, w)
        _front(X, rng, 'sx_front_%s%d' % (tag, i), w, rng.choice((3, 4, 4, 5)), st, 'shop' if fl else rng.choice(grounds), loc, rz, flank=fl * (-1 if flip else 1), lit=lit)
        x += w; i += 1
    return prev

# ---------------------------------------------------------------- the upgrade
def upgrade():
    """called once from kit.build_street() when streetx=1"""
    import kit
    K = kit.K; LOG.clear(); del EM[:]; del FRONTS[:]; MATTE.clear(); _ST.clear(); _ST['mode'] = None; _ST['suns'] = 0
    if K.get('look', 0) < 1:
        LOG['skipped'] = 'streetx needs look=1'; kit.LOG['streets'] = dict(LOG); return None
    seed = int(K.get('sx_seed', 11)); rng = random.Random(seed)       # own generator: the kit's random stream is not touched
    X = _materials(); glb = K.get('glbstop', 0) >= 1; Z = 0.15
    def hide(names):
        for o in bpy.data.objects:
            if o.name.split('.')[0] in names: o.hide_render = True; o.hide_viewport = True
    # ---- the stop
    if _K('sx_stop', 1) >= 1:
        hide(('shelter', 'shelter_glass', 'poster', 'poster_back') if glb else ('sh_roof', 'sh_strip', 'sh_post', 'sh_glass', 'sh_bench'))
        _shelter(X, GLB_SHELTER if glb else KIT_SHELTER); _bin(X, 0.55, -6.75); _stop_ground(X, glb)
    # ---- the street: lamps, gutter, covers, bike stand, trees, cabinet, bollards
    if _K('sx_furn', 1) >= 1:
        hide(('lp', 'lp_arm', 'lp_head'))
        lm = _lamp_mesh(X).mesh('sx_lamp')
        for o in list(bpy.data.objects):
            if o.type == 'LIGHT' and o.name.split('.')[0] == 'lpl':                 # one mast under every kit lamp: its arm reaches the light
                near = o.location.y < 0
                _obj('sx_lamp', lm, loc=(o.location.x, o.location.y - (1.2 if near else -1.2), 0.0), rz=0.0 if near else math.pi)
        mb = MB()
        mb.box((-62, -3.475, 0.0), (98, -3.2, 0.0012), X['gutter']); mb.box((-62, 3.2, 0.0), (98, 3.475, 0.0012), X['gutter'])
        for gx, gy in ((7.4, -3.335), (-9.0, -3.335), (23.4, -3.335), (-25.0, -3.335), (-0.6, 3.335), (15.4, 3.335), (-17.0, 3.335)):
            mb.box((gx - 0.27, gy - 0.15, 0.0), (gx + 0.27, gy + 0.15, 0.003), X['iron']); mb.box((gx - 0.24, gy - 0.12, 0.003), (gx + 0.24, gy + 0.12, 0.0045), X['grate'])
        for cx, cy, cz in ((-3.6, 1.25, 0.0), (12.3, -1.1, 0.0), (0.9, -8.9, Z), (4.0, 5.3, Z), (-21.0, 0.9, 0.0)):
            mb.cyl((cx, cy, cz), (cx, cy, cz + 0.003), 0.36, X['iron'], 28); mb.cyl((cx, cy, cz + 0.003), (cx, cy, cz + 0.0045), 0.31, X['cover'], 28)
        mb.make('sx_road_details')
        mb = MB()
        for hx in (-7.0, -7.8, -8.6, -9.4): _hoop(mb, X, hx, -7.3, -6.5)
        _bike(mb, X, -7.11, -6.9, 1, X['bike1'], lean=0.07); _bike(mb, X, -8.71, -6.95, -1, X['bike2'], lean=0.07, step=True)
        mb.rbox((9.0 - 0.45, 7.22, Z), (9.0 + 0.45, 7.58, Z + 1.15), X['cabinet'], 0.015, 2); mb.box((9.0 - 0.47, 7.2, Z), (9.0 + 0.47, 7.59, Z + 0.1), X['plinth'])   # utility cabinet
        mb.box((9.0 - 0.005, 7.215, Z + 0.12), (9.0 + 0.005, 7.225, Z + 1.1), X['joint'])
        for bxp, byp in ((-9.6, 7.05), (-2.4, 7.05), (-9.6, 4.1), (-2.4, 4.1)):
            mb.cyl((bxp, byp, Z), (bxp, byp, Z + 0.85), 0.055, X['mast'], 12); mb.cyl((bxp, byp, Z + 0.85), (bxp, byp, Z + 0.9), 0.055, X['mast'], 12, r1=0.03); mb.cyl((bxp, byp, Z + 0.62), (bxp, byp, Z + 0.7), 0.057, X['galv'], 12)
        mb.make('sx_furniture')
        # trees: the kit's three near trees keep their objects (a Reel may scale them away) and get the new meshes
        tm, cm = _tree_meshes(X, seed); pits = []
        for o, sc_ in kit.S.get('ntrees', []):
            if o.type != 'MESH': continue
            crown = o.location.z > 2.5; o.data = cm if crown else tm
            if not crown: pits.append((o.location.x, o.location.y))
        tr = random.Random(seed + 1)
        for tx in ((-27, -12.6, 5, 21, 37, 53, 69, -43) if _K('sx_fronts', 1) >= 1 else ()):      # far-side trees come with the fronts (the kit's own stay otherwise)
            _obj('sx_tree_t', tm, loc=(tx, 5.6, 1.25)); s = tr.uniform(0.95, 1.25)
            _obj('sx_tree_c', cm, loc=(tx, 5.6, 3.3), rz=tr.uniform(0, 6.28), scale=(s, s, s * tr.uniform(0.95, 1.15))); pits.append((tx, 5.6))
        mb = MB()
        for px, py in pits:
            mb.box((px - 0.62, py - 0.62, Z), (px + 0.62, py + 0.62, Z + 0.003), X['iron']); mb.box((px - 0.58, py - 0.58, Z + 0.003), (px + 0.58, py + 0.58, Z + 0.0045), X['grate'])
            mb.cyl((px, py, Z + 0.004), (px, py, Z + 0.006), 0.3, X['soil'], 14)
        mb.make('sx_tree_grates')
    # ---- the fronts
    night_lit = 0.55
    if _K('sx_fronts', 1) >= 1:
        n = 0
        for o in list(bpy.data.objects):                 # the kit's far-side blocks, their window cards and ball trees make way
            if o.type != 'MESH' or not o.material_slots or o.material_slots[0].material is None: continue
            mn = o.material_slots[0].material.name.split('.')[0]
            if o.location.y > 3.0 and o.location.z > -20 and (mn.startswith('bld') or mn in ('winA', 'winB', 'winoff', 'tree', 'trunk')):
                bpy.data.objects.remove(o, do_unlink=True); n += 1
        LOG['kit_far_removed'] = n
        G0, G1 = -11.0, -1.0                              # the side street's gap in the far row
        last = _row(X, rng, 'fa', -61.0, G0, lambda x, w: ((x, 7.6, Z), 0.0, False), ('shop', 'shop', 'shop', 'res', 'gate'), night_lit, flank_at=(G0, G1))
        _row(X, rng, 'fb', G1, 99.0, lambda x, w: ((x, 7.6, Z), 0.0, False), ('shop', 'shop', 'shop', 'res', 'gate'), night_lit, flank_at=(G0, G1), last=last)
        _row(X, rng, 'sl', 17.6, 40.0, lambda y, w: ((G0, y, Z), math.pi / 2, False), ('res', 'res', 'shop'), night_lit)       # side street, left and right
        _row(X, rng, 'sr', 17.6, 40.0, lambda y, w: ((G1, y + w, Z), -math.pi / 2, False), ('res', 'res', 'shop'), night_lit)
        _front(X, rng, 'sx_front_end', 22.0, 4, STYLES[1], 'res', (-17.0, 40.0, Z), 0.0, depth=4.0, lit=night_lit)
        mb = MB(); R = kit.M['road']; Pv = kit.M['pave']; Kb = kit.M['kerb']
        mb.box((G0 + 2.0, 7.5, -0.1), (G1 - 2.0, 40.0, 0.03), R)
        for a, b in ((G0, G0 + 1.8), (G1 - 1.8, G1)): mb.box((a, 7.5, -0.1), (b, 40.0, Z), Pv)
        for a, b in ((G0 + 1.8, G0 + 2.0), (G1 - 2.0, G1 - 1.8)): mb.box((a, 7.5, -0.1), (b, 40.0, Z + 0.01), Kb)
        mb.box((-61.0, 7.5, -0.1), (G0, 7.66, Z), Pv); mb.box((G1, 7.5, -0.1), (99.0, 7.66, Z), Pv)     # the pavement meets the fronts
        mb.make('sx_side_street')
        if _K('sx_near', 1) >= 1:
            _row(X, rng, 'na', -62.0, 96.0, lambda x, w: ((x + w, -16.0, 0.12), math.pi, True), ('res', 'res', 'res', 'gate'), night_lit * 0.9)
            mb = MB()
            mb.box((-62, -16.0, -0.1), (96, -9.5, 0.12), X['grass']); mb.box((-62, -9.62, -0.1), (96, -9.5, 0.19), X['granite'])
            hx = -62.0; hr = random.Random(seed + 2)
            while hx < 96:
                l = hr.uniform(9, 15); mb.rbox((hx, -10.3, 0.1), (min(hx + l, 96), -9.66, 0.92 + hr.uniform(-0.04, 0.04)), X['hedge'], 0.08, 2); hx += l + 1.6
            mb.make('sx_forecourt')
            tr = random.Random(seed + 3)
            if _K('sx_furn', 1) >= 1:
                for tx in (-34, -22, -9, 20, 34, 52):       # none behind the stop's usual camera positions (x 0..16)
                    ty = -13.2 + tr.uniform(-0.6, 0.6); s = tr.uniform(1.0, 1.35)
                    _obj('sx_tree_t', tm, loc=(tx, ty, 1.2)); _obj('sx_tree_c', cm, loc=(tx, ty, 3.25), rz=tr.uniform(0, 6.28), scale=(s, s, s * tr.uniform(0.95, 1.15)))
    # ---- parked cars: along the far kerb away from the stop, and up the side street
    if _K('sx_cars', 1) >= 1:
        cr = random.Random(seed + 4); meshes = [_car_mesh(X, X['car'][i], estate=(i % 2 == 1)) for i in range(4)]
        spots = [(-27.5, 2.52, 0.0, 0.0), (-21.9, 2.5, math.pi, 0.0), (9.4, 2.52, 0.0, 0.0), (15.2, 2.55, 0.0, 0.0), (33.0, 2.5, math.pi, 0.0), (44.5, 2.52, 0.0, 0.0)]
        if _K('sx_fronts', 1) >= 1: spots += [(-8.05, 14.0, math.pi / 2, 0.03), (-8.05, 24.6, math.pi / 2, 0.03), (-3.95, 19.5, -math.pi / 2, 0.03), (-3.95, 30.5, -math.pi / 2, 0.03)]
        for i, (cx, cy, rz, cz) in enumerate(spots): _obj('sx_car', meshes[cr.randrange(4)], loc=(cx, cy, cz), rz=rz + cr.uniform(-0.02, 0.02))
    # The fronts must not change the light the Reels were approved with: bounce rays pass them and still find the city
    # photo (as before, and cheaper), and the kit's sun / moon is not blocked by them.
    c = bpy.data.collections.get('sx_sunpass')
    if c is not None: bpy.data.collections.remove(c)
    if FRONTS and _K('sx_matte', 1) >= 1:
        # the backdrop: self-lit (see _frontlight), unseen by bounce rays and by shadow rays. The kit's sun / moon so
        # passes them without Cycles shadow linking, which cost about a fifth of the render time on its own
        # (measured) and is one thing less to prove on the PC's GPU. The price: a street lamp is not shaded by a
        # front either; the only place that shows is a dim spill on the side street's pavement behind the corners.
        g = _frontlight()
        for o in FRONTS: o.visible_diffuse = False; o.visible_shadow = False; _matte(o, g)
        LOG['matte'] = len([m for m in MATTE.values() if m.name.endswith('_mt')])
    elif FRONTS:
        # really lit fronts (sx_matte=0): the kit's sun / moon is told not to be blocked by them (shadow linking, set
        # in sync(), since the kit makes its sun after the street); lamps still cast shadows on and from them
        c = bpy.data.collections.new('sx_sunpass')
        for o in FRONTS: o.visible_diffuse = False; c.objects.link(o)
        try:
            for co in c.collection_objects: co.light_linking.link_state = 'EXCLUDE'
        except Exception as e: LOG['sunpass_err'] = str(e)
    if sync not in bpy.app.handlers.frame_change_post: bpy.app.handlers.frame_change_post.append(sync)
    LOG['seed'] = seed; LOG['materials'] = len([m for m in bpy.data.materials if m.name.startswith('sx_')])
    kit.LOG['streets'] = dict(LOG)
    return X
