# Site 43: the front-page story rendered in Blender Cycles, frame for frame the same move as the live page.
# Every frame's camera, slip, figures and lights come from states-<desk|phone>.json, recorded from the page itself
# (record.js), so the text, callouts and scroll stay in sync. The look follows the videos' pro look (look.py):
# Cycles, physically based surfaces (Blender-baked concrete, paper, vinyl-toy figures), the night-city photo
# (Poly Haven "Hansaplatz", CC0) as light and reflections, real soft shadows and contact shading, Khronos PBR Neutral
# view (the same tone curve as the page, so the navy and the brand yellow stay true).
#
#   blender -b --factory-startup --python render_seq.py -- <desk|phone> <out dir> <samples> <gpu|cpu> [scale=1] [only=0,45,90]
#
# Resumable: frames already in <out dir> are skipped; each frame is written to a .tmp file and renamed when complete.
# A file named STOP in <out dir> ends the run after the current frame. Progress goes to RENDER_STATUS_FILE (if set).
# Never imports PIL (the PC's Blender Python has none).
import bpy, bmesh, json, math, os, sys, time
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG, OUT, SAMPLES, DEV = argv[0], argv[1], int(argv[2]), argv[3]
opts = dict(a.split('=', 1) for a in argv[4:] if '=' in a)
SCALE = float(opts.get('scale', 1))
ONLY = [int(x) for x in opts['only'].split(',')] if 'only' in opts else None
os.makedirs(OUT, exist_ok=True)

ST = json.load(open(os.path.join(HERE, 'data', 'static.json')))
FR = json.load(open(os.path.join(HERE, 'data', f'states-{TAG}.json')))['frames']
RES = {'desk': (1920, 1080), 'phone': (780, 1688)}[TAG]
STATUS = os.environ.get('RENDER_STATUS_FILE')
JOB = f'Website hero sequence ({TAG})'


