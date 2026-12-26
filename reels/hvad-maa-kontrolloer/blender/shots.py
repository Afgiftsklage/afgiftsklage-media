# reels/hvad-maa-kontrolloer/blender/shots.py: Reel "Hvad må en kontrollør?" (script A, Mads yes 22 Dec 2026) as Blender
# plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, real people from pipeline3d/humans, the GLB
# bus with the modelled seats (seats=1), real machines from pipeline3d/props).
# The case picture (Ankenævnet 25-0340): a Midttrafik bus, line 100, June 2025. A man steps on, his card can't check in
# (balance 20 kr., minimum 25), an inspector is already on board and walks up to him. The inspector's own words in the
# decision: if he doesn't say who he is, "så bliver jeg nødt til at skal have fat i politiet". 1.000 kr., upheld.
# ONE PICTURE: the inspector's handheld terminal with the empty name field. Frame one: the terminal in front of the man;
# it is the reader's reason (the flashback), it carries the four rules alone in the empty bus, the amount lands on it,
# the same amount lies on the table as a letter, and it waits with the empty field in front of the uncle (the loop).
# NEVER in this Reel (no clear source, see README): anyone held back, a blocked door, a hand on an arm, walking away,
# police in the picture. The ID card, the CPR search and the photo are RULES (the empty bus), never events of the case.
# The clock: ../remotion/src/timeline.json (tools/timeline.py, from the edited voice vo/vo.json). Remotion draws the
# captions, cards and end card on top of the plate.
# CAMERA (pipeline3d/blender/CAMERA.md): one move per shot, a cut only for a new place or time, no whip.
#   ~/bpyenv/bin/python shots.py -- camcheck                        (no render)
#   ~/bpyenv/bin/python shots.py -- still 25 8 hook@1.0 rules@14     (cloud test stills, CPU Cycles)
#   ~/bpyenv/bin/python shots.py -- check 10 1 all                   (hands vs what they hold, joint ranges)
#   blender -b --python shots.py -- seqmb 100 256 all                (PC final)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'blender'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props'))
import subs; subs.load()      # motion blur steps counted from what the picture shows (see subs.py); before lkit is imported
from lkit import *
import lkit, cam
import human, props, limits, face
from mathutils import Matrix, Quaternion
human.CUFFS = True
import cabin
cabin.NO_HANDLE = {(2.85, -0.52)}                       # the grab loop that sat in front of the terminal in the argue shot (cabin rows are in the GLB's x: bus-local x + 1.295)                                      # skin inside the cuffs (main 3633968): no black gap between sleeve and wrist
# steady fingers (as Reel 22): each grip fitted once, no re-fit on every sub-frame; eyes, blinks and the standing sway stay alive
STEADY = os.environ.get('HMK_STEADY', '1') == '1'
if STEADY: human.ALIVE = 0.0
if os.environ.get('AFK_ALIVE'): human.ALIVE = float(os.environ['AFK_ALIVE'])
HERE = _D
human.GRIP_FILE = os.path.join(HERE, 'grips.json')     # one kept grip per hold (HUMANS.md): fitted once, committed, the same on every machine and frame
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1, seats=1).items(): kit.K.setdefault(k_, v_)

# ---------- the clock ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
C = _T['cues']
DUR = _T['duration']
SEGT = [(s['id'], s['start'], s['end']) for s in _T['shots']]
SPAN = {sid: (a, b) for sid, a, b in SEGT}
_LS = {l['key']: l['start'] for l in _T['lines']}
_LE = {l['key']: l['end'] for l in _T['lines']}
TL.update(_T)
TL['shot_list'] = SEGT
TL['layout'] = {s: 'reel' for s, a, b in SEGT}
kit.configure(dur=DUR, workdir=HERE, seed=31)
tex_dir(os.path.join(HERE, 'tex'))
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in SEGT}
_SEGJ = {'fps': FPS, 'frames': int(round(DUR * FPS)), 'segments': [[sid, int(round(a * FPS)), int(round(b * FPS))] for sid, a, b in SEGT]}
try:
    _p = os.path.join(HERE, 'segments.json')
    if not os.path.exists(_p) or json.load(open(_p)) != _SEGJ: json.dump(_SEGJ, open(_p, 'w'), indent=1)
except Exception: pass
PLACE = {'hook': 'aisle', 'reader': 'reader', 'rules': 'rules', 'argue': 'aisle', 'table': 'table', 'uncle': 'aisle'}

# ---------- places (bus-local; the bus stands with its root at x = 0) ----------
BY = kit.LANE_Y
def bl(x, y, z): return Vector((x, BY + y, z))
def W(x, y, z): return (x, BY + y, z)
FLOOR = 0.40                                            # cabin floor (GLB)
CUSH = FLOOR + 0.49                                     # seat cushion top (cabin.py)
RD_POLE, RD_Z = 0.07, 1.25
READER = (2.30, -0.62)                                  # the reader on its pole just behind the front door, screen to the front
_PRD = [float(x_) for x_ in os.environ.get('HMK_PRD', '0.52,0.40').split(',')]   # layout tests only: HMK_PRD="dx,dy" from the reader
P_RD = bl(READER[0] + _PRD[0], READER[1] + _PRD[1], FLOOR)    # half a step from the reader, on the aisle side: where he taps (25 Dec: 22 cm further off than before, see the tap)
P_MAN = bl(2.45, -0.06, FLOOR)                          # where he stands when the inspector has walked up: a step into the aisle
FACE_RD = math.atan2(READER[1] - (P_RD.y - BY), READER[0] - P_RD.x)
P_INSP = bl(1.12, 0.06, FLOOR)                          # the inspector in the aisle, facing the front: 1.4 m from him, they stand apart
P_INSP_FAR = bl(-0.95, -0.08, FLOOR)                     # where he stands during the flashback (already on board)
FACE_FRONT = 0.0; FACE_REAR = math.radians(180)
def face_to(a, b): d = Vector(b) - Vector(a); return math.atan2(d.y, d.x)
TINY = (1e-4, 1e-4, 1e-4)
FIGS = []; lkit.FIGURES = FIGS
def pulse_(t, t0, w=0.5): return math.sin(math.pi * rm(t, t0, t0 + w)) if t0 <= t <= t0 + w else 0.0
def tq(t):
    """the time of the whole frame that t belongs to. Every screen picks its image by this time. 26 Dec 2026: six image
    changes fell inside a frame's shutter (the fee at 26.136 s = frame 784.08, 'ring' at 600.15 ...), so the blur's
    sub-renders of that one frame showed two screens on top of each other. Now a screen changes between two frames"""
    return math.floor(t * FPS + 1e-4) / FPS
def blink(t, hz=0.94): return (tq(t) * hz) % 1.0 < 0.5      # the cursor: 0.53 s on, 0.53 s off

# the rules place: the same bus, empty; the terminal floats in the aisle
RO = bl(*[float(x) for x in os.environ.get('HMK_RO', '-1.60,-0.27').split(',')], 1.46)   # the terminal's spot (aisle, mid bus), the camera looks to the rear (HMK_RO: layout tests)
# the table place: far from the street (nothing of the city shows)
TO = Vector((0.0, 400.0, 0.0)); TAB_Z = 0.74

