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
    P['own'] = list(P['mesh'])                              # the character's own meshes (props get added to 'mesh')
    for o in P['mesh']:
        for s in o.material_slots:
            if s.material and s.material.users > 1:
                s.material = s.material.copy()           # each figure owns its materials (tints differ)
            if s.material: s.material['afk_pro'] = 1      # look.py leaves these alone (they are physically based already)
    # names of the parts
    for o in P['mesh']:
        if _base(o.name).split('.')[-1].startswith('body'): P['skin'] = o
    P['head_bone'] = 'head'
    P['head'] = _empty(name + '_head', None)              # follows the head bone (camera targets, card frames)
    c = P['head'].constraints.new('CHILD_OF'); c.target = arm; c.subtarget = 'head'
    c.inverse_matrix = Matrix.Identity(4); c.set_inverse_pending = False
    P['head'].location = (0, 0, 0)
    _rig(P, name)
    style_apply(P, style, tints or {})
    if PRO: pro_materials(P)
    if CUFFS: fill_openings(P)
    if FACE:
        import face; face.setup(P)
    return P

# ---- skin inside the cuffs (22 Dec 2026). The library hides every bit of skin that lies under a garment, so skin never
# pokes through cloth. It hides it right up to the edge of the sleeve, though, and a cuff is wider than a wrist: a camera
# that looks along a raised forearm (the card-in-hand shot every Reel opens on) sees a black hole between cuff and
# wrist. fill_openings() shows a band of forearm skin inside each sleeve again and pulls it in by a few millimetres so
# it stays clear of the cloth. Opt-in: human.CUFFS = True or AFK_HUMAN_CUFFS=1 (the waiting videos were approved without).
CUFFS = os.environ.get('AFK_HUMAN_CUFFS', '0') == '1'
ARM_BONES = ('lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thumb_01_l', 'thumb_01_r')         # the thumb's root reaches up under the cuff on some of the cast (a hole there until 23 Dec 2026)
NECK_BONES = ('neck_01', 'head', 'spine_03', 'clavicle_l', 'clavicle_r')
def fill_neck(P, depth=0.10, pull=0.006):
    """the same for the collar: skin down to `depth` metres below the visible neck, so a camera that looks down into a collar
    (Reel 22's inspector from behind, 22 Dec 2026) sees neck and shoulders, not a black hole. Call it after build()."""
    return fill_openings(P, depth, pull, NECK_BONES, 'afk_neck_skin')
def fill_openings(P, wrist=0.07, pull=0.004, region=ARM_BONES, tag='afk_cuff_skin'):
    """un-hide the forearm skin within `wrist` metres (along the surface) of the visible hand and wrist, on both arms,
    except where a sleeve is tighter than the arm (cloth beneath the skin in the rest pose: those stay hidden).
    Returns the number of skin vertices shown again (also in P['cuff_skin']). checks.cuff_poke(P) tests a pose."""
    import heapq
    from mathutils.bvhtree import BVHTree
    o = P.get('skin')
    if o is None: return 0
    me = o.data; gi = {g.name: g.index for g in o.vertex_groups}
    dels = [g for g in o.vertex_groups if g.name.startswith('Delete.')]; di = {g.index for g in dels}
    key = tag[4:]; arm_g = {gi[n] for n in region if n in gi}; bones = {b.name for b in P['arm'].data.bones}
    bone_g = {i for n, i in gi.items() if n in bones}
    hidden = set(); fore = set()
    for v in me.vertices:
        best = (0.0, -1)
        for g in v.groups:
            if g.group in di and g.weight > 0.0: hidden.add(v.index)
            if g.group in bone_g and g.weight > best[0]: best = (g.weight, g.group)
        if best[1] in arm_g: fore.add(v.index)                  # skin that follows a forearm or a hand
    # the body as built (its shape keys applied, no modifiers) and the garments around it, in the rest pose
    saved = [(m, m.show_viewport) for m in o.modifiers]
    for m, _ in saved: m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg); em = ev.to_mesh(); mw = o.matrix_world.copy(); n3 = mw.to_3x3()
    co = [mw @ v.co for v in em.vertices]; nr = [(n3 @ v.normal).normalized() for v in em.vertices]; ev.to_mesh_clear()
    for m, sv in saved: m.show_viewport = sv
    if len(co) != len(me.vertices): P[key] = 0; return 0
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); trees = []
    for g in P['own']:
        if g is o or _kind(g) != 'garment': continue
        e = g.evaluated_get(dg); gm = e.to_mesh(); gw = g.matrix_world
        trees.append(BVHTree.FromPolygons([gw @ v.co for v in gm.vertices], [tuple(q.vertices) for q in gm.polygons])); e.to_mesh_clear()
    nb = {}
    for e in me.edges:
        a, b = e.vertices; L = (co[a] - co[b]).length
        nb.setdefault(a, []).append((b, L)); nb.setdefault(b, []).append((a, L))
    dist = {i: 0.0 for i in fore if i not in hidden}; heap = [(0.0, i) for i in dist]; heapq.heapify(heap)
    while heap:
        d, i = heapq.heappop(heap)
        if d > dist.get(i, 1e9): continue
        for j, L in nb.get(i, ()):
            if j not in fore or j not in hidden: continue
            nd = d + L
            if nd <= wrist and nd < dist.get(j, 1e9): dist[j] = nd; heapq.heappush(heap, (nd, j))
    def under_cloth(i, pull):      # once pulled in, is there still cloth beneath this bit of skin?
        k = pull * min(1.0, dist[i] / 0.015); q = co[i] - nr[i] * k
        return any(t.ray_cast(q + nr[i] * 0.002, -nr[i], 0.02)[0] is not None for t in trees)
    tight = {i for i, d in dist.items() if d > 0.0 and under_cloth(i, pull)}
    tight |= {j for i in tight for j, _ in nb.get(i, ())}       # and the ring around them: the cloth crosses between vertices
    far = {}                                                    # where a stiff cuff lies closer to the wrist (the inspectors' suits: a hole beside the thumb until 23 Dec 2026) the skin is pulled in two or three times as far
    for f in (2.0, 3.0):
        t2 = {i for i in tight if dist.get(i, 0.0) > 0.0 and i not in far and under_cloth(i, f * pull)}; t2 |= {j for i in t2 for j, _ in nb.get(i, ()) if j not in far}
        far.update({i: f for i in tight if dist.get(i, 0.0) > 0.0 and i not in far and i not in t2})
    show = [i for i, d in dist.items() if d > 0.0 and (i not in tight or i in far)]; top = max(far.values(), default=1.0)
    if not show: P[key] = 0; return 0
    for g in dels: g.remove(show)
    vg = o.vertex_groups.get(tag) or o.vertex_groups.new(name=tag)
    for i in show: vg.add([i], min(1.0, dist[i] / 0.015) * far.get(i, 1.0) / top, 'REPLACE')      # eases in over the first 15 mm inside the cuff
    md = o.modifiers.get(tag) or o.modifiers.new(tag, 'DISPLACE')
    md.direction = 'NORMAL'; md.mid_level = 0.0; md.strength = -pull * top; md.vertex_group = tag
    o[tag + '_top'] = top                                     # (checks.cuff_poke: a weight of 1 / top is a pull of `pull`)
    k = next((i for i, m in enumerate(o.modifiers) if m.type == 'ARMATURE'), -1)
    o.modifiers.move(o.modifiers.find(md.name), k + 1)       # right after the armature, before the masks and the subdivision
    P[key] = len(show); return len(show)

# ---- clothes under clothes (23 Dec 2026). Each garment follows the bones on its own, so on a striding leg the shaft of a shoe
# comes through the trouser leg (pale ovals above the heel) and on a turning hip the waistband comes through the sweater
# (dark marks above the hem): Reel 22's bus stop shots on the PC. The library only hides what already shows in the rest pose.
def _layer_rank(o):
    n = _base(o.name).lower()
    return 0 if any(w in n for w in ('shoes', 'boots', 'flats')) else 1 if any(w in n for w in ('pants', 'jeans', 'skirt')) else 2
def tuck_layers(P, keep=0.03, pull=0.012, reach=0.06, waist=None, waist_pull=None):
    """hide what a shoe or a pair of trousers has under the next garment out, except the last `keep` metres before that
    garment's edge, which are drawn in by `pull` instead (so no gap opens when a hem lifts). waist: `keep` for trousers and
    skirts under a top (waist_pull: their `pull`); a running figure lifts the sweater more than 3 cm and shows a gap (Reel 25). Opt-in, call it after build();
    tuck_show(P, on) switches it per shot. checks.layer_poke(P, cam) tests a pose. Returns {garment: hidden vertices}."""
    import heapq
    from mathutils.bvhtree import BVHTree
    gs = [o for o in P['own'] if _kind(o) == 'garment']; out = {}
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); tree = {}
    for g in gs:
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = g.matrix_world
        tree[g] = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(q.vertices) for q in me.polygons]); e.to_mesh_clear()
    for g in gs:
        over = [tree[h] for h in gs if _layer_rank(h) > _layer_rank(g)]
        if not over: continue
        saved = [(m, m.show_viewport) for m in g.modifiers]
        for m, _ in saved: m.show_viewport = False
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = g.evaluated_get(dg); me = e.to_mesh(); mw = g.matrix_world.copy(); n3 = mw.to_3x3()
        co = [mw @ v.co for v in me.vertices]; nr = [(n3 @ v.normal).normalized() for v in me.vertices]; e.to_mesh_clear()
        for m, sv in saved: m.show_viewport = sv
        cov = {i for i in range(len(co)) if any(t.ray_cast(co[i] - nr[i] * 0.001, nr[i], reach)[0] is not None or t.ray_cast(co[i] + nr[i] * 0.001, -nr[i], 0.015)[0] is not None for t in over)}
        nb = {}
        for ed in g.data.edges:
            a, b = ed.vertices; L = (co[a] - co[b]).length
            nb.setdefault(a, []).append((b, L)); nb.setdefault(b, []).append((a, L))
        dist = {i: 0.0 for i in range(len(co)) if i not in cov}; heap = [(0.0, i) for i in dist]; heapq.heapify(heap)
        while heap:                                             # how far under the cloth, along the inner garment
            d, i = heapq.heappop(heap)
            if d > dist.get(i, 1e9): continue
            for j, L in nb.get(i, ()):
                if j in cov and d + L < dist.get(j, 1e9): dist[j] = d + L; heapq.heappush(heap, (d + L, j))
        kp = waist if waist and _layer_rank(g) == 1 else keep
        inner = set()
        if kp is not keep and cov:                              # the lining faces the body, so drawing it in would push it out: hide it
            c = sum((co[i] for i in cov), Vector((0, 0, 0))) / len(cov)
            inner = {i for i in cov if dist.get(i, 1e9) > 0.01 and Vector((nr[i].x, nr[i].y)).dot(Vector((co[i].x - c.x, co[i].y - c.y))) < 0.0}
        deep = [i for i in cov if dist.get(i, 1e9) > kp or i in inner]; near = [i for i in cov if 0.0 < dist.get(i, 1e9) <= kp and i not in inner]
        vm = g.vertex_groups.new(name='afk_tuck_hide'); vp = g.vertex_groups.new(name='afk_tuck_pull')
        if deep: vm.add(deep, 1.0, 'REPLACE')
        for i in near: vp.add([i], min(1.0, dist[i] / 0.012), 'REPLACE')
        if deep: vp.add(deep, 1.0, 'REPLACE')
        if kp is not keep:                                       # the library's own cut (what the rest pose covers) left a notch at the hip
            P['tuck_cut'] = P.get('tuck_cut', []) + [(g, m.name) for m in g.modifiers if m.name.startswith('Delete.layer')]
        k = next((i for i, m in enumerate(g.modifiers) if m.type == 'ARMATURE'), -1)
        if deep:
            md = g.modifiers.new('afk_tuck_hide', 'MASK'); md.vertex_group = vm.name; md.invert_vertex_group = True; g.modifiers.move(g.modifiers.find(md.name), k + 1)
        md = g.modifiers.new('afk_tuck_pull', 'DISPLACE'); md.direction = 'NORMAL'; md.mid_level = 0.0; md.strength = -(waist_pull if waist_pull and _layer_rank(g) == 1 else pull); md.vertex_group = vp.name
        g.modifiers.move(g.modifiers.find(md.name), k + 1); out[_base(g.name)] = len(deep)
    P['tuck'] = out; tuck_show(P, True); return out
def tuck_show(P, on):
    """switch tuck_layers on or off for a shot (off = the figure exactly as before)"""
    for g in P['own']:
        for m in g.modifiers:
            if m.name.startswith('afk_tuck') and m.show_render != on: m.show_render = on; m.show_viewport = on
    for g, n in P.get('tuck_cut', ()):
        m = g.modifiers[n]
        if m.show_render == on: m.show_render = not on; m.show_viewport = not on

# ---- material pass for people (22 Dec 2026). look.py skips every figure material (afk_pro), so what MPFB ships is what
# renders. Three of its defaults show badly under the pro look; pro_materials() repairs them at build():
#   eyes     the eyeball sits inside a clear refractive shell. look.enable() turns refractive caustics off, and then no
#            light reaches the iris or the white: black eyes in every Cycles render. The shell becomes Transparent +
#            a sharp glossy highlight (Fresnel, IOR 1.376), so every lamp lights the eye whatever the render settings.
#            One iris colour per cast member (all 16 shipped the same bright blue) and an off-white sclera.
#   clothes  wool and cotton get a rough surface with a little sheen; a normal-map image wired into a Bump node's
#            Height (the fisherman sweater's black speckle) goes through a Normal Map node instead.
#   hair     less matte, anisotropic, with a strand bump from the hair texture's own light and dark.
# human.PRO = False (or AFK_HUMAN_PRO=0) gives the old materials for an A/B still.
PRO = os.environ.get('AFK_HUMAN_PRO', '1') != '0'
_IRIS = {   # linear RGB: (main colour, second colour)
    'blue':  ((0.10, 0.24, 0.42), (0.05, 0.09, 0.20)),
    'grey':  ((0.20, 0.27, 0.32), (0.08, 0.11, 0.14)),
    'green': ((0.13, 0.22, 0.12), (0.07, 0.10, 0.05)),
    'hazel': ((0.22, 0.14, 0.05), (0.10, 0.10, 0.04)),
    'brown': ((0.13, 0.06, 0.025), (0.05, 0.025, 0.012)),
    'dark':  ((0.05, 0.025, 0.012), (0.02, 0.012, 0.008)),
}
EYES = {'pax_f': 'grey', 'pax_m': 'hazel', 'insp': 'dark', 'insp_f': 'green', 'insp_b': 'brown', 'kid_10': 'blue',
        'kid_7': 'brown', 'kid_5': 'grey', 'teen_m': 'green', 'teen_f': 'dark', 'com_f': 'hazel', 'com_m': 'dark',
        'driver': 'dark', 'pax_f2': 'dark', 'pax_m2': 'dark', 'old_f': 'blue'}
SCLERA = (0.82, 0.80, 0.77, 1.0)
_WOOL = ('sweater', 'suit', 'shirt', 'jacket', 'top')
_SHOE = ('shoes', 'boots', 'flats')

def _princ(nt):
    return next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)

