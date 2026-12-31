# long/01-check-ind-da/blender/people.py: the real people (pipeline3d/humans, Mads's option A, 10 Dec 2026) in place of
# the vinyl pawns, behind the same calls shots.py already makes (figure, pose_pawn, pose_arm, walk, board, stand ...).
# Kept thin on purpose: walking, steps, sitting, holding a phone or card, phone to the ear, inspectors and the POV head
# hide all live in human.py (shared by every video); this file only maps the long video's pawn calls onto them.
# DA_HUMANS=0 brings the pawns back.
#
# How the mapping works
# - figure(name, M[key]) picks a cast member by the pawn's material key (CAST below).
# - The phone is an empty under the figure's body (not on the hand bone). human.py puts the hand where a phone is held
#   (hold_phone / phone_ear set the hand target), and sync_phone() places our phone from that target. So the phone's
#   world matrix is known inside the frame handler (wmat), and the screen layers, glow light and screen convention
#   (screen faces local -x, top +z) are the pawn ones the camera and screen checks already use.
# - walk() notes how far along its path the figure is; the next pose_pawn() for a human uses that distance for the
#   motion-capture walk, so the planted foot stays put. A human posed without a walk stands (with a slow breath).
import json, os, sys, math, re
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
import lkit
from lkit import empty, box, img_plane, light, M, S, rm, eio, clamp
import kit
import acting                       # recorded human movement on the shots' own timing (DA_ACT=0 = the old poses)
import tuck                         # clothes stay under clothes (Reel 22's fix)

ON = os.environ.get('DA_HUMANS', '1') != '0'
human = None
if ON:
    import human
    if os.environ.get('DA_THUMBWRAP') == '0': human.THUMB_WRAP = False      # A/B only: the old thumb (main e0fd433 wraps it)
    # STEADY fingers (Mads yes 22 Dec 2026, as Reel 21's R21_STEADY): hand-set fingers with no living drift, so each grip is
    # fitted once and cached (faster posing, no finger twitch between two fits); the eyes keep living (blinks, darts, gaze).
    # DA_STEADY=0 = the old living fingers (11 Dec). DA_ALIVE still overrides the finger life for tests.
    STEADY = os.environ.get('DA_STEADY', '1') == '1'
    if STEADY: human.ALIVE = 0.0
    if os.environ.get('DA_ALIVE') is not None: human.ALIVE = float(os.environ['DA_ALIVE'])
    # shared runner era (media main 3f5b588, 22 Dec 2026, Mads: the long videos get every kit improvement):
    # ONE KEPT GRIP per simple hold (human.kept_grip): fitted once, kept in blender/grips.json (committed), so the cloud
    # and the PC pose the same fingers and no finger can tip between two fits. Taps and the phone at the ear are still
    # solved per frame. DA_KEEPGRIP=0 = fit every frame (A/B only).
    if os.environ.get('DA_KEEPGRIP', '1') == '1': human.GRIP_FILE = os.environ.get('DA_GRIPFILE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grips.json')   # DA_GRIPFILE: a parallel fitting pass writes its own file, the lead merges them
    # forearm skin inside the cuffs (main PR 75): no black hole between sleeve and wrist when a hand reaches out.
    # DA_CUFFS=0 = off (A/B only).
    human.CUFFS = os.environ.get('DA_CUFFS', '1') == '1'
    acting.install(human)
EYES_ALIVE = 0.0 if os.environ.get('DA_ALIVE') == '0' else 1.0      # gaze/blink life; off only for cloud dry runs

# pawn material key -> (cast member, garment tints). One look per role across the whole video; no two people that
# stand together share a cast member.
CAST = {
    'you':    ('pax_f',  {'sweater': '#f6c419', 'pants': '#283040'}),     # her: the travelling yellow
    'pB':     ('pax_m',  {}),                                              # plaid shirt, jeans
    'pC':     ('teen_m', {}),                                              # the teenager
    'pD':     ('com_m',  {}),                                              # the man who runs for the bus (suit)
    'pE':     ('com_f',  {'suit': '#a8814f'}),                             # camel coat
    'gLav':   ('old_f',  {}),
    'gCoral': ('pax_f2', {'t-shirt': '#c8553d'}),
    'gTeal':  ('pax_m2', {'t-shirt': '#2f6f6a'}),
    'pS':     ('pax_m2', {'t-shirt': '#5e3528'}),                          # the man on the seat (caseD: "en mand sad i bussen"), rust red
    'uni':    ('insp_b', {}),                                              # bus / metro inspector (black jacket)
}
# the seated extras by vehicle (nobody shares a cast member with the people standing in the same vehicle)
SEATED = {'ex_in': ['old_f', 'teen_f', 'pax_f2'], 'ex_rc': ['old_f', 'com_m', 'teen_f']}
_seat_i = {}
SEAT_TINT = {'pax_m2': {'t-shirt': '#46607a'}, 'teen_f': {'t-shirt': '#3f5f8a'}, 'pax_f2': {'t-shirt': '#7d8a5a'}, 'com_f': {'suit': '#5b4a3a'}}

PH = (0.009, 0.078, 0.162)       # phone: thickness (x), width (y), height (z); a big modern phone
SCR = (0.070, 0.150)             # its screen (same aspect as the 460 x 970 screen images)

def _key_of(m):
    for k, v in M.items():
        if v is m: return k
    return 'pB'

def _dedupe_images():
    """each human appended from humans.blend brings its own copies of the textures: point identical copies (same
    packed bytes) at one, so the GPU holds each texture once"""
    import hashlib
    by = {}
    for im in list(bpy.data.images):
        pf = im.packed_file
        if pf is None: continue
        k = (pf.size, hashlib.md5(pf.data).hexdigest())
        if k in by and by[k] is not im:
            im.user_remap(by[k]); bpy.data.images.remove(im)
        else: by[k] = im

