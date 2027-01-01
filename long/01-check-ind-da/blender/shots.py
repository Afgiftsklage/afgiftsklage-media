# long/01-check-ind-da/blender/shots.py: the Danish long video "Check ind i appen, før du stiger på" as Blender plates.
# The Reels look (pipeline3d/longform/lkit.py on kit.py, EEVEE) at 1920x1080. Every move is cued from the voice
# (../remotion/src/timeline.json: shots, cues, word times). Remotion draws the captions, numbers, dial and stamps on top.
# Direction (Mads, 2 Dec 2026): cinema quality like the Reels; people walk with steps and take one more step up into the
# vehicle; the vehicle waits until they are on; the phone faces the person (over-the-shoulder shots show its screen);
# every number lands with a slam; nothing floats; the camera always moves a little.
#   python shots.py -- list
#   python shots.py -- still 50 8 hook@1.5 tri1.bus@18.0 field3@115
#   python shots.py -- anim 100 16 all            (on the PC: blender -b --python shots.py -- anim 100 16 all)
import os, sys
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, _D)                      # camplan.py lives next to this file (Blender's --python doesn't add it)
os.environ.setdefault('SEQMB_ONCE', 'caseC:2329')   # the runner on main defaults to none; caseC 2329 swaps 'Check ind' inside the shutter
import subs; subs.load()              # lkit with a better count of the sub-renders for motion blur
from lkit import *
import lf
import acting
import people                               # real people (pipeline3d/humans) behind the pawn calls; DA_HUMANS=0 = pawns
PROPS = os.environ.get('DA_PROPS', '1') != '0'   # the real-looking readers (pipeline3d/props, Mads yes 10 Dec 2026)
if PROPS:
    sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props'))
    import props as rprops
HUMANS = people.ON
if HUMANS:
    figure = people.person; pose_pawn = people.pose_pawn; pose_arm = people.pose_arm; walk = people.walk
    board = people.board; build_pawn = people.build_pawn; slim = people.slim; dress_inspector = people.dress_inspector; phone_state = people.phone_state
