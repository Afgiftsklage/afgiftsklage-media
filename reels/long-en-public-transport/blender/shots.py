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
import subs; subs.load()   # before lkit: motion blur also counts what fills the picture and people who walk (subs.py; DA_SUBS=0 = off)
import lkit
from lkit import *
import lf, bpy
# A screen changes with a whole frame, never inside the shutter: the pictures a frame is averaged from (seqmb) would mix two
# screens (31 Dec 2026: 0:58, 1:23 and more; kit fault KF-22). What a screen showed at the start of the frame, it keeps to the end of it.
_SCR = {}; _set_image0 = lf.set_image
def _set_image(m, img):
    sc = bpy.context.scene; f = sc.frame_current
    if sc.frame_subframe > 1e-4 and _SCR.get(m.name, (None,))[0] == f: img = _SCR[m.name][1]
    elif sc.frame_subframe <= 1e-4: _SCR[m.name] = (f, img)
    _set_image0(m, img)
lf.set_image = _set_image
import hum_en          # real people instead of pawns (Mads 10 Dec, option A); humans=0 keeps the pawns
import arms_en         # arms that do not go through legs and bodies (arms_en.json)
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

NEW_METRO = os.environ.get('EN_METRO', '1') == '1'
NEW_BUS = os.environ.get('EN_BUS', '1') == '1'                    # the shared kit's better bus, stop and street (23 Dec) instead of the box bus; EN_BUS=0: as before
if NEW_BUS:
    for k_ in ('glbbus', 'busx', 'seats', 'glbstop', 'streetx'): kit.K.setdefault(k_, 1)
BUS_FLOOR = 0.40 if NEW_BUS else 0.485
DEP_POS = (4.5, -4.09, 2.12) if NEW_BUS else (4.6, -4.09, 2.25)      # the 5C display hangs right under the stop flag
if NEW_BUS:
    import bus_en; lkit.ENV['day'] = dict(lkit.ENV['day'], **bus_en.DAY); _env0 = env
    def env(kind): _env0(kind); bus_en.day_sun(kind)
DOOR2 = 6.8 if NEW_METRO else 4.6                                 # the doors on either side of the one at x = 0
NEXT_DOOR = -5.6 if NEW_METRO else -4.6
AISLE = -1.45 if NEW_METRO else -0.95                             # the way down the carriage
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
    S_['checkin_m'] = phone('ph_checkin_m', 'My trip', lambda d, F: (d.text((44, 290), 'Metro', font=F(64, 900), fill=(232, 244, 246, 255)), d.text((44, 378), 'from this station', font=F(44, 700), fill=(190, 206, 212, 255)), btn(d, F, 560, 'CHECK IN')))      # the last scene is at a metro station: "Bus 5C from this stop" stood there until 26 Dec 2026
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
    def slipimg(name, where, amount, head, when='14.03.2026   08:18', insp='0417'):      # when: the date and time of the case the voice tells
        def draw(img, d, F):
            d.rectangle((0, 0, 599, 839), fill=(250, 247, 238, 255)); d.rectangle((0, 0, 599, 120), fill=head + (255,))
            d.text((36, 22), 'KONTROLAFGIFT', font=F(50, 900), fill=(17, 22, 27, 255)); d.text((36, 80), 'Control fee', font=F(28, 650), fill=(17, 22, 27, 255))
            d.text((36, 170), where, font=F(46, 800), fill=(75, 85, 96, 255))
            for i, ln in enumerate(('Date  ' + when, 'No valid ticket shown', 'Inspector ID ' + insp)):   # small print (Mads 21 Dec: real-looking)
                d.text((36, 252 + i * 54), ln, font=F(30, 600), fill=(88, 96, 104, 255))
            d.text((36, 480), 'AMOUNT', font=F(30, 800), fill=(75, 85, 96, 255)); d.text((36, 520), amount, font=F(150 if len(amount) <= 7 else 112, 900), fill=(17, 22, 27, 255))
            d.text((36, 740), 'Pay within 14 days', font=F(30, 650), fill=(75, 85, 96, 255))
        return lf.png(name, 600, 840, draw)
    # dates from the decisions: 26-0182/0183 (the two City Passes) 14 March 2026 08:18; 26-0169 (3 seconds) 10 March 2026, fined 14:15;
    # 25-0459 (the group of five) 25 Oct 2025, the decision gives no time for the fines
    slipimg('slip_metro', 'Metro', '750 kr.', (31, 181, 164)); slipimg('slip_bus', 'City bus', '1,000 kr.', (246, 196, 25), when='10.03.2026   14:15')
    slipimg('slip_five', 'Metro', '750 kr.', (31, 181, 164), when='25.10.2025')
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
    if NEW_METRO: import metro_en; metro_en.upgrade()          # the shared kit's better train and hall (23 Dec), same doors, floor and edge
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
    lf.build_hand_phone({'checkin': SCR['checkin'], 'checkin_m': SCR['checkin_m'], 'wait': SCR['wait'], 'ok': SCR['ok'], 'ticket': SCR['ticket'], 'app': SCR['app']})
    if hum_en.on():      # after the hand phone: their phone screens copy its display-glass material
        for i, spec in enumerate(hum_en.PASS): PW.append(hum_en.build('p%d' % i, spec, phone=(i == 0)))
        F['you'] = hum_en.build('fyou', hum_en.HER, phone=True)
        F['tour'] = hum_en.build('ftour', hum_en.TOUR, phone=True)
        F['case_a'] = hum_en.pull_rig(F['tour'], F['case'], 'l')     # she pulls her case with her left hand
    SETS['bus'] = build_bus('Bus')
    if not SETS['bus'].get('glb'): cut_bus_doors(SETS['bus'])
    SETS['desk'] = set_desk(); desk_props()
    if hum_en.on(): F['insp'] = hum_en.build('insp', ('insp_b', {}), inspector='bus')     # black jacket, ID card, body camera (bus + metro)
    else: insp = build_pawn('insp', M['uni']); dress_inspector(insp); F['insp'] = insp
    if NEW_BUS and not SETS['bus'].get('glb'): raise RuntimeError('the new bus needs look=1 on the command line (or EN_BUS=0 for the old box bus)')
    if NEW_BUS and hum_en.on(): bus_en.upgrade(SETS['bus'], PW[3])
    if hum_en.on():                  # soft warm light on the camera side of faces on the platform (face_fill)
        L = kit.light('st_face', 'AREA', (0, 0, -90), 0.0, (1.0, 0.88, 0.74), shape='DISK', size=2.2); L.rotation_mode = 'XYZ'; L.visible_camera = L.visible_glossy = False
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
    DK['four'] = [slip('sl_four%d' % i, 'slip_five') for i in range(4)]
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
        pts.insert(4, (inside[0], AISLE, 0.06))     # deep enough that the sideways step clears the door frame (and the new train's draught screens)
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
    if NEW_BUS and hum_en.on() and abs(x) < 60: import bus_en; bus_en.driver(x, t, look=-0.75 * door)      # looks over at the open door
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
    face_fill(0.0)
def face_fill(watt, pos=(0.0, 0.0, -90.0), aim=(0.0, 1.0, -90.0)):
    """a soft warm light over the camera's shoulder (station frame), off in every station shot that doesn't ask for it: seen
    from the train side, faces only got the hall's teal fill lamps and turned dark and greenish (r6_own, wk_card, r1_open)"""
    L = bpy.data.objects.get('st_face')
    if L is None: return
    L.data.energy = watt; L.location = ls(*pos); L.rotation_euler = (ls(*aim) - L.location).to_track_quat('-Z', 'Y').to_euler()

# ---- the opening's people (swarm A, 22 Dec 2026). The hook frame showed one of the five; the others stood frozen in
# the same hanging-arm pose with their heads straight ahead, and the first ticket floated out of the tray by itself.
# Now she stands at the machine and takes the first ticket with her hand on "took"; her four friends play Mixamo
# idles (each their own clip, phase and speed: never twins) and look at something real (the screen, her, the door),
# then ease into the plain stance just before they walk, so the walk starts without a pop. Shared QUEUE /
# five_at_machine stay as they are (r6_five and r1_buy use them).
A_HER = (-3.1, 4.42)                 # at the machine (QUEUE[0] was 1 m from the tray: too far to reach); the walk-order
A_HER_F = math.pi / 2 + 0.18         # simulation still gives >= 0.83 m between everyone (tools: 2D lf.walk sim)
A_IDLE = {1: ('mx_idle_shift', 3.4, 0.95), 2: ('mx_idle_breath', 1.2, 1.0), 3: ('mx_idle_shift', 9.1, 0.9), 4: ('mx_idle_breath', 6.3, 1.06)}

def a_head_to(P, loc, face, pt, k=1.0, max_yaw=1.0):
    """turn the head towards a world point (yaw within +-max_yaw of the body, pitch from the eye height) and aim the
    eyes at it; k fades the head turn (the eyes stay on the point)"""
    import human, face as hface
    if hum_en.acting(P): hum_en.AE.gaze(P, _cur_t(), [(0.0, pt)]); return       # limits and neck share are act's own
    eye = Vector(loc) + Vector((0, 0, hum_en.eye_z(P)))
    d = Vector(pt) - eye
    yaw = math.atan2(d.y, d.x) - face; yaw = (yaw + math.pi) % (2 * math.pi) - math.pi
    yaw = max(-max_yaw, min(max_yaw, yaw)); pitch = math.atan2(-d.z, max(0.05, d.xy.length))
    human.look(P, pitch * 0.8 * k, yaw * 0.85 * k)
    bpy.context.view_layer.update()
    hface.life(P, t=_cur_t(), look_at=Vector(pt))

def clip_in(P, t, name, side, k, amp, t0):
    """human.clip_arm, eased in arm to arm: called with a rising k, its wrist fix twisted the sleeve 35 degrees in the first and
    the last frame of the gesture (182.2 and 184.2 s). Here the gesture is solved whole and the arm mixed towards it."""
    import human
    if hum_en.AE is None: return human.clip_arm(P, t, name, side, k * amp, t0=t0)
    A = hum_en.AE.act; bpy.context.view_layer.update(); A0 = A.arm_state(P, side); was = P.get('act'); P['act'] = was or 1      # the steady arm solver, as in a_reach
    # set_arm hangs the shoulder on the chest as the capture left it (P['_M']); the chest has leaned 4 to 5 degrees since, and the whole
    # arm dropped 2 to 3 cm in the first and the last frame of the shrug (164.3, 182.2 and 184.2 s; 26 Dec 2026)
    ch = P['par']['clavicle_' + side]; P['_M'][ch] = A._bs(P) @ P['arm'].pose.bones[ch].matrix
    try: human.clip_arm(P, t, name, side, amp, t0=t0)
    finally: P['act'] = was
    if k < 0.999: A.set_arm(P, A0, A.arm_state(P, side), k)

def look_between(eye, face, first, *then, max_yaw=math.pi):
    """a look that goes from the point <first> to each (point, k) of <then>, by angle and past the front of the body. A point
    sliding straight from one target to the next can pass under the chin or behind the back, and then the head flies round in
    one frame (24 Dec 2026: 60 degrees at 4.73 s, 130 at 217.53 s)."""
    look = None; eye = Vector(eye)
    for q, k in ((first, 1.0),) + then:
        d = Vector(q) - eye; a = Vector((max(-max_yaw, min(max_yaw, (math.atan2(d.y, d.x) - face + math.pi) % (2 * math.pi) - math.pi)), math.atan2(d.z, max(0.05, d.xy.length)), d.length))
        look = a if look is None else look.lerp(a, k)
    y = face + look.x; return eye + Vector((math.cos(y) * math.cos(look.y), math.sin(y) * math.cos(look.y), math.sin(look.y))) * look.z

def _cur_t(): return bpy.context.scene.frame_current / kit.FPS

def a_idle(P, loc, face, t, name, t0, speed, k=1.0):
    """a standing person on a Mixamo idle loop (k 0..1 from the plain stance)"""
    import human
    k = max(0.0, min(1.0, k))       # 1 - eio(u) can come out at -2e-16: quat.slerp refuses it (check, frame 153)
    if hum_en.AE is not None: hum_en.AE.stand(P, loc, face, t, mood='bored' if 'shift' in name else 'watch')      # a captured wait
    else: human.clip(P, Vector(loc), face, t, name, k=k, t0=t0, speed=speed)
    hum_en._phone_off(P)

def a_reach(P, side, point, normal, along, k):
    """human.hand_on, but blended from the arm the pose gave (as clip_arm does), so k = 0 is exactly the hanging FK
    arm: no pop when the reach starts or ends (hand_on blends from a fixed IK hang)"""
    import human
    if k <= 0.002: return
    bpy.context.view_layer.update()
    pb = P['arm'].pose.bones; Mb = P['body'].matrix_world.inverted() @ P['arm'].matrix_world
    A0 = hum_en.AE.act.arm_state(P, side) if hum_en.AE is not None else None
    h0 = Mb @ pb['hand_' + side].matrix; el0 = (Mb @ pb['lowerarm_' + side].matrix).translation
    sh0 = (Mb @ pb['upperarm_' + side].matrix).translation
    arms_en.pin(P, side, k)
    p_ = human._to_body(P, point=point); n = human._to_body(P, vec=normal); a = human._to_body(P, vec=along)
    r1 = human._frame(a, -n); L = human._knuckle_len(P, side)
    w1 = p_ + n * 0.004 - r1 @ Vector((0.0, 0.70 * L, human.PALM_SKIN * L)); r1 = r1 @ human._palm_off(P, side)
    u = human._ss(k); ku = u
    if A0 is not None: u = 1.0      # the solver finds the arm at the tray only; the way there is mixed arm to arm (its elbow flipped 52 degrees in one frame on the way)
    w = h0.translation.lerp(w1, u); r = h0.to_quaternion().slerp(r1.to_quaternion(), u).to_matrix()
    mid = (sh0 + h0.translation) * 0.5
    pole0 = el0 + (el0 - mid).normalized() * 0.35 if (el0 - mid).length > 1e-4 else el0 + Vector((-0.3, 0, -0.2))
    sgn = 1 if side == 'l' else -1; sh = human._torso(P, P['rest']['upperarm_' + side])
    pole = pole0.lerp(Vector((-0.35, sgn * 0.6, sh.z - 0.45)), u)
    was = P.get('act'); P['act'] = was or 1        # the steady arm solver of the performances: the kit's search flipped the elbow 2-4 cm between frames
    try: human._arm_to(P, side, w, r, pole)
    finally: P['act'] = was
    if A0 is not None and ku < 1.0: hum_en.AE.act.set_arm(P, A0, hum_en.AE.act.arm_state(P, side), ku)

def a_take(t):
    """she reaches into the tray on 'took', picks up the first ticket and keeps it in her hand"""
    P = PW[0]; t_took = Wd(2, 'took'); tw = FIVE_GO + FIVE_BOARD[0][0] - 0.35
    loc = ls(*A_HER); f = A_HER_F
    reach = eio(rm(t, t_took - 0.55, t_took + 0.05)) * (1 - eio(rm(t, t_took + 0.3, t_took + 0.95)))     # down to the tray and up
    arm = max(reach, 0.4 * eio(rm(t, t_took + 0.3, t_took + 0.95)) * (1 - eio(rm(t, tw - 0.55, tw - 0.05))))   # holds it at her waist, then lets the arm hang
    idle = 1 - eio(rm(t, tw - 0.9, tw - 0.1))       # her weight shift eases out before the walk (the walk starts from the plain stance)
    import human
    human.pose(P, loc, f, t, 0.0, arms='still', bend=0.3 * reach, idle=idle)
    hum_en._hips(P); hum_en._phone_off(P)
    t0 = lf.ticket_rest(0)[0]
    tk_w = mw(t0); palm = mw(t0 + Vector((0.0, 0.085, 0.045)))      # palm over the tray's outer half: the fingertips reach the ticket, not the machine's face
    inward = (mw(Vector((0, 0, 0.7))) - mw(Vector((0, 1, 0.7)))).normalized()
    a_reach(P, 'l', palm, Vector((0, 0, 1)), inward, arm)
    scr = mw(hum_en.remap('scr', (0, 0.31, 1.36)))
    look_pt = look_between(Vector(loc) + Vector((0, 0, hum_en.eye_z(P))), f, scr, (tk_w, eio(rm(t, t_took - 0.8, t_took - 0.4))), (ls(-0.3, 0.6, 1.4), eio(rm(t, t_took + 0.5, t_took + 1.25))), max_yaw=1.0)
    a_head_to(P, loc, f, look_pt, k=1.0 if hum_en.AE is not None else 1 - eio(rm(t, tw - 0.3, tw - 0.02)))      # she looks to the door till she turns to go (a performed walk takes the look over: a_five_act)
    return t_took + 0.05          # the hand is on the ticket from here

def a_ticket_in_hand(P, t, t_on, side='l'):
    """the first ticket slides into her fingers (0.25 s from contact) and stays between thumb and fingers, also
    while she walks"""
    tk = lf.MC['tickets'][0]
    bpy.context.view_layer.update()
    M0 = tk.matrix_world.copy()
    A = P['arm'].matrix_world; pb = P['arm'].pose.bones
    th = A @ pb['thumb_03_' + side].head; ix = A @ pb['index_02_' + side].head; md = A @ pb['middle_02_' + side].head
    hd = A @ pb['hand_' + side].head
    c = th.lerp((ix + md) * 0.5, 0.55)
    y = ((ix + md) * 0.5 - hd).normalized(); z = (ix - hd).cross(md - hd if side == 'r' else hd - md)
    z = (z - y * z.dot(y)).normalized() if z.length > 1e-6 else Vector((0, 0, 1)); x = y.cross(z)
    from mathutils import Matrix
    M3 = Matrix((x, y, z)).transposed()
    l0, q0, s = M0.decompose(); u = clamp(eio(rm(t, t_on, t_on + 0.25)))
    tk.matrix_world = Matrix.LocRotScale(l0.lerp(c, u), q0.slerp(M3.to_quaternion(), u), s)