def alpha_mat(key, strength=1.0):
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
def paper_sheet(name, w, h, key, strength=0.25, curl=7.0, cuts=8):
    """printed paper: 0.2 mm thick, a slight curl, rough, a faint emission only (Mads 21 Dec 2026: flat slips looked weird)"""
    o = img_plane(name, w, h, key, None, (0, 0, -100), (0, 0, 0), strength=strength)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    sd = o.modifiers.new('curl', 'SIMPLE_DEFORM'); sd.deform_method = 'BEND'; sd.deform_axis = 'X'; sd.angle = math.radians(curl)
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.0004; so.offset = -1.0
    m = o.material_slots[0].material; b = m.node_tree.nodes.get('Principled BSDF'); nt = m.node_tree
    b.inputs['Roughness'].default_value = 0.82
    try: b.inputs['Specular IOR Level'].default_value = 0.35
    except Exception: pass
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0
    bmp = nt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.08
    nt.links.new(nz.outputs['Fac'], bmp.inputs['Height']); nt.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
    del o['tex']; del o['ts']
    return o

def glass_tint():
    """Reel 22: the bus glass lets ~55-60 % through, so a window reads as a window, not a mirror"""
    m = bpy.data.materials.get('bus_glass')
    if m is None or not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = (0.55, 0.6, 0.6, 1)

def hum(name, char, tints=None):
    P = human.build(name, char, 'real', tints or {}); human.tune_poles(P)
    human.fill_neck(P)      # skin inside the collar: without it the open shirt collar of the man and the uncle shows a black band with a ragged edge (seen in cloud stills, 23 Dec 2026)
    FIGS.append(P); return P
def term_screen(name, root, strength=1.25):
    """this Reel's terminal screens on a props.scanner: one plane per picture over the model's own screen (hidden)"""
    w, L, t = props.SCANNER
    return img_plane(name, w * 0.70, L * 0.42, 'term.n0c1', root, (0, L * 0.05, t * 0.41 + 0.0026), (0, 0, 0), strength=strength)

# ---------- build ----------
def build(ids, mblur):
    LOG['sets'] = ['street', 'bus', 'table']
    base16(mblur)
    import look
    S['props'] = []
    S['bus'] = build_bus('Bus')
    body = S['bus']['body']
    glass_tint()
    if S['bus'].get('parts', {}).get('driver') is not None:
        S['bus']['parts']['driver'].hide_render = True; S['bus']['parts']['driver'].hide_viewport = True
    # the card reader on its yellow grab pole by the front door (pipeline3d/props), with this Reel's two screens
    R = props.pole_reader((READER[0] - RD_POLE, READER[1], FLOOR), 0.0, z=RD_Z, name='rd'); S['reader'] = R
    R['root'].parent = body; R['root'].location = (READER[0] - RD_POLE, READER[1], FLOOR)
    R['screen'].hide_render = True; R['screen'].hide_viewport = True
    S['rscr'] = img_plane('rd_scr', 0.086, 0.064, 'reader.idle', R['screen_e'], (0.0026, 0, 0), (math.radians(90), 0, math.radians(90)), strength=1.4)
    S['rglow'] = light('rd_glow', 'POINT', (0.05, 0, 0), 0, (1.0, 0.25, 0.18), R['screen_e'], shadow=False, shadow_soft_size=0.04)
    # the people: the man (35, plaid shirt), the inspector (black jacket, ID card, body camera; no cap, no logo), two
    # other passengers, and the uncle of the last line (the kit's 50-year-old in a rust polo)
    man = hum('man', 'pax_m'); S['man'] = man
    human.add_card(man, 'r', face_mat=alpha_mat('card', 0.15), color='#e8ecef')
    human.add_phone(man, side='l')
    man['screen'].hide_render = True; man['screen'].hide_viewport = True
    z = human.PHONE[2] / 2 + 0.0006
    S['mscr'] = img_plane('man_scr', human.PHONE[0] - 0.008, human.PHONE[1] - 0.012, 'form.0', man['ph'], (0, 0, z), (0, 0, math.pi), strength=0.45)
    man['mesh'].append(S['mscr'])
    insp = hum('insp', 'insp_b'); S['insp'] = insp
    human.dress_inspector(insp, 'bus'); human.add_scanner(insp); T_ = props.upgrade_scanner(insp)
    T_['screen'].hide_render = True; T_['screen'].hide_viewport = True
    S['tscr'] = term_screen('insp_term', T_['root']); insp['mesh'].append(S['tscr'])
    S['unc'] = hum('unc', 'driver', {'polo': '#8a4a34'})
    S['pax'] = [hum('pax1', 'old_f'), hum('pax2', 'pax_f2', {'t-shirt': '#c9b98a'})]
    # the rules place: a free terminal, the blank ID card, the paper ticket, a phone, the rule sheet, the photo frame
    M_ = props.materials()
    RT = props.scanner('rterm'); S['rterm'] = RT
    RT['screen'].hide_render = True; RT['screen'].hide_viewport = True
    S['rscr2'] = term_screen('rules_term', RT['root'], 1.35)
    idc = props.rbox('idcard', (0.0856, 0.054, 0.0009), props.mat('id_plastic', '#eef0ea', 0.35, coat=0.4), None, (0, 0, -100), r=0.004, seg=4, edge=0.0003)
    decal('idcard_face', 0.0856, 0.054, 'idcard', idc, (0, 0, 0.0006), (0, 0, 0), 0.12)
    S['idcard'] = idc
    S['ticket'] = paper_sheet('ticket', 0.060, 0.105, 'ticket', strength=0.2, curl=10)
    ph = props.rbox('rphone', (human.PHONE[0], human.PHONE[1], human.PHONE[2]), M_['abs_black'], None, (0, 0, -100), r=0.009, seg=5, edge=0.002)
    S['rphone_scr'] = img_plane('rphone_scr', human.PHONE[0] - 0.008, human.PHONE[1] - 0.012, 'rphone.off', ph, (0, 0, human.PHONE[2] / 2 + 0.0006), (0, 0, 0), strength=1.2)
    S['rphone'] = ph
    S['sheet'] = paper_sheet('sheet', 0.42, 0.594, 'sheet', strength=0.22, curl=5, cuts=12)
    fr = bpy.data.objects.new('frame', None); bpy.context.scene.collection.objects.link(fr); fr.location = (0, 0, -100)
    fm = look.plain('frame_w', (1, 1, 1), 0.4, emit=(1, 1, 1), es=3.0) if kit.K.get('look') else mat('frame_w', (1, 1, 1), 0.4)
    S['frame_c'] = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            e = bpy.data.objects.new('frame_c', None); bpy.context.scene.collection.objects.link(e); e.parent = fr
            props.rbox('frame_h', (0.022, 0.0028, 0.0012), fm, e, (-sx * 0.011, 0, 0), edge=0.0)
            props.rbox('frame_v', (0.0028, 0.022, 0.0012), fm, e, (0, -sy * 0.011, 0), edge=0.0)
            e['sx'] = sx; e['sy'] = sy; S['frame_c'].append(e)
    S['frame'] = fr
    S['flash'] = light('flash_l', 'AREA', (0, 0, -100), 0, (1.0, 0.98, 0.94), size=0.25, shadow=False)
    S['rkey'] = light('rules_key', 'AREA', (0, 0, -100), 0, (1.0, 0.95, 0.88), size=0.6)
    S['rrim'] = light('rules_rim', 'AREA', (0, 0, -100), 0, (0.75, 0.86, 1.0), size=0.5, shadow=False)
    # the table place: a wooden table under a warm lamp; the decision letter, the slip
    wood = props.mat('table_wood', '#6b4a33', 0.42, coat=0.25, rvar=0.5, rscale=6, bump=0.25, bscale=90)
    S['table'] = props.rbox('table', (0.85, 1.5, 0.04), wood, None, tuple(TO + Vector((0.42, 0, TAB_Z - 0.02))), r=0.01, seg=3, edge=0.004)
    box('table_floor', (30, 30, 0.1), tuple(TO + Vector((0, 0, -0.05))), mat('tfloor', (0.02, 0.022, 0.026), 0.6))
    S['letter'] = paper_sheet('letter', 0.21, 0.273, 'letter', strength=0.2, curl=4, cuts=10)
    S['slip'] = paper_sheet('slip', 0.075, 0.105, 'slip', strength=0.2, curl=12)
    S['tkey'] = light('table_key', 'SPOT', tuple(TO + Vector((0.35, -0.25, 2.1))), 0, (1.0, 0.84, 0.64), spot_size=1.1, spot_blend=0.6, shadow_soft_size=0.12)
    kit.aim(S['tkey'], tuple(TO + Vector((0.40, 0.0, TAB_Z))))
    S['trim'] = light('table_rim', 'AREA', tuple(TO + Vector((1.6, 1.2, 1.5))), 0, (0.55, 0.68, 1.0), size=1.5, shadow=False)
    kit.aim(S['trim'], tuple(TO + Vector((0.3, 0.0, 1.0))))
    if kit.K.get('look', 0) >= 1: look.hero_light(STOP)
    for L in [S['rglow'], S['flash']]:
        try: L.visible_glossy = False
        except Exception: pass

