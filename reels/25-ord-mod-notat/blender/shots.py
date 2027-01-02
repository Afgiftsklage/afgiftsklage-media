# reels/25-ord-mod-notat/blender/shots.py: Reel 25 "Ord mod notat" (DSB, 750 + 100 kr., decision 25-0462) as Blender
# plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, real people). Plan: ../REBUILD-PLAN.md.
# The full build (22 Dec 2026). The clock is the voice timeline (../remotion/src/timeline.json, written by
# ../tools/timeline.py: one entry per camera shot + the cues). Every readable word on a prop is drawn in
# remotion/src/tex.ts, checked against the decision and baked to tex/*.png by ../tools/bake_tex.mjs.
# Remotion draws the captions, chips, split labels, tag and end card on top of the plate.
#   python shots.py -- still 50 48 open@0.9 scan@20.4       (cloud: ~/bpyenv/bin/python, AFK_HUMANS, AFK_ASSETS)
#   python shots.py -- camcheck                             the camera rules (cam.check), no scene built
#   python shots.py -- pins                                 the conductor's head on screen for the overlay (after any camera change)
#   blender -b --python shots.py -- seqmb 100 256 all       (PC final)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
_P = os.path.join(_D, '..', '..', '..', 'pipeline3d')
sys.path.insert(0, os.path.join(_P, 'longform')); sys.path.insert(0, _D)      # Blender does not look in the script's own folder (subs, skinfill)
import subs; subs.load()                 # the motion blur also counts people and surfaces that fill the picture (Danish long video, 24 Dec)
from lkit import *
import lkit, lf, metro, hand, cam
from mathutils import Matrix, Vector
# the real people (pipeline3d/humans, media main): her = pax_f, the conductor = insp_f (a woman, as in the case)
sys.path.insert(0, os.path.join(_P, 'humans')); sys.path.insert(0, os.path.join(_P, 'props'))
import human, limits, face as hface, props, checks as body_checks, skinfill
# steady hands (as Reels 21 and 22): hand-set fingers, each grip fitted once; eyes, blinks and the standing sway stay alive
STEADY = os.environ.get('R25_STEADY', '1') == '1'
if STEADY: human.ALIVE = 0.0
body_checks.cuff_poke = skinfill.poke_both      # `steady` tests the filled sleeves and collars
human.CUFFS = True                   # no dark hole between a sleeve and the wrist (kit, off by default)
HERE = _D
human.GRIP_FILE = os.path.join(HERE, 'grips.json')        # one kept grip per hold (committed): the same fingers on every frame and machine
for k_, v_ in dict(look=1, city=0.0).items(): kit.K.setdefault(k_, v_)

# ---------- the clock: cut 1's timeline ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
kit.configure(dur=_T['duration'], workdir=HERE, seed=25)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
DUR = _T['duration']
lkit.PANE['reel'] = (1080, 1920); lkit.PANE['half'] = (1080, 960)
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
# render ids: one per camera shot; the split is two half-height plates of the same seconds
RENDERS = {sid: (sid, 'reel') for sid in SH}
RENDERS.pop('split'); RENDERS['split.her'] = ('split', 'half'); RENDERS['split.note'] = ('split', 'half')
TL['layout'] = {rid: lay for rid, (sid, lay) in RENDERS.items()}
# the plate's frame spans, for make_plate.py (written each run; committed so the PC has it from the start)
_SEGJ = {'fps': FPS, 'frames': int(round(DUR * FPS)), 'segments': [[sid, int(round(a * FPS)), int(round(b * FPS))] for sid, a, b in TL['shot_list']]}
try:
    _p = os.path.join(HERE, 'segments.json')
    if not os.path.exists(_p) or json.load(open(_p)) != _SEGJ: json.dump(_SEGJ, open(_p, 'w'), indent=1)
except Exception: pass

# ---------- places (the halt at RO: train along x on y = 0, platform on y < -1.55, platform top z = 0) ----------
HER_DOOR = 3.4                              # car 1, rear door: where she steps in and out
CON_DOOR = -3.4                             # car 1, the next door down: the conductor's door (she jumps on there)
VEST_Y = -(metro.CAR_W / 2) + 0.62          # standing in a vestibule (it is 1.3 m deep), floor z 0.05
FACE_TRAIN = math.radians(90); FACE_PLAT = math.radians(-90)
READER = (HER_DOOR + 2.1, -2.75)            # the platform reader, screen towards the back of the platform
WAVE_AT = (0.6, -2.45)                      # where she stands with the card when the conductor whistles
CON_AT = (CON_DOOR - 0.95, -2.0)            # the conductor on the platform, just past her door (the door stays free)
TAP_AT = (READER[0] + 0.10, READER[1] - 0.52)      # at the reader (the last shot), a little right of it: the elbow stays low and the camera sees the card
DESK_PHONE = Vector((0.0, 0.0, 0.016))
TINY = (1e-4, 1e-4, 1e-4)
R25_SKY = 'kloofendal_48d_partly_cloudy_puresky.hdr'