# 23 Dec 2026, performed walks: people need the real time to turn and walk to the door, so the friends set off one by one
# while she still takes her ticket (the first two step on at 'got on'); (leaves at, faces while waiting, mood)
A_ACT = {3: (2.6, -1.15, 'calm'), 2: (3.0, -0.55, 'bored'), 4: (3.7, 0.55, 'watch'), 1: (4.45, 0.9, 'calm'), 0: (5.35, None, 'calm')}
def a_five_act(t):
    AE = hum_en.AE; her = ls(*A_HER) + Vector((0, 0, 1.55)); scr = mw(hum_en.remap('scr', (0, 0.31, 1.36))); door = ls(0.2, -0.6, 1.5)
    oldf = ls(*QUEUE[2]) + Vector((0, 0, 1.5)); him = ls(*QUEUE[3]) + Vector((0, 0, 1.6))
    G = {1: [(0.0, scr), (1.9, her), (3.5, None), (4.9, door), (6.2, None)], 2: [(0.0, scr), (0.8, him), (2.4, door), (4.6, None)],
         3: [(0.0, oldf), (1.6, her), (2.2, door), (4.2, None)], 4: [(0.0, scr), (1.75, her), (3.5, door), (5.6, None)]}
    for i in range(1, 5):
        t0, f, mood = A_ACT[i]; w = lf.walk(t, t0, board_metro(QUEUE[i], 0.0, FIVE_BOARD[i][1], aisle=True), speed=1.35, face0=f, face1=math.pi / 2)
        w['kw'] = dict(mood=mood); lf.pose_walker(PW[i], w); AE.gaze(PW[i], t, G[i])
    P = PW[0]; t0 = A_ACT[0][0]; k = eio(rm(t, t0 - 0.1, t0 + 0.45)); S0 = None
    if k < 1: a_take(t); S0 = AE.snap(P)
    if k > 0:
        w = lf.walk(t, t0, board_metro(A_HER, 0.0, FIVE_BOARD[0][1], aisle=True), speed=1.35, face0=A_HER_F, face1=math.pi / 2); w['kw'] = dict(pre=0.3)
        lf.pose_walker(P, w); AE.gaze(P, t, [(0.0, door), (t0 + 2.0, None)])
        if S0 is not None: AE.mix(P, S0, k)

def a_five(t):
    if hum_en.AE is not None: return a_five_act(t)
    import human
    t_hold = a_take(t) if t < FIVE_GO + FIVE_BOARD[0][0] - 0.35 else None
    if t_hold is None:                  # she walks to the door with the ticket in her hand
        old = human.IDLE; human.IDLE = 0.0
        try: walker(PW[0], t, FIVE_GO + FIVE_BOARD[0][0], board_metro(A_HER, 0.0, FIVE_BOARD[0][1], aisle=True), speed=1.7, face0=A_HER_F, face1=math.pi / 2)
        finally: human.IDLE = old
    for i in range(1, 5):
        P = PW[i]; q = ls(*QUEUE[i]); f = face_to(q, MPOS) + (0.35 if i == 1 else 0.0); t0, spot = FIVE_BOARD[i]; tw = FIVE_GO + t0 - 0.35   # he stands open to the camera, turned to her
        if t > tw:
            old = human.IDLE; human.IDLE = 0.0       # the clip faded to the plain stance; the walk starts from it
            try: walker(P, t, FIVE_GO + t0, board_metro(QUEUE[i], 0.0, spot, aisle=True), speed=1.7, face0=f, face1=math.pi / 2)
            finally: human.IDLE = old
            continue
        if not hum_en.is_h(P): stand(P, q, f, t, i); continue
        name, ph, sp = A_IDLE[i]
        k = 1 - eio(rm(t, tw - 0.75, tw - 0.05))
        a_idle(P, q, f, t, name, -ph, sp, k=k)
        her = ls(*A_HER) + Vector((0, 0, 1.55)); scr = mw(hum_en.remap('scr', (0, 0.31, 1.36))); door = ls(0.0, 0.4, 1.5)
        oldf = ls(*QUEUE[2]) + Vector((0, 0, 1.5)); him = ls(*QUEUE[3]) + Vector((0, 0, 1.6))
        if i == 3:        # he chats to the older woman while the tickets print (one arm from Mixamo's talk, before its laugh)
            import human
            kt = eio(rm(t, 0.1, 0.6)) * (1 - eio(rm(t, 2.5, 3.1))) * k
            if kt > 0.002: human.clip_arm(P, t, 'mx_talk', 'r', k=min(1.0, 0.8 * kt), t0=0.3, upright=0.3)
        pt = {1: her, 2: scr.lerp(him, eio(rm(t, 0.7, 1.1)) * (1 - eio(rm(t, 2.2, 2.7)))),
              3: oldf.lerp(her, eio(rm(t, 2.6, 3.0))).lerp(door, eio(rm(t, tw - 1.0, tw - 0.5))),
              4: scr.lerp(her, eio(rm(t, 1.6, 2.3)))}[i]
        a_head_to(P, q, f, pt, k=k, max_yaw=0.9)

def sh_c_five(t):
    station_env(); lf.pose_train(0.0, 1.0)
    if t < 7.15 and hum_en.on():      # A-C, posed as one scene (the camera plan makes it one move, camplan_segs 0.0)
        a_five(t); tickets_printing(t, 1.0)
        if t >= Wd(2, 'took') + 0.05: a_ticket_in_hand(PW[0], t, Wd(2, 'took') + 0.05)
    if t < 3.9:          # A: five at the machine, the screen prints
        if not hum_en.on(): five_at_machine(t); tickets_printing(t, 1.0, t_take=Wd(2, 'took') + 0.05)
        c = arc(t, 0, 3.9, ls(-4.75, 1.45, 1.5), ls(-4.35, 1.85, 1.42))
        shoot(c, ls(-3.1, 4.8, 1.18), 30, 2.4, ls(-3.0, 4.5, 1.1), t, 0.5)
    elif t < 5.25:       # B: the tray, she takes the first ticket, four stay behind
        if not hum_en.on(): five_at_machine(t, walk=True); tickets_printing(t, 1.0, t_take=Wd(2, 'took') + 0.05)
        tr = mw(hum_en.remap('tray', (0, 0.45, 0.78))); k = eo(rm(t, 3.9, 5.25))
        shoot(tr + Vector((-0.5 + 0.08 * k, -0.68 + 0.1 * k, 0.4)) * hum_en.mk('tray'), tr, 45, 2.0 / hum_en.mk('tray'), tr, t, 0.3)
    elif t < 7.15:       # C: they get on, one after another, each with the step up
        if not hum_en.on(): tickets_printing(t, 1.0, t_take=Wd(2, 'took') + 0.05); five_at_machine(t, walk=True)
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
    station_env(); lf.pose_train(4.6 - DOOR2, 1.0)      # her door at x 4.6
    P = F['tour']; t0 = 12.35
    if 'case_a' in F: P['carry'] = 'l'
    w = walker(P, t, t0, board_metro((8.6, 3.0), 4.6, (4.1, -1.5)), speed=1.25, face1=math.pi - 0.3)
    lift = eo(rm(t, 15.4, 16.0)); pose_arm(P, 0.0, lift); phone_state(P, 'ph_app', None if lift < 0.5 else 'wait', t)
    fw = Vector((math.cos(w['face']), math.sin(w['face']), 0)); rt = Vector((math.sin(w['face']), -math.cos(w['face']), 0))
    if 'case_a' in F: hum_en.pull_case(F['case_a'], w, 'l')      # real people: she pulls it by the handle
    else: F['case'].location = w['loc'] + rt * 0.56 - fw * 0.15 + Vector((0, 0, 0.32 + w['bob'] * 0.3)); F['case'].rotation_euler = (0, 0, w['face'])   # beside her, standing on the floor (was half under it, 9 cm into her)
    if hum_en.on() and t < 15.0:      # swarm A: the two stood 15 m behind the camera, so her platform read empty.
        # Now a man waits mid-ground right (her depth, right third; 1.4 m or more from her path), turned 3/4 to the
        # camera, and turns his head to watch her and the case go by; a woman waits at the next door in the
        # background. Mixamo idles, own phases (no twins). (A first try at 7.55, 4.75 put his back big in the frame.)
        q1 = ls(6.4, 3.3); f1 = 0.1
        a_idle(PW[1], q1, f1, t, 'mx_idle_breath', -2.2, 0.97)
        a_head_to(PW[1], q1, f1, w['loc'] + Vector((0, 0, 1.25)), max_yaw=1.0)
        q2 = ls(2.35, 1.9); f2 = -math.pi / 2 + 0.5
        a_idle(PW[2], q2, f2, t, 'mx_idle_shift', -7.7, 1.04)
        a_head_to(PW[2], q2, f2, ls(0.0, -0.3, 1.5), max_yaw=0.8)
    else:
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
        eye, tg, ph = lf.pose_close_phone(who, f, max(0.02, rm(t, 15.0, 15.5)), t, 'app', press=rm(t, 16.4, 17.25))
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

def insp_key(P, base):
    """a soft lamp that only the inspector sees (light linking): in the dark desk set his face was nearly black (0:31-0:33)"""
    if 'insp_key' in bpy.data.objects: return
    c = bpy.data.collections.new('insp_key_sees')
    for o in [P['root']] + list(P['root'].children_recursive):
        if o.type == 'MESH': c.objects.link(o)
    at = DO + Vector((1.25, -0.95, 1.25)); d = base + Vector((0, 0, 0.5)) - at
    L = light('insp_key', 'AREA', at, 26, (1.0, 0.94, 0.87), size=0.5); L.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    L.light_linking.receiver_collection = c; print('INSP key light on %d parts' % len(c.objects))

def sh_i_rules(t):
    env('dark')
    t0 = Wd(8, '6')
    for i, o in enumerate(DK['rules']):
        p = DO + Vector((-1.25 + i * 0.5, 0.0, 0.004)); land = min(t0, 24.75) + i * 0.2
        loc, rot, u = drop(t, land - 0.3, p + Vector((0.6, -0.8, 1.1)), p, rot_air=(0.3, 0.2, 0.9), rot_land=(0, 0, 0.03 * ((i * 7) % 3 - 1)), dur=0.3)
        o.location = loc if t >= land - 0.3 else Vector((0, 0, -100)); o.rotation_euler = rot
    ti = Wd(9, 'inspection'); tf = Wd(9, 'fine')
    P = F['insp']; base = DO + Vector((1.9, 0.15, 0)); s = 0.42; insp_key(P, base)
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
    if hum_en.AE: f = hum_en.AE.stand(P, STOP_P, math.pi / 2 - 0.15, t, turns=[(35.4, math.pi / 2 + 0.75)], head=(36.8, 38.3))
    else: b, tl = idle(t); kit.pose_pawn(P, STOP_P, face=f, bob=max(0, b) * (1 - kf), tilt=tl * (1 - kf))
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

def stair_walker(P, t, t0, pts, speed=1.3, face1=None, lane=-1.0):
    w = lf.walk(t, t0, pts, speed=speed, face1=face1)
    if hum_en.is_h(P):          # real people: feet land on the steps (human.pose ground=), the root stays at platform level
        w['loc'].z = LS.z
        if hum_en.AE is not None:            # performed: one footprint on every tread, then on to where they go
            P['ground'] = hum_en.AE.STAIRS; e = [tuple(p[:2]) for p in pts[2:]]
            while len(e) > 1 and abs(e[0][0] - LS.x + 1.0) < 0.05: e = e[1:]         # points straight ahead of the stairs are no corners
            w['path'] = [tuple(ls(lane, 13.25)[:2]), tuple(ls(lane, 8.0 if lane != -1.0 else 4.5)[:2])] + e
        else: P['ground'] = STAIR_F
        lf.pose_walker(P, w); return w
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

R1_ACT_T0 = [29.9, 31.1, 31.9, 33.2]; R1_ACT_HER = 34.1
def sh_r1_open(t):
    station_env()
    if t < 43.0: face_fill(110, (0.83, 3.59, 3.0), (0.07, 7.4, 1.45))      # the walk from the stairs
    k = eo(rm(t, 38.3, 41.0)); lf.pose_train(-45 * (1 - k), rm(t, 41.0, 41.6))
    ends = [(-4.6, 1.5), (5.6, 2.6), (-9.0, 1.8), (-5.6, 4.6)]     # (2.6, 2.7) walked through the camera, (4.6, 1.6) brushed it, (-6, 3.6) the machine
    t0s = [33.2, 34.2, 35.2, 36.4]     # 0.95 m or more apart all the way (2D walk simulation; two walked through each other)     # already spread down the stairs when the scene starts, she comes last (nobody waits stacked at the top)
    lanes = [-1.0] * 4; t_her = 37.43
    if hum_en.AE: t0s, lanes, t_her = R1_ACT_T0, [-1.6, -0.4, -1.6, -1.6], R1_ACT_HER      # performed: they come down two abreast, she last and through the gate
    for i, P in enumerate(PW[1:]):
        stair_walker(P, t, t0s[i], stairs_path(ends[i]), speed=1.3, face1=-math.pi / 2, lane=lanes[i])
    g = SETS['gate']; gt = Wd(12, 'gates'); g['root'].location = ls(-1.0, 7.4)
    a = (1 - rm(t, gt, gt + 0.5)) * rm(t, 41.3, 41.6) if t < 43.0 else 0.0     # the gate that isn't there
    bs = g['mat'].node_tree.nodes.get('Principled BSDF'); bs.inputs['Alpha'].default_value = a; bs.inputs['Emission Strength'].default_value = 6 * a
    if a <= 0: g['root'].location = ls(0, -400)     # out of the way while unseen (a passenger walked through the invisible posts)
    op = eio(rm(t, 41.45, 41.75))      # the flaps slide open into the posts as she reaches them (she walked through them)
    for o in g['root'].children:
        if o.name.startswith('gate_flap'):
            sx = 1.0 - 0.9 * op; o.scale.x = sx; o.location.x = math.copysign(0.54 - 0.25 * sx, o.location.x)     # outer edge stays at 0.54
    if t < 43.0:     # one camera shot now (10 Dec camera rules): she comes down the stairs first and walks through the gate
        stair_walker(PW[0], t, t_her, stairs_path((-1.0, 7.4)) + [tuple(ls(-1.0, 4.5)), tuple(ls(-0.4, 2.0))], speed=1.3)
    if t < 41.3:
        c = arc(t, 38.24, 41.3, ls(-10.5, 8.0, 2.6), ls(-9.8, 7.6, 2.4))
        shoot(c, ls(-0.5, 7.0, 1.0), 24, 5.0, ls(-1.0, 7.0, 0.8), t, 0.5)
    elif t < 43.0:
        shoot(ls(1.6, 4.6, 0.75), ls(-1.0, 7.6, 0.85), 30, 3.2, ls(-1.0, 7.4, 0.8), t, 0.35)
    else:
        who = ls(-0.4, 1.7); f = -math.pi / 2 + 0.35      # left of the door: she walks off to the right, away from the camera at her left shoulder
        tw = Wd(13, 'get') - 1.35
        if t < tw and not hum_en.AE:
            kit.pose_pawn(PW[0], who, face=f); lf.pose_close_phone(who, f, 1.0, t, 'ticket')
        else:        # she walks on with the phone and lowers it as she reaches the door
            w = lf.walk(t, tw, board_metro((-0.4, 1.7), 0.0, (0.5, -1.5)), speed=1.3, face1=math.pi / 2, face0=f); w['kw'] = dict(head=True); lf.pose_walker(PW[0], w)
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

#   B-rules12 (22 Dec 2026): her finger on the machine's touch screen, and people waiting on the platform
def _scr_pt(u, v, d=0.0):
    """world point on the real machine's screen (u 0..1 left to right, v 0..1 top to bottom, as the picture), d m out
    of the glass, and the glass normal"""
    s = lf.MC['props']['screen']; Mw = s.matrix_world
    n = (Mw.to_3x3() @ Vector((1, 0, 0))).normalized()
    return Mw @ Vector((0, (u - 0.5) * 0.46, (0.5 - v) * 0.345)) + n * d, n

def _finger_to(P, tip_w, n_w, k, side='r'):
    """index finger out, the tip on tip_w (world), the finger running into the glass (normal n_w); k 0..1 blends from
    the hanging arm. Two passes: the second moves the wrist by the tip's measured miss (no finger through the glass)."""
    import human
    u = human._ss(k)
    if u <= 0.001: return
    arms_en.pin(P, side, u)
    sgn = 1 if side == 'l' else -1
    tip = human._to_body(P, point=tip_w); n = human._to_body(P, vec=n_w)
    inward = Vector((0, -sgn, 0))                       # towards her middle
    y = (-n + Vector((0, 0, 0.05)) + 0.15 * inward).normalized()        # the finger points into the glass, level: the forearm comes from below (pointing down bent the wrist past its range)
    z = (Vector((0, 0, -1)) + 0.8 * inward).normalized()               # palm down and turned in (3/4, not a paddle)
    r1 = human._frame(y, z) @ human._palm_off(P, side)
    w0, r0 = human._hang(P, side); r3 = human._mix_r(r0, r1, u)
    sh = human._torso(P, P['rest']['upperarm_' + side]); el = Vector((-0.3, sgn * 0.6, sh.z - 0.45))
    human.hand_shape(P, side, 'point', u)
    B = P['arm'].data.bones
    off = B['hand_' + side].matrix_local.inverted() @ B['index_03_' + side].tail_local
    w1 = tip - r3 @ off
    turn = lambda w: (r3 @ off.normalized(), w + r3 @ off, 40.0)      # the hand may roll about the finger, so the wrist stays easy
    was = P.get('act'); P['act'] = was or 1             # the steady arm solver, as in a_reach
    human._arm_to(P, side, w0.lerp(w1, u), r3, el, turn(w0.lerp(w1, u)))
    human.hand_shape(P, side, 'point', u)
    if u > 0.5:
        bpy.context.view_layer.update()
        got = human._to_body(P, point=P['arm'].matrix_world @ P['arm'].pose.bones['index_03_' + side].tail)
        w = w0.lerp(w1, u); miss = w + r3 @ off - got       # against where the tip should be by now (measured against the glass, the hand jumped 40 cm there)
        w = w + miss * human._ss(rm(u, 0.5, 0.9)); human._arm_to(P, side, w, r3, el, turn(w))
        human.hand_shape(P, side, 'point', u)
    P['act'] = was

def _idle(P, loc, face, t, clip='mx_idle_shift', t0=0.0, speed=1.0, pitch=0.0, yaw=0.0):
    """a waiting passenger: a Mixamo idle (weight shift or breathing), never two in the same phase"""
    if not hum_en.is_h(P): return stand(P, loc, face, t)
    import human
    if hum_en.AE: hum_en.AE.stand(P, loc, face, t, mood='bored' if 'shift' in clip else 'calm', acts=True)
    else: human.clip(P, Vector(loc), face, t, clip, k=1.0, t0=t0, speed=speed)
    human.look(P, pitch, yaw); hum_en._phone_off(P)

