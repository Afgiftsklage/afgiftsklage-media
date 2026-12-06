# pipeline3d/looktest/after.py: the "after" half of the asset look test (6 Dec 2026).
# Same shot as before.py, rebuilt with ready-made CC0 assets from Poly Haven (night HDRI, scanned asphalt,
# granite paving, concrete kerb, knitted fabric, street bench), our own GLB kit models (bus, stop, figure, phone)
# re-surfaced with physically based materials, real lights and Cycles. Licences: ASSETS.md.
#   python3 fetch_assets.py ...   (once, see ASSETS.md) then
#   ~/bpyenv/bin/python pipeline3d/looktest/after.py -- A|B <res%> <samples> <out.jpg> [assets_dir] [kit_dir] [key=value ...]
# Moving clip (anim=1): <out> is a frame folder; renders frames 0..frames-1 as 00000.png ... (skips frames already there,
# so a stopped render resumes), with motion blur. Optional first=N last=N limit the range. See CLIP.md.
import bpy, math, os, sys
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shots_common import CAMS, YOU, FRIEND

a = sys.argv[sys.argv.index('--') + 1:]
K = dict(hdri=0.35, hdri_bg=0.55, hdri_rot=270.0, noassets=0.0, anim=0.0, frames=90.0, first=-1.0, last=-1.0, exp=0.0, lamp=900, key=420, rim=900, cabin=7.0, wet=0.55, bloom=0.6, mist=0.22, bus_x=-1.3)
pos = []
for s in a:
    if '=' in s: k, v = s.split('='); K[k] = float(v)
    else: pos.append(s)
cam_id, res, samples, out = pos[0], int(pos[1]), int(pos[2]), pos[3]
if 'hdri_rot' not in [x.split('=')[0] for x in a if '=' in x]: K['hdri_rot'] = CAMS[cam_id].get('hdri_rot', K['hdri_rot'])
AD = pos[4] if len(pos) > 4 else '/tmp/ph/dl'      # Poly Haven download folder (fetch_assets.py)
KIT = pos[5] if len(pos) > 5 else os.path.join(HERE, '..', 'assets', 'public', 'kit')
FONT = os.path.join(HERE, 'archivo.ttf')          # Archivo, SIL Open Font License (the site font)
import tempfile
TMP = os.path.join(tempfile.gettempdir(), 'afk_looktest'); os.makedirs(TMP, exist_ok=True)   # drawn sign/screen images (works on Windows too)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)

# ---------------------------------------------------------------- material helpers
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], o.inputs[0])
    return m, nt, b

def img(nt, path, color=True):
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True)
    if not color: n.image.colorspace_settings.name = 'Non-Color'
    return n

def tex_set(folder):
    d = os.path.join(AD, folder)
    return {k: os.path.join(d, k + '.jpg') for k in ('diff', 'nor', 'rough', 'disp', 'arm')}

def world_coords(nt, tile, rot=0.0, box=False):
    """Position-based mapping, `tile` metres per texture repeat; box=True for vertical faces"""
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1 / tile); mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(tc.outputs['Object' if box else 'Object'], mp.inputs[0])
    return mp

def pbr_ground(name, folder, tile, tint=(1, 1, 1), wet=0.0, rough_mul=1.0, box=False, bump=1.0, puddle_scale=0.35):
    m, nt, b = new_mat(name); T = tex_set(folder)
    mp = world_coords(nt, tile, box=box)
    di = img(nt, T['diff']); ro = img(nt, T['rough'], False); no = img(nt, T['nor'], False)
    for n in (di, ro, no):
        if box: n.projection = 'BOX'; n.projection_blend = 0.2
        nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
    nt.links.new(no.outputs[0], nm.inputs['Color'])
    tn = nt.nodes.new('ShaderNodeMix'); tn.data_type = 'RGBA'; tn.blend_type = 'MULTIPLY'; tn.inputs['Factor'].default_value = 1.0
    nt.links.new(di.outputs[0], tn.inputs['A']); tn.inputs['B'].default_value = tint + (1,) if len(tint) == 3 else tint
    rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul
    nt.links.new(ro.outputs[0], rm.inputs[0])
    if wet > 0:
        # puddles: a soft noise mask, plus the colour going darker and the surface going glossy where it is wet
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = puddle_scale; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = 0.62
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.46; cr.color_ramp.elements[1].position = 0.56
        nt.links.new(nz.outputs['Fac'], cr.inputs[0])
        wm = nt.nodes.new('ShaderNodeMath'); wm.operation = 'MAXIMUM'; wm.inputs[1].default_value = wet * 0.5   # everything a bit damp
        nt.links.new(cr.outputs[0], wm.inputs[0])
        wm2 = nt.nodes.new('ShaderNodeMath'); wm2.operation = 'MULTIPLY'; wm2.inputs[1].default_value = min(1.0, wet * 1.6)
        nt.links.new(wm.outputs[0], wm2.inputs[0])
        r2 = nt.nodes.new('ShaderNodeMix'); r2.data_type = 'FLOAT'
        nt.links.new(wm2.outputs[0], r2.inputs['Factor']); nt.links.new(rm.outputs[0], r2.inputs['A']); r2.inputs['B'].default_value = 0.03
        nt.links.new(r2.outputs['Result'], b.inputs['Roughness'])
        dk = nt.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'
        nt.links.new(wm2.outputs[0], dk.inputs['Factor']); nt.links.new(tn.outputs['Result'], dk.inputs['A']); dk.inputs['B'].default_value = (0.42, 0.42, 0.45, 1)
        nt.links.new(dk.outputs['Result'], b.inputs['Base Color'])
        ns = nt.nodes.new('ShaderNodeMath'); ns.operation = 'SUBTRACT'; ns.inputs[0].default_value = 1.0
        nt.links.new(wm2.outputs[0], ns.inputs[1]); nt.links.new(ns.outputs[0], nm.inputs['Strength'])
    else:
        nt.links.new(rm.outputs[0], b.inputs['Roughness']); nt.links.new(tn.outputs['Result'], b.inputs['Base Color'])
    nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m

