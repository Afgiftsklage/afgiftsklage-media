"""pipeline3d/humans/human.py: real human figures for the Blender Reels (test, Dec 2026).

The people are MakeHuman bodies made with MPFB (CC0 assets: body, clothes, hair, skins, eyes), generated once in the
cloud by make_humans.py into one library file, humans.blend, with a game-engine rig. Nothing is installed on the PC:
the PC only appends from humans.blend like any other asset (AFK_HUMANS, default <afk-assets>/humans/humans.blend).

A human uses the same calls as a pawn, so a shot can swap one for the other:
    P = human.build('her', 'pax_f', style='real', jacket='#f6c419')
    human.pose(P, loc, face, t=t, walk_k=0..1, speed=1.25)      # root at the feet, faces +x at face=0 (like pose_pawn)
    human.hold_phone(P, lift=0..1, reach=0..1)                  # right hand holds the phone, screen to the face
Legs and arms are two-bone IK chains on empties (feet planted on the ground while walking, no sliding); the walk is a
procedural gait whose stride matches the speed. Styles: 'real' (skin with subsurface, textured clothes) and 'soft'
(one matte colour per garment and a smooth, plain skin: a designer-toy finish that avoids the uncanny look).
"""
import bpy, os, math
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
def lib_path():
    p = os.environ.get('AFK_HUMANS')
    if p: return p
    a = os.environ.get('AFK_ASSETS', os.path.join(os.path.expanduser('~'), 'afk-assets'))
    return os.path.join(a, 'humans', 'humans.blend')

STEP_HZ = 1.85          # steps per second at walking pace (one foot cycle = 2 steps)
R = math.radians

def _srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)

def _empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o)
    o.empty_display_size = 0.05
    if parent: o.parent = parent
    o.location = loc
    return o

def _flat_tint(m, col, rough=0.75, keep_tex=0.0):
    """recolour a garment: keep_tex 0 = one flat colour; 1 = the texture's light and dark (knit, folds) times the colour"""
    nt = m.node_tree
    bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bs is None: return
    base = bs.inputs['Base Color']
    src = base.links[0].from_socket if base.links else None
    rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = col
    for l in list(base.links): nt.links.remove(l)
    if src is not None and keep_tex > 0:
        img = getattr(src.node, 'image', None)
        mean = 0.35
        if img is not None and img.size[0] > 0:
            import array
            px = array.array('f', [0.0]) * (img.size[0] * img.size[1] * img.channels); img.pixels.foreach_get(px)
            st = max(1, len(px) // (4 * 20000)) * 4
            vals = [0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2] for i in range(0, len(px) - 3, st)]
            mean = max(0.03, sum(vals) / len(vals))
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 1.0 / mean; k.use_clamp = False
        nt.links.new(bw.outputs[0], k.inputs[0])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = keep_tex
        nt.links.new(rgb.outputs[0], mix.inputs['A'])
        cm = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(k.outputs[0], cm.inputs[i]) for i in range(3)]
        nt.links.new(cm.outputs[0], mix.inputs['B'])
        nt.links.new(mix.outputs['Result'], base)
    else:
        nt.links.new(rgb.outputs[0], base)
    bs.inputs['Roughness'].default_value = rough

def build(name, char, style='real', tints=None, parent=None):
    """append character <char> (a collection H_<char> in humans.blend) as figure <name>; returns a dict like a pawn's"""
    with bpy.data.libraries.load(lib_path(), link=False) as (src, dst):
        dst.collections = ['H_' + char]
    col = dst.collections[0]
    col.name = 'H_' + name
    bpy.context.scene.collection.children.link(col)
    arm = next(o for o in col.objects if o.type == 'ARMATURE')
    P = {'human': True, 'char': char, 'arm': arm, 'col': col, 'style': style}
    P['root'] = _empty(name, parent); P['body'] = _empty(name + '_b', P['root'])
    arm.parent = P['body']; arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, R(90))   # MPFB faces -y; we face +x
    P['mesh'] = [o for o in col.objects if o.type == 'MESH']
    for o in P['mesh']:
        for s in o.material_slots:
            if s.material and s.material.users > 1:
                s.material = s.material.copy()           # each figure owns its materials (tints differ)
            if s.material: s.material['afk_pro'] = 1      # look.py leaves these alone (they are physically based already)
    # names of the parts
    for o in P['mesh']:
        n = o.name.split('.')[-1] if '.' in o.name else o.name
        if n.startswith('body'): P['skin'] = o
    P['head_bone'] = 'head'
    P['head'] = _empty(name + '_head', None)              # follows the head bone (camera targets, card frames)
    c = P['head'].constraints.new('CHILD_OF'); c.target = arm; c.subtarget = 'head'
    c.inverse_matrix = Matrix.Identity(4); c.set_inverse_pending = False
    P['head'].location = (0, 0, 0)
    _rig(P, name)
    style_apply(P, style, tints or {})
    return P

