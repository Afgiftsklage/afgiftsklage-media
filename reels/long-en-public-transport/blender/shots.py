# reels/long-en-public-transport/blender/shots.py: the English long video in Blender (cut 4), 1920x1080.
# Clock = the edited voice (remotion/src/timeline.json). Sets come from pipeline3d/longform/lkit.py (street, desk,
# stage, bus interior, Reel 7 metro) and lf.py (Reel 16 station with the ticket machine and a walk-in metro train).
#   python shots.py -- still 50 16 c_five@2 c_five@5 ...     test stills -> frames/<id>@<t>.jpg
#   python shots.py -- anim 100 32 c_five c_why ...          -> out/<id>.mp4 (one file per shot)
# Remotion lays captions, numbers and sound over these plates.
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
sys.path[:0] = [os.path.join(ROOT, 'pipeline3d/longform'), os.path.join(ROOT, 'pipeline3d/blender')]
import kit
TLJ = json.load(open(os.path.join(HERE, '../remotion/src/timeline.json')))
kit.configure(TLJ['duration'], HERE)
import lkit
from lkit import *
import lf, bpy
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
    S_['checkin'] = phone('ph_checkin', 'Check in', lambda d, F: (d.text((44, 300), 'Bus 5C', font=F(50, 800), fill=(232, 244, 246, 255)), d.text((44, 370), 'from: this stop', font=F(36, 600), fill=(150, 170, 178, 255)), btn(d, F, 560, 'CHECK IN')))
    def wait(d, F):
        d.text((240, 330), 'Checking in', font=F(50, 800), fill=(232, 244, 246, 255), anchor='mm')
        for i in range(12):
            a = i / 12 * 2 * math.pi; r = 90; cx, cy = 240, 560; c = int(60 + 190 * i / 11)
            d.ellipse((cx + r * math.cos(a) - 14, cy + r * math.sin(a) - 14, cx + r * math.cos(a) + 14, cy + r * math.sin(a) + 14), fill=(c, c, 255, 255))
        d.text((240, 760), 'Wait for the confirmation', font=F(32, 600), fill=(150, 170, 178, 255), anchor='mm')
    S_['wait'] = phone('ph_wait', 'Check in', wait)
    def ok(d, F):
        d.ellipse((140, 300, 340, 500), fill=(47, 174, 110, 255)); d.line((190, 400, 230, 445, 295, 355), fill=(255, 255, 255, 255), width=22, joint='curve')
        d.text((240, 580), 'Checked in', font=F(58, 900), fill=(232, 244, 246, 255), anchor='mm')
        d.text((240, 650), 'Have a good trip', font=F(36, 600), fill=(150, 170, 178, 255), anchor='mm')
    S_['ok'] = phone('ph_ok', 'Check in', ok, accent=(47, 174, 110))
    def ticket(d, F):
        d.rounded_rectangle((36, 260, 444, 760), 30, fill=(250, 247, 238, 255))
        d.text((64, 290), 'SINGLE TICKET', font=F(34, 850), fill=(31, 140, 128, 255)); d.text((64, 340), '1 adult', font=F(66, 900), fill=(17, 22, 27, 255))
        d.text((64, 430), '2 zones', font=F(40, 650), fill=(75, 85, 96, 255)); d.text((64, 480), 'valid until 18:51', font=F(40, 650), fill=(75, 85, 96, 255))
        for i in range(8):
            for j in range(8):
                if (i * 7 + j * 13 + i * j) % 3: d.rectangle((150 + i * 22, 560 + j * 22, 170 + i * 22, 580 + j * 22), fill=(17, 22, 27, 255))
    S_['ticket'] = phone('ph_ticket', 'My tickets', ticket, accent=(47, 174, 110))
    def app(d, F):
        for i, (a, b) in enumerate((('Single ticket', '1 adult, 2 zones'), ('24-hour ticket', 'all zones'), ('City Pass', 'zones 1-4'))):
            y = 270 + i * 190; hi = i == 0
            d.rounded_rectangle((36, y, 444, y + 160), 26, fill=(246, 196, 25, 255) if hi else (23, 63, 74, 255))
            col = (17, 22, 27, 255) if hi else (232, 244, 246, 255)
            d.text((64, y + 26), a, font=F(46, 850), fill=col); d.text((64, y + 92), b, font=F(32, 600), fill=col)
    S_['app'] = phone('ph_app', 'Buy ticket', app)
    import shutil; shutil.copy(os.path.join(TEX, 'ph_checkin.png'), os.path.join(TEX, 'phone.idleBus.png'))   # lkit.figure's default screen
    lkit.tex_mat('ph_checkin'); [lkit.tex_mat(k) for k in ('ph_wait', 'ph_ok', 'ph_ticket', 'ph_app')]
    # fine slips (the real slip says KONTROLAFGIFT; the English line under it)
    def slipimg(name, where, amount, head):
        def draw(img, d, F):
            d.rectangle((0, 0, 599, 839), fill=(250, 247, 238, 255)); d.rectangle((0, 0, 599, 120), fill=head + (255,))
            d.text((36, 22), 'KONTROLAFGIFT', font=F(50, 900), fill=(17, 22, 27, 255)); d.text((36, 80), 'Control fee', font=F(28, 650), fill=(17, 22, 27, 255))
            d.text((36, 170), where, font=F(46, 800), fill=(75, 85, 96, 255))
            for i, y in enumerate((260, 320, 380)): d.rectangle((36, y, 36 + (420, 300, 360)[i], y + 18), fill=(205, 205, 198, 255))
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
    stairs()
    SETS['gate'] = ghost_gate(ls(-1.0, 8.2))
    for i, c in enumerate(COLS): PW.append(build_pawn('p%d' % i, M[c], scarf=(i == 0)))
    F['you'] = figure('fyou', M['gYou'], scarf=True, phone=True)
    F['tour'] = figure('ftour', M['gBlue'], phone=True)
    for P in (F['you'], F['tour']): fix_phone(P)
    F['case'] = box('suitcase', (0.42, 0.26, 0.6), (0, 0, -60), M['gCoral'], bevel=0.05)
    cyl('case_h', 0.015, 0.4, (0, 0.0, 0.5), M['msteel'], F['case'])
    lf.build_hand_phone({'checkin': SCR['checkin'], 'wait': SCR['wait'], 'ok': SCR['ok'], 'ticket': SCR['ticket'], 'app': SCR['app']})
    SETS['bus'] = build_bus('Bus')
    SETS['desk'] = set_desk(); desk_props()
    insp = build_pawn('insp', M['uni']); dress_inspector(insp); F['insp'] = insp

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
    box('stair_light', (3.0, 0.1, 0.06), (-1.0, 12.8, 3.2), M['warmstrip'], r)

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
def desk_props():
    DK['metro'] = slip('sl_metro', 'slip_metro'); DK['bus'] = slip('sl_bus', 'slip_bus')
    DK['four'] = [slip('sl_four%d' % i, 'slip_metro') for i in range(4)]
    DK['rules'] = [slip('sl_rule%d' % i, 'rule%d' % (i + 1), w=0.4, h=0.56) for i in range(6)]
    DK['fine'] = slip('sl_fine', 'slip_bus')
    for o in [DK['metro'], DK['bus'], DK['fine']] + DK['four'] + DK['rules']: o.location = (0, 0, -60)

