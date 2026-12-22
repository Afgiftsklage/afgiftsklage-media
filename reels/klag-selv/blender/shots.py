# reels/klag-selv/blender/shots.py: Reel "Klag selv" ("Kan jeg ikke bare klage selv?", script v2, Mads yes
# 21 Dec 2026: "Could you prioritize the sales video?") as Blender plates in the pro look (pipeline3d/blender/LOOK.md:
# Cycles, real materials, real people from pipeline3d/humans, the GLB bus with its real cabin, Megascans pavement on the PC).
# The case picture: a Movia bus, 1.000 kr. (adult rate), the card reader didn't work ("Ingen gyldig rejse" on the slip).
# Built from Reel 22 (the bus's rear bench, the inspector, the scanner, the printed slip) and the launch showcase
# (her phone in her left hand, real taps with her right index finger, the over-the-shoulder POV). New: the 253 decisions
# as a grid of slips in a dark space (6 wins light up; her slip glides past them).
# ONE PICTURE: her yellow slip. Frame one: the scanner on her card; it prints, the slip goes to her hand; it lies on her
# lap under the phone; it is the slip that meets the 253; it is on her lap at the end.
# The clock: ../remotion/src/timeline.json (tools/timeline.py, from the edited voice vo/vo.json). Remotion draws the
# captions, cards and end card on top of the plate.
# CAMERA (pipeline3d/blender/CAMERA.md): one move per shot, a cut only for a new place or time, no whip.
#   ~/bpyenv/bin/python shots.py -- camcheck                       (cloud, no render: the bus and grid cameras)
#   ~/bpyenv/bin/python shots.py -- still 20 8 scan@1.0 flow@24.6   (cloud test stills, CPU Cycles)
#   ~/bpyenv/bin/python shots.py -- check 10 1 all                  (hands vs what they hold, joint ranges)
#   blender -b --python shots.py -- seqmb 100 256 all               (PC final)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'blender'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props'))
from lkit import *
import lkit, cam
import human, props, limits, face
from mathutils import Matrix
if os.environ.get('AFK_ALIVE'): human.ALIVE = float(os.environ['AFK_ALIVE'])   # cloud dry runs only
# her left thumb wraps the phone's near edge only onto the bezel and the screen's outer 2 mm (showcase rule, 11 Dec)
human.WRAP = dict(human.WRAP, inset=0.0015, deep=0.0055)
HERE = _D
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1).items(): kit.K.setdefault(k_, v_)

# ---------- the clock ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
C = _T['cues']
DUR = _T['duration']
SEGT = [(s['id'], s['start'], s['end']) for s in _T['shots']]
SPAN = {sid: (a, b) for sid, a, b in SEGT}
TL.update(_T)
TL['shot_list'] = SEGT
TL['layout'] = {s: 'reel' for s, a, b in SEGT}
kit.configure(dur=DUR, workdir=HERE, seed=28)
tex_dir(os.path.join(HERE, 'tex'))
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in SEGT}
_SEGJ = {'fps': FPS, 'frames': int(round(DUR * FPS)), 'segments': [[sid, int(round(a * FPS)), int(round(b * FPS))] for sid, a, b in SEGT]}
try:
    _p = os.path.join(HERE, 'segments.json')
    if not os.path.exists(_p) or json.load(open(_p)) != _SEGJ: json.dump(_SEGJ, open(_p, 'w'), indent=1)
except Exception: pass
PLACE = {'scan': 'bus', 'form': 'phone', 'site': 'phone', 'flow': 'phone', 'grid': 'grid', 'match': 'grid', 'end': 'bus'}

# ---------- the bus (Reel 22's rear bench) ----------
BY = kit.LANE_Y
def bl(x, y, z): return Vector((x, BY + y, z))
def W(x, y, z): return (x, BY + y, z)
FLOOR = 0.40
SEAT_Z = 0.96
SEAT_X = -6.12
SEAT_Y0 = -0.82                                         # her seat: the door side of the rear bench
FACE_FRONT = 0.0; FACE_REAR = math.radians(180)
TINY = (1e-4, 1e-4, 1e-4)
FIGS = []
def pulse_(t, t0, w=0.5): return math.sin(math.pi * rm(t, t0, t0 + w)) if t0 <= t <= t0 + w else 0.0

def alpha_mat(key, strength=1.0):
    name = 'ta_%s_%.2f' % (key, strength)
    if name in IMG: return IMG[name]
    img = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True)
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], bs.inputs['Base Color']); nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color'])
    nt.links.new(ti.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Emission Strength'].default_value = strength; bs.inputs['Roughness'].default_value = 0.4
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m['afk_pro'] = 1; IMG[name] = m
    return m

ROW_SHIFT = 0.25
def glass_tint():
    """Reel 22: the bus glass lets ~55-60 % through, so the rear window reads as a window, not a mirror"""
    m = bpy.data.materials.get('bus_glass')
    if m is None or not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = (0.55, 0.6, 0.6, 1)
def seat_room():
    """Reel 22: the seat row in front of the rear bench moves 25 cm forward (legroom for real people)"""
    I = S['bus'].get('parts', {}).get('interior')
    if I is None: return
    import bmesh
    bpy.context.view_layer.update()
    mw = I.matrix_world; inv = mw.inverted().to_3x3()
    bm = bmesh.new(); bm.from_mesh(I.data); bm.verts.ensure_lookup_table()
    seen = set(); moved = 0; d = inv @ Vector((ROW_SHIFT, 0, 0))
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; ids = []; seen.add(v.index)
        while stack:
            a = stack.pop(); ids.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); stack.append(b)
        cs = [mw @ a.co for a in ids]
        lo = [min(c[k] for c in cs) for k in range(3)]; hi = [max(c[k] for c in cs) for k in range(3)]
        ylo, yhi = lo[1] - BY, hi[1] - BY
        if lo[0] > -5.99 and hi[0] < -5.40 and lo[2] > 0.385 and hi[2] < 1.50 and min(abs(ylo), abs(yhi)) > 0.27 and max(abs(ylo), abs(yhi)) < 1.215 and ylo * yhi > 0:
            for a in ids: a.co += d
            moved += 1
    bm.to_mesh(I.data); bm.free(); I.data.update()
    LOG['seat_room'] = moved

