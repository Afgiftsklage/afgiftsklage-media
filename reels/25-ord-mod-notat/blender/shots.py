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
#   KIT=<checkout>/pipeline3d/longform python shots.py -- still 50 48 open@0.9 thought@5.0      (cloud: ~/bpyenv/bin/python)
#   blender -b --python shots.py -- seq 100 256 all                                            (PC final, look=1 default)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get('KIT') or os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, lf, metro, hand
from mathutils import Matrix, Vector
# the real people (pipeline3d/humans, media main): her = pax_f, the conductor = insp_f (a woman, as in the case)
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
import human, limits, face as hface
human.ALIVE = float(os.environ.get('R25_ALIVE', '1'))   # living fingers on for the PC render; 0 only for cloud dry runs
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
CON_DOOR = -3.4                             # car 1, front door: the conductor's door (she jumps on there); close enough that her POV shows the passenger
VEST_Y = -(metro.CAR_W / 2) + 0.62          # standing in a vestibule (it is 1.3 m deep), floor z 0.05
FACE_TRAIN = math.radians(90); FACE_PLAT = math.radians(-90)
READER = (HER_DOOR + 2.1, -2.75)            # the platform reader, screen towards the back of the platform
TAP = Vector((READER[0], READER[1] - 0.98, 0))
DESK_PHONE = Vector((0.0, 0.0, 0.016))
TINY = (1e-4, 1e-4, 1e-4)
R25_SKY = 'kloofendal_48d_partly_cloudy_puresky.hdr'