# ---------- small things ----------
def card_on(P, on):
    o = P['card']
    for x in [o] + list(o.children): x.hide_render = not on; x.hide_viewport = not on
    h = P.get('held', {}).get('r')
    if not on and h and h[0] and h[0][0] is o: P['held'].pop('r')
def phone_on(P, on):
    for x in [P['ph']] + [c for c in P['ph'].children if c.type == 'MESH']:
        x.hide_render = not on; x.hide_viewport = not on
    h = P.get('held', {}).get('l')
    if not on and h and h[0] and h[0][0] is P['ph']: P['held'].pop('l')
def rd_state(k_red):
    """the reader: idle, or 'check-in refused' with the ring in orange-red (props.state's error colour)"""
    R = S['reader']; k = round(max(0.0, min(1.0, k_red)), 3)
    show(S['rscr'], 'reader.low' if k > 0.02 else 'reader.idle')
    if R.get('_k') == k: return
    R['_k'] = k
    c = Vector(R['ring_col']).lerp(Vector((1.0, 0.10, 0.02)), k)
    b = R['ring_mat'].node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Emission Strength'].default_value = R['ring_es'] * (1 + 0.6 * k)
    if R.get('glow'): R['glow'].data.color = tuple(c)

def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for k in ('idcard', 'ticket', 'rphone', 'sheet', 'frame', 'letter', 'slip'): S[k].location = (0, 0, -100)
    S['rterm']['root'].location = (0, 0, -100)
    for k in ('rglow', 'flash', 'rkey', 'rrim', 'tkey', 'trim'): S[k].data.energy = 0
    for P in FIGS: human.look(P, 0.0, 0.0)

CAB_X = 1.295                                           # cabin.ROWS are in the GLB's x; bus-local x = row x - 1.295 (measured on the grab loops)
def seat(P, row, t, yaw=0.0, pitch=0.06, hands='lap'):
    x, y = row; up = cabin.lift_at(x)                   # the rows over the wheel arches stand on a 30 cm podium
    human.sit(P, bl(x - CAB_X - 0.08, y, CUSH + up), FACE_FRONT, t, floor_z=FLOOR + up, hands=hands)
    human.look(P, pitch, yaw)
SEATS = [(2.85, 0.52), (1.25, 0.98)]                    # cabin rows: pax1 (the pensioner, front aisle seat, left), pax2 (window seat two rows back)
def others(t, up=0.0):
    """the other passengers in their seats; up 0..1 = they look up at the two in the aisle"""
    for i, P in enumerate(S['pax']):
        yaw = lerp(0.10 * math.sin(t * 0.4 + i), -0.75 if i == 0 else -0.35, eio(up))
        seat(P, SEATS[i], t, yaw=yaw, pitch=lerp(0.22, 0.02, eio(up)))

def insp_stand(t, raise_=1.0, target=None, loc=None, bend=0.06, idle=0.5, yaw=0.0, up=0.15):
    I = S['insp']; loc = P_INSP if loc is None else loc
    human.pose(I, loc, FACE_FRONT, t, walk_k=0.0, arms='keep_r', bend=bend, idle=idle)
    with human.kept_grip(I, 'r', 'term'):
        if up is None: human.hold_scanner(I, raise_, target=target)
        else: hold_term(I, raise_, target=target, up=up)
    human.look(I, 0.22, yaw)
def hold_term(P, raise_=1.0, target=None, up=0.15, fwd=0.34, out=0.10):
    """human.hold_scanner with the raised point lifted to just under his line of sight: he reads the screen and
    sees the passenger over its top edge (the opening looks over the terminal at the man)"""
    H = human; side = P.get('scanner_side', 'r'); sgn = 1 if side == 'l' else -1
    rest = P['rest']; sh = H._torso(P, rest['upperarm_' + side]); e = H.eye(P)
    C0 = Vector((0.22, sgn * 0.17, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z) + 0.04))
    r0 = H._frame(Vector((1, -sgn * 0.15, -0.55)), Vector((0.3, -sgn * 0.6, 1)))
    C1 = sh + Vector((fwd, -sgn * out, -0.13 + up)) * (P['leg'] / 0.9)
    tb = H._body_mw(P).inverted() @ Vector(target) if target is not None else C1 + Vector((1, 0, -0.35))
    r1 = H._frame((tb - C1).normalized(), (e - C1).normalized())
    u = H._ss(raise_)
    C = C0.lerp(C1, u); r3, co = H._scanner_hand(P, side, H._mix_r(r0, r1, u))
    H._arm_to(P, side, C - r3 @ co, r3, Vector((-0.25, sgn * 0.55, sh.z - 0.5)),
              free=(r3 @ (P['scanner'].rotation_euler.to_matrix() @ Vector((0, 1, 0))), C, 25.0))
    style = H._scanner_fingers(P, side, 0.85)
    H._fit(P, side, P['scanner'], style)
    if style == 'terminal': H._wrap_thumb(P, side, P['scanner'], P.get('scanner_size', H.SCANNER), H.SCAN_T, taper=0.85, inset=0.009, deep=0.02, drop=0.012, round_all=True)
def term_show(o, key): show(o, key)

