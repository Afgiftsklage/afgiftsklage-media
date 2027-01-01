# reels/23-data-slaaet-fra/blender/shots.py: Reel 23 "Data slået fra" (Metro, 750 kr., decision 25-0350) as Blender
# plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl figures). Mads, 10 Dec 2026: every
# video still waiting for approval is rebuilt in Blender with the current method. Story, script, voice take and timings
# stay as in cut 1 (the cloud cut of 3 Dec 2026).
# The clock is cut 1's voice timeline (../remotion/src/timeline.json: shots, cues, word times). The phone screens,
# dialog, slip, letter, terms, stamp and station sign are cut 1's own drawings, baked to tex/*.png by
# ../remotion/bake.mjs. Remotion draws captions, chips, the route map, rewind, tag, end card and grade on top of the
# plate (composition Reel23Plate).
# Built on the long-video kit (pipeline3d/longform/lkit.py) like Reel 19: Mads's hand (hand.py v2.1), the walk-in metro
# station (with glass platform screen doors), the white closed carriage, the walnut desk, and the kit's checks.
# Camera rules (Mads 7 + 8 Dec 2026): one subject per shot, at most one eased move; same place = no cut, hand over with
# one eased move (pan, dolly, rack focus); cut only when the place or the time changes; one whip in the Reel (the rewind).
#   ~/bpyenv/bin/python shots.py -- still 50 32 hook@1.0 out@18.2      (cloud)
#   blender -b --python shots.py -- seqmb 100 256 all                  (PC final; look=1 is on by default)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
# motion blur steps (24 Dec 2026, the Danish long video's find, its blender/subs.py copied unchanged from da8b5c0): the
# runner's seqmb counted sub-renders from the corners of object boxes, so a surface that fills the picture (the phone
# close-ups, the pull-backs out through his head) and people walking past stayed at 2 and showed double edges. subs.py
# adds a grid of rays and every person's joints to the count; it prints 'SUBS on: ...' and stops with an error on a kit
# whose lkit it doesn't know. R23_SUBS=0 (or DA_SUBS=0) = the old count.
if os.environ.get('R23_SUBS', '1') == '1':
    sys.path.insert(0, _D); import subs; subs.load()
from lkit import *
import lkit, lf, metro, hand
from mathutils import Quaternion, Matrix
HERE = _D
# ---------- real people (Mads 10 Dec 2026 picked option A: real human figures; pipeline3d/humans/HUMANS.md) ----------
# R23_FIGS=pawn brings back the vinyl pawns (the look of the approved preview stills) for comparison.
HUM = os.environ.get('R23_FIGS', 'real') != 'pawn'
if HUM:
    sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
    sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props'))
    import human, props   # props: the shared real-looking machines (Mads approved 10 Dec 2026); here only the scanner
    import face           # living eyes (media main c777381, PR 42): pose()/sit() blink + dart; gaze() aims them at a real point
    # steady hands (22 Dec 2026, from Reels 20/21): with living fingers every frame and sub-frame re-ran the grip fit,
    # which can flip a finger between two answers (Reel 20's twitch) and costs 25-30 s of Python per sub. R23_STEADY=1
    # (default) = steady hand-set fingers, each grip fitted the same way every frame; the eyes keep living (blinks,
    # darts, gaze targets). R23_STEADY=0 = the old living fingers.
    STEADY = os.environ.get('R23_STEADY', '1') == '1'
    if STEADY: human.ALIVE = 0.0
# the lkit phone rig (screen 0.18 x 0.38, drawings, touch ring, knob, dialog) shrunk to a real phone screen
# (6.8 x 14.3 cm) in a real hand; every POV camera distance is measured in that rig's units and shrinks with it
PK = 0.143 / 0.38 if HUM else 1.0
# who plays whom (MakeHuman CC0 cast): him = pax_m, his colleagues = pax_f (ochre sweater, cut 1's yellow) and the
# suited man (slate suit, no cap: an office colleague), the metro inspector = insp_b + the bus/metro props
# the colleagues keep cut 1's colours: ochre sweater (her) and a teal tee (him); nobody in a dark suit or black
# jacket stands near the inspector, so the uniform reads at once
CAST = {'you': ('pax_m', {}), 'c1': ('pax_m2', {'tee': '#4f9fb3', 'shirt': '#4f9fb3', 'top': '#4f9fb3'}),
        'c2': ('pax_f', {'sweater': '#e2b04a', 'pants': '#283040'}), 'insp': ('insp_b', {}),
        'w0': ('com_m', {}), 'w1': ('old_f', {}),
        'x0': ('old_f', {}), 'x1': ('pax_f2', {'tee': '#8e86b8', 'shirt': '#8e86b8', 'top': '#8e86b8'}), 'x2': ('com_f', {'suit': '#a8814f'})}
RETINT = {}
for k_, v_ in dict(look=1, city=0.0, mega=1).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: cut 1's timeline ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=23)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
# 22 Dec 2026 (Mads yes): the hook + para open on the platform (his phone POV, the colleagues soft behind it) instead of
# the empty dark set; Reels that open inside the scene held viewers better. R23_HOOKSET=void gives the old dark set back.
_HS = os.environ.get('R23_HOOKSET', 'station')
SET = {'hook': _HS, 'para': _HS, 'crew': 'station', 'batt': 'station', 'swipe': 'station', 'off': 'station',
       'popup': 'station', 'lost': 'station', 'out': 'car', 'check': 'car', 'klage': 'desk', 'terms': 'desk',
       'lose': 'desk', 'tip': 'station', 'send': 'station'}

# ---------- places ----------
# station (lf.build_station at MO): platform floor z = 0, edge along x at y = 0, platform towards +y, train on y < 0,
# a train door at the train's x = 0. People on the platform face the track (-y). His left hand side is +x.
FACE_TRACK = math.radians(-90)
STAND = {'you': MO + Vector((0.55, 1.5, 0)), 'c1': MO + Vector((1.22, 0.82, 0)), 'c2': MO + Vector((-0.25, 0.82, 0))}   # a little triangle: the colleagues face him, c1 front-left (+x), c2 front-right
WALK_IN = {'c2': MO + Vector((2.5, 1.55, 0)), 'you': MO + Vector((3.4, 1.62, 0)), 'c1': MO + Vector((4.3, 1.5, 0))}   # single file, in the order they stop: nobody walks through anybody
FACE_STAND = {'you': FACE_TRACK, 'c1': math.radians(127), 'c2': math.radians(53)}
# carriage (metro.build_carriage at MI): floor top z = 0.45 (local), car along x, seats on the +y wall
CF = 0.45
CAR = {'you': Vector((-1.75, 0.22, CF)), 'c1': Vector((-1.05, -0.62, CF)), 'c2': Vector((-2.5, -0.66, CF))}
INSP_END = -0.3
# void (hook, para): he stands in the dark at the far side of the desk room, phone in hand
VOID = DO + Vector((0.0, -6.0, 0.0))
# desk: the letter on the left, the slip in the middle, the terms on the right (one camera pans along it)
D_LET = Vector((-0.62, 0.02, 0.004)); D_SLIP = Vector((-0.02, -0.08, 0.006)); D_TERMS = Vector((0.62, 0.0, 0.008))

FIGS = []
TUCK = os.environ.get('R23_TUCK', '1') == '1'
if HUM: lkit.FIGURES = FIGS   # main's shared runner (RUNNER.md): steady mode and the still-mode FACE check read the real people
def fig(name, m, **kw):
    P = hfig(name, phone=kw.get('phone', False)) if HUM else figure(name, m, **kw)
    FIGS.append(P); return P
def hfig(name, phone=False):
    char, tints = CAST[name]
    P = human.build(name, char, 'real', tints); human.tune_poles(P)
    if name in RETINT:
        part, col, keep = RETINT[name]
        for o in P['mesh']:
            if part in o.name.lower():
                for sl in o.material_slots:
                    if sl.material: human._flat_tint(sl.material, human._srgb(col), 0.8, keep_tex=keep)
    if phone: _hum_phone(P, name)
    return P
