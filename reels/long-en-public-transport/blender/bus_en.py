# bus_en.py: this video's use of the shared kit's better bus, stop and street (23 Dec 2026, media main bb57a53).
# The film's bus was the kit's box bus: painted boxes with dark cut-out heads in the windows. It shows in r1_stop,
# r1_checkin, st_3sec, st_wait, r2_spin and r6_kids. shots.py now switches on glbbus, busx, seats, glbstop and streetx
# (EN_BUS=0 gives the old one back); the door stands at the same place (x 2.85, sill y -3.2 to -3.0), the floor is lower
# (0.40 m, was 0.485), so nobody has to climb. What is left to do is here:
#   upgrade(B)          a person at the wheel instead of the kit's figure; timetable and bus signs say 5C like her app
#   driver(x)           the person at the wheel, for the frame (call after pose_bus)
#   her_place / rider   the two shots inside, now in the same bus while it drives down the street (was a second, plain set)
import os, math
import bpy
from mathutils import Vector
import human, hum_en, kit
HERE = os.path.dirname(os.path.abspath(__file__))
SEAT = Vector((2.76, -1.03, 0.98)); FLOOR = 0.40      # bus at x 0, world
D = {}

def upgrade(B, driver_P):
    D['P'] = driver_P; D['B'] = B
    for o in B['root'].children_recursive:
        if o.name.split('.')[0] == 'driver': o.hide_render = True
    im = bpy.data.images.load(os.path.join(HERE, 'tex', 'timetable_5c.png'), check_existing=True)
    for m in bpy.data.materials:
        if m.name.startswith('tt_') and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE': n.image = im
    signs(B); wheel(B)

RIM = 0.19; HUB = Vector((3.13, -1.03, 1.33)); TILT = math.radians(-52)      # the steering wheel: radius, middle (world, bus at x 0), lean towards the driver
def wheel(B):
    """a real steering wheel (rim, three spokes, hub, column). The GLB's is a closed upright disc: his forearms went through it and
    the hands lay flat in the air in front of it (seen 31 Dec 2026, the same fault as in Reel 26)"""
    import bmesh
    I = B['parts']['interior']; g = I.parent; bpy.context.view_layer.update(); m = g.matrix_world.inverted() @ I.matrix_world
    bm = bmesh.new(); bm.from_mesh(I.data); bm.verts.ensure_lookup_table(); seen = set(); kill = []
    for v in bm.verts:                       # loose parts that lie wholly inside the wheel's box: the disc and its column
        if v.index in seen: continue
        st = [v]; part = []; seen.add(v.index)
        while st:
            q = st.pop(); part.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in seen: seen.add(w.index); st.append(w)
        c = [m @ q.co for q in part]
        if all(4.33 < p.x < 4.67 and 0.49 < p.y < 0.95 and 0.97 < p.z < 1.43 for p in c): kill += part
    n = len(kill); bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(I.data); bm.free(); I.data.update()
    if n < 40: raise RuntimeError('bus_en.wheel: the old steering wheel was not found (%d points)' % n)
    dk = kit.M['dark']; at = g.matrix_world.inverted() @ (HUB + Vector((B['root'].matrix_world.translation.x, 0, 0)))
    e = bpy.data.objects.new('stw', None); B['root'].users_collection[0].objects.link(e); e.parent = g; e.location = at; e.rotation_euler = (0, TILT, 0)
    def put(nm, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
        o = bpy.context.object; o.name = nm; o.parent = e; o.location = loc; o.rotation_euler = rot; o.scale = sc; kit.smooth(o); o.data.materials.append(dk)
    bpy.ops.mesh.primitive_torus_add(major_radius=RIM, minor_radius=0.0135, major_segments=56, minor_segments=12); put('stw_rim')
    for i, a in enumerate((math.pi / 2, -math.pi / 2, math.pi)):       # left, right and towards his lap
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.011, depth=RIM); put('stw_spoke%d' % i, (math.cos(a) * RIM / 2, math.sin(a) * RIM / 2, -0.008), (0, math.pi / 2, a))
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.05, depth=0.03); put('stw_hub', (0, 0, -0.008))
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.028, depth=0.36); put('stw_column', (0, 0, -0.2))
    print('BUS steering wheel: %d points of the old disc out, real wheel in' % n, flush=True)