def _glance(P, t, target, a, b):
    """after pose_close_phone: she looks up from the phone at <target> (world) between a and b and back down. The eyes
    lead the head by 3 frames, a blink rides on the turn, the head takes 80 % of the turn and the eyes the rest."""
    if not hum_en.is_h(P) or P['ph'].hide_render: return
    import human, face
    def g(tt): return eio(rm(tt, a, a + 0.4)) * (1 - eio(rm(tt, b - 0.45, b)))
    ge = g(t + 0.1); gh = g(t)
    if ge <= 0 and gh <= 0: return
    hd = P['root'].location + Vector((0, 0, hum_en.eye_z(P))); d = Vector(target) - hd
    yaw = (math.atan2(d.y, d.x) - P['root'].rotation_euler.z + math.pi) % (2 * math.pi) - math.pi
    yaw = max(-1.0, min(1.0, yaw)) * 0.8; pitch = -math.atan2(d.z, d.xy.length) * 0.8
    human.look(P, math.radians(28) * (1 - gh) + pitch * gh, yaw * gh)
    bpy.context.view_layer.update()
    ph = P['ph'].matrix_world.translation.copy()
    face.life(P, t, look_at=ph.lerp(Vector(target), ge), reading=ge < 0.5, blinks=(a - 0.05,))

def sh_r1_buy(t):
    station_env(); lf.pose_train(0, 0)
    if t < 51.6:     # the machine: single ticket, then day pass
        lf.pose_machine(t, [0] * 5, light_k=0.0)
        tday = Wd(14, 'day') - 0.05; tsg = Wd(14, 'single')
        machine_screen('day' if t >= tday else 'single')
        tapping = hum_en.on() and hum_en.props_on()
        if tapping:      # she stands at the screen; her right hand comes into the frame, follows "single", taps "day"
            spot = ls(-3.12, 4.30); f = face_to(spot, ls(-3.4, 4.84))
            kit.pose_pawn(PW[0], spot, face=f)
            ka = eio(rm(t, 47.45, tsg - 0.05)) * (1 - 0.55 * eio(rm(t, 50.75, 51.25)))      # out of the picture and no further; in: already on its way at the cut: 0.3 s for the whole reach was a snap
            v = 0.31 + 0.255 * eio(rm(t, tsg + 0.4, tday - 0.16))
            d = 0.03 - 0.03 * eo(rm(t, tday - 0.08, tday)) + 0.016 * eio(rm(t, tday + 0.1, tday + 0.38))   # in fast, holds, eases half back
            d += 0.004 * math.sin(t * 2.3) * (1 - rm(t, tday - 0.3, tday - 0.08)) + 0.004   # tip pad on the glass, never in
            tip, n = _scr_pt(0.71 + 0.006 * math.sin(t * 1.7), v, d)
            _finger_to(PW[0], tip, n, ka)
            import human; human.look(PW[0], math.radians(12), 0.0)
        else: stand(PW[0], ls(*QUEUE[0]), math.pi / 2 + 0.25, t)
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
        # the platform is not empty: two people who came down the stairs wait for the train, far behind her and left
        # of her path (on the right they stood behind her shoulder: two silhouettes in one)
        _idle(PW[1], ls(-1.6, 7.6), -math.pi / 2 + 0.3, t, 'mx_idle_shift', t0=40.3)
        _idle(PW[4], ls(-0.45, 8.1), -math.pi / 2 + 0.4, t, 'mx_idle_breath', t0=47.9, speed=0.93, yaw=math.radians(-18))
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
    lf.pose_close_phone(loc, fc, 1 - rm(t, tb - 0.9, tb - 0.3), t, scr, press=rm(t, tc - 0.25, tc + 0.6))
    # while the app works she looks up at the bus braking in beside her, then back down in time for "checked in"
    _glance(P, t, Vector((3.5 - 14.0 * (1 - rm(t, 57.0, 60.9)) ** 2, -3.0, 1.7)), 59.45, 60.75)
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
    def buy(d, F):      # the same screen before the tap: still a button to press
        for i in range(4):
            h = 30 + i * 26; d.rectangle((150 + i * 50, 380 - h, 186 + i * 50, 380), fill=(246, 196, 25, 255) if i == 0 else (50, 62, 70, 255))
        d.text((240, 460), 'Slow connection', font=F(44, 800), fill=(232, 244, 246, 255), anchor='mm')
        d.rounded_rectangle((44, 780, 436, 900), 60, fill=(246, 196, 25, 255)); d.text((240, 840), 'Buy ticket', font=F(46, 900), fill=(17, 22, 27, 255), anchor='mm')
    T['buy'] = phone_png('ph_buy', 'Buy ticket', buy)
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
                if (i * 7 + j * 13 + i * j) % 3: d.rectangle((408 + i * 16, 40 + j * 16, 421 + i * 16, 53 + j * 16), fill=(17, 22, 27, 255))     # top right: the stamp ACCEPTED needs the empty paper below
    paper('card_print', 600, 840, printed)
    def copy_(d, F):
        d.rounded_rectangle((60, 120, 540, 420), 30, fill=(31, 181, 164, 255)); d.text((100, 160), 'CITY PASS', font=F(58, 900), fill=(4, 22, 27, 255)); d.text((100, 240), 'zones 1-4', font=F(40, 700), fill=(4, 22, 27, 255))
        d.text((300, 600), 'COPY', font=F(120, 900), fill=(190, 186, 176, 255), anchor='mm')
    paper('card_copy', 600, 840, copy_)
    def receipt(d, F):
        d.text((40, 40), 'RECEIPT', font=F(56, 900), fill=(17, 22, 27, 255))
        for i, ln in enumerate(('Ticket machine · Central St.', '04.01.2027   17:36', '', 'Single ticket', '1 adult · 2 zones', '', '', 'Paid by card')):      # bought 17:36, valid to 18:51 (the phone's ticket), fined 18:24
            d.text((40, 152 + i * 60), ln, font=F(34, 650), fill=(88, 96, 104, 255))
        d.text((40, 700), 'PAID', font=F(60, 900), fill=(47, 174, 110, 255))
    paper('card_receipt', 600, 840, receipt)
    def receipt_cp(d, F):       # 26-0182/0183: two City Passes, bought together from a machine at the airport on 11 March 2026
        d.text((40, 40), 'RECEIPT', font=F(56, 900), fill=(17, 22, 27, 255))
        for i, ln in enumerate(('Ticket machine · Airport', '11.03.2026', '', '2 x City Pass', '72 hours', '', '', 'Paid by card')):
            d.text((40, 152 + i * 60), ln, font=F(34, 650), fill=(88, 96, 104, 255))
        d.text((40, 700), 'PAID', font=F(60, 900), fill=(47, 174, 110, 255))
    paper('card_receipt_cp', 600, 840, receipt_cp)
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
    lf.PH['screens'].update({k: T2[k] for k in ('error', 'paying', 'slow', 'buy', 'planner', 'batt', 'off', 'crack')})
    # the 299 board decisions Aug 2025 - Dec 2026 on the dark stage (checked sheet 29 Dec: 90 app check-in too late, 6 won)
    import random as _rn; _st = _rn.getstate()
    SETS['field'] = set_stage({'all': (23, 13, 299, (0, 0, 0), 0.9)})
    _rn.setstate(_st)                                      # everything built after this draws the same random numbers as with the 253 pieces of 809ed54
    for _ in range(253 * 3): _rn.random()
    bd = mat('stage_bd', (0.004, 0.006, 0.012), 0.95)      # dark backdrop: the street must never show behind the field
    box('st_back', (220, 0.4, 70), (CO.x, CO.y + 42, 30), bd); box('st_l', (0.4, 140, 70), (CO.x - 48, CO.y, 30), bd); box('st_r', (0.4, 140, 70), (CO.x + 48, CO.y, 30), bd)
    import random as R; r = R.Random(63); keys = list(SETS['field']['all']['tok']); r.shuffle(keys)
    SETS['k90'] = keys[:90]
    # the 6 won cases: spread over the part of the field the od_field camera sees (front and middle rows)
    SETS['k6'] = [k for k in keys[90:] if 4 <= k[0] <= 17 and 1 <= k[1] <= 6][:6]
    SETS['bin'] = set_bus_inside()
    if hum_en.props_on(): hum_en.real_readers(SETS['bin'])
    # departure display on the stop pole
    P2['dep'] = img_plane('dep_disp', 0.62, 0.23, 'dep_next', None, DEP_POS, (math.pi / 2, 0, 0), strength=1.6); PARK.append(P2['dep'])
    box('dep_case', (0.7, 0.06, 0.3), (DEP_POS[0], -4.03, DEP_POS[2]), M['dark'])
    # desk props
    P2['phA'], P2['phA_s'] = desk_phone('dphA', 'ph_ticket'); P2['phB'], P2['phB_s'] = desk_phone('dphB', 'ph_checkin')
    P2['tkfly'] = lf.card('tkfly', 0.21 * 1.3, 0.117 * 1.3, (0, 0, -100), bpy.data.materials['ticketm']); PARK.append(P2['tkfly'])
    for k in ('stands', 'stands2', 'ok', 'no', 'no2'):
        P2['st_' + k] = alpha_plane('stamp_' + k, 0.42, 0.42, {'stands2': 'stamp_stands', 'no2': 'stamp_no'}.get(k, 'stamp_' + k), emit=0.25)
    for k in ('shot', 'print', 'copy', 'receipt'): P2['c_' + k] = slip('cd_' + k, 'card_' + k); PARK.append(P2['c_' + k])
    P2['c_receipt_cp'] = slip('cd_receipt_cp', 'card_receipt_cp'); PARK.append(P2['c_receipt_cp'])
    P2['child'] = slip('sl_child', 'slip_child'); PARK.append(P2['child'])
    P2['two'] = [slip('sl_two%d' % i, 'slip_metro') for i in range(2)]; PARK.extend(P2['two'])
    P2['stack'] = [slip('sl_stack%d' % i, 'slip_five') for i in range(4)]; PARK.extend(P2['stack'])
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

def on_paper(u, v, x, y, rz=0.0, s=1.0, z=0.012, W=600, H=840, k=1000.0):
    """the point over pixel u/v of a printed paper that lies at DO + (x, y), turned rz and scaled s (k pixels to the metre).
    A stamp's outer ring is 0.475 of its plane. Every stamp sits on empty paper (Jan 2027): it used to lie over the amount"""
    a = (u - W / 2) / k * s; b = (H / 2 - v) / k * s
    return DO + Vector((x + math.cos(rz) * a - math.sin(rz) * b, y + math.sin(rz) * a + math.cos(rz) * b, z))

def stamp_on(o, t, at, p, rz=-0.2, size=1.0, lift=0.02):
    """a stamp lands with a little overshoot"""
    if t < at - 0.12: o.location = Vector((0, 0, -100)); return
    u = rm(t, at - 0.12, at); s = 1.6 - 0.6 * eo(u) + 0.06 * math.sin(rm(t, at, at + 0.3) * math.pi)
    s *= size; o.location = Vector(p) + Vector((0, 0, lift)); o.scale = (s, s, 1); o.rotation_euler = (0, 0, rz)

def desk_cam(t, a, b, p0, p1, tg, lens=38, fstop=3.5, hits=()):
    k = eio(rm(t, a, b)); shoot(DO + Vector(p0).lerp(Vector(p1), k), DO + Vector(tg), lens, fstop, DO + Vector(tg), t, 0.3, jolt=slam(t, list(hits)))

# ------------------------------------------------------------------ batch 2 shots
def sh_st_field(t):
    env('dark'); G = SETS['field']; Fd = G['all']
    t63 = Wd(19, '90'); t216 = Wd(19, '299')
    lit = light_wave(Fd, t63, 1.5, keys=SETS['k90'], seed=3) if t >= t63 - 0.1 else {}
    pose_field(Fd, t, lit)
    G['flash'].data.energy = 9000 * pulse(t, [t216])
    if t < 70.0:
        k = eio(rm(t, 63.89, 70.0))
        shoot(CO + Vector((0, -16 + 3 * k, 9 - 1.5 * k)), CO + Vector((0, 6, 0.5)), 30, 6.0, CO + Vector((0, 5, 0)), t, 0.4)
    else:
        k = eio(rm(t, 70.0, 77.41))
        shoot(CO + Vector((-9 + 4 * k, -6 + 1 * k, 4.5 - 0.8 * k)), CO + Vector((1, 7, 0.6)), 32, 5.0, CO + Vector((0, 6, 0)), t, 0.4, jolt=slam(t, [t63, t216], 0.04))

def bus_inside_her(t, phone_screen=None, press=0.0):
    if NEW_BUS and hum_en.on():       # in the same bus. It stays at the stop in the second shot too: no window is in frame, and a camera riding along at 10 m/s reads as cuts to the camera plan
        import bus_en; return bus_en.her_place(bus_arrive(min(t, 80.0), 70.0, 75.0)[0])
    I = SETS['bin']; I['shake'].location = (0, 0, 0.008 * math.sin(t * 27) if t > 80.9 else 0)
    who = BO + Vector((0.2, -0.35, 0.45)); f = math.pi - 0.2
    return who, f

def _bus_rider(t):
    """one seated passenger on the far side, looking out of the window (the bus is not empty around her)"""
    if not hum_en.on(): return
    import human
    if NEW_BUS: import bus_en; bus_en.rider(PW[2], bus_arrive(min(t, 80.0), 70.0, 75.0)[0], t); return
    P = PW[2]; human.sit(P, BO + Vector((1.4, 0.82, 0.87)), 0.0, t, BO.z + 0.45, hands='lap')
    human.look(P, math.radians(6), math.radians(50) + 0.06 * math.sin(t * 0.4))

def sh_st_3sec(t):
    tl = Wd(21, 'left'); dep = 80.9; reg = dep + 3.0; t1000 = Wd(22, '1,000')
    if t < 79.6:          # she is already on the bus, phone in hand
        env('inside'); P = F['you']; who, f = bus_inside_her(t); _bus_rider(t)
        b, tl_ = idle(t); kit.pose_pawn(P, who, face=f, bob=max(0, b), tilt=tl_); pose_arm(P, 0.0, 0.5); phone_state(P, 'ph_checkin', None, t)
        c = arc(t, 77.41, 79.6, BO + Vector((-2.6, 0.7, 1.9)), BO + Vector((-2.3, 0.6, 1.85))) if not NEW_BUS else arc(t, 77.41, 79.6, Vector((0.75, -1.78, 1.98)), Vector((0.5, -1.8, 1.94)))      # from the aisle
        shoot(c, who + Vector((0, 0, 1.0)), 30, 3.0, who + Vector((0, 0, 1.0)), t, 0.4)
    elif t < 83.0:        # outside: the bus leaves the stop
        env('day'); bus_arrive(t, 70.0, 75.0, door_t=None, leave_t=dep)
        shoot(arc(t, 79.6, 83.0, Vector((9.5, -9.8, 1.3)), Vector((10.5, -9.4, 1.35))), Vector((3.0, -2.0, 1.3)), 28, 5.0, Vector((2, -2, 1)), t, 0.5)
    elif t < 84.9:        # inside again: only now the app says checked in (3 s after)
        env('inside'); P = F['you']; who, f = bus_inside_her(t); _bus_rider(t); kit.pose_pawn(P, who, face=f); show_phone_parts(P, False)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'wait' if t < reg else 'ok')
        ots(eye, tg, ph, t, 83.0, 84.0, blur=0.25)
    else:                 # the fine stood
        env('dark'); place(DK['bus'], t, Wd(22, 'fine'), DO + Vector((0.0, 0.0, 0.004)), 0.06)
        stamp_on(P2['st_stands'], t, t1000 + 1.0, on_paper(454, 392, 0.0, 0.0, 0.06), size=0.65, lift=0.002)
        desk_cam(t, 84.9, 87.37, (0.05, -1.25, 1.55), (0.05, -1.05, 1.4), (0.0, 0.0, 0), hits=[Wd(22, 'fine'), t1000])

STOP2 = Vector((2.3, -4.6, 0.15))
def st_wait_act(P, t, f):
    """performed: she stands her ground with the failed app while the bus comes, waits and goes (no step back)"""
    bus_arrive(t, 84.0, 88.0, door_t=88.3, leave_t=91.6)
    f = hum_en.AE.stand(P, STOP_P, f, t, acts=False); show_phone_parts(P, False)
    eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, 'error')
    _glance(P, t, Vector((2.85, -3.2, 1.75)), 88.55, 89.9)      # up at the door that just opened, then back to the error
    bx = 30 * rm(t, 91.6, 96.6) ** 2                             # her eyes follow the bus as it pulls away without her
    _glance(P, t, Vector((3.5 + bx, -3.0, 1.6)), 91.75, 93.3)
    _glance(P, t, Vector(DEP_POS), Wd(24, 'next') - 0.45, 97.0)      # and up at the departure sign: the next one
    if t < 89.2: ots(eye, tg, ph, t, 87.4, 88.6)
    elif t < 93.6: shoot(arc(t, 89.2, 93.6, Vector((8.8, -9.6, 1.25)), Vector((8.2, -9.2, 1.3))), Vector((1.5, -3.2, 1.3)), 30, 4.5, STOP2 + Vector((0, 0, 1)), t, 0.4)
    else:
        k = eio(rm(t, 93.6, 95.55))
        shoot(Vector((4.2 + 0.1 * k, -5.6 + 0.25 * k, 2.15)), Vector(DEP_POS), 50, 2.0, Vector(DEP_POS), t, 0.25)

def sh_st_wait(t):
    P2['dep'].location = DEP_POS
    env('day'); P = F['you']; f = math.pi / 2 - 0.15
    if hum_en.AE: return st_wait_act(P, t, f)
    if t < 89.2:          # the app fails
        bus_arrive(t, 84.0, 88.0, door_t=88.3)
        kit.pose_pawn(P, STOP_P, face=f); show_phone_parts(P, False)
        eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, 'error')
        _glance(P, t, Vector((2.85, -3.2, 1.75)), 88.55, 89.9)      # up at the door that just opened, then back to the error
        ots(eye, tg, ph, t, 87.4, 88.6)
    elif t < 93.6:        # she stays on the pavement; the bus goes without her
        bus_arrive(t, 84.0, 88.0, door_t=88.3, leave_t=91.6)
        w = lf.walk(t, 89.3, [tuple(STOP_P), tuple(STOP2)], speed=0.8, face0=f, face1=math.pi / 2 + 0.3)
        w['face'] = lf.ang_lerp(f, math.pi / 2 + 0.3, eio(rm(t, 89.3, 90.4)))   # she steps back still facing the bus (no 130 deg spin in 0.35 s)
        lf.pose_walker(P, w)
        show_phone_parts(P, False); lf.pose_close_phone(w['loc'], w['face'], 1.0, t, 'error')   # same phone as the close-up (one camera shot now)
        _glance(P, t, Vector((2.85, -3.2, 1.75)), 88.55, 89.9)
        bx = 30 * rm(t, 91.6, 96.6) ** 2      # her eyes follow the bus as it pulls away without her
        _glance(P, t, Vector((3.5 + bx, -3.0, 1.6)), 91.75, 93.3)
        shoot(arc(t, 89.2, 93.6, Vector((8.8, -9.6, 1.25)), Vector((8.2, -9.2, 1.3))), Vector((1.5, -3.2, 1.3)), 30, 4.5, STOP2 + Vector((0, 0, 1)), t, 0.4)
    else:                 # the next departure (the bus is still pulling away: one camera shot now)
        bus_arrive(t, 84.0, 88.0, door_t=88.3, leave_t=91.6)
        b, tl_ = idle(t); kit.pose_pawn(P, STOP2, face=math.pi / 2 + 0.3, bob=max(0, b) * rm(t, 93.6, 94.4))
        show_phone_parts(P, False); lf.pose_close_phone(STOP2, math.pi / 2 + 0.3, 1.0, t, 'error')
        _glance(P, t, Vector(DEP_POS), Wd(24, 'next') - 0.45, 97.0)   # and up at the departure sign: the next one
        k = eio(rm(t, 93.6, 95.55))
        shoot(Vector((4.2 + 0.1 * k, -5.6 + 0.25 * k, 2.15)), Vector(DEP_POS), 50, 2.0, Vector(DEP_POS), t, 0.25)

