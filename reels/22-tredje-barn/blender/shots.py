# reels/22-tredje-barn/blender/shots.py: Reel 22 "Det tredje barn" (Movia bus 14, 500 kr. child rate to the adult,
# decision 25-0152) as Blender plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl
# figures, our GLB bus with its real cabin, our GLB stop, Megascans pavement on the PC).
# Mads, 10 Dec 2026: every cut made before the method changes waits for its Blender pro-look rebuild. The approved
# script and Isabella's one take stay; only the picture is rebuilt.
# The clock is cut 1's voice timeline (../remotion/src/timeline.json: shots, cues, word times). The slip, letter,
# card, reader screens, line sign, stamp and the counter's tags are drawn once by ../remotion/bake.mjs into tex/*.png
# (Blender never draws text). Remotion draws the captions, chips, rewind, grade, corner tag and end card on top of the
# plate (composition Reel22Plate).
# ONE PICTURE (Mads 8 Dec 2026): the counter over the four heads. Frame one shows it (four heads, four tags, one slip
# landing), it comes back at the check (gratis turns green twice, the third child turns red), the stamp lands on the
# red tag, and the fix turns that tag green ("1 barn").
# CAMERA (Mads 7 + 8 Dec 2026, pipeline3d/blender/CAMERA.md): one subject and at most one move per camera shot; same
# place = one eased hand-over, never a cut; cut only for a new place or time; one whip in the Reel (the rewind).
# The camera timeline (CAMS) is separate from the narration's shot list; cam.check(CAMS) must say OK.
#   ~/bpyenv/bin/python shots.py -- camcheck                         (cloud, no render)
#   ~/bpyenv/bin/python shots.py -- still 20 8 bench1@1.0 stop1@5.0   (cloud test stills, CPU Cycles)
#   blender -b --python shots.py -- seqmb 100 256 all                (PC final)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'blender'))
from lkit import *
import lkit, hand, cam
HERE = _D
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: cut 1's timeline ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
C = _T['cues']
DUR = _T['duration']

# ---------- the camera timeline (a new segment = a cut = a new place or time) ----------
# times in seconds; the places: bench (the rear bench inside the bus, day), stop (the street at the stop, day),
# reader (the card reader by the front door, inside), night (the same rear bench, empty, that evening)
T_WHIP = C['rewind'] - 0.02          # the rewind: the one whip
T_CUT1 = T_WHIP + 0.13               # cut on the smear
T_CUT2 = 7.095                       # stop -> reader (she steps in)
T_CUT3 = 9.79                        # reader -> bench (a few seconds later, they sit down)
T_CUT4 = 12.97                       # bench -> stop (the inspector at the door)
T_CUT5 = 15.81                       # stop -> bench (he is with them)
T_CUT6 = 26.03                       # bench -> night (later: the complaint)
T_CUT7 = 32.18                       # night -> stop (the fix: another day)
SEGT = [('bench1', 0.0, T_CUT1), ('stop1', T_CUT1, T_CUT2), ('reader', T_CUT2, T_CUT3), ('bench2', T_CUT3, T_CUT4),
        ('stop2', T_CUT4, T_CUT5), ('bench3', T_CUT5, T_CUT6), ('night', T_CUT6, T_CUT7), ('stop3', T_CUT7, DUR)]
TL.update(_T)
TL['shot_list'] = SEGT                                  # the renders follow the camera shots (one plate per cut)
TL['layout'] = {s: 'reel' for s, a, b in SEGT}
kit.configure(dur=DUR, workdir=HERE, seed=22)
tex_dir(os.path.join(HERE, 'tex'))
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in SEGT}
# the plate's frame spans per render id, for make_plate.py (written each run; committed so the PC has it from the start)
_SEGJ = {'fps': FPS, 'frames': int(round(DUR * FPS)), 'segments': [[sid, int(round(a * FPS)), int(round(b * FPS))] for sid, a, b in SEGT]}
try:
    _p = os.path.join(HERE, 'segments.json')
    if not os.path.exists(_p) or json.load(open(_p)) != _SEGJ: json.dump(_SEGJ, open(_p, 'w'), indent=1)
except Exception: pass
SH = {sid: (a, b) for sid, a, b in SEGT}
def place_of(sid): return sid.rstrip('0123456789')

# ---------- places (world; the bus stands with its root at x = 0 except when it arrives and leaves) ----------
BY = kit.LANE_Y                                         # bus centre line
def bl(x, y, z): return Vector((x, BY + y, z))         # bus-local (bus at x = 0) -> world
FLOOR = 0.40                                            # cabin floor (GLB)
SEAT_Z = 0.96                                           # rear bench seat top (GLB, over the engine)
SEAT_X = -6.12                                          # rear bench cushion centre (cushion x -6.35..-5.92)
SEAT_Y = [-0.77, -0.26, 0.25, 0.76]                     # 0 = her (aisle/door side), 1-3 = the children (3 = the third)
READER = (2.02, -0.45)                                  # our card reader, just behind the front door (GLB door pole at 2.10, -0.95)
DOOR_X = 2.85                                           # front door centre (bus-local x, kerb side)
KERB_STAND = Vector((DOOR_X, -3.58, 0.15))               # where you stand to step in
IN_STEP = bl(DOOR_X, -0.62, FLOOR)                      # first spot inside
PAVE_Z = 0.15
FACE_ROAD = math.radians(90); FACE_REAR = math.radians(180); FACE_FRONT = 0.0
ENV['night'] = dict(bg=(0.016, 0.04, 0.13), bs=1.6, sun=0.0, exp=0.15)   # bs >= 1.5: look.py picks the night city

FIGS = []
_img_plane0 = lkit.img_plane
def _img_plane(name, w, h, key, *a, **kw):
    # lkit's figure() puts a phone screen (phone.idleBus) on the phone; this Reel has no phone screens, and the card
    # replaces the phone (card_hand), so that plane is made from the card image and removed again
    return _img_plane0(name, w, h, 'card' if key.startswith('phone.') else key, *a, **kw)
