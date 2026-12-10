# reels/26-boernebillet/blender/shots.py: Reel 26 "Børnebilletten" (Movia bus, 1.000 kr. + 100 kr., decision 25-0345)
# as Blender plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl figures, Megascans
# pavement). Rebuilt 10 Dec 2026 with the method of that day (Mads: every video waiting for his yes is rebuilt in
# Blender): the approved script and the one Isabella take are kept; everything you see is new.
#
# ONE PICTURE (Mads 8 Dec 2026, NOTES row 26): the paper ticket "1 BARN" is in frame one and comes back at every beat:
# it prints at the driver's machine, it is held up at the check and turns red, it lies at the centre of the desk while
# the days run out, it lies in the middle of the board's table and gets the stamp, and the tip is you reading it.
#
# The clock is the voice timeline (../remotion/src/timeline.json: shots, cues, word times). Render ids are the spoken
# shots; the CAMERA timeline (CAMS, pipeline3d/blender/cam.py presets) is separate: one camera shot per place, one
# move per shot, cuts only where place or time change, every cut made by the camera (blur bridge, through a surface).
# Papers and screens are tex/*.png (tools/make_tex.py). Remotion draws captions, chips, tag and end card on top.
# Built on the long-video kit (pipeline3d/longform/lkit.py): Mads's hand (hand.py v2.1), the bus interior with the
# driver, the street bus with real doorways, the dark desk, token figures, and its checks (check, clip, motion, seqmb).
#   python shots.py -- list
#   ~/bpyenv/bin/python shots.py -- still 30 16 hook@1.5 driver@7.0          (cloud)
#   ~/bpyenv/bin/python shots.py -- camcheck                                  (the camera rules, no rendering)
#   blender -b --python shots.py -- seqmb 100 256 all                         (PC final; look=1 mega=1 by default)
import os, sys, json, math
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, hand
import cam as CK
HERE = _D
for k_, v_ in dict(look=1, city=0.0, mega=1).items(): kit.K.setdefault(k_, v_)

# ---------- the clock ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=26)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
SH = {sid: (a, b) for sid, a, b in TL['shot_list']}
LN = {l['key']: (l['start'], l['end']) for l in _T['lines']}
TINY = (1e-4, 1e-4, 1e-4)
def V3(*a): return Vector(a)

# ---------- places ----------
# street (kit, origin): the bus stops with its front door at x = 2.85; you wait on the pavement and step up into it
STOP_W = Vector((2.85, -4.45, 0.15)); KERB = Vector((2.85, -3.45, 0.15)); INBUS = Vector((2.85, -2.35, 0.15))
# bus interior (lkit set_bus_inside at BO): floor top z 0.45, front +x, the driver's cab at x 2.95-3.4 on the far
# side (+y), the near side (-y) is the doorway side and is invisible to the camera (cameras stand outside the shell)
FL = 0.45
def IB(x, y, z): return BO + Vector((x, y, z))
CASH = Vector((3.45, -0.5, FL))            # you at the driver (bus 1 and the tip)
MACH = Vector((3.42, 0.2, 1.0))           # the driver's ticket machine on its post, screen and slot towards you (-y)
AISLE2 = Vector((0.15, -0.22, FL))         # you in bus 2, in the aisle by the middle door
INSP2 = Vector((1.32, -0.16, FL))          # where the inspector stops, facing you
DOOR2 = Vector((-0.26, -1.15, FL))         # the middle doorway of bus 2
# desk (DO): the slip, the ticket, 25 day tiles
D_SLIP = Vector((-0.2, 0.17, 0.004)); D_TICK = Vector((0.24, 0.12, 0.006))
# the board (CO): a long table with five figures behind it and the ticket in the middle
B_TOP = 0.76; B_TICK = Vector((0.0, -0.22, B_TOP + 0.004))
TK_W, TK_H, TK_T = 0.13, 0.235, 0.004      # the ticket as held (texture 420 x 760)

