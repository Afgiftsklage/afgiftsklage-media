# reels/25-ord-mod-notat/blender/shots.py: Reel 25 "Ord mod notat" (DSB, 750 + 100 kr., decision 25-0462) as Blender
# plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl figures). Plan: ../REBUILD-PLAN.md.
# STAGE 1 (10 Dec 2026): the key beats as preview stills, so Mads can ask for changes before the full build. The
# cameras here are the framings of the plan's segments; the full build turns them into cam.py segments (one move per
# place, camera transitions) and adds the timing between them.
# The clock is cut 1's voice timeline (../remotion/src/timeline.json). Every readable word on a prop is cut 1's own
# drawing (remotion/src/tex.ts, checked against the decision), baked to tex/*.png by ../tools/bake_tex.mjs.
# Remotion draws the captions, chips, split labels, tag and end card on top of the plate.
# Built on the long-video kit (pipeline3d/longform/lkit.py, branch claude/project-thread-rmifki until it reaches main):
# the country halt with walk-in rail doors, the card reader, the dark desk and stage, Mads's hand (hand.py v2.1).
#   KIT=<checkout>/pipeline3d/longform python shots.py -- still 50 48 hook@0.9 thought@3.0      (cloud: ~/bpyenv/bin/python)
#   blender -b --python shots.py -- seq 100 256 all                                            (PC final, look=1 default)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get('KIT') or os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, lf, metro, hand
HERE = _D
for k_, v_ in dict(look=1, city=0.0).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: cut 1's timeline ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
kit.configure(dur=_T['duration'], workdir=HERE, seed=25)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920); lkit.PANE['half'] = (1080, 960)
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
# render ids: one per beat; the split is two half-height plates of the same second from the same camera
RENDERS = {sid: (sid, 'reel') for sid in SH}
RENDERS.pop('split'); RENDERS['split.her'] = ('split', 'half'); RENDERS['split.note'] = ('split', 'half')
TL['layout'] = {rid: lay for rid, (sid, lay) in RENDERS.items()}

# ---------- places (the halt at RO: train along x on y = 0, platform on y < -1.55, platform top z = 0) ----------
HER_DOOR = 3.4                              # car 1, rear door: where she steps in and out
CON_DOOR = -(metro.CAR_L + 0.4) + 3.4       # car 2, front door: the conductor's door (she jumps on there)
VEST_Y = -(metro.CAR_W / 2) + 0.62          # standing in a vestibule (it is 1.3 m deep), floor z 0.05
FACE_TRAIN = math.radians(90); FACE_PLAT = math.radians(-90)
READER = (HER_DOOR + 2.1, -2.75)            # the platform reader, screen towards the back of the platform
TAP = Vector((READER[0], READER[1] - 0.98, 0))
DESK_PHONE = Vector((0.0, 0.0, 0.016))
TINY = (1e-4, 1e-4, 1e-4)

FIGS = []
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P

def alpha_mat(key, strength=1.0):
    """an image with transparency (the bubble, the dial): emission from the image, alpha from its alpha"""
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

def handheld(name, key, parent=None, loc=(0, 0, 0)):
    """the conductor's handheld (generic: dark body, rubber edge, a screen on the side that faces whoever holds it, -x
    like the kit phone). Its two screens (hand.note, hand.scan) are layers of one img_plane."""
    e = empty(name, loc, parent)
    box(name + '_b', (0.04, 0.15, 0.27), (0, 0, 0), M['hhbody'], e, bevel=0.018)
    box(name + '_g', (0.046, 0.156, 0.05), (0, 0, -0.11), M['dark'], e, bevel=0.012)
    scr = img_plane(name + '_scr', 0.118, 0.17, key, e, (-0.0205, 0, 0.025), (math.radians(90), 0, math.radians(-90)), strength=0.85)
    return e, scr

