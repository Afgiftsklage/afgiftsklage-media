# reels/27-han-sagde-ja/blender/shots.py: Reel 27 "Han sagde ja" (Metro, 2 x 750 kr., decision 25-0497/0500) as Blender
# plates in the pro look (pipeline3d/blender/LOOK.md). Mads, 10 Dec 2026: the 3 Dec cloud cut is set aside; rebuild in
# Blender with today's method (pc-queue/BRIEF-CHECKLIST.md). This first version poses the key beats for preview stills
# (Mads asked for up to 8 before the PC render); the full motion pass follows when Reel 27's PC turn comes.
# Clock: the approved voice edit (../remotion/src/timeline.json). Slip, ticket screen, board, letter, stamp and scanner
# screens are the cut's own drawings, baked to tex/*.png by ../remotion/bake.mjs. Remotion draws captions, chips, the
# end card and the "historie 27" tag on top.
# Built on the long-video kit (pipeline3d/longform/lkit.py: Mads's hand v2.1, the walk-in metro station, the desk,
# the token figures) and Reel 19's v5 lifts (light station with glass platform screen doors, white closed carriage
# with glass windows, walnut desk, display-glass phone screens).
#   ~/bpyenv/bin/python shots.py -- still 50 32 hook@1.2 ticket@12.6      (cloud preview stills)
#   blender -b --python shots.py -- seqmb 100 256 all                     (PC final, after the motion pass)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, lf, metro, hand
from mathutils import Quaternion, Matrix
HERE = _D
for k_, v_ in dict(look=1, city=0.0).items(): kit.K.setdefault(k_, v_)

_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=27)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
FIGS = []
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P

def alpha_mat(key, strength=1.0):
    """an image with transparency (badge, stamp, marker ring): emission from the image, alpha from its alpha"""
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
    IMG[name] = m
    return m
def decal(name, w, h, key, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength))
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o
def glow_plane(name, w, h, col, strength, parent=None):
    """a flat emissive card (marker strokes, the purple frame); its strength is set per frame through o.color.a"""
    m = mat('gp_' + name, col, 0.5, emit=col, es=strength)
    o = box(name, (w, h, 0.0015), (0, 0, -100), m, parent)
    return o
TINY = (1e-4, 1e-4, 1e-4)
def vis(o, on, s=1.0):
    o.scale = (s, s, s) if on and s > 1e-4 else TINY


def blend_cam(A, B, k):
    """camera A -> B by k (0..1): positions, aim point, lens, f-stop and focus all eased together (a pan/dolly hand-over)"""
    L = lambda x, y: tuple(Vector(x).lerp(Vector(y), k))
    out = (L(A[0], B[0]), L(A[1], B[1]), lerp(A[2], B[2], k), lerp(A[3], B[3], k), L(A[4], B[4]),
           lerp(A[5] if len(A) > 5 else 0.3, B[5] if len(B) > 5 else 0.3, k))
    return out + tuple(B[6:])

SCRK = float(os.environ.get("R27_SCRK", "0.42")); PLK = float(os.environ.get("R27_PLK", "0.35"))
_tex_mat0 = lkit.tex_mat
def _screen_mat(key, strength=1.0, rough=0.35):
    if not key.startswith('phone'): return _tex_mat0(key, strength, rough)
    name = 'tx_%s_scr%.2f' % (key, SCRK)
    if name in lkit.IMG: return lkit.IMG[name]
    m = _tex_mat0(key, strength, rough).copy(); m.name = name
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    for l in list(nt.links):
        if l.to_node == bs and l.to_socket.name == 'Base Color': nt.links.remove(l)
    bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Emission Strength'].default_value = SCRK
    try: bs.inputs['Coat Weight'].default_value = 0.35
    except Exception: pass
    m['afk_pro'] = 1; lkit.IMG[name] = m
    return m
lkit.tex_mat = _screen_mat
_phone_state0 = phone_state
def phone_state(P, key, glow=None, t=0.0):
    _phone_state0(P, key, glow, t)
    if 'plight' in P: P['plight'].data.energy *= PLK

def _glass(name, tint=(0.92, 0.97, 0.98), rough=0.02):
    m = mat(name, tint, rough); b = m.node_tree.nodes.get('Principled BSDF')
    for k, v in (('Transmission Weight', 1.0), ('IOR', 1.45), ('Coat Weight', 0.4)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    m['afk_pro'] = 1; return m
def _recolor(key, hexcol, rough=None):
    m = M.get(key)
    if m is None: return
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*srgb(hexcol), 1)
    if rough is not None: b.inputs['Roughness'].default_value = rough
