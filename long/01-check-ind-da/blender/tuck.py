"""Clothes under clothes: shoes stay under trouser legs, waistbands under sweaters. Copied from Reel 22 (media 986a564,
pipeline3d/humans/human.py + checks.py), because this video keeps its kit pinned; drop this file once the pinned kit has human.tuck_layers."""
import bpy, human
from human import _kind, _base

# ---- clothes under clothes (23 Dec 2026). Each garment follows the bones on its own, so on a striding leg the shaft of a shoe
# comes through the trouser leg (pale ovals above the heel) and on a turning hip the waistband comes through the sweater
# (dark marks above the hem): Reel 22's bus stop shots on the PC. The library only hides what already shows in the rest pose.
def _layer_rank(o):
    n = _base(o.name).lower()
    return 0 if any(w in n for w in ('shoes', 'boots', 'flats')) else 1 if any(w in n for w in ('pants', 'jeans', 'skirt')) else 2
def tuck_layers(P, keep=0.03, pull=0.012, reach=0.06):
    """hide what a shoe or a pair of trousers has under the next garment out, except the last `keep` metres before that
    garment's edge, which are drawn in by `pull` instead (so no gap opens when a hem lifts). Opt-in, call it after build();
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
        deep = [i for i in cov if dist.get(i, 1e9) > keep]; near = [i for i in cov if 0.0 < dist.get(i, 1e9) <= keep]
        vm = g.vertex_groups.new(name='afk_tuck_hide'); vp = g.vertex_groups.new(name='afk_tuck_pull')
        if deep: vm.add(deep, 1.0, 'REPLACE')
        for i in near: vp.add([i], min(1.0, dist[i] / 0.012), 'REPLACE')
        if deep: vp.add(deep, 1.0, 'REPLACE')
        k = next((i for i, m in enumerate(g.modifiers) if m.type == 'ARMATURE'), -1)
        if deep:
            md = g.modifiers.new('afk_tuck_hide', 'MASK'); md.vertex_group = vm.name; md.invert_vertex_group = True; g.modifiers.move(g.modifiers.find(md.name), k + 1)
        md = g.modifiers.new('afk_tuck_pull', 'DISPLACE'); md.direction = 'NORMAL'; md.mid_level = 0.0; md.strength = -pull; md.vertex_group = vp.name
        g.modifiers.move(g.modifiers.find(md.name), k + 1); out[_base(g.name)] = len(deep)
    P['tuck'] = out; return out
def tuck_show(P, on):
    """switch tuck_layers on or off for a shot (off = the figure exactly as before)"""
    for g in P['own']:
        for m in g.modifiers:
            if m.name.startswith('afk_tuck') and m.show_render != on: m.show_render = on; m.show_viewport = on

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
        vg = g.vertex_groups.get('afk_tuck_pull'); over = [tree[h] for h in gs if human._layer_rank(h) > human._layer_rank(g)]
        if vg is None or not over: continue
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; n3 = mw.to_3x3(); n = 0
        for v in me.vertices:
            if not any(q.group == vg.index and q.weight > 0.99 for q in v.groups): continue
            p = mw @ v.co; nr = (n3 @ v.normal).normalized(); d = p - eye; L = d.length
            if nr.dot(d) >= 0.0 or not any(t.ray_cast(p + nr * 0.0003, -nr, depth)[0] is not None for t in over): continue
            hit = scene.ray_cast(dg, eye, d / L, distance=L + 0.01)
            if hit[0] and (hit[1] - p).length < 0.0015: n += 1
        e.to_mesh_clear()
        if n: out[human._base(g.name)] = n
    return out