def _rig(P, name):
    """IK on legs and arms. Foot targets live under root (they stay on the ground while the body bobs); hand targets
    under body. Every target is placed in figure space (x forward, y left, z up; root at the floor)."""
    arm = P['arm']; bones = arm.data.bones
    def fig_pt(b, tail=False):           # rest position of a bone in figure space (arm turned +90 deg about z)
        v = bones[b].tail_local if tail else bones[b].head_local
        return Vector((-v.y, v.x, v.z))
    P['rest'] = {b.name: fig_pt(b.name) for b in bones}
    P['rest_tail'] = {b.name: fig_pt(b.name, True) for b in bones}
    T = {}
    for s in ('l', 'r'):
        ft = _empty('%s_ft_%s' % (name, s), P['root'], fig_pt('foot_' + s)); T['ft_' + s] = ft
        kn = _empty('%s_kn_%s' % (name, s), P['body'], fig_pt('calf_' + s) + Vector((0.6, 0, 0))); T['kn_' + s] = kn
        hd = _empty('%s_hd_%s' % (name, s), P['body'], fig_pt('hand_' + s)); T['hd_' + s] = hd
        el = _empty('%s_el_%s' % (name, s), P['body'], fig_pt('lowerarm_' + s) + Vector((-0.5, (0.25 if s == 'l' else -0.25), -0.1))); T['el_' + s] = el
    P['T'] = T
    pb = arm.pose.bones
    for s in ('l', 'r'):
        c = pb['calf_' + s].constraints.new('IK'); c.target = T['ft_' + s]; c.pole_target = T['kn_' + s]
        c.chain_count = 2; c.pole_angle = R(-90); c.use_stretch = False
        c = pb['lowerarm_' + s].constraints.new('IK'); c.target = T['hd_' + s]; c.pole_target = T['el_' + s]
        c.chain_count = 2; c.pole_angle = R(-90); c.use_stretch = False
        # hand rotation from its target: target empties start with the hand bone's rest orientation
        hd = T['hd_' + s]
        mw = Matrix.Rotation(R(90), 4, 'Z') @ bones['hand_' + s].matrix_local
        hd.rotation_euler = mw.to_euler(); P['hd_rest_' + s] = mw.to_3x3().copy()
        c = pb['hand_' + s].constraints.new('COPY_ROTATION'); c.target = hd
        ft = T['ft_' + s]
        mf = Matrix.Rotation(R(90), 4, 'Z') @ bones['foot_' + s].matrix_local
        ft.rotation_euler = mf.to_euler(); P['ft_rest_' + s] = mf.to_3x3().copy()
        c = pb['foot_' + s].constraints.new('COPY_ROTATION'); c.target = ft
    P['grip'] = 0.0

def tune_poles(P):
    """pick each IK pole angle that puts the knee / elbow nearest its pole (MPFB bone rolls differ per chain)"""
    arm = P['arm']; dg = bpy.context.evaluated_depsgraph_get()
    for chain, joint, pole in (('calf', 'calf', 'kn'), ('lowerarm', 'lowerarm', 'el')):
        for s in ('l', 'r'):
            c = arm.pose.bones[chain + '_' + s].constraints['IK']
            best = None
            for a in range(-180, 180, 15):
                c.pole_angle = R(a); bpy.context.view_layer.update()
                j = arm.matrix_world @ arm.pose.bones[joint + '_' + s].head
                d = (j - P['T'][pole + '_' + s].matrix_world.translation).length
                if best is None or d < best[0]: best = (d, a)
            c.pole_angle = R(best[1])
            P.setdefault('poles', {})[chain + '_' + s] = best[1]

