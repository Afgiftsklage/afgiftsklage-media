# reels/24-hunden/blender/realdog.py : a realistic small dog (real fur) and a soft fabric dog carrier, made in code.
# Mads, 10 Dec 2026: the Reels get real people, so the dog and the bag must look real too (the GLB kit models are toys).
# No downloaded model (the free dog models we found were AI-made or not CC0): the body is modelled from metaball
# volumes, the coat is real hair curves (Cycles Principled Hair BSDF), short-coated, white with tan head and ears,
# like a small Jack Russell-type dog. The carrier is soft nylon with mesh windows, a zip, two handles and a fleece
# collar round the head opening (the case: "a purpose-made bag ... with an opening for the head").
#
# Same interface as the GLB models in shots.py: build_dog() / build_carrier() return (root, parts) and every part
# that moves carries its rest rotation in part['e0']. Dog: faces -y, sitting, root on the ground; parts 'head'
# (pivot at the neck, 0, -0.055, 0.285), 'tail' (pivot 0, 0.15, 0.085). Carrier: same size as the old bag
# (0.48 x 0.34 x 0.34 m); part 'flap' = the top panel with the opening, hinged at the back edge (0, 0.166, 0.30).
# FUR env var / kit key `fur` scales the strand count (1.0 = final; 0.3 is plenty for cloud tests).
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

R = math.radians

def _hex(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)

def _link(o, parent):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    return o

def _empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.05; e.location = loc
    return _link(e, parent)

def _mat(name, col, rough=0.5, sheen=0.0, coat=0.0, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = _hex(col) if isinstance(col, str) else col
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen          # fabric sheen in the cloth's own colour (white sheen greys dark cloth)
        c = _hex(col) if isinstance(col, str) else col
        b.inputs['Sheen Tint'].default_value = tuple(min(1.0, x * 1.6 + 0.02) for x in c[:3]) + (1,)
    if coat: b.inputs['Coat Weight'].default_value = coat
    m['afk_pro'] = 1                                  # look.py leaves it alone
    return m

def _mesh_from_meta(name, elems, parent, res=0.005, thresh=0.6):
    """metaball volumes -> a smooth mesh (no operators: evaluated copy)"""
    mb = bpy.data.metaballs.new(name + '_mb'); mb.resolution = res; mb.render_resolution = res; mb.threshold = thresh
    K = 1.0 / 0.574 * 0.95       # a lone element's surface sits at 0.574 x its radius (stiffness 2, threshold 0.6); blends fatten a bit
    for kind, co, size, rot in elems:
        e = mb.elements.new(type=kind); e.co = co; e.radius = size[0] * K if kind == 'BALL' else 1.0
        if kind == 'ELLIPSOID': e.size_x, e.size_y, e.size_z = (v * K for v in size)
        if kind == 'CAPSULE': e.radius = size[0] * K; e.size_x = size[1]
        if rot is not None: e.rotation = rot
        e.stiffness = 2.0
    mo = bpy.data.objects.new(name + '_mbo', mb); bpy.context.scene.collection.objects.link(mo)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg)); me.name = name
    bpy.data.objects.remove(mo); bpy.data.metaballs.remove(mb)
    o = bpy.data.objects.new(name, me)
    for p in me.polygons: p.use_smooth = True
    return _link(o, parent)

def _capsule_rot(a, b):
    """quaternion turning the capsule's x axis from a to b, and its centre and half length"""
    a, b = Vector(a), Vector(b); d = b - a
    return (a + b) / 2, d.length / 2, Vector((1, 0, 0)).rotation_difference(d.normalized())

def _cap(a, b, r):
    c, hl, q = _capsule_rot(a, b); return ('CAPSULE', c, (r, hl), q)

# ---------------------------------------------------------------- fur
def _hair_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    try: h.model = 'CHIANG'
    except Exception: pass
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tan'; at.attribute_type = 'GEOMETRY'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.11; mr.inputs['To Max'].default_value = 0.62
    nt.links.new(at.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], h.inputs['Melanin'])
    h.inputs['Melanin Redness'].default_value = 0.78
    h.inputs['Roughness'].default_value = 0.42
    h.inputs['Radial Roughness'].default_value = 0.55
    h.inputs['Coat'].default_value = 0.18
    if 'Random Color' in h.inputs: h.inputs['Random Color'].default_value = 0.12
    if 'Random Roughness' in h.inputs: h.inputs['Random Roughness'].default_value = 0.15
    nt.links.new(h.outputs[0], out.inputs['Surface'])
    m['afk_pro'] = 1
    return m

