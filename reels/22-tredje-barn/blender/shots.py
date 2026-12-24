# reels/22-tredje-barn/blender/shots.py: Reel 22 "Det tredje barn" (Movia bus 14, 500 kr. child rate to the adult,
# decision 25-0152) as Blender plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl
# figures replaced by real people from pipeline3d/humans (humans.blend; PC: C:\\Users\\madso\\afk-assets\\humans\\), our GLB bus
# with its real cabin, our GLB stop, Megascans pavement on the PC).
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
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props'))
from lkit import *
import lkit, hand, cam
import human                                            # real people (Mads picked option A, 10 Dec 2026): pipeline3d/humans/HUMANS.md
import props                                            # real machines (Mads yes 10 Dec 2026): pipeline3d/props/PROPS.md
import limits                                           # joint ranges (PR 27, Mads 11 Dec 2026): pipeline3d/humans/HUMANS.md
import face                                             # living eyes (PR 42): blinks + darts in pose()/sit(); eyes_pass() aims them
human.CUFFS = True                                      # skin inside the cuffs (main 3633968, PR 75; 22 Dec 2026): no black gap between sleeve and wrist on a raised hand
# Steady fingers (22 Dec 2026, as Reel 21's R21_STEADY): living fingers re-fit every grip on every sub-frame, which is slow
# (Reel 21: 25 s -> 7 s per sub-frame) and can flip a finger between two fits (the hand twitch Mads saw in Reel 20).
# R22_STEADY=1 (default) = hand-set fingers, each grip fitted once and cached; eyes, blinks and the standing sway stay
# alive (they don't use human.ALIVE). R22_STEADY=0 = the old living fingers. AFK_ALIVE still overrides (cloud tests).
STEADY = os.environ.get('R22_STEADY', '1') == '1'
if STEADY: human.ALIVE = 0.0
if os.environ.get('AFK_ALIVE'): human.ALIVE = float(os.environ['AFK_ALIVE'])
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
_LS = {l['key']: l['start'] for l in _T['lines']}   # cuts follow the voice (17 Dec 2026 splice moved the lines): 2-8 frames before each line
_fc = lambda x: round(round(x * 30) / 30 - 0.005, 3)   # a cut lands 5 ms before a frame, so the frame span (segments.json) and the camera agree on every frame
T_CUT1 = _fc(T_WHIP + 0.13)          # cut on the smear (snapped like the others: 22 Dec the unsnapped cut fell 4 ms after a frame start)
T_CUT2 = _fc(_LS['tap1'] - 0.08)    # stop -> reader (she steps in)
T_CUT3 = _fc(_LS['think'] - 0.081)  # reader -> bench (a few seconds later, they sit down)
T_CUT4 = _fc(_LS['ctrl'] - 0.25)    # bench -> stop (the inspector at the door; a beat of quiet first)
T_CUT5 = _fc(_LS['rule1'] - 0.081)  # stop -> bench (he is with them)
T_CUT6 = _fc(_LS['klage'] - 0.10)   # bench -> night (later: the complaint)
T_CUT7 = _fc(_LS['tip1'] - 0.103)   # night -> stop (the fix: another day)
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
SEAT_Y = [-0.82, -0.25, 0.27, 0.78]                     # 0 = her (aisle/door side), 1-3 = the children (3 = the third)
RD_POLE, RD_Z = 0.07, 1.25                              # the reader's pole stands 7 cm behind READER; housing centre 1.25 m over the floor (real ones 1.2-1.4 m)
READER = (2.30, -0.62)                                  # the reader on its pole at the bus model's own reader mount (2.23, -0.62), just behind the front door, screen to the front; she stands in front of it on the aisle side (the open door leaf takes the door side)
DOOR_X = 2.85                                           # front door centre (bus-local x, kerb side)
KERB_STAND = Vector((DOOR_X, -3.58, 0.15))               # where you stand to step in
IN_STEP = bl(DOOR_X, -0.62, FLOOR)                      # first spot inside
PAVE_Z = 0.15
FACE_ROAD = math.radians(90); FACE_REAR = math.radians(180); FACE_FRONT = 0.0
ENV['night'] = dict(bg=(0.016, 0.04, 0.13), bs=1.6, sun=0.0, exp=0.15)   # bs >= 1.5: look.py picks the night city

FIGS = []; lkit.FIGURES = FIGS        # shared runner (main 9364425): `steady` counts finger jumps of these figures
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

# ---------- figures: real people (pipeline3d/humans) ----------
# the mother (teal sweater, her colour from the first cut), her daughter (10, coral), two friends (5, yellow tee; 7, blue
# polo, the third child), the Movia-style inspector (black jacket, ID card, body camera, scanner; no cap, no logo) and
# the driver. One figure each: the same person stands, walks, steps in and sits (no separate seated copies).
# seat order left to right in the bench shots: her, the daughter (10), the 5-year-old, the 7-year-old = the third child
# (the window seat: a 5-year-old there hides behind the seat in front; the 7-year-old's head clears it)
KID_CAST = [('kid0', 'kid_10', {'sweater': '#f08b6e', 'pants': '#3a3f52'}), ('kid1', 'kid_5', {'t-shirt': '#eec25a', 'pants': '#3a3f52'}),
            ('kid2', 'kid_7', {'polo': '#6f8fc4', 'pants': '#4a4636'})]
def hum(name, char, tints=None):
    P = human.build(name, char, 'real', tints or {}); human.tune_poles(P); FIGS.append(P); return P
def walk_d(path, t, t0, speed):
    """the distance walked along lkit.walk's rounded path at t (same speed profile), for the mocap phase"""
    pts = lkit._rounded(tuple(tuple(p) for p in path))
    total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    acc = 0.5; T = total / speed; tt = clamp(t - t0, 0, T); ta = acc / speed * 2
    if T > 2 * ta:
        vc = total / (T - ta)
        if tt < ta: return 0.5 * (vc / ta) * tt * tt
        if tt > T - ta: return total - 0.5 * (vc / ta) * (T - tt) ** 2
        return vc * (tt - ta / 2)
    return total * eio(tt / T) if T > 0 else 0.0
def bus_ground(x_bus=0.0):
    """floor height under a foot: the bus floor inside the bus (its side at y -3.0), else the kerb / pavement (the
    0.47 m road gap at the door is stepped over: counted as kerb)"""
    return lambda x, y: FLOOR if (y > -3.02 and -6.7 + x_bus < x < 3.7 + x_bus) else PAVE_Z
def hstand(P, loc, face, t, ground=None, arms='swing', bend=0.0, dist=0.0, idle=1.0):
    """stand still: the gait phase stays put (dist; pass the distance walked so far after a walk), or the feet
    re-plant with the clock every step cycle (a head pop motioncheck caught)"""
    l_ = Vector(loc)
    if ground is not None: l_.z = PAVE_Z
    human.pose(P, l_, face, t, walk_k=0.0, ground=ground, arms=arms, bend=bend, dist=dist, idle=idle)
def hwalk(P, path, t, t0, speed=1.25, face0=None, ground=None, arms='swing', dx=0.0, face=None, bend=0.0, d0=0.0):
    """walk P along path (lkit.walk timing) with the mocap gait locked to the distance walked; ground: bus_ground()"""
    loc, f_, bob, tilt, mv = walk([tuple(p) for p in path], t, t0, speed, face0)
    d = d0 + walk_d(path, t, t0, speed)
    v = (walk_d(path, t + 0.04, t0, speed) - walk_d(path, t - 0.04, t0, speed)) / 0.08
    k = clamp(v / 0.75, 0.0, 1.0)
    l_ = Vector(loc) + Vector((dx, 0, 0))
    if ground is not None: l_.z = PAVE_Z
    human.pose(P, l_, f_ if face is None else face, t, walk_k=k, speed=speed, dist=d, ground=ground, arms=arms, bend=bend)
    return l_, f_, k
def head_top(P):
    """world point just above the crown (from the head bone; call after the pose and a view-layer update)"""
    arm = P['arm']; pb = arm.pose.bones['head']; d = (pb.tail - pb.head)
    return arm.matrix_world @ (pb.tail + d.normalized() * (0.06 * d.length / 0.2 + 0.02))

# ---------- build ----------
def sets_for(rid): return {'street', 'bus'}