def _fill_deep(P, near=0.02, far=0.075, pull=0.008):
    """23 Dec: two holes the kit's cuff fill (human.CUFFS) leaves on a raised arm seen from the passenger's own eyes:
    1. a hidden skin point that follows the THUMB (the kit only looks at forearm and hand points): on pax_m one such
       point at the heel of the hand took every face around it away, a brown heart-shaped hole (caseA 62.60, caseB 71.42);
    2. forearm points up to 7.5 cm above the wrist that lie outside the cloth in the REST pose ("tight"): the sleeve
       slides back when the arm bends. They come back 8 mm deeper than the kit's 4 mm, so they stay under a hanging sleeve,
       and join the kit's 'afk_cuff_skin' group, so checks.cuff_poke (steady mode) watches them.
    DA_CUFFDEEP=0 = off (A/B only)."""
    o = P.get('skin')
    if o is None or not P.get('cuff_skin') or os.environ.get('DA_CUFFDEEP', '1') != '1': return 0
    bones = P['arm'].data.bones; mw = P['arm'].matrix_world; gi = {g.index: g.name for g in o.vertex_groups}
    dels = [g for g in o.vertex_groups if g.name.startswith('Delete.')]; di = {g.index for g in dels}; show = []; hand = []
    for side in 'lr':
        h, l = bones['hand_' + side], bones['lowerarm_' + side]; w = mw @ h.head_local; ax = ((mw @ l.head_local) - w).normalized()
        for v in o.data.vertices:
            if not any(g.group in di and g.weight > 0 for g in v.groups): continue
            dom = max(((g.weight, gi.get(g.group, '')) for g in v.groups if gi.get(g.group, '') in bones), default=(0, ''))[1]
            if dom.endswith('_' + side) and dom.startswith(('thumb', 'hand', 'index', 'middle', 'ring', 'pinky')): hand.append(v.index)
            elif dom.startswith('lowerarm') and dom.endswith('_' + side) and near <= ((o.matrix_world @ v.co) - w).dot(ax) <= far: show.append(v.index)
    for g in dels: g.remove(hand + show)
    if not show: return len(hand)
    o.vertex_groups['afk_cuff_skin'].add(show, 1.0, 'REPLACE')
    o.vertex_groups.new(name='da_cuff_deep').add(show, 1.0, 'REPLACE')
    md = o.modifiers.new('da_cuff_deep', 'DISPLACE'); md.direction = 'NORMAL'; md.mid_level = 0.0; md.strength = -pull; md.vertex_group = 'da_cuff_deep'
    o.modifiers.move(o.modifiers.find(md.name), o.modifiers.find('afk_cuff_skin') + 1)
    return len(hand) + len(show)

def _tuck_waist(P, pull=0.028, ramp=0.024):
    """23 Dec: from behind, the waistband of her trousers stood 1.5 cm outside the back of the sweater, a dark notch in
    the hem (won4, lost4, tips4, every street shot from behind). The trousers under the sweater step in towards the
    body: nothing up to 12 mm above the hem (else the background shows through at her sides), `pull` metres from `ramp`
    above that. Straight in, not along the normals: the band is a folded strip, half of its normals point inwards.
    DA_TUCK=0 = off."""
    if os.environ.get('DA_TUCK', '1') != '1': return 0
    top = next((o for o in P['own'] if 'sweater' in o.name), None); leg = next((o for o in P['own'] if 'pants' in o.name), None)
    if top is None or leg is None or leg.data.shape_keys: return 0
    from collections import Counter
    ec = Counter(k for f in top.data.polygons for k in f.edge_keys); gi = {g.index: g.name for g in top.vertex_groups}
    rim = {v for k, n in ec.items() if n == 1 for v in k}; mt = top.matrix_world; hem = []
    for i in rim:
        v = top.data.vertices[i]; dom = max(((g.weight, gi.get(g.group, '')) for g in v.groups if gi.get(g.group, '') in P['arm'].data.bones), default=(0, ''))[1]
        if dom.startswith(('pelvis', 'spine_01', 'spine_02', 'thigh')): hem.append(mt @ v.co)
    if not hem: return 0
    if leg.data.users > 1: leg.data = leg.data.copy()
    cx = sum(h.x for h in hem) / len(hem); cy = sum(h.y for h in hem) / len(hem)
    ang = lambda p: math.atan2(p.y - cy, p.x - cx)
    H = [(ang(h), h.z) for h in hem]; ml = leg.matrix_world.copy(); mi = ml.inverted(); n = 0
    for v in leg.data.vertices:
        q = ml @ v.co; a = ang(q)
        z = min(h[1] for h in sorted(H, key=lambda h: abs(math.remainder(h[0] - a, 2 * math.pi)))[:4])
        w = clamp((q.z - z - 0.012) / ramp)
        if w > 0.0:
            d = Vector((cx - q.x, cy - q.y, 0.0)); v.co = mi @ (q + d.normalized() * min(pull * w, d.length * 0.6)); n += 1
    leg.data.update()
    return n

POLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'poles.json')
def _tune_poles(P):
    """human.tune_poles() once per cast member, kept in poles.json (whole degrees, the same for every copy of that person):
    it updates the whole scene 96 times, which was most of the build time with 20 people. Delete the file to measure again."""
    st = json.load(open(POLES)) if os.path.exists(POLES) else {}
    k = P['char']
    if k in st:
        for n, a in st[k].items(): P['arm'].pose.bones[n].constraints['IK'].pole_angle = math.radians(a)
        P['poles'] = dict(st[k]); bpy.context.view_layer.update(); return
    human.tune_poles(P); st[k] = dict(P['poles'])
    with open(POLES, 'w') as fh: json.dump(st, fh, indent=0, sort_keys=True)

