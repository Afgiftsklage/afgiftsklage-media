# reels/01-kender-du-det-3d/shots.py: Reel 1 "Kender du det?" in 3D (case 26-0169, late app check-in).
# The story: interior cutaway, the crowd of 216, the timeline, the 15 camera shots and pose(t).
# Shared parts (street, bus, pawns, render settings, command line) come from pipeline3d/blender/kit.py.
#   blender -b --python reels/01-kender-du-det-3d/shots.py -- still 50 16 3.2 10.5
#   blender -b --python reels/01-kender-du-det-3d/shots.py -- anim 100 16 all
#   blender -b --python reels/01-kender-du-det-3d/shots.py -- track
# (or the same with `python3` when Blender is installed as the bpy module, see pipeline3d/setup-cloud.sh)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline3d', 'blender'))
import kit
from kit import *
kit.configure(dur=37.2, workdir=HERE)
DUR = kit.DUR; NF = kit.NF

# ---------- interior cutaway (far away from the street) ----------
IO = Vector((0, 200, 0))
def build_interior():
    I = {}
    root = empty('Interior', IO); I['root'] = root
    shake = empty('InShake', (0, 0, 0), root); I['shake'] = shake
    box('in_floor', (8.0, 2.4, 0.2), (0, 0, 0.35), M['floor'], shake, bevel=0.05)
    box('in_skirt', (8.05, 2.45, 0.5), (0, 0, 0.05), M['bus'], shake, bevel=0.08)
    box('in_wallF', (8.0, 0.1, 1.15), (0, 1.15, 1.0), M['bus'], shake, bevel=0.03)        # far wall
    box('in_wallF2', (7.8, 0.02, 1.0), (0, 1.09, 1.0), M['inwall'], shake)
    box('in_wallN', (8.0, 0.1, 0.45), (0, -1.15, 0.65), M['bus'], shake, bevel=0.03)       # near wall, cut low
    box('in_front', (0.1, 2.4, 1.4), (3.95, 0, 1.1), M['bus'], shake, bevel=0.03)
    box('in_rear', (0.1, 2.4, 1.15), (-3.95, 0, 1.0), M['bus'], shake, bevel=0.03)
    box('in_dash', (0.6, 1.0, 0.7), (3.5, 0.6, 0.8), M['dark'], shake, bevel=0.05)
    for wx in (2.6, -2.6):
        for wy in (1.1, -1.1): cyl('in_tyre', 0.5, 0.3, (wx, wy, 0.0), M['tyre'], shake, rot=(math.pi / 2, 0, 0))
    seat = box('seat', (0.52, 0.5, 0.42), (0, 0, -60), M['seat'], None, bevel=0.06); back = box('seatb', (0.12, 0.5, 0.7), (0, 0, -60), M['seat'], None, bevel=0.05)
    I['seats'] = []
    for sx in (-3.2, -2.3, -1.4, 0.6, 1.5, 2.4):
        dup(seat, (sx, 0.82, 0.66), shake); dup(back, (sx - 0.3, 0.82, 0.95), shake); I['seats'].append((sx, 0.82))
    for sx in (-3.2, -2.3, 1.2):
        dup(seat, (sx, -0.78, 0.66), shake); dup(back, (sx - 0.3, -0.78, 0.95), shake); I['seats'].append((sx, -0.78))
    for px, py in ((-0.5, 0.05), (2.1, -0.35), (-2.8, -0.2)): cyl('in_pole', 0.035, 2.3, (px, py, 1.6), M['pole'], shake)
    box('in_rail', (6.5, 0.04, 0.04), (-0.3, -0.1, 2.7), M['pole'], shake)
    I['you'] = build_pawn('you_in', M['you'], scarf=True, phone=True); I['you']['root'].parent = shake
    I['red'] = build_pawn('red_in', M['uni']); dress_inspector(I['red']); I['red']['root'].parent = shake
    I['extras'] = []
    for (sx, sy), mm in zip(((-2.3, 0.82), (1.5, 0.82), (2.4, 0.82), (-1.4, 0.82), (-3.2, 0.82)), ('pB', 'pC', 'pD', 'pE', 'pC')):
        e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = shake; pose_pawn(e, (sx + 0.02, sy, 0.86)); I['extras'].append(e)
    light('in_key', 'AREA', (0, -0.2, 4.2), 520 * K['key'], (1.0, 0.86, 0.66), root, size=6, size_y=2.2, shape='RECTANGLE')
    aim(light('in_fill', 'AREA', (3, -6, 3), 160, (0.45, 0.6, 1.0), root, size=5, shadow=False), (0, 0, 1))
    I['sweep'] = [light('in_sweep%d' % i, 'POINT', (0, -3.2, 4.5), 900, (1.0, 0.74, 0.4), root, shadow=True, shadow_soft_size=0.3) for i in range(2)]
    # road under the cutaway with dashes sliding by
    box('in_road', (80, 16, 0.2), (0, 0, -0.62), M['road'], root)
    I['dashes'] = [box('in_dash%d' % i, (2.2, 0.16, 0.02), (0, -2.6, -0.5), M['dash'], root) for i in range(8)]
    # the fine slip
    bpy.ops.mesh.primitive_plane_add(size=1); sl = bpy.context.object; sl.name = 'slip'
    for v in sl.data.vertices: v.co = Vector((v.co.x * 1.0, v.co.y * 1.42, 0))
    sl.data.materials.append(M['paper']); I['slip'] = sl
    md = sl.modifiers.new('solid', 'SOLIDIFY'); md.thickness = 0.012
    return I

