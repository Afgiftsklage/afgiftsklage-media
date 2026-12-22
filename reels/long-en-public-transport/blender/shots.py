# reels/long-en-public-transport/blender/shots.py: the English long video in Blender (cut 4), 1920x1080.
# Clock = the edited voice (remotion/src/timeline.json). Sets come from pipeline3d/longform/lkit.py (street, desk,
# stage, bus interior, Reel 7 metro) and lf.py (Reel 16 station with the ticket machine and a walk-in metro train).
#   python shots.py -- still 50 16 c_five@2 c_five@5 ...     test stills -> frames/<id>@<t>.jpg
#   python shots.py -- anim 100 32 c_five c_why ...          -> out/<id>.mp4 (one file per shot)
# Remotion lays captions, numbers and sound over these plates.
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'pipeline3d/longform'), os.path.join(ROOT, 'pipeline3d/blender')]   # HERE: camplan.py (Blender's --python does not add the script's folder)
import kit
TLJ = json.load(open(os.path.join(HERE, '../remotion/src/timeline.json')))
kit.configure(TLJ['duration'], HERE)
import lkit
from lkit import *
import lf, bpy
import hum_en          # real people instead of pawns (Mads 10 Dec, option A); humans=0 keeps the pawns
hum_en.install()
pose_arm = hum_en.pose_arm

def phone_state(P, key, glow=None, t=0.0):
    """lkit's phone screen + face light, but the light at a third: at full strength it washed her front green-white"""
    if hum_en.phone_state(P, key, glow, t): return
    lkit.phone_state(P, key, glow, t)
    if 'plight' in P: P['plight'].data.energy *= 0.35
from mathutils import Vector

lkit.TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in TLJ['shots']]
LINES = {l['n']: l for l in TLJ['lines']}
def Wd(n, word, k=0):
    """start of the k-th word in voice line n that starts with `word` (case and punctuation ignored)"""
    norm = lambda s: s.lower().strip('.,:;?!"\'')
    hits = [w for w in LINES[n]['words'] if norm(w['w']).startswith(norm(word))]
    return hits[k]['s']

LS = Vector((0, 800, 0))                       # the Reel 16 station (lf)
def ls(x, y, z=0.0): return LS + Vector((x, y, z))
MPOS = ls(-3.4, 5.2); MFACE = math.pi          # ticket machine, front towards the track (-y)
TEX = os.path.join(HERE, 'tex')

# ------------------------------------------------------------------ textures (English, drawn here)
def textures():
    lkit.tex_dir(TEX); lf.TEXDIR = TEX
    def phone(name, title, body, accent=(31, 181, 164)):
        def draw(img, d, F):
            d.rounded_rectangle((0, 0, 479, 1012), 56, fill=(9, 16, 24, 255))
            d.rectangle((0, 70, 479, 190), fill=accent + (255,)); d.text((36, 102), title, font=F(52, 850), fill=(4, 22, 27, 255))
            body(d, F)
        return lf.png(name, 480, 1013, draw)
    def btn(d, F, y, label, fill=(246, 196, 25), col=(17, 22, 27)):
        d.rounded_rectangle((44, y, 436, y + 130), 65, fill=fill + (255,)); d.text((240, y + 65), label, font=F(54, 900), fill=col + (255,), anchor='mm')
    S_ = {}
    S_['checkin'] = phone('ph_checkin', 'My trip', lambda d, F: (d.text((44, 290), 'Bus 5C', font=F(64, 900), fill=(232, 244, 246, 255)), d.text((44, 378), 'from this stop', font=F(44, 700), fill=(190, 206, 212, 255)), btn(d, F, 560, 'CHECK IN')))
    def wait(d, F):
        d.text((240, 330), 'Checking in', font=F(62, 900), fill=(232, 244, 246, 255), anchor='mm')
        for i in range(12):
            a = i / 12 * 2 * math.pi; r = 90; cx, cy = 240, 560; c = int(60 + 190 * i / 11)
            d.ellipse((cx + r * math.cos(a) - 14, cy + r * math.sin(a) - 14, cx + r * math.cos(a) + 14, cy + r * math.sin(a) + 14), fill=(c, c, 255, 255))
        d.text((240, 760), 'Please wait', font=F(46, 750), fill=(200, 214, 220, 255), anchor='mm')
    S_['wait'] = phone('ph_wait', 'My trip', wait)
    def ok(d, F):
        d.ellipse((140, 300, 340, 500), fill=(47, 174, 110, 255)); d.line((190, 400, 230, 445, 295, 355), fill=(255, 255, 255, 255), width=22, joint='curve')
        d.text((240, 590), 'Checked in', font=F(76, 900), fill=(232, 244, 246, 255), anchor='mm')
        d.text((240, 680), 'Have a good trip', font=F(44, 750), fill=(200, 214, 220, 255), anchor='mm')
    S_['ok'] = phone('ph_ok', 'My trip', ok, accent=(47, 174, 110))
    def ticket(d, F):
        d.rounded_rectangle((36, 260, 444, 760), 30, fill=(250, 247, 238, 255))
        d.text((64, 286), 'SINGLE TICKET', font=F(40, 900), fill=(31, 140, 128, 255)); d.text((64, 338), '1 adult', font=F(72, 900), fill=(17, 22, 27, 255))
        d.text((64, 432), '2 zones', font=F(48, 800), fill=(60, 70, 80, 255)); d.text((64, 500), 'Valid until', font=F(40, 750), fill=(60, 70, 80, 255)); d.text((64, 545), '18:51', font=F(80, 900), fill=(20, 120, 80, 255))
        for i in range(8):
            for j in range(8):
                if (i * 7 + j * 13 + i * j) % 3: d.rectangle((286 + i * 16, 620 + j * 16, 300 + i * 16, 634 + j * 16), fill=(17, 22, 27, 255))
    S_['ticket'] = phone('ph_ticket', 'My tickets', ticket, accent=(47, 174, 110))
    def app(d, F):
        for i, (a, b) in enumerate((('Single ticket', '1 adult · 2 zones'), ('Day pass', '24 hours'), ('City Pass', 'zones 1-4'))):
            y = 270 + i * 190; hi = i == 0
            d.rounded_rectangle((36, y, 444, y + 160), 26, fill=(246, 196, 25, 255) if hi else (214, 230, 234, 255))
            col = (17, 22, 27, 255)
            d.text((64, y + 22), a, font=F(54, 900), fill=col); d.text((64, y + 92), b, font=F(40, 750), fill=col)
    S_['app'] = phone('ph_app', 'Buy ticket', app)
    import shutil; shutil.copy(os.path.join(TEX, 'ph_checkin.png'), os.path.join(TEX, 'phone.idleBus.png'))   # lkit.figure's default screen
    lkit.tex_mat('ph_checkin'); [lkit.tex_mat(k) for k in ('ph_wait', 'ph_ok', 'ph_ticket', 'ph_app')]
    # fine slips (the real slip says KONTROLAFGIFT; the English line under it)
    def slipimg(name, where, amount, head):
        def draw(img, d, F):
            d.rectangle((0, 0, 599, 839), fill=(250, 247, 238, 255)); d.rectangle((0, 0, 599, 120), fill=head + (255,))
            d.text((36, 22), 'KONTROLAFGIFT', font=F(50, 900), fill=(17, 22, 27, 255)); d.text((36, 80), 'Control fee', font=F(28, 650), fill=(17, 22, 27, 255))
            d.text((36, 170), where, font=F(46, 800), fill=(75, 85, 96, 255))
            for i, ln in enumerate(('Date  14.03.2026   08:42', 'No valid ticket shown', 'Inspector ID 0417')):   # small print (Mads 21 Dec: real-looking)
                d.text((36, 252 + i * 54), ln, font=F(30, 600), fill=(88, 96, 104, 255))
            d.text((36, 480), 'AMOUNT', font=F(30, 800), fill=(75, 85, 96, 255)); d.text((36, 520), amount, font=F(150 if len(amount) <= 7 else 112, 900), fill=(17, 22, 27, 255))
            d.text((36, 740), 'Pay within 14 days', font=F(30, 650), fill=(75, 85, 96, 255))
        return lf.png(name, 600, 840, draw)
    slipimg('slip_metro', 'Metro', '750 kr.', (31, 181, 164)); slipimg('slip_bus', 'City bus', '1,000 kr.', (246, 196, 25))
    RULES = ['Ticket ready before you board', 'Phone ticket has to arrive', 'Cover every zone', 'Keep your phone alive', "You can't fix it afterwards", 'Everyone needs their own ticket']
    for i, r in enumerate(RULES):
        def draw(img, d, F, i=i, r=r):
            d.rounded_rectangle((0, 0, 399, 559), 26, fill=(14, 26, 40, 255)); d.rounded_rectangle((8, 8, 391, 551), 22, outline=(246, 196, 25, 255), width=6)
            d.text((200, 190), str(i + 1), font=F(240, 900), fill=(246, 196, 25, 255), anchor='mm')
            words = r.split(); lines = []; cur = ''
            for w in words:
                if len(cur + ' ' + w) > 13 and cur: lines.append(cur); cur = w
                else: cur = (cur + ' ' + w).strip()
            lines.append(cur)
            for j, ln in enumerate(lines): d.text((200, 380 + j * 52), ln, font=F(44, 800), fill=(240, 236, 226, 255), anchor='mm')
        lf.png('rule%d' % (i + 1), 400, 560, draw)
    MCH = {}
    MCH['single'] = lf.screen_img('mscr_single', 'TICKETS', [('Single ticket', '1 adult · 2 zones', True), ('Day pass', '24 hours', False), ('City Pass', 'zones 1-4', False)])
    MCH['day'] = lf.screen_img('mscr_day', 'TICKETS', [('Single ticket', '1 adult · 2 zones', False), ('Day pass', '24 hours', True), ('City Pass', 'zones 1-4', False)])
    return S_, MCH

# ------------------------------------------------------------------ build
F = {}; PW = []; SETS = {}
COLS = ['gYou', 'gLav', 'gCoral', 'gCream', 'gYel']
def build(ids, mblur):
    cam = base16(mblur)                          # street (Reel 6 daylight) + camera + world
    S['cam'] = cam; cam.data.sensor_width = 36; cam.data.clip_start = 0.03
    lf.extra_materials()
    SCR, MCH = textures(); SETS['mch'] = MCH
    lf.build_station(LS); lf.build_machine(MPOS, MFACE)
    if hum_en.props_on(): hum_en.real_machine(MPOS, MFACE)     # the approved real ticket machine (pipeline3d/props)
    stairs()
    SETS['gate'] = ghost_gate(ls(-1.0, 8.2))
    if not hum_en.on():
        for i, c in enumerate(COLS): PW.append(build_pawn('p%d' % i, M[c], scarf=(i == 0)))
        F['you'] = figure('fyou', M['gYou'], scarf=True, phone=True)
        F['tour'] = figure('ftour', M['gBlue'], phone=True)
        for P in (F['you'], F['tour']): fix_phone(P)
    F['case'] = box('suitcase', (0.42, 0.26, 0.6), (0, 0, -60), M['gCoral'], bevel=0.05)
    cyl('case_h', 0.015, 0.4, (0, 0.0, 0.5), M['msteel'], F['case'])
    lf.build_hand_phone({'checkin': SCR['checkin'], 'wait': SCR['wait'], 'ok': SCR['ok'], 'ticket': SCR['ticket'], 'app': SCR['app']})
    if hum_en.on():      # after the hand phone: their phone screens copy its display-glass material
        for i, spec in enumerate(hum_en.PASS): PW.append(hum_en.build('p%d' % i, spec, phone=(i == 0)))
        F['you'] = hum_en.build('fyou', hum_en.HER, phone=True)
        F['tour'] = hum_en.build('ftour', hum_en.TOUR, phone=True)
        F['case_a'] = hum_en.pull_rig(F['tour'], F['case'], 'l')     # she pulls her case with her left hand
    SETS['bus'] = build_bus('Bus'); cut_bus_doors(SETS['bus'])
    SETS['desk'] = set_desk(); desk_props()
    if hum_en.on(): F['insp'] = hum_en.build('insp', ('insp_b', {}), inspector='bus')     # black jacket, ID card, body camera (bus + metro)
    else: insp = build_pawn('insp', M['uni']); dress_inspector(insp); F['insp'] = insp
    build2(); build3()

def fix_phone(P):
    """lkit.figure's screen lies 90 degrees turned on the phone: stand it upright (image up = phone up, facing the head)
    and make the phone 70 % size so it does not cover her face"""
    from mathutils import Matrix
    sc = P['screen']; sc.rotation_mode = 'QUATERNION'
    sc.rotation_quaternion = (Matrix.Rotation(math.radians(-90), 4, 'Y') @ Matrix.Rotation(math.radians(-90), 4, 'Z')).to_quaternion()
    P['ph'].scale = (0.7, 0.7, 0.7)

def stairs():
    """stairs down into the station at the back of the platform: the way in, with no gates"""
    r = lf.ST['root']
    for i in range(12): box('stair', (3.2, 0.36, 0.2), (-1.0, 9.0 + i * 0.36, 0.1 + i * 0.2), M['stfloor'], r)
    for sx in (-2.65, 0.65):
        rail = box('stair_rail', (0.05, 4.6, 0.05), (sx, 11.0, 2.0), M['inpole'], r); rail.rotation_euler = (math.atan2(2.4, 4.3), 0, 0)
        for i in range(4): cyl('stair_post', 0.025, 0.95, (sx, 9.2 + i * 1.3, 0.55 + i * 0.73), M['inpole'], r)
    box('stair_light', (3.0, 0.1, 0.06), (-1.0, 12.8, 4.35), M['warmstrip'], r)     # under the ceiling (z 4.5): at 3.2 her head went through it

def ghost_gate(o):
    """a ticket gate drawn as a faint red hologram: shown, then it dissolves ('there are often no gates')"""
    m = mat('ghost', (0.9, 0.3, 0.25), 0.4, emit=(1.0, 0.3, 0.22), es=4.0, alpha=0.3)
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    g = empty('gate', o)
    for dx in (-0.62, 0.62): box('gate_post', (0.16, 1.2, 1.0), (dx, 0, 0.5), m, g, bevel=0.03)
    for dx in (-0.29, 0.29): box('gate_flap', (0.5, 0.03, 0.45), (dx, 0.0, 0.72), m, g)
    for o in g.children:
        wf = o.modifiers.new('wf', 'WIREFRAME'); wf.thickness = 0.022; wf.use_even_offset = True
    return {'root': g, 'mat': m}

DK = {}
PARK = []          # props that every shot starts with out of sight
def desk_props():
    DK['metro'] = slip('sl_metro', 'slip_metro'); DK['bus'] = slip('sl_bus', 'slip_bus')
    DK['four'] = [slip('sl_four%d' % i, 'slip_metro') for i in range(4)]
    DK['rules'] = [slip('sl_rule%d' % i, 'rule%d' % (i + 1), w=0.4, h=0.56) for i in range(6)]
    DK['fine'] = slip('sl_fine', 'slip_bus')
    for o in [DK['metro'], DK['bus'], DK['fine']] + DK['four'] + DK['rules']: o.location = (0, 0, -60); PARK.append(o)

# ------------------------------------------------------------------ pose helpers
def cut_bus_doors(B):
    """the Reels' bus has door leaves over a glowing panel; cut real doorways so a figure steps into the bus, not through its side"""
    body = B['body']; kids = list(body.children)
    targets = [o for o in kids if o.name.startswith(('b_shell', 'b_skirt')) or (o.name.startswith('b_win') and o.location.y < 0)]
    for cx, w in ((2.85, 1.2), (-0.5, 1.4)):
        c = box('d_cut', (w - 0.1, 1.55, 1.85), (cx, -0.675, 0.47 + 0.925), M['dark'], body); c.hide_render = True; c.display_type = 'WIRE'   # 1.4 m deep: a figure (and her phone arm) fits in the doorway (it sank into the solid body before)
        for o in targets:
            md = o.modifiers.new('door_cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c
            try: md.solver = 'EXACT'
            except Exception: pass
        box('d_floor', (w - 0.1, 1.55, 0.03), (cx, -0.675, 0.47), M['dark'], body)
    for o in kids:
        if o.name.startswith('d_glow'): o.location.y = 0.11      # the lit interior at the back of the doorway
        if o.name.split('.')[0] in ('d_l', 'd_r'):   # leaves span the whole doorway (stopped 13 cm above its floor)
            o.scale.z = 1.85 / 2.0; o.location.z = 0.47 + 0.925
    for we in B['wheels']:                                          # front axle behind the front door, as on a real city bus
        if we.location.x > 0: we.location.x = 1.35

def park():
    far = Vector((0, 0, -100))
    for P in PW: kit.pose_pawn(P, far)
    for k in ('you', 'tour', 'insp'): kit.pose_pawn(F[k], far)
    F['case'].location = far if 'case_a' not in F else Vector((0, 0, 0.3))
    if 'case_a' in F: F['case_a'].location = far
    for o in PARK: o.location = far; o.scale = (1, 1, 1)
    for P in KIDS: kit.pose_pawn(P, far)
    if 'field' in SETS: pose_field(SETS['field']['all'], 0, {})
    lf.pose_close_phone(far, 0, 0, 0)
    pose_bus(SETS['bus'], -200, 0)
    SETS['gate']['root'].location = far
    lf.pose_train(0, 0)
    lf.pose_machine(0, [0] * 5, light_k=0)
    rim = globals().get('P3', {}).get('rim')
    if rim is not None: rim.location = far; rim.data.energy = 0

def mw(local):
    return lf.MC['root'].matrix_world @ Vector(local)

def stand(P, loc, face, t, seed=0.0):
    b, tl = idle(t, seed); kit.pose_pawn(P, loc, face=face, bob=max(0.0, b), tilt=tl)

def face_to(a, b): return math.atan2(b[1] - a[1], b[0] - a[0])

def walker(P, t, t0, pts, speed=1.35, face1=None, face0=None):
    w = lf.walk(t, t0, pts, speed=speed, face0=face0, face1=face1); lf.pose_walker(P, w); return w

def to_world(pts): return [tuple(LS + Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))) for p in pts]

def board_metro(frm, door_x, inside, aisle=False):
    pts = lf.metro_in(frm, door_x, inside)
    if aisle and abs(inside[0] - door_x) > 0.8:     # along the aisle first, then step in: the straight line went through the pole at door +-1.0
        pts.insert(4, (inside[0], -0.95, 0.06))     # -0.95: deep enough that the sideways step clears the door frame
    return to_world(pts)

QUEUE = [(-2.75, 4.2), (-1.9, 3.6), (-2.45, 2.95), (-1.5, 2.6), (-3.35, 2.35)]     # 0.85 m or more apart (pawn bases 0.38: they stood inside each other)
# where the five stand inside the metro: one row down the aisle, clear of the poles at x = +-1.0, y = -1.3 (lf.build_train)
# and 0.95 m or more apart (pawn base radius 0.38); the far spots are taken first so nobody walks through anybody
# (the clip check found her standing inside a pole for 9 s at the end, and the queue walking through each other)
INSIDE = [(1.6, -1.45), (0.45, -1.45), (-2.5, -1.45), (-1.55, -1.45), (-0.5, -1.45)]
FIVE_GO = 4.3            # the five set off for the train door right after the first ticket is taken
# who boards when and where they stand: worked out by a 2D walk simulation (lf.walk pacing) so that every pair stays
# 0.8 m or more apart, centre to centre, the whole way through the one door (clip check: they walked through each other)
FIVE_BOARD = {3: (0.0, INSIDE[0]), 2: (0.0, INSIDE[2]), 4: (0.5, INSIDE[1]), 1: (1.2, INSIDE[3]), 0: (1.3, INSIDE[4])}
END_BOARD = {0: (385.3, INSIDE[0]), 2: (385.7, INSIDE[2]), 1: (386.0, INSIDE[1]), 4: (386.4, INSIDE[3]), 3: (386.9, INSIDE[4])}
def five_at_machine(t, walk=False):
    for i, P in enumerate(PW):
        q = ls(*QUEUE[i]); f = face_to(q, MPOS) if i else math.pi / 2 + 0.25
        t0, spot = FIVE_BOARD[i]
        if walk and t > FIVE_GO + t0 - 0.35:     # one continuous camera shot now: they walk on from where they queued
            walker(P, t, FIVE_GO + t0, board_metro(QUEUE[i], 0.0, spot, aisle=True), speed=1.7, face0=f, face1=math.pi / 2)
        else: stand(P, q, f, t, i)

def tickets_printing(t, t_print, t_take=None):
    printed = [clamp((t - (t_print + i * 0.45)) / 0.9) for i in range(5)]
    taken = [clamp((t - t_take) / 0.55)] if t_take is not None else []
    printing = t_print - 0.2 < t < t_print + 2.6
    lf.pose_machine(t, printed, taken=taken, light_k=rm(t, t_print - 0.4, t_print) * (1 - 0.5 * rm(t, t_print + 3.0, t_print + 3.6)), printing=printing, take_to=(0.05, 0.9, 1.15))

def bus_arrive(t, t0, t1, door_t=None, leave_t=None):
    """bus brakes into the stop (front door at x = 2.85), doors open at door_t, leaves at leave_t"""
    D = 14.0; T = t1 - t0; v0 = 2 * D / T                     # drives in at a steady ~25 km/h, then brakes evenly to a stop
    u = rm(t, t0, t1); x = -D * (1 - u) ** 2 if t >= t0 else -D - v0 * (t0 - t)   # (was eo over 48 m: 0 -> 37 m/s in one frame)
    pitch = 0.012 * math.sin(rm(t, t1 - 0.25, t1 + 0.45) * math.pi)
    if leave_t is not None and t > leave_t:
        u = rm(t, leave_t, leave_t + 5.0); x = 30 * u * u
    door = 0.0
    if door_t is not None: door = eio(rm(t, door_t, door_t + 0.6)) * (1 - (eio(rm(t, leave_t - 1.0, leave_t - 0.4)) if leave_t else 0))
    pose_bus(SETS['bus'], x, x + 48, pitch=pitch, door=door)
    return x, door