def lift_station():
    """a light Copenhagen-style underground station: pale concrete, a polished stone floor, full-height glass
    platform screen doors along the edge (gaps at the train's doors, leaves slide with the train doors)"""
    import look
    _recolor('stwall', '#c3c7c5', 0.6); _recolor('pillar', '#d3d5d2', 0.45); _recolor('stceil', '#8e9597', 0.8)
    _recolor('mface', '#9aa0a2', 0.6)
    try: look.ground(M['stfloor'], 'granite_tile', 1.3, (0.95, 0.97, 1.0), wet=0.28, puddle=0.0, fallback=(0.35, 0.37, 0.39), frough=0.22); M['stfloor']['afk_pro'] = 1
    except Exception as e: LOG.setdefault('lift_err', []).append('floor: %s' % e)
    root = lf.ST['root']; gl = _glass('psd_glass'); st = mat('psd_steel', srgb('#8f9699'), 0.3, 0.8); st['afk_pro'] = 1
    hd = mat('psd_head', srgb('#2b3034'), 0.4, 0.5); hd['afk_pro'] = 1
    ind = mat('psd_lamp', (1, 1, 1), 0.3, emit=(1.0, 0.82, 0.5), es=6.0)
    Y = 0.34; H = 2.15; L = 60.0; gaps = [(d - 0.8, d + 0.8) for d in lf.DOORS]
    edges = [-L / 2] + [g for ab in gaps for g in ab] + [L / 2]
    for i in range(0, len(edges), 2):
        a_, b_ = edges[i], edges[i + 1]; n = max(1, int(round((b_ - a_) / 1.8))); w = (b_ - a_) / n
        for j in range(n):
            c = a_ + w * (j + 0.5)
            box('psd_pane', (w - 0.07, 0.02, H - 0.06), (c, Y, H / 2), gl, root)
            box('psd_post', (0.07, 0.07, H), (a_ + w * j, Y, H / 2), st, root)
        box('psd_post', (0.07, 0.07, H), (b_, Y, H / 2), st, root)
    box('psd_header', (L, 0.16, 0.34), (0, Y, H + 0.17), hd, root, bevel=0.02)
    box('psd_band', (L, 0.01, 0.025), (0, Y + 0.085, H + 0.05), mat('psd_band', (1, 1, 1), 0.3, emit=(0.85, 0.93, 1.0), es=4.0), root)
    S['psd'] = []
    for d in lf.DOORS:
        box('psd_ind', (0.5, 0.012, 0.05), (d, Y + 0.09, H + 0.2), ind, root)
        for sg in (-1, 1):
            lv = box('psd_leaf', (0.8, 0.025, H - 0.05), (d + sg * 0.4, Y - 0.04, (H - 0.05) / 2), gl, root)
            box('psd_lframe', (0.04, 0.03, H - 0.05), (-sg * 0.38, 0, 0), st, lv)
            S['psd'].append((lv, d, sg))
    for nm in ('st_key',):
        o = bpy.data.objects.get(nm)
        if o: o.data.energy *= 1.35
def lift_carriage():
    """glass in the car windows, so the tunnel lights rush past outside"""
    gl = _glass('car_glass', (0.85, 0.9, 0.92), 0.04)
    for o in bpy.data.objects:
        if o.name.startswith(('ca_winF', 'ca_winN2')):
            o.data.materials.clear(); o.data.materials.append(gl)