# ---------- the grid place: 253 slips on a dark wall, far from the street ----------
GO = Vector((0.0, 400.0, 40.0))                       # grid centre (world); the street never shows (black backdrop)
COLS, ROWS = 11, 23                                   # 11 x 23 = 253 decisions (Aug 2025 - Oct 2026, 6 won)
GW, GH = 0.30, 0.42                                   # one slip
DX, DZ = 0.40, 0.46                                   # spacing
WINS = [(2, 3), (8, 6), (4, 10), (9, 14), (1, 17), (6, 20)]   # (col, row) of the 6 wins: spread out, none at the centre
def cell(c, r):
    """world centre of slip (col, row); the wall faces -y (towards the camera)"""
    return GO + Vector(((c - (COLS - 1) / 2) * DX, 0.0, ((ROWS - 1) / 2 - r) * DZ))
NEAR = [(4, 11), (6, 11), (5, 10), (5, 12), (3, 11), (7, 11), (4, 10), (6, 12), (3, 12), (7, 10)]   # cases like hers (round her slip's spot)
HER_GRID = cell(5, 11) + Vector((0, -0.45, 0))        # her slip floats 45 cm in front of the centre slip

def build_grid():
    look_mat = lambda k, s: tex_mat(k, s)
    G = {'slips': {}, 'wins': {}, 'glow': {}}
    # black backdrop + floor far below (nothing of the city shows)
    bpy.ops.mesh.primitive_plane_add(size=1); bd = bpy.context.object; bd.name = 'grid_backdrop'
    bd.scale = (60, 60, 1); bd.location = GO + Vector((0, 0.6, 0)); bd.rotation_euler = (math.radians(90), 0, 0)
    bd.data.materials.append(mat('grid_back', srgb('#06080c'), 0.85))
    # 6 printed variants (company, amount, reason, stamp angle); real paper: 1 mm thick, a slight curl, rough, faint
    # emission only so the dark space can dim the losers when the six light up (Mads 21 Dec: the flat slips looked weird)
    bases = {}
    def paperize(o):
        sd = o.modifiers.new('curl', 'SIMPLE_DEFORM'); sd.deform_method = 'BEND'; sd.deform_axis = 'X'; sd.angle = math.radians(9)
        so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.001; so.offset = -1.0
        m = o.material_slots[0].material; b = m.node_tree.nodes.get('Principled BSDF'); nt = m.node_tree
        b.inputs['Roughness'].default_value = 0.82
        try: b.inputs['Specular IOR Level'].default_value = 0.35
        except Exception: pass
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0
        bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.08
        nt.links.new(nz.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    def make_base(key, nm):
        o = img_plane(nm, GW, GH, key, None, (0, 0, 0), (math.radians(90), 0, 0), strength=0.3)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
        bm.to_mesh(o.data); bm.free(); o.data.update()
        paperize(o)
        if 'tex' in o: del o['tex']
        return o
    G['lose_mats'] = []
    for r in range(ROWS):
        for c in range(COLS):
            win = (c, r) in WINS
            rnd = random.Random(c * 97 + r * 13)
            v = rnd.randrange(6)
            if v not in bases:
                bases[v] = o = make_base('gslip%d' % v, 'g_base%d' % v); G['lose_mats'].append(o.material_slots[0].material)
            else:
                o = bases[v].copy(); bpy.context.collection.objects.link(o)
            o.location = cell(c, r) + Vector((0, rnd.uniform(-0.02, 0.02), 0))
            o.rotation_euler = (math.radians(90) + rnd.uniform(-0.04, 0.04), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.03, 0.03))
            o.name = 'g_%02d_%02d' % (c, r)
            G['slips'][(c, r)] = o
            if win:
                if 'win' not in bases: bases['win'] = w = make_base('gwin', 'gw_base'); w.scale = TINY
                w = bases['win'].copy(); bpy.context.collection.objects.link(w); w.name = 'gw_%02d_%02d' % (c, r)
                w.location = o.location + Vector((0, -0.006, 0)); w.rotation_euler = o.rotation_euler
                w.scale = TINY; G['wins'][(c, r)] = w
    G['win_mat'] = bases['win'].material_slots[0].material
    # glows behind the cases like hers and along her slip's row (alpha, parked)
    for (c, r) in set(NEAR) | {(c, 11) for c in range(COLS)} | set(WINS):
        g = decal_plane('gg_%02d_%02d' % (c, r), GW * 1.5, GH * 1.4, 'glow', cell(c, r) + Vector((0, 0.03, 0)), 1.6)
        g.scale = TINY; G['glow'][(c, r)] = g
    # her slip (yellow, real print) in front of the grid
    G['her'] = slip('g_her', 'slip', w=GW, h=GH)
    G['her'].location = HER_GRID; G['her'].rotation_euler = (math.radians(90), 0, 0)
    # light: a soft key from above the camera, a faint cool rim; the slips also glow a little (emission)
    G['key'] = light('grid_key', 'AREA', GO + Vector((0.8, -7.0, 5.0)), 1400, (1.0, 0.92, 0.82), size=6, shadow=True)
    kit.aim(G['key'], GO)
    G['herl'] = light('grid_herl', 'POINT', HER_GRID + Vector((0.2, -0.6, 0.3)), 2, (1.0, 0.85, 0.5), shadow=False, shadow_soft_size=0.2)
    return G

