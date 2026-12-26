# pipeline3d/blender/busx.py: a better-looking exterior for the kit's GLB city bus (opt-in: busx=1 on the command line,
# or kit.K['busx'] = 1 before build_bus(); off by default, see BUSX.md).
#
# The shared bus model (assets/build/bus.py -> bus.glb, built by look.glb_bus) keeps its shell, its cabin and every
# position: length, floor height (0.40), door centres and clear openings, wheels, the cabin lights. upgrade() dresses
# it for a camera at a bus stop:
#   - doors: four new leaves with tall glass in rubber gaskets, a yellow hand rail inside, rubber edges; they open as
#     inward gliding doors (pose()), into the same place the old hinged slabs folded to; a tread plate with a yellow
#     step edge, a gasket round the opening, a header with a light strip inside
#   - glazing: flush dark panes bonded over the window band (the pillars show black behind the glass), a windscreen
#     that wraps the front corners with a dim amber dot display over it (no text), the same at the rear
#   - front and rear: lamp clusters with round lenses that glow, bumpers that wrap the corners, mirrors on arms,
#     wipers, an engine hatch with louvres, a high stop lamp
#   - sides: panel seams, a rub rail, wheel arch lips, mud flaps, marker lamps, a charging flap, road grime in the paint
#   - wheels: a tyre with grooves and a shoulder, a dished rim with nuts and hand holes, a hub cap (they roll as before)
#   - roof: an air-conditioning pod with fan grilles, a battery pod, a hatch
# Generic on purpose: the kit's own body colour (style key 'body'), no logo, no line number, no operator name, no
# readable text anywhere. Code-built only: plain bpy + bmesh, procedural shaders, no texture files, no bpy.ops.
# Every material is tagged afk_pro (look.py leaves it alone); new objects are named busx_*. Only the sill plates and
# step edges are walked on: they are in the object busx_step (lkit's clip check skips names with 'step').
#
#   kit.K['busx'] = 1; B = kit.build_bus('Bus')      # look=1 glbbus=1 as today; B['busx'] holds what was added
#   kit.pose_bus(B, x, wheel_dist, pitch, dz, door, door2)      # unchanged; it calls busx.pose() for the new leaves
#   busx.kneel(B, 0.07)                               # optional: the door side kneels by 7 cm from the next pose on
# Coordinates below are those of assets/build/bus.py (front = +x, doors on -y, z = 0 the road): the GLB's 'chassis'.
import bpy, bmesh, math
from mathutils import Vector, Matrix

L, W = 10.4, 2.55
Z0, Z1 = 0.30, 3.02
XF, XR = L / 2, -L / 2
HW = W / 2
YD = -HW                               # the door side
FLOOR = 0.40
AX_F, AX_R = 2.72, -3.15
WR = 0.48
DOORS = ((4.15, 1.20), (0.10, 1.36))   # centre x, opening width: front, middle
DZ0, DZ1 = 0.33, 2.48                  # the opening cut in the shell
BAND0, BAND1 = 1.16, 2.50              # the dark window band
RC = 0.30                              # plan-view corner radius of the shell
LEAF_Y = YD + 0.028                    # leaf centre plane (the old slabs: YD + 0.03)
LEAF_T = 0.036
LEAF_Z0, LEAF_Z1 = 0.409, 2.44
PHI = math.radians(90.0)               # leaf angle when fully open: flat against the jamb
KNEEL_MAX = 0.09

STYLE = dict(
    body=None,                         # None = the kit bus's own paint colour (yellow #f4bf12); or '#rrggbb'
    zones=None,                        # None = one body colour; or [(axis, lo, hi, '#rrggbb'), ...]: areas in another paint, in
                                       # the bus's own metres ('x' forward, 'z' up), later ones on top (livery.py)
    skirt='#22272b',                   # low skirt, bumpers
    frame='#0d0f11',                   # door leaf frames
    pod='#d8d9d4',                     # roof pods (the kit's cooling unit colour)
    glass=(0.17, 0.21, 0.22),          # side panes: what one pane lets through (0.29 read as unglazed by day)
    glass_door=(0.52, 0.58, 0.58),     # door panes (lighter: the entrance reads lit)
    glass_front=(0.54, 0.60, 0.60),    # windscreen and rear window (a darker sun band along the top)
    grime=0.30,                        # road dirt low on the sides (0 = factory clean)
    head=30.0, tail=9.0,               # lamp glow (the kit's two spot lamps still do the lighting)
    display=1.6,                       # destination dots (0 = dark)
    entry=6.0,                         # light strip in the door header
)