def _wood(name):
    """dark walnut desk top, procedural grain (no texture file), a light clear coat"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 4.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 1.6; wv.wave_profile = 'SAW'
    wv.inputs['Detail'].default_value = 3.0
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.55
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb('#2a1a10'), 1); cr.color_ramp.elements[1].color = (*srgb('#3e2817'), 1)
    nt.links.new(mx.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.5
    try: b.inputs['Coat Weight'].default_value = 0.2; b.inputs['Coat Roughness'].default_value = 0.25
    except Exception: pass
    m['afk_pro'] = 1; return m
def lift_desk():
    """a walnut desk under a warm lamp; a pen and a mug at the edge for scale; soft city lights far behind"""
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(_wood('desk_walnut'))
    D = S['dk']
    if D.get('key'): D['key'].data.energy *= 1.15
    # the lamp's warm pool, plus a cool window light from the far side for shape
    light('dk_win', 'AREA', (DO.x - 3.0, DO.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], DO)
    pen = cyl('dk_pen', 0.0055, 0.15, (DO.x + 0.62, DO.y - 0.38, 0.0055), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(28)), verts=16)
    bm = mat('bokeh', (1, 1, 1), 0.5, emit=(1.0, 0.78, 0.5), es=8.0)
    import random; rnd = random.Random(19)
    for i in range(26):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        o = bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=(DO.x + r * math.sin(ang), DO.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)))
        ob = bpy.context.object; ob.name = 'dk_bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))
# =====================================================================================================================
# Reel 27
# =====================================================================================================================
AO = Vector((0, 700, 0))      # the airport arrivals hall (new set)
CF = 0.45                     # carriage floor (metro.build_carriage, local)
FACE_TRACK = math.radians(-90)
SETS = {'station': ('hook', 'hookB', 'ask', 'yes', 'tip', 'send'), 'desk': ('fine', 'klage', 'vote'),
        'hall': ('hall', 'ticket'), 'car': ('check', 'red', 'two')}
def set_of(sid): return next(k for k, v in SETS.items() if sid in v)
def sets_for(rid): return {set_of(RENDERS[rid][0])}
FINED = ('you', 'p2')
# station: you and the steward talk on the platform by the open middle door (x = 0); the group waits behind you
P_ST = MO + Vector((0.55, 1.05, 0)); P_YOU = MO + Vector((-0.45, 1.35, 0))
P_GRP = {'p2': MO + Vector((-1.35, 1.95, 0)), 'p3': MO + Vector((-1.85, 1.0, 0)), 'p4': MO + Vector((-2.45, 1.8, 0))}
# carriage: four standing near the doors, the steward in the aisle facing you
CAR = {'you': Vector((-0.95, 0.2, CF)), 'p2': Vector((-1.75, -0.5, CF)), 'p3': Vector((-2.35, 0.35, CF)), 'p4': Vector((-1.6, 0.75, CF))}
CAR_ST = Vector((0.15, -0.05, CF))
# hall: the four look up at the departures board on the back wall (+y)
HALL = {'you': AO + Vector((-0.2, 3.0, 0)), 'p2': AO + Vector((0.75, 3.45, 0)), 'p3': AO + Vector((-1.1, 3.55, 0)), 'p4': AO + Vector((1.55, 2.8, 0))}
BOARD = AO + Vector((0.2, 7.9, 3.1))

def suitcase(name, col, parent, loc, h=0.62):
    m = mat('case_' + name, srgb(col), 0.38); m['afk_pro'] = 1
    b = box(name, (0.42, 0.24, h), loc, m, parent, bevel=0.035)
    hm = M['dark']
    cyl(name + '_h1', 0.012, 0.36, (-0.12, 0, h / 2 + 0.18), hm, b, verts=8); cyl(name + '_h2', 0.012, 0.36, (0.12, 0, h / 2 + 0.18), hm, b, verts=8)
    box(name + '_hb', (0.3, 0.035, 0.03), (0, 0, h / 2 + 0.36), hm, b, bevel=0.01)
    for sx in (-0.15, 0.15): cyl(name + '_w', 0.03, 0.03, (sx, 0.08, -h / 2 - 0.02), hm, b, rot=(math.pi / 2, 0, 0), verts=12)
    for zz in (-0.15, 0.0, 0.15): box(name + '_rib', (0.425, 0.005, 0.012), (0, 0.122, zz * h / 0.62), mat('rib_' + name, srgb(col) * 0.75 if False else tuple(c * 0.75 for c in srgb(col)), 0.4), b)
    return b

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur, night=True)
    lf.extra_materials(); metro.metro_materials()
    M['you27'] = mat('you27', srgb('#e0493d'), 0.42); M['p2'] = mat('p2m', srgb('#3aa39a'), 0.42)
    M['p3'] = mat('p3m', srgb('#e9b93a'), 0.42); M['p4'] = mat('p4m', srgb('#a98bc9'), 0.42)
    for k in ('you27', 'p2', 'p3', 'p4'): M[k]['afk_pro'] = 1
    S['props'] = []
    S['you'] = fig('you', M['you27'], phone=True)
    box('you_pack', (0.2, 0.36, 0.42), (-0.33, 0, 0.78), mat('pack', srgb('#2d4a73'), 0.6), S['you']['body'], bevel=0.05)
    S['p2'] = fig('p2', M['p2']); S['p3'] = fig('p3', M['p3']); S['p4'] = fig('p4', M['p4'], scarf=True)
    S['st'] = fig('st', M['uni'], phone=True); dress_inspector(S['st'])
    S['case'] = {}
    for k, col in (('you', '#2b3440'), ('p2', '#7a2f2a'), ('p3', '#2f5d46'), ('p4', '#c9c2b4')):
        S['case'][k] = suitcase('case_' + k, col, None, (0, 0, -100))
    # the steward's scanner, held in his hand like the phone (Mads's hand v2.1 grips it the same way): a dark
    # unit the phone's size, its screen on the side that faces him (idle / red UGYLDIG), a red light when it says no
    st_ = S['st']
    sc_ = empty('st_scan', (0, 0, 0), st_['ph']); S['scan'] = sc_
    box('scan_b', (0.034, 0.19, 0.34), (0, 0, 0), M['dark'], sc_, bevel=0.02)
    box('scan_head', (0.05, 0.12, 0.06), (0.0, 0, 0.19), M['dark'], sc_, bevel=0.015)
    S['scanscr'] = img_plane('scan_scr', 0.15, 0.083, 'scan.idle', sc_, (-0.0185, 0, 0.08), (math.radians(90), 0, math.radians(-90)), strength=0.6)
    S['scanlight'] = light('scan_l', 'POINT', (-0.12, 0, 0.08), 0, (1, 0.18, 0.12), sc_, shadow=False, shadow_soft_size=0.05)
    if 'station' in need:
        lf.build_station(o=MO)
        S['wait'] = [fig('w%d' % i, M[mm]) for i, mm in enumerate(('gLav', 'gCoral', 'gBlue'))]
    if 'car' in need:
        S['car'] = metro.build_carriage(MI)
        shk = S['car']['shake']
        M['ceil'] = mat('car_ceil', srgb('#d9dcd6'), 0.6)
        box('ca_ceil', (10.0, 2.5, 0.12), (0, 0, 2.84), M['ceil'], shk, bevel=0.03)
        M['calamp'] = mat('ca_lampm', (1, 1, 1), 0.3, emit=(1.0, 0.9, 0.76), es=3.0)
        for yy in (-0.55, 0.55): box('ca_lamp', (9.0, 0.12, 0.02), (0, yy, 2.775), M['calamp'], shk)
        kl = bpy.data.objects.get('ca_key')
        if kl: kl.location.z = MI.z + 2.6; kl.data.energy *= 0.7
        M['tun'] = mat('tunnel', srgb('#15181b'), 0.85)
        for yy in (-3.4, 3.4): box('ca_tunwall', (80, 0.3, 5.0), (0, yy, 1.6), M['tun'], S['car']['root'])
        box('ca_tunroof', (80, 7.1, 0.3), (0, 0, 4.25), M['tun'], S['car']['root'])
        nw = bpy.data.objects.get('ca_wallN')
        if nw: nw.hide_render = True; nw.hide_viewport = True
        M['carwhite'] = mat('car_white', srgb('#eceeec'), 0.45)
        for nm in ('ca_wallF', 'ca_endA', 'ca_endB'):
            ob = bpy.data.objects.get(nm)
            if ob: ob.data.materials.clear(); ob.data.materials.append(M['carwhite'])
        for ex in (5.0, -5.0): box('ca_endtop', (0.1, 2.5, 0.62), (ex, 0, 2.55), M['carwhite'], shk, bevel=0.03)
        fl = bpy.data.objects.get('ca_floor')
        if fl: fl.data.materials.clear(); fl.data.materials.append(mat('car_floor', srgb('#5d6266'), 0.55))
        box('ca_wallN2', (10.0, 0.1, 2.5), (0, -1.27, 1.6), M['carwhite'], shk, bevel=0.03)
        box('ca_wallFtop', (10.0, 0.1, 0.66), (0, 1.22, 2.55), M['carwhite'], shk, bevel=0.03)
        box('ca_winN2', (9.2, 0.03, 0.85), (0, -1.21, 1.75), M['twin'], shk)
        for mx in (-3.75, -2.25, -0.75, 0.75, 2.25, 3.75): box('ca_mulN2', (0.07, 0.04, 0.87), (mx, -1.2, 1.75), M['carwhite'], shk)
        box('ca_railN2', (9.0, 0.04, 0.04), (0, -0.4, 2.65), M['tpole'], shk)
        S['car']['tdash'] += [box('ca_tlN%d' % i, (0.8, 0.1, 0.06), (0, -2.6, 1.6), M['ltube'], S['car']['root']) for i in range(8)]
        for (sx, sy), mm in zip(((2.4, 0.85), (3.6, 0.85), (-3.6, 0.85)), ('gLav', 'gCream', 'gBlue')):
            e = build_pawn('ex_car', M[mm], h=0.72); e['root'].parent = S['car']['shake']; slim(e); pose_pawn(e, (sx, sy - 0.13, 0.88), math.radians(-90))
    if 'desk' in need:
        S['dk'] = set_desk()
        S['slip'] = slip('d_slip', 'slip', w=0.6, h=0.84)
        dp = empty('d_phone', (0, 0, -100)); S['dphone'] = dp
        box('d_ph_body', hand.PHONE, (0, 0, 0), M['phone'], dp, bevel=0.012)
        S['dscreen'] = img_plane('d_ph_scr', 0.18, 0.38, 'phone.000', dp, (-0.0145, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=1.4)
        S['letter'] = slip('d_letter', 'letter', w=0.62, h=0.8)
        S['stamp'] = decal('d_stamp', 0.62, 0.172, 'stamp', None, (0, 0, -100), (0, 0, 0), 1.6)
        base = token_mesh(); S['tok'] = []
        for i in range(5):
            o = dup(base, (0, 0, -100)); o.scale = (0.2, 0.2, 0.2); o.color = DIM; S['tok'].append(o)
            m = mat('tok_red', srgb('#c9281c'), 0.4) if i in (0, 2, 4) else mat('tok_white', srgb('#f1efe8'), 0.45)
            m['afk_pro'] = 1; o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
        S['props'] += [S['slip'], S['letter'], S['stamp'], dp]
    if 'hall' in need: build_hall()

def build_hall():
    """Københavns Lufthavn, arrivals: a tall bright hall, polished stone, a dark departures board on the back wall"""
    import look
    root = empty('hall', AO); S['hall'] = root
    fm = mat('hall_floor', srgb('#b9bcbc'), 0.25); fm['afk_pro'] = 1
    box('h_floor', (40, 30, 0.2), (0, 4, -0.1), fm, root)
    try: look.ground(fm, 'granite_tile', 1.6, (1.0, 1.0, 1.0), wet=0.2, puddle=0.0, fallback=(0.7, 0.72, 0.72), frough=0.2)
    except Exception as e: LOG.setdefault('lift_err', []).append('hall floor: %s' % e)
    wm = mat('hall_wall', srgb('#e4e2dc'), 0.6); wm['afk_pro'] = 1
    box('h_back', (40, 0.3, 9.0), (0, 8.3, 4.5), wm, root)
    cm = mat('hall_ceil', srgb('#cfc8bb'), 0.7); cm['afk_pro'] = 1
    box('h_ceil', (40, 30, 0.3), (0, 4, 8.0), cm, root)
    # warm wooden slat ceiling band and long light lines (the airport's look, generic)
    wood = _wood('hall_wood')
    for i in range(-30, 31): box('h_slat', (0.06, 26, 0.18), (i * 0.55, 3, 7.8), wood, root)
    lm = mat('hall_lamp', (1, 1, 1), 0.3, emit=(1.0, 0.93, 0.82), es=7.0)
    for yy in (-3, 0, 3, 6): box('h_line', (36, 0.08, 0.03), (0, yy, 7.68), lm, root)
    for x in (-7.5, 7.5): box('h_col', (0.6, 0.6, 7.8), (x, 5.0, 3.9), mat('hall_col', srgb('#d6d4ce'), 0.4), root, bevel=0.04)
    # big glass wall on the left with daylight behind it
    gl = _glass('hall_glass', (0.9, 0.95, 0.97), 0.03)
    box('h_glass', (0.05, 22, 7.0), (-11.5, 2, 3.6), gl, root)
    for yy in range(-8, 13, 3): box('h_mull', (0.12, 0.12, 7.0), (-11.45, yy, 3.6), mat('hall_mull', srgb('#3b4246'), 0.4, 0.6), root)
    box('h_sky', (0.1, 40, 14), (-16, 2, 6), mat('hall_sky', (1, 1, 1), 0.5, emit=(0.82, 0.88, 0.97), es=2.2), root)
    light('h_sun', 'AREA', (-10.5, 2, 6.5), 2600, (1.0, 0.95, 0.88), root, size=10); kit.aim(bpy.data.objects['h_sun'], AO + Vector((2, 3, 0)))
    light('h_fill', 'AREA', (4, -6, 6.5), 900, (0.9, 0.94, 1.0), root, size=12, shadow=False); kit.aim(bpy.data.objects['h_fill'], AO + Vector((0, 3, 1)))
    # the departures board: a dark frame, the screen as display glass
    fr = box('h_board_fr', (4.4, 0.14, 2.5), (BOARD.x - AO.x, 8.08, BOARD.z), mat('board_fr', srgb('#1a1f24'), 0.35, 0.4), root, bevel=0.03)
    S['board'] = img_plane('h_board', 4.2, 2.3, 'board.A', root, (BOARD.x - AO.x, 7.99, BOARD.z), (math.radians(90), 0, 0), strength=1.0)
    for x in (-0.9, 1.3): cyl('h_hang', 0.012, 2.4, (BOARD.x - AO.x + x, 8.05, BOARD.z + 2.2), M['dark'], root, verts=8)
    # people far away (blurred by depth of field), a few with cases
    S['hallbg'] = []
    for i, (x, y, mm) in enumerate(((-4.5, 5.0, 'gBlue'), (-6.0, 2.2, 'gCream'), (4.8, 4.2, 'gLav'), (6.4, 1.5, 'gCoral'), (3.0, 6.4, 'pB'))):
        p = build_pawn('hbg%d' % i, M[mm]); pose_pawn(p, AO + Vector((x, y, 0)), math.radians(70 + 40 * i)); S['hallbg'].append(p)

# ---------- poses ----------
def stand(P, loc, face, t, seed=0):
    pose_pawn(P, loc, face, 0.010 * math.sin(t * 1.7 + seed))
def case_by(k, P, side=0.42, back=0.0, face=0.0):
    """the suitcase stands on the floor at the figure's side (on its wheels), handle up"""
    bpy.context.view_layer.update(); R = P['root'].matrix_world
    c = S['case'][k]; c.location = R @ Vector((back, side, 0.33)); c.rotation_euler = (0, 0, P['root'].rotation_euler.z + face)
