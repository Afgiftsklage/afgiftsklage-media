# pipeline3d/blender/test/metro_train_test.py: the metro train and the carriage from a rider's angles, with the
# new metro (metrotrain.py) switched off or on. A light scene: station hall + 2-car train + cut-open carriage,
# no street people; people=1 adds one woman on the platform and one man on a carriage seat for scale (file names get _p).
#   /home/user/tools/bl.sh pipeline3d/blender/test/metro_train_test.py -- <res%> <samples> <view> [<view> ...] metrox=0|1 [people=1] [dump=1]
#   views: door_shut door_half door_open side arrive front gap leave roof in_stand in_sit in_door in_end   (or: all)
# Writes <out>/x<metrox>/<view>.jpg and log.json (render seconds per view, triangles of the train and carriage).
# <out> is $AFK_OUT, else pipeline3d/blender/test/metro_train_out. dump=1 also writes scene.json (every object:
# parent, transform, mesh size, materials, light watts), the proof that metrox=0 builds what the kit built before.
import os, sys, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'humans'))
import bpy
import kit
from kit import *
for k_, v_ in dict(look=1, metrox=0, people=0, dump=0).items(): kit.K.setdefault(k_, v_)
import metro
if os.environ.get('AFK_LIVERY'): import livery; livery.use(os.environ['AFK_LIVERY'])      # a company's real colours (metrox=1)
X = int(kit.K['metrox']); PEOPLE = int(kit.K['people'])
OUT = os.path.join(os.environ.get('AFK_OUT', os.path.join(HERE, 'metro_train_out')), 'x%d' % X); os.makedirs(OUT, exist_ok=True)
MO = Vector((0, 400, 0)); MI = Vector((0, 260, 0))      # lkit's places for the station and the carriage
PY = metro.PLAT_Y; DX = metro.DOORS_X[1]                # the door she boards through: car 1, the door towards the front
FL, SEAT = 0.45, 0.87                                   # carriage floor and seat top (metro.build_carriage)

def Mv(x, y, z): return MO + Vector((x, y, z))
def Iv(x, y, z): return MI + Vector((x, y, z))
# view: (set, train x, door, camera, target, lens, people in frame?)
VIEWS = {
    'door_shut': ('st', 0.0, 0.0, Mv(DX + 0.7, PY - 2.7, 1.55), Mv(DX - 0.35, PY + 0.2, 1.15), 24, True),
    'door_half': ('st', 0.0, 0.45, Mv(DX + 0.7, PY - 2.7, 1.55), Mv(DX - 0.35, PY + 0.2, 1.15), 24, True),
    'door_open': ('st', 0.0, 1.0, Mv(DX + 0.7, PY - 2.7, 1.55), Mv(DX - 0.35, PY + 0.2, 1.15), 24, True),
    'side':      ('st', 0.0, 0.0, Mv(-1.6, PY - 3.4, 1.6), Mv(2.6, PY + 0.2, 1.45), 22, False),
    'arrive':    ('st', -9.0, 0.0, Mv(9.5, PY - 1.3, 1.6), Mv(-3.0, -0.2, 1.5), 32, False),
    'front':     ('st', -3.0, 0.0, Mv(7.6, PY - 1.1, 1.5), Mv(3.4, 0.0, 1.4), 24, False),
    'gap':       ('st', 0.0, 0.0, Mv(-4.2, PY - 2.6, 1.6), Mv(-6.2, PY + 0.2, 1.5), 24, False),
    'leave':     ('st', 22.0, 0.0, Mv(-1.5, PY - 1.4, 1.6), Mv(3.6, -0.3, 1.4), 30, False),
    'roof':      ('st', 0.0, 0.0, Mv(-12.5, PY - 3.2, 1.5), Mv(-4.0, 0.0, 2.7), 20, False),
    'in_stand':  ('car', 0.0, 0.0, Iv(-3.2, -0.55, FL + 1.62), Iv(1.0, 0.75, FL + 1.05), 20, True),
    'in_sit':    ('car', 0.0, 0.0, Iv(-0.9, -1.75, FL + 1.18), Iv(1.2, 0.9, FL + 0.95), 28, True),
    'in_door':   ('car', 0.0, 0.0, Iv(0.3, -2.3, FL + 1.5), Iv(2.4, 1.2, FL + 1.1), 24, False),
    'in_end':    ('car', 0.0, 0.0, Iv(-1.0, -2.6, FL + 1.55), Iv(-4.6, 0.6, FL + 1.2), 24, False),
}
S = kit.S; LOGD = {'metrox': X, 'renders': {}}

def tris(root):
    n = 0; todo = [root]
    while todo:
        o = todo.pop(); todo += list(o.children)
        if o.type == 'MESH' and not o.hide_render:
            dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).data
            n += sum(len(p.vertices) - 2 for p in me.polygons)
    return n

