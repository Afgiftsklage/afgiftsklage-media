# reels/19-plus-en/blender/shots.py: Reel 19 "Plus én" (Metro, 750 kr., decision 25-0323) as Blender plates in the
# pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl figures). Mads, 7 Dec 2026: keep cut 1's story
# and voice, "just enhance it with the new updated quality".
# The clock is cut 1's voice timeline (../remotion/src/timeline.json: shots, cues, word times). The phone screens,
# slip, letter, Metro's log and the stamp are cut 1's own drawings, baked to tex/*.png by ../remotion/bake.mjs;
# tex/screens.json says which screen image each frame shows. Remotion draws the captions, chips, rewind, grade and
# end card on top of the plate (composition Reel19Plate).
# Built on the long-video kit (pipeline3d/longform/lkit.py): Mads's hand (hand.py v2.1), the walk-in metro set,
# the dark desk, the token figures, and its checks (clip = BVH people/hands vs solids, motion, seq/seqmb renders).
# Camera rule (Mads 7 Dec 2026 14:29): one subject per shot, at most one eased move that reveals or follows,
# otherwise a barely visible drift; one whip in the whole Reel (the rewind); no swings round a figure.
#   python shots.py -- list
#   python shots.py -- still 50 32 hook@0.6 today@11.0            (cloud: ~/bpyenv/bin/python shots.py -- ...)
#   blender -b --python shots.py -- seq 100 256 all               (PC final; add look=1, it is on by default)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, lf, metro, hand
from mathutils import Quaternion
HERE = _D
for k_, v_ in dict(look=1, city=0.0).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: cut 1's timeline ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=19)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
SCR = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'tex', 'screens.json')))['frames'].items()}
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
def L0(n): return _T['lines'][n - 1]['start']
def L1(n): return _T['lines'][n - 1]['end']

# ---------- places ----------
# station (lf.build_station at MO): platform floor z = 0, edge along x at y = 0, platform towards +y, train on y < 0,
# the middle door of the train at the train's x (lf.DOORS has 0.0). People on the platform face the track (-y).
FACE_TRACK = math.radians(-90)
STAND_YOU = MO + Vector((0.75, 1.5, 0)); STAND_HER = MO + Vector((-0.25, 1.6, 0))
WALK_IN_YOU = MO + Vector((2.3, 1.85, 0)); WALK_IN_HER = MO + Vector((1.45, 2.6, 0))
# carriage (metro.build_carriage at MI): floor top z = 0.45 (local), car along x, seats on the +y wall, near wall cut low
CF = 0.45
CAR_YOU = Vector((-1.75, 0.2, CF)); CAR_HER = Vector((-1.85, -0.66, CF))   # clear of the poles at x -2.4 / 0, y 0
# desk at DO: everything lies flat on z = 0
D_SLIP = Vector((-0.12, 0.02, 0.006)); D_PHONE = Vector((0.36, -0.08, 0.016))

FIGS = []
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P

def alpha_mat(key, strength=1.0):
    """an image with transparency (badge, stamp, marker ring): emission from the image, alpha from its alpha"""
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
    IMG[name] = m
    return m
def decal(name, w, h, key, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength))
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o
def glow_plane(name, w, h, col, strength, parent=None):
    """a flat emissive card (marker strokes, the purple frame); its strength is set per frame through o.color.a"""
    m = mat('gp_' + name, col, 0.5, emit=col, es=strength)
    o = box(name, (w, h, 0.0015), (0, 0, -100), m, parent)
    return o
TINY = (1e-4, 1e-4, 1e-4)
def vis(o, on, s=1.0):
    o.scale = (s, s, s) if on and s > 1e-4 else TINY

# screen point (app pixels, 460 x 1000) -> phone-local point on the lkit phone's screen plane (0.18 x 0.38 at x = -0.0145)
def scr(px, py, dx=-0.0165):
    return Vector((dx, -(px / 460.0 - 0.5) * 0.18, (0.5 - py / 1000.0) * 0.38))
BADGE_PX = (292, 528); BADGE_W = 0.0345     # the app's badge (r 40 px) drawn in a 256 px texture with r 116

def screen_key(t):
    f = int(round(t * FPS))
    if f in SCR: return SCR[f]
    ks = [k for k in SCR if abs(k - f) <= 2]
    return SCR[min(ks, key=lambda k: abs(k - f))] if ks else 'phone.000'