def wheel_hands(P):
    """his hands at a quarter to three on the rim, fingers closed round it (Reel 26's wheel_hands, bus at x 0)"""
    from mathutils import Matrix, Quaternion
    import limits
    cb = human._body_mw(P).inverted() @ HUB; pb = P['arm'].pose.bones; T = P['T']
    for side in ('l', 'r'):
        sgn = 1 if side == 'l' else -1
        contact = cb + Vector((0, sgn * RIM, 0)); shp = P['rest']['upperarm_' + side]
        r3 = human._frame((contact - shp).normalized() + Vector((1, 0, 0)), Vector((0, -sgn, 0)))
        T['hd_' + side].location = contact - r3.col[1] * (human._hand_len(P, side) * 0.55) - r3.col[2] * 0.03 + Vector((-0.047, 0, 0.037))      # 6 cm up the wheel's axis: the rim lies in the fingers, not behind the wrist
        T['hd_' + side].rotation_euler = r3.to_euler()
        for b_ in ('upperarm_', 'lowerarm_', 'hand_'): pb[b_ + side].matrix_basis = Matrix.Identity(4)
        pb['lowerarm_' + side].constraints['IK'].influence = 1.0; pb['hand_' + side].constraints['Copy Rotation'].influence = 1.0
        T['el_' + side].location = Vector((-0.4, sgn * 0.6, shp.z - 0.45))
        pb['lowerarm_' + side].rotation_mode = 'QUATERNION'; pb['lowerarm_' + side].rotation_quaternion = Quaternion((0, 1, 0), math.radians(-30 * sgn))
        limits.fix_wrist(P, side)
        human.grip(P, side, 0.8)

def signs(B):
    """the three destination displays show 5C Centrum in LED dots (the kit's are scrambled blocks, which look like broken text)"""
    m = bpy.data.materials.new('bus_dest_5c'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'sign_5c.png'), check_existing=True)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tx.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
    for o in B['root'].children_recursive:
        if o.type != 'MESH': continue
        sl = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.startswith('busx_display')]
        if not sl: continue
        me = o.data; me.materials.append(m); uv = me.uv_layers.active or me.uv_layers.new(name='dest'); k = len(me.materials) - 1
        for p in me.polygons:
            if p.material_index not in sl or len(p.vertices) != 4: continue
            p.material_index = k; rear = sum(me.vertices[v].co.x for v in p.vertices) / 4 < -4      # read from behind: mirrored
            for li, (u, v) in zip(p.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = (1 - u if rear else u, v)

SUN = {}
def day_sun(kind):
    """by day a raking sun along the street (faces and the bus front in light, real shadows on the pavement), exposure up:
    with the new house fronts the old flat light looked like dusk"""
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN':
            r0 = SUN.setdefault(o.name, tuple(o.rotation_euler))
            o.rotation_euler = (math.radians(50), 0, math.radians(55)) if kind == 'day' else r0
DAY = dict(sun=9.0, exp=0.0)

ARM = ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')
def _arm_set(P):
    """what the arms hang on besides their bones: constraint settings, and the hand and elbow points they follow"""
    cs = [c for b in P['arm'].pose.bones if b.name.startswith(ARM) for c in b.constraints]
    obs = {o for c in cs for o in (getattr(c, 'target', None), getattr(c, 'pole_target', None)) if o is not None and o is not P['arm']}
    return ([(c, {k: getattr(c, k) for k in ('influence', 'mute', 'pole_angle', 'chain_count') if hasattr(c, k)}) for c in cs],
            [(o, o.matrix_basis.copy()) for o in obs])
def driver(x, t, look=0.0):
    """sits at the wheel, both hands on it; look: turns the head towards the door (radians, + = to the left, - = the door).
    The grip is solved once, with the bus at x 0, and kept: it is the same in every frame, and solving it took 1.3 s a frame"""
    P = D['P']; pb = P['arm'].pose.bones
    if 'grip' not in D:
        # from the same start every time: on the seat (not still at the parking spot) and with clean arms. Solved from whatever
        # the frame before had left, the right hand came out 20 cm off in one render and right in the next (0:58, 1:37)
        P['act'] = None
        for b in pb:
            if b.name.startswith(ARM): b.matrix_basis.identity()
        for _ in range(2): human.sit(P, SEAT, 0.0, 0.0, 0.55, hands='keep'); bpy.context.view_layer.update()
        for _ in range(2): wheel_hands(P); bpy.context.view_layer.update()
        D['grip'] = {b.name: b.matrix_basis.copy() for b in pb if b.name.startswith(ARM)}
        D['arm_set'] = _arm_set(P)
    human.sit(P, SEAT + Vector((x, 0, 0)), 0.0, t, 0.55, hands='keep')
    human.look(P, math.radians(4), look)
    for n, m in D['grip'].items(): pb[n].matrix_basis = m
    for c, v in D['arm_set'][0]:             # the arms follow helper points (hand, elbow): another scene leaves them elsewhere, he
        for k, x in v.items(): setattr(c, k, x)   # also plays a passenger who holds up a ticket (his right hand was 20 cm off the wheel after it)
    for o, m in D['arm_set'][1]: o.matrix_basis = m

HER = Vector((-1.2, -2.2, FLOOR)); HER_F = 0.35                      # inside: by the middle door, facing forward and a little to the aisle
def her_place(x): return HER + Vector((x, 0, 0)), HER_F
def rider(P, x, t):
    """one seated passenger two rows behind her, on the far side, looking out of the window"""
    human.sit(P, Vector((x - 2.4, -0.80, 0.89)), 0.0, t, FLOOR, hands='lap')
    human.look(P, math.radians(6), math.radians(50) + 0.06 * math.sin(t * 0.4))
