"""Copied from Reel 23 (reels/23-data-slaaet-fra/blender/fill.py at b85cecd) for Reel 28, 1 Jan 2027, unchanged but for the switch.
Skin under the sleeves and inside the collar (31 Dec 2026, the PC's test picture send@35.0). The people library hides the skin
right up to the edge of the clothes, so where a loose sleeve or collar stands off the body the camera saw a dark gap and a hard,
stepped skin edge: c1's T-shirt sleeves and collar from behind. fill_openings is Reel 26's skinfill.py (2211d8b; media main's
human.fill_openings + fill_neck, PR 75/81/82, with `steps`), poke is Reel 24's fill.py (main's checks.cuff_poke). Only change: the arm
region also takes the upper arms, because a T-shirt sleeve ends there. Skin only (vertex groups + one displace), no pose, so
steady.json and povgrip.json stay valid. R28_FILL=0 switches it off.
close_cuffs and hang_card are Reel 26's too (same inspector, insp_b in male_casualsuit05): the suit cuff's loose lining ring, and the
ID card's lower corner that sank into the jacket (the PC's check@22.6, 31 Dec)."""
import bpy, human, os, math
from mathutils import Matrix
ARM_BONES = ('upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thumb_01_l', 'thumb_01_r')
NECK_BONES = ('neck_01', 'head', 'spine_03', 'clavicle_l', 'clavicle_r')
ON = os.environ.get('R28_FILL', '1') == '1'

def fill(P):
    """both openings of one person, in the rest pose; returns (sleeve skin shown, collar skin shown)"""
    if not ON: return (0, 0)
    return fill_openings(P), fill_openings(P, 0.10, 0.006, NECK_BONES, 'afk_neck_skin', (2.0, 3.0, 4.0, 5.0))

def fill_openings(P, wrist=0.07, pull=0.004, region=ARM_BONES, tag='afk_cuff_skin', steps=(2.0, 3.0)):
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
        if g is o or human._kind(g) != 'garment': continue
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
    for f in steps:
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

def poke(P, tag='afk_cuff_skin', depth=0.008, cam=None, scene=None):
    """main's checks.cuff_poke, for the cuff (tag afk_cuff_skin) or the collar (afk_neck_skin): skin shown again that has
    the person's own cloth beneath it in this pose. With cam: (all, seen by the camera); 0 seen is clean"""
    from mathutils.bvhtree import BVHTree
    o = P.get('skin')
    if o is None or o.vertex_groups.get(tag) is None: return (0, 0) if cam else 0
    gix = o.vertex_groups[tag].index; full = 0.99 / o.get(tag + '_top', 1.0); scene = scene or bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get(); trees = []
    for g in P['own']:
        if g is o or human._kind(g) != 'garment' or g.hide_render: continue
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        trees.append(BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        e.to_mesh_clear()
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world; n3 = mw.to_3x3(); n = 0; seen = 0
    eye = cam.matrix_world.translation if cam else None
    for v in me.vertices:
        if not any(g.group == gix and g.weight > full for g in v.groups): continue
        p = mw @ v.co; nr = (n3 @ v.normal).normalized()
        if not any(t.ray_cast(p + nr * 0.0003, -nr, depth)[0] is not None for t in trees): continue
        n += 1
        if cam:
            d = p - eye; L = d.length
            if L > 1e-6 and nr.dot(d) < 0.0:
                hit = scene.ray_cast(dg, eye, d / L, distance=L + 0.01)
                if hit[0] and (hit[1] - p).length < 0.0015: seen += 1
    ev.to_mesh_clear()
    return (n, seen) if cam else n

def close_cuffs(P, back=0.02, off=0.002):
    """the suit's cuff has a short lining that ends in a loose ring wider than the wrist: on a raised hand one looked past it into a black
    sleeve, and two of its faces carried a light blue bit of the shirt's picture. Draws that ring in to the arm, `back` metres further up
    the sleeve and `off` metres from the skin, and gives the lining one dark colour. Call it after fill(). Returns the ring's vertices."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); arm = P['arm']; A = arm.matrix_world; o = P['skin']
    e = o.evaluated_get(dg); em = e.to_mesh(); mw = o.matrix_world
    skin = BVHTree.FromPolygons([mw @ v.co for v in em.vertices], [tuple(q.vertices) for q in em.polygons]); e.to_mesh_clear()
    n = 0
    for g in P['own']:
        if g is o or human._kind(g) != 'garment': continue
        me = g.data; W = g.matrix_world; Wi = W.inverted(); cnt = {}
        for p in me.polygons:
            for k in p.edge_keys: cnt[k] = cnt.get(k, 0) + 1
        rim = {i for k, c in cnt.items() if c == 1 for i in k}; uv = me.uv_layers.active.data
        for s in 'lr':
            h = A @ arm.data.bones['hand_' + s].head_local; ax = (h - A @ arm.data.bones['lowerarm_' + s].head_local).normalized()
            ring = [i for i in rim if (W @ me.vertices[i].co - h).length < 0.07]
            if not ring: continue
            rs = set(ring); lin = [p for p in me.polygons if rs & set(p.vertices)]
            dark = uv[lin[0].loop_start].uv.copy()
            for p in lin:
                for l in p.loop_indices: uv[l].uv = dark
            for i in ring:
                q = W @ me.vertices[i].co - ax * back; c = h + ax * (q - h).dot(ax); d = c - q
                hit = skin.ray_cast(q, d.normalized(), d.length)[0] if d.length > 1e-4 else None
                if hit is not None: me.vertices[i].co = Wi @ (hit - d.normalized() * off); n += 1
        me.update()
    return n

def hang_card(P, out=0.0045, swing=5.0, turn=9.0):
    """the kit hangs the ID card by its middle, so its lower corner by the lapel sank 9 mm into the jacket and looked torn off. This moves it
    `out` metres, swings its foot `swing` degrees out and turns it `turn` degrees to her left, along the chest. Fitted to this jacket
    (male_casualsuit05) over every third frame of hook, change, check and adult. Call it after dress_inspector()."""
    c = P['idcard']
    c.matrix_basis = c.matrix_basis @ Matrix.Translation((out, 0, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(-swing), 4, 'Y')
