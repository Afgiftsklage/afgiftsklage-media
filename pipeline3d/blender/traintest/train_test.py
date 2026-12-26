# pipeline3d/blender/traintest/train_test.py: a light test scene for pipeline3d/blender/train.py (no people).
# A platform, a canopy like Reel 21's, track, daylight; the pro look (look.py: Cycles, compositor) on top.
#   python train_test.py -- <new|old> <res%> <samples> <outdir> <view>[@door[@x]] ... [nocanopy] [land]
#   views: door (eye level, 3 m from the door), open (same, a step closer), cab / cab34 (three-quarter views of the cab end),
#          side, gap (between the cars), tail, low (bogie from the far side), in (from inside the vestibule), wide
#   door: 0 = shut .. 1 = open (default 0, 'open' and 'in' default 1); x: metres the train has moved along the track
#   old = the kit train as Reel 21 used it before (metro.build_train + open_rail_doors + its recolour), for comparison
#   prints TRAINTEST lines: triangles, objects, build seconds, seconds per still. Writes <outdir>/<mode>-<view>.jpg
import bpy, sys, os, math, time, json
from mathutils import Vector
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..')); sys.path.insert(0, os.path.join(_D, '..', '..', 'longform'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['new', '50', '32', '/tmp/traintest', 'door']
mode, res, samples, outdir = argv[0], int(argv[1]), int(argv[2]), argv[3]
flags = [a for a in argv[4:] if a in ('nocanopy', 'land', 'nolook')]; views = [a for a in argv[4:] if a not in flags]
os.makedirs(outdir, exist_ok=True)
import train
if os.environ.get('AFK_LIVERY'): import livery; livery.use(os.environ['AFK_LIVERY'])      # a company's real colours

sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
w = sc.world or bpy.data.worlds.new('W'); sc.world = w
try: w.use_nodes = True
except Exception: pass
bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.36, 0.56, 0.95, 1); bg.inputs[1].default_value = 0.9   # lkit ENV['rail']
sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 2.6; sd.color = (1.0, 0.95, 0.86); sd.angle = 0.02
sun = bpy.data.objects.new('sun', sd); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(48), 0, math.radians(-25))   # lkit daylight()
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 600; cd.dof.use_dof = False
try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -0.35
sc.render.resolution_x, sc.render.resolution_y = (1920, 1080) if 'land' in flags else (1080, 1920)
sc.render.resolution_percentage = res
LOOK = None
if 'nolook' not in flags:
    try:
        import look as LOOK
        import kit; kit.K['look'] = 1.0
        LOOK.enable(sc)
    except Exception as e:
        print('TRAINTEST look.py not used:', e); LOOK = None
if LOOK is None:
    sc.render.engine = 'CYCLES'; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02; sc.cycles.use_denoising = True

# ---------- the set: plain surfaces, tagged so look.py leaves them alone
M = train._pbr; B = train.MB
def obj(mb, name): return mb.make(name)
PY = train.PLAT_Y
g = B(); g.box((-200, -150, -1.35), (200, 150, -1.15), M('tt_grass', train.srgb('#5d8a3e'), 0.9)); obj(g, 'tt_ground')
g = B(); g.box((-200, -1.8, -1.25), (200, 1.8, -0.95), M('tt_ballast', (0.16, 0.15, 0.14), 0.95))
sl = M('tt_sleeper', (0.12, 0.09, 0.07), 0.9); rl = M('tt_rail', (0.4, 0.42, 0.45), 0.3, 0.8)
for i in range(-70, 71): g.box((i * 0.9 - 0.125, -1.3, -0.98), (i * 0.9 + 0.125, 1.3, -0.88), sl)
for ry in (-0.72, 0.72): g.box((-200, ry - 0.04, -0.91), (200, ry + 0.04, -0.77), rl)
obj(g, 'tt_track')
g = B(); g.box((-30, PY - 5.0, -1.0), (30, PY, 0.0), M('tt_plat', (0.2, 0.2, 0.2), 0.7))
g.box((-30, PY - 0.4, 0.0), (30, PY - 0.1, 0.003), M('tt_edge', (0.85, 0.85, 0.83), 0.5)); obj(g, 'tt_platform')
g = B(); hm = M('tt_hedge', train.srgb('#2f5530'), 0.85)
g.box((-60, 7.0, -1.2), (60, 8.2, 0.6), hm); g.box((-30, PY - 6.2, 0.0), (30, PY - 5.2, 1.4), hm)
for i in range(14): g.cyl((-60 + i * 9.3, 11 + (i % 3) * 2.0, -1.2), (-60 + i * 9.3, 11 + (i % 3) * 2.0, 5.5 + (i % 4)), 1.6, hm, 10, r1=0.3)
obj(g, 'tt_green')
if 'nocanopy' not in flags:
    g = B(); st = M('tt_steel', train.srgb('#5d656b'), 0.35, 0.7); rf = M('tt_roof', train.srgb('#2c3236'), 0.5, 0.3)
    g.box((-17, PY - 4.4, 3.28), (17, PY - 0.8, 3.44), rf)
    for x in (-15, -9, -3, 3, 9, 15): g.cyl((x, PY - 3.9, 0), (x, PY - 3.9, 3.3), 0.09, st, 16)
    for x in range(-15, 16, 5): g.box((x - 0.8, PY - 2.07, 3.245), (x + 0.8, PY - 1.93, 3.275), M('tt_lamp', (1, 1, 1), 0.3, emit=(1.0, 0.94, 0.85), es=3.0))
    obj(g, 'tt_canopy')

