# reels/24-hunden/blender/shots.py: Reel 24 "Hunden på skødet" (Movia bus 400S, 500 kr., decision 26-0186) as
# Blender plates in the pro look (pipeline3d/blender/LOOK.md: Cycles, real materials, vinyl figures, Megascans paving).
# Mads, 10 Dec 2026: every video made before the method changes waits for its Blender rebuild; cut 1 (three.js, 3 Dec)
# keeps its approved script, voice and timing. The clock is cut 1's voice timeline (../remotion/src/timeline.json).
# The slip, letter, photo drawing ("Tegnet af os"), TABT stamp, scanner screen and line sign are cut 1's own drawings,
# baked to tex/*.png by ../remotion/bake.mjs. Remotion draws captions, chips, the photo border + rings, the route
# labels, rewind, tag "Afgiftsklage · historie 24", end card and grade on top of the plate (composition Reel24Plate),
# pinned with points.json (this file, mode `points`).
#
# ONE PICTURE (Mads 8 Dec 2026): the dog bag. Empty on the desk in frame one, full on the bus, empty on the seat in the
# inspector's photo, the route line on the desk runs THROUGH it, full again when you step off at the end.
#
# Camera (cam.py presets, media repo main PR 19): the camera timeline is CAMS below, separate from the narration's
# shots. One eased move per camera shot; a cut only where the place or the time changes; the one whip is the rewind;
# transitions are made by the camera (into the flash, through the slip paper to the letter, rack focus).
#   ~/bpyenv/bin/python shots.py -- camcheck                     (the camera rules; numpy only, fast)
#   ~/bpyenv/bin/python shots.py -- still 25 16 hook@0.6 lap@10.0      (cloud test stills, CPU)
#   blender -b --python shots.py -- check 10 1 all              (pose every 2nd frame: 0 errors before any render)
#   blender -b --python shots.py -- clip 10 1 all               (figures vs solids, camera inside a solid)
#   blender -b --python shots.py -- points 10 1 all             (screen points for the Remotion overlay -> points.json)
#   blender -b --python shots.py -- faces 3                      (faces vs the caption block -> FACEHIT lines, faces.json)
#   blender -b --python shots.py -- seqmb 100 256 all           (PC final: out/<shot>/<frame>.jpg, resumable)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'blender'))
# 24 Dec: subs.py (from the Danish long video, claude/project-thread-qnlic8) gives lkit's seqmb a better count of the blur
# steps (a grid of rays + every person's joints): the old count gave 2 steps coming out of the paper at 23.1 s (24 needed)
# and too few in the lift and his walk. Reel 24's copy also carries main's whip fix (PR 82): without it the fastest frame of
# the rewind whip (4.87 s) was taken for a cut and rendered sharp. No kit file changes; DA_SUBS=0 turns both off
sys.path.insert(0, _D)   # 28 Dec: Blender on the PC doesn't look in the script's own folder (Reel 26's PC test stopped at import subs)
import subs; subs.load()
from lkit import *
import lkit, cam
HERE = _D
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1, real=1).items(): kit.K.setdefault(k_, v_)
# real=1: the real people from pipeline3d/humans (Mads chose them 10 Dec 2026; humans.blend in afk-assets/humans/)
REAL = kit.K.get('real', 1) >= 1   # real people (pipeline3d/humans) + the real dog and bag; real=0 = the old pawns + GLB
if REAL:
    sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'humans'))
    import human, grasp, limits
    import face as hface        # living eyes (kit PR 42); "face" is a local name for a heading in this file
# grip fit (PR 23, BRIEF-CHECKLIST 11 Dec): fingers touch the scanner, the bag handles, the bag and the dog, never go
# through. -- check also runs human.hand_check() on every posed figure each frame and fails the frame on any hit.
CHECKMODE = '--' in sys.argv and sys.argv[sys.argv.index('--') + 1:][:1] == ['check']
HC = {'frames': 0, 'hits': 0, 'per': {}, 'lim_frames': 0, 'lim_over': 0, 'lim_joints': {}}
# GRIPFIT=0 skips the finger fit (only for the motion dry run: it tracks roots, heads and hand positions, which the
# fit doesn't move, and the fit costs ~20 s a frame on a cloud CPU). Never for renders, -- check or -- clip.
GRIPFIT = os.environ.get('GRIPFIT', '1') != '0'
human.AUTO_GRASP = GRIPFIT
if os.environ.get('ALIVE'): human.ALIVE = float(os.environ['ALIVE'])
# steady held props (22 Dec review; Reel 20's one-frame finger flips, Reel 21's R21_STEADY): the inspector's scanner hand
# and the walker's hand on the bag handles keep hand-set fingers, so each grip is fitted once and cached. The seated man
# keeps living fingers on the bag and the dog (Mads 11 Dec: animate the fingers); the check counts finger jumps
# (FINGERJUMP). Eyes live for everyone. R24_STEADY=0 = living fingers for all three.
STEADY = os.environ.get('R24_STEADY', '1') == '1'
ALIVE_BASE = human.ALIVE
if os.environ.get('SMOOTH0'): limits.SMOOTH = False      # debugging only: the wrist search before PR 36
if os.environ.get('IDLE'): human.IDLE = float(os.environ['IDLE'])       # debugging only: standing weight shift (kit PR 42)
if CHECKMODE:
    import atexit
    atexit.register(lambda: print('HAND_CHECK frames', HC['frames'], 'hits', HC['hits'], HC['per']))
    atexit.register(lambda: print('FINGERJUMP', {k: v for k, v in FJ.items() if not k.endswith(':prev')}))
    atexit.register(lambda: print('LIMITS frames', HC['lim_frames'], 'over', HC['lim_over'], HC['lim_joints']))

# ---------- the clock: cut 1's timeline ----------
_T = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
TL.update(_T)
TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in _T['shots']]
TL['layout'] = {s['id']: 'reel' for s in _T['shots']}
kit.configure(dur=_T['duration'], workdir=HERE, seed=24)
tex_dir(os.path.join(HERE, 'tex'))
C = _T['cues']
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {sid: (sid, 'reel') for sid, a, b in TL['shot_list']}
def SNAP(x): return round(x * FPS) / FPS     # shot edges on whole frames (kit.shot_at counts frames)
SH = {sid: (SNAP(a), SNAP(b)) for sid, a, b in TL['shot_list']}
DUR = _T['duration']

# ---------- places ----------
# Street (kit.build_street): road along x, the stop pole at x 4.6, pavement y < -3.6 at z 0.15. The GLB bus stands
# with its front door at the stop when bus x = 0. Inside the bus everything is given in the GLB model's own
# coordinates (pipeline3d/assets/build/bus.py: floor z 0.40, door side -y, front +x, seats every 0.8 m) and parented to
# the bus body, so it rides, rocks and brakes with the bus. GLB x -> body x: + OFF.
OFF = 2.85 - 4.15
SEAT_TOP = 0.89                         # seat cushion top (FLOOR 0.40 + 0.44 + 0.05)
YOU_AT = (-1.84, -0.52, SEAT_TOP + 0.005)   # you: the aisle seat behind the middle door, door side, facing forward
WIN_SEAT = (-1.90, -0.98, SEAT_TOP)     # the window seat beside you (the bag goes there when the dog is out)
LAP_Z = SEAT_TOP + 0.005 + 0.144         # top of your lap
BAG_LAP = (-1.40, -0.52, LAP_Z + 0.012)         # the bag on your lap (turned so its head hole faces forward)
DOG_LAP = (-1.39, -0.52, LAP_Z + 0.012)         # the dog sitting on your lap
if REAL:    # the seated man's thighs (human.sit, measured: thigh tops x -1.59, z 1.075, knees x -1.39): mid-thigh, clear of the belly
    LAP_Z = 1.072
    BAG_LAP = (-1.50, -0.52, LAP_Z + 0.02)
    DOG_LAP = (-1.48, -0.38, LAP_Z + 0.01)     # on his left thigh, aisle side: the dog comes out one way while the bag goes the other (to the window seat), so no hand goes through the bag
LIFT_Z, LIFT_HUMP, BAG_T0 = float(os.environ.get('LIFT_Z', 0.18)), 0.26, 0.12   # 22 Dec review: 0.38 lifted the dog's head 10 cm over his neck, over his face for 0.4 s; 0.18 keeps it under his chin
LIFT_CLEAR = 0.11                                  # hands over the rim: wrist this far above it (fingers hang ~8 cm below)   # real people's lift: dog up 38 cm, hands 26 cm over the bag's rim, the bag slides from 0.12 s after the lift starts (fingertips 4-13 cm clear of it; tuned 11 Dec against the hand check)
INSP_AT = (-0.40, -0.60, 0.404)          # clear of the door poles (GLB x -0.72 / 0.92, y -0.95)          # the inspector, in front of you by the middle door
MID_DOOR_X = 0.10                       # middle door centre (GLB x)
X_STOP = 0.0                            # bus x when it stands at the stop
D = DO                                  # the dark desk (lkit: far away at y -400)
# desk layout (z = 0 is the desk top). Hook: the slip and the empty bag. Later: letter, photo, the route through the bag, slip.
# The Reel is a tall frame, so the desk is laid out from near (bottom of the frame) to far (top).
DK_SLIP0 = Vector((0.0, -0.40, 0.006)); DK_BAG0 = Vector((0.05, 0.45, 0.0))
DK_LETTER = Vector((-0.80, 0.25, 0.004)); DK_PHOTO = Vector((-0.78, -0.48, 0.010))
DK_BAG = Vector((0.45, 0.62, 0.0)); DK_SLIP = Vector((0.45, -0.42, 0.006))
ROUTE = (Vector((0.45, 0.06, 0.012)), Vector((0.45, 1.30, 0.012)))      # Påstigning (near) -> Afstigning (far), through the bag
BAG_S = 1.2                             # the desk props are big (Reel 19 scale); the bag is scaled to match the slip

# ---------- the bus over time (seconds -> bus x, wheel distance, front door, middle door, rocking) ----------
SPEED = 8.0
def bus_x_inside(t):
    a, b, c = C['brake'], C['stopped'], C['doors2c'] + 0.15
    brakeD = SPEED * (b - a) / 2
    if t < a: return X_STOP - brakeD + SPEED * (t - a)
    if t < b: k = (t - a) / (b - a); return X_STOP - brakeD + SPEED * (b - a) * (k - k * k / 2)
    if t < c: return X_STOP
    dt = t - c
    return X_STOP + (0.9 * dt * dt if dt < 5 else 22.5 + 9.0 * (dt - 5))   # pulls away, levels out at 9 m/s
