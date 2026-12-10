# reels/launch-02-laast-op/blender/shots.py: launch-day Reel "Låst op" (approved script v1, Mads 10 Dec 2026: "an actual
# launch video on the day, with a lock unlocking or smth"). Posts Sun 20 Dec 2026 19:00.
# A product shot on the same walnut desk as the showcase, at night: a phone lies screen up showing today's waitlist
# front page (dimmed: "Skriv mig op", "Åbner snart"). A brass padlock lies on it, its keyhole glowing warm right over
# the page's yellow button. On "Indtil i dag" the shackle springs open and the lock tumbles away; the page becomes the
# launch front page (site 48, "Tjek min sag gratis"), and the keyhole's glow stays where the yellow button now is.
# The lock is on THE SITE, never on the fine (no hint that a fine gets cancelled).
# ONE place, no cuts: one continuous camera, one eased move per beat. Remotion adds captions + the end card.
#   ~/bpyenv/bin/python shots.py -- still 40 16 lock@1.2 open@3.0 live@8.0      (cloud test stills)
#   blender -b --python shots.py -- seqmb 100 256 all                            (PC final)
import os, sys, json
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'longform'))
from lkit import *
import lkit, hand, bmesh
HERE = _D
for k_, v_ in dict(look=1, city=0.0).items(): kit.K.setdefault(k_, v_)

VO = json.load(open(os.path.join(HERE, '..', 'vo', 'vo.json')))
DUR = 14.0                                   # voice 12.51 s + the end card holds
BEATS = [('lock', 0.0, 2.75), ('open', 2.75, 5.40), ('live', 5.40, DUR)]
TL['shot_list'] = BEATS; TL['layout'] = {b[0]: 'reel' for b in BEATS}
kit.configure(dur=DUR, workdir=HERE, seed=2020)
tex_dir(os.path.join(HERE, 'tex'))
lkit.PANE['reel'] = (1080, 1920)
RENDERS = {b[0]: (b[0], 'reel') for b in BEATS}
LOG = kit.LOG

# ---------- the clock (voice words, ../vo/vo.json) ----------
T_SHIVER = (1.55, 2.26)      # anticipation: the lock trembles, the keyhole glow swells ("lukket" ... "Indtil")
T_CLICK = 2.30               # the shackle springs open on "i dag"
T_OFF = (2.44, 3.20)         # the lock lifts and tumbles out of frame
T_SWAP = 2.56                # the page becomes the launch front page; a light sweeps over the glass
T_SWEEP = (2.50, 3.25)

LO = Vector((0, -600, 0))    # this set, far from the others
TOP = 0.0                    # the desk top is the floor plane here (a product shot: only the desk is in frame)
PH = LO + Vector((0, 0, 0.014))                       # phone centre (lying screen up, its top towards +x)
BTN = PH + Vector((0.0128, 0.0, 0.0145))              # the yellow button on the screen (px 414, 815 of 828 x 1748)
LOCK0 = BTN + Vector((-0.006, 0.0, 0.0225 + 0.001))   # keyhole (local x +0.006) right over the button: the camera looks straight down
TINY = (1e-4, 1e-4, 1e-4)

def drift(t, a, amp=0.0015):
    return Vector((amp * math.sin(t * 0.9 + a), amp * 0.7 * math.sin(t * 0.7 + 2 * a), amp * 0.5 * math.sin(t * 0.5 + a)))

