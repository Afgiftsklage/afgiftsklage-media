# reels/launch-01-saadan/blender/shots.py: launch showcase "Sådan virker det", v2 (Mads 11 Dec 2026 on the v1 plate:
# "it should be a human doing it, with actual taps etc." and "the buying its self goes to fast up until the scrolling
# ... make it slower, and more realistic, like you showed in the preview for the desktop version").
# A real woman (shared MakeHuman cast pax_f, pipeline3d/humans) sits at a walnut desk at night. The yellow
# kontrolafgift slip lands on the desk; she lifts her phone in her LEFT hand and goes through the real afgiftsklage.dk
# flow (site 48c, the launch build: tex/phone.*.png) with her RIGHT index finger: every screen change is a visible tap
# or a finger scroll (blender/flow.py), at a human pace. She copies the letter, lowers the phone and pastes it into a
# generic complaint form (plain red bar, no name or logo) on her laptop with two trackpad clicks, and sends it.
# Why the index finger: one-handed thumb taps can't reach the upper left of a phone screen (measured 11 Dec: up to
# 3.5 cm short with human.thumb_at), and careful form filling is done with the other hand's finger anyway.
# Voice: Isabella, the approved take, lines re-spaced for v2 (../vo/vo.json, 38.6 s). Remotion adds captions + end card.
# Built on the long-video kit (pipeline3d/longform/lkit.py: run_long modes, img_plane screens, pro look look=1).
# ONE place (the desk), so NO cuts: one continuous camera, one eased move per beat (Mads 7 + 8 Dec 2026).
#   AFK_HUMANS=/tmp/hum/humans.blend ~/bpyenv/bin/python shots.py -- still 40 16 front@6.0 quiz@9.4   (cloud test stills)
#   blender -b --python shots.py -- seqmb 100 256 all                                               (PC final)
# Checks: SC_HANDCHECK=1 (hand skin vs phone / laptop, want 0), every check run prints LIMITS (joints past human
# range, want 0); SC_CLIP=1 on a check run tests her body against the desk, chair and laptop.
import os, sys, json, math
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
sys.path.insert(0, _D)
from lkit import *
import lkit
import human, limits, flow
if os.environ.get("SC_SMOOTH") == "0": limits.SMOOTH = False   # A/B test only
# her left thumb wraps over the phone's near edge (kit rule, Mads 11 Dec) but only onto the bezel and the screen's
# outer 2 mm: the tick boxes sit 8 mm in from that edge, and she taps them with her right index finger
human.WRAP = dict(human.WRAP, inset=0.0015, deep=0.0055)
from mathutils import Matrix, Quaternion
HERE = _D
for k_, v_ in dict(look=1, city=0.0).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: the re-spaced voice (38.58 s) + 1.6 s for the end card to hold ----------
VO = json.load(open(os.path.join(HERE, '..', 'vo', 'vo.json')))
# v3 (13 Dec 2026, Mads picked option A): a longer opening ("750 kroner i kontrolafgift. Og du synes, den er
# uretfærdig." / "Hvordan klager du? Afgiftsklage.dk viser dig gratis, om du har en sag."). The slip beat is stretched by
# OPEN s with a smooth time warp (no speed jump); from 4.3 s (old clock) on, everything is the v2 animation OPEN s later,
# so v2 frames from old frame 181 on are reused as frame + 51 (see PC-BRIEF section 10). SC_OPEN=0 = the v2 clock.
OPEN = float(os.environ.get('SC_OPEN', '1.7'))
OPEN_A = 0.4                                   # the slip has landed by then; the warp starts here
OPEN_B = 4.3 + OPEN                            # the front page comes in here (new clock)
def tmap(t):
    """new clock -> the animation's (v2) clock: t - OPEN * smoothstep over [OPEN_A, OPEN_B], so speed never jumps"""
    if OPEN <= 0 or t <= OPEN_A: return t
    if t >= OPEN_B: return t - OPEN
    u = (t - OPEN_A) / (OPEN_B - OPEN_A); return t - OPEN * u * u * (3 - 2 * u)
DUR = 40.2 + OPEN
# beats = voice lines; ONE place, so these are not cuts: render ids and checks only (the camera runs straight through)
BEATS = [('slip', 0.0, 4.3), ('front', 4.3, 8.7), ('quiz', 8.7, 13.3), ('verdict', 13.3, 18.2), ('buy', 18.2, 21.9),
         ('letter', 21.9, 27.4), ('laptop', 27.4, 31.4), ('wide', 31.4, 40.2)]
BEATS = [(n, a if a == 0 else round(a + OPEN, 4), round(b + OPEN, 4)) for n, a, b in BEATS]   # on the new clock
for s_ in filter(None, os.environ.get('SC_SPAN', '').split(',')):   # check a part of a beat only: SC_SPAN=slip:0.8:1.4
    n_, a_, b_ = s_.split(':'); BEATS = [(n, float(a_), float(b_)) if n == n_ else (n, a, b) for n, a, b in BEATS]
TL['shot_list'] = BEATS; TL['layout'] = {b[0]: 'reel' for b in BEATS}
kit.configure(dur=DUR, workdir=HERE, seed=2012)
tex_dir(os.path.join(HERE, 'tex'))
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {b[0]: (b[0], 'reel') for b in BEATS}
LOG = kit.LOG

# ---------- what she does when (phone flow: flow.py; the rest here) ----------
LIFT = (3.70, 4.60)                # the phone comes up as "Har du en sag?" starts (4.3)
LOWER = (28.05, 28.80)             # after "Kopiér brevet" the phone goes down, the hand goes to the trackpad
LIFT_LO, LIFT_HI = 0.0, 0.62
CLICKS = [(29.75, 'paste'), (30.75, 'send')]      # "klageformular" 29.56-30.26, "sender" 30.6-31.02
FORMS = [(0.0, 'form.0'), (29.85, 'form.1'), (30.75, 'form.2'), (31.05, 'form.3')]
def form_key(t):
    k = FORMS[0][1]
    for t0, key in FORMS:
        if t >= t0: k = key
    return k

