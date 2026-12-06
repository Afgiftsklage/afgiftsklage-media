"""W1: bake a seamless concrete paving texture set for the afgiftsklage.dk front page (three.js platform).

One texture = 2 x 2 concrete slabs of 600 x 600 mm (1.2 m square) with 6 mm joints, each slab a slightly different tone,
so the repeat reads as paving.
Procedural Cycles material, sampled in 4D torus coordinates so every texture tiles without a seam.
Outputs (PNG, in the output folder): concrete_albedo.png (sRGB), concrete_rough.png (linear), concrete_normal.png
(OpenGL tangent space, +Y up, as three.js expects), plus concrete_preview.png (the tiled set lit, 2 x 2 tiles) and
bake.log.json.

Usage (Windows PowerShell or Linux):
  blender -b -P bake_concrete.py -- <out_dir> <size> <samples> <gpu|cpu> [variant]
  variant: platform (default, mid grey #737a82 like the live site)
Safe to rerun: a finished map (file exists) is skipped; delete the folder to start over.
"""
import bpy, sys, os, json, math, time, datetime

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if len(argv) > 0 else 'out')
SIZE = int(argv[1]) if len(argv) > 1 else 2048
SAMPLES = int(argv[2]) if len(argv) > 2 else 64
DEVICE = argv[3] if len(argv) > 3 else 'gpu'
os.makedirs(OUT, exist_ok=True)
STATUS = os.environ.get('RENDER_STATUS_FILE')
T0 = time.time()
MAPS = ['albedo', 'rough', 'normal', 'preview']


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


STARTED = now()


def status(stage, done, note=''):
    if not STATUS:
        return
    try:
        os.makedirs(os.path.dirname(STATUS), exist_ok=True)
        tmp = STATUS + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'job': 'Website W1: concrete texture', 'stage': stage, 'frames_done': done,
                       'frames_total': len(MAPS), 'started': STARTED, 'updated': now(), 'eta': None, 'note': note}, f)
        os.replace(tmp, STATUS)
    except Exception as e:
        print('status write failed:', e)


def setup_device():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = SAMPLES
    used = 'CPU'
    if DEVICE == 'gpu':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == kind]
                if devs:
                    for d in prefs.devices:
                        d.use = (d.type == kind)
                    sc.cycles.device = 'GPU'
                    used = kind + ': ' + ', '.join(d.name for d in devs)
                    break
            except Exception:
                continue
    return used


bpy.ops.wm.read_factory_settings(use_empty=True)
DEV = setup_device()
print('device:', DEV)

# ---------- the material ----------
mat = bpy.data.materials.new('concrete')
mat.use_nodes = True
nt = mat.node_tree
N, L = nt.nodes, nt.links
N.clear()


def node(t, x, y, **kw):
    n = N.new(t)
    n.location = (x, y)
    for k, v in kw.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def math_node(op, a, b=None, x=0, y=0, clamp=False):
    m = node('ShaderNodeMath', x, y, operation=op)
    m.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            L.new(v, m.inputs[i])
    return m.outputs[0]


uv = node('ShaderNodeTexCoord', -1800, 0).outputs['UV']
sep = node('ShaderNodeSeparateXYZ', -1600, 0)
L.new(uv, sep.inputs[0])
u, v = sep.outputs[0], sep.outputs[1]
# torus coords: (cos 2pi u, sin 2pi u, cos 2pi v), w = sin 2pi v  -> seamless in u and v
au = math_node('MULTIPLY', u, 2 * math.pi, -1400, 100)
av = math_node('MULTIPLY', v, 2 * math.pi, -1400, -100)
comb = node('ShaderNodeCombineXYZ', -1200, 0)
L.new(math_node('COSINE', au, None, -1300, 150), comb.inputs[0])
L.new(math_node('SINE', au, None, -1300, 50), comb.inputs[1])
L.new(math_node('COSINE', av, None, -1300, -50), comb.inputs[2])
P = comb.outputs[0]
W = math_node('SINE', av, None, -1300, -150)


def noise4(scale, detail, rough, x, y, kind='FBM', seed_off=0.0):
    n = node('ShaderNodeTexNoise', x, y)
    n.noise_dimensions = '4D'
    try:
        n.noise_type = kind
    except Exception:
        pass
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    if seed_off:
        off = node('ShaderNodeVectorMath', x - 150, y, operation='ADD')
        L.new(P, off.inputs[0])
        off.inputs[1].default_value = (seed_off, seed_off * 1.7, seed_off * 0.6)
        L.new(off.outputs[0], n.inputs['Vector'])
    else:
        L.new(P, n.inputs['Vector'])
    L.new(W, n.inputs['W'])
    return n.outputs['Fac']