def _hum_phone(P, name):
    """the lkit phone rig on the real phone in his right hand: rig -x (screen normal) = phone +z, rig +z (screen
    up) = phone +y, rig -y (screen right) = phone +x"""
    hp = human.add_phone(P)
    # seen from his own eyes the thumb rests across the lower, empty part of the screen (as people hold a phone to
    # read), so the phone sits a little higher in the hand than the kit's grip: the drawings stay clear
    hp.location.x += float(os.environ.get('R23_PHX', '0.085'))
    P['screen'].hide_render = True; P['screen'].hide_viewport = True     # the kit's own screen plane: ours goes on top
    ph = empty(name + '_ph', (0, 0, 0), hp); ph.rotation_mode = 'QUATERNION'
    ph.rotation_quaternion = Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0))).to_quaternion(); ph.scale = (PK, PK, PK)
    P['rig'] = ph      # P['ph'] stays the kit's phone mesh: hold_phone's grasp fits the fingers to it
    P['screen'] = img_plane(name + '_scr', 0.18, 0.38, 'phone.idleBus', ph, (-0.0145, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=1.4)
    P['plight'] = light(name + '_pl', 'POINT', (-0.18, 0, 0.05), 6, (0.75, 0.85, 1.0), ph, shadow=False, shadow_soft_size=0.1)
    P['mesh'].append(P['screen'])

def alpha_mat(key, strength=1.0):
    """an image with transparency (dialog, stamp): emission from the image, alpha from its alpha"""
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
def glow_plane(name, w, h, col, strength, parent=None, alpha=1.0):
    m = mat('gp_' + name, col, 0.5, emit=col, es=strength, alpha=alpha)
    return box(name, (w, h, 0.0015), (0, 0, -100), m, parent)
TINY = (1e-4, 1e-4, 1e-4)
def vis(o, on, s=1.0):
    o.scale = (s, s, s) if on and s > 1e-4 else TINY

# screen point (app pixels, 415 x 876 after the bake's padding) -> phone-local point on the lkit screen plane
# (0.18 x 0.38 at x = -0.0145, facing -x; screen right = local -y, screen up = local +z)
def scr(px, py, dx=-0.0165):
    return Vector((dx, -((px + 3.5) / 415.0 - 0.5) * 0.18, (0.5 - py / 876.0) * 0.38))
SCR_ROT = (math.radians(90), 0, math.radians(-90))
TILE_DATA = (113, 253); TILE_GPS = (295, 253)   # the tile centres, where the thumb presses (cut 1's touch points)

def screen_at(t, sid):
    """which of cut 1's eight screens his phone shows (same logic as cut 1's story.tsx)"""
    if sid == 'hook': return 'phone.quickData' if t >= C['dataOff0'] else 'phone.quickOn'
    if sid == 'para': return 'phone.doneOff' if t >= C['appIn'] else 'phone.quickData'
    if sid == 'crew': return 'phone.idle'
    if sid == 'batt': return 'phone.lowBatt'
    if sid == 'swipe': return 'phone.done' if t >= C['swipeDone'] else 'phone.idle'
    if sid == 'off': return 'phone.quickOff' if t >= C['gpsOff'] else 'phone.quickData' if t >= C['dataOff'] else 'phone.quickOn'
    if sid == 'popup': return 'phone.quickOff'
    if sid == 'out': return 'phone.idleOff' if t >= C['flip'] else 'phone.doneOff'
    if sid == 'check': return 'phone.idle'   # 1 Jan 2027: his letter in the decision (25-0350, p. 2): when the inspector came he turned data and GPS back on, and the check-in was gone. So at the check: the check-in screen WITH the 4G and location icons
    if sid == 'tip': return 'phone.quickOn' if t >= C['tipOk'] else 'phone.done'
    return 'phone.done'

# ---------- build ----------
def sets_for(rid):
    s = SET[RENDERS[rid][0]]
    return {'desk'} if s == 'void' else {s}

def recolor(m, hexcol):
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*srgb(hexcol), 1)
    try: b.inputs['Emission Color'].default_value = (*srgb(hexcol), 1)
    except Exception: pass

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur, night=True)
    lf.extra_materials(); metro.metro_materials()
    # cut 1's colours: you coral, the two colleagues teal and ochre (material names the pro look turns into vinyl)
    recolor(M['you'], '#ef6a4e'); recolor(M['pD'], '#5fb0c4'); recolor(M['pE'], '#e2b04a')
    M['bagm'] = mat('bagm', srgb('#2e3a46'), 0.55)
    S['props'] = []
    S['you'] = fig('you', M['you'], phone=True)
    if not HUM: box('you_pack', (0.2, 0.36, 0.42), (-0.33, 0.0, 0.78), M['bagm'], S['you']['body'], bevel=0.04)   # backpack, as in cut 1
    S['c1'] = fig('c1', M['pD'])
    if not HUM:
        box('c1_bag', (0.12, 0.3, 0.26), (0.0, -0.36, 0.62), M['bagm'], S['c1']['body'], bevel=0.03)
        cyl('c1_strap', 0.012, 0.6, (0.0, -0.3, 0.98), M['dark'], S['c1']['body'], rot=(math.radians(14), 0, 0), verts=8)
    S['c2'] = fig('c2', M['pE'])
    S['insp'] = fig('insp', M['uni'])
    scred = mat('scanred', (0.4, 0.02, 0.02), 0.3, emit=(1, 0.15, 0.1), es=6)
    if HUM:
        human.dress_inspector(S['insp'], 'bus'); human.add_scanner(S['insp']); props.upgrade_scanner(S['insp']); S['scan'] = S['insp']['scanner']
    else:
        dress_inspector(S['insp'])
        sc_ = empty('insp_scan', (0.5, -0.12, 0.98), S['insp']['body']); S['scan'] = sc_
        box('scan_b', (0.07, 0.14, 0.24), (0, 0, 0), M['dark'], sc_, bevel=0.015)
        box('scan_w', (0.072, 0.1, 0.06), (0.002, 0, 0.06), scred, sc_)
    ph = S['you'].get('rig', S['you']['ph'])
    # on his screen: the finger touch ring, the swipe knob, the system dialog with its marker
    S['touch'] = cyl('touch', 0.016, 0.001, scr(*TILE_DATA, dx=-0.0172), mat('touchm', (1, 1, 1), 0.3, emit=(1, 1, 1), es=1.2, alpha=0.45), ph, rot=(0, math.radians(90), 0), verts=32)
    S['knob'] = cyl('knob', 0.017, 0.001, scr(92, 656, dx=-0.0172), mat('knobm', (1, 1, 1), 0.3, emit=(1, 1, 1), es=1.5), ph, rot=(0, math.radians(90), 0), verts=32)
    S['dialog'] = decal('dialog', 0.167, 0.132, 'dialog', ph, scr(204, 618, dx=-0.0175), SCR_ROT, 0.9)
    S['dmark'] = glow_plane('dmark', 0.132, 0.042, srgb('#f6c419'), 0.6, ph, alpha=0.42)
    S['dmark'].rotation_euler = SCR_ROT
    S['plight2'] = light('you_glow2', 'POINT', scr(204, 438, dx=-0.09), 0, (1, 0.2, 0.15), ph, shadow=False, shadow_soft_size=0.03)
    if 'station' in need:
        lf.build_station(o=MO)
        decal('st_sign', 2.8, 0.44, 'sign.station', lf.ST['root'], (0.3, -4.43, 2.75), (math.radians(90), 0, math.radians(180)), 0.9)
        S['wait'] = [fig('w%d' % i, M[mm]) for i, mm in enumerate(('gLav', 'gCream', 'gBlue')[:2 if HUM else 3])]
    if 'car' in need:
        S['car'] = metro.build_carriage(MI); close_carriage()
        for o in bpy.data.objects:      # the poles stand under the hand rail (y 0.4), out of the inspector's way down the aisle
            if o.name.startswith('ca_pole'): o.location.y = 0.4
        for i, ((sx, sy), mm) in enumerate(zip(((1.6, 0.85), (3.6, 0.85), (-3.6, 0.85)), ('gLav', 'gCream', 'gBlue'))):
            if HUM:   # seated riders on the bench, facing the aisle, looking at their laps or out of the window
                # hips over the cushion (top z 0.87, front edge y 0.6, back rest face y 1.02); the far rider sits clear
                # of where the inspector starts
                e = hfig('x%d' % i); e['root'].parent = S['car']['shake']
                seat = Vector((sx + (0.5 if i == 1 else 0.0), 0.8, 0.95 if i == 0 else 0.91)); S.setdefault('riders', []).append((e, seat, i))
                human.sit(e, seat, math.radians(-90), 0.0, CF, hands='lap')
                continue
            e = build_pawn('ex_car', M[mm], h=0.72); e['root'].parent = S['car']['shake']; slim(e); pose_pawn(e, (sx, sy - 0.13, 0.88), math.radians(-90))
        S['fslip'] = slip('f_slip', 'slip', w=0.6, h=0.84); S['props'].append(S['fslip'])
    if 'desk' in need:
        S['dk'] = set_desk()
        S['slip'] = slip('d_slip', 'slip', w=0.6, h=0.84)
        S['letter'] = slip('d_letter', 'letter', w=0.62, h=0.877)
        S['terms'] = slip('d_terms', 'terms', w=0.62, h=0.816)
        S['marks'] = [glow_plane('d_mark%d' % i, 0.5, 0.034, srgb('#f6c419'), 0.6, S['terms'], alpha=0.42) for i in range(2)]
        S['stamp'] = decal('d_stamp', 0.6, 0.167, 'stamp', S['terms'], (0, 0, -100), (0, 0, 0), 0.8)
        S['props'] += [S['slip'], S['letter'], S['terms']]

def close_carriage():
    """Reel 19 fix (Mads 9 Dec 2026): the kit carriage is cut open on the near side and dark inside; close it and make
    it white inside like the real metro, with glass windows and tunnel lights rushing past"""
    Cc = S['car']; shk = Cc['shake']
    M['ceil'] = mat('car_ceil', srgb('#d9dcd6'), 0.6)
    box('ca_ceil', (10.0, 2.5, 0.12), (0, 0, 2.84), M['ceil'], shk, bevel=0.03)
    M['calamp'] = mat('ca_lampm', (1, 1, 1), 0.3, emit=(1.0, 0.9, 0.76), es=3.0)
    for yy in (-0.55, 0.55): box('ca_lamp', (9.0, 0.12, 0.02), (0, yy, 2.775), M['calamp'], shk)
    kl = bpy.data.objects.get('ca_key')
    if kl: kl.location.z = MI.z + 2.6; kl.data.energy *= 0.7
    M['tun'] = mat('tunnel', srgb('#15181b'), 0.85)
    for yy in (-3.4, 3.4): box('ca_tunwall', (80, 0.3, 5.0), (0, yy, 1.6), M['tun'], Cc['root'])
    box('ca_tunroof', (80, 7.1, 0.3), (0, 0, 4.25), M['tun'], Cc['root'])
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
    Cc['tdash'] += [box('ca_tlN%d' % i, (0.8, 0.1, 0.06), (0, -2.6, 1.6), M['ltube'], Cc['root']) for i in range(8)]

# ---------- pose helpers ----------
def gaze(t, pairs):
    """living eyes on a REAL target (HUMANS.md 'Living eyes', rule 9): after all holds, one scene update, then each
    (person, target point or person, kw) gets face.life(look_at=...). A person as target means their eyes."""
    if not HUM: return
    bpy.context.view_layer.update()
    for P, tg, kw in pairs:
        if not P or not P.get('human'): continue
        if isinstance(tg, dict): tg = human.eye_world(tg)
        face.life(P, t, look_at=tuple(tg), **kw)
def _idle(P):
    """the kit's standing weight shift (main c777381) for everyone except him: the camera is his eyes and the phone
    rides on his chest, so his weight shift would sway every POV frame and push the camera into his own (hidden) head
    and collar (cloud clip, 12 Dec); he stands as before, the others shift their weight"""
    return 0.0 if P is S.get('you') else None
def stand(P, loc, face, t, seed=0, tilt=0.0):
    if P.get('human'):   # standing, never frozen: a slow breath in the lean and the head
        human.pose(P, loc, face, t, 0.0, tilt=tilt * 1.4 + 0.008 * math.sin(t * 1.3 + seed), arms='still', idle=_idle(P))
        human.look(P, tilt * 3.2 + 0.03 * math.sin(t * 0.7 + seed), 0.05 * math.sin(t * 0.45 + 2 * seed)); return
    pose_pawn(P, loc, face, 0.012 * math.sin(t * 1.7 + seed), tilt)
