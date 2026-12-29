# reels/26-boernebillet/blender/shots.py: Reel 26 "Børnebilletten" (Movia bus, 1.000 kr. + 100 kr., decision 25-0345)
# as Blender plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl figures, Megascans
# pavement). Rebuilt 10 Dec 2026 with the method of that day (Mads: every video waiting for his yes is rebuilt in
# Blender): the approved script and the one Isabella take are kept; everything you see is new.
#
# ONE PICTURE (Mads 8 Dec 2026, NOTES row 26): the paper ticket "1 BARN" is in frame one and comes back at every beat:
# it prints at the driver's machine, it is held up at the check and turns red, it lies at the centre of the desk while
# the days run out, it lies in the middle of the board's table and gets the stamp, and the tip is you reading it.
#
# The clock is the voice timeline (../remotion/src/timeline.json: shots, cues, word times). Render ids are the spoken
# shots; the CAMERA timeline (CAMS, pipeline3d/blender/cam.py presets) is separate: one camera shot per place, one
# move per shot, cuts only where place or time change, every cut made by the camera (blur bridge, through a surface).
# Papers and screens are tex/*.png (tools/make_tex.py). Remotion draws captions, chips, tag and end card on top.
# Built on the long-video kit (pipeline3d/longform/lkit.py): Mads's hand (hand.py v2.1), the bus interior with the
# driver, the street bus with real doorways, the dark desk, token figures, and its checks (check, clip, motion, seqmb).
#   python shots.py -- list
#   ~/bpyenv/bin/python shots.py -- still 30 16 hook@1.5 driver@7.0          (cloud)
#   ~/bpyenv/bin/python shots.py -- camcheck                                  (the camera rules, no rendering)
#   blender -b --python shots.py -- seqmb 100 256 all                         (PC final; look=1 mega=1 by default)
import os, sys, json, math
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, _D)         # Blender on the PC doesn't look in this folder by itself
import subs; subs.load()      # before lkit: counts enough blur steps when a surface fills the picture or a limb moves fast (24 Dec)
from lkit import *
import lkit, hand
from mathutils import Matrix
import cam as CK
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props'))
import human, waist, skinfill, busout
HERE = _D
for k_, v_ in dict(look=1, city=0.0, mega=1, hum=1).items(): kit.K.setdefault(k_, v_)
HUM = int(kit.K['hum'])          # real people (Mads picked them 10 Dec 2026, pipeline3d/humans); hum=0 = the old pawns
TNOW = [0.0]

# ---------- the clock ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=26)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
LN = {l['key']: (l['start'], l['end']) for l in _T['lines']}
TINY = (1e-4, 1e-4, 1e-4)
def V3(*a): return Vector(a)

# ---------- places ----------
# street (kit, origin): the bus stops with its front door at x = 2.85; you wait on the pavement and step up into it
STOP_W = Vector((2.85, -4.45, 0.15)); KERB = Vector((2.85, -3.45, 0.15)); INBUS = Vector((2.85, -2.35, 0.15))
# bus interior (lkit set_bus_inside at BO): floor top z 0.45, front +x, the driver's cab at x 2.95-3.4 on the far
# side (+y), the near side (-y) is the doorway side and is invisible to the camera (cameras stand outside the shell)
SEATS_IN = os.environ.get('R26_SEATS', '1') != '0'      # modelled seats inside the bus too (Mads: yes, 29 Dec 2026)
FL = 0.45
def IB(x, y, z): return BO + Vector((x, y, z))
CASH = Vector((3.45, -0.5, FL))            # you at the driver (bus 1 and the tip)
DRV_SEAT = Vector((3.24, 0.65, FL + 0.43))     # the driver's cushion (bus-local), the wheel in front of him
DRV_WHEEL = Vector((3.6, 0.67, 1.3))
MACH = Vector((3.42, 0.2, 1.52 if HUM else 1.0))   # the driver's ticket machine on its post, screen and slot towards you (-y); 1.07 m above the floor for real people
AISLE2 = Vector((0.15, -0.22, FL))         # you in bus 2, in the aisle by the middle door
INSP2 = Vector((1.32, -0.16, FL))          # where the inspector stops, facing you
DOOR2 = Vector((-0.26, -1.15, FL))         # the middle doorway of bus 2
# desk (DO): the slip, the ticket, 25 day tiles
D_SLIP = Vector((-0.2, 0.17, 0.004)); D_TICK = Vector((0.24, 0.12, 0.006))
# the board (CO): a long table with five figures behind it and the ticket in the middle
B_TOP = 0.76; B_TICK = Vector((0.0, -0.22, B_TOP + 0.004))
TK_W, TK_H, TK_T = 0.13, 0.235, 0.004      # the ticket as held (texture 420 x 760)

FIGS = []
# The hand that holds a paper ticket (Mads 10 Dec 2026: "make the hand better fitted for the actual ticket, and not a
# phone"). Mads's phone hand wraps four fingers round the phone's edge; on a 4 mm paper ticket that read as a stack of
# sausages. This is a pinch: the hand sits under the ticket's lower corner on his right (-y), the thumb pad lies on the
# printed front (-x) over the bottom corner, the index finger runs up the back (+x) behind it, and the other three
# fingers curl into a loose fist below the bottom edge. Same skin, slimmer fingers (radius 13-15 mm instead of 20).
# Ticket frame = the phone frame (x thickness, front -x; y width, +y = his left; z height, bottom edge at -TK_H/2).
# The wrist sits where the phone hand's did (just below, a little behind), so lkit.pose_arm's poses still fit.
PH_GRIP_Y = -0.032                                   # the pinch line (index + thumb), towards his right-hand corner
PH_COIN = Vector((0.0, PH_GRIP_Y - 0.004, -0.092))   # the coins sit in the same pinch before he pays
def paper_hand(name, ph, mat):
    zb = -TK_H / 2; ft = TK_T / 2                     # bottom edge, half thickness
    y0 = PH_GRIP_Y
    nm = {'palm': name + '_hand', 'finger': name + '_fng', 'wrist': name + '_fngW', 'thumb': name + '_fngT'}
    objs = []
    def chain_(pts, rr, tag):
        pts = [Vector(p) for p in pts]
        for p, r in zip(pts, rr): objs.append(sph(nm[tag], r, p, mat, ph))
        for i in range(len(pts) - 1):
            c = cyl(nm[tag], rr[i], 1.0, (0, 0, 0), mat, ph, verts=14, r2=rr[i + 1]); hand.place(c, pts[i], pts[i + 1]); objs.append(c)
    # the back of the hand: a rounded block below the bottom edge, a little behind the ticket's plane
    pc = Vector((0.014, y0 + 0.036, zb - 0.068)); ps = (0.04, 0.094, 0.086)
    objs.append(box(nm['palm'], ps, pc, mat, ph, bevel=0.017))
    kz = zb - 0.0205                                  # knuckle line: 20 mm under the bottom edge
    # index: up the back of the ticket, gently bent, tip ~5 cm above the bottom edge
    chain_([(0.021, y0, kz), (0.0185, y0, zb + 0.008), (0.0168, y0 + 0.002, zb + 0.036), (0.0165, y0 + 0.005, zb + 0.056)],
           [0.0145, 0.0138, 0.013, 0.0118], 'finger')
    # middle, ring, little: curled under, the nails towards him (a loose fist)
    for i, (dy, k) in enumerate([(0.0275, 1.0), (0.053, 0.95), (0.076, 0.82)]):
        y = y0 + dy; r = 0.0142 * k
        chain_([(0.022, y, kz - 0.002 * i), (-0.009, y, kz - 0.006 - 0.002 * i), (-0.02, y, kz - 0.033 * k), (-0.008, y, kz - 0.047 * k)],
               [r, r * 0.95, r * 0.88, r * 0.8], 'finger')
    # thumb: from the side of the fist on his right, round under the corner and up onto the printed front
    chain_([(0.006, y0 - 0.02, zb - 0.052), (-0.0165, y0 - 0.019, zb - 0.024), (-0.0205, y0 - 0.012, zb + 0.004), (-0.0195, y0 - 0.004, zb + 0.027)],
           [0.0175, 0.0158, 0.0146, 0.0132], 'thumb')
    # wrist + heel of the hand
    wl = Vector((0.016, y0 + 0.034, zb - 0.135))
    objs.append(sph(nm['wrist'], hand.HAND['wrR'], wl, mat, ph))
    c = cyl(nm['wrist'], 0.03, 1.0, (0, 0, 0), mat, ph, verts=14, r2=0.034); hand.place(c, wl, pc + Vector((0, 0, -0.02))); objs.append(c)
    return objs, wl