def _wood(name):
    """dark walnut, procedural grain, a light clear coat (same desk as the showcase)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9.0, 0.8, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.0; wv.inputs['Distortion'].default_value = 4.5; wv.wave_profile = 'SAW'
    wv.inputs['Detail'].default_value = 3.0
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.68
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb('#2e1c11'), 1); cr.color_ramp.elements[1].color = (*srgb('#46301f'), 1)
    nt.links.new(mx.outputs['Result'], cr.inputs['Fac'])
    big = nt.nodes.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 0.7; big.inputs['Detail'].default_value = 2.0   # board-to-board tone
    nt.links.new(tc.outputs['Object'], big.inputs['Vector'])
    br2 = nt.nodes.new('ShaderNodeValToRGB'); br2.color_ramp.elements[0].color = (0.78, 0.78, 0.78, 1); br2.color_ramp.elements[1].color = (1.12, 1.08, 1.04, 1)
    nt.links.new(big.outputs['Fac'], br2.inputs['Fac'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(cr.outputs['Color'], mul.inputs['A']); nt.links.new(br2.outputs['Color'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    try: b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.2
    except Exception: pass
    m['afk_pro'] = 1; return m

SCRK = float(os.environ.get('AFK_SCRK', '0.42'))
_tex_mat0 = lkit.tex_mat
def _screen_mat(key, strength=1.0, rough=0.35):
    """display glass (Reel 19 v5): near-black glossy base, the image only as light"""
    if not key.startswith('phone'): return _tex_mat0(key, strength, rough)
    name = 'tx_%s_scr%.2f' % (key, SCRK)
    if name in lkit.IMG: return lkit.IMG[name]
    m = _tex_mat0(key, strength, rough).copy(); m.name = name
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    for l in list(nt.links):
        if l.to_node == bs and l.to_socket.name == 'Base Color': nt.links.remove(l)
    bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); bs.inputs['Roughness'].default_value = 0.10
    bs.inputs['Emission Strength'].default_value = SCRK
    try: bs.inputs['Coat Weight'].default_value = 0.45
    except Exception: pass
    m['afk_pro'] = 1; lkit.IMG[name] = m
    return m
lkit.tex_mat = _screen_mat

def brass():
    m = mat('brass', srgb('#c9a24a'), 0.24, 1.0)
    b = m.node_tree.nodes.get('Principled BSDF')
    try: b.inputs['Anisotropic'].default_value = 0.3
    except Exception: pass
    m['afk_pro'] = 1; return m

def half_torus(name, R, r, parent, mtl):
    """the shackle's bow: a torus cut in half (keeps x >= 0), lying in the xy plane"""
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=16)
    o = bpy.context.object; o.name = name
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < -1e-5], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(mtl); o.parent = parent
    return o