# ---------- the room at real scale (metres; everything relative to DO, she faces +x) ----------
RUG = 0.012
SEAT = Vector((0.27, 0.0, 0.47))                   # cushion point under her hips (human.sit)
TOP = 0.74
DESK_X0, DESK_X1, DESK_Y = 0.50, 1.25, 0.80        # desk top x 0.50..1.25 (her knees go under), y -0.8..0.8
SLIP = Vector((0.72, -0.17, TOP + 0.0012)); SLIP_ROT = -0.35; SLIP_WH = (0.085, 0.153)
LAP = Vector((0.79, 0.02, TOP)); LAP_D, LAP_W = 0.215, 0.31; LID_TILT = 18.0
PAD_C = Vector((-0.062, 0.0, 0.0155))              # trackpad centre in the laptop's frame (x towards the hinge)
LAMP = Vector((1.12, -0.52, TOP))
WALL_X = 1.62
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

def _fabric(name, col, rough=0.9):
    m = mat(name, srgb(col), rough); m['afk_pro'] = 1
    b = m.node_tree.nodes.get('Principled BSDF')
    try: b.inputs['Sheen Weight'].default_value = 0.4
    except Exception: pass
    return m

def build_chair():
    """a dark swivel office chair under her: cushion, back, gas lift, five-star base on casters"""
    fab = _fabric('chair_fab', '#26292e'); blk = mat('chair_blk', srgb('#121315'), 0.35, 0.5); blk['afk_pro'] = 1
    cx = SEAT.x - 0.06
    box('chair_seat', (0.46, 0.47, 0.07), W((cx, 0, SEAT.z - 0.035)), fab, bevel=0.025)
    box('chair_back', (0.06, 0.44, 0.50), W((cx - 0.25, 0, SEAT.z + 0.36)), fab, bevel=0.025, rot=(0, math.radians(-10), 0))
    box('chair_spine', (0.03, 0.06, 0.30), W((cx - 0.24, 0, SEAT.z + 0.06)), blk, rot=(0, math.radians(-25), 0))
    cyl('chair_lift', 0.024, 0.30, W((cx, 0, 0.25)), blk, verts=16)
    for i in range(5):
        a = i * 2 * math.pi / 5 + 0.3
        box('chair_leg', (0.30, 0.04, 0.03), W((cx + 0.15 * math.cos(a), 0.15 * math.sin(a), 0.085)), blk, bevel=0.008, rot=(0, 0, a))
        sph('chair_caster', 0.025, W((cx + 0.29 * math.cos(a), 0.29 * math.sin(a), RUG + 0.025)), blk)

def build(ids, mblur):
    LOG['sets'] = ['desk']
    base16(mblur, night=True)
    S['dk'] = set_desk()                                   # big dark floor plane (dk_top) + key/rim lights at DO
    S['dk']['key'].location = W((0.15, -1.25, 2.55)); kit.aim(S['dk']['key'], W((0.75, 0, TOP))); S['dk']['key'].data.energy = 260
    S['dk']['key'].data.shadow_soft_size = 0.35
    # desk: walnut top on four dark steel legs
    wood = _wood('desk_walnut'); steel = mat('desk_steel', srgb('#1d2024'), 0.35, 0.8); steel['afk_pro'] = 1
    dcx = (DESK_X0 + DESK_X1) / 2; dw = DESK_X1 - DESK_X0
    box('desk_top', (dw, 2 * DESK_Y, 0.035), W((dcx, 0, TOP - 0.0175)), wood, bevel=0.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl('desk_leg', 0.018, TOP - 0.035, W((dcx + sx * (dw / 2 - 0.05), sy * (DESK_Y - 0.05), (TOP - 0.035) / 2)), steel, verts=16)
    build_chair()
    # her: the shared real cast (pax_f, the travelling-yellow sweater), phone in her LEFT hand
    P = human.build('you', 'pax_f', 'real', tints={'sweater': '#f6c419', 'pants': '#283040', 'boots': '#2a2420'})
    human.tune_poles(P); human.add_phone(P, side='l')
    S['you'] = P
    # our screen on her phone (the kit's own plane hidden): the left-hand phone's local +y points at the bottom of the
    # screen as she sees it, so the image is turned 180 degrees (checked 11 Dec 2026)
    P['screen'].hide_render = True; P['screen'].hide_viewport = True
    sw, sh = human.PHONE[0] - 0.008, human.PHONE[1] - 0.012
    S['scr'] = img_plane('you_scr', sw, sh, 'phone.000', P['ph'], (0, 0, human.PHONE[2] / 2 + 0.0006), (0, 0, math.pi), strength=1.0)
    P['mesh'].append(S['scr'])
    # the screen's light on her hand and face (weak, no shadow, never a disc in the glass)
    S['plight'] = light('you_plight', 'AREA', (0, 0, 0.02), 0.0, (0.86, 0.92, 1.0), P['ph'], size=0.07, shadow=False)
    S['plight'].rotation_euler = (math.pi, 0, 0)
    # the slip (alpha: the perforated top edge shows the desk) on a thin paper card
    sl = decal('slip', SLIP_WH[0], SLIP_WH[1], 'slip', None, W(SLIP), (0, 0, SLIP_ROT), 0.35); S['slip'] = sl
    box('slip_card', (SLIP_WH[0] * 0.99, SLIP_WH[1] * 0.958, 0.0005), (0, -SLIP_WH[1] * 0.017, -0.0004), mat('slip_paper', srgb('#e6b52a'), 0.7), sl)
    # laptop (real 13"): aluminium base with a dark keyboard and trackpad, lid tilted back, display-glass screen
    alu = mat('alu', srgb('#b4b8bd'), 0.3, 0.9); alu['afk_pro'] = 1; keys = mat('keys', srgb('#1b1d21'), 0.6)
    lp = empty('laptop', W(LAP)); S['lap'] = lp
    S['lap_base'] = box('lap_base', (LAP_D, LAP_W, 0.015), (0, 0, 0.0075), alu, lp, bevel=0.004)
    box('lap_keys', (0.095, 0.27, 0.001), (0.045, 0, 0.0153), keys, lp)
    S['lap_pad'] = box('lap_pad', (0.075, 0.12, 0.0008), (PAD_C.x, PAD_C.y, 0.0152), mat('pad', srgb('#a9adb2'), 0.55, 0.0), lp)
    hinge = empty('lap_hinge', (LAP_D / 2, 0, 0.015), lp); hinge.rotation_euler = (0, math.radians(LID_TILT), 0); S['hinge'] = hinge
    box('lap_lid', (0.006, LAP_W, 0.205), (0.003, 0, 0.1025), alu, hinge, bevel=0.003)
    box('lap_bezel', (0.001, LAP_W - 0.006, 0.199), (-0.0005, 0, 0.1025), keys, hinge)
    S['form'] = img_plane('lap_scr', 0.285, 0.178, 'form.0', hinge, (-0.0012, 0, 0.106), (math.radians(90), 0, math.radians(-90)), strength=1.0)
    S['lapglow'] = light('lap_glow', 'AREA', (-0.10, 0, 0.11), 1.2, (0.85, 0.9, 1.0), hinge, size=0.25, shadow=False)
    kit.aim(S['lapglow'], hinge.matrix_world @ Vector((-1.0, 0, 0.11)))
    # cursor on the laptop screen (moves to the text field, then to Send): a small dark arrow
    S['cursor'] = img_plane_cursor(hinge)
    # desk lamp: weighted base, a thin arm, a cone head; the warm pool comes from a spot in the head
    lb = mat('lamp_black', srgb('#141518'), 0.4, 0.6); lb['afk_pro'] = 1
    cyl('lamp_base', 0.065, 0.018, W(LAMP + Vector((0, 0, 0.009))), lb, verts=32)
    cyl('lamp_arm', 0.006, 0.40, W(LAMP + Vector((0, 0, 0.21))), lb, verts=12)
    cyl('lamp_arm2', 0.0055, 0.24, W(LAMP + Vector((-0.08, 0.07, 0.43))), lb, rot=(math.radians(-50), math.radians(-45), 0), verts=12)
    head = W(LAMP + Vector((-0.17, 0.15, 0.47)))
    cyl('lamp_head', 0.058, 0.09, head, lb, rot=(math.radians(-30), math.radians(-30), 0), verts=32, r2=0.024)
    sph('lamp_bulb', 0.02, head + Vector((0, 0, -0.035)), mat('bulb', (1, 1, 1), 0.3, emit=(1.0, 0.8, 0.55), es=12.0))
    S['lamp'] = light('lamp_spot', 'SPOT', head + Vector((0, 0, -0.04)), 22, (1.0, 0.78, 0.52), spot_size=1.5, spot_blend=0.6, shadow_soft_size=0.03)
    kit.aim(S['lamp'], W((0.72, -0.18, TOP)))
    # a mug, a pen and a notebook for scale and life
    cyl('mug', 0.042, 0.095, W((1.04, 0.50, TOP + 0.0475)), mat('mug', srgb('#e8e2d6'), 0.3), verts=32)
    cyl('pen', 0.0045, 0.14, W((0.66, 0.30, TOP + 0.0045)), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(-24)), verts=16)
    box('notebook', (0.15, 0.21, 0.012), W((0.68, 0.42, TOP + 0.006)), mat('notebook', srgb('#2c3e50'), 0.7), rot=(0, 0, 0.12), bevel=0.002)
    build_room()
    # display glass on every screen image; the lights at the screens never show as discs in the glass
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith(('phone', 'form')) and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])
        if o.type == 'LIGHT' and o.parent is not None and ('_phone' in o.parent.name or 'hinge' in o.parent.name):
            try: o.visible_glossy = False
            except Exception: pass