# ------------------------------------------------------------------ pose helpers
def park():
    far = Vector((0, 0, -100))
    for P in PW: kit.pose_pawn(P, far)
    for k in ('you', 'tour', 'insp'): kit.pose_pawn(F[k], far)
    F['case'].location = far
    for o in [DK['metro'], DK['bus'], DK['fine']] + DK['four'] + DK['rules']: o.location = far
    lf.pose_close_phone(far, 0, 0, 0)
    pose_bus(SETS['bus'], -200, 0)
    SETS['gate']['root'].location = far
    lf.pose_train(0, 0)
    lf.pose_machine(0, [0] * 5, light_k=0)

def mw(local):
    return lf.MC['root'].matrix_world @ Vector(local)

def stand(P, loc, face, t, seed=0.0):
    b, tl = idle(t, seed); kit.pose_pawn(P, loc, face=face, bob=max(0.0, b), tilt=tl)

def face_to(a, b): return math.atan2(b[1] - a[1], b[0] - a[0])

def walker(P, t, t0, pts, speed=1.35, face1=None, face0=None):
    w = lf.walk(t, t0, pts, speed=speed, face0=face0, face1=face1); lf.pose_walker(P, w); return w

def to_world(pts): return [tuple(LS + Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))) for p in pts]

def board_metro(frm, door_x, inside):
    return to_world(lf.metro_in(frm, door_x, inside))

