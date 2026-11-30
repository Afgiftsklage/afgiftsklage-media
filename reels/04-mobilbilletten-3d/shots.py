# reels/04-mobilbilletten-3d/shots.py: Reel 4 "Mobilbilletten kom for sent" in 3D (case 25-0444, Movia, 1.000 kr., upheld).
# You buy a mobile ticket as the bus arrives and board while the payment runs. The bus leaves 17:23:28, the ticket
# arrives 17:23:38. The inspector is already on board. Direction: BRIEF.md. Facts and voice: ../REMAKE-PLAN.md section 6.
# Times are mirrored in remotion/src/timeline.ts.
#   blender -b --python reels/04-mobilbilletten-3d/shots.py -- still 50 16 1.5 4.2 6.5 9.6 12.0 15.0 17.0 21.0 23.5 28.8 31.5
#   blender -b --python reels/04-mobilbilletten-3d/shots.py -- anim 100 16 all
#   blender -b --python reels/04-mobilbilletten-3d/shots.py -- track
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline3d', 'blender'))
import kit
from kit import *
kit.configure(dur=33.7, workdir=HERE, seed=4)
DUR = kit.DUR; NF = kit.NF

# ---------- timeline ----------
T_HGO = 0.3                                  # hook: the bus leaves the stop
T_SLIP0, T_SLIPL0 = 3.25, 4.1                # hook slip
T_BUY, T_STOP, T_DOORS, T_BOARD = 6.4, 8.3, 8.45, 9.45
T_CLOSE, T_GO, T_LAND = 10.25, 10.56, 12.76  # doors close, bus leaves 17:23:28, ticket lands 17:23:38
T_KONTROL = 14.05
T_SLIP1, T_SLIPL1 = 19.45, 20.45
T_TK0 = 22.6
T_A2, T_STOP2, T_DOORS2, T_BOARD2, T_GO2 = 25.56, 28.5, 28.65, 29.25, 30.8
SHOTS = [('s01', 0.0, 3.2), ('s02', 3.2, 5.3), ('s03', 5.3, 8.0), ('s04', 8.0, 10.4), ('s05', 10.4, 13.9), ('s06', 13.9, 16.0),
         ('s07', 16.0, 19.3), ('s08', 19.3, 22.4), ('s09', 22.4, 25.56), ('s10', 25.56, 30.3), ('s11', 30.3, DUR)]
def shot_at(t): return kit.shot_at(SHOTS, t)

# ---------- dusk (the look of this Reel) ----------
def dusk():
    """a dusk sky: the sky box gets a vertical gradient (orange low, then pink, violet, deep blue)"""
    sky = M['sky']; nt = sky.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp; cr.elements[0].position = 0.2; cr.elements[0].color = (1.0, 0.36, 0.1, 1)
    cr.elements[1].position = 0.5; cr.elements[1].color = (0.03, 0.04, 0.12, 1)
    for pos, col in ((0.27, (0.85, 0.3, 0.32, 1)), (0.34, (0.3, 0.13, 0.36, 1)), (0.42, (0.08, 0.07, 0.2, 1))):
        e = cr.elements.new(pos); e.color = col
    nt.links.new(ramp.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.1
# ---------- interior cutaway (as Reel 1) ----------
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
    box('in_dash', (0.6, 1.0, 0.7), (3.5, 0.6, 0.8), M['dark'], shake, bevel=0.05)
    for wx in (2.6, -2.6):
        for wy in (1.1, -1.1): cyl('in_tyre', 0.5, 0.3, (wx, wy, 0.0), M['tyre'], shake, rot=(math.pi / 2, 0, 0))
    seat = box('seat', (0.52, 0.5, 0.42), (0, 0, -60), M['seat'], None, bevel=0.06); back = box('seatb', (0.12, 0.5, 0.7), (0, 0, -60), M['seat'], None, bevel=0.05)
    for sx in (-3.2, -2.3, -1.4, 0.6, 1.5, 2.4):
        dup(seat, (sx, 0.82, 0.66), shake); dup(back, (sx - 0.3, 0.82, 0.95), shake)
    for sx in (-3.2, -2.3, 1.2):
        dup(seat, (sx, -0.78, 0.66), shake); dup(back, (sx - 0.3, -0.78, 0.95), shake)
    for px, py in ((-0.5, 0.05), (2.1, -0.35), (-2.8, -0.2)): cyl('in_pole', 0.035, 2.3, (px, py, 1.6), M['pole'], shake)
    box('in_rail', (6.5, 0.04, 0.04), (-0.3, -0.1, 2.7), M['pole'], shake)
    I['you'] = build_pawn('you_in', M['you'], scarf=True, phone=True); I['you']['root'].parent = shake
    I['red'] = build_pawn('red_in', M['uni']); dress_inspector(I['red']); I['red']['root'].parent = shake
    for (sx, sy), mm in zip(((-2.3, 0.82), (1.5, 0.82), (2.4, 0.82), (-3.2, 0.82)), ('pB', 'pC', 'pD', 'pE')):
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

# ---------- 29 figures, none won (far away) ----------
CO = Vector((0, -200, 0)); COLS, ROWS, SP = 6, 5, 1.12
def cpos(i, j): return Vector((CO.x + (i - (COLS - 1) / 2) * SP, CO.y + j * SP, 0))
def build_crowd():
    C = {}
    box('cr_floor', (80, 80, 0.2), (CO.x, CO.y + 15, -0.1), M['crowdfloor'])
    box('cr_back', (80, 0.4, 30), (CO.x, CO.y + 18, 14), M['crowdfloor'])
    cyl('tk_body', 0.34, 0.98, (0, 0, 0.49), M['token'], r2=0.15, verts=24); b = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.245); hd = bpy.context.object; smooth(hd); hd.data.materials.append(M['token']); hd.location = (0, 0, 1.16)
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); hd.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.join()
    for v in b.data.vertices: v.co.z += 0.49
    b.location = (0, 0, -80)
    keys = [(i, j) for j in range(ROWS) for i in range(COLS)][:29]
    C['tok'] = {}
    for k in keys:
        p = cpos(*k); C['tok'][k] = dup(b, (p.x + random.uniform(-0.08, 0.08), p.y + random.uniform(-0.08, 0.08), 0), rot=(0, 0, random.random() * 6.28))
    order = sorted(keys, key=lambda k: (cpos(*k) - cpos(0, 0)).length + random.uniform(-0.6, 0.6))
    C['lit_t'] = {k: T_TK0 + 0.9 * (n / 28) ** 0.9 for n, k in enumerate(order)}
    light('cr_top', 'AREA', (CO.x, CO.y + 3, 12), 1600, (0.5, 0.65, 1.0), size=14, shadow=True)
    aim(light('cr_rim', 'SPOT', (CO.x - 8, CO.y + 14, 7), 16000, (1.0, 0.72, 0.4), spot_size=1.2, spot_blend=0.8), (CO.x, CO.y + 2.5, 0))
    return C