def build(ids, mblur):
    LOG['sets'] = ['lockset']
    base16(mblur, night=True)
    # the walnut desk (big, so nothing else shows) and soft city lights far behind
    box('desk_top', (6, 6, 0.05), LO + Vector((0, 0, -0.025)), _wood('desk_walnut'))
    import random; rnd = random.Random(2020)
    for i in range(30):
        ang = rnd.uniform(-0.9, 0.9); r = rnd.uniform(4.0, 7.0)
        col = (1.0, 0.78, 0.5) if rnd.random() < 0.7 else (0.6, 0.75, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.03, 0.06), location=LO + Vector((r * math.cos(ang), r * math.sin(ang), rnd.uniform(0.6, 2.0))))
        ob = bpy.context.object; ob.name = 'bokeh'; ob.data.materials.append(mat('bokeh%d' % (i % 2), (1, 1, 1), 0.5, emit=col, es=rnd.uniform(5, 10)))
    # life at the frame edges (soft, out of focus): a coffee mug top right, a notebook top left, a pen low left
    cer = mat('mug_ceramic', srgb('#e8e4dc'), 0.32); cer['afk_pro'] = 1
    mg = LO + Vector((0.24, -0.205, 0))
    cyl('mug', 0.042, 0.095, mg + Vector((0, 0, 0.0475)), cer, verts=48)
    cyl('coffee', 0.037, 0.004, mg + Vector((0, 0, 0.083)), mat('coffee', srgb('#2a170c'), 0.08), verts=48)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.024, minor_radius=0.0065, major_segments=32, minor_segments=12,
                                     location=mg + Vector((0, 0.046, 0.05)), rotation=(math.radians(90), 0, 0))
    hd = bpy.context.object; hd.name = 'mug_handle'; hd.data.materials.append(cer)
    for p_ in hd.data.polygons: p_.use_smooth = True
    nb = empty('notebook', LO + Vector((0.30, 0.26, 0))); nb.rotation_euler = (0, 0, math.radians(14))
    box('nb_pages', (0.208, 0.146, 0.012), (0, 0, 0.0075), mat('nb_pages', srgb('#e9e2d0'), 0.8), nb, bevel=0.002)
    box('nb_cover', (0.212, 0.150, 0.0025), (0, 0, 0.0145), mat('nb_cover', srgb('#2f4a3c'), 0.7), nb, bevel=0.0015)
    box('nb_band', (0.214, 0.006, 0.0028), (0, -0.05, 0.0148), mat('nb_band', srgb('#151515'), 0.5), nb)
    pn = empty('pen', LO + Vector((-0.16, 0.15, 0.0048))); pn.rotation_euler = (0, 0, math.radians(-28))
    cyl('pen_body', 0.0048, 0.135, (0, 0, 0), mat('pen_black', srgb('#141414'), 0.25, 0.3), pn, rot=(0, math.radians(90), 0), verts=24)
    cyl('pen_tip', 0.0048, 0.014, (0.0745, 0, 0), brass(), pn, rot=(0, math.radians(90), 0), verts=24, r2=0.0012)
    box('pen_clip', (0.05, 0.0018, 0.0016), (-0.035, 0, 0.0052), brass(), pn)
    # a warm lamp pool off frame top right (the room has a lamp on), so the desk falls off into shadow
    S['pool'] = light('pool', 'SPOT', LO + Vector((0.55, -0.45, 0.9)), 30, (1.0, 0.74, 0.45)); kit.aim(S['pool'], LO + Vector((0.2, -0.15, 0)))
    try: S['pool'].data.spot_size = math.radians(70); S['pool'].data.spot_blend = 0.9; S['pool'].data.shadow_soft_size = 0.15
    except Exception: pass
    # product-shot light: a warm soft key from the upper left, a cool rim from behind, a low fill
    S['key'] = light('key', 'AREA', LO + Vector((-0.6, 0.7, 1.1)), 60, (1.0, 0.86, 0.68), size=0.8); kit.aim(S['key'], PH)
    S['rim'] = light('rim', 'AREA', LO + Vector((0.9, -0.5, 0.45)), 40, (0.55, 0.7, 1.0), size=0.6); kit.aim(S['rim'], PH)
    S['fill'] = light('fill', 'AREA', LO + Vector((-0.8, -0.8, 0.5)), 6, (0.7, 0.8, 1.0), size=1.2, shadow=False); kit.aim(S['fill'], PH)
    # the phone, lying screen up (same phone as the showcase: hand.PHONE)
    ph = empty('phone', PH); ph.rotation_euler = (0, math.radians(90), 0); S['ph'] = ph
    box('ph_body', hand.PHONE, (0, 0, 0), M['phone'], ph, bevel=0.012)
    S['screen'] = img_plane('ph_scr', 0.18, 0.38, 'phone.wait', ph, (-0.0145, 0, 0), (math.radians(90), 0, math.radians(-90)), strength=1.0)
    # the light sweep: a thin bright strip seen only in the glass (not by the camera directly)
    S['sweep'] = box('sweep', (0.03, 0.9, 0.003), LO + Vector((0, 0, -50)), mat('sweepm', (1, 1, 1), 0.5, emit=(1.0, 0.95, 0.85), es=18.0))
    try: S['sweep'].visible_camera = False; S['sweep'].visible_shadow = False; S['sweep'].visible_diffuse = False
    except Exception: pass
    # the padlock: brass body (keyhole on the face), steel shackle on a pivot at its left leg
    br = brass(); steel = mat('shackle', srgb('#c8ccd0'), 0.18, 1.0); steel['afk_pro'] = 1; dark = mat('keyhole', srgb('#0b0b0c'), 0.6)
    lk = empty('lock', LOCK0); S['lock'] = lk
    box('lock_body', (0.10, 0.13, 0.045), (0, 0, 0), br, lk, bevel=0.014)
    cyl('keyhole_c', 0.0085, 0.004, (0.006, 0, 0.0225), dark, lk, verts=24)
    box('keyhole_s', (0.016, 0.006, 0.004), (-0.006, 0, 0.0225), dark, lk)
    S['kglow'] = cyl('keyhole_glow', 0.0062, 0.0042, (0.006, 0, 0.0226), mat('kglowm', (1, 0.8, 0.3), 0.4, emit=(1.0, 0.72, 0.18), es=2.0), lk, verts=24)
    box('keyhole_sg', (0.012, 0.0035, 0.0042), (-0.006, 0, 0.0226), S['kglow'].active_material, lk)
    S['klight'] = light('k_light', 'POINT', (0.0, 0, 0.05), 0, (1.0, 0.72, 0.25), lk, shadow=False, shadow_soft_size=0.01)
    R = 0.038; LEG = 0.03
    pv = empty('shackle_pivot', (0.05, -R, 0), lk); S['piv'] = pv           # the left leg's axis runs along x
    cyl('sh_legL', 0.0075, LEG, (LEG / 2 - 0.012, 0, 0), steel, pv, rot=(0, math.radians(90), 0), verts=16)
    cyl('sh_legR', 0.0075, LEG, (LEG / 2 - 0.012, 2 * R, 0), steel, pv, rot=(0, math.radians(90), 0), verts=16)
    bow = half_torus('sh_bow', R, 0.0075, pv, steel); bow.location = (LEG - 0.012, R, 0)
    # the glow that stays on the button once the lock has gone (warm, then it becomes the button itself)
    S['bglow'] = light('btn_glow', 'POINT', BTN + Vector((0, 0, 0.03)), 0, (1.0, 0.75, 0.25), shadow=False, shadow_soft_size=0.02)
    for o in bpy.data.objects:
        if str(o.get('tex', '')).startswith('phone') and o.material_slots:
            o.material_slots[0].material = _screen_mat(o['tex'])
        if o.type == 'LIGHT' and o.name in ('k_light', 'btn_glow'):
            try: o.visible_glossy = False
            except Exception: pass