def plain(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0, sss=0.0, transmission=0.0, ior=1.45, sheen=0.0, ao=None, alpha=1.0):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.04
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.06, 0.04, 0.03); b.inputs['Subsurface Scale'].default_value = 0.05
    if transmission: b.inputs['Transmission Weight'].default_value = transmission; b.inputs['IOR'].default_value = ior
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if emit: b.inputs['Emission Color'].default_value = emit; b.inputs['Emission Strength'].default_value = es
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if ao is not None:   # keep the kit's baked ambient occlusion as a multiplier on the colour
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = ao
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.85
        nt.links.new(t.outputs[0], mx.inputs['B']); mx.inputs['A'].default_value = col
        nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m

def add_grime(m, strength=0.35, z0=0.3, z1=1.4):
    """road dirt rising from the bottom of the body plus fine speckle, for paint"""
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    base = b.inputs['Base Color']; src = base.links[0].from_socket if base.is_linked else None
    col = tuple(base.default_value)
    ge = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ge.outputs['Position'], sp.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z1; mr.inputs['From Max'].default_value = z0
    nt.links.new(sp.outputs['Z'], mr.inputs['Value'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 8
    nt.links.new(ge.outputs['Position'], nz.inputs['Vector'])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(mr.outputs[0], mu.inputs[0]); nt.links.new(nz.outputs['Fac'], mu.inputs[1])
    mu2 = nt.nodes.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = strength * 2; nt.links.new(mu.outputs[0], mu2.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.clamp_factor = True
    nt.links.new(mu2.outputs[0], mx.inputs['Factor'])
    if src: nt.links.new(src, mx.inputs['A'])
    else: mx.inputs['A'].default_value = col
    mx.inputs['B'].default_value = (0.05, 0.045, 0.035, 1)
    nt.links.new(mx.outputs['Result'], base)
    rr = nt.nodes.new('ShaderNodeMix'); rr.data_type = 'FLOAT'; nt.links.new(mu2.outputs[0], rr.inputs['Factor'])
    rr.inputs['A'].default_value = b.inputs['Roughness'].default_value; rr.inputs['B'].default_value = 0.8
    nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])

def sign_image(text, name, w=960, h=128, fg=(255, 178, 30), mirror=False, rot=False):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (w, h), (5, 6, 7)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, int(h * 0.62))
    tw = d.textlength(text, font=f); d.text(((w - tw) / 2, h * 0.14), text, font=f, fill=fg)
    if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if rot: im = im.transpose(Image.ROTATE_180)
    p = os.path.join(TMP, '%s.png' % name); im.save(p); return bpy.data.images.load(p, check_existing=True)