DIM = (0.08, 0.1, 0.15, 0.0); AMB = (1.0, 0.66, 0.06, 1.0); LOSE = (0.55, 0.1, 0.07, 0.35)
def mix4(a, b, u): return tuple(lerp(a[i], b[i], u) for i in range(4))
def pose_crowd(C, t):
    for k, o in C['tok'].items():
        tl = C['lit_t'][k]; u = rm(t, tl, tl + 0.2)
        col = mix4(DIM, AMB, eo(u)); z = hop(rm(t, tl, tl + 0.34), 0.28)
        if t >= 24.46: col = mix4(AMB, LOSE, eo(rm(t, 24.46 + 0.01 * k[0], 24.46 + 0.01 * k[0] + 0.35)))
        o.color = col; o.location.z = z

# ---------- the street ----------
def bus_x(t):
    if t < 5.3:                                  # hook: leaving the stop
        dt = max(0.0, t - T_HGO); return 0.5 * 5.0 * dt * dt
    if t < T_A2:
        if t <= T_STOP: return -84 * (1 - (t - 5.3) / (T_STOP - 5.3)) ** 2.4
        if t <= T_GO: return 0.0
        dt = t - T_GO; a = 5.5; tv = 2.2
        return 0.5 * a * dt * dt if dt < tv else 0.5 * a * tv * tv + a * tv * (dt - tv)
    if t <= 26.0: return -95.0
    if t <= T_STOP2: return -95 * (1 - (t - 26.0) / (T_STOP2 - 26.0)) ** 2.4
    if t <= T_GO2: return 0.0
    dt = t - T_GO2; return 0.5 * 5.0 * dt * dt
def settle(t, t0):
    dip = 0.022 * rm(t, t0 - 1.3, t0 - 0.15) * (1 - rm(t, t0 - 0.05, t0 + 0.02))
    after = t - t0
    return dip + (-0.02 * math.exp(-after * 4.5) * math.cos(after * 13) if after > 0 else 0.0)

