# reels/20-foer-ni/blender/shots.py: Reel 20 "Før 9" (Movia bus 4A, 1.000 kr., decision 25-0449) as Blender plates in
# the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl figures, Megascans pavement mega=1).
# Mads 10 Dec 2026: old cuts wait for the Blender rebuild; keep the approved lines and the voice take (38.1 s).
# The clock is the voice timeline (../remotion/src/timeline.json: shots, cues, word times). The card, slip, letter,
# stop display, dial face, line sign, tags and phone screens are drawn in code and baked to tex/*.png by
# ../remotion/bake.mjs. Remotion draws the captions, chips, rewind, tag, grade and end card on top (Reel20Plate).
#
# ONE PICTURE (Reel rule, Mads 8 Dec 2026): her pensioner card is in frame one, comes back at every beat, and the
# small print on it becomes the clock: "Ikke gyldig hverdage kl. 7-9" rises off the card as a 3D dial, the 7-9 wedge
# goes red, the hands sweep to 08:25 inside it. At the desk her two arguments lie by the card and are struck through;
# TABT lands on the card.
# CAMERA (pipeline3d/blender/cam.py, Mads 7-10 Dec 2026): one move per shot, one whip in the Reel (the rewind),
# same place = one eased hand-over, changes of place made by the camera (blur, through the display into the card,
# through the slip into the letter). `-- cams` prints cam.check().
#   python shots.py -- cams                                          (no Blender needed beyond bpy import)
#   ~/bpyenv/bin/python shots.py -- still 40 24 hook@1.5 card@14.8      (cloud test stills -> frames/)
#   blender -b --python shots.py -- seqmb 100 256 all                (PC final, resumable; look=1 mega=1 are default)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, lf, hand
import cam as CAM
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
import human, limits, face
human.ALIVE = float(os.environ.get('R20_ALIVE', human.ALIVE))   # living fingers (PR 28); R20_ALIVE=0 only for cloud dry runs, never on the PC
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props')); import props
# the card grip (fingers spaced a little, Mads 10 Dec 2026; card x -0.006) is the people kit's default since PR 23
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = _D
# the upgrade package (as Reels 21-24, Mads 10 Dec 2026): the pro look with the CC0 city photo behind the street (city 1,
# look.py default), Megascans paving, our GLB bus with its real cabin (glbbus) and the GLB stop (glbstop)
for k_, v_ in dict(look=1, mega=1, glbbus=1, glbstop=1, humans=1).items(): kit.K.setdefault(k_, v_)
# real people (Mads 10 Dec 2026 picked the MakeHuman cast, pipeline3d/humans): humans=0 brings back the pawns
HUM = int(kit.K['humans'])

# ---------- the clock: the voice timeline ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=20)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
def L0(n): return _T['lines'][n - 1]['start']
def L1(n): return _T['lines'][n - 1]['end']

# ---------- action times (the sound cues follow these: tools/timeline.py writes them into timeline.json) ----------
A = dict(
    whip=3.71,                      # the rewind whip (centre), ends on the cut to the street
    arrive1=C['arrive1'], board1=C['hopOn'], close1=C['close1'], go1=C['go1'],          # street: she boards bus 4A
    card_up=C['card'], sit0=C['sitDown'] - 0.385, sit1=C['sitDown'],                   # inside: the card turns out, she sits
    arrive2=C['arrive2'], board2=C['inspIn'], close2=C['close2'], go2=C['go2'],        # next stop: the inspector boards
    push0=13.30, push1=14.40, mark=C['mark'], lift=C['lift'], wedge=C['wedge'], sweep=C['sweep'], land=C['land'],
    slip=C['slip'],                                         # the slip lands on the card on "1.000"
    hand0=24.25, hand1=25.45, tagNy=24.70, tagStop=25.10, strike=C['aendrer'], stamp=C['stamp'],
    arrive3=C['arrive3'], buy=C['ticket'], walk3=C['hopOn2'] - 0.8, board3=C['hopOn2'], close3=C['doors3'], go3=C['go'])

# ---------- places ----------
# Inside = the GLB bus's own cabin (pipeline3d/assets/build/bus.py: floor z 0.40, door side -y, front +x, front door
# x 4.15, seats face +x every 0.8 m, cushion top 0.89). Everything inside is parented to the bus body, so it rides with
# the bus through the real street; GLB x -> body x: + OFF (the GLB front door sits where the kit's front door was, 2.85).
OFF = 2.85 - 4.15
def Bv(x, y, z): return Vector((x + OFF, y, z))
CHECK_MODE = bool(kit.argv) and kit.argv[0] == 'check'
FL = 0.40                                   # cabin floor (body z)
SEAT = Bv(0.60, 0.47, 0.77)                 # her seat: far side, aisle seat at GLB x 0.45 opposite the middle door (faces +x)
SEAT_FRONT = Bv(0.50, 0.02, FL)             # where she turns and sits back from (seat back in front at GLB x 1.01: her card
                                            # arm stays behind it as she sits)
DOOR_IN = Bv(3.85, -0.55, FL)               # just inside the front door
INSP_AT = Bv(2.92, 0.0, FL)               # the inspector in the aisle in front of her, just behind the card camera
BUSSEG = {'hook', 'seat', 'card'}           # camera segments framed in the bus (body space; they ride with it)
STOP = Vector((2.85, -4.45, 0.15)); KERB = Vector((2.85, -3.45, 0.15)); INBUS = Vector((2.85, -2.10, 0.15))   # past the GLB folding door leaves
DISP = Vector((4.6, -4.13, 1.98))           # the stop's real-time display (on the pole), faces -y
# THE CARD (Mads 10 Dec 2026: "just make it a card"): a plain card, no holder, held in Mads's own hand (hand.py v2.1)
# rebuilt for a 4 mm card: fingers round its left edge, thumb on the right edge, palm behind it. The card's centre sits
# where the phone hand's palm is (z -0.07 in the phone frame), so the same grip, wrist and arm poses fit.
CZ = -0.07; CW, CH, CT = 0.2, 0.125, 0.004   # the card in the hand frame (centre z; width, height, thickness)
CFX = -CT / 2 - 0.0006                      # its printed face (towards her)
CDZ = CZ - 0.098                            # card-relative points below were set when the card's centre was at z 0.098
PRINT = Vector((CFX - 0.001, -(390 / 832 - 0.5) * CW, CZ + (0.5 - 440 / 520) * CH))    # "Ikke gyldig hverdage kl. 7-9" on the held card
# real people: the held card shows card_h.png (print moved left of her thumb, small print centred near x 280, 481 px long)
PX, PY, MKW = (280, 460, 0.136 * 481 / 535) if HUM else (390, 440, 0.136)
PRINT = Vector((CFX - 0.001, -(PX / 832 - 0.5) * CW, CZ + (0.5 - PY / 520) * CH))
SIT_K, SIT_XY = 0.74, 1.06                  # seated: the body shorter and a little wider (head and card kept round)
LIFT_C = 0.55                               # arm lift while she shows the card
TINY = (1e-4, 1e-4, 1e-4)

FIGS = []
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P

# ---------- small builders ----------
def alpha_mat(key, strength=1.0, amul=1.0):
    """an image with transparency (dial face, marker, tags, stamp): emission + alpha from the image"""
    name = 'ta_%s_%.2f_%.2f' % (key, strength, amul)
    if name in IMG: return IMG[name]
    img = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True)
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], bs.inputs['Base Color']); nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color'])
    if amul < 1.0:
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = amul
        nt.links.new(ti.outputs['Alpha'], mm.inputs[0]); nt.links.new(mm.outputs[0], bs.inputs['Alpha'])
    else: nt.links.new(ti.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Emission Strength'].default_value = strength; bs.inputs['Roughness'].default_value = 0.4
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m['afk_pro'] = 1; IMG[name] = m
    return m
def decal(name, w, h, key, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), strength=1.0, amul=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength, amul))
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o
def mesh_obj(name, verts, faces, m, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    if parent: o.parent = parent
    return o
def vis(o, on, s=1.0):
    o.scale = (s, s, s) if on and s > 1e-4 else TINY
FACE_X = (math.radians(90), 0, math.radians(-90))      # a plane facing -x (towards the figure that holds it)

def build_dial(name, r, parent=None):
    """the small print as a clock: dark face (tex dial.png: ticks, 12 3 6 9 and the 7), a 7-9 wedge in 12 slices that
    light one after the other, an hour and a minute hand on pivots, a rim. Face in local XY, normal +z, 12 at +y."""
    D = {'root': empty(name, (0, 0, -100), parent)}
    R = D['root']
    cyl(name + '_back', r * 1.02, 0.008, (0, 0, -0.005), M['dark'], R, rot=(0, 0, 0), verts=64)
    decal(name + '_face', 2 * r, 2 * r, 'dial', R, (0, 0, 0.0002), (0, 0, 0), 0.9)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.0, minor_radius=r * 0.045, major_segments=64, minor_segments=10)
    rim = bpy.context.object; rim.name = name + '_rim'; rim.parent = R; rim.data.materials.append(M['metal'])
    wm = mat(name + '_wedge', srgb('#d6453a'), 0.4, emit=srgb('#ff5a48'), es=1.6)
    D['wedge'] = []
    for i in range(12):
        a0 = math.radians(210 + 5 * i); a1 = math.radians(210 + 5 * (i + 1)); rr_ = r * 0.86
        p = lambda a: (rr_ * math.sin(a), rr_ * math.cos(a), 0.0)
        o = mesh_obj(name + '_wg%d' % i, [(0, 0, 0), p(a0), p(a1)], [(0, 1, 2)], wm, R)
        o.location = (0, 0, 0.0012); o.scale = TINY; D['wedge'].append(o)
    hm = mat(name + '_hands', srgb('#f4f1e8'), 0.3, emit=srgb('#fff8e6'), es=0.6)
    D['hour'] = empty(name + '_hp', (0, 0, 0.003), R); box(name + '_hh', (r * 0.07, r * 0.52, r * 0.03), (0, r * 0.22, 0), hm, D['hour'])
    D['min'] = empty(name + '_mp', (0, 0, 0.004), R); box(name + '_mh', (r * 0.05, r * 0.8, r * 0.03), (0, r * 0.36, 0), hm, D['min'])
    cyl(name + '_cap', r * 0.07, r * 0.05, (0, 0, 0.005), M['dark'], R, verts=24)
    return D
def set_dial(D, minutes, wedge_k):
    """minutes after midnight on the hands; wedge_k 0..1 lights the 7-9 slices one after the other"""
    h = (minutes / 60.0) % 12; m = minutes % 60
    D['hour'].rotation_euler = (0, 0, -math.radians(30 * h)); D['min'].rotation_euler = (0, 0, -math.radians(6 * m))
    for i, o in enumerate(D['wedge']):
        k = eb(clamp(wedge_k * 12 - i)); o.scale = (k, k, 1) if k > 1e-3 else TINY

def matte_card(o):
    """paper, not glass: the image materials are glossy (rough 0.35), which veiled the card's black print with the bright
    cabin ceiling; a matte paper finish keeps the print dark and the strip coloured"""
    b = o.active_material.node_tree.nodes.get('Principled BSDF')
    b.inputs['Roughness'].default_value = 0.75
    try: b.inputs['Specular IOR Level'].default_value = 0.0
    except Exception: pass