FIGS = []
# The hand that holds a paper ticket (Mads 10 Dec 2026: "make the hand better fitted for the actual ticket, and not a
# phone"). Mads's phone hand wraps four fingers round the phone's edge; on a 4 mm paper ticket that read as a stack of
# sausages. This is a pinch: the hand sits under the ticket's lower corner on his right (-y), the thumb pad lies on the
# printed front (-x) over the bottom corner, the index finger runs up the back (+x) behind it, and the other three
# fingers curl into a loose fist below the bottom edge. Same skin, slimmer fingers (radius 13-15 mm instead of 20).
# Ticket frame = the phone frame (x thickness, front -x; y width, +y = his left; z height, bottom edge at -TK_H/2).
# The wrist sits where the phone hand's did (just below, a little behind), so lkit.pose_arm's poses still fit.
PH_GRIP_Y = -0.032                                   # the pinch line (index + thumb), towards his right-hand corner
PH_COIN = Vector((0.0, PH_GRIP_Y - 0.004, -0.092))   # the coins sit in the same pinch before he pays
def paper_hand(name, ph, mat):
    zb = -TK_H / 2; ft = TK_T / 2                     # bottom edge, half thickness
    y0 = PH_GRIP_Y
    nm = {'palm': name + '_hand', 'finger': name + '_fng', 'wrist': name + '_fngW', 'thumb': name + '_fngT'}
    objs = []
    def chain_(pts, rr, tag):
        pts = [Vector(p) for p in pts]
        for p, r in zip(pts, rr): objs.append(sph(nm[tag], r, p, mat, ph))
        for i in range(len(pts) - 1):
            c = cyl(nm[tag], rr[i], 1.0, (0, 0, 0), mat, ph, verts=14, r2=rr[i + 1]); hand.place(c, pts[i], pts[i + 1]); objs.append(c)
    # the back of the hand: a rounded block below the bottom edge, a little behind the ticket's plane
    pc = Vector((0.014, y0 + 0.036, zb - 0.068)); ps = (0.04, 0.094, 0.086)
    objs.append(box(nm['palm'], ps, pc, mat, ph, bevel=0.017))
    kz = zb - 0.0205                                  # knuckle line: 20 mm under the bottom edge
    # index: up the back of the ticket, gently bent, tip ~5 cm above the bottom edge
    chain_([(0.021, y0, kz), (0.0185, y0, zb + 0.008), (0.0168, y0 + 0.002, zb + 0.036), (0.0165, y0 + 0.005, zb + 0.056)],
           [0.0145, 0.0138, 0.013, 0.0118], 'finger')
    # middle, ring, little: curled under, the nails towards him (a loose fist)
    for i, (dy, k) in enumerate([(0.0275, 1.0), (0.053, 0.95), (0.076, 0.82)]):
        y = y0 + dy; r = 0.0142 * k
        chain_([(0.022, y, kz - 0.002 * i), (-0.009, y, kz - 0.006 - 0.002 * i), (-0.02, y, kz - 0.033 * k), (-0.008, y, kz - 0.047 * k)],
               [r, r * 0.95, r * 0.88, r * 0.8], 'finger')
    # thumb: from the side of the fist on his right, round under the corner and up onto the printed front
    chain_([(0.006, y0 - 0.02, zb - 0.052), (-0.0165, y0 - 0.019, zb - 0.024), (-0.0205, y0 - 0.012, zb + 0.004), (-0.0195, y0 - 0.004, zb + 0.027)],
           [0.0175, 0.0158, 0.0146, 0.0132], 'thumb')
    # wrist + heel of the hand
    wl = Vector((0.016, y0 + 0.034, zb - 0.135))
    objs.append(sph(nm['wrist'], hand.HAND['wrR'], wl, mat, ph))
    c = cyl(nm['wrist'], 0.03, 1.0, (0, 0, 0), mat, ph, verts=14, r2=0.034); hand.place(c, wl, pc + Vector((0, 0, -0.02))); objs.append(c)
    return objs, wl
def fig_ticket(name, m, scarf=False, h=1.0):
    """an lkit figure whose hand (Mads's hand, hand.py v2.1) holds a paper ticket instead of a phone. The ticket card
    keeps the phone's name ph_body, so the clip check tests the hand, fingers and forearm against it."""
    P = build_pawn(name, m, scarf=scarf, phone=False, h=h); P['h'] = h
    body = P['body']; (loc, rot) = hand.POSES['rest']
    ph = empty(name + '_ph', (loc[0], loc[1], loc[2] * h), body); P['ph'] = ph
    P['card'] = box('ph_body', (TK_T, TK_W, TK_H), (0, 0, 0), M['paper'], ph, bevel=0.0008)
    P['screen'] = img_plane(name + '_tk', TK_W * 0.985, TK_H * 0.985, 'ticket.barn', ph, (-TK_T / 2 - 0.0006, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=0.55)
    P['plight'] = light(name + '_pl', 'POINT', (-0.14, 0, 0.0), 0, (1.0, 0.3, 0.2), ph, shadow=False, shadow_soft_size=0.05)
    try: P['plight'].visible_glossy = False
    except Exception: pass
    # coins in the same hand before he pays
    P['coins'] = [cyl(name + '_coin%d' % i, 0.024, 0.006, tuple(PH_COIN + Vector((-0.0025 + 0.0025 * i, 0.007 * i, 0.011 * i))), M['coin'], ph, rot=(0, math.radians(90), 0), verts=24) for i in range(3)]
    H = hand.HAND; am = m
    P['shd'] = sph(name + '_shd_arm', H['upR'], (0.02, H['shY'], H['shZ'] * h), am, body)
    P['arm'] = cyl(name + '_arm', H['upR'], 1.0, (0, 0, 0), am, body, verts=16, r2=H['upR'] * 0.92)
    P['elb'] = sph(name + '_elb_fore', H['upR'] * 0.92, (0, 0, 0), am, body)
    P['fore'] = cyl(name + '_fore', H['foR'], 1.0, (0, 0, 0), am, body, verts=16, r2=H['wrR'])
    objs, wrist = paper_hand(name, ph, M['skin'])
    P['hand'] = objs[0]; P['hand_wrist'] = wrist
    P['mesh'] += [P['shd'], P['arm'], P['elb'], P['fore']] + objs
    FIGS.append(P); pose_arm(P)
    return P
def ticket_vis(P, on, key='ticket.barn', coins=False):
    """show the ticket in the hand (by scale only: nothing but transforms change while rendering)"""
    L = LAYERS.get(P['screen'].name, {P['screen']['tex']: P['screen']})
    for k, o in L.items(): o.scale = (1, 1, 1) if (on and k == key) else TINY
    P['screen']['cur'] = key if on else None
    P['card'].scale = (1, 1, 1) if on else TINY
    for c in P['coins']: c.scale = (1, 1, 1) if coins else TINY
def fig(name, m, h=1.0):
    P = build_pawn(name, m, h=h); FIGS.append(P); return P

def alpha_mat(key, strength=1.0):
    name = 'ta_%s_%.2f' % (key, strength)
    if name in IMG: return IMG[name]
    img = bpy.data.images.load(os.path.join(HERE, 'tex', key + '.png'), check_existing=True)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], bs.inputs['Base Color']); nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color'])
    nt.links.new(ti.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Emission Strength'].default_value = strength; bs.inputs['Roughness'].default_value = 0.4
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    IMG[name] = m; return m
def decal(name, w, h, key, strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength)); o.location = (0, 0, -100)
    return o