lkit.img_plane = _img_plane
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P
TINY = (1e-4, 1e-4, 1e-4)
def vis(o, on, s=1.0):
    if isinstance(s, (int, float)): s = (s, s, s)
    o.scale = s if on and min(abs(v) for v in s) > 1e-4 else TINY
def pulse_(t, t0, w=0.5): return math.sin(math.pi * rm(t, t0, t0 + w)) if t0 <= t <= t0 + w else 0.0

def alpha_mat(key, strength=1.0):
    """an image with transparency (tag, stamp): emission from the image, alpha from its alpha"""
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
def decal(name, w, h, key, parent=None, loc=(0, 0, -100), rot=(0, 0, 0), strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength))
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o

# ---------- figures ----------
KID_COL = ['#f08b6e', '#6f8fc4', '#eec25a']             # the daughter (coral), friend 1 (blue), friend 2 (yellow)
def narrow(P, k=0.66, head=0.82):
    """children: a narrower body and a smaller head (build_pawn only scales the height)"""
    for o in P['body'].children:
        if o.name.startswith('pw_body'): o.scale = (k, k, 1.0)
        if o.name.startswith('pw_head'): o.scale = (head, head, head)
def card_hand(P):
    """her Rejsekort in the hand instead of the phone: a portrait card the width of the phone (the fingers keep their
    grip on its long edges), the card face on both sides"""
    ph = P['ph']
    for o in ph.children:
        if o.name.startswith(('ph_body',)) or o is P.get('screen'): bpy.data.objects.remove(o, do_unlink=True); continue
        if o.type == 'LIGHT': o.data.energy = 0
    P.pop('screen', None)
    M.setdefault('cardedge', mat('cardedge', srgb('#e8ecef'), 0.4))
    box(P['root'].name + '_card', (0.006, 0.2, 0.315), (0, 0, 0), M['cardedge'], ph, bevel=0.004)
    for sx, rz in ((0.0035, 90), (-0.0035, -90)):
        o = img_plane(P['root'].name + '_cardf%d' % (rz > 0), 0.315, 0.2, 'card', ph, (sx, 0, 0), (math.radians(90), math.radians(90), math.radians(rz)), strength=0.25)
        o['afk_card'] = 1
def kid(name, col, h, sc):
    P = fig(name, mat('kid_' + col, srgb(col), 0.45), h=h); narrow(P); P['sc'] = sc; return P
# figure sizes against the real-size GLB bus (seat 0.43 deep, 0.51 per place, aisle 0.6, door 2.0 high): the kit pawn
# is 1.55 m and 0.76 m wide, so standing adults are 0.9 of it, seated figures 0.62, children narrower again
def pp(P, loc, face=0.0, bob=0.0, tilt=0.0, sq=0.0):
    pose_pawn(P, loc, face, bob, tilt, P.get('sc', 1.0), sq)

# ---------- build ----------
def sets_for(rid): return {'street', 'bus'}