# ...... the aisle (hook, argue, uncle): he stands by the reader, the inspector 1.4 m away with the terminal
def chest(P_loc, h=1.28): return Vector((P_loc.x, P_loc.y, FLOOR + h - 0.0))
HANG_L = (0.07, 0.10, -0.50)
def hang_l(P):
    """the idle left arm on a fixed hang a hand's width out from the hip. 26 Dec 2026: the stance's own hang (arms='keep_r')
    put the hand 7-8 cm inside the thigh, and the wide views over the terminal at the start and the end show that hand"""
    H = human; sh = H._torso(P, P['rest']['upperarm_l'])
    H._arm_to(P, 'l', sh + Vector(HANG_L), H._frame(Vector((0.12, 0.0, -1.0)), Vector((0.0, -1.0, 0.0))), Vector((-0.40, 0.45, sh.z - 0.30)))
def hook_scene(t):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    man, I = S['man'], S['insp']
    phone_on(man, False); card_on(man, True)
    f = face_to(P_MAN, P_INSP)
    human.pose(man, P_MAN, f, t, walk_k=0.0, arms='keep', idle=0.7)
    with human.kept_grip(man, 'r', 'card'): human.hold_card(man, 0.55, aim=0.0, height=-0.02)
    hang_l(man); human.relax(man, 'l')
    human.look(man, 0.04, 0.0)
    insp_stand(t, 1.0, target=tuple(P_MAN + Vector((0, 0, 0.95))))
    others(t, rm(t, C['lookUp'], C['lookUp'] + 0.5))
    rd_state(1.0); S['rglow'].data.energy = 0.25
    term_show(S['tscr'], 'term.n0c%d' % (1 if blink(t) else 0))

def argue_scene(t):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    man, I = S['man'], S['insp']
    card_on(man, False); phone_on(man, True)
    show(S['mscr'], 'form.0')
    f = face_to(P_MAN, P_INSP)
    human.pose(man, P_MAN, f, t, walk_k=0.0, arms='keep', idle=0.9)
    with human.kept_grip(man, 'l', 'phone'): human.hold_phone(man, lift=0.55, side='l', look=False)
    human.clip_arm(man, t, 'mx_talk', 'r', k=1.0, t0=SPAN['argue'][0] - 1.2, fingers=False)   # the clip's own finger curls snap (35 mm in a frame)
    human.hand_shape(man, 'r', 'open', 0.8)
    human.look(man, 0.0, 0.06 * math.sin(t * 2.2))
    insp_stand(t, 1.0, target=tuple(P_MAN + Vector((0, 0, 0.95))), yaw=human.shake_no(t, C['gesture'] + 0.35, 0.9))
    others(t, 1.0)
    rd_state(1.0); S['rglow'].data.energy = 0.25
    term_show(S['tscr'], 'term.fee' if tq(t) >= C['amount'] else 'term.n0c%d' % (1 if blink(t) else 0))

def raise_finger(P, k, t):
    """the uncle's right index goes up beside his face: 'now listen' (pointing up, at nobody)"""
    H = human; rest = P['rest']
    sh = H._torso(P, rest['upperarm_r'])
    wob = 0.012 * math.sin(t * 7.0)
    wrist = sh + Vector((0.26, 0.02, 0.10 + wob))
    r3 = H._frame(Vector((0.05, 0.0, 1.0)), Vector((0.25, 1.0, 0.0)))       # fingers up, palm to his own left
    T = P['T']; hd = T['hd_r']
    # the start is a fixed hanging hand, not "wherever the IK target was left": the frame before must never decide
    # this one (stills, the PC's sub-frames and a resumed render all enter at other frames)
    # 26 Dec 2026: the start was a fully straight arm (0.05, -0.05, -0.54). From there the first centimetres of the raise threw the
    # elbow 63 mm sideways in one frame, three frames after the cut. A little bent to begin with it moves 14 mm (start is below the picture).
    w0 = sh + Vector((0.12, -0.08, -0.46)); r0 = H._frame(Vector((0.15, 0.0, -1.0)), Vector((0.0, 1.0, 0.0)))
    u = H._ss(k)
    H._arm_to(P, 'r', w0.lerp(wrist, u) + Vector((0.07, 0.0, 0.0)) * math.sin(math.pi * u), H._mix_r(r0, r3, u), Vector((0.0, -0.55, sh.z - 0.45)))
    H.hand_shape(P, 'r', 'point', 1.0)      # the shape is set from the cut on: curling it during the half-second raise read as finger jumps (Steady, 20 mm a frame)
def uncle_scene(t):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    U, I = S['unc'], S['insp']
    f = face_to(P_MAN, P_INSP)
    human.pose(U, P_MAN, f, t, walk_k=0.0, arms='keep', idle=0.9)
    hang_l(U); human.relax(U, 'l')
    raise_finger(U, rm(t, C['finger'] - 0.35, C['finger'] + 0.15), t)
    human.look(U, -0.04, 0.05 * math.sin(t * 3.0))
    insp_stand(t, 1.0, target=tuple(P_MAN + Vector((0, 0, 0.95))))
    others(t, 1.0)
    rd_state(0.0)
    term_show(S['tscr'], 'term.n0c%d' % (1 if blink(t) else 0))

# ...... the reader (the flashback): his card on the ring, red; the inspector further back in the aisle, looking over
# The tap (23 Dec 2026). This shot first used Reel 22's old tap_flat as it was: the card upright, fingers straight up, palm
# to the reader. He reaches across the reader from the aisle side, and from there that is 170 degrees past what a wrist can
# do, so the wrist limit turned the hand back: the card ended 45 degrees off the glass beside the ring, with the hand past
# the ring on the far side (clear from above and from the side; the shot's own camera hid it). Mads on another clip, 23 Dec:
# "the hand turns outward, while it should be more inward". Now the hand stays on his own side, palm to the reader, and the
# card lies flat over the ring, pointing in.
# That end pose is at the edge of the wrist's range, and the wrist rule, asked again on every frame, changed its answer
# while the card should rest: a hop of 4 % of the frame width at 7.47 s (motion check; check, steady and clip were clean).
# So the end pose is solved ONCE and kept here as numbers (TAP_END, in his body space, the wrist counted from the reader's
# tap point), and every frame is a blend from the card at his waist to those numbers (arm_mix): no solving on the way, so
# nothing can hop, on any machine, in any frame order. To solve again (he stands elsewhere, another figure):
#   HMK_TAPSOLVE=1 <python> shots.py -- still 10 1 reader@7.6 look=1     prints a new TAP_END line; then look at stills
# from the camera, from above and from the side (HMK_CAM) and run check, steady, clip and motion on the shot.
# 25 Dec 2026: that first end pose had the card right, but he stood 25 cm from the reader and his forearm went 11 cm
# through his own chest (the film showed the hand coming out of his shirt; the kit's checks.arm_through measures it, the
# hand, limit, steady and clip checks do not). A flat card needs the forearm to run along the reader's face, and so close
# to it that is only possible through the body. Now he stands half a step away (P_RD) and reaches forward, elbow in front
# of him and below the shoulder; the card lies on the ring about 20 degrees off flat, as a person holds it.
TAP = dict(lean=90.0, over=0.0, gap=0.024, free=40.0, bow=0.06, px=0.5, py=0.3, pz=-0.3)    # the solve: lean = degrees from upright towards the far side, gap = metres off the tap point, free = degrees the card may turn in its own plane; px, py, pz = where the elbow is pulled (forward, to his own side, from shoulder height); bow = metres the hand swings out from the reader on the way
if os.environ.get('HMK_TAP'): TAP.update({k_: float(v_) for k_, v_ in (q_.split('=') for q_ in os.environ['HMK_TAP'].split(','))})   # layout tests only
TAP_END = {'d': (-0.13412, -0.07712, 0.00293), 'el': (0.56072, -0.26736, 1.25318), 'fa': (0.86629, -0.0, -0.499542, -0.0), 'hand': (0.854603, -0.297979, -0.353988, 0.235702), 'r3': (0.527792, 0.275902, 0.78586, -0.166548)}   # solved 25 Dec 2026 at 7.6 s from P_RD 0.52, 0.40 (inside the wrist limits); d raised 15 mm by hand so the card's middle is on the ring's
def arm_state(P, side):
    """(wrist target, elbow pole, forearm roll, the hand's own turn) of the arm as it is posed now"""
    bpy.context.view_layer.update(); pb = P['arm'].pose.bones; hb = pb['hand_' + side]
    return (P['T']['hd_' + side].location.copy(), P['T']['el_' + side].location.copy(), pb['lowerarm_' + side].rotation_quaternion.copy(),
            P['arm'].convert_space(pose_bone=hb, matrix=hb.matrix, from_space='POSE', to_space='LOCAL').to_quaternion())