def decal_plane(name, w, h, key, loc, strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength))
    o.location = loc; o.rotation_euler = (math.radians(90), 0, 0)
    try: o.visible_shadow = False
    except Exception: pass
    return o

def node_es(m, v):
    """set an emission strength on a shared material (a value change, never a material swap)"""
    b = m.node_tree.nodes.get('Principled BSDF')
    if abs(b.inputs['Emission Strength'].default_value - v) > 1e-4: b.inputs['Emission Strength'].default_value = v

# ---------- her phone: screens and scrolled pages ----------
W_PX, H_PX = 828, 1748
SW, SH = human.PHONE[0] - 0.008, human.PHONE[1] - 0.012
PAGES = {'assess': ('page.assess', 2700), 'letter': ('page.letter', 3200)}
def scroller(name, key, full_h, parent, loc, rot):
    """a screen plane showing a window of a full-page capture; the window moves by the Mapping node's y (a value
    change per frame, never a material swap)"""
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= SW; v.co.y *= SH
    img = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True)
    m = bpy.data.materials.new('scr_' + key)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'win'
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'; ti.extension = 'EXTEND'
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ti.inputs['Vector'])
    nt.links.new(ti.outputs['Color'], bs.inputs['Base Color']); nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = SCR_ES; bs.inputs['Roughness'].default_value = 0.25
    mp.inputs['Scale'].default_value = (1.0, H_PX / full_h, 1.0)
    o.data.materials.append(m)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    o['full_h'] = full_h; o.scale = TINY
    return o
def scroll_to(o, y_px):
    """show the page from y_px (px from its top) down"""
    fh = o['full_h']; mp = o.material_slots[0].material.node_tree.nodes['win']
    v = 1.0 - (y_px + H_PX) / fh
    if abs(mp.inputs['Location'].default_value[1] - v) > 1e-7: mp.inputs['Location'].default_value[1] = v
SCR_ES = 1.0

# ---------- build ----------
# ---------- eyes (PC smoke test 22 Dec 2026: near-black eyes with a red rim) ----------
# MPFB's EnhancedEye shader decides iris / white / glass shell from an 'IsInRange' output that no node feeds in this
# Blender, so the whole eye renders as the glass shell (transmission 1): black with refractive caustics off (look.py),
# red (the socket) when made transparent. These figures get their own small eye shader instead.
import numpy as np
def _esphere(c):
    A = np.c_[2 * c, np.ones(len(c))]; b = (c ** 2).sum(1)
    s = np.linalg.lstsq(A, b, rcond=None)[0]; cen = s[:3]
    return cen, math.sqrt(s[3] + cen @ cen)