# ---------- build ----------
def sets_for(rid):
    sid = RENDERS[rid][0]
    if sid in ('hook', 'missing', 'complaint', 'board', 'verdict'): return {'desk'}
    if sid in ('kontrol', 'scan', 'fine'): return {'car'}
    return {'station'}

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur, night=True)
    lf.extra_materials(); metro.metro_materials()
    M['her'] = mat('her', srgb('#4fb3c4'), 0.35)
    M['bagm'] = mat('bagm', srgb('#8a4a2e'), 0.5)
    S['props'] = []
    # the two of them and the inspector: one set of figures, moved to whichever set the shot is in
    S['you'] = fig('you', M['you'], scarf=True, phone=True)
    S['her'] = fig('her', M['her'])
    bag = box('her_bag', (0.12, 0.3, 0.26), (0.0, -0.36, 0.62), M['bagm'], S['her']['body'], bevel=0.03)
    cyl('her_strap', 0.012, 0.6, (0.0, -0.3, 0.98), M['dark'], S['her']['body'], rot=(math.radians(14), 0, 0), verts=8)
    S['insp'] = fig('insp', M['uni']); dress_inspector(S['insp'])
    # the inspector's handheld scanner (a dark block with a red window) in front of the body
    sc_ = empty('insp_scan', (0.5, -0.12, 0.98), S['insp']['body']); S['scan'] = sc_
    box('scan_b', (0.07, 0.14, 0.24), (0, 0, 0), M['dark'], sc_, bevel=0.015)
    box('scan_w', (0.072, 0.1, 0.06), (0.002, 0, 0.06), mat('scanred', (0.4, 0.02, 0.02), 0.3, emit=(1, 0.15, 0.1), es=6), sc_)
    S['scanlight'] = light('scan_l', 'POINT', (0.08, 0, 0.06), 0, (1, 0.2, 0.15), sc_, shadow=False, shadow_soft_size=0.05)
    # the red "+1" as its own piece on his phone (pops on, flies off), and a glow behind it
    ph = S['you']['ph']
    S['badge'] = decal('badge3d', BADGE_W, BADGE_W, 'badge', ph, scr(*BADGE_PX, dx=-0.019), (math.radians(90), 0, math.radians(-90)),0.9)   # 2.0 bloomed into a red disc (Mads 9 Dec)
    S['badge'].scale = TINY; S['badge_home'] = Vector(S['badge'].location)
    S['bglow'] = light('badge_glow', 'POINT', scr(*BADGE_PX, dx=-0.06), 0, (1.0, 0.25, 0.18), ph, shadow=False, shadow_soft_size=0.02)
    # the "+1" that rides above her head at the end (a card that faces the camera)
    S['plus'] = decal('plus_above', 0.34, 0.34, 'badge', None, (0, 0, -100), (0, 0, 0), 2.2)
    if 'station' in need:
        lf.build_station(o=MO)
        decal('st_sign', 2.8, 0.44, 'sign.station', lf.ST['root'], (0.3, -4.43, 2.75), (math.radians(90), 0, math.radians(180)), 0.9)
        S['wait'] = [fig('w%d' % i, M[mm]) for i, mm in enumerate(('gLav', 'gCoral', 'gBlue'))]
    if 'car' in need:
        S['car'] = metro.build_carriage(MI)
        shk = S['car']['shake']
        M['ceil'] = mat('car_ceil', srgb('#d9dcd6'), 0.6)
        box('ca_ceil', (10.0, 2.5, 0.12), (0, 0, 2.84), M['ceil'], shk, bevel=0.03)
        M['calamp'] = mat('ca_lampm', (1, 1, 1), 0.3, emit=(1.0, 0.9, 0.76), es=3.0)
        for yy in (-0.55, 0.55): box('ca_lamp', (9.0, 0.12, 0.02), (0, yy, 2.775), M['calamp'], shk)
        kl = bpy.data.objects.get('ca_key')
        if kl: kl.location.z = MI.z + 2.6; kl.data.energy *= 0.7     # under the new ceiling
        M['tun'] = mat('tunnel', srgb('#15181b'), 0.85)
        for yy in (-3.4, 3.4): box('ca_tunwall', (80, 0.3, 5.0), (0, yy, 1.6), M['tun'], S['car']['root'])
        box('ca_tunroof', (80, 7.1, 0.3), (0, 0, 4.25), M['tun'], S['car']['root'])
        # close the cut-open near side (Mads 9 Dec: "half of the metro is missing" in the fine shot, which looks
        # at her against the -y side): full wall, window band, rail, and tunnel lights rushing past on that side too
        nw = bpy.data.objects.get('ca_wallN')
        if nw: nw.hide_render = True; nw.hide_viewport = True
        # Mads 9 Dec: "in irl, the metro is white, inside": white walls and ends, a lighter grey floor
        M['carwhite'] = mat('car_white', srgb('#eceeec'), 0.45)
        for nm in ('ca_wallF', 'ca_endA', 'ca_endB'):
            ob = bpy.data.objects.get(nm)
            if ob: ob.data.materials.clear(); ob.data.materials.append(M['carwhite'])
        for ex in (5.0, -5.0): box('ca_endtop', (0.1, 2.5, 0.62), (ex, 0, 2.55), M['carwhite'], shk, bevel=0.03)   # the end walls up to the ceiling
        fl = bpy.data.objects.get('ca_floor')
        if fl: fl.data.materials.clear(); fl.data.materials.append(mat('car_floor', srgb('#5d6266'), 0.55))
        box('ca_wallN2', (10.0, 0.1, 2.5), (0, -1.27, 1.6), M['carwhite'], shk, bevel=0.03)   # 5 cm out: her bag clears it
        box('ca_wallFtop', (10.0, 0.1, 0.66), (0, 1.22, 2.55), M['carwhite'], shk, bevel=0.03)   # the far wall up to the ceiling too
        box('ca_winN2', (9.2, 0.03, 0.85), (0, -1.21, 1.75), M['twin'], shk)
        for mx in (-3.75, -2.25, -0.75, 0.75, 2.25, 3.75): box('ca_mulN2', (0.07, 0.04, 0.87), (mx, -1.2, 1.75), M['carwhite'], shk)
        box('ca_railN2', (9.0, 0.04, 0.04), (0, -0.4, 2.65), M['tpole'], shk)
        S['car']['tdash'] += [box('ca_tlN%d' % i, (0.8, 0.1, 0.06), (0, -2.6, 1.6), M['ltube'], S['car']['root']) for i in range(8)]
        for (sx, sy), mm in zip(((1.2, 0.85), (3.6, 0.85), (-3.6, 0.85)), ('gLav', 'gCream', 'gBlue')):
            e = build_pawn('ex_car', M[mm], h=0.72); e['root'].parent = S['car']['shake']; slim(e); pose_pawn(e, (sx, sy - 0.13, 0.88), math.radians(-90))
        S['ring'] = decal('fine_ring', 1.25, 1.25, 'ring', S['car']['shake'], (0, 0, -100), (0, 0, 0), 3.0)
    if 'desk' in need:
        S['dk'] = set_desk()
        S['slip'] = slip('d_slip', 'slip', w=0.6, h=0.84)
        # the desk phone: the same phone as his, lying on its back, screen up
        dp = empty('d_phone', (0, 0, -100)); S['dphone'] = dp
        box('d_ph_body', hand.PHONE, (0, 0, 0), M['phone'], dp, bevel=0.012)
        S['dscreen'] = img_plane('d_ph_scr', 0.18, 0.38, 'phone.000', dp, (-0.0145, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=1.4)
        S['dglow'] = light('d_glow', 'POINT', scr(*BADGE_PX, dx=-0.08), 0, (1.0, 0.25, 0.18), dp, shadow=False, shadow_soft_size=0.03)
        S['dring'] = decal('d_ring', 0.12, 0.12, 'ring', dp, scr(*BADGE_PX, dx=-0.02), (math.radians(90), 0, math.radians(-90)), 2.2)
        S['letter'] = slip('d_letter', 'letter', w=0.62, h=0.8)
        S['log'] = slip('d_log', 'log', w=0.9, h=0.56)
        S['marks'] = [glow_plane('d_mark%d' % i, 0.82, 0.075, srgb('#f6c419'), 0.6, S['log']) for i in range(2)]
        S['frame'] = glow_plane('d_frame', 0.84, 0.1, srgb('#8e5bd6'), 0.8, S['log'])
        S['stamp'] = decal('d_stamp', 0.62, 0.204, 'stamp', None, (0, 0, -100), (0, 0, 0), 1.6)
        base = token_mesh(); S['tok'] = []
        for i in range(5):
            o = dup(base, (0, 0, -100)); o.scale = (0.16, 0.16, 0.16); o.color = DIM; S['tok'].append(o)
        S['props'] += [S['slip'], S['letter'], S['log'], S['stamp'], dp]

# ---------- helpers for poses ----------
def stand(P, loc, face, t, seed=0):
    b = idle(t, seed) if callable(idle) else (0, 0)
    pose_pawn(P, loc, face, 0.012 * math.sin(t * 1.7 + seed))
def hopwalk(t, t0, dur, a, b, hops):
    """a hopping walk from a to b (as cut 1): returns loc, bob, squash, moving"""
    u = rm(t, t0, t0 + dur); e = eio(u)
    ph = (u * hops) % 1.0 if 0 < u < 1 else 0.0; h = 4 * ph * (1 - ph) if 0 < u < 1 else 0.0
    loc = Vector(a).lerp(Vector(b), e)
    return loc, h * 0.16, ((1 - h) * 0.07 if 0 < u < 1 else 0.0)
def place_world(P, loc, face, bob=0.0, squash=0.0, vis_=1.0):
    pose_pawn(P, loc, face, bob, 0.0, vis_, squash)
def phone_screen(t, glow=None):
    phone_state(S['you'], screen_key(t), glow, t)
def screen_pose(P):
    """world position of the phone screen centre, its normal (towards the figure) and its up vector"""
    mw = P['ph'].matrix_world; r = mw.to_3x3().normalized()
    return mw @ Vector((-0.02, 0, 0)), (r @ Vector((-1, 0, 0))).normalized(), (r @ Vector((0, 0, 1))).normalized()
def pov_cam(P, dist, lens, side=0.0, up=0.0, tgt_dz=0.0, fstop=2.0):
    """looking straight at his screen from where his eyes are (his own body hidden, the hand and arm stay)"""
    bpy.context.view_layer.update()
    c, n, u = screen_pose(P); s = n.cross(u).normalized()
    loc = c + n * dist + s * side + u * up; tgt = c + u * tgt_dz
    return tuple(loc), tuple(tgt), lens, fstop, tuple(c)
def drift(t, a, amp=0.012):
    """a barely visible hand-held drift so no frame freezes (camera rule: no extra moves)"""
    return Vector((amp * math.sin(t * 0.9 + a), amp * 0.7 * math.sin(t * 0.7 + 2 * a), amp * 0.5 * math.sin(t * 0.5 + a)))
def pulse_(t, t0, w=0.5): return math.sin(math.pi * rm(t, t0, t0 + w)) if t0 <= t <= t0 + w else 0.0

def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S.get('props', []): o.location = (0, 0, -100)
    vis(S['badge'], False); S['bglow'].data.energy = 0; S['plus'].location = (0, 0, -100)
    S['scanlight'].data.energy = 0
    for P in FIGS:
        if 'screen' in P: hide_self(P, False)
        for o in P['mesh']: o.hide_render = False
    pose_arm(S['you'])

# ---------- the shots ----------
def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]; a, b = SH[sid]; u = rm(t, a, b)
    park(); cam = None
    if sid in ('hook', 'missing', 'complaint', 'board', 'verdict'): cam = desk(t, sid, a, b, u)
    elif sid in ('kontrol', 'scan', 'fine'): cam = carriage(t, sid, a, b, u)
    else: cam = station(t, sid, a, b, u)
    loc, tgt, lens, fs, foc = cam[:5]; shk = cam[5] if len(cam) > 5 else 0.3; jolt = cam[6] if len(cam) > 6 else None
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)