WAIST = dict(waist=0.10, waist_pull=0.012)       # she runs: 3 cm (the kit's default) opened a gap under the sweater
FIGS = []; lkit.FIGURES = FIGS                # shared runner: `steady` counts finger jumps, stills print FACE lines
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P
def hfig(name, char, tints):
    human.CUFFS = False; P = human.build(name, char, 'real', tints=tints); human.CUFFS = True      # skinfill.py fills the sleeves (deeper than the kit) and the collar
    n = skinfill.fill(P); print('FILL %s: cuff skin %d, neck skin %d' % (name, *n)); human.tune_poles(P); FIGS.append(P); return P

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
    like the kit phone). Its screens (hand.note, hand.scan, hand.idle) are layers of one img_plane."""
    e = empty(name, loc, parent)
    box(name + '_b', (0.04, 0.15, 0.27), (0, 0, 0), M['hhbody'], e, bevel=0.018)
    box(name + '_g', (0.046, 0.156, 0.05), (0, 0, -0.11), M['dark'], e, bevel=0.012)
    scr = img_plane(name + '_scr', 0.118, 0.17, key, e, (-0.0205, 0, 0.025), (math.radians(90), 0, math.radians(-90)), strength=0.85)
    return e, scr

def card_in_hand(P, on, extra=()):
    """swap the phone for what she holds (her travel card / the conductor's handheld) by scale only"""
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
    return {'complaint': {'desk'}, 'scale': {'stage'}}.get(sid, {'rail'})

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur, night=True)
    lf.extra_materials(); metro.metro_materials()
    M['hhbody'] = mat('hhbody', srgb('#2a3036'), 0.45, 0.1)
    M['cardm'] = mat('cardm', srgb('#dcd8cf'), 0.4, 0.0)   # a plain light card: no Rejsekort look (it closed 29 Jun 2026; Mads 17 Dec)
    M['brass'] = mat('brass', srgb('#c9a24a'), 0.38, 0.9)
    M['chrome'] = mat('chrome', (0.8, 0.82, 0.84), 0.2, 0.95)
    S['props'] = []
    sky_world()
    if 'rail' in need:                       # the set before the people: every added object is slow once they stand in the scene
        R = set_rail(); open_rail_doors(R['train']); S['rail'] = R
        # the platform's check-in pole (kit prop, its screen to the back of the platform)
        S['reader'] = props.stander(tuple(R_(READER[0], READER[1])), FACE_PLAT, 'in')
        # the station name on one post, a board to each side (generic navy board, the name only): both long looks
        # along the platform see it
        brd = empty('r_board', RO + Vector((-0.9, metro.PLAT_Y - 3.35, 0)))
        cyl('r_bpost', 0.05, 2.9, (0, 0, 1.45), M['fence'], brd)
        box('r_bbox', (0.05, 1.75, 0.36), (0, 0, 2.62), M['fence'], brd, bevel=0.01)
        for sx in (1, -1): img_plane('r_bsign%d' % sx, 1.7, 0.322, 'sign.haslev', brd, (sx * 0.028, 0, 2.62), (math.radians(90), 0, math.radians(90 * sx)), strength=0.6)
        build_town()
    # her (you) and the conductor: one pair of figures, moved to whichever set the shot is in
    S['her'] = hfig('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    human.add_card(S['her'], color='#dcd8cf')     # a plain light card: no Rejsekort look (Mads 17 Dec 2026)
    S['card'] = S['her']['card']
    S['con'] = hfig('con', 'insp_f', {'suit': '#1d2a44', 'shoes': '#111114'}); human.dress_inspector(S['con'], 'train')
    human.add_scanner(S['con']); human.add_whistle(S['con'], side='l')
    sc_ = S['con']['scanner']; props.upgrade_scanner(S['con'], image='scanner_scan'); S['con']['scanner_screen'].hide_render = True
    # the kit's lanyard loop hangs 7 mm clear of the case and stands edge-on (seen in the PC's test pictures, 2 Jan 2027): laid flat, its
    # upper wall sunk into the case's near end (human.SCANNER: the case ends at -0.47 of the length)
    loop_ = next(o for o in S['con']['props_scanner']['root'].children if o.name.startswith(S['con']['props_scanner']['root'].name + '_loop'))
    loop_.location = (0, -0.47 * human.SCANNER[1] - 0.0043, -0.2 * human.SCANNER[2]); loop_.rotation_euler = (0, 0, 0)
    # our own screen on the handheld (empty until the check, then IKKE CHECKET IND kl. 16:37, then NOTAT kl. 16:44), top towards the scan window
    S['hscr'] = img_plane('con_hscr', 0.058, 0.084, 'hand.idle', sc_, (0, 0.012, human.SCANNER[2] / 2 + 0.0012), (0, 0, 0), strength=0.85)
    if 'rail' in need: S['wait'] = [hfig('w0', 'pax_m', {}), hfig('w1', 'old_f', {})]
    # shoes stay under the trousers and waistbands under the sweater (they came through on walking people: Reel 22's plate, 23 Dec)
    LOG['tuck'] = {P['root'].name: human.tuck_layers(P, pull=0.02 if P in S.get('wait', ()) else 0.012, **WAIST) for P in FIGS}      # the one who comes running in the last shot bends the ankles most
    # what each hand holds, known from the start: a replayed run (LKIT_REPLAY=1) never calls the hold functions that record it
    S['her']['held'] = {'r': ([S['card']], 'card')}
    S['con']['held'] = {'r': ([sc_], 'scanner'), 'l': ([S['con']['whistle']], 'whistle')}
    if 'desk' in need:
        S['dk'] = set_desk(); void_walls(DO, 8.0)
        dp = empty('d_phone', (0, 0, -100)); S['dphone'] = dp
        box('d_ph_body', hand.PHONE, (0, 0, 0), M['phone'], dp, bevel=0.012)
        S['dscreen'] = img_plane('d_ph_scr', 0.18, 0.38, 'phone.reminder', dp, (-0.0145, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=0.9)
        lt = empty('d_letter', (0, 0, -100)); S['letter'] = lt       # her complaint (A4 beside the phone's scale)
        img_plane('d_let', 0.50, 0.643, 'letter', lt, (0, 0, 0.0012), strength=0.8)
        box('d_letc', (0.50, 0.643, 0.002), (0, 0, 0), M['paper'], lt)
        S['props'] += [dp, lt]
    if 'stage' in need:
        S['st'] = set_stage({}); void_walls(CO)
        S['stkey'] = look_hero(CO + Vector((0, 0.3, 0)))
        build_scale(); build_clock()

def R_(x, y, z=0.0): return RO + Vector((x, y, z))

def sky_world():
    """no city photo in this Reel: the country halt gets a plain summer sky (horizon to zenith), the desk and the stage
    a black void. The look's day photo (a city square) would put tower blocks behind Haslev."""
    import look
    look.HDRI.pop('dark', None)
    # the country halt: a CC0 cloudy pure sky (Poly Haven, tools/fetch_assets_r25.py); the gradient below is the fallback
    if look.asset(R25_SKY): look.HDRI['day'] = R25_SKY
    else: look.HDRI.pop('day', None); LOG.setdefault('r25_missing', []).append(R25_SKY)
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

def prism(name, L, W, H, loc, m, parent=None, rz=0.0):
    """a gable roof: L along x, W across, ridge H above the eaves"""
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    v = [bm.verts.new(c) for c in ((-L / 2, -W / 2, 0), (-L / 2, W / 2, 0), (-L / 2, 0, H), (L / 2, -W / 2, 0), (L / 2, W / 2, 0), (L / 2, 0, H))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (0, 2, 5, 3), (1, 4, 5, 2)): bm.faces.new([v[i] for i in f])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.data.materials.append(m)
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = (0, 0, rz)
    return o

def build_town():
    """Haslev around the halt (Mads 10 Dec: sky and surroundings more detailed): scanned grass, gravel, concrete,
    a brick station house, a row of brick houses with tiled roofs behind the hedge and across the fields, a tactile
    strip, a bin and a timetable board. All generic: no operator look, no real buildings."""
    import look
    def pro(m): m['afk_pro'] = 1; return m
    pro(look.ground(M['grass'], 'grass_ground', 2.2, (0.82, 0.9, 0.7), fallback=(0.25, 0.4, 0.15), frough=0.9))
    pro(look.ground(M['field'], 'grass_ground', 3.5, (1.0, 0.86, 0.5), fallback=(0.5, 0.45, 0.25), frough=0.95))
    pro(look.ground(M['ballast'], 'gravel', 0.9, (0.75, 0.72, 0.68), fallback=(0.16, 0.15, 0.14), frough=0.95))
    pro(look.ground(M['rplat'], 'concrete_pavement', 1.4, (0.86, 0.86, 0.85), fallback=(0.42, 0.42, 0.41), frough=0.8))
    M['brick'] = pro(look.ground(mat('r25brick', (0.5, 0.25, 0.18), 0.9), 'brick_wall_02', 2.0, (1.0, 0.92, 0.88), box=True, fallback=(0.45, 0.22, 0.16), frough=0.9))
    M['tiles'] = pro(look.ground(mat('r25tiles', (0.4, 0.15, 0.1), 0.8), 'clay_roof_tiles', 1.6, (0.95, 0.8, 0.75), box=True, fallback=(0.35, 0.14, 0.1), frough=0.7))
    M['tact'] = pro(look.ground(mat('r25tact', (0.7, 0.7, 0.68), 0.7), 'granite_tile', 0.35, (1.1, 1.1, 1.05), fallback=(0.7, 0.7, 0.68), frough=0.6))
    M['wframe'] = mat('r25wframe', (0.92, 0.92, 0.9), 0.5)
    M['wglass'] = mat('r25wglass', (0.03, 0.04, 0.05), 0.08, 0.2)
    M['bin'] = mat('r25bin', srgb('#2f4a3a'), 0.5, 0.3)
    M['board'] = mat('r25board', (0.9, 0.9, 0.88), 0.5)
    T = empty('Town', RO)
    box('t_tact', (60, 0.5, 0.012), (0, metro.PLAT_Y - 0.85, 0.006), M['tact'], T)
    def house(x, y, w, d, h, rz=0.0, door=True):
        e = empty('t_house', (x, y, -1.1), T); e.rotation_euler = (0, 0, rz)
        box('t_hwall', (w, d, h), (0, 0, h / 2), M['brick'], e)
        prism('t_hroof', w + 0.5, d + 0.6, 0.55 * d, (0, 0, h), M['tiles'], e)
        for sy in (-1, 1):
            for wx in [(-w / 2 + 1.2) + i * 1.8 for i in range(int((w - 1.4) / 1.8))]:
                box('t_win', (1.0, 0.06, 1.15), (wx, sy * (d / 2 + 0.02), h * 0.55), M['wframe'], e)
                box('t_wgl', (0.84, 0.07, 0.99), (wx, sy * (d / 2 + 0.025), h * 0.55), M['wglass'], e)
        if door: box('t_door', (0.95, 0.07, 2.0), (w / 2 - 1.0, -(d / 2 + 0.02), 1.0), M['wframe'], e)
        cyl('t_chim', 0.22, 1.2, (w / 4, 0, h + 0.55 * d * 0.7), M['brick'], e, verts=4)
        return e
    # the station house at the back of the platform, behind the shelter
    sh = house(-17.0, metro.PLAT_Y - 8.0, 11.0, 7.0, 4.2)
    rnd = random.Random(2525)
    for i in range(9):    # a street of houses behind the hedge
        x = -50 + i * 11.5 + rnd.uniform(-1.5, 1.5)
        if abs(x + 17) < 8: continue
        house(x, metro.PLAT_Y - 15.0 - rnd.uniform(0, 4), rnd.uniform(8, 11), rnd.uniform(6.5, 8), rnd.uniform(3.2, 4.4), rnd.uniform(-0.06, 0.06))
    for i in range(7):    # farms and houses across the fields
        house(-70 + i * 22 + rnd.uniform(-4, 4), 34 + rnd.uniform(0, 18), rnd.uniform(9, 14), rnd.uniform(7, 9), rnd.uniform(3.5, 5.0), rnd.uniform(-0.3, 0.3), door=False)
    cyl('t_bin', 0.24, 0.85, (HER_DOOR - 6.0, metro.PLAT_Y - 4.3, 0.425), M['bin'], T, verts=20)
    tb = empty('t_tt', (HER_DOOR - 2.5, metro.PLAT_Y - 4.3, 0), T)
    for dx in (-0.45, 0.45): cyl('t_ttp', 0.035, 1.9, (dx, 0, 0.95), M['fence'], tb)
    box('t_ttb', (1.0, 0.06, 0.8), (0, 0, 1.45), M['dark'], tb, bevel=0.01)
    box('t_ttp2', (0.9, 0.07, 0.7), (0, 0.0, 1.45), M['board'], tb)
    # leafy crowns: a noise bump and colour variation on the kit trees (they were smooth balls)
    for k in ('leaf', 'leaf2'):
        m = M[k]; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 8.0
        bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.9; nt.links.new(nz.outputs['Fac'], bm_.inputs['Height']); nt.links.new(bm_.outputs[0], b.inputs['Normal'])
        cr = nt.nodes.new('ShaderNodeValToRGB'); col = tuple(b.inputs['Base Color'].default_value)
        cr.color_ramp.elements[0].color = (col[0] * 0.55, col[1] * 0.6, col[2] * 0.5, 1); cr.color_ramp.elements[1].color = (col[0] * 1.25, col[1] * 1.2, col[2] * 0.9, 1)
        nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.8
        try: b.inputs['Subsurface Weight'].default_value = 0.15
        except Exception: pass
        m['afk_pro'] = 1
    for i in range(18):   # more trees along the street and the fields
        rail_tree('t_tree', (rnd.uniform(-90, 90), rnd.choice((-1, 1)) * rnd.uniform(20, 45), -1.1), T, rnd)

def rail_tree(name, loc, parent, rnd):
    import rail
    return rail.tree(name, loc, parent, h=rnd.uniform(6, 11))

def build_scale():
    """the scale on the stage: pillar, beam, two pans on yokes (real brass in Cycles). Left: her word (a small figure of
    her under the speech bubble). Right: the conductor's handheld with NOTAT kl. 16:44."""
    B = {}; o = CO + Vector((0, 1.2, 0)); B['o'] = o
    root = empty('sc_root', (0, 0, 0)); B['root'] = root
    B['half'] = 0.52; B['beamZ'] = 1.78; B['hang'] = 0.98
    cyl('sc_base', 0.40, 0.08, Vector((0, 0, 0.04)), M['brass'], root, verts=48, r2=0.34)
    cyl('sc_post', 0.045, B['beamZ'], Vector((0, 0, B['beamZ'] / 2)), M['brass'], root, verts=24, r2=0.032)
    cyl('sc_tip', 0.06, 0.14, Vector((0, 0, B['beamZ'] + 0.07)), M['brass'], root, verts=24, r2=0.0)
    B['beam'] = empty('sc_beam', (0, 0, B['beamZ']), root)
    box('sc_bar', (B['half'] * 2 + 0.08, 0.05, 0.045), (0, 0, 0), M['brass'], B['beam'], bevel=0.014)
    B['pans'] = []
    for s in (-1, 1):
        p = empty('sc_pan%d' % s, (0, 0, 0), root)
        cyl('sc_dish', 0.33, 0.035, (0, 0, 0), M['brass'], p, verts=48, r2=0.29)
        # a yoke: two rods up from the rim to a crossbar wider than the handheld, and a hook, so nothing cuts through what stands on the pan
        for a in (-1, 1):
            st = cyl('sc_rod', 1.0, 1.0, (0, 0, 0), M['brass'], p, verts=10); seg(st, (a * 0.31, 0, 0.01), (a * 0.24, 0, B['hang'] - 0.065), 0.008)
        st = cyl('sc_hook', 1.0, 1.0, (0, 0, 0), M['brass'], p, verts=10); seg(st, (0, 0, B['hang'] - 0.075), (0, 0, B['hang']), 0.012)
        box('sc_cross', (0.50, 0.02, 0.02), (0, 0, B['hang'] - 0.065), M['brass'], p, bevel=0.006)
        B['pans'].append(p)
    mini = human.build('sc_her', 'pax_f', 'real', tints={'sweater': '#f6c419', 'pants': '#283040'}, parent=B['pans'][0])
    human.tune_poles(mini); B['mini'] = mini; LOG['tuck']['sc_her'] = human.tuck_layers(mini, **WAIST)
    B['word'] = decal('sc_word', 0.27, 0.21, 'bubble', B['pans'][0], (0.10, -0.12, 0.80), (math.radians(90), 0, 0), 0.75)
    B['note'], B['nscr'] = handheld('sc_note', 'hand.note', B['pans'][1], (0, 0, 0.018 + 0.135 * NOTE_K))
    B['note'].rotation_euler = (0, 0, math.radians(90)); B['note'].scale = (NOTE_K,) * 3
    S['scale'] = B
NOTE_K = 2.6                                # the handheld on the pan, times its real size

def glow_mat(name, col, strength):
    """plain light in one colour, whatever the lamps do (the look's own pass would shade it)"""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = (*srgb(col)[:3], 1); e.inputs[1].default_value = strength; nt.links.new(e.outputs[0], o.inputs[0]); m['afk_pro'] = 1
    return m
DIAL = CO + Vector((0, 2.9, 2.95)); DIAL_R = 0.62
def build_clock():
    """the clock over the scale: 16:37 (the check) to 16:44 (the note). The minutes light up as the hand passes them."""
    import bmesh
    e = empty('ck_root', DIAL); S['clock'] = e
    cyl('ck_rim', DIAL_R + 0.03, 0.09, (0, 0.05, 0), M['brass'], e, rot=(math.radians(90), 0, 0), verts=96)
    decal('ck_face', 2 * DIAL_R, 2 * DIAL_R, 'dial', e, (0, -0.002, 0), (math.radians(90), 0, 0), 0.42)
    M['ckhand'] = mat('ckhand', srgb('#141c24'), 0.4, 0.2); M['ckgold'] = glow_mat('ckgold', '#f6c419', 0.85)
    S['hands'] = []
    for nm, L, w, y in (('ck_h', 0.50, 0.050, -0.018), ('ck_m', 0.78, 0.034, -0.026)):
        h = empty(nm, (0, y, 0), e); box(nm + '_b', (w, 0.006, L * DIAL_R + 0.08), (0, 0, L * DIAL_R / 2 - 0.04), M['ckhand'], h, bevel=0.002); S['hands'].append(h)
    cyl('ck_cap', 0.035, 0.05, (0, -0.02, 0), M['brass'], e, rot=(math.radians(90), 0, 0), verts=32)
    S['wedge'] = []; n = 28; r = 0.80 * DIAL_R
    for i in range(n):                       # quarter-minute slices from 16:37 to 16:44
        a0, a1 = [math.radians(6 * (37 + 7 * k / n)) for k in (i, i + 1)]
        me = bpy.data.meshes.new('ck_w'); bm = bmesh.new()
        bm.faces.new([bm.verts.new(v) for v in ((0, 0, 0), (r * math.sin(a0), 0, r * math.cos(a0)), (r * math.sin(a1), 0, r * math.cos(a1)))])
        bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new('ck_w%d' % i, me)); o.data.materials.append(M['ckgold']); o.parent = e; o.location = (0, -0.009, 0)
        S['wedge'].append(o)

def pose_clock(u):
    """u 0 = 16:37, 1 = 16:44 (rotation about +y turns +z towards +x: clockwise for a camera on the -y side)"""
    m = 37 + 7 * u
    S['hands'][0].rotation_euler = (0, math.radians(30 * (4 + m / 60)), 0); S['hands'][1].rotation_euler = (0, math.radians(6 * m), 0)
    n = len(S['wedge'])
    for i, o in enumerate(S['wedge']): o.scale = (1, 1, 1) if u * n >= i + 0.999 else TINY

def look_hero(target):
    import look
    return look.hero_light(tuple(target), key=620, rim=700, side=1, name='st_hero')

def pose_scale(tilt):
    B = S['scale']; B['root'].location = B['o']; B['beam'].rotation_euler = (0, tilt, 0)
    for s, p in zip((-1, 1), B['pans']):
        end = B['beam'].location + Vector((s * B['half'] * math.cos(tilt), 0, -s * B['half'] * math.sin(tilt)))
        p.location = end - Vector((0, 0, B['hang']))

# ---------- helpers for the people ----------
H = human
R = R_
def park():
    for P in FIGS: P['root'].location = (0, 0, -100); P['root'].scale = (1, 1, 1); human.look(P, 0.0, 0.0); human.hide_head(P, False)
    for o in S.get('props', []): o.location = (0, 0, -100)
    if 'scale' in S: S['scale']['root'].location = (0, 0, -100)
def eye_of(P): return human.eye_world(P)
def gaze(P, t, pt, **kw): hface.life(P, t, look_at=Vector(pt), **kw)
GAP_Y = metro.PLAT_Y + 0.10                  # the platform edge: beyond it a foot lands on the train's floor
def floor_z(x, y): return 0.05 if y - RO.y > GAP_Y else 0.0

def walk_d(path, t, t0, speed):
    """the distance walked along lkit.walk's rounded path at t (same speed profile), for the mocap phase"""
    pts = lkit._rounded(tuple(tuple(p) for p in path))
    total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    acc = 0.5; T = total / speed; tt = clamp(t - t0, 0, T); ta = acc / speed * 2
    if T > 2 * ta:
        vc = total / (T - ta)
        if tt < ta: return 0.5 * (vc / ta) * tt * tt
        if tt > T - ta: return total - 0.5 * (vc / ta) * (T - tt) ** 2
        return vc * (tt - ta / 2)
    return total * eio(tt / T) if T > 0 else 0.0
def go(P, path, t, t0, speed, face0=None, arms='keep_r', gait='walk', d0=0.0, face=None):
    """walk or run P along path (lkit.walk's timing) with the mocap gait locked to the distance; feet on floor_z"""
    pts = [tuple(p) for p in path]
    loc, f_, bob, tilt, mv = walk(pts, t, t0, speed, face0)
    v = (walk_d(path, t + 0.04, t0, speed) - walk_d(path, t - 0.04, t0, speed)) / 0.08
    k = clamp(v / (0.75 if gait != 'run' else 2.0), 0.0, 1.0)
    l_ = Vector(loc); l_.z = 0.0
    human.pose(P, l_, f_ if face is None else face, t, walk_k=k, speed=speed, dist=d0 + walk_d(path, t, t0, speed), ground=floor_z, arms=arms, gait=gait)
    return l_, f_, k
def still(P, loc, face, t, arms='still', bend=0.0, dist=0.0, idle=None):
    l_ = Vector(loc); l_.z = 0.0
    human.pose(P, l_, face, t, 0.0, arms=arms, bend=bend, dist=dist, ground=floor_z, idle=idle)
def path_end(path, face0=None):
    """heading at the end of a path (what walk() returns once she stands)"""
    return walk([tuple(p) for p in path], 1e6, 0.0, 1.0, face0)[1]

CARD_UP = dict(aim=0.0, reach=0.6)           # the card in front of her, at the chest
def card(P, lift, **kw):
    with human.kept_grip(P, 'r', 'card'): human.hold_card(P, lift, **kw)
def soft_clip(name, new, sigma=1.6):
    """a copy of a gesture clip with the arm's directions evened out over a few frames: the raw hand shakes from frame to
    frame (3 deg, then 12), which showed as a hitch twice in every wave of the card"""
    mo = human.motion(name); F = mo['frames']; n = len(F); G = [dict(f) for f in F]
    for i in range(n):
        W = [(j, math.exp(-0.5 * ((j - i) / sigma) ** 2)) for j in range(max(0, i - 5), min(n, i + 6))]
        for key in F[0]:
            if key.split('_')[0] not in ('upperarm', 'lowerarm', 'hand', 'palm'): continue
            G[i][key] = list(sum((Vector(F[j][key]) * w for j, w in W), Vector((0, 0, 0))).normalized())
    human._MOTIONS[new] = dict(mo, frames=G); return new
WAVE_CLIP = soft_clip('mx_wave_b', 'mx_wave_b_soft')
WAVE_MID, WAVE_AMP, WAVE_S, WAVE_LIFT, WAVE_OUT = 21.0, 6.5, 1.0, 25, 20
def arm_state(P, side):
    """the arm as it stands (IK, wrist fix and clamp included), as plain joint turns"""
    bpy.context.view_layer.update(); pb = P['arm'].pose.bones
    return {b: P['arm'].convert_space(pose_bone=pb[b + side], matrix=pb[b + side].matrix, from_space='POSE', to_space='LOCAL') for b in ('clavicle_', 'upperarm_', 'lowerarm_', 'hand_')}
def arm_mix(P, side, a, b, u):
    """the arm between two solved states, joint by joint. Asking the IK for the halfway hand instead made the card hitch:
    the wrist ran into its limit on the way and swung over in one frame"""
    pb = P['arm'].pose.bones
    pb['lowerarm_' + side].constraints['IK'].influence = 0.0; pb['hand_' + side].constraints['Copy Rotation'].influence = 0.0
    for n in a:
        qa, qb = a[n].to_quaternion(), b[n].to_quaternion()
        if qa.dot(qb) < 0: qb.negate()
        pb[n + side].matrix_basis = Matrix.LocRotScale(a[n].translation.lerp(b[n].translation, u), qa.slerp(qb, u), None)
    bpy.context.view_layer.update()
def wave(P, t, k, t0=0.0, lift=0.3):
    """she waves the card down the train: a real wave (Mixamo) on the arm, the card kept in the same grip. k 0 = the
    card held in front of her, 1 = the wave"""
    if k <= 0.0: return card(P, lift, **CARD_UP)
    u = (WAVE_MID - WAVE_AMP * math.cos(2 * math.pi * (t - t0) / WAVE_S)) / 30.0     # to and fro inside the clip's raised part
    with human.kept_grip(P, 'r', 'card'):
        human.hold_card(P, lift, **CARD_UP)
        a = arm_state(P, 'r') if k < 1.0 else None
        kept_arm(P, 'r', ('wave',), 0.0, lambda: human.clip_arm(P, u, WAVE_CLIP, 'r', 1.0, 0.0, upright=0.6, lift=WAVE_LIFT, out=WAVE_OUT, fingers=False))
        if a: arm_mix(P, 'r', a, arm_state(P, 'r'), H._ss(k))
        H._grip_card(P, 'r', 'card'); H._fit(P, 'r', P['card'], 'show')

POVC = dict(lift=0.72, height=0.48, reach=1.0, aim=math.radians(-7))
def pov_card(P, t):
    """her own eyes: the card up in front of her, tilted so its light side shows, waved from side to side"""
    w = math.sin(2 * math.pi * t / WAVE_S)
    kept_arm(P, 'r', ('pov',), 0.0, lambda: card(P, POVC['lift'], aim=POVC['aim'], height=POVC['height'], reach=POVC['reach'],
         wave=(Vector((0, 0.045 * w, 0.02 * w * w * 0.4)), Matrix.Rotation(0.16 * w, 3, Vector((1, 0, 0))))))

# One arm answer per hold (arms.json, committed). Left alone, limits.fix_wrist searches again on every frame, and for a
# conductor who only breathes it hopped between two equally good elbows: the handheld jumped 13-20 px at 3.6, 6.5 and
# 6.8 s (motion check, 22 Dec 2026). The search runs once per hold (elbow turn, forearm roll, pull, spin); every frame
# then uses that answer, and the wrist is still clamped to its range.
_ARMF = os.path.join(HERE, 'arms.json'); ARMS = json.load(open(_ARMF)) if os.path.isfile(_ARMF) else {}
_ARM = [None]; _fix_searched = limits._fix
def _fix_kept(P, side, free, report):
    x = _ARM[0]
    if x is None: return _fix_searched(P, side, free, report)
    pb = P['arm'].pose.bones; hd = P['T']['hd_' + side]; el = P['T']['el_' + side]; sh = P['rest']['upperarm_' + side].copy(); wr = hd.location.copy()
    q = pb['lowerarm_' + side].rotation_quaternion
    P['_jl'] = dict(probe=(P.get('_jl') or {}).get('probe'), sh=sh, e0=el.location.copy(), axis=(wr - sh).normalized(), w0=wr, r0=hd.rotation_euler.to_matrix(),
                    roll0=math.degrees(2.0 * math.atan2(q.y, q.w)) if abs(q.y) > 1e-6 else 0.0,
                    free=(Vector(free[0]).normalized(), Vector(free[1]), free[2]) if free else None, soft=0.0)
    limits._apply(P, side, tuple(x))
    for _ in range(2):
        q = limits._clamped_dev(P, side)
        if q is None: break
        limits._set_hand_world(P, side, q); limits._upd(P)
limits._fix = _fix_kept
def kept_arm(P, side, tags, k, hold):
    """run hold() with the stored arm answer: tags = (rest,) or (rest, raised), blended by k. A tag that is not on file
    is searched once, at its own end of k, and written (AFK_GRIP_SAVE=0: not written)"""
    names = ['%s %s %s' % (P['root'].name, side, n) for n in tags]; at = names[0] if k <= 0.0 else names[-1] if k >= 1.0 else None
    if at and at not in ARMS:
        P.get('wrist_fix', {}).pop(side, None); hold(); ARMS[at] = list(P.get('wrist_fix', {}).get(side, (0.0,) * 4)[:4])
        if os.environ.get('AFK_GRIP_SAVE') != '0': json.dump(ARMS, open(_ARMF, 'w'), indent=0, sort_keys=True)
    if any(n not in ARMS for n in names): return hold()
    a, b = ARMS[names[0]], ARMS[names[-1]]; u = H._ss(max(0.0, min(1.0, k))); _ARM[0] = [p + (q - p) * u for p, q in zip(a, b)]
    try: hold()
    finally: _ARM[0] = None

def con_hold(con, raise_=0.0, whistle_k=0.0):
    """the conductor: handheld in the right hand, whistle in the left fist (arms 'keep' first)"""
    with human.kept_grip(con, 'r', 'scanner'): kept_arm(con, 'r', ('scanner',), 0.0, lambda: human.hold_scanner(con, raise_))
    con_whistle(con, whistle_k); show(S['hscr'], 'hand.idle')      # nobody has been checked yet: no result on the screen
def con_whistle(con, k):
    with human.kept_grip(con, 'l', 'whistle'): kept_arm(con, 'l', ('whistle down', 'whistle up'), k, lambda: human.whistle(con, k))
def con_read(con):
    """the conductor reads the handheld, the whistle fist hangs"""
    with human.kept_grip(con, 'r', 'read'): kept_arm(con, 'r', ('read',), 0.0, lambda: human.read_scanner(con, 1.0))
    con_whistle(con, 0.0)
def whistle_k(t, w):
    return eio(rm(t, w - 1.0, w - 0.35)) * (1 - eio(rm(t, w + 0.75, w + 1.25)))
# How she holds the card to the reader (Mads 23 Dec 2026 on the kit's test clip: "the hand turns outward, while it should be
# more inward"): the hand on the right of the ring with the palm in, the card pinched at its short end and pointing in over
# the ring. Same hold as the kit's hands.edge_grip / tap_reader (PR 88); the numbers are fixed here, nothing is searched.
EDGE_F = {'index': (54, 26, 12), 'middle': (57, 29, 13), 'ring': (65, 34, 15), 'pinky': (69, 40, 19)}
EDGE_T = dict(swing=15.0, flat=10.0, j2=0.0, j3=0.0); EDGE_OVER = 0.016; EDGE_OPEN, EDGE_BACK = 0.0, 15.0
TAP_TILT, TAP_TIP, TAP_OFF = -65.0, -29.0, 0.031      # the free end up and in; leaned to the glass, so the fingers clear it; card centre off the ring
CARRY = dict(at=(0.27, -0.17, 0.09), x=(0.45, 0.80, -0.10), z=(0.75, -0.45, -0.35))     # before and after: carried at the waist (from the hip line)
def edge_pinch(P, side='r', name='card'):
    """the card by its short end between the thumb (behind) and the finger pads (in front), knuckles bent"""
    keep = P.setdefault('_edge', {}); pb = P['arm'].pose.bones; c = P[name]; s_ = '_' + side
    if side not in keep:
        was = c.matrix_basis.copy(); old = H.ALIVE
        def put(open_, back):
            H.ALIVE = 0.0
            for f, v in EDGE_F.items():
                for j, a in zip((1, 2, 3), (v[0] - open_, v[1], v[2])): H._curl(P, '%s_0%d%s' % (f, j, s_), math.radians(a), side)
            H._thumb_set(P, side, dict(EDGE_T, flat=EDGE_T['flat'] - back)); H.ALIVE = old; bpy.context.view_layer.update()
        put(0.0, 0.0)
        Hi = pb['hand' + s_].matrix.inverted(); L = pb['hand' + s_].length
        F_ = Hi @ ((pb['index_03' + s_].tail + pb['middle_03' + s_].tail) * 0.5); T_ = Hi @ pb['thumb_03' + s_].tail
        n = (F_ - T_).normalized(); z = Vector((0, 0, 1)); x = (z - n * z.dot(n)).normalized()
        c.location = (F_ + T_) * 0.5 + x * (H.CARD[0] / 2 - EDGE_OVER) - Vector((0, L, 0)); c.rotation_euler = Matrix((x, n.cross(x), n)).transposed().to_euler()
        put(EDGE_OPEN, EDGE_BACK)                          # the skin just off the card on both sides
        keep[side] = ({b.name: b.matrix_basis.to_quaternion() for b in pb['hand' + s_].children_recursive}, c.matrix_basis.copy(), was)
    q, m, _ = keep[side]; c.matrix_basis = m.copy()
    for b, v in q.items(): pb[b].rotation_mode = 'QUATERNION'; pb[b].rotation_quaternion = v.copy()
    P.setdefault('held', {})[side] = ([c], 'pinch')
def edge_off(P, side='r', name='card'):
    """the other shots: the card back where it lies in her hand"""
    if side in P.get('_edge', {}): P[name].matrix_basis = P['_edge'][side][2].copy()
def tap_flat(P, reader, normal, k=1.0, side='r', name='card'):
    """k 0 = carried at the waist, 1 = the card over the ring; measured from the reader's own face, wherever she stands"""
    rest = P['rest']; sg = 1 if side == 'l' else -1; bi = H._body_mw(P).inverted(); edge_pinch(P, side, name)
    rb = bi @ Vector(reader); n = (bi.to_3x3() @ Vector(normal)).normalized(); up = (Vector((0, 0, 1)) - n * n.z).normalized()
    fr = lambda x, z: Matrix((x, z.cross(x), z)).transposed()
    t = up.cross(n) * sg; a = math.radians(TAP_TILT)       # along the glass towards her own middle: the hand stays on its own side
    x = (t * math.cos(a) - up * math.sin(a) + n * math.sin(math.radians(TAP_TIP))).normalized(); R1 = fr(x, -(n - x * n.dot(x)).normalized()); C1 = rb + n * TAP_OFF
    x = Vector(CARRY['x']).normalized(); z = Vector(CARRY['z']); R0 = fr(x, (z - x * z.dot(x)).normalized()); C0 = Vector(CARRY['at']) + Vector((0, 0, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z)))
    co = H._card_off(P, name); r0, r1 = H._hand_r(P, name, R0), H._hand_r(P, name, R1); u = min(max(k, 0.0), 1.0); r3 = H._mix_r(r0, r1, u)      # k is eased already
    C_ = C0.lerp(C1, u) + n * 0.05 * math.sin(math.pi * u); sh = H._torso(P, rest['upperarm_' + side])
    def hold():
        H._arm_to(P, side, C_ - r3 @ co, r3, Vector((-0.30, sg * 0.25, sh.z - 0.55)), free=(r3 @ Vector((0, 0, 1)), C_, 0.0)); edge_pinch(P, side, name)
    kept_arm(P, side, ('carry', 'tap'), k, hold)
    return (rb - sh).length