ROW_SHIFT = 0.25
GLASS_TINT = (0.55, 0.6, 0.6)
def glass_tint():
    """the kit's bus glass transmits through a near-black base colour (Principled tints transmission by it), so from
    inside the rear window was a mirror of the lit cabin (the inspector behind the camera showed in it) instead of the
    street behind. Real bus glass is lightly tinted: let ~55-60 % through, so the window reads as a window"""
    m = bpy.data.materials.get('bus_glass')
    if m is None or not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = (*GLASS_TINT, 1)
    LOG['glass_tint'] = GLASS_TINT
def seat_room():
    """real people need legroom: in our GLB bus the seat pair in front of each side of the rear bench has its back only
    8 cm from the bench's cushion, so a seated adult's thighs (and a child's) went through it. Move that row (every
    piece of the cabin mesh inside its box: backs, cushions, pedestals) 25 cm forward; the raised row ahead keeps
    ~6 cm. Only this Reel's copy of the bus changes."""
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
    seat_room()
    glass_tint()
    # the card reader: the shared bus reader on its yellow grab pole (pipeline3d/props, approved by Mads 10 Dec 2026),
    # facing the door, riding with the bus. Its own screen is swapped for this Reel's words ("Check ind", "1 voksen",
    # "+ 1 barn") as lkit layer planes (one plane per picture, shown by scale: no material swaps while rendering)
    R = props.pole_reader((READER[0] - RD_POLE, READER[1], FLOOR), 0.0, z=RD_Z, name='rd'); S['reader'] = R
    R['root'].parent = body; R['root'].location = (READER[0] - RD_POLE, READER[1], FLOOR)
    R['screen'].hide_render = True; R['screen'].hide_viewport = True
    S['rscr'] = img_plane('rd_scr', 0.086, 0.064, 'reader.idle', R['screen_e'], (0.0026, 0, 0), (math.radians(90), 0, math.radians(90)), strength=1.4)
    g_ = img_plane('rd_glass', 0.088, 0.066, 'reader.idle', R['screen_e'], (0.0042, 0, 0), (math.radians(90), 0, math.radians(90)))
    g_.material_slots[0].material = look.plain('rd_glass', (0.9, 0.95, 1.0), 0.03, coat=0.0, trans=1.0, ior=1.12) if kit.K.get('look') else mat('rd_glass', (0.9, 0.95, 1.0), 0.05)
    g_.visible_shadow = False; del g_['tex']; del g_['ts']
    S['rglow'] = light('rd_glow', 'POINT', (0.05, 0, 0), 0, (0.3, 1.0, 0.55), R['screen_e'], shadow=False, shadow_soft_size=0.04)
    # the people (real, pipeline3d/humans): one figure each, standing, walking, stepping in and sitting
    S['you'] = hum('you', 'pax_f', {'sweater': '#4fb3c4', 'pants': '#283040'}); S['you_s'] = S['you']
    human.add_card(S['you'], 'r', face_mat=alpha_mat('card', 0.15), color='#e8ecef')     # her Rejsekort (real size)
    human.fill_neck(S['you'])                                           # skin inside the collar (22 Dec 2026: seen from above it was a black hole)
    add_tcard(S['you'])                                                 # the same card, held by one end for the tap on the reader
    # the slip once it's in her hand (left, pinched at its lower edge, print to the inspector and the camera); the
    # flying slip S['slip'] hands over to it the moment it reaches her fingers
    human.add_card(S['you'], 'l', size=(0.075, 0.105, 0.0006), face_mat=tex_mat('slip', 0.9), name='slip', grip='pinch', color='#f4f0e6')
    S['kids'] = [hum(n, c, tn) for n, c, tn in KID_CAST]; S['kids_s'] = S['kids']
    S['insp'] = hum('insp', 'insp_b'); human.fill_neck(S['insp']); human.dress_inspector(S['insp'], 'bus'); human.add_scanner(S['insp'])
    props.upgrade_scanner(S['insp'])                                    # the rugged handheld (pipeline3d/props) on the plain one
    human.scanner_slip(S['insp'], 0.0, length=0.105, mat=tex_mat('slip', 0.9))   # the printed slip = the same 7.5 x 10.5 cm slip she gets
    S['scan'] = S['insp']['scanner']
    S['scanlight'] = light('scan_l', 'POINT', (0, 0.1, 0.02), 0, (1, 0.2, 0.15), S['scan'], shadow=False, shadow_soft_size=0.05)
    S['drv'] = hum('drv', 'driver', {'polo': '#1d2a44'})
    if S['bus'].get('parts', {}).get('driver') is not None:            # the GLB's own placeholder driver goes
        S['bus']['parts']['driver'].hide_render = True; S['bus']['parts']['driver'].hide_viewport = True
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
    for L in [S['rglow'], S['scanlight'], S['redl']]:
        try: L.visible_glossy = False
        except Exception: pass

    # shoes and waistbands stay under the cloth over them (23 Dec 2026); on per shot: tuck_fix()
    LOG['tuck'] = {n: human.tuck_layers(P, waist=0.10, waist_pull=0.012) for n, P in [('you', S['you'])] + [('kid%d' % i, k) for i, k in enumerate(S['kids'])]}
    tuck_fix(False); thin_glass(False)

# ---------- poses ----------
def tuck_fix(on):
    """the standing and walking shots: the shoes' shafts and the waistbands stay under the trousers and sweaters (they came through)"""
    if S.get('_tuck') == on: return
    S['_tuck'] = on
    for P in [S['you']] + S['kids']: human.tuck_show(P, on)
def thin_glass(on):
    """the bus stop shots: the bus glass as a thin pane. As solid glass (one sheet without a back side) it bent everything behind
    it, so the driver showed twice: beside the door post and again in the windscreen"""
    if S.get('_thin') == on: return
    S['_thin'] = on; m = bpy.data.materials.get('bus_glass')
    for n in (m.node_tree.nodes if m else ()):
        if n.type != 'BSDF_PRINCIPLED': continue
        # solid glass tints by the square root of its colour per surface, a thin pane by the full colour: without this the panes go darker
        n.inputs['Thin Wall'].default_value = on; n.inputs['Base Color'].default_value = (*(c_ ** 0.5 if on else c_ for c_ in GLASS_TINT), 1)
def rd_ring(k):
    """the reader's card ring flashes green with the check-in (k 0..1); only the ring's colour values change (the screen
    words are lkit layer planes), and only when k changes"""
    R = S['reader']; k = round(max(0.0, min(1.0, k)), 3)
    if R.get('_k') == k: return
    R['_k'] = k
    c = Vector(R['ring_col']).lerp(Vector((0.184, 0.816, 0.416)), k)       # props.state's green (#2fd06a)
    b = R['ring_mat'].node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Emission Strength'].default_value = R['ring_es'] * (1 + 0.6 * k)
    if R.get('glow'): R['glow'].data.color = tuple(c)

def hand_slip(on):
    """show / hide the slip in her left hand (hidden objects get no grip fit, so the hand keeps its pinch shape)"""
    o = S['you']['slip']
    for x in [o] + list(o.children): x.hide_render = not on; x.hide_viewport = not on
    h = S['you'].get('held', {}).get('l')
    if not on and h and h[0] and h[0][0] is o: S['you']['held'].pop('l')   # a hidden slip is not held (22 Dec: the steady check measured her free hand against it)

def show_tcard(on):
    """the card held by one end (tap_edge) instead of the one she carries; a hidden card is not held"""
    P = S['you']
    for nm, sh_ in (('card', not on), ('tcard', on)):
        o = P[nm]
        for x in [o] + list(o.children): x.hide_render = not sh_; x.hide_viewport = not sh_
        h = P.get('held', {}).get('r')
        if not sh_ and h and h[0] and h[0][0] is o: P['held'].pop('r')

# finger blends (22 Dec 2026, the runner's steady check): a hand that changes shape (hanging -> pointing, free -> holding
# the slip, unfitted -> fitted grip) blends over a few frames instead of snapping in one
_FD = ('thumb', 'index', 'middle', 'ring', 'pinky')
def _fbones(P, side): return [b for b in P['arm'].pose.bones if b.name.endswith('_' + side) and b.name.split('_')[0] in _FD]
def finger_state(P, side): return {b.name: b.matrix_basis.copy() for b in _fbones(P, side)}
def finger_reset(P, side):
    for b in _fbones(P, side): b.matrix_basis = Matrix.Identity(4)