# ...... the dark desk: the slip and his phone (hook, missing), the complaint, the board, the verdict
# desk zones for complaint -> board -> verdict (one continuous camera that pans along the desk, no cuts):
# the papers on the left, his phone in the middle, the slip with the token figures on the right
PAP = Vector((-0.85, 0, 0)); PHZ = Vector((0, 0, 0)); VER = Vector((0.85, 0.05, 0))
def cam_hook(t):
    a, b = SH['hook']; e = eio(rm(t, a, b))
    loc = DO + Vector(lerp3((0.03, -0.42, 2.05), (0.04, -0.36, 1.9), e)); tgt = DO + Vector((0.03, 0.16, 0))
    return tuple(loc), tuple(tgt), 40, 4.0, tuple(DO + Vector((0.05, 0, 0))), 0.2
def cam_missing(t):
    a, b = SH['missing']; c = DO + D_PHONE; e = eio(rm(t, C['rewind'] - 0.18, b))
    near = c + Vector((0.02, -0.16, 0.62)); far = c + Vector((0.0, -0.8, 3.2))
    loc = near.lerp(far, e * e) + drift(t, 1.0, 0.004)
    return tuple(loc), tuple(c + Vector((-0.01, 0.0, 0))), 50, 2.8, tuple(c), 0.15
def cam_complaint(t):
    a, b = SH['complaint']; e = eio(rm(t, a, b))
    loc = DO + PAP + Vector(lerp3((0.0, -0.75, 2.35), (0.03, -0.62, 2.05), e)); tgt = DO + PAP + Vector((0.0, -0.02, 0))
    return tuple(loc), tuple(tgt), 38, 5.0, tuple(DO + PAP), 0.15
def cam_board(t, bw):
    c = DO + PHZ + Vector((0, 0, 0.02))
    loc = c + Vector((0.05, -0.3, 1.25)) + drift(t, 2.0, 0.004)
    return tuple(loc), tuple(c.lerp(bw, 0.25)), 45, 3.2, tuple(bw), 0.15
def cam_verdict(t):
    loc = DO + VER + Vector((0.0, -1.45, 1.18)) + drift(t, 2.6, 0.004)
    return tuple(loc), tuple(DO + VER + Vector((0.02, -0.12, 0.05))), 33, 4.0, tuple(DO + VER + Vector((0, -0.3, 0))), 0.15