def screen_image(name):
    from PIL import Image, ImageDraw, ImageFont
    w, h = 420, 860
    im = Image.new('RGB', (w, h), (246, 244, 238)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(FONT, 46); f2 = ImageFont.truetype(FONT, 24)
    d.text((40, 90), 'Check ind', font=f1, fill=(20, 26, 36))
    d.rounded_rectangle((40, 700, 380, 770), radius=35, fill=(214, 220, 226)); d.ellipse((46, 706, 104, 764), fill=(53, 194, 122))
    d.text((40, 650), 'Swipe for at checke ind', font=f2, fill=(90, 98, 110))
    p = os.path.join(TMP, '%s.png' % name); im.save(p); return bpy.data.images.load(p, check_existing=True)

def uv_flips(o):
    """which way the panel's UVs run, so a texture reads correctly from the side its face normal points to"""
    me = o.data; uvl = me.uv_layers.active.data; mw = o.matrix_world
    p = me.polygons[0]; li = list(p.loop_indices)[:3]
    P = [mw @ me.vertices[me.loops[i].vertex_index].co for i in li]; U = [uvl[i].uv for i in li]
    e1, e2 = P[1] - P[0], P[2] - P[0]; d1, d2 = U[1] - U[0], U[2] - U[0]
    det = d1.x * d2.y - d2.x * d1.y
    if abs(det) < 1e-9: return False, False, False
    dPdu = (e1 * d2.y - e2 * d1.y) / det; dPdv = (e2 * d1.x - e1 * d2.x) / det
    n = (mw.to_3x3() @ p.normal).normalized(); up = Vector((0, 0, 1)); right = (-n).cross(up)
    if right.length < 1e-6: right = Vector((1, 0, 0))
    swap = abs(dPdu.normalized().dot(up)) > 0.7   # u runs vertically: the image is turned 90 degrees
    if swap: return dPdv.dot(right) < 0, dPdu.dot(up) < 0, True
    return dPdu.dot(right) < 0, dPdv.dot(up) < 0, False

def oriented(o, path):
    from PIL import Image
    fu, fv, sw = uv_flips(o); im = Image.open(path)
    if sw: im = im.transpose(Image.TRANSPOSE)
    if fu: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if fv: im = im.transpose(Image.FLIP_TOP_BOTTOM)
    q = path.replace('.png', '_%s.png' % o.name.replace('.', '_')); im.save(q)
    return bpy.data.images.load(q, check_existing=True)

def emissive_img(name, image, strength):
    m, nt, b = new_mat(name); t = nt.nodes.new('ShaderNodeTexImage'); t.image = image
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 0.15
    nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = strength
    b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.02   # glass in front of the display
    return m

# ---------------------------------------------------------------- geometry helpers
def link(o): sc.collection.objects.link(o); return o
def cube(name, size, loc, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    o.data.materials.append(m); return o
def cylinder(name, r, depth, loc, m, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts); o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o
def light(name, kind, loc, energy, color, rot=None, **kw):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color[:3]
    for k, v in kw.items(): setattr(d, k, v)
    o = link(bpy.data.objects.new(name, d)); o.location = loc
    o.visible_camera = False          # lights light the scene; the camera only sees the lamp heads we model
    o.visible_transmission = False; o.visible_glossy = bool(K.get('lglossy', 0))
    if rot: o.rotation_euler = rot
    return o
def aim(o, target): o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()

def import_glb(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(KIT, name + '.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.parent is None][0]
    return root, {o.name.split('.')[0] if o.name.split('.')[0] not in {} else o.name: o for o in new}, new

def kit_colour(m):
    mx = [n for n in m.node_tree.nodes if n.type == 'MIX'] if m.node_tree else []
    if mx: return tuple([i for i in mx[0].inputs if i.name == 'B' and i.type == 'RGBA'][0].default_value)
    b = m.node_tree.nodes.get('Principled BSDF'); return tuple(b.inputs['Base Color'].default_value) if b else (0.5, 0.5, 0.5, 1)
def kit_ao(m):
    t = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'] if m.node_tree else []
    return t[0].image if t and t[0].image and t[0].image.name.endswith('_ao') else None

def resurface(objs, overrides):
    """replace every kit material on objs with a physically based one; overrides[name] -> callable(col, ao) -> material"""
    done = {}
    for o in objs:
        if o.type != 'MESH': continue
        for i, slot in enumerate(o.material_slots):
            m = slot.material
            if m is None: continue
            key = m.name.split('.')[0]
            if m.name not in done:
                col, ao = kit_colour(m), kit_ao(m)
                f = overrides.get(key)
                done[m.name] = f(col, ao) if f else plain(key + '_pbr', col, 0.5, ao=ao)
            slot.material = done[m.name]

# ================================================================ the set
KERB_Y = -1.85; PAVE_Z = 0.14
NOASSETS = K['noassets'] > 0
if NOASSETS:   # control: everything the same except the Poly Haven files (plain surfaces, plain night sky)
    road = plain('asphalt', (0.03, 0.035, 0.045, 1), 0.3); pave = plain('paving', (0.12, 0.13, 0.15, 1), 0.45); kerbm = plain('kerb', (0.2, 0.2, 0.21, 1), 0.5)
else:
    road = pbr_ground('asphalt', 'asphalt_04', 3.0, tint=(0.62, 0.64, 0.7), wet=K['wet'], rough_mul=1.0, bump=0.8)
    pave = pbr_ground('paving', 'granite_tile', 1.6, tint=(0.75, 0.77, 0.8), wet=K['wet'] * 0.8, bump=1.0, puddle_scale=0.5)
    kerbm = pbr_ground('kerb', 'concrete_pavement', 1.2, tint=(0.8, 0.8, 0.82), wet=K['wet'] * 0.5, box=True, bump=0.6)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); g = bpy.context.object; g.name = 'road'; g.scale = (220, 60, 1); g.data.materials.append(road)
cube('kerb_near', (220, 0.3, 0.16), (0, KERB_Y - 0.15, 0.06), kerbm, bevel=0.02)
cube('pave_near', (220, 12, 0.14), (0, KERB_Y - 6.3, 0.07), pave)
cube('kerb_far', (220, 0.3, 0.16), (0, 5.6 + 0.15, 0.06), kerbm, bevel=0.02)
cube('pave_far', (220, 6, 0.14), (0, 5.6 + 3.3, 0.07), pave)
# road paint: worn white lane dashes and the yellow bus-stop box edge
paint_w = plain('paint_white', (0.75, 0.75, 0.72, 1), 0.45); paint_y = plain('paint_yellow', srgb('#e2b10f'), 0.5)
for i in range(-14, 16):
    cube('dash', (3.0, 0.14, 0.004), (i * 6.0, 2.85, 0.002), paint_w)
cube('edge_line', (220, 0.12, 0.004), (0, KERB_Y + 0.3, 0.002), paint_w)
for i in range(9):
    cube('stop_zig', (1.0, 0.1, 0.004), (-5.0 + i * 1.25, KERB_Y + 0.75, 0.002), paint_y)

# street lamps (simple modern columns, warm 3000 K LED heads)
steel = plain('lamp_steel', (0.3, 0.32, 0.34, 1), 0.38, metal=1.0)
lamp_head = plain('lamp_head', (1, 1, 1, 1), 0.3, emit=(1.0, 0.78, 0.52, 1), es=K.get('lamphead', 12))
def street_lamp(x, y, flip):
    cylinder('lp_pole', 0.075, 6.2, (x, y, 3.1 + PAVE_Z), steel, verts=24)
    cube('lp_arm', (0.08, 1.4, 0.08), (x, y + flip * 0.65, 6.15 + PAVE_Z), steel, bevel=0.02)
    cube('lp_head', (0.32, 0.6, 0.08), (x, y + flip * 1.25, 6.1 + PAVE_Z), lamp_head, bevel=0.02)
    l = light('lp_light', 'SPOT', (x, y + flip * 1.25, 6.0 + PAVE_Z), K['lamp'], (1.0, 0.76, 0.5), spot_size=math.radians(120), spot_blend=0.9, shadow_soft_size=0.25)
    l.rotation_euler = (0, 0, 0)
for x in (-22, -5, 12, 29): street_lamp(x, KERB_Y - 0.6, 1)
for x in (-13, 4, 21, 38): street_lamp(x, 5.6 + 0.6, -1)

# ---------------------------------------------------------------- the bus (our kit model, new surfaces)
bus_root, _, bus_objs = import_glb('bus')
bus_root.location = (K['bus_x'], 0, 0)
glass = plain('bus_glass', (0.02, 0.025, 0.03, 1), 0.0, transmission=1.0, ior=1.5)
ov = {
    'paint': lambda c, ao: plain('bus_paint', srgb('#f2b90f'), 0.32, coat=1.0, ao=ao),
    'band': lambda c, ao: plain('bus_band', c, 0.4, coat=0.6, ao=ao),
    'trim_black': lambda c, ao: plain('trim_black', (0.01, 0.011, 0.012, 1), 0.35, coat=0.5, ao=ao),
    'trim_dark': lambda c, ao: plain('trim_dark', (0.02, 0.022, 0.025, 1), 0.55, ao=ao),
    'rubber': lambda c, ao: plain('rubber', (0.01, 0.01, 0.01, 1), 0.85, ao=ao),
    'tyre': lambda c, ao: plain('tyre', (0.012, 0.012, 0.012, 1), 0.82, ao=ao),
    'rim': lambda c, ao: plain('rim', (0.7, 0.72, 0.74, 1), 0.28, metal=1.0, ao=ao),
    'glass': lambda c, ao: glass,
    'light_head': lambda c, ao: plain('light_head', (1, 1, 1, 1), 0.1, emit=(1.0, 0.94, 0.82, 1), es=40),
    'light_tail': lambda c, ao: plain('light_tail', (0.5, 0.02, 0.02, 1), 0.2, emit=(1.0, 0.05, 0.03, 1), es=12),
    'light_ind': lambda c, ao: plain('light_ind', (0.6, 0.2, 0.0, 1), 0.2, emit=(1.0, 0.45, 0.05, 1), es=0.5),
    'light_cabin': lambda c, ao: plain('light_cabin', (1, 1, 1, 1), 0.3, emit=(1.0, 0.9, 0.74, 1), es=K['cabin']),
    'seat': lambda c, ao: plain('seat', c, 0.9, sheen=0.6, ao=ao),
    'pole': lambda c, ao: plain('bus_pole', srgb('#f6c419'), 0.3, coat=0.8, ao=ao),
    'plate': lambda c, ao: plain('plate', c, 0.45, ao=ao),
}
resurface(bus_objs, ov)
add_grime(bpy.data.materials['bus_paint'], 0.4, 0.35, 1.3)
sign_image('7A  Centrum', 'sign7a')
bpy.context.view_layer.update()
for o in bus_objs:
    n = o.name.split('.')[0]
    if n.startswith('sign_'): o.data.materials.clear(); o.data.materials.append(emissive_img('bus_' + n, oriented(o, os.path.join(TMP, 'sign7a.png')), 6.0))
    if n == 'shadow': o.hide_render = True
    if n.startswith('door_front_') and '_glass' not in n:
        e = o.rotation_quaternion.to_euler('XYZ') if o.rotation_mode == 'QUATERNION' else o.rotation_euler.copy()
        o.rotation_mode = 'XYZ'; e.z += o['open_rot'] * 1.0; o.rotation_euler = e
# headlamp beams and the light spilling out of the open door
hl = []
for sy in (-0.85, 0.85):
    l = light('bus_head', 'SPOT', (K['bus_x'] + 5.35, sy, 0.95), 1600, (1.0, 0.92, 0.78), spot_size=math.radians(55), spot_blend=0.6, shadow_soft_size=0.08)
    l.rotation_euler = (0, math.radians(-95), 0); hl.append(l)
light('bus_cabin', 'AREA', (K['bus_x'], 0, 2.55), 900, (1.0, 0.88, 0.7), shape='RECTANGLE', size=9.0, size_y=1.6)
l = light('door_spill', 'AREA', (2.85, -1.0, 2.3), 220, (1.0, 0.85, 0.62), shape='RECTANGLE', size=1.0, size_y=0.6)
l.rotation_euler = (math.radians(35), 0, 0)
door_spill = l
bpy.context.view_layer.update()
for o in hl + [bpy.data.objects['bus_cabin'], door_spill]:
    mw = o.matrix_world.copy(); o.parent = bus_root; o.matrix_world = mw

# ---------------------------------------------------------------- the stop (kit model, new surfaces)
stop_root, _, stop_objs = import_glb('stop')
stop_root.location = (-0.5, KERB_Y + 0.17, 0)
ov_s = {
    'steel': lambda c, ao: plain('stop_steel', (0.05, 0.06, 0.07, 1), 0.35, metal=0.6, coat=0.4, ao=ao),
    'shelter_roof': lambda c, ao: plain('shelter_roof', (0.03, 0.035, 0.04, 1), 0.4, metal=0.5, ao=ao),
    'glass': lambda c, ao: plain('shelter_glass', (0.9, 0.95, 1.0, 1), 0.02, transmission=1.0, ior=1.5),
    'wood': lambda c, ao: plain('wood', c, 0.6, coat=0.2, ao=ao),
    'bin': lambda c, ao: plain('bin', c, 0.45, coat=0.4, ao=ao),
    'poster': lambda c, ao: plain('poster_lit', (0.85, 0.87, 0.9, 1), 0.3, emit=(0.85, 0.9, 1.0, 1), es=2.2),
    'timetable': lambda c, ao: plain('timetable', c, 0.5, emit=(1.0, 0.98, 0.92, 1), es=0.6),
}
resurface(stop_objs, ov_s)
def bus_plate():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (512, 512), (246, 196, 25)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 150)
    tw = d.textlength('BUS', font=f); d.text(((512 - tw) / 2, 170), 'BUS', font=f, fill=(14, 26, 40))
    p = os.path.join(TMP, 'busplate.png'); im.save(p); return p
def timetable():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (360, 560), (238, 236, 228)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 26); f2 = ImageFont.truetype(FONT, 18)
    d.rectangle((0, 0, 360, 70), fill=(14, 26, 40)); d.text((20, 18), '7A  Centrum', font=f, fill=(246, 196, 25))
    y = 95
    for hh in range(5, 24, 2):
        d.text((20, y), '%02d' % hh, font=f2, fill=(14, 26, 40)); d.text((70, y), '  '.join('%02d' % m for m in (4, 16, 28, 40, 52)), font=f2, fill=(60, 66, 76)); y += 42
    p = os.path.join(TMP, 'timetable.png'); im.save(p); return p
plate_p = bus_plate(); tt_p = timetable()
bpy.context.view_layer.update()
for o in stop_objs:
    n = o.name.split('.')[0]
    if n in ('pavement', 'pavement_top', 'tree') or n.startswith('shadow'): o.hide_render = True; o.hide_viewport = True
    if n == 'bin': o.location.x -= 9.0; o.location.y -= 1.2
    if n.startswith('sign_front') or n == 'sign_back':
        o.data.materials.clear(); o.data.materials.append(emissive_img('stop_' + o.name, oriented(o, plate_p), 0.8))
    if n == 'timetable':
        o.data.materials.clear(); o.data.materials.append(emissive_img('timetable_' + o.name, oriented(o, tt_p), 0.5))
# shelter light under the roof
light('shelter_led', 'AREA', (-3.1, -4.6, 2.35), 160, (1.0, 0.9, 0.78), shape='RECTANGLE', size=3.6, size_y=0.3)

# ---------------------------------------------------------------- the figures (our "du" figure, vinyl-toy finish)
knit_ok = os.path.exists(tex_set('knitted_fleece')['diff']) and not NOASSETS
def knit(name, col):
    if not knit_ok: return plain(name, col, 0.8, sheen=1.0)
    m = pbr_ground(name, 'knitted_fleece', 0.12, tint=col[:3], bump=1.5, box=True)
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Sheen Weight'].default_value = 1.0
    # keep the knit's light and shade but in the brand colour: diffuse -> greyscale -> lifted -> times the colour
    di = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.filepath][0]
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(di.outputs[0], bw.inputs[0])
    lv = nt.nodes.new('ShaderNodeMapRange'); lv.inputs['From Min'].default_value = 0.0; lv.inputs['From Max'].default_value = 0.6
    lv.inputs['To Min'].default_value = 0.45; lv.inputs['To Max'].default_value = 1.1; nt.links.new(bw.outputs[0], lv.inputs['Value'])
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
    nt.links.new(lv.outputs[0], mu.inputs['A']); mu.inputs['B'].default_value = col
    nt.links.new(mu.outputs['Result'], b.inputs['Base Color'])
    return m