CAM = {}
# ---- camera: the shot code proposes a framing (shoot); the camera plan (camplan.py, cam.py presets) decides ----
# shoot() only records the legacy framing for this frame (LEG). After the shot function has posed the scene, _pose()
# asks the plan for the camera: plan segments that say legacy() use LEG as it is; the others are cam.py presets
# (hand-overs, one-move oners, screen/slip/blur transitions) built from framings in camtable.json (the legacy camera
# of every frame, written by `CAMLOG=camtable.json CHECK_STEP=1 shots.py -- check 25 1 all`, then camplan.py --table).
LEG = {}
CAMLOG = [] if os.environ.get('CAMLOG') else None
def shoot(loc, target, lens, fstop, focus, t, shake=0.6, jolt=None):
    LEG.update(loc=Vector(loc), tgt=Vector(target), lens=float(lens), fstop=float(fstop), focus=Vector(focus), shake=float(shake), jolt=jolt, t=t)
def _aim_from_plan(t):
    import camplan
    if 'camplan' not in kit.LOG:      # the run log says the plan was used (PC report: camplan segs 58, table frames 12090)
        kit.LOG['camplan'] = {'segs': len(camplan.PLAN), 'table': len(camplan.TABLE), 'on': os.environ.get('CAMPLAN', '1') != '0'}
    if CAMLOG is not None:
        CAMLOG.append([CUR.get('id'), round(t, 4), [round(v, 4) for v in LEG['loc']], [round(v, 4) for v in LEG['tgt']], LEG['lens'],
                       LEG['fstop'], [round(v, 4) for v in LEG['focus']], LEG['shake'], lkit.ENVNOW[0]])
    fr = camplan.frame(t, LEG) if os.environ.get('CAMPLAN', '1') != '0' else None
    if fr is None: loc, tgt, lens, fstop, focus, shake = LEG['loc'], LEG['tgt'], LEG['lens'], LEG['fstop'], LEG['focus'], LEG['shake']
    else: loc, tgt, lens, fstop, focus, shake = fr
    aim(S['cam'], Vector(loc), Vector(tgt), lens, fstop, Vector(focus), t, shake=shake, jolt=LEG.get('jolt'))
if CAMLOG is not None:
    import atexit; atexit.register(lambda: json.dump(CAMLOG, open(os.environ['CAMLOG'], 'w')))

def arc(t, a, b, p0, p1):
    return Vector(p0).lerp(Vector(p1), eio(rm(t, a, b)))

# ------------------------------------------------------------------ shots
def station_env():
    env('metro'); bpy.context.scene.view_settings.exposure = 0.45

def sh_c_five(t):
    station_env(); lf.pose_train(0.0, 1.0)
    if t < 3.9:          # A: five at the machine, the screen prints
        five_at_machine(t); tickets_printing(t, 1.0, t_take=Wd(2, 'took') + 0.05)
        c = arc(t, 0, 3.9, ls(-4.75, 1.45, 1.5), ls(-4.35, 1.85, 1.42))
        shoot(c, ls(-3.1, 4.8, 1.18), 30, 2.4, ls(-3.0, 4.5, 1.1), t, 0.5)
    elif t < 5.25:       # B: the tray, she takes the first ticket, four stay behind
        five_at_machine(t, walk=True); tickets_printing(t, 1.0, t_take=Wd(2, 'took') + 0.05)
        tr = mw(hum_en.remap('tray', (0, 0.45, 0.78))); k = eo(rm(t, 3.9, 5.25))
        shoot(tr + Vector((-0.5 + 0.08 * k, -0.68 + 0.1 * k, 0.4)) * hum_en.mk('tray'), tr, 45, 2.0 / hum_en.mk('tray'), tr, t, 0.3)
    elif t < 7.15:       # C: they get on, one after another, each with the step up
        tickets_printing(t, 1.0, t_take=Wd(2, 'took') + 0.05)
        five_at_machine(t, walk=True)
        c = arc(t, 5.25, 7.15, ls(5.2, 2.9, 1.65), ls(4.6, 2.5, 1.55))
        shoot(c, ls(-0.4, 0.4, 1.05), 32, 4.0, ls(0.0, 0.6, 1.0), t, 0.5)
    else:                # D: four slips land, the last one on "750"
        land = Wd(3, '750'); hits = [land - 0.24, land - 0.12, land, land + 0.12]
        spots = [(-0.55, 0.1, 0.25), (0.05, -0.12, -0.12), (0.62, 0.15, 0.18), (0.02, 0.32, 0.06)]
        for i, o in enumerate(DK['four']):
            x, y, rz = spots[i]; p = DO + Vector((x, y, 0.004 * (i + 1)))
            loc, rot, u = drop(t, hits[i] - 0.32, p + Vector((0.2, -0.3, 1.6)), p, rot_land=(0, 0, rz))
            o.location = loc if t >= hits[i] - 0.32 else Vector((0, 0, -100)); o.rotation_euler = rot
        k = eio(rm(t, 7.15, 9.8))
        shoot(DO + Vector((0.1, -1.55 + 0.25 * k, 2.1 - 0.3 * k)), DO + Vector((0.05, 0.1, 0)), 35, 3.5, DO, t, 0.3, jolt=slam(t, [land]))

def sh_c_why(t):
    station_env()
    five_at_machine(-50)  # nobody left on the platform
    for P in PW: kit.pose_pawn(P, Vector((0, 0, -100)))
    lf.pose_machine(t, [1] * 5, taken=[1], light_k=0.6)
    go = 10.2; u = rm(t, go, go + 6.0); lf.pose_train(26 * u * u, 1 - rm(t, 9.8, 10.2))
    tr = mw(hum_en.remap('tray', (0, 0.45, 0.78)))
    if t < 11.0:
        shoot(ls(2.6, 1.6, 0.7), ls(-3.6, 1.9, 1.15), 24, 5.0, ls(-3.4, 4.6, 0.9), t, 0.3)
    else:
        k = eo(rm(t, 11.0, 12.67))
        shoot(tr + Vector((-0.42 + 0.06 * k, -0.62 + 0.1 * k, 0.38 - 0.04 * k)) * hum_en.mk('tray'), tr, 45, 2.0 / hum_en.mk('tray'), tr, t, 0.25)

def sh_i_board(t):
    station_env(); lf.pose_train(0.0, 1.0)
    P = F['tour']; t0 = 12.35
    if 'case_a' in F: P['carry'] = 'l'
    w = walker(P, t, t0, board_metro((8.6, 3.0), 4.6, (4.1, -1.5)), speed=1.25, face1=math.pi - 0.3)
    lift = eo(rm(t, 15.4, 16.0)); pose_arm(P, 0.0, lift); phone_state(P, 'ph_app', None if lift < 0.5 else 'wait', t)
    fw = Vector((math.cos(w['face']), math.sin(w['face']), 0)); rt = Vector((math.sin(w['face']), -math.cos(w['face']), 0))
    if 'case_a' in F: hum_en.pull_case(F['case_a'], w, 'l')      # real people: she pulls it by the handle
    else: F['case'].location = w['loc'] + rt * 0.56 - fw * 0.15 + Vector((0, 0, 0.32 + w['bob'] * 0.3)); F['case'].rotation_euler = (0, 0, w['face'])   # beside her, standing on the floor (was half under it, 9 cm into her)
    for i, P2 in enumerate(PW[1:3]): stand(P2, ls(-5.5 - i * 1.2, 3.4 + i * 0.8), -0.4, t, i)
    if t < 15.0:
        c = arc(t, 12.67, 15.0, ls(10.5, 6.8, 1.7), ls(9.4, 5.6, 1.6))
        shoot(c, w['loc'] + Vector((-0.6, -0.5, 0.9)), 34, 3.5, w['loc'] + Vector((0, 0, 0.9)), t, 0.5)
    else:                # over her shoulder inside the train: only now she starts buying
        show_phone_parts(P, False); who = ls(4.1, -1.5); f = math.pi / 2 + 0.25
        kit.pose_pawn(P, who, face=f)
        if 'case_a' in F: P['carry'] = None; hum_en.stand_case(F['case_a'], who + Vector((0.55, 0.28, 0.02)), f)
        else: F['case'].location = who + Vector((0.55, 0.28, 0.32))
        lf.PH['arm'].data.materials[0] = M['gBlue']
        eye, tg, ph = lf.pose_close_phone(who, f, max(0.02, rm(t, 15.0, 15.5)), t, 'app', press=rm(t, 16.6, 17.05))
        ots(eye, tg, ph, t, 15.3, 16.6)

def sh_i_slips(t):
    env('dark')
    l1 = Wd(7, '750'); l2 = Wd(7, '1,000')
    for o, p, land, rz in ((DK['metro'], DO + Vector((-0.42, 0.0, 0.004)), l1, 0.1), (DK['bus'], DO + Vector((0.42, 0.04, 0.008)), l2, -0.08)):
        if o is DK['metro']:            # paper drifting down through the frame from the first frame, landing on its word
            u = rm(t, 17.49, land); d = 1 - u ** 1.7; w = (1 - u) ** 2
            o.location = p + Vector((0.12 * math.sin(u * 5.0) * w, -0.2 * d, 0.6 * d)); o.rotation_euler = (0.45 * math.sin(u * 4.0) * w, 0.3 * math.cos(u * 3.0) * w, rz + 0.9 * w); continue
        loc, rot, u = drop(t, land - 0.32, p + Vector((0.25, -0.4, 1.6)), p, rot_land=(0, 0, rz))
        o.location = loc if t >= land - 0.32 else Vector((0, 0, -100)); o.rotation_euler = rot
    jolt = slam(t, [l1, l2])
    if t < 21.3:
        k = eio(rm(t, 17.49, 21.3))
        shoot(DO + Vector((-0.42, -1.25 + 0.2 * k, 1.5 - 0.15 * k)), DO + Vector((-0.42, 0.0, 0)), 40, 3.0, DO + Vector((-0.42, 0, 0)), t, 0.3, jolt=jolt)
    else:
        k = eio(rm(t, 21.3, 24.43))
        shoot(DO + Vector((0.15 - 0.1 * k, -1.7 + 0.15 * k, 1.9 - 0.1 * k)), DO + Vector((0.05, 0.02, 0)), 38, 3.5, DO, t, 0.3, jolt=jolt)

def sh_i_rules(t):
    env('dark')
    t0 = Wd(8, '6')
    for i, o in enumerate(DK['rules']):
        p = DO + Vector((-1.25 + i * 0.5, 0.0, 0.004)); land = min(t0, 24.75) + i * 0.2
        loc, rot, u = drop(t, land - 0.3, p + Vector((0.6, -0.8, 1.1)), p, rot_air=(0.3, 0.2, 0.9), rot_land=(0, 0, 0.03 * ((i * 7) % 3 - 1)), dur=0.3)
        o.location = loc if t >= land - 0.3 else Vector((0, 0, -100)); o.rotation_euler = rot
    ti = Wd(9, 'inspection'); tf = Wd(9, 'fine')
    P = F['insp']; base = DO + Vector((1.9, 0.15, 0)); s = 0.42
    if t >= ti - 0.35:
        u = rm(t, ti - 0.35, ti); z = 1.2 * (1 - u * u)
        kit.pose_pawn(P, base + Vector((0, 0, z)), face=-math.pi / 2 + 0.3, squash=0.25 * math.sin(rm(t, ti, ti + 0.2) * math.pi))
        P['root'].scale = (s, s, s)
    o = DK['fine']; p = DO + Vector((2.55, 0.05, 0.004))
    loc, rot, u = drop(t, tf - 0.3, p + Vector((0.4, -0.5, 1.0)), p, rot_land=(0, 0, -0.12), dur=0.3)
    o.location = loc if t >= tf - 0.3 else Vector((0, 0, -100)); o.rotation_euler = rot; o.scale = (0.75, 0.75, 1)
    jolt = slam(t, [t0, tf], amp=0.03)
    if t < 27.7:
        k = eio(rm(t, 24.43, 27.7))
        shoot(DO + Vector((0.0, -2.0 + 0.2 * k, 2.6 - 0.15 * k)), DO + Vector((0.0, 0.12, 0)), 30, 4.0, DO, t, 0.3, jolt=jolt)
    else:
        k = eio(rm(t, 27.7, 31.0))
        shoot(DO + Vector((0.6 + 1.2 * k, -2.3 + 0.4 * k, 1.9 - 0.4 * k)), DO + Vector((0.6 + 1.5 * k, 0.1, 0.1)), 34, 3.5, DO + Vector((1.9 * k, 0.1, 0)), t, 0.3, jolt=jolt)

STOP_P = Vector((2.85, -4.25, 0.15))
OTS_LENS = 46     # over-the-shoulder phone shots: the screen big enough to read
def ots(eye, tg, ph, t, a, b, amt=1.0, fstop=2.4, blur=0.2):
    """over-the-shoulder shot with a push-in on the screen (council 3 Dec: keep the angle, make the screen readable):
    the camera dollies 30 % of the way to the phone and zooms 46 -> 54 mm between a and b, landing on the action word"""
    k = eio(rm(t, a, b)) * amt
    shoot(eye.lerp(ph, 0.30 * k), tg.lerp(ph, 0.12 * k), OTS_LENS + 8.0 * k, fstop, ph, t, blur)
def sh_r1_stop(t):
    env('day')
    bus_arrive(t, 33.3, 37.4, door_t=Wd(10, 'board') + 0.35)
    P = F['you']
    # one camera shot now (10 Dec): one phone the whole scene (the close-up rig), and she turns smoothly to look down
    # the street the bus comes from instead of snapping round at the old cut
    kf = eio(rm(t, 35.5, 36.3)); f = math.pi / 2 - 0.15 + 0.9 * kf
    b, tl = idle(t); kit.pose_pawn(P, STOP_P, face=f, bob=max(0, b) * (1 - kf), tilt=tl * (1 - kf))
    show_phone_parts(P, False)
    eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, 'ticket')
    if t < 36.3:
        c = arc(t, 33.49, 36.3, Vector((10.5, -9.5, 1.1)), Vector((9.6, -8.7, 1.2)))
        shoot(c, Vector((0.5, -3.2, 1.4)), 30, 4.0, STOP_P + Vector((0, 0, 1)), t, 0.5)
    else:                # her phone, over her shoulder: the ticket is there before the bus door opens
        ots(eye, tg, ph, t, 36.3, 37.6)

def show_phone_parts(P, on):
    if hum_en.show_phone_parts(P, on): return
    for k in ('ph', 'screen', 'arm', 'elb', 'fore', 'hand'):      # the elbow ball too (it floated at her side under the close-up rig)
        o = P[k]; o.hide_render = not on
        for ch in o.children: ch.hide_render = not on


def stairs_z(y):
    """top of the stair step under a figure (local y), eased onto the next step over the last third of each tread"""
    s = (y + 0.28 - 8.82) / 0.36      # sampled behind her centre: the cone's back edge stays on its step instead of sinking
    if s < 0: return 0.0
    i = min(11, int(s)); fr = s - i
    z = 0.2 + 0.2 * i
    if i < 11: z += 0.2 * eio(clamp((fr - 0.5) / 0.5))
    return z

def stair_walker(P, t, t0, pts, speed=1.3, face1=None):
    w = lf.walk(t, t0, pts, speed=speed, face1=face1)
    if hum_en.is_h(P):          # real people: feet land on the steps (human.pose ground=), the root stays at platform level
        w['loc'].z = LS.z; P['ground'] = STAIR_F; lf.pose_walker(P, w); return w
    y = w['loc'].y - LS.y
    if 8.3 < y < 13.4 and abs(w['loc'].x - LS.x + 1.0) < 1.7:
        z = stairs_z(y) if y >= 8.6 else 0.2 * eio(clamp((y - 8.3) / 0.3))     # eased off the last step (was a 0.2 m drop in one frame)
        w['loc'].z = LS.z + z + 0.02; w['bob'] *= 0.35     # the steps already lift and drop her
    lf.pose_walker(P, w); return w

STAIR_F = hum_en.stair_ground(LS)
def stairs_path(end):
    # real people: straight on off the last step before turning (turning on a step made the body pop, frame check)
    off = [tuple(ls(-1.0, 8.3, 0.0))] if hum_en.on() and end[1] < 8.3 and abs(end[0] + 1.0) > 0.3 else []
    return [tuple(ls(-1.0, 13.2, 2.45)), tuple(ls(-1.0, 9.0, 0.0))] + off + [tuple(ls(*end))]

def sh_r1_open(t):
    station_env()
    k = eo(rm(t, 38.3, 41.0)); lf.pose_train(-45 * (1 - k), rm(t, 41.0, 41.6))
    ends = [(-4.6, 1.5), (5.6, 2.6), (-9.0, 1.8), (-5.6, 4.6)]     # (2.6, 2.7) walked through the camera, (4.6, 1.6) brushed it, (-6, 3.6) the machine
    t0s = [33.2, 34.2, 35.2, 36.4]     # 0.95 m or more apart all the way (2D walk simulation; two walked through each other)     # already spread down the stairs when the scene starts, she comes last (nobody waits stacked at the top)
    for i, P in enumerate(PW[1:]):
        stair_walker(P, t, t0s[i], stairs_path(ends[i]), speed=1.3, face1=-math.pi / 2)
    g = SETS['gate']; gt = Wd(12, 'gates'); g['root'].location = ls(-1.0, 7.4)
    a = (1 - rm(t, gt, gt + 0.5)) * rm(t, 41.3, 41.6) if t < 43.0 else 0.0     # the gate that isn't there
    bs = g['mat'].node_tree.nodes.get('Principled BSDF'); bs.inputs['Alpha'].default_value = a; bs.inputs['Emission Strength'].default_value = 6 * a
    if a <= 0: g['root'].location = ls(0, -400)     # out of the way while unseen (a passenger walked through the invisible posts)
    op = eio(rm(t, 41.45, 41.75))      # the flaps slide open into the posts as she reaches them (she walked through them)
    for o in g['root'].children:
        if o.name.startswith('gate_flap'):
            sx = 1.0 - 0.9 * op; o.scale.x = sx; o.location.x = math.copysign(0.54 - 0.25 * sx, o.location.x)     # outer edge stays at 0.54
    if t < 43.0:     # one camera shot now (10 Dec camera rules): she comes down the stairs first and walks through the gate
        stair_walker(PW[0], t, 37.43, stairs_path((-1.0, 7.4)) + [tuple(ls(-1.0, 4.5)), tuple(ls(-0.4, 2.0))], speed=1.3)
    if t < 41.3:
        c = arc(t, 38.24, 41.3, ls(-10.5, 8.0, 2.6), ls(-9.8, 7.6, 2.4))
        shoot(c, ls(-0.5, 7.0, 1.0), 24, 5.0, ls(-1.0, 7.0, 0.8), t, 0.5)
    elif t < 43.0:
        shoot(ls(1.6, 4.6, 0.75), ls(-1.0, 7.6, 0.85), 30, 3.2, ls(-1.0, 7.4, 0.8), t, 0.35)
    else:
        who = ls(-0.4, 1.7); f = -math.pi / 2 + 0.35      # left of the door: she walks off to the right, away from the camera at her left shoulder
        tw = Wd(13, 'get') - 1.35
        if t < tw:
            kit.pose_pawn(PW[0], who, face=f); lf.pose_close_phone(who, f, 1.0, t, 'ticket')
        else:        # she walks on with the phone and lowers it as she reaches the door
            w = walker(PW[0], t, tw, board_metro((-0.4, 1.7), 0.0, (0.5, -1.5)), speed=1.3, face1=math.pi / 2, face0=f)
            lf.pose_close_phone(w['loc'], w['face'], 1 - rm(t, tw + 0.2, tw + 0.9), t, 'ticket')
    if 43.0 <= t < 45.9:   # her phone: the ticket is there
        eye, tg, ph = lf.close_rig(who, f)[:3]
        ots(eye, tg, ph, t, 43.0, 44.6)
    elif t >= 45.9:        # and she gets on
        w = lf.walk(t, tw, board_metro((-0.4, 1.7), 0.0, (0.5, -1.5)), speed=1.3, face1=math.pi / 2, face0=f)
        c = arc(t, 45.9, 47.86, ls(1.9, 4.4, 1.6), ls(1.6, 3.9, 1.5))
        shoot(c, ls(0.0, -0.5, 1.1), 34, 3.5, w['loc'] + Vector((0, 0, 0.9)), t, 0.4)

def machine_screen(key):
    lf.set_image(lf.MC['scr_mat'], SETS['mch'][key])

def sh_r1_buy(t):
    station_env(); lf.pose_train(0, 0)
    if t < 51.6:     # the machine: single ticket, then day pass
        stand(PW[0], ls(*QUEUE[0]), math.pi / 2 + 0.25, t)
        lf.pose_machine(t, [0] * 5, light_k=0.0)
        machine_screen('day' if t >= Wd(14, 'day') else 'single')
        sc = mw(hum_en.remap('scr', (0, 0.31, 1.36))); k = eio(rm(t, 47.86, 51.6))
        shoot(mw(hum_en.remap('scr', (0.35 - 0.2 * k, 1.35 - 0.25 * k, 1.42))), sc, 45, 2.6 / hum_en.mk('scr'), sc, t, 0.25)
    elif t < 53.74:  # or the app
        who = ls(-1.6, 3.4); f = 2.36
        kit.pose_pawn(PW[0], who, face=f); lf.pose_machine(t, [0] * 5, light_k=0.3)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'app')
        ots(eye, tg, ph, t, 51.6, 53.0, fstop=2.2)
    else:            # either way, the same rules: she walks to the train, ticket on the phone, the machine glowing behind
        P = F['you']
        w = walker(P, t, 53.6, [tuple(ls(-2.35, 4.25)), tuple(ls(-1.9, 3.2)), tuple(ls(-1.4, 2.1))], speed=0.85)
        pose_arm(P, 0.25, 0.1); phone_state(P, 'ph_ticket', 'ok', t)   # held low in front of her, out to her right
        lf.pose_machine(t, [0] * 5, light_k=0.7)
        # seen from her right-front (council 3 Dec): the phone edge-on in front of her body, never a black slab facing us
        c = arc(t, 53.74, 56.1, ls(-4.7, 0.1, 1.3), ls(-4.5, 0.25, 1.3))
        shoot(c, w['loc'] + Vector((-0.3, 0.5, 0.85)), 32, 3.2, w['loc'] + Vector((0, 0, 1.0)), t, 0.4)