HERE = _D
kit.K.setdefault('city', 0.0)   # pro look (look=1): keep the kit buildings; the city photo alone leaves an empty wet plain in shots that look down the street
load_timeline(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json'))
kit.configure(dur=TL['duration'], workdir=HERE, seed=11)
tex_dir(os.path.join(HERE, 'tex'))
C = TL['cues']
def W(key, w, n=0): return word(key, w, n)
def L0(key): return line(key)[0]
def L1(key): return line(key)[1]

# ---------- render ids: one picture, three panes (bus | train | metro) or two columns ----------
RENDERS = {}
for sid, a, b in TL['shot_list']:
    lay = TL['layout'][sid]
    if lay == 'tri':
        for m in ('bus', 'train', 'metro'): RENDERS[f'{sid}.{m}'] = (sid, 'tri')
    elif lay == 'cmp':
        for m in ('L', 'R'): RENDERS[f'{sid}.{m}'] = (sid, 'cmp')
    else: RENDERS[sid] = (sid, 'main')

# ---------- places ----------
STOP = Vector((2.85, -4.45, 0.15))          # where you wait for the bus's front door (bus at x = 0)
KERB = Vector((2.85, -3.45, 0.15))
INBUS = Vector((2.85, -2.35, 0.15))
MODES = {
    'bus':   dict(wait=STOP, edge=KERB, inside=INBUS, face=math.radians(90), step=0.2, floor=0.32),
    'train': dict(wait=RO + Vector((3.4, -3.0, 0)), edge=RO + Vector((3.4, -1.85, 0)), inside=RO + Vector((3.4, -0.9, 0)), face=math.radians(90), step=0.05, floor=0.05),
    'metro': dict(wait=MO + Vector((0.0, 1.7, 0)), edge=MO + Vector((0.0, 0.5, 0)), inside=MO + Vector((-0.1, -1.1, 0)), face=math.radians(-90), step=0.06, floor=0.06),
}
ENVOF = {'bus': 'day', 'train': 'rail', 'metro': 'metro'}
RA = Vector((-0.9, -0.75)); RB = Vector((2.0, -0.55))     # the two readers in the bus interior (local)
FL = 0.45                                                  # bus interior floor (local z)
AISLE_IN = [Vector((3.2, -0.3, FL)), Vector((2.55, -0.02, FL)), Vector((-0.2, -0.08, FL))]   # down the aisle middle, clear of both reader poles
TAP_D = 0.98                                               # where you stand to tap: the hand reaches the reader, not into it
if HUMANS: TAP_D = 0.5                                     # a real arm reaches ~0.6 m from the shoulder

# ---------- which sets a render needs ----------
def sets_for(rid):
    sid = RENDERS[rid][0]
    if '.' in rid:
        m = rid.split('.')[1]
        return {'bus': {'bus'}, 'train': {'rail'}, 'metro': {'metro'}, 'L': {'busin'}, 'R': {'metro'}}[m]
    need = set()
    if sid in ('hook', 'case1', 'caseA', 'caseB', 'caseC', 'caseD', 'log2', 'rule2', 'no2b', 'yes2', 'buy5', 'land5', 'bus11', 'end'): need |= {'bus'}
    if sid in ('hook', 'case1', 'caseA', 'caseB', 'caseC', 'caseD', 'why3', 'no2a', 'slow3', 'late4', 'won4', 'lost4', 'tips4', 'dead6', 'fyn6'): need |= {'busin'}
    if sid in ('tr1', 'glemt8', 'zone7', 'add7'): need |= {'rail'}
    if sid in ('me1',): need |= {'metro'}
    if sid.startswith('field') or sid in ('movia10', 'dsb10', 'not10'): need |= {'stage'}
    if sid in ('bus11', 'end'): need = (need - {'bus'}) | {'busin'}     # the ending: her in her seat inside the bus (22 Dec swarm)
    if not need or sid in ('hook', 'log2', 'fyn6'): need |= {'desk'}
    return need

FIGS = []
def fig(name, m, **kw):
    P = figure(name, m, **kw); FIGS.append(P); return P
def pad_of(hb):
    """the tap pad of a reader (world, this frame)"""
    R = READER.get(hb.name)
    if R is not None:     # the props tap point (3 cm out of the ring) + 5 mm: the card rests on the lens dome
        return wmat(R['tap']).translation + pad_n(hb) * 0.005
    return wmat(hb) @ Vector((0.06, 0.0, -0.09))
def pad_n(hb):
    """world direction out of a real reader's card ring (the stander's ring is tilted)"""
    return (wmat(READER[hb.name]['tap']).to_3x3().normalized() @ Vector((1.0, 0.0, 0.0))).normalized()
READER = {}     # old reader housing name -> the props reader that replaced it
def real_reader(hb, scr, kind, parent, loc, face):
    """swap one of our box readers for a real-looking one (pipeline3d/props). Our screen plane (with its story images:
    'Fejl', 'Starter', 'OK' ...) moves onto the new reader's display and shrinks to its size; the prop's own display
    image is hidden. The old housing and pole go under the floor."""
    if not PROPS: return None
    for o in bpy.data.objects:
        if o.name.startswith(hb.name + '_pole') or o is hb: o.location = (o.location.x, o.location.y, -100)
    if kind == 'pole': R = rprops.pole_reader(loc, face, z=1.17, pole_h=1.95, name=hb.name + '_real')
    else: R = rprops.stander(loc, face, 'in', name=hb.name + '_real')
    R['root'].parent = parent
    w0, h0 = 0.19, 0.14; im = R['screen']; d = im.dimensions
    w1, h1 = (d.y, d.z) if d.y > 0 else (0.086, 0.064)
    for v in scr.data.vertices: v.co.x *= w1 / w0; v.co.y *= h1 / h0
    scr.parent = R['screen_e']; scr.location = (0.003, 0, 0); scr.rotation_euler = (math.radians(90), 0, math.radians(90))
    im.hide_render = True
    READER[hb.name] = R; R['scr'] = scr
    return R
def reader_screen(hb):
    """world centre of a reader's display (for the cameras that zoom in on it)"""
    R = READER.get(hb.name)
    return wmat(R['screen_e']).translation if R is not None else None
def tap_to(P, hb, k):
    """a real person holds the card flat on the reader's pad (k 0..1); pawns keep their reach ramp"""
    if not P.get('human'): return
    if acting.REC is not None and k > 0.25: acting.note_tap(P)
    R = READER.get(hb.name)
    if R is None: P['tap'] = (pad_of(hb), k)
    else: P['tap'] = (pad_of(hb), k, pad_n(hb))      # the card lies flat on the ring
def park_all():
    people.reset()
    for P in FIGS:
        P.pop('tap', None)
        P['root'].location = (0, 0, -100); P['root'].scale = (1, 1, 1)
    for o in S.get('props', []): o.location = (0, 0, -100)
    if 'in' in S:
        S['in']['card'].location = (0, 0, -40); show(S['in']['sA'], 'reader.idle'); show(S['in']['sB'], 'reader.idle')
    if 'm_card' in S: card_in_hand(S['m_you'], False)
    if 'in_card' in S: card_in_hand(S['in_you'], False)

def card_in_hand(P, on):
    """swap the phone for the Basiskort in her hand (by scale only: nothing but transforms change while rendering)"""
    if P.get('human'): return people.card_in_hand(P, on)
    tiny = (1e-4, 1e-4, 1e-4)
    L = LAYERS.get(P['screen'].name, {P['screen'].get('tex'): P['screen']}); cur = P['screen'].get('cur', P['screen'].get('tex'))
    for o in P['ph'].children:
        if o.name.startswith(('m_card', 'in_card')): o.scale = (1, 1, 1) if on else tiny
        elif '_scr' in o.name: o.scale = tiny if (on or L.get(cur) is not o) else (1, 1, 1)
        elif not (o.name.endswith(('_hand', '_thb')) or '_fng' in o.name): o.scale = tiny if on else (1, 1, 1)

def build(ids, mblur):
    need = set()
    for rid in ids:
        need |= sets_for(rid)
        # a camera that carries on from the shot before asks that shot where it ended (prev_end), so its set has to be here
        # too: card3 alone (the PC renders one id per process) stopped on log2's missing street
        prv = camplan.cont_prev(rid, list(RENDERS))
        if prv: need |= sets_for(prv)
    LOG['sets'] = sorted(need)
    base16(mblur)
    lf.extra_materials()
    M['uni'] = M.get('uni') or mat('uni2', srgb('#1f3550'), 0.5)
    M['pS'] = M.get('pS') or mat('pS', srgb('#8a4b32'), 0.5)          # the man on the seat (people.CAST)
    S['props'] = []
    if 'bus' in need:
        S['bus'] = build_bus('Bus'); open_bus_doors(S['bus']); people.window_people(S['bus'])
        for nm, mm, h in (('you', 'you', 1.0), ('man', 'pB', 1.0), ('teen', 'pC', 0.86), ('run', 'pD', 1.0)):
            S['st_' + nm] = fig('st_' + nm, M[mm], scarf=(nm == 'you'), phone=True, h=h)
        S['st_insp'] = fig('st_insp', M['uni']); dress_inspector(S['st_insp'])
        S['st_wait'] = [fig('st_w%d' % i, M[mm]) for i, mm in enumerate(('pE', 'pB'))]
    if 'busin' in need:
        I = set_bus_inside(); S['in'] = I
        if HUMANS: people.driver(I, I['shake'])
        real_reader(I['rA'], I['sA'], 'pole', I['shake'], (RA.x, RA.y, FL), 0.0)
        real_reader(I['rB'], I['sB'], 'pole', I['shake'], (RB.x, RB.y, FL), math.pi)
        for nm, mm, h in (('you', 'you', 1.0), ('man', 'pB', 1.0), ('teen', 'pC', 0.86), ('run', 'pD', 1.0), ('sit', 'pS', 0.72)):   # 23 Dec: a man, the voice says so (was the woman in the camel suit)
            P = fig('in_' + nm, M[mm], scarf=(nm == 'you'), phone=True, h=h); P['root'].parent = I['shake']; S['in_' + nm] = P
            if nm == 'sit' and P.get('human'): P['seated'] = True; P['floor_z'] = FL
        if 'card' not in M: M['card'] = mat('card', (0.92, 0.92, 0.9), 0.4, emit=(1, 1, 0.97), es=0.25)
        ic = empty('in_card', (-0.004, 0.0, 0.0), S['in_you']['ph']); S['in_card'] = ic     # her Basiskort, held like the phone
        cs = 0.43 if HUMANS else 1.0                                                        # real size in a real hand
        box('in_card_b', (0.008 * cs, 0.2 * cs, 0.13 * cs), (0, 0, 0), M['card'], ic, bevel=0.006 * cs)
        box('in_card_s', (0.009 * cs, 0.2 * cs, 0.025 * cs), (0, 0, 0.037 * cs), M['scarf'], ic)
        ic.scale = (1e-4, 1e-4, 1e-4)
        S['in_insp'] = fig('in_insp', M['uni']); dress_inspector(S['in_insp']); S['in_insp']['root'].parent = I['shake']
        if HUMANS and PROPS:      # his terminal: he types the note on it (caseD; before, a loose sheet of paper hung in the air)
            people.human.add_scanner(S['in_insp']); rprops.upgrade_scanner(S['in_insp'])
            S['in_insp']['scanner'].name = 'in_insp_scanner'      # as with phones and cards: the same name in every build (insp_b_scanner, insp_b.001_scanner), or the kept grip stops caseD when it is built alone
        # the ending (bus11, end): a low warm sun through the far windows onto her seat. A prop: park_all puts it 100 m
        # under the set every frame, so it lights only the shots that place it
        sun = light('in_endsun', 'AREA', (0, 0, -100), 70.0, (1.0, 0.72, 0.46), I['shake'], size=1.0, shadow=True)
        S['in_endsun'] = sun; S['props'].append(sun)
        pad = box('in_pad', (0.13, 0.03, 0.17), (0, 0, -100), M['paper'], I['shake'], bevel=0.005); S['in_pad'] = pad; S['props'].append(pad)
        bag = box('in_bag', (0.5, 0.3, 0.38), (0, 0, -100), M['dark'], I['shake'], bevel=0.06); S['in_bag'] = bag; S['props'].append(bag)
        for (sx, sy), mm in zip(((-2.3, 0.82), (1.5, 0.82), (-3.2, -0.78)), ('pC', 'pB', 'pD')):
            e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = I['shake']; slim(e)
            if e.get('human'): e['floor_z'] = FL; pose_pawn(e, (sx - 0.04, sy, 0.87))      # on the cushion, facing forward
            else: pose_pawn(e, (sx + 0.08, sy - math.copysign(0.04, sy), 0.88))
        if HUMANS:      # real legs reach further than a pawn's: the pole in front of the left seat row moves 15 cm forward
            for o in I['shake'].children:
                if o.name.startswith('in_pole') and abs(o.location.x + 1.7) < 0.01 and abs(o.location.y - 0.62) < 0.01:
                    o.location.x = -1.55
    if 'metro' in need:
        lf.build_station(o=MO)
        rd = empty('m_reader_root', MO); S['m_reader'], S['m_rscr'] = build_reader('m_rd', rd, 1.25, 1.05, math.radians(90), z0=0.0, pole=1.6)
        real_reader(S['m_reader'], S['m_rscr'], 'stand', rd, (1.25, 1.05, 0.0), math.radians(90))
        S['m_you'] = fig('m_you', M['you'], scarf=True, phone=True)
        # a Basiskort in the same hand (shown instead of the phone when she taps the platform reader)
        if 'card' not in M: M['card'] = mat('card', (0.92, 0.92, 0.9), 0.4, emit=(1, 1, 0.97), es=0.25)
        mc = empty('m_card', (-0.004, 0.0, 0.0), S['m_you']['ph']); S['m_card'] = mc
        cs = 0.43 if HUMANS else 1.0
        box('m_card_b', (0.008 * cs, 0.2 * cs, 0.13 * cs), (0, 0, 0), M['card'], mc, bevel=0.006 * cs)
        box('m_card_s', (0.009 * cs, 0.2 * cs, 0.025 * cs), (0, 0, 0.037 * cs), M['scarf'], mc)
        mc.scale = (1e-4, 1e-4, 1e-4)
        S['m_wait'] = [fig('m_w%d' % i, M[mm]) for i, mm in enumerate(('gLav', 'gCoral', 'gTeal'))]
    if 'rail' in need:
        R = set_rail(); open_rail_doors(R['train']); S['rail'] = R
        S['r_you'] = fig('r_you', M['you'], scarf=True, phone=True)
        S['r_wait'] = [fig('r_w%d' % i, M[mm]) for i, mm in enumerate(('pB', 'pE'))]
        P = fig('rc_you', M['you'], scarf=True, phone=True); P['root'].parent = R['car']['shake']; S['rc_you'] = P
        for (sx, sy), mm in zip(((-3.95, 0.72), (1.75, 0.72), (-2.65, 0.72)), ('pE', 'pB', 'pC')):
            e = build_pawn('ex_rc', M[mm], h=0.72); e['root'].parent = R['car']['shake']; slim(e); pose_pawn(e, (sx, sy, 0.88), 0.0 if sx < -3 else math.pi)     # 23 Dec: the man at 1.75 sat with his legs through the back rest
    if 'stage' in need:
        # the 253 decisions (checked sheet of 17 Dec 2026, Aug 2025 - Oct 2026; was 216 before 22 Dec): 23 x 11
        S['st'] = set_stage({'f216': (23, 11, NDEC, (0, 0, 0), 1.12), 'f100': (10, 10, 100, (60, 0, 0), 1.12)})
        # the decisions in reading order: column by column, front to back (the groups are bands of neighbours)
        F = S['st']['f216']; S['idx'] = {}
        # scattered: each reason group is spread over the whole field, not a block (Mads 6 Dec: the random
        # pointing-out "seemed more genuine")
        keys = sorted(F['tok']); random.Random(216).shuffle(keys)
        for i in range(NDEC): S['idx'][i] = F['tok'][keys[i]]
    if 'desk' in need:
        S['dk'] = set_desk()
        # each slip carries its own case print (make_tex.py); [4] = 750 kr., [5] = 1.100 kr. (Vestdanmark from 2027, price9)
        S['slips'] = [slip('sl%d' % i, n) for i, n in enumerate(('slip1000', 'slip1000b', 'slip1000c', 'slip1000d'))] + [slip('sl750', 'slip750'), slip('sl1100', 'slip1100')] \
            + [slip('sl' + n, 'slip' + n) for n in ('1000fyn', '1000pend', '1000ny', 'rykker')]     # 6-9 (1 Jan 2027): always add at the end, steady.json counts them
        S['props'] += S['slips']
        S['cards'] = {k: img_plane('card_' + k, 0.54, 0.34, 'cards.' + k, strength=0.6) for k in ('basis', 'pendler')}
        for o in S['cards'].values(): box(o.name + '_b', (0.54, 0.34, 0.006), (0, 0, -0.004), M['dark'], o, bevel=0.002); S['props'].append(o)
        S['card_dim'] = img_plane('card_pendlerdim', 0.54, 0.34, 'cards.pendler', strength=0.12); box('card_pendlerdim_b', (0.54, 0.34, 0.006), (0, 0, -0.004), M['dark'], S['card_dim'], bevel=0.002); S['props'].append(S['card_dim'])
        ph = empty('dk_phone', (0, 0, -100)); box('dkp_body', (0.21, 0.42, 0.024), (0, 0, 0), M['phone'], ph, bevel=0.014)
        S['dk_scr'] = img_plane('dkp_scr', 0.19, 0.4, 'phone.ticket', ph, (0, 0, 0.0125), strength=1.3)
        S['dk_pl'] = light('dkp_l', 'POINT', (0, 0, 0.25), 8, (0.75, 0.85, 1.0), ph, shadow=False)
        S['dk_phone'] = ph; S['props'].append(ph)
        if HUMANS and any(RENDERS[r][0] == 'write10' for r in ids):
            # her, at the desk (22 Dec swarm, ch9to11): the desk props are about 2.6 x real size (the phone is 42 cm tall),
            # so she sits at their scale. The top camera is at her eyes, so only her right arm and hand come into the
            # picture, from below: she slides the slip in beside the phone on "Vedlæg det, du har"
            S['dk_you'] = fig('dk_you', M['you'], scarf=True)
        S['coins'] = []
        for k in range(6):
            co = cyl('coin%d' % k, 0.05, 0.012, (0, 0, -100), M['coin'] if 'coin' in M else mat('coin', srgb('#e9b949'), 0.3, 0.8, emit=srgb('#e9b949'), es=0.15), verts=24)
            S['coins'].append(co); S['props'].append(co)

# ---------- small pieces ----------
def inbus(v): return BO + Vector(v)
def _clear(cam, ph, head, r, need):
    """push the camera sideways (and a little up) until the line to the phone passes clear of the head"""
    def ok(s):
        c = cam + (r * 0.04 + Vector((0, 0, 0.012))) * s
        ab = ph - c; k = max(0.0, min(1.0, (head - c).dot(ab) / ab.length_squared))
        return (c + ab * k - head).length >= need and (c - head).length >= need * 1.3
    if ok(0.0): return cam
    lo, hi = 0.0, 40.0                       # continuous (bisection), not 4 cm steps: stepping made the camera jump
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        if ok(mid): hi = mid
        else: lo = mid
    return cam + (r * 0.04 + Vector((0, 0, 0.012))) * hi
# ...... phone screens square to the camera (Mads 10 Dec, PC checklist: "the phone faces the camera squarely, not tilted,
# so the viewer clearly sees what's happening, and the screen content is sharp and readable"). The screen faces her eyes,
# and her big pawn head (r 0.27) sits on that line, so no camera outside her head sees it square. Every over-the-shoulder
# phone shot is now her point of view: the camera on the screen's normal at her eyes, her own head hidden from the camera
# (it still casts its shadow), her hand and arm holding the phone, one eased push in. Roll is matched to the screen's long
# edge. DA_POV=0 brings back the old over-the-shoulder camera.
POV = os.environ.get('DA_POV', '1') == '1'
POVCAM = [None]
TILT = (float(os.environ.get('DA_TILT_YAW', '13')), float(os.environ.get('DA_TILT_PITCH', '5')))   # degrees off square
CAMSHIFT = [0.0, 0.0]  # lens shift x, y: moves the phone in the picture without turning it (portrait panes: low, the vehicle above;
                       # main frame: to the side the shot's captions and panels leave free, see POV_CX)
CURSID = [None]
POV_CX = {'slow3': 420, 'tips4': 1500, 'buy5': 420, 'dead6': 420, 'rule2': 1650, 'glemt8': 450, 'add7': 1650,
          'won4': 700, 'fyn6': 500}   # where the phone's centre sits (px of 1920) in shots whose overlays need the middle
POVUP = [None]            # this frame's screen 'up' (set by pov(), used after aim() to level the picture on the screen)
def _sensor_h():
    r = bpy.context.scene.render; return 36.0 * r.resolution_y / r.resolution_x if r.resolution_x >= r.resolution_y else 36.0
def pov(P, u=0.0, fill=0.5, push=0.06, fstop=4.0, shift=0.0, cx=None):
    """her point of view of the phone in her hand: square on, the screen `fill` of the frame height at the start"""
    acting.mark_pov(P)
    mw = wmat(P['ph']); R = mw.to_3x3().normalized()
    n = (R @ Vector((-1, 0, 0))).normalized(); c = mw @ Vector((P.get('scr_off', -0.0145), 0, 0))
    hc = wmat(P['head']).translation
    lo, hi = (0.32, 0.55) if P.get('human') else (0.5, 0.72)      # a real person holds the phone ~0.4 m from the eyes
    s0 = max(lo, min(hi, (hc - c).dot(n)))
    s = s0 * (1.0 - push * eio(u))
    lens = s0 * _sensor_h() / (P.get('scr_h', 0.38) / fill)
    POVUP[0] = up = (R @ Vector((0, 0, 1))).normalized()
    side = up.cross(n).normalized()                       # the picture's right (her thumb side)
    yw, pt = math.radians(TILT[0]), math.radians(TILT[1])  # a slight natural tilt (Mads, corrected 10 Dec): from a little
    d = (n * math.cos(yw) + side * math.sin(yw)); d = (d * math.cos(pt) + up * math.sin(pt)).normalized()   # right and above
    cam = c + d * s; POVCAM[0] = cam.copy()
    if cx is None: cx = POV_CX.get(CURSID[0], 960)
    CAMSHIFT[0] = (960 - cx) / 1920.0 if shift == 0.0 else 0.0; CAMSHIFT[1] = shift
    return tuple(cam), tuple(c), lens, fstop, tuple(c), 0.25
def wmat(o):
    """o's world matrix from this frame's own transforms (matrix_world is not updated inside the frame handler)"""
    m = o.matrix_basis.copy()
    while o.parent is not None:
        m = o.parent.matrix_basis @ o.matrix_parent_inverse @ m; o = o.parent
    return m
def holder(ph):
    """the figure whose phone is nearest the point (within 0.6 m)"""
    best = None; bd = 0.6
    for v in S.values():
        if isinstance(v, dict) and 'ph' in v and 'head' in v:
            d = (wmat(v['ph']).translation - ph).length
            if d < bd: best, bd = v, d
    return best
def level_on_screen(cam, w=1.0):
    """after aim(): turn the camera about its own axis so the screen's long edge is upright in the picture (w: how much,
    so a camera carried in from another shot turns level gradually)"""
    su = POVUP[0]
    if su is None or w <= 0: return
    q = cam.matrix_basis.to_quaternion(); fw = q @ Vector((0, 0, -1)); cu = q @ Vector((0, 1, 0))
    sp = su - fw * su.dot(fw)
    if sp.length < 1e-6: return
    sp.normalize(); ang = math.atan2(cu.cross(sp).dot(fw), cu.dot(sp))
    cam.rotation_euler = (__import__('mathutils').Quaternion(fw, ang * w) @ q).to_euler()
def hide_near_heads(cam_loc):
    """her point of view: when the camera is at her head, her own head, body and what sits on them drop out of the
    camera's view (they still cast shadows); her arm, hand and phone stay"""
    for v in S.values():
        if isinstance(v, dict) and 'head' in v and 'body' in v:
            near = (wmat(v['head']).translation - cam_loc).length < 0.5
            if v.get('human'):
                if v.get('_pov') != near: people.pov_self(v, near); v['_pov'] = near
                continue
            parts = v.get('_selfparts')
            if parts is None:
                keep = {v[k].name for k in ('shd', 'arm', 'elb', 'fore', 'ph') if k in v}
                if 'ph' in v: keep |= {o.name for o in v['ph'].children_recursive}
                parts = [v['body'], v['head']] + list(v.get('mesh', [])) + [c for c in v['body'].children if c.type == 'MESH']
                v['_selfparts'] = parts = [o for o in {o.name: o for o in parts}.values() if o.name not in keep]
            for o in parts:
                if o.visible_camera == near: o.visible_camera = not near
def ots(loc, face, u=0.0, back=0.55, side=0.75, up=0.2, lens=38, h=1.0, push=0.1, fstop=2.0):
    """over the right shoulder, looking down at the screen in her hand (the screen faces her, so we see it past her cheek).
    The pawn head is big (r 0.27), so the camera is moved out until the view of the phone clears it; the lens is
    lengthened by the same ratio so the phone keeps its size. With POV on (default): her point of view instead (pov())."""
    loc = Vector(loc); f = Vector((math.cos(face), math.sin(face), 0)); r = Vector((math.sin(face), -math.cos(face), 0))
    import hand; px, py, pz = hand.POSES['rest'][0]   # the phone in Mads's Normal pose (figure-local: +y = her left = -r)
    ph = loc + f * px - r * py + Vector((0, 0, pz * h))
    if POV:
        P = holder(ph)
        if P is not None: return pov(P, u)
        if HUMANS: print('OTS FAULT: no phone within 0.6 m of', CURSID[0], tuple(round(v, 2) for v in ph), flush=True); raise RuntimeError('ots(): no phone to look at in ' + str(CURSID[0]))      # it fell back to the pawns' camera in silence and showed an empty floor (caseD, until 1 Jan 2027)
    head = loc + Vector((0, 0, 1.08 * h + 0.2))
    cam0 = head - f * (back - push * u) + r * side + Vector((0, 0, up))
    cam = _clear(cam0, ph, head, r, 0.43)
    lens = min(75.0, lens * (cam - ph).length / max(0.3, (cam0 - ph).length))
    return cam, ph + f * 0.03, lens, fstop, ph, 0.35
def ots_far(md, u=0.0, lens=30, h=1.0):
    """the triptych panes (portrait, like a Short): behind her right shoulder, so we see the phone in her hand, the open
    door ahead and her two steps up into it"""
    loc = Vector(md['wait']); face = md['face']
    f = Vector((math.cos(face), math.sin(face), 0)); r = Vector((math.sin(face), -math.cos(face), 0))
    gap = (Vector(md['edge']) - loc).length
    cam = loc - f * (1.55 - 0.35 * eio(u)) + r * 1.2 + Vector((0, 0, 1.6 * h))     # one eased push
    tgt = loc.lerp(Vector(md['inside']), 0.5) + Vector((0, 0, 0.95 * h))
    return cam, tgt, lens, 2.8, tgt, 0.5
def soft20(x):
    """follow a leaving vehicle with the camera but ease out at 20 m (a hard min() stopped the pan dead in one frame)"""
    return 20.0 * math.tanh(x / 20.0)
def gait(t, t0, t1):
    """0..1 how much someone moving along eio(rm(t, t0, t1)) is walking: bounce and lean fade in and out with the speed"""
    u = rm(t, t0, t1); return eio(min(1.0, 4 * u * (1 - u) * 1.6))
def go_board(t, t0, mode):
    """walk from where you wait to the edge (0.8 s), then the two steps up through the door"""
    md = MODES[mode]
    if HUMANS:       # one walk through the door (the stride never restarts); her feet find the step and the floor
        wait, edge, ins = Vector(md['wait']), Vector(md['edge']), Vector(md['inside'])
        g = people.door_ground(edge, ins, md['step'], md['floor'])
        loc, face, bob, tilt, mv = people.walk_steps([wait, edge, Vector((ins.x, ins.y, wait.z))], t, t0, 1.3, g)
        de = Vector((ins.x - edge.x, ins.y - edge.y)); u = max(0.0, min(1.0, (Vector((loc.x - edge.x, loc.y - edge.y))).dot(de) / max(de.length_squared, 1e-6)))
        return loc, md['face'], 0.0, tilt, 0.0, u
    t_edge = t0 + 0.8
    if t < t_edge:
        loc, face, bob, tilt, mv = walk([md['wait'], md['edge']], t, t0, speed=1.3)
        return loc, md['face'], bob, tilt, 0.0, 0.0
    loc, bob, sq, u = board(t, t_edge, md['edge'], md['inside'], md['step'], md['floor'])
    return loc, md['face'], bob, -0.12 * math.sin(u * math.pi), sq, u
def board_done(t0): return t0 + 0.8 + 0.84
def bus_go_x(t, go):
    if t < go: return 0.0
    dt = t - go; return 1.7 * dt * dt + 0.3 * dt
def settle(t, t0):
    after = t - t0
    return -0.02 * math.exp(-after * 4.5) * math.cos(after * 13) if after > 0 else 0.0
def doors_for(t, close_at):
    """open until close_at, then they close over 0.35 s"""
    return 1.0 - eio(rm(t, close_at, close_at + 0.35))
_pose_train0, _lf_train0 = pose_train, lf.pose_train
def pose_train(T, x, *a, **kw): acting.CAR[0] = x; return _pose_train0(T, x, *a, **kw)       # acting.py follows people it carries along
def _metro_train(x, *a, **kw): acting.CAR[0] = x; return _lf_train0(x, *a, **kw)
lf.pose_train = _metro_train
def pose_street_bus(t, go=None, close=None, open0=1.0, arrive=None):
    """the bus at the stop (x = 0). arrive: it rolls in and stops at that time. go: it pulls away."""
    x = 0.0; pitch = 0.0
    if arrive is not None and t < arrive: x = -0.5 * 5.0 * (arrive - t) ** 2; pitch = 0.012 * rm(t, arrive - 1.2, arrive - 0.1)
    if go is not None and t >= go: x = bus_go_x(t, go); pitch = -0.014 * math.sin(rm(t, go, go + 1.0) * math.pi)
    door = open0 if close is None else open0 * doors_for(t, close)
    if arrive is not None: door *= eio(rm(t, arrive + 0.1, arrive + 0.5))
    acting.CAR[0] = x
    pose_bus(S['bus'], x, x, pitch=pitch, dz=settle(t, arrive) if arrive else 0.0, door=door)
    return x
def stand(P, loc, face, t, seed=0.0, vis=1.0):
    b, tl = idle(t, seed); pose_pawn(P, loc, face, b, tl, vis)
def flash(t, hits, k=1.0):
    """red light pulse on the desk / stage for slams"""
    if 'dk' in S: S['dk']['red'].data.energy = 420 * k * pulse(t, hits)
    if 'st' in S: S['st']['flash'].data.energy = 900 * k * pulse(t, hits)
SLIP_REST = [Vector((-0.66, 0.02, 0.006)), Vector((-0.22, -0.03, 0.006)), Vector((0.22, 0.03, 0.006)), Vector((0.66, -0.02, 0.006))]
def slip_on_desk(o, t, t_land, p_land, yaw=0.0, scale=0.62):
    loc, rot, u = drop(t, t_land - 0.32, DO + p_land + Vector((0.1, -0.4, 1.1)), DO + p_land, rot_air=(0.6, -0.4, yaw + 1.0), rot_land=(0, 0, yaw))
    if t < t_land - 0.32: o.location = (0, 0, -100); return
    o.location = loc; o.rotation_euler = rot; o.scale = (scale, scale, scale)
DK_S = 2.6                                  # the desk world's scale against a real person (phone 0.42 / 0.162 m)
DK_SEAT = Vector((-0.25, -1.25, -0.70))     # her seat (desk space, z = cushion top) and the floor under the desk
def slip_by_hand(o, t, t0, t1, p_land, yaw=0.0, scale=0.55, out=None):
    """her right hand slides a slip in from below the picture (t0..t1) onto p_land and rests on it about a second
    (rule: after putting something down the hand stays ~1 s), then lifts off and goes back out of the picture (out:
    when it starts). Returns nothing; poses the slip and her (S['dk_you']). Without the desk person the slip just
    lies there from t0"""
    P = S.get('dk_you'); H = people.human if HUMANS else None
    u = eio5(rm(t, t0, t1))
    p0 = p_land + Vector((0.07, -0.72, 0.0))
    o.location = DO + p0.lerp(p_land, u) + Vector((0, 0, 0.0)); o.rotation_euler = (0, 0, lerp(yaw - 0.22, yaw, eo(rm(t, t0, t1))))
    o.scale = (scale, scale, scale)
    if P is None or H is None: return
    out = out if out is not None else t1 + 1.0
    w = eio(rm(t, out, out + 0.7))                                   # lifting off and back out
    P['root'].scale = (DK_S, DK_S, DK_S)
    H.sit(P, DO + DK_SEAT, math.radians(90), t, DO.z - 0.73 * DK_S, hands='still', recline=-0.1)
    palm = Vector(o.location) + Vector((0.01, -0.11, 0.001))                # the lower half of the slip, on its face
    palm = palm.lerp(DO + Vector((p_land.x + 0.12, -0.95, 0.0)), w) + Vector((0, 0, 0.16 * math.sin(w * math.pi)))
    H.hand_on(P, 'r', palm, Vector((0, 0, 1)), along=Vector((-0.22, 1.0, 0.0)), k=1.0)
def desk_cam(t, a, b, hits=(), wide=False, tgt=Vector((0, 0, 0)), top=None, near=False):
    """the desk from the front, or with top = the x to centre on: straight down, so a phone lying there is square to
    the camera (Mads 10 Dec) and its screen ~60 % of the frame height; one eased push down"""
    u = rm(t, a, b)
    if top is not None:
        if isinstance(top, tuple): cx0, h0, h1 = top
        else: cx0, h0, h1 = (top, 0.92, 0.82) if near else (top, 1.24, 1.1)
        hgt = lerp(h0, h1, eio(u)); c = DO + Vector((cx0, 0.0, 0.0))
        POVUP[0] = Vector((0, 1, 0))     # level: the phone's top is the picture's top
        cl = c + Vector((0.0, -hgt * math.tan(math.radians(11)), hgt)); POVCAM[0] = cl
        return tuple(cl), tuple(c), 38, 2.8, tuple(c), 0.3, None
    if wide: loc = lerp3((0.25, -2.3, 1.9), (0.05, -2.0, 1.6), eio(u)); lens = 34
    else: loc = lerp3((0.15, -1.55, 1.35), (0.0, -1.3, 1.15), eio(u)); lens = 38
    return tuple(DO + Vector(loc)), tuple(DO + tgt), lens, 2.6, tuple(DO + tgt), 0.4, slam(t, hits, 0.03)
WIDE_LENS = 22.0      # the whole field of 253 with a margin (26 mm framed the 18 x 12 field of 216)
def field_cam(t, a, b, hits=(), push=1.0, keys=()):
    """wide on the whole field (everybody visible, under the heading); keys = [(time, [token indices] or None)]:
    from that time the camera eases in on those figures (the reduced / cancelled ones), None eases back out"""
    u = rm(t, a, b)
    wloc = Vector(lerp3((CO.x + 1.2, CO.y - 13.6, 14.2), (CO.x + 0.4, CO.y - 12.6, 13.2), eio(u)))
    wtgt = Vector((CO.x - 0.2, CO.y + 5.0, -1.2)); lens = WIDE_LENS     # 22 Dec: 23 columns of 253 (was 18 of 216)
    loc, tgt = wloc, wtgt
    prev = (wloc, wtgt, lens)
    for key in keys:
        tk, ids = key[0], key[1]; dur = key[2] if len(key) > 2 else 1.5     # dur 0 = a switch (camplan bridges it)
        if ids:
            ps = [S['idx'][i].location for i in ids]
            c = sum(ps, Vector()) / len(ps); ext = max([(p - c).length for p in ps] + [0.0])
            d = 6.0 + 1.7 * ext
            cl = c + Vector((0.25, -0.8 * d, 1.15 * d + 0.4)); ct = c + Vector((0, 0.3, 0.5)); cz = 35.0
        else:
            cl, ct, cz = wloc, wtgt, WIDE_LENS
        k = eio5(rm(t, tk, tk + dur)) if dur > 0 else (1.0 if t >= tk else 0.0)
        loc = prev[0].lerp(cl, k); tgt = prev[1].lerp(ct, k); lens = lerp(prev[2], cz, k)
        prev = (loc, tgt, lens)
    return tuple(loc), tuple(tgt), lens, 4.0, tuple(tgt), 0.6, slam(t, hits, 0.08)
def pct_cam(t, a, b, hits=()):
    u = rm(t, a, b); o = CO + Vector((60, 0, 0))
    return tuple(o + Vector(lerp3((1.2, -9.2, 7.4), (0.3, -8.0, 6.4), eio(u)))), tuple(o + Vector((0, 4.6, 0.2))), 30, 3.4, tuple(o + Vector((0, 4.4, 0.5))), 0.6, slam(t, hits, 0.12)

# the 253: reason groups (index bands) and special cases, from the full-PDF re-check of every decision (sheet of 22 Dec
# 2026, the same 253 decisions of Aug 2025 - Oct 2026): late app check-in 72 (69 stood, 3 cancelled: 25-0353, 26-0012,
# 25-0127; 12 Metro Service), mobile ticket 33, expired card 22, could not show 14 (2 reduced: 25-0405, 25-0119),
# zones 19, card not checked in 8, other 85 (1 cancelled: 26-0203)
NDEC = 253
FG = {'late': (0, 72), 'mobil': (72, 105), 'exp': (105, 127), 'show': (127, 141), 'zone': (141, 160), 'card': (160, 168), 'other': (168, 253)}
LATE_WON = [9, 31, 58]; LATE_METRO = [3, 8, 14, 20, 26, 33, 39, 45, 51, 57, 63, 69]
SHOW_REDUCED = [131, 137]; OTHER_CANCELLED = [212]
AMB2 = (1.0, 0.72, 0.18, 1.3); PINK = (1.0, 0.42, 0.34, 1.4)
LIT_LEAD, RED_LEAD = 0.35, 0.3     # the waves start this much before the spoken number, so the group is lit as it is said
def pose_216(t, group=None, t_lit=None, t_red=None, special=None):
    """only the current group lights (a wave, column by column), then turns red; special(i) can give another colour.
    t_lit / t_red are the onsets of the spoken numbers ("72", "69", ...): each wave starts a beat before the word and
    the last of the group lands with the word itself (22 Dec swarm: before, the wave started on the word and ran on for
    up to 1.5 s into the next words)"""
    for i in range(NDEC):
        o = S['idx'][i]; col = DIM; z = 0.0; s = 1.0
        if group and FG[group][0] <= i < FG[group][1]:
            n = i - FG[group][0]; N = FG[group][1] - FG[group][0]
            lead = max(0.0, min(LIT_LEAD, t_lit - shot(CURSID[0])[0] - 0.15)) if CURSID[0] else LIT_LEAD   # never lit at the cut
            ta = t_lit - lead + n * min(0.035, 0.85 / N)
            u = rm(t, ta, ta + 0.25)
            if u > 0: col = mix4(DIM, LIT, eo(u)); z = hop(rm(t, ta, ta + 0.4), 0.3)
            if t_red is not None:
                tb = t_red - RED_LEAD + n * min(0.02, 0.6 / N); v = rm(t, tb, tb + 0.3)
                if v > 0:
                    c2 = special(i) if special else None
                    col = mix4(LIT, c2 or HELD, eo(v)); z = max(z, hop(rm(t, tb, tb + 0.4), 0.18))
                    if c2: z = hop(rm(t, tb, tb + 0.55), 0.7) + 0.2 * eo(rm(t, tb + 0.55, tb + 0.9)); s = 1 + 0.25 * eo(v)
        o.color = col; o.location.z = z; o.scale = (s, s, s)

# ---------- the shots ----------
# ...... the triptych panes as lived places (swarm 22 Dec 2026, team ch5to8). Before: her point of view looked steeply
# down at the kerb, so each pane was a phone over a grey floor, with nobody in it. Now the phone sits lower and the view
# opens onto the vehicle's open door, and the people there do their own thing at their own time: someone steps off the
# bus through the front door, someone steps off the metro while another rider stands inside, someone walks along the
# train platform past her (the regional train's body is solid, so nobody comes out of it). She acts the same moment in
# all three panes (her thumb on the screen at the beat: the swipe that checks in, a tap), a few frames apart so the panes
# never move in lockstep. Who does what changes from shot to shot (TRI_LIFE), so no two panes or shots are twins.
TRI_POV = dict(fill=0.30, shift=0.27, lift=0.55, aim=0.04)     # phone 30 % of the pane height, low; the place above it
TRI_LIFE = {   # pane -> (figure, start of its walk relative to the shot start); train: (figure, start, direction +1/-1)
    'tri1':  {'bus': ('st_teen', -1.2), 'train': ('r_w0', -2.2, 1), 'metro': ('m_w1', -0.4), 'rider': 'm_w2'},
    'tri5':  {'bus': ('st_man', -1.5), 'train': ('r_w1', -2.0, -1), 'metro': ('m_w2', -0.9), 'rider': 'm_w1'},
    'tri6':  {'bus': ('st_run', -0.7), 'train': ('r_w0', -2.4, -1), 'metro': ('m_w1', -1.3), 'rider': 'm_w2'},
    'tri7':  {'bus': ('st_teen', -0.4), 'train': ('r_w1', -2.6, 1), 'metro': ('m_w2', -0.2), 'rider': 'm_w1'},
    'tri8':  {'bus': ('st_man', -0.2), 'train': ('r_w0', -1.6, 1), 'metro': ('m_w1', 0.1), 'rider': 'm_w2'},
    'tri10': {'bus': ('st_run', -1.0), 'train': ('r_w1', -2.2, -1), 'metro': ('m_w2', -0.7), 'rider': 'm_w1'},
    'tri11': {'bus': ('st_teen', 0.3), 'train': ('r_w0', -0.6, -1), 'metro': ('m_w1', 0.6), 'rider': 'm_w2'},
}
PANE_LAG = {'bus': 0.0, 'train': 0.1, 'metro': 0.2}     # her same gesture, a few frames apart pane to pane
def _fig_by_root(name):
    for P_ in FIGS:
        if P_['root'].name == name: return P_
    return None
def thumb_lift(P, k):
    """her thumb lifts off the glass (k 0..1, ~1.5 cm at 1) about its base, straight up out of the screen, and comes
    back to the same spot: a tap you can see from her eyes. Only the thumb moves (the kept grip of the other fingers
    stays) and it moves away from the phone, so it can never go into it"""
    if not P.get('human') or k <= 1e-4 or acting.REC is not None: return
    pb = P['arm'].pose.bones.get('thumb_01_r'); tip = P['arm'].pose.bones.get('thumb_03_r')
    if pb is None or tip is None: return
    bpy.context.view_layer.update()
    A = P['arm'].matrix_world; Ai = A.inverted()
    R = wmat(P['ph']).to_3x3().normalized(); n = (Ai.to_3x3() @ (R @ Vector((-1, 0, 0)))).normalized()   # screen normal, armature space
    td = (tip.tail - pb.head); td = td - n * td.dot(n)
    if td.length < 1e-6: return
    ax = td.normalized().cross(n).normalized()
    rot = Matrix.Rotation(math.radians(15.0) * k, 4, ax)
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ rot @ Matrix.Translation(-h) @ pb.matrix
def taps(t, at, n=1, gap=0.42):
    """0..1 thumb lift for n taps starting at `at` (up 0.24 s, down 0.26 s: steady found a 5.1 mm/frame thumb step at
    0.2/0.22 s in tri1.metro; the limit is 5 mm)"""
    k = 0.0
    for i in range(n):
        t0 = at + i * gap; k = max(k, eio(rm(t, t0, t0 + 0.24)) * (1.0 - eio(rm(t, t0 + 0.24, t0 + 0.5))))
    return k
def _alight(F, path, t, t0, ground=None, speed=1.2):
    """a passenger who stands in the door, steps off at t0 and walks away along path"""
    if F is None: return
    if ground is not None: loc, face, bob, tilt, mv = people.walk_steps(path, t, t0, speed, ground) if HUMANS else walk(path, t, t0, speed)
    else: loc, face, bob, tilt, mv = walk(path, t, t0, speed)
    pose_pawn(F, loc, face, bob, tilt)
def tri_life(t, mode, sid, a, x=0.0):
    L = TRI_LIFE.get(sid)
    if L is None: return
    e = L[mode]; F = _fig_by_root(e[0]); t0 = a + e[1]
    if mode == 'bus':        # out of the front door's vestibule, down the step, away along the kerb to her right
        g = people.door_ground(KERB, INBUS, 0.2, 0.32) if HUMANS else None
        _alight(F, [Vector((2.97, -1.9, 0.15)), Vector((2.95, -3.3, 0.15)), Vector((3.8, -3.85, 0.15)), Vector((7.5, -4.4, 0.15))], t, t0, g)
    elif mode == 'train':    # along the platform between her and the train, past her phone
        d = e[2]; y = RO.y - 2.2
        _alight(F, [Vector((RO.x + 3.4 - 4.2 * d, y, 0)), Vector((RO.x + 3.4 + 4.2 * d, y - 0.05, 0))], t, t0, None, 1.3)
    else:                    # one rider steps off the metro and goes left; another stays inside by the door
        md = MODES['metro']; g = people.door_ground(md['edge'], md['inside'], md['step'], md['floor']) if HUMANS else None
        _alight(F, [MO + Vector((0.15, -1.35, 0)), MO + Vector((0.12, 0.35, 0)), MO + Vector((0.95, 1.05, 0)), MO + Vector((5.5, 1.7, 0))], t, t0, g)
        R_ = _fig_by_root(L['rider'])
        if R_ is not None: stand(R_, MO + Vector((-0.6 + x, -1.8, 0.06)), math.radians(15), t, 3.0)   # rides away with the train
TRI_BEAT = {   # her thumb on the screen in each shot: (cue time, number of taps)
    'tri1': lambda: (C['triSwipe'] - 0.15, 1), 'tri11': lambda: (C['endSwipe'] - 0.15, 1),
    'tri5': lambda: (W('c5_2', 'modtaget') - 0.2, 1), 'tri6': lambda: (W('c6_2', 'også') - 0.1, 2),
    'tri7': lambda: (shot('tri7')[0] + 0.4, 1), 'tri8': lambda: (W('c8_2', 'kopi') - 0.25, 1),
    'tri10': lambda: (W('c10_3', 'Ankenævnet') - 0.25, 1),
}
def tri_pane(t, mode, a, b, screen0, screen1=None, t_ok=None, t_hop=None, t_go=None, glow1='ok'):
    """one triptych pane: you wait with the phone, it turns green (t_ok), you step on (t_hop), the vehicle leaves (t_go)"""
    md = MODES[mode]; env(ENVOF[mode]); u = rm(t, a, b)
    P = {'bus': S.get('st_you'), 'train': S.get('r_you'), 'metro': S.get('m_you')}[mode]
    if t_hop is not None and t >= t_hop:
        loc, face, bob, tilt, sq, ub = go_board(t, t_hop, mode)
        w = people.WALK[0] if HUMANS and POV and acting.REC is None and not acting.driven(P) else None
        if w is not None and w.get('ground') is not None: w['ground'] = people.door_ramp(*w['ground'].door)      # only her eyes and the phone are seen
        pose_pawn(P, loc, face, bob, tilt, 1.0, sq)
        if mode == 'metro' and ub >= 1.0:   # inside the lit train: turn and stand
            k = 0.0 if POV else eio(rm(t, board_done(t_hop), board_done(t_hop) + 0.5)); pose_pawn(P, md['inside'] + Vector((0.6 * k, -0.25 * k, md['floor'])), lerp(md['face'], math.radians(-180), k), 0.0, 0.0)
    else:
        stand(P, md['wait'], md['face'], t, 1.0)
    on = t_ok is not None and t >= t_ok
    lift0 = TRI_POV['lift'] if POV else 0.25
    # the small lift as it turns green starts at t_ok, slow in and slow out (26 Dec: it used to start 0.1 s earlier but was only
    # switched on at t_ok, so the hand, and the picture with it, hopped 2.4 % of the height in one frame)
    pose_arm(P, reach=0.0, lift=lift0 + (0.1 * math.sin(rm(t, t_ok, t_ok + 0.5) * math.pi) ** 2 if on else 0.0))
    phone_state(P, screen1 if (on and screen1) else screen0, glow1 if on else None, t)
    bt = TRI_BEAT.get(CURSID[0])
    if bt is not None:
        t_b, n_b = bt(); thumb_lift(P, taps(t, t_b + PANE_LAG[mode], n_b))
    close = board_done(t_hop) + 0.3 if t_hop is not None else None
    if mode == 'bus':
        x = pose_street_bus(t, go=t_go, close=close if t_go else None)
        for i, w in enumerate(S['st_wait']): stand(w, Vector((-3.4 - 1.6 * i, -5.65 + 0.15 * i, 0.15)), math.radians(70 + 20 * i), t, i)
    elif mode == 'train':
        x = 0.0 if (t_go is None or t < t_go) else 0.5 * 2.2 * (t - t_go) ** 2
        door = 1.0 if close is None else doors_for(t, close)
        pose_train(S['rail']['train'], x, door)
        mover = TRI_LIFE.get(CURSID[0], {}).get('train', ('',))[0]
        for i, w in enumerate(S['r_wait']):
            if w['root'].name != mover: stand(w, RO + Vector((-5.5 - 3 * i, -3.6 + 0.8 * i, 0)), math.radians(80), t, i)
    else:
        x = 0.0 if (t_go is None or t < t_go) else 0.5 * 2.6 * (t - t_go) ** 2
        door = 1.0 if close is None else doors_for(t, close)
        lf.pose_train(MO.x * 0 + x, door)
        busy = set(v for k_, v in TRI_LIFE.get(CURSID[0], {}).items() if k_ == 'rider') | {TRI_LIFE.get(CURSID[0], {}).get('metro', ('',))[0]}
        for i, w in enumerate(S['m_wait']):
            if w['root'].name not in busy: stand(w, MO + Vector((-4.0 - 2.6 * i, 2.4 + 0.9 * (i % 2), 0)), math.radians(-90 + 25 * i), t, i)
    tri_life(t, mode, CURSID[0], a, x)      # the people at the door (they are off and away before the doors close)
    if t_hop is not None and t >= board_done(t_hop) and x:   # on board: she rides away with it
        P['root'].location.x += x
    # her point of view while she checks in and steps on (the screen readable all the way); once she is aboard, a focus
    # blur (camplan INCUTS, tri1) hands over to the platform view behind her, so the vehicle leaving is seen from outside
    tsw = round((board_done(t_hop) + 0.3) * FPS) / FPS if t_hop is not None else 1e9
    if POV and t < tsw:      # boarding is the pane's one move; else one slow push
        c = pov(P, u, fill=TRI_POV['fill'], push=0.0 if t_hop is not None else 0.08, shift=TRI_POV['shift'])
        return (c[0], tuple(Vector(c[1]) + Vector((0, 0, TRI_POV['aim'])))) + c[2:]
    return ots_far(md, u)

def bus_inside_ots(t, P, loc_local, face, a, b, screen0, screen1=None, t_ok=None, moving=True, dist=0.0, glow1='ok', h=1.0):
    env('inside')
    pose_bus_inside(S['in'], t, dist, moving)
    stand(P, loc_local, face, t, 2.0)
    on = t_ok is not None and t >= t_ok
    pose_arm(P, lift=0.3 + (0.12 * math.sin(rm(t, t_ok, t_ok + 0.3) * math.pi) if on else 0.0))
    phone_state(P, screen1 if on else screen0, glow1 if on else None, t)
    cam = ots(inbus(loc_local), face, rm(t, a, b), h=h)
    return cam

def dead_panic(P, t, die, lift0, shake_at=1.05, sigh=True):
    """the phone dies in her hand, a small panic seen from her eyes: two taps on the black screen (nothing), a short
    shake of the phone, then a sigh (the hand sinks a little and stays). The camera (her eyes) was already placed from
    the calm hold, so only the phone moves in the picture; it stays square to her and readable (the battery icon)"""
    if not P.get('human'): return
    k_sh = math.sin(math.pi * rm(t, die + shake_at, die + shake_at + 0.7))            # 2.6 Hz, under two cycles
    w = math.sin(2 * math.pi * 2.6 * (t - die - shake_at)) * k_sh
    sg = eio(rm(t, die + shake_at + 0.85, die + shake_at + 1.45)) if sigh else 0.0
    if k_sh > 0 or sg > 0: pose_arm(P, reach=0.04 * k_sh * (1.0 + w / max(k_sh, 1e-6) * 0.6), lift=lift0 + 0.09 * w - 0.12 * sg)
    thumb_lift(P, taps(t, die + 0.35, 2, 0.38))
def drive_dist(t, go):
    return bus_go_x(t, go) if t > go else 0.0

# ...... the seated passengers act (chapter 3, 22 Dec swarm ch3; HUMANS.md "Rules for shots" 1, 7, 8). build() sat the
# three extras down once, so they sat frozen through every bus shot. seat_life() poses them every frame: breath, a slow
# settle in the seat, and each their own glances (out of their window, ahead, down at the lap), never in step with each
# other; look = [(t0, t1, world point or a function giving one, (which extras))]: they turn to something that happens
# (the inspector getting on, someone passing in the aisle), eyes first, the head 3 frames later, eased in and out.
SEAT_GLANCE = (     # per extra (build order: x -2.3 far side, x 1.5 far side, x -3.2 near side): (pitch, yaw) degrees
    ((4, 48), (6, 4), (22, -18), (3, 30)),       # pax_m2 by the far window: mostly out of it
    ((26, 8), (5, 50), (8, -10), (30, 14)),      # teen_f: mostly down at her lap, now and then out of the window
    ((4, 22), (7, 6), (18, 12), (3, 40)))        # pax_f2 on the near side: ahead, across to the far window (her own window
                                                 # is where the camera stands: a look there reads as a look into the lens)
def seat_extras():
    I = S.get('in')
    if not HUMANS or I is None: return []
    if '_ex' not in I:
        I['_ex'] = [P for P in people.EXTRA if P['root'].parent == I['shake'] and P is not I.get('driver_h')]
    return I['_ex']
def _look_angles(P, pt):
    """(pitch, yaw) in degrees for P's head to face the world point pt (pitch > 0 = down, yaw > 0 = her left)"""
    m = wmat(P['root']); d = m.to_3x3().inverted() @ (Vector(pt) - wmat(P['head']).translation)
    yaw = math.degrees(math.atan2(d.y, d.x)); pitch = -math.degrees(math.atan2(d.z, max(1e-6, math.hypot(d.x, d.y))))
    return max(-25.0, min(40.0, pitch)), max(-72.0, min(72.0, yaw))
def seat_life(t, look=()):
    import random as _r
    for i, P in enumerate(seat_extras()):
        sx, sy = P.setdefault('_seat0', (P['root'].location.x, P['root'].location.y))
        sd = 1.9 * i + 0.7
        rec = 0.05 + 0.02 * math.sin(t * 0.29 + sd) + 0.008 * math.sin(t * 0.71 + 2 * sd)     # settling back and forward
        people.human.sit(P, Vector((sx, sy, 0.87)), 0.0, t, FL, hands='lap', recline=rec)
        # own glances: a new one every 2.6-5.2 s (seeded per person), 0.55 s eased turn
        G = SEAT_GLANCE[i % len(SEAT_GLANCE)]; per = 3.9 + 0.6 * i; k = int((t + 1.3 * i) // per)
        def at(n): return G[_r.Random(97 * i + n).randrange(len(G))]
        u = eio(rm((t + 1.3 * i) - k * per, 0.0, 0.55))
        p0, p1 = at(k - 1), at(k); pitch = lerp(p0[0], p1[0], u); yaw = lerp(p0[1], p1[1], u)
        tgt = None
        for (t0, t1, pt, who) in look:
            if i not in who: continue
            w = eio(rm(t, t0 + 0.1, t0 + 0.6)) * (1.0 - eio(rm(t, t1, t1 + 0.6)))   # the head 3 frames after the eyes
            if w <= 0 and not (t0 <= t < t1 + 0.4): continue
            q = pt(t) if callable(pt) else pt
            lp, ly = _look_angles(P, q); pitch = lerp(pitch, lp, w); yaw = lerp(yaw, ly, w)
            if t0 <= t < t1 + 0.4: tgt = q
        people.human.look(P, math.radians(pitch), math.radians(yaw))
        if tgt is not None and not acting.driven(P): people._gaze(P, tgt)      # a performing head already turns there with look() above; a second, full look switched on sprang

# each of the four chapter-3 cases is a different person in a different hurry, and each street half has its own camera
# with one meaning (22 Dec swarm ch3; CAMERA.md "every move has one meaning"; HUMANS.md shot rules 7, 8):
#   'call'  caseA, on the phone with his mother: a medium shot that walks beside him to the door (we go along with a man
#           whose mind is on his call); his free hand talks as he walks (Mixamo talk, left arm only)
#   'card'  caseB, 16, used to the physical card: from ahead of the bus, back along the kerb onto the front door, the
#           Basiskort in hand out of habit as they step up; the door shuts and the camera lets the bus go (the clock starts)
#   'run'   caseC, running for a bus that is already there: wide, the camera pans with the run (CMU run take, not the walk
#           cycle at run speed); one of the waiting people turns to watch him
# style None keeps the old shared framing (case1 in chapter 1 uses it).
CASE_CAM = {   # (camera start, camera end, aim start x, aim end x, aim y, aim z, lens)
    'call': ((5.2, -8.9, 1.7), (6.0, -8.4, 1.65), 0.9, 2.75, -4.0, 1.4, 38.0),
    'card': ((7.3, -6.9, 1.5), (7.0, -6.6, 1.48), 2.55, 2.95, -3.7, 1.25, 35.0),
    'run': ((4.6, -10.4, 1.95), (4.9, -9.9, 1.9), -4.2, 2.55, -4.0, 1.3, 35.0),
}
def story_case(t, a, b, who, t_run, t_on, t_go, t_ok, scr0, scr1, phone_ear=False, run_from=-4.5, style=None):
    """a case at the stop: the passenger reaches the bus (walking or running), steps on, the doors close behind them,
    the bus pulls away; then inside, over the shoulder, the check-in lands (t_ok) after the bus has left"""
    t_on = min(t_on, t_go - 1.3)            # the vehicle waits: on board, doors shut, then it leaves
    cut = max(t_go + 0.45, t_on + 1.2)
    P = S['st_' + who]
    if t < cut:
        env('day')
        x = pose_street_bus(t, go=t_go, close=t_on + 0.88)
        run = t_run is not None
        path = [Vector((run_from, -4.45, 0.15)), Vector((2.3, -4.3, 0.15)), KERB]
        plen = sum((path[i + 1] - path[i]).length for i in range(2))
        if t < t_on:
            speed = (3.4 if style == 'run' and HUMANS else 4.2) if run else 1.3
            loc, face, bob, tilt, mv = walk(path, t, t_on - plen / speed - (0.5 / speed), speed=speed)
            if style == 'run' and HUMANS:   # the real run: the CMU run take, its phase from the distance covered
                w = people.WALK[0]; people.WALK[0] = None
                people.human.pose(P, loc, face, t=t, walk_k=w['k'], speed=w['speed'], arms='keep_r', dist=w['d'], gait='run')
                pose_arm(P, lift=0.12)
            else:
                if run: bob *= 2.2; tilt *= 0.18 / 0.035      # running: bigger bounce and lean, both easing in and out with speed
                pose_pawn(P, loc, face, bob, tilt)
        else:
            loc, bob, sq, ub = board(t, t_on, KERB, INBUS, 0.2, 0.32)
            loc = loc + Vector((x, 0, 0))       # once on, he rides with the bus as it pulls away
            w = people.WALK[0] if HUMANS else None; face = math.radians(90)
            if w is not None and acting.REC is None and not acting.driven(P):
                # the old poses (caseA, a phone at the ear): his step goes on from the walk's own stride, and the floor under his
                # feet comes up with it; both began at once and lifted all of him 11 cm in one frame (60.17 s)
                w['d'] += plen; w['k'] *= eio(rm(t, t_on, t_on + 0.2)); g_, up_ = w['ground'], eio(rm(t, t_on, t_on + 0.4))
                w['ground'] = lambda gx, gy: KERB.z + (g_(gx, gy) - KERB.z) * up_
                d_ = path[-1] - path[-2]; face = smooth_angle(math.atan2(d_.y, d_.x), face, eio(rm(t, t_on, t_on + 0.4)))      # and he turns to the door over the step
            pose_pawn(P, loc, face, bob, -0.12 * math.sin(ub * math.pi), 1.0, sq)
        if style == 'card' and HUMANS:          # the card out of habit: low at the waist, a little up as they step in
            card_in_hand(P, True); pose_arm(P, lift=0.12 * eio(rm(t, t_on - 0.3, t_on + 0.3)))
        elif not (style == 'run' and HUMANS and t < t_on):
            pose_arm(P, lift=0.12 * (1.0 - eio(rm(t, t_on, t_on + 0.6))) if style == 'run' else 0.0, ear=phone_ear)      # the runner's phone (and his eyes on it) sinks as he steps in, not in one frame
        if style == 'call' and HUMANS:          # the free hand talks along with the call, and lets go to step up
            # arm only: the clip's own finger curls flicked 9 mm in one frame (steady check, 22 Dec); the hand stays relaxed
            people.human.clip_arm(P, t, 'mx_talk', 'l', 0.6 * eio(rm(t, a - 0.6, a)) * (1.0 - eio(rm(t, t_on - 0.5, t_on))), t0=a - 0.9, fingers=False)
        phone_state(P, scr0, None, t)
        if style == 'card' and HUMANS: P['plight'].data.energy = 0      # the phone is away: no screen glow on the card hand
        for i, w in enumerate(S['st_wait']):
            stand(w, Vector((-3.4 - 1.6 * i, -5.65 + 0.15 * i, 0.15)), math.radians(70 + 20 * i), t, i)
            if style == 'run' and HUMANS and i == 0:     # she turns to watch him run past (her neighbour does not)
                hp = wmat(P['head']).translation; lw = eio(rm(t, a + 0.25, a + 0.8)) * (1 - eio(rm(t, t_on + 0.2, t_on + 0.9)))
                lp, ly = _look_angles(w, hp); people.human.look(w, math.radians(lp * lw), math.radians(ly * lw))
                if lw > 0.3 and not acting.driven(w): people._gaze(w, hp)      # (75.60 s: her head sprang 5 cm as this look let go)
        u = rm(t, a, cut)
        if style in CASE_CAM:
            c0, c1, x0, x1, ty, tz, lens = CASE_CAM[style]
            k = eio(rm(t, a, t_on + 0.4)) if style != 'card' else eio(u)
            tx = lerp(x0, x1, k) + (soft20(x) * 0.5 if style == 'card' else 0.0)    # 'card' lets the bus go (no hard clamp)
            tgt = (tx, ty, tz); return lerp3(c0, c1, eio(u)), tgt, lens, 2.8, tgt, 0.5
        follow = soft20(x)
        loc = lerp3((9.6, -12.2, 2.4), (8.8, -11.2, 2.25), eio(u)); tgt = (2.2 + follow * 0.55, -3.4, 1.35)
        return loc, tgt, 30, 2.6, (2.6 + follow * 0.5, -3.6, 1.2), 0.8
    Pin = S['in_' + who]
    loc_l = Vector((0.3, -0.35, FL)); face = math.radians(170)
    if style == 'card':       # out of habit at the card reader: the phone in hand, the idle reader just past it
        loc_l = Vector((RA.x + TAP_D, RA.y + 0.02, FL)); face = math.pi + 0.45     # turned a little to her left: the reader
                                                                                   # sits right of the phone, clear of the stopwatch panel
    elif style == 'call':     # just inside the front, by the second reader
        loc_l = Vector((0.95, -0.3, FL)); face = math.radians(176)
    cam = bus_inside_ots(t, Pin, loc_l, face, cut, b, scr0, scr1, t_ok, True, drive_dist(t, t_go) * 0.6, h=Pin['h'])
    seat_life(t)
    return cam

def slam(t, hits, amp=0.06):
    """no camera jolt on the number hits any more (10 Dec: calmer cameras, one move per shot): the hit keeps its
    light pulse and its sound"""
    return None
import camplan                      # the camera rules across cuts (one place = no cut; transitions by the camera)
T_OVR = [None]; DRY = [False]; ENDCAM = {}
def match_surf(name, cam=None):
    """the object a match cut fills the frame with, as posed now: (centre, normal, up, height) in world space.
    'slipN' = S['slips'][N]; 'phone:<figure key>' = that figure's phone screen; 'dkscr' = the desk phone's screen
    (planes in their local XY: +Z is the face, +Y the top, so print and picture read upright). cam: the shot's own camera
    (unused by planes)"""
    bpy.context.view_layer.update()
    o = S['slips'][int(name[4:])] if name.startswith('slip') else S['dk_scr'] if name == 'dkscr' else S[name.split(':', 1)[1]]['screen']
    if not name.startswith('slip'):     # a screen shows one of its layers (the others are scaled to nothing): take the shown one
        o = LAYERS.get(o.name, {}).get(o.get('cur', o.get('tex')), o)
    mw = o.matrix_world; vs = [mw @ v.co for v in o.data.vertices]
    c = sum(vs, Vector()) / len(vs)
    n = (mw.to_3x3() @ Vector((0, 0, 1))).normalized(); up = mw.to_3x3() @ Vector((0, 1, 0))
    up = (up - n * up.dot(n)).normalized()
    h = max(v.dot(up) for v in vs) - min(v.dot(up) for v in vs)
    return tuple(c), tuple(n), tuple(up), h
def cam_only(rid2, t2):
    """the camera tuple render id rid2 would use at time t2 (its own code, without camplan); poses the scene for it,
    so call it BEFORE posing the current shot"""
    save = (CUR['id'], T_OVR[0], DRY[0])
    CUR['id'], T_OVR[0], DRY[0] = rid2, t2, True
    try: return pose(bpy.context.scene)
    finally: CUR['id'], T_OVR[0], DRY[0] = save
# ---------- team ch12 (chapters 1-2: the street, the stop, boarding; swarm 22 Dec 2026) ----------
# HUMANS.md rule 8 (background people never the same clip at the same phase, no twins, they react differently) and
# "Gestures from Mixamo": the people waiting at the stop play the Mixamo idles (weight shift / breathing) instead of the
# plain stance, each with its own offset and speed; one of them can follow something with her eyes and head.
def ch12_look(P, t, face, pt, k):
    """eyes on a world point now, head and neck after them by k (0..1, eased by the caller). The head turn is set for
    this frame only (look_py is popped, so no other shot inherits it); a soft limit (tanh) instead of a hard clamp."""
    if k <= 0.0 or pt is None or acting.REC is not None: return
    if acting.driven(P): return acting.gaze_to(P, pt, k)
    H = people.human; pt = Vector(pt)
    d = pt - wmat(P['head']).translation; yaw = math.atan2(d.y, d.x) - face
    yaw = (yaw + math.pi) % (2 * math.pi) - math.pi
    yaw = 1.15 * math.tanh(yaw / 1.15)                       # head + neck take up to ~66 deg, the eyes the rest
    pitch = -math.atan2(d.z, max(0.2, Vector((d.x, d.y)).length)) * 0.6
    H.look(P, pitch * k, yaw * k); P.pop('look_py', None)
    import face as _fc
    _fc.life(P, t, look_at=pt, alive=people.EYES_ALIVE)
def ch12_idle(P, loc, face, t, clip='mx_idle_shift', t0=0.0, speed=1.0, look_at=None, look_k=0.0):
    """a waiting passenger on a Mixamo idle loop (pawns: the old stand())"""
    if not (HUMANS and P.get('human')): return stand(P, loc, face, t)
    people.reset()
    people.human.clip(P, Vector(loc), face, t, clip, k=1.0, t0=t0, speed=speed)
    ch12_look(P, t, face, look_at, look_k)
# the two at the shelter (S['st_wait']): same spots and facings as before, two different idles, offset and speed
CH12_WAIT = [(Vector((-3.4, -5.65, 0.15)), math.radians(70), 'mx_idle_shift', -3.1, 0.94),
             (Vector((-5.0, -5.5, 0.15)), math.radians(90), 'mx_idle_breath', -6.4, 1.06)]
def ch12_waiters(t, watch=None):
    """watch = (index, world point, k): that one follows the point with eyes and head; the other keeps to herself"""
    for i, (w, (loc, fa, cl, t0, sp)) in enumerate(zip(S['st_wait'], CH12_WAIT)):
        if watch is not None and watch[0] == i: ch12_idle(w, loc, fa, t, cl, t0, sp, watch[1], watch[2])
        else: ch12_idle(w, loc, fa, t, cl, t0, sp)
def ch12_path_at(pts, d):
    """point and heading at distance d along a polyline (already rounded)"""
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]; L = (p1 - p0).length
        if L < 1e-9: continue
        if d <= L or i == len(pts) - 2:
            u = max(0.0, min(1.0, d / L)); dv = p1 - p0
            return p0.lerp(p1, u), math.atan2(dv.y, dv.x)
        d -= L
    return pts[-1].copy(), 0.0
def ch12_run_d(t, t_arr, D, v, s_dec):
    """distance along a path of length D for a runner who cruises at v and slows at a constant rate over the last
    s_dec metres, standing still at D from t_arr: (distance, speed)"""
    a = v * v / (2.0 * s_dec); T_dec = v / a; dt = t_arr - t
    if dt <= 0: return D, 0.0
    if dt < T_dec: return D - 0.5 * a * dt * dt, a * dt
    return max(0.0, D - s_dec - v * (dt - T_dec)), v
def ch12_case1(t, a, b):
    """the man of case 25-0411 runs (the motion-capture run, CMU 35_17, not the walk played 3.4 times too fast) to the
    bus on "løb hen til bussen", slows over the last metres and his last strides carry him up the door step and the
    floor; the doors close behind him, the bus leaves. The woman at the shelter turns her head after him."""
    go1 = C['hGo'] + 0.75
    args = (t, a, b, 'run', C['hRun'], go1 - 1.4, go1, C['hStop'] + 0.75, 'phone.idle4', 'phone.done4')
    t_on = min(go1 - 1.4, go1 - 1.3); cut = max(go1 + 0.45, t_on + 1.2)      # story_case's own cut (same camera)
    if not HUMANS or t >= cut: return story_case(*args, run_from=-1.6)
    import lkit as _lkm
    env('day'); P = S['st_run']
    path = (Vector((-4.5, -4.45, 0.15)), Vector((2.3, -4.3, 0.15)), KERB, INBUS)
    pts = _lkm._rounded(tuple(tuple(p) for p in path)); D = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    V, SDEC = 3.6, 1.8                                        # braking at ~3.6 m/s2 over the last 1.8 m
    t_kerb = W('c1_3b', 'bussen') + 0.05                    # his foot reaches the kerb on "bussen"
    s_in = (INBUS - KERB).length; acc = V * V / (2 * SDEC); t_in = t_kerb + math.sqrt(2 * s_in / acc)
    x = pose_street_bus(t, go=go1, close=t_in + 0.06)
    d, v = ch12_run_d(t, t_in, D, V, SDEC)
    loc, fa = ch12_path_at(pts, d)
    g = people.door_ground(KERB, INBUS, 0.2, 0.32)
    k = eio(min(1.0, v / 1.7))                                # full run until the last half metre, then he stands
    loc = Vector((loc.x + x, loc.y, 0.15)); gx = (lambda X, Y: g(X - x, Y)) if x else g
    people.reset()
    people.human.pose(P, loc, fa, t=t, walk_k=k, speed=max(v, 0.5), dist=d, gait='run', arms='keep_r', ground=gx)
    pose_arm(P); phone_state(P, 'phone.idle4', None, t)
    # she hears him run past (he is already beyond her when the shot opens): her eyes go to him, the head turns after
    # (eased over 0.55 s); once the bus has gone she turns most of the way back
    hd = wmat(P['head']).translation if P['root'].location.z > -50 else None
    kw = eio(rm(t, a + 0.2, a + 0.75)) * (1.0 - eio(rm(t, go1 + 0.1, go1 + 0.6)) * 0.6)
    ch12_waiters(t, (0, hd, kw) if hd is not None else None)
    u = rm(t, a, cut); follow = min(x, 18.0)
    cl = lerp3((9.6, -12.2, 2.4), (8.8, -11.2, 2.25), eio(u)); tgt = (2.2 + follow * 0.55, -3.4, 1.35)
    return cl, tgt, 30, 2.6, (2.6 + follow * 0.5, -3.6, 1.2), 0.8

SEATED_HOME = {}
def seated_alive(I, t):
    """the seated passengers in the bus (people.EXTRA, posed once at build) re-posed this frame on their own seats, so
    they breathe and blink instead of sitting frozen (ch4 swarm, 22 Dec)"""
    if not HUMANS: return
    for e in people.EXTRA:
        if not e.get('seated') or e is I.get('driver_h') or e['root'].parent is not I['shake']: continue
        if e['root'].name not in SEATED_HOME:
            SEATED_HOME[e['root'].name] = (Vector((e['root'].location.x, e['root'].location.y, 0.87)), e['root'].rotation_euler.z)
        loc, fc = SEATED_HOME[e['root'].name]
        pose_pawn(e, loc, fc, t=t)
_pose_bus_inside0 = pose_bus_inside
def pose_bus_inside(I, t, *args, **kw):
    """every bus-interior shot: the kit's bus, then the seated passengers come alive (ch4 proposal a, lead 23 Dec)"""
    r = _pose_bus_inside0(I, t, *args, **kw); seated_alive(I, t); return r
def plat_board(P, t, t0, wait, dx, seed=0):
    """someone waiting on the metro platform beside the door at train x dx: they stand (facing the track) until t0,
    then walk to the edge, step in through the door and on into the car, turning to stand by the far bench"""
    md = MODES['metro']
    edge = MO + Vector((dx, 0.5, 0)); ins = MO + Vector((dx - 0.1, -1.1, 0)); deep = MO + Vector((dx + 0.55, -1.85, 0))
    if t < t0: stand(P, wait, math.radians(-90), t, seed); return
    if HUMANS:
        g = people.door_ground(edge, ins, md['step'], md['floor'])
        loc, face, bob, tilt, mv = people.walk_steps([wait, edge, Vector((ins.x, ins.y, wait.z)), Vector((deep.x, deep.y, wait.z))], t, t0, 1.15, g, face0=math.radians(-90))
        pose_pawn(P, loc, face, bob, tilt)
    else:
        loc, face, bob, tilt, mv = walk([wait, edge, ins + Vector((0, 0, md['floor']))], t, t0, 1.15, face0=math.radians(-90)); pose_pawn(P, loc, face, bob, tilt)

def tap_look(P, hb, t, tap):
    """eyes on the reader before the hand goes, and off it again as the hand comes down"""
    people._gaze(P, reader_screen(hb) or pad_of(hb), k=eio(rm(t, tap - 1.35, tap - 0.85)) * (1 - eio(rm(t, tap + 0.75, tap + 1.3))))

def kept_tap(P, hb, k, thumb_open=0.0):
    """tap_to, but the fingers end as a kept grip (human.kept_grip): the per-frame card fit in people.tap_flat tipped her
    right ring finger 47 mm and back from frame to frame at the metro reader (steady: 101 hits, cmp4.R 141.1-142.4 s),
    her index 12.6 mm in won4. The card still lies flat on the reader's ring; only the fingers no longer re-fit every
    frame. Call tap_to before the frame's card_in_hand (so people._apply_hold never takes its kept 'card' waist hold,
    whose key breaks when the card's object name differs between runs) and this after the last one.
    The tag carries the card's name for the same reason. thumb_open (deg) turns the thumb's middle joint back off the
    card (a graze of the kept grip at one frame). (ch4 swarm, 22 Dec)"""
    if not (HUMANS and P.get('human') and P.get('_card')) or acting.REC is not None: return
    tag = 'tap.' + P['card'].name; H = people.human
    st = H._grip_store(); key = '%s r %s' % (P['root'].name, tag)
    if st is not None and key not in st:
        # the first time: fit the kept grip on the card at rest in the hand (as people._apply_hold's waist hold does),
        # not mid-tap: fitted inside tap_flat it went through the card (check: 71 frames in won4)
        with H.kept_grip(P, 'r', tag): H.hold_card(P, 0.0)
    g = st.get(key) if st else None
    if g and 'loc' in g: P['card'].location = Vector(g['loc'])      # where the kept grip holds it (a per-frame fit may have moved it)
    def hold(k_=1.0):
        with H.kept_grip(P, 'r', tag): P['tap_reach'] = people.tap_flat(P, pad_of(hb), pad_n(hb), k_)
    if acting.act is not None: people.from_hang(P, hold, k)      # from the hanging arm to the ring (people._hold_act)
    else: hold(clamp(k))
    if thumb_open:
        from mathutils import Quaternion
        B = P['arm'].data.bones; b = B['thumb_02_r']; n = B['hand_r'].matrix_local.to_3x3().col[2]
        ax = b.matrix_local.to_3x3().col[1].cross(n)
        if ax.length > 1e-6:
            ax_l = (b.matrix_local.to_3x3().inverted() @ ax.normalized()).normalized()
            pb = P['arm'].pose.bones['thumb_02_r']; pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(ax_l, -math.radians(thumb_open))
        bpy.context.view_layer.update()
    # where the kept fingers graze the card at some arm pose (check: won4 157.5-158.3 s), the grip's own last step lifts
    # them off it: every frame it starts from the same kept fingers, so it carries no history from frame to frame
    import grasp
    grasp.settle(P, 'r', grasp._meshes([P['card']])); bpy.context.view_layer.update()
    if acting.driven(P): people._gaze(P, pad_of(hb), k=k)
    elif k > 0.2: people._gaze(P, pad_of(hb))

def pose(scene, *args):
    t = scene.frame_current_final / FPS if T_OVR[0] is None else T_OVR[0]
    rid = CUR['id'] or 'hook'
    prev_end = None
    if not DRY[0]:
        prv = camplan.cont_prev(rid, list(RENDERS))
        if prv:
            if prv not in ENDCAM: ENDCAM[prv] = cam_only(prv, shot(RENDERS[prv][0])[1] - 0.5 / FPS)
            prev_end = ENDCAM[prv]
    sid = RENDERS[rid][0]; a, b = shot(sid); u = rm(t, a, b)
    CURSID[0] = sid
    if HUMANS:
        acting.begin(rid, a, b, lambda t_: cam_only(rid, t_))
        acting.RID[0], acting.NOW[0] = rid, t
    park_all(); POVUP[0] = None; POVCAM[0] = None; CAMSHIFT[0] = CAMSHIFT[1] = 0.0
    if 'dk' in S: flash(t, [])
    cam = None
    pane = rid.split('.')[1] if '.' in rid else None
    # ---------------- triptychs: the same moment at the bus stop, on the train platform and on the metro platform
    if TL['layout'][sid] == 'tri':
        m = pane
        idle_scr = {'bus': 'phone.idleBus', 'train': 'phone.idleTog', 'metro': 'phone.idleMetro'}[m]
        if sid == 'tri1': cam = tri_pane(t, m, a, b, idle_scr, 'phone.done', C['triOk'], C['triHop'], C['triHop'] + 2.6)
        elif sid == 'tri5': cam = tri_pane(t, m, a, b, 'phone.ticket', None, None, W('c5_2', 'stiger') - 0.4)
        elif sid == 'tri6': cam = tri_pane(t, m, a, b, 'phone.dead')
        elif sid == 'tri7': cam = tri_pane(t, m, a, b, 'phone.zones')
        elif sid == 'tri8': cam = tri_pane(t, m, a, b, 'phone.pendler')
        elif sid == 'tri10': cam = tri_pane(t, m, a, b, 'phone.klage')
        elif sid == 'tri11': cam = tri_pane(t, m, a, b, idle_scr, 'phone.done', C['endOk'], C['endHop'], C['endHop'] + 2.4)
        if m != 'bus' and 'st_you' in S: pass
    # ---------------- two columns: the reader inside the bus | the reader on the metro platform
    elif sid == 'cmp4':
        if pane == 'L':
            env('inside'); I = S['in']; pose_bus_inside(I, t, 0, False)
            P = S['in_you']; tap = C['tap4a']
            p_in = Vector((-0.17, -1.7, 0.25)); p_door = Vector((-0.17, -0.95, FL)); p_rd = Vector((RA.x + TAP_D, RA.y + 0.02, FL))
            t0 = tap - 2.2
            # 22 Dec (ch4 swarm): the bus is not empty and she does what the line says. She taps, waits for the beep, and
            # only then ("inden du finder en plads") goes back to the free seat behind the reader, turns and sits down.
            # A man who got on behind her waits his turn, taps after her and goes forward; a woman already sits with her
            # phone; the seated passengers breathe and blink (they were posed once at build, i.e. frozen).
            seat = Vector((-2.34, -0.78, 0.87)); p_front = Vector((-1.86, -0.72, FL))     # in front of the free near-side seat, back to it
            path_s = [p_rd, Vector((-0.58, -0.24, FL)), Vector((-1.3, -0.18, FL)), Vector((-2.0, -0.32, FL)), p_front]   # round the pole, a U into the seat
            t_go = tap + 1.25; t_arr = t_go + 2.4; t_sit = t_arr + 0.55                 # she leaves once the card is back; sits once there
            if acting.ON: path_s = [p_rd, Vector((-0.95, 0.0, FL)), p_front]; t_sit = t_arr + 1.7      # a captured walk-and-sit: one soft bend well clear of the reader's pole, and a real person needs about 5 s for it
            if t < t0 + 0.84: loc, bob, sq, _ = board(t, t0, p_in, p_door, 0.12, 0.2); face = math.radians(90)
            elif t < t_go:
                loc, face, bob, tilt, mv = walk([p_door, p_rd], t, t0 + 0.84, 1.1, face0=math.radians(90)); sq = 0.0
                face = smooth_angle(face, math.radians(158) if acting.ON else math.pi, eio(rm(t, tap - 0.75, tap - 0.4)))      # half turned the way she leaves: from square on she would first turn on the spot
            else:
                loc, face, bob, tilt, mv = walk(path_s, t, t_go, 0.95, face0=math.radians(158) if acting.ON else math.pi); sq = 0.0
            sk = eio(rm(t, t_sit, t_sit + 1.0))                                           # sitting down (0 standing .. 1 seated)
            if t >= t_arr - 0.5:       # the last quarter turn as she stops (back to the seat), then down
                face = smooth_angle(face, 0.0, eio(rm(t, t_arr - 0.5, t_sit + 0.1)))
            if sk > 0.0:
                people.WALK[0] = None
                people.human.sit(P, p_front.lerp(seat, sk), face, t, FL, k=sk, hands='keep')
                people.lap_left(P, sk); people._apply_hold(P)
            else: pose_pawn(P, loc, face, bob, 0.0, 1.0, sq)
            k = eio(rm(t, tap - 0.95, tap - 0.05)) * (1 - eio(rm(t, tap + 0.6, tap + 1.25)))   # the card rests on the ring until the beep has sounded
            # the card only for the tap (as in won4): a card carried on a walk or a sit is fitted every frame (tap_flat) and its
            # little finger flipped (steady 56 hits); outside it the phone, low in her hand, up to read once she sits
            card = tap - 1.0 < t < t_go
            if card: tap_to(P, I['rA'], k)
            card_in_hand(P, card)
            if card: pose_arm(P, reach=k, lift=0.55 * k)
            else: q_ = 0.55 if acting.ON else -0.2; m = eio(rm(t, t_sit + q_, t_sit + q_ + 0.8)); pose_arm(P, reach=-0.4 * (1 - m), lift=0.22 * m)      # up to read once her back is up again (a captured body leans far forward to sit: the phone went into her sweater)
            phone_state(P, 'phone.idleBus', None, t); card_in_hand(P, card)
            if card: kept_tap(P, I['rA'], k); P['plight'].data.energy = 0      # flat on the ring, the kept fingers round it
            P['seated'] = 0.0      # sit() leaves its k here; people.pose_pawn would make her sit in the next shot
            tap_look(P, I['rA'], t, tap)
            # the man behind her: on through the same door, waits a step behind, taps when she has gone, goes forward
            Q = S['in_man']; tq = tap + (4.3 if acting.ON else 2.55); q0 = t0 + 1.0; p_q = Vector((0.12, -0.8, FL))
            w_q = [Vector((-0.75, -2.05, 0.25)), Vector((-0.3, -2.0, 0.25)), p_in]   # outside, next in line at the door (beyond her from the lens)
            p_dq = p_door
            if acting.ON: w_q = [Vector((0.08, -2.35, 0.25)), p_in]; p_q = p_rd + Vector((0.2, 0, 0)); q0 = tq - 2.25      # a captured walk: he lets her leave the reader (at 3.4 he brushed her back as she turned, 136.8-137.1), then steps in and up to it in one go (no stop and no corner on the step)
            if t < q0: lq, fq, bq, tlq, mvq = walk(w_q, t, q0 - 1.0, 0.75, face0=math.radians(111 if acting.ON else 30)); sqq = 0.0
            elif t < q0 + 0.84:
                lq, bq, sqq, _ = board(t, q0, p_in, p_dq, 0.12, 0.2)
                fq = smooth_angle(math.atan2(p_in.y - w_q[-2].y, p_in.x - w_q[-2].x), math.radians(90), eio(rm(t, q0 - 0.1, q0 + 0.35)))
            elif t < (tq + 1.35 if acting.ON else tq - 1.7):
                lq, fq, bq, tlq, mvq = walk([p_dq, p_q], t, q0 + 0.84, 0.9, face0=math.radians(90)); sqq = 0.0
                fq = smooth_angle(fq, math.pi, eio(rm(t, q0 + 1.0, q0 + 1.5) if acting.ON else rm(t, q0 + 1.1, q0 + 1.8)))
            elif t < tq + 1.35:
                lq, fq, bq, tlq, mvq = walk([p_q, p_rd], t, tq - 1.7, 0.8, face0=math.pi); sqq = 0.0
            else:
                lq, fq, bq, tlq, mvq = walk([p_q, Vector((-0.8, 0.25, FL))] if acting.ON else [p_rd, Vector((-0.1, -0.2, FL)), Vector((0.75, 0.05, FL)), Vector((1.6, 0.1, FL))], t, tq + 1.35, 1.1, face0=math.pi); sqq = 0.0
            pose_pawn(Q, lq, fq, bq, 0.0, 1.0, sqq)
            kq = eio(rm(t, tq - 0.92, tq - 0.05)) * (1 - eio(rm(t, tq + 0.6, tq + 1.28)))
            cq = tq - 0.95 < t < tq + 1.3                     # his card out only at the reader (standing), the phone low otherwise
            if cq: tap_to(Q, I['rA'], kq)
            card_in_hand(Q, cq)
            pose_arm(Q, reach=kq if cq else -0.4, lift=0.55 * kq if cq else 0.0); phone_state(Q, 'phone.idleBus', None, t); card_in_hand(Q, cq)
            if cq: kept_tap(Q, I['rA'], kq); Q['plight'].data.energy = 0      # his thumb tipped 5.4 mm a frame with the per-frame fit
            tap_look(Q, I['rA'], t, tq)
            # the woman who already sits there, reading her phone; the seated passengers alive
            Ws = S['in_sit']; stand(Ws, Vector((0.56, 0.82, 0.87)), 0.0, t, 3.0); pose_arm(Ws, lift=0.2); phone_state(Ws, 'phone.idleBus', None, t)
            ok = (tap <= t < tap + 2.0) or t >= tq; show(I['sA'], 'reader.ok' if ok else 'reader.idle')
            cam = (tuple(inbus((1.9, -2.7, 2.15)) + Vector((-0.3 * u, 0.25 * u, -0.1 * u))), tuple(inbus((-0.6, -0.7, 1.35))), 30, 2.2, tuple(inbus((-0.5, -0.75, 1.4))), 0.5)
        else:
            env('metro'); P = S['m_you']; tap = C['tap4b']
            rd = MO + Vector((1.25, 1.05, 0))
            p0 = MO + Vector((4.0, 2.6, 0)); p1 = MO + Vector((1.25, 2.12 if not HUMANS else 1.62, 0))      # far enough that the hand stops at the reader, not in it
            if t < tap + 0.9:
                loc, face, bob, tilt, mv = walk([p0, p1], t, tap - 3.2, 1.2)
                face = smooth_angle(face, math.radians(-90), eio(rm(t, tap - 1.0, tap - 0.6)))
                lean = 0.08 * math.sin(rm(t, tap - 0.25, tap + 0.35) * math.pi)
                pose_pawn(P, loc, face, bob, lean)
            else:
                md = dict(MODES['metro']); t1 = tap + 0.9
                loc, face, bob, tilt, mv = walk([p1, md['edge'] + Vector((0.0, 0.0, 0))], t, t1, 1.25, face0=math.radians(-90))
                if t > t1 + 1.45:      # only once she has reached the edge
                    loc, bob, sq, ub = board(t, t1 + 1.45, md['edge'], md['inside'], md['step'], md['floor'])
                    pose_pawn(P, loc, md['face'], bob, 0.0, 1.0, sq)
                else: pose_pawn(P, loc, face, bob, tilt)
            reach = 0.85 * eio(rm(t, tap - 0.7, tap - 0.05)) * (1 - eio(rm(t, tap + 0.4, tap + 0.9)))
            # the card only at the reader (22 Dec, ch4 swarm): carried on the walk it was fitted every frame and her ring finger
            # flipped 53 mm (steady: 304 hits, all hers, 138.8-141.9 s); before it the phone hangs low in her hand
            card = tap - 0.7 < t < tap + 0.9            # she stands at the reader from tap - 0.77
            if card: tap_to(P, S['m_reader'], reach / 0.85)
            card_in_hand(P, card)
            if card: pose_arm(P, reach=reach, lift=max(0.55 * reach, 0.25 * eio(rm(t, tap + 0.5, tap + 0.9)))); phone_state(P, 'phone.idleMetro', None, t); P['plight'].data.energy = 0
            elif t < tap: pose_arm(P, reach=-0.4); phone_state(P, 'phone.idleMetro', None, t)
            else: m = eio(rm(t, tap + 0.95, tap + 1.7)); pose_arm(P, reach=-0.4 * (1 - m), lift=0.25 * m); phone_state(P, 'phone.idleMetro', None, t)
            card_in_hand(P, card)
            if card: kept_tap(P, S['m_reader'], reach / 0.85)      # the card flat on the ring, the kept fingers round it
            show(S['m_rscr'], 'reader.ok' if t >= tap else 'reader.idle')
            # 22 Dec (ch4 swarm): the platform was empty (the three waiting people stood out of the pane, the train stood
            # there from the first frame). Now the train rolls in and stops while the bus half is still speaking, the doors
            # open as "på stationen eller perronen" starts, and the people waiting beside the doors (in the pane) get on
            # before her; she checks in at the reader first and is the last to go (the train waits).
            t_stop = L0('c4_3') + 0.15; t_open = t_stop + 0.35
            xt = 0.5 * 1.55 * (t_stop - t) ** 2 if t < t_stop else 0.0                      # braking in from the right, about 30 km/h (its open
            # cab end trails out of the pane; the end that crosses the pane faces away from the camera)
            lf.pose_train(xt, rm(t, t_open, t_open + 0.8))
            for i, (w0, dx, tb) in enumerate(((Vector((-0.95, 1.05, 0)), 0.0, t_open + 1.0), (Vector((-4.05, 1.25, 0)), -4.6, t_open + 1.35),
                                              (Vector((-1.75, 1.6, 0)), 0.0, t_open + 2.4))):
                plat_board(S['m_wait'][i], t, tb, MO + w0, dx, i)
            # from the platform, beside the reader: the screen, her card going to it, the open train behind
            cam = (tuple(MO + Vector(lerp3((3.4, 3.6, 1.75), (3.0, 3.2, 1.7), eio(u)))), tuple(MO + Vector((1.15, 1.25, 1.2))), 30, 2.4, tuple(MO + Vector((1.25, 1.2, 1.2))), 0.5)
    # ---------------- 1 Reglen
    elif sid == 'hook':
        on = C['hopOn']; sw = C['swipe1']; sl = C['slip1']
        if t < 2.35:
            env('day'); pose_street_bus(t)
            P = S['st_you']
            if t < on - 0.8: stand(P, STOP, math.radians(90), t)
            else:
                loc, face, bob, tilt, sq, ub = go_board(t, on - 0.8, 'bus')
                pose_pawn(P, loc, face, bob, tilt, 1.0, sq)
            pose_arm(P); phone_state(P, 'phone.idleBus', None, t)
            ch12_waiters(t)
            uu = rm(t, 0, 2.35)
            cam = (lerp3((7.4, -10.8, 2.1), (6.8, -10.0, 2.0), eio(uu)), (2.3, -3.4, 1.3), 30, 2.4, (2.8, -3.6, 1.1), 0.6)
        elif t < sl + 0.07:     # match cut on the case object (camplan INCUTS 'hook'): into her screen, out of the slip
            cam = bus_inside_ots(t, S['in_you'], Vector((0.4, -0.3, FL)), math.radians(170), 2.35, sl + 0.07, 'phone.idleBus', 'phone.done', sw, True, (t - 2.35) * 6)
        else:                   # the slip has just landed (the slam is the cut)
            env('dark'); slip_on_desk(S['slips'][0], t, sl + 0.07, Vector((0, 0, 0.006)), 0.06, 0.8)
            flash(t, [sl + 0.07]); cam = desk_cam(t, sl + 0.07, b, [sl + 0.07])
    elif sid == 'case1':
        # he runs in on "løb hen til bussen", steps on, the doors shut, the bus leaves; his check-in lands after that
        cam = ch12_case1(t, a, b)
    elif sid in ('tr1', 'glemt8'):
        env('rail'); P = S['r_you']; md = MODES['train']
        stand(P, md['wait'], md['face'], t); pose_arm(P, lift=0.3)
        phone_state(P, 'phone.idleTog' if sid == 'tr1' else 'phone.lock', None, t)
        pose_train(S['rail']['train'], 0.0, 1.0)
        for i, w in enumerate(S['r_wait']):
            if sid == 'glemt8' and i == 0:     # the platform lives: a commuter walks past between her and the train
                _alight(w, [RO + Vector((3.4 + 4.5, -2.1, 0)), RO + Vector((3.4 - 4.5, -2.15, 0))], t, a + 1.2, None, 1.25)
            else: stand(w, RO + Vector((-5.5 - 3 * i, -3.6 + 0.8 * i, 0)), math.radians(80), t, i)
        cam = ots(md['wait'], md['face'], u, back=0.75, side=0.36, up=0.32, lens=34)
    elif sid == 'me1':
        env('metro'); P = S['m_you']; md = MODES['metro']
        stand(P, md['wait'], md['face'], t); pose_arm(P, lift=0.3); phone_state(P, 'phone.idleMetro', None, t)
        lf.pose_train(0.0, 1.0)
        for i, w in enumerate(S['m_wait']): stand(w, MO + Vector((-4.0 - 2.6 * i, 2.4 + 0.9 * (i % 2), 0)), math.radians(-90 + 25 * i), t, i)
        cam = ots(md['wait'], md['face'], u, back=0.75, side=0.36, up=0.32, lens=34)
    # ---------------- 2 Hvad tæller som "før"
    elif sid == 'rule2':
        # ch12: "Checket ind" lands on "er", 0.2 s ahead of "gennemført": the focus blur into the cut starts at 28.90,
        # so on the word itself (29.17) the green was already half out of focus
        env('day'); P = S['st_you']; t_ok = W('c2_2', 'gennemført') - 0.22; t_cam = W('c2_2', 'påstigning') - 0.5
        # ch12: her point of view holds still until the cut (camplan INCUTS rule2, 29.40); she sets off on the cut, so her
        # foot is on the door step on "påstigning" (before: 0.2 s after the cut, the step after the word); seen from the
        # street she lowers the phone to her side once it says "gennemført" and walks on with it, eyes on the door
        tc = camplan.INCUTS['rule2'][0][0]; t_on = tc + 0.02
        pose_street_bus(t, close=board_done(t_on) + 0.4)
        if t < t_on: stand(P, STOP, math.radians(90), t)
        else:
            loc, face, bob, tilt, sq, ub = go_board(t, t_on, 'bus'); pose_pawn(P, loc, face, bob, tilt, 1.0, sq)
        kl = eio(rm(t, tc + 0.05, tc + 0.6))
        pose_arm(P, lift=0.3 * (1.0 - kl), reach=-0.4 * kl); phone_state(P, 'phone.done' if t >= t_ok else 'phone.idleBus', 'ok' if t >= t_ok else None, t)
        ch12_waiters(t)
        if t < t_cam - 0.2: cam = ots(STOP, math.radians(90), rm(t, a, t_cam), back=0.8, side=0.34, up=0.34, lens=34)
        else: cam = (lerp3((7.0, -10.4, 2.0), (6.6, -9.9, 1.95), eio(rm(t, tc, b))), (2.4, -3.3, 1.3), 30, 2.4, (2.8, -3.4, 1.1), 0.6)
    elif sid == 'no2a':
        env('inside'); I = S['in']; pose_bus_inside(I, t, (t - a) * 8, True)
        P = S['in_sit']; loc = Vector((0.75, 0.72, 0.9)); stand(P, loc, math.radians(-90), t) if not HUMANS else stand(P, Vector((0.56, 0.82, 0.87)), 0.0, t)
        # ch12: eased in and out over 0.6 s (was ease-out over 0.45 s: the first frame of the lift moved her fingers
        # 5-6 mm in one frame, steady hits 5 at 31.20 s)
        k = eio(rm(t, a + 0.15, a + 0.75)); pose_arm(P, lift=0.2 * k, reach=-0.3 * (1 - k)); phone_state(P, 'phone.idleBus', None, t)
        cam = (tuple(inbus(lerp3((2.3, -1.5, 2.05), (2.1, -1.3, 2.0), eio(u)))), tuple(inbus((0.65, 0.55, 1.55))), 28, 2.4, tuple(inbus((0.6, 0.5, 1.5))), 0.4)
    elif sid == 'no2b':
        env('day'); x = 2.0 + 9.0 * (t - a) + 0.0
        pose_bus(S['bus'], x - 6.0, x, pitch=0.0, dz=0.004 * math.sin(t * 9), door=0.0)
        # ch12: the camera trucks along at 60 % of the bus's speed instead of being locked to it (a hard-clamped
        # follow, against the house rules): the bus pulls ahead through the frame, centre-left to centre-right, so the
        # picture says "it is driving away" on "Ikke mens bussen kører". One constant move matched to a moving subject.
        ax = -1.1 + 5.44 * (t - a)
        cam = ((ax + 3.0, -11.5, 2.0), (ax, -1.8, 1.6), 30, 3.0, (x - 6.0, -2.4, 1.5), 0.7)
    elif sid == 'yes2':
        env('day'); P = S['st_you']; pose_street_bus(t)
        stand(P, STOP, math.radians(90), t); ok = t >= C['ok2']
        pose_arm(P, lift=0.3 + 0.12 * math.sin(rm(t, C['ok2'], C['ok2'] + 0.3) * math.pi)); phone_state(P, 'phone.done' if ok else 'phone.idleBus', 'ok' if ok else None, t)
        cam = ots(STOP, math.radians(90), u, back=0.66, side=0.3, up=0.3, lens=38)
    elif sid == 'log2':
        l1, l2, l3, ll = C['log1'], C['log2'], C['log3'], C['logLine']
        if t < l2 - 0.2:     # the phone keeps the second
            env('day'); P = S['st_you']; pose_street_bus(t)
            stand(P, STOP, math.radians(90), t); pose_arm(P, lift=0.35); phone_state(P, 'phone.done', 'ok', t)
            cam = ots(STOP, math.radians(90), rm(t, a, l2), back=0.5, side=0.24, up=0.26, lens=44, push=0.12)
        elif t < l3 - 0.3:   # the bus logs when it leaves the stop
            env('day'); go = l2 + 0.1; x = pose_street_bus(t, go=go, close=go - 0.45)
            cam = (lerp3((-2.0, -11.0, 2.2), (-1.4, -10.6, 2.1), rm(t, l2 - 0.2, l3)), (1.0 + min(x, 14) * 0.6, -1.9, 1.6), 30, 3.0, (2.0 + min(x, 14) * 0.5, -2.0, 1.4), 0.6)
        elif t < ll - 0.35:  # the inspector logs when he gets on
            # ch12: he waits, then steps on so his foot is on the door step on "steg på" (before: 1.5 s ahead of the
            # words, inside before "registrerer" was said); the doors stay open until after the cut
            P = S['st_insp']; t_on = W('c2_9', 'steg') - 0.9
            env('day'); pose_street_bus(t, close=t_on + 1.75)
            if t < t_on: stand(P, STOP, math.radians(90), t)
            else:
                loc, face, bob, tilt, sq, ub = go_board(t, t_on, 'bus'); pose_pawn(P, loc, face, bob, tilt, 1.0, sq)
            cam = (lerp3((6.6, -9.4, 1.8), (6.2, -9.0, 1.75), rm(t, l3 - 0.3, ll)), (2.6, -3.2, 1.35), 32, 2.2, (2.85, -3.6, 1.2), 0.6)
        else:                # side by side (the times are drawn on top)
            env('dark'); cam = desk_cam(t, ll - 0.35, b, wide=True)
    # ---------------- 3 Sekunderne
    elif sid == 'slips3':
        env('dark'); t0 = W('c3_2', 'fire') + 0.1; hits = [t0 + 0.34 * i for i in range(4)]
        for i in range(4): slip_on_desk(S['slips'][i], t, hits[i], SLIP_REST[i], (i - 1.5) * 0.05, 0.62)
        t1000 = W('c3_3', '1.000', 0); flash(t, hits + [t1000])
        cam = desk_cam(t, a, b, hits, wide=True)
    elif sid == 'caseA':
        cam = story_case(t, a, b, 'man', None, C['aOn'], C['aGo'], C['aStop'], 'phone.idle41', 'phone.done41', phone_ear=(t < C['aGo'] + 0.45), run_from=-3.5, style='call')
    elif sid == 'caseB':
        cam = story_case(t, a, b, 'teen', None, C['bGo'] - 1.1, C['bGo'], C['bStop'], 'phone.idle8', 'phone.done8', run_from=-0.5, style='card')
    elif sid == 'caseC':
        cam = story_case(t, a, b, 'run', C['cRun'], C['cGo'] - 1.0, C['cGo'], C['cStop'], 'phone.idle4', 'phone.done4', run_from=-7.0, style='run')
    elif sid == 'caseD':
        on = C['dOn']; ds = C['dStop']; I = S['in']; seat = Vector((-2.14, -0.72, 0.9))
        P = S['in_sit']; Pi = S['in_insp']
        # 22 Dec (ch3): the shot opened on 0.35 s of the bus inside (the blur from caseC landing) and cut straight to the
        # street: a 10-frame flash. Now it stays on him sitting ("Og en mand sad i bussen") and cuts to the street on "da
        # kontrolløren", a frame boundary (W('c3_12', 'da') = 82.33 s)
        t_st = round(W('c3_12', 'da') * FPS) / FPS
        if 'bus' in S and t_st <= t < on + 1.0:     # the inspector steps on at the front door
            env('day'); pose_street_bus(t, close=board_done(on - 0.8) + 0.3)
            Q = S['st_insp']; loc, face, bob, tilt, sq, ub = go_board(t, on - 0.8, 'bus') if t >= on - 0.8 else (STOP, math.radians(90), 0, 0, 0, 0)
            pose_pawn(Q, loc, face, bob, tilt, 1.0, sq)
            cam = (lerp3((6.7, -9.5, 1.8), (6.4, -9.2, 1.75), eio(rm(t, t_st, on + 1.0))), (2.6, -3.2, 1.35), 32, 2.2, (2.85, -3.6, 1.2), 0.6)
        else:
            env('inside'); pose_bus_inside(I, t, 0, False)
            # 1 Jan 2027: on "Han checkede ind" we look out of his eyes at the phone. ots() looked for it at the pawns' seat, 21 cm
            # further forward, found none and showed the empty floor. Both ends are cuts, so he sits calm here and performs around it.
            pv = HUMANS and POV and acting.REC is None and on + 1.0 <= t < on + 3.6
            (acting.PLAIN.add if pv else acting.PLAIN.discard)(acting.name(P))
            stand(P, seat if not HUMANS else Vector((-2.34, -0.78, 0.87)), math.radians(0), t); ok = t >= ds
            # he acts: idle with the phone in his lap-high hand; once the inspector reaches him he holds the checked-in
            # phone out to him while he explains (c3_13 "forklarede ..."), lowers it as the note is written
            note = L0('c3_14'); t_sh = W('c3_13', 'forklarede,') + 0.6
            show_k = eio(rm(t, t_sh, t_sh + 0.7)) * (1.0 - 0.6 * eio(rm(t, note - 0.3, note + 0.5)))
            pose_arm(P, lift=0.3 + 0.2 * show_k, reach=0.55 * show_k); phone_state(P, 'phone.doneD' if ok else 'phone.idleD', 'ok' if ok else None, t)
            # the inspector comes down the aisle from the front, stops at him, writes the note
            ip, fi, bi, ti, mv = walk(AISLE_IN + [Vector((-1.3, -0.25, FL))], t, on + 1.2, 1.3, face0=math.pi)
            fi = smooth_angle(fi, math.atan2(seat.y - ip.y, seat.x - ip.x), eio(rm(t, on + 4.6, on + 5.3)))
            # not on the bus yet: he stays parked (posed at scale ~0 his hands flipped in the steady check, 400 hits)
            if t > on + 1.0: pose_pawn(Pi, ip, fi, bi, ti, 1.0)
            if HUMANS:
                ihead = lambda tt: wmat(Pi['head']).translation
                # his head: out of the far window while he sits (his own window is where the camera stands); up to the inspector once he stands over him; down at "Afgiften
                # blev stående" (eyes first, the head 3 frames later)
                t_up = on + 4.3; t_dn = L0('c3_15')
                lw = eio(rm(t, t_up + 0.1, t_up + 0.6)) * (1 - eio(rm(t, t_dn + 0.1, t_dn + 0.7)))
                w0 = 1.0 - eio(rm(t, ds - 1.1, ds - 0.6))           # the window, until he goes for his phone
                lp, ly = _look_angles(P, ihead(t)) if lw > 0 else (0.0, 0.0)
                dn = eio(rm(t, t_dn + 0.1, t_dn + 0.7))
                people.human.look(P, math.radians(lerp(lerp(lerp(14.0, 3.0, w0), lp, lw), 24.0, dn)), math.radians(lerp(lerp(lerp(8.0, 34.0, w0), ly, lw), 4.0, dn)))
                if acting.driven(P): pass            # look() is the whole look of a performing body; these switch on and off
                elif lw > 0.0 or t >= t_up: people._gaze(P, ihead(t) if lw > 0.3 and t < t_dn else wmat(P['ph']).translation)
                elif w0 > 0.5: people._gaze(P, wmat(P['head']).translation + wmat(P['root']).to_3x3() @ Vector((1.2, 1.7, 0.05)))   # out of the far window, not into the lens
                # the other passengers look up at the inspector as he comes past and stands there, each in their own time
                seat_life(t, look=[(on + 3.0, on + 7.6, ihead, (1,)), (on + 4.4, note + 0.4, ihead, (0,)), (on + 5.2, L1('c3_15') - 0.2, ihead, (2,))])
            if HUMANS and PROPS:
                if t > on + 1.0: people.scanner(Pi, eio(rm(t, note - 0.5, note + 0.2)))
            elif t > note - 0.4:
                S['in_pad'].location = ip + Vector((0.38 * math.cos(fi), 0.38 * math.sin(fi), 0.95)); S['in_pad'].rotation_euler = (0, math.radians(-35), fi - math.pi)
            if pv:
                thumb_lift(P, taps(t, ds - 0.48)); cam = pov(P, rm(t, on + 1.0, on + 3.6), cx=1210)      # the thumb lands as the screen turns to "checked in"; the clock card stands on the left
            elif not HUMANS and on + 1.0 <= t < on + 3.6:
                cam = ots(inbus(seat), 0.0, rm(t, on + 1.0, on + 3.6), back=0.85, side=0.32, up=0.42, lens=36, h=0.72)   # far enough back that the arm reads as an arm
            else:
                cam = (tuple(inbus(lerp3((-0.4, -3.1, 2.4), (-0.7, -2.8, 2.25), eio(u)))), tuple(inbus((-1.6, -0.55, 1.15))), 30, 2.4, tuple(inbus((-1.8, -0.6, 1.2))), 0.5)
    elif sid == 'why3':
        env('inside'); I = S['in']; pose_bus_inside(I, t, (t - a) * 7, True)
        P = S['in_you']; loc = Vector((-1.6, -0.55, FL)); stand(P, loc, math.radians(10), t)
        pose_arm(P, lift=0.3, reach=0.5 * eio(rm(t, L0('c3_17'), L0('c3_17') + 0.5))); phone_state(P, 'phone.done', 'ok', t)
        sp = min(1.8, max(0.9, 4.6 / max(0.5, L0('c3_17') - (a + 0.3))))
        ip, fi, bi, ti, mv = walk(AISLE_IN + [Vector((-0.8, -0.15, FL))], t, a + 0.3, sp, face0=math.pi)
        fi = smooth_angle(fi, math.atan2(loc.y - ip.y, loc.x - ip.x), eio(rm(t, L0('c3_17') - 0.2, L0('c3_17') + 0.5)))
        pose_pawn(S['in_insp'], ip, fi, bi, ti)
        if HUMANS and PROPS: people.scanner(S['in_insp'])
        if HUMANS:      # the seated passengers glance at the inspector coming down the aisle, each in their own time
            ihead = lambda tt: wmat(S['in_insp']['head']).translation; tk = L0('c3_17')
            seat_life(t, look=[(tk - 1.6, tk + 1.1, ihead, (0,)), (tk - 0.5, b, ihead, (2,))])
        cam = (tuple(inbus(lerp3((0.9, -3.2, 2.2), (0.4, -2.8, 2.05), eio(u)))), tuple(inbus((-1.0, -0.5, 1.3))), 30, 2.2, tuple(inbus((-1.3, -0.5, 1.3))), 0.5)
    elif sid == 'slow3':
        P = S['in_you']; cam = bus_inside_ots(t, P, Vector((0.3, -0.35, FL)), math.radians(170), a, b, 'phone.slow', None, None, True, (t - a) * 7)
        if t >= C['x3']: phone_state(P, 'phone.slow', 'bad', t)
        seat_life(t)
    # ---------------- 4 Basiskort og kortlæseren
    elif sid == 'kort4':
        env('dark'); o = S['cards']['basis']; loc, rot, _ = drop(t, a + 0.3, DO + Vector((0.1, -0.3, 0.9)), DO + Vector((0, 0, 0.008)), (0.4, -0.3, 0.9), (0, 0, 0.08))
        if t > a + 0.3: o.location = loc; o.rotation_euler = rot
        flash(t, [a + 0.62], 0.4); cam = desk_cam(t, a, b, [a + 0.62])
    elif sid == 'late4':
        env('inside'); I = S['in']; pose_bus_inside(I, t, (t - a) * 6, True)
        P = S['in_you']
        # 22 Dec (ch4 swarm): the bag was a box floating beside her that jumped 1.2 m onto a seat where a passenger sits
        # (into her). Now she carries it by its top in her left hand, stops by the free seat, leans a little and
        # sets it down on the free seat as "bagagen" is said; her hand stays on it a moment, then she straightens up. The bag is posed
        # from her body (and the seat), her hand follows it (IK), so nothing floats and nothing jumps.
        stop = Vector((0.62, 0.27, FL)); tb0 = C['x4a'] - 0.6; tb1 = C['x4a'] - 0.02     # in the aisle, the free seat on her left
        loc, face, bob, tilt, mv = walk([Vector((0.0, -0.32, FL)), Vector((0.36, 0.12, FL)), stop], t, a - 0.5, 0.95)
        face = smooth_angle(face, 0.0, eio(rm(t, tb0 - 0.5, tb0 - 0.05)))
        if HUMANS:
            w = people.WALK[0]; people.WALK[0] = None
            bend = 0.3 * eio(rm(t, tb0 - 0.25, tb0 + 0.3)) * (1 - eio(rm(t, C['x4a'] + 0.5, C['x4a'] + 1.05)))
            kh = 1.0 - eio(rm(t, C['x4a'] + 0.4, C['x4a'] + 1.6))                  # her left hand on the bag's top (a slow let-go: the thumb jumped 8 mm/frame at 0.35 s, the fingers 6 at 0.8 s)
            people.human.pose(P, loc, face, t=t, walk_k=w['k'] if w else 0.0, speed=w['speed'] if w else 1.0, dist=w['d'] if w else None,
                              arms='keep', bend=bend)     # left arm stays on IK (hand_on k 0 = its hang): a switch to FK made its fingers jump 45 mm (steady)
        else: pose_pawn(P, loc, face, bob, tilt)
        bs = (0.6, 0.6, 0.9); hb = 0.19 * bs[2]; fz = Vector((math.cos(face + math.pi / 2), math.sin(face + math.pi / 2), 0.0))   # a tall tote; her left
        carry = Vector((loc.x, loc.y, FL + 0.80 - hb)) + fz * 0.29      # its top at her hanging palm, clear of her hip
        on_seat = Vector((0.65, 0.70, 0.87 + hb))                         # on the free seat's cushion (0.43..0.80 x 0.60..1.04)
        ub = eio(rm(t, tb0, tb1)); bag = carry.lerp(on_seat, ub) + Vector((0, 0, 0.05 * math.sin(math.pi * ub)))
        def on_bag(b_, k_):
            sm = wmat(I['shake'])
            people.human.hand_on(P, 'l', sm @ (b_ + Vector((0, 0, hb + 0.004))), sm.to_3x3() @ Vector((0, 0, 1)),
                                 sm.to_3x3() @ Vector((math.cos(face - 0.52), math.sin(face - 0.52), 0.0)), k=k_)      # fingers 30 deg in across the bag: straight ahead rolled her shoulder 90-177 deg (hand check)
        yaw = face
        if acting.driven(P):
            # the bag hangs from her own swinging hand and goes with it to the seat; there her palm stays on it a moment. (A bag
            # posed on its own beside her left the captured arm behind: it turned over at 143.67 s, 10 cm at the elbow in a frame)
            acting.act.blend_to(P, 'l', lambda: on_bag(on_seat, 1.0), ub * kh, kf=eio(rm(t, tb0, tb1 + 0.5)) * kh, lift=0.05)      # the fingers flatten on it a little after the palm (6 mm a frame at the arm's own pace)
            Wb = wmat(I['shake']).inverted() @ people.human._body_mw(P); M_ = P['_M']; v = Wb.to_3x3() @ (M_['thigh_l'].translation - M_['thigh_r'].translation)
            yaw = smooth_angle(math.atan2(-v.x, v.y), 0.0, ub); bag = (Wb @ M_['hand_l'] @ Vector((0.0, 0.11, 0.02)) - Vector((0, 0, hb))).lerp(on_seat, ub) if ub < 1 else on_seat
        elif HUMANS: on_bag(bag, kh)
        S['in_bag'].location = bag; S['in_bag'].rotation_euler = (0, 0, yaw); S['in_bag'].scale = bs
        k = eio(rm(t, C['x4b'] - 0.7, C['x4b'] + 0.05))
        # her card ready at the waist, on our side of her (23 Dec: held up towards her left, as kit's hold_card does it at lift 1, her forearm went straight through her chest)
        pose_arm(P, reach=-0.4 * (1 - k), lift=0.0 if HUMANS else 0.35 * k); phone_state(P, 'phone.idleBus', None, t)
        card_in_hand(P, t > C['x4b'] - 0.7)
        cam = (tuple(inbus(lerp3((0.2, -3.0, 2.2), (0.5, -2.7, 2.05), eio(u)))), tuple(inbus((1.1, 0.1, 1.2))), 30, 2.4, tuple(inbus((1.3, 0.2, 1.2))), 0.5)
    elif sid in ('won4', 'lost4', 'tips4'):
        env('inside'); I = S['in']; pose_bus_inside(I, t, 0, False)     # the seated passengers breathe and blink (in pose_bus_inside)
        P = S['in_you']; at = Vector((RA.x + TAP_D, RA.y + 0.02, FL)); face = math.pi
        rscreen = inbus((RA.x + 0.13, RA.y, R_Z + 0.075))
        if reader_screen(I['rA']) is not None: rscreen = reader_screen(I['rA'])      # the real reader's display (smaller)
        ZK = 0.5 if PROPS else 1.0                                                     # so the zoom comes closer
        zoom = 0.0; scr = 'reader.idle'; tap = None; phone_up = False; tapk = 0.0; card = False
        if sid == 'won4':
            tap = C['err4'] - 0.1; scr = 'reader.vent' if t >= C['err4'] else 'reader.idle'
            zoom = eio5(rm(t, C['err4'] - 0.5, C['err4'] + 0.8)) - eio5(rm(t, C['app4'] - 1.6, C['app4'] - 0.2))
            phone_up = t >= C['app4'] - 0.3
            pose_pawn(P, at, face, idle(t)[0], 0.0)
        elif sid == 'lost4':
            tap = C['start4'] - 0.2; scr = 'reader.starter' if t >= C['start4'] - 0.1 else 'reader.idle'
            zoom = eio5(rm(t, C['start4'] - 0.6, C['start4'] + 0.7))     # one move in on the reader; it stays (one move per shot)
            pose_pawn(P, at, face, idle(t)[0], 0.0)
        else:
            t1, t2, t3 = C['tip1'], C['tip2'], C['tip3']; scr = 'reader.fejl'
            atB = Vector((RB.x - TAP_D, RB.y - 0.02, FL)); front = Vector((2.2, 0.05, FL))
            w0 = t1 - 0.95; arr = w0 + 0.9           # 1.44 m at 1.6 m/s: she is at reader B before the tap
            if t < w0: loc, f2, bob, tilt = at, math.pi, idle(t)[0], 0.0
            elif t < t2 - 0.15:
                loc, f2, bob, tilt, mv = walk([at, Vector((0.6, -0.35, FL)), atB], t, w0, 1.6, face0=math.pi, turn=0.9)
                f2 = smooth_angle(f2, 0.0, eio(rm(t, arr - 0.15, arr + 0.25)))     # turn to face reader B
            else:
                loc, f2, bob, tilt, mv = walk([atB, Vector((1.5, -0.05, FL)), front], t, t2 - 0.15, 1.2, face0=0.0)
                f2 = smooth_angle(f2, math.radians(40), eio(rm(t, t2 + 0.3, t2 + 0.9)))
            nod = 0.06 * math.sin(rm(t, t2 + 0.6, t2 + 1.2) * math.pi) ** 2
            pose_pawn(P, loc, f2, bob, tilt + nod)
            okB = t >= t1 + 0.6; show(I['sB'], 'reader.ok' if okB else 'reader.idle')
            kB = eio(rm(t, t1 - 0.25, t1 + 0.55)) * (1 - eio(rm(t, t1 + 1.0, t1 + 1.75)))
            if t1 - 0.6 < t < t1 + 1.9: tapk = kB; card = True
            phone_up = t >= t3 - 0.2
        show(I['sA'], scr)
        if tap is not None:      # the card in her hand goes to the reader and back (the phone is away meanwhile)
            tapk = eio(rm(t, tap - 0.95, tap - 0.05)) * (1 - eio(rm(t, tap + 0.6, tap + 1.4)))
            card = tap - 1.0 < t < tap + 1.5
        up_t = (C['app4'] - 0.3) if sid == 'won4' else ((C['tip3'] - 0.2) if sid == 'tips4' else None)
        wu = eio(rm(t, up_t - 0.45, up_t + 0.25)) if up_t is not None else 0.0     # the phone comes up, no snap
        if card: tap_to(P, I['rB'] if sid == 'tips4' else I['rA'], tapk)
        card_in_hand(P, card)
        if card: pose_arm(P, reach=-0.4 + 1.4 * tapk, lift=0.55 * tapk)     # from the lowered arm (-0.4) up to the reader, no pop
        else: pose_arm(P, lift=0.3 * wu, reach=-0.4 * (1 - wu))
        if sid == 'won4': phone_state(P, 'phone.doneNo' if t >= C['app4'] else 'phone.idleNo', 'ok' if t >= C['app4'] else None, t)
        elif sid == 'tips4': phone_state(P, 'phone.note', None, t)
        else: phone_state(P, 'phone.idleBus', None, t)
        card_in_hand(P, card)       # after the screen is set, so a screen change can't show through the card
        if card: kept_tap(P, I['rB'] if sid == 'tips4' else I['rA'], tapk); P['plight'].data.energy = 0
        # (kept_tap: the per-frame card fit tipped her index 12.6 mm and back between frames in won4, 158.5-159.1 s)
        wide = (tuple(inbus(lerp3((1.0, -2.9, 2.0), (0.7, -2.55, 1.9), eio(u)))), tuple(inbus((-0.5, -0.6, 1.4))), 30, 2.2, tuple(inbus((-0.6, -0.7, 1.4))), 0.5)
        if sid == 'tips4':
            wide = (tuple(inbus((0.4 + 0.5 * u, -3.2, 2.2))), tuple(inbus((0.6 + 0.6 * eio(rm(t, C['tip1'], C['tip2'] + 0.6)), -0.4, 1.3))), 28, 2.6, tuple(inbus((0.8, -0.4, 1.3))), 0.5)
            if t >= C['tip3'] - 0.2: wide = ots(inbus(P['root'].location), P['root'].rotation_euler.z, rm(t, C['tip3'] - 0.2, b), back=0.6, side=0.3, up=0.3, lens=38)
        if sid == 'won4' and C['app4'] - 0.3 <= t < C['doc4'] + 1.0:
            wide = ots(inbus(at), face, rm(t, C['app4'] - 0.3, C['doc4'] + 1.0), back=0.6, side=0.3, up=0.3, lens=38)
        close = (tuple(rscreen + Vector((0.62, -0.3, 0.1)) * ZK), tuple(rscreen), 62, 2.8, tuple(rscreen), 0.25)
        cam = tuple(lerp3(wide[0], close[0], zoom)) if not isinstance(wide[0], Vector) else tuple(Vector(wide[0]).lerp(Vector(close[0]), zoom))
        tg = Vector(wide[1]).lerp(Vector(close[1]), zoom)
        cam = (cam, tuple(tg), lerp(wide[2], close[2], zoom), lerp(wide[3], close[3], zoom), tuple(Vector(wide[4]).lerp(Vector(close[4]), zoom)), lerp(wide[5], close[5], zoom))
    # ---------------- 5 Mobilbillet
    elif sid in ('buy5', 'land5'):
        env('day'); P = S['st_you']; pose_street_bus(t)
        if sid == 'buy5':
            scr = 'phone.buying'; glow = 'wait' if t >= C['buy5'] else None; t_on = None
        else:
            scr = 'phone.ticket' if t >= C['land5'] else 'phone.buying'; glow = 'ok' if t >= C['land5'] else ('wait' if t >= C['press5'] else None)
            t_on = C['x5'] + 1.0
        if t_on and t >= t_on:
            loc, face, bob, tilt, sq, ub = go_board(t, t_on, 'bus'); pose_pawn(P, loc, face, bob, tilt, 1.0, sq)
        else: stand(P, STOP, math.radians(90), t)
        pose_arm(P, lift=0.3); phone_state(P, scr, glow, t)
        thumb_lift(P, taps(t, (C['buy5'] if sid == 'buy5' else C['press5']) - 0.3))     # her thumb on 'Køb' as the voice says it
        if t_on and t >= t_on - 0.2: cam = (lerp3((7.0, -10.4, 2.0), (6.6, -9.9, 1.95), rm(t, t_on, b)), (2.4, -3.3, 1.3), 30, 2.4, (2.8, -3.4, 1.1), 0.6)
        else: cam = ots(STOP, math.radians(90), rm(t, a, t_on or b), back=0.6, side=0.28, up=0.3, lens=40)
    # ---------------- 6 Telefonen døde
    elif sid == 'dead6':
        P = S['in_you']; die = C['die6']
        if t < die + 2.6:
            cam = bus_inside_ots(t, P, Vector((0.3, -0.35, FL)), math.radians(170), a, die + 2.6, 'phone.ticket', 'phone.dead', die, True, (t - a) * 7, glow1=None)
            if t >= die: P['plight'].data.energy = 0.0; dead_panic(P, t, die, 0.3, sigh=True)
            flash(t, [die])
        else:
            env('inside'); I = S['in']; pose_bus_inside(I, t, (t - a) * 7, True)
            loc = Vector((0.3, -0.35, FL)); stand(P, loc, math.radians(170), t)
            pose_arm(P, reach=0.6 * eio(rm(t, die + 3.6, die + 4.1)), lift=0.2); phone_state(P, 'phone.dead', None, t); P['plight'].data.energy = 0
            # down the aisle middle (clear of the seats and reader A's pole), stopping in front of her
            ip, fi, bi, ti, mv = walk([Vector((-3.0, -0.05, FL)), Vector((-1.4, -0.08, FL)), Vector((-0.75, -0.25, FL))], t, die + 2.5, 1.6, face0=0.0)
            fi = smooth_angle(fi, math.atan2(loc.y - ip.y, loc.x - ip.x), eio(rm(t, die + 4.0, die + 4.6)))
            pose_pawn(S['in_insp'], ip, fi, bi, ti)
            if HUMANS and PROPS: people.scanner(S['in_insp'])
            cam = (tuple(inbus(lerp3((-0.2, -2.9, 2.1), (-0.1, -2.6, 2.0), rm(t, die + 2.6, b)))), tuple(inbus((-0.1, -0.4, 1.35))), 32, 2.2, tuple(inbus((0.0, -0.4, 1.35))), 0.5)
    elif sid in ('after6',):
        env('dark'); o = S['dk_phone']; o.location = DO + Vector((0, 0, 0.012)); o.rotation_euler = (0, 0, 0.0)
        on = a + 0.8; show(S['dk_scr'], 'phone.ticket' if t >= on else 'phone.dead')
        S['dk_pl'].data.energy = 10 if t >= on else 0
        flash(t, [C['x6']], 0.7); cam = desk_cam(t, a, b, top=(0.314, 1.3, 1.2))   # the phone left of the panel (captions/panels: Right)
    elif sid == 'fyn6':
        die = C['fyn6'] + 0.6; paid = C['paid6']
        if t < paid - 1.6:
            P = S['in_you']; cam = bus_inside_ots(t, P, Vector((0.3, -0.35, FL)), math.radians(170), a, paid - 1.6, 'phone.doneFyn', 'phone.dead', die, True, (t - a) * 7, glow1=None)
            if t >= die: P['plight'].data.energy = 0; dead_panic(P, t, die, 0.3, shake_at=1.2, sigh=False)   # settled 1 s before the match cut
        else:
            env('dark'); o = S['dk_phone']; o.location = DO + Vector((-0.28, 0, 0.012)); o.rotation_euler = (0, 0, 0.0)
            show(S['dk_scr'], 'phone.paid' if t >= paid else 'phone.dead'); S['dk_pl'].data.energy = 10 if t >= paid else 0
            # the slip waits above the picture from the cut on (1 Jan 2027): it used to appear 3 frames after it, so its shadow darkened a desk that had just lit up, like a blink
            slip_on_desk(S['slips'][6], max(t, paid - 1.2 - 0.32), paid - 1.2, Vector((0.03, 0.02, 0.006)), -0.04, 0.55)   # beside the phone: the panel has the right
            flash(t, [C['drop6']], 0.6); cam = desk_cam(t, paid - 1.6, b, [C['drop6']], top=(0.25, 1.55, 1.45))
    # ---------------- 7 Zoner
    elif sid in ('zone7', 'add7'):
        env('rail'); R = S['rail']; R['pose_car'](R['car'], t)
        P = S['rc_you']; loc = Vector((0.4, -0.45, 0.45)); face = math.pi
        stand(P, loc, face, t); pose_arm(P, lift=0.3)
        if sid == 'zone7': phone_state(P, 'phone.zones', None, t)
        else: phone_state(P, 'phone.ticket' if t >= C['add7'] + 0.7 else ('phone.buying' if t >= C['add7'] - 0.4 else 'phone.zones3'), 'ok' if t >= C['add7'] + 0.7 else None, t)
        if sid == 'add7': thumb_lift(P, taps(t, C['add7'] - 0.6))     # she taps the add-on just before it starts buying
        if sid == 'zone7': cam = (tuple(RI + Vector(lerp3((3.6, -4.8, 3.6), (3.0, -4.3, 3.2), eio(u)))), tuple(RI + Vector((-0.2, 0.4, 1.2))), 30, 3.0, tuple(RI + Vector((0.4, -0.4, 1.3))), 0.5)
        else: cam = ots(RI + loc, face, u, back=0.6, side=0.3, up=0.3, lens=38)
    # ---------------- 8 Pendlerkort
    elif sid in ('pend8', 'cal8', 'exp8'):
        env('dark'); o = S['cards']['pendler']
        tc = C['card8'] if sid == 'pend8' else a - 1.0
        loc, rot, _ = drop(t, tc - 0.32, DO + Vector((-0.2, -0.3, 0.9)), DO + Vector((-0.22, 0, 0.008)), (0.4, -0.3, 0.9), (0, 0, 0.1))
        if t > tc - 0.32: o.location = loc; o.rotation_euler = rot
        if sid == 'exp8':
            if t >= C['exp8'] + 0.15 and t > tc - 0.32:      # the card goes dark: swap to its dim twin (no material edits while rendering)
                S['card_dim'].location = o.location; S['card_dim'].rotation_euler = o.rotation_euler; o.location = (0, 0, -100)
        if sid in ('pend8', 'cal8'):
            ts = C['tag8'] if sid == 'pend8' else a - 1.0
            slip_on_desk(S['slips'][7], t, ts, Vector((0.36, 0.02, 0.006)), -0.06, 0.5)
        hits = [C['card8']] if sid == 'pend8' else []
        flash(t, hits, 0.4); cam = desk_cam(t, a, b, hits)
    # ---------------- 9 Prisen
    elif sid == 'price9':
        env('dark'); p1, p11, p2 = C['p1000'], C['p1100'], C['p750']     # 2027: one slip under each of the three columns
        slip_on_desk(S['slips'][0], t, p1, Vector((-0.6, 0.0, 0.006)), 0.05, 0.62)
        slip_on_desk(S['slips'][5], t, p11, Vector((0.0, 0.01, 0.006)), -0.02, 0.62)
        slip_on_desk(S['slips'][4], t, p2, Vector((0.6, 0.02, 0.006)), -0.05, 0.62)
        flash(t, [p1, p11, p2]); cam = desk_cam(t, a, b, [p1, p11, p2], wide=True, tgt=Vector((0.0, -0.32, 0.0)))   # slips in the upper middle: the company chips go under them
    # ---------------- 10 Kan du klage?
    elif sid in ('route10', 'site10', 'form10', 'write10', 'reason10', 'gaeld10'):
        env('dark')
        if sid in ('form10', 'write10', 'reason10'):
            o = S['dk_phone']; o.location = DO + Vector((-0.28, 0, 0.012)); o.rotation_euler = (0, 0, 0.0)
            show(S['dk_scr'], 'phone.klage' if sid == 'form10' else 'phone.note2'); S['dk_pl'].data.energy = 9
        if sid == 'write10':      # attach what you have: her hand brings the slip in beside the phone (22 Dec swarm)
            vt = W('c10_8', 'Vedlæg'); slip_by_hand(S['slips'][0], t, vt - 0.2, vt + 0.65, Vector((0.03, 0.02, 0.006)), -0.04, 0.55)
        elif sid in ('route10', 'reason10', 'gaeld10'):
            slip_on_desk(S['slips'][8 if sid == 'gaeld10' else 0], t, a - 1.0, Vector((0.03 if sid in ('write10', 'reason10') else 0.3 if sid != 'route10' else 0.0, 0.02, 0.006)), -0.04 if sid in ('write10', 'reason10') else -0.06, 0.55)
        hits = []
        if sid == 'gaeld10':
            hits = [C['gaeld'], C['gebyr']]; slip_on_desk(S['slips'][9], t, C['gaeld'], Vector((-0.3, -0.02, 0.006)), 0.08, 0.55)
        if sid == 'reason10': hits = [C['proof10']]
        flash(t, hits, 0.6 if sid != 'gaeld10' else 1.0)
        cam = desk_cam(t, a, b, hits, wide=(sid == 'site10'), top={'form10': (0.034, 1.3, 1.2), 'write10': (0.25, 1.55, 1.45), 'reason10': (0.25, 1.45, 1.4)}.get(sid))   # phone (and slip) left, panels right
    elif sid == 'fee10':
        env('dark'); hit = C['fee160']
        for k, co in enumerate(S['coins']):
            tl = hit + 0.06 * k; loc, rot, _ = drop(t, tl - 0.3, DO + Vector((0.05 * k - 0.1, -0.05 * k, 0.8 + 0.1 * k)), DO + Vector((0.0, 0.0, 0.006 + 0.012 * k)), (0.6, 0.3, 1.0), (0, 0, 0.3 * k))
            back = eio(rm(t, C['back160'], C['back160'] + 0.6))
            if t > tl - 0.3: co.location = loc + Vector((0, -0.35 * back, 0)); co.rotation_euler = rot
        flash(t, [hit], 0.5); cam = desk_cam(t, a, b, [hit])
    elif sid in ('movia10', 'dsb10', 'not10'):
        env('dark'); F = S['st']['f100']
        n, tl = (39, C['m39']) if sid == 'movia10' else (64, C['d64'])
        dimk = eio(rm(t, C['not10'], C['not10'] + 0.8)) if sid == 'not10' else 0.0
        if sid == 'not10': n, tl = 64, a - 5.0
        keys = [(i, j) for j in range(10) for i in range(10)]
        PDIM = (0.2, 0.24, 0.32, 0.1)     # the other ones must stay visible: 39 of 100 means 61 you can see too
        for idx, k in enumerate(keys):
            o = F['tok'][k]; col = PDIM; z = 0.0     # no fade up from DIM: that read as 3 black frames at the cut
            if idx < n:
                ta = tl + idx * 0.014; uu = rm(t, ta, ta + 0.25)
                col = mix4(col, AMB2, eo(uu)); z = hop(rm(t, ta, ta + 0.4), 0.3)
            col = mix4(col, (0.12, 0.14, 0.18, 0.05), dimk)
            o.color = col; o.location.z = z
        for o in S['idx'].values(): o.color = DIM; o.location.z = 0
        cam = pct_cam(t, a, b, [tl] if sid != 'not10' else [])
    # ---------------- the 253 (was 216)
    elif sid.startswith('field'):
        env('dark')
        for o in S['st']['f100']['tok'].values(): o.color = DIM
        hits = []
        if sid == 'field3':
            pose_216(t, 'late', C['f63'], C['f62'], lambda i: GRNC if i in LATE_WON else None); hits = [C['f63'], C['f62']]
            if t > C['fMetro']:
                for i in LATE_METRO:
                    o = S['idx'][i]; k = rm(t, C['fMetro'], C['fMetro'] + 0.45)
                    o.color = mix4(HELD, PINK, eo(k)); o.location.z = hop(k, 0.6) + 0.15 * eo(rm(t, C['fMetro'] + 0.45, C['fMetro'] + 0.8)); s = 1 + 0.2 * eo(k); o.scale = (s, s, s)
        elif sid == 'field4': pose_216(t, 'card', C['f11'], C['f11red']); hits = [C['f11red']]
        elif sid == 'field5': pose_216(t, 'mobil', C['f29'], C['f29red']); hits = [C['f29red']]
        elif sid == 'field6': pose_216(t, 'show', C['f15'], C['f2'], lambda i: AMB2 if i in SHOW_REDUCED else None); hits = [C['f2']]
        elif sid == 'field7': pose_216(t, 'zone', C['f14'], C['f14red']); hits = [C['f14red']]
        elif sid == 'field8': pose_216(t, 'exp', C['f22'], C['f22red']); hits = [C['f22red']]
        elif sid == 'field10':
            five = {i: GRNC for i in LATE_WON + OTHER_CANCELLED}   # the 6 won: 4 cancelled (green), 2 reduced (amber)
            five.update({i: AMB2 for i in SHOW_REDUCED})
            for i in range(NDEC):
                o = S['idx'][i]; col = mix4(DIM, (0.3, 0.32, 0.36, 0.25), eo(rm(t, a, a + 0.6))); z = 0.0; s = 1.0
                if i in five:
                    k = rm(t, C['f5'], C['f5'] + 0.5)
                    if k > 0: col = mix4(col, five[i], eo(k)); z = hop(k, 0.9) + 0.25 * eo(rm(t, C['f5'] + 0.5, C['f5'] + 0.9)); s = 1 + 0.3 * eo(k)
                elif i < FG['late'][1]:
                    tb = C['f63b'] + i * 0.012; v = rm(t, tb, tb + 0.3)
                    if v > 0: col = mix4(col, HELD, eo(v)); z = hop(rm(t, tb, tb + 0.4), 0.18)
                o.color = col; o.location.z = z; o.scale = (s, s, s)
            hits = [C['f5']]
        flash(t, hits, 0.35)
        # field3: one move in on the three cancelled ones; back to the wide for the metro 12 through a focus blur (camplan)
        keys = {'field3': [(C['f62'] + 0.5, LATE_WON), (camplan.INCUTS['field3'][0][0], None, 0)],
                'field6': [(C['f2'] + 0.4, SHOW_REDUCED)],
                'field10': [(C['f5'] + 0.6, LATE_WON + OTHER_CANCELLED + SHOW_REDUCED)]}.get(sid, [])
        cam = field_cam(t, a, b, hits, keys=keys)
    # ---------------- 11 Det vigtigste
    elif sid in ('bus11', 'end'):
        # the closing image (22 Dec swarm, ch9to11): she is on the bus, checked in. She sits by the far window, the green
        # "Checket ind" glow on her phone; on "Du kan læse mere" she lowers it into her lap and looks up and ahead while
        # the town slides past in a low warm sun. ONE camera move over both shots (the same place, so no cut): it starts
        # close on her and eases back through the near wall to the whole bus (pull out = the journey goes on, the end)
        a0 = shot('bus11')[0]; e0 = shot('end')[0]; e1 = shot('end')[1]
        env('inside'); I = S['in']; pose_bus_inside(I, t, 5.5 * (t - a0), True)
        for o in I['pass']:      # the low-poly trees filled the window behind her head: out of the way (x only, which
            if o.name.startswith('in_tree'): o.location.x = 300.0      # pose_bus_inside sets again in every other shot)
        P = S['in_you']; P['seated'] = True; P['floor_z'] = FL
        pose_pawn(P, Vector((0.56, 0.82, 0.87)), 0.0, t=t)
        down = eio(rm(t, e0 + 0.5, e0 + 2.0))                      # the phone goes down into her lap, no snap
        pose_arm(P, lift=0.3 - 0.22 * down); phone_state(P, 'phone.done', 'ok', t)
        P['plight'].data.energy *= 1.0 - 0.6 * down
        up = eio(rm(t, e0 + 1.0, e0 + 2.6))
        if P.get('human'):      # head down to the green "Checket ind", then up, a little towards the window
            if acting.driven(P):        # one look that wanders from the screen to the windscreen side; two looks, one after the other, turned her head in one frame
                e_ = people.human._body_mw(P) @ people.human.eye(P); d0 = P['ph'].matrix_world.translation - e_; d1 = Vector(inbus((6.0, 2.6, 1.7))) - e_
                people._gaze(P, e_ + d0.normalized().slerp(d1.normalized(), up) * lerp(d0.length, d1.length, up ** 3))
            else:
                people.human.look(P, lerp(math.radians(24), math.radians(-3), up), lerp(math.radians(-4), math.radians(14), up))
                P.pop('look_py', None)          # the bones keep it this frame; no other shot turns her head, so it must not carry over
                if up > 0: people._gaze(P, inbus((6.0, 2.6, 1.7)))       # out of the windscreen side, far away
        P.pop('seated', None); P.pop('floor_z', None)                # in_you stands in every other shot
        sn = S['in_endsun']; sn.location = (2.7, 0.25, 1.95)          # low sun through the windscreen, onto her face
        sn.rotation_euler = (Vector((0.62, 0.8, 1.55)) - Vector(sn.location)).to_track_quat('-Z', 'Y').to_euler()
        k = eio(rm(t, a0, e1 - 2.0))
        c0, c1 = Vector((1.28, -0.80, 1.38)), Vector((0.05, -3.35, 1.95))
        g0, g1 = Vector((0.60, 0.80, 1.40)), Vector((0.75, 0.55, 1.25))
        cam = (tuple(inbus(c0.lerp(c1, k))), tuple(inbus(g0.lerp(g1, k))), 35.0, lerp(2.4, 3.2, k), tuple(inbus(Vector((0.6, 0.8, 1.45)))), 0.35)
    # ---------------- chapter cards and everything else: the dark desk, the light moving slowly
    else:
        env('dark'); cam = desk_cam(t, a, b, wide=True)
    if cam is None: env('dark'); cam = desk_cam(t, a, b, wide=True)
    if DRY[0]: return cam
    cam = camplan.apply(rid, t, a, b, cam, list(RENDERS), tuple(DO), prev_end, msurf=match_surf)
    if os.environ.get('CAMDBG'): print('CAMDBG', rid, round(t, 3), a, b, [round(x, 2) if isinstance(x, float) else x for x in cam[2:4]])
    loc, tgt, lens, fs, foc, shk = cam[:6]
    jolt = cam[6] if len(cam) > 6 else None
    if 'in' in S:
        # a camera standing outside the (now closed) bus looks in where the near wall would be, like a film set's
        # wild wall: the near side's window band, pillars, glass, door and upper panel drop out of the camera's view
        # (they still cast shadows) and its lower panel stays as a low sill, so nothing above the far seats is missing
        outside = ENVNOW[0] == 'inside' and (Vector(loc) - BO).y < -1.08
        if S['in'].get('cut') != outside:
            S['in']['cut'] = outside
            for o in S['in']['near']:
                if o.name.startswith(('in_wN1_lo', 'in_wN2_lo')):
                    o.visible_camera = True
                    if 'z0' not in o: o['z0'] = o.location.z; o['h0'] = o.dimensions.z
                    hh = (0.9 - 0.3) if outside else o['h0']
                    o.scale.z = hh / o['h0']; o.location.z = 0.3 + hh / 2 if outside else o['z0']
                else: o.visible_camera = not outside
        # cmp4: people come in through that doorway, and the leaves the camera doesn't see still shade what is inside them:
        # a black band ran down the man's jeans as his leg went through (136.9-137.2). Open doors there.
        if S['in'].get('dopen') != (sid == 'cmp4'):
            S['in']['dopen'] = sid == 'cmp4'
            for o in S['in']['near']:
                if o.name.startswith('in_door'):
                    if 'dz0' not in o: o['dz0'] = o.location.z
                    o.location.z = o['dz0'] - (100.0 if sid == 'cmp4' else 0.0)
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)
    if POVUP[0] is not None: level_on_screen(S['cam'], max(0.0, min(1.0, 1.0 - ((Vector(loc) - POVCAM[0]).length - 0.05) / 0.5)))
    if camplan.LEVEL[0] is not None:     # a match cut: the object's top is the picture's top while it fills the frame
        POVUP[0] = Vector(camplan.LEVEL[0][0]); level_on_screen(S['cam'], camplan.LEVEL[0][3])
        w_ = camplan.LEVEL[0][1]     # the object sits on the same spot on both sides of the cut
        CAMSHIFT[0] = CAMSHIFT[0] * (1 - w_) + camplan.LEVEL[0][2] * w_; CAMSHIFT[1] *= 1 - w_
    hide_near_heads(S['cam'].location)
    if (S['cam'].data.shift_x, S['cam'].data.shift_y) != tuple(CAMSHIFT): S['cam'].data.shift_x, S['cam'].data.shift_y = CAMSHIFT