# The hand that holds the card (Mads 10 Dec 2026, photos: a hand showing a pendlerkort / Rejsekort to someone): the
# card sits deep in the hand at its end on her right (-y). The palm lies against the card's back, the four fingers run
# up behind it side by side and their tips just curl over the top edge; the thumb lies flat up the printed face from
# the lower corner. The small print, the dates and the P stay clear. Slim fingers (radius 12-15 mm).
# Card frame = the phone frame (x thickness, printed face -x; y width, +y = her left; card centre at z = CZ).
def card_hand(name, ph, mat):
    zb, zt = CZ - CH / 2, CZ + CH / 2; ye = -CW / 2; ft = CT / 2      # bottom and top edge, her right end
    nm = {'palm': name + '_hold_hand', 'finger': name + '_hold_fng', 'wrist': name + '_hold_fngW', 'thumb': name + '_hold_fngT'}
    objs = []
    def chain_(pts, rr, tag):
        pts = [Vector(q) for q in pts]
        for q, r in zip(pts, rr): objs.append(sph(nm[tag], r, q, mat, ph))
        for i in range(len(pts) - 1):
            c = cyl(nm[tag], rr[i], 1.0, (0, 0, 0), mat, ph, verts=14, r2=rr[i + 1]); hand.place(c, pts[i], pts[i + 1]); objs.append(c)
    kz = CZ - 0.004                                   # knuckle line, a little under the card's middle
    pc = Vector((ft + 0.021, ye + 0.028, kz - 0.036)); ps = (0.036, 0.088, 0.074)    # palm against the back
    objs.append(box(nm['palm'], ps, pc, mat, ph, bevel=0.016))
    for i, (dy, k) in enumerate([(0.060, 1.0), (0.037, 1.04), (0.014, 0.97), (-0.008, 0.85)]):   # index .. little
        y = ye + dy; r = 0.0135 * k; top = zt + 0.004 - 0.012 * (1 - k)
        chain_([(ft + 0.024, y, kz), (ft + 0.015, y, kz + 0.035 * k), (ft + 0.013, y, top - 0.006), (ft + 0.002, y, top + 0.004), (-ft - 0.009, y, top - 0.004)],
               [r, r * 0.96, r * 0.9, r * 0.84, r * 0.78], 'finger')
    tx = -(ft + 0.0135)                               # thumb pad on the printed face
    chain_([(ft + 0.004, ye + 0.002, zb - 0.026), (tx - 0.004, ye + 0.006, zb - 0.004), (tx, ye + 0.014, zb + 0.016), (tx, ye + 0.024, zb + 0.033)],
           [0.0178, 0.016, 0.0148, 0.0134], 'thumb')
    wl = Vector((ft + 0.026, ye + 0.03, kz - 0.135))
    objs.append(sph(nm['wrist'], hand.HAND['wrR'], wl, mat, ph))
    c = cyl(nm['wrist'], 0.03, 1.0, (0, 0, 0), mat, ph, verts=14, r2=0.034); hand.place(c, wl, pc + Vector((0, 0, -0.02))); objs.append(c)
    return objs, wl
def add_holder(P, name):
    """her pensioner card, a plain card (no holder), in Mads's hand rebuilt for the card's thickness. Card, print and
    card hand are named <name>_hold* so card_mode shows them together and hides the phone and the phone hand."""
    ph = P['ph']
    cb = box(name + '_hold_b', (CT, CW, CH), (0, 0, CZ), M['paper'], ph, bevel=0.0012)
    hc = img_plane(name + '_hold_card', CW * 0.998, CH * 0.996, 'card', ph, (CFX, 0, CZ), FACE_X, strength=0.07); matte_card(hc)
    sk = M['skin'] if 'skin' in M else M['her']
    objs, wl = card_hand(name, ph, sk)
    P['hold'] = [cb, hc] + objs; P['card'] = hc
    P['wrist_phone'] = P['hand_wrist']; P['wrist_card'] = wl
    for o in P['hold']: o['s0'] = list(o.scale); o.scale = TINY     # a finger segment's length is its z scale
def card_mode(P, on):
    """swap the phone and its hand for the card and the card hand (by scale only: nothing but transforms change while
    rendering)"""
    L = LAYERS.get(P['screen'].name, {P['screen'].get('tex'): P['screen']}); cur = P['screen'].get('cur', P['screen'].get('tex'))
    pre = P['ph'].name.replace('_ph', '') + '_hold'
    for o in P['ph'].children:          # every part keeps its own built scale ('s0'): finger segments are stretched cylinders
        if 's0' not in o: o['s0'] = list(o.scale)
    S0 = lambda o: tuple(o['s0'])
    for o in P['ph'].children:
        if o in P['hold'] or o.name.startswith(pre): o.scale = S0(o) if on else TINY
        elif '_scr' in o.name: o.scale = TINY if (on or L.get(cur) is not o) else (1, 1, 1)
        elif o.type == 'LIGHT': continue
        elif o.name.startswith(('d20', 'mk20', 'sl20')): continue
        else: o.scale = TINY if on else S0(o)            # the phone and the phone hand
    P['hand_wrist'] = P['wrist_card'] if on else P['wrist_phone']
    if on:
        P['plight'].data.energy = 0
        # the card hand's wrist sits higher than the phone hand's: end the forearm there (same IK as pose_arm)
        sh = P['shd'].location.copy(); wrist = P['ph'].matrix_basis @ P['hand_wrist']
        el = hand.elbow(sh, wrist, hand.HAND, -1)
        P['elb'].location = el; hand.place(P['arm'], sh, el); hand.place(P['fore'], el, wrist)

def her(name, parent=None):
    """the pensioner: plum coat, grey hair, the phone hand (hand.py v2.1) with the card holder"""
    P = fig(name, M['her'], phone=True)
    sph(name + '_hair', 0.283, (-0.07, 0, 0.07), M['hair'], P['head'], scale=(0.95, 1, 0.72))
    add_holder(P, name)
    if parent: P['root'].parent = parent
    return P
def inspector(name, parent=None):
    P = fig(name, M['uni']); dress_inspector(P)
    sc_ = empty(name + '_scan', (0.3, -0.2, 0.96), P['body']); P['scan'] = sc_
    box(name + '_scan_b', (0.07, 0.14, 0.24), (0, 0, 0), M['dark'], sc_, bevel=0.015)
    box(name + '_scan_w', (0.072, 0.1, 0.06), (0.002, 0, 0.06), mat('scanred', (0.4, 0.02, 0.02), 0.3, emit=(1, 0.15, 0.1), es=4), sc_)
    if parent: P['root'].parent = parent
    return P


# ---------- real people (pipeline3d/humans, HUMANS.md "Actions") ----------
HUMS = []
CK = 1.0      # set below: card-relative camera offsets scale with the card
HSEAT = Bv(0.40, 0.47, 0.89)                # her seat cushion under the hips (GLB seat x 0.45, cushion top 0.89)
AIM = math.radians(-35)                     # she holds the card out forward-right, over the aisle (+ = her left)
CARD_K = human.CARD[0] / CW                 # real card (85.6 mm) / the card the props were laid out on (0.2)
CK = CARD_K if HUM else 1.0
_MX = Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0)))   # old hand frame (x out of the back, y left, z up) -> card face (x right, y up, z out of the print)
def hum(name, char, tints=None, parent=None):
    P = human.build(name, char, 'real', tints=tints, parent=parent); human.tune_poles(P); HUMS.append(P); return P
def card_face_mat():
    m = tex_mat('card_h', 0.07).copy(); m.name = 'tx_card_face'
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Roughness'].default_value = 0.75
    try: b.inputs['Specular IOR Level'].default_value = 0.0
    except Exception: pass
    m['afk_pro'] = 1; return m
def her_h(name, parent=None, phone=False):
    """the pensioner (old_f, plum suit) with her pensioner card in the right hand; 'cf' is a frame on the card's face laid
    out like the old hand frame, scaled to the real card, so the dial, marker and slip keep their old coordinates"""
    P = hum(name, 'old_f', tints={'suit': '#7e5a8e'}, parent=parent)
    human.add_card(P, face_mat=card_face_mat(), color='#e9e6dc')
    cf = empty(name + '_cf', (0, 0, 0), P['card_face'])
    cf.location = -CARD_K * (_MX @ Vector((CFX, 0, CZ))); cf.rotation_euler = _MX.to_euler(); cf.scale = (CARD_K,) * 3
    P['cf'] = cf
    if phone:
        human.add_phone(P)
        P['ph'].scale = TINY
        hs = P['screen']; hs.hide_render = True
        sc_ = img_plane(name + '_scr', human.PHONE[0] - 0.008, human.PHONE[1] - 0.012, 'phone.000', P['ph'], tuple(hs.location), tuple(hs.rotation_euler), 1.0)
        P['screen'] = sc_
        P['plight'] = light(name + '_pl', 'POINT', (0, 0, 0.12), 0, (0.75, 0.85, 1.0), P['ph'], shadow=False, shadow_soft_size=0.05)
        try: P['plight'].visible_glossy = False
        except Exception: pass
    return P
def insp_h(name, parent=None):
    P = hum(name, 'insp_b', parent=parent); human.dress_inspector(P, 'bus'); human.add_scanner(P)
    props.upgrade_scanner(P)      # the shared rugged handheld (pipeline3d/props, Mads yes 10 Dec 2026); one screen image all shot
    return P
def show_obj(o, on):
    o.scale = o.get('s1', (1, 1, 1)) if on else TINY
def walk_d(path, t, t0, speed):
    """lkit.walk's eased distance along the path (the mocap walk's phase follows it) and its speed share 0..1"""
    pts = [Vector(p) for p in path]; total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    acc = 0.5; T = total / speed; tt = clamp(t - t0, 0, T); ta = acc / speed * 2
    if T > 2 * ta:
        vc = total / (T - ta)
        if tt < ta: d = 0.5 * (vc / ta) * tt * tt
        elif tt > T - ta: d = total - 0.5 * (vc / ta) * (T - tt) ** 2
        else: d = vc * (tt - ta / 2)
        k = eio(min(1.0, tt / ta, (T - tt) / ta)) if 0 < tt < T else 0.0
    else: d = total * eio(tt / T) if T > 0 else 0.0; k = math.sin(math.pi * tt / T) if 0 < tt < T else 0.0
    return d, k
def hwalk(P, path, t, t0, speed, ground=None, arms='swing', face0=None, z=None):
    loc, face, bob, tilt, mv = walk(path, t, t0, speed, face0=face0)
    d, k = walk_d(path, t, t0, speed)
    if z is not None: loc = Vector((loc.x, loc.y, z))
    human.pose(P, loc, face, t, walk_k=k, speed=speed, dist=d, ground=ground, arms=arms)
    return loc, face, k
def bus_ground(x0=0.0):
    """kerb 0.15 -> the door step 0.28 -> the cabin floor 0.40 (GLB low-floor bus at the stop; door line y ~ -3.0)"""
    def f(x, y):
        if y < -3.05: return 0.15
        if y < -2.72: return 0.28
        return 0.40
    return f