def person(name, m, scarf=False, phone=False, h=1.0, arm_m=None, char=None, tints=None):
    key = _key_of(m)
    c0, t0 = CAST.get(key, ('pax_m', {}))
    P = human.build(name, char or c0, 'real', tints=t0 if tints is None else tints)
    _fill_deep(P); _tuck_waist(P)
    w_ = float(os.environ.get('DA_WAIST', '0.10'))      # trousers keep 10 cm under a top: a walking or bending body lifts the hem more than 3 cm (seen in Reels 22, 23 and 25)
    if os.environ.get('DA_TUCK', '1') == '1':
        tuck.tuck_layers(P, waist=w_ or None, waist_pull=(0.022 if P['char'] == 'pax_m2' else 0.012) if w_ else None); tuck.fill_neck(P)      # shoes stay under the trousers, waistbands under the sweater, in every pose (checked standing, walking and seated)
        if P['char'] == 'pax_f2': tuck.fill_waist(P)
        if os.environ.get('DA_SLEEVE', '1') == '1': P['sleeve_n'] = tuck.fill_sleeve(P)      # DA_SLEEVE=0 = off (A/B only)
    lkit.FIGURES.append(P)          # the runner's steady mode and the FACE lines of every still read this list
    _tune_poles(P)
    P['h'] = h; P['key'] = key
    # a plain empty at her eyes under the body (the camera code reads it with wmat; the constraint-driven head empty
    # human.build makes is not readable inside the frame handler)
    P['head_c'] = P['head']
    P['head'] = empty(name + '_eye', tuple(human.eye(P)), P['body'])
    if phone:
        ph = empty(name + '_ph', (0.3, -0.07, 1.2), P['body']); P['ph'] = ph
        P['ph_body'] = box('ph_body', PH, (0, 0, 0), M['phone'], ph, bevel=0.006)
        # human.py's own hand-parented phone, our size, never rendered: the hand holds it (grip fit, PR 23) and our
        # phone (with the story screens) copies its place every frame
        human.PHONE = (PH[1], PH[2], PH[0])
        scr0 = P.get('screen'); hph = human.add_phone(P)
        hph.name = name + '_phone'      # kept grips check the prop's name: the kit's (pax_f_phone, pax_f.001_phone) depends on who else was built
        P['hph'] = hph; P['ph'] = ph
        if PH_GRIP != 'read':           # the shared kit's one-hand hold from below (main PR 41, from this video)
            P['ph'] = hph; human.phone_grip(P, PH_GRIP); P['ph'] = ph
        if scr0 is None: P.pop('screen', None)
        for o in (hph, hph.children[0] if hph.children else None):
            # never seen, but "shown": the grip fit and the hand check skip meshes that are hidden from the render, so with
            # hide_render every phone hold went unfitted and unchecked (23 Dec: two of the teenager's fingers stood
            # through the glass in caseB while the check said 0)
            if o is not None:
                o.hide_render = False
                for f_ in ('camera', 'shadow', 'diffuse', 'glossy', 'transmission', 'volume_scatter'): setattr(o, 'visible_' + f_, False)
        P['screen'] = img_plane(name + '_scr', SCR[0], SCR[1], 'phone.idleBus', ph, (-PH[0] / 2 - 0.0005, 0, 0),
                                (math.radians(90), 0, math.radians(-90)), strength=1.4)
        P['plight'] = light(name + '_pl', 'POINT', (-0.12, 0, 0.03), 1.2, (0.75, 0.85, 1.0), ph, shadow=False, shadow_soft_size=0.05)
        P['scr_off'] = -PH[0] / 2 - 0.0005; P['scr_h'] = SCR[1]
        # her Basiskort in the same hand, shown instead of the phone when she taps a reader
        if 'card' in M: human.add_card(P, face_mat=M['card'])
        else: human.add_card(P, color='#f2f0ea')
        P['card'].name = name + '_card'      # as with the phone: the same name in every build
        P['card'].scale = (1e-4, 1e-4, 1e-4); P['_card'] = False
        human.hide_head(P, True); human.hide_head(P, False)      # makes the head mask now (never while rendering)
        P['_hold'] = (0.0, 0.0, False)
        pose_arm(P)
    _dedupe_images()
    return P

# ---------- the walk distance handed from walk() to the next pose_pawn() ----------
WALK = [None]
def reset():
    WALK[0] = None

_walk0 = lkit.walk
def walk(path, t, t0, speed=1.25, face0=None, turn=0.45):
    loc, face, bob, tilt, moving = _walk0(path, t, t0, speed, face0, turn)
    if ON:
        pts = lkit._rounded(tuple(tuple(p) for p in path))
        best, acc, d_at = 1e9, 0.0, 0.0
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]; L = (b - a).length
            if L > 1e-9:
                u = clamp((loc - a).dot(b - a) / (L * L)); e = (a.lerp(b, u) - loc).length
                if e < best - 1e-9: best, d_at = e, acc + u * L
            acc += L
        k = min(1.0, tilt / 0.035) if tilt > 0 else 0.0
        WALK[0] = dict(d=d_at, k=k, speed=speed, ground=None)
    return loc, face, bob, tilt, moving

def walk_steps(path, t, t0, speed, ground, face0=None):
    """walk() for a path that climbs steps: loc keeps the base height, ground(x, y) gives the floor under each foot"""
    r = walk(path, t, t0, speed, face0)
    if WALK[0] is not None: WALK[0]['ground'] = ground
    return r