def build(ids, mblur):
    LOG['sets'] = ['street', 'bus']
    base16(mblur)
    import look
    S['props'] = []
    S['bus'] = build_bus('Bus')
    # line 14 on the signs (the case: Movia bus 14)
    if S['bus'].get('glb'):
        old = look.TEX; look.TEX = os.path.join(HERE, 'tex')
        for n, o in S['bus']['parts'].items():
            if n.startswith('sign_'): o.data.materials.clear(); o.data.materials.append(look.display('bus14_' + n, o, 'sign14', 6.0))
        look.TEX = old
        mr = S['bus']['parts'].get('mount_reader')
    body = S['bus']['body']
    # the card reader on its pole, facing the door (her tap at "Rejsekort", "1 voksen" on "Én voksen")
    M.setdefault('rcase', mat('rcase', (0.035, 0.04, 0.05), 0.35, 0.2)); M.setdefault('rpad', mat('rpad', (0.02, 0.03, 0.05), 0.3, emit=(0.3, 0.6, 1.0), es=0.8))
    rx, ry = READER; face = 0.0
    cyl('rd_pole', 0.03, 1.0, (rx - 0.07 * math.cos(face), ry - 0.07 * math.sin(face), FLOOR + 0.5), M['pole'], body)
    hb = empty('rd', (rx, ry, FLOOR + 0.98), body); hb.rotation_euler = (0, 0, face); S['rd'] = hb
    box('rd_case', (0.09, 0.26, 0.34), (0, 0, 0), M['rcase'], hb, bevel=0.02)
    S['rscr'] = img_plane('rd_scr', 0.22, 0.12, 'reader.idle', hb, (0.0455, 0, 0.08), (math.radians(90), 0, math.radians(90)), strength=1.0)
    # a display is dim glass, not a glowing panel: a clear cover glass 2 mm in front catches the cabin's reflections
    g_ = img_plane('rd_glass', 0.24, 0.14, 'reader.idle', hb, (0.0475, 0, 0.08), (math.radians(90), 0, math.radians(90)))
    g_.material_slots[0].material = look.plain('rd_glass', (0.9, 0.95, 1.0), 0.03, coat=1.0, trans=1.0, ior=1.5) if kit.K.get('look') else mat('rd_glass', (0.9, 0.95, 1.0), 0.05)
    g_.visible_shadow = False; del g_['tex']; del g_['ts']
    box('rd_pad', (0.008, 0.18, 0.1), (0.046, 0, -0.085), M['rpad'], hb, bevel=0.008)
    S['rglow'] = light('rd_glow', 'POINT', (0.12, 0, 0.08), 0, (0.3, 1.0, 0.55), hb, shadow=False, shadow_soft_size=0.05)
    # the four of them: standing (stop, door, reader) and seated (rear bench) versions of the same people
    M['her'] = mat('her', srgb('#4fb3c4'), 0.4)
    S['you'] = fig('you', M['her'], scarf=True, phone=True); card_hand(S['you']); slim(S['you'], 0.78); S['you']['sc'] = 0.9   # fits between the aisle poles
    S['you_s'] = fig('you_s', M['her'], scarf=True, phone=True, h=0.74); card_hand(S['you_s']); S['you_s']['sc'] = 0.62
    S['kids'] = [kid('kid%d' % i, c, 0.62, 0.86) for i, c in enumerate(KID_COL)]
    S['kids_s'] = [kid('kids%d' % i, c, 0.5, 0.62) for i, c in enumerate(KID_COL)]
    # the daughter's little backpack, so the three children read apart (and from behind)
    for P in (S['kids'][0], S['kids_s'][0]):
        hh = P['h']; box(P['root'].name + '_bag', (0.13, 0.26, 0.24 * hh / 0.6), (-0.24, 0, 0.55 * hh), mat('bag', srgb('#7a4fd0'), 0.5), P['body'], bevel=0.04)
    # the inspector with his handheld scanner (red window) that prints the slip
    S['insp'] = fig('insp', M['uni']); dress_inspector(S['insp']); slim(S['insp'], 0.8); S['insp']['sc'] = 0.9
    sc_ = empty('insp_scan', (0.5, -0.12, 0.98), S['insp']['body']); S['scan'] = sc_
    box('scan_b', (0.07, 0.14, 0.24), (0, 0, 0), M['dark'], sc_, bevel=0.015)
    box('scan_w', (0.072, 0.1, 0.06), (0.002, 0, 0.06), mat('scanred', (0.4, 0.02, 0.02), 0.3, emit=(1, 0.15, 0.1), es=6), sc_)
    S['scanlight'] = light('scan_l', 'POINT', (0.08, 0, 0.06), 0, (1, 0.2, 0.15), sc_, shadow=False, shadow_soft_size=0.05)
    # props: the slip (falls on her lap in the hook; printed and handed to her at the check; on the seat at night),
    # the complaint letter (night), the stamp (night, on the red tag)
    S['slip'] = slip('slip', 'slip', w=0.3, h=0.42); S['props'].append(S['slip'])
    S['letter'] = slip('letter', 'letter', w=0.31, h=0.4); S['props'].append(S['letter'])
    S['stamp'] = decal('stamp', 0.5, 0.139, 'stamp', None, (0, 0, -100), (0, 0, 0), 1.4)   # 1.4: 2.2 washed the red out to pink (preview 10 Dec)
    # the counter: one tag over each head, every state its own plane (a flip swaps them at the edge-on moment)
    S['tags'] = []
    for i in range(4):
        keys = ['tag_voksen'] if i == 0 else ['tag_gratis', 'tag_gratis_ok', 'tag_nobillet', 'tag_barn_ok']
        w = 0.52 if i == 0 else 0.5
        S['tags'].append({k: decal('tag%d_%s' % (i, k), w, w * 168 / 760, k, None, (0, 0, -100), (0, 0, 0), 1.3) for k in keys})
    # a soft red light for the red tag and the stamp
    S['redl'] = light('red_l', 'POINT', (0, 0, -100), 0, (1.0, 0.25, 0.18), shadow=False, shadow_soft_size=0.2)
    if kit.K.get('look', 0) >= 1:
        look.hero_light(STOP)
    # small story lights (reader glow, scanner, red tag, the card's old phone light) never show as discs in the glass
    for L in [S['rglow'], S['scanlight'], S['redl']] + [P['plight'] for P in FIGS if 'plight' in P]:
        try: L.visible_glossy = False
        except Exception: pass

# ---------- poses ----------
def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S['props']: o.location = (0, 0, -100)
    S['stamp'].location = (0, 0, -100)
    for T in S['tags']:
        for o in T.values(): o.location = (0, 0, -100)
    S['scanlight'].data.energy = 0; S['rglow'].data.energy = 0; S['redl'].data.energy = 0
    show(S['rscr'], 'reader.idle')
    for P in FIGS: pose_arm(P) if 'ph' in P else None

def bus_x(t):
    if T_CUT1 <= t < C['busStop']:          # it comes in from the left and stops with the front door at the stop
        u = rm(t, T_CUT1, C['busStop']); return -34.0 * (1 - u) ** 2.4
    if t >= C['go']: return 0.5 * 2.0 * (t - C['go']) ** 2
    return 0.0
def bus_door(t):
    if t < T_CUT1: return 0.0
    if t < T_CUT3: return eio(rm(t, C['doors1'], C['doors1'] + 0.55)) * (1 - eio(rm(t, 8.7, 9.2)))
    if t < T_CUT5: return eio(rm(t, C['ctrlIn'] - 0.9, C['ctrlIn'] - 0.35)) * (1 - eio(rm(t, C['doors2'], C['doors2'] + 0.5)))
    if t < T_CUT7: return 0.0
    return 1.0 - eio(rm(t, C['doors3'], C['doors3'] + 0.45))
def pose_the_bus(t):
    x = bus_x(t); d = bus_door(t)
    settle = 0.0
    if T_CUT1 <= t < C['busStop'] + 0.8: settle = -0.012 * math.exp(-max(0, t - C['busStop']) * 5) * math.sin(max(0, t - C['busStop']) * 12)
    pose_bus(S['bus'], x, x, pitch=settle, door=d)
    return x

SLIP_SC = 0.75                         # the slip at the seated figures' scale (a receipt, not a poster)
SLIP_REST = Vector((-5.70, -2.70, 1.32))   # world: across the outer side of her forearm, clear of the card hand
FORE_REST = Vector((-5.852, -2.527, 1.226))   # world: her forearm's box centre at rest
SLIP_ROT = (0.0, 0.0, math.radians(84))
def slip_on_arm():
    """where the slip lies: nearly flat across her forearm, under the hand that holds her card; it rides along when
    she lifts the arm (measured from the forearm's box centre, so it never passes through her arm or hand)"""
    o = bpy.data.objects['you_s_fore']; bpy.context.view_layer.update()
    c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
    return SLIP_REST + (c - FORE_REST)
def seat_loc(i, x_bus=0.0): return bl(SEAT_X + x_bus, SEAT_Y[i] + (0.02 if i == 0 else 0.0), SEAT_Z)
def head_top(P):
    h = P['h']; return P['root'].matrix_world @ Vector((0, 0, (1.08 * h + 0.2) + 0.27 * (0.82 if P['root'].name.startswith('kid') else 1.0)))

