# reels/28-et-bip/blender/shots.py: Reel 28 "Ét bip for lidt" (script approved by Mads 29 Dec 2026, order and pace 30 Dec) as Blender
# plates in the pro look: Ankenævnet 26-0362, FynBus / Odense Letbane, 29 June 2026, 1.000 kr., upheld 3-2 on 16 Dec 2026.
# A man changes trams at Albani Torv. He taps his card once, as he used to. The new card has only checked him OUT.
# ONE PICTURE: the yellow reader's ring. It opens the film, comes back at every beat, becomes the five votes, and closes it
# with a second beep. The clock, the places and the camera: plan.py. Remotion draws captions, cards and the end card.
# NEVER in this Reel (facts.md): that the fine was wrong, "6 minutter", the companies' logos, the real card's design.
#   python3 plan.py                                                 camera check
#   ~/bpyenv/bin/python shots.py -- still 25 8 hook@1.0 board@3     cloud test stills
#   ~/bpyenv/bin/python shots.py -- check 10 1 all                  hands and joints
#   blender -b --python shots.py -- seqmb 100 256 all               PC final
# R28_CAM="x,y,z,tx,ty,tz,lens" = another camera for a layout look.
import os, sys
_D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _D)
for _p in ('longform', 'blender', 'humans', 'props'): sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', _p))
import json, math
import plan
from plan import C, CAMS, DUR, SEG, PT, RAIL, EDGE, TY, RA, RB, MA, MB, DOOR_A, ROOT_A, ROOT_B, CROSS, GAP, CF, d_, c_, i_, t_, m_
from lkit import *
import lkit, cam, tram
import human, props, limits, face, act, hands, travel, waiting, clear
from mathutils import Matrix, Quaternion
C = plan.C                                               # (lkit has its own C)
human.CUFFS = True; human.ALIVE = float(os.environ.get('AFK_ALIVE', '0'))
HERE = _D; human.GRIP_FILE = os.path.join(HERE, 'grips.json')
for k_, v_ in dict(look=1, mega=1, streetx=1, sx_cars=0, glbstop=0,
                    wet=0.0, dsun=2.6, dhdri=1.5, xday=0.55, dmist=0.06, pbloom=0.25).items(): kit.K.setdefault(k_, v_)
SEGT = list(SEG); SPAN = {s: (a, b) for s, a, b in SEGT}
TL.update({'duration': DUR, 'cues': C}); TL['shot_list'] = SEGT; TL['layout'] = {s: 'reel' for s, a, b in SEGT}
kit.configure(dur=DUR, workdir=HERE, seed=28); tex_dir(os.path.join(HERE, 'tex')); lkit.PANE['reel'] = (1080, 1920)
RENDERS = {s: (s, 'reel') for s, a, b in SEGT}
_SEGJ = {'fps': FPS, 'frames': int(round(DUR * FPS)), 'segments': [[s, int(round(a * FPS)), int(round(b * FPS))] for s, a, b in SEGT]}
try:
    _p = os.path.join(HERE, 'segments.json')
    if not os.path.exists(_p) or json.load(open(_p)) != _SEGJ: json.dump(_SEGJ, open(_p, 'w'), indent=1)
except OSError: pass
FIGS = []; lkit.FIGURES = FIGS
UP = math.pi / 2; YEL = '#f2c200'
STREET = ('hook', 'board', 'change', 'tap', 'tip', 'send')
def tq(t):
    """the time of the whole frame t belongs to: a screen changes between two frames, never inside a shutter"""
    return math.floor(t * FPS + 1e-4) / FPS
def on(t, k): return tq(t) >= C[k] - 1e-6

# ---------- materials and small things ----------
def alpha_mat(key, strength=1.0): m = tex_mat(key, strength); return m
def paper_sheet(name, w, h, key, strength=0.2, curl=6.0, cuts=8):
    """printed paper: 0.2 mm thick, a slight curl, rough (as in the inspector Reel)"""
    import bmesh
    o = img_plane(name, w, h, key, None, (0, 0, -100), (0, 0, 0), strength=strength); bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True); bm.to_mesh(o.data); bm.free(); o.data.update()
    sd = o.modifiers.new('curl', 'SIMPLE_DEFORM'); sd.deform_method = 'BEND'; sd.deform_axis = 'X'; sd.angle = math.radians(curl)
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.0004; so.offset = -1.0
    b = o.material_slots[0].material.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.82; b.inputs['Specular IOR Level'].default_value = 0.35
    del o['tex']; del o['ts']; return o
def hum(name, char, tints=None, pull=0.012):
    P = human.build(name, char, 'real', tints or {}); human.tune_poles(P); human.tuck_layers(P, waist=0.10, waist_pull=pull); human.fill_neck(P); FIGS.append(P); return P
def show_obj(o, v):
    for x in [o] + list(o.children_recursive): x.hide_render = not v; x.hide_viewport = not v
def reader(name, loc, face_, style, body, screen, w, h):
    """a check-in stand (props.stander) with this Reel's own screens over the model's"""
    R = props.stander(loc, face_, 'in', style, name=name, body=body, glow=0.0); R['screen'].hide_render = True; R['screen'].hide_viewport = True
    if R.get('label'): R['label'].hide_render = True; R['label'].hide_viewport = True
    R['scr'] = img_plane(name + '_pic', w, h, screen, R['screen_e'], (0.0030, 0, 0), (math.radians(90), 0, math.radians(90)), strength=1.15); R['cur'] = None
    return R