QUEUE = [(-2.75, 4.2), (-1.9, 3.6), (-2.4, 3.05), (-1.5, 2.6), (-2.9, 2.5)]
STAG = [0, 0.5, 0.25, 0.85, 1.1]
def five_at_machine(t):
    for i, P in enumerate(PW):
        q = ls(*QUEUE[i]); f = face_to(q, MPOS) if i else math.pi / 2 + 0.25
        stand(P, q, f, t, i)

def tickets_printing(t, t_print, t_take=None):
    printed = [clamp((t - (t_print + i * 0.45)) / 0.9) for i in range(5)]
    taken = [clamp((t - t_take) / 0.55)] if t_take is not None else []
    printing = t_print - 0.2 < t < t_print + 2.6
    lf.pose_machine(t, printed, taken=taken, light_k=rm(t, t_print - 0.4, t_print) * (1 - 0.5 * rm(t, t_print + 3.0, t_print + 3.6)), printing=printing, take_to=(0.05, 0.9, 1.15))

def bus_arrive(t, t0, t1, door_t=None, leave_t=None):
    """bus brakes into the stop (front door at x = 2.85), doors open at door_t, leaves at leave_t"""
    k = eo(rm(t, t0, t1)); x = -48 * (1 - k)
    pitch = 0.012 * math.sin(rm(t, t1 - 0.25, t1 + 0.45) * math.pi)
    if leave_t is not None and t > leave_t:
        u = rm(t, leave_t, leave_t + 5.0); x = 30 * u * u
    door = 0.0
    if door_t is not None: door = eio(rm(t, door_t, door_t + 0.6)) * (1 - (eio(rm(t, leave_t - 1.0, leave_t - 0.4)) if leave_t else 0))
    pose_bus(SETS['bus'], x, x + 48, pitch=pitch, door=door)
    return x, door

CAM = {}
def shoot(loc, target, lens, fstop, focus, t, shake=0.6, jolt=None):
    aim(S['cam'], loc, target, lens, fstop, focus, t, shake=shake, jolt=jolt)

def arc(t, a, b, p0, p1):
    return Vector(p0).lerp(Vector(p1), eio(rm(t, a, b)))

# ------------------------------------------------------------------ shots
def station_env():
    env('metro'); bpy.context.scene.view_settings.exposure = 0.45