FIGS = []
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P
def hfig(name, char, tints):
    P = human.build(name, char, 'real', tints=tints); human.tune_poles(P); FIGS.append(P); return P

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
    if sid in ('note', 'complaint'): return {'desk'}
    if sid in ('thought', 'clock', 'scale'): return {'stage'}
    return {'rail'}

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur, night=True)
    lf.extra_materials(); metro.metro_materials()
    M['hhbody'] = mat('hhbody', srgb('#2a3036'), 0.45, 0.1)
    M['cardm'] = mat('cardm', srgb('#dcd8cf'), 0.4, 0.0)   # a plain light card: no Rejsekort look (it closed 29 Jun 2026; Mads 17 Dec)
    M['brass'] = mat('brass', srgb('#c9a24a'), 0.28, 0.9)
    M['chrome'] = mat('chrome', (0.8, 0.82, 0.84), 0.2, 0.95)
    S['props'] = []
    sky_world()
    # her (you) and the conductor: one pair of figures, moved to whichever set the shot is in
    S['her'] = hfig('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    human.add_card(S['her'], color='#dcd8cf')     # a plain light card: no Rejsekort look (Mads 17 Dec 2026)
    S['card'] = S['her']['card']
    S['con'] = hfig('con', 'insp_f', {'suit': '#1d2a44', 'shoes': '#111114'}); human.dress_inspector(S['con'], 'train')
    human.add_scanner(S['con']); human.add_whistle(S['con'], side='l')
    sc_ = S['con']['scanner']; S['con']['scanner_screen'].hide_render = True
    # our own screen on the handheld (IKKE CHECKET IND kl. 16:37 / NOTAT kl. 16:44), top towards the scan window
    S['hscr'] = img_plane('con_hscr', 0.058, 0.084, 'hand.scan', sc_, (0, 0.012, human.SCANNER[2] / 2 + 0.0008), (0, 0, 0), strength=0.85)
    S['hh'] = sc_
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
        S['wait'] = [hfig('w0', 'pax_m', {}), hfig('w1', 'old_f', {})]
        build_town()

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
    # Mads 10 Dec 20:28: the first scale (her word as a bubble, the note as the handheld), with her on the pan too.
    # Left pan: a small figure of her under the speech bubble. Right pan: the handheld with NOTAT kl. 16:44.
    mini = human.build('sc_her', 'pax_f', 'real', tints={'sweater': '#f6c419', 'pants': '#283040'}, parent=B['pans'][0])
    human.tune_poles(mini); B['mini'] = mini
    B['word'] = decal('sc_word', 0.24, 0.185, 'bubble', B['pans'][0], (0.24, -0.16, 0.4), (math.radians(90), 0, 0), 1.0)
    B['note'], B['nscr'] = handheld('sc_note', 'hand.note', B['pans'][1], (0, 0, 0.29))
    B['note'].rotation_euler = (0, 0, math.radians(90)); B['note'].scale = (2.0, 2.0, 2.0)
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
        if P.get('human'): human.hide_head(P, False)
    S['card'].hide_render = False; S['con']['whistle'].hide_render = False
    if 'scale' in S: S['scale']['root'].location = (0, 0, -100)
def hide_dress(P):
    """POV from a uniformed figure: the cap, buttons, belt and collar sit on the body (not in P['mesh'])"""
    keep = ('_arm', '_fore', '_hand', '_thb', '_elb_fore', '_shd_arm')
    for o in P['body'].children:
        if o.type == 'MESH' and not o.name.endswith(keep) and '_fng' not in o.name: o.hide_render = True
def face_ph(P, eye, amount=1.0):
    """tilt what the hand holds so its screen (-x of the phone pivot) turns towards an eye (POV shots), then let the
    arm follow by the kit's IK again"""
    import hand
    bpy.context.view_layer.update()
    ph = P['ph']; root = ph.parent
    n = (root.matrix_world.inverted() @ Vector(eye) - ph.location).normalized()
    cur = ph.rotation_euler.to_matrix()
    x = (cur.col[0] * (1 - amount) + (-n) * amount).normalized()
    z = Vector((0, 0, 1)); z = (z - x * z.dot(x)).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed(); ph.rotation_euler = m.to_euler()
    H = hand.HAND; h = P['h']; side = -1
    sh = Vector((0.02, side * abs(H['shY']), H['shZ'] * h))
    wrist = ph.matrix_basis @ P['hand_wrist']
    el = hand.elbow(sh, wrist, H, side)
    P['shd'].location = sh; P['elb'].location = el
    hand.place(P['arm'], sh, el); hand.place(P['fore'], el, wrist)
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
    if os.environ.get('R25_HCHECK'):   # the kit's checks for every posed figure: skin through held props, joints over range
        bpy.context.view_layer.update(); hc = LOG.setdefault('hcheck', {})
        for P_ in FIGS + ([S['scale']['mini']] if 'scale' in S else []):
            if not P_.get('human') or P_['root'].matrix_world.translation.z < -50: continue
            r = human.hand_check(P_); lc = limits.check(P_)
            hc['%s@%.2f' % (P_['arm'].name, t)] = [r.get('hits', 0), lc.get('over', 0) if isinstance(lc, dict) else lc] + ([lc.get('joints')] if isinstance(lc, dict) and lc.get('over') else [])

# the dark desk (note, complaint): the phone turned to the camera with a small natural tilt, focus on the screen; the
# screen is dimmed like real display glass. Until 22 Dec 2026 this was also the opening (the reminder, 850 kr.); the
# opening is now the whistle on the platform (Mads yes 22 Dec), see s_whistle with the 'openWhistle' cue.
def s_desk(t, rid):
    env('dark'); sky('dark'); dp = S['dphone']
    dp.location = DO + DESK_PHONE; dp.rotation_euler = (0, math.radians(90), math.radians(90 + 5))   # a small natural tilt
    show(S['dscreen'], 'phone.reminder')
    e = eio(rm(t, 0.0, SH['open'][1])); d = lerp(0.68, 0.6, e)
    c = DO + DESK_PHONE + Vector((0.008, -0.01, 0))
    a = math.radians(30)
    loc = c + Vector((0.0, -d * math.sin(a), d * math.cos(a)))
    return tuple(loc), tuple(c), 40, 3.5, tuple(c), 0.1

# ---------- the real people: small helpers ----------
def hpose(P, loc, face, t, arms='still', **kw):
    human.pose(P, Vector(loc), face, t, 0.0, arms=arms, **kw)
def gaze(P, t, pt):
    hface.life(P, t, look_at=Vector(pt), alive=1.0 if human.ALIVE else 0.0)
def eye_of(P): return human.eye_world(P)
def con_hold(con, raise_=0.0, whistle_k=0.0):
    """the conductor: handheld in the right hand, whistle in the left fist (arms 'keep' first)"""
    human.hold_scanner(con, raise_); human.whistle(con, whistle_k)
def show_scanner(P, to_eye):
    """the conductor turns the handheld's screen to the passenger (hold_scanner aims the screen at P's own eyes:
    here it aims at to_eye instead), top of the screen up"""
    Mi = human._body_mw(P).inverted(); pe = Mi @ Vector(to_eye); old = human.eye
    human.eye = lambda P_: pe
    try: human.hold_scanner(P, 1.0, target=P['root'].matrix_world.translation + Vector((0, 0, 4.0)))
    finally: human.eye = old
def whistle_k(t, cue='whistle'):
    w = C[cue]
    return eo(rm(t, w - 0.45, w - 0.15)) * (1 - eo(rm(t, w + 0.8, w + 1.1)))

# 2 the dark stage: her and the conductor face to face, the thought bubble over her ("Ja?" is the overlay)
def s_thought(t, rid):
    env('dark'); sky('dark'); her, con = S['her'], S['con']
    hp = CO + Vector((-0.75, 0.2, 0)); cp = CO + Vector((0.8, 0.35, 0))
    hpose(her, hp, math.radians(-8), t, 'keep_r'); human.hold_card(her, lift=0.55, aim=0.0, reach=0.6)
    hpose(con, cp, math.radians(180 + 8), t, 'keep'); con_hold(con, 0.0, 0.0)
    gaze(her, t, eye_of(con)); gaze(con, t, eye_of(her))
    k = eo(rm(t, C['bubble'], C['bubble'] + 0.35))
    b = S['bubble']; b.location = CO + Vector((-0.5, 0.1, 1.98 + 0.08 * k)); b.rotation_euler = (math.radians(90), 0, 0); b.scale = (k + 1e-4,) * 3
    loc = CO + Vector((0.1, -3.7, 1.5)) + drift(t, 0.2)
    return tuple(loc), tuple(CO + Vector((0.0, 0.3, 1.25))), 42, 2.8, tuple(CO + Vector((-0.2, 0.25, 1.2))), 0.15

# 4 (remember / reader) on the platform: she stands in the open door, card up; the reader she forgot waits outside
def s_reader(t, rid):
    env('rail'); sky('rail'); her = S['her']; pose_train(S['rail']['train'], 0.0, 1.0); show(S['rscr'], 'reader.idle')
    hpose(her, R(HER_DOOR, VEST_Y, 0.05), FACE_PLAT + math.radians(-20), t, 'keep_r')
    human.hold_card(her, lift=0.5, aim=0.0, reach=0.45)
    gaze(her, t, S['rscr'].matrix_world.translation)
    waiting(t)
    loc = R(READER[0] + 0.55, READER[1] - 1.45, 1.35) + drift(t, 0.5)
    tgt = R(HER_DOOR + 0.6, -1.4, 1.25)
    return tuple(loc), tuple(tgt), 30, 3.5, tuple(R(HER_DOOR, VEST_Y, 1.3)), 0.2

# 5 (whistle) along the train: she is out on the platform waving the card; further down, the conductor at her door
# blows the whistle (rack focus to her at "fløjter")
def s_whistle(t, rid, cue='whistle'):
    env('rail'); sky('rail'); her, con = S['her'], S['con']; pose_train(S['rail']['train'], 0.0, 1.0); show(S['rscr'], 'reader.idle')
    hp = Vector(R(HER_DOOR - 0.5, -2.45)); cp = Vector(R(CON_DOOR + 1.0, -2.05))
    hpose(her, hp, math.radians(180 - 12), t, 'keep_r'); human.wave_card(her, t, 1.0, aim=math.radians(8), amp=0.8)
    hpose(con, cp, math.radians(-8), t, 'keep'); con_hold(con, 0.0, whistle_k(t, cue))
    gaze(her, t, eye_of(con)); gaze(con, t, eye_of(her))
    waiting(t)
    d = (hp - cp).normalized(); side = Vector((d.y, -d.x, 0))
    loc = hp + d * 1.7 - side * 0.3 + Vector((0, 0, 1.95)) + drift(t, 0.9)
    tgt = cp + Vector((0, 0, 1.1)) - side * 0.35
    rack = eio(rm(t, C[cue] - 0.2, C[cue] + 0.4))
    foc = Vector(R(HER_DOOR - 0.5, -2.45, 1.3)).lerp(Vector(R(CON_DOOR + 1.0, -2.05, 1.3)), rack)
    return tuple(loc), tuple(tgt), 45, 2.2, tuple(foc), 0.15

# 5b (scan) inside the conductor's doorway: over the conductor's shoulder, the handheld says IKKE CHECKET IND kl. 16:37;
# the passenger stands soft in front with her card
def s_scan(t, rid):
    env('rail'); sky('rail'); her, con = S['her'], S['con']; pose_train(S['rail']['train'], 0.0, 0.0)
    f = FACE_PLAT + math.radians(8); fv = Vector((math.cos(f), math.sin(f), 0)); cp = R(CON_DOOR + 0.1, -(metro.CAR_W / 2) + 1.05, 0.05)
    hpose(con, cp, f, t, 'keep'); human.read_scanner(con, 1.0); human.whistle(con, 0.0); show(S['hscr'], 'hand.scan')
    hp = Vector(cp) + fv * 0.85; hpose(her, hp, f + math.pi, t, 'keep_r'); human.hold_card(her, lift=0.6, aim=0.0, reach=0.5)
    bpy.context.view_layer.update()
    c = S['hscr'].matrix_world.translation.copy(); e = eye_of(con)
    gaze(con, t, c); gaze(her, t, e)
    side = Vector((fv.y, -fv.x, 0))           # the conductor's right
    loc = e - fv * 0.42 + side * 0.3 + Vector((0, 0, 0.14)) + drift(t, 1.4, 0.003)
    return tuple(loc), tuple(c + Vector((0, 0, 0.12))), 40, 2.4, tuple(c), 0.08

# 7 the split: the same second, two points of view (Mads 10 Dec 20:28 + 21:04). Her version above (her eyes: the
# card up, the conductor whistling down the train); the note's version below (the conductor's eyes: the NOTAT on the
# handheld, and in her door she leans out, then goes in)
def s_split(t, rid):
    env('rail'); sky('rail'); her, con = S['her'], S['con']; pose_train(S['rail']['train'], 0.0, 1.0); show(S['rscr'], 'reader.idle')
    hp = R(HER_DOOR - 0.5, -2.45); hf = math.radians(180 - 12)
    cp = R(CON_DOOR + 1.0, -2.05)
    waiting(t)
    if rid == 'split.her':
        hpose(her, hp, hf, t, 'keep_r'); human.wave_card(her, t, 1.0, aim=math.radians(8), amp=0.8); human.hide_head(her, True)
        hpose(con, cp, math.radians(-8), t, 'keep'); con_hold(con, 0.0, 1.0); gaze(con, t, Vector(hp) + Vector((0, 0, 1.5)))
        bpy.context.view_layer.update()
        loc = eye_of(her); ct = Vector(cp) + Vector((0, 0, 1.15)); card = S['card'].matrix_world.translation
        dv = ((ct - loc).normalized() * 0.6 + (card - loc).normalized() * 0.4).normalized()
        return tuple(loc), tuple(loc + dv * 5.0), 32, 5.6, tuple(ct), 0.05
    # the note: she stands in her door and leans out (hand on the door post), the card out of sight
    # human.lean_out, with the right hand keeping the card at her side (lean_out leaves that arm free)
    lk = 1.0; lean = 0.48   # spine_01 stays inside its 30 deg (limits.check)
    human.pose(her, R(HER_DOOR + 0.05, -(metro.CAR_W / 2) + 0.03, 0.05), FACE_PLAT + math.radians(-25), t, 0.0, arms='keep', bend=lean * lk)
    human.hand_on(her, 'l', R(HER_DOOR + 0.63, -(metro.CAR_W / 2) + 0.04, 1.3), (-1, 0, 0), along=(0, 0, 1), k=1.0)
    human.look(her, -0.25 * lean * lk, math.radians(-40) * lk)
    human.hold_card(her, lift=0.0, aim=0.0)
    gaze(her, t, Vector(cp) + Vector((0, 0, 1.5)))
    bpy.context.view_layer.update(); LOG['note_her_eye'] = [round(v, 2) for v in eye_of(her)]
    cf = math.radians(4)
    hpose(con, cp, cf, t, 'keep'); human.read_scanner(con, 1.0); human.whistle(con, 0.0); show(S['hscr'], 'hand.note')
    human.hide_head(con, True)
    bpy.context.view_layer.update()
    loc = eye_of(con); hh = S['hscr'].matrix_world.translation
    hpt = Vector(R(HER_DOOR, -1.6, 1.3))
    dv = ((hpt - loc).normalized() * 0.56 + (hh - loc).normalized() * 0.44).normalized()
    foc = loc + (hh - loc).normalized() * 0.95   # f/22 holds the screen and keeps her readable down the train
    return tuple(loc), tuple(loc + dv * 5.0), 33, 22.0, tuple(foc), 0.05

# 8 the dark stage: her word and the note on the scale; it tips to the note on "vandt"
def s_scale(t, rid):
    env('dark'); sky('dark')
    tip = eo(rm(t, C['tip'], C['tip'] + 0.6))
    tilt = lerp(0.0, math.radians(14), tip) + 0.015 * math.sin(t * 2.0) * (1 - tip)
    pose_scale(tilt, tip)
    human.pose(S['scale']['mini'], Vector((0, 0, 0.03)), math.radians(-90), t, 0.0, vis=0.3, arms='still')
    o = S['scale']['o']
    loc = o + Vector((0.05, -4.3, 1.3)) + drift(t, 1.7, 0.006)
    return tuple(loc), tuple(o + Vector((0, 0, 1.05))), 33, 5.6, tuple(o + Vector((0, 0, 1.1))), 0.1

# 9 (next) she stays out; the train leaves behind her; she taps the platform reader (green)
def s_next(t, rid):
    env('rail'); sky('rail'); her = S['her']
    x = 0.0 if t < C['depart'] else 0.5 * 1.6 * (t - C['depart']) ** 2
    pose_train(S['rail']['train'], x, 0.0)
    ok = t >= C['tapOk']; show(S['rscr'], 'reader.ok' if ok else 'reader.idle')
    hpose(her, R(READER[0] + 0.05, READER[1] - 0.5), FACE_TRAIN, t, 'keep_r')
    tap = math.sin(math.pi * rm(t, C['tapOk'] - 0.35, C['tapOk'] + 0.25)) if t < C['tapOk'] + 0.25 else 0.0
    LOG['tap_dist'] = round(human.tap_card(her, S['rscr'].matrix_world.translation, 0.15 + 0.85 * tap), 3)
    gaze(her, t, S['rscr'].matrix_world.translation)
    waiting(t)
    loc = R(READER[0] + 2.3, READER[1] - 2.1, 1.5) + drift(t, 2.2)
    return tuple(loc), tuple(R(READER[0] - 0.6, READER[1] - 0.2, 1.15)), 30, 3.2, tuple(R(READER[0], READER[1] - 0.4, 1.25)), 0.15

def waiting(t):
    for i, w in enumerate(S['wait']): hpose(w, R(HER_DOOR - 17.0 - 3.4 * i, -4.3 + 0.3 * i), math.radians(80 + 15 * i), t, 'still')

SHOTS = dict(open=lambda t, rid: s_whistle(t, rid, 'openWhistle'), thought=s_thought, remember=s_reader, reader=s_reader, out=s_whistle, whistle=s_whistle,
             hopon=s_whistle, scan=s_scan, split=s_split, clock=s_scale, scale=s_scale, next=s_next, send=s_next,
             note=s_desk, complaint=s_desk, board=s_reader)

run_long(build, pose, RENDERS, HERE)