def show_screen_out(P, key, reach=0.75, lift=0.15, tilt=8.0):
    """hold the phone out with the SCREEN facing away from the holder (to the steward or the scanner): the phone
    turns 180 degrees about its long axis, a slight natural tilt back (Mads 10 Dec: readable, never tilted away);
    the arm is solved again for the turned phone (two-bone IK to the wrist under the palm)"""
    pose_arm(P, reach=reach, lift=lift); ph = P['ph']
    r = ph.rotation_euler; ph.rotation_euler = (r.x, r.y, r.z + math.pi)
    # turned round, the face-ward tilt now points the screen at the floor: level it, then lean it back a little
    R = ph.rotation_euler.to_matrix(); nn = (R @ Vector((-1, 0, 0))).normalized()
    ax = nn.cross(Vector((0, 0, 1)))
    if ax.length > 1e-6:
        ang = math.radians(tilt) - math.asin(max(-1.0, min(1.0, nn.z)))
        ph.rotation_euler = (Quaternion(ax.normalized(), ang).to_matrix() @ R).to_euler()
    arm_to_ph(P)
    phone_state(P, key)
def arm_to_ph(P):
    """two-bone IK from the shoulder to the wrist under the palm, for wherever P['ph'] now is"""
    H = hand.HAND; h = P['h']
    sh = Vector((0.02, -abs(H['shY']), H['shZ'] * h)); wrist = P['ph'].matrix_basis @ P['hand_wrist']
    el = hand.elbow(sh, wrist, H, -1)
    P['shd'].location = sh; P['elb'].location = el; hand.place(P['arm'], sh, el); hand.place(P['fore'], el, wrist)
