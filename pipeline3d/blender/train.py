# pipeline3d/blender/train.py: a modern regional train for Afgiftsklage Reels (first used by Reel 21, 22 Dec 2026).
# Generic on purpose: no operator livery, no logo, no fleet number, no readable text. A two-car diesel unit (no
# pantograph): a body with a slight tumblehome and a curved roof shoulder, a dark window band with real tinted glass
# and a lit saloon behind it (seats with headrests, luggage racks, ceiling light strips), recessed plug-sliding doors
# with tall round-cornered windows, walk-in vestibules behind every door, bogies, underfloor boxes, a corridor bellows
# between the cars and a shaped cab at both ends (white head lamps at the front, red tail lamps at the back).
#
# Self-contained: plain bpy + bmesh, no kit import, no texture files (procedural shaders only), no bpy.ops.
# Every material is tagged afk_pro, so look.py leaves it alone. Everything hangs under T['root'], object names
# start with trn_. Nothing runs per frame except pose_train().
#
#   import train
#   T = train.build_train('RTrain', origin, cars=2)        # style keys below can be passed as keyword arguments
#   train.pose_train(T, x, door)                            # x along the track; door 0 = shut .. 1 = open
#
# Frame of reference (relative to `origin`): the track runs along x, the train is centred on y = 0, the platform is on
# the -y side with its edge at y = PLAT_Y and its top at z = 0. The car floor is at z = FLOOR_Z. With pose x = 0 the
# first car's centre is at x = 0, its cab points to +x and the second car follows at -CAR_PITCH.
# The clip check of lkit (run_long 'clip') treats every visible mesh as solid except names with 'floor' or 'step'
# in them: only the car floor (trn_floor) and the door sills (trn_step) are named that way.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------- geometry the scene needs
CAR_L = 19.0                      # one car, end wall to cab bulkhead line (m)
CAR_PITCH = CAR_L + 0.6           # centre to centre (0.9 m of corridor bellows between the end walls)
CAR_W = 2.90                      # widest point, at floor height
CAR_H = 3.08                      # roof top above the platform top (3.85 m above the rail head)
FLOOR_Z = 0.05                    # car floor top
PLAT_Y = -1.55                    # platform edge the train is built for
DOORS_X = (-CAR_L / 4, CAR_L / 4)   # door centres along a car (both sides)
DOOR_W = 1.30                     # clear door opening
DOOR_H = 2.05
DOOR_OUT = 0.07                   # plug travel out of the body side
DOOR_SLIDE = 0.656                # each leaf along the side
NOSE_X = CAR_L / 2 + 0.9          # cab tip
LAMP = (NOSE_X - 0.11, -0.80, 0.68)   # the platform-side lower lamp cluster of car 1 at pose x = 0 (T['lamp'] is exact)

STYLE = dict(
    body='#dfe3e6',               # pale grey body
    door='#c9ced2',               # doors: a tone darker than the body
    stripe='#7e2e3a',             # the one accent: a slim muted wine stripe under the window band
    band='#15181b',               # dark window band
    nose=None,                    # None = the cab in the body and stripe colours; or '#rrggbb': the whole cab front in this paint (livery.py)
    skirt='#2c3034',              # charcoal skirt, underframe, roof gear
    roof='#62676b',
    liner='#e6e3dc',              # interior wall and ceiling panels
    liner2='#b9bcbd',             # lower wall panels, partitions
    seat='#34485d',
    headrest='#58303a',
    floor='#3d4248',
    pole='#e9b710',               # grab poles, sill edge
    glass=(0.34, 0.40, 0.40),     # side window tint (what one pane lets through)
    light=(1.0, 0.88, 0.72),      # interior light colour
    light_w=150.0,                # one ceiling area light per car (watt)
    strip=7.0,                    # ceiling strip glow
    grime=0.32,                   # road dirt low on the sides (0 = factory clean)
)

HW = CAR_W / 2
T_WALL = 0.07                     # side wall thickness
LEAN = math.atan2(0.075, 2.25)    # tumblehome: the side leans in 7.5 cm from the floor line to the cant rail
SA, CA = math.sin(LEAN), math.cos(LEAN)
# heights up the side plane (u, from the floor line)
U_S0, U_S1 = 0.70, 0.78           # stripe
U_B0, U_B1 = 0.86, 1.99           # window band
U_DOOR = DOOR_H / CA              # door head
U_TOP = 2.25 / CA                 # cant rail
U_CEIL = 2.143                    # where the inside wall turns into the ceiling cove
ROOF_N = 2.5                      # superellipse exponent of the roof
X_REAR = -(CAR_L / 2 - 0.15)      # corridor end wall
X_NOSE0 = CAR_L / 2 - 1.4         # where the cab starts to taper
X_CAB = X_NOSE0 - 0.8             # cab bulkhead inside
DBAY = 0.80                       # half a door bay
BAY = 2 * (DOORS_X[1] - DBAY) / 5   # one window bay (five between the doors)
WIN_HW, WIN_HH, WIN_R = BAY / 2 - 0.09, 0.475, 0.09
BOGIE_X = CAR_L / 2 - 2.6
RAIL_Z = -0.77                    # rail head (the kit halt's rails)
WHEEL_R = 0.38