def arm_mix(P, side, A, B, u, r3, off=Vector((0, 0, 0))):
    """the arm between two arm_state()s (Reel 22's): the wrist on a line between them (+ off), the joints turned from one
    to the other, and the wrist rule switched off, because both ends are already within it"""
    fa, hb = P['arm'].pose.bones['lowerarm_' + side], P['arm'].pose.bones['hand_' + side]; auto = limits.AUTO; limits.AUTO = False
    try: human._arm_to(P, side, A[0].lerp(B[0], u) + off, r3, A[1].lerp(B[1], u))
    finally: limits.AUTO = auto
    fa.rotation_mode = 'QUATERNION'; fa.rotation_quaternion = A[2].slerp(B[2], u)
    hb.constraints['Copy Rotation'].influence = 0.0; hb.matrix_basis = A[3].slerp(B[3], u).to_matrix().to_4x4()
    bpy.context.view_layer.update()
def tap_solve(P, rb, nb, side='r', name='card'):
    """the end of the tap, solved by the kit with its wrist rule (see TAP); returns the numbers for TAP_END"""
    H = human; sgn = 1 if side == 'l' else -1; sh = H._torso(P, P['rest']['upperarm_' + side]); co = H._card_off(P, name)
    z1 = -nb; up = Vector((0, 0, 1)); h = up.cross(nb).normalized()
    if h.dot(rb - sh) < 0: h = -h                      # along the reader's face, from his own side across the ring
    a = math.radians(TAP['lean']); rc = H._frame(up * math.cos(a) + h * math.sin(a), z1); r1 = H._hand_r(P, name, rc)
    C1 = rb - z1 * TAP['gap'] - (rc @ Vector((0, 1, 0))) * TAP['over']
    H._arm_to(P, side, C1 - r1 @ co, r1, Vector((TAP['px'], sgn * TAP['py'], sh.z + TAP['pz'])), free=(z1, C1, TAP['free']) if TAP['free'] else None)
    B = arm_state(P, side); hb = P['arm'].pose.bones['hand_' + side]
    r3 = (H._body_mw(P).inverted() @ P['arm'].matrix_world @ hb.matrix).to_quaternion()
    print('DBGFIX', P.get('wrist_fix', {}).get(side), 'over now %.1f' % limits.wrist_over(P, side), 'angles', tuple(round(v, 1) for v in limits.wrist_angles(P, side)))
    E = dict(d=tuple(round(c, 5) for c in B[0] - rb), el=tuple(round(c, 5) for c in B[1]), fa=tuple(round(c, 6) for c in B[2]), hand=tuple(round(c, 6) for c in B[3]), r3=tuple(round(c, 6) for c in r3))
    print('TAP_END = ' + repr(E)); return E
def tap_flat(P, reader, normal, k=1.0, side='r', name='card'):
    """lay his card flat on the reader's ring; k 0 = the card at his waist (hold_card 0), 1 = on the ring (see TAP_END)"""
    H = human; bi = H._body_mw(P).inverted(); rb = bi @ Vector(reader); nb = (bi.to_3x3() @ Vector(normal)).normalized()
    u = H._ss(k)
    H.hold_card(P, 0.0, side=side, name=name)
    if u > 0.0:
        A = arm_state(P, side)
        E = tap_solve(P, rb, nb, side, name) if os.environ.get('HMK_TAPSOLVE') else TAP_END
        B = (rb + Vector(E['d']), Vector(E['el']), Quaternion(E['fa']), Quaternion(E['hand']))
        arm_mix(P, side, A, B, u, Quaternion(E['r3']).to_matrix(), nb * TAP['bow'] * math.sin(math.pi * u))
    H._grip_card(P, side, name); H._fit(P, side, P[name], 'show')
