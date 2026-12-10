# pipeline3d/longform/lf.py: shared Blender parts for the long-form videos (English + Danish), 16:9.
# Built on pipeline3d/blender/kit.py (materials, pawns, bus, glare, run). Look and direction follow Reels 1-17:
# soft light, depth of field, bloom, close-ups, warm accents in a cool set. Z is up. Pawns face +X at face = 0.
#
#   base16x9()                 empty scene, camera, world, EEVEE settings at 1920x1080 (no street)
#   Tex: png(name, w, h, draw) textures drawn with PIL in the brand font (slips, tickets, phone screens)
#   build_station(o)           Reel 16's underground metro platform with a real door-and-interior metro train
#   build_machine(o)/pose_machine   Reel 16's ticket machine: lit sign, screen, card reader, slot, tray, tickets
#   walk(t, t0, pts, ...)      waypoint walk: hop, squash, lean, heading follows the path (to the door, step in, turn)
#   build_hand_phone()/pose_close_phone   over-the-shoulder phone: in her hand, facing her eyes, thumb on it
import bpy, math, os
from mathutils import Vector, Matrix, Euler, Quaternion
import kit
from kit import M, S, K, LOG, mat, box, cyl, sph, empty, light, aim, dup, srgb, clamp, lerp, rm, eo, eio, eb, hop

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'archivo.ttf')
YEL = srgb('#f6c419'); AMBER = (1.0, 0.55, 0.12); COOL = srgb('#7fd3e0'); WIN = srgb('#35c27a'); LOSE = srgb('#e0493d')