def _eye_pro(m, char):
    g = next((n for n in m.node_tree.nodes if n.type == 'GROUP' and n.node_tree), None)
    if g is None: return False
    nt = g.node_tree; b = _princ(nt); eci = nt.nodes.get('EyeCoordinateInfo')
    out = next((n for n in nt.nodes if n.type == 'GROUP_OUTPUT'), None)
    if b is None or eci is None or out is None: return False
    if not nt.get('afk_eye_pro'):                 # the node tree can be shared by several figures: rewire it once
        for l in list(b.inputs['Transmission Weight'].links): nt.links.remove(l)
        b.inputs['Transmission Weight'].default_value = 0.0
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
        fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.376
        shell = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(fr.outputs[0], shell.inputs[0]); nt.links.new(tr.outputs[0], shell.inputs[1]); nt.links.new(gl.outputs[0], shell.inputs[2])
        mix = nt.nodes.new('ShaderNodeMixShader')       # IsInRange: 0 = the outer shell, 1 = the eyeball itself
        nt.links.new(eci.outputs['IsInRange'], mix.inputs[0]); nt.links.new(shell.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
        for l in list(out.inputs[0].links): nt.links.remove(l)
        nt.links.new(mix.outputs[0], out.inputs[0])
        nt['afk_eye_pro'] = 1
    def put(k, v):
        if k in g.inputs: g.inputs[k].default_value = v
    put('Clearcoat', 0.0); put('InnerLayerRoughness', 0.35); put('EyeWhiteColor', SCLERA)
    a, c = _IRIS[EYES.get(char, 'brown')]
    put('IrisMajorColor', (*a, 1.0)); put('IrisMinorColor', (*c, 1.0)); put('IrisSection4Color', (0.02, 0.02, 0.03, 1.0))
    return True

def _cloth_pro(m, name):
    nt = m.node_tree; b = _princ(nt)
    if b is None: return False
    shoe = any(w in name for w in _SHOE); wool = (not shoe) and any(w in name for w in _WOOL)
    if not shoe:
        b.inputs['Sheen Weight'].default_value = 0.15 if wool else 0.08
        b.inputs['Sheen Roughness'].default_value = 0.45
        if not b.inputs['Roughness'].is_linked: b.inputs['Roughness'].default_value = 0.85 if wool else 0.8
    for bn in [x for x in nt.nodes if x.type == 'BUMP']:
        hl = bn.inputs['Height'].links
        ti = hl[0].from_node if hl else None
        if ti is not None and ti.type == 'TEX_IMAGE' and ti.image and 'norm' in ti.image.name.lower():
            try: ti.image.colorspace_settings.name = 'Non-Color'
            except Exception: pass
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.5
            nt.links.new(ti.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return True

def _hair_pro(m):
    nt = m.node_tree; b = _princ(nt)
    if b is None: return False
    if not b.inputs['Roughness'].is_linked: b.inputs['Roughness'].default_value = 0.5
    b.inputs['Anisotropic'].default_value = 0.7; b.inputs['Specular IOR Level'].default_value = 0.6
    b.inputs['Sheen Weight'].default_value = 0.0
    ti = next((x for x in nt.nodes if x.type == 'TEX_IMAGE' and x.image), None)
    if ti is not None and not b.inputs['Normal'].is_linked:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(ti.outputs[0], bw.inputs[0])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.002
        nt.links.new(bw.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return True

def pro_materials(P):
    """repair the figure's eye, cloth and hair materials (see the block comment above). Called by build(); safe to call
    again. Returns what it changed, for a log line."""
    done = {'eyes': 0, 'cloth': 0, 'hair': 0}
    for o in P['own']:
        k = _kind(o); n = _base(o.name).lower()
        for s in o.material_slots:
            m = s.material
            if not m or not m.use_nodes or m.get('afk_pro_mat'): continue
            try:
                if k == 'eyes': ok = _eye_pro(m, P['char']); key = 'eyes'
                elif k == 'garment' and P['style'] == 'real': ok = _cloth_pro(m, n); key = 'cloth'
                elif k == 'hair' and P['style'] == 'real': ok = _hair_pro(m); key = 'hair'
                else: continue
            except Exception as e:
                print('pro_materials: skipped', m.name, repr(e)); continue
            if ok: m['afk_pro_mat'] = 1; done[key] += 1
    P['pro_mat'] = done
    return done

FACE = True        # 12 Dec 2026: eye + upper-lid bones on every figure (face.py); pose()/sit() blink and dart the eyes
def _auto_eyes(P, t):
    """default eye life each frame (blinks every ~3-4 s, small darts, eyes ahead); a later face.life(P, t, look_at=...)
    call in the shot overrides it with a real target"""
    if P.get('face') and FACE:
        import face; face.life(P, t)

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
import re
def _base(name):
    """object name without Blender's .001 copy suffix (a second copy of a cast member gets pax_f.body.001)"""
    return re.sub(r'\.\d{3}$', '', name)

def _kind(o):
    n = _base(o.name).lower()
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

def pose(P, loc, face=0.0, t=0.0, walk_k=0.0, speed=1.25, bob=None, tilt=0.0, vis=1.0, arms='swing', dist=None, gait='walk',
         bend=0.0, breath=None, ground=None, lean=None, idle=None):
    """root at loc facing face (radians, 0 = +x). walk_k 0..1 blends from standing to the motion-capture walk at
    <speed> m/s. The gait's phase follows the distance walked (dist, default speed * t), so pass the same distance
    you move loc by and the planted foot stays put.
    arms: 'swing' (the actor's swing) | 'still' (hang relaxed) | 'keep' (both on IK, e.g. after hold_phone) |
          'keep_r' / 'keep_l' (that arm on IK for a hold, the other swings) | 'carry_r' / 'carry_l' (that arm hangs
          with a small swing, carrying a bag from grip_point()).
    bend: torso lean forward (radians, e.g. 0.2 to lean in and read a card). breath: chest rise (radians, default a
    slow idle breath when standing). ground: optional f(x, y) -> world z of the floor (steps, kerbs, a bus floor):
    each foot lands on the height under it, swing feet lift over a riser, the body rises with the feet; loc.z is
    the base height that f is measured against.
    gait: 'walk' (CMU 07_01), 'walk_b' (08_01), 'run' (CMU 35_17, ~3.3 m/s; pass speed=3.0-3.6). lean: forward lean of
    the whole body (radians); default per gait (walk 0.05, run 0.16), scaled by walk_k."""
    P['root'].location = loc; P['root'].rotation_euler = (0, 0, face)
    s = max(vis, 1e-4); P['root'].scale = (s, s, s)
    _fk_setup(P)
    mo = motion(gait)
    cyc_m = mo['stride_per_leg'] * P['leg']               # metres per full cycle (two steps) on our legs
    d = speed * t if dist is None else dist
    phase = d / cyc_m
    P['bend'] = bend; P['seated'] = 0.0; P['t'] = t
    if breath is None: breath = globals()['breath'](P, t + (sum(map(ord, P['arm'].name)) % 7)) * (1 - walk_k)
    ik = {'l': arms in ('keep', 'keep_l'), 'r': arms in ('keep', 'keep_r')}
    ak = {}
    for s_ in ('l', 'r'):
        if arms == 'still': ak[s_] = 0.0
        elif arms == 'carry_' + s_: ak[s_] = 0.25 * walk_k
        else: ak[s_] = walk_k
    _limbs_fk(P, legs=True, arms_l=not ik['l'], arms_r=not ik['r'])
    if ground is not None: _ftable(P, gait, tilt)
    if lean is None: lean = mo.get('lean', 0.05)
    off, M = walk_fk(P, phase, walk_k, arms=True, lean=lean, tilt=tilt, name=gait, bend=bend, breath=breath, arm_k=ak)
    _clav_mark(P, M)
    for s_ in ('l', 'r'):
        if not ik[s_]: relax(P, s_, wrist=True)
    roll = 0.0; P['head_roll'] = 0.0
    ik_k = (IDLE if idle is None else idle) * _ss(1.0 - walk_k / 1.0)      # fades over the whole walk_k ramp: a short start or stop no longer pops (Reel 26)
    P['_kdir'] = None
    if ground is not None:
        off = _step_on(P, M, off, phase, cyc_m, face, loc, ground, _ftable(P, gait, tilt))
        if ik_k > 0.0:                    # standing on a kerb / bus floor keeps its weight shift (Reel 26: the boy stepping on)
            off, roll = _stand_life(P, t, M, off, ik_k, lift=P['_lift'])
    elif ik_k > 0.0:
        off, roll = _stand_life(P, t, M, off, ik_k)
    _apply_head(P)
    P['body'].location = off if bob is None else (off.x, off.y, off.z + bob)
    P['body'].rotation_euler = (roll, tilt, 0)
    if P['_kdir']: P['_legM'] = M; _solve_legs(P)
    _auto_eyes(P, t)
    if ground is not None:                # a foot planted on a kerb or step can bend the ankle past its range (Reel 22)
        import limits
        if limits.AUTO:
            for _ in range(3):            # moving the ankle re-bends the knee a little: repeat until it holds
                bpy.context.view_layer.update()
                if sum(limits.clamp_ankle(P, s_) for s_ in ('l', 'r')) <= 0: break
                _solve_legs(P)            # the legs follow the moved foot targets
            else: bpy.context.view_layer.update()

# ---------- gesture clips from Mixamo (18 Dec 2026, Mads: "start with mixamo") ----------
# A wave, a standing idle, a shrug ... posed by hand in code looked slightly off; Mixamo's clips are real motion
# capture. mixamo.py turns a clip into motions/mx_<name>.json (directions only, no Adobe files in git); clip() plays
# it like the walk (FK, same retarget), plus the clip's palm facing and finger curls.
CLIP_CURL = (0.40, 0.40, 0.20)          # how a finger's total curl splits over its three joints

def clip_frame(mo, t, t0=0.0, speed=1.0):
    """(phase, interpolated raw frame) of clip <mo> at time t (seconds since the clip started at t0)"""
    F = mo['frames']; n = len(F); u = max(0.0, t - t0) * speed * mo.get('fps', 30.0)
    if mo.get('loop'): x = u % n
    else: x = min(u, n - 1.0001)
    i = int(x); j = (i + 1) % n if mo.get('loop') else min(i + 1, n - 1); w = x - i
    fr = {k_: F[i][k_] * (1 - w) + F[j][k_] * w for k_ in F[i] if isinstance(F[i][k_], float)}
    for s_ in ('l', 'r'):                 # how much this arm is "in use": 0 hanging .. 1 forearm up (a wave)
        zs = sum(F[i][b + s_][2] * (1 - w) + F[j][b + s_][2] * w for b in ('upperarm_', 'lowerarm_'))
        fr['active_' + s_] = _ss((zs + 1.7) / 1.1)
    return x / n, fr

def clip_len(name):
    return motion(name)['seconds']

def clip(P, loc, face, t, name, k=1.0, t0=0.0, speed=1.0, arms='lr', fingers=True):
    """play gesture clip <name> (motions/<name>.json from mixamo.py): root at loc facing face, as pose(). t0 = when
    the clip starts (time t0 shows its first frame; a one-shot clip holds its last frame afterwards). k 0..1 blends
    from the plain stance (ease it in and out over ~0.3 s). arms: 'lr' both arms from the clip, 'l' / 'r' only that
    arm (the other hangs, e.g. it holds a phone on IK after this call). fingers=False keeps the relaxed hand."""
    P['root'].location = loc; P['root'].rotation_euler = (0, 0, face); P['root'].scale = (1, 1, 1)
    _fk_setup(P)
    mo = motion(name)
    P['bend'] = 0.0; P['seated'] = 0.0; P['t'] = t
    phase, cf = clip_frame(mo, t, t0, speed)
    # an arm the clip uses (raised, gesturing) takes the actor's arm, palm and fingers; an arm that just hangs keeps
    # half our own relaxed hang and our relaxed hand (the X Bot's idle hand is splayed open and turned out)
    ak = {s_: (k * (0.5 + 0.5 * cf['active_' + s_]) if s_ in arms else 0.0) for s_ in ('l', 'r')}
    fk_ = {s_: (k * cf['active_' + s_] if s_ in arms else 0.0) for s_ in ('l', 'r')}
    _limbs_fk(P, legs=True, arms_l=True, arms_r=True)
    off, M = walk_fk(P, phase, k, arms=True, lean=0.0, name=name, _table=True, arm_k=ak)
    _clav_mark(P, M)
    # feet stay planted where the plain stance puts them: the actor's hips and legs move the body, our legs bend to
    # keep each foot on its spot (a clip's own stance width differs from ours; the first test slid 0.4 m/s)
    pin = P.setdefault('_clip_pin', {})
    if name not in pin:
        o0, M0_ = walk_fk(P, phase, 0.0, arms=False, lean=0.0, name=name, _table=True)
        pin[name] = {s_: ((o0 + M0_['foot_' + s_].translation).copy(), M0_['foot_' + s_].to_3x3().to_euler()) for s_ in ('l', 'r')}
        pin[name]['z'] = o0.z
        off, M = walk_fk(P, phase, k, arms=True, lean=0.0, name=name, _table=True, arm_k=ak)
        _clav_mark(P, M)
    T = P['T']; pbs = P['arm'].pose.bones
    for s_ in ('l', 'r'):
        q, qr = pin[name][s_]                # the stance's own flat foot: a Mixamo foot is pitched differently
        T['ft_' + s_].location = q.copy()
        T['ft_' + s_].rotation_euler = qr
        pbs['calf_' + s_].constraints['IK'].influence = 0.0
        pbs['foot_' + s_].constraints['Copy Rotation'].influence = 1.0
    P['_kdir'] = {s_: Vector((1.0, 0.0, 0.0)) for s_ in ('l', 'r')}
    for s_ in ('l', 'r'):
        relax(P, s_, wrist=fk_[s_] <= 0.0)
        if not fingers or fk_[s_] <= 0.0: continue
        for f in ('index', 'middle', 'ring', 'pinky'):
            key = 'curl_%s_%s' % (f, s_)
            if key not in cf: continue
            r0 = RELAX['curl'][f]; tot0 = math.radians(sum(r0))
            tot = tot0 + (cf[key] - tot0) * fk_[s_]
            for jn, part in zip((1, 2, 3), CLIP_CURL):
                _curl(P, '%s_0%d_%s' % (f, jn, s_), tot * part, s_)
    P['head_roll'] = 0.0
    _apply_head(P)
    off = Vector((off.x, off.y, min(off.z, pin[name]['z'])))     # never higher than the stance: feet stay down
    P['body'].location = off
    P['body'].rotation_euler = (0, 0, 0)
    P['_legM'] = M; _solve_legs(P)
    _auto_eyes(P, t)
    import limits                          # the actor's wrist can bend past ours: pull it back inside the range
    bpy.context.view_layer.update()
    for s_ in ('l', 'r'):
        q = limits._clamped_dev(P, s_)
        if q is not None:
            pb_ = P['arm'].pose.bones['hand_' + s_]; pb_.rotation_mode = 'QUATERNION'; pb_.rotation_quaternion = q
    bpy.context.view_layer.update()

def clip_arm(P, t, name, side='r', k=1.0, t0=0.0, speed=1.0, fingers=True, turn=None, upright=0.0, lift=0.0, out=0.0):
    """one arm from a gesture clip on top of any pose (pose(), lean_out(), sit(), a walk): call after it. The actor's
    upper arm, forearm, hand and palm are taken relative to the actor's chest and put on ours (so a wave still reads
    when she leans out of a train door), then solved on IK with the usual wrist fix and shoulder follow. k 0..1
    blends from the arm the pose gave. turn: palm turn about the forearm (deg), default the clip's own palm_turn.
    upright 0..1: 0 = the arm follows our chest's tilt (a forward lean takes the wave down with it), 1 = the arm keeps
    the clip's figure-space (world-up) direction, so a wave out of a train door stays up at head height.
    lift (deg): raise the whole arm about the shoulder's side axis (hand higher, e.g. waving to someone far off).
    out (deg): swing the whole arm out to its own side about the vertical (keeps a wave clear of her face)."""
    mo = motion(name); F = mo['frames']; n = len(F)
    u_ = max(0.0, t - t0) * speed * mo.get('fps', 30.0)
    x = (u_ % n) if mo.get('loop') else min(u_, n - 1.0001)
    i = int(x); j = (i + 1) % n if mo.get('loop') else min(i + 1, n - 1); w = x - i
    fr = {key: (Vector(F[i][key]) * (1 - w) + Vector(F[j][key]) * w) for key in
          ('upperarm_' + side, 'lowerarm_' + side, 'hand_' + side, 'palm_' + side, 'spine_03')}
    cf = {key: F[i][key] * (1 - w) + F[j][key] * w for key in F[i] if key.startswith('curl_') and key.endswith('_' + side)}
    bpy.context.view_layer.update()
    pb = P['arm'].pose.bones; Mb = P['body'].matrix_world.inverted() @ P['arm'].matrix_world
    def bm(b): return Mb @ pb[b].matrix                      # bone matrix in body (figure) space, as posed now
    ch = bm('spine_03').to_3x3().col[1].normalized()
    q = fr['spine_03'].normalized().rotation_difference(ch)  # the actor's chest onto ours
    if upright: q = q.slerp(Quaternion(), max(0.0, min(1.0, upright)))
    v = q @ (fr['upperarm_' + side] + fr['lowerarm_' + side])   # lift/out only while the clip's arm is up:
    up_ = _ss((v.z / max(v.length, 1e-6) + 0.75) / 0.6)          # a hanging arm (before/after the wave) stays put
    ax = v.cross(Vector((0, 0, 1)))
    if lift and ax.length > 1e-4: q = Quaternion(ax.normalized(), math.radians(lift) * up_) @ q
    if out: q = Quaternion(Vector((0, 0, 1)), math.radians(out) * up_ * (1 if side == 'l' else -1)) @ q
    sh = bm('upperarm_' + side).translation
    L1 = (P['rest']['lowerarm_' + side] - P['rest']['upperarm_' + side]).length
    L2 = (P['rest']['hand_' + side] - P['rest']['lowerarm_' + side]).length
    u0 = bm('upperarm_' + side).to_3x3().col[1].normalized(); l0 = bm('lowerarm_' + side).to_3x3().col[1].normalized()
    h0 = bm('hand_' + side).to_3x3()
    uk = _ss(k)
    ud = u0.slerp((q @ fr['upperarm_' + side]).normalized(), uk) if u0.dot(q @ fr['upperarm_' + side]) > -0.999 else q @ fr['upperarm_' + side]
    ld = l0.slerp((q @ fr['lowerarm_' + side]).normalized(), uk) if l0.dot(q @ fr['lowerarm_' + side]) > -0.999 else q @ fr['lowerarm_' + side]
    el = sh + ud.normalized() * L1; wr = el + ld.normalized() * L2
    hy = (q @ fr['hand_' + side]).normalized(); pz = (q @ fr['palm_' + side]).normalized()
    tr = mo.get('palm_turn', {}).get(side, 0.0) if turn is None else turn
    if tr: pz = Matrix.Rotation(math.radians(tr), 3, ld.normalized()) @ pz
    pz = (pz - hy * pz.dot(hy)).normalized(); hx = hy.cross(pz)
    r_clip = Matrix((hx, hy, pz)).transposed()
    r3 = h0.to_quaternion().slerp(r_clip.to_quaternion(), uk).to_matrix()
    mid = (sh + wr) * 0.5; pole = el + (el - mid).normalized() * 0.35 if (el - mid).length > 1e-4 else el + Vector((-0.3, 0, -0.2))
    relax(P, side)
    _arm_to(P, side, wr, r3, pole)
    if fingers and cf and k > 0.0:
        for f in ('index', 'middle', 'ring', 'pinky'):
            key = 'curl_%s_%s' % (f, side)
            if key not in cf: continue
            tot0 = math.radians(sum(RELAX['curl'][f])); tot = tot0 + (cf[key] - tot0) * uk
            for jn, part in zip((1, 2, 3), CLIP_CURL): _curl(P, '%s_0%d_%s' % (f, jn, side), tot * part, side)

def _ftable(P, name, tilt, n=96):
    """per phase: each foot's position (body + FK, figure space) and whether it is planted (for stepping)"""
    key = (name, round(tilt, 3)); T = P.setdefault('ftab', {})
    if key in T: return T[key]
    _ztable(P, name, tilt)
    rows = []
    for i in range(n):
        off, M = walk_fk(P, i / n, 1.0, arms=False, tilt=tilt, name=name, _table=True)
        r = {}
        zs = {s: min((M[bn] @ lp).z for bn, lp in P['contacts'] if bn.endswith('_' + s)) for s in ('l', 'r')}
        zm = min(zs.values())
        for s in ('l', 'r'):
            fh = M['foot_' + s].translation
            r[s] = [off.x + fh.x, off.y + fh.y, zs[s] - zm < 0.03]
        rows.append(r)
    # planted = low AND still in the world (a heel that is down but still sliding forward is not planted yet)
    cyc = motion(name)['stride_per_leg'] * P['leg']
    for i in range(n):
        for s in ('l', 'r'):
            a, b = rows[(i - 1) % n][s][0], rows[(i + 1) % n][s][0]
            wv = ((b - a) + 2 * cyc / n) / (2 / n) / cyc        # world speed of the foot / walking speed
            rows[i][s][2] = rows[i][s][2] and abs(wv) < 0.25
    T[key] = rows
    return rows

def _step_on(P, M, off, phase, cyc_m, face, loc, ground, rows):
    """feet onto ground heights (IK legs on the FK walk's foot paths); returns the new body offset"""
    n = len(rows); fwd = Vector((math.cos(face), math.sin(face), 0)); Rf = Matrix.Rotation(face, 3, 'Z')
    base = loc.z if hasattr(loc, 'z') else loc[2]
    L = Vector(loc)
    def world(ps, s):                     # world xy of foot s at phase ps (root assumed to keep its line and pace)
        i = int(round((ps % 1.0) * n)) % n
        x, y, _ = rows[i][s]
        return L + fwd * ((ps - phase) * cyc_m) + Rf @ Vector((x, y, 0))
    def g(p, fwd_=None):                  # highest floor under the footprint (heel .. toe): a foot over an edge
        f_ = fwd if fwd_ is None else fwd_    # stands on the step with its ball, the heel hanging off
        return max(ground(q.x, q.y) for q in (p - f_ * 0.05, p + f_ * 0.06, p + f_ * 0.16)) - base
    pb = P['arm'].pose.bones; T = P['T']; offs = {}; bases = {}
    for s in ('l', 'r'):
        i = int(round((phase % 1.0) * n)) % n
        if rows[i][s][2]:
            a = 0                       # the floor where this foot landed holds for the whole stance (a foot rolling
            while a < n and rows[(i - a - 1) % n][s][2]: a += 1      # over an edge must not pop onto the step)
            o = g(world(phase - a / n, s))
            bases[s] = o
        else:
            a = 0
            while a < n and not rows[(i - a) % n][s][2]: a += 1
            b = 0
            while b < n and not rows[(i + b) % n][s][2]: b += 1
            a0 = a                      # lift-off floor = the floor this foot landed on (its stance start)
            while a0 < n and rows[(i - a0 - 1) % n][s][2]: a0 += 1
            pa = world(phase - a0 / n, s); pbw = world(phase + b / n, s)
            u = a / max(a + b, 1); e = u * u * (3 - 2 * u)
            ga, gb = g(pa), g(pbw)
            o = ga + (gb - ga) * e
            bases[s] = o
            o = o + 0.45 * abs(gb - ga) * math.sin(math.pi * u)      # lift the swing foot over the riser
        offs[s] = o
    # the body rises with the lower foot (the stance leg cannot stretch), a little more while stepping up
    lo, hi = min(bases['l'], bases['r']), max(bases['l'], bases['r'])
    dz = lo + 0.2 * (hi - lo)
    for s in ('l', 'r'):
        fm = M['foot_' + s]
        T['ft_' + s].location = off + fm.translation + Vector((0, 0, offs[s]))
        T['ft_' + s].rotation_euler = fm.to_3x3().to_euler()
        T['kn_' + s].location = M['calf_' + s].translation + Vector((0.5, 0, 0))
        pb['calf_' + s].constraints['IK'].influence = 0.0          # legs solved by _solve_legs (no thigh twist)
        pb['foot_' + s].constraints['Copy Rotation'].influence = 1.0
    P['_lift'] = {s: offs[s] - dz for s in ('l', 'r')}
    P['_kdir'] = {s: Vector((1.0, 0.0, 0.0)) for s in ('l', 'r')}
    return Vector((off.x, off.y, off.z + dz))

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
        d['mean'] = {k: mean(k) for k in F[0] if k != 'pelvis_off' and not isinstance(F[0][k], float)}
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

PALM_TURN = {}                  # {'r': deg} turns a clip's palm about its forearm (+ = back towards the viewer for a raised right hand); a clip's json can carry its own 'palm_turn'; per figure: P['palm_turn'] wins
def _palm_want(fr, side, k, turn=0.0):
    """where the palm faces: the clip's own palm (Mixamo clips store it, so a wave shows its palm), else towards the
    thigh as in the CMU walk; blended by the arm's k"""
    pin = _palm_in(side); key = 'palm_' + side
    if key not in fr or k <= 0.0: return pin
    zs = fr['upperarm_' + side].normalized().z + fr['lowerarm_' + side].normalized().z
    k = k * _ss((zs + 1.7) / 1.1)                       # a hanging arm keeps our palm-to-thigh (see clip())
    if k <= 0.0: return pin
    pc = Vector(fr[key]).normalized()
    if turn:
        pc = Matrix.Rotation(math.radians(turn), 3, fr['lowerarm_' + side].normalized()) @ pc
    return pin.slerp(pc, min(k, 1.0)) if pin.dot(pc) > -0.999 else pc

def walk_fk(P, phase, k, arms=True, lean=0.05, tilt=0.0, name='walk', _table=False, bend=0.0, breath=0.0, arm_k=None):
    """pose legs (and arms) from the mocap cycle at phase (0..1 = one full cycle), blended k from standing. Sets the
    bones' matrix_basis directly; returns (body offset x, y, z) in figure space."""
    _fk_setup(P)
    if not _table: _ztable(P, name, tilt)                 # build the floor table first (it poses the rig itself)
    mo = motion(name); F = mo['frames']; n = len(F)
    x = (phase % 1.0) * n; i = int(x) % n; w = x - int(x); j = (i + 1) % n
    if mo.get('clip') and not mo.get('loop') and j == 0: j = i          # a one-shot clip holds its last frame
    fr = {key: (F[i][key] * (1 - w) + F[j][key] * w) if isinstance(F[i][key], float) else
               (Vector(F[i][key]) * (1 - w) + Vector(F[j][key]) * w) for key in F[i]}
    M0, par, pb = P['M0'], P['par'], P['arm'].pose.bones
    tgt = {}
    for b in LIMB:
        isarm = b in ('upperarm', 'lowerarm', 'hand')
        if not arms and isarm: continue
        for s in ('l', 'r'):
            key = b + '_' + s
            kk = (arm_k or {}).get(s, k) if isarm else k
            tgt[key] = _blend(P['stand'][key], fr[key].normalized(), kk)
    for key in DELTA:
        rest_dir = (P['rest_tail'][key] - P['rest'][key]).normalized()
        q = Quaternion().slerp(mo['mean'][key].rotation_difference(fr[key].normalized()), k)
        d = q @ rest_dir
        # bend > 0 leans the whole upper body forward from the lower spine (every spine bone's direction turns, so
        # the chest follows; _torso() assumes this pivot). The walk's own small lean stays on spine_01; a gait marked
        # lean_whole (run) leans the whole torso.
        whole = bend + (lean * k if mo.get('lean_whole') else 0.0)
        if key == 'spine_01' and not mo.get('lean_whole'): whole += lean * k
        if whole: d = Matrix.Rotation(whole, 3, 'Y') @ d
        if key in ('spine_02', 'spine_03') and breath: d = Matrix.Rotation(-0.5 * breath, 3, 'Y') @ d   # chest rises
        if key in ('clavicle_l', 'clavicle_r') and breath:            # the breath travels into the shoulders (40 %)
            d = Matrix.Rotation(0.4 * breath * (1 if key[-1] == 'l' else -1), 3, 'X') @ d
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
                prop = _twist(prop, 0.5 * _twist_angle(h3, _palm_want(fr, sd, (arm_k or {}).get(sd, k), P.get('palm_turn', mo.get('palm_turn', PALM_TURN)).get(sd, 0.0))))
            elif b.startswith('hand_'):
                prop = _twist(prop, _twist_angle(prop.to_3x3(), _palm_want(fr, sd, (arm_k or {}).get(sd, k), P.get('palm_turn', mo.get('palm_turn', PALM_TURN)).get(sd, 0.0))))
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

def _limbs_fk(P, legs=True, arms=True, arms_l=None, arms_r=None):
    """switch the IK constraints off where FK drives the bones (per arm with arms_l / arms_r)"""
    pb = P['arm'].pose.bones
    side_on = {'l': arms if arms_l is None else arms_l, 'r': arms if arms_r is None else arms_r}
    for s in ('l', 'r'):
        if legs:
            pb['calf_' + s].constraints['IK'].influence = 0.0; pb['foot_' + s].constraints['Copy Rotation'].influence = 0.0
        a = side_on[s]
        pb['lowerarm_' + s].constraints['IK'].influence = 0.0 if a else 1.0
        if a: pb['hand_' + s].constraints['Copy Rotation'].influence = 0.0

PHONE = (0.075, 0.155, 0.009)       # real phone: width, height, thickness (m)
GRIP_Y, GRIP_Z = 0.098, 0.027       # phone centre in the hand bone's frame (from the wrist: along the hand, out of the palm)

def add_phone(P, side='r', screen_mat=None, body_mat=None):
    """a real-size phone in the palm of <side> hand: bone-parented, long axis along the hand, screen away from the palm"""
    arm = P['arm']; nm = arm.name + '_phone'
    me = bpy.data.meshes.new(nm)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= PHONE[0]; v.co.y *= PHONE[1]; v.co.z *= PHONE[2]
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6], offset=0.008, segments=4, affect='EDGES', profile=0.5)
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
    # the far long edge sits at the middle finger's last joint, so the fingertips reach round it (every hand size:
    # a fixed spot put a man's knuckles at the edge and a child's fingertips past it)
    B = arm.data.bones; Mi = B['hand_' + side].matrix_local.inverted()
    gy = (Mi @ B['middle_03_' + side].head_local).y + 0.004 - PHONE[0] / 2 if 'middle_03_' + side in B else GRIP_Y
    ph.location = (0.0, gy - L, GRIP_Z); ph.rotation_euler = (0, 0, math.radians(-90))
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

# ---------- fingers that touch, never go through (grasp.py, 10 Dec 2026) ----------
AUTO_GRASP = True     # every hold call fits the fingers to what is held; False = the old hand-set angles only

def _fit(P, side, obj, style):
    """fit the hand to the held object (grasp.grasp) and remember it for hand_check()"""
    if obj is None: return
    P.setdefault('held', {})[side] = ([obj], style)
    if not AUTO_GRASP: return
    if P.get('_kept', {}).get(side): return     # inside `with kept_grip(...)` and the grip is on file: it is put on at the end
    import grasp
    if not grasp._meshes([obj]): return    # nothing of it shows (hidden props aren't evaluated, stale positions): skip
    if ALIVE and P.get('t') is not None and obj.name not in P.get('grasp_placed', ()):
        # the prop settles into the hand once, on the first frame it is held. Do that on the STILL hand-set shape
        # (the grip without living motion), so where it sits never depends on which frame happened to be posed
        # first (Reel 22, 11 Dec 2026: a resting card crossed on one frame in one frame order only)
        pb = P['arm'].pose.bones; names = grasp._bones(side)[1:]; st = P.get('still', {}); t = P['t']
        live = [grasp._q(pb[n]) for n in names]
        for n in names:
            e = st.get(n)
            if e and e[0] == t: pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = e[1]
        bpy.context.view_layer.update()
        grasp.grasp(P, side, obj, style)
        for n, q in zip(names, live): pb[n].rotation_quaternion = q
        bpy.context.view_layer.update()
    grasp.grasp(P, side, obj, style)
    bpy.context.view_layer.update()         # the fitted fingers in the evaluated scene now (renders read it; Reel 23)

# ---------- one kept grip per hold (22 Dec 2026) ----------
# The grip fit is repeatable from a fresh start (Reel 23's phone grip came out the same from five different frames and
# on a repeat), but inside one run it carries history: where the prop settled on the first frame it was posed, what is
# cached, the living finger drift. So frame 300 of a full run and frame 300 posed alone can differ, a finger can tip
# between two close answers from one frame to the next (Reel 20: 57 mm and back), and the cloud and the PC only agree
# when they pose the same frames in the same order. Reel 20 (cardgrip.json) and Reel 23 (povgrip.json) each fixed that
# by fitting once and keeping the answer in a file; kept_grip is that, for any hold:
#     human.GRIP_FILE = os.path.join(HERE, 'grips.json')          # once, in shots.py; COMMIT the file
#     with human.kept_grip(P, 'r', 'phone'): human.hold_phone(P, lift, reach)
# The first time, the hold is fitted with still fingers and the finger rotations (and where the prop sits in the hand)
# are written to the file under "<figure> <side> <tag>". From then on, on every frame and every machine, the hold only
# poses the arm and the kept fingers are put on: no fit runs (faster), nothing can flip, and that hand has no living
# finger drift (right for a card, a slip or a phone that is simply held). Use it only where the prop does not move in
# the hand; a tap or a swipe is solved per frame, outside the `with`. A new tag is a new grip. To fit again, delete
# the key and look at a still. With GRIP_FILE unset the `with` changes nothing. The runner prints grips=<id> in its
# SETTINGS line, so LKIT_EXPECT in a PC brief stops a run whose file is missing or different.
GRIP_FILE = None
_GRIPS = {}

def _grip_store():
    if not GRIP_FILE: return None
    if GRIP_FILE not in _GRIPS:
        _GRIPS[GRIP_FILE] = json.load(open(GRIP_FILE)) if os.path.exists(GRIP_FILE) else {}
    return _GRIPS[GRIP_FILE]

def grips_id():
    """'-' = no grip file set, '0' = set but nothing kept yet, else a 6-character fingerprint of the kept grips"""
    st = _grip_store()
    if st is None: return '-'
    if not st: return '0'
    import hashlib
    return hashlib.sha256(json.dumps(st, sort_keys=True).encode()).hexdigest()[:6]

def kept(P, side='r', tag='hold'):
    """the kept finger rotations {bone: Quaternion} for this figure, side and tag, or None (for a video that blends
    between two kept grips itself)"""
    st = _grip_store(); g = st.get('%s %s %s' % (P['root'].name, side, tag)) if st else None
    return {n: Quaternion(q) for n, q in g['q'].items()} if g else None

class kept_grip:
    """with human.kept_grip(P, side, tag): <the hold call(s) for that hand>   (see the note above)"""
    def __init__(self, P, side='r', tag='hold'):
        self.P = P; self.side = side; self.key = '%s %s %s' % (P['root'].name, side, tag); self.alive = None
    def __enter__(self):
        global ALIVE
        st = _grip_store(); self.have = bool(st) and self.key in st
        if st is None: return self
        if self.have: self.P.setdefault('_kept', {})[self.side] = True      # _fit and _wrap_thumb stand down
        else: self.alive = ALIVE; ALIVE = 0.0                               # the one fit is made on still fingers
        return self
    def __exit__(self, et, ev, tb):
        global ALIVE
        P = self.P; side = self.side; st = _grip_store()
        P.get('_kept', {}).pop(side, None)
        if self.alive is not None: ALIVE = self.alive
        if st is None or et is not None: return False
        import grasp
        pb = P['arm'].pose.bones; names = grasp._bones(side)[1:]
        h = P.get('held', {}).get(side); obj = h[0][0] if h and h[0] else None
        in_hand = obj is not None and obj.parent == P['arm'] and obj.parent_type == 'BONE' and obj.parent_bone == 'hand_' + side
        if not self.have:
            if obj is None or not grasp._meshes([obj]): return False        # nothing held (or it is hidden) on this frame: fit later
            bpy.context.view_layer.update()
            g = {'prop': obj.name, 'q': {n: [round(c, 6) for c in pb[n].rotation_quaternion] for n in names}}
            if in_hand: g['loc'] = [round(c, 6) for c in obj.location]
            st[self.key] = g
            if os.environ.get('AFK_GRIP_SAVE', '1') == '1':
                with open(GRIP_FILE, 'w') as fh: json.dump(st, fh, indent=0, sort_keys=True)
            print('GRIP kept', self.key, 'prop', obj.name, '->', GRIP_FILE, '(commit it; grips=%s)' % grips_id())
            return False
        g = st[self.key]
        if obj is not None and g.get('prop') and obj.name != g['prop']:
            raise RuntimeError('kept grip "%s" was fitted to %s, this hold has %s: use another tag' % (self.key, g['prop'], obj.name))
        for n, q in g['q'].items():
            pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = Quaternion(q)
        if in_hand and 'loc' in g:
            obj.location = Vector(g['loc']); P.setdefault('grasp_placed', set()).add(obj.name)
        if side in P.get('thumb_rest', {}):                                  # thumb_at starts from the resting thumb
            P['thumb_rest'][side] = [Quaternion(g['q']['thumb_0%d_%s' % (j, side)]) for j in (1, 2, 3)]
        bpy.context.view_layer.update()
        return False

THUMB_WRAP = True     # 11 Dec 2026 (Mads: "the thumb has to wrap around the device, otherwise nothing is really held"):
                      # phone and scanner holds end with the thumb over the near long edge, its pad on the front face
WRAP = dict(inset=0.003, deep=0.014, lim=(95.0, 72.0, 86.0))   # touch 3-14 mm in from the edge; thumb joint turns (deg) kept
                                                               # under limits.py's (100 / 75 / 90)

def _wrap_thumb(P, side, obj, size, prm, taper=1.0, **band):
    """turn the thumb over the near long edge of a held phone-like box (size = its width, length, thickness): the
    thumb's last segment touches the front face 3-14 mm in from the edge and lies flat on it (grasp.thumb_at, wrap
    mode). Starts from the hand-set thumb <prm> (no living motion, so the answer is cached per shot: ~3 s once, then
    free). taper: the width at the -y end as a share of the +y end (the scanner narrows to 0.85 towards its bottom).
    If the thumb can't get there without going into the object it keeps the fitted thumb."""
    if not (THUMB_WRAP and AUTO_GRASP) or obj is None: return None
    if P.get('_kept', {}).get(side): return None          # the kept grip (kept_grip) already holds the wrapped thumb
    import grasp
    if not grasp._meshes([obj]): return None
    pb = P['arm'].pose.bones; names = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    fitted = [grasp._q(pb[n]) for n in names]
    global ALIVE
    a_ = ALIVE; ALIVE = 0.0
    try: _thumb_set(P, side, prm)
    finally: ALIVE = a_
    base = [grasp._q(pb[n]) for n in names]
    bpy.context.view_layer.update()
    Fh = P['arm'].matrix_world @ pb['hand_' + side].matrix
    Mo = Fh.inverted() @ obj.matrix_world
    key = ('wrap', side, obj.name, tuple(round(c, 4) for row in Mo for c in row), tuple(round(c, 3) for q in base for c in q))
    cache = P.setdefault('grasp_cache', {})
    if key in cache:
        for n, q in zip(names, cache[key][0]): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q
        bpy.context.view_layer.update()
        return cache[key][1]
    Mi = obj.matrix_world.inverted()
    t2 = Mi @ (P['arm'].matrix_world @ pb[names[1]].tail)          # where the thumb is: which long edge, how far along
    w = dict(WRAP, **band); w.update(sx=1.0 if t2.x > 0 else -1.0, y=max(-(size[1] / 2 - 0.03), min(size[1] / 2 - 0.03, t2.y)))
    if taper != 1.0:                                                # a tapered body: its width where the thumb is
        k_ = 1.0 - (1.0 - taper) * (0.5 - w['y'] / size[1])
        size = (size[0] * k_, size[1], size[2])
    r = None
    for margin in (0.0012, 0.0025):
        for n, q in zip(names, base): pb[n].rotation_quaternion = q
        r = grasp.thumb_at(P, side, obj, size, (0.5, 0.5), base=base, margin=margin, wrap=w)
        if r['hits'] == 0: break
    r['wrapped'] = r['hits'] == 0 and r['err'] < 0.006
    if not r['wrapped']:
        for n, q in zip(names, fitted): pb[n].rotation_quaternion = q
    bpy.context.view_layer.update()
    cache[key] = ([grasp._q(pb[n]) for n in names], r)
    return r

def hand_check(P):
    """per-frame check: skin triangles of the hands that cross what they hold (0 = clean). Call after posing the
    frame; returns {'hits': n, 'per': {object: n}}. Shot checks: fail the frame if hits > 0."""
    import grasp
    out = {'hits': 0, 'per': {}}
    for side, (objs, _) in P.get('held', {}).items():
        r = grasp.check(P, grasp._meshes(objs), side)
        out['hits'] += r['hits']; out['per'].update(r['per'])
    return out

def _phone_off(P, side):
    """the phone centre from the wrist in the hand bone's frame (follows any shift grasp.place() made)"""
    ph = P.get('ph')
    if ph is None: return Vector((0.0, GRIP_Y, GRIP_Z))
    return Vector((ph.location.x, ph.location.y + _hand_len(P, side), ph.location.z))

from mathutils import Quaternion
# ---------- living fingers (Mads 11 Dec 2026: "animate the fingers when actually making the video") ----------
ALIVE = 1.0        # finger life: 1 = default, 0 = frozen hand-set shapes (old behaviour); a shot can set 0.5 etc.
ALIVE_DEG = {1: 5.0, 2: 6.0, 3: 4.0}       # slow drift amplitude per joint (deg); thumb uses 70 %
ALIVE_REGRIP = (5.0, 9.0)                  # a small re-grip every ~7-11 s: the fingers open ~8 deg and settle back
STAGGER = {'index': 0.0, 'middle': 0.035, 'ring': 0.07, 'pinky': 0.1, 'thumb': 0.05}   # s each finger's re-grip lags the index

def _h01(s_):
    """a stable 0..1 number from a string (same figure + bone -> same motion every render)"""
    h = 2166136261
    for ch in s_: h = ((h ^ ord(ch)) * 16777619) & 0xffffffff
    return h / 0xffffffff

def _alive(P, bone, side):
    """small, slow, never-repeating finger motion (radians, + = curl), added to every hand-set finger angle at the
    frame's time P['t'] (set by pose() / sit()). Neighbouring fingers move together (one shared hand wave plus a
    smaller own wave; ring and little finger are coupled as in a real hand), and every few seconds the hand
    re-grips. Holds still get the grip fit afterwards: fingers that touch the prop close back onto it, the others
    keep moving."""
    t = P.get('t')
    if t is None or not ALIVE: return 0.0
    try: f, j = bone.split('_')[0], int(bone.split('_')[1])
    except (IndexError, ValueError): return 0.0
    who = P['arm'].name + side
    def wave(key, t_):
        a = 0.0
        for fr, w in ((0.13, 0.5), (0.31, 0.32), (0.57, 0.18)):
            a += w * math.sin(2 * math.pi * (fr * (0.85 + 0.3 * _h01(key + str(fr))) * t_ + _h01(key + 'p' + str(fr))))
        return a
    own = {'index': 'index', 'middle': 'middle', 'ring': 'ringpinky', 'pinky': 'ringpinky', 'thumb': 'thumb'}[f]
    v = 0.65 * wave(who + 'hand', t) + 0.35 * wave(who + own, t)
    if f == 'pinky': v += 0.15 * wave(who + 'pinky', t)
    amp = ALIVE_DEG.get(j, 4.0) * (0.7 if f == 'thumb' else 1.0)
    # re-grip: a quick open-and-settle bump (0.7 s) at stable, irregular times. The fingers follow one another
    # (index first, little finger ~2.5 frames later: STAGGER) and the two hands never re-grip together: the left
    # hand's times sit half a period after the right's, jitter +-1 s, so they stay >= 2.5 s apart (hands study)
    lo, hi = ALIVE_REGRIP
    ts = t - STAGGER.get(f, 0.0)
    base = P['arm'].name; off = 0.5 * hi if side == 'l' else 0.0
    n = int((ts - off) // hi); rg = 0.0
    for i in (n - 1, n, n + 1):
        t0 = i * hi + off + 0.5 * (hi - lo) * _h01(base + side + 'rg' + str(i))
        u = (ts - t0) / 0.7
        if 0.0 <= u <= 1.0: rg = max(rg, math.sin(math.pi * u) ** 2)
    return math.radians(ALIVE * (amp * v - 8.0 * rg * (1.0 if j > 1 else 0.6)))

def _curl(P, bone, ang, side):
    """turn a finger bone towards the palm (+z of the hand bone) by ang radians, about the axis across the finger"""
    B = P['arm'].data.bones; b = B[bone]
    n = B['hand_' + side].matrix_local.to_3x3().col[2]
    y = b.matrix_local.to_3x3().col[1]
    ax = y.cross(n)
    if ax.length < 1e-6: return
    ax_l = (b.matrix_local.to_3x3().inverted() @ ax.normalized()).normalized()
    import limits
    a0 = ang
    ang = limits.clamp_curl(bone[:-2], ang + _alive(P, bone, side))   # living fingers, inside the joint's range
    pb = P['arm'].pose.bones[bone]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(ax_l, ang)
    P.setdefault('still', {})[bone] = (P.get('t'), Quaternion(ax_l, limits.clamp_curl(bone[:-2], a0)))   # see _fit

PHONE_T = dict(swing=-20.0, flat=-20.0, j2=8.0, j3=10.0)     # thumb along the near long edge, on its side (11 Dec: was -80/-40, hovered over the screen)
PHONE_TAP = dict(swing=-45.0, flat=-46.0, j2=18.0, j3=22.0)  # thumb tip on the screen (tap)
def grip(P, side='r', k=1.0):
    """the fingers lie along the phone's back, bend round its far edge and rest their tips on the screen's edge"""
    for f, a1, a2, a3 in (('index', 8, 84, 40), ('middle', 10, 88, 40), ('ring', 12, 90, 42), ('pinky', 14, 92, 44)):
        for j, a in ((1, a1), (2, a2), (3, a3)):
            _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k), side)
    # the thumb rests on the near long edge, tip up along it, off the screen (Danish long video POV, 10 Dec 2026)
    _thumb_set(P, side, PHONE_T, k)