def srgb(h):
    if not isinstance(h, str): return tuple(h)[:3]
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def _ss(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- mesh builder
class MB:
    """collects faces (each with its own corners, a material and a smooth flag); make() welds them into one object"""
    def __init__(s): s.v = []; s.f = []; s.fm = []; s.fs = []; s.mats = []
    def slot(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def face(s, pts, m, smooth=False):
        n = len(s.v); s.v.extend(tuple(p) for p in pts); s.f.append(tuple(range(n, n + len(pts)))); s.fm.append(s.slot(m)); s.fs.append(smooth)
    def box(s, lo, hi, m, smooth=False):
        x0, y0, z0 = lo; x1, y1, z1 = hi
        p = ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        for a, b, c, d in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            s.face((p[a], p[b], p[c], p[d]), m, smooth)
    def rbox(s, size, c, m, r=0.03, seg=2, rot=None):
        """a box with rounded edges, centre c, optional rotation matrix"""
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        r = min(r, 0.49 * min(size))
        if r > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=0.5, affect='EDGES')
        c = Vector(c)
        for f in bm.faces: s.face([(rot @ v.co if rot else v.co) + c for v in f.verts], m, True)
        bm.free()
    def cyl(s, p0, p1, r, m, n=14, caps=True, r1=None, smooth=True):
        p0, p1 = Vector(p0), Vector(p1); ax = (p1 - p0).normalized(); r1 = r if r1 is None else r1
        a = ax.orthogonal().normalized(); b = ax.cross(a)
        ring = [(a * math.cos(2 * math.pi * i / n) + b * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            s.face((p0 + ring[i] * r, p0 + ring[j] * r, p1 + ring[j] * r1, p1 + ring[i] * r1), m, smooth)
        if caps:
            s.face([p0 + q * r for q in reversed(ring)], m); s.face([p1 + q * r1 for q in ring], m)
    def tube(s, pts, r, m, n=10):
        for a, b in zip(pts[:-1], pts[1:]): s.cyl(a, b, r, m, n)
        for p in pts[1:-1]: s.ball(p, r, m, n)
    def ball(s, c, r, m, n=10):
        c = Vector(c); k = max(4, n // 2)
        for i in range(k):
            t0, t1 = math.pi * i / k, math.pi * (i + 1) / k
            for j in range(n):
                p0, p1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
                def P(t, p): return c + Vector((r * math.sin(t) * math.cos(p), r * math.sin(t) * math.sin(p), r * math.cos(t)))
                q = [P(t0, p0), P(t1, p0), P(t1, p1), P(t0, p1)]
                s.face(q[1:] if i == 0 else (q[:3] if i == k - 1 else q), m, True)
    def lathe(s, prof, c, m, n=28):
        """prof: [(radius, y)] revolved around the y axis through c; m: one material or one per segment"""
        c = Vector(c)
        def P(r, a, i):
            t = 2 * math.pi * i / n; return c + Vector((r * math.cos(t), a, r * math.sin(t)))
        for k in range(len(prof) - 1):
            (r0, a0), (r1, a1) = prof[k], prof[k + 1]; mk = m[k] if isinstance(m, (list, tuple)) else m
            for i in range(n):
                if r0 < 1e-6: s.face((P(r0, a0, i), P(r1, a1, i + 1), P(r1, a1, i)), mk, True)
                elif r1 < 1e-6: s.face((P(r0, a0, i), P(r0, a0, i + 1), P(r1, a1, i)), mk, True)
                else: s.face((P(r0, a0, i), P(r0, a0, i + 1), P(r1, a1, i + 1), P(r1, a1, i)), mk, True)
    def wrap(s, pts, z0, z1, m, smooth=True):
        """a vertical sheet along a plan-view line [(x, y)]"""
        for a, b in zip(pts[:-1], pts[1:]):
            s.face(((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)), m, smooth)
    def wrapband(s, po, pi, z0, z1, m, cham=0.0):
        """a solid band proud of the skin: po outer and pi inner plan-view lines (same length); cham bevels the top"""
        zt = z1 - cham
        s.wrap(po, z0, zt, m)
        for a, b, c, d in zip(po[:-1], po[1:], pi[:-1], pi[1:]):
            if cham > 0:
                am = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2); bm_ = ((b[0] + d[0]) / 2, (b[1] + d[1]) / 2)
                s.face(((a[0], a[1], zt), (b[0], b[1], zt), (bm_[0], bm_[1], z1), (am[0], am[1], z1)), m, True)
                s.face(((am[0], am[1], z1), (bm_[0], bm_[1], z1), (d[0], d[1], z1), (c[0], c[1], z1)), m)
            else: s.face(((a[0], a[1], z1), (b[0], b[1], z1), (d[0], d[1], z1), (c[0], c[1], z1)), m)
            s.face(((a[0], a[1], z0), (c[0], c[1], z0), (d[0], d[1], z0), (b[0], b[1], z0)), m)
        for k in (0, -1):
            a, c = po[k], pi[k]; s.face(((a[0], a[1], z0), (a[0], a[1], zt), (c[0], c[1], z1), (c[0], c[1], z0)), m)
    def make(s, name, parent=None, loc=(0, 0, 0), sharp=32.0):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.fm); me.polygons.foreach_set('use_smooth', s.fs)
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        try: me.set_sharp_from_angle(angle=math.radians(sharp))
        except Exception: pass
        me.update()
        return _obj(name, me, parent, loc)

def _obj(name, data, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    o.location = loc; return o
def _rrect(cx, cu, hw, hh, r, n=5):
    """rounded rectangle outline, counter-clockwise"""
    pts = []
    for sx, su, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, ou = cx + sx * (hw - r), cu + su * (hh - r)
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((ox + r * math.cos(a), ou + r * math.sin(a)))
    return pts
def _holed(x0, x1, u0, u1, loop):
    """faces (2D point lists) that fill the rectangle around a closed convex loop"""
    cx = sum(p[0] for p in loop) / len(loop); cu = sum(p[1] for p in loop) / len(loop)
    def out(p):
        dx, du = p[0] - cx, p[1] - cu; t = 1e9
        if dx > 1e-9: t = min(t, (x1 - cx) / dx)
        elif dx < -1e-9: t = min(t, (x0 - cx) / dx)
        if du > 1e-9: t = min(t, (u1 - cu) / du)
        elif du < -1e-9: t = min(t, (u0 - cu) / du)
        return (cx + dx * t, cu + du * t)
    def ang(p): return math.atan2(p[1] - cu, p[0] - cx)
    corners = ((x1, u1), (x0, u1), (x0, u0), (x1, u0)); faces = []; n = len(loop)
    for i in range(n):
        j = (i + 1) % n; a0 = ang(loop[i]); span = (ang(loop[j]) - a0) % (2 * math.pi)
        poly = [loop[i], out(loop[i])]
        for c in sorted(corners, key=lambda c: (ang(c) - a0) % (2 * math.pi)):
            d = (ang(c) - a0) % (2 * math.pi)
            if 1e-9 < d < span - 1e-9: poly.append(c)
        poly += [out(loop[j]), loop[j]]; faces.append(poly)
    return faces
def _outline(off, xs, end=1, n=8):
    """plan-view line of the shell's skin pushed out by `off`: from the door side at x = end * xs, round the front
    (end = 1) or the rear (end = -1), to the far side at the same x"""
    cx, cy = XF - RC, HW - RC; r = RC + off; pts = [(xs, -(HW + off))]
    for i in range(n + 1):
        a = -math.pi / 2 + (math.pi / 2) * i / n; pts.append((cx + r * math.cos(a), -cy + r * math.sin(a)))
    for i in range(n + 1):
        a = (math.pi / 2) * i / n; pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append((xs, HW + off))
    return [(end * x, y) for x, y in pts]


# ---------------------------------------------------------------- materials (procedural, all tagged afk_pro)
def _new(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    m['afk_pro'] = 1
    return m, m.node_tree, m.node_tree.nodes.get('Principled BSDF')
def _pbr(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0):
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (*col[:3], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k, v in (('Coat Weight', coat), ('Coat Roughness', 0.06)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit[:3], 1); b.inputs['Emission Strength'].default_value = es
        try: m.cycles.emission_sampling = 'NONE'      # seen, not a light source: the kit's lamps do the lighting
        except Exception: pass
    return m
def _paint(name, col, root, rough=0.3, coat=0.5, grime=0.3, z0=0.3, z1=1.25, dirt=(0.10, 0.088, 0.07), ao=None, zones=None):
    """coated paint with a slow roughness variation and streaky road dirt that gathers towards z0, in the bus's own
    space (the pattern rides with the bus). ao: the kit's baked occlusion image, kept as a multiplier on the shell."""
    m, nt, b = _new(name); Ln = nt.links.new; N = nt.nodes.new
    try: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.07
    except Exception: pass
    tc = N('ShaderNodeTexCoord'); tc.object = root; co = tc.outputs['Object']
    n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.8; n1.inputs['Detail'].default_value = 3.0; Ln(co, n1.inputs['Vector'])
    rv = N('ShaderNodeMapRange'); rv.inputs['From Min'].default_value = 0.3; rv.inputs['From Max'].default_value = 0.7
    rv.inputs['To Min'].default_value = max(0.02, rough - 0.05); rv.inputs['To Max'].default_value = rough + 0.08; Ln(n1.outputs[0], rv.inputs['Value'])
    sx = N('ShaderNodeSeparateXYZ'); Ln(co, sx.inputs[0])
    hm = N('ShaderNodeMapRange'); hm.inputs['From Min'].default_value = z1; hm.inputs['From Max'].default_value = z0; Ln(sx.outputs['Z'], hm.inputs['Value'])
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.3, 1.3, 0.16); Ln(co, mp.inputs['Vector'])
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 5.0; n2.inputs['Detail'].default_value = 6.0; n2.inputs['Roughness'].default_value = 0.65; Ln(mp.outputs[0], n2.inputs['Vector'])
    n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 60.0; n3.inputs['Detail'].default_value = 2.0; Ln(co, n3.inputs['Vector'])
    st = N('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.32; st.inputs['From Max'].default_value = 0.68; Ln(n2.outputs[0], st.inputs['Value'])
    sq = N('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 1.6; Ln(hm.outputs[0], sq.inputs[0])
    g1 = N('ShaderNodeMath'); g1.operation = 'MULTIPLY'; Ln(sq.outputs[0], g1.inputs[0]); Ln(st.outputs[0], g1.inputs[1])
    g2 = N('ShaderNodeMath'); g2.operation = 'MULTIPLY'; g2.inputs[1].default_value = 0.5; Ln(sq.outputs[0], g2.inputs[0])
    g3 = N('ShaderNodeMath'); g3.operation = 'ADD'; Ln(g1.outputs[0], g3.inputs[0]); Ln(g2.outputs[0], g3.inputs[1])
    g4 = N('ShaderNodeMath'); g4.operation = 'MULTIPLY'; g4.inputs[1].default_value = grime * 1.6; g4.use_clamp = True; Ln(g3.outputs[0], g4.inputs[0])
    sp_ = N('ShaderNodeMapRange'); sp_.inputs['To Min'].default_value = 0.965; sp_.inputs['To Max'].default_value = 1.035; Ln(n3.outputs[0], sp_.inputs['Value'])
    c0 = N('ShaderNodeMix'); c0.data_type = 'RGBA'; c0.blend_type = 'MULTIPLY'; c0.inputs['Factor'].default_value = 1.0
    c0.inputs['A'].default_value = (*col[:3], 1); Ln(sp_.outputs[0], c0.inputs['B']); src = c0.outputs['Result']
    if zones:        # a roof, front or stripe in another paint: hard edges by place, so no texture and no UVs
        u = N('ShaderNodeSeparateXYZ'); Ln(co, u.inputs[0]); prev = None
        for ax, lo, hi, zc in zones:
            a = N('ShaderNodeMath'); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = lo; Ln(u.outputs[ax.upper()], a.inputs[0])
            b_ = N('ShaderNodeMath'); b_.operation = 'LESS_THAN'; b_.inputs[1].default_value = hi; Ln(u.outputs[ax.upper()], b_.inputs[0])
            f = N('ShaderNodeMath'); f.operation = 'MULTIPLY'; Ln(a.outputs[0], f.inputs[0]); Ln(b_.outputs[0], f.inputs[1])
            zm = N('ShaderNodeMix'); zm.data_type = 'RGBA'; Ln(f.outputs[0], zm.inputs['Factor'])
            zm.inputs['A'].default_value = (*col[:3], 1); zm.inputs['B'].default_value = (*srgb(zc), 1)
            if prev is not None: Ln(prev, zm.inputs['A'])
            prev = zm.outputs['Result']
        Ln(prev, c0.inputs['A'])
    if ao is not None:
        t = N('ShaderNodeTexImage'); t.image = ao
        am = N('ShaderNodeMix'); am.data_type = 'RGBA'; am.blend_type = 'MULTIPLY'; am.inputs['Factor'].default_value = 0.85
        Ln(src, am.inputs['A']); Ln(t.outputs[0], am.inputs['B']); src = am.outputs['Result']
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; Ln(g4.outputs[0], mx.inputs['Factor']); Ln(src, mx.inputs['A']); mx.inputs['B'].default_value = (*dirt, 1)
    Ln(mx.outputs['Result'], b.inputs['Base Color'])
    rr = N('ShaderNodeMix'); rr.data_type = 'FLOAT'; Ln(g4.outputs[0], rr.inputs['Factor']); Ln(rv.outputs[0], rr.inputs['A']); rr.inputs['B'].default_value = 0.78
    Ln(rr.outputs['Result'], b.inputs['Roughness'])
    try:
        cw = N('ShaderNodeMath'); cw.operation = 'SUBTRACT'; cw.inputs[0].default_value = 1.0; Ln(g4.outputs[0], cw.inputs[1])
        cm = N('ShaderNodeMath'); cm.operation = 'MULTIPLY'; cm.inputs[1].default_value = coat; Ln(cw.outputs[0], cm.inputs[0]); Ln(cm.outputs[0], b.inputs['Coat Weight'])
    except Exception: pass
    return m
def _glass(name, tint, rough=0.012, r0=0.075, top=None):
    """a pane as one thin sheet: it lets tinted light and shadow rays through and mirrors by angle (no refraction),
    so the cabin light spills out through it and daylight gets in. top = (z0, z1, k): a sun band, the tint falls to
    k times itself between the heights z0 and z1 (object space)."""
    m, nt, b = _new(name); nt.nodes.clear(); Ln = nt.links.new; N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); tr = N('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint[:3], 1)
    if top:
        tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); Ln(tc.outputs['Object'], sx.inputs[0])
        mr = N('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = top[0]; mr.inputs['From Max'].default_value = top[1]
        mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = top[2]; Ln(sx.outputs['Z'], mr.inputs['Value'])
        mc = N('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.blend_type = 'MULTIPLY'; mc.inputs['Factor'].default_value = 1.0
        mc.inputs['A'].default_value = (*tint[:3], 1); Ln(mr.outputs[0], mc.inputs['B']); Ln(mc.outputs['Result'], tr.inputs['Color'])
    gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Color'].default_value = (1, 1, 1, 1); gl.inputs['Roughness'].default_value = rough
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; Ln(lw.outputs['Facing'], pw.inputs[0])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 1.0 - r0; Ln(pw.outputs[0], mu.inputs[0])
    ad = N('ShaderNodeMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = r0; ad.use_clamp = True; Ln(mu.outputs[0], ad.inputs[0])
    mx = N('ShaderNodeMixShader'); Ln(ad.outputs[0], mx.inputs[0]); Ln(tr.outputs[0], mx.inputs[1]); Ln(gl.outputs[0], mx.inputs[2])
    Ln(mx.outputs[0], out.inputs['Surface']); return m
def _speckle(name, c0, c1, scale=140.0, rough=0.55, metal=0.0, bump=0.0, stripes=None, axis='X'):
    """two tones mixed by fine noise (rubber, cast plastic, tread plate); stripes adds grooves along one axis"""
    m, nt, b = _new(name); Ln = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 2.0
    Ln(tc.outputs['Object'], nz.inputs['Vector'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; Ln(nz.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = (*c0[:3], 1); mx.inputs['B'].default_value = (*c1[:3], 1)
    Ln(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    h = nz.outputs[0]
    if stripes:
        wv = N('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = stripes; wv.bands_direction = axis; Ln(tc.outputs['Object'], wv.inputs['Vector']); h = wv.outputs[0]
    if bump:
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
        Ln(h, bp.inputs['Height']); Ln(bp.outputs[0], b.inputs['Normal'])
    return m
def _display(name, strength):
    """a dark destination display: an LED dot matrix with one row of scrambled blocks in dim amber, lit but unreadable
    on purpose (no text, no number). The pattern follows the object's x + y (one of them is constant on each panel)
    and z; the lit row sits at z = 2.675, the height of all three displays."""
    m, nt, b = _new(name); Ln = nt.links.new; N = nt.nodes.new
    b.inputs['Base Color'].default_value = (0.006, 0.006, 0.007, 1); b.inputs['Roughness'].default_value = 0.12
    try: b.inputs['Coat Weight'].default_value = 1.0
    except Exception: pass
    tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); Ln(tc.outputs['Object'], sx.inputs[0])
    u = N('ShaderNodeMath'); u.operation = 'ADD'; Ln(sx.outputs['X'], u.inputs[0]); Ln(sx.outputs['Y'], u.inputs[1])
    cb = N('ShaderNodeCombineXYZ'); Ln(u.outputs[0], cb.inputs['X']); Ln(sx.outputs['Z'], cb.inputs['Y'])
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (125.0, 125.0, 1.0); Ln(cb.outputs[0], mp.inputs['Vector'])
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.0; vo.inputs['Randomness'].default_value = 0.0; Ln(mp.outputs[0], vo.inputs['Vector'])
    dot = N('ShaderNodeMath'); dot.operation = 'LESS_THAN'; dot.inputs[1].default_value = 0.36; Ln(vo.outputs['Distance'], dot.inputs[0])
    def cells(size, thr):                       # random on/off per cell of `size` metres
        sn = N('ShaderNodeVectorMath'); sn.operation = 'SNAP'; sn.inputs[1].default_value = size; Ln(cb.outputs[0], sn.inputs[0])
        wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; Ln(sn.outputs[0], wn.inputs['Vector'])
        gt = N('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = thr; Ln(wn.outputs['Value'], gt.inputs[0]); return gt
    px = cells((0.016, 0.016, 1.0), 0.50)        # 2 x 2 dots: one block of a scrambled glyph
    wd = cells((0.112, 10.0, 1.0), 0.28)         # gaps between "characters"
    dz = N('ShaderNodeMath'); dz.operation = 'SUBTRACT'; dz.inputs[1].default_value = 2.675; Ln(sx.outputs['Z'], dz.inputs[0])
    az = N('ShaderNodeMath'); az.operation = 'ABSOLUTE'; Ln(dz.outputs[0], az.inputs[0])
    row = N('ShaderNodeMath'); row.operation = 'LESS_THAN'; row.inputs[1].default_value = 0.056; Ln(az.outputs[0], row.inputs[0])
    acc = dot.outputs[0]
    for n_ in (px, wd, row):
        mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; Ln(acc, mu.inputs[0]); Ln(n_.outputs[0], mu.inputs[1]); acc = mu.outputs[0]
    e = N('ShaderNodeMath'); e.operation = 'MULTIPLY'; e.inputs[1].default_value = strength; Ln(acc, e.inputs[0])
    b.inputs['Emission Color'].default_value = (1.0, 0.55, 0.12, 1); Ln(e.outputs[0], b.inputs['Emission Strength'])
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    return m

def _materials(root, st, body_col, ao):
    g = st['grime']; M = {}
    M['paint_ao'] = _paint('busx_paint', body_col, root, 0.30, 0.9, g, ao=ao, zones=st['zones'])                    # the shell (keeps the baked occlusion)
    M['paint'] = _paint('busx_paint_parts', body_col, root, 0.30, 0.9, g, zones=st['zones'])                        # new painted parts (no UVs)
    M['skirt_ao'] = _paint('busx_skirt', srgb(st['skirt']), root, 0.5, 0.2, g * 1.6, z0=0.25, z1=0.75, dirt=(0.12, 0.10, 0.08), ao=ao)
    M['skirt'] = _paint('busx_skirt_parts', srgb(st['skirt']), root, 0.5, 0.2, g * 1.6, z0=0.25, z1=0.75, dirt=(0.12, 0.10, 0.08))
    M['pod'] = _paint('busx_pod', srgb(st['pod']), root, 0.5, 0.25, g * 0.8, z0=3.4, z1=2.9, dirt=(0.07, 0.065, 0.06))
    M['gloss'] = _pbr('busx_gloss_black', (0.006, 0.007, 0.008), 0.12, 0.0, 1.0)
    M['frame'] = _pbr('busx_doorframe', srgb(st['frame']), 0.32, 0.6, 0.3)
    M['rubber'] = _speckle('busx_rubber', (0.010, 0.010, 0.011), (0.022, 0.022, 0.023), 90.0, 0.75)
    M['plastic'] = _speckle('busx_plastic', (0.016, 0.017, 0.019), (0.03, 0.031, 0.033), 260.0, 0.55, bump=0.15)
    M['seam'] = _pbr('busx_seam', (0.012, 0.012, 0.013), 0.7)
    M['steel'] = _pbr('busx_steel', (0.62, 0.63, 0.65), 0.26, 1.0)
    M['mirror'] = _pbr('busx_mirror', (0.9, 0.9, 0.9), 0.02, 1.0)
    M['alu'] = _speckle('busx_tread', (0.50, 0.51, 0.53), (0.36, 0.37, 0.39), 90.0, 0.38, 1.0, bump=0.6, stripes=110.0, axis='Y')
    M['yellow'] = _speckle('busx_yellow', srgb('#e2b012'), srgb('#c79a0e'), 60.0, 0.5)
    M['rail'] = _pbr('busx_handrail', srgb('#e9b21c'), 0.3, 0.0, 0.8)
    M['liner'] = _pbr('busx_liner', srgb('#b9b6ad'), 0.6)
    M['glass'] = _glass('busx_glass', st['glass'], r0=0.09)
    M['glassd'] = _glass('busx_glass_door', st['glass_door'])
    M['glassf'] = _glass('busx_glass_front', st['glass_front'], r0=0.08, top=(2.12, 2.42, 0.45))
    M['tyre'] = _speckle('busx_tyre', (0.014, 0.014, 0.015), (0.028, 0.027, 0.026), 55.0, 0.82, bump=0.2)
    M['rim'] = _speckle('busx_rim', (0.56, 0.57, 0.58), (0.40, 0.40, 0.40), 35.0, 0.38, 0.85)
    M['hub'] = _pbr('busx_hub', (0.06, 0.062, 0.066), 0.45, 0.6)
    M['led'] = _pbr('busx_entry_light', (1, 1, 1), 0.4, emit=(1.0, 0.92, 0.80), es=st['entry'])
    M['head'] = _pbr('busx_headlamp', (1, 1, 1), 0.15, emit=(1.0, 0.94, 0.82), es=st['head'])
    M['drl'] = _pbr('busx_daylamp', (1, 1, 1), 0.2, emit=(0.92, 0.95, 1.0), es=st['head'] * 0.35)
    M['amber'] = _pbr('busx_amber', (0.55, 0.20, 0.01), 0.18, 0.0, 1.0, emit=(1.0, 0.45, 0.05), es=0.5)
    M['tail'] = _pbr('busx_taillamp', (0.5, 0.02, 0.02), 0.2, 0.0, 1.0, emit=(1.0, 0.05, 0.03), es=st['tail'])
    M['taild'] = _pbr('busx_taillamp_dim', (0.30, 0.012, 0.012), 0.12, 0.0, 1.0, emit=(1.0, 0.05, 0.03), es=st['tail'] * 0.12)
    M['white'] = _pbr('busx_lamp_clear', (0.75, 0.76, 0.78), 0.08, 0.3, 1.0)
    M['plate'] = _pbr('busx_plate', srgb('#e9e6dc'), 0.45)
    M['display'] = _display('busx_display', st['display'])
    M['ring'] = _pbr('busx_button', (0.3, 0.2, 0.05), 0.3, emit=(1.0, 0.62, 0.18), es=1.4)
    return M


# ---------------------------------------------------------------- the shell: old details off, new paint
def _strip_details(body):
    """the GLB's body is one joined mesh: the hollow shell plus ~40 small boxes (lamps, mirrors, bumpers, sign boxes,
    the roof unit). Delete every loose part shorter than 4 m; the shell (floor, walls, wheel housings) stays as it is."""
    me = body.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    par = list(range(len(bm.verts)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in bm.edges:
        a, b = find(e.verts[0].index), find(e.verts[1].index)
        if a != b: par[a] = b
    tm = bmesh.ops.find_doubles(bm, verts=bm.verts, dist=1e-4)['targetmap']        # glTF splits vertices at seams
    for a, b in tm.items():
        ra, rb = find(a.index), find(b.index)
        if ra != rb: par[ra] = rb
    isl = {}
    for v in bm.verts: isl.setdefault(find(v.index), []).append(v)
    kill = []; n = 0
    for vs in isl.values():
        xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
        if max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) < 4.0: kill += vs; n += 1
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free(); me.update()
    return n, len(isl)

def _body_colour(body):
    """the colour look.glb_bus gave the paint (read from the material, so a Reel that recoloured the kit bus keeps it)"""
    for s in body.material_slots:
        m = s.material
        if m and m.name.split('.')[0] == 'bus_paint' and m.node_tree:
            ao = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None)
            for n in m.node_tree.nodes:
                if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and not n.inputs['A'].is_linked and n.inputs['B'].is_linked:
                    return tuple(n.inputs['A'].default_value)[:3], ao
            b = m.node_tree.nodes.get('Principled BSDF')
            if b and not b.inputs['Base Color'].is_linked: return tuple(b.inputs['Base Color'].default_value)[:3], ao
    return srgb('#f4bf12'), None


# ---------------------------------------------------------------- parts (bus.py coordinates)
def _side_panes(M):
    """flush panes bonded over the window band: the band and the pillars show black behind them"""
    mb = MB(); z0, z1 = BAND0 + 0.015, BAND1 - 0.015; g = 0.006
    far = (-4.86, -3.44, -2.04, -0.64, 0.76, 2.16, 3.56, 4.806)
    for a, b in zip(far[:-1], far[1:]):
        y = HW + 0.004; mb.face(((a + g, y, z0), (b - g, y, z0), (b - g, y, z1), (a + g, y, z1)), M['glass'])
    near = ((-4.86, -3.44), (-3.44, -2.04), (-2.04, -0.635), (0.835, 2.16), (2.16, 3.495))
    for a, b in near:
        y = -(HW + 0.004); mb.face(((a + g, y, z0), (b - g, y, z0), (b - g, y, z1), (a + g, y, z1)), M['glass'])
    # the driver's window reaches lower than the band: a small pane in a gasket
    y = HW + 0.004; a, b = 3.62, 4.72
    mb.face(((a, y, 1.03), (b, y, 1.03), (b, y, BAND0 + 0.009), (a, y, BAND0 + 0.009)), M['glass'])
    for lo, hi in (((a - 0.02, HW, 1.0), (b + 0.02, y + 0.004, 1.03)), ((a - 0.02, HW, 1.03), (a, y + 0.004, BAND0)), ((b, HW, 1.03), (b + 0.02, y + 0.004, BAND0))):
        mb.box(lo, hi, M['rubber'])
    # a slim sliding vent line in three far-side panes and two near-side ones (a dark hairline, reads as a top light)
    for sy, bays in ((1, far[1:5]), (-1, (-3.44, 2.16))):
        for a in bays:
            y = sy * (HW + 0.0045); ya, yb = sorted((y, y + sy * 0.002))
            mb.box((a + 0.05, ya, 2.13), (a + 1.35, yb, 2.138), M['seam'])
    return mb

def _end_glass(M, end):
    """windscreen (end = 1) or rear window (end = -1): one sheet round the corners over the band, a black header
    with the dot display behind a second sheet above it"""
    mb = MB(); xs = 4.818 if end == 1 else 4.872
    mb.wrap(_outline(0.004, xs, end), BAND0 + 0.015, BAND1 - 0.015, M['glassf'])
    hd = _outline(0.0025, XF - RC, end); mb.wrap(hd, BAND1 - 0.002, 2.835, M['gloss'])
    mb.wrap(_outline(0.006, XF - RC, end), BAND1 + 0.004, 2.83, M['glassf'])
    x = end * (XF + 0.004)
    if end == 1:
        mb.face(((x, -0.80, 2.575), (x, 0.80, 2.575), (x, 0.80, 2.775), (x, -0.80, 2.775)), M['display'])
    else:
        mb.face(((x, -0.60, 2.60), (x, 0.60, 2.60), (x, 0.60, 2.75), (x, -0.60, 2.75)), M['display'])
        mb.box((x - 0.004, -0.34, 2.535), (x + 0.001, 0.34, 2.565), M['tail'])           # the high stop lamp
    return mb

def _wipers(M):
    mb = MB(); x = XF + 0.012
    for sy in (-1, 1):
        piv = Vector((x, sy * 0.93, BAND0 + 0.01)); mid = Vector((x + 0.006, sy * 0.47, BAND0 + 0.085))
        mb.cyl(piv - Vector((0.02, 0, 0)), piv + Vector((0.012, 0, 0)), 0.022, M['plastic'], 12)
        mb.tube([piv + Vector((0.008, 0, 0)), mid], 0.009, M['plastic'], 8)
        mb.rbox((0.014, 0.72, 0.024), mid + Vector((-0.002, 0, 0)), M['rubber'], 0.004, 1)
    return mb

def _front(M):
    """bumper round the corners, the lamp mask with two round lenses a side, day lamps, indicators, a blank plate"""
    mb = MB(); xs = 4.76
    mb.wrapband(_outline(0.045, xs, 1), _outline(-0.002, xs, 1), 0.31, 0.61, M['skirt'], cham=0.05)
    mb.wrapband(_outline(0.056, 4.95, 1), _outline(0.04, 4.95, 1), 0.325, 0.40, M['plastic'], cham=0.02)      # the lower lip
    mb.rbox((0.012, 0.52, 0.12), (XF + 0.05, 0, 0.485), M['plate'], 0.004, 1)
    mb.rbox((0.010, 0.55, 0.15), (XF + 0.046, 0, 0.485), M['plastic'], 0.004, 1)
    mb.rbox((0.03, 1.94, 0.30), (XF + 0.002, 0, 0.86), M['gloss'], 0.012, 2)                               # the dark panel the lamps sit in
    x = XF + 0.017
    for sy in (-1, 1):
        mb.rbox((0.022, 0.50, 0.19), (XF + 0.012, sy * 0.70, 0.865), M['plastic'], 0.01, 2)
        for yy, r in ((0.60, 0.058), (0.745, 0.058)):
            c = Vector((x, sy * yy, 0.85))
            mb.cyl(c, c + Vector((0.012, 0, 0)), r + 0.012, M['steel'], 24)
            mb.cyl(c + Vector((0.012, 0, 0)), c + Vector((0.016, 0, 0)), r, M['head'], 24)
        mb.rbox((0.012, 0.30, 0.016), (x + 0.008, sy * 0.672, 0.94), M['drl'], 0.004, 1)
        mb.rbox((0.014, 0.085, 0.14), (x + 0.006, sy * 0.885, 0.86), M['amber'], 0.01, 2)
    # a slim service flap line under the windscreen and two tow-eye caps in the bumper
    mb.box((XF + 0.0005, -0.85, 1.085), (XF + 0.003, 0.85, 1.09), M['seam'])
    for sy in (-1, 1): mb.cyl((XF + 0.044, sy * 0.62, 0.47), (XF + 0.049, sy * 0.62, 0.47), 0.03, M['plastic'], 14)
    return mb

def _rear(M):
    """bumper, tail lamp clusters, an engine hatch with louvres, a blank plate, reflectors"""
    mb = MB(); xs = 4.80
    mb.wrapband(_outline(0.045, xs, -1), _outline(-0.002, xs, -1), 0.31, 0.61, M['skirt'], cham=0.05)
    mb.rbox((0.012, 0.52, 0.12), (XR - 0.05, 0, 0.485), M['plate'], 0.004, 1)
    mb.rbox((0.010, 0.55, 0.15), (XR - 0.046, 0, 0.485), M['plastic'], 0.004, 1)
    x = XR - 0.004
    for sy in (-1, 1):
        mb.rbox((0.034, 0.15, 0.48), (x - 0.008, sy * 0.885, 0.895), M['plastic'], 0.02, 2)
        for z, m_ in ((1.045, M['tail']), (0.915, M['amber']), (0.785, M['taild'])):
            c = Vector((x - 0.025, sy * 0.885, z))
            mb.cyl(c, c + Vector((-0.004, 0, 0)), 0.058, M['steel'], 20); mb.cyl(c + Vector((-0.004, 0, 0)), c + Vector((-0.008, 0, 0)), 0.05, m_, 20)
        mb.rbox((0.008, 0.11, 0.035), (XR - 0.047, sy * 0.80, 0.47), M['taild'], 0.003, 1)               # reflector in the bumper
    # the hatch: a seam round it, a recessed dark panel with slats
    lp = _rrect(0.0, 0.89, 0.76, 0.24, 0.05, 4); n = len(lp)
    for i in range(n):
        a, b = lp[i], lp[(i + 1) % n]; d = Vector((b[0] - a[0], b[1] - a[1])); t = Vector((-d.y, d.x)).normalized() * 0.004
        mb.face(((x + 0.003, a[0] + t.x, a[1] + t.y), (x + 0.003, b[0] + t.x, b[1] + t.y), (x + 0.003, b[0] - t.x, b[1] - t.y), (x + 0.003, a[0] - t.x, a[1] - t.y)), M['seam'])
    mb.box((x - 0.002, -0.52, 0.765), (x + 0.004, 0.52, 1.015), M['seam'])
    rot = Matrix.Rotation(math.radians(-38), 3, 'Y')
    for i in range(8): mb.rbox((0.030, 1.02, 0.008), (x - 0.006, 0, 0.785 + i * 0.03), M['plastic'], 0.002, 1, rot=rot)
    mb.rbox((0.012, 0.10, 0.03), (x - 0.002, 0, 1.075), M['plastic'], 0.004, 1)                          # hatch handle
    return mb

def _sides(M):
    """panel seams, a rub rail, the gutter, wheel arch lips, mud flaps, marker lamps, a flap, the side display"""
    mb = MB()
    arch = lambda x: abs(x - AX_F) < 0.70 or abs(x - AX_R) < 0.70
    door = lambda x: any(abs(x - dx) < dw / 2 + 0.06 for dx, dw in DOORS)
    for sy in (-1, 1):
        y0, y1 = sorted((sy * HW, sy * (HW + 0.0018)))
        for x in (-4.86, -4.15, -2.04, -1.34, -0.64, 0.76, 1.46, 3.56, 4.80):          # vertical seams between skirt panels
            if arch(x) or (sy < 0 and door(x)): continue
            mb.box((x - 0.003, y0, 0.37), (x + 0.003, y1, BAND0 - 0.01), M['seam'])
        for x in (-4.86, -3.44, -2.04, -0.64, 0.76, 2.16, 3.56):                        # and over the band, up to the gutter
            if sy < 0 and door(x): continue
            mb.box((x - 0.003, y0, BAND1 + 0.01), (x + 0.003, y1, 2.835), M['seam'])
        # rub rail on the paint/skirt line, between arches and doors
        cuts = sorted([(AX_F - 0.66, AX_F + 0.66), (AX_R - 0.66, AX_R + 0.66)] + ([(dx - dw / 2 - 0.035, dx + dw / 2 + 0.035) for dx, dw in DOORS] if sy < 0 else []))
        xa = -4.88
        for c0, c1 in cuts + [(4.86, 9.9)]:
            if c0 - xa > 0.05:
                ya, yb = sorted((sy * HW, sy * (HW + 0.012))); mb.box((xa, ya, 0.605), (c0, yb, 0.635), M['rubber'])
            xa = max(xa, c1)
        ya, yb = sorted((sy * HW, sy * (HW + 0.010))); mb.box((-4.88, ya, 2.838), (4.88, yb, 2.85), M['seam'])       # gutter
        # wheel arch lips and mud flaps
        for xw in (AX_F, AX_R):
            ri, ro = 0.585, 0.635; zc = WR + 0.02; yo, yi, ys = sy * (HW + 0.018), sy * (HW - 0.05), sy * HW
            def path(r, k=28): return [(xw + r, Z0 + 0.01)] + [(xw + r * math.cos(math.pi * i / k), zc + r * math.sin(math.pi * i / k)) for i in range(k + 1)] + [(xw - r, Z0 + 0.01)]
            pi_, po_ = path(ri), path(ro)
            for i in range(len(pi_) - 1):
                a, b, c, d = pi_[i], pi_[i + 1], po_[i + 1], po_[i]
                mb.face(((a[0], yo, a[1]), (b[0], yo, b[1]), (c[0], yo, c[1]), (d[0], yo, d[1])), M['plastic'], True)
                mb.face(((d[0], yo, d[1]), (c[0], yo, c[1]), (c[0], ys, c[1]), (d[0], ys, d[1])), M['plastic'], True)
                mb.face(((a[0], yo, a[1]), (b[0], yo, b[1]), (b[0], yi, b[1]), (a[0], yi, a[1])), M['plastic'], True)
            ya, yb = sorted((sy * (HW - 0.40), sy * (HW - 0.03)))
            mb.box((xw - 0.60, ya, 0.11), (xw - 0.585, yb, 0.36), M['rubber'])
        # amber marker lamps low on the side, a repeater by the front corner
        for x in (-4.5, -1.3, 1.1):
            ya, yb = sorted((sy * HW, sy * (HW + 0.008))); mb.box((x - 0.05, ya, 0.675), (x + 0.05, yb, 0.705), M['amber'])
        ya, yb = sorted((sy * HW, sy * (HW + 0.01))); mb.box((4.80, ya, 0.98), (4.87, yb, 1.03), M['amber'])
    # the charging / filler flap, far side behind the rear axle; a smaller service flap on the door side
    for sy, cx, hw_, hh in ((1, -4.38, 0.19, 0.15), (-1, -4.42, 0.15, 0.12)):
        y = sy * (HW + 0.0012); lp = _rrect(cx, 0.90, hw_, hh, 0.03, 3); n = len(lp)
        for i in range(n):
            a, b = lp[i], lp[(i + 1) % n]; d = Vector((b[0] - a[0], b[1] - a[1])); t = Vector((-d.y, d.x)).normalized() * 0.003
            mb.face(((a[0] + t.x, y, a[1] + t.y), (b[0] + t.x, y, b[1] + t.y), (b[0] - t.x, y, b[1] - t.y), (a[0] - t.x, y, a[1] - t.y)), M['seam'])
        mb.cyl((cx + hw_ - 0.04, sy * HW, 0.90), (cx + hw_ - 0.04, sy * (HW + 0.004), 0.90), 0.012, M['plastic'], 12)
    # the side display over the windows by the front door: a dark box with the dot matrix
    y = YD - 0.012
    mb.box((1.42, y, 2.545), (3.14, YD + 0.002, 2.805), M['gloss'])
    mb.face(((1.45, y - 0.0006, 2.57), (3.11, y - 0.0006, 2.57), (3.11, y - 0.0006, 2.78), (1.45, y - 0.0006, 2.78)), M['display'])
    # door surrounds: a rubber gasket round each opening, a push button by the middle door
    for dx, dw in DOORS:
        x0, x1 = dx - dw / 2, dx + dw / 2; ya, yb = YD - 0.006, YD + 0.004
        mb.box((x0 - 0.028, ya, DZ0), (x0, yb, DZ1 + 0.028), M['rubber']); mb.box((x1, ya, DZ0), (x1 + 0.028, yb, DZ1 + 0.028), M['rubber'])
        mb.box((x0, ya, DZ1), (x1, yb, DZ1 + 0.028), M['rubber'])
        mb.box((x0 - 0.10, YD - 0.022, DZ1 + 0.05), (x1 + 0.10, YD, DZ1 + 0.066), M['seam'])                 # drip rail
    bx, bz = DOORS[1][0] + DOORS[1][1] / 2 + 0.085, 1.02
    mb.cyl((bx, YD, bz), (bx, YD - 0.008, bz), 0.045, M['plastic'], 20); mb.cyl((bx, YD - 0.008, bz), (bx, YD - 0.010, bz), 0.036, M['ring'], 20)
    mb.cyl((bx, YD - 0.010, bz), (bx, YD - 0.015, bz), 0.026, M['steel'], 20)
    return mb

def _mirrors(M):
    mb = MB()
    for sy in (-1, 1):
        pts = [Vector((5.0, sy * 1.16, 2.90)), Vector((5.25, sy * 1.28, 2.93)), Vector((5.43, sy * 1.36, 2.83)), Vector((5.435, sy * 1.365, 2.62))]
        mb.tube(pts, 0.019, M['plastic'], 10)
        mb.rbox((0.10, 0.10, 0.05), (4.99, sy * 1.14, 2.895), M['plastic'], 0.02, 2)
        mb.rbox((0.095, 0.21, 0.43), (5.435, sy * 1.365, 2.405), M['plastic'], 0.035, 3)
        mb.face(((5.3865, sy * 1.365 - 0.085, 2.225), (5.3865, sy * 1.365 + 0.085, 2.225), (5.3865, sy * 1.365 + 0.085, 2.585), (5.3865, sy * 1.365 - 0.085, 2.585)), M['mirror'])
    return mb

def _roof(M):
    """an air-conditioning pod with two fan grilles, a battery / cooling pod at the back, a hatch, an aerial"""
    mb = MB()
    mb.rbox((2.5, 1.62, 0.22), (-0.9, 0, Z1 + 0.075), M['pod'], 0.09, 3)
    for sy in (-1, 1): mb.box((-1.95, sy * 0.815 - 0.004, Z1 + 0.045), (0.15, sy * 0.815 + 0.004, Z1 + 0.125), M['seam'])
    for x in (-1.5, -0.3):
        mb.cyl((x, 0, Z1 + 0.18), (x, 0, Z1 + 0.189), 0.36, M['plastic'], 28); mb.cyl((x, 0, Z1 + 0.189), (x, 0, Z1 + 0.193), 0.31, M['seam'], 28)
        for a in range(4):
            r = Matrix.Rotation(a * math.pi / 4, 3, 'Z'); mb.rbox((0.64, 0.022, 0.012), (x, 0, Z1 + 0.197), M['plastic'], 0.004, 1, rot=r)
        mb.cyl((x, 0, Z1 + 0.193), (x, 0, Z1 + 0.207), 0.06, M['plastic'], 14)
    mb.rbox((1.7, 1.56, 0.20), (-3.95, 0, Z1 + 0.08), M['pod'], 0.08, 3)
    for i in range(7): mb.rbox((0.05, 1.30, 0.02), (-4.55 + i * 0.2, 0, Z1 + 0.185), M['plastic'], 0.006, 1)
    mb.rbox((0.82, 0.82, 0.06), (2.6, 0, Z1 + 0.02), M['plastic'], 0.025, 2)
    mb.rbox((0.66, 0.66, 0.03), (2.6, 0, Z1 + 0.05), M['seam'], 0.012, 1)
    mb.cyl((4.2, 0.45, Z1), (4.2, 0.45, Z1 + 0.02), 0.045, M['plastic'], 14); mb.cyl((4.2, 0.45, Z1 + 0.02), (4.14, 0.45, Z1 + 0.12), 0.012, M['plastic'], 8, r1=0.004)
    return mb

def _step(M):
    """the tread plate in each doorway with a yellow step edge, and the dark fascia under it (object name: busx_step)"""
    mb = MB()
    for dx, dw in DOORS:
        x0, x1 = dx - dw / 2 + 0.002, dx + dw / 2 - 0.002
        mb.box((x0, YD - 0.010, FLOOR - 0.012), (x1, YD + 0.055, FLOOR + 0.0035), M['yellow'])
        mb.box((x0, YD + 0.055, FLOOR - 0.004), (x1, YD + 0.12, FLOOR + 0.003), M['alu'])       # ends before cabin.py's yellow line
        mb.box((x0, YD - 0.006, Z0 + 0.005), (x1, YD + 0.004, FLOOR - 0.012), M['rubber'])
    return mb

def _entry(M):
    """inside, over each door: a header cover with a light strip under it (above the 2.48 m opening: nothing narrows)"""
    mb = MB(); yi = YD + 0.08
    for dx, dw in DOORS:
        x0, x1 = dx - dw / 2 - 0.04, dx + dw / 2 + 0.04
        mb.rbox((x1 - x0, 0.11, 0.13), ((x0 + x1) / 2, yi + 0.055, 2.575), M['liner'], 0.02, 2)
        mb.box((dx - dw / 2 + 0.12, yi + 0.03, 2.506), (dx + dw / 2 - 0.12, yi + 0.07, 2.511), M['led'])
    return mb

def _leaf(M, lw, sx):
    """one door leaf in its own frame: the post-side edge is the z axis, the leaf runs to x = -sx * lw, the outside
    face looks to -y. Frame with a tall round-cornered pane in a gasket, rubber edges, a yellow hand rail inside."""
    mb = MB(); t = LEAF_T / 2; z0, z1 = LEAF_Z0, LEAF_Z1
    def X(u): return -sx * u                     # u: distance from the post-side edge
    u0, u1 = 0.012, lw - 0.012
    lp = _rrect((u0 + u1) / 2 + 0.002, (z0 + 0.17 + z1 - 0.075) / 2, (u1 - u0) / 2 - 0.046, (z1 - 0.075 - z0 - 0.17) / 2, 0.05)
    def P(u, z, y): return (X(u), y, z)
    for f in _holed(u0, u1, z0, z1, lp):
        mb.face([P(u, z, -t) for u, z in f], M['frame']); mb.face([P(u, z, t) for u, z in f], M['frame'])
    n = len(lp)
    for i in range(n):
        a, b = lp[i], lp[(i + 1) % n]; mb.face((P(*a, -t), P(*b, -t), P(*b, t), P(*a, t)), M['rubber'], True)
    for a, b in (((u0, z0), (u1, z0)), ((u1, z0), (u1, z1)), ((u1, z1), (u0, z1)), ((u0, z1), (u0, z0))):
        mb.face((P(*a, -t), P(*b, -t), P(*b, t), P(*a, t)), M['frame'])
    cu, cz = (u0 + u1) / 2 + 0.002, (z0 + 0.17 + z1 - 0.075) / 2; hw_, hh = (u1 - u0) / 2 - 0.046, (z1 - 0.075 - z0 - 0.17) / 2
    lo = _rrect(cu, cz, hw_ + 0.012, hh + 0.012, 0.06); li = _rrect(cu, cz, hw_ - 0.010, hh - 0.010, 0.04)
    for yy, dy in ((-t, -0.005), (t, 0.004)):                                         # the gasket, both faces
        for i in range(n):
            j = (i + 1) % n
            mb.face((P(*lo[i], yy + dy), P(*lo[j], yy + dy), P(*li[j], yy + dy), P(*li[i], yy + dy)), M['rubber'])
            mb.face((P(*lo[i], yy), P(*lo[j], yy), P(*lo[j], yy + dy), P(*lo[i], yy + dy)), M['rubber'], True)
            mb.face((P(*li[i], yy + dy), P(*li[j], yy + dy), P(*li[j], 0.0), P(*li[i], 0.0)), M['rubber'], True)
    mb.face([P(u, z, 0.0) for u, z in lp], M['glassd'])
    def bx(ua, ub, za, zb, ya, yb, m):
        xa, xb = sorted((X(ua), X(ub))); mb.box((xa, ya, za), (xb, yb, zb), m)
    bx(lw - 0.012, lw + 0.004, z0, z1, -t - 0.004, t + 0.003, M['rubber'])            # finger guard at the meeting edge
    bx(-0.004, 0.012, z0, z1, -t - 0.002, t + 0.002, M['rubber'])                      # seal at the post
    bx(0.0, lw, z0 - 0.006, z0 + 0.012, -t - 0.003, t + 0.003, M['rubber'])            # bottom sweep
    bx(0.03, lw - 0.03, z0 + 0.03, z0 + 0.105, -t - 0.0025, -t, M['steel'])            # kick strip outside
    # the hand rail on the inside face (it faces the doorway when the leaf has glided open)
    ur = lw - 0.30; yr = t + 0.026
    mb.cyl(P(ur, 0.98, yr), P(ur, 1.74, yr), 0.013, M['rail'], 12)
    for z in (1.02, 1.70): mb.cyl(P(ur, z, t - 0.002), P(ur, z, yr), 0.009, M['rail'], 8)
    mb.ball(P(ur, 0.98, yr), 0.013, M['rail'], 12); mb.ball(P(ur, 1.74, yr), 0.013, M['rail'], 12)
    # the carrier at the top: a small block that runs in the header
    bx(lw - 0.10, lw - 0.02, z1, z1 + 0.03, -0.012, 0.012, M['plastic'])
    bx(0.02, 0.10, z1, z1 + 0.03, -0.012, 0.012, M['plastic'])
    return mb

def _wheel(M):
    """tyre with shoulders and three grooves, a dished steel rim with ten nuts and eight hand holes, a hub cap; the
    same on both faces (one mesh for the four wheels, axle along y)"""
    half = [(0.480, 0.0), (0.480, 0.020), (0.468, 0.024), (0.468, 0.033), (0.480, 0.037), (0.480, 0.072), (0.468, 0.076), (0.468, 0.085), (0.480, 0.089),
            (0.478, 0.116), (0.468, 0.136), (0.446, 0.149), (0.40, 0.153), (0.34, 0.147), (0.306, 0.138),
            (0.300, 0.146), (0.288, 0.146), (0.280, 0.126), (0.262, 0.106), (0.20, 0.086), (0.128, 0.076),
            (0.118, 0.096), (0.112, 0.150), (0.094, 0.168), (0.0, 0.172)]
    mats = [M['tyre']] * 14 + [M['rim']] * 6 + [M['hub']] * 4
    mb = MB()
    for s_ in (1, -1):
        mb.lathe([(r, s_ * y) for r, y in half], (0, 0, 0), mats, 40)
        for i in range(10):
            a = 2 * math.pi * i / 10; c = Vector((0.165 * math.cos(a), 0, 0.165 * math.sin(a)))
            mb.cyl(c + Vector((0, s_ * 0.076, 0)), c + Vector((0, s_ * 0.100, 0)), 0.013, M['steel'], 6)
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8; c = Vector((0.228 * math.cos(a), 0, 0.228 * math.sin(a)))
            mb.cyl(c + Vector((0, s_ * 0.080, 0)), c + Vector((0, s_ * 0.0965, 0)), 0.026, M['seam'], 10)
    return mb


# ---------------------------------------------------------------- the upgrade
def upgrade(B, **style):
    """B: the dict look.glb_bus() returns. Dresses the GLB bus in place and returns what pose() needs:
    {'leaves': [...], 'tris': triangles added, 'mats': materials, 'objects': the new objects, 'hidden': the old ones}."""
    st = dict(STYLE); st.update(style)
    parts = B['parts']; body = parts['body']; g = body.parent                       # the GLB's chassis: bus.py coordinates
    bpy.context.view_layer.update()
    kit_col, ao = _body_colour(body)
    col = kit_col if st['body'] is None else srgb(st['body'])
    M = _materials(g, st, col, ao)
    X = {'leaves': [], 'mats': M, 'style': st, 'objects': [], 'hidden': []}
    # 1. the shell: loose old details off, the paint and the skirt get the grime shader (the baked occlusion stays)
    X['stripped'] = _strip_details(body)
    for s in body.material_slots:
        n = s.material.name.split('.')[0] if s.material else ''
        if n == 'bus_paint': s.material = M['paint_ao']
        elif n == 'trim_dark': s.material = M['skirt_ao']
        elif n == 'bus_band': s.material = M['gloss']
    # 2. what the new parts replace: the inset panes, the sign planes, the slab leaves
    for nm in ('glass', 'sign_front', 'sign_side', 'sign_rear'):
        if nm in parts: parts[nm].hide_render = True; parts[nm].hide_viewport = True; X['hidden'].append(parts[nm])
    for (la, lb, dl, cx, w) in B['doors']:
        for lf in (la, lb):
            for o in [lf] + list(lf.children): o.hide_render = True; o.hide_viewport = True; X['hidden'].append(o)
    # 3. the new exterior, in a few joined objects under the chassis
    def add(name, mb):
        o = mb.make(name, g); X['objects'].append(o); return o
    tr = MB()
    for fn in (_front, _rear, _sides, _mirrors, _roof, _wipers, _entry):
        p = fn(M); base = len(tr.v); tr.v += p.v
        for f, fm, fs in zip(p.f, p.fm, p.fs): tr.f.append(tuple(i + base for i in f)); tr.fm.append(tr.slot(p.mats[fm])); tr.fs.append(fs)
    add('busx_trim', tr)
    gl = MB()
    for p in (_side_panes(M), _end_glass(M, 1), _end_glass(M, -1)):
        base = len(gl.v); gl.v += p.v
        for f, fm, fs in zip(p.f, p.fm, p.fs): gl.f.append(tuple(i + base for i in f)); gl.fm.append(gl.slot(p.mats[fm])); gl.fs.append(fs)
    add('busx_glazing', gl)
    add('busx_step', _step(M))
    # 4. the doors: two leaves each, posed by pose()
    for i, (dx, dw) in enumerate(DOORS):
        lw = dw / 2 - 0.012
        for sx in (1, -1):
            o = add('busx_leaf', _leaf(M, lw, sx)); hx = dx + sx * (dw / 2 - 0.006)
            X['leaves'].append((o, i, sx, hx, lw))
    # 5. the wheels: one new mesh in the four wheel objects (they keep their place and their roll)
    wm = _wheel(M).make('busx_wheel'); me = wm.data; bpy.data.objects.remove(wm)
    X['wheel_old'] = []; X['wheel_loc'] = [tuple(o.location) for o, e0 in B['wheels']]
    for o, e0 in B['wheels']: X['wheel_old'].append(o.data); o.data = me
    X['tris'] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in X['objects']) + sum(len(p.vertices) - 2 for p in me.polygons)
    B['busx'] = X
    pose(B, 0.0, None)
    return X

def kneel(B, amount):
    """lower the door side by `amount` metres (0..0.09; a city bus kneels about 0.07) from the next pose_bus() on.
    The body rolls about the far-side wheels; the wheels, the road and the far side stay where they are. Works on the
    GLB bus with busx=1 and, with busx=1 on the command line, on the kit box bus too (its step is 0.335 m: 0.09 brings
    it to about 0.25). People who stand in the bus are not moved: lower them by the same roll if they are in shot."""
    import kit
    if not B.get('busx') and not (float(kit.K.get('busx', 0)) >= 1 and not B.get('glb')): return
    B['kneel'] = max(0.0, min(KNEEL_MAX, float(amount)))

def pose(B, door=0.0, door2=None):
    """called by look.pose_glb_bus() (and by kit.pose_bus() for a kneeling box bus) after the body has been set: the
    new leaves and the kneel.
    Inward gliding doors: the post-side edge of each leaf runs into the bus along the jamb while the meeting edge
    runs along the door line towards the post, so the leaf turns its inside face (and the hand rail) to the doorway
    and ends flat against the jamb, where the old slab leaf stood. Smooth in `door`, nothing jumps at 0 or 1."""
    X = B.get('busx')
    for o, i, sx, hx, lw in (X['leaves'] if X else ()):
        d = door if (i == 0 or door2 is None) else door2
        phi = PHI * max(0.0, min(1.0, d))
        o.location = (hx, LEAF_Y + lw * math.sin(phi), 0.0); o.rotation_euler = (0.0, 0.0, sx * phi)
    k = B.get('kneel', 0.0)
    if X and 'wheel_loc' in X:                                       # the GLB's wheels hang under the body: back to their own place
        for (o, e0), l0 in zip(B['wheels'], X['wheel_loc']): o.location = l0
    if k > 0:
        wy, hw = (1.06, HW) if B.get('glb') else (1.02, 1.20)        # far-side wheel line and half width: GLB bus, kit box bus
        a = math.asin(k / (hw + wy)); body = B['body']; b0 = body.matrix_basis.copy()
        body.rotation_euler.x = a; body.location.z -= wy * math.sin(a)
        if X and 'wheel_loc' in X:                                   # the body rolls on its suspension, the wheels stay on the road
            fix = body.matrix_basis.inverted() @ b0
            for o, e0 in B['wheels']:
                up = [o.parent]
                while up[-1] is not None and up[-1] is not body: up.append(up[-1].parent)
                if up[-1] is None: continue
                G = Matrix.Identity(4)
                for q in reversed(up[:-1]): G = G @ q.matrix_parent_inverse @ q.matrix_basis
                o.matrix_basis = o.matrix_parent_inverse.inverted() @ G.inverted() @ fix @ G @ o.matrix_parent_inverse @ o.matrix_basis