RINGC = {'idle': None, 'out': '#3f9bff', 'in': '#25e07a', 'ok': '#25e07a'}
def rd(R, key):
    """the reader's picture and its ring: idle (soft white), out (blue), in (green)"""
    pre = R['scr'].name.split('.')[0]; show(R['scr'], R['pre'] + '.' + key)
    if R['cur'] == key: return
    R['cur'] = key; col = RINGC[key]; b = R['ring_mat'].node_tree.nodes['Principled BSDF']; c = Vector(props._c(col)) if col else Vector(R['ring_col'])
    for n in ('Emission Color', 'Base Color'): b.inputs[n].default_value = (*c, 1)
    b.inputs['Emission Strength'].default_value = R['ring_es'] * (1.5 if col else 0.8)
def ring_pt(R):
    """the middle of the ring on the glass, and the way the tilted glass faces"""
    bpy.context.view_layer.update(); m = R['ring'].matrix_world; n = (m.to_3x3() @ Vector((1, 0, 0))).normalized(); return m.translation + n * 0.009, n

# ---------- a card on a reader, once or more (hands.tap_reader, opened up for two beeps and two readers) ----------
def taps(P, touches, motion, floor_z=0.0, side='r', lean=4.0, turn=7.0):
    """touches = [(second, point on the ring, its normal, hold seconds)] in the motion's own time. -> hands.Actor"""
    sg = hands.SG[side]; card = P['card']; ss = hands.ss; t0, t1 = touches[0][0], touches[-1][0] + touches[-1][3]
    m = hands.body(motion, P, t0 - 0.9, 0.6, t1 - t0 + 0.35, 0.7, turn=turn * sg, lean=lean, tip=-2.0 * sg)
    A = hands.Actor(P, m, perf=travel.Walk(P, m, floor_z=floor_z)); A.body_only(t0 - 0.2); g = hands.edge_grip(P, side, 'card')
    def lay(pt, nrm, g_, back, tip):
        def f():
            W = human._body_mw(P); up = Vector((0, 0, 1)); n = Vector(nrm).normalized(); up = (up - n * up.dot(n)).normalized(); t = up.cross(n) * sg; a = math.radians(hands.TAP_TILT)
            x = t * math.cos(a) - up * math.sin(a); x = (x + n * math.sin(math.radians(tip))).normalized(); z = -(n - x * n.dot(x)).normalized(); C_ = Vector(pt) + n * (g_ + back)
            Wi = W.inverted(); Cb = Wi @ C_; Rb = Wi.to_3x3() @ Matrix((x, z.cross(x), z)).transposed(); r3 = human._hand_r(P, 'card', Rb); s0 = human._torso(P, P['rest']['upperarm_' + side])
            human._arm_to(P, side, Cb - r3 @ human._card_off(P, 'card'), r3, Vector((-0.30, sg * 0.25, s0.z - 0.55)), free=(Rb.col[2], Cb, 30.0))
            hands.set_fingers(P, side, g['q']); P.setdefault('held', {})[side] = ([card], 'pinch')
        return f
    pr = hands.Prop(P, card, side, 'pinch'); pr.keep(); A.props.append(pr); arm = A.arm(side); el = (-0.35, 0.5 * sg, -0.35); A.marks['reach_m'] = []
    for i, (tt, pt, nrm, hold) in enumerate(touches):
        tap = hands.Kept(P, side, lay(pt, nrm, 0.043, 0.0, hands.TAP_TIP), prop=card); near = hands.Kept(P, side, lay(pt, nrm, 0.075, 0.03, 10.0), prop=card); off_ = hands.Kept(P, side, lay(pt, nrm, 0.150, 0.03, 10.0), prop=card); tap.q = near.q = off_.q = g['q']
        A.marks['reach_m'].append(round(float((hands.to_body(P, pt) - human._torso(P, P['rest']['upperarm_' + side])).length), 3))
        prev = touches[i - 1] if i else None; close = prev is not None and tt - (prev[0] + prev[3]) < 1.2      # a second beep soon after: the hand stays up between them
        if not close: arm.to(tt - 0.94, 0.86, near, lift=0.05, elbow=el)
        nx = touches[i + 1] if i + 1 < len(touches) else None; again = nx is not None and nx[0] - (tt + hold) < 1.2
        d_in = 0.30 if close else 0.18; arm.to(tt - d_in, d_in, tap, lift=0.0, curve=ss); off = tt + hold; arm.to(off, 0.36 if again else 0.30, off_ if again else near, lift=0.0, curve=ss)      # a clear pull back before a second beep
        if nx is None or nx[0] - off >= 1.2: arm.to(off + 0.16, 0.80, None, lift=0.02, elbow=el, curve=lambda u: ss(u) ** 0.9)
    A.pre.append(lambda t: hands.set_fingers(P, side, g['q'])); A.pre.append(lambda t: act._hang(P, 'l' if side == 'r' else 'r', 1.0))
    A.after.append(lambda t: P.setdefault('_pin', {}).update({side: hands.env(t, t0 - 0.40, 0.35, t1 - t0 + 0.05, 0.35)})); A.marks['grip'] = (g['hits'], g['open'], g['back']); return A
_SC = {}
def cached(key, fn):
    """an acting object is made once per process, at its shot's first pose"""
    if key not in _SC: _SC[key] = fn()
    return _SC[key]
def quick_stop():
    """walk_stop_walk with a shorter stand: he taps and is already on his way"""
    m = hands.walk_stop_walk().copy(); return hands.calm_head(m, 0.5)
