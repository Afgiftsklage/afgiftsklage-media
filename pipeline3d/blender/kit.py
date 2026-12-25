# pipeline3d/blender/kit.py: the shared 3D kit for Afgiftsklage Reels (Blender 5.3, EEVEE).
# Night street, yellow bus, game-piece figures ("pawns"), inspector uniform, phone with a check-in screen,
# world/render settings, bloom, and the command line (still / anim / track) that every Reel uses.
# Extracted from Reel 1 in 3D (25 Nov 2026). A Reel imports this with `from kit import *` and calls run().
# Everything is posed from a frame-change handler (pose(t)), so there are no keyframes.
import bpy, math, json, sys, os, random, time, traceback
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
DUR = 10.0          # set by configure()
NF = int(round(DUR * FPS))
W = os.getcwd()     # the Reel's folder, set by configure(); out/, frames/ and track.json go here
LOG = {}
S = {}              # scene objects, filled by the Reel's build_scene()
random.seed(7)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["still", "50", "16", "0"]
# look tunables; any 'key=value' argument on the command line overrides one (look=1: the pro look, see look.py + LOOK.md)
K = dict(fog=0.006, lamp=300, world=3.0, exp=0.0, bloom=0.3, bth=2.5, win=1.0, dglow=0.6, dlight=250, spot=2500, sun=2.0, glass=1.0, shl=60, key=1.0, busglow=0.1, navy=0.3, stop=500)
for a in list(argv):
    if '=' in a:
        k, v = a.split('='); K[k] = float(v); argv.remove(a)

def configure(dur, workdir, seed=7):
    """call once from the Reel before building: length in seconds and the Reel's folder"""
    global DUR, NF, W
    DUR = dur; NF = int(round(dur * FPS)); W = workdir; random.seed(seed)

# ---------- helpers ----------
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, u): return a + (b - a) * u
def lerp3(a, b, u): return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))
def rm(t, a, b): return clamp((t - a) / (b - a)) if b != a else (1.0 if t >= a else 0.0)
def eo(u): return 1 - (1 - u) ** 3                      # ease out
def eio(u): return 3 * u * u - 2 * u * u * u            # ease in-out
def eb(u):                                             # ease out with a little overshoot
    c1 = 1.4; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2
def hop(u, h=0.5): return 4 * u * (1 - u) * h

def link(o):
    bpy.context.scene.collection.objects.link(o); return o
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def setp(o, parent):
    if parent is not None: o.parent = parent
    return o