def hold_at(P, loc, x_axis, z_axis):
    """hold the phone empty (and whatever rides on it, e.g. the scanner) at world loc with its local x along
    x_axis and z along z_axis; the arm follows"""
    pose_arm(P)
    bpy.context.view_layer.update()
    z = z_axis.normalized(); x = (x_axis - z * x_axis.dot(z)).normalized(); y = z.cross(x)
    Mw = Matrix((x, y, z)).transposed().to_4x4(); Mw.translation = loc
    P['ph'].matrix_basis = P['body'].matrix_world.inverted() @ Mw
    arm_to_ph(P)
def holster(P):
    """off duty for a moment: the scanner sits in a holster on his belt and the arm is put away, like the other
    pawns (Mads 10 Dec: a hanging arm on the cone looked broken)"""
    bpy.context.view_layer.update(); B = P['body'].matrix_world; R3 = B.to_3x3().normalized()
    hold_at(P, B @ Vector((0.02, -0.3, 0.47)), R3 @ Vector((0, -1, 0)), R3 @ Vector((0, 0.22, 1)))
    hid = [o for o in P['root'].children_recursive if o.type == 'MESH' and not o.hide_render
           and o.name.startswith(P['root'].name + '_')]
    for o in hid: o.hide_render = True
    S.setdefault('tiphide', []).extend(hid)