def finger_mix(P, A, B, u):
    pb = P['arm'].pose.bones
    for n in A:
        la, ra, sa = A[n].decompose(); lb, rb, sb = B[n].decompose()
        pb[n].matrix_basis = Matrix.LocRotScale(la.lerp(lb, u), ra.slerp(rb, u), sa.lerp(sb, u))

# arm blends: two solved arm poses (each within the wrist's range), the wrist on a path between them and the wrist joint
# turning from one solved bend to the other. Solving every frame on the way lets the wrist rule change its answer: a hop
def arm_state(P, side):
    bpy.context.view_layer.update(); pb = P['arm'].pose.bones; hb = pb['hand_' + side]
    return (P['T']['hd_' + side].location.copy(), P['T']['el_' + side].location.copy(), pb['lowerarm_' + side].rotation_quaternion.copy(),
            P['arm'].convert_space(pose_bone=hb, matrix=hb.matrix, from_space='POSE', to_space='LOCAL').to_quaternion())
def arm_mix(P, side, A, B, u, r3, off=Vector((0, 0, 0)), keep=False):      # keep: hold the wrist inside its range halfway too
    fa, hb = P['arm'].pose.bones['lowerarm_' + side], P['arm'].pose.bones['hand_' + side]; auto = limits.AUTO; limits.AUTO = False
    try: human._arm_to(P, side, A[0].lerp(B[0], u) + off, r3, A[1].lerp(B[1], u))
    finally: limits.AUTO = auto
    fa.rotation_mode = 'QUATERNION'; fa.rotation_quaternion = A[2].slerp(B[2], u)
    hb.constraints['Copy Rotation'].influence = 0.0; hb.matrix_basis = A[3].slerp(B[3], u).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    q = limits._clamped_dev(P, side) if keep else None
    if q: hb.matrix_basis = q.to_matrix().to_4x4(); bpy.context.view_layer.update()

def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S['props']: o.location = (0, 0, -100)
    S['stamp'].location = (0, 0, -100)
    for T in S['tags']:
        for o in T.values(): o.location = (0, 0, -100)
    S['scanlight'].data.energy = 0; S['rglow'].data.energy = 0; S['redl'].data.energy = 0
    show(S['rscr'], 'reader.idle'); rd_ring(0.0)
    show_tcard(False)
    hand_slip(False)                                                    # the slip in her hand: only in the hook and the check
    human.scanner_slip(S['insp'], 0.0)
    for P in FIGS: human.look(P, 0.0, 0.0)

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

# the driver in his seat behind the partition (where the GLB's placeholder sat), hands on the wheel
DRV_SEAT = (2.72, -1.02, 0.98); DRV_WHEEL = (3.08, -1.02, 1.36)   # hips against the backrest (2.54-2.60), hands on the wheel's rim (x ~3.09)
def driver(t, x_bus=0.0, yaw=0.0):
    P = S['drv']
    human.sit(P, (DRV_SEAT[0] + x_bus, DRV_SEAT[1], DRV_SEAT[2]), 0.0, t, floor_z=0.48, hands='keep')
    human.hands_on(P, (DRV_WHEEL[0] + x_bus, DRV_WHEEL[1], DRV_WHEEL[2]), 0.36)
    human.look(P, 0.05, yaw)

SLIP_W = 0.075
SLIP_SC = 0.25                         # the slip at real size (~7.5 x 10.5 cm, like the scanner's print)
SLIP_ROT = (0.0, 0.0, math.radians(84))
def slip_on_lap():
    """where the slip lies: flat on her left thigh (her card rests on the right one)"""
    P = S['you']; bpy.context.view_layer.update()
    return human._body_mw(P) @ (P['thigh_top']['l'] + Vector((0.02, 0.0, 0.02)))
SEAT_FWD = [0.0, 0.05, 0.08, 0.06]      # the children sit a little forward, so their knees reach the cushion's edge and the legs hang free
def seat_loc(i, x_bus=0.0): return bl(SEAT_X - 0.08 + SEAT_FWD[i] + x_bus, SEAT_Y[i], SEAT_Z)   # under the hips, back on the cushion

def seated(t, settle_t=None, stagger=0.12, lift=0.0, aim=math.radians(50), looks=None, card_height=0.0, lap=True):
    """the four on the rear bench (real sitting pose; children's feet dangle); settle_t = when they sit down
    (staggered); her card rests on her lap and lifts towards aim (lift 0..1); looks = [(pitch, yaw)] per person"""
    for i, P in enumerate([S['you']] + S['kids']):
        k = 1.0
        if settle_t is not None:
            t0 = settle_t + stagger * i; k = 0.6 + 0.4 * eio(rm(t, t0 - 0.45, t0))
        face = FACE_FRONT + (0.06 if i else 0.0) * math.sin(i * 2.0)
        human.sit(P, seat_loc(i), face, t, floor_z=FLOOR, k=k, hands='keep' if i == 0 else 'lap')
        pt, yw = looks[i] if looks else (0.08, 0.08 * math.sin(t * 0.45 + i * 1.7))
        human.look(P, pt, yw)
    finger_reset(S['you'], 'l'); human.relax(S['you'], 'l')            # her free left hand: relaxed, set every frame (it kept whatever the last frame posed; 22 Dec)
    if lap: finger_reset(S['you'], 'l'); human._lap_hand(S['you'], 'l')      # ... and on her thigh like the children's: 'keep' left the arm as another shot had it, elbow up at the shoulder (23 Dec)
    human.hold_card(S['you'], lift, aim=aim, height=card_height * lift)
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

# ...... the stop (stop1: they wait, the bus comes, they get on; stop2: the inspector gets on; stop3: the fix)
WAIT = [Vector((DOOR_X + 0.15, -3.85, PAVE_Z)), Vector((DOOR_X - 0.65, -4.05, PAVE_Z)), Vector((DOOR_X - 1.25, -3.8, PAVE_Z)), Vector((DOOR_X - 1.85, -4.1, PAVE_Z))]
QUEUE3 = [KERB_STAND + Vector((-0.65 - 0.5 * k, -0.12, 0.0)) for k in range(3)]   # stop3: in line behind her
QUEUE = [None, Vector((DOOR_X - 0.5, -3.62, PAVE_Z)), Vector((DOOR_X - 1.05, -3.78, PAVE_Z)), Vector((DOOR_X - 1.6, -3.66, PAVE_Z))]
def board_path(start, inside_path, x_bus=0.0):
    return [Vector(start), KERB_STAND, IN_STEP + Vector((x_bus, 0, 0))] + [Vector(p) + Vector((x_bus, 0, 0)) for p in inside_path]
def board_one(P, t, t_on, wait, inside_path, x_bus=0.0, t_queue=None, queue=None, arms='swing'):
    """wait (turned to the bus), shuffle up to the queue, then one walk: to the kerb (there at t_on), up the step
    into the bus (the feet find the kerb and the floor) and on along the inside path"""
    GR = bus_ground(x_bus)
    start_ = queue if (queue is not None and t_queue is not None) else wait
    t_walk = t_on - max(0.55, (Vector(start_) - KERB_STAND).length / 1.2 + 0.05)
    if t < t_walk:
        if queue is not None and t_queue is not None and t >= t_queue:
            l_, f_, k = hwalk(P, [wait, queue], t, t_queue, 1.1, FACE_ROAD, ground=GR, arms=arms); return
        hstand(P, wait, FACE_ROAD, t, ground=GR, arms=arms); return
    hwalk(P, board_path(start_, inside_path, x_bus), t, t_walk, 1.2, FACE_ROAD, ground=GR, arms=arms)
def board_done(t_on, start, inside_path):
    """when that walk ends (lkit.walk arrives exactly at length / speed) and the heading of its last leg"""
    path = board_path(start, inside_path)
    pts = lkit._rounded(tuple(tuple(p) for p in path))
    L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    t_walk = t_on - max(0.55, (Vector(start) - KERB_STAND).length / 1.2 + 0.05)
    d = pts[-1] - pts[-2]
    return t_walk + L / 1.2, math.atan2(d.y, d.x)
def board_len(start, inside_path):
    """the walk's distance (the gait phase she stops on)"""
    return walk_d(board_path(start, inside_path), 1e4, 0.0, 1.2)
