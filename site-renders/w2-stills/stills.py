"""W2: page stills for afgiftsklage.dk (guide pages, Om, the buying flow, the share card).

One dark stage in the front page's look: night navy, concrete paving (the W1 bake), one spot light from the top left,
the Reel kit's game-piece figures and vehicles, the yellow slip. No words in any frame (the website adds text in HTML).
No real liveries, logos or station names: signs and posters on the kit models are hidden.

Usage:
  blender -b -P stills.py -- <out_dir> <samples> <gpu|cpu> [scale] [only=shot1,shot2]
  scale: 1.0 = final size (wide 2400 x 1000, phone 1170 x 1560, share 2400 x 1260); 0.25 for a quick test.
Environment:
  W1_DIR             folder with concrete_albedo.png, concrete_rough.png, concrete_normal.png (job W1). Required.
  RENDER_STATUS_FILE progress file for Mads's progress bar (optional).
Resumable: a frame whose PNG exists is skipped. Frames are written to <name>.tmp.png and renamed when complete,
so a stopped run never leaves a half-written PNG. A file named STOP in <out_dir> ends the run after the current frame.
"""
import bpy, bmesh, sys, os, json, math, time, datetime
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
KIT = os.path.join(REPO, 'pipeline3d', 'assets', 'public', 'kit')

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'out')
SAMPLES = int(argv[1]) if len(argv) > 1 else 64
DEVICE = argv[2] if len(argv) > 2 else 'gpu'
SCALE = float(argv[3]) if len(argv) > 3 and not argv[3].startswith('only=') else 1.0
ONLY = None
for a in argv:
    if a.startswith('only='):
        ONLY = set(a[5:].split(','))
W1 = os.environ.get('W1_DIR', os.path.join(HERE, '..', 'w1-materials', 'out'))
STATUS = os.environ.get('RENDER_STATUS_FILE')
os.makedirs(OUT, exist_ok=True)

SIZES = {'wide': (2400, 1000), 'phone': (1170, 1560), 'share': (2400, 1260)}
SHOTS = ['dsb', 'metro', 'movia', 'rejsekort', 'om', 'flow']
FRAMES = [(s, c) for s in SHOTS for c in ('wide', 'phone')] + [('share', 'share')]
if ONLY:
    FRAMES = [f for f in FRAMES if f[0] in ONLY]

NAVY = (0.0047, 0.0103, 0.0194)          # #0e1a28 in linear
YELLOW = (0.921, 0.552, 0.010)           # #f6c419 linear


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


STARTED = now()
T0 = time.time()
DONE_TIMES = []


def status(stage, done, note=''):
    if not STATUS:
        return
    eta = None
    if DONE_TIMES:
        per = sum(DONE_TIMES) / len(DONE_TIMES)
        eta = (datetime.datetime.now().astimezone() + datetime.timedelta(seconds=per * (len(FRAMES) - done))).isoformat(timespec='seconds')
    try:
        os.makedirs(os.path.dirname(STATUS), exist_ok=True)
        tmp = STATUS + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'job': 'Website W2: page stills', 'stage': stage, 'frames_done': done, 'frames_total': len(FRAMES),
                       'started': STARTED, 'updated': now(), 'eta': eta, 'note': note}, f)
        os.replace(tmp, STATUS)
    except Exception as e:
        print('status write failed:', e)


# ---------------------------------------------------------------- helpers
def setup_render(w, h):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = int(w * SCALE), int(h * SCALE)
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    used = 'CPU'
    if DEVICE == 'gpu':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == kind]
            except Exception:
                devs = []
            if devs:
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                used = kind + ': ' + ', '.join(d.name for d in devs)
                break
    return used


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def mat_principled(name, color, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def concrete_mat(name='concrete', tint=1.0, tile=1.2):
    """W1 maps on object-space-free UVs: the mesh UVs are in metres / tile."""
    for f in ('albedo', 'rough', 'normal'):
        p = os.path.join(W1, f'concrete_{f}.png')
        if not os.path.exists(p):
            raise SystemExit(f'W1 texture missing: {p} (run job W1 first, or set W1_DIR)')
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    b = n['Principled BSDF']

    def tex(f, cs):
        t = n.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(W1, f'concrete_{f}.png'), check_existing=True)
        t.image.colorspace_settings.name = cs
        t.interpolation = 'Cubic'
        return t
    a = tex('albedo', 'sRGB')
    if tint != 1.0:
        mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        l.new(a.outputs[0], mul.inputs[6]); mul.inputs[7].default_value = (tint, tint, tint, 1)
        l.new(mul.outputs[2], b.inputs['Base Color'])
    else:
        l.new(a.outputs[0], b.inputs['Base Color'])
    l.new(tex('rough', 'Non-Color').outputs[0], b.inputs['Roughness'])
    nm = n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    l.new(tex('normal', 'Non-Color').outputs[0], nm.inputs['Color'])
    l.new(nm.outputs[0], b.inputs['Normal'])
    return m