# ...... phone screens as display glass (PC checklist 10 Dec, from Reel 19 v5: "The phone screen became too bright, so
# you can't see ... much else on it"): in Cycles lkit's screen material (image as base colour AND emission) blows out
# to white and blooms. Every phone.* image becomes a display: black glass, the image only as light, at SCRK; the light
# the screen throws on hand and face is turned down to match, and it no longer shows as a disc in the glass.
import lkit as _lk
SCRK = float(os.environ.get('DA_SCRK', '0.42')); PLK = float(os.environ.get('DA_PLK', '0.35')); SCRGLOSS = float(os.environ.get('DA_SCRGLOSS', '0.08'))
_tex_mat0 = _lk.tex_mat
def _screen_mat(key, strength=1.0, rough=0.35):
    if not key.startswith('phone'): return _tex_mat0(key, strength, rough)
    name = 'tx_%s_scr%.2f' % (key, SCRK)
    if name in _lk.IMG: return _lk.IMG[name]
    m = _tex_mat0(key, strength, rough).copy(); m.name = name
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    for l in list(nt.links):
        if l.to_node == bs and l.to_socket.name == 'Base Color': nt.links.remove(l)
    bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Emission Strength'].default_value = SCRK
    # 23 Dec: under the bus's ceiling strips the glass mirrored a white band over the screen and washed out the green
    # tick and the time (case1 12.64, caseA 62.58: "Checket ind" is the point of those shots). A real screen has an
    # anti-reflection coating: a twelfth of the old mirror (a quarter left tips4 grey). DA_SCRGLOSS=1 = the old glass.
    for k_, v_ in (('Coat Weight', 0.35), ('Specular IOR Level', 0.6)):
        try: bs.inputs[k_].default_value = v_ * SCRGLOSS
        except Exception: pass
    m['afk_pro'] = 1; _lk.IMG[name] = m
    return m