def doors(T, t, opened=1.0, shut_at=None, keep=None, shut_keep=None):
    """the train's doors: all open by `opened`; from shut_at every pair but `keep` (a door's x) closes in 0.6 s"""
    pose_train(T, 0.0, opened)
    for (l, r, cx) in T['doors']:
        s_ = shut_keep if keep is not None and abs(cx - keep) < 0.1 else shut_at
        if s_ is None: continue
        d = opened * (1 - eio(rm(t, s_, s_ + 0.6))); l.location.x = cx - 0.33 - d * 0.62; r.location.x = cx + 0.33 + d * 0.62

# ---------- the scenes ----------
FACE_CON = math.radians(180 - 5)             # on the platform she faces the conductor down the train
FACE_HER = math.radians(-5)                  # ... and the conductor faces her
def conductor(t, w, look_k=1.0):
    con = S['con']; cp = R(*CON_AT)
    human.pose(con, Vector(cp), FACE_HER, t, 0.0, arms='keep'); con_hold(con, 0.0, whistle_k(t, w))
def waiting(t, skip=()):
    for i, w_ in enumerate(S['wait']):
        if i in skip: continue
        human.pose(w_, R(HER_DOOR - 17.0 - 3.4 * i, -4.3 + 0.3 * i), math.radians(80 + 15 * i), t, 0.0)
        gaze(w_, t, R(HER_DOOR - 12.0, 0, 1.5))