def sh_r1_checkin(t):
    env('day')
    tc = Wd(16, 'check'); tf = Wd(16, 'finished'); tb = Wd(16, 'board', 0)
    bus_arrive(t, 57.0, 60.9, door_t=61.0)
    f = math.pi / 2 - 0.15
    # one camera shot now (10 Dec): she stands, checks in, then walks on with the same phone and lowers it at the door
    P = F['you']; show_phone_parts(P, False)
    stand_p = Vector((2.85, -3.92, 0.15)); inside = Vector((2.85, -2.45, 0.15))
    loc, fc = walk_then_board(P, t, 61.45, tb - 0.2, STOP_P, stand_p, inside, f)
    scr = 'checkin' if t < tc + 0.25 else ('wait' if t < tf else 'ok')
    lf.pose_close_phone(loc, fc, 1 - rm(t, tb - 0.9, tb - 0.3), t, scr, press=rm(t, tc - 0.05, tc + 0.4))
    if t < 61.6:     # check in, wait for it, then it says yes
        eye, tg, ph = lf.close_rig(STOP_P, f)[:3]
        ots(eye, tg, ph, t, 56.3, tc, amt=0.7)
    else:            # only now she steps on, and the bus waits for her
        c = arc(t, 61.6, 63.89, Vector((6.6, -7.7, 1.4)), Vector((6.1, -7.2, 1.4)))
        shoot(c, Vector((2.85, -3.5, 1.15)), 32, 4.0, Vector((2.85, -3.7, 1.0)), t, 0.4)


# ================================================================== batch 2 (1:04 to 3:43): statistics, rules 2 to 6
KIDS = []
ZO = Vector((0, -430, 0))                      # zone tiles, beside the desk
def phone_png(name, title, body, accent=(31, 181, 164)):
    def draw(img, d, F):
        d.rounded_rectangle((0, 0, 479, 1012), 56, fill=(9, 16, 24, 255))
        d.rectangle((0, 70, 479, 190), fill=accent + (255,)); d.text((36, 102), title, font=F(52, 850), fill=(4, 22, 27, 255))
        body(d, F)
    return lf.png(name, 480, 1013, draw)

def textures2():
    T = {}
    for key, word, bg, fg in (('idle', 'Check in', (16, 56, 66), (255, 255, 255)), ('ok', 'OK', (22, 106, 64), (255, 255, 255)),
                              ('fejl', 'Error', (124, 28, 20), (255, 255, 255)), ('starter', 'Starting', (40, 46, 54), (214, 220, 228))):
        def rd(img, d, F, word=word, bg=bg, fg=fg):
            d.rectangle((0, 0, 512, 320), fill=(*bg, 255)); d.text((256, 160), word, font=F(118 if len(word) < 7 else 96, 900), fill=(*fg, 255), anchor='mm')
        lf.png('reader.' + key, 512, 320, rd)
    def error(d, F):
        d.ellipse((150, 290, 330, 470), fill=(224, 73, 61, 255)); d.text((240, 380), '!', font=F(130, 900), fill=(255, 255, 255, 255), anchor='mm')
        d.text((240, 560), 'Something went', font=F(48, 850), fill=(232, 244, 246, 255), anchor='mm'); d.text((240, 620), 'wrong', font=F(48, 850), fill=(232, 244, 246, 255), anchor='mm')
        d.rounded_rectangle((44, 720, 436, 840), 60, fill=(60, 72, 80, 255)); d.text((240, 780), 'Try again', font=F(48, 800), fill=(200, 210, 214, 255), anchor='mm')
    T['error'] = phone_png('ph_error', 'My trip', error, accent=(224, 73, 61))
    def paying(d, F):
        d.text((240, 330), 'Payment', font=F(52, 850), fill=(232, 244, 246, 255), anchor='mm'); d.text((240, 392), 'in progress', font=F(52, 850), fill=(232, 244, 246, 255), anchor='mm')
        for i in range(12):
            a = i / 12 * 2 * math.pi; r = 90; cx, cy = 240, 600; c = int(60 + 190 * i / 11)
            d.ellipse((cx + r * math.cos(a) - 14, cy + r * math.sin(a) - 14, cx + r * math.cos(a) + 14, cy + r * math.sin(a) + 14), fill=(255, c, 60, 255))
        d.text((240, 800), 'No ticket yet', font=F(36, 700), fill=(246, 196, 25, 255), anchor='mm')
    T['paying'] = phone_png('ph_paying', 'Buy ticket', paying)
    def slow(d, F):
        for i in range(4):
            h = 30 + i * 26; col = (246, 196, 25, 255) if i == 0 else (50, 62, 70, 255)
            d.rectangle((150 + i * 50, 380 - h, 186 + i * 50, 380), fill=col)
        d.text((240, 460), 'Slow connection', font=F(44, 800), fill=(232, 244, 246, 255), anchor='mm')
        d.rounded_rectangle((60, 560, 420, 600), 20, fill=(40, 52, 60, 255)); d.rounded_rectangle((60, 560, 200, 600), 20, fill=(246, 196, 25, 255))
        d.text((240, 670), 'Buying ticket...', font=F(46, 750), fill=(200, 214, 220, 255), anchor='mm')
    T['slow'] = phone_png('ph_slow', 'Buy ticket', slow)
    def fwdno(d, F):
        d.ellipse((150, 290, 330, 470), fill=(224, 73, 61, 255)); d.line((200, 340, 280, 420), fill=(255, 255, 255, 255), width=22); d.line((280, 340, 200, 420), fill=(255, 255, 255, 255), width=22)
        for j, ln in enumerate(('This ticket is', "for another", 'phone')): d.text((240, 560 + j * 60), ln, font=F(46, 800), fill=(232, 244, 246, 255), anchor='mm')
    T['fwdno'] = phone_png('ph_fwdno', 'My tickets', fwdno, accent=(224, 73, 61))
    def planner(d, F):
        for j, (a, b) in enumerate((('From', 'Airport'), ('To', 'City centre'))):
            y = 250 + j * 150; d.rounded_rectangle((36, y, 444, y + 120), 22, fill=(23, 63, 74, 255))
            d.text((64, y + 16), a, font=F(30, 650), fill=(150, 170, 178, 255)); d.text((64, y + 54), b, font=F(46, 850), fill=(232, 244, 246, 255))
        d.text((64, 590), 'Zones', font=F(34, 700), fill=(150, 170, 178, 255)); d.text((64, 630), '3 zones', font=F(70, 900), fill=(246, 196, 25, 255))
        d.rounded_rectangle((44, 780, 436, 900), 60, fill=(246, 196, 25, 255)); d.text((240, 840), 'Buy 3-zone ticket', font=F(40, 900), fill=(17, 22, 27, 255), anchor='mm')
    T['planner'] = phone_png('ph_planner', 'Journey planner', planner)
    def batt(d, F):
        d.rounded_rectangle((120, 330, 340, 470), 18, outline=(224, 73, 61, 255), width=12); d.rectangle((340, 375, 362, 425), fill=(224, 73, 61, 255))
        d.rectangle((136, 346, 152, 454), fill=(224, 73, 61, 255))
        d.text((240, 560), '1 %', font=F(90, 900), fill=(224, 73, 61, 255), anchor='mm'); d.text((240, 650), 'Battery low', font=F(40, 800), fill=(232, 244, 246, 255), anchor='mm')
    T['batt'] = phone_png('ph_batt', 'My tickets', batt, accent=(224, 73, 61))
    T['off'] = lf.png('ph_off', 480, 1013, lambda img, d, F: d.rounded_rectangle((0, 0, 479, 1012), 56, fill=(2, 3, 4, 255)))
    def crack(img, d, F):
        from PIL import Image
        base = Image.open(os.path.join(TEX, 'ph_ticket.png')).convert('RGBA'); img.paste(base, (0, 0))
        import random as R; r = R.Random(4)
        for k in range(14):
            x, y = 300 + r.randint(-30, 30), 520 + r.randint(-30, 30)
            for s_ in range(5):
                a = r.random() * 6.28; L = r.randint(60, 200); x2, y2 = x + L * math.cos(a), y + L * math.sin(a)
                d.line((x, y, x2, y2), fill=(235, 240, 245, 230), width=r.randint(2, 5)); x, y = x2, y2
    T['crack'] = lf.png('ph_crack', 480, 1013, crack)
    lf.png('dep_next', 400, 150, lambda img, d, F: (d.rectangle((0, 0, 399, 149), fill=(10, 14, 18, 255)), d.text((24, 22), '5C', font=F(64, 900), fill=(246, 196, 25, 255)), d.text((140, 22), 'Next bus', font=F(40, 700), fill=(240, 236, 226, 255)), d.text((140, 76), 'in 6 min', font=F(46, 900), fill=(246, 196, 25, 255))))
    def stamp(name, text, col):
        lf.png(name, 400, 400, stamp_draw(text, col))
    stamp('stamp_stands', 'FINE STANDS', (224, 73, 61)); stamp('stamp_ok', 'ACCEPTED', (47, 174, 110)); stamp('stamp_no', 'NOT ACCEPTED', (224, 73, 61))
    def paper(name, w, h, draw):
        def dr(img, d, F):
            d.rectangle((0, 0, w - 1, h - 1), fill=(250, 247, 238, 255)); draw(d, F)
        lf.png(name, w, h, dr)
    def shot(d, F):
        d.rounded_rectangle((90, 60, 510, 760), 40, fill=(9, 16, 24, 255)); d.rectangle((90, 110, 510, 190), fill=(31, 181, 164, 255))
        d.rounded_rectangle((120, 230, 480, 600), 20, fill=(250, 247, 238, 255)); d.text((140, 250), '1 adult', font=F(50, 900), fill=(17, 22, 27, 255))
        d.text((300, 800), 'SCREENSHOT', font=F(48, 900), fill=(75, 85, 96, 255), anchor='mm')
    paper('card_shot', 600, 840, shot)
    def printed(d, F):
        d.text((40, 40), 'E-TICKET', font=F(56, 900), fill=(17, 22, 27, 255)); d.text((40, 110), 'Print at home', font=F(34, 650), fill=(75, 85, 96, 255))
        d.text((40, 200), '1 adult · 2 zones', font=F(40, 800), fill=(17, 22, 27, 255))
        for i in range(10):
            for j in range(10):
                if (i * 7 + j * 13 + i * j) % 3: d.rectangle((300 + i * 24, 400 + j * 24, 321 + i * 24, 421 + j * 24), fill=(17, 22, 27, 255))
    paper('card_print', 600, 840, printed)
    def copy_(d, F):
        d.rounded_rectangle((60, 120, 540, 420), 30, fill=(31, 181, 164, 255)); d.text((100, 160), 'CITY PASS', font=F(58, 900), fill=(4, 22, 27, 255)); d.text((100, 240), 'zones 1-4', font=F(40, 700), fill=(4, 22, 27, 255))
        d.text((300, 600), 'COPY', font=F(120, 900), fill=(190, 186, 176, 255), anchor='mm')
    paper('card_copy', 600, 840, copy_)
    def receipt(d, F):
        d.text((40, 40), 'RECEIPT', font=F(56, 900), fill=(17, 22, 27, 255))
        for i, ln in enumerate(('Ticket machine · Central St.', '14.03.2026   08:31', '', 'Single ticket', '1 adult · 2 zones', 'Valid 90 minutes', '', 'Paid by card')):
            d.text((40, 152 + i * 60), ln, font=F(34, 650), fill=(88, 96, 104, 255))
        d.text((40, 700), 'PAID', font=F(60, 900), fill=(47, 174, 110, 255))
    paper('card_receipt', 600, 840, receipt)
    for k in range(6):
        def logd(img, d, F, k=k):
            d.rectangle((0, 0, 799, 599), fill=(8, 26, 32, 255)); d.rectangle((0, 0, 799, 90), fill=(246, 196, 25, 255))
            d.text((30, 18), 'LOG  25 Oct 2025', font=F(52, 850), fill=(17, 22, 27, 255))
            for i, tm in enumerate(('18:22:40', '18:22:43', '18:22:47', '18:22:50', '18:22:54')[:k]):
                y = 116 + i * 94; d.text((40, y), tm, font=F(56, 850), fill=(246, 196, 25, 255)); d.text((330, y + 4), 'ticket printed', font=F(48, 650), fill=(232, 244, 246, 255))
        T['log%d' % k] = lf.png('mscr_log%d' % k, 800, 600, logd)
    def slipc(img, d, F):
        d.rectangle((0, 0, 599, 839), fill=(250, 247, 238, 255)); d.rectangle((0, 0, 599, 120), fill=(246, 196, 25, 255))
        d.text((36, 22), 'KONTROLAFGIFT', font=F(50, 900), fill=(17, 22, 27, 255)); d.text((36, 80), 'Control fee', font=F(28, 650), fill=(17, 22, 27, 255))
        d.text((36, 170), 'City bus · child', font=F(46, 800), fill=(75, 85, 96, 255))
        d.text((36, 480), 'AMOUNT', font=F(30, 800), fill=(75, 85, 96, 255)); d.text((36, 520), '500 kr.', font=F(150, 900), fill=(17, 22, 27, 255))
    lf.png('slip_child', 600, 840, slipc)
    for n in (1, 2, 3, 4):      # map badges: dark pill, white 'ZONE n' (readable on red, blue and light blue)
        lf.png('zb_%d' % n, 520, 200, lambda img, d, F, n=n: (d.rounded_rectangle((4, 4, 515, 195), 96, fill=(9, 16, 24, 238)), d.text((260, 102), 'ZONE %d' % n, font=F(112, 900), fill=(255, 255, 255, 255), anchor='mm')))
    for n in (1, 2, 3, 4):
        lf.png('zl_%d' % n, 400, 400, lambda img, d, F, n=n: (d.text((200, 150), 'ZONE', font=F(70, 850), fill=(240, 236, 226, 255), anchor='mm'), d.text((200, 270), str(n), font=F(170, 900), fill=(240, 236, 226, 255), anchor='mm')))
    def t2(img, d, F):
        d.rounded_rectangle((0, 0, 1023, 569), 18, fill=(250, 247, 238, 255)); d.rectangle((0, 0, 1023, 96), fill=(31, 181, 164, 255))
        d.text((40, 20), 'SINGLE TICKET', font=F(52, 850), fill=(4, 22, 27, 255)); d.text((40, 150), '2 ZONES', font=F(150, 900), fill=(17, 22, 27, 255))
        d.text((40, 380), 'the smallest ticket', font=F(50, 650), fill=(75, 85, 96, 255))
    lf.png('tick2', 1024, 570, t2)
    return T

def alpha_plane(name, w, h, key, loc=(0, 0, -100), emit=1.2):
    m = lf.tex_mat('am_' + key, bpy.data.images.load(os.path.join(TEX, key + '.png'), check_existing=True), emit=emit, alpha=True)
    o = lf.plane(name, w, h, loc, m); PARK.append(o); return o

def desk_phone(name, key):
    """a phone lying on the desk (desk scale: about half a slip), screen up"""
    root = empty(name, (0, 0, -100)); PARK.append(root)
    box(name + '_b', (0.3, 0.62, 0.03), (0, 0, 0.015), M['phone'], root, bevel=0.025)
    scr = img_plane(name + '_s', 0.27, 0.57, key, root, (0, 0, 0.0315), (0, 0, 0), strength=1.3)
    return root, scr

P2 = {}
ZBASE = {}
def build2():
    T2 = textures2(); SETS['t2'] = T2
    lf.PH['screens'].update({k: T2[k] for k in ('error', 'paying', 'slow', 'planner', 'batt', 'off', 'crack')})
    # the 253 board decisions Aug 2025 - Oct 2026 on the dark stage (checked sheet 22 Dec: 72 app check-in too late after the 22 Dec re-check, 6 won)
    SETS['field'] = set_stage({'all': (23, 11, 253, (0, 0, 0), 0.9)})
    bd = mat('stage_bd', (0.004, 0.006, 0.012), 0.95)      # dark backdrop: the street must never show behind the field
    box('st_back', (220, 0.4, 70), (CO.x, CO.y + 42, 30), bd); box('st_l', (0.4, 140, 70), (CO.x - 48, CO.y, 30), bd); box('st_r', (0.4, 140, 70), (CO.x + 48, CO.y, 30), bd)
    import random as R; r = R.Random(63); keys = list(SETS['field']['all']['tok']); r.shuffle(keys)
    SETS['k72'] = keys[:72]
    # the 6 won cases: spread over the part of the field the od_field camera sees (front and middle rows)
    SETS['k6'] = [k for k in keys[72:] if 4 <= k[0] <= 17 and 1 <= k[1] <= 6][:6]
    SETS['bin'] = set_bus_inside()
    if hum_en.props_on(): hum_en.real_readers(SETS['bin'])
    # departure display on the stop pole
    P2['dep'] = img_plane('dep_disp', 0.62, 0.23, 'dep_next', None, (4.6, -4.09, 2.25), (math.pi / 2, 0, 0), strength=1.6); PARK.append(P2['dep'])
    box('dep_case', (0.7, 0.06, 0.3), (4.6, -4.03, 2.25), M['dark'])
    # desk props
    P2['phA'], P2['phA_s'] = desk_phone('dphA', 'ph_ticket'); P2['phB'], P2['phB_s'] = desk_phone('dphB', 'ph_checkin')
    P2['tkfly'] = lf.card('tkfly', 0.21 * 1.3, 0.117 * 1.3, (0, 0, -100), bpy.data.materials['ticketm']); PARK.append(P2['tkfly'])
    for k in ('stands', 'stands2', 'ok', 'no', 'no2'):
        P2['st_' + k] = alpha_plane('stamp_' + k, 0.42, 0.42, {'stands2': 'stamp_stands', 'no2': 'stamp_no'}.get(k, 'stamp_' + k), emit=0.25)
    for k in ('shot', 'print', 'copy', 'receipt'): P2['c_' + k] = slip('cd_' + k, 'card_' + k); PARK.append(P2['c_' + k])
    P2['child'] = slip('sl_child', 'slip_child'); PARK.append(P2['child'])
    P2['two'] = [slip('sl_two%d' % i, 'slip_metro') for i in range(2)]; PARK.extend(P2['two'])
    P2['stack'] = [slip('sl_stack%d' % i, 'slip_metro') for i in range(4)]; PARK.extend(P2['stack'])
    P2['fine4'] = slip('sl_fine4', 'slip_metro'); PARK.append(P2['fine4'])
    # scanner (inspector's handheld)
    sc = empty('scanner', (0, 0, -100)); PARK.append(sc); P2['scan'] = sc
    box('scan_b', (0.14, 0.34, 0.07), (0, 0, 0), M['dark'], sc, bevel=0.02)
    P2['scan_m'] = mat('scanlight', (0, 0, 0), 0.3, emit=(0.3, 0.6, 1.0), es=6)
    box('scan_w', (0.1, 0.03, 0.04), (0, -0.17, 0.0), P2['scan_m'], sc)
    P2['scan_l'] = light('scan_l', 'SPOT', (0, -0.18, 0), 0, (1.0, 0.2, 0.15), sc, rot=(math.radians(90), 0, 0), spot_size=0.9, shadow=False)
    if hum_en.props_on(): hum_en.real_scanner(sc)
    build_zonemap()
    pl = empty('airport', (0, 0, -100)); PARK.append(pl); P2['plane'] = pl
    cyl('pl_body', 0.07, 0.6, (0, 0, 0), M['gYel'], pl, rot=(0, math.pi / 2, 0)); box('pl_wing', (0.16, 0.7, 0.03), (0, 0, 0), M['gYel'], pl); box('pl_tail', (0.08, 0.24, 0.02), (-0.27, 0, 0.02), M['gYel'], pl); box('pl_fin', (0.1, 0.02, 0.14), (-0.27, 0, 0.08), M['gYel'], pl)
    cy = empty('city', (0, 0, -100)); PARK.append(cy); P2['city'] = cy
    for i, (dx, dy, h) in enumerate(((0, 0, 0.6), (0.18, 0.1, 0.42), (-0.16, 0.12, 0.34), (0.05, -0.18, 0.3))): box('cty%d' % i, (0.14, 0.14, h), (dx, dy, h / 2), M['gCream'], cy)
    P2['dots'] = []
    for i in range(22):
        d_ = sph('route%d' % i, 0.05, (0, 0, -100), M['scarf']); PARK.append(d_); P2['dots'].append(d_)
    P2['tick2'] = lf.card('tick2c', 1.6, 0.89, (0, 0, -100), lf.tex_mat('tick2m', bpy.data.images.load(os.path.join(TEX, 'tick2.png'), check_existing=True), emit=0.3)); PARK.append(P2['tick2'])
    # kids (two ride free, the third needs a ticket)
    for i, c in enumerate(('gTeal', 'gYel', 'gCoral')):
        KIDS.append(hum_en.build('kid%d' % i, hum_en.KIDS_CAST[i], kid=True) if hum_en.on() else build_pawn('kid%d' % i, M[c], h=0.62))
    # five tickets held in hand (rule 6)
    P2['held'] = [lf.card('held%d' % i, 0.21, 0.117, (0, 0, -100), bpy.data.materials['ticketm']) for i in range(5)]; PARK.extend(P2['held'])

# ---- the zone map: traced from the official DOT zone map (zonekort, zone 1 view). x east, y north, 1 unit ~ 1 km-ish.
# Colours are the DOT ones and mean "number of zones counted from zone 1": red 1, blue 2, light blue 3, green 4, ...
ZCOL = {1: '#e8402a', 2: '#1fb4e8', 3: '#8fd6f0', 4: '#3bb54a', 5: '#a8d58f', 6: '#ffd200', 7: '#f7901e', 8: '#fbbf8a', 9: '#8f8d93'}
LAND = ((1, 0, 0.75), (1, -1, 0.9))      # a*x + b*y <= c: east coast (Oresund) and the Koge Bugt coast
M2 = [(0.1, 0.1), (1.05, 0.28), (1.35, -0.05), (1.6, -0.25), (1.85, -0.48), (2.05, -0.93), (2.05, -1.22), (2.05, -1.5), (2.0, -1.82), (1.95, -2.15)]
AIRPORT = (2.1, -2.3)
ZT = []                                   # map tiles: dict(o, key, m, col, d)
ZM = {}                                   # key -> (material, linear colour)