BUS_Y = -3.2          # the door sill of the bus at the stop
def board_act(P, t, t_board, frm, inside, f):
    """performed: from where she stands straight up the step into the bus, one motion; her foot is on the bus floor at t_board"""
    AE = hum_en.AE; t_go = t_board - 1.75
    w = lf.walk(t, t_go, [tuple(frm), tuple(inside)], speed=0.9, face0=f, face1=math.pi / 2)
    w['kw'] = dict(head=True); P['ground'] = AE.BUS_STEP; w['path'] = [(frm.x, frm.y), (inside.x, inside.y)]; lf.pose_walker(P, w); return w['loc'], w['face']

def walk_then_board(P, t, t_walk, t_board, frm, stand_p, inside, f):
    """walk to the door, then board; the walk is sped up if it would not finish before the boarding step (she jumped there)"""
    if hum_en.AE: return board_act(P, t, t_board, Vector(frm), Vector(inside), f)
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
        if hum_en.AE: board_act(P, t, tget - 0.55, STOP_P, Vector((2.85, -2.45, 0.15)), f)
        else: kit.pose_pawn(P, STOP_P, face=f)
        show_phone_parts(P, False)
        scr = 'app' if t < 97.6 else 'paying'
        eye, tg, ph = lf.pose_close_phone(STOP_P, f, 1.0, t, scr, press=rm(t, 97.1, 97.95))
        ots(eye, tg, ph, t, 95.6, 97.3)
    else:                 # the door is open, she waits; the ticket arrives; then she gets on
        show_phone_parts(P, False)          # same phone as the close-up (one camera shot now)
        stand_p = Vector((2.85, -3.92, 0.15)); inside = Vector((2.85, -2.45, 0.15))
        loc, fc = walk_then_board(P, t, 104.9, tget - 0.55, STOP_P, stand_p, inside, f)
        lf.pose_close_phone(loc, fc, 1 - rm(t, tget - 1.25, tget - 0.65), t, 'ticket' if t >= trec else 'paying')
        _glance(P, t, Vector((3.3, -3.0, 1.85)), Wd(26, 'purchase') - 0.1, Wd(26, 'enough') + 0.35)   # up at the driver waiting at the open door, then back to the spinner
        shoot(arc(t, 101.8, 106.92, Vector((6.8, -7.9, 1.4)), Vector((6.2, -7.3, 1.4))), Vector((2.85, -3.5, 1.15)), 32, 4.0, Vector((2.85, -3.8, 1.0)), t, 0.4)

def sh_r2_slow(t):
    station_env(); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5
    k = eo(rm(t, 107.0, 110.5)); lf.pose_train(-48 * (1 - k), rm(t, 110.6, 111.0))
    kit.pose_pawn(P, who, face=f)
    tb_ = Wd(29, 'buy')       # she buys right there on the platform (thumb tap), and looks up as the train pulls in
    tq = math.floor(t * kit.FPS + 1e-3) / kit.FPS          # a new screen comes with a whole frame, never inside a shutter
    eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'buy' if tq < tb_ + 0.075 else 'slow' if tq < 109.7 else 'ticket', press=rm(t, tb_ - 0.35, tb_ + 0.5), low=True)
    _glance(P, t, ls(0.0, -0.4, 1.5), Wd(29, 'not') + 0.2, 110.8)
    shoot(eye, tg, OTS_LENS, 2.4, ph, t, 0.2)

def sh_r2_fwd(t):
    tf = Wd(31, 'forward'); tg_ = Wd(32, 'travel')
    if t < 113.8:         # a phone ticket belongs to that phone
        station_env(); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5; kit.pose_pawn(P, who, face=f); lf.pose_train(0, 0)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'ticket', low=True); ots(eye, tg, ph, t, 111.0, 112.6)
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
        if hum_en.AE:         # performed walks: 0.8 m or more between any two
            board = {i: (a, board[i][1]) for i, a in {0: 115.9, 2: 116.8, 1: 117.7, 3: 118.5}.items()}
        for i, P in enumerate(PW[:4]):
            t0, spot = board[i]; walker(P, t, t0, board_metro(starts[i], 0.0, spot, aisle=True), speed=1.3, face1=math.pi / 2)
        shoot(arc(t, 115.9, 120.0, ls(4.6, 3.4, 1.6), ls(4.0, 2.9, 1.55)), ls(-0.4, 0.4, 1.05), 30, 4.0, ls(0, 0.8, 1.0), t, 0.45)

# ---- rule 3, the zone map (120.0 - 145.25): ONE camera move and one continuous map state across both shots
# (swarm C, 22 Dec): the shot boundary at 130.97 popped (every glow, the dim and the route dots went off in one frame);
# the tiles now land ring by ring with a small settle, the badges pop on "zones", a light wave runs out over the rings
# on "priced by zones", each zone lights when the route reaches it, and the camera is one eased crane from the whole
# map down to the trip west, on over Amager to the airport (a single move: camplan keeps it as the shot's own camera).
C3_CAM = [  # (t0, t1, loc, aim) relative to ZO: each leg eases from the framing before; legs overlap, so it never stops
    (None, None, (-1.9, -8.629, 17.077), (-1.9, -0.3, 0.0)),        # the whole map from high up while it rises
    (120.8, 127.4, (-1.2, -4.76, 6.8), (-1.2, 0.0, 0.0)),           # push down to zone 1 and the trip west (3 zones in frame)
    (126.8, 131.0, (-1.05, -4.5, 6.45), (-1.08, 0.05, 0.0)),        # slow push while the route draws (keeps it moving)
    (130.2, 134.6, (0.5, -6.01, 6.8), (0.5, -1.25, 0.0)),           # on over Amager: centre to the airport in one frame
    (134.0, 145.25, (0.55, -5.95, 6.5), (0.55, -1.4, 0.0)),         # near-hold (drift under 0.04 m/s) to the end
]
C3_LENS = 40.0
def _c3_cam(t):
    L = Vector(C3_CAM[0][2]); A = Vector(C3_CAM[0][3])
    for i in range(1, len(C3_CAM)):
        a, b, l1, a1 = C3_CAM[i]; k = eio(rm(t, a, b))
        L += k * (Vector(l1) - Vector(C3_CAM[i - 1][2])); A += k * (Vector(a1) - Vector(C3_CAM[i - 1][3]))
    return ZO + L, ZO + A

C3_WEST = [(0.1, 0.1), (-0.8, 0.12), (-1.7, 0.1), (-2.5, 0.08)]      # the example trip west: zone 1, zone 2, 3 zones out
C3_W3 = 'b3_4'                                                       # the light-blue sector straight west of the centre
C3_AIR = [(2.0, -2.5)] + M2[::-1]                                      # the M2 run from the airport into the centre
C3_PLANE = (2.02, -2.62)                                             # over zone 4, just south of the M2 end (was on the 3/4 border)
C3_BADGES = []
def _c3_badges():
    if not C3_BADGES:
        for o in bpy.data.objects:
            if o.name.startswith('zbadge') and o.parent is not None:
                C3_BADGES.append((math.hypot(o.location.x, o.location.y), o))     # badge spot on its tile (tiles sit at ZO)
        C3_BADGES.sort(key=lambda d: d[0])
    return C3_BADGES

def _c3_frac(pts, test):
    """fraction of the way along pts where test(x, y) first turns true (the route head entering a zone)"""
    P = [Vector((p[0], p[1], 0)) for p in pts]; L = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]; tot = sum(L); d = 0.0
    for i in range(len(L)):
        for s in range(40):
            q = P[i].lerp(P[i + 1], s / 40)
            if test(q.x, q.y): return (d + L[i] * s / 40) / tot
        d += L[i]
    return 1.0

def _c3_tiles(t, rise_t, glow, dim, off, wave_t=None):
    """map_state with craft: tiles rise ring by ring (0.16 s per unit out from the centre) and settle with a small
    overshoot; wave_t sends a soft light wave out over the rings (one ring after another, 0.12 s apart)"""
    for z in ZT:
        t0 = rise_t + 0.16 * z['d']; u = rm(t, t0, t0 + 0.6); g = glow.get(z['key'], 0.0)
        w = math.sin(math.pi * rm(t, wave_t + 0.12 * z['d'], wave_t + 0.12 * z['d'] + 0.55)) if wave_t is not None else 0.0
        z['w'] = w
        if u <= 0: z['o'].location = ZO + Vector((0, 0, -1)); continue
        z['o'].location = ZO + Vector((0, 0, -0.3 * (1 - eb(u)) + 0.045 * min(g, 1.0) + 0.02 * w))
    look = {}
    for key, c in ZM.items():
        g = glow.get(key, 0.0); f = off.get(key, 0.0); dm = dim * (1 - min(g, 1.0)) * (1 - f)
        look[key] = (tuple(c[i] * (1 - 0.75 * dm) * (1 - f) + 0.035 * f for i in range(3)), (0.1 + 0.6 * g) * (1 - 0.75 * dm) * (1 - 0.8 * f))
    for z in ZT:
        col, e = look[z['key']]; z['o'].color = (*col, e + 0.35 * z.get('w', 0.0) * (1 - dim))

def _c3_route(t, t0, dur, pts, out_t=None, size=1.2):
    """route dots: each pops in with a small overshoot as the head passes (the head dot a little bigger), and from
    out_t they shrink away again in the same order (no dot vanishes in one frame)"""
    P = [Vector((p[0], p[1], 0.0)) for p in pts]; L = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]; tot = sum(L); n = len(P2['dots'])
    for i, d_ in enumerate(P2['dots']):
        f = i / (n - 1) * tot; k = 0
        while k < len(L) - 1 and f > L[k]: f -= L[k]; k += 1
        p = P[k].lerp(P[k + 1], f / L[k] if L[k] else 0)
        a = t0 + dur * i / (n - 1); u = rm(t, a, a + 0.28)
        s = size * eb(u) * (1 + 0.35 * math.sin(math.pi * rm(t, a, a + 0.45)))
        if out_t is not None: s *= 1 - eio(rm(t, out_t + 0.02 * i, out_t + 0.02 * i + 0.3))
        d_.location = ZO + p + Vector((0, 0, 0.26)); d_.scale = (max(s, 0.001),) * 3

def _c3_map(t):
    """the whole map scene's state at time t (both shots call this, so nothing changes at their boundary)"""
    tz = Wd(33, 'zones'); tpr = Wd(34, 'priced'); tc = Wd(35, 'cover'); tfar = Wd(35, 'farthest')
    t4 = Wd(38, '4'); t1 = Wd(39, '1'); t3z = Wd(40, 'three-zone'); t2 = Wd(41, 'two'); tshort = Wd(41, 'short')
    tout = 130.95                                    # the west example clears as "Here's a common one" starts
    dW = 1.9; inside1 = lambda x, y: math.hypot(x, y) > 1.07; inside2 = lambda x, y: x < -2.2
    g2 = tc + dW * _c3_frac(C3_WEST, inside1); g3 = tc + dW * _c3_frac(C3_WEST, inside2)
    clear = 1 - eio(rm(t, tout, tout + 0.6))
    glow = {'z1': eio(rm(t, tc - 0.1, tc + 0.3)) * clear, 'z2': eio(rm(t, g2 - 0.05, g2 + 0.3)) * clear,
            C3_W3: (eio(rm(t, g3 - 0.05, g3 + 0.3)) + 0.8 * pulse(t, [tfar])) * clear}
    # the airport trip: zone 4, then zone 1, then the M2 run lights zone 3 as it gets there
    tr = t3z - 0.5; dA = 1.5; g3a = tr + dA * _c3_frac(C3_AIR, lambda x, y: y > -1.73)
    gone = eio(rm(t, tshort - 0.3, tshort))
    glow['z4'] = eio(rm(t, t4 - 0.3, t4 + 0.1)) * (1 + 0.6 * pulse(t, [t4])) * (1 - gone)
    glow['z1'] = max(glow['z1'], eio(rm(t, t1 - 0.3, t1 + 0.1)) * (1 + 0.6 * pulse(t, [t1])))
    glow['z3'] = eio(rm(t, g3a - 0.05, g3a + 0.3))
    dim = 0.85 * eio(rm(t, tc - 0.45, tc + 0.25))
    _c3_tiles(t, 120.15, glow, dim, {'z4': gone}, wave_t=tpr - 0.15)
    for i, (d, o) in enumerate(_c3_badges()):          # ZONE badges pop on "zones", centre first
        u = rm(t, tz - 0.25 + 0.06 * i, tz - 0.25 + 0.06 * i + 0.35); o.scale = (max(eb(u), 0.001),) * 3
    if t < tout + 0.8 and t > tc - 0.05: _c3_route(t, tc, dW, C3_WEST, out_t=tout, size=1.0)
    elif t > tr: _c3_route(t, tr, dA, C3_AIR, size=1.25)
    pl = P2['plane']; u = eb(rm(t, t4 - 0.5, t4))
    pl.location = ZO + Vector((C3_PLANE[0], C3_PLANE[1], 0.48 + 0.4 * (1 - eio(rm(t, t4 - 0.5, t4))) + 0.025 * math.sin(t * 2.2)))
    pl.scale = (max(u, 0.001) * 0.9,) * 3; pl.rotation_euler = (0.1, 0, 0.75 + 0.04 * math.sin(t * 1.3))
    cy = P2['city']; u = eb(rm(t, t1 - 0.5, t1)); cy.location = ZO + Vector((0.35, -0.45, 0.2)); cy.scale = (max(u, 0.001) * 0.8,) * 3
    tk = P2['tick2']
    if t > t2 - 0.5:                                 # the smallest ticket: 2 zones (tilted a little to the camera)
        u = eo(rm(t, t2 - 0.5, t2 + 0.25)); tk.location = ZO + Vector((-0.95, -2.45 + 0.85 * u, 0.42 + 0.55 * (1 - u)))
        tk.rotation_euler = (0.28 * u, 0, 0.06); tk.scale = (0.85,) * 3
    if t > tshort - 0.15: stamp_on(P2['zx'], t, tshort, ZO + Vector((1.5, -2.5, 0.1)), rz=0.0)   # zone 4 is not on it
    loc, aim_ = _c3_cam(t)
    shoot(loc, aim_, C3_LENS, 8.0, aim_, t, 0.25, jolt=slam(t, [tshort], 0.015))

def sh_r3_map(t):
    """the real zone map rises; then an example trip west: zone 1, zone 2, and the light-blue ring beyond = 3 zones"""
    env('dark'); _c3_map(t)

def sh_r3_air(t):
    """the real trip: Metro M2 from the airport (zone 4) over Amager (zone 3) into the centre (zone 1); never zone 2"""
    env('dark'); _c3_map(t)

def sh_r3_plan(t):
    station_env(); lf.pose_train(0, 0); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5; kit.pose_pawn(P, who, face=f)
    eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'planner', press=rm(t, Wd(42, 'buy') - 0.5, Wd(42, 'buy') + 0.35), low=True)
    shoot(eye, tg, OTS_LENS, 2.4, ph, t, 0.2)

def inside_train_env():
    station_env(); lf.pose_train(0.0, 0.0)

C4_WHO = (1.6, -1.55, 0.06); C4_FACE = math.pi - 0.15        # her spot on the train (camplan_segs RIG: keep in sync)
C4_STOP = (0.6, -1.84, 0.06)                                  # where the inspector stops in front of her (y -1.84: clear of poles and benches)
C4_RACK = ((2.2, -0.85, 1.65), (0.735, -1.994, 1.345), (1.373, -1.445, 1.162), (0.6, -1.84, 1.45))   # rack: cam, aim, focus phone -> him
def _c4_tense(P, k):
    """her free hand tenses (human.relax tense) for this pose only: P['tense'] is put back right after"""
    old = P.get('tense'); P['tense'] = k
    return old
def _c4_untense(P, old):
    if old is None: P.pop('tense', None)
    else: P['tense'] = old

def _c4_insp(t, t0, arrive, stop, pts0, raise_at=None):
    """the inspector walks in and stops at <stop> by <arrive>, turned to her; raises his scanner from raise_at"""
    I = F['insp']; pts = [tuple(ls(*pts0)), tuple(ls(*stop))]
    total = (Vector(pts[1]) - Vector(pts[0])).length
    w = lf.walk(t, t0, pts, speed=total / max(0.5, arrive - 0.25 - t0), face1=face_to(ls(*stop), ls(*C4_WHO)))
    old = I.get('scan_raise')
    if raise_at is not None: I['scan_raise'] = eio(rm(t, raise_at, raise_at + 0.65))
    lf.pose_walker(I, w)
    if old is None: I.pop('scan_raise', None)
    else: I['scan_raise'] = old
    return w

def _c4_look_up(P, t, at, target, pitch0=28.0, pitch1=4.0):
    """eyes go to <target> at <at>, the head follows 2-3 frames later and eases up and round (blink on the turn)"""
    import human, face
    k = eio(rm(t, at + 0.08, at + 0.65))
    if t < at: return
    who = P['root'].location; f = P['root'].rotation_euler.z
    d = Vector(target) - who; ang = (math.atan2(d.y, d.x) - f + math.pi) % (2 * math.pi) - math.pi
    human.look(P, math.radians(pitch0 + (pitch1 - pitch0) * k), max(-0.7, min(0.7, ang)) * 0.8 * k)
    bpy.context.view_layer.update()
    face.life(P, t, look_at=Vector(target), blinks=(at + 0.04,))