def _thumb_set(P, side, prm, k=1.0):
    sx = 1 if side == 'r' else -1
    _curl(P, 'thumb_01_' + side, 0.0, side)
    _turn(P, 'thumb_01_' + side, (0, 0, 1), math.radians(prm['swing'] * k * sx), side)
    _turn(P, 'thumb_01_' + side, (1, 0, 0), math.radians(prm['flat'] * k), side)
    _curl(P, 'thumb_02_' + side, math.radians(prm['j2'] * k), side)
    _curl(P, 'thumb_03_' + side, math.radians(prm['j3'] * k), side)

# ---------- hands (12 Dec 2026, from the 50-tutorial hands study: see HUMANS.md "Hands") ----------
# A relaxed hand is not evenly fanned: the middle and ring fingers stay together, the index and little finger sit a
# little apart ("1-2-1"), each finger curls a bit more than its neighbour towards the little finger, the end joint
# bends about half the middle joint (no claw), the curl starts at the knuckle, the fingers converge as they curl,
# the thumb hangs a little in front of the index (not pressed flat along it) and the wrist breaks slightly so the
# hand sits a step below the forearm line. A tense hand opens and fans (straighter, wider, thumb out).
RELAX = dict(curl={'index': (12, 18, 9), 'middle': (15, 22, 11), 'ring': (18, 25, 12), 'pinky': (21, 27, 13)},
             spread={'index': 7.0, 'middle': 0.0, 'ring': -6.0, 'pinky': -4.0},   # in-palm turn towards the middle finger (deg)
             fan={'index': -4.0, 'middle': 0.0, 'ring': 3.0, 'pinky': 7.0},        # tense: away from the middle finger (deg)
             thumb=dict(swing=6.0, flat=-18.0, j2=9.0, j3=13.0),                  # close in front of the index, tip soft
             thumb_tense=dict(swing=-15.0, flat=15.0, j2=2.0, j3=4.0),             # out from the hand
             wrist=(6.0, 4.0))                                                     # hanging hand: a little more flexion, ulnar (deg)