def tap_walk(P, R, stop, face_, beep, hold, wait=0.62):
    """he stands at the reader, beeps at `beep` (film time) and walks on straight ahead. -> f(t)"""
    m = quick_stop(); L = act.Geom(P).leg; ts, tg = m.marks['stop'], m.marks['go']; touch = tg - wait
    m = m.place((stop[0] / L, stop[1] / L), face_, at=0.5 * (ts + tg)); m = travel.pass_wide(m, tg + 0.1, 'r', 0.10 / L); pt, n = ring_pt(R)
    A = taps(P, [(touch, tuple(pt), tuple(n), hold)], m, floor_z=PT); A.gaze = act.Gaze([(0.0, None), (touch - 1.0, tuple(pt)), (touch + hold + 0.12, None)], head=0.7)
    A.shift = touch - beep; print('TAPWALK', P['root'].name, A.marks); return A
def tap_stand(P, pts, stop, face_, a, seconds, floor_z=PT, start=0.0):
    """he stands and beeps at [(film second, point, normal, hold)]; the take starts at film second a"""
    m = hands.stand(P, stop, face_, a=start, b=start + seconds); A = taps(P, [(tt - a, p, n, h) for tt, p, n, h in pts], m, floor_z=floor_z)
    k = [(0.0, tuple(pts[0][1]))] + [(tt - a - 0.6, tuple(p)) for tt, p, n, h in pts[1:]]; A.gaze = act.Gaze(k, head=0.7); A.shift = -a; print('TAPSTAND', P['root'].name, A.marks); return A
def play(A, t): A.pose(t + A.shift)

# ---------- build ----------
SUN = (0.62, 0.52, -0.72); TAPSUN = (-0.55, -0.55, -0.75)
def satin(Ts):
    """the white shells: satin instead of mirror gloss, so the low sun doesn't burn a stripe along the roof"""
    for m in {x.material for T in Ts for o in T['root'].children_recursive if o.type == 'MESH' for x in o.material_slots if x.material}:
        b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        if b and m.name.split('.')[0] in ('mtr_paint', 'mtr_roof', 'mtr_doorpaint', 'mtr_skirtpaint', 'mtr_band'): b.inputs['Coat Weight'].default_value = 0.0; b.inputs['Roughness'].default_value = 0.62
def thin_cores():
    """the trees' dark inner ball showed between the leaves from above: smaller"""
    for me in {o.data for o in bpy.data.objects if o.name.startswith('sx_tree_c')}:
        ids = {i for p in me.polygons if me.materials[p.material_index].name.startswith('sx_leafcore') for i in p.vertices}
        for i in ids: c_ = me.vertices[i].co; c_.x *= 0.66; c_.y *= 0.66; c_.z = 0.05 + (c_.z - 0.05) * 0.66
def lower_road():
    """the kit street becomes a tram street: the road sinks 0.15 m, so the pavements are 30 cm platforms; the bus things go"""
    for o in bpy.data.objects:
        n = o.name.split('.')[0]
        if n in ('road', 'ground'): o.location.z -= 0.15
        elif n in ('pole', 'stopsign', 'stopline', 'dash', 'sx_road_details', 'sx_stop_ground'): o.hide_render = True; o.hide_viewport = True
def june_sun():
    """half past ten on a dry June morning: a sharp warm sun from behind the near platform, over the cameras' left shoulder"""
    S['suns'] = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN']; sun_to(SUN)
    for o in S['suns']: o.data.angle = 0.012; o.data.color = (1.0, 0.93, 0.82)
    S['fronts'] = [o for o in bpy.data.objects if o.type == 'MESH' and max((o.matrix_world @ Vector(c)).z for c in o.bound_box) > 4.0 and min((o.matrix_world @ Vector(c)).y for c in o.bound_box) > 5.0]
def sun_to(d):
    """the sun for this shot. The other platform is filmed the other way round, so there it comes from behind that camera"""
    if S.get('sund') == d: return
    S['sund'] = d
    for o in S['suns']: o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()
    for o in S.get('fronts', []): o.visible_shadow = d is SUN