def screen_world(P):
    bpy.context.view_layer.update(); mw = P['ph'].matrix_world; r = mw.to_3x3().normalized()
    return mw @ Vector((-0.02, 0, 0)), (r @ Vector((-1, 0, 0))).normalized(), (r @ Vector((0, 0, 1))).normalized()

def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S.get('props', []): o.location = (0, 0, -100)
    for c in S['case'].values(): c.location = (0, 0, -100)
    S['scanlight'].data.energy = 0; show(S['scanscr'], 'scan.idle')
    for o in S.pop('tiphide', []): o.hide_render = False
    for P in FIGS:
        for o in P['mesh']: o.hide_render = False
    pose_arm(S['you'])

def station(t, sid, a, b, u):
    env('metro')
    door = 1.0 if sid != 'send' else 1.0 - eio(rm(t, C['doors'] - 0.4, C['doors'] + 0.2))
    x = 0.0 if sid != 'send' else -40.0 * eio(rm(t, C['go'], C['go'] + 2.4)) ** 1.6
    lf.pose_train(x, door)
    for lv, d, sg in S.get('psd', []): lv.location.x = d + sg * (0.4 + 0.78 * eio(clamp(door)) if abs(x) < 0.05 else 0.4)
    for i, w in enumerate(S['wait']): stand(w, MO + Vector((5.0 + 2.4 * i, 2.6 + 0.8 * (i % 2), 0)), FACE_TRACK + math.radians(20 * i - 15), t, i)
    you, st = S['you'], S['st']
    face_st = math.atan2(P_YOU.y - P_ST.y, P_YOU.x - P_ST.x); face_you = face_st + math.pi
    stand(st, P_ST, face_st, t, 3); stand(you, P_YOU, face_you, t, 1)
    # the steward carries the scanner low at his side, not pointed at anyone (Mads 10 Dec: no scanning the air)
    bpy.context.view_layer.update(); B = st['body'].matrix_world; R3 = B.to_3x3().normalized()
    holster(st)
    case_by('you', you, side=-0.42, back=-0.12)
    if sid in ('hook', 'hookB'):
        # the question: you hold the phone, the screen towards yourself (he never sees the ticket)
        pose_arm(you, lift=0.2); phone_state(you, 'phone.000')
        cam = MO + Vector((0.1, 5.6, 1.55)); tgt = MO + Vector((0.05, 1.05, 1.1))
        return tuple(cam), tuple(tgt), 31, 3.2, tuple(MO + Vector((0.05, 1.2, 1.1))), 0.2
    for k, p in P_GRP.items():
        stand(S[k], p, math.atan2(P_ST.y - p.y, P_ST.x - p.x) + math.radians(6), t, hash(k) % 5); case_by(k, S[k], side=-0.42, back=-0.1)
    if sid in ('ask', 'yes'):
        pose_arm(you, lift=0.2); phone_state(you, 'phone.000')
        # the meeting, at eye height from just behind the group: the four gathered round him, he faces them and
        # answers; the open train door right behind him (the yes that sends them on board)
        # the meeting: the four side by side in front of him (you a step nearer, asking), seen past his shoulder
        G = MO + Vector((-0.35, 2.05, 0)); d = (P_ST - G); d.z = 0; d.normalize(); pp = Vector((-d.y, d.x, 0))
        MEET = {'you': G + pp * 0.1 + d * 0.35, 'p2': G - pp * 0.9 - d * 0.3, 'p4': G + pp * 0.8, 'p3': G + pp * 0.05 - d * 0.6}
        for k, p in MEET.items():
            stand(S[k], p, math.atan2(P_ST.y - p.y, P_ST.x - p.x) + (0 if k == 'you' else math.radians(4)), t, hash(k) % 5)
            case_by(k, S[k], side=-0.42, back=-0.1)
        pose_arm(you, lift=0.2); phone_state(you, 'phone.000')
        stand(st, P_ST, math.atan2(-d.y, -d.x), t, 3)
        bpy.context.view_layer.update(); B = st['body'].matrix_world; R3 = B.to_3x3().normalized()
        holster(st)
        _yc = [float(v) for v in os.environ.get('R27_YESCAM', '2.8,0.45,1.8,27').split(',')]
        cam = MO + Vector(_yc[:3]); tgt = G + d * 0.2 + Vector((0, 0, 1.0))
        return tuple(cam), tuple(tgt), _yc[3], 2.8, tuple(G + d * 0.35 + Vector((0, 0, 1.1))), 0.2
    if sid == 'tip':
        # the habit: show the ticket when you ask. The steward's view: your screen faces him (and us), you behind it
        show_screen_out(you, 'phone.000', reach=0.8, lift=0.25)
        c, n, up = screen_world(you)
        cam = c + n * 0.78 + Vector((0, 0, 0.1)); tgt = c - n * 0.3 + Vector((0, 0, 0.16))
        S.setdefault('tiphide', []).extend(_h := [o for o in st['root'].children_recursive if o.type == 'MESH' and not o.hide_render])
        for o in S['tiphide']: o.hide_render = True
        return tuple(cam), tuple(tgt), 30, 2.8, tuple(c), 0.15
    # send: the train leaves; they stay on the platform
    pose_arm(you, lift=0.1); phone_state(you, 'phone.000')
    cam = MO + Vector((-0.6, 6.4, 1.7)); tgt = MO + Vector((-0.6, 0.4, 1.2))
    return tuple(cam), tuple(tgt), 34, 3.6, tuple(P_YOU + Vector((0, 0, 1.0))), 0.2