TENSE = 0.0     # default hand tension for free hands (0 relaxed .. 1 tense); a shot sets P['tense'] (per figure) or this

def _spread(P, side, f, ang):
    """turn a finger's first bone in the palm plane by ang degrees, + towards the little finger"""
    sx = 1 if side == 'r' else -1
    _turn(P, '%s_01_%s' % (f, side), (0, 0, 1), math.radians(ang * sx), side)

def _thumb_soft(P, side, prm, k=1.0):
    """thumb from the rest pose: swing > 0 turns it across towards the fingers (opposition), flat < 0 brings it in
    to the index's side (small web), > 0 out from the hand; j2 / j3 curl. The rest thumb already has its nail
    turned to the side, not flat with the fingernails (the study's classic fake-hand mistake), so nothing rolls it."""
    sx = 1 if side == 'r' else -1
    _curl(P, 'thumb_01_' + side, 0.0, side)
    _turn(P, 'thumb_01_' + side, (0, 0, 1), math.radians(-prm['swing'] * k * sx), side)
    _turn(P, 'thumb_01_' + side, (1, 0, 0), math.radians(prm['flat'] * k), side)
    _curl(P, 'thumb_02_' + side, math.radians(prm['j2'] * k), side)
    _curl(P, 'thumb_03_' + side, math.radians(prm['j3'] * k), side)

def _wrist_break(P, side, flex, ulnar):
    """bend an FK (hanging) wrist a little more: flex > 0 towards the palm, ulnar > 0 towards the little finger
    (degrees, on top of what the walk / stand pose gave it; the forearm-to-hand roll is kept)"""
    sx = 1 if side == 'r' else -1
    pb = P['arm'].pose.bones['hand_' + side]
    q = pb.matrix_basis.to_quaternion()
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = q @ Quaternion((1, 0, 0), math.radians(flex)) @ Quaternion((0, 0, 1), math.radians(ulnar * sx))

def relax(P, side, k=1.0, tense=None, wrist=False):
    """a resting hand: fingers softly curled in a ladder towards the little finger, middle + ring together, thumb a
    little in front of the index. tense (0..1, default P['tense'] or TENSE) opens and fans the hand. wrist=True also
    breaks a hanging (FK) wrist a little (pose() / sit(hands='still')); IK holds keep their wrist."""
    if tense is None: tense = P.get('tense', TENSE)
    tense = min(max(tense, 0.0), 1.0)
    a_ = _h01(P['arm'].name + side + 'relax')            # the two hands never twin: each figure + side gets its own
    ck = k * (1.0 - 0.6 * tense) * (0.9 + 0.2 * a_)       # curl (+-10 %) and thumb (+-4 deg), the same every frame
    for f, angs in RELAX['curl'].items():
        for j, a in zip((1, 2, 3), angs): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * ck), side)
        sp = RELAX['spread'][f] * (1.0 - tense) + RELAX['fan'][f] * tense
        if sp: _spread(P, side, f, sp * k)
    th = {n: RELAX['thumb'][n] * (1 - tense) + RELAX['thumb_tense'][n] * tense for n in RELAX['thumb']}
    th['flat'] += 8.0 * (a_ - 0.5)
    _thumb_soft(P, side, th, k)
    if wrist:
        fl, ul = RELAX['wrist']
        _wrist_break(P, side, fl * k * (1.0 - tense), ul * k * (1.0 - tense))   # tense: the wrist straightens / lifts

POINT = {'index': (10, 18, 12), 'middle': (72, 92, 44), 'ring': (76, 92, 44), 'pinky': (80, 92, 44)}
POINT_T = dict(swing=35.0, flat=-75.0, j2=45.0, j3=40.0)   # thumb tucked onto the curled middle finger (18 Dec, Reel 22: the old thumb stood up beside the index)
OPEN = {'index': (6, 8, 4), 'middle': (8, 10, 5), 'ring': (10, 12, 6), 'pinky': (12, 14, 7)}
OPEN_FAN = {'index': -3.0, 'middle': 0.0, 'ring': 2.0, 'pinky': 5.0}
FIST_CLOSE = {'index': 6.0, 'middle': 0.0, 'ring': -4.0, 'pinky': -7.0}       # a free fist: no gaps between the fingers
FIST_FREE_T = dict(swing=5.0, flat=-55.0, j2=35.0, j3=32.0)                      # ...thumb across the middle phalanges (no prop to fit)
def hand_shape(P, side, name, k=1.0):
    """finger shape for a free hand (no prop): 'relaxed', 'tense', 'fist' (closed, no gaps), 'point' (index out,
    the rest in a fist, thumb over the middle finger), 'open' (palm-up explaining hand: nearly straight, a soft
    fan, thumb out). Shot rules (HUMANS.md "Hands"): point at things, never at a person; open palm up = offering /
    explaining, palm down = calming / ordering."""
    if name == 'relaxed': return relax(P, side, k, tense=0.0)
    if name == 'tense': return relax(P, side, k, tense=1.0)
    if name == 'fist':
        fist(P, side, k)
        for f, a in FIST_CLOSE.items(): _spread(P, side, f, a * k)
        _thumb_soft(P, side, FIST_FREE_T, k)
        return
    table = {'point': POINT, 'open': OPEN}[name]
    for f, angs in table.items():
        for j, a in zip((1, 2, 3), angs): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k), side)
        if name == 'open' and OPEN_FAN[f]: _spread(P, side, f, OPEN_FAN[f] * k)
        if name == 'point' and f != 'index': _spread(P, side, f, FIST_CLOSE[f] * k)
    if name == 'point': _thumb_soft(P, side, POINT_T, k)
    else: _thumb_soft(P, side, RELAX['thumb_tense'], k)

def look(P, pitch=0.0, yaw=0.0):
    """turn the head: pitch > 0 looks down, yaw > 0 turns to the figure's left (radians); neck takes 40 %"""
    pitch = max(R(-60), min(R(70), pitch)); yaw = max(R(-80), min(R(80), yaw))   # neck + head range (limits.py)
    P['look_py'] = (pitch, yaw)
    _apply_head(P)

def _apply_head(P):
    """neck + head from the last look() plus the standing layer's head counter-roll (keeps the eyes near level)"""
    pb = P['arm'].pose.bones
    pitch, yaw = P.get('look_py', (0.0, 0.0)); roll = P.get('head_roll', 0.0)
    for b, k in (('neck_01', 0.4), ('head', 0.6)):
        pb[b].rotation_mode = 'XYZ'; pb[b].rotation_euler = (pitch * k, yaw * k, roll * k * HEAD_ROLL_SIGN)

# ---------- standing life (12 Dec 2026, from the 50-tutorial study: see HUMANS.md "Standing people are never still") ----------
# A standing person shifts weight from foot to foot every few seconds: the pelvis moves over the support foot, the
# support hip rises (contrapposto), the chest counter-rolls about half of that and the head comes back near level;
# the feet stay planted (IK) and both knees keep a soft bend. Every figure gets its own seeded timing and its own
# slightly asymmetric stance (feet turned out by different amounts, one foot a little forward).
IDLE = 1.0                 # 0 = the old still stance; a shot can set 0.5 etc. (or pass idle= to pose())
STAND = dict(shift=0.045, roll=4.0, narrow=0.025, every=(5.0, 11.0), move=1.4, chest=0.5, head=0.85, knee=0.985,
             turn_out=(4.0, 13.0), fwd=(0.0, 0.045), sway=0.004)
HEAD_ROLL_SIGN = 1.0

def breath(P, t, amp=0.012, rate=0.27):
    """chest rise (radians) at time t: the in-breath is shorter than the out-breath (42 / 58 % of a cycle), each
    cycle a little longer or shorter than the last (+-10 %), seeded per figure (P05q, Okhc in the tutorial study)"""
    sd = _seed(P); n = math.floor(t * rate)
    u = t * rate - n
    u = min(max(u, 0.0), 1.0)
    a = 0.42 + 0.06 * (_hh(sd, 67, n) - 0.5)
    if u < a: v = 0.5 - 0.5 * math.cos(math.pi * u / a)                 # breathe in
    else: v = 0.5 + 0.5 * math.cos(math.pi * (u - a) / (1 - a))         # breathe out, slower
    j = _hh(sd, 71, n) + (_hh(sd, 71, n + 1) - _hh(sd, 71, n)) * u        # depth varies smoothly cycle to cycle
    return amp * (2 * v - 1) * (0.9 + 0.2 * j)

def _hh(*a):
    x = 0
    for v in a: x = (x * 1000003 + int(v)) & 0xFFFFFFFF
    x ^= x >> 13; x = (x * 0x5bd1e995) & 0xFFFFFFFF; x ^= x >> 15
    return (x & 0xFFFFFF) / float(0x1000000)

def _seed(P):
    return sum(map(ord, P['arm'].name)) * 7 + 3

