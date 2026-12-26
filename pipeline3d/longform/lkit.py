# pipeline3d/longform/lkit.py: the 16:9 long-form kit on top of the Reels' Blender kit (pipeline3d/blender/kit.py).
# The Reels look (EEVEE, AgX, soft area light, depth of field, bloom, motion blur, the token figures, the glowing crowd)
# at 1920 x 1080, plus what a 7-minute video needs that a 40-second Reel does not:
#   - the voice timeline (remotion/src/timeline.json) as the clock: shots, cues and word times
#   - several sets in one file, each far from the others, built only when a shot needs them
#     street (Reel 6 daylight) + bus, bus interior with readers, metro station + carriage, country halt + carriage,
#     the dark stage (glowing figures, 216/63/5), the dark desk (slips and slams)
#   - screens as real images (blender/tex/*.png from the Remotion textures) on phones, readers and slips
#   - figures that walk on a path with steps, turn where they walk, and board with two real steps through an open door
#   - a phone held in a hand, screen towards the face (never towards the camera)
#   - number slams: camera jolt + light pulse on the voice word
#   - layouts: one picture (1920 x 1080), three panels (636 x 1080 each: bus | train | metro), two columns (957 x 1080)
# Use: from lkit import *  then define SETS, CAMS and POSE per shot and call run_long(...). See long/01-check-ind-da/blender/shots.py.
import os, sys, json, math, random, time, traceback
_LK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_LK, '..', 'blender'))
import kit
from kit import *
import metro
import blursteps

W16, H16 = 1920, 1080
PANE = {'main': (1920, 1080), 'tri': (636, 1080), 'cmp': (957, 1080)}

# set origins (far apart so lights and shadows never meet)
BO = Vector((0, 200, 0))      # bus interior
MO = Vector((0, 400, 0))      # metro station (metro.py's SO)
MI = Vector((0, 260, 0))      # metro carriage
RO = Vector((0, 600, 0))      # country halt (rail.py's RO)
RI = Vector((0, 320, 0))      # rail carriage
CO = Vector((0, -200, 0))     # dark stage with the figures
DO = Vector((0, -400, 0))     # dark desk

# ---------- the voice clock ----------
TL = {}
def load_timeline(path):
    d = json.load(open(path))
    TL.update(d)
    TL['shot_list'] = [(s['id'], s['start'], s['end']) for s in d['shots']]
    TL['layout'] = {s['id']: s['layout'] for s in d['shots']}
    return d
def shot(sid):
    for s, a, b in TL['shot_list']:
        if s == sid: return a, b
    raise KeyError(sid)
def cue(name): return TL['cues'][name]
def word(key, w, n=0):
    """start time of the n-th occurrence of word w in line key (case and punctuation ignored)"""
    norm = lambda x: x.strip('.,:;?!"\'').lower()
    hits = [x for x in TL['words'] if x['key'] == key and norm(x['w']) == norm(w)]
    if not hits: raise KeyError(f'{key}:{w}')
    return hits[n]['s']
def line(key):
    for l in TL['lines']:
        if l['key'] == key: return l['start'], l['end']
    raise KeyError(key)

# ---------- motion helpers ----------
def ring(t, t0, amp=1.0, freq=11.0, decay=6.0):
    """a decaying wobble after t0 (camera jolt, a bounce)"""
    if t < t0: return 0.0
    d = t - t0; return amp * math.exp(-d * decay) * math.sin(d * freq * 2 * math.pi)
def slam(t, hits, amp=0.06):
    """camera jolt vector for number slams at the given times"""
    v = Vector((0, 0, 0))
    for h in hits:
        # 3-5 Hz: at 30 fps anything near 10 Hz aliases into frame-to-frame jitter instead of reading as a shake
        v += Vector((ring(t, h, amp, 4.6, 6.0), 0.4 * ring(t, h + 0.03, amp, 5.4, 6.5), -0.7 * ring(t, h, amp, 3.8, 5.5)))
    return v
def pulse(t, hits, width=0.35):
    """0..1 flash after each hit (for lights)"""
    return max([math.exp(-(t - h) * 9.0) if t >= h else 0.0 for h in hits] + [0.0]) if hits else 0.0
def smooth_angle(a0, a1, u):
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return a0 + d * u

def aim(cam, loc, target, lens, fstop, focus, t, shake=1.0, jolt=None):
    """kit.aim_camera plus a jolt vector (slams) applied to both ends, so the frame shakes without swinging"""
    kit.aim_camera(cam, loc, target, lens, fstop, focus, t, shake=shake)
    if jolt is not None and jolt.length > 0:
        cam.location += jolt
        q = cam.rotation_euler.to_quaternion()
        cam.rotation_euler = (q @ __import__('mathutils').Quaternion((0, 0, 1), jolt.x * 0.3)).to_euler()

# ---------- walking and boarding ----------
STEP_HZ = 1.9          # steps per second at a normal walk
_RND = {}
def _rounded(path, r=0.6, n=16):
    """the polyline with every inner corner replaced by a curve (quadratic Bezier, up to r metres each side)"""
    if path in _RND: return [p.copy() for p in _RND[path]]
    pts = [Vector(p) for p in path]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        if (b - a).length < 1e-6 or (c - b).length < 1e-6: continue
        r1 = min(r, (b - a).length / 2, (c - b).length / 2)
        p0 = b + (a - b).normalized() * r1; p2 = b + (c - b).normalized() * r1
        for k in range(n + 1):
            u = k / n; out.append(p0 * (1 - u) ** 2 + b * (2 * (1 - u) * u) + p2 * u * u)
    out.append(pts[-1])
    _RND[path] = out
    return [p.copy() for p in out]
def walk(path, t, t0, speed=1.25, face0=None, turn=0.45):
    """position, heading and step phase along a polyline that starts at t0 (before: at path[0]; after: at the end).
    Returns (loc, face, bob, tilt, moving). Heading follows the path; the figure turns into a new leg over 0.25 s."""
    pts = _rounded(tuple(tuple(p) for p in path))
    segs = [(pts[i], pts[i + 1], (pts[i + 1] - pts[i]).length) for i in range(len(pts) - 1)]
    total = sum(s[2] for s in segs)
    # ease the first and last half metre so nobody starts or stops dead
    acc = 0.5
    T = total / speed
    tt = clamp(t - t0, 0, T)
    ta = acc / speed * 2
    dist = 0.0
    if T > 2 * ta:
        # speed up over ta, cruise, slow down over ta, arriving exactly at T. (The old version cruised at `speed`,
        # which left her a metre short when the slow-down began: a one-frame 1 m jump near the end of every walk.)
        vc = total / (T - ta)
        if tt < ta: dist = 0.5 * (vc / ta) * tt * tt
        elif tt > T - ta: dist = total - 0.5 * (vc / ta) * (T - tt) ** 2
        else: dist = vc * (tt - ta / 2)
    elif T > 0:
        dist = total * eio(tt / T)
    def at(d):
        d = clamp(d, 0.0, total)
        for a, b, L in segs:
            if d <= L: return a.lerp(b, d / L if L else 1.0)
            d -= L
        return pts[-1].copy()
    loc = at(dist)
    # heading = the direction of travel (corners are rounded, so she curves round them instead of pivoting)
    dv = at(dist + 0.08) - at(dist - 0.08)
    if dv.length < 1e-4 and len(pts) > 1: dv = pts[-1] - pts[-2] if dist > total / 2 else pts[1] - pts[0]
    fa = math.atan2(dv.y, dv.x)
    # with a known starting heading she turns into the walk over the first metres instead of snapping round
    face = fa if face0 is None else smooth_angle(face0, fa, eio(clamp(dist / turn)))
    moving = 0.01 < dist < total - 0.01
    # how fast she is going (0..1 of full speed): bounce and lean grow and fade with it, so a walk never pops on or off
    if T <= 0 or tt <= 0 or tt >= T: k = 0.0
    elif T > 2 * ta: k = eio(min(1.0, tt / ta, (T - tt) / ta))       # eased, so the lean has no kink
    else: k = math.sin(math.pi * tt / T)
    bob = k * walk_bob(t - t0)
    tilt = 0.035 * k
    return loc, face, bob, tilt, moving
def walk_bob(t, amp=0.04):
    """one smooth bounce per step (lowest, with zero speed, as the foot lands): no |sin| cusp, which read as rocking"""
    return amp * (0.5 - 0.5 * math.cos(2 * math.pi * t * STEP_HZ))
def board(t, t0, stand, inside, step_h=0.2, floor_h=0.32):
    """two real steps through an open door: onto the step, then up into the vehicle. stand/inside are world points;
    returns (loc, bob, squash, inside_u). The vehicle body hides the figure once inside_u reaches 1."""
    stand = Vector(stand); inside = Vector(inside)
    h1 = rm(t, t0, t0 + 0.36); h2 = rm(t, t0 + 0.42, t0 + 0.84)
    loc = stand.lerp(inside, 0.45 * eio(h1) + 0.55 * eio(h2))
    loc.z = stand.z + step_h * eio(h1) + (floor_h - step_h) * eio(h2)
    # a soft knee-bend as each foot lands (the old 0.12 s, 8 % squash flickered the head up and down)
    sq = 0.035 * math.sin(rm(t, t0 + 0.30, t0 + 0.54) * math.pi) ** 2 + 0.03 * math.sin(rm(t, t0 + 0.78, t0 + 1.02) * math.pi) ** 2
    return loc, hop(eio(h1), 0.07) + hop(eio(h2), 0.08), sq, rm(t, t0, t0 + 0.84)   # a step, not a jump: lift off and land softly
def idle(t, seed=0.0):
    """breathing and weight shift for a figure that stands still"""
    return 0.008 * math.sin(t * 2.1 + seed), 0.012 * math.sin(t * 0.7 + seed * 1.7)

# ---------- images on screens, slips and signs ----------
TEXDIR = [None]
IMG = {}
def tex_dir(p): TEXDIR[0] = p
def tex_mat(key, strength=1.0, rough=0.35):
    """an emissive image material from <tex>/<key>.png (cached)"""
    name = 'tx_%s_%.2f' % (key, strength)
    if name in IMG: return IMG[name]
    path = os.path.join(TEXDIR[0], key + '.png')
    img = bpy.data.images.load(path, check_existing=True)
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
    nt.links.new(ti.outputs['Color'], bs.inputs['Base Color'])
    nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = strength; bs.inputs['Roughness'].default_value = rough
    try: bs.inputs['Specular IOR Level'].default_value = 0.6
    except Exception: pass
    IMG[name] = m
    return m
def img_plane(name, w, h, key, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), strength=1.0):
    """a w x h plane showing <key>.png, facing +z before rot; material is per object so it can be swapped"""
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.x *= w; v.co.y *= h
    o.data.materials.append(tex_mat(key, strength))
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = tex_mat(key, strength)
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = rot
    o['tex'] = key; o['ts'] = strength
    return o
LAYERS = {}   # img_plane name -> {key: plane}; one plane per image, shown by scale (never swap data while rendering)
def preload(extra=()):
    """before rendering: give every img_plane one sibling plane per image it may show (all images with the same
    prefix, e.g. every phone.* screen), each with its own finished material. show() then only scales planes up and
    down. Swapping materials inside the frame handler crashed Blender during renders (segfault, cloud and EEVEE)."""
    keys = sorted(f[:-4] for f in os.listdir(TEXDIR[0]) if f.endswith('.png'))
    made = 0
    for o in [o for o in bpy.data.objects if 'tex' in o and o.name not in LAYERS]:
        pre = o['tex'].split('.')[0]; st = float(o.get('ts', 1.0))
        L = {o['tex']: o}
        for k in keys:
            if k in L or k.split('.')[0] != pre: continue
            c = o.copy(); c.name = o.name + '|' + k
            for col in o.users_collection: col.objects.link(c)
            c.material_slots[0].link = 'OBJECT'; c.material_slots[0].material = tex_mat(k, st)
            c.scale = (1e-4, 1e-4, 1e-4); c['tex'] = k; L[k] = c; made += 1
        LAYERS[o.name] = L; o['cur'] = o['tex']
    return made