def seated(t, settle_t=None, stagger=0.12, arm=None):
    """the four on the rear bench; settle_t = when they land on the seat (a small drop and squash, staggered)"""
    for i, P in enumerate([S['you_s']] + S['kids_s']):
        loc = seat_loc(i); sq = 0.0; bob = 0.0
        if settle_t is not None:
            t0 = settle_t + stagger * i; u = rm(t, t0 - 0.35, t0)
            bob = 0.18 * (1 - eio(u)) if u < 1 else 0.0
            sq = 0.05 * math.sin(math.pi * rm(t, t0, t0 + 0.25))
        b_, tl = idle(t, i * 1.3)
        pp(P, loc, FACE_FRONT + (0.06 if i else 0.0) * math.sin(i * 2.0), bob + b_ * 0.5, tl * 0.4, sq=sq)
    if arm: pose_arm(S['you_s'], **arm)
    else: pose_arm(S['you_s'])
    bpy.context.view_layer.update()        # head_top() and the slip read matrix_world

def tags_face(loc_cam):
    """every visible tag turns to the camera (a card held up to the viewer)"""
    bpy.context.view_layer.update()
    for T in S['tags']:
        for o in T.values():
            if o.location.z > -50:
                d = Vector(loc_cam) - o.location; d.z *= 0.35
                o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
def tag_set(i, P, state, t, pop=None, flip=None, prev=None, glow=1.0, lift=0.13):
    """show tag `state` over figure P; pop = (t0) scale-in with overshoot; flip = (t0, prev): edge-on turn from prev"""
    T = S['tags'][i]; base = head_top(P) + Vector((0, 0, lift + (0.09 if i % 2 else 0.0) + 0.012 * math.sin(t * 1.6 + i)))   # staggered: wide tags never touch
    key = state; sx = 1.0
    if flip is not None:
        t0, prev = flip; u = rm(t, t0 - 0.12, t0 + 0.12)
        if u < 0.5: key = prev; sx = max(1e-3, math.cos(math.pi * u))
        else: sx = max(1e-3, -math.cos(math.pi * u))
        if 0 < u < 1: base.z += 0.04 * math.sin(math.pi * u)
    s = 1.0
    if pop is not None:
        u = rm(t, pop, pop + 0.3)
        if u <= 0: return
        s = eb(u)
    o = T[key]; o.location = base; o.scale = (s * sx, s, s)
    return o

def walker(P, path, t, t0, speed=1.35, face0=None):
    loc, face, bob, tilt, moving = walk([tuple(p) for p in path], t, t0, speed, face0)
    pp(P, loc, face, bob, tilt)
    return loc

# ...... the stop (stop1: they wait, the bus comes, they get on; stop2: the inspector gets on; stop3: the fix)
WAIT = [Vector((DOOR_X + 0.15, -3.85, PAVE_Z)), Vector((DOOR_X - 0.65, -4.05, PAVE_Z)), Vector((DOOR_X - 1.25, -3.8, PAVE_Z)), Vector((DOOR_X - 1.85, -4.1, PAVE_Z))]
QUEUE3 = [KERB_STAND + Vector((-0.65 - 0.5 * k, -0.12, 0.0)) for k in range(3)]   # the children are 0.43 m wide   # stop3: in line behind her
QUEUE = [None, Vector((DOOR_X - 0.5, -3.62, PAVE_Z)), Vector((DOOR_X - 1.05, -3.78, PAVE_Z)), Vector((DOOR_X - 1.6, -3.66, PAVE_Z))]
def board_one(P, t, t_on, wait, inside_path, x_bus=0.0, t_queue=None, queue=None):
    """wait (turning to the bus), shuffle up to the queue, walk to the door, two steps in, then the inside path"""
    start_ = queue if (queue is not None and t_queue is not None) else wait
    t_walk = t_on - max(0.55, (Vector(start_) - KERB_STAND).length / 1.2 + 0.05)   # reach the kerb before stepping in (no pop)
    if t < t_walk:
        if queue is not None and t_queue is not None and t >= t_queue:
            loc, face, bob, tilt, mv = walk([tuple(wait), tuple(queue)], t, t_queue, 1.1, FACE_ROAD)
            pp(P, loc, face if mv else FACE_ROAD, bob, tilt); return
        b_, tl = idle(t, P['h'] * 7); pp(P, wait, FACE_ROAD, b_, tl); return
    if t < t_on:
        start = queue if (queue is not None and t_queue is not None) else wait
        loc, face, bob, tilt, mv = walk([tuple(start), tuple(KERB_STAND)], t, t_walk, 1.2, FACE_ROAD)
        pp(P, loc, face if mv else lerp(face, FACE_ROAD, eio(rm(t, t_on - 0.2, t_on))), bob, tilt); return
    if t < t_on + 0.84:
        loc, bob, sq, u = board(t, t_on, KERB_STAND, IN_STEP + Vector((x_bus, 0, 0)), 0.12, FLOOR - PAVE_Z)
        pp(P, loc, FACE_ROAD, bob, 0.0, sq=sq); return
    loc = walker(P, [IN_STEP] + inside_path, t, t_on + 0.84, 1.25, FACE_ROAD)
    if x_bus: P['root'].location.x += x_bus