def desk(t, sid, a, b, u):
    env('dark'); dp = S['dphone']; sl = S['slip']
    show(S['dscreen'], screen_key(t) if sid in ('hook', 'missing', 'board') else 'phone.000')
    vis(S['dring'], False); S['dglow'].data.energy = 0
    for o in S['marks'] + [S['frame']]: o.location = (0, 0, -100)
    for o in S['tok']: o.location = (0, 0, -100)
    S['stamp'].location = (0, 0, -100)
    if sid in ('hook', 'missing'):
        # the slip lands (moving in frame one), his phone slides in beside it
        loc, rot, _ = drop(t, 0.10 - 0.32, DO + D_SLIP + Vector((0.12, -0.35, 1.0)), DO + D_SLIP, (0.6, -0.4, 1.0), (0, 0, 0.1))
        sl.location = loc; sl.rotation_euler = rot
        k = eo(rm(t, C['phoneIn'] - 0.05, C['phoneIn'] + 0.4))
        dp.location = DO + D_PHONE + Vector((0.9 * (1 - k), -0.15 * (1 - k), 0)); dp.rotation_euler = (0, math.radians(90), math.radians(84) + 0.5 * (1 - k))
        if sid == 'hook': return cam_hook(t) + (slam(t, [0.10], 0.03),)
        S['dglow'].data.energy = 3.0 * max(pulse_(t, C['ghost'] - 0.05), pulse_(t, C['ghost2'] - 0.05), rm(t, C['ghost2'] + 0.2, C['ghost2'] + 0.4))
        # same desk: no cut, the camera eases from the slip to the phone; the whip at the rewind is the planned transition
        h = eio5(rm(t, a - 0.1, a + 0.5))
        return blend_cam(cam_hook(SH['hook'][1]), cam_missing(t), h)
    # complaint, board, verdict: everything stays where it is on the desk; the camera hands over along it
    lk = eo(rm(t, C['letter'] - 0.25, C['letter'] + 0.1)); gk = eo(rm(t, C['log'] - 0.3, C['log'] + 0.05))
    S['letter'].location = DO + PAP + Vector((-0.12, 0.2 + (1 - lk) * 1.6, 0.004)); S['letter'].rotation_euler = (0, 0, 0.06)
    lg = S['log']; lg.location = DO + PAP + Vector((0.06 - (1 - gk) * 1.8, -0.22, 0.012)); lg.rotation_euler = (0, 0, -0.06)
    rowy = lambda py: (0.5 - py / 560.0) * 0.56
    for i, (cue_, py) in enumerate(((C['mark1'], 176), (C['mark2'], 304))):
        m = eo(rm(t, cue_, cue_ + 0.22))
        if m > 0:
            o = S['marks'][i]; o.location = (-0.41 + 0.41 * m, rowy(py), 0.0035); o.scale = (max(m, 1e-3), 1, 1)
    f = eo(rm(t, C['mark2'] + 0.35, C['mark2'] + 0.65))
    if f > 0: S['frame'].location = (0, rowy(432), 0.0035); S['frame'].scale = (f, f, 1)
    dp.location = DO + PHZ + Vector((0.0, 0.0, 0.016)); dp.rotation_euler = (0, math.radians(90), math.radians(86))
    k = eb(rm(t, C['circle'] - 0.05, C['circle'] + 0.3))
    if t >= C['circle'] - 0.05: vis(S['dring'], True, max(k, 1e-3) * (1.4 - 0.4 * k))
    if sid == 'board': S['dglow'].data.energy = 2.0 + 1.0 * math.sin(t * 4)
    sl.location = DO + VER + Vector((0.0, 0.1, 0.006)); sl.rotation_euler = (0, 0, -0.05)
    # verdict pieces: five little figures land (3 stay red, 2 go grey), then the stamp slams on the slip
    for i, o in enumerate(S['tok']):
        # they fall in from above the top of frame (PC v5: from 0.6 m they popped in mid-air, close to the lens)
        ta = C['vote'] + i * 0.12; kt = rm(t, ta - 0.42, ta)
        if kt <= 0: continue
        x = -0.36 + i * 0.18 + (0.05 if i > 2 else 0)
        o.location = DO + VER + Vector((x, -0.5, 1.7 * (1 - kt * kt))); o.rotation_euler = (0, 0, 0.3 * math.sin(i * 2.1))
        o.color = (0.95, 0.27, 0.2, 0.9) if i < 3 else (0.45, 0.5, 0.55, 0.12)
    st = rm(t, C['stamp'] - 0.1, C['stamp'])
    if st > 0:
        sc_ = lerp(1.6, 1.0, eo(st)); S['stamp'].location = DO + VER + Vector((0.0, 0.05, 0.012 + 0.2 * (1 - st))); S['stamp'].rotation_euler = (0, 0, math.radians(14)); S['stamp'].scale = (sc_, sc_, sc_)
    bpy.context.view_layer.update(); bw = dp.matrix_world @ scr(*BADGE_PX)
    a_b = SH['board'][0]; a_v = SH['verdict'][0]
    h1 = eio5(rm(t, a_b - 0.1, a_b + 0.9)); h2 = eio5(rm(t, a_v - 0.2, a_v + 0.8))
    if h2 > 0: return blend_cam(cam_board(t, bw), cam_verdict(t), h2) + (slam(t, [C['stamp']], 0.025),)
    return blend_cam(cam_complaint(t), cam_board(t, bw), h1)

# ...... the station: walk-in, yesterday (POV), today (over the shoulder, the train comes), reset (POV), tip (POV), send
def train_at(t, sid):
    if sid == 'platform': return None, 0.0
    if sid == 'today':
        k = rm(t, SH['today'][0] - 0.3, C['swipeT'] + 0.9)
        x = -46.0 * (1 - eo(k)) ** 1.6
        door = eio(rm(t, C['swipeT'] + 1.0, C['swipeT'] + 1.6))
        return x, door
    if sid == 'send':
        a, b = SH['send']; close = eio(rm(t, b - 0.95, b - 0.45))
        return 0.0, 1.0 - close
    return None, 0.0
