"""pipeline3d/humans/test/checks_test.py: proof runs for checks.py and human.face_light (22 Dec 2026).
  mode=steady  a phone hand with living fingers (0 hits), then with a forced finger flip at frames 44, 45, 47 (hits)
               then the phone is put away at frame 45 (hidden, parked) and she walks on: 0 hits, where the rule before
               22 Dec 2026 (a hidden prop still counts as held) reports hundreds. Prints STEADY TEST OK or exits 1
  mode=lens    no render: the lens rule from the front, in profile and from behind the shoulder at 22 mm (the last one
               shows no face, so it passes). Prints LENS TEST OK or exits 1
  mode=gap     a table under the hand at four heights, then the lap
  mode=eye     one Cycles still + eye_lum, eye_material, face_lens. AFK_HUMAN_PRO=0 gives the old black eyes.
               view=face|bust|wide|back|side|mcu|mcu40  toplight=1 (bus ceiling strips only)  fl=<k> (face light)  block=1
  AFK_HUMANS=/path/humans.blend ~/bpyenv/bin/python checks_test.py -- mode=eye char=insp view=bust out=/tmp/eye.jpg"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
A = dict(char='pax_f', mode='steady', out='/tmp/checks_eye.jpg', view='bust', res='405x720', samples='32')
for a in sys.argv[sys.argv.index('--') + 1:]:
    k, v = a.split('=', 1); A[k] = v
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
import human, checks, face
P = human.build('her', A['char'], 'real', {'sweater': '#3f6f7a', 'pants': '#283040'})
human.tune_poles(P)
if A['mode'] == 'steady':
    human.add_phone(P, 'r')
    def frame(f, flip=None):
        t = f / 30.0
        human.pose(P, (0, 0, 0), 0.0, t=t, walk_k=0.0, arms='still')
        human.hold_phone(P, lift=0.35, reach=0.1, side='r')
        if flip is not None and f in flip:
            pb = P['arm'].pose.bones['ring_02_r']; pb.rotation_mode = 'QUATERNION'
            from mathutils import Quaternion
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion((1, 0, 0), math.radians(35))
        bpy.context.view_layer.update()
    for label, flip in (('living fingers', None), ('forced flip at 44, 45, 47', (44, 45, 47))):
        st = checks.Steady()
        for f in range(0, 90):
            frame(f, flip); st.add(P, f)
        r = st.report()
        print('STEADY', label, '| hits', r['hits'], 'flips', r['flips'], 'max_mm', r['max_mm'], 'worst', r['worst'][:4])
        res = locals().setdefault('res', {}); res[label] = r['hits']
    # the phone is put away at frame 45: hidden from the render and parked, as a video's shots.py does with a slip
    ph = P['ph']; kids = [ph] + list(ph.children_recursive); home = (ph.matrix_basis.copy(), ph.matrix_parent_inverse.copy())
    def in_hand():
        ph.parent = P['arm']; ph.parent_type = 'BONE'; ph.parent_bone = 'hand_r'
        ph.matrix_parent_inverse = home[1]; ph.matrix_basis = home[0]
        for o in kids: o.hide_render = False
    def away(f):
        t = f / 30.0
        if f < 45:
            human.pose(P, (0, 0, 0), 0.0, t=t, walk_k=0.0, arms='still'); human.hold_phone(P, lift=0.35, reach=0.1, side='r')
        else:
            if ph.parent is not None:
                ph.parent = None; ph.matrix_world.translation = Vector((0.0, 0.0, -30.0))
                for o in kids: o.hide_render = True
            human.pose(P, ((f - 45) * 1.25 / 30.0, 0, 0), 0.0, t=t, walk_k=1.0, arms='swing')
        bpy.context.view_layer.update()
    new_rule = checks._held
    def old_rule(P_, side):
        h = P_.get('held', {}).get(side)
        return h[0][0] if h and h[0] and h[0][0] is not None else None
    for label, rule in (('put away, old rule', old_rule), ('put away', new_rule)):
        checks._held = rule; st = checks.Steady(); in_hand()
        for f in range(0, 90):
            away(f); st.add(P, f)
        r = st.report(); res[label] = r['hits']
        print('STEADY', label, '| hits', r['hits'], 'max_mm', r['max_mm'], 'worst', r['worst'][:3])
    checks._held = new_rule
    good = res['living fingers'] == 0 and res['forced flip at 44, 45, 47'] > 0 and res['put away, old rule'] > 0 and res['put away'] == 0
    print('STEADY TEST OK' if good else 'STEADY TEST FAILED', res)
    if not good: sys.exit(1)
elif A['mode'] == 'lens':
    human.pose(P, (0, 0, 0), 0.0, t=1.3, walk_k=0.0, arms='still', idle=0.0); bpy.context.view_layer.update()
    eye = human.eye_world(P); sc.render.resolution_x = 405; sc.render.resolution_y = 720
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'
    # view: camera from the eyes, what it looks at from the eyes, lens, the rule should pass
    VW = (('bust 50 mm, front', (1.75, -0.55, 0.02), (0, 0, -0.17), 50, True),
          ('close 22 mm, front from above', (0.55, -0.1, 0.30), (0, 0, -0.05), 22, False),
          ('close 22 mm, profile', (0.05, -0.55, 0.02), (0, 0, -0.03), 22, False),
          ('close 22 mm, three quarters from behind', (-0.30, -0.48, 0.03), (0, 0, -0.03), 22, True),
          ('over the shoulder 22 mm, back to the lens', (-0.45, 0.18, 0.10), (3.0, -0.30, -0.10), 22, True))
    good = True
    for label, c, t_, lens, want in VW:
        loc = eye + Vector(c); tgt = eye + Vector(t_); cd.lens = lens
        cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
        r = checks.face_lens(P, cam); good = good and r['ok'] == want and r['share'] > checks.FACE_SHARE
        print('LENS', label, '| want ok', want, '|', r)
    print('LENS TEST OK' if good else 'LENS TEST FAILED')
    if not good: sys.exit(1)
elif A['mode'] == 'gap':
    bpy.ops.mesh.primitive_cube_add(size=1); tb = bpy.context.object; tb.name = 'table'; tb.scale = (0.6, 0.9, 0.02)
    human.pose(P, (0, 0, 0), 0.0, t=1.0, walk_k=0.0, arms='still', idle=0.0)
    bpy.context.view_layer.update()
    arm = P['arm']; mw = arm.matrix_world
    import grasp
    # lowest point of the right hand's skin: put the table top exactly there, then 8 mm and 30 mm lower, then 6 mm higher
    dg = bpy.context.evaluated_depsgraph_get(); ev = P['skin'].evaluated_get(dg); me = ev.to_mesh()
    c = mw @ arm.pose.bones['hand_r'].tail
    vs = [P['skin'].matrix_world @ v.co for v in me.vertices]; vs = [v for v in vs if (v - c).length < 0.12]
    low = min(vs, key=lambda v: v.z); ev.to_mesh_clear()
    for label, dz in (('touching', 0.0), ('8 mm under the hand', -0.008), ('30 mm under', -0.030), ('6 mm into the hand', 0.006)):
        tb.location = (low.x, low.y, low.z - 0.01 + dz)      # the box is 20 mm thick: its top is 10 mm above its centre; bpy.context.view_layer.update()
        print('GAP', label, checks.rest_gap(P, 'r', [tb]))
    print('GAP lap (standing, hands at the sides)', checks.rest_gap(P, 'r', 'lap'))
    human.sit(P, (0, 0, 0.45), 0.0, t=1.0, hands='lap'); bpy.context.view_layer.update()
    print('GAP lap (seated, hands=lap) r', checks.rest_gap(P, 'r', 'lap'), 'l', checks.rest_gap(P, 'l', 'lap'))
else:
    human.pose(P, (0, 0, 0), 0.0, t=1.3, walk_k=0.0, arms='still', idle=0.0)
    human.look(P, float(A.get('pitch', 0)), float(A.get('yaw', 0))); human._apply_head(P)
    face.life(P, 1.3, gaze=(0.0, 0.0), alive=0.0, blinks=(1.3,) if A.get("blink") else ())
    bpy.context.view_layer.update()
    eye = human.eye_world(P)
    sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.45, 0.62, 0.9, 1); bg.inputs[1].default_value = float(A.get('world', 0.30))
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.use_denoising = True; cy.samples = int(A['samples']); cy.caustics_refractive = False; cy.caustics_reflective = False
    w, h = (int(x) for x in A['res'].split('x')); sc.render.resolution_x = w; sc.render.resolution_y = h
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.45; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
    def light(name, kind, loc, energy, color, **kw):
        d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
        for k, v in kw.items(): setattr(d, k, v)
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc; return o
    def aim(o, t): o.rotation_euler = (Vector(t) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()
    k_ = light('key', 'SPOT', (2.6, -2.2, 4.45), float(A.get('key', 420)), (1.0, 0.82, 0.58), spot_size=math.radians(38), spot_blend=0.85, shadow_soft_size=0.6); aim(k_, (0, 0, 0.75))
    r_ = light('rim', 'AREA', (-1.6, 1.4, 2.45), 900, (0.5, 0.66, 1.0), shape='DISK', size=1.4); aim(r_, (0, 0, 0.95))
    if A.get('toplight'):      # the GLB bus cabin as it is on main now: two ceiling strips, nothing else
        k_.data.energy = 0; r_.data.energy = 0
        for sy in (-0.62, 0.62):
            light('strip', 'AREA', (-0.4, sy, 2.90), 300, (1.0, 0.93, 0.82), shape='RECTANGLE', size=8.6, size_y=0.10)
    bpy.ops.mesh.primitive_plane_add(size=12)
    bpy.ops.mesh.primitive_plane_add(size=12, location=(-1.6, 0, 3), rotation=(0, math.radians(90), 0))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    V = {'mcu': ((0.62, -0.18, 0.02), 0.0, 85), 'mcu40': ((0.62, -0.18, 0.02), 0.0, 85), 'face': ((0.62, -0.18, 0.02), 0.0, 85), 'bust': ((1.75, -0.55, 0.02), -0.17, 50), 'wide': ((4.2, -1.3, -0.3), -0.6, 35),
         'back': ((-1.75, 0.3, 0.02), -0.17, 50), 'side': ((0.3, -1.8, 0.02), -0.1, 50)}[A['view']]
    loc = eye + Vector(V[0]); tgt = eye + Vector((0, 0, V[1])); cd.lens = V[2]
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cd.sensor_fit = 'VERTICAL'
    if A.get('block'):
        bpy.ops.mesh.primitive_cube_add(size=0.3, location=tuple(eye + Vector((0.3, -0.09, 0.0))))
    V2 = {'mcu': ((0.95, -0.15, 0.25), -0.15, 32), 'mcu40': ((1.25, -0.2, 0.03), -0.10, 40)}
    if A['view'] in V2:
        loc = eye + Vector(V2[A['view']][0]); tgt = eye + Vector((0, 0, V2[A['view']][1])); cd.lens = V2[A['view']][2]
        cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    if A.get('fl'):
        kw = {}
        if A.get('flkey'): kw['key'] = float(A['flkey'])
        if A.get('flside'): kw['side'] = float(A['flside'])
        print('FACELIGHT', [(o.name, round(o.data.energy, 2), tuple(round(x, 2) for x in o.location)) for o in human.face_light(P, cam, k=float(A['fl']), **kw)])
    print('LENS', A['view'], checks.face_lens(P, cam))
    bpy.context.view_layer.update()
    sc.render.filepath = A['out']; sc.render.image_settings.file_format = 'PNG' if A['out'].endswith('png') else 'JPEG'
    if not (A.get('reuse') and os.path.isfile(A['out'])): bpy.ops.render.render(write_still=True)
    r = checks.eye_lum(P, cam, A['out']); print('EYELUM', A['char'], A['view'], 'pro', os.environ.get('AFK_HUMAN_PRO', '1'), 'material_ok', checks.eye_material(P), 'seen', r['seen'], 'ok', r['ok'], 'ratio', r['ratio'], 'tone', r['skin_tone'], {k: (v.get('ratio'), v['px'], v['why']) for k, v in r['eyes'].items()})