def eye_material(eyes, pts, iris='#3e5670', fwd=(0, -1, 0)):
    """own eye shader: a per-vertex 'afk_iris' value (how far each vertex faces forward from its eyeball's centre,
    rest shape) drives sclera / iris / pupil; glossy coat for the wet catch-light. No glass, no transparency."""
    me = eyes.data; F = np.array(fwd)
    val = np.zeros(len(pts))
    for sg in (1, -1):
        idx = np.where(pts[:, 0] * sg > 0)[0]
        cen, R = _esphere(pts[idx])
        d = pts[idx] - cen; d /= np.linalg.norm(d, axis=1)[:, None]
        val[idx] = d @ F
    a = me.attributes.get('afk_iris') or me.attributes.new('afk_iris', 'FLOAT', 'POINT')
    a.data.foreach_set('value', val.astype(np.float32))
    m = bpy.data.materials.new(eyes.name + '_afk'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'afk_iris'
    cr = nt.nodes.new('ShaderNodeValToRGB'); el = cr.color_ramp; el.interpolation = 'LINEAR'
    def hx(h): h = h.lstrip('#'); return tuple(((int(h[i:i+2], 16) / 255) ** 2.2) for i in (0, 2, 4)) + (1,)
    st = [(0.0, '#d9d2cc'), (0.855, '#e6e0da'), (0.872, '#2e3138'), (0.884, iris), (0.976, iris), (0.983, '#08080a'), (1.0, '#050506')]
    el.elements[0].position, el.elements[0].color = st[0][0], hx(st[0][1]); el.elements[1].position, el.elements[1].color = st[-1][0], hx(st[-1][1])
    for p, c in st[1:-1]: e = el.elements.new(p); e.color = hx(c)
    nt.links.new(at.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.35
    for k, v in (('Coat Weight', 1.0), ('Coat Roughness', 0.03), ('Coat IOR', 1.376)):
        if k in b.inputs: b.inputs[k].default_value = v
    eyes.data.materials.clear(); eyes.data.materials.append(m)
    for s in eyes.material_slots: s.link = 'DATA'
    return m

def eyes_fix(P, iris):
    for o in P['own']:
        if face._kind(o) != 'eyes': continue
        dg = bpy.context.evaluated_depsgraph_get()
        eye_material(o, face._pts(o, dg), iris=iris)

def build(ids, mblur):
    LOG['sets'] = ['street', 'bus', 'grid']
    base16(mblur)
    import look
    S['props'] = []
    S['bus'] = build_bus('Bus')
    seat_room(); glass_tint()
    if S['bus'].get('parts', {}).get('driver') is not None:
        S['bus']['parts']['driver'].hide_render = True; S['bus']['parts']['driver'].hide_viewport = True
    # her: the shared real cast (pax_f), teal-grey coat; card in her right hand, the slip pinched in her left, the phone
    # in her left (the phone shots)
    P = human.build('you', 'pax_f', 'real', {'sweater': '#3f6f7a', 'pants': '#283040'}); human.tune_poles(P); FIGS.append(P); S['you'] = P
    human.add_card(P, 'r', face_mat=alpha_mat('card', 0.15), color='#e8ecef')
    human.add_card(P, 'l', size=(0.075, 0.105, 0.0006), face_mat=tex_mat('slip', 0.9), name='slip', grip='pinch', color='#f2c53a')
    human.add_phone(P, side='l')
    P['screen'].hide_render = True; P['screen'].hide_viewport = True
    z = human.PHONE[2] / 2 + 0.0006
    S['scr'] = img_plane('you_scr', SW, SH, 'phone.form0', P['ph'], (0, 0, z), (0, 0, math.pi), strength=SCR_ES)
    P['mesh'].append(S['scr'])
    S['pages'] = {k: scroller('you_pg_' + k, key, fh, P['ph'], (0, 0, z + 0.00005), (0, 0, math.pi)) for k, (key, fh) in PAGES.items()}
    for o in S['pages'].values(): P['mesh'].append(o)
    S['plight'] = light('you_plight', 'AREA', (0, 0, 0.02), 0.0, (0.86, 0.92, 1.0), P['ph'], size=0.07, shadow=False)
    S['plight'].rotation_euler = (math.pi, 0, 0)
    # the inspector (generic Movia-style look, no logo) with the rugged scanner that prints the slip
    I = human.build('insp', 'insp_b', 'real'); human.tune_poles(I); FIGS.append(I); S['insp'] = I
    human.dress_inspector(I, 'bus'); human.add_scanner(I); props.upgrade_scanner(I)
    eyes_fix(P, '#3e5670'); eyes_fix(I, '#4a3524')
    human.scanner_slip(I, 0.0, length=0.105, mat=tex_mat('slip', 0.9))
    S['scanlight'] = light('scan_l', 'POINT', (0, 0.1, 0.02), 0, (1, 0.2, 0.15), I['scanner'], shadow=False, shadow_soft_size=0.05)
    # the free slip: flies from the scanner to her hand; lies on her lap in the phone shots and at the end
    S['slip'] = slip('slip', 'slip', w=0.3, h=0.42); S['props'].append(S['slip'])
    S['grid'] = build_grid()
    if kit.K.get('look', 0) >= 1: look.hero_light(STOP)
    for L in [S['scanlight'], S['plight']]:
        try: L.visible_glossy = False
        except Exception: pass

# ---------- poses ----------
SLIP_SC = 0.25
def hand_slip(on):
    o = S['you']['slip']
    for x in [o] + list(o.children): x.hide_render = not on; x.hide_viewport = not on
def phone_on(on):
    P = S['you']
    for x in [P['ph']] + [c for c in P['ph'].children if c.type == 'MESH']:
        x.hide_render = not on; x.hide_viewport = not on
def card_on(on):
    o = S['you']['card']
    for x in [o] + list(o.children): x.hide_render = not on; x.hide_viewport = not on

def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    S['slip'].location = (0, 0, -100)
    S['scanlight'].data.energy = 0; S['plight'].data.energy = 0
    hand_slip(False); human.scanner_slip(S['insp'], 0.0)
    for o in S['pages'].values(): o.scale = TINY
    for P in FIGS: human.look(P, 0.0, 0.0)

def seat_her(t, hands='keep', recline=0.05):
    human.sit(S['you'], bl(SEAT_X - 0.08, SEAT_Y0, SEAT_Z), FACE_FRONT, t, floor_z=FLOOR, hands=hands, recline=recline)

def slip_on_lap(side='r'):
    P = S['you']; bpy.context.view_layer.update()
    return human._body_mw(P) @ (P['thigh_top'][side] + Vector((0.03, 0.0, 0.02)))

# ...... the scan (0 - 4.29): the scanner reads her card, red, prints; the slip goes to her; she reads it
P_INSP = bl(-5.33, -0.10, FLOOR)
def scan_scene(t):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    you, insp = S['you'], S['insp']
    phone_on(False); card_on(True)
    seat_her(t)
    gv = rm(t, C['slipToYou'] - 0.35, C['slipToYou'] + 0.15)          # the slip travels to her left hand
    down = eio(rm(t, C['slipToYou'] - 0.2, C['slipToYou'] + 0.5))      # her card goes down as the slip comes
    human.hold_card(you, 1.0 - down, aim=math.radians(55), height=0.2 * (1 - down))
    hand_slip(gv >= 1)
    if gv > 0:
        hs = eio(rm(t, C['slipToYou'] - 0.45, C['slipToYou'] + 0.1)) * (0.75 + 0.25 * eio(rm(t, C['read'] - 0.2, C['read'] + 0.6)))
        human.hold_card(you, hs, aim=math.radians(20), side='l', name='slip', height=0.22 * hs, reach=0.75)
    bpy.context.view_layer.update()
    card = you['card'].matrix_world.translation.copy()
    # he stands in front of her bench (in the aisle), already reading her card in frame one
    her = bl(SEAT_X, SEAT_Y0, FLOOR); d_ = her - P_INSP
    human.pose(insp, P_INSP, math.atan2(d_.y, d_.x), t, walk_k=0.0, arms='keep_r', bend=0.08, idle=0.6)
    sk = 1.0 - eio5(rm(t, C['slipToYou'] + 0.3, C['slipToYou'] + 0.8))
    tgt = card.lerp(card + Vector((0.12, -0.05, -0.12)), eio(rm(t, C['print'] - 0.3, C['print'])))   # it prints held level, the slip rising clear
    human.hold_scanner(insp, sk, target=tgt)
    human.look(insp, 0.25, 0.0)
    S['scanlight'].data.energy = 2.4 * max(pulse_(t, C['red'] - 0.05, 0.55), 0.6 * pulse_(t, C['red'] + 0.45, 0.35))
    pr = rm(t, C['print'], C['print'] + 0.7)
    if pr > 0 and gv <= 0:
        human.scanner_slip(insp, pr).scale.x = 0.075 / 0.058
    elif 0 < gv < 1:
        bpy.context.view_layer.update()
        sp = human.scanner_slip(insp, 1.0); sp.scale.x = 0.075 / 0.058; bpy.context.view_layer.update()
        M0 = sp.matrix_world.copy(); human.scanner_slip(insp, 0.0)
        hm = you['slip'].matrix_world
        p0 = M0 @ Vector((0.0, 0.0525, 0.0)); p1 = hm.translation
        u = eio(gv); p = p0.lerp(p1, u); p.z += 0.05 * math.sin(math.pi * gv)
        S['slip'].location = p
        q0 = M0.to_3x3().normalized().to_quaternion(); q1 = hm.to_3x3().normalized().to_quaternion()
        S['slip'].rotation_euler = q0.slerp(q1, u).to_euler(); S['slip'].scale = (SLIP_SC,) * 3
    human.look(you, lerp(0.05, 0.35, eio(rm(t, C['slipToYou'], C['read']))), lerp(0.35, 0.05, eio(rm(t, C['slipToYou'], C['read']))))

# ...... the phone (form, site, flow): seated, phone in her left hand, right index taps; the slip on her right thigh
LIFT = 0.62
PAD_R = 0.0075
HOVER, AWAY_H = 0.024, 0.055
AWAY = (1.12, 0.92)
POINT_F = {'index': (4, 8, 6), 'middle': (55, 95, 60), 'ring': (65, 100, 60), 'pinky': (70, 100, 60)}
POINT_T = dict(swing=-55.0, flat=30.0, j2=30.0, j3=26.0)
TD, TM, KM = 0.30, 0.90, 4.5
TOUCH_U, TOUCH_V = 0.60, 0.80
D1, D2 = 900, 1050                                    # px: the verdict to its letter button; the letter to "Kopiér brevet"
def scroll_px(s, D):
    """showcase flow.py: the finger drags (content with the pad), lets go, the page glides on to D"""
    if s <= 0: return 0.0
    q = 1 - math.exp(-KM * TM); a = D / (TD * TD + 2 * TD * q / KM)
    if s <= TD: return a * s * s
    pd = a * TD * TD
    if s >= TD + TM: return float(D)
    return pd + (D - pd) * (1 - math.exp(-KM * (s - TD))) / q
TAPS = {'form': [(C['formTap'], 300, 1100)],                            # into the empty description field
        'site': [(C['tabTap'], 616, 61), (C['frontTap'], 414, 815)],     # the afgiftsklage.dk tab; "Tjek min sag gratis"
        'flow': [(C['buyTap'], 414, 1980 - D1), (C['copyTap'], 230, 2193 - D2)]}   # "Skriv mit klagebrev til Movia" (49 kr. under it); "Kopiér brevet"
SCROLLS = {'flow': [(C['scroll1'], D1), (C['scroll2'], D2)]}
def finger_keys(sid):
    a, b = SPAN[sid]
    K = [(a, AWAY[0], AWAY[1], AWAY_H)]
    ev = sorted([(x, 'tap', px / W_PX, py / H_PX, 0) for x, px, py in TAPS.get(sid, [])] + [(x, 'scroll', TOUCH_U, TOUCH_V, D) for x, D in SCROLLS.get(sid, [])])
    prev = a
    for t0, kind, u, v, D in ev:
        pre = t0 - (0.55 if kind == 'tap' else 0.32)
        if pre - prev > 1.6: K += [(prev + 0.40, AWAY[0], AWAY[1], AWAY_H), (pre - 0.60, AWAY[0], AWAY[1], AWAY_H)]
        if kind == 'tap':
            K += [(pre, u, v, HOVER), (t0 - 0.13, u + 0.004, v + 0.003, HOVER * 0.8), (t0 - 0.015, u, v, 0.0), (t0 + 0.07, u, v, 0.0), (t0 + 0.28, u + 0.01, v + 0.01, HOVER)]
            prev = t0 + 0.28
        else:
            vd = v - scroll_px(TD, D) / H_PX
            K += [(pre, u + 0.02, v + 0.02, HOVER), (t0, u, v, 0.0), ('drag', t0, D), (t0 + TD, u, vd, 0.0), (t0 + TD + 0.24, u - 0.01, vd - 0.05, HOVER * 1.3)]
            prev = t0 + TD + 0.24
    K.append((prev + 0.40, AWAY[0], AWAY[1], AWAY_H))
    return K
FKEYS = {sid: finger_keys(sid) for sid in ('form', 'site', 'flow')}
def finger_at(sid, t):
    FK = FKEYS[sid]
    for i, k in enumerate(FK):
        if k[0] == 'drag':
            _, a, D = k
            if a <= t <= a + TD:
                u, v = FK[i - 1][1], FK[i - 1][2]
                return (u, v - scroll_px(t - a, D) / H_PX, 0.0)
    ks = [k for k in FK if k[0] != 'drag']
    if t <= ks[0][0]: return ks[0][1:]
    for k0, k1 in zip(ks, ks[1:]):
        if k0[0] <= t <= k1[0]:
            if k1[0] - k0[0] < 1e-6: return k1[1:]
            e = eio(rm(t, k0[0], k1[0])); return tuple(lerp(k0[j], k1[j], e) for j in (1, 2, 3))
    return ks[-1][1:]

def screen_frame(P):
    mw = P['ph'].matrix_world; R3 = mw.to_3x3().normalized()
    n = (R3 @ Vector((0, 0, 1))).normalized(); up = -(R3 @ Vector((0, 1, 0))).normalized(); right = -(R3 @ Vector((1, 0, 0))).normalized()
    return mw.translation.copy(), n, up, right
def screen_point(P, u, v, h=0.0):
    c, n, up, right = screen_frame(P)
    return c + right * ((u - 0.5) * SW) + up * ((0.5 - v) * SH) + n * (human.PHONE[2] / 2 + 0.0006 + PAD_R + h)

def point_pose(P, X, n=None, phi=90.0, kin=0.3, fix=True):
    """showcase: right index tip on world point X; the finger continues the forearm, tipped kin into the screen, the
    palm turned phi about the finger so the wrist stays in range"""
    T = P['T']; pb = P['arm'].pose.bones
    for f, (a1, a2, a3) in POINT_F.items():
        for j, a in ((1, a1), (2, a2), (3, a3)): human._curl(P, '%s_0%d_r' % (f, j), math.radians(a), 'r')
    human._thumb_set(P, 'r', POINT_T)
    if n is None: _, n, _, _ = screen_frame(P)
    Bm = human._body_mw(P); Bi = Bm.inverted(); B3 = Bi.to_3x3().normalized()
    sh = Bm @ P['rest']['upperarm_r']
    f = (X - (sh + Vector((0, 0, -0.30)))).normalized()
    wrist = Bi @ (X - f * 0.17)
    el = Vector((-0.30, -0.55, P['rest']['upperarm_r'].z - 0.45))
    for outer in range(3):
        d = (f + kin * (-n)).normalized()
        z0 = (-n - d * (-n).dot(d)).normalized(); z = Matrix.Rotation(math.radians(phi), 3, d) @ z0
        r3 = B3 @ human._frame(d, z)
        for it in range(4):
            T['hd_r'].location = wrist; T['hd_r'].rotation_euler = r3.to_euler(); T['el_r'].location = el
            for b in ('upperarm_', 'lowerarm_', 'hand_'): pb[b + 'r'].matrix_basis = Matrix.Identity(4)
            pb['lowerarm_r'].constraints['IK'].influence = 1.0; pb['hand_r'].constraints['Copy Rotation'].influence = 1.0
            if fix: human._limit_wrist(P, 'r')
            bpy.context.view_layer.update()
            tip = P['arm'].matrix_world @ pb['index_03_r'].tail
            wrist = wrist + B3 @ (X - tip)
        M = P['arm'].matrix_world
        f = ((M @ pb['lowerarm_r'].tail) - (M @ pb['lowerarm_r'].head)).normalized()
    T['hd_r'].location = wrist

def screen_key(sid, t):
    """what her phone shows (a tap's change lands 0.15 s after the touch); None = a scrolled page (S['pages'])"""
    blink = 'phone.form1' if (t % 1.06) < 0.53 else 'phone.form0'
    if sid == 'form': return 'phone.form0' if t < C['formTap'] + 0.15 else blink
    if sid == 'site':
        if t < C['tabTap'] + 0.15: return blink
        return 'phone.front' if t < C['frontTap'] + 0.15 else 'phone.start'
    if t >= C['copyTap'] + 0.15: return 'phone.copied'
    return None
def page_at(t):
    """flow: (page, scroll px)"""
    if t < C['buyTap'] + 0.15: return 'assess', scroll_px(t - C['scroll1'], D1)
    return 'letter', scroll_px(t - C['scroll2'], D2)

def phone_scene(t, sid):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    P = S['you']
    phone_on(True); card_on(False)
    seat_her(t, recline=-0.02)
    human.hold_phone(P, lift=LIFT, side='l')
    u, v, h = finger_at(sid, t)
    point_pose(P, screen_point(P, u, v, h), phi=lerp(45.0, 90.0, eio(rm(u, 0.15, 0.35))))
    P['held']['r'] = ([P['ph']], 'phone')
    S['slip'].location = slip_on_lap('r'); S['slip'].rotation_euler = (0, 0, math.radians(84)); S['slip'].scale = (SLIP_SC,) * 3
    human.look(P, 0.45 + 0.01 * math.sin(t * 0.8), 0.08 + 0.015 * math.sin(t * 0.55))
    S['plight'].data.energy = 0.22

def phone_screens(t, sid):
    """every sub-render: the screen image and the page window"""
    k = screen_key(sid, t)
    if k is not None:
        show(S['scr'], k)
        for o in S['pages'].values(): o.scale = TINY
    else:
        pg, y = page_at(t)
        show(S['scr'], 'phone.form0')
        for n_, o in S['pages'].items(): o.scale = (1, 1, 1) if n_ == pg else TINY
        scroll_to(S['pages'][pg], y)

# ...... the grid (grid, match)
def grid_scene(t, sid):
    env('dark')
    G = S['grid']
    six = eo(rm(t, C['six'], C['six'] + 0.45)) if sid == 'grid' else 1.0
    for m_ in G['lose_mats']: node_es(m_, lerp(0.30, 0.10, six))
    node_es(G['win_mat'], lerp(0.35, 2.2, six))
    for k, o in G['wins'].items():
        i = WINS.index(k); s = eb(rm(t, C['six'] + 0.06 * i, C['six'] + 0.06 * i + 0.3)) if sid == 'grid' else 1.0
        o.scale = (max(1e-4, s),) * 3
    for o in G['glow'].values(): o.scale = TINY
    for k in WINS:                       # the six are lit: a warm glow behind each
        i = WINS.index(k); s = eb(rm(t, C['six'] + 0.06 * i, C['six'] + 0.06 * i + 0.3)) if sid == 'grid' else 1.0
        if s > 0.02: G['glow'][k].scale = (2.1 * s,) * 3
    her = G['her']
    if sid == 'grid':
        her.location = HER_GRID + Vector((0, 0, 0.01 * math.sin(t * 1.3)))
        her.rotation_euler = (math.radians(90), 0.03 * math.sin(t * 0.9), 0)
    else:
        # her slip glides along its row from the left edge to the centre; each case it passes glows for a moment;
        # then the cases like hers glow and stay
        x0 = cell(0, 11).x - 0.9; x1 = HER_GRID.x
        gx = lerp(x0, x1, eio5(rm(t, C['glide'], C['near'] - 0.1)))
        her.location = Vector((gx, HER_GRID.y, HER_GRID.z + 0.04 * math.sin(math.pi * rm(t, C['glide'], C['near']))))
        her.rotation_euler = (math.radians(90), 0, 0.05 * math.sin(math.pi * rm(t, C['glide'], C['near'])))
        for c in range(COLS):
            dx = abs(cell(c, 11).x - gx)
            k = max(0.0, 1 - dx / 0.5) * (1 - rm(t, C['near'] - 0.2, C['near'] + 0.3))
            if k > 0.02: G['glow'][(c, 11)].scale = (k,) * 3
        for i, cr in enumerate(NEAR):
            s = eb(rm(t, C['near'] + 0.05 * i, C['near'] + 0.05 * i + 0.35))
            if s > 0.02: G['glow'][cr].scale = (s,) * 3
    G['herl'].location = her.location + Vector((0.2, -0.6, 0.3))

# ...... the end: back on the bus, phone down, slip on her lap
def end_scene(t):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    P = S['you']; phone_on(False); card_on(False)          # the phone is put away; she still holds the slip
    seat_her(t, hands='lap')                                  # both hands set every frame (PC 22 Dec: the right arm kept the last tap)
    hand_slip(True)
    human.hold_card(P, 1.0, aim=math.radians(20), side='l', name='slip', height=0.20, reach=0.72)   # the scan's reading hold (fits the grip)
    human.look(P, 0.05, -0.32 + 0.04 * math.sin(t * 0.5))        # out of the window

# ---------- camera ----------
F = cam.F
EYE_BENCH = W(SEAT_X, SEAT_Y0, 1.55)
F_TWO = F(W(-4.85, -0.12, 2.30), W(-6.0, -0.64, 1.22), 22, 2.6, W(SEAT_X, -0.7, 1.35), 0.2)      # Reel 22: behind him, past his right shoulder
F_MCU = F(W(-5.10, -0.64, 1.78), W(SEAT_X + 0.20, -0.80, 1.40), 32, 2.6, W(SEAT_X + 0.25, -0.74, 1.38), 0.15)
F_END_A = F(W(SEAT_X + 0.86, 0.06, 1.78), W(SEAT_X + 0.05, -0.74, 1.16), 27, 3.2, W(SEAT_X + 0.05, -0.76, 1.15), 0.15)
F_END_B = F(W(SEAT_X + 0.78, 0.02, 1.74), W(SEAT_X + 0.05, -0.74, 1.16), 29, 3.2, W(SEAT_X + 0.05, -0.76, 1.15), 0.15)
GRID_NEAR = F(tuple(HER_GRID + Vector((0.05, -0.75, 0.04))), tuple(HER_GRID), 40, 2.8, tuple(HER_GRID), 0.05)
GRID_FAR = F(tuple(GO + Vector((0.0, -12.3, 0.2))), tuple(GO + Vector((0, 0, 0.1))), 35, 8.0, tuple(GO), 0.05)
MATCH = F(tuple(HER_GRID + Vector((0.25, -3.6, 0.35))), tuple(HER_GRID + Vector((0, 0.45, 0.0))), 35, 5.6, tuple(HER_GRID), 0.05)
MATCH_B = F(tuple(HER_GRID + Vector((0.15, -3.2, 0.30))), tuple(HER_GRID + Vector((0, 0.45, 0.0))), 35, 5.6, tuple(HER_GRID), 0.05)
a_, b_ = SPAN['scan']; CAMS = [cam.seg('bench', a_, b_, cam.handover(F_TWO, F_MCU, t0=C['slipToYou'] - a_, t1=C['read'] + 1.0 - a_), name='scan', subject=EYE_BENCH)]
a_, b_ = SPAN['grid']; CAMS.append(cam.seg('grid', a_, b_, cam.pull(GRID_NEAR, GRID_FAR, t0=0.15, t1=C['all253'] + 0.2 - a_), name='grid', subject=tuple(HER_GRID)))
a_, b_ = SPAN['match']; CAMS.append(cam.seg('grid', a_, b_, cam.push(MATCH, MATCH_B), name='match', subject=tuple(HER_GRID)))
a_, b_ = SPAN['end']; CAMS.append(cam.seg('bench', a_, b_, cam.push(F_END_A, F_END_B, t0=0.1), name='end', subject=EYE_BENCH))

POV_D, POV_LENS, POV_TILT, POV_ROLL, POV_FS = 0.30, 46.0, 20.0, 0.75, 16.0
_POV = {}
def pov_ref():
    """showcase: her view onto the phone, taken once from the held phone (the camera never follows the breathing or
    the taps), 20 degrees off the screen normal, the frame's up leaning to the screen's up"""
    if 'cam' in _POV: return _POV['cam']
    P = S['you']
    seat_her(0.0, recline=-0.02); human.hold_phone(P, lift=LIFT, side='l')
    bpy.context.view_layer.update()
    c, n, up, right = screen_frame(P)
    d = (n * math.cos(math.radians(POV_TILT)) - up * math.sin(math.radians(POV_TILT))).normalized()
    _POV['up'] = up.copy(); _POV['c'] = c.copy(); _POV['d'] = d.copy()
    _POV['cam'] = (tuple(c + d * POV_D), tuple(c + up * 0.012), POV_LENS, POV_FS, tuple(c), 0.03)
    return _POV['cam']
def pov_cam(t, sid):
    """one slow push per phone shot (36 -> 30 cm), with a barely visible drift"""
    pov_ref(); a, b = SPAN[sid]; c, d = _POV['c'], _POV['d']
    dist = lerp(0.345, 0.30, eio5(rm(t, a, b)))
    loc = c + d * dist + Vector(cam.drift(t, 4.0, 0.0015))
    return (tuple(loc), tuple(c + _POV['up'] * 0.012), POV_LENS, POV_FS, tuple(c), 0.03)
def square_roll(camo, w):
    m = camo.rotation_euler.to_matrix(); f = -(m @ Vector((0, 0, 1))).normalized()
    up = Vector((0, 0, 1)).lerp(_POV['up'], w)
    x = f.cross(up).normalized(); y = x.cross(f).normalized()
    camo.rotation_euler = Matrix((x, y, -f)).transposed().to_euler()
def head_hidden(P, c_):
    eye = human.eye_world(P); hd = eye + (eye - Vector((P['root'].location.x, P['root'].location.y, eye.z))).normalized() * -0.07
    c = Vector(c_[0]); tg = Vector(c_[1]); seg = tg - c
    k = max(0.0, min(1.0, (hd - c).dot(seg) / max(seg.length_squared, 1e-9)))
    return (c - hd).length < 0.28 or ((c + seg * k - hd).length < 0.14 and (c - hd).length < 0.65)

def eye_pt(P):
    arm = P['arm']; pb = arm.pose.bones
    return arm.matrix_world @ ((pb['eye_l'].head + pb['eye_r'].head) * 0.5)

# ---------- every frame ----------
_F = {}
def pose(scene, *args):
    if os.environ.get('AFK_BORDER'):
        b_ = [float(x) for x in os.environ['AFK_BORDER'].split(',')]; r_ = scene.render
        r_.use_border = True; r_.use_crop_to_border = True; r_.border_min_x, r_.border_max_x, r_.border_min_y, r_.border_max_y = b_
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]
    pl = PLACE[sid]
    # seqmb renders each frame several times across a short shutter: the people are posed once per frame (posing
    # costs seconds of CPU; within the shutter they move < 1 mm); camera, screens and the page window follow every
    # sub-render. AFK_POSE_EVERY=1 poses on every sub-render.
    fk = scene.frame_current if (kit.argv and kit.argv[0] == 'seqmb' and os.environ.get('AFK_POSE_EVERY') != '1') else None
    if fk is None or _F.get('f') != fk:
        tp = fk / FPS if fk is not None else t
        park()
        if pl == 'phone': pov_ref()
        if sid == 'scan': scan_scene(tp)
        elif pl == 'phone': phone_scene(tp, sid)
        elif pl == 'grid': grid_scene(tp, sid)
        else: end_scene(tp)
        if sid == 'scan':
            bpy.context.view_layer.update(); you = S['you']
            if tp >= C['slipToYou']: face.life(you, tp, look_at=you['slip'].matrix_world.translation, reading=True)
            else: face.life(you, tp, look_at=eye_pt(S['insp']))
            face.life(S['insp'], tp, look_at=you['card'].matrix_world.translation if tp < C['slipToYou'] else eye_pt(you))
        _F['f'] = fk
    node_es(S['grid']['her'].material_slots[0].material, 0.30 if pl == 'grid' else 0.9)   # her slip: less glow in the dark grid (AgX bleached the yellow)
    if pl == 'grid': grid_scene(t, sid)        # cheap: the slips, glows and her slip move on every sub-render
    if pl == 'phone':
        phone_screens(t, sid); c_ = pov_cam(t, sid)
    else:
        c_ = cam.at(CAMS, t)
    P = S['you']
    hh = pl == 'phone' and head_hidden(P, c_)
    if P.get('hh') != hh: human.hide_head(P, hh); P['hh'] = hh
    aim(S['cam'], c_[0], c_[1], c_[2], c_[3], c_[4], t, shake=c_[5])
    if pl == 'phone': square_roll(S['cam'], POV_ROLL)
    bpy.context.view_layer.update()
    if 'check' in kit.argv and pl != 'grid':
        for Q in FIGS:
            if Q['root'].location.z < -50 or not Q.get('held'): continue
            held = Q['held']; Q['held'] = {k: v for k, v in held.items() if v[0] and not all(o.hide_viewport for o in v[0])}
            off = [o for o in lkit.LAYERS.get(S['scr'].name, {}).values() if o.scale.x < 0.01 and not o.hide_viewport]
            for o in off: o.hide_viewport = True
            r = human.hand_check(Q); Q['held'] = held
            for o in off: o.hide_viewport = False
            if r['hits']: LOG.setdefault('hand', []).append([round(t, 3), Q['root'].name, r['hits']]); print('HAND', round(t, 3), Q['root'].name, {k: v for k, v in r['per'].items() if v})
        for Q in FIGS:
            if Q['root'].location.z < -50: continue
            r = limits.check(Q)
            if r['over']: LOG.setdefault('limits', []).append([round(t, 3), Q['root'].name, r['joints']]); print('LIMIT', round(t, 3), Q['root'].name, r['joints'])

if 'camcheck' in kit.argv:
    # the phone shots' camera is her POV (pov_cam, needs the posed figure): stand-ins at her seat for the check only
    _pov = F(W(SEAT_X + 0.2, SEAT_Y0 + 0.05, 1.45), W(SEAT_X + 0.45, SEAT_Y0 + 0.1, 1.2), 46, 16, W(SEAT_X + 0.45, SEAT_Y0 + 0.1, 1.2), 0.03)
    segs = CAMS + [cam.seg('phone', SPAN[k][0], SPAN[k][1], cam.push(_pov, _pov.moved(loc=_pov.loc * 0.999 + _pov.tgt * 0.001)), name=k) for k in ('form', 'site', 'flow')]
    print(cam.check(sorted(segs, key=lambda s_: s_.a)))
else:
    run_long(build, pose, RENDERS, HERE)
    if kit.argv and kit.argv[0] == 'check':
        print('LIMITS', len(LOG.get('limits', [])), 'frames over;', 'HANDCHECK', len(LOG.get('hand', [])), 'frames with hits')