def person(loc, face, colour, wear):
    root, _, objs = import_glb('person')
    root.location = loc; root.rotation_euler = (0, 0, face)
    ov_p = {
        'body': lambda c, ao: plain('vinyl_' + colour, srgb(colour), 0.34, coat=0.35, sss=0.25, ao=ao),
        'head': lambda c, ao: plain('vinyl_' + colour, srgb(colour), 0.34, coat=0.35, sss=0.25, ao=ao),
        'scarf': lambda c, ao: knit('scarf_knit', srgb('#f6c419')),
        'beanie': lambda c, ao: knit('beanie_knit', srgb('#5f7fa8')),
    }
    resurface(objs, ov_p)
    keep = {'body', 'head'} | set(wear)
    for o in objs:
        n = o.name.split('.')[0]
        if o.type == 'MESH' and n not in keep: o.hide_render = True; o.hide_viewport = True
    return root, objs
you, you_objs = person(YOU, math.radians(150) - math.pi / 2, '#f3f1ec', ['scarf'])
friend, _ = person(FRIEND, math.radians(110) - math.pi / 2, '#b98bb0', ['beanie'])
# the phone, floating beside "you" like in the Reels, with a lit check-in screen
ph_root, _, ph_objs = import_glb('phone')
resurface(ph_objs, {'phone_body': lambda c, ao: plain('phone_body', (0.02, 0.022, 0.026, 1), 0.25, metal=0.8, ao=ao),
                    'phone_back': lambda c, ao: plain('phone_back', (0.03, 0.04, 0.055, 1), 0.2, coat=1.0, ao=ao),
                    })