def weight_side(P, t):
    """-1 (all weight on the right foot) .. +1 (left foot): holds on one foot, then moves over in ~STAND['move'] s.
    Seeded per figure and stateless (any frame order)."""
    sd = _seed(P); lo, hi = STAND['every']; gap = 0.5 * (lo + hi)
    def at(k): return k * gap + (_hh(sd, 41, k) - 0.5) * (hi - lo) * 0.9
    def val(k):
        side = 1.0 if (k + sd) % 2 else -1.0
        if _hh(sd, 43, k) < 0.2: side = -side * 0.3          # now and then the weight comes back near the middle
        return side * (0.55 + 0.45 * _hh(sd, 47, k))
    k = int(t // gap) + 2
    while at(k) > t: k -= 1
    u = min(1.0, max(0.0, (t - at(k)) / STAND['move'])); u = u * u * u * (u * (u * 6 - 15) + 10)
    w = val(k - 1) + (val(k) - val(k - 1)) * u
    return w + STAND['sway'] / STAND['shift'] * math.sin(2 * math.pi * 0.11 * t + sd % 5)   # a tiny slow sway

def stance(P):
    """this figure's own stance: (left turn-out deg, right turn-out deg, which foot is forward 'l'/'r', how far m)"""
    sd = _seed(P); a, b = STAND['turn_out']; f0, f1 = STAND['fwd']
    return (a + (b - a) * _hh(sd, 51), a + (b - a) * _hh(sd, 53), 'l' if _hh(sd, 57) < 0.5 else 'r',
            f0 + (f1 - f0) * _hh(sd, 59))

def _bone_roll(P, M, b, ang):
    """turn pose bone b by ang (radians) about the figure's forward axis (+x), on top of its FK pose"""
    if not ang: return
    pb = P['arm'].pose.bones[b]
    ax = M[b].to_3x3().inverted() @ Vector((1.0, 0.0, 0.0))
    pb.matrix_basis = pb.matrix_basis @ Matrix.Rotation(ang, 4, ax.normalized())

def _solve_legs(P):
    """put both legs on their foot targets with _leg_to (body space from the body's own location and rotation);
    knee directions from P['_kdir'] (root space), set by _stand_life / _step_on"""
    M = P.get('_legM'); kd = P.get('_kdir')
    if not M or not kd: return
    b = P['body']
    Mb = Matrix.Translation(b.location) @ b.rotation_euler.to_matrix().to_4x4()
    Mi = Mb.inverted(); R3 = Mi.to_3x3()
    for s in ('l', 'r'):
        _leg_to(P, M, s, Mi @ P['T']['ft_' + s].location, R3 @ kd[s])

def _leg_to(P, M, s, ankle, kdir):
    """two-bone leg solve in body space that adds no twist: the thigh, then the calf, swing the shortest way so the
    ankle lands on `ankle` and the knee bends towards kdir. Writes the pose bones and updates M. (11 Dec 2026: Blender
    IK on the legs twisted old_f's thighs 47-51 degrees past their range, because her MPFB calf roll differs and the
    solver bent her calf about the wrong axis; Reel 20 + Danish long video.)"""
    pb = P['arm'].pose.bones; M0, par = P['M0'], P['par']
    th, ca, fo = 'thigh_' + s, 'calf_' + s, 'foot_' + s
    hip = M[th].translation; kn0 = M[ca].translation; an0 = M[fo].translation
    a = (kn0 - hip).length; b = (an0 - kn0).length
    v = ankle - hip
    if v.length < 1e-6: return
    u = v.normalized(); d = min(v.length, a + b - 1e-6)
    n = kdir - u * kdir.dot(u)
    if n.length < 1e-6: return
    n.normalize()
    ca_ = max(-1.0, min(1.0, (a * a + d * d - b * b) / (2.0 * a * d)))
    knee = hip + (u * ca_ + n * math.sqrt(1.0 - ca_ * ca_)) * a
    r1 = (kn0 - hip).normalized().rotation_difference((knee - hip).normalized()).to_matrix()
    Mt = Matrix.Translation(hip) @ (r1 @ M[th].to_3x3()).to_4x4()
    Mc0 = Mt @ M[th].inverted() @ M[ca]
    ac = (Mt @ M[th].inverted() @ M[fo]).translation
    r2 = (ac - knee).normalized().rotation_difference((hip + u * d - knee).normalized()).to_matrix()
    Mc = Matrix.Translation(knee) @ (r2 @ Mc0.to_3x3()).to_4x4()
    Mf = Mc @ M[ca].inverted() @ M[fo]
    p = par[th]
    pb[th].matrix_basis = (M0[p].inverted() @ M0[th]).inverted() @ M[p].inverted() @ Mt
    pb[ca].matrix_basis = (M0[th].inverted() @ M0[ca]).inverted() @ Mt.inverted() @ Mc
    M[th], M[ca], M[fo] = Mt, Mc, Mf

def _stand_life(P, t, M, off, k, lift=None):
    """weight shift + contrapposto on a standing figure (legs on IK to the planted feet); returns (offset, roll)"""
    pb = P['arm'].pose.bones; T = P['T']
    w = weight_side(P, t) * k
    th = R(STAND['roll']) * w                              # support hip up: + = left hip up (weight on the left)
    tl, tr, ff, fd = stance(P)
    # planted feet where the standing FK put them, turned out and one a little forward
    feet = {}
    for s in ('l', 'r'):
        fm = M['foot_' + s]
        loc = off + fm.translation
        loc = loc + Vector((0.0, -STAND['narrow'] * k * (1 if s == 'l' else -1), 0.0))   # MakeHuman's A-pose stance is wide (31 cm)
        turn = R(tl if s == 'l' else -tr) * k
        if s == ff: loc = loc + Vector((fd * k, 0, 0))
        if lift: loc = loc + Vector((0, 0, lift[s]))               # the step code's floor height under this foot
        feet[s] = loc
        T['ft_' + s].location = loc
        T['ft_' + s].rotation_euler = (Matrix.Rotation(turn, 3, 'Z') @ fm.to_3x3()).to_euler()
        T['kn_' + s].location = M['calf_' + s].translation + Vector((0.5, (0.12 if s == 'l' else -0.12) * k, 0))
        pb['calf_' + s].constraints['IK'].influence = 0.0          # solved below without thigh twist (_leg_to)
        pb['foot_' + s].constraints['Copy Rotation'].influence = 1.0
    # pelvis over the support foot, rolled about its own centre
    hip = M['pelvis'].translation
    Rb = Matrix.Rotation(th, 3, 'X')
    new = off + (hip - Rb @ hip) + Vector((0.0, STAND['shift'] * w, 0.0))
    # soft knees: lower the body until both hips are within STAND['knee'] of the full leg length from their ankles
    L = {s: (P['rest']['calf_' + s] - P['rest']['thigh_' + s]).length + (P['rest']['foot_' + s] - P['rest']['calf_' + s]).length
         for s in ('l', 'r')}
    dz = 0.0
    for s in ('l', 'r'):
        h = new + Rb @ M['thigh_' + s].translation
        d = h - feet[s]; lim = (1.0 - (1.0 - STAND['knee']) * k) * L[s]   # eases in with k: no drop the frame she stops (Reel 26)
        if d.length > lim:
            dz = max(dz, d.z - math.sqrt(max(lim * lim - d.x * d.x - d.y * d.y, 0.0)))
    new = new - Vector((0, 0, dz * k))      # the drop scales with k too: mid-walk (k ~0) a trailing foot behind a step
    # must not pull the body down (Reel 26: a 48 mm one-frame dip on the bus step; the walk lets that leg fall short)
    # legs (solved in pose() once the body is placed): each ankle to its planted foot, knee over the turned-out foot
    P['_kdir'] = {s: Matrix.Rotation(R(tl if s == 'l' else -tr) * k, 3, 'Z') @ Vector((1.0, 0.0, 0.0)) for s in ('l', 'r')}
    # chest counter-rolls (world roll about -chest * th), spread over the spine; the head comes back near level
    rel = -(1.0 + STAND['chest']) * th
    for b, f in (('spine_01', 0.25), ('spine_02', 0.4), ('spine_03', 0.35)): _bone_roll(P, M, b, rel * f)
    P['head_roll'] = STAND['head'] * STAND['chest'] * th
    return new, th

PHONE_THUMB = dict(slide=0.045, inset=0.015, tilt=40.0)   # 'thumb' grip (pax_f's hand; scaled by hand size): the phone lower and turned towards the thumb
PHONE_CORNER = dict(turn=50.0, along=0.035)   # 'corner' grip: turned in the palm (top towards the fingers), slid along its top
def phone_grip(P, kind='read', side='r'):
    """how the phone sits in the hand: 'read' (default: its back on the palm, square across it, thumb on the near
    edge), 'thumb' (for thumb_at taps and swipes: the phone slides up the hand, 2 cm in towards the fingers and turns
    40 degrees towards the thumb, so the thumb reaches more of the screen) or 'corner' (one-hand use seen from her own
    eyes or edge-on: the phone turned PHONE_CORNER['turn'] degrees in the palm, top towards the fingers, and slid
    along its top, so the hand holds its lower corner, the thumb rests on the lower screen and the forearm comes up
    from below instead of in from the side; 11 Dec 2026, Danish long video PC stills: with 'read' the phone seemed
    to float behind a thumb lying across the glass, and an edge-on forearm read as a thin noodle). The phone stays
    where hold_phone puts it (screen to the eyes); the hand moves round it. Call before hold_phone; keep it per shot."""
    ph = P.get('ph')
    if ph is None: return
    sx = 1 if side == 'r' else -1
    k = _hand_k(P, side)
    if kind == 'thumb': g = (PHONE_THUMB['slide'] * k, PHONE_THUMB['inset'] * k, PHONE_THUMB['tilt'], 0.0)
    elif kind == 'corner':
        a = math.radians(-90.0 + PHONE_CORNER['turn'] * sx)
        d = Vector((-math.sin(a), math.cos(a), 0.0)) * PHONE_CORNER['along'] * k
        g = (d.x, d.y, 0.0, PHONE_CORNER['turn'])
    else: g = (0.0, 0.0, 0.0, 0.0)
    old = tuple(ph.get('afk_grip', (0.0, 0.0, 0.0, 0.0)))
    if len(old) == 3: old = old + (0.0,)
    new = tuple(g)
    if old == new: return
    ph.location.x += new[0] - old[0]; ph.location.y += new[1] - old[1]
    # turn about the phone's own normal (corner grip) and its own long axis (thumb grip: near edge down to the thumb)
    ph.rotation_euler = (Matrix.Rotation(math.radians(-90 + new[3] * sx), 3, 'Z')
                         @ Matrix.Rotation(math.radians(new[2] * sx), 3, 'Y')).to_euler()
    ph['afk_grip'] = new
    P.get('grasp_placed', set()).discard(ph.name)      # let the grip fit place it again

def hold_phone(P, lift=0.0, reach=0.0, side='r', look=True):
    """phone in front of the chest (lift 0..1 raises it towards the face, reach 0..1 pushes it out to show or tap),
    screen square to the eyes; the hand target is set so the phone lands there. Copy-rotation on that hand turns on.
    For thumb taps and swipes call phone_grip(P, 'thumb') first, then thumb_at()."""
    rest, T = P['rest'], P['T']
    ph = P.get('ph')
    _phone_ear_turn(P, side, 0.0)                     # back to the reading hold if phone_ear turned it
    sgn = -1 if side == 'r' else 1
    sh = rest['upperarm_' + side]
    e = eye(P)
    C = Vector((0.30 + 0.17 * reach, sgn * 0.07, e.z - 0.40 + 0.16 * lift - 0.04 * reach))
    z = (e - C).normalized()                          # the screen (out of the palm, +z) faces the eyes
    across = Vector((0.35, -sgn, 0.12)).normalized()  # fingers point across the body (right hand: to her left)
    y = (across - z * across.dot(z)).normalized()
    x = y.cross(z)                                    # the phone's top (forward and up)
    M3 = Matrix((x, y, z)).transposed()
    if ph is not None:                                # the phone may sit turned in the hand (thumb_at's grip)
        M3 = M3 @ Matrix.Rotation(math.radians(-90), 3, 'Z') @ ph.rotation_euler.to_matrix().inverted()
    hd = T['hd_' + side]
    hd.location = C - M3 @ _phone_off(P, side)
    hd.rotation_euler = M3.to_euler()
    pb = P['arm'].pose.bones
    for b in ('upperarm_', 'lowerarm_', 'hand_'): pb[b + side].matrix_basis = Matrix.Identity(4)   # IK starts from rest
    pb['lowerarm_' + side].constraints['IK'].influence = 1.0
    pb['hand_' + side].constraints['Copy Rotation'].influence = 1.0
    T['el_' + side].location = Vector((-0.25, sgn * 0.55, sh.z - 0.5))
    _limit_wrist(P, side)
    grip(P, side)
    _fit(P, side, P.get('ph'), 'phone')
    _wrap_thumb(P, side, P.get('ph'), PHONE, PHONE_T)  # thumb over the near edge, pad on the glass
    pb = P['arm'].pose.bones                           # the resting thumb: thumb_at starts from it
    P.setdefault('thumb_rest', {})[side] = [pb['thumb_0%d_%s' % (j, side)].rotation_quaternion.copy() for j in (1, 2, 3)]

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
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.5)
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

# ---------- actions: sit, hold a card / slip, tap a reader, scanner, phone to the ear, both hands on an object ----------
def _body_mw(P):
    """the body empty's world matrix from root + body transforms (fresh, no depsgraph update needed)"""
    r, b = P['root'], P['body']
    Mr = Matrix.LocRotScale(Vector(r.location), r.rotation_euler.to_quaternion(), Vector(r.scale))
    if r.parent is not None: Mr = r.parent.matrix_world @ Mr
    return Mr @ Matrix.LocRotScale(Vector(b.location), b.rotation_euler.to_quaternion(), Vector(b.scale))

def _ss(u):
    u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)

def _torso(P, v):
    """a rest-pose point on the upper body, turned by the current torso bend (pivot: the lower spine); under act.py it
    rides on the captured chest"""
    if P.get('act') is not None: return P['_M']['spine_03'] @ P['M0']['spine_03'].inverted() @ v
    b = P.get('bend', 0.0)
    if not b: return v.copy()
    piv = P['rest']['spine_01']
    return piv + Matrix.Rotation(b, 3, 'Y') @ (v - piv)

def eye(P):
    if P.get('act') is not None: return P['_M']['head'] @ P['M0']['head'].inverted() @ (P['rest']['head'] + Vector((0.09, 0.0, 0.07)))
    return _torso(P, P['rest']['head'] + Vector((0.09, 0.0, 0.07)))

def _arm_to(P, side, wrist, r3, elbow, free=None, roll=0.0):
    """put <side> hand on IK: wrist position and hand rotation (body space), elbow pole. The wrist is kept human
    (limits.fix_wrist); free = (axis, centre, max deg) in body space names a turn of the hand + prop that doesn't
    change the shot (a shown card in its own plane), which the fix may use first. roll: the forearm's own roll
    (degrees, pronation for a palm-down hand) to start from, so the wrist starts in range and the fix needn't search."""
    T = P['T']; pb = P['arm'].pose.bones
    T['hd_' + side].location = wrist; T['hd_' + side].rotation_euler = r3.to_euler()
    if P.get('act') is not None:                         # a captured performance (act.py): its own steady arm solver
        import act
        return act.arm_ik(P, side, wrist, r3, elbow, free)
    for b in ('upperarm_', 'lowerarm_', 'hand_'): pb[b + side].matrix_basis = Matrix.Identity(4)
    if roll:
        pb['lowerarm_' + side].rotation_mode = 'QUATERNION'
        pb['lowerarm_' + side].rotation_quaternion = Quaternion((0, 1, 0), math.radians(roll))
    pb['lowerarm_' + side].constraints['IK'].influence = 1.0
    pb['hand_' + side].constraints['Copy Rotation'].influence = 1.0
    T['el_' + side].location = elbow
    _limit_wrist(P, side, free)

# ---------- shoulders follow a raised or reaching arm (12 Dec 2026, arm study: yt-skills-4-arms) ----------
# Up to about shoulder height the arm moves at the ball joint; above it the shoulder blade and collarbone lift and
# turn with it, and a reach forward or across the body brings the collarbone forward [jKYM 08:44, 9WKb 22:22,
# uIyQ 05:17]. Rigs use ~50 % follow capped at 30 deg; a calm person less. SHOULDER = None turns it off.
SHOULDER = dict(up_from=70.0, up_share=0.35, up_max=20.0, fwd_from=60.0, fwd_share=0.25, fwd_max=12.0)

def _clav_mark(P, M):
    """pose()/sit(): remember this frame's FK clavicles (breath included) so the follow is set on top, once"""
    pb = P['arm'].pose.bones
    P['_M'] = M; P['act'] = None                          # act.apply() sets it again: a captured performance drives the body
    P['clav_base'] = {s: pb['clavicle_' + s].matrix_basis.copy() for s in ('l', 'r')}

def shoulder_follow(P, side):
    """lift / bring forward <side> clavicle by how high and how far forward the IK hand target is (body space);
    returns (up, forward) degrees. Called by every IK hold before the wrist check."""
    base = P.get('clav_base', {}).get(side); M = P.get('_M')
    if base is None or M is None: return (0.0, 0.0)
    pb = P['arm'].pose.bones['clavicle_' + side]
    if not SHOULDER:
        pb.matrix_basis = base.copy(); return (0.0, 0.0)
    S = SHOULDER; sg = 1.0 if side == 'l' else -1.0
    d = P['T']['hd_' + side].location - _torso(P, P['rest']['upperarm_' + side])
    if d.length < 1e-4:
        pb.matrix_basis = base.copy(); return (0.0, 0.0)
    d = d.normalized()
    elev = math.degrees(math.acos(max(-1.0, min(1.0, -d.z))))             # 0 hanging, 90 level, 180 straight up
    up = max(0.0, min(S['up_max'], (elev - S['up_from']) * S['up_share']))
    hz = math.hypot(d.x, d.y)
    a = math.degrees(math.atan2(d.x, sg * d.y)) if hz > 1e-4 else 0.0      # 0 out to the side, 90 ahead, >90 across
    h = max(0.0, min(1.0, (elev - 30.0) / 50.0))
    fw = max(0.0, min(S['fwd_max'], (a - S['fwd_from']) * S['fwd_share'])) * h
    M3 = M['clavicle_' + side].to_3x3().inverted()
    q = (Matrix.Rotation(R(up * sg), 4, (M3 @ Vector((1.0, 0.0, 0.0))).normalized())
         @ Matrix.Rotation(R(-fw * sg), 4, (M3 @ Vector((0.0, 0.0, 1.0))).normalized()))
    pb.matrix_basis = base @ q
    P.setdefault('shoulder', {})[side] = (round(up, 1), round(fw, 1))
    return (up, fw)

def _limit_wrist(P, side, free=None):
    """keep the wrist inside human range (limits.py): elbow, forearm roll, reach, free spin; then a clamp"""
    if P.get('act') is not None:                         # a hold that placed the arm itself (hold_phone) under a performance
        import act; return act.held_wrist(P, side, free)
    import limits
    shoulder_follow(P, side)
    limits.fix_wrist(P, side, free)

def _frame(y, z):
    """hand rotation from the fingers' direction y and the palm normal z (z kept exact, y made square to it)"""
    z = z.normalized(); y = (y - z * y.dot(z)).normalized(); x = y.cross(z)
    return Matrix((x, y, z)).transposed()

def _mix_r(a, b, u):
    return a.to_quaternion().slerp(b.to_quaternion(), u).to_matrix()