def sh_c_five(t):
    station_env(); lf.pose_train(0.0, 1.0)
    if t < 3.9:          # A: five at the machine, the screen prints
        five_at_machine(t); tickets_printing(t, 1.0)
        c = arc(t, 0, 3.9, ls(-4.75, 1.45, 1.5), ls(-4.35, 1.85, 1.42))
        shoot(c, ls(-3.1, 4.8, 1.18), 30, 2.4, ls(-3.0, 4.5, 1.1), t, 0.5)
    elif t < 5.25:       # B: the tray, she takes the first ticket, four stay behind
        five_at_machine(t); tickets_printing(t, 1.0, t_take=Wd(2, 'took') + 0.05)
        tr = mw((0, 0.45, 0.78)); k = eo(rm(t, 3.9, 5.25))
        shoot(tr + Vector((-0.5 + 0.08 * k, -0.68 + 0.1 * k, 0.4)), tr, 45, 2.0, tr, t, 0.3)
    elif t < 7.15:       # C: they get on, one after another, each with the step up
        tickets_printing(t, 1.0, t_take=4.1)
        starts = [(-1.2, 2.2), (-2.0, 2.9), (-0.5, 2.7), (-2.6, 3.4), (-1.6, 3.6)]
        for i, P in enumerate(PW):
            walker(P, t, 4.75 + STAG[i] * 0.75, board_metro(starts[i], 0.0, (0.7 - i * 0.6, -1.4 + (i % 2) * 0.55)), speed=1.4, face1=math.pi / 2)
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
    tr = mw((0, 0.45, 0.78))
    if t < 11.0:
        shoot(ls(2.6, 1.6, 0.7), ls(-3.6, 1.9, 1.15), 24, 5.0, ls(-3.4, 4.6, 0.9), t, 0.3)
    else:
        k = eo(rm(t, 11.0, 12.67))
        shoot(tr + Vector((-0.42 + 0.06 * k, -0.62 + 0.1 * k, 0.38 - 0.04 * k)), tr, 45, 2.0, tr, t, 0.25)

def sh_i_board(t):
    station_env(); lf.pose_train(0.0, 1.0)
    P = F['tour']; t0 = 12.35
    w = walker(P, t, t0, board_metro((8.6, 3.0), 4.6, (4.1, -1.5)), speed=1.25, face1=math.pi - 0.3)
    lift = eo(rm(t, 15.4, 16.0)); pose_arm(P, 0.0, lift); phone_state(P, 'ph_app', None if lift < 0.5 else 'wait', t)
    fw = Vector((math.cos(w['face']), math.sin(w['face']), 0)); rt = Vector((math.sin(w['face']), -math.cos(w['face']), 0))
    F['case'].location = w['loc'] + rt * 0.42 - fw * 0.15 + Vector((0, 0, 0.02 + w['bob'] * 0.3)); F['case'].rotation_euler = (0, 0, w['face'])
    for i, P2 in enumerate(PW[1:3]): stand(P2, ls(-5.5 - i * 1.2, 3.4 + i * 0.8), -0.4, t, i)
    if t < 15.0:
        c = arc(t, 12.67, 15.0, ls(10.5, 6.8, 1.7), ls(9.4, 5.6, 1.6))
        shoot(c, w['loc'] + Vector((-0.6, -0.5, 0.9)), 34, 3.5, w['loc'] + Vector((0, 0, 0.9)), t, 0.5)
    else:                # over her shoulder inside the train: only now she starts buying
        show_phone_parts(P, False); who = ls(4.1, -1.5); f = math.pi / 2 + 0.25
        kit.pose_pawn(P, who, face=f); F['case'].location = who + Vector((0.45, 0.2, 0.02))
        lf.PH['arm'].data.materials[0] = M['gBlue']
        eye, tg, ph = lf.pose_close_phone(who, f, rm(t, 15.0, 15.5), t, 'app', press=rm(t, 16.6, 17.05))
        shoot(eye, tg, 40, 2.4, ph, t, 0.2)

def sh_i_slips(t):
    env('dark')
    l1 = Wd(7, '750'); l2 = Wd(7, '1,000')
    for o, p, land, rz in ((DK['metro'], DO + Vector((-0.42, 0.0, 0.004)), l1, 0.1), (DK['bus'], DO + Vector((0.42, 0.04, 0.008)), l2, -0.08)):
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
        p = DO + Vector((-1.25 + i * 0.5, 0.0, 0.004)); land = t0 + i * 0.2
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
        shoot(DO + Vector((0.0, -1.95 + 0.25 * k, 1.45 - 0.15 * k)), DO + Vector((0.0, 0.08, 0)), 26, 4.0, DO, t, 0.3, jolt=jolt)
    else:
        k = eio(rm(t, 27.7, 31.0))
        shoot(DO + Vector((0.6 + 1.2 * k, -2.3 + 0.4 * k, 1.9 - 0.4 * k)), DO + Vector((0.6 + 1.5 * k, 0.1, 0.1)), 34, 3.5, DO + Vector((1.9 * k, 0.1, 0)), t, 0.3, jolt=jolt)