def card_in_hand(P, on, extra=()):
    """swap the phone for what she holds (her travel card / his handheld) by scale only"""
    for o in P['ph'].children:
        if o.name in extra: o.scale = (1, 1, 1) if on else TINY
        elif '_scr' in o.name and '|' not in o.name and o.name.endswith('_scr'):
            o.scale = TINY if on else (1, 1, 1)
        elif '|' in o.name: o.scale = TINY
        elif not (o.name.endswith(('_hand', '_thb')) or '_fng' in o.name): o.scale = TINY if on else (1, 1, 1)
    if 'plight' in P: P['plight'].data.energy = 0.0 if on else P['plight'].data.energy

# ---------- build ----------
def sets_for(rid):
    sid = RENDERS[rid][0]
    if sid in ('hook', 'note', 'complaint'): return {'desk'}
    if sid in ('thought', 'clock', 'scale'): return {'stage'}
    return {'rail'}

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur, night=True)
    lf.extra_materials(); metro.metro_materials()
    M['hhbody'] = mat('hhbody', srgb('#2a3036'), 0.45, 0.1)
    M['cardm'] = mat('cardm', srgb('#2a6f7c'), 0.35, 0.05)
    M['brass'] = mat('brass', srgb('#c9a24a'), 0.28, 0.9)
    M['chrome'] = mat('chrome', (0.8, 0.82, 0.84), 0.2, 0.95)
    S['props'] = []
    sky_world()
    # her (you) and the conductor: one pair of figures, moved to whichever set the shot is in
    S['her'] = fig('her', M['you'], scarf=True, phone=True)
    cd = empty('her_card', (-0.004, 0.0, 0.0), S['her']['ph']); S['card'] = cd
    box('her_card_b', (0.008, 0.2, 0.128), (0, 0, 0), M['cardm'], cd, bevel=0.008)
    box('her_card_chip', (0.009, 0.03, 0.024), (-0.001, 0.055, 0.01), M['brass'], cd)
    S['con'] = fig('con', M['uni'], phone=True); dress_inspector(S['con'])
    S['hh'], S['hscr'] = handheld('con_hh', 'hand.scan', S['con']['ph'], (-0.004, 0, 0.0))
    S['whistle'] = cyl('con_whistle', 0.028, 0.11, (0.31, 0.0, 1.17), M['chrome'], S['con']['body'], rot=(0, math.radians(90), 0), verts=16)
    if 'desk' in need:
        S['dk'] = set_desk(); void_walls(DO, 8.0)
        dp = empty('d_phone', (0, 0, -100)); S['dphone'] = dp
        box('d_ph_body', hand.PHONE, (0, 0, 0), M['phone'], dp, bevel=0.012)
        S['dscreen'] = img_plane('d_ph_scr', 0.18, 0.38, 'phone.reminder', dp, (-0.0145, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=0.9)
        S['props'] += [dp]
    if 'stage' in need:
        S['st'] = set_stage({}); void_walls(CO)
        S['stkey'] = look_hero(CO + Vector((0, 0.3, 0)))
        S['bubble'] = decal('st_bubble', 0.62, 0.48, 'bubble', None, (0, 0, -100), (0, 0, 0), 1.1)
        build_scale()
        S['props'] += [S['bubble']]
    if 'rail' in need:
        R = set_rail(); open_rail_doors(R['train']); S['rail'] = R
        rd = empty('r_reader_root', RO)
        S['reader'], S['rscr'] = build_reader('r_rd', rd, READER[0], READER[1], FACE_PLAT, z0=0.0, pole=1.6)
        # the station board on two posts at the back of the platform (generic navy board, the name only)
        brd = empty('r_board', RO + Vector((HER_DOOR - 4.5, metro.PLAT_Y - 4.2, 0)))
        for dx in (-1.3, 1.3): cyl('r_bpost', 0.05, 2.9, (dx, 0, 1.45), M['fence'], brd)
        img_plane('r_bsign', 2.9, 0.55, 'sign.haslev', brd, (0, 0.03, 2.6), (math.radians(90), 0, math.radians(180)), strength=0.6)
        S['wait'] = [fig('w%d' % i, M[mm]) for i, mm in enumerate(('pB', 'pE'))]

def sky_world():
    """no city photo in this Reel: the country halt gets a plain summer sky (horizon to zenith), the desk and the stage
    a black void. The look's day photo (a city square) would put tower blocks behind Haslev."""
    import look
    for k in ('day', 'dark'): look.HDRI.pop(k, None)
    nt = bpy.context.scene.world.node_tree; bg = nt.nodes.get('Background')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sz.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.45
    nt.links.new(sz.outputs['Z'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.clamp_factor = True; mx.name = 'r25_sky'
    nt.links.new(mr.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], bg.inputs['Color'])
    S['sky'] = mx
def sky(kind):
    mx = S['sky']
    if kind == 'rail': mx.inputs['A'].default_value = (0.78, 0.84, 0.9, 1); mx.inputs['B'].default_value = (0.22, 0.42, 0.85, 1)
    else: mx.inputs['A'].default_value = (0.006, 0.008, 0.012, 1); mx.inputs['B'].default_value = (0.004, 0.005, 0.009, 1)
def void_walls(o, r=14.0):
    """a black cyclorama round a set, so the kit street far away never shows behind the stage"""
    m = mat('void', (0.004, 0.005, 0.007), 0.9)
    for a in range(0, 360, 30):
        x, y = o.x + r * math.cos(math.radians(a)), o.y + r * math.sin(math.radians(a))
        box('void_w', (7.6, 0.2, 14), (x, y, 6.5), m, rot=(0, 0, math.radians(a + 90)))

def build_scale():
    """the scale on the stage: pillar, beam, two pans (cut 1's Scale, real brass in Cycles)"""
    B = {}; o = CO + Vector((0, 1.2, 0)); B['o'] = o
    root = empty('sc_root', (0, 0, 0)); B['root'] = root
    B['half'] = 0.85; B['beamZ'] = 1.75; B['hang'] = 0.62
    cyl('sc_base', 0.45, 0.08, Vector((0, 0, 0.04)), M['brass'], root, verts=48, r2=0.38)
    cyl('sc_post', 0.05, B['beamZ'], Vector((0, 0, B['beamZ'] / 2)), M['brass'], root, verts=24, r2=0.035)
    cyl('sc_tip', 0.07, 0.16, Vector((0, 0, B['beamZ'] + 0.08)), M['brass'], root, verts=24, r2=0.0)
    B['beam'] = empty('sc_beam', (0, 0, B['beamZ']), root)
    box('sc_bar', (B['half'] * 2 + 0.08, 0.06, 0.05), (0, 0, 0), M['brass'], B['beam'], bevel=0.015)
    B['pans'] = []
    for s in (-1, 1):
        p = empty('sc_pan%d' % s, (0, 0, 0), root)
        cyl('sc_dish', 0.34, 0.05, (0, 0, 0), M['brass'], p, verts=48, r2=0.28)
        for a in (0, 2.09, 4.19):
            st = cyl('sc_str', 0.005, 1.0, (0, 0, 0), M['chrome'], p, verts=6)
            seg(st, (0.3 * math.cos(a), 0.3 * math.sin(a), 0.02), (0, 0, B['hang']), 0.005)
        B['pans'].append(p)
    B['word'] = decal('sc_word', 0.5, 0.39, 'bubble', B['pans'][0], (0, 0, 0.3), (math.radians(90), 0, 0), 1.0)
    B['note'], B['nscr'] = handheld('sc_note', 'hand.note', B['pans'][1], (0, 0, 0.19))
    B['note'].rotation_euler = (0, 0, math.radians(90)); B['note'].scale = (2.0, 2.0, 2.0); B['note'].location.z = 0.29
    B['glow'] = light('sc_glow', 'POINT', (0, 0, 0), 0, (1.0, 0.7, 0.3), root, shadow=False, shadow_soft_size=0.3)
    S['scale'] = B

def look_hero(target):
    import look
    return look.hero_light(tuple(target), key=900, rim=1400, side=1, name='st_hero')

def pose_scale(tilt, glow=0.0):
    B = S['scale']; B['root'].location = B['o']; B['beam'].rotation_euler = (0, tilt, 0)
    for s, p in zip((-1, 1), B['pans']):
        end = B['beam'].location + Vector((s * B['half'] * math.cos(tilt), 0, -s * B['half'] * math.sin(tilt)))
        p.location = end - Vector((0, 0, B['hang']))
    B['glow'].location = B['pans'][1].location + Vector((0, -0.4, 0.5)); B['glow'].data.energy = 120 * glow

# ---------- helpers for poses ----------
def stand(P, loc, face, t, seed=0.0):
    b, tl = idle(t, seed); pose_pawn(P, loc, face, b, tl, 1.0)
def park():
    for P in FIGS: P['root'].location = (0, 0, -100); P['root'].scale = (1, 1, 1)
    for o in S.get('props', []): o.location = (0, 0, -100)
    for P in FIGS:
        for o in P['mesh']: o.hide_render = False
        pose_arm(P)
    card_in_hand(S['her'], False, ('her_card',)); card_in_hand(S['con'], False, ('con_hh',))
    S['whistle'].scale = TINY; S['hh'].rotation_euler = (0, 0, 0); S['hh'].location = (-0.004, 0, 0)
    if 'scale' in S: S['scale']['root'].location = (0, 0, -100)
def drift(t, a, amp=0.01):
    return Vector((amp * math.sin(t * 0.9 + a), amp * 0.7 * math.sin(t * 0.7 + 2 * a), amp * 0.5 * math.sin(t * 0.5 + a)))
def R(x, y, z=0.0): return RO + Vector((x, y, z))

# ---------- the shots ----------
def pose(scene, *args):
    t = scene.frame_current_final / FPS
    rid = CUR['id'] or kit.shot_at(TL['shot_list'], t)[0]
    sid = RENDERS[rid][0] if rid in RENDERS else rid
    park()
    cam = SHOTS[sid](t, rid)
    loc, tgt, lens, fs, foc = cam[:5]; shk = cam[5] if len(cam) > 5 else 0.2
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk)

# 1 the dark desk: the reminder in her digital post, 850 kr. (segment 1: slow push, phone turned to the camera with a
# small natural tilt, focus on the screen; the screen is dimmed like real display glass)
def s_hook(t, rid):
    env('dark'); sky('dark'); dp = S['dphone']
    dp.location = DO + DESK_PHONE; dp.rotation_euler = (0, math.radians(90), math.radians(90 + 5))   # a small natural tilt
    show(S['dscreen'], 'phone.reminder')
    e = eio(rm(t, 0.0, SH['hook'][1])); d = lerp(0.68, 0.6, e)
    c = DO + DESK_PHONE + Vector((0.008, -0.01, 0))
    a = math.radians(30)
    loc = c + Vector((0.0, -d * math.sin(a), d * math.cos(a)))
    return tuple(loc), tuple(c), 40, 3.5, tuple(c), 0.1

# 2 the dark stage: her and the conductor face to face, the thought bubble over her ("Ja?" is the overlay)
def s_thought(t, rid):
    env('dark'); sky('dark'); her, con = S['her'], S['con']
    stand(her, CO + Vector((-0.75, 0.2, 0)), math.radians(-8), t, 0.4)
    stand(con, CO + Vector((0.8, 0.35, 0)), math.radians(180 + 8), t, 1.1)
    card_in_hand(her, True, ('her_card',)); pose_arm(her, lift=0.55, reach=0.35)
    card_in_hand(con, True, ('con_hh',)); pose_arm(con, lift=0.1)
    k = eo(rm(t, C['bubble'], C['bubble'] + 0.35))
    b = S['bubble']; b.location = CO + Vector((-0.75, 0.1, 2.15 + 0.1 * k)); b.rotation_euler = (math.radians(90), 0, 0); b.scale = (k + 1e-4,) * 3
    loc = CO + Vector((0.1, -4.6, 1.55)) + drift(t, 0.2)
    return tuple(loc), tuple(CO + Vector((0.0, 0.3, 1.2))), 42, 2.8, tuple(CO + Vector((-0.2, 0.25, 1.2))), 0.15

# 4 (remember / reader) on the platform: she stands in the open door, card up; the reader she forgot waits outside
def s_reader(t, rid):
    env('rail'); sky('rail'); her = S['her']; pose_train(S['rail']['train'], 0.0, 1.0); show(S['rscr'], 'reader.idle')
    stand(her, R(HER_DOOR, VEST_Y, 0.05), FACE_PLAT + math.radians(-20), t)
    card_in_hand(her, True, ('her_card',)); pose_arm(her, lift=0.45, reach=0.25)
    waiting(t)
    loc = R(READER[0] + 0.55, READER[1] - 1.45, 1.35) + drift(t, 0.5)
    tgt = R(HER_DOOR + 0.6, -1.4, 1.25)
    return tuple(loc), tuple(tgt), 30, 3.5, tuple(R(HER_DOOR, VEST_Y, 1.3)), 0.2

# 5 (whistle) along the train: she is out on the platform waving the card; further down, the conductor at his door
# blows the whistle (rack focus to him at "fløjter")
def s_whistle(t, rid):
    env('rail'); sky('rail'); her, con = S['her'], S['con']; pose_train(S['rail']['train'], 0.0, 1.0); show(S['rscr'], 'reader.idle')
    stand(her, R(HER_DOOR - 0.5, -2.45), math.radians(180 - 12), t)
    card_in_hand(her, True, ('her_card',)); pose_arm(her, lift=0.9, reach=0.7)
    stand(con, R(CON_DOOR + 1.0, -2.05), math.radians(-8), t, 2.0)
    card_in_hand(con, True, ()); pose_arm(con, lift=1.0); S['whistle'].scale = (1, 1, 1)
    waiting(t)
    hp = Vector(R(HER_DOOR - 0.5, -2.45)); cp = Vector(R(CON_DOOR + 1.0, -2.05)); d = (hp - cp).normalized(); side = Vector((d.y, -d.x, 0))
    loc = hp + d * 1.7 - side * 0.3 + Vector((0, 0, 1.95)) + drift(t, 0.9)
    tgt = cp + Vector((0, 0, 1.1)) - side * 0.35
    rack = eio(rm(t, C['whistle'] - 0.2, C['whistle'] + 0.4))
    foc = Vector(R(HER_DOOR - 0.5, -2.45, 1.3)).lerp(Vector(R(CON_DOOR + 1.0, -2.05, 1.3)), rack)
    return tuple(loc), tuple(tgt), 45, 2.2, tuple(foc), 0.15

# 5b (scan) inside his doorway: his handheld, IKKE CHECKET IND kl. 16:37, she behind it (out of focus)
def s_scan(t, rid):
    """her point of view in his doorway: he holds the handheld out to her (screen turned to her), he is soft behind it"""
    env('rail'); sky('rail'); con = S['con']; pose_train(S['rail']['train'], 0.0, 0.0)
    pose_pawn(con, R(CON_DOOR + 0.1, -(metro.CAR_W / 2) + 1.05, 0.05), FACE_PLAT + math.radians(8))
    card_in_hand(con, True, ('con_hh',)); pose_arm(con, lift=0.45, reach=0.5); show(S['hscr'], 'hand.scan')
    S['hh'].rotation_euler = (0, math.radians(-12), math.pi); S['hh'].location = (0.035, 0, 0.15)   # held up by its grip, screen to her
    bpy.context.view_layer.update()
    mw = S['hscr'].matrix_world; c = mw.translation.copy(); n = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
    loc = c + n * 0.52 + Vector((0, 0, 0.26)) + drift(t, 1.4, 0.004)
    LOG['scan_cam'] = [round(v, 3) for v in (*loc, *c, *n)]
    return tuple(loc), tuple(c + Vector((0, 0, 0.2))), 30, 2.0, tuple(c), 0.08

# 7 the split: the same second from the same camera. Her version (out on the platform, waving) above; the note's
# version (in the doorway, going in) below
def s_split(t, rid):
    env('rail'); sky('rail'); her, con = S['her'], S['con']; pose_train(S['rail']['train'], 0.0, 1.0); show(S['rscr'], 'reader.idle')
    stand(con, R(CON_DOOR + 1.0, -2.05), math.radians(-8), t, 2.0); card_in_hand(con, True, ()); pose_arm(con, lift=1.0); S['whistle'].scale = (1, 1, 1)
    if rid == 'split.her':
        stand(her, R(HER_DOOR - 0.5, -2.45), math.radians(180 - 12), t); card_in_hand(her, True, ('her_card',)); pose_arm(her, lift=0.9, reach=0.7)
    else:
        stand(her, R(HER_DOOR - 0.1, VEST_Y + 0.12, 0.05), FACE_TRAIN + math.radians(35), t); card_in_hand(her, True, ('her_card',)); pose_arm(her, lift=0.2)
    waiting(t)
    loc = R(HER_DOOR + 3.3, -4.7, 1.7)
    return tuple(loc), tuple(R(HER_DOOR - 2.2, -1.5, 1.1)), 40, 5.6, tuple(R(HER_DOOR - 0.3, -1.8, 1.1)), 0.0

# 8 the dark stage: her word and the note on the scale; it tips to the note on "vandt"
def s_scale(t, rid):
    env('dark'); sky('dark')
    tip = eo(rm(t, C['tip'], C['tip'] + 0.6))
    tilt = lerp(0.0, math.radians(14), tip) + 0.015 * math.sin(t * 2.0) * (1 - tip)
    pose_scale(tilt, tip)
    o = S['scale']['o']
    loc = o + Vector((0.05, -4.3, 1.3)) + drift(t, 1.7, 0.006)
    return tuple(loc), tuple(o + Vector((0, 0, 1.05))), 38, 5.6, tuple(o + Vector((0, 0, 1.1))), 0.1

# 9 (next) she stays out; the train leaves behind her; she taps the platform reader (green)
def s_next(t, rid):
    env('rail'); sky('rail'); her = S['her']
    x = 0.0 if t < C['depart'] else 0.5 * 1.6 * (t - C['depart']) ** 2
    pose_train(S['rail']['train'], x, 0.0)
    ok = t >= C['tapOk']; show(S['rscr'], 'reader.ok' if ok else 'reader.idle')
    stand(her, R(TAP.x, TAP.y), FACE_TRAIN, t)
    card_in_hand(her, True, ('her_card',))
    tap = math.sin(math.pi * rm(t, C['tapOk'] - 0.35, C['tapOk'] + 0.25)) if t < C['tapOk'] + 0.25 else 0.0
    pose_arm(her, lift=0.35, reach=0.55 + 0.25 * tap)
    waiting(t)
    loc = R(READER[0] + 2.3, READER[1] - 2.1, 1.5) + drift(t, 2.2)
    return tuple(loc), tuple(R(READER[0] - 0.6, READER[1] - 0.2, 1.15)), 30, 3.2, tuple(R(READER[0], READER[1] - 0.4, 1.25)), 0.15

def waiting(t):
    for i, w in enumerate(S['wait']): stand(w, R(HER_DOOR - 17.0 - 3.4 * i, -4.3 + 0.3 * i), math.radians(80 + 15 * i), t, i)

SHOTS = dict(hook=s_hook, thought=s_thought, remember=s_reader, reader=s_reader, out=s_whistle, whistle=s_whistle,
             hopon=s_whistle, scan=s_scan, split=s_split, clock=s_scale, scale=s_scale, next=s_next, send=s_next,
             note=s_hook, complaint=s_hook, board=s_reader)

run_long(build, pose, RENDERS, HERE)