def sh_r4_batt(t):
    """rule 4 on the train: her phone dies (1 %, then black); she taps the dark screen twice, looks up as the inspector
    arrives and stops in front of her on "no ticket", scanner coming up; her free hand tenses (swarm C, 22 Dec: she
    used to read on, still, while he walked past in the background and never reached her)"""
    inside_train_env(); tb = Wd(44, 'battery'); tfine = Wd(45, 'fined'); tno = Wd(44, 'no')
    who = ls(*C4_WHO); f = C4_FACE; P = PW[0]
    w = _c4_insp(t, 150.6, tno - 0.25, C4_STOP, (-5.6, -1.84, 0.06), raise_at=tno - 0.15)
    if t < 159.0:
        old = _c4_tense(P, 0.8 * eio(rm(t, tb - 0.1, tb + 0.6)))
        kit.pose_pawn(P, who, face=f)
        _c4_untense(P, old)
        scr = 'batt' if t < tb else 'off'
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, scr, low=True)
        if t < 153.4:     # new chapter, new place (Mads 6 Dec): a wide of the carriage first, her phone in hand, the
            # inspector coming in at the far end
            k = eio(rm(t, 149.93, 153.4))
            shoot(ls(4.1 - 0.5 * k, -0.95 - 0.1 * k, 1.7 - 0.08 * k), ls(-2.6 + 0.6 * k, -1.65, 1.15), 24 + 4 * k, 4.0, who + Vector((0, 0, 1.0)), t, 0.35)
            return
        # she taps the dark screen twice: nothing (one reach, two touches)
        hum_en.thumb_tap(P, eio(rm(t, tb + 0.08, tb + 0.38)) * (1 - eio(rm(t, tb + 0.94, tb + 1.26))), max(eio(rm(t, c_ - 0.13, c_)) * (1 - eio(rm(t, c_ + 0.03, c_ + 0.16))) for c_ in (tb + 0.44, tb + 0.86)), hum_en.tap_at(P, 'off', True))
        tup = tb + 1.05                                   # she looks up from the dead phone to him
        dn = eio(rm(t, tup + 0.1, tup + 0.7))             # ... and the phone sinks a little and comes in (5 + 3 cm)
        if dn > 0:
            fw = Vector((math.cos(f), math.sin(f), 0)); _, _, _, head = hum_en.rig_h(P, who, f)
            p2 = ph + Vector((math.sin(t * 1.3) * 0.003, 0, math.sin(t * 1.7 + 1) * 0.003)) - fw * 0.03 * dn - Vector((0, 0, 0.05 * dn))
            hum_en.hold_at(P, p2, (head + Vector((0, 0, 0.02))).lerp(eye, 0.75), 1.0, low=True); hum_en.hand_check(P, t)
        I = F['insp']; _c4_look_up(P, t, tup, I['root'].location + Vector((0, 0, hum_en.eye_z(I) if hum_en.is_h(I) else 1.6)))
        if t < 156.6: shoot(eye, tg, OTS_LENS, 2.4, ph, t, 0.2)
        else:             # rack: back and right off her shoulder, the dead phone low in frame and the inspector arriving
            # beyond it; the focus pulls from the phone to him (swarm C, 22 Dec: the old rack lost the phone off the edge
            # and cut her head in the corner; its focus never left the phone). Fixed world framing: camtable rows exact.
            fk = eio(rm(t, 157.1, 158.9)); fcs = ls(*C4_RACK[2]).lerp(ls(*C4_RACK[3]), fk)
            shoot(ls(*C4_RACK[0]), ls(*C4_RACK[1]), 29, 2.6, fcs, t, 0.2)
    else:
        env('dark'); place(DK['metro'], t, tfine, DO + Vector((0, 0, 0.004)), 0.06)
        desk_cam(t, 159.0, 161.0, (0.05, -1.2, 1.5), (0.05, -1.05, 1.38), (0, 0, 0), hits=[tfine])

C4C_CAM = ((0.14, -1.04, 1.80), (1.30, -1.61, 1.21))       # over the inspector's left shoulder: from the right his arm hid her cracked phone (and it crossed the line of the shot before)
def sh_r4_crack(t):
    """the same goes for a cracked screen (swarm C, 22 Dec: on the train now, was a phone lying on the dark desk): she
    holds her cracked phone out to the inspector's scanner; he tries to read it; on "scanned" his scanner says no (red
    screen) and he shakes his head; she looks up at him, free hand tense, and lifts her other hand in a small shrug"""
    inside_train_env(); ts = Wd(47, 'scanned'); tcant = Wd(47, "can't")
    import human, face
    P = PW[0]; I = F['insp']; who = ls(*C4_WHO); iw = ls(*C4_STOP)
    f = face_to(who, iw); fi = face_to(iw, who)
    fw = Vector((math.cos(f), math.sin(f), 0)); rt = Vector((math.sin(f), -math.cos(f), 0))
    k_cam = eio(rm(t, 161.0, 164.6))
    c0, a0 = ls(*C4C_CAM[0]), ls(*C4C_CAM[1])
    cam_p = c0.lerp(a0, 0.13 * k_cam)                 # a slow push in (20 cm) towards her and the phone: the scan matters
    # the inspector, scanner up and aimed at her phone
    kit.pose_pawn(I, iw, face=fi)
    if not hum_en.is_h(P):                            # pawns (humans=0): the old staging is enough for a test
        shoot(cam_p, a0, 34, 2.8, a0, t, 0.25); return
    reach = 0.4 + 0.6 * eo(rm(t, 161.0, 161.7))       # she pushes the phone out to him, the last 3 cm (from 5 cm her upper arm turned over in one frame at 161.07)
    ez = hum_en.eye_z(P)
    ph = who + fw * (0.31 + 0.05 * reach) + rt * 0.08 + Vector((0, 0, ez - 0.43)) + Vector((math.sin(t * 1.3) * 0.003, 0, math.sin(t * 1.7 + 1) * 0.003))
    try_ = eio(rm(t, 161.9, 164.0)) * (1 - eio(rm(t, ts - 0.2, ts + 0.2)))
    aim_ph = ph + Vector((0, 0, 0.025 * math.sin((t - 161.9) * 2.6) * try_))    # he moves the scanner a little, trying to get a read
    if t < 161.9: aim_ph = who + fw * 0.36 + rt * 0.08 + Vector((0, 0, ez - 0.43))      # raised towards where her phone will be (following it on its way, his elbow twitched twice)
    human.hold_scanner(I, eio(rm(t, 161.15, 161.85)), target=aim_ph); hum_en.hand_check(I, t)
    human.look(I, math.radians(30), human.shake_no(t, ts + 0.1, dur=0.8, n=1, amp=math.radians(9)))
    bpy.context.view_layer.update(); face.life(I, t, look_at=ph if t < ts else ph + Vector((0, 0, 0.3)))
    if 'props_scanner' in I:
        import props; props.screen(I['props_scanner'], 'bad' if ts - 0.12 <= t < 165.05 else 'idle')   # back to idle before the cut (no state leaks into later shots)
    # her: tense free hand, phone held out with the screen to the camera (and him), then a look up and a small shrug
    old = _c4_tense(P, 0.45 + 0.4 * eio(rm(t, ts - 0.3, ts + 0.3)))
    kit.pose_pawn(P, who, face=f)
    _c4_untense(P, old)
    ks = eio(rm(t, ts - 0.05, ts + 0.3))
    if ks > 0: clip_in(P, t, 'mx_shrug', 'l', ks, 0.8, ts - 0.15)
    lf.set_image(P['scrm'], lf.PH['screens']['crack'])
    hum_en.hold_at(P, ph, cam_p, 1.0); hum_en.hand_check(P, t)
    head = who + Vector((0, 0, ez))
    if t < tcant:
        human.look(P, math.radians(24), 0.0); bpy.context.view_layer.update()
        face.life(P, t, look_at=I['props_scanner']['root'].matrix_world.translation.copy() if 'props_scanner' in I else ph)
    else:
        human.look(P, math.radians(24), 0.0)
        _c4_look_up(P, t, tcant + 0.25, iw + Vector((0, 0, hum_en.eye_z(I))), pitch0=24.0, pitch1=2.0)
    shoot(cam_p, a0, 34, 2.8, a0.lerp(ph, 0.4), t, 0.25)

def sh_r5_later(t):
    env('dark'); ta = Wd(48, 'afterwards'); tl_ = Wd(49, 'later'); tc = Wd(49, 'cancel')
    place(DK['metro'], t, 167.95, DO + Vector((-0.25, 0.0, 0.004)), 0.06)   # lands after the rule title has shrunk
    P2['phA'].rotation_euler = (0, 0, -0.15)
    if t > tl_ - 0.6:     # the phone with the ticket is pushed in from the right, too late (it used to appear in mid-air, in frame)
        u = rm(t, tl_ - 0.6, tl_ + 0.05); x = 0.45 + 1.25 * (1 - eo(u)) - 0.012 * math.sin(math.pi * rm(t, tl_ + 0.05, tl_ + 0.3))
        P2['phA'].location = DO + Vector((x, 0.02, 0.004)); P2['phA'].rotation_euler = (0, 0, -0.15 + 0.25 * (1 - eo(u))); show(P2['phA_s'], 'ph_ticket')
    stamp_on(P2['st_stands'], t, tc, on_paper(452, 400, -0.25, 0.0, 0.06), size=0.65, lift=0.002)
    if t < 169.3: desk_cam(t, 165.24, 169.3, (-0.45, -1.1, 1.4), (-0.4, -0.95, 1.3), (-0.45, 0, 0), hits=[167.95])
    else: desk_cam(t, 169.3, 174.99, (0.15, -1.55, 1.75), (0.1, -1.4, 1.6), (0.1, 0, 0), hits=[tc])

def sh_r5_copies(t):
    env('dark'); ta = Wd(51, 'accepted'); tp = Wd(51, 'print-at-home')
    tcp = Wd(51, 'copies')     # screenshot, copy: not accepted; print-at-home: accepted
    for o, land, x, rz in ((P2['c_shot'], 175.4, -0.6, 0.08), (P2['c_copy'], tcp, 0.0, -0.04), (P2['c_print'], tp - 0.2, 0.6, -0.06)):
        place(o, t, land, DO + Vector((x, 0.0, 0.004)), rz); o.scale = (0.85, 0.85, 1)
    stamp_on(P2['st_no'], t, ta, on_paper(300, 484, -0.6, 0.0, 0.08, 0.85), size=0.74, lift=0.002); stamp_on(P3['no'][0], t, ta + 0.15, on_paper(300, 462, 0.0, 0.0, -0.04, 0.85), 0.12, size=0.777, lift=0.002)     # clear of "1 adult", "zones 1-4" and the word COPY
    stamp_on(P2['st_ok'], t, tp + 0.4, on_paper(310, 500, 0.6, 0.0, -0.06, 0.85), 0.15, size=0.74, lift=0.002)
    # its own desk topic (swarm C, 22 Dec): the camera differs enough from rule five's that camplan sees a cut and blurs
    # out and in (PLACES desk:copies); in one camera shot the slip, the phone and the stamp vanished in one frame here
    desk_cam(t, 174.99, 180.31, (0.0, -1.62, 1.72), (0.0, -1.44, 1.56), (0.0, 0.02, 0), lens=32)

C5_T1 = (1.45, -1.95, 0.06); C5_T2 = (1.6, -1.25, 0.06)      # the two travellers, side by side for the camera (clear of the pole at 1.0, -1.3)
C5_I = (0.3, -1.65, 0.06)                                     # the inspector, in front of them
def sh_r5_pass(t):
    tst = Wd(54, 'stood'); tsent = Wd(53, 'sent'); tfor = Wd(52, 'forgotten'); tphys = Wd(52, 'physical')
    if t < 184.75:        # two travellers in the carriage, the inspector in front of them (swarm C, 22 Dec: over his
        # shoulder onto their faces, was their backs from behind; one shrugs on "forgotten", the other searches, looks up)
        inside_train_env()
        T1, T2, IW = ls(*C5_T1), ls(*C5_T2), ls(*C5_I)
        mid = (T1 + T2) * 0.5; fi = face_to(IW, mid); I = F['insp']
        old = I.get('scan_raise'); I['scan_raise'] = 1.0
        kit.pose_pawn(I, IW, face=fi)
        if old is None: I.pop('scan_raise', None)
        else: I['scan_raise'] = old
        if 'props_scanner' in I:
            import props; props.screen(I['props_scanner'], 'idle')
        ih = IW + Vector((0, 0, hum_en.eye_z(I) if hum_en.is_h(I) else 1.6))
        if hum_en.is_h(I):    # his eyes on the man he is talking to, a glance at his scanner on "City Pass"
            import face; face.life(I, t, look_at=(T1 + Vector((0, 0, 1.62))) if not (tphys + 0.2 < t < tphys + 1.0) else I['scanner'].matrix_world.translation.copy())
        for j, (P, q) in enumerate(((PW[1], T1), (PW[2], T2))):
            old = _c4_tense(P, (0.35, 0.6)[j])
            kit.pose_pawn(P, q, face=face_to(q, IW))
            _c4_untense(P, old)
            if not hum_en.is_h(P): continue
            import human, face
            if j == 0:        # he shrugs on "forgotten": both forearms out, palms up, the left arm 3 frames after the right
                for sd, dt in (('r', 0.0), ('l', 0.1)):
                    t0 = tfor - 0.3 + dt; k = eio(rm(t, t0, t0 + 0.3)) * (1 - eio(rm(t, t0 + 1.55, t0 + 2.0)))
                    if k > 0: clip_in(P, t, 'mx_shrug', sd, k, 0.85, t0)
                human.look(P, math.radians(6), 0.0); bpy.context.view_layer.update(); face.life(P, t, look_at=ih)
            else:             # she looks down to her hands, searching, then up at him on "physical City Pass"
                up = tphys - 0.25; k = eio(rm(t, 180.9, 181.5)) * (1 - eio(rm(t, up + 0.08, up + 0.6)))
                human.look(P, math.radians(4 + 30 * k), -0.25 * k); bpy.context.view_layer.update()
                face.life(P, t, look_at=ih if t >= up else None, gaze=(-8.0, 22.0), blinks=(up + 0.03,))
        k = eio(rm(t, 180.31, 184.75)); fwi = Vector((math.cos(fi), math.sin(fi), 0)); rti = Vector((math.sin(fi), -math.cos(fi), 0))
        c = IW + rti * 0.5 - fwi * 0.6 + Vector((0, 0, 1.68)); tg = mid + Vector((0, 0, 1.38))
        shoot(c.lerp(tg, 0.08 * k), tg, 35, 3.2, tg, t, 0.3)      # a slow push (15 cm): two people about to be fined
    else:                 # a copy and the receipt, sent afterwards; both fines stand
        env('dark')
        place(P2['c_copy'], t, tsent + 0.2, DO + Vector((-0.75, 0.2, 0.004)), 0.1); place(P2['c_receipt_cp'], t, tsent + 0.6, DO + Vector((-0.15, 0.3, 0.008)), -0.05)
        two = ((0.41, -0.1, 0.08), (1.035, -0.1, -0.04))       # side by side: the second used to cover the "kr." of the first
        for i, o in enumerate(P2['two']): place(o, t, 187.4 + i * 0.12, DO + Vector((two[i][0], two[i][1], 0.013 + i * 0.004)), two[i][2])      # on top of the receipt's corner
        stamp_on(P2['st_stands'], t, tst, on_paper(452, 400, *two[0], z=0.024), size=0.65, lift=0.002); stamp_on(P2['st_stands2'], t, tst + 0.18, on_paper(452, 400, *two[1], z=0.024), 0.15, size=0.65, lift=0.002)
        desk_cam(t, 184.75, 188.93, (0.15, -2.0, 2.0), (0.2, -1.85, 1.85), (0.15, 0.05, 0), lens=32, hits=[tst])

# ---- swarm D (22 Dec 2026): people in r6 + the inspection are posed with these (real people only; pawns keep the old calls)
def _d_look(P, face, pt, k=1.0, eyes=True, t=None, reading=False):
    """head (k of the way) and eyes on a world point; the head takes the turn smoothly, the eyes hold the point"""
    import human
    head = P['root'].location + Vector((0, 0, hum_en.eye_z(P)))
    v = Vector(pt) - head; yaw = (math.atan2(v.y, v.x) - face + math.pi) % (2 * math.pi) - math.pi
    if abs(yaw) > 2.18: u = (abs(yaw) - 2.18) / (math.pi - 2.18); yaw = math.copysign(2.18 * (1 - u * u * (3 - 2 * u)), yaw)      # behind their back: no flip from shoulder to shoulder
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
    # raised, the print is turned to their own eyes: palm back, fingers up behind it and a little inwards (it was held
    # with the palm turned away from them, past what a wrist can do, and the elbow flipped 28 cm on the way there)
    r1 = human._frame(d * 0.6 + Vector((0, -sgn * 0.45, 0.75)), (human.eye(P) - C1).normalized() * 0.8 + Vector((0, 0, 0.15)))
    C0 = Vector((0.24, sgn * 0.13, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z) + 0.06))
    r0 = human._frame(Vector((1, -sgn * 0.3, 0)), Vector((0.2, -sgn * 0.15, 1)))
    u = human._ss(lift)
    C = C0.lerp(C1, u) + Vector((0, 0, 0.04 * math.sin(math.pi * u)))
    r3 = human._mix_r(r0, r1, u) @ Matrix.Rotation(rot, 3, 'Z').transposed()
    was = P.get('act'); P['act'] = was or 1                       # the steady arm solver: the kit's search flipped the elbow 28 cm on the way up
    try: human._arm_to(P, side, C - r3 @ co, r3, Vector((-0.3 + 0.2 * u, sgn * 0.55, sh.z - 0.55)), free=(r3 @ Vector((0, 0, 1)), C, 30.0 * u))
    finally: P['act'] = was
    # fitted once per person and kept in grips.json (the ticket never moves in the hand): the fit cost 9 s a hand and frame
    with (human.kept_grip(P, side, 'ticket') if hum_en.KEPT else hum_en._Null()):
        human._grip_card(P, side)
        bpy.context.view_layer.update()
        pb = P['arm'].pose.bones['hand_' + side]
        tk.matrix_world = (P['arm'].matrix_world @ pb.matrix @ Matrix.Translation((0, L, 0)) @ Matrix.Translation(loc)
                           @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((TK_S, TK_S, 0.5, 1.0)))
        P.setdefault('grasp_placed', set()).add(tk.name)      # the ticket never shifts in the hand: same fit on every frame
        human._fit(P, side, tk, 'show')
    P.setdefault('_along', {})[side] = [tk]        # not parented: goes along if arms_en turns the arm
    hum_en.hand_check(P, t)
    return tk.matrix_world.translation.copy()

def sh_r6_own(t):
    """'Every traveller needs their own ticket, in hand': five people waiting on the platform, each with their own
    ticket in their own hand (it floated beside them before), raised one after another on 'own ticket', looked at,
    not shown to us. She has hers on her phone. Camera unchanged (legacy)."""
    station_env(); lf.pose_train(0, 0); face_fill(120, (-2.4, -0.4, 3.0), (0.0, 3.0, 1.45))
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
        station_env(); lf.pose_train(0, 1.0); five_at_machine(t); tickets_printing(t, tpaid - 0.1, t_take=ttook + 0.05)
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
        stamp_on(P2['st_stands'], t, tstand, on_paper(452, 400, 0.0, 0.06, 0.09, z=0.026), size=0.65, lift=0.002)
        if t < 205.8: desk_cam(t, 202.3, 205.8, (0.1, -1.55, 2.1), (0.1, -1.35, 1.9), (0.05, 0.1, 0), hits=[t750])
        else: desk_cam(t, 205.8, 212.0, (0.0, -1.2, 1.6), (0.05, -1.0, 1.4), (0.0, 0.05, 0), hits=[t3000, tstand])

