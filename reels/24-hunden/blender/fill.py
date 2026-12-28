"""Skin inside the cuffs and the collar, for Reel 24's older kit (84ec324 has neither).
Copied word for word from media main pipeline3d/humans/human.py (fill_openings, fill_neck; PR 75 + ba800a4), 28 Dec 2026,
after Reel 26's PC test stills (same kit) showed dark gaps between neck and shirt, black jagged necklines and an open black
hole in the sleeve of a hand that holds paper. Call fill(P) after human.build(); R24_FILL=0 turns it off."""
import os, bpy
from mathutils import Vector
from human import _kind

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

def fill(P):
    """both fills on one person; returns (cuff skin shown, neck skin shown)"""
    if os.environ.get('R24_FILL') == '0': return (0, 0)
    return fill_openings(P), fill_neck(P)

def poke(P, tag='afk_cuff_skin', depth=0.008, cam=None, scene=None):
    """main's checks.cuff_poke, for the cuff (tag afk_cuff_skin) or the collar (afk_neck_skin): skin shown again that has
    the person's own cloth beneath it in this pose. With cam: (all, seen by the camera); 0 seen is clean"""
    from mathutils.bvhtree import BVHTree
    o = P.get('skin')
    if o is None or o.vertex_groups.get(tag) is None: return (0, 0) if cam else 0
    gix = o.vertex_groups[tag].index; full = 0.99 / o.get(tag + '_top', 1.0); scene = scene or bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get(); trees = []
    for g in P['own']:
        if g is o or _kind(g) != 'garment' or g.hide_render: continue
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
