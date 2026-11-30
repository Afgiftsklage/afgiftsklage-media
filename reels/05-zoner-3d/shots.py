# reels/05-zoner-3d/shots.py: Reel 5 "For få zoner" in 3D (case 25-0063, Movia, 1.000 kr., upheld).
# Pendlerkort valid in zones 1, 2, 32 and 42; you board at a stop in zone 33. Direction: BRIEF.md. Facts: ../REMAKE-PLAN.md section 7.
# Times are mirrored in remotion/src/timeline.ts.
#   blender -b --python reels/05-zoner-3d/shots.py -- still 50 16 1.5 3.6 7.0 10.0 15.5 18.0 21.0 23.5 27.5 31.0 34.6 37.0
#   blender -b --python reels/05-zoner-3d/shots.py -- anim 100 16 all
#   blender -b --python reels/05-zoner-3d/shots.py -- track
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline3d', 'blender'))
import kit
from kit import *
kit.configure(dur=39.0, workdir=HERE, seed=5)
DUR = kit.DUR; NF = kit.NF

# ---------- timeline ----------
T_SLIP0, T_SLIPL0 = 2.55, 3.5
T_STOP, T_DOORS, T_BOARD = 8.6, 8.75, 9.6
Z_ON = {'1': 12.96, '2': 13.58, '32': 14.2, '42': 15.18}   # the voice names each zone
T_33RED = 15.6
T_SLIP1, T_SLIPL1 = 19.85, 20.75
T_TK0 = 25.4
T_A2, T_STOP2, T_DOORS2, T_BOARD2, T_GO2 = 29.04, 34.3, 34.45, 35.0, 36.6
SHOTS = [('s01', 0.0, 2.5), ('s02', 2.5, 4.5), ('s03', 4.5, 9.1), ('s04', 9.1, 11.6), ('s05', 11.6, 16.5), ('s06', 16.5, 19.7),
         ('s07', 19.7, 21.8), ('s08', 21.8, 25.3), ('s09', 25.3, 29.04), ('s10', 29.04, 35.4), ('s11', 35.4, DUR)]
def shot_at(t): return kit.shot_at(SHOTS, t)

# ---------- interior cutaway (slip and the complaint) ----------
IO = Vector((0, 200, 0))
def build_interior():
    I = {}
    root = empty('Interior', IO); I['root'] = root
    shake = empty('InShake', (0, 0, 0), root); I['shake'] = shake
    box('in_floor', (8.0, 2.4, 0.2), (0, 0, 0.35), M['floor'], shake, bevel=0.05)
    box('in_skirt', (8.05, 2.45, 0.5), (0, 0, 0.05), M['bus'], shake, bevel=0.08)
    box('in_wallF', (8.0, 0.1, 1.15), (0, 1.15, 1.0), M['bus'], shake, bevel=0.03)
    box('in_wallF2', (7.8, 0.02, 1.0), (0, 1.09, 1.0), M['inwall'], shake)
    box('in_wallN', (8.0, 0.1, 0.45), (0, -1.15, 0.65), M['bus'], shake, bevel=0.03)
    box('in_front', (0.1, 2.4, 1.4), (3.95, 0, 1.1), M['bus'], shake, bevel=0.03)
    box('in_rear', (0.1, 2.4, 1.15), (-3.95, 0, 1.0), M['bus'], shake, bevel=0.03)
    for wx in (2.6, -2.6):
        for wy in (1.1, -1.1): cyl('in_tyre', 0.5, 0.3, (wx, wy, 0.0), M['tyre'], shake, rot=(math.pi / 2, 0, 0))
    seat = box('seat', (0.52, 0.5, 0.42), (0, 0, -60), M['seat'], None, bevel=0.06); back = box('seatb', (0.12, 0.5, 0.7), (0, 0, -60), M['seat'], None, bevel=0.05)
    for sx in (-3.2, -2.3, -1.4, 0.6, 1.5, 2.4):
        dup(seat, (sx, 0.82, 0.66), shake); dup(back, (sx - 0.3, 0.82, 0.95), shake)
    for px, py in ((-0.5, 0.05), (2.1, -0.35), (-2.8, -0.2)): cyl('in_pole', 0.035, 2.3, (px, py, 1.6), M['pole'], shake)
    box('in_rail', (6.5, 0.04, 0.04), (-0.3, -0.1, 2.7), M['pole'], shake)
    I['you'] = build_pawn('you_in', M['you'], scarf=True, phone=True); I['you']['root'].parent = shake
    I['red'] = build_pawn('red_in', M['uni']); dress_inspector(I['red']); I['red']['root'].parent = shake
    for (sx, sy), mm in zip(((-2.3, 0.82), (1.5, 0.82), (-3.2, 0.82)), ('pB', 'pC', 'pE')):
        e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = shake; pose_pawn(e, (sx + 0.02, sy, 0.86))
    light('in_key', 'AREA', (0, -0.2, 4.2), 520 * K['key'], (1.0, 0.86, 0.66), root, size=6, size_y=2.2, shape='RECTANGLE')
    aim(light('in_fill', 'AREA', (3, -6, 3), 160, (0.45, 0.6, 1.0), root, size=5, shadow=False), (0, 0, 1))
    I['sweep'] = [light('in_sweep%d' % i, 'POINT', (0, -3.2, 4.5), 900, (1.0, 0.74, 0.4), root, shadow=True, shadow_soft_size=0.3) for i in range(2)]
    box('in_road', (80, 16, 0.2), (0, 0, -0.62), M['road'], root)
    I['dashes'] = [box('in_dash%d' % i, (2.2, 0.16, 0.02), (0, -2.6, -0.5), M['dash'], root) for i in range(8)]
    bpy.ops.mesh.primitive_plane_add(size=1); sl = bpy.context.object; sl.name = 'slip'
    for v in sl.data.vertices: v.co = Vector((v.co.x * 1.0, v.co.y * 1.42, 0))
    sl.data.materials.append(M['paper']); I['slip'] = sl
    md = sl.modifiers.new('solid', 'SOLIDIFY'); md.thickness = 0.012
    return I