# inside: she stops at the reader (just behind the door, screen towards the door); the children go down the aisle
YOU_RD = bl(READER[0] + 0.68, READER[1] + 0.37, FLOOR)   # beside the screen's line of sight (the camera ends on the screen), clear of the door leaf
IN_PATH_YOU = [YOU_RD]
IN_PATH_KID = [bl(DOOR_X - 0.35, -0.3, FLOOR), bl(2.3, 0.05, FLOOR), bl(1.5, 0.0, FLOOR), bl(-1.0, 0.0, FLOOR)]   # round the reader, down the middle of the aisle
KIDS_ON1 = [C['oneAdult'] + 0.35 + 0.45 * k for k in range(3)]          # they queue at the door until she has checked in
def you_at_reader(P, t, t_in, t_tap, face_from=FACE_ROAD, x_bus=0.0, look_driver=None, hold=0.8, back=0.5):
    """after the steps: she moves to the reader, turns to it (or first to the driver), taps on t_tap"""
    p = IN_STEP.lerp(YOU_RD, eio(rm(t, t_in, t_in + 0.5))) + Vector((x_bus, 0, 0))
    f = smooth_angle(face_from, FACE_REAR, eio(rm(t, t_in, t_in + 0.5)))
    if look_driver is not None:
        t0, t1 = look_driver
        fd = math.radians(75)
        f = smooth_angle(FACE_ROAD, fd, eio(rm(t, t_in, t_in + 0.45)))
        f = smooth_angle(f, FACE_REAR, eio(rm(t, t1 - 0.25, t1 + 0.2)))
    b_, tl = idle(t, 0.4); pp(P, p, f, b_, tl)
    tap = eio(rm(t, t_tap - 0.45, t_tap)) * (1 - eio(rm(t, t_tap + hold, t_tap + hold + back)))
    pose_arm(P, reach=0.85 * tap, lift=0.2 * tap)      # 0.85: the card stops on the pad, the fingers stay out of the reader
def stop_scene(t, sid):
    env('day')
    x = pose_the_bus(t)
    you, kids = S['you'], S['kids']
    if sid == 'stop1':
        t_on = C['hopOn']
        if t < t_on + 0.84: board_one(you, t, t_on, WAIT[0], IN_PATH_YOU)
        else: you_at_reader(you, t, t_on + 0.84, C['cardTap'])
        for k, P in enumerate(kids): board_one(P, t, KIDS_ON1[k], WAIT[k + 1], IN_PATH_KID, t_queue=t_on + 0.2 + 0.15 * k, queue=QUEUE[k + 1])
        # they turn to the bus as it comes in (anticipation), each a little later
        for k, P in enumerate([you] + kids):
            if t < (t_on - 0.55 if k == 0 else t_on + 0.2 + 0.15 * (k - 1)):
                look_ = lerp(math.radians(150), FACE_ROAD, eio(rm(t, C['busIn'] + 0.4 + 0.15 * k, C['busIn'] + 1.2 + 0.15 * k)))
                b_, tl = idle(t, k); pp(P, WAIT[k], look_, b_, tl)
        return
    if sid == 'stop2':
        # the four sit at the back (seen through the rear windows); the inspector walks up and steps in
        seated(t)
        insp = S['insp']; on = C['ctrlIn']
        if t < on:
            walker(insp, [Vector((DOOR_X + 4.5, -4.6, PAVE_Z)), Vector((DOOR_X + 1.2, -4.0, PAVE_Z)), KERB_STAND], t, on - 3.3, 1.35, FACE_REAR)
        elif t < on + 0.84:
            loc, bob, sq, u = board(t, on, KERB_STAND, IN_STEP, 0.12, FLOOR - PAVE_Z); pp(insp, loc, FACE_ROAD, bob, 0.0, sq=sq)
        else:
            walker(insp, [IN_STEP, bl(DOOR_X - 0.3, -0.2, FLOOR), bl(1.5, 0.0, FLOOR), bl(-2.0, 0.0, FLOOR)], t, on + 0.84, 1.3, FACE_ROAD)   # away from the folding door leaf
        return
    # stop3, the fix: she steps in, asks the driver ("Bed chaufføren ..."), checks in "1 voksen + 1 barn"; the
    # children hop on after her; the doors close and the bus pulls away with all four on board
    a = SH['stop3'][0]; on_you = a + 0.3
    if t < on_you + 0.84: board_one(you, t, on_you, KERB_STAND, IN_PATH_YOU)
    elif t < C['okScreen'] + 0.75:      # turns back from the driver first, then taps (her arm never swings through his cab)
        you_at_reader(you, t, on_you + 0.84, C['okScreen'], x_bus=x, look_driver=(C['ask'], C['okScreen'] - 0.6), hold=0.35, back=0.35)
    else:      # checked in: she steps aside before the children step in (they never walk through her)
        t0_ = C['okScreen'] + 0.75; u_ = eio(rm(t, t0_, t0_ + 0.4))
        # steps aside to the free floor over the front wheel arch (clear of the driver's partition), then turns to the
        # door to watch the children come in: they pass between her and the reader
        # (the one free spot: between the wheel-arch seat at x <= 1.77 and the box at x 2.35; she shuffles aside and
        # turns left, so her card hand passes over the box and never into the partition, the seat or a child)
        loc, face, bob, tilt, mv = walk([tuple(YOU_RD), tuple(bl(2.66, 0.0, FLOOR)), tuple(bl(2.08, 0.0, FLOOR)), tuple(bl(2.02, 0.45, FLOOR))], t, t0_, 1.5, FACE_REAR)
        face = lerp(FACE_REAR, 1.35, eio(rm(t, t0_ + 0.3, t0_ + 0.8)))     # sidesteps away from the reader first, then turns to the window: her card hand (left front) stays clear of the panel at x 2.36 and of the children's heads
        b_, tl = idle(t, 0.4)
        pp(you, loc + Vector((x, 0, 0)), face, lerp(b_, bob, u_), lerp(tl, tilt, u_))
        u2_ = eio(rm(t, t0_, t0_ + 0.25)); pose_arm(you, reach=-0.25 * u2_, lift=0.35 * u2_)     # the card comes up to her chest while she moves in the crowded front (above the box and the children's heads)
    for k, P in enumerate(kids):    # a real queue behind her (0.5 m apart, 0.7 s apart: nobody walks into the one in front);
        # the first one in goes furthest down the aisle (in front of the pole at x -1.2), so nobody walks through another
        board_one(P, t, C['hopOn2'] - 0.15 + 0.7 * k, QUEUE3[k], [bl(DOOR_X - 0.35, -0.3, FLOOR), bl(2.25, -0.08, FLOOR), bl(1.5, -0.04, FLOOR), bl(-0.15 + 0.5 * k, -0.02, FLOOR)], x_bus=x)   # between the reader and her, then between the aisle poles
    if t >= C['okScreen']: show(S['rscr'], 'reader.plus'); S['rglow'].data.energy = 1.5 * (1 - rm(t, C['okScreen'] + 0.6, C['okScreen'] + 1.6)) + 0.3

