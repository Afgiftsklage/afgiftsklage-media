# pipeline3d/blender/test/stations_test.py: a light test scene for pipeline3d/blender/stations.py
# (the better open-air platform, haltx=1, and the better metro hall, stationx=1). It builds the sets the way a Reel
# does (kit.build_base, lkit.daylight, lkit.set_rail / lkit.set_metro, lkit.env, look=1) and renders named views.
#   /root/bpyenv/bin/python stations_test.py -- <halt|hall> <off|on> <res%> <samples> <outdir> <view> ... [flags]
#   halt views: along, along2, across, person, back, far, low, wide, r21      hall views: along, across, person, back, end, low
#   flags: town      halt: off = Reel 21's own dressing (black slab canopy), on = stations' town style
#          notrain   no train at the platform;   newtrain  the new regional train (needs AFK_TRAIN_PY=<path to train.py>)
#          people    two real people for scale (needs AFK_HUMANS, see humans/HUMANS.md);   dusk   low sun, lamps on
#          audit     no render: writes <outdir>/audit-<set>-<off|on>.json (every object, transform, mesh size, material,
#                    light), to prove the switch-off scene is unchanged
#          check     no render: measures that nothing new stands in the 2.5 m along the platform edge or in the train's
#                    way, and that the platform top and edge are where the kit has them (prints STATIONTEST check lines)
#   prints STATIONTEST lines: triangles, objects, lights, build seconds, seconds per still. Writes <outdir>/<set>-<mode>-<view>.jpg
import bpy, sys, os, math, time, json, hashlib
from mathutils import Vector
_D = os.path.dirname(os.path.abspath(__file__))
for p in ('..', os.path.join('..', '..', 'longform'), os.path.join('..', '..', 'humans')): sys.path.insert(0, os.path.join(_D, p))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['halt', 'on', '50', '32', '/tmp/stationtest', 'along']
which, mode, res, samples, outdir = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
FLAGS = ('town', 'notrain', 'newtrain', 'people', 'dusk', 'audit', 'check')
flags = [a for a in argv[5:] if a in FLAGS]; views = [a for a in argv[5:] if a not in FLAGS and '=' not in a]
os.makedirs(outdir, exist_ok=True)
import kit
from kit import *
kit.K['look'] = 1.0
if mode == 'on': kit.K['haltx' if which == 'halt' else 'stationx'] = 2.0 if 'town' in flags else 1.0
import lkit, metro
from lkit import daylight, env, set_rail, set_metro, RO, MO

t0 = time.time()
cam = kit.build_base(False)
sc = bpy.context.scene
O = RO if which == 'halt' else MO
def R(*v): return O + Vector(v)
PY = metro.PLAT_Y
T = None; POSE = None; TX = 0.0
if which == 'halt':
    daylight()
    Rr = set_rail(); st = Rr['halt']; T = Rr['train']; POSE = lkit.pose_train; TX = -metro.DOORS_X[1]
    env('rail')
    if 'town' in flags and mode == 'off':      # Reel 21's own dressing of the halt (reels/21-billetten-foerst, e045471)
        def pro(name, col, rough=0.5, metal=0.0, emit=None, es=0.0):
            m = mat(name, col, rough, metal, emit=emit, es=es); m['afk_pro'] = 1; return m
        for o in st.children:
            if o.name.startswith('h_plat'): o.data.materials.clear(); o.data.materials.append(M['pave'])
        steel = pro('st_steel', srgb('#5d656b'), 0.35, 0.7); roof = pro('st_roof', srgb('#2c3236'), 0.5, 0.3)
        for x in (-15, -9, -3, 3, 9, 15): cyl('h_cpost', 0.09, 3.3, (x, PY - 3.9, 1.65), steel, st, verts=16)
        box('h_canopy', (34, 3.6, 0.16), (0, PY - 2.6, 3.36), roof, st, bevel=0.03)
        box('h_cedge', (34, 0.06, 0.28), (0, PY - 0.8, 3.3), steel, st)
        for x in range(-15, 16, 5): box('h_clamp', (1.6, 0.14, 0.03), (x, PY - 2.0, 3.26), pro('st_lamp', (1, 1, 1), 0.3, emit=(1.0, 0.94, 0.85), es=3.0), st)
        box('st_signb', (2.3, 0.05, 0.42), (-6.0, PY - 0.86, 2.72), steel, st)
    if 'town' in flags:      # Reel 21's recolour of the kit train (generic pale grey, wine stripe)
        for key, col, rough in (('train', '#dfe3e6', 0.32), ('trainstripe', '#7e2e3a', 0.4), ('tdoor', '#c9ced2', 0.35)):
            b = M[key].node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*srgb(col), 1); b.inputs['Roughness'].default_value = rough
            b.inputs['Emission Strength'].default_value = 0.0
    if 'newtrain' in flags and os.environ.get('AFK_TRAIN_PY'):
        import importlib.util
        sp_ = importlib.util.spec_from_file_location('train', os.environ['AFK_TRAIN_PY']); train = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(train)
        T['root'].location.z -= 500
        for o_ in T['root'].children: o_.hide_render = True
        T = train.build_train('RTrainX', RO, cars=2); POSE = train.pose_train; TX = -train.DOORS_X[1]
    if 'dusk' in flags:
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.type == 'SUN': o.data.energy = 0.5; o.data.color = (1.0, 0.72, 0.5); o.rotation_euler = (math.radians(80), 0, math.radians(-60))
        bg = sc.world.node_tree.nodes.get('Background'); bg.inputs[1].default_value = 0.25
        sc.view_settings.exposure = 0.0
        try:
            import stations; stations.dusk(st, 0.35)
        except Exception as e: print('STATIONTEST dusk: no stations.dusk', e)