def place(P, loc, face, bob=0.0, squash=0.0, tilt=0.0, t=None):
    if P.get('human'):
        tt = bpy.context.scene.frame_current_final / FPS if t is None else t
        human.pose(P, loc, face, tt, 0.0, tilt=tilt + 0.006 * math.sin(tt * 1.3), arms='still', idle=_idle(P))
        human.look(P, 0.02 * math.sin(tt * 0.7), 0.0); return
    pose_pawn(P, loc, face, bob, tilt, 1.0, squash)
def pose_walker(P, w, offset=(0, 0, 0)):
    """lf.walk result -> pawn hop, or the mocap walk with its phase on the distance walked (planted feet)"""
    if not P.get('human'): lf.pose_walker(P, w, offset=offset); return
    k = w['k']; tot = w.get('total', 0.0); dur = max(1e-3, w['t1'] - 0.25 - w['t0'])
    d = eio(k) * tot; v = tot * 6 * k * (1 - k) / dur if 0 < k < 1 else 0.0      # eio' = 6k(1-k)
    human.pose(P, w['loc'] + Vector(offset), w['face'], 0.0, walk_k=eio(clamp(v / 1.2)), dist=d, arms='swing', idle=_idle(P))   # eased: the mocap legs and floor drop blend in over ~0.3 s, no hop
    if os.environ.get('R23_WDBG'): print('WDBG', P['arm'].name, round(bpy.context.scene.frame_current_final), round(k, 4), round(clamp(v / 0.9), 4), round(d, 4), round(w['face'], 3), tuple(round(x, 3) for x in w['loc']), tuple(round(x, 4) for x in P['body'].location))
_walk0 = lf.walk
def walk(t, t0, pts, **kw):
    w = _walk0(t, t0, pts, **kw)
    Q = [(p[0], p[1]) for p in pts]
    segs = [math.hypot(Q[i][0] - Q[i - 1][0], Q[i][1] - Q[i - 1][1]) for i in range(1, len(Q))]
    w['total'] = sum(segs); w['t0'] = t0
    if w['k'] <= 0 and len(Q) > 2:   # turn towards where the walk actually heads (the first 0.18 m), as the moving face does
        d, i = 0.18, 0
        while i < len(segs) - 1 and d > segs[i]: d -= segs[i]; i += 1
        f = d / segs[i] if segs[i] else 0; px = Q[i][0] + (Q[i + 1][0] - Q[i][0]) * f; py = Q[i][1] + (Q[i + 1][1] - Q[i][1]) * f
        d0 = math.atan2(py - Q[0][1], px - Q[0][0]); f0 = kw.get('face0')
        w['face'] = lf.ang_lerp(f0 if f0 is not None else d0, d0, eio(rm(t, t0 - 0.35, t0)))
    return w
_pose_arm0 = pose_arm
def pose_arm(P, reach=0.0, lift=0.0, **kw):
    if P.get('human'):
        if 'ph' in P: human.hold_phone(P, lift=lift, reach=max(reach, -0.3)); P['_hold'] = (round(lift, 3), round(max(reach, -0.3), 3)); pov_grip(P)
        return
    _pose_arm0(P, reach=reach, lift=lift, **kw)
GRIP = [float(v) for v in os.environ.get('R23_GRIP', '8,60,10,10,25,20').split(',')]
KIT_GRIP = ((8, 84, 40), (10, 88, 40), (12, 90, 42), (14, 92, 44)); KIT_THUMB = (-6, 4, 4)   # human.grip's angles
REST = float(os.environ.get('R23_REST', '0.2'))   # thumb at rest: the kit's tap pose 20 % of the way, so it lies on the lower right of the screen
POVGRIP_FILE = os.path.join(HERE, 'povgrip.json')
POVGRIP = {} if os.environ.get('R23_POVGRIP_NEW') == '1' or not os.path.exists(POVGRIP_FILE) else json.load(open(POVGRIP_FILE))
def _frozen_grip(P, side, k):
    key = '%s kit%d' % (side, round(k))
    if key not in POVGRIP:
        import grasp
        P['_solving'] = True
        try: pov_grip(P, side, kit=k)
        finally: P['_solving'] = False
        pb_ = P['arm'].pose.bones; POVGRIP[key] = {n: list(pb_[n].rotation_quaternion) for n in grasp._bones(side)[1:]}
        if os.environ.get('R23_POVGRIP_SAVE', '1') == '1': json.dump(POVGRIP, open(POVGRIP_FILE, 'w'), indent=0)
        print('POVGRIP solved', key)
    return POVGRIP[key]
def scan_grip(P):
    """the inspector's scanner hand (31 Dec 2026, the PC's steady check): hold_scanner fits fingers and thumb to the scanner on
    every frame, and that fit has two answers close together (cached under hand positions rounded to 0.1 mm), so on the PC his
    thumb tipped 10.3 mm between them in out + check while the cloud always got the same one. The scanner sits in the hand the
    same way at every raise, so the fingers relative to the hand are one set: fitted once (cloud, check@22.5, raised) and stored
    in povgrip.json under 'scan <side>' like the phone grip; every frame on every computer uses exactly that set."""
    import grasp
    side = P.get('scanner_side', 'r'); key = 'scan ' + side; pb_ = P['arm'].pose.bones
    if key not in POVGRIP:
        POVGRIP[key] = {n: list(pb_[n].rotation_quaternion) for n in grasp._bones(side)[1:]}
        if os.environ.get('R23_POVGRIP_SAVE', '1') == '1': json.dump(POVGRIP, open(POVGRIP_FILE, 'w'), indent=0)
        print('POVGRIP solved', key, 'at', round(bpy.context.scene.frame_current_final, 2))
    for n, q in POVGRIP[key].items(): pb_[n].rotation_mode = 'QUATERNION'; pb_[n].rotation_quaternion = q
    bpy.context.view_layer.update()
def pov_grip(P, side='r', tap=None, swipe=0.0, kit=0.0, on=None, span=None):
    """his phone hand seen from his own eyes: thumb resting on the lower right of the screen (the kit's tap pose
    REST of the way; tap/swipe press and slide it), fingertips peeking round the far edge. kit 0..1 blends the fingers
    to the kit's own wrap (right for the look-up view, where the hand is seen from further away and below). The grip
    fit (grasp.py, 11 Dec 2026) runs last: fingers and thumb touch the phone, never go through it. (Before the fit,
    the 'thumb' on the screen in the 10 Dec stills was really the index tip curled through the phone.)"""
    a1, a2, a3 = GRIP[:3]
    # 22 Dec 2026 (steady check, main 9364425): the grip fit has two answers close together, and tiny frame-to-frame
    # changes tipped the thumb and index between them (39-56 mm, on and off the screen, seen in neighbouring stills).
    # With STEADY the phone grip is fitted ONCE (the resting grip, kit=0, and the kit's own wrap, kit=1; the phone
    # sits in the hand the same way in every hold) and stored in povgrip.json (committed), so every frame and every
    # machine uses the same fingers; a kit blend slerps between the two. Only the swipe thumb (on=) is solved per
    # frame. The fit itself is chaotic (the same frame gave thumb-on-glass in one run and thumb-under in the next), so
    # the stored kit0 is the one checked by eye at the cover (hook@4.0: thumb pad on the lower right of the glass, as in
    # the approved hook stills); kit1 was fitted at swipe@11.2. Delete a key to re-solve it, then look at the stills.
    if STEADY and 'ph' in P and tap is None and swipe == 0 and not P.get('_solving'):
        A = _frozen_grip(P, side, 0.0); B = _frozen_grip(P, side, 1.0) if kit > 0 else None
        pb_ = P['arm'].pose.bones
        for n, q in A.items():
            qa = Quaternion(q); qq = qa.slerp(Quaternion(B[n]), kit) if B else qa
            pb_[n].rotation_mode = 'QUATERNION'; pb_[n].rotation_quaternion = qq
        P.setdefault('held', {})[side] = ([P['ph']], 'phone'); bpy.context.view_layer.update()
        if on is not None: thumb_to(P, side, on[0], on[1], on[2], span)
        return
    human.thumb(P, tap=REST if tap is None else tap, swipe=swipe, side=side)
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        for j, a in ((1, a1 + 2 * i), (2, a2 + 2 * i), (3, a3)): human._curl(P, '%s_0%d_%s' % (f, j, side), math.radians(lerp(a, KIT_GRIP[i][j - 1], kit)), side)
    if getattr(human, 'AUTO_GRASP', False): human._fit(P, side, P['ph'], 'phone')
    if on is not None: thumb_to(P, side, on[0], on[1], on[2], span)
TH_PAD = float(os.environ.get('R23_THPAD', '0.019'))   # thumb bone tip to the pad's skin, in rig units (about 7 mm)
TT_HOVER = float(os.environ.get('R23_TTHOVER', '0.012'))   # the swipe thumb's way in: this far over the glass (rig units)
TT_OUT = 0.55 if STEADY else 0.3   # the thumb's way back to rest after the swipe lands (s); 0.3 s moved it 11 mm a frame
TT_LAND = 0.6                                                # share of the way in spent reaching the hover pose
def thumb_to(P, side, px, py, k, span=None):
    """put the thumb pad on his screen at drawing pixel (px, py), k 0..1 of the way from the resting thumb: a small
    solve over the thumb's base turn (two axes) and the bend of its outer joints, then lifted a hair at a time until
    nothing crosses the phone. The swipe needs the thumb ON the knob, not hovering over it."""
    if k <= 0: return
    if span:   # 22 Dec 2026 (steady check): the swipe solved the thumb afresh at every knob pixel and tipped between two
        # answers (57 mm, frames 291/301), and the kit's settle threw it off the screen when the turn from rest crossed the
        # glass. His thumb only reaches the right part of the slider (best of 50 start poses: 58 mm short of px 92), so
        # with steady hands it comes in lifted, lands on the track at span[0], meets the knob there and pushes it to
        # span[1]. Three poses, solved once each; the thumb turns between them, no settle.
        pb = P['arm'].pose.bones; nm = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
        q0 = [pb[n].rotation_quaternion.copy() for n in nm]
        if 'tt_path' not in P:   # the track solved at 5 points; each takes the pose nearest the last one that reaches its point (short path)
            pts = [_thumb_solve(P, side, span[0], py)]; x_ = P.get('tt_x')
            for i in range(1, 5):
                pts.append(_thumb_solve(P, side, lerp(span[0], span[1], i / 4.0), py, near=x_)); x_ = P.get('tt_x')
            qh = {e_: _thumb_solve(P, side, e_, py, lift0=TT_HOVER, near=P.get('tt_x')) for e_ in span}   # hover over each end: in over the start, out over the end
            P['tt_path'] = (qh, pts)
        qh, pts = P['tt_path']; qh = qh[span[1] if px >= span[1] else span[0]]
        if qh is None or None in pts: return
        sl = lambda A_, B_, u_: [a_.slerp(b_ if a_.dot(b_) >= 0 else -b_, u_) for a_, b_ in zip(A_, B_)]
        u = max(0.0, min(1.0, (px - span[0]) / float(span[1] - span[0]))) * 4; i_ = min(3, int(u))
        land = sl(pts[i_], pts[i_ + 1], u - i_)
        if k < TT_LAND: q = sl(q0, qh, eio(k / TT_LAND))
        else: q = sl(qh, land, eio((k - TT_LAND) / (1 - TT_LAND)))
        for n, q_ in zip(nm, q): pb[n].rotation_quaternion = q_
        bpy.context.view_layer.update(); return
    q1 = _thumb_solve(P, side, px, py)
    if q1 is None: return
    _thumb_apply(P, side, q1, k)
