# pipeline3d/blender/test/busx_test.py: the bus at the stop with one person at the front door, from the angles a Reel
# uses, to compare the bus exterior with busx=0 (today) and busx=1 (busx.py). One Blender run renders several views.
#   /home/user/tools/bl.sh pipeline3d/blender/test/busx_test.py -- <out dir> <views> <day|night> <samples> [key=value ...]
#   views: comma list of front34,side,door2m,rear34,long,rearhigh,doorlow,wheel,front,mid (or 'all')
#   keys:  busx=0|1   the exterior upgrade            box=0|1   1 = the kit box bus (long videos), 0 = the GLB bus
#          seats=0|1  cabin.py seats                  door=0..1 front door (door2= the middle door, default the same)
#          res=50     percent of 1080x1920            people=1  one woman at the front door (0: none)
#          sig=1      no render: write <out>/sig_<tag>.json, a signature of the built scene (objects, meshes, materials,
#                     lights) to prove that busx=0 builds the same scene as before the hook lines were added
#          chk=1      no render: write <out>/chk_<tag>.json: clear doorway width per 5 cm of depth at door 1 / 0.5 / 0
#                     (run it with busx=0 and busx=1 and compare), the bus's outer box, wheel places, sill, triangles
#          kneel=0..0.09 (busx=1 only) metres the door side is lowered (busx.kneel)   roll= metres rolled (wheels)
# Writes <out>/<view>_<light>_<tag>.jpg and <out>/log_<light>_<tag>.json (seconds per still, bus triangles).
import os, sys, math, json, time, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'humans'))
import kit
from kit import *
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, busx=0, box=0, seats=0, door=1.0, door2=-1.0, res=50, people=1, sig=0, chk=0, kneel=0.0, roll=0.0).items(): kit.K.setdefault(k_, v_)
if kit.K['box'] >= 1: kit.K['glbbus'] = 0
A = kit.argv
OUT = os.path.abspath(A[0]) if len(A) > 0 else os.path.join(HERE, 'busx_out')
VIEWS = A[1].split(',') if len(A) > 1 else ['front34']
LIGHT = A[2] if len(A) > 2 else 'night'
SAMPLES = int(A[3]) if len(A) > 3 else 32
TAG = ('box' if kit.K['box'] >= 1 else 'glb') + '_busx%d' % int(kit.K['busx']) + ('_seats%d' % int(kit.K['seats']) if kit.K['seats'] >= 1 else '') + '_door%02d' % int(round(kit.K['door'] * 10))
if os.environ.get('AFK_LIVERY'): import livery; livery.use(os.environ['AFK_LIVERY']); TAG += '_' + os.environ['AFK_LIVERY']      # a company's real colours
kit.configure(dur=2.0, workdir=OUT)
os.makedirs(OUT, exist_ok=True)

# camera place, target, lens (mm). The bus stands with its front door at x = 2.85, its door side at y = -3.03.
CAMS = {
    'front34':  ((9.4, -7.6, 1.55), (3.0, -2.4, 1.45), 35),      # three-quarter front, as it has pulled in
    'side':     ((2.85, -8.6, 1.55), (2.85, -3.0, 1.45), 35),    # side-on at the front door
    'door2m':   ((3.25, -5.15, 1.60), (2.80, -3.0, 1.38), 24),   # a passenger's eye level, 2 m from the door
    'rear34':   ((-9.0, -7.0, 1.55), (-2.6, -2.2, 1.45), 35),    # the rear as it drives off
    'long':     ((-1.0, -11.5, 1.6), (-0.6, -3.0, 1.5), 28),     # the whole door side
    'rearhigh': ((-10.5, -1.75, 3.6), (-4.0, -1.75, 1.8), 40),   # rear, from above: roof pods, rear window, lamps
    'doorlow':  ((4.3, -4.6, 0.55), (2.85, -3.0, 1.0), 24),      # low at the kerb: step edge, skirt, wheel arch
    'wheel':    ((2.0, -5.0, 0.75), (1.42, -3.0, 0.55), 40),     # front wheel close
    'front':    ((11.5, -1.75, 1.5), (4.0, -1.75, 1.6), 40),     # head-on
    'mid':      ((-0.9, -6.4, 1.55), (-1.3, -3.0, 1.4), 28),     # the middle door, eye level
    'far':      ((16.0, -9.5, 1.7), (2.0, -2.0, 1.4), 50),       # from down the street
    'offside':  ((1.0, 6.5, 1.6), (0.0, -0.5, 1.5), 28),         # the side away from the kerb (driver's side)
}
if VIEWS == ['all']: VIEWS = list(CAMS)

def day():
    """daylight on the kit street (the same changes as lkit.daylight)"""
    sc = bpy.context.scene; nt = sc.world.node_tree; bg = nt.nodes.get('Background')
    bg.inputs[0].default_value = (0.45, 0.62, 0.9, 1); bg.inputs[1].default_value = 0.55
    for n in list(nt.nodes):
        if n.type == 'PRINCIPLED_VOLUME': nt.nodes.remove(n)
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
    for key in ('lamp', 'strip', 'glass', 'door', 'doorglow'):
        bb = bs(key); bb.inputs['Emission Strength'].default_value *= 0.15
    sc.view_settings.exposure = -0.6

