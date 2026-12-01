# pipeline3d/assets/build/akit.py: shared helpers for building the Reel asset kit in Blender (5.3, headless).
# Each asset script builds meshes with these helpers, bakes ambient occlusion into one texture, and exports a GLB
# (into ../public/kit/) that three.js loads inside Remotion. See ../README.md.
#
# Conventions (Blender side; the exporter turns Z-up into three.js Y-up):
#   metres; origin on the ground at the centre of the asset
#   vehicles: front = +X, doors on -Y (that is +Z in three.js, towards the default camera)
#   props and figures: front = -Y (+Z in three.js)
#   every part that code may move, tint, light or put a texture on is its own named node or named material
import bpy, bmesh, math, os, sys, time, json, struct
import numpy as np
from mathutils import Vector, Matrix
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'public', 'kit'))
TMP = os.environ.get('AKIT_TMP', '/tmp/akit')
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
QUICK = bool(os.environ.get('QUICK'))      # QUICK=1: small, noisy bakes for fast geometry checks
MATS = {}
T0 = time.time()

def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)

# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.use_denoising = False
    s.unit_settings.system = 'METRIC'
    w = bpy.data.worlds.new('w'); s.world = w
    return s

def link(o):
    bpy.context.scene.collection.objects.link(o); return o

def sel(objs, active=None):
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]

# ------------------------------------------------------------------ colour and materials
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)

def mat(name, col='#888888', rough=0.5, metal=0.0, emit=None, es=1.0, alpha=1.0, bake=True, coat=0.0):
    """A named PBR material (cached by name). bake=False: no AO texture (glass, screens, signs, shadows)."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*srgb(col), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.08
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*srgb(emit), 1); b.inputs['Emission Strength'].default_value = es
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    m['bake'] = bool(bake and alpha >= 1)
    m['col'] = col
    MATS[name] = m
    return m

def slot(o, m):
    """index of material m on object o (added if missing)"""
    for i, s in enumerate(o.data.materials):
        if s == m: return i
    o.data.materials.append(m); return len(o.data.materials) - 1

# ------------------------------------------------------------------ mesh building
def obj_from_bm(name, bm, m=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    if m is not None: me.materials.append(m)
    o.location = loc
    return o

def _bevel(bm, width, seg, axes='xyz', profile=0.5):
    es = []
    for e in bm.edges:
        d = (e.verts[1].co - e.verts[0].co).normalized()
        ax = 'xyz'[max(range(3), key=lambda i: abs(d[i]))]
        if ax in axes: es.append(e)
    if es and width > 0:
        bmesh.ops.bevel(bm, geom=es, offset=width, segments=seg, affect='EDGES', profile=profile, clamp_overlap=True)

def box(name, size, loc, m, bevel=0.0, seg=3, axes='xyz', rot=None, at=None):
    """A box of the given size, centred on loc. bevel rounds the edges that run along the listed axes.
    at: if given, the object's origin (pivot) is put there instead of at the world origin."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    _bevel(bm, bevel, seg, axes)
    if rot: bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot[1], 3, rot[0]))
    piv = Vector(at) if at is not None else Vector((0, 0, 0))
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(loc) - piv)
    o = obj_from_bm(name, bm, m, piv); shade(o)
    return o