# ---------- crowd of 216 (also far away) ----------
CO = Vector((0, -200, 0)); COLS, ROWS, SP = 12, 18, 1.12
YOU_CR = (6, 1); GREEN = (8, 8)
def cpos(i, j): return Vector((CO.x + (i - (COLS - 1) / 2) * SP, CO.y + j * SP, 0))
def build_crowd():
    C = {}
    box('cr_floor', (160, 160, 0.2), (CO.x, CO.y + 30, -0.1), M['crowdfloor'])
    cyl('tk_body', 0.34, 0.98, (0, 0, 0.49), M['token'], r2=0.15, verts=20); b = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=9, radius=0.245); hd = bpy.context.object; smooth(hd); hd.data.materials.append(M['token']); hd.location = (0, 0, 1.16)
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); hd.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.join()
    for v in b.data.vertices: v.co.z += 0.49
    b.location = (0, 0, -80)
    C['tok'] = {}
    for i in range(COLS):
        for j in range(ROWS):
            p = cpos(i, j); o = dup(b, (p.x + random.uniform(-0.1, 0.1), p.y + random.uniform(-0.1, 0.1), 0), rot=(0, 0, random.random() * 6.28))
            o.color = (0.08, 0.1, 0.15, 0.0); C['tok'][(i, j)] = o
    y = C['tok'][YOU_CR]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.07, major_segments=24, minor_segments=8); t = bpy.context.object; smooth(t); t.data.materials.append(M['scarf']); t.parent = y; t.location = (0, 0, 0.9)
    others = [k for k in C['tok'] if k not in (YOU_CR, GREEN)]
    lit = random.sample(others, 61) + [YOU_CR, GREEN]
    # lighting order: a wave from the front-left corner
    org = cpos(0, 0)
    def dist(k): p = cpos(*k); return (p - org).length + random.uniform(-1.2, 1.2)
    order = sorted(lit, key=dist); order.remove(YOU_CR); order.insert(0, YOU_CR)
    C['lit_t'] = {k: 18.62 + 3.1 * (n / (len(order) - 1)) ** 0.9 for n, k in enumerate(order)}
    light('cr_top', 'AREA', (CO.x, CO.y + 9, 14), 2600, (0.5, 0.65, 1.0), size=26, shadow=True)
    aim(light('cr_rim', 'SPOT', (CO.x - 12, CO.y + 28, 9), 30000, (1.0, 0.72, 0.4), spot_size=1.3, spot_blend=0.8), (CO.x, CO.y + 9, 0))
    return C

DIM = (0.08, 0.1, 0.15, 0.0); LIT = (1.0, 0.66, 0.06, 1.0); HELD = (0.5, 0.12, 0.08, 0.28); GRNC = (0.12, 0.95, 0.42, 1.5)
def mix4(a, b, u): return tuple(lerp(a[i], b[i], u) for i in range(4))
def pose_crowd(C, t):
    for k, o in C['tok'].items():
        tl = C['lit_t'].get(k)
        col = DIM; z = 0.0; s = 1.0
        if tl is not None:
            u = rm(t, tl, tl + 0.22)
            col = mix4(DIM, LIT, eo(u)); z = hop(rm(t, tl, tl + 0.38), 0.32)
            if u > 0 and u < 1: col = (col[0], col[1], col[2], col[3] + 1.6 * math.sin(u * math.pi))
            if t >= 24.12:
                v = eo(rm(t, 24.12, 24.6))
                if k == GREEN:
                    col = mix4(LIT, GRNC, v); z = hop(rm(t, 24.15, 24.7), 0.9) + 0.25 * eo(rm(t, 24.7, 25.2)); s = 1 + 0.25 * v
                else:
                    col = mix4(LIT, HELD, v)
        o.color = col; o.location.z = z; o.scale = (s, s, s)

