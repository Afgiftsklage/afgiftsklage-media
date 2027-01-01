# pipeline3d/blender/tram.py: a low-floor city tram for Afgiftsklage videos (29 Dec 2026, first used in Reel 28, Odense Letbane).
#   T = tram.build_tram('TramA', origin, livery='odense_letbane')      # root on the platform top, z = 0; platform on the -y side
#   tram.pose_train(T, x, door)                                         # as metro.pose_train: x along the track, door 0 shut .. 1 open
#   tram.face_other_way(T)                                              # platform on the +y side (the opposite track)
#   C = tram.build_carriage(IO, livery=...)                             # the cut-open inside, daylight outside instead of a tunnel
# Opt-in: nothing imports this module by itself and it changes nothing in metrotrain.py. It loads its OWN copy of that
# module and gives the copy a tram's proportions: three short parts on low wheels, the floor level with a 30 cm platform,
# side skirts down to the rail, a pantograph. Doors, windows, seats, glass and paint are the metro train's own builders.
# Colours come from livery.TRAMS (company colours, only for the company of the case). No logo, name, number or line sign,
# and our own generic shape, not a copy of a real tram (LIVERY.md, rule 2).
import importlib.util, math, os
import bpy, bmesh
from mathutils import Vector
import livery as _lv
_D = os.path.dirname(os.path.abspath(__file__))
_sp = importlib.util.spec_from_file_location('afk_tram_mt', os.path.join(_D, 'metrotrain.py')); mt = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(mt)

PLATFORM_H = 0.30                  # platform top above the rail head
RAIL_Z = -PLATFORM_H               # the rail head, counted from the root (the root sits on the platform top)
CAR_L = 10.6; CAR_PITCH = 11.0; DOORS_X = (-2.95, 2.95)
for k, v in dict(CAR_L=CAR_L, CAR_PITCH=CAR_PITCH, DOORS_X=DOORS_X, RAIL_Z=RAIL_Z, X_REAR=-(CAR_L / 2 - 0.15), X_N0=CAR_L / 2 - 0.30,
                 MIDW=1.62, ENDW=(4.24, 4.92), BOGIE_X=0.0, NOSE_D=1.05, U_S0=0.50, U_S1=0.54, U_B0=0.58, U_B1=1.97).items(): setattr(mt, k, v)
TRACK_GAUGE = 1.435
DAY = dict(light_w=70.0, strip=2.5, head_w=0.0, grime=0.16, glass=(0.34, 0.40, 0.41), wind=(0.09, 0.105, 0.11), wind_rough=0.06,
           skirt='#2a2d30', roof='#d9dcdc', seat='#43606e', shell='#2a2e34', pole='#e0b400')

_outer0 = mt._outer_half
def _outer_half():
    """the metro section with its lower edge cut for a low floor: the skirt ends 8 cm above the rail"""
    pts, kinds = _outer0(); pts[0] = (1.285, RAIL_Z + 0.08); pts[1] = (mt.HW, RAIL_Z + 0.13); return pts, kinds
mt._outer_half = _outer_half

def _under(M, kind):
    mb = mt.MB(); x1 = mt.X_N0 if kind == 'cab' else -mt.X_REAR
    mb.box((mt.X_REAR, -1.26, -0.12), (x1, 1.26, -0.004), M['under']); return mb
mt._under = _under

class _Low:
    """stands in for train.py's bogie: two axles of low wheels between the skirts, the frame just over the rail"""
    RAIL_Z = 0.0
    @staticmethod
    def _bogie(M):
        mb = mt.MB(); r = 0.19
        for ax in (-0.85, 0.85):
            for sy in (-1, 1): y = sy * TRACK_GAUGE / 2; mb.cyl((ax, y - 0.05, r), (ax, y + 0.05, r), r, M['wheel'], 28); mb.cyl((ax, y - 0.051, r), (ax, y + 0.051, r), r * 0.985, M['wtread'], 28, False)
        mb.box((-1.25, -1.0, 0.07), (1.25, 1.0, 0.16), M['under']); return mb
class _TR:
    def __getattr__(self, k): return getattr(mt_tr, k)
mt_tr = mt._tr
class _Shim(_TR):
    RAIL_Z = 0.0
    _bogie = staticmethod(_Low._bogie)
mt._tr = _Shim()