HOLD = dict(fwd=float(os.environ.get('R20_FWD', '0.24')), up=float(os.environ.get('R20_UP', '0.05')), tilt=float(os.environ.get('R20_TILT', '10')), pole=(0.2, 0.15, -0.7))
CARD_ALIVE = float(os.environ.get('R20_CARD_ALIVE', '0'))   # finger life on her card hand (0 = steady grip)
CARDGRIP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cardgrip.json')
CARDGRIP = json.load(open(CARDGRIP_FILE)) if os.path.exists(CARDGRIP_FILE) else {}
CARDGRIP_NEW = os.environ.get('R20_CARDGRIP_NEW') == '1'   # 1 = ignore cardgrip.json, fit live (for -- cardgrip)
def hold_out(P, lift, aim, fwd, up, tilt, side='r', name='card', pole=(0.0, 0.55, -0.55)):
    """human.hold_card for her seat, with the held-out spot and card tilt free, so the wrist can stay in a human range
    (Mads 11 Dec 2026: "the wrist looks broken ... it has to look human"): fwd/up from the shoulder (m, along aim / up),
    tilt (degrees, + = the card's top leans towards the viewer, print a little down)"""
    rest = P['rest']; sgn = 1 if side == 'l' else -1
    co = human._card_off(P, name); sh = human._torso(P, rest['upperarm_' + side])
    d = Vector((math.cos(aim), math.sin(aim), 0)); upv = Vector((0, 0, 1)); tr = math.radians(tilt)
    C1 = sh + d * fwd + Vector((0, 0, up))
    r1 = human._frame(upv * math.cos(tr) + d * math.sin(tr), d * math.cos(tr) - upv * math.sin(tr))
    if P.get('seated', 0) > 0.5: C0 = P['thigh_top'][side] + Vector((0.03, -sgn * 0.03, 0.03))
    else: C0 = Vector((0.24, sgn * 0.13, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z) + 0.06))
    r0 = human._frame(Vector((1, -sgn * 0.3, 0)), Vector((0.2, -sgn * 0.15, 1)))
    u = human._ss(lift)
    C = C0.lerp(C1, u) + Vector((0, 0, 0.05 * math.sin(math.pi * u)))
    r3 = human._hand_r(P, name, human._mix_r(r0, r1, u))
    human._arm_to(P, side, C - r3 @ co, r3, Vector((-0.3 + 0.2 * u + pole[0] * u, sgn * pole[1], sh.z + pole[2])))
    a_ = human.ALIVE; human.ALIVE = CARD_ALIVE     # Mads 18 Dec 2026 ("the lady's hand is twitching a lot"): the living
    try:                                            # drift fed into the grip fit made her ring/little finger flip between
        human._grip_card(P, side, name)             # two fits (up to 57 mm in one frame and back); a card held in a
        g_ = CARDGRIP.get(side) if not CARDGRIP_NEW else None   # steady grip has no finger drift, and
        if g_:                                      # the fit itself still flipped on single frames: so ONE fit, solved in
            pb_ = P['arm'].pose.bones               # the cloud (-- cardgrip) and kept in cardgrip.json, the same on every
            for n_, q_ in g_['q'].items():          # frame and in every PC process (the card never moves in her hand)
                pb_[n_].rotation_mode = 'QUATERNION'; pb_[n_].rotation_quaternion = Quaternion(q_)
            P[name].location = Vector(g_['loc']); P.setdefault('grasp_placed', set()).add(P[name].name)
            P.setdefault('held', {})[side] = ([P[name]], 'show'); bpy.context.view_layer.update()
        else: human._fit(P, side, P[name], 'show')
    finally: human.ALIVE = a_
# joint limits: the people kit's limits.py (PR 27, c3d0be6): _arm_to fixes the wrist itself; -- check runs limits.check
def lap_l(P, k):
    """her free left hand: hanging at her side (k 0) -> resting on her thigh (k 1), position and turn blended, so the
    wrist never snaps or overbends while she sits down (human._lap_hand jumps straight to the thigh)"""
    side, sgn = 'l', 1; rest = P['rest']
    r_l = human._frame(Vector((1.0, -sgn * 0.25, -0.15)), Vector((0.1, -sgn * 0.15, -1.0)))
    w_l = P['thigh_top'][side] + Vector((0.0, -sgn * 0.02, 0.02)) - r_l.col[1] * (human._hand_len(P, side) * 0.9)
    sh = human._torso(P, rest['upperarm_' + side])
    r_h = human._frame(Vector((0.15, 0.0, -1.0)), Vector((0.0, -sgn, 0.0)))
    w_h = sh + Vector((0.03, sgn * 0.04, -0.50))
    kk = eio(max(0.0, min(1.0, k)))
    human._arm_to(P, side, w_h.lerp(w_l, kk), human._mix_r(r_h, r_l, kk), Vector((-0.45, sgn * 0.55, rest['upperarm_' + side].z - 0.45)))
    human.relax(P, side, 0.8)
def seated_h(P, t, k=1.0, lift=1.0):
    """her in her seat, the left hand in the lap, the card in the right: lift 0 resting, 1 held out towards AIM"""
    human.sit(P, HSEAT, 0.0, t, FL, 1.0, hands='keep'); lap_l(P, 1.0)
    hold_out(P, lift * k, AIM, **HOLD)
    human.look(P, 0.12, -0.25)
    eyes_on(P, t, S.get('in_insp'))                       # living eyes (PR 42): she watches the inspector she shows the card to
HER_IDLE = float(os.environ.get('R20_HER_IDLE', '1.0'))   # her standing weight shift (PR 42); full since main e1c8d27 fixed old_f's thigh twist
def eyes_on(P, t, who=None, pt=None, reading=False):
    """face.life with a real target: another figure's head (if that figure is in the scene) or a world point"""
    tgt = pt
    if tgt is None and who is not None and who['root'].matrix_world.translation.z > -20:
        bpy.context.view_layer.update(); tgt = who['head'].matrix_world.translation.copy() + Vector((0, 0, 0.06))
    face.life(P, t, look_at=tgt, reading=reading)
DRV_DX, DRV_Z = -0.08, 0.89     # driver: seat a little behind the dummy's middle, cushion height as the passenger seats (tuned on stills)
EXTRA_SEATS = [(Bv(-0.42, 0.86, 0.89), 'pax_m', {'shirt': '#5a6e7a'}), (Bv(-1.22, 0.47, 0.89), 'com_f', {'suit': '#a8814f'}),
               (Bv(-2.02, -0.47, 0.89), 'pax_f2', {'shirt': '#3e8e63', 'tee': '#3e8e63'})]
def joint_angles(P_):
    """degrees, relative to the rest pose: wrist flexion (+ = towards the palm), deviation (+ = towards the thumb),
    twist of the hand against the forearm; elbow bend (0 = straight)"""
    pb = P_['arm'].pose.bones; out = {}
    for side in ('l', 'r'):
        fo, ha, up = pb['lowerarm_' + side], pb['hand_' + side], pb['upperarm_' + side]
        R = (fo.matrix.to_3x3().inverted() @ ha.matrix.to_3x3())
        R0 = (fo.bone.matrix_local.to_3x3().inverted() @ ha.bone.matrix_local.to_3x3())
        D = R0.inverted() @ R                      # the hand's turn away from its rest pose, in the rest hand frame
        v = D @ Vector((0, 1, 0)); x = D @ Vector((1, 0, 0))
        flex = math.degrees(math.atan2(v.z, v.y)); dev = math.degrees(math.atan2(v.x, v.y))
        # twist: the hand's x axis about its own y, after taking out the swing
        sw = Vector((0, 1, 0)).rotation_difference(v).to_matrix(); xs = sw @ Vector((1, 0, 0))
        tw = math.degrees(math.atan2(xs.cross(x).dot(v), xs.dot(x)))
        e = math.degrees(up.matrix.to_3x3().col[1].angle(fo.matrix.to_3x3().col[1]))
        bend = math.degrees(fo.matrix.to_3x3().col[1].angle(ha.matrix.to_3x3().col[1])) - math.degrees(fo.bone.matrix_local.to_3x3().col[1].angle(ha.bone.matrix_local.to_3x3().col[1]))
        out[side] = {'bend': bend, 'flex': flex, 'dev': dev, 'twist': tw, 'elbow': e}
    return out
def glass_tint():
    """look=1's shared 'bus_glass' (tint 0.02/0.025/0.03, transmission 1) turns the windows into near-black mirrors: a light
    grey-green tint lets the street show through and the cabin read from outside (method note from Reel 22, 11 Dec 2026)"""
    m = bpy.data.materials.get('bus_glass')
    if m is None or not m.use_nodes: return
    b = m.node_tree.nodes.get('Principled BSDF')
    if b: b.inputs['Base Color'].default_value = (0.55, 0.6, 0.6, 1.0)