def crossing():
    """a level crossing between the platforms: both pavements are cut open and ramped down to the rails"""
    x0, x1 = CROSS - 1.5, CROSS + 1.5; RY = 5.4
    cut = box('cross_cut', (x1 - x0, 2 * RY, 1.0), (CROSS, 0, 0.0), kit.M['pave']); cut.location.z = RAIL + 0.012 + 0.5; cut.display_type = 'WIRE'; cut.hide_render = True; cut.hide_viewport = True
    for o in bpy.data.objects:
        if o.name.split('.')[0] in ('paveN', 'paveF', 'kerbN', 'kerbF'): b = o.modifiers.new('cross', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = cut; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'
    me = bpy.data.meshes.new('ramp'); V_, F_ = [], []
    for s in (-1, 1):      # the ramps
        k = len(V_); V_ += [(x0, s * RY, 0.151), (x1, s * RY, 0.151), (x1, s * EDGE, RAIL + 0.014), (x0, s * EDGE, RAIL + 0.014)]; F_.append((k, k + 1, k + 2, k + 3) if s < 0 else (k + 3, k + 2, k + 1, k))
    me.from_pydata(V_, [], F_); o = bpy.data.objects.new('cross_ramp_floor', me); bpy.context.scene.collection.objects.link(o); me.materials.append(kit.M['pave'])
    for s in (-1, 1):      # low concrete cheeks close the cut ends
        for x in (x0 - 0.02, x1 + 0.02): props.rbox('cross_cheek', (0.10, RY - EDGE + 0.14, 0.40), kit.M['kerb'], None, (x, s * (RY + EDGE) / 2, 0.168 - 0.20), r=0.01, seg=2, edge=0.0)
    white = props.mat('cross_white', '#d9d7cf', 0.6, rvar=0.3, bump=0.05); 
    for x in (x0 + 0.06, x1 - 0.06): props.rbox('cross_line', (0.12, 2 * EDGE, 0.004), white, None, (x, 0, RAIL + 0.012), edge=0.0)
def ground_cross(x, y):
    a = abs(y)
    if abs(x - CROSS) > 1.5: return PT if a > EDGE else RAIL + 0.022
    return PT if a >= 5.4 else RAIL + 0.022 + (PT - RAIL - 0.022) * max(0.0, (a - EDGE) / (5.4 - EDGE))
def build(ids, mblur):
    base16(mblur); import look
    S['ids'] = set(ids); st = any(i in STREET for i in ids)
    lower_road(); june_sun(); thin_cores(); S['toys'] = []
    # ---- the stop: rails, wires, the two trams, the yellow readers
    if st:
        bed = props.mat('trackbed', '#8d8a83', 0.75, rvar=0.35, rscale=3.0, bump=0.25, bscale=60)
        box('track_bed', (260, 2 * EDGE, 0.1), (30, 0, RAIL - 0.052), bed)
        for y in TY.values(): tram.track(-70, 90, y, RAIL)
        for o in bpy.data.objects:      # the lamp that stood in front of the crossing
            if o.type in ('MESH', 'LIGHT') and abs(o.matrix_world.translation.x + 23) < 1.0 and -5.6 < o.matrix_world.translation.y < -3.7 and 'ave' not in o.name and 'kerb' not in o.name: print('LAMP OFF', o.name); o.hide_render = True; o.hide_viewport = True
        crossing(); wire = props.mat('ohl_wire', '#2a2d30', 0.5, 0.6); mast = props.mat('ohl_mast', '#3b4046', 0.45, 0.4)
        for y in TY.values(): props.cyl('ohl_wire', 0.009, 200.0, wire, None, (20, y, PT + tram.WIRE_Z), (0, math.pi / 2, 0), seg=6)
        for x in (-34.0, -9.5, 15.0, 39.5): props.cyl('ohl_mast', 0.085, 6.2, mast, None, (x, 0, RAIL + 3.1), seg=20); props.cyl('ohl_arm', 0.03, 4.6, mast, None, (x, 0, PT + tram.WIRE_Z + 0.32), (math.pi / 2, 0, 0), seg=10)
        S['TA'] = tram.build_tram('TramA', (0, TY['A'], PT), livery='odense_letbane'); S['TB'] = tram.build_tram('TramB', (0, TY['B'], PT), livery='odense_letbane'); tram.face_other_way(S['TB']); satin([S['TA'], S['TB']])
        S['RA'] = reader('readerA', (RA[0], RA[1], PT), -UP, 'touch', YEL, 'rd.idle', 0.15, 0.25); S['RB'] = reader('readerB', (RB[0], RB[1], PT), UP, 'touch', YEL, 'rd.idle', 0.15, 0.25)
        for k in ('RA', 'RB'): S[k]['pre'] = 'rd'
    # ---- the people: the man, and others who wait
    man = S['man'] = hum('man', 'pax_m2', {'t-shirt': '#3f6f9e', 'pants': '#3a3d44'}, pull=0.028)
    human.add_card(man, 'r', face_mat=alpha_mat('card', 0.12), color='#e8ecef')
    S['oth'] = [hum('oth1', 'com_f', {'suit': '#a8814f'}), hum('oth2', 'pax_f2', {'t-shirt': '#c9573f'})] if S['ids'] & {'board', 'tap', 'send', 'tip', 'insp'} else []
    # ---- the dark set: the old blue stand beside the new yellow one
    if 'oldnew' in ids:
        box('dark_floor', (30, 30, 0.1), d_(0, 0, -0.05), props.mat('dark_floor', '#14181f', 0.35, rvar=0.4, rscale=2.0)); box('dark_wall', (30, 0.2, 14), d_(0, 4.5, 7), props.mat('dark_wall', '#10151d', 0.8))
        S['RO'] = reader('readerO', d_(0, 0, 0), -UP, 'classic', None, 'old.idle', 0.105, 0.078); S['RO']['pre'] = 'old'; S['RN'] = reader('readerN', d_(GAP, 0, 0), -UP, 'touch', YEL, 'rd.idle', 0.15, 0.25); S['RN']['pre'] = 'rd'
        S['dl'] = []
        for x in (0.0, GAP):
            k = light('dk_key', 'AREA', d_(x + 0.75, -1.25, 2.35), 0, (1.0, 0.92, 0.82), size=0.7); kit.aim(k, d_(x, 0, 1.1)); r = light('dk_rim', 'AREA', d_(x - 0.7, 0.9, 1.9), 0, (0.55, 0.72, 1.0), size=0.6); kit.aim(r, d_(x, 0, 1.15)); S['dl'] += [(k, 26), (r, 24)]
    # ---- inside the tram
    if 'insp' in ids:
        S['car'] = tram.build_carriage(c_(0, 0, -CF), livery='odense_letbane'); close_carriage(); I = S['insp'] = hum('insp', 'insp_b'); human.dress_inspector(I, 'bus'); human.add_scanner(I); T_ = props.upgrade_scanner(I)
        for o in I['mesh'] + list(T_['root'].children_recursive):
            if 'scanner_pro_loop' in o.name: o.hide_render = True; o.hide_viewport = True      # its wrist strap hung in the air in this view
        T_['screen'].hide_render = True; T_['screen'].hide_viewport = True; w, L, th = props.SCANNER
        S['tscr'] = img_plane('insp_term', w * 0.74, L * 0.45, 'term.chk', T_['root'], (0, L * 0.05, th * 0.41 + 0.0026), (0, 0, 0), strength=1.25); I['mesh'].append(S['tscr'])
    # ---- the table with the vote
    if 'vote' in ids:
        wood = props.mat('table_wood', '#5a3d2a', 0.42, coat=0.25, rvar=0.5, rscale=6, bump=0.25, bscale=90); props.rbox('table', (1.6, 1.2, 0.04), wood, None, t_(0, 0.1, -0.02), r=0.01, seg=3, edge=0.004)
        box('table_floor', (30, 30, 0.1), t_(0, 0, -0.80), mat('tfloor', (0.02, 0.022, 0.026), 0.6)); S['letter'] = paper_sheet('letter', 0.17, 0.2404, 'letter', strength=0.12, curl=3, cuts=10)
        S['letter'].location = t_(0, 0.115, 0.0016); S['letter'].rotation_euler = (0, 0, 0.05); S['votes'] = []
        for i in range(5):
            V_ = {}; props._card_target(V_, 'vote%d' % i, None, t_((i - 2) * 0.071, -0.075, 0.0), (0, -math.pi / 2, 0), r=0.026, col='#dfe7ee', es=1.2, glow=0.05); S['votes'].append(V_)
        S['vl'] = [(light('t_key', 'SPOT', t_(-0.75, 0.75, 1.25), 0, (1.0, 0.85, 0.66), spot_size=0.75, spot_blend=0.7, shadow_soft_size=0.10), 95), (light('t_rim', 'AREA', t_(-0.9, 0.8, 0.8), 0, (0.6, 0.74, 1.0), size=0.6, shadow=False), 7)]
        for l, e in S['vl']: kit.aim(l, t_(0, 0.02, 0)); l.visible_glossy = False      # no lamp mirrored in the table
    # ---- the two trips: a model of the line on a board
    if 'price' in ids: model()
def close_carriage():
    """the kit's carriage is cut open on the camera's side. This camera stands in the aisle: the far side (wall, windows,
    seats, ceiling) is mirrored onto the open side and the low cut wall goes"""
    import bmesh
    y0 = plan.CAR[1]; bpy.context.view_layer.update(); n = 0
    for o in list(S['car']['root'].children_recursive):
        if o.type != 'MESH' or o.hide_render: continue
        mw = o.matrix_world.copy(); bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw)
        for f in bm.faces: f.tag = f.calc_center_median().y - y0 > 0.05
        keep = [f for f in bm.faces if f.tag]
        if keep and len(keep) > 0:
            b2 = bm.copy(); bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.calc_center_median().y - y0 <= 0.05], context='FACES')
            for v in b2.verts: v.co.y = 2 * y0 - v.co.y; v.co.z -= 0.003
            bmesh.ops.reverse_faces(b2, faces=b2.faces[:]); me = bpy.data.meshes.new(o.name + '_near'); b2.to_mesh(me); b2.free()
            for m in o.data.materials: me.materials.append(m)
            q = bpy.data.objects.new(o.name + '_near', me); bpy.context.scene.collection.objects.link(q); n += 1
        bm.free()
        low = [p for p in o.data.polygons if (mw @ p.center).y - y0 < -1.10 and (mw @ p.center).z > plan.CF - 0.029]
        if low:
            bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[p.index] for p in low], context='FACES'); bm.to_mesh(o.data); bm.free()
    S['outs'] = []      # the sunny street that rolls by outside
    for sy in (-1, 1): q = img_plane('outside%d' % sy, 96.0, 12.0, 'outside', None, (plan.CAR[0], y0 + sy * 7.0, 4.0), (math.pi / 2, 0, 0 if sy > 0 else math.pi), strength=4.0); S['outs'].append(q)
    print('CARRIAGE closed:', n, 'meshes mirrored')