STOP_P = Vector((2.85, -4.25, 0.15))
def sh_r1_stop(t):
    env('day')
    bus_arrive(t, 33.3, 37.4, door_t=Wd(10, 'board') + 0.35)
    P = F['you']; f = math.pi / 2 - 0.15
    ready = Wd(10, 'ready')
    b, tl = idle(t); kit.pose_pawn(P, STOP_P, face=f, bob=max(0, b), tilt=tl)
    pose_arm(P, 0.0, 0.5); phone_state(P, 'ph_ticket', 'ok' if t > ready else None, t)
    if t < 36.3:
        c = arc(t, 33.49, 36.3, Vector((10.5, -9.5, 1.1)), Vector((9.6, -8.7, 1.2)))
        shoot(c, Vector((0.5, -3.2, 1.4)), 30, 4.0, STOP_P + Vector((0, 0, 1)), t, 0.5)
    else:                # her phone, over her shoulder: the ticket is there before the bus door opens
        show_phone_parts(P, False)
        eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, 'ticket')
        shoot(eye, tg, 40, 2.4, ph, t, 0.2)

def show_phone_parts(P, on):
    for k in ('ph', 'screen', 'arm', 'fore', 'hand'):
        o = P[k]; o.hide_render = not on
        for ch in o.children: ch.hide_render = not on


def stairs_path(end):
    return [tuple(ls(-1.0, 13.2, 2.45)), tuple(ls(-1.0, 9.0, 0.0)), tuple(ls(*end))]

def sh_r1_open(t):
    station_env()
    k = eo(rm(t, 38.3, 41.0)); lf.pose_train(-45 * (1 - k), rm(t, 41.0, 41.6))
    ends = [(-4.6, 1.5), (4.6, 1.6), (-9.0, 1.8), (2.6, 2.7)]
    t0s = [38.0, 38.9, 39.7, 40.6]
    for i, P in enumerate(PW[1:]):
        walker(P, t, t0s[i], stairs_path(ends[i]), speed=1.3, face1=-math.pi / 2)
    g = SETS['gate']
    if t < 41.3:
        c = arc(t, 38.24, 41.3, ls(-10.5, 8.0, 2.6), ls(-9.8, 7.6, 2.4))
        shoot(c, ls(-0.5, 7.0, 1.0), 24, 5.0, ls(-1.0, 7.0, 0.8), t, 0.5)
    elif t < 43.0:   # the gate that isn't there
        gt = Wd(12, 'gates'); g['root'].location = ls(-1.0, 7.4)
        a = (1 - rm(t, gt, gt + 0.5)) * rm(t, 41.3, 41.6)
        bs = g['mat'].node_tree.nodes.get('Principled BSDF'); bs.inputs['Alpha'].default_value = a; bs.inputs['Emission Strength'].default_value = 6 * a
        walker(PW[0], t, 41.2, [tuple(ls(-1.0, 9.0)), tuple(ls(-1.0, 5.5)), tuple(ls(-0.4, 2.0))], speed=1.25)
        shoot(ls(1.6, 4.6, 0.75), ls(-1.0, 7.6, 0.85), 30, 3.2, ls(-1.0, 7.4, 0.8), t, 0.35)
    elif t < 45.9:   # her phone: the ticket is there
        who = ls(0.4, 1.7); f = -math.pi / 2 + 0.35
        kit.pose_pawn(PW[0], who, face=f)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'ticket')
        shoot(eye, tg, 40, 2.4, ph, t, 0.2)
    else:            # and she gets on
        tg = Wd(13, 'get')
        w = walker(PW[0], t, tg - 1.35, board_metro((0.4, 1.7), 0.0, (0.5, -1.5)), speed=1.3, face1=math.pi / 2, face0=-math.pi / 2 + 0.35)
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
        sc = mw((0, 0.31, 1.36)); k = eio(rm(t, 47.86, 51.6))
        shoot(mw((0.35 - 0.2 * k, 1.35 - 0.25 * k, 1.42)), sc, 45, 2.6, sc, t, 0.25)
    elif t < 53.74:  # or the app
        who = ls(-1.6, 3.4); f = 2.36
        kit.pose_pawn(PW[0], who, face=f); lf.pose_machine(t, [0] * 5, light_k=0.3)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'app')
        shoot(eye, tg, 40, 2.2, ph, t, 0.2)
    else:            # either way, the same rules: she walks to the train, ticket on the phone, the machine glowing behind
        P = F['you']
        w = walker(P, t, 53.6, [tuple(ls(-2.35, 4.25)), tuple(ls(-1.9, 3.2)), tuple(ls(-1.4, 2.1))], speed=0.85)
        pose_arm(P, 0.0, 0.3); phone_state(P, 'ph_ticket', 'ok', t)
        lf.pose_machine(t, [0] * 5, light_k=0.7)
        c = arc(t, 53.74, 56.1, ls(-0.7, 0.2, 1.3), ls(-0.85, 0.45, 1.3))
        shoot(c, w['loc'] + Vector((-0.6, 1.2, 0.95)), 34, 3.2, w['loc'] + Vector((0, 0, 1.0)), t, 0.4)