def img_plane_cursor(hinge):
    """a mouse arrow drawn as a small mesh just off the laptop screen (black with a white edge)"""
    import bmesh
    me = bpy.data.meshes.new('cursor'); bm = bmesh.new()
    pts = [(0, 0), (0, -0.017), (0.004, -0.0128), (0.0068, -0.019), (0.0092, -0.018), (0.0064, -0.0118), (0.0118, -0.0118)]
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('lap_cursor', me); bpy.context.scene.collection.objects.link(o)
    m = mat('cursor_m', (0.01, 0.01, 0.01), 0.4); m['afk_pro'] = 1; me.materials.append(m)
    o.parent = hinge; o.rotation_euler = (math.radians(90), 0, math.radians(-90))
    o.location = (-0.0022, 0.0, 0.106)
    return o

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
    box('rug', (2.0, 2.6, RUG), W((0.35, 0.0, RUG / 2)), mat('rug', srgb('#2f3846'), 0.95), bevel=0.004)
    X = WALL_X; T = 0.12; Y0, Y1, Z0, Z1 = -1.15, 1.15, 0.95, 2.35
    box('wall_low', (T, 9.0, Z0), W((X, 0, Z0 / 2)), wall)
    box('wall_high', (T, 9.0, 3.0 - Z1), W((X, 0, (Z1 + 3.0) / 2)), wall)
    for ya, yb in ((-4.5, Y0), (Y1, 4.5)):
        box('wall_side', (T, yb - ya, Z1 - Z0), W((X, (ya + yb) / 2, (Z0 + Z1) / 2)), wall)
    box('skirting', (0.02, 9.0, 0.08), W((X - T / 2 - 0.01, 0, 0.04)), frame)
    box('sill', (0.20, Y1 - Y0 + 0.10, 0.03), W((X - 0.05, 0, Z0 - 0.015)), mat('sill', srgb('#d9d6cf'), 0.4))
    for yy in (Y0, -0.38, 0.38, Y1):
        box('win_mull', (0.05, 0.04, Z1 - Z0), W((X, yy, (Z0 + Z1) / 2)), frame)
    for zz in (Z0, 1.85, Z1):
        box('win_tran', (0.05, Y1 - Y0, 0.04), W((X, 0, zz)), frame)
    box('win_glass', (0.01, Y1 - Y0, Z1 - Z0), W((X, 0, (Z0 + Z1) / 2)), _winglass('win_glass'))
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
    box('shelf', (0.30, 0.80, 0.58), W((X - 0.22, -1.75, 0.29)), wd, bevel=0.01)
    for i, (c, h_) in enumerate((('#7a2e2a', 0.24), ('#2c4a6b', 0.27), ('#c9a24a', 0.22), ('#3e5a3a', 0.26), ('#d8d2c4', 0.23))):
        box('book', (0.18, 0.045, h_), W((X - 0.24, -2.02 + i * 0.055, 0.58 + h_ / 2)), mat('book%d' % i, srgb(c), 0.6))
    cyl('pot', 0.12, 0.24, W((X - 0.28, 1.70, 0.12)), mat('pot', srgb('#b5643c'), 0.7), verts=32, r2=0.09)
    leaf = mat('leaf', srgb('#2f5b33'), 0.55)
    for i in range(9):
        a_ = i * 0.7; l_ = rnd.uniform(0.40, 0.70)
        cyl('leaf', 0.032, l_, W((X - 0.28 + 0.11 * math.cos(a_), 1.70 + 0.11 * math.sin(a_), 0.24 + l_ / 2)), leaf,
            rot=(0.5 * math.sin(a_), 0.5 * math.cos(a_), 0), verts=8, r2=0.007)
    lb = bpy.data.materials.get('lamp_black') or mat('lamp_black', srgb('#141518'), 0.4, 0.6)
    cyl('sconce', 0.06, 0.14, W((X - T / 2 - 0.05, -1.75, 1.50)), lb, verts=24, r2=0.045)
    cyl('sconce_glow', 0.048, 0.01, W((X - T / 2 - 0.05, -1.75, 1.43)), mat('sconce_glow', (1, 1, 1), 0.5, emit=(1.0, 0.72, 0.42), es=6), verts=24)
    bpy.ops.object.light_add(type='POINT', location=W((X - T / 2 - 0.10, -1.75, 1.36))); sl = bpy.context.object
    sl.name = 'sconce_light'; sl.data.energy = 25; sl.data.color = (1.0, 0.70, 0.42); sl.data.shadow_soft_size = 0.10
    # the window light: a cool soft area just inside the glass (rim on her hair and shoulders)
    S['dk']['rim'].location = W((X - 0.22, 0.25, 1.75)); kit.aim(S['dk']['rim'], W((0.2, -0.05, 1.1))); S['dk']['rim'].data.energy = 120