_lk.tex_mat = _screen_mat; tex_mat = _screen_mat
_phone_state0 = phone_state
def phone_state(P, key, glow=None, t=0.0):
    # a waiting screen: the lit dot runs, 8 frames each (24 Dec, the PC's frames of buy5 showed them standing still). It
    # moves on whole frames, so never inside the shutter
    if key in ('phone.buying', 'phone.slow'): key += ('.a', '', '.c')[int(t * 30 + 1e-3) // 8 % 3]
    _phone_state0(P, key, glow, t)
    if 'plight' in P: P['plight'].data.energy *= PLK
def build_da(ids, mblur):
    r = build(ids, mblur)
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith('phone') and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])
        if o.type == 'LIGHT' and o.parent is not None and ('_ph' in o.parent.name or o.parent.name.startswith('dk_')):
            try: o.visible_glossy = False
            except Exception: pass
    crew = [P['col'] for P in FIGS + people.EXTRA if P.get('human')]     # out of the depsgraph while the sets go up (every part added re-evaluated all the people)
    for c in crew: c.hide_viewport = True
    import sets_da; sets_da.apply(S, lambda: FIGS + people.EXTRA)     # the set look (sets_da.py); DA_SETS=0 = the kit sets as before
    for c in crew: c.hide_viewport = False
    import details; details.apply(list(ids), FIGS, lf.ST.get('train'))     # the train's rear wall, navy shoes: three shots only; the bus doorways and the houses outside the bus
    bpy.context.view_layer.update()
    return r