t0 = time.time()
if mode == 'new':
    T = train.build_train('TTrain', (0, 0, 0), cars=2); TX = -train.DOORS_X[1]; pose = train.pose_train; tris = T['tris']
else:
    import kit, metro, lkit, rail
    from kit import M as KM, box, cyl, srgb
    kit.make_materials(); rail.rail_materials(); metro.SO = Vector((0, 0, 0))
    T = metro.build_train('RTrain', cars=2); T['o'] = Vector((0, 0, 0))
    for c in range(2):                                   # the bogies lkit.set_rail() adds
        cx = -c * (metro.CAR_L + 0.4)
        for bx in (-metro.CAR_L / 2 + 1.6, metro.CAR_L / 2 - 1.6):
            box('tr_bogie', (2.4, metro.CAR_W - 0.5, 0.45), (cx + bx, 0, -0.55), KM['dark'], T['root'], bevel=0.05)
            for wx in (-0.75, 0.75):
                for sy in (-0.72, 0.72): cyl('tr_wheel', 0.36, 0.1, (cx + bx + wx, sy, -0.55), KM['tyre'], T['root'], rot=(math.pi / 2, 0, 0), verts=16)
    lkit.open_rail_doors(T)
    for key, col, rough in (('train', '#dfe3e6', 0.32), ('trainstripe', '#7e2e3a', 0.4), ('tdoor', '#c9ced2', 0.35)):   # Reel 21's recolour
        b = KM[key].node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*srgb(col), 1); b.inputs['Roughness'].default_value = rough
        try: b.inputs['Coat Weight'].default_value = 0.6
        except Exception: pass
        b.inputs['Emission Strength'].default_value = 0.0
    TX = -metro.DOORS_X[1]; pose = lkit.pose_train
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); tris = 0
    def kids(o):
        out = []
        for c in o.children: out.append(c); out += kids(c)
        return out
    for o in kids(T['root']):
        if o.type == 'MESH':
            me = o.evaluated_get(dg).to_mesh(); tris += sum(len(p.vertices) - 2 for p in me.polygons)
build_s = time.time() - t0
nobj = sum(1 for o in bpy.data.objects if o.name.startswith(('trn_', 'tr_', 'rv_')))
nlight = sum(1 for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type != 'SUN')
print('TRAINTEST', mode, 'triangles', tris, 'train objects', nobj, 'lights', nlight, 'build_s', round(build_s, 2))

try: sc.eevee.taa_render_samples = samples
except Exception: pass
if LOOK: LOOK.finish(sc)
sc.cycles.samples = samples

NX = (train.NOSE_X if mode == 'new' else 6.4) + TX
VIEWS = {     # camera, target, lens, default door
    'door': ((0.55, -4.5, 1.58), (0.0, -1.45, 1.12), 30, 0.0),
    'open': ((0.9, -4.15, 1.58), (0.0, -1.2, 1.15), 30, 1.0),
    'half': ((0.9, -4.15, 1.58), (0.0, -1.2, 1.15), 30, 0.5),
    'cab': ((NX + 3.6, -6.0, 1.7), (NX - 3.2, 0.0, 1.35), 30, 0.0),
    'cab34': ((NX + 4.3, -4.7, 1.7), (NX - 1.3, -0.3, 1.5), 28, 0.0),
    'side': ((-3.0, -9.5, 1.7), (-3.0, 0.0, 1.3), 24, 0.0),
    'wide': ((5.2, -4.85, 1.7), (-2.2, -1.9, 1.15), 32, 0.0),
    'gap': ((-11.5, -4.6, 1.6), (TX - (train.CAR_PITCH if mode == 'new' else 12.4) / 2, -1.3, 1.3), 30, 0.0),
    'tail': ((TX - 37.5, -6.0, 1.7), (TX - 28.0, 0.0, 1.3), 30, 0.0),
    'low': ((TX + 9.5, 5.5, -0.35), (TX + 6.0, 0.0, -0.2), 30, 0.0),
    'in': ((0.0, 0.55, 1.6), (0.0, -3.0, 1.1), 20, 1.0),
    'win': ((-2.4, -3.3, 1.6), (-3.2, -1.45, 1.45), 35, 0.0),
    'leave': ((3.8, -4.7, 2.0), (-0.8, -0.9, 1.25), 28, 0.0),
}
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
log = {'mode': mode, 'triangles': tris, 'objects': nobj, 'lights': nlight, 'build_s': round(build_s, 2), 'stills': {}}
for v in views:
    p = v.split('@'); name = p[0]; loc, tgt, lens, door = VIEWS[name]
    if len(p) > 1: door = float(p[1])
    x = float(p[2]) if len(p) > 2 else 0.0
    pose(T, TX + x, door)
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    sc.frame_set(1)
    sc.render.filepath = os.path.join(outdir, '%s-%s.jpg' % (mode, v.replace('@', '_')))
    t1 = time.time(); bpy.ops.render.render(write_still=True); dt = round(time.time() - t1, 2)
    log['stills'][v] = dt; print('TRAINTEST', mode, v, 'render_s', dt)
if LOOK: log['look'] = dict(LOOK.LOG)
json.dump(log, open(os.path.join(outdir, 'log-%s.json' % mode), 'w'), indent=1, default=str)