def _thumb_solve(P, side, px, py, lift0=0.0, x_start=None, near=None):
    pb = P['arm'].pose.bones; B = P['arm'].data.bones; nm = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    q0 = [pb[n].rotation_quaternion.copy() for n in nm]
    Mh = B['hand_' + side].matrix_local.to_3x3()
    ax1 = [(B[nm[0]].matrix_local.to_3x3().inverted() @ (Mh @ Vector(v))).normalized() for v in ((1, 0, 0), (0, 0, 1))]
    import grasp; axc = [grasp._curl_axis(P, n, side) for n in nm[1:]]
    rig = P['rig']; A = P['arm']
    def put(x):
        pb[nm[0]].rotation_quaternion = q0[0] @ Quaternion(ax1[0], x[0]) @ Quaternion(ax1[1], x[1])
        for n, q, ax in zip(nm[1:], q0[1:], axc): pb[n].rotation_quaternion = q @ Quaternion(ax, x[2])
    def tip():
        bpy.context.view_layer.update(); return rig.matrix_world.inverted() @ (A.matrix_world @ pb[nm[2]].tail)
    key = ('tt', side, round(px), round(py), lift0, tuple(x_start or ()), tuple(near or ())) + tuple(round(c, 3) for q in q0 for c in q)
    cache = P.setdefault('tt_cache', {})
    if key not in cache:
        tgt0 = scr(px, py, dx=-0.0172)
        def err(x, lift):
            put(x); l = tip(); tg = tgt0 + Vector((-(TH_PAD + lift), 0, 0)); return (l - tg).length
        x = [0.0, 0.0, 0.0]; best = None
        if x_start is not None: x = list(x_start)
        elif STEADY:   # 22 Dec 2026: from [0,0,0] alone the search stuck 58 mm short of the knob's start (px 92) and changed
            # branch half way along the slide; with steady hands it is solved only twice, so try a grid of starts
            def _desc(x, lift):
                e = err(x, lift); step = 0.25
                while step > 0.004:
                    moved = False
                    for i in range(3):
                        for sg in (1, -1):
                            y = list(x); y[i] += sg * step; ey = err(y, lift)
                            if ey < e: x, e, moved = y, ey, True
                    if not moved: step *= 0.5
                return x, e
            cands = [_desc([a0, a1, a2], lift0) for a0 in (-0.9, -0.45, 0.0, 0.45, 0.9) for a1 in (-0.9, -0.45, 0.0, 0.45, 0.9) for a2 in (0.0, 0.5)]
            def _clear(x_):   # no part of the thumb through the phone as it stands (so the kit's settle has nothing to move)
                put(x_); bpy.context.view_layer.update(); return human.hand_check(P)['hits'] == 0
            cands = [c for c in cands if _clear(c[0])] or cands
            e_min = min(c[1] for c in cands)
            if near is None: x = min(cands, key=lambda c: c[1])[0]
            else:   # along a path: of the starts that reach the point (within 3 mm of the best), the one nearest the last pose
                ok_ = [c for c in cands if c[1] <= max(0.003, e_min * 1.5)]
                x = min(ok_, key=lambda c: sum((a_ - b_) ** 2 for a_, b_ in zip(c[0], near)))[0]
            if os.environ.get('R23_TTDBG'): print('TTGRID', px, 'best err %.4f' % min(c[1] for c in cands), 'x', [round(v, 2) for v in x])
        for lift in [l_ for l_ in (0.0, 0.004, 0.008, 0.012, 0.018, 0.026) if l_ >= lift0]:
            xs = list(x); e = err(x, lift); step = 0.25
            while step > 0.004:
                moved = False
                for i in range(3):
                    for sg in (1, -1):
                        y = list(x); y[i] += sg * step; ey = err(y, lift)
                        if ey < e: x, e, moved = y, ey, True
                if not moved: step *= 0.5
            P['tt_x'] = list(x); put(x); bpy.context.view_layer.update()
            if not (STEADY and human.hand_check(P)['hits'] == 0):   # (steady: a clear pose stays as solved; the settle lifted the pad off the glass)
                grasp.settle(P, side, grasp._meshes(P['held'][side][0]), None, max_iter=40)   # the kit's own fix: small thumb turns until nothing crosses
            x = ('q', [pb[n].rotation_quaternion.copy() for n in nm])
            hc_ = human.hand_check(P)
            if os.environ.get('R23_TTDBG'): print('TT', px, py, 'lift', lift, 'err %.4f' % e, 'after', tuple(round(c, 3) for c in tip() - tgt0), 'hits', hc_['hits'], {k_: v_ for k_, v_ in hc_['per'].items() if v_})
            if hc_['hits'] == 0: best = x; break
            x = xs
        cache[key] = best
        for n, q in zip(nm, q0): pb[n].rotation_quaternion = q   # leave the thumb at rest: the caller turns it
    return None if cache[key] is None else cache[key][1]
def _thumb_apply(P, side, q1s, k):
    import grasp
    pb = P['arm'].pose.bones; nm = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    q0 = [pb[n].rotation_quaternion.copy() for n in nm]
    for n, q_0, q_1 in zip(nm, q0, q1s):
        if q_0.dot(q_1) < 0: q_1 = -q_1
        pb[n].rotation_quaternion = q_0.slerp(q_1, k)
    if 0 < k < 1:   # part way between rest and knob the thumb can cross the phone's edge: the kit's settle lifts it clear
        bpy.context.view_layer.update()
        if human.hand_check(P)['hits']:
            if os.environ.get('R23_TTDBG'): print('TTSETTLE k %.3f' % k)
            grasp.settle(P, side, grasp._meshes(P['held'][side][0]), None, max_iter=40)
_hide_self0 = hide_self
def hide_self(P, on):
    if P.get('human'):
        if P.get('hh') != on: human.hide_head(P, on); P['hh'] = on
        return
    _hide_self0(P, on)
def screen_pose(P):
    mw = P.get('rig', P['ph']).matrix_world; r = mw.to_3x3().normalized()
    return mw @ Vector((-0.02, 0, 0)), (r @ Vector((-1, 0, 0))).normalized(), (r @ Vector((0, 0, 1))).normalized()
def pov_cam(P, dist, lens, side=0.0, up=0.0, tgt_dz=0.0, fstop=2.0):
    """looking straight at his screen from where his eyes are (his own body hidden, the hand and arm stay)"""
    bpy.context.view_layer.update()
    c, n, u = screen_pose(P); s = n.cross(u).normalized()
    if dist < 0.72:      # the close POVs: a little further back and the phone lower in frame, so the captions
        dist += 0.16; tgt_dz += 0.075   # (y 250-650 at the top) never sit on the screen (Reel 23 overlay check, 10 Dec)
    # the screen faces the camera with only a slight natural tilt (Mads 10 Dec 2026: slightly tilted looks better than
    # dead square; never tilted down or away): the camera sits a little below the aim line, about 3 degrees
    up = tgt_dz - 0.045
    loc = c + (n * dist + s * side + u * up) * PK; tgt = c + (u * tgt_dz + s * side) * PK
    return (tuple(loc), tuple(tgt), lens, fstop, tuple(c), 0.08)
def look_up_cam(P, others, k=float(os.environ.get('R23_LUK', '0.7')), lens=float(os.environ.get('R23_LUL', '16'))):
    """from his eyes (just in front of them), the gaze lifted from his phone towards the faces of <others>"""
    bpy.context.view_layer.update(); c, n, u = screen_pose(P); hc, hr = head_ball(P)
    eyep = (human.eye_world(P) + (c - human.eye_world(P)).normalized() * float(os.environ.get('R23_LUF', '0.04'))) if HUM else hc + (c - hc).normalized() * 0.09   # real eyes (the old point sat at chin height, inside his hidden head)
    # aim at where their faces end up (fixed), not at the moving heads: the camera never twitches with their step
    faces = STAND['you'] + Vector((0, -float(os.environ.get('R23_SEEY', '0.62')), 1.48))
    tgt = c.lerp(faces, k)
    return (tuple(eyep), tuple(tgt), lens, 3.2, tuple(c.lerp(faces, 0.5)), 0.08)
def ots_cam(P, back=0.5, upk=0.4, side=0.4, lens=28, fstop=2.8, tgt_up=0.2):
    """beside his head, looking at his screen (the world beyond it in view)"""
    bpy.context.view_layer.update()
    c, n, up = screen_pose(P); sd = n.cross(up).normalized()
    return (tuple(c + n * back + up * upk + sd * side), tuple(c + up * tgt_up - sd * 0.06), lens, fstop, tuple(c), 0.2)
def OTS(P):
    """beside his head on his right, level with his ear: the edge of his head in frame, the screen beyond"""
    return ots_cam(P, 0.8, 0.36, -0.55, 28, 2.8, 0.12)
def drift(t, a, amp=0.012):
    return Vector((amp * math.sin(t * 0.9 + a), amp * 0.7 * math.sin(t * 0.7 + 2 * a), amp * 0.5 * math.sin(t * 0.5 + a)))
def pulse_(t, t0, w=0.5): return math.sin(math.pi * rm(t, t0, t0 + w)) if t0 <= t <= t0 + w else 0.0
def blend_cam(A, B, k):
    L = lambda x, y: tuple(Vector(x).lerp(Vector(y), k))
    out = (L(A[0], B[0]), L(A[1], B[1]), lerp(A[2], B[2], k), lerp(A[3], B[3], k), L(A[4], B[4]),
           lerp(A[5] if len(A) > 5 else 0.3, B[5] if len(B) > 5 else 0.3, k))
    return out + tuple(B[6:])