def bus_state(t, sid):
    """x, front door, middle door, moving, braking (0..1)"""
    if sid == 'board':                    # the stop where you get on: front door open until it closes behind you
        return X_STOP, 1 - eio(rm(t, C['doors1'], C['doors1'] + 0.3)), 0.0, False, 0.0
    if sid in ('tip', 'send'):            # the stop where you get off: the middle door opens, you step out, it leaves
        d2 = eio(rm(t, C['doors3'], C['doors3'] + 0.3)) * (1 - eio(rm(t, C['doors3c'], C['doors3c'] + 0.3)))
        dt = max(0.0, t - C['go3']); return X_STOP + 1.4 * dt * dt + 0.2 * dt, 0.0, d2, t > C['go3'], 0.0
    x = bus_x_inside(t)
    d2 = eio(rm(t, C['doors2'], C['doors2'] + 0.3)) * (1 - eio(rm(t, C['doors2c'], C['doors2c'] + 0.3)))
    moving = t < C['stopped'] or t > C['doors2c'] + 0.15
    brk = math.sin(math.pi * rm(t, C['brake'], C['stopped'] + 0.25))
    return x, 0.0, d2, moving, brk

FLASH = SNAP(C['flash'])
REWIND = SNAP(C['rewind'])      # the camera cuts to the street whip here (frame 141), inside the 'hook' render id
INSIDE = {'hook', 'free', 'lap', 'check', 'uneasy', 'photo', 'freeze', 'slip'}
DESK = {'complain', 'rule', 'route', 'lost'}
def hook_time(t):
    """the new opening (Mads 22 Dec 2026, review A1) replays the bus at the check: hook time runs 1:1 with the story's
    time so the dog comes out on the hook's "op" (cue hookLift -> lift); once it sits on his lap the replay slows into a
    hold just before the photo (the flash stays the mid-Reel reveal, never in the hook)"""
    T = t + (C['lift'] - C['hookLift'])
    T1 = C['land'] + 0.5; cap = C['flash'] - 0.35
    if T <= T1: return T
    tau = cap - T1          # same speed on both sides of T1 (a 1.0 s constant halved the speed in one frame: the
    return T1 + (cap - T1) * (1 - math.exp(-(T - T1) / tau))     # motion check's camera kink at 2.67 s)
def actor_time(t):
    """the photo holds still from the flash until the slip starts printing"""
    return FLASH if FLASH <= t < SH['slip'][0] else t

# ---------- materials, decals ----------
def alpha_mat(key, strength=1.0):
    """an image with transparency (the stamp): emission from the image, alpha from its alpha"""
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
def decal(name, w, h, key, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), strength=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(alpha_mat(key, strength))
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o
TINY = (1e-4, 1e-4, 1e-4)
def vis(o, on, s=1.0): o.scale = (s, s, s) if on and s > 1e-4 else TINY
def pulse_(t, t0, w=0.5): return math.sin(math.pi * rm(t, t0, t0 + w)) if t0 <= t <= t0 + w else 0.0
def ring_(t, t0, amp, freq=11.0, decay=9.0):
    return amp * math.sin((t - t0) * freq) * math.exp(-(t - t0) * decay) if t >= t0 else 0.0

def glb(name, s=1.0, parent=None):
    """our GLB kit model (dog / dogbag) with physically based surfaces; returns (root, parts)"""
    import look
    g, parts, objs = look.import_glb(name)
    look.resurface(objs, {
        'bag': lambda c, ao: look.plain('bag_fabric', c, 0.78, sheen=0.5, ao=ao),
        'bag_mesh': lambda c, ao: look.plain('bag_mesh', c, 0.7, sheen=0.3, ao=ao),
        'blanket': lambda c, ao: look.plain('blanket', c, 0.9, sheen=0.8, ao=ao),
        'dog': lambda c, ao: look.plain('dog_coat', c, 0.62, sheen=0.4, coat=0.15, ao=ao),
        'dog_light': lambda c, ao: look.plain('dog_light', c, 0.62, sheen=0.4, ao=ao),
        'dog_dark': lambda c, ao: look.plain('dog_dark', c, 0.6, sheen=0.3, ao=ao),
        'collar': lambda c, ao: look.plain('collar', c, 0.35, coat=0.5, ao=ao),
    })
    for n, o in parts.items():
        if n.startswith('shadow'): o.hide_render = True; o.hide_viewport = True
        if o.rotation_mode != 'XYZ': o.rotation_mode = 'XYZ'
        o['e0'] = list(o.rotation_euler)
    if parent: g.parent = parent
    g.scale = (s, s, s)
    return g, parts

def tint_shirt(P, hexcol):
    """the cast's plaid shirt + jeans are one texture: recolour only the shirt (everything that isn't denim blue),
    keeping the weave and folds, so the story's coral is on the shirt and the jeans stay jeans"""
    o = next((o for o in P['mesh'] if 'casualsuit' in o.name), None)
    if o is None: return
    m = o.material_slots[0].material.copy(); o.material_slots[0].material = m
    nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); base = bs.inputs['Base Color']
    if not base.links: return
    src = base.links[0].from_socket; nt.links.remove(base.links[0])
    N = nt.nodes.new; L = nt.links.new
    sep = N('ShaderNodeSeparateColor'); sep.mode = 'HSV'; L(src, sep.inputs[0])
    def op(kind, a, b):
        n = N('ShaderNodeMath'); n.operation = kind
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    blue = op('MULTIPLY', op('MULTIPLY', op('GREATER_THAN', sep.outputs[0], 0.5), op('LESS_THAN', sep.outputs[0], 0.78)),
              op('GREATER_THAN', sep.outputs[1], 0.12))
    bw = N('ShaderNodeRGBToBW'); L(src, bw.inputs[0])
    lum = op('MULTIPLY', bw.outputs[0], 2.2)
    rgb = N('ShaderNodeRGB'); rgb.outputs[0].default_value = srgb(hexcol) + (1,) if len(srgb(hexcol)) == 3 else srgb(hexcol)
    tin = N('ShaderNodeVectorMath'); tin.operation = 'SCALE'; L(rgb.outputs[0], tin.inputs[0]); L(lum, tin.inputs['Scale'])
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'
    fac = [x for x in mix.inputs if x.name == 'Factor' and x.type == 'VALUE'][0]; ca, cb = [x for x in mix.inputs if x.type == 'RGBA']
    L(blue, fac); L(tin.outputs[0], ca); L(src, cb)
    L([x for x in mix.outputs if x.type == 'RGBA'][0], base)

REALDOG = kit.K.get('realdog', 1 if REAL else 0) >= 1

def dogkit(kind, s=1.0, parent=None, fur_body=True, carried=False):
    """the dog / the dog bag: realdog.py (a terrier with real hair, a soft fabric carrier) or the old GLB kit model;
    same parts interface (head, tail, flap pivots carry 'e0')"""
    if not REALDOG: return glb(kind, s, parent)
    import realdog
    if kind == 'dog': g, parts = realdog.build_dog('rdog', parent, fur_body=fur_body)
    else: g, parts = realdog.build_carrier('rbag', parent, carried=carried)
    for o in parts.values():
        if isinstance(o, list): continue
        if o.rotation_mode != 'XYZ': o.rotation_mode = 'XYZ'
        o['e0'] = list(o.rotation_euler)
    g.scale = (s, s, s)
    return g, parts

WARMS = 'carry_l' if REAL else 'still'
DOG_IN_Y = 0.035 if REALDOG else -0.01     # the real dog's head sits through the hole (its skull is further back)

def _hide_tree(o):
    o.hide_render = True
    for c in o.children: _hide_tree(c)

def path_dist(fn, a, t, step=1 / 30):
    """distance walked along fn(u) from a to t (sampled per frame): drives the mocap walk phase"""
    if t <= a: return 0.0
    d = 0.0; u = a; p = fn(a)
    while u < t:
        u2 = min(t, u + step); q = fn(u2); d += (Vector((q.x, q.y, 0)) - Vector((p.x, p.y, 0))).length; p, u = q, u2
    return d