def slab(name, x0, x1, y0, y1, z, mat, tile=1.2, thick=0.0):
    """A horizontal rectangle (optionally a box) whose top UVs run in metres / tile."""
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    f = bm.faces.new(vs)
    uvl = bm.loops.layers.uv.new('UVMap')
    for loop in f.loops:
        loop[uvl].uv = (loop.vert.co.x / tile, loop.vert.co.y / tile)
    if thick:
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z -= thick
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(mat)
    return o


def box(name, loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    return o


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera(loc, target, lens, dof=None, shift=(0, 0)):
    c = bpy.data.cameras.new('cam')
    c.lens = lens
    c.shift_x, c.shift_y = shift
    c.clip_start = 0.01
    if dof:
        c.dof.use_dof = True
        c.dof.focus_distance = (Vector(target) - Vector(loc)).length
        c.dof.aperture_fstop = dof
    o = link(bpy.data.objects.new('cam', c))
    o.location = loc
    look_at(o, target)
    bpy.context.scene.camera = o
    return o


def spot(loc, target, power, angle=40, blend=0.6, radius=0.6, color=(1.0, 0.953, 0.886)):
    d = bpy.data.lights.new('key', 'SPOT')
    d.energy = power
    d.spot_size = math.radians(angle)
    d.spot_blend = blend
    d.shadow_soft_size = radius
    d.color = color
    o = link(bpy.data.objects.new('key', d))
    o.location = loc
    look_at(o, target)
    return o


def area(loc, target, power, size, color=(0.62, 0.71, 0.82)):
    d = bpy.data.lights.new('fill', 'AREA')
    d.energy = power
    d.size = size
    d.color = color
    o = link(bpy.data.objects.new('fill', d))
    o.location = loc
    look_at(o, target)
    return o


def world():
    w = bpy.data.worlds.new('night')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*NAVY, 1)
    bg.inputs['Strength'].default_value = 0.35
    bpy.context.scene.world = w


HIDE = ('shadow', 'sign', 'poster', 'timetable', 'backpack', 'badge', 'bag', 'beanie', 'cap', 'collar', 'hair',
        'headphones', 'scanner', 'driver', 'mount_')


def kit(name, loc=(0, 0, 0), rot_z=0.0, scale=1.0, keep=()):
    """Import a kit GLB, parent it to an empty, hide shadow planes, signs, posters and unused accessories."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(KIT, name + '.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.parent is None]
    holder = link(bpy.data.objects.new(name + '_at', None))
    for o in root:
        o.parent = holder
    holder.location = loc
    holder.rotation_euler = (0, 0, rot_z)
    holder.scale = (scale, scale, scale)
    for o in new:
        n = o.name.split('.')[0]
        if any(n.startswith(h) for h in HIDE) and n not in keep:
            o.hide_render = True
            o.hide_viewport = True
    return holder, new


def tint(objs, mat_name, color, rough=None, emit=None):
    for o in objs:
        if o.type != 'MESH':
            continue
        for m in o.data.materials:
            if m and m.name.split('.')[0] == mat_name and m.use_nodes:
                b = m.node_tree.nodes.get('Principled BSDF')
                if not b:
                    continue
                if color is not None:
                    for l in list(b.inputs['Base Color'].links):
                        m.node_tree.links.remove(l)
                    b.inputs['Base Color'].default_value = (*color, 1)
                if rough is not None:
                    for l in list(b.inputs['Roughness'].links):
                        m.node_tree.links.remove(l)
                    b.inputs['Roughness'].default_value = rough
                if emit is not None:
                    b.inputs['Emission Strength'].default_value = emit


def figure(loc, rot_z=0.0, scale=1.0, scarf=False):
    """The Reels' game-piece figure: white body, round head, no arms. 'You' wears a yellow scarf."""
    h, objs = kit('person', loc, rot_z, scale, keep=('scarf',) if scarf else ())
    for o in objs:
        if o.name.split('.')[0] == 'scarf' and not scarf:
            o.hide_render = o.hide_viewport = True
    tint(objs, 'body', (0.80, 0.81, 0.82), rough=0.42)
    tint(objs, 'head', (0.80, 0.81, 0.82), rough=0.42)
    tint(objs, 'scarf', YELLOW, rough=0.7)
    return h