def screens_mode():
    """dry run (Mads 10 Dec: a phone screen shown to the viewer faces the camera squarely and is readable): every <step>th
    frame of each render id, every visible phone.* screen in frame -> angle between the screen's normal and the line to
    the camera, roll of the screen's long edge in the picture, size in pixels, blocked or not. -> motion/screens/<id>.json
    blender -b --python shots.py -- screens <step> 1 all|<ids>"""
    import json, math as _m
    from bpy_extras.object_utils import world_to_camera_view
    argv = kit.argv; step = int(argv[1]); items = argv[3:]
    ids = list(RENDERS) if items in ([], ['all']) else items
    sc = bpy.context.scene; build_da(sorted(set(ids)), False); preload()
    bpy.app.handlers.frame_change_pre.clear()
    os.makedirs(HERE + '/motion/screens', exist_ok=True)
    scr = [o for o in bpy.data.objects if str(o.get('tex', '')).startswith('phone') and o.type == 'MESH']
    cam = sc.camera
    for rid in ids:
        sid, lay = RENDERS[rid]; CUR['id'] = rid; set_pane(lay); a, b = shot(sid)
        W, H = sc.render.resolution_x * sc.render.resolution_percentage / 100, sc.render.resolution_y * sc.render.resolution_percentage / 100
        rows = []
        for f in range(int(round(a * FPS)), int(round(b * FPS)), step):
            sc.frame_set(f)
            try: pose(sc)
            except Exception: rows.append({'t': round(f / FPS, 3), 'err': 1}); continue
            vl = bpy.context.view_layer; vl.update(); dg = bpy.context.evaluated_depsgraph_get()
            cp = cam.matrix_world.translation
            for o in scr:
                if o.hide_render or not o.visible_camera or o.matrix_world.to_scale().x < 0.3: continue
                par = o.parent
                hidden = False
                while par is not None:
                    if par.hide_render or par.matrix_world.translation.z < -20: hidden = True
                    par = par.parent
                if hidden: continue
                mw = o.matrix_world; c = mw.translation
                vs = [mw @ v.co for v in o.data.vertices]
                pv = [world_to_camera_view(sc, cam, v) for v in vs]
                if any(q.z <= 0 for q in pv): continue
                xs = [q.x * W for q in pv]; ys = [q.y * H for q in pv]
                ix0, ix1 = max(0, min(xs)), min(W, max(xs)); iy0, iy1 = max(0, min(ys)), min(H, max(ys))
                if ix1 <= ix0 or iy1 <= iy0: continue
                area = (max(xs) - min(xs)) * (max(ys) - min(ys)); inf = (ix1 - ix0) * (iy1 - iy0) / max(area, 1e-6)
                n = (mw.to_3x3() @ Vector((0, 0, 1))).normalized(); tc = (cp - c).normalized()
                cosv = max(-1.0, min(1.0, n.dot(tc)))
                if cosv <= 0: continue            # its back is to us
                up = mw.to_3x3() @ Vector((0, 1, 0)); p0 = world_to_camera_view(sc, cam, c); p1 = world_to_camera_view(sc, cam, c + up.normalized() * 0.05)
                roll = _m.degrees(_m.atan2((p1.x - p0.x) * W, (p1.y - p0.y) * H))
                dr = (c + n * 0.002 - cp).normalized(); org = cp.copy(); left = (c - cp).length - 0.003
                for _k in range(4):     # what the camera cannot see (her own hidden head) does not block
                    hit, loc, nn, idx, ho, mx = sc.ray_cast(dg, org, dr, distance=left)
                    if not hit or ho is None or ho.visible_camera: break
                    left -= (loc - org).length + 0.002; org = loc + dr * 0.002; hit = False
                fwc = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)); axis = _m.degrees(_m.acos(max(-1.0, min(1.0, -n.dot(fwc)))))
                rows.append({'t': round(f / FPS, 3), 'o': o.name, 'axis': round(axis, 1), 'tex': o.get('cur', o['tex']) if o.get('cur') else o['tex'],
                             'ang': round(_m.degrees(_m.acos(cosv)), 1), 'roll': round(roll, 1),
                             'h': round(max(ys) - min(ys)), 'w': round(max(xs) - min(xs)), 'in': round(inf, 2), 'bb': [round(ix0), round(H - iy1), round(ix1), round(H - iy0)],
                             'blk': (ho.name if hit and ho is not None else '')})
        json.dump({'W': W, 'H': H, 'rows': rows}, open(HERE + '/motion/screens/%s.json' % rid, 'w'))
        big = [r for r in rows if r.get('h', 0) >= 120]
        print('SCREENS', rid, len(rows), 'big', len(big), 'max ang %.0f' % max([r['ang'] for r in big] or [0]))