FJ = {}     # finger jump check: per figure, the largest change of any finger bone's direction between checked frames
def fingerjump(nm, P, sid, t):
    """record each finger joint's direction; a change of more than 12 deg between two checked frames (2 frames
    apart) in the same shot is a jump (living drift moves a few degrees a second). Printed at exit as FINGERJUMP."""
    pb = P['arm'].pose.bones          # each finger joint's own turn (bone in its parent's frame): a moving hand or arm is not a jump
    cur = {b.name: (b.parent.matrix.to_3x3().inverted() @ b.matrix.to_3x3()).col[1].normalized() for b in pb
           if b.parent and b.name[:-2].endswith(('_01', '_02', '_03')) and b.name.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')}
    prev = FJ.get(nm + ':prev')
    if prev and prev[0] == sid and 0 < t - prev[1] < 0.08:
        for k, v in cur.items():
            if k in prev[2]:
                a = math.degrees(v.angle(prev[2][k], 0.0))
                r = FJ.setdefault(nm, [0.0, None, None, 0])
                if a > r[0]: r[0], r[1], r[2] = round(a, 1), round(t, 2), k
                if a > 12.0:
                    r[3] += 1
                    if os.environ.get('FJDBG'): print('FJDBG', sid, '%.2f' % t, nm, k, round(a, 1))
    FJ[nm + ':prev'] = (sid, t, cur)

def fig_pose(P, loc, face, t, bob=0.0, sq=0.0, walk_k=0.0, dist=0.0, arms='still', ground=None, idle=None):
    """one call for both kinds of figure: a real person (mocap walk by distance, feet on ground(x, y) when given:
    loc.z is then the pavement base) or a pawn (bob + squash)"""
    if P.get('human'):
        human.ALIVE = 0.0 if STEADY else ALIVE_BASE     # standing figures hold the scanner / the bag: steady fingers
        if ground is not None: loc = Vector((loc.x, loc.y, 0.0))
        human.pose(P, loc, face, t, walk_k=walk_k, dist=dist, arms=arms, ground=ground, idle=idle)
        if ground is not None: ankle_in_range(P)
    else: pose_pawn(P, loc, face, bob, 0.0, 1.0, sq)

CHECKWIN = tuple(float(x) for x in os.environ['CHECKWIN'].split(',')) if os.environ.get('CHECKWIN') else None

def ankle_in_range(P, lim=48.0):
    """feet on ground steps copy the walk's foot turn onto IK legs; stepping over the kerb gap that bent the ankle past
    its range (limits.CONE foot 50: 61 at board 5.50). Fade that foot's copied turn just far enough to stay inside"""
    pb = P['arm'].pose.bones
    def swing(n):
        sw, tw = limits.swing_twist(limits.deviation(P['arm'], n))
        a = math.degrees(sw.angle); a = 360 - a if a > 180 else a
        return max(a - lim, abs(math.degrees(tw)) - 28.0)
    for s in ('l', 'r'):
        n = 'foot_' + s; c = pb[n].constraints.get('Copy Rotation')
        if c is None or c.influence <= 0: continue
        bpy.context.view_layer.update()
        if swing(n) <= 0: continue
        lo, hi = 0.0, c.influence
        for _ in range(7):
            c.influence = mid = 0.5 * (lo + hi); bpy.context.view_layer.update()
            if swing(n) <= 0: lo = mid
            else: hi = mid
        c.influence = lo; bpy.context.view_layer.update()
        kit.LOG.setdefault('ankle_fade', []).append(round(lo, 2))

def seated_you(name, m, parent):
    """a vinyl figure that sits: a short pawn, a lap (thighs) along the seat and shins to the floor, all one figure
    (the clip check owns them through the root), so the bag and the dog can rest ON the lap instead of floating"""
    P = build_pawn(name, m, scarf=True, h=0.45)
    slim(P, 0.6)
    for o in P['mesh']:
        if o.name.startswith('Torus'): o.scale = (0.62, 0.62, 0.8); o.location.z = 0.47   # the scarf hugs the slim neck
    b = P['body']
    for sy in (-0.085, 0.085):          # two thighs along the seat, knees, shins down to the floor (toy legs)
        P['mesh'].append(cyl(name + '_thigh', 0.072, 0.50, (0.25, sy, 0.072), m, b, rot=(0, math.radians(90), 0), verts=20))
        P['mesh'].append(sph(name + '_knee', 0.074, (0.50, sy, 0.072), m, b))
        P['mesh'].append(cyl(name + '_shin', 0.062, 0.42, (0.52, sy, -0.20), m, b, verts=20, r2=0.058))
        P['mesh'].append(sph(name + '_foot', 0.07, (0.56, sy, -0.42), m, b, scale=(1.4, 0.9, 0.6)))
    P['root'].parent = parent
    return P

# ---------- build ----------
def _fill(P):
    """28 Dec: skin inside the cuffs and the collar (fill.py = main's human.fill_openings + fill_neck; kit 84ec324 has neither).
    Reel 26's PC stills on the same kit showed black holes in the sleeve of a hand holding paper and dark necklines; here the
    inspector's hand with the slip comes to 0.32 m from the lens (slip, 21.3 s) and the man's wrists to 0.7 m. R24_FILL=0 = off"""
    import fill; n = fill.fill(P); print('FILL %s: cuff skin %d, neck skin %d' % (P['arm'].name, n[0], n[1]))
def build(ids, mblur):
    base16(mblur)
    M['you'] = mat('you24', srgb('#ef6a4e'), 0.4, emit=srgb('#ef6a4e'), es=0.15)     # cut 1's coral (the photo drawing too)
    S['props'] = []
    # the bus (GLB, real cabin), its line sign 400S on the panels
    B = S['bus'] = build_bus('Bus'); body = B['body']
    for n, o in B.get('parts', {}).items():
        if n.startswith('sign_'):
            import look; o.data.materials.clear(); o.data.materials.append(look.display('bus400_' + n, o, os.path.join(HERE, 'tex', 'sign400s'), 6.0))
    # you, seated, with the bag and the dog (all parented to the bus body, GLB coordinates + OFF)
    if REAL:
        # you: the same man as on the street, seated (human.sit), hands on the bag, then on the dog
        Y = S['you'] = human.build('you', 'pax_m', 'real', parent=body); human.tune_poles(Y); tint_shirt(Y, '#ef6a4e'); _fill(Y)
    else:
        S['you'] = seated_you('you', M['you'], body)
    S['bag'], S['bagp'] = dogkit('dogbag', 1.0, body)
    S['dog'], S['dogp'] = dogkit('dog', 1.0, body)
    # the inspector (standing; slim enough for the aisle) with the handheld scanner and its flash
    if REAL:
        P = S['insp'] = human.build('insp', 'insp_b', 'real', parent=body); human.tune_poles(P); human.dress_inspector(P, 'bus'); _fill(P)
    else:
        P = S['insp'] = build_pawn('insp', M['uni']); dress_inspector(P); slim(P, 0.8); P['root'].parent = body
    if REAL:
        # the scanner in his right hand (human.add_scanner: long axis along the hand, screen up, scan window at +y)
        scr = img_plane('scan_scr', 0.11, 0.17, 'scanner', None, (0, 0, -100))
        human.add_scanner(P, 'r', size=(0.08, 0.18, 0.03), screen_mat=scr.material_slots[0].material)
        scr.hide_render = True
        sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'props')); import props
        props.upgrade_scanner(P)                       # the rugged handheld (Mads approved the props 10 Dec), same grip
        if os.path.exists(os.path.join(HERE, 'tex', 'scanner.png')): props.screen(P['props_scanner'], os.path.join(HERE, 'tex', 'scanner.png'))
        sc_ = S['scan'] = P['scanner']
        S['lens'] = cyl('scan_lens', 0.016, 0.006, (0.0, 0.092, 0.0), mat('lens', (0.9, 0.95, 1.0), 0.2, emit=(1, 1, 1), es=0.0), sc_, rot=(math.radians(90), 0, 0))
        S['lens'].hide_render = True                   # (the props scanner has its own red scan window; the flash light does the rest)
        S['lens'].parent = None; S['lens'].location = (0, 0, -100)    # not in the hand either: the grip fit and hand_check see every mesh under the scanner
        S['flash'] = light('scan_flash', 'POINT', (0.0, 0.14, 0.0), 0, (1.0, 0.98, 0.95), sc_, shadow=False, shadow_soft_size=0.03)
        S['flash']['loc0'] = (0.0, 0.14, 0.0)
    else:
        sc_ = empty('insp_scan', (0.30, -0.08, 0.95), P['body']); S['scan'] = sc_
        box('scan_b', (0.06, 0.16, 0.24), (0, 0, 0), M['dark'], sc_, bevel=0.015)
        img_plane('scan_scr', 0.11, 0.17, 'scanner', sc_, (-0.031, 0, 0.0), (math.radians(90), 0, math.radians(-90)), strength=0.6)
        S['lens'] = cyl('scan_lens', 0.016, 0.01, (0.031, 0.0, 0.08), mat('lens', (0.9, 0.95, 1.0), 0.2, emit=(1, 1, 1), es=0.0), sc_, rot=(0, math.radians(90), 0))
        S['flash'] = light('scan_flash', 'POINT', (0.12, 0, 0.08), 0, (1.0, 0.98, 0.95), sc_, shadow=False, shadow_soft_size=0.03)
        S['flash']['loc0'] = (0.12, 0, 0.08)
    # the slip the scanner prints (small, real size)
    S['fslip'] = slip('f_slip', 'slip', w=0.6, h=0.84); S['fslip'].location = (0, 0, -100); S['props'].append(S['fslip'])
    # a soft key over your seat (the cabin light is broad; this models the figure and the bag)
    kl = light('you_key', 'AREA', (YOU_AT[0] + OFF + 0.9, 0.35, 2.55), 70, (1.0, 0.9, 0.78), body, size=0.8, shadow=True)
    kit.aim(kl, (0, 0, -100)); kl.rotation_euler = (math.radians(35), math.radians(-30), math.radians(-60))
    # you on the street (boarding and stepping off): a standing figure with the bag at its side
    if REAL:
        # you: the man from the cast, the story's coral on the shirt (the same colour as you have in every Reel)
        Q = S['walker'] = human.build('walker', 'pax_m', 'real'); human.tune_poles(Q); tint_shirt(Q, '#ef6a4e'); _fill(Q)
    else:
        Q = S['walker'] = build_pawn('walker', M['you'], scarf=True); slim(Q, 0.75)
    S['wbag'], S['wbagp'] = dogkit('dogbag', 1.0, human.grip_point(Q, 'l') if REAL else Q['body'], carried=REAL)
    S['wdog'], S['wdogp'] = dogkit('dog', 0.9, S['wbag'], fur_body=False)
    S['wdog'].location = (0, DOG_IN_Y, 0.03 if REALDOG else 0.06)
    if REALDOG: _hide_tree(S['wdogp']['tail'])
    for o in S['wdogp'].values():
        if not isinstance(o, list) and o.name.startswith('tail'): o.hide_render = True
    # the dark desk
    S['dk'] = set_desk(); lift_desk()
    S['dslip'] = slip('d_slip', 'slip', w=0.6, h=0.84)
    S['letter'] = slip('d_letter', 'letter', w=0.62, h=0.86)
    S['photo'] = img_plane('d_photo', 0.56, 0.45, 'photo', None, strength=0.85)
    box('d_photo_card', (0.56, 0.45, 0.003), (0, 0, -0.002), M['paper'], S['photo'])
    S['stamp'] = decal('d_stamp', 0.60, 0.167, 'stamp', None, (0, 0, -100), (0, 0, 0), 1.6)
    S['dbag'], S['dbagp'] = dogkit('dogbag', BAG_S)
    S['bagglow'] = light('d_bagglow', 'POINT', (0, 0, -100), 0, (1.0, 0.82, 0.55), shadow=False, shadow_soft_size=0.15)
    gm = mat('route', (1, 0.8, 0.2), 0.4, emit=srgb('#f6c419'), es=6.0)
    S['route'] = cyl('d_route', 0.012, 1.0, (0, 0, -100), gm, rot=(math.radians(90), 0, 0), verts=16)
    S['rdots'] = [cyl('d_rdot%d' % i, 0.045, 0.012, (0, 0, -100), gm if i != 1 else mat('routek', (1, 0.3, 0.2), 0.4, emit=srgb('#ff5a48'), es=7.0), verts=32) for i in range(3)]
    S['props'] += [S['dslip'], S['letter'], S['photo'], S['stamp']]
    make_cams()
    glass_tint()

GLASS_TINT = (0.55, 0.6, 0.6)
def glass_tint():
    """BRIEF-CHECKLIST 11 Dec (from Reel 22): with look=1 the kit's 'bus_glass' transmits through a near-black base
    colour, so the GLB bus windows read as dark mirrors. Real bus glass is lightly tinted: let ~55-60 % through."""
    m = bpy.data.materials.get('bus_glass')
    if m is None or not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = (*GLASS_TINT, 1)
    kit.LOG['glass_tint'] = GLASS_TINT

