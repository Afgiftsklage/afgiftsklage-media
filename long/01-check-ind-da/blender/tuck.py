"""Clothes under clothes: shoes stay under trouser legs, waistbands under sweaters. Copied from Reel 22 (media ffa3c65,
pipeline3d/humans/human.py + checks.py), because this video keeps its kit pinned; drop this file once the pinned kit has human.tuck_layers."""
import bpy, human
from human import _kind, _base
from mathutils import Vector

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
def _framed(cam, scene, p, edge=0.05):
    """is world point p in the camera's picture (plus a small edge)?"""
    from bpy_extras.object_utils import world_to_camera_view
    x, y, z = world_to_camera_view(scene, cam, p)
    return z > 0.0 and -edge <= x <= 1.0 + edge and -edge <= y <= 1.0 + edge
def layer_poke(P, cam, depth=0.03, scene=None):
    """does a shoe show through a trouser leg, or a waistband through a sweater, in the picture? Counts the vertices of an inner
    garment (well under the next one in the rest pose: human.tuck_layers' group) that lie outside it in this pose and that the
    camera sees. Returns {garment: count}, empty = clean."""
    from mathutils.bvhtree import BVHTree
    scene = scene or bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); gs = [o for o in P['own'] if human._kind(o) == 'garment' and not o.hide_render]
    eye = cam.matrix_world.translation; tree = {}; out = {}
    for g in gs:
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        tree[g] = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(q.vertices) for q in me.polygons]); e.to_mesh_clear()
    for g in gs:
        vg = g.vertex_groups.get('afk_tuck_pull'); over = [tree[h] for h in gs if _layer_rank(h) > _layer_rank(g)]
        if vg is None or not over: continue
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; n3 = mw.to_3x3(); n = 0
        for v in me.vertices:
            if not any(q.group == vg.index and q.weight > 0.99 for q in v.groups): continue
            p = mw @ v.co; nr = (n3 @ v.normal).normalized(); d = p - eye; L = d.length
            if nr.dot(d) >= 0.0 or not any(t.ray_cast(p + nr * 0.0003, -nr, depth)[0] is not None for t in over): continue
            if not _framed(cam, scene, p): continue          # outside the picture (glemt8: a commuter beside her phone's view)
            hit = scene.ray_cast(dg, eye, d / L, distance=L + 0.01)
            if hit[0] and (hit[1] - p).length < 0.0015: n += 1
        e.to_mesh_clear()
        if n: out[human._base(g.name)] = n
    return out

# ---- skin inside the collar (23 Dec 2026). The library cuts the skin away right at a t-shirt's neckline, so when somebody turns
# or leans, the raw saw-tooth edge of the skin and a black hole show in the collar (caseD 81.5 s, the man in the red t-shirt).
NECK_BONES = ('neck_01', 'head', 'spine_03', 'clavicle_l', 'clavicle_r')
def fill_neck(P, depth=0.10, pull=0.006):
    """skin down to `depth` metres below the visible neck. Call it after build()."""
    return _fill(P, depth, pull, NECK_BONES, 'afk_neck_skin')
# ---- skin inside a t-shirt's sleeve (31 Dec 2026). The library cuts the upper arm away right at the sleeve's edge, so on a bent or raised
# arm the skin ended in square steps below the hem and the dark inside of the sleeve showed (end 6:58, caseD 1:30, no2a 0:31).
SLEEVE_BONES = ('upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r')
def fill_sleeve(P, depth=0.10, pull=0.005):
    """upper-arm skin up to `depth` metres inside the sleeve of a t-shirt; long sleeves are left alone. Call it after build()."""
    if not any('shirt' in g.name.lower() and 't-' in g.name.lower() for g in P['own']): return 0
    return _fill(P, depth, pull, SLEEVE_BONES, 'afk_sleeve_skin', (2.0, 3.0))
# the short t-shirt of pax_f2 ends above her trousers: only half of the skin between them was there, the background showed through her
WAIST_BONES = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'thigh_r')
def fill_waist(P, depth=0.12, pull=0.005):
    """skin under the hem of a short top and under the edge of the trousers below it. Call it after build()."""
    return _fill(P, depth, pull, WAIST_BONES, 'afk_waist_skin')
def _fill(P, wrist, pull, region, tag, steps=()):
    """Reel 22's newer human.fill_openings (any region, not only the cuffs): show the skin within `wrist` metres (along the
    surface) inside a garment's opening again, pulled in by `pull`, except where the cloth is tighter than the body."""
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
    def under_cloth(i, pull=pull):      # once pulled in, is there still cloth beneath this bit of skin?
        k = pull * min(1.0, dist[i] / 0.015); q = co[i] - nr[i] * k
        return any(t.ray_cast(q + nr[i] * 0.002, -nr[i], 0.02)[0] is not None for t in trees)
    tight = {i for i, d in dist.items() if d > 0.0 and under_cloth(i)}
    tight |= {j for i in tight for j, _ in nb.get(i, ())}       # and the ring around them: the cloth crosses between vertices
    far = {}                                                    # `steps`: where the cloth is tighter, the skin is pulled in two or three times as far instead of staying hidden (Reel 26)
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
    k = next((i for i, m in enumerate(o.modifiers) if m.type == 'ARMATURE'), -1)
    o.modifiers.move(o.modifiers.find(md.name), k + 1)       # right after the armature, before the masks and the subdivision
    P[key] = len(show); return len(show)