def paper(name, key, w, h, strength=0.55):
    """a sheet of paper: the image on a thin card"""
    o = img_plane(name, w, h, key, None, (0, 0, -100), strength=strength)
    box(name + '_card', (w, h, 0.003), (0, 0, -0.002), M['paper'], o)
    return o
def vis(o, on, s=1.0): o.scale = (s, s, s) if on and s > 1e-4 else TINY

# ---------- build ----------
def sets_for(rid):
    if rid in ('hook', 'late', 'gone'): return {'desk'}
    if rid in ('naevn', 'vote'): return {'board'}
    if rid in ('driver', 'ticket', 'change', 'check', 'adult', 'tip'): return {'busin'}
    return {'street'}       # board (getting on), send

def build(ids, mblur):
    need = set()
    for rid in ids: need |= sets_for(rid)
    LOG['sets'] = sorted(need)
    base16(mblur)                               # daylight street; the desk and the board set their own dark world
    lf_extra()
    M['coin'] = mat('coin', srgb('#d9b25a'), 0.25, 0.9)
    M['machine'] = mat('machine', srgb('#2a3036'), 0.4, 0.4)
    M['uni'] = M.get('uni') or mat('uni2', srgb('#1f3550'), 0.5)
    S['props'] = []
    S['you'] = fig_ticket('you', M['you'], scarf=True)
    if 'street' in need:
        S['bus'] = build_bus('Bus'); open_bus_doors(S['bus'])
        S['st_wait'] = [fig('st_w%d' % i, M[mm]) for i, mm in enumerate(('pE', 'pB'))]
    if 'busin' in need:
        I = set_bus_inside(); S['in'] = I
        for o in I['near']:                     # cameras stand outside the near wall and look in through it
            try: o.visible_camera = False
            except Exception: pass
        dr = I['driver']
        # the driver's ticket machine: a dark box on a post by the cab, its screen and slot face the passenger
        mroot = empty('mach', (0, 0, 0), I['shake']); mroot.location = MACH; S['mach'] = mroot
        box('mach_body', (0.26, 0.24, 0.22), (0, 0, 0), M['machine'], mroot, bevel=0.025)
        box('mach_tray', (0.2, 0.1, 0.02), (0, -0.07, 0.12), M['dark'], mroot, bevel=0.006)
        cyl('mach_post', 0.025, 0.6, (0, 0.05, -0.41), M['pole'], mroot)
        box('mach_slot', (0.15, 0.012, 0.012), (0, -0.121, -0.072), M['dark'], mroot)
        S['till'] = img_plane('mach_scr', 0.16, 0.087, 'till.barn', mroot, (0, -0.1215, 0.035), (math.radians(90), 0, 0), strength=1.1)
        try: S['till'].visible_glossy = True
        except Exception: pass
        S['mtick'] = paper('m_tick', 'ticket.barn', TK_W, TK_H); S['props'].append(S['mtick'])
        S['mcoins'] = [cyl('m_coin%d' % i, 0.024, 0.006, (0, 0, -100), M['coin'], None, verts=24) for i in range(3)]
        S['props'] += S['mcoins']
        S['insp'] = fig('insp', M['uni']); dress_inspector(S['insp'])
        S['bslip'] = paper('b_slip', 'slip', 0.2, 0.28, 0.6); S['props'].append(S['bslip'])
        S['redl'] = light('red_glow', 'POINT', (0, 0, -100), 0, (1.0, 0.22, 0.15), None, shadow=False, shadow_soft_size=0.15)
        for (sx, sy), mm in zip(((0.6, 0.82), (2.4, 0.82), (-2.3, -0.78), (-3.2, 0.82)), ('pC', 'pB', 'pD', 'pE')):
            e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = I['shake']; slim(e)
            pose_pawn(e, (sx + 0.08, sy - math.copysign(0.04, sy), 0.88))
    if 'desk' in need:
        S['dk'] = set_desk(); lift_desk()
        S['dslip'] = paper('d_slip', 'slip', 0.42, 0.588, 0.55); S['dtick'] = paper('d_tick', 'ticket.barn', 0.2, 0.362, 0.5)
        S['tiles'] = []
        for i in range(25):
            o = box('d_tile%d' % i, (0.075, 0.075, 0.012), (0, 0, -100), M['token'], bevel=0.008); o.color = DIM; S['tiles'].append(o)
        base = token_mesh()
        S['dtok'] = dup(base, (0, 0, -100)); S['dtok'].scale = (0.085, 0.085, 0.085); S['dtok'].color = LIT
        S['props'] += [S['dslip'], S['dtick']]
    if 'board' in need:
        build_board()