# ---------- the zone map (far away): five hexagonal tiles, you on 33 ----------
ZM = Vector((0, -200, 0)); HR = 1.55
ZONES = {'33': (0.0, 0.0), '1': (0.0, 2.72), '2': (2.36, 1.36), '32': (-2.36, 1.36), '42': (-2.36, -1.36)}
def build_map():
    Z = {}
    box('zm_floor', (80, 80, 0.2), (ZM.x, ZM.y + 10, -0.12), M['crowdfloor'])
    box('zm_back', (80, 0.4, 30), (ZM.x, ZM.y + 16, 14), M['crowdfloor'])
    Z['tile'] = {}
    for k, (x, y) in ZONES.items():
        o = cyl('zm_' + k, HR, 0.22, (ZM.x + x, ZM.y + y, 0.11), M['token'], verts=6)
        o.rotation_euler = (0, 0, math.radians(30)); o.scale = (0.94, 0.94, 1); o.color = (0.08, 0.1, 0.15, 0.0)
        md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.05; md.segments = 2
        Z['tile'][k] = o
    Z['you'] = build_pawn('you_map', M['you'], scarf=True, phone=True, h=0.85)
    light('zm_top', 'AREA', (ZM.x, ZM.y + 0.5, 10), 900, (0.5, 0.65, 1.0), size=10, shadow=True)
    aim(light('zm_rim', 'SPOT', (ZM.x - 6, ZM.y + 9, 6), 9000, (1.0, 0.72, 0.4), spot_size=1.2, spot_blend=0.8), (ZM.x, ZM.y + 1, 0))
    aim(light('zm_you', 'SPOT', (ZM.x + 1.5, ZM.y - 4, 5), 900, (0.9, 0.95, 1.0), spot_size=0.5, spot_blend=0.9), (ZM.x, ZM.y, 0.8))
    return Z
DIM = (0.08, 0.1, 0.15, 0.0); AMB = (1.0, 0.66, 0.06, 1.0); REDC = (1.0, 0.1, 0.06, 0.55); AMBT = (1.0, 0.6, 0.06, 0.42); LOSE = (0.55, 0.1, 0.07, 0.35)
def mix4(a, b, u): return tuple(lerp(a[i], b[i], u) for i in range(4))
def pose_map(Z, t, sid):
    hook = t < 2.5
    for k, o in Z['tile'].items():
        if k == '33':
            if hook: v = eo(rm(t, 1.0, 1.3)) * (0.6 + 0.4 * math.sin(t * 9) ** 2)
            else: v = eo(rm(t, T_33RED, T_33RED + 0.3)) * (0.6 + 0.4 * math.sin(t * 9) ** 2) if t < 21.8 else 0.55
            o.color = mix4(DIM, REDC, v)
        else:
            ton = (0.36 + 0.12 * list(ZONES).index(k)) if hook else Z_ON[k]
            u = rm(t, ton, ton + 0.2); o.color = mix4(DIM, AMBT, eo(u))
            o.location.z = 0.11 + 0.12 * hop(rm(t, ton, ton + 0.4), 1.0)
    pose_pawn(Z['you'], (ZM.x, ZM.y, 0.22), math.radians(-90), 0.01 * math.sin(t * 2.3)); pose_phone(Z['you'], 'ok', t)