def voronoi4(scale, x, y, feature='F1', rand=1.0):
    n = node('ShaderNodeTexVoronoi', x, y)
    n.voronoi_dimensions = '4D'
    n.feature = feature
    n.inputs['Scale'].default_value = scale
    n.inputs['Randomness'].default_value = rand
    L.new(P, n.inputs['Vector'])
    L.new(W, n.inputs['W'])
    return n


# large mottling (cure clouds), mid trowel/wear, fine aggregate (two voronoi sizes), pores
mott = noise4(1.1, 4, 0.55, -900, 400)
mid = noise4(3.0, 2, 0.45, -900, 250, seed_off=3.3)
agg1 = voronoi4(38, -900, 80)                   # ~6 mm stones
agg2 = voronoi4(95, -900, -120)                 # ~2-3 mm sand
pore = voronoi4(160, -900, -320, feature='DISTANCE_TO_EDGE')

# stone mask: cell colour random -> a share of cells are light/dark stones
sc1 = N.new('ShaderNodeSeparateColor'); sc1.location = (-700, 80); L.new(agg1.outputs['Color'], sc1.inputs[0])
sc2 = N.new('ShaderNodeSeparateColor'); sc2.location = (-700, -120); L.new(agg2.outputs['Color'], sc2.inputs[0])
st1 = math_node('MULTIPLY', math_node('GREATER_THAN', sc1.outputs[0], 0.70, -550, 80),
                math_node('LESS_THAN', agg1.outputs['Distance'], 0.32, -550, 20), -400, 60)
st2 = math_node('MULTIPLY', math_node('GREATER_THAN', sc2.outputs[1], 0.55, -550, -120),
                math_node('LESS_THAN', agg2.outputs['Distance'], 0.38, -550, -180), -400, -140)
dark2 = math_node('MULTIPLY', math_node('LESS_THAN', sc2.outputs[2], 0.18, -550, -260),
                  math_node('LESS_THAN', agg2.outputs['Distance'], 0.30, -550, -300), -400, -280)
pores = math_node('LESS_THAN', pore.outputs['Distance'], 0.02, -550, -380)
pores = math_node('MULTIPLY', pores, math_node('GREATER_THAN', noise4(60, 1, 0.5, -700, -440, seed_off=11.0), 0.6, -550, -440), -400, -400)

# joint: distance to the tile edge in mm (tile = 600 mm); joint half-width 3 mm on each side, chamfer 4 mm
# the texture holds 2 x 2 slabs (1.2 m), each with its own small tone shift, so the repeat is less obvious
fu = math_node('FRACT', math_node('MULTIPLY', u, 2.0, -1450, 320), None, -1350, 320)
fv = math_node('FRACT', math_node('MULTIPLY', v, 2.0, -1450, 220), None, -1350, 220)
du = math_node('MINIMUM', fu, math_node('SUBTRACT', 1.0, fu, -1300, 300), -1150, 320)
dv = math_node('MINIMUM', fv, math_node('SUBTRACT', 1.0, fv, -1300, 220), -1150, 240)
dmm = math_node('MULTIPLY', math_node('MINIMUM', du, dv, -1000, 280), 600.0, -850, 560)
# slab index 0..3 -> tone factor (sine hash keeps it in nodes)
iu = math_node('FLOOR', math_node('MULTIPLY', u, 2.0, -1450, 420), None, -1350, 420)
iv = math_node('FLOOR', math_node('MULTIPLY', v, 2.0, -1450, 480), None, -1350, 480)
idx = math_node('ADD', iu, math_node('MULTIPLY', iv, 2.0, -1250, 480), -1150, 440)
slab_tone = math_node('ADD', 1.0, math_node('MULTIPLY', math_node('SINE', math_node('MULTIPLY', idx, 2.37, -1050, 440), None, -950, 440), 0.045, -850, 440), -750, 440)
# wobble the joint edge a little so it is not CAD-perfect
wob = math_node('MULTIPLY', math_node('SUBTRACT', noise4(9, 2, 0.5, -1000, 700, seed_off=7.1), 0.5), 1.6, -850, 700)
dmm = math_node('ADD', dmm, wob, -700, 600)
joint = math_node('LESS_THAN', dmm, 3.0, -550, 640)                                            # 1 inside the joint
chamf = node('ShaderNodeMapRange', -550, 520)
L.new(dmm, chamf.inputs['Value']); chamf.inputs['From Min'].default_value = 3.0; chamf.inputs['From Max'].default_value = 7.0
chamf.inputs['To Min'].default_value = 0.0; chamf.inputs['To Max'].default_value = 1.0
height_edge = chamf.outputs[0]                                                                    # 0 at joint -> 1 on the slab