# ---------- styles ----------
GARMENT_WORDS = ('suit', 'shoes', 'boots', 'flats', 'pants', 'sweater', 'shirt', 'jacket', 'top')
SKIN_VINYL = {'pax_f': '#e2b49a', 'pax_m': '#d9a687', 'insp': '#8a5a40', 'old_f': '#e6bfa8'}
HAIR_VINYL = {'pax_f': '#5a3a26', 'pax_m': '#3d2c22', 'insp': '#1b1714', 'old_f': '#c9c4bd'}
def _kind(o):
    n = o.name.lower()
    if any(w in n for w in GARMENT_WORDS): return 'garment'
    if 'high-poly' in n or 'low-poly' in n: return 'eyes'
    if 'eyebrow' in n or 'eyelash' in n: return 'brow'
    if n.endswith('.body') or n.split('.')[-1].startswith('body'): return 'skin'
    return 'hair'

def style_apply(P, style, tints):
    """tints: {part of the garment name: '#rrggbb'} recolours that garment. 'real': the weave, folds and print stay
    (texture light times the colour). 'vinyl': every surface is one smooth colour (skin, hair, clothes), like a
    designer toy: clearly people, never mistaken for photos, no uncanny skin."""
    for o in P['mesh']:
        k = _kind(o); n = o.name.lower()
        for s in o.material_slots:
            m = s.material
            if not m or not m.use_nodes: continue
            col = next((_srgb(h) for kk, h in tints.items() if kk in n), None)
            if style == 'vinyl':
                if k == 'eyes': continue
                if k == 'skin': c = _srgb(SKIN_VINYL.get(P['char'], '#ddb092')); s.material = _vinyl(m, c, 0.42, sss=0.35)
                elif k == 'hair': s.material = _vinyl(m, _srgb(HAIR_VINYL.get(P['char'], '#3a2a20')), 0.5, keep_alpha=True)
                elif k == 'brow': s.material = _vinyl(m, _srgb(HAIR_VINYL.get(P['char'], '#3a2a20')), 0.6, keep_alpha=True)
                else:
                    if col is None: col = (0.06, 0.06, 0.07, 1) if any(w in n for w in ('shoes', 'boots', 'flats')) else (0.22, 0.23, 0.25, 1)
                    s.material = _vinyl(m, col, 0.55, sheen=0.3)
            elif k == 'garment' and col is not None:
                _flat_tint(m, col, 0.8, keep_tex=1.0)

def _vinyl(m, col, rough, sss=0.0, sheen=0.0, keep_alpha=False):
    """a fresh one-colour material (alpha kept from the old texture for hair cards)"""
    alpha_src = None
    if keep_alpha:
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image: alpha_src = nd.image; break
    v = bpy.data.materials.new(m.name + '_vinyl'); v.use_nodes = True; v['afk_pro'] = 1
    b = v.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = rough
    try:
        b.inputs['Coat Weight'].default_value = 0.15; b.inputs['Coat Roughness'].default_value = 0.35
        if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.9, 0.45, 0.3); b.inputs['Subsurface Scale'].default_value = 0.01
        if sheen: b.inputs['Sheen Weight'].default_value = sheen
    except Exception: pass
    if alpha_src is not None:
        nt = v.node_tree; ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = alpha_src
        uv = m.node_tree.nodes.get('UV Map')
        nt.links.new(ti.outputs['Alpha'], b.inputs['Alpha'])
        try: v.surface_render_method = 'DITHERED'
        except Exception: pass
    return v

# ---------- posing ----------
def _place(P, key, p, rot3=None):
    o = P['T'][key]; o.location = p
    if rot3 is not None: o.rotation_euler = rot3.to_euler()