def build():
    t0 = time.time(); build_base(False)
    metro.SO = MO.copy()
    S['st'] = metro.build_station(); S['T'] = metro.build_train('MTrain', cars=2); S['C'] = metro.build_carriage(MI)
    sc = bpy.context.scene      # lkit.env('metro'): underground
    bg = sc.world.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.016, 0.04, 0.13, 1); bg.inputs[1].default_value = 0.6
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN': o.data.energy = 0.0
    sc.view_settings.exposure = 0.0
    if PEOPLE:
        import human
        S['her'] = human.build('her', 'pax_f', 'real', tints={'sweater': '#7a4a3f', 'pants': '#283040'})
        S['sit'] = human.build('sit', 'pax_m', 'real', tints={'shirt': '#5a6e7a'})
    LOGD['build_s'] = round(time.time() - t0, 1)
    bpy.context.view_layer.update()
    LOGD['tris'] = {'train': tris(S['T']['root']), 'carriage': tris(S['C']['root'])}

def pose(view):
    kind, x, door, cam, tgt, lens, ppl = VIEWS[view]; t = 1.0
    metro.pose_train(S['T'], x, door)
    C = S['C']      # lkit.pose_metro_car(C, t, moving=True)
    C['shake'].location = (0, 0, 0.004 * math.sin(t * 7.0) + 0.002 * math.sin(t * 11.3 + 1)); C['shake'].rotation_euler = (0.003 * math.sin(t * 2.2), 0, 0)
    for i, dd in enumerate(C['tdash']): dd.location.x = 20 - ((t * 16 + i * 5.5) % 44)
    if PEOPLE:
        import human
        human.pose(S['her'], Mv(DX - 0.95, PY - 0.55, 0.0), math.radians(70), t, 0.0, arms='still')
        human.sit(S['sit'], Iv(1.2, 0.85, SEAT), math.radians(-90), t, FL, 1.0, hands='lap')
    aim_camera(S['cam'], tuple(cam), tuple(tgt), lens, 5.6, tuple(tgt), t, shake=0.0)
    bpy.context.view_layer.update()

def dump():
    rows = []
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        r = dict(n=o.name, t=o.type, p=o.parent.name if o.parent else None, loc=[round(v, 5) for v in o.location], rot=[round(v, 5) for v in o.rotation_euler],
                 sc=[round(v, 5) for v in o.scale], hide=o.hide_render)
        if o.type == 'MESH':
            r['v'] = len(o.data.vertices); r['f'] = len(o.data.polygons); r['dim'] = [round(v, 4) for v in o.dimensions]
            r['m'] = [s.material.name if s.material else None for s in o.material_slots]; r['mod'] = [m.type for m in o.modifiers]
        if o.type == 'LIGHT': r['w'] = round(o.data.energy, 3); r['lt'] = o.data.type; r['col'] = [round(v, 4) for v in o.data.color]; r['sh'] = o.data.use_shadow
        rows.append(r)
    mats = {}
    for m in bpy.data.materials:
        b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
        mats[m.name] = None if b is None else dict(col=[round(v, 4) for v in b.inputs['Base Color'].default_value], r=round(b.inputs['Roughness'].default_value, 4),
                                                   es=round(b.inputs['Emission Strength'].default_value, 4), nodes=len(m.node_tree.nodes))
    json.dump({'objects': rows, 'materials': mats}, open(os.path.join(OUT, 'scene.json'), 'w'), indent=0)

try:
    res, smp = int(kit.argv[0]), int(kit.argv[1]); views = kit.argv[2:]
    if views == ['all']: views = list(VIEWS)
    build(); sc = bpy.context.scene
    sc.render.resolution_percentage = res; sc.eevee.taa_render_samples = smp; setup_glare()
    if int(kit.K['dump']): dump()
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    for v in views:
        sc.frame_set(30); pose(v)
        sc.render.filepath = os.path.join(OUT, v + ('_p' if PEOPLE else '') + '.jpg')
        t1 = time.time(); bpy.ops.render.render(write_still=True); LOGD['renders'][v] = round(time.time() - t1, 1)
        print('METRO_TEST', X, v, LOGD['renders'][v], 's'); sys.stdout.flush()
        json.dump(LOGD, open(os.path.join(OUT, 'log%s.json' % ('_p' if PEOPLE else '')), 'w'), indent=1)
    LOGD['look'] = {k: v for k, v in kit.LOG.items() if k in ('missing', 'worlds', 'device', 'materials')}
    json.dump(LOGD, open(os.path.join(OUT, 'log%s.json' % ('_p' if PEOPLE else '')), 'w'), indent=1)
    print('METRO_TEST done', json.dumps(LOGD))
except Exception:
    import traceback; traceback.print_exc(); sys.exit(1)