def _roofgear(M, kind):
    """long low roof boxes with a side screen; the middle part carries the pantograph"""
    mb = mt.MB(); z = mt.ROOF_Z; x0, x1 = mt.X_REAR + 0.3, (mt.X_N0 - 0.5 if kind == 'cab' else -mt.X_REAR - 0.3)
    for s in (-1, 1): mb.rbox((x1 - x0, 0.05, 0.20), ((x0 + x1) / 2, s * 0.93, z - 0.03), M['roof'], 0.02, 2)
    for cx, lx, h in ((x0 + 1.4, 2.2, 0.24), (x1 - 1.6, 2.6, 0.28)):
        mb.rbox((lx, 1.5, h), (cx, 0, z + 0.02), M['gear'], 0.05, 3)
        for dx in (-lx / 4, lx / 4): mb.cyl((cx + dx, 0, z + h / 2 + 0.015), (cx + dx, 0, z + h / 2 + 0.026), 0.33, M['seam'], 20)
    if kind == 'mid':      # the pantograph, up to the wire
        a, b, c = Vector((-0.5, 0, z + 0.12)), Vector((0.75, 0, z + 0.95)), Vector((-0.25, 0, WIRE_Z - 0.05))
        for sy in (-0.36, 0.36): mb.cyl((a.x, sy, a.z), (b.x, sy * 0.6, b.z), 0.024, M['skirt'], 8); mb.cyl((b.x, sy * 0.6, b.z), (c.x, sy * 1.1, c.z), 0.018, M['skirt'], 8)
        mb.rbox((1.5, 1.0, 0.07), (0, 0, z + 0.10), M['skirt'], 0.02, 2)
        for dx in (-0.12, 0.12): mb.cyl((c.x + dx, -0.72, c.z + 0.02), (c.x + dx, 0.72, c.z + 0.02), 0.02, M['skirt'], 8)
    return mb
WIRE_Z = 5.1                       # the contact wire above the platform top
mt._roofgear = _roofgear

FRONT = {'on': False}              # set by build_tram(front='frame')
_nose0, _lamps0 = mt._nose, mt._lamps
BELT = (0.20, 0.37)                # the dark lamp band across the front, heights above the platform top
def _on(a, z, sgn, off):
    """a point `off` outside the nose's skin, at plan angle a (0 = the side, pi/2 = straight ahead) and height z"""
    op, _ = _outer_half(); y = next((p[0] + (q[0] - p[0]) * (z - p[1]) / max(q[1] - p[1], 1e-6) for p, q in zip(op, op[1:]) if p[1] <= z <= q[1]), op[-1][0])
    f = lambda a_, y_, z_: mt._nose_pt(a_, y_, z_); a = min(max(a, 0.02), math.pi / 2); p = f(min(a, math.pi / 2 - 1e-9), y, z); b = min(a, 1.56); t = f(b + 0.004, y, z) - f(b - 0.004, y, z); n = Vector((-t.y, t.x, 0)); n = n.normalized()
    if n.x * 1.0 + n.y < 0: n = -n
    p = p + n * off; return Vector((p.x, sgn * p.y, p.z))
def _patch(mb, m, z0, z1, a0, a1, off, nz=16, na=10, sgns=(1, -1)):
    """a thin skin over the nose between two heights and two edges; a0 and a1 are functions of the height, 0 below .. 1 above"""
    for sg in sgns:
        P = [[_on(a0(j / nz) + (a1(j / nz) - a0(j / nz)) * i / na, z0 + (z1 - z0) * j / nz, sg, off) for i in range(na + 1)] for j in range(nz + 1)]
        for j in range(nz):
            for i in range(na):
                q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]; mb.face(q if sg > 0 else q[::-1], m, True)
def _nose(M):
    """front='frame': the body colour runs up as a slanted post on each side of a dark windscreen, the hood over the
    glass is dark too, and a dark band under it carries the lamps"""
    if not FRONT['on']: return _nose0(M)
    mb = _nose0(M); zt = mt.FLOOR_Z + mt.U_TOP * mt.CA; zb = mt.FLOOR_Z + mt.U_B0 * mt.CA; r = math.radians
    lo, hi = (lambda k: r(26 - 21 * k)), (lambda k: r(45 - 27 * k))
    _patch(mb, M['band'], zt - 0.02, mt.ROOF_Z - 0.004, lambda k: r(12), lambda k: r(90), 0.004, 18, 18)
    _patch(mb, M['paint'], zb - 0.02, mt.ROOF_Z - 0.03, lo, hi, 0.010, 34, 8)
    _patch(mb, M['band'], BELT[0], BELT[1], lambda k: r(12), lambda k: r(90), 0.004, 3, 26)
    return mb
def _lamps(M):
    """three round lamps in the band on each side: white, red, white (the slots as in metrotrain._lamps)"""
    if not FRONT['on']: return _lamps0(M)
    mb = mt.MB(); mb.slot(M['seam']); mb.slot(M['head_on']); mb.slot(M['tail_off']); spots = {}; z = sum(BELT) / 2
    for sy in (-1, 1):
        for i, deg in enumerate((38, 47, 57)):
            a = math.radians(deg); p = _on(a, z, sy, 0.004); n = (_on(a, z, sy, 0.05) - p).normalized()
            mb.cyl(p, p + n * 0.006, 0.050, M['seam'], 24); mb.cyl(p, p + n * 0.012, 0.038, M['tail_off'] if i == 1 else M['head_on'], 24)
        spots[sy] = p + n * 0.02
    return mb, spots