def show(o, key):
    """show image <key> on an img_plane (call from pose): scales its layer planes, changes no data"""
    L = LAYERS.get(o.name)
    if L is None:                      # not preloaded yet (building): swap the material directly
        if o.get('tex') != key: o.material_slots[0].material = tex_mat(key, o.get('ts', 1.0)); o['tex'] = key
        return
    if key not in L: return
    cur = o.get('cur')
    if cur == key: return
    if cur in L: L[cur].scale = (1e-4, 1e-4, 1e-4)
    L[key].scale = (1, 1, 1); o['cur'] = key

# ---------- figures with an arm and a phone held towards the face ----------
def seg(o, p0, p1, r):
    """place a unit cylinder (depth 1 along z, radius 1) from p0 to p1 with radius r (local space of its parent)"""
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0
    o.location = (p0 + p1) / 2; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.scale = (r, r, max(d.length, 1e-4))
def figure(name, m, scarf=False, phone=False, h=1.0, arm_m=None):
    """kit.build_pawn plus an arm that holds the phone. The phone's screen (an img_plane) faces the figure's head.
    The hand, arm and phone poses are Mads's design from the Hand pose studio (hand.py, 7 Dec 2026)."""
    import hand
    P = build_pawn(name, m, scarf=scarf, phone=False, h=h)
    P['h'] = h
    if phone:
        body = P['body']
        (loc, rot) = hand.POSES['rest']
        ph = empty(name + '_ph', (loc[0], loc[1], loc[2] * h), body); P['ph'] = ph
        box('ph_body', hand.PHONE, (0, 0, 0), M['phone'], ph, bevel=0.012)
        # screen on the side that faces the figure (-x)
        P['screen'] = img_plane(name + '_scr', 0.18, 0.38, 'phone.idleBus', ph, (-0.0145, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=1.4)
        P['plight'] = light(name + '_pl', 'POINT', (-0.18, 0, 0.05), 6, (0.75, 0.85, 1.0), ph, shadow=False, shadow_soft_size=0.1)
        H = hand.HAND; am = arm_m or m
        # arm: shoulder ball, upper arm, elbow ball, forearm (tapered, radii baked in; pose_arm only moves them)
        P['shd'] = sph(name + '_shd_arm', H['upR'], (0.02, H['shY'], H['shZ'] * h), am, body)
        P['arm'] = cyl(name + '_arm', H['upR'], 1.0, (0, 0, 0), am, body, verts=16, r2=H['upR'] * 0.92)
        P['elb'] = sph(name + '_elb_fore', H['upR'] * 0.92, (0, 0, 0), am, body)
        P['fore'] = cyl(name + '_fore', H['foR'], 1.0, (0, 0, 0), am, body, verts=16, r2=H['wrR'])
        # the hand on the phone: palm on the back, four fingers round the figure's left edge, thumb on the right edge
        sk = M['skin'] if 'skin' in M else m
        objs, HP = hand.build(name, ph, sk)
        P['hand'] = objs[0]; P['hand_wrist'] = HP['wrist']
        P['mesh'] += [P['shd'], P['arm'], P['elb'], P['fore']] + objs
        P['ph_rest'] = Vector(ph.location); P['ph_rot'] = tuple(math.radians(v) for v in rot)
        pose_arm(P)
    return P
def slim(P, k=0.78):
    """seated pawns: a narrower body so it fits the seat, clear of the back rest and the wall (mesh scale, not the posed body)"""
    for o in P['body'].children:
        if o.name.startswith('pw_body'): o.scale = (k, k, 1.0)

def pose_arm(P, reach=0.0, lift=0.0, side=-1, ear=False):
    """hold the phone: reach (0..1) pushes it forward (to show it or tap a reader), lift raises it to the face,
    ear = on a call (phone at the side of the head). The phone blends between Mads's studio poses (hand.POSES);
    the arm follows by two-bone IK from the shoulder to the wrist under the palm."""
    if 'ph' not in P: return
    import hand
    h = P['h']; ph = P['ph']; reach = max(reach, -0.3)   # further back would put the phone in the face
    if ear:
        loc, rot = hand.POSES['ear']
        ph.location = (loc[0], loc[1] - 0.03 * (h - 1), 1.08 * h + 0.17)
        ph.rotation_euler = tuple(math.radians(v) for v in rot)   # screen faces the head, bottom towards the mouth
    else:
        (l0, r0), (l1, r1), (l2, r2) = hand.POSES['rest'], hand.POSES['lift'], hand.POSES['reach']
        ph.location = tuple((l0[i] + lift * (l1[i] - l0[i]) + reach * (l2[i] - l0[i])) * (h if i == 2 else 1) for i in range(3))
        ph.rotation_euler = tuple(math.radians(r0[i] + lift * (r1[i] - r0[i]) + reach * (r2[i] - r0[i])) for i in range(3))
    H = hand.HAND
    sh = Vector((0.02, side * abs(H['shY']), H['shZ'] * h))
    wrist = ph.matrix_basis @ P['hand_wrist']          # matrix_basis keeps a shot's phone scale (e.g. 0.7)
    # on a call the elbow points forward and down (studio elbow 24 put it 0.56 m out to the side, through door frames)
    el = hand.elbow(sh, wrist, dict(H, elbow=-20) if ear else H, side)
    P['shd'].location = sh; P['elb'].location = el
    hand.place(P['arm'], sh, el); hand.place(P['fore'], el, wrist)
def phone_state(P, key, glow=None, t=0.0):
    """screen image + the little light it throws on the face"""
    if 'screen' not in P: return
    show(P['screen'], key)
    col = {'ok': (0.3, 1.0, 0.55), 'wait': (0.45, 0.65, 1.0), 'bad': (1.0, 0.4, 0.3)}.get(glow, (0.75, 0.85, 1.0))
    e = {'ok': 26, 'wait': 14 * (0.8 + 0.2 * math.sin(t * 7)), 'bad': 20}.get(glow, 6)
    P['plight'].data.color = col; P['plight'].data.energy = e
def hide_self(P, on):
    """POV shots: hide your own figure but keep the phone"""
    for o in P['mesh']:
        if o.name.endswith(('_arm', '_fore', '_hand', '_thb')) or '_fng' in o.name: continue
        o.hide_render = on

# ---------- daylight (Reel 6 / 13) ----------
def daylight(exposure=-0.6):
    sc = bpy.context.scene
    nt = sc.world.node_tree; bg = nt.nodes.get('Background')
    bg.inputs[0].default_value = (0.45, 0.62, 0.9, 1); bg.inputs[1].default_value = 0.55
    for n in list(nt.nodes):
        if n.type == 'PRINCIPLED_VOLUME': nt.nodes.remove(n)   # an infinite world volume swallows sunlight in EEVEE
    def bs(key): return M[key].node_tree.nodes.get('Principled BSDF')
    b = bs('sky'); b.inputs['Emission Color'].default_value = (0.42, 0.62, 0.95, 1); b.inputs['Emission Strength'].default_value = 1.6
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            if o.data.type == 'SUN': o.data.energy = 2.6; o.data.color = (1.0, 0.95, 0.86); o.rotation_euler = (math.radians(48), 0, math.radians(-25)); o.data.angle = 0.02
            elif o.name.startswith('lpl'): o.data.energy = 0
            elif o.name.startswith('b_spot'): o.data.energy *= 0.2
            elif o.name in ('sh_light', 'stop_key'): o.data.energy *= 0.15
    for key in ('road', 'pave', 'kerb'): bs(key).inputs['Emission Strength'].default_value = 0.0
    bs('road').inputs['Base Color'].default_value = (0.05, 0.055, 0.065, 1)
    bs('pave').inputs['Base Color'].default_value = (0.18, 0.18, 0.17, 1)
    bs('kerb').inputs['Base Color'].default_value = (0.45, 0.44, 0.42, 1)
    for i, m in enumerate(M['bld']):
        bb = m.node_tree.nodes.get('Principled BSDF'); bb.inputs['Emission Strength'].default_value = 0.0
        bb.inputs['Base Color'].default_value = [(0.36, 0.17, 0.11, 1), (0.42, 0.33, 0.22, 1), (0.2, 0.25, 0.32, 1), (0.48, 0.38, 0.26, 1)][i]
    for key in ('winA', 'winB'):
        bb = bs(key); bb.inputs['Emission Strength'].default_value = 0.0; bb.inputs['Base Color'].default_value = (0.08, 0.12, 0.18, 1)
    for key in ('lamp', 'strip', 'glass', 'door', 'doorglow'):
        bb = bs(key); bb.inputs['Emission Strength'].default_value *= 0.15
    bs('tree').inputs['Base Color'].default_value = (0.08, 0.22, 0.1, 1)
    sc.view_settings.exposure = exposure

# ---------- a real doorway in the street bus (kit's bus has a glowing panel there; you can't step into a panel) ----------
def open_bus_doors(B, floor=0.47):
    """cut a walk-in vestibule behind each door of a kit bus (boolean on the shell, skirt and window strip), line it
    with a floor, cream walls, a yellow grab pole and a warm ceiling light, and drop the flat door-glow panel"""
    body = B['body']
    if 'vest' not in M:
        M['vest'] = mat('vest', srgb('#e8e0cf'), 0.6, emit=srgb('#fff1d6'), es=0.25)
        M['vfloor'] = mat('vfloor', srgb('#3a3f45'), 0.7)
        M['vseat'] = mat('vseat', srgb('#2f6fb3'), 0.55)
    for we in B['wheels']:          # the front axle sits behind the front door, as on a real city bus
        if we.location.x > 0: we.location.x = 1.7
    kids = [o for o in body.children]
    shells = [o for o in kids if o.name.startswith(('b_shell', 'b_skirt', 'b_win'))]
    B['vest'] = []
    for (l, r, dl, cx, w) in B['doors']:
        cut = box('vcut', (w - 0.02, 2.4, 2.2), (cx, -0.2, floor + 1.1), M['dark'], body)   # deep enough to take the window glass too
        cut.hide_render = True; cut.display_type = 'WIRE'; cut.hide_viewport = True
        for o in shells:
            md = o.modifiers.new('door', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut
            try: md.solver = 'EXACT'
            except Exception: pass
        d = 1.5   # depth of the lined vestibule (local +y from the side at -1.2): room to step in and turn
        box('v_floor', (w + 0.3, d + 0.4, 0.04), (cx, -1.2 + d / 2 - 0.05, floor - 0.02), M['vfloor'], body)
        box('v_back', (w + 0.3, 0.04, 2.2), (cx, -1.2 + d + 0.12, floor + 1.1), M['vest'], body)
        for sx in (-1, 1): box('v_side', (0.04, d + 0.2, 2.2), (cx + sx * (w / 2 + 0.02), -1.2 + d / 2 + 0.02, floor + 1.1), M['vest'], body)
        box('v_ceil', (w + 0.3, d + 0.4, 0.04), (cx, -1.2 + d / 2, floor + 2.18), M['vest'], body)
        cyl('v_pole', 0.03, 2.15, (cx + w / 2 - 0.08, -1.2 + 0.2, floor + 1.08), M['pole'], body)   # at the door edge, out of the way
        lt = light('v_light', 'AREA', (cx, -1.2 + d / 2, floor + 2.1), 45, (1.0, 0.86, 0.66), body, rot=(0, 0, 0), size=0.9, shadow=False)
        B['vest'].append(lt)
    for o in kids:
        if o.name.startswith(('d_glow', 'd_step')): o.hide_render = True
        if o.name.startswith('d_rail'): o.location.x += 0.1      # the grab rail at the door edge, clear of a phone at the ear
    # the kit's door leaves run z 0.6..2.6 but the cut doorway runs floor..floor+2.2: stretch them to close it fully
    for (l, r, dl, cx, w) in B['doors']:
        for lf_ in (l, r):
            lf_.scale.z = 2.2 / 2.0; lf_.location.z = floor + 1.1
    return B

def open_rail_doors(T, floor=0.05, d=1.3):
    """the kit train (metro.build_train) is a solid box with flat door panels: cut a real walk-in vestibule behind every
    platform-side door (boolean on the car body, window band and stripe), line it and light it, drop the flat dark gap.
    The cut stays inside the closed leaves, so a train with shut doors looks exactly as before."""
    if T.get('metrox'): return T      # metrotrain.py has real doorways and a lit interior already
    if 'vest' not in M:
        M['vest'] = mat('vest', srgb('#e8e0cf'), 0.6, emit=srgb('#fff1d6'), es=0.25)
        M['vfloor'] = mat('vfloor', srgb('#3a3f45'), 0.7)
        M['vseat'] = mat('vseat', srgb('#2f6fb3'), 0.55)
    root = T['root']; kids = list(root.children)
    side = -(metro.CAR_W / 2)
    shells = [o for o in kids if o.name.startswith('tr_body') or (o.name.startswith(('tr_win', 'tr_stripe')) and o.location.y < 0)]
    for o in kids:
        if o.name.startswith('tr_dgap'): o.hide_render = True
    w = 1.26; h = 2.0
    for (l, r, x) in T['doors']:
        cut = box('rcut', (w, 2 * d, h + 0.05), (x, side, floor + h / 2 - 0.005), M['dark'], root)   # from just under the floor
        cut.hide_render = True; cut.display_type = 'WIRE'; cut.hide_viewport = True
        for o in shells:
            if abs(o.location.x - x) > metro.CAR_L / 2 + 0.5: continue
            md = o.modifiers.new('door', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut
            try: md.solver = 'EXACT'
            except Exception: pass
        box('rv_floor', (w + 0.2, d + 0.1, 0.04), (x, side + d / 2, floor + 0.0), M['vfloor'], root)
        box('rv_back', (w, 0.04, h), (x, side + d - 0.03, floor + h / 2 + 0.02), M['vest'], root)
        for sx in (-1, 1): box('rv_side', (0.04, d, h), (x + sx * (w / 2 - 0.03), side + d / 2, floor + h / 2 + 0.02), M['vest'], root)
        box('rv_ceil', (w, d, 0.04), (x, side + d / 2, floor + h - 0.01), M['vest'], root)
        cyl('rv_pole', 0.03, h, (x + w / 2 - 0.1, side + 0.25, floor + h / 2), M['pole'] if 'pole' in M else M['dark'], root)   # at the door edge
        light('rv_light', 'AREA', (x, side + d / 2, floor + h - 0.05), 40, (1.0, 0.88, 0.7), root, size=0.9, shadow=False)
    return T

# ---------- light per set: the world is shared, so each shot sets its own (call from pose) ----------
ENV = {
    'day':   dict(bg=(0.45, 0.62, 0.9), bs=0.55, sun=2.6, exp=-0.6),    # the street (Reel 6)
    'rail':  dict(bg=(0.36, 0.56, 0.95), bs=0.9, sun=2.6, exp=-0.35),   # the country halt (Reel 8)
    'metro': dict(bg=(0.016, 0.04, 0.13), bs=0.6, sun=0.0, exp=0.0),    # underground (Reel 7)
    'dark':  dict(bg=(0.016, 0.04, 0.13), bs=0.25, sun=0.0, exp=0.0),   # the stage and the desk (Reel 1)
    'inside': dict(bg=(0.45, 0.62, 0.9), bs=0.55, sun=2.6, exp=-0.45),  # bus interior in daylight
}
ENVNOW = ['day']
def env(kind):
    ENVNOW[0] = kind
    e = ENV[kind]; sc = bpy.context.scene
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (*e['bg'], 1); bg.inputs[1].default_value = e['bs']
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN': o.data.energy = e['sun']
    sc.view_settings.exposure = e['exp']

# ---------- sets ----------
def set_metro():
    """station hall + 2-car train at MO; carriage at MI"""
    metro.SO = MO
    st = metro.build_station(); T = metro.build_train('MTrain', cars=2); T['o'] = MO.copy()
    C = metro.build_carriage(MI)
    return {'station': st, 'train': T, 'car': C}
def set_rail():
    """country halt + 2-car regional train at RO; carriage at RI"""
    import rail
    metro.SO = RO
    st = rail.build_halt(); T = metro.build_train('RTrain', cars=2); T['o'] = RO.copy()
    for c in range(2):
        cx = -c * (metro.CAR_L + 0.4)
        for bx in (-metro.CAR_L / 2 + 1.6, metro.CAR_L / 2 - 1.6):
            box('tr_bogie', (2.4, metro.CAR_W - 0.5, 0.45), (cx + bx, 0, -0.55), M['dark'], T['root'], bevel=0.05)
            for wx in (-0.75, 0.75):
                for sy in (-0.72, 0.72): cyl('tr_wheel', 0.36, 0.1, (cx + bx + wx, sy, -0.55), M['tyre'], T['root'], rot=(math.pi / 2, 0, 0), verts=16)
    # keep the near side of the halt clear for the cameras (the random trees can land right in front of the lens)
    for o in st.children:
        if o.name.startswith('h_tree') and o.location.y < -2.0 and abs(o.location.x) < 30: o.location.y -= 12.0
    C = rail.build_rail_carriage(RI)
    return {'halt': st, 'train': T, 'car': C, 'pose_car': rail.pose_rail_carriage}
def pose_train(T, x, door=0.0):
    T['root'].location = T['o'] + Vector((x, 0, 0))
    for (l, r, cx) in T['doors']:
        l.location.x = cx - 0.33 - door * 0.62; r.location.x = cx + 0.33 + door * 0.62
def pose_metro_car(C, t, moving=True):
    C['shake'].location = (0, 0, (0.004 * math.sin(t * 7.0) + 0.002 * math.sin(t * 11.3 + 1)) if moving else 0.0)
    C['shake'].rotation_euler = (0.003 * math.sin(t * 2.2) if moving else 0.0, 0, 0)
    for i, dd in enumerate(C['tdash']): dd.location.x = 20 - ((t * (16 if moving else 0) + i * 5.5) % 44)

# bus interior (Reel 6) with two readers that show images
R_Z = 1.62
def build_reader(name, parent, x, y, face, z0=0.45, pole=2.3):
    """a card reader on a pole; z0 = floor height (0.45 in the bus interior, 0 on a platform)"""
    if 'rcase' not in M:
        M['rcase'] = mat('rcase', (0.035, 0.04, 0.05), 0.35, 0.2)
        M['rpad'] = mat('rpad', (0.02, 0.03, 0.05), 0.3, emit=(0.3, 0.6, 1.0), es=0.8)
    cyl(name + '_pole', 0.035, pole, (x, y, z0 + pole / 2 - 0.0), M['pole'], parent)
    hb = empty(name, (x + 0.075 * math.cos(face), y + 0.075 * math.sin(face), R_Z - 0.45 + z0), parent); hb.rotation_euler = (0, 0, face)
    box(name + '_case', (0.1, 0.25, 0.38), (0, 0, 0), M['rcase'], hb, bevel=0.025)
    scr = img_plane(name + '_scr', 0.19, 0.14, 'reader.idle', hb, (0.0505, 0, 0.075), (math.radians(90), 0, math.radians(90)), strength=1.2)
    box(name + '_pad', (0.01, 0.17, 0.11), (0.052, 0, -0.09), M['rpad'], hb, bevel=0.01)
    return hb, scr
def set_bus_inside():
    I = {}
    M['inwall2'] = mat('inwall2', srgb('#cfd8e0'), 0.5)
    M['card'] = mat('card', (0.92, 0.92, 0.9), 0.4, emit=(1, 1, 0.97), es=0.25)
    root = empty('Interior', BO); I['root'] = root
    shake = empty('InShake', (0, 0, 0), root); I['shake'] = shake
    box('in_floor', (8.0, 2.4, 0.2), (0, 0, 0.35), M['floor'], shake, bevel=0.05)
    box('in_skirt', (8.05, 2.45, 0.5), (0, 0, 0.05), M['bus'], shake, bevel=0.08)
    # a closed bus (Mads 6 Dec: "the top half of the bus is missing"): side walls with a window band, pillars, glass,
    # an upper panel, a ceiling with light strips and a roof. The near side (-y) has the doorway. The near-side parts
    # are listed in I['near'] so a camera standing outside the shell can look through them (camera ray off, shadows on).
    if 'inceil' not in M:
        M['inceil'] = mat('inceil', srgb('#e9edf0'), 0.6)
        M['instrip'] = mat('instrip', (1, 1, 1), 0.3, emit=srgb('#fff4e2'), es=4.0)
        M['inglass'] = M.get('shelterglass') or M['glass']
    SILL, TOP, CEIL = 1.45, 2.45, 2.78          # window band and ceiling (local z; the floor top is at 0.45)
    I['near'] = []
    def wall(name, x0, x1, y, near, door=None):
        side = -1 if near else 1
        objs = []
        L = x1 - x0; cx = (x0 + x1) / 2
        objs.append(box(name + '_lo', (L, 0.06, SILL - 0.3), (cx, y, 0.3 + (SILL - 0.3) / 2), M['inwall2'], shake))
        objs.append(box(name + '_lox', (L, 0.04, SILL - 0.3 + 0.05), (cx, y + side * 0.05, 0.3 + (SILL - 0.3) / 2), M['bus'], shake))
        objs.append(box(name + '_up', (L, 0.06, CEIL - TOP), (cx, y, TOP + (CEIL - TOP) / 2), M['inwall2'], shake))
        objs.append(box(name + '_upx', (L, 0.04, CEIL - TOP + 0.08), (cx, y + side * 0.05, TOP + (CEIL - TOP) / 2 + 0.03), M['bus'], shake))
        objs.append(box(name + '_gl', (L, 0.015, TOP - SILL), (cx, y + side * 0.02, (SILL + TOP) / 2), M['inglass'], shake))
        n = max(1, int(round(L / 1.3)))
        for k in range(n + 1):
            px = x0 + L * k / n
            objs.append(box(name + '_pl', (0.1, 0.12, TOP - SILL + 0.02), (px, y, (SILL + TOP) / 2), M['inwall2'], shake))
        objs.append(box(name + '_sill', (L, 0.14, 0.04), (cx, y - side * 0.03, SILL), M['dark'], shake))
        if near: I['near'] += objs
        return objs
    wall('in_wF', -3.95, 3.95, 1.15, False)
    wall('in_wN1', -3.95, -0.7, -1.15, True)
    wall('in_wN2', 0.35, 3.95, -1.15, True)
    # the doorway on the near side: two closed glass leaves under a header
    for dx in (-0.435, -0.085):
        lf_ = box('in_door', (0.33, 0.04, TOP - 0.45), (dx + 0.0 if dx < 0 else dx, -1.15, 0.45 + (TOP - 0.45) / 2), M['dark'], shake, bevel=0.01)
        gl_ = box('in_doorg', (0.25, 0.045, TOP - 0.45 - 0.35), (dx, -1.15, 0.45 + (TOP - 0.45) / 2 + 0.08), M['inglass'], shake)
        I['near'] += [lf_, gl_]
    I['near'].append(box('in_dhead', (1.05, 0.08, CEIL - TOP), (-0.175, -1.15, TOP + (CEIL - TOP) / 2), M['inwall2'], shake))
    # front: dashboard wall and windscreen; rear: panel and rear window
    for x, nm in ((3.95, 'in_front'), (-3.95, 'in_rear')):
        box(nm, (0.1, 2.4, SILL - 0.3), (x, 0, 0.3 + (SILL - 0.3) / 2), M['bus'], shake, bevel=0.03)
        box(nm + '_gl', (0.03, 2.3, TOP - SILL + 0.15 if x > 0 else TOP - SILL), (x, 0, (SILL + TOP) / 2 + (0.07 if x > 0 else 0)), M['inglass'], shake)
        box(nm + '_up', (0.1, 2.4, CEIL - TOP), (x, 0, TOP + (CEIL - TOP) / 2), M['inwall2'], shake)
        for sy in (-1.12, 1.12): box(nm + '_pl', (0.1, 0.14, TOP - SILL), (x, sy, (SILL + TOP) / 2), M['inwall2'], shake)
    # ceiling, two light strips, roof, wheel housings
    box('in_ceil', (8.0, 2.4, 0.05), (0, 0, CEIL), M['inceil'], shake)
    for sy in (-0.55, 0.55): box('in_strip', (6.8, 0.16, 0.025), (0, sy, CEIL - 0.035), M['instrip'], shake)
    box('in_roof', (8.05, 2.45, 0.14), (0, 0, CEIL + 0.1), M['bus'], shake, bevel=0.06)
    for wx in (2.6, -2.6):
        for wy in (1.0, -1.0): box('in_arch', (1.15, 0.3, 0.28), (wx, wy, 0.58), M['floor'], shake, bevel=0.05)
    box('in_dash', (0.22, 1.0, 0.5), (3.82, 0.65, 0.95), M['dark'], shake, bevel=0.05)   # in front of the driver, not under him
    for wx in (2.6, -2.6):
        for wy in (1.1, -1.1): cyl('in_tyre', 0.5, 0.3, (wx, wy, 0.0), M['tyre'], shake, rot=(math.pi / 2, 0, 0))
    seat = box('seat', (0.52, 0.5, 0.42), (0, 0, -60), M['seat'], None, bevel=0.06); back = box('seatb', (0.12, 0.5, 0.7), (0, 0, -60), M['seat'], None, bevel=0.05)
    for sx in (-3.2, -2.3, 0.6, 1.5, 2.4):
        dup(seat, (sx, 0.82, 0.66), shake); dup(back, (sx - 0.3, 0.82, 0.95), shake)
    for sx in (-3.2, -2.3):
        dup(seat, (sx, -0.78, 0.66), shake); dup(back, (sx - 0.3, -0.78, 0.95), shake)
    for ry in (-0.62, 0.62): box('in_rail', (6.5, 0.04, 0.04), (-0.3, ry, 2.5), M['pole'], shake)
    for px, py in ((-1.7, 0.62), (1.08, 0.42), (-3.0, -0.62)): cyl('in_pole', 0.022, CEIL - 0.45, (px, py, 0.45 + (CEIL - 0.45) / 2), M['pole'], shake)
    I['rA'], I['sA'] = build_reader('rdA', shake, -0.9, -0.75, 0.0)
    I['rB'], I['sB'] = build_reader('rdB', shake, 2.0, -0.55, math.pi)
    cd = empty('card', (0, 0, -40), shake); I['card'] = cd
    box('card_b', (0.008, 0.17, 0.108), (0, 0, 0), M['card'], cd, bevel=0.004)
    box('card_s', (0.009, 0.17, 0.02), (0, 0, 0.03), M['scarf'], cd)
    light('in_key', 'AREA', (0, 0.0, CEIL - 0.08), 260, (1.0, 0.96, 0.9), shake, size=6.6, size_y=1.6, shape='RECTANGLE', shadow=False)
    aim_l = light('in_fill', 'AREA', (2.5, -6.0, 3.0), 120, (0.7, 0.85, 1.0), root, size=5, shadow=False); kit.aim(aim_l, BO + Vector((0, 0, 1)))
    box('in_road', (80, 16, 0.2), (0, 0, -0.62), M['road'], root)
    # the driver behind a low cab panel at the front
    box('cab_low', (0.08, 0.9, 0.8), (2.95, 0.65, 0.85), M['inwall2'], shake, bevel=0.02)
    box('cab_glass', (0.03, 0.9, 0.95), (2.95, 0.65, 1.78), M['shelterglass'], shake)
    cyl('cab_seat', 0.25, 0.42, (3.35, 0.65, 0.66), M['seat'], shake)
    I['driver'] = build_pawn('driver', M['pE'], h=0.78); I['driver']['root'].parent = shake; slim(I['driver']); pose_pawn(I['driver'], (3.35, 0.65, 0.89), 0.0)
    # outside the far windows: pavement, lamp posts and trees that slide past while driving (pose_bus_inside)
    box('in_pave', (80, 5, 0.3), (0, 4.2, -0.2), M['pave'], root)
    I['pass'] = []
    for i in range(6):
        I['pass'].append(cyl('in_lp%d' % i, 0.06, 4.6, (0, 3.4, 2.0), M['metal'], root, verts=10))
    for i in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.3); cr = bpy.context.object; cr.name = 'in_tree%d' % i; cr.parent = root
        cr.data.materials.append(M['tree']); cr.location = (0, 5.6, 3.2); I['pass'].append(cr)
    for i in range(5):
        I['pass'].append(box('in_bld%d' % i, (7.0, 3.0, 9.0), (0, 9.5, 4.0), random.choice(M['bld']), root))
    I['pass_off'] = [random.uniform(0, 1) for _ in I['pass']]
    return I
def pose_bus_inside(I, t, dist=0.0, moving=False):
    """dist = metres driven (the scenery slides by that much); a small engine shake when moving"""
    I['shake'].location = (0, 0, (0.003 * math.sin(t * 6.3) + 0.0015 * math.sin(t * 10.1)) if moving else 0.0)
    I['shake'].rotation_euler = (0.002 * math.sin(t * 1.9) if moving else 0.0, 0, 0)
    for i, o in enumerate(I['pass']):
        span = 48.0; o.location.x = 24.0 - ((dist + I['pass_off'][i] * span + (i % 6) * 8.0) % span)

# the dark stage: glowing figures in a grid (216 decisions, 63 cases, ...)
DIM = (0.08, 0.1, 0.15, 0.0); LIT = (1.0, 0.66, 0.06, 1.0); HELD = (0.5, 0.12, 0.08, 0.28); GRNC = (0.12, 0.95, 0.42, 1.5)
def eio5(u):
    """smootherstep: zero speed AND zero acceleration at both ends (camera zooms that start and stop without a kick)"""
    u = clamp(u); return u * u * u * (u * (6 * u - 15) + 10)
def mix4(a, b, u): return tuple(lerp(a[i], b[i], u) for i in range(4))
def token_mesh():
    cyl('tk_body', 0.34, 0.98, (0, 0, 0.49), M['token'], r2=0.15, verts=20); b = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=9, radius=0.245); hd = bpy.context.object; smooth(hd); hd.data.materials.append(M['token']); hd.location = (0, 0, 1.16)
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); hd.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.join()
    for v in b.data.vertices: v.co.z += 0.49
    b.location = (0, 0, -80)
    return b