KNEEL = 0.0 if NEW_BUS else 0.08          # (the new bus has a low floor: 0.25 m up from the pavement without kneeling)
                      # the bus kneels at the stop (lowers its door side, as Danish city buses do): the step from the
                      # pavement is 0.255 m, not 0.335 m (a 0.335 m step bent the children's hips and knees past range)
def _d_bus_floor(x, y):
    """floor under (x, y) at the bus stop while the bus stands (x 0) and kneels: the doorway pocket behind the front
    door (cut_bus_doors: x 2.3-3.4, y -3.2 to -1.65, floor top 0.485 - KNEEL) or the pavement (0.15)"""
    return BUS_FLOOR - KNEEL if (2.3 <= x <= 3.4 and -3.2 <= y <= -1.65) else 0.15

# who walks when and where (a 2D walk simulation, lf.walk pacing: every pair keeps 0.25 m or more between bodies the
# whole way through the one door, and climb the step at about 1.1 m/s, not 1.4; the kids go first, the adult steps on at 'paying adult'; last: facing inside). Start times are seconds
# from the word 'free' (Wd(63, 'free') = 215.6): the voice stays the clock
KIDS_GO = {'k0': (-3.3, [(1.75, -4.45), (2.5, -4.0), (2.85, -3.5), (2.8, -2.9), (2.58, -2.05)], 0.8, 0.3),
           'k1': (-2.95, [(1.05, -4.75), (2.3, -4.15), (2.85, -3.55), (2.92, -2.95), (3.13, -2.3)], 0.85, 0.1),
           'A': (-2.25, [(0.35, -4.3), (1.9, -4.15), (2.85, -3.7), (2.85, -3.1), (2.75, -2.85)], 1.0, 0.2),
           'k2': (-0.7, [(-1.6, -5.45), (1.2, -4.45), (2.62, -3.8)], 1.15, 1.0)}     # from out of frame
# performed (act_en.py): captured walks with real steps up into the bus; the adult turns back to the door as he arrives
KIDS_ACT = {'k0': (-4.7, [(1.9, -5.0), (2.75, -3.5), (2.6, -2.05)], 0.7, 0.9),
            'k1': (-4.4, [(1.2, -5.4), (2.7, -3.6), (3.1, -2.35)], 0.75, 0.7),
            'A': (-1.9, [(0.1, -4.4), (2.7, -3.75), (2.75, -2.85)], 1.1, -0.5),
            'k2': (-0.9, [(-1.6, -5.45), (1.2, -4.45), (2.62, -3.85)], 1.2, 1.0)}
KIDS_PERFORM = NEW_BUS and os.environ.get('EN_KIDS_ACT', '1') == '1'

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
            perf = KIDS_PERFORM and hum_en.AE is not None
            t0, pts, sp, f1 = (KIDS_ACT if perf else KIDS_GO)[key]; t0 += tfree
            if perf:
                w = lf.walk(t, t0, [(x, y, 0.15) for x, y in pts], speed=sp, face1=f1)
                if key != 'k2' or t > t0 - 0.2: P['ground'] = hum_en.AE.BUS_STEP; lf.pose_walker(P, w)
                loc[key] = (w, P); continue
            w = lf.walk(t, t0, [(x, y, 0.15) for x, y in pts], speed=sp)
            w['face'] = lf.ang_lerp(w['face'], f1, eio(rm(t, w['t1'] - 0.2, w['t1'] + 0.9)))     # inside they face the driver (a slow turn, not lf.walk's 0.45 s)
            if key == 'A': w['face'] = lf.ang_lerp(w['face'], -0.9, eio(rm(t, tthird - 0.25, tthird + 0.65)))   # he turns back to the third child
            if key != 'k2' or t > t0 - 0.2:        # the third child is out of sight before (parked by park())
                end = _d_bus_floor(*pts[-1])       # once they stand, one floor under both feet (turning back to the door, a foot found the pavement: he sank 13 cm in a frame)
                P['ground'] = _d_bus_floor if t < w['t1'] else (lambda x, y, z_=end: z_); lf.pose_walker(P, w)
            loc[key] = (w, P)
        eye_of = lambda key: loc[key][0]['loc'] + Vector((0, 0, _d_bus_floor(*loc[key][0]['loc'][:2]) - 0.15 + hum_en.eye_z(loc[key][1])))
        tk2 = tthird - 0.25                    # 'From the third child': heads turn to them, one after another
        for key, dl in (('A', 0.0), ('k0', 0.35), ('k1', 0.6)):
            w, P = loc[key]
            if t > w['t1'] - 0.3:              # once in: the kids look at the adult, the adult looks back out of the door
                g = eio(rm(t, tk2 + dl, tk2 + dl + 0.5)); kk = eio(rm(t, w['t1'] - 0.3, w['t1'] + 0.5))
                first = eye_of('A') if key != 'A' else loc['A'][0]['loc'] + Vector((-1.2, -2.5, 1.3))
                _d_look(P, w['face'], look_between(P['root'].location + Vector((0, 0, hum_en.eye_z(P))), w['face'], first, (eye_of('k2'), g)), k=kk * (0.55 + 0.25 * g), t=t)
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
                up_ = inside + Vector((0, 0, BUS_FLOOR - 0.165))      # on the bus floor (board() ends there)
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
    stamp('stamp_valid', 'TICKET FOR\u00a0THIS TRIP', (12, 112, 98)); stamp('stamp_hold', 'DEADLINE ON HOLD', (214, 150, 10)); stamp('stamp_first', 'FIRST COMPLAINT', (31, 160, 140))
    def slipimg(name, where, amount, head, old=None, when='04.01.2027   18:24', insp='0417'):
        def draw(img, d, F):
            d.rectangle((0, 0, 599, 839), fill=(250, 247, 238, 255)); d.rectangle((0, 0, 599, 120), fill=head + (255,))
            d.text((36, 22), 'KONTROLAFGIFT', font=F(50, 900), fill=(17, 22, 27, 255)); d.text((36, 80), 'Control fee', font=F(28, 650), fill=(17, 22, 27, 255))
            ws = 46
            while ws > 30 and d.textlength(where, font=F(ws, 800)) > 528: ws -= 2
            d.text((36, 170), where, font=F(ws, 800), fill=(75, 85, 96, 255))
            for i, ln in enumerate(('Date  ' + when, 'No valid ticket shown', 'Inspector ID ' + insp)):   # small print (Mads 21 Dec: real-looking)
                d.text((36, 252 + i * 54), ln, font=F(30, 600), fill=(88, 96, 104, 255))
            if old:
                d.text((36, 430), old, font=F(60, 800), fill=(150, 150, 146, 255)); d.line((30, 466, 250, 466), fill=(224, 73, 61, 255), width=10)
            d.text((36, 500), 'AMOUNT', font=F(30, 800), fill=(75, 85, 96, 255)); d.text((36, 540), amount, font=F(150 if len(amount) <= 7 else 112, 900), fill=(17, 22, 27, 255))
            d.text((36, 760), 'Pay within 14 days', font=F(30, 650), fill=(75, 85, 96, 255))
        lf.png(name, 600, 840, draw)
    # 25-0119 (two Copenhagen Cards, one in the app): fined 5 Sep 2025 at 09:12
    slipimg('slip_cut', 'Metro', '125 kr.', (31, 181, 164), old='750 kr.', when='05.09.2025   09:12'); slipimg('slip_card', 'Metro', '750 kr.', (31, 181, 164), when='05.09.2025   09:12')
    # 2027 fines (Mads yes 22 Dec): Movia 1,000 kr., West Denmark 1,100 kr. from 1 Jan 2027 (Midttrafik/Ritzau 16 Nov 2026)
    slipimg('slip_now', 'Metro', '750 kr.', (31, 181, 164)); slipimg('slip_movia', 'Movia bus', '1,000 kr.', (246, 196, 25), when='02.01.2027   16:07', insp='0388'); slipimg('slip_west', 'Bus · Jutland · Funen', '1,100 kr.', (91, 141, 214), when='04.01.2027   07:52', insp='0215')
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
        for i, ln in enumerate(('Fine: metro', '4 Jan, 18:24', 'Place: Nørreport,', 'platform 2', 'Inspector: 0417')):
            d.text((96, 70 + i * 60 + 6), ln, font=F(42, 600), fill=(30, 50, 110, 255))
    paper('note', 600, 840, note, bg=(252, 250, 236))
    def letter(d, F):
        d.text((40, 40), 'COMPLAINT', font=F(56, 900), fill=(17, 22, 27, 255)); d.text((40, 110), 'To: the company named', font=F(34, 650), fill=(75, 85, 96, 255)); d.text((40, 150), 'on the fine', font=F(34, 650), fill=(75, 85, 96, 255))
        for i, ln in enumerate(('I was given a control fee on', '4 January 2027 on the metro.', 'My ticket was bought before', 'I boarded: the receipt and', 'a screenshot are attached.')):
            d.text((40, 222 + i * 50), ln, font=F(32, 600), fill=(88, 96, 104, 255))
        d.text((40, 520), 'Please put the payment', font=F(36, 800), fill=(17, 22, 27, 255)); d.text((40, 565), 'deadline on hold.', font=F(36, 800), fill=(17, 22, 27, 255))
        for i, ln in enumerate(('Kind regards,', 'A. Traveller', 'Attached: 2 files')):      # short: the stamps need the empty paper to the right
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
            d.text((250, 562), label, font=F(46 if len(label) < 14 else 38, 850), fill=(240, 236, 226, 255), anchor='mm')
        paper(name, 500, 620, dr, bg=(14, 26, 40))
    def i_sig(d, F):
        for i in range(4): d.rectangle((130 + i * 66, 310 - (40 + i * 60), 180 + i * 66, 310), fill=(246, 196, 25, 255) if i == 0 else (60, 72, 82, 255))
    def i_hurry(d, F):
        d.ellipse((150, 76, 350, 276), outline=(246, 196, 25, 255), width=16); d.line((250, 176, 250, 106), fill=(246, 196, 25, 255), width=14); d.line((250, 176, 300, 206), fill=(246, 196, 25, 255), width=14)
        for i in range(3): d.line((80, 116 + i * 50, 130, 116 + i * 50), fill=(150, 170, 178, 255), width=10)
    def i_rules(d, F):
        d.rounded_rectangle((160, 60, 340, 310), 12, fill=(240, 236, 226, 255)); d.text((250, 185), '?', font=F(150, 900), fill=(14, 26, 40, 255), anchor='mm')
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
    P3['valid'] = alpha_plane('st_valid', 0.33, 0.33, 'stamp_valid', emit=0.25); P3['hold'] = alpha_plane('st_hold', 0.42, 0.42, 'stamp_hold', emit=0.25)
    P3['first'] = alpha_plane('st_first', 0.42, 0.42, 'stamp_first', emit=0.25); P3['ok2'] = alpha_plane('st_ok2', 0.42, 0.42, 'stamp_ok', emit=0.25)
    P3['no'] = [alpha_plane('st_no3_%d' % i, 0.4, 0.4, 'stamp_no', emit=0.25) for i in range(3)]
    for k in ('slip_metro', 'slip_movia', 'slip_west'): P3[k] = S('s3_' + k, 'slip_now' if k == 'slip_metro' else k)     # what a fine costs now: dates in 2027 (1,100 kr. only since 1 Jan 2027)
    P3['cut'] = S('s3_cut', 'slip_cut'); P3['fine'] = S('s3_fine', 'slip_card')   # cut: the board's decision (show() can't swap slip_metro -> slip_cut: not one layer family)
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
    """her phone ticket in her right hand: show 0 = held to read (screen to her eyes), 1 = held out for the scanner as people
    do: palm up under the phone, screen up and tilted towards <toward> (the inspector), its top end to him. (Turned round to
    face him the hand was past its range and the elbow twitched.) One kept grip, the phone moves only with the hand."""
    fw = Vector((math.cos(face), math.sin(face), 0)); rt = Vector((math.sin(face), -math.cos(face), 0))
    eye = P['root'].location + Vector((0, 0, hum_en.eye_z(P)))
    rd = eye + fw * hum_en.PH_FW + rt * hum_en.PH_RT - Vector((0, 0, hum_en.PH_DN))
    to = Vector(toward) - eye; to.z = 0; to = to.normalized() if to.length > 1e-4 else fw
    sh = eye + to * 0.38 + rt * 0.06 - Vector((0, 0, 0.42))
    u = eio(clamp(show))
    ph = rd.lerp(sh, u) + Vector((math.sin(t * 1.3) * 0.002, 0, math.sin(t * 1.7 + 1) * 0.002))
    z = (eye - ph).normalized().lerp((Vector((0, 0, 1)) + to * 0.35).normalized(), u)
    phone_state(P, key, None, t)
    hum_en.hold_at(P, ph, ph + z.normalized(), 1.0, top=Vector((0, 0, 1)).lerp(to - Vector((0, 0, 0.2)), u))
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
    lf.pose_train(-NEXT_DOOR if NEW_METRO else 0.0, 1.0 - eio(rm(t, tchk - 3.3, tchk - 2.6)))          # the doors close behind him (the new train: they meet in the middle of its rear car, not in the way through to the next)
    # the others: background, each their own stance; one glances up as he passes, one hand tightens
    OTH = [(PW[1], (-3.3, -1.95), 0.35), (PW[2], (-4.35, -1.55), 0.1), (PW[3], (-5.3, -2.0), 0.45)]
    if NEW_METRO: OTH = [(PW[1], (-5.3, -1.85), 0.35), (PW[2], (-4.3, -1.5), 0.1), (PW[3], (-6.2, -1.2), 0.45)]       # (he stood right behind the inspector, two heads in one)
    for i, (P, (x, y), f) in enumerate(OTH):
        b, tl_ = idle(t, i + 1); kit.pose_pawn(P, ls(x, y, 0.06), face=f, bob=max(0, b), tilt=tl_)
    # the inspector: one walk, then he turns to her (0.9 s, not a snap)
    L_in = sum((Vector(b) - Vector(a)).length for a, b in zip(INSP_IN, INSP_IN[1:]))
    w = lf.walk(t, tchk - 0.8 - (L_in / 1.0 + 0.25) - (0.8 if hum_en.AE else 0.0), [tuple(ls(*p)) for p in INSP_IN], speed=1.0, face1=2.15 if hum_en.AE else None)   # calm pace, arrives 0.8 s before 'check'; at the cut he is stepping in
    hp = ls(HER_CAR[0], HER_CAR[1], 0.06)
    f_to_her = face_to(w['loc'], hp) + 0.15       # squared up a little left of her: her phone comes out on his scanner (right) side
    if t > w['t1'] - 0.3: w['face'] = lf.ang_lerp(w['face'], f_to_her, eio(rm(t, w['t1'] - 0.3, w['t1'] + 0.9)))
    w['path'] = [tuple(ls(*p)[:2]) for p in ((-1.2, 1.9), (0.1, -1.7), (-2.2, -2.0))]     # the performed walk: one line through the door, behind the pole, up to her (act_en)
    lf.pose_walker(I, w)
    i_eye = w['loc'] + Vector((0, 0, hum_en.eye_z(I)))
    # her: reads her phone; looks up as he comes down the aisle, holds the ticket out to him, then back to reading
    hf = lf.ang_lerp(-1.3, face_to(hp, ls(-2.2, -2.0)), eio(rm(t, tchk - 1.8, tchk - 0.9)))   # turns towards him as he arrives (38 deg)
    if hum_en.AE: hf = hum_en.AE.stand(H, hp, -1.3, t, turns=[(tchk - 1.9, face_to(hp, ls(-2.2, -2.0)))])
    else: b, tl_ = idle(t, 0); kit.pose_pawn(H, hp, face=hf, bob=max(0, b), tilt=tl_)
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
INSP_OFF = [(-0.7, 3.75, 0.0), (-1.1, 2.97, 0.0)]       # 1 m from her: at 0.8 m her phone was where his scanner is
OFF_P3 = [(NEXT_DOOR + 0.3, -1.4, 0.06), (NEXT_DOOR, -0.55, 0.06), (NEXT_DOOR, 0.3, 0.0), (NEXT_DOOR + 1.1, 2.4, 0.0), (-1.7, 7.8, 0.0)]   # someone else leaving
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
    w['path'] = [tuple(ls(*HER_OFF[0][:2])[:2]), tuple(ls(*HER_OFF[-1][:2])[:2])]        # performed: one line from the seat aisle through the door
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
    rs = rm(t, tma, tma + 0.75) if hum_en.AE else eio(rm(t, tma + 0.1, tma + 0.6))        # (the performed raise eases by itself: eased twice, the arm shot up in a quarter of a second)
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
    # one small comfort: the slip lands, then on "ticket" the stamp TICKET FOR THIS TRIP. The teal glow now comes from
    # above and beyond the slip at about a fifth of the light on the paper (it was 60 W 0.9 m straight above and washed
    # the paper and the stamp out; a low grazing lamp showed its own reflection at the top of the frame), so the
    # paper stays readable and the stamp is the most saturated spot. The slip sits low and right of centre: the chip
    # "The fine = your ticket..." (top left, 56/150 px) never covers its header.
    env('dark'); tt = Wd(73, 'ticket'); tl = 241.95
    e_drop(P3['slip_metro'], t, tl, DO + Vector((0.1, 0.02, 0.004)), 0.04, frm=(0.25, -0.5, 1.5), dur=0.45)
    # the stamp: the middle of the largest empty circle on the paper (texture 448/418 px, 151 px to the nearest ink and to the
    # edge); its outer ring is 136 px (146 in the squash as it lands), so it clears 18:24, the amount and the right edge
    e_stamp(P3['valid'], t, tt, DO + Vector((0.248, 0.028, 0.012)), 0.06, s=0.868)
    g = eio(rm(t, tt - 0.05, tt + 0.7)); rim = P3['rim']
    rim.location = DO + Vector((0.1, 0.55, 1.1)); rim.rotation_euler = (-0.449, 0, 0)       # aimed at the slip from above and beyond
    rim.data.energy = 15 * g * (0.92 + 0.08 * math.sin(t * 2.2))      # its mirror image in the desk sits right behind the slip: a halo
    e_keys(t, 'in_slip', hits=[tl, tt])