# ---------- timeline ----------
T_STOP1, T_GO1 = 4.1, 8.85
T_TAP1, T_OK1 = 2.9, 11.85
T_A3 = 25.7
T_TAP3, T_OK3, T_STOP3, T_GO3 = 27.75, 31.0, 32.25, 34.3
def bus_x(t):
    """position of the bus (x of its centre; the front door is at x+2.85) and distance rolled"""
    if t < T_A3 - 0.01:
        if t <= T_STOP1: return -84 * (1 - t / T_STOP1) ** 2.4
        if t <= T_GO1: return 0.0
        dt = t - T_GO1; a = 6.0; tv = 2.0
        return 0.5 * a * dt * dt if dt < tv else 0.5 * a * tv * tv + a * tv * (dt - tv)
    if t <= 27.4: return -95.0
    if t <= T_STOP3: return -95 * (1 - (t - 27.4) / (T_STOP3 - 27.4)) ** 2.4
    if t <= T_GO3: return 0.0
    dt = t - T_GO3; return 0.5 * 5.5 * dt * dt
def settle(t, t0):
    """suspension: nose dips while braking, bounces back after the stop"""
    dip = 0.022 * rm(t, t0 - 1.3, t0 - 0.15) * (1 - rm(t, t0 - 0.05, t0 + 0.02))
    after = t - t0
    b = -0.02 * math.exp(-after * 4.5) * math.cos(after * 13) if after > 0 else 0.0
    return dip + b
def door_open(t, t_open, t_close): return eio(rm(t, t_open, t_open + 0.6)) * (1 - eio(rm(t, t_close, t_close + 0.5)))

SHOTS = [('s01', 0.0, 1.45), ('s02', 1.45, 4.0), ('s03', 4.0, 5.3), ('s04', 5.3, 7.4), ('s05', 7.4, 9.5), ('s06', 9.5, 12.35),
         ('s07', 12.35, 13.7), ('s08', 13.7, 16.7), ('s09', 16.7, 18.5), ('s10', 18.5, 24.1), ('s11', 24.1, 25.7),
         ('s12', 25.7, 27.4), ('s13', 27.4, 31.9), ('s14', 31.9, 32.9), ('s15', 32.9, DUR)]
def shot_at(t): return kit.shot_at(SHOTS, t)