def station(t, sid, a, b, u):
    env('metro')
    x, door = train_at(t, sid)
    lf.pose_train(x if x is not None else 400.0, door)
    for i, w in enumerate(S['wait']): stand(w, MO + Vector((-5.0 - 2.4 * i, 2.3 + 0.8 * (i % 2), 0)), FACE_TRACK + math.radians(20 * i - 15), t, i)
    you, her = S['you'], S['her']
    if sid == 'platform':
        # the two hop in from the right and stop at the edge, side by side (one subject: the two of them)
        ly, by, sy = hopwalk(t, a + 0.05, 1.35, WALK_IN_YOU, STAND_YOU, 5); lh, bh, sh_ = hopwalk(t, a - 0.05, 1.5, WALK_IN_HER, STAND_HER, 5)
        turn = eio(rm(t, a + 1.05, a + 1.55))
        place_world(you, ly, lerp(math.radians(180), FACE_TRACK, turn), by, sy); place_world(her, lh, lerp(math.radians(180), FACE_TRACK, turn), bh, sh_)
        pose_arm(you); phone_state(you, 'phone.000')
        loc = MO + Vector((0.55, 5.4, 1.7)) + drift(t, 0.3, 0.008)
        return tuple(loc), tuple(MO + Vector((0.4, 1.6, 1.05))), 26, 3.2, tuple(STAND_YOU + Vector((0, 0, 1.0))), 0.25
    if sid in ('yesterday', 'reset', 'tip'):
        place_world(you, STAND_YOU, FACE_TRACK); place_world(her, STAND_HER, FACE_TRACK + math.radians(10))
        hide_self(you, True)
        lift = 0.35; reach = 0.0
        pose_arm(you, reach=reach, lift=lift)
        phone_screen(t)
        badge3d(t, sid)
        e = eio(rm(t, a, b)) * 0.3
        return pov_cam(you, 0.62 - 0.05 * e, 50, side=0.0, up=0.03, fstop=1.8) + (0.08,)
    if sid == 'today':
        place_world(you, STAND_YOU, FACE_TRACK); place_world(her, STAND_HER, FACE_TRACK + math.radians(10))
        press = pulse_(t, C['swipeT'] - 0.08, 0.3)
        # the camera is placed from the phone at rest, so the thumb press doesn't jolt it
        pose_arm(you, lift=0.15); bpy.context.view_layer.update()
        R = you['root'].matrix_world
        c, n, up = screen_pose(you); sd = n.cross(up).normalized()
        pose_arm(you, lift=0.15, reach=-0.05 * press); phone_screen(t)
        # beside his head: the screen in the lower half, the train arriving beyond it (no move, a drift)
        loc = c + n * 0.5 + up * 0.4 + sd * 0.4 + drift(t, 0.7, 0.006)
        tgt = c + up * 0.2 - sd * 0.06
        return tuple(loc), tuple(tgt), 28, 2.8, tuple(c), 0.25
    # send: straight at the open door; they hop on, the +1 above her; the doors close behind them
    a, b = SH['send']; go = b - 3.35
    door_x = 0.0
    path_you = lf.metro_in((STAND_YOU.x - MO.x, STAND_YOU.y - MO.y), door_x + 0.3, inside=(door_x + 0.6, -1.45))
    path_her = lf.metro_in((STAND_HER.x - MO.x, STAND_HER.y - MO.y), door_x - 0.1, inside=(door_x - 0.42, -2.05))
    for P, path, t0 in ((you, path_you, go + 0.55), (her, path_her, go)):
        w = lf.walk(t, t0, [Vector(p) for p in path], speed=1.45, face0=FACE_TRACK)
        lf.pose_walker(P, w, offset=MO)
    pose_arm(you); phone_state(you, 'phone.000')
    pk = eb(rm(t, C['sendIn'], C['sendIn'] + 0.35))
    if pk > 0:
        bpy.context.view_layer.update(); hp = her['root'].matrix_world.translation
        S['plus'].location = hp + Vector((0, 0, 2.05)); s = max(pk, 1e-3); S['plus'].scale = (s, s, s)
        S['plus'].rotation_euler = (math.radians(90), 0, math.radians(0))   # faces -y... turned to the camera below
    loc = MO + Vector((0.15, 5.4, 1.7)) + drift(t, 1.3, 0.008)
    tgt = MO + Vector((0.0, -0.6, 1.25))
    if pk > 0:
        d = (Vector(loc) - S['plus'].location); S['plus'].rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return tuple(loc), tuple(tgt), 36, 3.0, tuple(MO + Vector((0, 0.2, 1.1))), 0.2

def badge3d(t, sid):
    """the red +1 as a 3D piece: pops on in yesterday and the tip (the screen image has it too, this adds depth and
    glow), and flies off at check-out in the reset shot (anticipation, arc, spin, grows, then gone)"""
    B = S['badge']; home = S['badge_home']
    if sid == 'yesterday' and C['badgeOn'] - 0.02 <= t < C['swipeY'] + 0.4:
        S['bglow'].data.energy = 0.45 * pulse_(t, C['badgeOn'], 0.5)
    if sid == 'tip' and C['badgeTip'] - 0.02 <= t < C['swipeTip'] + 0.3:
        S['bglow'].data.color = (0.25, 1.0, 0.5); S['bglow'].data.energy = 0.5 * pulse_(t, C['badgeTip'], 0.6)
    else: S['bglow'].data.color = (1.0, 0.25, 0.18)
    if sid == 'reset' and C['outSwipe'] <= t < C['badgeOff'] + 0.75:
        k0 = rm(t, C['badgeOff'] - 0.3, C['badgeOff'])          # anticipation: a small dip and squash
        k = rm(t, C['badgeOff'], C['badgeOff'] + 0.7)           # the flight
        loc = Vector(home); s = 1.0
        if k <= 0: loc.z -= 0.004 * math.sin(math.pi * k0); s = 1 - 0.12 * math.sin(math.pi * k0)
        else:
            e = eo(k); loc = home + Vector((-0.45 * e, -0.35 * e, 0.22 * math.sin(math.pi * min(1, k * 1.2)) + 0.15 * e)); s = 1 + 1.8 * e
        vis(B, k < 0.98, s); B.location = loc
        B.rotation_euler = (math.radians(90) + 3.5 * eo(k), 0.6 * eo(k), math.radians(-90))
        S['bglow'].data.energy = 0.7 * (1 - k) if t < C['badgeOff'] + 0.7 else 0

# ...... the carriage: the inspector comes, the scanner reads "1 voksen", the slip lands on her
def blend_cam(A, B, k):
    """camera A -> B by k (0..1): positions, aim point, lens, f-stop and focus all eased together (a pan/dolly hand-over)"""
    L = lambda x, y: tuple(Vector(x).lerp(Vector(y), k))
    out = (L(A[0], B[0]), L(A[1], B[1]), lerp(A[2], B[2], k), lerp(A[3], B[3], k), L(A[4], B[4]),
           lerp(A[5] if len(A) > 5 else 0.3, B[5] if len(B) > 5 else 0.3, k))
    return out + tuple(B[6:])

# ...... the carriage: ONE continuous camera (Mads 8 Dec 2026: same place = no cut, hand over with one eased move).
# kontrol: from behind the two, the inspector walks in. scan: the camera dollies in over his left shoulder to his
# phone and the scanner ("1 voksen"). fine: it pulls back and pans to her as the slip lands on her.
CAR_PHONE = Vector((-1.15, 0.17, 1.47)); CAR_SCAN = Vector((-1.0, -0.03, 1.5))
def cam_kontrol(t, sh_, ix):
    loc = sh_ @ (Vector((-4.2, -0.08, 2.05)) + drift(t, 0.4, 0.008))
    return tuple(loc), tuple(sh_ @ Vector((0.4, -0.5, 1.2))), 34, 3.2, tuple(sh_ @ Vector((ix, -0.58, 1.1))), 0.25
def cam_scan(t, sh_):
    """his view of his own phone (body hidden, like yesterday/reset/tip): the screen, the scanner beside it"""
    loc = sh_ @ (Vector((-1.93, 0.08, 1.36)) + drift(t, 2.2, 0.003))
    return tuple(loc), tuple(sh_ @ Vector((-1.12, 0.14, 1.55))), 26, 4.0, tuple(sh_ @ CAR_PHONE), 0.15