# ------------------------------------------------------------------ base scene, 16:9
def base16x9(mblur=True, world=(0.012, 0.022, 0.04), wstr=1.0, fog=0.004):
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    kit.make_materials(); extra_materials()
    cd = bpy.data.cameras.new('cam'); cam = kit.link(bpy.data.objects.new('cam', cd)); sc.camera = cam; S['cam'] = cam
    cd.sensor_width = 36; cd.dof.use_dof = True; cd.clip_start = 0.03; cd.clip_end = 900
    try: cd.dof.aperture_blades = 0
    except Exception: pass
    w = sc.world or bpy.data.worlds.new('W'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; bg = nt.nodes.get('Background'); bg.inputs[0].default_value = (*world, 1); bg.inputs[1].default_value = wstr
    try:
        out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
        vol = nt.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (0.6, 0.75, 1.0, 1); vol.inputs['Density'].default_value = fog
        nt.links.new(vol.outputs[0], out.inputs['Volume'])
    except Exception as e: LOG['vol_err'] = str(e)
    sc.render.engine = 'BLENDER_EEVEE'; ee = sc.eevee
    try: ee.use_raytracing = True
    except Exception: pass
    for k_, v in (('volumetric_end', 120.0), ('volumetric_tile_size', '8'), ('volumetric_samples', 48), ('use_volumetric_shadows', True), ('bokeh_max_size', 80.0)):
        try: setattr(ee, k_, v)
        except Exception: pass
    try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = K['exp']
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.render.fps = kit.FPS; sc.frame_start = 0; sc.frame_end = kit.NF - 1
    try: sc.render.use_motion_blur = mblur; sc.render.motion_blur_shutter = 0.35; sc.render.motion_blur_position = 'START'
    except Exception: pass
    return cam

def extra_materials():
    M['stfloor'] = mat('stfloor', srgb('#2a343a'), 0.3, 0.25)
    M['stwall'] = mat('stwall', srgb('#1d2a30'), 0.5, 0.1)
    M['stceil'] = mat('stceil', srgb('#10171b'), 0.9)
    M['pillar'] = mat('pillar', srgb('#2c3a41'), 0.5, 0.1)
    M['edge'] = mat('edge', srgb('#b8962a'), 0.6, emit=srgb('#b8962a'), es=0.15)
    M['coolstrip'] = mat('coolstrip', (1, 1, 1), 0.3, emit=COOL, es=14)
    M['warmstrip'] = mat('warmstrip', (1, 1, 1), 0.3, emit=(1.0, 0.86, 0.62), es=10)
    M['trainbody'] = mat('trainbody', srgb('#c4cbc9'), 0.32, 0.25)
    M['trainstripe'] = mat('trainstripe', srgb('#1d8f86'), 0.4, emit=srgb('#2fd0c0'), es=1.2)
    M['traindoor'] = mat('traindoor', srgb('#30414a'), 0.35, 0.3)
    M['trainwin'] = mat('trainwin', (0.02, 0.015, 0.01), 0.08, emit=(1.0, 0.85, 0.62), es=2.2)
    M['interior'] = mat('interior', srgb('#d9d2c2'), 0.6, emit=(1.0, 0.88, 0.7), es=0.1)
    M['infloor'] = mat('infloor', srgb('#3b4a50'), 0.45)
    M['bench'] = mat('benchm', srgb('#2b7f88'), 0.75)
    M['inpole'] = mat('inpole', srgb('#c8d0d3'), 0.22, 0.85)
    M['mbody'] = mat('mbody', srgb('#1c252a'), 0.42, 0.35)
    M['mface'] = mat('mface', srgb('#28343a'), 0.48, 0.3)
    M['msteel'] = mat('msteel', srgb('#3b484f'), 0.35, 0.6)
    M['black'] = mat('blackm', (0.004, 0.006, 0.008), 0.3)
    M['traylight'] = mat('traylight', (0.13, 0.1, 0.05), 0.5, emit=AMBER, es=1.0)
    M['greenled'] = mat('greenled', (0, 0, 0), 0.4, emit=WIN, es=8)
    M['case'] = mat('case', YEL, 0.42, emit=YEL, es=0.15)
    M['skinhand'] = mat('skinhand', srgb('#f3f1ec'), 0.5, emit=srgb('#f3f1ec'), es=0.22)
    M['desk'] = mat('desk', srgb('#161e24'), 0.55, 0.2)
    # Reel 16 pawns: glossy, warm palette, a little self-light so they read in the dark
    for k_, h in (('gYou', '#f3efe6'), ('gLav', '#a9a3e6'), ('gCoral', '#f08b6e'), ('gCream', '#efe0b8'), ('gYel', '#eec25a'), ('gTeal', '#4fb3a6'), ('gBlue', '#6f8fc4')):
        M[k_] = mat(k_, srgb(h), 0.26, emit=srgb(h), es=0.06)
    M['trglass'] = mat('trglass', (0.03, 0.05, 0.06), 0.05, alpha=0.28)

# ------------------------------------------------------------------ textures (PIL), loaded as images
TEXDIR = None
def png(name, w, h, draw):
    """draw(img, d, F) with PIL; F(size, weight=800, width=100) returns the brand font. Returns a bpy image."""
    global TEXDIR
    TEXDIR = TEXDIR or os.path.join(kit.W, 'tex'); os.makedirs(TEXDIR, exist_ok=True)
    p = os.path.join(TEXDIR, name + '.png')
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:          # Blender's own Python (the PC) has no PIL: use the committed PNG
        im = bpy.data.images.load(p, check_existing=True); im.name = name + '.png'; return im
    def F(size, weight=800, width=100):
        f = ImageFont.truetype(FONT, size)
        try: f.set_variation_by_axes([weight, width])
        except Exception: pass
        return f
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img); draw(img, d, F)
    img.save(p)
    im = bpy.data.images.get(name + '.png')
    if im: im.reload()
    else: im = bpy.data.images.load(p); im.name = name + '.png'
    return im