def signature():
    """everything that decides the picture, as plain numbers"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); sig = {'objects': {}, 'materials': {}}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        d = {'type': o.type, 'parent': o.parent.name if o.parent else None, 'mw': [round(v, 5) for r in o.matrix_world for v in r],
             'hide': [o.hide_render, o.hide_viewport], 'vis': [o.visible_camera, o.visible_shadow, o.visible_diffuse, o.visible_glossy, o.visible_transmission]}
        if o.type == 'MESH':
            me = o.evaluated_get(dg).data; h = hashlib.md5()
            for v in me.vertices: h.update(('%.4f,%.4f,%.4f;' % tuple(round(c, 4) + 0.0 for c in v.co)).encode())   # + 0.0: no '-0.0000'
            for p in me.polygons: h.update(('%d,%d;' % (p.material_index, p.loop_total)).encode())
            d.update(verts=len(me.vertices), polys=len(me.polygons), hash=h.hexdigest(), mats=[s.material.name if s.material else None for s in o.material_slots])
        if o.type == 'LIGHT':
            L = o.data; d.update(kind=L.type, energy=round(L.energy, 4), color=[round(c, 4) for c in L.color], size=round(getattr(L, 'size', 0), 4), soft=round(L.shadow_soft_size, 4))
        sig['objects'][o.name] = d
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        if not m.node_tree: continue
        h = hashlib.md5()
        for n in m.node_tree.nodes:
            h.update(n.bl_idname.encode())
            for i in n.inputs:
                if hasattr(i, 'default_value'):
                    try: v = i.default_value; h.update((i.name + ':' + (','.join('%.5f' % x for x in v) if hasattr(v, '__len__') and not isinstance(v, str) else str(round(v, 5) if isinstance(v, float) else v))).encode())
                    except Exception: pass
        for l in m.node_tree.links: h.update((l.from_node.bl_idname + l.from_socket.identifier + '>' + l.to_node.bl_idname + l.to_socket.identifier).encode())
        sig['materials'][m.name] = {'nodes': len(m.node_tree.nodes), 'links': len(m.node_tree.links), 'hash': h.hexdigest(), 'users': m.users}
    return sig

def bus_tris(B):
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; seen = set()
    def walk(o):
        nonlocal n
        if o.type == 'MESH' and not o.hide_render:
            me = o.evaluated_get(dg).data; t = sum(len(p.vertices) - 2 for p in me.polygons); n += t; seen.add(o.data.name)
        for c in o.children: walk(c)
    walk(B['root']); return n, len(seen)

t0 = time.time()
cam = build_base(False)
S['bus'] = build_bus('Bus')
if kit.K['people'] >= 1:
    import human
    S['her'] = human.build('her', 'pax_f', 'real', tints={'sweater': '#3f6f7a', 'pants': '#283040'}); human.tune_poles(S['her'])
if LIGHT == 'day': day()
sc = bpy.context.scene
sc.render.resolution_percentage = int(kit.K['res']); sc.eevee.taa_render_samples = SAMPLES
kit.setup_glare()
d1 = kit.K['door']; d2 = None if kit.K['door2'] < 0 else kit.K['door2']
if kit.K['kneel'] > 0 and kit.K['busx'] >= 1:
    import busx; busx.kneel(S['bus'], kit.K['kneel'])
pose_bus(S['bus'], 0.0, kit.K['roll'], door=d1, door2=d2)
if 'her' in S:
    human.pose(S['her'], (2.30, -4.0, 0.15), math.radians(75), 0.0, 0.0, arms='still'); human.look(S['her'], 0.0, 0.25)
bpy.context.view_layer.update()
LOGD = {'tag': TAG, 'light': LIGHT, 'samples': SAMPLES, 'build_s': round(time.time() - t0, 1), 'K': {k: kit.K[k] for k in ('busx', 'box', 'seats', 'door', 'res')}, 'stills': {}}
LOGD['bus_tris'], LOGD['bus_meshes'] = bus_tris(S['bus'])
LOGD['lights_on'] = sorted((o.name, o.data.type, round(o.data.energy, 1)) for o in bpy.data.objects if o.type == 'LIGHT' and o.data.energy > 0 and not o.name.startswith('lp'))
if kit.K['chk'] >= 1 and kit.K['box'] >= 1:
    # the kit box bus: where its door-side and far-side lower edges are (to check busx.kneel on it)
    B = S['bus']; sk = [o for o in B['body'].children if o.name.split('.')[0] == 'b_skirt'][0]; zs = {}
    for v in sk.data.vertices:
        p = sk.matrix_world @ v.co; key = 'door_side' if p.y < kit.LANE_Y else 'far_side'; zs[key] = round(min(zs.get(key, 9), p.z), 4)
    R = {'skirt_bottom': zs, 'body_rot_x': round(B['body'].rotation_euler.x, 5), 'body_z': round(B['body'].location.z, 4), 'wheel_z': [round(w.matrix_world.translation.z, 4) for w in B['wheels']]}
    json.dump(R, open(os.path.join(OUT, 'chk_%s_kneel%02d.json' % (TAG, int(round(kit.K['kneel'] * 100)))), 'w')); print('BUSX_CHK', json.dumps(R)); sys.exit(0)
if kit.K['chk'] >= 1:
    # measure instead of render: the clear doorway with the leaves open (old slabs against new leaves), the bus's
    # outer box, the wheel places, the sill. Numbers are in the GLB's own coordinates (bus.py).
    B = S['bus']; g = B['parts']['body'].parent; inv = g.matrix_world.inverted(); dg = bpy.context.evaluated_depsgraph_get(); R = {}
    def pts(objs):
        out = []
        for o in objs:
            if o.type != 'MESH': continue
            mw = inv @ o.matrix_world; out += [mw @ v.co for v in o.data.vertices]
        return out
    def clear(objs, dx, dw):
        """clear width between the leaves, per 5 cm of depth from the door line (y -1.30) to 0.70 m inside"""
        lo, hi = dx - dw / 2, dx + dw / 2; P_ = [p for p in pts(objs) if 0.45 < p.z < 2.40 and lo - 0.05 < p.x < hi + 0.05]; out = []
        for k in range(14):
            ya = -1.30 + 0.05 * k; xs = [p.x for p in P_ if ya <= p.y < ya + 0.05]
            l = max([x for x in xs if x < dx] + [lo]); r = min([x for x in xs if x > dx] + [hi]); out.append(round(r - l, 3))
        return out
    for d in (1.0, 0.5, 0.0):
        pose_bus(B, 0.0, 0.0, door=d); bpy.context.view_layer.update()
        for i, (dx, dw) in enumerate(((4.15, 1.20), (0.10, 1.36))):
            la, lb = B['doors'][i][0], B['doors'][i][1]
            objs = [l[0] for l in B['busx']['leaves'] if l[1] == i] if B.get('busx') else [la, lb] + list(la.children) + list(lb.children)
            R['clear_door%d_at_%.1f' % (i, d)] = clear(objs, dx, dw)
    pose_bus(B, 0.0, 0.0, door=0.0); bpy.context.view_layer.update()
    def kids(o):
        out = [o]
        for c in o.children: out += kids(c)
        return out
    vis = [o for o in kids(B['root']) if o.type == 'MESH' and not o.hide_render]
    P = pts(vis); R['bus_box_min'] = [round(min(p[i] for p in P), 3) for i in range(3)]; R['bus_box_max'] = [round(max(p[i] for p in P), 3) for i in range(3)]
    R['wheels'] = [[round(v, 4) for v in (inv @ o.matrix_world.translation)] for o, e0 in B['wheels']]
    R['wheel_radius'] = round(max(max(abs(v.co.x), abs(v.co.z)) for v in B['wheels'][0][0].data.vertices), 4)
    R['wheel_halfwidth'] = round(max(abs(v.co.y) for v in B['wheels'][0][0].data.vertices), 4)
    st = bpy.data.objects.get('busx_step'); R['sill_top'] = round(max((inv @ st.matrix_world @ v.co).z for v in st.data.vertices), 4) if st else None
    R['doors_tuple'] = [(la.name, lb.name, dl.name, round(cx, 3), w) for la, lb, dl, cx, w in B['doors']]
    R['bus_tris'] = LOGD['bus_tris']; R['busx_tris'] = B['busx']['tris'] if B.get('busx') else 0; R['stripped'] = B['busx'].get('stripped') if B.get('busx') else None
    json.dump(R, open(os.path.join(OUT, 'chk_%s.json' % TAG), 'w')); print('BUSX_CHK', json.dumps(R)); sys.exit(0)
if kit.K['sig'] >= 1:
    json.dump(signature(), open(os.path.join(OUT, 'sig_%s.json' % TAG), 'w'), indent=0, sort_keys=True)
    print('BUSX_TEST sig written', TAG, 'tris', LOGD['bus_tris']); sys.exit(0)
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
for v in VIEWS:
    loc, tg, lens = CAMS[v]
    aim_camera(cam, loc, tg, lens, 5.6, tg, 0.0, shake=0.0)
    sc.render.filepath = os.path.join(OUT, '%s_%s_%s.jpg' % (v, LIGHT, TAG))
    t1 = time.time(); bpy.ops.render.render(write_still=True); LOGD['stills'][v] = round(time.time() - t1, 1)
    print('BUSX_TEST', v, LIGHT, TAG, LOGD['stills'][v], 's')
LOGD['look'] = {k: v for k, v in kit.LOG.get('look', {}).items() if k in ('missing', 'worlds', 'device')}
json.dump(LOGD, open(os.path.join(OUT, 'log_%s_%s.json' % (LIGHT, TAG)), 'w'), indent=1)
print('BUSX_TEST done', json.dumps(LOGD))