def _hand_len(P, side='r'):
    return P['arm'].data.bones['hand_' + side].length

def _hand_k(P, side='r'):
    """hand size against pax_f's (the hand the in-hand prop spots were tuned on): wrist to the last finger joint"""
    B = P['arm'].data.bones; n = 'middle_03_' + side
    if n not in B: return 1.0
    return (B['hand_' + side].matrix_local.inverted() @ B[n].head_local).y / 0.134

def _in_hand(P, side, x, y, z):
    """an in-hand spot tuned on pax_f (bone-tail space, x y z) scaled to this hand from the wrist"""
    k = _hand_k(P, side); L = _hand_len(P, side); L0 = 0.027
    return (x * k, (y + L0) * k - L, z * k)

def sit(P, seat, face=0.0, t=0.0, floor_z=0.0, k=1.0, hands='lap', breathe=1.0, recline=0.05, knee_out=0.0):
    """sit on a seat. seat: world point on the seat cushion under the hip joints (z = cushion top), floor_z: floor
    height under the feet. k 0..1 blends standing -> seated (animate it for sitting down; turn face meanwhile).
    Feet rest flat on the floor in front of the knees, or dangle when the legs are short (children).
    hands: 'lap' (both hands resting on the thighs) | 'keep' (leave the arms for hold_card / hold_phone / hands_on)
    | 'still' (hanging). Call every frame instead of pose(); hold_* calls go after it."""
    _fk_setup(P)
    seat = Vector(seat); s = max(P['root'].scale[0], 1e-4)
    P['root'].location = (seat.x, seat.y, floor_z); P['root'].rotation_euler = (0, 0, face)
    P['bend'] = -recline * k; P['seated'] = k; P['t'] = t
    br = breathe * globals()['breath'](P, t + (sum(map(ord, P['arm'].name)) % 7), amp=0.014, rate=0.25)
    off, M = walk_fk(P, 0.0, 0.0, arms=True, lean=0.0, bend=P['bend'], breath=br)
    _clav_mark(P, M)
    _limbs_fk(P, legs=False, arms=(hands == 'still'))
    rest = P['rest']; pb = P['arm'].pose.bones; T = P['T']
    hip_z = 0.5 * (rest['thigh_l'].z + rest['thigh_r'].z)
    th = (rest['calf_l'] - rest['thigh_l']).length; cf = (rest['foot_l'] - rest['calf_l']).length
    ank = rest['foot_l'].z
    sh = (seat.z - floor_z) / s                            # seat height in the figure's own units
    hip_seated = sh + 0.11 * (P['leg'] / 0.9)              # hip joint above the cushion
    bz = (hip_seated - hip_z) * _ss(k)
    bx = -0.5 * (rest['thigh_l'].x + rest['thigh_r'].x) * _ss(k)
    body = Vector((bx, 0, bz))
    for side in ('l', 'r'):
        for b in ('thigh_', 'calf_', 'foot_', 'ball_'): pb[b + side].matrix_basis = Matrix.Identity(4)
        pb['calf_' + side].constraints['IK'].influence = 1.0
        pb['foot_' + side].constraints['Copy Rotation'].influence = 1.0
        hp = rest['thigh_' + side] + body                  # hip joint, root space
        knee = hp + Vector((th * 0.97, 0, -0.03))
        fz = max(ank, knee.z - cf * 0.985)                 # feet on the floor, or dangling
        fx = knee.x + (0.06 if fz <= ank + 1e-4 else 0.10)
        sgn = 1 if side == 'l' else -1
        seated_ft = Vector((fx, rest['foot_' + side].y * 1.12 + sgn * knee_out, fz))
        T['ft_' + side].location = rest['foot_' + side].lerp(seated_ft, _ss(k))
        T['ft_' + side].rotation_euler = P['ft_rest_' + side].to_euler()
        T['kn_' + side].location = Vector((th + 0.6, rest['calf_' + side].y + sgn * knee_out * 2, hip_z + 0.4 * _ss(k)))
    P['body'].location = body; P['body'].rotation_euler = (0, 0, 0)
    P['thigh_top'] = {side: rest['thigh_' + side] + Vector((th * 0.55 * _ss(k), 0, 0.075 * (P['leg'] / 0.9)))
                      for side in ('l', 'r')}          # body space: where a hand or object rests on the lap
    if hands == 'lap':
        for side in ('l', 'r'): _lap_hand(P, side, k)
    elif hands == 'still':
        for side in ('l', 'r'): relax(P, side, wrist=True)
    P['head_roll'] = 0.0; _apply_head(P)
    _auto_eyes(P, t)

# lap hands (11 Dec 2026, Reel 26: the old palm-down hand started 84-107 deg past the wrist range, so fix_wrist searched
# ~5 s per hand every frame): the forearm pronated 55 deg, the palm tilted to follow the thigh, fingers straight on;
# starts at 0 over on 8 cast members (old_f, pax_f, pax_m2, kid_5, kid_10, insp_b, com_f, teen_m)
LAP_ROLL = 55.0
LAP_Y = (0.0, 0.25)      # fingers: (inward, down) per metre forward
LAP_Z = (-0.35, 0.45)    # palm normal: (forward, inward) per metre down
def _lap_hand(P, side, k=1.0):
    sgn = 1 if side == 'l' else -1
    tt = P['thigh_top'][side]
    y = Vector((1.0, -sgn * LAP_Y[0], -LAP_Y[1])); z = Vector((LAP_Z[0], -sgn * LAP_Z[1], -1.0))      # fingers forward, palm down
    r3 = _frame(y, z)
    hl = _hand_len(P, side)
    wrist = tt + Vector((0.0, -sgn * 0.02, 0.02)) - r3.col[1] * (hl * 0.9)
    _arm_to(P, side, wrist, r3, Vector((-0.45, sgn * 0.55, P['rest']['upperarm_' + side].z - 0.45)), roll=LAP_ROLL * sgn)
    relax(P, side, 0.8)

CARD = (0.0856, 0.054, 0.0008)       # ID-1 card (Rejsekort, pensioner card): 85.6 x 54 mm
CARD_GRIP = (0.012, 0.034)           # lower edge of a held card: past the hand bone's tail, out of the palm (m)

# 'show' grip (Mads 10 Dec 2026, how people show a Rejsekort / period card): the card sits deep in the hand at one end,
# the palm against its back, the four fingers run up behind it side by side with only the tips curling over the top
# edge, the thumb lies flat up the printed face from the lower corner. Numbers are in the hand bone's frame at its
# tail (x across the hand towards the index, y along the fingers, z out of the palm), tuned on close-up renders.
SHOW = dict(x=-0.006, y=0.080, z=0.026, rot=-0.3)   # 11 Dec: 12 mm up, 6 mm to the little finger: the thumb's root clears the card

def add_card(P, side='r', size=CARD, face_mat=None, name='card', color='#f4f2ec', grip='show'):
    """a card or paper slip in <side> hand (bone-parented). grip 'show' (default: palm behind the card, fingers up
    its back, tips over the top edge, thumb flat on the print; the card sticks out past the index finger) or 'pinch'
    (held at its lower edge between thumb and fingers: a paper slip). P[name] is the card, P[name + '_face'] the
    plane on its print side (UV 0..1: put the card or slip image on it)."""
    import bmesh
    arm = P['arm']; nm = arm.name + '_' + name; L = _hand_len(P, side)
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= max(size[2], 0.0003)
    if size[2] > 0.0005: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-7], offset=0.003, segments=6, affect='EDGES', profile=0.5)
    bm.to_mesh(me); bm.free(); me.materials.append(_mat('afk_card_' + color, color, 0.45))
    o = bpy.data.objects.new(nm, me); P['col'].objects.link(o); P['mesh'].append(o)
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'hand_' + side
    # print side = +z (away from the palm); the lower edge overlaps the fingers, the thumb holds it from the front
    o.location = _in_hand(P, side, 0.0, CARD_GRIP[0], CARD_GRIP[1]); o.location.y += size[1] * 0.5; o.location.z += max(size[2], 0.0003) / 2
    o.rotation_euler = (0, 0, 0)
    if grip in ('show', 'pinch'):
        # 'pinch' (a paper slip) is held the same way, a little lower in the hand: people show a paper ticket like a
        # card (photos, 10 Dec 2026); the old thumb-and-finger-tips pinch put the fingers through the slip
        sx = 1 if side == 'r' else -1                     # +x of the right hand's bone points to the index side
        o.location = _in_hand(P, side, sx * SHOW['x'], SHOW['y'] - (0.012 if grip == 'pinch' else 0.0), SHOW['z'])
        o.location.z += max(size[2], 0.0003) / 2
        o.rotation_euler = (0, 0, SHOW['rot'] * sx)
    # the print: a copy of the card's top face (same rounded corners), UV 0..1 across the card, a hair above it
    import bmesh
    fm = bpy.data.meshes.new(nm + '_face'); bm = bmesh.new(); bm.from_mesh(me)
    top = max(v.co.z for v in bm.verts)
    bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if f_.normal.z < 0.99 or min(v.co.z for v in f_.verts) < top - 1e-7], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for v in bm.verts: v.co.z = 0.0
    uv = bm.loops.layers.uv.new('UVMap')
    for f_ in bm.faces:
        for l in f_.loops: l[uv].uv = (l.vert.co.x / size[0] + 0.5, l.vert.co.y / size[1] + 0.5)
    bm.to_mesh(fm); bm.free()
    f = bpy.data.objects.new(nm + '_face', fm)
    P['col'].objects.link(f); P['mesh'].append(f)
    f.parent = o; f.location = (0, 0, max(size[2], 0.0003) / 2 + 0.0002)
    f.data.materials.append(face_mat or _mat('afk_card_' + color, color, 0.45))
    P[name] = o; P[name + '_face'] = f; P.setdefault('card_side', {})[name] = side
    P.setdefault('card_grip', {})[name] = grip
    o['afk_size'] = size
    return o

SHOW_F = {'index': (12, 12, 70), 'middle': (12, 12, 72), 'ring': (14, 14, 72), 'pinky': (16, 16, 70)}
SHOW_SPREAD = {'index': 4.0, 'middle': -6.0, 'ring': -15.0, 'pinky': -24.0}    # degrees: a little space between the fingers (Mads, 10 Dec 2026, via Reel 20)
SHOW_T = dict(swing=-30.0, flat=-38.0, j2=4.0, j3=6.0)
def _turn(P, bone, axis_hand, ang, side):
    """turn a bone about an axis given in the hand bone's frame (after any rotation it already has)"""
    B = P['arm'].data.bones; b = B[bone]
    ax = B['hand_' + side].matrix_local.to_3x3() @ Vector(axis_hand)
    ax_l = (b.matrix_local.to_3x3().inverted() @ ax).normalized()
    pb = P['arm'].pose.bones[bone]; pb.rotation_mode = 'QUATERNION'
    st = P.setdefault('still', {}); e = st.get(bone)
    q0 = e[1] if e and e[0] == P.get('t') else pb.rotation_quaternion
    st[bone] = (P.get('t'), Quaternion(ax_l, ang) @ q0)                  # the still (no living motion) twin, see _fit
    pb.rotation_quaternion = Quaternion(ax_l, ang) @ pb.rotation_quaternion

def _show_grip(P, side, k=1.0):
    sx = 1 if side == 'r' else -1
    for f, angs in SHOW_F.items():
        for j, a in zip((1, 2, 3), angs): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k), side)
        _turn(P, '%s_01_%s' % (f, side), (0, 0, 1), math.radians(SHOW_SPREAD[f] * k * sx), side)
    _curl(P, 'thumb_01_' + side, 0.0, side)
    _turn(P, 'thumb_01_' + side, (0, 0, 1), math.radians(SHOW_T['swing'] * k * sx), side)   # in the palm plane, towards the fingers
    _turn(P, 'thumb_01_' + side, (1, 0, 0), math.radians(SHOW_T['flat'] * k), side)          # down onto the card's face
    _curl(P, 'thumb_02_' + side, math.radians(SHOW_T['j2'] * k), side)
    _curl(P, 'thumb_03_' + side, math.radians(SHOW_T['j3'] * k), side)

def _grip_card(P, side, name='card', k=1.0):
    _show_grip(P, side, k)                               # 'show' and 'pinch' (see add_card); _card_grip is the old pinch

def _card_grip(P, side, k=1.0):
    # pinch: the fingers fold behind the card's lower edge, the thumb presses its print side
    for f, a1, a2, a3 in (('index', 40, 70, 30), ('middle', 45, 78, 34), ('ring', 50, 84, 38), ('pinky', 55, 88, 40)):
        for j, a in ((1, a1), (2, a2), (3, a3)): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k), side)
    _thumb_set(P, side, SHOW_T, k)                       # thumb flat on the print side (grasp() closes it onto the slip)

def _hand_r(P, name, r_card):
    """hand rotation that puts the card at r_card (the card may sit turned in the hand)"""
    return r_card @ P[name].rotation_euler.to_matrix().transposed()

def _card_off(P, name):
    o = P[name]; return Vector((o.location.x, o.location.y + _hand_len(P, P['card_side'][name]), o.location.z))   # from the wrist

def hold_card(P, lift=1.0, aim=math.radians(90), side='r', name='card', height=0.0, reach=1.0, wave=None):
    """show a card: lift 0 = resting (on the lap when seated, at the waist when standing, print up), lift 1 = held
    out at chest height towards aim (radians from facing, + = the figure's left: across the aisle), print facing
    that way so the other person can read it. Animate lift 0 -> 1 over ~0.5 s to raise it. height shifts the held
    card up/down (m)."""
    rest = P['rest']; sgn = 1 if side == 'l' else -1
    co = _card_off(P, name)
    sh = _torso(P, rest['upperarm_' + side])
    d = Vector((math.cos(aim), math.sin(aim), 0))
    # held out: palm (and print) towards aim, fingers up
    C1 = sh + Vector((0.14, 0, -0.16 + height)) + d * (0.30 * reach) * (P['leg'] / 0.9)
    r1 = _frame(Vector((0, 0, 1)) - d * 0.2, d)
    # resting: print up, fingers forward
    if P.get('seated', 0) > 0.5:
        C0 = P['thigh_top'][side] + Vector((0.03, -sgn * 0.03, 0.03))
    else:
        C0 = Vector((0.24, sgn * 0.13, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z) + 0.06))
    r0 = _frame(Vector((1, -sgn * 0.3, 0)), Vector((0.2, -sgn * 0.15, 1)))
    u = _ss(lift)
    C = C0.lerp(C1, u) + Vector((0, 0, 0.05 * math.sin(math.pi * u)))
    r3 = _hand_r(P, name, _mix_r(r0, r1, u))            # r0 / r1 are the card's frames
    wrist = C - r3 @ co
    if wave is not None:                                # wave_card: (offset, turn) of the hand, set BEFORE the wrist fix
        wrist = wrist + wave[0]; r3 = wave[1] @ r3; C = wrist + r3 @ co
    _arm_to(P, side, wrist, r3, Vector((-0.3 + 0.2 * u, sgn * 0.55, sh.z - 0.55)),
            free=(r3 @ Vector((0, 0, 1)), C, 90.0 * u))          # held out: the card may turn in its own plane
    _grip_card(P, side, name)
    _fit(P, side, P[name], 'show')

def tap_card(P, reader, k=1.0, side='r', name='card', lift_from=0.0):
    """hold the card flat against a reader: reader = world point on the reader's screen. k 0 = card at rest
    (hold_card lift_from), 1 = touching the reader with the print side towards it. Returns how far the reader is
    from the shoulder (m) so a shot can check the figure stands close enough (an arm reaches ~0.6 m)."""
    rest = P['rest']; sgn = 1 if side == 'l' else -1
    rb = _body_mw(P).inverted() @ Vector(reader)          # reader in body space
    sh = _torso(P, rest['upperarm_' + side])
    co = _card_off(P, name)
    z1 = rb - sh; z1.z *= 0.3; z1.normalize()                         # print side faces the reader
    r1 = _hand_r(P, name, _frame(Vector((0, 0, 1)) - z1 * 0.3, z1))
    C1 = rb - z1 * 0.012
    hold_card(P, lift_from, side=side, name=name)                     # the resting pose, then blend from it
    T = P['T']; hd = T['hd_' + side]
    r0 = hd.rotation_euler.to_matrix(); w0 = hd.location.copy(); C0 = w0 + r0 @ co
    u = _ss(k)
    C = C0.lerp(C1, u); r3 = _mix_r(r0, r1, u)
    _arm_to(P, side, C - r3 @ co, r3, Vector((-0.2, sgn * 0.6, sh.z - 0.5)),
            free=(z1, C, 0.0, limits_pull(1.0 - u)))     # on the reader the card can't come back in towards her
    _grip_card(P, side, name)
    _fit(P, side, P[name], 'show')
    return (rb - sh).length

SCANNER = (0.08, 0.18, 0.03)         # handheld ticket scanner: width, length, thickness
SCAN_T = dict(swing=20.0, flat=-45.0, j2=5.0, j3=5.0)   # scanner thumb: along the side of the shell (not over the screen)
SCANNER_HOLD = 'phone'   # 11 Dec 2026 (Mads: "the grip is loose, not only on the scanner"): held like a big phone, fingers
                         # round its far long edge, thumb on the near edge (as inspectors hold rugged handhelds).
                         # 'remote' = the old hold (long axis along the hand; the fingers could only lie under it)

def _scanner_hand(P, side, Ms):
    """hand rotation and scanner centre (from the wrist, hand frame) for a scanner frame Ms (y towards the scan
    window, z out of the screen), whatever way it sits in the hand"""
    o = P['scanner']
    co = Vector((o.location.x, o.location.y + _hand_len(P, side), o.location.z))
    return Ms @ o.rotation_euler.to_matrix().inverted(), co

def _scanner_fingers(P, side, k):
    if SCANNER_HOLD == 'phone':
        grip(P, side); _thumb_set(P, side, SCAN_T)       # fingers round the far edge, thumb along the near side
        return 'terminal'
    grip(P, side, k); _thumb_set(P, side, SCAN_T)        # thumb along the shell's side, off the screen
    return 'wrap'