# ---------- her motion ----------
SW, SH = human.PHONE[0] - 0.008, human.PHONE[1] - 0.012
PAD_R = 0.0075                     # index bone tip to the pad's skin (the pad touches the glass at h = 0)
HOVER, AWAY_H = 0.024, 0.055       # hover height before a tap; the resting height while she reads
AWAY = (1.12, 0.92)                # where the finger waits while she reads: off the right edge, low (screen u, v)
POINT_F = {'index': (4, 8, 6), 'middle': (55, 95, 60), 'ring': (65, 100, 60), 'pinky': (70, 100, 60)}
POINT_T = dict(swing=-55.0, flat=30.0, j2=30.0, j3=26.0)        # thumb tucked down along the curled fingers: below the phone, off the screen (searched 11 Dec)
TRACK_F = {'index': (8, 18, 10), 'middle': (16, 30, 16), 'ring': (22, 40, 22), 'pinky': (28, 48, 26)}
TRACK_T = dict(swing=-15.0, flat=-20.0, j2=12.0, j3=10.0)
FINGERS = ['%s_0%d_r' % (f, j) for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for j in (1, 2, 3)]
REST_PT = Vector((0.565, -0.40, TOP + float(os.environ.get("SC_REST_DZ", "0.002")))); REST_ALONG = Vector((1.0, 0.35, 0.0))   # her right hand on the desk beside the slip

def lift_at(t):
    up = eio(rm(t, *LIFT)); down = eio(rm(t, *LOWER))
    return LIFT_LO + (LIFT_HI - LIFT_LO) * up - (LIFT_HI - 0.08) * down     # back down, out of the right hand's way

def _finger_keys():
    """keyframes (t, u, v, h) of the fingertip over the phone screen (u, v: 0..1 from the top left as she sees it).
    Each tap: hover over the target ~0.55 s before (a small last adjust), down onto the glass, a short press, up.
    Each scroll: down at 80 % of the screen, the pad drags with the page (flow.scroll_px), lets go. Long reads: the
    finger waits off the lower right edge of the phone, so it never covers what she reads."""
    K = [(5.40, AWAY[0], AWAY[1], AWAY_H)]
    ev = sorted([(a, 'tap', x / flow.W_PX, y / flow.H_PX, 0) for a, x, y, _ in flow.TAPS] +
                [(s[0], 'scroll', flow.TOUCH_U, flow.TOUCH_V, s[3]) for s in flow.SCROLLS])
    prev_end = 5.40
    for a, kind, u, v, D in ev:
        pre = a - (0.55 if kind == 'tap' else 0.32)
        if pre - prev_end > 1.6:                               # a long read: wait away from the screen first
            K += [(prev_end + 0.40, AWAY[0], AWAY[1], AWAY_H), (pre - 0.60, AWAY[0], AWAY[1], AWAY_H)]
        if kind == 'tap':
            K += [(pre, u, v, HOVER), (a - 0.13, u + 0.004, v + 0.003, HOVER * 0.8), (a - 0.015, u, v, 0.0), (a + 0.07, u, v, 0.0),
                  (a + 0.28, u + 0.01, v + 0.01, HOVER)]
            prev_end = a + 0.28
        else:
            vd = v - flow.drag_px(D) / flow.H_PX
            K += [(pre, u + 0.02, v + 0.02, HOVER), (a, u, v, 0.0), ('drag', a, D), (a + flow.TD, u, vd, 0.0),
                  (a + flow.TD + 0.24, u - 0.01, vd - 0.05, HOVER * 1.3)]
            prev_end = a + flow.TD + 0.24
    K.append((prev_end + 0.40, AWAY[0], AWAY[1], AWAY_H))
    return K
FKEYS = _finger_keys()

def finger_at(t):
    """(u, v, h) of the fingertip at t: eased between keyframes; during a drag the pad moves with the page"""
    for i, k in enumerate(FKEYS):
        if k[0] == 'drag':
            _, a, D = k
            if a <= t <= a + flow.TD:
                u, v = FKEYS[i - 1][1], FKEYS[i - 1][2]
                return (u, v - flow.scroll_px(t - a, D) / flow.H_PX, 0.0)
    ks = [k for k in FKEYS if k[0] != 'drag']
    if t <= ks[0][0]: return ks[0][1:]
    for k0, k1 in zip(ks, ks[1:]):
        if k0[0] <= t <= k1[0]:
            if k1[0] - k0[0] < 1e-6: return k1[1:]
            e = eio(rm(t, k0[0], k1[0]))
            return tuple(lerp(k0[j], k1[j], e) for j in (1, 2, 3))
    return ks[-1][1:]