def set_stage(fields):
    """fields: {name: (cols, rows, n, offset Vector, spacing)}; one shared floor, top light and warm rim"""
    G = {}
    box('cr_floor', (220, 220, 0.2), (CO.x, CO.y + 30, -0.1), M['crowdfloor'])
    base = token_mesh()
    for name, (cols, rows, n, off, sp) in fields.items():
        F = {'tok': {}, 'cols': cols, 'rows': rows, 'o': CO + Vector(off), 'sp': sp}
        k = 0
        for j in range(rows):
            for i in range(cols):
                if k >= n: break
                p = F['o'] + Vector(((i - (cols - 1) / 2) * sp, j * sp, 0))
                o = dup(base, (p.x + random.uniform(-0.08, 0.08), p.y + random.uniform(-0.08, 0.08), 0), rot=(0, 0, random.random() * 6.28))
                o.color = DIM; F['tok'][(i, j)] = o; k += 1
        G[name] = F
    light('cr_top', 'AREA', (CO.x, CO.y + 9, 14), 2600, (0.5, 0.65, 1.0), size=26, shadow=True)
    G['rim'] = light('cr_rim', 'SPOT', (CO.x - 12, CO.y + 28, 9), 30000, (1.0, 0.72, 0.4), spot_size=1.3, spot_blend=0.8); kit.aim(G['rim'], (CO.x, CO.y + 9, 0))
    G['flash'] = light('cr_flash', 'AREA', (CO.x, CO.y - 4, 6), 0, (1.0, 0.8, 0.5), size=10, shadow=False); kit.aim(G['flash'], (CO.x, CO.y + 6, 0))
    return G