def cyl(name, r, depth, loc, m, axis='z', seg=32, bevel=0.0, bseg=2, r2=None, at=None):
    """A cylinder (or cone, with r2) along an axis, centred on loc."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    if bevel:
        es = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=bseg, affect='EDGES', profile=0.5, clamp_overlap=True)
    if axis == 'x': bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    if axis == 'y': bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, 'X'))
    piv = Vector(at) if at is not None else Vector((0, 0, 0))
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(loc) - piv)
    o = obj_from_bm(name, bm, m, piv); shade(o)
    return o

def lathe(name, profile, m, seg=48, loc=(0, 0, 0)):
    """Spin a profile [(radius, z), ...] around Z."""
    bm = bmesh.new(); rings = []
    for (r, z) in profile:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z))])
        else: rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, m, loc); shade(o, 50)
    return o

def sphere(name, r, loc, m, seg=32, rings=20, scale=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    o = obj_from_bm(name, bm, m, loc); shade(o, 80)
    return o

def plane_uv(name, w, h, center, normal, m, up=(0, 0, 1), radius=0.0, rseg=6):
    """A flat panel for a texture made in code (line sign, phone screen). Its UVs fill 0..1 the same way a three.js
    PlaneGeometry does, so a CanvasTexture can be put on it without flipping: the text reads the right way round
    when you look at the face the normal points out of. radius rounds the corners (the texture is not distorted)."""
    n = Vector(normal).normalized(); u = Vector(up).normalized()
    right = (-n).cross(u).normalized(); u = right.cross(-n).normalized()
    c = Vector(center)
    pts = []
    if radius > 0:
        for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            cx, cy = sx * (w / 2 - radius), sy * (h / 2 - radius)
            for i in range(rseg + 1):
                a = math.radians(a0 + 90 * i / rseg)
                pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
    else:
        pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    bm = bmesh.new()
    vs = [bm.verts.new(c + right * px + u * py) for px, py in pts]
    f = bm.faces.new(vs)
    if f.normal.dot(n) < 0: f.normal_flip()
    uv = bm.loops.layers.uv.new('UVMap')
    # Blender v is flipped on export, so author v upside down here: exported v = 1 at the top of the panel
    for l in f.loops:
        d = l.vert.co - c
        l[uv].uv = (0.5 + d.dot(right) / w, 1.0 - (0.5 + d.dot(u) / h))
    return obj_from_bm(name, bm, m)

def rot_about(o, center, axis, angle):
    """turn the mesh itself around a point (axis 'X', 'Y' or 'Z')"""
    c = Vector(center)
    o.data.transform(Matrix.Translation(c) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-c))
    return o

def shade(o, angle=38):
    """smooth shading, with edges sharper than the angle kept crisp"""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    lim = math.radians(angle)
    for f in bm.faces: f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2: e.smooth = e.calc_face_angle(0) < lim
    bm.to_mesh(me); bm.free()
    return o

def apply_xf(o):
    """bake the object's location/rotation/scale into its mesh (origin back to the world origin)"""
    o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    return o

def set_origin(o, at):
    """move the pivot to a world point without moving the mesh"""
    at = Vector(at); d = o.location - at
    o.data.transform(Matrix.Translation(d)); o.location = at
    return o

def boolean(o, cutter, op='DIFFERENCE', cut_mat=None, keep=False):
    """Cut (or add) with the exact solver. New faces made by the cutter get cut_mat."""
    if cut_mat is not None:
        idx = slot(o, cut_mat)
        cutter.data.materials.clear();
        for _ in range(idx + 1): cutter.data.materials.append(cut_mat)
        for p in cutter.data.polygons: p.material_index = idx
    md = o.modifiers.new('b', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = 'EXACT'
    try: md.material_mode = 'INDEX'
    except Exception: pass
    sel([o], o); bpy.ops.object.modifier_apply(modifier=md.name)
    if not keep: bpy.data.objects.remove(cutter, do_unlink=True)
    return o

def join(objs, name):
    """join meshes into the first one (materials kept per face)"""
    objs = [o for o in objs if o is not None]
    for o in objs: apply_xf(o)
    if len(objs) > 1:
        sel(objs, objs[0]); bpy.ops.object.join()
    o = objs[0]; o.name = name; o.data.name = name
    return o

def bisect(o, co, no):
    """cut edges into the mesh along a plane, so faces can be painted per region"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bm.to_mesh(o.data); bm.free()

def paint(o, m, pred):
    """give material m to every face whose centre (world, object untransformed) passes pred(centre, normal)"""
    idx = slot(o, m)
    for p in o.data.polygons:
        if pred(p.center, p.normal): p.material_index = idx

def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); link(e); e.location = loc; e.empty_display_size = 0.2
    return e

def child(o, p):
    """make o a child of p, sharing p's pivot, without moving the mesh (p must sit directly under an unmoved root)"""
    set_origin(o, p.location); o.parent = p; o.location = (0, 0, 0)
    return o

def instance(name, src, loc, rot_z=0.0):
    """a second node that shares the mesh of src (wheels)"""
    o = bpy.data.objects.new(name, src.data); link(o); o.location = loc; o.rotation_euler = (0, 0, rot_z)
    return o

def tris(objs):
    n = 0
    for o in objs:
        if o.type == 'MESH': n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    return n

def uv_planar(o, scale=1.0, axes=(0, 1)):
    """UVs straight from two world axes (metres * scale): for materials with a repeating texture"""
    me = o.data
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co[axes[0]] * scale, co[axes[1]] * scale)

