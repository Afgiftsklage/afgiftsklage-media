"""waist.py: closes the gap between a short tucked-in T-shirt and the trousers (24 Dec). The seated passenger pax_f2 in the
second bus showed a strip of skin with holes in it for as long as the inspector's check lasts. tuck_in() comes from the
English long video (hum_en.py, commit 41902ac on claude/project-thread-9hdckn); only the trousers test is this file's own."""
import bpy
from mathutils import Vector
SKEL = {'pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'thigh_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r'}

def _trousers(o): return any(w in o.name.lower() for w in ('pants', 'jeans', 'skirt'))

def tuck_in(P, rings=((0.004, 0.5), (0.05, 1.0)), inside=0.017):
    """a T-shirt made to be tucked in (the library's *_tucked_*) that ends above the trousers: a strip you could look
    through, right into them (pax_f2 in the first shot: 1 to 6 cm). Its hem goes on down along the inside of the trousers
    and moves with them there. rings: (metres below the waistband's lowest point, how much it follows the trousers);
    inside: metres off their inner face (the kit pushes a top 7 mm out). Call it after tuck_layers. Returns the gap in cm."""
    import bmesh, human
    from mathutils.bvhtree import BVHTree
    gs = [o for o in P['own'] if o.type == 'MESH']; top = next((o for o in gs if '_tucked_' in o.name), None)
    low = next((o for o in gs if o is not top and human._kind(o) == 'garment' and _trousers(o)), None)
    if top is None or low is None: return 0.0
    def rim(bm, zmid):              # the open edge that runs round the waist: the one nearest zmid
        es = {e for e in bm.edges if e.is_boundary}; out = []
        while es:
            st = [es.pop()]; part = list(st)
            while st:
                for v in st.pop().verts:
                    for f in [x for x in v.link_edges if x in es]: es.discard(f); st.append(f); part.append(f)
            vs = {v for e in part for v in e.verts}; out.append((abs(sum(v.co.z for v in vs) / len(vs) - zmid), part, vs))
        return min(out, key=lambda x: x[0])[1:]
    b2 = bmesh.new(); b2.from_mesh(low.data); b2.normal_update(); _, wb = rim(b2, max(v.co.z for v in b2.verts)); d2 = b2.verts.layers.deform.active; tree = BVHTree.FromBMesh(b2)
    names = {g.index: g.name for g in low.vertex_groups if not g.name.startswith('afk_')}
    band = [(v.co.copy(), {names[i]: w for i, w in v[d2].items() if i in names}) for v in wb]; zt = min(c.z for c, _ in band)
    if top.data.users > 1: top.data = top.data.copy()
    bm = bmesh.new(); bm.from_mesh(top.data); dl = bm.verts.layers.deform.verify(); edges, hem = rim(bm, zt); gap = max(v.co.z for v in hem) - zt
    mid = sum((v.co for v in hem), Vector()) / len(hem); gi = lambda n: (top.vertex_groups.get(n) or top.vertex_groups.new(name=n)).index
    col = {}                                                        # hem vertex -> itself and the new ones below it
    for v in hem:
        col[v] = [v]; out = Vector((v.co.x - mid.x, v.co.y - mid.y, 0.0)); far = out.length; out.normalize()
        near = min(band, key=lambda q: (q[0].xy - v.co.xy).length_squared)[1]; own = dict(v[dl].items())
        for dz, k in rings:
            hit = tree.ray_cast(Vector((mid.x, mid.y, zt - dz)), out)[0]; r = (hit.xy - mid.xy).length - inside if hit else far
            n = bm.verts.new((mid.x + out.x * r, mid.y + out.y * r, zt - dz)); mix = {i: x * (1 - k) for i, x in own.items()}
            for g, x in near.items(): mix[gi(g)] = mix.get(gi(g), 0.0) + x * k
            for i, x in mix.items():
                if x > 1e-4: n[dl][i] = x
            col[v].append(n)
    for e in edges:
        F = e.link_faces[0]; la = next(l for l in F.loops if l.edge is e); lb = la.link_loop_next; a, b = la.vert, lb.vert
        for j in range(len(rings)):
            q = bm.faces.new((col[b][j], col[a][j], col[a][j + 1], col[b][j + 1])); q.smooth = F.smooth; q.material_index = F.material_index
            for uv in bm.loops.layers.uv.values():                  # the cloth just above the hem: past the hem the picture has none
                ua, ub = la.link_loop_prev[uv].uv.copy(), lb.link_loop_next[uv].uv.copy()
                for l, (u, c) in zip(q.loops, ((ub, j), (ua, j), (ua, j + 1), (ub, j + 1))): l[uv].uv = u.lerp((la if u is ua else lb)[uv].uv, 0.5 * (c == 1))
    hz = max(v.co.z for v in hem); c0 = mid.xy.copy(); bm.to_mesh(top.data); top.data.update(); bm.free(); b2.free()
    skin = next((o for o in gs if human._kind(o) == 'skin'), None); mk = skin and next((m for m in skin.modifiers if m.type == 'MASK' and m.name == 'Delete.auto'), None)
    if mk:                          # the small of her back came through the cloth: no skin is needed under the shirt there
        vg = skin.vertex_groups[mk.vertex_group]; body = {g.index for g in skin.vertex_groups if g.name.startswith(('pelvis', 'spine', 'thigh'))}
        vg.add([v.index for v in skin.data.vertices if zt - 0.08 < v.co.z < hz + 0.05 and (v.co.xy - c0).length < 0.25 and v.groups and max(v.groups, key=lambda q: q.weight if skin.vertex_groups[q.group].name in SKEL else 0.0).group in body], 1.0, 'REPLACE')
    m = low.modifiers.get('afk_tuck_pull')
    if m: m.strength = 0.0              # that one draws trousers in under a loose top; here the top is the inner layer
    return round(gap * 100, 1)