def door_ground(edge, inside, step_h, floor_h):
    """floor heights through a vehicle door: kerb/platform, the door step, the vehicle floor"""
    e = Vector((edge[0], edge[1])); d = Vector((inside[0] - edge[0], inside[1] - edge[1])); L2 = max(d.length_squared, 1e-6)
    z0 = edge[2]
    def f(x, y):
        u = (Vector((x, y)) - e).dot(d) / L2
        return z0 + (floor_h if u >= 0.62 else (step_h if u >= 0.28 else 0.0))
    f.door = (tuple(edge), tuple(inside), step_h, floor_h)
    return f

def door_ramp(edge, inside, step_h, floor_h):
    """door_ground as one soft slope, for a body the camera looks out of: over the real steps the old poses lift her eyes, and so
    the camera, up to 5 cm in one frame (tri1.metro, 19.47 s)"""
    e = Vector((edge[0], edge[1])); d = Vector((inside[0] - edge[0], inside[1] - edge[1])); L2 = max(d.length_squared, 1e-6)
    return lambda x, y: edge[2] + floor_h * _ss01(((Vector((x, y)) - e).dot(d) / L2 + 0.1) / 0.8)

_board0 = lkit.board
def board(t, t0, stand, inside, step_h=0.2, floor_h=0.32):
    """the pawn's two steps through a door, for a real person: she walks on through the door at her base height and
    each foot lands on the kerb, the door step or the vehicle floor (ground), so she climbs with her own legs"""
    if not ON: return _board0(t, t0, stand, inside, step_h, floor_h)
    stand = Vector(stand); inside = Vector(inside)
    h1 = rm(t, t0, t0 + 0.36); h2 = rm(t, t0 + 0.42, t0 + 0.84)
    loc = stand.lerp(inside, 0.45 * eio(h1) + 0.55 * eio(h2)); loc.z = stand.z
    d = (Vector((loc.x, loc.y)) - Vector((stand.x, stand.y))).length
    k = eio(rm(t, t0 - 0.05, t0 + 0.2)) * (1.0 - eio(rm(t, t0 + 0.8, t0 + 1.1)))
    WALK[0] = dict(d=d, k=k, speed=1.2, ground=door_ground(stand, inside, step_h, floor_h))
    return loc, 0.0, 0.0, rm(t, t0, t0 + 0.84)

_pose_pawn0 = kit.pose_pawn
def _now():           # the frame's time (s): living fingers + breath need a moving clock when a caller passes none
    sc = bpy.context.scene
    return (sc.frame_current + sc.frame_subframe) * sc.render.fps_base / sc.render.fps

def lap_left(P, k=1.0):
    """seated with the phone in the right hand: the left hand rests on her thigh (23 Dec; sit(hands='keep') left it
    stretched out in the air beside the seat, caseD). k 0..1 brings it there from where the pose left it."""
    if k <= 0.0 or acting.REC is not None or acting.driven(P): return      # a performing body lays its own hand down
    hd = P['T']['hd_l']; w0 = hd.location.copy(); r0 = hd.rotation_euler.to_matrix()
    human._lap_hand(P, 'l')
    if k >= 1.0: return
    w1 = hd.location.copy(); r1 = hd.rotation_euler.to_matrix(); u = human._ss(k)
    human._arm_to(P, 'l', w0.lerp(w1, u), human._mix_r(r0, r1, u), Vector((-0.45, 0.55, P['rest']['upperarm_l'].z - 0.45)), roll=human.LAP_ROLL * u)

def pose_pawn(P, loc, face=0.0, bob=0.0, tilt=0.0, vis=1.0, squash=0.0, t=0.0):
    if P.get('human') and not t: t = _now()
    if not P.get('human'):
        WALK[0] = None; return _pose_pawn0(P, loc, face, bob, tilt, vis, squash)
    w = WALK[0]; WALK[0] = None
    loc = Vector(loc)
    if P.get('seated'):
        human.sit(P, loc, face, t, P.get('floor_z', loc.z - 0.43), hands='keep' if 'ph' in P else 'lap')
        if 'ph' in P: lap_left(P); _apply_hold(P)
        return
    arms_free = 'keep_r' if 'ph' in P else None
    if w is None:
        human.pose(P, loc, face, t=t, walk_k=0.0, vis=vis, arms=arms_free or 'still')
    else:
        human.pose(P, loc, face, t=t, walk_k=w['k'], speed=w['speed'], vis=vis, arms=arms_free or 'swing',
                   dist=w['d'], ground=w.get('ground'))
    if 'ph' in P: _apply_hold(P)

def stand(P, loc, face, t, seed=0.0, vis=1.0):
    WALK[0] = None
    pose_pawn(P, loc, face, 0.0, 0.0, vis, t=t)

# ---------- the phone (or Basiskort) in her right hand ----------
def sync_phone(P):
    """our phone empty onto human.py's held phone (body space). Theirs: x width, y top, z out of the screen;
    ours: screen towards -x, width along y, top +z"""
    hph = P.get('hph')
    if hph is None:
        T = P['T']; hd = T['hd_r']
        r3 = hd.rotation_euler.to_matrix(); w = Vector(hd.location)
        C = w + r3 @ Vector((0.0, human.GRIP_Y, human.GRIP_Z)); x, y, z = r3.col[0], r3.col[1], r3.col[2]
        P['ph'].location = C; P['ph'].rotation_euler = Matrix((-z, y, x)).transposed().to_euler(); return
    bpy.context.view_layer.update()
    m = P['body'].matrix_world.inverted() @ hph.matrix_world
    r = m.to_3x3().normalized(); X, Y, Z = r.col[0], r.col[1], r.col[2]
    P['ph'].location = m.translation
    P['ph'].rotation_euler = Matrix((-Z, -X, Y)).transposed().to_euler()

