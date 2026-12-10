"""pipeline3d/humans/human.py: real human figures for the Blender Reels (test, Dec 2026).

The people are MakeHuman bodies made with MPFB (CC0 assets: body, clothes, hair, skins, eyes), generated once in the
cloud by make_humans.py into one library file, humans.blend, with a game-engine rig. Nothing is installed on the PC:
the PC only appends from humans.blend like any other asset (AFK_HUMANS, default <afk-assets>/humans/humans.blend).

A human uses the same calls as a pawn, so a shot can swap one for the other:
    P = human.build('her', 'pax_f', style='real', jacket='#f6c419')
    human.pose(P, loc, face, t=t, walk_k=0..1, speed=1.25)      # root at the feet, faces +x at face=0 (like pose_pawn)
    human.hold_phone(P, lift=0..1, reach=0..1)                  # right hand holds the phone, screen to the face
The walk is real motion capture (CMU, see mocap.py) applied by FK, phase locked to the distance walked so the planted
foot stays put; arms swing, hang ('still') or go on IK ('keep', hold_phone). Inspectors: dress_inspector(P, 'bus' |
'metro' | 'train'). Styles: 'real' (skin with subsurface, textured clothes) and 'vinyl' (one smooth colour per surface).
"""
import bpy, os, math
from mathutils import Vector, Matrix, Euler, Quaternion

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

def pose(P, loc, face=0.0, t=0.0, walk_k=0.0, speed=1.25, bob=None, tilt=0.0, vis=1.0, arms='swing', dist=None, gait='walk'):
    """root at loc facing face (radians, 0 = +x). walk_k 0..1 blends from standing to the motion-capture walk at
    <speed> m/s. The gait's phase follows the distance walked (dist, default speed * t), so pass the same distance
    you move loc by and the planted foot stays put. arms: 'swing' (the actor's arm swing), 'still' (hang relaxed), or
    'keep' (arms on IK, e.g. after hold_phone)."""
    P['root'].location = loc; P['root'].rotation_euler = (0, 0, face)
    s = max(vis, 1e-4); P['root'].scale = (s, s, s)
    _fk_setup(P)
    mo = motion(gait)
    cyc_m = mo['stride_per_leg'] * P['leg']               # metres per full cycle (two steps) on our legs
    d = speed * t if dist is None else dist
    phase = d / cyc_m
    _limbs_fk(P, legs=True, arms=(arms != 'keep'))
    off, M = walk_fk(P, phase, walk_k, arms=(arms == 'swing'), tilt=tilt, name=gait)
    if arms == 'still': _arms_still(P, M)
    if arms != 'keep':
        for s_ in ('l', 'r'): relax(P, s_)
    P['body'].location = off if bob is None else (off.x, off.y, off.z + bob)
    P['body'].rotation_euler = (0, tilt, 0)

def _arms_still(P, M):
    """hanging arms while the legs walk (hands in pockets later): re-run only the arm bones with k = 0"""
    M0, par, pb = P['M0'], P['par'], P['arm'].pose.bones
    for b in P['order']:
        nb = b.rsplit('_', 1)[0]
        if nb not in ('upperarm', 'lowerarm', 'hand'): continue
        p = par[b]
        prop = M[p] @ M0[p].inverted() @ M0[b]
        cur = prop.to_3x3().col[1].normalized()
        r3 = cur.rotation_difference(P['stand'][b]).to_matrix() @ prop.to_3x3()
        prop = Matrix.Translation(prop.translation) @ r3.to_4x4()
        if nb == 'hand': prop = _twist(prop, _twist_angle(prop.to_3x3(), _palm_in(b[-1])))
        M[b] = prop
        pb[b].matrix_basis = (M0[p].inverted() @ M0[b]).inverted() @ M[p].inverted() @ prop

# ---------- motion capture walk (FK) ----------
# The walk is real motion capture (CMU Graphics Lab, free to copy and modify), turned by mocap.py into one seamless
# cycle of segment directions. Each frame, every leg / arm bone is swung (no twist added) so it points where the
# actor's segment pointed; the spine, clavicles and pelvis copy the actor's movement around their own rest pose.
# The phase follows distance walked (stride scaled to our leg length), so the planted foot stays put, and the body
# drops until the lowest heel / ball / toe touches the floor.
import json
_MOTIONS = {}
def motion(name='walk'):
    if name not in _MOTIONS:
        d = json.load(open(os.path.join(HERE, 'motions', name + '.json')))
        F = d['frames']
        def mean(k):
            v = Vector((0, 0, 0))
            for f in F: v += Vector(f[k])
            return v.normalized()
        d['mean'] = {k: mean(k) for k in F[0] if k != 'pelvis_off'}
        _MOTIONS[name] = d
    return _MOTIONS[name]