else:
    Mm = set_metro(); st = Mm['station']; T = Mm['train']; POSE = lkit.pose_train; TX = -metro.DOORS_X[1]
    env('metro')
if T is not None:
    if 'notrain' in flags: POSE(T, 500.0, 0.0)
    else: POSE(T, TX, 0.0)

PEOPLE = []
if 'people' in flags:
    try:
        import human
        if which == 'halt': marks = (('you', 'pax_f', {'sweater': '#d9573f', 'pants': '#283040'}, (1.15, -2.6), 90), ('w0', 'pax_m', {'shirt': '#3d5a78'}, (-8.5, -3.2), 80))
        else: marks = (('you', 'pax_f', {'sweater': '#d9573f', 'pants': '#283040'}, (0.5, -2.5), 90), ('w0', 'pax_m', {'shirt': '#3d5a78'}, (-7.0, -4.0), 60))
        for name, char, tints, (px, py), f in marks:
            P = human.build(name, char, 'real', tints=tints); human.pose(P, R(px, py, 0), math.radians(f), 1.0, walk_k=0.0, arms='still'); PEOPLE.append(P)
    except Exception as e:
        import traceback; traceback.print_exc(); print('STATIONTEST people not built:', e)
build_s = time.time() - t0

bpy.context.view_layer.update()
def under(root):
    out = []
    for c in root.children: out.append(c); out += under(c)
    return out
def tris_of(objs):
    """(triangles the renderer draws, triangles held in memory: a mesh shared by many objects counts once there)"""
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; uniq = {}
    for o in objs:
        if o.type == 'MESH' and not o.hide_render:
            me = o.evaluated_get(dg).to_mesh(); k = sum(len(p.vertices) - 2 for p in me.polygons); o.evaluated_get(dg).to_mesh_clear()
            n += k; uniq[o.data.name if not o.modifiers else o.name] = k
    return n, sum(uniq.values())
setobjs = under(st)
print('STATIONTEST', which, mode, ' '.join(flags), 'set triangles (drawn, unique)', tris_of(setobjs), 'set objects', len(setobjs),
      'visible', sum(1 for o in setobjs if not o.hide_render), 'lights', sum(1 for o in setobjs if o.type == 'LIGHT'), 'build_s', round(build_s, 1))