def slip(loc, rot_z=0.0, tilt=0.0, curl=1.0):
    """Our generic example slip (80 x 140 mm), the same texture the live front page draws."""
    SW, SH = 0.080, 0.140
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=84, size=1)
    o = bpy.context.active_object
    o.name = 'slip'
    o.scale = (SW, SH, 1)
    bpy.ops.object.transform_apply(scale=True)
    for v in o.data.vertices:
        x, y = v.co.x / SW, v.co.y / SH
        z = curl * 0.004 * (x * 2) ** 2
        z += curl * 0.009 * max(0.0, -y - 0.2) ** 2 * 5
        v.co.z = z + 0.0004
    bpy.ops.object.shade_smooth()
    sol = o.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = 0.00025
    m = bpy.data.materials.new('paper')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(HERE, 'slip_tex.png'), check_existing=True)
    t.interpolation = 'Cubic'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.6
    b.inputs['Sheen Weight'].default_value = 0.25
    b.inputs['Subsurface Weight'].default_value = 0.03
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 6
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 0.08; bu.inputs['Distance'].default_value = 0.0002
    nt.links.new(nz.outputs['Fac'], bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    o.data.materials.append(m)
    o.location = loc
    o.rotation_euler = (math.radians(tilt), 0, math.radians(rot_z))
    return o


def phone_screen(objs):
    img = bpy.data.images.load(os.path.join(HERE, 'phone_screen.png'), check_existing=True)
    for o in objs:
        if o.type != 'MESH':
            continue
        for m in o.data.materials:
            if m and m.name.split('.')[0] == 'screen' and m.use_nodes:
                nt = m.node_tree
                b = nt.nodes.get('Principled BSDF')
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
                for l in list(b.inputs['Emission Color'].links):
                    nt.links.remove(l)
                nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
                nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
                b.inputs['Emission Strength'].default_value = 1.6
                b.inputs['Roughness'].default_value = 0.15


# ---------------------------------------------------------------- the stage
def platform(side=1, edge=1.62, top=0.0, track=True, tactile=True, length=80.0, depth=26.0):
    """Concrete platform on the +Y (side=1) or -Y (side=-1) side of a vehicle running along X.
    edge: distance of the platform edge from the vehicle's centre line. top: platform height."""
    conc = concrete_mat(tint=0.72)
    stone = concrete_mat('edge_stone', tint=1.0)
    y_edge = side * edge
    far = side * (edge + depth)
    y0, y1 = sorted((y_edge + side * 0.35, far))
    slab('platform', -length / 2, length / 2, y0, y1, top, conc, thick=1.4)
    e0, e1 = sorted((y_edge, y_edge + side * 0.35))
    slab('edge', -length / 2, length / 2, e0, e1, top + 0.002, stone, thick=1.4)
    white = mat_principled('edge_line', (0.62, 0.63, 0.64), 0.7)
    w0, w1 = sorted((y_edge + side * 0.12, y_edge + side * 0.20))
    slab('edge_line', -length / 2, length / 2, w0, w1, top + 0.004, white)
    if tactile:
        tm = mat_principled('tactile', (0.36, 0.37, 0.38), 0.62)
        t0, t1 = sorted((y_edge + side * 0.55, y_edge + side * 0.95))
        slab('tactile', -length / 2, length / 2, t0, t1, top + 0.003, tm)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.0125,
                                             location=(-length / 2, t0 + 0.035, top + 0.003))
        d = bpy.context.active_object
        d.scale = (1, 1, 0.42)
        d.data.materials.append(tm)
        a1 = d.modifiers.new('ax', 'ARRAY'); a1.count = int(length / 0.055); a1.use_relative_offset = False
        a1.use_constant_offset = True; a1.constant_offset_displace = (0.055, 0, 0)
        a2 = d.modifiers.new('ay', 'ARRAY'); a2.count = 6; a2.use_relative_offset = False
        a2.use_constant_offset = True; a2.constant_offset_displace = (0.0275, 0.0606 / 0.42 * 0.42, 0)
    if track:
        bed = mat_principled('bed', (0.02, 0.022, 0.026), 0.95)
        slab('bed', -length / 2, length / 2, -12, 12, top - 1.1, bed)
        rail = mat_principled('rail', (0.45, 0.47, 0.5), 0.3, 0.9)
        for y in (-0.7175, 0.7175):
            box('rail', (0, y, top - 1.1 + 0.08), (length, 0.07, 0.16), rail)
        dark = mat_principled('edge_face', (0.03, 0.035, 0.04), 0.9)
        box('edge_face', (0, y_edge - side * 0.002, top - 0.55), (length, 0.004, 1.1), dark)