# ...... inside: the reader, the bench (hook, think, check)
def reader_scene(t):
    env('inside'); pose_the_bus(t)
    you, kids = S['you'], S['kids']
    t_on = C['hopOn']
    if t < t_on + 0.84: board_one(you, t, t_on, WAIT[0], IN_PATH_YOU)
    elif t < KIDS_ON1[0] + 0.3: you_at_reader(you, t, t_on + 0.84, C['cardTap'])
    else:      # done: she goes on down the aisle as the first child steps in
        t0_ = KIDS_ON1[0] + 0.3; u_ = eio(rm(t, t0_, t0_ + 0.4))     # blend out of her reader stance: no snap
        loc, face, bob, tilt, mv = walk([tuple(YOU_RD), tuple(bl(2.35, 0.08, FLOOR)), tuple(bl(1.5, 0.0, FLOOR)), tuple(bl(-1.0, 0.0, FLOOR))], t, t0_, 1.25, FACE_REAR)
        b_, tl = idle(t, 0.4)
        pp(you, loc, smooth_angle(FACE_REAR, face, u_), lerp(b_, bob, u_), lerp(tl, tilt, u_)); pose_arm(you)
    for k, P in enumerate(kids): board_one(P, t, KIDS_ON1[k], WAIT[k + 1], IN_PATH_KID, t_queue=t_on + 0.2 + 0.15 * k, queue=QUEUE[k + 1])
    if t >= C['oneAdult']:
        show(S['rscr'], 'reader.one'); S['rglow'].data.energy = 1.4 * (1 - rm(t, C['oneAdult'] + 0.5, C['oneAdult'] + 1.5)) + 0.25

def bench_scene(t, sid):
    env('inside'); pose_the_bus(t)
    you, kids = S['you_s'], S['kids_s']; ppl = [you] + kids
    if sid == 'bench1':
        # the hook (after the check): the slip falls onto her lap; the counter over the four, the third tag red
        seated(t)
        bpy.context.view_layer.update()
        lap = slip_on_arm()                 # across her forearm, under her card hand (never through them)
        loc, rot, _ = drop(t, -0.2, lap + Vector((0.2, -0.1, 0.9)), lap, (0.6, -0.4, 1.0), SLIP_ROT, 0.24)
        S['slip'].location = loc; S['slip'].rotation_euler = rot; S['slip'].scale = (SLIP_SC,) * 3
        tag_set(0, you, 'tag_voksen', t); tag_set(1, kids[0], 'tag_gratis_ok', t); tag_set(2, kids[1], 'tag_gratis_ok', t)
        o = tag_set(3, kids[2], 'tag_nobillet', t)
        k = pulse_(t, C['barn'] - 0.1, 0.45)
        if o: o.scale = tuple(v * (1 + 0.18 * k) for v in o.scale); S['redl'].location = o.location + Vector((0.3, 0, 0)); S['redl'].data.energy = 3 + 8 * k
        return
    if sid == 'bench2':
        # a few seconds later: they land on the seats; her tag "1 voksen", then "gratis" on each child ("tænker du")
        seated(t, settle_t=SH['bench2'][0] + 0.15)
        tag_set(0, you, 'tag_voksen', t, pop=C['sitDown'] + 0.45)
        for k in range(3): tag_set(k + 1, kids[k], 'tag_gratis', t, pop=C['gratis1'] + 0.16 * k)
        return
    # bench3, the check: the inspector stands at them; the counter turns; the slip is printed and handed to her;
    # she lifts her card to pay now, he shakes his head
    insp = S['insp']
    arr = SH['bench3'][0]
    # he waits just behind the high count camera (out of its view, so the four tags stay clear), then steps in
    # to stand in front of her bench while the camera hands over to the two-shot (print - 0.75 .. print + 0.45)
    p_wait = bl(-3.95, 0.0, FLOOR); p_in = bl(-5.52, 0.0, FLOOR)
    T_IN = C['print'] - 1.8             # he steps in briskly (1.4 m/s) and the camera follows him in as soon as he is past it, so he only brushes the bottom of the count view (preview 10 Dec)
    if t < T_IN:
        ix = walk([tuple(bl(-3.9, 0.0, FLOOR)), tuple(p_wait)], t, arr - 0.4, 1.1, FACE_REAR)
    else:
        ix = walk([tuple(p_wait), tuple(p_in)], t, T_IN, 1.4, FACE_REAR)
    shake = 0.22 * math.sin((t - C['no']) * 15) * (1 - rm(t, C['no'], C['no'] + 0.6)) if C['no'] <= t < C['no'] + 0.6 else 0.0
    her = bl(SEAT_X, SEAT_Y[0], FLOOR); d_ = her - Vector(ix[0])
    face_i = smooth_angle(ix[1], math.atan2(d_.y, d_.x), eio(rm(t, arr + 0.6, arr + 1.0)) if t < T_IN else eio(rm(t, C['print'] - 0.5, C['print'] - 0.1)))
    pp(insp, ix[0], face_i + shake, ix[2], ix[3])
    cu = rm(t, C['cardUp'] - 0.25, C['cardUp'] + 0.3) * (1 - rm(t, C['no'] + 0.5, C['no'] + 1.0))
    seated(t, arm=dict(reach=0.9 * eio(cu), lift=0.35 * eio(cu)))
    # the scanner up as he reads them; it prints at "billet", the slip goes to her on "Afgiften får du"
    sk = eio5(rm(t, C['cAdult'] - 0.5, C['cAdult'])) * (1 - eio5(rm(t, C['slipToYou'] + 0.2, C['slipToYou'] + 0.6)))
    S['scan'].location = tuple(Vector((0.26, -0.2, 0.9)).lerp(Vector((0.36, -0.28, 1.0)), sk))
    S['scanlight'].data.energy = 2.0 * max(pulse_(t, C['cAdult'] - 0.05, 0.3), pulse_(t, C['cKid1'] - 0.05, 0.3), pulse_(t, C['cKid2'] - 0.05, 0.3), pulse_(t, C['cKid3'] - 0.05, 0.45), pulse_(t, C['print'], 0.5))
    bpy.context.view_layer.update()
    sw = S['scan'].matrix_world
    pr = rm(t, C['print'], C['print'] + 0.7); gv = rm(t, C['slipToYou'] - 0.35, C['slipToYou'] + 0.15)
    if pr > 0:
        p0 = sw @ Vector((0.0, 0.0, 0.04 + 0.06 * eo(pr)))      # out of the scanner's top, below his cap
        lap = slip_on_arm()
        # through the gap between the children's faces and his cap, never through a head
        # sideways first, then down: it comes over her card hand and lands beyond it (never sweeps through the hand)
        p = p0.lerp(lap, eio(min(1.0, gv * 1.35))); p.z = lerp(p0.z, lap.z, eio(gv)) + 0.22 * math.sin(math.pi * gv); p.x += 0.06 * math.sin(math.pi * gv)
        S['slip'].location = p
        q0 = (sw.to_3x3() @ Vector((1, 0, 0))).to_track_quat('Z', 'Y').to_euler()
        S['slip'].rotation_euler = tuple(lerp(q0[k], SLIP_ROT[k], eio(gv)) for k in range(3))
        sc = lerp(0.45, SLIP_SC, eo(pr)); S['slip'].scale = (sc, sc, sc)
    # the counter: her tag pulses on "voksen", the first two turn green on "to børn", the third turns red on "Ikke tre"
    o = tag_set(0, you, 'tag_voksen', t)
    k = pulse_(t, C['cAdult'] - 0.05, 0.4)
    if o: o.scale = tuple(v * (1 + 0.15 * k) for v in o.scale)
    tag_set(1, kids[0], 'tag_gratis_ok', t, flip=(C['cKid1'], 'tag_gratis'))
    tag_set(2, kids[1], 'tag_gratis_ok', t, flip=(C['cKid2'], 'tag_gratis'))
    o = tag_set(3, kids[2], 'tag_nobillet', t, flip=(C['cKid3'], 'tag_gratis'))
    if o and t >= C['cKid3']:
        k = pulse_(t, C['cKid3'], 0.5); o.location.x += 0.03 * math.sin((t - C['cKid3']) * 40) * (1 - rm(t, C['cKid3'], C['cKid3'] + 0.5))
        S['redl'].location = o.location + Vector((0.3, -0.1, 0)); S['redl'].data.energy = 3 + 10 * k

