# pipeline3d/blender/test/streets_test.py: a light test scene for pipeline3d/blender/streets.py (the street and the
# bus stop). It builds the kit street exactly as a Reel does (kit.build_base, the pro look, the GLB bus and stop), puts
# at most one person at the stop for scale, and renders stills from the angles a Reel uses.
#   /home/user/tools/bl.sh pipeline3d/blender/test/streets_test.py -- <off|on> <res%> <samples> <outdir> <night|day> <view> ... [flags] [key=value]
#   off / on : streetx=0 / streetx=1 (everything else identical)
#   views    : wait    a person waiting at the stop, from across the pavement at eye level (Reel 1 s01)
#              approach looking down the street while the bus comes in
#              close   medium close on the person, the street behind out of focus
#              door    from the open bus door back at the stop
#              wide    the template's wide shot from behind the pavement
#              shelter the shelter at 4 m, eye level        far  the fronts across the street, no bus
#              back    from the road side at the far kerb, looking at the stop and what stands behind it
#              side    from the far kerb into the side street (the far lamps' spill behind the corners, the end house)
#   flags    : noperson (no human figure), nobus, kitstop (glbstop=0: the kit's own stop), sig (only write the scene
#              signature <outdir>/sig-<off|on>.json and render nothing)
#   key=value: any kit / look / streets key (e.g. wet=0, sx_seed=3)
#   env STREETS_KIT_DIR=<other checkout>/pipeline3d/blender builds with that kit instead (signature of main vs this branch)
# Prints STREETTEST lines: triangles, objects, build seconds, seconds per still. Writes <outdir>/<off|on>-<night|day>-<view>.jpg
import bpy, sys, os, math, time, json
from mathutils import Vector
_D = os.path.dirname(os.path.abspath(__file__))
_KIT = os.environ.get('STREETS_KIT_DIR') or os.path.join(_D, '..')      # STREETS_KIT_DIR: another checkout's pipeline3d/blender (to compare with main)
sys.path.insert(0, _KIT); sys.path.insert(0, os.path.join(_KIT, '..', 'humans'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['on', '50', '32', '/tmp/streettest', 'night', 'wait']
mode, res, samples, outdir, tod = argv[0], int(argv[1]), int(argv[2]), argv[3], argv[4]
FLAGS = ('noperson', 'nobus', 'kitstop', 'sig')
flags = [a for a in argv[5:] if a in FLAGS]; kv = [a for a in argv[5:] if '=' in a]; views = [a for a in argv[5:] if a not in flags and '=' not in a]
os.makedirs(outdir, exist_ok=True)
sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['still', str(res), str(samples)] if '--' in sys.argv else sys.argv   # kit reads argv at import
import kit
from kit import *
kit.K.update(look=1.0, glbbus=1.0, glbstop=0.0 if 'kitstop' in flags else 1.0, streetx=1.0 if mode == 'on' else 0.0)
for a in kv:
    k_, v_ = a.split('='); kit.K[k_] = float(v_)
kit.configure(dur=1.0, workdir=outdir)

t0 = time.time()
cam = build_base(False)
sc = bpy.context.scene
B = None if 'nobus' in flags else build_bus('Bus')
P = None
if 'noperson' not in flags and 'sig' not in flags:
    try:
        import human
        P = human.build('her', 'pax_f', 'real', tints={'sweater': '#f6c419', 'pants': '#283040'}); human.tune_poles(P)
    except Exception as e:
        print('STREETTEST no person:', e); P = None
import look
look.hero_light(STOP)                                                    # the template's key + rim on "you"
if tod == 'day':                                                         # lkit.daylight() / env('day'), the street by day
    bg = sc.world.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.45, 0.62, 0.9, 1); bg.inputs[1].default_value = 0.55
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            if o.data.type == 'SUN': o.data.energy = 2.6; o.data.color = (1.0, 0.95, 0.86); o.rotation_euler = (math.radians(48), 0, math.radians(-25)); o.data.angle = 0.02
            elif o.name.startswith('lpl'): o.data.energy = 0
            elif o.name.startswith('b_spot'): o.data.energy *= 0.2
            elif o.name.split('.')[0] in ('sh_light', 'stop_key', 'shelter_led', 'hero_key', 'hero_rim'): o.data.energy *= 0.15
    sc.view_settings.exposure = -0.6
build_s = time.time() - t0

def signature():
    out = {}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        mw = o.matrix_world; d = dict(type=o.type, hide=bool(o.hide_render), parent=o.parent.name if o.parent else None,
                                      mw=[round(v, 5) for r in mw for v in r])
        if o.type == 'MESH':
            d.update(v=len(o.data.vertices), p=len(o.data.polygons), mats=[s.material.name if s.material else None for s in o.material_slots],
                     bb=[round(c, 5) for corner in (o.bound_box[0], o.bound_box[6]) for c in corner])
        if o.type == 'LIGHT': d.update(kind=o.data.type, energy=round(o.data.energy, 5), color=[round(c, 5) for c in o.data.color])
        out[o.name] = d
    mats = {}
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        nt = m.node_tree; nodes = sorted(n.bl_idname for n in nt.nodes) if nt else []
        vals = []
        if nt:
            for n in sorted(nt.nodes, key=lambda n: n.name):
                for i in n.inputs:
                    if hasattr(i, 'default_value') and not i.is_linked:
                        try: vals.append([n.name, i.name, [round(x, 5) for x in i.default_value]])
                        except TypeError:
                            try: vals.append([n.name, i.name, round(float(i.default_value), 5)])
                            except Exception: pass
        mats[m.name] = dict(nodes=nodes, links=len(nt.links) if nt else 0, vals=vals)
    return dict(objects=out, materials=mats, n_objects=len(out), engine=sc.render.engine)

def tri_count():
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; seen = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        try:
            me = o.evaluated_get(dg).data; me.calc_loop_triangles(); n += len(me.loop_triangles); seen += 1
        except Exception: pass
    return n, seen

FACE_ROAD = math.radians(90)
VIEWS = {   # camera, target, lens, f-stop, focus point, bus x (None = away), door open, person face (None = keep), dof
    'wait':     ((5.2, -8.2, 1.62), (2.4, -3.9, 1.25), 35, 2.0, (2.85, -4.3, 1.3), 0.0, 1.0),
    'approach': ((5.3, -5.75, 1.75), (-7.0, -1.8, 1.6), 30, 2.8, (2.85, -4.3, 1.3), -16.0, 0.0),
    'close':    ((4.25, -5.55, 1.58), (2.85, -4.3, 1.5), 50, 1.8, (2.85, -4.3, 1.5), None, 0.0),
    'door':     ((2.85, -2.75, 1.75), (0.4, -6.4, 1.2), 22, 2.8, (2.85, -4.3, 1.3), 0.0, 1.0),
    'wide':     ((7.6, -10.6, 3.0), (1.5, -2.6, 1.5), 35, 2.8, (2.85, -4.3, 1.2), 0.0, 1.0),
    'shelter':  ((0.9, -3.95, 1.6), (-3.1, -6.3, 1.15), 28, 4.0, (-3.1, -6.3, 1.2), None, 0.0),
    'far':      ((3.5, -6.5, 1.65), (-2.0, 7.6, 4.0), 24, 5.6, (0, 7.6, 3), None, 0.0),
    'back':     ((0.5, 2.9, 1.65), (-0.8, -6.5, 1.5), 24, 4.0, (-1.0, -6.0, 1.3), None, 0.0),
    'side':     ((-4.2, 3.0, 1.65), (-6.2, 22.0, 2.2), 24, 4.0, (-6.0, 14.0, 1.5), None, 0.0),
}
def set_view(v):
    c, tg, lens, fs, fp, bx, door = VIEWS[v]
    if B is not None: pose_bus(B, -90.0 if bx is None else bx, 0.0, door=door)
    if P is not None:
        human.pose(P, tuple(STOP), FACE_ROAD if v != 'close' else math.radians(35), 0.0, walk_k=0.0)
    aim_camera(cam, c, tg, lens, fs, fp, 0.0, shake=0.0)

if 'sig' in flags:
    if B is not None: pose_bus(B, 0.0, 0.0, door=0.0)
    sc.eevee.taa_render_samples = samples; kit.setup_glare(); bpy.context.view_layer.update()
    json.dump(signature(), open(os.path.join(outdir, 'sig-%s.json' % mode), 'w'), indent=0, sort_keys=True)
    print('STREETTEST sig written', len(bpy.data.objects), 'objects'); sys.exit(0)

sc.render.resolution_percentage = res; sc.eevee.taa_render_samples = samples
kit.setup_glare()                                                        # look.finish(): materials, lights, compositor
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
bpy.context.view_layer.update()
tris, nobj = tri_count()
print('STREETTEST mode=%s tod=%s objects=%d meshes_rendered=%d triangles=%d build_s=%.1f' % (mode, tod, len(bpy.data.objects), nobj, tris, build_s))
print('STREETTEST look.missing', look.LOG.get('missing'), 'streets', getattr(sys.modules.get('streets'), 'LOG', None))
for v in views:
    sc.frame_set(0); set_view(v); look.sync(sc)
    st = sys.modules.get('streets')
    if st is not None and hasattr(st, 'sync'): st.sync(sc)
    sc.render.filepath = os.path.join(outdir, '%s-%s-%s.jpg' % (mode, tod, v))
    t1 = time.time(); c1 = time.process_time(); bpy.ops.render.render(write_still=True)
    print('STREETTEST still %s %s %s %.1fs cpu %.1fs' % (mode, tod, v, time.time() - t1, time.process_time() - c1))   # cpu: all threads, steadier than wall time on a shared box