def lift_desk():
    """a walnut desk under a warm lamp; soft city lights far behind (as Reel 19)"""
    top = bpy.data.objects.get('dk_top')
    if top: top.data.materials.clear(); top.data.materials.append(_wood('desk_walnut'))
    light('dk_win', 'AREA', (D.x - 3.0, D.y + 3.5, 2.6), 120, (0.62, 0.75, 1.0), size=4, shadow=False)
    kit.aim(bpy.data.objects['dk_win'], D)
    import random; rnd = random.Random(24)
    for i in range(26):
        ang = rnd.uniform(-1.0, 1.0); r = rnd.uniform(5.5, 9.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.07), location=(D.x + r * math.sin(ang), D.y + r * math.cos(ang), rnd.uniform(0.6, 2.4)))
        ob = bpy.context.object; ob.name = 'dk_bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))
def _wood(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 4.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 1.6; wv.wave_profile = 'SAW'
    wv.inputs['Detail'].default_value = 3.0; nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.55
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb('#2a1a10'), 1); cr.color_ramp.elements[1].color = (*srgb('#3e2817'), 1)
    nt.links.new(mx.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.5
    try: b.inputs['Coat Weight'].default_value = 0.2; b.inputs['Coat Roughness'].default_value = 0.25
    except Exception: pass
    m['afk_pro'] = 1; return m

# ---------- the camera timeline (cam.py) ----------
# Bus segments are framed in the GLB model's coordinates (they ride with the bus: pose() adds the bus position);
# the street and desk segments in world coordinates. 7 shots, 6 cuts, each cut a change of place or time.
def G(x, y, z): return (x, y, z)        # GLB-space point (readability)
def W(v): return tuple(D + Vector(v))   # desk point
CAMS = []; BUSSEG = set()
def make_cams():
    global CAMS
    F = cam.F
    you = G(YOU_AT[0], YOU_AT[1], 1.15); lap = G(BAG_LAP[0], BAG_LAP[1], LAP_Z + 0.18)
    # 1 bus (hook, new opening 22 Dec): close from the aisle beside where the inspector stops: the dog's head in the bag
    # on his lap, the dog comes out; a slow push (= this matters). About 1 m from the bag at 35 mm, lower and much closer
    # than '3 bus seat' (2 m away, 1.84 m high, 28 mm), so the story never shows the same shot twice.
    HOOK_A = F(G(-0.60, 0.04, 1.52), G(-1.50, -0.50, 1.20), 35, 2.4, G(-1.50, -0.52, 1.22), 0.10)    # the hook card sits over his
    HOOK_B = F(G(-0.76, -0.04, 1.47), G(-1.50, -0.50, 1.22), 35, 2.4, G(-1.50, -0.52, 1.22), 0.06)    # knees (overlay CAP_TOP), clear of both faces
    # 2 street: the rewind whip lands on the stop; you get on with the dog in the bag (the action moves, the camera holds)
    SKY = F((5.2, -8.4, 1.9), (3.2, -3.8, 7.5), 30, 2.8, (3.0, -4.0, 1.2), 0.0)
    BOARD = F((6.4, -9.2, 1.62), (2.4, -3.1, 1.15), 34, 2.4, (2.85, -3.6, 1.0), 0.2)
    # 3 bus: you on the seat with the bag on your lap (window and street behind); as the dog gets restless the camera
    # hands over to your lap, where the dog comes out and the inspector's scanner comes up; it ends in the flash
    IN_WIDE = F(G(0.15, 0.06, 1.76), G(-1.80, -0.56, 1.12), 24, 2.8, you, 0.12)
    IN_CLOSE = F(G(0.30, -0.12, 1.86), G(-1.55, -0.66, 1.10), 28, 2.4, lap, 0.10)      # past the inspector's shoulder
    if REAL:    # the real inspector is broader and taller than the pawn: from the aisle, his shoulder only at the edge
        IN_CLOSE = F(G(0.12, 0.14, 1.84), G(-1.58, -0.62, 1.10), 28, 2.4, lap, 0.10)
    # 4 photo: the inspector's view, frozen (Remotion turns it into the print with the two rings)
    FREEZE = F(G(-0.42, -0.74, 1.86), G(-1.72, -0.72, 1.05), 20, 4.0, G(-1.55, -0.62, 1.10), 0.0)
    # 5 bus: the slip comes out of the scanner and lands on your lap, the camera eases onto it, then into the paper
    SLIP_A = F(G(-0.50, 0.02, 1.62), G(-1.62, -0.80, 1.10), 28, 2.4, G(-1.85, -0.98, 1.22), 0.10)
    SLIP_B = F(G(-1.40, -0.62, 1.86), G(-1.90, -0.98, 1.25), 34, 2.4, G(-1.90, -0.98, 1.25), 0.06)
    # 6 desk: out of the letter paper; the letter + the photo, then one hand-over to the bag with the route through it
    # and the slip that gets the TABT stamp
    LETTER = F(W((-0.79, -1.30, 1.70)), W((-0.79, -0.10, 0.0)), 40, 4.0, W((-0.79, -0.10, 0.0)), 0.10)
    VERDICT = F(W((0.45, -0.95, 2.45)), W((0.45, 0.38, 0.0)), 34, 4.0, W((0.45, 0.30, 0.05)), 0.10)
    # 7 street (another stop, later): racked in; the doors open, you step off with the dog in the bag, the bus leaves
    TIP_A = F((1.6, -9.6, 1.55), (-1.1, -3.4, 1.15), 30, 2.4, (-1.2, -3.6, 1.0), 0.2)
    TIP_B = F((2.6, -9.6, 1.55), (1.9, -4.4, 1.05), 30, 2.4, (1.8, -4.7, 1.0), 0.2)
    a1, a2, a3, a4, a5, a6, a7 = 0.0, SNAP(C['rewind']), SH['free'][0], FLASH, SH['slip'][0], SH['complain'][0], SH['tip'][0]
    CAMS = [
        cam.seg('bus', a1, a2, cam.push(HOOK_A, HOOK_B, t0=0.0, t1=a2 - a1),
                subject=lap, name='1 bus hook'),
        cam.seg('stop', a2, a3, cam.whip(SKY, BOARD, at=0.17, dur=0.3), name='2 stop board'),
        cam.seg('bus', a3, a4, cam.handover(IN_WIDE, IN_CLOSE, t0=C['wriggle'] - 0.55 - a3, t1=C['lift'] + 0.2 - a3),
                exit=cam.into_light(G(-1.46, -0.52, 1.25), dur=0.4, end_dist=0.55), subject=lap, name='3 bus seat'),
        cam.seg('photo', a4, a5, cam.hold(FREEZE, amp=0.0015), enter=cam.light_out(G(-1.46, -0.52, LAP_Z + 0.25), dur=0.45, start_dist=0.45),
                name='4 the photo'),
        cam.seg('bus', a5, a6, cam.push(SLIP_A, SLIP_B, t0=C['slipLand'] - a5, t1=C['amount'] + 0.6 - a5),
                exit=cam.through_in(G(-1.90, -0.98, 1.25), (0, 0, 1), dur=0.5), name='5 bus slip'),
        cam.seg('desk', a6, a7, cam.handover(LETTER, VERDICT, t0=SH['rule'][0] + 1.9 - a6, t1=C['route'] - 0.05 - a6),
                enter=cam.through_out(W(tuple(DK_LETTER + Vector((0, 0, 0.004)))), (0, 0, 1), dur=0.6), exit=cam.blur_in(dur=0.45),
                subject=W(tuple(DK_SLIP)), name='6 desk verdict'),
        cam.seg('stop2', a7, DUR, cam.pan(TIP_A, TIP_B, t0=C['go3'] - a7, t1=C['go3'] + 1.8 - a7),
                enter=cam.blur_out(dur=0.5), subject=(-1.2, -3.6, 1.0), name='7 stop step off'),
    ]
    BUSSEG.clear(); BUSSEG.update(i for i, s in enumerate(CAMS) if s.place in ('bus', 'photo'))

# ---------- posing ----------
def park():
    for o in S['props']: o.location = (0, 0, -100)
    S['stamp'].location = (0, 0, -100); S['route'].location = (0, 0, -100)
    for o in S['rdots']: o.location = (0, 0, -100)
    S['bagglow'].location = (0, 0, -100); S['bagglow'].data.energy = 0
    S['dbag'].location = (0, 0, -100); S['walker']['root'].location = (0, 0, -100)
    S['flash'].data.energy = 0

def dog_head(parts, t, alert=0.0, still=None):
    """the dog looks around in small turns, pricks up when something happens"""
    h = parts.get('head')
    if h is None: return
    e0 = h['e0']
    if still is not None: yaw, tilt = still
    else:
        yaw = math.sin(t * 0.9 + 1) * 0.45 + math.sin(t * 2.3) * 0.12
        tilt = -0.08 + math.sin(t * 1.7) * 0.06 - alert * 0.12
    h.rotation_euler = (e0[0] + tilt, e0[1], e0[2] + yaw)
def dog_tail(parts, t, wag):
    """a slow, easy wag (Mads 10 Dec: "a tail that wiggles slowly"): ~0.65 Hz, wag 1 = about 30 degrees each way"""
    tl = parts.get('tail')
    if tl is None: return
    e0 = tl['e0']; w = math.sin(t * 4.1) + 0.15 * math.sin(t * 9.3 + 1.0)
    tl.rotation_euler = (e0[0] + 0.06 * wag * math.sin(t * 8.2), e0[1], e0[2] + wag * 0.52 * w)

def dog_life(parts, t, blink=True):
    """the small things that keep a real dog alive on screen: breathing, a blink now and then, an ear that flicks"""
    b = parts.get('body')
    if b is not None and REALDOG:
        br = math.sin(2 * math.pi * 0.42 * t)
        b.scale = (1.0 + 0.01 * br, 1.0, 1.0 + 0.016 * br)          # the chest rises and falls
    for e in parts.get('eyes', []):
        ph = (t + 0.7) % 3.3 if blink else 1.0                                         # a blink every 3.3 s, 0.14 s long
        e.scale = (1, 1, 0.12 if ph < 0.07 else (0.12 + 0.88 * (ph - 0.07) / 0.07 if ph < 0.14 else 1.0))
    for k, off, per in (('earL', 0.4, 4.7), ('earR', 2.9, 6.1)):
        ear = parts.get(k)
        if ear is None or 'e0' not in ear: continue
        ph = (t + off) % per
        fl = math.sin(math.pi * ph / 0.25) if ph < 0.25 else 0.0     # a quick flick, then still
        e0 = ear['e0']; ear.rotation_euler = (e0[0] - 0.35 * fl, e0[1], e0[2])
def flap(parts, k):
    f = parts.get('flap')
    if f is None: return
    e0 = f['e0']; f.rotation_euler = (e0[0] - math.radians(70) * k, e0[1], e0[2])

THUMB_MOVE = {}
def thumb_open(P, sd, deg, axis=(1, 0, 0)):
    """turn thumb_01 about one of the hand's axes by deg (the swings thumb_free found: left on the bag (1, 0, 0) -25,
    right on the dog's coat while stroking (0, 1, 0) +40)"""
    if abs(deg) < 0.05: return
    from mathutils import Quaternion
    pb = P['arm'].pose.bones; B_ = P['arm'].data.bones; n1 = 'thumb_01_' + sd
    Mh = B_['hand_' + sd].matrix_local.to_3x3(); q0 = grasp._q(pb[n1]); pb[n1].rotation_mode = 'QUATERNION'
    ax = (B_[n1].matrix_local.to_3x3().inverted() @ (Mh @ Vector(axis))).normalized()
    pb[n1].rotation_quaternion = q0 @ Quaternion(ax, math.radians(deg))

def thumb_free(P, sd, objs):
    """the grip fit's settle turns the thumb at most 10 degrees; where the hand rests on the bag's rounded side the
    thumb can still sit up to 2 cm in the fabric. Swing it out of the palm (bigger turns of thumb_01 about the hand's
    axes) until no skin triangle crosses; the move that worked is tried first on the next frame."""
    r = grasp.check(P, objs, sd)
    if not r['hits']: return 0
    from mathutils import Quaternion
    pb = P['arm'].pose.bones; B_ = P['arm'].data.bones; n1 = 'thumb_01_' + sd
    Mh = B_['hand_' + sd].matrix_local.to_3x3(); q0 = grasp._q(pb[n1]); pb[n1].rotation_mode = 'QUATERNION'
    moves = [(v, d) for d in (12, -12, 25, -25, 40, -40, 55, -55) for v in ((1, 0, 0), (0, 0, 1), (0, 1, 0))]
    if sd in THUMB_MOVE: moves.insert(0, THUMB_MOVE[sd])
    best = (r['hits'], None)
    for v, d in moves:
        ax = (B_[n1].matrix_local.to_3x3().inverted() @ (Mh @ Vector(v))).normalized()
        pb[n1].rotation_quaternion = q0 @ Quaternion(ax, math.radians(d)); bpy.context.view_layer.update()
        h = grasp.check(P, objs, sd)['hits']
        if h < best[0]: best = (h, (v, d))
        if h == 0: break
    if best[0] and best[1] is not None:       # still touching: open the thumb's two outer joints a little (straighter)
        v, d = best[1]; ax = (B_[n1].matrix_local.to_3x3().inverted() @ (Mh @ Vector(v))).normalized()
        pb[n1].rotation_quaternion = q0 @ Quaternion(ax, math.radians(d)); bpy.context.view_layer.update()
    if best[0]:
        qs = {n: grasp._q(pb[n]) for n in ('thumb_02_' + sd, 'thumb_03_' + sd)}
        for k_ in (0.5, 0.0):
            for n, q in qs.items(): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = Quaternion().slerp(q, k_)
            bpy.context.view_layer.update(); h = grasp.check(P, objs, sd)['hits']
            if h < best[0]: best = (h, best[1]); 
            if h == 0: return 0
        for n, q in qs.items(): pb[n].rotation_quaternion = q
        bpy.context.view_layer.update()
    if best[1] is None: pb[n1].rotation_quaternion = q0; return r['hits']
    v, d = best[1]; THUMB_MOVE[sd] = best[1]
    if os.environ.get('FJDBG'): print('TFDBG', sd, v, d, 'hits', r['hits'], '->', best[0])
    ax = (B_[n1].matrix_local.to_3x3().inverted() @ (Mh @ Vector(v))).normalized()
    pb[n1].rotation_quaternion = q0 @ Quaternion(ax, math.radians(d)); bpy.context.view_layer.update()
    return best[0]

def B(v):   # GLB point -> bus-body local
    return Vector((v[0] + OFF, v[1], v[2]))

GAZE_AFTER = os.environ.get('GAZE_AFTER') == '1'   # debugging: set the eyes after the scanner's grip fit (the kit's suggested order)
GAZE = os.environ.get('GAZE', '1') != '0'   # living eyes aimed at real points (kit PR 42); 0 = the kit's own blinks + darts only
STROKE_DZ = (0.03, -0.045)   # the stroke: his right hand slides down the dog's side from where hands_on rests it (m)
grasp.GRIPS['flat_settle'] = dict(grasp.GRIPS['flat'], tight=False)   # a flat palm, no snug step: only fingers that would go in move
R_CURL = float(os.environ.get('R_CURL', 1.4))     # the stroking hand's curl (human.relax k) once the fit is off

def stroke_r(P, t, dp, dogc):
    """Mads 11 Dec ("animate the fingers ... when actually making the video"): once the dog is on his lap his right
    hand strokes it slowly down its side, from just above where it rests to its haunch: one pass while the inspector
    raises the scanner, one more while the slip prints. Same palm-on-its-side hold as hands_on (bigger strokes over its
    back or chest pushed fingers into it); the flat grip fit lays the living fingers on the coat."""
    land = C['land']; s0 = SH['slip'][0]
    b = eio(rm(t, land + 0.15, land + 0.45))
    if b <= 0: return 0.0
    p1 = eio(rm(t, land + 0.45, FLASH - 0.04))                   # down, before the flash
    ret = rm(t, s0 + 0.35, s0 + 0.95)                           # back up, just off the coat
    p2 = eio(rm(t, s0 + 0.95, s0 + 2.6))                         # and one more slow pass
    k = p1 - eio(ret) + p2
    lift = 0.02 * math.sin(math.pi * ret) if 0 < ret < 1 else 0.0
    Bi = human._body_mw(P).inverted(); cb = Bi @ Vector(dogc)
    hl = human._hand_len(P, 'r')
    r_side = human._frame(Vector((0.6, 0, -0.8)), Vector((0.0, 1.0, 0.0)))     # hands_on's right hand: palm on its side
    w_side = cb + Vector((0, -0.135, 0)) - r_side.col[1] * (hl * 0.9) - r_side.col[2] * 0.02
    dz = b * lerp(STROKE_DZ[0], STROKE_DZ[1], k)
    wt = w_side + Vector((0, -lift, dz))
    el = Vector((-0.4, -0.6, P['rest']['upperarm_r'].z - 0.45))
    if b < 1:      # ease out of hands_on's hold (its wrist, hand turn and elbow are on the IK targets now): the hand
        T_ = P['T']; w0 = T_['hd_r'].location.copy(); q0 = T_['hd_r'].rotation_euler.to_quaternion(); e0 = T_['el_r'].location.copy()
        wt = w0.lerp(wt, b); el = e0.lerp(el, b)       # turning to the stroke in one frame closed the fingers on the
        r_side = q0.slerp(r_side.to_quaternion(), b).to_matrix()      # coat in one frame (finger-jump check, 15.07 s)
    human._arm_to(P, 'r', wt, r_side, el)
    if CHECKMODE and os.environ.get('HCDBG'): print('STROKEDBG %.2f b %.2f k %.2f dz %.3f' % (t, b, k, dz))
    return 0.0

def inside(t0, sid):
    """you, the bag, the dog and the inspector on the bus (actor time freezes for the photo)"""
    t = actor_time(t0)
    bx, d1, d2, moving, brk = bus_state(t, sid)
    bob = 0.004 * math.sin(t * 9) if moving else 0.0
    pose_bus(S['bus'], bx, bx, pitch=-0.012 * brk, dz=bob, door=d1, door2=d2)
    env('day')
    you, insp = S['you'], S['insp']
    lean = 0.0          # (a lean pushed the head into the bag and the legs into the seat: the clip check caught it)
    if you.get('human'): human.ALIVE = ALIVE_BASE      # the seated man: living fingers
    # hand tension follows the story (HUMANS.md hands rule 9): calm on the way in, a little tense from the moment the
    # inspector steps in, calm again once the dog sits on his lap and his hand strokes it
    you['tense'] = 0.35 * eio(rm(t, C['inspIn'], C['inspIn'] + 0.6)) * (1 - eio(rm(t, C['land'] + 0.6, C['land'] + 1.4)))
    if you.get('human'): human.sit(you, Vector((B(YOU_AT).x, B(YOU_AT).y, SEAT_TOP)), 0.0, t, floor_z=0.404, hands='keep')
    else: pose_pawn(you, B(YOU_AT), 0.0, 0.004 * math.sin(t * 2.0), lean)
    # the dog: in the bag on your lap; restless; on "op" the flap opens, it comes up and sits on your lap
    bag, dog, bp, dp = S['bag'], S['dog'], S['bagp'], S['dogp']
    wrig = math.sin((t - C['wriggle']) * 38) * 0.035 * math.exp(-(t - C['wriggle']) * 1.2) if C['wriggle'] <= t < C['flap'] else 0.0
    flap(bp, eo(rm(t, C['flap'], C['flap'] + 0.3)) * (1 - eio(rm(t, SH['slip'][0] + 0.08, SH['slip'][0] + 0.45))))
    out = t >= C['lift']
    alert = rm(t, C['inspIn'], C['inspIn'] + 0.3) - 0.5 * rm(t, C['land'] + 0.5, C['land'] + 1.2)
    still = (0.55, 0.05) if FLASH <= t0 < SH['slip'][0] else None      # in the photo it looks at the inspector
    if not out:
        bag.location = B(BAG_LAP) + Vector((0, 0, abs(wrig) * 0.3)); bag.rotation_euler = (0, 0, math.radians(90) + wrig)
        dog.parent = bag; dog.location = (0, DOG_IN_Y, 0.06); dog.rotation_euler = (0, 0, 0); dog.scale = (0.9, 0.9, 0.9)
        if REALDOG: dp['tail'].scale = TINY          # in the bag: the tail stays inside (it poked out of the back)
        dog_head(dp, t, alert); dog_tail(dp, t, 0.0); dog_life(dp, t)
    else:
        # the bag lifts off your lap, round your side and down onto the window seat, open
        if REAL:    # starts once his hands have the dog up; slides off his lap towards the window, low (his hands are above it), then onto the seat
            k = 1 - (1 - rm(t, C['lift'] + BAG_T0, C['lift'] + BAG_T0 + 0.6)) ** 2     # 0.6 s push that eases out: it clears his right hand before the hand comes down with the dog (0.17 s popped; an eased-in start left it under the hand)
            p0, p1, p2 = Vector(BAG_LAP), Vector((BAG_LAP[0], -0.92, LAP_Z + 0.05)), Vector(WIN_SEAT)
        else:
            k = eio(rm(t, C['lift'] + 0.05, C['land'] - 0.02))
            p0, p1, p2 = Vector(BAG_LAP), Vector((-1.36, -0.92, LAP_Z + 0.34)), Vector(WIN_SEAT)
        sp_ = 0.45 if REAL else 0.5
        p = (p0.lerp(p1, k / sp_) if k < sp_ else p1.lerp(p2, (k - sp_) / (1 - sp_)))
        bag.location = B(p); bag.rotation_euler = (0, 0, lerp(math.radians(90), math.radians(180), eio(rm(k, 0.4, 1.0))))
        # the dog: up out of the bag, an arc, down onto your lap, a little squash as it lands
        lk = rm(t, C['lift'], C['land']); le = eio(lk)
        a = B(BAG_LAP) + Vector((0, 0, 0.06)); bpos = B(DOG_LAP)
        dog.parent = S['bus']['body']; dog.scale = (1, 1, 1)
        if REALDOG: dp['tail'].scale = (1, 1, 1)
        ax_, az_ = (0.0, LIFT_Z) if REAL else (0.12, 0.28)     # real people: straight up between his hands (a sideways swing left his hands behind it)
        dog.location = a.lerp(bpos, le) + Vector((ax_ * math.sin(lk * math.pi), 0, math.sin(lk * math.pi) * az_))   # the arc swings out, away from your face
        sq = ring_(t, C['land'], 0.10, 5, 9)
        dog.scale = (1 + sq * 0.5, 1 + sq * 0.5, 1 - sq)
        # out of the bag without a jump (26 Dec, jitter.py: the dog and its tag popped 12 px on the first frame out): in the
        # bag it sat 3.5 cm further back at 0.9 size; ease from there over 0.15 s (the bag only starts to move after BAG_T0)
        h = 1.0 - eio(rm(t, C['lift'], C['lift'] + 0.15))
        if h > 0:
            bpy.context.view_layer.update()
            inbag = dog.parent.matrix_world.inverted() @ (bag.matrix_world @ Vector((0, DOG_IN_Y, 0.06)))
            dog.location = dog.location.lerp(inbag, h); dog.scale = tuple(v * lerp(1.0, 0.9, h) for v in dog.scale)
        dog.rotation_euler = (0, 0, math.radians(90) + math.sin(lk * math.pi) * 0.3 + (0.35 if still else 0.0))
        dog_head(dp, t, alert, still); dog_tail(dp, t, eio(rm(t, C['land'], C['land'] + 0.6))); dog_life(dp, t, blink=still is None)
    if you.get('human'):
        # your hands: on the bag (steadying it, then lifting it onto the window seat), then round the dog on your lap
        bpy.context.view_layer.update()
        bagc = bag.matrix_world @ Vector((0, 0, 0.15))
        stroking = 0.0
        if not out: human.hands_on(you, bagc, width=0.60)
        else:
            dogc = dog.matrix_world @ Vector((0, 0.02, 0.12))
            u = eio(rm(t, C['lift'] - 0.02, C['lift'] + 0.2))     # the hands take the dog as it comes out and carry it up and over (it no longer flies through a hand)
            hc = bagc.lerp(dogc, u)
            if REAL:    # over the bag's rim, not through its walls: just high enough for the fingertips to clear it (a fixed
                        # 26 cm hump put his hands up beside the dog's head, the "crazy wrists" Mads saw on 11 Dec)
                rim = (bag.matrix_world @ Vector((0, 0, 0.29))).z
                # (22 Dec: the clearance used to end the moment the hands had the dog, u = 1; with the lower lift his right
                # hand then dipped into the bag's rim at 14.7 s. It now holds until just before the dog lands)
                clr = eio(rm(u, 0.0, 0.35)) * (1.0 - eio(rm(t, C['land'] - 0.2, C['land'] + 0.05)))
                hc = hc + Vector((0, 0, max(0.0, rim + LIFT_CLEAR - hc.z) * clr))
            human.hands_on(you, hc, width=lerp(0.60, 0.27, u))
            if REAL and REALDOG: stroking = stroke_r(you, t, dp, dogc)
        human.relax(you, 'l', 0.25)     # flat palms on the fabric / the coat (a 0.9 curl dug the fingers in)
        # the stroking hand curls softly round the dog's side (fingers a little bent, never flat on the coat)
        human.relax(you, 'r', lerp(0.25, R_CURL, eio(rm(t, C['land'] + 0.1, C['land'] + 0.5))))
        # the wriggling bag pushed his left thumb into the fabric on some frames, and thumb_free then swung it out 25 deg
        # for one frame only (a flick the finger-jump check counted, 13.5-14.2 s). Open it out the same way, smoothly,
        # for the whole wriggle and lift, so the swing is rarely needed and never a flick
        thumb_open(you, 'l', -25.0 * eio(rm(t, C['wriggle'] - 0.4, C['wriggle'])) * (1 - eio(rm(t, C['land'], C['land'] + 0.5))))
        # the same on the coat: once the dog lands his right thumb opens along the coat as the stroke starts (thumb_free
        # had swung it out 40 deg for one frame at 15.27 s)
        thumb_open(you, 'r', 40.0 * eio(rm(t, C['lift'] - 0.35, C['lift'] + 0.1)), (0, 1, 0))     # (from the lift: the settle flicked it 33 deg at 14.5 s)
        # fit both hands to what they rest on (fingers stop at the fabric instead of sinking in). On the bag: the kit's
        # flat fit (it also snugs the fingers onto the fabric). From the lift on, on the moving, furry dog, that snug
        # step closed and opened his fingers 30-80 deg from one frame to the next (finger-jump check, 22 Dec: 14.5-22 s
        # and the hook's replay), so there only the settle runs (fingers that would go in open a few degrees) on top of
        # the hand-set curl; the two fits are blended over 0.3 s at the lift
        bpy.context.view_layer.update()
        rest = [bp['shell'], dp['body'], dp['head']]
        fitw = 1.0 - eio(rm(t, C['lift'] - 0.25, C['lift'] + 0.05))
        for sd in ('l', 'r'):
            you.setdefault('held', {})[sd] = (rest, 'flat')
            if not GRIPFIT: continue
            pbs = you['arm'].pose.bones
            names = [n for n in pbs.keys() if n.endswith('_' + sd) and n.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')]
            q_set = {n: grasp._q(pbs[n]) for n in names}
            def fit_(style):
                for n in names: pbs[n].rotation_mode = 'QUATERNION'; pbs[n].rotation_quaternion = q_set[n]
                grasp.grasp(you, sd, rest, style, place_limit=0.0)
                return {n: grasp._q(pbs[n]) for n in names}
            q_flat = fit_('flat') if fitw > 0 else None
            q_soft = fit_('flat_settle') if fitw < 1 else None
            for n in names:
                pbs[n].rotation_quaternion = q_flat[n] if q_soft is None else q_soft[n] if q_flat is None else q_soft[n].slerp(q_flat[n], fitw)
            bpy.context.view_layer.update()
            thumb_free(you, sd, grasp._meshes(rest))
        insp_k = eio(rm(t, C['inspIn'] + 0.6, C['inspIn'] + 1.3))
        human.look(you, lerp(0.45, 0.05, insp_k) if not out else lerp(0.4, 0.1, insp_k), lerp(0.0, 0.25, insp_k))
    # the inspector: waits on the pavement at the middle door, steps in, walks to you, raises the scanner
    ins = C['inspIn']; pave = Vector((MID_DOOR_X, -2.35, 0.15 - 0.0)); door = Vector((MID_DOOR_X, -1.80, 0.15))
    def insp_at(u):
        """where the inspector is at time u (bus-local): (loc, face, bob, squash)"""
        if u < ins:
            wp = Vector((X_STOP + OFF + MID_DOOR_X, LANE_Y - 2.35, 0.15))
            return wp - Vector((bx, LANE_Y, bob)), math.radians(90), 0.0, 0.0
        loc, hb, sq, iu = board(u, ins, B(door), B(Vector((MID_DOOR_X - 0.05, -0.95, 0.404))), step_h=0.12, floor_h=0.254)
        w = eio(rm(u, ins + 0.85, ins + 1.55))
        return loc.lerp(B(INSP_AT), w), lerp(math.radians(90), math.radians(180), eio(rm(u, ins + 0.7, ins + 1.4))), hb, sq
    loc, face, hb, sq = insp_at(t)
    hide = sid in ('photo', 'freeze') and (t0 >= FLASH or REAL)     # the photo is his view: he's not in it (the real man's shoulder filled the frame before the flash)
    if hide: insp['root'].location = (0, 0, -100)
    else:
        # walking only while he moves: from the door to his spot (the board() steps carry the step up)
        wk = (rm(t, ins - 0.1, ins + 0.15) * (1 - rm(t, ins + 1.35, ins + 1.6))) if t >= ins - 0.1 else 0.0
        fig_pose(insp, loc, face, t, hb, sq, walk_k=wk, dist=path_dist(lambda u: insp_at(u)[0], ins, t) if t > ins else 0.0)
    # the scanner: chest height, comes up to the lap at "billede", flash, down again as the slip comes
    up = eo(rm(t, C['raise'], C['raise'] + 0.5)) * (1 - eio(rm(t, C['slipLand'] + 0.2, C['slipLand'] + 0.8)))
    def gaze():
        if not (REAL and you.get('human') and GAZE): return
        # living eyes (figures kit PR 42): each looks at something real. He watches the dog (in its
        # bag, then in his hands, then on his lap) until the inspector comes in; his eyes go to the inspector's face
        # 0.1 s before his head turns (eyes lead the head) and he blinks on that turn. The inspector looks him in the
        # eye, and at the dog while the scanner is up. Set before the scanner's grip fit: eyes set after the fit left
        # the inspector's thumb in the scanner on the first frame a run poses (11 Dec 2026 check)
        bpy.context.view_layer.update()
        dog_eye = dp['head'].matrix_world @ Vector((0, -0.06, 0.03)) if REALDOG else dog.matrix_world @ Vector((0, 0, 0.2))
        ins_on = insp.get('human') and not hide and t >= C['inspIn'] + 0.5
        hface.life(you, t, look_at=human.eye_world(insp) if ins_on else dog_eye, blinks=(C['inspIn'] + 0.5,))
        if insp.get('human') and not hide and t >= ins:
            hface.life(insp, t, look_at=dog_eye if up > 0.3 else human.eye_world(you))
    if not GAZE_AFTER: gaze()
    if insp.get('human'):
        if not hide:
            bpy.context.view_layer.update()
            human.hold_scanner(insp, up, target=dog.matrix_world @ Vector((0, 0, 0.15)))
    else:
        S['scan'].location = (lerp(0.30, 0.46, up), lerp(-0.10, 0.06, up), lerp(0.95, 1.12, up))
        S['scan'].rotation_euler = (0, lerp(0.0, math.radians(38), up), 0)
    if GAZE_AFTER: gaze()
    fl = math.exp(-(t0 - FLASH) * 10) if sid == 'photo' and t0 >= FLASH and t0 < FLASH + 0.6 else 0.0
    fl_ = S['flash']
    if hide:    # his view: the flash goes off just below the camera (where his scanner is), not with his hidden body
        if fl_.parent is not S['bus']['body']: fl_.parent = S['bus']['body']
        fl_.location = B(G(-0.58, -0.70, 1.52))
    else:
        if fl_.parent is not S['scan']: fl_.parent = S['scan']
        fl_.location = tuple(fl_['loc0'])
    fl_.data.energy = 260 * fl
    lm = S['lens'].data.materials[0].node_tree.nodes.get('Principled BSDF')
    lm.inputs['Emission Strength'].default_value = 60 * fl
    # the slip: out of the scanner, flutters down onto the empty bag beside you (lands on "slipLand"); the amount follows
    if sid == 'slip' and t >= C['print']:
        bpy.context.view_layer.update()
        mw = S['scan'].matrix_world; body_inv = S['bus']['body'].matrix_world.inverted()
        start = body_inv @ (insp['scanner_slot'].matrix_world.translation if insp.get('human') else mw @ Vector((0.05, 0.0, -0.27)))
        land = B(Vector((WIN_SEAT[0], WIN_SEAT[1], WIN_SEAT[2] + 0.378)))     # onto the empty bag, its flap shut again
        pk = rm(t, C['print'], C['slipLand'])
        sl = S['fslip']; sl.parent = S['bus']['body']
        if pk < 0.4: p = start + Vector((0, 0, -0.06 * pk / 0.4)); r = (math.radians(80), 0, math.radians(90))
        else:
            u = (pk - 0.4) / 0.6; p = (start + Vector((0, 0, -0.06))).lerp(land, u * u) + Vector((0.03 * math.sin(u * 7), 0, 0))
            r = (lerp(math.radians(80), 0, eo(u)), 0, lerp(math.radians(90), math.radians(100), u))
        sl.location = p + Vector((0, 0, ring_(t, C['slipLand'], 0.006, 14, 10))); sl.rotation_euler = r
        sl.scale = (0.3, 0.3, 0.3)

def door_ground(x, y):
    """world floor height at the bus's door side when it stands at the stop (measured by raycast): the kerb
    (0.16 to y -3.47), the road gap, then the bus floor (0.40 from y -2.77)"""
    if y < -3.47: return 0.16
    if y > -2.77: return 0.42
    # the road gap between the kerb and the floor: a foot that lands in it lands on the road; but a one-frame climb
    # of 40 cm popped the head (motion check), so the step up is spread over the last 25 cm before the floor edge
    u = (y + 3.02) / 0.25
    return 0.025 if u <= 0 else 0.025 + (0.42 - 0.025) * (u * u * (3 - 2 * u))

def street(t, sid):
    env('day')
    W_ = S['walker']; bagp, dogp = S['wbagp'], S['wdogp']
    bx, d1, d2, moving, _ = bus_state(t, sid)
    pose_bus(S['bus'], bx, bx, door=d1, door2=d2)
    for P in (S['you'], S['insp']): P['root'].location = (0, 0, -100)
    S['bag'].location = (0, 0, -100); S['dog'].parent = S['bag']
    flap(bagp, 0.0); dog_head(dogp, t); dog_life(dogp, t)
    swing = 0.0
    if sid == 'board':
        # waiting at the stop, the bag at your side (the dog's head out of the hole); two steps up into the front door
        stand = Vector((3.0, -4.25, 0.15)); go = C['hopOn'] - 0.3
        def at(u):
            loc, hb, sq, iu = board(u, go, stand, Vector((3.0, -2.55, 0.40)), step_h=0.12, floor_h=0.25)
            w = eio(rm(u, go + 1.0, go + 1.75)); return loc.lerp(Vector((2.85, -2.0, 0.40)), w), w, hb, sq   # stops in the front vestibule
        loc, w, hb, sq = at(t)
        face = lerp(math.radians(90), math.radians(10), eio(rm(w, 0.45, 1.0))); side = 0.36
        wk = rm(t, go - 0.15, go + 0.1) * (1 - rm(t, go + 1.6, go + 1.85))
        fig_pose(W_, loc, face, t, hb + 0.006 * math.sin(t * 2.2), sq, walk_k=wk, dist=path_dist(lambda u: at(u)[0], go, t), arms=WARMS, ground=door_ground if REAL else None)
        swing = math.sin(t * 9) * (hb * 4)
    else:
        # out of the middle door, down onto the pavement, then off along it; one look back as the bus leaves
        go = C['hopOff'] - 0.35; x0 = X_STOP + OFF + MID_DOOR_X - 0.10; side = 0.36
        def at(u):
            # to the door sill, then one step out over the gap (clear of the bus side) and down onto the pavement
            u1 = rm(u, go, go + 0.42); u2 = rm(u, go + 0.46, go + 0.92)
            y = lerp(LANE_Y - 0.15, LANE_Y - 1.20, eio(u1)) if u2 <= 0 else lerp(LANE_Y - 1.20, -4.15, eio(u2))
            z = 0.404 - 0.25 * eio(rm(u2, 0.55, 1.0))
            loc = Vector((x0, y, z)); hb = hop(u1, 0.04) + hop(u2, 0.10); sq = 0.035 * math.sin(rm(u, go + 0.86, go + 1.08) * math.pi) ** 2
            wk = rm(u, C['go3'] + 0.2, DUR - 0.2); e = eio(wk)
            loc = loc.lerp(Vector((x0 + 3.0, -4.7, 0.15)), e)
            bobw = hop((wk * 6) % 1.0, 0.04) if 0 < wk < 1 else 0.0
            return loc, hb, sq, bobw
        loc, hb, sq, bobw = at(t)
        face = math.radians(-90) if t < C['go3'] + 0.2 else lerp(math.radians(-90), math.radians(-10), eio(rm(t, C['go3'] + 0.1, C['go3'] + 0.8)))   # eased in too: the bag swung round on an ease-out start
        if t > DUR - 1.3: face = lerp(math.radians(-10), math.radians(-80), eio(rm(t, DUR - 1.3, DUR - 0.6)))   # turns to us once
        wk = max(rm(t, go - 0.1, go + 0.1) * (1 - rm(t, go + 0.95, go + 1.15)), rm(t, C['go3'] + 0.1, C['go3'] + 0.4) * (1 - rm(t, DUR - 0.5, DUR - 0.2)))
        fig_pose(W_, loc, face, t, hb + bobw, sq, walk_k=wk, dist=path_dist(lambda u: at(u)[0], go, t), arms=WARMS, ground=door_ground if REAL else None)
        swing = math.sin(t * 9) * (hb * 4 + bobw * 3)
    bg = S['wbag']
    if W_.get('human'):
        # the bag hangs from your left hand by its handles (human.grip_point follows the hand), long side along your walk
        human.carry(W_, 'l')
        bg.location = Vector((0, 0, -(0.29 + 0.125 + 0.012))) + Vector((-math.sin(face), math.cos(face), 0)) * 0.19   # the handles' top in the fist, clear of the leg
        bg.rotation_euler = (0, 0, face)
        bpy.context.view_layer.update()
        if GRIPFIT: grasp.grasp(W_, 'l', bagp['handles'], 'hook', place_limit=0.0)     # fingers round the two handles
        W_.setdefault('held', {})['l'] = (bagp['handles'], 'hook')
    else:
        bg.location = (0.0, side, 0.42 + abs(swing) * 0.01); bg.rotation_euler = (swing * 0.08, 0, swing * 0.05)

def desk(t, sid):
    env('dark')
    for P in (S['you'], S['insp'], S['walker']): P['root'].location = (0, 0, -100)
    dbag, dbp = S['dbag'], S['dbagp']; flap(dbp, 0.0)
    # complaint -> verdict: everything stays where it is; the camera hands over along the desk
    # the letter lies there from the cut: the camera comes out of it (paper -> paper from the slip). Until 24 Dec it slid
    # in at the 'letter' cue (23.21 s), after the cut, so the first desk frame was black and the next three an empty desk
    le = 1.0
    S['letter'].location = D + DK_LETTER + Vector((0, (1 - le) * 1.4, 0)); S['letter'].rotation_euler = (0, 0, 0.05 + (1 - le) * 0.4)
    pe = eo(rm(t, C['claim'] - 0.15, C['claim'] + 0.25))
    S['photo'].location = D + DK_PHOTO + Vector(((1 - pe) * -0.9, 0, 0)); S['photo'].rotation_euler = (0, 0, -0.08 + (1 - pe) * 0.3)
    S['dslip'].location = D + DK_SLIP; S['dslip'].rotation_euler = (0, 0, -0.06)
    dbag.location = D + DK_BAG; dbag.rotation_euler = (0, 0, 0.0); dbag.scale = (BAG_S,) * 3
    # the route: a glowing line from the stop where you got on to the stop where you get off, THROUGH the bag
    f = eio(rm(t, C['route'], C['route'] + 0.9))
    if f > 0:
        a, b = ROUTE; L = (b - a).length
        S['route'].location = D + a + (b - a) * (f / 2); S['route'].scale = (1, 1, max(L * f, 1e-3))
        for i, (o, p) in enumerate(zip(S['rdots'], (a, (a + b) / 2, b))):
            show_ = (i == 0 and f > 0) or (i == 2 and f >= 0.99) or (i == 1 and t >= C['checkpt'] - 0.05)
            s = 1.0
            if i == 1: s = 1 + 0.6 * pulse_(t, C['checkpt'], 0.45)
            o.location = D + p + Vector((0, 0, 0.002)) if show_ else (0, 0, -100); o.scale = (s, s, 1)
    S['bagglow'].location = D + DK_BAG + Vector((0.0, -0.05, 0.62)); S['bagglow'].data.energy = 3 + 8 * pulse_(t, C['checkpt'], 0.6)
    # the verdict: TABT slams onto the slip
    st = rm(t, C['stand'] - 0.1, C['stand'])
    if st > 0:
        s = lerp(1.6, 1.0, eo(st)); S['stamp'].location = D + DK_SLIP + Vector((0.0, 0.05, 0.012 + 0.2 * (1 - st)))
        S['stamp'].rotation_euler = (0, 0, math.radians(12)); S['stamp'].scale = (s, s, s)

OUTSIDE = {'board', 'tip', 'send'}      # the bus seen from the street

def thin_glass(on):
    """23 Dec (found on Reel 22, its commit 986a564): from outside, the bus glass as a thin pane. Shaded as solid glass
    (one sheet without a back side) it bent everything behind it, so a person inside showed twice (the man in the door
    and a ghost of him behind the front window, board 6.6 s, tip 33.5 s). The inside shots keep the look they were
    checked with."""
    if S.get('_thin') == on: return
    S['_thin'] = on; m = bpy.data.materials.get('bus_glass')
    for n in (m.node_tree.nodes if m else ()):
        if n.type != 'BSDF_PRINCIPLED' or 'Thin Wall' not in n.inputs: continue
        n.inputs['Thin Wall'].default_value = on
        # a thin pane tints by its full base colour, solid glass by about its square root: the square root keeps the
        # windows as bright as the solid glass was (Reel 22, 87d8dcc)
        n.inputs['Base Color'].default_value = (*[(c ** 0.5 if on else c) for c in GLASS_TINT], 1)

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid = kit.shot_at(TL['shot_list'], t)[0]
    # the rewind whip's street half (REWIND to the end of 'hook') shows the street: pose the street, with its thin glass.
    # Until 24 Dec the street camera saw the bus-inside scene there (the man popped to the door at 4.93 s)
    if sid == 'hook' and t >= REWIND: sid = 'board'
    thin_glass(sid in OUTSIDE)
    if CHECKWIN and not (CHECKWIN[0] <= t <= CHECKWIN[1]): return     # CHECKWIN=t0,t1: check only a time window (debugging)
    park()
    if sid in DESK: desk(t, sid)
    elif sid == 'hook': inside(hook_time(t), 'hook')
    elif sid in INSIDE: inside(t, sid)
    else: street(t, sid)
    if not CAMS: return
    i = next((k for k, s in enumerate(CAMS) if s.a <= t < s.b), len(CAMS) - 1)
    loc, tgt, lens, fs, foc, shk = cam.at(CAMS, t)
    if i in BUSSEG:                  # framed in the bus: add where the bus is (the camera rides along, rocks with it)
        bpy.context.view_layer.update(); mw = S['bus']['body'].matrix_world
        loc, tgt, foc = (tuple(mw @ B(v)) for v in (loc, tgt, foc))
    jolt = None
    if sid == 'hook': jolt = slam(t, [C['hookAmount']], 0.015)     # a small jolt as "500 kr." lands (overlay)
    if sid == 'lost': jolt = slam(t, [C['stand']], 0.025)
    aim(S['cam'], loc, tgt, lens, fs, foc, t, shake=shk, jolt=jolt)
    # through the paper (slip -> letter) the lens comes within 3.5 cm of the sheet, inside the kit's 10 cm near clip: the
    # first desk frame showed the dark under the desk (black). Near clip 1 cm only round that cut, 10 cm everywhere else
    S['cam'].data.clip_start = 0.01 if SH['complain'][0] - 0.6 <= t < SH['complain'][0] + 0.7 else 0.1
    if REAL and CHECKMODE:           # the hand check (BRIEF-CHECKLIST 11 Dec): no skin triangle of a hand inside what it holds
        bpy.context.view_layer.update(); bad = []
        for nm in ('you', 'insp', 'walker'):
            P = S.get(nm)
            if not P or P['root'].matrix_world.translation.z < -50: continue
            fingerjump(nm, P, sid, t)
            if nm == 'you' and os.environ.get('LIFTDBG'):       # the lift: the dog's head must stay under his chin
                hb = P['arm'].pose.bones.get('head'); hz = (P['arm'].matrix_world @ hb.head).z if hb else 0
                dh = S['dogp']['head'].matrix_world.translation.z if S.get('dogp') else 0
                print('LIFTDBG %.3f neck_top %.3f dog_head %.3f gap %.3f' % (t, hz, dh, hz - dh))
            lr = limits.check(P); HC['lim_frames'] += 1       # joints in human range (PR 27, Mads 11 Dec): 'over' must be 0
            if lr['over']:
                HC['lim_over'] += lr['over']; bad.append(nm + ' joints')
                for k in lr['joints']: HC['lim_joints'][nm + ':' + k] = HC['lim_joints'].get(nm + ':' + k, 0) + 1
                if os.environ.get('HCDBG'): print('LIMDBG', sid, '%.2f' % t, nm, lr['joints'])
            if not P.get('held'): continue
            HC['frames'] += 1
            for sd, (objs, _) in P['held'].items():     # per hand (human.hand_check sums both hands; this names the hand)
                r = grasp.check(P, grasp._meshes(objs), sd, where=bool(os.environ.get('HCDBG')))
                if not r['hits']: continue
                HC['hits'] += r['hits']; bad.append(nm + '.' + sd)
                for k, v in r['per'].items():
                    if v: HC['per'][nm + '.' + sd + ':' + k] = HC['per'].get(nm + '.' + sd + ':' + k, 0) + v
                if os.environ.get('HCDBG'): print('HCDBG', sid, '%.2f' % t, nm, sd, r['per'], r['bones'], 'depth %.4f' % r['depth'])
            if os.environ.get('HCDBG') and nm == 'you': print('WRDBG', sid, '%.2f' % t, {sd: tuple(round(a, 1) for a in limits.wrist_angles(P, sd)) for sd in ('l', 'r')}, P.get('wrist_sols'))
        if bad: raise RuntimeError('hand/joint check: ' + ', '.join(bad))

# ---------- screen points for the Remotion overlay (photo rings, route labels) ----------
def points_mode():
    from bpy_extras.object_utils import world_to_camera_view
    build(list(RENDERS), False)
    sc = bpy.context.scene; set_pane_reel = lambda: lkit.set_pane('reel'); set_pane_reel()
    out = {'W': 1080, 'H': 1920, 'frames': {}}
    want = {'photo', 'freeze', 'route', 'lost', 'rule', 'slip'}
    for f in range(int(round(DUR * FPS))):
        t = f / FPS; sid = kit.shot_at(TL['shot_list'], t)[0]
        if sid not in want: continue
        sc.frame_set(f); pose(sc); bpy.context.view_layer.update()
        pts = {}
        if sid in ('photo', 'freeze', 'slip'):
            dm = S['dog'].matrix_world; pts['dog'] = dm @ Vector((0, -0.05, 0.30))
            pts['bag'] = S['bag'].matrix_world @ Vector((0, 0, 0.20))
            pts['slip'] = S['fslip'].matrix_world.translation
        else:
            a, b = ROUTE
            pts.update(rstart=D + a, rcheck=D + (a + b) / 2 + Vector((0, 0, 0.35)), rend=D + b, slip=D + DK_SLIP)
        fr = {}
        for k, p in pts.items():
            v = world_to_camera_view(sc, sc.camera, p)
            fr[k] = [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), round(v.z, 3)]
        out['frames'][f] = fr
    json.dump(out, open(os.path.join(HERE, 'points.json'), 'w'))
    print('POINTS', len(out['frames']), 'frames')

# ---------- captions vs faces (22 Dec review): where is each face on screen while a caption shows? ----------
def faces_mode(step=3):
    """projects each person's head (neck joint to the top of the head, plus the dog's head) every `step` frames and
    prints FACEHIT when it overlaps the caption block (overlay.tsx Captions: left 76, top 322, width 930; two lines
    of the big hook size reach about y 520) while a caption is on screen. Writes faces.json."""
    from bpy_extras.object_utils import world_to_camera_view
    build(list(RENDERS), False); lkit.set_pane('reel'); sc = bpy.context.scene
    lines = _T['lines']; CAP = (76, 322, 1006, int(os.environ.get('CAP_BOTTOM', 520)))
    def cap_on(t):
        for n, l in enumerate(lines):
            nxt = lines[n + 1]['start'] if n + 1 < len(lines) else 999
            if l['start'] - 0.05 <= t < min(nxt - 0.05, l['end'] + 0.95): return l.get('key', n)
        return None
    def px(p):
        v = world_to_camera_view(sc, sc.camera, p); return v.x * 1080, (1 - v.y) * 1920, v.z
    out, hits = [], {}
    for f in range(0, int(round(DUR * FPS)), step):
        t = f / FPS; sid = kit.shot_at(TL['shot_list'], t)[0]; key = cap_on(t)
        sc.frame_set(f); pose(sc); bpy.context.view_layer.update()
        for nm in ('you', 'insp', 'walker', 'dog'):
            if nm == 'dog':
                dp = S.get('dogp')
                if not dp: continue
                c = dp['head'].matrix_world.translation; lo, hi = c - Vector((0, 0, 0.07)), c + Vector((0, 0, 0.09))
            else:
                P = S.get(nm)
                if not P or P['root'].matrix_world.translation.z < -50: continue
                hb = P['arm'].pose.bones.get('head')
                if not hb: continue
                mw = P['arm'].matrix_world; lo, hi = mw @ hb.head, mw @ hb.tail
                hi = lo + (hi - lo).normalized() * 0.24
            (x0, y0, z0), (x1, y1, z1) = px(lo), px(hi)
            if min(z0, z1) <= 0: continue
            hgt = abs(y1 - y0); bx = (min(x0, x1) - 0.4 * hgt, min(y0, y1), max(x0, x1) + 0.4 * hgt, max(y0, y1))
            if bx[2] < 0 or bx[0] > 1080 or bx[3] < 0 or bx[1] > 1920: continue
            ov = key is not None and not (bx[2] < CAP[0] or bx[0] > CAP[2] or bx[3] < CAP[1] or bx[1] > CAP[3])
            out.append({'t': round(t, 2), 'shot': sid, 'who': nm, 'box': [round(v) for v in bx], 'cap': key, 'over': ov})
            if ov: hits.setdefault((sid, nm), []).append(round(t, 2))
    json.dump(out, open(os.path.join(HERE, 'faces.json'), 'w'))
    for (sid, nm), ts in sorted(hits.items(), key=lambda kv: kv[1][0]): print('FACEHIT', sid, nm, ts[0], '-', ts[-1], len(ts))
    print('FACES', len(out), 'boxes,', sum(len(v) for v in hits.values()), 'under a caption')

if __name__ == '__main__' or True:
    argv = kit.argv
    if argv and argv[0] == 'camcheck':
        build(list(RENDERS), False); print(cam.check(CAMS))
    elif argv and argv[0] == 'points':
        points_mode()
    elif argv and argv[0] == 'faces':
        faces_mode(int(argv[1]) if len(argv) > 1 else 3)
    else:
        # 26 Dec: steady.json (jitter.py fix, copied from claude/project-thread-45p0r1: this kit's run_long doesn't know it)
        import jitter
        if argv[:1] != ['steady']: pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id'))
        run_long(build, pose, RENDERS, HERE)