def road(side=-1, kerb=1.5, top=0.15, length=80.0):
    """A dark road under a bus and a concrete pavement with a kerb on the -Y side."""
    asphalt = mat_principled('asphalt', (0.018, 0.02, 0.024), 0.9)
    slab('road', -length / 2, length / 2, -14, 14, 0.0, asphalt)
    conc = concrete_mat(tint=0.72)
    stone = concrete_mat('kerb', tint=1.0)
    y_k = side * kerb
    y0, y1 = sorted((y_k + side * 0.3, side * (kerb + 24)))
    slab('pavement', -length / 2, length / 2, y0, y1, top, conc, thick=top)
    k0, k1 = sorted((y_k, y_k + side * 0.3))
    slab('kerb', -length / 2, length / 2, k0, k1, top + 0.002, stone, thick=top)


# ---------------------------------------------------------------- shots
# Each shot builds its props and returns a dict of cameras per crop: (loc, target, lens, dof, shift)
# and the key light (loc, target, power). The key is always high on the camera's LEFT (the site's one light).

def shot_dsb():
    # camera at the -X end of the platform looking along it: the train recedes in the RIGHT half, the platform
    # runs off into the dark on the left (room for the page title)
    platform(side=1, edge=1.62)
    h, objs = kit('train', (0, 0, 0), rot_z=math.pi)          # cab end towards the camera
    tint(objs, 'light_cabin', None, emit=2.5)
    figure((-2.6, 2.45, 0), rot_z=math.radians(90), scarf=True)
    key = ((-10, 10, 8.5), (-2.4, 1.2, 1.0), 9000, 30)
    cams = {'wide': ((-17.0, 5.6, 1.6), (-4.2, 0.4, 1.75), 35, None, (0.0, 0)),
            'phone': ((-11.5, 5.4, 1.45), (-3.2, 1.2, 1.45), 30, None, (0, -0.12))}
    return cams, key


def shot_metro():
    platform(side=1, edge=1.5)
    h, objs = kit('metro', (0, 0, 0), rot_z=math.pi)
    tint(objs, 'light_cabin', None, emit=2.5)
    figure((-1.6, 2.35, 0), rot_z=math.radians(90), scarf=True)
    key = ((-9, 9.5, 8), (-1.6, 1.1, 1.0), 8000, 30)
    cams = {'wide': ((-14.0, 5.2, 1.55), (-3.0, 0.4, 1.6), 35, None, (0, 0)),
            'phone': ((-9.5, 5.0, 1.4), (-2.0, 1.1, 1.4), 30, None, (0, -0.12))}
    return cams, key


def shot_movia():
    # the bus comes towards the camera on the right; the pavement runs off on the left
    road(side=-1, kerb=1.55)
    h, objs = kit('bus', (0, 0, 0))
    tint(objs, 'light_cabin', None, emit=2.5)
    tint(objs, 'light_head', None, emit=3.0)
    figure((3.3, -2.55, 0.15), rot_z=math.radians(90), scarf=True)
    key = ((10, -12, 8.5), (3.3, -1.2, 1.0), 9000, 32)
    cams = {'wide': ((15.0, -4.8, 1.6), (2.4, 0.6, 1.6), 38, None, (0, 0)),
            'phone': ((11.0, -5.4, 1.45), (3.4, -0.9, 1.5), 30, None, (0, -0.12))}
    return cams, key


def shot_rejsekort():
    # close on the phone at hand height, the figure behind it, the platform edge and the dark track behind
    platform(side=1, edge=1.62)
    figure((0.0, 3.25, 0), rot_z=math.radians(-110), scarf=True)
    ph, pobjs = kit('phone', (-0.30, 3.85, 1.15), scale=2.6)    # in front of the figure, nearer the camera
    phone_screen(pobjs)
    face = math.atan2(5.6 - 3.85, 1.0 + 0.30)            # direction from the phone to the camera
    ph.rotation_euler = (math.radians(-8), 0, face + math.radians(90))
    key = ((1.8, 8.5, 4.5), (-0.2, 3.6, 1.0), 1800, 26)
    cams = {'wide': ((1.9, 7.9, 1.15), (-0.12, 3.6, 0.85), 40, 5.6, (-0.16, 0)),
            'phone': ((0.9, 5.7, 1.2), (-0.12, 3.6, 0.95), 42, 4.0, (0, -0.08))}
    return cams, key