def light_wave(F, t0, dur, keys=None, seed=1, power=0.9):
    """lighting order: a wave from the front-left corner; returns {key: time}"""
    rnd = random.Random(seed); keys = keys or list(F['tok'])
    org = F['o'] + Vector((-(F['cols'] - 1) / 2 * F['sp'], 0, 0))
    def dist(k): return (F['tok'][k].location - org).length + rnd.uniform(-1.2, 1.2)
    order = sorted(keys, key=dist)
    return {k: t0 + dur * (n / max(1, len(order) - 1)) ** power for n, k in enumerate(order)}
def pose_field(F, t, lit, verdict_t=None, winners=(), win_col=GRNC, lose_col=HELD, hide_after=None):
    """lit: {key: time it lights}; at verdict_t the winners go green and jump, the rest dim to red"""
    for k, o in F['tok'].items():
        tl = lit.get(k); col = DIM; z = 0.0; s = 1.0
        if tl is not None:
            u = rm(t, tl, tl + 0.22)
            col = mix4(DIM, LIT, eo(u)); z = hop(rm(t, tl, tl + 0.38), 0.32)
            if 0 < u < 1: col = (col[0], col[1], col[2], col[3] + 1.6 * math.sin(u * math.pi))
            if verdict_t is not None and t >= verdict_t:
                v = eo(rm(t, verdict_t, verdict_t + 0.45))
                if k in winners: col = mix4(LIT, win_col, v); z = hop(rm(t, verdict_t, verdict_t + 0.55), 0.9) + 0.25 * eo(rm(t, verdict_t + 0.55, verdict_t + 1.0)); s = 1 + 0.25 * v
                else: col = mix4(LIT, lose_col, v)
        o.color = col; o.location.z = z; o.scale = (s, s, s)