# ---------- poses ----------
def lock_pose(t):
    """loc, rotation (euler), visible"""
    loc = Vector(LOCK0); rx = ry = rz = 0.0
    sh = eio(rm(t, *T_SHIVER)) * (1 - rm(t, T_CLICK, T_CLICK + 0.05))
    if sh > 0:                                            # a small tremble that swells (anticipation), 3-4 Hz (no aliasing)
        rz += 0.035 * sh * math.sin(t * 2 * math.pi * 3.6); loc.z += 0.0015 * sh * abs(math.sin(t * 2 * math.pi * 3.6))
    k = rm(t, *T_OFF)
    if k > 0:                                             # lifts (eased), arcs off to the right of frame, turning over
        e = eio(k); loc += Vector((0.02 * e, -0.46 * e ** 1.4, 0.07 * math.sin(math.pi * min(1, k * 1.1)) + 0.02 * e))   # sideways out of frame, low (never at the lens)
        rx = -2.2 * e ** 1.3; rz = 0.6 * e
    return loc, (rx, ry, rz), k < 0.995

def shackle(t):
    """the shackle springs out 2 cm along its legs and swings 160 degrees about its left leg, with a small overshoot
    (seen from straight above, the bow flips over to the other side: it reads as open)"""
    u = rm(t, T_CLICK - 0.02, T_CLICK + 0.10); s = eo(u)
    v = rm(t, T_CLICK + 0.02, T_CLICK + 0.20); sw = 1 + 0.10 * math.sin(math.pi * v) * (1 - v) if v < 1 else 1.0
    return 0.02 * s, math.radians(160) * eo(v) * sw