def tex_mat(name, img, emit=0.0, rough=0.7, alpha=False):
    """a material showing an image; emit > 0 makes it glow (screens), paper uses ~0.3 to stay readable in the dark"""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF'); ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if emit:
        nt.links.new(ti.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    if alpha:
        nt.links.new(ti.outputs['Alpha'], b.inputs['Alpha'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    m['tex_node'] = ti.name
    return m

def set_image(m, img):
    m.node_tree.nodes[m['tex_node']].image = img

def plane(name, w, h, loc, m, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co = Vector((v.co.x * w, v.co.y * h, 0))
    o.data.materials.append(m)
    if parent is not None: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o

def card(name, w, h, loc, m, parent=None, rot=(0, 0, 0), thick=0.004):
    """paper with a printed face on top (+Z) and plain paper edges"""
    o = box(name, (w, h, thick), loc, M['paper'], parent, rot=rot)
    o.data.materials.append(m)
    for p in o.data.polygons:
        if p.normal.z > 0.9: p.material_index = 1
    # UVs for the top face: map x,y to 0..1
    uv = o.data.uv_layers.active or o.data.uv_layers.new()
    for p in o.data.polygons:
        for li in p.loop_indices:
            v = o.data.vertices[o.data.loops[li].vertex_index].co
            uv.data[li].uv = (v.x / w + 0.5, v.y / h + 0.5)
    return o

# ------------------------------------------------------------------ walking (same maths as Reel 17's stepOn, generalised)
def ang_lerp(a, b, k):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi; return a + d * k

def walk(t, t0, pts, speed=1.3, face0=None, face1=None, hop_h=0.16):
    """pts: (x, y) or (x, y, floor z). Returns dict(loc, face, bob, squash, tilt, k, t1, moving)."""
    P = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in pts]
    segs = [math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]) for i in range(1, len(P))]
    total = max(1e-6, sum(segs)); t1 = t0 + total / speed + 0.25
    k = rm(t, t0, t1); e = eio(k)
    def at(d):
        d = clamp(d, 0, total); i = 0
        while i < len(segs) - 1 and d > segs[i]: d -= segs[i]; i += 1
        f = d / segs[i] if segs[i] else 0; a, b = P[i], P[i + 1]
        return (lerp(a[0], b[0], f), lerp(a[1], b[1], f), lerp(a[2], b[2], f))
    d = e * total; x, y, z = at(d)
    first = math.atan2(P[1][1] - P[0][1], P[1][0] - P[0][0]); last = math.atan2(P[-1][1] - P[-2][1], P[-1][0] - P[-2][0])
    if k <= 0: face = ang_lerp(face0 if face0 is not None else first, first, eio(rm(t, t0 - 0.35, t0)))
    elif k >= 1: face = ang_lerp(last, face1 if face1 is not None else last, eio(rm(t, t1, t1 + 0.45)))
    else:
        a = at(d - 0.18); b = at(d + 0.18); face = math.atan2(b[1] - a[1], b[0] - a[0])
    n = max(2, round(total / 0.42)); moving = 0 < k < 1
    h = 0.0
    if moving:
        u = (k * n) % 1.0; h = math.sin(math.pi * u) ** 2   # smooth at each footfall (4u(1-u) had a cusp: a bounce every step)
    ramp = min(1.0, k * n, (1 - k) * n) if moving else 0.0         # squash and lean fade in over the first step and out over the last (no snap)
    return dict(loc=Vector((x, y, z)), face=face, bob=h * hop_h, squash=(1 - h) * 0.07 * ramp, tilt=0.12 * eio(clamp(ramp)), k=k, t1=t1, moving=moving,
                dist=d, ramp=ramp)     # dist + ramp: real people's walk (hum_en.py) locks its phase to the distance walked

def metro_in(frm, door_x, inside=None, plat_y=0.0):
    """platform -> in front of the door -> doorway (step up 6 cm) -> inside; the train's platform side is at y = plat_y - 0.25"""
    ix, iy = inside if inside else (door_x + 0.6, plat_y - 1.45)
    return [(frm[0], frm[1], 0), (door_x + (frm[0] - door_x) * 0.15, plat_y + 0.95, 0), (door_x, plat_y + 0.3, 0), (door_x, plat_y - 0.55, 0.06), (ix, iy, 0.06)]

def pose_walker(P, w, offset=(0, 0, 0), vis=1.0):
    kit.pose_pawn(P, w['loc'] + Vector(offset), face=w['face'], bob=w['bob'], tilt=w['tilt'], squash=w['squash'], vis=vis)

# ------------------------------------------------------------------ the underground station + metro train (Reel 16 look)
ST = {}
def build_station(o=(0, 0, 0), length=60):
    """platform floor z = 0, edge along X at y = 0 (platform towards +y), train on the track at y < 0.
       Doors at x = DOORS (train frame); the train group moves along X (pose_train)."""
    O = Vector(o); root = empty('station', O); ST['root'] = root
    box('st_floor', (length, 14, 0.2), (0, 7, -0.1), M['stfloor'], root)
    box('st_edge', (length, 0.22, 0.012), (0, 0.11, 0.006), M['edge'], root)
    box('st_tact', (length, 0.4, 0.008), (0, 0.55, 0.004), M['mface'], root)
    box('st_pit', (length, 4.2, 1.0), (0, -2.1, -0.75), M['black'], root)
    box('st_wallF', (length, 0.3, 5.2), (0, -4.6, 2.3), M['stwall'], root)
    box('st_warmline', (length, 0.04, 0.1), (0, -4.43, 1.6), M['warmstrip'], root)
    box('st_wallB', (length, 0.3, 5.2), (0, 14.0, 2.3), M['stwall'], root)
    box('st_ceil', (length, 19, 0.2), (0, 4.7, 4.5), M['stceil'], root)
    for ex in (-length / 2, length / 2):     # tunnel mouths at both ends: dark, with a faint warm light far inside
        box('st_end', (0.3, 14, 5.2), (ex, 7.3, 2.3), M['stwall'], root); box('st_tunnel', (0.3, 4.6, 5.2), (ex + (1 if ex > 0 else -1) * 6, -2.4, 2.3), M['black'], root)
    for x in range(-int(length / 2) + 4, int(length / 2), 9): box('pillar', (0.8, 0.8, 4.4), (x + 2.2, 4.4, 2.2), M['pillar'], root, bevel=0.04)
    for yy in (-1.3, 2.6, 6.4, 10.0):
        for x in range(-int(length / 2) + 2, int(length / 2), 5):
            box('strip', (2.6, 0.14, 0.05), (x + (1.6 if yy < 0 else 0), yy, 4.37), M['coolstrip'], root)
    light('st_key', 'AREA', (2.0, 4.0, 4.2), 380, (0.82, 0.94, 1.0), root, shadow=True, size=5.0)
    light('st_fillL', 'POINT', (-6, 2.0, 3.4), 260, COOL, root, shadow=False)
    light('st_fillR', 'POINT', (7, 1.0, 3.4), 260, COOL, root, shadow=False)
    ST['train'] = build_train(root)
    return root

DOORS = (-9.2, -4.6, 0.0, 4.6, 9.2)          # door centres in the train's own frame
def build_train(parent, cars_len=28.0):
    """a metro train with real door openings and a lit interior a pawn can walk into. Platform side at y = -0.25."""
    T = {}; root = empty('train', (0, 0, 0), parent); T['root'] = root
    yS, yF, W = -0.25, -2.95, 2.7; yc = (yS + yF) / 2
    box('tr_floor', (cars_len, W, 0.1), (0, yc, 0.01), M['infloor'], root)
    box('tr_under', (cars_len, W, 0.5), (0, yc, -0.3), M['dark'], root)
    box('tr_far', (cars_len, 0.08, 3.0), (0, yF, 1.55), M['trainbody'], root)
    box('tr_farin', (cars_len, 0.02, 2.2), (0, yF + 0.05, 1.25), M['interior'], root)
    box('tr_roof', (cars_len, W + 0.1, 0.25), (0, yc, 3.05), M['trainbody'], root, bevel=0.08)
    box('tr_ceilin', (cars_len, W - 0.1, 0.02), (0, yc, 2.6), M['interior'], root)
    # platform side: panels between the doors, a window band, the stripe
    xs = [-cars_len / 2] + [d for dc in DOORS for d in (dc - 0.75, dc + 0.75)] + [cars_len / 2]
    for i in range(0, len(xs), 2):
        a, b = xs[i], xs[i + 1]; w = b - a; c = (a + b) / 2
        if w > 1.5:
            box('tr_panelLo', (w, 0.08, 1.37), (c, yS, 0.735), M['trainbody'], root)
            box('tr_panelHi', (w, 0.08, 0.77), (c, yS, 2.665), M['trainbody'], root)
            for ex in (a + 0.15, b - 0.15): box('tr_post', (0.3, 0.08, 0.86), (ex, yS, 1.85), M['trainbody'], root)
            box('tr_win', (w - 0.6, 0.015, 0.86), (c, yS, 1.85), M['trglass'], root)
        else:
            box('tr_panel', (w, 0.08, 3.0), (c, yS, 1.55), M['trainbody'], root)
        box('tr_stripe', (w, 0.02, 0.07), (c, yS + 0.05, 1.12), M['trainstripe'], root)
    for dc in DOORS:
        box('tr_lintel', (1.5, 0.08, 0.85), (dc, yS, 2.62), M['trainbody'], root)
    T['leaves'] = []
    for dc in DOORS:
        for sgn in (-1, 1):
            lf = box('tr_leaf', (0.74, 0.05, 2.1), (dc + sgn * 0.375, yS + 0.06, 1.12), M['traindoor'], root)
            box('tr_leafwin', (0.44, 0.02, 0.9), (0, 0.03, 0.4), M['trglass'], lf)
            T['leaves'].append((lf, dc, sgn))
    for x in range(-12, 13, 4):
        box('tr_lamp', (2.2, 0.25, 0.03), (x, yc, 2.58), M['warmstrip'], root)
        light('tr_in', 'POINT', (x, yc, 2.3), 60, (1.0, 0.9, 0.72), root, shadow=False)
    for x in range(-12, 13, 3):
        box('tr_bench', (2.0, 0.5, 0.12), (x + 1.2, yF + 0.35, 0.45), M['bench'], root)
        box('tr_back', (2.0, 0.1, 0.5), (x + 1.2, yF + 0.12, 0.75), M['bench'], root)
    for dc in DOORS:
        for dx in (-1.0, 1.0): cyl('tr_pole', 0.025, 2.55, (dc + dx, yc + 0.3, 1.3), M['inpole'], root)
    return T

def pose_train(x, doors_open):
    T = ST['train']; T['root'].location.x = x
    for lf, dc, sgn in T['leaves']: lf.location.x = dc + sgn * (0.375 + 0.72 * eio(clamp(doors_open)))

# ------------------------------------------------------------------ the ticket machine (Reel 16), front faces +y
MC = {}
def ticket_img():
    def draw(img, d, F):
        d.rounded_rectangle((0, 0, 1023, 569), 18, fill=(250, 247, 238, 255))
        d.rectangle((0, 0, 1023, 96), fill=(31, 181, 164, 255)); d.text((40, 20), 'SINGLE TICKET', font=F(52, 850), fill=(4, 22, 27, 255))
        d.text((40, 130), '1 ADULT', font=F(120, 900), fill=(17, 22, 27, 255))
        d.text((40, 290), '2 zones  ·  valid 75 min', font=F(46, 650), fill=(75, 85, 96, 255))
        d.text((40, 360), 'Valid for one person', font=F(46, 650), fill=(75, 85, 96, 255))
        for i in range(9):
            for j in range(9):
                if (i * 7 + j * 13 + i * j) % 3: d.rectangle((760 + i * 24, 300 + j * 24, 781 + i * 24, 321 + j * 24), fill=(17, 22, 27, 255))
        d.text((40, 470), '18:22', font=F(52, 800), fill=(17, 22, 27, 255))
    return png('ticket', 1024, 570, draw)

def screen_img(name, title, lines, accent=(246, 196, 25)):
    def draw(img, d, F):
        d.rectangle((0, 0, 799, 599), fill=(8, 26, 32, 255)); d.rectangle((0, 0, 799, 90), fill=(31, 181, 164, 255))
        d.text((30, 18), title, font=F(54, 850), fill=(4, 22, 27, 255))
        for i, (a, b, hi) in enumerate(lines):
            y = 130 + i * 150; d.rounded_rectangle((26, y, 774, y + 126), 18, fill=accent + (255,) if hi else (23, 63, 74, 255))
            col = (17, 22, 27, 255) if hi else (232, 244, 246, 255)
            d.text((56, y + 14), a, font=F(54, 850), fill=col); d.text((56, y + 76), b, font=F(36, 600), fill=col)
    return png(name, 800, 600, draw)

def build_machine(o=(0, 0, 0), face=0.0, parent=None):
    """Reel 16's machine: free-standing, lit sign, tilted screen, card reader, slot, open tray. Origin at the floor, front +y."""
    root = empty('machine', o, parent); root.rotation_euler = (0, 0, face); MC['root'] = root
    box('m_body', (1.0, 0.55, 2.0), (0, 0, 1.0), M['mbody'], root, bevel=0.03)
    box('m_face', (0.9, 0.012, 1.72), (0, 0.278, 1.02), M['mface'], root)
    sign = png('msign', 800, 200, lambda img, d, F: (d.rectangle((0, 0, 799, 199), fill=(246, 196, 25, 255)), d.text((400, 100), 'TICKETS', font=F(120, 900, 110), fill=(17, 22, 27, 255), anchor='mm')))
    plane('m_sign', 0.8, 0.2, (0, 0.29, 1.84), tex_mat('m_signm', sign, emit=3.0), root, rot=(math.pi / 2, 0, math.pi))
    box('m_hood', (0.7, 0.03, 0.54), (0, 0.287, 1.36), M['black'], root, rot=(math.radians(-6), 0, 0))
    MC['scr_idle'] = screen_img('mscr_idle', 'TICKETS', [('Single ticket', '1 adult · 2 zones', True), ('Day pass', '24 hours', False), ('City Pass', 'zones 1-4', False)])
    MC['scr_print'] = screen_img('mscr_print', 'PRINTING', [('Printing ticket', 'please take your ticket', True), ('', '', False), ('', '', False)], accent=(224, 73, 61))
    MC['scr_mat'] = tex_mat('m_scrm', MC['scr_idle'], emit=2.2)
    plane('m_screen', 0.62, 0.465, (0, 0.335, 1.36), MC['scr_mat'], root, rot=(math.pi / 2 - math.radians(6), 0, math.pi))
    light('m_scrlight', 'POINT', (0, 0.9, 1.0), 12, AMBER, root, shadow=False)
    box('m_reader', (0.15, 0.07, 0.2), (-0.33, 0.31, 0.99), M['black'], root, bevel=0.01)
    box('m_led', (0.1, 0.004, 0.012), (-0.33, 0.348, 1.06), M['greenled'], root)
    for i in range(12): box('m_key', (0.06, 0.012, 0.04), (0.22 + (i % 3) * 0.075 - 0.075, 0.29, 1.08 - (i // 3) * 0.055), M['msteel'], root)
    box('m_slot', (0.3, 0.02, 0.018), (0, 0.29, 0.985), M['black'], root)
    MC['traymat'] = mat('m_traylightm', (0.13, 0.1, 0.05), 0.5, emit=AMBER, es=1.0)
    box('m_traylight', (0.5, 0.016, 0.026), (0, 0.292, 0.915), MC['traymat'], root)
    MC['traylamp'] = light('m_traylamp', 'POINT', (0, 0.5, 0.88), 8, AMBER, root, shadow=False, shadow_soft_size=0.05)
    box('m_tray', (0.62, 0.3, 0.03), (0, 0.42, 0.735), M['msteel'], root)
    for sx in (-0.31, 0.31): box('m_trayside', (0.025, 0.3, 0.1), (sx, 0.42, 0.785), M['msteel'], root)
    box('m_traylip', (0.645, 0.025, 0.074), (0, 0.572, 0.772), M['msteel'], root)
    tm = tex_mat('ticketm', ticket_img(), emit=0.25, rough=0.85)
    MC['tickets'] = [card('m_ticket%d' % i, 0.21, 0.117, (0, 0, -50), tm, root) for i in range(5)]
    return root

SLOT = Vector((0, 0.30, 0.985)); TRAY = Vector((0, 0.42, 0.76))
def ticket_rest(i):
    import random as _r; r = _r.Random(i * 7 + 3)
    return Vector((-0.16 + i * 0.075 + (r.random() - 0.5) * 0.02, TRAY.y + (r.random() - 0.5) * 0.05, TRAY.z + 0.004 + i * 0.0045)), (r.random() - 0.5) * 0.7 + (i - 2) * 0.1

def pose_machine(t, printed, taken=(), light_k=0.0, printing=False, take_to=None):
    """printed[i] = 0..1 progress of ticket i (out of the slot, tips, drops into the tray with one small bounce);
       taken[i] = 0..1 lifts ticket i out of the tray towards take_to (a local point), then hides it."""
    for i, tk in enumerate(MC['tickets']):
        k = printed[i] if i < len(printed) else 0.0; lift = taken[i] if i < len(taken) else 0.0
        if k <= 0 or lift >= 1: tk.location = (0, 0, -50); continue
        rest, yaw = ticket_rest(i); out = min(1, k / 0.45); fall = max(0, (k - 0.45) / 0.55)
        b = (fall / 0.72) ** 2 if fall < 0.72 else 1 - 0.14 * math.sin((fall - 0.72) / 0.28 * math.pi)
        x = rest.x * (out * 0.3 + b * 0.7); z = SLOT.z - 0.02 * out + (rest.z - SLOT.z + 0.02) * b
        y = SLOT.y + 0.03 + out * 0.07 + (rest.y - SLOT.y - 0.1) * b
        rx = math.pi / 2 - 0.25 * out - (math.pi / 2 - 0.25) * min(1, fall * 1.3)
        p = Vector((x, y, z))
        if lift > 0 and take_to is not None: p = p.lerp(Vector(take_to), eio(lift)); rx = lerp(rx, math.pi / 2, eio(lift))
        tk.location = p; tk.rotation_euler = (rx, 0, math.pi + yaw * min(1, fall * 1.3))
    blink = (0.5 + 0.5 * math.sin(t * 18)) if printing else 0.0
    e = 1.0 + light_k * 6 + blink * 5
    MC['traymat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = e
    MC['traylamp'].data.energy = 6 + light_k * 30 + blink * 25
    set_image(MC['scr_mat'], MC['scr_print'] if printing else MC['scr_idle'])

# ------------------------------------------------------------------ the phone in her hand, over her shoulder
PH = {}
def build_hand_phone(screens):
    """screens: dict name -> bpy image (drawn with png()). A phone (real proportions x 1.5, like the Reels), a fist, a thumb."""
    root = empty('handphone', (0, 0, -50)); PH['root'] = root
    box('hp_body', (0.105, 0.012, 0.215), (0, 0, 0), M['phone'], root, bevel=0.012)
    PH['mat'] = tex_mat('hp_screenm', list(screens.values())[0], emit=2.6, rough=0.25)
    plane('hp_screen', 0.096, 0.203, (0, -0.0065, 0), PH['mat'], root, rot=(math.pi / 2, 0, 0))
    PH['screens'] = screens
    # Mads's hand from the Hand pose studio (hand.py), scaled to this phone: palm on the back, fingers round her left
    # edge, thumb on her right edge. Studio frame (x thickness, screen -x) -> this phone (y thickness, screen -y).
    import hand
    k = 0.105 / hand.PHONE[1]; PH['k'] = k; PH['rot'] = Matrix.Rotation(math.pi / 2, 3, 'Z')
    objs, HP = hand.build('hp', root, M['skinhand'], rot=PH['rot'], k=k, phT=0.012 / k, phW=0.105 / k,
                          names={'palm': 'hp_fist', 'finger': 'hp_fist', 'wrist': 'hp_fist'}, thumb=False)
    PH['fist'] = objs[0]; PH['hp'] = HP
    PH['wrist'] = PH['rot'] @ (HP['wrist'] * k)
    th = HP['thumb']; PH['thumb_rest'] = [PH['rot'] @ (q * k) for q in th['pts']]; PH['thumb_r'] = [r * k for r in th['r']]
    PH['thumb_len'] = th['len'] * k
    PH['thumb'] = [sph('hp_thumb', r, (0, 0, 0), M['skinhand'], root) for r in PH['thumb_r']]
    PH['thumb_seg'] = [cyl('hp_thumb', PH['thumb_r'][i], 1.0, (0, 0, 0), M['skinhand'], root, verts=14, r2=PH['thumb_r'][i + 1]) for i in range(2)]
    pose_thumb(0.0)
    H = hand.HAND
    PH['arm'] = cyl('hp_arm', H['foR'] * k, 1.0, (0, 0, -50), M['skinhand'], None, r2=H['wrR'] * k)
    PH['glow'] = light('hp_glow', 'POINT', (0, -0.25, 0), 3, (0.85, 0.92, 1.0), root, shadow=False, shadow_soft_size=0.08)
    # the glow lights her face only: never seen in the glass (with the phone square to the camera its reflection was a
    # white blob over the screen text)
    PH['glow'].data.specular_factor = 0.0
    try: PH['glow'].visible_glossy = False
    except Exception: pass
    return root

def pose_thumb(press, press_at=(0.03, -0.03)):
    """thumb from its rest pose on her right edge to the glass at press_at (x, z) and back (press 0..1)"""
    import hand
    r0, m0, t0 = PH['thumb_rest']
    tip = t0.lerp(Vector((press_at[0], -(0.006 + PH['thumb_r'][2] + 0.0008), press_at[1])), clamp(press))
    # the middle joint swings round her right edge onto the glass, so the thumb wraps the edge instead of cutting it
    # (out past the edge first, then over the glass); the button is pressed on its right half, nearest her thumb
    rm_ = PH['thumb_r'][1]; c = Vector((r0.x + 0.014, -(0.006 + rm_ + 0.001), (m0.z + tip.z) / 2))
    mid = m0.lerp(c, clamp(press * 1.6))
    for o, q in zip(PH['thumb'], (r0, mid, tip)): o.location = q
    hand.place(PH['thumb_seg'][0], r0, mid); hand.place(PH['thumb_seg'][1], mid, tip)

def close_rig(who_loc, face, side=1.0):
    """camera just above and beside her head, the phone in front of her chest facing her eyes"""
    fw = Vector((math.cos(face), math.sin(face), 0)); rt = Vector((math.sin(face), -math.cos(face), 0)) * side
    head = Vector(who_loc) + Vector((0, 0, 1.3))
    eye = head + rt * 0.85 - fw * 0.42 + Vector((0, 0, 0.5))   # far enough out that her head stays at the frame edge
    phone = head + fw * 0.52 + rt * 0.14 + Vector((0, 0, -0.26))
    target = phone + fw * 0.15 - rt * 0.17 + Vector((0, 0, -0.06))   # phone right of centre: titles and chips live on the left
    return eye, target, phone, head

def pose_close_phone(who_loc, face, up, t, screen=None, side=1.0, press=0.0, press_at=(0.03, -0.03), square=0.75):
    """places the phone (hidden when up = 0). Returns (eye, target, phone) for the camera."""
    eye, target, phone, head = close_rig(who_loc, face, side)
    r = PH['root']
    if up <= 0.001: r.location = (0, 0, -50); PH['arm'].location = (0, 0, -50); return eye, target, phone
    raise_ = (1 - eo(clamp(up))) * 0.22
    p = phone + Vector((math.sin(t * 1.3) * 0.004, 0, math.sin(t * 1.7 + 1) * 0.004 - raise_))
    # Mads 10 Dec (replaces 2 Dec "faces her eyes"): whenever a screen is shown, the viewer must read it easily, never
    # tilted down or away; a slight natural tilt toward her looks better than dead square (his correction the same day).
    # So the phone faces a point 75 % of the way from her eyes to this rig's camera point (not the live camera, so it
    # never swivels with a camera move; the ots push-in runs along the rig line). square=0 is the old 'faces her eyes'.
    look = (head + Vector((0, 0, 0.04))).lerp(eye, float(square))
    q = (p - look).to_track_quat('Y', 'Z')
    r.location = p; r.rotation_euler = q.to_euler()
    if screen: set_image(PH['mat'], PH['screens'][screen])
    # thumb: rests on her right edge, press (0..1) brings it onto the button in the lower middle of the screen
    k = math.sin(clamp(press) * math.pi) if press < 1 else 0.0
    pose_thumb(k, press_at)
    # forearm from just below her shoulder to the fist
    fw = Vector((math.cos(face), math.sin(face), 0)); rt = Vector((math.sin(face), -math.cos(face), 0)) * side
    bpy.context.view_layer.update()
    # the wrist sits just below the phone's bottom edge (-0.1075), so the forearm never crosses the phone
    fist = r.matrix_world @ PH['wrist']; sh = head + rt * 0.16 + fw * 0.12 + Vector((0, 0, -0.42))
    a = PH['arm']; d = fist - sh; a.location = (sh + fist) / 2; a.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); a.scale = (1, 1, d.length)
    return eye, target, phone