def model():
    """a small model of the line: two tracks side by side, a toy tram on each, the four readers as rings"""
    board = props.mat('mdl_board', '#7f9a73', 0.8, rvar=0.3, rscale=5, bump=0.3, bscale=300); props.rbox('mdl_board', (1.5, 2.3, 0.05), board, None, m_(0, 0.05, -0.025), r=0.02, seg=4, edge=0.004)
    props.rbox('mdl_frame', (1.58, 2.38, 0.04), props.mat('mdl_wood', '#b98d5c', 0.5, coat=0.2, rvar=0.4), None, m_(0, 0.05, -0.036), r=0.03, seg=4, edge=0.004)
    box('mdl_floor', (30, 30, 0.1), m_(0, 0, -0.85), mat('mfloor', (0.03, 0.035, 0.045), 0.6)); bed = props.mat('mdl_bed', '#4a4f55', 0.7); steel = props.mat('mdl_rail', '#b9bcc0', 0.3, 0.9); plat = props.mat('mdl_plat', '#cfcabd', 0.7)
    S['dots'] = []
    for i, x in enumerate((-0.17, 0.17)):
        sx = -1 if i == 0 else 1; props.rbox('mdl_bed', (0.085, 2.1, 0.006), bed, None, m_(x, 0.05, 0.003), edge=0.001)
        for s in (-1, 1): props.rbox('mdl_rail', (0.004, 2.1, 0.004), steel, None, m_(x + s * 0.0245, 0.05, 0.008), edge=0.0005)
        for j, (y, miss) in enumerate(((-0.62, 0), (-0.05, 0), (0.05, i == 0), (0.62, 0))):
            if j != 2: props.rbox('mdl_plat', (0.12, 0.40 if j == 1 else 0.30, 0.012), plat, None, m_(x + sx * 0.108, 0.0 if j == 1 else y, 0.006), r=0.008, seg=3, edge=0.001)
            V_ = {}; props._card_target(V_, 'dot%d%d' % (i, j), None, m_(x + sx * 0.108, y, 0.012), (0, -math.pi / 2, 0), r=0.030, col='#dfe7ee', es=1.0, glow=0.0); S['dots'].append((V_, i, j, y, miss))
        T = tram.build_tram('Toy%d' % i, (0, 0, 0), livery='odense_letbane'); T['root'].scale = (0.0345,) * 3; T['root'].rotation_euler.z = UP; S['toys'].append((T, x))
        for o in T['root'].children_recursive:
            if o.type == 'LIGHT': o.hide_render = True; o.hide_viewport = True
    S['signs'] = []
    for x in (-0.17, 0.17):
        k = paper_sheet('kr', 0.30, 0.110, 'kr', strength=0.12, curl=2); k.location = m_(x * 2.2, 0.98, 0.105); k.rotation_euler = (math.radians(66), 0, 0); S['signs'].append(k)
        for s in (-1, 1): props.cyl('kr_leg', 0.003, 0.10, steel, None, m_(x * 2.2 + s * 0.10, 0.995, 0.045), seg=10)
    S['ml'] = [(light('m_key', 'AREA', m_(1.2, -0.9, 1.9), 0, (1.0, 0.92, 0.80), size=0.35), 48), (light('m_rim', 'AREA', m_(-1.3, 1.3, 1.1), 0, (0.6, 0.76, 1.0), size=0.8, shadow=False), 16)]
    for l, e in S['ml']: kit.aim(l, m_(0, 0, 0))
    import random; rn = random.Random(5); gr = props.mat('mdl_tree', '#4f7d3c', 0.9, rvar=0.5, rscale=40, bump=0.8, bscale=80); br = props.mat('mdl_trunk', '#6b4e36', 0.8); hs = [props.mat('mdl_h%d' % i, c, 0.7) for i, c in enumerate(('#b5674a', '#d9c49a', '#c9c6bd', '#8f4f3d'))]; rf = props.mat('mdl_roof', '#5b4038', 0.7)
    for i in range(26):
        s = rn.choice((-1, 1)); x, y = s * rn.uniform(0.40, 0.70), rn.uniform(-0.95, 1.1)
        if y > 0.78 or (abs(x) < 0.5 and y > 0.7): continue
        if i % 3 == 0: a, b_, h = rn.uniform(0.09, 0.14), rn.uniform(0.09, 0.16), rn.uniform(0.07, 0.13); props.rbox('mdl_house', (a, b_, h), rn.choice(hs), None, m_(s * 0.60, y, h / 2), edge=0.002); props.rbox('mdl_roof', (a * 1.05, b_ * 1.05, 0.014), rf, None, m_(s * 0.60, y, h + 0.006), edge=0.002)
        else: h = rn.uniform(0.03, 0.05); props.cyl('mdl_trunk', 0.004, h, br, None, m_(x, y, h / 2), seg=8); props.dome('mdl_crown', rn.uniform(0.022, 0.034), rn.uniform(0.05, 0.075), gr, None, m_(x, y, h * 0.7))

