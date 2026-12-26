# pipeline3d/blender/test/livery_test.py: every company colour set of livery.py on its vehicle, in the same plain
# daylight and from the same angle, so the colours can be compared with each other and with photos.
#   python test/livery_test.py -- <out dir> <set>[,<set>...]|all|train|metro|bus|check [res%] [samples] [part/parts]
#   part/parts: render every n-th set, to share the work between processes, e.g. 0/2 and 1/2
#   check: no render. Every set must build, put its body colour in the paint, and livery.use(None) must bring the
#          kit's own colours back; exits 1 on a fault
# Writes <out>/<set>.jpg (1280x720 at 100 %). Look at the paint only: no platform, no people, no pro look.
import os, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
import bpy
from mathutils import Vector
import kit, livery, train
for k_, v_ in dict(look=1, glbbus=1, busx=1, metrox=1).items(): kit.K[k_] = v_
OUT = os.path.abspath(A[0]); WHAT = A[1]; RES = int(A[2]) if len(A) > 2 else 75; SMP = int(A[3]) if len(A) > 3 else 32
PART, PARTS = (int(v) for v in A[4].split('/')) if len(A) > 4 else (0, 1)
names = [n for n in livery.SETS if WHAT in ('all', 'check') or livery.SETS[n][0] == WHAT] or WHAT.split(',')
sc = bpy.context.scene

def stage():
    """an empty yard: grey ground, soft blue sky, one low sun from behind the camera"""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.62, 0.76, 0.95, 1); bg.inputs[1].default_value = 0.85
    sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 3.4; sd.color = (1.0, 0.96, 0.9); sd.angle = 0.05
    sun = bpy.data.objects.new('sun', sd); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(52), 0, math.radians(38))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.clip_end = 900; return cam

def build(name):
    """the vehicle of a set; returns its materials and where its front is: (x of the tip, ground z, height, y)"""
    kind = livery.use(name) if name else 'train'
    if kind == 'bus':
        B = kit.build_bus('Bus'); kit.pose_bus(B, 0.0, 0.0, door=0.0); bpy.context.view_layer.update()
        g = B['parts']['body'].parent.matrix_world.translation
        return B['busx']['mats'], (g.x + 5.2, 0.0, 3.0, g.y)
    if kind == 'metro':
        import metro, metrotrain
        metro.SO = Vector((0, 0, 0)); T = metro.build_train('MTrain', cars=2); metro.pose_train(T, 0.0, 0.0)
        return T['mats'], (metrotrain.X_N0 + metrotrain.NOSE_D, -0.97, 3.0, 0.0)
    T = train.build_train('TTrain', (0, 0, 0), cars=2); train.pose_train(T, 0.0, 0.0)
    return T['mats'], (train.NOSE_X, -0.95, 3.6, 0.0)

if WHAT == 'check':
    import busx, metrotrain
    bad = 0; plain = {m.__name__: dict(m.STYLE) for m in (train, metrotrain, busx)}
    for n in names:
        stage(); M, _ = build(n); kind, style, _t = livery.SETS[n]
        want = train.srgb(style['body']); nt = M['paint'].node_tree
        cols = [tuple(i.default_value)[:3] for nd in nt.nodes if nd.bl_idname == 'ShaderNodeMix' for i in nd.inputs if i.type == 'RGBA']
        ok = any(max(abs(a - b) for a, b in zip(c, want)) < 1e-4 for c in cols) and ('nose' in M) == bool(style.get('nose'))
        livery.use(None); back = all(dict(m.STYLE) == plain[m.__name__] for m in (train, metrotrain, busx))
        bad += not (ok and back); print('LIVERYCHECK', n, 'ok' if ok and back else 'FAULT', flush=True)
    dates = [('Lokaltog', '2025-03-01', 'lokaltog'), ('GoCollective', '2026-08-31', 'gocollective'), ('GoCollective', '2026-09-01', 'vorestog'), ('Movia', '2026-01-01', 'movia'), ('Ukendt', '2026-01-01', None)]
    for c, d, w_ in dates:
        got = (livery.for_company(c, d) or [None])[0]; bad += got != w_; print('LIVERYCHECK', c, d, got, 'ok' if got == w_ else 'FAULT')
    known = [s for v in livery.COMPANY.values() for _d, ns in v for s in ns]; miss = [s for s in livery.SETS if s not in known] + [s for s in known if s not in livery.SETS]
    bad += len(miss); print('LIVERYCHECK sets without a company, or names without a set:', miss or 'none'); print('LIVERYCHECK', 'FAULTS %d' % bad if bad else 'all ok')
    sys.stdout.flush(); os._exit(1 if bad else 0)

os.makedirs(OUT, exist_ok=True)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SMP; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.resolution_percentage = RES
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - High Contrast'; sc.view_settings.exposure = -0.55
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
for n in names[PART::PARTS]:
    t0 = time.time(); cam = stage(); M, (x, z, h, y) = build(n)
    g = train.MB(); g.box((-300, -300, z - 0.2), (300, 300, z), train._pbr('lt_ground', (0.22, 0.22, 0.215), 0.9)); g.make('lt_ground')
    loc, tgt = Vector((x + 5.2, y - 6.6, z + 2.1)), Vector((x - 3.6, y - 0.2, z + h * 0.52))
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 31
    sc.render.filepath = os.path.join(OUT, n + '.jpg'); bpy.ops.render.render(write_still=True)
    print('LIVERYTEST', n, round(time.time() - t0, 1), 's', flush=True)