def add_scanner(P, side='r', size=SCANNER, screen_mat=None):
    """a handheld scanner (rugged terminal), held like a big phone (SCANNER_HOLD), screen up (away from the palm), scan window
    at the far end. P['scanner'], P['scanner_screen'], P['scanner_slot'] (empty where a printed slip comes out)."""
    import bmesh
    arm = P['arm']; nm = arm.name + '_scanner'; L = _hand_len(P, side)
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0] * (0.85 if v.co.y < 0 else 1.0); v.co.y *= size[1]; v.co.z *= size[2]
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=3, affect='EDGES', profile=0.5)
    bm.to_mesh(me); bm.free(); me.materials.append(_mat('afk_scanner', '#26292e', 0.45))
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(nm, me); P['col'].objects.link(o); P['mesh'].append(o)
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'hand_' + side
    if SCANNER_HOLD == 'phone':                          # held like a big phone (rugged handheld terminal)
        B = arm.data.bones; Mi = B['hand_' + side].matrix_local.inverted()
        gy = (Mi @ B['middle_03_' + side].head_local).y + 0.004 - size[0] / 2 if 'middle_03_' + side in B else GRIP_Y
        o.location = (0.0, gy - L, (GRIP_Z - PHONE[2] / 2) * _hand_k(P, side) + size[2] / 2)   # far long edge at the last finger joint
        o.rotation_euler = (0, 0, math.radians(-90))     # its top (scan window) towards the thumb, like the phone
    else:                                                # 'remote': long axis along the hand (before 11 Dec 2026)
        o.location = _in_hand(P, side, 0.0, -0.06, 0.026); o.location.y += size[1] * 0.5; o.location.z += size[2] / 2   # back on the palm skin
        o.rotation_euler = (0, 0, 0)
    bpy.ops.mesh.primitive_plane_add(size=1); sc = bpy.context.object; sc.name = nm + '_screen'
    for c in list(sc.users_collection): c.objects.unlink(sc)
    P['col'].objects.link(sc); P['mesh'].append(sc)
    for v in sc.data.vertices: v.co.x *= size[0] * 0.72; v.co.y *= size[1] * 0.38
    sc.parent = o; sc.location = (0, size[1] * 0.12, size[2] / 2 + 0.0005)
    sc.data.materials.append(screen_mat or _mat('afk_scanner_scr', '#0b1520', 0.1, emit='#7fb6ff'))
    win = _box(P, nm + '_win', (size[0] * 0.6, 0.004, size[2] * 0.5), _mat('afk_scanner_win', '#3a0c0c', 0.1, emit='#ff3020'), 0.0)
    win.parent = o; win.location = (0, size[1] / 2 + 0.001, 0)
    slot = bpy.data.objects.new(nm + '_slot', None); P['col'].objects.link(slot)
    slot.parent = o; slot.location = (0, -size[1] / 2 + 0.03, size[2] / 2)
    P['scanner'] = o; P['scanner_screen'] = sc; P['scanner_slot'] = slot; P['scanner_side'] = side; P['scanner_size'] = tuple(size)
    return o

def scanner_slip(P, out=0.0, length=0.14, mat=None):
    """a paper slip printing from the scanner's top end: out 0..1 (animate over ~1 s). P['slip_print'] (UV 0..1)."""
    if 'slip_print' not in P:
        bpy.ops.mesh.primitive_plane_add(size=1); s_ = bpy.context.object; s_.name = P['arm'].name + '_slip'
        for c in list(s_.users_collection): c.objects.unlink(s_)
        P['col'].objects.link(s_); P['mesh'].append(s_)
        for v in s_.data.vertices: v.co.x *= 0.058; v.co.y = (v.co.y + 0.5) * length
        s_.data.materials.append(mat or _mat('afk_paper', '#f6f4ee', 0.7))
        s_.parent = P['scanner_slot']; s_.rotation_euler = (math.radians(-100), 0, 0)
        P['slip_print'] = s_
    s_ = P['slip_print']; s_.scale = (1, max(out, 1e-3), 1); s_.hide_render = out <= 0.001
    return s_

def hold_scanner(P, raise_=0.0, target=None, side=None):
    """scanner in hand: raise_ 0 = held at the waist pointing forward and down, 1 = at chest height with the scan
    window aimed at target (world point: a card, a phone, a dog for a photo) and the screen tilted to the eyes.
    Animate 0 -> 1 over ~0.6 s. Lean in with pose(..., bend=0.15) to read."""
    side = side or P.get('scanner_side', 'r'); sgn = 1 if side == 'l' else -1
    rest = P['rest']; sh = _torso(P, rest['upperarm_' + side])
    e = eye(P)
    C0 = Vector((0.22, sgn * 0.17, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z) + 0.04))
    r0 = _frame(Vector((1, -sgn * 0.15, -0.55)), Vector((0.3, -sgn * 0.6, 1)))
    C1 = sh + Vector((0.36, -sgn * 0.12, -0.13)) * (P['leg'] / 0.9)
    if target is not None:
        tb = _body_mw(P).inverted() @ Vector(target)
        y1 = (tb - C1).normalized()
    else:
        y1 = Vector((1, 0, -0.35)).normalized()
    z1 = (e - C1).normalized()
    r1 = _frame(y1, z1)
    u = _ss(raise_)
    C = C0.lerp(C1, u); r3, co = _scanner_hand(P, side, _mix_r(r0, r1, u))
    _arm_to(P, side, C - r3 @ co, r3, Vector((-0.25, sgn * 0.55, sh.z - 0.5)),
            free=(r3 @ (P['scanner'].rotation_euler.to_matrix() @ Vector((0, 1, 0))), C, 25.0))  # may roll a little
    style = _scanner_fingers(P, side, 0.85)
    _fit(P, side, P['scanner'], style)
    if style == 'terminal': _wrap_thumb(P, side, P['scanner'], P.get('scanner_size', SCANNER), SCAN_T, taper=0.85, inset=0.009, deep=0.02, drop=0.012, round_all=True)

def _phone_ear_turn(P, side, u):
    """turn the phone in the hand for a call: u 0 = reading hold (its top towards the thumb), 1 = its top towards
    the fingertips (palm on its back, fingers up the back of it towards the ear: how people hold a phone to the ear)"""
    ph = P.get('ph')
    if ph is None: return
    old = ph.get('afk_ear', 0.0); new = 90.0 * u * (1 if side == 'r' else -1)
    if abs(old - new) < 1e-6: return
    ph.rotation_euler = (Matrix.Rotation(math.radians(new - old), 3, 'Z') @ ph.rotation_euler.to_matrix()).to_euler()
    ph['afk_ear'] = new
    P.get('grasp_placed', set()).discard(ph.name)

def phone_ear(P, k=1.0, side='r'):
    """phone to the ear (a call): k 0 = hold_phone at the chest, 1 = screen on the cheek, phone along the jaw. On
    the way up the phone turns in the hand (its top to the fingertips), so the hand comes from below, the elbow down
    in front: the wrist stays in human range (11 Dec 2026)."""
    hold_phone(P, 0.2, side=side)
    T = P['T']; hd = T['hd_' + side]; sgn = 1 if side == 'l' else -1
    r0 = hd.rotation_euler.to_matrix(); w0 = hd.location.copy()
    u = _ss(k)
    _phone_ear_turn(P, side, u)
    ear = _torso(P, P['rest']['head'] + Vector((0.01, sgn * 0.085, 0.06)))
    z = Vector((0.15, -sgn, 0.0))                          # screen into the cheek
    x = Vector((-0.45, 0, 1.0))                            # the phone's long axis: from the mouth up to the ear
    z = z.normalized(); x = (x - z * x.dot(z)).normalized()
    Mp = Matrix((x, z.cross(x), z)).transposed()           # the phone's frame: top, across, screen
    if P.get('ph') is not None:                            # hand = phone frame through the phone's turn in the hand
        r1 = Mp @ Matrix.Rotation(math.radians(-90), 3, 'Z') @ P['ph'].rotation_euler.to_matrix().inverted()
    else:
        r1 = _frame(x, z)
    C1 = ear + Vector((0.035, sgn * 0.012, -0.045))
    w1 = C1 - r1 @ _phone_off(P, side)
    _arm_to(P, side, w0.lerp(w1, u), _mix_r(r0, r1, u), Vector((0.35, sgn * 0.45, P['rest']['upperarm_' + side].z - 0.7)),
            free=(z, C1, 110.0 * u, 0.0))                  # the phone may turn on the cheek, not leave it
    grip(P, side)
    _fit(P, side, P.get('ph'), 'phone')
    _wrap_thumb(P, side, P.get('ph'), PHONE, PHONE_T)

def thumb(P, tap=0.0, swipe=0.0, side='r'):
    """the phone hand's thumb: tap 0..1 presses the screen centre, swipe -1..1 slides it across (after hold_phone)"""
    grip(P, side)                                          # thumb resting on the phone's near edge
    pb = P['arm'].pose.bones
    if tap > 0:
        bns = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
        qe = [pb[b].rotation_quaternion.copy() for b in bns]
        _thumb_set(P, side, PHONE_TAP)
        for b, q0 in zip(bns, qe):
            q1 = pb[b].rotation_quaternion.copy()
            if q0.dot(q1) < 0: q1.negate()
            pb[b].rotation_quaternion = q0.slerp(q1, _ss(tap))
    if swipe:
        B = P['arm'].data.bones; b = B['thumb_01_' + side]
        n = B['hand_' + side].matrix_local.to_3x3().col[2]
        ax = (b.matrix_local.to_3x3().inverted() @ n).normalized()
        pb = P['arm'].pose.bones['thumb_01_' + side]
        pb.rotation_quaternion = Quaternion(ax, math.radians(18 * swipe)) @ pb.rotation_quaternion
    _fit(P, side, P.get('ph'), 'phone')

def thumb_at(P, u, v, lift=0.0, press=0.0, side='r'):
    """the phone hand's thumb pad on the screen at (u, v): u 0..1 from the left edge as the holder sees the screen, v
    0..1 from the top (a screen pixel x, y -> u = x / width, v = y / height). lift 0..1 raises the pad off the glass
    (~2 cm at 1: animate 1 -> 0 -> 1 for a tap), press (m) sinks it (keep 0: touching). Call after hold_phone, best
    with phone_grip(P, 'thumb') before it. No thumb skin goes into the phone; where the thumb can't reach, it stops
    as close as it can: the result's 'err' (m) says how far the pad is from the point. ~5-15 s per new pose on a
    laptop CPU, then cached (u, v rounded to 0.002)."""
    import grasp
    ph = P.get('ph')
    if ph is None: return {}
    P.setdefault('held', {})[side] = ([ph], 'phone')
    pb = P['arm'].pose.bones; names = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    rest = P.get('thumb_rest', {}).get(side)             # start from the fitted thumb resting on the near edge
    if rest:
        for n, q in zip(names, rest): pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = q
    else: _thumb_set(P, side, PHONE_T)
    bpy.context.view_layer.update()
    Fh = P['arm'].matrix_world @ pb['hand_' + side].matrix
    key = ('thumb_at', side, round(u / 0.002), round(v / 0.002), round(lift, 3), round(press, 4)) + grasp._key(P, side, [ph], 'thumb', Fh)
    cache = P.setdefault('grasp_cache', {})
    if key in cache:
        for n, q in zip(names, cache[key][0]): pb[n].rotation_quaternion = q
        return cache[key][1]
    base = [grasp._q(pb[n]) for n in names]
    r = grasp.thumb_at(P, side, ph, PHONE, (u, v), lift=lift, press=press, base=base)
    cache[key] = ([grasp._q(pb[n]) for n in names], r)
    return r

def hands_on(P, center, width=0.30, k=1.0, depth=0.0):
    """both hands on an object (a bag on the lap, a small dog being lifted): palms on its left and right sides at
    center (world point), width apart. Animate center to lift it; parent the object to P['hold'] (an empty that
    follows center) or move it yourself."""
    cb = _body_mw(P).inverted() @ Vector(center)
    for side in ('l', 'r'):
        sgn = 1 if side == 'l' else -1
        z = Vector((0.0, -sgn, 0.0))                       # palm faces the object
        y = Vector((0.6, 0, -0.8))                         # fingers forward and down along its side
        r3 = _frame(y, z)
        contact = cb + Vector((-depth, sgn * width / 2, 0))
        hl = _hand_len(P, side)
        wrist = contact - r3.col[1] * (hl * 0.9) - r3.col[2] * 0.02
        # the palm rests on the object's side: it may turn in that plane round the contact (fingers more forward or more
        # down) but never come in towards the shoulder, else the wrist clamp turns it into the object (11 Dec 2026,
        # Reel 24: forearms at their roll stop as the dog landed on his lap, both hands 2 cm into it)
        _arm_to(P, side, wrist, r3, Vector((-0.4, sgn * 0.6, P['rest']['upperarm_' + side].z - 0.45)),
                free=(z, contact, HAND_ON_SPIN_MAX, 0.0, HAND_ON_SPIN))
        relax(P, side, 0.9)

def grip_point(P, side='l', drop=0.04):
    """an empty at the closed hand's grip that follows the hand's position only (a bag parented to it hangs
    straight down and swings with the arm). Use with pose(..., arms='carry_l')."""
    key = 'grip_' + side
    if key in P: return P[key]
    e = bpy.data.objects.new(P['arm'].name + '_' + key, None); P['col'].objects.link(e)
    c = e.constraints.new('COPY_LOCATION'); c.target = P['arm']; c.subtarget = 'hand_' + side; c.head_tail = 1.0
    P[key] = e
    return e

def carry(P, side='l'):
    """a closed fist round a bag handle (call after pose with arms='carry_<side>')"""
    grip(P, side, 1.0)

def shake_no(t, t0=0.0, dur=0.9, n=2, amp=math.radians(14)):
    """yaw for look() that shakes the head "no" n times between t0 and t0 + dur (eases in and out)"""
    if t < t0 or t > t0 + dur: return 0.0
    u = (t - t0) / dur
    return amp * math.sin(2 * math.pi * n * u) * math.sin(math.pi * u)

def hide_head(P, on=True):
    """POV shots: hide the head (skin weighted to the head bone), hair, eyes, brows, lashes and any cap, keeping the
    neck, arms and hands. Toggle per shot (on=False shows it again)."""
    skin = P.get('skin')
    if skin is not None:
        vg = skin.vertex_groups.get('afk_head')
        if vg is None:
            # the head plus the face bones (12 Dec 2026, Reel 23: face.setup moves upper-lid skin from 'head' to
            # lid_l/lid_r, so with 'head' alone that skin floated at a POV camera)
            idx = {skin.vertex_groups[n].index for n in ('head', 'lid_l', 'lid_r', 'eye_l', 'eye_r')
                   if n in skin.vertex_groups}
            vg = skin.vertex_groups.new(name='afk_head')
            if idx:
                for v in skin.data.vertices:
                    w = sum(g.weight for g in v.groups if g.group in idx)
                    if w > 0.35: vg.add([v.index], 1.0, 'REPLACE')
            m = skin.modifiers.new('afk_hidehead', 'MASK'); m.vertex_group = 'afk_head'; m.invert_vertex_group = True
        skin.modifiers['afk_hidehead'].show_render = on; skin.modifiers['afk_hidehead'].show_viewport = on
    for o in P.get('own', []) + [o for o in P['mesh'] if '_cap_' in o.name]:
        k_ = _kind(o)
        if k_ in ('hair', 'eyes', 'brow') or '_cap_' in o.name:
            o.hide_render = on; o.hide_viewport = on

# ---------- Reel 25 (train): door, wave, whistle, handheld, run (10 Dec 2026) ----------
# ---- a light that follows the face (22 Dec 2026, Blender process review). Sets are lit for the set: in the bus the light
# comes from the ceiling, at a desk from a lamp, and look.hero_light() stands at one world point. So a face in a close-up
# had dark sockets and flat cheeks whenever the person was anywhere else. face_light() gives each figure two small
# lamps of its own, placed from the camera every frame:
#   key   a soft disc 35 degrees off the lens axis and 20 degrees above the eye line, on the side the face is turned to
#   eye   a weak disc just beside the lens: a catch light in the eyes and a little fill under the brows
# Both light ONLY this figure (Cycles light linking to the figure's collection), so they do not show on the set, in the
# bus glass or on another face, and both are hidden from the camera. Energies are given for a face 1.8 m from the
# lens and scale with the square of the real distance, so the face is lit the same in a wide shot and a close-up.
FACE_LIGHT = dict(key=5.0, eye=2.2, key_deg=35.0, up_deg=20.0, dist=1.2, key_size=0.5, eye_size=0.35,
                  key_col=(1.0, 0.93, 0.84), eye_col=(1.0, 0.96, 0.9))
def face_light(P, cam, k=1.0, side=None, key=None, eye=None):
    """call every frame after the figure and the camera are posed. k scales both lamps (0 switches them off; a night
    exterior wants about 0.5, a bright day 1.5); side = +1 / -1 forces the key to the camera's right / left (default:
    the side the face is turned to, so the near cheek falls away into shade); key / eye override the two energies (W
    at 1.8 m). Returns the two lamp objects."""
    F = FACE_LIGHT
    L = P.get('face_light')
    if L is None:
        sc = bpy.context.scene; L = []
        for nm, size, col in (('key', F['key_size'], F['key_col']), ('eye', F['eye_size'], F['eye_col'])):
            d = bpy.data.lights.new(P['root'].name + '_fl_' + nm, 'AREA'); d.shape = 'DISK'; d.size = size; d.color = col
            o = bpy.data.objects.new(d.name, d); sc.collection.objects.link(o)
            o.visible_camera = False
            try: o.light_linking.receiver_collection = P['col']
            except Exception: pass                                        # no light linking (old Blender): it lights the set too
            L.append(o)
        P['face_light'] = L
    arm = P['arm']; pb = arm.pose.bones; mw = arm.matrix_world
    if 'eye_l' in pb: mid = (mw @ pb['eye_l'].head + mw @ pb['eye_r'].head) * 0.5
    else: mid = eye_world(P)
    camp = cam.matrix_world.translation
    to_cam = camp - mid; dist = max(to_cam.length, 0.2); d0 = to_cam / dist
    hf = mid - mw @ pb['head'].head; hf.z = 0.0
    hf = hf.normalized() if hf.length > 1e-6 else d0
    flat = Vector((d0.x, d0.y, 0.0)); flat = flat.normalized() if flat.length > 1e-6 else Vector((1, 0, 0))
    if side is None:
        turn = flat.x * hf.y - flat.y * hf.x                  # > 0: the face is turned to the camera's left
        side = -1.0 if turn > 0.05 else 1.0
    a = R(F['key_deg']) * (-side)                             # rotate the lens direction about the world's up axis
    kd = Vector((flat.x * math.cos(a) - flat.y * math.sin(a), flat.x * math.sin(a) + flat.y * math.cos(a), 0.0))
    kd = (kd * math.cos(R(F['up_deg'])) + Vector((0, 0, math.sin(R(F['up_deg']))))).normalized()
    scale = k * (dist / 1.8) ** 2
    keyo, eyeo = L
    keyo.location = mid + kd * F['dist']
    keyo.rotation_euler = (mid - keyo.location).to_track_quat('-Z', 'Y').to_euler()
    keyo.data.energy = (F['key'] if key is None else key) * k * (F['dist'] / 1.2) ** 2
    right = cam.matrix_world.to_3x3().col[0].normalized(); upc = cam.matrix_world.to_3x3().col[1].normalized()
    eyeo.location = camp + right * (0.25 * side) + upc * 0.22
    eyeo.rotation_euler = (mid - eyeo.location).to_track_quat('-Z', 'Y').to_euler()
    eyeo.data.energy = (F['eye'] if eye is None else eye) * scale
    return keyo, eyeo