POINT_ON = (5.35, 6.00)            # her hand leaves the desk and comes up to the phone
POINT_OFF = (28.45, 29.20)         # ... and goes down to the trackpad
def point_weight(t):
    return eio5(rm(t, *POINT_ON)) * (1 - eio5(rm(t, *POINT_OFF)))

def screen_frame(P):
    mw = P['ph'].matrix_world; R3 = mw.to_3x3().normalized()
    n = (R3 @ Vector((0, 0, 1))).normalized(); up = -(R3 @ Vector((0, 1, 0))).normalized(); right = -(R3 @ Vector((1, 0, 0))).normalized()
    return mw.translation.copy(), n, up, right
def screen_point(P, u, v, h=0.0):
    c, n, up, right = screen_frame(P)
    return c + right * ((u - 0.5) * SW) + up * ((0.5 - v) * SH) + n * (human.PHONE[2] / 2 + 0.0006 + PAD_R + h)

def _set_fingers(qs):
    pb = S['you']['arm'].pose.bones
    for b, q in zip(FINGERS, qs): pb[b].rotation_mode = 'QUATERNION'; pb[b].rotation_quaternion = q
def _get_fingers():
    pb = S['you']['arm'].pose.bones
    return [pb[b].rotation_quaternion.copy() for b in FINGERS]
def _get_arm():
    T = S['you']['T']
    pb = S['you']['arm'].pose.bones     # + the forearm roll limits.fix_wrist may have put on the lower arm
    return (T['hd_r'].location.copy(), T['hd_r'].rotation_euler.to_quaternion(), T['el_r'].location.copy(), _get_fingers(),
            pb['lowerarm_r'].matrix_basis.to_quaternion())
def _set_arm(A):
    P = S['you']; T = P['T']; pb = P['arm'].pose.bones
    T['hd_r'].location = A[0]; T['hd_r'].rotation_euler = A[1].to_euler(); T['el_r'].location = A[2]
    for b in ('upperarm_', 'lowerarm_', 'hand_'): pb[b + 'r'].matrix_basis = Matrix.Identity(4)
    pb['lowerarm_r'].constraints['IK'].influence = 1.0; pb['hand_r'].constraints['Copy Rotation'].influence = 1.0
    _set_fingers(A[3])
    if len(A) > 4:
        pb['lowerarm_r'].rotation_mode = 'QUATERNION'; pb['lowerarm_r'].rotation_quaternion = A[4]
def _mix_arm(A, B, k):
    def sl(q0, q1):
        if q0.dot(q1) < 0: q1 = -q1
        return q0.slerp(q1, k)
    return (A[0].lerp(B[0], k), sl(A[1], B[1]), A[2].lerp(B[2], k), [sl(a, b) for a, b in zip(A[3], B[3])], sl(A[4], B[4]))

def point_pose(P, X, n=None, phi=90.0, kin=0.3, fingers=POINT_F, thumb=POINT_T, el=None, fix=False):
    """right index tip on world point X. Phone: the finger continues her forearm, tipped kin into the screen, palm
    turned phi about the finger so the wrist stays in range (searched 11 Dec 2026: hand hits 0, joints over 0 on every
    tap spot). Trackpad: n = up, palm down (phi 0), fingers resting curled."""
    T = P['T']; pb = P['arm'].pose.bones
    for f, (a1, a2, a3) in fingers.items():
        for j, a in ((1, a1), (2, a2), (3, a3)): human._curl(P, '%s_0%d_r' % (f, j), math.radians(a), 'r')
    human._thumb_set(P, 'r', thumb)
    if n is None: _, n, _, _ = screen_frame(P)
    Bm = human._body_mw(P); Bi = Bm.inverted(); B3 = Bi.to_3x3().normalized()
    sh = Bm @ P['rest']['upperarm_r']
    f = (X - (sh + Vector((0, 0, -0.30)))).normalized()
    wrist = Bi @ (X - f * 0.17)
    el = Vector((-0.30, -0.55, P['rest']['upperarm_r'].z - 0.45)) if el is None else el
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

def track_pose(P, t, lift=0.0):
    """right index fingertip on the trackpad (the other fingers resting curled beside it); a click sinks it 2 mm.
    lift: the hand arcs in from above on its way from the phone"""
    X = pad_point(t) + Vector((0, 0, PAD_R - 0.0025 * click_press(t) + lift))
    z = P['rest']['upperarm_r'].z
    els = {'a': Vector((-0.30, -0.55, z - 0.45)), 'b': Vector((0.0, -0.6, z - 0.6)), 'c': Vector((-0.2, -0.3, z - 0.8)), 'd': Vector((0.1, -0.8, z - 0.3)), 'e': Vector((0.2, -0.3, z - 0.7))}
    # searched 11 Dec 2026 (220 poses): palm turned -60 deg, finger tipped 0.3 down, wrist kept in range -> joints over 0, hand hits 0
    point_pose(P, X, n=Vector((0, 0, 1)), phi=float(os.environ.get('SC_TPHI', '-60')), kin=float(os.environ.get('SC_TKIN', '0.3')), fingers=TRACK_F, thumb=TRACK_T,
               el=els[os.environ.get('SC_TEL', 'a')], fix=os.environ.get('SC_TFIX', '1') == '1')

def rest_pose(P, pt, along=REST_ALONG, press=0.0, curl=0.0):
    """right palm flat on the desk / trackpad (human.hand_on); press sinks the index for a click"""
    human.hand_on(P, 'r', pt, Vector((0, 0, 1)), along, k=1.0)   # kit 1f79ff2: real palm flat, may yaw about the normal
    if curl or press:
        human._curl(P, 'index_02_r', math.radians(14 + 16 * press), 'r'); human._curl(P, 'index_03_r', math.radians(8 + 10 * press), 'r')

# the trackpad: where her fingertips rest; the hand slides with the cursor (gain 3.2: pad metres -> screen metres)
CUR = [(28.90, 0.56, 0.64), (29.35, 0.56, 0.64), (29.70, 0.44, 0.60), (30.05, 0.44, 0.60), (30.62, 0.775, 0.925), (40.0, 0.775, 0.925)]
def cursor_at(t):
    if t <= CUR[0][0]: return CUR[0][1:]
    for a, b in zip(CUR, CUR[1:]):
        if a[0] <= t <= b[0]:
            e = eio(rm(t, a[0], b[0])); return (lerp(a[1], b[1], e), lerp(a[2], b[2], e))
    return CUR[-1][1:]