def fig_ticket(name, m, scarf=False, h=1.0):
    """an lkit figure whose hand (Mads's hand, hand.py v2.1) holds a paper ticket instead of a phone. The ticket card
    keeps the phone's name ph_body, so the clip check tests the hand, fingers and forearm against it."""
    P = build_pawn(name, m, scarf=scarf, phone=False, h=h); P['h'] = h
    body = P['body']; (loc, rot) = hand.POSES['rest']
    ph = empty(name + '_ph', (loc[0], loc[1], loc[2] * h), body); P['ph'] = ph
    P['card'] = box('ph_body', (TK_T, TK_W, TK_H), (0, 0, 0), M['paper'], ph, bevel=0.0008)
    P['screen'] = img_plane(name + '_tk', TK_W * 0.985, TK_H * 0.985, 'ticket.barn', ph, (-TK_T / 2 - 0.0006, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=0.55)
    P['plight'] = light(name + '_pl', 'POINT', (-0.14, 0, 0.0), 0, (1.0, 0.3, 0.2), ph, shadow=False, shadow_soft_size=0.05)
    try: P['plight'].visible_glossy = False
    except Exception: pass
    # coins in the same hand before he pays
    P['coins'] = [cyl(name + '_coin%d' % i, 0.024, 0.006, tuple(PH_COIN + Vector((-0.0025 + 0.0025 * i, 0.007 * i, 0.011 * i))), M['coin'], ph, rot=(0, math.radians(90), 0), verts=24) for i in range(3)]
    H = hand.HAND; am = m
    P['shd'] = sph(name + '_shd_arm', H['upR'], (0.02, H['shY'], H['shZ'] * h), am, body)
    P['arm'] = cyl(name + '_arm', H['upR'], 1.0, (0, 0, 0), am, body, verts=16, r2=H['upR'] * 0.92)
    P['elb'] = sph(name + '_elb_fore', H['upR'] * 0.92, (0, 0, 0), am, body)
    P['fore'] = cyl(name + '_fore', H['foR'], 1.0, (0, 0, 0), am, body, verts=16, r2=H['wrR'])
    objs, wrist = paper_hand(name, ph, M['skin'])
    P['hand'] = objs[0]; P['hand_wrist'] = wrist
    P['mesh'] += [P['shd'], P['arm'], P['elb'], P['fore']] + objs
    FIGS.append(P); pose_arm(P)
    return P
def ticket_vis(P, on, key='ticket.barn', coins=False):
    """show the ticket in the hand (by scale only: nothing but transforms change while rendering)"""
    L = LAYERS.get(P['screen'].name, {P['screen']['tex']: P['screen']})
    for k, o in L.items(): o.scale = (1, 1, 1) if (on and k == key) else TINY
    P['screen']['cur'] = key if on else None
    P['card'].scale = (1, 1, 1) if on else TINY
    for c in P['coins']: c.scale = (1, 1, 1) if coins else TINY
def fig(name, m, h=1.0):
    P = build_pawn(name, m, h=h); FIGS.append(P); return P

# ---------- real people (pipeline3d/humans, Mads 10 Dec 2026) ----------
# The boy holds the ticket in a pinch on the real hand, the same grip Mads approved on the vinyl hand: thumb pad on the
# printed front, index finger behind, the other three curled. The finger pose is fixed (PINCH); the ticket's place in
# the hand is measured from the posed finger pads when he is built, so any cast member's hand fits. In a real hand
# the ticket is a long receipt, 70 % of the vinyl-world size (9.1 x 16.5 cm).
BOY = os.environ.get('R26_BOY', 'teen_m')    # the 16-year-old (figures thread cast, 637ebf6)
PINCH = dict(index=(25, 44, 30), middle=(70, 90, 60), ring=(80, 95, 60), pinky=(85, 95, 60), thumb=(0, 0, 0))
TK_S = 0.7
def pinch_fingers(P, side='r'):
    al = getattr(human, 'ALIVE', 0.0); human.ALIVE = 0.0      # the pinch on the paper holds still (living fingers elsewhere)
    try:
        for f, angs in PINCH.items():
            for j, a in enumerate(angs): human._curl(P, '%s_0%d_%s' % (f, j + 1, side), math.radians(a), side)
    finally: human.ALIVE = al
def pinch_frame(P):
    """the ticket's centre frame in the right hand bone's frame (armature space, at the bone head)"""
    pb = P['arm'].pose.bones
    pinch_fingers(P); bpy.context.view_layer.update()
    Hi = pb['hand_r'].matrix.inverted()
    lp = lambda b, k: (Hi @ pb[b].head).lerp(Hi @ pb[b].tail, k)
    tp = lp('thumb_03_r', 0.7); ip = lp('index_03_r', 0.6)
    n = (ip - tp).normalized(); mid = (tp + ip) / 2                 # ticket +x: from the thumb (front) to the index (back)
    up = mid - Vector((0, 0.07, 0)); up = (up - n * up.dot(n)).normalized()
    side = up.cross(n)
    W, H = TK_W * TK_S, TK_H * TK_S
    G = Matrix((n, side, up)).transposed().to_4x4(); G.translation = mid + up * (H / 2 - 0.018) - side * (W / 2 - 0.03)
    return G
# The inspector holds the slip in the same pinch, on the left hand (28 Dec 2026, the PC's test pictures: the kit's card grip left the thumb
# behind the paper). Thumb behind, index finger in front on the empty lower corner, so every line of the print stays readable.
SLIP_IN = (0.022, 0.016); SLIP_TURN = -25.0      # pinch point: metres in from the edges; degrees the slip is turned in the hand
def slip_pinch(Q):
    pb = Q['arm'].pose.bones; pinch_fingers(Q, 'l'); bpy.context.view_layer.update()
    Hi = pb['hand_l'].matrix.inverted(); lp = lambda b, k: (Hi @ pb[b].head).lerp(Hi @ pb[b].tail, k)
    tp = lp('thumb_03_l', 0.7); ip = lp('index_03_l', 0.6); n = (ip - tp).normalized(); mid = (tp + ip) / 2      # print side (+z): away from the holder, towards the index finger
    up = mid - Vector((0, 0.07, 0)); up = (up - n * up.dot(n)).normalized(); up = Matrix.Rotation(math.radians(SLIP_TURN), 3, n) @ up
    G = Matrix((up.cross(n), up, n)).transposed().to_4x4(); G.translation = mid - up.cross(n) * (SLIP_SZ[0] / 2 - SLIP_IN[0]) + up * (SLIP_SZ[1] / 2 - SLIP_IN[1])
    Q['slip'].matrix_basis = Matrix.Translation((0, -Q['arm'].data.bones['hand_l'].length, 0)) @ G
def slip_hold(Q, lift):
    """lift 0: the slip in front of the waist, tipped away the way one reads a paper; lift 1: held up between them, print to the boy.
    Between the two the hand keeps pointing up along the forearm, so the wrist never turns over."""
    sh = human._torso(Q, Q['rest']['upperarm_l']); u = human._ss(lift); a = math.radians(SLIP_AIM); d = Vector((math.cos(a), math.sin(a), 0))
    C1 = sh + Vector((0.14, 0, -0.16 + SLIP_H)) + d * (0.30 * SLIP_REACH) * (Q['leg'] / 0.9) + Vector(SLIP_AT)
    C0 = sh + Vector((0.31, -0.07, -0.33))
    R = human._mix_r(human._frame(Vector((0, 0, 1)), Vector((0.5, 0.13, -0.85))), human._frame(Vector((0, 0, 1)) - d * 0.2, d), u)
    C = C0.lerp(C1, u); r3 = human._hand_r(Q, 'slip', R)
    human._arm_to(Q, 'l', C - r3 @ human._card_off(Q, 'slip'), r3, Vector((-0.3 + 0.2 * u, 0.55, sh.z - 0.55)), free=(R.col[2].copy(), C, 30.0))
    pinch_fingers(Q, 'l'); Q.setdefault('held', {})['l'] = ([Q['slip']], 'show')
PH_COIN_H = Vector((0.0, TK_W / 2 - 0.03 / TK_S, -TK_H / 2 + 0.018 / TK_S))   # the pinch point in the ticket frame
def fig_ticket_h(name, char, tints=None):
    P = human.build(name, char, 'real', tints or {}); skinfill.fill(P); human.tune_poles(P); P['h'] = 1.0
    P['G'] = pinch_frame(P)
    arm = P['arm']; L = arm.data.bones['hand_r'].length
    ph = empty(name + '_ph', (0, 0, 0), None); ph.parent = arm; ph.parent_type = 'BONE'; ph.parent_bone = 'hand_r'
    ph.matrix_basis = Matrix.Translation((0, -L, 0)) @ P['G'] @ Matrix.Scale(TK_S, 4); P['ph'] = ph
    P['card'] = box('ph_body', (TK_T, TK_W, TK_H), (0, 0, 0), M['paper'], ph, bevel=0.0008)
    P['screen'] = img_plane(name + '_tk', TK_W * 0.985, TK_H * 0.985, 'ticket.barn', ph, (-TK_T / 2 - 0.0006, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=0.55)
    P['plight'] = light(name + '_pl', 'POINT', (-0.14, 0, 0.0), 0, (1.0, 0.3, 0.2), ph, shadow=False, shadow_soft_size=0.05)
    try: P['plight'].visible_glossy = False
    except Exception: pass
    P['coins'] = [cyl(name + '_coin%d' % i, 0.024, 0.006, tuple(PH_COIN_H + Vector((-0.0025 + 0.0025 * i, -0.01 * i, 0.012 * i))), M['coin'], ph, rot=(0, math.radians(90), 0), verts=24) for i in range(3)]
    FIGS.append(P)
    return P
def ground_street(x, y):
    """world floor height at the stop: pavement 0.15, the bus's door step, the bus floor"""
    if HUM: return busout.FLOOR if y > -3.2 else 0.15        # one step up from the kerb into the low-floor bus
    return 0.47 if y > -3.2 else (0.35 if y > -3.46 else 0.15)
def ground_bus2(x, y):
    """bus 2's middle door (bus-local y): outside 0.25, the step, the floor"""
    yl = y - BO.y
    return FL if yl > -1.2 else (FL - 0.1 if yl > -1.45 else FL - 0.2)
def fig_h(name, char, tints=None):
    P = human.build(name, char, 'real', tints or {}); skinfill.fill(P); human.tune_poles(P); P['h'] = 1.0; FIGS.append(P); return P
HOLD = dict(roll=0.0, tilt=0.0, ex=-0.25, ey=-0.55, ez=-0.5)
# seen from behind (bus 2) the resting elbow lay in front of his back, shirt on shirt, and the arm read as a stump (the PC's test picture,
# 28 Dec 2026): there the hand rests further out and the elbow hangs beside the body, outside its outline
HOLD_OUT = dict(dx=0.12, dy=-0.2, ex=0.0, ey=-0.9, ez=-0.3)
# The wrist fix (limits.fix_wrist, PR 27) searches ~200 arm poses whenever a wrist is past its range: ~5 s per hand per
# frame. Within one shot a person's hold barely changes, so the first frame's answer (elbow turn, forearm roll, pull,
# spin) is kept for the rest of that shot and only the cheap final clamp runs per frame. Same result every run (the
# first frame of a shot is solved the same way), and no frame-to-frame jumps between search answers.
import limits as _lim
_fix0 = _lim.fix_wrist
_FIXC = {}
_FIXF = os.path.join(HERE, 'wristfix.json')        # made in the cloud (`-- wristfix`), so the PC never searches and every
if os.path.exists(_FIXF) and not os.environ.get('R26_FIXNEW'):      # run gives the same arms whatever frame it starts on
    _FIXC = {tuple(k.split('|')): tuple(v) for k, v in json.load(open(_FIXF)).items()}
def _fix_cached(P, side, free=None, report=False):
    if not _lim.AUTO: return None
    T = P['T']; pb = P['arm'].pose.bones
    if pb['lowerarm_' + side].constraints['IK'].influence < 0.5 or pb['hand_' + side].constraints['Copy Rotation'].influence < 0.5:
        return None
    key = (P['arm'].name, side, str(kit.shot_at(TL['shot_list'], TNOW[0])[0]))
    lift = P.get('_lift_' + side)      # a hand that raises a held slip: one answer at rest, one held up, blended by the lift
    if lift is not None:
        kr, ku = key + ('rest',), key + ('up',); key = kr if lift < 0.5 else ku
    if key not in _FIXC:
        P.setdefault('wrist_fix', {}).pop(side, None)
        r = _fix0(P, side, free, report)
        _FIXC[key] = P['wrist_fix'].get(side, (0.0, 0.0, 0.0, 0.0, 0.0))[:4]      # nothing stored = it was already in range
        return r
    pb['lowerarm_' + side].rotation_mode = 'QUATERNION'; bpy.context.view_layer.update()
    if _lim.wrist_over(P, side) <= 0.5: return None
    hd = T['hd_' + side]; el = T['el_' + side]
    sh = P['rest']['upperarm_' + side].copy(); wr = hd.location.copy()
    axis = wr - sh; axis = axis.normalized() if axis.length > 1e-6 else None
    P['_jl'] = dict(sh=sh, e0=el.location.copy(), axis=axis, w0=wr, r0=hd.rotation_euler.to_matrix(),
                    free=(Vector(free[0]).normalized(), Vector(free[1]), free[2]) if free else None)
    if lift is not None and kr in _FIXC and ku in _FIXC:
        k = lift * lift * (3 - 2 * lift)
        _lim._apply(P, side, tuple(float(a) + (float(b) - float(a)) * k for a, b in zip(_FIXC[kr], _FIXC[ku])))
    else:
        _lim._apply(P, side, tuple(float(v) for v in _FIXC[key]))
    for _ in range(2):
        q = _lim._clamped_dev(P, side)
        if q is None: break
        _lim._set_hand_world(P, side, q); bpy.context.view_layer.update()
    return None
_lim.fix_wrist = _fix_cached
def gaze(P, t, at=None, reading=False, blinks=()):
    """living eyes (figures PR 42, face.life): after the holds, the eyes aim at a REAL point (the tray, the driver's
    face, the ticket, the inspector) and hold it while the head moves; blinks and small darts stay alive"""
    if not P.get('human') or not getattr(human, 'FACE', False): return
    import face as _face
    if at is not None: at = Vector(at)
    _face.life(P, t, look_at=at, reading=reading, blinks=blinks)
def eyes_at(P):
    bpy.context.view_layer.update(); return human.eye_world(P)
def ticket_at(P):
    bpy.context.view_layer.update(); return P['card'].matrix_world.translation.copy()
def soft_reach(P, side, w, start=0.86, full=0.985):
    """a hand target near or past arm's length (body space) is eased in, so the arm never locks straight. A locked arm that starts to bend
    throws its elbow 7 cm in one frame (the coins and back, 6.83 and 7.53 s: the PC's motion check, 28 Dec 2026)"""
    B = P['arm'].data.bones; L = B['upperarm_' + side].length + B['lowerarm_' + side].length
    sh = human._torso(P, P['rest']['upperarm_' + side]); d = w - sh; a, b = start * L, full * L
    if d.length <= a: return w
    return sh + d.normalized() * (a + (b - a) * (1 - math.exp(-(d.length - a) / (b - a))))
def hum_hold(P, reach=0.0, lift=0.0, at=None, out=0.0):
    """the right hand holds the ticket up in front of him, its printed front towards his eyes (lift raises it to read,
    reach pushes it out to show it; at = a world point the pinch goes to as reach grows: the machine's tray or slot);
    the hand target is solved from the ticket's place in the pinch"""
    T = P['T']; e = human.eye(P); sh = P['rest']['upperarm_r']
    O = HOLD_OUT; C = Vector((0.30 + 0.17 * reach + O['dx'] * out, -0.08 + 0.03 * reach + O['dy'] * out, e.z - 0.40 + 0.2 * lift - 0.04 * reach))
    x = (C - e).normalized()
    z = Vector((0, 0, 1)); z = (z - x * z.dot(x)).normalized(); y = z.cross(x)
    Rm = Matrix((x, y, z)).transposed() @ Matrix.Rotation(math.radians(HOLD['roll']), 3, 'X') @ Matrix.Rotation(math.radians(HOLD['tilt']), 3, 'Y')
    x, y, z = Rm.col[0].copy(), Rm.col[1].copy(), Rm.col[2].copy()     # spun in its own plane / tipped back: a natural wrist
    if at is not None:
        af = P['root'].matrix_world.inverted() @ Vector(at)                 # the world point in his own frame
        pin = PH_COIN_H * TK_S                                              # the pinch, from the ticket's centre
        C = C.lerp(af - (y * pin.y + z * pin.z), reach)
    Tc = Matrix((x, y, z)).transposed().to_4x4(); Tc.translation = C
    Hf = Tc @ P['G'].inverted()
    if at is not None: Hf.translation = soft_reach(P, 'r', Hf.translation)
    # the wrist stays human (limits.fix_wrist, PR 27): it may drop the elbow, roll the forearm, bring the hand in, and
    # spin the ticket in its own plane (still readable) to get there
    human._arm_to(P, 'r', Hf.translation, Hf.to_3x3(), Vector((HOLD['ex'], HOLD['ey'], sh.z + HOLD['ez'])).lerp(Vector((O['ex'], O['ey'], sh.z + O['ez'])), out), free=None if at is not None else (x, C, 30.0))   # reaching to the tray / slot the ticket keeps its turn
    pinch_fingers(P)
_pose_arm_k = pose_arm
def pose_arm(P, reach=0.0, lift=0.0, side=-1, ear=False, at=None, out=0.0):
    if P.get('human'): return hum_hold(P, reach, lift, at, out)
    return _pose_arm_k(P, reach, lift, side, ear)
_pose_pawn_k = pose_pawn
def pose_pawn(P, loc, face=0.0, bob=0.0, tilt=0.0, vis=1.0, squash=0.0, walk_k=0.0, dist=None, arms='still', ground=None, idle=None):
    """a pawn as before; a person stands (walk_k 0) or walks (walk_k > 0, dist = metres walked so far; ground =
    f(x, y) -> floor z under the feet, for the bus door steps; idle = the standing weight shift, PR 42, 0..1)"""
    if not P.get('human'): return _pose_pawn_k(P, loc, face, bob, tilt, vis, squash)
    human.pose(P, Vector(loc), face, TNOW[0], walk_k, dist=dist, arms=arms, vis=vis, ground=ground, idle=idle)
def hwalk(P, path, t, t0, speed=1.25, face0=None, bob_k=1.0):
    """walk a figure along path (lkit.walk); a person gets the motion-capture gait locked to the distance walked"""
    loc, face, bob, tilt, mv = walk(path, t, t0, speed, face0=face0)
    if not P.get('human'):
        return loc, face, bob, tilt, mv
    k = clamp(tilt / 0.035)
    d = 0.0; prev = Vector(path[0]); n = int(max(0.0, min(t, t0 + 30) - t0) * 60)
    for i in range(1, n + 1):
        p = walk(path, t0 + i / 60.0, t0, speed, face0=face0)[0]; d += (p - prev).length; prev = p
    return loc, face, k, d, mv

def alpha_mat(key, strength=1.0):
    name = 'ta_%s_%.2f' % (key, strength)
    if name in IMG: return IMG[name]
    img = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], bs.inputs['Base Color']); nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color'])
    nt.links.new(ti.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Emission Strength'].default_value = strength; bs.inputs['Roughness'].default_value = 0.4
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    IMG[name] = m; return m
def decal(name, w, h, key, strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength)); o.location = (0, 0, -100)
    return o