# lines 1-3: the moment. She is out on the platform with the card, the conductor whistles; then the camera goes past her
# to the conductor ("fordi du troede, kontrolløren sagde ja": the overlay's "Ja?" bubble hangs over the conductor)
def s_open(t, rid):
    her = S['her']; doors(S['rail']['train'], t)
    human.pose(her, R(*WAVE_AT), FACE_CON, t, 0.0, arms='keep_r')
    k = 1 - eio(rm(t, C['round'] - 0.2, C['round'] + 0.9))      # she lowers the card and waits for an answer
    wave(her, t, k, lift=0.45)
    conductor(t, C['openWhistle'])

# line 4: later, inside the closed train: the conductor's handheld, NOTAT kl. 16:44 (nobody else in the picture)
CON_IN = (CON_DOOR + 0.1, -(metro.CAR_W / 2) + 1.02); FACE_IN = FACE_PLAT + math.radians(8)
def con_reads(t, key):
    con = S['con']; human.pose(con, R(CON_IN[0], CON_IN[1], 0.05), FACE_IN, t, 0.0, arms='keep', idle=0.3)
    con_read(con); show(S['hscr'], key); human.hide_head(con, True)
def s_note(t, rid):
    doors(S['rail']['train'], t, 0.0); con_reads(t, 'hand.note')