def reader_scene(t):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    man = S['man']
    phone_on(man, False); card_on(man, True)
    tap = eio(rm(t, C['tap'] - 0.65, C['tap']))      # the reach starts 0.2 s before the cut: from half a step away the hand has further to go, and it comes into the picture already moving
    human.pose(man, P_RD, FACE_RD, t, walk_k=0.0, arms='keep_r', bend=0.06, idle=0.6 * (1 - tap))
    bpy.context.view_layer.update()
    nrm = (S['reader']['root'].matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    with human.kept_grip(man, 'r', 'card'): tap_flat(man, props.tap(S['reader']), nrm, tap)      # the same hold as in the aisle (grips.json)
    if os.environ.get('HMK_DBG'):
        bpy.context.view_layer.update(); cw = man['card'].matrix_world; rp = props.tap(S['reader']); d = cw.translation - rp
        cn = (cw.to_3x3() @ Vector((0, 0, 1))).normalized(); cy = (cw.to_3x3() @ Vector((0, 1, 0))).normalized()
        hw = man['arm'].matrix_world @ man['arm'].pose.bones['hand_r'].head
        print('DBGTAP t %.2f tap %.2f card-tap point out %.3f along-y %.3f up %.3f | card normal.reader %.2f | card y (%.2f %.2f %.2f) | wrist-tap point (%.3f %.3f %.3f) | wrist over %.1f' % (
            t, tap, d.dot(nrm), d.y, d.z, cn.dot(nrm), cy.x, cy.y, cy.z, *(hw - rp), limits.wrist_over(man, 'r')))
    human.relax(man, 'l')
    human.look(man, 0.15 + 0.3 * tap, 0.0)
    red = rm(t, C['red'], C['red'] + 0.12)
    rd_state(red); S['rglow'].data.energy = 0.55 * red * (0.75 + 0.25 * pulse_(t, C['red'], 0.5))
    insp_stand(t, 0.0, loc=P_INSP_FAR, bend=0.0, idle=0.8, yaw=0.0, up=None)
    others(t, 0.0)
    term_show(S['tscr'], 'term.n0c0')

# ...... the rules (the empty bus): the terminal alone; the ID card, the CPR search, the photo, the phone, the sheet
def glide(t, t0, p_from, p_to, dur=0.55, over=0.012):
    """an eased arrival with a small settle: past the spot, back, rest"""
    u = rm(t, t0, t0 + dur); e = eio(u)
    p = Vector(p_from).lerp(Vector(p_to), e)
    if u >= 1.0:
        s = t - t0 - dur; d = (Vector(p_to) - Vector(p_from)).normalized()
        p += d * over * math.exp(-s * 7.0) * math.sin(s * 11.0)
    return p
def face_cam(o, tilt=(0.0, 0.0, 0.0)):
    """rules props stand upright facing the camera (the camera looks along -x): local +z -> world +x, local +y -> world +z"""
    o.rotation_euler = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler()
    o.rotation_euler.rotate_axis('X', tilt[0]); o.rotation_euler.rotate_axis('Y', tilt[1]); o.rotation_euler.rotate_axis('Z', tilt[2])
def rules_scene(t):
    env('inside'); pose_bus(S['bus'], 0.0, 0.0, door=0.0)
    rd_state(0.0)
    bob = lambda s, a=0.003: a * math.sin(t * 0.9 + s)
    # the terminal: left of centre, upright, turned a little to the things beside it; it nods on every tick
    nod = sum(pulse_(t, C[k], 0.35) for k in ('idTick', 'cprTick', 'flash', 'phoneLit', 'allFour'))
    RT = S['rterm']['root']
    RT.location = RO + Vector((0.0, 0.050 + 0.02 * eio(rm(t, C['sheet'] - 0.2, C['sheet'] + 0.5)), 0.02 + bob(0.0)))   # a step aside for the sheet
    RT.scale = (1.5 * (1 + 0.035 * nod),) * 3
    face_cam(RT, (math.radians(-12), math.radians(-10 + 2.0 * math.sin(t * 0.5)), math.radians(1.5 * math.sin(t * 0.37))))
    # its screen (by the whole frame's time, see tq)
    ts = tq(t)
    if ts < C['idTick']: k = 'term.n0c%d' % (1 if blink(t) else 0)
    elif ts < C['nameType']: k = 'term.n1c%d' % (1 if blink(t) else 0)
    elif ts < C['search']:
        n = 1 + min(2, int(3 * rm(ts, C['nameType'], C['search'] - 0.25))); k = 'term.t%d' % n
    elif ts < C['cprTick']:
        n = 1 + min(2, int(3 * rm(ts, C['search'], C['cprTick']))); k = 'term.s%d' % n
    elif ts < C['frame'] - 0.25: k = 'term.found'
    elif ts < C['flash'] + 0.12: k = 'term.cam'
    elif ts < C['phoneUp']: k = 'term.photo'
    elif ts < C['phoneLit']: k = 'term.n3c%d' % (1 if blink(t) else 0)
    else: k = 'term.n4c%d' % (1 if blink(t) else 0)
    show(S['rscr2'], k)
    # the things beside it (right of the terminal = -y, the camera looks along -x)
    side = RO + Vector((0.02, -0.095, 0.0))
    out_r = side + Vector((0.0, -0.42, 0.06))
    # the ID card: in on "kræve ID", waits through the search, moves up for the photo, out before the phone
    p_id = glide(t, C['idIn'], out_r, side + Vector((0, 0, 0.06)))
    if t >= C['ticketIn']: p_id = Vector(p_id).lerp(side + Vector((0, 0, 0.095)), eio(rm(t, C['ticketIn'], C['ticketIn'] + 0.45)))
    go = eio(rm(t, C['phoneUp'] - 0.35, C['phoneUp'] + 0.15))
    if t >= C['idIn'] - 0.05:
        S['idcard'].location = Vector(p_id).lerp(out_r + Vector((0, 0, 0.1)), go) + Vector((0, 0, bob(1.0, 0.002)))
        S['idcard'].scale = (1.5,) * 3
        face_cam(S['idcard'], (math.radians(-6), math.radians(8 + 1.5 * math.sin(t * 0.6)), math.radians(-4)))
    # the ticket: joins under the card on "din billet"
    if t >= C['ticketIn'] - 0.05:
        p_t = glide(t, C['ticketIn'], out_r + Vector((0, 0, -0.12)), side + Vector((0, 0.004, -0.052)))
        S['ticket'].location = Vector(p_t).lerp(out_r + Vector((0, 0, -0.1)), go) + Vector((0, 0, bob(2.0, 0.002)))
        S['ticket'].scale = (1.5,) * 3
        face_cam(S['ticket'], (math.radians(-6), math.radians(8 + 1.5 * math.sin(t * 0.6 + 1)), math.radians(3)))
    # the photo frame closes on the two; the flash
    fk = rm(t, C['frame'] - 0.1, C['frame'] + 0.3)
    if 0 < fk and t < C['flash'] + 0.45:
        fr = S['frame']; fr.location = side + Vector((0.012, 0.0, 0.022)); face_cam(fr, (0, math.radians(8), 0))
        open_ = lerp(1.35, 1.0, eio(fk)); hw, hh = 0.078 * open_, 0.150 * open_
        for e in S['frame_c']: e.location = (e['sx'] * hw, e['sy'] * hh, 0.0)
        fr.scale = (1, 1, 1)
    fl = pulse_(t, C['flash'] - 0.03, 0.16)
    S['flash'].location = side + Vector((0.35, 0.05, 0.05)); kit.aim(S['flash'], tuple(side)); S['flash'].data.energy = 260 * fl
    # the phone: up beside the terminal, dark; lights on "ringe"
    if t >= C['phoneUp'] - 0.05:
        p_p = glide(t, C['phoneUp'], out_r + Vector((0, 0, -0.30)), side + Vector((0, -0.004, 0.02)), dur=0.6)
        p_p = Vector(p_p).lerp(out_r + Vector((0, 0, -0.30)), eio(rm(t, C['sheet'] - 0.35, C['sheet'] + 0.15)))   # down and out as the sheet comes up in its place
        S['rphone'].location = Vector(p_p) + Vector((0, 0, bob(3.0, 0.002))); S['rphone'].scale = (1.35,) * 3
        face_cam(S['rphone'], (math.radians(-8), math.radians(10 + 1.5 * math.sin(t * 0.55)), math.radians(-3)))
        show(S['rphone_scr'], 'rphone.on' if tq(t) >= C['phoneLit'] else 'rphone.off')
    # the rule sheet rises behind them all
    sk = eio(rm(t, C['sheet'], C['sheet'] + 0.7))
    if sk > 0:
        S['sheet'].location = RO + Vector((-0.015, -0.092, lerp(-0.60, 0.0, sk) + bob(4.0, 0.002))); S['sheet'].scale = (0.42,) * 3   # A4 at its real size, where the phone was
        face_cam(S['sheet'], (math.radians(-5), math.radians(7), math.radians(lerp(-7, -1.5, sk))))
    # a soft key on the things (the cabin strips light from above), a cool rim from the rear window side
    S['rkey'].location = RO + Vector((0.75, -0.45, 0.45)); kit.aim(S['rkey'], tuple(RO)); S['rkey'].data.energy = 14
    S['rrim'].location = RO + Vector((-0.5, 0.5, 0.35)); kit.aim(S['rrim'], tuple(RO)); S['rrim'].data.energy = 10

# ...... the table: the decision letter; then his phone, the complaint being written
SEAT_T = TO + Vector((-0.28, 0.0, 0.47))               # his chair (out of frame): hips 28 cm before the table edge
LET_P = TO + Vector((0.30, 0.10, TAB_Z + 0.0012))      # the letter, a little to his left, square to him
SLIP_P = TO + Vector((0.36, -0.20, TAB_Z + 0.0012))
STEP_N = 7
TKEYS = [(0.60, 0.88), (0.55, 0.90)]      # (u, v) on his phone screen: two keys his left thumb reaches without strain
def thumb_q(P, i, up):
    """the typing thumb is fitted ONCE per key and blended after that: a fresh fit every frame (and a fit for keys the
    thumb can hardly reach) lands in different answers from one frame to the next, which read as jumps (Steady: up to
    59 mm in one frame). up=False: the pad on the glass. up=True: hovering, halfway to the kit's lifted fit (the tip
    travels about 1 cm between the two)"""
    st = P.setdefault('hmk_thumb', {}); k = (max(0, i) % len(TKEYS), bool(up))
    if k not in st:
        pb = P['arm'].pose.bones; q = {}
        for lift in (0.0, 0.25):                                # lift 1 = ~2 cm off the glass
            human.thumb_at(P, TKEYS[k[0]][0], TKEYS[k[0]][1], lift=lift, side='l')
            q[lift] = [pb['thumb_0%d_l' % j].rotation_quaternion.copy() for j in (1, 2, 3)]
        st[(k[0], False)] = q[0.0]; st[(k[0], True)] = [a.slerp(b, 0.5) for a, b in zip(q[0.0], q[0.25])]
    return st[k]
def table_scene(t):
    env('dark')
    S['tkey'].data.energy = 200; S['trim'].data.energy = 18
    man = S['man']
    card_on(man, False); phone_on(man, True)
    human.sit(man, SEAT_T, FACE_FRONT, t, floor_z=0.0, hands='keep')
    with human.kept_grip(man, 'l', 'phone'): human.hold_phone(man, lift=0.42, side='l')   # the little finger tipped 7 mm between two fits (Steady, 25 frames)
    human._lap_hand(man, 'r')
    # the thumb types from "skriv": one tap every 0.42 s, each tap adds a step of text. It taps two keys in turn: press
    # (down over 0.13 s, up over 0.13 s) on the key, then a glide to the other key with the pad off the glass
    c = (t - C['typeStart']) / 0.42; i0 = math.floor(c); near = math.floor(c + 0.5)
    down = 1.0 - eio(rm(abs(c - near), 0.0, 0.3)) if near >= 0 else 0.0
    w = eio(rm(c - i0, 0.3, 0.7))
    hov = [a.slerp(b, w) for a, b in zip(thumb_q(man, i0, True), thumb_q(man, i0 + 1, True))]
    pb = man['arm'].pose.bones
    for j, a, b in zip((1, 2, 3), hov, thumb_q(man, near, False)):
        tb = pb['thumb_0%d_l' % j]; tb.rotation_mode = 'QUATERNION'; tb.rotation_quaternion = a.slerp(b, down)
    n = min(STEP_N - 1, max(0, math.floor((tq(t) - C['typeStart']) / 0.42) + 1))    # the text steps between two frames (tq)
    show(S['mscr'], 'form.%d' % n)
    S['letter'].location = LET_P; S['letter'].rotation_euler = (0, 0, math.radians(-90 + 4)); S['letter'].scale = (1, 1, 1)
    S['slip'].location = SLIP_P; S['slip'].rotation_euler = (0, 0, math.radians(-90 - 14)); S['slip'].scale = (1, 1, 1)

# ---------- camera ----------
F = cam.F
EYE_MAN = W(2.32, -0.01, 2.06)                           # his eyes where he stands in the aisle (from a still)
TERM_A = W(1.51, -0.04, 1.86)                            # about where the raised terminal is (tuned on stills)
# hook: over the inspector's right forearm, the terminal low in the frame, the man above it -> the man alone
F_POV = F(W(1.05, -0.03, 2.08), W(2.30, -0.06, 1.84), 32, 5.6, TERM_A, 0.15)
F_MAN = F(W(1.46, -0.10, 2.06), W(2.32, -0.01, 1.98), 40, 2.8, EYE_MAN, 0.15)
# reader: from the door side, the reader's screen and his card; the inspector soft in the aisle behind
RD_SCR = W(READER[0] - RD_POLE + 0.124, READER[1], FLOOR + RD_Z + 0.072)
RD_AIM = tuple(Vector(RD_SCR) + Vector((0, 0, -0.10)))
F_RD_A = F(W(2.93, -0.96, 1.86), RD_AIM, 30, 2.8, RD_SCR, 0.12)
F_RD_B = F(W(2.85, -0.90, 1.80), tuple(Vector(RD_SCR) + Vector((0, 0, -0.035))), 34, 2.8, RD_SCR, 0.12)   # ends with the red screen nearer the middle: the rules shot's terminal takes its place (eye-trace)
# rules: straight down the aisle to the rear, the terminal and the things beside it
RO_T = tuple(RO + Vector((0.0, -0.02, 0.03)))
F_RU_A = F(tuple(RO + Vector((1.00, -0.02, 0.05))), RO_T, 50, 2.0, tuple(RO), 0.05)
F_RU_B = F(tuple(RO + Vector((0.90, -0.02, 0.04))), RO_T, 50, 2.0, tuple(RO), 0.05)
# argue: the two of them from the aisle behind the inspector's left shoulder -> the terminal with the amount
F_ARG = F(W(0.62, -0.62, 2.02), W(2.00, -0.05, 1.95), 28, 4.0, EYE_MAN, 0.2)
F_AMT = F(W(1.12, -0.12, 2.08), TERM_A, 45, 4.0, TERM_A, 0.12)
# table: the letter from above his left shoulder -> his phone
F_LET = F(tuple(TO + Vector((0.12, 0.12, TAB_Z + 0.46))), tuple(LET_P + Vector((0.01, 0, 0))), 35, 4.0, tuple(LET_P), 0.05)
PHN_P = tuple(TO + Vector((0.02, 0.07, 1.00)))            # his phone's screen when he holds it over the table edge (from a still)
F_PHN = F(tuple(TO + Vector((-0.30, 0.03, 1.50))), PHN_P, 45, 4.0, PHN_P, 0.05)
# uncle: the opening framing again, a slow push to the terminal
F_UNC_A = F(W(1.30, -0.06, 2.08), W(2.32, 0.01, 2.00), 36, 2.8, EYE_MAN, 0.15)
F_UNC_B = F_POV                                          # ends on the opening framing: the last frame loops into the first
def cams():
    L = []
    a, b = SPAN['hook']; L.append(cam.seg('aisle', a, b, cam.handover(F_POV, F_MAN, t0=C['toFace'] - a, t1=C['atFace'] - a), name='hook', subject=EYE_MAN))
    a, b = SPAN['reader']; L.append(cam.seg('reader', a, b, cam.push(F_RD_A, F_RD_B), name='reader', subject=RD_SCR))
    a, b = SPAN['rules']; L.append(cam.seg('rules', a, b, cam.push(F_RU_A, F_RU_B), name='rules', subject=tuple(RO)))
    a, b = SPAN['argue']; L.append(cam.seg('aisle', a, b, cam.handover(F_ARG, F_AMT, t0=C['amount'] - 0.75 - a, t1=C['amount'] + 0.15 - a), name='argue', subject=EYE_MAN))
    a, b = SPAN['table']; L.append(cam.seg('table', a, b, cam.handover(F_LET, F_PHN, t0=C['toPhone'] - a, t1=C['toPhone'] + 0.9 - a), name='table', subject=tuple(LET_P)))
    a, b = SPAN['uncle']; L.append(cam.seg('aisle', a, b, cam.push(F_UNC_A, F_UNC_B, t0=C['toTerm'] - a), name='uncle', subject=EYE_MAN))
    return L
CAMS = cams()

def eye_pt(P):
    arm = P['arm']; pb = arm.pose.bones
    return arm.matrix_world @ ((pb['eye_l'].head + pb['eye_r'].head) * 0.5)
def head_near(P, c_):
    """the camera sits by the inspector's head in the over-the-arm framings: hide his head when it would fill the lens"""
    if P['root'].location.z < -50: return False
    return (Vector(c_[0]) - human.eye_world(P)).length < 0.42

# ---------- every frame ----------
def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]
    park()
    if sid == 'hook': hook_scene(t)
    elif sid == 'reader': reader_scene(t)
    elif sid == 'rules': rules_scene(t)
    elif sid == 'argue': argue_scene(t)
    elif sid == 'table': table_scene(t)
    else: uncle_scene(t)
    bpy.context.view_layer.update()
    man, I, U = S['man'], S['insp'], S['unc']
    if sid in ('hook', 'argue'):
        face.life(man, t, look_at=eye_pt(I)); face.life(I, t, look_at=eye_pt(man) if sid == 'argue' or t > C['toFace'] else S['tscr'].matrix_world.translation)
        for P in S['pax']: face.life(P, t, look_at=eye_pt(man))
    elif sid == 'uncle':
        face.life(U, t, look_at=eye_pt(I)); face.life(I, t, look_at=S['tscr'].matrix_world.translation)
        for P in S['pax']: face.life(P, t, look_at=eye_pt(U))
    elif sid == 'reader':
        face.life(man, t, look_at=S['rscr'].matrix_world.translation); face.life(I, t, look_at=eye_pt(man))
    elif sid == 'table':
        face.life(man, t, look_at=S['mscr'].matrix_world.translation, reading=True)
    c_ = cam.at(CAMS, t)
    if os.environ.get('HMK_CAM'):      # layout tests only: HMK_CAM="x,y,z,tx,ty,tz,lens" (bus-local)
        v = [float(x) for x in os.environ['HMK_CAM'].split(',')]; c_ = (W(*v[:3]), W(*v[3:6]), v[6], 16.0, W(*v[3:6]), 0.0)
    for P in (I, man):
        hh = head_near(P, c_) if (P is I or sid == 'table') else False
        if P.get('hh') != hh: human.hide_head(P, hh); P['hh'] = hh
    aim(S['cam'], c_[0], c_[1], c_[2], c_[3], c_[4], t, shake=c_[5])
    bpy.context.view_layer.update()
    if os.environ.get('HMK_DBG'):
        r_ = lambda v: tuple(round(x - (BY if i == 1 else 0), 3) for i, x in enumerate(v))
        for nm, o in (('tscr', S['tscr']), ('rscr2', S['rscr2']), ('mscr', S['mscr']), ('rd', S['rscr'])):
            mw = o.matrix_world; print('DBG', sid, nm, 'c', r_(mw.translation), 'n', tuple(round(x, 2) for x in (mw.to_3x3() @ Vector((0, 0, 1))).normalized()), 'up', tuple(round(x, 2) for x in (mw.to_3x3() @ Vector((0, 1, 0))).normalized()))
        for Q in FIGS:
            if Q['root'].location.z > -50: print('DBG', sid, Q['root'].name, 'eye', r_(eye_pt(Q)))
        from mathutils.bvhtree import BVHTree
        cp = S['cam'].matrix_world.translation; dg = bpy.context.evaluated_depsgraph_get()
        for o in bpy.data.objects:
            if o.type == 'MESH' and 'glass' in o.name and not o.hide_render:
                tr = BVHTree.FromObject(o, dg); li = o.matrix_world.inverted() @ cp
                loc_, nrm, idx, dist = tr.find_nearest(li)
                if loc_ is not None and dist < 0.6: print('DBG', sid, 'cam', r_(cp), o.name, 'near', r_(o.matrix_world @ loc_), 'd', round(dist, 3), 'n', tuple(round(x, 2) for x in nrm))
    for P, k in ((man, 1.0), (U, 1.0)):
        if P['root'].location.z > -50 and sid != 'table': human.face_light(P, S['cam'], k)
        elif P.get('face_light'):
            for L in P['face_light']: L.data.energy = 0
    if 'check' in kit.argv and sid != 'rules':
        for Q in FIGS:
            if Q['root'].location.z < -50 or not Q.get('held'): continue
            held = Q['held']; Q['held'] = {k: v for k, v in held.items() if v[0] and not all(o.hide_viewport for o in v[0])}
            r = human.hand_check(Q); Q['held'] = held
            if r['hits']: LOG.setdefault('hand', []).append([round(t, 3), Q['root'].name, r['hits']]); print('HAND', round(t, 3), Q['root'].name, {k: v for k, v in r['per'].items() if v})
        for Q in FIGS:
            if Q['root'].location.z < -50: continue
            r = limits.check(Q)
            if r['over']: LOG.setdefault('limits', []).append([round(t, 3), Q['root'].name, r['joints']]); print('LIMIT', round(t, 3), Q['root'].name, r['joints'])

if 'camcheck' in kit.argv:
    print(cam.check(CAMS))
    for s_ in CAMS:      # where each shot's subject sits on screen at its first and last frame (x, y in 0..1, y down)
        r2 = lambda p: None if p is None else tuple(round(float(x), 2) for x in p[:2])
        print('  subject %-7s first %s last %s' % (s_.name, r2(cam.project(s_(s_.a), s_.subject)), r2(cam.project(s_(s_.b - 1e-4), s_.subject))))
        for nm, pt in (('term', TERM_A), ('man', EYE_MAN), ('letter', tuple(LET_P)), ('phone', PHN_P)):
            if s_.name in ('argue', 'table', 'uncle', 'hook'): print('      %-6s first %s last %s' % (nm, r2(cam.project(s_(s_.a), pt)), r2(cam.project(s_(s_.b - 1e-4), pt))))
else:
    import jitter      # puts the repaired frames of steady.json on top of the pose (media main: pipeline3d/humans/JITTER.md)
    pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id'))
    run_long(build, pose, RENDERS, HERE)
    if kit.argv and kit.argv[0] == 'check':
        print('LIMITS', len(LOG.get('limits', [])), 'frames over;', 'HANDCHECK', len(LOG.get('hand', [])), 'frames with hits')