def mat_image(name, pil_image, rough=0.8, quality=85):
    """A material whose colour is a texture drawn in code (PIL image, repeats). Not AO-baked."""
    path = os.path.join(TMP, name + '.jpg'); pil_image.convert('RGB').save(path, quality=quality, optimize=True)
    m = mat(name, '#ffffff', rough=rough, bake=False)
    img = bpy.data.images.load(path); img.pack()
    nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = img
    nt.links.new(n.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    return m

def paving_image(size=512, n=4, base=(150, 150, 145), groove=(96, 97, 95), var=9, seed=3, brick=False):
    """n x n paving slabs with dark joints and a little variation per slab"""
    rng = np.random.default_rng(seed)
    a = np.zeros((size, size, 3), np.float32)
    c = size // n; g = max(2, size // 128)
    for j in range(n):
        for i in range(n):
            col = np.array(base, np.float32) + rng.normal(0, var)
            off = (c // 2 if (brick and j % 2) else 0)
            x0 = (i * c + off) % size
            for xs in ((x0, min(size, x0 + c)), (0, max(0, x0 + c - size))):
                a[j * c:(j + 1) * c, xs[0]:xs[1]] = col
    a += rng.normal(0, 2.2, (size, size, 1))
    for j in range(n):
        a[j * c:j * c + g, :] = groove
        off = (c // 2 if (brick and j % 2) else 0)
        for i in range(n):
            x = (i * c + off) % size
            a[j * c:(j + 1) * c, x:x + g] = groove
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB').filter(ImageFilter.GaussianBlur(0.7))

def gravel_image(size=256, base=(92, 84, 76), var=26, seed=5):
    """track ballast: coarse grey-brown noise"""
    rng = np.random.default_rng(seed)
    small = rng.normal(0, 1, (size // 4, size // 4))
    a = np.kron(small, np.ones((4, 4))) * var * 0.6 + rng.normal(0, var * 0.5, (size, size))
    rgb = np.clip(np.array(base, np.float32)[None, None, :] + a[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, 'RGB').filter(ImageFilter.GaussianBlur(0.9))

# ------------------------------------------------------------------ baking
def _unwrap(objs, margin=0.004, weights=None):
    uniq = {}
    for o in objs: uniq.setdefault(o.data.name, o)
    us = list(uniq.values())
    for o in us:
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap')
    sel(us, us[0])
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    # texel weights: shrink the UVs of less important objects (interiors) before packing
    if weights:
        for o in us:
            k = weights.get(o.name)
            if k:
                uv = o.data.uv_layers.active.data
                for d in uv: d.uv = (d.uv[0] * k, d.uv[1] * k)
    sel(us, us[0])
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    try: bpy.ops.uv.pack_islands(rotate=True, margin=margin, scale=True)
    except TypeError: bpy.ops.uv.pack_islands(rotate=True, margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')

def _bake_node(m, img):
    nt = m.node_tree
    n = nt.nodes.get('bake') or nt.nodes.new('ShaderNodeTexImage')
    n.name = 'bake'; n.image = img
    for x in nt.nodes: x.select = False
    n.select = True; nt.nodes.active = n
    return n

def weld(o, dist=0.0015):
    """Merge vertices closer than dist. Booleans can leave edges under a millimetre long; the needle-thin
    triangles they make across a large flat face bake as dark lines."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    n = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.dissolve_degenerate(bm, dist=dist / 4, edges=bm.edges)
    bm.normal_update(); bm.to_mesh(o.data); k = n - len(bm.verts); bm.free(); o.data.update()
    return k

def bake_ao(name, objs, size=2048, samples=128, dist=1.2, isolated=(), ground=0.0, lo=0.18, gamma=0.9, weights=None, quality=82, occluders=()):
    """Unwrap objs (and isolated) into one atlas and bake ambient occlusion into it.
    isolated: parts that turn (wheels) or can be switched off (accessories): baked alone, so their shading does
              not depend on the rest. An entry can be (object, [occluders]) to keep some parts in the picture.
    occluders: extra objects that cast occlusion but are not baked.
    The texture is grey: it multiplies each material's own colour, so colours can still be changed in code."""
    if QUICK: size, samples = min(size, 512), 12
    s = bpy.context.scene
    iso = [(e if isinstance(e, (tuple, list)) else (e, [])) for e in isolated]     # (object, [occluders])
    allb = list(objs) + [e[0] for e in iso]
    _unwrap(allb, weights=weights)
    img = bpy.data.images.new(name + '_bake', size, size, alpha=False, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    dummy = bpy.data.images.new('dummy', 8, 8)
    mats = set()
    for o in allb:
        for m in o.data.materials:
            _bake_node(m, img if m.get('bake') else dummy)
            if m.get('bake'): mats.add(m)
    s.cycles.samples = samples
    s.world.light_settings.distance = dist
    s.render.bake.margin = max(4, size // 256); s.render.bake.margin_type = 'EXTEND'
    s.render.bake.use_clear = True
    gp = None
    if ground is not None:
        gp = box('_ground', (60, 60, 0.02), (0, 0, ground - 0.01), mat('_g', '#808080'))
    vis = {o.name: o.hide_render for o in s.objects}
    for o in s.objects:
        o.hide_render = not (o in objs or o in occluders or o is gp)
    t = time.time()
    sel(list(objs), objs[0]); bpy.ops.object.bake(type='AO')
    s.render.bake.use_clear = False
    done = set()
    for w, occ in iso:
        if w.data.name in done: continue
        done.add(w.data.name)
        for o in s.objects: o.hide_render = not (o is w or o in occ)
        sel([w], w); bpy.ops.object.bake(type='AO')
    for o in s.objects: o.hide_render = vis.get(o.name, False)
    if gp: bpy.data.objects.remove(gp, do_unlink=True)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(size, size, 4)[..., 0]
    a = np.clip(a, 0, 1) ** gamma
    a = lo + (1 - lo) * a
    # sRGB-encode, because glTF reads base colour textures as sRGB
    e = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)
    im = Image.fromarray((np.clip(e, 0, 1) * 255 + 0.5).astype(np.uint8)[::-1], 'L')
    if not QUICK: im = im.filter(ImageFilter.GaussianBlur(0.6))
    path = os.path.join(TMP, name + '_ao.jpg'); im.save(path, quality=quality, optimize=True)
    tex = bpy.data.images.load(path); tex.pack()
    bpy.data.images.remove(img)
    for m in mats:
        nt = m.node_tree; b = nt.nodes['Principled BSDF']; n = nt.nodes['bake']; n.image = tex
        col = b.inputs['Base Color'].default_value[:]
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = col
        nt.links.new(n.outputs['Color'], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    for m in bpy.data.materials:
        n = m.node_tree.nodes.get('bake') if m.node_tree else None
        if n is not None and n.image == dummy: m.node_tree.nodes.remove(n)
    bpy.data.images.remove(dummy)
    log(f'baked {name}: {size}px, {samples} samples, {time.time() - t:.0f} s, jpg {os.path.getsize(path) // 1024} KB')
    return tex

def contact_shadow(name, casters, sx, sy, center=(0, 0), res=256, dist=3.0, strength=0.85, z=0.006, blur=3.0, samples=96):
    """A soft baked shadow on the ground under the asset: a see-through black plane named 'shadow'.
    It keeps a vehicle or figure sitting on the ground without a real-time shadow."""
    if QUICK: res, samples = 128, 16
    s = bpy.context.scene
    m = bpy.data.materials.new(name + '_shadow')
    try: m.use_nodes = True
    except Exception: pass
    bm = bmesh.new()
    vs = [bm.verts.new((center[0] + a * sx / 2, center[1] + b * sy / 2, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new('UVMap')
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    if f.normal.z < 0: f.normal_flip()
    pl = obj_from_bm(name, bm, m)
    img = bpy.data.images.new(name + '_sb', res, res, alpha=False, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
    _bake_node(m, img)
    s.cycles.samples = samples; s.world.light_settings.distance = dist
    s.render.bake.margin = 2; s.render.bake.use_clear = True
    vis = {o.name: o.hide_render for o in s.objects}
    for o in s.objects: o.hide_render = not (o in casters or o is pl)
    sel([pl], pl); bpy.ops.object.bake(type='AO')
    for o in s.objects: o.hide_render = vis.get(o.name, False)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(res, res, 4)[..., 0][::-1]
    al = np.clip((1 - a) * strength, 0, 1)
    # fade to nothing at the border so the plane's edge never shows
    yy, xx = np.mgrid[0:res, 0:res]
    edge = np.minimum(np.minimum(xx, res - 1 - xx), np.minimum(yy, res - 1 - yy)) / (res * 0.06)
    al = al * np.clip(edge, 0, 1)
    rgba = np.zeros((res, res, 4), np.uint8); rgba[..., 3] = (al * 255 + 0.5).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA')
    if blur and not QUICK:
        r, g, b_, aa = im.split(); aa = aa.filter(ImageFilter.GaussianBlur(blur * res / 256)); im = Image.merge('RGBA', (r, g, b_, aa))
    path = os.path.join(TMP, name + '.png'); im.save(path, optimize=True)
    tex = bpy.data.images.load(path); tex.pack(); bpy.data.images.remove(img)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; n = nt.nodes['bake']; n.image = tex
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 1.0
    nt.links.new(n.outputs['Alpha'], b.inputs['Alpha'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m.name = 'shadow'; m['bake'] = False      # a second one in the same file becomes shadow.001: kit.tsx matches the prefix
    return pl

# ------------------------------------------------------------------ export
def export(name, root, extras=None):
    """Write glb/<name>.glb with root and everything parented under it."""
    objs = [root] + list(root.children_recursive)
    if extras:
        for k, v in extras.items(): root[k] = v
    sel(objs, root)
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_extras=True, export_cameras=False, export_lights=False, export_animations=False,
                              export_image_format='AUTO', export_materials='EXPORT', export_texcoords=True, export_normals=True)
    fix_glb(path)
    log(f'wrote {name}.glb: {os.path.getsize(path) / 1024:.0f} KB, {tris(objs)} triangles, {len(objs)} nodes')
    return path

def read_glb(path):
    d = open(path, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    js = json.loads(d[20:20 + n]); rest = d[20 + n:]
    return js, rest

def write_glb(path, js, rest):
    j = json.dumps(js, separators=(',', ':')).encode()
    j += b' ' * ((4 - len(j) % 4) % 4)
    out = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(j) + len(rest)) + struct.pack('<I', len(j)) + b'JSON' + j + rest
    open(path, 'wb').write(out)

def fix_glb(path):
    """Make sure every baked material carries its own colour as baseColorFactor next to the grey AO texture
    (so code can re-tint it), and that the shadow plane is blended."""
    js, rest = read_glb(path)
    for m in js.get('materials', []):
        src = bpy.data.materials.get(m['name'])
        pbr = m.setdefault('pbrMetallicRoughness', {})
        if src is not None and src.get('bake') and 'baseColorTexture' in pbr and 'baseColorFactor' not in pbr:
            pbr['baseColorFactor'] = [*srgb(src['col']), 1.0]
        if m['name'].startswith('shadow'):
            m['alphaMode'] = 'BLEND'
    write_glb(path, js, rest)

def describe(path):
    js, rest = read_glb(path)
    print(os.path.basename(path), f'{os.path.getsize(path) / 1024:.0f} KB')
    print('  nodes:', ', '.join(n.get('name', '?') for n in js['nodes']))
    for m in js.get('materials', []):
        p = m.get('pbrMetallicRoughness', {})
        print('  mat', m['name'], 'factor' if 'baseColorFactor' in p else '-', 'tex' if 'baseColorTexture' in p else '-', m.get('alphaMode', ''), 'emis' if 'emissiveFactor' in m else '')
    for i in js.get('images', []): print('  image', i.get('name'), i.get('mimeType'))