screen_image('scr'); bpy.context.view_layer.update()
for o in ph_objs:
    if o.type == 'MESH' and any(sl.material and sl.material.name.startswith('screen') for sl in o.material_slots):
        for sl in o.material_slots:
            if sl.material and sl.material.name.startswith('screen'): sl.material = emissive_img('phone_screen', oriented(o, os.path.join(TMP, 'scr.png')), 3.0)
# where the Reels put it: beside the figure at chest height, screen turned to the camera
ph_root.location = (YOU[0] - 0.5, YOU[1] - 0.15, 1.15)
dcam = Vector(CAMS[cam_id]['loc']) - ph_root.location
ph_root.rotation_mode = 'XYZ'; ph_root.rotation_euler = (0, 0, math.atan2(dcam.y, dcam.x) + math.pi / 2); ph_root.scale = (1.8, 1.8, 1.8)
light('phone_glow', 'POINT', tuple(ph_root.location + dcam.normalized() * 0.25), 5, (0.85, 0.9, 1.0), shadow_soft_size=0.1)

# ---------------------------------------------------------------- a Poly Haven prop on the pavement: street bench
try:
    if NOASSETS: raise RuntimeError('control run without Poly Haven files')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(AD, 'modular_street_seating', 'modular_street_seating.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    # the file is a kit of parts laid out in a row; keep one complete bench (the parts nearest the first one)
    for r in roots: r.location = (r.location.x - 8.5, r.location.y - 6.4, r.location.z + PAVE_Z)
except Exception as e:
    print('bench import failed', e)

# ---------------------------------------------------------------- light: HDRI night city + product-shot key and rim on "you"
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
wo = nt.nodes.new('ShaderNodeOutputWorld'); env = nt.nodes.new('ShaderNodeTexEnvironment')
if not NOASSETS: env.image = bpy.data.images.load(os.path.join(AD, 'hansaplatz_4k.hdr'))
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(K['hdri_rot']))
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.55
if NOASSETS: hs.inputs['Color'].default_value = (0.02, 0.035, 0.08, 1)
else: nt.links.new(env.outputs[0], hs.inputs['Color'])
cool = nt.nodes.new('ShaderNodeMix'); cool.data_type = 'RGBA'; cool.blend_type = 'MULTIPLY'; cool.inputs['Factor'].default_value = 0.8
nt.links.new(hs.outputs[0], cool.inputs['A']); cool.inputs['B'].default_value = (0.55, 0.7, 1.0, 1)
lp = nt.nodes.new('ShaderNodeLightPath')
bg1 = nt.nodes.new('ShaderNodeBackground'); bg1.inputs['Strength'].default_value = K['hdri']
bg2 = nt.nodes.new('ShaderNodeBackground'); bg2.inputs['Strength'].default_value = K['hdri_bg']
nt.links.new(cool.outputs['Result'], bg1.inputs['Color'])
# the backdrop the camera sees is clamped, so the photo's street lamps glow instead of blooming over the figures
sp = nt.nodes.new('ShaderNodeSeparateColor'); cb = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(cool.outputs['Result'], sp.inputs[0])
for ch in ('Red', 'Green', 'Blue'):
    mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = K.get('bgclamp', 1.2)
    nt.links.new(sp.outputs[ch], mn.inputs[0]); nt.links.new(mn.outputs[0], cb.inputs[ch])