# lines 5-9: the start of the day, told in order in one camera move along the train
P_IN = [R(4.9, -3.9), R(3.55, -2.5), R(HER_DOOR, VEST_Y)]; V_IN = 1.35
T_IN = C['stepIn'] - 2.15                    # she is already walking when the rewind lands
P_OUT = [R(HER_DOOR, VEST_Y), R(3.15, -2.15), R(*WAVE_AT)]; V_OUT = 2.6; T_OUT = C['hopOut'] - 0.12
# her complaint: "ser jeg hun står i toget. Alle døre er lukkede på nær hvor hun står": the conductor gets on after the shout and
# turns round in the one open door, and that is the door she runs to (Mads 22 Dec: she ran towards the wrong door, when the
# conductor stood on the platform beside it). She stands at the far side of the opening, where the camera sees her and there
# is room to get past.
P_CON = [R(*CON_AT), R(CON_DOOR - 0.20, -2.0), R(CON_DOOR - 0.10, -1.45), R(CON_DOOR - 0.27, -(metro.CAR_W / 2) + 0.42)]; T_CON = C['shout'] + 0.35; V_CON = 1.4; FACE_DOOR = math.radians(-42)
SCAN_AT = (CON_IN[0] + 0.86 * math.cos(FACE_IN), CON_IN[1] + 0.86 * math.sin(FACE_IN))
P_RUN = [R(*WAVE_AT), R(-2.45, -2.4), R(SCAN_AT[0], -1.72), R(*SCAN_AT)]; T_RUN = C['run']; V_RUN = 3.05
def con_boards(t):
    """the conductor's walk from the platform into her door, and the turn towards the platform on the last steps"""
    con = S['con']; T_end = T_CON + walk_d(P_CON, 1e6, T_CON, V_CON) / V_CON; fe = path_end(P_CON, FACE_HER); u = eio(rm(t, T_end - 0.35, T_end + 0.4))
    out = fe - ((fe - FACE_DOOR) % (2 * math.pi))              # over her right shoulder, towards the passenger
    go(con, P_CON, t, T_CON, V_CON, FACE_HER, arms='keep', d0=0.35, face=None if t < T_end - 0.35 else lerp(fe, out, u))   # d0: the step where the walk starts at standing height (0 made her dip and bounce)
    con_hold(con, 0.0, whistle_k(t, C['whistle']))