# ---------- build ----------
def build(ids, mblur):
    LOG['sets'] = ['street', 'busin', 'desk']
    base16(mblur)
    lf.extra_materials()
    M['uni'] = M.get('uni') or mat('uni2', srgb('#1f3550'), 0.5)
    M['her'] = mat('her', srgb('#a874bd'), 0.42)
    M['hair'] = mat('hair', srgb('#cfcdc8'), 0.7)
    S['props'] = []
    # street: bus 4A with walk-in doorways, its line number front and side, the stop's real-time display
    B = build_bus('Bus'); S['bus'] = B
    glass_tint()
    import look
    for n, o in B.get('parts', {}).items():      # the GLB bus's line signs show 4A
        if n.startswith('sign_'): o.data.materials.clear(); o.data.materials.append(look.display('bus4a_' + n, o, os.path.join(HERE, 'tex', 'sign4a'), 6.0))
    for o in list(bpy.data.objects):              # the GLB stop's timetable: line 4A (look.py's default says 7A)
        if o.name.split('.')[0] == 'timetable' and o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(look.display('tt4a_' + o.name, o, os.path.join(HERE, 'tex', 'timetable4a'), 0.5))
    dbox = box('disp_box', (0.74, 0.1, 0.3), DISP + Vector((0, 0.04, 0)), M['dark'], bevel=0.02)
    S['disp'] = img_plane('disp_scr', 0.66, 0.227, 'disp.0825', None, DISP + Vector((0, -0.012, 0)), (math.radians(90), 0, 0), strength=1.5)
    body = B['body']
    if HUM:
        S['st_you'] = her_h('st_you', phone=True)
        S['st_insp'] = insp_h('st_insp')
        S['st_wait'] = [hum('st_w0', 'pax_f', {'sweater': '#f6c419'}), hum('st_w1', 'pax_m')]
        S['in_you'] = her_h('in_you', body)
        S['in_insp'] = insp_h('in_insp', body)
        S['extras'] = [(hum('ex_in%d' % i, ch, tn, body), at) for i, (at, ch, tn) in enumerate(EXTRA_SEATS)]
        drv = S['bus'].get('parts', {}).get('driver')
        if drv is not None:      # the GLB's white driver dummy -> a real person in the driver's seat (body space)
            bpy.context.view_layer.update(); iv = body.matrix_world.inverted()
            bb = [iv @ (drv.matrix_world @ Vector(c)) for c in drv.bound_box]
            mn = Vector([min(v[i] for v in bb) for i in range(3)]); mx = Vector([max(v[i] for v in bb) for i in range(3)])
            LOG['driver_bb'] = [[round(v, 3) for v in mn], [round(v, 3) for v in mx]]
            drv.hide_render = True; drv.hide_viewport = True
            S['driver'] = (hum('drv_h', 'pax_m', {'shirt': '#c9d3dc'}, body), Vector(((mn.x + mx.x) / 2 + DRV_DX, (mn.y + mx.y) / 2, DRV_Z)))
    else:
        S['st_you'] = her('st_you')
        S['st_insp'] = inspector('st_insp')
        S['st_wait'] = [fig('st_w%d' % i, M[mm]) for i, mm in enumerate(('pE', 'pB'))]
        # bus interior: her (walks, sits), the inspector, three seated passengers
        S['in_you'] = her('in_you', body)
        S['in_insp'] = inspector('in_insp', body)
        S['extras'] = []
        for (sx, sy), mm in zip(((-0.35, 0.98), (-1.15, 0.52), (-1.95, -0.52)), ('pC', 'pB', 'pD')):   # GLB seats behind her
            e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = body; slim(e); S['extras'].append((e, Bv(sx + 0.08, sy - math.copysign(0.12 if abs(sy) > 0.9 else 0.04, sy), 0.90)))   # window seat: off the wall
    # a soft key over her seat (the cabin light is broad; this models her and the card)
    kl = light('you_key', 'AREA', tuple(SEAT + Vector((0.9, -0.35, 1.75))), 22, (1.0, 0.92, 0.8), body, size=0.8, shadow=True)
    kl.rotation_euler = (math.radians(35), math.radians(-30), math.radians(-60))
    # the dial that rises off the card in her hand, and the slip that lands on it (both ride on her phone hand)
    ph = S['in_you']['cf'] if HUM else S['in_you']['ph']
    S['hdial'] = build_dial('d20h', 0.052, ph)
    S['hmark'] = decal('mk20h', MKW, 0.017, 'marker', ph, PRINT, FACE_X, 0.45, 0.5); S['hmark'].scale = TINY
    S['hslip'] = img_plane('sl20h', 0.17, 0.238, 'slip', ph, (0, 0, -100), FACE_X, strength=0.4)
    box('sl20h_b', (0.17, 0.238, 0.002), (0, 0, -0.0014), M['paper'], S['hslip'])
    # the desk: her letter, the two arguments, the card, the dial, the slip, the TABT stamp
    S['dk'] = set_desk()
    S['letter'] = slip('d_letter', 'letter', w=0.45, h=0.6)
    S['dcard'] = img_plane('d_card', 0.416, 0.26, 'card_h' if HUM else 'card', None, (0, 0, -100), strength=0.45); matte_card(S['dcard'])
    box('d_card_b', (0.416, 0.26, 0.006), (0, 0, -0.0035), M['paper'], S['dcard'], bevel=0.002)
    S['dslip'] = slip('d_slip', 'slip', w=0.3, h=0.42)
    S['ddial'] = build_dial('d20d', 0.12)
    S['marks'] = [decal('d_mk%d' % i, 0.36, 0.05, 'marker', S['letter'], (0, 0, -100), (0, 0, 0), 0.4, 0.5) for i in range(2)]
    S['tags'] = [decal('d_tag%d' % i, 0.3, 0.067, k, None, (0, 0, -100), (0, 0, 0), 1.0) for i, k in enumerate(('tag.ny', 'tag.stop'))]
    sm = mat('strike', srgb('#d6453a'), 0.4, emit=srgb('#ff4a3a'), es=2.0)
    S['strikes'] = [box('d_strike%d' % i, (0.3, 0.012, 0.003), (0, 0, -100), sm) for i in range(2)]
    S['stamp'] = decal('d_stamp', 0.34, 0.094, 'stamp', None, (0, 0, -100), (0, 0, 0), 1.6)
    S['props'] += [S['letter'], S['dcard'], S['dslip'], S['stamp']] + S['tags'] + S['strikes']
    lift_desk()
    lay_desk()
    S['cams'] = make_cams(); S['clip0'] = S['cam'].data.clip_start
    # Codex review 17 Dec: the exit pushed through the OLD card-relative slip point; aim it at the hero slip
    sg_ = [c for c in S['cams'] if c.name == 'card'][0]; hp_, _, _, hn_ = hero_bus('slip')
    sg_.exit.s = CAM.V(tuple(hp_)); sg_.exit.n = CAM.V(tuple(hn_))
    # Mads 17 Dec 2026: a smooth cut card -> desk. The card shot ends on the whole fine filling the frame (not pushed
    # into blank paper); the desk shot opens on the same fine, the same size and place on screen, lying on the table,
    # and the camera pulls back up and slides down the table to the letter in one decelerating move.
    bpy.context.view_layer.update()
    _, _, hf_, _ = hero_bus('slip'); w_h = 0.17 * S['hslip'].parent.matrix_world.to_scale().x * hf_
    sg_.exit.d = w_h * sg_.exit.A.lens / (FILL * 20.25)
    dk_ = [c for c in S['cams'] if c.name == 'desk'][0]; ds_ = S['dslip'].matrix_world
    w_d = 0.3 * ds_.to_scale().x; dk_.enter.s = CAM.V(tuple(ds_.translation)); dk_.enter.d = 1.04 * w_d * dk_.enter.B.lens / (FILL * 20.25)     # x1.04: the desk view is tilted 8.5 deg, so its near edge looks bigger
    LOG['cut_card_desk'] = dict(card_end_m=round(float(sg_.exit.d), 3), desk_start_m=round(float(dk_.enter.d), 3), w_hero=round(w_h, 3), w_desk=round(w_d, 3))

# ---------- poses ----------
def park():
    for P in FIGS:
        P['root'].location = (0, 0, -100); P['root'].scale = (1, 1, 1)
        if 'ph' in P:
            P['ph'].scale = (1, 1, 1); P['head'].scale = (1, 1, 1); card_mode(P, False)
            for o in P['body'].children:
                if o.name.startswith('pw_body'): o.scale = (1, 1, 1)
        for o in P['mesh']: o.hide_render = False
        pose_arm(P)
    for P in HUMS:
        P['root'].location = (0, 0, -100); P['root'].scale = (1, 1, 1)
        if 'card' in P: P['card'].scale = (1, 1, 1)
        if 'ph' in P and 'cf' in P: P['ph'].scale = TINY; P['plight'].data.energy = 0
    S['hdial']['root'].location = (0, 0, -100); vis(S['hmark'], False); S['hslip'].location = (0, 0, -100)
    for e, at in S.get('extras', []): e['root'].location = (0, 0, -100)

def stand(P, loc, face, t, seed=0.0):
    b, tl = idle(t, seed); pose_pawn(P, loc, face, b, tl)
def sit(P, loc_stand, face_stand, u, t):
    """standing (u 0) -> seated (u 1): she backs onto the seat, the body shortens (her head stays about level), a
    soft settle at the end. Head and phone hand are counter-scaled so the card is never squashed."""
    e = eio(u); land = math.sin(math.pi * rm(u, 0.75, 1.0)) * 0.04
    # x (back towards the backrest) leads, y (in from the aisle) follows: in from the aisle at x 0.95 her side touched
    # the back of the seat in front (x 1.14, cloud clip check 10 Dec)
    a0 = Vector(loc_stand); ex = eio(rm(u, 0.0, 0.6)); ey = eio(rm(u, 0.2, 1.0))
    loc = Vector((lerp(a0.x, SEAT.x, ex), lerp(a0.y, SEAT.y, ey), lerp(FL, SEAT.z, e)))
    k = lerp(1.0, SIT_K, e) - land * 0.5; sxy = lerp(1.0, SIT_XY, e)
    pose_pawn(P, loc, smooth_angle(face_stand, 0.0, e), 0.0, -0.06 * math.sin(math.pi * e))
    P['body'].scale = (sxy, sxy, k)
    for o in P['body'].children:          # seated pawns are slimmer (lkit.slim): clear of the wall and the back rests
        if o.name.startswith('pw_body'): sl = lerp(WALK_SL, 0.78, e); o.scale = (sl, sl, 1.0)
    P['head'].scale = (1 / sxy, 1 / sxy, 1 / k); P['ph'].scale = (1 / sxy, 1 / sxy, 1 / k)
SHOW_YAW = math.radians(156)
WALK_SL = 0.88      # her coat a touch slimmer in the 0.6 m bus aisle (seated 0.78, as lkit.slim)
def show_card(P, k):
    """she holds the card out towards the aisle with its face turned to the inspector (k 0..1 from the normal grip:
    the card turns as it comes up). The arm follows by the same two-bone IK as pose_arm."""
    pose_arm(P, lift=0.32 * min(1.0, 1.8 * k), reach=0.75 * k)     # up first, then out: over the seat back in front
    if k <= 0: return
    ph = P['ph']; ph.location.y -= 0.14 * k; ph.location.z += 0.02 * k
    e = ph.rotation_euler; ph.rotation_euler = (e.x, e.y * (1 - 2 * k), e.z + SHOW_YAW * k)
    H = hand.HAND; h = P['h']
    sh = Vector((0.02, -abs(H['shY']), H['shZ'] * h)); wrist = ph.matrix_basis @ P['hand_wrist']
    el = hand.elbow(sh, wrist, H, -1)
    P['shd'].location = sh; P['elb'].location = el; hand.place(P['arm'], sh, el); hand.place(P['fore'], el, wrist)
def seated(P, t, k=1.0):
    sit(P, SEAT_FRONT, 0.0, 1.0, t)
    P['body'].location.z += 0.006 * math.sin(t * 1.9)          # breathing, so she never freezes
    show_card(P, k)

def pose_street_bus(t, arrive=None, close=None, go=None):
    """bus 4A at the stop (x 0): rolls in and stops at `arrive`, doors open, close at `close`, pulls away at `go`"""
    x = 0.0; pitch = 0.0
    if arrive is not None and t < arrive: x = -0.5 * 5.0 * (arrive - t) ** 2; pitch = 0.012 * rm(t, arrive - 1.2, arrive - 0.1)
    if go is not None and t >= go: dt = t - go; x = 1.7 * dt * dt + 0.3 * dt; pitch = -0.014 * math.sin(rm(t, go, go + 1.0) * math.pi)
    door = 1.0 if close is None else 1.0 - eio(rm(t, close, close + 0.35))
    if arrive is not None: door *= eio(rm(t, arrive + 0.1, arrive + 0.5))
    after = t - arrive if arrive is not None else -1
    dz = -0.02 * math.exp(-after * 4.5) * math.cos(after * 13) if after > 0 else 0.0
    pose_bus(S['bus'], x, x, pitch=pitch, dz=dz, door=door)
    return x
def walk_board(P, t, path, t_board, speed=1.3, ride_x=0.0, face_end=math.radians(90)):
    """walk the path to the kerb so she arrives at t_board, then two real steps up into the bus; once on, she rides
    with it"""
    plen = sum((Vector(path[i + 1]) - Vector(path[i])).length for i in range(len(path) - 1))
    if t < t_board:
        loc, face, bob, tilt, mv = walk(path, t, t_board - plen / speed, speed=speed)
        pose_pawn(P, loc, face, bob, tilt); return
    loc, bob, sq, ub = board(t, t_board, KERB, INBUS, 0.13, 0.25)      # low-floor GLB bus: floor at 0.40
    pose_pawn(P, loc + Vector((ride_x, 0, 0)), face_end, bob, -0.12 * math.sin(ub * math.pi), 1.0, sq)
def waiting(t):
    for i, w in enumerate(S['st_wait']):
        loc = Vector((-3.4 - 1.6 * i, -5.65 + 0.15 * i, 0.15)); face = math.radians(70 + 20 * i)
        if HUM: human.pose(w, loc, face, t + 1.7 * i, 0.0)
        else: stand(w, loc, face, t, i)
def hwalk_board(P, t, path, t_board, speed=1.3, ride_x=0.0, arms='swing'):
    """real people: walk the path to the kerb so they reach it at t_board, then on through the door, up the step
    and onto the cabin floor (human.pose ground=); once on board they ride with the bus"""
    path = [Vector(p) for p in path]
    plen = sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))
    full = path + [INBUS]
    loc, face, k = hwalk(P, full, t, t_board - plen / speed, speed, ground=bus_ground(), arms=arms, z=0.15)
    if t > t_board: P['root'].location.x += ride_x
    ankle_fit(P)