nt.links.new(cb.outputs[0], bg2.inputs['Color'])
mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
nt.links.new(bg1.outputs[0], mx.inputs[1]); nt.links.new(bg2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], wo.inputs['Surface'])

key = light('key', 'SPOT', (YOU[0] + 2.6, YOU[1] - 2.2, 4.6), K['key'], (1.0, 0.82, 0.58), spot_size=math.radians(38), spot_blend=0.85, shadow_soft_size=0.6)
aim(key, (YOU[0], YOU[1], 0.9))
rim = light('rim', 'AREA', (YOU[0] - 1.6, YOU[1] + 1.4, 2.6), K['rim'], (0.5, 0.66, 1.0), shape='DISK', size=1.4)
aim(rim, (YOU[0], YOU[1], 1.1))
light('moon', 'SUN', (0, 0, 30), 0.15, (0.6, 0.72, 1.0), rot=(math.radians(55), 0, math.radians(140)), angle=math.radians(2))

# ---------------------------------------------------------------- camera
c = CAMS[cam_id]
cd = bpy.data.cameras.new('cam'); cam = link(bpy.data.objects.new('cam', cd)); sc.camera = cam
cam.location = c['loc']; aim(cam, c['target']); cd.lens = c['lens']; cd.sensor_width = 36; cd.clip_end = 400
cd.dof.use_dof = True; cd.dof.aperture_fstop = c['fstop']; cd.dof.focus_distance = (Vector(c['focus']) - Vector(c['loc'])).length; cd.dof.aperture_blades = 7