# inside: she stops at the reader (on the aisle side of the entrance, screen towards the door), on its door side, close
# enough to reach the pad (an arm reaches ~0.6 m); the children go past it on the door side and down the aisle
YOU_RD = bl(READER[0] + 0.30, READER[1] + 0.20, FLOOR)
FACE_RD = math.atan2(READER[1] - (YOU_RD.y - BY), READER[0] - YOU_RD.x)
IN_PATH_YOU = [YOU_RD]
IN_PATH_KID = [bl(2.75, -0.15, FLOOR), bl(2.2, 0.0, FLOOR), bl(1.6, -0.02, FLOOR), bl(-1.0, -0.02, FLOOR)]   # past the reader on its aisle side and down the middle of the aisle (seat backs at y +-0.3)
KIDS_ON1 = [C['oneAdult'] + 1.2 + 0.6 * k for k in range(3)]          # they wait at the door until she has checked in (after the reader shot)
def tap_flat(P, reader, normal, k=1.0, side='r', name='card'):
    """human.tap_card, but the card lies flat on the reader's ring (its print faces along -normal, the reader's
    front), wherever she stands: the kit's tap_card turns the card to face along shoulder -> reader, which showed
    it edge-on to a reader that doesn't face her square. Same blend, arm and grip (incl. the grasp fit)."""
    H = human; rest = P['rest']; sgn = 1 if side == 'l' else -1
    bi = H._body_mw(P).inverted()
    rb = bi @ Vector(reader); nb = (bi.to_3x3() @ Vector(normal)).normalized()
    sh = H._torso(P, rest['upperarm_' + side])
    co = H._card_off(P, name)
    z1 = -nb
    r1 = H._hand_r(P, name, H._frame(Vector((0, 0, 1)) - z1 * 0.3, z1))
    C1 = rb - z1 * 0.024           # 24 mm off the ring (contactless range): the show grip's fingertips over the top edge stay clear of the reader face
    H.hold_card(P, 0.0, side=side, name=name)
    T = P['T']; hd = T['hd_' + side]
    r0 = hd.rotation_euler.to_matrix(); w0 = hd.location.copy(); C0 = w0 + r0 @ co
    u = H._ss(k)
    C_ = C0.lerp(C1, u) - z1 * 0.06 * math.sin(math.pi * min(1.0, u))   # come in from the front, not through the reader's edge
    r3 = H._mix_r(r0, r1, u)
    H._arm_to(P, side, C_ - r3 @ co, r3, Vector((-0.2, sgn * 0.6, sh.z - 0.5)))
    H._grip_card(P, side, name)
    H._fit(P, side, P[name], 'show')
    return (rb - sh).length

# The tap (22 Dec 2026, evening): the PC's reader stills showed the card 6 cm beside the ring and 45 deg off it: tap_flat asks
# for the palm against the reader, 140 deg past what her wrist can do so close to it, so the wrist limit pulled the hand
# away. Real people hold the card by one end and lay the free end on the reader: fingers behind it, thumb on the front.
# 'tcard' is that card (its own object, so the card she carries in stop1 keeps its place in the hand).
TC = dict(x=0.0, y=0.079, z=0.034, rot=90.0, curl=(8, 8, 10), tilt=17.0, up=0.25, right=0.018, out=0.012, swing=-30.0, flat=-38.0, bow=0.08)
if os.environ.get('R22_TC'): TC.update({k_: float(v_) for k_, v_ in (q_.split('=') for q_ in os.environ['R22_TC'].split(','))})   # layout tests only
def edge_grip(P, side, k=1.0):
    H = human; sx = 1 if side == 'r' else -1
    for f in H.SHOW_F:
        for j, a in zip((1, 2, 3), TC['curl']): H._curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k), side)
        H._turn(P, '%s_01_%s' % (f, side), (0, 0, 1), math.radians(H.SHOW_SPREAD[f] * 0.4 * k * sx), side)
    H._curl(P, 'thumb_01_' + side, 0.0, side)
    H._turn(P, 'thumb_01_' + side, (0, 0, 1), math.radians(TC['swing'] * k * sx), side)
    H._turn(P, 'thumb_01_' + side, (1, 0, 0), math.radians(TC['flat'] * k), side)
    H._curl(P, 'thumb_02_' + side, math.radians(H.SHOW_T['j2'] * k), side); H._curl(P, 'thumb_03_' + side, math.radians(H.SHOW_T['j3'] * k), side)
_grip0 = human._grip_card
def _grip_any(P, side, name='card', k=1.0): (edge_grip(P, side, k) if name == 'tcard' else _grip0(P, side, name, k))
human._grip_card = _grip_any
def add_tcard(P):
    human.add_card(P, 'r', face_mat=alpha_mat('card', 0.15), name='tcard', color='#e8ecef')
    o = P['tcard']; o.location = (TC['x'], TC['y'], TC['z']); o.rotation_euler = (0, 0, math.radians(TC['rot']))
    # where the grasp fit put it on 22 Dec, fixed here: its place in the hand never depends on which frame is posed first
    P.setdefault('grasp_placed', set()).add(o.name); P.setdefault('grasp_variant', {})[o.name] = 1
def tap_edge(P, reader, normal, k=1.0, out=None):
    """lay the free end of the card on the reader's ring; k 0 = the card at her waist (hold_card 0), 1 = on the ring"""
    H = human; side, name = 'r', 'tcard'
    P[name].location = (TC['x'], TC['y'], TC['z']); P[name].rotation_euler = (0, 0, math.radians(TC['rot']))         # tap_edge_from moves it
    bi = H._body_mw(P).inverted(); b3 = bi.to_3x3(); n = Vector(normal); up = Vector((0, 0, 1)); lt = up.cross(n)   # lt: across the reader, towards the aisle (her side)
    a = math.radians(TC['tilt']); yw = (-lt * math.cos(a) - n * math.sin(a) + up * TC['up']).normalized()            # her fingers point across the reader, a little into it
    zw = (n - yw * n.dot(yw)).normalized()                                                                           # palm and print to the viewer
    r1 = H._frame((b3 @ yw).normalized(), (b3 @ zw).normalized()); sh = H._torso(P, P['rest']['upperarm_r'])
    C1 = bi @ (Vector(reader) + lt * TC['right'] + n * (TC['out'] if out is None else out))
    # both ends are solved within the wrist's range; on the way up the wrist joint follows a bow in front of the reader and turns
    # from the one solved bend to the other, so it stays in range. Solving every frame on the way made the wrist rule change its
    # answer: the card hopped 12 cm in one frame at 7.93 s
    u = H._ss(k)
    H.hold_card(P, 0.0, side=side, name=name)
    if u > 0.0:
        A = arm_state(P, side); co = H._card_off(P, name)
        H._arm_to(P, side, C1 - r1 @ co, r1, Vector((-0.2, -0.6, sh.z - 0.5)))
        if u < 1.0: arm_mix(P, side, A, arm_state(P, side), u, r1, (b3 @ n) * TC['bow'] * math.sin(math.pi * u))
    H._grip_card(P, side, name); H._fit(P, side, P[name], 'show')
    return r1
TF = dict(out=0.036, turn=0.5, slide=0.016)
def tap_edge_from(P, reader, normal, k):
    """tap_edge for a shot where she carries the card the usual way before and after (stop3): arm, fingers and the card's place
    in her hand go from the one hold to the other during the lift, so nothing changes outside the tap (23 Dec 2026).
    TF: the card stops <out> in front of the ring's read point (her fingertips behind it stay clear of the reader), turns in her
    hand a little ahead of the fingers and slides out past the root of her thumb (measured: nothing crosses on any frame)"""
    show_tcard(False); tap_flat(P, reader, normal, 0.0)
    if k <= 0.0: return
    A, FA, o = arm_state(P, 'r'), finger_state(P, 'r'), P['tcard']
    la, ra = P['card'].location.copy(), P['card'].rotation_euler.to_quaternion()
    show_tcard(True); r1 = tap_edge(P, reader, normal, 1.0, out=TF['out']); u = human._ss(k)
    if u < 1.0:
        arm_mix(P, 'r', A, arm_state(P, 'r'), u, r1, keep=True)       # straight up: a bow towards her took the card through her sweater
        finger_mix(P, FA, finger_state(P, 'r'), u); uc = u ** TF['turn']
        o.rotation_euler = ra.slerp(o.rotation_euler.to_quaternion(), uc).to_euler()
        o.location = la.lerp(o.location, uc) + o.rotation_euler.to_matrix() @ Vector((TF['slide'] * math.sin(math.pi * uc ** 3), 0, 0))
        bpy.context.view_layer.update()