def paper(name, key, w, h, strength=0.55):
    """a sheet of paper: the image on a thin card"""
    o = img_plane(name, w, h, key, None, (0, 0, -100), strength=strength)
    box(name + '_card', (w, h, 0.003), (0, 0, -0.002), M['paper'], o)
    return o
def vis(o, on, s=1.0): o.scale = (s, s, s) if on and s > 1e-4 else TINY

# ---------- build ----------
def sets_for(rid):
    if rid in ('late', 'gone'): return {'desk'}
    if rid in ('naevn', 'vote'): return {'board'}
    if rid in ('hook', 'driver', 'ticket', 'change', 'check', 'adult', 'tip'): return {'busin'}
    return {'street'}       # board (getting on), send

def steady_doorway(B):
    """the kit's doorway has faces that lie exactly in the same place, so rounding decided per frame which one was seen (floor light or
    dark, a strip at the side black or yellow; found in the Danish video, 26 Dec 2026). Floor up 3 mm; the skirt's cut 3 mm narrower on each
    side, so the dark kick strip always stands in front of the shell; the window strip's cut 3 mm wider, so the shell stands in front; the
    window posts 3 mm out from the inside of the glass."""
    for o in list(B['body'].children):
        if o.name.startswith('v_floor'): o.location.z += 0.003
        by = {'b_skirt': -0.006, 'b_win': 0.006}.get(o.name.split('.')[0])
        for md in (o.modifiers if by else ()):
            if md.type != 'BOOLEAN': continue
            c = md.object.copy(); c.data = md.object.data; bpy.context.scene.collection.objects.link(c); w = c.dimensions.x
            c.scale.x *= (w + by) / w; c.hide_render = True; c.display_type = 'WIRE'; c.hide_viewport = True; md.object = c
        if o.name.startswith('b_mul'): o.location.y += math.copysign(0.003, o.location.y)

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur)                               # daylight street; the desk and the board set their own dark world
    lf_extra()
    M['coin'] = mat('coin', srgb('#d9b25a'), 0.25, 0.9)
    M['machine'] = mat('machine', srgb('#2a3036'), 0.4, 0.4)
    M['uni'] = M.get('uni') or mat('uni2', srgb('#1f3550'), 0.5)
    S['props'] = []
    S['you'] = fig_ticket_h('you', BOY) if HUM else fig_ticket('you', M['you'], scarf=True)
    if 'street' in need:
        if HUM: S['bus'] = busout.build('Bus', S, M, dict(fig_h=fig_h, box=box, cyl=cyl, empty=empty, img_plane=img_plane, waist=waist))    # as detailed outside as inside (29 Dec 2026)
        else: S['bus'] = build_bus('Bus'); open_bus_doors(S['bus']); steady_doorway(S['bus'])
        S['st_wait'] = ([fig_h('st_w0', 'pax_f', {'sweater': '#7d8c99'}), fig_h('st_w1', 'old_f')] if HUM else
                        [fig('st_w%d' % i, M[mm]) for i, mm in enumerate(('pE', 'pB'))])
    if 'busin' in need:
        I = set_bus_inside(); S['in'] = I
        if HUM and SEATS_IN: import inseats; inseats.upgrade(I, FL)       # the seats of the bus seen from outside
        for i, o in enumerate(o for o in I['pass'] if o.name.startswith('in_bld')): o.location.y += 0.03 * i     # houses that overlap along
                                                # the street had their fronts in one plane: the colour could change for one frame
        for o in I['near']:                     # pawns: cameras stood outside the near wall and looked in through it;
            try: o.visible_camera = bool(HUM)   # with real people every bus camera is inside, so the wall is seen
            except Exception: pass
        dr = I['driver']
        # the driver's ticket machine: a dark box on a post by the cab, its screen and slot face the passenger
        mroot = empty('mach', (0, 0, 0), I['shake']); mroot.location = MACH; S['mach'] = mroot
        box('mach_body', (0.26, 0.24, 0.22), (0, 0, 0), M['machine'], mroot, bevel=0.025)
        box('mach_tray', (0.2, 0.1, 0.02), (0, -0.07, 0.12), M['dark'], mroot, bevel=0.006)
        pl = MACH.z - 0.11 - 0.29; cyl('mach_post', 0.025, pl, (0, 0.05, -0.11 - pl / 2), M['pole'], mroot)
        box('mach_slot', (0.15, 0.012, 0.012), (0, -0.121, -0.072), M['dark'], mroot)
        S['till'] = img_plane('mach_scr', 0.16, 0.087, 'till.barn', mroot, (0, -0.1215, 0.035), (math.radians(90), 0, 0), strength=1.1)
        try: S['till'].visible_glossy = True
        except Exception: pass
        if HUM:     # the shared real machines (pipeline3d/props, Mads approved 10 Dec 2026): bus readers on their grab poles,
            import props as RP          # the driver's machine in the same powder coat and steel (no prop for a driver's till)
            PM = RP.materials()
            for o in list(I['shake'].children):
                if o.name.split('_')[0] in ('rdA', 'rdB'): o.location.z -= 100        # the kit's box readers make way
            S['readers'] = []
            for nm, (x, y, f) in (('prA', (-0.9, -0.75, 0.0)), ('prB', (2.0, -0.55, math.pi))):
                R = RP.pole_reader((x, y, FL), f, z=1.32, name=nm); R['root'].parent = I['shake']; S['readers'].append(R)
            for o in mroot.children:
                if o.name.startswith('mach_body'): o.data.materials[0] = PM['coat_graphite']
                elif o.name.startswith(('mach_tray', 'mach_post')): o.data.materials[0] = PM['steel']
                elif o.name.startswith('mach_slot'): o.data.materials[0] = PM['slot']
        S['mtick'] = paper('m_tick', 'ticket.barn', TK_W, TK_H); S['props'].append(S['mtick'])
        S['mcoins'] = [cyl('m_coin%d' % i, 0.024, 0.006, (0, 0, -100), M['coin'], None, verts=24) for i in range(3)]
        S['props'] += S['mcoins']
        if HUM: S['insp'] = fig_h('insp', 'insp_b'); skinfill.close_cuffs(S['insp']); human.dress_inspector(S['insp'], 'bus'); skinfill.hang_card(S['insp'])      # Movia look, no logos
        else: S['insp'] = fig('insp', M['uni']); dress_inspector(S['insp'])
        S['bslip'] = paper('b_slip', 'slip', 0.2, 0.28, 0.6); S['props'].append(S['bslip'])
        if HUM:   # the slip in her left hand (pinched pad to pad), not floating beside her (review 22 Dec 2026)
            human.add_card(S['insp'], 'l', size=SLIP_SZ, face_mat=alpha_mat('slip', 0.6), name='slip', grip='pinch', color='#f4f0e6'); slip_pinch(S['insp'])
        # the print on both sides: the held slip turns in her hand (the wrist fit picks the turn), and the camera must
        # always read "1.000 kr." (a printed slip seen from behind shows through anyway; nobody reads it mirrored)
        _f = S['insp']['slip_face']; _b = _f.copy(); _b.data = _f.data; _b.name = _f.name + '_back'
        S['insp']['col'].objects.link(_b); _b.parent = _f.parent
        _b.location = (0, 0, -_f.location.z); _b.rotation_euler = (0, math.pi, 0)
        S['redl'] = light('red_glow', 'POINT', (0, 0, -100), 0, (1.0, 0.22, 0.15), None, shadow=False, shadow_soft_size=0.15)
        if HUM:
            # the driver: a real person at a real wheel (the kit's pawn driver is hidden), on a seat behind the cab panel
            for o in dr['mesh']: o.hide_render = True
            S['drv'] = fig_h('drv', 'driver', {'shirt': '#1f2b3d'})
            box('drv_back', (0.08, 0.44, 0.62), DRV_SEAT + Vector((-0.22, 0, 0.33)), M['dark'], I['shake'], bevel=0.03)   # on the kit's cab_seat
            for o in I['shake'].children:       # room for real legs: the dash ends above the knees, the front panel 12 cm further on
                if o.name == 'in_dash': o.scale.z = 0.3; o.location.z += 0.175
                elif o.name == 'in_front': o.location.x += 0.12
            bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.014, major_segments=40, minor_segments=10)
            wh = bpy.context.object; wh.name = 'drv_wheel'; smooth(wh); wh.data.materials.append(M['dark']); wh.parent = I['shake']
            wh.location = DRV_WHEEL; wh.rotation_euler = (0, math.radians(-58), 0)
            cyl('drv_column', 0.03, 0.4, DRV_WHEEL + Vector((0.16, 0, -0.2)), M['dark'], I['shake'], rot=(0, math.radians(32), 0))
            # passengers on the benches (they only breathe): ages and looks mixed, nobody in the yellow accent
            S['seated'] = []
            for (sx, sy), ch, hz in zip(((0.6, 0.82), (-2.3, -0.78), (-3.2, 0.82)), ('pax_f2', 'old_f', 'pax_m2'), (0.465, 0.44, 0.44)):   # the seat behind the cab has no leg room
                S['seated'].append((fig_h('sit_' + ch, ch), Vector((sx - 0.05, sy - math.copysign(0.02, sy), FL + hz))))
            waist.tuck_in(S['seated'][0][0])        # her T-shirt ends above the trousers: a strip with holes, in view from the aisle
        else:
            for (sx, sy), mm in zip(((0.6, 0.82), (2.4, 0.82), (-2.3, -0.78), (-3.2, 0.82)), ('pC', 'pB', 'pD', 'pE')):
                e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = I['shake']; slim(e)
                pose_pawn(e, (sx + 0.08, sy - math.copysign(0.04, sy), 0.88))
    if 'desk' in need:
        S['dk'] = set_desk(); lift_desk()
        S['dslip'] = paper('d_slip', 'slip', 0.42, 0.588, 0.55); S['dtick'] = paper('d_tick', 'ticket.barn', 0.2, 0.362, 0.5)
        S['tiles'] = []
        for i in range(25):
            o = box('d_tile%d' % i, (0.075, 0.075, 0.012), (0, 0, -100), M['token'], bevel=0.008); o.color = DIM; S['tiles'].append(o)
        base = token_mesh()
        S['dtok'] = dup(base, (0, 0, -100)); S['dtok'].scale = (0.085, 0.085, 0.085); S['dtok'].color = LIT
        S['props'] += [S['dslip'], S['dtick']]
    if 'board' in need:
        build_board()