def srgb(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def m4(e):   # three.js column-major array -> Matrix
    return Matrix([[e[0], e[4], e[8], e[12]], [e[1], e[5], e[9], e[13]], [e[2], e[6], e[10], e[14]], [e[3], e[7], e[11], e[15]]])


def find(*paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


# ---------------------------------------------------------------- scene, render settings
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = int(RES[0] * SCALE), int(RES[1] * SCALE)
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Khronos PBR Neutral'
sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 95
device = 'CPU'
if DEV == 'gpu':
    pr = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            pr.compute_device_type = kind; pr.get_devices()
            if any(d.type == kind for d in pr.devices):
                for d in pr.devices: d.use = d.type == kind
                device = kind; break
        except Exception:
            pass
    sc.cycles.device = 'GPU' if device != 'CPU' else 'CPU'
print('device', device)

NIGHT = srgb(ST['NIGHT'])
# everything lives in the page's coordinates (y up); one root empty turns that into Blender's z-up world
root = bpy.data.objects.new('three_root', None); sc.collection.objects.link(root)
root.matrix_world = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def obj(name, mesh):
    o = bpy.data.objects.new(name, mesh); sc.collection.objects.link(o); o.parent = root; return o


def mesh_from(name, verts, faces, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if uvs is not None:
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    return me


def quad(name, x0, x1, z0, z1, y, rep=(1, 1)):
    v = [(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)]       # face up (+y)
    return obj(name, mesh_from(name, v, [(0, 1, 2, 3)], [(0, 0), (rep[0], 0), (rep[0], rep[1]), (0, rep[1])]))


def mat(name, base=(0.8, 0.8, 0.8, 1), rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = base; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit is not None:
        b.inputs['Emission Color'].default_value = emit; b.inputs['Emission Strength'].default_value = 1.0
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    return m


def flat(name, col):   # unlit navy, like the page's MeshBasicMaterial (not lit, not reflected light)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = col
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m


def mult_node(m, k_name):   # a value node in front of the base colour, so the page's floor dimming can follow per frame
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    val = nt.nodes.new('ShaderNodeRGB'); val.name = k_name; val.outputs[0].default_value = (1, 1, 1, 1)
    if src: nt.links.new(src, mix.inputs['A'])
    else: mix.inputs['A'].default_value = b.inputs['Base Color'].default_value
    nt.links.new(val.outputs[0], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    return val


EDGE_Z = ST['EDGE_Z']
# ---------------------------------------------------------------- floor: the concrete paving baked in Blender (W1)
W1 = os.environ.get('W1_DIR') or os.path.expanduser(r'~\OneDrive\Afgiftsklage\Video\site-renders\site41\w1')
alb = find(os.path.join(W1, 'concrete_albedo.png'), os.path.join(HERE, 'data', 'concrete-albedo.webp'))
nor = find(os.path.join(W1, 'concrete_normal.png'), os.path.join(HERE, 'data', 'concrete-normal.webp'))
rou = find(os.path.join(W1, 'concrete_rough.png'), os.path.join(HERE, 'data', 'concrete-rough.webp'))
print('concrete maps', alb, nor, rou)
floor = quad('floor', -200, 200, EDGE_Z, EDGE_Z + 70, 0.0, (400 / 12, 70 / 12))
fm = mat('concrete', rough=1.0); nt = fm.node_tree; b = nt.nodes['Principled BSDF']
def img(path, non_color):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    t.image.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'; t.interpolation = 'Cubic'; return t
ta = img(alb, False)
soft = nt.nodes.new('ShaderNodeMix'); soft.data_type = 'RGBA'; soft.inputs['Factor'].default_value = 0.55   # same softening as the page
soft.inputs['A'].default_value = (0.43, 0.45, 0.47, 1); nt.links.new(ta.outputs['Color'], soft.inputs['B'])
nt.links.new(soft.outputs['Result'], b.inputs['Base Color'])
tr = img(rou, True); nt.links.new(tr.outputs['Color'], b.inputs['Roughness'])
tn = img(nor, True); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.9
nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
K_FLOOR = mult_node(fm, 'k'); floor.data.materials.append(fm)

# platform edge face, track bed, rails, the worn white edge line
face = obj('face', mesh_from('face', [(-200, -12.5, EDGE_Z), (200, -12.5, EDGE_Z), (200, 1.5, EDGE_Z), (-200, 1.5, EDGE_Z)], [(0, 1, 2, 3)]))
face.data.materials.append(flat('navy', NIGHT))
bed = quad('bed', -200, 200, EDGE_Z - 40, EDGE_Z, -11.0); bed.data.materials.append(bpy.data.materials['navy'])
railm = mat('rail', srgb(0x8d949b), 0.35, 0.8)
for z in (EDGE_Z - 4.5, EDGE_Z - 18.85):
    bpy.ops.mesh.primitive_cube_add(size=1); r = bpy.context.active_object; r.parent = root
    r.scale = (400, 1.5, 0.7); r.location = (0, -10.25, z); r.data.materials.append(railm)
edge = quad('edge', -200, 200, EDGE_Z + 0.04, EDGE_Z + 0.2, 0.002)
em = mat('edgeline', srgb(0xd9dcdf), 0.8); K_EDGE = mult_node(em, 'k'); edge.data.materials.append(em)

# the tactile strip and its domes (same grid as the page)
S0, S1 = ST['STRIP']
strip = quad('strip', -200, 200, S0, S1, 0.003)
smat = mat('strip', srgb(0xa3a8ad), 0.8); nt = smat.node_tree; b = nt.nodes['Principled BSDF']
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 8
ramp = nt.nodes.new('ShaderNodeMix'); ramp.data_type = 'RGBA'; ramp.inputs['A'].default_value = srgb(0x969ba0); ramp.inputs['B'].default_value = srgb(0xadb2b7)
nt.links.new(nz.outputs['Fac'], ramp.inputs['Factor']); nt.links.new(ramp.outputs['Result'], b.inputs['Base Color'])
K_STRIP = mult_node(smat, 'k'); strip.data.materials.append(smat)
bm = bmesh.new()
dome = bmesh.new(); bmesh.ops.create_uvsphere(dome, u_segments=14, v_segments=6, radius=0.125)
for v in [v for v in dome.verts if v.co.z < -1e-6]: dome.verts.remove(v)
for v in dome.verts: v.co = Vector((v.co.x, v.co.z * 0.42, v.co.y))    # hemisphere up (+y), squashed like the page
dm = bpy.data.meshes.new('dome1'); dome.to_mesh(dm); dome.free()
D = ST['domes']; dverts, dfaces = [], []
for k in range(0, len(D), 16):
    t = Vector((D[k + 12], D[k + 13], D[k + 14])); off = len(dverts)
    dverts += [tuple(v.co + t) for v in dm.vertices]; dfaces += [tuple(i + off for i in p.vertices) for p in dm.polygons]
domes = obj('domes', mesh_from('domes', dverts, dfaces)); domes.data.materials.append(bpy.data.materials.new('dome'))
dmat = smat.copy(); dmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.62
K_DOME = dmat.node_tree.nodes['k']; domes.data.materials[0] = dmat
for p in domes.data.polygons: p.use_smooth = True

# ---------------------------------------------------------------- the slip (same size, curl and texture as the page)
SW, SH = ST['W'], ST['H']; NX, NY = 40, 70
sv, suv = [], []
for j in range(NY + 1):
    for i in range(NX + 1):
        x, y = -SW / 2 + SW * i / NX, -SH / 2 + SH * j / NY
        sv.append((x, y, 0.0)); suv.append((i / NX, j / NY))
sf = [(j * (NX + 1) + i, j * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i) for j in range(NY) for i in range(NX)]
slip = obj('slip', mesh_from('slip', sv, sf, suv))
for p in slip.data.polygons: p.use_smooth = True
sm = bpy.data.materials.new('paper'); sm.use_nodes = True; nt = sm.node_tree; b = nt.nodes['Principled BSDF']
base_t = nt.nodes.new('ShaderNodeTexImage'); base_t.image = bpy.data.images.load(os.path.join(HERE, 'data', 'slip-base.png'))
lit_t = nt.nodes.new('ShaderNodeTexImage'); lit_t.name = 'lit'
LIT_IMG = {k: bpy.data.images.load(os.path.join(HERE, 'data', f'slip-lit-{k}.png')) for k in ST['LIT']}
lit_t.image = LIT_IMG[ST['LIT'][0]]
mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.name = 'band'; mixc.inputs['Factor'].default_value = 0
nt.links.new(base_t.outputs['Color'], mixc.inputs['A']); nt.links.new(lit_t.outputs['Color'], mixc.inputs['B'])
geo = nt.nodes.new('ShaderNodeNewGeometry')
backc = nt.nodes.new('ShaderNodeMix'); backc.data_type = 'RGBA'; backc.inputs['B'].default_value = srgb(0xbf9d35)
nt.links.new(geo.outputs['Backfacing'], backc.inputs['Factor']); nt.links.new(mixc.outputs['Result'], backc.inputs['A'])
nt.links.new(backc.outputs['Result'], b.inputs['Base Color'])
opa = nt.nodes.new('ShaderNodeMath'); opa.operation = 'MULTIPLY'; opa.name = 'op'; opa.inputs[1].default_value = 1
nt.links.new(base_t.outputs['Alpha'], opa.inputs[0]); nt.links.new(opa.outputs[0], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 0.74; b.inputs['Sheen Weight'].default_value = 0.45; b.inputs['Sheen Roughness'].default_value = 0.75
b.inputs['Sheen Tint'].default_value = srgb(0xfff4d6)
b.inputs['Subsurface Weight'].default_value = 0.04
bz = nt.nodes.new('ShaderNodeTexNoise'); bz.inputs['Scale'].default_value = 900; bz.inputs['Detail'].default_value = 6
bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 0.06; bu.inputs['Distance'].default_value = 0.0005
nt.links.new(bz.outputs['Fac'], bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
slip.data.materials.append(sm)
sol = slip.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.0025; sol.offset = -1
CURL = lambda x, y, c: c * (0.05 * (2 * x / SW) ** 2 + 0.5 * max(0, -y / SH - 0.12) ** 2 + 0.05 * max(0, y / SH - 0.32) * (x / SW + 0.5))

# ---------------------------------------------------------------- the figures (216 on site 43, 253 from 17 Dec 2026): the Reels' game pieces as vinyl toys
NFIG = len(FR[0]['pawnM']) // 16      # one 4x4 matrix per figure in the recorded page state
PROFILE = [(0, 0), (0.33, 0), (0.348, 0.05), (0.33, 0.115), (0.245, 0.2), (0.172, 0.55), (0.124, 0.95), (0.2, 1.0), (0.216, 1.04), (0.19, 1.085), (0.1, 1.105), (0, 1.105)]
SEG = 32
pv, pf = [], []
for (r, y) in PROFILE:
    for s in range(SEG):
        a = 2 * math.pi * s / SEG; pv.append((r * math.sin(a), y, r * math.cos(a)))
for k in range(len(PROFILE) - 1):
    for s in range(SEG):
        a, b2 = k * SEG + s, k * SEG + (s + 1) % SEG
        pf.append((a, b2, b2 + SEG, a + SEG))
hb = bmesh.new(); bmesh.ops.create_uvsphere(hb, u_segments=24, v_segments=16, radius=0.235)
off = len(pv)
pv += [(v.co.x, v.co.z + 1.3, v.co.y) for v in hb.verts]
hb.verts.index_update(); pf += [tuple(off + v.index for v in f.verts) for f in hb.faces]; hb.free()
pawn_me = mesh_from('pawn', pv, pf)
for p in pawn_me.polygons: p.use_smooth = True
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
lerp = lambda a, b, t: a + (b - a) * t
ca = pawn_me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT')
for i, v in enumerate(pawn_me.vertices):
    y = v.co.y
    k = lerp(0.78, 1, ss(1.08, 1.32, y)) if i >= off else lerp(0.5, 1, ss(0.0, 0.16, y)) * lerp(1, 0.86, ss(0.9, 1.0, y) * (1 - ss(1.04, 1.1, y)))
    k = lerp(1, k, 0.5)    # Cycles adds its own contact shading; keep only half of the page's baked term
    ca.data[i].color = (k, k, k, 1)
vm = bpy.data.materials.new('vinyl'); vm.use_nodes = True; nt = vm.node_tree; b = nt.nodes['Principled BSDF']
oi = nt.nodes.new('ShaderNodeObjectInfo'); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'ao'
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
nt.links.new(oi.outputs['Color'], mul.inputs['A']); nt.links.new(at.outputs['Color'], mul.inputs['B']); nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.46; b.inputs['Coat Weight'].default_value = 0.75; b.inputs['Coat Roughness'].default_value = 0.16
b.inputs['Sheen Weight'].default_value = 0.15; b.inputs['Subsurface Weight'].default_value = 0.06
glow = nt.nodes.new('ShaderNodeAttribute'); glow.attribute_type = 'OBJECT'; glow.attribute_name = 'glow'
nt.links.new(oi.outputs['Color'], b.inputs['Emission Color']); nt.links.new(glow.outputs['Fac'], b.inputs['Emission Strength'])
pawn_me.materials.append(vm)
pawns = []
for i in range(NFIG):
    o = obj(f'pawn{i:03d}', pawn_me); o['glow'] = 0.0; pawns.append(o)
win_lights = []
for k in range(len(ST['WINS'])):
    ld = bpy.data.lights.new(f'win{k}', 'POINT'); ld.color = srgb(0xf6c419)[:3]; ld.shadow_soft_size = 0.25
    lo = bpy.data.objects.new(f'win{k}', ld); sc.collection.objects.link(lo); lo.parent = root; win_lights.append(lo)

# ---------------------------------------------------------------- light: the page's one spot, its fill, and the city photo
spd = bpy.data.lights.new('spot', 'SPOT'); spd.color = srgb(0xfff3e2)[:3]; spd.spot_blend = 1.0
spot = bpy.data.objects.new('spot', spd); sc.collection.objects.link(spot); spot.parent = root
LDIR = Vector((-0.55, 0.75, -0.37)).normalized()
def softbox(name, size, pos, col, strength):
    me = mesh_from(name, [(-size[0] / 2, -size[1] / 2, 0), (size[0] / 2, -size[1] / 2, 0), (size[0] / 2, size[1] / 2, 0), (-size[0] / 2, size[1] / 2, 0)], [(0, 1, 2, 3)])
    o = obj(name, me); o.location = pos
    d = (Vector((0, 0, 0)) - Vector(pos)).normalized(); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = col; e.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], out.inputs[0]); me.materials.append(m)
    o.visible_camera = False; o.visible_shadow = False
    return o
ENV = float(opts.get('env', 0.1))                  # environment strength (the page's 0.3 reads brighter in Cycles, which adds real bounce light)
softbox('softbox', (7, 4.5), tuple(LDIR * 9), srgb(0xfff1de), ENV)
softbox('rim', (10, 1.2), (6, 4, 7), srgb(0x5f7896), ENV)
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
hdr = find(os.path.join(HERE, 'data', 'hansaplatz_1k.hdr'))
tco = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
mp.inputs['Rotation'].default_value = (0, 0, ST['ENV_ROT'] + math.pi / 2)
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr)
nt.links.new(tco.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tco.outputs['Generated'], sep.inputs[0])
hor = nt.nodes.new('ShaderNodeMapRange'); hor.inputs['From Min'].default_value = -0.017; hor.inputs['From Max'].default_value = 0.05
nt.links.new(sep.outputs['Z'], hor.inputs['Value'])
gnd = nt.nodes.new('ShaderNodeMix'); gnd.data_type = 'RGBA'; gnd.inputs['A'].default_value = (0.010, 0.013, 0.018, 1)
hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = float(opts.get('envsat', 0.45))   # the sodium-lit city reads too warm in the dark areas
nt.links.new(env.outputs['Color'], hs.inputs['Color'])
nt.links.new(hor.outputs['Result'], gnd.inputs['Factor']); nt.links.new(hs.outputs['Color'], gnd.inputs['B'])
hemi = nt.nodes.new('ShaderNodeMix'); hemi.data_type = 'RGBA'; hemi.inputs['A'].default_value = srgb(0x0e1a28); hemi.inputs['B'].default_value = srgb(0x9fb4d0)
sky01 = nt.nodes.new('ShaderNodeMapRange'); sky01.inputs['From Min'].default_value = -1; sky01.inputs['From Max'].default_value = 1
nt.links.new(sep.outputs['Z'], sky01.inputs['Value']); nt.links.new(sky01.outputs['Result'], hemi.inputs['Factor'])
hemiK = nt.nodes.new('ShaderNodeMath'); hemiK.operation = 'MULTIPLY'; hemiK.name = 'hemi'; hemiK.inputs[1].default_value = 0.16 / math.pi
add = nt.nodes.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = 1
envK = nt.nodes.new('ShaderNodeMix'); envK.data_type = 'RGBA'; envK.blend_type = 'MULTIPLY'; envK.inputs['Factor'].default_value = 1; envK.inputs['B'].default_value = (ENV, ENV, ENV, 1)
nt.links.new(gnd.outputs['Result'], envK.inputs['A'])
hemiC = nt.nodes.new('ShaderNodeMix'); hemiC.data_type = 'RGBA'; hemiC.blend_type = 'MULTIPLY'; hemiC.inputs['Factor'].default_value = 1
nt.links.new(hemi.outputs['Result'], hemiC.inputs['A']); nt.links.new(hemiK.outputs[0], hemiC.inputs['B'])
hemiK.inputs[0].default_value = 1
nt.links.new(envK.outputs['Result'], add.inputs['A']); nt.links.new(hemiC.outputs['Result'], add.inputs['B'])
lp = nt.nodes.new('ShaderNodeLightPath')
camsw = nt.nodes.new('ShaderNodeMix'); camsw.data_type = 'RGBA'; camsw.inputs['B'].default_value = NIGHT    # the camera sees page navy, like the page
nt.links.new(lp.outputs['Is Camera Ray'], camsw.inputs['Factor']); nt.links.new(add.outputs['Result'], camsw.inputs['A'])
bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(camsw.outputs['Result'], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs[0])
HEMI_K = hemiK

# ---------------------------------------------------------------- camera + fog (mist pass mixed to navy, like the page's linear fog)
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); cam.parent = root; sc.camera = cam
cd.sensor_fit = 'VERTICAL'
sc.view_layers[0].use_pass_mist = True
world.mist_settings.falloff = 'LINEAR'
sc.use_nodes = True
ct = sc.compositing_node_group if hasattr(sc, 'compositing_node_group') else None
if ct is None and hasattr(bpy.data, 'node_groups') and not hasattr(sc, 'node_tree'):
    ct = bpy.data.node_groups.new('comp', 'CompositorNodeTree'); sc.compositing_node_group = ct
elif ct is None:
    ct = sc.node_tree
for n in list(ct.nodes): ct.nodes.remove(n)
rl = ct.nodes.new('CompositorNodeRLayers')
# fog: mix the image toward page navy by the mist pass (Blender 5: the shader Mix node works in the compositor)
mixf = ct.nodes.new('ShaderNodeMix'); mixf.data_type = 'RGBA'; mixf.blend_type = 'MIX'
ct.links.new(rl.outputs['Mist'], mixf.inputs[0])          # Factor (float)
ct.links.new(rl.outputs['Image'], mixf.inputs[6])         # A (colour)
mixf.inputs[7].default_value = NIGHT                      # B (colour)
glare = ct.nodes.new('CompositorNodeGlare')
for k, v in (('glare_type', 'BLOOM'), ('quality', 'HIGH'), ('threshold', 1.6), ('size', 7)):
    try: setattr(glare, k, v)
    except Exception: pass
try:
    glare.inputs['Type'].default_value = 'Bloom'
except Exception:
    pass
try: glare.inputs['Threshold'].default_value = 1.6
except Exception: pass
try: glare.inputs['Strength'].default_value = 0.5
except Exception: pass
outn = None
for kind in ('CompositorNodeComposite', 'NodeGroupOutput'):
    try:
        outn = ct.nodes.new(kind); break
    except Exception:
        continue
if outn.bl_idname == 'NodeGroupOutput' and hasattr(ct, 'interface') and not ct.interface.items_tree:
    ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
mo = mixf.outputs[2]                                     # Result (colour)
ct.links.new(mo, glare.inputs[0]); ct.links.new(glare.outputs[0], outn.inputs[0])


# ---------------------------------------------------------------- one frame from the page's state
def apply(f):
    W, H = f['w'], f['h']; big = max(W, H)
    cd.angle_y = math.radians(f['fov']); cd.shift_x = -f['sx'] * W / H; cd.shift_y = f['sy']   # vertical sensor fit: shift is in image heights
    cd.clip_start = max(0.01, f['near'] * 0.5); cd.clip_end = f['far'] * 1.5
    cam.matrix_parent_inverse = Matrix.Identity(4); cam.matrix_basis = m4(f['cam'])
    world.mist_settings.start = f['fog'][0]; world.mist_settings.depth = max(0.1, f['fog'][1] - f['fog'][0])
    s = f['spot']; pos, tgt = Vector(s['pos']), Vector(s['tgt'])
    spot.matrix_parent_inverse = Matrix.Identity(4)
    spot.matrix_basis = Matrix.Translation(pos) @ (tgt - pos).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    d = (tgt - pos).length
    spd.spot_size = 2 * s['angle']; spd.energy = s['i'] * 4 * math.pi * d * d * LIGHT_K; spd.shadow_soft_size = 0.035 * d
    HEMI_K.inputs[1].default_value = f['hemi'] / math.pi
    for node, k in ((K_FLOOR, f['floorK']), (K_STRIP, f['stripK']), (K_DOME, f['stripK']), (K_EDGE, f['edgeK'])):
        node.outputs[0].default_value = (k, k, k, 1)
    sl = f['slip']; slip.hide_render = not sl['vis'] or sl['op'] < 0.01
    slip.matrix_parent_inverse = Matrix.Identity(4); slip.matrix_basis = m4(sl['m'])
    for v, (x, y, _) in zip(slip.data.vertices, sv): v.co.z = CURL(x, y, sl['curl'])
    slip.data.update()
    nt = sm.node_tree; nt.nodes['op'].inputs[1].default_value = sl['op']
    if sl['lit'] >= 0: nt.nodes['lit'].image = LIT_IMG[sl['lit']]
    nt.nodes['band'].inputs['Factor'].default_value = sl['a'] if sl['lit'] >= 0 else 0
    M, C = f['pawnM'], f['pawnC']
    for i, o in enumerate(pawns):
        e = M[i * 16:(i + 1) * 16]; sx = math.sqrt(e[0] ** 2 + e[1] ** 2 + e[2] ** 2)
        o.hide_render = sx < 0.01
        o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = m4(e)
        if C: o.color = (C[i * 3], C[i * 3 + 1], C[i * 3 + 2], 1)
        o['glow'] = 0.0
    for k, wi in enumerate(ST['WINS']):
        w = f['wins'][k]['glow'] / 0.3
        pawns[wi]['glow'] = 1.6 * w
        lo = win_lights[k]; lo.location = Vector(f['wins'][k]['gpos']) + Vector((0, 0.55, 0))
        lo.data.energy = 6.0 * w; lo.hide_render = w < 0.01


LIGHT_K = float(opts.get('lightk', 1.0))     # calibration of the spot against the page (1 = physically equal)


def status(done, total, t0, note=''):
    if not STATUS: return
    el = time.time() - t0; eta = (el / max(1, done)) * (total - done) if done else None
    d = {'job': JOB, 'stage': 'rendering', 'frames_done': done, 'frames_total': total, 'shots_done': done, 'shots_total': total,
         'started': time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(t0)), 'updated': time.strftime('%Y-%m-%dT%H:%M:%S'),
         'eta': time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time() + eta)) if eta else None, 'note': note}
    tmp = STATUS + '.tmp'; json.dump(d, open(tmp, 'w')); os.replace(tmp, STATUS)