def _sample(o, n, rng):
    """n points on the mesh surface, area-weighted: (point, normal) in the object's local space"""
    me = o.data; me.calc_loop_triangles()
    tris = [(t.vertices, t.area) for t in me.loop_triangles]
    tot = sum(a for _, a in tris); acc = []; s = 0.0
    for v, a in tris: s += a; acc.append(s)
    import bisect
    out = []
    for _ in range(n):
        i = bisect.bisect_left(acc, rng.random() * tot); i = min(i, len(tris) - 1)
        a, b, c = (me.vertices[k] for k in tris[i][0])
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        p = a.co * (1 - u - v) + b.co * u + c.co * v
        nn = (a.normal * (1 - u - v) + b.normal * u + c.normal * v).normalized()
        out.append((p, nn))
    return out, tot

def add_fur(o, density, length, comb, tan_fn, mat, rng, clump=0.0, segs=4):
    """real hair strands on mesh object o (a Curves object parented to o, so it moves with it).
    density: strands per m2 (times FUR); length: metres; comb(p, n) -> direction the coat lies (local);
    tan_fn(p) -> 0 white .. 1 tan"""
    fur = float(os.environ.get('FUR', '1.0'))
    me = o.data; me.calc_loop_triangles()
    area = sum(t.area for t in me.loop_triangles)
    n = max(50, int(area * density * fur))
    pts, _ = _sample(o, n, rng)
    cv = bpy.data.hair_curves.new(o.name + '_fur')
    cv.add_curves([segs] * n)
    pos = []; rad = []; tan = []
    for p, nn in pts:
        L = length(p, nn) if callable(length) else length
        L *= 0.75 + 0.5 * rng.random()
        c = comb(p, nn); c = (c - nn * c.dot(nn)); c = c.normalized() if c.length > 1e-6 else c
        jit = Vector((rng.random() - 0.5, rng.random() - 0.5, rng.random() - 0.5)) * 0.35
        q = p.copy()
        for k in range(segs):
            u = k / (segs - 1)
            pos.extend(q)
            rad.append(lerp(0.00045, 0.00008, u))
            d = (nn * (0.55 - 0.45 * u) + (c + jit) * (0.5 + 0.6 * u) + Vector((0, 0, -0.25 * u))).normalized()
            q = q + d * (L / (segs - 1))
        tan.append(tan_fn(p))
    cv.attributes['position'].data.foreach_set('vector', pos)
    ra = cv.attributes.get('radius') or cv.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', rad)
    ta = cv.attributes.new('tan', 'FLOAT', 'CURVE'); ta.data.foreach_set('value', tan)
    cv.materials.append(mat)
    fo = bpy.data.objects.new(o.name + '_fur', cv)
    return _link(fo, o)

def lerp(a, b, k): return a + (b - a) * k

def _noise(p, s=1.0):
    from mathutils import noise
    return noise.noise(Vector(p) * s)