FINE_LOC = Vector(tuple(float(x) for x in os.environ.get('R19_FL', '-3.1,-0.75,2.45').split(','))); FINE_TGT = Vector(tuple(float(x) for x in os.environ.get('R19_FT', '-1.3,-0.2,1.3').split(',')))
def cam_fine(t, sh_):
    """Mads 10 Dec 2026: "move the camera out, instead of in, giving us an overview of who had the ticket and who got
    the fine, colors arent enough": the camera pulls back out of his eyes, high behind the two: his phone ("1 voksen")
    in his hand on the left, the inspector facing us, the slip landing on her on the right"""
    loc = sh_ @ (FINE_LOC + drift(t, 3.1, 0.004))
    return tuple(loc), tuple(sh_ @ FINE_TGT), float(os.environ.get('R19_FLENS', '20')), 6.0, tuple(sh_ @ (CAR_HER + Vector((0.0, 0.2, 1.0)))), 0.2
INSP_END = -0.55
FINE_WIN = (C['fine'] - 1.0, C['fine'] + 0.45)   # after "Appen viser kun én rejsende"; Mads 10 Dec: slower
def _bez(P0, P1, P2, P3, k):
    m = 1 - k; return P0 * (m * m * m) + P1 * (3 * m * m * k) + P2 * (3 * m * k * k) + P3 * (k * k * k)
def car_cam(t, sh_):
    """the one carriage camera; the hand-overs ignore the shot labels (there is no cut): kontrol -> scan as he lifts
    the phone, scan -> her just before the slip lands on the word "750" """
    a_s = SH['scan'][0]; h1 = eio5(rm(t, a_s - 0.2, a_s + 0.8)); h2 = eio5(rm(t, *FINE_WIN))
    if h2 > 0:   # out of his eyes: sideways out of his body in front of his head (his head stays behind the lens),
                 # then up and back over his left shoulder to the wide shot: his head enters from the edge, never pops
        si = sh_.inverted(); A = cam_scan(t, sh_); B = cam_fine(t, sh_)
        P0 = si @ Vector(A[0]); P3 = si @ Vector(B[0]); T0 = si @ Vector(A[1]); T3 = si @ Vector(B[1])
        loc = _bez(P0, Vector((-1.3, 0.95, 1.3)), Vector((-2.5, 1.05, 2.48)), P3, h2)   # under the grab rails (z 2.65)
        tgt = _bez(T0, CAR_PHONE, T3 + Vector((0.4, 0.0, 0.1)), T3, h2)
        out = blend_cam(A, B, h2)
        return (tuple(sh_ @ loc), tuple(sh_ @ tgt)) + out[2:]
    A = cam_kontrol(t, sh_, lerp(3.6, INSP_END, eio(rm(t, C['inspector'] - 0.1, C['inspector'] + 1.9)))); B = cam_scan(t, sh_)
    cam = blend_cam(A, B, h1)
    if 0 < h1 < 1:   # the push curves round the pole (x -2.4, y 0) on its left side
        cam = (tuple(Vector(cam[0]) + sh_.to_3x3() @ Vector((0, -0.45 * math.sin(math.pi * h1), 0))),) + cam[1:]
    return cam
def carriage(t, sid, a, b, u):
    env('metro'); Cc = S['car']; pose_metro_car(Cc, t, moving=True)
    sh_ = Cc['shake'].matrix_world
    you, her, insp = S['you'], S['her'], S['insp']
    place_world(you, sh_ @ CAR_YOU, math.radians(0)); place_world(her, sh_ @ CAR_HER, math.radians(0))
    k = eio(rm(t, C['inspector'] - 0.1, C['inspector'] + 1.9))
    ix = lerp(3.6, INSP_END, k); bob = 0.012 * abs(math.sin(t * 6.0)) if 0 < k < 1 else 0.0
    place_world(insp, sh_ @ Vector((ix, -0.58, CF)), math.radians(180), bob)
    # the scanner sits right by his phone (inspector faces -x: local +x = world -x, local +y = world -y)
    sk = eio5(rm(t, C['inspector'] + 1.6, C['inspector'] + 2.1)) * (1 - eio5(rm(t, C['fine'] - 0.55, C['fine'] - 0.25)))   # down again before the slip flies
    S['scan'].location = tuple(Vector((0.3, 0.2, 0.95)).lerp(Vector((0.45, -0.55, 1.05)), sk))
    S['scanlight'].data.energy = 2.0 * pulse_(t, C['scanBeep'] - 0.05, 0.4)
    vis(S['ring'], False)
    # he lifts the phone to the scanner with the scan line, lowers it as the slip comes
    a_s = SH['scan'][0]
    r = eio(rm(t, a_s - 0.1, a_s + 0.5)) * (1 - eio(rm(t, C['fine'] + 1.2, C['fine'] + 1.7)))   # the phone stays up in the overview: he had the ticket
    pose_arm(you, reach=0.9 * r, lift=0.1 * r)
    if r > 0.01: phone_screen(t, 'ok')
    else: phone_state(you, 'phone.000')
    cam = car_cam(t, sh_)
    bpy.context.view_layer.update(); si = sh_.inverted(); cl = si @ Vector(cam[0]); hd = si @ _head_of(you)
    if t < FINE_WIN[0]:
        if cl.x > -2.35: hide_self(you, True)   # the push ends in his eyes
    elif (cl - hd).length < 0.4 or (Vector((cl.x - hd.x, cl.y - hd.y)).length < 0.38 and cl.z < hd.z + 0.1):
        hide_self(you, True)   # still inside his head/body on the way out
    if os.environ.get('R19_DBG'):
        si = sh_.inverted(); print('DBG', t, 'head', tuple(round(x, 3) for x in si @ _head_of(you)), 'herhead', tuple(round(x, 3) for x in si @ _head_of(her)),
              'phone', tuple(round(x, 3) for x in si @ screen_pose(you)[0]), 'insp', tuple(round(x, 3) for x in si @ _head_of(S['insp'])) if 'insp' in S else '')
    # the slip flies from the inspector to her and hangs on her, facing us; a red ring under her
    kf = rm(t, C['fine'] - 0.4, C['fine'])
    sl = S['fslip']
    if kf > 0:
        p_air = sh_ @ Vector((INSP_END - 0.5, -0.8, 1.4)); p_on = sh_ @ (CAR_HER + Vector((-0.34, 0.02, 1.32)))   # stuck on HER back like a sign, facing the overview camera
        p_c = sh_ @ (CAR_HER + Vector((-0.55, -0.8, 1.45))); u2 = kf   # a curve round her right side to her back, never through her
        sl.location = p_air * ((1 - u2) ** 2) + p_c * (2 * u2 * (1 - u2)) + p_on * (u2 * u2)
        q_on = (Vector(cam_fine(t, sh_)[0]) - p_on).to_track_quat('Z', 'Y')
        sl.rotation_euler = Quaternion((0, 0, 1), 1.2).slerp(q_on, eo(kf)).to_euler()
        vis(sl, True, 0.36)
    rk = eb(rm(t, C['fine'], C['fine'] + 0.35))
    if rk > 0:
        S['ring'].location = (CAR_HER.x, CAR_HER.y, CF + 0.006); s = max(rk, 1e-3); S['ring'].scale = (s, s, s)
    return cam + ((slam(t, [C['fine']], 0.02),) if len(cam) == 6 else ())