def lf_extra():
    import lf; lf.extra_materials()

def lift_desk():
    """a walnut desk (procedural grain), a cool window light from the far side and soft city lights far behind
    (from Reel 19 v5, which Mads saw on 9 Dec)"""
    m = bpy.data.materials.new('desk_walnut'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 4.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 1.6; wv.wave_profile = 'SAW'
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.55
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb('#2a1a10'), 1); cr.color_ramp.elements[1].color = (*srgb('#3e2817'), 1)
    nt.links.new(mx.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.5
    try: b.inputs['Coat Weight'].default_value = 0.2; b.inputs['Coat Roughness'].default_value = 0.25
    except Exception: pass
    m['afk_pro'] = 1
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(m)
    light('dk_win', 'AREA', (DO.x - 3.0, DO.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], DO)
    cyl('dk_pen', 0.0055, 0.15, (DO.x + 0.5, DO.y - 0.42, 0.0055), mat('pen', srgb('#16181c'), 0.3, 0.6), rot=(0, math.radians(90), math.radians(28)), verts=16)
    import random as _r; rnd = _r.Random(26)
    for i in range(26):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=(DO.x + r * math.sin(ang), DO.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)))
        ob = bpy.context.object; ob.name = 'dk_bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))

def build_board():
    """Ankenævnet as a picture: a long pale table on a dark stage, five figures behind it, the ticket in the middle"""
    B = {}
    M['bfloor'] = mat('bfloor', (0.014, 0.017, 0.024), 0.3)
    M['btable'] = mat('btable', srgb('#cfc8bb'), 0.45); M['bleg'] = mat('bleg', srgb('#2a2e33'), 0.4, 0.6)
    box('b_floor', (40, 40, 0.2), (CO.x, CO.y, -0.1), M['bfloor'])
    box('b_wall', (40, 0.2, 12), (CO.x, CO.y + 4.5, 6), M['bfloor'])
    box('b_table', (2.9, 0.95, 0.06), (CO.x, CO.y, B_TOP - 0.03), M['btable'], bevel=0.015)
    box('b_front', (2.85, 0.03, 0.55), (CO.x, CO.y - 0.46, B_TOP - 0.33), M['btable'])
    for sx in (-1.35, 1.35): box('b_leg', (0.06, 0.8, 0.7), (CO.x + sx, CO.y, 0.37), M['bleg'])
    box('b_dais', (2.7, 0.7, 0.3), (CO.x, CO.y + 0.62, 0.15), M['bleg'])
    base = token_mesh(); B['tok'] = []
    for i in range(5):
        o = dup(base, (CO.x - 0.64 + 0.32 * i, CO.y + 0.62, 0.3)); o.scale = (0.66, 0.66, 0.66); o.color = DIM; B['tok'].append(o)   # on a low dais, so they sit above the table
    B['tick'] = paper('b_tick', 'ticket.barn', 0.2, 0.362, 0.5)
    B['stamp'] = decal('b_stamp', 0.3, 0.0833, 'stamp', 1.6)
    B['key'] = light('b_key', 'SPOT', (CO.x + 0.8, CO.y - 2.6, 3.6), 650, (1.0, 0.88, 0.7), spot_size=1.0, spot_blend=0.8, shadow_soft_size=0.4)
    kit.aim(B['key'], CO + Vector((0, 0, B_TOP)))
    B['rim'] = light('b_rim', 'AREA', (CO.x, CO.y + 2.6, 2.8), 260, (0.55, 0.68, 1.0), size=4, shadow=False); kit.aim(B['rim'], CO + Vector((0, 0.6, 1.0)))
    B['flash'] = light('b_flash', 'AREA', (CO.x, CO.y - 1.5, 2.2), 0, (1.0, 0.3, 0.2), size=3, shadow=False); kit.aim(B['flash'], CO + Vector((0, 0, B_TOP)))
    S['bd'] = B; S['props'] += [B['tick'], B['stamp']]

# ---------- helpers ----------
def stand(P, loc, face, t, seed=0.0, vis_=1.0):
    b, tl = idle(t, seed); pose_pawn(P, loc, face, b, tl, vis_)
def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for o in S.get('props', []): o.location = (0, 0, -100)
    P = S['you']
    for o in P['mesh']: o.hide_render = False
    ticket_vis(P, False); pose_arm(P)
    if 'redl' in S: S['redl'].data.energy = 0
    if 'bd' in S: S['bd']['flash'].data.energy = 0
def go_board(t, t0):
    """walk from where you wait to the kerb (0.8 s), then the two steps up into the bus"""
    if t < t0 + 0.8:
        loc, face, bob, tilt, mv = walk([STOP_W, KERB], t, t0, speed=1.3)
        return loc, math.radians(90), bob, tilt, 0.0
    loc, bob, sq, u = board(t, t0 + 0.8, KERB, INBUS, 0.2, 0.32)
    return loc, math.radians(90), bob, -0.12 * math.sin(u * math.pi), sq