def on_screen(o, px, py, dz=-0.0172):
    o.location = scr(px, py, dx=dz)

def park():
    S['force_pov'] = False
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S.get('props', []): o.location = (0, 0, -100)
    for k in ('touch', 'knob', 'dialog', 'dmark'): vis(S[k], False)
    S['plight2'].data.energy = 0
    for P in FIGS:
        if 'screen' in P: hide_self(P, False)
    pose_arm(S['you'])

# ---------- the dark room: hook + para (one camera, no cut; the rewind is the Reel's one whip) ----------
def void(t, sid, a, b, platform=False):
    you = S['you']
    if platform:   # on the platform: he stands in the little triangle (the moment of 'off', seen first); the colleagues talk to him
        crew_stand(t); S['force_pov'] = True
    else:
        env('dark'); place(you, VOID, math.radians(90))
    pose_arm(you, lift=float(os.environ.get('R23_HOOKLIFT', '0.7')) if platform else 0.35); hide_self(you, True)
    if sid == 'hook':   # "Lavt batteri": the red battery glow pulses on its word
        S['plight2'].data.color = (1, 0.2, 0.15); S['plight2'].data.energy = 0.25 + 1.0 * pulse_(t, C['battLow'], 0.5)
    phone_state(you, screen_at(t, sid))
    if sid == 'hook':   # the thumb on Mobildata, off it goes on its word
        k = rm(t, C['dataOff0'] - 0.35, C['dataOff0'] - 0.1) * (1 - rm(t, C['dataOff0'] + 0.1, C['dataOff0'] + 0.35))
        if k > 0.02: on_screen(S['touch'], *TILE_DATA); vis(S['touch'], True, 0.5 + 0.5 * k)
    e = eio(rm(t, 0, SH['para'][1]))
    # tgt_dz 0.01: the phone sits ~90 px lower than the other close POVs, under the tall 750 kr. hook block (Mads stills 10 Dec)
    if platform:   # 22 Dec: phone a little further off and lower (under the taller hook block), deeper focus so the platform and the colleagues read behind it
        _h = [float(x) for x in os.environ.get('R23_HOOKCAM', '1.1,0.12,5').split(',')]
        cam = pov_cam(you, _h[0] - 0.06 * e, 50, up=0.035, tgt_dz=_h[1], fstop=_h[2])
    else: cam = pov_cam(you, 0.66 - 0.06 * e, 50, up=0.035, tgt_dz=0.01, fstop=2.2)
    if sid == 'para':
        w = rm(t, C['rewind'], b); w = w * w
        if w > 0:   # the rewind whip: the camera swings up and away, motion blur does the rest
            c, n, u = screen_pose(you); sd = n.cross(u).normalized()
            cam = (tuple(Vector(cam[0]) + n * 0.5 * w + u * 0.3 * w), tuple(Vector(cam[1]) + sd * 2.2 * w + u * 1.4 * w)) + cam[2:]
    return cam

# ---------- the station ----------
WIDE = (tuple(MO + Vector((0.2, 5.0, 1.7))), tuple(MO + Vector((0.45, 1.0, 1.05))), 30, 3.2, tuple(MO + Vector((0.55, 1.1, 1.0))), 0.25)   # straight behind the little triangle: all three read
def wide(t, seed=0.3):
    return (tuple(Vector(WIDE[0]) + drift(t, seed, 0.008)),) + WIDE[1:]
def train_for(t, sid):
    if sid == 'lost':
        door = 1 - eio(rm(t, C['doors'], C['doors'] + 0.4)); dt = max(0.0, t - C['go'])
        return 2.2 * dt * dt + 0.4 * dt, door
    if sid == 'send':
        door = 1 - eio(rm(t, C['go2'] - 0.45, C['go2'] - 0.1)); dt = max(0.0, t - C['go2'])
        return 2.2 * dt * dt + 0.4 * dt, door
    if sid == 'tip': return 0.0, 1.0      # the next train stands in with its doors open (they board in 'send')
    return 400.0, 0.0
def crew_stand(t, lean=0.0):
    you, c1, c2 = S['you'], S['c1'], S['c2']
    place(you, STAND['you'], FACE_TRACK)
    if HUM:   # on "ser" each takes one small step in beside the phone and leans over it, looking down at the screen
        pose_arm(you, lift=0.35); bpy.context.view_layer.update(); c, n, u = screen_pose(you)
        for P, key, side, seed in ((c1, 'c1', 1, 1), (c2, 'c2', -1, 2)):
            see = STAND['you'] + Vector((float(os.environ.get('R23_SEEX', '0.5')) * side, -float(os.environ.get('R23_SEEY', '0.62')), 0))
            loc = STAND[key].lerp(see, lean)
            f_see = math.atan2(c.y - see.y, c.x - see.x)
            face = lf.ang_lerp(FACE_STAND[key], f_see, lean)
            stp = 4 * lean * (1 - lean)
            human.pose(P, loc, face, t, walk_k=min(1.0, 1.6 * stp), dist=(STAND[key] - see).length * lean, arms='still',
                       tilt=float(os.environ.get('R23_SEET', '0.16')) * lean + 0.008 * math.sin(t * 1.3 + seed))
            human.look(P, 0.55 * lean + 0.03 * math.sin(t * 0.7 + seed), 0.05 * math.sin(t * 0.45 + 2 * seed) * (1 - lean))
        # eyes lead: they drop to his screen 0.1 s before the heads lean in (a blink on the turn) and come back up to
        # his face 0.35 s before the step back; otherwise they hold his eyes (he is talking to them)
        t_dn, t_up = C['see'] - 0.1, SH['off'][0] - 0.35
        on = t_dn <= t < t_up
        gaze(t, [(P, c if on else you, dict(reading=on, blinks=(t_dn, t_up))) for P in (c1, c2)])
        return
    # the colleagues stand facing him; on "ser" they turn to his phone, lean in and take a small step closer
    stand(c1, STAND['c1'] + Vector((0.05, 0.02, 0)) * lean, FACE_STAND['c1'] + math.radians(22) * lean, t, 1, 0.12 * lean)
    stand(c2, STAND['c2'] + Vector((-0.05, 0.02, 0)) * lean, FACE_STAND['c2'] - math.radians(22) * lean, t, 2, 0.12 * lean)