# ...... phone screens (Mads 9 Dec 2026: "The phone screen became too bright, so you can't see the plus one nor much
# else on it"): in Cycles lkit's screen material (image as base colour AND emission at 1.4) blows out to white and
# blooms. Every phone.* image becomes a display: black glass, the image only as light, at SCRK; the light the screen
# throws on hand and face is turned down to match.
SCRK = float(os.environ.get('R19_SCRK', '0.42')); PLK = float(os.environ.get('R19_PLK', '0.35'))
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

_build0 = build
def build(ids, mblur):
    _build0(ids, mblur)
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith('phone') and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])
    # the lights at the screen (face light, badge glows) showed as white/green discs in the screen glass: lights only
    for nm in ('plight', 'bglow', 'dglow', 'scanlight'):
        for P in (S.get('you') or {}, S):
            L = P.get(nm) if isinstance(P, dict) else None
            if L is not None:
                try: L.visible_glossy = False
                except Exception: pass
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.parent is not None and ('_ph' in o.parent.name or o.parent.name.startswith(('d_phone', 'insp_scan'))):
            try: o.visible_glossy = False
            except Exception: pass
    if 'car' in LOG['sets']:
        S['fslip'] = slip('f_slip', 'slip', w=0.6, h=0.84); S['fslip'].location = (0, 0, -100); S['props'].append(S['fslip'])

# ...... v5 scene lift (Mads 9 Dec 2026: "a lot of quality has been left out" vs Reel 18 and the long video)
def _glass(name, tint=(0.92, 0.97, 0.98), rough=0.02):
    m = mat(name, tint, rough); b = m.node_tree.nodes.get('Principled BSDF')
    for k, v in (('Transmission Weight', 1.0), ('IOR', 1.45), ('Coat Weight', 0.4)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    m['afk_pro'] = 1; return m
def _recolor(key, hexcol, rough=None):
    m = M.get(key)
    if m is None: return
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*srgb(hexcol), 1)
    if rough is not None: b.inputs['Roughness'].default_value = rough
def lift_station():
    """a light Copenhagen-style underground station: pale concrete, a polished stone floor, full-height glass
    platform screen doors along the edge (gaps at the train's doors, leaves slide with the train doors)"""
    import look
    _recolor('stwall', '#c3c7c5', 0.6); _recolor('pillar', '#d3d5d2', 0.45); _recolor('stceil', '#8e9597', 0.8)
    _recolor('mface', '#9aa0a2', 0.6)
    try: look.ground(M['stfloor'], 'granite_tile', 1.3, (0.95, 0.97, 1.0), wet=0.28, puddle=0.0, fallback=(0.35, 0.37, 0.39), frough=0.22); M['stfloor']['afk_pro'] = 1
    except Exception as e: LOG.setdefault('lift_err', []).append('floor: %s' % e)
    root = lf.ST['root']; gl = _glass('psd_glass'); st = mat('psd_steel', srgb('#8f9699'), 0.3, 0.8); st['afk_pro'] = 1
    hd = mat('psd_head', srgb('#2b3034'), 0.4, 0.5); hd['afk_pro'] = 1
    ind = mat('psd_lamp', (1, 1, 1), 0.3, emit=(1.0, 0.82, 0.5), es=6.0)
    Y = 0.34; H = 2.15; L = 60.0; gaps = [(d - 0.8, d + 0.8) for d in lf.DOORS]
    edges = [-L / 2] + [g for ab in gaps for g in ab] + [L / 2]
    for i in range(0, len(edges), 2):
        a_, b_ = edges[i], edges[i + 1]; n = max(1, int(round((b_ - a_) / 1.8))); w = (b_ - a_) / n
        for j in range(n):
            c = a_ + w * (j + 0.5)
            box('psd_pane', (w - 0.07, 0.02, H - 0.06), (c, Y, H / 2), gl, root)
            box('psd_post', (0.07, 0.07, H), (a_ + w * j, Y, H / 2), st, root)
        box('psd_post', (0.07, 0.07, H), (b_, Y, H / 2), st, root)
    box('psd_header', (L, 0.16, 0.34), (0, Y, H + 0.17), hd, root, bevel=0.02)
    box('psd_band', (L, 0.01, 0.025), (0, Y + 0.085, H + 0.05), mat('psd_band', (1, 1, 1), 0.3, emit=(0.85, 0.93, 1.0), es=4.0), root)
    S['psd'] = []
    for d in lf.DOORS:
        box('psd_ind', (0.5, 0.012, 0.05), (d, Y + 0.09, H + 0.2), ind, root)
        for sg in (-1, 1):
            lv = box('psd_leaf', (0.8, 0.025, H - 0.05), (d + sg * 0.4, Y - 0.04, (H - 0.05) / 2), gl, root)
            box('psd_lframe', (0.04, 0.03, H - 0.05), (-sg * 0.38, 0, 0), st, lv)
            S['psd'].append((lv, d, sg))
    for nm in ('st_key',):
        o = bpy.data.objects.get(nm)
        if o: o.data.energy *= 1.35
def lift_carriage():
    """glass in the car windows, so the tunnel lights rush past outside"""
    gl = _glass('car_glass', (0.85, 0.9, 0.92), 0.04)
    for o in bpy.data.objects:
        if o.name.startswith(('ca_winF', 'ca_winN2')):
            o.data.materials.clear(); o.data.materials.append(gl)
def _wood(name):
    """dark walnut desk top, procedural grain (no texture file), a light clear coat"""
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
    """a walnut desk under a warm lamp; a pen and a mug at the edge for scale; soft city lights far behind"""
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(_wood('desk_walnut'))
    D = S['dk']
    if D.get('key'): D['key'].data.energy *= 1.15
    # the lamp's warm pool, plus a cool window light from the far side for shape
    light('dk_win', 'AREA', (DO.x - 3.0, DO.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], DO)
    pen = cyl('dk_pen', 0.0055, 0.15, (DO.x + 0.62, DO.y - 0.38, 0.0055), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(28)), verts=16)
    bm = mat('bokeh', (1, 1, 1), 0.5, emit=(1.0, 0.78, 0.5), es=8.0)
    import random; rnd = random.Random(19)
    for i in range(26):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        o = bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=(DO.x + r * math.sin(ang), DO.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)))
        ob = bpy.context.object; ob.name = 'dk_bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))