def bus_go_x(t, go):
    if t < go: return 0.0
    dt = t - go; return 1.7 * dt * dt + 0.3 * dt
def W(key, w, n=0):
    hits = [x['s'] for x in _T['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == w.lower()]
    return hits[n]

# ---------- the shots (what moves; the camera comes from CAMS) ----------
def pose_street(t, sid):
    env('day'); P = S['you']
    for i, w in enumerate(S['st_wait']): stand(w, Vector((-3.4 - 1.6 * i, -5.65 + 0.15 * i, 0.15)), math.radians(70 + 20 * i), t, i)
    if sid == 'board':
        # the bus waits at the stop with its doors open; you step up on "stiger", coins ready in your hand
        pose_bus(S['bus'], 0.0, 0.0, door=1.0)
        t0 = C['hopOn'] - 0.8
        if t < t0: stand(P, STOP_W, math.radians(90), t)
        else:
            loc, face, bob, tilt, sq = go_board(t, t0); pose_pawn(P, loc, face, bob, tilt, 1.0, sq)
        ticket_vis(P, False, coins=True); pose_arm(P, lift=0.1)
        return
    # send: you are on board (not seen); the doors are shut and the bus pulls away
    go = C['go2']; x = bus_go_x(t, go)
    pose_bus(S['bus'], x, x, pitch=-0.014 * math.sin(rm(t, go, go + 1.0) * math.pi), door=0.0)

def pose_bus1(t, sid):
    """the first bus at the driver (driver, ticket) and the same place at the tip"""
    env('inside'); I = S['in']; pose_bus_inside(I, t, 0, False)
    sh_ = I['shake'].matrix_world; P = S['you']; dr = I['driver']
    pose_pawn(dr['root'] if False else dr, (3.35, 0.65, 0.89), math.radians(-28) + 0.04 * math.sin(t * 0.8))
    pose_pawn(P, sh_ @ CASH, math.radians(90), 0.006 * math.sin(t * 1.7))
    mt = S['mtick']; mw = S['mach'].matrix_world
    if sid == 'tip':
        # you read the ticket before you sit: "1 BARN" ... and it is "1 VOKSEN" you should hold
        lift = 0.55 + 0.45 * eio(rm(t, C['read'] - 0.3, C['read'] + 0.2))
        pose_arm(P, lift=lift)
        ticket_vis(P, True, 'ticket.voksen' if t >= C['swap'] else 'ticket.barn')
        show(S['till'], 'till.voksen' if t >= C['swap'] else 'till.barn')
        return
    show(S['till'], 'till.barn')
    # coins: from your hand onto the machine's tray (you reach, they drop, you pull back)
    rc = eio(rm(t, C['coins'] - 0.45, C['coins'] - 0.05)) * (1 - eio(rm(t, C['coins'] + 0.25, C['coins'] + 0.7)))
    # the ticket: you reach for it as it comes out, take it, and keep it, without a look
    rt = eio(rm(t, C['pocket'] - 0.4, C['pocket']))
    pose_arm(P, reach=max(rc, rt), lift=0.15 * max(rc, rt))
    ticket_vis(P, t >= C['pocket'], 'ticket.barn', coins=t < C['coins'])
    for i, co in enumerate(S['mcoins']):
        tc = C['coins'] + 0.06 * i
        if t < tc: continue
        u = rm(t, tc, tc + 0.18)
        land = mw @ Vector((-0.05 + 0.05 * i, -0.07, 0.133 + 0.007 * i))
        bpy.context.view_layer.update(); src = P['ph'].matrix_world @ (PH_COIN + Vector((-0.016, 0.007 * i, 0.04 + 0.011 * i)))   # just above the pinch, clear of the fingers
        co.location = src.lerp(land, u * u) + Vector((0, -0.05 * math.sin(math.pi * u), 0.05 * math.sin(math.pi * u)))   # a small arc towards you, clear of your wrist
        co.rotation_euler = (0, 0, 0.7 * i) if u >= 1 else (1.2 * (1 - u), 0.3 * i, 0.7 * i)
    if C['print'] <= t < C['pocket']:
        # out of the slot, a little at a time (a thermal printer), hanging towards you
        k = rm(t, C['print'], C['printed'] + 0.05); st = math.floor(k * 9) / 9 * 0.7 + 0.3 * k
        out = TK_H * st
        mt.location = mw @ Vector((0, -0.125, -0.072 - out / 2 + 0.006)); mt.rotation_euler = (S['mach'].matrix_world.to_euler())
        mt.rotation_euler = (math.radians(90) + 0.05 * math.sin(t * 3), 0, 0)
        mt.scale = (1, max(st, 1e-3), 1)

def pose_bus2(t, sid):
    """the second bus: you step in at the middle door, 27 minutes go by, the inspector comes, the ticket turns red"""
    env('inside'); I = S['in']
    clock = rm(t, C['clock'], C['clockDone'])
    dist = 7.0 * (t - SH['change'][0]) + 140.0 * eio(clock)          # the 27 minutes: the street outside races past
    pose_bus_inside(I, t, dist, True)
    sh_ = I['shake'].matrix_world; P = S['you']; Q = S['insp']
    pose_pawn(I['driver'], (3.35, 0.65, 0.89), 0.0)
    # the middle door opens, you step up and in, it closes behind you
    don = eio(rm(t, SH['change'][0] - 0.2, SH['change'][0] + 0.2)) * (1 - eio(rm(t, C['on2'] + 0.15, C['on2'] + 0.5)))
    for o in I['near']:
        if o.name.startswith('in_door'):
            base = o.get('x0')
            if base is None: o['x0'] = o.location.x; base = o.location.x
            o.location.x = base + (-0.36 if base < -0.26 else 0.36) * don
    t_in = C['off1']
    if t < t_in + 0.84:
        loc, bob, sq, u = board(t, t_in, DOOR2 + Vector((0, -0.75, -0.2)), DOOR2 + Vector((0, 0.25, 0)), 0.12, 0.2)
        pose_pawn(P, sh_ @ loc, math.radians(90), bob, 0.0, 1.0, sq)
    else:
        loc, face, bob, tilt, mv = walk([DOOR2 + Vector((0, 0.25, 0)), AISLE2], t, t_in + 0.84, 1.0, face0=math.radians(90))
        face = smooth_angle(face, 0.0, eio(rm(t, C['insp'] - 0.6, C['insp'] + 0.1)))      # turns to the front as the inspector comes
        pose_pawn(P, sh_ @ loc, face, bob, tilt)
    # the inspector walks down the aisle from the front and stops in front of you
    ip, fi, bi, ti, mv = walk([Vector((3.2, -0.3, FL)), Vector((2.4, -0.12, FL)), INSP2], t, C['insp'] - 0.75, 1.25, face0=math.pi)
    k_ = clamp((ip - INSP2).length / 0.35); bi *= k_; ti *= k_                    # her step bob fades out as she arrives (no last-frame jump)
    pose_pawn(Q, sh_ @ ip, fi, bi, ti, 1.0)                                       # she stands at the front from the start (never pops in)
    # you hold the ticket up for her to read; on "16" it turns red
    sk = eio(rm(t, C['show'] - 0.35, C['show'] + 0.15))
    pose_arm(P, reach=0.85 * sk, lift=0.35 * sk)
    red = t >= C['red']
    ticket_vis(P, True, 'ticket.red' if red else 'ticket.barn')
    if red:
        bpy.context.view_layer.update()
        S['redl'].location = P['ph'].matrix_world @ Vector((0.12, 0, 0.0))
        S['redl'].data.energy = 9.0 * (0.6 + 0.4 * math.exp(-(t - C['red']) * 3.0))
    # the slip: out of her hand, held up between you, still by the cut (the camera goes through it)
    if t >= C['slip'] - 0.1:
        k = eio(rm(t, C['slip'] - 0.1, C['slip'] + 0.35))
        a = sh_ @ (INSP2 + Vector((-0.3, -0.28, 1.0))); b = sh_ @ SLIP_HELD_L
        sl = S['bslip']; sl.location = a.lerp(b, k)
        sl.rotation_euler = (math.radians(90), 0, math.radians(-90) + 0.5 * (1 - k))
SLIP_HELD_L = Vector((0.9, -0.42, 1.62))      # bus-local: where the slip hangs at the end of bus 2 (faces -x, you)

def pose_desk(t, sid):
    env('dark'); D = S['dk']; sl, tk = S['dslip'], S['dtick']
    if sid == 'hook':
        # frame one: the slip lands; the ticket is already there beside it
        loc, rot, _ = drop(t, 0.10 - 0.32, DO + D_SLIP + Vector((0.12, -0.35, 1.0)), DO + D_SLIP, (0.6, -0.4, 1.0), (0, 0, 0.06))
        sl.location = loc; sl.rotation_euler = rot
        tk.location = DO + D_TICK; tk.rotation_euler = (0, 0, -0.1)
        D['red'].data.energy = 420 * pulse(t, [0.10])
        # "chaufføren selv solgte dig": a warm light comes up on the ticket
        D['key'].data.energy = 900 * (1 + 0.35 * eio(rm(t, C['driverWord'] - 0.2, C['driverWord'] + 0.4)))
        return
    D['key'].data.energy = 900
    sl.location = DO + D_SLIP; sl.rotation_euler = (0, 0, 0.06)
    tk.location = DO + D_TICK; tk.rotation_euler = (0, 0, -0.1)
    # 25 day tiles under the papers, one per day; days 15-25 are past Movia's 14-day complaint deadline (red)
    for i, o in enumerate(S['tiles']):
        r, c = divmod(i, 5)
        o.location = DO + Vector((-0.2 + c * 0.1, -0.2 - r * 0.1, 0.006))
        ti = C['days'] + (C['days25'] - C['days']) * i / 24.0; u = rm(t, ti, ti + 0.15)
        col = mix4(DIM, LIT if i < 14 else (0.95, 0.27, 0.2, 1.2), eo(u))
        o.color = col; o.location.z = 0.006 + 0.02 * hop(rm(t, ti, ti + 0.25), 1.0)
    # "for sent til at spørge chaufføren": the little driver figure beside the ticket fades and sinks away
    g = eio(rm(t, C['drive'], C['drive'] + 0.9))
    S['dtok'].location = DO + Vector((0.42, 0.33, -0.12 * g)); S['dtok'].color = mix4(LIT, DIM, g)
    vis(S['dtok'], g < 0.995, 0.085)

def pose_board(t, sid):
    env('dark'); B = S['bd']
    B['tick'].location = CO + B_TICK; B['tick'].rotation_euler = (0, 0, 0.04); B['tick'].scale = (1.35, 1.35, 1.35)
    for i, o in enumerate(B['tok']):
        tl = C['panel'] + 0.12 * i
        col = mix4(DIM, (1.0, 0.66, 0.06, 0.45), eo(rm(t, tl, tl + 0.4)))
        if i in (0, 1):    # two say the driver made the mistake: they turn cool white-blue
            col = mix4(col, (0.55, 0.78, 1.0, 1.3), eo(rm(t, C['two'] + 0.1 * i, C['two'] + 0.1 * i + 0.3)))
        else:              # three say you should have read the ticket: red
            ta = C['three'] + 0.1 * (i - 2)
            col = mix4(col, (0.95, 0.25, 0.18, 1.3), eo(rm(t, ta, ta + 0.3)))
        o.color = col
        o.location.z = 0.3 + 0.12 * hop(rm(t, C['two'] + 0.1 * i, C['two'] + 0.1 * i + 0.35), 1.0) if i < 2 else 0.3 + 0.12 * hop(rm(t, C['three'] + 0.1 * (i - 2), C['three'] + 0.1 * (i - 2) + 0.35), 1.0)
    st = rm(t, C['stamp'] - 0.1, C['stamp'])
    if st > 0:
        s = 1.35 * lerp(1.7, 1.0, eo(st))
        B['stamp'].location = CO + B_TICK + Vector((0.0, 0.04, 0.006 + 0.18 * (1 - st))); B['stamp'].rotation_euler = (0, 0, math.radians(76)); B['stamp'].scale = (s, s, s)
    B['flash'].data.energy = 260 * pulse(t, [C['stamp']])

# ---------- the camera timeline (cam.py): one shot per place, one move per shot ----------
def _n(v): v = Vector(v); return tuple(v.normalized())
A_HOOK0 = CK.F(DO + V3(0.04, -0.62, 1.55), DO + V3(0.02, 0.1, 0.0), 34, 4.0, DO + V3(0.02, 0.1, 0.0), 0.15)
A_HOOK1 = CK.F(DO + V3(0.2, -0.16, 0.62), DO + D_TICK + V3(0.0, 0.0, 0.0), 40, 2.8, DO + D_TICK, 0.12)
A_STOP0 = CK.F(V3(5.3, -7.4, 1.75), V3(2.6, -3.2, 1.25), 30, 2.8, STOP_W + V3(0, 0, 1.1), 0.3)
A_STOP1 = CK.F(V3(3.35, -5.2, 1.7), V3(2.85, -2.6, 1.35), 34, 2.4, INBUS + V3(0, 0, 1.2), 0.25)
BACK_STOP = INBUS + V3(0, -0.23, 1.17)                       # your back as you stand in the doorway (end of 'board')
BACK_BUS1 = IB(CASH.x, CASH.y - 0.23, CASH.z + 0.85)          # your back at the driver (start of 'driver')
A_BUS1a = CK.F(IB(1.65, -0.3, 1.72), IB(3.35, 0.12, 1.42), 28, 3.2, IB(3.4, 0.1, 1.3), 0.2)   # from the aisle: you in profile, the machine, the driver behind his glass
A_BUS1b = CK.F(IB(3.08, -0.36, 1.1), IB(3.42, 0.08, 0.99), 40, 2.8, IB(3.42, 0.08, 0.96), 0.12)   # close on the slot and your hand
A_BUS2a = CK.F(IB(-1.9, 0.25, 1.75), IB(0.6, -0.45, 1.15), 24, 3.2, IB(0.2, -0.3, 1.1), 0.2)    # from the rear aisle (clear of the seated extras)
A_BUS2b = CK.F(IB(0.3, -0.75, 1.6), IB(0.95, -0.22, 1.5), 34, 2.6, IB(0.72, -0.28, 1.52), 0.15)   # beside you (your head out of frame, Mads 10 Dec): the ticket held out, the inspector behind it
SLIP_BUS2 = IB(*SLIP_HELD_L)
A_DESK0 = CK.F(DO + V3(0.05, -0.55, 1.6), DO + V3(0.02, -0.05, 0.0), 32, 4.5, DO + V3(0.02, -0.05, 0), 0.12)
A_DESK1 = CK.F(DO + V3(0.08, -0.42, 1.32), DO + V3(0.04, 0.0, 0.0), 32, 4.5, DO + V3(0.04, 0, 0), 0.12)
A_BOARD0 = CK.F(CO + V3(0.03, -1.25, 1.85), CO + V3(0.0, 0.08, 0.98), 24, 4.0, CO + B_TICK, 0.15)   # higher and closer: the ticket big in front, the five behind (Mads 10 Dec)
A_BOARD1 = CK.F(CO + V3(0.05, -0.95, 1.35), CO + B_TICK + V3(0, 0.02, 0), 40, 3.2, CO + B_TICK, 0.12)
A_TIP0 = CK.F(IB(3.9, -0.6, 1.72), IB(3.47, -0.08, 1.57), 36, 2.4, IB(3.51, -0.08, 1.58), 0.12)   # over your right shoulder onto the ticket you read
A_TIP1 = CK.F(IB(3.88, -0.56, 1.71), IB(3.48, -0.08, 1.58), 46, 2.4, IB(3.51, -0.08, 1.58), 0.1)
A_SEND = CK.F(V3(9.0, -10.8, 2.1), V3(2.0, -2.0, 1.5), 30, 4.0, V3(1.0, -1.75, 1.4), 0.25)
s_ = lambda k: SH[k][0]
CAMS = [
    CK.seg('desk', 0.0, s_('board'), CK.push(A_HOOK0, A_HOOK1, t0=0.15, t1=-0.3), exit=CK.blur_in(dur=0.5), name='hook'),
    CK.seg('stop', s_('board'), s_('driver'), CK.push(A_STOP0, A_STOP1, t0=0.2), enter=CK.blur_out(dur=0.5),
           exit=CK.blur_in(dur=0.45), name='board'),
    CK.seg('bus 1', s_('driver'), s_('change'), CK.handover(A_BUS1a, A_BUS1b, t0=C['print'] - 0.7 - s_('driver') - 0.6, t1=C['print'] - 0.05 - s_('driver') - 0.6),
           enter=CK.blur_out(dur=0.45), exit=CK.blur_in(dur=0.45), name='driver+ticket'),
    CK.seg('bus 2', s_('change'), s_('late'), CK.handover(A_BUS2a, A_BUS2b, t0=C['insp'] - 1.0 - s_('change') - 0.5, t1=C['show'] - s_('change') - 0.5),
           enter=CK.blur_out(dur=0.5), exit=CK.through_in(tuple(SLIP_BUS2), (-1, 0, 0), dur=0.55, end_dist=0.05), name='bus2 check'),
    CK.seg('desk +25 days', s_('late'), s_('naevn'), CK.push(A_DESK0, A_DESK1),
           enter=CK.through_out(tuple(DO + D_SLIP), (0, 0, 1), dur=0.65, start_dist=0.05),
           exit=CK.through_in(tuple(DO + D_TICK), (0, 0, 1), dur=0.6, end_dist=0.05), name='days'),
    CK.seg('board', s_('naevn'), s_('tip'), CK.handover(A_BOARD0, A_BOARD1, t0=C['stamp'] - 1.1 - s_('naevn') - 0.65, t1=C['stamp'] - 0.15 - s_('naevn') - 0.65),
           enter=CK.through_out(tuple(CO + B_TICK), (0, 0, 1), dur=0.65, start_dist=0.05), exit=CK.blur_in(dur=0.5), name='board vote'),
    CK.seg('bus 1 (tip)', s_('tip'), s_('send'), CK.push(A_TIP0, A_TIP1), enter=CK.blur_out(dur=0.45), exit=CK.blur_in(dur=0.4), name='tip'),
    CK.seg('stop (end)', s_('send'), _T['duration'], CK.hold(A_SEND), enter=CK.blur_out(dur=0.5), name='send'),
]

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]
    park()
    if sid in ('hook', 'late', 'gone'): pose_desk(t, sid)
    elif sid in ('naevn', 'vote'): pose_board(t, sid)
    elif sid in ('driver', 'ticket', 'tip'): pose_bus1(t, sid)
    elif sid in ('change', 'check', 'adult'): pose_bus2(t, sid)
    else: pose_street(t, sid)
    loc, tgt, lens, fs, foc, shk = CK.at(CAMS, t)
    jolt = None
    if sid == 'hook': jolt = slam(t, [0.10], 0.03)
    elif sid == 'vote': jolt = slam(t, [C['stamp']], 0.025)
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)