def station(t, sid, a, b):
    env('metro')
    x, door = train_for(t, sid); lf.pose_train(x, door)
    k = eio(clamp(door)) if abs(x) < 0.05 else 0.0
    for lv, d, sg in S.get('psd', []): lv.location.x = d + sg * (0.4 + 0.78 * k)
    for i, w in enumerate(S['wait']): stand(w, MO + Vector((-5.5 - 2.4 * i, 2.4 + 0.8 * (i % 2), 0)), FACE_TRACK + math.radians(20 * i - 15), t, i)
    you = S['you']
    if sid in ('hook', 'para'): return void(t, sid, a, b, platform=True)
    if sid == 'crew':
        # the three come in from the right, one after another, and stop at the edge
        for i, key in enumerate(('c2', 'you', 'c1')):
            w = walk(t, C['walk'] - 0.3 + 0.06 * i, [WALK_IN[key] - MO, STAND[key] - MO], speed=1.75 - 0.05 * i, face0=math.radians(180), face1=FACE_STAND[key])
            pose_walker(S[key], w, offset=MO)
        pose_arm(you); phone_state(you, screen_at(t, sid))
        hb = eio5(rm(t, b - 0.9, b + 0.0))       # the hand-over into his screen starts as they arrive (same place: no cut)
        # straight in through the back of his head (a wipe, as in tip -> send) to his view, so the screen is never
        # seen at an angle (Mads 10 Dec 2026: a shown screen always faces the camera squarely)
        return blend_axis(wide(t), pov_cam(you, 0.62, 50, fstop=1.8), hb, you) if hb > 0 else wide(t)
    if sid in ('batt', 'swipe', 'off', 'popup'):
        S['force_pov'] = sid != 'batt'
        # 26 Dec 2026 (jitter check): eased in AND out; the old ease-out started c2's step at full speed on the word (her
        # shin moved 21 px in one frame, near the lens). It starts 0.1 s earlier, with the eyes, and lands about as before.
        lean = eio(rm(t, C['see'] - 0.1, C['see'] + 0.45)) * (1 - eio(rm(t, SH['off'][0] - 0.3, SH['off'][0] + 0.3)))
        crew_stand(t, lean)
        lift = 0.35; reach = 0.0
        if sid == 'swipe':
            reach = 0.12 * eb(rm(t, a, a + 0.4))
        pose_arm(you, reach=reach, lift=lift)
        if HUM and sid == 'swipe':   # his thumb slides the knob across (it lands as the screen turns green)
            kn = eio(rm(t, C['swipeDone'] - 0.45, C['swipeDone'])); dn = eio(rm(t, C['swipeDone'] - 0.75, C['swipeDone'] - 0.45)) * (1 - eio(rm(t, C['swipeDone'], C['swipeDone'] + TT_OUT)))
            if dn > 0: pov_grip(you, on=(lerp(92, 316, kn), 656, dn), span=(240, 316) if STEADY and os.environ.get("R23_SPAN", "1") == "1" else None)   # thumb pad on the knob, sliding it
        phone_state(you, screen_at(t, sid), 'ok' if sid == 'swipe' and t >= C['swipeDone'] else None, t)
        screen_bits(t, sid)
        POV = pov_cam(you, 0.62, 50, up=0.03, fstop=1.8)
        _sw = [float(x) for x in os.environ.get('R23_SW', '0.95,16,0.2,-0.15').split(',')]; SW = pov_cam(you, _sw[0], _sw[1], side=_sw[3], tgt_dz=_sw[2], fstop=3.2)   # his POV pulled back and shifted up (square to the screen): the colleagues lean in over the phone
        if HUM: SW = look_up_cam(you, (S['c1'], S['c2']))   # real eyes can't pull back: he lifts his gaze from the phone to the two leaning in
        if sid == 'batt': return POV
        # the swipe itself is seen square and close (POV); only once it's done does his view ease back so the two
        # colleagues lean in ("og de ser det"); it eases back in across the cut to 'off', before the first toggle
        h2 = eio5(rm(t, SH['off'][0] - 0.3, SH['off'][0] + 0.35))
        if sid == 'swipe':
            h = eio5(rm(t, C['swipeDone'] + 0.02, C['swipeDone'] + 0.6))
            if HUM and h > 0:
                dn_ = eio(rm(t, C['swipeDone'] - 0.75, C['swipeDone'] - 0.45)) * (1 - eio(rm(t, C['swipeDone'], C['swipeDone'] + TT_OUT)))   # (22 Dec: this call used to drop the thumb home in one frame)
                pov_grip(you, kit=h * (1 - h2), on=(316, 656, dn_) if dn_ > 0 else None, span=(240, 316) if STEADY and dn_ > 0 else None)
            cam = blend_cam(POV, SW, h)
            return blend_cam(cam, POV, h2) if h2 > 0 else cam
        if sid == 'off' and h2 < 1:
            if HUM: pov_grip(you, kit=1 - h2)
            return blend_cam(SW, POV, h2)
        cam = POV
        if sid == 'popup':
            e = eio(rm(t, a, b)) * 0.4
            cam = pov_cam(you, 0.62 - 0.14 * e, 50, up=0.03 - 0.03 * e, tgt_dz=-0.04 * e, fstop=1.8)
            # the cut to the platform view: rack focus through blur (time changes: they board)
            cam = defocus(cam, eio5(rm(t, b - 0.4, b)))
        return cam
    if sid == 'lost':
        cam = (tuple(MO + Vector((-3.2, 5.6, 1.6)) + drift(t, 0.9, 0.006)), tuple(MO + Vector((3.5, -1.2, 1.3))), 30, 3.2, tuple(MO + Vector((1.0, -1.0, 1.4))), 0.2)
        cam = defocus(cam, 1 - eio5(rm(t, a, a + 0.45)))
        return defocus(cam, eio5(rm(t, b - 0.4, b)))       # rack focus out: into the car
    if sid == 'tip':
        crew_stand(t)
        pose_arm(you, lift=0.35); phone_state(you, screen_at(t, sid))
        if t >= C['tipOk']: S['plight2'].data.color = (0.55, 0.85, 1.0); S['plight2'].data.energy = 1.4 * pulse_(t, C['tipOk'], 0.7)
        cam = pov_cam(you, 0.6, 50, up=0.03, fstop=1.8)
        cam = defocus(cam, 1 - eio5(rm(t, a, a + 0.45)))      # rack focus in from the desk
        hb = eio5(rm(t, b - 0.5, b + 0.0))                  # same place: pull back to the wide view for 'send'
        return blend_cam(cam, wide(t, 1.3), hb) if hb > 0 else cam   # straight back out through his head: it reappears filling the frame (a wipe), then the pull-back
    # send: the same wide view as 'crew'; they walk into the open door, the doors close, the train leaves
    # one after another, nearest the door first; inside they spread out
    order = (('c2', -0.25, 0.0, (0.6, -1.9)), ('you', 0.0, 0.55, (-0.45, -1.85)), ('c1', 0.25, 1.0, (0.3, -1.0)))
    for key, dx, dt, inside in order:   # c2 first (to the back right), then him (back left), c1 last once he has left his spot, stays by the door
        path = lf.metro_in((STAND[key].x - MO.x, STAND[key].y - MO.y), dx, inside=inside)
        if STAND[key].y - MO.y < 1.0:    # the colleagues already stand by the doors: along the doors to the gap (clear of the posts), no step back towards him
            path = [path[0], (dx + 0.1 * (1 if STAND[key].x - MO.x > dx else -1), 0.75, 0)] + path[2:]
        w = walk(t, C['board'] + dt, [Vector(p) for p in path], speed=1.7, face0=FACE_TRACK, face1=math.radians(90))   # inside they turn to face the doors
        pose_walker(S[key], w, offset=MO)
    pose_arm(you, reach=-0.3); phone_state(you, screen_at(t, sid))   # phone held in close while boarding
    for key in ('c1', 'c2', 'you'):   # inside the train: they ride with it
        P = S[key]; lr = P['root'].location
        if lr.y < MO.y - 0.6: P['root'].location.x += x
    return wide(t, 1.3)

def screen_bits(t, sid):
    """the touch ring, the swipe knob and the dialog on his screen (cut 1's PhoneRig touch / knob / dialog)"""
    if sid == 'off':
        at = C['dataOff'] if t < C['dataOff'] + 0.15 else C['gpsOff']
        k = rm(t, at - 0.3, at - 0.08) * (1 - rm(t, at + 0.08, at + 0.25))
        if k > 0.02: on_screen(S['touch'], *(TILE_DATA if at == C['dataOff'] else TILE_GPS)); vis(S['touch'], True, 0.5 + 0.5 * k)
    if sid == 'swipe' and t < C['swipeDone']:
        kn = eio(rm(t, C['swipeDone'] - 0.45, C['swipeDone']))
        on_screen(S['knob'], lerp(92, 316, kn), 656); vis(S['knob'], True)
    if sid == 'batt':
        S['plight2'].data.color = (1, 0.2, 0.15); S['plight2'].data.energy = 0.25 + 1.0 * pulse_(t, C['battPulse'], 0.5)
    if sid == 'popup':
        d = eo(rm(t, C['popup'], C['popup'] + 0.35))
        if d > 0:
            S['dialog'].location = scr(204, 618 + 40 * (1 - d), dx=-0.0175); vis(S['dialog'], True, 0.92 + 0.08 * d)
        mk = rm(t, C['better'], C['better'] + 0.45)
        if mk > 0:   # the marker on "For a better experience", drawn from the left
            # 1 Jan 2027 (PC trial frame popup 501): the old left edge -0.101 stuck out past the dialog (-0.0835) and the phone.
            # Now it spans the two headline lines of tex/dialog.png (380 px = 0.167 m: text from px 32 to 299) plus 2 mm each side.
            left = -0.0714; W = 0.1213                # dialog-local screen x of the marker's left edge, and its full width
            cx = left + W * mk / 2
            base = scr(204, 618, dx=-0.0179)
            S['dmark'].location = base + Vector((0, -cx, 0.025)); S['dmark'].scale = (max(mk * W / 0.132, 1e-3), 1, 1)   # the plane is built 0.132 wide

# ---------- the carriage: out -> check, one camera (same place, no cut) ----------
def cam_out(t, you):
    return pov_cam(you, 0.6, 50, up=0.03, fstop=1.8)
def cam_check(t, sh_):
    loc = sh_ @ (Vector((-3.55, -0.12, 1.85)) + drift(t, 0.4, 0.006))
    return (tuple(loc), tuple(sh_ @ Vector((-0.4, -0.15, 1.3))), 30, 3.2, tuple(sh_ @ Vector((-1.4, 0.0, 1.35))), 0.2)
def carriage(t, sid, a, b):
    env('metro'); Cc = S['car']; pose_metro_car(Cc, t, moving=True)
    sh_ = Cc['shake'].matrix_world
    you, c1, c2, insp = S['you'], S['c1'], S['c2'], S['insp']
    talk = lambda n: math.sin(t * 3.1 + n * 2) * 0.05
    place(you, sh_ @ CAR['you'], math.radians(0))
    place(c1, sh_ @ CAR['c1'], math.radians(150) + talk(1), abs(talk(1)) * 0.1)   # the colleagues talk; nobody notices
    place(c2, sh_ @ CAR['c2'], math.radians(30) + talk(2), abs(talk(2)) * 0.1)
    k = eio(rm(t, C['inspector'] - 0.1, C['inspector'] + 1.6))
    ix = lerp(3.6, INSP_END, k); bob = 0.012 * abs(math.sin(t * 6.0)) if 0 < k < 1 else 0.0
    for e, seat, i in S.get('riders', []):
        human.sit(e, seat, math.radians(-90), t, CF, hands='lap'); pt, yw = 0.35 - 0.1 * i, 0.15 * (i - 1)
        if i == 0:   # the near rider looks up at the inspector: eyes first (gaze below), the head follows 0.1 s later, eased
            u = eio(rm(t, C['inspector'] + 0.7, C['inspector'] + 1.3))
            if u > 0:
                d = Vector((ix, -0.12, CF + 1.65)) - (seat + Vector((0, 0, 0.75)))
                pt = lerp(pt, -math.atan2(d.z, math.hypot(d.x, d.y)) * 0.6, u); yw = lerp(yw, math.atan2(d.x, -d.y) * 0.6, u)
        human.look(e, pt, yw)
    sk = eio5(rm(t, C['show'] - 0.2, C['show'] + 0.3))
    if insp.get('human'):   # he walks down the aisle (mocap walk on the distance), scanner up as he reaches them
        v = abs(3.6 - INSP_END) * 6 * k * (1 - k) / 1.7 if 0 < k < 1 else 0.0
        human.pose(insp, sh_ @ Vector((ix, -0.12, CF)), math.radians(180), t, walk_k=eio(clamp(v / 1.2)), dist=3.6 - ix, arms='keep_r', bend=0.12 * sk)
        bpy.context.view_layer.update()
        human.hold_scanner(insp, sk, target=screen_pose(you)[0] if sk > 0.01 else None)
        if STEADY: scan_grip(insp)   # 31 Dec: one stored scanner grip (the PC's per-frame fit tipped his thumb 10 mm between two answers)
        # (media main b01264a: hold_scanner fits the hand to the detailed props scanner itself)
        # his scanner reads the phone: no valid check-in (the case: the app had checked him out)
        props.screen(insp['props_scanner'], 'bad' if t >= C['show'] + 0.35 else 'idle')
    else:
        place(insp, sh_ @ Vector((ix, -0.12, CF)), math.radians(180), bob)
        S['scan'].location = tuple(Vector((0.3, 0.2, 0.95)).lerp(Vector((0.45, -0.3, 1.05)), sk))
    show = eb(rm(t, C['show'] - 0.15, C['show'] + 0.3))
    pose_arm(you, reach=0.85 * show, lift=0.35 * (1 - show) + 0.1 * show)
    phone_state(you, screen_at(t, sid))
    if HUM:   # living eyes on real targets: the colleagues talk to each other, he reads his phone, the inspector looks
        # him in the eye as he comes, then at the phone he scans; the riders react differently (rule 8): the near one
        # looks up at the inspector as he arrives, the others keep their eyes down
        scr_c = screen_pose(you)[0]; t_up = C['inspector'] + 0.6
        pr = [(c1, c2, {}), (c2, c1, {}), (you, scr_c, dict(reading=True)),
              (insp, scr_c if sk > 0.01 else you, dict(blinks=(C['show'] - 0.3,)))]
        for e, seat, i in S.get('riders', []):
            if i == 0 and t >= t_up: pr.append((e, insp, dict(blinks=(t_up,))))
        gaze(t, pr)
    if sid == 'out':   # THE moment: green turns into the empty check-in screen. No banner, no light, no sound
        dim = 1 - 0.25 * rm(t, C['flip'], C['flip'] + 0.4)
        you['plight'].data.energy *= dim
    h = eio5(rm(t, SH['check'][0] - 0.25, SH['check'][0] + 0.85))
    cam = blend_cam(cam_out(t, you), cam_check(t, sh_), h) if sid == 'check' or h > 0 else cam_out(t, you)
    if sid == 'out': cam = defocus(cam, 1 - eio5(rm(t, a, a + 0.45)))   # rack focus in from the platform
    # the slip flies from the inspector and hangs in front of him, facing us
    kf = rm(t, C['slip'] - 0.3, C['slip'])
    if kf > 0:
        sl = S['fslip']
        p_air = sh_ @ Vector((INSP_END - 0.55, -0.15, 1.75)); p_on = sh_ @ Vector((-2.55, -0.1, 1.72))   # 22 Dec review: hangs lower (was 1.8), clear of the caption
        sl.location = p_air.lerp(p_on, kf * kf) + sh_.to_3x3() @ Vector((0, 0.0, 0.42 * math.sin(math.pi * kf)))   # a high arc over the seated heads
        q_on = (Vector(cam_check(t, sh_)[0]) - p_on).to_track_quat('Z', 'Y')
        sl.rotation_euler = Quaternion((0, 0, 1), 1.2).slerp(q_on, eo(kf)).to_euler()
        vis(sl, True, 0.36)
        # the cut to the desk: the camera goes into the white slip (place changes)
        hp = eio5(rm(t, b - 0.4, b))
        if hp > 0: cam = blend_cam(cam, fill_obj(sl, 0.42, 35), hp)
        return cam + (slam(t, [C['slip']], 0.02),)
    return cam