# ---------- 14 figures, none won ----------
CO = Vector((0, -400, 0)); COLS, ROWS, SP = 5, 3, 1.15
def cpos(i, j): return Vector((CO.x + (i - (COLS - 1) / 2) * SP, CO.y + j * SP, 0))
def build_crowd():
    C = {}
    box('cr_floor', (60, 60, 0.2), (CO.x, CO.y + 10, -0.1), M['crowdfloor'])
    box('cr_back', (60, 0.4, 30), (CO.x, CO.y + 14, 14), M['crowdfloor'])
    cyl('tk_body', 0.34, 0.98, (0, 0, 0.49), M['token'], r2=0.15, verts=24); b = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.245); hd = bpy.context.object; smooth(hd); hd.data.materials.append(M['token']); hd.location = (0, 0, 1.16)
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); hd.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.join()
    for v in b.data.vertices: v.co.z += 0.49
    b.location = (0, 0, -80)
    keys = [(i, j) for j in range(ROWS) for i in range(COLS)][:14]
    C['tok'] = {k: dup(b, tuple(cpos(*k) + Vector((random.uniform(-0.07, 0.07), random.uniform(-0.07, 0.07), 0))), rot=(0, 0, random.random() * 6.28)) for k in keys}
    order = sorted(keys, key=lambda k: (cpos(*k) - cpos(0, 0)).length + random.uniform(-0.5, 0.5))
    C['lit_t'] = {k: T_TK0 + 0.45 * (n / 13) for n, k in enumerate(order)}
    light('cr_top', 'AREA', (CO.x, CO.y + 2, 10), 1100, (0.5, 0.65, 1.0), size=12, shadow=True)
    aim(light('cr_rim', 'SPOT', (CO.x - 6, CO.y + 10, 6), 11000, (1.0, 0.72, 0.4), spot_size=1.2, spot_blend=0.8), (CO.x, CO.y + 1.2, 0))
    return C
def pose_crowd(C, t):
    for k, o in C['tok'].items():
        tl = C['lit_t'][k]; u = rm(t, tl, tl + 0.2)
        col = mix4(DIM, AMB, eo(u)); z = hop(rm(t, tl, tl + 0.34), 0.28)
        if t >= 27.88: col = mix4(AMB, LOSE, eo(rm(t, 27.88 + 0.02 * k[0], 27.88 + 0.02 * k[0] + 0.35)))
        o.color = col; o.location.z = z

# ---------- the street ----------
def bus_x(t):
    if t < T_A2:
        if t < 4.5: return -200.0
        if t <= T_STOP: return -84 * (1 - (t - 4.5) / (T_STOP - 4.5)) ** 2.4
        return 0.0
    if t <= 30.5: return -95.0
    if t <= T_STOP2: return -95 * (1 - (t - 30.5) / (T_STOP2 - 30.5)) ** 2.4
    if t <= T_GO2: return 0.0
    dt = t - T_GO2; return 0.5 * 5.0 * dt * dt
def settle(t, t0):
    dip = 0.022 * rm(t, t0 - 1.3, t0 - 0.15) * (1 - rm(t, t0 - 0.05, t0 + 0.02))
    after = t - t0
    return dip + (-0.02 * math.exp(-after * 4.5) * math.cos(after * 13) if after > 0 else 0.0)