def srgb(h):
    if not isinstance(h, str): return tuple(h)[:3]
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def _ss(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def sp(x, u, w=0.0, side=-1):
    """a point on the leaning side plane: x along the car, u up the plane from the floor line, w out of it"""
    return (x, side * (HW - u * SA + w * CA), FLOOR_Z + u * CA + w * SA)
def roof_z(y):
    y0, z0 = HW - U_TOP * SA, FLOOR_Z + U_TOP * CA
    return z0 + (CAR_H - z0) * max(0.0, 1 - (min(abs(y), y0) / y0) ** ROOF_N) ** (1 / ROOF_N)


# ---------------------------------------------------------------- mesh builder
class MB:
    """collects faces (each with its own corners, a material and a smooth flag); make() welds them into one object"""
    def __init__(s): s.v = []; s.f = []; s.fm = []; s.fs = []; s.mats = []
    def slot(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def face(s, pts, m, smooth=False):
        n = len(s.v); s.v.extend(tuple(p) for p in pts); s.f.append(tuple(range(n, n + len(pts)))); s.fm.append(s.slot(m)); s.fs.append(smooth)
    def hexa(s, p, m, smooth=False):
        """8 corners: the 4 of one face, then the 4 opposite ones in the same order"""
        for a, b, c, d in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            s.face((p[a], p[b], p[c], p[d]), m, smooth)
    def box(s, lo, hi, m, smooth=False):
        x0, y0, z0 = lo; x1, y1, z1 = hi
        s.hexa(((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), m, smooth)
    def sbox(s, x0, x1, u0, u1, w0, w1, m, side=-1):
        """a box lying on the side plane"""
        s.hexa((sp(x0, u0, w0, side), sp(x1, u0, w0, side), sp(x1, u1, w0, side), sp(x0, u1, w0, side),
                sp(x0, u0, w1, side), sp(x1, u0, w1, side), sp(x1, u1, w1, side), sp(x0, u1, w1, side)), m)
    def rbox(s, size, c, m, r=0.03, seg=2, rot=None):
        """a box with rounded edges (bmesh bevel), centre c, optional rotation matrix"""
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        r = min(r, 0.49 * min(size))
        if r > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=0.5, affect='EDGES')
        c = Vector(c)
        for f in bm.faces:
            s.face([(rot @ v.co if rot else v.co) + c for v in f.verts], m, True)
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
    def lathe(s, prof, c, m, n=28, axis='y'):
        """prof: [(radius, along)] revolved around the axis through c; m: one material or one per segment"""
        c = Vector(c)
        def P(r, a, i):
            t = 2 * math.pi * i / n
            return c + (Vector((r * math.cos(t), a, r * math.sin(t))) if axis == 'y' else Vector((a, r * math.cos(t), r * math.sin(t))))
        for k in range(len(prof) - 1):
            (r0, a0), (r1, a1) = prof[k], prof[k + 1]; mk = m[k] if isinstance(m, (list, tuple)) else m
            for i in range(n):
                s.face((P(r0, a0, i), P(r0, a0, i + 1), P(r1, a1, i + 1), P(r1, a1, i)), mk, True)
    def extrude(s, sec, x0, x1, m, smooth=False, closed=False, caps=False):
        """sec: [(y, z)] swept from x0 to x1"""
        k = len(sec)
        for i in range(k if closed else k - 1):
            a, b = sec[i], sec[(i + 1) % k]
            s.face(((x0, a[0], a[1]), (x1, a[0], a[1]), (x1, b[0], b[1]), (x0, b[0], b[1])), m, smooth)
        if caps:
            s.face([(x0, p[0], p[1]) for p in sec], m); s.face([(x1, p[0], p[1]) for p in reversed(sec)], m)
    def make(s, name, parent=None, loc=(0, 0, 0), rz=0.0, sharp=32.0, data=None):
        if data is None:
            me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
            for m in s.mats: me.materials.append(m)
            me.polygons.foreach_set('material_index', s.fm); me.polygons.foreach_set('use_smooth', s.fs)
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me); bm.free()
            try: me.set_sharp_from_angle(angle=math.radians(sharp))
            except Exception: pass
            me.update()
        else: me = data
        return _obj(name, me, parent, loc, rz)

def _obj(name, data, parent=None, loc=(0, 0, 0), rz=0.0):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    o.location = loc; o.rotation_euler = (0, 0, rz); return o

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
def _clip(poly, axis, val, keep_hi):
    """a convex polygon [(y, z)] cut by the line p[axis] = val"""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ia = (a[axis] >= val) == keep_hi; ib = (b[axis] >= val) == keep_hi
        if ia: out.append(a)
        if ia != ib:
            t = (val - a[axis]) / (b[axis] - a[axis]); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


# ---------------------------------------------------------------- materials (procedural, all tagged afk_pro)
def _new(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    m['afk_pro'] = 1
    return m, m.node_tree, m.node_tree.nodes.get('Principled BSDF')
def _pbr(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0, sheen=0.0):
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (*col[:3], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k, v in (('Coat Weight', coat), ('Coat Roughness', 0.06), ('Sheen Weight', sheen)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit[:3], 1); b.inputs['Emission Strength'].default_value = es
    return m
def _paint(name, col, root, rough=0.3, coat=0.5, grime=0.3, z0=-0.2, z1=0.9, dirt=(0.11, 0.095, 0.075), metal=0.0):
    """coated paint with a slow roughness variation and dirt that gathers towards z0 (in the train's own space,
    so the pattern rides with the train): streaky road grime low on the sides, soot high on the roof"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    b.inputs['Metallic'].default_value = metal
    try: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.07
    except Exception: pass
    tc = N('ShaderNodeTexCoord'); tc.object = root; co = tc.outputs['Object']
    n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.8; n1.inputs['Detail'].default_value = 3.0; L(co, n1.inputs['Vector'])
    rv = N('ShaderNodeMapRange'); rv.inputs['From Min'].default_value = 0.3; rv.inputs['From Max'].default_value = 0.7
    rv.inputs['To Min'].default_value = max(0.02, rough - 0.05); rv.inputs['To Max'].default_value = rough + 0.08; L(n1.outputs[0], rv.inputs['Value'])
    sx = N('ShaderNodeSeparateXYZ'); L(co, sx.inputs[0])
    hm = N('ShaderNodeMapRange'); hm.inputs['From Min'].default_value = z1; hm.inputs['From Max'].default_value = z0; L(sx.outputs['Z'], hm.inputs['Value'])
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.3, 1.3, 0.16); L(co, mp.inputs['Vector'])
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 5.0; n2.inputs['Detail'].default_value = 6.0; n2.inputs['Roughness'].default_value = 0.65; L(mp.outputs[0], n2.inputs['Vector'])
    n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 60.0; n3.inputs['Detail'].default_value = 2.0; L(co, n3.inputs['Vector'])
    st = N('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.32; st.inputs['From Max'].default_value = 0.68; L(n2.outputs[0], st.inputs['Value'])
    sq = N('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 1.6; L(hm.outputs[0], sq.inputs[0])
    g1 = N('ShaderNodeMath'); g1.operation = 'MULTIPLY'; L(sq.outputs[0], g1.inputs[0]); L(st.outputs[0], g1.inputs[1])
    g2 = N('ShaderNodeMath'); g2.operation = 'MULTIPLY'; g2.inputs[1].default_value = 0.5; L(sq.outputs[0], g2.inputs[0])
    g3 = N('ShaderNodeMath'); g3.operation = 'ADD'; L(g1.outputs[0], g3.inputs[0]); L(g2.outputs[0], g3.inputs[1])
    g4 = N('ShaderNodeMath'); g4.operation = 'MULTIPLY'; g4.inputs[1].default_value = grime * 1.6; g4.use_clamp = True; L(g3.outputs[0], g4.inputs[0])
    sp_ = N('ShaderNodeMapRange'); sp_.inputs['To Min'].default_value = 0.965; sp_.inputs['To Max'].default_value = 1.035; L(n3.outputs[0], sp_.inputs['Value'])   # a faint speckle
    c0 = N('ShaderNodeMix'); c0.data_type = 'RGBA'; c0.blend_type = 'MULTIPLY'; c0.inputs['Factor'].default_value = 1.0
    c0.inputs['A'].default_value = (*col[:3], 1); L(sp_.outputs[0], c0.inputs['B'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(g4.outputs[0], mx.inputs['Factor']); L(c0.outputs['Result'], mx.inputs['A']); mx.inputs['B'].default_value = (*dirt, 1)
    L(mx.outputs['Result'], b.inputs['Base Color'])
    rr = N('ShaderNodeMix'); rr.data_type = 'FLOAT'; L(g4.outputs[0], rr.inputs['Factor']); L(rv.outputs[0], rr.inputs['A']); rr.inputs['B'].default_value = 0.78
    L(rr.outputs['Result'], b.inputs['Roughness'])
    try:
        cw = N('ShaderNodeMath'); cw.operation = 'SUBTRACT'; cw.inputs[0].default_value = 1.0; L(g4.outputs[0], cw.inputs[1])
        cm = N('ShaderNodeMath'); cm.operation = 'MULTIPLY'; cm.inputs[1].default_value = coat; L(cw.outputs[0], cm.inputs[0]); L(cm.outputs[0], b.inputs['Coat Weight'])
    except Exception: pass
    return m
def _glass(name, tint, rough=0.012, r0=0.075):
    """a window pane as one thin sheet: it lets tinted light and shadow rays through and mirrors by angle (no refraction)"""
    m, nt, b = _new(name); nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); tr = N('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint[:3], 1)
    gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Color'].default_value = (1, 1, 1, 1); gl.inputs['Roughness'].default_value = rough
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; L(lw.outputs['Facing'], pw.inputs[0])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 1.0 - r0; L(pw.outputs[0], mu.inputs[0])
    ad = N('ShaderNodeMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = r0; ad.use_clamp = True; L(mu.outputs[0], ad.inputs[0])
    mx = N('ShaderNodeMixShader'); L(ad.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface']); return m
def _speckle(name, c0, c1, scale=140.0, rough=0.55, metal=0.0, bump=0.0, stripes=None):
    """two tones mixed by fine noise (floor vinyl, seat cloth, cast steel); stripes=(axis scale) adds tread grooves"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 2.0
    L(tc.outputs['Object'], nz.inputs['Vector'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(nz.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = (*c0[:3], 1); mx.inputs['B'].default_value = (*c1[:3], 1)
    L(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    h = nz.outputs[0]
    if stripes:
        wv = N('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = stripes; wv.bands_direction = 'X'; L(tc.outputs['Object'], wv.inputs['Vector']); h = wv.outputs['Factor']
    if bump:
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
        L(h, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def _display(name):
    """a dark destination display: a dot matrix with a row of small dim amber marks, lit but unreadable on purpose (no text)"""
    m, nt, b = _new(name); L = nt.links.new; N = nt.nodes.new
    b.inputs['Base Color'].default_value = (0.006, 0.006, 0.007, 1); b.inputs['Roughness'].default_value = 0.12
    try: b.inputs['Coat Weight'].default_value = 1.0
    except Exception: pass
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (330.0, 1.0, 330.0); L(tc.outputs['Object'], mp.inputs['Vector'])
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.0; vo.inputs['Randomness'].default_value = 0.0; L(mp.outputs[0], vo.inputs['Vector'])
    dot = N('ShaderNodeMath'); dot.operation = 'LESS_THAN'; dot.inputs[1].default_value = 0.34; L(vo.outputs['Distance'], dot.inputs[0])
    m2 = N('ShaderNodeMapping'); m2.inputs['Scale'].default_value = (55.0, 1.0, 70.0); L(tc.outputs['Object'], m2.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 0.0; L(m2.outputs[0], nz.inputs['Vector'])
    on = N('ShaderNodeMath'); on.operation = 'GREATER_THAN'; on.inputs[1].default_value = 0.54; L(nz.outputs[0], on.inputs[0])
    sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0])
    az = N('ShaderNodeMath'); az.operation = 'ABSOLUTE'; L(sx.outputs['Z'], az.inputs[0])
    row = N('ShaderNodeMath'); row.operation = 'LESS_THAN'; row.inputs[1].default_value = 0.026; L(az.outputs[0], row.inputs[0])
    ax = N('ShaderNodeMath'); ax.operation = 'ABSOLUTE'; L(sx.outputs['X'], ax.inputs[0])
    col = N('ShaderNodeMath'); col.operation = 'LESS_THAN'; col.inputs[1].default_value = 0.3; L(ax.outputs[0], col.inputs[0])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(dot.outputs[0], mu.inputs[0]); L(on.outputs[0], mu.inputs[1])
    m3 = N('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L(mu.outputs[0], m3.inputs[0]); L(row.outputs[0], m3.inputs[1])
    m4 = N('ShaderNodeMath'); m4.operation = 'MULTIPLY'; L(m3.outputs[0], m4.inputs[0]); L(col.outputs[0], m4.inputs[1])
    e = N('ShaderNodeMath'); e.operation = 'MULTIPLY'; e.inputs[1].default_value = 2.5; L(m4.outputs[0], e.inputs[0])
    b.inputs['Emission Color'].default_value = (1.0, 0.55, 0.12, 1); L(e.outputs[0], b.inputs['Emission Strength'])
    return m

def _materials(root, st):
    c = {k: srgb(v) for k, v in st.items() if isinstance(v, str)}
    g = st['grime']; M = {}
    M['paint'] = _paint('trn_paint', c['body'], root, 0.28, 0.6, g)
    M['doorp'] = _paint('trn_doorpaint', c['door'], root, 0.3, 0.6, g * 0.8)
    M['stripe'] = _paint('trn_stripe', c['stripe'], root, 0.34, 0.5, g)
    if st.get('nose'): M['nose'] = _paint('trn_nosepaint', c['nose'], root, 0.28, 0.6, g)
    M['band'] = _paint('trn_band', c['band'], root, 0.16, 0.8, g * 0.5, dirt=(0.09, 0.085, 0.075))
    M['skirt'] = _paint('trn_skirtpaint', c['skirt'], root, 0.5, 0.15, g * 1.5, z0=-0.75, z1=0.3, dirt=(0.13, 0.105, 0.08))
    M['under'] = _paint('trn_under', (0.035, 0.036, 0.038), root, 0.62, 0.0, g * 1.9, z0=-0.9, z1=0.1, dirt=(0.14, 0.11, 0.08))
    M['roof'] = _paint('trn_roof', c['roof'], root, 0.55, 0.1, g * 0.9, z0=3.5, z1=2.5, dirt=(0.06, 0.055, 0.05))
    M['gear'] = _paint('trn_roofgear', c['skirt'], root, 0.5, 0.1, g * 0.7, z0=3.7, z1=2.9, dirt=(0.07, 0.06, 0.055))
    M['rubber'] = _pbr('trn_rubber', (0.012, 0.012, 0.013), 0.72)
    M['bellows'] = _speckle('trn_bellows', (0.035, 0.035, 0.038), (0.06, 0.058, 0.056), 30.0, 0.7)
    M['seam'] = _pbr('trn_seam', (0.03, 0.032, 0.034), 0.6)
    M['trim'] = _pbr('trn_trim', (0.16, 0.17, 0.18), 0.32, 0.9)
    M['steel'] = _pbr('trn_steel', (0.62, 0.63, 0.65), 0.28, 1.0)
    M['glass'] = _glass('trn_glass', st['glass'])
    M['glassd'] = _glass('trn_glass_door', tuple(min(1.0, v * 1.25) for v in st['glass']))
    M['glassc'] = _glass('trn_glass_clear', (0.82, 0.88, 0.88), r0=0.05)
    M['cabglass'] = _pbr('trn_cabglass', (0.008, 0.01, 0.013), 0.03, 0.0, 1.0)
    M['liner'] = _pbr('trn_liner', c['liner'], 0.55)
    M['liner2'] = _pbr('trn_liner2', c['liner2'], 0.5, coat=0.15)
    M['floor'] = _speckle('trn_floorvinyl', c['floor'], tuple(v * 1.7 + 0.01 for v in c['floor']), 220.0, 0.5)
    M['seat'] = _speckle('trn_seat', c['seat'], tuple(v * 0.72 for v in c['seat']), 260.0, 0.9, bump=0.25)
    M['headrest'] = _speckle('trn_headrest', c['headrest'], tuple(v * 0.75 for v in c['headrest']), 260.0, 0.85, bump=0.2)
    M['shellb'] = _pbr('trn_seatshell', (0.07, 0.075, 0.085), 0.45)
    M['pole'] = _pbr('trn_pole', c['pole'], 0.3, 0.0, 0.7)
    M['yellow'] = _pbr('trn_yellow', c['pole'], 0.55)
    M['tread'] = _speckle('trn_tread', (0.42, 0.43, 0.45), (0.3, 0.31, 0.33), 90.0, 0.42, 1.0, bump=0.6, stripes=95.0)
    M['wheel'] = _speckle('trn_wheel', (0.07, 0.05, 0.04), (0.13, 0.09, 0.06), 45.0, 0.75, 0.6)
    M['wtread'] = _pbr('trn_wheeltread', (0.66, 0.66, 0.67), 0.22, 1.0)
    lc = st['light']
    M['strip'] = _pbr('trn_lightstrip', (1, 1, 1), 0.4, emit=lc, es=st['strip'])
    M['spot'] = _pbr('trn_downlight', (1, 1, 1), 0.4, emit=lc, es=st['strip'] * 1.6)
    M['ring'] = _pbr('trn_buttonring', (0.02, 0.2, 0.06), 0.3, emit=(0.15, 1.0, 0.4), es=5.0)
    M['status'] = _pbr('trn_doorlamp', (0.3, 0.2, 0.05), 0.3, emit=(1.0, 0.62, 0.18), es=1.6)
    M['head_on'] = _pbr('trn_headlamp', (1, 1, 1), 0.2, emit=(1.0, 0.95, 0.86), es=22.0)
    M['head_off'] = _pbr('trn_headlamp_off', (0.55, 0.56, 0.58), 0.08, 0.6, 1.0)
    M['tail_on'] = _pbr('trn_taillamp', (0.5, 0.02, 0.02), 0.25, emit=(1.0, 0.05, 0.03), es=9.0)
    M['tail_off'] = _pbr('trn_taillamp_off', (0.22, 0.012, 0.012), 0.12, 0.0, 1.0)
    M['display'] = _display('trn_display')
    # the glowing parts are seen, they are not light sources: the one area light per car lights the inside, so the
    # renderer never has to sample these small emitters (less noise, no extra cost per frame)
    for k in ('strip', 'spot', 'ring', 'status', 'head_on', 'tail_on', 'display'):
        try: M[k].cycles.emission_sampling = 'NONE'
        except Exception: pass
    return M


# ---------------------------------------------------------------- cross-sections
def _outer_half():
    """outer skin, +y half, from the lower body edge up to the roof centre: points [(y, z)] and the kind of each segment"""
    pts = [(1.36, -0.12), (1.425, -0.02)]; kinds = ['low', 'low']
    for u, k in ((0.0, 'side_lo'), (U_S0, 'stripe'), (U_S1, 'side_mid'), (U_B0, 'bandz'), (U_B1, 'fascia_lo'), (U_DOOR, 'fascia')):
        pts.append((HW - u * SA, FLOOR_Z + u * CA)); kinds.append(k)
    y0, z0 = HW - U_TOP * SA, FLOOR_Z + U_TOP * CA; n = 14
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        y = y0 * math.cos(a) ** (2 / ROOF_N); z = z0 + (CAR_H - z0) * math.sin(a) ** (2 / ROOF_N)
        pts.append((y if i < n else 0.0, z)); kinds.append('shoulder' if y > 1.02 else 'roof')
    return pts, kinds[:-1]
def _liner_half():
    """inside wall and ceiling, +y half, floor to the ceiling centre"""
    pts = []; kinds = []
    for u, k in ((0.0, 'l_lo'), (U_B0, 'l_band'), (U_B1, 'l_hi'), (U_DOOR, 'l_top')):
        pts.append((HW - u * SA - T_WALL * CA, FLOOR_Z + u * CA - T_WALL * SA)); kinds.append(k)
    y1, z1 = HW - U_CEIL * SA - T_WALL * CA, FLOOR_Z + U_CEIL * CA - T_WALL * SA; r = 0.10
    for i in range(5):
        a = math.pi / 2 * i / 4; pts.append((y1 - r + r * math.cos(a), z1 + r * math.sin(a))); kinds.append('cove')
    pts.append((0.0, z1 + r)); kinds[-1] = 'ceil'
    return pts, kinds[:-1]
CEIL_Z = FLOOR_Z + U_CEIL * CA - T_WALL * SA + 0.10
SKIP = {'solid': (), 'win': ('bandz', 'l_band'), 'door': ('low', 'side_lo', 'stripe', 'side_mid', 'bandz', 'fascia_lo', 'l_lo', 'l_band', 'l_hi')}

def _layout(kind):
    """x-intervals of one car: (x0, x1, type, dark band?)"""
    d0, d1 = DOORS_X; iv = [(X_REAR, d0 - DBAY - 2 * BAY, 'solid', False)]
    iv += [(d0 - DBAY - (2 - i) * BAY, d0 - DBAY - (1 - i) * BAY, 'win', True) for i in range(2)]
    iv += [(d0 - DBAY, d0 - DOOR_W / 2, 'solid', False), (d0 - DOOR_W / 2, d0 + DOOR_W / 2, 'door', False), (d0 + DOOR_W / 2, d0 + DBAY, 'solid', False)]
    iv += [(d0 + DBAY + i * BAY, d0 + DBAY + (i + 1) * BAY, 'win', True) for i in range(5)]
    iv += [(d1 - DBAY, d1 - DOOR_W / 2, 'solid', False), (d1 - DOOR_W / 2, d1 + DOOR_W / 2, 'door', False), (d1 + DOOR_W / 2, d1 + DBAY, 'solid', False)]
    if kind == 'cab':
        iv += [(d1 + DBAY, d1 + DBAY + BAY, 'win', True), (d1 + DBAY + BAY, X_NOSE0, 'solid', True)]
    else:
        iv += [(d1 + DBAY + i * BAY, d1 + DBAY + (i + 1) * BAY, 'win', True) for i in range(2)] + [(d1 + DBAY + 2 * BAY, -X_REAR, 'solid', False)]
    return iv


# ---------------------------------------------------------------- parts
def _shell(M, kind):
    """the car body: outer skin, inside lining, door reveals, end walls, cant rail, seams, vents"""
    mb = MB(); op, ok = _outer_half(); lp, lk = _liner_half()
    omat = dict(low=M['paint'], side_lo=M['paint'], stripe=M['stripe'], side_mid=M['paint'], fascia_lo=M['paint'], fascia=M['paint'], shoulder=M['paint'], roof=M['roof'])
    lmat = dict(l_lo=M['liner2'], l_band=M['liner'], l_hi=M['liner'], l_top=M['liner'], cove=M['liner'], ceil=M['liner'])
    xl1 = X_CAB if kind == 'cab' else -X_REAR
    for x0, x1, typ, band in _layout(kind):
        for sgn in (1, -1):
            for i, k in enumerate(ok):
                if k in SKIP[typ]: continue
                m = (M['band'] if band else M['paint']) if k == 'bandz' else omat[k]
                if k == 'stripe' and typ == 'solid' and not band and x1 - x0 < 0.2: m = M['paint']     # the door posts stay plain
                mb.extrude([(sgn * op[i][0], op[i][1]), (sgn * op[i + 1][0], op[i + 1][1])], x0, x1, m, True)
            a, b = x0, min(x1, xl1)
            if b > a:
                for i, k in enumerate(lk):
                    if k in SKIP[typ]: continue
                    mb.extrude([(sgn * lp[i][0], lp[i][1]), (sgn * lp[i + 1][0], lp[i + 1][1])], a, b, lmat[k], True)
            if typ == 'door':      # the reveal: both jambs and the head, through the wall
                for xx in (x0, x1): mb.face((sp(xx, 0, 0, sgn), sp(xx, U_DOOR, 0, sgn), sp(xx, U_DOOR, -T_WALL, sgn), sp(xx, 0, -T_WALL, sgn)), M['trim'])
                mb.face((sp(x0, U_DOOR, 0, sgn), sp(x1, U_DOOR, 0, sgn), sp(x1, U_DOOR, -T_WALL, sgn), sp(x0, U_DOOR, -T_WALL, sgn)), M['trim'])
    # end walls (outer: charcoal; inner: lining) with the corridor opening
    full = [(y, z) for y, z in op] + [(-y, z) for y, z in reversed(op[:-1])]
    lin = [(y, z) for y, z in lp] + [(-y, z) for y, z in reversed(lp[:-1])]
    def wall(x, sec, m, gw=0.56, gz=2.02):
        pcs = [_clip(sec, 0, gw, True), _clip(sec, 0, -gw, False), _clip(_clip(_clip(sec, 0, gw, False), 0, -gw, True), 1, gz, True),
               _clip(_clip(_clip(sec, 0, gw, False), 0, -gw, True), 1, FLOOR_Z, False)]
        for pc in pcs:
            if len(pc) >= 3: mb.face([(x, p[0], p[1]) for p in pc], m)
    ends = [X_REAR] + ([] if kind == 'cab' else [-X_REAR])
    for xe in ends:
        sg = -1 if xe < 0 else 1
        wall(xe, full, M['skirt']); wall(xe - sg * 0.06, lin, M['liner2'])
        for sy in (-1, 1):      # corridor frame through the end wall
            mb.box((min(xe, xe - sg * 0.06), sy * 0.56 - 0.012, FLOOR_Z), (max(xe, xe - sg * 0.06), sy * 0.56 + 0.012, 2.02), M['trim'])
        mb.box((min(xe, xe - sg * 0.06), -0.56, 2.02 - 0.012), (max(xe, xe - sg * 0.06), 0.56, 2.02 + 0.012), M['trim'])
    if kind == 'cab':      # the cab bulkhead with a plain door panel
        mb.face([(X_CAB, p[0], p[1]) for p in lin], M['liner2'])
        mb.box((X_CAB - 0.012, -0.36, FLOOR_Z), (X_CAB, 0.36, 1.98), M['liner'])
        mb.box((X_CAB - 0.03, 0.26, 1.0), (X_CAB - 0.012, 0.29, 1.12), M['steel'])
    xa, xb = X_REAR, (X_NOSE0 if kind == 'cab' else -X_REAR)
    for side in (-1, 1):
        mb.sbox(xa, xb, U_TOP - 0.012, U_TOP + 0.02, -0.002, 0.022, M['trim'], side)                 # cant rail / rain gutter
        seams = set()
        for x0, x1, typ, band in _layout(kind):
            if typ == 'win': seams.update((round(x0, 4), round(x1, 4)))
            if typ != 'door': mb.sbox(x0, x1, -0.006, 0.0, 0.0, 0.0012, M['seam'], side)             # the floor line seam (never across a doorway)
        for xs in sorted(seams):
            mb.sbox(xs - 0.0015, xs + 0.0015, 0.0, U_S0, 0.0, 0.001, M['seam'], side)
            mb.sbox(xs - 0.0015, xs + 0.0015, U_B1, U_TOP - 0.012, 0.0, 0.001, M['seam'], side)
        # a louvred vent low on the end panel (engine air), one per corridor end
        for xe in ends:
            sg = -1 if xe < 0 else 1; v0, v1 = sorted((xe - sg * 0.14, xe - sg * 0.52))
            mb.sbox(v0, v1, 0.14, 0.62, 0.0, 0.0015, M['seam'], side)
            for i in range(9): mb.sbox(v0 + 0.012, v1 - 0.012, 0.16 + i * 0.05, 0.16 + i * 0.05 + 0.032, 0.0015, 0.012, M['paint'], side)
        if kind == 'cab':   # the cab door: a seam outline and a grab rail (no window: the band runs on as cab glass)
            c0, c1 = X_NOSE0 - 0.70, X_NOSE0 - 0.06
            for xs in (c0, c1): mb.sbox(xs - 0.002, xs + 0.002, 0.0, U_B0, 0.0, 0.001, M['seam'], side)
            for xs in (c0, c1): mb.sbox(xs - 0.002, xs + 0.002, U_B1, 2.03, 0.0, 0.001, M['seam'], side)
            mb.sbox(c0, c1, 2.03, 2.034, 0.0, 0.001, M['seam'], side)
            mb.cyl(sp(c0 - 0.07, 0.25, 0.035, side), sp(c0 - 0.07, 0.72, 0.035, side), 0.011, M['steel'], 8)
            for uu in (0.27, 0.70): mb.cyl(sp(c0 - 0.07, uu, 0.0, side), sp(c0 - 0.07, uu, 0.035, side), 0.008, M['steel'], 6, False)
    return mb

def _window(M):
    """one window bay, platform side: band panel with a round-cornered opening, rubber gasket, tinted pane, inside surround"""
    mb = MB(); uc = (U_B0 + U_B1) / 2; lp = _rrect(0, uc, WIN_HW, WIN_HH, WIN_R)
    for f in _holed(-BAY / 2, BAY / 2, U_B0, U_B1, lp):
        mb.face([sp(x, u, 0.0) for x, u in f], M['band']); mb.face([sp(x, u, -T_WALL) for x, u in reversed(f)], M['liner'])
    n = len(lp)
    for i in range(n):
        a, b = lp[i], lp[(i + 1) % n]
        mb.face((sp(a[0], a[1], 0), sp(b[0], b[1], 0), sp(b[0], b[1], -0.024), sp(a[0], a[1], -0.024)), M['rubber'], True)
        mb.face((sp(a[0], a[1], -0.024), sp(b[0], b[1], -0.024), sp(b[0], b[1], -T_WALL), sp(a[0], a[1], -T_WALL)), M['liner2'], True)
    lo = _rrect(0, uc, WIN_HW + 0.012, WIN_HH + 0.012, WIN_R + 0.012); li = _rrect(0, uc, WIN_HW - 0.024, WIN_HH - 0.024, WIN_R - 0.02)
    for i in range(n):
        j = (i + 1) % n
        mb.face((sp(*lo[i], 0.006), sp(*lo[j], 0.006), sp(*li[j], 0.006), sp(*li[i], 0.006)), M['rubber'])
        mb.face((sp(*lo[i], 0.0), sp(*lo[j], 0.0), sp(*lo[j], 0.006), sp(*lo[i], 0.006)), M['rubber'], True)
        mb.face((sp(*li[i], 0.006), sp(*li[j], 0.006), sp(*li[j], -0.024), sp(*li[i], -0.024)), M['rubber'], True)
    mb.face([sp(x, u, -0.024) for x, u in lp], M['glass'])
    return mb

def _leaf(M, sgn):
    """one door leaf, platform side, hung at the door centre: sgn +1 = the leaf towards +x"""
    mb = MB(); w0, w1 = -0.012, -0.052; x0, x1, u0, u1 = 0.003, DOOR_W / 2 - 0.002, 0.016, U_DOOR - 0.004
    def P(x, u, w): return sp(sgn * x, u, w)
    lp = _rrect((x0 + x1) / 2 + 0.008, 1.33, 0.168, 0.585, 0.07)
    for f in _holed(x0, x1, u0, u1, lp):
        mb.face([P(x, u, w0) for x, u in f], M['doorp']); mb.face([P(x, u, w1) for x, u in reversed(f)], M['liner2'])
    n = len(lp)
    for i in range(n):
        a, b = lp[i], lp[(i + 1) % n]; mb.face((P(*a, w0), P(*b, w0), P(*b, w1), P(*a, w1)), M['rubber'], True)
    for a, b in (((x0, u0), (x1, u0)), ((x1, u0), (x1, u1)), ((x1, u1), (x0, u1)), ((x0, u1), (x0, u0))):
        mb.face((P(*a, w0), P(*b, w0), P(*b, w1), P(*a, w1)), M['rubber'])
    lo = _rrect((x0 + x1) / 2 + 0.008, 1.33, 0.178, 0.595, 0.08); li = _rrect((x0 + x1) / 2 + 0.008, 1.33, 0.146, 0.563, 0.05)
    for i in range(n):
        j = (i + 1) % n
        mb.face((P(*lo[i], w0 + 0.006), P(*lo[j], w0 + 0.006), P(*li[j], w0 + 0.006), P(*li[i], w0 + 0.006)), M['rubber'])
        mb.face((P(*lo[i], w0), P(*lo[j], w0), P(*lo[j], w0 + 0.006), P(*lo[i], w0 + 0.006)), M['rubber'], True)
        mb.face((P(*li[i], w0 + 0.006), P(*li[j], w0 + 0.006), P(*li[j], -0.03), P(*li[i], -0.03)), M['rubber'], True)
    mb.face([P(x, u, -0.03) for x, u in lp], M['glassd'])
    def sb(a, b, c, d, e, f, m):
        mb.hexa((P(a, c, e), P(b, c, e), P(b, d, e), P(a, d, e), P(a, c, f), P(b, c, f), P(b, d, f), P(a, d, f)), m)
    sb(0.0, 0.024, u0, u1, -0.004, -0.058, M['rubber'])                    # the rubber centre seal
    sb(x0, x1, 0.004, u0 + 0.002, -0.014, -0.05, M['rubber'])              # the skirt along the sill
    sb(x1 - 0.012, x1, u0, u1, -0.008, w0, M['rubber'])                    # edge lip at the post
    sb(0.024, x1, u1 - 0.012, u1, -0.008, w0, M['rubber'])                 # and under the head
    bx, bu = 0.088, 1.06                                                   # the push button: housing, lit ring, steel cap
    mb.cyl(P(bx, bu, w0), P(bx, bu, w0 + 0.007), 0.047, M['seam'], 24)
    mb.cyl(P(bx, bu, w0 + 0.007), P(bx, bu, w0 + 0.009), 0.038, M['ring'], 24)
    mb.cyl(P(bx, bu, w0 + 0.009), P(bx, bu, w0 + 0.014), 0.028, M['steel'], 24)
    mb.cyl(P(bx, bu, w1), P(bx, bu, w1 - 0.006), 0.04, M['seam'], 20)      # and the one inside
    mb.cyl(P(bx, bu, w1 - 0.006), P(bx, bu, w1 - 0.008), 0.033, M['ring'], 20)
    mb.cyl(P(bx, bu, w1 - 0.008), P(bx, bu, w1 - 0.012), 0.025, M['steel'], 20)
    return mb

def _dframe(M):
    """what is fixed around one door, platform side: frame trim, drip rail, status lamp"""
    mb = MB(); h = DOOR_W / 2
    for s in (-1, 1): mb.sbox(min(s * h, s * (h + 0.028)), max(s * h, s * (h + 0.028)), -0.004, U_DOOR + 0.028, 0.0, 0.005, M['trim'])
    mb.sbox(-h, h, U_DOOR, U_DOOR + 0.028, 0.0, 0.005, M['trim'])
    mb.sbox(-h - 0.14, h + 0.14, U_DOOR + 0.07, U_DOOR + 0.09, 0.0, 0.02, M['trim'])
    mb.sbox(-0.06, 0.06, U_DOOR + 0.12, U_DOOR + 0.16, 0.0, 0.006, M['seam'])
    mb.sbox(-0.045, 0.045, U_DOOR + 0.13, U_DOOR + 0.15, 0.006, 0.009, M['status'])
    return mb

def _sill(M):
    """the door sill and gap filler towards the platform: tread plate with a yellow edge (name it trn_step: walked on)"""
    mb = MB(); h = DOOR_W / 2 + 0.03; yi = -(HW - T_WALL * CA); z = FLOOR_Z
    ya, yb, yc = -(HW + 0.012), -(HW + 0.052), -(HW + 0.082)
    # (the body's lower edge is left out under a door, so a foot crossing the threshold only ever meets this sill)
    sec = [(yi, 0.0), (yi, z), (ya, z), (yb, z - 0.002), (yc, z - 0.016), (yc, z - 0.045), (-1.425, -0.02), (-1.36, -0.12), (-1.36, 0.0)]
    for i, m in enumerate((M['tread'], M['tread'], M['yellow'], M['yellow'], M['seam'], M['seam'], M['paint'], M['seam'], M['seam'])):
        a, b = sec[i], sec[(i + 1) % len(sec)]; mb.face(((-h, a[0], a[1]), (h, a[0], a[1]), (h, b[0], b[1]), (-h, b[0], b[1])), m)
    mb.face([(-h, p[0], p[1]) for p in sec], M['seam']); mb.face([(h, p[0], p[1]) for p in reversed(sec)], M['seam'])
    return mb

def _draught(M):
    """the four draught screens of one vestibule: solid below, clear glass above, a steel post at the aisle"""
    mb = MB(); x = DOOR_W / 2 + 0.21; ya, yb = 0.52, 1.37
    for sx in (-1, 1):
        for sy in (-1, 1):
            y0, y1 = sorted((sy * ya, sy * yb)); X = sx * x
            mb.box((X - 0.015, y0, FLOOR_Z), (X + 0.015, y1, 0.95), M['liner2'])
            mb.face(((X, y0, 0.95), (X, y1, 0.95), (X, y1, 1.9), (X, y0, 1.9)), M['glassc'])
            mb.box((X - 0.012, y0, 1.9), (X + 0.012, y1, 1.925), M['steel'])
            mb.cyl((X, sy * ya, FLOOR_Z), (X, sy * ya, CEIL_Z), 0.018, M['steel'], 12, False)
    return mb

def _poles(M):
    """yellow grab poles at the door edges (outside the 1.30 m opening, 25 cm in from the side)"""
    mb = MB()
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = sx * (DOOR_W / 2 + 0.075), sy * (HW - 0.27)
            mb.cyl((X, Y, FLOOR_Z), (X, Y, CEIL_Z), 0.017, M['pole'], 14, False)
            for z in (FLOOR_Z + 0.012, CEIL_Z - 0.012): mb.cyl((X, Y, z - 0.012), (X, Y, z + 0.012), 0.032, M['steel'], 14)
    return mb

def _seats(M):
    """one pair of seats facing +x, origin on the floor under the pair's centre"""
    mb = MB(); rc = math.radians(11)
    R = Matrix.Rotation(-rc, 3, 'Y')
    for sy in (-0.235, 0.235):
        mb.rbox((0.46, 0.44, 0.11), (0.03, sy, 0.40), M['seat'], 0.035)
        mb.rbox((0.085, 0.44, 0.70), (-0.245, sy, 0.78), M['seat'], 0.035, rot=R)
        mb.rbox((0.03, 0.445, 0.66), (-0.30, sy, 0.775), M['shellb'], 0.012, rot=R)
        mb.rbox((0.075, 0.30, 0.2), (-0.262, sy, 1.115), M['headrest'], 0.03, rot=R)
    mb.rbox((0.42, 0.9, 0.03), (0.02, 0, 0.33), M['shellb'], 0.01)
    mb.box((-0.06, -0.03, 0.0), (0.06, 0.03, 0.32), M['shellb'])
    for sy in (-0.47, 0.47): mb.rbox((0.30, 0.035, 0.035), (0.04, sy, 0.585), M['shellb'], 0.012)
    for sy in (-0.47, 0.47): mb.box((-0.12, sy - 0.012, 0.34), (-0.08, sy + 0.012, 0.58), M['shellb'])
    return mb

def _interior(M, kind):
    """what does not repeat: light strips, downlights over the vestibules, luggage racks"""
    mb = MB(); x0, x1 = X_REAR + 0.12, (X_CAB if kind == 'cab' else -X_REAR) - 0.12
    for sy in (-1, 1):
        mb.box((x0, sy * 0.40 - 0.045, CEIL_Z - 0.012), (x1, sy * 0.40 + 0.045, CEIL_Z - 0.001), M['strip'])
        mb.box((x0, sy * 0.40 - 0.06, CEIL_Z - 0.006), (x1, sy * 0.40 + 0.06, CEIL_Z), M['trim'])
    for dx in DOORS_X:
        for sy in (-0.85, 0.85):
            for sx in (-0.3, 0.3):
                mb.cyl((dx + sx, sy, CEIL_Z - 0.008), (dx + sx, sy, CEIL_Z), 0.075, M['trim'], 16)
                mb.cyl((dx + sx, sy, CEIL_Z - 0.012), (dx + sx, sy, CEIL_Z - 0.008), 0.06, M['spot'], 16)
    for a, b, typ, band in _layout(kind):      # luggage racks over the windows
        if typ != 'win' or a >= x1: continue
        for side in (-1, 1):
            mb.hexa((sp(a, U_B1 + 0.04, -T_WALL, side), sp(b, U_B1 + 0.04, -T_WALL, side), sp(b, U_B1 + 0.05, -T_WALL - 0.36, side), sp(a, U_B1 + 0.05, -T_WALL - 0.36, side),
                     sp(a, U_B1 + 0.052, -T_WALL, side), sp(b, U_B1 + 0.052, -T_WALL, side), sp(b, U_B1 + 0.062, -T_WALL - 0.36, side), sp(a, U_B1 + 0.062, -T_WALL - 0.36, side)), M['liner2'])
            mb.cyl(sp(a, U_B1 + 0.075, -T_WALL - 0.365, side), sp(b, U_B1 + 0.075, -T_WALL - 0.365, side), 0.013, M['steel'], 8, False)
            for xb_ in (a + 0.02, b - 0.02):
                mb.hexa((sp(xb_ - 0.006, U_B1 - 0.06, -T_WALL, side), sp(xb_ + 0.006, U_B1 - 0.06, -T_WALL, side), sp(xb_ + 0.006, U_B1 + 0.04, -T_WALL, side), sp(xb_ - 0.006, U_B1 + 0.04, -T_WALL, side),
                         sp(xb_ - 0.006, U_B1 + 0.03, -T_WALL - 0.36, side), sp(xb_ + 0.006, U_B1 + 0.03, -T_WALL - 0.36, side), sp(xb_ + 0.006, U_B1 + 0.05, -T_WALL - 0.36, side), sp(xb_ - 0.006, U_B1 + 0.05, -T_WALL - 0.36, side)), M['steel'])
    return mb

def _under(M, kind):
    """floor underside and the equipment hung between the bogies: engine raft, tanks, boxes, exhaust"""
    mb = MB(); x1 = X_NOSE0 if kind == 'cab' else -X_REAR
    mb.box((X_REAR, -1.36, -0.12), (x1, 1.36, -0.004), M['under'])
    for cx, lx, cy, wy, h in ((-3.3, 2.3, 0.0, 2.1, 0.50), (-0.6, 1.5, -0.55, 0.95, 0.44), (-0.5, 1.3, 0.62, 0.8, 0.36), (1.7, 1.6, 0.0, 2.0, 0.40), (3.7, 1.4, -0.5, 1.0, 0.46)):
        mb.rbox((lx, wy, h), (cx, cy, -0.12 - h / 2), M['under'], 0.03)
        for i in range(int(lx / 0.3)): mb.box((cx - lx / 2 + 0.15 + i * 0.3 - 0.01, cy - wy / 2 - 0.012, -0.12 - h + 0.04), (cx - lx / 2 + 0.15 + i * 0.3 + 0.01, cy + wy / 2 + 0.012, -0.14), M['under'])
    mb.cyl((2.9, 0.72, -0.40), (4.6, 0.72, -0.40), 0.24, M['under'], 18)                      # fuel tank
    for y in (-0.3, 0.05): mb.cyl((-1.9, y, -0.30), (-1.2, y, -0.30), 0.13, M['under'], 12)    # air tanks
    mb.cyl((-4.5, 0.4, -0.5), (-(BOGIE_X - 1.5), 0.4, -0.5), 0.06, M['under'], 10)            # exhaust run towards the end
    return mb

def _valance(M, kind):
    """the lower skirt between the bogies and at the corridor end, with hatch seams and handles"""
    mb = MB(); xb = BOGIE_X - 1.5
    runs = [(-xb, xb), (X_REAR, -(BOGIE_X + 1.5))] + ([] if kind == 'cab' else [(BOGIE_X + 1.5, -X_REAR)])
    for a, b in runs:
        for s in (-1, 1):
            sec = [(s * 1.36, -0.12), (s * 1.31, -0.50), (s * 1.285, -0.50), (s * 1.33, -0.12)]
            mb.extrude(sec, a, b, M['skirt'], False, True, True)
            n = max(1, int(round((b - a) / 1.35)))
            for i in range(n + 1):
                x = a + (b - a) * i / n
                if 0 < i < n: mb.box((x - 0.002, s * 1.34 - 0.03, -0.49), (x + 0.002, s * 1.34 + 0.03, -0.13), M['seam'])
            for i in range(n):
                x = a + (b - a) * (i + 0.5) / n; yy = s * 1.348
                mb.box((x - 0.05, yy - 0.012 if s > 0 else yy, -0.2), (x + 0.05, yy if s > 0 else yy + 0.012, -0.18), M['steel'])
    return mb

def _bogie(M):
    """a two-axle bogie, origin on the track centre line under the pivot: flanged wheels, axle boxes, springs, dampers"""
    mb = MB(); zc = RAIL_Z + WHEEL_R; U = M['under']
    for ax in (-1.0, 1.0):
        mb.cyl((ax, -1.0, zc), (ax, 1.0, zc), 0.075, U, 12)
        for s in (-1, 1):
            yy = s * 0.7175
            prof = [(0.09, -0.08 * s), (0.11, -0.085 * s), (0.30, -0.068 * s), (WHEEL_R + 0.028, -0.068 * s), (WHEEL_R + 0.028, -0.045 * s), (WHEEL_R, -0.03 * s),
                    (WHEEL_R - 0.004, 0.068 * s), (0.31, 0.068 * s), (0.29, 0.03 * s), (0.12, 0.03 * s), (0.10, 0.09 * s), (0.09, 0.09 * s)]
            mats = [M['wheel'], M['wheel'], M['wheel'], M['wtread'], M['wtread'], M['wtread'], M['wheel'], M['wheel'], M['wheel'], M['wheel'], M['wheel']]
            mb.lathe([(r, yy + a) for r, a in prof], (ax, 0, zc), mats, 28, 'y')
            for yd in (0.34,): mb.cyl((ax, s * yd - 0.03, zc), (ax, s * yd + 0.03, zc), 0.25, M['wtread'], 20)    # brake disc
            mb.rbox((0.3, 0.16, 0.22), (ax, s * 1.03, zc), U, 0.03)                                               # axle box
            mb.cyl((ax, s * 1.115, zc), (ax, s * 1.135, zc), 0.07, M['steel'], 12)
            for dx in (-0.13, 0.13): mb.cyl((ax + dx, s * 1.03, zc + 0.11), (ax + dx, s * 1.03, zc + 0.2), 0.062, M['yellow'], 10)   # primary springs
    for s in (-1, 1):
        mb.rbox((2.75, 0.15, 0.13), (0, s * 1.03, zc + 0.265), U, 0.03)                 # side frame
        mb.rbox((0.9, 0.17, 0.2), (0, s * 1.03, zc + 0.17), U, 0.04)
        mb.cyl((0, s * 0.98, zc + 0.2), (0, s * 0.98, -0.12), 0.25, M['rubber'], 18)    # air spring
        mb.cyl((-0.5, s * 1.14, zc + 0.3), (0.55, s * 1.14, zc + 0.36), 0.035, M['steel'], 8)          # yaw damper
        mb.cyl((-0.5, s * 1.14, zc + 0.3), (-0.05, s * 1.14, zc + 0.326), 0.05, M['yellow'], 10)
        mb.cyl((0.42, s * 1.13, zc + 0.2), (0.48, s * 1.13, -0.13), 0.032, M['yellow'], 8)             # vertical damper
    for dx in (-0.36, 0.36): mb.rbox((0.16, 2.0, 0.16), (dx, 0, zc + 0.2), U, 0.03)
    for ax in (-0.55, 0.55): mb.rbox((0.55, 0.7, 0.36), (ax, 0.0, zc + 0.04), U, 0.05)                 # final drives
    return mb

def _bellows(M):
    """half of the corridor connection at the -x end: corrugated rubber, a coupler bar and two hoses below"""
    mb = MB(); n = 10; base = _rrect(0, 1.14, 1.1, 1.12, 0.3, 4)
    def ring(k):
        s = 1.0 if k % 2 == 0 else 0.9
        return [(X_REAR - 0.45 * k / n, y * s, 1.13 + (z - 1.13) * s) for y, z in base]
    for k in range(n):
        a, b = ring(k), ring(k + 1)
        for i in range(len(base)):
            j = (i + 1) % len(base); mb.face((a[i], a[j], b[j], b[i]), M['bellows'], True)
    mb.cyl((X_REAR + 0.5, 0, -0.42), (X_REAR - 0.45, 0, -0.42), 0.075, M['under'], 12)
    mb.rbox((0.22, 0.34, 0.3), (X_REAR - 0.34, 0, -0.42), M['under'], 0.04)
    for y in (-0.42, 0.42): mb.cyl((X_REAR, y, -0.22), (X_REAR - 0.45, y, -0.3), 0.028, M['rubber'], 8, False)
    return mb

def _roofgear(M, kind):
    """low air-conditioning pods and a diesel exhaust stub (no pantograph, no overhead-line parts)"""
    mb = MB()
    for cx, lx in ((-2.3, 2.9), (3.3, 2.5)):
        mb.rbox((lx, 1.62, 0.36), (cx, 0, CAR_H + 0.03), M['gear'], 0.09, 3)      # top at CAR_H + 0.21
        for s in (-1, 1): mb.box((cx - lx / 2 + 0.25, s * 0.814 - 0.004, CAR_H - 0.03), (cx + lx / 2 - 0.25, s * 0.814 + 0.004, CAR_H + 0.1), M['seam'])
        for dx in (-lx / 4, lx / 4): mb.cyl((cx + dx, 0, CAR_H + 0.2), (cx + dx, 0, CAR_H + 0.216), 0.42, M['seam'], 24)
    ex, ey = X_REAR + 0.8, 0.45
    mb.cyl((ex, ey, roof_z(ey) - 0.05), (ex, ey, roof_z(ey) + 0.2), 0.07, M['under'], 14)
    mb.cyl((ex, ey, roof_z(ey) + 0.2), (ex + 0.1, ey, roof_z(ey) + 0.27), 0.07, M['under'], 14, r1=0.075)
    mb.rbox((0.5, 0.36, 0.1), (ex, ey, roof_z(ey) + 0.01), M['gear'], 0.03)
    mb.rbox((0.34, 0.05, 0.16), (X_NOSE0 - 1.9 if kind == 'cab' else 5.0, 0, CAR_H + 0.05), M['gear'], 0.02)     # a low antenna fin
    return mb

def _nose(M):
    """the cab: the car's own cross-section drawn in towards a blunt rounded front, the roof raked down into a dark
    windscreen, the window band running on as cab side glass. Returns the mesh builder and a lookup for the lamps."""
    mb = MB(); op, ok = _outer_half(); paint, stripe, hatch = (M['nose'],) * 3 if 'nose' in M else (M['paint'], M['stripe'], M['doorp'])
    half = [(1.285, -0.55), (1.33, -0.14)] + op; hk = ['val', 'val'] + ok
    loop = half + [(-y, z) for y, z in reversed(half[:-1])]; kinds = hk + list(reversed(hk))
    kinds = kinds[:len(loop) - 1] + ['bottom']
    zp = 1.25; x_ws0, x_ws1 = X_NOSE0 + 0.6, X_NOSE0 + 1.8
    def top(x):
        t = x - X_NOSE0
        if t <= 0: return CAR_H
        if t < 0.6:
            s = t / 0.6; h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
            return h00 * CAR_H + h01 * 2.90 + h11 * 0.6 * -1.125
        return 2.90 - 1.125 * (t - 0.6)
    def station(x, cap=0.0):
        kz = (top(min(x, x_ws1)) - zp) / (CAR_H - zp); ky = 1 - 0.17 * _ss((min(x, x_ws1) - X_NOSE0) / 1.8); out = []
        c = math.cos(cap * math.pi / 2); fy, fz = c ** 0.55, c ** 0.45; zc = 0.52
        for y, z in loop:
            z2 = zp + (z - zp) * kz if z > zp else z; y2 = y * ky
            out.append((x, y2 * fy, zc + (z2 - zc) * fz))
        return out
    st = [(X_NOSE0 + d, 0.0) for d in (0.0, 0.15, 0.3, 0.45, 0.6, 0.9, 1.2, 1.5, 1.8)]
    st += [(x_ws1 + 0.5 * math.sin(s * math.pi / 2), s) for s in (0.2, 0.38, 0.55, 0.7, 0.82, 0.92)]
    rings = [station(x, c) for x, c in st]
    def mat(k, xa, cap):
        if k in ('val', 'bottom'): return M['skirt']
        if k == 'stripe': return stripe
        if k == 'bandz': return M['cabglass'] if xa < X_NOSE0 + 1.15 else paint
        if k == 'roof':
            if cap > 0: return paint
            return M['roof'] if xa < X_NOSE0 + 0.25 else (paint if xa < X_NOSE0 + 0.55 else M['cabglass'])
        return paint
    n = len(loop)
    for r in range(len(rings) - 1):
        xa = (st[r][0] + st[r + 1][0]) / 2
        for i in range(n):
            j = (i + 1) % n
            mb.face((rings[r][i], rings[r + 1][i], rings[r + 1][j], rings[r][j]), mat(kinds[i], xa, st[r + 1][1]), True)
    # the flat front panel is the coupler cover: a hatch in the door tone with a dark seam round it
    last = rings[-1]; cz = sum(p[2] for p in last) / len(last); inner = [(p[0] + 0.001, p[1] * 0.93, cz + (p[2] - cz) * 0.93) for p in last]
    for i in range(n):
        j = (i + 1) % n; mb.face((last[i], last[j], inner[j], inner[i]), M['seam'])
    mb.face(inner, hatch)
    return mb, rings

def _lamps(M, bvh):
    """head and tail lamp clusters set into the nose (two low, one head lamp over the windscreen) and an obstacle
    deflector. Material slots: 0 housing, 1 head lens, 2 tail lens (the last car swaps 1 and 2 to show red)."""
    mb = MB(); mb.slot(M['seam']); mb.slot(M['head_on']); mb.slot(M['tail_off']); spots = {}
    def hit(y, z):
        loc, nrm, idx, dist = bvh.ray_cast(Vector((NOSE_X + 3.0, y, z)), Vector((-1, 0, 0)))
        if nrm is not None and nrm.x < 0: nrm = -nrm
        return loc, nrm
    def pod(p, nr, w, h, lenses):
        a = Vector((0, 0, 1)).cross(nr).normalized(); b = nr.cross(a); R = Matrix((a, b, nr)).transposed()
        mb.rbox((w, h, 0.09), p - nr * 0.03, M['seam'], 0.035, 3, rot=R)
        for off, r, m in lenses:
            c = p + a * off
            mb.cyl(c + nr * 0.012, c + nr * 0.019, r + 0.008, M['steel'], 20); mb.cyl(c + nr * 0.019, c + nr * 0.022, r, m, 20)
    for sy in (-1, 1):
        p, nr = hit(sy * 0.80, 0.68); spots[sy] = p
        pod(p, nr, 0.36, 0.15, ((sy * 0.085, 0.052, M['head_on']), (sy * -0.085, 0.044, M['tail_off'])))     # head lamp outboard, tail lamp inboard
    p, nr = hit(0.0, 2.955)
    if p is not None: pod(p, nr, 0.2, 0.1, ((0.0, 0.034, M['head_on']),))
    mb.rbox((0.5, 1.9, 0.2), (NOSE_X - 0.42, 0, -0.60), M['under'], 0.05)       # obstacle deflector: 7 cm clear of the rail head (-0.77), its top inside the nose floor (-0.55)
    return mb, spots


# ---------------------------------------------------------------- the train
def build_train(name, origin, cars=2, **style):
    """a train of `cars` cars at `origin` (first car's centre at pose x = 0, cab to +x; with 2 or more cars the last car
    is turned and shows red tail lamps to -x; cars in between have a corridor at both ends).
    Returns T: root (an empty: moving it moves everything), doors = [(left leaf, right leaf, x centre)] for the
    platform-side (-y) doors, o = origin copy, cars = the car empties, lights, mats, lamp, tris."""
    st = dict(STYLE); st.update(style)
    o = Vector(origin); root = _obj(name, None, None, o)
    M = _materials(root, st)
    T = dict(root=root, o=o.copy(), doors=[], cars=[], lights=[], mats=M, style=st, _leaves=[])
    D = {}       # mesh data shared between cars and sides
    def part(key, fn, nm, parent, loc=(0, 0, 0), rz=0.0):
        if key not in D:
            ob = fn().make(nm, parent, loc, rz); D[key] = ob.data; return ob
        return _obj(nm, D[key], parent, loc, rz)
    for c in range(cars):
        last = cars > 1 and c == cars - 1
        kind = 'cab' if (c == 0 or last) else 'mid'
        car = _obj('trn_car%d' % (c + 1), None, root, (-c * CAR_PITCH, 0, 0), math.pi if last else 0.0); T['cars'].append(car)
        part('shell_' + kind, lambda: _shell(M, kind), 'trn_shell', car)
        fl = MB(); fl.box((X_REAR, -(HW - T_WALL * CA), 0.0), ((X_CAB if kind == 'cab' else -X_REAR), HW - T_WALL * CA, FLOOR_Z), M['floor'])
        part('floor_' + kind, lambda: fl, 'trn_floor', car)
        part('inner_' + kind, lambda: _interior(M, kind), 'trn_inner', car)
        part('under_' + kind, lambda: _under(M, kind), 'trn_underframe', car)
        part('val_' + kind, lambda: _valance(M, kind), 'trn_valance', car)
        part('roof_' + kind, lambda: _roofgear(M, kind), 'trn_roofgear', car)
        part('bel', lambda: _bellows(M), 'trn_bellows', car)
        if kind == 'mid': part('bel', lambda: _bellows(M), 'trn_bellows', car, rz=math.pi)
        for bx in (-BOGIE_X, BOGIE_X): part('bogie', lambda: _bogie(M), 'trn_bogie', car, (bx, 0, 0))
        for x0, x1, typ, band in _layout(kind):
            if typ != 'win': continue
            for rz in (0.0, math.pi): part('win', lambda: _window(M), 'trn_window', car, ((x0 + x1) / 2, 0, 0), rz)
        if kind == 'cab':
            if 'nose' not in D:
                nb, rings = _nose(M); bvh = BVHTree.FromPolygons([Vector(v) for v in nb.v], nb.f)
                T['_nose'] = (nb, bvh)
            part('nose', lambda: T['_nose'][0], 'trn_nose', car)
            if 'lamps' not in D:
                lm, spots = _lamps(M, T['_nose'][1]); T['lamp'] = tuple(spots[-1])
            lo = part('lamps', lambda: lm, 'trn_lamps', car)
            if last:      # the tail: red on, white off
                for i, m in ((1, M['head_off']), (2, M['tail_on'])):
                    lo.material_slots[i].link = 'OBJECT'; lo.material_slots[i].material = m
        # seats: rows facing the middle of each saloon
        d0, d1 = DOORS_X; rows = [(s_ * (0.88 + i * 0.84), s_ < 0) for i in range(4) for s_ in (-1, 1)]     # a facing bay in the middle
        rows += [(X_REAR + 1.15 + i * 0.84, True) for i in range(3)]
        rows += ([(d1 + 1.31 + i * 0.84, False) for i in range(2)] if kind == 'cab' else [(-X_REAR - 1.15 - i * 0.84, False) for i in range(3)])
        for x, fwd in rows:
            for sy in (-0.80, 0.80): part('seat', lambda: _seats(M), 'trn_seat', car, (x, sy, FLOOR_Z), 0.0 if fwd else math.pi)
        # doors: frame, sill, leaves on both sides; draught screens and poles in the vestibule
        for dx in DOORS_X:
            part('draught', lambda: _draught(M), 'trn_draught', car, (dx, 0, 0))
            part('poles', lambda: _poles(M), 'trn_pole', car, (dx, 0, 0))
            for rz in (0.0, math.pi):
                part('dframe', lambda: _dframe(M), 'trn_doorframe', car, (dx, 0, 0), rz)
                part('sill', lambda: _sill(M), 'trn_step', car, (dx, 0, 0), rz)
                sd = -1 if rz == 0.0 else 1                       # which side of the car this door is on (car space)
                la = part('leafA', lambda: _leaf(M, 1), 'trn_leaf', car, (dx, 0, 0), rz)
                lb = part('leafB', lambda: _leaf(M, -1), 'trn_leaf', car, (dx, 0, 0), rz)
                if (sd == -1) != last:                             # this side faces the platform (-y in the world)
                    outv = Vector((0, sd * CA, SA)); base = Vector((dx, 0, 0))
                    ra = (la, base, outv, Vector((-sd, 0, 0))); rb = (lb, base, outv, Vector((sd, 0, 0)))
                    wx = -c * CAR_PITCH + (-dx if last else dx)
                    lo_, hi_ = (rb, ra) if ((-sd) * (-1 if last else 1)) > 0 else (ra, rb)     # lower world x first
                    T['_leaves'] += [lo_, hi_]; T['doors'].append((lo_[0], hi_[0], wx))
        # a dark destination display in the fascia over the middle window, both sides
        for rz in (0.0, math.pi):
            if 'dest' not in D:
                dm = MB(); dm.box((-0.42, -0.004, -0.07), (0.42, 0.004, 0.07), M['seam']); dm.face(((-0.4, -0.0045, -0.055), (0.4, -0.0045, -0.055), (0.4, -0.0045, 0.055), (-0.4, -0.0045, 0.055)), M['display'])
            p = sp(0.0, (U_B1 + U_TOP) / 2 - 0.005, 0.003, -1)
            dd = part('dest', lambda: dm, 'trn_dest', car, (0.0, p[1] if rz == 0.0 else -p[1], p[2]), rz); dd.rotation_euler.x = -LEAN
        # light: one long ceiling light per car (it casts shadows and can only leave through glass and open doors)
        ld = bpy.data.lights.new('trn_light', 'AREA'); ld.shape = 'RECTANGLE'
        x0, x1 = X_REAR + 0.3, (X_CAB if kind == 'cab' else -X_REAR) - 0.3
        ld.size = x1 - x0; ld.size_y = 0.55; ld.energy = st['light_w']; ld.color = st['light'][:3]
        try: ld.use_shadow = True
        except Exception: pass
        lo = _obj('trn_light', ld, car, ((x0 + x1) / 2, 0, CEIL_Z - 0.03)); T['lights'].append(lo)
    T.pop('_nose', None)
    T['tris'] = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in _kids(root) if ob.type == 'MESH')
    pose_train(T, 0.0, 0.0)
    return T

def _kids(o):
    out = []
    for c in o.children: out.append(c); out += _kids(c)
    return out

def pose_train(T, x, door=0.0):
    """x along the track from the origin; door 0 = shut .. 1 = open. Plug-sliding doors: the leaves first come out of
    the body side (DOOR_OUT), then run along it (DOOR_SLIDE); both parts are smooth in `door`, with no jump at 0 or 1."""
    T['root'].location = T['o'] + Vector((x, 0, 0))
    d = max(0.0, min(1.0, door))
    out = DOOR_OUT * _ss(d / 0.18); sl = DOOR_SLIDE * _ss((d - 0.15) / 0.85)
    for ob, base, outv, slv in T['_leaves']:
        ob.location = base + outv * out + slv * sl