FACE_LOOK = FACE_PLAT + math.radians(-20)    # in the doorway, looking out at the reader
def s_board(t, rid):
    her = S['her']; doors(S['rail']['train'], t, 1.0, shut_at=C['doorsClose'], keep=CON_DOOR)
    d1 = walk_d(P_IN, 1e6, T_IN, V_IN); f1 = path_end(P_IN)
    if t < C['startle']:
        go(her, P_IN, t, T_IN, V_IN); card(her, 0.12, **CARD_UP)
    elif t < T_OUT:                          # she stops, turns round in the doorway, the card comes up
        f = f1 + ((FACE_LOOK - f1) % (2 * math.pi)) * eio(rm(t, C['startle'], C['startle'] + 0.8))
        still(her, R(HER_DOOR, VEST_Y), f, t, 'keep_r', dist=d1)
        card(her, lerp(0.12, 0.5, eio(rm(t, C['startle'] + 0.3, C['cardUp'] + 0.25))), **CARD_UP)
    elif t < C['run']:                       # out again, a few quick steps along the train, and she waves the card
        f0 = FACE_LOOK; L = walk_d(P_OUT, 1e6, T_OUT, V_OUT); T_arr = T_OUT + L / V_OUT
        fe = path_end(P_OUT, f0)
        if t < T_arr: go(her, P_OUT, t, T_OUT, V_OUT, f0, gait='walk', d0=d1)
        else: still(her, R(*WAVE_AT), smooth_angle(fe, FACE_CON, eio(rm(t, T_arr, T_arr + 0.35))), t, 'keep_r', dist=d1 + L)
        wave(her, t, eio(rm(t, C['wave'] - 0.1, C['wave'] + 0.45)) * (1 - eio(rm(t, C['run'] - 0.5, C['run'] - 0.02))), t0=C['wave'] - 0.1,
             lift=lerp(0.5, 0.3, eio(rm(t, T_OUT, T_OUT + 0.4))))
    else:                                    # she runs to the conductor's door and jumps on
        go(her, P_RUN, t, T_RUN, V_RUN, FACE_CON, gait='run'); card(her, 0.3, **CARD_UP)
    con_boards(t)

# line 9 -> 10: the doors are shut; the same handheld at the check: IKKE CHECKET IND kl. 16:37, her behind it
def s_scan(t, rid):
    doors(S['rail']['train'], t, 0.0); con_reads(t, 'hand.scan'); her = S['her']
    fv = Vector((math.cos(FACE_IN), math.sin(FACE_IN), 0)); hp = R(CON_IN[0], CON_IN[1]) + fv * 0.86
    human.pose(her, Vector((hp.x, hp.y, 0.05)), FACE_IN + math.pi, t, 0.0, arms='keep_r', idle=0.3)
    card(her, 0.0)

# line 10: the dark desk: the reminder in her digital post (850 kr.), and her complaint lands beside it
def s_desk(t, rid):
    dp = S['dphone']; dp.location = DO + Vector((-0.17, 0.03, 0.016)); dp.rotation_euler = (0, math.radians(90), math.radians(90 + 6))
    show(S['dscreen'], 'phone.reminder')
    L0 = C['letter'] - 0.34; lt = S['letter']
    loc, rot, u = drop(t, L0, DO + Vector((0.62, 0.38, 0.75)), DO + Vector((0.235, -0.02, 0.004)), rot_air=(0.35, -0.45, -0.7), rot_land=(0, 0, -0.07), dur=0.34)
    lt.location = loc if t >= L0 - 0.4 else (0, 0, -100); lt.rotation_euler = rot

# line 11, the split: the same seconds, two points of view (Mads 10 Dec). Her version above (her eyes: the card up, the
# conductor whistling); the note's version below (the conductor's eyes: NOTAT on the handheld, and in her door she
# leans out and then goes in)
NOTE_AT = (-0.35, -2.12); NOTE_FACE = math.radians(4)
def s_split(t, rid):
    her, con = S['her'], S['con']; doors(S['rail']['train'], t)
    if rid == 'split.her':
        human.pose(her, R(*WAVE_AT), FACE_CON, t, 0.0, arms='keep_r', idle=0.4); pov_card(her, t); human.hide_head(her, True)
        cp = R(*CON_AT); human.pose(con, Vector(cp), FACE_HER, t, 0.0, arms='keep'); con_hold(con, 0.0, 1.0)
        return
    k = max(0.02, 1 - eio(rm(t, C['goIn'] - 0.15, C['goIn'] + 0.45))); lean = 0.48   # spine_01 stays inside its 30 deg (limits.check); never quite 0: letting go of the frame snapped the fingers of her left hand two frames before the cut
    y = -(metro.CAR_W / 2) + 0.03 + 0.5 * (1 - k)          # leaning out of the door, then back in
    human.pose(her, R(HER_DOOR + 0.05, y, 0.05), FACE_PLAT + math.radians(-25), t, 0.0, arms='keep', bend=lean * k)
    human.hand_on(her, 'l', R(HER_DOOR + 0.60, -(metro.CAR_W / 2) + 0.04, 1.3), (-1, 0, 0), along=(0, 0, 1), k=k)
    human.look(her, -0.25 * lean * k, math.radians(-40) * k); card(her, 0.0)
    human.pose(con, R(*NOTE_AT), NOTE_FACE, t, 0.0, arms='keep', idle=0.3)
    con_read(con); show(S['hscr'], 'hand.note'); human.hide_head(con, True)

# lines 12-14: the dark stage: the clock runs from the check to the note, then her word against the note; it tips
def s_scale(t, rid):
    pose_clock(eio(rm(t, C['sweep'], C['sweepEnd'])))
    tip = eo(rm(t, C['tip'], C['tip'] + 0.6)); over = 0.05 * math.exp(-(t - C['tip'] - 0.5) * 4) * math.sin((t - C['tip'] - 0.5) * 9) if t > C['tip'] + 0.5 else 0.0
    pose_scale(lerp(0.0, math.radians(15), tip) + 0.014 * math.sin(t * 2.0) * (1 - tip) + over)
    mini = S['scale']['mini']
    human.pose(mini, Vector((-0.02, 0, 0.018)), math.radians(-90 + 12), t, 0.0, vis=0.41, arms='still')

# lines 15-16: another day. She stays out and lets the train go, checks in at the pole; somebody comes running
P_LATE = [R(-7.2, -3.7), R(-1.5, -3.2), R(2.35, -2.55)]; V_LATE = 3.2
def s_next(t, rid):
    her = S['her']; T = S['rail']['train']; doors(T, t, 0.0)
    T['root'].location = RO + Vector((0.95 * max(0.0, t - C['depart']) ** 2, 0, 0))
    tap = eio(rm(t, C['tapOk'] - 0.85, C['tapOk'] - 0.05)) * (1 - eio(rm(t, C['tapOk'] + 0.55, C['tapOk'] + 1.3)))
    turn = eio(rm(t, C['late'] - 0.5, C['late'] + 0.3))         # then she turns to whoever comes running
    human.pose(her, R(*TAP_AT), FACE_TRAIN + math.radians(38) * turn, t, 0.0, arms='keep_r', bend=0.06, idle=1 - tap)
    ok = t >= C['tapOk']
    props.state(S['reader'], 'in' if ok and t < C['tapOk'] + 2.2 else 'idle', eo(rm(t, C['tapOk'], C['tapOk'] + 0.15)) * (1 - rm(t, C['tapOk'] + 1.4, C['tapOk'] + 2.0)))
    LOG['tap_dist'] = round(tap_flat(her, props.tap(S['reader']), reader_normal(), tap), 3)
    late = S['wait'][0]; t0 = C['late'] - 1.35
    go(late, P_LATE, t, t0, V_LATE, math.radians(5), arms='swing', gait='run')