def _low(P, k):
    """the phone hangs at her right hip in a relaxed hand, screen towards her leg (k 0..1 from the chest hold)"""
    rest = P['rest']; T = P['T']
    hd = T['hd_r']; r0 = hd.rotation_euler.to_matrix(); w0 = Vector(hd.location)
    zl = Vector((0.15, 1.0, 0.25)).normalized()
    yl = Vector((0.85, 0.0, -0.5)); r1 = human._frame(yl, zl)
    C1 = Vector((0.12, -0.24, rest['thigh_r'].z - 0.02))
    w1 = C1 - r1.col[1] * human.GRIP_Y - r1.col[2] * human.GRIP_Z
    u = human._ss(k)
    human._arm_to(P, 'r', w0.lerp(w1, u), human._mix_r(r0, r1, u), Vector((-0.3, -0.5, rest['upperarm_r'].z - 0.55)))
    human.grip(P, 'r', 1.0 - 0.3 * u)

def pose_arm(P, reach=0.0, lift=0.0, side=-1, ear=False):
    if not P.get('human'): return lkit.pose_arm(P, reach, lift, side, ear)
    if 'ph' not in P: return
    P['_hold'] = (lift, reach, ear)
    _apply_hold(P)

# the reading hold, seen from her own eyes (PC smoke stills 11 Dec): with the kit's default 'read' grip the phone lies
# square across her palm, so the forearm runs sideways; from her eyes only the thumb showed, lying across the glass
# (the phone seemed to float), and in the bus split screen the edge-on forearm read as a thin noodle. The kit's
# 'corner' grip (main PR 41, made from our d0fbbf5) turns the phone 50 degrees in her palm and slides it 3.5 cm, so
# the hand holds its lower corner and the forearm comes up from below. DA_GRIP=read: the old hold (A/B only).
PH_GRIP = os.environ.get('DA_GRIP', 'corner')
MEMO = os.environ.get('DA_MEMO', '1') != '0'      # 0: every hold is worked out again (A/B only)

# the call (caseA): the phone's centre at his right ear, from the head bone, in the armature's rest space (x to his left, -y ahead);
# then the hand's turn, the elbow's aim from the wrist and the forearm's roll (degrees), in body space
EAR = Vector((-0.100, -0.045, 0.015)); EAR_ARM = ((-1.5708, 2.680, -0.149), Vector((0.219, -0.308, -0.785)), -45.0)
def _phone_to_ear(P):
    """human.phone_ear aims at a still head, but in the walk the head sways up to 5 cm: hold the phone where the ear is now. One arm
    for the whole call, the one limits.py finds for a calm frame: its search per frame made the elbow twitch 2-3 cm in single frames"""
    import limits
    arm = P['arm']; ph = P['ph']; R0 = arm.data.bones['head'].matrix_local; aim = human._arm_to; auto = limits.AUTO
    g = (human._grip_store() or {}).get('%s r ear' % P['root'].name)
    def to_head(P_, side, wrist, r3, elbow, free=None, roll=0.0):
        if free is None: return aim(P_, side, wrist, r3, elbow, free, roll)           # hold_phone's own step, before the ear
        if g: ph.location = Vector(g['loc'])                     # where the kept grip has it, also on the first frame posed
        C = P['body'].matrix_world.inverted() @ arm.matrix_world @ arm.pose.bones['head'].matrix @ R0.inverted() @ (R0.translation + EAR)
        r = Euler(EAR_ARM[0]).to_matrix(); w = C - r @ human._phone_off(P, side)
        limits.AUTO = False
        return aim(P_, side, w, r, w + EAR_ARM[1], None, EAR_ARM[2])
    human._arm_to = to_head
    try: human.phone_ear(P, 1.0)
    finally: human._arm_to = aim; limits.AUTO = auto

def _apply_hold(P):
    if acting.REC is not None:
        if P['_hold'][2] and not P.get('_card'): acting.mark_pov(P)
        return
    if acting.driven(P): return _hold_act(P)
    lift, reach, ear = P['_hold']
    key = (P.get('_M'), _now(), lift, reach, ear, bool(P.get('_card')), repr(P.get('tap')) if P.get('_card') else None)
    old = P.get('_held_old')
    if MEMO and old is not None and old[0] is key[0] and old[1:] == key[1:]: return      # the same hold on the same body, again in this frame (a shot asks up to four
    P['_held_old'] = key                                                                # times): a second search for her wrist finds the same arm, 1-2 s later
    if P.get('_card'):
        tp = P.get('tap')                                # (reader pad world point, k) set by the shot this frame
        if tp is not None and len(tp) > 2: return        # shots.kept_tap lays the card on the ring once a frame, after the last hold (each search costs 1-2 s)
        elif tp is not None: P['tap_reach'] = human.tap_card(P, tp[0], clamp(tp[1]))
        else:
            with human.kept_grip(P, 'r', 'card'): human.hold_card(P, clamp(lift / 0.35))     # resting at the waist, or shown (lift) to someone
        if tp is not None and clamp(tp[1]) > 0.2: _gaze(P, tp[0])      # her eyes on the reader as the card goes in
        return
    ph = P.pop('ph')       # human.py's phone helpers read P['ph'] as their own hand-parented phone; ours is an empty
    if P.get('hph') is not None: P['ph'] = P['hph']
    try:
        if ear:
            # the call wants the plain hold: phone_ear turns the phone a quarter turn in the hand from there. From our one-hand
            # hold (PH_GRIP, already turned) it ended up crosswise, the wrist gave way and the phone sat in his eye (26 Dec, caseA 58.27)
            human._phone_ear_turn(P, 'r', 0.0); human.phone_grip(P, 'read')
            with human.kept_grip(P, 'r', 'ear'): _phone_to_ear(P)      # one fit, kept (a fit per frame costs ~20 s now that the phone counts)
        else:
            if P.get('ph') is not None and P['ph'].get('afk_ear'): human._phone_ear_turn(P, 'r', 0.0); human.phone_grip(P, PH_GRIP)      # back from the ear
            with human.kept_grip(P, 'r', 'phone'):          # the kept fingers go back on after _low too
                human.hold_phone(P, lift, max(0.0, reach))
                if reach < 0:
                    _low(P, -reach / 0.4)                   # its grip() resets the fingers: fit them again
                    human._fit(P, 'r', P.get('ph'), 'phone')
    finally:
        P['ph'] = ph
    sync_phone(P)
    if not ear and reach >= 0 and lift >= 0.15:              # phone up to read: her eyes converge on the screen
        _gaze(P, human._body_mw(P) @ P['ph'].location, reading=True)