def ankle_fit(P, lim=None):
    """joint limits (PR 27): on the bus step the IK leg can tip the shin so far over the flat-planted foot that the
    ankle passes its range (send 35.33 / 35.60: the foot twisted 32-35 deg on the shin while she turns into the door, limit 30). Ease that foot's Copy Rotation (flat on the
    floor) just enough that the ankle stays in range: the heel lifts a little, as a real foot does on a high step."""
    arm = P['arm']; ms, mt = limits.CONE['foot']; ms -= 2.0; mt -= 2.0
    def over(n):                                 # past the swing (bend) or the twist (the foot turned on the shin)
        sw, tw = limits.swing_twist(limits.deviation(arm, n)); a = math.degrees(sw.angle); a = 360 - a if a > 180 else a
        return max(a - ms, abs(math.degrees(tw)) - mt)
    bpy.context.view_layer.update()
    for sd in ('l', 'r'):
        n = 'foot_' + sd; c = arm.pose.bones[n].constraints.get('Copy Rotation')
        if os.environ.get('R20_DBG'): print('ANKLE', P['root'].name, n, None if c is None else round(c.influence, 2), round(over(n), 1))
        if c is None or c.influence <= 0 or over(n) <= 0: continue
        lo, hi = 0.0, c.influence
        for _ in range(7):                       # bisect the influence: as flat as the ankle allows
            mid = (lo + hi) / 2; c.influence = mid; bpy.context.view_layer.update()
            if over(n) > 0: hi = mid
            else: lo = mid
        c.influence = lo; bpy.context.view_layer.update()

def in_scene(t, x, moving=True):
    """inside the GLB bus at street x (doors shut): it rides along the street, a small engine shake when moving"""
    env('day')
    bob = (0.003 * math.sin(t * 6.3) + 0.0015 * math.sin(t * 10.1)) if moving else 0.0
    pose_bus(S['bus'], x, x, pitch=0.002 * math.sin(t * 1.9) if moving else 0.0, dz=bob, door=0.0)
    for i, (e, at) in enumerate(S['extras']):
        if HUM: human.sit(e, at, 0.0, t + 1.3 * i, FL, 1.0, hands='lap'); human.look(e, 0.1 + 0.05 * i, 0.15 * (i - 1))
        else: pose_pawn(e, at, 0.0)
def insp_in_aisle(t):
    P = S['in_insp']; face = math.atan2(SEAT.y - INSP_AT.y, SEAT.x - INSP_AT.x)
    if HUM:
        human.pose(P, INSP_AT, face, t, 0.0, arms='keep_r', bend=0.08)
        human.hold_scanner(P, 0.35 + 0.03 * math.sin(t * 2.3))
        bpy.context.view_layer.update(); eyes_on(P, t, pt=S['in_you']['card'].matrix_world.translation.copy(), reading=True)   # he reads her card
        return
    stand(P, INSP_AT, face, t, 1.3)
    P['scan'].location = (0.42, -0.2, 0.96 + 0.01 * math.sin(t * 2.3))

def hand_card(t, t_off=None):
    """the card scene in her hand: the marker over the small print, the dial rising off it, the wedge, the sweep,
    then the slip landing on top"""
    P = S['in_you']
    if not HUM: card_mode(P, True)
    mk = eo(rm(t, A['mark'] - 0.05, A['mark'] + 0.3))
    if mk > 0: S['hmark'].scale = (max(mk, 1e-3), 1, 1); S['hmark'].location = PRINT + Vector((0, MKW / 2 * (1 - mk), 0))
    D = S['hdial']; ku = eb(rm(t, A['lift'] - 0.05, A['lift'] + 0.55))
    if ku > 0:
        R = D['root']; R.location = PRINT.lerp(Vector((-0.075, 0.0, 0.142 + CDZ)), eo(min(1, ku))); s = max(ku, 1e-3); R.scale = (s, s, s)
        R.rotation_euler = FACE_X
        mins = 7 * 60 + 85 * eio(rm(t, A['sweep'], A['land']))
        set_dial(D, mins, rm(t, A['wedge'], A['wedge'] + 0.5))
    ks = rm(t, A['slip'] - 0.32, A['slip'])
    if ks > 0:
        e = ks * ks; o = S['hslip']
        rest = Vector((-0.11, 0.022, 0.10 + CDZ)); start = Vector((-0.18, -0.7, 0.35 + CDZ))
        o.scale = (1, 1, 1); o.location = start.lerp(rest, e); o.rotation_euler = (math.radians(90) + 0.6 * (1 - e), 0.5 * (1 - e), math.radians(-90) + math.radians(5) * e)
    if A['slip'] <= t: D['root'].location = (0, 0, -100)
    # Mads 16 Dec 2026: "I can not see the clock nor the fine very clearly, as they are stuck to the surface of the
    # card, which makes it blurred and points away from the viewer" -> as each rises / lands it blends to a fixed HERO
    # pose: square to the lens axis, on the focus plane, towards the frame centre (hero_bus). The dial and the slip are
    # blended separately while they overlap (Codex review 17 Dec: the slip snapped at 18.49 s); the focus slides from
    # the dial to the slip on the slip's own curve (pose()).
    hd = to_hero(D['root'], eio(min(1.0, ku)), 'dial') if (ku > 0 and t < A['slip']) else None
    kss = eio(ks) if ks > 0 else 0.0
    hs = to_hero(S['hslip'], kss, 'slip') if ks > 0 else None
    if hd and hs: S['_hero'] = (hd[0].lerp(hs[0], kss), max(hd[1], hs[1]))
    else: S['_hero'] = hs or hd
FILL = float(os.environ.get('R20_FILL', '0.92'))     # how much of the frame width the fine fills at the card -> desk cut
DESK_IN = float(os.environ.get('R20_DESK_IN', '1.4'))
HERO_NUDGE = dict(dial=float(os.environ.get('R20_DIAL_NUDGE', '0.012')), slip=float(os.environ.get('R20_SLIP_NUDGE', '0.03')))
HERO_CENTER = dict(dial=float(os.environ.get('R20_DIAL_CENTER', '0.42')), slip=float(os.environ.get('R20_SLIP_CENTER', '0.62')))
HERO_SIZE = dict(dial=float(os.environ.get('R20_DIAL_SIZE', '0.9')), slip=float(os.environ.get('R20_SLIP_SIZE', '0.7')))
_HERO = {}
def hero_bus(kind):
    """the hero pose in bus-body space, the same on every frame (stills and the sequence agree): from the card camera
    without shake at the moment the object arrives (dial: risen, slip: landed), the object's rest point on the card
    at the seated pose (card_frame) moved along its line of sight towards the frame centre onto the focus plane, its
    face square to the lens axis (not turned at the camera's position). Returns (centre, rotation, size factor, normal)."""
    if kind in _HERO: return _HERO[kind]
    tref = A['lift'] + 0.55 if kind == 'dial' else A['slip']
    loc, tgt, lens, fs, foc, shk = CAM.at(S['cams'], tref)
    C, T, Fo = Vector(tuple(loc)), Vector(tuple(tgt)), Vector(tuple(foc))
    vd = (T - C).normalized(); fd = (Fo - C).dot(vd)
    p0 = S['K'][kind]; d0 = (p0 - C).length
    ray = (p0 - C).normalized().lerp(vd, HERO_CENTER[kind]).normalized()
    d1 = (fd - HERO_NUDGE[kind]) / max(0.2, ray.dot(vd)); p1 = C + ray * d1
    zf = -vd; up = Vector((0, 0, 1)); xf = up.cross(zf).normalized(); yf = zf.cross(xf)
    _HERO[kind] = (p1, Matrix((xf, yf, zf)).transposed().to_quaternion(), (d1 / d0) * HERO_SIZE[kind], zf.copy())
    return _HERO[kind]
def to_hero(o, k, kind):
    """blend o (face = local +z, top = local +y) from where the card puts it (k 0) to its hero pose (k 1); returns its
    world centre and k"""
    bpy.context.view_layer.update()
    mw = S['bus']['body'].matrix_world; p1b, q1b, f, _ = hero_bus(kind)
    M0 = o.matrix_world.copy(); s_full = o.parent.matrix_world.to_scale() if o.parent else Vector((1, 1, 1))
    p1 = mw @ p1b; q1 = mw.to_quaternion() @ q1b; s1 = s_full * f
    o.matrix_world = Matrix.LocRotScale(M0.translation.lerp(p1, k), M0.to_quaternion().slerp(q1, k), M0.to_scale().lerp(s1, k))
    return (o.matrix_world.translation.copy(), k)

def pose_hook(t):
    in_scene(t, 40.0 + t * 6.5)
    if HUM: seated_h(S['in_you'], t)
    else: seated(S['in_you'], t)
    hand_card(t)
    insp_in_aisle(t)
def pose_board(t):
    env('day'); x = pose_street_bus(t, A['arrive1'], A['close1'], A['go1']); waiting(t)
    P = S['st_you']
    if HUM:
        hwalk_board(P, t, [Vector((3.95, -5.35, 0.15)), Vector((2.85, -4.3, 0.15)), KERB], A['board1'], ride_x=x, arms='keep_r')
        human.hold_card(P, 0.0, AIM); return
    card_mode(P, True); pose_arm(P, lift=0.1)
    walk_board(P, t, [Vector((3.95, -5.35, 0.15)), Vector((2.85, -4.3, 0.15)), KERB], A['board1'], ride_x=x)
def pose_seat(t):
    dt = max(0.0, t - A['go1']); in_scene(t, 0.9 * dt * dt + 0.3 * dt, True)      # pulling away from the stop she got on at
    P = S['in_you']
    if HUM: return seat_h(P, t)
    card_mode(P, True)
    if t < A['sit0']:
        # a careful pace in a moving bus, down the middle of the aisle (it is 0.6 m wide between the seat rows)
        path = [DOOR_IN, Bv(3.2, -0.03, FL), Bv(1.2, -0.01, FL), SEAT_FRONT]; sp = 0.9
        plen = sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))
        loc, face, bob, tilt, mv = walk(path, t, A['sit0'] - 0.1 - plen / sp, sp, face0=math.radians(90))
        # she turns round through the open middle doorway side (-y), not with the card hand through her own seat row
        face = face % (2 * math.pi)       # walking she faces about pi; unwrapped so the angle never jumps by 2 pi
        face = lerp(face, 2 * math.pi, eio(rm(t, A['sit0'] - 0.5, A['sit0'])))
        pose_pawn(P, loc, face, bob, tilt)
        for o in P['body'].children:
            if o.name.startswith('pw_body'): o.scale = (WALK_SL, WALK_SL, 1.0)
    else: sit(P, SEAT_FRONT, 0.0, rm(t, A['sit0'], A['sit1']), t)
    # the card stays in the normal grip down the 0.6 m aisle (held out it would cut through the seats) and turns out
    # once she is down, facing us
    ks = eio(rm(t, A['sit1'] - 0.1, A['sit1'] + 0.5)); show_card(P, ks)
    if ks <= 0:      # the card drawn in to her chest while she turns round between the seat rows
        pose_arm(P, reach=-0.3 * math.sin(math.pi * rm(t, A['sit0'] - 0.75, A['sit0'] + 0.15)))
def seat_h(P, t):
    """real people: down the aisle from the front door (card resting in her hand), a turn through the aisle side, she
    sits down; the card stays resting in her hand (it is held out only in the card shot, when the inspector is there)"""
    sp = 0.9; t_sit = A['sit0'] - 0.45                       # the sit itself: t_sit .. sit1 (~0.85 s)
    path = [DOOR_IN, Bv(3.2, -0.03, FL), Bv(1.2, -0.01, FL), SEAT_FRONT]
    plen = sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))
    if t < t_sit:
        loc, face, bob, tilt, mv = walk(path, t, t_sit - 0.15 - plen / sp, sp, face0=math.radians(90))
        d, k = walk_d(path, t, t_sit - 0.15 - plen / sp, sp)
        face = face % (2 * math.pi)
        face = lerp(face, 2 * math.pi, eio(rm(t, t_sit - 0.55, t_sit + 0.1)))      # she turns round through the aisle side (-y)
        human.pose(P, Vector((loc.x, loc.y, FL)), face, t, walk_k=k, speed=sp, dist=d, arms='keep_r', idle=HER_IDLE)
        hold_out(P, 0.0, AIM, **HOLD)
        return
    u = rm(t, t_sit, A['sit1'])
    face = lerp(math.radians(330), 2 * math.pi, eio(rm(t, t_sit - 0.55, t_sit + 0.1)))
    seat = Vector((lerp(SEAT_FRONT.x, HSEAT.x, eio(u)), lerp(SEAT_FRONT.y, HSEAT.y, eio(u)), HSEAT.z))
    human.sit(P, seat, face, t, FL, eio(u), hands='keep'); lap_l(P, u)
    # Mads 16 Dec 2026: "when she sits down, she already shows the card, which makes no sense as there is no
    # controller" -> the card stays resting in her hand on her lap; she only holds it out once the inspector is there
    # (the card shot)
    hold_out(P, 0.0, AIM, **HOLD)
    bpy.context.view_layer.update(); eyes_on(P, t)