def camera(t):
    """returns loc, target, lens, fstop, focus point"""
    sid, a, b = shot_at(t); u = rm(t, a, b); bx = bus_x(t)
    you = Vector((STOP.x, STOP.y, 1.2)); ph_door = Vector((STOP.x, STOP.y + 0.55, 1.12))
    if sid == 's01':
        return lerp3((5.5, -8.5, 2.05), (4.9, -7.85, 1.8), eo(u)), lerp3((2.0, -3.8, 1.5), (2.3, -4.0, 1.35), eo(u)), 35, 1.6, you
    if sid == 's02':
        return lerp3((5.3, -5.75, 1.85), (5.0, -5.4, 1.75), u), lerp3((-7, -1.8, 1.7), (-3.5, -1.8, 1.6), eio(u)), 30, 1.8, Vector((1.0, -2.5, 1.2))
    if sid == 's03':
        return lerp3((6.6, -9.6, 2.5), (6.1, -8.8, 2.3), eo(u)), (2.4, -2.2, 1.75), 40, 1.6, Vector((2.85, -3.0, 1.2))
    if sid in ('s04', 's13'):
        return lerp3((2.87, -4.7, 1.74), (2.85, -4.45, 1.72), eio(u)), lerp3((2.85, -3.2, 1.09), (2.85, -3.2, 1.0), eio(u)), 21, 1.4, Vector((STOP.x, STOP.y + 0.55, 1.15))
    if sid == 's05':
        return lerp3((7.6, -10.6, 3.0), (7.9, -10.2, 2.8), u), (2.6 + bx * 0.75, -2.4, 1.6), 38, 2.0, Vector((2.85 + bx, -2.9, 1.3))
    if sid == 's06':
        return lerp3((bx + 8.6, -8.4, 2.0), (bx + 7.0, -7.4, 1.8), u), (bx + 0.4, -1.3, 1.75), 30, 1.6, Vector((bx + 2.0, -3.0, 1.5))
    if sid == 's07':
        return tuple(IO + Vector(lerp3((5.6, -6.8, 5.4), (4.9, -6.0, 4.9), eo(u)))), tuple(IO + Vector((-0.2, 0.1, 1.0))), 50, 1.8, IO + Vector((0.0, 0, 1.2))
    if sid == 's08':
        return tuple(IO + Vector(lerp3((4.9, -6.0, 4.9), (3.9, -5.0, 3.6), eio(rm(t, a, a + 1.2))))), tuple(IO + Vector((0.0, 0.0, 1.2))), 45, 2.8, IO + Vector((0.0, 0, 1.2))
    yc = cpos(*YOU_CR); gc = cpos(*GREEN)
    if sid == 's09':
        e = eio(u)
        return lerp3((yc.x + 1.3, yc.y - 3.2, 1.7), (CO.x + 2.0, CO.y - 12.0, 11.5), e), lerp3((yc.x, yc.y, 1.0), (CO.x, CO.y + 8.2, 0.0), e), lerp(40, 26, e), 2.0, Vector(lerp3((yc.x, yc.y, 1.0), (CO.x, CO.y + 6, 0.5), e))
    if sid == 's10':
        return lerp3((CO.x + 2.0, CO.y - 12.0, 11.5), (CO.x - 2.2, CO.y - 10.5, 10.4), u), (CO.x, CO.y + 8.2, 0.0), 26, 2.4, Vector((CO.x, CO.y + 6, 0.5))
    if sid == 's11':
        e = eo(u)
        return lerp3((CO.x - 2.2, CO.y - 10.5, 10.4), (gc.x + 2.6, gc.y - 6.5, 4.6), e), lerp3((CO.x, CO.y + 8.2, 0.0), (gc.x, gc.y, 1.0), e), lerp(26, 42, e), 1.6, Vector(lerp3((CO.x, CO.y + 6, 0.5), (gc.x, gc.y, 1.0), e))
    if sid == 's12':
        return lerp3((9.6, -13.6, 6.0), (8.6, -12.4, 5.2), eo(u)), (1.2, -3.0, 1.5), 42, 1.4, you
    if sid == 's14':
        return lerp3((6.6, -9.6, 2.5), (6.2, -9.0, 2.35), eo(u)), (2.4, -2.2, 1.75), 40, 1.6, Vector((2.85, -3.0, 1.2))
    e = eio(rm(t, 33.2, DUR))
    return lerp3((6.2, -9.0, 2.35), (8.5, -14.5, 7.0), e), lerp3((2.4, -2.2, 1.75), (6.0 + min(bx, 30) * 0.5, -2.0, 1.8), e), lerp(40, 36, e), 1.8, Vector((2.85 + min(bx, 20), -2.6, 1.3))

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid, a, b = shot_at(t)
    bus, you, pB, pC = S['bus'], S['you'], S['pB'], S['pC']
    act3 = t >= T_A3 - 0.01
    # ----- bus
    bx = bus_x(t)
    if not act3:
        d = door_open(t, 4.25, 8.35); st = settle(t, T_STOP1)
    else:
        d = door_open(t, 32.4, 33.85); st = settle(t, T_STOP3)
    lean = 0.0
    if not act3 and t > T_GO1: lean = -0.012 * rm(t, T_GO1, T_GO1 + 0.5) * (1 - rm(t, T_GO1 + 1.6, T_GO1 + 2.4))
    if act3 and t > T_GO3: lean = -0.012 * rm(t, T_GO3, T_GO3 + 0.5)
    pose_bus(bus, bx, bx, pitch=st + lean, dz=-abs(st) * 0.6, door=d)
    # ----- you (street)
    FACE_BUS = math.radians(165); FACE_DOOR = math.radians(90)
    def you_street(t, tap, ok, stop, hop0):
        face = FACE_DOOR if act3 else FACE_BUS + (FACE_DOOR - FACE_BUS) * eio(rm(t, stop - 0.5, stop + 0.2))
        loc = Vector(STOP); bob = 0.0; tilt = 0.0; vis = 1.0; sq = 0.0
        bob += 0.015 * math.sin(t * 2.2)
        tilt += 0.16 * math.sin(rm(t, tap - 0.12, tap + 0.3) * math.pi)       # nod on the tap
        if ok is not None and t >= ok and ok < hop0: bob += hop(rm(t, ok + 0.05, ok + 0.4), 0.28)   # happy hop
        h1 = rm(t, hop0, hop0 + 0.36); h2 = rm(t, hop0 + 0.38, hop0 + 0.78)
        loc.y += 0.85 * eio(h1) + 0.95 * eio(h2); loc.z += 0.2 * eio(h2)
        bob += hop(h1, 0.34) + hop(h2, 0.38)
        vis = 1 - rm(t, hop0 + 0.66, hop0 + 0.8)
        sq = 0.1 * math.sin(rm(t, hop0 - 0.12, hop0) * math.pi)
        return loc, face, bob, tilt, vis, sq
    if not act3:
        loc, face, bob, tilt, vis, sq = you_street(t, T_TAP1, None, T_STOP1, 7.55)
        state = 'idle' if t < T_TAP1 else ('wait' if t < T_OK1 else 'ok')
    else:
        loc, face, bob, tilt, vis, sq = you_street(t, T_TAP3, T_OK3, T_STOP3, 33.0)
        state = 'idle' if t < T_TAP3 else ('wait' if t < T_OK3 else 'ok')
        vis *= eb(rm(t, T_A3, T_A3 + 0.35)) if t < T_A3 + 0.35 else 1.0
    pose_pawn(you, loc, face, bob, tilt, vis, sq); pose_phone(you, state, t)
    pov = sid in ('s04', 's13'); povbob = bob if pov else 0.0
    for o_ in you['mesh']: o_.scale = (0.0001, 0.0001, 0.0001) if pov else (1, 1, 1)
    for o_, s_ in S['ntrees']: o_.scale = (0.0001, 0.0001, 0.0001) if sid == 's06' else s_
    if pov: c_ = you['screen'].color; you['screen'].color = (c_[0], c_[1], c_[2], c_[3] * 0.25)
    hd = 5.75 if not act3 else 33.35
    g1 = rm(t, hd, hd + 0.4); g2 = rm(t, hd + 0.42, hd + 0.85)
    dl_ = Vector((4.05, -3.85, 0.15)); dl_.x += -0.85 * eio(g1) - 0.35 * eio(g2); dl_.y += 0.6 * eio(g1) + 1.05 * eio(g2); dl_.z += 0.2 * eio(g2)
    dvis = (1 - rm(t, hd + 0.7, hd + 0.85)) if (not act3 or t >= T_A3) else 0.0
    if not act3 and t > hd + 0.85: dvis = 0.0
    if act3 and t < T_A3 + 0.5: dvis *= eb(rm(t, T_A3 + 0.15, T_A3 + 0.5))
    pose_pawn(S['pD'], dl_, math.radians(90) + 0.9 * (1 - eio(g1)), hop(g1, 0.3) + hop(g2, 0.34) + 0.012 * math.sin(t * 2.3 + 4), 0, dvis)
    # ----- extras on the street
    pose_pawn(pB, (-3.4, -6.2, 0.15), math.radians(80), 0.012 * math.sin(t * 1.7 + 1))
    hc = 5.5 if not act3 else 33.05
    h1 = rm(t, hc, hc + 0.4); h2 = rm(t, hc + 0.42, hc + 0.85)
    cl = Vector((-0.5, -4.45, 0.15)); cl.y += 0.9 * eio(h1) + 1.0 * eio(h2); cl.z += 0.2 * eio(h2)
    cvis = (1 - rm(t, hc + 0.7, hc + 0.85)) if (not act3 or t >= T_A3) else 0.0
    if not act3 and t > hc + 0.85: cvis = 0.0
    pose_pawn(pC, cl, math.radians(90), hop(h1, 0.3) + hop(h2, 0.34) + 0.012 * math.sin(t * 2 + 2), 0, cvis)
    # ----- interior
    I = S['in']
    I['shake'].location = (0, 0, 0.012 * math.sin(t * 31) + 0.008 * math.sin(t * 47 + 1))
    I['shake'].rotation_euler = (0.004 * math.sin(t * 9), 0, 0)
    pose_pawn(I['you'], (0.6, -0.32, 0.45), math.pi, 0.01 * math.sin(t * 6), 0.1 * math.sin(rm(t, 13.2, 13.9) * math.pi)); pose_phone(I['you'], 'ok', t)
    rx = lerp(-3.2, -0.55, eio(rm(t, 12.05, 13.45)))
    pose_pawn(I['red'], (rx, -0.32, 0.45), 0.0, hop((rm(t, 12.05, 13.45) * 4) % 1.0, 0.07) if t < 13.45 else 0.0, -0.12 * math.sin(rm(t, 13.45, 14.1) * math.pi))
    for i, lg in enumerate(I['sweep']):
        ph = ((t * 0.55 + i * 0.5) % 1.0); lg.location = (lerp(14, -14, ph), -3.4, 4.6); lg.data.energy = 1500 * math.sin(ph * math.pi)
    for i, dd in enumerate(I['dashes']): dd.location.x = 20 - ((t * 11 + i * 5.5) % 44)
    # slip: from the red pawn towards the camera, ends square in front of the lens
    sl = I['slip']; cam = S['cam']
    cl_, tg, lens, fs, fp = camera(t)
    cm = Matrix.Translation(Vector(cl_)) @ (Vector(tg) - Vector(cl_)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    us = rm(t, 13.75, 14.75)
    if sid == 's08' and us > 0:
        e = eo(us)
        start = Matrix.Translation(IO + Vector((-0.45, -0.5, 1.5))) @ Euler((math.radians(70), 0, math.radians(40))).to_matrix().to_4x4()
        end = cm @ Matrix.Translation(Vector((0.0, -0.1, -3.4))) @ Euler((math.radians(-4), math.radians(7), math.radians(-3.5))).to_matrix().to_4x4()
        drift = Euler((0.012 * math.sin(t * 1.9), 0.02 * math.sin(t * 1.4 + 1), 0.008 * math.sin(t * 1.1))).to_matrix().to_4x4()
        mw = start.lerp(end, e) @ Euler((0, 0, (1 - e) * 5.5)).to_matrix().to_4x4() @ drift
        sc_ = lerp(0.08, 1.0, eo(rm(us, 0, 0.7)))
        sl.matrix_world = mw @ Matrix.Scale(sc_, 4)
    else:
        sl.matrix_world = Matrix.Translation(IO + Vector((0, 0, -30))) @ Matrix.Scale(0.001, 4)
    # ----- crowd
    pose_crowd(S['crowd'], t)
    # ----- camera
    loc = Vector(cl_); loc += Vector((noise(t, 1, 0.035), noise(t, 2, 0.035), noise(t, 3, 0.025)))
    tgv = Vector(tg) + Vector((noise(t, 4, 0.03), noise(t, 5, 0.03), noise(t, 6, 0.02)))
    loc.z += 0.7 * povbob; tgv.z += 0.7 * povbob
    cam.location = loc; cam.rotation_euler = (tgv - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens; cam.data.dof.aperture_fstop = fs; cam.data.dof.focus_distance = max(0.3, (Vector(fp) - loc).length)


def build_scene(mblur=True):
    build_base(mblur)
    S['bus'] = build_bus('Bus')
    S['you'] = build_pawn('you', M['you'], scarf=True, phone=True)
    S['pB'] = build_pawn('pB', M['pB']); S['pC'] = build_pawn('pC', M['pC']); S['pD'] = build_pawn('pD', M['pD'])
    S['in'] = build_interior()
    S['crowd'] = build_crowd()

def points():
    """the things the Remotion overlay pins text and the app screen to"""
    you, I, C = S['you'], S['in'], S['crowd']
    mw = you['screen'].matrix_world
    P = {'phone': mw @ Vector((-0.007, 0, 0))}
    for i, (yy, zz) in enumerate(((0.165, 0.31), (-0.165, 0.31), (-0.165, -0.31), (0.165, -0.31))): P['ps%d' % i] = mw @ Vector((-0.007, yy, zz))
    P['you_head'] = you['head'].matrix_world.translation
    br = S['bus']['body'].matrix_world
    P['door'] = br @ Vector((2.85, -1.3, 1.6)); P['bus_front'] = br @ Vector((3.6, -1.2, 3.0))
    sm = I['slip'].matrix_world
    for i, (xx, yy) in enumerate(((-0.5, 0.71), (0.5, 0.71), (0.5, -0.71), (-0.5, -0.71))): P['slip%d' % i] = sm @ Vector((xx, yy, 0.007))
    P['in_you'] = I['you']['head'].matrix_world.translation; P['in_red'] = I['red']['head'].matrix_world.translation
    P['green'] = C['tok'][GREEN].matrix_world @ Vector((0, 0, 1.2)); P['cr_you'] = C['tok'][YOU_CR].matrix_world @ Vector((0, 0, 1.2))
    return P

run(build_scene, pose, SHOTS, points, track_extra=lambda: {'lit_t': sorted(S['crowd']['lit_t'].values())})