mt._nose, mt._lamps = _nose, _lamps

def _cut_low(T):
    """the metro's couplers and gangway bar hang where a tram has the road: drop everything under the rail head"""
    done = set()
    for ob in mt._kids(T['root']):
        if ob.type != 'MESH' or ob.data.name in done: continue
        done.add(ob.data.name)
        if min((v.co.z for v in ob.data.vertices), default=0) > RAIL_Z + 0.02 or 'bogie' in ob.name: continue
        bm = bmesh.new(); bm.from_mesh(ob.data); kill = [f for f in bm.faces if all(v.co.z < RAIL_Z + 0.065 for v in f.verts) or min(v.co.z for v in f.verts) < RAIL_Z - 0.01]
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(ob.data); bm.free()

def _apart(T):
    """the door frames, the underframe and the floor end in the same plane as the shell beside them, and rounding then picks the colour anew in
    every frame of a moving tram: each part is made 0.8 mm shorter along the track (the door frames 2.4 mm)"""
    for o in T['root'].children_recursive:
        me = o.data if o.type == 'MESH' else None
        if me is None or me.get('apart') or not o.name.startswith(('mtr_doorframe', 'mtr_underframe', 'mtr_floor')): continue
        xs = [v.co.x for v in me.vertices]; c = (min(xs) + max(xs)) / 2; k = 1 - (0.0024 if 'frame' in o.name.replace('underframe', '') else 0.0008) / max(1e-6, max(xs) - min(xs)); me['apart'] = 1
        for v in me.vertices: v.co.x = c + (v.co.x - c) * k
def style_of(livery=None, **style):
    st = dict(DAY)
    if livery:
        a, b = _lv.TRAMS[livery]; st.update(body=a, stripe=a, band=b, door=b)
    st.update(style); return st
def build_tram(name, origin=(0, 0, 0), livery=None, cars=3, marker=None, front=None, **style):
    """marker = a colour: a small plain tag beside the top of every door, so the doors can be found from afar
    front = 'frame': posts in the body colour round a dark windscreen, a dark band with round lamps (None = the plain front)"""
    FRONT['on'] = front == 'frame'
    T = mt.build_train(name, cars, Vector(origin), **style_of(livery, **style)); _cut_low(T); _apart(T)
    T['len'] = (cars - 1) * CAR_PITCH + CAR_L + 2 * (mt.NOSE_D - 0.30); T['mid'] = -(cars - 1) * CAR_PITCH / 2      # its middle, along x from the root
    if marker:
        mb = mt.MB(); m = mt._pbr('tram_marker', _rgb(marker), 0.4, coat=0.3)
        for dx in DOORS_X:
            for s in (-1, 1): mb.box((dx + 1.40, s * (mt.HW - 0.05), 1.76), (dx + 1.54, s * (mt.HW + 0.006), 2.02), m)
        me = mb.make('tram_marker').data; bpy.data.objects.remove(bpy.data.objects['tram_marker'])
        for c in [o for o in T['root'].children_recursive if o.type == 'EMPTY' and o.name.startswith('mtr_car')]: q = bpy.data.objects.new('tram_marker', me); bpy.context.scene.collection.objects.link(q); q.parent = c
    T['tram'] = 1; return T
def _rgb(h): return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
def face_other_way(T): T['root'].rotation_euler.z = math.pi; T['flip'] = -1
def pose_train(T, x, door=0.0): mt.pose_train(T, x, door)
def build_carriage(IO, livery=None, marker=None, front=None, **style):
    """the inside: metrotrain's cut-open carriage without the tunnel (the day outside shows in the windows)"""
    C = mt.build_carriage(IO, **style_of(livery, **style))
    for ob in mt._kids(C['root']):
        if ob.name.startswith(('mtc_tunnel', 'mtc_tl')): ob.hide_render = True; ob.hide_viewport = True
    return C

def track(x0, x1, y, z=0.0, slab='#8f8c86'):
    """grooved rails in a paved track bed, flush with the street: z = the rail head"""
    mb = mt.MB(); S = mt._pbr('tram_rail', (0.55, 0.55, 0.56), 0.28, 1.0); G = mt._pbr('tram_groove', (0.02, 0.02, 0.02), 0.8)
    for s in (-1, 1):
        yc = y + s * TRACK_GAUGE / 2
        mb.box((x0, yc - 0.028, z - 0.05), (x1, yc + 0.028, z + 0.003), S); mb.box((x0, yc - s * 0.066 - 0.02, z - 0.05), (x1, yc - s * 0.066 + 0.02, z + 0.0015), G)
        mb.box((x0, yc - s * 0.092 - 0.006, z - 0.05), (x1, yc - s * 0.092 + 0.006, z + 0.003), S)
    return mb.make('tram_track_floor')