if 'check' in flags:
    import numpy as np
    Oi = np.array(O); zr = HALT_Z = (-0.765 if which == 'halt' else -0.965); ztop = 4.2 if which == 'halt' else 3.55; xl = 30.0 if which == 'halt' else 40.0
    strip = {}; way = {}; plat = None; lowest_over = 99.0
    for o in setobjs:
        if o.type != 'MESH' or o.hide_render or not o.name.startswith(('hx_', 'sx_')): continue
        n = len(o.data.vertices); co = np.empty(n * 3, 'f'); o.data.vertices.foreach_get('co', co); co = co.reshape(n, 3)
        mw = np.array(o.matrix_world); w = co @ mw[:3, :3].T + mw[:3, 3] - Oi
        a = (np.abs(w[:, 0]) <= xl) & (w[:, 1] > PY - 2.5) & (w[:, 1] < PY - 0.001) & (w[:, 2] > 0.02) & (w[:, 2] < 2.4)
        b = (w[:, 1] > PY + 0.001) & (w[:, 1] < 1.5) & (w[:, 2] > zr) & (w[:, 2] < ztop)
        if a.any(): strip[o.name] = int(a.sum())
        if b.any(): way[o.name] = int(b.sum())
        c = (np.abs(w[:, 0]) <= xl) & (w[:, 1] > PY - 2.5) & (w[:, 1] < PY) & (w[:, 2] >= 2.4)
        if c.any(): lowest_over = min(lowest_over, float(w[c, 2].min()))
        if o.name in ('hx_plat', 'sx_plat'): plat = (float(w[:, 2].max()), float(w[:, 1].max()), float(w[:, 1].min()), float(w[:, 0].min()), float(w[:, 0].max()))
    print('STATIONTEST check platform (top z, edge y, back y, x0, x1):', plat)
    print('STATIONTEST check new vertices in the 2.5 m edge strip below 2.4 m:', strip or 'none')
    print('STATIONTEST check new vertices in the train envelope (y %.3f..1.5, z %.3f..%.2f):' % (PY + 0.001, zr, ztop), way or 'none')
    print('STATIONTEST check lowest new thing hanging over the edge strip: z =', round(lowest_over, 3))
    if which == 'halt':   # Reel 21's marks: nearest new vertex below 2.2 m, in plan
        marks = {'her wallet mark': (1.15, -3.0), 'rule mark': (0.08, -2.25), 'queue 0': (-2.7, -4.55), 'queue 1': (-2.65, -3.45), 'queue 2': (-2.6, -2.5),
                 'machine': (-2.7, -5.6), 'waiting 0': (-8.5, -3.2), 'waiting 1': (-10.2, -3.6), 'waiting 2': (6.5, -3.4)}
        best = {k: (9.9, '') for k in marks}
        for o in setobjs:
            if o.type != 'MESH' or o.hide_render or not o.name.startswith('hx_') or o.name.startswith(('hx_plat', 'hx_ballast', 'hx_track', 'hx_rails')): continue
            n = len(o.data.vertices); co = np.empty(n * 3, 'f'); o.data.vertices.foreach_get('co', co); co = co.reshape(n, 3)
            mw = np.array(o.matrix_world); w = co @ mw[:3, :3].T + mw[:3, 3] - Oi; w = w[(w[:, 2] > 0.02) & (w[:, 2] < 2.2)]
            if not len(w): continue
            for k, (mx, my) in marks.items():
                d = float(np.sqrt((w[:, 0] - mx) ** 2 + (w[:, 1] - my) ** 2).min())
                if d < best[k][0]: best[k] = (round(d, 2), o.name)
        print('STATIONTEST check nearest new part to Reel 21 marks (m, object):', best)
    sys.exit(0)
