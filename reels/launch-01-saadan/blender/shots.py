# reels/launch-01-saadan/blender/shots.py: launch showcase "Sådan virker det" (approved script v1, Mads 10 Dec 2026).
# Our game-piece figure stands at a walnut desk under a warm lamp at night. The yellow kontrolafgift slip lands on the
# desk, the figure lifts its phone and goes through the real afgiftsklage.dk flow (site 47/48 screenshots on the
# phone, tex/phone.*.png), copies the letter, pastes it into a GENERIC complaint form on a laptop (no company look)
# and sends it. Mads, 10 Dec: "chess piece, or human sits in front of the computer, simulating the process of how our
# site works, along with how to send it". Voice: Isabella, one take (../vo/vo.json). Remotion adds captions + end card.
# Built on the long-video kit (pipeline3d/longform/lkit.py): Mads's hand (hand.py v2.1), figure(), img_plane screens,
# run_long modes (still / seq / seqmb / check / clip / motion / spans). Pro look (look=1, Cycles, OptiX on the PC).
# ONE place (the desk), so there are NO cuts: one continuous camera, one eased move per beat (Mads 7 + 8 Dec 2026).
#   ~/bpyenv/bin/python shots.py -- still 40 16 slip@1.5 screen@12.0        (cloud test stills)
#   blender -b --python shots.py -- seqmb 100 256 all                         (PC final)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, hand
HERE = _D
for k_, v_ in dict(look=1, city=0.0).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: Isabella's take (31.95 s) + 1.55 s for the end card to hold ----------
VO = json.load(open(os.path.join(HERE, '..', 'vo', 'vo.json')))
DUR = 33.5
# beats = voice lines; ONE place, so these are not cuts: render ids and checks only (the camera runs straight through)
BEATS = [('slip', 0.0, 4.04), ('lift', 4.04, 7.14), ('quiz', 7.14, 10.50), ('answer', 10.50, 14.26),
         ('preview', 14.26, 16.98), ('letter', 16.98, 21.78), ('copy', 21.78, 22.55), ('laptop', 22.55, 26.30),
         ('wide', 26.30, DUR)]
TL['shot_list'] = BEATS; TL['layout'] = {b[0]: 'reel' for b in BEATS}
kit.configure(dur=DUR, workdir=HERE, seed=2012)
tex_dir(os.path.join(HERE, 'tex'))
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {b[0]: (b[0], 'reel') for b in BEATS}
LOG = kit.LOG

# ---------- what the phone and the laptop show (times from the voice words, vo.json) ----------
SCROLL = (19.35, 21.45)            # the letter scrolls from its top to the copy button ("rejsereglerne ... Mads")
SCREENS = [(0.0, 'phone.000'), (4.45, 'phone.front48'), (6.55, 'phone.klage48'), (7.16, 'phone.f03'), (8.70, 'phone.f04'),
           (9.84, 'phone.f06'), (10.40, 'phone.f10'), (14.04, 'phone.f11'), (14.92, 'phone.f14'), (16.30, 'phone.f15'),
           (16.62, 'phone.l00'), (21.98, 'phone.lcopied')]
# taps: (time, x px, y px) on the 828 x 1748 screenshot that shows just before the tap
TAPS = [(6.36, 414, 815),          # "Tjek min sag gratis" (front page, "gratis")
        (8.56, 588, 564),          # Metroen ("Du svarer ...")
        (9.70, 414, 345),          # "Appen frøs, eller der var dårligt net" ("tryk")
        (14.76, 414, 1083),        # "Jeg tager chancen (49 kr.)" ("klage")
        (16.16, 99, 876),          # tick "Det passer" ("siger")
        (21.90, 230, 1144)]        # "Kopiér brevet" ("kopierer")
FORMS = [(0.0, 'form.0'), (24.15, 'form.1'), (25.12, 'form.2'), (25.48, 'form.3')]   # paste on "klageformular", Send on "sender"
LIFT = (4.08, 4.85)                # the phone comes up as "Har du en sag?" starts
TURN = (22.70, 23.65)              # the figure turns to the laptop and lowers the phone