# ---------------------------------------------------------------- render
sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'
if K.get('gpu', 0) > 0:   # the PC: RTX 3060 Ti with OptiX (CUDA as fallback)
    pr = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = kind; pr.get_devices()
            devs = [d for d in pr.devices if d.type == kind]
            if devs:
                for d in pr.devices: d.use = d.type == kind
                cy.device = 'GPU'; print('GPU', kind, [d.name for d in devs]); break
        except Exception as e: print('gpu', kind, e)
    if cy.device != 'GPU': print('WARNING: no GPU found, rendering on the CPU')
cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 8; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.diffuse_bounces = 3
cy.sample_clamp_indirect = 8.0; cy.blur_glossy = 0.6; cy.caustics_reflective = False; cy.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = res
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = K['exp']
sc.render.film_transparent = False
# mist pass for atmospheric depth, bloom on the lights, a gentle vignette
vl = sc.view_layers[0]; vl.use_pass_mist = True
w.mist_settings.start = 6; w.mist_settings.depth = 70; w.mist_settings.falloff = 'QUADRATIC'
try:
    ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers'); go = ng.nodes.new('NodeGroupOutput')
    mixn = ng.nodes.new('ShaderNodeMix'); mixn.data_type = 'RGBA'; mixn.blend_type = 'SCREEN'
    mf = ng.nodes.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'; mf.inputs[1].default_value = K['mist']
    ng.links.new(rl.outputs['Mist'], mf.inputs[0]); ng.links.new(mf.outputs[0], mixn.inputs['Factor'])
    ng.links.new(rl.outputs['Image'], mixn.inputs['A']); mixn.inputs['B'].default_value = (0.09, 0.13, 0.22, 1)
    gl = ng.nodes.new('CompositorNodeGlare')
    for name, val in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', K.get('bth', 2.5)), ('Strength', K['bloom']), ('Size', 0.5)):
        try: gl.inputs[name].default_value = val
        except Exception as e: print('glare', name, e)
    ng.links.new(mixn.outputs['Result'], gl.inputs[0])
    # vignette: an ellipse mask, blurred, multiplied in
    em = ng.nodes.new('CompositorNodeEllipseMask')
    try:
        em.inputs['Size'].default_value = (0.95, 0.9)
    except Exception:
        em.width = 0.95; em.height = 0.9
    bl = ng.nodes.new('CompositorNodeBlur')
    try: bl.inputs['Size'].default_value = (220, 220)
    except Exception: bl.size_x = bl.size_y = 220
    ng.links.new(em.outputs[0], bl.inputs[0])
    vg = ng.nodes.new('ShaderNodeMapRange'); vg.inputs['To Min'].default_value = 0.62
    ng.links.new(bl.outputs[0], vg.inputs['Value'])
    mv = ng.nodes.new('ShaderNodeMix'); mv.data_type = 'RGBA'; mv.blend_type = 'MULTIPLY'; mv.inputs['Factor'].default_value = 1.0
    ng.links.new(gl.outputs[0], mv.inputs['A']); ng.links.new(vg.outputs[0], mv.inputs['B'])
    ng.links.new(mv.outputs['Result'], go.inputs[0])
    sc.compositing_node_group = ng
except Exception as e:
    import traceback; traceback.print_exc()

sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
sc.render.filepath = out
if os.environ.get('SAVE_BLEND'): bpy.ops.wm.save_as_mainfile(filepath=out.rsplit('.', 1)[0] + '.blend')
if K['anim'] <= 0:
    bpy.ops.render.render(write_still=True)
    print('DONE', out)