import contextlib
@contextlib.contextmanager
def still_hand():
    """no living finger drift for a hand that holds something steady (Mads 18 Dec 2026: "the lady's hand is twitching
    a lot": the drift fed into the grip fit flips the ring and little finger between fits from frame to frame)"""
    a_ = human.ALIVE; human.ALIVE = CARD_ALIVE
    try: yield
    finally: human.ALIVE = a_
def stop_h(P, t, x):
    """the next morning: at the stop with her phone (the ticket bought on the phone), then she boards"""
    P['ph'].scale = (1, 1, 1); P['card'].scale = TINY
    ok = t >= A['buy']
    if t < A['walk3']:
        human.pose(P, STOP, math.radians(90), t, 0.0, arms='keep_r', idle=HER_IDLE)
        with still_hand(): human.hold_phone(P, lift=0.45 + (0.06 * math.sin(rm(t, A['buy'], A['buy'] + 0.3) * math.pi) if ok else 0.0))
        phone_state(P, 'phone.001' if ok else 'phone.000', 'ok' if ok else None, t)
        bpy.context.view_layer.update(); eyes_on(P, t, pt=P['ph'].matrix_world.translation.copy(), reading=True)   # both eyes on the screen
    else:
        hwalk_board(P, t, [STOP, KERB], A['board3'], speed=1.25, ride_x=x, arms='keep_r')
        with still_hand(): human.hold_phone(P, lift=0.45 * (1 - eio(rm(t, A['walk3'], A['walk3'] + 0.5))), look=False)
        phone_state(P, 'phone.001', None, t)
def pose_ctrl(t):
    env('day'); x = pose_street_bus(t, A['arrive2'], A['close2'], A['go2']); waiting(t)
    P = S['st_insp']
    if HUM:
        hwalk_board(P, t, [Vector((6.2, -5.7, 0.15)), Vector((3.4, -4.4, 0.15)), KERB], A['board2'], speed=1.35, ride_x=x, arms='keep_r')
        human.hold_scanner(P, 0.0)
    else: walk_board(P, t, [Vector((6.2, -5.7, 0.15)), Vector((3.4, -4.4, 0.15)), KERB], A['board2'], speed=1.35, ride_x=x)
    show(S['disp'], 'disp.0825')
def pose_card(t):
    in_scene(t, 60.0 + (t - SH['look'][0]) * 7.0)
    if HUM: seated_h(S['in_you'], t)
    else: seated(S['in_you'], t)
    hand_card(t)
    insp_in_aisle(t)

# the desk (DO-relative; everything lies flat)
D_LET = Vector((-0.02, -0.42, 0.004)); D_CARD = Vector((0.0, 0.24, 0.006)); D_DIAL = Vector((0.08, 0.56, 0.01))
D_SLIP = Vector((-0.34, 0.46, 0.003)); D_TAG = [Vector((-0.02, 0.04, 0.012)), Vector((0.03, -0.045, 0.012))]     # D_SLIP 4 cm left of the pensioner card (17 Dec): nothing lies on the fine at the cut
def lay_desk():
    S['letter'].location = DO + D_LET; S['letter'].rotation_euler = (0, 0, 0.04)
    S['dcard'].location = DO + D_CARD; S['dcard'].rotation_euler = (0, 0, -0.06)
    S['dslip'].location = DO + D_SLIP; S['dslip'].rotation_euler = (0, 0, 0.03)     # nearly square: the cut from the card shot matches it (Mads 17 Dec)
    R = S['ddial']['root']; R.location = DO + D_DIAL; R.rotation_euler = (0, 0, 0.1)   # flat (Mads 16 Dec 2026: tilted 14 deg it went through the desk)
    set_dial(S['ddial'], 8 * 60 + 25, 1.0)
def pose_desk(t):
    env('dark'); lay_desk()
    rowy = lambda py: (0.5 - py / 800.0) * 0.6
    for i, (cue_, py) in enumerate(((C['argNy'], 372), (C['argStop'], 438))):
        m = eo(rm(t, cue_ - 0.05, cue_ + 0.3)); o = S['marks'][i]
        if m > 0: o.location = (-0.03 - 0.18 * (1 - m), rowy(py), 0.0015); o.scale = (max(m, 1e-3), 1, 1)
        else: o.location = (0, 0, -100)
    for i, (tag, st) in enumerate(zip(S['tags'], S['strikes'])):
        ta = A['tagNy'] if i == 0 else A['tagStop']; k = eb(rm(t, ta, ta + 0.35))
        if k > 0:
            tag.location = DO + D_TAG[i] + Vector((0, 0, 0.02 * (1 - k))); tag.rotation_euler = (math.radians(8), 0, 0.03 * (1 - 2 * i)); s = max(k, 1e-3); tag.scale = (s, s, s)
        else: tag.location = (0, 0, -100)
        ks = eo(rm(t, A['strike'] + 0.25 * i, A['strike'] + 0.25 * i + 0.22))
        if ks > 0: st.location = DO + D_TAG[i] + Vector((-0.15 * (1 - ks), 0, 0.006)); st.rotation_euler = (math.radians(8), 0, 0.03 * (1 - 2 * i)); st.scale = (max(ks, 1e-3), 1, 1)
        else: st.location = (0, 0, -100)
    stp = rm(t, A['stamp'] - 0.1, A['stamp'])
    if stp > 0:
        sc_ = lerp(1.6, 1.0, eo(stp)); S['stamp'].location = DO + D_CARD + Vector((0.02, -0.01, 0.012 + 0.2 * (1 - stp)))
        S['stamp'].rotation_euler = (0, 0, math.radians(12)); S['stamp'].scale = (sc_, sc_, sc_)
    else: S['stamp'].location = (0, 0, -100)
    S['dk']['red'].data.energy = 420 * pulse(t, [A['stamp']]) + 160 * pulse(t, [A['strike'], A['strike'] + 0.25])
def pose_stop(t):
    env('day'); x = pose_street_bus(t, A['arrive3'], A['close3'], A['go3']); waiting(t)
    P = S['st_you']; show(S['disp'], 'disp.tip')
    if HUM: return stop_h(P, t, x)
    if t < A['walk3']:
        stand(P, STOP, math.radians(90), t)
        ok = t >= A['buy']
        pose_arm(P, lift=0.3 + (0.1 * math.sin(rm(t, A['buy'], A['buy'] + 0.3) * math.pi) if ok else 0.0))
        face_cam(P, S.get('ots_eye'), 1.0 - eio(rm(t, A['walk3'] - 0.35, A['walk3'])))
        phone_state(P, 'phone.001' if ok else 'phone.000', 'ok' if ok else None, t)
    else:
        pose_arm(P, lift=0.3 * (1 - eio(rm(t, A['walk3'], A['walk3'] + 0.5)))); phone_state(P, 'phone.001', None, t)
        walk_board(P, t, [STOP, KERB], A['board3'], speed=1.25, ride_x=x)

# ---------- the camera (cam.py presets) ----------
def F(loc, tgt, lens, fstop=2.8, focus=None, shake=0.2):
    return CAM.F(tuple(loc), tuple(tgt), lens, fstop, tuple(focus if focus is not None else tgt), shake)
class whipd(CAM.whip):
    """the rewind whip, with the same barely visible drift before it as every hold"""
    def __call__(self, t, a, b):
        f = super().__call__(t, a, b); return f.moved(loc=f.loc + CAM.drift(t, 0.4, 0.004 * (1 - rm(t, a + self.at - 0.2, a + self.at))))
def card_frame():
    """world points of the card in her hand at the seated pose: centre, normal (towards her), up, the print line"""
    park(); pose_bus(S['bus'], 0.0, 0.0)
    if HUM: seated_h(S['in_you'], 0.0)
    else: seated(S['in_you'], 0.0); card_mode(S['in_you'], True)
    insp_in_aisle(0.0)
    bpy.context.view_layer.update()
    iv = S['bus']['body'].matrix_world.inverted(); ir = iv.to_3x3()        # world -> bus body space (the cameras ride along)
    mw = (S['in_you']['cf'] if HUM else S['in_you']['ph']).matrix_world; r = mw.to_3x3().normalized()
    c = mw @ Vector((CFX, 0, CZ)); n = (r @ Vector((-1, 0, 0))).normalized(); u = (r @ Vector((0, 0, 1))).normalized()
    hd = S['in_you']['head'].matrix_world.translation.copy()
    return dict(c=iv @ c, n=(ir @ n).normalized(), u=(ir @ u).normalized(), pr=iv @ (mw @ PRINT), slip=iv @ (mw @ Vector((-0.11, 0.022, 0.10 + CDZ))),
                dial=iv @ (mw @ Vector((-0.075, 0, 0.142 + CDZ))), head=iv @ hd, insp=iv @ S['in_insp']['head'].matrix_world.translation)
def find_ots(K_):
    """straight onto the card she holds out (from the aisle, 1.25 m off along the card's face, a little above): her face
    soft behind it, the far windows and the passing street beyond; the lens keeps the card at ~42 % of the frame width
    (a portrait frame is 20.25 mm wide on the 36 mm sensor). Logs how far the line of sight passes the inspector."""
    c, u, n, ip = K_['c'], K_['u'], K_['n'], K_['insp']
    nh = Vector((n.x, n.y, 0)).normalized(); D = 0.78 if HUM else 1.25
    p = c + nh * D + Vector((0, 0, 0.10 if HUM else 0.16)); tgt = c + u * 0.03 * CK
    lens = 20.25 * (p - c).length / (0.29 if HUM else 0.452)        # real card: ~30 % of the frame width, her face beside it
    ab = c - p; k = max(0.0, min(1.0, (ip - p).dot(ab) / ab.length_squared)); clr = (p + ab * k - ip).length
    LOG['ots_pts'] = {k_: [round(v, 3) for v in K_[k_]] for k_ in ('c', 'head', 'insp', 'pr')}
    LOG['ots'] = dict(cam=[round(v, 3) for v in p], lens=round(lens, 1), insp_clear=round(clr, 3), n=[round(v, 2) for v in n])
    return p, tgt, lens