# ------------------------------------------------------------------ crafted paper motion for the desk scenes 241-320 s
# (video-craft 3: drops with weight, a short slide and settle, a small overshoot, arcs, no linear moves, staggered
# entrances, nothing popping in from nothing). Only posing: location, rotation and scale.
PARKED = Vector((0, 0, -100))
def e_drop(o, t, land, p, rz=0.0, frm=(0.2, -0.45, 1.5), dur=0.42, slide=0.035, turn=0.8, settle=0.4, s=1.0):
    """a paper drops onto the desk with weight. It comes in from above the frame on a gravity arc (even sideways
    speed, a fall that speeds up), turning in the air toward its landing pose, meets the desk steeply on `land` (no
    ease into the desk), then slides on a few cm along its travel and settles with a small overshoot (past, back,
    rest) in place and turn. Returns 0..1: how far it has settled (0 in the air)."""
    p = Vector(p); fr = Vector(frm); o.scale = (s, s, 1)
    hv = Vector((-fr.x, -fr.y, 0.0)); hv = hv.normalized() * slide if hv.length > 1e-6 else Vector((0, 0, 0))
    c = p - hv                                          # first contact, short of the resting spot
    t0 = land - dur
    if t < t0: o.location = PARKED; o.rotation_euler = (0, 0, rz); return 0.0
    if t < land:
        u = (t - t0) / dur; w = 1 - eio(u)
        xy = (c + fr).lerp(c, u)                        # even sideways speed: with the fall below, a parabola
        o.location = Vector((xy.x, xy.y, c.z + fr.z * (1 - u * u)))
        o.rotation_euler = (0.42 * w + 0.05 * math.sin(u * 7.0) * w, -0.26 * w, rz + turn * w + 0.025)
        return 0.0
    k = eb(rm(t, land, land + settle))                  # slide on, a hair past the spot, back, rest
    o.location = c.lerp(p, k); o.rotation_euler = (0, 0, rz + 0.025 * (1 - k))
    return rm(t, land, land + settle)

def e_stamp(o, t, at, p, rz=-0.2, h=1.6, dur=0.3, s=1.0):
    """a rubber-stamp mark: it comes straight down from above the frame (the fall speeds up), meets the paper on `at`,
    squashes a little and settles with a small decaying turn; it never pops into the frame"""
    p = Vector(p) + Vector((0, 0, 0.002))
    if t < at - dur: o.location = PARKED; return
    if t < at:
        u = (t - at + dur) / dur
        o.location = p + Vector((0, -0.12 * (1 - u), h * (1 - u * u))); o.scale = (s, s, 1); o.rotation_euler = (0.18 * (1 - eio(u)), 0, rz + 0.12 * (1 - eio(u)))
        return
    v = rm(t, at, at + 0.36); q = s * (1 + 0.07 * math.sin(math.pi * min(1.0, v * 2.2)) * (1 - v))     # the press: a small squash out and back
    o.location = p; o.scale = (q, q, 1); o.rotation_euler = (0, 0, rz - 0.04 * math.sin(v * math.pi * 1.5) * (1 - v))

def e_mark(o, t, at, p, rz=0.0, s=1.0, dur=0.16):
    """a pen mark (the calendar's crosses): drawn in with a quick growth that overshoots a little and a small turn"""
    if t < at: o.location = PARKED; return
    k = eb(rm(t, at, at + dur)); q = s * max(0.001, k)
    o.location = Vector(p); o.scale = (q, q, 1); o.rotation_euler = (0, 0, rz - 0.35 * (1 - min(1.0, k)))

def e_cam(t, a, b, p0, p1, tg0, tg1=None, lens=38, fstop=3.5, focus=None, hits=(), amp=0.012, ease=None):
    """the desk camera: one eased move (smootherstep by default: no kick at either end) from p0 to p1, the aim easing
    with it; the landing jolt is a breath (amp 1.2 cm, it was 6 cm), not a shake"""
    k = (ease or eio5)(rm(t, a, b)); tg = Vector(tg0).lerp(Vector(tg1 if tg1 is not None else tg0), k)
    fc = Vector(focus) if focus is not None else tg
    shoot(DO + Vector(p0).lerp(Vector(p1), k), DO + tg, lens, fstop, DO + fc, t, 0.3, jolt=slam(t, list(hits), amp) if hits else None)

# the desk cameras of these scenes as framings (desk coordinates: camera, aim) at given times. A scene with more than
# two keys is ONE camera shot that eases from key to key; camplan turns it into one oner through the same framings at
# the same times (camplan_segs: a lone shot that moves more than once -> keys at 0, 1/4 .. 4/4 of the shot), so the
# keys sit exactly there. Planned with a projection of every paper's corners (all papers inside the frame, none under
# the overlays: top-left chips 56-950 x 150-215 px, sp_list's list from x 1010).
E_CAM = {
    'in_slip': dict(lens=38, keys=[(241.66, (0.12, -1.4, 1.55), (0.06, 0.06, 0)), (247.2, (0.14, -1.15, 1.3), (0.08, 0.08, 0))]),   # slow push: the fine is your ticket
    'np_remind': dict(lens=38, keys=[(262.75, (-0.45, -1.0, 1.15), (-0.45, 0.05, 0)), (266.217, (-0.4, -1.1, 1.27), (-0.4, 0.05, 0)),
                                    (269.692, (-0.02, -1.45, 1.58), (0.01, 0.01, 0)), (273.167, (0.05, -1.7, 1.85), (0.05, -0.08, 0)),
                                    (276.607, (0.08, -1.9, 2.1), (0.06, -0.1, 0))]),                 # pull back along the pile: the debt grows
    'np_home': dict(lens=34, keys=[(276.64, (-0.75, 2.35, 1.75), (0.32, 0.05, 0.42)), (281.46, (-0.55, 2.5, 1.72), (0.3, 0.05, 0.42))]),  # near-static arc: what we don't know
    'sp_list': dict(lens=36, keys=[(281.467, (0.22, -1.26, 2.13), (0.19, 0.57, 0)), (287.74, (0.22, -1.34, 2.22), (0.19, 0.55, 0)),
                                  (294.013, (0.19, -1.55, 2.15), (0.19, -0.15, 0)), (300.287, (0.2, -2.15, 2.5), (0.2, -0.6, 0)),
                                  (306.56, (0.29, -3.25, 3.25), (0.3, -0.6, 0))]),                   # down the desk with the steps, then all
}
def e_keys(t, name, hits=(), fstop=3.5, focus=None):
    """the scene's camera from E_CAM: eased (smootherstep) from key to key"""
    C = E_CAM[name]; K = C['keys']
    i = max(0, min(len(K) - 2, sum(1 for k in K if t >= k[0]) - 1))
    (ta, pa, ga), (tb, pb, gb) = K[i], K[i + 1]
    e_cam(t, ta, tb, pa, pb, ga, gb, lens=C['lens'], fstop=fstop, focus=focus, hits=hits)


def sh_co_board(t):
    # three fines side by side (2027): metro/trains 750, Movia buses 1,000, buses in Jutland and on Funen 1,100.
    # The camera walks left to right with the voice, then pulls back to all three (one move per hold, eased); the camera
    # path is the one rebuilt and checked on 22 Dec (same keys, same ease); only the landing jolt is softer (1.2 cm).
    # Each slip drops on its number with weight and slides to rest; its label follows on the company's name; a slip
    # that lands makes the ones already down lift their near edge a hair (air under paper).
    env('dark'); t750 = Wd(77, '750'); t1000 = Wd(78, '1,000'); t1100 = Wd(78, '1,100'); tj = Wd(78, 'Jutland')
    q = P3['q']; uin = eb(rm(t, 247.3, 247.85)); uout = eio(rm(t, t750 - 0.6, t750 - 0.15))
    q.location = DO + Vector((0, 0.1, 0.45 + 0.04 * math.sin(t * 2) + 0.18 * uout)); q.rotation_euler = (math.pi / 2, 0, 0.15 * math.sin(t))
    q.scale = (max(uin * (1 - uout), 0.001),) * 3
    lands = []
    for (k, lab, x, land, tl, rz) in (('slip_metro', 'lab_rail', -0.62, t750, Wd(77, 'trains'), 0.06),
                                      ('slip_movia', 'lab_bus', 0.0, t1000, Wd(78, 'Movia'), -0.03),
                                      ('slip_west', 'lab_west', 0.62, t1100, tj, 0.05)):
        o = P3[k]; e_drop(o, t, land, DO + Vector((x, 0.15, 0.004)), rz, frm=(0.18, -0.42, 1.45), s=0.88)
        for l0 in lands:                       # a later slip lands next to it: its near edge lifts a hair and settles
            if t > l0: o.rotation_euler.x += 0.03 * math.exp(-(t - l0) * 7.0) * math.sin((t - l0) * 19.0)
        lands.append(land)
        e_drop(P3[lab], t, tl, DO + Vector((x, -0.38, 0.006)), 0.0, frm=(0.06, -0.3, 1.3), dur=0.4, slide=0.02, turn=0.35, s=0.86)
    hits = [t750, t1000, t1100]
    if t < 251.2: e_cam(t, 247.2, 251.2, (0.0, -1.05, 0.85), (0.0, -0.95, 0.8), (0.0, 0.1, 0.42), lens=40, ease=eio)
    elif t < 256.4: e_cam(t, 251.2, 256.4, (-0.55, -1.45, 1.55), (-0.5, -1.3, 1.45), (-0.5, -0.05, 0), lens=36, hits=hits, ease=eio)
    else: e_cam(t, 256.4, 262.75, (0.3, -1.5, 1.6), (0.05, -1.85, 1.3), (0.08, -0.12, 0), lens=34, hits=hits, ease=eio)   # the bus fines, then back to all three