# ---------- cameras: loc, target, lens, f-stop, focus, shake ----------
def camera(t):
    sid, a, b = shot_at(t); u = rm(t, a, b); bx = bus_x(t)
    you = Vector((STOP.x, STOP.y, 1.2))
    if sid == 's01':     # the bus pulls away from the stop
        return lerp3((8.8, -11.2, 2.7), (8.3, -10.5, 2.55), eo(u)), (3.2 + min(bx, 10) * 0.35, -2.4, 1.55), 34, 2.0, Vector((2.85 + min(bx, 6), -2.6, 1.3)), 1.0
    if sid in ('s02', 's08'):   # the slip flies into the lens
        return tuple(IO + Vector(lerp3((4.9, -6.0, 4.9), (3.9, -5.0, 3.6), eio(rm(t, a, a + 1.2))))), tuple(IO + Vector((0.0, 0.0, 1.2))), 45, 2.8, IO + Vector((0.0, 0, 1.2)), 1.0
    if sid == 's03':     # the bus is coming, you press "Køb billet"
        return lerp3((5.3, -5.75, 1.85), (5.0, -5.4, 1.75), u), lerp3((-7, -1.8, 1.7), (-2.5, -2.0, 1.55), eio(u)), 30, 1.8, Vector((1.0, -2.5, 1.2)), 1.0
    if sid == 's04':     # you get on while it says "Betaler"
        return lerp3((6.6, -9.6, 2.5), (6.1, -8.8, 2.3), eo(u)), (2.4, -2.4, 1.6), 40, 1.6, Vector((2.85, -3.0, 1.2)), 1.0
    if sid == 's05':     # the doors close, the bus leaves, the clock runs
        return lerp3((bx * 0.55 + 9.0, -9.2, 2.2), (bx * 0.55 + 8.0, -8.4, 2.0), u), (bx * 0.8 + 0.6, -1.5, 1.7), 30, 1.8, Vector((bx + 2.0, -3.0, 1.5)), 1.0
    if sid == 's06':     # the cutaway: the inspector is already there
        return tuple(IO + Vector(lerp3((5.6, -6.8, 5.4), (4.9, -6.0, 4.9), eo(u)))), tuple(IO + Vector((-0.2, 0.1, 1.0))), 50, 1.8, IO + Vector((0.0, 0, 1.2)), 1.0
    if sid == 's07':     # your phone over your shoulder, the inspector beyond
        return tuple(IO + Vector(lerp3((1.45, -1.2, 2.15), (1.35, -1.12, 2.08), eio(u)))), tuple(IO + Vector((-0.12, -0.3, 1.4))), 36, 2.4, IO + Vector((0.05, -0.32, 1.45)), 0.4
    if sid == 's09':     # 29 figures
        return lerp3((CO.x + 1.2, CO.y - 7.8, 6.2), (CO.x - 0.6, CO.y - 7.0, 5.6), u), (CO.x, CO.y + 2.4, 0.4), 32, 2.4, Vector((CO.x, CO.y + 2.2, 0.6)), 0.6
    if sid == 's10':     # doing it right: the ticket first, then the bus
        return lerp3((9.6, -13.6, 6.0), (8.4, -12.2, 5.0), eio(u)), lerp3((1.2, -3.0, 1.5), (2.0, -3.2, 1.4), eio(u)), 42, 1.4, you, 1.0
    e = eio(rm(t, a, DUR))   # end card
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
    act2 = t >= T_A2 - 0.01; hook = t < 5.3
    # ----- bus
    bx = bus_x(t)
    if hook: d = 0.0; st = 0.0
    elif not act2: d = eio(rm(t, T_DOORS, T_DOORS + 0.6)) * (1 - eio(rm(t, T_CLOSE, T_CLOSE + 0.5))); st = settle(t, T_STOP)
    else: d = eio(rm(t, T_DOORS2, T_DOORS2 + 0.6)) * (1 - eio(rm(t, 30.3, 30.8))); st = settle(t, T_STOP2)
    g0 = T_HGO if hook else (T_GO if not act2 else T_GO2)
    lean = -0.012 * rm(t, g0, g0 + 0.5) * (1 - rm(t, g0 + 1.6, g0 + 2.4)) if t > g0 else 0.0
    pose_bus(bus, bx, bx, pitch=st + lean, dz=-abs(st) * 0.6, door=d)
    # ----- you on the street
    FACE_BUS = math.radians(165); FACE_DOOR = math.radians(90)
    if hook:   # you are on the bus, not at the stop
        pose_pawn(you, STOP, FACE_BUS, 0, 0, 0.0); state = 'idle'
    else:
        stop = T_STOP if not act2 else T_STOP2; hop0 = T_BOARD if not act2 else T_BOARD2
        face = FACE_BUS + (FACE_DOOR - FACE_BUS) * eio(rm(t, stop - 0.5, stop + 0.2))
        loc = Vector(STOP); bob = 0.015 * math.sin(t * 2.2)
        tap = T_BUY if not act2 else T_A2 + 0.4
        tilt = 0.16 * math.sin(rm(t, tap - 0.12, tap + 0.3) * math.pi)
        h1 = rm(t, hop0, hop0 + 0.36); h2 = rm(t, hop0 + 0.38, hop0 + 0.78)
        loc.y += 0.85 * eio(h1) + 0.95 * eio(h2); loc.z += 0.2 * eio(h2); bob += hop(h1, 0.34) + hop(h2, 0.38)
        vis = 1 - rm(t, hop0 + 0.66, hop0 + 0.8)
        if act2:
            vis *= eb(rm(t, T_A2, T_A2 + 0.35)) if t < T_A2 + 0.35 else 1.0
            ok2 = T_A2 + 1.1
            if t >= ok2: bob += hop(rm(t, ok2 + 0.05, ok2 + 0.4), 0.26)
        if not act2 and t > 13.9: vis = 0.0
        pose_pawn(you, loc, face, bob, tilt, vis)
        if not act2: state = 'idle' if t < T_BUY else ('wait' if t < T_LAND else 'ok')
        else: state = 'idle' if t < T_A2 + 0.4 else ('wait' if t < T_A2 + 1.1 else 'ok')
    pose_phone(you, state, t)
    pose_pawn(S['pB'], (-3.4, -6.2, 0.15), math.radians(80), 0.012 * math.sin(t * 1.7 + 1), 0, 0.0 if hook else 1.0)
    # ----- interior
    moving = True
    I['shake'].location = (0, 0, 0.012 * math.sin(t * 31) + 0.008 * math.sin(t * 47 + 1))
    I['shake'].rotation_euler = (0.004 * math.sin(t * 9), 0, 0)
    for i, lg in enumerate(I['sweep']):
        ph = ((t * 0.55 + i * 0.5) % 1.0); lg.location = (lerp(14, -14, ph), -3.4, 4.6); lg.data.energy = 1500 * math.sin(ph * math.pi)
    for i, dd in enumerate(I['dashes']): dd.location.x = 20 - ((t * 11 + i * 5.5) % 44)
    turn = eio(rm(t, 13.95, 14.5))   # the inspector turns to you
    pose_pawn(I['you'], (0.6, -0.32, 0.45), math.pi, 0.01 * math.sin(t * 6), 0.08 * math.sin(rm(t, 16.3, 16.9) * math.pi)); pose_phone(I['you'], 'ok', t)
    pose_pawn(I['red'], (-0.55, -0.32, 0.45), math.radians(-90) + turn * math.radians(90), 0.0, -0.12 * math.sin(rm(t, 14.4, 15.0) * math.pi))
    # slips
    cl_, tg, lens, fs, fp, shk = camera(t)
    cm = Matrix.Translation(Vector(cl_)) @ (Vector(tg) - Vector(cl_)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    if sid == 's02': slip_pose(I, t, cm, T_SLIP0, T_SLIPL0, True)
    elif sid == 's08': slip_pose(I, t, cm, T_SLIP1, T_SLIPL1, True)
    else: slip_pose(I, t, cm, 0, 1, False)
    pose_crowd(S['crowd'], t)
    for o_, s_ in S['ntrees']: o_.scale = (0.0001, 0.0001, 0.0001) if sid in ('s01', 's05') else s_   # the following camera would pass through them
    aim_camera(S['cam'], cl_, tg, lens, fs, fp, t, shake=shk)

def build_scene(mblur=True):
    build_base(mblur)
    dusk()
    S['bus'] = build_bus('Bus')
    S['you'] = build_pawn('you', M['you'], scarf=True, phone=True)
    S['pB'] = build_pawn('pB', M['pB'])
    S['in'] = build_interior()
    S['crowd'] = build_crowd()

def points():
    you, I = S['you'], S['in']; P = {}
    P['phone'] = you['screen'].matrix_world @ Vector((-0.007, 0, 0))
    mw = I['you']['screen'].matrix_world
    for i, (yy, zz) in enumerate(((0.165, 0.31), (-0.165, 0.31), (-0.165, -0.31), (0.165, -0.31))): P['ps%d' % i] = mw @ Vector((-0.007, yy, zz))
    br = S['bus']['body'].matrix_world
    P['door'] = br @ Vector((2.85, -1.3, 1.6)); P['bus_top'] = br @ Vector((0.0, -1.2, 3.2))
    sm = I['slip'].matrix_world
    for i, (xx, yy) in enumerate(((-0.5, 0.71), (0.5, 0.71), (0.5, -0.71), (-0.5, -0.71))): P['slip%d' % i] = sm @ Vector((xx, yy, 0.007))
    P['in_red'] = I['red']['head'].matrix_world.translation; P['in_you'] = I['you']['head'].matrix_world.translation
    return P

run(build_scene, pose, SHOTS, points, track_extra=lambda: {'lit_t': sorted(S['crowd']['lit_t'].values())})