def lf_extra():
    import lf; lf.extra_materials()

def lift_desk():
    """a walnut desk (procedural grain), a cool window light from the far side and soft city lights far behind
    (from Reel 19 v5, which Mads saw on 9 Dec)"""
    m = bpy.data.materials.new('desk_walnut'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 4.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 1.6; wv.wave_profile = 'SIN'; wv.bands_direction = 'Y'      # was SAW across the grain: each band ended in a wavy edge on the desk
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.55
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb('#2a1a10'), 1); cr.color_ramp.elements[1].color = (*srgb('#3e2817'), 1)
    nt.links.new(mx.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.5
    try: b.inputs['Coat Weight'].default_value = 0.2; b.inputs['Coat Roughness'].default_value = 0.25
    except Exception: pass
    m['afk_pro'] = 1
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(m)
    light('dk_win', 'AREA', (DO.x - 3.0, DO.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], DO)
    cyl('dk_pen', 0.0055, 0.15, (DO.x + 0.5, DO.y - 0.42, 0.0055), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(28)), verts=16)
    import random as _r; rnd = _r.Random(26)
    for i in range(26):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=(DO.x + r * math.sin(ang), DO.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)))
        ob = bpy.context.object; ob.name = 'dk_bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))

def build_board():
    """Ankenævnet as a picture: a long pale table on a dark stage, five figures behind it, the ticket in the middle"""
    B = {}
    M['bfloor'] = mat('bfloor', (0.014, 0.017, 0.024), 0.3)
    M['btable'] = mat('btable', srgb('#cfc8bb'), 0.45); M['bleg'] = mat('bleg', srgb('#2a2e33'), 0.4, 0.6)
    box('b_floor', (40, 40, 0.2), (CO.x, CO.y, -0.1), M['bfloor'])
    box('b_wall', (40, 0.2, 12), (CO.x, CO.y + 4.5, 6), M['bfloor'])
    box('b_table', (2.9, 0.95, 0.06), (CO.x, CO.y, B_TOP - 0.03), M['btable'], bevel=0.015)
    box('b_front', (2.85, 0.03, 0.55), (CO.x, CO.y - 0.46, B_TOP - 0.33), M['btable'])
    for sx in (-1.35, 1.35): box('b_leg', (0.06, 0.8, 0.7), (CO.x + sx, CO.y, 0.37), M['bleg'])
    box('b_dais', (2.7, 0.7, 0.3), (CO.x, CO.y + 0.62, 0.15), M['bleg'])
    base = token_mesh(); B['tok'] = []
    for i in range(5):
        o = dup(base, (CO.x - 0.64 + 0.32 * i, CO.y + 0.62, 0.3)); o.scale = (0.66, 0.66, 0.66); o.color = DIM; B['tok'].append(o)   # on a low dais, so they sit above the table
    B['tick'] = paper('b_tick', 'ticket.barn', 0.2, 0.362, 0.5)
    B['stamp'] = decal('b_stamp', 0.235, 0.144, 'stamp', 0.0)      # ink, not light: at strength 1.6 it shone pale pink
    for n_ in B['stamp'].data.materials[0].node_tree.nodes:
        if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Roughness'].default_value = 1.0; n_.inputs['Specular IOR Level'].default_value = 0.0      # no shine over the ink
    B['key'] = light('b_key', 'SPOT', (CO.x + 0.8, CO.y - 2.6, 3.6), 650, (1.0, 0.88, 0.7), spot_size=1.0, spot_blend=0.8, shadow_soft_size=0.4)
    kit.aim(B['key'], CO + Vector((0, 0, B_TOP)))
    B['rim'] = light('b_rim', 'AREA', (CO.x, CO.y + 2.6, 2.8), 260, (0.55, 0.68, 1.0), size=4, shadow=False); kit.aim(B['rim'], CO + Vector((0, 0.6, 1.0)))
    B['flash'] = light('b_flash', 'AREA', (CO.x, CO.y - 1.5, 2.2), 0, (1.0, 0.3, 0.2), size=3, shadow=False); kit.aim(B['flash'], CO + Vector((0, 0, B_TOP)))
    S['bd'] = B; S['props'] += [B['tick'], B['stamp']]