def make_cams():
    K_ = card_frame(); c, n, u, hd = K_['c'], K_['n'], K_['u'], K_['head']; S['K'] = K_
    s = n.cross(u).normalized()                         # sideways on the card
    # over her right shoulder onto the card, the inspector soft beyond it
    ots_loc, ots_tgt, ots_lens = find_ots(K_)
    A_card = F(ots_loc, ots_tgt, ots_lens, 2.4, c)
    vd = (ots_loc - K_['pr']).normalized()
    if HUM:      # the real card: the same framing from 0.32 m on an 80 mm lens (Blender's kit never focuses closer than 0.3 m)
        A_print = F(K_['pr'] + vd * 0.32 + u * 0.03 * CK, K_['pr'] + u * 0.05 * CK, 80, 5.6, K_['pr'] + u * 0.04 * CK)
    else: A_print = F(K_['pr'] + vd * 0.36 + u * 0.03, K_['pr'] + u * 0.05, 40, 3.2, K_['pr'] + u * 0.04)
    B_win = F(ots_loc, ots_loc + Vector((0.25, -1.0, -0.12)), ots_lens, 2.4, ots_loc + Vector((0.6, -2.0, -0.2)))
    # street, boarding: behind her on the pavement, the door and the 4A sign on the bus side
    A_st = F((4.6, -7.4, 1.75), (2.45, -3.0, 1.45), 30, 3.2, (2.85, -3.6, 1.2))
    B_st = F((4.4, -6.9, 1.7), (2.45, -3.0, 1.45), 31, 3.2, (2.85, -3.2, 1.2))
    # inside (bus body space): from the front of the cabin, down the aisle to her seat
    # (from the middle doorway, across the aisle: she comes down the aisle from the front door; the camera follows her
    # to her seat in one eased pan)
    # (standing by the window across the aisle, in the leg room in front of her seat row: she comes down the aisle from
    # the front door past the camera, then one eased pan back to her as she sits, the card turned out; the line of sight
    # to her and the card crosses the seat back in front of her over the aisle, so nothing cuts her off)
    A_seat = F(Bv(2.40, -0.50, 2.10), Bv(1.5, 0.05, 1.3), 26, 2.8, Bv(1.6, 0.0, 1.35))
    B_seat = F(Bv(2.35, -0.48, 2.08), Bv(0.82, 0.40, 1.38), 32, 2.8, Bv(0.9, 0.38, 1.42))
    # next stop: the inspector steps in at the front door, then the hand-over to the display: 4A 08:25
    A_door = F((6.9, -8.6, 1.8), (2.7, -3.0, 1.3), 30, 3.2, (2.9, -3.4, 1.2))
    B_disp = F(DISP + Vector((-0.15, -0.95, -0.12)), DISP, 38, 3.2, DISP)
    # the desk: the letter, then the card with her two arguments and the dial
    A_let = F(DO + Vector((0.02, -0.98, 1.0)), DO + D_LET + Vector((0, 0.05, 0)), 38, 4.0, DO + D_LET)
    B_cardd = F(DO + Vector((0.04, -0.42, 1.02)), DO + Vector((0.03, 0.3, 0.0)), 36, 4.0, DO + D_CARD)
    # the next morning: over her shoulder at the phone, then the hand-over to the door as she boards
    A_ots = phone_ots()
    B_wide = F((4.5, -7.6, 1.9), (2.5, -3.0, 1.35), 28, 3.2, (2.85, -3.4, 1.2))
    cams = [
        CAM.seg('bus', 0.0, SH['board'][0], whipd(A_card, B_win, at=A['whip']), subject=tuple(c), name='hook'),
        CAM.seg('street', SH['board'][0], SH['sit'][0], CAM.push(A_st, B_st), exit=CAM.blur_in(dur=0.5), name='board'),
        CAM.seg('bus', SH['sit'][0], SH['ctrl'][0], CAM.handover(A_seat, B_seat, t0=0.9, t1=1.85), enter=CAM.blur_out(dur=0.55), name='seat'),
        CAM.seg('street', SH['ctrl'][0], SH['look'][0], CAM.handover(A_door, B_disp, t0=10.1 - SH['ctrl'][0], t1=10.85 - SH['ctrl'][0]),
                exit=CAM.through_in(tuple(DISP), (0, -1, 0), dur=0.6), name='ctrl'),
        CAM.seg('bus', SH['look'][0], SH['klage'][0], CAM.push(A_card, A_print, t0=A['push0'] - SH['look'][0] - 0.7, t1=A['push1'] - SH['look'][0] - 0.7),
                enter=CAM.through_out(tuple(c), tuple(n), dur=0.7), exit=CAM.through_in(tuple(K_['slip']), tuple(n), dur=0.6), name='card'),
        CAM.seg('desk', SH['klage'][0], SH['tip'][0], CAM.handover(A_let, B_cardd, t0=A['hand0'] - SH['klage'][0] - DESK_IN, t1=A['hand1'] - SH['klage'][0] - DESK_IN),
                enter=CAM.through_out(tuple(DO + D_SLIP), (0, -0.15, 1), dur=DESK_IN), exit=CAM.blur_in(dur=0.5), name='desk'),
        CAM.seg('street', SH['tip'][0], _T['duration'], CAM.handover(A_ots, B_wide, t0=2.66 - 0.55, t1=3.56 - 0.55),
                enter=CAM.blur_out(dur=0.55), name='stop'),
    ]
    return cams
def phone_ots():
    """the next morning, over her right shoulder onto the phone in her hand (screen faces her): search the spot behind
    her where the line of sight clears her head by 9 cm, at most 45 degrees off the screen, the bus door beyond it;
    the lens keeps the screen at ~33 % of the frame width"""
    park(); P = S['st_you']
    if HUM:
        P['ph'].scale = (1, 1, 1); human.pose(P, STOP, math.radians(90), 0.0, 0.0, arms='keep_r'); human.hold_phone(P, lift=0.45)
        bpy.context.view_layer.update(); mw = P['ph'].matrix_world; r = mw.to_3x3().normalized()
        c = mw @ Vector((0, 0, human.PHONE[2] / 2)); n = (r @ Vector((0, 0, 1))).normalized()
        bpy.context.view_layer.update(); hd = P['head'].matrix_world.translation.copy()
    else:
        stand(P, STOP, math.radians(90), 0.0); pose_arm(P, lift=0.3); bpy.context.view_layer.update()
        mw = P['ph'].matrix_world; r = mw.to_3x3().normalized()
        c = mw @ Vector((-0.0145, 0, 0)); n = (r @ Vector((-1, 0, 0))).normalized(); hd = P['head'].matrix_world.translation.copy()
    if HUM:      # real people: behind her and well to her right (about 60 degrees off her back), above, down past her forearm onto the screen; the bus beyond
        f = Vector((0, 1, 0)); rgt = Vector((1, 0, 0))
        _o = [float(v) for v in os.environ.get('R20_OTS', '0.30,0.60,0.18,0.34').split(',')]
        p = hd - f * _o[0] + rgt * _o[1] + Vector((0, 0, _o[2])); d = (p - c).length; lens = max(24.0, min(70.0, 20.25 * d / _o[3]))
        LOG['phone_ots'] = [[round(v, 2) for v in p], round(lens, 1)]; S['ots_eye'] = p.copy()
        return F(p, c + Vector((0, 0, 0.01)), lens, 2.8, c)
    HR, D0, PW = (0.37, 0.42, 0.45)     # head clearance, min distance, frame width at the phone
    door = Vector((2.85, -2.95, 1.4)); best = None
    for dx in [x * 0.05 for x in range(0, 17)]:
        for dy in [y * 0.05 for y in range(-14, 3)]:
            for dz in [z * 0.05 for z in range(-2, 9)]:
                p = hd + Vector((dx, dy, dz)); ab = c - p
                k = max(0.0, min(1.0, (hd - p).dot(ab) / ab.length_squared)); clr = (p + ab * k - hd).length
                if clr < HR or (p - hd).length < D0: continue
                if (p - c).normalized().dot(n) < math.cos(math.radians(45)): continue
                d = ab.length; lens = max(28.0, min(70.0, 20.25 * d / PW))
                pr = CAM.project(F(p, c, lens), tuple(door))
                sc_ = abs(d - (0.55 if HUM else 0.8)) + (abs(pr[0] - 0.5) * 0.6 + abs(pr[1] - 0.3) * 0.4 if pr else 2.0)
                if best is None or sc_ < best[0]: best = (sc_, p, lens, clr)
    LOG['phone_ots'] = [round(best[0], 3), [round(v, 2) for v in best[1]], round(best[2], 1), round(best[3], 3)]
    S['ots_eye'] = best[1].copy()
    return F(best[1], c + Vector((0, 0, 0.03)), best[2], 2.4, c)
TILT = (math.radians(5), math.radians(-6), math.radians(9))   # roll, top back, turn towards her
def face_cam(P, eye, k):
    """turn the phone in her hand so its screen faces the camera with a small natural tilt (Mads 10 Dec 2026: readable and sharp,
    never tilted down or away), blended by k; the arm follows by the same two-bone IK"""
    if k <= 0 or eye is None: return
    bpy.context.view_layer.update()
    ph = P['ph']; bw = ph.parent.matrix_world; w = bw @ ph.location
    d = (Vector(eye) - w).normalized(); up = Vector((0, 0, 1)); up = (up - d * up.dot(d)).normalized()
    xa = -d; za = up; ya = za.cross(xa)
    want = Matrix((xa, ya, za)).transposed()                       # columns: local x, y, z in world
    # a small natural tilt, never dead square (Mads 10 Dec 2026 correction): a little roll in the hand, the screen
    # turned a touch towards her, the top leaning back a touch (never down or away: still easy to read)
    want = want @ Euler(TILT, 'XYZ').to_matrix()
    cur = ph.rotation_euler.to_matrix(); loc_want = bw.to_3x3().normalized().inverted() @ want
    q = cur.to_quaternion().slerp(loc_want.to_quaternion(), k)
    ph.rotation_euler = q.to_euler('XYZ', ph.rotation_euler)
    H = hand.HAND; h = P['h']
    sh = Vector((0.02, -abs(H['shY']), H['shZ'] * h)); wrist = ph.matrix_basis @ P['hand_wrist']
    el = hand.elbow(sh, wrist, H, -1)
    P['shd'].location = sh; P['elb'].location = el; hand.place(P['arm'], sh, el); hand.place(P['fore'], el, wrist)
def ots_world(loc, face, back=0.55, side=0.75, up=0.2, lens=38):
    """over her right shoulder down at the phone (as the Danish long video's ots(), standing figure h 1)"""
    loc = Vector(loc); f = Vector((math.cos(face), math.sin(face), 0)); r = Vector((math.sin(face), -math.cos(face), 0))
    px, py, pz = hand.POSES['lift'][0]; lk = 0.3
    rp = hand.POSES['rest'][0]; px = rp[0] + lk * (px - rp[0]); py = rp[1] + lk * (py - rp[1]); pz = rp[2] + lk * (pz - rp[2])
    ph = loc + f * px - r * py + Vector((0, 0, pz))
    head = loc + Vector((0, 0, 1.28))
    cam_ = head - f * back + r * side + Vector((0, 0, up))
    return cam_, ph + f * 0.03 + Vector((0, 0, 0.08)), lens, 2.2, ph