LIMB = ('thigh', 'calf', 'foot', 'ball', 'upperarm', 'lowerarm', 'hand')
DELTA = ('spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r')

def _fk_setup(P):
    if 'M0' in P: return
    arm = P['arm']; B = arm.data.bones
    Rz = Matrix.Rotation(R(90), 4, 'Z')
    P['M0'] = {b.name: Rz @ b.matrix_local for b in B}
    depth = lambda b: 0 if b.parent is None else 1 + depth(b.parent)
    P['order'] = [b.name for b in sorted(B, key=depth)]
    P['par'] = {b.name: (b.parent.name if b.parent else None) for b in B}
    M0 = P['M0']
    leg = (P['rest']['calf_l'] - P['rest']['thigh_l']).length + (P['rest']['foot_l'] - P['rest']['calf_l']).length
    P['leg'] = leg
    # floor contact points in the bone that carries them: heel and ball under the foot bone, toe tip under the ball
    pts = []
    for s in ('l', 'r'):
        a = P['rest']['foot_' + s]; bl = P['rest']['ball_' + s]; tp = P['rest_tail']['ball_' + s]
        back = (a - bl); back.z = 0; back = back.normalized()
        for bone, p in (('foot_' + s, Vector((a.x, a.y, 0)) + back * 0.035), ('foot_' + s, Vector((bl.x, bl.y, 0))),
                        ('ball_' + s, Vector((tp.x, tp.y, 0)))):
            pts.append((bone, M0[bone].inverted() @ p))
    P['contacts'] = pts
    # standing directions: legs as built, arms hanging relaxed (the actor's average arm while walking)
    mo = motion()
    st = {}
    for b in ('thigh', 'calf', 'foot', 'ball'):
        for s in ('l', 'r'): st[b + '_' + s] = (P['rest_tail'][b + '_' + s] - P['rest'][b + '_' + s]).normalized()
    for b in ('upperarm', 'lowerarm', 'hand'):
        for s in ('l', 'r'):
            v = mo['mean'][b + '_' + s].copy(); v.x *= 0.4; st[b + '_' + s] = v.normalized()
    P['stand'] = st

def _palm_in(side):
    return Vector((-0.3, -1.0 if side == 'l' else 1.0, 0.0)).normalized()     # towards the thigh, a little back

def _twist_angle(r3, want):
    """angle about the bone's y axis that turns its +z (the palm) as close as possible to <want>"""
    y = r3.col[1].normalized(); z = r3.col[2]
    w = want - y * want.dot(y)
    if w.length < 1e-6: return 0.0
    w.normalize()
    return math.atan2(y.dot(z.cross(w)), z.dot(w))

def _twist(m4, ang):
    y = m4.to_3x3().col[1].normalized()
    r3 = Matrix.Rotation(ang, 3, y) @ m4.to_3x3()
    return Matrix.Translation(m4.translation) @ r3.to_4x4()

def _blend(a, b, k):
    q = a.rotation_difference(b)
    return Quaternion().slerp(q, k) @ a