def pose(P, loc, face=0.0, t=0.0, walk_k=0.0, speed=1.25, bob=None, tilt=0.0, vis=1.0, arms='swing'):
    """root at loc facing face (radians, 0 = +x). walk_k 0..1 blends from standing to a full walking gait at <speed>
    m/s (stride from speed: planted feet do not slide). arms: 'swing' (natural swing), 'still' (hang), or 'keep'
    (leave the hand targets alone, e.g. after hold_phone)."""
    P['root'].location = loc; P['root'].rotation_euler = (0, 0, face)
    s = max(vis, 1e-4); P['root'].scale = (s, s, s)
    rest, T = P['rest'], P['T']
    cyc = t * STEP_HZ / 2.0                                   # foot cycles
    stance = 0.62
    stride = speed * (2.0 / STEP_HZ) * stance * walk_k        # distance the planted foot travels back per stance
    lift = 0.11 * walk_k
    pel = 0.0
    for i, s_ in enumerate(('l', 'r')):
        ph = (cyc + 0.5 * i) % 1.0
        if ph < stance:
            u = ph / stance; x = stride * (0.5 - u); z = 0.0; pitch = 0.0
        else:
            u = (ph - stance) / (1 - stance); e = 0.5 - 0.5 * math.cos(math.pi * u)
            x = stride * (-0.5 + e); z = lift * math.sin(math.pi * u); pitch = R(-18) * math.sin(math.pi * u) * walk_k
        fp = rest['foot_' + s_] + Vector((x, 0, z))
        T['ft_' + s_].location = fp
        T['ft_' + s_].rotation_euler = (Matrix.Rotation(pitch, 3, 'Y') @ P['ft_rest_' + s_]).to_euler()
        T['kn_' + s_].location = rest['calf_' + s_] + Vector((0.6 + x, 0, 0))
    # pelvis: lowest when both feet are down (twice per cycle), a little side sway
    bz = -0.025 * walk_k * (0.5 + 0.5 * math.cos(4 * math.pi * cyc)) if bob is None else bob
    P['body'].location = (0, 0.012 * walk_k * math.sin(2 * math.pi * cyc), bz - 0.012 * walk_k)
    P['body'].rotation_euler = (0, tilt + 0.03 * walk_k, 0)
    if arms != 'keep':
        for i, s_ in enumerate(('l', 'r')):
            sw = math.sin(2 * math.pi * (cyc + 0.5 * i)) * 0.16 * walk_k if arms == 'swing' else 0.0
            side = 1 if s_ == 'l' else -1
            hp = Vector((0.03 - sw, side * 0.24, rest['hand_' + s_].z - 0.33 + 0.02 * abs(sw)))
            # hands hang by the thighs: rest-relative turn of the A-pose hand down to the side
            rot = Matrix.Rotation(side * R(50), 3, 'X') @ P['hd_rest_' + s_]
            T['hd_' + s_].location = hp; T['hd_' + s_].rotation_euler = rot.to_euler()
            P['arm'].pose.bones['hand_' + s_].constraints['Copy Rotation'].influence = 0.0   # hanging hands follow the forearm
            relax(P, s_)
            T['el_' + s_].location = Vector((-0.4, side * 0.5, rest['lowerarm_' + s_].z))

PHONE = (0.075, 0.155, 0.009)       # real phone: width, height, thickness (m)
GRIP_Y, GRIP_Z = 0.098, 0.027       # phone centre in the hand bone's frame (from the wrist: along the hand, out of the palm)

def add_phone(P, side='r', screen_mat=None, body_mat=None):
    """a real-size phone in the palm of <side> hand: bone-parented, long axis along the hand, screen away from the palm"""
    arm = P['arm']; nm = arm.name + '_phone'
    me = bpy.data.meshes.new(nm)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= PHONE[0]; v.co.y *= PHONE[1]; v.co.z *= PHONE[2]
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6], offset=0.008, segments=4, affect='EDGES')
    bm.to_mesh(me); bm.free()
    ph = bpy.data.objects.new(nm, me); P['col'].objects.link(ph)
    for f in me.polygons: f.use_smooth = True
    if body_mat is None:
        body_mat = bpy.data.materials.new(nm + '_m'); body_mat.use_nodes = True
        b = body_mat.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.02, 0.02, 0.025, 1)
        b.inputs['Roughness'].default_value = 0.3; b.inputs['Metallic'].default_value = 0.6
    me.materials.append(body_mat)
    ph.parent = arm; ph.parent_type = 'BONE'; ph.parent_bone = 'hand_' + side
    L = arm.data.bones['hand_' + side].length
    # bone space at the tail: y along the hand, +z = out of the palm (MPFB hands: fingers curl and the thumb sits
    # towards +z, measured on the rest pose of every cast member)
    # grip: the phone's back lies on the palm across the hand (its long axis along the hand's x), the fingers wrap its
    # far long edge onto the screen and the thumb rests on the near edge, as people hold a phone to read it
    ph.location = (0.0, GRIP_Y - L, GRIP_Z); ph.rotation_euler = (0, 0, math.radians(-90))
    # screen: a thin plane just off the face that points out of the palm
    bpy.ops.mesh.primitive_plane_add(size=1); sc_ = bpy.context.object; sc_.name = nm + '_scr'
    for v in sc_.data.vertices: v.co.x *= PHONE[0] - 0.008; v.co.y *= PHONE[1] - 0.012
    for c in list(sc_.users_collection): c.objects.unlink(sc_)
    P['col'].objects.link(sc_)
    sc_.parent = ph; sc_.location = (0, 0, PHONE[2] / 2 + 0.0004); sc_.rotation_euler = (0, 0, 0)
    if screen_mat is None:
        screen_mat = bpy.data.materials.new(nm + '_s'); screen_mat.use_nodes = True
        b = screen_mat.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.01, 0.012, 0.02, 1)
        b.inputs['Roughness'].default_value = 0.05; b.inputs['Emission Color'].default_value = (0.55, 0.7, 1.0, 1)
        b.inputs['Emission Strength'].default_value = 0.6
    sc_.data.materials.append(screen_mat)
    P['ph'] = ph; P['screen'] = sc_; P['mesh'] += [ph, sc_]
    return ph