def pad_point(t):
    u, v = cursor_at(t)
    lp = S['lap'].matrix_world
    du, dv = (u - 0.56) * 0.285 / 3.2, (v - 0.64) * 0.178 / 3.2
    return lp @ (PAD_C + Vector((-dv, -du, 0.0)) + Vector((0, 0, 0.0008)))     # the index fingertip on the pad
def click_press(t):
    return max([math.sin(math.pi * rm(t, a - 0.06, a + 0.12)) if a - 0.06 <= t <= a + 0.12 else 0.0 for a, _ in CLICKS] + [0.0])

# her resting right hand (0-6 s): hand_on's wrist search runs per frame and, with her breathing, flips between two
# near-equal answers (cost 1.3 vs 4.1): the hand jumped 7-8 mm and the fingertips 2 cm between frames (Mads 13 Dec:
# "her arms twitching like crazy"). Now it is solved ONCE, on the body as posed at REST_REF, and held: no search per frame.
REST_REF = 1.2
_REST = {}
def rest_arm(P, t):
    if 'A' not in _REST:
        human.sit(P, W(SEAT), 0.0, REST_REF, RUG, 1.0, hands='keep', breathe=0.5, recline=0.05)
        human.hold_phone(P, lift=lift_at(REST_REF), reach=0.0, side='l')
        rest_pose(P, W(REST_PT)); _REST['A'] = _get_arm()
        pose_body(P, t)                                     # back to the frame being posed
    return _REST['A']

def rest_fingers(P):
    """the four fingers flat on the desk again (hand_on's angles) so the kit's slow living-finger drift plays on the
    held hand: still alive, never a jump (the drift is smooth in time; only the wrist search jumped)"""
    if not human.HAND_ON_PALM: return
    FL = human._flat_fingers(P, 'r')
    for f in ('index', 'middle', 'ring', 'pinky'):
        for j in (1, 2, 3): human._curl(P, '%s_0%d_r' % (f, j), FL[f][j - 1], 'r')

def pose_body(P, t):
    human.sit(P, W(SEAT), 0.0, t, RUG, 1.0, hands='keep', breathe=0.5, recline=lerp(0.05, -0.07, eio(rm(t, 28.1, 29.1))))   # leans in to the laptop
    human.hold_phone(P, lift=lift_at(t), reach=-0.7 * eio(rm(t, *LOWER)), side='l')   # lowered, drawn in close to her: clear of the desk edge

def pose_her(t):
    P = S['you']
    pose_body(P, t)
    wp = point_weight(t)
    A = B = None
    if wp < 1:
        if t < 20:
            if os.environ.get('SC_REST_EVERY') == '1': rest_pose(P, W(REST_PT))   # v2: re-solved every frame (twitched)
            else: _set_arm(rest_arm(P, t)); rest_fingers(P)
            if os.environ.get('SC_BDBG'):
                bpy.context.view_layer.update(); pb_ = P['arm'].pose.bones; M_ = P['arm'].matrix_world
                print('BDBG', round(t, 3), {b: tuple(round(x, 3) for x in (M_ @ pb_[b].tail)) for b in ('lowerarm_r', 'hand_r', 'index_03_r', 'middle_03_r', 'ring_03_r', 'pinky_03_r', 'thumb_03_r')})
            if os.environ.get('SC_WDBG'): print('WDBG', round(t, 3), P.get('wrist_sols', {}).get('r'))
        else:
            track_pose(P, t, lift=0.08 * wp)
        A = _get_arm()
    if wp > 0:
        u, v, h = finger_at(t)
        if t > 27.0: h += 0.10 * math.sqrt(1 - wp)   # going to the laptop: the finger lifts clear of the phone as the arm leaves
        # near the screen's left edge (the tick boxes) the palm turns flatter, or her curled fingers touch the phone
        # (searched 11 Dec 2026: phi 45 + wrist kept in range -> hits 0, joints over 0 at all three ticks)
        point_pose(P, screen_point(P, u, v, h), phi=lerp(45.0, 90.0, eio(rm(u, 0.15, 0.35))), fix=True)
        B = _get_arm()
    if A and B: _set_arm(_mix_arm(A, B, wp))
    elif A: _set_arm(A)
    # what her right hand may not pass through: the phone while pointing, the laptop at the pad, both on the way between
    P['held']['r'] = ([P['ph']], 'phone') if wp >= 1 else ([S['lap_base'], S['lap_pad']], 'flat') if wp <= 0 else ([P['ph'], S['lap_base'], S['lap_pad']], 'phone')
    if os.environ.get('SC_DBG'):
        bpy.context.view_layer.update(); pb = P['arm'].pose.bones; M = P['arm'].matrix_world
        print('DBG t=%.2f wp=%.2f tip=%s pad=%s lim=%s hand=%s' % (t, wp, tuple(round(x, 3) for x in M @ pb['index_03_r'].tail), tuple(round(x, 3) for x in pad_point(t)), limits.check(P).get('joints') if limits.check(P)['over'] else 0, {k: v for k, v in human.hand_check(P)['per'].items() if v} if 'held' in P else '-'))
    # where she looks: the slip, then her phone, then the laptop
    k1 = eio(rm(t, 3.55, 4.35)); k2 = eio(rm(t, 28.2, 29.1))
    pitch = lerp(lerp(0.62, 0.42, k1), 0.30, k2); yaw = lerp(lerp(-0.42, 0.10, k1), 0.0, k2)
    human.look(P, pitch + 0.01 * math.sin(t * 0.8), yaw + 0.015 * math.sin(t * 0.55))

# ---------- the camera (one continuous camera, one eased move per beat) ----------
POV_D, POV_LENS, POV_TILT, POV_ROLL, POV_FS = 0.30, 46.0, 20.0, 0.75, 16.0
_POV = {}
def pov_ref():
    """her view onto the phone, taken once from the held phone at full lift (the camera never follows the small
    breathing sway or the taps): the lens 20 degrees off the screen normal towards the phone's bottom edge (Mads 10 Dec:
    a little tilt looks natural, never dead flat, never steep), the frame's up leaning to the screen's up"""
    if 'cam' in _POV: return _POV['cam']
    P = S['you']
    human.sit(P, W(SEAT), 0.0, 0.0, RUG, 1.0, hands='keep', breathe=0.0); human.hold_phone(P, lift=LIFT_HI, side='l')
    bpy.context.view_layer.update()
    c, n, up, right = screen_frame(P)
    d = (n * math.cos(math.radians(POV_TILT)) - up * math.sin(math.radians(POV_TILT))).normalized()
    tgt = c + up * 0.012
    _POV['up'] = up.copy()
    _POV['cam'] = (tuple(c + d * POV_D), tuple(tgt), POV_LENS, POV_FS, tuple(c), 0.03)
    return _POV['cam']