def walk_fk(P, phase, k, arms=True, lean=0.05, tilt=0.0, name='walk', _table=False):
    """pose legs (and arms) from the mocap cycle at phase (0..1 = one full cycle), blended k from standing. Sets the
    bones' matrix_basis directly; returns (body offset x, y, z) in figure space."""
    _fk_setup(P)
    if not _table: _ztable(P, name, tilt)                 # build the floor table first (it poses the rig itself)
    mo = motion(name); F = mo['frames']; n = len(F)
    x = (phase % 1.0) * n; i = int(x) % n; w = x - int(x); j = (i + 1) % n
    fr = {key: (Vector(F[i][key]) * (1 - w) + Vector(F[j][key]) * w) for key in F[i]}
    M0, par, pb = P['M0'], P['par'], P['arm'].pose.bones
    tgt = {}
    for b in LIMB:
        if not arms and b in ('upperarm', 'lowerarm', 'hand'): continue
        for s in ('l', 'r'):
            key = b + '_' + s
            tgt[key] = _blend(P['stand'][key], fr[key].normalized(), k)
    for key in DELTA:
        rest_dir = (P['rest_tail'][key] - P['rest'][key]).normalized()
        q = Quaternion().slerp(mo['mean'][key].rotation_difference(fr[key].normalized()), k)
        d = q @ rest_dir
        if key == 'spine_01': d = Matrix.Rotation(lean * k, 3, 'Y') @ d
        tgt[key] = d
    # pelvis: the actor's hip line turn and roll around its average
    lm = mo['mean']['pelvis_left']; lc = fr['pelvis_left'].normalized()
    qp = Quaternion().slerp(lm.rotation_difference(lc), k)
    M = {}
    for b in P['order']:
        p = par[b]
        prop = M0[b].copy() if p is None else M[p] @ M0[p].inverted() @ M0[b]
        if b == 'pelvis':
            r3 = qp.to_matrix() @ prop.to_3x3()
            prop = Matrix.Translation(prop.translation) @ r3.to_4x4()
        elif b in tgt:
            cur = prop.to_3x3().col[1].normalized()
            r3 = cur.rotation_difference(tgt[b]).to_matrix() @ prop.to_3x3()
            prop = Matrix.Translation(prop.translation) @ r3.to_4x4()
            sd = b[-1]
            if b.startswith('lowerarm_') and ('hand_' + sd) in tgt:
                # palms face the thighs: the forearm takes half the turn, the wrist the rest (no candy-wrapper wrist)
                hp = prop @ M0[b].inverted() @ M0['hand_' + sd]
                hc = hp.to_3x3().col[1].normalized()
                h3 = hc.rotation_difference(tgt['hand_' + sd]).to_matrix() @ hp.to_3x3()
                prop = _twist(prop, 0.5 * _twist_angle(h3, _palm_in(sd)))
            elif b.startswith('hand_'):
                prop = _twist(prop, _twist_angle(prop.to_3x3(), _palm_in(sd)))
        M[b] = prop
        if b in tgt or b == 'pelvis':
            rel = M0[b] if p is None else M0[p].inverted() @ M0[b]
            base = Matrix.Identity(4) if p is None else M[p]
            pb[b].matrix_basis = rel.inverted() @ base.inverted() @ prop
    # floor: drop the body until the lowest contact point touches z = 0. At full walk a smoothed table over the cycle
    # is used: the raw lowest point jumps when contact passes from heel to toe, which shows as a jolt in the head
    Rb = Matrix.Rotation(tilt, 3, 'Y')
    zmin = min((Rb @ (M[bn] @ lp)).z for bn, lp in P['contacts'])
    if not _table:
        tab = _ztable(P, name, tilt)
        u = (phase % 1.0) * len(tab); a = int(u) % len(tab); w_ = u - int(u)
        zt = tab[a] * (1 - w_) + tab[(a + 1) % len(tab)] * w_
        zmin = zmin * (1 - k) + zt * k
    off = fr['pelvis_off'] * P['leg'] * k
    return Vector((off.x, off.y, -zmin)), M

def _ztable(P, name, tilt, n=96, sigma=3.0):
    key = (name, round(tilt, 3)); T = P.setdefault('ztab', {})
    if key not in T:
        raw = [walk_fk(P, i / n, 1.0, arms=False, tilt=tilt, name=name, _table=True)[0].z * -1 for i in range(n)]
        r = int(3 * sigma); wts = [math.exp(-0.5 * (j / sigma) ** 2) for j in range(-r, r + 1)]
        T[key] = [sum(raw[(i + j) % n] * wts[j + r] for j in range(-r, r + 1)) / sum(wts) for i in range(n)]
    return T[key]

def _limbs_fk(P, legs=True, arms=True):
    """switch the IK constraints off where FK drives the bones"""
    pb = P['arm'].pose.bones
    for s in ('l', 'r'):
        if legs:
            pb['calf_' + s].constraints['IK'].influence = 0.0; pb['foot_' + s].constraints['Copy Rotation'].influence = 0.0
        pb['lowerarm_' + s].constraints['IK'].influence = 0.0 if arms else 1.0
        if arms: pb['hand_' + s].constraints['Copy Rotation'].influence = 0.0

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

