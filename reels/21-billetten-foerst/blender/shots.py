# reels/21-billetten-foerst/blender/shots.py: Reel 21 "Billetten først" (DSB, 950 kr., decision 25-0413) as Blender
# plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, Megascans pavement, vinyl figures).
# Mads, 10 Dec 2026: every cut made before the recent video changes is rebuilt in Blender with today's method.
# What stays from the approved cut: the 14-line script, Isabella's one take as edited (../vo/vo.json), every fact
# and every readable word on the props (../remotion/src/tex.ts, baked to tex/*.png by ../remotion/bake.mjs).
# Remotion draws the captions, chips, total, rewind, tags and end card on top of the plate (composition Reel21Plate).
#
# Built on the long-video kit (pipeline3d/longform/lkit.py): Mads's hand (hand.py v2.1), the regional train with
# walk-in doors (metro.build_train + open_rail_doors), the dark desk, slips, and its checks (check, clip, motion,
# seq/seqmb). Cameras: pipeline3d/blender/cam.py presets (CAMERA.md). One camera segment per place or time; inside
# one place the camera hands over with one eased move; places are joined by camera-made transitions.
#   ~/bpyenv/bin/python shots.py -- camcheck                         (the camera rules, no rendering)
#   ~/bpyenv/bin/python shots.py -- still 25 8 hook@2.0 queue@10.5   (cloud test stills -> frames/)
#   blender -b --python shots.py -- seqmb 100 256 all                (PC final; look=1 mega=1 are on by default)
import os, sys, json, math
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'blender'))
from lkit import *
import lkit, metro, hand
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
import human, limits
import face as hface    # living eyes (kit PR 42): face.life(P, t, look_at=) after the holds
human.GRIP_FILE = os.path.join(_D, 'grips.json')         # the kept phone grip of rule/first (human.kept_grip); committed
human.ALIVE = float(os.environ.get('R21_ALIVE', '1'))   # living fingers on for the PC render; 0 only for cloud dry runs (kit rule, 11 Dec 2026)
# 18 Dec 2026 (PC render too slow + Reel 20's twitch): with living fingers every sub-frame re-ran the grip fit (25-30 s of
# Python per sub, and the fit can flip a finger between two answers). R21_STEADY=1 (default) = steady hand-set fingers, so
# each grip is fitted once and cached; the eyes keep living (blinks, darts). R21_STEADY=0 = the old living fingers.
STEADY = os.environ.get('R21_STEADY', '1') == '1'
if STEADY: human.ALIVE = 0.0
EYES_ALIVE = 1.0 if (STEADY or human.ALIVE) and os.environ.get('R21_ALIVE', '1') != '0' else 0.0
if os.environ.get('R21_SHOULDER') == '0': human.SHOULDER = None   # kit PR 49 shoulder lift off (old shoulders)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'pipeline3d', 'props')); import props
HUM = int(os.environ.get('R21_HUMANS', '1'))   # real human figures (Mads picked them 10 Dec 2026); 0 = the vinyl pawns
# 22 Dec 2026 (Mads: "The train isnt really that great either"): R21_TRAIN=1 (default) = the new regional train
# (pipeline3d/blender/train.py: real glass, a lit saloon, plug doors, vestibules, bogies, a cab); R21_TRAIN=0 = the
# kit's box train exactly as before (metro.build_train + open_rail_doors + the recolour).
NEW_TRAIN = os.environ.get('R21_TRAIN', '1') == '1'
# 23 Dec 2026 (PC smoke still platform@1.0): skin and a black hole showed between her sweater and trousers when the sweater's
# front hem lifts. R21_LAYERS=1 (default) = the kit's human.tuck_layers on every standing or walking person at the station
# (the trousers keep 10 cm under the sweater, drawn in 12 mm); R21_LAYERS=0 = the older r21_tuck fix, as in the booked v3.
LAYERS = os.environ.get('R21_LAYERS', '1') == '1'
# 24 Dec 2026 (PC frames 142-185): black jagged marks on her sweater wherever the lens is close to it. The library feeds the
# knit's normal map into a bump node as a height (1 m deep), which turns the stitches away from the light.
# R21_KNIT=1 (default) = the map used as the normal map it is, in the close-ups only: blended in while the camera turns down to
# her hand (3.9-4.55 s, frames 117-137), on for the wallet and for her own view of the phone (321-412, 799-939). Seen from
# further away (platform, board, the end) the sweater stays as rendered before; 0 = off.
KNIT = os.environ.get('R21_KNIT', '1') == '1'; KNITN = float(os.environ.get('R21_KNITN', '1.0')); KNIT_T = (3.9, 4.55)
if NEW_TRAIN: import train
import cam as CP
import numpy as np
V = Vector
from mathutils import Matrix
HERE = _D
for k_, v_ in dict(look=1, mega=1).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: the edited voice (shots + cues from tools/timeline.py) ----------
# R21_TL=v1 = the first plate's timeline (blender/timeline-v1.json, 40.13 s): every cue from line 3 on sits exactly 129 frames later,
# and her hand's living motion follows the clock, so only this gives the carriage shots (app, kontrol) the framing of the v1 plate.
_T = json.load(open(os.path.join(HERE, 'timeline-v1.json') if os.environ.get('R21_TL') == 'v1' else os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=21)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
def L0(n): return _T['lines'][n - 1]['start']
def L1(n): return _T['lines'][n - 1]['end']
def W(n, w, k=0):
    """start of the k-th shown word w in line n"""
    hits = [x['s'] for x in _T['words'] if x['line'] == n and x['w'].strip('.,').lower() == w.lower()]
    return hits[k]

# ---------- places (far apart, so lights never meet) ----------
HO = Vector((0, 800, 0))          # home: the desk with the Rejsekort, morning light through the window
#  RO (lkit) = the station platform with the train;  RI = the train's carriage;  DO = the dark desk
TX = -(train.DOORS_X[1] if NEW_TRAIN else metro.DOORS_X[1])   # train x: car 1's +x door sits at x = 0 (RO-relative)
DOOR = Vector((0.0, metro.PLAT_Y, 0.0))      # the door we use: on the platform edge (y = -1.55)
CF = 0.45                         # carriage floor top (RI-relative)
CARD_HOME = Vector((0.06, -0.04, 0.762))     # the blue Rejsekort on the home desk (HO-relative, real size)
HOME_PATH = ((1.2, -0.66), (-1.0, -0.66), (-1.25, -0.4), (-1.25, 1.6))   # the rewind (16 Dec): she walks past the desk and out the door (3.75 m to the doorway; speed 1.8 = timeline.py HOME_SPEED)
HOME_DOOR = Vector((-1.25, 0.68, 0.0))       # the door in the back wall, left of the window (opening 0.9 x 2.05 m); a bright hall behind it
MACH = Vector((-2.7, -5.6, 0.0))             # ticket machine at the back of the platform, facing the track (+y)
# her marks on the platform (RO-relative)
P_WALLET = Vector((1.15, -3.0, 0.0))         # where she stands with her wallet
P_QUEUE = Vector((-2.6, -2.5, 0.0))         # third in the queue (behind the two at qpos 0, 1)
P_RULE = Vector((0.08, -2.25, 0.0))          # at the door, phone up (the rule, then the habit)
INSIDE = Vector((0.0, -0.78, 0.05))          # in the vestibule, clear of the closing doors (its back wall is at y -0.18)
FACE_TRACK = math.radians(90)                # facing +y = the train

FIGS = []
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P
def hfig(name, char, tints=None, m=None, **kw):
    """a real human (pipeline3d/humans, MakeHuman CC0 cast) when HUM, else the old vinyl pawn in colour m"""
    if not HUM: return fig(name, m, **kw)
    P = human.build(name, char, 'real', tints=tints or {}); human.tune_poles(P); FIGS.append(P); return P
TINY = (1e-4, 1e-4, 1e-4)
def vis(o, on, s=1.0): o.scale = (s, s, s) if on and s > 1e-4 else TINY
def R(*v): return RO + Vector(v)
def H(*v): return HO + Vector(v)
def I(*v): return RI + Vector(v)
def Dk(*v): return DO + Vector(v)

# ---------- materials made here ----------
def _bs(m): return m.node_tree.nodes.get('Principled BSDF')
def pro(name, col, rough=0.5, metal=0.0, coat=0.0, trans=0.0, emit=None, es=0.0):
    """a physically based material that look.py leaves alone"""
    m = mat(name, col, rough, metal, emit=emit, es=es); b = _bs(m)
    for k, v in (('Coat Weight', coat), ('Transmission Weight', trans)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    if trans > 0:
        try: b.inputs['IOR'].default_value = 1.45
        except Exception: pass
    m['afk_pro'] = 1; return m
def glass(name, tint=(0.9, 0.95, 0.97), rough=0.03): return pro(name, tint, rough, coat=0.4, trans=1.0)
def wood(name, c0='#8a5a33', c1='#b07a48', scale=(0.35, 5.0, 1.0)):
    """procedural wood grain (no texture file), light clear coat"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5.0; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 2.2
    wv.wave_profile = 'SAW'; wv.bands_direction = 'Y'; wv.inputs['Detail'].default_value = 3.0
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.55
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb(c0), 1); cr.color_ramp.elements[1].color = (*srgb(c1), 1)
    nt.links.new(mx.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.08; bm.inputs['Distance'].default_value = 0.002
    nt.links.new(mx.outputs['Result'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    try: b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.2
    except Exception: pass
    m['afk_pro'] = 1; return m
def image_mat(key, rough=0.35, coat=0.6, alpha=False, emit=0.0):
    """an image as the surface colour of a real object (a plastic card): not a glowing panel"""
    name = 'im_%s_%d' % (key, int(alpha))
    if name in lkit.IMG: return lkit.IMG[name]
    img = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], b.inputs['Base Color'])
    if alpha: nt.links.new(ti.outputs['Alpha'], b.inputs['Alpha'])
    if emit > 0: nt.links.new(ti.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    b.inputs['Roughness'].default_value = rough
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    m['afk_pro'] = 1; lkit.IMG[name] = m
    return m
def plane(name, w, h, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(m)
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o
# ---------- her card holder (Mads 10 Dec 2026: "a more modern wallet ... the ones that can't fold out", and "hold it
# correct"; rule: the grip fits the object actually held, never the phone grip). A slim leather card holder, no fold:
# a centre slot with a thumb notch (the youth card sits there and slides up out of it, a green card behind it) and a
# front pocket with a cream card. Hand-prop scale ~2.1x real (the cards are 0.18 m): 10 x 6.3 cm -> 0.205 x 0.13 m.
# Holder frame = the phone frame: x thickness (front -x, towards her eyes), y width (+y = her left), z up.
WL_W, WL_H = 0.205, 0.13
YC_X, YC_Z = -0.001, WL_H / 2 - 0.006 - 0.0568        # the youth card in the centre slot, top 6 mm under the rim
WL_GRIP_Y = -0.062                                     # the pinch line (thumb front, index back), her right corner
def build_wallet(wl):
    lo = M['leather']; li = pro('leather_in', srgb('#6b4630'), 0.68, coat=0.08); th = pro('thread', srgb('#c9a87a'), 0.8)
    W, H = WL_W, WL_H; zb, zt = -H / 2, H / 2
    def stitch(name, a, b, c, x, par, vert=False):
        n = max(2, int(abs(b - a) / 0.0105))
        for i in range(n):
            u = a + (b - a) * (i + 0.5) / n
            box(name, (0.0008, 0.0015, 0.005) if vert else (0.0008, 0.005, 0.0015), (x, c, u) if vert else (x, u, c), th, par)
    # back panel and the front panel with the thumb notch (named ph_body_* so the clip run tests the fingers on them)
    box('ph_body_wl_back', (0.005, W, H), (0.0045, 0, 0), lo, wl, bevel=0.002)
    NW, ND = 0.078, 0.042                                # notch width, depth
    box('ph_body_wl_front', (0.004, W, H - ND), (-0.004, 0, zb + (H - ND) / 2), lo, wl, bevel=0.0016)
    for s_ in (-1, 1):
        sw = (W - NW) / 2
        box('ph_body_wl_front', (0.004, sw, ND + 0.004), (-0.004, s_ * (NW / 2 + sw / 2), zt - ND / 2 - 0.002), lo, wl, bevel=0.0016)
    for s_ in (-1, 1): box('wl_edge', (0.009, 0.004, H - 0.004), (0.0002, s_ * (W / 2 - 0.002), 0), lo, wl, bevel=0.0015)
    box('wl_edge', (0.009, W - 0.004, 0.004), (0.0002, 0, zb + 0.002), lo, wl, bevel=0.0015)
    # the green card behind the youth card in the centre slot
    box('wl_card_g', (0.0012, 0.18, 0.1136), (0.0011, 0, YC_Z - 0.004), pro('wl_card_g_m', srgb('#1f4a3c'), 0.35, coat=0.3), wl, bevel=0.004)
    # front pocket (lower), an empty quick-access slot (a card in it would stick out under the holder)
    ptop = zb + 0.062
    box('ph_body_wl_pocket', (0.0024, W - 0.012, ptop - zb - 0.004), (-0.0074, 0, zb + 0.002 + (ptop - zb - 0.004) / 2), lo, wl, bevel=0.0009)
    e = W / 2 - 0.007
    stitch('wl_st', -e, e, zb + 0.007, -0.0089, wl)
    stitch('wl_st', -e, e, ptop - 0.006, -0.0089, wl)
    for s_ in (-1, 1): stitch('wl_st', zb + 0.007, zt - 0.007, s_ * e, -0.0061, wl, vert=True)
def pinch_hand(name, par, mat):
    """a card-holder pinch (built like Reel 26's ticket pinch, fitted to a 13 mm holder): the hand under the holder's
    lower corner on her right, the thumb pad on the front over the corner, the index finger up the back, the other
    three curled into a loose fist under the bottom edge. Returns the objects and the wrist point (holder frame)."""
    zb = -WL_H / 2; y0 = WL_GRIP_Y; fx, bx = -0.0035, 0.0047     # front parts further out, back parts further back
    nm = {'palm': name + '_hand', 'finger': name + '_fng', 'wrist': name + '_fngW', 'thumb': name + '_fngT'}
    objs = []
    def chain_(pts, rr, tag):
        pts = [Vector(p) for p in pts]
        for p, r in zip(pts, rr): objs.append(sph(nm[tag], r, p, mat, par))
        for i in range(len(pts) - 1):
            c = cyl(nm[tag], rr[i], 1.0, (0, 0, 0), mat, par, verts=14, r2=rr[i + 1]); hand.place(c, pts[i], pts[i + 1]); objs.append(c)
    pc = Vector((0.016 + bx, y0 + 0.036, zb - 0.068)); objs.append(box(nm['palm'], (0.04, 0.094, 0.086), pc, mat, par, bevel=0.017))
    kz = zb - 0.0205
    chain_([(0.021 + bx, y0, kz), (0.0185 + bx, y0, zb + 0.008), (0.0168 + bx, y0 + 0.002, zb + 0.036), (0.0165 + bx, y0 + 0.005, zb + 0.056)],
           [0.0145, 0.0138, 0.013, 0.0118], 'finger')
    for i, (dy, k) in enumerate([(0.0275, 1.0), (0.053, 0.95), (0.076, 0.82)]):
        y = y0 + dy; r = 0.0142 * k
        chain_([(0.022 + bx, y, kz - 0.002 * i), (-0.009 + fx, y, kz - 0.006 - 0.002 * i), (-0.02 + fx, y, kz - 0.033 * k), (-0.008 + fx, y, kz - 0.047 * k)],
               [r, r * 0.95, r * 0.88, r * 0.8], 'finger')
    chain_([(0.006, y0 - 0.02, zb - 0.052), (-0.026, y0 - 0.019, zb - 0.026), (-0.0238, y0 - 0.009, zb + 0.014), (-0.0223, y0 + 0.004, zb + 0.044)],   # thumb pad well up on the front
           [0.0175, 0.0158, 0.0146, 0.0132], 'thumb')
    wl_ = Vector((0.016 + bx, y0 + 0.034, zb - 0.135))
    objs.append(sph(nm['wrist'], hand.HAND['wrR'], wl_, mat, par))
    c = cyl(nm['wrist'], 0.03, 1.0, (0, 0, 0), mat, par, verts=14, r2=0.034); hand.place(c, wl_, pc + Vector((0, 0, -0.02))); objs.append(c)
    return objs, wl_

def card_obj(name, key, w, h, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), t=0.0016):
    """a plastic card: a thin bevelled slab with the printed face on top (+z)"""
    root = empty(name, loc, parent); root.rotation_euler = rot
    box(name + '_slab', (w, h, t), (0, 0, 0), M['cardedge'], root, bevel=min(w, h) * 0.06)
    plane(name + '_face', w * 0.985, h * 0.975, image_mat(key), root, (0, 0, t / 2 + 0.0002))
    return root

# ...... phone screens are displays (Reel 19, Mads 9 Dec 2026): black glass, the image only as light, dimmed
SCRK = float(os.environ.get('R21_SCRK', '0.42')); PLK = float(os.environ.get('R21_PLK', '0.35'))
_tex_mat0 = lkit.tex_mat
def _screen_mat(key, strength=1.0, rough=0.35):
    if not key.startswith(('phone', 'machine')): return _tex_mat0(key, strength, rough)
    k = (float(os.environ.get('R21_SCRK_H', '0.75')) if HUM else SCRK) if key.startswith('phone') else 0.9   # a real phone is small in frame: brighter
    name = 'tx_%s_scr%.2f' % (key, k)
    if name in lkit.IMG: return lkit.IMG[name]
    m = _tex_mat0(key, strength, rough).copy(); m.name = name
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    for l in list(nt.links):
        if l.to_node == bs and l.to_socket.name == 'Base Color': nt.links.remove(l)
    bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Emission Strength'].default_value = k
    try: bs.inputs['Coat Weight'].default_value = 0.2 if HUM else 0.35
    except Exception: pass
    m['afk_pro'] = 1; lkit.IMG[name] = m
    return m
lkit.tex_mat = _screen_mat
def phone_on(P, key, glow=None, t=0.0):
    phone_state(P, key, glow, t)
    if 'plight' in P: P['plight'].data.energy *= PLK

# ---------- sets ----------
def sets_for(sid):
    if sid in ('hook', 'desk2'): return {'home'}
    if sid in ('fine', 'complaint', 'reminders', 'verdict'): return {'desk'}
    if sid in ('app', 'kontrol'): return {'car'}
    return {'rail'}

def build_home():
    """a bright room at HO: plank floor, a pale wall with a big window (morning light), an oak desk with a
    lamp, keys, a mug, a notebook and a pen, and the blue Rejsekort lying on it. Real sizes (no figure here)."""
    root = empty('Home', HO); S['home'] = root
    oak = wood('oak', '#7d5433', '#a87a4c', (0.5, 7.0, 0.5)); planks = wood('planks', '#6d4a2e', '#8f6440', (1.2, 0.25, 1.0))
    wall = pro('h_wall', srgb('#e9e4da'), 0.85); white = pro('h_white', srgb('#f2f1ec'), 0.4)
    box('hm_floor', (8, 8, 0.05), (0, 0, -0.025), planks, root)
    # back wall (y = +0.62) with a window opening x -0.7..0.7, z 0.95..2.15
    # left of the window: the wall with a door (16 Dec 2026: she leaves through it without the card); opening x -1.7..-0.8
    dx, dw, dh = HOME_DOOR.x, 0.9, 2.05
    box('hm_wallL', (4.0 + dx - dw / 2, 0.12, 2.8), ((-4.0 + dx - dw / 2) / 2, 0.68, 1.4), wall, root)
    box('hm_wallL2', (-0.7 - (dx + dw / 2), 0.12, 2.8), ((dx + dw / 2 - 0.7) / 2, 0.68, 1.4), wall, root)
    box('hm_wallL3', (dw, 0.12, 2.8 - dh), (dx, 0.68, (2.8 + dh) / 2), wall, root)
    for x_ in (dx - dw / 2 - 0.035, dx + dw / 2 + 0.035): box('hm_jamb', (0.07, 0.16, dh + 0.07), (x_, 0.68, (dh + 0.07) / 2), white, root, bevel=0.006)
    box('hm_head', (dw + 0.14, 0.16, 0.07), (dx, 0.68, dh + 0.035), white, root, bevel=0.006)
    box('hm_leaf', (0.04, dw - 0.02, dh - 0.02), (dx - dw / 2 + 0.03, 0.74 + (dw - 0.02) / 2, dh / 2), white, root, bevel=0.008)   # open wide, against the hall's left wall
    # the hall behind it: two walls and a bright end (morning light); seen only through the door
    for x_ in (dx - dw / 2 - 0.1, dx + dw / 2 + 0.1): box('hm_hall', (0.1, 1.7, 2.8), (x_, 0.74 + 0.85, 1.4), wall, root)
    box('hm_hallT', (dw + 0.3, 1.7, 0.1), (dx, 0.74 + 0.85, 2.85), wall, root)
    S['hm_hallend'] = box('hm_hallend', (dw + 0.3, 0.05, 2.8), (dx, 2.45, 1.4), pro('h_hallend', (1, 1, 1), 0.9, emit=srgb('#fff1dc'), es=2.0), root)
    light('hm_hall_l', 'AREA', (dx, 1.9, 2.4), 60, (1.0, 0.93, 0.82), root, size=0.8, rot=(math.radians(35), 0, 0))
    box('hm_wallR', (3.3, 0.12, 2.8), (2.35, 0.68, 1.4), wall, root)
    box('hm_ceil', (8.0, 4.8, 0.08), (0, -1.66, 2.84), wall, root)   # the wide rewind sees the top of the room
    box('hm_wallB', (1.4, 0.12, 0.95), (0, 0.68, 0.475), wall, root); box('hm_wallT', (1.4, 0.12, 0.65), (0, 0.68, 2.475), wall, root)
    box('hm_sill', (1.55, 0.26, 0.04), (0, 0.6, 0.94), white, root, bevel=0.01)
    for x in (-0.7, 0.0, 0.7): box('hm_mull', (0.05, 0.08, 1.2), (x, 0.68, 1.55), white, root)
    for z in (0.95, 2.15): box('hm_rail', (1.45, 0.08, 0.05), (0, 0.68, z), white, root)
    box('hm_glass', (1.4, 0.01, 1.2), (0, 0.69, 1.55), glass('h_glass'), root)
    box('hm_wallS', (0.12, 4.0, 2.8), (-2.2, -1.3, 1.4), wall, root)
    # outside: soft morning daylight (a bright card far behind the glass + green blur of trees)
    S['hm_out'] = box('hm_out', (9, 0.05, 6), (0, 4.5, 1.8), pro('h_outside', (1, 1, 1), 0.9, emit=srgb('#fff4df'), es=4.5), root)
    for i, (x, z, r) in enumerate(((-1.2, 1.5, 0.9), (0.9, 1.9, 1.1), (2.4, 1.2, 0.8))):
        sph('hm_tree', r, (x, 3.6, z), pro('h_leaf', srgb('#9db77a'), 0.9, emit=srgb('#cfe0a6'), es=1.4), root)
    S['hm_sun'] = light('hm_sun', 'AREA', (0.05, 1.2, 1.7), 260, (1.0, 0.9, 0.76), root, size=1.3, size_y=1.1, shape='RECTANGLE')
    kit.aim(S['hm_sun'], H(0.1, -0.2, 0.76))
    light('hm_fill', 'AREA', (0.6, -2.2, 2.2), 45, (0.82, 0.88, 1.0), root, size=3, shadow=False)
    # the desk (top at z 0.76)
    box('hm_desk', (1.4, 0.7, 0.04), (0, 0.0, 0.74), oak, root, bevel=0.006)
    for x in (-0.66, 0.66):
        for y in (-0.31, 0.31): box('hm_leg', (0.045, 0.045, 0.72), (x, y, 0.36), oak, root)
    S['card_home'] = card_obj('card_home', 'card.blue', 0.0856, 0.054, root, CARD_HOME, (0, 0, math.radians(-8)))
    # props for scale: keys, a mug, a notebook, a pen, a lamp
    steel = pro('h_steel', (0.75, 0.76, 0.78), 0.25, 1.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.013, minor_radius=0.0018, location=H(-0.12, 0.06, 0.763)); kr = bpy.context.object
    kr.name = 'hm_keyring'; kr.data.materials.append(steel); kr.parent = root; kr.location = (-0.12, 0.06, 0.763)
    for i, a in enumerate((0.4, -0.2)):
        k = box('hm_key', (0.055, 0.016, 0.003), (-0.12 + 0.035 * math.cos(a), 0.06 + 0.035 * math.sin(a), 0.7625), steel, root, bevel=0.002)
        k.rotation_euler = (0, 0, a)
    cyl('hm_mug', 0.042, 0.095, (0.42, 0.14, 0.808), pro('h_mug', srgb('#2f5d62'), 0.3, coat=0.8), root, verts=32)
    cyl('hm_coffee', 0.038, 0.005, (0.42, 0.14, 0.85), pro('h_coffee', srgb('#3a2414'), 0.15), root, verts=32)
    box('hm_book', (0.21, 0.29, 0.018), (-0.38, -0.02, 0.769), pro('h_book', srgb('#c7533d'), 0.6), root, bevel=0.003, rot=(0, 0, math.radians(6)))
    cyl('hm_pen', 0.0045, 0.14, (0.24, -0.12, 0.7645), pro('h_pen', srgb('#16181c'), 0.3, 0.6), root, rot=(0, math.radians(90), math.radians(-30)), verts=12)
    cyl('hm_lampbase', 0.07, 0.02, (0.55, 0.22, 0.77), steel, root, verts=24)
    cyl('hm_lamparm', 0.008, 0.42, (0.55, 0.22, 0.98), steel, root, verts=8)
    cyl('hm_lamphead', 0.06, 0.1, (0.5, 0.18, 1.18), pro('h_lamph', srgb('#e8e3d8'), 0.5), root, rot=(math.radians(40), 0, math.radians(30)), r2=0.03, verts=24)

def build_machine(o, face):
    """a generic ticket machine (the approved cut's: dark body, screen, a lit BILLETTER sign); front = local +y"""
    if HUM:   # the shared realistic machine (pipeline3d/props, Mads approved 10 Dec 2026); its front is +x, ours +y
        R_ = props.ticket_machine(tuple(o), face + math.pi / 2); S['mach'] = R_['root']; S['mach_p'] = R_
        props.screen(R_, 'machine_home')
        return R_['root']
    root = empty('machine', o); root.rotation_euler = (0, 0, face); S['mach'] = root
    body = pro('m_body', srgb('#2a3036'), 0.45, 0.3, coat=0.4); face_m = pro('m_face', srgb('#3a424a'), 0.5, 0.2)
    box('m_body', (1.0, 0.55, 2.0), (0, 0, 1.0), body, root, bevel=0.03)
    box('m_face', (0.9, 0.012, 1.72), (0, 0.278, 1.02), face_m, root)
    img_plane('m_sign', 0.8, 0.2, 'machine.sign', root, (0, 0.29, 1.84), (math.pi / 2, 0, math.pi), strength=2.0)
    box('m_hood', (0.7, 0.03, 0.54), (0, 0.287, 1.36), M['dark'], root, rot=(math.radians(-6), 0, 0))
    S['m_screen'] = img_plane('m_screen', 0.62, 0.465, 'machine.idle', root, (0, 0.306, 1.36), (math.pi / 2 - math.radians(6), 0, math.pi), strength=1.0)
    box('m_reader', (0.15, 0.07, 0.2), (-0.33, 0.31, 0.99), M['dark'], root, bevel=0.01)
    box('m_slot', (0.3, 0.02, 0.018), (0, 0.29, 0.985), M['dark'], root)
    box('m_tray', (0.62, 0.3, 0.03), (0, 0.42, 0.735), pro('m_steel', (0.6, 0.62, 0.65), 0.3, 1.0), root)
    light('m_scrlight', 'POINT', (0, 0.8, 1.3), 8, (0.7, 0.85, 1.0), root, shadow=False)
    return root

def build_rail():
    """the station platform at RO (lkit.set_rail's halt, dressed as a town station: Megascans pavement on the
    platform, a canopy with the station name, the ticket machine) with the train, and our own carriage at RI"""
    R_ = set_rail(); S['rail'] = R_; T = R_['train']; S['train'] = T
    R_['car']['root'].location.z -= 500    # the kit's own rail carriage sits at RI too: ours (build_car) replaces it
    if NEW_TRAIN:
        # the kit's box train steps far aside (like its carriage) and is switched off; the new train stands at RO in the
        # same generic colours (train.STYLE: pale grey body, dark window band, a muted wine stripe), with its own
        # vestibules behind every door, so no open_rail_doors and no recolour
        T['root'].location.z -= 500
        for o_ in T['root'].children: o_.hide_render = True
        T = train.build_train('RTrain21', RO, cars=2, seat='#2e4f7a', headrest='#24405f'); S['train'] = T   # the carriage shots' blue seats, so the cut from the door to the carriage matches
    else:
        open_rail_doors(T)
        # generic intercity colours (no operator livery): pale grey body, dark window band, a muted wine stripe
        for key, col, rough in (('train', '#dfe3e6', 0.32), ('trainstripe', '#7e2e3a', 0.4), ('tdoor', '#c9ced2', 0.35)):
            b = _bs(M[key]); b.inputs['Base Color'].default_value = (*srgb(col), 1); b.inputs['Roughness'].default_value = rough
            try: b.inputs['Coat Weight'].default_value = 0.6
            except Exception: pass
            b.inputs['Emission Strength'].default_value = 0.0
        M['twin'] = M['twin']   # windows: dark glass with the lit car behind (kept)
    st = R_['halt']
    for o in st.children:
        if o.name.startswith('h_plat'): o.data.materials.clear(); o.data.materials.append(M['pave'])   # Megascans on the PC
    # canopy over the middle of the platform, posts at the back, the station name facing the track
    steel = pro('st_steel', srgb('#5d656b'), 0.35, 0.7); roof = pro('st_roof', srgb('#2c3236'), 0.5, 0.3)
    for x in (-15, -9, -3, 3, 9, 15): cyl('h_cpost', 0.09, 3.3, (x, metro.PLAT_Y - 3.9, 1.65), steel, st, verts=16)
    box('h_canopy', (34, 3.6, 0.16), (0, metro.PLAT_Y - 2.6, 3.36), roof, st, bevel=0.03)
    box('h_cedge', (34, 0.06, 0.28), (0, metro.PLAT_Y - 0.8, 3.3), steel, st)
    for x in range(-15, 16, 5): box('h_clamp', (1.6, 0.14, 0.03), (x, metro.PLAT_Y - 2.0, 3.26), pro('st_lamp', (1, 1, 1), 0.3, emit=(1.0, 0.94, 0.85), es=3.0), st)
    S['st_sign'] = img_plane('st_sign', 2.2, 0.35, 'sign.station', st, (-6.0, metro.PLAT_Y - 0.9, 2.72), (math.radians(90), 0, 0), strength=0.9)
    box('st_signb', (2.3, 0.05, 0.42), (-6.0, metro.PLAT_Y - 0.86, 2.72), steel, st)
    build_machine(RO + MACH, 0.0)
    # our carriage (a regional car seen from inside: both walls with glass windows, ceiling, bays on both sides)
    S['car'] = build_car(RI)

def build_car(IO):
    Cc = {}
    root = empty('Car21', IO); Cc['root'] = root
    sh = empty('Car21Shake', (0, 0, 0), root); Cc['shake'] = sh
    wallm = pro('c_wall', srgb('#e6e8e6'), 0.5); floorm = pro('c_floor', srgb('#4c5257'), 0.6)
    seatm = pro('c_seat', srgb('#2e4f7a'), 0.85); seatm2 = pro('c_seat2', srgb('#24405f'), 0.85)
    poleM = pro('c_pole', (0.78, 0.79, 0.8), 0.25, 1.0); gl = glass('c_glass', (0.86, 0.92, 0.94), 0.04)
    L = 14.0
    box('c_floor', (L, 2.6, 0.2), (0, 0, 0.35), floorm, sh, bevel=0.03)
    for sy in (-1, 1):
        y = sy * 1.3
        box('c_wallLo', (L, 0.1, 0.62), (0, y, 0.76), wallm, sh, bevel=0.02)
        box('c_wallHi', (L, 0.1, 0.62), (0, y, 2.33), wallm, sh, bevel=0.02)
        box('c_win', (L, 0.02, 0.95), (0, y * 0.995, 1.545), gl, sh)
        for px in range(-7, 8, 2): box('c_pillar', (0.22, 0.12, 0.97), (px, y, 1.545), wallm, sh)
        box('c_rack', (L, 0.36, 0.03), (0, sy * 1.05, 2.36), pro('c_rackm', (0.7, 0.72, 0.74), 0.3, 0.8), sh)
    box('c_ceil', (L, 2.7, 0.1), (0, 0, 2.66), wallm, sh)
    lm = pro('c_lampm', (1, 1, 1), 0.3, emit=(1.0, 0.95, 0.86), es=4.0)
    for sy in (-0.42, 0.42): box('c_lamp', (L - 1, 0.14, 0.02), (0, sy, 2.6), lm, sh)
    for ex in (-L / 2, L / 2): box('c_end', (0.1, 2.6, 2.4), (ex, 0, 1.45), wallm, sh)
    box('c_enddoor', (0.12, 0.9, 2.0), (-L / 2 + 0.02, 0, 1.45), pro('c_door', srgb('#9aa3aa'), 0.4, 0.4), sh)
    seat = box('c_seatT', (0.5, 0.7, 0.14), (0, 0, -60), seatm, None, bevel=0.04)
    back = box('c_backT', (0.12, 0.7, 0.72), (0, 0, -60), seatm2, None, bevel=0.04)
    Cc['seats'] = []
    for bx in (-4.8, -2.4, 0.0, 2.4, 4.8):
        for sy in (-1, 1):
            for side in (-1, 1):
                dup(seat, (bx + side * 0.6, sy * 0.88, 0.86), sh); dup(back, (bx + side * 0.92, sy * 0.88, 1.24), sh)
                cyl('c_grab', 0.016, 0.12, (bx + side * 0.92, sy * 0.55, 1.62), poleM, sh, verts=8)
            Cc['seats'].append((bx, sy))
    seat.location = back.location = (0, 0, -300)
    light('c_key', 'AREA', (0, 0, 2.5), 180, (1.0, 0.95, 0.88), root, size=L - 2, size_y=1.4, shape='RECTANGLE')
    light('c_win_l', 'AREA', (0, 2.2, 1.6), 140, (0.85, 0.92, 1.0), root, size=L, size_y=1.0, shape='RECTANGLE', rot=(math.radians(90), 0, 0))
    light('c_win_r', 'AREA', (0, -2.2, 1.6), 90, (0.85, 0.92, 1.0), root, size=L, size_y=1.0, shape='RECTANGLE', rot=(math.radians(-90), 0, 0))
    # outside, not shaking: fields, poles and trees going past on both sides
    import rail
    box('c_ground', (160, 80, 0.2), (0, 0, -0.75), M['grass'], root)
    for sy in (-1, 1): box('c_field', (160, 30, 0.1), (0, sy * 30, -0.62), M['field'], root)
    Cc['poles'] = [cyl('c_tp%d' % i, 0.06, 3.4, (0, 3.6, 1.0), M['fence'], root, verts=8) for i in range(6)]
    Cc['trees'] = [rail.tree('c_tree%d' % i, (0, random.choice((-1, 1)) * random.uniform(7, 16), -0.65), root, h=random.uniform(5, 8)) for i in range(16)]
    Cc['tree_off'] = [random.uniform(0, 1) for _ in Cc['trees']]
    return Cc
def pose_car(t, speed=16.0):
    Cc = S['car']
    Cc['shake'].location = (0, 0, 0.003 * math.sin(t * 7.0) + 0.0015 * math.sin(t * 11.3 + 1)); Cc['shake'].rotation_euler = (0.0025 * math.sin(t * 2.2), 0, 0)
    for i, p in enumerate(Cc['poles']): p.location.x = 40 - ((t * speed + i * 13) % 80)
    for i, tr in enumerate(Cc['trees']): tr.location.x = 60 - ((t * speed * 0.8 + Cc['tree_off'][i] * 120) % 120)

def build_desk():
    """the dark desk at DO (lkit.set_desk) as a walnut top under a warm lamp: the slip, the two complaints, DSB's two
    answers, the two reminders and the FASTHOLDT stamp"""
    S['dk'] = set_desk()
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(wood('desk_walnut', '#2a1a10', '#3e2817'))
    S['dk']['key'].data.energy *= 1.15
    light('dk_win', 'AREA', (DO.x - 3.0, DO.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], DO)
    cyl('dk_pen', 0.0055, 0.15, (DO.x + 0.95, DO.y - 0.52, 0.0055), pro('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(28)), verts=16)
    import random as _r; rnd = _r.Random(21)
    for i in range(24):   # soft city lights far behind the desk (bokeh)
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        sph('dk_bokeh', rnd.uniform(0.03, 0.07), (DO.x + r * math.sin(ang), DO.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)), pro('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))
    S['slip'] = slip('d_slip', 'slip', w=0.6, h=0.84)
    S['comp'] = [slip('d_comp%d' % i, 'complaint', w=0.56, h=0.72) for i in range(2)]
    S['reply'] = [slip('d_reply1', 'reply1', w=0.56, h=0.72), slip('d_reply2', 'reply2', w=0.56, h=0.72)]
    S['rem'] = [slip('d_rem1', 'rem1', w=0.7, h=0.5), slip('d_rem2', 'rem2', w=0.7, h=0.5)]
    S['dl_glow'] = box('d_deadline', (0.42, 0.06, 0.002), (0, 0, -100), pro('d_dlm', srgb('#f6c419'), 0.4, emit=srgb('#f6c419'), es=1.2))
    S['stamp'] = plane('d_stamp', 0.62, 0.204, image_mat('stamp', 0.5, 0.0, alpha=True, emit=1.4))
    try: S['stamp'].active_material.surface_render_method = 'BLENDED'
    except Exception: pass
    S['props'] += [S['slip'], S['stamp'], S['dl_glow']] + S['comp'] + S['reply'] + S['rem']

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(RENDERS[rid][0])
    if need & {'car'}: need.add('rail')
    LOG['sets'] = sorted(need)
    base16(mblur, night=False)
    M['cardedge'] = pro('cardedge', srgb('#f4f4f2'), 0.4, coat=0.5)
    M['leather'] = pro('leather', srgb('#5a3a26'), 0.62, coat=0.15)
    M['hair'] = pro('hair', srgb('#5a3a22'), 0.55, coat=0.2)
    M['pack'] = pro('pack', srgb('#2f5c8f'), 0.75)
    S['props'] = []
    # her: coral vinyl (the approved cut's colour), brown hair, a blue backpack; the phone hand (hand.py v2.1)
    if HUM:
        # her as a real person (pipeline3d/humans): coral sweater (the approved cut's colour), a real-size phone
        S['you'] = P = hfig('you', 'pax_f', {'sweater': '#d9573f', 'pants': '#283040', 'boots': '#2a2420'})
        # 22 Dec 2026 (PC smoke stills of the platform opening): the trousers poked through the sweater's back hem at her
        # hip when she stands turned to the train; the trousers are drawn in a little under the sweater (never seen)
        for o_ in P['mesh']:
            if o_.type == 'MESH' and 'pants' in o_.name and not LAYERS:
                d_ = o_.modifiers.new('r21_tuck', 'DISPLACE'); d_.direction = 'NORMAL'; d_.mid_level = 0.0
                d_.strength = -float(os.environ.get('R21_TUCK', '0.010'))
                i_ = o_.modifiers.find('r21_tuck')
                while i_ > 1 and o_.modifiers[i_ - 1].type != 'ARMATURE':   # right after the armature, before mask + subsurf
                    o_.modifiers.move(i_, i_ - 1); i_ -= 1
            if o_.type == 'MESH' and 'sweater' in o_.name:   # and the sweater sits a hair further out (it dipped behind her hip)
                for m_ in o_.modifiers:
                    if m_.type == 'DISPLACE': m_.strength += float(os.environ.get('R21_SWOUT', '0.008'))
        human.add_phone(P)
        S['knit'] = knit_nodes(P) if KNIT else []; LOG['knit'] = len(S['knit'])
        P['ph'].location.x += float(os.environ.get('R21_PHX', '0.0')); P['ph'].location.z += float(os.environ.get('R21_PHZ', '0.0'))   # the phone sits higher in her hand: the thumb rests low, by "Køb billet", not over the text
        P['ph_glass'] = P['screen']                                     # the kit's plain screen stays as the glass
        P['screen'] = img_plane('you_scr', human.PHONE[0] - 0.008, human.PHONE[1] - 0.012, 'phone.idleBus', P['ph'],
                                (0, 0, human.PHONE[2] / 2 + 0.0008), (0, 0, 0), strength=1.4)
        P['plight'] = light('you_pl', 'POINT', (0, 0, 0.08), 0, (0.75, 0.85, 1.0), P['ph'], shadow=False, shadow_soft_size=0.05)
        try: P['plight'].visible_glossy = False
        except Exception: pass
        S['ph_body'] = P['ph']
        # the card holder at real size (10 x 6.3 cm, 13 mm) in the humans kit's card pinch (add_card / hold_card:
        # fingers folded behind the lower edge, thumb on the front); our leather model rides on the kit's card, whose
        # own box is hidden. Wallet frame (x thickness, front -x; y across; z up) -> card frame (x across, y up, z print)
        human.add_card(P, size=(0.10, 0.063, 0.013), name='holder', color='#5a3a26')
        for o_ in (P['holder'], P['holder_face']): o_.data = bpy.data.meshes.new(o_.name + '_none')   # the kit's own box goes (hide_render alone came back on)
        wl = empty('wallet', (0, 0, 0), P['holder']); S['wallet'] = wl
        wl.matrix_basis = Matrix(((0, -1, 0, 0), (0, 0, 1, 0), (-1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((1.0, 1 / 2.05, 1 / 2.05, 1.0))   # a rotation (det +1, not a mirror), then down to real size: 10 x 6.3 cm, the card 8.8 x 5.5 cm
        wl.location = (0, 0, -float(os.environ.get('R21_WLZ', '0.003')))   # the leather front sits under the kit's thumb (it lies on it, not in it)
        build_wallet(wl)
        S['ycard'] = card_obj('ycard', 'card.youth', 0.18, 0.1136, wl, (YC_X, 0, YC_Z), (math.radians(90), 0, math.radians(-90)), t=0.0015)
        S['wl_s'] = None; S['phand'] = []
        P['holder'].scale = TINY
    else:
        S['you'] = P = fig('you', M['red'], phone=True)
        sph('you_hair', 0.285, (0, 0, 1.08 + 0.24), M['hair'], P['body'], scale=(1.0, 1.0, 0.82))
        box('you_pack', (0.2, 0.42, 0.5), (-0.42, 0.0, 0.82), M['pack'], P['body'], bevel=0.06)
        for sy in (-0.16, 0.16): box('you_strap', (0.05, 0.035, 0.5), (-0.24, sy, 0.98), M['pack'], P['body'], rot=(0, math.radians(-12), 0))
        # her wallet (held in the same hand as the phone; shown instead of the phone in the wallet shot)
        wl = empty('wallet', (0, 0, 0), P['ph']); S['wallet'] = wl; S['wl_s'] = 1.0
        build_wallet(wl)
        S['ycard'] = card_obj('ycard', 'card.youth', 0.18, 0.1136, wl, (YC_X, 0, YC_Z), (math.radians(90), 0, math.radians(-90)), t=0.0015)
        # her hand switches to a card-holder pinch while she holds it (the phone hand is put away by scale)
        pobjs, pwrist = pinch_hand('you_wh', wl, M['skin'] if 'skin' in M else M['red'])
        wl.location = P['hand_wrist'] - pwrist           # the wrist stays where the phone hand's was: same arm poses
        S['wl_loc'] = tuple(wl.location); wl.location = (0, 0, -100)
        S['phand'] = [(o, tuple(o.scale)) for o in P['mesh'] if o.name.startswith(('you_hand', 'you_fng'))]
        P['mesh'] += pobjs + [o for o in wl.children if o.name.startswith('ph_body_wl')]
        S['ph_body'] = [o for o in P['ph'].children if o.name.startswith('ph_body')][0]
        vis(wl, False)
    # the conductor (uniform, cap) with a handheld scanner
    if HUM:   # DSB-like train staff, generic (navy suit, light-blue shirt, tie, plain navy cap; no logos)
        # the conductor was a woman ("Jeg forklare hende ...", her own words in decision 25-0413, checked 16 Dec 2026):
        # the kit's female train inspector; R21_INSP=insp gives back the man
        S['insp'] = hfig('insp', os.environ.get('R21_INSP', 'insp_f'), {'suit': '#1d2a44', 'shoes': '#111114'}); human.dress_inspector(S['insp'], 'train')
        for o_ in S['insp']['mesh']:   # her ponytail poked up through the cap's crown (clip check 16 Dec): tucked under the cap instead
            if 'ponytail' in o_.name: o_.hide_render = True; o_.hide_viewport = True
        CAPK = float(os.environ.get('R21_CAPK', '1.0')); CAPY = float(os.environ.get('R21_CAPY', '0.0'))
        for o_ in bpy.data.objects:     # optional cap fit (R21_CAPK scale, R21_CAPY lift). Default 1.0/0: the kit cap looks right on her; clip flags her skin UNDER the cap (hidden), accepted (brief 6e)
            if o_.name.startswith(S['insp']['arm'].name + '_cap_'):
                if not o_.name.endswith('_badge'): o_.scale = (o_.scale[0] * CAPK, o_.scale[1] * CAPK, o_.scale[2])
                o_.location.y += CAPY
    else:
        S['insp'] = fig('insp', M['uni']); dress_inspector(S['insp'])
    sc_ = empty('insp_scan', (0.48, -0.14, 0.98), S['insp']['body']); S['scan'] = sc_
    if HUM:
        human.add_scanner(S['insp']); props.upgrade_scanner(S['insp'])   # the detailed rugged handheld (pipeline3d/props)
        # upgrade_scanner hides the plain box with hide_viewport, and the kit's grip fit skips hidden props (so his
        # fingers went through the new model): empty the plain meshes instead and keep them visible to the fit
        old_ = S['insp']['scanner']
        for o_ in [old_] + list(old_.children):
            if o_.type == 'MESH' and not o_.name.startswith(old_.name + '_pro'):
                o_.data = bpy.data.meshes.new(o_.name + '_none'); o_.hide_viewport = False
    else:
        box('scan_b', (0.07, 0.14, 0.24), (0, 0, 0), M['dark'], sc_, bevel=0.015)
        box('scan_w', (0.072, 0.1, 0.06), (0.002, 0, 0.06), pro('scanred', (0.4, 0.02, 0.02), 0.3, emit=(1, 0.15, 0.1), es=5), sc_)
    S['extras'] = []
    if 'home' in need: build_home()
    if 'rail' in need:
        build_rail()
        S['queue'] = [hfig('q0', 'pax_m', {'shirt': '#3d5a78'}, M['pB']), hfig('q1', 'old_f', {}, M['pC'])]
        S['wait'] = [hfig('w0', 'pax_f', {'sweater': '#8a3b3b', 'pants': '#2b2f38'}, M['pD']), hfig('w1', 'pax_m', {'shirt': '#5b6b3a'}, M['pE']),
                     hfig('w2', 'old_f', {}, M['pB'])]
        # seated riders: the pawns, until the humans kit has a sitting pose (asked for 10 Dec); hidden with HUM
        S['ride'] = [hfig('r0', 'pax_m', {'shirt': '#4a4f5a'}, M['pE']), hfig('r1', 'old_f', {}, M['pC'])]
        for P_ in S['ride']:
            if not P_.get('human'): slim(P_)
        # the threshold line in front of our door: red until the ticket is bought, then green (two strips + a light)
        S['line_r'] = box('th_red', (1.3, 0.08, 0.006), R(0, metro.PLAT_Y - 0.12, 0.004), pro('th_redm', (0.5, 0.03, 0.02), 0.4, emit=(1.0, 0.12, 0.08), es=6.0))
        S['line_g'] = box('th_grn', (1.3, 0.08, 0.002), R(0, metro.PLAT_Y - 0.12, 0.001), pro('th_grnm', (0.03, 0.4, 0.15), 0.4, emit=(0.15, 1.0, 0.45), es=6.0))
        S['line_l'] = light('th_light', 'AREA', R(0, metro.PLAT_Y - 0.12, 0.25), 0, (1.0, 0.2, 0.15), size=1.3, size_y=0.2, shape='RECTANGLE', shadow=False, rot=(math.pi, 0, 0))
        S['props'] += [S['line_r'], S['line_g']]
    if 'desk' in need: build_desk()
    if HUM and LAYERS:
        LOG['tuck'] = {P_['arm'].name: human.tuck_layers(P_, waist=0.10, waist_pull=0.012) for P_ in [S['you']] + S.get('queue', []) + S.get('wait', [])}
    # lights at a screen show as discs in the screen glass: those lights light, but are not seen in reflections
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.parent is not None and ('_ph' in o.parent.name or o.parent.name.startswith(('insp_scan', 'machine'))):
            try: o.visible_glossy = False
            except Exception: pass
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith(('phone', 'machine')) and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])

# ---------- per-frame posing ----------
def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S.get('props', []): o.location = (0, 0, -100)
    P = S['you']
    if P.get('human'): P['holder'].scale = TINY
    else: vis(S['wallet'], False); S['wallet'].location = (0, 0, -100)
    S['ph_body'].hide_render = False; S['ph_body'].scale = (1, 1, 1); screen_vis(P, True)
    for o, sc0 in S.get('phand', []): o.scale = sc0
    for P in FIGS:
        for o in P['mesh']: o.hide_render = False
    arm(S['you'])
    if 'line_l' in S: S['line_l'].data.energy = 0

def _v3(loc, z=0.0):
    return V((loc[0], loc[1], loc[2] if len(loc) > 2 else z))
def qpos(i):
    # the queue at the ticket machine, 0.95 m apart (she is third, at P_QUEUE)
    return R(MACH.x + 0.05 * i, MACH.y + 1.05 + 1.1 * i, 0)
def repose(P, loc, face, t, bob=0.0, tilt=0.0, sq=1.0, k=None, dist=None):
    """pose her again after a path / face change: pawn (bob, tilt, squash) or human (walk weight k, distance)"""
    if P.get('human'):
        k0, d0, sp, a = P.get('_wk', (0.0, 0.0, 1.3, 'swing'))
        human.pose(P, loc, face, t, walk_k=k0 if k is None else k, speed=sp, dist=d0 if dist is None else dist, arms=a)
    else:
        pose_pawn(P, loc, face, bob, tilt, 1.0, sq) if sq != 1.0 else pose_pawn(P, loc, face, bob, tilt)
def board_h(t, t0, a, b):
    """a real person steps over the gap and in (0.9 s walk, the floor 5 cm up): returns loc, walk weight, distance"""
    u = rm(t, t0, t0 + 0.9); loc = Vector(a).lerp(Vector(b), eio(u)); loc.z = a[2] + (b[2] - a[2]) * eio(rm(t, t0 + 0.25, t0 + 0.55))
    k = math.sin(min(u, 1.0) * math.pi) ** 0.5 if 0 < u < 1 else 0.0
    return loc, k, (Vector(b) - Vector(a)).length * eio(u)
def arm(P, reach=0.0, lift=0.0, keep=None):
    """the phone hand: Mads's vinyl hand (lkit.pose_arm) or the human's real grip (human.hold_phone)"""
    if P.get('human') and keep:   # one kept grip (grips.json): held still, the fit tipped the thumb between two answers from frame to frame (24 Dec)
        with human.kept_grip(P, 'r', keep): human.hold_phone(P, lift=lift, reach=reach)
    elif P.get('human'): human.hold_phone(P, lift=lift, reach=reach)   # the kit's grip fit (grasp.py) settles every finger on the phone
    else: pose_arm(P, reach, lift)
def pov_hide(on):
    # her view: hide her own figure (hair, backpack and straps too) but keep the arm, hand and phone
    P = S['you']
    if P.get('human'):
        # a real body is one skinned mesh: the camera sits at her eyes (clip start past the head), only the hair,
        # brows and eyes are hidden; what she sees of her own arm, hand and sweater is what you'd see yourself
        human.hide_head(P, on)
        cam_ = bpy.context.scene.camera
        if cam_: cam_.data.clip_start = 0.13 if on else 0.02
        return
    hide_self(P, on)
    for o in S.setdefault('you_extra', [o for o in bpy.data.objects if o.name.startswith(('you_hair', 'you_pack', 'you_strap'))]): o.hide_render = on
def screen_vis(P, on):
    # the screen and every preloaded image layer of it (the layers are copies: they keep their own hide flag)
    for o in [P['screen']] + list((lkit.LAYERS.get(P['screen'].name) or {}).values()): o.hide_render = not on
def stand(P, loc, face, t, seed=0.0, z=0.0, arms='still'):
    if P.get('human'):
        human.pose(P, _v3(loc, z), face, t, walk_k=0.0, arms=arms); human.look(P, 0.04 * math.sin(0.7 * t + seed), 0.05 * math.sin(0.31 * t + 2 * seed)); return
    b, tl = idle(t, seed); pose_pawn(P, _v3(loc, z), face, b, tl)
def head_of(P):
    # a real person's head point (between the eyes), for another figure to look at
    bpy.context.view_layer.update(); b = P['arm'].pose.bones['head']; return P['arm'].matrix_world @ ((b.head + b.tail) / 2)
def eyes_on(P, t, pt, reading=False, blinks=()):
    # real gaze (HUMANS.md 'Living eyes'): the eyes hold a real point while the head moves; call after the holds
    if P.get('human') and pt is not None: hface.life(P, t, look_at=pt, reading=reading, blinks=blinks, alive=EYES_ALIVE)
def queue_eyes(t):
    # the queue reacts differently (shot rule 8): the front man reads the machine's screen, the woman behind him
    # looks past him at it; default darts otherwise
    m = world_of(S['mach_p']['screen']) if 'mach_p' in S else (world_of(S['mach']) + Vector((0, 0, 1.32)) if 'mach' in S else None)
    for i, P in enumerate(S.get('queue', [])):
        if i == 0: eyes_on(P, t, m, reading=True)
        elif i == 1: eyes_on(P, t, m + Vector((0.0, 0.0, 0.1)) if m is not None else None)
def _path_len(path):
    pts = [Vector((p[0], p[1], 0)) for p in path]; return sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
def walker(P, path, t, t0, speed=1.3, face0=None, z=0.0, arms='swing'):
    loc, face, bob, tilt, mv = walk(path, t, t0, speed, face0)
    loc = _v3(loc, z)
    if P.get('human'):
        if z: loc = V((loc.x, loc.y, z))
        d = min(max(t - t0, 0.0) * speed, _path_len(path))          # the distance walked: the planted foot stays put
        k = 1.0 if mv else 0.0
        ease = 0.35                                                  # blend in/out of the walk over ~0.35 s
        k = min(1.0, max(0.0, (t - t0) / ease)) * min(1.0, max(0.0, (_path_len(path) / speed + t0 - t) / ease)) if mv else 0.0
        human.pose(P, loc, face, t, walk_k=k, speed=speed, dist=d, arms=arms)
        P['_wk'] = (k, d, speed, arms)
    else:
        pose_pawn(P, loc, face, bob, tilt)
    return loc, face, mv
def show_wallet(on):
    P = S['you']; screen_vis(P, not on)
    if P.get('human'):
        P['holder'].scale = (1, 1, 1) if on else TINY; P['ph_glass'].hide_render = on
    else:
        vis(S['wallet'], on, S['wl_s'])
        S['wallet'].location = S['wl_loc'] if on else (0, 0, -100)   # put away far below (a scaled-down pinch inside the phone counted as a clip)
    S['ph_body'].scale = TINY if on else (1, 1, 1)               # by scale: the clip run then skips the put-away phone
    # (human: the phone object carries the screen, glass and light as children, so they go with it)
    for o, sc0 in S['phand']: o.scale = TINY if on else sc0       # the phone grip is put away; the pinch is in wl
    for o in bpy.data.objects:
        if o.name.startswith(P['screen'].name + '|'): o.hide_render = on

def train_x(t, sid):
    """the train: in at the platform (doors shut) at the start; doors open 10.8 s for her; shut 12.16 s; for the rule
    shot open again; she steps in 33.63 s, the doors shut, it leaves from 35.5 s"""
    if sid in ('rule', 'first', 'send'):
        door = 1.0 - eio(rm(t, C['hopIn2'] + 0.95, C['hopIn2'] + 1.35))   # after her second step (board() takes 0.84 s)
        x = TX + 22 * (rm(t, C['depart'], C['depart'] + 3.0) ** 2)
        return x, door
    door = eio(rm(t, C['queueStep'] + 0.4, C['queueStep'] + 0.9)) * (1 - eio(rm(t, C['hopIn'] + 0.9, C['hopIn'] + 1.3)))   # shut only once she is in
    return TX, door

def pose_rail(t, sid):
    x, door = train_x(t, sid); (train.pose_train if NEW_TRAIN else pose_train)(S['train'], x, door)
    you = S['you']
    # people waiting further down the platform
    for i, (P, (px, py), f) in enumerate(zip(S['wait'], ((-8.5, -3.2), (-10.2, -3.6), (6.5, -3.4)), (90, 70, 110))):
        stand(P, R(px, py, 0), math.radians(f), t, i * 1.3)
    if sid in ('platform', 'wallet'):
        # she walks onto the platform beside the train, stops, takes her wallet out and finds the wrong card
        a = SH['platform'][0]
        L = max(0.6, min(float(os.environ.get('R21_WALKMAX', '1.6')), 1.3 * (C['walletOpen'] - 0.4 - (a - 0.2))))   # 22 Dec: the opening: she is walking in while the hook is spoken (was max 2.6 m)
        arr = a - 0.2 + L / 1.3
        loc, face, mv = walker(you, ((P_WALLET.x - L, P_WALLET.y - 0.35 * L / 2.6), (P_WALLET.x - 0.9 * L / 2.6, P_WALLET.y - 0.08 * L / 2.6), (P_WALLET.x, P_WALLET.y)), t, a - 0.2, 1.3)
        loc = R(loc.x, loc.y, 0); face = smooth_angle(face, FACE_TRACK, eio(rm(t, arr - 0.3, arr + 0.1)))
        if you.get('human'): repose(you, loc, face, t)
        else: b, tl = idle(t); pose_pawn(you, loc, face, b if not mv else you['body'].location.z, tl)
        show_wallet(True)      # she has the wallet in her hand from the first frame (no pop); the arm lifts it
        lift = eio(rm(t, C['walletOpen'] - 0.5, C['walletOpen'] + 0.1)) * 0.6
        if you.get('human'):     # she lifts the holder from her side to read it, print towards her
            human.hold_card(you, lift=0.45 * lift / 0.6, aim=math.pi, name='holder', height=0.14 * lift / 0.6, reach=0.0)
            if t > C['walletOpen'] - 0.35: eyes_on(you, t, world_of(you['holder']), reading=True)   # eyes lead: on the holder as it rises
        else: arm(you, 0.0, lift)
        out = eio(rm(t, C['cardOut'] - 0.1, C['cardOut'] + 0.35))
        S['ycard'].location = (YC_X, 0, YC_Z + 0.105 * out)
        for i, P in enumerate(S['queue']): stand(P, qpos(i), math.radians(-90), t, i)
        queue_eyes(t)
    elif sid in ('queue', 'board'):
        # the queue at the machine; she gives up, walks to the open door and steps in (doors shut behind her)
        qs = rm(t, C['queueStep'], C['queueStep'] + 0.6)
        for i, P in enumerate(S['queue']):
            stand(P, qpos(i) - Vector((0, 0.18 * eio(qs) if i == 1 else 0.0, 0)), math.radians(-90), t, i)
        queue_eyes(t)
        show_wallet(False)     # the phone is back in her hand (every shot sets this itself: frames render in any order)
        t_walk = C['queueStep'] + 0.25
        if t < C['hopIn']:
            loc, face, mv = walker(you, ((P_QUEUE.x, P_QUEUE.y), (P_QUEUE.x + 1.0, P_QUEUE.y + 0.15), (DOOR.x, DOOR.y - 0.62)), t, t_walk, 2.4, math.radians(-90))
            loc = R(loc.x, loc.y, 0)
            if t < t_walk: face = math.radians(-90)
            elif t > t_walk + 0.6: face = smooth_angle(face, FACE_TRACK, eio(rm(t, t_walk + 0.6, C['hopIn'])))
            if you.get('human'): repose(you, loc, face, t)
            else: pose_pawn(you, loc, face, you['body'].location.z if mv else idle(t)[0], you['body'].rotation_euler.y if mv else 0.0)
        elif you.get('human'):
            loc, k, d = board_h(t, C['hopIn'], R(DOOR.x, DOOR.y - 0.62, 0), R(INSIDE.x, INSIDE.y, INSIDE.z))
            you['_wk'] = (k, 0.0, 1.2, 'swing'); repose(you, loc, FACE_TRACK, t, k=k, dist=d)
        else:
            loc, bob, sq, ins = board(t, C['hopIn'], R(DOOR.x, DOOR.y - 0.62, 0), R(INSIDE.x, INSIDE.y, INSIDE.z), 0.03, 0.05)
            pose_pawn(you, loc, FACE_TRACK, bob, 0.0, 1.0, sq)
        arm(you)
    else:   # rule, first, send: at the door, the phone up; the ticket arrives, the line turns green, she steps in
        show_wallet(False)
        if t < C['hopIn2']:
            stand(you, R(P_RULE.x, P_RULE.y, 0), FACE_TRACK, t)
        else:
            if you.get('human'):
                loc, k, d = board_h(t, C['hopIn2'], R(P_RULE.x, P_RULE.y, 0), R(INSIDE.x, INSIDE.y, INSIDE.z))
                you['_wk'] = (k, 0.0, 1.2, 'swing'); repose(you, loc + Vector((x - TX, 0, 0)), FACE_TRACK, t, k=k, dist=d)
            else:
                loc, bob, sq, ins = board(t, C['hopIn2'], R(P_RULE.x, P_RULE.y, 0), R(INSIDE.x, INSIDE.y, INSIDE.z), 0.03, 0.05)
                pose_pawn(you, loc + Vector((x - TX, 0, 0)), FACE_TRACK, bob, 0.0, 1.0, sq)   # inside, she leaves with the train
        up = 1 - eio(rm(t, C['hopIn2'] - 0.35, C['hopIn2'] + 0.1))
        arm(you, 0.0, 0.85 * up, keep='phone' if t < POV_END[0] else None)   # her view of the phone (799-939): one kept grip
        if up > 0.5: eyes_on(you, t, world_of(you['screen']), reading=True)   # on her phone until it drops for the step in
        ok = t >= C['buyOk']
        phone_on(you, 'phone.ok' if ok else 'phone.buy', 'ok' if ok else None, t)
        g = rm(t, C['buyOk'], C['buyOk'] + 0.25)
        S['line_r'].location = R(0, metro.PLAT_Y - 0.12, 0.004) if g < 1 else (0, 0, -100)
        S['line_g'].location = R(0, metro.PLAT_Y - 0.12, 0.0045) if g > 0 else (0, 0, -100)
        S['line_g'].scale = (max(g, 1e-3), 1, 1)
        S['line_l'].data.color = (1.0, 0.2, 0.15) if g < 0.5 else (0.2, 1.0, 0.45)
        S['line_l'].data.energy = 60 * (1 - rm(t, C['depart'], C['depart'] + 1.5))
        S['line_l'].location = R(0, metro.PLAT_Y - 0.12, 0.25)
        for i, P in enumerate(S['queue']): stand(P, qpos(i), math.radians(-90), t, i)
        queue_eyes(t)

def pose_carriage(t, sid):
    pose_car(t)
    you = S['you']; shk = S['car']['shake']
    stand(you, I(2.7, 0.02, CF), math.radians(180), t)
    arm(you, 0.0, float(os.environ.get('R21_LIFT', '1.3')) if you.get('human') else 0.85)   # the phone stays up: the purchase isn't done when he arrives
    if you.get('human'): human.thumb(you, tap=math.sin(math.pi * rm(t, C['appTap'] - 0.15, C['appTap'] + 0.35)))   # taps "Køb billet"
    phone_on(you, 'phone.buy', None, t)
    # the conductor comes down the aisle, then stops in front of her and raises the scanner
    P = S['insp']; t0 = SH['app'][0] - 0.3      # down the aisle while she taps; in front of her before the slam
    path = ((-3.4, -0.02), (-0.4, 0.06), (float(os.environ.get('R21_INSPX', '0.8')) if P.get('human') else 1.55, 0.16))     # in the aisle (the seats start at y 0.53); ends beside her phone
    if P.get('human'):
        walker(P, [(I(x_, y_, 0).x, I(x_, y_, 0).y) for x_, y_ in path], t, t0, 1.5, z=I(0, 0, CF).z, arms='keep_r')
    else:
        loc, face, bob, tilt, mv = walk(path, t, t0, 1.5)
        if not mv: bob, tilt = idle(t, 2)
        pose_pawn(P, I(loc.x, loc.y, CF), face, bob, tilt)
    up = eio(rm(t, C['slam'] - 0.6, C['slam'] - 0.25))
    if P.get('human'):       # scanner held at the waist while he walks, raised towards her phone as he stops
        bpy.context.view_layer.update()
        human.hold_scanner(P, 0.25 + 0.75 * up, target=world_of(S['you']['screen']))
        # eyes lead: on her (her face) as he comes down the aisle, down to her phone just before the scanner rises
        scr = world_of(S['you']['screen'])
        eyes_on(P, t, scr if t > C['slam'] - 0.9 else scr + Vector((0, 0, 0.32)), blinks=(C['slam'] - 0.95,))
    else: S['scan'].location = (0.48 + 0.05 * up, -0.14, 0.98 + 0.18 * up)
    rdx, rdy = (float(os.environ.get('R21_SEATDX', '-0.58')), float(os.environ.get('R21_SEATY', '0.72'))) if HUM else (-0.48, 0.64)
    for P_, (x, y) in zip(S['ride'], ((-2.4 + rdx, rdy), (2.4 + rdx, -rdy))):   # aisle-side place of the double seat, hips near the back (real people)
        if P_.get('human'): human.sit(P_, I(x, y, float(os.environ.get('R21_SEATZ', '0.955'))), math.radians(0), t, I(0, 0, CF).z)
        else: pose_pawn(P_, I(x, y, 0.94), math.radians(0), idle(t, x)[0] * 0.3, 0.0, 0.84)   # on the seat (its top is at 0.94), not through it
    if S['ride'] and S['ride'][0].get('human') and P.get('human'):
        eyes_on(S['ride'][0], t, head_of(P))   # one rider glances up at the conductor, the other ignores him (rule 8)

# the desk layout (DO-relative): fine in the middle; letters on the left, answers on the right; reminders in the
# middle-right; the verdict: slip with the two reminders, the stamp on the slip
SLIP0 = Vector((0.0, 0.06, 0.006))
COMP = [Vector((-0.38, 0.02, 0.004)), Vector((-0.27, -0.06, 0.008))]
REPL = [Vector((0.36, 0.04, 0.005)), Vector((0.47, -0.05, 0.009))]
REM = [Vector((1.28, 0.06, 0.012)), Vector((1.36, -0.12, 0.016))]
# verdict stacked for the tall frame: the slip on top, the two reminders fanned below it, the stamp on the slip only
VSLIP = Vector((-0.1, 0.3, 0.006)); VREM = [Vector((0.0, -0.22, 0.012)), Vector((0.07, -0.48, 0.016))]
def lay(o, p, rz=0.0):
    o.location = DO + p; o.rotation_euler = (0, 0, rz)
def drop_on(o, t, t0, p, rz=0.0, air=(0.3, -0.55, 0.9)):
    if t < t0 - 0.02: o.location = (0, 0, -100); return
    loc, rot, u = drop(t, t0 - 0.32, DO + p + Vector(air), DO + p, (0.6, -0.3, 1.0 + rz), (0, 0, rz))
    o.location = loc; o.rotation_euler = rot
def slide_in(o, t, t0, p, rz=0.0, frm=(1.6, 0.4, 0.0), dur=0.45):
    u = eo(rm(t, t0, t0 + dur)); o.location = DO + p + Vector(frm) * (1 - u); o.rotation_euler = (0, 0, rz + 0.25 * (1 - u))

def pose_desk(t, sid):
    if sid == 'fine':
        drop_on(S['slip'], t, C['slam'], SLIP0, 0.05)
    elif sid in ('complaint', 'reminders'):
        lay(S['comp'][0], COMP[0], 0.06)
        drop_on(S['comp'][1], t, C['letter2'] + 0.1, COMP[1], -0.04)
        drop_on(S['reply'][0], t, C['reply1'] + 0.1, REPL[0], -0.05)
        drop_on(S['reply'][1], t, C['reply2'] + 0.1, REPL[1], 0.04)
        dl = rm(t, C['deadline'], C['deadline'] + 0.25)
        if dl > 0: S['dl_glow'].location = DO + REPL[1] + Vector((0.02, -0.2, 0.0026)); S['dl_glow'].rotation_euler = (0, 0, 0.04); S['dl_glow'].scale = (dl, 1, 1)
        drop_on(S['rem'][0], t, C['rem1'] + 0.05, REM[0], -0.04, (0.2, -0.5, 1.0))
        drop_on(S['rem'][1], t, C['rem2'] + 0.05, REM[1], 0.05, (0.2, -0.5, 1.0))
    elif sid == 'verdict':
        a = SH['verdict'][0]
        slide_in(S['slip'], t, a + 0.12, VSLIP, 0.04, (-1.5, 0.3, 0))
        slide_in(S['rem'][0], t, a + 0.42, VREM[0], -0.06)
        slide_in(S['rem'][1], t, a + 0.72, VREM[1], 0.07)
        st = C['stamp']
        if t >= st - 0.12:
            u = rm(t, st - 0.12, st); s = 1.0 + 0.6 * (1 - eo(u))
            S['stamp'].location = DO + VSLIP + Vector((0.0, 0.07, 0.03 + 0.3 * (1 - u))); S['stamp'].rotation_euler = (0, 0, 0.22)
            s *= 0.82; S['stamp'].scale = (s, s, s)   # 0.51 m wide: stays on the 0.6 m slip
    D = S['dk']
    D['red'].data.energy = 240 * pulse(t, [C['slam']] if sid == 'fine' else [C['stamp']] if sid == 'verdict' else [])

def pose_home(t, sid):
    glint = pulse(t, [C['deskGlint']]) if sid == 'desk2' else 0.0
    S['hm_sun'].data.energy = 260 * (1 + 0.6 * glint)
    if sid == 'hook' and 'homeWalk' in C and t >= C['homeWalk'] - 0.05:
        # the rewind (Mads 16 Dec 2026): she hurries past the desk and out the door; the card stays behind.
        # She enters behind the close camera (it is at y -0.3, she walks at y -0.9) and is in frame as it pulls out.
        P = S['you']; pts = [(H(x, y, 0).x, H(x, y, 0).y) for x, y in HOME_PATH]
        walker(P, pts, t, C['homeWalk'], 1.8, arms='keep_r')
        arm(P, 0.0, 0.0)                  # her phone low in her right hand, as she leaves

# ---------- the camera timeline (cam.py): one segment per place or time ----------
def F(loc, tgt, lens=35, fstop=2.8, focus=None, shake=0.15):
    return CP.F(tuple(loc), tuple(tgt), lens, fstop, tuple(focus if focus is not None else tgt), shake)
def world_of(o, local=(0, 0, 0)):
    bpy.context.view_layer.update(); return o.matrix_world @ Vector(local)
def normal_of(o, axis=(0, 0, 1)):
    bpy.context.view_layer.update(); return (o.matrix_world.to_3x3().normalized() @ Vector(axis)).normalized()
CAMS = []; MAKING = [False]
POV_END = [C['hopIn2'] - 0.3]      # the rule shot is her view until here (into the screen), then the platform
def make_cams():
    """the framings come from the posed scene, so they follow the props exactly (call after build)"""
    sc = bpy.context.scene; CAMS.clear(); have = set(LOG['sets']); MAKING[0] = True
    try: _make_cams(sc, have)
    finally: MAKING[0] = False
def pov_frame(t, have, need, fallback, d=0.6, lens=35, fstop=2.8, yaw=10.0, pitch=0.0):
    # the camera near the screen's normal, d in front of it, aimed at its centre, sharp. Mads 10 Dec 2026: a slight
    # natural tilt looks better than dead square; never tilted down or away. So the lens sits yaw degrees to the side
    # of the normal at the screen's own height (pitch 0): the phone turns a little sideways, never tips down or away.
    if need in have:
        bpy.context.scene.frame_set(int(round(t * FPS))); pose_scene(t); bpy.context.view_layer.update()
        c = world_of(S['you']['screen']); n = normal_of(S['you']['screen'])
    else:
        c, n = Vector(fallback), Vector((0, -1, 0.25)).normalized()
    n = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ n
    side = n.cross(Vector((0, 0, 1))).normalized()
    n = (Matrix.Rotation(math.radians(pitch), 3, side) @ n).normalized()
    # aim a little above the screen so the phone sits below the 2-line caption (its header was hidden under it)
    return F(c + n * d, c + Vector((0, 0, 0.045 if HUM else 0.07)), lens, fstop, c)
class creep_pull(CP.move):
    """the hook + rewind (16 Dec 2026): a constant slow creep A -> B (under the move threshold: it reads as a held,
    living frame) until t_split, then one eased pull B -> C over dur seconds, then C holds (with drift).
    With back=(C2, t_pan_end, D, t_push, push_dur) (Mads 16 Dec 15:46: "quickly zoom back in as she leaves"): after
    the pull the camera keeps turning gently with her (C -> C2) and, as she reaches the door, pushes straight back in
    to the card (C2 -> D) and holds it. Out, with her, back: one continuous move with no dead stop in between."""
    kind = 'pull'
    def __init__(self, A, B, C_, t_split, dur, back=None):
        super().__init__(A, C_); self.Bm, self.ts, self.d, self.back = B, t_split, dur, back
    def __call__(self, t, a, b):
        if t < self.ts:
            u, e = CP.rm(t, a, self.ts), 0.15          # ease in over the first 15 %, then constant speed (no stop before the pull)
            k = (u * u / (2 * e) if u < e else u - e / 2) / (1 - e / 2)
            f = CP.blend(self.A, self.Bm, k)
        elif not self.back or t < self.ts + self.d:
            f = CP.blend(self.Bm, self.B, CP.e_io(CP.rm(t, self.ts, self.ts + self.d)))
        else:
            C2, tp, D, tb, db = self.back
            if t < tb:
                f = CP.blend(self.B, C2, CP.rm(t, self.ts + self.d, tb))           # constant gentle turn with her
            else:
                f = CP.blend(C2, D, CP.e_io(CP.rm(t, tb, tb + db)))               # the quick push back to the card
        return f.moved(loc=f.loc + CP.drift(t, self.seed, self.amp))
class aim_handover(CP.handover):
    """22 Dec 2026 (PC smoke stills): the plain hand-over from the wide platform frame to over her shoulder pitched down
    half-way and showed her legs mid-move. Here the aim POINT slides from her (on A's own line of sight, so A frames
    exactly as before) to the card, so every frame of the move looks at her hand. Still one move (kind 'handover')."""
    def __init__(self, A, B, on, **kw):
        u = (A.tgt - A.loc) / np.linalg.norm(A.tgt - A.loc); d = float((CP.V(on) - A.loc) @ u)
        super().__init__(A.moved(tgt=A.loc + u * d), B, **kw)
    def __call__(self, t, a, b):
        w0, w1 = self.window(a, b, self.t0, self.t1); k = self.ease(CP.rm(t, w0, w1)); A, B = self.A, self.B
        loc = CP.lerp(A.loc, B.loc, k); tp = CP.lerp(A.tgt, B.tgt, k); up = (tp - loc) / np.linalg.norm(tp - loc)
        sl = CP.blend(A, B, k); us = (sl.tgt - sl.loc) / np.linalg.norm(sl.tgt - sl.loc)
        w = k ** float(os.environ.get('R21_HOW', '2.0'))   # early: aim at her hand; late: the even slerp turn (no fast swing at the end)
        u = up * (1 - w) + us * w; u = u / np.linalg.norm(u)
        f = CP.F(loc, loc + u * float(np.linalg.norm(tp - loc)), CP.lerp(A.lens, B.lens, k), CP.lerp(A.fstop, B.fstop, k),
                 CP.lerp(A.focus, B.focus, k), CP.lerp(A.shake, B.shake, k))
        return f.moved(loc=f.loc + CP.drift(t, self.seed, self.amp))
def _make_cams(sc, have):
    sh = lambda sid: SH[sid]
    def at(t):   # pose the scene at time t (no camera) and update
        sc.frame_set(int(round(t * FPS))); pose_scene(t); bpy.context.view_layer.update()
    segs = []
    # 1 home, 0.00-4.21: a slow push on the card in the morning light; out into the window's light (the rewind)
    c = H(*CARD_HOME)
    A = F(H(0.12, -0.46, 1.08), c + Vector((0.0, 0.07, 0.0)), 40, 2.8, c)
    B = F(H(0.09, -0.3, 0.97), c + Vector((0.0, 0.05, 0.0)), 40, 2.4, c)
    win = H(0.0, 0.69, 1.55)
    if SH['platform'][0] <= 0.0:
        pass   # 22 Dec 2026: no desk hook; the Reel opens on the platform (the home set is used again from desk2)
    elif 'pullOut' in C:
        # the rewind (Mads 16 Dec 2026): a slow creep on the card while the hook is spoken, then ONE quick smooth pull
        # out (pull = context: she leaves without it), she walks past the desk, and the camera follows her through the
        # door into the hall's light (into_light -> the platform's light_out)
        Cw = F(H(0.42, -3.75, 1.42), H(-0.5, -0.25, 0.98), 30, 4.0, H(-0.35, -0.75, 1.0))
        door_l = H(HOME_DOOR.x, 2.4, 1.15)
        if 'pushBack' in C:   # Mads 16 Dec 15:46: as she leaves, quickly back in to the card: she forgot it; soft focus out
            Cw2 = F(H(0.30, -3.70, 1.42), H(-0.72, -0.12, 0.98), 30, 4.0, H(-0.35, -0.75, 1.0))
            D = F(H(0.10, -0.33, 0.99), c + Vector((0.0, 0.05, 0.0)), 40, 2.4, c)
            segs.append(CP.seg('home', 0.0, SH['platform'][0], creep_pull(A, B, Cw, C['pullOut'], 1.0, back=(Cw2, C['pushBack'], D, C['pushBack'], 0.6)),
                               exit=CP.blur_in(dur=0.45), subject=tuple(c), name='home (hook + rewind)'))
        else:
            segs.append(CP.seg('home', 0.0, SH['platform'][0], creep_pull(A, B, Cw, C['pullOut'], 1.0),
                               exit=CP.into_light(tuple(door_l), dur=0.75, end_dist=1.3, normal=(0, -1, 0)), subject=tuple(c), name='home (hook + rewind)'))
    else:
        segs.append(CP.seg('home', 0.0, SH['platform'][0], CP.push(A, B), exit=CP.into_light(tuple(win), dur=0.5, end_dist=0.55), subject=tuple(c), name='home (hook)'))
    # 2 platform, 4.21-8.11: out of the train's headlamp to the platform; she walks in; hand-over to her wallet;
    #   into the wrong card (it becomes the right one on the desk)
    lamp = R(TX + train.LAMP[0], train.LAMP[1], train.LAMP[2]) if NEW_TRAIN else R(TX + metro.CAR_L / 2 + 0.42, -0.85, 0.75)
    pw = R(*P_WALLET)
    A = F(R(5.2, -4.85, 1.7), R(-2.2, -1.9, 1.15), 32, 4.0, pw + Vector((0, 0, 1.2)))
    if SH['platform'][0] <= 0.0:   # 22 Dec 2026: the opening frame (v1's wide platform frame: station sign, other passengers, the train; she starts near the centre)
        _a = [float(x) for x in os.environ.get('R21_OPENA', '5.2,-4.85,1.7,-2.2,-1.9,1.15,32').split(',')]
        A = F(R(*_a[0:3]), R(*_a[3:6]), _a[6], 4.0, pw + Vector((0, 0, 1.2)))
    if 'rail' in have:
        at(C['cardOut'] + 0.45); cardc = world_of(S['ycard']); cardn = normal_of(S['ycard'])
    else:
        cardc = pw + Vector((0.06, 0.42, 1.2)); cardn = Vector((0, -1, 0))
    if HUM and 'rail' in have:   # a real-size holder: over her right shoulder, ~0.5 m from the card, along its face
        od = (cardn.normalized() + Vector((float(os.environ.get('R21_OTSX', '0.55')), 0, 0.15))).normalized()
        B = F(cardc + od * float(os.environ.get('R21_OTSD', '0.36')), cardc + Vector((0, 0, -0.01)), 45, 2.8, cardc)
    else:
        B = F(pw + Vector((0.66, -0.18, 1.48)), cardc + Vector((0, 0, -0.02)), 45, 2.4, cardc)
    _HO = (lambda A_, B_, **k_: aim_handover(A_, B_, tuple(pw + Vector((0, 0, 1.05))), **k_)) if SH['platform'][0] <= 0.0 and os.environ.get('R21_AIMHO', '1') == '1' else CP.handover
    segs.append(CP.seg('platform', SH['platform'][0], SH['desk2'][0], _HO(A, B, t0=C['walletOpen'] - (float(os.environ.get('R21_HOT0', '0.9')) if SH['platform'][0] <= 0.0 else 0.55) - SH['platform'][0], t1=C['walletOpen'] + 0.3 - SH['platform'][0]),
                       enter=(None if SH['platform'][0] <= 0.0 else CP.blur_out(dur=0.5) if 'pushBack' in C else CP.light_out(tuple(lamp), dur=0.55, start_dist=0.3, normal=(1, 0, 0))),
                       exit=CP.through_in(tuple(cardc), tuple(cardn), dur=0.5), subject=tuple(pw + Vector((0, 0, 1.2))), name='platform (wallet)'))
    # 3 home, 8.11-9.91: out of the blue card on the desk, top down; it lies there; soft focus out
    cn = Vector((0, 0, 1))
    A = F(c + Vector((0.0, -0.1, 0.32)), c + Vector((0.0, 0.01, 0.0)), 45, 2.4, c)
    segs.append(CP.seg('home', SH['desk2'][0], SH['queue'][0], CP.hold(A, 0.003), enter=CP.through_out(tuple(c), tuple(cn), dur=0.6), exit=CP.blur_in(dur=0.45), name='home (the right card)'))
    # 4 platform, 9.91-12.47: the queue at the machine; hand-over to the door as she gives up and steps in
    q = R(*P_QUEUE)
    A = F(R(0.9, -2.7, 1.6), R(MACH.x - 0.1, MACH.y + 1.2, 1.2), 30, 4.0, R(P_QUEUE.x, P_QUEUE.y, 1.2))
    B = F(R(2.4, -4.4, 1.55), R(0.0, -1.0, 1.15), 32, 4.0, R(0, -1.6, 1.1))
    segs.append(CP.seg('platform', SH['queue'][0], SH['app'][0], CP.handover(A, B, t0=C['queueStep'] + 0.2 - SH['queue'][0], t1=C['hopIn'] - 0.05 - SH['queue'][0]),
                       enter=CP.blur_out(dur=0.5), exit=CP.blur_in(dur=0.4), subject=tuple(q + Vector((0, 0, 1.2))), name='platform (queue, boards)'))
    # 5 carriage, 12.47-15.49: over her shoulder onto the phone ("Køb billet"); rack focus to the conductor
    yp = I(2.7, 0.02, CF)
    if 'car' in have:
        at(C['appTap']); phc = world_of(S['you']['screen'])
    else:
        phc = yp + Vector((-0.42, 0.06, 1.14))
    # her view (POV, her own body hidden; arm + hand stay): the phone with a slight natural tilt, sharp (Mads 10 Dec:
    # a phone screen is always readable; slight tilt fine, never down or away), then one pan up from the phone to the conductor
    # The phone stays sharp the whole time; the conductor walks up behind it, soft but plain (red cap, uniform), and stops
    # beside it: the purchase isn't done when he arrives. One slow push towards the screen.
    dA, dB = (0.36, float(os.environ.get('R21_DB', '0.34'))) if HUM else (0.66, 0.56)     # a real person: the lens at her eyes, ~36 cm from a real phone
    lz = float(os.environ.get('R21_LZ', '20')) if HUM else 35                              # real scale: a wider lens holds her phone and his face + scanner
    A = pov_frame(C['appTap'] - 0.3, have, 'car', phc, d=dA, fstop=4.0, lens=lz); A = A.moved(tgt=A.tgt + np.array((0.0, 0.05 if HUM else 0.07, 0.0)))   # phone a touch left of centre:
    B = pov_frame(C['appTap'] - 0.3, have, 'car', phc, d=dB, fstop=4.0, lens=lz); B = B.moved(tgt=B.tgt + np.array((0.0, float(os.environ.get('R21_KY', '-0.03')) if HUM else 0.07, float(os.environ.get('R21_KUP', '0.16')) if HUM else 0.0)))   # real scale: the push ends tilted up, the phone low, him and the scanner above it   # room for him on the right
    segs.append(CP.seg('carriage', SH['app'][0], SH['fine'][0], CP.push(A, B, t0=0.3),
                       enter=CP.blur_out(dur=0.45), subject=tuple(phc), name='carriage (app, conductor)'))
    # 6 desk, 22 July 2025, 15.49-18.29: the slip slams down (plain cut on the hit); slow push; into the paper
    s0 = Dk(*SLIP0)
    A = F(Dk(0.02, -0.62, 1.78), s0 + Vector((0, 0.1, 0)), 40, 3.2, s0)
    B = F(Dk(0.02, -0.5, 1.5), s0 + Vector((0, 0.09, 0)), 40, 3.2, s0)
    segs.append(CP.seg('desk (22 jul 2025)', SH['fine'][0], SH['complaint'][0], CP.push(A, B, t0=C['slam'] + 0.3 - SH['fine'][0]), exit=CP.through_in(tuple(s0 + Vector((0, 0.05, 0))), (0, 0, 1), dur=0.5), name='desk (fine)'))
    # 7 desk, Aug-Oct 2025, 18.29-23.98: out of her complaint; the answers land; hand-over to the reminders
    c0 = Dk(*COMP[0])
    A = F(Dk(0.05, -0.85, 1.95), Dk(0.05, 0.02, 0), 38, 3.2, Dk(0.05, 0, 0))
    B = F(Dk(1.32, -0.68, 1.62), Dk(1.32, -0.02, 0), 38, 3.2, Dk(1.32, -0.03, 0))
    segs.append(CP.seg('desk (aug-okt 2025)', SH['complaint'][0], SH['verdict'][0], CP.handover(A, B, t0=C['rem1'] - 0.75 - SH['complaint'][0], t1=C['rem1'] - 0.12 - SH['complaint'][0]),
                       enter=CP.through_out(tuple(c0 + Vector((0, 0.04, 0))), (0, 0, 1), dur=0.6), name='desk (complaint, reminders)'))
    # 8 desk, Feb 2026, 23.98-28.52: the three papers slide together; slow push; FASTHOLDT; soft focus out
    v0 = Dk(-0.02, 0.02, 0)     # the stack sits between the caption (top 25 %) and the chips (from 70 %)
    A = F(Dk(-0.01, -0.75, 2.95), v0 + Vector((0, 0.02, 0)), 38, 4.0, v0)
    B = F(Dk(-0.02, -0.68, 2.65), v0 + Vector((0, 0.04, 0)), 38, 4.0, v0)
    segs.append(CP.seg('desk (feb 2026)', SH['verdict'][0], SH['rule'][0], CP.push(A, B, t0=0.6, t1=-0.5), enter=CP.blur_out(dur=0.5), exit=CP.blur_in(dur=0.38), name='desk (verdict)'))
    # 9 platform, 28.52-37.80: behind her at the door, phone up, red line; the ticket comes, green; she steps in;
    #   one pull back as the doors shut and the train leaves (the end card sits over it)
    pr = R(*P_RULE)
    if 'rail' in have:
        at(C['buyOk'] - 1.0); phr = world_of(S['you']['screen'])
    else:
        phr = pr + Vector((0.06, 0.42, 1.14))
    # 9a her view on the phone (slight natural tilt, sharp): the app, then "Billet modtaget"; into the screen on "Så toget"
    A = pov_frame(C['buyOk'] - 1.0, have, 'rail', phr, **({'d': 0.36} if HUM else {}))
    segs.append(CP.seg('phone (now)', SH['rule'][0], POV_END[0], CP.hold(A, 0.002), enter=CP.blur_out(dur=0.5),
                       exit=CP.through_in(tuple(A.tgt), tuple((A.loc - A.tgt) / max(1e-6, float(((A.loc - A.tgt) ** 2).sum()) ** 0.5)), dur=0.45), subject=tuple(phr), name='phone (rule, ticket)'))
    # 9b the platform: she steps in over the green line, the doors shut; one pull back as the train leaves (end card)
    A = F(R(2.4, -4.2, 1.65), R(-0.2, -1.3, 1.2), 30, 4.0, R(0.0, -1.6, 1.2))
    B = F(R(3.8, -4.7, 2.0), R(-0.8, -0.9, 1.25), 28, 4.5, R(0, -1.2, 1.2))
    segs.append(CP.seg('platform (now)', POV_END[0], _T['duration'], CP.pull(A, B, t0=C['depart'] - 0.6 - POV_END[0], t1=C['depart'] + 1.2 - POV_END[0]),
                       enter=CP.light_out(tuple(R(0, metro.PLAT_Y - 0.12, 0.01)), dur=0.5, start_dist=0.35, normal=(0, -0.55, 0.83)),
                       subject=tuple(R(0, -1.6, 1.2)), name='platform (steps in, train leaves)'))   # out of the green line's light
    CAMS.extend(segs)
    return CAMS

# ---------- the frame handler ----------
def knit_nodes(P):
    """her sweater: the knit's normal map as a normal map, next to the library's bump; returns the blend factor sockets"""
    out = []
    for o in P['mesh']:
        if o.type != 'MESH' or 'sweater' not in o.name: continue
        for m in o.data.materials:
            nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); l = bs.inputs['Normal'].links
            if not l or l[0].from_node.type != 'BUMP' or not l[0].from_node.inputs['Height'].links: continue
            old = l[0].from_socket; src = l[0].from_node.inputs['Height'].links[0].from_node
            tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = src.image.copy(); tx.image.colorspace_settings.name = 'Non-Color'
            for k in src.inputs['Vector'].links: nt.links.new(k.from_socket, tx.inputs['Vector'])
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = KNITN; nt.links.new(tx.outputs['Color'], nm.inputs['Color'])
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'VECTOR'; mx.inputs[0].default_value = 0.0
            nt.links.new(old, mx.inputs[4]); nt.links.new(nm.outputs['Normal'], mx.inputs[5]); nt.links.new(mx.outputs[1], bs.inputs['Normal'])
            out.append(mx.inputs[0])
    return out
def pose_scene(t):
    sid = kit.shot_at(TL['shot_list'], t)[0]
    park()
    for k_ in S.get('knit', []): k_.default_value = eio(rm(t, *KNIT_T)) if sid in ('platform', 'wallet') else 1.0 if sid in ('app', 'kontrol') or (sid in ('rule', 'first') and t < POV_END[0]) else 0.0
    if S.get('you') and S['you'].get('human'):   # HUMANS.md hands rule 9 (kit 6a5a9b4): calm hands, a tense free hand when she
        # gives up on the queue and hurries for the door (the stake beat), relaxed again once she is on the train; eased, never in one frame
        S['you']['tense'] = 0.6 * eio(rm(t, C['queueStep'] - 0.3, C['queueStep'] + 0.3)) * (1 - eio(rm(t, C['hopIn'] + 0.6, C['hopIn'] + 1.2)))
    if sid in ('hook', 'desk2'): env('day'); pose_home(t, sid)
    elif sid in ('app', 'kontrol'): env('inside'); pose_carriage(t, sid)
    elif sid in ('fine', 'complaint', 'reminders', 'verdict'): env('dark'); pose_desk(t, sid)
    else: env('rail'); pose_rail(t, sid)
    return sid
def pose(scene, *args):
    if MAKING[0]: return          # make_cams poses the scene itself (frame_set re-enters this handler)
    t = scene.frame_current_final / FPS
    if not CAMS: make_cams(); scene.frame_set(int(round(t * FPS))); return
    sid = pose_scene(t)
    povon = sid in ('app', 'kontrol') or (sid in ('rule', 'first') and t < POV_END[0])
    pov_hide(povon)
    # a shot starts on its ROUNDED frame, so its first frame can lie a hair before the camera segment's start and get the previous
    # shot's camera: frame 799 (rule, 26.639 s = frame 799.2) was an empty blur of the desk (24 Dec). The camera never looks back past its shot.
    loc, tgt, lens, fs, foc, shk = CP.at(CAMS, max(t, SH[sid][0]))
    jolt = slam(t, [C['slam']], 0.02) if sid == 'fine' else slam(t, [C['stamp']], 0.012) if sid == 'verdict' else None
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)
    if povon and S['you'].get('human'):   # 17 Dec: the push INTO the phone screen (end of 'first') went closer than the POV clip
        # start (0.13, set to hide her head) and cut the phone away for its last frames; keep the near clip in front of the screen
        dsc = (S['cam'].location - world_of(S['you']['screen'])).length
        if S['cam'].type == 'CAMERA': S['cam'].data.clip_start = max(0.004, min(0.13, 0.5 * dsc))

if kit.argv and kit.argv[0] == 'camcheck':
    build(list(RENDERS), False); make_cams()
    print(CP.check(CAMS))
    LOG['camcheck'] = CP.check(CAMS)
    json.dump(LOG, open(os.path.join(HERE, 'log_camcheck.json'), 'w'), indent=1, default=str)
elif kit.argv and kit.argv[0] == 'probe':      # debug: where the phone screen faces at time t
    build(['app', 'rule'], False); lkit.preload(); sc = bpy.context.scene
    for t in (13.0, 30.0):
        sc.frame_set(int(round(t * FPS))); pose(sc)
        P = S['you']; scr = P['screen']; head = P.get('head')
        n = normal_of(scr); print('t', t, 'screen', tuple(round(x, 2) for x in world_of(scr)), 'normal', tuple(round(x, 2) for x in n),
              'hidden', scr.hide_render, 'scale', tuple(round(x, 3) for x in scr.scale), 'root', tuple(round(x, 2) for x in P['root'].location),
              'face', round(math.degrees(P['root'].rotation_euler.z)), 'cam', tuple(round(x, 2) for x in S['cam'].location))
        for k, c in (lkit.LAYERS.get(scr.name) or {}).items(): print('   layer', k, c.name, tuple(round(x, 3) for x in c.scale), c.hide_render, c.material_slots[0].material.name)
elif kit.argv and kit.argv[0] == 'handcheck':   # the kit's grip check (human.hand_check): skin through what a hand holds, every 2nd frame
    ids = kit.argv[1:] or [s_ for s_, a, b in TL['shot_list']]
    build(ids, False); lkit.preload(); sc = bpy.context.scene; tot = 0; bad = []; over = [0]
    for sid, a, b in TL['shot_list']:
        if sid not in ids: continue
        for f in range(int(round(a * FPS)), int(round(b * FPS)), 2):
            sc.frame_set(f); pose(sc)
            for P_ in FIGS:
                if not P_.get('human'): continue
                if P_.get('held'):
                    r = human.hand_check(P_)
                    if r['hits']: tot += r['hits']; bad.append((sid, f, P_['arm'].name, r['per']))
                lr = limits.check(P_)      # joints past their human range (kit limits.py): must be 0 too
                if lr['over']: over[0] += lr['over']; bad.append((sid, f, P_['arm'].name, 'joints', lr['joints']))
        print('HANDCHECK', sid, sum(1 for x in bad if x[0] == sid), 'frames')
        if os.environ.get('R21_HCV'): print('  first:', [x for x in bad if x[0] == sid][:2])
    print('HANDCHECK total hits', tot); print('LIMITS total over', over[0]); json.dump(bad, open(os.path.join(HERE, 'handcheck.json'), 'w'), indent=0, default=str)
elif kit.argv and kit.argv[0] == 'headcam':   # debug: a figure's head (cap, hair) from 4 sides at time t (headcam <t> <who>)
    t = float(kit.argv[1]); who = kit.argv[2] if len(kit.argv) > 2 else 'insp'
    build(['app', 'kontrol'], False); lkit.preload(); sc = bpy.context.scene
    sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update()
    P = S[who]; hb = P['arm'].pose.bones['head']; c = P['arm'].matrix_world @ hb.tail
    cam = bpy.data.objects.new('hdcam', bpy.data.cameras.new('hdcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50; cam.data.clip_start = 0.01; sc.render.resolution_percentage = 30; sc.cycles.samples = 8
    for i, d in enumerate((Vector((0, -1, 0.2)), Vector((1, 0, 0.2)), Vector((0, 1, 0.2)), Vector((-1, 0, 0.5)))):
        cam.location = c + d.normalized() * 0.55; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.use_dof = False
        sc.render.filepath = os.path.join(HERE, 'frames', 'head_%s_%d.jpg' % (who, i)); bpy.ops.render.render(write_still=True)
elif kit.argv and kit.argv[0] == 'capdbg':   # debug: where the conductor's cap crosses her skin (head-bone frame, m)
    t = float(kit.argv[1]); build(['app', 'kontrol'], False); sc = bpy.context.scene
    sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    from mathutils.bvhtree import BVHTree
    P = S['insp']; arm = P['arm']; hb = arm.pose.bones['head']; Hm = (arm.matrix_world @ hb.matrix).inverted()
    def tree(o):
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world
        vs = [M @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]; ev.to_mesh_clear(); return BVHTree.FromPolygons(vs, ps), vs, ps
    body = [o for o in P['mesh'] if o.name.endswith('.body')][0]; tb, vb, pb = tree(body)
    for o in bpy.data.objects:
        if o.name.startswith(arm.name + '_cap_') and o.type == 'MESH':
            tc, _, _ = tree(o); prs = tb.overlap(tc); pts = [Hm @ vb[pb[i][0]] for i, _ in prs]
            if pts: print('CAPDBG', o.name, len(prs), 'y', round(min(p.y for p in pts), 3), round(max(p.y for p in pts), 3), 'z', round(min(p.z for p in pts), 3), round(max(p.z for p in pts), 3), 'x', round(min(p.x for p in pts), 3), round(max(p.x for p in pts), 3))
    print('CAPDBG top', P.get('cap_top'), 'mats', [m.name for m in body.data.materials][:8])
elif kit.argv and kit.argv[0] == 'posetime':   # timing: pose N frames of a shot like seqmb does (posetime <sid> <n>)
    import time as _tm
    sid = kit.argv[1]; n = int(kit.argv[2]); build([sid], False); lkit.preload(); sc = bpy.context.scene
    a, b = [(x[1], x[2]) for x in TL['shot_list'] if x[0] == sid][0]; f0 = int(round(a * FPS))
    t0 = _tm.time()
    for k in range(n):
        for sub in (0.0, 0.17, 0.35):
            sc.frame_set(f0 + k, subframe=sub); pose(sc); bpy.context.view_layer.update()
    print('POSETIME', sid, 'steady', STEADY, 'fingers', human.ALIVE, 's/sub', round((_tm.time() - t0) / (3 * n), 2))
elif kit.argv and kit.argv[0] == 'handcam':   # debug: her phone/card hand from 4 sides at time t (handcam <t> <obj>)
    t = float(kit.argv[1]); key = kit.argv[2] if len(kit.argv) > 2 else 'ph'
    build(['app', 'kontrol'] if key == 'ph' else ['wallet'], False); lkit.preload(); sc = bpy.context.scene
    sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update()
    P = S['you']; o = P[key]; c = o.matrix_world.translation.copy(); M3 = o.matrix_world.to_3x3().normalized()
    cam = bpy.data.objects.new('hcam', bpy.data.cameras.new('hcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50; cam.data.clip_start = 0.005; sc.render.resolution_percentage = 30; sc.cycles.samples = 8
    nn = normal_of(P['screen']) if key == 'ph' else M3.col[2]; c = world_of(P['screen']) if key == 'ph' else c
    for ob in sc.objects:
        if ob.type == 'MESH' and not ob.hide_render and (ob.matrix_world.translation - c).length < 0.15: print('NEAR', ob.name, tuple(round(x, 3) for x in ob.matrix_world.translation), tuple(round(x, 4) for x in ob.scale), ob.parent.name if ob.parent else None)
    if os.environ.get('HC_LIST'): raise SystemExit
    for i, d in enumerate((nn, nn + M3.col[0] * 0.8, nn - M3.col[0] * 0.8, nn + M3.col[1] * 0.8)):
        cam.location = c + d.normalized() * 0.22
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.use_dof = False
        sc.render.filepath = os.path.join(HERE, 'frames', 'hand_%s_%d.jpg' % (key, i)); bpy.ops.render.render(write_still=True)
else:
    run_long(build, pose, RENDERS, HERE)