# ---------- cameras: loc, target, lens, f-stop, focus, shake ----------
def camera(t):
    sid, a, b = shot_at(t); u = rm(t, a, b); bx = bus_x(t)
    you = Vector((STOP.x, STOP.y, 1.2)); zc = ZM + Vector((-0.45, 0.75, 0.3))
    if sid == 's01':     # the map, from the front, low
        return tuple(ZM + Vector(lerp3((0.6, -9.6, 6.4), (0.3, -8.9, 6.0), eo(u)))), tuple(zc), 24, 3.2, ZM + Vector((0, 0, 0.8)), 0.6
    if sid in ('s02', 's07'):   # the slip
        return tuple(IO + Vector(lerp3((4.9, -6.0, 4.9), (3.9, -5.0, 3.6), eio(rm(t, a, a + 1.2))))), tuple(IO + Vector((0.0, 0.0, 1.2))), 45, 2.8, IO + Vector((0.0, 0, 1.2)), 1.0
    if sid == 's03':     # a stop you don't usually use; the bus comes
        return lerp3((7.4, -10.4, 2.6), (6.8, -9.6, 2.4), eo(u)), lerp3((0.6, -3.2, 1.5), (1.8, -3.2, 1.5), eio(u)), 34, 1.8, you, 1.0
    if sid == 's04':     # the stop sign: zone 33
        return lerp3((6.3, -6.9, 2.0), (6.0, -6.6, 2.05), eio(u)), (4.2, -3.4, 2.55), 38, 2.0, Vector((4.6, -4.0, 3.0)), 0.7
    if sid == 's05':     # the map builds up zone by zone
        return tuple(ZM + Vector(lerp3((0.3, -8.4, 4.2), (-0.2, -8.0, 6.4), eio(u)))), tuple(zc), 26, 3.0, ZM + Vector((0, 0, 0.8)), 0.5
    if sid == 's06':     # the complaint (inside, after the inspection)
        return tuple(IO + Vector(lerp3((5.6, -6.8, 5.4), (5.0, -6.2, 5.0), eo(u)))), tuple(IO + Vector((-0.2, 0.1, 1.0))), 46, 1.8, IO + Vector((0.0, 0, 1.2)), 1.0
    if sid == 's08':     # the map from above, slowly turning
        ang = lerp(-1.75, -1.25, eio(u))
        return tuple(ZM + Vector((-0.45 + 7.0 * math.cos(ang), 0.8 + 7.0 * math.sin(ang), 9.5))), tuple(ZM + Vector((-0.45, 0.8, 0))), 28, 3.2, ZM, 0.4
    if sid == 's09':     # 14 figures
        return lerp3((CO.x + 0.8, CO.y - 7.0, 4.8), (CO.x - 0.4, CO.y - 6.3, 4.3), u), (CO.x, CO.y + 1.3, 0.5), 34, 2.4, Vector((CO.x, CO.y + 1.1, 0.6)), 0.6
    if sid == 's10':     # doing it right
        return lerp3((9.6, -13.6, 6.0), (8.4, -12.2, 5.0), eio(u)), lerp3((1.2, -3.0, 1.5), (2.0, -3.2, 1.4), eio(u)), 42, 1.4, you, 1.0
    e = eio(rm(t, a, DUR))
    return lerp3((6.2, -9.0, 2.35), (8.5, -14.5, 7.0), e), lerp3((2.4, -2.2, 1.75), (6.0 + min(bx, 30) * 0.5, -2.0, 1.8), e), lerp(40, 36, e), 1.8, Vector((2.85 + min(bx, 20), -2.6, 1.3)), 1.0