def relax(P, side, k=1.0):
    """a hanging hand: fingers softly curled, more towards the little finger, thumb resting along the index"""
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        for j, a in ((1, 14), (2, 26), (3, 18)): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k * (1 + 0.12 * i)), side)
    for j, a in ((1, 6), (2, 10), (3, 12)): _curl(P, 'thumb_0%d_%s' % (j, side), math.radians(a * k), side)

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
    pb = P['arm'].pose.bones
    for b in ('upperarm_', 'lowerarm_', 'hand_'): pb[b + side].matrix_basis = Matrix.Identity(4)   # IK starts from rest
    pb['lowerarm_' + side].constraints['IK'].influence = 1.0
    pb['hand_' + side].constraints['Copy Rotation'].influence = 1.0
    T['el_' + side].location = Vector((-0.25, sgn * 0.55, sh.z - 0.5))
    grip(P, side)

# ---------- inspectors (generic Danish look, no logos) ----------
# Research 10 Dec 2026 (photos of DSB, Metro and Movia staff): bus (Movia) controllers wear black padded or softshell
# jackets, black trousers, a light-blue shirt, a yellow ID card on the chest and a body camera with a yellow tag, and
# carry a handheld scanner; no cap. Metro stewards: light-blue shirt, black vest, no cap. Train (DSB) staff: navy
# jacket, light-blue shirt, navy tie, some in a navy peaked cap. We copy none of the logos or exact garments: cast
# 'insp_b' (black quilted jacket) for bus and metro, cast 'insp' (navy suit) for train, plus these props.
def _mat(name, hexcol, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; m['afk_pro'] = 1
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = _srgb(hexcol)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = _srgb(emit); b.inputs['Emission Strength'].default_value = 2.0
    return m

def _box(P, name, size, mat, bevel=0.002):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
    bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); P['col'].objects.link(o); P['mesh'].append(o)
    return o

def _on_bone(P, o, bone, M_fig):
    """parent o to <bone> so that at the rest pose it sits at M_fig (figure space)"""
    arm = P['arm']; b = arm.data.bones[bone]
    A = Matrix.Rotation(R(-90), 4, 'Z') @ M_fig                      # figure -> armature space
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted() @ A