# ---------- helpers ----------
def stand(P, loc, face, t, seed=0.0, vis_=1.0, idle_=None):
    b, tl = idle(t, seed); pose_pawn(P, loc, face, b, tl, vis_, idle=idle_)
def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S.get('props', []): o.location = (0, 0, -100)
    P = S['you']
    for o in P['mesh']: o.hide_render = False
    ticket_vis(P, False); pose_arm(P)
    if 'redl' in S: S['redl'].data.energy = 0
    if 'bd' in S: S['bd']['flash'].data.energy = 0
def go_board(t, t0):
    """walk from where you wait to the kerb (0.8 s), then the two steps up into the bus"""
    if t < t0 + 0.8:
        loc, face, bob, tilt, mv = walk([STOP_W, KERB], t, t0, speed=1.3)
        return loc, math.radians(90), bob, tilt, 0.0
    loc, bob, sq, u = board(t, t0 + 0.8, KERB, INBUS, 0.2, 0.32)
    return loc, math.radians(90), bob, -0.12 * math.sin(u * math.pi), sq
def bus_go_x(t, go):
    if t < go: return 0.0
    dt = t - go; return 1.7 * dt * dt + 0.3 * dt
def W(key, w, n=0):
    hits = [x['s'] for x in _T['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == w.lower()]
    return hits[n]

# ---------- the shots (what moves; the camera comes from CAMS) ----------
def pose_street(t, sid):
    env('day'); P = S['you']
    for i, w in enumerate(S['st_wait']): stand(w, Vector((-3.4 - 1.6 * i, -5.65 + 0.15 * i, 0.15)), math.radians(70 + 20 * i), t, i)
    if sid == 'board':
        # the bus waits at the stop with its doors open; you step up on "stiger", coins ready in your hand
        if HUM: busout.pose(S['bus'], t, human, wheel_hands, 0.0, 0.0, door=1.0, look_yaw=math.radians(-50))      # the driver looks at who gets on
        else: pose_bus(S['bus'], 0.0, 0.0, door=1.0)
        t0 = C['hopOn'] - 0.8
        if t < t0: stand(P, STOP_W, math.radians(90), t)   # weight shift on: since kit PR 46 his step walk (ground=) keeps it, no pop
        elif P.get('human'):   # walks to the door and steps up onto the step and into the bus (feet on each height)
            loc, face, k, d, mv = hwalk(P, [STOP_W, KERB, INBUS], t, t0, speed=1.1)
            loc.z = 0.15; pose_pawn(P, loc, math.radians(90), walk_k=k, dist=d, ground=ground_street)
        else:
            loc, face, bob, tilt, sq = go_board(t, t0); pose_pawn(P, loc, face, bob, tilt, 1.0, sq)
        ticket_vis(P, False, coins=True); pose_arm(P, lift=0.1)
        return
    # send: you are on board (not seen); the doors are shut and the bus pulls away
    go = C['go2']; x = bus_go_x(t, go)
    if HUM: busout.pose(S['bus'], t, human, wheel_hands, x, x, pitch=-0.008 * math.sin(rm(t, go, go + 1.0) * math.pi)); return
    pose_bus(S['bus'], x, x, pitch=-0.014 * math.sin(rm(t, go, go + 1.0) * math.pi), door=0.0)

def wheel_hands(D, center, width=0.48):
    """the driver's hands at a quarter to three on the rim: fingers on along the forearm's line, palms in towards the
    hub, forearms rolled a little; inside the wrist range with no search (picked by a cloud sweep, 11 Dec 2026)"""
    from mathutils import Quaternion
    cb = human._body_mw(D).inverted() @ Vector(center); pb = D['arm'].pose.bones; T = D['T']
    for side in ('l', 'r'):
        sgn = 1 if side == 'l' else -1
        contact = cb + Vector((0, sgn * width / 2, 0)); shp = D['rest']['upperarm_' + side]
        r3 = human._frame((contact - shp).normalized() + Vector((1, 0, 0)), Vector((0, -sgn, 0)))
        T['hd_' + side].location = contact - r3.col[1] * (human._hand_len(D, side) * 0.55) - r3.col[2] * 0.03
        T['hd_' + side].rotation_euler = r3.to_euler()
        for b_ in ('upperarm_', 'lowerarm_', 'hand_'): pb[b_ + side].matrix_basis = Matrix.Identity(4)
        pb['lowerarm_' + side].constraints['IK'].influence = 1.0; pb['hand_' + side].constraints['Copy Rotation'].influence = 1.0
        T['el_' + side].location = Vector((-0.4, sgn * 0.6, shp.z - 0.45))
        pb['lowerarm_' + side].rotation_mode = 'QUATERNION'; pb['lowerarm_' + side].rotation_quaternion = Quaternion((0, 1, 0), math.radians(-30 * sgn))
        _lim.fix_wrist(D, side)            # already in range: returns at once (kept as a guard)
        human.grip(D, side, 0.8)
def bus_people(t, sh_, look_yaw=0.0):
    """the driver at the wheel and the seated passengers (real people), every bus frame"""
    if not HUM: return
    D = S['drv']
    human.sit(D, sh_ @ DRV_SEAT, 0.0, t, (sh_ @ Vector((0, 0, FL))).z, hands='keep')
    wheel_hands(D, sh_ @ (DRV_WHEEL + Vector((-0.03, 0, 0.02))))
    human.look(D, math.radians(6), look_yaw)
    for P_, seat in S['seated']:
        human.sit(P_, sh_ @ seat, 0.0, t, (sh_ @ Vector((0, 0, FL))).z)
TAKE_IN = Vector((0.05, 0.245, 0)); TAKE_AT = (-0.022, -0.057, -0.285)       # until 28 Dec 2026 his fingers stopped 19 cm short and the ticket jumped into them
TAKE_PIN = (0.034, -0.058, 0.013)       # where on the ticket (from its middle) his fingers are then
def pose_bus1(t, sid):
    """the first bus at the driver (driver, ticket) and the same place at the tip"""
    env('inside'); I = S['in']; pose_bus_inside(I, t, 0, False)
    sh_ = I['shake'].matrix_world; P = S['you']; dr = I['driver']
    pose_pawn(dr['root'] if False else dr, (3.35, 0.65, 0.89), math.radians(-28) + 0.04 * math.sin(t * 0.8))
    bus_people(t, sh_, math.radians(-55) + 0.06 * math.sin(t * 0.8))   # he glances at you, never at your age
    rt = eio(rm(t, C['pocket'] - 0.4, C['pocket'])) * (1 - 0.35 * eio(rm(t, C['pocket'], C['pocket'] + 0.5))) if sid == 'ticket' else 0.0       # he reaches for the printed ticket, and comes a little closer to do it (only his hand is in the picture)
    pose_pawn(P, sh_ @ (CASH + TAKE_IN * rt), math.radians(90), 0.006 * math.sin(t * 1.7))
    mt = S['mtick']; mw = S['mach'].matrix_world
    if sid == 'tip':
        # you read the ticket before you sit: "1 BARN" ... and it is "1 VOKSEN" you should hold
        lift = 0.55 + 0.45 * eio(rm(t, C['read'] - 0.3, C['read'] + 0.2))
        pose_arm(P, lift=lift)
        ticket_vis(P, True, 'ticket.voksen' if t >= C['swap'] else 'ticket.barn')
        show(S['till'], 'till.voksen' if t >= C['swap'] else 'till.barn')
        if HUM:
            gaze(P, t, ticket_at(P), reading=True, blinks=(C['read'] - 0.35,))     # he reads it: "1 BARN"
            gaze(S['drv'], t, eyes_at(P))
        return
    show(S['till'], 'till.barn')
    # coins: from your hand onto the machine's tray (you reach, they drop, you pull back)
    rc = eio(rm(t, C['coins'] - 0.45, C['coins'] - 0.05)) * (1 - eio(rm(t, C['coins'] + 0.25, C['coins'] + 0.7)))
    # the ticket: you reach for it as it comes out (rt, above), take it, and keep it, without a look
    bpy.context.view_layer.update()
    tray, slot = mw @ Vector((0, -0.07, 0.17)), mw @ (Vector(TAKE_AT) - Vector((0, 0, 0.14 * eio(rm(t, C['pocket'] - 0.02, C['pocket'] + 0.3)))))      # then pulls it down, out of the slot; the pinch takes the hanging ticket's end, clear of the case
    pose_arm(P, reach=max(rc, rt), lift=0.15 * max(rc, rt), at=(tray if rc >= rt else slot) if P.get('human') else None)
    ticket_vis(P, False, coins=t < C['coins'])      # the printed ticket itself goes with his hand (below)
    for i, co in enumerate(S['mcoins']):
        tc = C['coins'] + 0.06 * i
        if t < tc: continue
        u = rm(t, tc, tc + 0.18)
        land = mw @ Vector((-0.05 + 0.05 * i, -0.07, 0.133))      # side by side, all flat on the tray
        bpy.context.view_layer.update(); src = P['ph'].matrix_world @ ((PH_COIN_H if P.get('human') else PH_COIN) + Vector((-0.016, 0.007 * i, 0.04 + 0.011 * i)))   # just above the pinch, clear of the fingers
        arc = Vector((0, 0, 0.06 * math.sin(math.pi * u))) if HUM else Vector((0, -0.05 * math.sin(math.pi * u), 0.05 * math.sin(math.pi * u)))
        co.location = src.lerp(land, u * u) + arc   # a small arc up (pawns: towards you), clear of your wrist
        co.rotation_euler = (0, 0, 0.7 * i) if u >= 1 else (1.2 * (1 - u), 0.3 * i, 0.7 * i)
    if C['print'] <= t:
        # out of the slot, a little at a time (a thermal printer), hanging towards you
        k = rm(t, C['print'], C['printed'] + 0.05); st = math.floor(k * 9) / 9 * 0.7 + 0.3 * k
        ks = TK_S if HUM else 1.0; out = TK_H * ks * st
        mt.location = mw @ Vector((0, -0.125, -0.072 - out / 2 + 0.006)); mt.rotation_euler = (S['mach'].matrix_world.to_euler())
        mt.rotation_euler = (math.radians(90) + 0.05 * math.sin(t * 3), 0, 0)
        mt.scale = (ks, max(st, 1e-3) * ks, 1)
        if t >= C['pocket']:
            # in his fingers it hangs as it hung, then swings over to the angle he holds it at (until 29 Dec 2026 it snapped there in one frame)
            bpy.context.view_layer.update(); u = eio(rm(t, C['pocket'], C['pocket'] + 0.45))
            hand_ = P['ph'].matrix_world.normalized() @ Euler((math.radians(90), 0, math.radians(-90))).to_matrix().to_4x4()
            q0 = mt.rotation_euler.to_quaternion(); q1 = hand_.to_quaternion(); q = q0.slerp(q1, u)
            pin = P['ph'].matrix_world @ PH_COIN_H; loc = Vector((TAKE_PIN[0], TAKE_PIN[1], TAKE_PIN[2] * (1 - eio(rm(t, C['pocket'] + 0.1, C['pocket'] + 0.3))))) * ks
            mt.location = pin - q @ loc; mt.rotation_euler = q.to_euler()
    if HUM:
        # eyes: his on the tray while the coins go down, else on the driver (he takes the ticket without a look);
        # the driver's on the coins, then on his face (never a question about his age)
        D = S['drv']
        gaze(P, t, tray if rc > 0.15 else eyes_at(D))
        gaze(D, t, tray if C['coins'] - 0.3 <= t < C['coins'] + 0.6 else eyes_at(P))

def bus2_arrive():
    """when the inspector stops in front of you (bus 2 time)"""
    qpath = [Vector((3.2, -0.3, FL)), Vector((2.4, -0.12, FL)), INSP2]
    return C['insp'] - 0.75 + sum((qpath[i + 1] - qpath[i]).length for i in range(2)) / 1.25
def pose_bus2(t, sid, act=None):
    """the second bus: you step in at the middle door, 27 minutes go by, the inspector comes, the ticket turns red.
    act = (time, show, red, slip) runs the check on its own clock: the hook (a flash-forward, 22 Dec 2026) plays the
    check while the bus time t stands after her arrival (she is already there, the street outside still runs)"""
    ta, c_show, c_red, c_slip = act if act else (t, C['show'], C['red'], C['slip'])
    env('inside'); I = S['in']
    clock = rm(t, C['clock'], C['clockDone'])
    dist = 7.0 * (t - SH['change'][0]) + 140.0 * eio(clock)          # the 27 minutes: the street outside races past
    pose_bus_inside(I, t, dist, True)
    sh_ = I['shake'].matrix_world; P = S['you']; Q = S['insp']
    pose_pawn(I['driver'], (3.35, 0.65, 0.89), 0.0)
    bus_people(t, sh_)
    # the middle door opens, you step up and in, it closes behind you
    don = eio(rm(t, SH['change'][0] - 0.2, SH['change'][0] + 0.2)) * (1 - eio(rm(t, C['on2'] + 0.15, C['on2'] + 0.5)))
    for o in I['near']:
        if o.name.startswith('in_door'):
            base = o.get('x0')
            if base is None: o['x0'] = o.location.x; base = o.location.x
            o.location.x = base + (-0.36 if base < -0.26 else 0.36) * don
    t_in = C['off1']
    if P.get('human'):
        # one walk from the kerb, up the step and down the aisle (no switch between two walks)
        lo = Vector((0, 0, -0.2))
        path = [DOOR2 + Vector((0, -0.75, 0)) + lo, DOOR2 + Vector((0, 0.25, 0)) + lo, AISLE2 + lo]
        loc, face, k, d, mv = hwalk(P, path, t, t_in, 1.1, face0=math.radians(90))
        face = smooth_angle(face, 0.0, eio(rm(t, C['insp'] - 0.6, C['insp'] + 0.1)))      # turns to the front as the inspector comes
        w_ = sh_ @ loc; w_.z = FL - 0.2
        pose_pawn(P, w_, face, walk_k=k, dist=d, ground=ground_bus2)
    elif t < t_in + 0.84:
        loc, bob, sq, u = board(t, t_in, DOOR2 + Vector((0, -0.75, -0.2)), DOOR2 + Vector((0, 0.25, 0)), 0.12, 0.2)
        pose_pawn(P, sh_ @ loc, math.radians(90), bob, 0.0, 1.0, sq)
    else:
        path = [DOOR2 + Vector((0, 0.25, 0)), AISLE2]
        loc, face, bob, tilt, mv = hwalk(P, path, t, t_in + 0.84, 1.0, face0=math.radians(90))
        face = smooth_angle(face, 0.0, eio(rm(t, C['insp'] - 0.6, C['insp'] + 0.1)))      # turns to the front as the inspector comes
        pose_pawn(P, sh_ @ loc, face, bob, tilt)
    # the inspector walks down the aisle from the front and stops in front of you
    qpath = [Vector((3.2, -0.3, FL)), Vector((2.4, -0.12, FL)), INSP2]
    ip, fi, bi, ti, mv = hwalk(Q, qpath, t, C['insp'] - 0.75, 1.25, face0=math.pi)
    if Q.get('human'):
        # her standing weight shift (PR 42) eases in over a second after she stops (the kit's knee drop eases in with
        # idle since PR 43, e1c8d27; before that it dropped her 1.3 cm in one frame)
        t_arr = C['insp'] - 0.75 + sum((qpath[i + 1] - qpath[i]).length for i in range(2)) / 1.25
        pose_pawn(Q, sh_ @ ip, fi, walk_k=bi, dist=ti, arms='swing' if bi > 0.02 else 'still', idle=QIDLE * eio(rm(t, t_arr + 0.1, t_arr + 1.1)))
    else:
        k_ = clamp((ip - INSP2).length / 0.35); bi *= k_; ti *= k_                # her step bob fades out as she arrives (no last-frame jump)
        pose_pawn(Q, sh_ @ ip, fi, bi, ti, 1.0)                                   # she stands at the front from the start (never pops in)
    # you hold the ticket up for her to read; on "16" it turns red
    sk = eio(rm(ta, c_show - 0.35, c_show + 0.15))
    if P.get('human'): P['_lift_r'] = sk        # his wrist: one answer at rest, one held up, blended (no kink as it starts)
    pose_arm(P, reach=0.85 * sk, lift=0.35 * sk, out=1 - sk)
    red = ta >= c_red
    ticket_vis(P, True, 'ticket.red' if red else 'ticket.barn')
    if red:
        bpy.context.view_layer.update()
        S['redl'].location = P['ph'].matrix_world @ Vector((0.12, 0, 0.0))
        S['redl'].data.energy = 9.0 * (0.6 + 0.4 * math.exp(-(ta - c_red) * 3.0))
    # the slip: she has it in her left hand at her side as she comes; on "1.000" she holds it up between you, print
    # to you, still by the cut (the camera goes through it)
    if Q.get('human'):
        lift = eio(rm(ta, c_slip - 0.5, c_slip + 0.1)); Q['_lift_l'] = lift
        slip_hold(Q, lift)
    elif t >= C['slip'] - 0.1:
        k = eio(rm(t, C['slip'] - 0.1, C['slip'] + 0.35))
        a = sh_ @ (INSP2 + Vector((-0.3, -0.28, 1.0))); b = sh_ @ SLIP_HELD_L
        sl = S['bslip']; sl.location = a.lerp(b, k)
        sl.rotation_euler = (math.radians(90), 0, math.radians(-90) + 0.5 * (1 - k))
    if HUM:
        # eyes: he looks up at her as she comes (a blink on the turn), down at the ticket when it turns red; she reads
        # the ticket while he shows it, then looks at him; one seated man looks up at her, the others don't
        if ta >= c_red: gaze(P, t, ticket_at(P))
        elif t >= C['insp'] - 0.6: gaze(P, t, eyes_at(Q), blinks=(C['insp'] - 0.6,))
        if c_show - 0.2 <= ta < c_slip - 0.1: gaze(Q, t, ticket_at(P), reading=True)
        elif t >= C['insp'] - 0.3: gaze(Q, t, eyes_at(P), blinks=(C['slip'] - 0.1,) if not act else (t - ta + c_slip - 0.1,))
        for P_, seat in S['seated']:
            if P_.get('char') == 'pax_m2' and t >= C['insp'] + 0.4: gaze(P_, t, eyes_at(Q))
QIDLE = 1.0     # the inspector's standing weight shift (0 = the old still stance)
SLIP_SZ = (0.10, 0.14, 0.0006); SLIP_AIM = 30.0; SLIP_H = 0.10; SLIP_REACH = 0.85; SLIP_AT = (0.12, -0.06, 0.04)   # her held slip (real people)
SLIP_HELD_L = Vector((0.836, -0.427, 1.83))   # bus-local: the slip in her raised hand at the end of bus 2 (probed 22 Dec; the camera exit goes into it)

def pose_desk(t, sid):
    env('dark'); D = S['dk']; sl, tk = S['dslip'], S['dtick']
    D['key'].data.energy = 900
    sl.location = DO + D_SLIP; sl.rotation_euler = (0, 0, 0.06)
    tk.location = DO + D_TICK; tk.rotation_euler = (0, 0, -0.1)
    # 25 day tiles under the papers, one per day; days 15-25 are past Movia's 14-day complaint deadline (red)
    for i, o in enumerate(S['tiles']):
        r, c = divmod(i, 5)
        o.location = DO + Vector((-0.2 + c * 0.1, -0.2 - r * 0.1, 0.006))
        ti = C['days'] + (C['days25'] - C['days']) * i / 24.0; u = rm(t, ti, ti + 0.15)
        col = mix4(DIM, LIT if i < 14 else (0.95, 0.27, 0.2, 1.2), eo(u))
        o.color = col; o.location.z = 0.006 + 0.02 * hop(rm(t, ti, ti + 0.25), 1.0)
    # "for sent til at spørge chaufføren": the little driver figure beside the ticket fades and sinks away
    g = eio(rm(t, C['drive'], C['drive'] + 0.9))
    S['dtok'].location = DO + Vector((0.42, 0.33, -0.12 * g)); S['dtok'].color = mix4(LIT, DIM, g)
    vis(S['dtok'], g < 0.995, 0.085)

def pose_board(t, sid):
    env('dark'); B = S['bd']
    B['tick'].location = CO + B_TICK; B['tick'].rotation_euler = (0, 0, 0.04); B['tick'].scale = (1.35, 1.35, 1.35)
    for i, o in enumerate(B['tok']):
        tl = C['panel'] + 0.12 * i
        col = mix4(DIM, (1.0, 0.66, 0.06, 0.45), eo(rm(t, tl, tl + 0.4)))
        if i in (0, 1):    # two say the driver made the mistake: they turn cool white-blue
            col = mix4(col, (0.55, 0.78, 1.0, 1.3), eo(rm(t, C['two'] + 0.1 * i, C['two'] + 0.1 * i + 0.3)))
        else:              # three say you should have read the ticket: red
            ta = C['three'] + 0.1 * (i - 2)
            col = mix4(col, (0.95, 0.25, 0.18, 1.3), eo(rm(t, ta, ta + 0.3)))
        o.color = col
        o.location.z = 0.3 + 0.12 * hop(rm(t, C['two'] + 0.1 * i, C['two'] + 0.1 * i + 0.35), 1.0) if i < 2 else 0.3 + 0.12 * hop(rm(t, C['three'] + 0.1 * (i - 2), C['three'] + 0.1 * (i - 2) + 0.35), 1.0)
    st = rm(t, C['stamp'] - 0.1, C['stamp'])
    if st > 0:
        # nearly level, over the small print: "1 BARN" stays readable above it. It comes down from 1.7 times its size
        s = lerp(1.7, 1.0, eo(st)); z = B['stamp']
        z.location = CO + B_TICK + Vector((0.0, -0.02, 0.006 + 0.18 * (1 - st))); z.rotation_euler = (0, 0, math.radians(8)); z.scale = (s, s, s)
    B['flash'].data.energy = 140 * pulse(t, [C['stamp']])

# ---------- the camera timeline (cam.py): one shot per place, one move per shot ----------
def _n(v): v = Vector(v); return tuple(v.normalized())
A_STOP0 = CK.F(V3(5.3, -7.4, 1.75), V3(2.6, -3.2, 1.25), 30, 2.8, STOP_W + V3(0, 0, 1.1), 0.3)
A_STOP1 = CK.F(V3(3.35, -5.2, 1.7), V3(2.85, -2.6, 1.35), 34, 2.4, INBUS + V3(0, 0, 1.2), 0.25)
BACK_STOP = INBUS + V3(0, -0.23, 1.17)                       # your back as you stand in the doorway (end of 'board')
BACK_BUS1 = IB(CASH.x, CASH.y - 0.23, CASH.z + 0.85)          # your back at the driver (start of 'driver')
A_BUS1a = CK.F(IB(1.65, -0.3, 1.72), IB(3.35, 0.12, 1.42), 28, 3.2, IB(3.4, 0.1, 1.3), 0.2)   # from the aisle: you in profile, the machine, the driver behind his glass
A_BUS1b = CK.F(IB(3.08, -0.36, 1.1), IB(3.42, 0.08, 0.99), 40, 2.8, IB(3.42, 0.08, 0.96), 0.12)   # close on the slot and your hand
A_BUS2a = CK.F(IB(-1.9, 0.25, 1.75), IB(0.6, -0.45, 1.15), 24, 3.2, IB(0.2, -0.3, 1.1), 0.2)    # from the rear aisle (clear of the seated extras)
A_BUS2b = CK.F(IB(0.3, -0.75, 1.6), IB(0.95, -0.22, 1.5), 34, 2.6, IB(0.72, -0.28, 1.52), 0.15)   # beside you (your head out of frame, Mads 10 Dec): the ticket held out, the inspector behind it
SLIP_BUS2 = IB(*SLIP_HELD_L)
# the hook (22 Dec 2026): the check as a flash-forward, over his right shoulder like A_BUS2b; one slow push in to the
# ticket in his hand ("1 BARN" turns red on "1.000"), the inspector and the slip behind it
A_HOOK0 = CK.F(IB(0.0, -1.0, 1.7), IB(1.0, -0.2, 1.75), 26, 2.8, IB(0.75, -0.24, 1.62), 0.15)     # his head off the left edge; her face below the captions
A_HOOK1 = CK.F(IB(0.04, -0.95, 1.68), IB(0.97, -0.21, 1.74), 27, 2.6, IB(0.75, -0.24, 1.6), 0.12)
A_DESK0 = CK.F(DO + V3(0.05, -0.55, 1.6), DO + V3(0.02, -0.05, 0.0), 32, 4.5, DO + V3(0.02, -0.05, 0), 0.12)
A_DESK1 = CK.F(DO + V3(0.08, -0.42, 1.32), DO + V3(0.04, 0.0, 0.0), 32, 4.5, DO + V3(0.04, 0, 0), 0.12)
A_BOARD0 = CK.F(CO + V3(0.03, -1.25, 1.85), CO + V3(0.0, 0.08, 0.98), 24, 4.0, CO + B_TICK, 0.15)   # higher and closer: the ticket big in front, the five behind (Mads 10 Dec)
A_BOARD1 = CK.F(CO + V3(0.05, -0.95, 1.35), CO + B_TICK + V3(0, 0.02, 0), 40, 3.2, CO + B_TICK, 0.12)
A_TIP0 = CK.F(IB(3.9, -0.6, 1.72), IB(3.47, -0.08, 1.57), 36, 2.4, IB(3.51, -0.08, 1.58), 0.12)   # over your right shoulder onto the ticket you read
A_TIP1 = CK.F(IB(3.88, -0.56, 1.71), IB(3.48, -0.08, 1.58), 46, 2.4, IB(3.51, -0.08, 1.58), 0.1)
A_SEND = CK.F(V3(9.0, -10.8, 2.1), V3(2.0, -2.0, 1.5), 30, 4.0, V3(1.0, -1.75, 1.4), 0.25)
if HUM:   # real people (the pawns' heads were at 1.3 m) and the machine at 1.07 m: the same shots, raised to the boy's height
    dz = {'pax_m': 0.0, 'teen_m': -0.30}.get(BOY, 0.0)       # his eye height against the 1.8 m stand-in the shots were set on
    A_STOP0 = CK.F(V3(5.3, -7.4, 2.0 + dz * 0.5), V3(2.6, -3.2, 1.55 + dz * 0.5), 30, 2.8, STOP_W + V3(0, 0, 1.4 + dz), 0.3)
    A_STOP1 = CK.F(V3(3.35, -5.2, 2.0 + dz * 0.5), V3(2.85, -2.6, 1.7 + dz), 34, 2.4, INBUS + V3(0, 0, 1.55 + dz), 0.25)
    BACK_STOP = INBUS + V3(0, -0.2, 1.62 + dz)
    BACK_BUS1 = IB(CASH.x, CASH.y - 0.2, CASH.z + 1.3 + dz)
    A_BUS1a = CK.F(IB(1.65, -0.3, 2.05 + dz * 0.5), IB(3.38, 0.05, 1.72 + dz * 0.5), 28, 3.2, IB(3.4, 0.0, 1.7 + dz * 0.5), 0.2)
    A_BUS1b = CK.F(IB(3.08, -0.36, 1.62), IB(3.42, 0.08, 1.5), 40, 2.8, IB(3.42, 0.08, 1.48), 0.12)
    A_BUS2a = CK.F(IB(-1.9, -0.5, 1.95 + dz * 0.5), IB(0.6, -0.1, 1.55 + dz * 0.5), 24, 3.2, IB(0.2, -0.25, 1.55 + dz * 0.5), 0.2)   # down the aisle on the door side: he comes in from the right
    A_BUS2b = CK.F(IB(0.1, -0.75, 1.6), IB(0.9, -0.2, 1.8), 30, 2.6, IB(0.84, -0.4, 1.8), 0.15)   # over his right shoulder: the ticket, the slip in her hand, her face below the captions (22 Dec review)
    A_TIP0 = CK.F(IB(3.86, -0.86, 2.2 + dz), IB(3.53, -0.2, 1.96 + dz), 36, 2.4, IB(3.53, -0.2, 1.96 + dz), 0.12)
    A_TIP1 = CK.F(IB(3.82, -0.8, 2.17 + dz), IB(3.53, -0.2, 1.96 + dz), 46, 2.4, IB(3.53, -0.2, 1.96 + dz), 0.1)
# the camera changes place on the same whole frame as the set (kit.shot_at rounds): on the raw times frames 297 and 606 had the
# new set but still the old camera (606: an empty table for one frame in the dive through the ticket; 24 Dec)
s_ = lambda k: round(SH[k][0] * FPS) / FPS
CAMS = [
    CK.seg('bus 2 (hook)', 0.0, s_('board'), CK.push(A_HOOK0, A_HOOK1, t0=0.0, t1=-0.25), exit=CK.blur_in(dur=0.5), name='hook'),
    CK.seg('stop', s_('board'), s_('driver'), CK.push(A_STOP0, A_STOP1, t0=0.2), enter=CK.blur_out(dur=0.5),
           exit=CK.blur_in(dur=0.45), name='board'),
    CK.seg('bus 1', s_('driver'), s_('change'), CK.handover(A_BUS1a, A_BUS1b, t0=C['print'] - 0.7 - s_('driver') - 0.6, t1=C['print'] - 0.05 - s_('driver') - 0.6),
           enter=CK.blur_out(dur=0.45), exit=CK.blur_in(dur=0.45), name='driver+ticket'),
    CK.seg('bus 2', s_('change'), s_('late'), CK.handover(A_BUS2a, A_BUS2b, t0=C['insp'] - 1.0 - s_('change') - 0.5, t1=C['show'] - s_('change') - 0.5),
           enter=CK.blur_out(dur=0.5), exit=CK.through_in(tuple(SLIP_BUS2), (-1, 0, 0), dur=0.55, end_dist=0.05), name='bus2 check'),
    CK.seg('desk +25 days', s_('late'), s_('naevn'), CK.push(A_DESK0, A_DESK1),
           enter=CK.through_out(tuple(DO + D_SLIP), (0, 0, 1), dur=0.65, start_dist=0.05),
           exit=CK.through_in(tuple(DO + D_TICK), (0, 0, 1), dur=0.6, end_dist=0.05), name='days'),
    CK.seg('board', s_('naevn'), s_('tip'), CK.handover(A_BOARD0, A_BOARD1, t0=C['stamp'] - 1.1 - s_('naevn') - 0.65, t1=C['stamp'] - 0.15 - s_('naevn') - 0.65),
           enter=CK.through_out(tuple(CO + B_TICK), (0, 0, 1), dur=0.65, start_dist=0.05), exit=CK.blur_in(dur=0.5), name='board vote'),
    CK.seg('bus 1 (tip)', s_('tip'), s_('send'), CK.push(A_TIP0, A_TIP1), enter=CK.blur_out(dur=0.45), exit=CK.blur_in(dur=0.4), name='tip'),
    CK.seg('stop (end)', s_('send'), _T['duration'], CK.hold(A_SEND), enter=CK.blur_out(dur=0.5), name='send'),
]

def pose(scene, *args):
    t = scene.frame_current_final / FPS; TNOW[0] = t
    sid = kit.shot_at(TL['shot_list'], t)[0]
    for P_, k_ in ((S.get('you'), '_lift_r'), (S.get('insp'), '_lift_l')):
        if isinstance(P_, dict): P_.pop(k_, None)       # set again only by the shots that raise a held paper
    park()
    if sid == 'hook':       # the check, on its own clock; the bus clock stands 1.2 s after she stops (her idle has eased in)
        pose_bus2(bus2_arrive() + 1.2 + t, sid, act=(t, C['hShow'] + 0.35, C['hAmount'], C['hAmount'] + 0.25))
    elif sid in ('late', 'gone'): pose_desk(t, sid)
    elif sid in ('naevn', 'vote'): pose_board(t, sid)
    elif sid in ('driver', 'ticket', 'tip'): pose_bus1(t, sid)
    elif sid in ('change', 'check', 'adult'): pose_bus2(t, sid)
    else: pose_street(t, sid)
    loc, tgt, lens, fs, foc, shk = CK.at(CAMS, t)
    jolt = None
    if sid == 'vote': jolt = slam(t, [C['stamp']], 0.025)
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)
    # the two dives end 5 cm from the paper: the lens must not cut it away there (clip 10 cm = a grey or dark frame)
    S['cam'].data.clip_start = 0.01 if min(abs(t - s_('late')), abs(t - s_('naevn'))) < 0.15 else 0.1

if kit.argv and kit.argv[0] == 'camcheck':
    rep = CK.check(CAMS); print(rep); open(os.path.join(HERE, 'camcheck.txt'), 'w').write(rep + '\n')
elif kit.argv and kit.argv[0] == 'wristfix':   # cloud: solve each person's wrist once per shot (first frame) -> wristfix.json
    _FIXC.clear(); build(sorted(RENDERS), False); sc = bpy.context.scene
    for sid, a, b in TL['shot_list']:
        sc.frame_set(int(round(a * FPS))); pose(sc); bpy.context.view_layer.update()
    for sid, a, b in TL['shot_list']:          # then the last frame: the inspector's held-up slip gets its own answer
        sc.frame_set(int(round(b * FPS)) - 2); pose(sc); bpy.context.view_layer.update()
    json.dump({'|'.join(k): [round(float(x), 1) for x in v] for k, v in sorted(_FIXC.items())}, open(_FIXF, 'w'), indent=0)
    print('WRISTFIX', len(_FIXC), 'entries ->', _FIXF)
elif kit.argv and kit.argv[0] == 'probe':      # cloud helper: world bbox centres of named objects at times t (no render)
    build(sorted(RENDERS), False); sc = bpy.context.scene
    pats = [a for a in kit.argv[1:] if not a[0].isdigit()]; ts = [float(a) for a in kit.argv[1:] if a[0].isdigit()]
    for t in ts:
        sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update()
        print('PROBE t=%.2f shot=%s cam=%s' % (t, kit.shot_at(TL['shot_list'], t)[0], tuple(round(v, 2) for v in S['cam'].matrix_world.translation)))
        for o in bpy.data.objects:
            if any(pt == o.name or (pt.endswith('*') and o.name.startswith(pt[:-1])) for pt in pats):
                bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(bb, Vector()) / 8
                lo = Vector([min(v[i] for v in bb) for i in range(3)]); hi = Vector([max(v[i] for v in bb) for i in range(3)])
                print('   %-22s c=(%.2f %.2f %.2f) z %.2f-%.2f' % (o.name, c.x, c.y, c.z, lo.z, hi.z))
else:
    import jitter      # puts the repaired frames of steady.json on top of the pose (media main: pipeline3d/humans/JITTER.md)
    pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id'))
    run_long(build, pose, RENDERS, HERE)