def _clip(P, a, b, c):
    out = []
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0: out.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp):
            u = fp / (fp - fq); out.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
    return out

def _area(P):
    return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))

def _offset(P, d):
    """move every edge of a counter-clockwise polygon inwards by d (mitred corners): the gaps between zones"""
    n = len(P); L = []
    for i in range(n):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]; ex, ey = x1 - x0, y1 - y0; l = math.hypot(ex, ey) or 1e-9
        nx, ny = -ey / l, ex / l                      # left normal = inside for CCW
        L.append((x0 + nx * d, y0 + ny * d, ex, ey))
    out = []
    for i in range(n):
        ax, ay, adx, ady = L[i - 1]; bx, by, bdx, bdy = L[i]
        den = adx * bdy - ady * bdx
        if abs(den) < 1e-9: out.append((bx, by)); continue
        u = ((bx - ax) * bdy - (by - ay) * bdx) / den; out.append((ax + adx * u, ay + ady * u))
    return out

def _zmat(key, hexcol):
    """one shared material; each tile's colour and glow live in its object colour (rgb = colour, alpha = emission strength),
    so the frame handler never touches material data while rendering (that crashes EEVEE)"""
    ZM[key] = srgb(hexcol)
    if 'zmap_tile' not in bpy.data.materials: mat('zmap_tile', (1, 1, 1), 0.62, emit=(1, 1, 1), es=1.0, objcol=True)
    return bpy.data.materials['zmap_tile']

def zprism(name, pts, h, key, hexcol, inset=0.03):
    """a flat tile: plain triangulated top + side quads (no bmesh ops, no ngons, no bottom)"""
    from mathutils.geometry import tessellate_polygon
    pts = [q for i, q in enumerate(pts) if math.hypot(q[0] - pts[i - 1][0], q[1] - pts[i - 1][1]) > 1e-3]
    if len(pts) < 3 or abs(_area(pts)) < 0.02: return None
    if _area(pts) < 0: pts = pts[::-1]
    if inset: pts = _offset(pts, inset)
    if len(pts) < 3 or _area(pts) < 0.01: return None
    n = len(pts); verts = [(x, y, 0.0) for x, y in pts] + [(x, y, h) for x, y in pts]
    faces = []
    for tri in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]]):
        a_, b_, c_ = tri
        A, B, C = pts[a_], pts[b_], pts[c_]
        if (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) < 0: b_, c_ = c_, b_
        faces.append((n + a_, n + b_, n + c_))
    for i in range(n): faces.append((i, (i + 1) % n, n + (i + 1) % n, n + i))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate(clean_customdata=False); me.update()
    o = kit.link(bpy.data.objects.new(name, me)); m = _zmat(key, hexcol); o.data.materials.append(m); o.location = ZO + Vector((0, 0, -1))
    if 'zmap_side' not in bpy.data.materials: mat('zmap_side', srgb('#16252f'), 0.6)
    o.data.materials.append(bpy.data.materials['zmap_side'])         # dark tile edges: the zone borders read at any angle
    for pg in o.data.polygons: pg.material_index = 0 if pg.normal.z > 0.5 else 1
    o.color = (*ZM[key], 0.1)
    cx = sum(x for x, y in pts) / len(pts); cy = sum(y for x, y in pts) / len(pts)
    ZT.append(dict(o=o, key=key, d=math.hypot(cx, cy), h=h)); return o

def _oct_side(k, a0, a1):
    """the trapezoid of an octagon ring (flat sides facing E, NE, N, ...) on side k (angle 45k degrees)"""
    c = 1 / math.cos(math.pi / 8); th = math.radians(45 * k)
    ang = (th - math.pi / 8, th + math.pi / 8)
    return [(a0 * c * math.cos(ang[0]), a0 * c * math.sin(ang[0])), (a1 * c * math.cos(ang[0]), a1 * c * math.sin(ang[0])),
            (a1 * c * math.cos(ang[1]), a1 * c * math.sin(ang[1])), (a0 * c * math.cos(ang[1]), a0 * c * math.sin(ang[1]))]

def _land(P):
    for a, b, c in LAND: P = _clip(P, a, b, c) if len(P) >= 3 else P
    return P

def build_zonemap():
    box('zfloor', (40, 40, 0.1), ZO + Vector((0, 2, -0.05)), mat('zfloorm', srgb('#07131c'), 0.35))
    light('zkey', 'AREA', ZO + Vector((-1.5, -3.5, 9)), 1100, (0.9, 0.93, 1.0), size=8, shadow=False)
    # zone 1: the circle round the centre plus the lobe over the harbour (Christianshavn, Islands Brygge)
    circ = [(1.07 * math.cos(i * math.pi / 32), 1.07 * math.sin(i * math.pi / 32)) for i in range(64)]
    z1 = zprism('zm_1', circ, 0.13, 'z1', ZCOL[1])
    zprism('zm_1b', [(0.6, 0.55), (0.95, 0.25), (1.2, 0.05), (2.05, -0.62), (2.1, -0.8), (1.75, -1.0), (1.25, -1.05), (0.25, -1.17), (0.0, -1.0), (0.3, -0.2)], 0.129, 'z1', ZCOL[1])
    # zone 2: the ring west, north and south of zone 1 (sits under the taller zone 1), plus Vestamager on Amager
    c8 = 1 / math.cos(math.pi / 8); oct22 = [(2.2 * c8 * math.cos(math.pi / 8 + i * math.pi / 4), 2.2 * c8 * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
    z2 = zprism('zm_2', _land(oct22), 0.08, 'z2', ZCOL[2])
    z2p = zprism('zm_2p', [(0.0, -1.97), (1.3, -1.97), (1.33, -2.12), (0.72, -2.95), (0.35, -2.95), (0.0, -2.58)], 0.08, 'z2', ZCOL[2])
    # zone 3 (Amager: Sundby, Orestad, Amager Strand) is 2 zones from zone 1, so it is blue on the real map too
    z3 = zprism('zm_3', [(0.0, -1.2), (0.25, -1.2), (1.25, -1.08), (1.75, -1.03), (2.1, -0.83), (2.42, -0.95), (2.42, -1.73), (1.45, -1.73), (1.4, -1.9), (0.0, -1.9)], 0.08, 'z3', ZCOL[2])
    # zone 4: Kastrup, Tarnby and the airport, 3 zones from zone 1 (light blue)
    z4 = zprism('zm_4', [(1.47, -1.78), (2.42, -1.78), (2.47, -2.62), (1.77, -3.42), (1.25, -3.42), (0.8, -2.98), (1.42, -2.14), (1.44, -1.95)], 0.08, 'z4', ZCOL[3])
    # the outer rings 3-8 zones from zone 1, then long trips, each ring split into sectors like the real map
    a = 2.2
    for n, w in ((3, 0.55), (4, 0.55), (5, 0.55), (6, 0.55), (7, 0.55), (8, 0.55), (9, 0.7)):
        for k in (1, 2, 3, 4, 5, 6):
            P = _land(_oct_side(k, a, a + w))
            zprism('zm_b%d_%d' % (n, k), P, 0.06, 'b%d_%d' % (n, k), ZCOL[n])
        a += w
    # badges
    def badge(n, parent, x, y, h, w=0.72):
        m = lf.tex_mat('zbm%d' % n, bpy.data.images.load(os.path.join(TEX, 'zb_%d.png' % n), check_existing=True), emit=0.9, alpha=True)
        return lf.plane('zbadge%d_%s' % (n, parent.name), w, w * 200 / 520, (x, y, h + 0.006), m, parent)
    badge(1, z1, -0.35, 0.5, 0.13); badge(2, z2, -1.55, 0.45, 0.08); badge(2, z2p, 0.62, -2.45, 0.08, 0.5)
    badge(3, z3, 0.85, -1.5, 0.08); badge(4, z4, 1.45, -3.0, 0.08)
    P2['zx'] = alpha_plane('zx', 0.8, 0.8, 'xmark', emit=0.8)

def map_state(t, rise_t, glow=None, dim=0.0, off=None):
    """tiles rise through the floor from the centre outwards; glow lifts and lights a tile; dim fades the rest; off greys a tile"""
    glow = glow or {}; off = off or {}
    for z in ZT:
        u = eio(rm(t, rise_t + 0.1 * z['d'], rise_t + 0.1 * z['d'] + 0.55)); g = glow.get(z['key'], 0.0)   # eased start: eo jumped to full speed in one frame
        z['o'].location = ZO + Vector((0, 0, -0.3 * (1 - u) + 0.045 * min(g, 1.0))) if u > 0 else ZO + Vector((0, 0, -1))
    look = {}
    for key, c in ZM.items():
        g = glow.get(key, 0.0); f = off.get(key, 0.0); dm = dim * (1 - min(g, 1.0)) * (1 - f)
        col = tuple(c[i] * (1 - 0.72 * dm) * (1 - f) + 0.035 * f for i in range(3))
        look[key] = (*col, (0.1 + 0.6 * g) * (1 - 0.75 * dm) * (1 - 0.8 * f))
    for z in ZT: z['o'].color = look[z['key']]

def route(t, t0, dur, pts):
    """glowing dots appear along the path pts"""
    import itertools
    P = [Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0)) for p in pts]; L = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]; tot = sum(L); n = len(P2['dots'])
    for i, d_ in enumerate(P2['dots']):
        f = i / (n - 1) * tot; k = 0
        while k < len(L) - 1 and f > L[k]: f -= L[k]; k += 1
        p = P[k].lerp(P[k + 1], f / L[k] if L[k] else 0)
        u = rm(t, t0 + dur * i / n, t0 + dur * i / n + 0.15)
        d_.location = ZO + p + Vector((0, 0, 0.26 + 0.04 * hop(u, 1.0))); d_.scale = (max(u, 0.001),) * 3

def place(o, t, land, p, rz=0.0, air=(0.25, -0.4, 1.4), dur=0.32):
    loc, rot, u = drop(t, land - dur, Vector(p) + Vector(air), p, rot_land=(0, 0, rz), dur=dur)
    o.location = loc if t >= land - dur else Vector((0, 0, -100)); o.rotation_euler = rot

def stamp_draw(text, col, R=138.0):
    """a round rubber stamp: two rings, the words centred and sized so every line sits inside the inner ring with a
    margin (R px from the centre of the 400 px texture; the inner ring's inside edge is at ~152)"""
    import math as _m
    def draw(img, d, F):
        d.ellipse((10, 10, 389, 389), outline=col + (235,), width=18); d.ellipse((44, 44, 355, 355), outline=col + (200,), width=6)
        words = text.split(' ')
        for size in range(72, 20, -2):
            f = F(size, 900); lh = size * 1.06; ok = True
            for j, w in enumerate(words):
                x0, y0, x1, y1 = d.textbbox((200, 200 + (j - (len(words) - 1) / 2) * lh), w, font=f, anchor='mm')
                for y in (y0, y1):
                    dy = abs(y - 200)
                    if dy >= R or max(abs(x0 - 200), abs(x1 - 200)) > _m.sqrt(R * R - dy * dy): ok = False
            if ok: break
        for j, w in enumerate(words): d.text((200, 200 + (j - (len(words) - 1) / 2) * lh), w, font=f, fill=col + (235,), anchor='mm')
    return draw

def stamp_on(o, t, at, p, rz=-0.2):
    """a stamp lands with a little overshoot"""
    if t < at - 0.12: o.location = Vector((0, 0, -100)); return
    u = rm(t, at - 0.12, at); s = 1.6 - 0.6 * eo(u) + 0.06 * math.sin(rm(t, at, at + 0.3) * math.pi)
    o.location = Vector(p) + Vector((0, 0, 0.02)); o.scale = (s, s, 1); o.rotation_euler = (0, 0, rz)

def desk_cam(t, a, b, p0, p1, tg, lens=38, fstop=3.5, hits=()):
    k = eio(rm(t, a, b)); shoot(DO + Vector(p0).lerp(Vector(p1), k), DO + Vector(tg), lens, fstop, DO + Vector(tg), t, 0.3, jolt=slam(t, list(hits)))

# ------------------------------------------------------------------ batch 2 shots
def sh_st_field(t):
    env('dark'); G = SETS['field']; Fd = G['all']
    t63 = Wd(19, '72'); t216 = Wd(19, '253')
    lit = light_wave(Fd, t63, 1.5, keys=SETS['k72'], seed=3) if t >= t63 - 0.1 else {}
    pose_field(Fd, t, lit)
    G['flash'].data.energy = 9000 * pulse(t, [t216])
    if t < 70.0:
        k = eio(rm(t, 63.89, 70.0))
        shoot(CO + Vector((0, -16 + 3 * k, 9 - 1.5 * k)), CO + Vector((0, 6, 0.5)), 30, 6.0, CO + Vector((0, 5, 0)), t, 0.4)
    else:
        k = eio(rm(t, 70.0, 77.41))
        shoot(CO + Vector((-9 + 4 * k, -6 + 1 * k, 4.5 - 0.8 * k)), CO + Vector((1, 7, 0.6)), 32, 5.0, CO + Vector((0, 6, 0)), t, 0.4, jolt=slam(t, [t63, t216], 0.04))

def bus_inside_her(t, phone_screen=None, press=0.0):
    I = SETS['bin']; I['shake'].location = (0, 0, 0.008 * math.sin(t * 27) if t > 80.9 else 0)
    who = BO + Vector((0.2, -0.35, 0.45)); f = math.pi - 0.2
    return who, f

def sh_st_3sec(t):
    tl = Wd(21, 'left'); dep = 80.9; reg = dep + 3.0; t1000 = Wd(22, '1,000')
    if t < 79.6:          # she is already on the bus, phone in hand
        env('inside'); P = F['you']; who, f = bus_inside_her(t)
        b, tl_ = idle(t); kit.pose_pawn(P, who, face=f, bob=max(0, b), tilt=tl_); pose_arm(P, 0.0, 0.5); phone_state(P, 'ph_checkin', None, t)
        c = arc(t, 77.41, 79.6, BO + Vector((-2.6, 0.7, 1.9)), BO + Vector((-2.3, 0.6, 1.85)))
        shoot(c, who + Vector((0, 0, 1.0)), 30, 3.0, who + Vector((0, 0, 1.0)), t, 0.4)
    elif t < 83.0:        # outside: the bus leaves the stop
        env('day'); bus_arrive(t, 70.0, 75.0, door_t=None, leave_t=dep)
        shoot(arc(t, 79.6, 83.0, Vector((9.5, -9.8, 1.3)), Vector((10.5, -9.4, 1.35))), Vector((3.0, -2.0, 1.3)), 28, 5.0, Vector((2, -2, 1)), t, 0.5)
    elif t < 84.9:        # inside again: only now the app says checked in (3 s after)
        env('inside'); P = F['you']; who, f = bus_inside_her(t); kit.pose_pawn(P, who, face=f); show_phone_parts(P, False)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'wait' if t < reg else 'ok')
        ots(eye, tg, ph, t, 83.0, 84.0, blur=0.25)
    else:                 # the fine stood
        env('dark'); place(DK['bus'], t, Wd(22, 'fine'), DO + Vector((0.0, 0.0, 0.004)), 0.06)
        stamp_on(P2['st_stands'], t, t1000 + 1.0, DO + Vector((0.12, -0.1, 0.01)))
        desk_cam(t, 84.9, 87.37, (0.05, -1.25, 1.55), (0.05, -1.05, 1.4), (0.0, 0.0, 0), hits=[Wd(22, 'fine'), t1000])

STOP2 = Vector((2.3, -4.6, 0.15))
def sh_st_wait(t):
    P2['dep'].location = (4.6, -4.09, 2.25)
    env('day'); P = F['you']; f = math.pi / 2 - 0.15
    if t < 89.2:          # the app fails
        bus_arrive(t, 84.0, 88.0, door_t=88.3)
        kit.pose_pawn(P, STOP_P, face=f); show_phone_parts(P, False)
        eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, 'error')
        ots(eye, tg, ph, t, 87.4, 88.6)
    elif t < 93.6:        # she stays on the pavement; the bus goes without her
        bus_arrive(t, 84.0, 88.0, door_t=88.3, leave_t=91.6)
        w = lf.walk(t, 89.3, [tuple(STOP_P), tuple(STOP2)], speed=0.8, face0=f, face1=math.pi / 2 + 0.3)
        w['face'] = lf.ang_lerp(f, math.pi / 2 + 0.3, eio(rm(t, 89.3, 90.4)))   # she steps back still facing the bus (no 130 deg spin in 0.35 s)
        lf.pose_walker(P, w)
        show_phone_parts(P, False); lf.pose_close_phone(w['loc'], w['face'], 1.0, t, 'error')   # same phone as the close-up (one camera shot now)
        shoot(arc(t, 89.2, 93.6, Vector((8.8, -9.6, 1.25)), Vector((8.2, -9.2, 1.3))), Vector((1.5, -3.2, 1.3)), 30, 4.5, STOP2 + Vector((0, 0, 1)), t, 0.4)
    else:                 # the next departure (the bus is still pulling away: one camera shot now)
        bus_arrive(t, 84.0, 88.0, door_t=88.3, leave_t=91.6)
        b, tl_ = idle(t); kit.pose_pawn(P, STOP2, face=math.pi / 2 + 0.3, bob=max(0, b) * rm(t, 93.6, 94.4))
        show_phone_parts(P, False); lf.pose_close_phone(STOP2, math.pi / 2 + 0.3, 1.0, t, 'error')
        k = eio(rm(t, 93.6, 95.55))
        shoot(Vector((4.2 + 0.1 * k, -5.6 + 0.25 * k, 2.15)), Vector((4.6, -4.09, 2.25)), 50, 2.0, Vector((4.6, -4.09, 2.25)), t, 0.25)

def walk_then_board(P, t, t_walk, t_board, frm, stand_p, inside, f):
    """walk to the door, then board; the walk is sped up if it would not finish before the boarding step (she jumped there)"""
    d = (Vector(frm) - Vector(stand_p)).length
    t_walk = min(t_walk, t_board - d / 1.0 - 0.35)          # starts early enough to arrive at walking pace (r2_spin had 0.3 s)
    sp = max(1.0, d / max(0.1, t_board - t_walk - 0.3))
    if t < t_board:
        w = lf.walk(t, t_walk, [tuple(frm), tuple(stand_p)], speed=sp, face0=f, face1=math.pi / 2); lf.pose_walker(P, w)
        return w['loc'], w['face']
    else:
        loc, bob, sq, iu = board(t, t_board, stand_p, inside); kit.pose_pawn(P, loc, face=math.pi / 2, bob=bob, squash=sq)
        return loc, math.pi / 2

def sh_r2_spin(t):
    env('day'); P = F['you']; f = math.pi / 2 - 0.15
    trec = Wd(27, 'received'); tget = Wd(27, 'get')
    bus_arrive(t, 96.0, 100.0, door_t=100.3)
    if t < 101.8:         # she buys as the bus pulls in: payment in progress
        kit.pose_pawn(P, STOP_P, face=f); show_phone_parts(P, False)
        scr = 'app' if t < 97.6 else 'paying'
        eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, scr, press=rm(t, 97.3, 97.75))
        ots(eye, tg, ph, t, 95.6, 97.3)
    else:                 # the door is open, she waits; the ticket arrives; then she gets on
        show_phone_parts(P, False)          # same phone as the close-up (one camera shot now)
        stand_p = Vector((2.85, -3.92, 0.15)); inside = Vector((2.85, -2.45, 0.15))
        loc, fc = walk_then_board(P, t, 104.9, tget - 0.55, STOP_P, stand_p, inside, f)
        lf.pose_close_phone(loc, fc, 1 - rm(t, tget - 1.25, tget - 0.65), t, 'ticket' if t >= trec else 'paying')
        shoot(arc(t, 101.8, 106.92, Vector((6.8, -7.9, 1.4)), Vector((6.2, -7.3, 1.4))), Vector((2.85, -3.5, 1.15)), 32, 4.0, Vector((2.85, -3.8, 1.0)), t, 0.4)

def sh_r2_slow(t):
    station_env(); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5
    k = eo(rm(t, 107.0, 110.5)); lf.pose_train(-48 * (1 - k), rm(t, 110.6, 111.0))
    kit.pose_pawn(P, who, face=f)
    eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'slow' if t < 109.7 else 'ticket')
    shoot(eye, tg, OTS_LENS, 2.4, ph, t, 0.2)

def sh_r2_fwd(t):
    tf = Wd(31, 'forward'); tg_ = Wd(32, 'travel')
    if t < 113.8:         # a phone ticket belongs to that phone
        station_env(); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5; kit.pose_pawn(P, who, face=f); lf.pose_train(0, 0)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'ticket'); ots(eye, tg, ph, t, 111.0, 112.6)
    elif t < 115.9:       # forwarded to a friend: not valid there
        env('dark')
        P2['phA'].location = DO + Vector((-0.45, 0.0, 0)); P2['phA'].rotation_euler = (0, 0, 0.12)
        P2['phB'].location = DO + Vector((0.5, 0.05, 0)); P2['phB'].rotation_euler = (0, 0, -0.1)
        show(P2['phA_s'], 'ph_ticket'); show(P2['phB_s'], 'ph_fwdno' if t > tf + 0.75 else 'ph_off')
        u = eio(rm(t, tf - 0.1, tf + 0.6)); a = DO + Vector((-0.45, 0.0, 0.05)); b = DO + Vector((0.5, 0.05, 0.05))
        P2['tkfly'].location = a.lerp(b, u) + Vector((0, 0, 0.35 * math.sin(u * math.pi))) if 0 < u < 1 else Vector((0, 0, -100)); P2['tkfly'].rotation_euler = (0, 0, u * 0.6)
        desk_cam(t, 113.8, 115.9, (0.0, -1.2, 1.35), (0.05, -1.05, 1.25), (0.02, 0.02, 0), hits=[tf + 0.75])
    else:                 # buy for the group, travel with them
        station_env(); lf.pose_train(0.0, 1.0)
        # starts, order and spots from the 2D walk simulation: 0.8 m or more apart the whole way, clear of the poles
        # (the clip check had two of them walking through each other and one standing inside a pole)
        starts = [(-0.6, 2.0), (-1.7, 2.6), (0.5, 2.7), (-0.6, 3.4)]
        board = {0: (116.2, INSIDE[0]), 2: (116.4, INSIDE[3]), 1: (116.8, INSIDE[1]), 3: (117.3, INSIDE[4])}
        for i, P in enumerate(PW[:4]):
            t0, spot = board[i]; walker(P, t, t0, board_metro(starts[i], 0.0, spot, aisle=True), speed=1.3, face1=math.pi / 2)
        shoot(arc(t, 115.9, 120.0, ls(4.6, 3.4, 1.6), ls(4.0, 2.9, 1.55)), ls(-0.4, 0.4, 1.05), 30, 4.0, ls(0, 0.8, 1.0), t, 0.45)