def hall(t, sid, a, b, u):
    env('day')
    sc = bpy.context.scene; sc.view_settings.exposure = -0.3
    show(S['board'], 'board.B' if t >= C['aflyst'] - 0.05 else 'board.A')
    for k, p in HALL.items():
        stand(S[k], p, math.radians(90) + 0.1 * (hash(k) % 3 - 1), t, hash(k) % 5); case_by(k, S[k], side=0.45 if k != 'p4' else -0.45)
    you = S['you']
    if sid == 'hall':
        pose_arm(you, lift=0.1); phone_state(you, 'phone.000')
        cam = AO + Vector((-0.9, -1.3, 1.3)); tgt = AO + Vector((0.15, 7.0, 2.2))
        return tuple(cam), tuple(tgt), 26, 4.0, tuple(AO + Vector((0, 3.3, 1.1))), 0.2
    # ticket: your own view of the phone, the board soft behind it (one picture: the ticket you'll show later)
    hot = t >= C['kun'] - 0.05
    pose_arm(you, lift=0.55); phone_state(you, 'phone.001' if hot else 'phone.000')
    for o in you['mesh']:
        if not (o.name.endswith(('_arm', '_fore', '_hand', '_thb')) or '_fng' in o.name): o.hide_render = True
    c, n, up = screen_world(you)
    cam = c + n * 0.62 + up * 0.06; tgt = c + up * 0.03
    return tuple(cam), tuple(tgt), 40, 2.2, tuple(c), 0.08