if kit.argv and kit.argv[0] == 'screens': screens_mode()
else:
    # The first frame a process poses (the PC starts one process per render id, and again after a stop) is posed twice: people and
    # readers stand parked until then, and what reads their matrix_world in the frame still finds them there. At 2:20 (cmp4.R)
    # her head hung 43 degrees down in that one frame. The same after any jump in time or to another id.
    _pose_once, _LAST = pose, [None, 0.0]
    import arms                       # arms beside legs, bodies and poles, not in them (arms.json, worked out in the cloud)
    def pose(scene, *args):
        if DRY[0] or acting.REC is not None or T_OVR[0] is not None: return _pose_once(scene, *args)
        t_ = scene.frame_current_final / FPS
        if _LAST[0] != CUR['id'] or abs(t_ - _LAST[1]) > 0.1:
            _pose_once(scene, *args); bpy.context.view_layer.update()
        _LAST[0], _LAST[1] = CUR['id'], t_
        r_ = _pose_once(scene, *args)
        if HUMANS: arms.frame(CUR['id'], t_, FIGS + people.EXTRA, S['cam'], scene, FPS)
        return r_
    if HUMANS and os.environ.get('HANDCHECK') == '1':
        # check runs only: a hand through what it holds (phone, card) or a joint past its human range is an error (BRIEF-CHECKLIST, 11 Dec)
        _pose_plain = pose
        def frame_faults(scene):
            """everything wrong with the people in the posed frame, as messages"""
            import limits, tuck
            bad = []; seen = lambda P_: P_.get('human') and P_['root'].matrix_world.translation.z > -50
            bpy.context.view_layer.update()
            cone_, fore_ = limits.CONE['upperarm'], limits.CONE['lowerarm']; limits.CONE['lowerarm'] = (fore_[0], 68.0)   # a real forearm turns about 80; hers passes 66 on the way back from the reader (cmp4.R 141.4)
            limits.CONE['upperarm'] = (cone_[0], 90.0)     # people turn the upper arm in to about 90 degrees (a forearm across the
            try:                                                                            # belly); the kit poses to 80, its performed arms may pass that by a few degrees
                for P_ in FIGS + people.EXTRA:   # joints in human range (limits.py, PR 27): every visible person, every frame
                    if not seen(P_): continue
                    lr_ = limits.check(P_)
                    if lr_['over']: bad.append('JOINT %s %s' % (P_['root'].name, sorted(lr_['joints'])))
            finally: limits.CONE['upperarm'], limits.CONE['lowerarm'] = cone_, fore_
            for P_ in FIGS:
                if not seen(P_) or not P_.get('held'): continue
                if P_.get('_hold', (0, 0, False))[2] and not P_.get('_card'): continue   # phone at the ear: the cheek touches it (counted as skin)
                r_ = people.human.hand_check(P_)
                if r_['hits'] and P_.get('hph') is not None and not P_.get('_card') and people.phone_press(P_) <= 0.002: continue     # a soft pad lies on the glass, no more (1.8 mm at most, two frames at 140.1)
                if r_['hits']: bad.append('HAND %s %s' % (P_['root'].name, sorted(k for k, v in r_['per'].items() if v)))
            for P_ in FIGS + people.EXTRA:      # a shoe through a trouser leg, a waistband through a sweater, in the picture (3 points and up show)
                if not seen(P_) or not P_.get('tuck'): continue
                n3 = {k_: n_ for k_, n_ in tuck.layer_poke(P_, S['cam'], scene=scene).items() if n_ >= 3}
                if n3: bad.append('CLOTHES %s %s' % (P_['root'].name, sorted(n3)))
            return bad
        FAULTS, FAULT_LOG = {}, os.environ.get('DA_FAULTS')
        def pose(scene, *args):
            r_ = _pose_plain(scene, *args)       # the camera: cam_only() asks for it when a shot carries on from the one before
            if acting.REC is not None or DRY[0]: return r_     # a planning pass, or only the camera asked for: nothing to check
            if not FAULT_LOG:
                bad = frame_faults(scene)
                if bad: raise RuntimeError(bad[0])
            elif scene.frame_current % 2 == 0:
                # DA_FAULTS=<file>: write every fault down and go on, so the steady run (every frame) does this check on the way
                bad = frame_faults(scene)
                for fc in _lk.FRAME_CHECKS:        # sets_da's test of people against the new seats, poles and walls (the check mode calls it itself)
                    try: fc(CUR['id'], scene.frame_current / FPS)
                    except RuntimeError as e: bad.append(str(e)[:120])
                for m in bad: FAULTS.setdefault(m, []).append('%s@%.2f' % (CUR['id'], scene.frame_current / FPS))
            return r_
        if FAULT_LOG:
            import atexit, json
            def _write_faults():
                with open(FAULT_LOG, 'w') as fh: json.dump({k: [len(v)] + v for k, v in FAULTS.items()}, fh, indent=1)
            atexit.register(_write_faults)
    if HUMANS and os.environ.get('DBGSIDE'):
        # debug stills only: look at her phone hand from outside (DBGSIDE=front|side) and print our phone vs the held one
        _pose_dbg = pose
        def pose(scene, *args):
            _pose_dbg(scene, *args)
            bpy.context.view_layer.update()
            cam = S['cam']; best = None
            for P_ in FIGS:
                if P_.get('hph') is None or P_['root'].location.z < -50: continue
                d_ = (P_['ph'].matrix_world.translation - cam.matrix_world.translation).length
                if best is None or d_ < best[0]: best = (d_, P_)
            if best is None: return
            P_ = best[1]; pm = P_['ph'].matrix_world; hm = P_['hph'].matrix_world
            n_o = (pm.to_3x3() @ Vector((-1, 0, 0))).normalized(); n_h = (hm.to_3x3() @ Vector((0, 0, 1))).normalized()
            print('DBGPH', P_['root'].name, 'offset_mm', round((pm.translation - hm.translation).length * 1000, 1),
                  'normal_deg', round(math.degrees(n_o.angle(n_h)), 1), 'scale', tuple(round(v, 3) for v in P_['ph'].matrix_world.to_scale()),
                  'top_deg', round(math.degrees((pm.to_3x3() @ Vector((0, 0, 1))).angle(hm.to_3x3() @ Vector((0, 1, 0)))), 1))
            if os.environ.get('DBGHPH'):
                for o_ in [P_['hph']] + list(P_['hph'].children): o_.hide_render = False; o_.visible_camera = True
            c = pm.translation; up = (pm.to_3x3() @ Vector((0, 0, 1))).normalized()
            loc = c + n_o * 0.45 if os.environ['DBGSIDE'] == 'front' else c + n_o * 0.25 + up.cross(n_o).normalized() * 0.4
            cam.location = loc; cam.rotation_euler = (c - loc).to_track_quat('-Z', 'Y').to_euler()
            cam.data.lens = 40; cam.data.shift_x = cam.data.shift_y = 0.0
    if os.environ.get('DA_CAMDUMP'):
        # the camera path as a by-product of a run that poses every frame anyway (steady): folder for tools/camaudit.py,
        # so the 13,000 frames are not posed once more by a motion run
        import atexit, json
        CAMREC, JREC, _pose_cam = {}, {}, pose
        JOINTS = ('pelvis', 'head', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'foot_l', 'foot_r', 'nose'); NOSE = Vector((0.06, 0.08, 0.10))      # nose: a point off the head's axes, moves with every turn of it
        def pose(scene, *args):
            r_ = _pose_cam(scene, *args)
            if not DRY[0] and acting.REC is None:
                if CAMREC and CUR['id'] not in CAMREC: _write_cams()       # what is done can be read while the run goes on
                bpy.context.view_layer.update()
                c_ = scene.camera; m_ = c_.matrix_world
                CAMREC.setdefault(CUR['id'], {})[scene.frame_current] = [round(v, 7) for v in (*m_.translation, *(m_.to_quaternion() @ Vector((0, 0, -1))), c_.data.lens)]
                for P_ in FIGS + people.EXTRA:      # and where everybody's joints are: tools/jointaudit.py looks for one-frame jumps
                    if not P_.get('human') or P_['root'].matrix_world.translation.z < -50: continue
                    mw_, pb_ = P_['arm'].matrix_world, P_['arm'].pose.bones
                    JREC.setdefault(CUR['id'], {}).setdefault(P_['root'].name, {})[scene.frame_current] = [round(v, 4) for n_ in JOINTS for v in (mw_ @ pb_[n_].head if n_ != 'nose' else mw_ @ pb_['head'].matrix @ NOSE)]
            return r_
        def _write_cams():
            os.makedirs(os.environ['DA_CAMDUMP'], exist_ok=True)
            for rid, fr in CAMREC.items():
                with open(os.path.join(os.environ['DA_CAMDUMP'], rid + '.json'), 'w') as fh:
                    json.dump({'fr': sorted(fr), 'cam': [fr[f] for f in sorted(fr)], 'obj': {}, 'joints': JOINTS, 'people': JREC.get(rid, {})}, fh)
        atexit.register(_write_cams)
    import jitter      # puts the repaired frames of steady.json on top of the pose (media main: pipeline3d/humans/JITTER.md)
    pose = jitter.steady(pose, HERE, lambda: _lk.CUR.get('id'))
    import details      # the travel card in the hand from the start of the shot, not only at the reader (details.CARD_TO)
    pose = details.held(pose, lambda: _lk.CUR.get('id'), S, people.human._grip_store)
    pose = details.slide_on(pose, lambda: _lk.CUR.get('id'), S, shot)      # why3: no house vanishes behind the bus
    run_long(build_da, pose, RENDERS, HERE)