def sh_r3_map(t):
    """the real zone map rises; then an example trip west: zone 1, zone 2, and the light-blue ring beyond = 3 zones"""
    env('dark'); tz = Wd(33, 'zones'); tc = Wd(35, 'cover'); tfar = Wd(35, 'farthest')
    W3 = 'b3_4'                                   # the light-blue sector straight west of the centre
    glow = {}
    if t > tc - 0.1:
        glow = {'z1': rm(t, tc - 0.1, tc + 0.3), 'z2': rm(t, tc + 0.6, tc + 1.0), W3: rm(t, tc + 1.3, tc + 1.7)}
    if t > tfar - 0.1: glow[W3] = 1.0 + 0.8 * pulse(t, [tfar])
    map_state(t, 120.15, glow, dim=0.85 * rm(t, tc - 0.3, tc + 0.3))
    if t > tc: route(t, tc, 1.9, [(0.1, 0.1), (-0.8, 0.12), (-1.7, 0.1), (-2.5, 0.08)])
    k = eio(rm(t, 120.0, 130.97))
    shoot(ZO + Vector((-1.8 + 0.65 * k, -8.6 + 1.9 * k, 12.5 - 4.9 * k)), ZO + Vector((-1.7 + 0.75 * k, 1.6 - 2.9 * k, 0)), 30, 8.0, ZO, t, 0.3, jolt=slam(t, [tz], 0.03))

def sh_r3_air(t):
    """the real trip: Metro M2 from the centre (zone 1) over Amager (zone 3) to the airport (zone 4); it never enters zone 2"""
    env('dark'); t4 = Wd(38, '4'); t1 = Wd(39, '1'); t3z = Wd(40, 'three-zone'); t2 = Wd(41, 'two'); tshort = Wd(41, 'short')
    tr = t3z - 0.5                                # the M2 run
    glow = {'z4': rm(t, t4 - 0.3, t4 + 0.1) * (1 + 0.6 * pulse(t, [t4])), 'z1': rm(t, t1 - 0.3, t1 + 0.1) * (1 + 0.6 * pulse(t, [t1]))}
    if t > tr: glow['z3'] = rm(t, tr + 0.45, tr + 0.8)
    if t > t2 - 0.3: glow = {'z1': 1.0, 'z3': 1.0, 'z4': 1.0 - rm(t, tshort - 0.3, tshort)}
    map_state(t, 110.0, glow, dim=0.85 * rm(t, 131.0, 132.4), off={'z4': rm(t, tshort - 0.3, tshort)})
    pl = P2['plane']; u = eb(rm(t, t4 - 0.5, t4)); pl.location = ZO + Vector((AIRPORT[0], AIRPORT[1], 0.75 + 0.5 * (1 - u) + 0.04 * math.sin(t * 2.2))); pl.scale = (max(u, 0.001) * 1.0,) * 3; pl.rotation_euler = (0.12, 0, 0.75)
    cy = P2['city']; u = eb(rm(t, t1 - 0.5, t1)); cy.location = ZO + Vector((0.35, -0.45, 0.2)); cy.scale = (max(u, 0.001) * 0.7,) * 3
    if t > tr: route(t, tr, 1.5, M2)
    tk = P2['tick2']
    if t > t2 - 0.5:                              # the smallest ticket: 2 zones
        u = eo(rm(t, t2 - 0.5, t2 + 0.2)); tk.location = ZO + Vector((-0.95, -2.55 + 0.9 * u, 0.45 + 0.6 * (1 - u))); tk.rotation_euler = (0.0, 0, 0.08); tk.scale = (0.85,) * 3
    if t > tshort - 0.15:                         # zone 4 is not on it
        stamp_on(P2['zx'], t, tshort, ZO + Vector((1.4, -2.5, 0.1)), rz=0.0)
    if t < 137.2:
        k = eio(rm(t, 130.97, 133.6)); shoot(ZO + Vector((-1.15 + 2.25 * k, -6.7 + 0.1 * k, 7.6 - 1.7 * k)), ZO + Vector((-0.95 + 1.6 * k, -0.75 - 1.0 * k, 0)), 30, 8.0, ZO, t, 0.3)
    else:
        k = eio(rm(t, 137.2, 145.25)); shoot(ZO + Vector((1.1 - 0.1 * k, -6.6 + 0.3 * k, 5.9 - 0.3 * k)), ZO + Vector((0.65, -1.75, 0)), 30, 8.0, ZO, t, 0.3, jolt=slam(t, [tshort], 0.03))   # same aim as the end of the first move (no hitch at 137.2)

def sh_r3_plan(t):
    station_env(); lf.pose_train(0, 0); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5; kit.pose_pawn(P, who, face=f)
    eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'planner', press=rm(t, Wd(42, 'buy') - 0.3, Wd(42, 'buy') + 0.15))
    shoot(eye, tg, OTS_LENS, 2.4, ph, t, 0.2)

def inside_train_env():
    station_env(); lf.pose_train(0.0, 0.0)

def sh_r4_batt(t):
    inside_train_env(); tb = Wd(44, 'battery'); tfine = Wd(45, 'fined')
    who = ls(1.6, -1.55, 0.06); f = math.pi - 0.15; P = PW[0]
    I = F['insp']; w = lf.walk(t, 151.0, [tuple(ls(-7.0, -1.84, 0.06)), tuple(ls(0.5, -1.84, 0.06))], speed=0.7, face1=0.0); lf.pose_walker(I, w)     # y -1.84: between the poles (-1.3) and the benches (he walked through three poles at -1.6)
    if t < 159.0:
        kit.pose_pawn(P, who, face=f)
        scr = 'batt' if t < tb else 'off'
        if t < 153.4:     # new chapter, new place (Mads 6 Dec: r3_plan's phone close-up ran straight into this one with no
            # transition): a wide of the carriage first, her phone in hand, the inspector coming in at the far end
            lf.pose_close_phone(who, f, 1.0, t, 'batt')
            k = eio(rm(t, 149.93, 153.4))
            shoot(ls(4.1 - 0.5 * k, -0.95 - 0.1 * k, 1.7 - 0.08 * k), ls(-2.6 + 0.6 * k, -1.65, 1.15), 24 + 4 * k, 4.0, who + Vector((0, 0, 1.0)), t, 0.35)
            return
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, scr)
        if t < 156.6: shoot(eye, tg, OTS_LENS, 2.4, ph, t, 0.2)
        else: shoot(eye + Vector((0.05, 0.1, 0.02)), tg + Vector((-0.9, 0, 0.12)), 36, 2.6, ph, t, 0.2)   # rack: the inspector beyond the dead phone
    else:
        env('dark'); place(DK['metro'], t, tfine, DO + Vector((0, 0, 0.004)), 0.06)
        desk_cam(t, 159.0, 161.0, (0.05, -1.2, 1.5), (0.05, -1.05, 1.38), (0, 0, 0), hits=[tfine])

def sh_r4_crack(t):
    env('dark'); ts = Wd(47, 'scanned')
    P2['phA'].location = DO + Vector((0.0, 0.0, 0)); P2['phA'].rotation_euler = (0, 0, 0.08); show(P2['phA_s'], 'ph_crack')
    sc = P2['scan']; u = eio(rm(t, 161.6, 162.6)); sc.location = DO + Vector((0.42 - 0.12 * u, -0.42 + 0.12 * u, 0.3 - 0.02 * u)); sc.rotation_euler = (math.radians(-35), 0, 0.6)
    red = rm(t, ts - 0.4, ts - 0.2)
    bs = P2['scan_m'].node_tree.nodes.get('Principled BSDF'); bs.inputs['Emission Color'].default_value = ((1.0, 0.2, 0.15, 1) if red > 0 else (0.3, 0.6, 1.0, 1))
    P2['scan_l'].data.energy = 40 * red * (0.6 + 0.4 * math.sin(t * 30))
    desk_cam(t, 161.0, 165.24, (0.25, -1.05, 1.0), (0.15, -0.9, 0.95), (0.0, 0.0, 0.05), lens=40, fstop=2.8)

def sh_r5_later(t):
    env('dark'); ta = Wd(48, 'afterwards'); tl_ = Wd(49, 'later'); tc = Wd(49, 'cancel')
    place(DK['metro'], t, 167.95, DO + Vector((-0.25, 0.0, 0.004)), 0.06)   # lands after the rule title has shrunk
    P2['phA'].rotation_euler = (0, 0, -0.15)
    if t > tl_ - 0.5:
        u = eo(rm(t, tl_ - 0.5, tl_)); P2['phA'].location = DO + Vector((0.45, -0.5 * (1 - u), 0.004 + 0.3 * (1 - u))); show(P2['phA_s'], 'ph_ticket')
    stamp_on(P2['st_stands'], t, tc, DO + Vector((-0.2, -0.12, 0.01)))
    if t < 169.3: desk_cam(t, 165.24, 169.3, (-0.45, -1.1, 1.4), (-0.4, -0.95, 1.3), (-0.45, 0, 0), hits=[167.95])
    else: desk_cam(t, 169.3, 174.99, (0.15, -1.55, 1.75), (0.1, -1.4, 1.6), (0.1, 0, 0), hits=[tc])

def sh_r5_copies(t):
    env('dark'); ta = Wd(51, 'accepted'); tp = Wd(51, 'print-at-home')
    tcp = Wd(51, 'copies')     # screenshot, copy: not accepted; print-at-home: accepted
    for o, land, x, rz in ((P2['c_shot'], 175.4, -0.6, 0.08), (P2['c_copy'], tcp, 0.0, -0.04), (P2['c_print'], tp - 0.2, 0.6, -0.06)):
        place(o, t, land, DO + Vector((x, 0.0, 0.004)), rz); o.scale = (0.85, 0.85, 1)
    stamp_on(P2['st_no'], t, ta, DO + Vector((-0.6, -0.05, 0.012))); stamp_on(P3['no'][0], t, ta + 0.15, DO + Vector((0.0, -0.05, 0.012)), 0.12)
    stamp_on(P2['st_ok'], t, tp + 0.4, DO + Vector((0.62, -0.1, 0.012)), 0.15)
    desk_cam(t, 174.99, 180.31, (0.0, -1.45, 1.55), (0.0, -1.3, 1.45), (0.0, 0.02, 0), lens=34)

def sh_r5_pass(t):
    tst = Wd(54, 'stood'); tsent = Wd(53, 'sent')
    if t < 184.75:        # two travellers in the carriage, the inspector in front of them
        inside_train_env()
        for i, P in enumerate(PW[1:3]):
            q = ls(1.0 + i * 0.75, -1.9 + i * 0.25, 0.06); kit.pose_pawn(P, q, face=math.pi + 0.2, bob=0.02 * abs(math.sin(t * 6 + i)) if t > 182.5 else 0, tilt=0.05 * math.sin(t * 5 + i) if t > 182.5 else 0)
        kit.pose_pawn(F['insp'], ls(-0.4, -1.6, 0.06), face=0.1)
        shoot(arc(t, 180.31, 184.75, ls(3.6, -1.2, 1.6), ls(3.3, -1.25, 1.55)), ls(0.7, -1.8, 1.0), 28, 3.5, ls(0.7, -1.8, 1.0), t, 0.35)
    else:                 # a copy and the receipt, sent afterwards; both fines stand
        env('dark')
        place(P2['c_copy'], t, tsent + 0.2, DO + Vector((-0.75, 0.2, 0.004)), 0.1); place(P2['c_receipt'], t, tsent + 0.6, DO + Vector((-0.15, 0.3, 0.008)), -0.05)
        for i, o in enumerate(P2['two']): place(o, t, 187.4 + i * 0.12, DO + Vector((0.45 + i * 0.55, -0.1, 0.004 + i * 0.004)), 0.08 - i * 0.12)
        stamp_on(P2['st_stands'], t, tst, DO + Vector((0.5, -0.25, 0.02))); stamp_on(P2['st_stands2'], t, tst + 0.18, DO + Vector((1.05, -0.25, 0.02)), 0.15)
        desk_cam(t, 184.75, 188.93, (0.15, -2.0, 2.0), (0.2, -1.85, 1.85), (0.15, 0.05, 0), lens=32, hits=[tst])

# ---- swarm D (22 Dec 2026): people in r6 + the inspection are posed with these (real people only; pawns keep the old calls)
def _d_look(P, face, pt, k=1.0, eyes=True, t=None, reading=False):
    """head (k of the way) and eyes on a world point; the head takes the turn smoothly, the eyes hold the point"""
    import human
    head = P['root'].location + Vector((0, 0, hum_en.eye_z(P)))
    v = Vector(pt) - head; yaw = (math.atan2(v.y, v.x) - face + math.pi) % (2 * math.pi) - math.pi
    pitch = -math.atan2(v.z, max(0.05, math.hypot(v.x, v.y)))
    human.look(P, pitch * k, yaw * k)
    if eyes:
        import face as face_
        bpy.context.view_layer.update(); face_.life(P, hum_en._now() if t is None else t, look_at=Vector(pt), reading=reading)

TK_S = 0.42          # the film's ticket card (0.21 x 0.117 m) at a real paper ticket's size in a hand (8.8 x 4.9 cm)
def _d_ticket(P, tk, lift, aim, t, side='r', reach=0.85, height=0.0):
    """a paper ticket held in the hand like human.hold_card's 'show' grip (palm behind it, thumb on the print), raised
    from the waist (lift 0) to chest height towards aim (lift 1; radians from facing, + = the figure's left). The
    ticket is not parented: it is placed where the hand holds it after the arm is solved (posing only), and the
    fingers are fitted to it (grasp, never through: hand_check counts it)."""
    import human
    from mathutils import Matrix
    sx = 1 if side == 'r' else -1; sgn = -1 if side == 'r' else 1
    S_ = human.SHOW; L = human._hand_len(P, side)
    loc = human._in_hand(P, side, sx * S_['x'], S_['y'] - 0.012, S_['z']); loc = Vector(loc); loc.z += 0.001
    rot = S_['rot'] * sx; co = Vector((loc.x, loc.y + L, loc.z))
    rest = P['rest']; sh = human._torso(P, rest['upperarm_' + side])
    d = Vector((math.cos(aim), math.sin(aim), 0))
    C1 = sh + Vector((0.14, 0, -0.16 + height)) + d * (0.30 * reach) * (P['leg'] / 0.9)
    r1 = human._frame(Vector((0, 0, 1)) - d * 0.2, d)
    C0 = Vector((0.24, sgn * 0.13, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z) + 0.06))
    r0 = human._frame(Vector((1, -sgn * 0.3, 0)), Vector((0.2, -sgn * 0.15, 1)))
    u = human._ss(lift)
    C = C0.lerp(C1, u) + Vector((0, 0, 0.04 * math.sin(math.pi * u)))
    r3 = human._mix_r(r0, r1, u) @ Matrix.Rotation(rot, 3, 'Z').transposed()
    human._arm_to(P, side, C - r3 @ co, r3, Vector((-0.3 + 0.2 * u, sgn * 0.55, sh.z - 0.55)), free=(r3 @ Vector((0, 0, 1)), C, 60.0 * u))
    human._grip_card(P, side)
    bpy.context.view_layer.update()
    pb = P['arm'].pose.bones['hand_' + side]
    tk.matrix_world = (P['arm'].matrix_world @ pb.matrix @ Matrix.Translation((0, L, 0)) @ Matrix.Translation(loc)
                       @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((TK_S, TK_S, 0.5, 1.0)))
    P.setdefault('grasp_placed', set()).add(tk.name)      # the ticket never shifts in the hand: same fit on every frame
    human._fit(P, side, tk, 'show')
    hum_en.hand_check(P, t)
    return tk.matrix_world.translation.copy()

def sh_r6_own(t):
    """'Every traveller needs their own ticket, in hand': five people waiting on the platform, each with their own
    ticket in their own hand (it floated beside them before), raised one after another on 'own ticket', looked at,
    not shown to us. She has hers on her phone. Camera unchanged (legacy)."""
    station_env(); lf.pose_train(0, 0)
    town = Wd(55, 'own'); thand = Wd(55, 'hand')
    # a loose group in depth (not a line-up): (x, y, face) in the station frame; nobody closer than 1.1 m
    GRP = [(-1.85, 2.75, -1.25), (-0.15, 2.05, -1.75), (0.3, 3.7, -1.35), (2.15, 2.7, -1.95), (1.85, 4.65, -1.5)]
    for i, P in enumerate(PW):
        x, y, f = GRP[i]; q = ls(x, y)
        b, tl_ = idle(t, i); kit.pose_pawn(P, q, face=f, bob=max(0, b), tilt=tl_)
        if not hum_en.is_h(P):          # pawns: the old floating ticket
            tk = P2['held'][i]; u = eb(rm(t, 190.0 + i * 0.22, 190.4 + i * 0.22)); fw = Vector((math.cos(f), math.sin(f), 0))
            tk.location = q + fw * 0.45 + Vector((0, 0, 0.95 + 0.25 * u)); tk.rotation_euler = (math.pi / 2 - 0.2, 0, f + math.pi / 2); tk.scale = (max(u, 0.001) * 1.4,) * 3
            continue
        t_up = town - 0.55 + [0.0, 0.35, 0.15, 0.6, 0.45][i]          # never all at once (no twins)
        lift = eio(rm(t, t_up, t_up + 0.7))
        if i == 0:                      # her: the ticket is on her phone
            pose_arm(P, 0.0, 0.15 + 0.35 * lift); phone_state(P, 'ph_ticket', None, t)
            continue
        tk = P2['held'][i]
        aim = [0, -0.55, -0.35, -0.7, -0.45][i]
        tp = _d_ticket(P, tk, 0.35 + 0.65 * lift, aim, t, reach=0.75)
        # eyes: waiting people look up the platform for the train; two check their ticket as it comes up, then look
        # up again (one beat each, offset: never the same move at the same time)
        up_pl = ls(-9.0, -0.4 + 0.3 * i, 1.65)
        if i in (2, 3):
            back = thand + (0.0 if i == 2 else 0.4); g = eio(rm(t, back - 0.1, back + 0.45))
            _d_look(P, f, tp.lerp(up_pl, g), k=0.55 + 0.15 * g, t=t, reading=g < 0.5)
        else: _d_look(P, f, up_pl, k=0.65, t=t)
    shoot(arc(t, 188.93, 193.3, ls(-4.6, 0.3, 1.5), ls(-3.5, 0.25, 1.45)), ls(-0.6, 2.4, 1.05), 28, 4.0, ls(-0.4, 2.3, 1.0), t, 0.35)

PAY = (-3.0, 4.42)        # she stands at the machine's payment terminal (right of the tray, clear of the screen)
def _d_five_life(t, tpaid):
    """'A group of five paid for five tickets at a machine': somebody has to pay. She stands at the terminal and taps
    her phone on it on 'paid' (it was nobody at the machine, five people standing still); the other four watch the
    tray or the screen, each their own way (real people only; five_at_machine stays as it is for c_five)."""
    if not hum_en.on(): return
    H = PW[0]; hp = ls(*PAY); term = mw((-0.20, 0.362, 0.98))     # props terminal (local y 0.20, its LCD) in lf's machine frame
    n = Vector((0.0, -math.cos(math.radians(12)), math.sin(math.radians(12))))
    f = face_to(hp, term)
    b, tl_ = idle(t, 0); kit.pose_pawn(H, hp, face=f, bob=max(0, b), tilt=tl_)
    eye = hp + Vector((0, 0, hum_en.eye_z(H)))
    fw = Vector((math.cos(f), math.sin(f), 0)); rt = Vector((math.sin(f), -math.cos(f), 0))
    rd = eye + fw * hum_en.PH_FW + rt * hum_en.PH_RT - Vector((0, 0, hum_en.PH_DN))
    tap = eio(rm(t, tpaid - 0.45, tpaid - 0.05)) * (1 - eio(rm(t, tpaid + 0.45, tpaid + 0.95)))
    ph = rd.lerp(term + n * 0.095, tap)                           # held just in front of the reader's privacy shield
    phone_state(H, 'ph_ticket' if t > tpaid + 0.3 else 'ph_app', None, t)
    hum_en.hold_at(H, ph, eye, 1.0)
    tray = mw(hum_en.remap('tray', (0, 0.45, 0.78)))
    g = eio(rm(t, tpaid + 0.6, tpaid + 1.1))                     # then she watches the tickets come out
    _d_look(H, f, (term if tap > 0.05 else ph).lerp(tray, g) if t < tpaid + 0.6 else tray, k=0.6, t=t, reading=False)
    for i, P in enumerate(PW[1:], 1):        # the others: tray, screen, tray, her (offset in time, never in step)
        q = ls(*QUEUE[i]); fq = face_to(q, MPOS)
        tgt = [None, tray, mw(hum_en.remap('scr', (0, 0.31, 1.36))), tray, eye][i]
        k_ = eio(rm(t, tpaid - 0.2 + 0.3 * i, tpaid + 0.4 + 0.3 * i))
        _d_look(P, fq, tgt, k=0.25 + 0.4 * k_, t=t)