todo = ONLY if ONLY is not None else list(range(len(FR)))
t0 = time.time(); done = 0; log = []
for n, i in enumerate(todo):
    dst = os.path.join(OUT, f'{TAG}-{i:03d}.jpg')
    if os.path.exists(dst):
        done += 1; continue
    if os.path.exists(os.path.join(OUT, 'STOP')):
        print('STOP file found, ending'); break
    ft = time.time(); apply(FR[i])
    tmp = os.path.join(OUT, f'{TAG}-{i:03d}.tmp.jpg'); sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True); os.replace(tmp, dst)
    done += 1; log.append({'frame': i, 's': round(time.time() - ft, 1)})
    print(f'frame {i} {time.time() - ft:.1f}s ({done}/{len(todo)})', flush=True)
    status(done, len(todo), t0)
json.dump({'tag': TAG, 'device': device, 'samples': SAMPLES, 'scale': SCALE, 'frames': log, 'done': done, 'total': len(todo)},
          open(os.path.join(OUT, f'render-{TAG}.log.json'), 'w'), indent=1)
if STATUS and done == len(todo):
    d = json.load(open(STATUS)); d['stage'] = 'Done'; tmp = STATUS + '.tmp'; json.dump(d, open(tmp, 'w')); os.replace(tmp, STATUS)
print('DONE' if done == len(todo) else 'PARTIAL', done, '/', len(todo))