def carriage(t, sid, a, b, u):
    env('metro'); Cc = S['car']; pose_metro_car(Cc, t, moving=True)
    sh_ = Cc['shake'].matrix_world
    for k, p in CAR.items():
        stand(S[k], sh_ @ p, math.radians(0) if k == 'you' else math.radians(-30 + 25 * (hash(k) % 3)), t, hash(k) % 5)
        case_by(k, S[k], side=-0.42 if k in ('you', 'p4') else 0.42)
    st, you = S['st'], S['you']
    stand(st, sh_ @ CAR_ST, math.radians(180), t, 3)
    # you hold the phone out to the scanner: the screen faces the steward; he holds the scanner to it
    show_screen_out(you, 'phone.000', reach=0.85, lift=0.25, tilt=10)
    c0, n0, up0 = screen_world(you)
    a_ = math.radians(38)
    zs = (up0 * math.cos(a_) - n0 * math.sin(a_))                      # top of the scanner leans in towards the code
    sloc = c0 - up0 * 0.2 + n0 * 0.2
    hold_at(st, sloc, -n0, zs)                                          # back to the phone, screen to the steward
    bad = t >= C['red'] - 0.03
    show(S['scanscr'], 'scan.bad' if bad else 'scan.idle'); S['scanlight'].data.energy = 3.0 if bad else 0.0
    # the steward's own view: your ticket held out to him, his scanner coming in from below with the red UGYLDIG
    S['tiphide'] = [o for o in st['root'].children_recursive if o.type == 'MESH' and not o.hide_render
                    and not (o.name.startswith(('scan_', 'st_arm', 'st_fore', 'st_hand', 'st_thb', 'st_elb')) or '_fng' in o.name)]
    for o in S['tiphide']: o.hide_render = True
    bpy.context.view_layer.update(); scw = S['scanscr'].matrix_world.translation.copy()
    c, n, up = screen_world(you)
    sw = sh_ @ CAR_ST
    _rc = [float(v) for v in os.environ.get('R27_REDCAM', '0.05,0.25,1.68,30').split(',')]
    cam = sw + Vector(_rc[:3]); tgt = c * 0.6 + scw * 0.4 + Vector((0, 0, 0.02))
    return tuple(cam), tuple(tgt), _rc[3], 2.6, tuple(c), 0.2

PAP = Vector((-0.85, 0, 0)); VER = Vector((0.0, 0.05, 0))
def desk(t, sid, a, b, u):
    env('dark'); dp = S['dphone']; sl = S['slip']
    for o in S['tok']: o.location = (0, 0, -100)
    S['stamp'].location = (0, 0, -100)
    if sid == 'fine':
        sl.location = DO + Vector((-0.1, 0.02, 0.006)); sl.rotation_euler = (0, 0, 0.08)
        dp.location = DO + Vector((0.38, -0.06, 0.016)); dp.rotation_euler = (0, math.radians(90), math.radians(84))
        show(S['dscreen'], 'phone.000')
        loc = DO + Vector((0.08, -0.55, 1.75)); tgt = DO + Vector((0.08, 0.04, 0))
        return tuple(loc), tuple(tgt), 38, 4.0, tuple(DO), 0.15
    if sid == 'klage':
        S['letter'].location = DO + PAP + Vector((0.0, 0.05, 0.004)); S['letter'].rotation_euler = (0, 0, 0.05)
        sl.location = DO + PAP + Vector((0.55, -0.1, 0.008)); sl.rotation_euler = (0, 0, -0.12)
        loc = DO + PAP + Vector((0.15, -0.7, 1.9)); tgt = DO + PAP + Vector((0.15, 0, 0))
        return tuple(loc), tuple(tgt), 38, 5.0, tuple(DO + PAP), 0.15
    # vote: five little figures on the slip's side of the desk, three stay red (the fine stands), two go white
    sl.location = DO + VER + Vector((0.0, 0.25, 0.006)); sl.rotation_euler = (0, 0, -0.05)
    for i, o in enumerate(S['tok']):
        ta = C['three'] + i * 0.08 if i in (0, 2, 4) else C['twoV'] + i * 0.05
        if t < ta - 0.4: continue
        kt = rm(t, ta - 0.4, ta); x = -0.4 + i * 0.2
        o.location = DO + VER + Vector((x, -0.25 if i % 2 else -0.33, 1.7 * (1 - kt * kt))); o.rotation_euler = (0, 0, 0.3 * math.sin(i * 2.1))
    st = rm(t, C['stand'] - 0.1, C['stand'])
    if st > 0:
        sc_ = lerp(1.6, 1.0, eo(st)); S['stamp'].location = DO + VER + Vector((0.0, 0.3, 0.012 + 0.2 * (1 - st))); S['stamp'].rotation_euler = (0, 0, math.radians(10)); S['stamp'].scale = (sc_, sc_, sc_)
    loc = DO + VER + Vector((0.0, -1.45, 1.55)); tgt = DO + VER + Vector((0.0, -0.02, 0.05))
    return tuple(loc), tuple(tgt), 34, 4.0, tuple(DO + VER + Vector((0, -0.3, 0.1))), 0.15

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]; a, b = SH[sid]; u = rm(t, a, b)
    park(); s = set_of(sid)
    cam = {'station': station, 'hall': hall, 'car': carriage, 'desk': desk}[s](t, sid, a, b, u)
    loc, tgt, lens, fs, foc = cam[:5]; shk = cam[5] if len(cam) > 5 else 0.3
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk)

_build0 = build
def build(ids, mblur):
    _build0(ids, mblur)
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith('phone') and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.parent is not None and ('_ph' in o.parent.name or o.parent.name.startswith(('d_phone', 'st_scan'))):
            try: o.visible_glossy = False
            except Exception: pass
    st_ = S['st']
    for o in st_['ph'].children:
        if o.name.startswith('ph_body') or o.name.startswith('st_scr'): o.hide_render = True
    st_['plight'].data.energy = 0
    if 'station' in LOG['sets']: lift_station()
    if 'car' in LOG['sets']: lift_carriage()
    if 'desk' in LOG['sets']: lift_desk()

run_long(build, pose, RENDERS, HERE)