def sh_r6_five(t):
    tpaid = Wd(56, 'paid'); ttook = Wd(57, 'took'); tlog = Wd(58, 'log'); t750 = Wd(59, '750'); t3000 = Wd(60, '3,000'); tstand = Wd(61, 'stand')
    if t < 197.0:         # A: the machine prints five
        station_env(); lf.pose_train(0, 1.0); five_at_machine(t); tickets_printing(t, tpaid - 0.1)
        _d_five_life(t, tpaid)
        c = arc(t, 193.3, 197.0, ls(-4.75, 1.45, 1.5), ls(-4.35, 1.85, 1.42)); shoot(c, ls(-3.1, 4.8, 1.18), 30, 2.4, ls(-3.0, 4.5, 1.1), t, 0.5)
    elif t < 199.3:       # B: she takes the first, four stay
        station_env(); five_at_machine(t); tickets_printing(t, tpaid - 0.1, t_take=ttook + 0.05)
        _d_five_life(t, tpaid)
        tr = mw(hum_en.remap('tray', (0, 0.45, 0.78))); k = eo(rm(t, 197.0, 199.3)); shoot(tr + Vector((-0.5 + 0.08 * k, -0.68 + 0.1 * k, 0.4)) * hum_en.mk('tray'), tr, 45, 2.0 / hum_en.mk('tray'), tr, t, 0.3)
    elif t < 202.3:       # C: the machine's log: five prints, 18:22:40 to 18:22:54
        station_env(); lf.pose_machine(t, [1] * 5, taken=[1], light_k=0.4)
        n = sum(1 for i in range(5) if t >= 199.45 + i * 0.33); lf.set_image(lf.MC['scr_mat'], SETS['t2']['log%d' % n])   # rows from the first word, no blank screen
        sc = mw(hum_en.remap('scr', (0, 0.31, 1.36))); k = eio(rm(t, 199.3, 202.3)); shoot(mw(hum_en.remap('scr', (0.3 - 0.1 * k, 1.75 - 0.2 * k, 1.45))), mw(hum_en.remap('scr', (0.2, 0.31, 1.33))), 40, 2.8 / hum_en.mk('scr'), sc, t, 0.25)   # log right of centre, chip top left
    else:                 # D-F: four slips on 750, the 3,000 total, all four fines stand
        env('dark'); hits = [Wd(59, 'Four') + 0.3, Wd(59, 'them') + 0.15, Wd(59, 'fined') + 0.1, t750]
        spots = [(-0.55, 0.1, 0.25), (0.05, -0.12, -0.12), (0.62, 0.15, 0.18), (0.02, 0.32, 0.06)]
        g = eio(rm(t, t3000 - 0.35, t3000 + 0.2))     # on "3,000" they slide into one stack
        for i, o in enumerate(P2['stack']):
            x, y, rz = spots[i]; p = DO + Vector((x * (1 - g), y * (1 - g) + 0.02 * i * g, 0.004 * (i + 1)))
            loc, rot, u = drop(t, hits[i] - 0.32, DO + Vector((x, y, 0)) + Vector((0.2, -0.3, 1.6)), DO + Vector((x, y, 0.004 * (i + 1))), rot_land=(0, 0, rz))
            if t >= hits[i] - 0.32: o.location = loc if t < t3000 - 0.35 else p
            else: o.location = Vector((0, 0, -100))
            o.rotation_euler = rot if t < t3000 - 0.35 else (0, 0, rz * (1 - g) + 0.03 * i)
        stamp_on(P2['st_stands'], t, tstand, DO + Vector((0.08, -0.05, 0.03)))
        if t < 205.8: desk_cam(t, 202.3, 205.8, (0.1, -1.55, 2.1), (0.1, -1.35, 1.9), (0.05, 0.1, 0), hits=[t750])
        else: desk_cam(t, 205.8, 212.0, (0.0, -1.2, 1.6), (0.05, -1.0, 1.4), (0.0, 0.05, 0), hits=[t3000, tstand])

KNEEL = 0.08          # the bus kneels at the stop (lowers its door side, as Danish city buses do): the step from the
                      # pavement is 0.255 m, not 0.335 m (a 0.335 m step bent the children's hips and knees past range)
def _d_bus_floor(x, y):
    """floor under (x, y) at the bus stop while the bus stands (x 0) and kneels: the doorway pocket behind the front
    door (cut_bus_doors: x 2.3-3.4, y -3.2 to -1.65, floor top 0.485 - KNEEL) or the pavement (0.15)"""
    return 0.485 - KNEEL if (2.3 <= x <= 3.4 and -3.2 <= y <= -1.65) else 0.15

# who walks when and where (a 2D walk simulation, lf.walk pacing: every pair keeps 0.25 m or more between bodies the
# whole way through the one door, and climb the step at about 1.1 m/s, not 1.4; the kids go first, the adult steps on at 'paying adult'; last: facing inside). Start times are seconds
# from the word 'free' (Wd(63, 'free') = 215.6): the voice stays the clock
KIDS_GO = {'k0': (-3.3, [(1.75, -4.45), (2.5, -4.0), (2.85, -3.5), (2.8, -2.9), (2.58, -2.05)], 0.8, 0.3),
           'k1': (-2.95, [(1.05, -4.75), (2.3, -4.15), (2.85, -3.55), (2.92, -2.95), (3.13, -2.3)], 0.85, 0.1),
           'A': (-2.25, [(0.35, -4.3), (1.9, -4.15), (2.85, -3.7), (2.85, -3.1), (2.75, -2.85)], 1.0, 0.2),
           'k2': (-0.7, [(-1.6, -5.45), (1.2, -4.45), (2.62, -3.8)], 1.15, 1.0)}     # from out of frame

def sh_r6_kids(t):
    env('day'); tfree = Wd(63, 'free'); tthird = Wd(64, 'third'); tfine = Wd(64, 'fine')
    bus_arrive(t, 205.0, 210.0, door_t=211.0)
    if hum_en.on() and t < 221.55:
        x_, door_ = bus_arrive(t, 205.0, 210.0, door_t=211.0); pose_bus(SETS['bus'], x_, x_ + 48, dz=-KNEEL, door=door_)  # knelt before the shot opens
        # one continuous scene (Mads: kids get on one after another, nobody through anybody): the two children walk up
        # and step on first ('ride free'), the adult last ('paying adult'), each in one walk onto the bus floor (feet on
        # the step: human.pose ground=), to their own spot in the doorway pocket; the adult turns to look back out. Then
        # the third child hurries up to the door and stops outside ('From the third child'); everyone looks at them.
        who = {'k0': KIDS[0], 'k1': KIDS[1], 'A': PW[1], 'k2': KIDS[2]}
        loc = {}
        for key, P in who.items():
            t0, pts, sp, f1 = KIDS_GO[key]; t0 += tfree
            w = lf.walk(t, t0, [(x, y, 0.15) for x, y in pts], speed=sp)
            w['face'] = lf.ang_lerp(w['face'], f1, eio(rm(t, w['t1'] - 0.2, w['t1'] + 0.9)))     # inside they face the driver (a slow turn, not lf.walk's 0.45 s)
            if key == 'A': w['face'] = lf.ang_lerp(w['face'], -0.9, eio(rm(t, tthird - 0.25, tthird + 0.65)))   # he turns back to the third child
            if key != 'k2' or t > t0 - 0.2:        # the third child is out of sight before (parked by park())
                P['ground'] = _d_bus_floor; lf.pose_walker(P, w)
            loc[key] = (w, P)
        eye_of = lambda key: loc[key][0]['loc'] + Vector((0, 0, _d_bus_floor(*loc[key][0]['loc'][:2]) - 0.15 + hum_en.eye_z(loc[key][1])))
        tk2 = tthird - 0.25                    # 'From the third child': heads turn to them, one after another
        for key, dl in (('A', 0.0), ('k0', 0.35), ('k1', 0.6)):
            w, P = loc[key]
            if t > w['t1'] - 0.3:              # once in: the kids look at the adult, the adult looks back out of the door
                g = eio(rm(t, tk2 + dl, tk2 + dl + 0.5)); kk = eio(rm(t, w['t1'] - 0.3, w['t1'] + 0.5))
                first = eye_of('A') if key != 'A' else loc['A'][0]['loc'] + Vector((-1.2, -2.5, 1.3))
                _d_look(P, w['face'], first.lerp(eye_of('k2'), g), k=kk * (0.55 + 0.25 * g), t=t)
        w2, P2_ = loc['k2']
        if t > w2['t1'] - 0.6: _d_look(P2_, w2['face'], eye_of('A'), k=0.7 * eio(rm(t, w2['t1'] - 0.6, w2['t1'] + 0.2)), t=t)   # and looks up at the adult
        if t < 217.3: shoot(arc(t, 212.0, 217.3, Vector((6.6, -7.9, 1.3)), Vector((6.1, -7.4, 1.3))), Vector((2.6, -3.6, 0.9)), 32, 4.0, Vector((2.85, -3.9, 0.8)), t, 0.4)
        else: shoot(arc(t, 217.3, 221.55, Vector((3.4, -9.4, 1.45)), Vector((3.1, -9.1, 1.4))), Vector((2.75, -4.2, 0.6)), 32, 4.5, Vector((2.6, -4.2, 0.6)), t, 0.4)
        return
    A = PW[1]; stand_p = Vector((2.85, -3.92, 0.15)); inside = Vector((2.85, -2.45, 0.15))
    if t < 217.3:         # an adult with two children gets on: the children ride free
        # real people (clip check 10 Dec): 0.9 s between them so each reaches the door when the one before is up the
        # step, and each walks on to their own spot inside the doorway pocket (cut_bus_doors: x 2.3-3.4, 1.55 m deep;
        # they all stopped on the same point behind the door)
        seq = [(A, 0.0, Vector((-0.25, 0.50, 0))), (KIDS[0], 0.9, Vector((0.35, 0.62, 0))), (KIDS[1], 1.8, Vector((0.1, 0.1, 0)))] if hum_en.on() else \
              [(A, 0.0, None), (KIDS[0], 0.55, None), (KIDS[1], 1.05, None)]
        for P, dt, spot in seq:
            t0 = tfree - 1.2 + dt; ws = 212.0 + (dt * 0.3 if spot is not None else dt)
            frm = stand_p + Vector((-0.6 - dt * (0.5 if spot is not None else 0.9), -0.5, 0))
            pts = [frm + Vector((-2.2, -0.4, 0)), frm, stand_p]; L = sum((b - a).length for a, b in zip(pts, pts[1:]))
            sp = max(1.1, L / max(0.1, t0 - ws - 0.3))      # arrive at the door before the boarding step (they jumped there)
            if t < t0: w = lf.walk(t, ws, [tuple(p_) for p_ in pts], speed=sp, face1=math.pi / 2); lf.pose_walker(P, w)
            elif spot is not None and t > t0 + 0.84 and spot.length > 0.01:     # on into the bus, to their own spot
                up_ = inside + Vector((0, 0, 0.32))      # on the bus floor (board() ends there)
                w = lf.walk(t, t0 + 0.84, [tuple(up_), tuple(up_ + spot)], speed=0.9, face0=math.pi / 2, face1=math.pi / 2 + (0.5 if spot.x > 0 else -0.5)); lf.pose_walker(P, w)
            else:
                loc, bob, sq, iu = board(t, t0, stand_p, inside if spot is None or spot.length > 0.01 else inside + spot)
                kit.pose_pawn(P, loc, face=math.pi / 2, bob=bob, squash=sq)
        shoot(arc(t, 212.0, 217.3, Vector((6.6, -7.9, 1.3)), Vector((6.1, -7.4, 1.3))), Vector((2.6, -3.6, 0.9)), 32, 4.0, Vector((2.85, -3.9, 0.8)), t, 0.4)
    elif t < 221.55:      # the third child: needs a ticket
        k = KIDS[2]; w = lf.walk(t, 217.0, [(-0.9, -5.4, 0.15), (1.6, -4.55, 0.15)], speed=1.6, face1=math.pi / 2 - 0.3); lf.pose_walker(k, w)
        kit.pose_pawn(A, Vector((2.5, -4.2, 0.15)), face=-math.pi / 2 - 0.9)
        kit.pose_pawn(KIDS[0], Vector((3.3, -4.0, 0.15)), face=math.pi + 0.3); kit.pose_pawn(KIDS[1], Vector((4.05, -3.8, 0.15)), face=math.pi + 0.5)
        shoot(arc(t, 217.3, 221.55, Vector((3.4, -9.4, 1.45)), Vector((3.1, -9.1, 1.4))), Vector((2.75, -4.2, 0.6)), 32, 4.5, Vector((2.6, -4.2, 0.6)), t, 0.4)
    else:                 # and the adult gets the fine
        env('dark'); place(P2['child'], t, tfine, DO + Vector((0, 0, 0.004)), 0.06)
        desk_cam(t, 221.55, 222.58, (0.05, -1.2, 1.5), (0.05, -1.1, 1.42), (0, 0, 0), hits=[tfine])

SHOT_FN2 = {'st_field': sh_st_field, 'st_3sec': sh_st_3sec, 'st_wait': sh_st_wait, 'r2_spin': sh_r2_spin, 'r2_slow': sh_r2_slow, 'r2_fwd': sh_r2_fwd,
            'r3_map': sh_r3_map, 'r3_air': sh_r3_air, 'r3_plan': sh_r3_plan, 'r4_batt': sh_r4_batt, 'r4_crack': sh_r4_crack,
            'r5_later': sh_r5_later, 'r5_copies': sh_r5_copies, 'r5_pass': sh_r5_pass, 'r6_own': sh_r6_own, 'r6_five': sh_r6_five, 'r6_kids': sh_r6_kids}