def screen_key(t):
    if SCROLL[0] <= t < SCROLL[1]:
        # one image per video frame, cut from one tall page capture at that frame's eased scroll (PC review 11 Dec:
        # 48 steps stepped and ghosted at the slow ends). floor keeps one image through the whole shutter.
        return 'phone.s%04d' % min(644, max(580, int(t * FPS + 1e-6)))
    if SCROLL[1] <= t < 21.98: return 'phone.l47'
    k = SCREENS[0][1]
    for t0, key in SCREENS:
        if t >= t0: k = key
    return k
def form_key(t):
    k = FORMS[0][1]
    for t0, key in FORMS:
        if t >= t0: k = key
    return k

# ---------- the desk (everything relative to DO; desk top z = 0.74, the figure stands at DO facing +x) ----------
TOP = 0.74
DESK_C = Vector((1.25, 0.0, TOP)); DESK_W = (1.2, 2.4)          # x 0.65..1.85 (clear of the elbow and forearm), y -1.2..1.2
SLIP = Vector((1.06, -0.36, TOP + 0.004)); SLIP_ROT = -1.0        # the slip's top points away from the camera
LAP = Vector((1.36, 0.44, TOP)); LAP_ROT = 0.31                   # the laptop faces the figure
LAMP = Vector((1.66, -0.98, TOP))
FACE0, FACE1 = 0.0, 0.31                                          # facing the desk, then the laptop

TINY = (1e-4, 1e-4, 1e-4)
def drift(t, a, amp=0.003):
    """a barely visible hand-held drift so no frame freezes (never counts as a move)"""
    return Vector((amp * math.sin(t * 0.9 + a), amp * 0.7 * math.sin(t * 0.7 + 2 * a), amp * 0.5 * math.sin(t * 0.5 + a)))
def W(v): return DO + Vector(v)

def alpha_mat(key, strength=1.0):
    name = 'ta_%s_%.2f' % (key, strength)
    if name in IMG: return IMG[name]
    img = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True)
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], bs.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'], bs.inputs['Alpha'])
    if strength > 0:
        nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = strength
    bs.inputs['Roughness'].default_value = 0.55
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m['afk_pro'] = 1; IMG[name] = m
    return m
def decal(name, w, h, key, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength))
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o