# ---------- the shots ----------
def park():
    for P in FIGS: P['root'].location = (0, 0, -100)
    for k in ('dl', 'vl', 'ml'):
        for l, e in S.get(k, []): l.data.energy = 0
    show_obj(S['man']['card'], True)
def lights(k):
    for l, e in S[k]: l.data.energy = e
def street(t, xa=None, da=0.0, xb=None, db=0.0, a='idle', b='idle'):
    env('day'); sun_to(SUN); tram.pose_train(S['TA'], ROOT_A if xa is None else xa, da); tram.pose_train(S['TB'], ROOT_B if xb is None else xb, db); rd(S['RA'], a); rd(S['RB'], b)
def waiter(i, key, xy, face_, mood, seed, look_, floor_z=PT, **kw):
    P = S['oth'][i]; a, b = SPAN[key]; w = cached((key, i), lambda: waiting.stand(P, xy, face_, b - a + 2.5, mood, seed=seed, look=look_, floor_z=floor_z, **kw)); w.pose(P, tl[0] - a + 0.8)
tl = [0.0]
def s_hook(t):
    street(t, 60.0, 0, 70.0, 0, a='out' if on(t, 'hookBeep') else 'idle'); pt, n = ring_pt(S['RA'])
    play(cached('hook', lambda: tap_stand(S['man'], [(C['hookBeep'], tuple(pt), tuple(n), 1.9)], MA, UP, -1.6, 6.0)), t)
def s_board(t):
    street(t, None, 1.0, 70.0, 0, a='in' if on(t, 'boardTap') else 'idle')
    play(cached('board', lambda: tap_walk(S['man'], S['RA'], MA, UP, C['boardTap'], 0.30)), t); waiter(0, 'board', (7.4, -5.6), 2.4, 'calm', 4, {'bus': (MA[0], -3.0, 1.5)})