# ---------- the desk: klage -> terms -> lose, one camera panning along it ----------
def cam_letter(t):
    c = DO + D_LET + Vector((0.2, -0.05, 0)); e = eio(rm(t, SH['klage'][0], SH['klage'][1]))
    return (tuple(c + Vector(lerp3((0.0, -0.62, 1.95), (0.02, -0.55, 1.78), e))), tuple(c + Vector((0, 0.04, 0))), 38, 5.0, tuple(c), 0.15)
def cam_terms(t):
    c = DO + D_TERMS + Vector((0.0, -0.02, 0))
    return (tuple(c + Vector((0.01, -0.5, 1.5)) + drift(t, 2.2, 0.003)), tuple(c + Vector((0, 0.03, 0))), 38, 5.0, tuple(c), 0.15)
def cam_lose(t):
    c = DO + D_TERMS + Vector((0.0, -0.01, 0))   # 22 Dec review: paper top below "Du taber." (was -0.08)
    return (tuple(c + Vector((0.0, -0.45, 1.3)) + drift(t, 2.9, 0.003)), tuple(c + Vector((0, 0.02, 0))), 38, 5.0, tuple(c), 0.15)
def desk(t, sid, a, b):
    env('dark')
    S['letter'].location = DO + D_LET   # already there: the camera comes to it through the white slip; S['letter'].rotation_euler = (0, 0, 0.05)
    S['slip'].location = DO + D_SLIP; S['slip'].rotation_euler = (0, 0, -0.12)
    tk = eo(rm(t, SH['terms'][0] - 0.1, SH['terms'][0] + 0.35))
    S['terms'].location = DO + D_TERMS + Vector((1.4 * (1 - tk), 0, 0)); S['terms'].rotation_euler = (0, 0, -0.03 + 0.4 * (1 - tk))
    # the marker sweeps the two lines of the terms, one after the other (cut 1's TERMS_MARK, in a 760 x 1000 drawing)
    TW, TH = 0.62, 0.816
    for i, (x0, y0, wpx) in enumerate(((60, 470 + 2 * 52 - 13, 640), (60, 470 + 3 * 52 - 13, 600))):
        m = rm(t, C['mark'] + 0.3 * i, C['mark'] + 0.3 * i + 0.38)
        o = S['marks'][i]
        if m <= 0: o.location = (0, 0, -100); continue
        wm = wpx / 760 * TW; lx = (x0 / 760 - 0.5) * TW; y = (0.5 - y0 / 1000) * TH
        o.scale = (wm / 0.5 * max(m, 1e-3), 1, 1); o.location = (lx + wm * m / 2, y, 0.0035)
    st = rm(t, C['stamp'] - 0.1, C['stamp'])
    if st > 0:
        sc_ = lerp(2.0, 1.0, eo(st)); S['stamp'].location = (0.0, -0.235, 0.004 + 0.2 * (1 - st)); S['stamp'].rotation_euler = (0, 0, 0.12); S['stamp'].scale = (sc_, sc_, sc_)
        S['dk']['red'].data.energy = 160 * pulse_(t, C['stamp'], 0.6)
    else: S['stamp'].location = (0, 0, -100); S['dk']['red'].data.energy = 0
    # coming in from the slip (paper -> letter), then one camera along the desk
    cam = cam_letter(t)
    h1 = eio5(rm(t, SH['terms'][0] - 0.15, SH['terms'][0] + 0.75)); h2 = eio5(rm(t, SH['lose'][0] - 0.25, SH['lose'][0] + 0.3))
    if h1 > 0: cam = blend_cam(cam, cam_terms(t), h1)
    if h2 > 0: cam = blend_cam(cam, cam_lose(t), h2)
    hin = eio5(rm(t, SH['klage'][0], SH['klage'][0] + 0.55))
    if sid == 'klage' and hin < 1: cam = blend_cam(fill_obj(S['letter'], 0.45, 35), cam, hin)
    if sid == 'lose': cam = defocus(cam, eio5(rm(t, b - 0.4, b)))   # rack focus out: to the platform (the tip)
    return cam + (slam(t, [C['stamp']], 0.025),)

# ---------- camera-made transitions and the head (Reel 19 v5 methods) ----------
def fill_obj(o, dist=0.5, lens=35, side=Vector((0, 0, 1))):
    bpy.context.view_layer.update(); mw = o.matrix_world; c = mw.translation; nrm = (mw.to_3x3() @ side).normalized()
    return (tuple(c + nrm * dist), tuple(c), lens, 3.0, tuple(c), 0.05)
def defocus(cam, amt):
    """rack the focus to 12 cm in front of the lens at f/1.2 by amt (0..1)"""
    if amt <= 0: return cam
    loc = Vector(cam[0]); d = (Vector(cam[1]) - loc).normalized(); near = loc + d * 0.12
    out = list(cam); out[3] = lerp(cam[3], 1.2, amt); out[4] = tuple(Vector(cam[4]).lerp(near, amt)); return tuple(out)
def head_of(P):
    if P.get('human'):
        pb = P['arm'].pose.bones['head']; return P['arm'].matrix_world @ pb.head
    for o in P['mesh']:
        if o.name.startswith('pw_head'): return o.matrix_world.translation.copy()
    return P['root'].matrix_world.translation + Vector((0, 0, 1.35))
def head_ball(P):
    """centre and radius of his head (from the head mesh's bounding box, not its origin, which sits at the neck)"""
    if P.get('human'):
        pb = P['arm'].pose.bones['head']; mw = P['arm'].matrix_world
        return mw @ (pb.head + (pb.tail - pb.head) * 0.45), 0.13
    for o in P['mesh']:
        if o.name.startswith('pw_head'):
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            return (lo + hi) / 2, max(hi - lo) / 2
    return head_of(P) + Vector((0, 0, 0.15)), 0.25
def blend_round(A, B, k):
    """blend_cam, but the camera path goes round his head: a quadratic Bezier through a point just beside his cheek
    on the over-shoulder side, where his head is out of the frame (so it can hide/unhide unseen)"""
    out = blend_cam(A, B, k)
    P = S['you']
    if P['root'].location.z < -50 or k <= 0 or k >= 1: return out
    bpy.context.view_layer.update(); hc, hr = head_ball(P); c, n, u = screen_pose(P)
    a, b = Vector(A[0]), Vector(B[0])
    side = (a if (a - hc).length > (b - hc).length else b) - hc; side.z = 0.0     # towards the far (over-shoulder) end
    fwd = Vector((-n.x, -n.y, 0.0)).normalized()
    side = side - fwd * side.dot(fwd)
    side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
    wd = hc + side * (hr + 0.2) + fwd * 0.08          # beside his cheek, a little forward
    w = 2 * wd - (a + b) / 2                            # Bezier control so the path passes wd at k = 0.5
    loc = a * (1 - k) ** 2 + w * 2 * k * (1 - k) + b * k * k
    return (tuple(loc),) + tuple(out[1:])
def blend_axis(A, B, k, P, back=1.7):
    """A -> B (B = his POV) on a curve that comes in along the screen's normal from behind his head: the last stretch is
    on the axis (his head hides the phone until the lens passes through it: a wipe), so the screen only ever appears
    square to the camera (Mads 10 Dec 2026)"""
    out = blend_cam(A, B, k)
    if k <= 0 or k >= 1: return out
    bpy.context.view_layer.update(); c, n, u = screen_pose(P)
    a, b = Vector(A[0]), Vector(B[0]); w = b + n * back
    loc = a * (1 - k) ** 2 + w * 2 * k * (1 - k) + b * k * k
    return (tuple(loc),) + tuple(out[1:])