def square_roll(cam, w):
    """turn the camera about its own view axis so its up leans to the screen's up by w (0 = world up)"""
    if w <= 0: return
    m = cam.rotation_euler.to_matrix(); f = -(m @ Vector((0, 0, 1))).normalized()   # (matrix_world is stale here)
    up = Vector((0, 0, 1)).lerp(_POV['up'], w)
    x = f.cross(up).normalized(); y = x.cross(f).normalized()
    cam.rotation_euler = Matrix((x, y, -f)).transposed().to_euler()

def cam_slip(t):
    """beat 1: high over her right shoulder, down onto the slip as it lands; one slow push"""
    e = eio5(rm(t, 0.0, 4.0)); s = W(SLIP)
    far = W((0.14, -0.50, 1.30)); near = W((0.30, -0.42, 1.10))
    return (tuple(far.lerp(near, e) + drift(t, 0.3, 0.002)), tuple(s + Vector((0.0, 0.02, 0))), 40, 4.0, tuple(s), 0.03)
def lap_screen():
    return S['hinge'].matrix_world @ Vector((-0.0012, 0, 0.106))
def cam_lap(t):
    """beat 7: over her right shoulder onto the laptop screen; her hand on the trackpad, the phone low in her left"""
    c = lap_screen()
    p = tuple(float(x) for x in os.environ['SC_LAPCAM'].split(',')) if os.environ.get('SC_LAPCAM') else LAPCAM
    return (tuple(W(p) + drift(t, 2.2, 0.002)), tuple(c + Vector((-0.02, 0, -0.035))), 42, 5.6, tuple(c), 0.03)
LAPCAM = (0.42, -0.46, 1.20)     # 11 Dec: further right, so her finger on the trackpad and the slip show
def cam_wide(t):
    """beat 8: the camera pulls up and back: her at the desk, laptop, phone, slip, lamp, the city at night"""
    e = eio5(rm(t, 31.4, 35.8))
    A = cam_lap(t); far = W((-1.05, -1.40, 1.72)); tgt = W((0.75, 0.0, 0.86))
    return (tuple(Vector(A[0]).lerp(far, e) + drift(t, 3.3, 0.002)), tuple(Vector(A[1]).lerp(tgt, e)), lerp(40, 27, e), lerp(5.6, 6.3, e),
            tuple(Vector(A[4]).lerp(W((0.45, 0.0, 1.0)), e)), 0.03)
def blend_cam(A, B, k):
    L = lambda x, y: tuple(Vector(x).lerp(Vector(y), k))
    return (L(A[0], B[0]), L(A[1], B[1]), lerp(A[2], B[2], k), lerp(A[3], B[3], k), L(A[4], B[4]), lerp(A[5], B[5], k))
def arc(cam, k, side, up=0.0):
    b = math.sin(math.pi * k)
    return (tuple(Vector(cam[0]) + side * b + Vector((0, 0, up * b))),) + tuple(cam[1:])
POV_IN = (4.05, 5.65); POV_OUT = (28.00, 29.45)
def pov_weight(t):
    return eio5(rm(t, *POV_IN)) * (1 - eio5(rm(t, *POV_OUT)))
def camera(t):
    pov = pov_ref(); pov = (tuple(Vector(pov[0]) + drift(t, 4.0, 0.0015)),) + tuple(pov[1:])
    if t < POV_IN[0]: return cam_slip(t)
    if t < POV_IN[1]:
        k = eio5(rm(t, *POV_IN)); return arc(blend_cam(cam_slip(POV_IN[0]), pov, k), k, Vector((0, -0.10, 0)), 0.04)
    if t < POV_OUT[0]: return pov
    if t < 31.4:
        k = eio5(rm(t, *POV_OUT)); return arc(blend_cam(pov, cam_lap(t), k), k, Vector((0, -0.10, 0)), 0.03)
    return cam_wide(t)

def head_hidden(P, cam):
    """hide her head while the lens is at or near her eyes (or her head would sit between the lens and what it sees)"""
    eye = human.eye_world(P); hd = eye + (eye - Vector((P['root'].location.x, P['root'].location.y, eye.z))).normalized() * -0.07
    c = Vector(cam[0]); tg = Vector(cam[1]); seg = tg - c
    k = max(0.0, min(1.0, (hd - c).dot(seg) / max(seg.length_squared, 1e-9)))
    blocks = (c + seg * k - hd).length < 0.14
    d = (c - hd).length
    return d < 0.28 or (blocks and d < 0.65)