# ---------- albedo ----------
BASE = (0.175, 0.193, 0.215)       # linear ~ #737a82
base = node('ShaderNodeRGB', -500, 900); base.outputs[0].default_value = (*BASE, 1)
cr = node('ShaderNodeValToRGB', -350, 400)        # mottling -> brightness factor
L.new(mott, cr.inputs[0])
cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (0.82, 0.82, 0.82, 1)
cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = (1.12, 1.12, 1.12, 1)
mix1 = node('ShaderNodeMix', -150, 700, data_type='RGBA', blend_type='MULTIPLY')
mix1.inputs['Factor'].default_value = 1.0
L.new(base.outputs[0], mix1.inputs[6]); L.new(cr.outputs[0], mix1.inputs[7])
cur = mix1.outputs[2]
mixT = node('ShaderNodeMix', 0, 820, data_type='RGBA', blend_type='MULTIPLY'); mixT.inputs['Factor'].default_value = 1.0
L.new(cur, mixT.inputs[6]); tcol = node('ShaderNodeCombineColor', -150, 860)
for i in range(3):
    L.new(slab_tone, tcol.inputs[i])
L.new(tcol.outputs[0], mixT.inputs[7]); cur = mixT.outputs[2]


def blend(cur, mask, col, fac, x, y, mode='MIX'):
    m = node('ShaderNodeMix', x, y, data_type='RGBA', blend_type=mode)
    L.new(math_node('MULTIPLY', mask, fac, x - 150, y - 80), m.inputs['Factor'])
    L.new(cur, m.inputs[6])
    m.inputs[7].default_value = (*col, 1)
    return m.outputs[2]


cur = blend(cur, math_node('SMOOTHSTEP' if False else 'MULTIPLY', mid, 1.0, -100, 560), (0.13, 0.142, 0.158), 0.3, 50, 600)                       # wear clouds
cur = blend(cur, st1, (0.33, 0.34, 0.35), 0.55, 250, 500)                      # light stones
cur = blend(cur, st2, (0.28, 0.29, 0.30), 0.45, 450, 400)                      # light sand
cur = blend(cur, dark2, (0.06, 0.065, 0.07), 0.6, 650, 300)                    # dark sand
cur = blend(cur, pores, (0.07, 0.075, 0.08), 0.55, 850, 200)                    # pores
cur = blend(cur, math_node('SUBTRACT', 1.0, height_edge, 850, 50), (0.07, 0.075, 0.08), 0.75, 1050, 100)  # joint grime
albedo = cur

# ---------- roughness ----------
rough = math_node('ADD', 0.86, math_node('MULTIPLY', math_node('SUBTRACT', mid, 0.5), 0.18, 300, -500), 500, -500)
rough = math_node('SUBTRACT', rough, math_node('MULTIPLY', st1, 0.12, 500, -620), 700, -560, clamp=True)
rough = math_node('MAXIMUM', rough, math_node('MULTIPLY', math_node('SUBTRACT', 1.0, height_edge), 0.97, 700, -700), 900, -600)

# ---------- height -> bump ----------
h = math_node('MULTIPLY', height_edge, 1.0, 300, -900)
h = math_node('ADD', h, math_node('MULTIPLY', st1, 0.05, 300, -1000), 450, -950)
h = math_node('SUBTRACT', h, math_node('MULTIPLY', pores, 0.08, 300, -1100), 600, -1000)
h = math_node('ADD', h, math_node('MULTIPLY', mid, 0.04, 300, -1200), 750, -1050)
bump = node('ShaderNodeBump', 950, -1000)
bump.inputs['Strength'].default_value = 1.0
bump.inputs['Distance'].default_value = 0.004
L.new(h, bump.inputs['Height'])

bsdf = node('ShaderNodeBsdfPrincipled', 1300, 0)
L.new(albedo, bsdf.inputs['Base Color'])
L.new(rough, bsdf.inputs['Roughness'])
L.new(bump.outputs[0], bsdf.inputs['Normal'])
emit = node('ShaderNodeEmission', 1300, 400)
out = node('ShaderNodeOutputMaterial', 1600, 0)
L.new(bsdf.outputs[0], out.inputs[0])