def mat(name, col, rough=0.5, metal=0.0, emit=None, es=0.0, alpha=1.0, objcol=False):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception:
            try: m.blend_method = 'BLEND'
            except Exception: pass
    if objcol:
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        nt.links.new(oi.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(oi.outputs["Color"], b.inputs["Emission Color"])
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = es
        nt.links.new(oi.outputs["Alpha"], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs["Emission Strength"])
    return m
def box(name, size, loc, m, parent=None, bevel=0.0, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel:
        md = o.modifiers.new("bev", "BEVEL"); md.width = bevel; md.segments = 3
        try: md.harden_normals = True
        except Exception: pass
        smooth(o)
    o.data.materials.append(m); setp(o, parent); o.location = loc
    if rot: o.rotation_euler = rot
    return o
def cyl(name, r, depth, loc, m, parent=None, rot=None, verts=24, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth)
    o = bpy.context.object; o.name = name; smooth(o)
    try: bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    except Exception: pass
    o.data.materials.append(m); setp(o, parent); o.location = loc
    if rot: o.rotation_euler = rot
    return o
def sph(name, r, loc, m, parent=None, scale=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=r); o = bpy.context.object; o.name = name; smooth(o)
    o.data.materials.append(m); setp(o, parent); o.location = loc
    if scale: o.scale = scale
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = link(bpy.data.objects.new(name, None)); setp(o, parent); o.location = loc; return o
def light(name, kind, loc, energy, color, parent=None, rot=None, shadow=True, **kw):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    try: d.use_shadow = shadow
    except Exception: pass
    for k, v in kw.items():
        try: setattr(d, k, v)
        except Exception as e: LOG.setdefault("light_attr_err", []).append(f"{k}: {e}")
    o = link(bpy.data.objects.new(name, d)); setp(o, parent); o.location = loc
    if rot: o.rotation_euler = rot
    return o
def aim(o, target):
    o.rotation_euler = (Vector(target) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler(); return o
def dup(o, loc, parent=None, scale=None, rot=None):
    c = o.copy(); link(c); setp(c, parent); c.location = loc
    if scale: c.scale = scale
    if rot: c.rotation_euler = rot
    return c

# ---------- palette ----------
NAVY = srgb('#0e1a28'); YEL = srgb('#f6c419'); RED = srgb('#e0493d'); GRN = srgb('#2fae6e')
M = {}
def make_materials():
    M['road'] = mat('road', (0.018, 0.028, 0.055), 0.26, emit=(0.03, 0.07, 0.2), es=0.4 * K['navy'])
    M['pave'] = mat('pave', (0.04, 0.06, 0.11), 0.55, emit=(0.03, 0.07, 0.2), es=0.5 * K['navy'])
    M['kerb'] = mat('kerb', (0.08, 0.11, 0.18), 0.5)
    M['dash'] = mat('dash', (0.5, 0.52, 0.55), 0.5)
    M['bus'] = mat('bus', srgb('#f2b90f'), 0.34, emit=srgb('#f2b90f'), es=K['busglow'])
    M['busroof'] = mat('busroof', srgb('#c99508'), 0.4)
    M['dark'] = mat('dark', (0.012, 0.014, 0.02), 0.45)
    M['tyre'] = mat('tyre', (0.008, 0.008, 0.01), 0.7)
    M['hub'] = mat('hub', (0.45, 0.47, 0.5), 0.35, 0.6)
    M['glass'] = mat('glass', (0.01, 0.015, 0.025), 0.08, emit=(1.0, 0.5, 0.14), es=0.6 * K['glass'])
    M['glass2'] = mat('glass2', (0.01, 0.015, 0.025), 0.05, emit=(1.0, 0.62, 0.25), es=0.1)
    M['door'] = mat('door', (0.015, 0.02, 0.03), 0.08, emit=(1.0, 0.5, 0.14), es=0.5 * K['glass'])
    M['doorglow'] = mat('doorglow', (0.03, 0.02, 0.012), 0.6, emit=(1.0, 0.48, 0.14), es=K['dglow'])
    M['amber'] = mat('amber', (1, 0.5, 0.05), 0.5, emit=(1.0, 0.5, 0.06), es=10)
    M['head'] = mat('headl', (1, 1, 1), 0.3, emit=(1.0, 0.93, 0.78), es=45)
    M['tail'] = mat('tail', (1, 0.05, 0.03), 0.3, emit=(1.0, 0.06, 0.03), es=14)
    M['lamp'] = mat('lampm', (1, 1, 1), 0.3, emit=(1.0, 0.78, 0.45), es=38)
    M['metal'] = mat('metal', (0.06, 0.075, 0.1), 0.4, 0.7)
    M['shelterglass'] = mat('sglass', (0.25, 0.4, 0.55), 0.05, alpha=0.22)
    M['strip'] = mat('strip', (1, 1, 1), 0.3, emit=(1.0, 0.86, 0.62), es=16)
    M['sign'] = mat('sign', srgb('#f6c419'), 0.4, emit=srgb('#f6c419'), es=2.2)
    M['bld'] = [mat('bld%d' % i, c, 0.8, emit=(c[0] * 0.9, c[1] * 1.3, c[2] * 1.9), es=K['navy']) for i, c in enumerate([(0.03, 0.05, 0.10), (0.04, 0.055, 0.11), (0.035, 0.06, 0.12), (0.05, 0.05, 0.10)])]
    M['winA'] = mat('winA', (1, 0.8, 0.5), 0.5, emit=(1.0, 0.52, 0.14), es=1.3 * K['win'])
    M['winB'] = mat('winB', (0.7, 0.85, 1), 0.5, emit=(0.45, 0.7, 1.0), es=1.0 * K['win'])
    M['winoff'] = mat('winoff', (0.015, 0.02, 0.03), 0.1)
    M['tree'] = mat('tree', (0.02, 0.07, 0.06), 0.8, emit=(0.01, 0.05, 0.05), es=0.5)
    M['sky'] = mat('sky', (0, 0, 0), 1.0, emit=(0.02, 0.05, 0.14), es=0.45)
    M['trunk'] = mat('trunk', (0.04, 0.03, 0.025), 0.8)
    M['you'] = mat('you', srgb('#f3f1ec'), 0.45, emit=srgb('#f3f1ec'), es=0.22)
    M['rdot'] = mat('rdot', (0.2, 0.6, 1), 0.3, emit=(0.25, 0.6, 1.0), es=6)
    M['scarf'] = mat('scarf', srgb('#f6c419'), 0.5, emit=srgb('#f6c419'), es=0.6)
    M['pB'] = mat('pB', srgb('#5f7fa8'), 0.5, emit=srgb('#5f7fa8'), es=0.25); M['pC'] = mat('pC', srgb('#4aa39a'), 0.5, emit=srgb('#4aa39a'), es=0.25)
    M['pD'] = mat('pD', srgb('#b98bb0'), 0.5, emit=srgb('#b98bb0'), es=0.25); M['pE'] = mat('pE', srgb('#8d99a8'), 0.5, emit=srgb('#8d99a8'), es=0.25)
    M['red'] = mat('redp', srgb('#e0493d'), 0.45, emit=srgb('#e0493d'), es=0.25)
    M['uni'] = mat('uni', srgb('#22386a'), 0.55, emit=srgb('#22386a'), es=0.45)
    M['cap'] = mat('cap', srgb('#1a2b52'), 0.5, emit=srgb('#1a2b52'), es=0.45)
    M['skin'] = mat('skin', srgb('#ecd6bd'), 0.5, emit=srgb('#ecd6bd'), es=0.2)
    M['band'] = mat('band', srgb('#e0493d'), 0.45, emit=srgb('#e0493d'), es=0.5)
    M['phone'] = mat('phone', (0.01, 0.012, 0.016), 0.25)
    M['screen'] = mat('screen', (1, 1, 1), 0.3, objcol=True, es=7)
    M['token'] = mat('token', (1, 1, 1), 0.5, objcol=True, es=3.2)
    M['seat'] = mat('seat', srgb('#2b5fa6'), 0.6)
    M['floor'] = mat('floor', (0.05, 0.06, 0.08), 0.35)
    M['inwall'] = mat('inwall', srgb('#d9dee4'), 0.5)
    M['pole'] = mat('pole', srgb('#f6c419'), 0.3, 0.3)
    M['paper'] = mat('paper', (0.95, 0.94, 0.9), 0.6, emit=(1, 0.97, 0.9), es=1.1)
    M['crowdfloor'] = mat('crowdfloor', (0.012, 0.016, 0.024), 0.16)

# ---------- street ----------
STOP = Vector((2.85, -4.3, 0.15))          # where "you" wait; bus front door stops at x = 2.85
LANE_Y = -1.75
OBJ = {}
def build_street():
    box('road', (260, 7, 0.2), (30, 0, -0.1), M['road'])
    box('paveN', (260, 6, 0.3), (30, -6.5, 0.0), M['pave'])
    box('kerbN', (260, 0.25, 0.32), (30, -3.6, 0.0), M['kerb'])
    box('paveF', (260, 4, 0.3), (30, 5.5, 0.0), M['pave'])
    box('kerbF', (260, 0.25, 0.32), (30, 3.6, 0.0), M['kerb'])
    box('ground', (400, 400, 0.2), (30, 0, -0.25), M['road'])
    box('sky', (600, 1, 200), (30, 45, 60), M['sky'])
    d = box('dash', (2.2, 0.16, 0.02), (-70, 0, 0.012), M['dash'])
    for i in range(1, 36): dup(d, (-70 + i * 5.5, 0, 0.012))
    # bus stop marking on the road + yellow kerb line at the stop
    box('stopline', (11, 0.14, 0.02), (0.5, -3.3, 0.012), M['sign'])
    # stop pole with sign
    cyl('pole', 0.06, 3.1, (4.6, -4.0, 1.7), M['metal'])
    box('stopsign', (0.06, 0.62, 0.62), (4.6, -4.0, 3.05), M['sign'], bevel=0.05)
    # shelter (left of the pawn), open towards the road
    sx, sy = -3.2, -6.0
    box('sh_roof', (3.6, 1.7, 0.1), (sx, sy, 2.55), M['metal'], bevel=0.03)
    box('sh_strip', (3.2, 0.12, 0.05), (sx, sy + 0.3, 2.48), M['strip'])
    for dx in (-1.7, 1.7): cyl('sh_post', 0.05, 2.5, (sx + dx, sy - 0.75, 1.25), M['metal'])
    box('sh_glass', (3.4, 0.04, 2.0), (sx, sy - 0.78, 1.35), M['shelterglass'])
    box('sh_bench', (2.2, 0.45, 0.1), (sx, sy - 0.4, 0.62), M['metal'], bevel=0.03)
    light('sh_light', 'AREA', (sx, sy + 0.2, 2.42), K['shl'], (1.0, 0.84, 0.6), shadow=True, size=2.6)
    aim(light('stop_key', 'SPOT', (4.2, -5.6, 5.4), K['stop'], (1.0, 0.82, 0.55), spot_size=1.0, spot_blend=0.8, shadow_soft_size=0.4), (2.9, -3.9, 0.8))
    # street lamps: near side every 16 m, far side offset
    def lamp(x, y, flip):
        cyl('lp', 0.07, 5.4, (x, y, 2.85), M['metal'])
        box('lp_arm', (0.08, 1.3, 0.08), (x, y + flip * 0.6, 5.5), M['metal'])
        box('lp_head', (0.5, 0.3, 0.07), (x, y + flip * 1.2, 5.44), M['lamp'])
        light('lpl', 'POINT', (x, y + flip * 1.2, 5.25), K['lamp'], (1.0, 0.76, 0.42), shadow=True, shadow_soft_size=0.25)
    for x in (-39, -23, -7, 9, 25, 41, 57, 73): lamp(x, -4.6, 1)
    for x in (-31, -15, 1, 17, 33, 49, 65): lamp(x, 4.6, -1)
    # far side: buildings with lit windows, trees
    wA = box('wA', (0.7, 0.06, 0.95), (0, 0, -50), M['winA']); wB = box('wB', (0.7, 0.06, 0.95), (0, 0, -50), M['winB']); wO = box('wO', (0.7, 0.06, 0.95), (0, 0, -50), M['winoff'])
    x = -62.0
    while x < 110:
        w = random.choice((7.0, 8.5, 10.0)); h = random.choice((7.5, 9.5, 11.5, 13.5)); dp = 6.0
        box('bld', (w, dp, h), (x + w / 2, 10.6, h / 2), random.choice(M['bld']))
        cols = int(w // 2.1); rows = int((h - 1.6) // 2.3)
        for ci in range(cols):
            for ri in range(rows):
                r = random.random(); src = wA if r < 0.42 else (wB if r < 0.52 else wO)
                dup(src, (x + (ci + 0.5) * (w / cols), 10.6 - dp / 2 - 0.02, 2.2 + ri * 2.3))
        x += w + random.choice((0.0, 0.0, 1.2))
    tr = cyl('trunk', 0.14, 2.2, (0, 0, -50), M['trunk']); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.5); cr = bpy.context.object; cr.data.materials.append(M['tree']); cr.location = (0, 0, -50)
    for x in (-27, -11, 5, 21, 37, 53, 69, -43):
        dup(tr, (x, 5.6, 1.25)); dup(cr, (x, 5.6, 3.3), scale=(1, 1, random.uniform(0.9, 1.25)), rot=(0, 0, random.random() * 3))
    S['ntrees'] = []
    for x in (-13, 14, 30): 
        S['ntrees'].append((dup(tr, (x, -8.2, 1.25)), (1, 1, 1))); S['ntrees'].append((dup(cr, (x, -8.2, 3.3), scale=(1.1, 1.1, 1.2), rot=(0, 0, random.random() * 3)), (1.1, 1.1, 1.2)))
    if K.get('look', 0) >= 1 and K.get('glbstop', 0) >= 1:   # our GLB stop: BUS plate, timetable, glass shelter (look.py)
        import look; look.glb_stop()
    if K.get('streetx', 0) >= 1:   # opt-in: a real shelter, street furniture, lamps and city fronts (streets.py, STREETS.md)
        import streets; streets.upgrade()

# ---------- bus ----------
def build_bus(name):
    if K.get('look', 0) >= 1 and K.get('glbbus', 0) >= 1:   # our GLB bus with a real cabin (look.py)
        import look; return look.glb_bus(name)
    B = {}
    root = empty(name, (0, LANE_Y, 0)); body = empty(name + '_body', (0, 0, 0), root)
    B['root'], B['body'] = root, body
    box('b_shell', (8.0, 2.4, 2.2), (0, 0, 1.8), M['bus'], body, bevel=0.16)
    box('b_skirt', (7.96, 2.36, 0.5), (0, 0, 0.62), M['dark'], body, bevel=0.05)
    box('b_roof', (5.0, 1.5, 0.16), (-0.6, 0, 2.95), M['busroof'], body, bevel=0.05)
    for sy in (-1, 1): box('b_win', (7.3, 0.05, 0.85), (-0.15, sy * 1.2, 2.15), M['glass'], body)
    for sy in (-1, 1):
        for mx in (-3.3, -2.25, -1.25, 0.25, 1.3, 2.2): box('b_mul', (0.09, 0.07, 0.87), (mx, sy * 1.21, 2.15), M['dark'], body)
        for hx, hz in ((-2.9, 2.02), (-1.9, 2.07), (0.85, 2.0), (1.65, 2.06)):
            sph('b_sil', 0.2, (hx, sy * 1.23, hz), M['dark'], body, scale=(1, 0.06, 1))
            box('b_sil2', (0.5, 0.02, 0.24), (hx, sy * 1.23, 1.84), M['dark'], body)
    box('b_ws', (0.05, 2.0, 1.05), (4.0, 0, 2.05), M['glass2'], body)
    box('b_rw', (0.05, 2.0, 0.8), (-4.0, 0, 2.15), M['glass2'], body)
    box('b_dest', (0.06, 1.5, 0.2), (4.01, 0, 2.74), M['amber'], body)
    box('b_dest2', (1.3, 0.06, 0.18), (1.2, -1.21, 2.74), M['amber'], body)
    for sy in (-0.82, 0.82):
        sph('b_hl', 0.15, (4.0, sy, 0.98), M['head'], body, scale=(0.4, 1, 1))
        light('b_spot', 'SPOT', (4.1, sy, 0.98), K['spot'], (1.0, 0.92, 0.76), body, rot=(0, math.radians(-82), 0), spot_size=1.15, spot_blend=0.7, shadow_soft_size=0.12)
        box('b_tl', (0.05, 0.32, 0.14), (-4.01, sy, 1.05), M['tail'], body)
    B['wheels'] = []
    for wx in (2.6, -2.6):
        for wy in (1.02, -1.02):
            we = empty('wh', (wx, wy, 0.5), root)
            cyl('tyre', 0.5, 0.34, (0, 0, 0), M['tyre'], we, rot=(math.pi / 2, 0, 0))
            cyl('hub', 0.24, 0.36, (0, 0, 0), M['hub'], we, rot=(math.pi / 2, 0, 0))
            box('spoke', (0.36, 0.37, 0.09), (0, 0, 0), M['dark'], we)
            B['wheels'].append(we)
    B['doors'] = []
    for cx, w in ((2.85, 1.2), (-0.5, 1.4)):
        box('d_glow', (w, 0.04, 2.0), (cx, -1.215, 1.6), M['doorglow'], body)
        box('d_step', (w, 0.02, 0.24), (cx, -1.25, 0.72), M['dark'], body); box('d_rail', (0.045, 0.02, 1.5), (cx + w / 2 - 0.16, -1.25, 1.6), M['pole'], body)
        box('d_reader', (0.16, 0.02, 0.26), (cx - w / 2 + 0.2, -1.25, 1.55), M['dark'], body); box('d_rdot', (0.07, 0.02, 0.07), (cx - w / 2 + 0.2, -1.262, 1.6), M['rdot'], body)
        l = box('d_l', (w / 2, 0.05, 2.0), (cx - w / 4, -1.30, 1.6), M['dark'], body)
        r = box('d_r', (w / 2, 0.05, 2.0), (cx + w / 4, -1.30, 1.6), M['dark'], body)
        for lf in (l, r): box('d_pane', (w / 2 - 0.14, 0.02, 1.45), (0, -0.02, 0.15), M['door'], lf)
        dl = light('d_light', 'SPOT', (cx, -1.35, 2.45), 0, (1.0, 0.78, 0.48), body, rot=(math.radians(-50), 0, 0), spot_size=1.7, spot_blend=0.9, shadow_soft_size=0.3)
        B['doors'].append((l, r, dl, cx, w))
    light('b_under', 'AREA', (0, 0, 0.3), 60, (1.0, 0.8, 0.5), body, rot=(0, 0, 0), size=5, shadow=False)
    return B

def pose_bus(B, x, wheel_dist, pitch=0.0, dz=0.0, door=0.0, door2=None):
    if B.get('glb'):
        import look; return look.pose_glb_bus(B, x, wheel_dist, pitch, dz, door, door2)
    B['root'].location = (x, LANE_Y, 0)
    B['body'].rotation_euler = (0, pitch, 0); B['body'].location = (0, 0, dz)
    for we in B['wheels']: we.rotation_euler = (0, wheel_dist / 0.5, 0)
    for i, (l, r, dl, cx, w) in enumerate(B['doors']):
        o = door if (i == 0 or door2 is None) else door2
        l.location.x = cx - w / 4 - o * (w / 2 - 0.03); r.location.x = cx + w / 4 + o * (w / 2 - 0.03)
        dl.data.energy = K['dlight'] * o
    if B.get('kneel'):                          # busx.kneel(B, m): the door side lowered (opt-in, busx=1; see busx.py)
        import busx; busx.pose(B, door, door2)

# ---------- pawns ----------
def build_pawn(name, m, scarf=False, phone=False, h=1.0):
    P = {}
    root = empty(name); P['root'] = root
    body = empty(name + '_b', (0, 0, 0), root); P['body'] = body
    cy_ = cyl('pw_body', 0.38, 1.08 * h, (0, 0, 0.54 * h), m, body, r2=0.17, verts=32)
    P['head'] = sph('pw_head', 0.27, (0, 0, 1.08 * h + 0.2), m, body)
    P['mesh'] = [cy_, P['head']]
    if scarf:
        bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.075, major_segments=28, minor_segments=10)
        t = bpy.context.object; smooth(t); t.data.materials.append(M['scarf']); t.parent = body; t.location = (0, 0, 1.0 * h); P['mesh'].append(t)
    if phone:
        ph = empty(name + '_ph', (0.55, 0, 1.0), body); ph.rotation_euler = (0, 0.3, 0); P['ph'] = ph
        box('ph_body', (0.05, 0.38, 0.68), (0, 0, 0), M['phone'], ph, bevel=0.02)
        sc = box('ph_screen', (0.012, 0.33, 0.62), (-0.026, 0, 0), M['screen'], ph); sc.color = (0.5, 0.6, 0.8, 0.3); P['screen'] = sc
        P['plight'] = light(name + '_pl', 'POINT', (-0.22, 0, 0.05), 12, (0.6, 0.75, 1.0), ph, shadow=False, shadow_soft_size=0.1)
    return P

def dress_inspector(P):
    b = P['body']; P['head'].data.materials[0] = M['skin']
    def rr(z): return 0.38 - 0.21 * (z / 1.08)
    cyl('cap_crown', 0.262, 0.15, (0, 0, 1.49), M['cap'], b, verts=32)
    cyl('cap_band', 0.268, 0.055, (0, 0, 1.445), M['band'], b, verts=32)
    tp = cyl('cap_top', 0.33, 0.06, (-0.02, 0, 1.59), M['cap'], b, verts=32); tp.rotation_euler = (0, 0.12, 0)
    vz = cyl('cap_visor', 0.21, 0.028, (0.2, 0, 1.415), M['dark'], b, verts=32); vz.rotation_euler = (0, 0.22, 0); vz.scale = (0.95, 1.15, 1)
    box('cap_badge', (0.02, 0.085, 0.07), (0.268, 0, 1.515), M['scarf'], b)
    for z in (0.86, 0.66, 0.46): sph('uni_btn', 0.032, (rr(z) + 0.004, 0, z), M['scarf'], b)
    for (mr, mi, z, m_) in ((0.175, 0.05, 1.045, M['you']), (rr(0.3) + 0.004, 0.032, 0.3, M['dark'])):
        bpy.ops.mesh.primitive_torus_add(major_radius=mr, minor_radius=mi, major_segments=32, minor_segments=10)
        t_ = bpy.context.object; smooth(t_); t_.data.materials.append(m_); t_.parent = b; t_.location = (0, 0, z)
    box('uni_buckle', (0.03, 0.09, 0.07), (rr(0.3) + 0.03, 0, 0.3), M['scarf'], b)
    for sy in (-1, 1): box('uni_ep', (0.1, 0.07, 0.025), (0, sy * 0.17, 1.075), M['scarf'], b)

def pose_pawn(P, loc, face=0.0, bob=0.0, tilt=0.0, vis=1.0, squash=0.0):
    P['root'].location = loc; P['root'].rotation_euler = (0, 0, face)
    s = max(vis, 0.0001)
    P['root'].scale = (s, s, s)
    P['body'].location = (0, 0, bob); P['body'].rotation_euler = (0, tilt, 0)
    P['body'].scale = (1 + squash * 0.5, 1 + squash * 0.5, 1 - squash)

IDLE = (0.42, 0.5, 0.66, 0.35); WAIT = (0.30, 0.55, 1.0, 1.0); OKC = (0.16, 0.9, 0.45, 1.15)
def pose_phone(P, state, t):
    if 'screen' not in P: return
    if state == 'idle': c = IDLE; lc = (0.6, 0.72, 1.0); e = 8
    elif state == 'wait':
        k = 0.78 + 0.22 * math.sin(t * 7.0); c = (WAIT[0], WAIT[1], WAIT[2], WAIT[3] * k); lc = (0.45, 0.65, 1.0); e = 34 * k
    else: c = OKC; lc = (0.3, 1.0, 0.55); e = 46
    P['screen'].color = c; P['plight'].data.color = lc; P['plight'].data.energy = e

# ---------- base scene: camera, world, moon, render settings ----------
def build_base(mblur=True):
    """clears the file, makes materials, the street, the camera, world haze and EEVEE settings; returns the camera"""
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    make_materials()
    build_street()
    cd = bpy.data.cameras.new('cam'); cam = link(bpy.data.objects.new('cam', cd)); sc.camera = cam; S['cam'] = cam
    cd.sensor_width = 36; cd.dof.use_dof = True; cd.clip_start = 0.1; cd.clip_end = 600
    try: cd.dof.aperture_blades = 0
    except Exception: pass
    # world: deep blue ambient + a little haze
    w = sc.world or bpy.data.worlds.new('W'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; bg = nt.nodes.get('Background'); bg.inputs[0].default_value = (0.016, 0.04, 0.13, 1); bg.inputs[1].default_value = K['world']
    try:
        out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
        vol = nt.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (0.55, 0.7, 1.0, 1); vol.inputs['Density'].default_value = K['fog']
        nt.links.new(vol.outputs[0], out.inputs['Volume'])
    except Exception as e: LOG['vol_err'] = str(e)
    light('moon', 'SUN', (0, 0, 30), K['sun'], (0.5, 0.65, 1.0), rot=(math.radians(50), 0, math.radians(140)), angle=0.2)
    sc.render.engine = 'BLENDER_EEVEE'; ee = sc.eevee
    try: ee.use_raytracing = True
    except Exception as e: LOG['rt_err'] = str(e)
    for k, v in (('volumetric_end', 180.0), ('volumetric_tile_size', '8'), ('volumetric_samples', 48), ('use_volumetric_shadows', True), ('bokeh_max_size', 60.0)):
        try: setattr(ee, k, v)
        except Exception as e: LOG.setdefault('ee_err', []).append(f'{k}: {e}')
    try: sc.view_settings.view_transform = 'AgX'
    except Exception as e: LOG['vt_err'] = str(e)
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e:
        LOG['look_err'] = str(e)
    sc.view_settings.exposure = K['exp']
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
    try:
        sc.render.use_motion_blur = mblur; sc.render.motion_blur_shutter = 0.35
        sc.render.motion_blur_position = 'START'   # shutter opens on the frame, so a cut never smears into the next shot
    except Exception as e: LOG['mb_err'] = str(e)
    if K.get('look', 0) >= 1:   # the pro look (look.py, approved 7 Dec 2026): Cycles, real materials, city photo
        import look; look.enable(sc)
    return cam

def aim_camera(cam, loc, target, lens, fstop, focus, t, shake=1.0, bob=0.0):
    """places the camera with a little hand-held noise"""
    loc = Vector(loc); loc += Vector((noise(t, 1, 0.035 * shake), noise(t, 2, 0.035 * shake), noise(t, 3, 0.025 * shake)))
    tgv = Vector(target) + Vector((noise(t, 4, 0.03 * shake), noise(t, 5, 0.03 * shake), noise(t, 6, 0.02 * shake)))
    loc.z += 0.7 * bob; tgv.z += 0.7 * bob
    cam.location = loc; cam.rotation_euler = (tgv - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens; cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = max(0.3, (Vector(focus) - loc).length)
    # a dive ends 3.5 to 5 cm from a sheet or a screen; the near clip (10 cm) cut it away there: a black or grey frame at the
    # cut (Reel 24 f693, Reel 26 f475, 24 Dec 2026). Never further out than half way to the target; from 20 cm on, as it was
    if abs(cam.data.clip_start - cam.get('near_set', -1.0)) > 1e-6: cam['near_base'] = cam.data.clip_start      # the video's own value
    cam.data.clip_start = min(cam['near_base'], max(0.01, 0.5 * (tgv - loc).length)); cam['near_set'] = cam.data.clip_start

def noise(t, seed, amp):
    return amp * (math.sin(t * 1.3 + seed) * 0.6 + math.sin(t * 2.9 + seed * 2.1) * 0.3 + math.sin(t * 5.3 + seed * 0.7) * 0.1)

def setup_glare():
    """bloom on the lights, in the compositor; logs what it finds so the API can be checked.
    With look=1 this is where the pro look finishes the scene (kit.run and lkit.run_long both call it after building)."""
    sc = bpy.context.scene
    if K.get('look', 0) >= 1:
        import look; look.finish(sc); return
    try:
        ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
        ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
        LOG['glare_inputs'] = [(i.name, i.type) for i in gl.inputs]
        LOG['glare_props'] = [p.identifier for p in gl.bl_rna.properties if p.identifier not in ('rna_type',)][-14:]
        for name, val in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', K['bth']), ('Strength', K['bloom']), ('Size', 0.55), ('Saturation', 1.0)):
            try: gl.inputs[name].default_value = val
            except Exception as e: LOG.setdefault('glare_set_err', []).append(f'{name}: {e}')
        try: gl.glare_type = 'BLOOM'
        except Exception: pass
        ng.links.new(rl.outputs[0], gl.inputs[0]); ng.links.new(gl.outputs[0], go.inputs[0])
        sc.compositing_node_group = ng
        try: sc.render.use_compositing = True
        except Exception: pass
        LOG['glare'] = 'on'
    except Exception:
        LOG['glare_exc'] = traceback.format_exc()

# ---------- shots ----------
def shot_frames(shots, sid):
    for s, a, b in shots:
        if s == sid: return int(round(a * FPS)), int(round(b * FPS)) - 1
def snap(t):
    """the frame a cut time is seen on, as seconds (see cam.snap: camera and set must change on the same frame)"""
    return int(round(t * FPS)) / FPS
def shot_at(shots, t):
    f = int(math.floor(t * FPS + 1e-6))
    for s, a, b in shots:
        if int(round(a * FPS)) <= f <= int(round(b * FPS)) - 1: return s, a, b
    return shots[-1]

def track(shots, points, extra=None):
    """screen positions (0..1, y down) of the points the Remotion overlay attaches to, for every frame.
    points() returns {name: world position} for the current frame."""
    sc = bpy.context.scene; cam = S['cam']; out = {'fps': FPS, 'frames': NF, 'shots': shots, 'pts': {}}
    if extra: out.update(extra)
    def scr(p):
        v = world_to_camera_view(sc, cam, Vector(p)); return [round(v.x, 5), round(1 - v.y, 5), round(v.z, 3)]
    for f in range(NF):
        sc.frame_set(f, subframe=0.175); bpy.context.view_layer.update()   # middle of the shutter
        for n, p in points().items(): out['pts'].setdefault(n, []).append(scr(p))
    json.dump(out, open(W + '/track.json', 'w'))

# ---------- command line ----------
def run(build_scene, pose, shots, points=None, track_extra=None):
    """blender -b --python <reel>/shots.py -- still <res%> <samples> t1 t2 ...   test stills (frames/st_<t>.jpg)
       blender -b --python <reel>/shots.py -- anim <res%> <samples> all|s01 s02  shots to out/sNN.mp4
       blender -b --python <reel>/shots.py -- track                               track.json for Remotion
       extra flags: nomb (no motion blur), noglare, key=value (look tunables in K)"""
    mode = argv[0]; mblur = True
    for a in list(argv):
        if a == 'nomb': mblur = False; argv.remove(a)
        if a == 'noglare': argv.remove(a); LOG['glare'] = 'off'
    try:
        os.makedirs(W + '/out', exist_ok=True); os.makedirs(W + '/frames', exist_ok=True)
        t0 = time.time(); build_scene(mblur); LOG['build_s'] = round(time.time() - t0, 2); LOG['objects'] = len(bpy.data.objects)
        bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
        sc = bpy.context.scene
        if mode == 'track':
            track(shots, points, track_extra() if track_extra else None)
        else:
            sc.render.resolution_percentage = int(argv[1]); sc.eevee.taa_render_samples = int(argv[2])
            if LOG.get('glare') != 'off' or K.get('look', 0) >= 1: setup_glare()
            if mode == 'still':
                sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
                LOG['stills'] = {}
                for ts in argv[3:]:
                    f = int(round(float(ts) * FPS)); sc.frame_set(f)
                    sc.render.filepath = W + '/frames/st_%s.jpg' % ts
                    t1 = time.time(); bpy.ops.render.render(write_still=True); LOG['stills'][ts] = round(time.time() - t1, 2)
            elif mode == 'anim':
                ids = [s[0] for s in shots] if argv[3] == 'all' else argv[3:]
                try: sc.render.image_settings.media_type = 'VIDEO'
                except Exception as e: LOG['media_err'] = str(e)
                sc.render.image_settings.file_format = 'FFMPEG'
                ff = sc.render.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'PERC_LOSSLESS'; ff.ffmpeg_preset = 'GOOD'; ff.gopsize = 12; ff.audio_codec = 'NONE'
                LOG['shots'] = {}
                for sid in ids:
                    a, b = shot_frames(shots, sid); sc.frame_start, sc.frame_end = a, b
                    sc.render.filepath = W + '/out/%s.mp4' % sid
                    t1 = time.time(); bpy.ops.render.render(animation=True)
                    LOG['shots'][sid] = [b - a + 1, round(time.time() - t1, 1)]
                    json.dump(LOG, open(W + '/progress.json', 'w'), indent=1)
    except Exception:
        LOG['EXC'] = traceback.format_exc()
    json.dump(LOG, open(W + '/log_%s.json' % mode, 'w'), indent=1)
    if LOG.get('EXC'):      # a failed run must not look like a finished one (it used to exit 0 with the error only in the log)
        print('RUN FAILED (%s)' % mode); print(LOG['EXC']); sys.exit(1)