def night_scene(t):
    """that evening: the empty bench, the four tags still over the seats, the slip on her seat; the complaint letter
    joins it on "klager"; FASTHOLDT lands on the red tag on "taber" """
    env('night'); pose_the_bus(t)
    ghosts = []
    for i in range(4):
        loc = seat_loc(i); h = 0.74 if i == 0 else 0.5
        ghosts.append(loc + Vector((0, 0, 0.62 * ((1.08 * h + 0.2) + 0.27 * (1 if i == 0 else 0.82)))))
    for i, (k_, g) in enumerate(zip(['tag_voksen', 'tag_gratis_ok', 'tag_gratis_ok', 'tag_nobillet'], ghosts)):
        o = S['tags'][i][k_]; o.location = g + Vector((0, 0, 0.13 + (0.09 if i % 2 else 0.0) + 0.012 * math.sin(t * 1.6 + i))); o.scale = (1, 1, 1)
    red = S['tags'][3]['tag_nobillet']
    S['redl'].location = red.location + Vector((0.35, -0.15, 0)); S['redl'].data.energy = 4 + 12 * pulse_(t, C['stamp'], 0.5)
    seat0 = seat_loc(0)
    S['slip'].location = seat0 + Vector((0.12, 0.05, 0.012)); S['slip'].rotation_euler = (0, 0, math.radians(80)); S['slip'].scale = (SLIP_SC,) * 3
    lk = eo(rm(t, C['letter'] - 0.35, C['letter'] + 0.1))
    S['letter'].location = seat_loc(1) + Vector((0.1, 0.0, 0.014 + 0.6 * (1 - lk))); S['letter'].rotation_euler = (0, 0, math.radians(95) + 0.4 * (1 - lk))
    st = rm(t, C['stamp'] - 0.12, C['stamp'])
    if st > 0:
        s = lerp(1.7, 1.0, eo(st)); S['stamp'].location = red.location + Vector((0.05, -0.03, -0.105)) + Vector((0.35, 0, 0.18)) * (1 - st)   # lands just under the tag, overlapping its lower edge: both read (preview 10 Dec)
        S['stamp'].scale = (s, s, s)
        S['stamp']['tilt'] = math.radians(-12)