# ---------- plane + bake ----------
bpy.ops.mesh.primitive_plane_add(size=1)
plane = bpy.context.active_object
plane.data.materials.append(mat)
img_node = node('ShaderNodeTexImage', 1600, 400)
sc = bpy.context.scene
sc.cycles.use_denoising = False
sc.render.bake.margin = 0


def bake(name, kind, socket=None, colorspace='sRGB'):
    path = os.path.join(OUT, f'concrete_{name}.png')
    if os.path.exists(path):
        print('skip (exists):', path)
        return
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False, float_buffer=(name == 'normal'))
    img.colorspace_settings.name = colorspace
    img_node.image = img
    N.active = img_node
    for l in list(out.inputs[0].links):
        L.remove(l)
    if kind == 'EMIT':
        for l in list(emit.inputs['Color'].links):
            L.remove(l)
        L.new(socket, emit.inputs['Color'])
        L.new(emit.outputs[0], out.inputs[0])
        sc.cycles.samples = max(4, SAMPLES // 8)
        bpy.ops.object.bake(type='EMIT')
    else:
        L.new(bsdf.outputs[0], out.inputs[0])
        sc.cycles.samples = SAMPLES
        sc.render.bake.normal_space = 'TANGENT'
        bpy.ops.object.bake(type='NORMAL')
    img.filepath_raw = path
    img.file_format = 'PNG'
    if name == 'normal':
        sc.render.image_settings.color_depth = '16'
        img.save_render(path)
    else:
        img.save()
    print('saved', path, round(time.time() - T0, 1), 's')


status('Baking', 0, DEV)
bake('albedo', 'EMIT', albedo)
status('Baking', 1, DEV)
rough_rgb = node('ShaderNodeCombineColor', 1300, 600)
for i in range(3):
    L.new(rough, rough_rgb.inputs[i])
bake('rough', 'EMIT', rough_rgb.outputs[0], 'Non-Color')
status('Baking', 2, DEV)
bake('normal', 'NORMAL', None, 'Non-Color')
status('Baking', 3, DEV)

# ---------- preview: 2 x 2 tiles of the BAKED maps under one low spot light, to check seams and look ----------
prev = os.path.join(OUT, 'concrete_preview.png')
if not os.path.exists(prev):
    pm = bpy.data.materials.new('baked'); pm.use_nodes = True
    pn, pl = pm.node_tree.nodes, pm.node_tree.links
    pb = pn['Principled BSDF']
    tc = pn.new('ShaderNodeTexCoord'); mp = pn.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 2, 1)
    pl.new(tc.outputs['UV'], mp.inputs[0])

    def tex(n, cs):
        t = pn.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(OUT, f'concrete_{n}.png'))
        t.image.colorspace_settings.name = cs; pl.new(mp.outputs[0], t.inputs[0]); return t
    pl.new(tex('albedo', 'sRGB').outputs[0], pb.inputs['Base Color'])
    pl.new(tex('rough', 'Non-Color').outputs[0], pb.inputs['Roughness'])
    nm = pn.new('ShaderNodeNormalMap'); pl.new(tex('normal', 'Non-Color').outputs[0], nm.inputs['Color'])
    pl.new(nm.outputs[0], pb.inputs['Normal'])
    plane.data.materials[0] = pm
    plane.scale = (1.2, 1.2, 1)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.2; cam.location = (0, 0, 3); sc.camera = cam
    ld = bpy.data.lights.new('spot', 'SPOT'); ld.energy = 600; ld.spot_size = 1.2; ld.shadow_soft_size = 0.4
    lo = bpy.data.objects.new('spot', ld); sc.collection.objects.link(lo)
    lo.location = (-2.6, 2.0, 2.2)
    con = lo.constraints.new('TRACK_TO'); con.target = plane
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.006, 0.01, 0.018, 1)
    sc.world = w
    sc.render.resolution_x = sc.render.resolution_y = 1200
    sc.cycles.samples = min(SAMPLES, 128); sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    sc.render.filepath = prev
    bpy.ops.render.render(write_still=True)
status('Done', 4, DEV)
with open(os.path.join(OUT, 'bake.log.json'), 'w') as f:
    json.dump({'device': DEV, 'size': SIZE, 'samples': SAMPLES, 'seconds': round(time.time() - T0, 1),
               'blender': bpy.app.version_string}, f, indent=1)
print('done in', round(time.time() - T0, 1), 's')