def eye_world(P):
    """world position of the eyes (put a POV camera here; hide_head(P) first)"""
    return _body_mw(P) @ eye(P)

def _to_body(P, point=None, vec=None):
    Mi = _body_mw(P).inverted()
    if point is not None: return Mi @ Vector(point)
    return (Mi.to_3x3() @ Vector(vec)).normalized()

def _hang(P, side):
    """an IK hand target for an arm hanging at the side (start pose for blends)"""
    sgn = 1 if side == 'l' else -1; rest = P['rest']; sc = P['leg'] / 0.9
    sh = _torso(P, rest['upperarm_' + side])
    wrist = sh + Vector((0.04, sgn * 0.05, -0.52 * sc))
    return wrist, _frame(Vector((0.1, 0, -1)), Vector((0, -sgn, 0)))

PALM = (0.0, 0.06, 0.025)            # palm centre from the wrist in the hand bone's frame (y along the hand, z out of the palm)

HAND_ON_PALM = True   # 11 Dec 2026: hand_on lays the PALM flat (the hand bone's own z is ~40 deg off the palm plane:
                      # the palm sat thumb-side down, thumb tip ~5 cm into the desk, little finger side lifted)
def _palm_off(P, side):
    """the hand bone's rotation relative to the palm frame (y: wrist -> middle knuckle, z: out of the palm, square
    to the wrist / index knuckle / little knuckle plane), from the rest pose; cached per figure"""
    c = P.setdefault('_palm_off', {})
    if side not in c:
        B = P['arm'].data.bones; h = lambda n: B[n].head_local
        w = h('hand_' + side); n = (h('index_01_' + side) - w).cross(h('pinky_01_' + side) - w)
        rp = _frame(h('middle_01_' + side) - w, -n if side == 'l' else n)
        c[side] = rp.inverted() @ B['hand_' + side].matrix_local.to_3x3()
    return c[side]

PALM_SKIN = 0.29     # palm skin's distance out of the palm frame, per wrist -> middle knuckle length (pax_f 0.29,
                     # pax_m 0.26, kid_5 0.36; measured 11 Dec 2026)
def _knuckle_len(P, side):
    B = P['arm'].data.bones
    return (B['middle_01_' + side].head_local - B['hand_' + side].head_local).length

def _hand_fk(P, side, rots):
    """rest-hand forward kinematics: {bone: Quaternion (pose basis)} -> {bone: (head, tail)} in armature rest space,
    the hand itself at rest (so the result is in the same space as _palm_off's palm frame)"""
    B = P['arm'].data.bones; M = {}; out = {}
    def mat(n):
        if n in M: return M[n]
        b = B[n]
        if n == 'hand_' + side: m = b.matrix_local.copy()
        else: m = mat(b.parent.name) @ b.parent.matrix_local.inverted() @ b.matrix_local @ rots.get(n, Quaternion()).to_matrix().to_4x4()
        M[n] = m; return m
    for n in rots:
        m = mat(n); out[n] = (m.translation.copy(), m @ Vector((0, B[n].length, 0)))
    return out

def _flat_fingers(P, side):
    """curls (radians) that lay the fingers and thumb on the surface under a flat palm (hand_on): each finger keeps
    a soft natural bend and its first joint is solved so the finger rests on the surface; the thumb's base turns
    turns (about the hand's long axis and towards the index finger) so its tip rests on the surface, clear of the
    index finger and as close in as that allows. Cached per figure."""
    c = P.setdefault('_flat_fingers', {})
    if side in c: return c[side]
    import limits
    B = P['arm'].data.bones; h = lambda n: B[n].head_local
    w = h('hand_' + side); nrm = (h('index_01_' + side) - w).cross(h('pinky_01_' + side) - w)
    rp = _frame(h('middle_01_' + side) - w, -nrm if side == 'l' else nrm); z = rp.col[2]
    L = _knuckle_len(P, side)
    zd = PALM_SKIN * L + 0.004 - 0.09 * L                 # finger centre line: on the surface (finger radius ~0.09 L)
    hz = B['hand_' + side].matrix_local.to_3x3().col[2]
    def curl_q(n, ang):
        b = B[n]; y = b.matrix_local.to_3x3().col[1]; ax = y.cross(hz)
        return Quaternion((b.matrix_local.to_3x3().inverted() @ ax.normalized()).normalized(), limits.clamp_curl(n[:-2], ang))
    def turn_q(n, ang, q0, axis=(0, 1, 0)):
        b = B[n]; ax = B['hand_' + side].matrix_local.to_3x3() @ Vector(axis)
        return Quaternion((b.matrix_local.to_3x3().inverted() @ ax).normalized(), ang) @ q0
    hgt = lambda p: (p - w).dot(z)                        # + = towards the surface
    out = {}
    for f in ('index', 'middle', 'ring', 'pinky'):
        a2, a3 = math.radians(6), math.radians(4)
        names = ['%s_0%d_%s' % (f, j, side) for j in (1, 2, 3)]
        def low(a1):
            fk = _hand_fk(P, side, {names[0]: curl_q(names[0], a1), names[1]: curl_q(names[1], a2), names[2]: curl_q(names[2], a3)})
            return max(hgt(fk[names[1]][0]), hgt(fk[names[2]][0]), hgt(fk[names[2]][1]))
        lo_, hi_ = math.radians(-20), math.radians(60)
        if low(lo_) > zd: a1 = lo_
        elif low(hi_) < zd: a1 = hi_
        else:
            for _ in range(30):
                m_ = 0.5 * (lo_ + hi_)
                if low(m_) < zd: lo_ = m_
                else: hi_ = m_
            a1 = lo_
        out[f] = (a1, a2, a3)
    tn = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]
    j1, j2, j3 = math.radians(4), math.radians(6), math.radians(6)
    ix = _hand_fk(P, side, {'index_01_' + side: curl_q('index_01_' + side, out['index'][0]), 'index_02_' + side: curl_q('index_02_' + side, out['index'][1])})
    ip = [ix['index_01_' + side][0], ix['index_01_' + side][1], ix['index_02_' + side][1]]
    def thumb(th, sw):
        q = turn_q(tn[0], sw, turn_q(tn[0], th, curl_q(tn[0], j1)), (0, 0, 1))
        fk = _hand_fk(P, side, {tn[0]: q, tn[1]: curl_q(tn[1], j2), tn[2]: curl_q(tn[2], j3)})
        tip = fk[tn[2]][1]
        return hgt(tip), min((tip - p).length for p in ip), (tip - ip[0]).length
    best = None                                           # tip resting on the surface, clear of the index finger,
    for sw_ in range(-40, 41, 5):                         # as close in to the hand as that allows (a relaxed thumb),
        for th_ in range(-60, 61, 2):                     # with the least turn
            th, sw = math.radians(th_), math.radians(sw_)
            hz_, gap, d0 = thumb(th, sw)
            if zd - 0.012 <= hz_ <= zd + 0.002 and gap >= 0.2 * L:
                sc = d0 + 0.0002 * (abs(th_) + abs(sw_))
                if best is None or sc < best[0]: best = (sc, th, sw)
    out['thumb'] = (best[1], j1, j2, j3, best[2]) if best else (0.0, j1, j2, j3, 0.0)
    c[side] = out
    return out

HAND_ON_SPIN = 20.0   # deg a palm on a surface turns freely about the surface normal to spare the wrist
HAND_ON_SPIN_MAX = 80.0   # ...and up to this, at a growing cost, when the asked finger direction can't be reached
                          # flat (seated, hand low and close: the forearm can't roll far enough; 11 Dec 2026, launch
                          # showcase desk: the clamp rolled the palm thumb-down into the desk instead)

def limits_pull(share):
    import limits
    return limits.PULL_MAX * share

def hand_on(P, side, point, normal, along=(0, 0, 1), k=1.0):
    """put <side> palm flat on a surface: point = world point under the palm, normal = the surface's outward normal
    (world, towards the hand), along = world direction the fingers point (made flat to the surface). k 0..1 blends
    from a hanging arm. Use with pose(..., arms='keep_<side>')."""
    sgn = 1 if side == 'l' else -1
    pb_ = _to_body(P, point=point); n = _to_body(P, vec=normal); a = _to_body(P, vec=along)
    r1 = _frame(a, -n)                                   # palm faces the surface
    if HAND_ON_PALM:                                     # the real palm (heel + knuckles) flat, not the hand bone's z
        L = _knuckle_len(P, side)
        w1 = pb_ + n * 0.004 - r1 @ Vector((0.0, 0.70 * L, PALM_SKIN * L))
        r1 = r1 @ _palm_off(P, side)
    else:
        w1 = pb_ + n * 0.004 - r1 @ Vector(PALM)
    w0, r0 = _hang(P, side)
    u = _ss(k)
    sh = _torso(P, P['rest']['upperarm_' + side])
    # a palm placed on a surface may turn about the surface normal (round the palm point: freely up to HAND_ON_SPIN,
    # then at a cost up to HAND_ON_SPIN_MAX, so it stays flat where the fingers can't point the asked way) but never
    # come in towards the shoulder: that would lift it off or push it into the surface (11 Dec 2026, showcase desk)
    _arm_to(P, side, w0.lerp(w1, u), _mix_r(r0, r1, u), Vector((-0.35, sgn * 0.6, sh.z - 0.45)),
            free=(n, pb_ + n * 0.004, HAND_ON_SPIN_MAX * u, limits_pull(1.0 - u), HAND_ON_SPIN * u))
    if HAND_ON_PALM:                                     # fingers and thumb lie on the surface (worked out once
        FL = _flat_fingers(P, side)                      # per figure from the rest hand, see _flat_fingers)
        for f in ('index', 'middle', 'ring', 'pinky'):
            for j in (1, 2, 3): _curl(P, '%s_0%d_%s' % (f, j, side), FL[f][j - 1] * u, side)
        th, j1, j2, j3, sw = FL['thumb']
        _curl(P, 'thumb_01_' + side, j1 * u, side); _turn(P, 'thumb_01_' + side, (0, 1, 0), th * u, side)
        _turn(P, 'thumb_01_' + side, (0, 0, 1), sw * u, side)
        _curl(P, 'thumb_02_' + side, j2 * u, side); _curl(P, 'thumb_03_' + side, j3 * u, side)
        return
    for f in ('index', 'middle', 'ring', 'pinky'):        # fingers nearly flat, a little grip on an edge
        for j, a_ in ((1, 10), (2, 14), (3, 8)): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a_ * u), side)
    for j, a_ in ((1, 4), (2, 6), (3, 6)): _curl(P, 'thumb_0%d_%s' % (j, side), math.radians(a_ * u), side)

LEAN_OUT_MAX = 0.48
def lean_out(P, loc, face, t, k, frame_pt, frame_normal, side='l', yaw=0.0, lean=0.42, frame_up=(0, 0, 1)):
    """lean out of an open train door to look along the platform, one hand on the door frame, and pull back in by
    animating k 1 -> 0. loc/face: where she stands in the doorway, facing out. frame_pt/frame_normal: world point on
    the door frame's inner face (the post beside her, at about shoulder height) and that face's normal (pointing
    into the opening, towards her hand). yaw: look along the platform (radians, + = her left). lean is capped at
    LEAN_OUT_MAX. Only the frame hand is posed: a card in the other hand needs hold_card(P, 0, side=...) after."""
    u = _ss(k)
    lean = min(lean, LEAN_OUT_MAX)        # past ~0.48 spine_01 goes over its range (Reel 25: 0.55 gave 32 / 30 deg)
    pose(P, loc, face, t, 0.0, arms='keep_' + side, bend=lean * u)
    hand_on(P, side, frame_pt, frame_normal, along=frame_up, k=1.0)
    look(P, -0.25 * lean * u, yaw * u)

def wave_card(P, t, k=1.0, aim=0.0, side='r', name='card', rate=1.8, amp=1.0, height=0.30):
    """hold a card up high and wave it at someone a few metres away (aim: radians from facing, + = her left).
    k 0..1 raises it (from hold_card's resting pose); rate = waves per second."""
    # 17 Dec 2026 (Reel 25): the wave used to move and roll the hand target AFTER hold_card's wrist fix, so the wrist
    # twist went past its limit at the ends of the swing (pax_f, amp 0.8: -45..-46 deg). Now the wave goes into the
    # hold's target and fix_wrist / the grip fit see it (the card may turn a little in its own plane to spare the wrist).
    w = amp * _ss(k) * math.sin(2 * math.pi * rate * t)
    lat = Vector((-math.sin(aim), math.cos(aim), 0))
    off = lat * (0.07 * w) + Vector((0, 0, 0.015 * abs(w)))
    turn = Matrix.Rotation(0.30 * w, 3, Vector((math.cos(aim), math.sin(aim), 0)))
    hold_card(P, k, aim=aim, side=side, name=name, height=height * _ss(k), reach=1.05, wave=(off, turn))

WHISTLE = (0.052, 0.011)              # whistle length, radius

def add_whistle(P, side='r', mat=None):
    """a small conductor's whistle in a loose fist, mouthpiece out at the index side (P['whistle'])"""
    arm = P['arm']; nm = arm.name + '_whistle'
    bpy.ops.mesh.primitive_cylinder_add(radius=WHISTLE[1], depth=WHISTLE[0], vertices=24); o = bpy.context.object; o.name = nm
    for c in list(o.users_collection): c.objects.unlink(o)
    P['col'].objects.link(o); P['mesh'].append(o)
    o.data.materials.append(mat or _mat('afk_whistle', '#c9c7c0', 0.25, 0.9))
    for f in o.data.polygons: f.use_smooth = True
    sx = 1 if side == 'r' else -1
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'hand_' + side
    o.location = _in_hand(P, side, sx * 0.040, 0.045, 0.030); o.rotation_euler = (0, math.radians(90), 0)   # across the fist, 3 cm out
    P['whistle'] = o; P['whistle_side'] = side
    return o

def whistle(P, k=1.0, side=None):
    """blow the whistle: k 0 = fist hanging, 1 = mouthpiece at the lips (hold ~0.6 s, then back)"""
    side = side or P.get('whistle_side', 'r'); sgn = 1 if side == 'l' else -1; sx = -sgn
    rest = P['rest']
    mouth = _torso(P, rest['head'] + Vector((0.11, 0.0, -0.022)))
    o = P['whistle']; L = _hand_len(P, side)
    tip = Vector((o.location.x + sx * WHISTLE[0] / 2, o.location.y + L, o.location.z))   # mouthpiece, from the wrist
    x = Vector((-0.9, 0.0, 0.44)) * sx                  # the whistle's axis (hand +x, right hand) up and back into the mouth
    z = Vector((0.0, -sgn * 0.6, -1.0))                # palm down and in, towards her midline
    z = (z - x * z.dot(x)).normalized(); y = z.cross(x)
    x = x.normalized()
    r1 = _frame(y, z)
    w1 = mouth + Vector((0.012, 0, 0)) - r1 @ tip
    w0, r0 = _hang(P, side)
    u = _ss(k)
    sh = _torso(P, rest['upperarm_' + side])
    _arm_to(P, side, w0.lerp(w1, u), _mix_r(r0, r1, u), Vector((0.15, sgn * 0.6, sh.z - 0.6)))
    fist(P, side)
    _fit(P, side, P['whistle'], 'fist')

def fist(P, side='r', k=1.0):
    """a loose fist (holding a whistle, a strap, a bag handle)"""
    for f, a1, a2, a3 in (('index', 62, 88, 40), ('middle', 70, 92, 44), ('ring', 76, 94, 46), ('pinky', 80, 94, 46)):
        for j, a in ((1, a1), (2, a2), (3, a3)): _curl(P, '%s_0%d_%s' % (f, j, side), math.radians(a * k), side)
    _thumb_set(P, side, FIST_T, k)                       # thumb over the curled index finger
FIST_T = dict(swing=-55.0, flat=-30.0, j2=30.0, j3=26.0)

def read_scanner(P, k=1.0, side=None):
    """hold the handheld up and read it: k 0 = at the waist, 1 = about 35 cm in front of the eyes, a little low,
    screen square to her eyes; her head tips down to it."""
    side = side or P.get('scanner_side', 'r'); sgn = 1 if side == 'l' else -1
    rest = P['rest']; sh = _torso(P, rest['upperarm_' + side])
    e = eye(P)
    C1 = e + Vector((0.30, -sgn * 0.05, -0.27)) * (P['leg'] / 0.9)
    z1 = (e - C1).normalized()                           # screen to the eyes
    y1 = Vector((1.0, -sgn * 0.1, 0.25))
    r1 = _frame(y1, z1)
    C0 = Vector((0.22, sgn * 0.17, 0.5 * (rest['thigh_l'].z + rest['spine_01'].z) + 0.04))
    r0 = _frame(Vector((1, -sgn * 0.15, -0.55)), Vector((0.3, -sgn * 0.6, 1)))
    u = _ss(k)
    C = C0.lerp(C1, u); r3, co = _scanner_hand(P, side, _mix_r(r0, r1, u))
    _arm_to(P, side, C - r3 @ co, r3, Vector((-0.25, sgn * 0.55, sh.z - 0.5)),
            free=(r3 @ (P['scanner'].rotation_euler.to_matrix() @ Vector((0, 0, 1))), C, 30.0))  # turns on the screen axis
    style = _scanner_fingers(P, side, 0.55)
    _fit(P, side, P['scanner'], style)
    if style == 'terminal': _wrap_thumb(P, side, P['scanner'], P.get('scanner_size', SCANNER), SCAN_T, taper=0.85, inset=0.009, deep=0.02, drop=0.012, round_all=True)
    look(P, 0.42 * u, 0.0)