def _wood(name):
    """dark walnut, procedural grain (no texture file), a light clear coat (as Reel 19's desk)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4.0, 0.45, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 1.6; wv.wave_profile = 'SAW'
    wv.inputs['Detail'].default_value = 3.0
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.55
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb('#2a1a10'), 1); cr.color_ramp.elements[1].color = (*srgb('#4a3020'), 1)
    nt.links.new(mx.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    try: b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.2
    except Exception: pass
    m['afk_pro'] = 1; return m

# phone + laptop screens as display glass (Reel 19 v5, Mads 9 Dec: lkit's emissive screens blew out to white in Cycles):
# a near-black glossy base, the image only as light
SCRK = float(os.environ.get('AFK_SCRK', '0.42')); LAPK = float(os.environ.get('AFK_LAPK', '0.55')); PLK = 0.35
_tex_mat0 = lkit.tex_mat
def _screen_mat(key, strength=1.0, rough=0.35):
    if not key.startswith(('phone', 'form')): return _tex_mat0(key, strength, rough)
    k = SCRK if key.startswith('phone') else LAPK
    name = 'tx_%s_scr%.2f' % (key, k)
    if name in lkit.IMG: return lkit.IMG[name]
    m = _tex_mat0(key, strength, rough).copy(); m.name = name
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    for l in list(nt.links):
        if l.to_node == bs and l.to_socket.name == 'Base Color': nt.links.remove(l)
    bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Emission Strength'].default_value = k
    try: bs.inputs['Coat Weight'].default_value = 0.35
    except Exception: pass
    m['afk_pro'] = 1; lkit.IMG[name] = m
    return m
lkit.tex_mat = _screen_mat

def build(ids, mblur):
    LOG['sets'] = ['desk']
    base16(mblur, night=True)
    S['dk'] = set_desk()                                   # big dark floor plane (dk_top) + key/rim lights at DO
    S['dk']['key'].location = W((0.5, -1.6, 3.4)); kit.aim(S['dk']['key'], W(DESK_C)); S['dk']['key'].data.energy = 380
    S['dk']['rim'].location = W((3.2, 0.6, 1.9)); kit.aim(S['dk']['rim'], W((0.3, 0, 1.1))); S['dk']['rim'].data.energy = 260
    floor = bpy.data.objects.get('dk_top')
    if floor: floor.data.materials.clear(); floor.data.materials.append(mat('room_floor', srgb('#1a1715'), 0.6))
    # desk: walnut top on four dark steel legs
    wood = _wood('desk_walnut'); steel = mat('desk_steel', srgb('#1d2024'), 0.35, 0.8); steel['afk_pro'] = 1
    box('desk_top', (DESK_W[0], DESK_W[1], 0.05), W((DESK_C.x, DESK_C.y, TOP - 0.025)), wood, bevel=0.012)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl('desk_leg', 0.024, TOP - 0.05, W((DESK_C.x + sx * (DESK_W[0] / 2 - 0.07), DESK_C.y + sy * (DESK_W[1] / 2 - 0.07), (TOP - 0.05) / 2)), steel, verts=16)
    # the figure with Mads's hand and the phone (screen faces the figure)
    S['you'] = figure('you', M['you'], scarf=True, phone=True)
    S['ring'] = decal('tap_ring', 0.05, 0.05, 'tapring', S['you']['ph'], (-0.0175, 0, 0), (math.radians(90), 0, math.radians(-90)), 1.2)
    S['ring'].scale = TINY
    # the slip (alpha: the perforated top edge shows the desk) on a thin paper card
    sl = decal('slip', 0.4, 0.72, 'slip', None, W(SLIP), (0, 0, SLIP_ROT), 0.35); S['slip'] = sl
    box('slip_card', (0.396, 0.69, 0.002), (0, -0.012, -0.0012), mat('slip_paper', srgb('#e6b52a'), 0.7), sl)
    # laptop: aluminium base with a dark keyboard and trackpad, a lid tilted back 14 degrees, display-glass screen
    alu = mat('alu', srgb('#b4b8bd'), 0.3, 0.9); alu['afk_pro'] = 1; keys = mat('keys', srgb('#1b1d21'), 0.6)
    lp = empty('laptop', W(LAP)); lp.rotation_euler = (0, 0, LAP_ROT); S['lap'] = lp
    box('lap_base', (0.52, 0.80, 0.022), (0, 0, 0.011), alu, lp, bevel=0.008)
    box('lap_keys', (0.24, 0.70, 0.002), (0.07, 0, 0.0225), keys, lp)
    box('lap_pad', (0.13, 0.24, 0.0015), (-0.15, 0, 0.0222), mat('pad', srgb('#a9adb2'), 0.25, 0.9), lp)
    hinge = empty('lap_hinge', (0.25, 0, 0.022), lp); hinge.rotation_euler = (0, math.radians(-14), 0)
    box('lap_lid', (0.014, 0.80, 0.52), (0.007, 0, 0.26), alu, hinge, bevel=0.008)
    box('lap_bezel', (0.002, 0.78, 0.50), (-0.001, 0, 0.262), keys, hinge)
    S['form'] = img_plane('lap_scr', 0.74, 0.4625, 'form.0', hinge, (-0.0035, 0, 0.27), (math.radians(90), 0, math.radians(-90)), strength=1.0)
    S['lapglow'] = light('lap_glow', 'AREA', (-0.25, 0, 0.27), 6, (0.85, 0.9, 1.0), hinge, size=0.6, shadow=False)
    kit.aim(S['lapglow'], hinge.matrix_world @ Vector((-1.5, 0, 0.27)))
    # desk lamp: weighted base, a thin arm, a cone head; the warm pool comes from a spot in the head
    lb = mat('lamp_black', srgb('#141518'), 0.4, 0.6); lb['afk_pro'] = 1
    cyl('lamp_base', 0.09, 0.025, W(LAMP + Vector((0, 0, 0.0125))), lb, verts=32)
    cyl('lamp_arm', 0.009, 0.62, W(LAMP + Vector((0, 0, 0.32))), lb, verts=12)
    cyl('lamp_arm2', 0.008, 0.34, W(LAMP + Vector((-0.12, 0.1, 0.66))), lb, rot=(math.radians(-50), math.radians(-45), 0), verts=12)
    head = W(LAMP + Vector((-0.25, 0.22, 0.71)))
    cyl('lamp_head', 0.085, 0.13, head, lb, rot=(math.radians(-30), math.radians(-30), 0), verts=32, r2=0.035)
    sph('lamp_bulb', 0.03, head + Vector((0, 0, -0.05)), mat('bulb', (1, 1, 1), 0.3, emit=(1.0, 0.8, 0.55), es=12.0))
    S['lamp'] = light('lamp_spot', 'SPOT', head + Vector((0, 0, -0.06)), 70, (1.0, 0.78, 0.52), spot_size=1.5, spot_blend=0.6, shadow_soft_size=0.06)
    kit.aim(S['lamp'], W((1.05, -0.25, TOP)))
    # a mug for scale and life (pawn-sized), a pen
    cyl('mug', 0.07, 0.15, W((1.62, 0.95, TOP + 0.075)), mat('mug', srgb('#e8e2d6'), 0.3), verts=32)
    cyl('pen', 0.009, 0.26, W((0.90, 0.16, TOP + 0.009)), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(-24)), verts=16)
    # the night window behind the desk: soft city lights far away (blur into bokeh)
    import random; rnd = random.Random(2012)
    for i in range(0):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(4.8, 8.5)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=W((1.2 + r * math.cos(ang), r * math.sin(ang), rnd.uniform(0.9, 2.8))))
        ob = bpy.context.object; ob.name = 'bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))
    build_room()
    # display glass on every screen image; the lights at the screens never show as discs in the glass
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith(('phone', 'form')) and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])
        if o.type == 'LIGHT' and o.parent is not None and ('_ph' in o.parent.name or 'hinge' in o.parent.name):
            try: o.visible_glossy = False
            except Exception: pass


# ---------- the room (Mads 10 Dec 2026 on the previews: "the environment and everything can be polished") ----------
WALL_X = 2.6                                   # back wall behind the desk, with a big night window
RUG = 0.012                                    # the figure stands on a rug
def _glass(name, tint=(0.9, 0.95, 0.97), rough=0.02):
    m = mat(name, tint, rough); b = m.node_tree.nodes.get('Principled BSDF')
    for k, v in (('Transmission Weight', 1.0), ('IOR', 1.45), ('Coat Weight', 0.3)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    m['afk_pro'] = 1; return m
def _winglass(name):
    """a night window that shows the city: mostly clear, a faint gloss (no mirror of the room)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); mx = nt.nodes.new('ShaderNodeMixShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.08; mx.inputs['Fac'].default_value = 0.012
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs['Surface'])
    m['afk_pro'] = 1; return m