def phone_press(P, side='r'):
    """how deep (m) the skin of her hand goes into the phone she holds. The skin of the thumb moves 1-2 mm with the turn of
    the wrist while the bones of the kept grip stand still, so a pad that lies on the glass goes up to 1 mm into it: that is
    what a real pad does. A finger through the phone is several mm."""
    ph = P['hph']; hx, hy, hz = (d / 2 for d in ph.dimensions); dg = bpy.context.evaluated_depsgraph_get()
    e = P['skin'].evaluated_get(dg); me = e.to_mesh(); M = ph.matrix_world.inverted() @ e.matrix_world; deep = 0.0
    for v in me.vertices:
        q = M @ v.co
        if abs(q.x) < hx and abs(q.y) < hy and abs(q.z) < hz: deep = max(deep, min(hx - abs(q.x), hy - abs(q.y), hz - abs(q.z)))
    e.to_mesh_clear(); return deep

def from_hang(P, hold, k):
    """her arm k of the way (0..1) from hanging, where the phone hangs or as the performance swings it, to a hold with the card"""
    if acting.driven(P): acting.free_arm(P)
    else: _low(P, 1.0)
    acting.act.blend_to(P, 'r', hold, max(clamp(k), 1e-3), kf=1.0)

def _ss01(x): x = clamp(x); return x * x * (3 - 2 * x)

def _hold_act(P):
    """the same phone or card holds on a performing body (acting.py): the arm swings with the body while the phone hangs
    (reach -0.4) and comes over to the reading hold as the shot brings reach up to 0; the fingers hold it all the way"""
    lift, reach, ear = P['_hold']; act = acting.act; tp = P.get('tap') if P.get('_card') else None
    key = (_now(), lift, reach, ear, bool(P.get('_card')), repr(tp))
    if P.get('_held') == key: return                 # the same hold again in this frame
    acting.free_arm(P); P['_held'] = key
    if P.pop('_held_look', False): acting.free_head(P)      # pose_pawn holds as in the last frame first: its look at the phone goes with it (142.57 s: her head dipped for two frames)
    if P.get('_card'):
        def rest():
            with human.kept_grip(P, 'r', 'card'): human.hold_card(P, clamp(lift / 0.35))
        def tapping(): P['tap_reach'] = human.tap_card(P, tp[0])
        # the card comes up from the swinging arm itself, as the phone does: by way of the waist the arm sprang 15 cm in the
        # frame the card took the phone's place, and halfway to the ring the solver turned her elbow over (17 cm in a frame)
        if tp is None: from_hang(P, rest, 1.0 - clamp(-reach / 0.4)); return
        if len(tp) > 2: return                       # shots.kept_tap, see _apply_hold
        k = clamp(tp[1]); from_hang(P, tapping, k); _gaze(P, tp[0], k=k)
        return
    ph = P.pop('ph'); P['ph'] = P['hph'] if P.get('hph') is not None else ph; import limits; auto = limits.AUTO
    try:
        def hold():
            with human.kept_grip(P, 'r', 'phone'): human.hold_phone(P, lift, max(0.0, reach), look=False)
        k = 1.0 - clamp(-reach / 0.4)
        limits.AUTO = auto and k > 0.0      # a phone that hangs: only the fingers of this hold are used, so no search for its wrist (0.35 s a person and frame)
        with acting.body_head(P): act.blend_to(P, 'r', hold, max(k, 1e-3), kf=1.0)
    finally:
        P['ph'] = ph; limits.AUTO = auto
    sync_phone(P)
    P['_held_look'] = True; _gaze(P, human._body_mw(P) @ P['ph'].location, reading=True, k=k * _ss01((lift - 0.03) / 0.17))      # her eyes come down to it as it comes up (switched on at lift 0.15 the head sprang)

# living eyes (main PR 42): pose()/sit() already blink and dart every frame; where she looks at something real (her
# phone up to read, the reader as her card goes in) the eyes aim at it, converge and hold it while the head moves.
# DA_GAZE=0: no aimed gaze (A/B only).
GAZE = os.environ.get('DA_GAZE', '1') != '0'
def _gaze(P, point, reading=False, k=1.0):
    """k 0..1: how far the look has come (a performing body only; bring it up and down over ~0.4 s, a look switched on
    turned the head 15 cm at the nose in one frame). The last look of the frame counts."""
    if acting.REC is not None or k <= 0.02: return
    if acting.driven(P) and reading:
        # as she leans over to sit, the phone passes right under her eyes and "towards it" swings from one side to the other
        # (141.57 s: the nose 11 cm in a frame): the look stays a hand's breadth ahead of her
        acting.free_head(P); B = human._body_mw(P); v = B.inverted() @ Vector(point) - human.eye(P)
        v.x = 0.5 * (v.x + math.hypot(v.x, 0.24)); point = B @ (human.eye(P) + v)
    if acting.driven(P): acting.free_head(P); return acting.gaze_to(P, point, k)      # from the body's own head: the same look twice in a frame bent it twice
    if not (GAZE and P.get('human')) or P['root'].location.z < -50: return
    import face
    face.life(P, _now(), look_at=Vector(point), reading=reading, alive=EYES_ALIVE)