def reader_normal():
    bpy.context.view_layer.update()
    return (S['reader']['tap'].matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()      # the head leans back 22 deg: its own face, not the post's

SCENES = dict(open=s_open, note=s_note, board=s_board, scan=s_scan, complaint=s_desk, split=s_split, scale=s_scale, next=s_next)

def eyes(sid, rid, t):
    """after the bodies: the eyes (and the heads that follow them) go to what matters in the beat"""
    bpy.context.view_layer.update(); her, con = S['her'], S['con']
    if sid in ('open', 'board') or rid == 'split.her':
        ce = eye_of(con); he = eye_of(her)
        if sid == 'board' and t < T_OUT: tg = props.tap(S['reader']) if t > C['startle'] + 0.45 else R(HER_DOOR, 1.0, 1.4)
        else: tg = ce
        if rid != 'split.her': gaze(her, t, tg, blinks=(C['startle'],) if sid == 'board' else ())
        gaze(con, t, he)
        waiting(t)
    elif sid == 'scan': gaze(her, t, S['hscr'].matrix_world.translation if t < C['scanBeep'] + 0.25 else eye_of(con))
    elif rid == 'split.note': gaze(her, t, eye_of(con)); 
    elif sid == 'scale': gaze(S['scale']['mini'], t, CO + Vector((0.3, -3.5, 1.2)))
    elif sid == 'next':
        late = S['wait'][0]
        gaze(her, t, props.tap(S['reader']) if t < C['tapOk'] + 0.9 else eye_of(late)); gaze(late, t, R(14.0, 0, 1.6))
        waiting(t, skip=(0,))

# ---------- the camera (cam.py): one entry per shot; the same place is one eased move, never a cut ----------
class keyed(cam.Preset):
    """one flowing move through several framings: a smooth curve through keys (time, F), so the camera follows the
    story along the train without ever stopping dead (and without a cut inside the place)"""
    kind, move = 'path', True
    def __init__(self, *keys, rest=False):
        self.T = [k[0] for k in keys]; self.K = [k[1] for k in keys]
        import numpy as np
        self.X = np.array([[*f.loc, *f.tgt, f.lens, f.fstop, *f.focus, f.shake] for f in self.K]); n = len(self.T)
        T = np.array(self.T); D = (self.X[1:] - self.X[:-1]) / (T[1:] - T[:-1])[:, None]; self.V = np.zeros_like(self.X)
        for i in range(1, n - 1):               # time-weighted slope, so uneven key times stay smooth
            h0, h1 = T[i] - T[i - 1], T[i + 1] - T[i]; self.V[i] = (h1 * D[i - 1] + h0 * D[i]) / (h0 + h1)
        self.rest = rest
        if not rest: self.V[0] = D[0]; self.V[-1] = D[-1]           # rest: starts from and settles into a hold
    def __call__(self, t, a, b):
        TT = t; t = min(max(t, self.T[0]), self.T[-1]); i = 0
        while i < len(self.T) - 2 and t > self.T[i + 1]: i += 1
        h = self.T[i + 1] - self.T[i]; u = (t - self.T[i]) / h
        x = ((1 + 2 * u) * (1 - u) ** 2 * self.X[i] + u * (1 - u) ** 2 * h * self.V[i] + u * u * (3 - 2 * u) * self.X[i + 1] + u * u * (u - 1) * h * self.V[i + 1])
        return cam.F(x[0:3] + (cam.drift(TT, 1.0, 0.004) if self.rest else 0), x[3:6], x[6], x[7], x[8:11], x[11])

F = cam.F
def Q(x, y, z=0.0): return (RO.x + x, RO.y + y, RO.z + z)
def QC(x, y, z=0.0): return (CO.x + x, CO.y + y, CO.z + z)
def QD(x, y, z=0.0): return (DO.x + x, DO.y + y, DO.z + z)
HEAD_W = Q(WAVE_AT[0], WAVE_AT[1], 1.55); HEAD_C = Q(CON_AT[0], CON_AT[1], 1.5)
F_OPEN_A = F(Q(2.32, -2.30, 1.95), Q(-4.32, -1.65, 1.1), 45, 2.2, HEAD_C, 0.15)     # over her shoulder, the conductor whistling
F_OPEN_M = F(Q(0.75, -3.35, 1.80), Q(-4.35, -1.9, 1.35), 40, 2.4, HEAD_C, 0.15)     # past her left shoulder
F_OPEN_B = F(Q(-1.65, -3.0, 1.58), Q(-4.35, -1.93, 1.52), 35, 2.6, HEAD_C, 0.15)     # the conductor alone, room for "Ja?" above
SCR = Vector((-3.206, -0.698, 1.412)); SCR_N = Vector((-0.216, 0.715, 0.665))         # the handheld's screen while the conductor reads it (R25_PROBE)
def pov(d, elev, lens, fs, az=-90 + 8, off=0.0):
    """a camera d metres off that screen, straight in front of it, aimed elev degrees up/down"""
    p = SCR + SCR_N * d; a, e = math.radians(az), math.radians(elev)
    q = p + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    return F(Q(*p), Q(*q), lens, fs, Q(*SCR), 0.06)
F_NOTE_A = pov(0.36, -40, 46, 4.0, az=-75); F_NOTE_W = pov(0.38, -20, 50, 4.0, az=-90 + 70)
F_SCAN_A = pov(0.33, -34, 32, 4.0, az=-78); F_SCAN_B = pov(0.31, -34.5, 32, 4.0, az=-78)
F_HALF_HER = F(Q(0.50, -2.44, 1.46), Q(-4.30, -1.75, 1.28), 34, 8.0, HEAD_C, 0.06)
F_HALF_NOTE = F(Q(-0.25, -1.98, 1.42), Q(3.65, -2.15, 0.70), 35, 16.0, Q(0.6, -1.95, 1.3), 0.06)
F_DESK_A = F(QD(-0.165, -0.33, 0.56), QD(-0.165, 0.02, 0.0), 40, 4.0, QD(-0.165, 0.02, 0.016), 0.08)
F_DESK_B = F(QD(0.085, -0.84, 1.50), QD(0.085, -0.03, 0.0), 39, 5.6, QD(0.08, 0.0, 0.01), 0.08)
F_DIAL = F(QC(0.0, -0.1, 2.85), tuple(DIAL), 38, 4.0, tuple(DIAL), 0.08)
F_SCALE = F(QC(0.0, -2.45, 1.45), QC(0, 1.2, 1.30), 38, 5.6, QC(0, 1.15, 1.2), 0.08)
F_NEXT_A = F(Q(READER[0] + 2.3, READER[1] - 2.1, 1.5), Q(READER[0] - 0.55, READER[1] - 0.2, 1.15), 30, 3.2, Q(READER[0], TAP_AT[1], 1.3), 0.15)
F_NEXT_B = F(Q(READER[0] + 2.9, READER[1] - 2.6, 1.6), Q(READER[0] - 1.4, READER[1] - 0.1, 2.02), 28, 4.0, Q(READER[0], TAP_AT[1], 1.3), 0.15)
def K(t, loc, tgt, lens, foc, fs=3.2): return (t, F(Q(*loc), Q(*tgt), lens, fs, Q(*foc), 0.15))
T0 = {s_: a_ for s_, (a_, b_) in SH.items()}; T1 = {s_: b_ for s_, (a_, b_) in SH.items()}
BOARD = keyed(
    K(T0['board'], (7.3, -4.9, 1.75), (3.5, -2.3, 1.15), 30, (4.2, -3.1, 1.3)),
    K(C['stepIn'] + 0.3, (6.7, -4.65, 1.6), (3.7, -1.5, 1.2), 30, (3.4, -1.0, 1.4)),
    K(C['cardUp'] + 0.3, (6.05, -4.25, 1.42), (4.0, -1.25, 1.22), 31, (3.4, -0.7, 1.4)),
    K(C['hopOut'] - 0.35, (6.0, -4.3, 1.42), (4.0, -1.35, 1.2), 31, (3.4, -0.7, 1.4)),
    K(C['hopOut'] + 0.35, (5.35, -4.15, 1.5), (2.7, -1.75, 1.2), 31, (2.9, -1.6, 1.4)),
    K(C['wave'] + 0.5, (4.0, -3.9, 1.7), (-0.2, -2.25, 1.2), 33, (0.6, -2.45, 1.5)),
    K(C['whistle'] + 0.1, (3.0, -3.35, 1.88), (-2.6, -2.05, 1.15), 40, (-4.35, -2.0, 1.4)),
    K(C['run'] - 0.1, (2.65, -3.2, 1.86), (-3.0, -2.0, 1.12), 41, (-4.2, -2.0, 1.4)),
    K(C['jump'] - 0.25, (1.1, -3.5, 1.65), (-3.0, -1.9, 1.12), 36, (-2.6, -2.2, 1.3)),
    K(T1['board'], (0.1, -3.6, 1.55), (-3.3, -1.5, 1.12), 35, (-3.4, -1.1, 1.3)))
OPEN = keyed((C['round'], F_OPEN_A), (C['round'] + 1.15, F_OPEN_M), (C['bubble'] + 0.1, F_OPEN_B), rest=True)
def segs(half='split.her'):
    S_ = lambda sid, body, **kw: cam.seg(kw.pop('place', 'halt'), T0[sid], T1[sid], body, name=sid, **kw)
    return [
        S_('open', OPEN),
        S_('note', cam.whip(F_NOTE_A, F_NOTE_W, at=C['rewind'] - 0.02 - T0['note'], dur=0.26), place='vestibule'),
        S_('board', BOARD, enter=None),
        S_('scan', cam.push(F_SCAN_A, F_SCAN_B), place='vestibule'),
        S_('complaint', cam.pull(F_DESK_A, F_DESK_B, t0=0.12, t1=C['letter'] + 0.35 - T0['complaint']), place='desk'),
        S_('split', cam.hold(F_HALF_HER if half == 'split.her' else F_HALF_NOTE, amp=0.004), place='split'),
        S_('scale', cam.handover(F_DIAL, F_SCALE, t0=C['sweepEnd'] - 0.05 - T0['scale'], t1=C['ord'] + 0.45 - T0['scale']), place='stage'),
        S_('next', cam.pull(F_NEXT_A, F_NEXT_B, t0=C['tapOk'] + 0.8 - T0['next'], t1=C['late'] + 0.2 - T0['next'])),
    ]
CAMS = segs(); CAMS_NOTE = segs('split.note')

# ---------- one frame ----------
CHECK = bool(os.environ.get('R25_HCHECK'))      # stills: log hand and joint findings (`-- check` runs them itself, see below)
INSIDE_EV = float(os.environ.get('R25_EV', '-1.3'))
_LAST = [None, -9.0]
def pose(scene, *args):
    t = scene.frame_current_final / FPS
    rid = CUR['id'] or kit.shot_at(TL['shot_list'], t)[0]
    if rid == 'split': rid = 'split.her'
    sid = RENDERS[rid][0]
    kind = 'dark' if sid in ('complaint', 'scale') else 'rail'
    park(); env(kind); sky(kind)
    if sid != 'next': edge_off(S['her'])
    if sid in ('note', 'scan'): bpy.context.scene.view_settings.exposure += INSIDE_EV      # the light vestibule washed the screen and the skin out
    # the hands are solved from where the arms stand now, so the first frame of a shot (or after a restart) needs a second
    # pass: with one pass the handheld and her card jumped 25-29 px between the first two frames of note and scan
    if _LAST[0] != rid or abs(t - _LAST[1]) > 1.5 / FPS: SCENES[sid](t, rid); bpy.context.view_layer.update(); SCENES[sid](t, rid); bpy.context.view_layer.update()
    _LAST[:] = [rid, t]
    SCENES[sid](t, rid); eyes(sid, rid, t)
    loc, tgt, lens, fs, foc, shk = cam.at(CAMS_NOTE if rid == 'split.note' else CAMS, t)
    if os.environ.get('R25_CAM'):              # layout tests only: "x,y,z,tx,ty,tz,lens"
        v = [float(x) for x in os.environ['R25_CAM'].split(',')]; loc, tgt, lens, fs, foc, shk = tuple(v[:3]), tuple(v[3:6]), v[6], 16.0, tuple(v[3:6]), 0.0
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk)
    if os.environ.get('R25_PROBE'): probe(rid, t)
    if CHECK: checks(rid, t)