if kit.argv and kit.argv[0] == 'camcheck':
    rep = CK.check(CAMS); print(rep); open(os.path.join(HERE, 'camcheck.txt'), 'w').write(rep + '\n')
elif kit.argv and kit.argv[0] == 'probe':      # cloud helper: world bbox centres of named objects at times t (no render)
    build(sorted(RENDERS), False); sc = bpy.context.scene
    pats = [a for a in kit.argv[1:] if not a[0].isdigit()]; ts = [float(a) for a in kit.argv[1:] if a[0].isdigit()]
    for t in ts:
        sc.frame_set(int(round(t * FPS))); pose(sc); bpy.context.view_layer.update()
        print('PROBE t=%.2f shot=%s cam=%s' % (t, kit.shot_at(TL['shot_list'], t)[0], tuple(round(v, 2) for v in S['cam'].matrix_world.translation)))
        for o in bpy.data.objects:
            if any(pt == o.name or (pt.endswith('*') and o.name.startswith(pt[:-1])) for pt in pats):
                bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(bb, Vector()) / 8
                lo = Vector([min(v[i] for v in bb) for i in range(3)]); hi = Vector([max(v[i] for v in bb) for i in range(3)])
                print('   %-22s c=(%.2f %.2f %.2f) z %.2f-%.2f' % (o.name, c.x, c.y, c.z, lo.z, hi.z))
else:
    run_long(build, pose, RENDERS, HERE)