def _sky(name):
    """dusk-blue night sky: lighter, warmer band at the horizon, deep navy above"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], cr.inputs['Fac'])
    e = cr.color_ramp.elements; e[0].position = 0.0; e[0].color = (*srgb('#3a4a6e'), 1); e[1].position = 0.55; e[1].color = (*srgb('#0b1428'), 1)
    nt.links.new(cr.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 0.9
    nt.links.new(em.outputs[0], o.inputs['Surface']); m['afk_pro'] = 1; return m
def _bld(name, k):
    """a dark tower with a grid of windows, some lit warm (brick texture = window grid)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*srgb('#0a0d13'), 1); b.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 2.2; br.inputs['Mortar Size'].default_value = 0.07
    br.inputs['Brick Width'].default_value = 0.5; br.inputs['Row Height'].default_value = 0.28; br.inputs['Bias'].default_value = (0.45, 0.58, 0.7)[k]   # + = fewer lit
    br.inputs['Color1'].default_value = (1.0, 0.6, 0.3, 1); br.inputs['Color2'].default_value = (0, 0, 0, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    br.offset = 0.0
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ')   # the face looks down -x: grid on y, z
    nt.links.new(tc.outputs['Object'], sp.inputs[0]); nt.links.new(sp.outputs['Y'], cb.inputs['X']); nt.links.new(sp.outputs['Z'], cb.inputs['Y'])
    nt.links.new(cb.outputs[0], br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.75
    m['afk_pro'] = 1; return m
def _planks(name):
    """oak floor boards, procedural: long boards along x, a slight tone per board, fine grain, satin finish"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.004
    br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = 0.16
    br.inputs['Color1'].default_value = (*srgb('#5a4130'), 1); br.inputs['Color2'].default_value = (*srgb('#6b4e38'), 1)
    br.inputs['Mortar'].default_value = (*srgb('#2a1d14'), 1); br.offset = 0.37
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40.0; nz.inputs['Detail'].default_value = 4.0
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.08, 3.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.35
    nt.links.new(br.outputs['Color'], mx.inputs['A']); nt.links.new(nz.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.38
    try: b.inputs['Coat Weight'].default_value = 0.15
    except Exception: pass
    m['afk_pro'] = 1; return m
def build_room():
    wall = mat('wall', srgb('#55524c'), 0.85); wall['afk_pro'] = 1
    frame = mat('win_frame', srgb('#15171a'), 0.4, 0.6); frame['afk_pro'] = 1
    floor = bpy.data.objects.get('dk_top')
    if floor: floor.data.materials.clear(); floor.data.materials.append(_planks('floor_oak'))
    box('rug', (2.4, 3.0, RUG), W((0.55, 0.0, RUG / 2)), mat('rug', srgb('#2f3846'), 0.95), bevel=0.004)
    X = WALL_X; T = 0.14; Y0, Y1, Z0, Z1 = -1.45, 1.45, 0.85, 2.65
    box('wall_low', (T, 9.0, Z0), W((X, 0, Z0 / 2)), wall)
    box('wall_high', (T, 9.0, 3.6 - Z1), W((X, 0, (Z1 + 3.6) / 2)), wall)
    for ya, yb in ((-4.5, Y0), (Y1, 4.5)):
        box('wall_side', (T, yb - ya, Z1 - Z0), W((X, (ya + yb) / 2, (Z0 + Z1) / 2)), wall)
    box('skirting', (0.02, 9.0, 0.09), W((X - T / 2 - 0.01, 0, 0.045)), frame)
    box('sill', (0.24, Y1 - Y0 + 0.12, 0.035), W((X - 0.06, 0, Z0 - 0.0175)), mat('sill', srgb('#d9d6cf'), 0.4))
    for yy in (Y0, -0.48, 0.48, Y1):
        box('win_mull', (0.06, 0.05, Z1 - Z0), W((X, yy, (Z0 + Z1) / 2)), frame)
    for zz in (Z0, 1.95, Z1):
        box('win_tran', (0.06, Y1 - Y0, 0.05), W((X, 0, zz)), frame)
    box('win_glass', (0.012, Y1 - Y0, Z1 - Z0), W((X, 0, (Z0 + Z1) / 2)), _winglass('win_glass'))
    # the city at night far outside: a deep blue sky, a dark skyline band, lights (they blur into bokeh)
    box('sky', (0.1, 40, 14), W((16, 0, 6)), _sky('sky'))
    import random; rnd = random.Random(1220)
    for i in range(26):
        w_ = rnd.uniform(0.8, 2.4); h_ = rnd.uniform(1.0, 4.5); y_ = rnd.uniform(-9, 9); x_ = rnd.uniform(9, 14)
        box('bld', (1.2, w_, h_), W((x_, y_, h_ / 2 - 0.6)), _bld('bld%d' % (i % 3), i % 3))
    for i in range(70):
        y_ = rnd.uniform(-8, 8); x_ = rnd.uniform(8.6, 13.5); z_ = rnd.uniform(0.2, 3.4)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.72 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=W((x_, y_, z_)))
        ob = bpy.context.object; ob.name = 'citylight'; ob.data.materials.append(mat('cl%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(6, 12)))
    # a low bookshelf and a plant by the window: life at the edges of the wide shot
    wd = _wood('shelf_walnut')
    box('shelf', (0.32, 0.9, 0.62), W((X - 0.25, -2.1, 0.31)), wd, bevel=0.01)
    for i, (c, h_) in enumerate((('#7a2e2a', 0.24), ('#2c4a6b', 0.27), ('#c9a24a', 0.22), ('#3e5a3a', 0.26), ('#d8d2c4', 0.23))):
        box('book', (0.18, 0.045, h_), W((X - 0.27, -2.42 + i * 0.055, 0.62 + h_ / 2)), mat('book%d' % i, srgb(c), 0.6))
    cyl('pot', 0.13, 0.26, W((X - 0.3, 2.05, 0.13)), mat('pot', srgb('#b5643c'), 0.7), verts=32, r2=0.1)
    leaf = mat('leaf', srgb('#2f5b33'), 0.55)
    for i in range(9):
        a_ = i * 0.7; l_ = rnd.uniform(0.45, 0.75)
        cyl('leaf', 0.035, l_, W((X - 0.3 + 0.12 * math.cos(a_), 2.05 + 0.12 * math.sin(a_), 0.26 + l_ / 2)), leaf,
            rot=(0.5 * math.sin(a_), 0.5 * math.cos(a_), 0), verts=8, r2=0.008)
    # the window light: a cool soft area just inside the glass (the old rim light now lives here)
    lb = bpy.data.materials.get('lamp_black') or mat('lamp_black', srgb('#141518'), 0.4, 0.6)
    cyl('sconce', 0.07, 0.16, W((X - T / 2 - 0.06, -2.1, 1.55)), lb, verts=24, r2=0.05)
    cyl('sconce_glow', 0.055, 0.01, W((X - T / 2 - 0.06, -2.1, 1.47)), mat('sconce_glow', (1, 1, 1), 0.5, emit=(1.0, 0.72, 0.42), es=6), verts=24)
    bpy.ops.object.light_add(type='POINT', location=W((X - T / 2 - 0.12, -2.1, 1.40))); sl = bpy.context.object
    sl.name = 'sconce_light'; sl.data.energy = 35; sl.data.color = (1.0, 0.70, 0.42); sl.data.shadow_soft_size = 0.12
    S['dk']['rim'].location = W((X - 0.25, 0.3, 1.9)); kit.aim(S['dk']['rim'], W((0.0, -0.1, 1.2))); S['dk']['rim'].data.energy = 220

# ---------- poses ----------
def head_pos(P):
    return P['head'].matrix_world.translation.copy()
def screen_pose(P):
    mw = P['ph'].matrix_world; r = mw.to_3x3().normalized()
    return mw @ Vector((-0.02, 0, 0)), (r @ Vector((-1, 0, 0))).normalized(), (r @ Vector((0, 0, 1))).normalized()
def scr828(px, py, dx=-0.0175):
    return Vector((dx, -(px / 828.0 - 0.5) * 0.18, (0.5 - py / 1748.0) * 0.38))
def press_at(t):
    return max([math.sin(math.pi * rm(t, a - 0.08, a + 0.22)) if a - 0.08 <= t <= a + 0.22 else 0.0 for a, _, _ in TAPS] + [0.0])
def figure_state(t):
    lift = eio(rm(t, *LIFT)) * (1 - 0.65 * eio(rm(t, *TURN)))
    face = lerp(FACE0, FACE1, eio5(rm(t, *TURN)))
    return lift, face

def pov_fixed():
    """the view at the figure's eyes onto its screen, taken from the phone at full lift facing the desk, so the camera
    never follows the small thumb-press dip or the turn"""
    P = S['you']; pose_pawn(P, DO + Vector((0, 0, RUG)), FACE0); pose_arm(P, lift=1.0); bpy.context.view_layer.update()
    c, n, u = screen_pose(P)
    POVU[0] = u.copy()
    # square to the screen (Mads 10 Dec: the phone must not look tilted): the lens sits on the screen's normal and
    # the frame's up is the screen's up (see square_roll); the (hidden) head is around this point anyway
    # Mads 10 Dec, second note: a little tilt looks natural (the old eye-line view leaned too far); so the lens leans
    # POV_TILT degrees from the screen normal towards the eyes
    eye = head_pos(P) + Vector((0.10, 0, 0.03)); toe = (eye - c).normalized()
    full = n.angle(toe); k = min(1.0, math.radians(POV_TILT) / full) if full > 1e-4 else 0.0
    d = n.slerp(toe, k) if hasattr(n, 'slerp') else n.lerp(toe, k).normalized()
    return (tuple(c + d.normalized() * 0.66), tuple(c), 44, 2.4, tuple(c), 0.06)
POVU = [Vector((0, 0, 1))]
POV_TILT = 20.0                 # degrees off square (the old eye-line view was 44: too steep)
POV_ROLL = 0.75                 # how much of the screen's own roll the frame takes away (1 = none left)
def pov_weight(t):
    if 7.16 <= t < 22.55: return eio5(rm(t, 7.16, 8.30))
    if 22.55 <= t < 26.25: return 1 - eio5(rm(t, 22.55, 24.05))
    return 0.0
def square_roll(cam, w):
    """turn the camera about its own view axis so its up leans to the screen's up by w (0 = world up)"""
    if w <= 0: return
    m = cam.rotation_euler.to_matrix(); f = -(m @ Vector((0, 0, 1))).normalized()   # (matrix_world is stale here)
    up = Vector((0, 0, 1)).lerp(POVU[0], w)
    x = f.cross(up).normalized(); y = x.cross(f).normalized()
    from mathutils import Matrix
    cam.rotation_euler = Matrix((x, y, -f)).transposed().to_euler()
def slip_cam(t):
    """beat 1: high over the figure's right shoulder, down onto the slip; one slow push"""
    e = eio5(rm(t, 0.0, 4.04))
    s = W(SLIP); far = s + Vector((-0.95, -0.42, 1.12)); near = s + Vector((-0.74, -0.33, 0.86))
    return (tuple(far.lerp(near, e) + drift(t, 0.3, 0.003)), tuple(s + Vector((0.02, 0.02, 0))), 42, 3.2, tuple(s), 0.08)
def ots_cam(t):
    """beat 2: behind the figure's right shoulder, the lifted phone in the upper half, the slip below it"""
    return (tuple(W((-0.80, -0.95, 1.62)) + drift(t, 1.1, 0.003)), tuple(W((0.50, -0.12, 1.02))), 40, 3.2, tuple(W((0.40, -0.05, 1.13))), 0.08)
def lap_cam(t):
    """beat 8: behind the figure's left shoulder onto the laptop screen"""
    lp = S['lap']; c = lp.matrix_world @ Vector((0.18, 0, 0.27))
    return (tuple(W((-0.12, 0.74, 1.40)) + drift(t, 2.2, 0.003)), tuple(c), 50, 3.2, tuple(c), 0.08)
def wide_cam(t):
    """beat 9: the camera pulls up and back: figure, laptop, phone, slip, lamp, the city lights"""
    e = eio5(rm(t, 26.25, 30.2))
    A = lap_cam(t); far = W((-1.9, 1.3, 3.1)); tgt = W((1.12, -0.06, 0.78))   # high enough to see the slip over its head
    return (tuple(Vector(A[0]).lerp(far, e) + drift(t, 3.3, 0.003)), tuple(Vector(A[1]).lerp(tgt, e)), lerp(50, 28, e), lerp(3.2, 4.5, e),
            tuple(Vector(A[4]).lerp(W((0.75, 0.05, 0.95)), e)), 0.1)

def blend_cam(A, B, k):
    L = lambda x, y: tuple(Vector(x).lerp(Vector(y), k))
    return (L(A[0], B[0]), L(A[1], B[1]), lerp(A[2], B[2], k), lerp(A[3], B[3], k), L(A[4], B[4]), lerp(A[5], B[5], k))
def arc(cam, k, side, up=0.1):
    """bend a straight move into an arc past the head (sin bump): side is a world vector"""
    b = math.sin(math.pi * k)
    return (tuple(Vector(cam[0]) + side * b + Vector((0, 0, up * b))),) + tuple(cam[1:])

def camera(t, pov):
    pov = (tuple(Vector(pov[0]) + drift(t, 4.0, 0.0025)),) + tuple(pov[1:])     # the drift runs through the moves too (no pop)
    if t < 4.04: return slip_cam(t)
    if t < 7.16: return blend_cam(slip_cam(4.04), ots_cam(t), eio5(rm(t, 4.10, 5.70)))
    if t < 22.55:
        k = eio5(rm(t, 7.16, 8.30))
        if k < 1: return arc(blend_cam(ots_cam(t), pov, k), k, Vector((0, -0.30, 0)))
        return pov
    if t < 26.25:
        k = eio5(rm(t, 22.55, 24.05))
        return arc(blend_cam(pov, lap_cam(t), k), k, Vector((0, 0.34, 0)))
    return wide_cam(t)

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    env('dark'); P = S['you']
    pov = pov_fixed()                                     # (poses the figure at full lift; the real pose follows)
    lift, face = figure_state(t)
    pose_pawn(P, DO + Vector((0, 0, RUG)), face, 0.003 + 0.004 * (1 + math.sin(t * 1.6)))   # breathing; never below the floor
    pose_arm(P, lift=lift, reach=-0.045 * press_at(t))
    phone_state(P, screen_key(t) if t >= 4.3 else 'phone.000')
    P['plight'].data.energy *= PLK * min(1.0, rm(t, 4.3, 4.6))
    show(S['form'], form_key(t))
    # the tap ring: grows and fades on the touch point
    S['ring'].scale = TINY
    for a, px, py in TAPS:
        k = rm(t, a - 0.04, a + 0.36)
        if 0 < k < 1:
            S['ring'].location = scr828(px, py); s = 0.5 + 0.9 * eo(k); S['ring'].scale = (s, s, s)
            S['ring'].color = (1, 1, 1, 1 - k)
    # the slip lands in the first frames (moving in frame one), bounces once, settles
    loc, rot, _ = drop(t, -0.04, W(SLIP + Vector((-0.22, -0.30, 0.55))), W(SLIP), (0.5, -0.35, SLIP_ROT + 0.9), (0, 0, SLIP_ROT), dur=0.30)
    S['slip'].location = loc; S['slip'].rotation_euler = rot
    cam = camera(t, pov)
    # hide the figure's own body (head, scarf, torso) while the lens is at its eyes; arm, hand and phone stay
    bpy.context.view_layer.update()
    hd = head_pos(P); fwd = Vector((math.cos(face), math.sin(face), 0)); v = Vector(cam[0]) - hd
    lateral = (v - fwd * v.dot(fwd)).length
    c = screen_pose(P)[0]; seg = c - Vector(cam[0]); k = max(0.0, min(1.0, (hd - Vector(cam[0])).dot(seg) / seg.length_squared))
    blocks = (Vector(cam[0]) + seg * k - hd).length < 0.33          # the head would sit between the lens and the screen
    inside = v.length < 0.42 or (v.dot(fwd) > -0.02 and lateral < 0.36) or (blocks and v.length < 0.75)
    hide_self(P, inside)
    jolt = slam(t, [0.26], 0.012)
    aim(S['cam'], cam[0], cam[1], cam[2], cam[3], cam[4], t, shake=cam[5], jolt=jolt)
    square_roll(S['cam'], POV_ROLL * pov_weight(t))

def points():
    return {}

run_long(build, pose, RENDERS, HERE)