TAP = {'m_you': (-7.0, 15.0, -23.0), 'in_man': (-60.0, -35.0, -40.0)}      # figure name -> (roll, yaw, pitch) of the card at the ring, degrees off "fingers up, card flat on it"
TAP_ANY = (-30.0, 15.0, -40.0)            # everybody else. Found by trying them at the tap (23 Dec): the elbow stays down, the wrist in its range, and the
                                          # card's far edge meets the ring, as people do it; flat on the ring the elbow rose to the shoulder
def tap_flat(P, reader, normal, k=1.0, side='r', name='card'):
    """human.tap_card, but the card lies flat on the reader's face (normal = world direction out of the reader)
    instead of facing along the line from her shoulder: seen from behind her, the card no longer reads edge-on.
    A wrist can't always lay it quite flat: the kit's arm then keeps the wrist in range and lets go of the place, and the card
    ended up to 13 cm off, inside the reader (23 Dec). So the arm is asked again until the card really is on the ring, resting
    on its nearest edge, with its middle over the ring's."""
    if acting.REC is not None: return 0.0
    H = human; rest = P['rest']; sgn = 1 if side == 'l' else -1
    Bi = H._body_mw(P).inverted()
    rb = Bi @ Vector(reader); nb = (Bi.to_3x3() @ Vector(normal)).normalized()
    sh = H._torso(P, rest['upperarm_' + side])
    co = H._card_off(P, name); roll, yaw, pitch = (math.radians(q) for q in TAP.get(P['root'].name, TAP_ANY))
    up = Vector((0, 0, 1)); z1 = Matrix.Rotation(yaw, 3, up) @ Matrix.Rotation(pitch, 3, up.cross(nb).normalized()) @ (-nb)      # print side onto the reader's face
    y1 = Matrix.Rotation(roll, 3, z1) @ (up - z1 * up.dot(z1)).normalized()
    r1 = H._hand_r(P, name, H._frame(y1, z1)); size = P[name].dimensions
    H.hold_card(P, 0.0, side=side, name=name)
    T = P['T']; hd = T['hd_' + side]
    r0 = hd.rotation_euler.to_matrix(); w0 = hd.location.copy(); C0 = w0 + r0 @ co
    u = H._ss(k); r3 = H._mix_r(r0, r1, u); C1 = rb + nb * 0.02; W = C0.lerp(C1, u) - r3 @ co
    for i in range(4):
        H._arm_to(P, side, W, r3, Vector((-0.2, sgn * 0.6, sh.z - 0.5)))
        if i == 3: break
        m = Bi @ P[name].matrix_world; q = m.to_3x3(); c = m.translation
        v = Vector((0, 0, 0))                                    # from the card's middle to its corner nearest the ring
        for a_, s_ in (((1, 0, 0), size.x), ((0, 1, 0), size.y)): w = q @ Vector(a_); v -= w * math.copysign(s_ / 2, w.dot(nb))
        edge = -v.dot(nb); flat = v + nb * edge                  # the ring's glass is a dome: most of the way that corner goes to its top, where it touches
        W = W + (C0.lerp(rb + nb * (edge - 0.001) - flat * 0.7, u) - c) * u
    H._grip_card(P, side, name)
    H._fit(P, side, P[name], 'show')
    return (rb - sh).length

_phone_state0 = lkit.phone_state
GLOW_K = 0.05          # the pawn phone's glow light was sized for a 0.4 m phone at arm's length; a real phone is
def phone_state(P, key, glow=None, t=0.0):     # 2.5 x smaller and 0.4 m from the face: same look at 5 % of the power
    _phone_state0(P, key, glow, t)
    if P.get('human') and 'plight' in P: P['plight'].data.energy *= GLOW_K

def card_in_hand(P, on):
    """the Basiskort instead of the phone (by scale only)"""
    tiny = (1e-4, 1e-4, 1e-4)
    P['_card'] = bool(on)
    P['card'].scale = (1, 1, 1) if on else tiny
    P['ph'].scale = tiny if on else (1, 1, 1)
    if P['root'].location.z > -50: _apply_hold(P)      # parked (shots.park_all every frame): the next pose_pawn holds it

# ---------- the bus seen from outside ----------
def window_people(B):
    """23 Dec: the kit bus has a ball on a box behind every other window (game pieces, seen close at 0:20). Real people's
    outlines take their place: seated cast members in profile, silhouettes.json (metres ahead of the seat, metres over it)"""
    if not ON: return
    pts = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'silhouettes.json'))); old = [o for o in B['body'].children if o.name.split('.')[0] in ('b_sil', 'b_sil2')]
    for o in old: o.hide_render = o.hide_viewport = True
    for i, (sy, x) in enumerate((sy, x) for sy in (-1, 1) for x in (-2.9, -1.9, 0.85, 1.65)):
        q = pts[(i * 2 + (i > 3)) % len(pts)]; me = bpy.data.meshes.new('b_who')
        me.from_pydata([(p[0], 0.0, p[1] - 0.05) for p in q], [], [list(range(len(q)))]); me.materials.append(M['dark'])
        o = bpy.data.objects.new('b_who', me); old[0].users_collection[0].objects.link(o); o.parent = B['body']; o.location = (x, sy * 1.228, 1.42)

# ---------- inspectors, seated extras ----------
_dress0 = kit.dress_inspector
def dress_inspector(P, kind='bus'):
    if not P.get('human'): return _dress0(P)
    human.dress_inspector(P, kind)