else:
    import json, time
    from datetime import datetime, timezone, timedelta
    # ------------------------------------------------ the 3-second moving clip: the bus pulls in, brakes, doors open
    FPS = 30; NF = int(K['frames']); DUR = NF / FPS
    def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
    def rm(t, a, b): return clamp((t - a) / (b - a))
    def eio(u): return u * u * (3 - 2 * u)
    def eo(u): return 1 - (1 - u) ** 3
    X_END = K['bus_x']; T_STOP = 1.9; DIST = 8.0; R_WHEEL = 0.48
    def bus_x(t):
        u = rm(t, 0, T_STOP); return X_END - DIST * (1 - u) ** 2.2   # steady braking, speed 0 at T_STOP
    def bus_pitch(t):
        if t < T_STOP: return 0.012 * eio(rm(t, 0.2, 1.0))          # the nose dips as the brakes bite
        tau = t - T_STOP; return 0.012 * math.exp(-4.5 * tau) * math.cos(10.5 * tau)   # rocks back and settles
    def doors(t): return eio(rm(t, 2.05, 2.6))
    parts = {o.name.split('.')[0]: o for o in bus_objs}
    def to_euler(o):
        if o.rotation_mode == 'QUATERNION':
            e = o.rotation_quaternion.to_euler('XYZ'); o.rotation_mode = 'XYZ'; o.rotation_euler = e
        return o.rotation_euler.copy()
    wheels = [(parts[n], to_euler(parts[n])) for n in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr') if n in parts]
    chassis = parts.get('chassis'); ch0 = to_euler(chassis)
    door_leaves = [(parts[n], parts[n].rotation_euler.copy(), parts[n]['open_rot']) for n in ('door_front_a', 'door_front_b')]
    for o, e0, r in door_leaves: o.rotation_euler = (e0.x, e0.y, e0.z - r)   # undo the still's open pose: e0 was opened above
    door_leaves = [(o, o.rotation_euler.copy(), r) for o, e0, r in door_leaves]
    you_e0 = you.rotation_euler.copy(); fr_e0 = friend.rotation_euler.copy(); ph0 = ph_root.location.copy()
    cam_l0 = Vector(c['loc']); cam_t0 = Vector(c['target'])
    push = (cam_t0 - cam_l0).normalized() * 0.45; drift = Vector((0, 0, 0)).cross(push) + Vector((-push.y, push.x, 0)).normalized() * 0.18
    door_e = door_spill.data.energy
    def pose(scene, *args):
        t = scene.frame_current_final / FPS
        x = bus_x(t); bus_root.location.x = x
        for o, e0 in wheels: o.rotation_euler = (e0.x, e0.y + (x - (X_END - DIST)) / R_WHEEL, e0.z)
        chassis.rotation_euler = (ch0.x, ch0.y + bus_pitch(t), ch0.z)
        d = doors(t)
        for o, e0, r in door_leaves: o.rotation_euler = (e0.x, e0.y, e0.z + r * d)
        door_spill.data.energy = door_e * (0.15 + 0.85 * d)
        # "you": a slow turn towards the door as the bus arrives, a small ready-bob when the doors open
        turn = 0.35 * eio(rm(t, 0.7, 2.1)); bob = 0.035 * math.sin(math.pi * rm(t, 2.0, 2.55))
        you.rotation_euler = (you_e0.x, you_e0.y, you_e0.z + turn); you.location.z = YOU[2] + bob
        friend.rotation_euler = (fr_e0.x, fr_e0.y, fr_e0.z + 0.02 * math.sin(t * 1.7)); friend.location.z = FRIEND[2] + 0.006 * math.sin(t * 2.3 + 1)
        ph_root.location = ph0 + Vector((0, 0, 0.012 * math.sin(t * 2.1) + 0.8 * bob))
        # camera: a slow eased push-in with a little sideways drift; never still
        u = eio(rm(t, 0, DUR))
        loc = cam_l0 + push * u + drift * (u - 0.5); tg = cam_t0 + drift * 0.4 * (u - 0.5)
        cam.location = loc; cam.rotation_euler = (tg - loc).to_track_quat('-Z', 'Y').to_euler()
        cd.dof.focus_distance = (Vector(c['focus']) - loc).length
    bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5; sc.render.motion_blur_position = 'CENTER'
    sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
    os.makedirs(out, exist_ok=True)
    first = 0 if K['first'] < 0 else int(K['first']); last = NF - 1 if K['last'] < 0 else int(K['last'])
    status = os.environ.get('RENDER_STATUS_FILE'); dk = timezone(timedelta(hours=1)); t_start = time.time(); started = datetime.now(dk).isoformat(timespec='seconds')
    times = []
    def write_status(stage, done, eta=None, note=''):
        if not status: return
        d = dict(job='Look test clip (new 3D look)', stage=stage, frames_done=done, frames_total=NF, shots_done=0 if done < NF else 1, shots_total=1,
                 started=started, updated=datetime.now(dk).isoformat(timespec='seconds'), eta=eta, note=note)
        os.makedirs(os.path.dirname(status), exist_ok=True); tmp = status + '.tmp'
        json.dump(d, open(tmp, 'w')); os.replace(tmp, status)
    def done_count(): return len([f for f in os.listdir(out) if f.endswith('.png') and f[:5].isdigit()])
    for f in range(first, last + 1):
        fp = os.path.join(out, '%05d.png' % f)
        if os.path.exists(fp) and os.path.getsize(fp) > 0: continue
        t1 = time.time(); sc.frame_set(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); times.append(time.time() - t1)
        left = NF - done_count(); per = sum(times[-5:]) / len(times[-5:])
        eta = (datetime.now(dk) + timedelta(seconds=left * per)).isoformat(timespec='seconds')
        write_status('Rendering shots', done_count(), eta, '%.0f s per frame' % per)
        print('FRAME %d %.1fs' % (f, times[-1]), flush=True)
    write_status('Done' if done_count() >= NF else 'Rendering shots', done_count())
    print('DONE frames', out, done_count(), 'of', NF)