def s_change(t):
    a, b = SPAN['change']; street(t, ROOT_A + 7 + 34 * cam.e_in(rm(t, 4.2, 8.4)) * 1.2, 0, None, 1.0)
    w = cached('change', lambda: travel.go(S['man'], [(CROSS + 0.1, -5.0), (CROSS + 0.1, 5.2)], face_end=UP, t_go=0.2, speed=1.35, seed=3, ground=ground_cross)); w.pose(S['man'], t - a + 1.9)
def s_tap(t):
    street(t, 75.0, 0, None, 1.0, b='out' if on(t, 'tapBeep') else 'idle'); sun_to(TAPSUN); pt, n = ring_pt(S['RB'])
    play(cached('tap', lambda: tap_stand(S['man'], [(C['tapBeep'], tuple(pt), tuple(n), 1.6)], MB, -UP, 6.0, 6.0, start=2.0)), t); waiter(1, 'tap', (-0.6, 5.2), -2.2, 'phone' if S['oth'][1].get('ph') else 'watch', 7, {'bus': (-3.0, 2.5, 1.6)})
def s_oldnew(t):
    env('dark'); lights('dl'); rd(S['RO'], 'ok' if on(t, 'oldBeep') else 'idle'); rd(S['RN'], 'out' if on(t, 'newBeep') else 'idle')
    def mk():
        (p0, n0), (p1, n1) = ring_pt(S['RO']), ring_pt(S['RN'])
        return tap_stand(S['man'], [(C['oldBeep'], tuple(p0 + n0 * 0.014), tuple(n0), 0.30), (C['newBeep'], tuple(p1 - Vector((GAP, 0, 0))), tuple(n1), 1.6)], d_(-0.40, -0.34, 0)[:2], UP, 9.3 - 1.0, 8.5, floor_z=0.0)
    play(cached('oldnew', mk), t); S['man']['root'].location.x += GAP * cam.e_io(rm(t, C['toNew'] - 0.05, C['toNew'] + 0.75))      # he steps along with the camera (feet out of the picture)
def hold_term(P, raise_=1.0, target=None, up=0.15, fwd=0.34, out=0.10):
    """human.hold_scanner with the raised point just under his line of sight (from the inspector Reel)"""
    H = human; side = P.get('scanner_side', 'r'); sgn = 1 if side == 'l' else -1; rest = P['rest']; sh = H._torso(P, rest['upperarm_' + side]); e = H.eye(P)
    C1 = sh + Vector((fwd, -sgn * out, -0.13 + up)) * (P['leg'] / 0.9); tb = H._body_mw(P).inverted() @ Vector(target); r1 = H._frame((tb - C1).normalized(), (e - C1).normalized()); r3, co = H._scanner_hand(P, side, r1)
    H._arm_to(P, side, C1 - r3 @ co, r3, Vector((-0.25, sgn * 0.55, sh.z - 0.5)), free=(r3 @ (P['scanner'].rotation_euler.to_matrix() @ Vector((0, 1, 0))), C1, 25.0)); style = H._scanner_fingers(P, side, 0.85); H._fit(P, side, P['scanner'], style)
    if style == 'terminal': H._wrap_thumb(P, side, P['scanner'], P.get('scanner_size', H.SCANNER), H.SCAN_T, taper=0.85, inset=0.009, deep=0.02, drop=0.012, round_all=True)
HC = dict(zip(('aim', 'height', 'reach'), [float(x) for x in os.environ.get('R28_HC', '0,0.25,0.75').split(',')]))
def s_insp(t):
    env('inside')
    for q in S['outs']: q.location.x = plan.CAR[0] - 20.0 + 9.0 * (t - 14.3)      # the tram rolls on
    I, man = S['insp'], S['man']; a, b = SPAN['insp']; sw = 0.006 * math.sin(t * 1.9) + 0.003 * math.sin(t * 4.3); xi, xm = Vector(i_(0.62, 0.02 + sw, 0)), Vector(i_(-0.62, 0.05 + sw, 0))
    human.pose(I, xi, math.pi, t, walk_k=0.0, arms='keep_r', bend=0.06, idle=0.5)
    with human.kept_grip(I, 'r', 'term'): hold_term(I, 1.0, target=tuple(xm + Vector((0, 0, 0.95))))
    human.look(I, 0.22, 0.0); human.pose(man, xm, 0.0, t, walk_k=0.0, arms='keep', idle=0.7)
    with human.kept_grip(man, 'r', 'card'): human.hold_card(man, 1.0, **HC)
    H = human; sh = H._torso(man, man['rest']['upperarm_l']); H._arm_to(man, 'l', sh + Vector((0.07, 0.10, -0.50)), H._frame(Vector((0.12, 0.0, -1.0)), Vector((0.0, -1.0, 0.0))), Vector((-0.40, 0.45, sh.z - 0.30))); human.relax(man, 'l')
    human.look(man, lerp(0.16, 0.02, eio(rm(t, C['red'] + 0.25, C['red'] + 0.65))), 0.0); show(S['tscr'], 'term.red' if on(t, 'red') else 'term.chk')
    for i, (x, f) in enumerate(((-2.6, 0.0), (-3.9, 0.0))):
        P = S['oth'][i]; human.sit(P, c_(x, 0.80, 0.42), -UP, t, floor_z=CF, hands='lap'); human.look(P, 0.05, 0.35)