def shot_om():
    # game-piece scale, as on the front page: a 110 mm figure next to the 140 mm slip
    conc = concrete_mat()
    slab('floor', -6, 6, -6, 6, 0, conc)
    slip((0.0, 0.0, 0), rot_z=-24, curl=1.0)
    figure((0.075, 0.105, 0), rot_z=math.radians(-120), scale=0.068, scarf=True)
    key = ((-0.9, 0.7, 1.1), (0.03, 0.04, 0), 60)
    cams = {'wide': ((0.50, -0.52, 0.36), (0.045, 0.03, 0.035), 55, 6.3, (0, 0)),
            'phone': ((0.36, -0.46, 0.44), (0.03, 0.03, 0.03), 50, 6.3, (0, -0.1))}
    return cams, key


def shot_flow():
    conc = concrete_mat()
    slab('floor', -6, 6, -6, 6, 0, conc)
    slip((0.0, 0.0, 0), rot_z=-14, curl=1.2)
    key = ((-0.9, 0.7, 1.1), (0, 0, 0), 60)
    cams = {'wide': ((0.30, -0.42, 0.42), (0.0, 0.0, 0.0), 70, 8, (0, 0)),
            'phone': ((0.16, -0.30, 0.46), (0.0, 0.0, 0.0), 60, 8, (0, 0))}
    return cams, key


def shot_share():
    conc = concrete_mat()
    slab('floor', -6, 6, -6, 6, 0, conc)
    slip((0.0, 0.0, 0), rot_z=-20, curl=1.1)
    key = ((-0.5, 0.75, 1.1), (0, 0, 0), 45, 14)
    # the slip sits in the right half; the left half stays dark for the headline the cloud adds
    cams = {'share': ((0.26, -0.40, 0.40), (-0.075, 0.0, 0.0), 62, 8, (0, 0))}
    return cams, key


BUILD = {'dsb': shot_dsb, 'metro': shot_metro, 'movia': shot_movia, 'rejsekort': shot_rejsekort,
         'om': shot_om, 'flow': shot_flow, 'share': shot_share}


def render_frame(shot, crop):
    name = f'{shot}-{crop}'
    final = os.path.join(OUT, name + '.png')
    if os.path.exists(final):
        print('skip (done):', name)
        return None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dev = setup_render(*SIZES[crop])
    world()
    cams, key = BUILD[shot]()
    kloc, ktgt, kpow = key[:3]
    kang = key[3] if len(key) > 3 else None
    loc, tgt, lens, dof, shift = cams[crop]
    camera(loc, tgt, lens, dof, shift)
    small = shot in ('om', 'flow', 'share')
    spot(kloc, ktgt, kpow, angle=kang or (55 if small else 48), radius=0.08 if small else 0.8)
    # faint cool fill from above-front so the dark side keeps some shape (not a second key)
    area((loc[0] * 0.6, loc[1] * 0.6, (0.9 if small else 8.0)), tgt, (2.0 if small else 900), (0.6 if small else 8.0))
    sc = bpy.context.scene
    tmp = os.path.join(OUT, name + '.tmp.png')
    sc.render.filepath = tmp
    t = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, final)
    secs = round(time.time() - t, 1)
    print('saved', final, secs, 's', dev)
    return dev, secs


log_path = os.path.join(OUT, 'stills.log.json')
log = json.load(open(log_path)) if os.path.exists(log_path) else {'frames': {}}
status('Rendering stills', sum(os.path.exists(os.path.join(OUT, f'{s}-{c}.png')) for s, c in FRAMES))
for i, (s, c) in enumerate(FRAMES):
    if os.path.exists(os.path.join(OUT, 'STOP')):
        print('STOP file found: ending after the last finished frame')
        status('Stopped', sum(os.path.exists(os.path.join(OUT, f'{a}-{b}.png')) for a, b in FRAMES), 'STOP file')
        break
    r = render_frame(s, c)
    if r:
        dev, secs = r
        DONE_TIMES.append(secs)
        log['frames'][f'{s}-{c}'] = {'device': dev, 'seconds': secs, 'samples': SAMPLES, 'scale': SCALE,
                                     'size': [int(SIZES[c][0] * SCALE), int(SIZES[c][1] * SCALE)], 'at': now()}
        log['blender'] = bpy.app.version_string
        json.dump(log, open(log_path, 'w'), indent=1)
    done = sum(os.path.exists(os.path.join(OUT, f'{a}-{b}.png')) for a, b in FRAMES)
    status('Rendering stills' if done < len(FRAMES) else 'Done', done, f'{s}-{c}')
print('finished in', round(time.time() - T0, 1), 's')