POSE = {'hook': pose_hook, 'board': pose_board, 'seat': pose_seat, 'ctrl': pose_ctrl, 'card': pose_card, 'desk': pose_desk, 'stop': pose_stop}
def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sg = CAM.seg_at(S['cams'], t)
    park(); POSE[sg.name](t)
    if HUM and CHECK_MODE:         # BRIEF-CHECKLIST 11 Dec 2026: no hand skin through what it holds, every frame
        bpy.context.view_layer.update(); hits = {}
        for P_ in HUMS:
            if P_['root'].location.z < -20 or not P_.get('held'): continue
            r_ = human.hand_check(P_)
            if r_['hits']: hits[P_['root'].name] = r_['hits']
        if hits: raise RuntimeError('hand_check ' + ' '.join('%s:%d' % kv for kv in sorted(hits.items())))
        bad = []                   # joint limits (Mads 11 Dec 2026: "a maximum bend for all joints ... it has to look human")
        for P_ in HUMS:
            if P_['root'].matrix_world.translation.z < -20: continue
            r_ = limits.check(P_)
            if r_['over']: bad.append('%s:%d %s' % (P_['root'].name, r_['over'], ' '.join('%s(%s)' % kv for kv in sorted(r_.get('joints', {}).items())[:4])))
        if bad: raise RuntimeError('joint_limit ' + '; '.join(bad))
    if HUM and 'driver' in S:      # the driver sits at the wheel in every shot that shows the bus
        P_, at_ = S['driver']; human.sit(P_, at_, 0.0, t, FL, 1.0, hands='lap'); human.look(P_, 0.05, 0.0)
    loc, tgt, lens, fs, foc, shk = CAM.at(S['cams'], t)
    if sg.name in BUSSEG:            # framed in the bus: add where the bus is (the camera rides along, rocks with it)
        bpy.context.view_layer.update(); mw = S['bus']['body'].matrix_world
        loc, tgt, foc = (mw @ Vector(tuple(v)) for v in (loc, tgt, foc))
    hero = S.get('_hero') if sg.name == 'card' else None
    if hero: foc = Vector(tuple(foc)).lerp(hero[0], hero[1])     # the focus slides onto the dial / the slip
    jolt = None
    if sg.name == 'card': jolt = slam(t, [A['land'], A['slip']], 0.0025)
    elif sg.name == 'desk': jolt = slam(t, [A['stamp']], 0.012)
    aim(S['cam'], tuple(loc), tuple(tgt), lens, fs, tuple(foc), t, shake=shk, jolt=jolt)
    cd_ = S['cam'].data
    # Codex review 17 Dec: the exit ends 35 mm from the slip; the near clip cut it open, and the kit's 0.3 m focus
    # floor could not follow -> in the card shot: near clip 4 mm, focus = depth along the lens axis
    cd_.clip_start = 0.004 if sg.name in ('card', 'desk') else S['clip0']
    if sg.name in ('card', 'desk'):
        bpy.context.view_layer.update()       # aim() moved the camera: read its matrix only after an update (stale = last frame's spot)
        fwd = S['cam'].matrix_world.to_3x3() @ Vector((0, 0, -1))
        cd_.dof.focus_distance = max(0.02, (Vector(tuple(foc)) - S['cam'].matrix_world.translation).dot(fwd))

# ...... phone screens: a display (black glass, the image only as light) so Cycles doesn't blow them out (Reel 19 v5)
SCRK = float(os.environ.get('R20_SCRK', '0.42')); PLK = 0.35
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

# ...... the desk lift (Reel 19 v5): walnut, a window light, soft city lights far behind
def _wood(name):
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
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(_wood('desk_walnut'))
    D = S['dk']
    if D.get('key'): D['key'].data.energy *= 1.15
    light('dk_win', 'AREA', (DO.x - 3.0, DO.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], DO)
    cyl('dk_pen', 0.0055, 0.15, (DO.x + 0.42, DO.y - 0.62, 0.0055), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(28)), verts=16)
    import random as _r; rnd = _r.Random(20)
    for i in range(26):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=(DO.x + r * math.sin(ang), DO.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)))
        ob = bpy.context.object; ob.name = 'dk_bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))

_build0 = build
def build(ids, mblur):
    _build0(ids, mblur)
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith('phone') and o.material_slots: o.material_slots[0].material = _screen_mat(o['tex'])
    # the lights at the screen showed as discs in the screen glass: lights only, not reflections
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.parent is not None and '_ph' in o.parent.name:
            try: o.visible_glossy = False
            except Exception: pass

# ...... cloud test stills (R20_FAST=1): few bounces, no world haze volume, no compositor, so a layout still takes
# about a minute on the cloud CPU instead of six. Never used for the PC render.
FAST = os.environ.get('R20_FAST', '0') == '1'
_glare0 = kit.setup_glare
def _setup_glare(*a, **kw):
    r = _glare0(*a, **kw)
    if FAST:
        sc = bpy.context.scene; cy = sc.cycles
        cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.transmission_bounces = 3; cy.adaptive_threshold = 0.08
        try: sc.render.use_compositing = False
        except Exception: pass
        nt = sc.world.node_tree
        for l in list(nt.links):
            if l.to_socket.name == 'Volume': nt.links.remove(l)
        LOG['fast'] = 1
    return r
kit.setup_glare = _setup_glare
def probe(times):
    """no render: where things land on screen (x, y in 0..1) and how close the line of sight to her card passes her head"""
    sc = bpy.context.scene
    for t in times:
        sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update()
        loc, tgt, lens, fs, foc, shk = CAM.at(S['cams'], t); f = CAM.F(loc, tgt, lens, fs, foc)
        out = []
        for nm, obj in (('card', S['in_you'].get('card')), ('head', S['in_you']['head']), ('insp', S['in_insp']['head']), ('dial', S['hdial']['root']),
                        ('slip', S['hslip']), ('st_ph', S['st_you']['ph']), ('st_you', S['st_you']['head']), ('st_insp', S['st_insp']['head']), ('disp', S['disp']), ('letter', S['letter']), ('dcard', S['dcard'])):
            if obj is None: continue
            w = obj.matrix_world.translation
            if w.z < -20: continue
            pp = CAM.project(f, tuple(w))
            if pp and -0.3 < pp[0] < 1.3 and -0.3 < pp[1] < 1.3: out.append('%s(%.2f,%.2f)' % (nm, pp[0], pp[1]))
        cw = S['in_you']['card'].matrix_world.translation; hw = S['in_you']['head'].matrix_world.translation; L = Vector(loc)
        ab = cw - L; k = max(0.0, min(1.0, (hw - L).dot(ab) / ab.length_squared)); dh = (L + ab * k - hw).length
        print('PROBE %.2f %-6s cam=(%.2f,%.2f,%.2f) lens %.0f | %s | ray-head %.2f' % (t, CAM.seg_at(S['cams'], t).name, *L, lens, ' '.join(out), dh))
if kit.argv and kit.argv[0] == 'probe':
    build([], True); preload(); print('OTS', LOG.get('ots'), LOG.get('ots_pts')); probe([float(x) for x in kit.argv[1:]])
elif kit.argv and kit.argv[0] == 'camnear':       # diagnostic: camera vs meshes whose name starts with argv[1]: distance + side (+ = outside)
    from mathutils.bvhtree import BVHTree
    build([], True); preload(); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); name = kit.argv[1]
    for t in [float(x) for x in kit.argv[2:]]:
        sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update()
        cp = sc.camera.matrix_world.translation
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.name.startswith(name) or o.hide_render: continue
            tr = BVHTree.FromObject(o, dg); loc_, nrm, idx, d = tr.find_nearest(o.matrix_world.inverted() @ cp)
            if loc_ is None: continue
            w = o.matrix_world @ loc_; n = (o.matrix_world.to_3x3() @ nrm).normalized()
            print('CAMNEAR', t, o.name, 'dist %.3f' % (w - cp).length, 'side %.3f' % n.dot(cp - w))
elif kit.argv and kit.argv[0] == 'limits':       # diagnostic: joint limits of every visible figure at the given times
    build([], True); preload(); sc = bpy.context.scene
    for t in [float(x) for x in kit.argv[1:]]:
        sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update()
        for P_ in HUMS:
            if P_['root'].matrix_world.translation.z < -20: continue
            r_ = limits.check(P_)
            if r_['over']: print('LIM', t, P_['root'].name, r_['joints'])
        print('LIMDONE', t)
elif kit.argv and kit.argv[0] == 'cardsearch':     # find a held-out card spot with a human wrist (no render)
    build([], True); sc = bpy.context.scene; human.AUTO_GRASP = False
    t = float(kit.argv[1]); sc.frame_set(int(round(t * FPS))); pose(sc)
    P = S['in_you']; bw = S['bus']['body'].matrix_world
    eye = (S['in_insp']['head'].matrix_world.translation if len(kit.argv) < 3 else bw @ Vector(tuple(float(v) for v in kit.argv[2].split(','))))
    out = []
    import itertools
    for fwd, up, tilt, pole in itertools.product((0.12, 0.18, 0.24), (0.0, 0.05, 0.10), (-20, -5, 10, 25),
                                                 ((0.0, 0.55, -0.55), (0.1, 0.30, -0.70), (0.2, 0.15, -0.70), (-0.1, 0.40, -0.30), (0.3, 0.45, -0.45))):
            if True:
                human.sit(P, HSEAT, 0.0, t, FL, 1.0, hands='keep'); human._lap_hand(P, 'l')
                hold_out(P, 1.0, AIM, fwd, up, tilt, pole=pole); bpy.context.view_layer.update()
                ja = joint_angles(P)['r']; c = P['card']; mw = c.matrix_world
                n = (mw.to_3x3() @ Vector((0, 0, 1))).normalized(); to = (eye - mw.translation).normalized()
                face = math.degrees(n.angle(to))
                out.append((round(ja['bend'], 1), round(ja['flex'], 1), round(ja['twist'], 1), round(ja['elbow'], 1), round(face, 1), fwd, up, tilt, pole))
    for o in sorted(out, key=lambda o: abs(o[0]) + (0 if o[4] < 40 else 3 * (o[4] - 40))): print('CS', o)
elif kit.argv and kit.argv[0] == 'armcam':      # diagnostic: her right arm from 3 sides at time t -> frames/arm_<view>.jpg
    build([], True); sc = bpy.context.scene; t = float(kit.argv[1])
    sc.frame_set(int(round(t * FPS))); pose(sc); bpy.app.handlers.frame_change_pre.clear(); bpy.context.view_layer.update()
    kit.setup_glare(); sc.render.resolution_percentage = 30; sc.render.image_settings.file_format = 'JPEG'
    P = S['in_you']; pb = P['arm'].pose.bones; aw = P['arm'].matrix_world
    el = aw @ pb['lowerarm_r'].head; wr = aw @ pb['hand_r'].head; c = (el + wr) / 2
    bw = S['bus']['body'].matrix_world.to_3x3()
    cam = bpy.data.objects.new('armcam', bpy.data.cameras.new('armcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 35; cam.data.dof.use_dof = False
    for nm, dv in (('front', Vector((1, 0, 0.1))), ('side', Vector((0.1, -1, 0.1))), ('top', Vector((0.3, -0.3, 1)))):
        p = c + (bw @ dv).normalized() * 0.75; cam.location = p
        cam.rotation_euler = (c - p).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = HERE + '/frames/arm_%s.jpg' % nm; bpy.ops.render.render(write_still=True)
    print('ARM', joint_angles(P)['r'])
elif kit.argv and kit.argv[0] == 'joints':     # wrist + elbow angles of every visible person (no render)
    build([], True); sc = bpy.context.scene; step = int(kit.argv[1]) if len(kit.argv) > 1 else 3
    res = {}
    for sid, a, b in TL['shot_list']:
        for f in range(int(round(a * FPS)), int(round(b * FPS)), step):
            sc.frame_set(f); pose(sc); bpy.context.view_layer.update()
            for P_ in HUMS:
                if P_['root'].matrix_world.translation.z < -20: continue
                for side, r_ in joint_angles(P_).items():
                    k = (sid, P_['root'].name, side)
                    for j, v in r_.items():
                        cur = res.setdefault(k, {}).get(j)
                        if cur is None or abs(v) > abs(cur[0]): res[k][j] = (round(v, 1), round(f / FPS, 2))
    for k, v in sorted(res.items()): print('JOINTS', *k, v)
elif kit.argv and kit.argv[0] == 'cams':      # camera rules only: build the scene (no render), print cam.check
    build([], True); print(CAM.check(S['cams']))
else:
    # seqmb: if the phone's Billet -> green check swap falls inside a frame's shutter (0.35 frame), render that frame once
    _fb = int(A['buy'] * 30)
    if (_fb + 0.35) / 30 > A['buy'] and 'SEQMB_ONCE' not in os.environ: os.environ['SEQMB_ONCE'] = 'tip:%d' % _fb
    run_long(build, pose, RENDERS, HERE)