# ---------- every frame ----------
_HER = {}
def pose(scene, *args):
    t = tmap(scene.frame_current_final / FPS)              # the animation's clock (see tmap)
    env('dark'); P = S['you']
    cam = camera(t)                                         # (pov_ref poses her once at the start; the real pose follows)
    # seqmb renders each frame 5-24 times across a 0.35-frame shutter (12 ms): her pose is worked out once per frame,
    # at the frame, and held through the shutter (posing her costs ~7-11 s of CPU; at 12 ms she moves < 1 mm). The camera,
    # screens, slip and cursor still follow every sub-render. SC_POSE_EVERY=1 poses her on every sub-render as before.
    fk = scene.frame_current if (kit.argv and kit.argv[0] == 'seqmb' and os.environ.get('SC_POSE_EVERY') != '1') else None
    if fk is None or _HER.get('f') != fk:
        pose_her(tmap(fk / FPS) if fk is not None else t); _HER['f'] = fk
    show(S['scr'], flow.screen_key(t) if t >= 4.3 else 'phone.000')
    S['plight'].data.energy = 0.22 * min(1.0, rm(t, 4.3, 4.6))
    show(S['form'], form_key(t))
    # the cursor on the laptop screen (hinge frame: screen right = -y, up = +z)
    u, v = cursor_at(t)
    S['cursor'].location = (-0.0022, -(u - 0.5) * 0.285, 0.106 + (0.5 - v) * 0.178)
    S['cursor'].scale = (0.62, 0.62, 0.62) if t >= 28.6 else TINY
    # the slip lands in the first frames (moving in frame one), bounces once, settles
    loc, rot, _ = drop(t, -0.04, W(SLIP + Vector((-0.10, -0.14, 0.26))), W(SLIP), (0.5, -0.35, SLIP_ROT + 0.9), (0, 0, SLIP_ROT), dur=0.30)
    S['slip'].location = loc; S['slip'].rotation_euler = rot
    if os.environ.get('SC_PDBG'):
        c_, n_, u_, r_ = screen_frame(P); print('PDBG t=%.3f c=%s n=%s cam=%s' % (t, tuple(round(x, 3) for x in c_), tuple(round(x, 3) for x in n_), tuple(round(x, 3) for x in cam[0])))
    hh = head_hidden(P, cam)
    if P.get('hh') != hh:
        human.hide_head(P, hh); P['hh'] = hh
        if kit.argv and kit.argv[0] in ('check', 'motion'): print('HEAD', 'hidden' if hh else 'shown', round(t, 3))
    aim(S['cam'], cam[0], cam[1], cam[2], cam[3], cam[4], t, shake=cam[5])
    square_roll(S['cam'], POV_ROLL * pov_weight(t))
    bpy.context.view_layer.update()                         # the grip fits change the scene mid-pose: render what we posed
    if kit.argv[0] == 'check' or os.environ.get('SC_HANDCHECK'):
        L = limits.check(P); LOG['lim_n'] = LOG.get('lim_n', 0) + 1
        if L['over']: LOG.setdefault('limits', []).append([round(t, 3), L['over'], L.get('joints')]); print('LIMIT', round(t, 3), L.get('joints'))
        # check runs only (nothing renders): the ~125 shrunk-away screen layers are skipped so the check stays fast
        off = [o for o in lkit.LAYERS.get(S['scr'].name, {}).values() if o.scale.x < 0.01 and not o.hide_viewport]
        for o in off: o.hide_viewport = True
        r = human.hand_check(P); LOG['hand_n'] = LOG.get('hand_n', 0) + 1
        for o in off: o.hide_viewport = False
        if r['hits']: LOG.setdefault('hand', []).append([round(t, 3), r['hits'], r['per']]); print('HAND', round(t, 3), r['hits'], {k: v for k, v in r['per'].items() if v})
        if os.environ.get('SC_CLIP'): body_clip(t)

def body_clip(t):
    """her skin and clothes against the desk, chair back, laptop and slip (BVH triangle overlap), for check runs"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    def tree(o):
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
        tr = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons], epsilon=0.0)
        ev.to_mesh_clear(); return tr
    P = S['you']
    hers = [o for o in P['mesh'] if o.type == 'MESH' and not o.hide_render and o not in (P['ph'], S['scr'], P['screen'])]
    things = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('desk_top', 'chair_back', 'lap_base', 'lap_lid', 'slip_card', 'mug', 'notebook')]
    T = {o.name: tree(o) for o in things}
    for h in hers:
        th = tree(h)
        for o in things:
            pairs = th.overlap(T[o.name]); n = len(pairs)
            if n:
                LOG.setdefault('clip', []).append([round(t, 3), h.name, o.name, n])
                ev = h.evaluated_get(dg); me = ev.to_mesh(); mw = h.matrix_world
                c = sum((mw @ me.polygons[a].center for a, _ in pairs), Vector()) / n; ev.to_mesh_clear()
                print('CLIP', round(t, 3), h.name, o.name, n, 'at', tuple(round(x, 3) for x in c))
                if os.environ.get('SC_CLIPG'):   # which bones the overlapping skin follows
                    gn = {g.index: g.name for g in h.vertex_groups}; cnt = {}
                    for a, _ in pairs:
                        v = h.data.vertices[h.data.polygons[a].vertices[0]]
                        bg = [g for g in v.groups if gn.get(g.group, '') in S['you']['arm'].pose.bones]
                        if bg: g = max(bg, key=lambda g: g.weight); cnt[gn.get(g.group, '?')] = cnt.get(gn.get(g.group, '?'), 0) + 1
                    print('CLIPG', round(t, 3), sorted(cnt.items(), key=lambda x: -x[1])[:6])

def points():
    return {}

def _summary():
    print('LIMITS', len(LOG.get('limits', [])), 'frames over of', LOG.get('lim_n', 0))
    print('HANDCHECK', sum(h[1] for h in LOG.get('hand', [])), 'hits in', len(LOG.get('hand', [])), 'of', LOG.get('hand_n', 0), 'hand checks')
    if os.environ.get('SC_CLIP'): print('BODYCLIP', len(LOG.get('clip', [])), 'overlaps')

run_long(build, pose, RENDERS, HERE)
if os.environ.get('SC_SUBTEST'):   # cloud test of the once-per-frame pose: does a frame_set alone keep her pose? how far off is it?
    import numpy as np, time as _tm
    sc = bpy.context.scene; body = [o for o in S['you']['mesh'] if o.name.endswith('body')][0]
    def verts():
        dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
        a = np.array([tuple(body.matrix_world @ v.co) for v in me.vertices]); ev.to_mesh_clear(); return a
    print('ACTION', S['you']['arm'].animation_data.action if S['you']['arm'].animation_data else None)
    for f in [int(x) for x in os.environ['SC_SUBTEST'].split(',')]:
        bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
        kit.argv[0] = 'seqmb'; _HER.clear()
        t0 = _tm.time(); sc.frame_set(f, subframe=0.0); tp = _tm.time() - t0; a0 = verts()
        t0 = _tm.time(); sc.frame_set(f, subframe=0.35); th = _tm.time() - t0; a1 = verts()
        os.environ['SC_POSE_EVERY'] = '1'; sc.frame_set(f, subframe=0.35); a2 = verts(); os.environ.pop('SC_POSE_EVERY')
        bpy.app.handlers.frame_change_pre.clear()
        print('SUBTEST f %d pose %.1fs held %.2fs | held vs frame max %.2f mm | held vs full sub max %.2f mm' % (f, tp, th, 1000 * np.abs(a1 - a0).max(), 1000 * np.linalg.norm(a1 - a2, axis=1).max()))
if kit.argv and kit.argv[0] == 'check': _summary()