TILT = math.tan(math.radians(18))   # Mads 10 Dec: a little tilt looks natural (straight down was too flat, the old 53 degrees too steep)
def cam_lock(t):
    """beat 1: straight down onto the lock (Mads 10 Dec: the phone never tilted), the keyhole in the upper middle; a slow push"""
    e = eio5(rm(t, 0.0, 2.75)); c = LOCK0 + Vector((0.022, 0, 0))   # body and the open shackle both in frame
    loc = c + Vector((-0.40 * TILT, 0, 0.40)).lerp(Vector((-0.34 * TILT, 0, 0.34)), e)
    return (tuple(loc + drift(t, 0.4)), tuple(c), 45, 2.8, tuple(LOCK0 + Vector((0, 0, 0.022))), 0.04)
def cam_phone(t):
    """beat 2-3: straight down onto the whole phone, square in frame, a little low so the top third stays free for the end card"""
    c = PH + Vector((0.08, 0, 0.014))
    e = eio5(rm(t, 5.4, DUR))                              # beat 3: a barely visible push while the end card comes
    loc = c + Vector((-0.85 * TILT, 0, 0.85)).lerp(Vector((-0.80 * TILT, 0, 0.80)), e)
    return (tuple(loc + drift(t, 1.2)), tuple(c), 45, 4.0, tuple(PH + Vector((0, 0, 0.014))), 0.04)
def top_down(cam):
    """keep the phone's top (+x) at the top of the frame with no roll, whatever the shake did to the aim"""
    from mathutils import Matrix
    m = cam.rotation_euler.to_matrix(); f = -(m @ Vector((0, 0, 1))).normalized()
    x = f.cross(Vector((1, 0, 0))).normalized(); y = x.cross(f).normalized()
    cam.rotation_euler = Matrix((x, y, -f)).transposed().to_euler()
def blend_cam(A, B, k):
    L = lambda x, y: tuple(Vector(x).lerp(Vector(y), k))
    return (L(A[0], B[0]), L(A[1], B[1]), lerp(A[2], B[2], k), lerp(A[3], B[3], k), L(A[4], B[4]), lerp(A[5], B[5], k))

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    env('dark')
    loc, rot, on = lock_pose(t)
    S['lock'].location = loc if on else LO + Vector((0, 0, -50)); S['lock'].rotation_euler = rot
    dx, ang = shackle(t); S['piv'].location = (0.05 + dx, -0.038, 0); S['piv'].rotation_euler = (ang, 0, 0)
    # keyhole glow: faint breathing, swells with the tremble, flares on the click
    g = 0.6 + 0.25 * math.sin(t * 2.4) + 2.4 * eio(rm(t, *T_SHIVER)) + 3.0 * math.exp(-max(0.0, t - T_CLICK) * 6) * (t >= T_CLICK)
    S['kglow'].active_material.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value = g
    S['klight'].data.energy = 0.08 * g
    # the page: waitlist (dim) -> launch front page; the glow stays on the button and fades into it
    show(S['screen'], 'phone.front48' if t >= T_SWAP else 'phone.wait')
    S['bglow'].data.energy = 0.5 * eio(rm(t, T_OFF[0], T_OFF[0] + 0.15)) * (1 - eio(rm(t, 3.0, 4.2)))
    k = rm(t, *T_SWEEP)
    S['sweep'].location = (PH + Vector((lerp(-0.45, 0.45, eio(k)), 0, 0.28))) if 0 < k < 1 else LO + Vector((0, 0, -50))
    S['sweep'].rotation_euler = (0, 0, math.radians(-25))
    # one continuous camera: beat 1 close on the lock, beat 2 eases back to the whole phone as the lock leaves
    h = eio5(rm(t, 2.60, 4.60))
    cam = blend_cam(cam_lock(min(t, 2.75)), cam_phone(t), h) if t >= 2.60 else cam_lock(t)
    aim(S['cam'], cam[0], cam[1], cam[2], cam[3], cam[4], t, shake=cam[5], jolt=slam(t, [T_CLICK], 0.004))
    top_down(S['cam'])

run_long(build, pose, RENDERS, HERE)