def slip_pose(I, t, cm, t0, t1, on):
    sl = I['slip']; us = rm(t, t0, t1)
    if on and us > 0:
        e = eo(us)
        start = Matrix.Translation(IO + Vector((-0.45, -0.5, 1.5))) @ Euler((math.radians(70), 0, math.radians(40))).to_matrix().to_4x4()
        end = cm @ Matrix.Translation(Vector((0.0, -0.1, -3.4))) @ Euler((math.radians(-4), math.radians(7), math.radians(-3.5))).to_matrix().to_4x4()
        drift = Euler((0.012 * math.sin(t * 1.9), 0.02 * math.sin(t * 1.4 + 1), 0.008 * math.sin(t * 1.1))).to_matrix().to_4x4()
        mw = start.lerp(end, e) @ Euler((0, 0, (1 - e) * 5.5)).to_matrix().to_4x4() @ drift
        sl.matrix_world = mw @ Matrix.Scale(lerp(0.08, 1.0, eo(rm(us, 0, 0.7))), 4)
    else:
        sl.matrix_world = Matrix.Translation(IO + Vector((0, 0, -30))) @ Matrix.Scale(0.001, 4)

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid, a, b = shot_at(t)
    bus, you = S['bus'], S['you']; I = S['in']
    act2 = t >= T_A2 - 0.01
    bx = bus_x(t)
    if not act2: d = eio(rm(t, T_DOORS, T_DOORS + 0.6)); st = settle(t, T_STOP)
    else: d = eio(rm(t, T_DOORS2, T_DOORS2 + 0.6)) * (1 - eio(rm(t, 36.1, 36.6))); st = settle(t, T_STOP2)
    lean = -0.012 * rm(t, T_GO2, T_GO2 + 0.5) if act2 and t > T_GO2 else 0.0
    pose_bus(bus, bx, bx, pitch=st + lean, dz=-abs(st) * 0.6, door=d)
    # you on the street
    FACE_BUS = math.radians(165); FACE_DOOR = math.radians(90)
    stop = T_STOP if not act2 else T_STOP2; hop0 = T_BOARD if not act2 else T_BOARD2
    face = FACE_BUS + (FACE_DOOR - FACE_BUS) * eio(rm(t, stop - 0.5, stop + 0.2))
    loc = Vector(STOP); bob = 0.015 * math.sin(t * 2.2)
    tap = 6.3 if not act2 else 33.54
    tilt = 0.16 * math.sin(rm(t, tap - 0.12, tap + 0.3) * math.pi)
    if act2: tilt += 0.1 * math.sin(rm(t, 29.7, 30.4) * math.pi)    # checks the zones
    h1 = rm(t, hop0, hop0 + 0.36); h2 = rm(t, hop0 + 0.38, hop0 + 0.78)
    loc.y += 0.85 * eio(h1) + 0.95 * eio(h2); loc.z += 0.2 * eio(h2); bob += hop(h1, 0.34) + hop(h2, 0.38)
    vis = 1 - rm(t, hop0 + 0.66, hop0 + 0.8)
    if act2: vis *= eb(rm(t, T_A2, T_A2 + 0.35)) if t < T_A2 + 0.35 else 1.0
    if act2 and t >= 34.2: bob += hop(rm(t, 34.2, 34.55), 0.24)
    pose_pawn(you, loc, face, bob, tilt, vis)
    state = 'ok' if not act2 else ('idle' if t < 33.54 else ('wait' if t < 34.2 else 'ok'))
    pose_phone(you, state, t)
    pose_pawn(S['pB'], (-3.4, -6.2, 0.15), math.radians(80), 0.012 * math.sin(t * 1.7 + 1))
    # interior
    I['shake'].location = (0, 0, 0.012 * math.sin(t * 31) + 0.008 * math.sin(t * 47 + 1))
    I['shake'].rotation_euler = (0.004 * math.sin(t * 9), 0, 0)
    for i, lg in enumerate(I['sweep']):
        ph = ((t * 0.55 + i * 0.5) % 1.0); lg.location = (lerp(14, -14, ph), -3.4, 4.6); lg.data.energy = 1500 * math.sin(ph * math.pi)
    for i, dd in enumerate(I['dashes']): dd.location.x = 20 - ((t * 11 + i * 5.5) % 44)
    pose_pawn(I['you'], (0.6, -0.32, 0.45), math.pi, 0.01 * math.sin(t * 6), 0.1 * math.sin(rm(t, 17.1, 17.7) * math.pi)); pose_phone(I['you'], 'ok', t)
    pose_pawn(I['red'], (-0.55, -0.32, 0.45), 0.0, 0.0, -0.06 * math.sin(t * 1.3))
    cl_, tg, lens, fs, fp, shk = camera(t)
    cm = Matrix.Translation(Vector(cl_)) @ (Vector(tg) - Vector(cl_)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    if sid == 's02': slip_pose(I, t, cm, T_SLIP0, T_SLIPL0, True)
    elif sid == 's07': slip_pose(I, t, cm, T_SLIP1, T_SLIPL1, True)
    else: slip_pose(I, t, cm, 0, 1, False)
    pose_map(S['map'], t, sid)
    pose_crowd(S['crowd'], t)
    aim_camera(S['cam'], cl_, tg, lens, fs, fp, t, shake=shk)

def build_scene(mblur=True):
    build_base(mblur)
    S['bus'] = build_bus('Bus')
    S['you'] = build_pawn('you', M['you'], scarf=True, phone=True)
    S['pB'] = build_pawn('pB', M['pB'])
    S['in'] = build_interior()
    S['map'] = build_map()
    S['crowd'] = build_crowd()

def points():
    you, I, Z = S['you'], S['in'], S['map']; P = {}
    P['phone'] = you['screen'].matrix_world @ Vector((-0.007, 0, 0))
    P['stopsign'] = Vector((4.6 - 0.035, -4.0, 3.05))
    for k, (x, y) in ZONES.items(): P['z' + k] = Z['tile'][k].matrix_world.translation + Vector((0, 0, 0.12))
    P['map_you'] = Z['you']['head'].matrix_world.translation
    sm = I['slip'].matrix_world
    for i, (xx, yy) in enumerate(((-0.5, 0.71), (0.5, 0.71), (0.5, -0.71), (-0.5, -0.71))): P['slip%d' % i] = sm @ Vector((xx, yy, 0.007))
    P['in_red'] = I['red']['head'].matrix_world.translation; P['in_you'] = I['you']['head'].matrix_world.translation
    return P

run(build_scene, pose, SHOTS, points, track_extra=lambda: {'lit_t': sorted(S['crowd']['lit_t'].values())})