_build1 = build
def build(ids, mblur):
    _build1(ids, mblur)
    if 'station' in LOG['sets']: lift_station()
    if 'car' in LOG['sets']: lift_carriage()
    if 'desk' in LOG['sets']: lift_desk()
_station0 = station
def station(t, sid, a, b, u):
    cam = _station0(t, sid, a, b, u)
    x, door = train_at(t, sid)
    k = eio(clamp(door)) if x is not None and abs(x) < 0.05 else 0.0
    for lv, d, sg in S.get('psd', []): lv.location.x = d + sg * (0.4 + 0.78 * k)
    return cam

# ...... v5 transitions made by the camera (Mads 9 Dec 2026: "I'm missing the natural transitions that we made the
# camera do in reel 18"). At every change of place or time the outgoing camera ends on something that fills the frame
# and the incoming one starts from the same kind of thing: through the phone screen (the POV flashbacks), through the
# white paper (the slip on her -> the complaint letter), or through a rack focus (reset -> carriage, the stamp -> the
# tip, the tip -> the doors). The rewind keeps its one whip. Everything eased; no swings.
def _fill_screen(dist=0.17, lens=32):
    bpy.context.view_layer.update(); c, n, u = screen_pose(S['you'])
    return (tuple(c + n * dist), tuple(c), lens, 2.4, tuple(c), 0.05)
def _fill_obj(o, dist=0.5, lens=35, side=Vector((0, 0, 1))):
    bpy.context.view_layer.update(); mw = o.matrix_world; c = mw.translation; nrm = (mw.to_3x3() @ side).normalized()
    return (tuple(c + nrm * dist), tuple(c), lens, 3.0, tuple(c), 0.05)
def _defocus(cam, amt):
    """rack the focus to 12 cm in front of the lens at f/1.2 by amt (0..1)"""
    if amt <= 0: return cam
    loc = Vector(cam[0]); d = (Vector(cam[1]) - loc).normalized(); near = loc + d * 0.12
    out = list(cam); out[3] = lerp(cam[3], 1.2, amt); out[4] = tuple(Vector(cam[4]).lerp(near, amt)); return tuple(out)
TR = {   # cut time: (kind, seconds before, seconds after)
    SH['yesterday'][0]: ('screen', 0.6, 0.6), SH['today'][0]: ('wide', 0.35, 0.8), SH['reset'][0]: ('screen', 0.55, 0.55),
    SH['kontrol'][0]: ('rack', 0.5, 0.6), SH['complaint'][0]: ('paper', 0.5, 0.7), SH['tip'][0]: ('rack', 0.55, 0.55),
    SH['send'][0]: ('rack', 0.45, 0.65)}   # v6: all a little slower (Mads 10 Dec: "It goes a bit fast")
def _head_of(P):
    for o in P['mesh']:
        if o.name.startswith('pw_head'): return o.matrix_world.translation.copy()
    return P['root'].matrix_world.translation + Vector((0, 0, 1.35))
def _around_head(cam, k):
    """the push to his screen curves over his shoulder (never through his head); his own figure is hidden only once
    the lens is past his eyes, where his head is behind the camera anyway"""
    P = S['you']
    if P['mesh'][0].hide_render: return cam      # POV shots: already hidden
    bpy.context.view_layer.update(); c, n, u = screen_pose(P); sd = n.cross(u).normalized(); hd = _head_of(P)
    loc = Vector(cam[0]) + sd * (0.32 * math.sin(math.pi * k)) + u * (0.12 * math.sin(math.pi * k))
    past = (loc - c).length < (hd - c).length - 0.04
    if not past:   # skim round his head on his right side (head radius ~0.2 m): it slides past the edge of frame
        v = loc - hd; R = 0.36
        if v.length < R:
            dirv = (v + sd * 0.25).normalized(); loc = hd + dirv * R
    else: hide_self(P, True)
    return (tuple(loc),) + tuple(cam[1:])
def _wide_cam(t):
    """the platform shot's wide (the two at the edge from behind): 'same place, a new day'"""
    loc = MO + Vector((0.55, 5.4, 1.7)) + drift(t, 0.3, 0.008)
    return tuple(loc), tuple(MO + Vector((0.4, 1.6, 1.05))), 26, 3.2, tuple(STAND_YOU + Vector((0, 0, 1.0))), 0.25
def _transition(t, sid, cam):
    for T, (kind, pre, post) in TR.items():
        if T - pre <= t < T:
            k = eio5(rm(t, T - pre, T))
            if kind in ('screen', 'wide') or (kind == 'rack' and sid in ('reset', 'tip')):
                cam = _around_head(blend_cam(cam, _fill_screen(), k), k)
                if kind == 'rack': cam = _defocus(cam, k)
            elif kind == 'paper':
                cam = blend_cam(cam, _fill_obj(S['fslip'], 0.42, 35, Vector((0, 0, 1))), k)
            else: cam = _defocus(cam, k)
            return cam
        if T <= t < T + post:
            k = eio5(rm(t, T, T + post))
            if kind == 'wide':   # v6 (Mads 10 Dec: yesterday -> today was hard to read): today opens on the same wide
                return _around_head(blend_cam(_wide_cam(t), cam, k), k)   # of the two at the platform edge, then eases in over his shoulder
            if kind == 'screen':
                return _around_head(blend_cam(_fill_screen(0.2), cam, k), 1 - k)
            if kind == 'paper':
                return blend_cam(_fill_obj(S['letter'], 0.45, 35), cam, k)
            return _defocus(cam, 1 - k)
    return cam
def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]; a, b = SH[sid]; u = rm(t, a, b)
    park(); cam = None
    if sid in ('hook', 'missing', 'complaint', 'board', 'verdict'): cam = desk(t, sid, a, b, u)
    elif sid in ('kontrol', 'scan', 'fine'): cam = carriage(t, sid, a, b, u)
    else: cam = station(t, sid, a, b, u)
    jolt = cam[6] if len(cam) > 6 else None
    cam = _transition(t, sid, cam[:6] if len(cam) >= 6 else cam + (0.3,))
    loc, tgt, lens, fs, foc = cam[:5]; shk = cam[5] if len(cam) > 5 else 0.3
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)

run_long(build, pose, RENDERS, HERE)