def sh_r1_checkin(t):
    env('day')
    tc = Wd(16, 'check'); tf = Wd(16, 'finished'); tb = Wd(16, 'board', 0)
    bus_arrive(t, 57.0, 60.9, door_t=61.0)
    f = math.pi / 2 - 0.15
    if t < 61.6:     # check in, wait for it, then it says yes
        P = F['you']; kit.pose_pawn(P, STOP_P, face=f); show_phone_parts(P, False)
        scr = 'checkin' if t < tc + 0.25 else ('wait' if t < tf else 'ok')
        eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, scr, press=rm(t, tc - 0.05, tc + 0.4))
        shoot(eye, tg, 40, 2.4, ph, t, 0.2)
    else:            # only now she steps on, and the bus waits for her
        P = F['you']; pose_arm(P, 0.0, 0.2); phone_state(P, 'ph_ok', 'ok', t)
        stand_p = Vector((2.85, -3.92, 0.15)); inside = Vector((2.85, -2.45, 0.15))
        if t < tb - 0.2:
            w = lf.walk(t, 61.45, [tuple(STOP_P), tuple(stand_p)], speed=1.0, face0=f, face1=math.pi / 2); lf.pose_walker(P, w)
        else:
            loc, bob, sq, iu = board(t, tb - 0.2, stand_p, inside)
            kit.pose_pawn(P, loc, face=math.pi / 2, bob=bob, squash=sq)
        c = arc(t, 61.6, 63.89, Vector((6.6, -7.7, 1.4)), Vector((6.1, -7.2, 1.4)))
        shoot(c, Vector((2.85, -3.5, 1.15)), 32, 4.0, Vector((2.85, -3.7, 1.0)), t, 0.4)

RENDERS = {s['id']: (s['id'], 'main') for s in TLJ['shots']}
SHOT_FN = {'c_five': sh_c_five, 'c_why': sh_c_why, 'i_board': sh_i_board, 'i_slips': sh_i_slips, 'i_rules': sh_i_rules, 'r1_stop': sh_r1_stop, 'r1_open': sh_r1_open, 'r1_buy': sh_r1_buy, 'r1_checkin': sh_r1_checkin}

def pose(scene, *a):
    t = scene.frame_current / kit.FPS + scene.frame_subframe / kit.FPS
    sid = kit.shot_at(lkit.TL['shot_list'], t)[0]
    park(); show_phone_parts(F['you'], True); show_phone_parts(F['tour'], True); lf.PH['arm'].data.materials[0] = M['skinhand']
    fn = SHOT_FN.get(sid)
    if fn: fn(t)
    else: shoot(Vector((0, -10, 2)), Vector((0, 0, 1)), 30, 4, Vector((0, 0, 1)), t)

run_long(build, pose, RENDERS, HERE)