# the dark desk: a black table under a warm spot where slips land with a slam
def set_desk():
    D = {}
    M['desk'] = mat('desk', (0.02, 0.022, 0.026), 0.42)
    box('dk_top', (40, 40, 0.2), (DO.x, DO.y, -0.1), M['desk'])
    D['key'] = light('dk_key', 'SPOT', (DO.x + 0.6, DO.y - 1.2, 4.5), 900, (1.0, 0.86, 0.66), spot_size=0.9, spot_blend=0.7, shadow_soft_size=0.5); kit.aim(D['key'], DO)
    D['red'] = light('dk_red', 'AREA', (DO.x - 2.0, DO.y + 1.5, 2.0), 0, (1.0, 0.25, 0.18), size=3, shadow=False); kit.aim(D['red'], DO)
    D['rim'] = light('dk_rim', 'AREA', (DO.x, DO.y + 4, 1.4), 160, (0.5, 0.65, 1.0), size=6, shadow=False); kit.aim(D['rim'], DO)
    return D
def slip(name, key='slip', parent=None, w=0.6, h=0.84):
    """a paper slip with an image on top (thin solid card under it)"""
    o = img_plane(name, w, h, key, parent, strength=0.9)
    b = box(name + '_card', (w, h, 0.004), (0, 0, -0.0025), M['paper'], o)
    return o
def drop(t, t0, p_air, p_land, rot_air=(0.5, -0.3, 1.2), rot_land=(0, 0, 0.08), dur=0.32):
    """a slip falling onto the desk and landing on t0 + dur (the slam); returns (loc, rot, landed_u)"""
    u = rm(t, t0, t0 + dur); e = u * u   # falls, accelerating
    loc = Vector(p_air).lerp(Vector(p_land), e)
    bounce = 0.012 * math.exp(-(t - t0 - dur) * 9) * abs(math.sin((t - t0 - dur) * 14)) if t > t0 + dur else 0.0   # ~4 small bounces a second (faster aliased into jitter at 30 fps)
    loc.z += bounce
    rot = tuple(lerp(rot_air[i], rot_land[i], eo(u)) for i in range(3))
    return loc, rot, u

# ---------- base, layouts and the command line ----------
def base16(mblur=True, night=False):
    cam = build_base(mblur)
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = W16, H16
    if not night: daylight()
    return cam
def set_pane(layout):
    sc = bpy.context.scene; w, h = PANE[layout]; sc.render.resolution_x, sc.render.resolution_y = w, h

CLIP_OWNERS = {}    # mesh name -> figure name, filled by a film's real-people adapter so the clip check sees them
FRAME_CHECKS = []   # check mode: callables (rid, t) run after each posed frame (joint limits on the real people)
FIGURES = []        # the film's real people (human.build dicts): steady mode and the still-mode eye check read this

def settings_line(sc):
    """what this run will render with, as one dict (also printed as 'SETTINGS key=value ...'). A brief names the values
    it was checked with in LKIT_EXPECT ("kit=84ec324 alive=0 sub=2 device=OPTIX"); run_long stops with exit code 2
    before anything renders when one differs. Why: Reel 20's v6 ran 41 h because three of four speed settings were
    silently missing on its branch, and two Reels were checked with one finger setting and rendered with another."""
    import subprocess, hashlib
    S_ = {}
    try: S_['kit'] = subprocess.run(['git', '-C', _LK, 'rev-parse', '--short=7', 'HEAD'], capture_output=True, text=True, timeout=20).stdout.strip() or 'unknown'
    except Exception: S_['kit'] = 'unknown'
    try:
        import human
        S_['alive'] = '%g' % human.ALIVE; S_['pro'] = int(bool(getattr(human, 'PRO', False)))
        S_['cuffs'] = int(bool(getattr(human, 'CUFFS', False)))
        S_['grips'] = human.grips_id() if hasattr(human, 'grips_id') else '-'
        lp = human.lib_path(); h = hashlib.sha256()
        with open(lp, 'rb') as fh:
            for blk in iter(lambda: fh.read(1 << 22), b''): h.update(blk)
        S_['humans'] = h.hexdigest()[:8]
    except Exception: pass
    S_['sub'] = os.environ.get('SEQMB_SUB', '5'); S_['submax'] = os.environ.get('SEQMB_MAX', '24'); S_['px'] = os.environ.get('SEQMB_PX', '2.5')
    S_['subs'] = int(os.environ.get('LKIT_SUBS', '1') != '0')
    S_['pngcomp'] = os.environ.get('SEQMB_PNGCOMP', '-'); S_['once'] = os.environ.get('SEQMB_ONCE', '-') or '-'; S_['native'] = '1' if os.environ.get('SEQMB_NATIVE') else '0'
    lk = kit.LOG.get('look') or {}
    S_['device'] = lk.get('device', sc.render.engine); sp = lk.get('speed') or {}
    S_['lighttree'] = int(bool(sp.get('now_use_light_tree', -1))) if 'now_use_light_tree' in sp else '-'
    S_['denoise_gpu'] = int(bool(sp.get('now_denoising_use_gpu'))) if 'now_denoising_use_gpu' in sp else '-'
    S_['steady'] = _STEADY[0]        # which steady.json (humans/jitter.py), 0 = none
    S_['replay'] = int(bool(os.environ.get('LKIT_REPLAY')))
    S_['look'] = '%g' % K.get('look', 0); S_['cabin'] = '%g' % K.get('cabin', 1); S_['seats'] = '%g' % K.get('seats', 0)
    S_['pct'] = sc.render.resolution_percentage      # (the picture size is set per render id, so only the percentage here)
    try: S_['samples'] = sc.cycles.samples if sc.render.engine == 'CYCLES' else sc.eevee.taa_render_samples
    except Exception: pass
    return S_

def _expect(S_):
    """LKIT_EXPECT against the settings line: list of 'key: expected X, this run has Y'"""
    bad = []
    for kv in os.environ.get('LKIT_EXPECT', '').split():
        if '=' not in kv: continue
        k, v = kv.split('=', 1); have = str(S_.get(k, 'missing'))
        if not (have == v or (k in ('kit', 'humans') and have.startswith(v))): bad.append('%s: the brief says %s, this run has %s' % (k, v, have))
    return bad

def settled(pose):
    """the video's pose function, called TWICE where nothing before it can be trusted: the first frame of a process, another
    render id, a jump of more than 0.1 s (SEQ_STEP and going back to a frame's first sub-frame are no jumps). People, readers and props are parked far below until they are posed, and code
    that reads matrix_world still finds them there in the first pose (Danish long video, 23 Dec 2026: her head hung 43 degrees
    down in that one frame, a twitch at the start of every shot, since the PC starts one process per shot). Neighbouring
    frames are posed once, as before. What the first of the two raises (a check inside the pose function) is not the
    frame's own state, so only the second one counts."""
    last = {'id': None, 'f': None}
    def pose2(scene, *a):
        f = scene.frame_current_final; rid = CUR.get('id')
        if last['f'] is None or last['id'] != rid or abs(f - last['f']) > 0.1 * FPS:
            try: pose(scene, *a)
            except Exception: pass
            bpy.context.view_layer.update()
        last['id'], last['f'] = rid, f
        return pose(scene, *a)
    return pose2


_STEADY = ['0']
def steadied(pose, workdir):
    """what humans/jitter.py repaired (steady.json beside shots.py) is put on after the video's own pose function. No file, no change"""
    here = next((d for d in (workdir, os.getcwd()) if os.path.exists(os.path.join(d, 'steady.json'))), None); _STEADY[0] = '0'
    if here is None or os.environ.get('LKIT_STEADY') == '0': return pose
    import hashlib; sys.path.insert(0, os.path.join(_LK, '..', 'humans')); import jitter
    _STEADY[0] = hashlib.sha256(open(os.path.join(here, 'steady.json'), 'rb').read()).hexdigest()[:6]
    return jitter.steady(pose, here, lambda: CUR.get('id'))