def sh_np_remind(t):
    # 14 days, then the reminders pile up, then the debt agency: ONE pull back and to the right along the pile (the
    # calendar was cut by the left edge at 268-272 s and sat under the top-left chips at 275 s). The calendar lands on
    # "And if you don't pay?", the days are crossed out one by one from "14" (3 frames apart, a pen stroke each), each
    # envelope drops on its word and lands on the last, the agency's on top.
    env('dark'); t14 = Wd(81, '14'); trem = Wd(82, 'reminders'); tfee = Wd(82, 'fee'); tag = Wd(83, 'Agency'); tfee2 = Wd(83, 'fee')
    cal = P3['cal']; tcal = Wd(80, 'And'); cx0, cy0 = -0.45, 0.05
    e_drop(cal, t, tcal, DO + Vector((cx0, cy0, 0.004)), 0.03, frm=(0.15, -0.45, 1.5), dur=0.45, slide=0.03)
    ca, sa = math.cos(0.03), math.sin(0.03)
    for i, x in enumerate(P3['x']):
        lx = -0.35 + (60 + (i % 7) * 96) / 700 * 0.7; ly = 0.34 - (230 + (i // 7) * 150) / 680 * 0.68      # the day's box on the sheet
        e_mark(x, t, t14 + 0.12 + i * 0.1, DO + Vector((cx0 + lx * ca - ly * sa, cy0 + lx * sa + ly * ca, 0.012)), 0.03 + 0.08 * math.sin(i * 2.3))
    d1 = e_drop(P3['env_rem'], t, trem, DO + Vector((0.42, 0.25, 0.006)), -0.07, frm=(0.2, -0.45, 1.5))
    d2 = e_drop(P3['env_rem2'], t, tfee, DO + Vector((0.5, -0.05, 0.01)), 0.05, frm=(0.25, -0.45, 1.5))
    e_drop(P3['env_debt'], t, tag, DO + Vector((0.6, -0.36, 0.016)), -0.04, frm=(0.3, -0.5, 1.6), dur=0.45, slide=0.03)
    if t > tag and t < tag + 0.6: P3['env_rem2'].rotation_euler.x += 0.025 * math.exp(-(t - tag) * 7.0) * math.sin((t - tag) * 19.0)  # the one under it
    e_keys(t, 'np_remind', hits=[tcal, trem, tfee, tag])

def sh_np_home(t):
    # back home: the camera now looks from beyond the house towards the desk light (before, the blue rim light's
    # reflection drew a hard desk edge across the top of the frame). The house turns slowly, its window glows; the '?'
    # grows in on "know" with a small overshoot and floats; both sit right of centre, clear of the top-left chip.
    env('dark'); tk = Wd(85, 'know')
    h = P3['home']; h.location = DO + Vector((0, 0.1, 0)); h.rotation_euler = (0, 0, 0.35 + math.pi + 0.04 * (t - 276.64))
    q = P3['q']; u = eb(rm(t, tk - 0.3, tk + 0.25)); q.location = DO + Vector((0.0, 0.1, 0.98 + 0.035 * math.sin(t * 2.1)))
    q.rotation_euler = (math.pi / 2, 0, math.pi + 0.12 * math.sin(t * 0.9)); q.scale = (max(u, 0.001) * 0.6,) * 3
    e_keys(t, 'np_home', fstop=4.0, focus=(0.0, 0.1, 0.45))

def sh_sp_list(t):
    # the to-do list (overlay on the right half): the papers lie down the desk like the list itself, step 1 at the
    # back, step 2 in the middle, step 3 in front, all in the left half of the frame (they used to run under the
    # overlay and off the left edge). The camera travels down the desk with the steps and ends pulled back on all
    # of them for step 4. Every paper drops on its word; the stamp lands on the request to put the deadline on hold.
    tf = Wd(87, 'fine'); tw = Wd(88, 'write'); tcpl = Wd(89, 'complain'); th = Wd(90, 'hold')
    tr = Wd(92, 'receipt'); tsc = Wd(92, 'screenshots'); tph = Wd(92, 'photo'); tlog = Wd(94, 'logs')
    if t < 306.6:
        env('dark')
        e_drop(P3['slip_metro'], t, tf, DO + Vector((-0.72, 0.55, 0.004)), 0.07, frm=(0.2, -0.5, 2.2), dur=0.5)
        e_drop(P3['note'], t, tw, DO + Vector((-0.08, 0.52, 0.006)), -0.05, frm=(0.25, -0.5, 2.2), dur=0.5)
        e_drop(P3['letter'], t, tcpl, DO + Vector((-0.38, -0.22, 0.008)), 0.04, frm=(0.3, -0.55, 2.2), dur=0.5)
        e_stamp(P3['hold'], t, th, on_paper(456, 700, -0.38, -0.22, 0.04, z=0.018), 0.2, h=2.2, dur=0.36, s=0.62)
        for o, land, p, rz in ((P2['c_receipt'], tr, (-0.82, -0.92, 0.012), 0.14), (P2['c_shot'], tsc, (-0.4, -0.96, 0.016), -0.06),
                               (P3['card_err'], tph, (0.02, -0.9, 0.02), 0.09)):
            e_drop(o, t, land, DO + Vector(p), rz, frm=(0.25, -0.5, 2.4), dur=0.5, slide=0.025, s=0.62)
        e_keys(t, 'sp_list', hits=[tf, tw, tcpl, th, tr, tsc, tph])
    else:              # the companies have the logs: the machine remembers every print
        station_env(); lf.pose_machine(t, [1] * 5, taken=[1], light_k=0.4)
        n = 5 if t > tlog + 0.6 else sum(1 for i in range(5) if t >= 306.7 + i * 0.25); lf.set_image(lf.MC['scr_mat'], SETS['t2']['log%d' % n])
        sc = mw(hum_en.remap('scr', (0, 0.31, 1.36))); k = eio(rm(t, 306.6, 310.49)); shoot(mw(hum_en.remap('scr', (0.15 - 0.05 * k, 2.2 - 0.2 * k, 1.45))), mw(hum_en.remap('scr', (-0.22, 0.31, 1.33))), 40, 2.8 / hum_en.mk('scr'), sc, t, 0.25)   # log on the left, the list overlay on the right

def bus_green_seats():
    """the reader close-up (wk_kinds) still stands in the kit's small bus set, whose seats are plain blue (the metro's colour here); the bus
    of every other shot has green cloth. Only out of focus behind the reader, so the cloth's mean colour is enough"""
    if 'seat_green' in bpy.data.materials: return
    g = None
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith(('seat', 'cab_seat')): continue
        q = o
        while q.parent: q = q.parent
        if q is not SETS['bin']['shake'] and SETS['bin']['shake'] not in _parents(o): continue
        for sl in o.material_slots:
            if sl.material is None or not sl.material.name.startswith(('seat', 'bus_seat')): continue
            if g is None:
                g = sl.material.copy(); g.name = 'seat_green'; nt = g.node_tree; b = nt.nodes['Principled BSDF'].inputs['Base Color']
                for l in list(b.links): nt.links.remove(l)
                b.default_value = tuple(kit.srgb('#33594f'))[:3] + (1.0,)
            sl.link = 'OBJECT'; sl.material = g
    print('SEATS green:', g is not None)

def _parents(o):
    r = []
    while o.parent: o = o.parent; r.append(o)
    return r

def sh_wk_kinds(t):
    # which cases get somewhere: the phone with the valid ticket drops in on "cases" (it popped in at 310.9 s), the receipt drops
    # on "valid", ACCEPTED lands on "prove". The camera is the same push as before (softer landing jolt).
    tp = Wd(97, 'prove'); tfail = Wd(98, 'failed'); tv = Wd(97, 'valid')
    if t < 316.65:
        env('dark')
        e_drop(P2['phA'], t, Wd(95, 'cases'), DO + Vector((-0.3, 0.05, 0.004)), 0.1, frm=(0.15, -0.4, 1.4), dur=0.42, slide=0.02, turn=0.5)
        show(P2['phA_s'], 'ph_ticket')
        e_drop(P2['c_receipt'], t, tv, DO + Vector((0.3, 0.05, 0.006)), -0.08, frm=(0.25, -0.45, 1.4), s=0.75)
        e_stamp(P3['ok2'], t, tp, on_paper(414, 636, 0.3, 0.05, -0.08, 0.75, z=0.016), 0.15, s=0.64)
        e_cam(t, 310.49, 316.65, (0.0, -1.35, 1.3), (0.0, -1.15, 1.15), (0.0, 0.05, 0), lens=36, hits=[tv, tp], ease=eio)
    else:              # equipment that failed: the reader says error
        env('inside'); bus_green_seats(); I = SETS['bin']; key = 'fejl' if t > tfail - 0.15 else 'idle'
        if not hum_en.reader_show(I, 'A', key): show(I['sA'], 'reader.' + key)
        scr = BO + hum_en.remap('rd', (-0.775, -0.75, 1.695)); k = eio(rm(t, 316.65, 320.39))
        shoot(BO + hum_en.remap('rd', (-0.1 - 0.12 * k, -1.05 + 0.08 * k, 1.78)), scr, 50, 2.4 / hum_en.mk('rd'), scr, t, 0.25)

# ...... F-ending (swarm 22 Dec 2026): the complaint desk and the ending. Desk sheets are laid, not dropped: they
# glide in on a soft arc, fall the last bit (falls faster than it rises), land flat, slide on a centimetre and settle
# with one small turn past their angle (video-craft 3.3-3.6). No camera jolts on the desk: paper doesn't shake a camera.
def _lay(o, t, land, p, rz=0.0, frm=(0.2, -0.32, 0.5), tilt=(0.3, -0.2), spin=0.4, dur=0.5, slide=0.22):
    a = land - dur
    if t < a: o.location = Vector((0, 0, -100)); return
    h = eo(rm(t, a, land + slide))                  # across the desk: in fast, slowing, still moving a little at the touch
    u = rm(t, a, land); v = u * u                   # down: accelerating onto the desk
    o.location = Vector(p) + Vector((frm[0] * (1 - h), frm[1] * (1 - h), frm[2] * (1 - v)))
    k = 1 - eio(u); w = max(0.0, t - land)
    settle = -0.03 * math.exp(-w * 6.0) * math.sin(w * 14.0) if t > land else 0.0     # 2.2 Hz, gone in ~0.6 s
    o.rotation_euler = (tilt[0] * k, tilt[1] * k, rz + spin * (1 - h) + settle)

def _coin(c, t, land, p, h=0.55, dur=0.34, seed=0.0, amp=0.1):
    """a coin drops (gravity) a little tilted, hops once, then wobbles flat on its rim like a real coin (3.3 Hz, decaying)"""
    a = land - dur
    if t < a: c.location = Vector((0, 0, -100)); return
    u = rm(t, a, land); w = max(0.0, t - land)
    z = h * (1 - u * u) if t <= land else (0.005 * math.sin(math.pi * w / 0.12) if w < 0.12 else 0.0)
    A = amp * math.exp(-w * 9.0); ph = w * 21.0 + seed
    c.location = Vector(p) + Vector((0, 0, z + 0.08 * math.sin(A)))            # it rests on its rim: never into what it lands on
    c.rotation_euler = (A * math.cos(ph), A * math.sin(ph), seed)

def sh_wk_card(t):
    tf = Wd(100, 'fine'); t750 = Wd(100, '750'); tcut = Wd(101, 'cut'); t125 = Wd(101, '125'); tonly = Wd(99, 'only')
    if t < 326.21:     # two cards in one order, only one in the app
        station_env(); lf.pose_train(0, 0); P = PW[0]; who = ls(-1.2, 1.9); f = -math.pi / 2 + 0.5; kit.pose_pawn(P, who, face=f)
        b, tl_ = idle(t, 2); kit.pose_pawn(PW[1], ls(-0.35, 2.35), face=f - 0.3, bob=max(0, b), tilt=tl_)
        eye, tg, ph = lf.pose_close_phone(who, f, 1.0, t, 'cards1')
        ots(eye, tg, ph, t, tonly - 1.1, tonly + 0.5, amt=0.6)        # a slow push onto the app as she says "only one": this matters
    elif t < 328.5:    # on the way to get help, they are checked
        station_env(); lf.pose_train(0, 0); face_fill(110, (-1.73, 0.94, 3.0), (0.74, 3.95, 1.45))
        for i, P in enumerate(PW[:2]):
            walker(P, t, (324.9 if hum_en.AE else 326.2) + i * 0.15, [tuple(ls(-4.0 + i * 0.3, 2.3 + i * 0.85)), tuple(ls(0.2 + i * 0.3, 2.3 + i * 0.85))], speed=1.25, face1=0.0)     # 0.9 m apart (0.72 overlapped)
        stand(F['insp'], ls(1.3, 2.6), math.pi, t, 3)
        shoot(arc(t, 326.21, 328.5, ls(-1.0, 0.2, 1.4), ls(-0.4, 0.25, 1.4)), ls(0.2, 2.6, 1.0), 28, 4.0, ls(0.3, 2.6, 1.0), t, 0.4)
    else:              # the 750 fine is laid down; the board's decision (the same fine, cut to 125) lands on top of it
        # right of centre, 90 %, the camera a little further back: the slips stay whole in frame and clear of the chip
        # top left (the old framing put the chip's text over the slip's top corner and cut the slip at the bottom)
        env('dark')
        for o in (P3['fine'], P3['cut']): o.scale = (0.9, 0.9, 1)
        _lay(P3['fine'], t, t750, DO + Vector((0.25, 0.02, 0.004)), 0.07)
        _lay(P3['cut'], t, t125 - 0.12, DO + Vector((0.33, -0.05, 0.011)), -0.05, frm=(0.32, 0.2, 0.42), tilt=(-0.25, 0.2), spin=-0.35)
        desk_cam(t, 328.5, 332.93, (0.15, -1.7, 1.7), (0.15, -1.5, 1.5), (0.1, 0.1, 0))

def sh_wk_never(t):
    env('dark'); words = [Wd(102, 'bad'), Wd(102, 'hurry'), Wd(102, 'knowing')]
    for i, k in enumerate(('why_signal', 'why_hurry', 'why_rules')):
        x = -0.55 + i * 0.55; _lay(P3[k], t, 333.3 + i * 0.16, DO + Vector((x, 0.0, 0.004)), 0.05 * (i - 1), frm=(0.12, -0.3, 0.45), spin=0.25)
        stamp_on(P3['no'][i], t, words[i] + 0.3, on_paper(250, 368, x, 0.0, 0.05 * (i - 1), W=500, H=620, k=1190.5), 0.2 - 0.12 * i, size=0.7, lift=0.002)     # between the picture and its name
    desk_cam(t, 332.93, 340.14, (0.0, -1.5, 1.6), (0.0, -1.3, 1.4), (0.0, 0.0, 0), lens=34)

def sh_od_first(t):
    env('dark'); t39 = Wd(104, '39'); tch = Wd(107, 'chances')
    if t < 342.8:      # the first complaint is the one that counts
        _lay(P3['letter'], t, 340.5, DO + Vector((0, 0, 0.004)), 0.04); stamp_on(P3['first'], t, Wd(103, 'is'), on_paper(456, 700, 0.0, 0.0, 0.04), 0.15, size=0.62, lift=0.002)
        desk_cam(t, 340.14, 342.8, (0.05, -1.2, 1.45), (0.05, -1.05, 1.3), (0, 0, 0))
        return
    # the numbers come as one meter at a time in the overlay (never side by side: they measure different things);
    # underneath, a calm desk of complaint letters, some answered with a stamp
    L = [P3['letter'], P3['letter2'], P2['c_receipt'], P3['note']]
    spots = [(-0.55, 0.15, 0.08), (0.1, 0.05, -0.06), (0.62, 0.2, 0.12), (-0.1, -0.5, -0.1)]
    for i, o in enumerate(L):
        x, y, rz = spots[i]; o.location = DO + Vector((x, y, 0.004 + 0.003 * i)); o.rotation_euler = (0, 0, rz)
    stamp_on(P3['ok2'], t, t39 - 0.2, on_paper(414, 636, 0.62, 0.2, 0.12, z=0.02), 0.15, size=0.85, lift=0.002)     # on the receipt's empty half, not across the letter's text
    q = P3['q']; u = eb(rm(t, tch - 0.6, tch)); q.location = DO + Vector((0, 0.1, 0.55 + 0.03 * math.sin(t * 2))); q.rotation_euler = (math.pi / 2 - 0.3, 0, 0); q.scale = (max(u, 0.001) * 0.6,) * 3
    k = eio(rm(t, 342.8, 362.18))
    shoot(DO + Vector((0.9 - 1.6 * k, -1.9 + 0.2 * k, 1.1 + 0.3 * k)), DO + Vector((0.1 - 0.2 * k, 0.0, 0.1)), 34, 2.8, DO + Vector((0, 0, 0)), t, 0.3)

def sh_od_board(t):
    # F-ending: the two steps sit at +-0.55 m (at +-0.7 the chips ran off both frame edges until 366.5, measured through
    # the plan camera), and the coins stay clear of the "160 kr." chip (bottom left): paid in by the board, back to you
    env('dark'); tco = Wd(108, 'company'); tbd = Wd(108, 'board'); t160 = Wd(109, '160'); tbk = Wd(109, 'back')
    _lay(P3['lab_company'], t, 362.55, DO + Vector((-0.55, -0.45, 0.004)), 0.0, spin=0.2)
    _lay(P3['lab_board'], t, tbd - 0.45, DO + Vector((0.55, -0.45, 0.004)), 0.0, frm=(-0.2, -0.32, 0.5), spin=-0.2)
    L = P3['letter']; L.scale = (0.7, 0.7, 1)
    fa, fb = tbd - 0.75, tbd + 0.05            # the letter is lifted, carried over in an arc, banking, and set down by the board
    if t < fa: _lay(L, t, tco, DO + Vector((-0.55, 0.1, 0.006)), 0.05)
    else:
        u = eio(rm(t, fa, fb)); w = max(0.0, t - fb)
        L.location = DO + Vector((-0.55 + 1.1 * u, 0.1 + 0.05 * math.sin(u * math.pi), 0.006 + 0.28 * math.sin(u * math.pi)))
        settle = -0.03 * math.exp(-w * 6.0) * math.sin(w * 14.0) if t > fb else 0.0
        L.rotation_euler = (0.0, -0.22 * math.sin(u * math.pi), 0.05 - 0.1 * u + settle)
    # 160 kr.: four coins drop one by one onto a stack by the board, each wobbling flat before the next lands (0.25 s apart,
    # so no coin is still tilted when one lands on it); "back if you win": they hop off the top one at a time and restack
    # in front of you (the top coin first: nothing passes through the stack)
    home = DO + Vector((0.55, -0.85, 0.011)); back = DO + Vector((0.05, -1.3, 0.011)); hz = 0.022
    for i, c in enumerate(P3['coins']):
        n = 3 - i                              # leaving order: top first
        g = eio(rm(t, tbk - 0.15 + n * 0.15, tbk + 0.4 + n * 0.15))
        if g <= 0: _coin(c, t, t160 + i * 0.25, home + Vector((0.004 * i, -0.003 * i, i * hz)), h=0.55, seed=i * 1.7, amp=0.07 if i else 0.11)
        else:
            a_ = home + Vector((0.004 * i, -0.003 * i, i * hz)); b_ = back + Vector((-0.003 * n, 0.004 * n, n * hz))
            c.location = a_.lerp(b_, g) + Vector((0, 0, (0.08 + 0.022 * i) * math.sin(g * math.pi))); c.rotation_euler = (0, 0, i * 1.7)
    if t < 366.9: desk_cam(t, 362.18, 366.9, (0.0, -1.7, 1.5), (0.0, -1.55, 1.4), (0.0, -0.2, 0), lens=34)
    else: desk_cam(t, 366.9, 372.12, (0.15, -2.55, 1.95), (0.0, -2.4, 1.85), (0.05, -0.6, 0), lens=34)

def sh_od_field(t):
    env('dark'); G = SETS['field']; Fd = G['all']; t5 = Wd(110, '6'); t216 = Wd(110, '299')
    lit = light_wave(Fd, t5 - 0.2, 0.4, keys=SETS['k6'], seed=5) if t >= t5 - 0.3 else {}
    pose_field(Fd, t, lit); G['flash'].data.energy = 9000 * pulse(t, [t5, t216])
    k = eio(rm(t, 372.12, 378.3))
    # a calm push (no jolt: "be realistic"), aimed a little left so all six won cases stay in frame and clear of the
    # "6 of 299" number top left (the push to (-4, -5.5, 3.8) lost the left one off the edge from 375.5 s; projected)
    shoot(CO + Vector((-7 + 2 * k, -7 + 1.0 * k, 5.0 - 0.8 * k)), CO + Vector((-0.5, 6, 0.4)), 30, 5.0, CO + Vector((0, 6, 0)), t, 0.4)

# the ending is one camera move from her phone to the empty platform (camplan _end_board), so su_plat and su_end pose
# the same five people with the same code: nobody pops in or turns at the 384.81 shot change (they were parked in
# su_plat and stood up facing the door in su_end; her phone and arm vanished on that frame)
END_START = [(-1.2, 1.9), (-2.0, 2.7), (-0.4, 2.6), (-2.6, 3.3), (-1.5, 3.6)]
END_ACT_T0 = {0: 385.1, 2: 385.7, 1: 386.4, 4: 387.9, 3: 388.7}      # with performed walks: one after another through the door
END_SPOT = {1: 0.4}         # m further along the car: he stood where the next one has to turn
END_TURN = [0.0, 0.25, -0.2, 0.3, -0.15]                          # waiting: roughly towards the door, nobody the same
END_FACE1 = [math.pi / 2 + 0.3, math.pi / 2 - 0.25, math.pi / 2 + 0.15, math.pi / 2 - 0.4, math.pi / 2 + 0.35]   # on board
END_LOOK = [None, (379.0, 0.06), (379.9, 0.1), (382.7, 0.04), (380.5, 0.12)]    # when each one turns to watch the door come in, head pitch
HER_F = -math.pi / 2 + 0.5
END_GO = 394.4         # the train leaves: doors shut 393.0-393.8 (everyone is past the door by 391.0, a 2D walk check); its tail is out of the last frame by ~399.7: the empty platform holds ~3 s
def _train_x(t):
    if t < 382.4:      # brakes in to a soft stop (speed and braking both fade to zero: no jerk at the stop)
        return -22.0 * (1 - rm(t, 378.3, 382.4)) ** 2.5
    s = max(0.0, t - END_GO); A = 1.4    # pulls away: the push builds over the first second, then a steady 1.4 m/s2
    return A * s ** 3 / 6 if s < 1 else A * (1 / 6 + (s - 1) / 2 + (s - 1) ** 2 / 2)

def _end_people(t):
    import human, face as face_
    tc = Wd(111, 'check'); tw = Wd(111, 'worked'); xo = _train_x(t); door = ls(xo, -0.25, 1.45)
    out = None
    for i, P in enumerate(PW):
        t0, spot = END_BOARD[i]; st = END_START[i]
        if hum_en.AE: t0 = END_ACT_T0[i]; spot = (spot[0] + END_SPOT.get(i, 0.0),) + tuple(spot[1:])
        f0 = HER_F if i == 0 else face_to(st, (0.0, -0.25)) + END_TURN[i]
        w = lf.walk(t, t0, board_metro(st, 0.0, spot, aisle=True), speed=1.2, face0=f0, face1=END_FACE1[i])
        if i == 0: w['kw'] = dict(head=True)
        if w['k'] >= 1: w['loc'] = w['loc'] + Vector((xo, 0, 0))     # on board: they leave with the train
        lf.pose_walker(P, w)
        fade = 1 - eio(rm(t, t0 - 0.1, t0 + 0.5))                     # the walk's own straight-ahead look takes over
        if i == 0:     # she checks in, waits for the confirmation, then walks on with the phone lowered, looking up
            scr = 'checkin_m' if t < tc + 0.25 else ('wait' if t < tw - 0.15 else 'ok')
            up = 1.0 - 0.85 * eio(rm(t, t0 - 0.25, t0 + 0.9))
            out = lf.pose_close_phone(w['loc'], w['face'], up, t, scr, press=rm(t, tc - 0.25, tc + 0.6), low=True)
            g = eio(rm(t, t0 - 0.25, t0 + 0.6))
            if g > 0:
                fw = Vector((math.cos(w['face']), math.sin(w['face']), 0))
                human.look(P, math.radians(28 - 20 * g), 0.0); bpy.context.view_layer.update()
                face_.life(P, t, look_at=(w['loc'] + fw * 3.0 + Vector((0, 0, 1.4))) if g > 0.5 else P['ph'].matrix_world.translation.copy(), reading=g < 0.5)
        elif fade > 0:  # waiting: each one turns their head to the door as the train comes in (at their own moment)
            ta, pit = END_LOOK[i]; k0 = eio(rm(t, ta, ta + 0.9)); k = k0 * fade
            loc = w['loc']; a = math.atan2(door.y - loc.y, door.x - loc.x) - w['face']; a = (a + math.pi) % (2 * math.pi) - math.pi
            human.look(P, pit * (0.4 + 0.6 * k0) * fade, max(-1.0, min(1.0, a)) * k); bpy.context.view_layer.update()
            if k > 0.25: face_.life(P, t, look_at=door)
    return out

def sh_su_plat(t):
    station_env(); tc = Wd(111, 'check')
    lf.pose_train(_train_x(t), eio(rm(t, 382.6, 383.3)))
    eye, tg, ph = _end_people(t); ots(eye, tg, ph, t, 378.6, tc, amt=0.85)

def sh_su_end(t):
    station_env(); lf.pose_train(_train_x(t), 1.0 - rm(t, END_GO - 1.4, END_GO - 0.6))
    _end_people(t)
    # the last framing (camplan's end key): the empty platform where they stood, the edge line leading in and the ticket
    # machine where the film began on the right; the train slides out to the left (it used to end on the bare track)
    k = eio(rm(t, 384.81, 403.0))
    shoot(ls(5.2 - 0.4 * k, 2.7 + 0.9 * k, 1.6 + 1.6 * k), ls(-0.8 - 0.4 * k, 0.4 + 1.4 * k, 1.0 - 0.1 * k), 26, 5.0, ls(-0.8, 1.2 + 0.6 * k, 1.0), t, 0.4)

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

LAST_SID = [None, -9.0]
def _pose(scene):
    t = scene.frame_current / kit.FPS + scene.frame_subframe / kit.FPS
    sid = kit.shot_at(lkit.TL['shot_list'], t)[0]
    park(); show_phone_parts(F['you'], True); show_phone_parts(F['tour'], True); lf.PH['arm'].data.materials[0] = M['skinhand']
    fn = SHOT_FN.get(sid) or SHOT_FN2.get(sid) or SHOT_FN3.get(sid)
    arms_en.before(hum_en.HUM)
    if fn:
        # a figure that goes from a captured performance back to the kit's own pose (a cut, or a render that starts here)
        # is posed twice: the kit's wrist search leans on the arm of the frame before, once
        figs = [q for q in list(F.values()) + PW if hum_en.is_h(q)] if hum_en.AE else []; was = [q.get('act') is not None for q in figs]
        hum_en.HUSH = cut = bool(figs) and (LAST_SID[0] != sid or abs(t - LAST_SID[1]) > 0.2)      # also the first frame of a render: people and props are still parked far below, and whoever looks at them looks down there
        fn(t); hum_en.HUSH = False
        if cut: bpy.context.view_layer.update()
        if cut or any(a and q.get('act') is None for a, q in zip(was, figs)): fn(t)
        LAST_SID[:] = [sid, t]
        arms_en.after(sid, t, hum_en.HUM)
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
    import planes; planes.apart()      # parts in one plane flicker: a millimetre between them
    return r

import jitter      # puts the repaired frames of steady.json on top of the pose (media main: pipeline3d/humans/JITTER.md)
pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id'))
run_long(build_en, pose, RENDERS, HERE)