# ---------------------------------------------------------------- the dog
def build_dog(name='rdog', parent=None, seed=24, fur_body=True):
    """fur_body=False: no strands on the body (a dog that stays in its bag only shows its head)"""
    rng = random.Random(seed)
    root = _empty(name, parent)
    parts = {'dog': root}
    skin = _mat(name + '_skin', '#d9c9b4', 0.7)            # under the coat (shows only in the gaps)
    skin_tan = _mat(name + '_skin_tan', '#9a6a3c', 0.7)
    hair = _hair_mat(name + '_hair')
    # body: sitting, facing -y
    elems = [
        ('ELLIPSOID', (0, -0.035, 0.175), (0.062, 0.066, 0.095), None),      # chest
        ('ELLIPSOID', (0, 0.035, 0.115), (0.07, 0.08, 0.08), None),          # belly / back
        ('ELLIPSOID', (0, 0.07, 0.075), (0.078, 0.075, 0.062), None),        # rump on the ground
        ('ELLIPSOID', (0.058, 0.04, 0.07), (0.04, 0.075, 0.055), None),      # haunches
        ('ELLIPSOID', (-0.058, 0.04, 0.07), (0.04, 0.075, 0.055), None),
        ('ELLIPSOID', (0, -0.05, 0.245), (0.042, 0.045, 0.06), None),        # neck
        _cap((0.034, -0.075, 0.17), (0.034, -0.085, 0.03), 0.019),           # front legs
        _cap((-0.034, -0.075, 0.17), (-0.034, -0.085, 0.03), 0.019),
        ('ELLIPSOID', (0.034, -0.098, 0.014), (0.021, 0.03, 0.013), None),  # front paws
        ('ELLIPSOID', (-0.034, -0.098, 0.014), (0.021, 0.03, 0.013), None),
        ('ELLIPSOID', (0.06, -0.025, 0.013), (0.021, 0.036, 0.012), None),  # hind paws
        ('ELLIPSOID', (-0.06, -0.025, 0.013), (0.021, 0.036, 0.012), None),
    ]
    body = _mesh_from_meta(name + '_body', elems, root); body.data.materials.append(skin)
    parts['body'] = body
    def comb_body(p, n):
        if p.z < 0.06 and p.y < 0.0: return Vector((0, -0.3, -1))           # paws / legs: down
        if abs(p.x) < 0.05 and p.y < -0.03 and p.z > 0.06: return Vector((0, 0.1, -1))   # chest: down
        return Vector((0, 0.8, -0.6))                                        # back and sides: back and down
    def tan_body(p):
        """a white terrier with tan markings: the head and neck, a saddle over the back, the rump round the tail,
        a patch on each haunch; ragged edges (noise) so they read as fur, not paint"""
        k = 0.0
        if p.z > 0.205: k = max(k, min(1, (p.z - 0.205) / 0.03))                   # tan from the neck up
        e = 0.012 * _noise(p, 55)
        if p.z > 0.1 and p.y > -0.015 and abs(p.x) < 0.075 + e: k = max(k, min(1, (p.y + 0.015) / 0.02))   # the saddle
        if (p - Vector((0, 0.11, 0.1))).length < 0.06 + e: k = 1.0                  # the rump round the tail
        for sx in (1, -1):
            if (p - Vector((0.06 * sx, 0.05, 0.085))).length < 0.032 + e: k = 1.0  # haunch patches
        if p.z < 0.05 or (p.y < -0.06 and p.z < 0.2): k = min(k, 0.0)              # white legs, chest and paws
        return k
    if fur_body: add_fur(body, 380000, lambda p, n: 0.006 if p.z < 0.04 else 0.011, comb_body, tan_body, hair, rng)
    # head (its own pivot at the neck, so it can turn)
    hp = _empty(name + '_headpivot', root, (0, -0.055, 0.285)); parts['head'] = hp
    helems = [
        ('ELLIPSOID', (0, 0.0, 0.024), (0.047, 0.054, 0.041), None),         # skull, a flat top
        ('ELLIPSOID', (0, -0.058, 0.004), (0.025, 0.036, 0.026), None),      # stop / nose bridge
        ('ELLIPSOID', (0, -0.085, -0.004), (0.021, 0.034, 0.02), None),      # muzzle, a terrier's long snout
        ('ELLIPSOID', (0, -0.07, -0.022), (0.016, 0.03, 0.01), None),        # lower jaw
        ('ELLIPSOID', (0.024, -0.03, -0.002), (0.027, 0.03, 0.026), None),   # cheeks
        ('ELLIPSOID', (-0.024, -0.03, -0.002), (0.027, 0.03, 0.026), None),
        ('ELLIPSOID', (0, 0.03, -0.035), (0.036, 0.04, 0.045), None),        # back of the head into the neck
    ]
    head = _mesh_from_meta(name + '_head', helems, hp, res=0.004); head.data.materials.append(skin_tan)
    def comb_head(p, n):
        if p.y < -0.04: return Vector((0, 1, 0.1))        # muzzle hair lies back
        return Vector((0, 1, -0.35))
    def tan_head(p):
        blaze = abs(p.x) < 0.011 + 0.03 * max(0, -p.y - 0.03) and p.z > -0.005    # white stripe up the nose
        chin = p.z < -0.012 and p.y < -0.02
        return 0.0 if (blaze or chin) else 1.0
    add_fur(head, 520000, lambda p, n: 0.0035 if p.y < -0.05 else 0.006, comb_head, tan_head, hair, rng)
    # eyes, nose: placed on the head's surface (raycast), eyes sunk a little into the skull
    bvh = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
    def on_head(x, z, sink):
        hit = bvh.ray_cast(Vector((x, -0.3, z)), Vector((0, 1, 0)))
        return (hit[0] + Vector((0, 1, 0)) * sink) if hit[0] is not None else Vector((x, -0.05, z))
    eye = _mat(name + '_eye', '#120a06', 0.03, coat=1.0)
    for sx in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0085, segments=24, ring_count=12, location=(0, 0, 0))
        e = bpy.context.object
        for c in list(e.users_collection): c.objects.unlink(e)
        _link(e, hp); e.name = name + '_eye%s' % ('L' if sx > 0 else 'R'); e.location = on_head(0.02 * sx, 0.028, 0.0045)
        e.data.materials.append(eye); [setattr(p_, 'use_smooth', True) for p_ in e.data.polygons]
        parts.setdefault('eyes', []).append(e)
    nose = _mat(name + '_nose', '#141111', 0.38, coat=0.35)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.011, segments=24, ring_count=12)
    no = bpy.context.object
    for c in list(no.users_collection): c.objects.unlink(no)
    _link(no, hp); no.name = name + '_nose'; no.location = on_head(0.0, 0.012, 0.003); no.scale = (1.2, 0.8, 0.85)
    no.data.materials.append(nose); [setattr(p_, 'use_smooth', True) for p_ in no.data.polygons]
    # button ears: a soft flap that rises from the top-side of the skull and folds forward, the tip falling towards the eye
    for sx in (1, -1):
        bm = bmesh.new()
        W0, Ht, fold = 0.046, 0.05, 0.013
        vs = [bm.verts.new(v) for v in ((-W0 / 2, 0, 0), (W0 / 2, 0, 0), (0.01, Ht, 0))]   # (x across, h along the ear)
        bm.faces.new(vs)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
        def bend(h):
            """walk along the ear: straight up to the fold, then the direction turns forward and down"""
            n = 24; y = z = 0.0; dh = h / n
            for i in range(n):
                hh = (i + 0.5) * dh
                phi = R(155) * max(0.0, min(1.0, (hh - fold) / 0.014))
                y -= math.sin(phi) * dh; z += math.cos(phi) * dh
            return y, z
        for v in bm.verts:
            x, h = v.co.x, v.co.y
            y, z = bend(h)
            v.co = Vector((x, y - 0.004 * math.sin(max(0, min(1, (x + W0 / 2) / W0)) * math.pi), z))   # cupped across
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.0025)
        me = bpy.data.meshes.new(name + '_ear'); bm.to_mesh(me); bm.free()
        ear = _link(bpy.data.objects.new(name + '_ear%s' % ('L' if sx > 0 else 'R'), me), hp)
        ear.location = (0.031 * sx, 0.006, 0.05); ear.rotation_euler = (R(-6), R(22) * sx, R(-12) * sx); ear.scale = (sx, 1, 1)
        ear.data.materials.append(skin_tan); [setattr(p_, 'use_smooth', True) for p_ in me.polygons]
        parts['ear' + ('L' if sx > 0 else 'R')] = ear
        add_fur(ear, 700000, 0.0028, lambda p, n: Vector((0, -0.3, 1)), lambda p: 1.0, hair, rng, segs=3)
    # tail: a short, slightly curved tail, its own pivot
    tp = _empty(name + '_tailpivot', root, (0, 0.15, 0.085)); parts['tail'] = tp
    tail = _mesh_from_meta(name + '_tail', [_cap((0, 0, 0), (0, 0.04, 0.07), 0.014), _cap((0, 0.04, 0.07), (0, 0.035, 0.155), 0.0095)], tp, res=0.003)
    tail.data.materials.append(skin_tan)
    add_fur(tail, 420000, 0.013, lambda p, n: Vector((0, 0.25, 1)), lambda p: 0.0 if p.z > 0.135 else 1.0, hair, rng)
    # a leather collar with a small ring + round tag: sits on the body where the neck meets the head
    leather = _mat(name + '_leather', '#7c2a24', 0.48, coat=0.15); steel = _mat(name + '_steel', '#b8b9bb', 0.25, metal=1.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.047, minor_radius=0.0055, major_segments=48, minor_segments=10)
    cl = bpy.context.object
    for c in list(cl.users_collection): c.objects.unlink(cl)
    _link(cl, root); cl.name = name + '_collar'; cl.location = (0, -0.05, 0.258); cl.rotation_euler = (R(24), 0, 0); cl.scale = (1.0, 1.08, 2.0)
    cl.data.materials.append(leather); [setattr(p_, 'use_smooth', True) for p_ in cl.data.polygons]
    tg = _empty(name + '_tagpivot', cl, (0, -0.047, 0)); tg.rotation_euler = (R(-24), 0, 0); tg.scale = (1, 1 / 1.08, 0.5)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0085, depth=0.0018, vertices=32)
    tag = bpy.context.object
    for c in list(tag.users_collection): c.objects.unlink(tag)
    _link(tag, tg); tag.name = name + '_tag'; tag.location = (0, -0.006, -0.016); tag.rotation_euler = (R(90), 0, 0)
    tag.data.materials.append(steel)
    tp.rotation_euler = (R(28), 0, 0)                    # the tail carried up over the back, not out behind
    for k in ('head', 'tail', 'earL', 'earR'): parts[k]['e0'] = tuple(parts[k].rotation_euler)
    return root, parts