def run_long(build, pose, renders, workdir):
    """renders: {render_id: (shot_id, pane_layout)} (a tri shot has three render ids, e.g. tri1.bus/.train/.metro).
    blender -b --python shots.py -- still <res%> <samples> <render_id>@<t> ...     test stills -> frames/<id>@<t>.jpg
    blender -b --python shots.py -- anim <res%> <samples> <render_id> ...         -> out/<id>.mp4 (frames of its shot)
    blender -b --python shots.py -- seq <res%> <samples> <render_id>|all ...      -> out/<id>/<frame>.jpg (crash-safe, resumes)
    blender -b --python shots.py -- seqmb <res%> <samples> <render_id>|all ...    -> like seq, with motion blur (5 renders per frame)
    blender -b --python shots.py -- spans                                          prints 'SPAN <id> <first frame> <end frame>'
    blender -b --python shots.py -- check 10 1 all                                 poses every 2nd frame, lists errors
    blender -b --python shots.py -- list                                           prints the render ids
    blender -b --python shots.py -- sentinel <res%> <samples> <render_id>|all ...  first, middle and last frame of each id
                                                                                   through seqmb (real final frames, kept),
                                                                                   then seconds per frame and an ETA per id
    blender -b --python shots.py -- steady 10 1 <render_id>|all                    poses EVERY frame, finger steadiness of
                                                                                   lkit.FIGURES (checks.Steady); exit 1 on a hit
    blender -b --python shots.py -- framecheck 10 1 <render_id>|all                frame-to-frame scene check (framecheck.py)
    blender -b --python shots.py -- bake 10 1 <render_id>|all                      solve every frame once, store it in bake/
    blender -b --python shots.py -- bakecheck 25 8 <render_id>|all                 replayed against solved, state and picture
    LKIT_REPLAY=1 with any mode but bake: frames come from bake/ and the people are not solved again (bake.py).
    A run that fails prints its traceback and exits 1 (it used to exit 0 with the error only in the log file).
    env: LKIT_EXPECT="kit=<sha> alive=0 sub=2 device=OPTIX ..." stops with exit 2 when the run's settings differ;
         SEQMB_SUB / SEQMB_MAX / SEQMB_PX / SEQMB_PNGCOMP / SEQMB_ONCE=rid:frame,... / SEQMB_PLAN=1 (count sub-frames only);
         LKIT_SUBS=0 (count them the old way, from the boxes alone: not for a final);
         SEQMB_NATIVE=1 with LKIT_REPLAY=1: one render per frame with Cycles' own motion blur (a trial, see RUNNER.md);
         CHECK_T0 / CHECK_T1 (seconds) and CHECK_STEP for the check mode; CLIP_OUT for the clip mode's file;
         LKIT_OUTDIR (frame folder, default out), LKIT_TAG (suffix on the log and progress files), SEQ_STEP (seq: every Nth frame).
    flags: nomb (no motion blur), noglare. build(ids, mblur) builds only what those renders need."""
    OUTD = os.environ.get('LKIT_OUTDIR', 'out'); TAG_ = os.environ.get('LKIT_TAG', '')   # preview.py: its own frame folder and one log per worker
    argv = kit.argv; mode = argv[0]; mblur = True; glare = True
    for a in list(argv):
        if a == 'nomb': mblur = False; argv.remove(a)
        if a == 'noglare': glare = False; argv.remove(a)
    LOG = kit.LOG
    os.makedirs(workdir + '/out', exist_ok=True); os.makedirs(workdir + '/frames', exist_ok=True)
    try:
        if mode == 'list':
            print('\n'.join(renders)); return
        if mode == 'spans':      # render id, first frame, end frame (exclusive): lets a driver check finished files
            for rid, (sid, lay) in renders.items():
                a, b = shot(sid); print('SPAN', rid, int(round(a * FPS)), int(round(b * FPS)))
            return
        sc = bpy.context.scene
        items = argv[3:]
        ids = [x.split('@')[0] for x in items]
        if mode in ('anim', 'check', 'seq', 'seqmb', 'sentinel', 'steady', 'motion', 'framecheck', 'clip', 'bake', 'bakecheck') and items == ['all']: ids = list(renders)
        # LKIT_REPLAY=1: the people are not solved again; every frame is put back from <workdir>/bake/ (see bake.py).
        # The scene must be the one the bake saw, so the ids the bake built are built here too.
        REPLAY = bool(os.environ.get('LKIT_REPLAY')) and mode not in ('bake',); build_ids = sorted(set(ids))
        if REPLAY or mode == 'bakecheck':
            sys.path.insert(0, _LK); import bake as BK
            bm = BK.Replay.meta(workdir); build_ids = bm['ids']; LOG['baked_with'] = bm.get('settings')
            if REPLAY: steadied(pose, workdir)
            if REPLAY and (bm.get('settings') or {}).get('steady', '0') != _STEADY[0]: raise RuntimeError('the bake holds steady=%s, the video has steady=%s now (humans/jitter.py): bake again' % ((bm.get('settings') or {}).get('steady', '0'), _STEADY[0]))
            print('BAKED WITH ' + ' '.join('%s=%s' % kv for kv in (bm.get('settings') or {}).items()))
        t0 = time.time(); build(build_ids, mblur); LOG['build_s'] = round(time.time() - t0, 2); LOG['objects'] = len(bpy.data.objects)
        LOG['preloaded'] = preload()
        sc.render.use_lock_interface = True
        try: SH_ = sc.render.motion_blur_shutter
        except Exception: SH_ = 0.35
        pose = steadied(settled(pose), workdir)
        solve = pose
        bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
        sc.render.resolution_percentage = int(argv[1]); sc.eevee.taa_render_samples = int(argv[2])
        if glare: kit.setup_glare()
        CUR['id'] = None
        LOG['settings'] = settings_line(sc)
        print('SETTINGS ' + ' '.join('%s=%s' % kv for kv in LOG['settings'].items()))
        bad = _expect(LOG['settings'])
        if bad:
            LOG['EXPECT'] = bad; print('SETTINGS DIFFER FROM THE BRIEF (nothing rendered):'); print('\n'.join('  ' + b for b in bad))
            json.dump(LOG, open(workdir + '/log_%s%s.json' % (mode, TAG_), 'w'), indent=1); sys.exit(2)
        if REPLAY and mode != 'bakecheck':      # from here on "pose" puts a stored frame back (same point of the setup as the baker's first look)
            bpy.context.view_layer.update(); RP = BK.Replay(workdir, CUR, SH_, strict=mode != 'still'); RP.solver = solve; pose = RP
            bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
        if mode == 'bake':        # solve every frame once (at the frame and at the end of its shutter) and store it: bake.py
            bpy.app.handlers.frame_change_pre.clear(); bpy.context.view_layer.update()
            sys.path.insert(0, _LK); import bake as BK
            BKR = BK.Baker(workdir, {'ids': sorted(set(ids)), 'settings': LOG['settings'], 'sh': SH_, 'fps': FPS}); LOG['bake'] = {}
            for rid in ids:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay); a, b = shot(sid); t1 = time.time()
                a = max(a, float(os.environ.get('CHECK_T0', a))); b = min(b, float(os.environ.get('CHECK_T1', b)))
                for f in range(int(round(a * FPS)), int(round(b * FPS))):
                    for end, sub in ((0, 0.0), (1, SH_)):
                        bpy.app.handlers.frame_change_pre.append(pose); sc.frame_set(f, subframe=sub); bpy.app.handlers.frame_change_pre.clear()
                        BKR.add(f, end)
                LOG['bake'][rid] = dict(BKR.save(rid), s=round(time.time() - t1, 1)); print('BAKE', rid, LOG['bake'][rid])
                json.dump(LOG, open(workdir + '/progress%s.json' % TAG_, 'w'), indent=1)
        if mode == 'bakecheck':   # is a replayed frame the solved frame? first, middle and last baked frame of each id:
            # the scene state compared number by number, and the two pictures compared (the net for anything a pose
            # function touches that a snapshot does not hold). The same pose solved twice differs a little by itself.
            bpy.app.handlers.frame_change_pre.clear(); bpy.context.view_layer.update(); import numpy as np
            RP = BK.Replay(workdir, CUR, SH_); LOG['bakecheck'] = {}; fails = []
            sc.render.image_settings.file_format = 'PNG'; os.makedirs(workdir + '/bake/check', exist_ok=True)
            MEAN = float(os.environ.get('BAKECHECK_MEAN', '0.6')); PCT = float(os.environ.get('BAKECHECK_PCT', '4.0'))
            def shot_of(fn, f, tag):
                bpy.app.handlers.frame_change_pre.append(fn); sc.frame_set(f); bpy.app.handlers.frame_change_pre.clear(); bpy.context.view_layer.update()
                v = RP.S.num(); sc.render.filepath = workdir + '/bake/check/%s_%05d_%s.png' % (CUR['id'], f, tag); bpy.ops.render.render(write_still=True)
                im = bpy.data.images.load(sc.render.filepath, check_existing=False); px = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(px)
                bpy.data.images.remove(im); return v, px.reshape(-1, 4)[:, :3] * 255.0
            for rid in ids:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay); fr = sorted(RP.load(rid)['frames'])
                for f in sorted({fr[0], fr[len(fr) // 2], fr[-1]}):
                    vr, pr = shot_of(RP, f, 'replay'); vs, ps = shot_of(solve, f, 'solve'); RP.dirty = True
                    kinds, worst = BK.compare(RP.S, vr, vs); d = np.abs(pr - ps)
                    r = {'state_max': kinds, 'worst': worst, 'px_mean': round(float(d.mean()), 3), 'px_pct_over_4': round(float((d.max(axis=1) > 4).mean() * 100), 2)}
                    r['ok'] = r['px_mean'] <= MEAN and r['px_pct_over_4'] <= PCT; LOG['bakecheck']['%s:%d' % (rid, f)] = r
                    print('BAKECHECK', rid, f, 'OK' if r['ok'] else 'DIFFERS', 'picture mean %.3f of 255, %.2f %% of pixels over 4' % (r['px_mean'], r['px_pct_over_4']), '| state', kinds, worst[:2])
                    if not r['ok']: fails.append('%s:%d' % (rid, f))
            if fails: LOG['FAIL'] = 'bakecheck: replay differs from the solver at ' + ', '.join(fails)
        if mode == 'check':       # dry run: pose every 2nd frame of every render id, list the errors (no rendering)
            bpy.app.handlers.frame_change_pre.clear()
            errs = {}; ids_c = items if items and items != ['all'] else list(renders)
            for rid in ids_c:
                sid, lay = renders[rid]; CUR['id'] = rid; a, b = shot(sid)
                a = max(a, float(os.environ.get('CHECK_T0', a))); b = min(b, float(os.environ.get('CHECK_T1', b)))   # debug: part of a shot
                for f in range(int(round(a * FPS)), int(round(b * FPS)), int(os.environ.get('CHECK_STEP', '2'))):
                    sc.frame_set(f)
                    try:
                        pose(sc)
                        for fc in FRAME_CHECKS: fc(rid, f / FPS)
                    except Exception:
                        e = traceback.format_exc().strip().splitlines(); k = e[-1] + ' @ ' + [x for x in e if 'line' in x][-1].strip()
                        errs.setdefault(k, []).append('%s@%.2f' % (rid, f / FPS))
            LOG['check'] = {k: [len(v)] + v[:3] for k, v in errs.items()}
            print('CHECK', len(errs), 'distinct errors')
        if mode == 'steady':      # dry run of EVERY frame: do the fingers of lkit.FIGURES jump from one frame to the next?
            bpy.app.handlers.frame_change_pre.clear()
            sys.path.insert(0, os.path.join(_LK, '..', 'humans')); import checks
            ids_s = items if items and items != ['all'] else list(renders); tot = 0; LOG['steady'] = {}; cuffs = {}
            for rid in ids_s:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay); a, b = shot(sid); st = checks.Steady(fps=FPS)
                a = max(a, float(os.environ.get('CHECK_T0', a))); b = min(b, float(os.environ.get('CHECK_T1', b)))
                for f in range(int(round(a * FPS)), int(round(b * FPS))):
                    sc.frame_set(f); pose(sc); bpy.context.view_layer.update()
                    for P_ in FIGURES:
                        if not P_['root'].hide_render and P_['root'].matrix_world.translation.z > -20:
                            st.add(P_, f)
                            # skin shown again inside the cuffs (human.CUFFS) must stay under the cloth: every 6th frame
                            if P_.get('cuff_skin') and f % 6 == 0:
                                n_, seen_ = checks.cuff_poke(P_, cam=sc.camera, scene=sc)
                                if n_: LOG.setdefault('cuffs_touch', {}).setdefault('%s %s' % (rid, P_['root'].name), []).append([f, n_])
                                if seen_ >= 3: cuffs.setdefault('%s %s' % (rid, P_['root'].name), []).append([f, seen_])      # 1 or 2 points are a pinprick
                                elif seen_: LOG.setdefault('cuffs_pin', {}).setdefault('%s %s' % (rid, P_['root'].name), []).append([f, seen_])
                r = st.report(); tot += r['hits']
                LOG['steady'][rid] = {'hits': r['hits'], 'flips': r['flips'], 'frames': r['frames'], 'worst': r['worst'], 'max_mm': {'%s.%s' % k: v for k, v in r['max_mm'].items()}}
                print('STEADY', rid, 'frames', r['frames'], 'hits', r['hits'], 'worst', r['worst'][:3])
            print('STEADY total hits', tot, 'figures', len(FIGURES))
            if not FIGURES: raise RuntimeError('steady: lkit.FIGURES is empty (append each human.build() figure to it)')
            if tot: LOG['FAIL'] = 'steady: %d finger jumps' % tot
            if cuffs:
                LOG['cuffs'] = cuffs; print('CUFFS skin through a sleeve:', {k: [len(v), v[0]] for k, v in cuffs.items()})
                LOG['FAIL'] = (LOG.get('FAIL', '') + '; ' if LOG.get('FAIL') else '') + 'cuffs: forearm skin through a sleeve in %d figure-shots' % len(cuffs)
            elif any(P_.get('cuff_skin') for P_ in FIGURES): print('CUFFS clean: no forearm skin shows through a sleeve (pressed against a cuff inside the sleeve, out of sight, in frames: %s; one or two points in view: %s)' % ({k: len(v) for k, v in LOG.get('cuffs_touch', {}).items()}, LOG.get('cuffs_pin', 'none')))
        if mode == 'motion':      # dry run of every frame: camera path + screen positions of every visible root/hand/phone/head
            from bpy_extras.object_utils import world_to_camera_view
            bpy.app.handlers.frame_change_pre.clear()
            ids_m = items if items and items != ['all'] else list(renders)
            os.makedirs(workdir + '/motion', exist_ok=True)
            cand = [o for o in bpy.data.objects if o.type in ('MESH', 'EMPTY') and (o.parent is None or any(k in o.name for k in ('_hand', '_ph', '_head', '_body', 'card')))]
            cam = sc.camera
            for rid in ids_m:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay); a, b = shot(sid)
                W, H = sc.render.resolution_x, sc.render.resolution_y
                rec = {'fr': [], 'cam': [], 'obj': {}}
                f0, f1 = int(round(a * FPS)), int(round(b * FPS))
                for i, f in enumerate(range(f0, f1)):
                    sc.frame_set(f)
                    try: pose(sc)
                    except Exception: rec.setdefault('err', []).append(f)
                    bpy.context.view_layer.update()
                    mw = cam.matrix_world; fw = mw.to_quaternion() @ Vector((0, 0, -1))
                    rec['fr'].append(f); rec["cam"].append([round(v, 7) for v in (*mw.translation, *fw, cam.data.lens)])
                    for o in cand:
                        wp = o.matrix_world.translation
                        if wp.z < -20 or o.hide_render: continue
                        sv = world_to_camera_view(sc, cam, wp)
                        if sv.z <= 0 or not (-0.2 < sv.x < 1.2 and -0.2 < sv.y < 1.2): continue
                        rec['obj'].setdefault(o.name, {})[i] = [round(sv.x * W, 2), round(sv.y * H, 2), round(sv.z, 3), round(wp.z, 4)]
                rec['W'] = W; rec['H'] = H
                json.dump(rec, open(workdir + '/motion/%s.json' % rid, 'w'))
                print('MOTION', rid, f1 - f0)
        if mode == 'clip':        # dry run: do people (body, head, arm, hand, fingers) pass through solid things?
            # Every 2nd frame of each render id: each visible figure part against every other visible mesh whose box
            # touches it (BVH triangle overlap), the hand parts against their own phone, and the camera inside a mesh.
            from mathutils.bvhtree import BVHTree
            from bpy_extras.object_utils import world_to_camera_view
            bpy.app.handlers.frame_change_pre.clear()
            ids_c = items if items and items != ['all'] else list(renders)
            names = {o.name for o in bpy.data.objects}
            roots = [o for o in bpy.data.objects if o.type == 'EMPTY' and (o.name + '_b') in names]
            def top(o):
                while o.parent is not None and o not in roots: o = o.parent
                return o if o in roots else None
            owner = {}
            for o in bpy.data.objects:
                if o.type == 'MESH':
                    r = top(o)
                    if r is not None: owner[o.name] = r.name
            owner.update(CLIP_OWNERS)      # real people (MakeHuman figures): every mesh of a figure -> its figure
            GROUND = ('floor', 'road', 'pave', 'kerb', 'plat', 'ground', 'grass', 'cr_', 'in_road', 'tk_', 'step', 'skirt', 'st_tact', 'st_edge', 'h_edge')
            HANDS = ('_hand', '_fng', '_thb')
            cam = sc.camera; dg = bpy.context.evaluated_depsgraph_get()
            def wbox(o):
                cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
                return Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))), Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
            def hit(a, b):
                return all(a[0][i] <= b[1][i] and b[0][i] <= a[1][i] for i in range(3))
            def bvh(o):
                ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
                t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons], epsilon=0.0)
                ev.to_mesh_clear(); return t
            res = {}
            for rid in ids_c:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay); a, b = shot(sid)
                f0, f1 = int(round(a * FPS)), int(round(b * FPS))
                for f in range(f0, f1, 2):
                    sc.frame_set(f)
                    try: pose(sc)
                    except Exception: continue
                    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
                    vis = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.visible_camera and o.matrix_world.translation.z > -20 and max(o.scale) > 1e-3]
                    boxes = {o.name: wbox(o) for o in vis}
                    def onscreen(o):      # any part of its box in the picture. A person's own origin is at the feet, so testing only that skipped everyone in a close-up (Reel 22, 23 Dec 2026)
                        lo, hi = boxes[o.name]
                        for i in range(5):
                            for x in (0.0, 0.5, 1.0):
                                for y in (0.0, 0.5, 1.0):
                                    v = world_to_camera_view(sc, cam, Vector((lo.x + (hi.x - lo.x) * x, lo.y + (hi.y - lo.y) * y, lo.z + (hi.z - lo.z) * i / 4)))
                                    if v.z > 0 and -0.15 < v.x < 1.15 and -0.15 < v.y < 1.15: return True
                        return False
                    actors = [o for o in vis if o.name in owner and onscreen(o)]
                    if not actors: continue
                    cache = {}
                    def T(o):
                        if o.name not in cache: cache[o.name] = bvh(o)
                        return cache[o.name]
                    for ac in actors:
                        ow = owner[ac.name]; ba = boxes[ac.name]
                        for so in vis:
                            if so is ac: continue
                            so_ow = owner.get(so.name)
                            if so_ow == ow:
                                # own parts: only the hand against its own phone body
                                own = ac.name.endswith(HANDS) or '_fng' in ac.name or ac.name.endswith('_fore') or ac.name.startswith('pw_head') or ac.name.endswith('.body')   # .body = a real person's skin (pipeline3d/humans)
                                if not own or 'ph_body' not in so.name: continue
                            elif any(g in so.name for g in GROUND): continue
                            if not hit(ba, boxes[so.name]): continue
                            if T(ac).overlap(T(so)):
                                k = (rid, ac.name, so.name); res.setdefault(k, []).append(f)
                    # the camera inside a solid (a wall, a head, a pole)
                    cp = cam.matrix_world.translation
                    for so in vis:
                        bb = boxes[so.name]
                        if all(bb[0][i] - 0.02 <= cp[i] <= bb[1][i] + 0.02 for i in range(3)):
                            loc_, nrm, idx, dist = T(so).find_nearest(cp)
                            if loc_ is not None and (dist < 0.03 or nrm.dot(cp - loc_) < 0):
                                res.setdefault((rid, 'CAMERA', so.name), []).append(f)
                print('CLIP', rid, sum(1 for k in res if k[0] == rid))
            out = []
            for (rid, an, sn), fr in sorted(res.items(), key=lambda kv: -len(kv[1])):
                out.append({'rid': rid, 'a': an, 'b': sn, 'n': len(fr), 't0': round(fr[0] / FPS, 2), 't1': round(fr[-1] / FPS, 2), 'frames': fr[:60]})
            json.dump(out, open(os.environ.get('CLIP_OUT', workdir + '/clip.json'), 'w'), indent=0)
            LOG['clip'] = len(out)
        if mode == 'framecheck':  # dry run of every frame, compared with the frame before (see framecheck.py)
            bpy.app.handlers.frame_change_pre.clear()
            sys.path.insert(0, _LK); import framecheck
            LOG['framecheck'] = framecheck.run(sc, renders, shot, set_pane, pose, CUR, FPS, ids, workdir)
        if mode == 'still':
            sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
            LOG['stills'] = {}
            for it in items:
                rid, ts = it.split('@'); CUR['id'] = rid; set_pane(renders[rid][1])
                f = int(round(float(ts) * FPS)); sc.frame_set(f)          # pose() runs here, on the main thread
                sc.render.filepath = workdir + '/frames/%s@%s.jpg' % (rid, ts)
                bpy.app.handlers.frame_change_pre.remove(pose)               # no python while the render runs
                t1 = time.time(); bpy.ops.render.render(write_still=True); LOG['stills'][it] = round(time.time() - t1, 2)
                bpy.app.handlers.frame_change_pre.append(pose)
                if FIGURES and sc.render.engine == 'CYCLES':      # are the eyes lit, is the close-up lens right? (humans/checks.py)
                    try:
                        sys.path.insert(0, os.path.join(_LK, '..', 'humans')); import checks
                        for P_ in FIGURES:
                            if P_['root'].hide_render or P_['root'].matrix_world.translation.z < -20: continue
                            e = checks.eye_lum(P_, sc.camera, sc.render.filepath); ln = checks.face_lens(P_, sc.camera)
                            if not checks.eye_material(P_): e['ok'] = False; e['material'] = False
                            if e['seen'] or not ln['ok'] or not e['ok']:
                                LOG.setdefault('faces', {}).setdefault(it, {})[P_['root'].name] = {'eye_ratio': e['ratio'], 'eye_ok': e['ok'], 'lens_ok': ln['ok'], 'lens': ln['lens'], 'head_share': ln['share'], 'above_deg': ln['above_deg'], 'away': ln['away']}
                                print('FACE', it, P_['root'].name, 'eyes', 'OK' if e['ok'] else 'BLACK', e['ratio'], '| lens', 'BACK TO THE LENS' if ln['away'] else 'OK' if ln['ok'] else 'WIDE OR FROM ABOVE', ln['lens'], ln['share'], ln['above_deg'])
                    except Exception: LOG.setdefault('faces_err', []).append(traceback.format_exc().strip().splitlines()[-1])
        elif mode == 'seq':        # crash-safe animation: every frame posed on the main thread, rendered with no python
            # running, written as out/<render id>/<frame>.jpg; frames already on disk are skipped (a stopped run resumes)
            sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
            try: sc.render.use_motion_blur = False       # the blur steps would not be posed (handler detached)
            except Exception: pass
            try: sc.eevee.use_motion_blur = False
            except Exception: pass
            LOG['shots'] = {}
            for rid in ids:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay)
                a, b = shot(sid); d = workdir + '/' + OUTD + '/' + rid; os.makedirs(d, exist_ok=True)
                f0, f1 = int(round(a * FPS)), int(round(b * FPS))
                t1 = time.time(); n = 0
                for f in range(f0, f1, max(1, int(os.environ.get('SEQ_STEP', '1')))):      # SEQ_STEP=2: every second frame (preview.py holds each one twice)
                    fp = d + '/%05d.jpg' % f
                    if os.path.exists(fp) and os.path.getsize(fp) > 0: continue
                    bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
                    sc.frame_set(f)
                    bpy.app.handlers.frame_change_pre.clear()
                    sc.render.filepath = fp; bpy.ops.render.render(write_still=True); n += 1
                LOG['shots'][rid] = [f1 - f0, n, round(time.time() - t1, 1)]
                json.dump(LOG, open(workdir + '/progress%s.json' % TAG_, 'w'), indent=1)
        elif mode in ('seqmb', 'sentinel'):      # crash-safe animation WITH motion blur: like seq (posed on the main thread, no python
            # while rendering, resumable per frame), but each frame is the average of SUB renders spread over the same
            # shutter the anim mode uses (0.35 of a frame, opening on the frame), so it matches the blurred anim shots
            import numpy as np
            # SUB is adaptive: enough renders that the copies sit at most PXS pixels apart for whatever moves fastest
            # on screen in that frame (5 fixed renders left visible stepped copies on the fast bus and train shots)
            SUB = max(2, int(os.environ.get('SEQMB_SUB', '5'))); SUBMAX = max(SUB, int(os.environ.get('SEQMB_MAX', '24')))
            PXS = float(os.environ.get('SEQMB_PX', '2.5')); sh = 0.35
            # what the picture shows decides the number of steps (blursteps.py, 25 Dec 2026). A video that turns it off says so here
            STEPS = os.environ.get('LKIT_SUBS', '1') != '0'
            print('SUBS on: rays, joints and moving objects count for the motion blur' if STEPS else 'SUBS OFF (LKIT_SUBS=0): fast props, people and dives may show double edges', flush=True)
            from bpy_extras.object_utils import world_to_camera_view
            def screen_pts():
                cam_ = sc.camera; W = sc.render.resolution_x * sc.render.resolution_percentage / 100.0
                Hh = sc.render.resolution_y * sc.render.resolution_percentage / 100.0; pts = {}
                for o in bpy.data.objects:
                    if o.type != 'MESH' or o.hide_render or max(o.scale) < 1e-3 or o.matrix_world.translation.z < -20: continue
                    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
                    for i, c in enumerate((sum(cs, Vector()) / 8.0, cs[0], cs[6])):
                        v = world_to_camera_view(sc, cam_, c)
                        if v.z > 0.3 and -0.1 < v.x < 1.1 and -0.1 < v.y < 1.1: pts[(o.name, i)] = (v.x * W, v.y * Hh)
                return pts
            def need_sub(f):
                bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
                sc.frame_set(f, subframe=0.0); p0 = screen_pts(); m0 = sc.camera.matrix_world.copy(); b0 = blursteps.start(sc) if STEPS else None
                sc.frame_set(f, subframe=sh); p1 = screen_pts(); m1 = sc.camera.matrix_world.copy(); dm, by = blursteps.moved(sc, b0) if STEPS else (0.0, '')
                bpy.app.handlers.frame_change_pre.clear()
                # a camera cut inside the shutter (an in-shot cut): blending would mix two angles in one frame, so
                # render this frame once, at the frame itself
                ang = lambda a, b: a.to_quaternion().rotation_difference(b.to_quaternion()).angle
                if (m1.translation - m0.translation).length > 0.4 or ang(m0, m1) > math.radians(3.0):
                    # a fast move (a whip) turns as much, but in even steps; a cut does it all in one. Until 23 Dec 2026 the
                    # fastest frames of every whip were taken for cuts and came out sharp between blurred ones (Reel 22, 3.47 s)
                    ms = [m0]
                    bpy.app.handlers.frame_change_pre.append(pose)
                    for k in range(1, 6): sc.frame_set(f, subframe=sh * k / 6.0); ms.append(sc.camera.matrix_world.copy())
                    bpy.app.handlers.frame_change_pre.clear(); ms.append(m1)
                    st = [((b_.translation - a_.translation).length / 0.4, ang(a_, b_) / math.radians(3.0)) for a_, b_ in zip(ms, ms[1:])]
                    if any(max(c) > 0.6 * max(sum(c), 1e-9) and sum(c) > 0.5 for c in zip(*st)): return 1, -1.0
                    if not any(k in p1 for k in p0): return SUBMAX, 0.0      # so fast that nothing stays in view: as many as allowed
                ds = sorted(((p1[k][0] - p0[k][0]) ** 2 + (p1[k][1] - p0[k][1]) ** 2) ** 0.5 for k in p0 if k in p1)
                d = ds[int(0.98 * (len(ds) - 1))] if ds else 0.0          # ignore the odd point right at the lens
                if dm > d: d = dm; LOG.setdefault('subs_by', {})['%s:%d' % (CUR['id'], f)] = by      # what blursteps.py saw and the boxes missed
                return int(min(SUBMAX, max(SUB, math.ceil(d / PXS) + 1))), d
            try: sh = sc.render.motion_blur_shutter
            except Exception: pass
            try: sc.render.use_motion_blur = False
            except Exception: pass
            try: sc.eevee.use_motion_blur = False
            except Exception: pass
            LOG['shots'] = {}; LOG['seqmb'] = [SUB, sh]
            # pro look (Cycles): the renders of one frame are averaged, so each gets its share of the samples (min 16)
            cyc0 = sc.cycles.samples if K.get('look', 0) >= 1 else None
            # SEQMB_ONCE=rid:frame,...  frames rendered once (no averaging): a screen swap inside the shutter is not a camera cut,
            # so need_sub() can't see it (caseC 2329 "Check ind" -> "Checket ind" blended in final 3 without it)
            ONCE = {tuple(x.split(':')) for x in os.environ.get('SEQMB_ONCE', '').split(',') if ':' in x}   # (the Danish long video passes caseC:2329)
            # sentinel: only the first, middle and last frame of each id. They are real final frames and stay in out/,
            # so the full seqmb run that follows skips them. A fault in a late shot shows in minutes, not after hours.
            SENT = mode == 'sentinel'; LOG['sentinel'] = {} if SENT else None
            # SEQMB_NATIVE=1 (with LKIT_REPLAY=1): one render per frame with Cycles' own motion blur instead of the
            # average of several. The replay stays attached as the frame handler, in a mode that only moves object
            # and bone transforms between the frame and its shutter end (bake.Replay.movers), so no material or
            # visibility changes while Cycles reads the scene. A frame with a camera cut inside the shutter, or one
            # named in SEQMB_ONCE, is rendered without blur, as before.
            NATIVE = bool(os.environ.get('SEQMB_NATIVE')); LOG['native'] = NATIVE
            if NATIVE and not REPLAY: raise RuntimeError('SEQMB_NATIVE=1 needs LKIT_REPLAY=1 and a bake (shots.py -- bake 10 1 all): the solver must not run while Cycles renders')
            def mblur(on):
                for own, nm, v in ((sc.render, 'use_motion_blur', on), (sc.render, 'motion_blur_shutter', sh), (sc.render, 'motion_blur_position', 'START'), (sc.cycles, 'motion_blur_position', 'START')):
                    try: setattr(own, nm, v)
                    except Exception: pass
            for rid in ids:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay)
                a, b = shot(sid); d = workdir + '/' + OUTD + '/' + rid; tmp = d + '/_sub'; os.makedirs(tmp, exist_ok=True)
                f0, f1 = int(round(a * FPS)), int(round(b * FPS))
                t1 = time.time(); n = 0
                pick = sorted({f0, (f0 + f1 - 1) // 2, f1 - 1}) if SENT else range(f0, f1)
                for f in pick:
                    fp = d + '/%05d.jpg' % f
                    if os.path.exists(fp) and os.path.getsize(fp) > 0: continue
                    acc = None; nsub, dpx = need_sub(f)
                    if (rid, str(f)) in ONCE: nsub, dpx = 1, -2.0
                    LOG.setdefault('subs', {})['%s:%d' % (rid, f)] = [nsub, round(dpx, 1)]
                    if os.environ.get('SEQMB_PLAN'): n += 1; continue    # plan only: log the sub-frame count per frame, render nothing
                    if NATIVE:
                        if cyc0: sc.cycles.samples = cyc0
                        bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
                        sc.frame_set(f, subframe=0.0)                 # the whole baked state of the frame, on the main thread
                        if nsub > 1: RP.motion = True; mblur(True)    # from here on the handler only moves transforms
                        else: bpy.app.handlers.frame_change_pre.clear()
                        sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95; sc.render.image_settings.color_mode = 'RGB'
                        sc.render.filepath = fp + '.part.jpg'
                        try: bpy.ops.render.render(write_still=True)
                        finally: RP.motion = False; bpy.app.handlers.frame_change_pre.clear(); mblur(False)
                        if SENT:
                            im = bpy.data.images.load(fp + '.part.jpg', check_existing=False); im.colorspace_settings.name = 'Non-Color'
                            px = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
                            mean = float(px.reshape(-1, 4)[:, :3].mean())
                            if mean < 0.012: LOG.setdefault('dark', []).append('%s:%d mean %.4f' % (rid, f, mean))
                        os.replace(fp + '.part.jpg', fp); n += 1
                        LOG['subs']['%s:%d' % (rid, f)] = ['native' if nsub > 1 else 1, round(dpx, 1), RP.held.get('%s:%d' % (rid, f), 0)]
                        continue
                    if cyc0: sc.cycles.samples = max(16, int(round(cyc0 / nsub)))
                    for k in range(nsub):
                        sub = sh * k / (nsub - 1) if nsub > 1 else 0.0
                        bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(pose)
                        sc.frame_set(f, subframe=sub)
                        bpy.app.handlers.frame_change_pre.clear()
                        sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'
                        if os.environ.get('SEQMB_PNGCOMP'): sc.render.image_settings.compression = int(os.environ['SEQMB_PNGCOMP'])   # speed pass (LOOK.md)
                        sp = tmp + '/%d.png' % k; sc.render.filepath = sp; bpy.ops.render.render(write_still=True)
                        im = bpy.data.images.load(sp, check_existing=False)
                        im.colorspace_settings.name = 'Non-Color'    # raw display values: no second view transform
                        px = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(px)
                        w, h = im.size; bpy.data.images.remove(im)
                        acc = px if acc is None else acc + px
                    acc /= nsub
                    out = bpy.data.images.new('mb_out', w, h, alpha=True, float_buffer=False)
                    out.colorspace_settings.name = 'Non-Color'
                    out.pixels.foreach_set(acc); out.filepath_raw = fp + '.part.jpg'; out.file_format = 'JPEG'
                    try: out.save(quality=95)
                    except TypeError: out.save()
                    bpy.data.images.remove(out)
                    os.replace(fp + '.part.jpg', fp); n += 1
                    if SENT:      # a black or empty frame is a fault whatever the shot
                        mean = float(acc.reshape(-1, 4)[:, :3].mean())
                        if mean < 0.012: LOG.setdefault('dark', []).append('%s:%d mean %.4f' % (rid, f, mean))
                LOG['shots'][rid] = [f1 - f0, n, round(time.time() - t1, 1)]
                if SENT and n:
                    spf = (time.time() - t1) / n; left = (f1 - f0) - len([1 for f in range(f0, f1) if os.path.exists(d + '/%05d.jpg' % f)])
                    LOG['sentinel'][rid] = {'s_per_frame': round(spf, 1), 'frames_left': left, 'eta_h': round(spf * left / 3600.0, 2)}
                    print('SENTINEL', rid, '%.1f s/frame' % spf, 'frames left', left, 'ETA %.2f h' % (spf * left / 3600.0))
                json.dump(LOG, open(workdir + '/progress%s.json' % TAG_, 'w'), indent=1)
            if SENT:
                print('SENTINEL total ETA %.2f h' % sum(v['eta_h'] for v in LOG['sentinel'].values()), '| dark frames:', LOG.get('dark', 'none'))
                if LOG.get('dark'): LOG['FAIL'] = 'sentinel: dark frames ' + ', '.join(LOG['dark'])
        elif mode == 'anim':
            try: sc.render.image_settings.media_type = 'VIDEO'
            except Exception as e: LOG['media_err'] = str(e)
            sc.render.image_settings.file_format = 'FFMPEG'
            ff = sc.render.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'PERC_LOSSLESS'; ff.ffmpeg_preset = 'GOOD'; ff.gopsize = 12; ff.audio_codec = 'NONE'
            LOG['shots'] = {}
            for rid in ids:
                sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay)
                a, b = shot(sid)
                sc.frame_start, sc.frame_end = int(round(a * FPS)), int(round(b * FPS)) - 1
                sc.render.filepath = workdir + '/out/%s.mp4' % rid
                t1 = time.time(); bpy.ops.render.render(animation=True)
                LOG['shots'][rid] = [sc.frame_end - sc.frame_start + 1, round(time.time() - t1, 1)]
                json.dump(LOG, open(workdir + '/progress%s.json' % TAG_, 'w'), indent=1)
    except Exception:
        LOG['EXC'] = traceback.format_exc()
    json.dump(LOG, open(workdir + '/log_%s%s.json' % (mode, TAG_), 'w'), indent=1)
    if LOG.get('EXC') or LOG.get('FAIL'):
        # a failed run must not look like a finished one: say so, leave the reason where the status loop reads it, exit 1
        print('RUN FAILED (%s)' % mode); print(LOG.get('EXC') or LOG['FAIL'])
        try:
            pj = workdir + '/progress%s.json' % TAG_; pr = json.load(open(pj)) if os.path.isfile(pj) else {}
            pr['FAILED'] = (LOG.get('EXC') or LOG['FAIL']).strip().splitlines()[-1]; json.dump(pr, open(pj, 'w'), indent=1)
        except Exception: pass
        sys.exit(1)
CUR = {'id': None}     # the render id being rendered (pose() reads it to pick the camera of a tri pane)