def s_vote(t):
    env('dark'); lights('vl')
    for i, V_ in enumerate(S['votes']):
        g = C['green'] + 0.16 * i; r = C['redv'] + 0.14 * (i - 2); k = 'g' if i < 2 and tq(t) >= g - 1e-6 else 'r' if i >= 2 and tq(t) >= r - 1e-6 else None; lit(V_, k)
def lit(V_, k):
    if V_.get('cur', 0) == k: return
    V_['cur'] = k; c = Vector(props._c({'g': '#25e07a', 'r': '#ff3322', None: '#dfe7ee'}[k])); b = V_['ring_mat'].node_tree.nodes['Principled BSDF']
    for n in ('Emission Color', 'Base Color'): b.inputs[n].default_value = (*c, 1)
    b.inputs['Emission Strength'].default_value = 0.5 if k is None else 5.0
    if V_.get('glow'): V_['glow'].data.color = tuple(c); V_['glow'].data.energy = 0.0 if k is None else 0.08
def s_price(t):
    env('dark'); lights('ml'); u = cam.e_io(rm(t, C['trip'], 22.3)); y = -0.62 + 1.24 * u
    for T, x in S['toys']: tram.pose_train(T, 0, 0); T['root'].location = m_(x, y + 0.0345 * 11, 0.0345 * 0.30 + 0.010)
    for V_, i, j, dy, miss in S['dots']: lit(V_, ('r' if miss else 'g') if y >= dy - 0.012 else None)
def s_tip(t):
    street(t, None, 1.0, 70.0, 0, a='in' if on(t, 'tip2') else 'out' if on(t, 'tip1') else 'idle'); pt, n = ring_pt(S['RA'])
    play(cached('tip', lambda: tap_stand(S['man'], [(C['tip1'], tuple(pt), tuple(n), 0.28), (C['tip2'], tuple(pt), tuple(n), 1.6)], MA, UP, 21.9, 7.0, start=1.0)), t); waiter(0, 'tip', (-0.4, -5.3), 0.9, 'calm', 9, {'bus': (MA[0], -3.0, 1.5)})
def s_send(t):
    street(t, ROOT_A + 46 * cam.e_in(rm(t, C['go'], 32.0)), 1 - rm(t, 25.9, C['go']), 70.0, 0, a='in'); waiter(0, 'send', (6.6, -5.5), 1.9, 'calm', 12, {'bus': (12.0, -3.0, 1.5)})
SCENE = {'hook': s_hook, 'board': s_board, 'change': s_change, 'tap': s_tap, 'oldnew': s_oldnew, 'insp': s_insp, 'vote': s_vote, 'price': s_price, 'tip': s_tip, 'send': s_send}

def eye_pt(P): pb = P['arm'].pose.bones; return P['arm'].matrix_world @ ((pb['eye_l'].head + pb['eye_r'].head) * 0.5)
def pose(scene, *args):
    t = scene.frame_current_final / FPS; sid = kit.shot_at(TL['shot_list'], t)[0]; tl[0] = t; park(); SCENE[sid](t); bpy.context.view_layer.update(); man = S['man']
    if sid == 'insp': I = S['insp']; face.life(man, t, look_at=S['tscr'].matrix_world.translation if t < C['red'] + 0.35 else eye_pt(I)); face.life(I, t, look_at=S['tscr'].matrix_world.translation)
    c = cam.at(CAMS, t)
    if os.environ.get('R28_CAM'): v = [float(x) for x in os.environ['R28_CAM'].split(',')]; c = (tuple(v[:3]), tuple(v[3:6]), v[6], 16.0, tuple(v[3:6]), 0.0)
    for P in FIGS:
        hh = P['root'].location.z > -50 and (Vector(c[0]) - human.eye_world(P)).length < 0.42
        if P.get('hh') != hh: human.hide_head(P, hh); P['hh'] = hh
    aim(S['cam'], c[0], c[1], c[2], c[3], c[4], t, shake=c[5]); bpy.context.view_layer.update()
    if os.environ.get('R28_RAY'):
        u, v = [float(x) for x in os.environ['R28_RAY'].split(',')]; fr = [S['cam'].matrix_world @ c_ for c_ in S['cam'].data.view_frame(scene=scene)]; o_ = S['cam'].matrix_world.translation
        pt = fr[3] + (fr[0] - fr[3]) * u + (fr[2] - fr[3]) * v; r = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), o_, (pt - o_).normalized()); print('RAY', r[0], r[1], r[4])
    for P in FIGS:
        if P['root'].location.z > -50 and sid in ('insp', 'board', 'tap', 'tip'): human.face_light(P, S['cam'], 0.3 if sid == 'insp' else 0.8)
        elif P.get('face_light'):
            for L in P['face_light']: L.data.energy = 0
    if 'check' in kit.argv:
        for Q in FIGS:
            if Q['root'].location.z < -50: continue
            if Q.get('held'):
                r = human.hand_check(Q)
                if r['hits']: LOG.setdefault('hand', []).append([round(t, 3), Q['root'].name, r['hits']]); print('HAND', round(t, 3), Q['root'].name, {k: v for k, v in r['per'].items() if v})
            r = limits.check(Q)
            if r['over']: LOG.setdefault('limits', []).append([round(t, 3), Q['root'].name, r['joints']]); print('LIMIT', round(t, 3), Q['root'].name, r['joints'])
if __name__ == '__main__':
    import jitter
    pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id')); run_long(build, pose, RENDERS, HERE)
    if kit.argv and kit.argv[0] == 'check': print('LIMITS', len(LOG.get('limits', [])), 'frames over;', 'HANDCHECK', len(LOG.get('hand', [])), 'frames with hits')