def scanner(P, k=0.0, up=0.45, look_k=None):
    """the inspector's handheld terminal in his right hand (the kit's, props.upgrade_scanner's model): k 0 = carried at the
    waist, 1 = up in front of him while he types the note, head and eyes on its screen. Call after pose_pawn."""
    if P.get('scanner') is None or P['root'].location.z < -50 or acting.REC is not None: return
    with human.kept_grip(P, P.get('scanner_side', 'r'), 'scanner'): human.hold_scanner(P, up * k)      # one grip, kept: fitted every frame his thumb went 8 mm to and fro (dead6, 213.4 s)
    lk = k if look_k is None else look_k
    if acting.driven(P): _gaze(P, human._body_mw(P) @ (P['T']['hd_r'].location + Vector((0.05, 0.0, 0.05))), reading=True, k=lk)      # one look, coming and going with lk
    elif lk > 0.0:
        human.look(P, math.radians(30.0 * lk), math.radians(-7.0 * lk))
        if lk > 0.5: _gaze(P, human._body_mw(P) @ (P['T']['hd_r'].location + Vector((0.05, 0.0, 0.05))), reading=True)

EXTRA = []        # people not in shots.FIGS (seated extras, the driver): the check run looks at them too
def build_pawn(name, m, scarf=False, phone=False, h=1.0):
    """the seated extras (a short pawn on a seat): real people sitting, each a different person"""
    if not ON: return kit.build_pawn(name, m, scarf, phone, h)
    L = SEATED.get(name, SEATED['ex_in']); i = _seat_i.get(name, 0); _seat_i[name] = i + 1
    ch = L[i % len(L)]
    P = person(name, m, char=ch, tints=SEAT_TINT.get(ch, {}))
    P['seated'] = True
    EXTRA.append(P)
    return P

def driver(I, shake):
    """the bus driver at the wheel: the pawn driver set_bus_inside makes is parked, a real driver sits instead"""
    if not ON: return None
    I['driver']['root'].location = (0, 0, -100)
    P = person('driver_h', M['pE'], char='driver', tints={'polo': '#1f2b3d'})
    P['root'].parent = shake; P['seated'] = True; P['floor_z'] = 0.45
    x = 3.30
    for _ in range(4):        # back him up until knees and shoes are clear of the dash and the front wall (clip check)
        human.sit(P, Vector((x, 0.65, 0.87)), 0.0, 0.0, 0.45, hands='keep')
        bpy.context.view_layer.update()
        over = _driver_over(P, shake)
        if over <= 0.0: break
        x -= over + 0.01
    for o in shake.children:          # his seat comes back with him
        if o.name.startswith('cab_seat'): o.location.x = x + 0.05
    wheel = shake.matrix_world @ Vector((3.58, 0.65, 1.27))        # just behind and above the dash's back edge
    bpy.context.view_layer.update()
    human.hands_on(P, wheel, 0.34)
    _driver_seat(P, shake)
    I['driver_h'] = P; EXTRA.append(P)
    return P

def _driver_seat(P, shake):
    """23 Dec: the kit's driver sits on a blue drum. A driver's seat instead: foot, cushion and a back that follows his own
    back (it has only the few cm between him and the cab wall, x 2.99)"""
    old = next((o for o in shake.children if o.name.startswith('cab_seat')), None)
    if old is None: return
    dg = bpy.context.evaluated_depsgraph_get(); mi = shake.matrix_world.inverted(); xs = []
    for o in P['own']:
        if o.type != 'MESH' or human._kind(o) != 'garment': continue
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = mi @ e.matrix_world
        xs += [q.x for q in (mw @ v.co for v in me.vertices) if 1.0 < q.z < 1.35 and abs(q.y - 0.65) < 0.2]
        e.to_mesh_clear()
    x = old.location.x; b1 = min(min(xs) if xs else x - 0.15, x - 0.1) - 0.006; b0 = max(2.99, b1 - 0.09)
    old.hide_render = old.hide_viewport = True; old.name = 'old_cab_seat'
    box('cab_seat_foot', (0.22, 0.22, 0.32), (x, 0.65, 0.61), M['dark'], shake, bevel=0.03)
    box('cab_seat_pan', (0.44, 0.48, 0.10), (x + 0.02, 0.65, 0.81), M['seat'], shake, bevel=0.04)
    if b1 - b0 > 0.02: box('cab_seat_back', (b1 - b0, 0.46, 0.66), ((b0 + b1) / 2, 0.65, 1.19), M['seat'], shake, bevel=min(0.03, (b1 - b0) * 0.45))
    print('DRIVER seat back %.3f-%.3f, seat %.2f' % (b0, b1, x))

def _driver_over(P, shake):
    """how far (m, bus x) the seated driver's legs reach into the dash (x > 3.69 at z 0.68-1.22) or the front wall
    (x > 3.88); <= 0 when clear"""
    dg = bpy.context.evaluated_depsgraph_get(); inv = shake.matrix_world.inverted(); over = -1.0
    for o in P['col'].all_objects if 'col' in P else []:
        if o.type != 'MESH' or o.hide_render: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = inv @ o.matrix_world
        for v in me.vertices:
            c = mw @ v.co
            if 0.15 < c.y < 1.15:
                if 0.68 < c.z < 1.22: over = max(over, c.x - 3.69)
                if c.z < 1.20: over = max(over, c.x - 3.88)
        ev.to_mesh_clear()
    return over

def slim(P, k=0.78):
    if P.get('human'): return
    return lkit.slim(P, k)

def pov_self(P, on):
    """her point of view: her own head (skin, hair, eyes, brows) hidden; neck, arms, hands and phone stay"""
    human.hide_head(P, on)