def probe(rid, t):
    """layout tool: where the eyes, the handheld's screen and the card are, for the point-of-view cameras"""
    bpy.context.view_layer.update(); m = S['hscr'].matrix_world
    out = {'con_eye': eye_of(S['con']), 'her_eye': eye_of(S['her']), 'scr': m.translation, 'scr_n': m.to_3x3().col[2].normalized(), 'scr_up': m.to_3x3().col[1].normalized(), 'card': S['card'].matrix_world.translation}
    print('PROBE', rid, round(t, 2), {k: [round(v - (RO[i] if len(k) and not k.startswith('scr_') else 0), 3) for i, v in enumerate(x)] for k, x in out.items()}, flush=True)

def checks(rid, t):
    """the kit's checks for every posed figure: skin through held props, joints past their range. `-- check` stops on a hit"""
    bpy.context.view_layer.update(); hc = LOG.setdefault('hcheck', {})
    for P in FIGS + ([S['scale']['mini']] if 'scale' in S else []):
        if P['root'].matrix_world.translation.z < -50: continue
        r = human.hand_check(P) if P.get('held') else {'hits': 0}; LOG['hands_checked'] = LOG.get('hands_checked', 0) + (len(P['held']) if P.get('held') else 0); lc = limits.check(P); nm = P['root'].name
        if 'check' in kit.argv:                    # hands_checked in the log says how many holds were really measured
            if r['hits']: raise RuntimeError('HAND %s holds through %s' % (nm, ', '.join(sorted(k for k, v in r['per'].items() if v))))
            if lc['over']: raise RuntimeError('JOINT %s past range: %s' % (nm, ', '.join(sorted(lc['joints']))))
            bad = {k: n for k, n in body_checks.layer_poke(P, bpy.context.scene.camera).items() if n >= 3}       # 1 or 2 points are a pinprick
            if bad: raise RuntimeError('CLOTHES %s through the layer over it: %s' % (nm, bad))
        elif r['hits'] or lc['over']: hc['%s@%.2f %s' % (rid, t, nm)] = [r['hits'], sorted(lc['joints']) if lc['over'] else 0]

if 'check' in kit.argv: lkit.FRAME_CHECKS.append(checks)      # after every posed OR replayed frame

def pins():
    """where the conductor's head is on screen, frame by frame, for the overlay's bubbles (remotion/src/pins.json)"""
    import numpy as np
    def at(f, p, w, h):
        fwd = f.tgt - f.loc; fwd /= np.linalg.norm(fwd); right = np.cross(fwd, (0, 0, 1)); right /= np.linalg.norm(right); up = np.cross(right, fwd)
        d = np.array(p) - f.loc; z = d @ fwd
        if z < 0.05: return None
        k = max(w, h) * f.lens / 36.0 / z          # the 36 mm sensor spans the longer side
        return [round(float(w / 2 + (d @ right) * k), 1), round(float(h / 2 - (d @ up) * k), 1)]
    con = Q(CON_AT[0] + 0.1, CON_AT[1], 1.74); her = Q(HER_DOOR - 0.10, -1.62, 1.50); out = {}
    for sid, cams, p, w, h in (('open', CAMS, con, 1080, 1920), ('board', CAMS, con, 1080, 1920), ('split.her', CAMS, con, 1080, 960), ('split.note', CAMS_NOTE, her, 1080, 960)):
        a, b = SH[sid.split('.')[0]]
        out[sid] = [at(cam.seg_at(cams, f / FPS)(f / FPS), p, w, h) for f in range(int(round(a * FPS)), int(round(b * FPS)))]
    a, b = SH['board']; F0 = int(round(a * FPS))            # in this shot the conductor walks to her door after the shout: her head takes the bubble along
    for f in range(F0, int(round(b * FPS))):
        t = f / FPS
        if t <= T_CON: continue
        l_ = walk([tuple(q) for q in P_CON], t, T_CON, V_CON, FACE_HER)[0]
        out['board'][f - F0] = at(cam.seg_at(CAMS, t)(t), (l_[0] + 0.05, l_[1], RO.z + 1.74 + floor_z(l_[0], l_[1])), 1080, 1920)
    json.dump(out, open(os.path.join(HERE, '..', 'remotion', 'src', 'pins.json'), 'w'))
    print('PINS', {k: (len(v), v[0], v[-1]) for k, v in out.items()})

if 'pins' in kit.argv: pins()
elif 'camcheck' in kit.argv:
    print(cam.check(CAMS)); print(cam.check(CAMS_NOTE).splitlines()[5])
else:
    import jitter      # puts the repaired frames of steady.json on top of the pose (media main: pipeline3d/humans/JITTER.md)
    pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id'))
    run_long(build, pose, RENDERS, HERE)