# ================================================================== batch 3 (3:43 to 6:43): inspection, costs, steps, odds, the end
P3 = {}
def textures3():
    T = {}
    def paper(name, w, h, draw, bg=(250, 247, 238)):
        def dr(img, d, F):
            d.rectangle((0, 0, w - 1, h - 1), fill=bg + (255,)); draw(d, F)
        return lf.png(name, w, h, dr)
    def chip(name, text, col=(246, 196, 25)):
        def dr(img, d, F):
            d.rounded_rectangle((0, 0, 799, 199), 30, fill=(14, 26, 40, 255)); d.rounded_rectangle((6, 6, 793, 193), 26, outline=col + (255,), width=6)
            f = F(62 if len(text) < 22 else 50, 850)
            if d.textlength(text, font=f) > 720 and ' · ' in text:     # a long label goes on two lines
                a_, b_ = text.split(' · ', 1); sz = 50
                while sz > 24 and max(d.textlength(a_ + ' ·', font=F(sz, 850)), d.textlength(b_, font=F(sz, 850))) > 720: sz -= 2
                f = F(sz, 850)
                d.text((400, 72), a_ + ' ·', font=f, fill=(240, 236, 226, 255), anchor='mm'); d.text((400, 128), b_, font=f, fill=(240, 236, 226, 255), anchor='mm')
            else: d.text((400, 100), text, font=f, fill=(240, 236, 226, 255), anchor='mm')
        lf.png(name, 800, 200, dr)
    def idc(d, F):
        d.rectangle((0, 0, 855, 90), fill=(31, 120, 170, 255)); d.text((30, 18), 'DRIVING LICENCE', font=F(54, 900), fill=(255, 255, 255, 255))
        d.rounded_rectangle((40, 130, 290, 460), 18, fill=(205, 212, 220, 255)); d.ellipse((115, 175, 215, 275), fill=(150, 160, 172, 255)); d.pieslice((80, 270, 250, 470), 180, 360, fill=(150, 160, 172, 255))
        for i, (a, b) in enumerate((('Name', 'A. Traveller'), ('Born', '01.01.1990'), ('No.', '12345678'))):
            y = 140 + i * 105; d.text((330, y), a, font=F(30, 650), fill=(110, 120, 130, 255)); d.text((330, y + 36), b, font=F(50, 850), fill=(17, 22, 27, 255))
    paper('card_id', 856, 540, idc, bg=(236, 241, 246))
    def stamp(name, text, col):
        lf.png(name, 400, 400, stamp_draw(text, col))
    stamp('stamp_valid', 'TICKET FOR THIS TRIP', (31, 160, 140)); stamp('stamp_hold', 'DEADLINE ON HOLD', (214, 150, 10)); stamp('stamp_first', 'FIRST COMPLAINT', (31, 160, 140))
    def slipimg(name, where, amount, head, old=None):
        def draw(img, d, F):
            d.rectangle((0, 0, 599, 839), fill=(250, 247, 238, 255)); d.rectangle((0, 0, 599, 120), fill=head + (255,))
            d.text((36, 22), 'KONTROLAFGIFT', font=F(50, 900), fill=(17, 22, 27, 255)); d.text((36, 80), 'Control fee', font=F(28, 650), fill=(17, 22, 27, 255))
            ws = 46
            while ws > 30 and d.textlength(where, font=F(ws, 800)) > 528: ws -= 2
            d.text((36, 170), where, font=F(ws, 800), fill=(75, 85, 96, 255))
            for i, ln in enumerate(('Date  14.03.2026   08:42', 'No valid ticket shown', 'Inspector ID 0417')):   # small print (Mads 21 Dec: real-looking)
                d.text((36, 252 + i * 54), ln, font=F(30, 600), fill=(88, 96, 104, 255))
            if old:
                d.text((36, 430), old, font=F(60, 800), fill=(150, 150, 146, 255)); d.line((30, 466, 250, 466), fill=(224, 73, 61, 255), width=10)
            d.text((36, 500), 'AMOUNT', font=F(30, 800), fill=(75, 85, 96, 255)); d.text((36, 540), amount, font=F(150 if len(amount) <= 7 else 112, 900), fill=(17, 22, 27, 255))
            d.text((36, 760), 'Pay within 14 days', font=F(30, 650), fill=(75, 85, 96, 255))
        lf.png(name, 600, 840, draw)
    slipimg('slip_cut', 'Metro', '125 kr.', (31, 181, 164), old='750 kr.')
    # 2027 fines (Mads yes 22 Dec): Movia 1,000 kr., West Denmark 1,100 kr. from 1 Jan 2027 (Midttrafik/Ritzau 16 Nov 2026)
    slipimg('slip_movia', 'Movia bus', '1,000 kr.', (246, 196, 25)); slipimg('slip_west', 'Bus · Jutland · Funen', '1,100 kr.', (91, 141, 214))
    chip('lab_rail', 'DSB trains · Copenhagen metro · Copenhagen light rail', (31, 181, 164)); chip('lab_bus', 'Movia buses', (246, 196, 25)); chip('lab_west', 'Buses in Jutland · Funen', (91, 141, 214))
    chip('lab_movia', 'Movia · 2025', (31, 181, 164)); chip('lab_dsb', 'DSB · its own fines', (246, 196, 25))
    chip('lab_company', 'The company', (31, 181, 164)); chip('lab_board', 'Complaints board', (246, 196, 25))
    def cal(d, F):
        d.rectangle((0, 0, 699, 120), fill=(224, 73, 61, 255)); d.text((350, 60), '14 DAYS TO PAY', font=F(60, 900), fill=(255, 255, 255, 255), anchor='mm')
        for i in range(14):
            cx = 60 + (i % 7) * 96; cy = 230 + (i // 7) * 150
            d.rounded_rectangle((cx - 40, cy - 55, cx + 40, cy + 55), 12, fill=(234, 230, 220, 255)); d.text((cx, cy), str(i + 1), font=F(48, 850), fill=(17, 22, 27, 255), anchor='mm')
        d.text((350, 600), 'from the day of the fine', font=F(36, 650), fill=(75, 85, 96, 255), anchor='mm')
    paper('cal14', 700, 680, cal)
    lf.png('xmark', 200, 200, lambda img, d, F: (d.line((30, 30, 170, 170), fill=(224, 73, 61, 240), width=26), d.line((170, 30, 30, 170), fill=(224, 73, 61, 240), width=26)))
    def envl(name, head, sub, col):
        def dr(d, F):
            d.polygon(((0, 0), (450, 260), (899, 0)), fill=(232, 226, 212, 255)); d.line((0, 0, 450, 260, 899, 0), fill=(200, 194, 182, 255), width=6)
            d.rectangle((0, 330, 899, 420), fill=col + (255,)); d.text((450, 375), head, font=F(54 if len(head) < 24 else 40, 900), fill=(255, 255, 255, 255), anchor='mm')
            d.text((450, 500), sub, font=F(64, 900), fill=col + (255,), anchor='mm')
        paper(name, 900, 600, dr)
    envl('env_rem', 'REMINDER', '+ fee', (214, 150, 10)); envl('env_rem2', '2nd REMINDER', '+ fee', (214, 110, 10)); envl('env_debt', 'Danish Debt Collection Agency', '+ its own fee', (190, 50, 40))
    lf.png('qmark', 400, 400, lambda img, d, F: d.text((200, 210), '?', font=F(380, 900), fill=(246, 196, 25, 255), anchor='mm'))
    def note(d, F):
        for i in range(12): d.line((0, 120 + i * 60, 599, 120 + i * 60), fill=(190, 205, 225, 255), width=3)
        d.line((70, 0, 70, 839), fill=(230, 150, 150, 255), width=4)
        for i, ln in enumerate(('Fine no. 4417', 'Time: 18:24', 'Place: metro,', 'Norreport', 'platform 2', 'Inspector: 112')):
            d.text((96, 70 + i * 60 + 6), ln, font=F(42, 600), fill=(30, 50, 110, 255))
    paper('note', 600, 840, note, bg=(252, 250, 236))
    def letter(d, F):
        d.text((40, 40), 'COMPLAINT', font=F(56, 900), fill=(17, 22, 27, 255)); d.text((40, 110), 'To: the company named', font=F(34, 650), fill=(75, 85, 96, 255)); d.text((40, 150), 'on the fine', font=F(34, 650), fill=(75, 85, 96, 255))
        for i, ln in enumerate(('I was given a control fee on', '14 March 2026 on the metro.', 'My ticket was bought before', 'I boarded: the receipt and', 'a screenshot are attached.')):
            d.text((40, 222 + i * 50), ln, font=F(32, 600), fill=(88, 96, 104, 255))
        d.text((40, 520), 'Please put the payment', font=F(36, 800), fill=(17, 22, 27, 255)); d.text((40, 565), 'deadline on hold.', font=F(36, 800), fill=(17, 22, 27, 255))
        for i, ln in enumerate(('Kind regards,', 'A. Traveller', 'Attached: receipt, screenshot')):
            d.text((40, 642 + i * 50), ln, font=F(32, 600), fill=(88, 96, 104, 255))
    paper('letter', 600, 840, letter)
    def err(img, d, F):
        from PIL import Image
        d.rectangle((0, 0, 599, 839), fill=(250, 247, 238, 255))
        ph = Image.open(os.path.join(TEX, 'ph_error.png')).convert('RGBA').resize((300, 633)); img.paste(ph, (150, 60), ph)
        d.text((300, 770), 'PHOTO', font=F(48, 900), fill=(75, 85, 96, 255), anchor='mm')
    lf.png('card_err', 600, 840, err)
    def why(name, label, icon):
        def dr(d, F):
            d.rounded_rectangle((0, 0, 499, 619), 28, fill=(14, 26, 40, 255)); icon(d, F)
            d.text((250, 520), label, font=F(46 if len(label) < 14 else 38, 850), fill=(240, 236, 226, 255), anchor='mm')
        paper(name, 500, 620, dr, bg=(14, 26, 40))
    def i_sig(d, F):
        for i in range(4): d.rectangle((130 + i * 66, 360 - (40 + i * 60), 180 + i * 66, 360), fill=(246, 196, 25, 255) if i == 0 else (60, 72, 82, 255))
    def i_hurry(d, F):
        d.ellipse((150, 120, 350, 320), outline=(246, 196, 25, 255), width=16); d.line((250, 220, 250, 150), fill=(246, 196, 25, 255), width=14); d.line((250, 220, 300, 250), fill=(246, 196, 25, 255), width=14)
        for i in range(3): d.line((80, 160 + i * 50, 130, 160 + i * 50), fill=(150, 170, 178, 255), width=10)
    def i_rules(d, F):
        d.rounded_rectangle((160, 110, 340, 360), 12, fill=(240, 236, 226, 255)); d.text((250, 235), '?', font=F(150, 900), fill=(14, 26, 40, 255), anchor='mm')
    why('why_signal', 'Bad signal', i_sig); why('why_hurry', 'In a hurry', i_hurry); why('why_rules', "Didn't know the rules", i_rules)
    def cards(d, F):
        d.text((44, 250), 'Order: 2 cards', font=F(42, 800), fill=(150, 170, 178, 255))
        d.rounded_rectangle((36, 320, 444, 560), 26, fill=(31, 181, 164, 255)); d.text((64, 350), 'Copenhagen', font=F(48, 900), fill=(4, 22, 27, 255)); d.text((64, 410), 'Card · adult 1', font=F(40, 700), fill=(4, 22, 27, 255))
        for x in range(36, 444, 30): d.line((x, 600, x + 16, 600), fill=(150, 170, 178, 255), width=5); d.line((x, 840, x + 16, 840), fill=(150, 170, 178, 255), width=5)
        for y in range(600, 840, 30): d.line((36, y, 36, y + 16), fill=(150, 170, 178, 255), width=5); d.line((444, y, 444, y + 16), fill=(150, 170, 178, 255), width=5)
        d.text((240, 720), 'card 2 missing', font=F(40, 800), fill=(224, 73, 61, 255), anchor='mm')
    T['cards1'] = phone_png('ph_cards1', 'My cards', cards)
    return T

def build3():
    T3 = textures3(); SETS['t3'] = T3
    lf.PH['screens'].update({'cards1': T3['cards1']})
    def S(name, key, w=0.6, h=0.84):
        o = slip(name, key, w=w, h=h); PARK.append(o); return o
    P3['id'] = S('sl_id', 'card_id', 0.64, 0.4)
    P3['valid'] = alpha_plane('st_valid', 0.46, 0.46, 'stamp_valid', emit=0.25); P3['hold'] = alpha_plane('st_hold', 0.42, 0.42, 'stamp_hold', emit=0.25)
    P3['first'] = alpha_plane('st_first', 0.42, 0.42, 'stamp_first', emit=0.25); P3['ok2'] = alpha_plane('st_ok2', 0.42, 0.42, 'stamp_ok', emit=0.25)
    P3['no'] = [alpha_plane('st_no3_%d' % i, 0.4, 0.4, 'stamp_no', emit=0.25) for i in range(3)]
    for k in ('slip_metro', 'slip_movia', 'slip_west'): P3[k] = S('s3_' + k, k)
    P3['cut'] = S('s3_cut', 'slip_metro'); P3['fine'] = S('s3_fine', 'slip_metro')
    for k in ('lab_rail', 'lab_bus', 'lab_west', 'lab_company', 'lab_board'): P3[k] = S('c3_' + k, k, 0.64, 0.16)
    P3['cal'] = S('s3_cal', 'cal14', 0.7, 0.68)
    P3['x'] = [alpha_plane('xm%d' % i, 0.085, 0.085, 'xmark', emit=0.3) for i in range(14)]
    for k in ('env_rem', 'env_rem2', 'env_debt'): P3[k] = S('s3_' + k, k, 0.66, 0.44)
    for k in ('note', 'letter', 'card_err', 'letter2'): P3[k] = S('s3_' + k, 'letter' if k == 'letter2' else k)
    for k in ('why_signal', 'why_hurry', 'why_rules'): P3[k] = S('s3_' + k, k, 0.42, 0.52)
    P3['q'] = alpha_plane('q3', 0.7, 0.7, 'qmark', emit=1.4)
    P3['rim'] = light('slip_glow', 'AREA', (0, 0, -100), 0, (0.3, 1.0, 0.85), size=1.0, shadow=False)
    # camera phone (rule: they can take a photo of your ID): face down, a flash
    cp = empty('camph', (0, 0, -100)); PARK.append(cp); P3['camph'] = cp
    box('camph_b', (0.3, 0.62, 0.03), (0, 0, 0), M['phone'], cp, bevel=0.025)
    P3['flash_m'] = mat('flashm', (0.9, 0.9, 0.9), 0.3, emit=(1, 1, 1), es=0.0); box('camph_f', (0.04, 0.04, 0.01), (0.08, 0.24, -0.018), P3['flash_m'], cp)
    P3['flash'] = light('camph_l', 'POINT', (0.08, 0.24, -0.08), 0, (1.0, 0.97, 0.92), cp, shadow=False)
    # a home, for "back home"
    hm = empty('home', (0, 0, -100)); PARK.append(hm); P3['home'] = hm
    box('hm_w', (0.6, 0.5, 0.38), (0, 0, 0.19), M['gCream'], hm, bevel=0.02)
    for s_ in (-1, 1): box('hm_r', (0.66, 0.34, 0.04), (0, s_ * 0.13, 0.48), M['gCoral'], hm, rot=(s_ * math.radians(-38), 0, 0))
    box('hm_d', (0.12, 0.02, 0.2), (0.12, -0.255, 0.1), M['dark'], hm); box('hm_win', (0.14, 0.02, 0.12), (-0.14, -0.255, 0.22), mat('hmwin', (0.2, 0.15, 0.05), 0.4, emit=(1.0, 0.75, 0.35), es=2.0), hm)
    # coins (160 kr. fee)
    P3['coins'] = [cyl('coin%d' % i, 0.08, 0.022, (0, 0, -100), M['gYel']) for i in range(4)]; PARK.extend(P3['coins'])

# ------------------------------------------------------------------ batch 3 shots
def _d_old_in_car(t):
    """the pawn version (humans=0)"""
    I = F['insp']; lf.pose_train(0.0, 1.0 - rm(t, 226.6, 227.2))
    for i, (x, y, f) in enumerate(((-1.3, -1.9, 0.1), (-2.2, -1.25, 0.3), (-3.1, -1.95, -0.2))):
        b, tl_ = idle(t, i); kit.pose_pawn(PW[i + 1], ls(x, y, 0.06), face=f, bob=max(0, b), tilt=tl_)
    p1 = board_metro((-2.4, 2.6), 0.0, (0.35, -1.35)); w = lf.walk(t, 221.4, p1, speed=1.25)
    if t < w['t1']: lf.pose_walker(I, w)
    else: w = walker(I, t, w['t1'], [p1[-1], tuple(ls(-0.35, -1.55, 0.06))], speed=0.8, face1=math.pi - 0.3)
    sc = P2['scan']; fw = Vector((math.cos(w['face']), math.sin(w['face']), 0)); sc.location = w['loc'] + fw * 0.42 + Vector((0.0, -0.18, 1.0)); sc.rotation_euler = (math.radians(-60), 0, w['face'] - math.pi / 2)

def _d_palm_down(I, k, t):
    """calm authority (HUMANS.md: palm down = calming, never a finger at a person): his free left hand flat, palm down,
    at waist height in front of him for a moment ('one moment' / 'may I see')"""
    if k <= 0.001: return
    import human
    f = I['root'].rotation_euler.z; fw = Vector((math.cos(f), math.sin(f), 0)); lt = Vector((-math.sin(f), math.cos(f), 0))
    z = I['root'].location.z + I['rest']['thigh_l'].z + 0.12
    p = I['root'].location + fw * 0.34 + lt * 0.2; p.z = z
    human.hand_on(I, 'l', p, (0, 0, 1), along=fw + lt * 0.25, k=k)

def _d_her_phone(P, face, t, show, toward, key='ph_ticket'):
    """her phone ticket in her right hand: show 0 = held to read (screen to her eyes), 1 = held out at chest height,
    screen turned to <toward> (the inspector). One kept grip, the phone moves only with the hand (no pop between holds)."""
    fw = Vector((math.cos(face), math.sin(face), 0)); rt = Vector((math.sin(face), -math.cos(face), 0))
    eye = P['root'].location + Vector((0, 0, hum_en.eye_z(P)))
    rd = eye + fw * hum_en.PH_FW + rt * hum_en.PH_RT - Vector((0, 0, hum_en.PH_DN))
    to = Vector(toward) - eye; to.z = 0; to = to.normalized() if to.length > 1e-4 else fw
    sh = eye + to * 0.34 + rt * 0.05 - Vector((0, 0, 0.36))
    u = eio(clamp(show))
    ph = rd.lerp(sh, u) + Vector((math.sin(t * 1.3) * 0.002, 0, math.sin(t * 1.7 + 1) * 0.002))
    look = (eye + Vector((0, 0, 0.02))).lerp(Vector(toward), u)
    phone_state(P, key, None, t)
    hum_en.hold_at(P, ph, look, 1.0)
    bpy.context.view_layer.update()
    return P['ph'].matrix_world.translation.copy()

INSP_IN = [(-1.2, 1.9, 0.0), (-0.3, 0.95, 0.0), (0.0, 0.3, 0.0), (0.0, -0.55, 0.06), (-0.55, -1.85, 0.06), (-1.6, -2.0, 0.06), (-2.2, -2.0, 0.06)]
HER_CAR = (-2.05, -1.32)          # she stands on the platform side between the poles (x -1.0 / -3.6)
def sh_in_car(t):
    """'So what does an inspection look like? Inspectors can check your ticket during the whole trip.' One walk for the
    inspector (no stop half-way): in through the door, down the aisle, he turns to her. As he arrives his free hand
    goes palm down (calm, 'may I see'), she looks up and holds her phone ticket out, he raises the scanner to it on
    'check', it reads on 'ticket', he lowers it and reads the result. The others react a little: one glances up,
    one hand tightens. One camera move: from the door, as he steps in, along the aisle to the two of them."""
    station_env(); ti = Wd(67, 'Inspectors'); tchk = Wd(67, 'check'); ttk = Wd(67, 'ticket'); twh = Wd(67, 'whole')
    if not hum_en.on():
        _d_old_in_car(t)
        shoot(arc(t, 222.58, 228.91, ls(3.6, -1.55, 1.55), ls(3.3, -1.6, 1.5)), ls(0.0, -0.4, 1.15), 24, 3.5, ls(0, -0.6, 1.0), t, 0.35); return
    import human
    I = F['insp']; H = PW[0]
    lf.pose_train(0.0, 1.0 - eio(rm(t, tchk - 3.3, tchk - 2.6)))          # the doors close behind him
    # the others: background, each their own stance; one glances up as he passes, one hand tightens
    OTH = [(PW[1], (-3.3, -1.95), 0.35), (PW[2], (-4.35, -1.55), 0.1), (PW[3], (-5.3, -2.0), 0.45)]
    for i, (P, (x, y), f) in enumerate(OTH):
        b, tl_ = idle(t, i + 1); kit.pose_pawn(P, ls(x, y, 0.06), face=f, bob=max(0, b), tilt=tl_)
    # the inspector: one walk, then he turns to her (0.9 s, not a snap)
    L_in = sum((Vector(b) - Vector(a)).length for a, b in zip(INSP_IN, INSP_IN[1:]))
    w = lf.walk(t, tchk - 0.8 - (L_in / 1.0 + 0.25), [tuple(ls(*p)) for p in INSP_IN], speed=1.0)   # calm pace, arrives 0.8 s before 'check'; at the cut he is stepping in
    hp = ls(HER_CAR[0], HER_CAR[1], 0.06)
    f_to_her = face_to(w['loc'], hp) + 0.15       # squared up a little left of her: her phone comes out on his scanner (right) side
    if t > w['t1'] - 0.3: w['face'] = lf.ang_lerp(w['face'], f_to_her, eio(rm(t, w['t1'] - 0.3, w['t1'] + 0.9)))
    lf.pose_walker(I, w)
    i_eye = w['loc'] + Vector((0, 0, hum_en.eye_z(I)))
    # her: reads her phone; looks up as he comes down the aisle, holds the ticket out to him, then back to reading
    hf = lf.ang_lerp(-1.3, face_to(hp, ls(-2.2, -2.0)), eio(rm(t, tchk - 1.8, tchk - 0.9)))   # turns towards him as he arrives (38 deg)
    b, tl_ = idle(t, 0); kit.pose_pawn(H, hp, face=hf, bob=max(0, b), tilt=tl_)
    show = rm(t, tchk - 0.75, tchk - 0.15) * (1 - rm(t, twh, twh + 0.6))
    ph = _d_her_phone(H, hf, t, show, i_eye)
    up = eio(rm(t, tchk - 1.6, tchk - 1.2))                                # a glance up at him, then the phone (eyes lead)
    _d_look(H, hf, ph.lerp(i_eye, up * (1 - 0.7 * eio(rm(t, tchk - 0.3, tchk + 0.2))) * (1 - eio(rm(t, twh + 0.2, twh + 0.7)))), k=0.6, t=t, reading=up < 0.5)
    # his scanner: at the waist on the walk, up to her phone on 'check', reads on 'ticket', down again to read the result
    rs = eio(rm(t, tchk - 0.3, tchk + 0.25)) * (1 - eio(rm(t, twh - 0.1, twh + 0.5)))
    if rs > 0.001: human.hold_scanner(I, rs, target=ph); hum_en.hand_check(I, t)
    _d_palm_down(I, math.sin(math.pi * rm(t, tchk - 1.0, tchk - 0.1)) ** 2 if t < tchk else 0.0, t)
    if t > w['t1'] - 1.0:              # his eyes: on her as he arrives, on her phone while scanning, then on his screen
        g = eio(rm(t, twh - 0.05, twh + 0.45)); kk = 0.7 * eio(rm(t, w['t1'] - 1.0, w['t1'] - 0.2))
        sc_ = I['scanner'].matrix_world.translation.copy(); h_eye = H['root'].location + Vector((0, 0, hum_en.eye_z(H)))
        _d_look(I, w['face'], h_eye.lerp(ph, eio(rm(t, tchk - 0.3, tchk + 0.2))).lerp(sc_, g), k=kk, t=t)
    # reactions: PW[1] glances up at him as he passes (then away), PW[2]'s free hand tightens, then lets go
    P, (x, y), f = OTH[0]; g1 = eio(rm(t, tchk - 1.4, tchk - 0.9)) * (1 - eio(rm(t, tchk + 0.6, tchk + 1.2)))
    _d_look(P, f, i_eye.lerp(ls(-6.0, -0.5, 1.5), 1 - g1) if g1 > 0 else ls(-6.0, -0.5, 1.5), k=0.3 + 0.35 * g1, t=t)
    P, (x, y), f = OTH[1]; tn = eio(rm(t, tchk - 1.2, tchk - 0.4)) * (1 - eio(rm(t, twh - 0.2, twh + 0.6)))
    human.relax(P, 'r', tense=0.85 * tn); human.relax(P, 'l', tense=0.3 * tn)
    _d_look(P, f, i_eye, k=0.25 + 0.2 * tn, t=t)
    # camera: ONE eased move: holds on the open door, then as he steps in it follows him down the aisle to the check
    k = eio(rm(t, tchk - 3.9, tchk - 0.5))
    loc = ls(3.55, -1.58, 1.56).lerp(ls(2.3, -2.02, 1.5), k) + Vector((-0.04 * rm(t, 222.58, 228.91), 0, 0))
    tg = ls(0.05, -0.45, 1.15).lerp(ls(-2.05, -1.75, 1.22), k)
    shoot(loc, tg, 28 + 7 * k, 3.5 - 0.7 * k, tg, t, 0.35)

def _d_old_in_off(t):
    P = PW[0]; I = F['insp']; tg = Wd(68, 'get')
    out = list(reversed(board_metro((-1.4, 2.1), 0.0, (0.5, -1.35))))
    w = walker(P, t, 229.0, out, speed=1.2, face1=math.pi * 0.75)
    iw = walker(I, t, tg + 0.2, [tuple(ls(2.6, 3.2)), tuple(ls(-0.6, 2.3))], speed=1.0, face1=face_to(ls(-0.6, 2.3), ls(-1.4, 2.1)))
    sc = P2['scan']; fw = Vector((math.cos(iw['face']), math.sin(iw['face']), 0)); sc.location = iw['loc'] + fw * 0.42 + Vector((0, 0, 1.0)); sc.rotation_euler = (math.radians(-60), 0, iw['face'] - math.pi / 2)

HER_OFF = [(0.5, -1.35, 0.06), (0.0, -0.55, 0.06), (0.0, 0.3, 0.0), (-0.9, 1.15, 0.0), (-1.3, 1.95, 0.0)]
INSP_OFF = [(-0.75, 3.55, 0.0), (-1.15, 2.75, 0.0)]
OFF_P3 = [(-4.3, -1.4, 0.06), (-4.6, -0.55, 0.06), (-4.6, 0.3, 0.0), (-3.5, 2.4, 0.0), (-1.7, 7.8, 0.0)]   # someone else leaving
def sh_in_off(t):
    """'...and also right after you get off, until you've left the platform or the metro area.' Another stop, a cut
    (new time): she gets off and heads for the exit, another passenger leaves from the next door; an inspector waiting
    on the platform steps into her way on 'left the platform', palm down, she stops and shows her phone ticket, he scans
    it as the train pulls out. Camera unchanged (legacy)."""
    station_env(); tg = Wd(68, 'get'); tl_ = Wd(68, 'left'); tpl = Wd(68, 'platform'); tma = Wd(68, 'metro')
    go = tl_ + 0.4; u = rm(t, go, go + 6.0); lf.pose_train(26 * u * u, 1.0 - rm(t, go - 0.8, go - 0.3))
    shoot(arc(t, 228.91, 234.01, ls(5.0, 2.6, 1.6), ls(4.4, 2.3, 1.55)), ls(-0.4, 0.9, 1.0), 30, 4.0, ls(-0.5, 1.8, 1.0), t, 0.4)
    if not hum_en.on(): _d_old_in_off(t); return
    import human
    H = PW[0]; I = F['insp']
    w = lf.walk(t, tg - 1.37, [tuple(ls(*p)) for p in HER_OFF], speed=1.15, face1=face_to(ls(*HER_OFF[-1][:2]), ls(*INSP_OFF[-1][:2])))
    lf.pose_walker(H, w)
    iw = lf.walk(t, tl_ - 0.3, [tuple(ls(*p)) for p in INSP_OFF], speed=0.75, face0=-1.9, face1=face_to(ls(*INSP_OFF[-1][:2]), ls(*HER_OFF[-1][:2])))   # he watches the doors, then steps to her
    lf.pose_walker(I, iw)
    b3 = PW[3]; w3 = lf.walk(t, tg - 1.0, [tuple(ls(*p)) for p in OFF_P3], speed=1.3); lf.pose_walker(b3, w3)   # someone else leaves too
    h_eye = w['loc'] + Vector((0, 0, hum_en.eye_z(H))); i_eye = iw['loc'] + Vector((0, 0, hum_en.eye_z(I)))
    # she steps off reading her phone ticket, looks up at him on 'left', holds it out on 'metro'; he scans it
    show = rm(t, tma - 0.45, tma + 0.15)
    ph = _d_her_phone(H, w['face'], t, show, i_eye)
    lk = eio(rm(t, tl_ - 0.4, tl_ + 0.1))
    _d_look(H, w['face'], ph.lerp(i_eye, lk * (1 - 0.5 * eio(rm(t, tma, tma + 0.5)))), k=0.6, t=t, reading=lk < 0.5)
    rs = eio(rm(t, tma + 0.1, tma + 0.6))
    if rs > 0.001: human.hold_scanner(I, rs, target=ph); hum_en.hand_check(I, t)
    _d_palm_down(I, math.sin(math.pi * rm(t, tpl - 0.15, tpl + 0.85)) ** 2, t)
    if t > tl_ - 0.9: _d_look(I, iw['face'], h_eye.lerp(ph, rs), k=0.6 * eio(rm(t, tl_ - 0.9, tl_ - 0.3)), t=t)

def sh_in_id(t):
    env('dark'); tid = Wd(70, 'ID'); tph = Wd(71, 'photo')
    place(P3['id'], t, min(tid, 234.4), DO + Vector((0, 0, 0.004)), 0.05)
    cp = P3['camph']
    if t > 238.8:
        u = eo(rm(t, 238.8, 239.6)); cp.location = DO + Vector((0.05, -0.05 - 0.4 * (1 - u), 0.55 + 0.3 * (1 - u))); cp.rotation_euler = (math.pi - 0.25, 0, 0.1)
    fl = pulse(t, [tph], 0.2); P3['flash'].data.energy = 900 * fl; P3['flash_m'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 60 * fl
    if t < 238.8: desk_cam(t, 234.01, 238.8, (0.0, -0.9, 0.9), (0.0, -0.75, 0.8), (0, 0, 0), lens=40, hits=[min(tid, 234.4)])
    else: desk_cam(t, 238.8, 241.66, (0.6, -1.3, 1.0), (0.5, -1.2, 0.95), (0.0, 0.0, 0.25), lens=34)

def sh_in_slip(t):
    env('dark'); tt = Wd(73, 'ticket')
    o = P3['slip_metro']; place(o, t, 241.95, DO + Vector((0, 0, 0.004)), 0.04)
    stamp_on(P3['valid'], t, tt, DO + Vector((0.12, -0.18, 0.012)), 0.18)
    g = rm(t, tt - 0.1, tt + 0.5)
    P3['rim'].location = DO + Vector((0, 0, 0.9)); P3['rim'].data.energy = 60 * g * (0.85 + 0.15 * math.sin(t * 3))
    desk_cam(t, 241.66, 247.2, (0.05, -1.25, 1.4), (0.05, -1.0, 1.2), (0, 0, 0), hits=[241.95, tt])

def sh_co_board(t):
    # three fines side by side (2027): metro/trains 750, Movia buses 1,000, buses in Jutland and on Funen 1,100.
    # The camera walks left to right with the voice, then pulls back to all three (one move per hold, eased).
    env('dark'); t750 = Wd(77, '750'); t1000 = Wd(78, '1,000'); t1100 = Wd(78, '1,100'); tj = Wd(78, 'Jutland')
    q = P3['q']; u = eo(rm(t, 247.3, 248.0)) * (1 - eio(rm(t, t750 - 0.5, t750 - 0.1)))
    q.location = DO + Vector((0, 0.1, 0.45 + 0.04 * math.sin(t * 2))); q.rotation_euler = (math.pi / 2, 0, 0.15 * math.sin(t)); q.scale = (max(u, 0.001),) * 3
    for (k, lab, x, land, tl, rz) in (('slip_metro', 'lab_rail', -0.62, t750, Wd(77, 'trains'), 0.06),
                                      ('slip_movia', 'lab_bus', 0.0, t1000, Wd(78, 'Movia'), -0.03),
                                      ('slip_west', 'lab_west', 0.62, t1100, tj, 0.05)):
        o = P3[k]; place(o, t, land, DO + Vector((x, 0.15, 0.004)), rz); o.scale = (0.88, 0.88, 1)
        c = P3[lab]; place(c, t, tl, DO + Vector((x, -0.38, 0.006)), 0.0); c.scale = (0.86, 0.86, 1)
    hits = [t750, t1000, t1100]
    if t < 251.2: desk_cam(t, 247.2, 251.2, (0.0, -1.05, 0.85), (0.0, -0.95, 0.8), (0.0, 0.1, 0.42), lens=40)
    elif t < 256.4: desk_cam(t, 251.2, 256.4, (-0.55, -1.45, 1.55), (-0.5, -1.3, 1.45), (-0.5, -0.05, 0), lens=36, hits=hits)
    else: desk_cam(t, 256.4, 262.75, (0.3, -1.5, 1.6), (0.05, -1.85, 1.3), (0.08, -0.12, 0), lens=34, hits=hits)   # the bus fines, then back to all three

def sh_np_remind(t):
    env('dark'); t14 = Wd(81, '14'); trem = Wd(82, 'reminders'); tfee = Wd(82, 'fee'); tag = Wd(83, 'Agency'); tfee2 = Wd(83, 'fee')
    cal = P3['cal']; place(cal, t, 263.0, DO + Vector((-0.5, 0.1, 0.004)), 0.0)
    for i, x in enumerate(P3['x']):
        at = t14 + 0.2 + i * 0.085
        if t >= at:
            cx = -0.5 + (-0.35 + (60 + (i % 7) * 96) / 700 * 0.7); cy = 0.1 + (0.34 - (230 + (i // 7) * 150) / 680 * 0.68)
            x.location = DO + Vector((cx, cy, 0.012)); s = 1.5 - 0.5 * eo(rm(t, at, at + 0.1)); x.scale = (s, s, 1)
    place(P3['env_rem'], t, trem, DO + Vector((0.45, 0.28, 0.006)), -0.08); place(P3['env_rem2'], t, tfee, DO + Vector((0.5, -0.12, 0.01)), 0.06)
    place(P3['env_debt'], t, tag, DO + Vector((0.1, -0.35, 0.016)), -0.03)
    if t < 267.26: desk_cam(t, 262.75, 267.26, (-0.5, -1.0, 1.15), (-0.5, -0.85, 1.05), (-0.5, 0.1, 0), lens=40, hits=[263.0])
    elif t < 270.48: desk_cam(t, 267.26, 270.48, (0.2, -1.3, 1.5), (0.25, -1.15, 1.4), (0.2, 0.1, 0), lens=36, hits=[trem, tfee])
    else: desk_cam(t, 270.48, 276.64, (0.1, -1.2, 1.2), (0.1, -1.6, 1.7), (0.1, -0.2, 0), lens=36, hits=[tag, tfee2])

def sh_np_home(t):
    env('dark'); tk = Wd(85, 'know'); tg = Wd(86, 'guess')
    h = P3['home']; h.location = DO + Vector((0, 0.1, 0)); h.rotation_euler = (0, 0, 0.35 + 0.05 * (t - 276.64))
    q = P3['q']; u = eb(rm(t, tk - 0.35, tk + 0.1)); q.location = DO + Vector((0.0, 0.1, 1.0 + 0.04 * math.sin(t * 2.5))); q.rotation_euler = (math.pi / 2, 0, 0); q.scale = (max(u, 0.001) * 0.45,) * 3
    shoot(arc(t, 276.64, 281.46, DO + Vector((1.0, -2.7, 1.75)), DO + Vector((0.55, -2.45, 1.65))), DO + Vector((0, 0.1, 0.55)), 34, 4.0, DO + Vector((0, 0.1, 0.4)), t, 0.3)

def sh_sp_list(t):
    tf = Wd(87, 'fine'); tw = Wd(88, 'write'); tcpl = Wd(89, 'complain'); th = Wd(90, 'hold')
    tr = Wd(92, 'receipt'); tsc = Wd(92, 'screenshots'); tph = Wd(92, 'photo'); tlog = Wd(94, 'logs')
    if t < 306.6:
        env('dark')
        place(P3['slip_metro'], t, min(tf, 281.8), DO + Vector((-0.75, 0.1, 0.004)), 0.08); place(P3['note'], t, tw, DO + Vector((-0.05, 0.05, 0.006)), -0.06)
        place(P3['letter'], t, Wd(89, 'Two') + 0.35, DO + Vector((0.7, 0.1, 0.008)), 0.03); stamp_on(P3['hold'], t, th, DO + Vector((0.82, -0.18, 0.014)), 0.2)
        for o, land, p, rz in ((P2['c_receipt'], tr, (0.35, -0.55, 0.012), 0.12), (P2['c_shot'], tsc, (0.8, -0.6, 0.016), -0.08), (P3['card_err'], tph, (1.25, -0.5, 0.02), 0.1)):
            place(o, t, land, DO + Vector(p), rz); o.scale = (0.62, 0.62, 1)
        if t < 288.86: desk_cam(t, 281.46, 288.86, (0.27, -2.5, 2.55), (0.29, -2.3, 2.4), (0.42, -0.1, 0), lens=36, hits=[min(tf, 281.8), tw])   # papers left, list right
        elif t < 297.42: desk_cam(t, 288.86, 297.42, (0.85, -1.95, 1.85), (1.0, -1.75, 1.7), (1.2, -0.12, 0), lens=36, hits=[Wd(89, 'Two') + 0.35, th])
        elif t < 303.92: desk_cam(t, 297.42, 303.92, (1.0, -2.6, 2.4), (1.05, -2.4, 2.25), (1.35, -0.3, 0), lens=34, hits=[tr, tsc, tph])
        else: desk_cam(t, 303.92, 306.6, (1.05, -2.4, 2.25), (1.1, -2.25, 2.15), (1.4, -0.25, 0), lens=34)
    else:              # the companies have the logs: the machine remembers every print
        station_env(); lf.pose_machine(t, [1] * 5, taken=[1], light_k=0.4)
        n = 5 if t > tlog + 0.6 else sum(1 for i in range(5) if t >= 306.7 + i * 0.25); lf.set_image(lf.MC['scr_mat'], SETS['t2']['log%d' % n])
        sc = mw(hum_en.remap('scr', (0, 0.31, 1.36))); k = eio(rm(t, 306.6, 310.49)); shoot(mw(hum_en.remap('scr', (0.15 - 0.05 * k, 2.2 - 0.2 * k, 1.45))), mw(hum_en.remap('scr', (-0.22, 0.31, 1.33))), 40, 2.8 / hum_en.mk('scr'), sc, t, 0.25)   # log on the left, the list overlay on the right

def sh_wk_kinds(t):
    tp = Wd(97, 'prove'); tfail = Wd(98, 'failed')
    if t < 316.65:
        env('dark')
        P2['phA'].location = DO + Vector((-0.3, 0.05, 0.004)) if t > 310.9 else Vector((0, 0, -100)); P2['phA'].rotation_euler = (0, 0, 0.1); show(P2['phA_s'], 'ph_ticket')
        place(P2['c_receipt'], t, Wd(97, 'valid'), DO + Vector((0.3, 0.05, 0.006)), -0.08); P2['c_receipt'].scale = (0.75, 0.75, 1)
        stamp_on(P3['ok2'], t, tp, DO + Vector((0.32, -0.05, 0.014)), 0.15)
        desk_cam(t, 310.49, 316.65, (0.0, -1.35, 1.3), (0.0, -1.15, 1.15), (0.0, 0.05, 0), lens=36, hits=[tp])
    else:              # equipment that failed: the reader says error
        env('inside'); I = SETS['bin']; key = 'fejl' if t > tfail - 0.15 else 'idle'
        if not hum_en.reader_show(I, 'A', key): show(I['sA'], 'reader.' + key)
        scr = BO + hum_en.remap('rd', (-0.775, -0.75, 1.695)); k = eio(rm(t, 316.65, 320.39))
        shoot(BO + hum_en.remap('rd', (-0.1 - 0.12 * k, -1.05 + 0.08 * k, 1.78)), scr, 50, 2.4 / hum_en.mk('rd'), scr, t, 0.25)

def sh_wk_card(t):
    tf = Wd(100, 'fine'); t750 = Wd(100, '750'); tcut = Wd(101, 'cut'); t125 = Wd(101, '125')
    if t < 326.21:     # two cards in one order, only one in the app
        station_env(); lf.pose_train(0, 0); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5; kit.pose_pawn(P, who, face=f)
        b, tl_ = idle(t, 2); kit.pose_pawn(PW[1], ls(-0.35, 2.35), face=f - 0.3, bob=max(0, b), tilt=tl_)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'cards1'); shoot(eye, tg, OTS_LENS, 2.4, ph, t, 0.2)
    elif t < 328.5:    # on the way to get help, they are checked
        station_env(); lf.pose_train(0, 0)
        for i, P in enumerate(PW[:2]):
            walker(P, t, 326.2 + i * 0.15, [tuple(ls(-4.0 + i * 0.3, 2.3 + i * 0.85)), tuple(ls(0.2 + i * 0.3, 2.3 + i * 0.85))], speed=1.25, face1=0.0)     # 0.9 m apart (0.72 overlapped)
        stand(F['insp'], ls(1.3, 2.6), math.pi, t, 3)
        shoot(arc(t, 326.21, 328.5, ls(-1.0, 0.2, 1.4), ls(-0.4, 0.25, 1.4)), ls(0.2, 2.6, 1.0), 28, 4.0, ls(0.3, 2.6, 1.0), t, 0.4)
    else:              # 750, cut to 125 by the board
        env('dark'); o = P3['cut']; place(o, t, t750, DO + Vector((0, 0, 0.004)), 0.05); show(o, 'slip_cut' if t >= t125 - 0.05 else 'slip_metro')
        desk_cam(t, 328.5, 332.93, (0.05, -1.2, 1.5), (0.05, -1.0, 1.3), (0, 0, 0), hits=[t750, t125])

def sh_wk_never(t):
    env('dark'); words = [Wd(102, 'bad'), Wd(102, 'hurry'), Wd(102, 'knowing')]
    for i, k in enumerate(('why_signal', 'why_hurry', 'why_rules')):
        x = -0.55 + i * 0.55; place(P3[k], t, 333.25 + i * 0.18, DO + Vector((x, 0.0, 0.004)), 0.05 * (i - 1))
        stamp_on(P3['no'][i], t, words[i] + 0.3, DO + Vector((x, -0.05, 0.012)), 0.2 - 0.12 * i)
    desk_cam(t, 332.93, 340.14, (0.0, -1.5, 1.6), (0.0, -1.3, 1.4), (0.0, 0.0, 0), lens=34, hits=[333.25] + [w + 0.3 for w in words])

def sh_od_first(t):
    env('dark'); t39 = Wd(104, '39'); tch = Wd(107, 'chances')
    if t < 342.8:      # the first complaint is the one that counts
        place(P3['letter'], t, 340.45, DO + Vector((0, 0, 0.004)), 0.04); stamp_on(P3['first'], t, Wd(103, 'counts'), DO + Vector((0.1, -0.2, 0.012)), 0.15)
        desk_cam(t, 340.14, 342.8, (0.05, -1.2, 1.45), (0.05, -1.05, 1.3), (0, 0, 0), hits=[340.45, Wd(103, 'counts')])
        return
    # the numbers come as one meter at a time in the overlay (never side by side: they measure different things);
    # underneath, a calm desk of complaint letters, some answered with a stamp
    L = [P3['letter'], P3['letter2'], P2['c_receipt'], P3['note']]
    spots = [(-0.55, 0.15, 0.08), (0.1, 0.05, -0.06), (0.62, 0.2, 0.12), (-0.1, -0.5, -0.1)]
    for i, o in enumerate(L):
        x, y, rz = spots[i]; o.location = DO + Vector((x, y, 0.004 + 0.003 * i)); o.rotation_euler = (0, 0, rz)
    stamp_on(P3['ok2'], t, t39 - 0.2, DO + Vector((0.12, -0.05, 0.02)), 0.15)
    q = P3['q']; u = eb(rm(t, tch - 0.6, tch)); q.location = DO + Vector((0, 0.1, 0.55 + 0.03 * math.sin(t * 2))); q.rotation_euler = (math.pi / 2 - 0.3, 0, 0); q.scale = (max(u, 0.001) * 0.6,) * 3
    k = eio(rm(t, 342.8, 362.18))
    shoot(DO + Vector((0.9 - 1.6 * k, -1.9 + 0.2 * k, 1.1 + 0.3 * k)), DO + Vector((0.1 - 0.2 * k, 0.0, 0.1)), 34, 2.8, DO + Vector((0, 0, 0)), t, 0.3)

def sh_od_board(t):
    env('dark'); tco = Wd(108, 'company'); tbd = Wd(108, 'board'); t160 = Wd(109, '160'); tbk = Wd(109, 'back')
    place(P3['lab_company'], t, 362.5, DO + Vector((-0.7, -0.5, 0.004)), 0.0); place(P3['lab_board'], t, tbd - 0.4, DO + Vector((0.7, -0.5, 0.004)), 0.0)
    L = P3['letter']; L.scale = (0.7, 0.7, 1)
    if t < tbd - 0.5: place(L, t, tco, DO + Vector((-0.7, 0.05, 0.006)), 0.05)
    else:
        u = eio(rm(t, tbd - 0.5, tbd)); L.location = DO + Vector((-0.7 + 1.4 * u, 0.05, 0.006 + 0.35 * math.sin(u * math.pi))); L.rotation_euler = (0, 0, 0.05 - 0.1 * u)
    for i, c in enumerate(P3['coins']):
        land = t160 + i * 0.1
        if t < land - 0.3: continue
        home = DO + Vector((0.45, -0.95, 0.011 + i * 0.022)); back = DO + Vector((-0.25, -1.25, 0.011 + i * 0.022))
        p, rot, _ = drop(t, land - 0.3, home + Vector((0, 0, 0.9)), home, rot_land=(0, 0, 0), dur=0.3)
        g = eio(rm(t, tbk - 0.1 + i * 0.06, tbk + 0.5 + i * 0.06)); c.location = p.lerp(back, g) + Vector((0, 0, 0.12 * math.sin(g * math.pi))); c.rotation_euler = (0, 0, 0)
    if t < 366.9: desk_cam(t, 362.18, 366.9, (0.0, -1.7, 1.5), (0.0, -1.55, 1.4), (0.0, -0.2, 0), lens=34, hits=[tco, tbd])
    else: desk_cam(t, 366.9, 372.12, (0.15, -2.55, 1.95), (0.0, -2.4, 1.85), (0.05, -0.6, 0), lens=34, hits=[t160])

def sh_od_field(t):
    env('dark'); G = SETS['field']; Fd = G['all']; t5 = Wd(110, '6'); t216 = Wd(110, '253')
    lit = light_wave(Fd, t5 - 0.2, 0.4, keys=SETS['k6'], seed=5) if t >= t5 - 0.3 else {}
    pose_field(Fd, t, lit); G['flash'].data.energy = 9000 * pulse(t, [t5, t216])
    k = eio(rm(t, 372.12, 378.3))
    shoot(CO + Vector((-7 + 3 * k, -7 + 1.5 * k, 5.0 - 1.2 * k)), CO + Vector((0.5, 6, 0.4)), 30, 5.0, CO + Vector((0, 6, 0)), t, 0.4, jolt=slam(t, [t5, t216], 0.04))

def sh_su_plat(t):
    station_env(); tc = Wd(111, 'check'); tw = Wd(111, 'worked')
    k = eo(rm(t, 378.3, 381.6)); lf.pose_train(-48 * (1 - k), rm(t, 382.0, 382.6))
    P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5; kit.pose_pawn(P, who, face=f)
    scr = 'checkin' if t < tc + 0.25 else ('wait' if t < tw - 0.15 else 'ok')
    eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, scr, press=rm(t, tc - 0.05, tc + 0.4)); ots(eye, tg, ph, t, 378.6, tc, amt=0.85)

def sh_su_end(t):
    station_env(); go = 395.0; u = rm(t, go, go + 7.0); lf.pose_train(26 * u * u, 1.0 - rm(t, go - 1.4, go - 0.6))
    starts = [(-1.2, 1.9), (-2.0, 2.7), (-0.4, 2.6), (-2.6, 3.3), (-1.5, 3.6)]
    for i, P in enumerate(PW):
        t0, spot = END_BOARD[i]; w = lf.walk(t, t0, board_metro(starts[i], 0.0, spot, aisle=True), speed=1.2, face1=math.pi / 2)
        if w['k'] >= 1: w['loc'] = w['loc'] + Vector((26 * u * u, 0, 0))     # on board: they leave with the train (they used to stay standing on the track)
        lf.pose_walker(P, w)
    k = eio(rm(t, 384.81, 403.0))
    shoot(ls(5.2 - 0.4 * k, 2.7 + 0.9 * k, 1.6 + 1.6 * k), ls(-0.8 + 1.6 * k, 0.4, 1.0), 26, 5.0, ls(0, 0.8, 1.0), t, 0.4)

SHOT_FN3 = {'in_car': sh_in_car, 'in_off': sh_in_off, 'in_id': sh_in_id, 'in_slip': sh_in_slip, 'co_board': sh_co_board, 'np_remind': sh_np_remind,
            'np_home': sh_np_home, 'sp_list': sh_sp_list, 'wk_kinds': sh_wk_kinds, 'wk_card': sh_wk_card, 'wk_never': sh_wk_never,
            'od_first': sh_od_first, 'od_board': sh_od_board, 'od_field': sh_od_field, 'su_plat': sh_su_plat, 'su_end': sh_su_end}


RENDERS = {s['id']: (s['id'], 'main') for s in TLJ['shots']}
SHOT_FN = {'c_five': sh_c_five, 'c_why': sh_c_why, 'i_board': sh_i_board, 'i_slips': sh_i_slips, 'i_rules': sh_i_rules, 'r1_stop': sh_r1_stop, 'r1_open': sh_r1_open, 'r1_buy': sh_r1_buy, 'r1_checkin': sh_r1_checkin}

def pose(scene, *a):
    try:
        _pose(scene)
    except Exception:
        import traceback; kit.LOG.setdefault('pose_err', {})[str(scene.frame_current)] = traceback.format_exc()[-1500:]

def _pose(scene):
    t = scene.frame_current / kit.FPS + scene.frame_subframe / kit.FPS
    sid = kit.shot_at(lkit.TL['shot_list'], t)[0]
    park(); show_phone_parts(F['you'], True); show_phone_parts(F['tour'], True); lf.PH['arm'].data.materials[0] = M['skinhand']
    fn = SHOT_FN.get(sid) or SHOT_FN2.get(sid) or SHOT_FN3.get(sid)
    if fn: fn(t)
    else: shoot(Vector((0, -10, 2)), Vector((0, 0, 1)), 30, 4, Vector((0, 0, 1)), t)
    _aim_from_plan(t)
    for k in ('you', 'tour'):         # a phone screen lights her face a little, it is not a lamp
        if 'plight' in F[k]: F[k]['plight'].data.energy *= 0.3

# ...... phone screens as display glass (PC brief checklist 10 Dec; the Danish thread's 14a5438, from Reel 19 v5: "the phone
# screen became too bright, so you can't see much else on it"). In Cycles an image used as base colour AND emission blows out
# to white and blooms: every phone screen becomes black glass with the image only as light, at EN_SCRK. That covers the
# figures' phones and the desk phones (lkit ph_* / phone.* images) and the close-up phone in her hand (lf.PH).
SCRK = float(os.environ.get('EN_SCRK', '0.42'))
def _glass(m, k):
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    for l in list(nt.links):
        if l.to_node == bs and l.to_socket.name == 'Base Color': nt.links.remove(l)
    bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Emission Strength'].default_value = k
    try: bs.inputs['Coat Weight'].default_value = 0.35
    except Exception: pass
    m['afk_pro'] = 1
_tex_mat0 = lkit.tex_mat
def _screen_mat(key, strength=1.0, rough=0.35):
    if not key.startswith(('ph_', 'phone')): return _tex_mat0(key, strength, rough)
    name = 'tx_%s_scr%.2f' % (key, SCRK)
    if name in lkit.IMG: return lkit.IMG[name]
    m = _tex_mat0(key, strength, rough).copy(); m.name = name; _glass(m, SCRK); lkit.IMG[name] = m
    return m
lkit.tex_mat = _screen_mat
def build_en(ids, mblur):
    r = build(ids, mblur)
    _glass(lf.PH['mat'], SCRK)
    return r

run_long(build_en, pose, RENDERS, HERE)