if 'audit' in flags:
    sig = {}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        mw = o.matrix_world; d = {'t': o.type, 'p': o.parent.name if o.parent else None, 'm': [round(v, 5) for row in mw for v in row], 'hr': o.hide_render}
        if o.type == 'MESH':
            h = hashlib.md5()
            for v in o.data.vertices: h.update(('%.5f,%.5f,%.5f;' % tuple(v.co)).encode())
            d['v'] = len(o.data.vertices); d['f'] = len(o.data.polygons); d['h'] = h.hexdigest()[:12]; d['mods'] = [(m.type, m.name) for m in o.modifiers]
            d['mats'] = [s.material.name if s.material else None for s in o.material_slots]
        if o.type == 'LIGHT':
            L = o.data; d['L'] = [L.type, round(L.energy, 4), [round(c, 4) for c in L.color], bool(getattr(L, 'use_shadow', True)), round(getattr(L, 'size', 0.0), 4)]
        sig[o.name] = d
    ms = {}
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        if not m.node_tree: ms[m.name] = None; continue
        h = hashlib.md5()
        for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
            h.update(n.bl_idname.encode())
            for i in n.inputs:
                if hasattr(i, 'default_value'):
                    try: h.update(repr([round(x, 5) for x in i.default_value]).encode())
                    except TypeError: h.update(repr(round(i.default_value, 5) if isinstance(i.default_value, float) else i.default_value).encode())
        ms[m.name] = [len(m.node_tree.nodes), len(m.node_tree.links), h.hexdigest()[:12], int(m.get('afk_pro', 0))]
    f = os.path.join(outdir, 'audit-%s-%s.json' % (which, mode)); json.dump({'objects': sig, 'materials': ms}, open(f, 'w'), indent=0, sort_keys=True)
    print('STATIONTEST audit', f, len(sig), 'objects', len(ms), 'materials'); sys.exit(0)

sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = res
sc.render.use_motion_blur = False
try: sc.eevee.taa_render_samples = samples
except Exception: pass
kit.setup_glare()            # look.finish: materials, lights, compositor
sc.cycles.samples = samples
cam.data.dof.use_dof = False

if which == 'halt':
    VIEWS = {   # camera, target, lens (all relative to the halt's origin)
        'along': ((9.0, -3.7, 1.6), (-20.0, -3.2, 1.35), 28),          # waiting passenger, looking along the platform
        'along2': ((-15.0, -3.4, 1.6), (20.0, -2.9, 1.4), 28),         # the other way
        'across': ((2.0, -4.3, 1.6), (-5.0, 12.0, 0.8), 28),           # across the tracks
        'person': ((4.6, -4.7, 1.62), (0.7, -2.4, 1.1), 35),           # medium shot of one person at the edge
        'r21': ((5.2, -4.85, 1.7), (-2.2, -1.9, 1.15), 32),            # Reel 21's platform opening camera
        'back': ((-2.6, -2.1, 1.6), (-7.5, -6.6, 1.2), 28),            # from the edge back to the shelter, fence and hedge
        'far': ((5.0, 2.2, 0.9), (-3.0, -5.0, 1.0), 30),               # from between the tracks back at the platform
        'low': ((7.0, -1.95, 0.45), (-6.0, -0.9, -0.5), 30),           # low along the edge: coping, wall, rails
        'wide': ((16.0, -5.2, 2.6), (-12.0, -2.0, 1.2), 24),           # a high wide of the whole place
    }
else:
    VIEWS = {
        'along': ((8.0, -3.7, 1.6), (-25.0, -3.3, 1.5), 28),
        'along2': ((-12.0, -4.6, 1.6), (25.0, -3.0, 1.6), 28),
        'across': ((1.5, -4.6, 1.6), (-3.0, 4.6, 1.7), 28),
        'person': ((4.2, -4.6, 1.62), (0.2, -2.3, 1.1), 35),
        'back': ((-2.0, -2.2, 1.6), (2.6, -8.4, 1.3), 28),
        'end': ((22.0, -4.2, 1.6), (45.0, -0.6, 1.3), 30),             # towards the end of the hall (tunnel mouth)
        'low': ((6.0, -1.95, 0.45), (-6.0, -0.6, -0.6), 30),
        'wide': ((14.0, -6.8, 2.4), (-14.0, -1.0, 1.5), 22),
    }
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
for v in views:
    name = v.split('@')[0]; c, tg, lens = VIEWS[name]
    cam.location = R(*c); cam.rotation_euler = (R(*tg) - R(*c)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.frame_set(30)
    sc.render.filepath = os.path.join(outdir, '%s-%s%s-%s.jpg' % (which, mode, ''.join('-' + f for f in flags if f != 'audit'), name))
    t1 = time.time(); bpy.ops.render.render(write_still=True)
    print('STATIONTEST still', sc.render.filepath, 'seconds', round(time.time() - t1, 1))
print('STATIONTEST look', json.dumps(kit.LOG.get('look', {}), default=str)[:600])