def around_head(cam):
    """his own figure (not the arm/phone) is hidden only while his head is out of the frame or behind the lens,
    so it never vanishes on screen; POV and pulled-back POV shots keep it hidden"""
    P = S['you']
    if P['root'].location.z < -50: return cam
    bpy.context.view_layer.update(); hd, hr = head_ball(P)
    loc = Vector(cam[0]); d = (Vector(cam[1]) - loc).normalized(); v = hd - loc; dist = max(v.length, 1e-4)
    ang = d.angle(v) if v.length > 1e-4 else math.pi
    off = ang > math.atan(18.0 / cam[2]) + math.asin(min(1.0, (hr + 0.08) / dist)) + 0.05
    hide_self(P, bool(S.get('force_pov') or off or dist < hr + 0.07))   # close up the head fills the frame: hiding it there is a wipe, never the inside of the mesh
    return cam

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]; a, b = SH[sid]
    park(); s = SET[sid]
    if s == 'void': cam = void(t, sid, a, b)
    elif s == 'station': cam = station(t, sid, a, b)
    elif s == 'car': cam = carriage(t, sid, a, b)
    else: cam = desk(t, sid, a, b)
    jolt = cam[6] if len(cam) > 6 else None
    cam = cam[:6]
    if os.environ.get('R23_SIDE'):   # debug: look at his phone hand from the side (sx,sy,sz in screen right/normal/up units)
        bpy.context.view_layer.update(); c_, n_, u_ = screen_pose(S['you']); r_ = n_.cross(u_).normalized()
        sx, sy, sz = [float(v) for v in os.environ['R23_SIDE'].split(',')]
        cam = (tuple(c_ + r_ * sx + n_ * sy + u_ * sz), tuple(c_), 50, 8.0, tuple(c_), 0.0)
    if s in ('station', 'car'): cam = around_head(cam)
    if os.environ.get('R23_DBG') and S['you']['root'].location.z > -50:
        hd, _hr = head_ball(S['you']); print('DBG hr=%.2f t=%.2f %s cam=%s head=%s dist=%.2f hidden=%s' % (_hr, t, sid, tuple(round(x, 2) for x in cam[0]), tuple(round(x, 2) for x in hd), (Vector(cam[0]) - hd).length, S['you']['mesh'][0].hide_render))
    if HUM: S['plight2'].data.energy *= PK * PK
    if HUM: bpy.context.view_layer.update()   # the grip fit updates the scene mid-pose; without a last update the render showed his thumb from a stale evaluation
    if HUM and (os.environ.get('R23_JOINTCHECK') or kit.argv[0] == 'check'):   # joints in human range (HUMANS.md, main c3d0be6): 'over' must be 0
        import limits
        for key_, P_ in list(S.items()):
            if not isinstance(P_, dict) or not P_.get('human') or P_['root'].location.z < -50: continue
            r_ = limits.check(P_); LOG['joint_n'] = LOG.get('joint_n', 0) + 1
            if r_['over']: LOG.setdefault('joint', []).append([round(t, 3), key_, r_['over'], r_.get('joints')]); print('JOINT', round(t, 3), key_, r_['over'], r_.get('joints'))
    if HUM and (os.environ.get('R23_HANDCHECK') or kit.argv[0] == 'check'):   # BRIEF-CHECKLIST 11 Dec 2026: hands vs what they hold, must be 0 (always on in -- check)
        for key in ('you', 'insp'):
            P_ = S[key]
            if P_['root'].location.z < -50 or not P_.get('held'): continue
            r_ = human.hand_check(P_); LOG['hand_n'] = LOG.get('hand_n', 0) + 1
            if os.environ.get('R23_HANDCHECK') == '3': print('HANDV', round(t, 3), key, r_['hits'], r_['per'])
            if r_['hits'] and os.environ.get('R23_HANDCHECK') == '2':
                import grasp; print('HANDWHERE', grasp.check(P_, grasp._meshes(P_['held']['r'][0]), 'r', where=True).get('bones'))
            if r_['hits']: LOG.setdefault('hand', []).append([round(t, 3), key, r_['hits'], r_['per']]); print('HAND', round(t, 3), key, r_['hits'], r_['per'])
    loc, tgt, lens, fs, foc = cam[:5]; shk = cam[5] if len(cam) > 5 else 0.3
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)
    if HUM and (os.environ.get('R23_LAYERCHECK') or kit.argv[0] == 'check'):   # clothes under clothes seen by the camera (3+ points = a visible mark)
        import checks; bpy.context.view_layer.update(); LOG['layer_n'] = LOG.get('layer_n', 0) + 1
        for P_ in FIGS:
            if P_['root'].location.z < -50 or all(o.hide_render for o in P_['own']): continue
            bad_ = {k_: n_ for k_, n_ in checks.layer_poke(P_, S['cam'], scene=scene).items() if n_ >= 3}
            if bad_: LOG.setdefault('layer', []).append([round(t, 3), sid, P_['root'].name, bad_]); print('LAYER', round(t, 3), sid, P_['root'].name, bad_)
            import fill as _fl
            for tg_ in ('afk_cuff_skin', 'afk_neck_skin'):   # shown-again skin with the own cloth over it, seen by the camera (must be 0)
                n_, seen_ = _fl.poke(P_, tg_, cam=S['cam'], scene=scene)
                if seen_: LOG.setdefault('fillhit', []).append([round(t, 3), sid, P_['root'].name, tg_, seen_]); print('FILLHIT', round(t, 3), sid, P_['root'].name, tg_, n_, seen_)

# ---------- phone screens as display glass (Reel 19, Mads 9 Dec 2026: "the phone screen became too bright") ----------
SCRK = float(os.environ.get('R23_SCRK', '0.42')); PLK = float(os.environ.get('R23_PLK', '0.35'))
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
    try: bs.inputs['Coat Weight'].default_value = 0.35 if not HUM else 0.12
    except Exception: pass
    if HUM:   # held up to his eyes the glass mirrors the bright metro ceiling: less mirror, a touch more light
        try: bs.inputs['Specular IOR Level'].default_value = 0.18
        except Exception: pass
        bs.inputs['Emission Strength'].default_value = SCRK * 1.25
    m['afk_pro'] = 1; lkit.IMG[name] = m
    return m
lkit.tex_mat = _screen_mat
_phone_state0 = phone_state
def phone_state(P, key, glow=None, t=0.0):
    _phone_state0(P, key, glow, t)
    if 'plight' in P: P['plight'].data.energy *= PLK * PK * PK   # the light sits PK times closer to the hand

# ---------- scene lift (Reel 19 v5): light station with glass platform doors, glass car windows, walnut desk ----------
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
    o = bpy.data.objects.get('st_key')
    if o: o.data.energy *= 1.35
def lift_carriage():
    gl = _glass('car_glass', (0.85, 0.9, 0.92), 0.04)
    for o in bpy.data.objects:
        if o.name.startswith(('ca_winF', 'ca_winN2')):
            o.data.materials.clear(); o.data.materials.append(gl)
def _wood(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 4.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 1.6; wv.wave_profile = 'SIN'; wv.bands_direction = 'Y'      # 1 Jan 2027, as Reel 26 (83c03d2): SAW across the grain ended each band in a wavy, torn-looking edge on the desk (PC trial frames klage/terms/lose)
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
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(_wood('desk_walnut'))
    D = S['dk']
    if D.get('key'): D['key'].data.energy *= 1.15
    light('dk_win', 'AREA', (DO.x - 3.0, DO.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], DO)
    cyl('dk_pen', 0.0055, 0.15, (DO.x + 0.25, DO.y - 0.42, 0.0055), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(28)), verts=16)
    import random; rnd = random.Random(23)
    for i in range(26):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=(DO.x + r * math.sin(ang), DO.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)))
        ob = bpy.context.object; ob.name = 'dk_bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))
_build0 = build
def build(ids, mblur):
    _build0(ids, mblur)
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith('phone') and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])
    for o in bpy.data.objects:   # lights at the screen showed as discs in the screen glass: light only
        if o.type == 'LIGHT' and o.parent is not None and ('_ph' in o.parent.name or o.parent.name.startswith('insp_scan')):
            try: o.visible_glossy = False
            except Exception: pass
    if 'station' in LOG['sets']: lift_station()
    if 'car' in LOG['sets']: lift_carriage()
    if 'desk' in LOG['sets']: lift_desk()
    if HUM:   # 23 Dec 2026 (Reel 22's find, kit copy from 986a564): shoe shafts through trouser legs, waistbands through
        # sweaters on walking and standing people. tuck_layers marks what lies deep under the next garment (rest pose,
        # so before any posing); R23_TUCK switches the fix (the check mode counts what the camera sees either way).
        import fill; LOG["fill"] = {P["root"].name: fill.fill(P) for P in FIGS}; LOG["fill"]["cuffs"] = fill.close_cuffs(S["insp"]) if fill.ON else 0; fill.ON and fill.hang_card(S["insp"]); print("FILL", "on" if fill.ON else "off", LOG["fill"])   # 31 Dec: skin under sleeves + collars (PC: dark gap at c1's sleeve ends and collar)
        LOG["tuck"] = {P["root"].name: human.tuck_layers(P, waist=0.10, waist_pull=(0.028 if P is S.get("c1") else 0.012)) for P in FIGS}   # 31 Dec: c1 (pax_m2, T-shirt) needs 28 mm, as in the English video (hum_en.WAIST_PULL): with 12 mm his trousers notched the back hem in send   # waist: trousers keep 10 cm under the top (Reel 22 ffa3c65: no gap under a lifting sweater hem)
        for P in FIGS: human.tuck_show(P, TUCK)

run_long(build, pose, RENDERS, HERE)
if HUM and kit.argv and kit.argv[0] == 'check':   # hand_check total next to CHECK (BRIEF-CHECKLIST rule 11 Dec 2026): must be 0
    _hh = LOG.get('hand', [])
    print('HANDCHECK', sum(h[2] for h in _hh), 'hits in', len(_hh), 'of', LOG.get('hand_n', 0), 'hand checks')
    for h in _hh[:10]: print('  HANDHIT', h)
    _ll = LOG.get('layer', [])
    print('LAYERCHECK', len(_ll), 'frames with clothes through clothes in', LOG.get('layer_n', 0), 'checked (tuck %s)' % ('on' if TUCK else 'off'))
    for l_ in _ll[:12]: print('  LAYERHIT', l_)
    _ff = LOG.get('fillhit', [])
    print('FILLCHECK', sum(f[4] for f in _ff), 'seen points of filled skin under cloth in', len(_ff), 'figure checks (fill %s)' % ('on' if os.environ.get('R23_FILL', '1') == '1' else 'off'))
    for f_ in _ff[:12]: print('  FILLHIT', f_)
    _jj = LOG.get('joint', [])
    print('JOINTCHECK', sum(j[2] for j in _jj), 'over in', len(_jj), 'of', LOG.get('joint_n', 0), 'figure checks')
    for j in _jj[:10]: print('  JOINTHIT', j[:3], str(j[3])[:200])