def _chest_hit(P, y, z):
    """front surface of the clothes at (y, z) in figure space, at the rest pose (ray from the front)"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    o_ = Vector((1.0, y, z)); d_ = Vector((-1, 0, 0))
    for o in P['mesh']:
        if o.type != 'MESH' or _kind(o) not in ('garment', 'skin'): continue
        Mw = P['body'].matrix_world.inverted() @ o.matrix_world
        t = BVHTree.FromObject(o, dg)
        loc, nrm, i, dist = t.ray_cast(Mw.inverted() @ o_, (Mw.inverted().to_3x3() @ d_).normalized())
        if loc is not None:
            p = Mw @ loc
            if best is None or p.x > best.x: best = p
    return best

def dress_inspector(P, kind='bus', cap=None):
    """props for an inspector: chest ID card and body camera (bus / metro), navy peaked cap (train, or cap=True)"""
    bpy.context.view_layer.update()
    r = P['rest']; chest_z = r['spine_03'].z + 0.6 * (r['neck_01'].z - r['spine_03'].z)
    sh = abs(r['upperarm_l'].y)
    if kind in ('bus', 'metro'):
        # yellow ID card on the left breast (generic: yellow card, photo field, name lines; no logo)
        y = 0.45 * sh; z = chest_z - 0.07; p = _chest_hit(P, y, z) or Vector((0.14, y, z))
        card = _box(P, P['arm'].name + '_idcard', (0.003, 0.054, 0.086), _mat('afk_idcard', '#f2c230', 0.45), 0.0015)
        _on_bone(P, card, 'spine_03', Matrix.Translation(p + Vector((0.004, 0, 0))) @ Matrix.Rotation(R(-8), 4, 'Y'))
        ph = _box(P, P['arm'].name + '_idphoto', (0.001, 0.02, 0.025), _mat('afk_idwhite', '#f4f2ec', 0.6), 0.0)
        ph.parent = card; ph.location = (0.0018, 0.012, 0.018)
        for k_ in range(3):
            ln = _box(P, P['arm'].name + '_idline%d' % k_, (0.001, 0.034, 0.003), _mat('afk_iddark', '#2a2a2e', 0.6), 0.0)
            ln.parent = card; ln.location = (0.0018, 0.0, -0.012 - 0.008 * k_)
        clip = _box(P, P['arm'].name + '_idclip', (0.006, 0.014, 0.01), _mat('afk_clip', '#1a1a1c', 0.4), 0.001)
        clip.parent = card; clip.location = (0.0, 0.0, 0.047)
        # body camera on the right breast: black body, lens, a small red light, yellow "recording" tag (no text)
        y = -0.42 * sh; z = chest_z - 0.03; p = _chest_hit(P, y, z) or Vector((0.14, y, z))
        cam = _box(P, P['arm'].name + '_bodycam', (0.028, 0.056, 0.086), _mat('afk_cam', '#111214', 0.35), 0.006)
        _on_bone(P, cam, 'spine_03', Matrix.Translation(p + Vector((0.016, 0, 0))) @ Matrix.Rotation(R(-8), 4, 'Y'))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.011, depth=0.006, vertices=24); ln = bpy.context.object
        for c in list(ln.users_collection): c.objects.unlink(ln)
        P['col'].objects.link(ln); ln.data.materials.append(_mat('afk_lens', '#050608', 0.05, 0.3))
        ln.parent = cam; ln.location = (0.015, 0.0, 0.018); ln.rotation_euler = (0, R(90), 0); P['mesh'].append(ln)
        led = _box(P, P['arm'].name + '_led', (0.002, 0.004, 0.004), _mat('afk_led', '#ff2a1a', 0.3, emit='#ff2a1a'), 0.0)
        led.parent = cam; led.location = (0.0145, 0.018, 0.034)
        tag = _box(P, P['arm'].name + '_camtag', (0.002, 0.05, 0.022), _mat('afk_tag', '#f2c230', 0.5), 0.0)
        tag.parent = cam; tag.location = (0.0145, 0.0, -0.026)
        P['idcard'] = card; P['bodycam'] = cam
    if cap or (cap is None and kind == 'train'):
        _cap(P)
    P['insp_kind'] = kind

def _cap(P):
    """a navy peaked cap (generic: navy crown, black visor, small plain metal badge)"""
    h = P['head']; nav = _mat('afk_capnavy', '#1b2333', 0.6); blk = _mat('afk_capvisor', '#0c0d10', 0.25)
    met = _mat('afk_capbadge', '#b9b6ae', 0.3, 0.9)
    def cyl(nm, r_, d_, loc, mat, rot):
        bpy.ops.mesh.primitive_cylinder_add(radius=r_, depth=d_, vertices=40); o = bpy.context.object; o.name = P['arm'].name + nm
        for c in list(o.users_collection): c.objects.unlink(o)
        P['col'].objects.link(o); o.data.materials.append(mat); o.parent = h; o.location = loc; o.rotation_euler = rot
        for f in o.data.polygons: f.use_smooth = True
        P['mesh'].append(o); return o
    # measure the head in the head bone's frame (y up the head, z forward): top of the hair and the skull's width
    arm = P['arm']; hb = arm.data.bones['head']; Mi = (Matrix.Rotation(R(90), 4, 'Z') @ hb.matrix_local).inverted()
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in P['mesh']:
        if o.type != 'MESH' or _kind(o) not in ('hair', 'skin'): continue
        ev = o.evaluated_get(dg); Mo = P['body'].matrix_world.inverted() @ o.matrix_world
        pts += [Mi @ (Mo @ v.co) for v in ev.data.vertices]
    top = max(p.y for p in pts if p.xz.length < 0.12)
    rad = max(p.xz.length for p in pts if top - 0.07 < p.y < top - 0.04 and _kind is not None) if pts else 0.095
    rad = min(max(rad, 0.085), 0.11) + 0.004
    yb = top - 0.060                                    # the band sits down over the skull, the visor just above the brows
    cyl('_cap_band', rad, 0.05, (0, yb, 0.0), nav, (R(-86), 0, 0))
    cyl('_cap_top', rad + 0.012, 0.026, (0, yb + 0.036, -0.008), nav, (R(-94), 0, 0))
    v = cyl('_cap_visor', rad * 0.78, 0.007, (0, yb - 0.02, rad * 0.9), blk, (R(-72), 0, 0)); v.scale = (1.15, 0.8, 1)
    b = _box(P, P['arm'].name + '_cap_badge', (0.022, 0.015, 0.004), met, 0.001); b.parent = h; b.location = (0, yb + 0.005, rad + 0.002)
    P['cap_top'] = top