def reader_normal():
    bpy.context.view_layer.update()
    return (S['reader']['root'].matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()

def reader_pad():
    return props.tap(S['reader'])                                       # the card ring's read point (world)
def rd_btn():
    """world point and outward normal of the reader screen's two-person button (bottom right of reader.idle.png,
    bake.mjs: centre at 169/200 across, 115/150 down on the 86 x 64 mm display)"""
    bpy.context.view_layer.update()
    o = S['rscr']
    return o.matrix_world @ Vector(((169 / 200 - 0.5) * 0.086, (0.5 - 115 / 150) * 0.064, 0.0)), reader_normal()

def point_fingers(P, side, w):
    """her hand between its relaxed hanging shape (w 0) and the 'point' shape (w 1)"""
    finger_reset(P, side); human.relax(P, side); FA = finger_state(P, side)          # the hanging hand's shape (hstand keep_r relaxes it the same way)
    finger_reset(P, side); human.hand_shape(P, side, 'point', 1.0); FB = finger_state(P, side)
    finger_mix(P, FA, FB, w)
    return FA, FB

def press_btn(P, k, side='l', fw=None):
    """Basiskort (17 Dec 2026): her index fingertip presses the reader's two-person button ('point' hand). k 0..1
    blends from the hanging arm. The fingertip is put on the button by two corrections of the wrist (the IK solves
    the wrist; the tip sits ~17 cm further on, and the wrist rule may turn the hand)."""
    if k <= 0.0: return
    H = human; sgn = 1 if side == 'l' else -1
    pt, nrm = rd_btn()
    bi = H._body_mw(P).inverted()
    tb = bi @ (pt + nrm * (0.0016 + float(os.environ.get("R22_PAD", "0.014")))); n = (bi.to_3x3() @ nrm).normalized()   # the cover glass is 1.6 mm over the screen; the bone ends ~14 mm inside the relaxed finger pad (PR 62 point; 8 mm let the pad touch the glass)
    fy, fu, palm = 0.45, 0.85, 'screen'   # Mads 18 Dec: palm toward the machine, back of the hand to the camera (was 0.55, 0.75, 'side')
    if os.environ.get('R22_PRESS'): q = os.environ['R22_PRESS'].split(','); fy, fu, palm = float(q[0]), float(q[1]), q[2]   # layout tests only
    up = Vector((0, 0, 1)); y = (-n * fy + up * fu).normalized()   # close to her shoulder (32 cm): the hand comes up from below, the finger points up into the button
    sd = n.cross(up).normalized() if palm == 'side' else (-n if palm == 'screen' else -up)
    if palm.startswith('mix'): c = float(palm[3:]); sd = (-n * c + n.cross(up).normalized() * (1 - c)).normalized()   # palm part-way from sideways to the reader
    zp = (sd - y * sd.dot(y)).normalized()
    r1 = H._frame(y, zp)
    w0, r0 = H._hang(P, side); u = H._ss(k)
    sh = H._torso(P, P['rest']['upperarm_' + side])
    pole = Vector((-0.3, sgn * 0.55, sh.z - 0.5))
    w1 = tb - y * 0.17
    arm = P['arm']; pb = arm.pose.bones
    FA, FB = point_fingers(P, side, 0.0)
    for _ in range(int(os.environ.get('R22_IT', '3'))):
        H._arm_to(P, side, w0.lerp(w1, u) + n * (float(os.environ.get('R22_ARC', '0.08')) * min(1.0, 2 * u * (1 - u) ** 0.5)), H._mix_r(r0, r1, u), pole)   # the hand arcs out in front of the reader on its way in and out (a straight path dragged the fingertip down its face)
        finger_mix(P, FA, FB, u if fw is None else fw)                         # relaxed -> point (was straight -> point: a one-frame snap as the press began and ended)
        bpy.context.view_layer.update()
        tip = bi @ (arm.matrix_world @ pb['index_03_' + side].tail)
        if k < 0.97: break                                                     # on the way in and out the blend + arc is enough; near the button the tip is corrected onto it
        w1 = w1 + (tb - tip)
    return

def her_reader(t, t_on, start, t_tap, x_bus=0.0, press=None, hold=0.8, back=0.5, idle=1.0, edge=False):
    """she steps in, walks to the reader, turns to it, taps her card on t_tap; press = time her left index presses
    the reader's two-person button first (Basiskort: add the extra child before your own check-in)"""
    P = S['you']
    t_arr, f_in = board_done(t_on, start, IN_PATH_YOU)
    # her fingers form the point from 1.0 s before the press and open again until 1.4 s after it, at an even speed
    # (the runner's steady check: no finger tip moves more than 5 mm a frame against her hand)
    fw = rm(t, press - 1.15, press - 0.1) * (1 - rm(t, press + 0.3, press + 1.4)) if press is not None else 0.0
    if t < t_arr:
        board_one(P, t, t_on, start, IN_PATH_YOU, x_bus=x_bus, arms='keep_r'); human.hold_card(P, 0.0, name='tcard' if edge is True else 'card')
        if fw > 0.0: point_fingers(P, 'l', fw); bpy.context.view_layer.update()
        return
    f = smooth_angle(f_in, FACE_RD, eio(rm(t, t_arr, t_arr + 0.45)))
    tap = eio(rm(t, t_tap - 0.45, t_tap)) * (1 - eio(rm(t, t_tap + hold, t_tap + hold + back)))
    pk = 0.0
    if press is not None:      # reach 0.5 s, the tip rests 0.3 s on the button, back 0.45 s (relax 2 frames before)
        pk = eio(rm(t, press - 0.5, press)) * (1 - eio(rm(t, press + 0.3, press + 0.75)))
    bk = float(os.environ.get('R22_BACK', '0.0')) * pk      # during the press she stands this far further back from the reader (her curled fingers clear its face)
    nb = reader_normal(); nb = Vector((nb.x, nb.y, 0.0)).normalized() if pk > 0 else Vector((0, 0, 0))
    hstand(P, YOU_RD + Vector((x_bus, 0, 0)) + nb * bk, f, t, ground=bus_ground(x_bus), arms='keep' if pk > 0 else 'keep_r', bend=0.06,
           dist=board_len(start, IN_PATH_YOU), idle=idle * (1 - max(tap, pk)))   # the sway eases out while she taps or presses (it pushed her into the reader)
    if edge == 'from': tap_edge_from(P, reader_pad(), reader_normal(), tap)
    elif edge: tap_edge(P, reader_pad(), reader_normal(), tap)
    else: tap_flat(P, reader_pad(), reader_normal(), tap)
    press_btn(P, pk, fw=fw)
    if pk <= 0.0 and fw > 0.0: point_fingers(P, 'l', fw); bpy.context.view_layer.update()
    human.look(P, 0.15 + 0.3 * max(tap, pk), 0.0)
def stop_scene(t, sid):
    env('day')
    x = pose_the_bus(t)
    you, kids = S['you'], S['kids']
    GR = bus_ground(x)
    if sid == 'stop1':
        t_on = C['hopOn']
        her_reader(t, t_on, WAIT[0], C['cardTap'])
        for k, P in enumerate(kids): board_one(P, t, KIDS_ON1[k], WAIT[k + 1], IN_PATH_KID, t_queue=t_on + 0.2 + 0.15 * k, queue=QUEUE[k + 1])
        # they turn to the bus as it comes in (anticipation), each a little later
        for k, P in enumerate([you] + kids):
            if t < (t_on - 0.55 if k == 0 else t_on + 0.2 + 0.15 * (k - 1)):
                look_ = lerp(math.radians(150), FACE_ROAD, eio(rm(t, C['busIn'] + 0.4 + 0.15 * k, C['busIn'] + 1.2 + 0.15 * k)))
                hstand(P, WAIT[k], look_, t, ground=GR, arms='keep_r' if k == 0 else 'swing')
                if k == 0: human.hold_card(P, 0.0)
        driver(t, x)
        return
    if sid == 'stop2':
        # the four sit at the back (seen through the rear windows); the inspector walks up and steps in
        seated(t)
        insp = S['insp']; on = C['ctrlIn']
        hwalk(insp, [Vector((DOOR_X + 4.5, -5.0, PAVE_Z)), Vector((DOOR_X + 1.15, -4.55, PAVE_Z)), KERB_STAND, IN_STEP, bl(2.7, -0.15, FLOOR), bl(2.2, -0.03, FLOOR), bl(1.6, -0.04, FLOOR), bl(-2.0, -0.04, FLOOR)],
              t, on - 3.3, 1.35, FACE_REAR, ground=GR, arms='keep_r')
        human.hold_scanner(insp, 0.0)
        driver(t, x)
        return
    # stop3, the fix (Basiskort, 17 Dec 2026): she steps in, presses the reader's two-person button ("+ 1 barn") on
    # "Check det tredje barn ind", then checks herself in ("1 voksen + 1 barn") on "selv"; the
    # children step in after her; the doors close and the bus pulls away with all four on board
    a = SH['stop3'][0]; on_you = a + 0.3
    t0_ = C['okScreen'] + 0.75
    if t < t0_:
        her_reader(t, on_you, KERB_STAND, C['okScreen'], x_bus=x, press=C['addKid'], hold=0.35, back=0.35, idle=0.4, edge='from')   # a smaller weight shift: at full size her hip swayed into the reader (clip, kit 06b4e83)
    else:      # checked in: she steps round behind the reader (free floor between it and the front wheel arch) and turns
        # to watch the children, who pass on the reader's aisle side and never through her
        path = [YOU_RD, bl(2.30, -0.24, FLOOR), bl(1.92, -0.36, FLOOR)]   # >= 36 cm from the reader pole and ~42 cm from the children's path (room for her weight shift, kit 06b4e83)
        ease_ = 1 - eio(rm(t, t0_, t0_ + 0.5))    # her reader stance (bend, look at the screen) eases out, no head pop
        hwalk(you, path, t, t0_, 1.0, FACE_RD, ground=GR, arms='keep_r', dx=x, d0=board_len(KERB_STAND, IN_PATH_YOU),
              face=smooth_angle(FACE_RD, math.radians(20), eio(rm(t, t0_ + 0.5, t0_ + 1.4))), bend=0.06 * ease_)
        human.hold_card(you, 0.0)
        human.look(you, 0.15 * ease_, 0.0)
    for k, P in enumerate(kids):    # a real queue behind her (0.5 m apart, 0.7 s apart): the first one in goes furthest
        board_one(P, t, C['hopOn2'] - 0.15 + 0.7 * k, QUEUE3[k], [bl(2.75, -0.10, FLOOR), bl(2.2, 0.12, FLOOR), bl(1.6, 0.0, FLOOR), bl(-0.15 + 0.5 * k, -0.02, FLOOR)], x_bus=x)
    driver(t, x)                     # she does it herself: the driver keeps his eyes on the road
    if C['addKid'] <= t < C['okScreen']:
        show(S['rscr'], 'reader.add'); S['rglow'].data.energy = 0.3
    if t >= C['okScreen']:
        show(S['rscr'], 'reader.plus'); fl = 1 - rm(t, C['okScreen'] + 0.6, C['okScreen'] + 1.6)
        S['rglow'].data.energy = 0.5 * fl + 0.1; rd_ring(fl)

# ...... inside: the reader, the bench (hook, think, check)
def reader_scene(t):
    env('inside'); pose_the_bus(t)
    kids = S['kids']
    t_on = C['hopOn']
    show_tcard(True); her_reader(t, t_on, WAIT[0], C['cardTap'], hold=1.7, edge=True)   # she stays at the reader to the cut, card on the ring (its way back jumped as the wrist rule re-solved the arm); the children step in after it
    for k, P in enumerate(kids): board_one(P, t, KIDS_ON1[k], WAIT[k + 1], IN_PATH_KID, t_queue=t_on + 0.2 + 0.15 * k, queue=QUEUE[k + 1])
    driver(t)
    if t >= C['oneAdult']:
        show(S['rscr'], 'reader.one'); fl = 1 - rm(t, C['oneAdult'] + 0.5, C['oneAdult'] + 1.5)
        S['rglow'].data.energy = 0.45 * fl + 0.08; rd_ring(fl)

def bench_scene(t, sid):
    env('inside'); pose_the_bus(t)
    you, kids = S['you_s'], S['kids_s']; ppl = [you] + kids
    if sid == 'bench1':
        # the hook (after the check): she sits with the slip in her hand, reading it (held up over the seat in front, so
        # the case's one object is in frame one); the counter over the four, the third tag red
        lk = [(0.3, 0.05)] + [(0.08, 0.08 * math.sin(t * 0.45 + i * 1.7)) for i in range(1, 4)]
        seated(t, looks=lk, lap=False)                            # her left hand holds the slip from the first frame
        hand_slip(True)
        human.hold_card(you, 1.0, aim=math.radians(22), side='l', name='slip', height=0.2, reach=0.75)
        bpy.context.view_layer.update()
        tag_set(0, you, 'tag_voksen', t); tag_set(1, kids[0], 'tag_gratis_ok', t); tag_set(2, kids[1], 'tag_gratis_ok', t)
        o = tag_set(3, kids[2], 'tag_nobillet', t)
        k = pulse_(t, C['barn'] - 0.1, 0.45)
        if o: o.scale = tuple(v * (1 + 0.18 * k) for v in o.scale); S['redl'].location = o.location + Vector((0.3, 0, 0)); S['redl'].data.energy = 3 + 8 * k
        return
    if sid == 'bench2':
        # a few seconds later: they sit down; her tag "1 voksen", then "gratis" on each child ("tænker du")
        seated(t, settle_t=SH['bench2'][0] + 0.15)
        tag_set(0, you, 'tag_voksen', t, pop=C['sitDown'] + 0.45)
        for k in range(3): tag_set(k + 1, kids[k], 'tag_gratis', t, pop=C['gratis1'] + 0.16 * k)
        return
    # bench3, the check: the inspector stands at them; the counter turns; the slip is printed and handed to her;
    # she lifts her card to pay now, he shakes his head
    insp = S['insp']
    arr = SH['bench3'][0]
    cu = rm(t, C['cardUp'] - 0.25, C['cardUp'] + 0.3) * (1 - rm(t, C['no'] + 0.5, C['no'] + 1.0))
    rd_ = eio(rm(t, C['slipToYou'] - 0.1, C['slipToYou'] + 0.35)) * (1 - eio(rm(t, C['cardUp'] - 0.35, C['cardUp'] + 0.05)))
    lk = [(0.0 + 0.3 * rd_, 0.25 - 0.17 * rd_)] + [(-0.05, 0.3 - 0.12 * k) for k in range(3)]     # they look up at him (to their left, in the aisle); she reads the slip
    seated(t, lift=eio(cu), aim=math.radians(55), looks=lk, card_height=0.2)
    # her left hand comes up to take the slip as it reaches her, and holds it at chest height, print out (readable to
    # the inspector and the camera over the seat in front); it sinks a little as she lifts her card
    gv = rm(t, C['slipToYou'] - 0.35, C['slipToYou'] + 0.15)
    hand_slip(gv >= 1)                                            # in her hand once it reaches her fingers (before the grip fit)
    if gv > 0:
        ku = eio(cu)                                              # chest height to read it (over the seat back in front), down to her lap as her card goes up
        def hold_slip(hs): human.hold_card(you, hs, aim=math.radians(18), side='l', name='slip', height=0.2 * hs, reach=0.75)
        F0 = finger_state(you, 'l'); A0 = arm_state(you, 'l')     # her free left hand on her thigh, as seated() left it
        hand_slip(True); hold_slip(0.35 if ku >= 1 else 1.0)      # the grip is fitted to the slip in her hand (shown for the fit) ...
        # ... the arm goes from the one solved pose (on her thigh) to the other (reading the slip) in one move. Solved anew on every
        # frame on the way up, the wrist rule changed its answer: arm and slip hopped for one frame at 22.10 s (plate v1)
        ga = eio(rm(t, C['slipToYou'] - 0.35, C['slipToYou'] + 0.14))
        if ga < 1: arm_mix(you, 'l', A0, arm_state(you, 'l'), ga, Matrix.Identity(3), Vector((0.04, 0, 0)) * math.sin(math.pi * ga))
        # ... and the same between chest height and her lap (solved on the way it hopped 17 cm and back at 23.40 and 25.73 s)
        if 0 < ku < 1:
            U_, FU = arm_state(you, 'l'), finger_state(you, 'l'); hold_slip(0.35); L_, FL = arm_state(you, 'l'), finger_state(you, 'l')
            arm_mix(you, 'l', U_, L_, ku, Matrix.Identity(3), keep=True); finger_mix(you, FU, FL, ku)
        if gv < 1:
            finger_mix(you, F0, finger_state(you, 'l'), gv)       # ... and the free hand shapes to that grip as the slip reaches her, so the
            hand_slip(False)                                      # fingers never snap (21.87 s) and are fitted when it shows (22.37 s)
        bpy.context.view_layer.update()
    heads = [head_top(P) for P in ppl]
    # he waits just behind the high count camera (out of its view, so the four tags stay clear), then steps in
    # briskly to stand in front of her bench as the camera follows him into the two-shot
    p_wait = bl(-3.70, 0.0, FLOOR); p_in = bl(-5.33, 0.0, FLOOR)    # far enough back that his raised scanner hand stays out of frame
    T_IN = C['print'] - 1.8
    path, t0w, sp = ([bl(-3.65, 0.0, FLOOR), p_wait], arr - 0.4, 1.1) if t < T_IN else ([p_wait, p_in], T_IN, 1.4)
    ix = walk([tuple(p) for p in path], t, t0w, sp, FACE_REAR)
    her = bl(SEAT_X, SEAT_Y[0], FLOOR); d_ = her - Vector(ix[0])
    face_i = smooth_angle(ix[1], math.atan2(d_.y, d_.x), eio(rm(t, arr + 0.6, arr + 1.0)) if t < T_IN else eio(rm(t, C['print'] - 0.5, C['print'] - 0.1)))
    hwalk(insp, path, t, t0w, sp, FACE_REAR, arms='keep_r', face=face_i, bend=0.1 * eio(rm(t, C['print'] - 0.4, C['print'])))
    # the scanner up as he reads them (aimed at each in turn); it prints at "billet", the slip goes to her on "Afgiften får du"
    sk = eio5(rm(t, C['cAdult'] - 0.5, C['cAdult'])) * (1 - eio5(rm(t, C['slipToYou'] + 0.2, C['slipToYou'] + 0.6)))
    marks = [(C['cAdult'], heads[0]), (C['cKid1'], heads[1]), (C['cKid2'], heads[2]), (C['cKid3'], heads[3]), (C['print'], heads[0] - Vector((0, 0, 0.32)))]   # it prints held level at her chest, the slip rising clear of him
    tgt = marks[0][1]
    for (ta, pa), (tb, pb_) in zip(marks, marks[1:]): tgt = tgt.lerp(pb_, eio(rm(t, tb - 0.3, tb - 0.05)))
    human.hold_scanner(insp, sk, target=tgt); S['_scan_tgt'] = tgt
    human.look(insp, 0.25, human.shake_no(t, C['no'] - 0.17, 0.8))      # the head shake leads "For sent" by ~3 frames (arms/gesture rule 6, PR 49)
    S['scanlight'].data.energy = 2.0 * max(pulse_(t, C['cAdult'] - 0.05, 0.3), pulse_(t, C['cKid1'] - 0.05, 0.3), pulse_(t, C['cKid2'] - 0.05, 0.3), pulse_(t, C['cKid3'] - 0.05, 0.45), pulse_(t, C['print'], 0.5))
    pr = rm(t, C['print'], C['print'] + 0.7)
    if pr > 0 and gv <= 0:
        human.scanner_slip(insp, pr).scale.x = SLIP_W / 0.058     # it prints out of the scanner's top
    elif 0 < gv < 1:                                              # he hands it over: it travels from the scanner to her fingers
        bpy.context.view_layer.update()
        sp = human.scanner_slip(insp, 1.0); sp.scale.x = SLIP_W / 0.058; bpy.context.view_layer.update()
        M0 = sp.matrix_world.copy(); human.scanner_slip(insp, 0.0)          # the printed slip leaves the scanner: the flying one takes its place
        hm = you['slip'].matrix_world
        p0 = M0 @ Vector((0.0, 0.0525, 0.0)); p1 = hm.translation
        u = eio(gv); p = p0.lerp(p1, u); p.z += 0.05 * math.sin(math.pi * gv)
        S['slip'].location = p
        q0 = M0.to_3x3().normalized().to_quaternion(); q1 = hm.to_3x3().normalized().to_quaternion()
        S['slip'].rotation_euler = q0.slerp(q1, u).to_euler()
        S['slip'].scale = (SLIP_SC,) * 3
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
    """that evening: the empty bench, the four tags still over the seats (where their heads were), the slip on her
    seat; the complaint letter joins it on "klager"; FASTHOLDT lands just under the red tag on "taber" """
    env('night'); pose_the_bus(t)
    seated(t); ghosts = [head_top(P) for P in [S['you']] + S['kids']]
    for P in [S['you']] + S['kids']: P['root'].location = (0, 0, -100)
    for i, (k_, g) in enumerate(zip(['tag_voksen', 'tag_gratis_ok', 'tag_gratis_ok', 'tag_nobillet'], ghosts)):
        o = S['tags'][i][k_]; o.location = g + Vector((0, 0, 0.13 + (0.09 if i % 2 else 0.0) + 0.012 * math.sin(t * 1.6 + i))); o.scale = (1, 1, 1)
    red = S['tags'][3]['tag_nobillet']
    S['redl'].location = red.location + Vector((0.35, -0.15, 0)); S['redl'].data.energy = 4 + 12 * pulse_(t, C['stamp'], 0.5)
    seat0 = seat_loc(0)
    S['slip'].location = seat0 + Vector((0.16, 0.05, 0.012)); S['slip'].rotation_euler = (0, 0, math.radians(80)); S['slip'].scale = (SLIP_SC * 1.6,) * 3
    lk = eo(rm(t, C['letter'] - 0.35, C['letter'] + 0.1))
    S['letter'].location = seat_loc(1) + Vector((0.14, 0.0, 0.014 + 0.6 * (1 - lk))); S['letter'].rotation_euler = (0, 0, math.radians(95) + 0.4 * (1 - lk))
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
RD_C = W(READER[0] - RD_POLE + 0.08, READER[1], FLOOR + RD_Z)
RD_SCR = W(READER[0] - RD_POLE + 0.124, READER[1], FLOOR + RD_Z + 0.072)   # the reader screen's centre (props pole_reader: housing 4.25 cm off the pole, display 7.2 cm above its centre)
F_RD_A = F(W(2.78, READER[1] - 0.30, 2.25), RD_SCR, 28, 2.8, RD_SCR, 0.15)   # above, on the door side (she stands on the aisle side), looking down at the reader
F_RD_B = F(W(READER[0] - RD_POLE + 0.528, READER[1] - 0.089, FLOOR + RD_Z + 0.143), (RD_SCR[0], RD_SCR[1], RD_SCR[2] - 0.035), 40, 11.0, RD_SCR, 0.1)   # 42 cm off the small reader display, a natural angle (~12 deg to the side, ~10 deg above; Mads 10 Dec: slight tilt fine, never tilted down/away), "1 voksen" sharp, her card on the ring below it
F_BENCH_W = F(W(-4.3, 0.0, 2.25), W(SEAT_X, -0.04, 1.45), 14, 2.8, W(SEAT_X + 0.15, 0.0, 1.45), 0.2)
F_BENCH_N = F(W(-4.5, 0.0, 2.2), W(SEAT_X, -0.04, 1.5), 14, 2.8, W(SEAT_X + 0.15, 0.0, 1.5), 0.2)
F_CTRL_A = F((DOOR_X + 3.4, -8.2, 1.7), (DOOR_X + 3.2, -4.4, 1.25), 30, 3.0, (DOOR_X + 3.0, -4.4, 1.2), 0.25)
F_CTRL_B = F((DOOR_X + 3.4, -8.2, 1.7), (DOOR_X - 0.3, -3.2, 1.35), 30, 3.0, (DOOR_X, -3.3, 1.3), 0.25)
F_COUNT = F(W(-4.5, 0.0, 2.6), W(SEAT_X, -0.05, 1.4), 14, 3.2, W(SEAT_X + 0.15, 0.0, 1.5), 0.2)     # high, between the hand rails: over his cap
F_TWO = F(W(-4.85, -0.12, 2.30), W(-6.0, -0.64, 1.22), 22, 2.6, W(SEAT_X, -0.7, 1.35), 0.2)            # behind him, past his right shoulder (frame right), high enough to see her lap over the seat in front: her face, her card, his slip (same direction as the count: no swing)
F_NIGHT_A = F(W(-4.7, 0.0, 2.62), W(SEAT_X, 0.0, 1.3), 16, 2.4, W(SEAT_X + 0.15, 0.2, 1.3), 0.1)
F_NIGHT_B = F(W(-5.0, 0.05, 2.45), W(SEAT_X, 0.55, 1.5), 22, 2.2, W(SEAT_X + 0.1, 0.76, 1.6), 0.1)
F_FIX_A = F((DOOR_X + 1.3, -5.3, 1.7), (2.35, BY - 0.35, 1.45), 26, 2.6, (2.6, BY - 0.4, 1.4), 0.2)
F_FIX_B = F((DOOR_X + 5.0, -10.5, 2.4), (DOOR_X + 0.5, -3.0, 1.4), 28, 3.2, (DOOR_X, -3.2, 1.3), 0.25)

CAMS = [
    cam.seg('bench', 0.0, T_CUT1, cam.whip(F_HOOK, F_HOOK_WIN, at=T_WHIP, dur=0.26), name='hook', subject=EYE_BENCH),
    cam.seg('stop', T_CUT1, T_CUT2, cam.handover(F_STOP_W, F_STOP_DOOR, t0=C['busStop'] - 0.35 - T_CUT1 - 0.4, t1=C['hopOn'] + 0.4 - T_CUT1 - 0.4), enter=cam.blur_out(dur=0.4), name='stop1'),
    cam.seg('reader', T_CUT2, T_CUT3, cam.push(F_RD_A, F_RD_B, t0=0.35, t1=C['oneAdult'] - T_CUT2), name='reader', subject=RD_SCR),
    cam.seg('bench', T_CUT3, T_CUT4, cam.push(F_BENCH_W, F_BENCH_N), name='bench2', subject=EYE_BENCH),
    cam.seg('stop', T_CUT4, T_CUT5, cam.pan(F_CTRL_A, F_CTRL_B, t0=0.3, t1=C['ctrlIn'] - T_CUT4), name='stop2'),
    cam.seg('bench', T_CUT5, T_CUT6, cam.handover(F_COUNT, F_TWO, t0=C['print'] - 1.3 - T_CUT5, t1=C['print'] + 0.45 - T_CUT5), name='bench3', subject=EYE_BENCH),
    cam.seg('night', T_CUT6, T_CUT7, cam.push(F_NIGHT_A, F_NIGHT_B, t0=0.2, t1=C['stamp'] - 0.15 - T_CUT6), name='night'),
    cam.seg('stop', T_CUT7, DUR, cam.handover(F_FIX_A, F_FIX_B, t0=C['hopOn2'] - T_CUT7, t1=C['go'] + 0.4 - T_CUT7), name='stop3'),
]

def eye_pt(P):
    """world point between the eyes (eye bones from PR 42)"""
    arm = P['arm']; pb = arm.pose.bones
    return arm.matrix_world @ ((pb['eye_l'].head + pb['eye_r'].head) * 0.5)

def eyes_pass(sid, t):
    """real gaze (HUMANS.md rule 9: faces small, or the eyes have a target): after the holds, the eyes go to the thing
    that matters in the beat; blinks and darts stay on. Eyes lead, the head (look()) follows in the scene code."""
    bpy.context.view_layer.update()
    pl = place_of(sid)
    if pl == 'bench':
        you, kids = S['you_s'], S['kids_s']
        if sid == 'bench1':
            face.life(you, t, look_at=you['slip'].matrix_world.translation, reading=True)     # she reads the slip
            face.life(kids[2], t, look_at=you['slip'].matrix_world.translation)               # the third child looks at it too
        elif sid == 'bench3':
            insp = S['insp']; ie = eye_pt(insp)
            rd_ = eio(rm(t, C['slipToYou'] - 0.1, C['slipToYou'] + 0.35)) * (1 - eio(rm(t, C['cardUp'] - 0.35, C['cardUp'] + 0.05)))
            if rd_ > 0.5: face.life(you, t, look_at=you['slip'].matrix_world.translation, reading=True)
            else: face.life(you, t, look_at=ie, blinks=(C['cardUp'] - 0.3,))
            for P in kids: face.life(P, t, look_at=ie)                                        # they look up at him
            if t < C['slipToYou']: face.life(insp, t, look_at=S.get('_scan_tgt', eye_pt(you)))   # he reads each of them in turn
            else: face.life(insp, t, look_at=eye_pt(you))
        return
    if pl == 'reader' or sid in ('stop1', 'stop3'):
        you = S['you']; scr = S['rscr'].matrix_world.translation
        if sid == 'stop3':
            t0_ = C['okScreen'] + 0.75
            if C['addKid'] - 0.9 <= t < C['okScreen'] - 0.6: face.life(you, t, look_at=rd_btn()[0], blinks=(C['addKid'] - 0.9,))   # eyes on the button first, then her finger follows
            elif C['okScreen'] - 0.6 <= t < t0_: face.life(you, t, look_at=scr)
            elif t >= t0_: face.life(you, t, look_at=eye_pt(S['kids'][2]))                  # she watches the third child step in
            return
        t_arr = board_done(C['hopOn'], WAIT[0], IN_PATH_YOU)[0]
        if t >= t_arr - 0.3: face.life(you, t, look_at=scr)                                   # eyes on the reader's screen as she reaches it

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]
    park()
    pl = place_of(sid); tuck_fix(pl in ('stop', 'reader')); thin_glass(pl == 'stop')
    if pl == 'bench': bench_scene(t, sid)
    elif pl == 'stop': stop_scene(t, sid)
    elif pl == 'reader': reader_scene(t)
    else: night_scene(t)
    if pl != 'night': eyes_pass(sid, t)
    loc, tgt, lens, fs, foc, shk = cam.at(CAMS, t)
    if os.environ.get('R22_CAM'):      # layout tests only: R22_CAM="x,y,z,tx,ty,tz,lens"
        v = [float(x) for x in os.environ['R22_CAM'].split(',')]; loc, tgt, lens, fs, foc, shk = tuple(v[:3]), tuple(v[3:6]), v[6], 16.0, tuple(v[3:6]), 0.0
    tags_face(loc)
    if S['stamp'].location.z > -50:
        S['stamp'].rotation_euler = S['tags'][3]['tag_nobillet'].rotation_euler.copy(); S['stamp'].rotation_euler.rotate_axis('Z', S['stamp'].get('tilt', 0.0))
    jolt = slam(t, [0.0, C['cKid3'], C['stamp']], 0.025)
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)
    if 'check' in kit.argv:            # -- check: hands vs what they hold (grasp fit, PC brief checklist 11 Dec: 0 hits)
        bpy.context.view_layer.update()
        for P in FIGS:
            if P['root'].location.z < -50 or not P.get('held'): continue
            held = P['held']; P['held'] = {k: v for k, v in held.items() if not all(o.hide_viewport for o in v[0])}
            r = human.hand_check(P); P['held'] = held
            if r['hits']: raise RuntimeError('HAND %s holds through %s' % (P['root'].name, ', '.join(sorted(k for k, v in r['per'].items() if v))))
        if S.get('_tuck'):             # shoes under trousers, waistbands under sweaters (23 Dec); 1 or 2 points are a pinprick
            import checks
            for P in [S['you']] + S['kids']:
                if P['root'].location.z < -50: continue
                bad = {k_: n_ for k_, n_ in checks.layer_poke(P, S['cam'], scene=scene).items() if n_ >= 3}
                if bad: raise RuntimeError('CLOTHES %s through the layer over it: %s' % (P['root'].name, bad))
        for P in FIGS:                 # joints in human range (limits.py, PR 27, Mads 11 Dec): 0 over on every frame
            if P['root'].location.z < -50: continue
            r = limits.check(P)
            if r['over']: raise RuntimeError('JOINT %s past range: %s' % (P['root'].name, ', '.join(sorted(r['joints']))))

if 'camcheck' in kit.argv:
    print(cam.check(CAMS))
else:
    run_long(build, pose, RENDERS, HERE)