# ---------- camera ----------
F = cam.F
def W(x, y, z): return (x, BY + y, z)                   # bus-local -> world tuple (bus at x = 0)
EYE_BENCH = W(SEAT_X, 0.0, 1.55)
F_HOOK = F(W(-4.45, 0.0, 2.2), W(SEAT_X, -0.04, 1.5), 14, 2.8, W(SEAT_X + 0.15, -0.2, 1.5), 0.2)
F_HOOK_WIN = F(W(-4.45, 0.0, 2.2), W(-5.0, -4.0, 1.6), 14, 2.8, W(-5.0, -4.0, 1.6), 0.2)
F_STOP_W = F((DOOR_X + 6.4, -10.8, 2.2), (DOOR_X - 1.2, -3.6, 1.15), 30, 3.2, (DOOR_X - 0.8, -4.0, 1.0), 0.25)
F_STOP_DOOR = F((DOOR_X + 2.7, -6.6, 1.6), (DOOR_X - 0.2, -3.0, 1.15), 32, 2.6, (DOOR_X, -3.2, 1.1), 0.25)
RD_C = W(READER[0], READER[1], FLOOR + 0.98)
RD_SCR = W(READER[0] + 0.0455, READER[1], FLOOR + 1.06)          # the reader screen's centre
F_RD_A = F(W(2.75, READER[1] + 0.12, 2.15), RD_SCR, 28, 2.8, RD_SCR, 0.15)   # above her as she steps in, looking down at the reader
F_RD_B = F(W(2.52, READER[1] + 0.10, FLOOR + 1.14), RD_SCR, 32, 4.0, RD_SCR, 0.1)   # a small natural angle on the screen (~12 deg to the side, ~10 deg above; Mads 10 Dec: slight tilt fine, never tilted down/away), "1 voksen" sharp, her card on the pad below it
F_BENCH_W = F(W(-4.3, 0.0, 2.25), W(SEAT_X, -0.04, 1.45), 14, 2.8, W(SEAT_X + 0.15, 0.0, 1.45), 0.2)
F_BENCH_N = F(W(-4.5, 0.0, 2.2), W(SEAT_X, -0.04, 1.5), 14, 2.8, W(SEAT_X + 0.15, 0.0, 1.5), 0.2)
F_CTRL_A = F((DOOR_X + 3.4, -8.2, 1.7), (DOOR_X + 3.2, -4.4, 1.25), 30, 3.0, (DOOR_X + 3.0, -4.4, 1.2), 0.25)
F_CTRL_B = F((DOOR_X + 3.4, -8.2, 1.7), (DOOR_X - 0.3, -3.2, 1.35), 30, 3.0, (DOOR_X, -3.3, 1.3), 0.25)
F_COUNT = F(W(-4.5, 0.0, 2.6), W(SEAT_X, -0.05, 1.4), 14, 3.2, W(SEAT_X + 0.15, 0.0, 1.5), 0.2)     # high, between the hand rails: over his cap
F_TWO = F(W(-4.85, -0.12, 1.95), W(-6.0, -0.66, 1.35), 22, 2.6, W(SEAT_X, -0.7, 1.4), 0.2)             # behind him, past his right shoulder (frame right) to her: her face, her card, his slip (same direction as the count: no swing)
F_NIGHT_A = F(W(-4.7, 0.0, 2.62), W(SEAT_X, 0.0, 1.3), 16, 2.4, W(SEAT_X + 0.15, 0.2, 1.3), 0.1)
F_NIGHT_B = F(W(-5.0, 0.05, 2.45), W(SEAT_X, 0.55, 1.5), 22, 2.2, W(SEAT_X + 0.1, 0.76, 1.6), 0.1)
F_FIX_A = F((DOOR_X + 1.3, -5.3, 1.7), (2.35, BY - 0.35, 1.45), 26, 2.6, (2.6, BY - 0.4, 1.4), 0.2)
F_FIX_B = F((DOOR_X + 5.0, -10.5, 2.4), (DOOR_X + 0.5, -3.0, 1.4), 28, 3.2, (DOOR_X, -3.2, 1.3), 0.25)

CAMS = [
    cam.seg('bench', 0.0, T_CUT1, cam.whip(F_HOOK, F_HOOK_WIN, at=T_WHIP, dur=0.26), name='hook', subject=EYE_BENCH),
    cam.seg('stop', T_CUT1, T_CUT2, cam.handover(F_STOP_W, F_STOP_DOOR, t0=C['busStop'] - 0.35 - T_CUT1 - 0.4, t1=C['hopOn'] + 0.4 - T_CUT1 - 0.4), enter=cam.blur_out(dur=0.4), name='stop1'),
    cam.seg('reader', T_CUT2, T_CUT3, cam.push(F_RD_A, F_RD_B, t0=0.35, t1=C['oneAdult'] - T_CUT2), name='reader', subject=RD_C),
    cam.seg('bench', T_CUT3, T_CUT4, cam.push(F_BENCH_W, F_BENCH_N), name='bench2', subject=EYE_BENCH),
    cam.seg('stop', T_CUT4, T_CUT5, cam.pan(F_CTRL_A, F_CTRL_B, t0=0.3, t1=C['ctrlIn'] - T_CUT4), name='stop2'),
    cam.seg('bench', T_CUT5, T_CUT6, cam.handover(F_COUNT, F_TWO, t0=C['print'] - 1.3 - T_CUT5, t1=C['print'] + 0.45 - T_CUT5), name='bench3', subject=EYE_BENCH),
    cam.seg('night', T_CUT6, T_CUT7, cam.push(F_NIGHT_A, F_NIGHT_B, t0=0.2, t1=C['stamp'] - 0.15 - T_CUT6), name='night'),
    cam.seg('stop', T_CUT7, DUR, cam.handover(F_FIX_A, F_FIX_B, t0=C['hopOn2'] - T_CUT7, t1=C['go'] + 0.4 - T_CUT7), name='stop3'),
]

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]
    park()
    pl = place_of(sid)
    if pl == 'bench': bench_scene(t, sid)
    elif pl == 'stop': stop_scene(t, sid)
    elif pl == 'reader': reader_scene(t)
    else: night_scene(t)
    loc, tgt, lens, fs, foc, shk = cam.at(CAMS, t)
    if os.environ.get('R22_CAM'):      # layout tests only: R22_CAM="x,y,z,tx,ty,tz,lens"
        v = [float(x) for x in os.environ['R22_CAM'].split(',')]; loc, tgt, lens, fs, foc, shk = tuple(v[:3]), tuple(v[3:6]), v[6], 16.0, tuple(v[3:6]), 0.0
    tags_face(loc)
    if S['stamp'].location.z > -50:
        S['stamp'].rotation_euler = S['tags'][3]['tag_nobillet'].rotation_euler.copy(); S['stamp'].rotation_euler.rotate_axis('Z', S['stamp'].get('tilt', 0.0))
    jolt = slam(t, [0.0, C['cKid3'], C['stamp']], 0.025)
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)

if 'camcheck' in kit.argv:
    print(cam.check(CAMS))
else:
    run_long(build, pose, RENDERS, HERE)