# ---------------------------------------------------------------- the carrier
def _weave_mat(name, col, scale=420.0):
    """nylon: base colour with a fine weave in the bump and a little sheen"""
    m = _mat(name, col, 0.58, sheen=0.3); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Specular IOR Level'].default_value = 0.25          # cloth reflects little
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    wv1 = nt.nodes.new('ShaderNodeTexWave'); wv1.wave_type = 'BANDS'; wv1.bands_direction = 'X'
    wv2 = nt.nodes.new('ShaderNodeTexWave'); wv2.wave_type = 'BANDS'; wv2.bands_direction = 'Y'
    for w in (wv1, wv2): w.inputs['Scale'].default_value = 1.0; w.inputs['Distortion'].default_value = 0.4
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    for w in (wv1, wv2): nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    nt.links.new(wv1.outputs['Fac'], mx.inputs[0]); nt.links.new(wv2.outputs['Fac'], mx.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(mx.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # slight colour variation so the fabric never looks like flat plastic
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 18.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.inputs['Factor'].default_value = 0.12
    cin = [x for x in mixc.inputs if x.type == 'RGBA']; fin = [x for x in mixc.inputs if x.name == 'Factor' and x.type == 'VALUE'][0]
    cin[0].default_value = _hex(col); cin[1].default_value = tuple(x * 0.7 for x in _hex(col)[:3]) + (1,)
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.25
    nt.links.new(ns.outputs['Fac'], mul.inputs[0]); nt.links.new(mul.outputs[0], fin)
    nt.links.new([x for x in mixc.outputs if x.type == 'RGBA'][0], b.inputs['Base Color'])
    return m

def _mesh_mat(name):
    """the black mesh windows: a fine grid, see-through between the threads"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = _hex('#15181b'); b.inputs['Roughness'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (260, 260, 260)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(mp.outputs['Vector'], sep.inputs[0])
    def thread(sock):
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(sock, fr.inputs[0])
        lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.32
        nt.links.new(fr.outputs[0], lt.inputs[0]); return lt.outputs[0]
    a = thread(sep.outputs['X']); c = thread(sep.outputs['Z'])      # the mesh planes lie in their local x-z plane
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; nt.links.new(a, mx.inputs[0]); nt.links.new(c, mx.inputs[1])
    nt.links.new(mx.outputs[0], b.inputs['Alpha'])
    m['afk_pro'] = 1
    return m

def _rounded_box(name, sx, sy, sz, bevel, parent, mat, sag=0.0, wrinkle=0.0, seed=0, cuts=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * sz))
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=6, affect='EDGES', profile=0.5)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    if sag or wrinkle:
        from mathutils import noise
        off = Vector((seed * 3.1, seed * 1.7, seed * 2.3))
        bm.normal_update()
        for v in bm.verts:
            x, y, z = v.co
            bx = max(0.0, 1 - (2 * x / sx) ** 2); by = max(0.0, 1 - (2 * y / sy) ** 2); hz = min(1, max(0, z / sz))
            bz = math.sin(hz * math.pi)
            v.co.y *= 1 + sag * bx * bz                       # the long sides bulge
            v.co.x *= 1 + sag * 0.6 * bz * by
            if hz > 0.97: v.co.z -= sag * 0.9 * sz * bx * by   # the top sags between the edges
            if wrinkle:                                       # soft creases: long low folds plus a few fine ones
                q = Vector((x * 7, y * 7, z * 3)) + off
                d = wrinkle * (0.65 * noise.noise(q) + 0.35 * noise.noise(q * 3.3))
                d += wrinkle * 0.8 * max(0, noise.noise(Vector((x * 30, y * 30, 0)) + off)) * (1 - hz) ** 3   # puckers at the base
                v.co += v.normal * d
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me), parent); o.data.materials.append(mat)
    return o

def _rrect_pts(w, h, r, n=10):
    """corner-rounded rectangle outline in (u, v), centred"""
    pts = []
    for cu, cv, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = R(a0 + 90 * i / n); pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return pts

def _tube(name, pts3, radius, mat, parent, cyclic=True, flat=1.0):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts3) - 1)
    for p_, q in zip(sp.points, pts3): p_.co = (q[0], q[1], q[2], 1)
    sp.use_cyclic_u = cyclic; cu.materials.append(mat)
    o = _link(bpy.data.objects.new(name, cu), parent)
    return o

def _plane(name, w, h, mat, parent):
    bm = bmesh.new()
    vs = [bm.verts.new((u, 0, v)) for u, v in _rrect_pts(w, h, min(w, h) * 0.12, 6)]
    bm.faces.new(vs); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me), parent); o.data.materials.append(mat)
    return o

def build_carrier(name='rbag', parent=None, col='#3f5d6b', carried=False):
    """a soft-sided pet carrier: padded nylon shell with creases, black mesh windows bound in piping,
    piping on every edge, a zip round the top, webbing straps that run down the sides into the handles,
    and a top flap with a fleece-lined head opening (parts['flap'] hinges at the back edge).
    carried=True: the two handles stand up and meet above the bag (held in one hand: its grip is at parts['grip'])"""
    root = _empty(name, parent); parts = {'dogbag': root}
    nylon = _weave_mat(name + '_nylon', col); trim = _weave_mat(name + '_trim', '#1a1e22', 600.0)
    nylon.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.78
    trim.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7
    mesh = _mesh_mat(name + '_mesh'); dark = _mat(name + '_inside', '#07080a', 0.95)
    zipm = _mat(name + '_zip', '#0e1012', 0.45, metal=0.2); metal = _mat(name + '_metal', '#9a9ca0', 0.3, metal=1.0)
    fleece = _mat(name + '_fleece', '#a99e90', 0.95, sheen=0.9)
    W, D, H = 0.46, 0.30, 0.29
    shell = _rounded_box(name + '_shell', W, D, H, 0.062, root, nylon, sag=0.05, wrinkle=0.0075, seed=24, cuts=5); parts['shell'] = shell
    # piping on the seams: where the bevels meet the faces (45 degrees round each rounded edge)
    bv = 0.062; e = bv * (1 - math.sqrt(0.5)); rr = bv - e
    # (no piping on the upright edges: on the soft, creased shell it stood off the corners like a frame)
    _tube(name + '_base', [(u, v, e) for u, v in _rrect_pts(W - 2 * e, D - 2 * e, rr, 8)], 0.0055, trim, root)
    # mesh windows: dark inside, the mesh in front, bound in a black piping frame (both long sides + the front end)
    def window(cx, cy, axis, w, h, zc, sgn):
        for nm_, m_, depth in (('_in', dark, -0.002), ('_mesh', mesh, 0.003)):
            pl = _plane(name + nm_, w, h, m_, root)
            if axis == 'y': pl.location = (cx, cy + sgn * depth, zc)
            else: pl.location = (cx + sgn * depth, cy, zc); pl.rotation_euler = (0, 0, R(90))
        ring = []
        for u, v in _rrect_pts(w + 0.012, h + 0.012, 0.022, 8):
            ring.append((cx + u, cy + sgn * 0.004, zc + v) if axis == 'y' else (cx + sgn * 0.004, cy + u, zc + v))
        _tube(name + '_bind', ring, 0.0065, trim, root)
    for sgn in (1, -1): window(0.0, sgn * ((D / 2) * 1.05 + 0.006), 'y', 0.29, 0.15, 0.15, sgn)
    window(-((W / 2) * 1.03 + 0.007), 0.0, 'x', 0.18, 0.13, 0.15, -1)
    # the zip round the top seam, with two pulls at the front
    zz = H - e
    _tube(name + '_zip', [(u, v, zz) for u, v in _rrect_pts(W - 2 * e, D - 2 * e, rr, 8)], 0.0045, zipm, root)
    for k, dx in enumerate((-0.03, 0.03)):
        tab = _rounded_box(name + '_pull%d' % k, 0.009, 0.004, 0.03, 0.002, root, zipm, cuts=0)
        tab.location = (dx, -(D / 2 - e) - 0.006, zz - 0.033); tab.rotation_euler = (R(8), 0, R(6 * (k * 2 - 1)))
    # webbing handles, sewn on at the top seam
    handles = []
    for sy_ in (1, -1):
        cu = bpy.data.curves.new(name + '_handle', 'CURVE'); cu.dimensions = '3D'; cu.extrude = 0.013; cu.bevel_depth = 0.0025
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
        mid = (0, -sy_ * (D / 2 - 0.03), H + 0.125) if carried else (0, sy_ * 0.07, H + 0.035)     # carried: up to the hand; else flops outwards
        for bp_, co in zip(sp.bezier_points, ((-0.13, 0, H - 0.015), mid, (0.13, 0, H - 0.015))):
            bp_.co = co; bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
        cu.materials.append(trim)
        ho = _link(bpy.data.objects.new(name + '_handle%d_cu' % sy_, cu), root); ho.location = (0, sy_ * (D / 2 - 0.03), 0)
        # as a mesh: the hand's grip fit (pipeline3d/humans/grasp.py) and the clip check only see meshes
        bpy.context.view_layer.update()
        me_ = bpy.data.meshes.new_from_object(ho.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        hm = _link(bpy.data.objects.new(name + '_handle%d' % sy_, me_), root); hm.location = ho.location
        for c in list(ho.users_collection): c.objects.unlink(ho)
        bpy.data.objects.remove(ho); handles.append(hm)
    # a D-ring for the shoulder strap at each end
    for sx_ in (1, -1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.0022, major_segments=24, minor_segments=8)
        dr = bpy.context.object
        for c in list(dr.users_collection): c.objects.unlink(dr)
        _link(dr, root); dr.name = name + '_dring'; dr.location = (sx_ * (W / 2 + 0.004), 0, H - 0.05); dr.rotation_euler = (0, R(90), 0)
        dr.data.materials.append(metal)
    # top flap: hinged at the back edge, the head opening near the front with a fleece collar
    hinge = _empty(name + '_flap', root, (0, D / 2 - 0.01, H - 0.004)); parts['flap'] = hinge
    top = _rounded_box(name + '_top', W - 2 * e - 0.01, D - 2 * e - 0.01, 0.018, 0.008, hinge, nylon, sag=0.0, wrinkle=0.0012, seed=7)
    top.location = (0, -(D / 2 - 0.01), -0.01)
    bo = top.modifiers.new('hole', 'BOOLEAN'); cut = bpy.data.objects.new(name + '_holecut', bpy.data.meshes.new(name + '_holecut'))
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.07, radius2=0.07, depth=0.2); bm.to_mesh(cut.data); bm.free()
    _link(cut, hinge); cut.location = (0.0, -(D / 2 - 0.01) - 0.01, 0.0); cut.hide_render = True; cut.hide_viewport = True; cut.display_type = 'WIRE'
    bo.object = cut; bo.operation = 'DIFFERENCE'
    bpy.ops.mesh.primitive_torus_add(major_radius=0.074, minor_radius=0.012, major_segments=48, minor_segments=16)
    col_ = bpy.context.object
    for c in list(col_.users_collection): c.objects.unlink(col_)
    _link(col_, hinge); col_.name = name + '_collar'; col_.location = (0.0, -(D / 2 - 0.01) - 0.01, 0.012); col_.scale = (1, 1, 0.75)
    col_.data.materials.append(fleece); [setattr(p_, 'use_smooth', True) for p_ in col_.data.polygons]
    parts['flap']['e0'] = tuple(hinge.rotation_euler)
    parts['grip'] = _empty(name + '_grip', root, (0, 0, H + 0.125))
    parts['handles'] = handles
    return root, parts