from mathutils import Quaternion
def _curl(P, bone, ang, side):
    """turn a finger bone towards the palm (+z of the hand bone) by ang radians, about the axis across the finger"""
    B = P['arm'].data.bones; b = B[bone]
    n = B['hand_' + side].matrix_local.to_3x3().col[2]
    y = b.matrix_local.to_3x3().col[1]
    ax = y.cross(n)
    if ax.length < 1e-6: return
    ax_l = (b.matrix_local.to_3x3().inverted() @ ax.normalized()).normalized()
    pb = P['arm'].pose.bones[bone]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(ax_l, ang)

def grip(P, side='r', k=1.0):
    """the fingers lie along the phone's back, bend round its far edge and rest their tips on the screen's edge"""
    for f, a1, a2, a3 in (('index', 8, 84, 40), ('middle', 10, 88, 40), ('ring', 12, 90, 42), ('pinky', 14, 92, 44)):
        for j, a in ((1, a1), (2, a2), (3, a3)):
            _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k), side)
    for j, a in ((1, -6), (2, 4), (3, 4)):              # the thumb lies along the near edge, off the screen
        _curl(P, 'thumb_0%d_%s' % (j, side), math.radians(a * k), side)

def relax(P, side, k=0.35):
    """a hanging hand: fingers softly bent"""
    for f in ('index', 'middle', 'ring', 'pinky'):
        for j in (1, 2, 3): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(14 * k * (1 + 0.15 * j)), side)

def look(P, pitch=0.0, yaw=0.0):
    """turn the head: pitch > 0 looks down, yaw > 0 turns to the figure's left (radians); neck takes 40 %"""
    pb = P['arm'].pose.bones
    for b, k in (('neck_01', 0.4), ('head', 0.6)):
        pb[b].rotation_mode = 'XYZ'; pb[b].rotation_euler = (pitch * k, yaw * k, 0)

def eye(P):
    return P['rest']['head'] + Vector((0.09, 0.0, 0.07))

def hold_phone(P, lift=0.0, reach=0.0, side='r', look=True):
    """phone in front of the chest (lift 0..1 raises it towards the face, reach 0..1 pushes it out to show or tap),
    screen square to the eyes; the hand target is set so the phone lands there. Copy-rotation on that hand turns on."""
    rest, T = P['rest'], P['T']
    sgn = -1 if side == 'r' else 1
    sh = rest['upperarm_' + side]
    e = eye(P)
    C = Vector((0.30 + 0.17 * reach, sgn * 0.07, e.z - 0.40 + 0.16 * lift - 0.04 * reach))
    z = (e - C).normalized()                          # the screen (out of the palm, +z) faces the eyes
    across = Vector((0.35, -sgn, 0.12)).normalized()  # fingers point across the body (right hand: to her left)
    y = (across - z * across.dot(z)).normalized()
    x = y.cross(z)                                    # the phone's top (forward and up)
    M3 = Matrix((x, y, z)).transposed()
    hd = T['hd_' + side]
    hd.location = C - y * GRIP_Y - z * GRIP_Z
    hd.rotation_euler = M3.to_euler()
    P['arm'].pose.bones['hand_' + side].constraints['Copy Rotation'].influence = 1.0
    T['el_' + side].location = Vector((-0.25, sgn * 0.55, sh.z - 0.5))
    grip(P, side)
